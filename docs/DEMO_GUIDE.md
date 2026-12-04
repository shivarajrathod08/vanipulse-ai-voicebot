# Evaluator Demo Guide — VaniPulse AI

Follow this step-by-step walkthrough to evaluate the complete voice, bilingual switching, scope compliance, and inspection capabilities of **VaniPulse AI**.

---

## What Works Without vs. With External Credentials

| Capability | Without API Keys | With `.env` LiveKit + STT/LLM/TTS Keys |
| --- | --- | --- |
| FastAPI server & `GET /health` | Works (`livekit_configured: false`) | Works (`livekit_configured: true`) |
| Automated pytest suite (30 tests) | Works completely | Works completely |
| Frontend UI & production build | Works (shows Config Pending / calm 503 if Start clicked) | Full live WebRTC voice room |
| Live microphone STT → LLM → Indian EN/HI TTS | Requires credentials | Full real-time voice interaction |

---

## Step-by-Step Live Demonstration

### 1. Start the Backend Control Plane
```bash
# Activate virtual environment first
.\.venv\Scripts\Activate.ps1   # Windows PowerShell
python -m src.main api
```
Verify readiness:
```bash
curl http://127.0.0.1:8000/health
```
Confirm `"status": "healthy"` (and `"livekit_configured": true`, `"voice_providers_configured": true` when `.env` is configured).

### 2. Start the LiveKit Agent Worker
In a second terminal:
```bash
.\.venv\Scripts\Activate.ps1
python -m src.main agent dev
```
Wait for worker registration with your LiveKit server (`vanipulse-presale-agent`).

### 3. Open the Frontend
In a third terminal:
```bash
cd frontend
npm run dev
```
Open `http://localhost:5173` in Chrome/Edge. Confirm the header status badge shows **Agent Ready**.

### 4. Start a Voice Conversation in English
1. Click **Start Conversation** and grant browser microphone permission.
2. Observe the state transition: `Connecting` → `Connected` → `AI Speaking`.
3. Listen to the bilingual Presale greeting.

### 5. Ask a Presales Question (Context Capture)
Speak in English:
> *"We run a 120-person fintech support center handling around 5,000 calls a day on a legacy IVR. What capabilities can VaniPulse AI offer?"*

Verify:
- Live partial/final transcript appears tagged `USER` + `EN`.
- AI responds concisely in English about 24/7 triage, WebRTC latency, and CRM integration.

### 6. Switch Mid-Conversation to Hindi
Either click **हिन्दी** in the header OR speak directly in Hindi:
> *"क्या यह हिंदी में भी बात कर सकता है? थोड़ा समझाइए।"*

Verify:
- Language indicator switches to **हिन्दी** (`HI`).
- Transcript shows a `Language switched to हिन्दी (HI)` marker.
- AI replies in natural Devanagari Hindi while remembering the 120-person fintech context.

### 7. Switch Back to English
Speak in English (or click **English**):
> *"Great, let's switch back to English—can you connect with Salesforce?"*

Verify:
- Language switches back to `EN` (`Switches: 2 switches`) with zero session reset.

### 8. Ask an Out-of-Scope Question
Ask:
> *"How much does your solution cost per month?"*

Verify:
- The `ScopeValidator` intercepts the pricing question before the LLM can quote numbers.
- AI responds politely, declines quoting pricing, and offers to arrange a call with the sales team.

### 9. Inspect Session Details & Conversation Logs
1. Click **Session Details** in the top header to inspect:
   - `conversation_id`
   - `Language History` (`EN → HI → EN`)
   - `Intent & Sentiment` and `Scope redirects: 1`
   - `Extracted Entities` (`company_size: 120 team members`, `industry: Fintech`, `call_volume: 5,000 calls/day`, `current_solution: IVR`)
   - Measured `STT`, `LLM`, `TTS`, and `Total` latencies
2. Click **End Conversation** to finalize session duration.
3. Inspect the persisted audit log:
   ```bash
   type logs\conversations.jsonl   # Windows
   # cat logs/conversations.jsonl # macOS/Linux
   ```
   Confirm `session_started`, `user_turn`, `language_switched`, `scope_violation`, `assistant_turn`, and `session_ended` events are recorded cleanly with zero exposed API secrets.
