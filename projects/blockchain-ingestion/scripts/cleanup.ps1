# Remove the Blockchain Data Ingestion containers, volumes and collected data (Windows).
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\cleanup.ps1
# macOS/Linux: ./scripts/cleanup.sh
$ErrorActionPreference = "Continue"
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
Write-Host "This stops the lab and DELETES all collected blockchain data (data\clickhouse and Docker volumes)."
$answer = Read-Host "Type yes to continue"
if ($answer -ne "yes") { Write-Host "Cancelled."; exit 0 }
& docker compose down --volumes --remove-orphans
if (Test-Path -LiteralPath "data\clickhouse") { Remove-Item -LiteralPath "data\clickhouse" -Recurse -Force }
Write-Host "Done. Start again with .\scripts\start.ps1"
