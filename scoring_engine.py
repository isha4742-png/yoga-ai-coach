"""
Scoring engine — integrates rule-based, ML, and stability analysis.

Pipeline:
    landmarks + angles + pose_name
    → rule-based quality score
    → ML quality prediction
    → stability analysis (temporal landmark tracking)
"""

from __future__ import annotations

from typing import Dict, Optional

from quality_model import (
    MODEL_PATH,
    QualityPredictor,
    compute_rule_based_quality_score,
)
from stability_engine import StabilityEngine


class ScoringEngine:
    """
    Unified scoring facade for the application.

    Combines pose quality (rules + ML) with real-time stability metrics.
    """

    def __init__(
        self,
        model_path: Optional[str] = None,
        auto_train: bool = True,
        stability_engine: Optional[StabilityEngine] = None,
        progress_store=None,
    ):
        self._predictor = QualityPredictor(
            model_path=model_path or MODEL_PATH,
            auto_train=auto_train,
        )
        self._stability = stability_engine or StabilityEngine()
        self._progress = progress_store
        self._static_mode = False

    @property
    def stability_engine(self) -> StabilityEngine:
        return self._stability

    def reset_stability_session(self) -> None:
        """Call when starting a new webcam capture."""
        self._static_mode = False
        self._stability.reset_session()

    def set_static_mode(self, enabled: bool = True) -> None:
        """Use single-frame stability for image analysis."""
        self._static_mode = enabled

    def evaluate(
        self,
        landmarks: Dict,
        angles: Dict,
        pose_name: str,
        detection_confidence: float = 0.0,
    ) -> Dict:
        """
        Compute all scoring outputs for the current frame.

        Returns rule/ML scores plus stability_score, average_stability,
        improvement_trend, and underlying sway/movement/fluctuation metrics.
        """
        rule_score = compute_rule_based_quality_score(angles, pose_name)
        ml_result = self._predictor.predict(landmarks, angles, pose_name)

        if landmarks:
            if self._static_mode:
                stability = self._stability.analyze_static_pose(landmarks)
            else:
                stability = self._stability.update(landmarks)
        else:
            stability = self._stability._empty_result()

        if self._progress:
            hist = self._progress.get_stability_trend_scores(limit=20)
            if hist:
                stability = StabilityEngine.merge_historical_trend(stability, hist)
                hist_avg = self._progress.get_average_stability(limit=30)
                if hist_avg > 0:
                    stability["average_stability"] = round(hist_avg, 1)

        trend = stability.get("improvement_trend", {})

        return {
            "detection_confidence": float(detection_confidence),
            "detection_confidence_percent": round(detection_confidence * 100.0, 1),
            "rule_based_score": rule_score,
            "predicted_score": ml_result["score"],
            "model_confidence": ml_result["confidence"],
            "ml_available": ml_result.get("available", False),
            "prediction_source": ml_result.get("source", "rule_fallback"),
            "stability_score": stability.get("stability_score", 0.0),
            "current_stability": stability.get("current_stability", 0.0),
            "average_stability": stability.get("average_stability", 0.0),
            "body_sway": stability.get("body_sway", 0.0),
            "landmark_movement": stability.get("landmark_movement", 0.0),
            "balance_fluctuation": stability.get("balance_fluctuation", 0.0),
            "stability_trend_direction": trend.get("direction", "stable"),
            "stability_trend_delta": trend.get("delta"),
            "stability_trend_label": trend.get("label", ""),
            "stability_frames_tracked": stability.get("frames_tracked", 0),
        }

    def log_session_stability(self, session_type: str = "webcam") -> None:
        """Persist session-average stability to progress database."""
        if not self._progress:
            return
        avg = self._stability.get_session_average()
        if avg <= 0:
            return
        last = self._stability.get_last_metrics()
        self._progress.log_stability_record(
            stability_score=avg,
            body_sway=float(last.get("body_sway", 0)),
            landmark_movement=float(last.get("landmark_movement", 0)),
            balance_fluctuation=float(last.get("balance_fluctuation", 0)),
            session_type=session_type,
        )

    @property
    def ml_available(self) -> bool:
        return self._predictor.is_available
