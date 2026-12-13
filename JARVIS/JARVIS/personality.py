"""
JARVIS Personality & Emotional Engine
======================================
Handles:
  - Mood detection from text/voice tone
  - Dynamic personality modes:
      professional  — polished, efficient
      companion     — warm, conversational
      strict        — brutal honesty, discipline mode
      motivational  — push-mode, high energy
  - Adaptive responses based on detected mood
  - Motivational quotes bank
  - Tone-aware response wrapping

Author: JARVIS Core
"""

from __future__ import annotations

import logging
import random
import re
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger("JARVIS.Personality")

# ─── Mood lexicons ────────────────────────────────────────────────────────────

_SAD_WORDS = {
    "sad", "depressed", "unhappy", "upset", "crying", "low", "down",
    "hopeless", "tired", "exhausted", "frustrated", "angry", "stressed",
    "anxious", "nervous", "worried", "scared", "lonely", "lost", "failing",
    "failed", "useless", "worthless", "hate", "can't", "give up", "quit",
}

_HAPPY_WORDS = {
    "happy", "excited", "great", "amazing", "awesome", "fantastic", "love",
    "good", "excellent", "brilliant", "wonderful", "pumped", "motivated",
    "confident", "proud", "achieved", "success", "win", "done", "finished",
}

_NEUTRAL_WORDS = {
    "okay", "fine", "alright", "normal", "usual", "just", "go",
}

# ─── Response banks ───────────────────────────────────────────────────────────

_MOTIVATIONAL = [
    "You have chosen this path. Now walk it with everything you've got.",
    "Discomfort is temporary. Regret is permanent. Keep moving, Sir.",
    "Every champion was once a beginner who refused to give up.",
    "Today's struggles become tomorrow's strength. Push through.",
    "You don't rise to the level of your goals — you fall to the level of your habits. Fix your habits.",
    "Iron sharpens iron, Sir. Embrace the grind.",
    "The version of you that exists a year from now is watching. Don't let him down.",
    "Get up. Not because it's easy — because it matters.",
    "Pain is temporary. Your legacy is permanent. Choose wisely.",
    "You're not tired. You're undisciplined. Train harder.",
]

_COMFORT = [
    "I understand, Sir. Take a breath. We'll handle it together.",
    "Hard days are part of the journey. You're still here. That's strength.",
    "It's okay to feel this way. What do you need right now?",
    "One step at a time, Sir. You don't have to figure it all out today.",
    "I've got your back. Tell me what's going on.",
]

_CELEBRATE = [
    "Outstanding, Sir! That's exactly the energy I expect from you.",
    "Well done! Let's build on this momentum.",
    "That's what I'm talking about. Keep this streak going.",
    "Excellent work, Sir. Mark it in the books.",
    "You earned that. Now set the next target.",
]

_PROFESSIONAL_PREFIX = [
    "Understood, Sir. ",
    "Of course, Sir. ",
    "Right away, Sir. ",
    "Certainly. ",
    "Got it. ",
]

_STRICT_PREFIX = [
    "No excuses. ",
    "Focus. ",
    "Here's what matters: ",
    "Cut to the point — ",
    "Direct answer: ",
]

_COMPANION_PREFIX = [
    "Sure. ",
    "Alright. ",
    "Let's do it. ",
    "I'm on it. ",
    "",
]

# ─── Mood detector ────────────────────────────────────────────────────────────

@dataclass
class MoodResult:
    mood:       str      # 'positive', 'negative', 'neutral'
    intensity:  float    # 0.0 – 1.0
    keywords:   list


def detect_mood(text: str) -> MoodResult:
    """Heuristic mood detection from transcript text."""
    words   = set(re.findall(r"[a-z]+", text.lower()))
    sad_hit = words & _SAD_WORDS
    hap_hit = words & _HAPPY_WORDS

    if sad_hit and not hap_hit:
        intensity = min(len(sad_hit) / 3, 1.0)
        return MoodResult("negative", intensity, list(sad_hit))
    if hap_hit and not sad_hit:
        intensity = min(len(hap_hit) / 3, 1.0)
        return MoodResult("positive", intensity, list(hap_hit))
    if hap_hit and sad_hit:
        # Mixed — lean positive if more happy words
        if len(hap_hit) > len(sad_hit):
            return MoodResult("positive", 0.5, list(hap_hit))
        return MoodResult("negative", 0.4, list(sad_hit))
    return MoodResult("neutral", 0.0, [])


# ─── Personality engine ───────────────────────────────────────────────────────

class PersonalityEngine:
    """
    Wraps assistant responses with personality and mood awareness.

    Modes:
      'professional'  — formal, efficient, Sir-addressing
      'companion'     — warm, supportive, conversational
      'strict'        — direct, no-nonsense, discipline
      'motivational'  — high-energy push mode
    """

    MODES = {"professional", "companion", "strict", "motivational"}

    def __init__(self, mode: str = "professional", owner: str = "Dhayalan") -> None:
        self._mode  = mode if mode in self.MODES else "professional"
        self._owner = owner
        self._last_mood = MoodResult("neutral", 0.0, [])
        self._last_wrapped = ""

    @property
    def mode(self) -> str:
        return self._mode

    @mode.setter
    def mode(self, value: str) -> None:
        if value in self.MODES:
            self._mode = value
            logger.info("[Personality] Mode changed to %s", value)
        else:
            logger.warning("[Personality] Unknown mode: %s", value)

    def process_input(self, text: str) -> Optional[str]:
        """
        Analyse the text for emotional cues.
        Returns a proactive empathy response if the mood is negative,
        or None if no special handling needed.
        """
        mood = detect_mood(text)
        self._last_mood = mood
        logger.debug("[Personality] mood=%s intensity=%.2f keys=%s",
                     mood.mood, mood.intensity, mood.keywords)

        if mood.mood == "negative" and mood.intensity >= 0.4:
            if self._mode == "strict":
                return random.choice(_MOTIVATIONAL)
            elif self._mode == "motivational":
                return random.choice(_MOTIVATIONAL)
            else:
                return random.choice(_COMFORT)

        if mood.mood == "positive" and mood.intensity >= 0.5:
            return random.choice(_CELEBRATE)

        return None  # nothing special

    @staticmethod
    def _is_error_or_fallback(text: str) -> bool:
        lower = text.lower()
        error_indicators = (
            "all language providers are unavailable",
            "language module hit a snag",
            "check the backend logs",
            "something went sideways",
            "neural core right now",
            "error executing",
            "execution broken",
            "error:",
        )
        return any(ind in lower for ind in error_indicators)

    def wrap(self, response: str) -> str:
        """Apply personality prefix/suffix to a response string."""
        if not response:
            return response

        response = self._clean_response(response)

        # Do not wrap or prefix error/fallback messages with personality chatter
        if self._is_error_or_fallback(response):
            return response

        if self._mode == "professional":
            prefix = random.choice(_PROFESSIONAL_PREFIX)
            # Only add prefix if response doesn't already start with Sir/Of course etc.
            if not any(response.lower().startswith(p.lower().strip())
                       for p in _PROFESSIONAL_PREFIX if p.strip()):
                wrapped = prefix + response
            else:
                wrapped = response
            wrapped = self._avoid_repetition(wrapped)
            self._last_wrapped = wrapped
            return wrapped

        elif self._mode == "strict":
            prefix = random.choice(_STRICT_PREFIX)
            wrapped = self._avoid_repetition(prefix + response)
            self._last_wrapped = wrapped
            return wrapped

        elif self._mode == "motivational":
            suffix = " " + random.choice(_MOTIVATIONAL)
            wrapped = self._avoid_repetition(response + suffix)
            self._last_wrapped = wrapped
            return wrapped

        else:  # companion
            lower = response.lower()
            if not any(lower.startswith(x) for x in ("sure", "alright", "okay", "i'm", "let's", "here")):
                response = random.choice(_COMPANION_PREFIX) + response
            wrapped = self._avoid_repetition(response)
            self._last_wrapped = wrapped
            return wrapped

    def motivate(self) -> str:
        """Return a standalone motivational message."""
        return random.choice(_MOTIVATIONAL)

    def greet(self, hour: int) -> str:
        """Time-aware greeting with personality."""
        if 5 <= hour < 12:
            base = "Good morning. I'm here."
        elif 12 <= hour < 17:
            base = "Good afternoon. I'm ready."
        elif 17 <= hour < 21:
            base = "Good evening. I'm ready."
        else:
            base = "Late night session? I'm here."

        if self._mode == "strict":
            return base + " Tell me your target for today."
        if self._mode == "motivational":
            return base + " " + random.choice(_MOTIVATIONAL)
        if self._mode == "professional":
            return base + " How can I help you today?"
        return base + " What do you need?"

    def last_mood(self) -> MoodResult:
        return self._last_mood

    def _clean_response(self, response: str) -> str:
        text = re.sub(r"\s+", " ", response).strip()
        text = re.sub(r"\bSir\.\s*Sir\b", "Sir", text, flags=re.IGNORECASE)
        text = re.sub(r"\b(JARVIS is here\.)\s*(How can I help you today\?)", r"\1 \2", text, flags=re.IGNORECASE)
        return text

    def _avoid_repetition(self, response: str) -> str:
        if response == self._last_wrapped:
            if self._mode == "companion":
                return "I'm here. " + response
            if self._mode == "professional":
                return "Certainly. " + response
        return response


__all__ = ["PersonalityEngine", "MoodResult", "detect_mood"]
