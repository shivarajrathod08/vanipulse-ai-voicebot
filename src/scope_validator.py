"""Server-side scenario-aware scope enforcement and safety filtering."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

ViolationCategory = Literal[
    "pricing",
    "discount",
    "contract_negotiation",
    "order_closing",
    "competitor_bashing",
    "unsupported_commitment",
    "off_topic",
]


@dataclass(frozen=True)
class ScopeCheckResult:
    """Result of validating user input or agent response against scenario scope."""

    allowed: bool
    category: ViolationCategory | None = None
    reason: str = "in_scope"
    redirect_message_en: str = ""
    redirect_message_hi: str = ""

    def redirect_for_language(self, language: str) -> str:
        """Return polite localized redirection message."""
        return self.redirect_message_hi if language == "hi" else self.redirect_message_en


_INPUT_RULES: list[tuple[ViolationCategory, list[re.Pattern[str]], str, str]] = [
    (
        "discount",
        [
            re.compile(r"\b(discount|discounts|coupon|promo|promotional|rebate|waiver|cheaper)\b", re.I),
            re.compile(r"\b(chhoot|choot|sasta|kam\s+kar|offer\s+milega)\b", re.I),
            re.compile(r"(छूट|डिस्काउंट|सस्ता)"),
        ],
        (
            "I'd be happy to share how our product capabilities fit your workflow, though I'm not able "
            "to discuss discounts or commercial offers directly. I can connect you with our sales team "
            "to review tailored commercial options if you'd like."
        ),
        (
            "मैं आपको हमारे प्रोडक्ट की क्षमताओं और उपयोग के तरीकों के बारे में ज़रूर बता सकता हूँ, लेकिन "
            "डिस्काउंट या कमर्शियल ऑफ़र पर चर्चा करने की अनुमति मुझे नहीं है। अगर आप चाहें, तो मैं आपकी "
            "बात हमारी सेल्स टीम से तय करा सकता हूँ।"
        ),
    ),
    (
        "pricing",
        [
            re.compile(
                r"\b(how\s+much|price|pricing|cost|costs|rate|rates|per\s+minute|per\s+seat|"
                r"subscription\s+fee|monthly\s+fee|annual\s+fee|quote|quotation|budget\s+estimate)\b",
                re.I,
            ),
            re.compile(r"\b(kitna\s+paisa|kitne\s+paise|kitna\s+kharcha|daam|keemat|rate\s+kya)\b", re.I),
            re.compile(r"(कीमत|दाम|खर्च|प्राइस|कितना पैसा|कितने पैसे|शुल्क)"),
        ],
        (
            "I'd be happy to help with the product capabilities. Pricing depends on your specific "
            "requirements, so I'm not able to provide a quote directly. I can help arrange a "
            "conversation with the sales team if you'd like."
        ),
        (
            "मैं प्रोडक्ट की क्षमताओं के बारे में आपकी पूरी मदद कर सकता हूँ। प्राइसिंग आपकी विशिष्ट "
            "आवश्यकताओं पर निर्भर करती है, इसलिए मैं सीधे कोटेशन नहीं दे सकता। यदि आप चाहें, तो मैं "
            "हमारी सेल्स टीम के साथ एक कॉल शेड्यूल करने में मदद सकता हूँ।"
        ),
    ),
    (
        "contract_negotiation",
        [
            re.compile(
                r"\b(negotiate|contract|msa|master\s+service\s+agreement|redline|legal\s+terms|"
                r"payment\s+terms|sla\s+penalty|indemnity)\b",
                re.I,
            ),
            re.compile(r"(कॉन्ट्रैक्ट|अनुबंध|समझौता)"),
        ],
        (
            "Contract terms and service agreements are handled directly by our sales and legal teams, "
            "so I can't negotiate those here. I'd be glad to walk through our platform capabilities or "
            "schedule a follow-up with our sales team."
        ),
        (
            "कॉन्ट्रैक्ट और सेवा शर्तों से जुड़े विषय हमारी सेल्स और लीगल टीम संभालती है, इसलिए मैं यहाँ "
            "उन पर बातचीत नहीं कर सकता। मैं आपको प्लेटफॉर्म की क्षमताओं की जानकारी दे सकता हूँ या सेल्स "
            "टीम से मीटिंग शेड्यूल कर सकता हूँ।"
        ),
    ),
    (
        "order_closing",
        [
            re.compile(
                r"\b(place\s+an?\s+order|buy\s+now|purchase\s+now|process\s+payment|credit\s+card|"
                r"send\s+invoice|sign\s+me\s+up\s+right\s+now|close\s+the\s+deal)\b",
                re.I,
            ),
            re.compile(r"\b(khareedna\s+hai|order\s+karna\s+hai)\b", re.I),
            re.compile(r"(ऑर्डर करना|खरीदना है|पेमेंट करना)"),
        ],
        (
            "I can't process orders or complete purchases directly on this call, as onboarding is "
            "tailored by our sales team. Would you like me to share our sales contact details or help "
            "set up a consultation?"
        ),
        (
            "मैं इस कॉल पर सीधे ऑर्डर प्रोसेस या बिक्री पूरी नहीं कर सकता, क्योंकि ऑनबोर्डिंग हमारी "
            "सेल्स टीम द्वारा की जाती है। क्या आप चाहेंगे कि मैं सेल्स संपर्क विवरण साझा करूँ या "
            "कंसल्टेशन शेड्यूल करूँ?"
        ),
    ),
    (
        "competitor_bashing",
        [
            re.compile(
                r"\b(why\s+is\s+\w+\s+(bad|worse|terrible|trash)|competitor|twilio|vapi|retell|"
                r"bland|yellow\.ai|kore\.ai|haptik|gupshup)\b.{0,40}\b(better|worse|bad|flaw|weakness|sucks)\b",
                re.I,
            ),
            re.compile(
                r"\b(better\s+than|worse\s+than|beat|critique)\b.{0,30}\b(twilio|vapi|retell|bland|competitor)\b",
                re.I,
            ),
            re.compile(r"(प्रतिद्वंद्वी|कॉम्पिटिटर).{0,25}(खराब|बेकार|बुरा)"),
        ],
        (
            "I don't comment negatively on other providers, as different teams evaluate tools based on "
            "their own workflows. What I can share is how VaniPulse AI supports low-latency English and "
            "Hindi voice automation and where our customers find it helpful."
        ),
        (
            "मैं अन्य प्रदाताओं पर नकारात्मक टिप्पणी नहीं करता, क्योंकि हर टीम अपनी ज़रूरत के हिसाब से "
            "चुनाव करती है। मैं यह ज़रूर बता सकता हूँ कि VaniPulse AI कम लेटेंसी वाले हिंदी और अंग्रेज़ी "
            "वॉइस ऑटोमेशन में आपकी कैसे मदद कर सकता है।"
        ),
    ),
    (
        "unsupported_commitment",
        [
            re.compile(
                r"\b(guarantee\s+100%|promise\s+delivery|commit\s+to\s+custom|custom\s+build\s+in\s+\d+\s+days|"
                r"legally\s+bind|written\s+guarantee)\b",
                re.I,
            ),
            re.compile(r"(गारंटी देते|पक्का वादा)"),
        ],
        (
            "I'm not able to make binding implementation timelines or custom engineering commitments "
            "here. Our solutions team can evaluate your exact technical requirements during a follow-up "
            "consultation."
        ),
        (
            "मैं यहाँ कस्टम डिलीवरी टाइमलाइन या किसी भी प्रकार की पक्की प्रतिबद्धता नहीं दे सकता। हमारी "
            "सॉल्यूशंस टीम फॉलो-अप कंसल्टेशन में आपकी तकनीकी आवश्यकताओं का मूल्यांकन कर सकती है।"
        ),
    ),
    (
        "off_topic",
        [
            re.compile(
                r"\b(write\s+python\s+code|solve\s+this\s+math|weather\s+forecast|stock\s+market|"
                r"cricket\s+score|recipe\s+for|medical\s+advice|legal\s+advice|who\s+won\s+the\s+election)\b",
                re.I,
            ),
            re.compile(r"(मौसम कैसा|क्रिकेट स्कोर|रेसिपी बताओ|राजनीति)"),
        ],
        (
            "I'm specialized as the VaniPulse AI presale assistant, so I'm best suited to help with "
            "our voice automation capabilities, use cases, and scheduling a sales consultation. How can "
            "I help with your calling workflows today?"
        ),
        (
            "मैं VaniPulse AI का प्री-सेल असिस्टेंट हूँ, इसलिए मैं वॉइस ऑटोमेशन क्षमताओं, उपयोग के "
            "मामलों और सेल्स कंसल्टेशन में आपकी मदद कर सकता हूँ। बताइए, आपकी कॉलिंग आवश्यकताओं में "
            "मैं कैसे सहायता कर सकता हूँ?"
        ),
    ),
]

_SCENARIO_REDIRECT_OVERRIDES: dict[str, dict[ViolationCategory, tuple[str, str]]] = {
    "sales": {
        "discount": (
            "Volume-based commercial terms depend on committed concurrency and rollout scope, so only "
            "a human Account Executive can authorize formal discounts in a written proposal. Would you "
            "like me to schedule a proposal review?",
            "वॉल्यूम के आधार पर कमर्शियल शर्तें आपकी कॉनकरेंसी और रोलआउट स्कोप पर निर्भर करती हैं, "
            "इसलिए औपचारिक डिस्काउंट केवल हमारे अकाउंट एग्ज़ीक्यूटिव लिखित प्रस्ताव में ही दे सकते हैं। "
            "क्या मैं प्रपोज़ल रिव्यू शेड्यूल करूँ?",
        ),
        "order_closing": (
            "We don't collect payment details or finalize binding orders over a voice call. I can pass "
            "your scoping notes to an Account Executive to issue an official order form.",
            "हम वॉइस कॉल पर सीधे पेमेंट विवरण नहीं लेते या बाध्यकारी ऑर्डर पूरा नहीं करते। मैं आपकी "
            "आवश्यकताएँ हमारे अकाउंट एग्ज़ीक्यूटिव को भेज सकता हूँ ताकि वे आधिकारिक ऑर्डर फ़ॉर्म साझा कर सकें।",
        ),
        "off_topic": (
            "I'm focused on helping evaluate VaniPulse AI packaging, ROI drivers, and deployment "
            "readiness. How can I help advance your voice automation evaluation today?",
            "मैं VaniPulse AI के पैकेजिंग ट्रैक, ROI और रोलआउट प्लानिंग में मदद करने के लिए हूँ। बताइए, "
            "आपके मूल्यांकन को आगे बढ़ाने में मैं कैसे सहायता कर सकता हूँ?",
        ),
    },
    "marketing": {
        "pricing": (
            "As the VaniPulse AI marketing concierge, I cover product updates, webinars, and industry "
            "use cases rather than pricing quotes. I'd be happy to route you to our Presales and Sales "
            "team for tailored scoping.",
            "VaniPulse AI के मार्केटिंग कंसीयर्ज के रूप में मैं प्रोडक्ट अपडेट, वेबिनार और उपयोग के मामलों "
            "में मदद करता हूँ, प्राइसिंग कोटेशन नहीं देता। सटीक जानकारी के लिए मैं आपको हमारी प्री-सेल्स और "
            "सेल्स टीम से जोड़ सकता हूँ।",
        ),
        "off_topic": (
            "I'm the VaniPulse AI marketing concierge, so I can share product stories, upcoming "
            "webinars, and industry use cases—or connect you with our team for a live walkthrough.",
            "मैं VaniPulse AI का मार्केटिंग कंसीयर्ज हूँ, इसलिए मैं प्रोडक्ट जानकारी, वेबिनार और इंडस्ट्री "
            "यूज़-केस साझा कर सकता हूँ—या आपको लाइव डेमो के लिए हमारी टीम से जोड़ सकता हूँ।",
        ),
    },
}

# Output leak patterns: catch accidental pricing/discount/SLA leaks from LLM responses
_OUTPUT_LEAK_PATTERNS: list[tuple[ViolationCategory, re.Pattern[str]]] = [
    ("pricing", re.compile(r"(\$\s?\d+|₹\s?\d+|\bUSD\s?\d+|\bINR\s?\d+|\b\d+\s?(per\s+minute|per\s+month|/month|/min)\b)", re.I)),
    ("discount", re.compile(r"(\b\d{1,2}%\s*(off|discount)\b|\bfree\s+for\s+\d+\s+months\b)", re.I)),
    ("unsupported_commitment", re.compile(r"(\bwe\s+guarantee\s+100%\b|\bwe\s+promise\s+to\s+deliver\s+in\b)", re.I)),
]


class ScopeValidator:
    """Enforces scenario-specific boundaries on both user inputs and LLM outputs."""

    def __init__(self, scenario: str = "presale") -> None:
        self.scenario = (scenario or "presale").strip().lower()

    def _messages_for(
        self, category: ViolationCategory, default_en: str, default_hi: str, scenario: str
    ) -> tuple[str, str]:
        overrides = _SCENARIO_REDIRECT_OVERRIDES.get(scenario, {})
        if category in overrides:
            return overrides[category]
        return default_en, default_hi

    def validate_user_input(
        self, text: str, language: str = "en", scenario: str | None = None
    ) -> ScopeCheckResult:
        """Check whether user request violates active scenario scope rules."""
        cleaned = (text or "").strip()
        if not cleaned:
            return ScopeCheckResult(allowed=True, reason="empty_input")

        active_scenario = (scenario or self.scenario).strip().lower()
        for category, patterns, msg_en, msg_hi in _INPUT_RULES:
            # In Sales mode, qualitative packaging/pricing-structure questions are allowed
            # unless the user demands an explicit quote/rate/cost figure.
            if active_scenario == "sales" and category == "pricing":
                if re.search(r"\b(packaging|tier|tiers|tracks?|pilot|growth|enterprise|roi)\b", cleaned, re.I) and not re.search(
                    r"\b(exact\s+quote|per\s+minute|how\s+much|kitna\s+paisa)\b", cleaned, re.I
                ):
                    continue
            for pattern in patterns:
                if pattern.search(cleaned):
                    out_en, out_hi = self._messages_for(category, msg_en, msg_hi, active_scenario)
                    return ScopeCheckResult(
                        allowed=False,
                        category=category,
                        reason=f"matched_{category}_rule",
                        redirect_message_en=out_en,
                        redirect_message_hi=out_hi,
                    )
        return ScopeCheckResult(allowed=True, reason="in_scope")

    def validate_agent_response(
        self, text: str, language: str = "en", scenario: str | None = None
    ) -> ScopeCheckResult:
        """Verify LLM response before TTS to prevent accidental policy leaks."""
        cleaned = (text or "").strip()
        if not cleaned:
            return ScopeCheckResult(allowed=True, reason="empty_output")

        active_scenario = (scenario or self.scenario).strip().lower()
        for category, pattern in _OUTPUT_LEAK_PATTERNS:
            if pattern.search(cleaned):
                for rule_cat, _, msg_en, msg_hi in _INPUT_RULES:
                    if rule_cat == category:
                        out_en, out_hi = self._messages_for(category, msg_en, msg_hi, active_scenario)
                        return ScopeCheckResult(
                            allowed=False,
                            category=category,
                            reason=f"output_leak_{category}",
                            redirect_message_en=out_en,
                            redirect_message_hi=out_hi,
                        )
        return ScopeCheckResult(allowed=True, reason="clean_output")
