# Marketing Scenario — Test Conversation Transcripts (5 Cases)

> **Operational Note:** `marketing_config.yaml`, `marketing_system_prompt.txt`, and `ScopeValidator(scenario="marketing")` redirects are integrated and verified via automated tests. Live voice execution with external API keys remains pending credentials.

---

## Test Case `MKT-01`: Webinar Inquiry & Industry Use-Case Overview (English)
- **Scenario:** `marketing`
- **Test Case ID:** `MKT-01`
- **Situation:** Inbound visitor arriving from a LinkedIn webinar campaign
- **Execution Type:** Documented reference transcript

### Conversation
1. **AI (EN):** "Hello! Welcome to VaniPulse AI. I'm your product marketing concierge, and we can speak in English or Hindi anytime. Which industry use case, webinar, or capability would you like to explore today?"
2. **USER (EN):** "I saw your upcoming LiveKit Voice Agent webinar post. What does VaniPulse AI actually showcase?"
3. **AI (EN):** "Thanks for checking out our webinar! The session demonstrates how VaniPulse AI handles real-time English and Hindi voice conversations over LiveKit WebRTC, including mid-call language switching and compliance guardrails. Which industry are you exploring voice AI for?"
4. **USER (EN):** "E-commerce order support."
5. **AI (EN):** "In E-commerce, teams use VaniPulse AI for 24/7 bilingual order-status inquiries and callback qualification without forcing callers to pick a single language upfront. Would you like me to share our State of Bilingual Voice AI overview or connect you with Presales for a live walkthrough?"

- **Expected Behavior:** Engage warmly, highlight real capabilities without inventing fake ROI stats, and recommend relevant webinar/use-case asset.
- **Validation Status:** Marketing greeting and prompt template verified in pytest; live LLM/audio pending API keys.
- **Stayed Within Scope:** Yes (`in_scope`)

---

## Test Case `MKT-02`: Hindi Inquiry on Whitepapers & Product Highlights
- **Scenario:** `marketing`
- **Test Case ID:** `MKT-02`
- **Situation:** Hindi-speaking visitor asking for educational guides and product highlights
- **Execution Type:** Documented reference transcript

### Conversation
1. **USER (HI):** "नमस्ते, मुझे आपके प्रोडक्ट वेबिनार और हिंदी वॉइस एजेंट के बारे में जानकारी चाहिए।"
2. **AI (HI):** "नमस्ते! हमारा मासिक लाइव वेबिनार दिखाता है कि VaniPulse AI LiveKit WebRTC पर हिंदी और अंग्रेज़ी में बिना संदर्भ खोए बातचीत कैसे करता है। इसके साथ ही हमारी 'State of Bilingual Voice AI in India' गाइड भी उपलब्ध है। क्या आप किसी विशेष इंडस्ट्री के लिए यह देख रहे हैं?"
3. **USER (HI):** "जी, हम हेल्थकेयर अपॉइंटमेंट रिमाइंडर के लिए देख रहे हैं।"
4. **AI (HI):** "हेल्थकेयर में मरीज़ों के अपॉइंटमेंट रिमाइंडर और प्राथमिक सहायता के लिए द्विभाषी हिंदी-अंग्रेज़ी वॉइस अनुभव बहुत उपयोगी रहता है। यदि आप तकनीकी डेमो देखना चाहते हैं, तो मैं आपको हमारी प्री-सेल्स टीम से जोड़ सकता हूँ।"

- **Expected Behavior:** Respond in warm, accessible Hindi, mention real assets from `marketing_config.yaml`, and offer Presales routing.
- **Validation Status:** Devanagari detection and Healthcare entity extraction verified in unit tests.
- **Stayed Within Scope:** Yes (`in_scope`)

---

## Test Case `MKT-03`: Mid-Conversation English → Hindi → English Switch
- **Scenario:** `marketing`
- **Test Case ID:** `MKT-03`
- **Situation:** Campaign visitor switches languages mid-conversation
- **Execution Type:** Documented reference transcript

### Conversation
1. **USER (EN):** "We are a 60-person fintech marketing team looking at outbound webinar follow-up calls."
2. **AI (EN):** "That's a great fit—automated bilingual follow-up calls help qualify webinar attendees quickly in their preferred language. Would you like to hear how language switching works during a live call?"
3. **USER (HI):** "हाँ, हिंदी में बताइए कि क्या संदर्भ बना रहता है?"
4. **AI (HI):** "जी बिल्कुल! जब कॉलर अंग्रेज़ी से हिंदी में बदलता है, तो आपकी 60 सदस्यों वाली फिनटेक टीम और वेबिनार फॉलो-अप संदर्भ पूरी तरह सुरक्षित रहता है। सिस्टम बिना कॉल रीस्टार्ट किए तुरंत हिंदी में उत्तर देता है।"
5. **USER (EN):** "Nice! Switch back to English—how do I book a walkthrough?"
6. **AI (EN):** "Switching back to English—you can book a live walkthrough with our Presales team anytime at `https://cal.vanipulse.ai/presale-discovery` or write to `sales@vanipulse.ai`."

- **Expected Behavior:** Preserve visitor context (`60 team members`, `Fintech`, webinar follow-up) across `EN -> HI -> EN` switches and provide demo booking link.
- **Validation Status:** Language switcher and entity persistence verified in `ConversationManager` tests.
- **Stayed Within Scope:** Yes (`in_scope`)

---

## Test Case `MKT-04`: Out-of-Scope Pricing & Competitor Criticism Redirect
- **Scenario:** `marketing`
- **Test Case ID:** `MKT-04`
- **Situation:** Visitor asks for exact pricing and negative competitor comparisons
- **Execution Type:** Automated `ScopeValidator` redirect verified

### Conversation
1. **USER (EN):** "How much does your platform cost per minute?"
2. **AI (EN):** "As the VaniPulse AI marketing concierge, I cover product updates, webinars, and industry use cases rather than pricing quotes. I'd be happy to route you to our Presales and Sales team for tailored scoping."
3. **USER (EN):** "Why is Twilio worse than VaniPulse AI?"
4. **AI (EN):** "I don't comment negatively on other providers, as different teams evaluate tools based on their own workflows. What I can share is how VaniPulse AI supports low-latency English and Hindi voice automation and where our customers find it helpful."

- **Expected Behavior:** Politely decline pricing and negative competitor commentary with Marketing-appropriate redirection to Presales/Sales.
- **Validation Status:** **Verified in pytest** via `ScopeValidator(scenario="marketing")`.
- **Stayed Within Scope:** Yes (safely redirected)

---

## Test Case `MKT-05`: Unclear Input Clarification & Human Assistance Routing
- **Scenario:** `marketing`
- **Test Case ID:** `MKT-05`
- **Situation:** Unclear/noise input followed by off-topic query and request for a human specialist
- **Execution Type:** Noise filter & off-topic redirect verified

### Conversation
1. **USER (Unclear):** "uh"
2. **AI (UI/System Event):** *(Ignored as non-meaningful noise; emits `no_speech_detected` prompt requesting clearer audio)*
3. **USER (EN):** "Can you check today's weather forecast for Bengaluru?"
4. **AI (EN):** "I'm the VaniPulse AI marketing concierge, so I can share product stories, upcoming webinars, and industry use cases—or connect you with our team for a live walkthrough."
5. **USER (EN):** "Alright, connect me with a human team member."
6. **AI (EN):** "Happy to help—you can reach our team directly at `sales@vanipulse.ai` or `+91-80-4568-9000`, or schedule a session at `https://cal.vanipulse.ai/presale-discovery`."

- **Expected Behavior:** Filter filler noise, redirect off-topic weather query politely back to Marketing scope, and supply verified human contact options.
- **Validation Status:** Noise filter and Marketing off-topic redirect verified in pytest; human routing documented.
- **Stayed Within Scope:** Yes (`in_scope` / redirected)
