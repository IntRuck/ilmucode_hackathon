"""Upload-to-text pipeline: extraction, masking and truncation."""

import io
import logging
import re
import zipfile

from config import (
    ACCEPTED_EXTENSIONS,
    IMAGE_MAX_SIDE_PX,
    MAX_CHARS,
    MAX_FILE_BYTES,
    MAX_FILE_MB,
    MIN_CHARS,
)
from contracts import ExtractResult, PreparedDoc
from masking import mask

logger = logging.getLogger(__name__)

_SIZE_ERROR = f"Fail melebihi had {MAX_FILE_MB} MB. Sila muat naik fail yang lebih kecil."
_EXTENSION_ERROR = (
    "Format fail tidak disokong. Sila muat naik fail "
    + ", ".join(ext.upper() for ext in ACCEPTED_EXTENSIONS[:-1])
    + f" atau {ACCEPTED_EXTENSIONS[-1].upper()}."
)
_CORRUPT_ERROR = "Fail tidak dapat dibuka. Sila pastikan fail tidak rosak."
_IMAGE_ERROR = (
    "Gambar tidak dapat dibaca. Sila cuba gambar yang lebih terang, "
    "muat naik PDF, atau tampal teks dokumen."
)
_TOO_SHORT_ERROR = "Teks dalam dokumen terlalu sedikit untuk dianalisis."

_MULTIPLE_NEWLINES = re.compile(r"\n{3,}")


def extract_text(file_name: str, data: bytes) -> ExtractResult:
    """Extract text from an uploaded file. Never raises."""
    if len(data) > MAX_FILE_BYTES:
        return ExtractResult(error=_SIZE_ERROR)
    extension = _extension_of(file_name)
    if extension not in ACCEPTED_EXTENSIONS:
        return ExtractResult(error=_EXTENSION_ERROR)
    try:
        result = _extract(extension, data)
    except Exception as exc:
        logger.warning("extract_text failed: %s", type(exc).__name__)
        return ExtractResult(error=_CORRUPT_ERROR)
    if result.error is None and len(result.text.strip()) < MIN_CHARS:
        return ExtractResult(error=_TOO_SHORT_ERROR)
    return result


def prepare(raw_text: str) -> PreparedDoc:
    """Normalise, mask and truncate text before it is sent to the model."""
    text = _MULTIPLE_NEWLINES.sub("\n\n", raw_text).strip()
    text, masked_count = mask(text)
    original_chars = len(text)
    truncated = original_chars > MAX_CHARS
    if truncated:
        text = text[:MAX_CHARS]
    return PreparedDoc(
        text=text,
        masked_count=masked_count,
        truncated=truncated,
        original_chars=original_chars,
    )


def _extension_of(file_name: str) -> str:
    if "." not in file_name:
        return ""
    return file_name.rsplit(".", 1)[-1].strip().lower()


def _extract(extension: str, data: bytes) -> ExtractResult:
    if extension == "pdf":
        return _extract_pdf(data)
    if extension == "docx":
        return _extract_docx(data)
    return _extract_image(data)


def _extract_pdf(data: bytes) -> ExtractResult:
    import pymupdf

    try:
        document = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        logger.warning("pdf open failed: %s", type(exc).__name__)
        return ExtractResult(error=_CORRUPT_ERROR)
    with document:
        text = "\n\n".join(page.get_text() for page in document).strip()
        if len(text) >= MIN_CHARS:
            return ExtractResult(text=text, source="pdf")
        # Scanned PDF: route the first 3 pages through the image path.
        texts: list[str] = []
        used_vision = False
        for index in range(min(3, document.page_count)):
            png = document[index].get_pixmap(dpi=150).tobytes("png")
            result = _extract_image(png)
            if result.error is not None:
                continue
            if result.source == "image-vision":
                used_vision = True
            texts.append(result.text)
        source = "image-vision" if used_vision else "image-ocr"
        return ExtractResult(text="\n\n".join(texts).strip(), source=source)


def _extract_docx(data: bytes) -> ExtractResult:
    if not _is_docx_package(data):
        return ExtractResult(error=_CORRUPT_ERROR)
    text = ""
    try:
        text = _docx_via_markitdown(data)
    except Exception as exc:
        logger.info("markitdown failed: %s", type(exc).__name__)
        text = ""
    # MarkItDown passes non-docx bytes through as plain text instead of
    # raising, so a short result must be confirmed by python-docx.
    if len(text.strip()) < MIN_CHARS:
        try:
            fallback = _docx_via_python_docx(data)
        except Exception as exc:
            logger.warning("python-docx failed: %s", type(exc).__name__)
            return ExtractResult(error=_CORRUPT_ERROR)
        if len(fallback.strip()) > len(text.strip()):
            text = fallback
    return ExtractResult(text=text.strip(), source="docx")


def _is_docx_package(data: bytes) -> bool:
    # MarkItDown does not raise on a corrupt DOCX, so the ZIP container
    # and word/document.xml are validated before extraction.
    if not zipfile.is_zipfile(io.BytesIO(data)):
        return False
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return "word/document.xml" in archive.namelist()


def _docx_via_markitdown(data: bytes) -> str:
    from markitdown import MarkItDown

    result = MarkItDown().convert_stream(io.BytesIO(data), file_extension=".docx")
    return result.text_content or ""


def _docx_via_python_docx(data: bytes) -> str:
    import docx

    document = docx.Document(io.BytesIO(data))
    parts = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                parts.append(cell.text)
    return "\n".join(part for part in parts if part.strip())


def _extract_image(data: bytes) -> ExtractResult:
    try:
        image = _load_image(data)
    except Exception as exc:
        logger.warning("image load failed: %s", type(exc).__name__)
        return ExtractResult(error=_CORRUPT_ERROR)
    text = _transcribe_vision(image)
    if text:
        return ExtractResult(text=text, source="image-vision")
    text = _transcribe_ocr(image)
    if text:
        return ExtractResult(text=text, source="image-ocr")
    return ExtractResult(error=_IMAGE_ERROR)


def _load_image(data: bytes):
    from PIL import Image, ImageOps

    image = Image.open(io.BytesIO(data))
    image = ImageOps.exif_transpose(image)
    if image.mode != "RGB":
        image = image.convert("RGB")
    width, height = image.size
    scale = IMAGE_MAX_SIDE_PX / max(width, height)
    if scale < 1.0:
        size = (max(1, round(width * scale)), max(1, round(height * scale)))
        image = image.resize(size, Image.Resampling.LANCZOS)
    return image


def _to_jpeg(image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=85)
    return buffer.getvalue()


def _transcribe_vision(image) -> str | None:
    # Imported inside the function because T2 writes ilmu.py in parallel.
    try:
        import ilmu

        text = ilmu.transcribe_image(_to_jpeg(image), "image/jpeg")
    except Exception as exc:
        logger.info("vision transcribe failed: %s", type(exc).__name__)
        return None
    if text is None:
        return None
    return text.strip()


def _transcribe_ocr(image) -> str | None:
    try:
        import pytesseract

        text = pytesseract.image_to_string(image, lang="msa+eng")
    except Exception as exc:
        logger.info("tesseract failed: %s", type(exc).__name__)
        return None
    if text is None:
        return None
    return text.strip()
