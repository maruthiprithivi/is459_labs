#!/usr/bin/env bash
# Check that the whole pipeline works: APIs -> collector -> ClickHouse -> dashboard. About 1 minute.
# Windows: .\scripts\verify.ps1
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
docker compose exec -T collector python verify.py
