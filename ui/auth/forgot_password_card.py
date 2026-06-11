"""Forgot password card — reset password for registered accounts."""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk
from tkinter import messagebox

from ui.auth.components import CustomInputField, GlassCard, GradientButton, GradientLabel
from ui.auth.constants import AUTH_COLORS
from ui.auth.service import (
    email_exists,
    reset_password,
    validate_email,
    validate_password_strength,
)


class ForgotPasswordCard(GlassCard):
    """Let users reset their password using their registered email."""

    def __init__(
        self,
        master,
        on_back_to_login: Callable[[str], None],
        initial_email: str = "",
        **kwargs,
    ):
        super().__init__(master, **kwargs)
        self._on_back = on_back_to_login
        self.email_var = ctk.StringVar(value=initial_email)
        self.password_var = ctk.StringVar()
        self.confirm_var = ctk.StringVar()
        self.grid_columnconfigure(0, weight=1)
        self._build()

    def _build(self) -> None:
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill=ctk.BOTH, expand=True, padx=52, pady=48)
        inner.grid_columnconfigure(0, weight=1)

        GradientLabel(inner, text="Reset Password", font_size=30).grid(
            row=0, column=0, sticky="w", pady=(0, 10)
        )
        ctk.CTkLabel(
            inner,
            text="Enter your registered email and choose a new password",
            text_color=AUTH_COLORS["text_muted"],
            font=ctk.CTkFont(family="Segoe UI", size=14),
            wraplength=380,
            justify="left",
        ).grid(row=1, column=0, sticky="w", pady=(0, 28))

        self._email = CustomInputField(
            inner,
            label="Email Address",
            placeholder="you@example.com",
            icon="✉",
            textvariable=self.email_var,
        )
        self._email.grid(row=2, column=0, sticky="ew", pady=(0, 16))

        self._password = CustomInputField(
            inner,
            label="New Password",
            placeholder="Enter a new password",
            icon="🔒",
            show_toggle=True,
            textvariable=self.password_var,
        )
        self._password.grid(row=3, column=0, sticky="ew", pady=(0, 16))

        self._confirm = CustomInputField(
            inner,
            label="Confirm New Password",
            placeholder="Repeat your new password",
            icon="🔒",
            show_toggle=True,
            textvariable=self.confirm_var,
        )
        self._confirm.grid(row=4, column=0, sticky="ew", pady=(0, 24))

        GradientButton(inner, text="Reset Password", command=self._handle_reset).grid(
            row=5, column=0, sticky="ew", pady=(0, 20)
        )

        footer = ctk.CTkFrame(inner, fg_color="transparent")
        footer.grid(row=6, column=0)
        ctk.CTkLabel(
            footer,
            text="Remember your password?",
            text_color=AUTH_COLORS["text_muted"],
            font=ctk.CTkFont(family="Segoe UI", size=13),
        ).pack(side=ctk.LEFT, padx=(0, 6))
        ctk.CTkButton(
            footer,
            text="Back to Sign In →",
            fg_color="transparent",
            hover_color=AUTH_COLORS["bg_panel"],
            text_color=AUTH_COLORS["purple_light"],
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            command=lambda: self._on_back(self._email.get().strip().lower()),
        ).pack(side=ctk.LEFT)

    def _handle_reset(self) -> None:
        email = self._email.get().strip().lower()
        password = self._password.get().strip()
        confirm = self._confirm.get().strip()

        if not all([email, password, confirm]):
            messagebox.showwarning("Missing Fields", "Please fill out every field.")
            return
        if not validate_email(email):
            messagebox.showerror("Invalid Email", "Please enter a valid email address.")
            return
        if not email_exists(email):
            messagebox.showerror(
                "Account Not Found",
                "No account is registered with this email.\n\n"
                "Please check the email or create a new account.",
            )
            return
        ok, msg = validate_password_strength(password)
        if not ok:
            messagebox.showwarning("Weak Password", msg)
            return
        if password != confirm:
            messagebox.showerror("Password Mismatch", "Passwords do not match.")
            return
        if not reset_password(email, password):
            messagebox.showerror(
                "Reset Failed",
                "Could not update your password. Please try again.",
            )
            return

        messagebox.showinfo(
            "Password Reset",
            "Your password has been updated successfully.\n\n"
            "Please sign in with your new password.",
        )
        self._on_back(email)
