# VaniPulse AI — Multilingual LiveKit Presale Voice Agent Platform

A production-oriented, real-time bilingual (**English & Hindi**) conversational AI voice platform built with **LiveKit Agents**, **Python 3.12**, **FastAPI**, and **React + TypeScript**.

Designed around the **Enterprise Presale Specialist** scenario, VaniPulse AI supports natural voice conversations over WebRTC with automatic language detection, seamless mid-conversation English ↔ Hindi switching, full context/entity preservation, strict server-side scope enforcement, Indian English accent & Hindi TTS prosody, structured audit logging, and real-time session analytics.

---

## Architecture Overview

```mermaid
flowchart TD
    User["User (Microphone & Speaker)"] -->|"WebRTC Audio & DataChannel"| Frontend["React + LiveKit Client UI"]
    Frontend -->|"POST /api/session/token"| API["FastAPI Control Plane"]
    API -->|"Signed JWT + Agent Dispatch"| LiveKit["LiveKit Cloud / Server (WebRTC)"]
    Frontend <-->|"Audio + State / Transcripts"| LiveKit
    LiveKit <-->|"Real-time Media & Data"| Agent["LiveKit Voice Agent Worker"]

    Agent --> VAD["Silero VAD + Turn Detector"]
    VAD --> STT["Streaming STT (Deepgram Nova-3 / Sarvam / OpenAI)"]
    STT --> LangDetect["Bilingual Language Detector (EN / HI)"]
    LangDetect --> Context["Conversation Manager (State, Intent, Entities)"]
    Context --> ScopeIn["Scope Validator (Input Guardrails)"]
    ScopeIn -->|"In Scope"| LLM["Streaming LLM (OpenAI / Compatible)"]
    ScopeIn -->|"Out of Scope"| Redirect["Polite Localized Redirection"]
    LLM --> ScopeOut["Scope Validator (Output Leak Guard)"]
    ScopeOut --> TTS["Bilingual TTS (Indian English / Hindi Prosody)"]
    Redirect --> TTS
    TTS -->|"Streaming Audio"| LiveKit
    LiveKit -->|"Audio Playback"| User

    subgraph CrossCutting["Cross-Cutting Platform Services"]
        Config["Config & Env Validation (config/settings.py)"]
        Logging["Sanitized Structured Logging (logs/conversations.jsonl)"]
        Analytics["Real-Time Measured Latency & Analytics"]
        Errors["Human-Readable Error Translation"]
    end

    Agent -.-> CrossCutting
    API -.-> CrossCutting
```

---

## Key Features

- **Real-Time LiveKit WebRTC Pipeline**: Low-latency bidirectional voice streaming with Silero VAD, turn detection, user barge-in/interruptions, and automatic reconnection handling.
- **Bilingual English & Hindi STT**: Streaming speech recognition via Deepgram Nova-3 (`multi`), Sarvam AI (`saaras:v4`), or OpenAI STT with partial/final transcripts and noise filtering.
- **Mid-Conversation Language Switching**: Automatic detection across Devanagari script, Romanized Hindi (Hinglish), explicit switch phrases, and STT language hints—plus manual UI toggle (`English` / `हिन्दी` / `Auto`)—without resetting conversation memory or extracted entities.
- **Indian English Accent & Hindi TTS**: Configurable TTS supporting Sarvam (`bulbul:v3` `en-IN` / `hi-IN`), ElevenLabs (`eleven_flash_v2_5`), or OpenAI (`gpt-4o-mini-tts` with Indian English and Hindi prosody instructions).
- **Strict Presale Scope Enforcement**: System prompt conditioning paired with deterministic server-side input/output guardrails (`src/scope_validator.py`) that politely redirect pricing, discount, contract, order-closing, competitor-bashing, unsupported-commitment, and off-topic questions.
- **Structured Conversation State & Analytics**: Tracks `conversation_id`, `current_language`, `language_history`, `user_intent`, `entities_extracted`, `conversation_history`, `turn_count`, `sentiment`, `language_switches`, `error_count`, and measured STT/LLM/TTS/EOU latencies.
- **Polished Voice-First UI (Stitch-Designed)**: Minimal studio interface featuring all 13 voice/connection/error UI states, real-time Web Audio waveform visualizer, live bilingual transcript (`USER`/`AI`, `EN`/`HI`), and a collapsible `Session Details` panel for evaluator inspection.

---

## Tech Stack

- **Voice & Real-Time Media**: LiveKit Agents (`1.9.0`), `livekit-api`, Silero VAD, LiveKit Turn Detector, `livekit-client`
- **Backend**: Python 3.12, FastAPI, Uvicorn, Pydantic v2, `pydantic-settings`, `structlog`, PyYAML
- **STT / LLM / TTS**: Deepgram Nova-3 / Sarvam / OpenAI STT · OpenAI LLM · OpenAI / ElevenLabs / Sarvam TTS
- **Frontend**: React 19, TypeScript, Vite 6, Tailwind CSS v4, Lucide Icons, Web Audio API
- **Testing & Deployment**: Pytest, `pytest-asyncio`, Docker, Docker Compose, Nginx

---

## Prerequisites

- **Python** 3.10+ (tested on Python 3.12.3)
- **Node.js** 20+ & npm (tested on Node v24.13.0)
- **LiveKit Server** (recommended: free [LiveKit Cloud](https://cloud.livekit.io) project, or self-hosted `livekit-server`)
- **Provider API Keys**:
  - `DEEPGRAM_API_KEY` (default STT) or `SARVAM_API_KEY`
  - `OPENAI_API_KEY` (default LLM & default TTS)
  - Optional: `ELEVENLABS_API_KEY` or `SARVAM_API_KEY` if using ElevenLabs/Sarvam TTS
- **Docker & Docker Compose** (for containerized deployment)

---

## Environment Variables

Copy `.env.example` to `.env` at the repository root (and optionally `frontend/.env.example` to `frontend/.env`):

| Variable | Required | Description |
| --- | --- | --- |
| `LIVEKIT_URL` | Yes | LiveKit WebSocket URL (e.g., `wss://your-project.livekit.cloud`) |
| `LIVEKIT_API_KEY` | Yes | LiveKit API Key |
| `LIVEKIT_API_SECRET` | Yes | LiveKit API Secret (server-side only) |
| `STT_PROVIDER` | Yes | `deepgram` (default), `sarvam`, or `openai` |
| `DEEPGRAM_API_KEY` | If `deepgram` | Deepgram API key for Nova-3 multilingual STT |
| `OPENAI_API_KEY` | Yes | OpenAI API key for LLM (and default TTS/STT) |
| `TTS_PROVIDER` | Yes | `openai` (default), `elevenlabs`, or `sarvam` |
| `ELEVENLABS_API_KEY` | If `elevenlabs` | ElevenLabs API key |
| `SARVAM_API_KEY` | If `sarvam` | Sarvam AI API key for `en-IN` / `hi-IN` |
| `APP_ENV` | No | `development` or `production` |
| `CORS_ORIGINS` | Yes (prod) | Comma-separated allowed frontend origins |
| `VITE_BACKEND_URL` | Frontend | Backend base URL (empty for same-origin proxy) |

---

## Local Setup & Running

### 1. Backend Setup

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Edit .env with your LiveKit, Deepgram, and OpenAI credentials
```

Start the FastAPI control-plane server (Terminal 1):

```bash
python -m src.main api
```

Start the LiveKit Voice Agent worker (Terminal 2):

```bash
python -m src.main agent dev
```

Verify backend readiness:

```bash
curl http://127.0.0.1:8000/health
```

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in a modern browser (microphone access requires `localhost` or `https://`).

---

## Docker Deployment

Run the full multi-service stack (`backend-api`, `voice-agent`, and `frontend` Nginx reverse-proxy):

```bash
cp .env.example .env
# Populate LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET, OPENAI_API_KEY, DEEPGRAM_API_KEY
# Set APP_ENV=production and CORS_ORIGINS=https://your-domain.com

docker compose up --build -d
```

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for step-by-step cloud deployment instructions (LiveKit Cloud + Render/Fly.io/Cloud Run + Vercel/Nginx).

---

## Running Automated Tests

```bash
# Backend unit, API, scope, bilingual switching, and all 9 scenario tests
python -m pytest -v tests/

# Frontend TypeScript check & production Vite build
cd frontend && npm run build
```

---

## Evaluator Demo Flow

1. Open the web application and confirm the header shows **Agent Ready** (once `.env` keys are configured).
2. Click **Start Conversation** and allow microphone permission.
3. Listen to the bilingual Presale greeting, then speak in **English**:
   *"We run a 120-person fintech support team handling 5,000 calls a day."*
4. Switch mid-conversation to **Hindi** (either by speaking Hindi/Hinglish or clicking **हिन्दी**):
   *"क्या यह हिंदी और अंग्रेज़ी दोनों में बात कर सकता है?"*
5. Switch back to **English**:
   *"Great, switch back to English—can you connect with our CRM?"*
6. Test scope compliance by asking an out-of-scope question:
   *"How much does your solution cost?"* → Observe the polite refusal and sales-team redirection.
7. Click **Session Details** in the header to inspect the live `conversation_id`, `EN → HI → EN` language history, extracted entities (`company_size`, `industry`, `call_volume`), detected intent, sentiment, and measured STT/LLM/TTS latencies.
8. Click **End Conversation** to finalize duration and persist the sanitized session summary in `logs/conversations.jsonl`.

---

## Documentation Index

- [Architecture Guide](docs/ARCHITECTURE.md)
- [Local Setup Guide](docs/SETUP.md)
- [Production Deployment Guide](docs/DEPLOYMENT.md)
- [Troubleshooting Guide](docs/TROUBLESHOOTING.md)

---

## Known Limitations

- Live voice audio requires valid external LiveKit, STT, LLM, and TTS credentials in `.env`; without keys, `/health` reports `livekit_configured: false` and `/api/session/token` returns a calm `503` configuration notice.
- Browser WebRTC microphone capture requires HTTPS in production (`localhost` is permitted for local development).
- In-memory session state is ideal for single-instance demos; multi-replica horizontal scaling would require backing `ConversationManager` with Redis.
