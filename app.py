"""Streamlit interface for Doc Explainer BM (tasks T3 and T5).

Every user-visible string lives in the UI dictionary below so both languages
stay in one place. The app calls only the functions fixed in
`specs/INTERFACES.md`: `pipeline.extract_text` / `pipeline.prepare`,
`ilmu.ask` and `demo.SAMPLES`, plus constants from `config`.
Document text, questions and answers are never printed, logged or written
anywhere; only `assets/style.css` is read, nothing is written to disk.
"""

from __future__ import annotations

import hashlib
import html
from pathlib import Path

import streamlit as st

from config import (
    ACCEPTED_EXTENSIONS,
    APP_NAME,
    DISCLAIMER,
    MAX_CHARS,
    MAX_FILE_MB,
    MIN_CHARS,
    MODE_LABELS,
    MODES,
    RISK_FALLBACK,
    RISK_LEVELS,
    SEMAK_FOOTER,
    TANYA_HISTORY_TURNS,
    get_settings,
)
import demo
import ilmu
import pipeline

# One icon per mode, always next to a word (never icon or colour alone).
MODE_ICONS = {
    "ringkaskan": "📝",
    "tanya": "💬",
    "terangkan": "📖",
    "semak": "🛡️",
}

# Semak levels are the canonical BM words; English values are accepted defensively.
_LEVELS = {level.lower(): level for level in RISK_LEVELS}
_LEVELS.update({"low": "Rendah", "medium": "Sederhana", "high": "Tinggi"})
_BADGE_CLASS = {
    "Rendah": "badge-rendah",
    "Sederhana": "badge-sederhana",
    "Tinggi": "badge-tinggi",
}

UI = {
    "bm": {
        "english": "English",
        "big_text": "A+",
        "tagline": "Fahami dokumen rasmi, bil, perjanjian dan nota dalam Bahasa Melayu yang mudah.",
        "demo_banner": "Mod demo: kunci API ILMU belum dipasang. Jawapan ialah contoh.",
        "step1": "Langkah 1 · Setuju",
        "consent": (
            "Saya faham: dokumen atau gambar dibaca oleh model AI ILMU "
            "(dihoskan di Malaysia). Nombor IC, akaun bank, telefon dan e-mel "
            "disembunyikan sebelum dokumen dianalisis. Dokumen tidak disimpan."
        ),
        "consent_hint": "Sila tanda kotak persetujuan di Langkah 1 untuk mula.",
        "step2": "Langkah 2 · Dokumen",
        "doc_hint": "Muat naik fail, ambil gambar, tampal teks atau pilih dokumen contoh dahulu.",
        "tab_upload": "Muat naik fail",
        "tab_camera": "Ambil gambar",
        "tab_paste": "Tampal teks",
        "tab_samples": "Cuba dokumen contoh",
        "uploader_label": f"Pilih fail PDF, Word atau gambar (had {MAX_FILE_MB} MB)",
        "camera_label": "Ambil gambar dokumen",
        "paste_label": "Tampal teks dokumen di sini",
        "paste_placeholder": "Contoh: tampal kandungan bil atau surat di sini...",
        "paste_button": "Gunakan teks ini",
        "paste_short": "Teks terlalu pendek untuk dianalisis. Sila tampal dokumen yang lengkap.",
        "sample_intro": "Pilih satu dokumen contoh untuk mencuba aplikasi ini:",
        "reading": "Membaca dokumen...",
        "doc_ready": "Dokumen sedia dianalisis.",
        "masked_count": "maklumat peribadi disembunyikan.",
        "truncated_warning": f"Dokumen ini panjang. Hanya bahagian awal ({MAX_CHARS:,} aksara) dianalisis.",
        "view_text": "Lihat teks yang dibaca",
        "step3": "Langkah 3 · Faham",
        "mode_desc": {
            "ringkaskan": "Ringkasan pendek dan mudah difahami.",
            "tanya": "Tanya apa-apa tentang dokumen ini.",
            "terangkan": "Penjelasan bahagian demi bahagian.",
            "semak": "Semak tanda penipuan dan risiko.",
        },
        "tanya_label": "Soalan anda",
        "tanya_placeholder": "Contoh: Apakah tarikh akhir pembayaran?",
        "tanya_button": "Tanya",
        "tanya_empty": "Sila tulis soalan anda dahulu.",
        "analyzing": "Sedang menganalisis... (biasanya 5-15 saat)",
        "retry": "Cuba lagi",
        "copy": "Salin jawapan",
        "semak_flags": "Tanda amaran",
        "semak_verify": "Cara sahkan",
        "semak_no_flags": "Tiada tanda amaran khusus dinyatakan.",
        "badge": {
            "Rendah": "ⓘ Risiko rendah",
            "Sederhana": "⚠ Risiko sederhana",
            "Tinggi": "⛔ Risiko tinggi",
        },
        "footer": "Dikuasakan oleh ILMU. Dokumen tidak disimpan.",
        "reset": "Mula semula",
    },
    "en": {
        "english": "English",
        "big_text": "A+",
        "tagline": "Understand official documents, bills, agreements and notes in plain language.",
        "demo_banner": "Demo mode: the ILMU API key is not set. The answers are examples.",
        "step1": "Step 1 · Consent",
        "consent": (
            "I understand: the document or photo is read by the ILMU AI model "
            "(hosted in Malaysia). IC numbers, bank accounts, phone numbers and "
            "e-mail are hidden before the document is analysed. The document is "
            "not stored."
        ),
        "consent_hint": "Please tick the consent box in Step 1 to begin.",
        "step2": "Step 2 · Document",
        "doc_hint": "Upload a file, take a photo, paste text or choose a sample document first.",
        "tab_upload": "Upload file",
        "tab_camera": "Take photo",
        "tab_paste": "Paste text",
        "tab_samples": "Try a sample document",
        "uploader_label": f"Choose a PDF, Word or image file (limit {MAX_FILE_MB} MB)",
        "camera_label": "Take a photo of the document",
        "paste_label": "Paste the document text here",
        "paste_placeholder": "Example: paste the contents of a bill or letter here...",
        "paste_button": "Use this text",
        "paste_short": "The text is too short to analyse. Please paste the complete document.",
        "sample_intro": "Choose a sample document to try the app:",
        "reading": "Reading the document...",
        "doc_ready": "The document is ready to analyse.",
        "masked_count": "personal details were hidden.",
        "truncated_warning": f"This document is long. Only the first part ({MAX_CHARS:,} characters) is analysed.",
        "view_text": "View the text that was read",
        "step3": "Step 3 · Understand",
        "mode_desc": {
            "ringkaskan": "A short summary in simple language.",
            "tanya": "Ask anything about this document.",
            "terangkan": "A section-by-section explanation.",
            "semak": "Check for scam signs and risks.",
        },
        "tanya_label": "Your question",
        "tanya_placeholder": "Example: What is the payment deadline?",
        "tanya_button": "Ask",
        "tanya_empty": "Please type your question first.",
        "analyzing": "Analysing... (usually 5-15 seconds)",
        "retry": "Try again",
        "copy": "Copy answer",
        "semak_flags": "Warning signs",
        "semak_verify": "How to verify",
        "semak_no_flags": "No specific warning signs were listed.",
        "badge": {
            "Rendah": "ⓘ Low risk",
            "Sederhana": "⚠ Medium risk",
            "Tinggi": "⛔ High risk",
        },
        "footer": "Powered by ILMU. Documents are not stored.",
        "reset": "Start over",
    },
}

_STYLE_SHEET = (Path(__file__).resolve().parent / "assets" / "style.css").read_text(
    encoding="utf-8"
)

# The A+ toggle raises body text to 22 px; card labels scale up in step.
_BIG_TEXT_CSS = """
<style>
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li {
  font-size: 22px !important;
  line-height: 1.6 !important;
}
.hint, .doc-info, .demo-banner, .warn-banner, .sample-intro,
.disclaimer, .semak-footer, .semak-label, .tanya-q {
  font-size: 1.15rem !important;
}
.st-key-mode_grid button p,
.st-key-sample_grid button p {
  font-size: 1.15rem !important;
}
.st-key-mode_grid button p::first-line,
.st-key-mode_grid button strong {
  font-size: 1.5rem !important;
}
.st-key-sample_grid button p::first-line,
.st-key-sample_grid button strong {
  font-size: 1.3rem !important;
}
</style>
"""

_RESET_STATE_KEYS = (
    "consent",
    "uploader",
    "camera",
    "paste_text",
    "tanya_input",
    "input_sig",
    "doc",
    "doc_source",
    "doc_hash",
    "answers",
    "tanya_history",
    "mode",
    "tanya_question",
)


# --- Document loading --------------------------------------------------------


def _clear_document() -> None:
    """Drop the current document, its answers and the Tanya conversation."""
    for key in ("doc", "doc_source", "doc_hash", "mode", "tanya_question"):
        st.session_state.pop(key, None)
    st.session_state["answers"] = {}
    st.session_state["tanya_history"] = []


def _store_document(prepared, source: str) -> None:
    """Keep only the PreparedDoc, a source label and a SHA-256 hash."""
    _clear_document()
    st.session_state["doc"] = prepared
    st.session_state["doc_source"] = source
    st.session_state["doc_hash"] = hashlib.sha256(
        prepared.text.encode("utf-8")
    ).hexdigest()


def _load_from_bytes(file_name: str, data: bytes, u: dict) -> None:
    signature = hashlib.sha256(data).hexdigest()
    if signature == st.session_state.get("input_sig"):
        return  # same upload as before; nothing new to read
    st.session_state["input_sig"] = signature
    with st.spinner(u["reading"]):
        extract = pipeline.extract_text(file_name, data)
        prepared = None if extract.error else pipeline.prepare(extract.text)
    if extract.error:
        _clear_document()
        st.error(extract.error)
        return
    _store_document(prepared, extract.source or "text")


def _load_from_text(raw_text: str, source: str, u: dict) -> None:
    text = (raw_text or "").strip()
    if len(text) < MIN_CHARS:
        _clear_document()
        st.error(u["paste_short"])
        return
    with st.spinner(u["reading"]):
        prepared = pipeline.prepare(text)
    _store_document(prepared, source)


def _show_loaded_doc(u: dict) -> None:
    doc = st.session_state.get("doc")
    if doc is None:
        return
    lines = [f"📄 {html.escape(u['doc_ready'])}"]
    if doc.masked_count > 0:
        lines.append(f"🛡️ {doc.masked_count} {html.escape(u['masked_count'])}")
    st.markdown(
        f'<div class="doc-info">{"<br>".join(lines)}</div>',
        unsafe_allow_html=True,
    )
    if doc.truncated:
        st.markdown(
            f'<div class="warn-banner">⚠️ {html.escape(u["truncated_warning"])}</div>',
            unsafe_allow_html=True,
        )
    with st.expander(u["view_text"]):
        st.text(doc.text)


# --- Step headings --------------------------------------------------------


def _step_header(text: str, number: int, current: bool) -> None:
    """Step heading: a 32 px number circle (saffron for the current step,
    teal tint otherwise) next to the bold step title."""
    circle = "step-circle step-circle-current" if current else "step-circle"
    st.markdown(
        f'<div class="step-header">'
        f'<span class="{circle}">{number}</span>'
        f'<p class="step-title">{html.escape(text)}</p>'
        f'</div>',
        unsafe_allow_html=True,
    )


def _current_step() -> int:
    """The first step not yet completed (0 once all three are done)."""
    if not st.session_state.get("consent"):
        return 1
    if st.session_state.get("doc") is None:
        return 2
    if not st.session_state.get("answers"):
        return 3
    return 0


def _render_document_step(u: dict, current: int) -> None:
    _step_header(u["step2"], 2, current == 2)
    tab_upload, tab_camera, tab_paste, tab_samples = st.tabs(
        [u["tab_upload"], u["tab_camera"], u["tab_paste"], u["tab_samples"]]
    )

    with tab_upload:
        uploaded = st.file_uploader(
            u["uploader_label"], type=ACCEPTED_EXTENSIONS, key="uploader"
        )
        if uploaded is not None:
            _load_from_bytes(uploaded.name, uploaded.getvalue(), u)

    with tab_camera:
        photo = st.camera_input(u["camera_label"], key="camera")
        if photo is not None:
            _load_from_bytes(photo.name or "camera.jpg", photo.getvalue(), u)

    with tab_paste:
        pasted = st.text_area(
            u["paste_label"],
            height=240,
            key="paste_text",
            placeholder=u["paste_placeholder"],
        )
        if st.button(u["paste_button"], key="paste_button", type="primary", width="stretch"):
            _load_from_text(pasted or "", "text", u)

    with tab_samples:
        st.markdown(
            f'<p class="sample-intro">{html.escape(u["sample_intro"])}</p>',
            unsafe_allow_html=True,
        )
        # Two-column card grid: bold title, user group on a second line.
        with st.container(key="sample_grid"):
            for index, sample in enumerate(demo.SAMPLES):
                label = f"**{sample.title}**"
                if sample.user_group:
                    label += f"  \n{sample.user_group}"
                if st.button(label, key=f"sample_{index}", width="stretch"):
                    _load_from_text(sample.text, "sample", u)

    _show_loaded_doc(u)


# --- Asking and showing answers ----------------------------------------------


def _get_answer(u: dict, lang: str, mode: str, question: str | None):
    """Return the cached answer for (document, mode, language, question)."""
    if "answers" not in st.session_state:
        st.session_state["answers"] = {}
    answers = st.session_state["answers"]
    cache_key = (st.session_state.get("doc_hash"), mode, lang, question or "")
    if cache_key not in answers:
        history = None
        if mode == "tanya":
            if "tanya_history" not in st.session_state:
                st.session_state["tanya_history"] = []
            history = list(st.session_state["tanya_history"])
        with st.spinner(u["analyzing"]):
            answers[cache_key] = ilmu.ask(
                st.session_state["doc"].text,
                mode,
                lang,
                question=question,
                history=history,
            )
    return answers[cache_key]


def _render_semak(u: dict, lang: str, answer) -> None:
    semak = answer.semak
    level = _LEVELS.get(str(semak.level).strip().lower(), RISK_FALLBACK)
    st.markdown(
        f'<div class="badge {_BADGE_CLASS[level]}">{html.escape(u["badge"][level])}</div>',
        unsafe_allow_html=True,
    )
    if not semak.flags and not semak.verify:
        # The model ignored the Semak format: the raw answer text still has
        # to appear under the badge so the user always sees an answer.
        st.markdown(answer.text)
    else:
        st.markdown(
            f'<p class="semak-label">{html.escape(u["semak_flags"])}</p>',
            unsafe_allow_html=True,
        )
        if semak.flags:
            st.markdown("\n".join(f"- {flag}" for flag in semak.flags))
        else:
            st.markdown(
                f'<p class="semak-none">{html.escape(u["semak_no_flags"])}</p>',
                unsafe_allow_html=True,
            )
        if semak.verify:
            st.markdown(
                f'<p class="semak-label">{html.escape(u["semak_verify"])}</p>',
                unsafe_allow_html=True,
            )
            st.markdown(semak.verify)
    st.markdown(
        f'<div class="semak-footer">🛡️ {html.escape(SEMAK_FOOTER[lang])}</div>',
        unsafe_allow_html=True,
    )


def _render_answer(u: dict, lang: str, mode: str, question: str | None, answer) -> None:
    if answer.error is not None:
        st.error(answer.error)
        # Tanya can show several errored questions at once; the retry key
        # must differ per question or Streamlit raises a duplicate ID error.
        question_tag = hashlib.sha256((question or "").encode("utf-8")).hexdigest()[:10]
        if st.button(u["retry"], key=f"retry_{mode}_{question_tag}", type="primary"):
            cache_key = (st.session_state.get("doc_hash"), mode, lang, question or "")
            st.session_state.get("answers", {}).pop(cache_key, None)
            st.rerun()
        return

    with st.container(border=True):
        if mode == "semak" and answer.semak is not None:
            _render_semak(u, lang, answer)
        else:
            st.markdown(answer.text)
        st.markdown(
            f'<div class="disclaimer">{html.escape(DISCLAIMER[lang])}</div>',
            unsafe_allow_html=True,
        )
        with st.expander(f"📋 {u['copy']}"):
            st.code(answer.text, language=None, wrap_lines=True)


def _render_tanya(u: dict, lang: str) -> None:
    question = st.text_input(
        u["tanya_label"], key="tanya_input", placeholder=u["tanya_placeholder"]
    )
    if st.button(
        f"💬 {u['tanya_button']}", key="tanya_submit", type="primary", width="stretch"
    ):
        text = (question or "").strip()
        if not text:
            st.error(u["tanya_empty"])
        else:
            st.session_state["tanya_question"] = text

    if "tanya_history" not in st.session_state:
        st.session_state["tanya_history"] = []
    history = st.session_state["tanya_history"]

    for asked, _reply in history:
        st.markdown(
            f'<div class="tanya-q">💬 {html.escape(asked)}</div>', unsafe_allow_html=True
        )
        _render_answer(u, lang, "tanya", asked, _get_answer(u, lang, "tanya", asked))

    current = st.session_state.get("tanya_question")
    if current and all(asked != current for asked, _reply in history):
        answer = _get_answer(u, lang, "tanya", current)
        st.markdown(
            f'<div class="tanya-q">💬 {html.escape(current)}</div>',
            unsafe_allow_html=True,
        )
        _render_answer(u, lang, "tanya", current, answer)
        if answer.error is None:
            history.append((current, answer.text))
            if len(history) > TANYA_HISTORY_TURNS:
                del history[:-TANYA_HISTORY_TURNS]


def _select_mode(mode: str) -> None:
    """on_click callback: set the mode before the rerun redraws the grid."""
    st.session_state["mode"] = mode


def _render_modes_step(u: dict, lang: str, current: int) -> None:
    _step_header(u["step3"], 3, current == 3)
    doc = st.session_state.get("doc")
    if doc is None:
        st.markdown(
            f'<div class="hint">📄 {html.escape(u["doc_hint"])}</div>',
            unsafe_allow_html=True,
        )
    # One card per mode: icon, bold label and description inside the button
    # label; the selected mode is the only primary (saffron) card. on_click
    # runs before this rerun draws the cards, so the clicked one is saffron
    # immediately; setting the mode in an if-body would lag one run behind.
    selected = st.session_state.get("mode")
    with st.container(key="mode_grid"):
        for mode in MODES:
            label = (
                f"{MODE_ICONS[mode]} **{MODE_LABELS[lang][mode]}**  \n"
                f"{u['mode_desc'][mode]}"
            )
            st.button(
                label,
                key=f"mode_{mode}",
                type="primary" if mode == selected else "secondary",
                disabled=doc is None,
                width="stretch",
                on_click=_select_mode,
                args=(mode,),
            )
    if doc is None:
        return

    mode = st.session_state.get("mode")
    if mode == "tanya":
        _render_tanya(u, lang)
    elif mode:
        _render_answer(u, lang, mode, None, _get_answer(u, lang, mode, None))


# --- Page --------------------------------------------------------------------


st.set_page_config(page_title=APP_NAME, page_icon="📄", layout="centered")

st.markdown(f"<style>\n{_STYLE_SHEET}\n</style>", unsafe_allow_html=True)

# "Mula semula": clear document-related state before any widget is created.
if st.session_state.pop("_reset_requested", False):
    for key in _RESET_STATE_KEYS:
        st.session_state.pop(key, None)

lang = "en" if st.session_state.get("lang_en") else "bm"
u = UI[lang]

st.markdown(
    f'<div class="app-header">'
    f'<p class="app-name">📄 {html.escape(APP_NAME)}</p>'
    f'<p class="app-tagline">{html.escape(u["tagline"])}</p>'
    f"</div>",
    unsafe_allow_html=True,
)

# English and A+ toggles: one row, right-aligned, directly under the header.
# The horizontal container keeps each toggle at its natural width, so the
# row stays on one line even at 390 px.
with st.container(
    key="header_tools", horizontal=True, horizontal_alignment="right"
):
    st.toggle(u["english"], key="lang_en")
    st.toggle(u["big_text"], key="big_text")

if st.session_state.get("big_text"):
    st.markdown(_BIG_TEXT_CSS, unsafe_allow_html=True)

if get_settings().demo:
    st.markdown(
        f'<div class="demo-banner">ℹ️ {html.escape(u["demo_banner"])}</div>',
        unsafe_allow_html=True,
    )

current = _current_step()
_step_header(u["step1"], 1, current == 1)
with st.container(key="consent_card"):
    consent = st.checkbox(u["consent"], key="consent")

if not consent:
    st.markdown(
        f'<div class="hint">🔒 {html.escape(u["consent_hint"])}</div>',
        unsafe_allow_html=True,
    )
else:
    _render_document_step(u, current)
    _render_modes_step(u, lang, current)

st.markdown(
    f'<div class="app-footer">{html.escape(u["footer"])}</div>',
    unsafe_allow_html=True,
)
with st.container(key="footer_reset"):
    if st.button(f"🔄 {u['reset']}", key="reset", width="content"):
        st.session_state["_reset_requested"] = True
        st.rerun()
