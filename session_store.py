"""
Session recording persistence (SQLite).

Single responsibility: store and retrieve recorded yoga sessions and per-frame
snapshots. Does not handle UI or playback logic.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional

from app_paths import data_path


class SessionStore:
    """Repository for recorded session headers and frame-level snapshots."""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or data_path("yoga_progress.db")
        self._initialize_schema()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _initialize_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS recorded_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_email TEXT,
                    session_type TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    ended_at TEXT,
                    primary_pose TEXT,
                    avg_accuracy REAL DEFAULT 0,
                    frame_count INTEGER DEFAULT 0
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS session_frames (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    frame_index INTEGER NOT NULL,
                    recorded_at TEXT NOT NULL,
                    pose_name TEXT NOT NULL,
                    accuracy_score REAL NOT NULL,
                    landmarks_json TEXT NOT NULL,
                    feedback_json TEXT NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES recorded_sessions(id)
                )
                """
            )
            conn.commit()

    def create_session(
        self,
        session_type: str,
        user_email: Optional[str] = None,
    ) -> int:
        """Start a new recorded session and return its id."""
        started_at = datetime.utcnow().isoformat()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO recorded_sessions
                (user_email, session_type, started_at, frame_count)
                VALUES (?, ?, ?, 0)
                """,
                (user_email, session_type, started_at),
            )
            conn.commit()
            return int(cursor.lastrowid)

    def add_frame(
        self,
        session_id: int,
        frame_index: int,
        pose_name: str,
        accuracy_score: float,
        landmarks: Dict,
        feedback_messages: List[str],
    ) -> None:
        """Persist one frame snapshot for a session."""
        landmarks_json = json.dumps(landmarks)
        feedback_json = json.dumps(feedback_messages)
        recorded_at = datetime.utcnow().isoformat()

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO session_frames
                (session_id, frame_index, recorded_at, pose_name,
                 accuracy_score, landmarks_json, feedback_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    frame_index,
                    recorded_at,
                    pose_name,
                    float(accuracy_score),
                    landmarks_json,
                    feedback_json,
                ),
            )
            conn.execute(
                """
                UPDATE recorded_sessions
                SET frame_count = frame_count + 1
                WHERE id = ?
                """,
                (session_id,),
            )
            conn.commit()

    def finalize_session(self, session_id: int) -> None:
        """Close session and compute summary fields from frames."""
        ended_at = datetime.utcnow().isoformat()
        primary_pose = "Unknown"
        avg_accuracy = 0.0

        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            frame_count = conn.execute(
                "SELECT COUNT(*) AS c FROM session_frames WHERE session_id = ?",
                (session_id,),
            ).fetchone()["c"]

            if frame_count > 0:
                stats = conn.execute(
                    """
                    SELECT pose_name, COUNT(*) AS cnt
                    FROM session_frames
                    WHERE session_id = ?
                    GROUP BY pose_name
                    ORDER BY cnt DESC
                    LIMIT 1
                    """,
                    (session_id,),
                ).fetchone()

                avg_row = conn.execute(
                    """
                    SELECT AVG(accuracy_score) AS avg_accuracy
                    FROM session_frames
                    WHERE session_id = ?
                    """,
                    (session_id,),
                ).fetchone()

                primary_pose = stats["pose_name"] if stats else "Unknown"
                avg_accuracy = float(avg_row["avg_accuracy"] or 0.0) * 100.0

            conn.execute(
                """
                UPDATE recorded_sessions
                SET ended_at = ?, primary_pose = ?, avg_accuracy = ?
                WHERE id = ?
                """,
                (ended_at, primary_pose, avg_accuracy, session_id),
            )
            conn.commit()

    def list_sessions(self, limit: int = 100, user_email: Optional[str] = None) -> List[Dict]:
        """Return session summaries newest-first."""
        where = "WHERE user_email = ?" if user_email else ""
        params: tuple = (user_email,) if user_email else ()
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                f"""
                SELECT id, session_type, started_at, ended_at, primary_pose,
                       avg_accuracy, frame_count
                FROM recorded_sessions
                {where}
                ORDER BY id DESC
                LIMIT ?
                """,
                (*params, int(limit)),
            ).fetchall()

        return [dict(row) for row in rows]

    def get_session(self, session_id: int) -> Optional[Dict]:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM recorded_sessions WHERE id = ?",
                (session_id,),
            ).fetchone()
        return dict(row) if row else None

    def get_frames(self, session_id: int) -> List[Dict]:
        """Return ordered frames with parsed JSON fields."""
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT frame_index, recorded_at, pose_name, accuracy_score,
                       landmarks_json, feedback_json
                FROM session_frames
                WHERE session_id = ?
                ORDER BY frame_index ASC
                """,
                (session_id,),
            ).fetchall()

        frames = []
        for row in rows:
            item = dict(row)
            item["landmarks"] = json.loads(item.pop("landmarks_json"))
            item["feedback"] = json.loads(item.pop("feedback_json"))
            frames.append(item)
        return frames

    def get_feedback_frequency(self, max_frames: int = 2000) -> List[Dict]:
        """
        Aggregate correction feedback messages from recorded session frames.

        Returns list of {message, count} sorted by frequency descending.
        """
        from collections import Counter

        counter: Counter = Counter()
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT feedback_json
                FROM session_frames
                ORDER BY id DESC
                LIMIT ?
                """,
                (int(max_frames),),
            ).fetchall()

        for (feedback_json,) in rows:
            try:
                messages = json.loads(feedback_json)
                if isinstance(messages, list):
                    for msg in messages:
                        text = str(msg).strip()
                        if text and "Great form" not in text:
                            counter[text] += 1
            except json.JSONDecodeError:
                continue

        return [
            {"message": msg, "count": count}
            for msg, count in counter.most_common(25)
        ]

    def get_recorded_pose_performance(self, min_frames: int = 3) -> List[Dict]:
        """Pose accuracy from recorded session frames (0-1 scale converted to %)."""
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT pose_name,
                       AVG(accuracy_score) AS avg_accuracy,
                       COUNT(*) AS frame_count
                FROM session_frames
                WHERE pose_name != 'Unknown'
                GROUP BY pose_name
                HAVING COUNT(*) >= ?
                ORDER BY avg_accuracy ASC
                """,
                (int(min_frames),),
            ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["avg_accuracy"] = float(item["avg_accuracy"] or 0) * 100.0
            result.append(item)
        return result

    def get_total_recorded_practice_seconds(
        self, user_email: Optional[str] = None
    ) -> float:
        """Estimate practice time from recorded session start/end timestamps."""
        where = "WHERE user_email = ? AND ended_at IS NOT NULL" if user_email else (
            "WHERE ended_at IS NOT NULL"
        )
        params: tuple = (user_email,) if user_email else ()
        total = 0.0
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                f"""
                SELECT started_at, ended_at, frame_count
                FROM recorded_sessions
                {where}
                """,
                params,
            ).fetchall()

        for row in rows:
            try:
                start = datetime.fromisoformat(row["started_at"])
                end = datetime.fromisoformat(row["ended_at"])
                delta = (end - start).total_seconds()
                if delta > 0:
                    total += delta
                elif row["frame_count"]:
                    total += float(row["frame_count"]) * 0.5
            except (TypeError, ValueError):
                continue
        return total
