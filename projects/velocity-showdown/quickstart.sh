#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
echo "==> Velocity Showdown: quick start"
docker compose up --build -d || {
  echo "Start failed. The lines above say why. If a port is in use (8000, 8080, 8123, 9000, 9092 or 3001),"
  echo "stop the weekly lab (./lab.sh stop at the repository root) and try again."
  exit 1
}
echo ""
echo "  Dashboard   http://localhost:3001"
echo "  Kafka UI    http://localhost:8080"
echo "  ClickHouse  http://localhost:8123/play"
echo "  Collector   http://localhost:8000/docs"
echo ""
echo "Open the dashboard and click Start Collection when the broker shows connected."
echo "To check everything works: ./verify.sh"
