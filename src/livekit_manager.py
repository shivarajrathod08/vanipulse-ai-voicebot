"""LiveKit room token management, DataChannel protocol, and Voice Agent orchestration."""

from __future__ import annotations

import asyncio
import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, AsyncIterable, Literal

from livekit import api, rtc
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    ModelSettings,
    inference,
    llm,
    metrics,
    room_io,
    voice,
)
from livekit.plugins import silero

from config.prompts.presale_prompts import get_greeting_text, normalize_scenario_id
from config.settings import Settings
from src.conversation_manager import ConversationManager, ConversationState
from src.language_detector import BilingualLanguageDetector, LanguageCode, normalize_stt_language
from src.llm_processor import LLMProcessor
from src.logging_config import ConversationAuditLogger, get_logger
from src.stt_engine import STTEngineFactory, classify_stt_error, is_meaningful_transcript
from src.tts_engine import TTSEngineFactory

logger = get_logger("livekit_manager")

TOPIC_STATE = "vanipulse.state"
TOPIC_TRANSCRIPT = "vanipulse.transcript"
TOPIC_ANALYTICS = "vanipulse.analytics"
TOPIC_ERROR = "vanipulse.error"
TOPIC_CONTROL = "vanipulse.control"


def to_human_readable_error(exc: Exception | str, source: str = "pipeline") -> tuple[str, str]:
    """Convert raw technical/WebRTC/provider errors into calm user-facing messages."""
    raw = str(exc).lower()
    if "stt" in source.lower() or "deepgram" in raw or "sarvam" in raw:
        return classify_stt_error(exc)
    if "ice" in raw or "connection" in raw or "websocket" in raw or "disconnected" in raw:
        return (
            "connection_interrupted",
            "Connection interrupted. We're trying to reconnect...",
        )
    if "401" in raw or "403" in raw or "api key" in raw or "unauthorized" in raw:
        return (
            "provider_auth_error",
            "Voice service configuration needs attention. Please check server credentials.",
        )
    if "429" in raw or "rate limit" in raw or "quota" in raw:
        return (
            "provider_rate_limit",
            "The voice service is experiencing high demand. Please wait a moment and try again.",
        )
    return (
        "voice_pipeline_error",
        "We experienced a brief voice processing hiccup. Please continue speaking when ready.",
    )


class LiveKitTokenService:
    """Issues scoped LiveKit JWT tokens and dispatches the Presale agent."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def create_session_token(
        self,
        *,
        participant_name: str = "Prospect",
        preferred_language: LanguageCode = "en",
        conversation_id: str | None = None,
        scenario: str | None = None,
    ) -> dict[str, str]:
        """Create room, conversation ID, and signed LiveKit participant token."""
        cid = conversation_id or f"conv_{uuid.uuid4().hex[:10]}"
        room_name = f"vanipulse-{cid}"
        participant_identity = f"user_{uuid.uuid4().hex[:8]}"
        active_scenario = normalize_scenario_id(scenario or self.settings.active_scenario)

        agent_metadata = json.dumps(
            {
                "conversation_id": cid,
                "scenario": active_scenario,
                "preferred_language": preferred_language,
            }
        )

        grant = api.VideoGrants(
            room_join=True,
            room=room_name,
            can_publish=True,
            can_subscribe=True,
            can_publish_data=True,
        )

        token_builder = (
            api.AccessToken(
                api_key=self.settings.livekit_api_key,
                api_secret=self.settings.livekit_api_secret,
            )
            .with_identity(participant_identity)
            .with_name(participant_name)
            .with_metadata(json.dumps({"conversation_id": cid}))
            .with_grants(grant)
            .with_ttl(timedelta(hours=2))
            .with_room_config(
                api.RoomConfiguration(
                    agents=[
                        api.RoomAgentDispatch(
                            agent_name=self.settings.livekit_agent_name,
                            metadata=agent_metadata,
                        )
                    ]
                )
            )
        )

        return {
            "token": token_builder.to_jwt(),
            "livekit_url": self.settings.livekit_url,
            "room_name": room_name,
            "conversation_id": cid,
            "participant_identity": participant_identity,
            "scenario": active_scenario,
        }


class PresaleVoiceAgent(Agent):
    """LiveKit Agent implementing bilingual EN/HI Presale conversation with state & scope control."""

    def __init__(
        self,
        *,
        settings: Settings,
        state: ConversationState,
        conversation_manager: ConversationManager,
        language_detector: BilingualLanguageDetector,
        llm_processor: LLMProcessor,
        stt_factory: STTEngineFactory,
        tts_factory: TTSEngineFactory,
        room: rtc.Room,
        stt_instance: Any,
        tts_instance: Any,
    ) -> None:
        super().__init__(
            instructions=llm_processor.build_system_instructions(state),
        )
        self.settings = settings
        self.state = state
        self.conversation_manager = conversation_manager
        self.language_detector = language_detector
        self.llm_processor = llm_processor
        self.stt_factory = stt_factory
        self.tts_factory = tts_factory
        self.room = room
        self.stt_instance = stt_instance
        self.tts_instance = tts_instance
        self.last_stt_language: str | None = None
        self._no_speech_notified = False
        self._greeting_sent = False

    async def publish_event(self, topic: str, payload: dict[str, Any]) -> None:
        """Publish structured JSON telemetry/state updates to connected room participants."""
        try:
            if not self.room.isconnected():
                return
            encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            await self.room.local_participant.publish_data(
                encoded,
                reliable=True,
                topic=topic,
            )
        except Exception as exc:
            logger.warning("publish_data_failed", topic=topic, error=str(exc))

    async def broadcast_analytics(self) -> None:
        """Push current ConversationState & measured analytics to the UI."""
        await self.publish_event(TOPIC_ANALYTICS, self.state.to_public_dict())

    async def apply_language_switch(
        self,
        new_language: LanguageCode,
        *,
        trigger: str,
        confidence: float = 1.0,
        manual_mode: Literal["auto", "en", "hi"] | None = None,
    ) -> bool:
        """Switch language seamlessly across TTS, STT hint, and LLM instructions."""
        switched = self.conversation_manager.switch_language(
            self.state.conversation_id,
            new_language,
            trigger=trigger,
            confidence=confidence,
            manual_mode=manual_mode,
        )
        if switched:
            await self.publish_event(
                TOPIC_STATE,
                {
                    "state": "language_switching",
                    "language": new_language,
                    "trigger": trigger,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                },
            )
            self.tts_factory.update_tts_language(self.tts_instance, new_language)
            if manual_mode is not None:
                self.stt_factory.update_stt_language_hint(self.stt_instance, manual_mode)
            await self.update_instructions(self.llm_processor.build_system_instructions(self.state))
            await self.broadcast_analytics()
        elif manual_mode is not None:
            self.stt_factory.update_stt_language_hint(self.stt_instance, manual_mode)
            await self.broadcast_analytics()
        return switched

    async def on_enter(self) -> None:
        """Greet the user once the LiveKit voice session starts."""
        if self._greeting_sent:
            return
        self._greeting_sent = True

        self.conversation_manager.set_status(self.state.conversation_id, "connected")
        await self.publish_event(
            TOPIC_STATE,
            {
                "state": "connected",
                "language": self.state.current_language,
                "conversation_id": self.state.conversation_id,
            },
        )
        greeting = get_greeting_text(
            self.state.current_language,
            self.settings.app_name,
            scenario=self.state.scenario,
        )
        self.session.say(greeting, allow_interruptions=True)
        await self.broadcast_analytics()

    async def on_user_turn_completed(
        self,
        turn_ctx: llm.ChatContext,
        new_message: llm.ChatMessage,
    ) -> None:
        """Handle language detection, context preservation, and Presale scope validation."""
        user_text = (new_message.text_content or "").strip()
        self._no_speech_notified = False

        if not is_meaningful_transcript(user_text):
            await self.publish_event(
                TOPIC_STATE,
                {
                    "state": "no_speech_detected",
                    "language": self.state.current_language,
                    "message": (
                        "We didn't catch that clearly — please speak closer to your microphone."
                        if self.state.current_language == "en"
                        else "आपकी आवाज़ स्पष्ट नहीं सुनाई दी — कृपया माइक के थोड़ा पास बोलें।"
                    ),
                },
            )
            raise llm.StopResponse()

        detection = self.language_detector.detect(
            user_text,
            current_language=self.state.current_language,
            stt_language=self.last_stt_language,
        )

        # Switch language when explicit switch requested or in auto-detect mode
        if detection.explicit_switch_requested or (
            self.state.language_mode == "auto" and detection.language != self.state.current_language
        ):
            await self.apply_language_switch(
                detection.language,
                trigger=detection.reason,
                confidence=detection.confidence,
                manual_mode="auto" if self.state.language_mode == "auto" else detection.language,
            )

        active_lang = self.state.current_language
        scope_check = self.llm_processor.check_user_scope(
            user_text, active_lang, scenario=self.state.scenario
        )

        if not scope_check.allowed:
            self.conversation_manager.record_user_turn(
                self.state.conversation_id,
                user_text,
                language=active_lang,
                scope_status=f"blocked_{scope_check.category}",
                scope_category=scope_check.category,
                language_detection_ms=detection.latency_ms,
            )
            redirect_text = scope_check.redirect_for_language(active_lang)
            self.conversation_manager.record_assistant_turn(
                self.state.conversation_id,
                redirect_text,
                language=active_lang,
                scope_status=f"redirect_{scope_check.category}",
            )
            await self.publish_event(
                TOPIC_STATE,
                {
                    "state": "speaking",
                    "language": active_lang,
                    "scope_redirect": scope_check.category,
                },
            )
            self.session.say(redirect_text, allow_interruptions=True)
            await self.broadcast_analytics()
            raise llm.StopResponse()

        self.conversation_manager.record_user_turn(
            self.state.conversation_id,
            user_text,
            language=active_lang,
            scope_status="in_scope",
            language_detection_ms=detection.latency_ms,
        )
        # Refresh prompt instructions so newly extracted entities & active language persist
        await self.update_instructions(self.llm_processor.build_system_instructions(self.state))
        await self.broadcast_analytics()

    async def llm_node(
        self,
        chat_ctx: llm.ChatContext,
        tools: list[llm.Tool],
        model_settings: ModelSettings,
    ) -> AsyncIterable[llm.ChatChunk | str]:
        """Stream LLM tokens while verifying response never leaks out-of-scope pricing/terms."""
        accumulated: list[str] = []
        async for chunk in Agent.default.llm_node(self, chat_ctx, tools, model_settings):
            text_piece = ""
            if isinstance(chunk, str):
                text_piece = chunk
            elif getattr(chunk, "delta", None) and getattr(chunk.delta, "content", None):
                text_piece = chunk.delta.content or ""

            if text_piece:
                accumulated.append(text_piece)
                joined = "".join(accumulated)
                check = self.llm_processor.scope_validator.validate_agent_response(
                    joined, language=self.state.current_language, scenario=self.state.scenario
                )
                if not check.allowed:
                    logger.warning(
                        "streaming_scope_guard_triggered",
                        conversation_id=self.state.conversation_id,
                        category=check.category,
                    )
                    self.conversation_manager.record_error(
                        self.state.conversation_id,
                        f"scope_leak_{check.category}",
                        "Prevented out-of-scope response leakage",
                    )
                    # Stop streaming the violating response; speak safe redirect
                    redirect = check.redirect_for_language(self.state.current_language)
                    self.session.say(redirect, allow_interruptions=True)
                    return

            yield chunk


def create_agent_server(
    settings: Settings,
    conversation_manager: ConversationManager | None = None,
) -> AgentServer:
    """Create and configure the LiveKit AgentServer for the Presale Voice Agent."""
    audit_logger = ConversationAuditLogger(settings.log_dir)
    manager = conversation_manager or ConversationManager(
        audit_logger=audit_logger,
        max_history_turns=settings.max_history_turns,
    )
    language_detector = BilingualLanguageDetector()
    llm_processor = LLMProcessor(settings=settings)
    stt_factory = STTEngineFactory(settings=settings)
    tts_factory = TTSEngineFactory(settings=settings)

    server = AgentServer(
        ws_url=settings.livekit_url or None,
        api_key=settings.livekit_api_key or None,
        api_secret=settings.livekit_api_secret or None,
    )

    @server.rtc_session(agent_name=settings.livekit_agent_name)
    async def entrypoint(ctx: JobContext) -> None:
        settings.validate_required_credentials(require_voice_providers=True)
        await ctx.connect()

        metadata_raw = ctx.job.metadata or "{}"
        try:
            job_meta = json.loads(metadata_raw)
        except json.JSONDecodeError:
            job_meta = {}

        conversation_id = str(job_meta.get("conversation_id") or f"conv_{uuid.uuid4().hex[:10]}")
        preferred_lang: LanguageCode = (
            "hi" if job_meta.get("preferred_language") == "hi" else settings.default_language
        )
        scenario_id = normalize_scenario_id(
            str(job_meta.get("scenario") or settings.active_scenario)
        )

        state = manager.get_session(conversation_id) or manager.create_session(
            room_name=ctx.room.name,
            conversation_id=conversation_id,
            scenario=scenario_id,
            initial_language=preferred_lang,
        )

        stt_instance = stt_factory.create_stt(language_mode="auto")
        llm_instance = llm_processor.create_llm()
        tts_instance = tts_factory.create_tts(initial_language=state.current_language)
        vad_instance = silero.VAD.load()

        turn_detection: Any = "vad"
        if settings.enable_turn_detector:
            try:
                turn_detection = inference.TurnDetector(local_fallback=True)
            except Exception as exc:
                logger.warning("turn_detector_init_fallback_vad", error=str(exc))
                turn_detection = "vad"

        session = AgentSession(
            stt=stt_instance,
            llm=llm_instance,
            tts=tts_instance,
            vad=vad_instance,
            turn_detection=turn_detection,
            allow_interruptions=True,
            min_endpointing_delay=0.35,
            max_endpointing_delay=2.5,
            user_away_timeout=settings.no_speech_timeout_sec,
        )

        agent = PresaleVoiceAgent(
            settings=settings,
            state=state,
            conversation_manager=manager,
            language_detector=language_detector,
            llm_processor=llm_processor,
            stt_factory=stt_factory,
            tts_factory=tts_factory,
            room=ctx.room,
            stt_instance=stt_instance,
            tts_instance=tts_instance,
        )

        @session.on("user_input_transcribed")
        def _on_user_transcribed(ev: voice.UserInputTranscribedEvent) -> None:
            if ev.language:
                agent.last_stt_language = str(ev.language)
            lang = normalize_stt_language(ev.language) or state.current_language
            asyncio.create_task(
                agent.publish_event(
                    TOPIC_TRANSCRIPT,
                    {
                        "id": ev.item_id or f"usr_{int(ev.created_at * 1000)}",
                        "role": "user",
                        "text": ev.transcript,
                        "language": lang,
                        "is_final": ev.is_final,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    },
                )
            )

        @session.on("conversation_item_added")
        def _on_item_added(ev: voice.ConversationItemAddedEvent) -> None:
            item = ev.item
            role = getattr(item, "role", None)
            text = (getattr(item, "text_content", None) or "").strip()
            if role == "assistant" and text:
                manager.record_assistant_turn(
                    state.conversation_id,
                    text,
                    language=state.current_language,
                )
                asyncio.create_task(
                    agent.publish_event(
                        TOPIC_TRANSCRIPT,
                        {
                            "id": getattr(item, "id", f"ai_{int(ev.created_at * 1000)}"),
                            "role": "assistant",
                            "text": text,
                            "language": state.current_language,
                            "is_final": True,
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                        },
                    )
                )
                asyncio.create_task(agent.broadcast_analytics())

        @session.on("agent_state_changed")
        def _on_agent_state(ev: voice.AgentStateChangedEvent) -> None:
            mapped = {
                "initializing": "connecting",
                "idle": "listening",
                "listening": "listening",
                "thinking": "processing",
                "speaking": "speaking",
            }.get(str(ev.new_state), "listening")
            manager.set_status(state.conversation_id, mapped)  # type: ignore[arg-type]
            asyncio.create_task(
                agent.publish_event(
                    TOPIC_STATE,
                    {
                        "state": mapped,
                        "language": state.current_language,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    },
                )
            )

        @session.on("user_state_changed")
        def _on_user_state(ev: voice.UserStateChangedEvent) -> None:
            new_state = str(ev.new_state)
            if new_state == "speaking":
                agent._no_speech_notified = False
                manager.set_status(state.conversation_id, "user_speaking")
                asyncio.create_task(
                    agent.publish_event(
                        TOPIC_STATE,
                        {"state": "user_speaking", "language": state.current_language},
                    )
                )
            elif new_state == "away" and not agent._no_speech_notified:
                agent._no_speech_notified = True
                prompt_msg = (
                    "I didn't hear anything for a moment — feel free to speak in English or Hindi whenever you're ready."
                    if state.current_language == "en"
                    else "कुछ समय से आपकी आवाज़ नहीं आई — जब भी आप तैयार हों, अंग्रेज़ी या हिंदी में बात कर सकते हैं।"
                )
                asyncio.create_task(
                    agent.publish_event(
                        TOPIC_STATE,
                        {
                            "state": "no_speech_detected",
                            "language": state.current_language,
                            "message": prompt_msg,
                        },
                    )
                )

        @session.on("metrics_collected")
        def _on_metrics(ev: voice.MetricsCollectedEvent) -> None:
            m = ev.metrics
            if isinstance(m, metrics.STTMetrics):
                manager.record_latency(state.conversation_id, stt_ms=m.duration * 1000.0)
            elif isinstance(m, metrics.LLMMetrics):
                llm_ms = (m.ttft if m.ttft and m.ttft > 0 else m.duration) * 1000.0
                manager.record_latency(state.conversation_id, llm_ms=llm_ms)
            elif isinstance(m, metrics.TTSMetrics):
                tts_ms = (m.ttfb if m.ttfb and m.ttfb > 0 else m.duration) * 1000.0
                manager.record_latency(state.conversation_id, tts_ms=tts_ms)
            elif isinstance(m, metrics.EOUMetrics):
                manager.record_latency(
                    state.conversation_id,
                    eou_ms=m.end_of_utterance_delay * 1000.0,
                )
            asyncio.create_task(agent.broadcast_analytics())

        @session.on("error")
        def _on_error(ev: voice.ErrorEvent) -> None:
            code, human_msg = to_human_readable_error(ev.error, source=str(ev.source))
            manager.record_error(state.conversation_id, code, human_msg)
            logger.error("agent_session_error", conversation_id=state.conversation_id, code=code)
            asyncio.create_task(
                agent.publish_event(
                    TOPIC_ERROR,
                    {
                        "code": code,
                        "message": human_msg,
                        "recoverable": True,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    },
                )
            )
            asyncio.create_task(agent.broadcast_analytics())

        @session.on("close")
        def _on_close(_ev: voice.CloseEvent) -> None:
            manager.end_session(state.conversation_id)
            asyncio.create_task(
                agent.publish_event(
                    TOPIC_STATE,
                    {"state": "ended", "language": state.current_language},
                )
            )
            asyncio.create_task(agent.broadcast_analytics())

        @ctx.room.on("data_received")
        def _on_data_received(packet: rtc.DataPacket) -> None:
            if packet.topic != TOPIC_CONTROL:
                return
            try:
                msg = json.loads(packet.data.decode("utf-8"))
            except Exception:
                return

            action = msg.get("type")
            if action == "set_language":
                mode = msg.get("mode", "auto")
                target = msg.get("language")
                if mode == "auto":
                    state.language_mode = "auto"
                    stt_factory.update_stt_language_hint(stt_instance, "auto")
                    asyncio.create_task(agent.broadcast_analytics())
                elif target in ("en", "hi"):
                    asyncio.create_task(
                        agent.apply_language_switch(
                            target,
                            trigger="user_ui_toggle",
                            confidence=1.0,
                            manual_mode=target,
                        )
                    )
            elif action == "interrupt":
                session.interrupt()
            elif action == "request_state":
                asyncio.create_task(agent.broadcast_analytics())

        await session.start(
            agent=agent,
            room=ctx.room,
            room_options=room_io.RoomOptions(
                audio_input=True,
                audio_output=True,
                close_on_disconnect=True,
            ),
        )

    return server
