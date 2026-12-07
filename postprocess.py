"""Parsing and sanitising of Semak (risk check) answers.

Parsing accepts both BM and EN answer formats regardless of ``lang``
(the parameter is kept for interface compatibility).
"""

import re

import config
from contracts import SemakResult

_LEVELS = {
    "rendah": "Rendah",
    "sederhana": "Sederhana",
    "tinggi": "Tinggi",
    "low": "Rendah",
    "medium": "Sederhana",
    "high": "Tinggi",
}

_LEVEL_PREFIXES = ("risiko:", "risk:")
_FLAGS_HEADERS = ("tanda amaran", "warning signs")
_VERIFY_HEADERS = ("cara sahkan", "how to verify")

_BULLET_RE = re.compile(r"^(?:[-*•]|\d+[.)])\s*")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")

# Sentences calling the document safe or genuine are removed. The word
# "selamat" in greetings is not a safety claim, so greetings are masked
# before matching.
_SAFE_PATTERNS = tuple(
    re.compile(pattern)
    for pattern in (
        r"selamat",
        r"adalah\s+sah",
        r"tulen",
        r"bukan\s+penipuan",
        r"tidak\s+berbahaya",
        r"boleh\s+dipercayai",
        r"\bsafe\b",
        r"\bgenuine\b",
        r"\blegitimate\b",
        r"\bnot\s+a\s+scam\b",
        r"\btrustworthy\b",
    )
)
_GREETINGS = (
    "selamat pagi",
    "selamat tengah hari",
    "selamat petang",
    "selamat malam",
    "selamat datang",
    "selamat sejahtera",
    "selamat hari raya",
)


def parse_semak(raw: str, lang: str) -> SemakResult:
    """Parse a Semak answer into a SemakResult; never raises."""
    try:
        return _parse(raw)
    except Exception:
        return SemakResult(level=config.RISK_FALLBACK)


def _parse(raw):
    if not isinstance(raw, str) or not raw.strip():
        return SemakResult(level=config.RISK_FALLBACK)
    level = _parse_level(raw)
    flags_lines, verify_lines = _split_sections(raw)
    flags = []
    sanitised = False
    for flag in flags_lines:
        cleaned, removed = _drop_safe_claims(flag)
        sanitised = sanitised or removed
        if cleaned:
            flags.append(cleaned)
    verify, removed = _drop_safe_claims(" ".join(verify_lines))
    sanitised = sanitised or removed
    return SemakResult(level=level, flags=flags, verify=verify, sanitised=sanitised)


def _parse_level(raw):
    for line in raw.splitlines():
        squashed = line.replace("*", "").replace(" ", "").lower()
        for prefix in _LEVEL_PREFIXES:
            if squashed.startswith(prefix):
                return _LEVELS.get(squashed[len(prefix):], config.RISK_FALLBACK)
    return config.RISK_FALLBACK


def _split_sections(raw):
    flags_lines = []
    verify_lines = []
    section = None
    for line in raw.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        header = _match_header(stripped)
        if header is not None:
            kind, inline = header
            section = kind
            if inline:
                (flags_lines if kind == "flags" else verify_lines).append(inline)
            continue
        if _is_level_line(stripped):
            continue
        if section == "flags":
            bullet = _bullet_text(stripped)
            if bullet:
                flags_lines.append(bullet)
        elif section == "verify":
            verify_lines.append(_bullet_text(stripped) or stripped)
    return flags_lines, verify_lines


def _match_header(line):
    normalised = re.sub(r"\s+", " ", line.replace("*", "").strip().lower())
    for header in _FLAGS_HEADERS:
        matched, inline = _header_match(normalised, header, line)
        if matched:
            return "flags", inline
    for header in _VERIFY_HEADERS:
        matched, inline = _header_match(normalised, header, line)
        if matched:
            return "verify", inline
    return None


def _header_match(normalised, header, original_line):
    if not normalised.startswith(header):
        return False, ""
    rest = normalised[len(header):].lstrip()
    if not rest or rest == ":":
        return True, ""
    if rest.startswith(":"):
        inline = original_line.split(":", 1)[1].strip() if ":" in original_line else ""
        return True, _bullet_text(inline) or inline
    return False, ""


def _is_level_line(line):
    squashed = line.replace("*", "").replace(" ", "").lower()
    return any(squashed.startswith(prefix) for prefix in _LEVEL_PREFIXES)


def _bullet_text(line):
    match = _BULLET_RE.match(line)
    if match is None:
        return None
    text = line[match.end():].strip()
    return text or None


def _drop_safe_claims(text):
    kept = []
    removed = False
    for sentence in _SENTENCE_SPLIT_RE.split(text):
        sentence = sentence.strip()
        if not sentence:
            continue
        if _is_safe_claim(sentence):
            removed = True
            continue
        kept.append(sentence)
    return " ".join(kept), removed


def _is_safe_claim(sentence):
    masked = sentence.lower()
    for greeting in _GREETINGS:
        masked = masked.replace(greeting, " ")
    return any(pattern.search(masked) for pattern in _SAFE_PATTERNS)
