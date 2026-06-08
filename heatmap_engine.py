"""
Body heatmap scoring engine.

Maps pose evaluation (angle deviations vs POSE_RULES + landmark alignment)
to seven body regions, scores each 0-100, and renders visual heatmap overlays.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from angle_utils import calculate_all_angles
from pose_rules import get_angle_deviation, get_pose_rules

BODY_REGIONS = [
    "Head",
    "Neck",
    "Shoulders",
    "Arms",
    "Back",
    "Hips",
    "Legs",
]

REGION_LANDMARKS: Dict[str, List[str]] = {
    "Head": ["nose"],
    "Neck": ["nose", "left_shoulder", "right_shoulder"],
    "Shoulders": ["left_shoulder", "right_shoulder"],
    "Arms": ["left_elbow", "right_elbow", "left_wrist", "right_wrist"],
    "Back": ["left_shoulder", "right_shoulder", "left_hip", "right_hip"],
    "Hips": ["left_hip", "right_hip"],
    "Legs": ["left_knee", "right_knee", "left_ankle", "right_ankle"],
}

JOINT_TO_REGION = {
    "knee": "Legs",
    "elbow": "Arms",
    "shoulder": "Shoulders",
    "hip": "Hips",
    "spine": "Back",
}


class HeatmapEngine:
    """Computes body-region scores and draws heatmap overlays."""

    def __init__(self, deviation_penalty: float = 2.5):
        self.deviation_penalty = deviation_penalty

    def compute_region_report(
        self,
        landmarks: Dict,
        angles: Dict,
        pose_name: str,
    ) -> Dict:
        """Build heatmap report for one frame."""
        rules = get_pose_rules(pose_name) if pose_name and pose_name != "Unknown" else None
        region_deviations: Dict[str, List[float]] = {r: [] for r in BODY_REGIONS}

        if rules:
            self._collect_angle_deviations(angles, rules, region_deviations)
        self._collect_landmark_deviations(landmarks, region_deviations)

        regions: List[Dict] = []
        for name in BODY_REGIONS:
            devs = region_deviations[name]
            score = self._deviations_to_score(devs)
            regions.append(
                {
                    "region": name,
                    "score": score,
                    "measurements": len(devs),
                    "avg_deviation": round(sum(devs) / len(devs), 2) if devs else 0.0,
                }
            )

        self._apply_loss_contributions(regions)
        overall = self._compute_overall_score(regions)
        weakest = min(regions, key=lambda x: x["score"]) if regions else None

        return {
            "overall_score": overall,
            "pose_name": pose_name,
            "regions": regions,
            "weakest_region": weakest["region"] if weakest else None,
        }

    def analyze_session(
        self,
        frames: List[Dict],
        default_pose: str = "Unknown",
    ) -> Dict:
        """Aggregate region scores across recorded session frames."""
        if not frames:
            empty = [{"region": r, "score": 0.0, "loss_contribution": 0.0} for r in BODY_REGIONS]
            return {
                "overall_score": 0.0,
                "regions": empty,
                "frame_count": 0,
                "weakest_region": None,
                "representative_frame_index": 0,
                "per_frame_reports": [],
            }

        accumulated: Dict[str, List[float]] = {r: [] for r in BODY_REGIONS}
        reports: List[Dict] = []

        for frame in frames:
            landmarks = frame.get("landmarks") or {}
            pose = frame.get("pose_name") or default_pose
            angles = calculate_all_angles(landmarks) if landmarks else {}
            for joint in ("knee", "elbow", "shoulder", "hip"):
                if angles.get(joint) is None:
                    angles[joint] = {}
            report = self.compute_region_report(landmarks, angles, pose)
            reports.append(report)
            for row in report["regions"]:
                accumulated[row["region"]].append(row["score"])

        regions: List[Dict] = []
        for name in BODY_REGIONS:
            scores = accumulated[name]
            avg = round(sum(scores) / len(scores), 1) if scores else 0.0
            regions.append({"region": name, "score": avg, "measurements": len(scores)})

        self._apply_loss_contributions(regions)
        overall = round(sum(r["score"] for r in regions) / len(regions), 1)
        weakest = min(regions, key=lambda x: x["score"])
        rep_idx = min(range(len(reports)), key=lambda i: reports[i]["overall_score"]) if reports else 0

        return {
            "overall_score": overall,
            "regions": regions,
            "weakest_region": weakest["region"],
            "frame_count": len(frames),
            "representative_frame_index": rep_idx,
            "per_frame_reports": reports,
        }

    def draw_heatmap_overlay(
        self,
        frame: np.ndarray,
        landmarks: Dict,
        region_report: Dict,
        alpha: float = 0.45,
    ) -> np.ndarray:
        """Draw semi-transparent region highlights (red=weak, green=strong)."""
        if frame is None or not landmarks or not region_report:
            return frame

        output = frame.copy()
        overlay = frame.copy()
        region_scores = {r["region"]: r["score"] for r in region_report.get("regions", [])}

        for region_name, keys in REGION_LANDMARKS.items():
            score = region_scores.get(region_name, 100.0)
            color = self._score_to_bgr(score)
            radius = self._region_radius(region_name)

            if region_name == "Back":
                self._draw_torso_zone(overlay, landmarks, color)
            elif region_name == "Neck":
                self._draw_neck_zone(overlay, landmarks, color, radius)
            else:
                for key in keys:
                    lm = landmarks.get(key)
                    if lm and lm.get("visibility", 0) > 0.4:
                        cv2.circle(overlay, (int(lm["x"]), int(lm["y"])), radius, color, -1)

        cv2.addWeighted(overlay, alpha, output, 1 - alpha, 0, output)
        self._draw_region_legend(output, region_scores)
        return output

    def format_region_table(self, report: Dict) -> str:
        """Text table: Body Region | Score | Loss %"""
        lines = [
            f"{'Body Region':<14} | {'Score':>6} | {'Loss %':>7}",
            "-" * 34,
            f"{'Overall':<14} | {report.get('overall_score', 0):>5.1f}% |",
            "-" * 34,
        ]
        for row in report.get("regions", []):
            lines.append(
                f"{row['region']:<14} | {row['score']:>5.1f}% | "
                f"{row.get('loss_contribution', 0):>6.1f}%"
            )
        if report.get("weakest_region"):
            lines.extend(["", f"Weakest region: {report['weakest_region']}"])
        return "\n".join(lines)

    def render_body_canvas(
        self,
        landmarks: Dict,
        region_report: Dict,
        width: int = 480,
        height: int = 520,
    ) -> np.ndarray:
        """Render heatmap + skeleton on blank canvas."""
        from skeleton_drawer import SkeletonDrawer

        canvas = np.full((height, width, 3), 30, dtype=np.uint8)
        scaled = self._fit_landmarks_to_canvas(landmarks, width, height)
        canvas = self.draw_heatmap_overlay(canvas, scaled, region_report, alpha=0.5)
        return SkeletonDrawer().draw_skeleton(canvas, scaled)

    def _collect_angle_deviations(
        self, angles: Dict, rules: Dict, region_deviations: Dict[str, List[float]]
    ) -> None:
        for joint, rule in rules.items():
            region = JOINT_TO_REGION.get(joint)
            if not region:
                continue
            current = angles.get(joint)
            if current is None:
                continue
            if isinstance(rule, dict):
                for side, target_range in rule.items():
                    if not isinstance(current, dict):
                        continue
                    dev = get_angle_deviation(current.get(side), target_range)
                    if dev is not None and dev > 0:
                        region_deviations[region].append(dev)
            else:
                if not isinstance(current, dict):
                    dev = get_angle_deviation(current, rule)
                    if dev is not None and dev > 0:
                        region_deviations[region].append(dev)

    def _collect_landmark_deviations(
        self, landmarks: Dict, region_deviations: Dict[str, List[float]]
    ) -> None:
        if not landmarks:
            return
        nose = landmarks.get("nose")
        left_sh = landmarks.get("left_shoulder")
        right_sh = landmarks.get("right_shoulder")
        left_hip = landmarks.get("left_hip")
        right_hip = landmarks.get("right_hip")
        scale = self._torso_scale(landmarks)

        if nose:
            vis_penalty = max(0, (0.65 - nose.get("visibility", 0)) * 30)
            if vis_penalty > 0:
                region_deviations["Head"].append(vis_penalty)

        if nose and left_hip and right_hip and scale > 0:
            hip_mid_x = (left_hip["x"] + right_hip["x"]) / 2
            offset = abs(nose["x"] - hip_mid_x) / scale
            if offset > 0.08:
                region_deviations["Head"].append(offset * 40)
                region_deviations["Neck"].append(offset * 35)

        if left_sh and right_sh and scale > 0:
            drop = abs(left_sh["y"] - right_sh["y"]) / scale
            if drop > 0.05:
                region_deviations["Shoulders"].append(drop * 50)
                region_deviations["Neck"].append(drop * 30)

        if left_hip and right_hip and scale > 0:
            tilt = abs(left_hip["y"] - right_hip["y"]) / scale
            if tilt > 0.04:
                region_deviations["Hips"].append(tilt * 45)
                region_deviations["Legs"].append(tilt * 25)

    def _deviations_to_score(self, deviations: List[float]) -> float:
        if not deviations:
            return 100.0
        avg = sum(deviations) / len(deviations)
        return round(max(0.0, min(100.0, 100.0 - avg * self.deviation_penalty)), 1)

    def _apply_loss_contributions(self, regions: List[Dict]) -> None:
        losses = {r["region"]: max(0.0, 100.0 - r["score"]) for r in regions}
        total_loss = sum(losses.values())
        for row in regions:
            row["loss_contribution"] = (
                0.0 if total_loss <= 0 else round((losses[row["region"]] / total_loss) * 100.0, 1)
            )

    @staticmethod
    def _compute_overall_score(regions: List[Dict]) -> float:
        if not regions:
            return 0.0
        return round(sum(r["score"] for r in regions) / len(regions), 1)

    @staticmethod
    def _score_to_bgr(score: float) -> Tuple[int, int, int]:
        if score >= 80:
            return (80, 220, 80)
        if score >= 60:
            return (0, 220, 255)
        if score >= 40:
            return (0, 140, 255)
        return (60, 60, 255)

    @staticmethod
    def _region_radius(region: str) -> int:
        return {"Head": 22, "Neck": 18, "Shoulders": 26, "Arms": 20, "Hips": 24, "Legs": 22}.get(region, 20)

    def _draw_torso_zone(self, frame: np.ndarray, landmarks: Dict, color: Tuple[int, int, int]) -> None:
        pts = []
        for key in ("left_shoulder", "right_shoulder", "left_hip", "right_hip"):
            lm = landmarks.get(key)
            if lm and lm.get("visibility", 0) > 0.4:
                pts.append((int(lm["x"]), int(lm["y"])))
        if len(pts) >= 3:
            cv2.fillConvexPoly(frame, np.array(pts, dtype=np.int32), color)

    def _draw_neck_zone(
        self, frame: np.ndarray, landmarks: Dict, color: Tuple[int, int, int], radius: int
    ) -> None:
        nose = landmarks.get("nose")
        left_sh = landmarks.get("left_shoulder")
        right_sh = landmarks.get("right_shoulder")
        if nose and left_sh and right_sh:
            mid_x = int((left_sh["x"] + right_sh["x"]) / 2)
            mid_y = int((left_sh["y"] + right_sh["y"]) / 2)
            cv2.line(frame, (int(nose["x"]), int(nose["y"])), (mid_x, mid_y), color, radius)

    def _draw_region_legend(self, frame: np.ndarray, region_scores: Dict[str, float]) -> None:
        y = 22
        for region in BODY_REGIONS:
            score = region_scores.get(region, 0)
            cv2.circle(frame, (14, y), 6, self._score_to_bgr(score), -1)
            cv2.putText(
                frame, f"{region}: {score:.0f}%", (26, y + 5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, (240, 240, 240), 1,
            )
            y += 18

    @staticmethod
    def _torso_scale(landmarks: Dict) -> float:
        left_sh = landmarks.get("left_shoulder")
        right_sh = landmarks.get("right_shoulder")
        left_hip = landmarks.get("left_hip")
        right_hip = landmarks.get("right_hip")
        if not all([left_sh, right_sh, left_hip, right_hip]):
            return 1.0
        sy = (left_sh["y"] + right_sh["y"]) / 2
        hy = (left_hip["y"] + right_hip["y"]) / 2
        return max(abs(sy - hy), 1.0)

    @staticmethod
    def _fit_landmarks_to_canvas(landmarks: Dict, width: int, height: int) -> Dict:
        if not landmarks:
            return {}
        xs = [lm["x"] for lm in landmarks.values()]
        ys = [lm["y"] for lm in landmarks.values()]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        body_w = max(max_x - min_x, 1.0)
        body_h = max(max_y - min_y, 1.0)
        margin = 0.12
        scale = min(width * (1 - 2 * margin) / body_w, height * (1 - 2 * margin) / body_h)
        cx, cy = (min_x + max_x) / 2, (min_y + max_y) / 2
        scaled = {}
        for name, lm in landmarks.items():
            scaled[name] = {
                "x": (lm["x"] - cx) * scale + width / 2,
                "y": (lm["y"] - cy) * scale + height / 2,
                "z": lm.get("z", 0),
                "visibility": lm.get("visibility", 1.0),
            }
        return scaled
