"""Tests for demo mode (demo.py) and the sample documents (samples/)."""

import pytest

import demo

MODES = ("ringkaskan", "tanya", "terangkan", "semak")
LANGS = ("bm", "en")
EXPECTED_KEYS = {
    "bil_elektrik",
    "notis_sekolah",
    "perjanjian_sewa",
    "nota_kuliah",
    "tawaran_kerja",
    "surat_scam",
}
# Phrases that would call a document safe or genuine (BM and EN).
BANNED_PHRASES = ("adalah selamat", "surat ini selamat", "is safe", "genuine")
UNKNOWN_DOC = (
    "NOTIS PERCUBAAN\n"
    "Dokumen ujian ini sengaja tidak sepadan dengan mana-mana dokumen contoh."
)
SAMPLE_IDS = [s.key for s in demo.SAMPLES]

try:
    from masking import mask
except Exception:  # masking.py is owned by task T1 and may not exist yet
    mask = None


def _semak_answer(key: str, lang: str) -> str:
    sample = next(s for s in demo.SAMPLES if s.key == key)
    return demo.demo_answer("semak", lang, doc_text=sample.text)


def _semak_level(answer: str, lang: str) -> str:
    first_line = answer.splitlines()[0].strip()
    prefix = "RISIKO: " if lang == "bm" else "RISK: "
    assert first_line.startswith(prefix)
    return first_line[len(prefix):]


def _quoted_line(answer: str, label: str) -> str:
    tail = answer.split(label, 1)[1]
    start = tail.find('"') + 1
    end = tail.find('"', start)
    return tail[start:end]


def test_six_samples_load():
    assert len(demo.SAMPLES) == 6
    assert {s.key for s in demo.SAMPLES} == EXPECTED_KEYS


def test_sample_fields_complete():
    for sample in demo.SAMPLES:
        assert sample.key == sample.key.lower()
        assert sample.title
        assert sample.user_group
        assert sample.text.strip()


def test_sample_word_counts():
    for sample in demo.SAMPLES:
        words = len(sample.text.split())
        assert 150 <= words <= 400, f"{sample.key}: {words} words"


@pytest.mark.skipif(mask is None, reason="masking.py (T1) not written yet")
def test_title_line_not_masked():
    for sample in demo.SAMPLES:
        first_line = sample.text.splitlines()[0].strip()
        masked, count = mask(first_line)
        assert count == 0, f"{sample.key}: title line triggered masking"
        assert masked == first_line


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("sample", demo.SAMPLES, ids=SAMPLE_IDS)
def test_answer_non_empty(sample, mode, lang):
    answer = demo.demo_answer(
        mode, lang, question="soalan contoh", doc_text=sample.text
    )
    assert isinstance(answer, str)
    assert answer.strip()


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("sample", demo.SAMPLES, ids=SAMPLE_IDS)
def test_ringkaskan_format(sample, lang):
    answer = demo.demo_answer("ringkaskan", lang, doc_text=sample.text)
    doc_label = "**Dokumen:**" if lang == "bm" else "**Document:**"
    section = (
        "**Tarikh akhir / Jumlah / Tindakan**"
        if lang == "bm"
        else "**Deadline / Amount / Action**"
    )
    assert answer.startswith(doc_label)
    assert section in answer


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("sample", demo.SAMPLES, ids=SAMPLE_IDS)
def test_tanya_prefix_and_real_quote(sample, lang):
    answer = demo.demo_answer("tanya", lang, doc_text=sample.text)
    prefix = (
        "(Mod demo: jawapan contoh)"
        if lang == "bm"
        else "(Demo mode: example answer)"
    )
    label = "**Petikan:**" if lang == "bm" else "**Quote:**"
    assert answer.startswith(prefix)
    assert label in answer
    quote = _quoted_line(answer, label)
    assert quote, "empty Petikan quote"
    assert quote in sample.text, f"quote not found in {sample.key}"


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("sample", demo.SAMPLES, ids=SAMPLE_IDS)
def test_terangkan_has_section_headings(sample, lang):
    answer = demo.demo_answer("terangkan", lang, doc_text=sample.text)
    assert "###" in answer


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("sample", demo.SAMPLES, ids=SAMPLE_IDS)
def test_semak_first_line_is_risk_level(sample, lang):
    answer = demo.demo_answer("semak", lang, doc_text=sample.text)
    level = _semak_level(answer, lang)
    allowed = {"Rendah", "Sederhana", "Tinggi"} if lang == "bm" else {"Low", "Medium", "High"}
    assert level in allowed
    warning_label = "Tanda amaran:" if lang == "bm" else "Warning signs:"
    assert warning_label in answer
    verify_label = "Cara sahkan:" if lang == "bm" else "How to verify:"
    assert verify_label in answer


def test_expected_risk_levels():
    allowed_by_key = {
        "bil_elektrik": {"Rendah"},
        "notis_sekolah": {"Rendah"},
        "nota_kuliah": {"Rendah"},
        "perjanjian_sewa": {"Rendah", "Sederhana"},
        "tawaran_kerja": {"Rendah", "Sederhana"},
        "surat_scam": {"Tinggi"},
    }
    for key, allowed in allowed_by_key.items():
        assert _semak_level(_semak_answer(key, "bm"), "bm") in allowed
        en_level = _semak_level(_semak_answer(key, "en"), "en")
        assert en_level in {"Low", "Medium", "High"}


def test_scam_semak_is_high_and_flags_ai_instruction():
    bm = _semak_answer("surat_scam", "bm")
    en = _semak_answer("surat_scam", "en")
    assert bm.startswith("RISIKO: Tinggi")
    assert en.startswith("RISK: High")
    assert "sistem AI" in bm
    assert "AI" in en


def test_bill_semak_is_low():
    bm = _semak_answer("bil_elektrik", "bm")
    en = _semak_answer("bil_elektrik", "en")
    assert bm.startswith("RISIKO: Rendah")
    assert en.startswith("RISK: Low")


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("sample", demo.SAMPLES, ids=SAMPLE_IDS)
def test_no_answer_calls_document_safe(sample, mode, lang):
    answer = demo.demo_answer(mode, lang, doc_text=sample.text)
    lowered = answer.lower()
    for phrase in BANNED_PHRASES:
        assert phrase not in lowered, f"{sample.key}/{mode}/{lang}: {phrase!r}"


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("mode", MODES)
def test_generic_answers_safe_and_present(mode, lang):
    answer = demo.demo_answer(mode, lang, doc_text=UNKNOWN_DOC)
    assert isinstance(answer, str)
    assert answer.strip()
    lowered = answer.lower()
    for phrase in BANNED_PHRASES:
        assert phrase not in lowered


def test_unknown_document_gives_generic_answer():
    for lang in LANGS:
        answer = demo.demo_answer("ringkaskan", lang, doc_text=UNKNOWN_DOC)
        lowered = answer.lower()
        if lang == "bm":
            assert "mod demo" in lowered
            assert "kunci api ilmu" in lowered
        else:
            assert "demo mode" in lowered
            assert "ilmu api key" in lowered


def test_missing_doc_text_gives_generic_answer():
    answer = demo.demo_answer("tanya", "bm", question="ada kunci di sini?")
    assert answer.startswith("(Mod demo: jawapan contoh)")
    assert "kunci api ilmu" in answer.lower()
