"""
Analytics engine — metrics aggregation and Matplotlib chart generation.

Model layer (business logic): no Tkinter or UI dependencies.
Charts are built dynamically from ProgressStore and SessionStore data.
"""

from __future__ import annotations

from typing import Dict, List, Optional

import matplotlib

matplotlib.use("Agg")

from matplotlib.figure import Figure

from progress_store import ProgressStore
from session_store import SessionStore


class AnalyticsEngine:
    """Computes yoga practice analytics and renders chart figures."""

    CHART_KEYS = (
        "daily_practice",
        "weekly_accuracy",
        "monthly_progress",
        "pose_distribution",
    )

    _BG = "#2d3e50"
    _PANEL = "#34495e"
    _ACCENT = "#1abc9c"
    _ACCENT2 = "#3498db"
    _ACCENT3 = "#9b59b6"
    _TEXT = "#ecf0f1"
    _GRID = "#4a6278"

    def __init__(
        self,
        progress_store: ProgressStore,
        session_store: SessionStore,
    ):
        self._progress = progress_store
        self._sessions = session_store

    def build_analytics_report(
        self, user_email: Optional[str] = None
    ) -> Dict:
        """Return structured metrics and series data for the analytics dashboard."""
        stats = self._progress.get_dashboard_stats(user_email)
        pose_perf = self._progress.get_pose_performance(
            user_email=user_email, min_count=1
        )
        recorded_perf = self._sessions.get_recorded_pose_performance(min_frames=2)
        merged_poses = self._merge_pose_rankings(pose_perf, recorded_perf)

        summary_seconds = self._progress.get_total_practice_seconds(user_email)
        recorded_seconds = self._sessions.get_total_recorded_practice_seconds(
            user_email
        )
        total_practice_seconds = summary_seconds + recorded_seconds

        best_pose = "N/A"
        weakest_pose = "N/A"
        if merged_poses:
            best_pose = merged_poses[-1]["pose_name"]
            weakest_pose = merged_poses[0]["pose_name"]
        elif stats.get("best_pose") and stats["best_pose"] != "N/A":
            best_pose = stats["best_pose"]

        improvement = self._progress.get_improvement_percent(user_email)

        return {
            "metrics": {
                "total_sessions": int(stats.get("total_sessions", 0)),
                "total_practice_seconds": total_practice_seconds,
                "total_practice_formatted": self.format_duration(
                    total_practice_seconds
                ),
                "average_accuracy": float(stats.get("avg_accuracy", 0.0)),
                "best_pose": best_pose,
                "weakest_pose": weakest_pose,
                "improvement_percent": improvement,
                "improvement_formatted": self._format_improvement(improvement),
            },
            "daily_practice": self._progress.get_daily_practice_trend(
                limit=21, user_email=user_email
            ),
            "weekly_accuracy": self._progress.get_weekly_accuracy_trend(
                weeks=8, user_email=user_email
            ),
            "monthly_progress": self._progress.get_monthly_accuracy_averages(
                user_email=user_email, months=6
            ),
            "pose_distribution": self._build_pose_distribution(
                user_email=user_email
            ),
            "has_data": bool(
                stats.get("total_sessions", 0)
                or self._sessions.list_sessions(limit=1, user_email=user_email)
            ),
        }

    def build_charts(
        self, report: Optional[Dict] = None, user_email: Optional[str] = None
    ) -> Dict[str, Figure]:
        """Generate all analytics chart figures from a report or fresh data."""
        if report is None:
            report = self.build_analytics_report(user_email)
        return {
            "daily_practice": self._chart_daily_practice(
                report.get("daily_practice", [])
            ),
            "weekly_accuracy": self._chart_weekly_accuracy(
                report.get("weekly_accuracy", [])
            ),
            "monthly_progress": self._chart_monthly_progress(
                report.get("monthly_progress", [])
            ),
            "pose_distribution": self._chart_pose_distribution(
                report.get("pose_distribution", [])
            ),
        }

    @staticmethod
    def format_duration(seconds: float) -> str:
        """Human-readable duration from seconds."""
        total = int(max(0, seconds))
        hours, rem = divmod(total, 3600)
        minutes, secs = divmod(rem, 60)
        if hours > 0:
            return f"{hours}h {minutes}m"
        if minutes > 0:
            return f"{minutes}m {secs}s"
        return f"{secs}s"

    @staticmethod
    def _format_improvement(value: Optional[float]) -> str:
        if value is None:
            return "—"
        sign = "+" if value > 0 else ""
        return f"{sign}{value:.1f}%"

    def _merge_pose_rankings(
        self,
        session_poses: List[Dict],
        recorded_poses: List[Dict],
    ) -> List[Dict]:
        merged: Dict[str, float] = {}
        for row in session_poses:
            merged[row["pose_name"]] = float(row["avg_accuracy"])
        for row in recorded_poses:
            name = row["pose_name"]
            acc = float(row["avg_accuracy"])
            if name in merged:
                merged[name] = (merged[name] + acc) / 2.0
            else:
                merged[name] = acc
        return [
            {"pose_name": k, "avg_accuracy": v}
            for k, v in sorted(merged.items(), key=lambda x: x[1])
        ]

    def _build_pose_distribution(
        self, user_email: Optional[str] = None
    ) -> List[Dict]:
        dist = self._progress.get_pose_distribution(user_email=user_email)
        if dist:
            return dist
        recorded = self._sessions.get_recorded_pose_performance(min_frames=1)
        return [
            {"pose_name": r["pose_name"], "session_count": int(r["frame_count"])}
            for r in recorded
        ]

    def _style_axes(self, ax) -> None:
        ax.set_facecolor(self._PANEL)
        ax.tick_params(colors=self._TEXT, labelsize=8)
        ax.xaxis.label.set_color(self._TEXT)
        ax.yaxis.label.set_color(self._TEXT)
        ax.title.set_color(self._TEXT)
        for spine in ax.spines.values():
            spine.set_color(self._GRID)
        ax.grid(True, color=self._GRID, alpha=0.35, linestyle="--", linewidth=0.6)

    def _empty_figure(self, title: str, message: str) -> Figure:
        fig = Figure(figsize=(4.2, 2.8), dpi=100, facecolor=self._BG)
        ax = fig.add_subplot(111)
        ax.set_facecolor(self._PANEL)
        ax.axis("off")
        ax.text(
            0.5,
            0.5,
            message,
            ha="center",
            va="center",
            color=self._TEXT,
            fontsize=10,
            transform=ax.transAxes,
        )
        ax.set_title(title, color=self._TEXT, fontsize=10, fontweight="bold", pad=8)
        fig.tight_layout(pad=1.2)
        return fig

    def _chart_daily_practice(self, data: List[Dict]) -> Figure:
        if not data:
            return self._empty_figure(
                "Daily Practice Trend",
                "No practice data yet.\nComplete a session to see trends.",
            )
        fig = Figure(figsize=(4.2, 2.8), dpi=100, facecolor=self._BG)
        ax = fig.add_subplot(111)
        days = [d["day"][5:] for d in data]
        sessions = [d["sessions"] for d in data]
        minutes = [d["practice_seconds"] / 60.0 for d in data]
        x = range(len(days))
        ax.bar(x, sessions, color=self._ACCENT2, alpha=0.85, label="Sessions")
        ax2 = ax.twinx()
        ax2.plot(
            x,
            minutes,
            color=self._ACCENT,
            marker="o",
            linewidth=2,
            markersize=4,
            label="Minutes",
        )
        ax.set_xticks(list(x))
        ax.set_xticklabels(days, rotation=45, ha="right")
        ax.set_ylabel("Sessions", color=self._TEXT, fontsize=8)
        ax2.set_ylabel("Practice (min)", color=self._ACCENT, fontsize=8)
        ax2.tick_params(axis="y", colors=self._ACCENT, labelsize=8)
        ax.set_title("Daily Practice Trend", fontweight="bold", pad=8)
        self._style_axes(ax)
        ax2.set_facecolor(self._PANEL)
        for spine in ax2.spines.values():
            spine.set_color(self._GRID)
        fig.tight_layout(pad=1.2)
        return fig

    def _chart_weekly_accuracy(self, data: List[Dict]) -> Figure:
        if not data:
            return self._empty_figure(
                "Weekly Accuracy Trend",
                "Not enough weekly data.\nKeep practicing to unlock this chart.",
            )
        fig = Figure(figsize=(4.2, 2.8), dpi=100, facecolor=self._BG)
        ax = fig.add_subplot(111)
        weeks = [d["week"] for d in data]
        values = [d["avg_accuracy"] for d in data]
        ax.plot(
            range(len(weeks)),
            values,
            color=self._ACCENT3,
            marker="s",
            linewidth=2.2,
            markersize=5,
        )
        ax.fill_between(range(len(weeks)), values, alpha=0.2, color=self._ACCENT3)
        ax.set_xticks(range(len(weeks)))
        ax.set_xticklabels(weeks, rotation=35, ha="right")
        ax.set_ylim(0, 100)
        ax.set_ylabel("Avg Accuracy (%)", fontsize=8)
        ax.set_title("Weekly Accuracy Trend", fontweight="bold", pad=8)
        self._style_axes(ax)
        fig.tight_layout(pad=1.2)
        return fig

    def _chart_monthly_progress(self, data: List[Dict]) -> Figure:
        if not data:
            return self._empty_figure(
                "Monthly Progress",
                "No monthly history yet.",
            )
        fig = Figure(figsize=(4.2, 2.8), dpi=100, facecolor=self._BG)
        ax = fig.add_subplot(111)
        months = [d["month"] for d in data]
        accuracy = [d["avg_accuracy"] for d in data]
        counts = [d["sessions"] for d in data]
        bars = ax.bar(
            range(len(months)),
            accuracy,
            color=self._ACCENT,
            alpha=0.9,
            edgecolor=self._GRID,
        )
        for bar, count in zip(bars, counts):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 1.5,
                f"n={count}",
                ha="center",
                va="bottom",
                color=self._TEXT,
                fontsize=7,
            )
        ax.set_xticks(range(len(months)))
        ax.set_xticklabels(months, rotation=30, ha="right")
        ax.set_ylim(0, max(100, max(accuracy) + 10) if accuracy else 100)
        ax.set_ylabel("Avg Accuracy (%)", fontsize=8)
        ax.set_title("Monthly Progress", fontweight="bold", pad=8)
        self._style_axes(ax)
        fig.tight_layout(pad=1.2)
        return fig

    def _chart_pose_distribution(self, data: List[Dict]) -> Figure:
        if not data:
            return self._empty_figure(
                "Pose Distribution",
                "No pose breakdown available.",
            )
        fig = Figure(figsize=(4.2, 2.8), dpi=100, facecolor=self._BG)
        ax = fig.add_subplot(111)
        labels = [d["pose_name"] for d in data]
        sizes = [
            d.get("session_count", d.get("count", 1)) for d in data
        ]
        colors = [
            self._ACCENT,
            self._ACCENT2,
            self._ACCENT3,
            "#e67e22",
            "#e74c3c",
            "#2ecc71",
            "#f1c40f",
            "#95a5a6",
        ]
        palette = [colors[i % len(colors)] for i in range(len(labels))]
        wedges, texts, autotexts = ax.pie(
            sizes,
            labels=labels,
            autopct="%1.0f%%",
            startangle=140,
            colors=palette,
            textprops={"color": self._TEXT, "fontsize": 7},
        )
        for autotext in autotexts:
            autotext.set_color("#1f2a35")
            autotext.set_fontsize(7)
        ax.set_title("Pose Distribution", color=self._TEXT, fontweight="bold", pad=8)
        fig.tight_layout(pad=1.2)
        return fig

    def close_figures(self, figures: Dict[str, Figure]) -> None:
        """Release matplotlib figure resources."""
        import matplotlib.pyplot as plt

        for fig in figures.values():
            plt.close(fig)
