"""Tests for ilmu.chat, ilmu.transcribe_image and ilmu.ask (no network).

requests.post and config.get_settings are monkeypatched; no real ILMU
call is ever made.
"""

import base64
import sys
import time
import types

import pytest
import requests

import config
import ilmu
from contracts import Answer, IlmuError

# Reasoning-block tags, built from escapes so the test source never
# contains the literal tags.
THINK_OPEN = "\u003cthink\u003e"
THINK_CLOSE = "\u003c/think\u003e"


class FakeResponse:
    def __init__(self, status_code=200, content="Jawapan ujian."):
        self.status_code = status_code
        self._content = content

    def json(self):
        return {
            "choices": [
                {"message": {"content": self._content, "reasoning_content": "diabaikan"}}
            ]
        }


def make_settings(api_key="kunci-uji"):
    return config.Settings(
        api_key=api_key,
        base_url="https://ilmu.example/v1",
        model_main="model-utama",
        model_fast="model-pantas",
        model_vision="model-penglihatan",
    )


def install_post(monkeypatch, outcomes):
    calls = []
    remaining = iter(outcomes)

    def fake_post(url, headers=None, json=None, timeout=None, **kwargs):
        calls.append({"url": url, "headers": headers, "json": json, "timeout": timeout})
        outcome = next(remaining)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(requests, "post", fake_post)
    return calls


@pytest.fixture
def live(monkeypatch):
    monkeypatch.setattr(config, "get_settings", lambda: make_settings())
    monkeypatch.setattr(time, "sleep", lambda seconds: None)


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.setattr(config, "get_settings", lambda: make_settings(api_key=None))


USER_MESSAGE = [{"role": "user", "content": "uji"}]


def test_chat_success(live, monkeypatch):
    calls = install_post(monkeypatch, [FakeResponse(200, "Jawapan ujian.")])
    assert ilmu.chat(USER_MESSAGE) == "Jawapan ujian."
    assert len(calls) == 1
    call = calls[0]
    assert call["url"] == "https://ilmu.example/v1/chat/completions"
    assert call["headers"] == {"Authorization": "Bearer kunci-uji"}
    assert call["json"]["model"] == "model-utama"
    assert call["json"]["messages"] == USER_MESSAGE
    assert call["json"]["temperature"] == config.TEMPERATURE
    assert call["json"]["max_tokens"] == config.MAX_ANSWER_TOKENS
    assert call["timeout"] == config.REQUEST_TIMEOUT_S


def test_chat_removes_reasoning_blocks(live, monkeypatch):
    content = THINK_OPEN + "\nalausan dalaman\n" + THINK_CLOSE + "\n\n**Dokumen:** Bil air."
    install_post(monkeypatch, [FakeResponse(200, content)])
    assert ilmu.chat(USER_MESSAGE) == "**Dokumen:** Bil air."


def test_chat_retries_once_on_503_then_succeeds(live, monkeypatch):
    calls = install_post(
        monkeypatch, [FakeResponse(503), FakeResponse(200, "Jawapan selepas cuba semula.")]
    )
    assert ilmu.chat(USER_MESSAGE) == "Jawapan selepas cuba semula."
    assert len(calls) == 2


def test_chat_401_raises_ilmu_error_with_bm_text(live, monkeypatch):
    calls = install_post(monkeypatch, [FakeResponse(401)])
    with pytest.raises(IlmuError) as exc_info:
        ilmu.chat(USER_MESSAGE)
    assert "Kunci API ILMU tidak sah." in str(exc_info.value)
    assert len(calls) == 1


def test_chat_timeout_raises_ilmu_error(live, monkeypatch):
    calls = install_post(
        monkeypatch,
        [requests.exceptions.Timeout(), requests.exceptions.Timeout()],
    )
    with pytest.raises(IlmuError) as exc_info:
        ilmu.chat(USER_MESSAGE)
    assert "ILMU mengambil masa terlalu lama" in str(exc_info.value)
    assert len(calls) == 2


def test_chat_connection_error_after_retry(live, monkeypatch):
    calls = install_post(
        monkeypatch,
        [requests.exceptions.ConnectionError(), requests.exceptions.ConnectionError()],
    )
    with pytest.raises(IlmuError) as exc_info:
        ilmu.chat(USER_MESSAGE)
    assert "tidak dapat dihubungi" in str(exc_info.value)
    assert len(calls) == 2


def test_chat_empty_content_raises(live, monkeypatch):
    install_post(monkeypatch, [FakeResponse(200, "")])
    with pytest.raises(IlmuError) as exc_info:
        ilmu.chat(USER_MESSAGE)
    assert "jawapan" in str(exc_info.value)


def test_chat_missing_key_raises(demo):
    with pytest.raises(IlmuError) as exc_info:
        ilmu.chat(USER_MESSAGE)
    assert "Kunci API" in str(exc_info.value)


def test_chat_role_picks_the_right_model(live, monkeypatch):
    calls = install_post(monkeypatch, [FakeResponse(), FakeResponse(), FakeResponse()])
    ilmu.chat(USER_MESSAGE, role="fast")
    ilmu.chat(USER_MESSAGE, role="vision")
    ilmu.chat(USER_MESSAGE, role="main")
    assert [c["json"]["model"] for c in calls] == [
        "model-pantas",
        "model-penglihatan",
        "model-utama",
    ]


def test_chat_custom_temperature(live, monkeypatch):
    calls = install_post(monkeypatch, [FakeResponse()])
    ilmu.chat(USER_MESSAGE, temperature=0)
    assert calls[0]["json"]["temperature"] == 0


def test_ask_demo_mode_uses_fake_demo_module(demo, monkeypatch):
    fake_demo = types.ModuleType("demo")
    fake_demo.demo_answer = (
        lambda mode, lang, question=None, doc_text=None: f"demo:{mode}:{lang}:{question}"
    )
    monkeypatch.setitem(sys.modules, "demo", fake_demo)
    answer = ilmu.ask("Teks dokumen demo.", "tanya", "bm", question="Apakah maksudnya?")
    assert isinstance(answer, Answer)
    assert answer.demo is True
    assert answer.text == "demo:tanya:bm:Apakah maksudnya?"
    assert answer.error is None
    assert answer.semak is None


def test_ask_demo_semak_is_parsed(demo, monkeypatch):
    fake_demo = types.ModuleType("demo")
    fake_demo.demo_answer = lambda mode, lang, question=None, doc_text=None: (
        "RISIKO: Tinggi\n\nTanda amaran:\n- Minta bayaran ke akaun peribadi\n\n"
        "Cara sahkan:\nHubungi bank melalui nombor rasmi di laman web bank."
    )
    monkeypatch.setitem(sys.modules, "demo", fake_demo)
    answer = ilmu.ask("Teks.", "semak", "bm")
    assert answer.demo is True
    assert answer.error is None
    assert answer.semak is not None
    assert answer.semak.level == "Tinggi"
    assert answer.semak.flags == ["Minta bayaran ke akaun peribadi"]


def test_ask_live_semak_is_parsed(live, monkeypatch):
    raw = (
        "RISIKO: Sederhana\n\nTanda amaran:\n- Nombor penghantar tidak dikenali\n\n"
        "Cara sahkan:\nHubungi agensi melalui nombor rasmi di laman web agensi."
    )
    install_post(monkeypatch, [FakeResponse(200, raw)])
    answer = ilmu.ask("Teks dokumen.", "semak", "bm")
    assert answer.error is None
    assert answer.demo is False
    assert answer.text == raw
    assert answer.semak is not None
    assert answer.semak.level == "Sederhana"
    assert answer.semak.flags == ["Nombor penghantar tidak dikenali"]


def test_ask_uses_mode_model_role(live, monkeypatch):
    calls = install_post(monkeypatch, [FakeResponse(200, "Ringkasan.")])
    ilmu.ask("Teks dokumen.", "ringkaskan", "bm")
    assert calls[0]["json"]["model"] == "model-pantas"
    messages = calls[0]["json"]["messages"]
    assert messages[0]["role"] == "system"
    assert "<dokumen>\nTeks dokumen.\n</dokumen>" in messages[-1]["content"]


def test_ask_returns_error_answer_on_ilmu_error(live, monkeypatch):
    install_post(
        monkeypatch,
        [requests.exceptions.ConnectionError(), requests.exceptions.ConnectionError()],
    )
    answer = ilmu.ask("Teks dokumen.", "terangkan", "bm")
    assert isinstance(answer, Answer)
    assert answer.error is not None
    assert "tidak dapat dihubungi" in answer.error
    assert answer.text == ""
    assert answer.demo is False


def test_ask_never_raises_on_unexpected_error(live, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("kegagalan tak dijangka")

    monkeypatch.setattr(requests, "post", boom)
    answer = ilmu.ask("Teks dokumen.", "terangkan", "bm")
    assert isinstance(answer, Answer)
    assert answer.error is not None


def test_ask_unknown_mode_returns_bm_error(live):
    answer = ilmu.ask("Teks dokumen.", "mod-tak-sah", "bm")
    assert answer.error is not None
    assert answer.text == ""


def test_ask_empty_tanya_question_returns_bm_error(live):
    answer = ilmu.ask("Teks dokumen.", "tanya", "bm", question="   ")
    assert answer.error is not None
    assert answer.text == ""


def test_transcribe_image_returns_none_in_demo_mode(demo):
    assert ilmu.transcribe_image(b"byte-imej", "image/jpeg") is None


def test_transcribe_image_sends_vision_request(live, monkeypatch):
    long_text = "NOTIS PEMOTONGAN BEKALAN ELEKTRIK KEPADA PEMILIK AKAUN 1234567"
    calls = install_post(monkeypatch, [FakeResponse(200, long_text)])
    assert ilmu.transcribe_image(b"byte-imej", "image/jpeg") == long_text
    call = calls[0]
    assert call["json"]["model"] == "model-penglihatan"
    assert call["json"]["temperature"] == 0
    message = call["json"]["messages"][0]
    assert message["role"] == "user"
    parts = message["content"]
    assert isinstance(parts, list) and len(parts) == 2
    assert parts[0]["type"] == "text"
    assert parts[1]["type"] == "image_url"
    expected_uri = "data:image/jpeg;base64," + base64.b64encode(b"byte-imej").decode("ascii")
    assert parts[1]["image_url"]["url"] == expected_uri


def test_transcribe_image_short_result_returns_none(live, monkeypatch):
    install_post(monkeypatch, [FakeResponse(200, "terlalu pendek")])
    assert ilmu.transcribe_image(b"byte-imej", "image/png") is None


def test_transcribe_image_ilmu_error_returns_none(live, monkeypatch):
    install_post(monkeypatch, [FakeResponse(500), FakeResponse(500)])
    assert ilmu.transcribe_image(b"byte-imej", "image/png") is None
