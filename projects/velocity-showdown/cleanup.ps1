# Remove Velocity Showdown's containers, collected data and built images (Windows).
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\cleanup.ps1
# It touches only this project. Your other Docker containers, volumes and images stay.
$ErrorActionPreference = "Continue"
Set-Location -LiteralPath $PSScriptRoot
Write-Host "==> Velocity Showdown: cleanup"
Write-Host "This stops the lab and DELETES all collected events."
$confirm = Read-Host "Continue? [y/N]"
if ($confirm -notmatch '^[Yy]$') { Write-Host "Cancelled."; exit 0 }
& docker compose down --volumes --remove-orphans --rmi local
if ($LASTEXITCODE -ne 0) { Write-Host "Cleanup failed. Is Docker Desktop running?"; exit 1 }
Write-Host "==> Done. Run .\quickstart.ps1 to start fresh."
