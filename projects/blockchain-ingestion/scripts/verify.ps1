# Check that the whole pipeline works: APIs -> collector -> ClickHouse -> dashboard. About 1 minute.
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify.ps1
# macOS/Linux: ./scripts/verify.sh
$ErrorActionPreference = "Continue"
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
& docker compose exec -T collector python verify.py
exit $LASTEXITCODE
