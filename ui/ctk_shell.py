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
from ui.theme import get_theme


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
        self.analytics_panel: Optional[AnalyticsPanel] = None
        self._active_page: str = "live"

        ctk.set_appearance_mode(self.theme["mode"])
        ctk.set_default_color_theme(self.theme["ctk_theme"])
        self.root.configure(fg_color=self.theme["bg"])
        self.root.minsize(1100, 720)

        self._build_layout()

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

        ctk.CTkLabel(
            sidebar, text="Yoga AI", text_color=self.theme["text"],
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(anchor=ctk.W, padx=20, pady=(24, 4))
        ctk.CTkLabel(
            sidebar, text="Pose Coach", text_color=self.theme["text_muted"],
            font=ctk.CTkFont(size=12),
        ).pack(anchor=ctk.W, padx=20, pady=(0, 20))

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
        ctk.CTkLabel(
            header, text=title, text_color=self.theme["text"],
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(side=ctk.LEFT)
        if subtitle:
            ctk.CTkLabel(
                header, text=subtitle, text_color=self.theme["text_muted"],
                font=ctk.CTkFont(size=12),
            ).pack(side=ctk.LEFT, padx=(12, 0), pady=(8, 0))
        return page

    def _card(self, parent, **kwargs) -> ctk.CTkFrame:
        return ctk.CTkFrame(
            parent, fg_color=self.theme["card"], corner_radius=12,
            border_width=1, border_color=self.theme["card_border"], **kwargs
        )

    def _stat_card(self, parent, title: str, key: str) -> ctk.CTkLabel:
        card = self._card(parent)
        card.pack(side=ctk.LEFT, fill=ctk.BOTH, expand=True, padx=6, pady=6)
        ctk.CTkLabel(card, text=title, text_color=self.theme["text_muted"], font=ctk.CTkFont(size=11)).pack(
            anchor=ctk.W, padx=14, pady=(12, 0)
        )
        val = ctk.CTkLabel(card, text="—", text_color=self.theme["text"], font=ctk.CTkFont(size=20, weight="bold"))
        val.pack(anchor=ctk.W, padx=14, pady=(0, 12))
        self.widgets[key] = val
        return val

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
        ctk.CTkLabel(
            form, text="Tell us about you", text_color=self.theme["text"],
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(anchor=ctk.W, padx=18, pady=(16, 4))
        ctk.CTkLabel(
            form, text="We'll build a plan around your answers",
            text_color=self.theme["text_muted"], font=ctk.CTkFont(size=12),
        ).pack(anchor=ctk.W, padx=18, pady=(0, 14))

        ctk.CTkLabel(
            form, text="Why are you doing yoga?", text_color=self.theme["text"],
            font=ctk.CTkFont(weight="bold"),
        ).pack(anchor=ctk.W, padx=18, pady=(4, 2))
        self.widgets["plan_goal_var"] = ctk.StringVar(value=GOALS[0])
        ctk.CTkComboBox(
            form, variable=self.widgets["plan_goal_var"], values=GOALS, width=260,
        ).pack(anchor=ctk.W, padx=18, pady=(0, 12))

        ctk.CTkLabel(
            form, text="Your experience level", text_color=self.theme["text"],
            font=ctk.CTkFont(weight="bold"),
        ).pack(anchor=ctk.W, padx=18, pady=(4, 2))
        self.widgets["plan_level_var"] = ctk.StringVar(value=LEVELS[0])
        ctk.CTkSegmentedButton(
            form, values=LEVELS, variable=self.widgets["plan_level_var"],
        ).pack(anchor=ctk.W, padx=18, pady=(0, 12))

        ctk.CTkLabel(
            form, text="Minutes per day", text_color=self.theme["text"],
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
        ctk.CTkLabel(
            plan_card, text="Your Plan", text_color=self.theme["success"],
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(anchor=ctk.W, padx=18, pady=(16, 6))
        self.widgets["plan_text_box"] = ctk.CTkTextbox(
            plan_card, fg_color=self.theme["surface"],
            font=ctk.CTkFont(family="Consolas", size=13), wrap="word",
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
        scroll = ctk.CTkScrollableFrame(page, fg_color="transparent")
        scroll.pack(fill=ctk.BOTH, expand=True, padx=16, pady=(0, 16))

        row = ctk.CTkFrame(scroll, fg_color="transparent")
        row.pack(fill=ctk.X, pady=8)
        for title, key in [
            ("Sessions", "dash_sessions"),
            ("Accuracy", "dash_accuracy"),
            ("Stability", "dash_stability"),
            ("Next Pose", "dash_next_pose"),
            ("Best Hold", "dash_best_hold"),
        ]:
            self._stat_card(row, title, key)

        split = ctk.CTkFrame(scroll, fg_color="transparent")
        split.pack(fill=ctk.BOTH, expand=True, pady=8)
        split.grid_columnconfigure((0, 1), weight=1)

        trend_card = self._card(split)
        trend_card.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        ctk.CTkLabel(trend_card, text="Accuracy Trend", text_color=self.theme["text"], font=ctk.CTkFont(weight="bold")).pack(
            anchor=ctk.W, padx=12, pady=(12, 6)
        )
        self.widgets["dash_trend_box"] = ctk.CTkTextbox(trend_card, height=220, fg_color=self.theme["surface"])
        self.widgets["dash_trend_box"].pack(fill=ctk.BOTH, expand=True, padx=12, pady=(0, 12))

        rec_card = self._card(split)
        rec_card.grid(row=0, column=1, sticky="nsew", padx=6, pady=6)
        ctk.CTkLabel(rec_card, text="Recommendations", text_color=self.theme["accent"], font=ctk.CTkFont(weight="bold")).pack(
            anchor=ctk.W, padx=12, pady=(12, 6)
        )
        self.widgets["dash_rec_box"] = ctk.CTkTextbox(rec_card, height=220, fg_color=self.theme["surface"])
        self.widgets["dash_rec_box"].pack(fill=ctk.BOTH, expand=True, padx=12, pady=(0, 12))

        refresh = ctk.CTkButton(
            scroll, text="Refresh Dashboard", fg_color=self.theme["accent"],
            command=lambda: self._call("refresh_dashboard_ui"),
        )
        refresh.pack(anchor=ctk.E, padx=8, pady=8)

    def _build_live_page(self) -> None:
        page = self._page_shell("live", "Live Trainer", "Webcam & image analysis")
        body = ctk.CTkFrame(page, fg_color="transparent")
        body.pack(fill=ctk.BOTH, expand=True, padx=16, pady=(0, 16))
        body.grid_columnconfigure(0, weight=3)
        body.grid_columnconfigure(1, weight=2)
        body.grid_rowconfigure(0, weight=1)

        left = self._card(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=0)
        btn_row = ctk.CTkFrame(left, fg_color="transparent")
        btn_row.pack(fill=ctk.X, padx=12, pady=12)
        self.widgets["webcam_btn"] = ctk.CTkButton(
            btn_row, text="Start Webcam", fg_color=self.theme["purple"],
            command=lambda: self._call("toggle_webcam"),
        )
        self.widgets["webcam_btn"].pack(side=ctk.LEFT, padx=4, expand=True, fill=ctk.X)
        self.widgets["upload_btn"] = ctk.CTkButton(
            btn_row, text="Upload Photo", fg_color=self.theme["accent"],
            command=lambda: self._call("upload_image"),
        )
        self.widgets["upload_btn"].pack(side=ctk.LEFT, padx=4, expand=True, fill=ctk.X)
        self.widgets["analyze_btn"] = ctk.CTkButton(
            btn_row, text="Analyze", fg_color=self.theme["success"], state=ctk.DISABLED,
            command=lambda: self._call("analyze_pose"),
        )
        self.widgets["analyze_btn"].pack(side=ctk.LEFT, padx=4, expand=True, fill=ctk.X)
        self.widgets["clear_btn"] = ctk.CTkButton(
            btn_row, text="Clear", fg_color=self.theme["danger"], state=ctk.DISABLED,
            command=lambda: self._call("clear_image"),
        )
        self.widgets["clear_btn"].pack(side=ctk.LEFT, padx=4, expand=True, fill=ctk.X)

        self.widgets["webcam_status"] = ctk.CTkLabel(left, text="Webcam idle", text_color=self.theme["text_muted"])
        self.widgets["webcam_status"].pack(anchor=ctk.W, padx=16)
        self.widgets["calibration_label"] = ctk.CTkLabel(
            left, text="Calibration: pending", text_color=self.theme["text_muted"], font=ctk.CTkFont(size=11)
        )
        self.widgets["calibration_label"].pack(anchor=ctk.W, padx=16, pady=(0, 4))
        self.widgets["guided_status_label"] = ctk.CTkLabel(
            left, text="Guided Mode: Off", text_color=self.theme["text_muted"],
            font=ctk.CTkFont(size=11),
        )
        self.widgets["guided_status_label"].pack(anchor=ctk.W, padx=16, pady=(0, 8))

        self.widgets["preview_container"] = ctk.CTkFrame(
            left, fg_color=self.theme["surface"], corner_radius=8, height=400
        )
        self.widgets["preview_container"].pack(fill=ctk.BOTH, expand=True, padx=12, pady=(0, 12))
        # Classic tk.Label — PhotoImage with explicit master avoids pyimage errors in CTk.
        preview_bg = self.theme["surface"]
        self.widgets["preview_label"] = tk.Label(
            self.widgets["preview_container"],
            text="Upload a photo or start webcam",
            bg=preview_bg,
            fg=self.theme.get("text_muted", "#9CA3AF"),
            anchor=tk.CENTER,
            wraplength=520,
        )
        self.widgets["preview_label"].pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        right = ctk.CTkFrame(body, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        pose_card = self._card(right)
        pose_card.pack(fill=ctk.X, pady=(0, 8))
        ctk.CTkLabel(pose_card, text="Pose", text_color=self.theme["text"], font=ctk.CTkFont(weight="bold")).pack(
            anchor=ctk.W, padx=12, pady=(10, 4)
        )
        self.widgets["pose_var"] = ctk.StringVar(value="Auto-Detect")
        self.widgets["pose_combo"] = ctk.CTkComboBox(
            pose_card, variable=self.widgets["pose_var"], values=["Auto-Detect"],
            command=lambda _: self._call("on_pose_selected"),
        )
        self.widgets["pose_combo"].pack(fill=ctk.X, padx=12, pady=(0, 8))
        ctk.CTkButton(
            pose_card, text="Pose Library", fg_color=self.theme["sidebar_hover"],
            text_color=self.theme["text"], command=lambda: self._call("open_pose_library"),
        ).pack(fill=ctk.X, padx=12, pady=(0, 10))

        metrics = self._card(right)
        metrics.pack(fill=ctk.X, pady=8)
        for key, title in [
            ("confidence_label", "Detection Confidence"),
            ("detected_pose_label", "Detected Pose"),
            ("rule_score_label", "Rule-Based Score"),
            ("predicted_score_label", "Predicted Score"),
            ("model_conf_label", "Model Confidence"),
            ("current_stability_label", "Current Stability"),
            ("avg_stability_label", "Average Stability"),
            ("stability_trend_label", "Stability Trend"),
        ]:
            lbl = ctk.CTkLabel(metrics, text=f"{title}: —", anchor=ctk.W, text_color=self.theme["text_muted"])
            lbl.pack(fill=ctk.X, padx=12, pady=2)
            self.widgets[key] = lbl

        hold_card = self._card(right)
        hold_card.pack(fill=ctk.X, pady=8)
        ctk.CTkLabel(hold_card, text="Hold Timer", text_color=self.theme["text"], font=ctk.CTkFont(weight="bold")).pack(
            anchor=ctk.W, padx=12, pady=(10, 4)
        )
        self.widgets["hold_current"] = ctk.CTkLabel(hold_card, text="Current: 0.0s", anchor=ctk.W, text_color=self.theme["text"])
        self.widgets["hold_current"].pack(fill=ctk.X, padx=12)
        self.widgets["hold_best"] = ctk.CTkLabel(hold_card, text="Best: 0.0s", anchor=ctk.W, text_color=self.theme["warning"])
        self.widgets["hold_best"].pack(fill=ctk.X, padx=12)
        self.widgets["hold_target"] = ctk.CTkLabel(hold_card, text="Target: 15s", anchor=ctk.W, text_color=self.theme["text_muted"])
        self.widgets["hold_target"].pack(fill=ctk.X, padx=12)
        self.widgets["hold_progress"] = ctk.CTkProgressBar(hold_card, progress_color=self.theme["success"])
        self.widgets["hold_progress"].pack(fill=ctk.X, padx=12, pady=(4, 12))
        self.widgets["hold_progress"].set(0)

        tools = ctk.CTkFrame(right, fg_color="transparent")
        tools.pack(fill=ctk.X, pady=4)
        self.widgets["compare_btn"] = ctk.CTkButton(
            tools, text="Compare", fg_color=self.theme["sidebar_hover"], text_color=self.theme["text"],
            command=lambda: self._call("open_pose_comparison"),
        )
        self.widgets["compare_btn"].pack(side=ctk.LEFT, padx=4, expand=True, fill=ctk.X)
        self.widgets["guided_btn"] = ctk.CTkButton(
            tools, text="Start Guided", fg_color=self.theme["purple"], text_color="white",
            command=lambda: self._call("toggle_guided_session"),
        )
        self.widgets["guided_btn"].pack(side=ctk.LEFT, padx=4, expand=True, fill=ctk.X)

        fb_card = self._card(right)
        fb_card.pack(fill=ctk.BOTH, expand=True, pady=8)
        ctk.CTkLabel(fb_card, text="Feedback", text_color=self.theme["danger"], font=ctk.CTkFont(weight="bold")).pack(
            anchor=ctk.W, padx=12, pady=(10, 4)
        )
        self.widgets["feedback_box"] = ctk.CTkTextbox(fb_card, height=100, fg_color=self.theme["surface"])
        self.widgets["feedback_box"].pack(fill=ctk.X, padx=12, pady=(0, 6))
        ctk.CTkLabel(fb_card, text="Angles", text_color=self.theme["text_muted"]).pack(anchor=ctk.W, padx=12)
        self.widgets["angles_box"] = ctk.CTkTextbox(fb_card, height=80, fg_color=self.theme["surface"])
        self.widgets["angles_box"].pack(fill=ctk.BOTH, expand=True, padx=12, pady=(0, 12))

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

    def _build_history_page(self) -> None:
        page = self._page_shell("history", "History", "Sessions & replay")
        body = ctk.CTkFrame(page, fg_color="transparent")
        body.pack(fill=ctk.BOTH, expand=True, padx=16, pady=(0, 16))
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)

        toolbar = ctk.CTkFrame(body, fg_color="transparent")
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        for text, method in [
            ("Refresh", "refresh_history"),
            ("Replay", "open_session_replay"),
            ("Analyze Heatmap", "open_session_analysis"),
        ]:
            ctk.CTkButton(
                toolbar, text=text, fg_color=self.theme["accent"] if text == "Refresh" else self.theme["sidebar_hover"],
                text_color=self.theme["text"] if text != "Refresh" else "white",
                command=lambda m=method: self._call(m),
            ).pack(side=ctk.LEFT, padx=4)

        split = ctk.CTkFrame(body, fg_color="transparent")
        split.grid(row=1, column=0, sticky="nsew")
        split.grid_columnconfigure((0, 1), weight=1)
        split.grid_rowconfigure(0, weight=1)

        list_card = self._card(split)
        list_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        tree_host = ctk.CTkFrame(list_card, fg_color=self.theme["surface"])
        tree_host.pack(fill=ctk.BOTH, expand=True, padx=10, pady=10)
        columns = ("id", "type", "started", "pose", "accuracy", "frames")
        tree = ttk.Treeview(tree_host, columns=columns, show="headings", height=14)
        for col, label, w in zip(columns, ["ID", "Type", "Started", "Pose", "Avg %", "Frames"], [40, 60, 140, 100, 60, 50]):
            tree.heading(col, text=label)
            tree.column(col, width=w)
        tree.pack(fill=ctk.BOTH, expand=True)
        tree.bind("<<TreeviewSelect>>", lambda e: self._call("_on_session_history_select", e))
        self.widgets["session_tree"] = tree

        detail_card = self._card(split)
        detail_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        self.widgets["history_detail_box"] = ctk.CTkTextbox(detail_card, fg_color=self.theme["surface"])
        self.widgets["history_detail_box"].pack(fill=ctk.BOTH, expand=True, padx=10, pady=10)

        replay_card = self._card(body)
        replay_card.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        replay_card.grid_columnconfigure(1, weight=1)
        self.widgets["replay_status"] = ctk.CTkLabel(replay_card, text="Replay", text_color=self.theme["text_muted"])
        self.widgets["replay_status"].pack(anchor=ctk.W, padx=12, pady=(8, 0))
        replay_img_frame = ctk.CTkFrame(
            replay_card, fg_color=self.theme["surface"], width=200, height=150
        )
        replay_img_frame.pack(side=ctk.LEFT, padx=12, pady=8)
        self.widgets["replay_preview"] = tk.Label(
            replay_img_frame, bg=self.theme["surface"]
        )
        self.widgets["replay_preview"].pack(fill=tk.BOTH, expand=True)
        self.widgets["replay_feedback_box"] = ctk.CTkTextbox(replay_card, height=80, fg_color=self.theme["surface"])
        self.widgets["replay_feedback_box"].pack(side=ctk.LEFT, fill=ctk.BOTH, expand=True, padx=8, pady=8)
        ctrl = ctk.CTkFrame(replay_card, fg_color="transparent")
        ctrl.pack(fill=ctk.X, padx=12, pady=(0, 10))
        for text, method in [
            ("Back", "_replay_step_backward"), ("Play", "_replay_play"),
            ("Pause", "_replay_pause"), ("Forward", "_replay_step_forward"),
        ]:
            ctk.CTkButton(ctrl, text=text, width=80, command=lambda m=method: self._call(m)).pack(side=ctk.LEFT, padx=4)

    def _build_coach_page(self) -> None:
        page = self._page_shell("coach", "AI Coach", "Personalized insights & voice Q&A")
        body = ctk.CTkFrame(page, fg_color="transparent")
        body.pack(fill=ctk.BOTH, expand=True, padx=16, pady=(0, 16))

        top = ctk.CTkFrame(body, fg_color="transparent")
        top.pack(fill=ctk.X, pady=(0, 8))
        ctk.CTkButton(
            top, text="Refresh Coach", fg_color=self.theme["accent"],
            command=lambda: self._call("refresh_coach_ui"),
        ).pack(side=ctk.RIGHT, padx=4)

        voice_card = self._card(body)
        voice_card.pack(fill=ctk.X, pady=(0, 10))
        ctk.CTkLabel(
            voice_card, text="Voice AI Coach", text_color=self.theme["purple"],
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor=ctk.W, padx=14, pady=(12, 4))
        ctk.CTkLabel(
            voice_card,
            text="Ask about your poses, accuracy, mistakes, or what to practice next.",
            text_color=self.theme["text_muted"], font=ctk.CTkFont(size=11),
        ).pack(anchor=ctk.W, padx=14)
        self.widgets["voice_status"] = ctk.CTkLabel(
            voice_card, text="Ready — tap Ask with Voice or type below",
            text_color=self.theme["text_muted"], font=ctk.CTkFont(size=11),
        )
        self.widgets["voice_status"].pack(anchor=ctk.W, padx=14, pady=(6, 4))

        voice_row = ctk.CTkFrame(voice_card, fg_color="transparent")
        voice_row.pack(fill=ctk.X, padx=12, pady=(0, 8))
        self.widgets["voice_ask_btn"] = ctk.CTkButton(
            voice_row, text="Ask with Voice", fg_color=self.theme["purple"], width=140,
            command=lambda: self._call("start_voice_coach_question"),
        )
        self.widgets["voice_ask_btn"].pack(side=ctk.LEFT, padx=(0, 8))
        self.widgets["voice_question_var"] = ctk.StringVar()
        self.widgets["voice_question_entry"] = ctk.CTkEntry(
            voice_row,
            textvariable=self.widgets["voice_question_var"],
            placeholder_text="Or type your question here...",
        )
        self.widgets["voice_question_entry"].pack(side=ctk.LEFT, fill=ctk.X, expand=True, padx=4)
        self.widgets["voice_question_entry"].bind(
            "<Return>", self._on_voice_entry_return
        )
        ctk.CTkButton(
            voice_row, text="Ask", width=70, fg_color=self.theme["accent"],
            command=self._submit_voice_text_question,
        ).pack(side=ctk.LEFT, padx=4)

        self.widgets["voice_chat_box"] = ctk.CTkTextbox(voice_card, height=100, fg_color=self.theme["surface"])
        self.widgets["voice_chat_box"].pack(fill=ctk.X, padx=12, pady=(0, 12))

        split = ctk.CTkFrame(body, fg_color="transparent")
        split.pack(fill=ctk.BOTH, expand=True)
        split.grid_columnconfigure((0, 1), weight=1)
        ins_card = self._card(split)
        ins_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        ctk.CTkLabel(ins_card, text="Insights", text_color=self.theme["text"], font=ctk.CTkFont(weight="bold")).pack(
            anchor=ctk.W, padx=12, pady=(12, 6)
        )
        self.widgets["coach_insights_box"] = ctk.CTkTextbox(ins_card, fg_color=self.theme["surface"])
        self.widgets["coach_insights_box"].pack(fill=ctk.BOTH, expand=True, padx=12, pady=(0, 12))
        rec_card = self._card(split)
        rec_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        ctk.CTkLabel(rec_card, text="Recommendations", text_color=self.theme["success"], font=ctk.CTkFont(weight="bold")).pack(
            anchor=ctk.W, padx=12, pady=(12, 6)
        )
        self.widgets["coach_rec_box"] = ctk.CTkTextbox(rec_card, fg_color=self.theme["surface"])
        self.widgets["coach_rec_box"].pack(fill=ctk.BOTH, expand=True, padx=12, pady=(0, 12))

    def _build_settings_page(self) -> None:
        page = self._page_shell("settings", "Settings", "Preferences & account")
        scroll = ctk.CTkScrollableFrame(page, fg_color="transparent")
        scroll.pack(fill=ctk.BOTH, expand=True, padx=16, pady=(0, 16))
        self.widgets["settings_scroll"] = scroll

        audio_card = self._card(scroll)
        audio_card.pack(fill=ctk.X, pady=8, padx=8)
        ctk.CTkLabel(audio_card, text="Audio Feedback", text_color=self.theme["text"], font=ctk.CTkFont(weight="bold")).pack(
            anchor=ctk.W, padx=16, pady=(14, 8)
        )
        self.widgets["audio_enabled_var"] = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            audio_card, text="Enable voice feedback", variable=self.widgets["audio_enabled_var"],
            command=lambda: self._call("_on_audio_toggle"),
        ).pack(anchor=ctk.W, padx=16, pady=4)
        ctk.CTkLabel(audio_card, text="Volume", text_color=self.theme["text_muted"]).pack(anchor=ctk.W, padx=16)
        self.widgets["audio_volume"] = ctk.CTkSlider(audio_card, from_=0, to=100, command=lambda v: self._call("_on_audio_volume_change", v))
        self.widgets["audio_volume"].pack(fill=ctk.X, padx=16, pady=4)
        self.widgets["audio_volume"].set(80)
        ctk.CTkLabel(audio_card, text="Speech frequency", text_color=self.theme["text_muted"]).pack(anchor=ctk.W, padx=16, pady=(8, 0))
        self.widgets["audio_freq"] = ctk.CTkSlider(audio_card, from_=1, to=10, number_of_steps=9, command=lambda v: self._call("_on_audio_frequency_change", v))
        self.widgets["audio_freq"].pack(fill=ctk.X, padx=16, pady=(4, 14))
        self.widgets["audio_freq"].set(3)

        theme_card = self._card(scroll)
        theme_card.pack(fill=ctk.X, pady=8, padx=8)
        ctk.CTkLabel(theme_card, text="Appearance", text_color=self.theme["text"], font=ctk.CTkFont(weight="bold")).pack(
            anchor=ctk.W, padx=16, pady=(14, 8)
        )
        self.widgets["theme_var"] = ctk.StringVar(value=self.theme_name)
        ctk.CTkSegmentedButton(
            theme_card, values=["dark", "light"], variable=self.widgets["theme_var"],
            command=lambda v: self._call("switch_theme", v),
        ).pack(fill=ctk.X, padx=16, pady=(0, 14))

        self.widgets["logout_btn"] = ctk.CTkButton(
            scroll, text="Log Out", fg_color=self.theme["danger"], height=40,
            command=lambda: self._call("logout"),
        )
        self.widgets["logout_btn"].pack(fill=ctk.X, padx=8, pady=20)

    def build_account_section(self, user: dict) -> None:
        """Add account info card and, for admins, the user management panel."""
        scroll = self.widgets.get("settings_scroll")
        logout_btn = self.widgets.get("logout_btn")
        if not scroll:
            return
        role = user.get("role", "user")

        account_card = self._card(scroll)
        account_card.pack(fill=ctk.X, pady=8, padx=8, before=logout_btn)
        ctk.CTkLabel(
            account_card, text="Account", text_color=self.theme["text"],
            font=ctk.CTkFont(weight="bold"),
        ).pack(anchor=ctk.W, padx=16, pady=(14, 4))
        ctk.CTkLabel(
            account_card,
            text=f"{user.get('name', 'User')}  ·  {user.get('email', '')}",
            text_color=self.theme["text_muted"],
        ).pack(anchor=ctk.W, padx=16)
        ctk.CTkLabel(
            account_card,
            text=f"Role: {role.upper()}",
            text_color=self.theme["success"] if role == "admin" else self.theme["text_muted"],
            font=ctk.CTkFont(size=12, weight="bold"),
        ).pack(anchor=ctk.W, padx=16, pady=(2, 14))

        if role != "admin":
            return

        admin_card = self._card(scroll)
        admin_card.pack(fill=ctk.X, pady=8, padx=8, before=logout_btn)
        ctk.CTkLabel(
            admin_card, text="User Management (Admin)", text_color=self.theme["warning"],
            font=ctk.CTkFont(weight="bold"),
        ).pack(anchor=ctk.W, padx=16, pady=(14, 8))

        self.widgets["admin_users_box"] = ctk.CTkTextbox(
            admin_card, height=140, fg_color=self.theme["surface"],
            font=ctk.CTkFont(family="Consolas", size=12), state="disabled",
        )
        self.widgets["admin_users_box"].pack(fill=ctk.X, padx=16, pady=(0, 8))

        self.widgets["admin_email_entry"] = ctk.CTkEntry(
            admin_card, placeholder_text="user@example.com",
        )
        self.widgets["admin_email_entry"].pack(fill=ctk.X, padx=16, pady=(0, 8))

        btn_row = ctk.CTkFrame(admin_card, fg_color="transparent")
        btn_row.pack(fill=ctk.X, padx=16, pady=(0, 14))
        for text, method, color in [
            ("Refresh", "admin_refresh_users", self.theme["accent"]),
            ("Make Admin", "admin_promote_user", self.theme["success"]),
            ("Make User", "admin_demote_user", self.theme["sidebar_hover"]),
            ("Delete", "admin_delete_user", self.theme["danger"]),
        ]:
            ctk.CTkButton(
                btn_row, text=text, fg_color=color, width=100,
                command=lambda m=method: self._call(m),
            ).pack(side=ctk.LEFT, padx=4, expand=True, fill=ctk.X)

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

    def apply_theme(self, theme_name: str) -> None:
        """Refresh shell colors after light/dark switch."""
        self.theme_name = theme_name
        self.theme = get_theme(theme_name)
        ctk.set_appearance_mode(self.theme["mode"])
        self.root.configure(fg_color=self.theme["bg"])
        preview = self.widgets.get("preview_label")
        if preview:
            try:
                if preview.winfo_exists():
                    preview.configure(
                        bg=self.theme["surface"],
                        fg=self.theme.get("text_muted", "#9CA3AF"),
                    )
            except Exception:
                pass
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
        self.root.geometry("1280x800")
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
