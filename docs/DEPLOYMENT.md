# Production Deployment Guide — VaniPulse AI

This guide explains the backend deployment on **Render**, LiveKit Agent Worker deployment (including local execution for live evaluations), frontend hosting options, and Docker Compose deployment.

---

## 1. Architecture Separation in Production

VaniPulse AI has three runtime components:
1. **FastAPI Control Plane (`python -m src.main api`)**: Stateless HTTP API issuing LiveKit tokens and serving `/health` + `/api/*`. Compatible with Render Web Services.
2. **LiveKit Voice Agent Worker (`python -m src.main agent start`)**: Long-running stateful WebSocket/WebRTC worker that joins LiveKit rooms and runs VAD, STT, LLM, and TTS. **This must run as a dedicated always-on background worker (or locally during demos)—it is NOT executed inside the Render Web Service HTTP process.**
3. **React SPA (`frontend/dist/`)**: Static web frontend connecting to the FastAPI backend and LiveKit WebRTC SFU.

---

## 2. Render Backend Deployment (FastAPI API)

To deploy or maintain the FastAPI backend on **Render**:

1. **Service Type:** Web Service (Docker runtime using root `Dockerfile`, or Python runtime).
2. **Start Command:** `python -m src.main api` (default `CMD` in `Dockerfile`).
3. **Health Check Path:** `/health` (returns HTTP `200` with `{"status": "healthy", ...}`).
4. **Required Render Environment Variables:**
   - `APP_ENV=production`
   - `LOG_LEVEL=INFO`
   - `LIVEKIT_URL=wss://<your-project>.livekit.cloud`
   - `LIVEKIT_API_KEY=<your-livekit-key>`
   - `LIVEKIT_API_SECRET=<your-livekit-secret>`
   - `LIVEKIT_AGENT_NAME=vanipulse-presale-agent`
   - `CORS_ORIGINS=https://<your-frontend-domain>` *(must NOT contain `localhost` or `127.0.0.1` in production)*
   - `ACTIVE_SCENARIO=presale`

---

## 3. LiveKit Agent Worker Deployment Options

### Option A: Local Agent Execution for Live Demonstrations (Recommended for Screening)
You can point a locally running LiveKit Agent Worker at your **same LiveKit Cloud project** used by the Render backend:
1. Configure `.env` locally with the exact same `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `LIVEKIT_AGENT_NAME`, plus your `DEEPGRAM_API_KEY` / `OPENAI_API_KEY`.
2. Run:
   ```bash
   python -m src.main agent dev
   ```
3. When a user clicks **Start Conversation** in the deployed frontend, Render mints the room token and LiveKit Cloud dispatches the room job directly to your local worker.

### Option B: Cloud Worker Service (Render Background Worker / Fly.io / Cloud Run / VM)
- Deploy the root `Dockerfile` as a **Background Worker** (no public HTTP port required, no scale-to-zero) with command:
  ```bash
  python -m src.main agent start
  ```
- Supply all LiveKit and STT/LLM/TTS API keys via platform secrets.

---

## 4. Frontend Deployment Options

### Option A: Static Hosting (Vercel / Netlify / Cloudflare Pages)
1. **Root Directory:** `frontend`
2. **Build Command:** `npm ci && npm run build`
3. **Output Directory:** `dist`
4. **Environment Variables:**
   - `VITE_BACKEND_URL=https://<your-render-backend>.onrender.com`
   - `VITE_LIVEKIT_URL=wss://<your-project>.livekit.cloud` *(optional fallback)*
5. Ensure `CORS_ORIGINS` on Render includes your exact HTTPS frontend URL.

### Option B: Docker + Nginx (Included)
`frontend/Dockerfile` builds the Vite bundle and serves it via `nginx:1.27-alpine` (`frontend/nginx.conf`), reverse-proxying `/api/` and `/health` to `backend-api:8000`.

---

## 5. Full Docker Compose Deployment (Single Host)

```bash
cp .env.example .env
# Populate credentials, set APP_ENV=production and CORS_ORIGINS=https://your-domain.com
docker compose up --build -d
docker compose ps
```

---

## 6. Production Verification Checklist

- [ ] `GET /health` returns HTTP `200` with `livekit_configured: true`
- [ ] Frontend is served over `https://` (required by browsers for WebRTC microphone access)
- [ ] `LIVEKIT_URL` uses `wss://`
- [ ] `CORS_ORIGINS` contains only your production HTTPS frontend origin(s)
- [ ] LiveKit Agent Worker is running (`agent start` or `agent dev`) with matching `LIVEKIT_AGENT_NAME`
- [ ] `.env` is excluded from Git and no secrets appear in logs
