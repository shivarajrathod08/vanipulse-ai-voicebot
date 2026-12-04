# VaniPulse AI — Multilingual LiveKit Voice Agent Platform

A production-oriented, real-time bilingual (**English & Hindi**) conversational AI voice platform built with **LiveKit Agents**, **Python 3.12**, **FastAPI**, and **React + TypeScript**.

Built primarily around the **Enterprise Presale Specialist** scenario—and extended with structured **Sales** and **Marketing** scenario configurations, system prompts, and scope guardrails—VaniPulse AI delivers low-latency WebRTC voice conversations with automatic language detection, seamless mid-conversation English ↔ Hindi switching, context/entity preservation, Indian English & Hindi voice support, sanitized conversation audit logging, and real-time analytics.

---

## Key Features

- **Real-Time LiveKit WebRTC Pipeline**: Low-latency bidirectional voice streaming with Silero VAD, turn detection, user interruptions, and reconnection handling.
- **Bilingual English & Hindi STT**: Streaming recognition via Deepgram Nova-3 (`multi`), Sarvam AI (`saaras:v4`), or OpenAI STT with partial/final transcripts and noise filtering.
- **Mid-Conversation Language Switching**: Sub-millisecond detection across Devanagari script, Romanized Hindi (Hinglish), mixed-script commands, and STT language hints—plus manual `English` / `हिन्दी` / `Auto` UI controls—preserving conversation memory and extracted entities.
- **Indian English & Hindi TTS**: Configurable TTS supporting Sarvam (`bulbul:v3` `en-IN` / `hi-IN` native Indian voices), ElevenLabs (`eleven_flash_v2_5`), or OpenAI (`gpt-4o-mini-tts` with Indian English / Hindi style instructions).
- **Multi-Scenario Scope & Guardrails**: Distinct configurations and prompts for **Presales** (primary live demo scenario), **Sales**, and **Marketing**, paired with deterministic server-side input/output guardrails (`src/scope_validator.py`).
- **Conversation Logging & Analytics**: Tracks `conversation_id`, `scenario`, `current_language`, `language_history`, `user_intent`, `entities_extracted`, `turn_count`, `sentiment`, `language_switches`, `error_count`, and measured latencies, persisting sanitized JSONL logs to `logs/conversations.jsonl`.
- **Voice-First UI**: Minimal Stitch-designed interface featuring all 13 voice/error states, live Web Audio waveform bars, bilingual transcript (`USER`/`AI`, `EN`/`HI`), and a collapsible `Session Details` panel.

---

## Architecture Diagram

```mermaid
flowchart TD
    User["User (Microphone & Speaker)"] -->|"WebRTC Audio & DataChannel"| Frontend["React + LiveKit Client UI"]
    Frontend -->|"POST /api/session/token"| API["FastAPI Control Plane (Render / Docker)"]
    API -->|"Signed JWT + Agent Dispatch"| LiveKit["LiveKit Cloud / Server (WebRTC)"]
    Frontend <-->|"Audio + State / Transcripts"| LiveKit
    LiveKit <-->|"Real-time Media & Data"| Agent["LiveKit Voice Agent Worker"]

    Agent --> VAD["Silero VAD + Turn Detector"]
    VAD --> STT["Streaming STT (Deepgram Nova-3 / Sarvam / OpenAI)"]
    STT --> LangDetect["Bilingual Language Detector (EN / HI)"]
    LangDetect --> Context["Conversation Manager (State, Intent, Entities)"]
    Context --> ScopeIn["Scenario Scope Validator (Input Guardrails)"]
    ScopeIn -->|"In Scope"| LLM["Streaming LLM (OpenAI / Compatible)"]
    ScopeIn -->|"Out of Scope"| Redirect["Polite Localized Redirection"]
    LLM --> ScopeOut["Scope Validator (Output Leak Guard)"]
    ScopeOut --> TTS["Bilingual TTS (Indian English / Hindi)"]
    Redirect --> TTS
    TTS -->|"Streaming Audio"| LiveKit
    LiveKit -->|"Audio Playback"| User

    subgraph CrossCutting["Cross-Cutting Platform Services"]
        Config["Config & Env Validation (config/settings.py)"]
        Logging["Sanitized Audit Logs (logs/conversations.jsonl)"]
        Analytics["Measured Latency & Session Analytics"]
        Errors["Human-Readable Error Handling"]
    end

    Agent -.-> CrossCutting
    API -.-> CrossCutting
```

---

## Tech Stack

- **Voice & Real-Time Media**: LiveKit Agents (`1.9.0`), `livekit-api`, Silero VAD, LiveKit Turn Detector, `livekit-client`
- **Backend**: Python 3.12, FastAPI, Uvicorn, Pydantic v2, `pydantic-settings`, `structlog`, PyYAML
- **STT / LLM / TTS**: Deepgram Nova-3 / Sarvam / OpenAI STT · OpenAI LLM · OpenAI / ElevenLabs / Sarvam TTS
- **Frontend**: React 19, TypeScript, Vite 6, Tailwind CSS v4, Lucide Icons, Web Audio API
- **Testing & Deployment**: Pytest, `pytest-asyncio`, Docker, Docker Compose, Nginx, Render-compatible API

---

## Repository Structure

```text
vanipulse-ai-voicebot/
├── config/
│   ├── prompts/
│   │   ├── presale_prompts.py           # Scenario-aware prompt & greeting builder
│   │   ├── presale_system_prompt.txt    # Presales system prompt template
│   │   ├── sales_system_prompt.txt      # Sales system prompt template
│   │   └── marketing_system_prompt.txt  # Marketing system prompt template
│   ├── scenarios/
│   │   ├── presale_config.yaml          # Presales scenario config & EN/HI voice profile
│   │   ├── sales_config.yaml            # Sales scenario config
│   │   ├── marketing_config.yaml        # Marketing scenario config
│   │   └── presale.yaml                 # Legacy Presales config (retained)
│   └── settings.py                      # Environment validation & config
├── src/
│   ├── api.py                           # FastAPI endpoints & error handlers
│   ├── conversation_manager.py          # State, entities, intent, sentiment, analytics
│   ├── language_detector.py             # Fast EN/HI & Hinglish detector
│   ├── livekit_manager.py               # LiveKit JWT, agent worker, DataChannel events
│   ├── llm_processor.py                 # LLM factory & prompt/scope wiring
│   ├── logging_config.py                # Secret-scrubbed structlog & JSONL audit logger
│   ├── main.py                          # CLI entrypoint (api / agent)
│   ├── scope_validator.py               # Input & output guardrail engine
│   ├── stt_engine.py                    # Streaming STT factory & noise filter
│   └── tts_engine.py                    # Bilingual Indian EN/HI TTS factory
├── frontend/                            # React + Vite + TypeScript WebRTC UI
├── tests/                               # 30 automated pytest tests
├── docs/
│   ├── test-conversations/              # 15 documented EN/HI transcripts (5 per scenario)
│   ├── presentation/                    # 8-slide PPTX & Markdown presentation
│   ├── ARCHITECTURE.md
│   ├── SETUP.md
│   ├── DEPLOYMENT.md
│   ├── TROUBLESHOOTING.md
│   ├── ERROR_HANDLING.md
│   ├── QA_REPORT.md
│   ├── PERFORMANCE_REPORT.md
│   ├── DEMO_GUIDE.md
│   └── Q&A_PREPARATION.md
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── pyproject.toml
└── .env.example
```

---

## Prerequisites & Environment Configuration

- **Python** 3.10+ (tested on 3.12.3), **Node.js** 20+ & **npm**
- **LiveKit Server** (e.g., [LiveKit Cloud](https://cloud.livekit.io))
- Copy `.env.example` to `.env` (keep all secrets out of Git) and configure:
  - `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`
  - `DEEPGRAM_API_KEY` (or `SARVAM_API_KEY`) and `OPENAI_API_KEY`
  - Optional: `ELEVENLABS_API_KEY`, `SARVAM_API_KEY`, `ACTIVE_SCENARIO=presale`

---

## Local Setup & Startup

### Backend & LiveKit Agent

```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # Windows PowerShell
pip install -r requirements.txt
cp .env.example .env
```

Terminal 1 (FastAPI Control Plane):
```bash
python -m src.main api
```

Terminal 2 (LiveKit Voice Agent Worker):
```bash
python -m src.main agent dev
```

### Frontend

Terminal 3:
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

---

## Testing

```bash
# Run all 30 automated Python tests
python -m pytest -v tests/

# TypeScript check & Vite production build
cd frontend && npm run build
```

---

## Documentation & Deliverables

- **Setup & Operations:** [Setup Guide](docs/SETUP.md) · [Architecture](docs/ARCHITECTURE.md) · [Deployment (Render / Docker / Frontend)](docs/DEPLOYMENT.md) · [Error Handling](docs/ERROR_HANDLING.md) · [Troubleshooting](docs/TROUBLESHOOTING.md)
- **Evaluation & QA:** [Demo Guide](docs/DEMO_GUIDE.md) · [QA Report](docs/QA_REPORT.md) · [Performance Report](docs/PERFORMANCE_REPORT.md) · [Evaluator Q&A](docs/Q&A_PREPARATION.md)
- **Transcripts & Slides:** [15 Test Conversation Transcripts](docs/test-conversations/README.md) · [Presentation Slides (PPTX & Markdown)](docs/presentation/SLIDES.md)

---

## Known Limitations

- **External Credentials Required for Live Audio:** Live microphone-to-speaker calls require valid LiveKit, STT, LLM, and TTS keys in `.env`; without keys, `/health` reports `livekit_configured: false` and `/api/session/token` returns HTTP `503`.
- **Scenario Maturity:** **Presales** is the primary end-to-end UI & demo scenario. **Sales** and **Marketing** have dedicated YAML configs, system prompts, scope rules, `/api/session/token` support, and unit tests, while the frontend defaults to `ACTIVE_SCENARIO` without a UI scenario picker.
- **Accent Fidelity:** Native `en-IN` accent depends on selecting Sarvam (`bulbul:v3`) or an Indian-English ElevenLabs voice; OpenAI `gpt-4o-mini-tts` uses style instructions on a best-effort basis.
- **Session Storage:** `ConversationManager` keeps active session state in memory; multi-replica horizontal scaling requires Redis or an external store.

## Future Improvements

1. Add Redis-backed shared session storage for multi-worker horizontal scaling.
2. Add an optional scenario switcher (`Presales` / `Sales` / `Marketing`) in the frontend header for side-by-side demos.
3. Add automated end-to-end WebRTC audio integration tests against a LiveKit sandbox room in CI.
