"""Conversation state management, entity extraction, and real-time analytics."""

from __future__ import annotations

import re
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from threading import Lock
from typing import Any, Literal

from src.language_detector import LanguageCode
from src.logging_config import ConversationAuditLogger

SentimentLabel = Literal["positive", "curious", "neutral", "concerned", "frustrated"]

_INDUSTRIES = {
    "fintech": "Fintech",
    "banking": "Banking & Finance",
    "finance": "Financial Services",
    "insurance": "Insurance",
    "healthcare": "Healthcare",
    "hospital": "Healthcare",
    "ecommerce": "E-commerce",
    "e-commerce": "E-commerce",
    "retail": "Retail",
    "saas": "SaaS",
    "software": "Software / Tech",
    "logistics": "Logistics",
    "education": "EdTech / Education",
    "edtech": "EdTech",
    "real estate": "Real Estate",
    "telecom": "Telecom",
    "travel": "Travel & Hospitality",
    "फिनटेक": "Fintech",
    "हेल्थकेयर": "Healthcare",
    "बैंकिंग": "Banking",
    "ई-कॉमर्स": "E-commerce",
}

_CURRENT_SOLUTIONS = [
    "ivr",
    "manual",
    "human agents",
    "call center",
    "zendesk",
    "freshdesk",
    "salesforce",
    "zoho",
    "genesys",
    "exotel",
    "knowlarity",
    "twilio",
    "मैनुअल",
    "कॉल सेंटर",
]

_COMPANY_SIZE_RE = re.compile(
    r"\b(\d{1,6})\s*(?:-\s*person|person|people|employees|staff|agents|reps|team\s+members|लोग|कर्मचारी)\b",
    re.I,
)
_CALL_VOLUME_RE = re.compile(
    r"\b(\d[\d,]*\s*(?:k|thousand|lakh|lakhs|million)?)\s*(?:calls?|कॉल्स?|कॉल)\s*(?:per\s+|a\s+|every\s+|daily|monthly|weekly|प्रति\s*)?(day|daily|month|monthly|week|weekly|दिन|महीने)?\b",
    re.I,
)
_CALL_VOLUME_PREFIX_RE = re.compile(
    r"\b(?:around|about|roughly|nearly|handle|receive|get|लगभग|करीब)\s+(\d[\d,]*\s*(?:k|thousand|lakh)?)\s+(?:calls?|कॉल्स?)\b",
    re.I,
)


@dataclass
class ConversationTurn:
    """Single message turn in the conversation history."""

    turn_id: str
    role: Literal["user", "assistant"]
    text: str
    language: LanguageCode
    timestamp: str
    intent: str | None = None
    scope_status: str = "in_scope"


@dataclass
class LanguageEvent:
    """Recorded language initialization or switch event."""

    language: LanguageCode
    timestamp: str
    trigger: str
    confidence: float


@dataclass
class LatencySnapshot:
    """Measured latencies in milliseconds (null when not yet observed)."""

    stt_ms: float | None = None
    llm_ms: float | None = None
    tts_ms: float | None = None
    language_detection_ms: float | None = None
    eou_ms: float | None = None
    end_to_end_ms: float | None = None

    def recompute_total(self) -> None:
        """Update end-to-end estimate from measured pipeline stages."""
        components = [v for v in (self.stt_ms, self.llm_ms, self.tts_ms) if v is not None]
        if components:
            self.end_to_end_ms = round(sum(components), 1)


@dataclass
class ConversationState:
    """Full structured state for a single voice session."""

    conversation_id: str
    room_name: str
    scenario: str = "presale"
    current_language: LanguageCode = "en"
    language_mode: Literal["auto", "en", "hi"] = "auto"
    language_history: list[LanguageEvent] = field(default_factory=list)
    user_intent: str = "greeting"
    entities_extracted: dict[str, str] = field(default_factory=dict)
    conversation_history: list[ConversationTurn] = field(default_factory=list)
    conversation_start_time: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    started_monotonic: float = field(default_factory=time.monotonic)
    ended_at: str | None = None
    duration_seconds: float = 0.0
    turn_count: int = 0
    language_switches: int = 0
    error_count: int = 0
    scope_violation_count: int = 0
    sentiment: SentimentLabel = "neutral"
    status: Literal[
        "idle",
        "connecting",
        "connected",
        "listening",
        "user_speaking",
        "processing",
        "speaking",
        "language_switching",
        "reconnecting",
        "error",
        "ended",
    ] = "connecting"
    latency_ms: LatencySnapshot = field(default_factory=LatencySnapshot)

    def current_duration_seconds(self) -> float:
        """Compute live or finalized session duration in seconds."""
        if self.ended_at is not None:
            return round(self.duration_seconds, 1)
        return round(max(0.0, time.monotonic() - self.started_monotonic), 1)

    def to_public_dict(self) -> dict[str, Any]:
        """Serialize non-sensitive session state and real analytics for UI/API."""
        return {
            "conversation_id": self.conversation_id,
            "room_name": self.room_name,
            "scenario": self.scenario,
            "current_language": self.current_language,
            "language_mode": self.language_mode,
            "language_history": [asdict(ev) for ev in self.language_history],
            "user_intent": self.user_intent,
            "entities_extracted": dict(self.entities_extracted),
            "conversation_history": [asdict(turn) for turn in self.conversation_history],
            "conversation_start_time": self.conversation_start_time,
            "ended_at": self.ended_at,
            "duration_seconds": self.current_duration_seconds(),
            "turn_count": self.turn_count,
            "language_switches": self.language_switches,
            "error_count": self.error_count,
            "scope_violation_count": self.scope_violation_count,
            "sentiment": self.sentiment,
            "status": self.status,
            "latency_ms": asdict(self.latency_ms),
        }


def extract_presale_entities(text: str, existing: dict[str, str]) -> dict[str, str]:
    """Extract qualifying presale entities from English or Hindi utterances."""
    updated = dict(existing)
    lowered = text.lower()

    size_match = _COMPANY_SIZE_RE.search(text)
    if size_match:
        updated["company_size"] = f"{size_match.group(1)} team members"

    for keyword, label in _INDUSTRIES.items():
        if keyword in lowered:
            updated["industry"] = label
            break

    vol_match = _CALL_VOLUME_RE.search(text) or _CALL_VOLUME_PREFIX_RE.search(text)
    if vol_match:
        qty = vol_match.group(1).strip()
        period = vol_match.group(2).strip() if vol_match.lastindex and vol_match.lastindex >= 2 and vol_match.group(2) else "period"
        if period in ("दिन", "day", "daily"):
            period_norm = "day"
        elif period in ("महीने", "month", "monthly"):
            period_norm = "month"
        elif period in ("week", "weekly"):
            period_norm = "week"
        else:
            period_norm = period
        updated["call_volume"] = f"{qty} calls/{period_norm}" if period_norm != "period" else f"{qty} calls"

    for sol in _CURRENT_SOLUTIONS:
        if sol in lowered:
            updated["current_solution"] = sol.upper() if sol == "ivr" else sol.title()
            break

    if any(w in lowered for w in ("support", "customer service", "ticket", "helpdesk", "सपोर्ट", "ग्राहक")):
        updated["primary_use_case"] = "Inbound Customer Support"
    elif any(w in lowered for w in ("sales", "lead", "qualify", "outbound", "booking", "appointment", "सेल्स", "लीड")):
        updated["primary_use_case"] = "Sales Qualification & Scheduling"

    return updated


def classify_user_intent(text: str, scope_category: str | None = None) -> str:
    """Classify the primary user intent for analytics and prompt conditioning."""
    if scope_category:
        return f"out_of_scope_{scope_category}"

    lowered = text.lower()
    if any(w in lowered for w in ("schedule", "book", "meeting", "demo", "call back", "sales team", "contact", "मीटिंग", "शेड्यूल", "संपर्क")):
        return "schedule_consultation"
    if any(w in lowered for w in ("hindi", "english", "language", "भाषा", "हिंदी", "अंग्रेजी")) and any(
        w in lowered for w in ("speak", "switch", "talk", "बात", "बोल", "सकते")
    ):
        return "bilingual_capability_check"
    if any(w in lowered for w in ("feature", "capability", "capabilities", "how does", "integrate", "crm", "latency", "क्या करता", "फीचर", "कैसे काम")):
        return "product_capabilities"
    if any(w in lowered for w in ("problem", "challenge", "pain", "struggle", "wait time", "missed call", "समस्या", "चुनौती", "दिक्कत")):
        return "discovery_pain_points"
    if any(w in lowered for w in ("we have", "our company", "calls", "team", "industry", "हमारी कंपनी", "हमारे पास")):
        return "qualifying_context"
    if any(w in lowered for w in ("hello", "hi", "hey", "namaste", "नमस्ते", "हेलो")):
        return "greeting"
    return "general_presale_inquiry"


def classify_sentiment(text: str) -> SentimentLabel:
    """Lightweight deterministic sentiment classification from user utterance."""
    lowered = text.lower()
    if any(w in lowered for w in ("frustrated", "terrible", "broken", "annoying", "waste", "परेशान", "बेकार")):
        return "frustrated"
    if any(w in lowered for w in ("worried", "concern", "problem", "challenge", "issue", "struggling", "समस्या", "चिंता", "दिक्कत")):
        return "concerned"
    if any(w in lowered for w in ("great", "awesome", "love", "helpful", "nice", "perfect", "good", "धन्यवाद", "बढ़िया", "अच्छा", "शुक्रिया")):
        return "positive"
    if "?" in text or any(w in lowered for w in ("how", "what", "can it", "does it", "क्या", "कैसे")):
        return "curious"
    return "neutral"


class ConversationManager:
    """Thread-safe manager for active and completed voice sessions."""

    def __init__(self, audit_logger: ConversationAuditLogger | None = None, max_history_turns: int = 24) -> None:
        self._lock = Lock()
        self._sessions: dict[str, ConversationState] = {}
        self._audit = audit_logger
        self._max_history_turns = max_history_turns

    def create_session(
        self,
        *,
        room_name: str,
        conversation_id: str | None = None,
        scenario: str = "presale",
        initial_language: LanguageCode = "en",
    ) -> ConversationState:
        """Create and register a new ConversationState."""
        cid = conversation_id or f"conv_{uuid.uuid4().hex[:10]}"
        now_iso = datetime.now(timezone.utc).isoformat()
        state = ConversationState(
            conversation_id=cid,
            room_name=room_name,
            scenario=scenario,
            current_language=initial_language,
            language_history=[
                LanguageEvent(
                    language=initial_language,
                    timestamp=now_iso,
                    trigger="session_start",
                    confidence=1.0,
                )
            ],
        )
        with self._lock:
            self._sessions[cid] = state
        if self._audit:
            self._audit.log_event(
                conversation_id=cid,
                event_type="session_started",
                language=initial_language,
                payload={"room_name": room_name, "scenario": scenario},
            )
        return state

    def get_session(self, conversation_id: str) -> ConversationState | None:
        """Return session by conversation_id if present."""
        with self._lock:
            return self._sessions.get(conversation_id)

    def get_by_room(self, room_name: str) -> ConversationState | None:
        """Look up latest session associated with a LiveKit room."""
        with self._lock:
            for state in reversed(list(self._sessions.values())):
                if state.room_name == room_name:
                    return state
        return None

    def set_status(self, conversation_id: str, status: ConversationState["status"]) -> None:
        """Update session lifecycle status."""
        with self._lock:
            state = self._sessions.get(conversation_id)
            if state:
                state.status = status

    def switch_language(
        self,
        conversation_id: str,
        new_language: LanguageCode,
        *,
        trigger: str,
        confidence: float = 1.0,
        manual_mode: Literal["auto", "en", "hi"] | None = None,
    ) -> bool:
        """Update active language while preserving all conversation context and entities."""
        switched = False
        with self._lock:
            state = self._sessions.get(conversation_id)
            if not state:
                return False
            if manual_mode is not None:
                state.language_mode = manual_mode
            if state.current_language != new_language:
                state.current_language = new_language
                state.language_switches += 1
                state.language_history.append(
                    LanguageEvent(
                        language=new_language,
                        timestamp=datetime.now(timezone.utc).isoformat(),
                        trigger=trigger,
                        confidence=confidence,
                    )
                )
                switched = True
        if switched and self._audit:
            self._audit.log_event(
                conversation_id=conversation_id,
                event_type="language_switched",
                language=new_language,
                payload={
                    "scenario": state.scenario,
                    "trigger": trigger,
                    "confidence": confidence,
                },
            )
        return switched

    def record_user_turn(
        self,
        conversation_id: str,
        text: str,
        *,
        language: LanguageCode,
        scope_status: str = "in_scope",
        scope_category: str | None = None,
        language_detection_ms: float | None = None,
    ) -> ConversationTurn | None:
        """Record a user turn, update entities, intent, sentiment, and preserve memory."""
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._lock:
            state = self._sessions.get(conversation_id)
            if not state:
                return None

            state.turn_count += 1
            state.entities_extracted = extract_presale_entities(text, state.entities_extracted)
            state.user_intent = classify_user_intent(text, scope_category=scope_category)
            state.sentiment = classify_sentiment(text)
            if scope_status != "in_scope":
                state.scope_violation_count += 1
            if language_detection_ms is not None:
                state.latency_ms.language_detection_ms = language_detection_ms

            turn = ConversationTurn(
                turn_id=f"turn_{state.turn_count}",
                role="user",
                text=text,
                language=language,
                timestamp=now_iso,
                intent=state.user_intent,
                scope_status=scope_status,
            )
            state.conversation_history.append(turn)
            if len(state.conversation_history) > self._max_history_turns * 2:
                state.conversation_history = state.conversation_history[-(self._max_history_turns * 2) :]

        if self._audit:
            self._audit.log_event(
                conversation_id=conversation_id,
                event_type="scope_violation" if scope_status != "in_scope" else "user_turn",
                language=language,
                payload={
                    "scenario": state.scenario,
                    "user_interaction": text,
                    "intent": state.user_intent,
                    "scope_status": scope_status,
                    "entities": state.entities_extracted,
                },
            )
        return turn

    def record_assistant_turn(
        self,
        conversation_id: str,
        text: str,
        *,
        language: LanguageCode,
        scope_status: str = "in_scope",
    ) -> ConversationTurn | None:
        """Record an AI response turn."""
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._lock:
            state = self._sessions.get(conversation_id)
            if not state:
                return None
            state.turn_count += 1
            turn = ConversationTurn(
                turn_id=f"turn_{state.turn_count}",
                role="assistant",
                text=text,
                language=language,
                timestamp=now_iso,
                intent=state.user_intent,
                scope_status=scope_status,
            )
            state.conversation_history.append(turn)
            if len(state.conversation_history) > self._max_history_turns * 2:
                state.conversation_history = state.conversation_history[-(self._max_history_turns * 2) :]
        if self._audit:
            self._audit.log_event(
                conversation_id=conversation_id,
                event_type="assistant_turn",
                language=language,
                payload={
                    "scenario": state.scenario,
                    "agent_response": text,
                    "scope_status": scope_status,
                },
            )
        return turn

    def record_latency(
        self,
        conversation_id: str,
        *,
        stt_ms: float | None = None,
        llm_ms: float | None = None,
        tts_ms: float | None = None,
        eou_ms: float | None = None,
    ) -> None:
        """Update measured stage latencies for a session."""
        with self._lock:
            state = self._sessions.get(conversation_id)
            if not state:
                return
            if stt_ms is not None:
                state.latency_ms.stt_ms = round(stt_ms, 1)
            if llm_ms is not None:
                state.latency_ms.llm_ms = round(llm_ms, 1)
            if tts_ms is not None:
                state.latency_ms.tts_ms = round(tts_ms, 1)
            if eou_ms is not None:
                state.latency_ms.eou_ms = round(eou_ms, 1)
            state.latency_ms.recompute_total()

    def record_error(self, conversation_id: str, error_code: str, message: str) -> None:
        """Increment session error counter and emit audit log without raw traces."""
        lang: LanguageCode = "en"
        scenario_name = "presale"
        with self._lock:
            state = self._sessions.get(conversation_id)
            if state:
                state.error_count += 1
                lang = state.current_language
                scenario_name = state.scenario
        if self._audit:
            self._audit.log_event(
                conversation_id=conversation_id,
                event_type="error",
                language=lang,
                payload={
                    "scenario": scenario_name,
                    "error_code": error_code,
                    "message": message,
                },
            )

    def end_session(self, conversation_id: str) -> ConversationState | None:
        """Finalize session duration and mark session ended."""
        with self._lock:
            state = self._sessions.get(conversation_id)
            if not state:
                return None
            if state.ended_at is None:
                state.ended_at = datetime.now(timezone.utc).isoformat()
                state.duration_seconds = round(max(0.0, time.monotonic() - state.started_monotonic), 1)
            state.status = "ended"
        if self._audit:
            self._audit.log_event(
                conversation_id=conversation_id,
                event_type="session_ended",
                language=state.current_language,
                payload={
                    "duration_seconds": state.duration_seconds,
                    "turn_count": state.turn_count,
                    "language_switches": state.language_switches,
                    "error_count": state.error_count,
                    "scope_violation_count": state.scope_violation_count,
                    "intent": state.user_intent,
                },
            )
        return state

    def analytics_summary(self) -> dict[str, Any]:
        """Compute genuine aggregate analytics across observed sessions."""
        with self._lock:
            sessions = list(self._sessions.values())

        total_sessions = len(sessions)
        active_sessions = sum(1 for s in sessions if s.ended_at is None)
        total_turns = sum(s.turn_count for s in sessions)
        total_switches = sum(s.language_switches for s in sessions)
        total_errors = sum(s.error_count for s in sessions)
        total_scope_violations = sum(s.scope_violation_count for s in sessions)
        avg_duration = (
            round(sum(s.current_duration_seconds() for s in sessions) / total_sessions, 1)
            if total_sessions
            else 0.0
        )

        e2e_samples = [
            s.latency_ms.end_to_end_ms
            for s in sessions
            if s.latency_ms.end_to_end_ms is not None
        ]
        avg_e2e_ms = round(sum(e2e_samples) / len(e2e_samples), 1) if e2e_samples else None

        intent_breakdown: dict[str, int] = {}
        for s in sessions:
            intent_breakdown[s.user_intent] = intent_breakdown.get(s.user_intent, 0) + 1

        return {
            "total_sessions": total_sessions,
            "active_sessions": active_sessions,
            "average_duration_seconds": avg_duration,
            "total_turns": total_turns,
            "total_language_switches": total_switches,
            "total_errors": total_errors,
            "total_scope_violations": total_scope_violations,
            "average_end_to_end_latency_ms": avg_e2e_ms,
            "intent_breakdown": intent_breakdown,
        }
