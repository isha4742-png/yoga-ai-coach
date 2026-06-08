"""
Non-blocking text-to-speech feedback service.

The service uses a background worker thread and a bounded queue so UI and
webcam processing are never blocked by speech operations.
"""

from __future__ import annotations

import queue
import threading
import time
from typing import Optional

try:
    import pyttsx3
except Exception:  # pragma: no cover - optional dependency
    pyttsx3 = None


class AudioFeedbackService:
    """Thread-safe speech service with throttling and toggles."""

    def __init__(self):
        self.enabled = False
        self.volume = 0.8
        self.frequency_seconds = 3.0
        self._queue: queue.Queue[str] = queue.Queue(maxsize=20)
        self._last_spoken_text = ""
        self._last_spoken_at = 0.0
        self._stop_event = threading.Event()
        self._engine = self._build_engine()
        self._worker = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker.start()

    def _build_engine(self):
        if pyttsx3 is None:
            return None
        try:
            engine = pyttsx3.init()
            engine.setProperty("volume", self.volume)
            return engine
        except Exception:
            return None

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = bool(enabled)

    def set_volume(self, volume: float) -> None:
        self.volume = max(0.0, min(1.0, float(volume)))
        if self._engine is not None:
            try:
                self._engine.setProperty("volume", self.volume)
            except Exception:
                pass

    def set_frequency(self, seconds: float) -> None:
        self.frequency_seconds = max(1.0, float(seconds))

    def speak(self, message: Optional[str]) -> None:
        """Queue a message if enabled and outside throttle interval."""
        if not self.enabled or not message:
            return
        text = str(message).strip()
        if not text:
            return

        now = time.time()
        if text == self._last_spoken_text and (now - self._last_spoken_at) < self.frequency_seconds:
            return

        self._last_spoken_text = text
        self._last_spoken_at = now
        try:
            self._queue.put_nowait(text)
        except queue.Full:
            # Drop speech when queue is full; real-time CV should stay responsive.
            return

    def shutdown(self) -> None:
        self._stop_event.set()
        try:
            self._queue.put_nowait("__shutdown__")
        except queue.Full:
            pass

    def _worker_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                text = self._queue.get(timeout=0.2)
            except queue.Empty:
                continue

            if text == "__shutdown__":
                return

            if self._engine is None:
                continue
            try:
                self._engine.say(text)
                self._engine.runAndWait()
            except Exception:
                # Keep worker alive even if one utterance fails.
                continue

