"""Pure formatting helpers (no UI dependencies)."""

from __future__ import annotations

from typing import Dict, List


def format_angles(angles: Dict) -> str:
    lines: List[str] = []
    if angles.get("knee"):
        knee = angles["knee"]
        lines.append("Knee:")
        if knee.get("left"):
            lines.append(f"  Left: {knee['left']:.1f}°")
        if knee.get("right"):
            lines.append(f"  Right: {knee['right']:.1f}°")
    if angles.get("elbow"):
        elbow = angles["elbow"]
        lines.append("\nElbow:")
        if elbow.get("left"):
            lines.append(f"  Left: {elbow['left']:.1f}°")
        if elbow.get("right"):
            lines.append(f"  Right: {elbow['right']:.1f}°")
    if angles.get("shoulder"):
        shoulder = angles["shoulder"]
        lines.append("\nShoulder:")
        if shoulder.get("left"):
            lines.append(f"  Left: {shoulder['left']:.1f}°")
        if shoulder.get("right"):
            lines.append(f"  Right: {shoulder['right']:.1f}°")
    if angles.get("hip"):
        hip = angles["hip"]
        lines.append("\nHip:")
        if hip.get("left"):
            lines.append(f"  Left: {hip['left']:.1f}°")
        if hip.get("right"):
            lines.append(f"  Right: {hip['right']:.1f}°")
    if angles.get("spine") is not None:
        lines.append(f"\nSpine: {angles['spine']:.1f}°")
    return "\n".join(lines) if lines else "No angle data available"


def format_feedback(messages: List[str]) -> str:
    if messages:
        return "\n".join(f"• {m}" for m in messages)
    return "No feedback yet. Analyze a pose or start the webcam."
