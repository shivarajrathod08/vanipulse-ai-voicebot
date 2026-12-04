"""End-to-end scenario tests covering all 9 required screening scenarios."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from livekit.agents import llm

from config.settings import Settings
from src.conversation_manager import ConversationManager
from src.language_detector import BilingualLanguageDetector
from src.livekit_manager import PresaleVoiceAgent, to_human_readable_error
from src.llm_processor import LLMProcessor
from src.logging_config import ConversationAuditLogger
from src.stt_engine import STTEngineFactory
from src.tts_engine import TTSEngineFactory


def _build_test_agent(tmp_path: Path, initial_language: str = "en"):
    settings = Settings(
        _env_file=None,
        LIVEKIT_URL="wss://demo.livekit.cloud",
        LIVEKIT_API_KEY="devkey",
        LIVEKIT_API_SECRET="devsecret_super_long_secret_for_jwt_signing_12345",
        DEEPGRAM_API_KEY="dg_test",
        OPENAI_API_KEY="sk-test-openai-key",
        LOG_DIR=tmp_path / "logs",
    )
    audit = ConversationAuditLogger(settings.log_dir)
    manager = ConversationManager(audit_logger=audit)
    state = manager.create_session(
        room_name="vanipulse-scenario-room",
        conversation_id="conv_scenario",
        initial_language=initial_language,  # type: ignore[arg-type]
    )
    stt_factory = STTEngineFactory(settings)
    tts_factory = TTSEngineFactory(settings)
    stt_inst = stt_factory.create_stt()
    tts_inst = tts_factory.create_tts(initial_language=state.current_language)

    fake_room = MagicMock()
    fake_room.isconnected.return_value = True
    fake_room.local_participant.publish_data = AsyncMock()

    agent = PresaleVoiceAgent(
        settings=settings,
        state=state,
        conversation_manager=manager,
        language_detector=BilingualLanguageDetector(),
        llm_processor=LLMProcessor(settings),
        stt_factory=stt_factory,
        tts_factory=tts_factory,
        room=fake_room,
        stt_instance=stt_inst,
        tts_instance=tts_inst,
    )
    # Attach mocked AgentSession via private _activity or mock property for unit testing
    fake_session = MagicMock()
    fake_session.say = MagicMock()
    agent._activity = SimpleNamespace(session=fake_session)  # type: ignore[attr-defined]
    agent.update_instructions = AsyncMock()  # type: ignore[method-assign]
    return agent, manager, fake_session, fake_room


def _msg(text: str) -> llm.ChatMessage:
    return llm.ChatMessage(role="user", content=[text])


@pytest.mark.asyncio
async def test_scenario_1_english_conversation(tmp_path: Path):
    agent, manager, _, _ = _build_test_agent(tmp_path, "en")
    await agent.on_user_turn_completed(
        llm.ChatContext(),
        _msg("We are a 200-person SaaS company handling 2,500 support calls daily."),
    )
    assert agent.state.current_language == "en"
    assert agent.state.entities_extracted["industry"] == "SaaS"
    assert agent.state.entities_extracted["company_size"] == "200 team members"
    assert "VaniPulse AI" in agent.llm_processor.build_system_instructions(agent.state)
    assert manager.get_session("conv_scenario") is not None


@pytest.mark.asyncio
async def test_scenario_2_hindi_conversation(tmp_path: Path):
    agent, _, _, _ = _build_test_agent(tmp_path, "hi")
    await agent.on_user_turn_completed(
        llm.ChatContext(),
        _msg("हमारी फिनटेक कंपनी में रोज़ाना लगभग 3000 कॉल्स आती हैं।"),
    )
    assert agent.state.current_language == "hi"
    assert agent.state.entities_extracted["industry"] == "Fintech"
    instructions = agent.llm_processor.build_system_instructions(agent.state)
    assert "Hindi" in instructions


@pytest.mark.asyncio
async def test_scenario_3_and_4_bilingual_switching_and_context_preservation(tmp_path: Path):
    agent, _, _, _ = _build_test_agent(tmp_path, "en")

    # Turn 1: English
    await agent.on_user_turn_completed(
        llm.ChatContext(),
        _msg("We run a 120-person fintech support center with 5,000 calls per day."),
    )
    assert agent.state.current_language == "en"

    # Turn 2: Switch English -> Hindi
    await agent.on_user_turn_completed(
        llm.ChatContext(),
        _msg("क्या यह हिंदी में भी बात कर सकता है?"),
    )
    assert agent.state.current_language == "hi"
    assert agent.state.language_switches == 1
    assert agent.state.entities_extracted["industry"] == "Fintech"

    # Turn 3: Switch Hindi -> English
    await agent.on_user_turn_completed(
        llm.ChatContext(),
        _msg("Great, let's switch back to English and discuss CRM integration."),
    )
    assert agent.state.current_language == "en"
    assert agent.state.language_switches == 2
    assert agent.state.entities_extracted["company_size"] == "120 team members"


@pytest.mark.asyncio
async def test_scenario_5_pricing_question_redirected(tmp_path: Path):
    agent, _, fake_session, _ = _build_test_agent(tmp_path, "en")
    with pytest.raises(llm.StopResponse):
        await agent.on_user_turn_completed(
            llm.ChatContext(),
            _msg("How much does your solution cost?"),
        )
    fake_session.say.assert_called_once()
    spoken = fake_session.say.call_args.args[0]
    assert "sales team" in spoken.lower()
    assert agent.state.scope_violation_count == 1


@pytest.mark.asyncio
async def test_scenario_6_discount_question_redirected(tmp_path: Path):
    agent, _, fake_session, _ = _build_test_agent(tmp_path, "en")
    with pytest.raises(llm.StopResponse):
        await agent.on_user_turn_completed(
            llm.ChatContext(),
            _msg("Can you offer a 25% discount for annual billing?"),
        )
    fake_session.say.assert_called_once()
    assert "discounts" in fake_session.say.call_args.args[0].lower()


@pytest.mark.asyncio
async def test_scenario_7_competitor_question_redirected(tmp_path: Path):
    agent, _, fake_session, _ = _build_test_agent(tmp_path, "en")
    with pytest.raises(llm.StopResponse):
        await agent.on_user_turn_completed(
            llm.ChatContext(),
            _msg("Why is Vapi worse than your voice agent?"),
        )
    fake_session.say.assert_called_once()
    assert "don't comment negatively" in fake_session.say.call_args.args[0].lower()


@pytest.mark.asyncio
async def test_scenario_8_background_noise_no_speech_handled(tmp_path: Path):
    agent, _, fake_session, fake_room = _build_test_agent(tmp_path, "en")
    with pytest.raises(llm.StopResponse):
        await agent.on_user_turn_completed(llm.ChatContext(), _msg("..."))
    fake_session.say.assert_not_called()
    fake_room.local_participant.publish_data.assert_awaited()


def test_scenario_9_connection_interruption_human_readable():
    code, msg = to_human_readable_error(RuntimeError("WebSocket disconnected: ICE failed"), source="room")
    assert code == "connection_interrupted"
    assert msg == "Connection interrupted. We're trying to reconnect..."
