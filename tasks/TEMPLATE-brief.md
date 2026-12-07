# Task P<n>: <short title> (ILMUcode)

Copy this file to `tasks/P<n>-<name>.md`, fill it in, then tell ILMUcode: "Read tasks/P<n>-<name>.md and carry it out."

## Goal
<One or two sentences: what the user should see or be able to do after this change.>

## Read first
- `HANDOFF.md` sections 2 and 3 (rules and requirements)
- `specs/INTERFACES.md` (binding names and signatures)
- <the files this change touches>

## Change
1. <Concrete change, with file and function or UI key.>
2. <...>

## Files you may edit
- <file 1>
- <file 2>
Do not edit any other file. If another file needs a change, list it under "Requests" in your report.

## Acceptance checks
- [ ] `.venv\Scripts\python -m pytest -q` passes (all tests)
- [ ] Demo mode (no key) still works for all four modes
- [ ] <specific check, e.g. "the Semak card shows the badge before the flags at 390 px">

## Rules
- ILMU API only (`requests` + `get_settings().base_url`); no other AI service.
- Never log, print or write document text, questions or answers.
- Explain, never advise. Semak never says a document is safe or genuine.
- Formal standard Bahasa Melayu for user-facing text; English only under `lang="en"`.
- Keep widget keys and `UI` dictionary keys unchanged.
- Do not run git, install packages, delete files or touch `.venv/`.
- Finish with a short report: files changed, what you did, test result, requests.
