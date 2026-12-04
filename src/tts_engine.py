"""Text-to-Speech (TTS) engine factory with Indian English accent and Hindi prosody."""

from __future__ import annotations

from typing import Any

from livekit.plugins import elevenlabs, openai, sarvam

from config.settings import Settings
from src.language_detector import LanguageCode
from src.logging_config import get_logger

logger = get_logger("tts_engine")

_OPENAI_TTS_INSTRUCTIONS_EN_IN = (
    "Speak in a warm, natural, articulate Indian English accent suitable for an enterprise "
    "solutions specialist. Maintain clear pronunciation, conversational pacing, and friendly prosody."
)

_OPENAI_TTS_INSTRUCTIONS_HI = (
    "Speak in natural, polite, conversational Indian Hindi with clear pronunciation, smooth "
    "prosody, and balanced pacing suitable for an enterprise presale advisor."
)


class TTSEngineFactory:
    """Creates and dynamically switches TTS voices between Indian English and Hindi.

    Note on Indian accent fidelity:
    - ``sarvam`` (``bulbul:v3``) natively targets ``en-IN`` and ``hi-IN`` Indian voices.
    - ``elevenlabs`` supports custom Indian English / Hindi voice IDs configured via env vars.
    - ``openai`` (``gpt-4o-mini-tts``) receives explicit Indian English / Hindi style
      instructions on a best-effort basis; native Indian accent is not guaranteed by OpenAI.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def describe_voice_profile(self, language: LanguageCode) -> dict[str, object]:
        """Return non-sensitive metadata describing the active TTS voice configuration."""
        provider = self.settings.tts_provider
        if provider == "sarvam":
            return {
                "provider": "sarvam",
                "model": self.settings.sarvam_tts_model,
                "speaker": self.settings.sarvam_tts_speaker,
                "locale": "hi-IN" if language == "hi" else "en-IN",
                "native_indian_accent_supported": True,
            }
        if provider == "elevenlabs":
            return {
                "provider": "elevenlabs",
                "model": self.settings.elevenlabs_model,
                "voice_id": (
                    self.settings.elevenlabs_voice_id_hi
                    if language == "hi"
                    else self.settings.elevenlabs_voice_id_en
                ),
                "locale": "hi-IN" if language == "hi" else "en-IN",
                "native_indian_accent_supported": "depends_on_configured_voice_id",
            }
        return {
            "provider": "openai",
            "model": self.settings.openai_tts_model,
            "voice": self.settings.openai_tts_voice,
            "locale": "hi-IN" if language == "hi" else "en-IN",
            "native_indian_accent_supported": False,
            "accent_guidance_mode": "prompt_instructions",
        }

    def create_tts(self, initial_language: LanguageCode = "en") -> Any:
        """Instantiate the configured streaming TTS engine."""
        provider = self.settings.tts_provider

        if provider == "sarvam":
            target_code = "hi-IN" if initial_language == "hi" else "en-IN"
            logger.info(
                "creating_sarvam_tts",
                model=self.settings.sarvam_tts_model,
                speaker=self.settings.sarvam_tts_speaker,
                target_language=target_code,
            )
            return sarvam.TTS(
                target_language_code=target_code,
                model=self.settings.sarvam_tts_model,
                speaker=self.settings.sarvam_tts_speaker,
                pace=1.0,
                enable_preprocessing=True,
                api_key=self.settings.sarvam_api_key or None,
            )

        if provider == "elevenlabs":
            voice_id = (
                self.settings.elevenlabs_voice_id_hi
                if initial_language == "hi"
                else self.settings.elevenlabs_voice_id_en
            )
            logger.info(
                "creating_elevenlabs_tts",
                model=self.settings.elevenlabs_model,
                language=initial_language,
            )
            return elevenlabs.TTS(
                model=self.settings.elevenlabs_model,
                voice_id=voice_id,
                language=initial_language,
                auto_mode=True,
                api_key=self.settings.elevenlabs_api_key or None,
            )

        instructions = (
            _OPENAI_TTS_INSTRUCTIONS_HI
            if initial_language == "hi"
            else _OPENAI_TTS_INSTRUCTIONS_EN_IN
        )
        logger.info(
            "creating_openai_tts",
            model=self.settings.openai_tts_model,
            voice=self.settings.openai_tts_voice,
            language=initial_language,
        )
        return openai.TTS(
            model=self.settings.openai_tts_model,
            voice=self.settings.openai_tts_voice,
            speed=1.0,
            instructions=instructions,
            api_key=self.settings.openai_api_key or None,
            base_url=self.settings.openai_base_url or None,
        )

    def update_tts_language(self, tts_instance: Any, language: LanguageCode) -> None:
        """Update active voice/accent/language on the existing TTS stream without restart."""
        if not hasattr(tts_instance, "update_options"):
            return

        provider = self.settings.tts_provider
        if provider == "sarvam":
            target_code = "hi-IN" if language == "hi" else "en-IN"
            tts_instance.update_options(target_language_code=target_code)
            logger.info("updated_tts_language", provider="sarvam", target_language=target_code)
        elif provider == "elevenlabs":
            voice_id = (
                self.settings.elevenlabs_voice_id_hi
                if language == "hi"
                else self.settings.elevenlabs_voice_id_en
            )
            tts_instance.update_options(voice_id=voice_id, language=language)
            logger.info("updated_tts_language", provider="elevenlabs", language=language)
        else:
            instructions = (
                _OPENAI_TTS_INSTRUCTIONS_HI
                if language == "hi"
                else _OPENAI_TTS_INSTRUCTIONS_EN_IN
            )
            tts_instance.update_options(instructions=instructions)
            logger.info("updated_tts_language", provider="openai", language=language)
