"""
Personalized yoga recommendation engine.

Analyzes user history from ProgressStore and SessionStore to recommend
next poses, daily routines, and weekly plans based on weak/strong poses,
stability score, and accuracy trends.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from progress_store import ProgressStore
from session_store import SessionStore

# Pose metadata for recommendation logic (includes aspirational poses)
POSE_PROFILES: Dict[str, Dict] = {
    "Mountain Pose": {
        "focus": ["alignment", "foundation"],
        "difficulty": 1,
        "pairs_with": ["Tree Pose", "Warrior I"],
    },
    "Tree Pose": {
        "focus": ["balance", "stability"],
        "difficulty": 1,
        "pairs_with": ["Warrior II", "Mountain Pose"],
    },
    "Warrior I": {
        "focus": ["strength", "hips", "legs"],
        "difficulty": 2,
        "pairs_with": ["Warrior II", "Triangle Pose"],
    },
    "Warrior II": {
        "focus": ["strength", "stability", "legs"],
        "difficulty": 2,
        "pairs_with": ["Warrior III", "Triangle Pose"],
    },
    "Warrior III": {
        "focus": ["balance", "strength", "stability"],
        "difficulty": 3,
        "pairs_with": ["Tree Pose", "Warrior II"],
        "detectable": False,
    },
    "Triangle Pose": {
        "focus": ["flexibility", "alignment", "hips"],
        "difficulty": 2,
        "pairs_with": ["Warrior II", "Downward Dog"],
    },
    "Downward Dog": {
        "focus": ["flexibility", "shoulders", "back"],
        "difficulty": 1,
        "pairs_with": ["Mountain Pose", "Triangle Pose"],
    },
}

FOCUS_REMEDY_POSES: Dict[str, List[str]] = {
    "balance": ["Tree Pose", "Warrior III", "Warrior II"],
    "stability": ["Tree Pose", "Mountain Pose", "Warrior II"],
    "alignment": ["Mountain Pose", "Triangle Pose", "Warrior I"],
    "strength": ["Warrior I", "Warrior II", "Warrior III"],
    "flexibility": ["Downward Dog", "Triangle Pose"],
    "shoulders": ["Downward Dog", "Warrior II"],
    "back": ["Downward Dog", "Mountain Pose"],
    "hips": ["Warrior I", "Triangle Pose"],
    "legs": ["Warrior II", "Warrior I"],
    "knee": ["Warrior II", "Mountain Pose"],
}


class RecommendationEngine:
    """Generates personalized practice recommendations from yoga history."""

    WEAK_THRESHOLD = 65.0
    STRONG_THRESHOLD = 80.0
    BALANCE_POSES = frozenset({"Tree Pose", "Mountain Pose", "Warrior II", "Warrior III"})

    def __init__(
        self,
        progress_store: ProgressStore,
        session_store: SessionStore,
    ):
        self._progress = progress_store
        self._sessions = session_store

    def build_recommendation_report(
        self, user_email: Optional[str] = None
    ) -> Dict:
        """Build full recommendation report for dashboard display."""
        stats = self._progress.get_dashboard_stats(user_email)
        pose_perf = self._merge_pose_performance(user_email)
        daily_trend = self._progress.get_accuracy_trend(limit=14, user_email=user_email)
        monthly = self._progress.get_monthly_accuracy_averages(user_email=user_email)
        feedback_stats = self._sessions.get_feedback_frequency()
        trend_analysis = self._analyze_accuracy_trend(daily_trend, monthly)

        weak_poses = sorted(
            [p for p in pose_perf if p["avg_accuracy"] < self.WEAK_THRESHOLD],
            key=lambda x: x["avg_accuracy"],
        )
        strong_poses = sorted(
            [p for p in pose_perf if p["avg_accuracy"] >= self.STRONG_THRESHOLD],
            key=lambda x: x["avg_accuracy"],
            reverse=True,
        )
        unpracticed = self._unpracticed_poses(pose_perf)

        stability_score = self._compute_stability_score(
            pose_perf, feedback_stats, stats
        )
        focus_area = self._identify_primary_focus(
            weak_poses, feedback_stats, stability_score
        )

        next_pose = self._recommend_next_pose(
            weak_poses, strong_poses, unpracticed, focus_area
        )
        daily_routine = self._build_daily_routine(
            weak_poses, strong_poses, focus_area, next_pose
        )
        weekly_routine = self._build_weekly_routine(focus_area, weak_poses, strong_poses)

        return {
            "summary": stats,
            "weak_poses": weak_poses[:5],
            "strong_poses": strong_poses[:5],
            "stability_score": stability_score,
            "accuracy_trend": trend_analysis,
            "focus_area": focus_area,
            "next_pose": next_pose,
            "daily_routine": daily_routine,
            "weekly_routine": weekly_routine,
            "has_data": bool(
                stats.get("total_sessions", 0) or pose_perf or feedback_stats
            ),
        }

    def _merge_pose_performance(self, user_email: Optional[str]) -> List[Dict]:
        merged: Dict[str, Dict] = {}
        for row in self._progress.get_pose_performance(user_email=user_email, min_count=1):
            name = row["pose_name"]
            merged[name] = {
                "pose_name": name,
                "avg_accuracy": float(row["avg_accuracy"]),
                "session_count": int(row["session_count"]),
            }
        for row in self._sessions.get_recorded_pose_performance(min_frames=2):
            name = row["pose_name"]
            if name in merged:
                merged[name]["avg_accuracy"] = (
                    merged[name]["avg_accuracy"] + float(row["avg_accuracy"])
                ) / 2.0
            else:
                merged[name] = {
                    "pose_name": name,
                    "avg_accuracy": float(row["avg_accuracy"]),
                    "session_count": 0,
                }
        return sorted(merged.values(), key=lambda x: x["avg_accuracy"])

    def _compute_stability_score(
        self,
        pose_perf: List[Dict],
        feedback_stats: List[Dict],
        stats: Dict,
    ) -> float:
        """
        Stability score (0-100) from balance poses, holds, and balance-related feedback.
        """
        balance_scores = [
            p["avg_accuracy"]
            for p in pose_perf
            if p["pose_name"] in self.BALANCE_POSES
        ]
        base = sum(balance_scores) / len(balance_scores) if balance_scores else None

        if base is None:
            base = float(stats.get("avg_accuracy", 50.0))

        penalty = 0.0
        for item in feedback_stats[:10]:
            msg = item.get("message", "").lower()
            if any(
                k in msg
                for k in ("balance", "hip", "tilt", "drift", "stable", "wobble")
            ):
                penalty += min(8, item.get("count", 1) * 2)

        hold_bonus = min(10.0, float(stats.get("best_hold", 0)) * 0.5)
        score = base - penalty + hold_bonus
        return round(max(0.0, min(100.0, score)), 1)

    def _analyze_accuracy_trend(
        self,
        daily: List[Dict],
        monthly: List[Dict],
    ) -> Dict:
        result = {
            "direction": "stable",
            "label": "Not enough trend data yet",
            "recent_delta": None,
            "monthly_delta": None,
        }
        if len(daily) >= 4:
            early = daily[: len(daily) // 2]
            late = daily[len(daily) // 2 :]
            early_avg = sum(d["avg_accuracy"] for d in early) / len(early)
            late_avg = sum(d["avg_accuracy"] for d in late) / len(late)
            delta = late_avg - early_avg
            result["recent_delta"] = round(delta, 1)
            if delta > 3:
                result["direction"] = "up"
                result["label"] = f"Accuracy improving (+{delta:.1f}% recently)"
            elif delta < -3:
                result["direction"] = "down"
                result["label"] = f"Accuracy declining ({delta:.1f}% recently)"
            else:
                result["label"] = "Accuracy is steady over recent sessions"

        if len(monthly) >= 2:
            prev = float(monthly[-2]["avg_accuracy"])
            curr = float(monthly[-1]["avg_accuracy"])
            result["monthly_delta"] = round(curr - prev, 1)

        return result

    def _identify_primary_focus(
        self,
        weak_poses: List[Dict],
        feedback_stats: List[Dict],
        stability_score: float,
    ) -> str:
        if stability_score < 60:
            return "balance"

        focus_counts: Dict[str, int] = {}
        for pose in weak_poses[:3]:
            profile = POSE_PROFILES.get(pose["pose_name"], {})
            for f in profile.get("focus", ["alignment"]):
                focus_counts[f] = focus_counts.get(f, 0) + 1

        for item in feedback_stats[:8]:
            msg = item.get("message", "").lower()
            if "balance" in msg or "tree" in msg:
                focus_counts["balance"] = focus_counts.get("balance", 0) + 2
            if "knee" in msg:
                focus_counts["legs"] = focus_counts.get("legs", 0) + 1
            if "shoulder" in msg or "arm" in msg:
                focus_counts["shoulders"] = focus_counts.get("shoulders", 0) + 1
            if "spine" in msg or "back" in msg:
                focus_counts["back"] = focus_counts.get("back", 0) + 1
            if "hip" in msg:
                focus_counts["hips"] = focus_counts.get("hips", 0) + 1

        if not focus_counts:
            return "alignment"
        return max(focus_counts, key=focus_counts.get)

    def _unpracticed_poses(self, pose_perf: List[Dict]) -> List[str]:
        practiced = {p["pose_name"] for p in pose_perf}
        return [
            name
            for name in POSE_PROFILES
            if name not in practiced and POSE_PROFILES[name].get("detectable", True)
        ]

    def _recommend_next_pose(
        self,
        weak_poses: List[Dict],
        strong_poses: List[Dict],
        unpracticed: List[str],
        focus_area: str,
    ) -> Dict:
        """Pick the single best next pose to practice."""
        remedy_list = FOCUS_REMEDY_POSES.get(focus_area, ["Mountain Pose"])

        if focus_area == "balance":
            candidates = ["Tree Pose", "Warrior III", "Warrior II"]
            reason = (
                "Your stability score suggests balance work. "
                "Tree Pose and Warrior III build single-leg control."
            )
        elif weak_poses:
            weak_name = weak_poses[0]["pose_name"]
            candidates = remedy_list + [weak_name]
            reason = (
                f"Focus on {weak_name} (avg {weak_poses[0]['avg_accuracy']:.1f}%) "
                f"and supporting {focus_area} poses."
            )
        elif unpracticed:
            candidates = unpracticed[:2] + remedy_list
            reason = "Try a new pose to broaden your practice foundation."
        elif strong_poses:
            anchor = strong_poses[0]["pose_name"]
            profile = POSE_PROFILES.get(anchor, {})
            candidates = profile.get("pairs_with", remedy_list)
            reason = f"Build on your strength in {anchor} with a complementary pose."
        else:
            candidates = remedy_list
            reason = "Start with foundational poses to establish baseline form."

        chosen = candidates[0]
        for c in candidates:
            if c not in [p["pose_name"] for p in weak_poses[:1]]:
                chosen = c
                break

        return {
            "pose_name": chosen,
            "reason": reason,
            "related_poses": candidates[1:4],
        }

    def _build_daily_routine(
        self,
        weak_poses: List[Dict],
        strong_poses: List[Dict],
        focus_area: str,
        next_pose: Dict,
    ) -> List[Dict]:
        """~10-15 minute daily sequence tailored to user weaknesses."""
        if focus_area == "balance":
            return [
                {"pose": "Mountain Pose", "duration_sec": 45, "purpose": "Grounding warmup"},
                {"pose": "Tree Pose", "duration_sec": 60, "purpose": "Balance - each side"},
                {"pose": "Warrior II", "duration_sec": 45, "purpose": "Leg stability"},
                {"pose": "Warrior III", "duration_sec": 40, "purpose": "Advanced balance"},
                {"pose": "Mountain Pose", "duration_sec": 30, "purpose": "Centering cooldown"},
            ]

        routine = [
            {"pose": "Mountain Pose", "duration_sec": 40, "purpose": "Alignment warmup"},
        ]

        if weak_poses:
            routine.append(
                {
                    "pose": weak_poses[0]["pose_name"],
                    "duration_sec": 60,
                    "purpose": "Target weak pose",
                }
            )
        routine.append(
            {
                "pose": next_pose["pose_name"],
                "duration_sec": 50,
                "purpose": "Recommended focus",
            }
        )

        remedy = FOCUS_REMEDY_POSES.get(focus_area, [])
        for pose in remedy[:2]:
            if pose not in [r["pose"] for r in routine]:
                routine.append(
                    {"pose": pose, "duration_sec": 45, "purpose": f"Build {focus_area}"}
                )

        if strong_poses:
            routine.append(
                {
                    "pose": strong_poses[0]["pose_name"],
                    "duration_sec": 40,
                    "purpose": "Confidence anchor",
                }
            )

        routine.append(
            {"pose": "Downward Dog", "duration_sec": 40, "purpose": "Spine and shoulder release"}
        )
        return routine[:6]

    def _build_weekly_routine(
        self,
        focus_area: str,
        weak_poses: List[Dict],
        strong_poses: List[Dict],
    ) -> List[Dict]:
        """Seven-day practice outline."""
        weak_name = weak_poses[0]["pose_name"] if weak_poses else "Mountain Pose"
        strong_name = strong_poses[0]["pose_name"] if strong_poses else "Mountain Pose"

        if focus_area == "balance":
            return [
                {"day": "Monday", "theme": "Foundation", "poses": ["Mountain Pose", "Tree Pose"]},
                {"day": "Tuesday", "theme": "Balance", "poses": ["Tree Pose", "Warrior III"]},
                {"day": "Wednesday", "theme": "Recovery", "poses": ["Mountain Pose", "Downward Dog"]},
                {"day": "Thursday", "theme": "Stability", "poses": ["Warrior II", "Tree Pose"]},
                {"day": "Friday", "theme": "Challenge", "poses": ["Warrior III", "Tree Pose"]},
                {"day": "Saturday", "theme": "Flow", "poses": ["Warrior II", "Triangle Pose", "Tree Pose"]},
                {"day": "Sunday", "theme": "Rest & Reflect", "poses": ["Mountain Pose", "Downward Dog"]},
            ]

        return [
            {"day": "Monday", "theme": "Foundation", "poses": ["Mountain Pose", weak_name]},
            {"day": "Tuesday", "theme": "Strength", "poses": ["Warrior I", "Warrior II"]},
            {"day": "Wednesday", "theme": f"Focus - {focus_area}", "poses": FOCUS_REMEDY_POSES.get(focus_area, ["Mountain Pose"])[:2]},
            {"day": "Thursday", "theme": "Weak Pose", "poses": [weak_name, "Mountain Pose"]},
            {"day": "Friday", "theme": "Confidence", "poses": [strong_name, "Warrior II"]},
            {"day": "Saturday", "theme": "Full Practice", "poses": ["Warrior II", "Triangle Pose", "Downward Dog"]},
            {"day": "Sunday", "theme": "Recovery", "poses": ["Mountain Pose", "Downward Dog"]},
        ]

    def format_dashboard_text(self, report: Dict) -> str:
        """Format recommendations for Progress Dashboard panel."""
        if not report.get("has_data"):
            return (
                "No practice history yet.\n\n"
                "Complete webcam or image sessions to unlock personalized routines."
            )

        lines = [
            "=== Personalized Recommendations ===",
            "",
            f"Stability Score: {report['stability_score']:.1f}%",
            f"Focus Area: {report['focus_area'].title()}",
            f"Trend: {report['accuracy_trend'].get('label', 'N/A')}",
            "",
            "--- Weak Poses ---",
        ]
        for p in report.get("weak_poses", [])[:4]:
            lines.append(f"  • {p['pose_name']}: {p['avg_accuracy']:.1f}%")
        if not report.get("weak_poses"):
            lines.append("  • None identified - great work!")

        lines.extend(["", "--- Strong Poses ---"])
        for p in report.get("strong_poses", [])[:4]:
            lines.append(f"  • {p['pose_name']}: {p['avg_accuracy']:.1f}%")
        if not report.get("strong_poses"):
            lines.append("  • Keep practicing to identify strengths")

        next_p = report.get("next_pose", {})
        lines.extend(
            [
                "",
                "--- Next Pose ---",
                f"  {next_p.get('pose_name', 'Mountain Pose')}",
                f"  {next_p.get('reason', '')}",
            ]
        )
        related = next_p.get("related_poses", [])
        if related:
            lines.append(f"  Also try: {', '.join(related)}")

        lines.extend(["", "--- Daily Routine ---"])
        for step in report.get("daily_routine", []):
            lines.append(
                f"  • {step['pose']} ({step['duration_sec']}s) - {step['purpose']}"
            )

        lines.extend(["", "--- Weekly Routine ---"])
        for day in report.get("weekly_routine", []):
            poses = ", ".join(day.get("poses", []))
            lines.append(f"  {day['day']} ({day['theme']}): {poses}")

        return "\n".join(lines)
