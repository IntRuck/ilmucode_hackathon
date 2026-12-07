#!/usr/bin/env bash
# Set up Doc Explainer BM on macOS / Linux: create .venv (Python 3.12), install requirements, run the tests.
# Usage (from the repository root):  bash scripts/setup.sh        add --run to also start the app
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -x .venv/bin/python ]; then
  PY=$(command -v python3.12 || command -v python3)
  echo "Creating .venv with $($PY --version) (3.12 recommended to match Streamlit Cloud)..."
  "$PY" -m venv .venv
fi

echo "Installing requirements..."
.venv/bin/python -m pip install --upgrade pip --quiet
.venv/bin/python -m pip install -r requirements.txt pytest --quiet

if [ ! -f .streamlit/secrets.toml ]; then
  echo "No .streamlit/secrets.toml: the app will run in demo mode (canned answers)."
  echo "For live answers: cp .streamlit/secrets.toml.example .streamlit/secrets.toml and paste your ILMU key. Never commit it."
fi

command -v tesseract >/dev/null || echo "Tesseract not installed (optional): photos still work through ILMU vision."

echo "Running tests..."
.venv/bin/python -m pytest -q

echo
echo "Ready. Start the app with:  .venv/bin/python -m streamlit run app.py"
if [ "${1:-}" = "--run" ]; then .venv/bin/python -m streamlit run app.py; fi
