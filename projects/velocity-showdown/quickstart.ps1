# Start Velocity Showdown on Windows (PowerShell 5.1 or 7).
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\quickstart.ps1
# Keep this file plain ASCII: Windows PowerShell 5.1 misreads other characters and may not run it.
$ErrorActionPreference = "Continue"
Set-Location -LiteralPath $PSScriptRoot
Write-Host "==> Velocity Showdown: quick start"
& docker compose up --build -d
if ($LASTEXITCODE -ne 0) {
  Write-Host "Start failed. The lines above say why. If a port is in use (8000, 8080, 8123, 9000, 9092 or 3001),"
  Write-Host "stop the weekly lab (.\lab.ps1 stop at the repository root) and try again."
  exit 1
}
Write-Host ""
Write-Host "  Dashboard   http://localhost:3001"
Write-Host "  Kafka UI    http://localhost:8080"
Write-Host "  ClickHouse  http://localhost:8123/play"
Write-Host "  Collector   http://localhost:8000/docs"
Write-Host ""
Write-Host "Open the dashboard and click Start Collection when the broker shows connected."
Write-Host "To check everything works: powershell -NoProfile -ExecutionPolicy Bypass -File .\verify.ps1"
