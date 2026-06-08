"""
Stability analysis engine — temporal landmark tracking for balance quality.

Tracks body sway, inter-frame landmark movement, and balance fluctuations
using MediaPipe landmark streams (complements PoseDetector smoothing buffers).

Pipeline:
    landmarks (per frame)
    → temporal metrics
    → stability score (0–100)
"""

from __future__ import annotations

from collections import deque
from typing import Deque, Dict, List, Optional, Tuple

import numpy as np

TRACKED_LANDMARKS = [
    "nose",
    "left_shoulder",
    "right_shoulder",
    "left_hip",
    "right_hip",
    "left_knee",
    "right_knee",
    "left_ankle",
    "right_ankle",
]


class StabilityEngine:
    """
    Analyzes landmark stability over a sliding window of frames.

    Designed for webcam streams; call ``reset_session`` when a new capture starts.
    """

    def __init__(self, window_size: int = 30):
        self.window_size = window_size
        self._history: Deque[Dict] = deque(maxlen=window_size)
        self._session_scores: List[float] = []
        self._hip_center_baseline: Optional[Tuple[float, float]] = None
        self._last_metrics: Dict = {}

    def reset_session(self) -> None:
        """Clear temporal buffers for a new practice session."""
        self._history.clear()
        self._session_scores.clear()
        self._hip_center_baseline = None
        self._last_metrics = {}

    def update(self, landmarks: Dict) -> Dict:
        """
        Ingest one frame of landmarks and return stability metrics.

        Returns:
            stability_score, body_sway, landmark_movement, balance_fluctuation,
            current_stability, average_stability, improvement_trend (session-local)
        """
        if not landmarks:
            return self._empty_result()

        snapshot = self._extract_snapshot(landmarks)
        self._history.append(snapshot)

        sway = self._measure_body_sway(snapshot)
        movement = self._measure_landmark_movement()
        balance = self._measure_balance_fluctuation()

        stability_score = self._compute_score(sway, movement, balance)
        self._session_scores.append(stability_score)

        session_avg = (
            round(sum(self._session_scores) / len(self._session_scores), 1)
            if self._session_scores
            else stability_score
        )
        trend = self._session_improvement_trend()

        result = {
            "stability_score": stability_score,
            "current_stability": stability_score,
            "average_stability": session_avg,
            "body_sway": round(sway, 2),
            "landmark_movement": round(movement, 2),
            "balance_fluctuation": round(balance, 2),
            "improvement_trend": trend,
            "frames_tracked": len(self._history),
        }
        self._last_metrics = result
        return result

    def analyze_static_pose(self, landmarks: Dict) -> Dict:
        """
        Single-frame stability estimate (image upload / no temporal history).

        Uses symmetry and alignment only.
        """
        if not landmarks:
            return self._empty_result()

        snapshot = self._extract_snapshot(landmarks)
        balance = self._static_balance_index(snapshot)
        alignment = self._static_alignment_index(snapshot)
        stability_score = round(max(0.0, min(100.0, (balance + alignment) / 2.0)), 1)

        return {
            "stability_score": stability_score,
            "current_stability": stability_score,
            "average_stability": stability_score,
            "body_sway": 0.0,
            "landmark_movement": 0.0,
            "balance_fluctuation": round(balance, 2),
            "improvement_trend": {
                "direction": "stable",
                "delta": None,
                "label": "Single-frame estimate",
            },
            "frames_tracked": 1,
        }

    def get_session_average(self) -> float:
        if not self._session_scores:
            return 0.0
        return round(sum(self._session_scores) / len(self._session_scores), 1)

    def get_last_metrics(self) -> Dict:
        return dict(self._last_metrics)

    @staticmethod
    def merge_historical_trend(
        session_result: Dict,
        historical_scores: List[float],
    ) -> Dict:
        """Combine session metrics with persisted stability history."""
        result = dict(session_result)
        hist_avg = (
            round(sum(historical_scores) / len(historical_scores), 1)
            if historical_scores
            else result.get("average_stability", 0.0)
        )

        if len(historical_scores) >= 4:
            early = historical_scores[: len(historical_scores) // 2]
            late = historical_scores[len(historical_scores) // 2 :]
            delta = (sum(late) / len(late)) - (sum(early) / len(early))
            direction = "up" if delta > 3 else "down" if delta < -3 else "stable"
            if delta > 0:
                label = f"Stability improved by {delta:.1f}% over recent sessions"
            elif delta < 0:
                label = f"Stability declined by {abs(delta):.1f}% over recent sessions"
            else:
                label = "Stability is consistent across recent sessions"
            result["improvement_trend"] = {
                "direction": direction,
                "delta": round(delta, 1),
                "label": label,
            }
        elif historical_scores:
            result["improvement_trend"] = {
                "direction": "stable",
                "delta": None,
                "label": "Building stability history…",
            }

        result["average_stability"] = hist_avg
        result["historical_average"] = hist_avg
        return result

    def _extract_snapshot(self, landmarks: Dict) -> Dict:
        points = {}
        for name in TRACKED_LANDMARKS:
            lm = landmarks.get(name)
            if lm and lm.get("visibility", 0) > 0.4:
                points[name] = (float(lm["x"]), float(lm["y"]), float(lm.get("visibility", 0)))

        scale = self._torso_scale(points)
        hip_center = self._hip_center(points)

        return {"points": points, "scale": scale, "hip_center": hip_center}

    def _measure_body_sway(self, snapshot: Dict) -> float:
        """Lateral and vertical drift of body center (0 = stable, higher = more sway)."""
        hip = snapshot.get("hip_center")
        if not hip:
            return 0.0

        if self._hip_center_baseline is None:
            self._hip_center_baseline = hip

        scale = max(snapshot.get("scale", 1.0), 1.0)
        bx, by = self._hip_center_baseline
        drift = np.hypot(hip[0] - bx, hip[1] - by) / scale

        nose = snapshot["points"].get("nose")
        if nose:
            drift += abs(nose[0] - hip[0]) / scale * 0.5

        if len(self._history) >= 3:
            recent_centers = [
                h["hip_center"] for h in list(self._history)[-5:] if h.get("hip_center")
            ]
            if len(recent_centers) >= 2:
                xs = [c[0] for c in recent_centers]
                ys = [c[1] for c in recent_centers]
                drift += (np.std(xs) + np.std(ys)) / scale

        return float(min(100.0, drift * 100.0))

    def _measure_landmark_movement(self) -> float:
        """Mean frame-to-frame landmark displacement (normalized)."""
        if len(self._history) < 2:
            return 0.0

        prev = self._history[-2]
        curr = self._history[-1]
        scale = max(curr.get("scale", 1.0), 1.0)
        displacements = []

        for name in TRACKED_LANDMARKS:
            p1 = prev["points"].get(name)
            p2 = curr["points"].get(name)
            if p1 and p2:
                d = np.hypot(p2[0] - p1[0], p2[1] - p1[1]) / scale
                displacements.append(d)

        if not displacements:
            return 0.0
        return float(min(100.0, np.mean(displacements) * 120.0))

    def _measure_balance_fluctuation(self) -> float:
        """Variance in hip level, ankle spread, and shoulder tilt across window."""
        if len(self._history) < 2:
            return self._static_balance_index(self._history[-1])

        hip_tilts = []
        nose_offsets = []

        for snap in self._history:
            scale = max(snap.get("scale", 1.0), 1.0)
            left_hip = snap["points"].get("left_hip")
            right_hip = snap["points"].get("right_hip")
            if left_hip and right_hip:
                hip_tilts.append(abs(left_hip[1] - right_hip[1]) / scale)

            hip = snap.get("hip_center")
            nose = snap["points"].get("nose")
            if hip and nose:
                nose_offsets.append(abs(nose[0] - hip[0]) / scale)

        fluct = 0.0
        if hip_tilts:
            fluct += np.std(hip_tilts) * 80.0
        if nose_offsets:
            fluct += np.std(nose_offsets) * 60.0

        return float(min(100.0, fluct))

    def _compute_score(self, sway: float, movement: float, balance: float) -> float:
        """Map metric indices (0–100, lower is better) to stability score."""
        penalty = 0.35 * sway + 0.35 * movement + 0.30 * balance
        return round(max(0.0, min(100.0, 100.0 - penalty)), 1)

    def _session_improvement_trend(self) -> Dict:
        scores = self._session_scores
        if len(scores) < 6:
            return {
                "direction": "stable",
                "delta": None,
                "label": "Collecting stability data…",
            }
        early = scores[: len(scores) // 2]
        late = scores[len(scores) // 2 :]
        delta = (sum(late) / len(late)) - (sum(early) / len(early))
        direction = "up" if delta > 4 else "down" if delta < -4 else "stable"
        if delta > 0:
            label = f"Stability improving (+{delta:.1f}% this session)"
        elif delta < 0:
            label = f"Stability fading ({delta:.1f}% this session)"
        else:
            label = "Stability steady this session"
        return {"direction": direction, "delta": round(delta, 1), "label": label}

    @staticmethod
    def _static_balance_index(snapshot: Dict) -> float:
        points = snapshot.get("points", {})
        scale = max(snapshot.get("scale", 1.0), 1.0)
        penalty = 0.0

        left_hip = points.get("left_hip")
        right_hip = points.get("right_hip")
        if left_hip and right_hip:
            penalty += abs(left_hip[1] - right_hip[1]) / scale * 50.0

        hip = snapshot.get("hip_center")
        nose = points.get("nose")
        if hip and nose:
            penalty += abs(nose[0] - hip[0]) / scale * 40.0

        left_sh = points.get("left_shoulder")
        right_sh = points.get("right_shoulder")
        if left_sh and right_sh:
            penalty += abs(left_sh[1] - right_sh[1]) / scale * 35.0

        return float(min(100.0, penalty))

    @staticmethod
    def _static_alignment_index(snapshot: Dict) -> float:
        penalty = StabilityEngine._static_balance_index(snapshot)
        return round(max(0.0, min(100.0, 100.0 - penalty)), 1)

    @staticmethod
    def _hip_center(points: Dict) -> Optional[Tuple[float, float]]:
        left = points.get("left_hip")
        right = points.get("right_hip")
        if left and right:
            return ((left[0] + right[0]) / 2, (left[1] + right[1]) / 2)
        return None

    @staticmethod
    def _torso_scale(points: Dict) -> float:
        left_sh = points.get("left_shoulder")
        right_sh = points.get("right_shoulder")
        left_hip = points.get("left_hip")
        right_hip = points.get("right_hip")
        if not all([left_sh, right_sh, left_hip, right_hip]):
            return 100.0
        sy = (left_sh[1] + right_sh[1]) / 2
        hy = (left_hip[1] + right_hip[1]) / 2
        return max(abs(sy - hy), 50.0)

    @staticmethod
    def _empty_result() -> Dict:
        return {
            "stability_score": 0.0,
            "current_stability": 0.0,
            "average_stability": 0.0,
            "body_sway": 0.0,
            "landmark_movement": 0.0,
            "balance_fluctuation": 0.0,
            "improvement_trend": {
                "direction": "stable",
                "delta": None,
                "label": "No pose detected",
            },
            "frames_tracked": 0,
        }
