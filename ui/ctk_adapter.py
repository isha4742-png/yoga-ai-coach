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

    def _preview_max_size(self) -> tuple[int, int]:
        container = self.shell.widgets.get("preview_container")
        if self._alive(container):
            try:
                container.update_idletasks()
                w = max(container.winfo_width() - 16, 720)
                h = max(container.winfo_height() - 16, 540)
                return (w, h)
            except Exception:
                pass
        return (960, 720)

    # --- Live Trainer ---
    def set_preview_image(self, image) -> None:
        if image is None:
            return
        photo = self._bgr_to_photo(image, self._preview_max_size())
        self._apply_preview_photo(photo)

    def clear_preview(self, text: str = "🧘  Ready to practice\n\nStart your webcam or upload a photo\nto get real-time pose coaching") -> None:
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
        t = self.shell.theme
        conf_pct = confidence * 100
        conf_color = self._score_color(conf_pct)

        if self._alive(w.get("live_stat_confidence")):
            self._safe_configure(
                w["live_stat_confidence"], text=f"{conf_pct:.0f}%", text_color=conf_color,
            )
        if self._alive(w.get("live_stat_pose")):
            pose = detected_pose if detected_pose else "—"
            if len(pose) > 12:
                pose = pose[:10] + "…"
            self._safe_configure(w["live_stat_pose"], text=pose, text_color=t["text"])

        if self._alive(w.get("confidence_label")):
            self._safe_configure(
                w["confidence_label"],
                text=f"Detection Confidence: {conf_pct:.1f}%",
                text_color=conf_color,
            )
        if self._alive(w.get("detected_pose_label")):
            self._safe_configure(
                w["detected_pose_label"],
                text=f"Detected Pose: {detected_pose}",
                text_color=t["text_muted"],
            )

        box = w.get("angles_box")
        if self._alive(box):
            try:
                box.configure(state=ctk.NORMAL)
                box.delete("0.0", "end")
                box.insert("0.0", format_angles(angles) or "Angles appear after detection.")
                box.configure(state=ctk.DISABLED)
            except Exception:
                pass
        box = w.get("feedback_box")
        if self._alive(box):
            try:
                box.configure(state=ctk.NORMAL)
                box.delete("0.0", "end")
                fb = format_feedback(feedback_messages)
                box.insert("0.0", fb or "Your coach will guide you here once a pose is detected.")
                box.configure(state=ctk.DISABLED)
            except Exception:
                pass
        self._update_scoring_labels(scoring or {})

    def _update_scoring_labels(self, scoring: Dict) -> None:
        w = self.shell.widgets
        t = self.shell.theme

        rule = scoring.get("rule_based_score")
        predicted = scoring.get("predicted_score")
        model_conf = scoring.get("model_confidence")
        current_stab = scoring.get("current_stability")
        avg_stab = scoring.get("average_stability")

        primary_score = predicted if predicted is not None else rule
        if self._alive(w.get("live_stat_score")):
            if primary_score is None:
                self._safe_configure(w["live_stat_score"], text="—", text_color=t["text"])
            else:
                self._safe_configure(
                    w["live_stat_score"],
                    text=f"{float(primary_score):.0f}%",
                    text_color=self._score_color(float(primary_score)),
                )
        if self._alive(w.get("live_stat_stability")):
            if current_stab is None:
                self._safe_configure(w["live_stat_stability"], text="—", text_color=t["text"])
            else:
                self._safe_configure(
                    w["live_stat_stability"],
                    text=f"{float(current_stab):.0f}%",
                    text_color=t["purple"],
                )
        if self._alive(w.get("live_score_sub")):
            parts = []
            if rule is not None:
                parts.append(f"Rule {float(rule):.0f}%")
            if predicted is not None:
                parts.append(f"ML {float(predicted):.0f}%")
            if model_conf is not None:
                parts.append(f"Conf {float(model_conf):.0f}%")
            if avg_stab is not None:
                parts.append(f"Avg stab {float(avg_stab):.0f}%")
            self._safe_configure(
                w["live_score_sub"],
                text=" · ".join(parts),
                text_color=t["text_muted"],
            )

        mapping = {
            "rule_score_label": ("Rule-Based Score", rule),
            "predicted_score_label": ("Predicted Score", predicted),
            "model_conf_label": ("Model Confidence", model_conf),
            "current_stability_label": ("Current Stability", current_stab),
            "avg_stability_label": ("Average Stability", avg_stab),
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
                color = self._score_color(float(val)) if "stability" not in key else t["purple"]
                self._safe_configure(lbl, text=f"{prefix}: {val:.1f}%", text_color=color)

    def update_hold(self, current: float, best: float, target: float) -> None:
        w = self.shell.widgets
        t = self.shell.theme
        self._safe_configure(
            w.get("hold_current"), text=f"{current:.1f}s", text_color=t["accent"],
        )
        self._safe_configure(
            w.get("hold_best"), text=f"Best: {best:.1f}s", text_color=t["warning"],
        )
        self._safe_configure(
            w.get("hold_target"), text=f"Target: {target:.0f}s", text_color=t["text_muted"],
        )
        progress = w.get("hold_progress")
        if self._alive(progress):
            try:
                progress.set(min(1.0, current / max(target, 1)))
            except Exception:
                pass

    def set_webcam_button(self, running: bool) -> None:
        t = self.shell.theme
        self._safe_configure(
            self.shell.widgets.get("webcam_btn"),
            text="⏹  Stop" if running else "📷  Start",
            fg_color=t["danger"] if running else t["purple"],
        )

    def set_webcam_status(self, text: str, status: str = "idle") -> None:
        lbl = self.shell.widgets.get("webcam_status")
        if not self._alive(lbl):
            return
        t = self.shell.theme
        styles = {
            "idle": (t["sidebar_hover"], t["text_muted"]),
            "running": (t["success"], "#ffffff"),
            "warn": (t["warning"], "#ffffff"),
        }
        bg, fg = styles.get(status, (t["sidebar_hover"], t["text"]))
        display = text if text.startswith("●") else f"● {text}"
        self._safe_configure(lbl, text=display, text_color=fg, fg_color=bg)

    def set_calibration_status(self, text: str, ok: bool = True) -> None:
        lbl = self.shell.widgets.get("calibration_label")
        if not self._alive(lbl):
            return
        t = self.shell.theme
        bg = t["success"] if ok else t["warning"]
        fg = "#ffffff" if ok else "#ffffff"
        short = text if len(text) <= 28 else text[:25] + "…"
        self._safe_configure(
            lbl, text=f"Cal: {short}", text_color=fg, fg_color=bg,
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
        t = self.shell.theme
        self._safe_configure(
            self.shell.widgets.get("guided_btn"),
            text="⏹  Stop" if active else "▶  Guided",
            fg_color=t["danger"] if active else t["purple"],
        )

    def set_guided_status(self, text: str, status: str = "idle") -> None:
        lbl = self.shell.widgets.get("guided_status_label")
        if not self._alive(lbl):
            return
        t = self.shell.theme
        styles = {
            "idle": (t["surface"], t["text_muted"], "Guided: Off"),
            "active": (t["purple"], "#ffffff", "Guided: On"),
            "warn": (t["warning"], "#ffffff", "Adjust pose"),
            "match": (t["success"], "#ffffff", "Perfect hold"),
            "mismatch": (t["warning"], "#ffffff", "Keep adjusting"),
        }
        bg, fg, default = styles.get(status, (t["surface"], t["text"], text))
        if status in ("active", "match", "mismatch", "warn"):
            display = default
        elif "off" in text.lower():
            display = "Guided: Off"
        elif len(text) > 24:
            display = text[:21] + "…"
        else:
            display = text
        self._safe_configure(lbl, text=display, text_color=fg, fg_color=bg)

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
            lbl = w.get(key)
            if lbl and self._alive(lbl):
                self._safe_configure(lbl, text=val, text_color=self.shell.theme["text"])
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
            t = self.shell.theme
            online = "ready" in status.lower() or "online" in status.lower()
            color = t["success"] if online else t["warning"]
            prefix = "● " if not status.startswith("●") else ""
            self._safe_configure(lbl, text=f"{prefix}{status}", text_color=color)

    def append_voice_coach_turn(self, turn: Dict) -> None:
        box = self.shell.widgets.get("voice_chat_box")
        if not box:
            return
        lines = []
        if turn.get("question"):
            lines.append(f"You\n  {turn['question']}\n")
        if turn.get("answer"):
            lines.append(f"🧘 Coach\n  {turn['answer']}\n")
        if not lines:
            return
        block = "\n".join(lines) + "—" * 40 + "\n\n"
        box.configure(state=ctk.NORMAL)
        box.insert("end", block)
        box.see("end")
        box.configure(state=ctk.DISABLED)

    def update_coach(self, insights: str, recommendations: str, report: Optional[Dict] = None) -> None:
        w = self.shell.widgets
        t = self.shell.theme

        if report:
            stats = report.get("summary", {})
            weak = report.get("weak_poses", [])
            imp = report.get("improvement", {})
            sessions = stats.get("total_sessions", 0)
            accuracy = stats.get("avg_accuracy", 0)
            focus = weak[0]["pose_name"] if weak else "—"
            trend = imp.get("label", "—")
            if len(trend) > 28:
                trend = trend[:25] + "..."

            for key, val in [
                ("coach_stat_sessions", str(sessions)),
                ("coach_stat_accuracy", f"{accuracy:.1f}%"),
                ("coach_stat_focus", focus),
                ("coach_stat_trend", trend),
            ]:
                lbl = w.get(key)
                if self._alive(lbl):
                    self._safe_configure(lbl, text=val, text_color=t["text"])

            subtitle = w.get("coach_subtitle")
            if self._alive(subtitle):
                if report.get("has_data"):
                    msg = (
                        f"Reviewing {sessions} sessions at {accuracy:.1f}% avg accuracy — "
                        f"let's work on {focus}."
                    )
                else:
                    msg = "Complete a few sessions and I'll personalize your coaching plan."
                self._safe_configure(subtitle, text=msg, text_color=t["text_muted"])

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
            lbl.configure(text=text, text_color=self.shell.theme["text_muted"])

    @staticmethod
    def _score_color(score: float) -> str:
        if score >= 70:
            return "#22c55e"
        if score >= 50:
            return "#f59e0b"
        return "#ef4444"
