# Error Handling & Resilience Guide — VaniPulse AI

This document explains how VaniPulse AI handles external API failures, invalid requests, WebRTC connection drops, missing microphone permissions, and unexpected runtime exceptions without crashing or leaking secrets.

---

## 1. Configuration & Startup Errors

- **Mechanism:** `config/settings.py` validates environment variables via Pydantic v2 (`Settings`) and `validate_required_credentials()`.
- **Behavior:**
  - Starting the LiveKit agent worker (`python -m src.main agent start`) without required keys fails fast with a human-readable `[Configuration Error]` message listing missing variable names (never printing values).
  - Starting the FastAPI control plane (`python -m src.main api`) stays online so `GET /health` can truthfully report `livekit_configured: false` / `voice_providers_configured: false`, while `POST /api/session/token` returns HTTP `503` with a structured user-friendly notice.

## 2. External Provider Failures (STT / LLM / TTS)

- **STT Errors (`src/stt_engine.py` → `classify_stt_error`):**
  - `401 / Unauthorized` → `"Voice recognition service credentials need attention. Please verify server configuration."`
  - `Timeout` → `"Speech recognition timed out briefly. Please speak again when ready."`
  - `429 / Quota` → `"Voice recognition service is temporarily busy. Retrying automatically..."`
- **General Pipeline Errors (`src/livekit_manager.py` → `to_human_readable_error`):**
  - Catches `AgentSession` `"error"` events, increments `error_count`, logs sanitized metadata (`record_error`), and emits a `vanipulse.error` DataChannel message with calm guidance—never raw Python stack traces.
- **Turn Detector Fallback:**
  - If `inference.TurnDetector` cannot initialize (e.g., offline model unavailable), `create_agent_server` logs `turn_detector_init_fallback_vad` and falls back to Silero VAD (`turn_detection="vad"`).

## 3. WebRTC & Network Interruptions

- **Backend & LiveKit:** `RoomOptions(close_on_disconnect=True)` ensures clean session finalization on drop.
- **Frontend (`frontend/src/hooks/useVoiceAgent.ts`):**
  - `RoomEvent.Reconnecting` switches the UI to the amber `reconnecting` state (`"Connection interrupted. We're trying to reconnect..."`).
  - `RoomEvent.Reconnected` restores `listening` state and sends `{"type": "request_state"}` to resynchronize `Session Details`.
  - `RoomEvent.Disconnected` transitions cleanly to `ended` or `connection_error` with a **Retry Connection** button.

## 4. Microphone & No-Speech Edge Cases

- **Microphone Permission Denied (`NotAllowedError`) / Missing Hardware (`NotFoundError`):**
  - Probed upfront before requesting a LiveKit token; surfaces a calm rose recovery banner with **Retry Microphone Access**.
- **Background Noise / Empty Transcripts:**
  - `is_meaningful_transcript()` filters punctuation-only or filler noise (`"..."`, `"uh"`, `"um"`) and raises `llm.StopResponse()` so the LLM is never triggered on ambient noise.
- **User Silence (`user_away_timeout`):**
  - Emits `no_speech_detected` over `vanipulse.state` with a localized English/Hindi prompt encouraging the user to speak closer to the mic.

## 5. Invalid API Inputs & Unhandled Exceptions

- **Input Validation:** FastAPI + Pydantic v2 validate `TokenRequest` and `LanguageUpdateRequest` (`422 Unprocessable Entity` on invalid language/scenario/length).
- **Missing Sessions:** Unknown `conversation_id` returns HTTP `404` (`session_not_found`).
- **Global Exception Handler (`src/api.py`):** Catches unexpected errors, logs only `error_type`, and returns HTTP `500` with a safe generic message.
- **Secret Scrubbing (`src/logging_config.py`):** `sanitize_text()` and `_scrub_secrets_processor` redact `sk-*`, `Bearer *`, `api_key`, `api_secret`, and JWT tokens from console logs and `logs/conversations.jsonl`.
