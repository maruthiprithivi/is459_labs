# Remove the Blockchain Data Ingestion containers, volumes and collected data (Windows).
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\cleanup.ps1           keeps the built images
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\cleanup.ps1 -Images   removes them as well
# macOS/Linux: ./scripts/cleanup.sh
# It touches only this project. Your other Docker containers, volumes and images stay.
param([switch]$Images)
$ErrorActionPreference = "Continue"
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
Write-Host "This stops the lab and DELETES all collected blockchain data (data\clickhouse and this project's Docker volumes)."
$answer = Read-Host "Type yes to continue"
if ($answer -ne "yes") { Write-Host "Cancelled."; exit 0 }
$down = @("compose", "down", "--volumes", "--remove-orphans")
if ($Images) { $down += @("--rmi", "local") }
& docker @down
if ($LASTEXITCODE -ne 0) { Write-Host "Cleanup failed. Is Docker Desktop running?"; exit 1 }
if (Test-Path -LiteralPath "data\clickhouse") { Remove-Item -LiteralPath "data\clickhouse" -Recurse -Force }
Write-Host "Done. Start again with .\scripts\start.ps1"
