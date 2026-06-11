"""Glassmorphism login card — right panel sign-in form."""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk
from tkinter import messagebox

from ui.auth.components import (
    CustomInputField,
    GlassCard,
    GoogleSignInButton,
    GradientButton,
    GradientLabel,
)
from ui.auth.constants import AUTH_COLORS
from ui.auth.service import (
    AccountLockedError,
    authenticate,
    load_remembered_email,
    save_remembered_email,
    validate_email,
)


class LoginCard(GlassCard):
    """Sign-in form with remember me, forgot password, and social placeholder."""

    def __init__(
        self,
        master,
        on_sign_in_success: Callable[[dict], None],
        on_switch_signup: Callable[[], None],
        on_forgot_password: Callable[[str], None] | None = None,
        **kwargs,
    ):
        super().__init__(master, **kwargs)
        self._on_success = on_sign_in_success
        self._on_switch = on_switch_signup
        self._on_forgot = on_forgot_password
        self.email_var = ctk.StringVar(value=load_remembered_email())
        self.password_var = ctk.StringVar()
        self.remember_var = ctk.BooleanVar(value=bool(self.email_var.get()))
        self.grid_columnconfigure(0, weight=1)
        self._build()

    def _build(self) -> None:
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill=ctk.BOTH, expand=True, padx=52, pady=52)
        inner.grid_columnconfigure(0, weight=1)

        GradientLabel(inner, text="Welcome Back", font_size=32).grid(
            row=0, column=0, sticky="w", pady=(0, 10)
        )
        ctk.CTkLabel(
            inner,
            text="Sign in to continue your yoga journey",
            text_color=AUTH_COLORS["text_muted"],
            font=ctk.CTkFont(family="Segoe UI", size=14),
        ).grid(row=1, column=0, sticky="w", pady=(0, 32))

        self._email = CustomInputField(
            inner,
            label="Email Address",
            placeholder="you@example.com",
            icon="✉",
            textvariable=self.email_var,
        )
        self._email.grid(row=2, column=0, sticky="ew", pady=(0, 18))

        self._password = CustomInputField(
            inner,
            label="Password",
            placeholder="Enter your password",
            icon="🔒",
            show_toggle=True,
            textvariable=self.password_var,
        )
        self._password.grid(row=3, column=0, sticky="ew", pady=(0, 14))

        opts = ctk.CTkFrame(inner, fg_color="transparent")
        opts.grid(row=4, column=0, sticky="ew", pady=(0, 24))
        ctk.CTkCheckBox(
            opts,
            text="Remember Me",
            variable=self.remember_var,
            text_color=AUTH_COLORS["text_secondary"],
            fg_color=AUTH_COLORS["purple"],
            hover_color=AUTH_COLORS["purple_light"],
            border_color=AUTH_COLORS["card_border"],
            font=ctk.CTkFont(family="Segoe UI", size=12),
        ).pack(side=ctk.LEFT)
        ctk.CTkButton(
            opts,
            text="Forgot Password?",
            fg_color="transparent",
            hover_color=AUTH_COLORS["bg_panel"],
            text_color=AUTH_COLORS["cyan"],
            font=ctk.CTkFont(size=12),
            command=self._forgot_password,
        ).pack(side=ctk.RIGHT)

        GradientButton(inner, text="Sign In", command=self._handle_sign_in).grid(
            row=5, column=0, sticky="ew", pady=(0, 14)
        )
        GoogleSignInButton(inner, command=self._google_signin).grid(
            row=6, column=0, sticky="ew", pady=(0, 28)
        )

        footer = ctk.CTkFrame(inner, fg_color="transparent")
        footer.grid(row=7, column=0)
        ctk.CTkLabel(
            footer,
            text="Don't have an account?",
            text_color=AUTH_COLORS["text_muted"],
            font=ctk.CTkFont(family="Segoe UI", size=13),
        ).pack(side=ctk.LEFT, padx=(0, 6))
        ctk.CTkButton(
            footer,
            text="Create Account →",
            fg_color="transparent",
            hover_color=AUTH_COLORS["bg_panel"],
            text_color=AUTH_COLORS["purple_light"],
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            command=self._on_switch,
        ).pack(side=ctk.LEFT)

    def _forgot_password(self) -> None:
        if self._on_forgot:
            self._on_forgot(self._email.get().strip().lower())
            return
        messagebox.showinfo(
            "Forgot Password",
            "Password reset is not available in this build.\n"
            "Please contact your administrator or create a new account.",
        )

    def _google_signin(self) -> None:
        messagebox.showinfo(
            "Google Sign-In",
            "Google authentication is not configured.\n"
            "Please use email and password to sign in.",
        )

    def _handle_sign_in(self) -> None:
        email = self._email.get().strip().lower()
        password = self._password.get().strip()
        if not email or not password:
            messagebox.showwarning("Missing Fields", "Please fill out all fields.")
            return
        if not validate_email(email):
            messagebox.showerror("Invalid Email", "Please enter a valid email address.")
            return
        try:
            user = authenticate(email, password)
        except AccountLockedError as exc:
            messagebox.showerror(
                "Account Locked",
                f"Too many failed attempts.\n\nPlease wait {exc.seconds_left} seconds and try again.",
            )
            return
        if not user:
            messagebox.showerror("Login Failed", "Invalid email or password.")
            return
        save_remembered_email(email, self.remember_var.get())
        messagebox.showinfo("Success", f"Welcome, {user['name']}!")
        self._on_success(user)

    def reset_fields(self, email: str | None = None) -> None:
        self.password_var.set("")
        self.email_var.set(email if email is not None else load_remembered_email())

    def set_email(self, email: str) -> None:
        self.email_var.set(email)
