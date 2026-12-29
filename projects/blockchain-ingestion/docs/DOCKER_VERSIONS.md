# Docker image versions

| Service | Image | Why this version |
|---|---|---|
| ClickHouse | `clickhouse/clickhouse-server:26.8-alpine` | Long-term support (LTS) release. The tag follows its security fixes |
| Collector | `python:3.12-slim-trixie` | Same base as the weekly lab image, so there is less to download |
| Dashboard | `node:24-alpine` | Long-term support (LTS) release |

Python packages are pinned in `collector/requirements.txt`, and the packages they need in `collector/constraints.txt`. Node packages are pinned in `dashboard/package-lock.json`.

## Why we pin versions

1. **It keeps working.** With `latest`, a lab that worked on Monday can break on Tuesday because someone else released a new version.
2. **Everyone sees the same thing.** The same build runs on every laptop.
3. **Updates are a decision.** You change one version, test it, then commit it.

Pinning has a cost: a pinned version also keeps its security holes. So the images are scanned every week, and a pin moves when a serious fix comes out.

## How to update a version

1. Change the tag in `docker-compose.yml` or in the `Dockerfile`. For a Python package, edit `collector/requirements.txt`, then run `python3 tools/pin_packages.py` from the repository root.
2. Rebuild and check the whole pipeline (Windows: `start.ps1` and `verify.ps1`):
   ```bash
   docker compose build --pull
   ./scripts/start.sh
   ./scripts/verify.sh
   ```
3. Scan the result from the repository root: `python3 tools/scan_images.py projects/blockchain-ingestion`
4. Add a line to the history below.

Your collected data in `data/clickhouse/` stays when ClickHouse moves to a newer version. Going back to an older version may not work: start again with `cleanup`, which deletes the data.

## History

| Date | Change | Reason |
|---|---|---|
| 2026-12-29 | ClickHouse 25.10 → 26.8 LTS, Python 3.11 → 3.12, Node 22 → 24, all Python packages | The old versions no longer got security fixes. Two unused packages (`web3`, `solana`) removed |
| 2026-01-12 | ClickHouse 24.1.8 → 25.10 | API compatibility and a different JSON response format |
| 2025 | ClickHouse `latest` → 24.1.8 | First pinned version |

## If something breaks after an update

- Rebuild without the cache: `docker compose build --no-cache`, then `docker compose up -d`. This leaves your other Docker projects alone.
- Read the logs: `docker compose logs clickhouse --tail 40`.
- Look for breaking changes in the [ClickHouse changelog](https://clickhouse.com/docs/whats-new/changelog) and the [Node.js release schedule](https://nodejs.org/en/about/previous-releases).
