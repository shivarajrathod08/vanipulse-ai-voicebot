"""Fast bilingual English/Hindi language detection and switch-intent detector."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Literal

LanguageCode = Literal["en", "hi"]

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_LATIN_WORD_RE = re.compile(r"[a-zA-Z']+")

# Common Hindi / Hinglish lexical markers (function words, pronouns, verbs, question particles)
_HINDI_ROMAN_MARKERS: frozenset[str] = frozenset(
    {
        "kya",
        "kaise",
        "kaisa",
        "kaisi",
        "kitna",
        "kitni",
        "kitne",
        "kaun",
        "kahan",
        "kab",
        "kyun",
        "kyunki",
        "mujhe",
        "hum",
        "humara",
        "humari",
        "hamara",
        "hamari",
        "hamare",
        "aap",
        "aapka",
        "aapki",
        "aapke",
        "mera",
        "meri",
        "mere",
        "main",
        "mein",
        "hai",
        "hain",
        "hoon",
        "hun",
        "tha",
        "thi",
        "the",
        "nahi",
        "nahin",
        "mat",
        "chahiye",
        "chahte",
        "batao",
        "bataiye",
        "bataye",
        "samjhao",
        "samjhaiye",
        "baat",
        "karna",
        "karni",
        "karo",
        "kijiye",
        "sakte",
        "sakta",
        "sakti",
        "theek",
        "thik",
        "acha",
        "accha",
        "ji",
        "namaste",
        "dhanyavaad",
        "shukriya",
        "kripya",
        "lekin",
        "aur",
        "ya",
        "par",
        "se",
        "ko",
        "ka",
        "ki",
        "ke",
        "liye",
        "bhi",
        "abhi",
        "yahan",
        "wahan",
        "bilkul",
        "zaroor",
        "madad",
        "samasya",
        "jankari",
        "jaankari",
        "hindi",
        "angrezi",
    }
)

_SWITCH_TO_HINDI_PATTERNS = [
    re.compile(r"\b(speak|talk|switch|continue|reply|respond|change)\b.{0,20}\bhindi\b", re.I),
    re.compile(r"\bhindi\s+(mein|me|main|please|में|मे)\b", re.I),
    re.compile(r"(हिंदी|हिन्दी|hindi)\s*(में|मे)", re.I),
    re.compile(r"\b(in\s+hindi)\b", re.I),
]

_SWITCH_TO_ENGLISH_PATTERNS = [
    re.compile(r"\b(speak|talk|switch|continue|reply|respond|change)\b.{0,20}\benglish\b", re.I),
    re.compile(r"\benglish\s+(mein|me|main|please)\b", re.I),
    re.compile(r"(अंग्रेज़ी|अंग्रेजी|इंग्लिश|english)\s*(में|मे)", re.I),
    re.compile(r"\b(in\s+english)\b", re.I),
    re.compile(r"back\s+to\s+english", re.I),
]


@dataclass(frozen=True)
class LanguageDetectionResult:
    """Outcome of bilingual language detection."""

    language: LanguageCode
    confidence: float
    source: str
    explicit_switch_requested: bool
    reason: str
    latency_ms: float


def normalize_stt_language(stt_language: str | None) -> LanguageCode | None:
    """Normalize provider-reported language codes (e.g. 'hi-IN', 'en-IN') to 'en' or 'hi'."""
    if not stt_language:
        return None
    normalized = stt_language.strip().lower()
    if normalized.startswith("hi"):
        return "hi"
    if normalized.startswith("en"):
        return "en"
    return None


class BilingualLanguageDetector:
    """Detects English vs Hindi (Devanagari, Hinglish, and STT signals) in <100ms."""

    def detect(
        self,
        text: str,
        *,
        current_language: LanguageCode = "en",
        stt_language: str | None = None,
    ) -> LanguageDetectionResult:
        """Detect active utterance language and explicit switch directives."""
        started = time.perf_counter()
        cleaned = (text or "").strip()
        stt_lang = normalize_stt_language(stt_language)

        if not cleaned:
            elapsed = (time.perf_counter() - started) * 1000
            return LanguageDetectionResult(
                language=stt_lang or current_language,
                confidence=0.5 if stt_lang else 0.0,
                source="stt_fallback" if stt_lang else "prior_state",
                explicit_switch_requested=False,
                reason="empty_transcript",
                latency_ms=round(elapsed, 3),
            )

        # 1. Explicit language switch directives take highest precedence
        for pattern in _SWITCH_TO_HINDI_PATTERNS:
            if pattern.search(cleaned):
                elapsed = (time.perf_counter() - started) * 1000
                return LanguageDetectionResult(
                    language="hi",
                    confidence=0.99,
                    source="explicit_command",
                    explicit_switch_requested=True,
                    reason="explicit_switch_to_hindi",
                    latency_ms=round(elapsed, 3),
                )

        for pattern in _SWITCH_TO_ENGLISH_PATTERNS:
            if pattern.search(cleaned):
                elapsed = (time.perf_counter() - started) * 1000
                return LanguageDetectionResult(
                    language="en",
                    confidence=0.99,
                    source="explicit_command",
                    explicit_switch_requested=True,
                    reason="explicit_switch_to_english",
                    latency_ms=round(elapsed, 3),
                )

        # 2. Devanagari character density check
        devanagari_chars = len(_DEVANAGARI_RE.findall(cleaned))
        alpha_chars = sum(1 for ch in cleaned if ch.isalpha())
        if devanagari_chars >= 2 or (alpha_chars > 0 and devanagari_chars / alpha_chars >= 0.25):
            confidence = min(0.99, 0.85 + 0.14 * (devanagari_chars / max(alpha_chars, 1)))
            elapsed = (time.perf_counter() - started) * 1000
            return LanguageDetectionResult(
                language="hi",
                confidence=round(confidence, 3),
                source="script_devanagari",
                explicit_switch_requested=False,
                reason="devanagari_script_detected",
                latency_ms=round(elapsed, 3),
            )

        # 3. Romanized Hindi (Hinglish) lexical marker scoring
        tokens = [tok.lower() for tok in _LATIN_WORD_RE.findall(cleaned)]
        if tokens:
            hindi_hits = sum(1 for tok in tokens if tok in _HINDI_ROMAN_MARKERS)
            ratio = hindi_hits / len(tokens)
            if hindi_hits >= 2 and ratio >= 0.28:
                confidence = min(0.95, 0.72 + ratio * 0.25)
                elapsed = (time.perf_counter() - started) * 1000
                return LanguageDetectionResult(
                    language="hi",
                    confidence=round(confidence, 3),
                    source="hinglish_lexical",
                    explicit_switch_requested=False,
                    reason=f"hinglish_markers_{hindi_hits}_of_{len(tokens)}",
                    latency_ms=round(elapsed, 3),
                )

        # 4. Fuse STT language signal when Latin script is ambiguous or clear English
        if stt_lang == "hi" and len(tokens) <= 2:
            elapsed = (time.perf_counter() - started) * 1000
            return LanguageDetectionResult(
                language="hi",
                confidence=0.80,
                source="stt_signal",
                explicit_switch_requested=False,
                reason="stt_reported_hindi",
                latency_ms=round(elapsed, 3),
            )

        if tokens:
            # Clear English text
            conf = 0.94 if stt_lang == "en" else 0.88
            elapsed = (time.perf_counter() - started) * 1000
            return LanguageDetectionResult(
                language="en",
                confidence=conf,
                source="latin_and_stt" if stt_lang == "en" else "latin_lexical",
                explicit_switch_requested=False,
                reason="english_utterance",
                latency_ms=round(elapsed, 3),
            )

        elapsed = (time.perf_counter() - started) * 1000
        return LanguageDetectionResult(
            language=stt_lang or current_language,
            confidence=0.6,
            source="prior_state",
            explicit_switch_requested=False,
            reason="fallback_to_current_language",
            latency_ms=round(elapsed, 3),
        )
