"""Session analysis view — body region table + heatmap visualization."""

from __future__ import annotations

from typing import Callable, Dict, Optional

import cv2
import numpy as np
import tkinter as tk
from PIL import Image, ImageTk


class SessionAnalysisView:
    BG = "#1f2a35"
    PANEL = "#2d3e50"

    def __init__(
        self,
        parent: tk.Tk,
        on_refresh: Callable[[], None],
        on_close: Callable[[], None],
    ):
        self._parent = parent
        self._on_refresh = on_refresh
        self._on_close = on_close
        self.window: Optional[tk.Toplevel] = None
        self._image_label: Optional[tk.Label] = None
        self._table_text: Optional[tk.Text] = None
        self._summary_var = tk.StringVar(value="")
        self._photo = None

    def is_open(self) -> bool:
        return self.window is not None and self.window.winfo_exists()

    def show(self, session_id: int) -> None:
        if self.is_open():
            self.window.title(f"Session Analysis #{session_id}")
            self.window.focus_force()
            return

        self.window = tk.Toplevel(self._parent)
        self.window.title(f"Session Analysis #{session_id}")
        self.window.geometry("980x620")
        self.window.configure(bg=self.BG)
        self.window.protocol("WM_DELETE_WINDOW", self._handle_close)

        container = tk.Frame(self.window, bg=self.BG)
        container.pack(fill=tk.BOTH, expand=True, padx=14, pady=12)

        header = tk.Frame(container, bg=self.BG)
        header.pack(fill=tk.X, pady=(0, 8))
        tk.Label(
            header, text="Session Analysis - Body Heatmap",
            bg=self.BG, fg="white", font=("Arial", 16, "bold"),
        ).pack(side=tk.LEFT)
        tk.Button(
            header, text="Refresh", command=self._on_refresh,
            bg="#2980b9", fg="white", font=("Arial", 10, "bold"),
        ).pack(side=tk.RIGHT)

        tk.Label(
            container, textvariable=self._summary_var, bg=self.BG, fg="#bdc3c7",
            font=("Arial", 10), wraplength=900,
        ).pack(anchor=tk.W, pady=(0, 8))

        body = tk.Frame(container, bg=self.BG)
        body.pack(fill=tk.BOTH, expand=True)

        table_frame = tk.LabelFrame(
            body, text="Body Region | Score", bg=self.PANEL, fg="white",
            font=("Arial", 11, "bold"),
        )
        table_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        self._table_text = tk.Text(
            table_frame, bg="#34495e", fg="#ecf0f1", font=("Consolas", 10),
            width=36, height=22, state=tk.DISABLED,
        )
        self._table_text.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        viz_frame = tk.LabelFrame(
            body, text="Heatmap Overlay", bg=self.PANEL, fg="white",
            font=("Arial", 11, "bold"),
        )
        viz_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self._image_label = tk.Label(viz_frame, bg="#1a1a1a")
        self._image_label.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        tk.Label(
            viz_frame, text="Green = strong | Yellow = moderate | Red = weak",
            bg=self.PANEL, fg="#95a5a6", font=("Arial", 9),
        ).pack(pady=(0, 6))

    def update_report(self, report: Dict, canvas_image: np.ndarray, session_meta: Dict) -> None:
        if not self.is_open():
            return
        self._summary_var.set(
            f"Session #{session_meta.get('id')} | {session_meta.get('session_type', '')} | "
            f"Pose: {session_meta.get('primary_pose', 'Unknown')} | "
            f"Frames: {report.get('frame_count', 0)} | Overall: {report.get('overall_score', 0):.1f}%"
        )
        from heatmap_engine import HeatmapEngine
        table = HeatmapEngine().format_region_table(report)
        self._table_text.config(state=tk.NORMAL)
        self._table_text.delete(1.0, tk.END)
        self._table_text.insert(tk.END, table)
        self._table_text.config(state=tk.DISABLED)
        if canvas_image is not None and self._image_label:
            rgb = cv2.cvtColor(canvas_image, cv2.COLOR_BGR2RGB)
            pil = Image.fromarray(rgb)
            pil.thumbnail((520, 480), Image.Resampling.LANCZOS)
            self._photo = ImageTk.PhotoImage(pil, master=self._parent)
            self._image_label.config(image=self._photo)
            self._image_label.image = self._photo

    def destroy(self) -> None:
        if self.window and self.window.winfo_exists():
            self.window.destroy()
        self.window = None
        self._photo = None

    def _handle_close(self) -> None:
        self._on_close()
