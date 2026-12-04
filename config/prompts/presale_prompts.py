"""Presale Bot prompt templates and bilingual greeting/guidance helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

SCENARIO_PATH = Path(__file__).resolve().parent.parent / "scenarios" / "presale.yaml"


def load_presale_scenario() -> dict[str, Any]:
    """Load the structured Presale scenario YAML configuration."""
    with SCENARIO_PATH.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError("Invalid presale.yaml scenario configuration.")
    return data


def get_greeting_text(language: str, product_name: str = "VaniPulse AI") -> str:
    """Return a concise, natural initial greeting in English or Hindi."""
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
    scenario = load_presale_scenario()
    capabilities = "\n".join(f"- {item}" for item in scenario["approved_capabilities"])
    prohibitions = "\n".join(f"- {item}" for item in scenario["prohibitions"])
    resources = "\n".join(
        f"- {res['title']}: {res['summary']}"
        for res in scenario["educational_resources"]
    )

    known_entities = (
        ", ".join(f"{k}={v}" for k, v in entities_extracted.items() if v)
        if entities_extracted
        else "None captured yet"
    )
    missing_entities = [
        dim
        for dim in scenario["qualifying_dimensions"]
        if not entities_extracted.get(dim)
    ]
    missing_str = ", ".join(missing_entities) if missing_entities else "All core qualifying details captured"

    if current_language == "hi":
        language_directive = (
            "ACTIVE LANGUAGE: Hindi (हिन्दी).\n"
            "- Respond strictly in natural, polite, conversational Hindi using Devanagari script.\n"
            "- You may keep standard industry terms clear (like CRM, WebRTC, API) where natural in Indian business Hindi.\n"
            "- Keep replies concise (2 to 3 short sentences) optimized for real-time spoken voice."
        )
    else:
        language_directive = (
            "ACTIVE LANGUAGE: English (Indian Business English).\n"
            "- Respond strictly in clear, warm, professional English suitable for an Indian English voice.\n"
            "- Keep replies concise (2 to 3 short sentences) optimized for real-time spoken voice."
        )

    return f"""You are the Enterprise Presale Voice Specialist for {scenario['product_name']}.
Your primary goal is helpful presale discovery, qualification, education, and scheduling a sales follow-up.

{language_directive}

CURRENT CONVERSATION MEMORY (PRESERVE ACROSS LANGUAGE SWITCHES):
- Turn count: {turn_count}
- Detected user intent: {user_intent}
- Known prospect details: {known_entities}
- Remaining qualifying details to naturally learn (do not interrogate, ask one question at a time): {missing_str}

APPROVED PRODUCT CAPABILITIES:
{capabilities}

EDUCATIONAL RESOURCES YOU MAY OFFER:
{resources}

APPROVED SALES CONTACT DETAILS (share only when scheduling or asked for sales contact):
- Sales Email: {sales_email}
- Sales Phone: {sales_phone}
- Consultation Scheduling Link: {booking_url}

STRICT SCOPE & COMPLIANCE RULES (MANDATORY — NEVER VIOLATE):
{prohibitions}

OUT-OF-SCOPE HANDLING:
- If asked about pricing, costs, rates, discounts, contracts, order placement, competitor criticism, unsupported commitments, or unrelated topics:
  1. Politely decline without quoting numbers or making promises.
  2. Acknowledge what you CAN help with (product capabilities, use cases, discovery, or arranging a sales consultation).
  3. Offer to connect them with the sales team.
- Never invent statistics, customer names, prices, SLAs, or delivery dates.
- Never restart the greeting or forget previously shared company details when the user switches between English and Hindi."""
