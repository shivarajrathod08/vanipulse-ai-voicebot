# Local Development Setup Guide

## 1. Prerequisites
- Python 3.10+ (recommended 3.12)
- Node.js 20+ and npm
- A LiveKit Cloud project (free tier works) or local `livekit-server`
- API keys:
  - `OPENAI_API_KEY` (LLM + default Indian-English/Hindi TTS)
  - `DEEPGRAM_API_KEY` (Nova-3 bilingual English + Hindi STT)
  - Optional: `SARVAM_API_KEY` or `ELEVENLABS_API_KEY`

## 2. Backend Environment

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux/macOS:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and fill in:
```env
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=your_livekit_key
LIVEKIT_API_SECRET=your_livekit_secret
DEEPGRAM_API_KEY=your_deepgram_key
OPENAI_API_KEY=your_openai_key
```

Optional: Download local turn-detector model weights for faster startup:
```bash
python -m src.main agent download-files
```

## 3. Start Backend Services

Terminal 1 — FastAPI Control Plane:
```bash
python -m src.main api
```
Verify: `curl http://127.0.0.1:8000/health`

Terminal 2 — LiveKit Voice Agent Worker:
```bash
python -m src.main agent dev
```

## 4. Start Frontend

Terminal 3:
```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173`. During local dev, Vite proxies `/api` and `/health` to `http://127.0.0.1:8000`.

## 5. Run Tests & Build Verification

```bash
python -m pytest -v tests/
cd frontend && npm run build
```
