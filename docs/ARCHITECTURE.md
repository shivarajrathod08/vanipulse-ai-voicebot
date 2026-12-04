# System Architecture — VaniPulse AI

## 1. High-Level Pipeline

```mermaid
flowchart LR
    U["Prospect Browser"] <-->|"WebRTC Opus Audio + DataChannel"| LK["LiveKit SFU"]
    U -->|"POST /api/session/token"| API["FastAPI Control Plane"]
    LK <-->|"Agent Session"| W["LiveKit Agent Worker"]

    subgraph Pipeline["Real-Time Voice Pipeline (<2.5s target)"]
        VAD["Silero VAD + Turn Detector"] --> STT["Streaming STT"]
        STT --> LD["Bilingual Language Detector (<5ms)"]
        LD --> CM["Conversation Manager"]
        CM --> SV1["Input Scope Validator"]
        SV1 --> LLM["Streaming LLM"]
        LLM --> SV2["Output Leak Guard"]
        SV2 --> TTS["Indian EN / HI TTS"]
    end

    W --> Pipeline
```

## 2. Module Responsibilities

### Configuration (`config/`)
- `config/settings.py`: Pydantic-settings loader validating LiveKit, STT, LLM, TTS, CORS, and scenario parameters; enforces production checks (`wss://` LiveKit URL, no localhost CORS origins).
- `config/scenarios/presale.yaml`: Declarative Presale Bot objectives, approved capabilities, qualifying dimensions, prohibitions, and educational resources.
- `config/prompts/presale_prompts.py`: Builds dynamic, context-aware system prompts preserving captured entities (`company_size`, `industry`, `call_volume`, `current_solution`) across language switches.

### Backend Core (`src/`)
- `src/language_detector.py`: Sub-millisecond detector combining explicit switch phrase detection, Devanagari script density, Romanized Hindi (Hinglish) lexical markers, and STT language tags.
- `src/scope_validator.py`: Deterministic server-side boundary guard blocking pricing, discounts, contract negotiation, order closing, negative competitor commentary, unsupported commitments, and off-topic requests on both input and output.
- `src/conversation_manager.py`: Thread-safe `ConversationState` store tracking turns, language history, intent, entities, sentiment, errors, scope violations, and measured pipeline latencies.
- `src/stt_engine.py`, `src/llm_processor.py`, `src/tts_engine.py`: Provider factories and live language-switching adapters (`deepgram`/`sarvam`/`openai` STT, `openai` LLM, `openai`/`elevenlabs`/`sarvam` TTS with Indian English accent & Hindi prosody).
- `src/livekit_manager.py`: `LiveKitTokenService` (JWT + `RoomAgentDispatch`), `PresaleVoiceAgent`, DataChannel telemetry (`vanipulse.state`, `vanipulse.transcript`, `vanipulse.analytics`, `vanipulse.error`, `vanipulse.control`), and `AgentServer`.
- `src/logging_config.py`: `structlog` setup with secret redaction (`sk-*`, Bearer tokens, keys) and `ConversationAuditLogger` writing sanitized JSONL events to `logs/conversations.jsonl`.
- `src/api.py` & `src/main.py`: FastAPI REST endpoints (`/health`, `/api/session/token`, `/api/session/{id}`, `/api/session/{id}/language`, `/api/session/{id}/end`, `/api/analytics/summary`) and unified CLI runner.

### Frontend (`frontend/src/`)
- `frontend/src/hooks/useVoiceAgent.ts`: LiveKit Room connection lifecycle, microphone permission probe, real-time Web Audio `AnalyserNode` waveform sampling, reconnection handling, and DataChannel protocol integration.
- `frontend/src/components/`: `Header`, `VoiceStage` (all 13 UI states), `LiveTranscript`, and collapsible `SessionDetailsDrawer`.

## 3. DataChannel Protocol

| Topic | Direction | Purpose |
| --- | --- | --- |
| `vanipulse.state` | Agent → UI | Voice/connection states (`connected`, `listening`, `user_speaking`, `processing`, `speaking`, `language_switching`, `no_speech_detected`, `ended`) |
| `vanipulse.transcript` | Agent → UI | Partial (`is_final: false`) and final transcripts tagged with `USER`/`AI` and `EN`/`HI` |
| `vanipulse.analytics` | Agent → UI | Full non-sensitive `ConversationState` + measured STT/LLM/TTS/EOU latencies |
| `vanipulse.error` | Agent → UI | Human-readable error recovery alerts |
| `vanipulse.control` | UI → Agent | User actions: `set_language`, `interrupt`, `request_state` |
