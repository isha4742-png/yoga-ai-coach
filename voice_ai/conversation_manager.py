"""
Voice AI Coach conversation manager.

Orchestrates speech-to-text, coaching-engine queries from user performance
data, response generation, and text-to-speech playback.
"""

from __future__ import annotations

import threading
from typing import Callable, Dict, List, Optional, TYPE_CHECKING

from voice_ai.speech_to_text import SpeechToText, SpeechToTextError
from voice_ai.text_to_speech import TextToSpeech, TextToSpeechError

if TYPE_CHECKING:
    from coach_engine import CoachEngine
    from recommendation_engine import RecommendationEngine


class ConversationManager:
    """
    Answers natural-language yoga coaching questions using live performance data.

    Queries CoachEngine (and optionally RecommendationEngine) — no external LLM required.
    """

    POSE_KEYWORDS = [
        "mountain", "tree", "warrior", "triangle", "downward", "dog", "cobra",
        "plank", "chair", "child", "bridge", "boat", "camel", "eagle", "lotus",
        "fold", "lunge", "goddess", "garland", "sphinx", "locust", "puppy",
        "cat", "cow", "wheel", "fish", "headstand", "crow", "dancer", "moon",
        "side angle", "twist", "happy baby", "shoulder stand", "easy pose",
        "sun salutation", "eagle", "half moon", "revolved",
    ]

    def __init__(
        self,
        coach_engine: "CoachEngine",
        recommendation_engine: Optional["RecommendationEngine"] = None,
        user_email: Optional[str] = None,
        speech_to_text: Optional[SpeechToText] = None,
        text_to_speech: Optional[TextToSpeech] = None,
    ):
        self._coach = coach_engine
        self._recommendations = recommendation_engine
        self._user_email = user_email
        self.stt = speech_to_text or SpeechToText()
        self.tts = text_to_speech or TextToSpeech()
        self._report_cache: Optional[Dict] = None
        self._rec_cache: Optional[Dict] = None

    def set_user_email(self, email: Optional[str]) -> None:
        self._user_email = email
        self.invalidate_cache()

    def invalidate_cache(self) -> None:
        self._report_cache = None
        self._rec_cache = None

    def _coaching_report(self) -> Dict:
        if self._report_cache is None:
            self._report_cache = self._coach.build_coaching_report(self._user_email)
        return self._report_cache

    def _recommendation_report(self) -> Optional[Dict]:
        if self._recommendations is None:
            return None
        if self._rec_cache is None:
            self._rec_cache = self._recommendations.build_recommendation_report(
                self._user_email
            )
        return self._rec_cache

    def answer(self, question: str) -> str:
        """Generate a coaching response from performance data and the user's question."""
        q = (question or "").strip()
        if not q:
            return "I did not catch a question. Try asking about your weak poses, accuracy, or what to practice next."

        report = self._coaching_report()
        if not report.get("has_data"):
            return (
                "I do not have enough practice data yet. "
                "Complete a few webcam or photo sessions, then ask me about your progress."
            )

        lower = q.lower()
        intent = self._classify_intent(lower)

        if intent == "help":
            return self._help_message()
        if intent == "greeting":
            return self._greeting(report)
        if intent == "weak":
            return self._answer_weak_poses(report)
        if intent == "strong":
            return self._answer_strong_poses(report)
        if intent == "mistakes":
            return self._answer_mistakes(report)
        if intent == "accuracy":
            return self._answer_accuracy(report)
        if intent == "sessions":
            return self._answer_sessions(report)
        if intent == "recommend":
            return self._answer_recommendations(report)
        if intent == "next_pose":
            return self._answer_next_pose(report)
        if intent == "insights":
            return self._answer_insights(report)

        pose_answer = self._answer_pose_specific(lower, report)
        if pose_answer:
            return pose_answer

        return self._answer_general(report, q)

    def _classify_intent(self, lower: str) -> str:
        if any(w in lower for w in ("help", "what can you", "what do you", "how do i ask")):
            return "help"
        if any(w in lower for w in ("hello", "hi ", "hey", "good morning", "good evening")):
            return "greeting"
        if any(
            w in lower
            for w in (
                "weak", "worst", "struggle", "bad at", "improve", "needs work",
                "difficult", "hardest", "problem pose",
            )
        ):
            return "weak"
        if any(
            w in lower
            for w in ("strong", "best", "good at", "excel", "confident", "strongest")
        ):
            return "strong"
        if any(
            w in lower
            for w in (
                "mistake", "error", "correction", "feedback", "wrong", "form issue",
                "common problem",
            )
        ):
            return "mistakes"
        if any(
            w in lower
            for w in (
                "accuracy", "score", "percent", "progress", "trend", "improving",
                "getting better", "performance",
            )
        ):
            return "accuracy"
        if any(w in lower for w in ("session", "how many", "how often", "practice time")):
            return "sessions"
        if any(
            w in lower
            for w in (
                "recommend", "suggest", "should i practice", "what should i",
                "what pose", "practice today", "routine", "plan",
            )
        ):
            return "recommend"
        if any(w in lower for w in ("next pose", "what's next", "whats next")):
            return "next_pose"
        if any(w in lower for w in ("insight", "summary", "overview", "how am i doing")):
            return "insights"
        return "general"

    def _help_message(self) -> str:
        return (
            "You can ask me about your weak or strong poses, accuracy trends, "
            "common mistakes, session count, or what to practice next. "
            "For example: What poses should I work on? or How is my accuracy improving?"
        )

    def _greeting(self, report: Dict) -> str:
        sessions = report["summary"].get("total_sessions", 0)
        acc = report["summary"].get("avg_accuracy", 0)
        return (
            f"Hello! I am your yoga voice coach. "
            f"You have {sessions} logged sessions with {acc:.0f} percent average accuracy. "
            "What would you like to know about your practice?"
        )

    def _answer_weak_poses(self, report: Dict) -> str:
        weak = report.get("weak_poses", [])
        if not weak:
            return "No weak poses flagged yet. Keep practicing and I will personalize this advice."
        parts = [
            f"{p['pose_name']} at {p['avg_accuracy']:.0f} percent"
            for p in weak[:3]
        ]
        return (
            "Based on your history, focus on these poses: "
            + ", ".join(parts)
            + ". Slow controlled holds will help most."
        )

    def _answer_strong_poses(self, report: Dict) -> str:
        strong = report.get("strong_poses", [])
        if not strong:
            return "No standout strong poses yet. Consistent practice will build your strengths."
        parts = [
            f"{p['pose_name']} at {p['avg_accuracy']:.0f} percent"
            for p in strong[:3]
        ]
        return "Your strongest poses are " + ", ".join(parts) + ". Use them as confidence anchors."

    def _answer_mistakes(self, report: Dict) -> str:
        mistakes = report.get("common_mistakes", [])
        if not mistakes:
            return "No recurring corrections in your logs yet. Great sign — keep monitoring form feedback."
        top = mistakes[0]
        extra = ""
        if len(mistakes) > 1:
            extra = f" Another pattern: {mistakes[1]['message'][:80]}."
        return (
            f"Your most common correction is: {top['message']}. "
            f"It appeared {top['count']} times in your sessions.{extra}"
        )

    def _answer_accuracy(self, report: Dict) -> str:
        acc = report["summary"].get("avg_accuracy", 0)
        imp = report.get("improvement", {})
        label = imp.get("label", "Trend data is still building.")
        direction = imp.get("direction", "stable")
        tone = (
            "Nice momentum."
            if direction == "up"
            else "Let's steady your form this week."
            if direction == "down"
            else "Stay consistent."
        )
        return (
            f"Your average accuracy is {acc:.1f} percent. {label} {tone}"
        )

    def _answer_sessions(self, report: Dict) -> str:
        s = report["summary"]
        return (
            f"You have completed {s.get('total_sessions', 0)} sessions. "
            f"Average accuracy {s.get('avg_accuracy', 0):.1f} percent. "
            f"Best hold so far: {s.get('best_hold', 0):.1f} seconds."
        )

    def _answer_recommendations(self, report: Dict) -> str:
        recs = report.get("recommendations", [])
        if recs:
            spoken = ". ".join(recs[:3])
            return f"Here is what I recommend. {spoken}"
        rec_report = self._recommendation_report()
        if rec_report:
            next_pose = rec_report.get("next_pose", {})
            name = next_pose.get("pose_name")
            if name:
                reason = next_pose.get("reason", "based on your recent performance")
                return f"I suggest practicing {name} next. {reason}"
        return "Add a few more sessions so I can tailor practice recommendations."

    def _answer_next_pose(self, report: Dict) -> str:
        rec_report = self._recommendation_report()
        if rec_report:
            next_pose = rec_report.get("next_pose", {})
            name = next_pose.get("pose_name")
            if name:
                return (
                    f"Your next suggested pose is {name}. "
                    f"{next_pose.get('reason', 'It fits your current progress.')}"
                )
        weak = report.get("weak_poses", [])
        if weak:
            return f"Try {weak[0]['pose_name']} next to address your lowest accuracy area."
        return report.get("recommendations", ["Practice Mountain Pose for a solid baseline."])[0]

    def _answer_insights(self, report: Dict) -> str:
        insights = report.get("insights", [])
        if not insights:
            return "No insights yet. Record more practice and ask again."
        return " ".join(insights[:3])

    def _answer_pose_specific(self, lower: str, report: Dict) -> Optional[str]:
        perf = {p["pose_name"].lower(): p for p in report.get("pose_performance", [])}
        for name, data in perf.items():
            if name.lower() in lower or any(
                token in lower for token in name.lower().split() if len(token) > 3
            ):
                status = (
                    "a strong area"
                    if data["avg_accuracy"] >= self._coach.STRONG_ACCURACY_THRESHOLD
                    else "needs focused work"
                    if data["avg_accuracy"] < self._coach.WEAK_ACCURACY_THRESHOLD
                    else "progressing steadily"
                )
                return (
                    f"For {data['pose_name']}, your average accuracy is "
                    f"{data['avg_accuracy']:.1f} percent across "
                    f"{data.get('session_count', 0)} sessions. That is {status}."
                )
        for kw in self.POSE_KEYWORDS:
            if kw in lower:
                match = next(
                    (p for p in report.get("pose_performance", []) if kw in p["pose_name"].lower()),
                    None,
                )
                if match:
                    return (
                        f"For {match['pose_name']}, you average {match['avg_accuracy']:.1f} percent accuracy."
                    )
        return None

    def _answer_general(self, report: Dict, question: str) -> str:
        insights = report.get("insights", [])
        recs = report.get("recommendations", [])
        if insights:
            return f"{insights[0]} {recs[0] if recs else ''}".strip()
        return (
            f"I heard: {question}. "
            "Ask about weak poses, accuracy, mistakes, or what to practice next."
        )


class VoiceCoachSession:
    """
    Runs a full voice turn: listen → answer from coach data → speak.

    Thread-safe callbacks report status to the UI.
    """

    def __init__(
        self,
        manager: ConversationManager,
        on_status: Optional[Callable[[str], None]] = None,
        on_turn_complete: Optional[Callable[[Dict], None]] = None,
    ):
        self.manager = manager
        self.on_status = on_status or (lambda _s: None)
        self.on_turn_complete = on_turn_complete or (lambda _t: None)
        self._thread: Optional[threading.Thread] = None
        self._busy = False

    @property
    def is_busy(self) -> bool:
        return self._busy

    def ask_with_voice(self) -> None:
        """Listen from microphone, answer, and speak (background thread)."""
        if self._busy:
            self.on_status("Voice coach is busy. Please wait.")
            return
        self._thread = threading.Thread(target=self._voice_turn, daemon=True)
        self._thread.start()

    def ask_with_text(self, question: str, speak: bool = True) -> Dict:
        """Process a typed question; optionally speak the answer."""
        self.on_status("Thinking...")
        self.manager.invalidate_cache()
        answer = self.manager.answer(question)
        turn = {"question": question, "answer": answer, "source": "text"}
        if speak:
            try:
                self.manager.tts.speak(answer)
            except TextToSpeechError as exc:
                turn["speech_error"] = str(exc)
        self.on_turn_complete(turn)
        self.on_status("Ready")
        return turn

    def _voice_turn(self) -> None:
        self._busy = True
        turn: Dict = {"source": "voice"}
        try:
            self.on_status("Listening... speak your question.")
            self.manager.invalidate_cache()
            if not self.manager.stt.is_available:
                raise SpeechToTextError(self.manager.stt.unavailable_reason)
            question = self.manager.stt.listen()
            turn["question"] = question
            self.on_status(f"You asked: {question}")
            answer = self.manager.answer(question)
            turn["answer"] = answer
            self.on_status("Speaking response...")
            self.manager.tts.speak(answer)
            self.on_status("Ready")
        except SpeechToTextError as exc:
            turn["error"] = str(exc)
            self.on_status(str(exc))
        except TextToSpeechError as exc:
            turn["error"] = str(exc)
            self.on_status(str(exc))
        except Exception as exc:
            turn["error"] = str(exc)
            self.on_status(f"Voice coach error: {exc}")
        finally:
            self._busy = False
            self.on_turn_complete(turn)

    @property
    def tts(self) -> TextToSpeech:
        return self.manager.tts
