# Production Deployment Guide

This guide covers deploying **VaniPulse AI** in production with separated Backend API, LiveKit Agent Worker, LiveKit Cloud, and Frontend SPA.

---

## 1. LiveKit Configuration

1. Create a project at [LiveKit Cloud](https://cloud.livekit.io) (or deploy `livekit-server` behind TLS).
2. Note your production credentials:
   - `LIVEKIT_URL` (`wss://<project>.livekit.cloud`)
   - `LIVEKIT_API_KEY`
   - `LIVEKIT_API_SECRET`
3. Ensure `LIVEKIT_AGENT_NAME=vanipulse-presale-agent` matches between the FastAPI API service and the Agent Worker service so explicit `RoomAgentDispatch` routes rooms to your worker.

---

## 2. Backend & Agent Worker Container Deployment

The repository provides a production `Dockerfile` running as non-root `appuser` with a built-in `/health` check.

### Option A: Docker Compose (Single VM with Reverse Proxy / TLS)

1. Copy `.env.example` to `.env` and set production values:
   ```env
   APP_ENV=production
   LOG_LEVEL=INFO
   CORS_ORIGINS=https://voice.yourdomain.com
   FRONTEND_URL=https://voice.yourdomain.com
   LIVEKIT_URL=wss://your-project.livekit.cloud
   LIVEKIT_API_KEY=...
   LIVEKIT_API_SECRET=...
   DEEPGRAM_API_KEY=...
   OPENAI_API_KEY=...
   TTS_PROVIDER=openai
   ```
   > **Important:** In `APP_ENV=production`, `config/settings.py` rejects `localhost` / `127.0.0.1` in `CORS_ORIGINS` and requires `wss://` for `LIVEKIT_URL`.

2. Build and start all services:
   ```bash
   docker compose up --build -d
   ```

3. Verify container health:
   ```bash
   docker compose ps
   curl https://voice.yourdomain.com/health
   ```

### Option B: Cloud Container Platforms (Cloud Run / Fly.io / Render / ECS)

Deploy two services from the root `Dockerfile`:
1. **API Service** (`python -m src.main api`):
   - Expose port `8000`
   - Configure health check path: `GET /health`
   - Set environment variables from `.env.example`
2. **Voice Agent Worker** (`python -m src.main agent start`):
   - Long-running worker (minimum 1 instance always running, no scale-to-zero)
   - Same environment variables as API Service
   - Connects outbound over WebSocket to `LIVEKIT_URL`

---

## 3. Frontend Deployment

### Option A: Docker + Nginx (Included)
`frontend/Dockerfile` builds the Vite bundle and serves it via `nginx:1.27-alpine` (`frontend/nginx.conf`), automatically proxying `/api/` and `/health` to `backend-api:8000`.

### Option B: Static Hosting (Vercel / Netlify / Cloudflare Pages)
1. Root directory: `frontend`
2. Build command: `npm ci && npm run build`
3. Output directory: `dist`
4. Environment variables:
   - `VITE_BACKEND_URL=https://api.yourdomain.com`
   - `VITE_LIVEKIT_URL=wss://your-project.livekit.cloud` (optional fallback)
5. Update `CORS_ORIGINS=https://your-frontend.vercel.app` on the backend API service.

---

## 4. Production Verification Checklist

- [ ] `GET /health` returns `{"status": "healthy", "livekit_configured": true, "voice_providers_configured": true}`
- [ ] Frontend served over `https://` (required by browsers for WebRTC microphone access)
- [ ] `LIVEKIT_URL` uses `wss://`
- [ ] `CORS_ORIGINS` contains only your production HTTPS origin(s)
- [ ] No `.env` file or API secrets committed to git
- [ ] End-to-end English → Hindi → English voice test and pricing scope-redirect verified
