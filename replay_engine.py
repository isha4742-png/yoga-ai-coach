"""
Session replay engine.

Loads recorded session frames from SessionStore and provides playback control
(play, pause, forward, backward) plus skeleton rendering for replay UI.
"""

from __future__ import annotations

from typing import Callable, Dict, List, Optional

import cv2
import numpy as np

from session_store import SessionStore
from skeleton_drawer import SkeletonDrawer


class ReplayEngine:
    """Playback controller for recorded yoga sessions."""

    def __init__(self, store: SessionStore, skeleton_drawer: Optional[SkeletonDrawer] = None):
        self._store = store
        self._drawer = skeleton_drawer or SkeletonDrawer()
        self._session: Optional[Dict] = None
        self._frames: List[Dict] = []
        self._index = 0
        self._is_playing = False
        self._play_job = None
        self._play_callback: Optional[Callable[[], None]] = None
        self._play_interval_ms = 500
        self._root = None

    @property
    def is_loaded(self) -> bool:
        return bool(self._frames)

    @property
    def is_playing(self) -> bool:
        return self._is_playing

    @property
    def frame_count(self) -> int:
        return len(self._frames)

    @property
    def current_index(self) -> int:
        return self._index

    def load_session(self, session_id: int) -> bool:
        """Load session metadata and frames from storage."""
        self.stop_playback()
        session = self._store.get_session(session_id)
        frames = self._store.get_frames(session_id)
        if not session or not frames:
            self._session = None
            self._frames = []
            self._index = 0
            return False
        self._session = session
        self._frames = frames
        self._index = 0
        return True

    def get_session_summary(self) -> Optional[Dict]:
        return self._session

    def get_current_frame(self) -> Optional[Dict]:
        if not self._frames:
            return None
        return self._frames[self._index]

    def step_forward(self) -> bool:
        if not self._frames:
            return False
        if self._index < len(self._frames) - 1:
            self._index += 1
            return True
        return False

    def step_backward(self) -> bool:
        if not self._frames:
            return False
        if self._index > 0:
            self._index -= 1
            return True
        return False

    def seek(self, index: int) -> None:
        if not self._frames:
            return
        self._index = max(0, min(index, len(self._frames) - 1))

    def render_current_frame(
        self,
        width: int = 640,
        height: int = 480,
    ) -> np.ndarray:
        """Render recorded skeleton and overlays for the current frame."""
        canvas = np.full((height, width, 3), 30, dtype=np.uint8)
        frame_data = self.get_current_frame()
        if not frame_data:
            cv2.putText(
                canvas,
                "No frame data",
                (20, height // 2),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (200, 200, 200),
                2,
            )
            return canvas

        landmarks = self._scale_landmarks_to_canvas(
            frame_data.get("landmarks", {}), width, height
        )
        canvas = self._drawer.draw_skeleton(canvas, landmarks)

        pose_name = frame_data.get("pose_name", "Unknown")
        accuracy = float(frame_data.get("accuracy_score", 0.0)) * 100.0
        cv2.putText(
            canvas,
            f"Pose: {pose_name}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2,
        )
        cv2.putText(
            canvas,
            f"Accuracy: {accuracy:.1f}%",
            (10, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 255),
            2,
        )
        cv2.putText(
            canvas,
            f"Frame {self._index + 1}/{len(self._frames)}",
            (10, height - 15),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (180, 180, 180),
            1,
        )
        return canvas

    def get_current_feedback_text(self) -> str:
        frame_data = self.get_current_frame()
        if not frame_data:
            return "No feedback available."
        feedback = frame_data.get("feedback", [])
        if not feedback:
            return "No feedback recorded for this frame."
        return "\n".join(f"• {msg}" for msg in feedback)

    def get_status_text(self) -> str:
        if not self._session:
            return "No session loaded"
        summary = self._session
        return (
            f"Session #{summary.get('id')} | {summary.get('session_type', '')} | "
            f"Pose: {summary.get('primary_pose', 'Unknown')} | "
            f"Avg Accuracy: {summary.get('avg_accuracy', 0):.1f}% | "
            f"Frames: {summary.get('frame_count', 0)}"
        )

    def start_playback(self, root, on_tick: Callable[[], None], interval_ms: int = 500) -> None:
        """Start auto-advance playback using Tkinter after scheduler."""
        if not self._frames:
            return
        self._root = root
        self._play_callback = on_tick
        self._play_interval_ms = interval_ms
        self._is_playing = True
        self._schedule_tick()

    def pause_playback(self) -> None:
        self._is_playing = False
        if self._root and self._play_job:
            self._root.after_cancel(self._play_job)
            self._play_job = None

    def stop_playback(self) -> None:
        self.pause_playback()
        self._play_callback = None

    def _schedule_tick(self) -> None:
        if not self._is_playing or not self._root:
            return

        def tick():
            if not self._is_playing:
                return
            if not self.step_forward():
                self._index = 0
            if self._play_callback:
                self._play_callback()
            if self._is_playing:
                self._play_job = self._root.after(self._play_interval_ms, tick)

        self._play_job = self._root.after(self._play_interval_ms, tick)

    @staticmethod
    def _scale_landmarks_to_canvas(landmarks: Dict, width: int, height: int) -> Dict:
        """Scale stored pixel landmarks to fit replay canvas."""
        if not landmarks:
            return {}
        xs = [lm["x"] for lm in landmarks.values()]
        ys = [lm["y"] for lm in landmarks.values()]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        body_w = max(max_x - min_x, 1.0)
        body_h = max(max_y - min_y, 1.0)
        margin = 0.12
        scale = min(
            width * (1 - 2 * margin) / body_w,
            height * (1 - 2 * margin) / body_h,
        )
        cx = (min_x + max_x) / 2
        cy = (min_y + max_y) / 2
        scaled = {}
        for name, lm in landmarks.items():
            scaled[name] = {
                "x": (lm["x"] - cx) * scale + width / 2,
                "y": (lm["y"] - cy) * scale + height / 2,
                "z": lm.get("z", 0),
                "visibility": lm.get("visibility", 1.0),
            }
        return scaled
