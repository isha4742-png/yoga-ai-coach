"""Bridges YogaAIApp business logic to CustomTkinter widgets."""

from __future__ import annotations

from typing import TYPE_CHECKING, Dict, List, Optional

import customtkinter as ctk
import cv2
from PIL import Image, ImageTk
from tkinter import messagebox

from ui.formatters import format_angles, format_feedback

if TYPE_CHECKING:
    from app import YogaAIApp


class CtkUIAdapter:
    """Presentation adapter — no pose detection or scoring logic."""

    def __init__(self, shell: "ModernYogaShell"):
        self.shell = shell
        self.controller: Optional[YogaAIApp] = None
        self._preview_photo = None
        self._replay_photo = None

    @staticmethod
    def _alive(widget) -> bool:
        if widget is None:
            return False
        try:
            return bool(widget.winfo_exists())
        except Exception:
            return False

    def _safe_configure(self, widget, **kwargs) -> None:
        if self._alive(widget):
            try:
                widget.configure(**kwargs)
            except Exception:
                pass

    def _bgr_to_photo(self, image, max_size: tuple[int, int]) -> ImageTk.PhotoImage:
        """Convert BGR frame to PhotoImage bound to the app root (stable on Windows)."""
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        pil = Image.fromarray(rgb).copy()
        pil.thumbnail(max_size, Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(pil, master=self.shell.root)

    def _apply_preview_photo(self, photo: ImageTk.PhotoImage) -> None:
        label = self.shell.widgets.get("preview_label")
        if not self._alive(label):
            return
        self._preview_photo = photo
        try:
            label.configure(image=photo, text="")
            label.image = photo
        except Exception:
            pass

    def bind_controller(self, controller: "YogaAIApp") -> None:
        self.controller = controller

    def navigate(self, page_id: str) -> None:
        self.shell.show_page(page_id)

    def show_info(self, title: str, message: str) -> None:
        messagebox.showinfo(title, message)

    def show_warning(self, title: str, message: str) -> None:
        messagebox.showwarning(title, message)

    def show_error(self, title: str, message: str) -> None:
        messagebox.showerror(title, message)

    # --- Live Trainer ---
    def set_preview_image(self, image) -> None:
        if image is None:
            return
        photo = self._bgr_to_photo(image, (720, 520))
        self._apply_preview_photo(photo)

    def clear_preview(self, text: str = "Upload a photo or start webcam") -> None:
        label = self.shell.widgets.get("preview_label")
        if not self._alive(label):
            return
        self._preview_photo = None
        try:
            label.configure(image="", text=text)
            label.image = None
        except Exception:
            pass

    def set_analyze_busy(self, busy: bool) -> None:
        self._safe_configure(
            self.shell.widgets.get("analyze_btn"),
            state=ctk.DISABLED if busy else ctk.NORMAL,
        )

    def update_live_metrics(
        self,
        confidence: float,
        angles: Dict,
        feedback_messages: List[str],
        scoring: Optional[Dict],
        detected_pose: str,
    ) -> None:
        w = self.shell.widgets
        conf_pct = confidence * 100
        if self._alive(w.get("confidence_label")):
            color = self._score_color(conf_pct)
            self._safe_configure(
                w["confidence_label"],
                text=f"Detection Confidence: {conf_pct:.1f}%",
                text_color=color,
            )
        if self._alive(w.get("detected_pose_label")):
            self._safe_configure(
                w["detected_pose_label"], text=f"Detected Pose: {detected_pose}"
            )
        box = w.get("angles_box")
        if self._alive(box):
            try:
                box.configure(state=ctk.NORMAL)
                box.delete("0.0", "end")
                box.insert("0.0", format_angles(angles))
                box.configure(state=ctk.DISABLED)
            except Exception:
                pass
        box = w.get("feedback_box")
        if self._alive(box):
            try:
                box.configure(state=ctk.NORMAL)
                box.delete("0.0", "end")
                box.insert("0.0", format_feedback(feedback_messages))
                box.configure(state=ctk.DISABLED)
            except Exception:
                pass
        self._update_scoring_labels(scoring or {})

    def _update_scoring_labels(self, scoring: Dict) -> None:
        w = self.shell.widgets
        mapping = {
            "rule_score_label": ("Rule-Based Score", scoring.get("rule_based_score")),
            "predicted_score_label": ("Predicted Score", scoring.get("predicted_score")),
            "model_conf_label": ("Model Confidence", scoring.get("model_confidence")),
            "current_stability_label": ("Current Stability", scoring.get("current_stability")),
            "avg_stability_label": ("Average Stability", scoring.get("average_stability")),
            "stability_trend_label": ("Stability Trend", scoring.get("stability_trend_label", "")),
        }
        for key, (prefix, val) in mapping.items():
            lbl = w.get(key)
            if not self._alive(lbl):
                continue
            if val is None or (isinstance(val, str) and not val):
                self._safe_configure(lbl, text=f"{prefix}: —")
            elif isinstance(val, str):
                self._safe_configure(lbl, text=f"{prefix}: {val}")
            else:
                color = self._score_color(float(val)) if "stability" not in key else self.shell.theme["purple"]
                self._safe_configure(lbl, text=f"{prefix}: {val:.1f}%", text_color=color)

    def update_hold(self, current: float, best: float, target: float) -> None:
        w = self.shell.widgets
        self._safe_configure(w.get("hold_current"), text=f"Current: {current:.1f}s")
        self._safe_configure(w.get("hold_best"), text=f"Best: {best:.1f}s")
        self._safe_configure(w.get("hold_target"), text=f"Target: {target:.0f}s")
        progress = w.get("hold_progress")
        if self._alive(progress):
            try:
                progress.set(min(1.0, current / max(target, 1)))
            except Exception:
                pass

    def set_webcam_button(self, running: bool) -> None:
        self._safe_configure(
            self.shell.widgets.get("webcam_btn"),
            text="Stop Webcam" if running else "Start Webcam",
            fg_color=self.shell.theme["danger"] if running else self.shell.theme["purple"],
        )

    def set_webcam_status(self, text: str, status: str = "idle") -> None:
        lbl = self.shell.widgets.get("webcam_status")
        if not self._alive(lbl):
            return
        colors = {
            "idle": self.shell.theme["text_muted"],
            "running": self.shell.theme["success"],
            "warn": self.shell.theme["warning"],
        }
        self._safe_configure(lbl, text=text, text_color=colors.get(status, self.shell.theme["text"]))

    def set_calibration_status(self, text: str, ok: bool = True) -> None:
        self._safe_configure(
            self.shell.widgets.get("calibration_label"),
            text=f"Calibration: {text}",
            text_color=self.shell.theme["success"] if ok else self.shell.theme["warning"],
        )

    def set_analyze_enabled(self, enabled: bool) -> None:
        self._safe_configure(
            self.shell.widgets.get("analyze_btn"),
            state=ctk.NORMAL if enabled else ctk.DISABLED,
        )

    def set_clear_enabled(self, enabled: bool) -> None:
        self._safe_configure(
            self.shell.widgets.get("clear_btn"),
            state=ctk.NORMAL if enabled else ctk.DISABLED,
        )

    def set_guided_button(self, active: bool) -> None:
        self._safe_configure(
            self.shell.widgets.get("guided_btn"),
            text="Stop Guided" if active else "Start Guided",
            fg_color=self.shell.theme["danger"] if active else self.shell.theme["purple"],
        )

    def set_guided_status(self, text: str, status: str = "idle") -> None:
        colors = {
            "idle": self.shell.theme["text_muted"],
            "active": self.shell.theme["success"],
            "warn": self.shell.theme["warning"],
            "match": self.shell.theme["success"],
            "mismatch": self.shell.theme["warning"],
        }
        self._safe_configure(
            self.shell.widgets.get("guided_status_label"),
            text=text,
            text_color=colors.get(status, self.shell.theme["text"]),
        )

    def get_pose_selection(self) -> str:
        var = self.shell.widgets.get("pose_var")
        return var.get() if var else "Auto-Detect"

    def set_pose_selection(self, value: str) -> None:
        var = self.shell.widgets.get("pose_var")
        if var:
            var.set(value)

    # --- Dashboard ---
    def update_dashboard(
        self,
        stats: Dict,
        trend_lines: str,
        recommendations: str,
        rec_report: Dict,
    ) -> None:
        w = self.shell.widgets
        cards = {
            "dash_sessions": str(stats.get("total_sessions", 0)),
            "dash_accuracy": f'{stats.get("avg_accuracy", 0):.1f}%',
            "dash_stability": f'{rec_report.get("stability_score", 0):.1f}%',
            "dash_next_pose": rec_report.get("next_pose", {}).get("pose_name", "—"),
            "dash_best_hold": f'{stats.get("best_hold", 0):.1f}s',
        }
        for key, val in cards.items():
            if w.get(key):
                w[key].configure(text=val)
        if w.get("dash_trend_box"):
            w["dash_trend_box"].configure(state=ctk.NORMAL)
            w["dash_trend_box"].delete("0.0", "end")
            w["dash_trend_box"].insert("0.0", trend_lines or "No trend data yet.")
            w["dash_trend_box"].configure(state=ctk.DISABLED)
        if w.get("dash_rec_box"):
            w["dash_rec_box"].configure(state=ctk.NORMAL)
            w["dash_rec_box"].delete("0.0", "end")
            w["dash_rec_box"].insert("0.0", recommendations)
            w["dash_rec_box"].configure(state=ctk.DISABLED)

    # --- Coach ---
    def get_voice_question_text(self) -> str:
        """Return typed voice-coach question (prefers entry widget over StringVar)."""
        return self.shell._read_voice_question_text()

    def clear_voice_question_entry(self) -> None:
        self.shell._clear_voice_question_entry()

    def update_voice_coach_status(self, status: str) -> None:
        lbl = self.shell.widgets.get("voice_status")
        if lbl:
            lbl.configure(text=status)

    def append_voice_coach_turn(self, turn: Dict) -> None:
        box = self.shell.widgets.get("voice_chat_box")
        if not box:
            return
        lines = []
        if turn.get("question"):
            lines.append(f"You: {turn['question']}")
        if turn.get("answer"):
            lines.append(f"Coach: {turn['answer']}")
        if not lines:
            return
        box.configure(state=ctk.NORMAL)
        existing = box.get("0.0", "end").strip()
        block = "\n".join(lines) + "\n\n"
        if existing:
            box.insert("end", block)
        else:
            box.insert("0.0", block)
        box.see("end")
        box.configure(state=ctk.DISABLED)

    def update_coach(self, insights: str, recommendations: str) -> None:
        w = self.shell.widgets
        if w.get("coach_insights_box"):
            w["coach_insights_box"].configure(state=ctk.NORMAL)
            w["coach_insights_box"].delete("0.0", "end")
            w["coach_insights_box"].insert("0.0", insights)
            w["coach_insights_box"].configure(state=ctk.DISABLED)
        if w.get("coach_rec_box"):
            w["coach_rec_box"].configure(state=ctk.NORMAL)
            w["coach_rec_box"].delete("0.0", "end")
            w["coach_rec_box"].insert("0.0", recommendations)
            w["coach_rec_box"].configure(state=ctk.DISABLED)

    # --- History ---
    def get_history_tree(self):
        return self.shell.widgets.get("session_tree")

    def update_history_detail(self, text: str) -> None:
        box = self.shell.widgets.get("history_detail_box")
        if box:
            box.configure(state=ctk.NORMAL)
            box.delete("0.0", "end")
            box.insert("0.0", text)
            box.configure(state=ctk.DISABLED)

    def set_replay_image(self, image) -> None:
        lbl = self.shell.widgets.get("replay_preview")
        if not lbl or image is None:
            return
        photo = self._bgr_to_photo(image, (480, 360))
        self._replay_photo = photo
        lbl.configure(image=photo, text="")
        lbl.image = photo

    def update_replay_feedback(self, text: str) -> None:
        box = self.shell.widgets.get("replay_feedback_box")
        if box:
            box.configure(state=ctk.NORMAL)
            box.delete("0.0", "end")
            box.insert("0.0", text)
            box.configure(state=ctk.DISABLED)

    def update_replay_status(self, text: str) -> None:
        lbl = self.shell.widgets.get("replay_status")
        if lbl:
            lbl.configure(text=text)

    @staticmethod
    def _score_color(score: float) -> str:
        if score >= 70:
            return "#22c55e"
        if score >= 50:
            return "#f59e0b"
        return "#ef4444"
