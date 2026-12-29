# Start the Blockchain Data Ingestion lab on Windows (PowerShell).
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start.ps1
# macOS/Linux: ./scripts/start.sh
$ErrorActionPreference = "Continue"
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)   # project root (the folder with docker-compose.yml)

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { Write-Host "Install and start Docker Desktop first."; exit 1 }
& docker info *> $null
if ($LASTEXITCODE -ne 0) { Write-Host "Docker Desktop is not running. Start it and wait for 'Engine running'."; exit 1 }

if (-not (Test-Path -LiteralPath ".env")) {
  Copy-Item -LiteralPath ".env.example" -Destination ".env"
  Write-Host "Created .env from .env.example (review it if you need to change settings)."
}

Write-Host "Starting ClickHouse, the collector and the dashboard (first run builds images: a few minutes)..."
& docker compose up --build -d
if ($LASTEXITCODE -ne 0) { Write-Host "Start failed. Port 8000, 8123 or 3001 may be in use: stop the weekly lab (.\lab.ps1 stop at the repo root) and try again."; exit 1 }

Write-Host ""
Write-Host "Dashboard:  http://localhost:3001"
Write-Host "API:        http://localhost:8000/docs"
Write-Host "ClickHouse: http://localhost:8123"
Write-Host "Check it works: powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify.ps1"
Write-Host "Logs: docker compose logs -f     Stop: docker compose down"
