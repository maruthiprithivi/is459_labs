# Check the whole pipeline: Kafka, the consumer, ClickHouse and the live streams. About 1 minute.
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\verify.ps1
$ErrorActionPreference = "Continue"
Set-Location -LiteralPath $PSScriptRoot
& docker compose exec -T collector python verify.py
exit $LASTEXITCODE
