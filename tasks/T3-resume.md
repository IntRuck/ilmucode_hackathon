# Resume order T3 (ILMUcode)

Your earlier T3 session stopped before `app.py` was written (the API credit ran out). Continue the task in `tasks/T3-interface.md`.

## Already done (keep, adjust only if needed)
- `.streamlit/config.toml`
- `assets/style.css`

## Still to write
1. `app.py`, exactly as described in `tasks/T3-interface.md`.
2. `tests/test_app.py`, as described there.

## Now available (all written and tested; import them, do not edit them)
`config.py`, `contracts.py`, `masking.py`, `pipeline.py`, `prompts.py`, `ilmu.py`, `postprocess.py`, `demo.py` and `samples/`. Read `demo.py` for `SAMPLES` and `ilmu.py` for `ask()` before writing `app.py`.

## Extra requirement from the lead's review
For Semak: if `answer.semak` exists but has no flags and no verify text (the model ignored the format), show the risk badge and then the raw `answer.text` under it, so the user always sees an answer.

## Rules
Same as `tasks/T3-interface.md`. You cannot run shell commands in this session; the lead runs the tests. Finish with a short report.
