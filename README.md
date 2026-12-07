# Doc Explainer BM

## What it does

Doc Explainer BM turns hard-to-read Malaysian documents — utility bills, school notices, tenancy agreements, job offer letters, official-looking demands — into plain Bahasa Melayu. Upload a PDF, DOCX or a photo of a document (or pick one of the built-in sample documents), and the app explains what it says, answers your questions about it, and checks letters that pressure you to pay for signs of a scam. Everything is in formal Bahasa Melayu by default, with an English toggle.

It has four modes:

| Mode | What it does |
|---|---|
| **Ringkaskan** (Summarise) | A short summary with dates, amounts and required actions highlighted |
| **Tanya** (Ask) | Ask a question about the document; the answer quotes the exact line it is based on |
| **Terangkan** (Explain) | Section-by-section explanation in plain words, written for a 15-year-old |
| **Semak** (Check) | Flags scam warning signs in a suspicious letter and tells you how to verify it |

## Who it is for

Doc Explainer BM is for **[NAMA]**, who [receives bills, school notices and official letters that are hard to follow and wants them explained in plain Bahasa Melayu]. Replace the `[NAMA]` placeholder with the real user before judging — see `SUBMISSION.md`.

## How to use it

1. Open the app and choose a document: upload a file (PDF, DOCX, PNG or JPG up to 10 MB), paste text, or tap one of the sample documents.
2. Pick a mode — **Ringkaskan**, **Tanya**, **Terangkan** or **Semak** — and for **Tanya**, type your question.
3. Read the answer. Every answer carries a disclaimer; every **Semak** answer ends with concrete steps to verify the document.

## Privacy

- Personal identifiers in the document — identity card numbers, bank and card numbers, mobile numbers and e-mail addresses — are **masked before anything leaves the app**.
- **Nothing is stored.** The document text lives only in the browser session's memory; the app writes nothing to disk and keeps no history.
- The only AI service used is the **ILMU model hosted in Malaysia**; no other AI provider sees the document.
- The app page itself is served by **Streamlit Community Cloud**, which runs outside Malaysia — we say so plainly rather than overstate it.

## Legal stance

Doc Explainer BM **explains documents; it never advises**. It does not give legal or financial advice (Legal Profession Act 1976, s. 37). The **Semak** mode flags warning signs and never declares a document safe or genuine — a risk level is an assessment of visible signs, not a certificate. Always verify with the agency through its official channels; if you have been scammed, call the National Scam Response Centre (NSRC) at **997**.

## Run locally

```
python -m venv .venv
.venv\Scripts\activate            # Windows; on macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .streamlit\secrets.toml.example .streamlit\secrets.toml
```

Paste your ILMU API key into `.streamlit/secrets.toml`, then start the app:

```
streamlit run app.py
```

**Demo mode without a key:** if `ILMU_API_KEY` is not set, the app still works — it loads the sample documents and returns canned answers in exactly the real output format, so every screen can be explored without a key.

## Architecture

The module layout, request flow, output format per mode and the council decisions are documented in [ARCHITECTURE.md](ARCHITECTURE.md); binding names and signatures are in `specs/INTERFACES.md`. Teammates who want to change the app should start with [HANDOFF.md](HANDOFF.md) (setup script, rules, full requirements, workflow).

## How ILMUcode and Claude were used

ILMUcode wrote the application code and tests from task briefs in `tasks/` (one brief per module). Claude Code acted as team lead: it wrote the architecture, the interface specification and the task briefs, reviewed ILMUcode's output, ran the tests and wrote fix orders. The app itself uses only the ILMU API (`ilmu-glm-5.3`, `ilmu-glm-5.3-flash`, `ilmu-vision-v1.3`).

## Tests

```
python -m pytest -q
```
