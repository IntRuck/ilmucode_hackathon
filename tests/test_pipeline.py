"""In-memory tests for pipeline.extract_text and pipeline.prepare."""

import io
import sys
import types

import pytesseract

from config import MAX_FILE_BYTES, MAX_CHARS
from pipeline import extract_text, prepare


def _png_bytes(colour="white"):
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (40, 30), colour).save(buffer, format="PNG")
    return buffer.getvalue()


def _stub_ilmu(monkeypatch, transcribe):
    # Stands in for ilmu.py (T2) in pipeline's deferred "import ilmu",
    # and overrides the real module if it already exists.
    module = types.ModuleType("ilmu")
    module.transcribe_image = transcribe
    monkeypatch.setitem(sys.modules, "ilmu", module)


def test_rejects_oversize_file():
    result = extract_text("besar.pdf", b"x" * (MAX_FILE_BYTES + 1))
    assert result.error == "Fail melebihi had 10 MB. Sila muat naik fail yang lebih kecil."
    assert result.text == ""


def test_rejects_unsupported_extension():
    result = extract_text("nota.txt", b"teks biasa")
    assert result.error is not None
    for label in ("PDF", "DOCX", "PNG", "JPG", "JPEG"):
        assert label in result.error


def test_pdf_text():
    import pymupdf

    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "Nota bayaran bil elektrik kediaman.")
    page.insert_text((72, 100), "Sila jelaskan sebelum tarikh akhir.")
    data = document.tobytes()
    document.close()

    result = extract_text("bil.pdf", data)
    assert result.error is None
    assert result.source == "pdf"
    assert "elektrik" in result.text
    assert "jelaskan" in result.text


def test_docx_text():
    import docx

    document = docx.Document()
    document.add_paragraph("Surat tawaran pekerjaan dengan terma yang jelas.")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Jawatan"
    table.cell(0, 1).text = "Pembantu Am"
    buffer = io.BytesIO()
    document.save(buffer)

    result = extract_text("tawaran.docx", buffer.getvalue())
    assert result.error is None
    assert result.source == "docx"
    assert "tawaran" in result.text
    assert "Pembantu Am" in result.text


def test_corrupt_pdf():
    # Uppercase extension: still accepted, so the failure is "corrupt",
    # not "unsupported format".
    result = extract_text("ROSAK.PDF", b"ini bukan fail pdf")
    assert result.error == "Fail tidak dapat dibuka. Sila pastikan fail tidak rosak."


def test_corrupt_docx():
    result = extract_text("rosak.docx", b"ini bukan fail docx")
    assert result.error == "Fail tidak dapat dibuka. Sila pastikan fail tidak rosak."


def test_corrupt_image():
    result = extract_text("rosak.png", b"ini bukan gambar")
    assert result.error == "Fail tidak dapat dibuka. Sila pastikan fail tidak rosak."


def test_image_vision(monkeypatch):
    seen = []

    def fake_transcribe(image_bytes, mime):
        seen.append((mime, image_bytes[:2]))
        return "Slip gaji bulan Oktober dengan senarai potongan."

    _stub_ilmu(monkeypatch, fake_transcribe)

    result = extract_text("slip.png", _png_bytes())
    assert result.error is None
    assert result.source == "image-vision"
    assert "Slip gaji" in result.text
    assert seen == [("image/jpeg", b"\xff\xd8")]


def test_image_ocr_fallback(monkeypatch):
    _stub_ilmu(monkeypatch, lambda image_bytes, mime: None)
    langs = []

    def fake_ocr(image, lang=None):
        langs.append(lang)
        return "Resit pembelian barang di kedai runcit."

    monkeypatch.setattr(pytesseract, "image_to_string", fake_ocr)

    result = extract_text("resit.jpg", _png_bytes())
    assert result.error is None
    assert result.source == "image-ocr"
    assert "Resit pembelian" in result.text
    assert langs == ["msa+eng"]


def test_image_vision_and_ocr_both_fail(monkeypatch):
    _stub_ilmu(monkeypatch, lambda image_bytes, mime: None)

    def broken_ocr(image, lang=None):
        raise RuntimeError("tesseract tiada")

    monkeypatch.setattr(pytesseract, "image_to_string", broken_ocr)

    result = extract_text("gambar.png", _png_bytes("black"))
    assert result.error == (
        "Gambar tidak dapat dibaca. Sila cuba gambar yang lebih terang, "
        "muat naik PDF, atau tampal teks dokumen."
    )
    assert result.text == ""
    assert result.source == ""


def test_prepare_masks_and_counts():
    raw = "No. KP pemohon 900101-14-5678 untuk rujukan fail ini."
    prepared = prepare(raw)
    assert prepared.masked_count == 1
    assert "[IC DISEMBUNYIKAN]" in prepared.text
    assert "900101" not in prepared.text
    assert prepared.truncated is False
    assert prepared.original_chars == len(prepared.text)


def test_prepare_truncates_at_max_chars():
    raw = "a" * (MAX_CHARS + 500)
    prepared = prepare(raw)
    assert prepared.truncated is True
    assert len(prepared.text) == MAX_CHARS
    assert prepared.original_chars == MAX_CHARS + 500
    assert prepared.masked_count == 0


def test_prepare_collapses_blank_lines():
    prepared = prepare("Muka surat satu.\n\n\n\n\nMuka surat dua.\n")
    assert prepared.text == "Muka surat satu.\n\nMuka surat dua."
