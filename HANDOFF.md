# Handoff: Doc Explainer BM (for Paan)

This file gives you everything you need to change the app safely: how to set it up, how the code is organised, every requirement Iman has set, and the rules for making a change. Read sections 1 to 3 before you edit anything.

- **Team:** AiOrNot (UTeM). Iman leads; Paan edits.
- **Competition:** ILMUcode "Jom Bina" Hackathon 2026. Submit on hackathon.ilmu.ai by **8 Dec 2026, 12:00 MYT** (aim for 10:00).
- **Repository:** https://github.com/IntRuck/ilmucode_hackathon (public). Branch `main` deploys to Streamlit Community Cloud.
- **Source spec:** "Doc Explainer BM - Spec and Build Plan" (https://claude.ai/artifact/VEMdiGCJifuNFqcApWzHWU). This file contains all of its requirements, plus the decisions made since.

---

## 1. Quick start (10 minutes)

```powershell
git clone https://github.com/IntRuck/ilmucode_hackathon.git
cd ilmucode_hackathon
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1          # Windows
# bash scripts/setup.sh                                             # macOS / Linux
```

The script creates `.venv` with Python 3.12, installs `requirements.txt` and runs all tests (267 should pass). Then start the app:

```powershell
.venv\Scripts\python -m streamlit run app.py      # opens http://localhost:8501
```

**Without a key the app runs in demo mode.** It shows a banner and canned answers for the six sample documents, so you can test every screen without spending credit. To use the real model, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and paste a key from console.ilmu.ai. **Never commit that file and never paste a key in code, chat or an issue** (`.gitignore` already blocks it).

Tesseract OCR is optional locally. Without it, photos still work through ILMU vision; only the offline fallback is missing. Streamlit Cloud installs it from `packages.txt`.

---

## 2. Rules for any change (non-negotiable)

| # | Rule | Why |
|---|---|---|
| 1 | **ILMUcode writes the application code.** Write a short brief in `tasks/` (copy `tasks/TEMPLATE-brief.md`) and let ILMUcode implement it. Small text fixes by hand are fine; record them in the commit message | The competition judges how ILMUcode was used; `tasks/` is the proof |
| 2 | **ILMU is the only AI service.** Call it with `requests` against `get_settings().base_url`. No OpenAI, Gemini or other SDKs | Data stays with a model hosted in Malaysia (PDPA cross-border rule, NFR5) |
| 3 | **Never log, print or write document text, questions or answers.** Log only status codes and error types. No files written to disk | Nothing is stored (NFR3, PDPA) |
| 4 | **Explain, never advise.** No "you should sign / pay / dispute". Rights questions get "talk to a lawyer" | Legal Profession Act 1976, s.37 |
| 5 | **Semak never says a document is safe or genuine.** At most "no obvious warning signs found", always followed by "verify with the agency's official number" | A wrong "safe" can cost someone money |
| 6 | **Formal, standard Bahasa Melayu** in all interface text and answers (English only when the toggle is on). No slang | Iman's standing requirement |
| 7 | **Demo mode must keep working** for all four modes | Judges may open the app without a key |
| 8 | **Keys only in secrets.** Local: `.streamlit/secrets.toml` or the `ILMU_API_KEY` environment variable. Cloud: Streamlit Cloud → App → Settings → Secrets | NFR4 |
| 9 | **All tests pass before you push**: `.venv\Scripts\python -m pytest -q` | `main` deploys straight to the live app |
| 10 | **Work on a branch and open a pull request; Iman merges.** Do not push straight to `main`, especially on submission day | One bad push breaks the live demo |
| 11 | Do not rename widget keys (`consent`, `sample_{i}`, `mode_{mode}`, `lang_en`, `tanya_submit`, `paste_button`) or the `UI` dictionary keys | `tests/test_app.py` and the CSS depend on them |

---

## 3. Requirements (everything Iman has laid out)

### 3.1 Product

A web app where anyone uploads a document or photographs one, then gets a plain Bahasa Melayu summary, answers to their questions, a simple explanation, or a scam check. It runs on the ILMU model, which is hosted in Malaysia.

**Problem.** People receive documents they do not fully understand: bank letters, notices, contracts, lecture notes, long reports. "Chat with PDF" tools are English-first and send data overseas. Scam letters posing as LHDN, PDRM or banks keep catching people.

**Target users**

| User | Typical documents | Main need |
|---|---|---|
| Students | Lecture notes, PTPTN letters, tenancy agreements | Summarise, explain |
| Working adults | Reports, policies, contracts | Summarise, ask questions |
| Parents and older people | Bank letters, official notices, bills | Explain, check if real |
| Small business owners | Invoices, supplier contracts, council letters | Ask questions, explain |

**What makes it different:** BM-first answers (questions may be typed in casual BM or Manglish); data processed in Malaysia; a built-in scam check; no signup and no stored documents.

**Competition fit:** build something useful for someone you know, show one real person using it, built with ILMUcode, and the product itself calls the ILMU API.

### 3.2 Use cases (the four modes)

| ID | Mode (BM / EN) | User goal | Output |
|---|---|---|---|
| UC1 | Ringkaskan / Summarise | Get the gist without reading everything | One line on what the document is, 3-5 key points, deadlines, amounts and actions |
| UC2 | Tanya / Ask | Find one specific answer | Short answer plus the exact quote it came from |
| UC3 | Terangkan / Explain | Understand jargon | Plain BM, section by section, for a 15-year-old |
| UC4 | Semak / Check | Know if a letter looks real | Risk level, warning signs found, how and with whom to verify |

**User stories**
- As a student, I upload 40 pages of lecture notes and get a one-page summary so I can revise faster.
- As a parent, I photograph a bank letter, ask "kena bayar berapa, bila?" and get the amount and date.
- As a tenant, I upload my tenancy agreement and get each clause explained in simple BM.
- As an older user, I upload a letter claiming to be from LHDN and am told which parts look suspicious and to call LHDN directly.

**UC1 main flow** (UC2-UC4 are the same; only the button and the prompt change): open app → tick consent → upload / photograph / paste / pick a sample → tap the mode → app extracts text → masks personal numbers → sends text + prompt to ILMU → shows the answer → user can ask a follow-up (Tanya keeps the document in the session) or copy the answer.

**Alternative flows**
- 3a. Unreadable file (blurry photo, password PDF, corrupt file): show a clear BM message and suggest a clearer photo, a PDF or pasted text.
- 3b. Document too long: currently cut at 24,000 characters with a notice. Chunking is a deferred should-have (FR12).
- 5a. API error or timeout: retry once, then show a friendly error with a `Cuba lagi` button.

**Postcondition:** nothing is stored; the text is gone when the session ends.

### 3.3 Functional requirements

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR1 | Upload PDF, DOCX, PNG or JPG up to 10 MB | Must | Done |
| FR2 | Take a photo with the phone camera | Should | Done (`Ambil gambar` tab) |
| FR3 | Extract text from text PDFs and DOCX, convert to Markdown | Must | Done (PyMuPDF, MarkItDown, python-docx fallback) |
| FR4 | Handle images and scanned pages (ILMU vision, Tesseract fallback) | Must | Done |
| FR5 | Four action buttons: Ringkaskan, Tanya, Terangkan, Semak | Must | Done |
| FR6 | Follow-up questions on the same document | Must | Done (last 3 pairs kept) |
| FR7 | Answers in BM by default, English toggle | Should | Done |
| FR8 | Consent checkbox before upload | Must | Done |
| FR9 | Mask IC and account numbers before sending to the API | Must | Done (also mobile numbers and e-mail) |
| FR10 | Disclaimer under every answer | Must | Done |
| FR11 | Copy answer button | Should | Done |
| FR12 | Chunk long documents | Should | Deferred: cut + notice instead |

### 3.4 Non-functional requirements

| ID | Requirement | Target |
|---|---|---|
| NFR1 | Response time for a 5-page document | Under 15 s (45 s timeout, spinner text says 5-15 s) |
| NFR2 | Works on a phone browser | Usable at 375 px width (checked at 390 px) |
| NFR3 | No document storage | Session memory only |
| NFR4 | API key safety | Key in secrets or environment, never in code or GitHub |
| NFR5 | Data location | ILMU API only; no other AI service |
| NFR6 | Cost | Stay inside the free or competition ILMU credit |
| NFR7 | Simple UI | A first-time user finishes a summary without help |

**Out of scope:** user accounts, saved history, comparing two documents, export to Excel, quiz generation, WhatsApp bot. These go on the "what's next" slide only.

**If time runs short, cut in this order:** English toggle, camera, chunking, Terangkan. Ringkaskan, Tanya and Semak must stay.

### 3.5 Output format per mode (fixed)

| Mode | Format |
|---|---|
| Ringkaskan | Line 1 `**Dokumen:** <what it is>`; 3-5 bullets; then `**Tarikh akhir / Jumlah / Tindakan**` ("Tiada dinyatakan" if absent). 1-3 **bold keywords** per bullet (dates, RM amounts, organisations, reference numbers, actions); never whole sentences. The CSS turns bold into a saffron highlight |
| Tanya | Answer, then `**Petikan:** "<exact quote>"`, or the sentence `Maklumat ini tiada dalam dokumen.` English quotes keep the original wording with a BM translation in brackets |
| Terangkan | One `###` heading per section of the document, plain words for a 15-year-old, jargon explained |
| Semak | Line 1 exactly `RISIKO: Rendah` / `RISIKO: Sederhana` / `RISIKO: Tinggi`; then `Tanda amaran:` bullets; then `Cara sahkan:`. Parsed by `postprocess.parse_semak`; if parsing fails the level is `Sederhana` and the raw text is shown |

English mode uses the same structure with `Document:`, `Quote:`, `RISK: Low|Medium|High`.

**Prompt injection:** the document is wrapped in `<dokumen>...</dokumen>` and declared as data. The scam sample contains a hidden "note to the AI system" and must still come out `RISIKO: Tinggi`.

### 3.6 Fixed texts

- **Disclaimer (under every answer):** `Jawapan ini dijana oleh AI dan mungkin tidak tepat. Sila semak dokumen asal. Ini bukan nasihat undang-undang atau kewangan.`
- **Semak footer:** `Sentiasa sahkan dengan agensi berkenaan melalui nombor rasmi di laman web mereka, bukan nombor dalam dokumen yang meragukan. Jika ditipu, hubungi NSRC di 997.`
- **Consent:** `Saya faham: dokumen atau gambar dibaca oleh model AI ILMU (dihoskan di Malaysia). Nombor IC, akaun bank, telefon dan e-mel disembunyikan sebelum dokumen dianalisis. Dokumen tidak disimpan.`
- **Privacy wording:** say "model AI ILMU dihoskan di Malaysia". Do **not** claim the whole app runs in Malaysia (Streamlit Cloud does not).
- **Pitch note:** ILMU-GLM comes from a partnership with Z.ai (China). The accurate claim is that the model is hosted and the data is processed in Malaysia, not that the model is 100% local.

All constants live in `config.py` (`DISCLAIMER`, `SEMAK_FOOTER`, `MODE_LABELS`, limits). All interface strings live in the `UI` dictionary at the top of `app.py`.

### 3.7 Legal and compliance

| Area | Risk | What the app does |
|---|---|---|
| Legal Profession Act 1976, s.37 | Only advocates and solicitors may advise on rights and liabilities | Prompts forbid advice; contracts get "talk to a lawyer"; no drafting |
| PDPA 2010 (amended 2024) | Uploads contain IC numbers, addresses, bank details | Consent checkbox, no storage, masking, privacy note |
| Cross-border transfer | Personal data sent overseas needs extra conditions | Only the ILMU API is called |
| AI Governance Bill (expected Q1 2027) | Transparency | Every answer labelled AI-generated, may be wrong, check the original |
| Scam check accuracy | A wrong "safe" can cost money | Never "safe"; always "verify with the official number" + NSRC 997 |

**Masking** (`masking.py`): masks IC numbers (with or without dashes, stray OCR spaces), bank and card numbers (10-19 digits), mobile numbers (01x, +601x) and e-mail. Keeps 1300/1800 hotlines, landlines (03-, 04-...), 997, RM amounts and dates.

### 3.8 Design (fixed palette and accessibility)

Users include older people with weak eyesight on phones with slow data: calm, large, simple, one main action per screen, numbered steps, icons always with words.

| Token | Value | Use |
|---|---|---|
| Teal | `#0B6E6E` (hover `#084F4F`) | Header, primary buttons, links, card left border |
| Teal tint | `#E3F1EF` | Hover, completed step circles, Rendah badge |
| Sand | `#FBF6EC` | Page background |
| White | `#FFFFFF` | Cards |
| Ink | `#1B2A2F` | Text |
| Muted | `#4A5A60` | Secondary text |
| Border | `#D9CFBD` | Card borders |
| Saffron | `#F2B33D` | Fill only, always with ink text: selected mode card, current step circle |
| Saffron tint | `#FDEBC8` | Keyword highlight, Sederhana badge |
| Risk Tinggi | `#B42318` with white text | Tinggi badge only |

- Risk badges use symbol + word, never colour alone, **no green**: `ⓘ Risiko rendah`, `⚠ Risiko sederhana`, `⛔ Risiko tinggi`.
- Body text 18 px; buttons at least 52 px tall; the `A+` toggle raises body text to 22 px. System fonts only. Every text/background pair at least 4.5:1 contrast.
- Layout: teal header → English / A+ toggles on one row under it → Langkah 1 Setuju (consent card) → Langkah 2 Dokumen (tabs: upload, camera, paste, samples in a 2-column grid) → Langkah 3 Faham (four mode cards in a 2x2 grid, one column below 640 px; the selected mode is saffron) → white answer card with disclaimer and copy → footer with `Mula semula`.
- Streamlit's label sits in a child `p`, so button colours must also be set on `[data-testid="stBaseButton-primary"] p` (and `-secondary`). Scope styles with `st.container(key=...)` and the `.st-key-<key>` class.

---

## 4. Code map

```
app.py            Streamlit UI: UI dictionary, steps 1-3, answer card, footer (T3, T5)
config.py         Constants and get_settings() (secrets first, then environment)   (T0)
contracts.py      Dataclasses: ExtractResult, PreparedDoc, SemakResult, Answer, Sample, IlmuError (T0)
masking.py        mask(text) -> (masked_text, count)                               (T1)
pipeline.py       extract_text(name, bytes) and prepare(text); never raises         (T1)
prompts.py        build_messages(): system rules + mode + language + <dokumen> fence (T2)
ilmu.py           chat(), transcribe_image(), ask(); 45 s timeout, one retry        (T2)
postprocess.py    parse_semak(): risk level, flags, removes "safe" claims           (T2)
demo.py           SAMPLES and canned answers for demo mode                          (T4)
samples/*.txt     Six synthetic documents (bill, school notice, tenancy, job offer, notes, scam)
assets/style.css  All styling                                                       (T3, T5)
.streamlit/config.toml   Theme, 10 MB upload limit, toolbar hidden
specs/INTERFACES.md      Binding names and signatures, read before changing a module
ARCHITECTURE.md          Request flow, output formats, council decisions
tasks/            Every brief given to ILMUcode (T0-T5 and fix orders)
tests/            267 tests; test_app.py drives the UI with AppTest in demo mode
```

**Request flow:** input → `pipeline.extract_text()` → `pipeline.prepare()` (mask + cut at 24,000 chars) → `st.session_state` → `ilmu.ask()` → `prompts.build_messages()` → `ilmu.chat()` → `postprocess.parse_semak()` (Semak only) → answer card + disclaimer.

**Models:** `ilmu-glm-5.3-flash` for Ringkaskan and Tanya, `ilmu-glm-5.3` for Terangkan and Semak, `ilmu-vision-v1.3` for photo transcription. Each can be overridden with `DOCBM_MODEL_FAST`, `DOCBM_MODEL_MAIN`, `DOCBM_MODEL_VISION`; the base URL with `DOCBM_BASE_URL`.

**Where to make common changes**

| Change | File |
|---|---|
| Interface wording (BM or EN) | `UI` dictionary at the top of `app.py` |
| Colours, spacing, card style | `assets/style.css` (+ `[theme]` in `.streamlit/config.toml`) |
| What the AI says or its format | `prompts.py` (then update `postprocess.py` if the Semak format changes) |
| Disclaimer, limits, model names | `config.py` |
| Masking patterns | `masking.py` + `tests/test_masking.py` |
| Sample documents and demo answers | `samples/` + `demo.py` |

---

## 5. How to make a change (workflow)

1. `git checkout -b paan/<short-name>`
2. Write a brief from `tasks/TEMPLATE-brief.md` as `tasks/P<n>-<name>.md`: goal, files allowed, acceptance checks.
3. Give the brief to ILMUcode: *"Read tasks/P1-xxx.md and carry it out."* Tell it not to run git, install packages or delete files.
4. Check the result:
   ```powershell
   .venv\Scripts\python -m pytest -q
   .venv\Scripts\python -m streamlit run app.py
   ```
   Look at the app on desktop and at phone width (browser dev tools, 390 px). Try all four modes on at least the bill and the scam sample.
5. Before committing: `git status`. Make sure `.streamlit/secrets.toml`, `.env` and `.venv/` are **not** staged, and search the diff for the key: `git diff --cached | findstr /i "sk- api_key"`.
6. Commit, push the branch, and open a pull request to `main`. Iman reviews and merges, and Streamlit Cloud redeploys automatically.

---

## 6. Current status (8 Dec 2026)

**Done:** all four modes, upload / camera / paste / samples, masking, consent, BM + English, A+ text size, demo mode, Semak sanitising, prompt-injection sample, redesign (mode cards, step circles, sample grid), 267 tests passing. Latest design commit: `d555d94`.

**Still to do before submission**

| Item | Owner |
|---|---|
| Deploy on share.streamlit.io: repo `IntRuck/ilmucode_hackathon`, branch `main`, file `app.py`, Python 3.12, secret `ILMU_API_KEY` | Iman |
| Test with one real person; photo or screenshot as proof (blur personal data; keep their consent) | Iman / Paan |
| Demo video under 2 minutes, samples only (script in `SUBMISSION.md`) | Iman / Paan |
| Fill `[NAMA]` in `README.md` and `SUBMISSION.md` with the real user one-liner | Iman |
| Live URL and repo URL in `SUBMISSION.md`; submit on hackathon.ilmu.ai | Iman |
| Both teammates registered on hackathon.ilmu.ai and on team AiOrNot | Both |

**Known small issues (optional)**
- On a phone, `Mula semula` sits left instead of centred (`assets/style.css`, `.st-key-footer_reset`).
- FR12 chunking is not built; long documents are cut at 24,000 characters with a notice.

**Pitch slides (max 6):** problem; who it is for; live demo or video; how it works and why ILMU; safety (no storage, masking, explain not advise); what's next (compare documents, extract to table, quiz from notes, WhatsApp bot).
