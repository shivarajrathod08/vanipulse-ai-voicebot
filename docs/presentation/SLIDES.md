# VaniPulse AI — Project Presentation (8 Slides)

> An editable PowerPoint version is saved alongside this file at [VaniPulse_AI_Presentation.pptx](VaniPulse_AI_Presentation.pptx).

---

## Slide 1: Project Introduction — VaniPulse AI
**Subtitle:** Multilingual LiveKit Voice Agent Platform (English & Hindi)
- **Project:** MCUBE Voicebot LiveKit Screening Submission
- **Core Purpose:** Real-time bilingual Enterprise Presale Voice Assistant powered by WebRTC
- **Primary Scenario:** Presales Discovery & Qualification (with Sales & Marketing scenario configurations integrated)
- **Key Differentiator:** Seamless mid-conversation English ↔ Hindi switching with full context preservation and strict server-side scope guardrails

---

## Slide 2: Problem Statement & Objectives
- **Problem:** Enterprise callers often switch naturally between English and Hindi mid-call; rigid IVRs and monolingual bots lose context or give off-scope answers.
- **Technical Objectives:**
  1. Low-latency bidirectional WebRTC audio via LiveKit Agents (`< 2.5s` target)
  2. Bilingual EN/HI speech recognition with partial/final live transcripts
  3. Mid-call language detection & switching without restarting conversation state
  4. Indian English & Hindi TTS prosody support
  5. Strict Presales compliance guardrails, sanitized JSONL logging, and Docker/Render deployment readiness

---

## Slide 3: System Architecture
- **Frontend (`React 19 + TypeScript + livekit-client`):** Voice-first studio UI with 13 states, Web Audio waveform, EN/HI/Auto toggle, and collapsible Session Details.
- **Control Plane (`FastAPI`):** `/health`, scoped LiveKit JWT issuance + `RoomAgentDispatch`, session state & analytics APIs.
- **Voice Worker (`LiveKit AgentServer`):** Silero VAD → Turn Detector → Streaming STT → Language Detector → Conversation Manager → Scope Validator → Streaming LLM → Bilingual TTS.
- **Persistence & Security:** Secret-scrubbed `structlog` + `logs/conversations.jsonl`, strict CORS & production env checks.

---

## Slide 4: Technology Stack
- **Real-Time Media & Agent Runtime:** LiveKit Agents `1.9.0`, `livekit-api`, Silero VAD, LiveKit Turn Detector, `livekit-client`
- **Backend & Validation:** Python `3.12`, FastAPI, Uvicorn, Pydantic v2, `pydantic-settings`, `structlog`, PyYAML
- **AI Providers (Configurable):**
  - STT: Deepgram Nova-3 (`multi`) / Sarvam (`saaras:v4`) / OpenAI STT
  - LLM: OpenAI (`gpt-4o-mini`, `temperature=0.4`, `max_tokens=260`)
  - TTS: OpenAI (`gpt-4o-mini-tts`), ElevenLabs (`eleven_flash_v2_5`), or Sarvam (`bulbul:v3` `en-IN`/`hi-IN`)
- **Frontend & Infra:** React 19, Vite 6, Tailwind CSS v4, Docker, Docker Compose, Nginx, Render-compatible API

---

## Slide 5: LiveKit, STT, LLM & TTS Workflow
1. User clicks **Start Conversation** → Browser checks microphone → FastAPI issues scoped JWT & dispatches room agent.
2. Silero VAD + Turn Detector capture natural speech boundaries and allow caller barge-in/interruptions.
3. Streaming STT emits partial & final transcripts + language signals (`vanipulse.transcript`).
4. `PresaleVoiceAgent.on_user_turn_completed` detects language, validates input scope, and updates system memory.
5. Streaming LLM generates concise 2–3 sentence replies while `llm_node` runs an output leak check before TTS streams audio back over WebRTC.

---

## Slide 6: Multilingual Functionality & Scenario Handling
- **Language Detection (`< 1 ms` measured locally):** Combines explicit switch phrases, Devanagari script density, Hinglish markers, and STT tags.
- **Zero-Restart Switching:** `update_options()` updates TTS/STT dynamically while `ConversationManager` retains `entities_extracted` (`company_size`, `industry`, `call_volume`, `current_solution`) and turn history.
- **Three Scenarios (`config/scenarios/` & `config/prompts/`):**
  - **Presales (Primary):** Discovery, qualification, capabilities, polite pricing/discount/competitor redirects.
  - **Sales:** Qualitative packaging & ROI alignment; blocks unauthorized discounts/voice payments.
  - **Marketing:** Webinars, use cases, whitepapers; routes pricing/scoping to Presales/Sales.

---

## Slide 7: Testing, QA & Observed Results
- **Automated Test Suite (`python -m pytest -v tests/`):** **30 / 30 passed** in **17.28s** (0 failed, 0 skipped).
- **Frontend Build (`npm run build`):** TypeScript (`tsc -b`) + Vite production bundle passed cleanly.
- **Local Benchmarks (400 runs):**
  - Language detection mean: `0.0229 ms` (p95 `0.0392 ms`)
  - Scope validation mean: `0.0309 ms` (p95 `0.0574 ms`)
- **Honest Verification Boundary:** Live external STT/LLM/TTS latency & end-to-end audio calls are pending external API credentials in `.env` (real `MetricsCollectedEvent` hooks are wired for live collection).

---

## Slide 8: Deployment, Demo Flow & Future Improvements
- **Deployment:** Render-compatible FastAPI Web Service (`python -m src.main api`, `/health`), separate LiveKit Agent Worker (`agent start` or local `agent dev` for demos), static React SPA or Docker Compose (`backend-api` + `voice-agent` + `frontend` Nginx).
- **Live Demo Flow:** Start Call (EN) → Share company context → Switch to Hindi → Switch back to English → Ask pricing (verify redirect) → Inspect `Session Details` & `logs/conversations.jsonl`.
- **Known Limitations & Future Work:** External keys needed for live voice; in-memory `ConversationManager` (Redis planned for multi-replica scaling); frontend scenario selector dropdown planned for Presales/Sales/Marketing switching.
