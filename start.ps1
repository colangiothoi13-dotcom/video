param(
  [string]$BindHost = $(if ($env:HOST) { $env:HOST } else { "127.0.0.1" }),
  [int]$Port = $(if ($env:PORT) { [int]$env:PORT } else { 8000 })
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv")) {
  Write-Host "[setup] Creating Python environment with uv..."
  uv sync --system-certs
}

if (-not (Test-Path "frontend\dist\index.html")) {
  Write-Host "[setup] Building frontend..."
  Push-Location frontend
  npm install
  npm run build
  Pop-Location
}

Write-Host "[start] Launching Muse AI Video Studio at http://${BindHost}:${Port}"
uv run uvicorn backend.main:app --host $BindHost --port $Port
