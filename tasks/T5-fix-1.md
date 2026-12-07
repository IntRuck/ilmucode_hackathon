# Fix order T5-fix-1 (ILMUcode)

The lead tested T5 with screenshots. All 267 tests pass and the design is much better. Three fixes remain. Edit only `app.py` and `assets/style.css`.

## 1. Selected mode card is never saffron (bug)
In the mode grid (`app.py`, around line 489), `selected = st.session_state.get("mode")` is read **before** the buttons are drawn, and `st.session_state["mode"] = mode` is set **after** the click returns `True`. So the clicked card is drawn as secondary in the same run and the highlight is always one run behind.

Fix: use a callback so the state changes before the rerun draws the grid:
```python
def _select_mode(mode: str) -> None:
    st.session_state["mode"] = mode

st.button(label, key=f"mode_{mode}", type="primary" if mode == selected else "secondary",
          disabled=doc is None, width="stretch", on_click=_select_mode, args=(mode,))
```
Do the same for anything else in the file that sets state after a button is drawn and then expects the same run to show it (check the sample buttons and the Tanya submit).

## 2. Header top is cut off
Streamlit's fixed top bar (`[data-testid="stHeader"]`, about 3.75rem tall) covers the top of `.app-header`. Fix in `assets/style.css`: make the bar transparent and not block clicks below it, and give the main block enough top padding:
```css
[data-testid="stHeader"] { background: transparent; height: 2.5rem; }
.block-container { padding-top: 3rem !important; }
```
The full teal header with its rounded top corners must be visible at 390 px and 1280 px widths.

## 3. Toggles on one row
The English and A+ toggles must sit on **one row, right-aligned, directly under the header**, also at 390 px. Put them in `st.columns([3, 1, 1])` (or `st.container(horizontal=True, horizontal_alignment="right")` if this Streamlit version has it) and keep their keys `lang_en` and the A+ key unchanged.

## Rules
Do not change keys, texts or behaviour otherwise. Do not touch `.venv/`, no git, no deleting, no installs, no `streamlit run`. The lead runs the tests and screenshots. Finish with a short report.
