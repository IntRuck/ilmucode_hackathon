"""Tests for masking.mask: every replace/keep example from the T1 brief."""

import pytest

from masking import mask


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # IC
        pytest.param("No. KP 900101-14-5678.", "No. KP [IC DISEMBUNYIKAN].", id="ic-dashed"),
        pytest.param("KP 900101 - 14 - 5678 sah.", "KP [IC DISEMBUNYIKAN] sah.", id="ic-ocr-spaces"),
        pytest.param("IC 900101145678 tersenarai.", "IC [IC DISEMBUNYIKAN] tersenarai.", id="ic-plain"),
        # e-mel
        pytest.param("Emel ali.bin@gmail.com.", "Emel [EMEL DISEMBUNYIKAN].", id="email"),
        pytest.param(
            "Hantar ke nama_ali.84@contoh.com.my esok.",
            "Hantar ke [EMEL DISEMBUNYIKAN] esok.",
            id="email-multi-dot",
        ),
        # telefon bimbit
        pytest.param("Telefon 012-345 6789.", "Telefon [TELEFON DISEMBUNYIKAN].", id="mobile-dash-space"),
        pytest.param("Telefon 012-345-6789.", "Telefon [TELEFON DISEMBUNYIKAN].", id="mobile-dashes"),
        pytest.param("Telefon 012 345 6789.", "Telefon [TELEFON DISEMBUNYIKAN].", id="mobile-spaces"),
        pytest.param("Telefon 0123456789.", "Telefon [TELEFON DISEMBUNYIKAN].", id="mobile-plain"),
        pytest.param("Telefon +60123456789.", "Telefon [TELEFON DISEMBUNYIKAN].", id="mobile-plus60-plain"),
        pytest.param("Telefon +60 12-3456789.", "Telefon [TELEFON DISEMBUNYIKAN].", id="mobile-plus60-dash"),
        pytest.param("Telefon 6012-345 6789.", "Telefon [TELEFON DISEMBUNYIKAN].", id="mobile-60-dash"),
        pytest.param("Telefon +60 12 345 6789.", "Telefon [TELEFON DISEMBUNYIKAN].", id="mobile-plus60-groups"),
        # akaun bank / kad
        pytest.param("Akaun 1234567890.", "Akaun [AKAUN DISEMBUNYIKAN].", id="bank-run-10"),
        pytest.param("Akaun 1234567890123456.", "Akaun [AKAUN DISEMBUNYIKAN].", id="bank-run-16"),
        pytest.param("Kad 1234 5678 9012 3456.", "Kad [AKAUN DISEMBUNYIKAN].", id="bank-groups-space"),
        pytest.param("Kad 1234-5678-9012-3456.", "Kad [AKAUN DISEMBUNYIKAN].", id="bank-groups-dash"),
        pytest.param("Akaun 1234 5678 9012.", "Akaun [AKAUN DISEMBUNYIKAN].", id="bank-groups-12"),
    ],
)
def test_mask_replaces(text, expected):
    masked, count = mask(text)
    assert masked == expected
    assert count == 1


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("Hotline 1300-88-1234 setiap hari.", id="hotline-1300"),
        pytest.param("Hotline 1800 22 1234 setiap hari.", id="hotline-1800"),
        pytest.param("Pejabat boleh dihubungi di 03-2345 6789.", id="landline-03"),
        pytest.param("Cawangan 04-123 4567 dibuka.", id="landline-04"),
        pytest.param("Jika ditipu, hubungi NSRC di 997.", id="nsrc-997"),
        pytest.param("Jumlah tertunggak RM 1,234.56.", id="rm-amount"),
        pytest.param("Bayaran RM1234 sahaja.", id="rm-plain"),
        pytest.param("Tarikh akhir 12/12/2026.", id="date-slash"),
        pytest.param("Tarikh akhir 2026-12-08.", id="date-iso"),
        pytest.param("Tarikh akhir 8 Dis 2026.", id="date-long"),
        pytest.param("Rujukan INV-2026-00123.", id="ref-inv"),
        pytest.param("Rujukan TNB/2026/123.", id="ref-tnb"),
    ],
)
def test_mask_keeps(text):
    masked, count = mask(text)
    assert masked == text
    assert count == 0


def test_mask_counts_every_item():
    text = "KP 900101-14-5678 dan 880101-02-3344, emel a@b.com, fon 0123456789."
    masked, count = mask(text)
    assert count == 4
    assert masked.count("[IC DISEMBUNYIKAN]") == 2
    assert masked.count("[EMEL DISEMBUNYIKAN]") == 1
    assert masked.count("[TELEFON DISEMBUNYIKAN]") == 1


def test_mask_mixed_paragraph():
    text = (
        "Pemohon Ahmad bin Ali (No. KP 900101-14-5678) menghantar e-mel ke "
        "ahmad.ali84@contoh.com.my pada 8 Dis 2026 mengenai akaun 1234 5678 9012 3456 "
        "dan nombor telefon 012-345 6789 untuk bayaran RM 1,234.56 sebelum 12/12/2026. "
        "Sebarang pertanyaan, hubungi 1300-88-1234 atau 03-2345 6789."
    )
    expected = (
        "Pemohon Ahmad bin Ali (No. KP [IC DISEMBUNYIKAN]) menghantar e-mel ke "
        "[EMEL DISEMBUNYIKAN] pada 8 Dis 2026 mengenai akaun [AKAUN DISEMBUNYIKAN] "
        "dan nombor telefon [TELEFON DISEMBUNYIKAN] untuk bayaran RM 1,234.56 "
        "sebelum 12/12/2026. Sebarang pertanyaan, hubungi 1300-88-1234 atau 03-2345 6789."
    )
    masked, count = mask(text)
    assert masked == expected
    assert count == 4


def test_mask_empty_text():
    assert mask("") == ("", 0)
