# Task T0: Interfaces (ILMUcode)

You are ILMUcode, writing code for the team. The team lead has written the specification; you write the code.

## Read first
- `specs/INTERFACES.md` (binding: names, fields, values, signatures)
- `ARCHITECTURE.md` (context and rules)

## Write exactly these files
1. `config.py`: every constant in the "config.py" table with the exact values and text; the frozen dataclass `Settings` with property `demo`; `get_settings()` reading Streamlit secrets first (lazy `import streamlit` inside try/except so it works without Streamlit), then environment variables, with the defaults in the table. Never read `ILMU_BASE_URL` or `ILMU_API_BASE_URL`.
2. `contracts.py`: the dataclasses and `IlmuError` from the "contracts.py" table, with `from __future__ import annotations`. Add a module docstring listing the module functions from the last table.
3. `tests/test_config.py`: pytest tests: demo mode when `ILMU_API_KEY` is unset; defaults (`https://api.ilmu.ai/v1`, the three model names); env overrides via `DOCBM_*`; trailing slash stripped; `DISCLAIMER` texts exact; `MODE_MODEL_ROLE` covers all four modes.

## Rules
- Python 3.12 compatible, standard library only (plus the optional Streamlit import).
- Do not create or edit any other file. Do not touch `.venv/`. Do not read or search inside `.venv/`.
- Do not run git, do not delete files, do not install packages.
- Run the tests with: `.venv\Scripts\python -m pytest -q tests/test_config.py` and make them pass.
- Finish with a short report: files written, test result, any question for the lead.
