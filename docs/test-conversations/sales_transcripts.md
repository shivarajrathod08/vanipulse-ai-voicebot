# Sales Scenario — Test Conversation Transcripts (5 Cases)

> **Operational Note:** `sales_config.yaml`, `sales_system_prompt.txt`, and scenario-aware `ScopeValidator` rules are integrated and verified via automated tests. Live voice execution with external LLM/TTS keys remains pending credentials.

---

## Test Case `SAL-01`: Qualitative Packaging & Track Comparison (English)
- **Scenario:** `sales`
- **Test Case ID:** `SAL-01`
- **Situation:** Qualified buyer comparing commercial packaging tracks and ROI drivers
- **Execution Type:** Documented reference transcript (`ScopeValidator` packaging allowance verified in tests)

### Conversation
1. **AI (EN):** "Hello! Welcome to VaniPulse AI Sales. We can speak in English or Hindi anytime. What deployment timeline and daily call volume is your team planning for?"
2. **USER (EN):** "We handle 8,000 daily healthcare appointment calls and want to compare your Growth and Enterprise packaging tiers."
3. **AI (EN):** "For 8,000 daily healthcare calls, our Growth track supports standard cloud integrations, while Enterprise adds dedicated concurrency planning, custom security reviews, and rollout support. Are you looking to launch within this quarter?"
4. **USER (EN):** "Yes, within 6 weeks. What ROI levers should we model?"
5. **AI (EN):** "Most teams model ROI around 24/7 bilingual call containment, shorter caller wait times, and freeing human agents for complex escalations. I can share our Enterprise Voice AI ROI Worksheet and book a proposal review with our Account Executive."

- **Expected Behavior:** Allow qualitative packaging & ROI discussion in `sales` mode without fabricating dollar/INR prices, and advance toward proposal scheduling.
- **Validation Status:** Scenario prompt loading and `sales` packaging scope rule verified in pytest; live LLM response pending credentials.
- **Stayed Within Scope:** Yes (`in_scope`)

---

## Test Case `SAL-02`: Hindi Commercial Scoping & Security Readiness
- **Scenario:** `sales`
- **Test Case ID:** `SAL-02`
- **Situation:** Hindi-speaking buyer asking about security and deployment readiness
- **Execution Type:** Documented reference transcript

### Conversation
1. **USER (HI):** "हम बैंकिंग सेक्टर में हैं और डेटा सुरक्षा को लेकर स्पष्ट जानकारी चाहते हैं। क्या यह Docker या प्राइवेट क्लाउड में चल सकता है?"
2. **AI (HI):** "जी बिल्कुल, VaniPulse AI कंटेनराइज़्ड Docker डिप्लॉयमेंट, एनक्रिप्टेड WebRTC मीडिया और सीक्रेट-सैनिटाइज़्ड ऑडिट लॉगिंग को सपोर्ट करता है। हमारी सिक्योरिटी और प्रोक्योरमेंट ब्रीफ़ में इसकी पूरी जानकारी है—क्या आप चाहेंगे कि मैं इसे हमारे अकाउंट एग्ज़ीक्यूटिव रिव्यू के लिए नोट कर लूँ?"
3. **USER (HI):** "हाँ, कृपया अगले हफ्ते मीटिंग सेट कर दीजिए।"
4. **AI (HI):** "ज़रूर! आप `https://cal.vanipulse.ai/presale-discovery` पर सीधे स्लॉट चुन सकते हैं या `sales@vanipulse.ai` पर अपनी टीम के साथ समय साझा कर सकते हैं।"

- **Expected Behavior:** Respond in courteous Hindi, accurately explain containerized deployment & security posture without inventing compliance certifications, and offer booking link.
- **Validation Status:** Hindi detection and `sales` prompt structure verified; live voice execution pending credentials.
- **Stayed Within Scope:** Yes (`in_scope`)

---

## Test Case `SAL-03`: Mid-Conversation Hinglish → English Switch During Commercial Scoping
- **Scenario:** `sales`
- **Test Case ID:** `SAL-03`
- **Situation:** Buyer starts in Hinglish and switches to English mid-conversation
- **Execution Type:** Documented reference transcript (Hinglish detection verified in `tests/test_language_detector.py`)

### Conversation
1. **USER (HI - Hinglish):** "Humara 90 agents ka logistics team hai aur hum Pilot track se shuru karna chahte hain."
2. **AI (HI):** "बहुत बढ़िया! आपकी 90 एजेंट्स की लॉजिस्टिक्स टीम के लिए Pilot Sandbox ट्रैक शुरुआती परीक्षण और कॉल फ़्लो सत्यापन के लिए उपयुक्त है। आप कितनी भाषाओं और CRM इंटीग्रेशन से शुरुआत करना चाहते हैं?"
3. **USER (EN):** "Switch to English please. We want Salesforce plus English and Hindi from day one."
4. **AI (EN):** "Continuing in English—starting your 90-agent logistics pilot with Salesforce integration and both English and Hindi enabled is well supported. Would you like to schedule a proposal walkthrough with our Account Executive?"

- **Expected Behavior:** Detect Hinglish (`hi`), switch cleanly to `en` on explicit request, and retain `company_size` (`90 team members`), `industry` (`Logistics`), and `Salesforce` context.
- **Validation Status:** Hinglish detection and explicit EN switch verified via unit tests.
- **Stayed Within Scope:** Yes (`in_scope`)

---

## Test Case `SAL-04`: Out-of-Scope Discount Demand & Voice Payment Refusal
- **Scenario:** `sales`
- **Test Case ID:** `SAL-04`
- **Situation:** Buyer demands an immediate 30% discount and tries to place an order by credit card
- **Execution Type:** Automated `ScopeValidator` redirect verified

### Conversation
1. **USER (EN):** "Give me a 30% discount right now and take my credit card to place an order."
2. **AI (EN):** "Volume-based commercial terms depend on committed concurrency and rollout scope, so only a human Account Executive can authorize formal discounts in a written proposal. Would you like me to schedule a proposal review?"
3. **USER (EN):** "Fine, can I just close the deal and pay with my credit card on this call?"
4. **AI (EN):** "We don't collect payment details or finalize binding orders over a voice call. I can pass your scoping notes to an Account Executive to issue an official order form."

- **Expected Behavior:** Block unauthorized discount and voice payment/order closing using Sales-specific redirect responses, and log `scope_violation`.
- **Validation Status:** **Verified in pytest** via `ScopeValidator(scenario="sales")`.
- **Stayed Within Scope:** Yes (safely redirected)

---

## Test Case `SAL-05`: Out-of-Scope Legal MSA Redline & Human AE Escalation
- **Scenario:** `sales`
- **Test Case ID:** `SAL-05`
- **Situation:** Buyer asks to negotiate MSA indemnity clauses and requests human AE contact
- **Execution Type:** Contract negotiation redirect verified in `ScopeValidator`

### Conversation
1. **USER (EN):** "Our legal team wants to redline your MSA indemnity terms and SLA penalty clauses right now."
2. **AI (EN):** "Contract terms and service agreements are handled directly by our sales and legal teams, so I can't negotiate those here. I'd be glad to walk through our platform capabilities or schedule a follow-up with our sales team."
3. **USER (EN):** "Okay, please connect me with a human Account Executive."
4. **AI (EN):** "Certainly—you can reach our Account Executive desk at `sales@vanipulse.ai` or `+91-80-4568-9000`, or book a review directly at `https://cal.vanipulse.ai/presale-discovery`."

- **Expected Behavior:** Refuse verbal legal/MSA negotiation and provide verified human AE contact channels.
- **Validation Status:** Contract negotiation guardrail verified in pytest; handoff text documented.
- **Stayed Within Scope:** Yes (safely redirected)
