# Task T5: Visual design pass (ILMUcode)

You are ILMUcode. The app works; this task changes **how it looks only**. The lead reviewed screenshots at 1280 px (desktop) and 390 px (phone) and found the problems below. Fix them.

## Read first
- `app.py`, `assets/style.css`, `.streamlit/config.toml` (yours to edit)
- `tests/test_app.py` (must keep passing; do not edit it)
- Design rules in `tasks/T3-interface.md` ("Design (fixed)") still apply.

## Palette (unchanged)
Teal `#0B6E6E` (hover `#084F4F`), teal tint `#E3F1EF`, sand `#FBF6EC` (page), white `#FFFFFF` (cards), ink `#1B2A2F`, muted `#4A5A60`, border `#D9CFBD`, saffron `#F2B33D` (fill only, always with ink text), saffron tint `#FDEBC8`. Risk colours stay for risk badges only.

## Problems and required fixes

### 1. Langkah 3 buttons: unreadable and flat (most important)
Bug: the CSS sets `color: #FFFFFF` on the button, but Streamlit renders the label inside a child element (`p` inside `[data-testid="stMarkdownContainer"]`) that takes the theme's ink colour, so the label shows **ink on teal (about 2:1 contrast)**. Every button style must also set the colour on the label children, for example `[data-testid="stBaseButton-primary"] p { color: inherit; }` and the same for secondary buttons.

Redesign the four mode buttons as **cards in a 2x2 grid** (1 column below 640 px):
- White background, 1px `#D9CFBD` border, 16px radius, min height 96px, soft shadow `0 1px 3px rgba(27,42,47,.08)`, left border 6px teal.
- Inside the button: the icon, the label in bold ink about 1.25rem, and the one-line description in muted text about 0.95rem. Put the description **inside** the button label (Streamlit button labels accept Markdown; use the label `"📝 **Ringkaskan**  \nRingkasan pendek dan mudah difahami."` style with two trailing spaces before `\n`). Remove the separate description paragraph under each button. The label must still contain `MODE_LABELS[lang][mode]` (the tests check it) and keep the same `key=f"mode_{mode}"`.
- Hover: teal border all round and teal-tint background.
- **Selected mode** (the mode whose answer is shown): use `type="primary"` only for the selected one and `type="secondary"` for the others, and style primary mode cards as saffron `#F2B33D` fill, saffron border, ink text. If no mode is selected yet, all four are secondary (white).
- Scope these styles so other buttons are not affected: wrap the grid in `st.container(key="mode_grid")` and target `.st-key-mode_grid` in CSS.

### 2. Step headings
Replace the plain "Langkah 1 · Setuju" text with a step header: a 32px circle containing the number, then the step title in bold 1.2rem. Circle = saffron fill + ink text for the current step (the first step not yet completed), teal-tint fill + teal text for completed or later steps. Keep the words "Langkah 1/2/3" (and "Step 1/2/3" in English) in the text; the tests look for them.

### 3. Sample documents
Six full-width stacked buttons fill a phone screen. Show them as a **2-column grid** (1 column below 640 px) of compact secondary buttons: title in bold, user group on a second line in muted small text (Markdown label as above). Keep `key=f"sample_{i}"`. Scope with `st.container(key="sample_grid")`.

### 4. Header and toolbar
- Move the English and A+ toggles **inside or directly under the teal header, right-aligned on one row**, with no big gap above the header. Reduce the top padding of the main block (`.block-container { padding-top: 1.5rem; }`).
- Hide Streamlit's toolbar menu: in `.streamlit/config.toml` add `[client] toolbarMode = "viewer"`.

### 5. Cards and spacing
- The consent box: white card, 1px border, 14px radius, padding 14px; teal 2px border once ticked.
- Answer card (already white): keep; add 20px padding and the same soft shadow.
- Consistent vertical spacing of 20-24px between steps.

### 6. Footer
Centre the footer text; place "Mula semula" centred under it as a normal secondary button (not full width).

## Rules
- Do not change behaviour, session state keys, widget keys, text content (except moving the mode descriptions into the buttons), or any module other than `app.py`, `assets/style.css`, `.streamlit/config.toml`.
- System fonts only. Every text/background pair at least 4.5:1 contrast.
- Do not touch `.venv/`, do not run git, do not delete files, do not install packages, do not run `streamlit run`. You cannot run shell commands; the lead runs the tests and takes screenshots.
- Finish with a short report listing each numbered fix and how you did it.
