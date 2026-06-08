"""Session analysis controller — loads frames and runs HeatmapEngine."""

from __future__ import annotations

from typing import Optional

import tkinter as tk

from angle_utils import calculate_all_angles
from heatmap_engine import HeatmapEngine
from session_analysis_view import SessionAnalysisView
from session_store import SessionStore


class SessionAnalysisController:
    def __init__(self, root: tk.Tk, session_store: SessionStore):
        self._store = session_store
        self._engine = HeatmapEngine()
        self._view = SessionAnalysisView(root, on_refresh=self.refresh, on_close=self.close)
        self._session_id: Optional[int] = None

    def open_analysis(self, session_id: int) -> None:
        self._session_id = session_id
        self._view.show(session_id)
        self.refresh()

    def refresh(self) -> None:
        if self._session_id is None:
            return
        session = self._store.get_session(self._session_id)
        frames = self._store.get_frames(self._session_id)
        if not session or not frames:
            return

        report = self._engine.analyze_session(
            frames, default_pose=session.get("primary_pose") or "Unknown",
        )
        rep_idx = report.get("representative_frame_index", 0)
        rep_frame = frames[rep_idx]
        landmarks = rep_frame.get("landmarks") or {}
        pose = rep_frame.get("pose_name") or session.get("primary_pose", "Unknown")

        per_frame = report.get("per_frame_reports") or []
        if per_frame and rep_idx < len(per_frame):
            frame_report = per_frame[rep_idx]
        else:
            angles = calculate_all_angles(landmarks) if landmarks else {}
            for joint in ("knee", "elbow", "shoulder", "hip"):
                if angles.get(joint) is None:
                    angles[joint] = {}
            frame_report = self._engine.compute_region_report(landmarks, angles, pose)

        canvas = self._engine.render_body_canvas(landmarks, frame_report)
        self._view.update_report(report, canvas, session)

    def close(self) -> None:
        self._session_id = None
        self._view.destroy()
