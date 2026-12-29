#!/usr/bin/env bash
# Remove the Blockchain Data Ingestion containers, volumes and collected data (macOS/Linux).
#   ./scripts/cleanup.sh             keeps the built images, so the next start is quick
#   ./scripts/cleanup.sh --images    removes the images this project built as well
# Windows: .\scripts\cleanup.ps1
# It touches only this project. Your other Docker containers, volumes and images stay.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."

echo "This stops the lab and DELETES all collected blockchain data (data/clickhouse and this project's Docker volumes)."
read -r -p "Type yes to continue: " answer
[ "$answer" = "yes" ] || { echo "Cancelled."; exit 0; }

if [ "${1:-}" = "--images" ]; then
    docker compose down --volumes --remove-orphans --rmi local
else
    docker compose down --volumes --remove-orphans
fi

if [ -d data/clickhouse ]; then
    # On Linux the files belong to the container's user, so a plain rm can be refused.
    rm -rf data/clickhouse 2>/dev/null || {
        echo "Some files belong to the ClickHouse user. Your password is needed to delete them:"
        sudo rm -rf data/clickhouse
    }
fi
echo "Done. Start again with ./scripts/start.sh"
