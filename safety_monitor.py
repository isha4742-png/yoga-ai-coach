"""
Injury-prevention safety monitor.

Detects potentially risky angle patterns and emits actionable warnings that can
be displayed in UI and persisted for later review.
"""

from __future__ import annotations

from typing import Dict, List


class SafetyMonitor:
    """Rule-based safety screening for common strain patterns."""

    def evaluate(self, angles: Dict) -> List[Dict]:
        events = []

        knee = angles.get("knee") or {}
        elbow = angles.get("elbow") or {}
        spine = angles.get("spine")

        for side in ("left", "right"):
            knee_angle = knee.get(side)
            if knee_angle is not None and knee_angle > 178:
                events.append(
                    {
                        "event_type": "hyperextended_knee",
                        "severity": "medium",
                        "message": f"Potential strain detected: {side} knee may be hyperextended.",
                    }
                )

            elbow_angle = elbow.get(side)
            if elbow_angle is not None and elbow_angle > 178:
                events.append(
                    {
                        "event_type": "extreme_elbow_angle",
                        "severity": "medium",
                        "message": f"Potential strain detected: {side} elbow is overextended.",
                    }
                )

        if spine is not None and (spine < 45 or spine > 140):
            events.append(
                {
                    "event_type": "excessive_spine_bending",
                    "severity": "high",
                    "message": "Potential strain detected: excessive spine bend. Reduce stretch intensity.",
                }
            )

        return events

