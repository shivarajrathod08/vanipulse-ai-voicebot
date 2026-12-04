# Local Development Setup Guide

## 1. Prerequisites
- **Python** 3.10+ (tested on Python 3.12.3)
- **Node.js** 20+ and **npm** (tested on Node v24.13.0)
- **LiveKit Server** (free [LiveKit Cloud](https://cloud.livekit.io) project or self-hosted `livekit-server`)
- **API Keys**:
  - `OPENAI_API_KEY` (LLM + default TTS/STT)
  - `DEEPGRAM_API_KEY` (default Nova-3 bilingual English + Hindi STT)
  - Optional: `SARVAM_API_KEY` (native `en-IN` / `hi-IN` STT & TTS) or `ELEVENLABS_API_KEY`

## 2. Python Virtual Environment & Dependencies

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements.txt
```

## 3. Environment Variable Configuration

```bash
cp .env.example .env
```

Edit `.env` and populate your credentials (never commit `.env`):
```env
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=your_livekit_key
LIVEKIT_API_SECRET=your_livekit_secret
DEEPGRAM_API_KEY=your_deepgram_key
OPENAI_API_KEY=your_openai_key
ACTIVE_SCENARIO=presale
```

Optional: pre-download local turn-detector weights before your first live voice call:
```bash
python -m src.main agent download-files
```

## 4. Start Backend API & LiveKit Agent

Terminal 1 — FastAPI Control Plane:
```bash
python -m src.main api
```
Verify:
```bash
curl http://127.0.0.1:8000/health
```

Terminal 2 — LiveKit Voice Agent Worker:
```bash
python -m src.main agent dev
```

## 5. Start Frontend

Terminal 3:
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. During local development, Vite proxies `/api` and `/health` to `http://127.0.0.1:8000`.

## 6. Run Tests & Production Build Check

```bash
# Backend automated test suite (30 tests)
python -m pytest -v tests/

# Frontend TypeScript check & production bundle
cd frontend && npm run build
```
