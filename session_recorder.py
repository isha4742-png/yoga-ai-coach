"""
Session recording orchestration.

Records pose snapshots during webcam or image analysis sessions.
Depends on SessionStore for persistence (Dependency Inversion).
"""

from __future__ import annotations

import time
from typing import Dict, List, Optional

from session_store import SessionStore


class SessionRecorder:
    """Captures frame-level yoga session data with throttling."""

    def __init__(
        self,
        store: SessionStore,
        record_interval_sec: float = 0.5,
    ):
        self._store = store
        self._record_interval_sec = record_interval_sec
        self._active_session_id: Optional[int] = None
        self._frame_counter = 0
        self._last_record_time = 0.0

    @property
    def is_recording(self) -> bool:
        return self._active_session_id is not None

    @property
    def active_session_id(self) -> Optional[int]:
        return self._active_session_id

    def start(self, session_type: str, user_email: Optional[str] = None) -> int:
        """Begin a new recording session."""
        if self.is_recording:
            self.stop()
        self._active_session_id = self._store.create_session(session_type, user_email)
        self._frame_counter = 0
        self._last_record_time = 0.0
        return self._active_session_id

    def record_snapshot(
        self,
        pose_name: str,
        accuracy_score: float,
        landmarks: Dict,
        feedback_messages: List[str],
        force: bool = False,
    ) -> bool:
        """
        Record one frame if interval elapsed or force=True.

        accuracy_score expected in 0-1 range (stored as-is; summary uses *100).
        Returns True if a frame was stored.
        """
        if not self.is_recording or not landmarks:
            return False

        now = time.time()
        if not force and (now - self._last_record_time) < self._record_interval_sec:
            return False

        self._store.add_frame(
            session_id=self._active_session_id,
            frame_index=self._frame_counter,
            pose_name=pose_name or "Unknown",
            accuracy_score=float(accuracy_score),
            landmarks=landmarks,
            feedback_messages=feedback_messages or [],
        )
        self._frame_counter += 1
        self._last_record_time = now
        return True

    def stop(self) -> Optional[int]:
        """Finalize and close the active recording session."""
        if not self.is_recording:
            return None
        session_id = self._active_session_id
        self._store.finalize_session(session_id)
        self._active_session_id = None
        self._frame_counter = 0
        return session_id
