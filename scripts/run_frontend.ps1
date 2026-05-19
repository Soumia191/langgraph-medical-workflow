$env:API_URL = "http://127.0.0.1:8000"
$env:PYTHONPATH = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location (Resolve-Path "$PSScriptRoot\..").Path
.\.venv\Scripts\streamlit run frontend/app.py
