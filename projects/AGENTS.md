# projects/: notes for agents

Each folder here is an independent Docker app with its own compose file, README, scripts and tests. Treat each as its own small repository:

- Work and run commands **from inside the project folder**. Nothing here is started by the root `docker-compose.yml`, `lab.sh` or `lab.ps1`.
- They share host ports with the weekly labs and with each other (8000, 3001, 8123, 9000). Before starting one, stop the others: `./lab.sh stop` at the root, `docker compose down` in a project folder. `projects/README.md` has the port table.
- macOS and Windows scripts exist for every start/stop action; keep them in step when you change one.

| Folder | Stack | Start | Health check | Tests |
| --- | --- | --- | --- | --- |
| `velocity-showdown/` | Kafka 4.4 (KRaft), Kafka UI, ClickHouse 26.8, FastAPI collector + consumer, nginx dashboard | `./quickstart.sh` / `.\quickstart.ps1` | `./verify.sh` / `.\verify.ps1` | `tests/` (in-memory Kafka) |
| `blockchain-ingestion/` | ClickHouse 26.8, FastAPI collector (Bitcoin, Solana public RPC), Next.js dashboard | `./scripts/start.sh` / `.\scripts\start.ps1` | `./scripts/verify.sh` / `.\scripts\verify.ps1` | `collector/tests/` (fake APIs) |
| `campusstream-agent-lab/` | llama.cpp server (local model), ClickHouse 26.8, Python app | `bash lab.sh setup` / `.\lab.ps1 setup` | `lab.sh postflight` (runs `verify.py`) | `tests/`, see `TESTING.md` |

`blockchain-ingestion` reads defaults from `.env.example`; a `.env` file is optional and overrides them. Never commit a `.env`.
