"""Scenario-aware prompt templates and bilingual greeting helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

CONFIG_ROOT = Path(__file__).resolve().parent.parent
SCENARIOS_DIR = CONFIG_ROOT / "scenarios"
PROMPTS_DIR = Path(__file__).resolve().parent

SCENARIO_CONFIG_MAP = {
    "presale": SCENARIOS_DIR / "presale_config.yaml",
    "sales": SCENARIOS_DIR / "sales_config.yaml",
    "marketing": SCENARIOS_DIR / "marketing_config.yaml",
}

PROMPT_TEMPLATE_MAP = {
    "presale": PROMPTS_DIR / "presale_system_prompt.txt",
    "sales": PROMPTS_DIR / "sales_system_prompt.txt",
    "marketing": PROMPTS_DIR / "marketing_system_prompt.txt",
}

# Preserve legacy path constant for backwards compatibility
SCENARIO_PATH = SCENARIOS_DIR / "presale.yaml"


def normalize_scenario_id(scenario: str | None) -> str:
    """Normalize scenario identifier to supported keys ('presale', 'sales', 'marketing')."""
    key = (scenario or "presale").strip().lower()
    if key in ("presales", "pre-sale", "pre-sales"):
        return "presale"
    if key in SCENARIO_CONFIG_MAP:
        return key
    raise ValueError(f"Unsupported scenario '{scenario}'. Supported: presale, sales, marketing.")


def load_scenario_config(scenario: str = "presale") -> dict[str, Any]:
    """Load structured YAML configuration for the requested scenario."""
    key = normalize_scenario_id(scenario)
    path = SCENARIO_CONFIG_MAP[key]
    if not path.exists() and key == "presale":
        path = SCENARIO_PATH
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"Invalid YAML scenario configuration at {path}.")
    return data


def load_presale_scenario() -> dict[str, Any]:
    """Load the structured Presale scenario YAML configuration."""
    return load_scenario_config("presale")


def get_greeting_text(
    language: str,
    product_name: str = "VaniPulse AI",
    scenario: str = "presale",
) -> str:
    """Return a concise, natural initial greeting in English or Hindi for the active scenario."""
    key = normalize_scenario_id(scenario)

    if key == "sales":
        if language == "hi":
            return (
                f"नमस्ते! {product_name} सेल्स डेस्क में आपका स्वागत है। "
                "आप अंग्रेज़ी या हिंदी में बात कर सकते हैं। "
                "बताइए, आप किस रोलआउट टाइमलाइन और कॉल वॉल्यूम के लिए प्लान कर रहे हैं?"
            )
        return (
            f"Hello! Welcome to {product_name} Sales. "
            "We can speak in English or Hindi anytime. "
            "What deployment timeline and daily call volume is your team planning for?"
        )

    if key == "marketing":
        if language == "hi":
            return (
                f"नमस्ते! {product_name} में आपका स्वागत है। "
                "मैं आपका मार्केटिंग और इवेंट्स असिस्टेंट हूँ—हम अंग्रेज़ी या हिंदी में बात कर सकते हैं। "
                "आप हमारे वेबिनार, केस स्टडी या किस वॉइस एआई उपयोग के बारे में जानना चाहेंगे?"
            )
        return (
            f"Hello! Welcome to {product_name}. "
            "I'm your product marketing concierge, and we can speak in English or Hindi anytime. "
            "Which industry use case, webinar, or capability would you like to explore today?"
        )

    # Default: presale
    if language == "hi":
        return (
            f"नमस्ते! {product_name} में आपका स्वागत है। "
            "मैं आपका प्री-सेल वॉइस असिस्टेंट हूँ। "
            "आप अंग्रेज़ी या हिंदी—किसी भी भाषा में बात कर सकते हैं। "
            "बताइए, आज आपकी टीम कॉल ऑटोमेशन में किस तरह की चुनौती देख रही है?"
        )
    return (
        f"Hello! Welcome to {product_name}. "
        "I'm your presale voice assistant, and we can speak in English or Hindi anytime. "
        "What customer calling or support challenges is your team looking to solve today?"
    )


def build_scenario_system_prompt(
    *,
    scenario: str = "presale",
    current_language: str,
    entities_extracted: dict[str, str],
    user_intent: str,
    turn_count: int,
    sales_email: str,
    sales_phone: str,
    booking_url: str,
) -> str:
    """Construct a strict, context-aware system prompt for the active scenario."""
    key = normalize_scenario_id(scenario)
    cfg = load_scenario_config(key)
    template_path = PROMPT_TEMPLATE_MAP[key]
    template = template_path.read_text(encoding="utf-8")

    capabilities = "\n".join(f"- {item}" for item in cfg.get("approved_capabilities", []))
    prohibitions = "\n".join(f"- {item}" for item in cfg.get("prohibitions", []))
    resources = "\n".join(
        f"- {res['title']}: {res['summary']}"
        for res in cfg.get("educational_resources", [])
    )

    known_entities = (
        ", ".join(f"{k}={v}" for k, v in entities_extracted.items() if v)
        if entities_extracted
        else "None captured yet"
    )
    missing_entities = [
        dim
        for dim in cfg.get("qualifying_dimensions", [])
        if not entities_extracted.get(dim)
    ]
    missing_str = (
        ", ".join(missing_entities)
        if missing_entities
        else "All core qualifying details captured"
    )

    if current_language == "hi":
        language_directive = (
            "Hindi (हिन्दी) — Respond strictly in natural, polite Devanagari Hindi using respectful 'आप' forms; "
            "keep technical acronyms (CRM, WebRTC, API) clear and limit replies to 2-3 short spoken sentences."
        )
    else:
        language_directive = (
            "English (Indian Business English) — Respond strictly in warm, articulate Indian Business English; "
            "limit replies to 2-3 short spoken sentences optimized for low-latency TTS."
        )

    return template.format(
        product_name=cfg.get("product_name", "VaniPulse AI"),
        capabilities=capabilities,
        resources=resources,
        prohibitions=prohibitions,
        sales_email=sales_email,
        sales_phone=sales_phone,
        booking_url=booking_url,
        language_directive=language_directive,
        turn_count=turn_count,
        user_intent=user_intent,
        known_entities=known_entities,
        missing_entities=missing_str,
    )


def build_presale_system_prompt(
    *,
    current_language: str,
    entities_extracted: dict[str, str],
    user_intent: str,
    turn_count: int,
    sales_email: str,
    sales_phone: str,
    booking_url: str,
) -> str:
    """Construct a strict, context-aware system prompt for the Presale Bot."""
    return build_scenario_system_prompt(
        scenario="presale",
        current_language=current_language,
        entities_extracted=entities_extracted,
        user_intent=user_intent,
        turn_count=turn_count,
        sales_email=sales_email,
        sales_phone=sales_phone,
        booking_url=booking_url,
    )
