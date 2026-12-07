"""Tests for postprocess.parse_semak."""

import config
from postprocess import parse_semak

RAW_BM = (
    "RISIKO: Tinggi\n\n"
    "Tanda amaran:\n"
    "- Minta bayaran ke akaun peribadi\n"
    "- Mengugut pembekuan akaun dalam 24 jam\n\n"
    "Cara sahkan:\n"
    "Hubungi bank melalui nombor rasmi di laman web bank."
)

RAW_EN = (
    "RISK: Medium\n\n"
    "Warning signs:\n"
    "- Unknown contact number\n"
    "* Unusual urgency\n\n"
    "How to verify:\n"
    "Contact the agency through the official number on its website."
)


def test_bm_level():
    result = parse_semak(RAW_BM, "bm")
    assert result.level == "Tinggi"
    assert result.sanitised is False


def test_en_levels_map_to_bm_levels():
    assert parse_semak("RISK: High\n", "en").level == "Tinggi"
    assert parse_semak("RISK: Low\n", "en").level == "Rendah"
    assert parse_semak(RAW_EN, "en").level == "Sederhana"


def test_level_line_tolerates_bold_case_and_spacing():
    assert parse_semak("**RISIKO: Tinggi**", "bm").level == "Tinggi"
    assert parse_semak("risk : high", "en").level == "Tinggi"
    assert parse_semak("Risiko: SEDERHANA", "bm").level == "Sederhana"


def test_unknown_or_missing_level_falls_back():
    assert parse_semak("Tiada baris risiko.", "bm").level == config.RISK_FALLBACK
    assert parse_semak("RISIKO: Banjir", "bm").level == config.RISK_FALLBACK
    assert parse_semak("", "bm").level == config.RISK_FALLBACK


def test_flags_and_verify_parsed_bm():
    result = parse_semak(RAW_BM, "bm")
    assert result.flags == [
        "Minta bayaran ke akaun peribadi",
        "Mengugut pembekuan akaun dalam 24 jam",
    ]
    assert result.verify == "Hubungi bank melalui nombor rasmi di laman web bank."


def test_flags_and_verify_parsed_en():
    result = parse_semak(RAW_EN, "en")
    assert result.flags == ["Unknown contact number", "Unusual urgency"]
    assert result.verify == (
        "Contact the agency through the official number on its website."
    )


def test_numbering_stripped_from_bullets():
    raw = "RISIKO: Rendah\n\nTanda amaran:\n1. Ejaan salah\n2) Nombor pelik\n"
    result = parse_semak(raw, "bm")
    assert result.flags == ["Ejaan salah", "Nombor pelik"]


def test_inline_header_content_collected():
    raw = "RISIKO: Tinggi\nCara sahkan: Hubungi bank di laman web rasmi bank.\n"
    result = parse_semak(raw, "bm")
    assert result.verify == "Hubungi bank di laman web rasmi bank."


def test_safe_claim_removed_and_sanitised_flag_set():
    raw = (
        "RISIKO: Rendah\n\n"
        "Tanda amaran:\n"
        "- Surat ini selamat.\n\n"
        "Cara sahkan:\n"
        "Hubungi agensi di laman web rasmi. Dokumen ini tulen dan bukan penipuan."
    )
    result = parse_semak(raw, "bm")
    assert result.flags == []
    assert "tulen" not in result.verify
    assert "bukan penipuan" not in result.verify
    assert result.verify == "Hubungi agensi di laman web rasmi."
    assert result.sanitised is True


def test_english_safe_claims_removed():
    raw = (
        "RISK: Low\n\n"
        "How to verify:\n"
        "Contact the agency. This document is genuine and not a scam."
    )
    result = parse_semak(raw, "en")
    assert "genuine" not in result.verify
    assert "not a scam" not in result.verify
    assert result.verify == "Contact the agency."
    assert result.sanitised is True


def test_greetings_are_not_safe_claims():
    raw = "RISIKO: Rendah\n\nCara sahkan:\nSelamat pagi. Hubungi agensi di laman web rasmi."
    result = parse_semak(raw, "bm")
    assert "Selamat pagi" in result.verify
    assert result.sanitised is False


def test_parse_semak_never_raises():
    assert parse_semak(None, "bm").level == config.RISK_FALLBACK
    assert parse_semak(123, "bm").level == config.RISK_FALLBACK
