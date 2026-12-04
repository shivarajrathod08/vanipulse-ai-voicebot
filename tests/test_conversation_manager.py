"""Tests for conversation state tracking, entity preservation, and analytics."""

from pathlib import Path

from src.conversation_manager import ConversationManager
from src.logging_config import ConversationAuditLogger, sanitize_text


def test_preserves_context_and_entities_across_language_switches(tmp_path: Path):
    audit = ConversationAuditLogger(tmp_path / "logs")
    manager = ConversationManager(audit_logger=audit)

    state = manager.create_session(room_name="vanipulse-test", conversation_id="conv_ctx_1", initial_language="en")
    manager.record_user_turn(
        state.conversation_id,
        "We are a 150-person fintech team handling 4,000 calls per day using manual IVR.",
        language="en",
    )

    assert state.entities_extracted["company_size"] == "150 team members"
    assert state.entities_extracted["industry"] == "Fintech"
    assert "4,000 calls/day" in state.entities_extracted["call_volume"]
    assert state.entities_extracted["current_solution"] == "IVR"

    # Switch English -> Hindi
    switched_hi = manager.switch_language(state.conversation_id, "hi", trigger="devanagari_script_detected", confidence=0.96)
    assert switched_hi is True
    assert state.current_language == "hi"
    assert state.language_switches == 1

    # Context & entities MUST still be preserved
    manager.record_user_turn(
        state.conversation_id,
        "क्या यह हमारे सपोर्ट कॉल्स को ऑटोमेट कर सकता है?",
        language="hi",
    )
    assert state.entities_extracted["industry"] == "Fintech"
    assert state.entities_extracted["company_size"] == "150 team members"
    assert state.turn_count == 2

    # Switch Hindi -> English
    switched_en = manager.switch_language(state.conversation_id, "en", trigger="explicit_switch_to_english", confidence=0.99)
    assert switched_en is True
    assert state.language_switches == 2
    assert len(state.language_history) == 3

    manager.record_latency(state.conversation_id, stt_ms=310.0, llm_ms=540.0, tts_ms=240.0)
    finalized = manager.end_session(state.conversation_id)
    assert finalized is not None
    assert finalized.status == "ended"
    assert finalized.latency_ms.end_to_end_ms == 1090.0

    summary = manager.analytics_summary()
    assert summary["total_sessions"] == 1
    assert summary["total_language_switches"] == 2
    assert summary["average_end_to_end_latency_ms"] == 1090.0

    log_content = (tmp_path / "logs" / "conversations.jsonl").read_text(encoding="utf-8")
    assert "conv_ctx_1" in log_content
    assert "language_switched" in log_content


def test_secret_sanitization_redacts_tokens():
    raw = "Auth failed for api_key=sk-1234567890abcdefg and Bearer eyJhbGciOiJIUzI1NiJ9.abc.def"
    cleaned = sanitize_text(raw)
    assert "sk-1234567890abcdefg" not in cleaned
    assert "eyJhbGciOiJIUzI1NiJ9" not in cleaned
    assert "[REDACTED]" in cleaned
