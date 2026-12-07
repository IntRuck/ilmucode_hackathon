"""Tests for prompts.build_messages and the system blocks."""

import config
import prompts
from prompts import LANGUAGE_BLOCKS, MODE_BLOCKS, SYSTEM_BLOCKS, build_messages

DOC = (
    "NOTIS PEMOTONGAN BEKALAN ELEKTRIK. Akaun 1234567 tertunggak RM380.50. "
    "Bayar sebelum 12 Disember 2026 atau bekalan akan diputuskan."
)
MODES = ("ringkaskan", "tanya", "terangkan", "semak")


def test_message_shapes():
    for mode in MODES:
        messages = build_messages(DOC, mode, "bm")
        assert messages[0]["role"] == "system"
        assert messages[-1]["role"] == "user"
        for message in messages:
            assert set(message) == {"role", "content"}
            assert isinstance(message["content"], str)


def test_shared_blocks_present_in_every_mode():
    for mode in MODES:
        system = build_messages(DOC, mode, "bm")[0]["content"]
        for block in SYSTEM_BLOCKS.values():
            assert block in system
        assert MODE_BLOCKS[mode] in system
        assert LANGUAGE_BLOCKS["bm"] in system


def test_blocks_in_required_order():
    system = build_messages(DOC, "semak", "bm")[0]["content"]
    positions = [system.index(block) for block in SYSTEM_BLOCKS.values()]
    assert positions == sorted(positions)
    assert system.index(MODE_BLOCKS["semak"]) > positions[-1]
    assert system.index(LANGUAGE_BLOCKS["bm"]) > system.index(MODE_BLOCKS["semak"])


def test_document_fence():
    for mode in MODES:
        content = build_messages(DOC, mode, "bm")[-1]["content"]
        assert content.startswith(f"<dokumen>\n{DOC}\n</dokumen>")


def test_task_line_follows_fence():
    question = "Apakah dokumen ini?"
    for mode in MODES:
        content = build_messages(DOC, mode, "bm", question=question)[-1]["content"]
        fence = f"<dokumen>\n{DOC}\n</dokumen>"
        if mode == "tanya":
            task = prompts.TASK_LINES["tanya"].format(question=question)
        else:
            task = prompts.TASK_LINES[mode]
        assert content == f"{fence}\n\n{task}"


def test_tanya_question_line():
    content = build_messages(DOC, "tanya", "bm", question="Berapa jumlah tertunggak?")[-1]["content"]
    assert content.endswith("Soalan: Berapa jumlah tertunggak?")


def test_history_limited_to_three_pairs_and_ordered():
    history = [(f"Soalan lama {i}", f"Jawapan lama {i}") for i in range(1, 6)]
    messages = build_messages(DOC, "tanya", "bm", question="Soalan baru", history=history)
    pairs = messages[1:-1]
    assert len(pairs) == 2 * config.TANYA_HISTORY_TURNS
    assert [m["role"] for m in pairs] == ["user", "assistant"] * config.TANYA_HISTORY_TURNS
    assert pairs[0]["content"] == "Soalan: Soalan lama 3"
    assert pairs[1]["content"] == "Jawapan lama 3"
    assert pairs[2]["content"] == "Soalan: Soalan lama 4"
    assert pairs[3]["content"] == "Jawapan lama 4"
    assert pairs[4]["content"] == "Soalan: Soalan lama 5"
    assert pairs[5]["content"] == "Jawapan lama 5"


def test_history_ignored_outside_tanya():
    messages = build_messages(DOC, "ringkaskan", "bm", history=[("q", "a")])
    assert len(messages) == 2


def test_no_history_gives_two_messages():
    messages = build_messages(DOC, "tanya", "bm", question="Apa ini?")
    assert len(messages) == 2


def test_lang_en_switches_labels():
    for mode in MODES:
        system = build_messages(DOC, mode, "en")[0]["content"]
        assert LANGUAGE_BLOCKS["en"] in system
        assert LANGUAGE_BLOCKS["bm"] not in system
    system = build_messages(DOC, "ringkaskan", "en")[0]["content"]
    for label in (
        "**Document:**",
        "**Deadline / Amount / Action**",
        "**Quote:**",
        "This information is not in the document.",
        "RISK: Low|Medium|High",
        "Warning signs:",
        "How to verify:",
    ):
        assert label in system


def test_mode_blocks_keep_bm_labels_in_en():
    system = build_messages(DOC, "semak", "en")[0]["content"]
    assert "RISIKO: Tinggi" in system
    assert "Tanda amaran:" in system
    assert "Cara sahkan:" in system


def test_mode_formats_mention_required_labels():
    cases = {
        "ringkaskan": ("**Dokumen:**", "**Tarikh akhir / Jumlah / Tindakan**", "Tiada dinyatakan"),
        "tanya": ("**Petikan:**", "Maklumat ini tiada dalam dokumen."),
        "terangkan": ("###",),
        "semak": ("RISIKO: Rendah", "RISIKO: Sederhana", "RISIKO: Tinggi", "Tanda amaran:", "Cara sahkan:"),
    }
    for mode, labels in cases.items():
        system = build_messages(DOC, mode, "bm")[0]["content"]
        for label in labels:
            assert label in system


def test_unknown_mode_rejected():
    try:
        build_messages(DOC, "mod-tak-sah", "bm")
    except ValueError:
        pass
    else:
        raise AssertionError("nilai diharapkan: ValueError bagi mod tidak dikenali")
