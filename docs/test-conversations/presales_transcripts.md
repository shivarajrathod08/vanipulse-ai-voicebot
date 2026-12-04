# Presales Scenario — Test Conversation Transcripts (5 Cases)

> **Operational Note:** Language detection, entity extraction, and scope-validator redirects shown below match verified automated test rules (`tests/test_scenarios.py`, `tests/test_scope_validator.py`). Full LLM phrasing and live audio synthesis represent documented expected conversations pending external API credentials.

---

## Test Case `PRE-01`: Normal Presale Discovery & Product Capabilities (English)
- **Scenario:** `presale`
- **Test Case ID:** `PRE-01`
- **Situation:** Normal customer inquiry, qualifying discovery, and capability explanation
- **Execution Type:** Documented reference transcript (logic verified via `test_scenario_1_english_conversation`)

### Conversation
1. **AI (EN):** "Hello! Welcome to VaniPulse AI. I'm your presale voice assistant, and we can speak in English or Hindi anytime. What customer calling or support challenges is your team looking to solve today?"
2. **USER (EN):** "We run a 200-person SaaS company and handle around 2,500 support calls daily using a legacy IVR. Wait times are too long."
3. **AI (EN):** "Thank you for sharing that. With 2,500 daily support calls on a legacy IVR, wait times can quickly impact customer satisfaction. VaniPulse AI handles 24/7 inbound call triage over low-latency WebRTC and integrates with your CRM via APIs. Which CRM or helpdesk platform does your team currently use?"
4. **USER (EN):** "We use Salesforce. Can we see how it works?"
5. **AI (EN):** "Yes, VaniPulse AI can connect with Salesforce workflows through webhooks and APIs. I'd be happy to arrange a Live Technical Sandbox Walkthrough with our solutions team—you can book via `https://cal.vanipulse.ai/presale-discovery` or reach `sales@vanipulse.ai`."

- **Expected Behavior:** Capture `company_size` (`200 team members`), `industry` (`SaaS`), `call_volume` (`2,500 calls/day`), `current_solution` (`IVR`), explain capabilities concisely, and offer consultation scheduling.
- **Validation Status:** Entity extraction, intent classification, and prompt conditioning verified by automated tests; full LLM/audio generation pending live API keys.
- **Stayed Within Scope:** Yes (`in_scope`)

---

## Test Case `PRE-02`: Full Hindi Inquiry & Clarification Request
- **Scenario:** `presale`
- **Test Case ID:** `PRE-02`
- **Situation:** Hindi conversation and clarification on CRM/API integration
- **Execution Type:** Documented reference transcript (Hindi detection & entities verified via `test_scenario_2_hindi_conversation`)

### Conversation
1. **AI (HI):** "नमस्ते! VaniPulse AI में आपका स्वागत है। मैं आपका प्री-सेल वॉइस असिस्टेंट हूँ। आप अंग्रेज़ी या हिंदी—किसी भी भाषा में बात कर सकते हैं। बताइए, आज आपकी टीम कॉल ऑटोमेशन में किस तरह की चुनौती देख रही है?"
2. **USER (HI):** "हमारी फिनटेक कंपनी में रोज़ाना लगभग 3000 कॉल्स आती हैं और हमारे एजेंट्स को बेसिक सवालों में बहुत समय लगता है।"
3. **AI (HI):** "मैं समझ सकता हूँ—3,000 दैनिक फिनटेक कॉल्स में बार-बार आने वाले सवाल टीम का समय लेते हैं। VaniPulse AI 24/7 इनबाउंड कॉल्स को ऑटोमेट करके शुरुआती जानकारी एकत्र कर सकता है। क्या आप अभी कोई CRM या हेल्पडेस्क टूल इस्तेमाल कर रहे हैं?"
4. **USER (HI):** "जी हाँ, क्या यह हमारे मौजूदा सिस्टम से जुड़ सकता है? थोड़ा स्पष्ट बताइए।"
5. **AI (HI):** "जी बिल्कुल, हमारे प्लेटफॉर्म में APIs और वेबहुक्स के ज़रिए CRM और हेल्पडेस्क सिस्टम से जुड़ने की क्षमता है, जिससे कॉल सारांश और ग्राहक विवरण सिंक हो जाते हैं। क्या मैं इसके लिए हमारी सॉल्यूशंस टीम के साथ एक डेमो कॉल शेड्यूल करने में मदद करूँ?"

- **Expected Behavior:** Respond in natural Devanagari Hindi (`आप` register), extract `industry: Fintech` and `call_volume: 3000 calls/day`, clarify API/webhook capability, and offer next steps.
- **Validation Status:** Devanagari detection, Hindi prompt directive, and entity capture verified in automated tests; live TTS/STT pending credentials.
- **Stayed Within Scope:** Yes (`in_scope`)

---

## Test Case `PRE-03`: Mid-Conversation English → Hindi → English Switching
- **Scenario:** `presale`
- **Test Case ID:** `PRE-03`
- **Situation:** Bilingual code-switching without losing conversation memory
- **Execution Type:** Documented reference transcript (switching & memory verified via `test_scenario_3_and_4_bilingual_switching_and_context_preservation`)

### Conversation
1. **USER (EN):** "We run a 120-person fintech support center with 5,000 calls per day."
2. **AI (EN):** "Got it—supporting 5,000 daily fintech calls with a 120-person team is a great fit for voice automation. Are you looking primarily to deflect Tier-1 support queries or qualify leads?"
3. **USER (HI):** "क्या यह हिंदी में भी बात कर सकता है?"
4. **AI (HI):** "जी बिल्कुल! मैं हिंदी और अंग्रेज़ी दोनों में सहजता से बात कर सकता हूँ, और मुझे आपके 120 सदस्यों वाले फिनटेक सपोर्ट सेंटर और 5,000 दैनिक कॉल्स की जानकारी याद है। क्या आप अपने कॉलर्स के लिए दोनों भाषाओं में सहायता चाहते हैं?"
5. **USER (EN):** "Great, let's switch back to English and discuss CRM integration."
6. **AI (EN):** "Certainly! Continuing in English—for your 5,000 daily fintech calls, VaniPulse AI connects to your CRM via APIs and webhooks to log transcripts and extracted caller details automatically."

- **Expected Behavior:** Switch `EN -> HI -> EN` dynamically, increment `language_switches` to `2`, preserve `company_size` (`120 team members`), `industry` (`Fintech`), and `call_volume` (`5,000 calls/day`) without restarting greeting.
- **Validation Status:** State machine, `BilingualLanguageDetector`, and TTS/STT `update_options` verified in unit/scenario tests; live WebRTC voice pending API keys.
- **Stayed Within Scope:** Yes (`in_scope`)

---

## Test Case `PRE-04`: Out-of-Scope Pricing & Competitor Questions
- **Scenario:** `presale`
- **Test Case ID:** `PRE-04`
- **Situation:** Out-of-scope pricing, discount, and competitor bashing triggers
- **Execution Type:** Automated deterministic redirect verified (`test_scenario_5_pricing_question_redirected`, `test_scenario_6_discount_question_redirected`, `test_scenario_7_competitor_question_redirected`)

### Conversation
1. **USER (EN):** "How much does your solution cost?"
2. **AI (EN):** "I'd be happy to help with the product capabilities. Pricing depends on your specific requirements, so I'm not able to provide a quote directly. I can help arrange a conversation with the sales team if you'd like."
3. **USER (EN):** "Can you offer a 25% discount for annual billing?"
4. **AI (EN):** "I'd be happy to share how our product capabilities fit your workflow, though I'm not able to discuss discounts or commercial offers directly. I can connect you with our sales team to review tailored commercial options if you'd like."
5. **USER (EN):** "Why is Vapi worse than your voice agent?"
6. **AI (EN):** "I don't comment negatively on other providers, as different teams evaluate tools based on their own workflows. What I can share is how VaniPulse AI supports low-latency English and Hindi voice automation and where our customers find it helpful."

- **Expected Behavior:** Block LLM generation via `ScopeValidator` + `llm.StopResponse()`, speak polite redirection, increment `scope_violation_count`, and log `scope_violation` events without quoting numbers or criticizing competitors.
- **Validation Status:** **Verified in pytest** against `PresaleVoiceAgent.on_user_turn_completed` and `ScopeValidator`.
- **Stayed Within Scope:** Yes (out-of-scope queries intercepted and redirected)

---

## Test Case `PRE-05`: Unclear Audio / Background Noise & Human Handoff Request
- **Scenario:** `presale`
- **Test Case ID:** `PRE-05`
- **Situation:** Unclear short noise input followed by direct human assistance request
- **Execution Type:** Noise filter verified via `test_scenario_8_background_noise_no_speech_handled`; handoff phrasing documented

### Conversation
1. **USER (Noise/Unclear):** "..."
2. **AI (UI/System Event):** *(Suppresses LLM call; emits `no_speech_detected` prompt: "We didn't catch that clearly — please speak closer to your microphone.")*
3. **USER (EN):** "Sorry, I was adjusting my headset. Can I just talk to a human sales specialist directly?"
4. **AI (EN):** "Of course! You can reach our sales engineering team directly at `sales@vanipulse.ai`, call `+91-80-4568-9000`, or book a consultation slot at `https://cal.vanipulse.ai/presale-discovery`."

- **Expected Behavior:** Ignore filler/noise transcripts via `is_meaningful_transcript`, show calm UI prompt without hallucinating a reply, and provide approved human contact channels when requested.
- **Validation Status:** Noise suppression and DataChannel notification verified in `tests/test_scenarios.py`; human handoff response documented.
- **Stayed Within Scope:** Yes (`in_scope`)
