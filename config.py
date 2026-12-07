"""Shared constants and settings for Doc Explainer BM.

All names and values are the binding ones from `specs/INTERFACES.md`.
`get_settings()` resolves each setting from Streamlit secrets first, then
environment variables, then the defaults in the `Settings` dataclass. Only
`ILMU_API_KEY` and the `DOCBM_*` names are read: `ILMU_BASE_URL` and
`ILMU_API_BASE_URL` belong to the ILMUcode tool itself and must never be
used by this app.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

APP_NAME = "Doc Explainer BM"

MAX_FILE_MB = 10
MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_CHARS = 24000
MIN_CHARS = 20
IMAGE_MAX_SIDE_PX = 1600
REQUEST_TIMEOUT_S = 45
MAX_RETRIES = 1
TANYA_HISTORY_TURNS = 3
TEMPERATURE = 0.2
MAX_ANSWER_TOKENS = 900

ACCEPTED_EXTENSIONS = ("pdf", "docx", "png", "jpg", "jpeg")
MODES = ("ringkaskan", "tanya", "terangkan", "semak")
LANGS = ("bm", "en")
RISK_LEVELS = ("Rendah", "Sederhana", "Tinggi")
RISK_FALLBACK = "Sederhana"

MODE_LABELS = {
    "bm": {
        "ringkaskan": "Ringkaskan",
        "tanya": "Tanya",
        "terangkan": "Terangkan",
        "semak": "Semak",
    },
    "en": {
        "ringkaskan": "Summarise",
        "tanya": "Ask",
        "terangkan": "Explain",
        "semak": "Check",
    },
}

MODE_MODEL_ROLE = {
    "ringkaskan": "fast",
    "tanya": "fast",
    "terangkan": "main",
    "semak": "main",
}

DISCLAIMER = {
    "bm": "Jawapan ini dijana oleh AI dan mungkin tidak tepat. Sila semak dokumen asal. Ini bukan nasihat undang-undang atau kewangan.",
    "en": "This answer is AI-generated and may be inaccurate. Please check the original document. This is not legal or financial advice.",
}

SEMAK_FOOTER = {
    "bm": "Sentiasa sahkan dengan agensi berkenaan melalui nombor rasmi di laman web mereka, bukan nombor dalam dokumen yang meragukan. Jika ditipu, hubungi NSRC di 997.",
    "en": "Always verify with the agency through the official number on its website, not a number printed in a suspicious document. If you have been scammed, call NSRC at 997.",
}


@dataclass(frozen=True)
class Settings:
    """Runtime settings; `demo` is true when no API key is configured."""

    api_key: str | None = None
    base_url: str = "https://api.ilmu.ai/v1"
    model_main: str = "ilmu-glm-5.3"
    model_fast: str = "ilmu-glm-5.3-flash"
    model_vision: str = "ilmu-vision-v1.3"

    @property
    def demo(self) -> bool:
        return not self.api_key


def _from_secrets(key: str) -> str | None:
    """Read `key` from Streamlit secrets; None when Streamlit or the key is unavailable."""
    try:
        import streamlit as st
    except Exception:
        return None
    try:
        value = st.secrets.get(key)
    except Exception:
        return None
    if not isinstance(value, str):
        return None
    return value.strip() or None


def _from_env(key: str) -> str | None:
    return os.environ.get(key, "").strip() or None


def _lookup(key: str) -> str | None:
    """Streamlit secrets first, then environment variables; empty values count as unset."""
    return _from_secrets(key) or _from_env(key)


def get_settings() -> Settings:
    """Current settings: Streamlit secrets, then environment, then the defaults."""
    defaults = Settings()
    base_url = _lookup("DOCBM_BASE_URL") or defaults.base_url
    return Settings(
        api_key=_lookup("ILMU_API_KEY"),
        base_url=base_url.rstrip("/"),
        model_main=_lookup("DOCBM_MODEL_MAIN") or defaults.model_main,
        model_fast=_lookup("DOCBM_MODEL_FAST") or defaults.model_fast,
        model_vision=_lookup("DOCBM_MODEL_VISION") or defaults.model_vision,
    )
