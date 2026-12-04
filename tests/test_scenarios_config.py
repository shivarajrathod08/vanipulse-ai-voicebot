"""Tests for multi-scenario configs, prompts, Indian TTS profiles, mixed-language, and audit logs."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

from config.prompts import (
    build_scenario_system_prompt,
    get_greeting_text,
    load_scenario_config,
)
from config.settings import Settings
from src.api import create_app
from src.conversation_manager import ConversationManager
from src.language_detector import BilingualLanguageDetector
from src.logging_config import ConversationAuditLogger
from src.scope_validator import ScopeValidator
from src.tts_engine import TTSEngineFactory


def test_all_three_scenario_configs_exist_and_are_distinct():
    presale = load_scenario_config("presale")
    sales = load_scenario_config("sales")
    marketing = load_scenario_config("marketing")

    assert presale["scenario_id"] == "presale"
    assert sales["scenario_id"] == "sales"
    assert marketing["scenario_id"] == "marketing"

    # Ensure genuinely distinct roles, objectives, and greetings
    roles = {
        presale["role_and_responsibilities"]["title"],
        sales["role_and_responsibilities"]["title"],
        marketing["role_and_responsibilities"]["title"],
    }
    assert len(roles) == 3

    for cfg in (presale, sales, marketing):
        assert "en" in cfg["supported_languages"]
        assert "hi" in cfg["supported_languages"]
        assert cfg["language_settings"]["voice_profiles"]["en"]["locale"] == "en-IN"
        assert cfg["language_settings"]["voice_profiles"]["hi"]["locale"] == "hi-IN"
        assert len(cfg["business_objectives"]) >= 3
        assert len(cfg["conversation_flow"]) >= 3
        assert len(cfg["example_interactions"]) >= 2


def test_distinct_system_prompts_and_greetings_across_scenarios():
    prompts = {}
    greetings = {}
    for scenario in ("presale", "sales", "marketing"):
        prompts[scenario] = build_scenario_system_prompt(
            scenario=scenario,
            current_language="hi",
            entities_extracted={"industry": "Fintech", "company_size": "120 team members"},
            user_intent="product_capabilities",
            turn_count=3,
            sales_email="sales@vanipulse.ai",
            sales_phone="+91-80-4568-9000",
            booking_url="https://cal.vanipulse.ai/presale-discovery",
        )
        greetings[scenario] = get_greeting_text("en", scenario=scenario)
        assert "Fintech" in prompts[scenario]
        assert "120 team members" in prompts[scenario]

    assert len(set(prompts.values())) == 3
    assert len(set(greetings.values())) == 3


def test_sales_and_marketing_scope_validation_rules():
    sales_validator = ScopeValidator(scenario="sales")
    # Qualitative packaging tier comparison is allowed in Sales
    packaging = sales_validator.validate_user_input(
        "Can you compare your Growth and Enterprise packaging tiers?", language="en"
    )
    assert packaging.allowed is True

    # Unauthorized discount and credit-card order closing are blocked in Sales
    discount = sales_validator.validate_user_input("Give me a 30% discount today.", language="en")
    assert discount.allowed is False
    assert discount.category == "discount"
    assert "Account Executive" in discount.redirect_for_language("en")

    order = sales_validator.validate_user_input("Take my credit card and place an order now.", language="en")
    assert order.allowed is False
    assert order.category == "order_closing"

    marketing_validator = ScopeValidator(scenario="marketing")
    pricing = marketing_validator.validate_user_input("How much does it cost?", language="en")
    assert pricing.allowed is False
    assert pricing.category == "pricing"
    assert "marketing concierge" in pricing.redirect_for_language("en").lower()


def test_mixed_language_input_detection():
    detector = BilingualLanguageDetector()
    # Mixed Hinglish + English business utterance
    mixed = detector.detect(
        "Humein apne support team ke liye voice bot chahiye, kya aap bata sakte hain?",
        current_language="en",
    )
    assert mixed.language == "hi"
    assert mixed.latency_ms < 100.0

    # Mixed Devanagari + English explicit switch
    mixed_en = detector.detect("Please switch back to English मुझे रिपोर्ट चाहिए", current_language="hi")
    assert mixed_en.language == "en"
    assert mixed_en.explicit_switch_requested is True


def test_tts_indian_voice_profiles_truthfulness():
    sarvam_cfg = Settings(_env_file=None, TTS_PROVIDER="sarvam", SARVAM_API_KEY="sarvam-test")
    sarvam_profile = TTSEngineFactory(sarvam_cfg).describe_voice_profile("en")
    assert sarvam_profile["locale"] == "en-IN"
    assert sarvam_profile["native_indian_accent_supported"] is True

    openai_cfg = Settings(_env_file=None, TTS_PROVIDER="openai", OPENAI_API_KEY="sk-test")
    openai_profile = TTSEngineFactory(openai_cfg).describe_voice_profile("en")
    assert openai_profile["locale"] == "en-IN"
    assert openai_profile["native_indian_accent_supported"] is False


def test_audit_logging_records_scenario_user_and_agent_turns(tmp_path: Path):
    audit = ConversationAuditLogger(tmp_path / "logs")
    manager = ConversationManager(audit_logger=audit)
    state = manager.create_session(
        room_name="vanipulse-sales-room",
        conversation_id="conv_audit_1",
        scenario="sales",
        initial_language="en",
    )
    manager.record_user_turn(
        state.conversation_id,
        "We want Pilot track with key sk-secret1234567890abcdef",
        language="en",
    )
    manager.record_assistant_turn(
        state.conversation_id,
        "Our Pilot Sandbox track is designed for initial validation.",
        language="en",
    )
    manager.record_error(state.conversation_id, "stt_timeout", "Speech recognition timed out briefly.")

    lines = (tmp_path / "logs" / "conversations.jsonl").read_text(encoding="utf-8").strip().splitlines()
    records = [json.loads(line) for line in lines]
    user_rec = next(r for r in records if r["event_type"] == "user_turn")
    assistant_rec = next(r for r in records if r["event_type"] == "assistant_turn")
    error_rec = next(r for r in records if r["event_type"] == "error")

    assert user_rec["payload"]["scenario"] == "sales"
    assert "sk-secret1234567890abcdef" not in user_rec["payload"]["user_interaction"]
    assert "[REDACTED]" in user_rec["payload"]["user_interaction"]
    assert assistant_rec["payload"]["scenario"] == "sales"
    assert "Pilot Sandbox" in assistant_rec["payload"]["agent_response"]
    assert error_rec["payload"]["error_code"] == "stt_timeout"


def test_api_token_supports_sales_and_marketing_and_rejects_invalid_scenario(tmp_path: Path):
    cfg = Settings(
        _env_file=None,
        LIVEKIT_URL="wss://demo.livekit.cloud",
        LIVEKIT_API_KEY="APITestKey123",
        LIVEKIT_API_SECRET="TestSecretKeyThatIsLongEnoughForHS256Signing999",
        LOG_DIR=tmp_path / "logs",
    )
    client = TestClient(create_app(settings=cfg))

    sales_res = client.post("/api/session/token", json={"preferred_language": "en", "scenario": "sales"})
    assert sales_res.status_code == 200
    assert sales_res.json()["scenario"] == "sales"

    mkt_res = client.post("/api/session/token", json={"preferred_language": "hi", "scenario": "marketing"})
    assert mkt_res.status_code == 200
    assert mkt_res.json()["scenario"] == "marketing"

    bad_res = client.post("/api/session/token", json={"preferred_language": "en", "scenario": "support"})
    assert bad_res.status_code == 422
