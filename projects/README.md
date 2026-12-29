# Standalone projects

Self-contained Docker labs that sit beside the weekly course labs. Each folder has its own `docker-compose.yml` (or `compose.yaml`), its own README with macOS and Windows commands, and an architecture diagram. They don't share containers, images or data with the weekly labs or with each other.

| Project | Use it for | Start (macOS) | Start (Windows PowerShell) | Opens | Needs internet |
| --- | --- | --- | --- | --- | --- |
| [velocity-showdown](velocity-showdown/README.md) | Streaming demo: Solana, Bluesky and Wikipedia events through Kafka into ClickHouse; compare velocity live | `./quickstart.sh` | `.\quickstart.ps1` | http://localhost:3001 | Yes (live streams) |
| [blockchain-ingestion](blockchain-ingestion/README.md) | Ingestion project: Bitcoin and Solana blocks into ClickHouse with compression codecs, a FastAPI collector and a Next.js dashboard; 16 exercises | `./scripts/start.sh` | `.\scripts\start.ps1` | http://localhost:3001 | Yes (public RPC) |
| [campusstream-agent-lab](campusstream-agent-lab/README.md) | Guest lecture: ClickHouse plus a small local AI model that plans a query, runs it read-only and builds a dashboard | `bash lab.sh setup` | `.\lab.ps1 setup` | http://localhost:8090 | First run only (1.1 GB model) |

Check that a project works before class: `./verify.sh` (velocity-showdown), `./scripts/verify.sh` (blockchain-ingestion) or `bash lab.sh postflight` (campusstream-agent-lab). Windows has the same scripts ending in `.ps1`. Which project fits after which week: [the learning path](../docs/LEARNING-PATH.md#after-the-weekly-labs-the-projects).

If PowerShell refuses to run a script, prefix it: `powershell -NoProfile -ExecutionPolicy Bypass -File .\<script>.ps1`.

## Run one at a time

| Port | Weekly labs | velocity-showdown | blockchain-ingestion | campusstream |
| --- | --- | --- | --- | --- |
| 8000 | simulator | collector | collector | |
| 8888 | JupyterLab | | | |
| 3001 | | dashboard | dashboard | |
| 8123, 9000 | | ClickHouse | ClickHouse | |
| 9092, 8080 | | Kafka, Kafka UI | | |
| 8090 | | | | app |

Stop whatever is running before you start something else: `./lab.sh stop` at the repository root for the weekly labs, `docker compose down` inside a project folder. All ports bind to `127.0.0.1` (your laptop only).

## Architecture diagrams

- Velocity Showdown: [README › Architecture](velocity-showdown/README.md#architecture)
- Blockchain ingestion: [README › Architecture Diagram](blockchain-ingestion/README.md#architecture-diagram) and [docs/ARCHITECTURE.md](blockchain-ingestion/docs/ARCHITECTURE.md)
- CampusStream: [ARCHITECTURE.md](campusstream-agent-lab/ARCHITECTURE.md) (production and local-lab SVGs)

## Where they came from

These were separate repositories, consolidated here in November 2026. The originals keep their full commit history.

| Folder | Original repository | Taken from |
| --- | --- | --- |
| `velocity-showdown/` | [big_data_architecture_streaming](https://github.com/maruthiprithivi/big_data_architecture_streaming) | `main` at commit `140aa18` |
| `blockchain-ingestion/` | [big_data_architecture](https://github.com/maruthiprithivi/big_data_architecture) (root, without the committed `node_modules/`) | `main` at commit `2b07e9b` |
| `campusstream-agent-lab/` | [big_data_architecture › labs/campusstream-agent-lab](https://github.com/maruthiprithivi/big_data_architecture/tree/main/labs/campusstream-agent-lab), the newer copy of [campusstream-agent-lab](https://github.com/maruthiprithivi/campusstream-agent-lab) | `main` at commit `2b07e9b` |

Changes made while consolidating: ports bound to `127.0.0.1`; compose project names set; Windows start and cleanup scripts added to blockchain-ingestion, which now also starts without a `.env` file; links point to this repository.
