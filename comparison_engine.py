"""
Pose Comparison Engine

Compares user-detected landmarks against ideal reference pose landmarks loaded
from a configurable JSON file. Produces angle/alignment deltas, highlights
incorrect joints, and builds a side-by-side visualization (Reference | User).
"""

from __future__ import annotations

import json
import math
import os
from typing import Dict, List, Optional, Set, Tuple

import cv2
import numpy as np

from angle_utils import calculate_all_angles, get_point


class ComparisonEngine:
    """Modular pose comparison against stored reference landmark templates."""

    # Degrees: joint angle difference above this marks joint as incorrect.
    ANGLE_DIFF_THRESHOLD = 12.0
    # Degrees: shoulder/hip line tilt difference threshold.
    ALIGNMENT_DIFF_THRESHOLD = 8.0

    CONNECTIONS = [
        ("left_shoulder", "right_shoulder"),
        ("left_shoulder", "left_hip"),
        ("right_shoulder", "right_hip"),
        ("left_hip", "right_hip"),
        ("left_shoulder", "left_elbow"),
        ("left_elbow", "left_wrist"),
        ("right_shoulder", "right_elbow"),
        ("right_elbow", "right_wrist"),
        ("left_hip", "left_knee"),
        ("left_knee", "left_ankle"),
        ("right_hip", "right_knee"),
        ("right_knee", "right_ankle"),
    ]

    JOINT_LABELS = {
        "left_knee": "Left Knee",
        "right_knee": "Right Knee",
        "left_elbow": "Left Elbow",
        "right_elbow": "Right Elbow",
        "left_shoulder": "Left Shoulder",
        "right_shoulder": "Right Shoulder",
        "left_hip": "Left Hip",
        "right_hip": "Right Hip",
        "spine": "Spine",
    }

    def __init__(self, reference_path: str = None):
        from app_paths import resource_path

        self.reference_path = reference_path or resource_path(
            os.path.join("config", "reference_pose_landmarks.json")
        )
        self._reference_data = self._load_reference_data()

    def _load_reference_data(self) -> Dict:
        """Load reference landmark templates from JSON."""
        if not os.path.exists(self.reference_path):
            return {"poses": {}}
        with open(self.reference_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {"poses": {}}

    def get_available_poses(self) -> List[str]:
        """Return pose names that have reference landmark data."""
        poses = self._reference_data.get("poses", {})
        return sorted(poses.keys())

    def has_reference(self, pose_name: str) -> bool:
        return pose_name in self._reference_data.get("poses", {})

    def _normalized_to_pixel_landmarks(
        self, norm_landmarks: Dict, width: int, height: int
    ) -> Dict:
        """Convert normalized (0-1) landmarks to pixel coordinates."""
        pixel_landmarks = {}
        for name, lm in norm_landmarks.items():
            pixel_landmarks[name] = {
                "x": float(lm["x"]) * width,
                "y": float(lm["y"]) * height,
                "z": float(lm.get("z", 0.0)) * width,
                "visibility": float(lm.get("visibility", 1.0)),
            }
        return pixel_landmarks

    def get_reference_landmarks(
        self, pose_name: str, width: int, height: int
    ) -> Optional[Dict]:
        """Get reference landmarks scaled to frame dimensions."""
        pose_entry = self._reference_data.get("poses", {}).get(pose_name)
        if not pose_entry:
            return None
        norm = pose_entry.get("landmarks", {})
        if not norm:
            return None
        return self._normalized_to_pixel_landmarks(norm, width, height)

    @staticmethod
    def _line_tilt_degrees(landmarks: Dict, left_key: str, right_key: str) -> Optional[float]:
        """Angle of line between two landmarks relative to horizontal (degrees)."""
        left = get_point(landmarks, left_key)
        right = get_point(landmarks, right_key)
        if not left or not right:
            return None
        dx = right[0] - left[0]
        dy = right[1] - left[1]
        return math.degrees(math.atan2(dy, dx))

    @staticmethod
    def _signed_angle_diff(user_val: Optional[float], ref_val: Optional[float]) -> Optional[float]:
        if user_val is None or ref_val is None:
            return None
        return round(user_val - ref_val, 1)

    def compare(
        self,
        user_landmarks: Dict,
        pose_name: str,
        frame_width: int,
        frame_height: int,
    ) -> Dict:
        """
        Compare user pose to reference template.

        Returns dict with angle differences, alignment deltas, incorrect joints,
        formatted difference lines, and comparison score (0-100).
        """
        ref_landmarks = self.get_reference_landmarks(pose_name, frame_width, frame_height)
        if not ref_landmarks:
            return {
                "ok": False,
                "error": f"No reference landmarks for '{pose_name}'.",
                "pose_name": pose_name,
            }

        user_angles = calculate_all_angles(user_landmarks) or {}
        ref_angles = calculate_all_angles(ref_landmarks) or {}

        angle_differences: Dict[str, Dict[str, float]] = {}
        difference_lines: List[str] = []
        incorrect_joints: Set[str] = set()
        deviation_scores: List[float] = []

        for joint in ("knee", "elbow", "shoulder", "hip"):
            user_joint = user_angles.get(joint) or {}
            ref_joint = ref_angles.get(joint) or {}
            angle_differences[joint] = {}
            for side in ("left", "right"):
                diff = self._signed_angle_diff(user_joint.get(side), ref_joint.get(side))
                if diff is None:
                    continue
                angle_differences[joint][side] = diff
                label = self.JOINT_LABELS.get(f"{side}_{joint}", f"{side.title()} {joint.title()}")
                sign = "+" if diff > 0 else ""
                difference_lines.append(f"{label}: {sign}{diff:.0f}°")
                joint_key = f"{side}_{joint}"
                if abs(diff) > self.ANGLE_DIFF_THRESHOLD:
                    incorrect_joints.add(joint_key)
                deviation_scores.append(min(abs(diff), 45.0))

        spine_diff = self._signed_angle_diff(user_angles.get("spine"), ref_angles.get("spine"))
        if spine_diff is not None:
            angle_differences["spine"] = spine_diff
            sign = "+" if spine_diff > 0 else ""
            difference_lines.append(f"Spine: {sign}{spine_diff:.0f}°")
            if abs(spine_diff) > self.ANGLE_DIFF_THRESHOLD:
                incorrect_joints.add("spine")
            deviation_scores.append(min(abs(spine_diff), 45.0))

        shoulder_align_diff = self._signed_angle_diff(
            self._line_tilt_degrees(user_landmarks, "left_shoulder", "right_shoulder"),
            self._line_tilt_degrees(ref_landmarks, "left_shoulder", "right_shoulder"),
        )
        hip_align_diff = self._signed_angle_diff(
            self._line_tilt_degrees(user_landmarks, "left_hip", "right_hip"),
            self._line_tilt_degrees(ref_landmarks, "left_hip", "right_hip"),
        )
        knee_align_diff = None
        left_knee_d = angle_differences.get("knee", {}).get("left")
        right_knee_d = angle_differences.get("knee", {}).get("right")
        if left_knee_d is not None and right_knee_d is not None:
            knee_align_diff = round((left_knee_d + right_knee_d) / 2.0, 1)

        alignment_differences = {
            "shoulder": shoulder_align_diff,
            "hip": hip_align_diff,
            "knee": knee_align_diff,
        }

        if shoulder_align_diff is not None:
            sign = "+" if shoulder_align_diff > 0 else ""
            difference_lines.append(f"Shoulder Alignment: {sign}{shoulder_align_diff:.0f}°")
            if abs(shoulder_align_diff) > self.ALIGNMENT_DIFF_THRESHOLD:
                incorrect_joints.add("left_shoulder")
                incorrect_joints.add("right_shoulder")
            deviation_scores.append(min(abs(shoulder_align_diff), 30.0))

        if hip_align_diff is not None:
            sign = "+" if hip_align_diff > 0 else ""
            difference_lines.append(f"Hip Alignment: {sign}{hip_align_diff:.0f}°")
            if abs(hip_align_diff) > self.ALIGNMENT_DIFF_THRESHOLD:
                incorrect_joints.add("left_hip")
                incorrect_joints.add("right_hip")
            deviation_scores.append(min(abs(hip_align_diff), 30.0))

        if knee_align_diff is not None:
            sign = "+" if knee_align_diff > 0 else ""
            difference_lines.append(f"Knee Alignment: {sign}{knee_align_diff:.0f}°")

        comparison_score = self._compute_score(deviation_scores)

        return {
            "ok": True,
            "pose_name": pose_name,
            "reference_landmarks": ref_landmarks,
            "user_angles": user_angles,
            "reference_angles": ref_angles,
            "angle_differences": angle_differences,
            "alignment_differences": alignment_differences,
            "difference_lines": difference_lines,
            "incorrect_joints": sorted(incorrect_joints),
            "comparison_score": comparison_score,
        }

    @staticmethod
    def _compute_score(deviation_scores: List[float]) -> float:
        """Map average deviation to a 0-100 similarity score."""
        if not deviation_scores:
            return 0.0
        avg_dev = sum(deviation_scores) / len(deviation_scores)
        score = max(0.0, 100.0 - (avg_dev * 2.0))
        return round(min(100.0, score), 1)

    def _draw_skeleton(
        self,
        frame: np.ndarray,
        landmarks: Dict,
        incorrect_joints: Optional[Set[str]] = None,
        default_color: Tuple[int, int, int] = (255, 0, 0),
        joint_color: Tuple[int, int, int] = (0, 255, 0),
        error_color: Tuple[int, int, int] = (0, 0, 255),
    ) -> np.ndarray:
        """Draw skeleton; highlight incorrect joints in red."""
        incorrect_joints = incorrect_joints or set()
        out = frame.copy()

        for start_key, end_key in self.CONNECTIONS:
            p1 = get_point(landmarks, start_key)
            p2 = get_point(landmarks, end_key)
            if p1 and p2:
                color = error_color if (
                    start_key in incorrect_joints or end_key in incorrect_joints
                ) else default_color
                cv2.line(out, p1, p2, color, 2)

        for key, lm in landmarks.items():
            if lm.get("visibility", 0) <= 0.5:
                continue
            pt = (int(lm["x"]), int(lm["y"]))
            color = error_color if key in incorrect_joints else joint_color
            cv2.circle(out, pt, 6, color, -1)
            cv2.circle(out, pt, 7, (255, 255, 255), 1)

        return out

    def build_side_by_side(
        self,
        user_frame: np.ndarray,
        user_landmarks: Dict,
        pose_name: str,
        comparison: Dict,
        panel_height: int = 480,
    ) -> np.ndarray:
        """
        Build side-by-side image: Reference Pose | User Pose.

        Args:
            user_frame: BGR frame with user visible.
            user_landmarks: Detected user landmarks (pixel coords).
            pose_name: Reference pose name.
            comparison: Result from compare().
            panel_height: Output panel height in pixels.
        """
        h, w = user_frame.shape[:2]
        panel_width = int(panel_height * (w / max(h, 1)))

        ref_landmarks = comparison.get("reference_landmarks")
        if not ref_landmarks:
            ref_landmarks = self.get_reference_landmarks(pose_name, w, h)

        incorrect = set(comparison.get("incorrect_joints", []))

        # Reference panel (dark background)
        ref_panel = np.full((panel_height, panel_width, 3), 30, dtype=np.uint8)
        ref_scaled = self._landmarks_to_panel(ref_landmarks, panel_width, panel_height)
        ref_panel = self._draw_skeleton(
            ref_panel,
            ref_scaled,
            incorrect_joints=set(),
            default_color=(0, 200, 255),
            joint_color=(0, 255, 180),
        )
        cv2.putText(
            ref_panel,
            "Reference Pose",
            (10, 28),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 255, 255),
            2,
        )
        cv2.putText(
            ref_panel,
            pose_name,
            (10, 56),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (200, 200, 200),
            1,
        )

        # User panel
        user_resized = cv2.resize(user_frame, (panel_width, panel_height))
        user_scaled = self._landmarks_to_panel(user_landmarks, panel_width, panel_height)
        user_panel = self._draw_skeleton(
            user_resized,
            user_scaled,
            incorrect_joints=incorrect,
            default_color=(255, 0, 0),
            joint_color=(0, 255, 0),
            error_color=(0, 0, 255),
        )
        cv2.putText(
            user_panel,
            "Your Pose",
            (10, 28),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 255, 255),
            2,
        )
        score = comparison.get("comparison_score", 0)
        cv2.putText(
            user_panel,
            f"Match Score: {score:.1f}%",
            (10, 56),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (0, 255, 255) if score >= 70 else (0, 165, 255),
            1,
        )

        return np.hstack([ref_panel, user_panel])

    @staticmethod
    def _landmarks_to_panel(
        landmarks: Dict, panel_width: int, panel_height: int
    ) -> Dict:
        """Scale landmarks to fit a fixed panel size preserving aspect."""
        if not landmarks:
            return {}
        xs = [lm["x"] for lm in landmarks.values()]
        ys = [lm["y"] for lm in landmarks.values()]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        body_w = max(max_x - min_x, 1.0)
        body_h = max(max_y - min_y, 1.0)
        margin = 0.1
        scale = min(
            panel_width * (1 - 2 * margin) / body_w,
            panel_height * (1 - 2 * margin) / body_h,
        )
        cx = (min_x + max_x) / 2
        cy = (min_y + max_y) / 2
        out = {}
        for name, lm in landmarks.items():
            out[name] = {
                "x": (lm["x"] - cx) * scale + panel_width / 2,
                "y": (lm["y"] - cy) * scale + panel_height / 2,
                "z": lm.get("z", 0),
                "visibility": lm.get("visibility", 1.0),
            }
        return out

    def format_report(self, comparison: Dict) -> str:
        """Build human-readable comparison report text."""
        if not comparison.get("ok"):
            return comparison.get("error", "Comparison unavailable.")

        lines = [
            f"Pose: {comparison['pose_name']}",
            f"Comparison Score: {comparison['comparison_score']:.1f}%",
            "",
            "Angle Differences (User - Reference):",
        ]
        if comparison.get("difference_lines"):
            for item in comparison["difference_lines"]:
                lines.append(f"  • {item}")
        else:
            lines.append("  • No comparable angles detected.")

        incorrect = comparison.get("incorrect_joints", [])
        if incorrect:
            labels = [self.JOINT_LABELS.get(j, j) for j in incorrect]
            lines.append("")
            lines.append("Highlighted Joints (needs correction):")
            for label in labels:
                lines.append(f"  • {label}")

        return "\n".join(lines)
