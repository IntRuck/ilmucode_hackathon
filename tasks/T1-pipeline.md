# Task T1: Pipeline and masking (ILMUcode)

You are ILMUcode, writing code for the team. The team lead has written the specification; you write the code.

## Read first
- `specs/INTERFACES.md` (binding: names, fields, signatures)
- `ARCHITECTURE.md` (context and rules)
- `config.py`, `contracts.py` (already written in T0; import from them, do not edit them)

## Write exactly these files
1. `masking.py`: `mask(text: str) -> tuple[str, int]` returns the masked text and the number of items masked.
   - Order: IC, then e-mail, then mobile number, then bank/card number.
   - IC: `\d{6}-\d{2}-\d{4}`, `\d{12}`, and OCR variants with stray spaces around the dashes (`900101 - 14 - 5678`). Replace with `[IC DISEMBUNYIKAN]`.
   - E-mail: replace with `[EMEL DISEMBUNYIKAN]`.
   - Mobile: `01x` and `+601x` / `601x`, with or without dashes and spaces (`012-345 6789`, `+60 12-3456789`, `0123456789`). Replace with `[TELEFON DISEMBUNYIKAN]`.
   - Bank or card number: 10 to 19 digits written as one run, or in groups of 4 separated by spaces or dashes (`1234 5678 9012 3456`). Replace with `[AKAUN DISEMBUNYIKAN]`.
   - Keep unchanged: hotlines starting 1300 or 1800 (`1300-88-1234`, `1800 22 1234`), landlines (`03-2345 6789`, `04-123 4567`), `997`, RM amounts (`RM 1,234.56`, `RM1234`), dates (`12/12/2026`, `2026-12-08`, `8 Dis 2026`), reference numbers that contain letters (`INV-2026-00123`, `TNB/2026/123`).
2. `pipeline.py`:
   - `extract_text(file_name: str, data: bytes) -> ExtractResult`. Never raises: every failure becomes `ExtractResult(error="<formal BM message>")`.
     - Size over `MAX_FILE_BYTES`: error `Fail melebihi had 10 MB. Sila muat naik fail yang lebih kecil.`
     - Extension not in `ACCEPTED_EXTENSIONS` (case-insensitive): error naming the accepted types.
     - PDF: PyMuPDF (`import pymupdf`), text of every page joined with blank lines, `source="pdf"`. If the text is shorter than `MIN_CHARS` (scanned PDF), render the first 3 pages to PNG (150 dpi) and pass each through the image path below; join the results, `source="image-vision"` or `"image-ocr"`.
     - DOCX: MarkItDown first (`from markitdown import MarkItDown`), on any exception fall back to python-docx (paragraphs and table cells), `source="docx"`.
     - PNG/JPG/JPEG: Pillow; apply EXIF rotation (`ImageOps.exif_transpose`); convert to RGB; resize so the longer side is at most `IMAGE_MAX_SIDE_PX`; encode as JPEG quality 85. Then call `ilmu.transcribe_image(jpeg_bytes, "image/jpeg")` (import `ilmu` **inside the function**, because T2 writes `ilmu.py` in parallel). If it returns text, `source="image-vision"`. If it returns `None`, try Tesseract via `pytesseract` with `lang="msa+eng"` (catch every exception, including Tesseract not installed), `source="image-ocr"`. If both fail: error `Gambar tidak dapat dibaca. Sila cuba gambar yang lebih terang, muat naik PDF, atau tampal teks dokumen.`
     - Corrupt file: error `Fail tidak dapat dibuka. Sila pastikan fail tidak rosak.`
     - If the final text is shorter than `MIN_CHARS`: error `Teks dalam dokumen terlalu sedikit untuk dianalisis.`
   - `prepare(raw_text: str) -> PreparedDoc`: collapse runs of 3+ newlines to 2 and strip; `mask()`; `original_chars` = length after masking; cut at `MAX_CHARS` and set `truncated`.
3. `packages.txt` (apt packages for Streamlit Community Cloud), one per line: `tesseract-ocr`, `tesseract-ocr-msa`, `tesseract-ocr-eng`.
4. `tests/test_masking.py`: every "replace" and every "keep" example above as a parametrised test, plus the count, plus a mixed paragraph.
5. `tests/test_pipeline.py`: oversize file; wrong extension; a PDF built in the test with PyMuPDF; a DOCX built in the test with python-docx; an image path with `ilmu.transcribe_image` monkeypatched to return text (create a fake `ilmu` module in `sys.modules` if `ilmu.py` does not exist yet); the image path when both vision and Tesseract fail; `prepare` truncation and masking. Use only in-memory data (no files outside `tests/`).

## Rules
- Python 3.12. Use only packages already in `.venv` (pymupdf, markitdown, python-docx, pillow, pytesseract, pytest).
- Never print or log document text. Log only error types.
- Do not create or edit any other file. Do not touch, read or search `.venv/`.
- Do not run git, do not delete files, do not install packages.
- Run: `.venv\Scripts\python -m pytest -q tests/test_masking.py tests/test_pipeline.py` and make them pass.
- Finish with a short report: files written, test result, any request for the lead.
