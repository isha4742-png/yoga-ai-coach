"""
Pose library service.

This module centralizes structured pose metadata (difficulty, descriptions,
benefits, and ideal angles) so the UI and analytics layers can reuse one source
of truth.
"""

from __future__ import annotations

import json
import os
from typing import Dict, List, Optional

from app_paths import resource_path
from pose_rules import POSE_RULES


class PoseLibrary:
    """Load and query structured yoga pose definitions."""

    def __init__(self, pose_file: str = None):
        self.pose_file = pose_file or resource_path(
            os.path.join("config", "pose_library.json")
        )
        self._poses = self._load_pose_data()

    def _load_pose_data(self) -> List[Dict]:
        """Load JSON pose records; fallback to legacy rule-only records."""
        if os.path.exists(self.pose_file):
            with open(self.pose_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
        return self._build_fallback_poses()

    def _build_fallback_poses(self) -> List[Dict]:
        """Create minimal pose records from `POSE_RULES` for compatibility."""
        fallback = []
        for pose_name, angles in POSE_RULES.items():
            fallback.append(
                {
                    "name": pose_name,
                    "difficulty": "Beginner",
                    "ideal_joint_angles": angles,
                    "description": "No description available yet.",
                    "benefits": [],
                    "common_mistakes": [],
                    "variations": [],
                }
            )
        return fallback

    def get_all_poses(self) -> List[Dict]:
        """Return all known pose records."""
        return list(self._poses)

    def get_all_pose_names(self) -> List[str]:
        """Return pose names in display order."""
        return [p["name"] for p in self._poses]

    def get_pose(self, pose_name: str) -> Optional[Dict]:
        """Find one pose by name."""
        for pose in self._poses:
            if pose.get("name") == pose_name:
                return pose
        return None

    def filter_by_difficulty(self, difficulty: str) -> List[Dict]:
        """Filter poses by difficulty or return all when 'All' is selected."""
        if difficulty == "All":
            return self.get_all_poses()
        return [p for p in self._poses if p.get("difficulty") == difficulty]

    def get_difficulty_levels(self) -> List[str]:
        """Return available difficulty values, prefixed with 'All'."""
        levels = sorted({p.get("difficulty", "Beginner") for p in self._poses})
        return ["All"] + levels

