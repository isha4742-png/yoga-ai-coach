"""
Intelligent form error detection module.

Analyzes MediaPipe landmarks and joint angles to identify common posture mistakes.
Returns structured errors with name, severity, and correction suggestions.

Designed for integration with FeedbackEngine without replacing rule-based flows.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from pose_rules import get_angle_deviation, get_pose_rules

# Canonical error categories
ERROR_BENT_KNEE = "Bent Knee"
ERROR_ROUNDED_BACK = "Rounded Back"
ERROR_DROPPED_SHOULDER = "Dropped Shoulder"
ERROR_LEANING_TORSO = "Leaning Torso"
ERROR_POOR_BALANCE = "Poor Balance"

BALANCE_POSES = frozenset({"Tree Pose", "Mountain Pose", "Warrior II"})


class FormErrorDetector:
    """
    Detects posture mistakes from landmarks + angles.

    Pipeline:
        landmarks + angles + pose_name
        → joint / alignment checks
        → structured error list
    """

    def __init__(
        self,
        shoulder_drop_ratio: float = 0.06,
        torso_lean_ratio: float = 0.10,
        balance_offset_ratio: float = 0.14,
    ):
        self.shoulder_drop_ratio = shoulder_drop_ratio
        self.torso_lean_ratio = torso_lean_ratio
        self.balance_offset_ratio = balance_offset_ratio

    def detect(
        self,
        landmarks: Dict,
        angles: Dict,
        pose_name: str,
    ) -> List[Dict]:
        """
        Run all form error detectors.

        Returns:
            List of dicts with keys:
                error_name, severity, correction_suggestion, details (optional)
        """
        if not pose_name or pose_name == "Unknown":
            return []

        rules = get_pose_rules(pose_name)
        if not rules:
            return []

        errors: List[Dict] = []
        errors.extend(self._detect_bent_knee(angles, rules))
        errors.extend(self._detect_rounded_back(angles, rules, pose_name))
        errors.extend(self._detect_dropped_shoulder(landmarks, angles, rules))
        errors.extend(self._detect_leaning_torso(landmarks, angles, rules, pose_name))
        errors.extend(self._detect_poor_balance(landmarks, angles, pose_name, rules))

        return self._dedupe_errors(errors)

    @staticmethod
    def format_error_message(error: Dict) -> str:
        """Format a structured error for display or TTS."""
        name = error.get("error_name", "Form Error")
        severity = error.get("severity", "medium")
        suggestion = error.get("correction_suggestion", "")
        return f"[{severity}] {name}: {suggestion}"

    @staticmethod
    def _dedupe_errors(errors: List[Dict]) -> List[Dict]:
        seen = set()
        unique: List[Dict] = []
        for err in errors:
            key = err.get("error_name", "")
            if key in seen:
                continue
            seen.add(key)
            unique.append(err)
        return unique

    @staticmethod
    def _severity_from_deviation(deviation: float, low: float = 5.0, high: float = 15.0) -> str:
        if deviation >= high:
            return "high"
        if deviation >= low:
            return "medium"
        return "low"

    def _detect_bent_knee(self, angles: Dict, rules: Dict) -> List[Dict]:
        """Knee over-flexed or bent when the pose expects a straight leg."""
        errors: List[Dict] = []
        knee_angles = angles.get("knee") or {}
        knee_rules = rules.get("knee") or {}

        for side in ("left", "right"):
            angle = knee_angles.get(side)
            target = knee_rules.get(side)
            if angle is None or not target:
                continue

            low, high = target
            deviation = get_angle_deviation(angle, target)
            if deviation is None or deviation <= 0:
                continue

            # Leg should be straight but is bent
            if low >= 170 and angle < low:
                sev = self._severity_from_deviation(deviation)
                errors.append(
                    {
                        "error_name": ERROR_BENT_KNEE,
                        "severity": sev,
                        "correction_suggestion": (
                            f"Straighten your {side} knee  - keep the leg active and long."
                        ),
                        "details": f"{side} knee at {angle:.1f}° (target {low}-{high}°)",
                    }
                )
            # Leg should be bent (warrior/lunge) but bent too much
            elif high < 140 and angle < low:
                sev = self._severity_from_deviation(deviation)
                errors.append(
                    {
                        "error_name": ERROR_BENT_KNEE,
                        "severity": sev,
                        "correction_suggestion": (
                            f"Adjust {side} knee bend  - stack knee over ankle, not past toes."
                        ),
                        "details": f"{side} knee at {angle:.1f}° (target {low}-{high}°)",
                    }
                )
            # Leg should be bent but is too straight
            elif high < 140 and angle > high:
                errors.append(
                    {
                        "error_name": ERROR_BENT_KNEE,
                        "severity": "medium",
                        "correction_suggestion": (
                            f"Bend your {side} knee deeper to reach the pose angle."
                        ),
                        "details": f"{side} knee at {angle:.1f}° (target {low}-{high}°)",
                    }
                )

        return errors[:2]

    def _detect_rounded_back(
        self, angles: Dict, rules: Dict, pose_name: str
    ) -> List[Dict]:
        """Excessive spinal flexion or rounding outside pose-specific range."""
        spine = angles.get("spine")
        target = rules.get("spine")
        if spine is None or not target:
            return []

        low, high = target
        deviation = get_angle_deviation(spine, target)
        if deviation is None or deviation <= 0:
            return []

        # Vertical / upright poses  - rounding or collapsing forward
        if low >= 80 and spine < low:
            sev = self._severity_from_deviation(deviation)
            return [
                {
                    "error_name": ERROR_ROUNDED_BACK,
                    "severity": sev,
                    "correction_suggestion": (
                        "Lengthen your spine  - lift the chest and avoid rounding the upper back."
                    ),
                    "details": f"spine {spine:.1f}° (target {low}-{high}°) in {pose_name}",
                }
            ]

        # Forward-fold poses (Downward Dog)  - too rounded / compressed
        if pose_name == "Downward Dog" and spine < low:
            return [
                {
                    "error_name": ERROR_ROUNDED_BACK,
                    "severity": "medium",
                    "correction_suggestion": (
                        "Press the hips up and lengthen the spine  - avoid rounding the back in Downward Dog."
                    ),
                    "details": f"spine {spine:.1f}° below target {low}°",
                }
            ]

        # Excessive backward arch when spine should stay neutral
        if high <= 100 and spine > high:
            return [
                {
                    "error_name": ERROR_ROUNDED_BACK,
                    "severity": "medium",
                    "correction_suggestion": (
                        "Neutralize your spine  - reduce arching and engage your core."
                    ),
                    "details": f"spine {spine:.1f}° above target {high}°",
                }
            ]

        return []

    def _detect_dropped_shoulder(
        self, landmarks: Dict, angles: Dict, rules: Dict
    ) -> List[Dict]:
        """Shoulder asymmetry  - one shoulder dropped relative to the other."""
        errors: List[Dict] = []

        left_lm = landmarks.get("left_shoulder")
        right_lm = landmarks.get("right_shoulder")
        torso_scale = self._torso_scale(landmarks)

        if left_lm and right_lm and torso_scale > 0:
            y_diff = abs(left_lm["y"] - right_lm["y"]) / torso_scale
            if y_diff >= self.shoulder_drop_ratio:
                dropped_side = "left" if left_lm["y"] > right_lm["y"] else "right"
                sev = "high" if y_diff >= self.shoulder_drop_ratio * 2 else "medium"
                errors.append(
                    {
                        "error_name": ERROR_DROPPED_SHOULDER,
                        "severity": sev,
                        "correction_suggestion": (
                            f"Level your shoulders  - lift the {dropped_side} shoulder "
                            "to match the other side."
                        ),
                        "details": f"shoulder height offset {y_diff:.2f} (normalized)",
                    }
                )

        shoulder_angles = angles.get("shoulder") or {}
        shoulder_rules = rules.get("shoulder") or {}
        left_a = shoulder_angles.get("left")
        right_a = shoulder_angles.get("right")
        if left_a is not None and right_a is not None:
            asymmetry = abs(left_a - right_a)
            if asymmetry >= 18:
                low_side = "left" if left_a < right_a else "right"
                errors.append(
                    {
                        "error_name": ERROR_DROPPED_SHOULDER,
                        "severity": self._severity_from_deviation(asymmetry, 18, 30),
                        "correction_suggestion": (
                            f"Raise your {low_side} arm to align both shoulders evenly."
                        ),
                        "details": f"shoulder angle asymmetry {asymmetry:.1f}°",
                    }
                )

        return errors[:1]

    def _detect_leaning_torso(
        self,
        landmarks: Dict,
        angles: Dict,
        rules: Dict,
        pose_name: str,
    ) -> List[Dict]:
        """Lateral or unintended forward/back torso lean."""
        errors: List[Dict] = []

        metrics = self._torso_metrics(landmarks)
        if metrics:
            hip_mid_x, shoulder_mid_x, torso_len = metrics
            if torso_len > 0:
                lateral = abs(shoulder_mid_x - hip_mid_x) / torso_len
                if lateral >= self.torso_lean_ratio:
                    lean_dir = "right" if shoulder_mid_x > hip_mid_x else "left"
                    # Triangle intentionally leans  - only flag if extreme
                    threshold = 0.18 if pose_name == "Triangle Pose" else self.torso_lean_ratio
                    if lateral >= threshold:
                        errors.append(
                            {
                                "error_name": ERROR_LEANING_TORSO,
                                "severity": self._severity_from_deviation(
                                    lateral * 100, 10, 18
                                ),
                                "correction_suggestion": (
                                    f"Center your torso  - you are leaning {lean_dir}. "
                                    "Stack shoulders over hips."
                                ),
                                "details": f"lateral offset ratio {lateral:.2f}",
                            }
                        )

        spine = angles.get("spine")
        target = rules.get("spine")
        if spine is not None and target and pose_name not in ("Triangle Pose", "Downward Dog"):
            low, high = target
            if spine < low:
                errors.append(
                    {
                        "error_name": ERROR_LEANING_TORSO,
                        "severity": "medium",
                        "correction_suggestion": (
                            "Reduce forward lean  - bring torso back over your foundation."
                        ),
                        "details": f"forward spine lean {spine:.1f}°",
                    }
                )
            elif spine > high and high <= 100:
                errors.append(
                    {
                        "error_name": ERROR_LEANING_TORSO,
                        "severity": "medium",
                        "correction_suggestion": (
                            "Reduce backward lean  - align ribs over pelvis."
                        ),
                        "details": f"backward spine lean {spine:.1f}°",
                    }
                )

        return errors[:1]

    def _detect_poor_balance(
        self,
        landmarks: Dict,
        angles: Dict,
        pose_name: str,
        rules: Dict,
    ) -> List[Dict]:
        """Weight distribution and stability issues."""
        errors: List[Dict] = []
        metrics = self._torso_metrics(landmarks)
        if not metrics:
            return errors

        hip_mid_x, _, torso_len = metrics
        nose = landmarks.get("nose")
        left_hip = landmarks.get("left_hip")
        right_hip = landmarks.get("right_hip")

        if nose and torso_len > 0:
            offset = abs(nose["x"] - hip_mid_x) / torso_len
            if offset >= self.balance_offset_ratio:
                direction = "right" if nose["x"] > hip_mid_x else "left"
                errors.append(
                    {
                        "error_name": ERROR_POOR_BALANCE,
                        "severity": self._severity_from_deviation(offset * 100, 14, 22),
                        "correction_suggestion": (
                            f"Shift weight toward center  - you are drifting {direction}. "
                            "Ground through both feet evenly."
                        ),
                        "details": f"head-hip offset ratio {offset:.2f}",
                    }
                )

        if left_hip and right_hip and torso_len > 0:
            hip_tilt = abs(left_hip["y"] - right_hip["y"]) / torso_len
            if hip_tilt >= 0.05:
                errors.append(
                    {
                        "error_name": ERROR_POOR_BALANCE,
                        "severity": "medium" if hip_tilt < 0.09 else "high",
                        "correction_suggestion": (
                            "Level your hips  - engage core muscles to stabilize the pelvis."
                        ),
                        "details": f"hip tilt ratio {hip_tilt:.2f}",
                    }
                )

        if pose_name == "Tree Pose":
            knee = angles.get("knee") or {}
            knee_rules = rules.get("knee") or {}
            for side in ("left", "right"):
                target = knee_rules.get(side)
                angle = knee.get(side)
                if not target or angle is None:
                    continue
                low, high = target
                # Standing leg should be straight
                if low >= 170 and angle < 168:
                    errors.append(
                        {
                            "error_name": ERROR_POOR_BALANCE,
                            "severity": "high",
                            "correction_suggestion": (
                                f"Stabilize on your {side} leg  - keep the standing knee straight "
                                "and gaze at a fixed point."
                            ),
                            "details": "Tree Pose standing leg instability",
                        }
                    )
                    break

        return errors[:1]

    @staticmethod
    def _torso_scale(landmarks: Dict) -> float:
        left_sh = landmarks.get("left_shoulder")
        right_sh = landmarks.get("right_shoulder")
        left_hip = landmarks.get("left_hip")
        right_hip = landmarks.get("right_hip")
        if not all([left_sh, right_sh, left_hip, right_hip]):
            return 1.0
        shoulder_mid_y = (left_sh["y"] + right_sh["y"]) / 2.0
        hip_mid_y = (left_hip["y"] + right_hip["y"]) / 2.0
        return max(abs(shoulder_mid_y - hip_mid_y), 1.0)

    @staticmethod
    def _torso_metrics(landmarks: Dict) -> Optional[Tuple[float, float, float]]:
        left_sh = landmarks.get("left_shoulder")
        right_sh = landmarks.get("right_shoulder")
        left_hip = landmarks.get("left_hip")
        right_hip = landmarks.get("right_hip")
        if not all([left_sh, right_sh, left_hip, right_hip]):
            return None
        hip_mid_x = (left_hip["x"] + right_hip["x"]) / 2.0
        shoulder_mid_x = (left_sh["x"] + right_sh["x"]) / 2.0
        torso_len = max(
            abs((left_sh["y"] + right_sh["y"]) / 2.0 - (left_hip["y"] + right_hip["y"]) / 2.0),
            1.0,
        )
        return hip_mid_x, shoulder_mid_x, torso_len
