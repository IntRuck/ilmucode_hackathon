"""Shared data types for Doc Explainer BM.

The dataclasses below are the contracts exchanged by the module functions,
each owned by one task (see `specs/INTERFACES.md`):

- `masking.mask(text: str) -> tuple[str, int]`
- `pipeline.extract_text(file_name: str, data: bytes) -> ExtractResult`
- `pipeline.prepare(raw_text: str) -> PreparedDoc`
- `prompts.build_messages(doc_text, mode, lang, question=None, history=None) -> list[dict]`
- `ilmu.chat(messages, *, role="main", temperature=TEMPERATURE) -> str`
- `ilmu.transcribe_image(image_bytes: bytes, mime: str) -> str | None`
- `ilmu.ask(doc_text, mode, lang, question=None, history=None) -> Answer`
- `postprocess.parse_semak(raw: str, lang: str) -> SemakResult`
- `demo.demo_answer(mode, lang, question=None, doc_text=None) -> str` and `demo.SAMPLES: list[Sample]`
- `app`: the Streamlit UI, which calls only the functions above
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ExtractResult:
    """Text extracted from an upload.

    `source` is one of "pdf", "docx", "image-vision", "image-ocr", "text",
    "sample". `error` is a formal BM message safe to show the user.
    """

    text: str = ""
    source: str = ""
    error: str | None = None


@dataclass
class PreparedDoc:
    """Masked and truncated document text ready for the model."""

    text: str
    masked_count: int = 0
    truncated: bool = False
    original_chars: int = 0


@dataclass
class SemakResult:
    """Parsed Semak output; `level` is one of `config.RISK_LEVELS`."""

    level: str
    flags: list[str] = field(default_factory=list)
    verify: str = ""
    sanitised: bool = False


@dataclass
class Answer:
    """A finished answer for one request; either `text` or `error` is set."""

    mode: str
    lang: str
    text: str = ""
    semak: SemakResult | None = None
    demo: bool = False
    error: str | None = None


@dataclass
class Sample:
    """A built-in sample document offered in the UI."""

    key: str
    title: str
    user_group: str
    text: str


class IlmuError(Exception):
    """An error talking to ILMU; `args[0]` is a formal BM message safe to show the user."""
