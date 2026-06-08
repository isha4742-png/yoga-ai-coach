"""
Speech-to-text for the Voice AI Coach.

Uses the SpeechRecognition library with the default microphone.
Google Web Speech API is the primary recognizer (requires internet).
"""

from __future__ import annotations

from typing import Optional


class SpeechToTextError(Exception):
    """Raised when listening or transcription fails."""


class SpeechToText:
    """Capture microphone audio and return transcribed text."""

    def __init__(
        self,
        language: str = "en-US",
        energy_threshold: int = 300,
        pause_threshold: float = 0.8,
    ):
        self.language = language
        self.energy_threshold = energy_threshold
        self.pause_threshold = pause_threshold
        self._recognizer = None
        self._microphone = None
        self._sr = None
        self._available = False
        self._unavailable_reason = ""
        self._init_backend()

    def _init_backend(self) -> None:
        try:
            import speech_recognition as sr

            self._sr = sr
            self._recognizer = sr.Recognizer()
            self._recognizer.energy_threshold = self.energy_threshold
            self._recognizer.pause_threshold = self.pause_threshold
            self._available = True
        except ImportError:
            self._available = False
            self._unavailable_reason = (
                "Install SpeechRecognition and PyAudio: "
                "pip install SpeechRecognition PyAudio"
            )
        except Exception as exc:
            self._available = False
            self._unavailable_reason = str(exc)

    def _ensure_microphone(self) -> None:
        """Open the default microphone on first use (can be slow on Windows)."""
        if self._microphone is not None or not self._available:
            return
        try:
            self._microphone = self._sr.Microphone()
        except OSError as exc:
            self._available = False
            self._unavailable_reason = (
                "Microphone not found or in use by another application."
            )
            raise SpeechToTextError(self._unavailable_reason) from exc
        except Exception as exc:
            self._available = False
            self._unavailable_reason = str(exc)
            raise SpeechToTextError(f"Could not open microphone: {exc}") from exc

    @property
    def is_available(self) -> bool:
        return self._available

    @property
    def unavailable_reason(self) -> str:
        if self._available:
            return ""
        return self._unavailable_reason or (
            "Speech recognition is not available. Install SpeechRecognition and PyAudio."
        )

    def listen(
        self,
        timeout: float = 6.0,
        phrase_time_limit: float = 12.0,
        adjust_ambient: bool = True,
    ) -> str:
        """
        Listen once from the microphone and return recognized text.

        Raises SpeechToTextError if hardware, audio, or recognition fails.
        """
        if not self._available:
            raise SpeechToTextError(self.unavailable_reason)

        self._ensure_microphone()
        sr = self._sr

        try:
            with self._microphone as source:
                if adjust_ambient:
                    self._recognizer.adjust_for_ambient_noise(source, duration=0.4)
                audio = self._recognizer.listen(
                    source,
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit,
                )
        except sr.WaitTimeoutError as exc:
            raise SpeechToTextError("No speech detected. Try speaking again.") from exc
        except OSError as exc:
            raise SpeechToTextError(
                "Microphone not found or in use by another application."
            ) from exc
        except Exception as exc:
            raise SpeechToTextError(f"Could not capture audio: {exc}") from exc

        return self._transcribe(audio)

    def _transcribe(self, audio) -> str:
        sr = self._sr
        errors: list[str] = []

        try:
            text = self._recognizer.recognize_google(audio, language=self.language)
            cleaned = (text or "").strip()
            if cleaned:
                return cleaned
        except sr.UnknownValueError:
            errors.append("Could not understand speech.")
        except sr.RequestError as exc:
            errors.append(f"Speech service error: {exc}")
        except Exception as exc:
            errors.append(str(exc))

        try:
            text = self._recognizer.recognize_sphinx(audio)
            cleaned = (text or "").strip()
            if cleaned:
                return cleaned
        except Exception:
            pass

        raise SpeechToTextError(
            errors[0] if errors else "Could not transcribe your question."
        )

    def transcribe_file(self, path: str) -> str:
        """Transcribe a WAV/AIFF/FLAC file (for testing)."""
        if not self._available:
            raise SpeechToTextError(self.unavailable_reason)
        sr = self._sr

        with sr.AudioFile(path) as source:
            audio = self._recognizer.record(source)
        return self._transcribe(audio)
