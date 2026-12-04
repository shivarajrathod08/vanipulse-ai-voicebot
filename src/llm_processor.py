"""LLM processor for scenario-aware context conditioning, streaming, and scope safety."""

from __future__ import annotations

from typing import Any

from livekit.plugins import openai

from config.prompts.presale_prompts import build_scenario_system_prompt
from config.settings import Settings
from src.conversation_manager import ConversationState
from src.logging_config import get_logger
from src.scope_validator import ScopeCheckResult, ScopeValidator

logger = get_logger("llm_processor")


class LLMProcessor:
    """Manages LLM client instantiation, prompt conditioning, and scope enforcement."""

    def __init__(self, settings: Settings, scope_validator: ScopeValidator | None = None) -> None:
        self.settings = settings
        self.scope_validator = scope_validator or ScopeValidator(scenario=settings.active_scenario)

    def create_llm(self) -> Any:
        """Create configured streaming LLM instance with controlled temperature and tokens."""
        logger.info(
            "creating_openai_llm",
            model=self.settings.openai_model,
            temperature=self.settings.llm_temperature,
            max_tokens=self.settings.llm_max_tokens,
        )
        return openai.LLM(
            model=self.settings.openai_model,
            temperature=self.settings.llm_temperature,
            max_completion_tokens=self.settings.llm_max_tokens,
            api_key=self.settings.openai_api_key or None,
            base_url=self.settings.openai_base_url or None,
        )

    def build_system_instructions(self, state: ConversationState) -> str:
        """Build up-to-date system instructions reflecting preserved conversation state."""
        return build_scenario_system_prompt(
            scenario=state.scenario,
            current_language=state.current_language,
            entities_extracted=state.entities_extracted,
            user_intent=state.user_intent,
            turn_count=state.turn_count,
            sales_email=self.settings.sales_contact_email,
            sales_phone=self.settings.sales_contact_phone,
            booking_url=self.settings.calendar_booking_url,
        )

    def check_user_scope(
        self, user_text: str, language: str, scenario: str | None = None
    ) -> ScopeCheckResult:
        """Validate incoming user turn against active scenario boundaries."""
        return self.scope_validator.validate_user_input(
            user_text, language=language, scenario=scenario
        )

    def sanitize_assistant_response(
        self, response_text: str, language: str, scenario: str | None = None
    ) -> tuple[str, ScopeCheckResult]:
        """Validate LLM output before TTS and substitute polite redirect if needed."""
        check = self.scope_validator.validate_agent_response(
            response_text, language=language, scenario=scenario
        )
        if not check.allowed:
            logger.warning(
                "llm_output_scope_blocked",
                category=check.category,
                reason=check.reason,
                language=language,
                scenario=scenario or self.scope_validator.scenario,
            )
            return check.redirect_for_language(language), check
        return response_text, check
