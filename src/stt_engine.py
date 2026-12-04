"""Speech-to-Text (STT) engine factory, bilingual streaming config, and error helpers."""

from __future__ import annotations

from typing import Any

from livekit.plugins import deepgram, openai, sarvam

from config.settings import Settings
from src.language_detector import LanguageCode
from src.logging_config import get_logger

logger = get_logger("stt_engine")


def classify_stt_error(exc: Exception | str) -> tuple[str, str]:
    """Translate raw STT provider errors into human-readable UI messages."""
    raw = str(exc).lower()
    if "401" in raw or "unauthorized" in raw or "invalid api key" in raw:
        return (
            "stt_auth_error",
            "Voice recognition service credentials need attention. Please verify server configuration.",
        )
    if "timeout" in raw or "timed out" in raw:
        return (
            "stt_timeout",
            "Speech recognition timed out briefly. Please speak again when ready.",
        )
    if "rate" in raw or "429" in raw or "quota" in raw:
        return (
            "stt_rate_limit",
            "Voice recognition service is temporarily busy. Retrying automatically...",
        )
    return (
        "stt_transient_error",
        "We had trouble catching that audio clearly. Please try speaking again.",
    )


def is_meaningful_transcript(text: str) -> bool:
    """Filter background noise, filler clicks, or empty transcripts."""
    cleaned = (text or "").strip()
    if len(cleaned) < 2:
        return False
    noise_tokens = {".", "..", "...", "uh", "um", "hmm", "mm", "ah", "[noise]", "[silence]"}
    return cleaned.lower() not in noise_tokens


class STTEngineFactory:
    """Builds and updates streaming STT instances for English and Hindi."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def create_stt(self, language_mode: str = "auto") -> Any:
        """Instantiate configured LiveKit STT plugin with bilingual support."""
        provider = self.settings.stt_provider

        if provider == "deepgram":
            # Deepgram Nova-3 supports multilingual ('multi') English + Hindi streaming
            dg_lang = "multi" if language_mode == "auto" else ("hi" if language_mode == "hi" else "en-IN")
            logger.info("creating_deepgram_stt", model=self.settings.deepgram_model, language=dg_lang)
            return deepgram.STT(
                model=self.settings.deepgram_model,
                language=dg_lang,
                detect_language=True,
                interim_results=True,
                punctuate=True,
                smart_format=True,
                vad_events=True,
                endpointing_ms=250,
                no_delay=True,
                api_key=self.settings.deepgram_api_key or None,
            )

        if provider == "sarvam":
            sarvam_lang = "unknown" if language_mode == "auto" else ("hi-IN" if language_mode == "hi" else "en-IN")
            logger.info("creating_sarvam_stt", model=self.settings.sarvam_stt_model, language=sarvam_lang)
            return sarvam.STT(
                language=sarvam_lang,
                model=self.settings.sarvam_stt_model,
                mode="transcribe",
                high_vad_sensitivity=True,
                api_key=self.settings.sarvam_api_key or None,
            )

        # OpenAI STT fallback
        oa_lang = "hi" if language_mode == "hi" else "en"
        logger.info("creating_openai_stt", language=oa_lang)
        return openai.STT(
            language=oa_lang,
            api_key=self.settings.openai_api_key or None,
        )

    def update_stt_language_hint(self, stt_instance: Any, language_mode: LanguageCode | str) -> None:
        """Dynamically adjust STT language hint if supported without dropping the stream."""
        if self.settings.stt_provider == "deepgram" and hasattr(stt_instance, "update_options"):
            dg_lang = "multi" if language_mode == "auto" else ("hi" if language_mode == "hi" else "en-IN")
            stt_instance.update_options(language=dg_lang)
            logger.info("updated_stt_language_hint", provider="deepgram", language=dg_lang)
