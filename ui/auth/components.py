"""Reusable premium auth UI components."""

from __future__ import annotations

from typing import Callable, Optional

import customtkinter as ctk

from ui.auth.constants import AUTH_COLORS


class AuthAnimations:
    """Lightweight entrance helpers — plain class, not a widget."""

    def pulse_card(self, card: ctk.CTkFrame, root: ctk.CTk) -> None:
        """Brief border highlight when switching login/signup."""
        card.configure(border_color=AUTH_COLORS["purple_light"])
        root.after(
            200,
            lambda: card.configure(border_color=AUTH_COLORS["card_border"])
            if card.winfo_exists()
            else None,
        )


class GradientLabel(ctk.CTkLabel):
    """Premium heading — purple accent (stable CTk text, no PIL loop)."""

    def __init__(self, master, text: str, font_size: int = 32, **kwargs):
        super().__init__(
            master,
            text=text,
            text_color=AUTH_COLORS["purple_light"],
            font=ctk.CTkFont(family="Segoe UI", size=font_size, weight="bold"),
            anchor="w",
            **kwargs,
        )


class CustomInputField(ctk.CTkFrame):
    """Icon input with focus glow and optional password toggle."""

    def __init__(
        self,
        master,
        label: str,
        placeholder: str = "",
        icon: str = "✉",
        show_toggle: bool = False,
        textvariable: Optional[ctk.StringVar] = None,
        **kwargs,
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._colors = AUTH_COLORS
        self._showing = False

        ctk.CTkLabel(
            self,
            text=label,
            text_color=self._colors["text_secondary"],
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

        self._shell = ctk.CTkFrame(
            self,
            fg_color=self._colors["input_bg"],
            corner_radius=14,
            border_width=2,
            border_color=self._colors["input_border"],
        )
        self._shell.grid(row=1, column=0, sticky="ew")
        self._shell.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            self._shell,
            text=icon,
            width=40,
            text_color=self._colors["purple_light"],
            font=ctk.CTkFont(size=17),
        ).grid(row=0, column=0, padx=(14, 0), pady=12)

        self.entry = ctk.CTkEntry(
            self._shell,
            placeholder_text=placeholder,
            height=46,
            fg_color="transparent",
            border_width=0,
            text_color=self._colors["text_primary"],
            placeholder_text_color=self._colors["text_muted"],
            font=ctk.CTkFont(family="Segoe UI", size=14),
            textvariable=textvariable,
        )
        self.entry.grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=8)

        self._toggle_btn = None
        if show_toggle:
            self._toggle_btn = ctk.CTkButton(
                self._shell,
                text="Show",
                width=56,
                height=30,
                corner_radius=8,
                fg_color=self._colors["bg_panel"],
                hover_color=self._colors["card_border"],
                text_color=self._colors["text_muted"],
                font=ctk.CTkFont(size=11),
                command=self._toggle_password,
            )
            self._toggle_btn.grid(row=0, column=2, padx=(0, 12))

        self.grid_columnconfigure(0, weight=1)
        self.entry.bind("<FocusIn>", self._on_focus_in)
        self.entry.bind("<FocusOut>", self._on_focus_out)
        self.entry.configure(show="*" if show_toggle else "")

    def _toggle_password(self) -> None:
        self._showing = not self._showing
        self.entry.configure(show="" if self._showing else "*")
        if self._toggle_btn:
            self._toggle_btn.configure(text="Hide" if self._showing else "Show")

    def _on_focus_in(self, _event=None) -> None:
        self._shell.configure(border_color=self._colors["input_focus_glow"])

    def _on_focus_out(self, _event=None) -> None:
        self._shell.configure(border_color=self._colors["input_border"])

    def get(self) -> str:
        return self.entry.get()


class GradientButton(ctk.CTkButton):
    """Primary CTA — purple with blue hover glow (no PIL resize loop)."""

    def __init__(
        self,
        master,
        text: str,
        command: Optional[Callable] = None,
        height: int = 52,
        **kwargs,
    ):
        super().__init__(
            master,
            text=text,
            command=command,
            height=height,
            corner_radius=height // 2,
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            fg_color=AUTH_COLORS["purple"],
            hover_color=AUTH_COLORS["blue"],
            text_color=AUTH_COLORS["text_primary"],
            border_width=0,
            **kwargs,
        )
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _on_enter(self, _event=None) -> None:
        self.configure(border_width=2, border_color=AUTH_COLORS["cyan"])

    def _on_leave(self, _event=None) -> None:
        self.configure(border_width=0)


class GoogleSignInButton(ctk.CTkButton):
    """Dark outlined Google sign-in placeholder."""

    def __init__(self, master, command: Optional[Callable] = None, **kwargs):
        super().__init__(
            master,
            text="G   Continue with Google",
            command=command,
            height=48,
            corner_radius=24,
            font=ctk.CTkFont(family="Segoe UI", size=14),
            fg_color=AUTH_COLORS["bg_panel"],
            hover_color=AUTH_COLORS["card_border"],
            text_color=AUTH_COLORS["text_secondary"],
            border_width=1,
            border_color=AUTH_COLORS["card_border"],
            **kwargs,
        )


class GlassCard(ctk.CTkFrame):
    """Glassmorphism card shell with soft border."""

    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            fg_color=AUTH_COLORS["card_glass"],
            corner_radius=28,
            border_width=1,
            border_color=AUTH_COLORS["card_border"],
            **kwargs,
        )

    def pulse_entrance(self, root: ctk.CTk) -> None:
        self.configure(border_color=AUTH_COLORS["purple_light"])
        root.after(
            200,
            lambda: self.configure(border_color=AUTH_COLORS["card_border"])
            if self.winfo_exists()
            else None,
        )
