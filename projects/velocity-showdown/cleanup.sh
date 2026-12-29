#!/usr/bin/env bash
# Remove Velocity Showdown's containers, collected data and built images.
# It touches only this project. Your other Docker containers, volumes and images stay.
set -euo pipefail
cd -- "$(dirname -- "$0")"
echo "==> Velocity Showdown: cleanup"
echo "This stops the lab and DELETES all collected events."
read -rp "Continue? [y/N] " confirm
[[ "$confirm" =~ ^[Yy]$ ]] || { echo "Cancelled."; exit 0; }
docker compose down --volumes --remove-orphans --rmi local
echo "==> Done. Run ./quickstart.sh to start fresh."
