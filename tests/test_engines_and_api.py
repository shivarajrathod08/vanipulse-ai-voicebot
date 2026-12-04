"""Tests for STT/LLM/TTS configuration, LiveKit token issuance, and FastAPI endpoints."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from config.settings import ConfigurationError, Settings
from src.api import create_app
from src.livekit_manager import LiveKitTokenService, to_human_readable_error
from src.llm_processor import LLMProcessor
from src.stt_engine import STTEngineFactory, classify_stt_error, is_meaningful_transcript
from src.tts_engine import TTSEngineFactory


def test_configuration_validation_catches_missing_keys():
    cfg = Settings(
        _env_file=None,
        LIVEKIT_URL="",
        LIVEKIT_API_KEY="",
        LIVEKIT_API_SECRET="",
        DEEPGRAM_API_KEY="",
        OPENAI_API_KEY="",
    )
    with pytest.raises(ConfigurationError) as exc:
        cfg.validate_required_credentials(require_voice_providers=True)
    msg = str(exc.value)
    assert "LIVEKIT_URL" in msg
    assert "OPENAI_API_KEY" in msg


def test_stt_noise_filtering_and_error_mapping():
    assert is_meaningful_transcript("") is False
    assert is_meaningful_transcript("...") is False
    assert is_meaningful_transcript("um") is False
    assert is_meaningful_transcript("Hello, we need voice AI.") is True

    code, msg = classify_stt_error("401 Unauthorized")
    assert code == "stt_auth_error"
    assert "401" not in msg

    ice_code, ice_msg = to_human_readable_error("WebRTC ICE failed during negotiation")
    assert ice_code == "connection_interrupted"
    assert "reconnect" in ice_msg.lower()


def test_stt_tts_llm_factories_and_language_updates():
    cfg = Settings(
        _env_file=None,
        LIVEKIT_URL="wss://demo.livekit.cloud",
        LIVEKIT_API_KEY="devkey",
        LIVEKIT_API_SECRET="devsecret_super_long_secret_for_jwt_signing_12345",
        DEEPGRAM_API_KEY="dg_test_key",
        OPENAI_API_KEY="sk-test-openai-key-12345",
        STT_PROVIDER="deepgram",
        TTS_PROVIDER="openai",
    )
    stt_factory = STTEngineFactory(cfg)
    tts_factory = TTSEngineFactory(cfg)
    llm_processor = LLMProcessor(cfg)

    stt = stt_factory.create_stt(language_mode="auto")
    tts = tts_factory.create_tts(initial_language="en")
    llm_client = llm_processor.create_llm()

    assert stt is not None
    assert tts is not None
    assert llm_client is not None

    # Switch TTS & STT hint dynamically without recreating session
    tts_factory.update_tts_language(tts, "hi")
    stt_factory.update_stt_language_hint(stt, "hi")


def test_fastapi_endpoints_and_token_minting(tmp_path: Path):
    unconfigured = Settings(
        _env_file=None,
        LIVEKIT_URL="",
        LIVEKIT_API_KEY="",
        LIVEKIT_API_SECRET="",
        LOG_DIR=tmp_path / "logs1",
    )
    client_unconfigured = TestClient(create_app(settings=unconfigured))
    assert client_unconfigured.get("/health").status_code == 200
    token_err = client_unconfigured.post("/api/session/token", json={"preferred_language": "en"})
    assert token_err.status_code == 503
    assert token_err.json()["detail"]["error"] == "livekit_not_configured"

    configured = Settings(
        _env_file=None,
        LIVEKIT_URL="wss://demo.livekit.cloud",
        LIVEKIT_API_KEY="APITestKey123",
        LIVEKIT_API_SECRET="TestSecretKeyThatIsLongEnoughForHS256Signing999",
        LOG_DIR=tmp_path / "logs2",
    )
    client = TestClient(create_app(settings=configured))
    res = client.post("/api/session/token", json={"participant_name": "Ananya", "preferred_language": "en"})
    assert res.status_code == 200
    body = res.json()
    assert body["token"].count(".") == 2
    assert body["livekit_url"] == "wss://demo.livekit.cloud"
    cid = body["conversation_id"]

    # Inspect session state
    details = client.get(f"/api/session/{cid}")
    assert details.status_code == 200
    assert details.json()["current_language"] == "en"

    # Switch language via API
    lang_res = client.post(f"/api/session/{cid}/language", json={"language": "hi", "mode": "hi"})
    assert lang_res.status_code == 200
    assert lang_res.json()["switched"] is True
    assert lang_res.json()["state"]["current_language"] == "hi"

    # End session
    end_res = client.post(f"/api/session/{cid}/end")
    assert end_res.status_code == 200
    assert end_res.json()["status"] == "ended"

    # Unknown session returns clean 404
    assert client.get("/api/session/conv_nonexistent").status_code == 404

    # Malformed request returns 422
    assert client.post("/api/session/token", json={"preferred_language": "fr"}).status_code == 422

    # Direct token service check
    svc = LiveKitTokenService(configured)
    direct = svc.create_session_token(preferred_language="hi")
    assert direct["room_name"].startswith("vanipulse-")
