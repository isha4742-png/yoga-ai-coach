"""Premium auth screen design tokens."""

from __future__ import annotations

AUTH_COLORS = {
    "bg_deep": "#050816",
    "bg_mid": "#081122",
    "bg_panel": "#0A1020",
    "purple": "#8B5CF6",
    "purple_light": "#A855F7",
    "blue": "#3B82F6",
    "cyan": "#06B6D4",
    "text_primary": "#FFFFFF",
    "text_secondary": "#D1D5DB",
    "text_muted": "#9CA3AF",
    "card_bg": "#0d1528",
    "card_border": "#1e293b",
    "card_glass": "#111827",
    "input_bg": "#0b1220",
    "input_border": "#1f2937",
    "input_focus": "#3B82F6",
    "input_focus_glow": "#8B5CF6",
    "success": "#22c55e",
}

AUTH_FONTS = {
    "logo": ("Segoe UI", 36, "bold"),
    "title": ("Segoe UI", 32, "bold"),
    "heading": ("Segoe UI", 28, "bold"),
    "subheading": ("Segoe UI", 15),
    "body": ("Segoe UI", 13),
    "small": ("Segoe UI", 11),
    "feature": ("Segoe UI", 12),
}

WINDOW_MIN_WIDTH = 1400
WINDOW_MIN_HEIGHT = 900

LEFT_PANEL_WEIGHT = 45
RIGHT_PANEL_WEIGHT = 55

FEATURES = [
    ("✓", "AI-Powered Pose Analysis"),
    ("✓", "Personalized Progress Tracking"),
    ("✓", "Smart Safety Monitoring"),
]

TRUST_BADGES = [
    "🔒 Your data is secure",
    "⭐ Trusted by thousands",
    "🤖 AI Powered",
]

QUOTE = (
    '"Take care of your body. It\'s the only place you have to live."',
    "— Jim Rohn",
)
