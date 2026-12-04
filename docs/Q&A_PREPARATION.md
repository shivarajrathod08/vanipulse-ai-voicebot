# Evaluator Q&A Preparation — VaniPulse AI

Concise, technically accurate answers to common evaluation questions.

### 1. Why was LiveKit selected for this voicebot?
LiveKit provides low-latency WebRTC audio transport, built-in Voice Activity Detection/turn-handling hooks (`AgentSession`), native Python SDK support (`livekit-agents`), and a bidirectional DataChannel so our agent can stream audio while simultaneously pushing live transcripts, UI states, and analytics to React.

### 2. How is the overall system architecture structured?
It is split into three decoupled layers: a React + `livekit-client` WebRTC frontend, a FastAPI control plane (`src/api.py`) for health checks, JWT room token minting, and session inspection, and a LiveKit Agent Worker (`src/livekit_manager.py`) running the real-time VAD → STT → Language Detection → Context/Scope → LLM → TTS pipeline.

### 3. How do STT, LLM, and TTS work together in real time?
Incoming WebRTC audio passes through Silero VAD and LiveKit's turn detector into streaming STT (Deepgram Nova-3 / Sarvam / OpenAI). Once a user turn finishes, `PresaleVoiceAgent.on_user_turn_completed` detects language, validates scope, updates context, streams the LLM response (`openai.LLM`), runs an output leak check, and streams audio back via `TTSEngineFactory`.

### 4. How does automatic language detection work?
`BilingualLanguageDetector` (`src/language_detector.py`) runs in under 1 ms by combining four signals: explicit switch commands (e.g., *"speak in Hindi"*, *"English में"*), Devanagari Unicode script density, Romanized Hindi (Hinglish) lexical marker scoring, and STT-provided language tags (`en-IN`, `hi-IN`).

### 5. How is mid-conversation language switching handled without losing context?
Instead of restarting the `AgentSession`, `apply_language_switch()` updates `ConversationState.current_language`, calls `update_options()` on the active TTS and STT instances, refreshes the LLM system instructions with all previously extracted entities (`company_size`, `industry`, `call_volume`), and keeps the full chat history intact.

### 6. How are Indian English and Hindi voices supported?
`TTSEngineFactory` (`src/tts_engine.py`) supports three providers: Sarvam AI (`bulbul:v3`) for native `en-IN` and `hi-IN` voices, ElevenLabs (`eleven_flash_v2_5`) with configurable EN/HI voice IDs, and OpenAI (`gpt-4o-mini-tts`) guided with Indian English and conversational Hindi style instructions. We explicitly document that native Indian accent guarantee depends on using Sarvam or an Indian ElevenLabs voice ID.

### 7. How is scenario scope enforced reliably?
Scope uses defense-in-depth: first, the scenario system prompt strictly forbids pricing, discounts, contract negotiation, order closing, and competitor bashing; second, `ScopeValidator` (`src/scope_validator.py`) deterministically inspects user input before LLM execution (raising `llm.StopResponse()` and speaking a polite redirect) and scans streamed LLM output for leaked `$`/`₹`/`% off` patterns.

### 8. How are Presales, Sales, and Marketing scenarios structured?
Each scenario has its own YAML configuration (`config/scenarios/*_config.yaml`) and system prompt template (`config/prompts/*_system_prompt.txt`) with distinct roles, flows, tone, out-of-scope rules, and handoff behavior. Presales is the primary end-to-end showcase, while Sales and Marketing are integrated into the prompt loader, `ScopeValidator`, and `/api/session/token` with unit test coverage.

### 9. How are errors and network interruptions handled?
Configuration errors fail fast on agent startup without exposing values. Runtime STT/WebRTC/API errors are translated into calm user messages (`to_human_readable_error`, `classify_stt_error`), LiveKit `Reconnecting`/`Reconnected` events drive UI recovery states, and empty/noise transcripts are filtered before reaching the LLM.

### 10. How does conversation logging and persistence work?
`ConversationManager` maintains structured live state (`ConversationState`) in memory, while `ConversationAuditLogger` appends sanitized JSON events (`session_started`, `user_turn`, `language_switched`, `scope_violation`, `assistant_turn`, `error`, `session_ended`) to `logs/conversations.jsonl`.

### 11. What security practices protect secrets and user interactions?
All API keys and `LIVEKIT_API_SECRET` remain strictly server-side; the frontend only receives short-lived room-scoped JWTs. `sanitize_text()` redacts `sk-*`, `Bearer`, and token fields from logs, Pydantic validates all API payloads, and production mode (`APP_ENV=production`) disables Swagger docs and rejects `localhost` CORS origins.

### 12. How does the system target low latency (< 2.5s)?
It uses streaming STT (`interim_results=True`, `no_delay=True`), sub-millisecond deterministic language detection and scope checks, `max_completion_tokens=260` with `temperature=0.4` for concise spoken LLM replies, streaming TTS, and real `MetricsCollectedEvent` tracking (`stt_ms`, `llm_ms`, `tts_ms`).

### 13. How is the application deployed (Render, Docker, Frontend)?
The FastAPI backend (`python -m src.main api`) is compatible with Render Web Services and Docker (`Dockerfile`), exposing `GET /health`. The LiveKit Agent Worker (`python -m src.main agent start`) runs as a separate long-lived background worker (or locally during demos), and the React SPA builds to static files (`frontend/dist/`) served via Nginx or Vercel/Netlify.

### 14. How is the project tested?
We run 30 automated `pytest` tests covering language detection, mixed-language inputs, scenario config/prompt loading, Presales/Sales/Marketing scope validation, context preservation, audit logging, FastAPI error handling, and all 9 required scenarios, alongside `tsc -b && vite build` for frontend verification.

### 15. How would you scale this and what improvements are next?
To scale beyond a single backend instance, we would back `ConversationManager` with Redis so multiple API and worker replicas share session state, add automated E2E audio integration tests against a sandbox LiveKit room, and expose a scenario selector dropdown in the frontend UI for switching between Presales, Sales, and Marketing live.
