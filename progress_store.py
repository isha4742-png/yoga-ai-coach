"""
SQLite persistence layer for progress and safety events.

This module creates and manages local database tables required by upcoming
progress tracking, dashboard analytics, and injury-prevention features.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Dict, List, Optional

from app_paths import data_path


class ProgressStore:
    """Simple SQLite-backed repository for session and safety records."""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or data_path("yoga_progress.db")
        self._initialize_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _initialize_db(self) -> None:
        """Create required tables if they do not exist."""
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_email TEXT,
                    pose_name TEXT NOT NULL,
                    accuracy_score REAL NOT NULL,
                    hold_time REAL DEFAULT 0,
                    session_duration REAL DEFAULT 0,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS stability_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_email TEXT,
                    stability_score REAL NOT NULL,
                    body_sway REAL DEFAULT 0,
                    landmark_movement REAL DEFAULT 0,
                    balance_fluctuation REAL DEFAULT 0,
                    session_type TEXT DEFAULT 'webcam',
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS safety_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_email TEXT,
                    pose_name TEXT,
                    event_type TEXT NOT NULL,
                    severity TEXT DEFAULT 'medium',
                    details TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def log_session(
        self,
        pose_name: str,
        accuracy_score: float,
        hold_time: float = 0.0,
        session_duration: float = 0.0,
        user_email: Optional[str] = None,
    ) -> None:
        """Persist one pose session record."""
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sessions
                (user_email, pose_name, accuracy_score, hold_time, session_duration, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    user_email,
                    pose_name,
                    float(accuracy_score),
                    float(hold_time),
                    float(session_duration),
                    datetime.utcnow().isoformat(),
                ),
            )
            conn.commit()

    def log_safety_event(
        self,
        event_type: str,
        pose_name: Optional[str] = None,
        severity: str = "medium",
        details: str = "",
        user_email: Optional[str] = None,
    ) -> None:
        """Persist one safety warning event."""
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO safety_events
                (user_email, pose_name, event_type, severity, details, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    user_email,
                    pose_name,
                    event_type,
                    severity,
                    details,
                    datetime.utcnow().isoformat(),
                ),
            )
            conn.commit()

    def get_dashboard_stats(self, user_email: Optional[str] = None) -> Dict:
        """Return aggregated summary metrics for dashboard cards."""
        where_clause = "WHERE user_email = ?" if user_email else ""
        params = (user_email,) if user_email else ()
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            total_row = conn.execute(
                f"""
                SELECT
                    COUNT(*) AS total_sessions,
                    AVG(accuracy_score) AS avg_accuracy,
                    MAX(hold_time) AS best_hold
                FROM sessions
                {where_clause}
                """,
                params,
            ).fetchone()

            best_pose_row = conn.execute(
                f"""
                SELECT pose_name, AVG(accuracy_score) AS pose_avg
                FROM sessions
                {where_clause}
                GROUP BY pose_name
                ORDER BY pose_avg DESC
                LIMIT 1
                """,
                params,
            ).fetchone()

        return {
            "total_sessions": int(total_row["total_sessions"] or 0),
            "avg_accuracy": float(total_row["avg_accuracy"] or 0.0),
            "best_hold": float(total_row["best_hold"] or 0.0),
            "best_pose": best_pose_row["pose_name"] if best_pose_row else "N/A",
        }

    def get_accuracy_trend(self, limit: int = 14, user_email: Optional[str] = None) -> List[Dict]:
        """Return recent per-day average accuracy values."""
        where_clause = "WHERE user_email = ?" if user_email else ""
        params = (user_email,) if user_email else ()
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                f"""
                SELECT
                    substr(created_at, 1, 10) AS day,
                    AVG(accuracy_score) AS avg_accuracy,
                    COUNT(*) AS sessions
                FROM sessions
                {where_clause}
                GROUP BY day
                ORDER BY day DESC
                LIMIT ?
                """,
                (*params, int(limit)),
            ).fetchall()

        trend = []
        for row in reversed(rows):
            trend.append(
                {
                    "day": row["day"],
                    "avg_accuracy": float(row["avg_accuracy"] or 0.0),
                    "sessions": int(row["sessions"] or 0),
                }
            )
        return trend

    def get_pose_performance(
        self, user_email: Optional[str] = None, min_count: int = 1
    ) -> List[Dict]:
        """Average accuracy and session count grouped by pose name."""
        where = "WHERE user_email = ?" if user_email else ""
        params: tuple = (user_email,) if user_email else ()
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                f"""
                SELECT pose_name,
                       AVG(accuracy_score) AS avg_accuracy,
                       COUNT(*) AS session_count,
                       MAX(accuracy_score) AS best_accuracy
                FROM sessions
                {where}
                GROUP BY pose_name
                HAVING COUNT(*) >= ?
                ORDER BY avg_accuracy ASC
                """,
                (*params, int(min_count)),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_safety_events(
        self, user_email: Optional[str] = None, limit: int = 200
    ) -> List[Dict]:
        """Return recent safety warning events."""
        where = "WHERE user_email = ?" if user_email else ""
        params: tuple = (user_email,) if user_email else ()
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                f"""
                SELECT pose_name, event_type, severity, details, created_at
                FROM safety_events
                {where}
                ORDER BY id DESC
                LIMIT ?
                """,
                (*params, int(limit)),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_monthly_accuracy_averages(
        self, user_email: Optional[str] = None, months: int = 6
    ) -> List[Dict]:
        """Monthly average accuracy for improvement trend analysis."""
        where = "WHERE user_email = ?" if user_email else ""
        params: tuple = (user_email,) if user_email else ()
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                f"""
                SELECT substr(created_at, 1, 7) AS month,
                       AVG(accuracy_score) AS avg_accuracy,
                       COUNT(*) AS sessions
                FROM sessions
                {where}
                GROUP BY month
                ORDER BY month DESC
                LIMIT ?
                """,
                (*params, int(months)),
            ).fetchall()
        return [dict(row) for row in reversed(rows)]

    def get_total_practice_seconds(self, user_email: Optional[str] = None) -> float:
        """Sum logged session_duration values (seconds)."""
        where = "WHERE user_email = ?" if user_email else ""
        params: tuple = (user_email,) if user_email else ()
        with self._connect() as conn:
            row = conn.execute(
                f"SELECT COALESCE(SUM(session_duration), 0) AS total FROM sessions {where}",
                params,
            ).fetchone()
        return float(row[0] or 0.0)

    def get_daily_practice_trend(
        self, limit: int = 21, user_email: Optional[str] = None
    ) -> List[Dict]:
        """Per-day session count and total practice duration."""
        where = "WHERE user_email = ?" if user_email else ""
        params: tuple = (user_email,) if user_email else ()
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                f"""
                SELECT substr(created_at, 1, 10) AS day,
                       COUNT(*) AS sessions,
                       COALESCE(SUM(session_duration), 0) AS practice_seconds
                FROM sessions
                {where}
                GROUP BY day
                ORDER BY day DESC
                LIMIT ?
                """,
                (*params, int(limit)),
            ).fetchall()
        return [
            {
                "day": row["day"],
                "sessions": int(row["sessions"] or 0),
                "practice_seconds": float(row["practice_seconds"] or 0.0),
            }
            for row in reversed(rows)
        ]

    def get_weekly_accuracy_trend(
        self, weeks: int = 8, user_email: Optional[str] = None
    ) -> List[Dict]:
        """Average accuracy grouped by ISO year-week."""
        where = "WHERE user_email = ?" if user_email else ""
        params: tuple = (user_email,) if user_email else ()
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                f"""
                SELECT strftime('%Y-W%W', created_at) AS week,
                       AVG(accuracy_score) AS avg_accuracy,
                       COUNT(*) AS sessions
                FROM sessions
                {where}
                GROUP BY week
                ORDER BY week DESC
                LIMIT ?
                """,
                (*params, int(weeks)),
            ).fetchall()
        return [
            {
                "week": row["week"],
                "avg_accuracy": float(row["avg_accuracy"] or 0.0),
                "sessions": int(row["sessions"] or 0),
            }
            for row in reversed(rows)
        ]

    def get_pose_distribution(
        self, user_email: Optional[str] = None, limit: int = 12
    ) -> List[Dict]:
        """Session count per pose for distribution charts."""
        where = "WHERE user_email = ?" if user_email else ""
        params: tuple = (user_email,) if user_email else ()
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                f"""
                SELECT pose_name, COUNT(*) AS session_count
                FROM sessions
                {where}
                GROUP BY pose_name
                ORDER BY session_count DESC
                LIMIT ?
                """,
                (*params, int(limit)),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_improvement_percent(
        self, user_email: Optional[str] = None
    ) -> Optional[float]:
        """Month-over-month accuracy change (current vs previous month)."""
        monthly = self.get_monthly_accuracy_averages(user_email=user_email, months=2)
        if len(monthly) < 2:
            return None
        prev = float(monthly[-2]["avg_accuracy"])
        curr = float(monthly[-1]["avg_accuracy"])
        return round(curr - prev, 1)

    def log_stability_record(
        self,
        stability_score: float,
        body_sway: float = 0.0,
        landmark_movement: float = 0.0,
        balance_fluctuation: float = 0.0,
        session_type: str = "webcam",
        user_email: Optional[str] = None,
    ) -> None:
        """Persist one stability snapshot for trend and average calculations."""
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO stability_records
                (user_email, stability_score, body_sway, landmark_movement,
                 balance_fluctuation, session_type, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_email,
                    float(stability_score),
                    float(body_sway),
                    float(landmark_movement),
                    float(balance_fluctuation),
                    session_type,
                    datetime.utcnow().isoformat(),
                ),
            )
            conn.commit()

    def get_stability_history(
        self, limit: int = 50, user_email: Optional[str] = None
    ) -> List[Dict]:
        """Return recent stability records newest-first."""
        where = "WHERE user_email = ?" if user_email else ""
        params: tuple = (user_email,) if user_email else ()
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                f"""
                SELECT stability_score, body_sway, landmark_movement,
                       balance_fluctuation, session_type, created_at
                FROM stability_records
                {where}
                ORDER BY id DESC
                LIMIT ?
                """,
                (*params, int(limit)),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_average_stability(
        self, limit: int = 30, user_email: Optional[str] = None
    ) -> float:
        """Average stability score over recent records."""
        where = "WHERE user_email = ?" if user_email else ""
        params: tuple = (user_email,) if user_email else ()
        with self._connect() as conn:
            row = conn.execute(
                f"""
                SELECT AVG(stability_score) AS avg_score
                FROM (
                    SELECT stability_score FROM stability_records
                    {where}
                    ORDER BY id DESC
                    LIMIT ?
                )
                """,
                (*params, int(limit)),
            ).fetchone()
        return float(row[0] or 0.0)

    def get_stability_trend_scores(
        self, limit: int = 20, user_email: Optional[str] = None
    ) -> List[float]:
        """Chronological stability scores for improvement analysis."""
        records = self.get_stability_history(limit=limit, user_email=user_email)
        return [float(r["stability_score"]) for r in reversed(records)]

