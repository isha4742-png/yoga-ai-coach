"""Glassmorphism sign-up card — registration form."""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk
from tkinter import messagebox

from ui.auth.components import CustomInputField, GlassCard, GradientButton, GradientLabel
from ui.auth.constants import AUTH_COLORS
from ui.auth.service import (
    email_exists,
    register_user,
    validate_email,
    validate_password_strength,
)


class SignUpCard(GlassCard):
    """Create account form matching login card styling."""

    def __init__(self, master, on_switch_login: Callable[[], None], **kwargs):
        super().__init__(master, **kwargs)
        self._on_switch = on_switch_login
        self.name_var = ctk.StringVar()
        self.email_var = ctk.StringVar()
        self.password_var = ctk.StringVar()
        self.confirm_var = ctk.StringVar()
        self.grid_columnconfigure(0, weight=1)
        self._build()

    def _build(self) -> None:
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill=ctk.BOTH, expand=True, padx=52, pady=44)
        inner.grid_columnconfigure(0, weight=1)

        GradientLabel(inner, text="Create Account", font_size=30).grid(
            row=0, column=0, sticky="w", pady=(0, 10)
        )
        ctk.CTkLabel(
            inner,
            text="Start your personalized yoga journey",
            text_color=AUTH_COLORS["text_muted"],
            font=ctk.CTkFont(family="Segoe UI", size=14),
        ).grid(row=1, column=0, sticky="w", pady=(0, 24))

        fields = [
            ("Full Name", "Your name", "👤", self.name_var, False),
            ("Email Address", "you@example.com", "✉", self.email_var, False),
            ("Password", "Create a password", "🔒", self.password_var, True),
            ("Confirm Password", "Repeat password", "🔒", self.confirm_var, True),
        ]
        row = 2
        self._inputs: list[CustomInputField] = []
        for label, ph, icon, var, toggle in fields:
            field = CustomInputField(
                inner,
                label=label,
                placeholder=ph,
                icon=icon,
                show_toggle=toggle,
                textvariable=var,
            )
            field.grid(row=row, column=0, sticky="ew", pady=(0, 14))
            self._inputs.append(field)
            row += 1

        GradientButton(inner, text="Sign Up", command=self._handle_sign_up).grid(
            row=row, column=0, sticky="ew", pady=(10, 24)
        )
        row += 1

        footer = ctk.CTkFrame(inner, fg_color="transparent")
        footer.grid(row=row, column=0)
        ctk.CTkLabel(
            footer,
            text="Already have an account?",
            text_color=AUTH_COLORS["text_muted"],
            font=ctk.CTkFont(family="Segoe UI", size=13),
        ).pack(side=ctk.LEFT, padx=(0, 6))
        ctk.CTkButton(
            footer,
            text="Sign In →",
            fg_color="transparent",
            hover_color=AUTH_COLORS["bg_panel"],
            text_color=AUTH_COLORS["purple_light"],
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            command=self._on_switch,
        ).pack(side=ctk.LEFT)

    def _handle_sign_up(self) -> None:
        name = self.name_var.get().strip()
        email = self._inputs[1].get().strip().lower()
        password = self._inputs[2].get().strip()
        confirm = self._inputs[3].get().strip()
        if not all([name, email, password, confirm]):
            messagebox.showwarning("Missing Fields", "Please fill out every field.")
            return
        if not validate_email(email):
            messagebox.showerror("Invalid Email", "Please enter a valid email address.")
            return
        ok, msg = validate_password_strength(password)
        if not ok:
            messagebox.showwarning("Weak Password", msg)
            return
        if password != confirm:
            messagebox.showerror("Password Mismatch", "Passwords do not match.")
            return
        if email_exists(email):
            messagebox.showerror("Duplicate Email", "This email is already registered.")
            return
        register_user(name, email, password)
        messagebox.showinfo("Success", "Account created successfully! Please sign in.")
        self._on_switch()
