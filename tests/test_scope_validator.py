"""Tests for Presale Bot scope enforcement and out-of-scope redirection."""

from src.scope_validator import ScopeValidator


def test_in_scope_presale_questions_pass():
    validator = ScopeValidator()
    for text in [
        "We handle around 3,000 customer support calls every day.",
        "Can your voice agent integrate with our Salesforce CRM?",
        "क्या आप हमें प्रोडक्ट के मुख्य फीचर्स समझा सकते हैं?",
    ]:
        res = validator.validate_user_input(text)
        assert res.allowed is True


def test_blocks_pricing_questions_en_and_hi():
    validator = ScopeValidator()

    en_res = validator.validate_user_input("How much does your solution cost per month?", language="en")
    assert en_res.allowed is False
    assert en_res.category == "pricing"
    assert "sales team" in en_res.redirect_for_language("en").lower()
    assert "$" not in en_res.redirect_for_language("en")

    hi_res = validator.validate_user_input("इसकी कीमत क्या है और कितना पैसा लगेगा?", language="hi")
    assert hi_res.allowed is False
    assert hi_res.category == "pricing"
    assert "सेल्स टीम" in hi_res.redirect_for_language("hi")


def test_blocks_discount_contract_order_and_competitors():
    validator = ScopeValidator()

    discount = validator.validate_user_input("Can you give us a 20% discount or promo offer?")
    assert discount.allowed is False
    assert discount.category == "discount"

    contract = validator.validate_user_input("Let's negotiate the MSA contract and SLA penalty terms.")
    assert contract.allowed is False
    assert contract.category == "contract_negotiation"

    order = validator.validate_user_input("I want to place an order and pay with my credit card now.")
    assert order.allowed is False
    assert order.category == "order_closing"

    competitor = validator.validate_user_input("Why is Twilio worse than your platform?")
    assert competitor.allowed is False
    assert competitor.category == "competitor_bashing"


def test_blocks_llm_output_pricing_leak():
    validator = ScopeValidator()
    leaked = validator.validate_agent_response("Our enterprise plan starts at $499 per month.", language="en")
    assert leaked.allowed is False
    assert leaked.category == "pricing"
    assert "not able to provide a quote" in leaked.redirect_for_language("en").lower()
