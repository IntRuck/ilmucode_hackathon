"""Tests for the Streamlit interface in `app.py` (task T3).

The app runs under `streamlit.testing.v1.AppTest` in demo mode: no
`ILMU_API_KEY` in the environment and no Streamlit secrets, so every answer
comes from `demo.demo_answer` and no network request is made.

The module is skipped (not failed) while the `demo`, `ilmu` or `pipeline`
tasks have not written their modules yet.
"""

from pathlib import Path

import pytest

pytest.importorskip("demo")
pytest.importorskip("ilmu")
pytest.importorskip("pipeline")

import config
import ilmu
from contracts import Answer, SemakResult
from streamlit.testing.v1 import AppTest

_APP_PATH = str(Path(__file__).resolve().parents[1] / "app.py")
_RUN_TIMEOUT_S = 20


@pytest.fixture(autouse=True)
def demo_mode(monkeypatch):
    """Force demo mode: no API key in the environment and no secrets."""
    monkeypatch.delenv("ILMU_API_KEY", raising=False)
    monkeypatch.setattr(config, "_from_secrets", lambda _key: None)


def _run_app() -> AppTest:
    """Run the app once and return the AppTest handle."""
    at = AppTest.from_file(_APP_PATH, default_timeout=_RUN_TIMEOUT_S)
    at.run()
    return at


def _load_first_sample() -> AppTest:
    """Run the app, tick consent, then click the first sample document."""
    at = _run_app()
    at.checkbox(key="consent").check().run()
    at.button(key="sample_0").click().run()
    return at


def _markdown_texts(at: AppTest) -> str:
    return "\n".join(element.value for element in at.markdown)


def test_app_runs_without_exceptions():
    at = _run_app()
    assert not at.exception
    assert config.get_settings().demo is True
    # Demo mode is announced so the user knows the answers are examples.
    assert "Mod demo" in _markdown_texts(at)


def test_modes_hidden_until_consent():
    at = _run_app()
    assert not at.exception
    # No mode button is rendered while consent is unticked.
    for word in ("Ringkaskan", "Tanya", "Terangkan", "Semak"):
        assert not any(word in button.label for button in at.button)
    # Steps 2 and 3 stay hidden, with a short hint pointing at Step 1.
    texts = _markdown_texts(at)
    assert "Langkah 2" not in texts
    assert "Langkah 3" not in texts
    assert "Sila tanda kotak" in texts


def test_sample_then_ringkaskan_shows_answer_and_disclaimer():
    at = _load_first_sample()
    assert not at.exception
    # The first sample document was read and stored.
    assert "Dokumen sedia dianalisis." in _markdown_texts(at)
    at.button(key="mode_ringkaskan").click().run()
    assert not at.exception
    texts = _markdown_texts(at)
    # A Ringkasan answer always starts with its "**Dokumen:**" line...
    assert "Dokumen:" in texts
    # ...and the disclaimer appears under every answer.
    assert config.DISCLAIMER["bm"] in texts


def test_english_toggle_changes_labels():
    at = _run_app()
    at.checkbox(key="consent").check().run()
    mode_button = at.button(key="mode_ringkaskan")
    assert config.MODE_LABELS["bm"]["ringkaskan"] in mode_button.label
    at.toggle(key="lang_en").set_value(True).run()
    assert not at.exception
    mode_button = at.button(key="mode_ringkaskan")
    assert config.MODE_LABELS["en"]["ringkaskan"] in mode_button.label
    assert config.MODE_LABELS["bm"]["ringkaskan"] not in mode_button.label
    # Step titles switch language too.
    texts = _markdown_texts(at)
    assert "Step 3" in texts
    assert "Langkah 3" not in texts


def test_semak_shows_raw_text_when_model_ignored_format(monkeypatch):
    raw = "Jawapan model yang langsung tidak mengikut format semak."

    def fake_ask(doc_text, mode, lang, question=None, history=None):
        return Answer(mode=mode, lang=lang, text=raw, semak=SemakResult(level="Tinggi"))

    monkeypatch.setattr(ilmu, "ask", fake_ask)
    at = _load_first_sample()
    at.button(key="mode_semak").click().run()
    assert not at.exception
    texts = _markdown_texts(at)
    # The risk badge is shown, then the raw answer text under it.
    assert "Risiko tinggi" in texts
    assert raw in texts
    # No empty section headings; the raw text replaces them.
    assert "Tanda amaran" not in texts
    assert "Cara sahkan" not in texts
    # The Semak footer and the disclaimer still follow the answer.
    assert config.SEMAK_FOOTER["bm"] in texts
    assert config.DISCLAIMER["bm"] in texts
