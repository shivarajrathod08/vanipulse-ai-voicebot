"""FastAPI control-plane API for LiveKit token issuance, health checks, and analytics."""

from __future__ import annotations

from typing import Literal

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from config.prompts import normalize_scenario_id
from config.settings import ConfigurationError, Settings, get_settings
from src.conversation_manager import ConversationManager
from src.language_detector import BilingualLanguageDetector, LanguageCode
from src.livekit_manager import LiveKitTokenService
from src.logging_config import ConversationAuditLogger, configure_logging, get_logger
from src.scope_validator import ScopeValidator

logger = get_logger("api")


class TokenRequest(BaseModel):
    """Validated payload for creating a LiveKit voice session token."""

    participant_name: str = Field(default="Prospect", min_length=1, max_length=64)
    preferred_language: Literal["en", "hi"] = Field(default="en")
    scenario: Literal["presale", "sales", "marketing"] | None = Field(default=None)


class LanguageUpdateRequest(BaseModel):
    """Payload to update active session language server-side."""

    language: LanguageCode
    mode: Literal["auto", "en", "hi"] = Field(default="auto")


def create_app(
    settings: Settings | None = None,
    conversation_manager: ConversationManager | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application."""
    cfg = settings or get_settings()
    configure_logging(log_level=cfg.log_level, json_logs=cfg.is_production)

    audit_logger = ConversationAuditLogger(cfg.log_dir)
    manager = conversation_manager or ConversationManager(
        audit_logger=audit_logger,
        max_history_turns=cfg.max_history_turns,
    )
    token_service = LiveKitTokenService(cfg)
    detector = BilingualLanguageDetector()
    scope_validator = ScopeValidator()

    app = FastAPI(
        title=f"{cfg.app_name} API",
        version="1.0.0",
        docs_url="/docs" if not cfg.is_production else None,
        redoc_url=None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    app.state.settings = cfg
    app.state.conversation_manager = manager
    app.state.language_detector = detector
    app.state.scope_validator = scope_validator

    @app.exception_handler(Exception)
    async def _unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.error("unhandled_api_exception", error_type=type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "internal_server_error",
                "message": "Unable to complete your request right now. Please try again shortly.",
            },
        )

    @app.get("/health", tags=["Health"])
    async def health() -> dict[str, object]:
        """Service health and non-sensitive readiness summary."""
        return {
            "status": "healthy",
            "service": "vanipulse-api",
            **cfg.safe_public_summary(),
        }

    @app.post("/api/session/token", tags=["Session"])
    async def create_session_token(payload: TokenRequest) -> dict[str, str]:
        """Issue a scoped LiveKit room token and initialize conversation state."""
        try:
            cfg.validate_required_credentials(require_voice_providers=False)
        except ConfigurationError as exc:
            logger.warning("token_rejected_missing_livekit_config", reason=str(exc))
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "error": "livekit_not_configured",
                    "message": (
                        "Voice server credentials are not configured yet. "
                        "Please verify LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET."
                    ),
                },
            ) from exc

        selected_scenario = normalize_scenario_id(payload.scenario or cfg.active_scenario)
        token_info = token_service.create_session_token(
            participant_name=payload.participant_name.strip(),
            preferred_language=payload.preferred_language,
            scenario=selected_scenario,
        )
        manager.create_session(
            room_name=token_info["room_name"],
            conversation_id=token_info["conversation_id"],
            scenario=selected_scenario,
            initial_language=payload.preferred_language,
        )
        return token_info

    @app.get("/api/session/{conversation_id}", tags=["Session"])
    async def get_session_details(conversation_id: str) -> dict[str, object]:
        """Return live conversation state, history, entities, and measured analytics."""
        state = manager.get_session(conversation_id)
        if not state:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "session_not_found", "message": "Conversation session not found."},
            )
        return state.to_public_dict()

    @app.post("/api/session/{conversation_id}/language", tags=["Session"])
    async def update_session_language(
        conversation_id: str,
        payload: LanguageUpdateRequest,
    ) -> dict[str, object]:
        """Update active language server-side while preserving conversation memory."""
        state = manager.get_session(conversation_id)
        if not state:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "session_not_found", "message": "Conversation session not found."},
            )
        switched = manager.switch_language(
            conversation_id,
            payload.language,
            trigger="api_language_override",
            confidence=1.0,
            manual_mode=payload.mode,
        )
        return {
            "conversation_id": conversation_id,
            "switched": switched,
            "state": state.to_public_dict(),
        }

    @app.post("/api/session/{conversation_id}/end", tags=["Session"])
    async def end_session(conversation_id: str) -> dict[str, object]:
        """Finalize session duration and return final analytics."""
        state = manager.end_session(conversation_id)
        if not state:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "session_not_found", "message": "Conversation session not found."},
            )
        return state.to_public_dict()

    @app.get("/api/analytics/summary", tags=["Analytics"])
    async def analytics_summary() -> dict[str, object]:
        """Return genuine aggregate analytics across tracked sessions."""
        return manager.analytics_summary()

    return app


app = create_app()
