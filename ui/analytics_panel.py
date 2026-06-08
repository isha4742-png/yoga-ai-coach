"""Embeddable analytics charts for CustomTkinter pages."""

from __future__ import annotations

from typing import Dict, Optional

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure


class AnalyticsPanel:
    """Renders analytics metrics and charts inside a CTk frame."""

    def __init__(self, parent: ctk.CTkFrame, theme: Dict[str, str]):
        self._theme = theme
        self._canvases: Dict[str, FigureCanvasTkAgg] = {}
        self._chart_hosts: Dict[str, ctk.CTkFrame] = {}

        self._metric_labels: Dict[str, ctk.CTkLabel] = {}
        metrics_row = ctk.CTkFrame(parent, fg_color="transparent")
        metrics_row.pack(fill=ctk.X, pady=(0, 12))
        for key, title in [
            ("total_sessions", "Sessions"),
            ("total_practice", "Practice Time"),
            ("average_accuracy", "Avg Accuracy"),
            ("best_pose", "Best Pose"),
            ("weakest_pose", "Weakest Pose"),
            ("improvement_percent", "Improvement"),
        ]:
            card = ctk.CTkFrame(
                metrics_row, fg_color=theme["card"], corner_radius=10,
                border_width=1, border_color=theme["card_border"],
            )
            card.pack(side=ctk.LEFT, fill=ctk.BOTH, expand=True, padx=4)
            ctk.CTkLabel(card, text=title, text_color=theme["text_muted"], font=ctk.CTkFont(size=11)).pack(
                anchor=ctk.W, padx=12, pady=(10, 0)
            )
            lbl = ctk.CTkLabel(card, text="—", text_color=theme["text"], font=ctk.CTkFont(size=18, weight="bold"))
            lbl.pack(anchor=ctk.W, padx=12, pady=(0, 10))
            self._metric_labels[key] = lbl

        grid = ctk.CTkFrame(parent, fg_color="transparent")
        grid.pack(fill=ctk.BOTH, expand=True)
        grid.grid_columnconfigure((0, 1), weight=1)
        grid.grid_rowconfigure((0, 1), weight=1)
        titles = {
            "daily_practice": "Daily Practice",
            "weekly_accuracy": "Weekly Accuracy",
            "monthly_progress": "Monthly Progress",
            "pose_distribution": "Pose Distribution",
        }
        for idx, key in enumerate(titles):
            r, c = divmod(idx, 2)
            frame = ctk.CTkFrame(
                grid, fg_color=theme["card"], corner_radius=10,
                border_width=1, border_color=theme["card_border"],
            )
            frame.grid(row=r, column=c, padx=6, pady=6, sticky="nsew")
            ctk.CTkLabel(frame, text=titles[key], text_color=theme["text"], font=ctk.CTkFont(weight="bold")).pack(
                anchor=ctk.W, padx=10, pady=(8, 4)
            )
            host = ctk.CTkFrame(frame, fg_color=theme["surface"], corner_radius=8)
            host.pack(fill=ctk.BOTH, expand=True, padx=8, pady=(0, 8))
            self._chart_hosts[key] = host

    def update_metrics(self, metrics: Dict) -> None:
        mapping = {
            "total_sessions": str(metrics.get("total_sessions", 0)),
            "total_practice": metrics.get("total_practice_formatted", "0s"),
            "average_accuracy": f'{metrics.get("average_accuracy", 0):.1f}%',
            "best_pose": metrics.get("best_pose", "N/A"),
            "weakest_pose": metrics.get("weakest_pose", "N/A"),
            "improvement_percent": metrics.get("improvement_formatted", "—"),
        }
        for key, val in mapping.items():
            if key in self._metric_labels:
                self._metric_labels[key].configure(text=val)

    def update_charts(self, figures: Dict[str, Figure]) -> None:
        for key, fig in figures.items():
            host = self._chart_hosts.get(key)
            if not host:
                continue
            old = self._canvases.pop(key, None)
            if old:
                old.get_tk_widget().destroy()
            canvas = FigureCanvasTkAgg(fig, master=host)
            canvas.draw()
            canvas.get_tk_widget().pack(fill=ctk.BOTH, expand=True)
            self._canvases[key] = canvas

    def clear_charts(self) -> None:
        for canvas in self._canvases.values():
            canvas.get_tk_widget().destroy()
        self._canvases.clear()
