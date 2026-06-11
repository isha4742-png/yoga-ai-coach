"""
Pose Quality Prediction (RandomForestRegressor).

Pipeline:
    MediaPipe landmarks + joint angles
    → feature extraction
    → quality score prediction (0–100)

Training:
    python quality_model.py
    python quality_model.py --csv-path sample_pose_data.csv

Saves bundle to `pose_quality_model.joblib` (used by scoring_engine.py).
"""

from __future__ import annotations

import argparse
import os
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from joblib import dump, load
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from pose_rules import POSE_RULES, get_angle_deviation

MODEL_FILENAME = "pose_quality_model.joblib"
try:
    from app_paths import data_path

    MODEL_PATH = data_path(MODEL_FILENAME)
except ImportError:
    MODEL_PATH = os.path.join(os.path.dirname(__file__), MODEL_FILENAME)

LANDMARK_KEYS = [
    "nose",
    "left_shoulder",
    "right_shoulder",
    "left_elbow",
    "right_elbow",
    "left_wrist",
    "right_wrist",
    "left_hip",
    "right_hip",
    "left_knee",
    "right_knee",
    "left_ankle",
    "right_ankle",
]

ANGLE_FEATURE_NAMES = [
    "knee_left",
    "knee_right",
    "elbow_left",
    "elbow_right",
    "shoulder_left",
    "shoulder_right",
    "hip_left",
    "hip_right",
    "spine",
]

LANDMARK_COORD_FEATURES = [
    f"{name}_{axis}" for name in LANDMARK_KEYS for axis in ("x", "y", "vis")
]

DEFAULT_FEATURE_ORDER = LANDMARK_COORD_FEATURES + ANGLE_FEATURE_NAMES


def compute_rule_based_quality_score(
    angles: Dict, pose_name: str
) -> float:
    """
    Rule-based pose quality (0–100) from deviation vs POSE_RULES.

    Used as training labels and retained as the non-ML scoring path.
    """
    if not angles or not pose_name or pose_name == "Unknown":
        return 0.0

    pose_rules = POSE_RULES.get(pose_name)
    if not pose_rules:
        return 0.0

    total_deviation = 0.0
    measurements = 0

    for joint, rule in pose_rules.items():
        current = angles.get(joint)
        if current is None:
            continue

        if isinstance(rule, dict):
            for side, target_range in rule.items():
                if not isinstance(current, dict):
                    continue
                value = current.get(side)
                if value is None:
                    continue
                deviation = get_angle_deviation(value, target_range)
                if deviation is not None:
                    total_deviation += deviation
                    measurements += 1
        else:
            if isinstance(current, dict):
                continue
            deviation = get_angle_deviation(current, rule)
            if deviation is not None:
                total_deviation += deviation
                measurements += 1

    if measurements == 0:
        return 0.0

    avg_deviation = total_deviation / measurements
    score = max(0.0, 100.0 - avg_deviation * 2.5)
    return round(min(100.0, score), 1)


def _angle_dict_to_flat(angles: Dict) -> Dict[str, float]:
    flat: Dict[str, float] = {}
    mapping = {
        "knee": ("knee_left", "knee_right"),
        "elbow": ("elbow_left", "elbow_right"),
        "shoulder": ("shoulder_left", "shoulder_right"),
        "hip": ("hip_left", "hip_right"),
    }
    for joint, (left_key, right_key) in mapping.items():
        joint_angles = angles.get(joint) or {}
        if isinstance(joint_angles, dict):
            if joint_angles.get("left") is not None:
                flat[left_key] = float(joint_angles["left"])
            if joint_angles.get("right") is not None:
                flat[right_key] = float(joint_angles["right"])
    spine = angles.get("spine")
    if spine is not None and not isinstance(spine, dict):
        flat["spine"] = float(spine)
    return flat


def _landmark_features(landmarks: Dict) -> Dict[str, float]:
    """Normalize landmark coords relative to hip midpoint and torso scale."""
    features: Dict[str, float] = {}
    for name in LANDMARK_KEYS:
        features[f"{name}_x"] = 0.0
        features[f"{name}_y"] = 0.0
        features[f"{name}_vis"] = 0.0

    if not landmarks:
        return features

    left_hip = landmarks.get("left_hip")
    right_hip = landmarks.get("right_hip")
    if not left_hip or not right_hip:
        return features

    cx = (left_hip["x"] + right_hip["x"]) / 2.0
    cy = (left_hip["y"] + right_hip["y"]) / 2.0
    left_sh = landmarks.get("left_shoulder")
    right_sh = landmarks.get("right_shoulder")
    scale = 1.0
    if left_sh and right_sh:
        scale = max(
            np.hypot(left_sh["x"] - right_sh["x"], left_sh["y"] - right_sh["y"]),
            1.0,
        )

    for name in LANDMARK_KEYS:
        lm = landmarks.get(name)
        if lm:
            features[f"{name}_x"] = (lm["x"] - cx) / scale
            features[f"{name}_y"] = (lm["y"] - cy) / scale
            features[f"{name}_vis"] = float(lm.get("visibility", 0.0))

    return features


def extract_features(
    landmarks: Dict,
    angles: Dict,
    feature_order: Optional[List[str]] = None,
) -> Tuple[np.ndarray, List[str]]:
    """
    Build feature vector from landmarks and angles.

    Returns:
        (1, n_features) array and ordered feature names.
    """
    order = feature_order or DEFAULT_FEATURE_ORDER
    merged: Dict[str, float] = {}
    merged.update(_landmark_features(landmarks))
    merged.update(_angle_dict_to_flat(angles or {}))

    vec = [float(merged.get(name, 0.0)) for name in order]
    return np.asarray([vec], dtype=np.float32), order


def generate_synthetic_dataset(
    samples_per_pose: int = 120,
    seed: int = 42,
) -> Tuple[np.ndarray, np.ndarray, List[str]]:
    """
    Generate training data by perturbing ideal angles from POSE_RULES.

    Labels are rule-based quality scores (teacher signal).
    """
    rng = np.random.default_rng(seed)
    rows: List[List[float]] = []
    labels: List[float] = []

    for pose_name, rules in POSE_RULES.items():
        for _ in range(samples_per_pose):
            angles: Dict = {}
            for joint, rule in rules.items():
                if isinstance(rule, dict):
                    angles[joint] = {}
                    for side, target_range in rule.items():
                        low, high = target_range
                        mid = (low + high) / 2.0
                        span = max(high - low, 1.0)
                        noise = rng.normal(0, span * 0.35)
                        angles[joint][side] = float(mid + noise)
                else:
                    low, high = rule
                    mid = (low + high) / 2.0
                    span = max(high - low, 1.0)
                    angles[joint] = float(mid + rng.normal(0, span * 0.35))

            landmarks = _synthetic_landmarks_from_angles(angles, rng)
            vec, feature_order = extract_features(landmarks, angles)
            score = compute_rule_based_quality_score(angles, pose_name)
            rows.append(vec[0].tolist())
            labels.append(score)

    return np.asarray(rows, dtype=np.float32), np.asarray(labels, dtype=np.float32), feature_order


def _synthetic_landmarks_from_angles(angles: Dict, rng: np.random.Generator) -> Dict:
    """Approximate landmark layout for synthetic training (hip-centered)."""
    cx, cy = 320.0, 400.0
    scale = 120.0
    landmarks: Dict = {}

    def add(name: str, dx: float, dy: float, vis: float = 0.95):
        landmarks[name] = {
            "x": cx + dx * scale,
            "y": cy + dy * scale,
            "z": 0.0,
            "visibility": vis,
        }

    add("left_hip", -0.15, 0.0)
    add("right_hip", 0.15, 0.0)
    add("left_shoulder", -0.2, -0.45)
    add("right_shoulder", 0.2, -0.45)
    add("nose", 0.0, -0.75)
    add("left_knee", -0.15, 0.35)
    add("right_knee", 0.15, 0.35)
    add("left_ankle", -0.15, 0.7)
    add("right_ankle", 0.15, 0.7)
    add("left_elbow", -0.35, -0.2)
    add("right_elbow", 0.35, -0.2)
    add("left_wrist", -0.45, 0.05)
    add("right_wrist", 0.45, 0.05)

    knee = angles.get("knee") or {}
    if knee.get("left") and knee["left"] < 120:
        landmarks["left_knee"]["y"] = cy + 0.15 * scale
    if knee.get("right") and knee["right"] < 120:
        landmarks["right_knee"]["y"] = cy + 0.15 * scale

    for name in landmarks:
        landmarks[name]["x"] += rng.normal(0, 3)
        landmarks[name]["y"] += rng.normal(0, 3)

    return landmarks


def load_quality_dataset_from_csv(
    csv_path: str,
    pose_column: str = "label",
    score_column: str = "quality_score",
) -> Tuple[np.ndarray, np.ndarray, List[str]]:
    """
    Load CSV with angle features and either quality_score or pose label.

    If quality_score is missing, labels are computed via rule-based scoring.
    """
    df = pd.read_csv(csv_path)
    if pose_column not in df.columns:
        raise ValueError(f"CSV must contain '{pose_column}' column.")

    feature_cols = [
        c
        for c in df.columns
        if c not in (pose_column, score_column)
    ]
    if not feature_cols:
        raise ValueError("CSV must contain feature columns.")

    X = df[feature_cols].to_numpy(dtype=np.float32)
    if score_column in df.columns:
        y = df[score_column].to_numpy(dtype=np.float32)
    else:
        y = np.array(
            [
                compute_rule_based_quality_score(
                    _flat_row_to_angles(df.iloc[i][feature_cols], feature_cols),
                    str(df.iloc[i][pose_column]),
                )
                for i in range(len(df))
            ],
            dtype=np.float32,
        )

    return X, y, feature_cols


def _flat_row_to_angles(row: pd.Series, feature_cols: List[str]) -> Dict:
    """Rebuild nested angles dict from flat CSV feature columns."""
    angles: Dict = {
        "knee": {},
        "elbow": {},
        "shoulder": {},
        "hip": {},
        "spine": None,
    }
    for col in feature_cols:
        val = row[col]
        if pd.isna(val):
            continue
        if col == "spine":
            angles["spine"] = float(val)
        elif "_" in col:
            joint, side = col.split("_", 1)
            if joint in angles and isinstance(angles[joint], dict):
                angles[joint][side] = float(val)
    return angles


def train_quality_model(
    csv_path: Optional[str] = None,
    model_path: str = MODEL_PATH,
    synthetic_samples: int = 150,
) -> Dict:
    """Train RandomForestRegressor and persist model bundle."""
    if csv_path and os.path.exists(csv_path):
        print(f"[INFO] Loading training data from {csv_path}")
        X, y, feature_order = load_quality_dataset_from_csv(csv_path)
        if len(X) < 30:
            print(
                f"[WARN] CSV has only {len(X)} rows; using synthetic data instead."
            )
            X, y, feature_order = generate_synthetic_dataset(
                samples_per_pose=synthetic_samples
            )
    else:
        print("[INFO] Generating synthetic training data from POSE_RULES...")
        X, y, feature_order = generate_synthetic_dataset(samples_per_pose=synthetic_samples)

    print(f"[INFO] Training samples: {len(X)}, features: {len(feature_order)}")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    regressor = RandomForestRegressor(
        n_estimators=200,
        max_depth=16,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
    )
    print("[INFO] Training RandomForestRegressor...")
    regressor.fit(X_train_scaled, y_train)

    y_pred = regressor.predict(X_test_scaled)
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)
    print(f"[RESULT] Test MAE: {mae:.2f} | R²: {r2:.3f}")

    bundle = {
        "model": regressor,
        "scaler": scaler,
        "feature_order": feature_order,
        "model_type": "quality_regressor",
    }
    dump(bundle, model_path)
    print(f"[INFO] Saved quality model to: {model_path}")
    return bundle


class QualityPredictor:
    """
    Runtime pose quality prediction.

    Landmarks → feature extraction → RandomForest quality score (0–100).
    """

    def __init__(self, model_path: str = MODEL_PATH, auto_train: bool = True):
        self.model_path = model_path
        self.auto_train = auto_train
        self._bundle: Optional[Dict] = None

    def ensure_model(self) -> bool:
        """Load model from disk or train a default model if missing."""
        if self._bundle is not None:
            return True
        if os.path.exists(self.model_path):
            try:
                self._bundle = load(self.model_path)
                return True
            except Exception:
                self._bundle = None
        if self.auto_train:
            train_quality_model(model_path=self.model_path)
            try:
                self._bundle = load(self.model_path)
                return True
            except Exception:
                return False
        return False

    @property
    def is_available(self) -> bool:
        return self.ensure_model() and self._bundle is not None

    def predict(
        self,
        landmarks: Dict,
        angles: Dict,
        pose_name: str = "Unknown",
    ) -> Dict:
        """
        Predict pose quality score and model confidence.

        Returns:
            score (0–100), confidence (0–100), available (bool)
        """
        if not self.ensure_model():
            rule_score = compute_rule_based_quality_score(angles, pose_name)
            return {
                "score": rule_score,
                "confidence": 0.0,
                "available": False,
                "source": "rule_fallback",
            }

        feature_order = self._bundle.get("feature_order", DEFAULT_FEATURE_ORDER)
        vec, _ = extract_features(landmarks, angles, feature_order)
        scaler = self._bundle.get("scaler")
        model = self._bundle.get("model")

        if scaler is None or model is None:
            rule_score = compute_rule_based_quality_score(angles, pose_name)
            return {
                "score": rule_score,
                "confidence": 0.0,
                "available": False,
                "source": "rule_fallback",
            }

        vec_scaled = scaler.transform(vec)
        tree_preds = np.array(
            [tree.predict(vec_scaled)[0] for tree in model.estimators_]
        )
        score = float(np.mean(tree_preds))
        score = round(float(np.clip(score, 0.0, 100.0)), 1)

        std = float(np.std(tree_preds))
        visibility = np.mean(
            [
                landmarks[k]["visibility"]
                for k in LANDMARK_KEYS
                if k in landmarks and landmarks[k].get("visibility") is not None
            ]
            or [0.0]
        )
        tree_confidence = max(0.0, 1.0 - std / 25.0)
        confidence = round((0.65 * tree_confidence + 0.35 * visibility) * 100.0, 1)

        return {
            "score": score,
            "confidence": confidence,
            "available": True,
            "source": "ml",
        }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Train yoga pose quality regressor (RandomForest)."
    )
    parser.add_argument(
        "--csv-path",
        default=None,
        help="Optional CSV with angle features and label/quality_score.",
    )
    parser.add_argument(
        "--model-path",
        default=MODEL_PATH,
        help="Output path for saved model bundle.",
    )
    parser.add_argument(
        "--synthetic-samples",
        type=int,
        default=150,
        help="Samples per pose when training without CSV.",
    )
    args = parser.parse_args()
    train_quality_model(
        csv_path=args.csv_path,
        model_path=args.model_path,
        synthetic_samples=args.synthetic_samples,
    )


if __name__ == "__main__":
    main()
