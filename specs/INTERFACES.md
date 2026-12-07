# Interface specification (written by the team lead; implemented by ILMUcode)

All modules import shared settings from `config.py` and shared types from `contracts.py`. ILMUcode writes both files from this spec (task T0). Names, fields and signatures below are binding for every task.

## config.py

**Constants**

| Name | Value |
|---|---|
| `APP_NAME` | `"Doc Explainer BM"` |
| `MAX_FILE_MB` / `MAX_FILE_BYTES` | `10` / `10 * 1024 * 1024` |
| `MAX_CHARS` | `24000` (text sent to the model is cut here) |
| `MIN_CHARS` | `20` (below this the document is unreadable) |
| `IMAGE_MAX_SIDE_PX` | `1600` |
| `REQUEST_TIMEOUT_S` | `45` |
| `MAX_RETRIES` | `1` (network error, HTTP 429 or 5xx) |
| `TANYA_HISTORY_TURNS` | `3` |
| `TEMPERATURE` | `0.2` |
| `MAX_ANSWER_TOKENS` | `900` |
| `ACCEPTED_EXTENSIONS` | `("pdf", "docx", "png", "jpg", "jpeg")` |
| `MODES` | `("ringkaskan", "tanya", "terangkan", "semak")` |
| `LANGS` | `("bm", "en")` |
| `RISK_LEVELS` / `RISK_FALLBACK` | `("Rendah", "Sederhana", "Tinggi")` / `"Sederhana"` |
| `MODE_LABELS` | `{"bm": {ringkaskan: "Ringkaskan", tanya: "Tanya", terangkan: "Terangkan", semak: "Semak"}, "en": {..."Summarise", "Ask", "Explain", "Check"}}` |
| `MODE_MODEL_ROLE` | `{"ringkaskan": "fast", "tanya": "fast", "terangkan": "main", "semak": "main"}` |
| `DISCLAIMER["bm"]` | `Jawapan ini dijana oleh AI dan mungkin tidak tepat. Sila semak dokumen asal. Ini bukan nasihat undang-undang atau kewangan.` |
| `DISCLAIMER["en"]` | `This answer is AI-generated and may be inaccurate. Please check the original document. This is not legal or financial advice.` |
| `SEMAK_FOOTER["bm"]` | `Sentiasa sahkan dengan agensi berkenaan melalui nombor rasmi di laman web mereka, bukan nombor dalam dokumen yang meragukan. Jika ditipu, hubungi NSRC di 997.` |
| `SEMAK_FOOTER["en"]` | `Always verify with the agency through the official number on its website, not a number printed in a suspicious document. If you have been scammed, call NSRC at 997.` |

**Settings** — frozen dataclass `Settings(api_key, base_url, model_main, model_fast, model_vision)` with property `demo` = no `api_key`.

`get_settings() -> Settings` reads Streamlit secrets first (import streamlit lazily inside a try, so tests work without Streamlit), then environment variables:

| Setting | Key | Default |
|---|---|---|
| `api_key` | `ILMU_API_KEY` | `None` (demo mode) |
| `base_url` | `DOCBM_BASE_URL` | `https://api.ilmu.ai/v1` (strip trailing `/`) |
| `model_main` | `DOCBM_MODEL_MAIN` | `ilmu-glm-5.3` |
| `model_fast` | `DOCBM_MODEL_FAST` | `ilmu-glm-5.3-flash` |
| `model_vision` | `DOCBM_MODEL_VISION` | `ilmu-vision-v1.3` |

Do **not** read `ILMU_BASE_URL` or `ILMU_API_BASE_URL`: ILMUcode itself uses those names.

## contracts.py (dataclasses)

| Type | Fields |
|---|---|
| `ExtractResult` | `text: str = ""`, `source: str = ""` ("pdf", "docx", "image-vision", "image-ocr", "text", "sample"), `error: str | None = None` (formal BM message) |
| `PreparedDoc` | `text: str`, `masked_count: int = 0`, `truncated: bool = False`, `original_chars: int = 0` |
| `SemakResult` | `level: str`, `flags: list[str]` (default empty), `verify: str = ""`, `sanitised: bool = False` |
| `Answer` | `mode: str`, `lang: str`, `text: str = ""`, `semak: SemakResult | None = None`, `demo: bool = False`, `error: str | None = None` |
| `Sample` | `key: str`, `title: str`, `user_group: str`, `text: str` |
| `IlmuError(Exception)` | `args[0]` is a formal BM message safe to show the user |

## Module functions (each owned by one task)

| Module | Function | Behaviour |
|---|---|---|
| `masking.py` (T1) | `mask(text: str) -> tuple[str, int]` | Masks IC numbers (with/without dashes, stray OCR spaces), bank/card numbers (10-19 digits), mobile numbers (01x, +601x), e-mail. Keeps 1300/1800 hotlines, landlines (03-, 04-...), 997, RM amounts, dates |
| `pipeline.py` (T1) | `extract_text(file_name: str, data: bytes) -> ExtractResult` | PDF via PyMuPDF; DOCX via MarkItDown or python-docx; PNG/JPG: EXIF-rotate, resize to `IMAGE_MAX_SIDE_PX`, JPEG, then `ilmu.transcribe_image()`; if `None`, Tesseract `msa+eng` when installed; else error. Size over `MAX_FILE_BYTES` -> error. Never raises |
| `pipeline.py` (T1) | `prepare(raw_text: str) -> PreparedDoc` | `mask()` then cut at `MAX_CHARS` |
| `prompts.py` (T2) | `build_messages(doc_text, mode, lang, question=None, history=None) -> list[dict]` | Shared rules + mode prompt + document-type rules + language rule; document inside `<dokumen>...</dokumen>` declared as data |
| `ilmu.py` (T2) | `chat(messages, *, role="main", temperature=TEMPERATURE) -> str` | POST `{base_url}/chat/completions` with `requests`, model by role, `max_tokens=MAX_ANSWER_TOKENS`, timeout, one retry, strips `<think>` and ignores `reasoning_content`; raises `IlmuError`; logs status codes only |
| `ilmu.py` (T2) | `transcribe_image(image_bytes: bytes, mime: str) -> str | None` | `model_vision`, transcribe-only BM prompt, `image_url` data URI; `None` in demo mode or on failure |
| `ilmu.py` (T2) | `ask(doc_text, mode, lang, question=None, history=None) -> Answer` | Model role from `MODE_MODEL_ROLE`; demo mode -> `demo.demo_answer(...)`; Semak -> `postprocess.parse_semak`; never raises |
| `postprocess.py` (T2) | `parse_semak(raw: str, lang: str) -> SemakResult` | Reads `RISIKO:`/`RISK:` line; unknown -> `RISK_FALLBACK`; removes sentences calling the document safe/genuine (BM and EN) and sets `sanitised` |
| `demo.py` (T4) | `demo_answer(mode, lang, question=None, doc_text=None) -> str`; `SAMPLES: list[Sample]` | Canned raw outputs per sample (scam sample -> `RISIKO: Tinggi`, bills -> `RISIKO: Rendah`); samples loaded from `samples/` |
| `app.py` (T3) | Streamlit UI | Calls only the functions above. Adds `DISCLAIMER` under every answer and `SEMAK_FOOTER` under every Semak answer |
