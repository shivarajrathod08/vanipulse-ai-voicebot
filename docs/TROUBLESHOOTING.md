# Troubleshooting Guide — VaniPulse AI

## 1. Missing API Keys / HTTP 503 on Start Conversation
- **Symptom:** UI shows `"Voice server credentials are not configured yet"` or agent exits with `[Configuration Error]`.
- **Cause:** Required keys (`LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `DEEPGRAM_API_KEY`, `OPENAI_API_KEY`) are empty in `.env`.
- **Fix:** Copy `.env.example` to `.env`, populate all required credentials for your chosen providers, and restart both `python -m src.main api` and `python -m src.main agent dev`.

## 2. LiveKit Connection Problems (ICE / WebSocket Errors)
- **Symptom:** UI transitions to `Reconnecting` or `Connection Notice` after clicking Start Conversation.
- **Cause:** Invalid `LIVEKIT_URL` (must be `wss://` in production), expired token, or firewall blocking WebRTC UDP/TCP ports.
- **Fix:** Confirm `LIVEKIT_URL` matches your LiveKit project, check system clock synchronization (JWT expiry), and verify outbound WebSocket/WebRTC traffic is allowed.

## 3. STT Failures (Deepgram / Sarvam / OpenAI)
- **Symptom:** User speaks but no transcript appears, or UI displays `"Voice recognition service credentials need attention"`.
- **Cause:** Invalid `DEEPGRAM_API_KEY` / `SARVAM_API_KEY`, rate limiting (`429`), or wrong `STT_PROVIDER`.
- **Fix:** Check `GET /health` (`providers.stt`), verify API key quota on your STT dashboard, and inspect worker console logs for `stt_auth_error` or `stt_rate_limit`.

## 4. LLM Failures (No AI Reply / Slow Thinking State)
- **Symptom:** User transcript appears but agent stays in `Thinking` or reports a pipeline hiccup.
- **Cause:** Missing/expired `OPENAI_API_KEY`, invalid `OPENAI_BASE_URL`, or model access restriction on `OPENAI_MODEL`.
- **Fix:** Verify `OPENAI_API_KEY` and `OPENAI_MODEL=gpt-4o-mini` (or your accessible model) in `.env`.

## 5. TTS Failures (Silent Agent / Voice Synthesis Error)
- **Symptom:** AI text appears in Live Transcript, but no audio plays.
- **Cause:** Invalid TTS provider key (`OPENAI_API_KEY`, `ELEVENLABS_API_KEY`, or `SARVAM_API_KEY`), invalid voice ID, or browser autoplay block.
- **Fix:** Confirm `TTS_PROVIDER` matches your configured key, verify browser tab audio is not muted, and test with default `TTS_PROVIDER=openai`.

## 6. Microphone Permissions & Browser Issues
- **Symptom:** `"Microphone access is required to start the voice conversation"` or `"does not support microphone audio capture"`.
- **Cause:** Microphone denied in browser site settings, hardware mic unplugged, or frontend accessed over non-HTTPS remote IP.
- **Fix:** Serve frontend over `https://` (or `http://localhost:5173` locally), allow microphone access in the browser address bar, and click **Retry Microphone Access**. Use up-to-date Chrome, Edge, or Firefox.

## 7. CORS Errors
- **Symptom:** Browser console shows `Access-Control-Allow-Origin` error calling `/api/session/token`.
- **Cause:** Frontend origin is not listed in backend `CORS_ORIGINS`.
- **Fix:** Add your exact frontend origin (e.g., `https://vanipulse.vercel.app`) to `CORS_ORIGINS` (comma-separated, no trailing slash) and restart the backend.

## 8. Language Detection Issues
- **Symptom:** Agent does not switch automatically between English and Hindi.
- **Cause:** Header language control is manually locked to `English` or `हिन्दी` instead of `Auto`, or STT is set to a single language.
- **Fix:** Click **Auto** in the header language control. Verify `STT_PROVIDER=deepgram` uses `nova-3` (`multi`) or `sarvam` uses `saaras:v4`.

## 9. Deployment Problems (Render / Docker)
- **Symptom:** Production backend fails startup with `ConfigurationError`, or agent does not join rooms hosted via Render.
- **Cause:** `APP_ENV=production` rejects `localhost`/`127.0.0.1` in `CORS_ORIGINS` and non-`wss://` `LIVEKIT_URL`; or the LiveKit Agent Worker (`python -m src.main agent start`) is not running alongside the Render Web Service.
- **Fix:** Set production HTTPS origin in `CORS_ORIGINS`, use `wss://` for `LIVEKIT_URL`, and run the Agent Worker either as a separate worker service or locally with matching LiveKit credentials.
