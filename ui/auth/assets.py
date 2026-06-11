"""Generate and cache auth hero imagery with Pillow."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

if getattr(sys, "frozen", False):
    # Frozen exe: package dir is a read-only temp dir; write next to the exe.
    from app_paths import data_path

    ASSETS_DIR = Path(data_path("auth_assets"))
else:
    ASSETS_DIR = Path(__file__).resolve().parent / "assets"
HERO_PATH = ASSETS_DIR / "auth_hero.png"
LOGO_PATH = ASSETS_DIR / "auth_logo.png"


def ensure_assets() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    if not HERO_PATH.exists():
        _generate_hero(HERO_PATH)
    if not LOGO_PATH.exists():
        _generate_logo(LOGO_PATH)


def _generate_hero(path: Path, width: int = 720, height: int = 520) -> None:
    """Sunset mountain wellness scene with meditation silhouette."""
    img = Image.new("RGB", (width, height), "#050816")
    draw = ImageDraw.Draw(img)

    for y in range(height):
        t = y / max(height - 1, 1)
        if t < 0.35:
            r, g, b = _lerp((5, 8, 22), (20, 30, 80), t / 0.35)
        elif t < 0.65:
            r, g, b = _lerp((20, 30, 80), (139, 92, 246), (t - 0.35) / 0.3)
        else:
            r, g, b = _lerp((139, 92, 246), (251, 146, 60), (t - 0.65) / 0.35)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Mountains
    peaks = [
        [(0, height), (120, height - 140), (280, height), (0, height)],
        [(180, height), (360, height - 200), (520, height - 120), (640, height)],
        [(400, height), (580, height - 260), (width, height - 80), (width, height)],
    ]
    for i, poly in enumerate(peaks):
        shade = 25 + i * 18
        draw.polygon(poly, fill=(shade, shade + 12, shade + 35))

    # Sun glow
    sun_x, sun_y = int(width * 0.72), int(height * 0.28)
    for radius in range(90, 0, -8):
        t = 1 - radius / 90
        draw.ellipse(
            (sun_x - radius, sun_y - radius, sun_x + radius, sun_y + radius),
            fill=(int(251 * t), int(191 * t), int(60 * t + 40)),
        )

    # Meditation silhouette
    cx, cy = width // 2, int(height * 0.62)
    draw.ellipse((cx - 22, cy - 95, cx + 22, cy - 55), fill=(8, 12, 28))
    draw.polygon(
        [
            (cx - 55, cy + 30),
            (cx - 35, cy - 20),
            (cx - 10, cy + 30),
            (cx - 30, cy + 55),
        ],
        fill=(8, 12, 28),
    )
    draw.polygon(
        [
            (cx + 55, cy + 30),
            (cx + 35, cy - 20),
            (cx + 10, cy + 30),
            (cx + 30, cy + 55),
        ],
        fill=(8, 12, 28),
    )
    draw.rounded_rectangle(
        (cx - 38, cy - 35, cx + 38, cy + 42), radius=28, fill=(8, 12, 28)
    )

    img = img.filter(ImageFilter.GaussianBlur(radius=0.3))
    overlay = Image.new("RGBA", (width, height), (5, 8, 22, 60))
    img = img.convert("RGBA")
    img = Image.alpha_composite(img, overlay)
    img.convert("RGB").save(path, quality=92)


def _generate_logo(path: Path, size: int = 96) -> None:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((4, 4, size - 4, size - 4), fill=(139, 92, 246, 255))
    draw.ellipse((18, 18, size - 18, size - 18), fill=(59, 130, 246, 255))
    # Lotus / pose mark
    cx = size // 2
    draw.ellipse((cx - 10, 28, cx + 10, 48), fill="white")
    draw.polygon([(cx, 52), (cx - 18, 72), (cx + 18, 72)], fill="white")
    img.save(path)


def _lerp(a: tuple, b: tuple, t: float) -> tuple:
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
