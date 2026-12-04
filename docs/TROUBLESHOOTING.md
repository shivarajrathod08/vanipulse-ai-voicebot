# Troubleshooting Guide

## 1. "Voice server credentials are not configured yet" (HTTP 503)
- **Cause**: `LIVEKIT_URL`, `LIVEKIT_API_KEY`, or `LIVEKIT_API_SECRET` is empty in `.env`.
- **Fix**: Populate those variables from your LiveKit Cloud project dashboard and restart `python -m src.main api` and `python -m src.main agent dev`.

## 2. Agent Connects to Room But Does Not Speak
- **Cause**: The LiveKit Agent Worker (`python -m src.main agent dev` / `start`) is not running, or `LIVEKIT_AGENT_NAME` differs between API and worker, or STT/LLM/TTS provider keys are invalid.
- **Fix**:
  1. Confirm the worker process is running and registered with `LIVEKIT_AGENT_NAME=vanipulse-presale-agent`.
  2. Check `/health` to confirm `voice_providers_configured: true`.
  3. Inspect worker stdout logs for provider authentication warnings.

## 3. Microphone Permission Denied in Browser
- **Cause**: Browser blocked microphone access, or page is served over plain `http://` on a non-localhost domain.
- **Fix**: Serve the frontend over `https://` in production (or `http://localhost:5173` locally), click the site permissions icon in the address bar, allow Microphone, and click **Retry Microphone Access**.

## 4. Language Not Switching Automatically
- **Cause**: Language switcher in header may be manually locked to `English` or `हिन्दी`.
- **Fix**: Click **Auto** in the header language control to re-enable automatic mid-conversation EN/HI detection, or explicitly click `English` / `हिन्दी`.

## 5. Production Startup Fails with `ConfigurationError`
- **Cause**: When `APP_ENV=production`, `config/settings.py` blocks `localhost` or `127.0.0.1` in `CORS_ORIGINS` and requires `wss://` for `LIVEKIT_URL`.
- **Fix**: Set `CORS_ORIGINS=https://your-domain.com` and `LIVEKIT_URL=wss://your-project.livekit.cloud`.
