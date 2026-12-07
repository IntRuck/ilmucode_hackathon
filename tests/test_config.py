"""Tests for the shared settings and constants in `config.py`."""

from dataclasses import FrozenInstanceError

import pytest

import config

SETTING_KEYS = (
    "ILMU_API_KEY",
    "DOCBM_BASE_URL",
    "DOCBM_MODEL_MAIN",
    "DOCBM_MODEL_FAST",
    "DOCBM_MODEL_VISION",
)


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch):
    """Keep ambient variables and any real Streamlit secrets out of these tests."""
    for key in SETTING_KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(config, "_from_secrets", lambda _key: None)


def test_demo_mode_without_api_key():
    settings = config.get_settings()
    assert settings.api_key is None
    assert settings.demo is True


def test_defaults():
    settings = config.get_settings()
    assert settings.base_url == "https://api.ilmu.ai/v1"
    assert settings.model_main == "ilmu-glm-5.3"
    assert settings.model_fast == "ilmu-glm-5.3-flash"
    assert settings.model_vision == "ilmu-vision-v1.3"


def test_env_overrides(monkeypatch):
    monkeypatch.setenv("ILMU_API_KEY", "kunci-uji")
    monkeypatch.setenv("DOCBM_BASE_URL", "https://uji.example.com/v1")
    monkeypatch.setenv("DOCBM_MODEL_MAIN", "model-utama")
    monkeypatch.setenv("DOCBM_MODEL_FAST", "model-laju")
    monkeypatch.setenv("DOCBM_MODEL_VISION", "model-penglihatan")

    settings = config.get_settings()

    assert settings == config.Settings(
        api_key="kunci-uji",
        base_url="https://uji.example.com/v1",
        model_main="model-utama",
        model_fast="model-laju",
        model_vision="model-penglihatan",
    )
    assert settings.demo is False


def test_base_url_trailing_slash_stripped(monkeypatch):
    monkeypatch.setenv("DOCBM_BASE_URL", "https://uji.example.com/v1/")
    assert config.get_settings().base_url == "https://uji.example.com/v1"


def test_disclaimer_texts_exact():
    assert config.DISCLAIMER == {
        "bm": "Jawapan ini dijana oleh AI dan mungkin tidak tepat. Sila semak dokumen asal. Ini bukan nasihat undang-undang atau kewangan.",
        "en": "This answer is AI-generated and may be inaccurate. Please check the original document. This is not legal or financial advice.",
    }


def test_mode_model_role_covers_all_modes():
    assert config.MODES == ("ringkaskan", "tanya", "terangkan", "semak")
    assert set(config.MODE_MODEL_ROLE) == set(config.MODES)
    assert set(config.MODE_MODEL_ROLE.values()) == {"fast", "main"}


def test_ilmu_base_url_names_are_ignored(monkeypatch):
    monkeypatch.setenv("ILMU_BASE_URL", "https://alat.example.com/v1")
    monkeypatch.setenv("ILMU_API_BASE_URL", "https://alat.example.com/v2")
    assert config.get_settings().base_url == "https://api.ilmu.ai/v1"


def test_settings_frozen_with_demo_property():
    assert config.Settings().demo is True
    settings = config.Settings(api_key="kunci")
    assert settings.demo is False
    with pytest.raises(FrozenInstanceError):
        settings.api_key = "lain"
