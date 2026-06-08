"""Left branding panel — logo, hero image, features, quote."""

from __future__ import annotations

import customtkinter as ctk
from PIL import Image

from ui.auth.assets import LOGO_PATH, ensure_assets
from ui.auth.constants import AUTH_COLORS, FEATURES, QUOTE, TRUST_BADGES


class LeftBrandPanel(ctk.CTkFrame):
    """45% branding column with wellness imagery and trust content."""

    def __init__(self, master, **kwargs):
        super().__init__(
            master, fg_color=AUTH_COLORS["bg_mid"], corner_radius=0, **kwargs
        )
        self._logo_img = None
        self._hero_img = None
        self._last_hero_size = (0, 0)
        self._resize_job = None
        for row, weight in ((0, 0), (1, 1), (2, 0), (3, 0), (4, 0)):
            self.grid_rowconfigure(row, weight=weight)
        self.grid_columnconfigure(0, weight=1)
        self._build()

    def _build(self) -> None:
        ensure_assets()

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="nw", padx=52, pady=(52, 20))

        if LOGO_PATH.exists():
            logo = Image.open(LOGO_PATH).resize((64, 64), Image.Resampling.LANCZOS)
            self._logo_img = ctk.CTkImage(
                light_image=logo, dark_image=logo, size=(64, 64)
            )
            ctk.CTkLabel(header, image=self._logo_img, text="").pack(
                side=ctk.LEFT, padx=(0, 16)
            )

        titles = ctk.CTkFrame(header, fg_color="transparent")
        titles.pack(side=ctk.LEFT)
        ctk.CTkLabel(
            titles,
            text="Yoga AI",
            text_color=AUTH_COLORS["text_primary"],
            font=ctk.CTkFont(family="Segoe UI", size=36, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(
            titles,
            text="Your Personal Yoga Coach",
            text_color=AUTH_COLORS["purple_light"],
            font=ctk.CTkFont(family="Segoe UI", size=16),
        ).pack(anchor="w", pady=(4, 0))

        self._hero_frame = ctk.CTkFrame(
            self,
            fg_color=AUTH_COLORS["bg_deep"],
            corner_radius=20,
            border_width=1,
            border_color=AUTH_COLORS["card_border"],
        )
        self._hero_frame.grid(row=1, column=0, sticky="nsew", padx=44, pady=(0, 20))
        self._hero_frame.grid_rowconfigure(0, weight=1)
        self._hero_frame.grid_columnconfigure(0, weight=1)
        self._hero_label = ctk.CTkLabel(self._hero_frame, text="", corner_radius=18)
        self._hero_label.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.grid(row=2, column=0, rowspan=3, sticky="sew", padx=52, pady=(0, 44))
        bottom.grid_columnconfigure(0, weight=1)

        features = ctk.CTkFrame(bottom, fg_color="transparent")
        features.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        for icon, text in FEATURES:
            row = ctk.CTkFrame(features, fg_color="transparent")
            row.pack(fill=ctk.X, pady=5)
            ctk.CTkLabel(
                row,
                text=icon,
                text_color=AUTH_COLORS["cyan"],
                width=26,
                font=ctk.CTkFont(size=14, weight="bold"),
            ).pack(side=ctk.LEFT)
            ctk.CTkLabel(
                row,
                text=text,
                text_color=AUTH_COLORS["text_secondary"],
                font=ctk.CTkFont(family="Segoe UI", size=13),
            ).pack(side=ctk.LEFT, padx=(8, 0))

        quote_frame = ctk.CTkFrame(
            bottom,
            fg_color=AUTH_COLORS["card_glass"],
            corner_radius=16,
            border_width=1,
            border_color=AUTH_COLORS["card_border"],
        )
        quote_frame.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        ctk.CTkLabel(
            quote_frame,
            text=QUOTE[0],
            wraplength=440,
            text_color=AUTH_COLORS["text_secondary"],
            font=ctk.CTkFont(family="Segoe UI", size=13, slant="italic"),
        ).pack(anchor="w", padx=22, pady=(18, 6))
        ctk.CTkLabel(
            quote_frame,
            text=QUOTE[1],
            text_color=AUTH_COLORS["text_muted"],
            font=ctk.CTkFont(family="Segoe UI", size=11),
        ).pack(anchor="w", padx=22, pady=(0, 18))

        trust = ctk.CTkFrame(bottom, fg_color="transparent")
        trust.grid(row=2, column=0, sticky="ew")
        for badge in TRUST_BADGES:
            ctk.CTkLabel(
                trust,
                text=badge,
                text_color=AUTH_COLORS["text_muted"],
                font=ctk.CTkFont(family="Segoe UI", size=11),
            ).pack(side=ctk.LEFT, padx=(0, 22))

        self.bind("<Configure>", self._schedule_resize, add="+")
        self.after(300, self._update_hero_image)

    def _schedule_resize(self, event=None) -> None:
        if event is not None and event.widget is not self:
            return
        if self._resize_job:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(150, self._update_hero_image)

    def _update_hero_image(self) -> None:
        from ui.auth.assets import HERO_PATH

        self._resize_job = None
        if not HERO_PATH.exists():
            return
        h = max(self._hero_frame.winfo_height() - 12, 260)
        w = max(self._hero_frame.winfo_width() - 12, 380)
        if h < 120 or w < 120:
            return
        if (w, h) == self._last_hero_size:
            return
        self._last_hero_size = (w, h)
        img = Image.open(HERO_PATH).resize((w, h), Image.Resampling.LANCZOS)
        self._hero_img = ctk.CTkImage(light_image=img, dark_image=img, size=(w, h))
        self._hero_label.configure(image=self._hero_img)
