"""Application settings and environment variable validation."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class ConfigurationError(RuntimeError):
    """Raised when required environment variables or credentials are invalid or missing."""


class Settings(BaseSettings):
    """Validated runtime configuration loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application Mode & Server
    app_name: str = Field(default="VaniPulse AI", alias="APP_NAME")
    app_env: Literal["development", "staging", "production"] = Field(
        default="development", alias="APP_ENV"
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(
        default="INFO", alias="LOG_LEVEL"
    )
    backend_host: str = Field(default="0.0.0.0", alias="BACKEND_HOST")
    backend_port: int = Field(default=8000, ge=1, le=65535, alias="BACKEND_PORT")
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        alias="CORS_ORIGINS",
    )
    frontend_url: str = Field(default="http://localhost:5173", alias="FRONTEND_URL")

    # LiveKit Configuration
    livekit_url: str = Field(default="", alias="LIVEKIT_URL")
    livekit_api_key: str = Field(default="", alias="LIVEKIT_API_KEY")
    livekit_api_secret: str = Field(default="", alias="LIVEKIT_API_SECRET")
    livekit_agent_name: str = Field(
        default="vanipulse-presale-agent", alias="LIVEKIT_AGENT_NAME"
    )

    # Voice Providers
    stt_provider: Literal["deepgram", "sarvam", "openai"] = Field(
        default="deepgram", alias="STT_PROVIDER"
    )
    llm_provider: Literal["openai"] = Field(default="openai", alias="LLM_PROVIDER")
    tts_provider: Literal["openai", "elevenlabs", "sarvam"] = Field(
        default="openai", alias="TTS_PROVIDER"
    )

    # Provider Credentials & Models
    deepgram_api_key: str = Field(default="", alias="DEEPGRAM_API_KEY")
    deepgram_model: str = Field(default="nova-3", alias="DEEPGRAM_MODEL")

    sarvam_api_key: str = Field(default="", alias="SARVAM_API_KEY")
    sarvam_stt_model: str = Field(default="saaras:v4", alias="SARVAM_STT_MODEL")
    sarvam_tts_model: str = Field(default="bulbul:v3", alias="SARVAM_TTS_MODEL")
    sarvam_tts_speaker: str = Field(default="anushka", alias="SARVAM_TTS_SPEAKER")

    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_base_url: str = Field(default="", alias="OPENAI_BASE_URL")
    openai_model: str = Field(default="gpt-4o-mini", alias="OPENAI_MODEL")
    llm_temperature: float = Field(default=0.4, ge=0.0, le=1.2, alias="LLM_TEMPERATURE")
    llm_max_tokens: int = Field(default=260, ge=64, le=1024, alias="LLM_MAX_TOKENS")

    openai_tts_model: str = Field(default="gpt-4o-mini-tts", alias="OPENAI_TTS_MODEL")
    openai_tts_voice: str = Field(default="coral", alias="OPENAI_TTS_VOICE")

    elevenlabs_api_key: str = Field(default="", alias="ELEVENLABS_API_KEY")
    elevenlabs_model: str = Field(default="eleven_flash_v2_5", alias="ELEVENLABS_MODEL")
    elevenlabs_voice_id_en: str = Field(
        default="21m00Tcm4TlvDq8ikWAM", alias="ELEVENLABS_VOICE_ID_EN"
    )
    elevenlabs_voice_id_hi: str = Field(
        default="pNInz6obpgDQGcFmaJgB", alias="ELEVENLABS_VOICE_ID_HI"
    )

    # Scenario & Conversation Behavior
    active_scenario: str = Field(default="presale", alias="ACTIVE_SCENARIO")
    default_language: Literal["en", "hi"] = Field(default="en", alias="DEFAULT_LANGUAGE")
    no_speech_timeout_sec: float = Field(
        default=12.0, ge=3.0, le=60.0, alias="NO_SPEECH_TIMEOUT_SEC"
    )
    max_history_turns: int = Field(default=24, ge=4, le=100, alias="MAX_HISTORY_TURNS")
    enable_turn_detector: bool = Field(default=True, alias="ENABLE_TURN_DETECTOR")

    # Approved Presale Contact Info
    sales_contact_email: str = Field(
        default="sales@vanipulse.ai", alias="SALES_CONTACT_EMAIL"
    )
    sales_contact_phone: str = Field(
        default="+91-80-4568-9000", alias="SALES_CONTACT_PHONE"
    )
    calendar_booking_url: str = Field(
        default="https://cal.vanipulse.ai/presale-discovery",
        alias="CALENDAR_BOOKING_URL",
    )

    # Persistence / Logging Paths
    log_dir: Path = Field(default=Path("logs"), alias="LOG_DIR")

    @field_validator("cors_origins")
    @classmethod
    def _strip_cors(cls, value: str) -> str:
        return ",".join(item.strip() for item in value.split(",") if item.strip())

    @property
    def cors_origin_list(self) -> list[str]:
        """Return parsed CORS origins."""
        if not self.cors_origins:
            return []
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        """Whether application is running in production mode."""
        return self.app_env == "production"

    def missing_livekit_credentials(self) -> list[str]:
        """Return missing LiveKit credential keys without exposing values."""
        missing: list[str] = []
        if not self.livekit_url.strip():
            missing.append("LIVEKIT_URL")
        if not self.livekit_api_key.strip():
            missing.append("LIVEKIT_API_KEY")
        if not self.livekit_api_secret.strip():
            missing.append("LIVEKIT_API_SECRET")
        return missing

    def missing_provider_credentials(self) -> list[str]:
        """Return missing STT/LLM/TTS provider API keys based on active providers."""
        missing: list[str] = []
        if self.stt_provider == "deepgram" and not self.deepgram_api_key.strip():
            missing.append("DEEPGRAM_API_KEY")
        elif self.stt_provider == "sarvam" and not self.sarvam_api_key.strip():
            missing.append("SARVAM_API_KEY")
        elif self.stt_provider == "openai" and not self.openai_api_key.strip():
            missing.append("OPENAI_API_KEY")

        if self.llm_provider == "openai" and not self.openai_api_key.strip():
            if "OPENAI_API_KEY" not in missing:
                missing.append("OPENAI_API_KEY")

        if self.tts_provider == "openai" and not self.openai_api_key.strip():
            if "OPENAI_API_KEY" not in missing:
                missing.append("OPENAI_API_KEY")
        elif self.tts_provider == "elevenlabs" and not self.elevenlabs_api_key.strip():
            missing.append("ELEVENLABS_API_KEY")
        elif self.tts_provider == "sarvam" and not self.sarvam_api_key.strip():
            if "SARVAM_API_KEY" not in missing:
                missing.append("SARVAM_API_KEY")
        return missing

    def validate_required_credentials(self, require_voice_providers: bool = True) -> None:
        """Validate required configuration and raise an actionable error if incomplete."""
        missing = self.missing_livekit_credentials()
        if require_voice_providers:
            missing.extend(self.missing_provider_credentials())

        if missing:
            unique_missing = sorted(set(missing))
            raise ConfigurationError(
                "Missing required configuration environment variables: "
                f"{', '.join(unique_missing)}. "
                "Copy .env.example to .env and populate all required credentials."
            )

        if self.is_production:
            if not self.livekit_url.startswith(("wss://", "https://")):
                raise ConfigurationError(
                    "Production LIVEKIT_URL must use wss:// (secure WebRTC signaling)."
                )
            for origin in self.cors_origin_list:
                if "localhost" in origin or "127.0.0.1" in origin:
                    raise ConfigurationError(
                        f"Production CORS_ORIGINS must not contain development origin '{origin}'."
                    )

    def safe_public_summary(self) -> dict[str, object]:
        """Return non-sensitive configuration metadata safe for health endpoints."""
        return {
            "app_name": self.app_name,
            "app_env": self.app_env,
            "scenario": self.active_scenario,
            "providers": {
                "stt": self.stt_provider,
                "llm": self.llm_provider,
                "tts": self.tts_provider,
            },
            "livekit_configured": len(self.missing_livekit_credentials()) == 0,
            "voice_providers_configured": len(self.missing_provider_credentials()) == 0,
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
