# Fix order T1-fix-1 (ILMUcode)

Your T1 files are written. The lead ran the tests: 45 passed, 1 failed.

## Failure
`tests/test_pipeline.py::test_corrupt_docx`: `extract_text("rosak.docx", b"ini bukan fail docx")` returns `Teks dalam dokumen terlalu sedikit untuk dianalisis.` but must return `Fail tidak dapat dibuka. Sila pastikan fail tidak rosak.`

Cause: MarkItDown does not raise on a corrupt DOCX; it returns empty text, so the code falls through to the "too little text" check.

## Fix
In `pipeline.py`, before extracting a DOCX, check that the bytes are a valid ZIP (`zipfile.is_zipfile(io.BytesIO(data))`, and the archive contains `word/document.xml`). If not, return the corrupt-file error. Apply the same idea to PDF: if PyMuPDF raises on open, return the corrupt-file error.

## Rules
- Edit only `pipeline.py` (and `tests/test_pipeline.py` only if you add a test for the PDF case).
- Do not touch `.venv/`, do not run git, do not delete files, do not install packages.
- Finish with a short report: what changed.
