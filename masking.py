"""Masking of personal data (IC, e-mail, mobile, bank/card) before analysis."""

import re

IC_PLACEHOLDER = "[IC DISEMBUNYIKAN]"
EMAIL_PLACEHOLDER = "[EMEL DISEMBUNYIKAN]"
MOBILE_PLACEHOLDER = "[TELEFON DISEMBUNYIKAN]"
BANK_PLACEHOLDER = "[AKAUN DISEMBUNYIKAN]"

# IC: 6-2-4 with dashes, tolerating stray OCR spaces, or a bare 12-digit run.
_IC_DASHED = re.compile(r"(?<!\d)\d{6}\s*-\s*\d{2}\s*-\s*\d{4}(?!\d)")
_IC_PLAIN = re.compile(r"(?<!\d)\d{12}(?!\d)")

_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

# Mobile: 01x or +601x/601x, separators optional; 011 numbers carry 8 trailing digits.
_MOBILE_DOMESTIC = re.compile(
    r"(?<!\d)01(?:1(?:[ \t-]?\d){7,8}|[2-9](?:[ \t-]?\d){7})(?!\d)"
)
_MOBILE_INTERNATIONAL = re.compile(
    r"(?<![A-Za-z\d])(?:\+60|60)[ \t-]?1(?:1(?:[ \t-]?\d){7,8}|[2-9](?:[ \t-]?\d){7})(?!\d)"
)

# Bank/card: 10-19 digit run, or groups of 4 digits; 1300/1800 hotlines excluded.
_BANK_RUN = re.compile(r"(?<!\d)(?!(?:1300|1800))\d{10,19}(?!\d)")
_BANK_GROUPS = re.compile(r"(?<!\d)(?!(?:1300|1800))\d{4}(?:[ \t-]\d{4}){2,3}(?!\d)")

# Order matters: IC before bank so a 12-digit run is treated as an IC, mobile
# before bank so 01x runs are treated as phone numbers.
_PATTERNS = (
    (_IC_DASHED, IC_PLACEHOLDER),
    (_IC_PLAIN, IC_PLACEHOLDER),
    (_EMAIL, EMAIL_PLACEHOLDER),
    (_MOBILE_DOMESTIC, MOBILE_PLACEHOLDER),
    (_MOBILE_INTERNATIONAL, MOBILE_PLACEHOLDER),
    (_BANK_RUN, BANK_PLACEHOLDER),
    (_BANK_GROUPS, BANK_PLACEHOLDER),
)


def mask(text: str) -> tuple[str, int]:
    """Return (masked text, number of masked items).

    Masked: IC numbers, e-mail addresses, mobile numbers, bank/card numbers.
    Kept: 1300/1800 hotlines, landlines, 997, RM amounts, dates, references
    containing letters.
    """
    total = 0
    for pattern, placeholder in _PATTERNS:
        text, replaced = pattern.subn(placeholder, text)
        total += replaced
    return text, total
