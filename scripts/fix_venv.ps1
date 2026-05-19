# Répare un venv corrompu (pip cassé après upgrade interrompu)
# Usage : fermez TOUS les terminaux qui utilisent .venv, puis :
#   powershell -ExecutionPolicy Bypass -File scripts\fix_venv.ps1

$ErrorActionPreference = "Stop"
$root = Resolve-Path "$PSScriptRoot\.."
Set-Location $root

Write-Host "Suppression de l'ancien .venv..."
Remove-Item -Recurse -Force .venv -ErrorAction SilentlyContinue

Write-Host "Création du nouveau venv..."
python -m venv .venv
.\.venv\Scripts\python.exe -m ensurepip --upgrade

Write-Host "Mise à jour de pip (via python -m pip, pas pip.exe)..."
.\.venv\Scripts\python.exe -m pip install --upgrade pip --default-timeout=300

Write-Host "Installation backend (rapide)..."
.\.venv\Scripts\python.exe -m pip install --default-timeout=600 --retries 10 `
  langgraph langchain langchain-core langgraph-checkpoint fastapi "uvicorn[standard]" `
  pydantic typing-extensions pytest httpx requests

Write-Host "Installation MCP + Streamlit (gros fichiers, connexion lente OK)..."
.\.venv\Scripts\python.exe -m pip install --default-timeout=600 --retries 10 mcp streamlit
if ($LASTEXITCODE -ne 0) {
    Write-Host "ATTENTION: mcp/streamlit incomplets. Relancez la meme commande pip jusqu'a succes."
}

Write-Host "OK. Activez : .\.venv\Scripts\Activate.ps1"
