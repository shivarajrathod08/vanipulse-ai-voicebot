"""Tests for bilingual English/Hindi language detection and switch commands."""

from src.language_detector import BilingualLanguageDetector, normalize_stt_language


def test_detects_english_under_latency_budget():
    detector = BilingualLanguageDetector()
    res = detector.detect(
        "We run a 120-person fintech support center and handle 5,000 calls daily.",
        current_language="en",
        stt_language="en-IN",
    )
    assert res.language == "en"
    assert res.confidence >= 0.85
    assert res.explicit_switch_requested is False
    assert res.latency_ms < 100.0


def test_detects_devanagari_hindi():
    detector = BilingualLanguageDetector()
    res = detector.detect(
        "क्या यह हिंदी और अंग्रेज़ी दोनों में बात कर सकता है?",
        current_language="en",
        stt_language="hi-IN",
    )
    assert res.language == "hi"
    assert res.confidence >= 0.9
    assert res.source == "script_devanagari"
    assert res.latency_ms < 100.0


def test_detects_hinglish_switch_from_english():
    detector = BilingualLanguageDetector()
    res = detector.detect(
        "Kya aap mujhe bata sakte hain yeh kaise kaam karta hai?",
        current_language="en",
    )
    assert res.language == "hi"
    assert res.source == "hinglish_lexical"
    assert res.latency_ms < 100.0


def test_detects_explicit_language_switch_commands():
    detector = BilingualLanguageDetector()

    to_hi = detector.detect("Can we switch to Hindi please?", current_language="en")
    assert to_hi.language == "hi"
    assert to_hi.explicit_switch_requested is True

    to_en = detector.detect("अब हम English में बात करें", current_language="hi")
    assert to_en.language == "en"
    assert to_en.explicit_switch_requested is True


def test_normalize_stt_language_codes():
    assert normalize_stt_language("hi-IN") == "hi"
    assert normalize_stt_language("en-IN") == "en"
    assert normalize_stt_language("en-US") == "en"
    assert normalize_stt_language(None) is None
