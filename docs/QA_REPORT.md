# Quality Assurance (QA) Report — VaniPulse AI

## 1. Test Environment

- **Operating System:** Windows (`win32`)
- **Python Runtime:** Python 3.12.3 (virtual environment `.venv`)
- **Test Runner:** `pytest 9.2.0` with `pytest-asyncio 1.5.0` and `anyio 4.16.0`
- **Frontend Build Toolchain:** Node.js `v24.13.0`, npm `11.6.2`, TypeScript `tsc -b`, Vite `6.4.6`
- **External Provider Keys in Environment:** None configured (provider factories and FastAPI endpoints tested locally; LiveKit agent turn hooks tested with mocked `rtc.Room` and `AgentSession.say` without live external network calls)

---

## 2. Test Execution Commands

```bash
# Backend automated test suite
python -m pytest -v tests/

# Frontend TypeScript check & production build
cd frontend && npm run build
```

---

## 3. Automated Test Summary

| Metric | Observed Result |
| --- | --- |
| **Total Tests Executed** | **30** |
| **Passed Tests** | **30** |
| **Failed Tests** | **0** |
| **Skipped Tests** | **0** |
| **Execution Duration** | **17.28s** |

### Breakdown by Test Module

| Test File | Scope Covered | Passed / Total |
| --- | --- | --- |
| `tests/test_language_detector.py` | English, Devanagari Hindi, Hinglish, explicit switch commands, STT locale normalization | 5 / 5 |
| `tests/test_scope_validator.py` | Presales in-scope checks, pricing/discount/contract/order/competitor rules, LLM output leak guard | 4 / 4 |
| `tests/test_conversation_manager.py` | Entity & context preservation across EN↔HI switches, measured latency tracking, secret redaction | 2 / 2 |
| `tests/test_engines_and_api.py` | Config validation, STT noise/error mapping, STT/LLM/TTS factory updates, FastAPI endpoints & JWT minting | 4 / 4 |
| `tests/test_scenarios.py` | All 9 screening scenarios (EN, HI, HI→EN, EN→HI, pricing, discount, competitor, noise/no-speech, ICE disconnect) | 9 / 9 |
| `tests/test_scenarios_config.py` | All 3 scenario YAMLs & prompts, Sales/Marketing scope rules, mixed-language detection, Indian TTS profile metadata, JSONL audit logs, scenario token API | 6 / 6 |

---

## 4. Key Functional Verification Areas

### Scope Compliance Test Results
- **Presales (`presale`):** Blocked pricing (`EN` and `HI`), discounts, contract/MSA negotiations, order closing, negative competitor comparisons, and LLM output leaks (e.g., `$499 per month`) with polite localized redirects and `scope_violation_count` increment.
- **Sales (`sales`):** Allowed qualitative packaging tier comparisons (`Growth` vs `Enterprise`), while blocking unauthorized discounts, voice credit-card order closing, and contract redlines.
- **Marketing (`marketing`):** Redirected pricing queries to Presales/Sales while staying aligned with webinar/campaign messaging.

### Language Switching Test Results
- Verified `EN -> HI -> EN` transitions via Devanagari script, Hinglish lexical scoring, mixed-script explicit switch commands (`English में`, `Please switch back to English मुझे रिपोर्ट चाहिए`), and API override (`POST /api/session/{id}/language`).
- Verified `entities_extracted` (`company_size`, `industry`, `call_volume`, `current_solution`) and `turn_count` persist across switches without resetting the session.

### Error-Handling Test Results
- Missing `.env` credentials raise actionable `ConfigurationError` listing exact missing variable names without exposing secrets.
- `POST /api/session/token` returns HTTP `503` (`livekit_not_configured`) when LiveKit credentials are absent, HTTP `422` on invalid language/scenario inputs, and HTTP `404` on unknown session IDs.
- Raw `401 Unauthorized` and `WebRTC ICE failed` exceptions map to calm human-readable messages via `classify_stt_error` and `to_human_readable_error`.
- `ConversationAuditLogger` and `sanitize_text` redact `sk-...` and `Bearer ...` tokens before writing `logs/conversations.jsonl`.

---

## 5. Known Limitations

1. **No Live External Voice Call Executed Here:** Because LiveKit Cloud, Deepgram/Sarvam STT, OpenAI LLM, and TTS API keys are not stored in the repository, end-to-end audio streaming over real WebRTC + external AI providers requires supplying keys in `.env` during live evaluation.
2. **Sales & Marketing Live Voice Parity:** Scenario configs (`sales_config.yaml`, `marketing_config.yaml`), system prompts, `ScopeValidator` rules, and `/api/session/token` scenario selection are implemented and unit-tested, whereas the frontend UI is primarily branded for the Presale demo flow and uses the backend default (`ACTIVE_SCENARIO`) unless requested via API.
3. **Docker Build Execution:** `docker compose config --quiet` passed, while full image builds require starting the local Docker Desktop daemon or deploying on a Linux/Docker host.
