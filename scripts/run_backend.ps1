$env:PYTHONPATH = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location (Resolve-Path "$PSScriptRoot\..").Path
.\.venv\Scripts\uvicorn backend.app.api:app --reload --host 127.0.0.1 --port 8000
