#!/usr/bin/env bash
# Check the whole pipeline: Kafka, the consumer, ClickHouse and the live streams. About 1 minute.
set -euo pipefail
cd -- "$(dirname -- "$0")"
docker compose exec -T collector python verify.py
