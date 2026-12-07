# Task T3: Streamlit interface (ILMUcode)

You are ILMUcode, writing code for the team. The team lead has written the specification; you write the code.

## Read first
- `specs/INTERFACES.md` (binding: names, fields, signatures)
- `ARCHITECTURE.md` (request flow, output formats, language, council decisions)
- `config.py`, `contracts.py` (already written; import from them, do not edit them)

Other tasks write `masking.py`, `pipeline.py`, `prompts.py`, `ilmu.py`, `postprocess.py`, `demo.py` at the same time as you. Code against the signatures in `specs/INTERFACES.md`; do not create or edit those files.

## Users
Malaysians of all ages, including older people with weak eyesight and people on phones with slow data. The design must be calm, large and simple: one main action per screen, numbered steps, icons always with words.

## Design (fixed)
- Colours: teal `#0B6E6E` (header, primary buttons, links; hover `#084F4F`), sand `#FBF6EC` (page background), white cards, ink `#1B2A2F` (text), muted text `#4A5A60`, borders `#D9CFBD`, saffron `#F2B33D` only as a fill behind dark text (never as text colour).
- Risk badges (symbol + word, never colour alone; no green): Rendah = `#E3F1EF` background, teal border, `ⓘ Risiko rendah`; Sederhana = `#FDEBC8` background, `#B7791F` border, `⚠ Risiko sederhana`; Tinggi = `#B42318` background, white text, `⛔ Risiko tinggi`. English: Low / Medium / High risk.
- Keyword highlight: `strong` inside answers gets background `#FDEBC8`, dark text, small padding, rounded corners.
- Body text 18 px; buttons at least 52 px tall; an "A+" toggle increases body text to 22 px.
- System fonts only (no web fonts).

## Write exactly these files
1. `.streamlit/config.toml`: theme with the colours above (`primaryColor`, `backgroundColor`, `secondaryBackgroundColor = "#FFFFFF"`, `textColor`, `font = "sans serif"`); `[server] maxUploadSize = 10`; `[browser] gatherUsageStats = false`.
2. `assets/style.css`: the styles above, loaded by `app.py` with `st.markdown("<style>...</style>", unsafe_allow_html=True)`.
3. `app.py`, top to bottom:
   - `st.set_page_config(page_title=APP_NAME, page_icon="📄", layout="centered")`.
   - Header block (teal): app name and one line `Fahami dokumen rasmi, bil, perjanjian dan nota dalam Bahasa Melayu yang mudah.` Top-right controls: `English` toggle (sets `lang`, off by default) and `A+` toggle. Every interface string comes from one dictionary `UI = {"bm": {...}, "en": {...}}` at the top of the file; no hard-coded text elsewhere.
   - Demo banner when `get_settings().demo`: `Mod demo: kunci API ILMU belum dipasang. Jawapan ialah contoh.`
   - Step 1 **Setuju** (consent): checkbox, unchecked by default: `Saya faham: dokumen atau gambar dibaca oleh model AI ILMU (dihoskan di Malaysia). Nombor IC, akaun bank, telefon dan e-mel disembunyikan sebelum dokumen dianalisis. Dokumen tidak disimpan.` Nothing below works until it is ticked (show the later steps disabled or hidden with a short hint).
   - Step 2 **Dokumen**: tabs `Muat naik fail` (`st.file_uploader`, types from `ACCEPTED_EXTENSIONS`), `Ambil gambar` (`st.camera_input`), `Tampal teks` (`st.text_area` + button), `Cuba dokumen contoh` (one button per `demo.SAMPLES` entry, showing title and user group). On input: spinner `Membaca dokumen...`, `pipeline.extract_text` (files and photos) or the raw text (paste, samples), then `pipeline.prepare`. Store only the `PreparedDoc`, the source label and a SHA-256 hash in `st.session_state`. Show `extract.error` in `st.error` if any. Show `N maklumat peribadi disembunyikan.` when `masked_count > 0`, and a warning when `truncated` (`Dokumen ini panjang. Hanya bahagian awal (24,000 aksara) dianalisis.`). An expander `Lihat teks yang dibaca` shows the masked text.
   - Step 3 **Faham**: four large buttons in a 2x2 grid with icon + label from `MODE_LABELS[lang]`: Ringkaskan 📝, Tanya 💬, Terangkan 📖, Semak 🛡️, each with a one-line description underneath. Tanya shows a text input + `Tanya` button, and the earlier questions and answers of this document (keep the last `TANYA_HISTORY_TURNS` pairs for `history`).
   - Calling the AI: spinner `Sedang menganalisis... (biasanya 5-15 saat)`; `ilmu.ask(...)`. Cache answers in `st.session_state["answers"]` keyed by `(doc_hash, mode, lang, question)`; sample documents may additionally use `st.cache_data` (synthetic data only).
   - Showing an answer (white card): for Semak, the risk badge from `answer.semak.level` (translated for `en`), then `Tanda amaran` bullets and `Cara sahkan` text, then `SEMAK_FOOTER[lang]`; if `semak` is missing, show the raw text. For other modes, `st.markdown(answer.text)` (bold keywords become highlights through the CSS). `answer.error` shows `st.error` plus a `Cuba lagi` button. Under every answer: `DISCLAIMER[lang]` in small muted text, and a copy button (`Salin jawapan`) that copies the plain answer text (use `st.code(text, language=None, wrap_lines=True)` inside an expander if no simpler copy control exists in this Streamlit version).
   - Footer: `Dikuasakan oleh ILMU. Dokumen tidak disimpan.` and a `Mula semula` button that clears the session state.
   - Never print, log or write document text, questions or answers anywhere. No file writes.
4. `tests/test_app.py`: use `streamlit.testing.v1.AppTest.from_file("app.py")` with `ILMU_API_KEY` removed from the environment (demo mode). Tests: the app runs without exceptions; consent unchecked hides or disables the modes; after ticking consent and clicking the first sample button, clicking Ringkaskan shows an answer and the disclaimer; the English toggle changes the labels. Mark the module with `pytest.importorskip` for `demo`, `ilmu` and `pipeline` so it is skipped (not failed) while the other tasks are still running.

## Rules
- Python 3.12, Streamlit as installed in `.venv` (check `streamlit.__version__` before using newer APIs).
- Do not create or edit any other file. Do not touch, read or search `.venv/`.
- Do not run git, do not delete files, do not install packages. Do not run `streamlit run` (the lead does).
- Run: `.venv\Scripts\python -m pytest -q tests/test_app.py` (skips are acceptable if the other modules do not exist yet) and `.venv\Scripts\python -m py_compile app.py`.
- Finish with a short report: files written, test result, any request for the lead.
