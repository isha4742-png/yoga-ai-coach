"""Voice AI Coach — speech in, coaching answers out."""

from voice_ai.conversation_manager import ConversationManager, VoiceCoachSession
from voice_ai.speech_to_text import SpeechToText, SpeechToTextError
from voice_ai.text_to_speech import TextToSpeech, TextToSpeechError

__all__ = [
    "ConversationManager",
    "VoiceCoachSession",
    "SpeechToText",
    "SpeechToTextError",
    "TextToSpeech",
    "TextToSpeechError",
]
