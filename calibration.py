"""
Webcam calibration checks for live pose sessions.

Evaluates three conditions before intensive guidance starts:
- key-joint visibility quality
- body centering in frame
- approximate camera distance based on body bounding-box ratio
"""

from __future__ import annotations

from typing import Dict, Tuple


class CalibrationSystem:
    """Evaluate neutral standing readiness for webcam sessions."""

    KEY_POINTS = (
        "nose",
        "left_shoulder",
        "right_shoulder",
        "left_hip",
        "right_hip",
        "left_knee",
        "right_knee",
        "left_ankle",
        "right_ankle",
    )

    def __init__(self, min_visibility: float = 0.55):
        self.min_visibility = min_visibility

    def assess(self, landmarks: Dict, frame_shape: Tuple[int, int, int]) -> Dict:
        """Return calibration status and directional guidance."""
        if not landmarks:
            return {
                "ok": False,
                "messages": ["No body detected. Step into camera view."],
            }

        h, w = frame_shape[:2]
        messages = []

        vis_values = [
            landmarks[k]["visibility"]
            for k in self.KEY_POINTS
            if k in landmarks and "visibility" in landmarks[k]
        ]
        avg_visibility = sum(vis_values) / len(vis_values) if vis_values else 0.0
        if avg_visibility < self.min_visibility:
            messages.append("Increase lighting and keep full body visible.")

        xs = [pt["x"] for pt in landmarks.values()]
        ys = [pt["y"] for pt in landmarks.values()]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        body_w = max(1.0, max_x - min_x)
        body_h = max(1.0, max_y - min_y)

        center_x = (min_x + max_x) / 2.0
        frame_center_x = w / 2.0
        offset_ratio = (center_x - frame_center_x) / max(1.0, w)
        if offset_ratio < -0.12:
            messages.append("Move slightly to the right.")
        elif offset_ratio > 0.12:
            messages.append("Move slightly to the left.")

        body_ratio = (body_w * body_h) / float(w * h)
        if body_ratio < 0.18:
            messages.append("Camera too far. Step closer.")
        elif body_ratio > 0.72:
            messages.append("Camera too close. Step back.")

        if not messages:
            messages.append("Calibration complete. Great alignment.")

        return {
            "ok": len(messages) == 1 and messages[0].startswith("Calibration complete"),
            "messages": messages,
            "avg_visibility": avg_visibility,
            "body_ratio": body_ratio,
        }

