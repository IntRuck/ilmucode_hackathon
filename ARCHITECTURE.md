# Doc Explainer BM: architecture (frozen 7 Dec 2026, 23:00)

Source of truth for the product: spec doc "Doc Explainer BM - Spec and Build Plan" (https://claude.ai/artifact/VEMdiGCJifuNFqcApWzHWU). This file fixes the modules and the contracts between them; exact names and signatures are in `specs/INTERFACES.md`. Team lead: Claude (plans, briefs, reviews, tests). All application code is written by ILMUcode, one task brief per module in `tasks/`.

## Request flow

```
upload (PDF/DOCX/PNG/JPG <=10 MB) | camera photo | pasted text | sample document
  -> pipeline.extract_text()        file -> Markdown text (image: ILMU vision, else Tesseract, else clear error)
  -> pipeline.prepare()             masking.mask() + cut at MAX_CHARS (truncated flag)
  -> stored in st.session_state     (session memory only; nothing written to disk)
  -> ilmu.ask(doc, mode, lang, question, history)
        prompts.build_messages()    shared rules + mode prompt + doc-type rules + language + <dokumen> fence
        ilmu.chat()                 OpenAI-compatible POST, 45 s timeout, retry once, strip <think>
        postprocess.parse_semak()   Semak only: risk level + flags, never "safe"
  -> app shows Answer + DISCLAIMER (added by the app, not the model) + copy
```

No key (`ILMU_API_KEY` missing) -> demo mode: `demo.demo_answer()` returns canned answers so every screen still works.

## Modules and owners

| File | Owner | Responsibility |
|---|---|---|
| `config.py`, `contracts.py` | T0 Interfaces (ILMUcode) | Constants, settings, shared types from `specs/INTERFACES.md` |
| `masking.py`, `pipeline.py`, `packages.txt`, `tests/test_masking.py`, `tests/test_pipeline.py` | T1 Pipeline (ILMUcode) | FR1, FR3, FR4, FR9, FR12 (truncate + warning), alt flow 3a |
| `prompts.py`, `ilmu.py`, `postprocess.py`, `tests/test_prompts.py`, `tests/test_ilmu.py`, `tests/test_postprocess.py` | T2 AI (ILMUcode) | FR5, FR6, FR7 (prompt side), alt flow 5a, injection defence, Semak validation |
| `app.py`, `.streamlit/config.toml`, `assets/style.css` | T3 Interface (ILMUcode) | FR2, FR5, FR6, FR7, FR8, FR10, FR11, NFR2, NFR7 |
| `demo.py`, `samples/*`, `README.md`, `SUBMISSION.md`, `requirements.txt`, `.gitignore`, `.streamlit/secrets.toml.example` | T4 Content (ILMUcode) | Demo mode answers, 6 sample documents, submission docs |

## Output format per mode (decided by the council)

| Mode | Format |
|---|---|
| ringkaskan | Markdown: line 1 `**Dokumen:** <what it is>`; then 3-5 bullets; then `**Tarikh akhir / Jumlah / Tindakan**` section (write "Tiada dinyatakan" if absent). **Keywords in bold** inside every bullet: dates, deadlines, amounts (RM), organisation names, reference numbers, required actions, and for notes/reports the key concepts. 1-3 bold items per bullet, never whole sentences. The app styles `strong` inside answers with a saffron highlight (`#FDEBC8` background, dark text) |
| tanya | Markdown answer, then a line `**Petikan:** "<exact quote from the document>"`, or the sentence `Maklumat ini tiada dalam dokumen.` |
| terangkan | Markdown, one `###` heading per section of the document, plain words for a 15-year-old |
| semak | Line 1 exactly `RISIKO: Rendah` / `RISIKO: Sederhana` / `RISIKO: Tinggi`; then `Tanda amaran:` bullets; then `Cara sahkan:` text. Parsed by `postprocess.parse_semak` into `SemakResult`; parse failure -> level `Sederhana` |

**Language.** Everything is in Bahasa Melayu by default: interface text, buttons, messages and all answers, in formal standard BM. Documents may be in BM, English or mixed; questions may be typed in casual BM or Manglish; the answer is always formal BM. Tanya's `Petikan` quotes the document exactly in its original language; if that language is English, a BM translation follows in brackets. Terms with no common BM equivalent (e.g. "deposit", "invoice") may keep the original word in brackets after the BM term.

English (`lang="en"`, FR7 toggle, off by default): same structure, English labels (`Document:`, `Quote:`, `RISK: Low|Medium|High`); `parse_semak` accepts both.

## Decisions from the council (7 Dec, 23:00)

| Topic | Decision |
|---|---|
| Team | ILMUcode writes all code in 5 file-scoped tasks (T0 first); the lead reviews, tests and orders fixes |
| Output | Markdown for 3 modes; Semak uses the `RISIKO:` first line, parsed in code, fallback `Sederhana`. The app always shows something (raw text if parsing fails) |
| Images | Photo is resized (max 1600 px), EXIF-rotated and sent to ILMU vision with a **transcribe-only** prompt; the returned text is masked before any analysis. If vision is not supported, Tesseract (`msa+eng`) is the fallback; if neither works, a clear message asks for a PDF or pasted text. Consent text must say the photo is read by ILMU (the only AI service, hosted in Malaysia) |
| Privacy wording | Say "model AI ILMU dihoskan di Malaysia"; do not claim the whole app runs in Malaysia (Streamlit Cloud does not) |
| Long documents | No chunking tonight: cut at `MAX_CHARS` and show a notice (FR12 deferred) |
| Tanya history | Last 3 question-answer pairs only |
| Live judging | 45 s timeout, spinner text while waiting, one retry; answers cached in `st.session_state` per (document hash, mode, language, question); sample documents may be cached globally (synthetic data only) |
| Samples | "Cuba dokumen contoh" buttons load synthetic sample documents so a judge without a document sees the full flow |
| Injection | Scam letter with an embedded instruction is one of the samples; it must come out `RISIKO: Tinggi` |

## Rules for every ILMUcode task

1. Edit only your own files. Need a change elsewhere? Write it under "Requests" in your final report.
2. Never log or print document text, questions or answers. Log only status codes and error types.
3. ILMU is the only AI service. No OpenAI/Gemini/other SDK calls; use `requests` against `get_settings().base_url` (env/secret `DOCBM_BASE_URL`, default `https://api.ilmu.ai/v1`).
4. Explain, never advise (Legal Profession Act 1976 s.37). Semak never says a document is safe/genuine.
5. User-facing text in formal, standard Bahasa Melayu (English when `lang="en"`). No slang.
6. Demo mode (no key) must work for every mode.
7. Python 3.12-compatible code. Run tests with `.venv\Scripts\python -m pytest -q`.
8. Do not commit, push, install packages globally, or delete files. Do not run `streamlit run` (the lead does).
