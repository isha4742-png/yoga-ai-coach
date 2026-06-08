"""
AI Yoga Coach engine.

Analyzes user history from ProgressStore and SessionStore to produce
personalized coaching insights and practice recommendations.

Designed for dependency injection: no UI or direct SQL outside store APIs.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from progress_store import ProgressStore
from session_store import SessionStore


class CoachEngine:
    """Generates personalized yoga coaching from historical session data."""

    WEAK_ACCURACY_THRESHOLD = 65.0
    STRONG_ACCURACY_THRESHOLD = 80.0

    def __init__(
        self,
        progress_store: ProgressStore,
        session_store: SessionStore,
    ):
        self._progress = progress_store
        self._sessions = session_store

    def build_coaching_report(self, user_email: Optional[str] = None) -> Dict:
        """
        Build a full coaching report for dashboard and recommendations UI.

        Returns structured analytics plus human-readable insight strings.
        """
        stats = self._progress.get_dashboard_stats(user_email)
        pose_perf = self._merge_pose_performance(user_email)
        feedback_stats = self._sessions.get_feedback_frequency()
        safety_events = self._progress.get_safety_events(user_email=user_email)
        monthly = self._progress.get_monthly_accuracy_averages(user_email)
        trend = self._progress.get_accuracy_trend(limit=30, user_email=user_email)

        weak_poses = [
            p for p in pose_perf if p["avg_accuracy"] < self.WEAK_ACCURACY_THRESHOLD
        ]
        strong_poses = [
            p for p in pose_perf if p["avg_accuracy"] >= self.STRONG_ACCURACY_THRESHOLD
        ]
        weak_poses.sort(key=lambda x: x["avg_accuracy"])
        strong_poses.sort(key=lambda x: x["avg_accuracy"], reverse=True)

        common_mistakes = self._derive_common_mistakes(feedback_stats, safety_events)
        improvement = self._compute_improvement(monthly, trend)
        insights = self._generate_insights(
            weak_poses, strong_poses, common_mistakes, improvement, stats
        )
        recommendations = self._generate_recommendations(
            weak_poses, strong_poses, common_mistakes, improvement
        )

        return {
            "summary": stats,
            "pose_performance": pose_perf,
            "weak_poses": weak_poses[:5],
            "strong_poses": strong_poses[:5],
            "common_mistakes": common_mistakes[:8],
            "improvement": improvement,
            "monthly_trend": monthly,
            "daily_trend": trend,
            "insights": insights,
            "recommendations": recommendations,
            "has_data": bool(pose_perf or feedback_stats or stats["total_sessions"]),
        }

    def _merge_pose_performance(self, user_email: Optional[str]) -> List[Dict]:
        """Combine summary sessions and recorded frame stats by pose."""
        merged: Dict[str, Dict] = {}

        for row in self._progress.get_pose_performance(user_email=user_email, min_count=1):
            name = row["pose_name"]
            merged[name] = {
                "pose_name": name,
                "avg_accuracy": float(row["avg_accuracy"]),
                "session_count": int(row["session_count"]),
                "source": "sessions",
            }

        for row in self._sessions.get_recorded_pose_performance(min_frames=2):
            name = row["pose_name"]
            if name in merged:
                merged[name]["avg_accuracy"] = (
                    merged[name]["avg_accuracy"] + float(row["avg_accuracy"])
                ) / 2.0
                merged[name]["frame_count"] = int(row.get("frame_count", 0))
            else:
                merged[name] = {
                    "pose_name": name,
                    "avg_accuracy": float(row["avg_accuracy"]),
                    "session_count": 0,
                    "frame_count": int(row.get("frame_count", 0)),
                    "source": "recorded_frames",
                }

        return sorted(merged.values(), key=lambda x: x["avg_accuracy"])

    def _derive_common_mistakes(
        self,
        feedback_stats: List[Dict],
        safety_events: List[Dict],
    ) -> List[Dict]:
        """Rank recurring correction patterns from feedback and safety logs."""
        mistakes: List[Dict] = []

        for item in feedback_stats:
            msg = item["message"]
            mistakes.append(
                {
                    "message": msg,
                    "count": item["count"],
                    "category": self._categorize_message(msg),
                    "source": "feedback",
                }
            )

        for event in safety_events:
            details = event.get("details") or event.get("event_type", "")
            if not details:
                continue
            mistakes.append(
                {
                    "message": details,
                    "count": 1,
                    "category": event.get("event_type", "safety"),
                    "source": "safety",
                }
            )

        mistakes.sort(key=lambda x: x["count"], reverse=True)
        return mistakes

    @staticmethod
    def _categorize_message(message: str) -> str:
        lower = message.lower()
        if "knee" in lower:
            return "knee"
        if "shoulder" in lower or "arm" in lower:
            return "shoulder"
        if "hip" in lower or "leg" in lower:
            return "hip"
        if "spine" in lower or "back" in lower:
            return "spine"
        if "balance" in lower:
            return "balance"
        return "alignment"

    def _compute_improvement(
        self,
        monthly: List[Dict],
        daily_trend: List[Dict],
    ) -> Dict:
        """Calculate month-over-month and recent trend deltas."""
        result = {
            "monthly_delta_percent": None,
            "recent_delta_percent": None,
            "direction": "stable",
            "label": "Not enough history yet",
        }

        if len(monthly) >= 2:
            prev = float(monthly[-2]["avg_accuracy"])
            curr = float(monthly[-1]["avg_accuracy"])
            delta = curr - prev
            result["monthly_delta_percent"] = round(delta, 1)
            result["direction"] = "up" if delta > 2 else "down" if delta < -2 else "stable"
            if delta > 0:
                result["label"] = f"Accuracy improved by {delta:.1f}% this month."
            elif delta < 0:
                result["label"] = f"Accuracy decreased by {abs(delta):.1f}% this month."
            else:
                result["label"] = "Accuracy is stable this month."

        if len(daily_trend) >= 6:
            early = daily_trend[: len(daily_trend) // 2]
            late = daily_trend[len(daily_trend) // 2 :]
            early_avg = sum(d["avg_accuracy"] for d in early) / len(early)
            late_avg = sum(d["avg_accuracy"] for d in late) / len(late)
            recent_delta = late_avg - early_avg
            result["recent_delta_percent"] = round(recent_delta, 1)

        return result

    def _generate_insights(
        self,
        weak_poses: List[Dict],
        strong_poses: List[Dict],
        common_mistakes: List[Dict],
        improvement: Dict,
        stats: Dict,
    ) -> List[str]:
        """Produce natural-language coaching insights."""
        insights: List[str] = []

        if stats.get("total_sessions", 0) == 0 and not weak_poses:
            insights.append(
                "Start practicing with webcam or image analysis to unlock personalized coaching."
            )
            return insights

        if improvement.get("monthly_delta_percent") is not None:
            delta = improvement["monthly_delta_percent"]
            if delta > 0:
                insights.append(
                    f"Your overall form accuracy improved by {delta:.1f}% this month. Keep it up!"
                )
            elif delta < 0:
                insights.append(
                    f"Your accuracy dipped by {abs(delta):.1f}% this month. Focus on slower, controlled holds."
                )

        for mistake in common_mistakes[:3]:
            msg = mistake["message"]
            pose_hint = self._extract_pose_from_mistake(msg, weak_poses)
            if pose_hint:
                insights.append(f"You often receive this correction during {pose_hint}: \"{msg}\"")
            else:
                insights.append(f"Recurring correction: \"{msg}\"")

        for pose in weak_poses[:2]:
            insights.append(
                f"{pose['pose_name']} needs attention (avg accuracy {pose['avg_accuracy']:.1f}%)."
            )

        for pose in strong_poses[:2]:
            insights.append(
                f"Strong performance in {pose['pose_name']} ({pose['avg_accuracy']:.1f}% avg accuracy)."
            )

        knee_msgs = [m for m in common_mistakes if m.get("category") == "knee"]
        if knee_msgs and weak_poses:
            weak_name = weak_poses[0]["pose_name"]
            if "Warrior" in weak_name or any("knee" in m["message"].lower() for m in knee_msgs):
                side = self._extract_side(knee_msgs[0]["message"])
                side_text = f"{side} " if side else ""
                insights.append(
                    f"You consistently bend your {side_text}knee during {weak_name}."
                )

        tree_weak = next((p for p in weak_poses if "Tree" in p["pose_name"]), None)
        if tree_weak:
            insights.append(
                "Balance-focused practice is recommended — Tree Pose scores suggest stability work."
            )

        return insights[:10]

    def _generate_recommendations(
        self,
        weak_poses: List[Dict],
        strong_poses: List[Dict],
        common_mistakes: List[Dict],
        improvement: Dict,
    ) -> List[str]:
        """Actionable practice recommendations."""
        recs: List[str] = []

        if not weak_poses and not common_mistakes:
            recs.append("Practice Mountain Pose for 30 seconds to establish a strong baseline.")
            recs.append("Try a short guided session to build consistent form habits.")
            return recs

        for pose in weak_poses[:3]:
            recs.append(
                f"Practice {pose['pose_name']} for better alignment (current avg {pose['avg_accuracy']:.1f}%)."
            )

        categories = {m.get("category") for m in common_mistakes[:5]}
        if "knee" in categories:
            recs.append("Focus on micro-bending the knees — avoid locking joints in standing poses.")
        if "shoulder" in categories:
            recs.append("Warm up shoulders before practice and keep arms active without shrugging.")
        if "spine" in categories:
            recs.append("Engage core and lengthen spine before deepening any forward fold.")
        if "balance" in categories or any("Tree" in p["pose_name"] for p in weak_poses):
            recs.append("Practice Tree Pose for better stability — use a wall for support if needed.")

        if strong_poses:
            recs.append(
                f"Maintain momentum in {strong_poses[0]['pose_name']} and use it as a confidence anchor pose."
            )

        if improvement.get("direction") == "down":
            recs.append("Reduce session intensity this week and prioritize form over hold duration.")

        if improvement.get("direction") == "up":
            recs.append("Add Warrior II holds to build on your recent accuracy gains.")

        return recs[:8]

    @staticmethod
    def _extract_side(message: str) -> Optional[str]:
        lower = message.lower()
        if "left" in lower:
            return "left"
        if "right" in lower:
            return "right"
        return None

    @staticmethod
    def _extract_pose_from_mistake(
        message: str, weak_poses: List[Dict]
    ) -> Optional[str]:
        if not weak_poses:
            return None
        for pose in weak_poses:
            name = pose["pose_name"]
            if name.split()[0] in message:
                return name
        return weak_poses[0]["pose_name"] if weak_poses else None

    def format_dashboard_text(self, report: Dict) -> str:
        """Format coach report for dashboard text panel."""
        if not report.get("has_data"):
            return "No coaching data yet.\n\nComplete a few sessions to receive personalized advice."

        lines = [
            "=== Coach Summary ===",
            f"Total Sessions: {report['summary'].get('total_sessions', 0)}",
            f"Average Accuracy: {report['summary'].get('avg_accuracy', 0):.1f}%",
            "",
            "Improvement:",
            f"  {report['improvement'].get('label', 'N/A')}",
            "",
            "Weak Poses:",
        ]
        for p in report.get("weak_poses", [])[:5]:
            lines.append(f"  • {p['pose_name']}: {p['avg_accuracy']:.1f}%")
        if not report.get("weak_poses"):
            lines.append("  • None identified yet")

        lines.append("")
        lines.append("Strong Poses:")
        for p in report.get("strong_poses", [])[:5]:
            lines.append(f"  • {p['pose_name']}: {p['avg_accuracy']:.1f}%")
        if not report.get("strong_poses"):
            lines.append("  • None identified yet")

        lines.append("")
        lines.append("Common Mistakes:")
        for m in report.get("common_mistakes", [])[:5]:
            lines.append(f"  • ({m['count']}x) {m['message']}")

        return "\n".join(lines)

    def format_recommendations_text(self, report: Dict) -> str:
        """Format recommendations list for UI panel."""
        recs = report.get("recommendations", [])
        if not recs:
            return "No recommendations yet. Record more practice sessions."
        return "\n".join(f"• {r}" for r in recs)
