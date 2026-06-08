"""
Text-to-speech for Voice AI Coach responses.

Uses pyttsx3 in a background worker so the UI stays responsive.
"""

from __future__ import annotations

import queue
import threading
from typing import Optional

try:
    import pyttsx3
except Exception:
    pyttsx3 = None


class TextToSpeechError(Exception):
    """Raised when speech output cannot be produced."""


class TextToSpeech:
    """Speak coaching responses aloud without blocking the main thread."""

    def __init__(self, rate: int = 165, volume: float = 0.9):
        self.rate = rate
        self.volume = max(0.0, min(1.0, float(volume)))
        self._queue: queue.Queue[Optional[str]] = queue.Queue(maxsize=8)
        self._stop = threading.Event()
        self._engine = self._build_engine()
        self._worker = threading.Thread(target=self._loop, daemon=True)
        self._worker.start()

    def _build_engine(self):
        if pyttsx3 is None:
            return None
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", self.rate)
            engine.setProperty("volume", self.volume)
            return engine
        except Exception:
            return None

    @property
    def is_available(self) -> bool:
        return self._engine is not None

    def set_volume(self, volume: float) -> None:
        self.volume = max(0.0, min(1.0, float(volume)))
        if self._engine is not None:
            try:
                self._engine.setProperty("volume", self.volume)
            except Exception:
                pass

    def speak(self, text: str, block: bool = False) -> None:
        """Queue text for spoken output."""
        message = (text or "").strip()
        if not message:
            return
        if not self.is_available:
            raise TextToSpeechError(
                "Text-to-speech is not available. Install pyttsx3."
            )
        if block:
            self._speak_now(message)
            return
        try:
            self._queue.put_nowait(message)
        except queue.Full:
            raise TextToSpeechError("Speech queue is busy. Please wait a moment.")

    def _speak_now(self, message: str) -> None:
        if self._engine is None:
            raise TextToSpeechError("Text-to-speech engine failed to start.")
        try:
            self._engine.say(message)
            self._engine.runAndWait()
        except Exception as exc:
            raise TextToSpeechError(f"Could not speak response: {exc}") from exc

    def stop(self) -> None:
        """Stop current speech and clear pending utterances."""
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
        if self._engine is not None:
            try:
                self._engine.stop()
            except Exception:
                pass

    def shutdown(self) -> None:
        self._stop.set()
        try:
            self._queue.put_nowait(None)
        except queue.Full:
            pass

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                text = self._queue.get(timeout=0.25)
            except queue.Empty:
                continue
            if text is None:
                return
            try:
                self._speak_now(text)
            except TextToSpeechError:
                continue
