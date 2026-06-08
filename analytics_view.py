"""
Analytics dashboard view (MVC — View layer).

Tkinter UI only: metric cards and embedded Matplotlib canvases.
No database or chart computation logic.
"""

from __future__ import annotations

from typing import Callable, Dict, Optional

import tkinter as tk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure


class AnalyticsView:
    """Professional analytics dashboard window."""

    BG = "#1f2a35"
    CARD_BG = "#2d3e50"
    MUTED = "#bdc3c7"

    CHART_TITLES = {
        "daily_practice": "Daily Practice Trend",
        "weekly_accuracy": "Weekly Accuracy Trend",
        "monthly_progress": "Monthly Progress",
        "pose_distribution": "Pose Distribution",
    }

    def __init__(self, parent: tk.Tk, on_refresh: Callable[[], None], on_close: Callable[[], None]):
        self._parent = parent
        self._on_refresh = on_refresh
        self._on_close = on_close
        self.window: Optional[tk.Toplevel] = None
        self._metric_vars: Dict[str, tk.StringVar] = {}
        self._chart_frames: Dict[str, tk.Frame] = {}
        self._canvases: Dict[str, FigureCanvasTkAgg] = {}

    def is_open(self) -> bool:
        return self.window is not None and self.window.winfo_exists()

    def show(self) -> None:
        if self.is_open():
            self.window.focus_force()
            return

        self.window = tk.Toplevel(self._parent)
        self.window.title("Analytics Dashboard")
        self.window.geometry("1100x720")
        self.window.configure(bg=self.BG)
        self.window.minsize(960, 640)
        self.window.protocol("WM_DELETE_WINDOW", self._handle_close)

        container = tk.Frame(self.window, bg=self.BG)
        container.pack(fill=tk.BOTH, expand=True, padx=14, pady=12)

        header = tk.Frame(container, bg=self.BG)
        header.pack(fill=tk.X, pady=(0, 10))
        tk.Label(
            header,
            text="Analytics Dashboard",
            bg=self.BG,
            fg="white",
            font=("Arial", 18, "bold"),
        ).pack(side=tk.LEFT)
        tk.Button(
            header,
            text="Refresh",
            command=self._on_refresh,
            bg="#2980b9",
            fg="white",
            font=("Arial", 10, "bold"),
            cursor="hand2",
            padx=12,
        ).pack(side=tk.RIGHT)

        cards = tk.Frame(container, bg=self.BG)
        cards.pack(fill=tk.X, pady=(0, 12))

        card_defs = [
            ("total_sessions", "Total Sessions"),
            ("total_practice", "Total Practice Time"),
            ("average_accuracy", "Average Accuracy"),
            ("best_pose", "Best Pose"),
            ("weakest_pose", "Weakest Pose"),
            ("improvement", "Improvement"),
        ]
        for key, label in card_defs:
            var = tk.StringVar(value="—")
            self._metric_vars[key] = var
            self._create_metric_card(cards, label, var).pack(
                side=tk.LEFT, fill=tk.BOTH, expand=True, padx=3
            )

        charts_outer = tk.Frame(container, bg=self.BG)
        charts_outer.pack(fill=tk.BOTH, expand=True)

        top_row = tk.Frame(charts_outer, bg=self.BG)
        top_row.pack(fill=tk.BOTH, expand=True, pady=(0, 6))
        bottom_row = tk.Frame(charts_outer, bg=self.BG)
        bottom_row.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

        layout = [
            ("daily_practice", top_row, tk.LEFT),
            ("weekly_accuracy", top_row, tk.RIGHT),
            ("monthly_progress", bottom_row, tk.LEFT),
            ("pose_distribution", bottom_row, tk.RIGHT),
        ]
        for chart_key, row, side in layout:
            frame = self._create_chart_panel(row, self.CHART_TITLES[chart_key])
            frame.pack(side=side, fill=tk.BOTH, expand=True, padx=4)
            self._chart_frames[chart_key] = frame

    def update_metrics(self, metrics: Dict) -> None:
        self._metric_vars["total_sessions"].set(str(metrics.get("total_sessions", 0)))
        self._metric_vars["total_practice"].set(
            metrics.get("total_practice_formatted", "0s")
        )
        self._metric_vars["average_accuracy"].set(
            f'{metrics.get("average_accuracy", 0):.1f}%'
        )
        self._metric_vars["best_pose"].set(metrics.get("best_pose", "N/A"))
        self._metric_vars["weakest_pose"].set(metrics.get("weakest_pose", "N/A"))
        self._metric_vars["improvement"].set(
            metrics.get("improvement_formatted", "—")
        )

    def update_charts(self, figures: Dict[str, Figure]) -> None:
        if not self.is_open():
            return
        for key, fig in figures.items():
            panel = self._chart_frames.get(key)
            if panel is None:
                continue
            plot_host = panel.winfo_children()[-1]
            old = self._canvases.pop(key, None)
            if old is not None:
                old.get_tk_widget().destroy()

            canvas = FigureCanvasTkAgg(fig, master=plot_host)
            canvas.draw()
            widget = canvas.get_tk_widget()
            widget.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
            self._canvases[key] = canvas

    def destroy(self) -> None:
        if self.window and self.window.winfo_exists():
            self.window.destroy()
        self.window = None
        self._canvases.clear()
        self._chart_frames.clear()
        self._metric_vars.clear()

    def _handle_close(self) -> None:
        self._on_close()

    def _create_metric_card(self, parent: tk.Frame, label: str, value_var: tk.StringVar) -> tk.Frame:
        card = tk.Frame(parent, bg=self.CARD_BG, relief=tk.RAISED, bd=1)
        tk.Label(
            card,
            text=label,
            bg=self.CARD_BG,
            fg=self.MUTED,
            font=("Arial", 9),
        ).pack(anchor=tk.W, padx=8, pady=(6, 0))
        tk.Label(
            card,
            textvariable=value_var,
            bg=self.CARD_BG,
            fg="white",
            font=("Arial", 13, "bold"),
            wraplength=120,
            justify=tk.LEFT,
        ).pack(anchor=tk.W, padx=8, pady=(0, 8))
        return card

    def _create_chart_panel(self, parent: tk.Frame, title: str) -> tk.Frame:
        outer = tk.LabelFrame(
            parent,
            text=title,
            bg=self.CARD_BG,
            fg="white",
            font=("Arial", 10, "bold"),
            labelanchor="n",
        )
        plot_host = tk.Frame(outer, bg="#1a1a1a")
        plot_host.pack(fill=tk.BOTH, expand=True)
        return outer
