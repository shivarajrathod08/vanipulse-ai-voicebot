# System Architecture — VaniPulse AI

## 1. High-Level Voice & Control-Plane Architecture

```mermaid
flowchart LR
    U["Prospect Browser"] <-->|"WebRTC Opus Audio + DataChannel"| LK["LiveKit SFU"]
    U -->|"POST /api/session/token"| API["FastAPI Control Plane"]
    LK <-->|"Agent Session"| W["LiveKit Agent Worker"]

    subgraph Pipeline["Real-Time Voice Pipeline (<2.5s target)"]
        VAD["Silero VAD + Turn Detector"] --> STT["Streaming STT"]
        STT --> LD["Bilingual Language Detector (<1ms)"]
        LD --> CM["Conversation Manager"]
        CM --> SV1["Input Scope Validator"]
        SV1 --> LLM["Streaming LLM"]
        LLM --> SV2["Output Leak Guard"]
        SV2 --> TTS["Indian EN / HI TTS"]
    end

    W --> Pipeline
    CM --> LOG["ConversationAuditLogger (logs/conversations.jsonl)"]
```

## 2. Component Interaction Sequence

```mermaid
sequenceDiagram
    participant User as Browser (React + LiveKit Client)
    participant API as FastAPI API (src/api.py)
    participant LK as LiveKit Room
    participant Agent as Voice Agent Worker (src/livekit_manager.py)

    User->>API: POST /api/session/token (preferred_language, scenario)
    API-->>User: Scoped JWT + room_name + conversation_id
    User->>LK: Connect via WebRTC + Enable Microphone
    LK->>Agent: Dispatch JobContext with metadata
    Agent->>LK: Connect & publish greeting TTS
    User->>LK: Speak (English or Hindi)
    LK->>Agent: Audio frames -> VAD -> STT -> LanguageDetector
    Agent->>Agent: Update ConversationState & check ScopeValidator
    alt In Scope
        Agent->>Agent: Stream LLM + Output Leak Guard -> TTS
    else Out of Scope
        Agent->>Agent: StopResponse + Polite localized redirect TTS
    end
    Agent-->>LK: Stream TTS audio + DataChannel (transcript, state, analytics)
    LK-->>User: Play audio & update UI in real time
```

## 3. Backend & Configuration Modules

### Configuration (`config/`)
- `config/settings.py`: Pydantic-settings loader validating LiveKit, STT, LLM, TTS, CORS, and scenario settings; enforces production checks (`wss://` LiveKit URL, no `localhost` in `CORS_ORIGINS`).
- `config/scenarios/`: `presale_config.yaml` (plus legacy `presale.yaml`), `sales_config.yaml`, and `marketing_config.yaml` defining distinct roles, objectives, flows, tone, supported/prohibited topics, and EN/HI Indian voice settings.
- `config/prompts/`: `presale_system_prompt.txt`, `sales_system_prompt.txt`, `marketing_system_prompt.txt`, and `presale_prompts.py` building context-aware system prompts with preserved entity memory.

### Voice & API Core (`src/`)
- `src/language_detector.py`: Combines explicit switch commands, Devanagari script density, Romanized Hindi (Hinglish) markers, and STT language tags in `< 1 ms`.
- `src/scope_validator.py`: Scenario-aware deterministic guard checking both user inputs and streamed LLM outputs for pricing, discounts, contracts, order closing, competitor bashing, unsupported commitments, and off-topic requests.
- `src/conversation_manager.py`: Thread-safe `ConversationState` store tracking turns, language history, extracted entities (`company_size`, `industry`, `call_volume`, `current_solution`, `primary_use_case`), intent, sentiment, error counts, and measured STT/LLM/TTS/EOU latencies.
- `src/stt_engine.py`, `src/llm_processor.py`, `src/tts_engine.py`: Provider factories and live language-switching adapters (`deepgram`/`sarvam`/`openai` STT, `openai` LLM, `openai`/`elevenlabs`/`sarvam` TTS).
- `src/livekit_manager.py`: `LiveKitTokenService` (JWT + `RoomAgentDispatch`), `PresaleVoiceAgent`, DataChannel protocol, and `AgentServer`.
- `src/logging_config.py`: `structlog` setup with secret redaction and `ConversationAuditLogger` persisting sanitized JSONL events to `logs/conversations.jsonl`.
- `src/api.py` & `src/main.py`: FastAPI REST endpoints (`/health`, `/api/session/token`, `/api/session/{id}`, `/api/session/{id}/language`, `/api/session/{id}/end`, `/api/analytics/summary`) and unified CLI runner.

### Frontend (`frontend/src/`)
- `frontend/src/hooks/useVoiceAgent.ts`: LiveKit Room connection lifecycle, upfront microphone permission check, real-time Web Audio `AnalyserNode` frequency bars, reconnection handling, and DataChannel synchronization.
- `frontend/src/components/`: `Header`, `VoiceStage` (all 13 UI states), `LiveTranscript`, and collapsible `SessionDetailsDrawer`.

## 4. DataChannel Protocol

| Topic | Direction | Purpose |
| --- | --- | --- |
| `vanipulse.state` | Agent → UI | Voice/connection states (`connected`, `listening`, `user_speaking`, `processing`, `speaking`, `language_switching`, `no_speech_detected`, `ended`) |
| `vanipulse.transcript` | Agent → UI | Partial (`is_final: false`) and final transcripts tagged with `USER`/`AI` and `EN`/`HI` |
| `vanipulse.analytics` | Agent → UI | Non-sensitive `ConversationState` + measured STT/LLM/TTS/EOU latencies |
| `vanipulse.error` | Agent → UI | Human-readable error recovery alerts |
| `vanipulse.control` | UI → Agent | User actions: `set_language`, `interrupt`, `request_state` |

## 5. Conversation Logging & Persistence

`ConversationAuditLogger` (`src/logging_config.py`) appends one JSON object per line to `logs/conversations.jsonl` for `session_started`, `user_turn`, `scope_violation`, `language_switched`, `assistant_turn`, `error`, and `session_ended`. Every entry includes `timestamp`, `conversation_id`, `event_type`, `language`, `scenario`, and sanitized interaction/error details with API keys and bearer tokens redacted.
