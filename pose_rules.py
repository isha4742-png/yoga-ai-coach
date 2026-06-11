"""
Yoga Pose Rules and Ideal Angle Ranges
Defines target angles for different yoga poses.
Loaded from config/pose_library.json (single source of truth).
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional, Tuple

try:
    from app_paths import resource_path

    _CONFIG_PATH = resource_path(os.path.join("config", "pose_library.json"))
except ImportError:
    _CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config", "pose_library.json")


def _to_tuple(value: Any) -> Any:
    if isinstance(value, list) and len(value) == 2:
        return (int(value[0]), int(value[1]))
    return value


def _normalize_angles(angles: Dict) -> Dict:
    result: Dict = {}
    for joint, rule in angles.items():
        if isinstance(rule, dict):
            result[joint] = {side: _to_tuple(rng) for side, rng in rule.items()}
        else:
            result[joint] = _to_tuple(rule)
    return result


def _load_pose_rules() -> Dict[str, Dict]:
    if not os.path.exists(_CONFIG_PATH):
        return _EMBEDDED_POSE_RULES
    try:
        with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
            poses = json.load(f)
        if not isinstance(poses, list):
            return _EMBEDDED_POSE_RULES
        rules = {}
        for pose in poses:
            name = pose.get("name")
            angles = pose.get("ideal_joint_angles")
            if name and angles:
                rules[name] = _normalize_angles(angles)
        return rules or _EMBEDDED_POSE_RULES
    except (json.JSONDecodeError, OSError):
        return _EMBEDDED_POSE_RULES


_EMBEDDED_POSE_RULES = {
    "Mountain Pose": {
        "knee": {"left": (175, 180), "right": (175, 180)},
        "elbow": {"left": (170, 180), "right": (170, 180)},
        "shoulder": {"left": (170, 180), "right": (170, 180)},
        "hip": {"left": (170, 180), "right": (170, 180)},
        "spine": (85, 95),
    },
}

POSE_RULES = _load_pose_rules()


def get_pose_rules(pose_name: str) -> Optional[Dict]:
    """Get ideal angle ranges for a specific pose."""
    return POSE_RULES.get(pose_name)


def get_all_pose_names() -> List[str]:
    """Get list of all supported pose names."""
    return list(POSE_RULES.keys())


def check_angle_in_range(angle, target_range) -> bool:
    """Return True if angle is within target range."""
    if angle is None or target_range is None:
        return False
    return target_range[0] <= angle <= target_range[1]


def get_angle_deviation(angle, target_range) -> Optional[float]:
    """Deviation in degrees from target range (0 if inside range)."""
    if angle is None or target_range is None:
        return None
    if target_range[0] <= angle <= target_range[1]:
        return 0.0
    if angle < target_range[0]:
        return target_range[0] - angle
    return angle - target_range[1]
