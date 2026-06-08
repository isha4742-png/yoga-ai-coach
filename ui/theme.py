"""Theme tokens for dark and light SaaS appearance."""

from __future__ import annotations

from typing import Dict

THEMES: Dict[str, Dict[str, str]] = {
    "dark": {
        "mode": "dark",
        "ctk_theme": "dark-blue",
        "bg": "#0f1419",
        "sidebar": "#151b23",
        "sidebar_hover": "#1e2633",
        "sidebar_active": "#2563eb",
        "surface": "#1a2332",
        "card": "#1f2937",
        "card_border": "#2d3748",
        "text": "#f1f5f9",
        "text_muted": "#94a3b8",
        "accent": "#3b82f6",
        "accent_hover": "#2563eb",
        "success": "#22c55e",
        "warning": "#f59e0b",
        "danger": "#ef4444",
        "purple": "#a855f7",
    },
    "light": {
        "mode": "light",
        "ctk_theme": "blue",
        "bg": "#f8fafc",
        "sidebar": "#ffffff",
        "sidebar_hover": "#f1f5f9",
        "sidebar_active": "#2563eb",
        "surface": "#ffffff",
        "card": "#ffffff",
        "card_border": "#e2e8f0",
        "text": "#0f172a",
        "text_muted": "#64748b",
        "accent": "#2563eb",
        "accent_hover": "#1d4ed8",
        "success": "#16a34a",
        "warning": "#d97706",
        "danger": "#dc2626",
        "purple": "#7c3aed",
    },
}


def get_theme(name: str) -> Dict[str, str]:
    return THEMES.get(name, THEMES["dark"])
