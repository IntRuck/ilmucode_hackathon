"""ILMU API client: chat completions, image transcription and ask().

ILMU is the only AI service. Logs status codes and error types only,
never document text, questions or answers.
"""

import base64
import logging
import re
import time

import requests

import config
import postprocess
import prompts
from config import TEMPERATURE
from contracts import Answer, IlmuError

_LOG = logging.getLogger(__name__)

_MODEL_ATTRS = {"main": "model_main", "fast": "model_fast", "vision": "model_vision"}

# Reasoning blocks emitted by some models are stripped from answers.
# Built from unicode escapes so the literal tags never appear in source.
_THINK_RE = re.compile("\u003cthink\u003e.*?\u003c/think\u003e", re.DOTALL)
_RETRY_SLEEP_S = 1.5

_MSG_MISSING_KEY = "Kunci API ILMU tidak ditetapkan."
_MSG_BAD_KEY = "Kunci API ILMU tidak sah."
_MSG_TIMEOUT = "ILMU mengambil masa terlalu lama. Sila cuba lagi."
_MSG_UNREACHABLE = "Perkhidmatan ILMU tidak dapat dihubungi. Sila cuba lagi sebentar lagi."
_MSG_EMPTY = "Model tidak memberikan jawapan. Sila cuba lagi."
_MSG_BAD_MODE = "Mod tidak sah. Sila pilih Ringkaskan, Tanya, Terangkan atau Semak."
_MSG_NO_QUESTION = "Sila taip soalan anda dahulu."
_MSG_ASK_FAILED = "Jawapan tidak dapat dijana sekarang. Sila cuba lagi sebentar lagi."

_TRANSCRIBE_PROMPT = (
    "Salin semua teks yang tertera dalam imej ini tepat seperti asalnya. "
    "Kekalkan baris baharu. Jangan ringkaskan, jangan terjemah dan jangan "
    "beri sebarang ulasan. Keluarkan teks sahaja."
)


def chat(messages, *, role="main", temperature=TEMPERATURE):
    """Send an OpenAI-style chat completion request to ILMU, return the text."""
    settings = config.get_settings()
    if not settings.api_key:
        _LOG.warning("ILMU error type: MissingAPIKey")
        raise IlmuError(_MSG_MISSING_KEY)
    if role not in _MODEL_ATTRS:
        raise ValueError(f"Peranan model tidak dikenali: {role!r}")
    url = f"{settings.base_url}/chat/completions"
    headers = {"Authorization": f"Bearer {settings.api_key}"}
    payload = {
        "model": getattr(settings, _MODEL_ATTRS[role]),
        "messages": messages,
        "temperature": temperature,
        "max_tokens": config.MAX_ANSWER_TOKENS,
    }
    attempts = config.MAX_RETRIES + 1
    for attempt in range(attempts):
        last = attempt + 1 == attempts
        try:
            response = requests.post(
                url, headers=headers, json=payload, timeout=config.REQUEST_TIMEOUT_S
            )
        except requests.exceptions.Timeout as exc:
            _LOG.warning("ILMU error type: %s", type(exc).__name__)
            if last:
                raise IlmuError(_MSG_TIMEOUT) from exc
            time.sleep(_RETRY_SLEEP_S)
        except requests.exceptions.RequestException as exc:
            _LOG.warning("ILMU error type: %s", type(exc).__name__)
            if last:
                raise IlmuError(_MSG_UNREACHABLE) from exc
            time.sleep(_RETRY_SLEEP_S)
        else:
            if response.status_code in (401, 403):
                _LOG.warning("ILMU HTTP status: %s", response.status_code)
                raise IlmuError(_MSG_BAD_KEY)
            if response.status_code == 429 or response.status_code >= 500:
                _LOG.warning("ILMU HTTP status: %s", response.status_code)
                if last:
                    raise IlmuError(_MSG_UNREACHABLE)
                time.sleep(_RETRY_SLEEP_S)
            elif response.status_code >= 400:
                _LOG.warning("ILMU HTTP status: %s", response.status_code)
                raise IlmuError(_MSG_UNREACHABLE)
            else:
                return _extract_content(response)
    raise IlmuError(_MSG_UNREACHABLE)


def _extract_content(response):
    try:
        data = response.json()
        content = data["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        _LOG.warning("ILMU error type: %s", type(exc).__name__)
        raise IlmuError(_MSG_UNREACHABLE) from exc
    text = _THINK_RE.sub("", content if isinstance(content, str) else "").strip()
    if not text:
        _LOG.warning("ILMU error type: EmptyContent")
        raise IlmuError(_MSG_EMPTY)
    return text


def transcribe_image(image_bytes: bytes, mime: str) -> str | None:
    """Transcribe an image via the ILMU vision model.

    Returns None in demo mode, on any IlmuError, or when the result is
    shorter than MIN_CHARS.
    """
    if config.get_settings().demo:
        return None
    data_uri = "data:%s;base64,%s" % (
        mime,
        base64.b64encode(image_bytes).decode("ascii"),
    )
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": _TRANSCRIBE_PROMPT},
                {"type": "image_url", "image_url": {"url": data_uri}},
            ],
        }
    ]
    try:
        text = chat(messages, role="vision", temperature=0)
    except IlmuError as exc:
        _LOG.warning("ILMU error type: %s", type(exc).__name__)
        return None
    if len(text) < config.MIN_CHARS:
        return None
    return text


def ask(doc_text, mode, lang, question=None, history=None) -> Answer:
    """Run one answer mode end to end; never raises."""
    mode = mode if isinstance(mode, str) else ""
    lang = lang if isinstance(lang, str) else "bm"
    try:
        if mode not in config.MODES:
            return Answer(mode=mode, lang=lang, error=_MSG_BAD_MODE)
        if mode == "tanya" and (question is None or not str(question).strip()):
            return Answer(mode=mode, lang=lang, error=_MSG_NO_QUESTION)
        if config.get_settings().demo:
            import demo

            raw = demo.demo_answer(mode, lang, question, doc_text)
            is_demo = True
        else:
            messages = prompts.build_messages(
                doc_text, mode, lang, question=question, history=history
            )
            raw = chat(messages, role=config.MODE_MODEL_ROLE[mode])
            is_demo = False
        semak = postprocess.parse_semak(raw, lang) if mode == "semak" else None
        return Answer(mode=mode, lang=lang, text=raw, semak=semak, demo=is_demo)
    except IlmuError as exc:
        return Answer(mode=mode, lang=lang, error=str(exc))
    except Exception as exc:
        _LOG.warning("ask error type: %s", type(exc).__name__)
        return Answer(mode=mode, lang=lang, error=_MSG_ASK_FAILED)
