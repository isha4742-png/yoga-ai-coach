"""Premium split-screen authentication window."""

from __future__ import annotations

import customtkinter as ctk
from tkinter import messagebox

from ui.auth.assets import ensure_assets
from ui.auth.components import AuthAnimations
from ui.auth.constants import (
    AUTH_COLORS,
    LEFT_PANEL_WEIGHT,
    RIGHT_PANEL_WEIGHT,
    WINDOW_MIN_HEIGHT,
    WINDOW_MIN_WIDTH,
)
from ui.auth.forgot_password_card import ForgotPasswordCard
from ui.auth.left_brand_panel import LeftBrandPanel
from ui.auth.login_card import LoginCard
from ui.auth.signup_card import SignUpCard


class AuthWindow:
    """
    Two-panel authentication shell: branding left, login/signup right.

    Preserves existing JSON auth behavior via ui.auth.service.
    Uses a single Tk root for auth and main app to avoid pyimage errors.
    """

    def __init__(self, initial_page: str = "login") -> None:
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")
        self.root = ctk.CTk()
        self.root.protocol("WM_DELETE_WINDOW", self._handle_window_close)
        self._animator = AuthAnimations()
        self._resize_job: str | None = None
        self._main_app = None
        self._app_closing = False
        self._login_card: LoginCard | None = None
        self._signup_card: SignUpCard | None = None
        self._forgot_card: ForgotPasswordCard | None = None

        ensure_assets()
        self._build_auth_ui(initial_page)
        self.run()

    def _setup_auth_root(self) -> None:
        self.root.title("Yoga AI")
        self.root.minsize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)
        self.root.geometry(f"{WINDOW_MIN_WIDTH}x{WINDOW_MIN_HEIGHT}")
        self.root.configure(fg_color=AUTH_COLORS["bg_deep"])
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=LEFT_PANEL_WEIGHT)
        self.root.grid_columnconfigure(1, weight=RIGHT_PANEL_WEIGHT)

    def _build_auth_ui(self, initial_page: str = "login") -> None:
        self._setup_auth_root()
        self._left = LeftBrandPanel(self.root)
        self._left.grid(row=0, column=0, sticky="nsew")

        self._right = ctk.CTkFrame(
            self.root, fg_color=AUTH_COLORS["bg_panel"], corner_radius=0
        )
        self._right.grid(row=0, column=1, sticky="nsew")
        self._right.grid_rowconfigure(0, weight=1)
        self._right.grid_columnconfigure(0, weight=1)

        self._card_host = ctk.CTkFrame(self._right, fg_color="transparent")
        self._card_host.grid(row=0, column=0, sticky="n", padx=56, pady=48)
        self._card_host.grid_columnconfigure(0, weight=1)

        self.root.bind("<Configure>", self._on_root_resize, add="+")
        if initial_page == "signup":
            self._show_signup(animate=False)
        else:
            self._show_login(animate=False)
        self.root.after(100, lambda: self._center_window(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT))

    def _center_window(self, width: int, height: int) -> None:
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = max(0, (sw - width) // 2)
        y = max(0, (sh - height) // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def _on_root_resize(self, event=None) -> None:
        if event is not None and event.widget is not self.root:
            return
        if self._resize_job:
            self.root.after_cancel(self._resize_job)
        self._resize_job = self.root.after(120, self._apply_card_width)

    def _apply_card_width(self) -> None:
        self._resize_job = None
        if not hasattr(self, "_card_host") or not self._card_host.winfo_exists():
            return
        host_w = self._card_host.winfo_width()
        if host_w < 100:
            return
        card_w = min(520, max(host_w - 16, 400))
        for card in (self._login_card, self._signup_card, self._forgot_card):
            if card and card.winfo_exists():
                card.configure(width=card_w)

    def _clear_cards(self) -> None:
        if not hasattr(self, "_card_host"):
            return
        for child in self._card_host.winfo_children():
            child.destroy()
        self._login_card = None
        self._signup_card = None
        self._forgot_card = None

    def _show_login(self, animate: bool = True) -> None:
        self._clear_cards()
        self._login_card = LoginCard(
            self._card_host,
            on_sign_in_success=self._open_main_app,
            on_switch_signup=lambda: self._show_signup(animate=True),
            on_forgot_password=self._show_forgot_password,
            width=480,
        )
        self._login_card.grid(row=0, column=0, sticky="n")
        if animate:
            self._animator.pulse_card(self._login_card, self.root)

    def _show_forgot_password(self, email: str = "", animate: bool = True) -> None:
        self._clear_cards()
        self._forgot_card = ForgotPasswordCard(
            self._card_host,
            on_back_to_login=self._back_to_login_from_reset,
            initial_email=email,
            width=480,
        )
        self._forgot_card.grid(row=0, column=0, sticky="n")
        if animate:
            self._animator.pulse_card(self._forgot_card, self.root)

    def _back_to_login_from_reset(self, email: str = "") -> None:
        self._show_login(animate=True)
        if self._login_card and email:
            self._login_card.set_email(email)

    def _show_signup(self, animate: bool = True) -> None:
        self._clear_cards()
        self._signup_card = SignUpCard(
            self._card_host,
            on_switch_login=lambda: self._show_login(animate=True),
            width=480,
        )
        self._signup_card.grid(row=0, column=0, sticky="n")
        if animate:
            self._animator.pulse_card(self._signup_card, self.root)

    def _tear_down_ui(self) -> None:
        self.root.unbind("<Configure>")
        if self._resize_job:
            self.root.after_cancel(self._resize_job)
            self._resize_job = None
        for child in self.root.winfo_children():
            child.destroy()
        self._login_card = None
        self._signup_card = None
        self._forgot_card = None

    def _shutdown_main_app(self) -> None:
        if self._main_app and self._main_app.controller:
            self._main_app.controller.shutdown()
        self._main_app = None

    def _handle_window_close(self) -> None:
        """Close the entire application immediately (X button)."""
        if self._app_closing:
            return
        self._app_closing = True
        if self._resize_job:
            try:
                self.root.after_cancel(self._resize_job)
            except Exception:
                pass
            self._resize_job = None
        self._shutdown_main_app()
        try:
            self.root.quit()
            self.root.destroy()
        except Exception:
            pass

    def _open_main_app(self, user: dict) -> None:
        from ui.ctk_shell import ModernYogaApp

        # Reuse the same Tk root — a second CTk() breaks PhotoImage / pyimage refs.
        self._tear_down_ui()
        self.root.title(f"Yoga AI — {user.get('name', 'User')}")

        def on_logout():
            self._shutdown_main_app()
            self._tear_down_ui()
            self._build_auth_ui("login")
            if self._login_card:
                self._login_card.reset_fields()
            self.root.protocol("WM_DELETE_WINDOW", self._handle_window_close)

        self._main_app = ModernYogaApp(self.root, on_logout=on_logout, user=user)

    def run(self) -> None:
        self.root.mainloop()
