"""
CustomTkinter application shell — sidebar navigation and six pages.

Presentation layer only; business logic lives in app.YogaAIApp.
"""

from __future__ import annotations

from typing import Dict, Optional

import tkinter as tk
import customtkinter as ctk
from tkinter import ttk

from ui.analytics_panel import AnalyticsPanel
from ui.ctk_adapter import CtkUIAdapter
from ui.theme import THEMES, get_theme


class ModernYogaShell:
    """Main window with sidebar and page container."""

    NAV_ITEMS = [
        ("dashboard", "Dashboard"),
        ("plan", "My Plan"),
        ("live", "Live Trainer"),
        ("analytics", "Analytics"),
        ("history", "History"),
        ("coach", "AI Coach"),
        ("settings", "Settings"),
    ]

    def __init__(self, root: ctk.CTk, theme_name: str = "dark"):
        self.root = root
        self.theme_name = theme_name
        self.theme = get_theme(theme_name)
        self.widgets: Dict[str, object] = {}
        self.pages: Dict[str, ctk.CTkFrame] = {}
        self._nav_buttons: Dict[str, ctk.CTkButton] = {}
        self._heading_labels: list[tuple] = []
        self.analytics_panel: Optional[AnalyticsPanel] = None
        self._active_page: str = "live"

        ctk.set_appearance_mode(self.theme["mode"])
        ctk.set_default_color_theme(self.theme["ctk_theme"])
        self.root.configure(fg_color=self.theme["bg"])
        self.root.minsize(1100, 720)

        self._build_layout()

    def _heading_label(self, parent, text: str, role: str = "text", **kwargs) -> ctk.CTkLabel:
        """Create a title/heading label and track it for theme refreshes."""
        color = self.theme.get(role, self.theme["text"])
        lbl = ctk.CTkLabel(parent, text=text, text_color=color, **kwargs)
        self._heading_labels.append((lbl, role))
        return lbl

    def _build_layout(self) -> None:
        body = ctk.CTkFrame(self.root, fg_color=self.theme["bg"], corner_radius=0)
        body.pack(fill=ctk.BOTH, expand=True)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        sidebar = ctk.CTkFrame(
            body, width=220, fg_color=self.theme["sidebar"], corner_radius=0
        )
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.grid_propagate(False)

        self.widgets["brand_title"] = self._heading_label(
            sidebar, text="Yoga AI", role="text",
            font=ctk.CTkFont(size=22, weight="bold"),
        )
        self.widgets["brand_title"].pack(anchor=ctk.W, padx=20, pady=(24, 4))
        self.widgets["brand_subtitle"] = self._heading_label(
            sidebar, text="Pose Coach", role="text_muted",
            font=ctk.CTkFont(size=12),
        )
        self.widgets["brand_subtitle"].pack(anchor=ctk.W, padx=20, pady=(0, 20))

        for page_id, label in self.NAV_ITEMS:
            btn = ctk.CTkButton(
                sidebar, text=label, anchor=ctk.W,
                fg_color="transparent", text_color=self.theme["text_muted"],
                hover_color=self.theme["sidebar_hover"], height=40,
                command=lambda p=page_id: self.show_page(p),
            )
            btn.pack(fill=ctk.X, padx=12, pady=2)
            self._nav_buttons[page_id] = btn

        self.content = ctk.CTkFrame(body, fg_color=self.theme["bg"], corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew", padx=0, pady=0)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        self._build_pages()
        self.show_page("live")

    def _page_shell(self, page_id: str, title: str, subtitle: str = "") -> ctk.CTkFrame:
        page = ctk.CTkFrame(self.content, fg_color=self.theme["bg"])
        self.pages[page_id] = page
        header = ctk.CTkFrame(page, fg_color="transparent")
        header.pack(fill=ctk.X, padx=24, pady=(20, 12))
        title_lbl = self._heading_label(
            header, text=title, role="text",
            font=ctk.CTkFont(size=24, weight="bold"),
        )
        title_lbl.pack(side=ctk.LEFT)
        self.widgets[f"page_{page_id}_title"] = title_lbl
        if subtitle:
            sub_lbl = self._heading_label(
                header, text=subtitle, role="text_muted",
                font=ctk.CTkFont(size=12),
            )
            sub_lbl.pack(side=ctk.LEFT, padx=(12, 0), pady=(8, 0))
            self.widgets[f"page_{page_id}_subtitle"] = sub_lbl
        return page

    def _card(self, parent, **kwargs) -> ctk.CTkFrame:
        return ctk.CTkFrame(
            parent, fg_color=self.theme["card"], corner_radius=12,
            border_width=1, border_color=self.theme["card_border"], **kwargs
        )

    def _stat_card(self, parent, title: str, key: str, accent_key: str = "accent", **grid_opts) -> ctk.CTkLabel:
        card = self._card(parent)
        if grid_opts:
            card.grid(**grid_opts, sticky="nsew")
        else:
            card.pack(side=ctk.LEFT, fill=ctk.BOTH, expand=True, padx=6, pady=6)

        accent = ctk.CTkFrame(
            card, fg_color=self.theme[accent_key], height=4, corner_radius=2,
        )
        accent.pack(fill=ctk.X, padx=14, pady=(14, 8))
        self._heading_label(
            card, text=title, role="text_muted",
            font=ctk.CTkFont(size=11, weight="bold"),
        ).pack(anchor=ctk.W, padx=14)
        val = ctk.CTkLabel(
            card, text="—", text_color=self.theme["text"],
            font=ctk.CTkFont(size=22, weight="bold"),
        )
        val.pack(anchor=ctk.W, padx=14, pady=(2, 14))
        self._heading_labels.append((val, "text"))
        self.widgets[key] = val
        return val

    def _themed_textbox(self, parent, **kwargs) -> ctk.CTkTextbox:
        defaults = {
            "fg_color": self.theme["surface"],
            "text_color": self.theme["text"],
            "border_width": 1,
            "border_color": self.theme["card_border"],
            "font": ctk.CTkFont(size=13),
        }
        defaults.update(kwargs)
        return ctk.CTkTextbox(parent, **defaults)

    def _build_pages(self) -> None:
        self._build_dashboard_page()
        self._build_plan_page()
        self._build_live_page()
        self._build_analytics_page()
        self._build_history_page()
        self._build_coach_page()
        self._build_settings_page()

    def _build_plan_page(self) -> None:
        from wellness_plan import GOALS, LEVELS, MINUTES_OPTIONS

        page = self._page_shell("plan", "My Plan", "Your goal, your personalized practice")
        body = ctk.CTkFrame(page, fg_color="transparent")
        body.pack(fill=ctk.BOTH, expand=True, padx=16, pady=(0, 16))
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        # Left: goal questionnaire
        form = self._card(body)
        form.grid(row=0, column=0, sticky="ns", padx=(0, 8))
        self._heading_label(
            form, text="Tell us about you", role="text",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(anchor=ctk.W, padx=18, pady=(16, 4))
        self._heading_label(
            form, text="We'll build a plan around your answers", role="text_muted",
            font=ctk.CTkFont(size=12),
        ).pack(anchor=ctk.W, padx=18, pady=(0, 14))

        self._heading_label(
            form, text="Why are you doing yoga?", role="text",
            font=ctk.CTkFont(weight="bold"),
        ).pack(anchor=ctk.W, padx=18, pady=(4, 2))
        self.widgets["plan_goal_var"] = ctk.StringVar(value=GOALS[0])
        ctk.CTkComboBox(
            form, variable=self.widgets["plan_goal_var"], values=GOALS, width=260,
        ).pack(anchor=ctk.W, padx=18, pady=(0, 12))

        self._heading_label(
            form, text="Your experience level", role="text",
            font=ctk.CTkFont(weight="bold"),
        ).pack(anchor=ctk.W, padx=18, pady=(4, 2))
        self.widgets["plan_level_var"] = ctk.StringVar(value=LEVELS[0])
        ctk.CTkSegmentedButton(
            form, values=LEVELS, variable=self.widgets["plan_level_var"],
        ).pack(anchor=ctk.W, padx=18, pady=(0, 12))

        self._heading_label(
            form, text="Minutes per day", role="text",
            font=ctk.CTkFont(weight="bold"),
        ).pack(anchor=ctk.W, padx=18, pady=(4, 2))
        self.widgets["plan_minutes_var"] = ctk.StringVar(value="20")
        ctk.CTkSegmentedButton(
            form, values=[str(m) for m in MINUTES_OPTIONS],
            variable=self.widgets["plan_minutes_var"],
        ).pack(anchor=ctk.W, padx=18, pady=(0, 16))

        ctk.CTkButton(
            form, text="Create My Plan", fg_color=self.theme["purple"], height=40,
            command=lambda: self._call("generate_wellness_plan"),
        ).pack(fill=ctk.X, padx=18, pady=(4, 8))
        self.widgets["plan_start_btn"] = ctk.CTkButton(
            form, text="Start Guided Practice", fg_color=self.theme["success"],
            height=40, state=ctk.DISABLED,
            command=lambda: self._call("start_plan_guided_practice"),
        )
        self.widgets["plan_start_btn"].pack(fill=ctk.X, padx=18, pady=(0, 18))

        # Right: plan display
        plan_card = self._card(body)
        plan_card.grid(row=0, column=1, sticky="nsew")
        self._heading_label(
            plan_card, text="Your Plan", role="success",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(anchor=ctk.W, padx=18, pady=(16, 6))
        self.widgets["plan_text_box"] = self._themed_textbox(
            plan_card, font=ctk.CTkFont(family="Consolas", size=13), wrap="word",
        )
        self.widgets["plan_text_box"].pack(fill=ctk.BOTH, expand=True, padx=18, pady=(0, 18))
        self.widgets["plan_text_box"].insert(
            "0.0",
            "No plan yet.\n\nAnswer the questions on the left and press "
            "'Create My Plan' to get your personalized yoga plan.",
        )
        self.widgets["plan_text_box"].configure(state=ctk.DISABLED)

    def _build_dashboard_page(self) -> None:
        page = self._page_shell("dashboard", "Dashboard", "Progress & personalized plan")
        body = ctk.CTkFrame(page, fg_color="transparent")
        body.pack(fill=ctk.BOTH, expand=True, padx=16, pady=(0, 16))
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(2, weight=1)

        toolbar = ctk.CTkFrame(body, fg_color="transparent")
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        toolbar.grid_columnconfigure(0, weight=1)
        self._heading_label(
            toolbar, text="Your progress at a glance", role="text_muted",
            font=ctk.CTkFont(size=13),
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkButton(
            toolbar, text="Refresh Dashboard", fg_color=self.theme["accent"],
            hover_color=self.theme["accent_hover"], width=160,
            command=lambda: self._call("refresh_dashboard_ui"),
        ).grid(row=0, column=1, sticky="e")

        stats_row = ctk.CTkFrame(body, fg_color="transparent")
        stats_row.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        for i in range(5):
            stats_row.grid_columnconfigure(i, weight=1)
        for col, (title, key, accent) in enumerate([
            ("Sessions", "dash_sessions", "accent"),
            ("Accuracy", "dash_accuracy", "success"),
            ("Stability", "dash_stability", "purple"),
            ("Next Pose", "dash_next_pose", "warning"),
            ("Best Hold", "dash_best_hold", "danger"),
        ]):
            self._stat_card(
                stats_row, title, key, accent_key=accent,
                row=0, column=col, padx=5, pady=0,
            )

        split = ctk.CTkFrame(body, fg_color="transparent")
        split.grid(row=2, column=0, sticky="nsew")
        split.grid_columnconfigure((0, 1), weight=1)
        split.grid_rowconfigure(0, weight=1)

        trend_card = self._card(split)
        trend_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6), pady=0)
        trend_card.grid_rowconfigure(1, weight=1)
        trend_card.grid_columnconfigure(0, weight=1)
        self._heading_label(
            trend_card, text="Accuracy Trend", role="text",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(14, 8))
        self.widgets["dash_trend_box"] = self._themed_textbox(trend_card, wrap="word")
        self.widgets["dash_trend_box"].grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        self.widgets["dash_trend_box"].insert("0.0", "No trend data yet.")
        self.widgets["dash_trend_box"].configure(state=ctk.DISABLED)

        rec_card = self._card(split)
        rec_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0), pady=0)
        rec_card.grid_rowconfigure(1, weight=1)
        rec_card.grid_columnconfigure(0, weight=1)
        self._heading_label(
            rec_card, text="Recommendations", role="accent",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(14, 8))
        self.widgets["dash_rec_box"] = self._themed_textbox(rec_card, wrap="word")
        self.widgets["dash_rec_box"].grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        self.widgets["dash_rec_box"].insert("0.0", "Complete a session to get recommendations.")
        self.widgets["dash_rec_box"].configure(state=ctk.DISABLED)

    def _live_stat_card(self, parent, title: str, key: str, accent_key: str, column: int) -> None:
        card = ctk.CTkFrame(
            parent, fg_color=self.theme["surface"], corner_radius=10,
            border_width=1, border_color=self.theme["card_border"],
        )
        card.grid(row=0, column=column, sticky="nsew", padx=3, pady=0)
        ctk.CTkLabel(
            card, text=title, text_color=self.theme[accent_key],
            font=ctk.CTkFont(size=10, weight="bold"),
        ).pack(anchor=ctk.W, padx=10, pady=(8, 0))
        lbl = ctk.CTkLabel(
            card, text="—", text_color=self.theme["text"],
            font=ctk.CTkFont(size=15, weight="bold"), wraplength=90,
        )
        lbl.pack(anchor=ctk.W, padx=10, pady=(2, 8))
        self._heading_labels.append((lbl, "text"))
        self.widgets[key] = lbl

    def _build_live_page(self) -> None:
        page = self._page_shell("live", "Live Trainer", "Real-time pose coaching")
        body = ctk.CTkFrame(page, fg_color="transparent")
        body.pack(fill=ctk.BOTH, expand=True, padx=16, pady=(0, 16))
        body.grid_columnconfigure(0, weight=3)
        body.grid_columnconfigure(1, weight=2)
        body.grid_rowconfigure(0, weight=1)

        # ── Left: camera studio ──
        left = self._card(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left.grid_rowconfigure(1, weight=1)
        left.grid_columnconfigure(0, weight=1)

        live_hdr = ctk.CTkFrame(left, fg_color="transparent")
        live_hdr.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))
        self._heading_label(
            live_hdr, text="📷  Live Session", role="text",
            font=ctk.CTkFont(size=15, weight="bold"),
        ).pack(side=ctk.LEFT)
        self.widgets["webcam_status"] = ctk.CTkLabel(
            live_hdr, text="● Idle", fg_color=self.theme["sidebar_hover"],
            corner_radius=8, text_color=self.theme["text_muted"],
            font=ctk.CTkFont(size=11), padx=10, pady=4,
        )
        self.widgets["webcam_status"].pack(side=ctk.RIGHT)

        self.widgets["preview_container"] = ctk.CTkFrame(
            left, fg_color=self.theme["surface"], corner_radius=12,
        )
        self.widgets["preview_container"].grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 8))
        self.widgets["preview_label"] = tk.Label(
            self.widgets["preview_container"],
            text="🧘  Ready to practice\n\nStart your webcam or upload a photo\nto get real-time pose coaching",
            bg=self.theme["surface"],
            fg=self.theme["text_muted"],
            anchor=tk.CENTER, justify=tk.CENTER,
            font=("Segoe UI", 13), wraplength=520,
        )
        self.widgets["preview_label"].pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        chips = ctk.CTkFrame(left, fg_color="transparent")
        chips.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 8))
        self.widgets["calibration_label"] = ctk.CTkLabel(
            chips, text="Calibration: pending", fg_color=self.theme["surface"],
            corner_radius=6, text_color=self.theme["text_muted"],
            font=ctk.CTkFont(size=11), padx=8, pady=4,
        )
        self.widgets["calibration_label"].pack(side=ctk.LEFT, padx=(0, 6))
        self.widgets["guided_status_label"] = ctk.CTkLabel(
            chips, text="Guided: Off", fg_color=self.theme["surface"],
            corner_radius=6, text_color=self.theme["text_muted"],
            font=ctk.CTkFont(size=11), padx=8, pady=4,
        )
        self.widgets["guided_status_label"].pack(side=ctk.LEFT)

        btn_row = ctk.CTkFrame(left, fg_color="transparent")
        btn_row.grid(row=3, column=0, sticky="ew", padx=14, pady=(0, 14))
        for i in range(4):
            btn_row.grid_columnconfigure(i, weight=1)
        self.widgets["webcam_btn"] = ctk.CTkButton(
            btn_row, text="📷  Start", fg_color=self.theme["purple"],
            hover_color=self.theme["sidebar_active"], height=40,
            command=lambda: self._call("toggle_webcam"),
        )
        self.widgets["webcam_btn"].grid(row=0, column=0, sticky="ew", padx=3)
        self.widgets["upload_btn"] = ctk.CTkButton(
            btn_row, text="📁  Upload", fg_color=self.theme["accent"],
            hover_color=self.theme["accent_hover"], height=40,
            command=lambda: self._call("upload_image"),
        )
        self.widgets["upload_btn"].grid(row=0, column=1, sticky="ew", padx=3)
        self.widgets["analyze_btn"] = ctk.CTkButton(
            btn_row, text="✓  Analyze", fg_color=self.theme["success"],
            height=40, state=ctk.DISABLED,
            command=lambda: self._call("analyze_pose"),
        )
        self.widgets["analyze_btn"].grid(row=0, column=2, sticky="ew", padx=3)
        self.widgets["clear_btn"] = ctk.CTkButton(
            btn_row, text="✕  Clear", fg_color=self.theme["danger"],
            height=40, state=ctk.DISABLED,
            command=lambda: self._call("clear_image"),
        )
        self.widgets["clear_btn"].grid(row=0, column=3, sticky="ew", padx=3)

        # ── Right: coach panel ──
        right = ctk.CTkFrame(body, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(4, weight=5)

        stats_row = ctk.CTkFrame(right, fg_color="transparent")
        stats_row.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        for i in range(4):
            stats_row.grid_columnconfigure(i, weight=1)
        self._live_stat_card(stats_row, "CONFIDENCE", "live_stat_confidence", "accent", 0)
        self._live_stat_card(stats_row, "POSE", "live_stat_pose", "purple", 1)
        self._live_stat_card(stats_row, "FORM SCORE", "live_stat_score", "success", 2)
        self._live_stat_card(stats_row, "STABILITY", "live_stat_stability", "warning", 3)

        pose_card = self._card(right)
        pose_card.grid(row=1, column=0, sticky="ew", pady=(0, 6))
        pose_inner = ctk.CTkFrame(pose_card, fg_color="transparent")
        pose_inner.pack(fill=ctk.X, padx=12, pady=10)
        pose_inner.grid_columnconfigure(1, weight=1)
        self._heading_label(
            pose_inner, text="Target Pose", role="text_muted",
            font=ctk.CTkFont(size=11, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.widgets["pose_var"] = ctk.StringVar(value="Auto-Detect")
        self.widgets["pose_combo"] = ctk.CTkComboBox(
            pose_inner, variable=self.widgets["pose_var"], values=["Auto-Detect"],
            command=lambda _: self._call("on_pose_selected"), height=32,
        )
        self.widgets["pose_combo"].grid(row=0, column=1, sticky="ew")
        ctk.CTkButton(
            pose_inner, text="Library", width=70, height=32,
            fg_color=self.theme["sidebar_hover"], text_color=self.theme["text"],
            command=lambda: self._call("open_pose_library"),
        ).grid(row=0, column=2, padx=(8, 0))

        compact = ctk.CTkFrame(right, fg_color="transparent")
        compact.grid(row=2, column=0, sticky="ew", pady=(0, 6))
        compact.grid_columnconfigure(0, weight=3)
        compact.grid_columnconfigure(1, weight=2)

        hold_card = self._card(compact)
        hold_card.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        hold_hdr = ctk.CTkFrame(hold_card, fg_color="transparent")
        hold_hdr.pack(fill=ctk.X, padx=10, pady=(8, 2))
        self._heading_label(
            hold_hdr, text="⏱  Hold Timer", role="text",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).pack(side=ctk.LEFT)
        self.widgets["hold_current"] = ctk.CTkLabel(
            hold_hdr, text="0.0s", text_color=self.theme["accent"],
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.widgets["hold_current"].pack(side=ctk.RIGHT)
        timer_row = ctk.CTkFrame(hold_card, fg_color="transparent")
        timer_row.pack(fill=ctk.X, padx=10)
        self.widgets["hold_best"] = ctk.CTkLabel(
            timer_row, text="Best: 0.0s", text_color=self.theme["warning"],
            font=ctk.CTkFont(size=11),
        )
        self.widgets["hold_best"].pack(side=ctk.LEFT)
        self.widgets["hold_target"] = ctk.CTkLabel(
            timer_row, text="Target: 15s", text_color=self.theme["text_muted"],
            font=ctk.CTkFont(size=11),
        )
        self.widgets["hold_target"].pack(side=ctk.RIGHT)
        self.widgets["hold_progress"] = ctk.CTkProgressBar(
            hold_card, progress_color=self.theme["success"], height=8,
        )
        self.widgets["hold_progress"].pack(fill=ctk.X, padx=10, pady=(6, 10))
        self.widgets["hold_progress"].set(0)

        tools = ctk.CTkFrame(compact, fg_color="transparent")
        tools.grid(row=0, column=1, sticky="nsew", padx=(4, 0))
        tools.grid_rowconfigure((0, 1), weight=1)
        self.widgets["guided_btn"] = ctk.CTkButton(
            tools, text="▶  Guided", fg_color=self.theme["purple"], text_color="white",
            height=36, command=lambda: self._call("toggle_guided_session"),
        )
        self.widgets["guided_btn"].grid(row=0, column=0, sticky="nsew", pady=(0, 3))
        self.widgets["compare_btn"] = ctk.CTkButton(
            tools, text="⇄  Compare", fg_color=self.theme["sidebar_hover"],
            text_color=self.theme["text"], height=36,
            command=lambda: self._call("open_pose_comparison"),
        )
        self.widgets["compare_btn"].grid(row=1, column=0, sticky="nsew", pady=(3, 0))

        fb_card = self._card(right)
        fb_card.grid(row=4, column=0, sticky="nsew", pady=(0, 6))
        fb_card.grid_rowconfigure(1, weight=1)
        fb_card.grid_columnconfigure(0, weight=1)
        fb_hdr = ctk.CTkFrame(fb_card, fg_color="transparent")
        fb_hdr.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 4))
        self._heading_label(
            fb_hdr, text="💬  Coach Feedback", role="danger",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(side=ctk.LEFT)
        self.widgets["live_score_sub"] = ctk.CTkLabel(
            fb_hdr, text="", text_color=self.theme["text_muted"],
            font=ctk.CTkFont(size=11),
        )
        self.widgets["live_score_sub"].pack(side=ctk.RIGHT)
        self.widgets["feedback_box"] = self._themed_textbox(
            fb_card, wrap="word", font=ctk.CTkFont(size=13),
        )
        self.widgets["feedback_box"].grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        self.widgets["feedback_box"].insert("0.0", "Your coach will guide you here once a pose is detected.")
        self.widgets["feedback_box"].configure(state=ctk.DISABLED)

        angles_card = self._card(right)
        angles_card.grid(row=5, column=0, sticky="ew")
        self._heading_label(
            angles_card, text="📐  Joint Angles", role="text_muted",
            font=ctk.CTkFont(size=11),
        ).pack(anchor=ctk.W, padx=12, pady=(8, 2))
        self.widgets["angles_box"] = self._themed_textbox(
            angles_card, height=56, font=ctk.CTkFont(family="Consolas", size=11), wrap="word",
        )
        self.widgets["angles_box"].pack(fill=ctk.X, padx=12, pady=(0, 10))
        self.widgets["angles_box"].insert("0.0", "Angles appear after detection.")
        self.widgets["angles_box"].configure(state=ctk.DISABLED)

        # Hidden labels kept for adapter backward-compat (not displayed)
        for key in (
            "confidence_label", "detected_pose_label", "rule_score_label",
            "predicted_score_label", "model_conf_label", "current_stability_label",
            "avg_stability_label", "stability_trend_label",
        ):
            self.widgets[key] = ctk.CTkLabel(self.root, text="")

    def _build_analytics_page(self) -> None:
        page = self._page_shell("analytics", "Analytics", "Charts & performance metrics")
        body = ctk.CTkFrame(page, fg_color="transparent")
        body.pack(fill=ctk.BOTH, expand=True, padx=16, pady=(0, 16))
        hdr = ctk.CTkFrame(body, fg_color="transparent")
        hdr.pack(fill=ctk.X)
        ctk.CTkButton(
            hdr, text="Refresh Analytics", fg_color=self.theme["accent"],
            command=lambda: self._call("refresh_analytics_ui"),
        ).pack(side=ctk.RIGHT, padx=8, pady=8)
        self.analytics_panel = AnalyticsPanel(body, self.theme)

    def _style_session_tree(self) -> None:
        """Apply dark/light styling to the session history Treeview."""
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        t = self.theme
        style.configure(
            "History.Treeview",
            background=t["surface"],
            foreground=t["text"],
            fieldbackground=t["surface"],
            borderwidth=0,
            rowheight=30,
            font=("Segoe UI", 11),
        )
        style.configure(
            "History.Treeview.Heading",
            background=t["card"],
            foreground=t["text"],
            borderwidth=0,
            relief="flat",
            font=("Segoe UI", 11, "bold"),
        )
        style.map(
            "History.Treeview",
            background=[("selected", t["sidebar_active"])],
            foreground=[("selected", "#ffffff")],
        )
        tree = self.widgets.get("session_tree")
        if tree:
            try:
                tree.configure(style="History.Treeview")
            except Exception:
                pass

    def _build_history_page(self) -> None:
        page = self._page_shell("history", "History", "Sessions & replay")
        body = ctk.CTkFrame(page, fg_color="transparent")
        body.pack(fill=ctk.BOTH, expand=True, padx=16, pady=(0, 16))
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=3)
        body.grid_rowconfigure(2, weight=2)

        toolbar = ctk.CTkFrame(body, fg_color="transparent")
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        toolbar.grid_columnconfigure(0, weight=1)
        self._heading_label(
            toolbar, text="Browse recorded sessions", role="text_muted",
            font=ctk.CTkFont(size=13),
        ).grid(row=0, column=0, sticky="w")
        btn_frame = ctk.CTkFrame(toolbar, fg_color="transparent")
        btn_frame.grid(row=0, column=1, sticky="e")
        for text, method, accent in [
            ("Refresh", "refresh_history", "accent"),
            ("Replay", "open_session_replay", "purple"),
            ("Analyze Heatmap", "open_session_analysis", "sidebar_hover"),
        ]:
            ctk.CTkButton(
                btn_frame, text=text,
                fg_color=self.theme[accent],
                hover_color=self.theme.get("accent_hover", self.theme["sidebar_hover"]),
                text_color="white" if accent in ("accent", "purple") else self.theme["text"],
                width=130, command=lambda m=method: self._call(m),
            ).pack(side=ctk.LEFT, padx=4)

        split = ctk.CTkFrame(body, fg_color="transparent")
        split.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        split.grid_columnconfigure(0, weight=3)
        split.grid_columnconfigure(1, weight=2)
        split.grid_rowconfigure(0, weight=1)

        list_card = self._card(split)
        list_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        list_card.grid_rowconfigure(1, weight=1)
        list_card.grid_columnconfigure(0, weight=1)
        self._heading_label(
            list_card, text="Sessions", role="text",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 6))

        tree_host = ctk.CTkFrame(list_card, fg_color=self.theme["surface"], corner_radius=8)
        tree_host.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        tree_host.grid_columnconfigure(0, weight=1)
        tree_host.grid_rowconfigure(0, weight=1)

        columns = ("id", "type", "started", "pose", "accuracy", "frames")
        tree = ttk.Treeview(
            tree_host, columns=columns, show="headings",
            style="History.Treeview", selectmode="browse",
        )
        vsb = ttk.Scrollbar(tree_host, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        for col, label, w in zip(
            columns,
            ["ID", "Type", "Started", "Pose", "Avg %", "Frames"],
            [44, 64, 150, 120, 64, 56],
        ):
            tree.heading(col, text=label)
            tree.column(col, width=w, anchor=tk.W)
        tree.bind("<<TreeviewSelect>>", lambda e: self._call("_on_session_history_select", e))
        self.widgets["session_tree"] = tree
        self._style_session_tree()

        detail_card = self._card(split)
        detail_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        detail_card.grid_rowconfigure(1, weight=1)
        detail_card.grid_columnconfigure(0, weight=1)
        self._heading_label(
            detail_card, text="Session Details", role="accent",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 6))
        self.widgets["history_detail_box"] = self._themed_textbox(
            detail_card, wrap="word", font=ctk.CTkFont(size=13),
        )
        self.widgets["history_detail_box"].grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        self.widgets["history_detail_box"].insert(
            "0.0", "Select a session from the list, then use Replay or Analyze Heatmap.",
        )
        self.widgets["history_detail_box"].configure(state=ctk.DISABLED)

        replay_card = self._card(body)
        replay_card.grid(row=2, column=0, sticky="nsew")
        replay_card.grid_columnconfigure(1, weight=1)
        replay_card.grid_rowconfigure(1, weight=1)
        self.widgets["replay_status"] = self._heading_label(
            replay_card, text="Replay — select a session and press Play",
            role="text_muted", font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.widgets["replay_status"].grid(row=0, column=0, columnspan=3, sticky="w", padx=14, pady=(12, 6))

        replay_img_frame = ctk.CTkFrame(
            replay_card, fg_color=self.theme["surface"], corner_radius=8, width=320, height=200,
        )
        replay_img_frame.grid(row=1, column=0, sticky="nsw", padx=(14, 8), pady=(0, 12))
        replay_img_frame.grid_propagate(False)
        self.widgets["replay_preview"] = tk.Label(
            replay_img_frame,
            text="No frame loaded",
            bg=self.theme["surface"],
            fg=self.theme["text_muted"],
            anchor=tk.CENTER,
        )
        self.widgets["replay_preview"].pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        self.widgets["replay_feedback_box"] = self._themed_textbox(
            replay_card, wrap="word", font=ctk.CTkFont(size=12),
        )
        self.widgets["replay_feedback_box"].grid(
            row=1, column=1, sticky="nsew", padx=(0, 8), pady=(0, 12),
        )
        self.widgets["replay_feedback_box"].insert("0.0", "Frame feedback will appear here during replay.")
        self.widgets["replay_feedback_box"].configure(state=ctk.DISABLED)

        ctrl = ctk.CTkFrame(replay_card, fg_color="transparent")
        ctrl.grid(row=1, column=2, sticky="ns", padx=(0, 14), pady=(0, 12))
        for text, method in [
            ("Back", "_replay_step_backward"),
            ("Play", "_replay_play"),
            ("Pause", "_replay_pause"),
            ("Forward", "_replay_step_forward"),
        ]:
            ctk.CTkButton(
                ctrl, text=text, width=90, height=36,
                fg_color=self.theme["accent"] if text == "Play" else self.theme["sidebar_hover"],
                text_color="white" if text == "Play" else self.theme["text"],
                command=lambda m=method: self._call(m),
            ).pack(pady=4)

    def _ask_coach_prompt(self, question: str) -> None:
        """Fill the coach input and submit a suggested question."""
        entry = self.widgets.get("voice_question_entry")
        if entry:
            entry.delete(0, "end")
            entry.insert(0, question)
        self._call("ask_voice_coach_text", question)

    def _build_coach_page(self) -> None:
        page = self._page_shell("coach", "AI Coach", "Your personal yoga mentor")
        body = ctk.CTkFrame(page, fg_color="transparent")
        body.pack(fill=ctk.BOTH, expand=True, padx=16, pady=(0, 16))
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=3)
        body.grid_rowconfigure(2, weight=2)

        # --- Coach hero / summary ---
        hero = self._card(body)
        hero.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        hero.grid_columnconfigure(0, weight=1)

        hero_top = ctk.CTkFrame(hero, fg_color="transparent")
        hero_top.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 8))
        hero_top.grid_columnconfigure(0, weight=1)

        title_row = ctk.CTkFrame(hero_top, fg_color="transparent")
        title_row.pack(fill=ctk.X)
        avatar = ctk.CTkFrame(
            title_row, width=48, height=48, corner_radius=24,
            fg_color=self.theme["purple"],
        )
        avatar.pack(side=ctk.LEFT, padx=(0, 12))
        avatar.pack_propagate(False)
        ctk.CTkLabel(
            avatar, text="🧘", font=ctk.CTkFont(size=22),
        ).place(relx=0.5, rely=0.5, anchor="center")

        text_col = ctk.CTkFrame(title_row, fg_color="transparent")
        text_col.pack(side=ctk.LEFT, fill=ctk.X, expand=True)
        self.widgets["coach_greeting"] = self._heading_label(
            text_col, text="Hi! I'm your AI Yoga Coach", role="text",
            font=ctk.CTkFont(size=18, weight="bold"),
        )
        self.widgets["coach_greeting"].pack(anchor=ctk.W)
        self.widgets["coach_subtitle"] = self._heading_label(
            text_col,
            text="Ask me about your form, progress, or what to practice next.",
            role="text_muted", font=ctk.CTkFont(size=13),
        )
        self.widgets["coach_subtitle"].pack(anchor=ctk.W, pady=(2, 0))

        ctk.CTkButton(
            title_row, text="Refresh", width=100,
            fg_color=self.theme["accent"], hover_color=self.theme["accent_hover"],
            command=lambda: self._call("refresh_coach_ui"),
        ).pack(side=ctk.RIGHT, padx=(8, 0))

        stats_row = ctk.CTkFrame(hero, fg_color="transparent")
        stats_row.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 14))
        for i in range(4):
            stats_row.grid_columnconfigure(i, weight=1)
        for col, (title, key, accent) in enumerate([
            ("Sessions", "coach_stat_sessions", "accent"),
            ("Avg Accuracy", "coach_stat_accuracy", "success"),
            ("Focus Pose", "coach_stat_focus", "warning"),
            ("Progress", "coach_stat_trend", "purple"),
        ]):
            card = ctk.CTkFrame(
                stats_row, fg_color=self.theme["surface"], corner_radius=10,
                border_width=1, border_color=self.theme["card_border"],
            )
            card.grid(row=0, column=col, sticky="nsew", padx=5, pady=4)
            ctk.CTkLabel(
                card, text=title, text_color=self.theme[accent],
                font=ctk.CTkFont(size=11, weight="bold"),
            ).pack(anchor=ctk.W, padx=12, pady=(10, 0))
            lbl = ctk.CTkLabel(
                card, text="—", text_color=self.theme["text"],
                font=ctk.CTkFont(size=16, weight="bold"), wraplength=140,
            )
            lbl.pack(anchor=ctk.W, padx=12, pady=(2, 10))
            self._heading_labels.append((lbl, "text"))
            self.widgets[key] = lbl

        # --- Chat panel ---
        chat_card = self._card(body)
        chat_card.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        chat_card.grid_rowconfigure(1, weight=1)
        chat_card.grid_columnconfigure(0, weight=1)

        chat_hdr = ctk.CTkFrame(chat_card, fg_color="transparent")
        chat_hdr.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 4))
        self._heading_label(
            chat_hdr, text="💬  Coach Chat", role="purple",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(side=ctk.LEFT)
        self.widgets["voice_status"] = self._heading_label(
            chat_hdr, text="● Online — ready to help", role="success",
            font=ctk.CTkFont(size=12),
        )
        self.widgets["voice_status"].pack(side=ctk.RIGHT)

        self.widgets["voice_chat_box"] = self._themed_textbox(
            chat_card, wrap="word", font=ctk.CTkFont(size=13),
        )
        self.widgets["voice_chat_box"].grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 8))
        welcome = (
            "🧘  Welcome! I'm your personal yoga coach.\n\n"
            "I analyze your session history, pose accuracy, and common mistakes "
            "to give you tailored advice. You can speak or type — try a quick "
            "question below to get started.\n"
        )
        self.widgets["voice_chat_box"].insert("0.0", welcome)
        self.widgets["voice_chat_box"].configure(state=ctk.DISABLED)

        prompts = ctk.CTkFrame(chat_card, fg_color="transparent")
        prompts.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 6))
        self._heading_label(
            prompts, text="Quick questions:", role="text_muted",
            font=ctk.CTkFont(size=11),
        ).pack(anchor=ctk.W, pady=(0, 4))
        prompt_row = ctk.CTkFrame(prompts, fg_color="transparent")
        prompt_row.pack(fill=ctk.X)
        for q in [
            "What should I improve?",
            "How is my balance?",
            "Recommend today's practice",
            "Which pose is weakest?",
        ]:
            ctk.CTkButton(
                prompt_row, text=q, height=28,
                fg_color=self.theme["sidebar_hover"],
                hover_color=self.theme["sidebar_active"],
                text_color=self.theme["text"],
                font=ctk.CTkFont(size=11),
                command=lambda question=q: self._ask_coach_prompt(question),
            ).pack(side=ctk.LEFT, padx=(0, 6), pady=2)

        voice_row = ctk.CTkFrame(chat_card, fg_color="transparent")
        voice_row.grid(row=3, column=0, sticky="ew", padx=14, pady=(0, 14))
        self.widgets["voice_ask_btn"] = ctk.CTkButton(
            voice_row, text="🎤  Ask with Voice", fg_color=self.theme["purple"],
            hover_color=self.theme["sidebar_active"], width=140, height=38,
            command=lambda: self._call("start_voice_coach_question"),
        )
        self.widgets["voice_ask_btn"].pack(side=ctk.LEFT, padx=(0, 8))
        self.widgets["voice_question_var"] = ctk.StringVar()
        self.widgets["voice_question_entry"] = ctk.CTkEntry(
            voice_row,
            textvariable=self.widgets["voice_question_var"],
            placeholder_text="Ask your coach anything...",
            height=38, font=ctk.CTkFont(size=13),
        )
        self.widgets["voice_question_entry"].pack(side=ctk.LEFT, fill=ctk.X, expand=True, padx=4)
        self.widgets["voice_question_entry"].bind("<Return>", self._on_voice_entry_return)
        ctk.CTkButton(
            voice_row, text="Send", width=80, height=38,
            fg_color=self.theme["accent"], hover_color=self.theme["accent_hover"],
            command=self._submit_voice_text_question,
        ).pack(side=ctk.LEFT, padx=4)

        # --- Insights + Recommendations ---
        split = ctk.CTkFrame(body, fg_color="transparent")
        split.grid(row=2, column=0, sticky="nsew")
        split.grid_columnconfigure((0, 1), weight=1)
        split.grid_rowconfigure(0, weight=1)

        ins_card = self._card(split)
        ins_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        ins_card.grid_rowconfigure(1, weight=1)
        ins_card.grid_columnconfigure(0, weight=1)
        self._heading_label(
            ins_card, text="📊  Performance Insights", role="text",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 6))
        self.widgets["coach_insights_box"] = self._themed_textbox(
            ins_card, wrap="word", font=ctk.CTkFont(size=12),
        )
        self.widgets["coach_insights_box"].grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        self.widgets["coach_insights_box"].insert(
            "0.0", "Complete a few sessions to unlock personalized insights.",
        )
        self.widgets["coach_insights_box"].configure(state=ctk.DISABLED)

        rec_card = self._card(split)
        rec_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        rec_card.grid_rowconfigure(1, weight=1)
        rec_card.grid_columnconfigure(0, weight=1)
        self._heading_label(
            rec_card, text="🎯  Coach Recommendations", role="success",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 6))
        self.widgets["coach_rec_box"] = self._themed_textbox(
            rec_card, wrap="word", font=ctk.CTkFont(size=12),
        )
        self.widgets["coach_rec_box"].grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        self.widgets["coach_rec_box"].insert(
            "0.0", "Your coach will suggest poses and drills here after your first session.",
        )
        self.widgets["coach_rec_box"].configure(state=ctk.DISABLED)

    def _build_settings_page(self) -> None:
        page = self._page_shell("settings", "Settings", "Preferences & account")
        body = ctk.CTkFrame(page, fg_color="transparent")
        body.pack(fill=ctk.BOTH, expand=True, padx=16, pady=(0, 16))
        body.grid_columnconfigure((0, 1), weight=1)
        body.grid_rowconfigure(0, weight=1)

        left = ctk.CTkFrame(body, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        right = ctk.CTkFrame(body, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        self.widgets["settings_body"] = body
        self.widgets["settings_left"] = left
        self.widgets["settings_right"] = right

        # --- Audio feedback ---
        audio_card = self._card(left)
        audio_card.pack(fill=ctk.X, pady=(0, 10))
        self._heading_label(
            audio_card, text="🔊  Audio Feedback", role="text",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor=ctk.W, padx=16, pady=(14, 4))
        self._heading_label(
            audio_card,
            text="Spoken corrections while you practice in Live Trainer.",
            role="text_muted", font=ctk.CTkFont(size=12),
        ).pack(anchor=ctk.W, padx=16, pady=(0, 10))

        self.widgets["audio_enabled_var"] = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            audio_card, text="Enable voice feedback during practice",
            variable=self.widgets["audio_enabled_var"],
            command=lambda: self._call("_on_audio_toggle"),
            font=ctk.CTkFont(size=13),
        ).pack(anchor=ctk.W, padx=16, pady=(0, 12))

        vol_hdr = ctk.CTkFrame(audio_card, fg_color="transparent")
        vol_hdr.pack(fill=ctk.X, padx=16)
        self._heading_label(vol_hdr, text="Volume", role="text_muted", font=ctk.CTkFont(size=12)).pack(side=ctk.LEFT)
        self.widgets["audio_volume_val"] = ctk.CTkLabel(
            vol_hdr, text="80%", text_color=self.theme["accent"], font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.widgets["audio_volume_val"].pack(side=ctk.RIGHT)
        self.widgets["audio_volume"] = ctk.CTkSlider(
            audio_card, from_=0, to=100,
            command=lambda v: self._on_settings_volume(v),
        )
        self.widgets["audio_volume"].pack(fill=ctk.X, padx=16, pady=(4, 12))
        self.widgets["audio_volume"].set(80)

        freq_hdr = ctk.CTkFrame(audio_card, fg_color="transparent")
        freq_hdr.pack(fill=ctk.X, padx=16)
        self._heading_label(
            freq_hdr, text="Speech frequency (seconds between cues)", role="text_muted",
            font=ctk.CTkFont(size=12),
        ).pack(side=ctk.LEFT)
        self.widgets["audio_freq_val"] = ctk.CTkLabel(
            freq_hdr, text="3s", text_color=self.theme["accent"], font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.widgets["audio_freq_val"].pack(side=ctk.RIGHT)
        self.widgets["audio_freq"] = ctk.CTkSlider(
            audio_card, from_=1, to=10, number_of_steps=9,
            command=lambda v: self._on_settings_freq(v),
        )
        self.widgets["audio_freq"].pack(fill=ctk.X, padx=16, pady=(4, 16))
        self.widgets["audio_freq"].set(3)

        # --- Appearance ---
        theme_card = self._card(left)
        theme_card.pack(fill=ctk.X, pady=(0, 10))
        self._heading_label(
            theme_card, text="🎨  Appearance", role="text",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor=ctk.W, padx=16, pady=(14, 4))
        self._heading_label(
            theme_card, text="Switch between dark and light mode for the entire app.",
            role="text_muted", font=ctk.CTkFont(size=12),
        ).pack(anchor=ctk.W, padx=16, pady=(0, 10))
        self.widgets["theme_var"] = ctk.StringVar(value=self.theme_name)
        ctk.CTkSegmentedButton(
            theme_card, values=["dark", "light"], variable=self.widgets["theme_var"],
            command=lambda v: self._call("switch_theme", v),
        ).pack(fill=ctk.X, padx=16, pady=(0, 16))

        # Logout (left column bottom)
        self.widgets["logout_btn"] = ctk.CTkButton(
            left, text="Log Out", fg_color=self.theme["danger"],
            hover_color="#b91c1c", height=44, font=ctk.CTkFont(size=14, weight="bold"),
            command=lambda: self._call("logout"),
        )
        self.widgets["logout_btn"].pack(fill=ctk.X, pady=(4, 0))

    def _on_settings_volume(self, value: float) -> None:
        val = int(value)
        lbl = self.widgets.get("audio_volume_val")
        if lbl:
            lbl.configure(text=f"{val}%")
        self._call("_on_audio_volume_change", value)

    def _on_settings_freq(self, value: float) -> None:
        val = int(value)
        lbl = self.widgets.get("audio_freq_val")
        if lbl:
            lbl.configure(text=f"{val}s")
        self._call("_on_audio_frequency_change", value)

    def build_account_section(self, user: dict) -> None:
        """Add account info card and, for admins, the user management panel."""
        right = self.widgets.get("settings_right")
        if not right:
            return
        role = user.get("role", "user")

        account_card = self._card(right)
        account_card.pack(fill=ctk.X, pady=(0, 10))
        self._heading_label(
            account_card, text="👤  Account", role="text",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor=ctk.W, padx=16, pady=(14, 10))

        profile = ctk.CTkFrame(account_card, fg_color="transparent")
        profile.pack(fill=ctk.X, padx=16, pady=(0, 14))
        avatar = ctk.CTkFrame(
            profile, width=44, height=44, corner_radius=22,
            fg_color=self.theme["accent"],
        )
        avatar.pack(side=ctk.LEFT, padx=(0, 12))
        avatar.pack_propagate(False)
        initial = (user.get("name") or "U")[0].upper()
        ctk.CTkLabel(avatar, text=initial, font=ctk.CTkFont(size=18, weight="bold")).place(
            relx=0.5, rely=0.5, anchor="center",
        )
        info = ctk.CTkFrame(profile, fg_color="transparent")
        info.pack(side=ctk.LEFT, fill=ctk.X, expand=True)
        self.widgets["account_name"] = self._heading_label(
            info, text=user.get("name", "User"), role="text",
            font=ctk.CTkFont(size=15, weight="bold"),
        )
        self.widgets["account_name"].pack(anchor=ctk.W)
        self.widgets["account_email"] = self._heading_label(
            info, text=user.get("email", ""), role="text_muted",
            font=ctk.CTkFont(size=12),
        )
        self.widgets["account_email"].pack(anchor=ctk.W, pady=(2, 6))
        badge_color = self.theme["success"] if role == "admin" else self.theme["sidebar_hover"]
        badge_text = "🛡️  ADMIN" if role == "admin" else "USER"
        self.widgets["account_role_badge"] = ctk.CTkLabel(
            info, text=badge_text, fg_color=badge_color, corner_radius=6,
            text_color="white" if role == "admin" else self.theme["text"],
            font=ctk.CTkFont(size=11, weight="bold"), padx=8, pady=2,
        )
        self.widgets["account_role_badge"].pack(anchor=ctk.W)

        if role != "admin":
            return

        admin_card = self._card(right)
        admin_card.pack(fill=ctk.BOTH, expand=True)
        admin_card.grid_rowconfigure(2, weight=1)
        admin_card.grid_columnconfigure(0, weight=1)
        self._heading_label(
            admin_card, text="🛡️  User Management", role="purple",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 2))
        self._heading_label(
            admin_card, text="Manage roles and accounts for all registered users.",
            role="text_muted", font=ctk.CTkFont(size=12),
        ).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 8))

        self.widgets["admin_users_box"] = self._themed_textbox(
            admin_card, font=ctk.CTkFont(family="Consolas", size=12), wrap="none",
        )
        self.widgets["admin_users_box"].grid(row=2, column=0, sticky="nsew", padx=16, pady=(0, 10))
        self.widgets["admin_users_box"].insert("0.0", "Loading users...")
        self.widgets["admin_users_box"].configure(state=ctk.DISABLED)

        self.widgets["admin_email_entry"] = ctk.CTkEntry(
            admin_card, placeholder_text="Enter user email to manage...",
            height=36, font=ctk.CTkFont(size=13),
        )
        self.widgets["admin_email_entry"].grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 10))

        btn_row = ctk.CTkFrame(admin_card, fg_color="transparent")
        btn_row.grid(row=4, column=0, sticky="ew", padx=16, pady=(0, 14))
        btn_row.grid_columnconfigure((0, 1, 2, 3), weight=1)
        for col, (text, method, accent) in enumerate([
            ("Refresh", "admin_refresh_users", "accent"),
            ("Make Admin", "admin_promote_user", "success"),
            ("Make User", "admin_demote_user", "sidebar_hover"),
            ("Delete", "admin_delete_user", "danger"),
        ]):
            ctk.CTkButton(
                btn_row, text=text, fg_color=self.theme[accent],
                hover_color=self.theme.get("accent_hover", self.theme["sidebar_hover"]),
                text_color="white" if accent in ("accent", "success", "danger") else self.theme["text"],
                height=34, command=lambda m=method: self._call(m),
            ).grid(row=0, column=col, sticky="ew", padx=3)

    def show_page(self, page_id: str) -> None:
        self._active_page = page_id
        for pid, frame in self.pages.items():
            frame.grid_forget()
        if page_id in self.pages:
            self.pages[page_id].grid(row=0, column=0, sticky="nsew")
        # Prevent hidden coach widgets from keeping focus (causes stray Return events).
        try:
            self.content.focus_set()
        except Exception:
            pass
        for pid, btn in self._nav_buttons.items():
            if pid == page_id:
                btn.configure(fg_color=self.theme["sidebar_active"], text_color="white")
            else:
                btn.configure(fg_color="transparent", text_color=self.theme["text_muted"])
        refresh_map = {
            "dashboard": "refresh_dashboard_ui",
            "analytics": "refresh_analytics_ui",
            "coach": "refresh_coach_ui",
            "history": "refresh_history",
        }
        if page_id in refresh_map:
            self._call(refresh_map[page_id])

    def _read_voice_question_text(self) -> str:
        """Read question text — CTkEntry.get() is reliable; StringVar can lag behind."""
        entry = self.widgets.get("voice_question_entry")
        if entry:
            return entry.get().strip()
        var = self.widgets.get("voice_question_var")
        return var.get().strip() if var else ""

    def _clear_voice_question_entry(self) -> None:
        entry = self.widgets.get("voice_question_entry")
        if entry:
            entry.delete(0, "end")
        var = self.widgets.get("voice_question_var")
        if var:
            var.set("")

    def _on_voice_entry_return(self, _event=None) -> str:
        """Submit voice question only when AI Coach page is active."""
        if self._active_page != "coach":
            return "break"
        self._submit_voice_text_question()
        return "break"

    def _submit_voice_text_question(self) -> None:
        if self._active_page != "coach":
            return
        text = self._read_voice_question_text()
        if not text:
            return
        self._clear_voice_question_entry()
        self._call("ask_voice_coach_text", text)

    def _call(self, method: str, *args) -> None:
        adapter = getattr(self, "adapter", None)
        if adapter and adapter.controller and hasattr(adapter.controller, method):
            getattr(adapter.controller, method)(*args)

    def _theme_color_map(self, old_theme: dict) -> dict:
        """Map old theme token hex values to the new theme."""
        mapping = {}
        for key, old_val in old_theme.items():
            new_val = self.theme.get(key)
            if new_val and old_val != new_val:
                mapping[old_val] = new_val
        return mapping

    @staticmethod
    def _remap_color(color, mapping: dict):
        if not color or color in ("transparent", "Transparent"):
            return color
        if isinstance(color, (list, tuple)):
            return type(color)(ModernYogaShell._remap_color(c, mapping) for c in color)
        return mapping.get(color, color)

    def _resolve_label_color(self, current, mapping: dict) -> str:
        """Map a label's current color to the active theme (handles CTk tuples)."""
        t = self.theme
        if isinstance(current, (list, tuple)):
            return t["text"]
        if not isinstance(current, str):
            return t["text"]
        if current.startswith("gray"):
            return t["text"]

        semantic_keys = (
            "text", "text_muted", "success", "warning", "danger",
            "purple", "accent", "sidebar_active",
        )
        for palette in THEMES.values():
            for key in semantic_keys:
                if current == palette.get(key):
                    return t[key]

        remapped = self._remap_color(current, mapping)
        if remapped != current:
            return remapped
        return t["text"]

    def _refresh_heading_labels(self) -> None:
        for lbl, role in self._heading_labels:
            try:
                if lbl.winfo_exists():
                    lbl.configure(text_color=self.theme.get(role, self.theme["text"]))
            except Exception:
                pass

    def _refresh_static_widgets(self) -> None:
        """Force known labels back to theme tokens after appearance switch."""
        static_roles = {
            "hold_current": "accent",
            "hold_target": "text_muted",
            "hold_best": "warning",
            "live_score_sub": "text_muted",
            "replay_status": "text_muted",
            "coach_subtitle": "text_muted",
            "voice_status": "success",
        }
        for key, role in static_roles.items():
            lbl = self.widgets.get(key)
            try:
                if lbl and lbl.winfo_exists():
                    lbl.configure(text_color=self.theme[role])
            except Exception:
                pass
        for key, bg_role in (
            ("webcam_status", "sidebar_hover"),
            ("calibration_label", "surface"),
            ("guided_status_label", "surface"),
        ):
            lbl = self.widgets.get(key)
            try:
                if lbl and lbl.winfo_exists():
                    lbl.configure(fg_color=self.theme[bg_role])
            except Exception:
                pass
        for key in (
            "live_stat_confidence", "live_stat_pose", "live_stat_score",
            "live_stat_stability", "live_score_sub",
        ):
            lbl = self.widgets.get(key)
            try:
                if lbl and lbl.winfo_exists():
                    lbl.configure(text_color=self.theme["text"])
            except Exception:
                pass
        for key in (
            "confidence_label", "rule_score_label", "predicted_score_label",
            "model_conf_label", "current_stability_label", "avg_stability_label",
            "stability_trend_label",
        ):
            lbl = self.widgets.get(key)
            try:
                if lbl and lbl.winfo_exists():
                    lbl.configure(text_color=self.theme["text_muted"])
            except Exception:
                pass
        for key in (
            "dash_sessions", "dash_accuracy", "dash_stability",
            "dash_next_pose", "dash_best_hold",
            "coach_stat_sessions", "coach_stat_accuracy",
            "coach_stat_focus", "coach_stat_trend",
        ):
            lbl = self.widgets.get(key)
            try:
                if lbl and lbl.winfo_exists():
                    lbl.configure(text_color=self.theme["text"])
            except Exception:
                pass
        for key in ("audio_volume_val", "audio_freq_val"):
            lbl = self.widgets.get(key)
            try:
                if lbl and lbl.winfo_exists():
                    lbl.configure(text_color=self.theme["accent"])
            except Exception:
                pass
        preview = self.widgets.get("preview_label")
        replay_preview = self.widgets.get("replay_preview")
        for lbl, bg_key, fg_key in (
            (preview, "surface", "text_muted"),
            (replay_preview, "surface", "text_muted"),
        ):
            try:
                if lbl and lbl.winfo_exists():
                    lbl.configure(bg=self.theme[bg_key], fg=self.theme[fg_key])
            except Exception:
                pass
        container = self.widgets.get("preview_container")
        try:
            if container and container.winfo_exists():
                container.configure(fg_color=self.theme["surface"])
        except Exception:
            pass

        for box_key in (
            "dash_trend_box", "dash_rec_box", "plan_text_box", "feedback_box",
            "angles_box", "history_detail_box", "replay_feedback_box",
            "voice_chat_box", "coach_insights_box", "coach_rec_box",
            "admin_users_box",
        ):
            box = self.widgets.get(box_key)
            try:
                if box and box.winfo_exists():
                    box.configure(
                        fg_color=self.theme["surface"],
                        text_color=self.theme["text"],
                        border_color=self.theme["card_border"],
                    )
            except Exception:
                pass

    def _apply_theme_to_widget(self, widget, mapping: dict) -> None:
        cls = widget.__class__.__name__
        try:
            if cls == "CTkFrame":
                kwargs = {}
                fg = widget.cget("fg_color")
                if fg:
                    kwargs["fg_color"] = self._remap_color(fg, mapping)
                try:
                    bc = widget.cget("border_color")
                    if bc:
                        kwargs["border_color"] = self._remap_color(bc, mapping)
                except Exception:
                    pass
                if kwargs:
                    widget.configure(**kwargs)
            elif cls == "CTkLabel":
                tc = widget.cget("text_color")
                widget.configure(text_color=self._resolve_label_color(tc, mapping))
            elif cls == "CTkButton":
                kwargs = {}
                for opt in ("fg_color", "hover_color", "text_color"):
                    try:
                        val = widget.cget(opt)
                        if val:
                            kwargs[opt] = self._remap_color(val, mapping)
                    except Exception:
                        pass
                if kwargs:
                    widget.configure(**kwargs)
            elif cls == "CTkTextbox":
                widget.configure(
                    fg_color=self._remap_color(widget.cget("fg_color"), mapping),
                    text_color=self.theme["text"],
                    border_color=self.theme["card_border"],
                )
            elif cls == "CTkScrollableFrame":
                widget.configure(fg_color=self.theme["bg"])
            elif cls == "CTkProgressBar":
                widget.configure(
                    progress_color=self._remap_color(widget.cget("progress_color"), mapping)
                )
            elif cls == "Label":
                widget.configure(
                    bg=self._remap_color(widget.cget("bg"), mapping),
                    fg=self._remap_color(widget.cget("fg"), mapping),
                )
        except Exception:
            pass
        for child in widget.winfo_children():
            self._apply_theme_to_widget(child, mapping)

    def apply_theme(self, theme_name: str) -> None:
        """Refresh shell colors after light/dark switch."""
        old_theme = dict(self.theme)
        self.theme_name = theme_name
        self.theme = get_theme(theme_name)
        ctk.set_appearance_mode(self.theme["mode"])
        ctk.set_default_color_theme(self.theme["ctk_theme"])
        mapping = self._theme_color_map(old_theme)
        self.root.configure(fg_color=self.theme["bg"])
        self._apply_theme_to_widget(self.root, mapping)
        self._refresh_heading_labels()
        self._refresh_static_widgets()
        self._style_session_tree()
        if self.analytics_panel:
            self.analytics_panel._theme = self.theme
        self.show_page(self._active_page)

    def set_pose_combo_values(self, names: list) -> None:
        combo = self.widgets.get("pose_combo")
        if combo:
            combo.configure(values=["Auto-Detect"] + names)


class ModernYogaApp:
    """Entry: wires CustomTkinter shell to YogaAIApp controller."""

    def __init__(
        self, root: ctk.CTk, on_logout=None, theme: str = "dark", user=None
    ):
        self.root = root
        self.on_logout = on_logout
        self.user = user or {}
        self.root.title("Yoga AI")
        self.root.geometry("1400x900")
        self.shell = ModernYogaShell(root, theme_name=theme)
        self.adapter = CtkUIAdapter(self.shell)
        self.shell.adapter = self.adapter

        from app import YogaAIApp

        user_email = self.user.get("email")
        user_role = self.user.get("role", "user")
        self.controller = YogaAIApp(
            root, on_logout=on_logout, ui_adapter=self.adapter,
            user_email=user_email, user_role=user_role,
        )
        self.adapter.bind_controller(self.controller)
        self.controller.ui_adapter = self.adapter
        self.shell.build_account_section(self.user)
        if user_role == "admin":
            self.controller.admin_refresh_users()

        names = self.controller.pose_library.get_all_pose_names()
        self.shell.set_pose_combo_values(names)

        self.controller._init_modern_ui_refs()
        self.controller._on_audio_volume_change(80)
        self.controller._on_audio_frequency_change(3)

        # First login: ask for the user's goal; returning users land on Live.
        has_plan = self.controller.load_saved_plan()
        self.shell.show_page("live" if has_plan else "plan")
        self._refresh_dashboard()
        self._refresh_coach()

    def _refresh_dashboard(self) -> None:
        self.controller.refresh_dashboard_ui()

    def _refresh_coach(self) -> None:
        self.controller.refresh_coach_ui()
