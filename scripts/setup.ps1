# Set up Doc Explainer BM on Windows: create .venv (Python 3.12), install requirements, run the tests.
# Usage (from the repository root):
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1 -Run    # also start the app

param([switch]$Run)

$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creating .venv with Python 3.12..."
    $created = $false
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3.12 -m venv .venv
        if ($LASTEXITCODE -eq 0) { $created = $true }
    }
    if (-not $created) {
        Write-Host "Python 3.12 launcher not found; using 'python' (3.12 recommended to match Streamlit Cloud)."
        & python -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw "Could not create .venv. Install Python 3.12 from python.org." }
    }
}

Write-Host "Installing requirements..."
& .venv\Scripts\python -m pip install --upgrade pip --quiet
& .venv\Scripts\python -m pip install -r requirements.txt pytest --quiet
if ($LASTEXITCODE -ne 0) { throw "pip install failed." }

if (-not (Test-Path ".streamlit\secrets.toml")) {
    Write-Host "No .streamlit\secrets.toml: the app will run in demo mode (canned answers)."
    Write-Host "For live answers: copy .streamlit\secrets.toml.example to .streamlit\secrets.toml and paste your ILMU key. Never commit it."
}

if (-not (Get-Command tesseract -ErrorAction SilentlyContinue)) {
    Write-Host "Tesseract not installed (optional): photos still work through ILMU vision."
}

Write-Host "Running tests..."
& .venv\Scripts\python -m pytest -q
if ($LASTEXITCODE -ne 0) { throw "Tests failed. Fix them before changing anything else." }

Write-Host ""
Write-Host "Ready. Start the app with:  .venv\Scripts\python -m streamlit run app.py"
if ($Run) { & .venv\Scripts\python -m streamlit run app.py }
