# Velocity Showdown · IS459

A one-command Docker Compose lab that streams live data from three public sources into Kafka and ClickHouse — letting students see event-velocity differences in real time.

> Part of [is459_labs](../../README.md). From the repository root: `cd projects/velocity-showdown`. It runs on its own; stop the weekly lab first (`./lab.sh stop`, Windows `.\lab.ps1 stop`) because both use port 8000. Needs internet: the three sources are live public streams.

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (macOS, Windows, or Linux)
- Docker Compose v2 (bundled with Docker Desktop)

> **Windows note:** Docker Desktop must be running before you execute any commands. WSL 2 backend is recommended.

## Quick Start

**macOS / Linux (bash):**

```bash
./quickstart.sh          # builds and starts all containers
# open http://localhost:3001 — click ▶ Start Collection
```

**Windows (CMD):**

```cmd
quickstart.bat
```

**Windows (PowerShell):**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\quickstart.ps1
```

**Or use Docker Compose directly (any platform):**

```bash
docker compose up --build -d
```

Then open <http://localhost:3001> and click **Start Collection** when the broker shows connected.

**Check that everything works** (about 1 minute; run it once before class):

| macOS / Linux | Windows (PowerShell) |
|---|---|
| `./verify.sh` | `powershell -NoProfile -ExecutionPolicy Bypass -File .\verify.ps1` |

It sends a test event through Kafka into ClickHouse, then checks each live stream and tells you which ones your network can reach.

---

## Architecture

```mermaid
graph TB
    subgraph Sources["Public Data Sources — no auth required"]
        S1["Solana RPC\na few slots/sec\nprotocol: HTTP RPC polling"]
        S2["Bluesky Jetstream\ntens of posts/sec\nprotocol: WebSocket"]
        S3["Wikipedia SSE\n1 or 2 edits/sec\nprotocol: Server-Sent Events"]
    end

    subgraph Stack["Docker Compose Stack (one command: docker compose up --build -d)"]
        subgraph Collector["Collector  :8000  (FastAPI)"]
            P[Producer]
            META["/kafka-meta\n/clickhouse-stats\n/clickhouse-storage"]
        end

        K["Kafka 4.4.0\nKRaft — no ZooKeeper\n:9092"]
        KUI["Kafka UI\n:8080"]

        subgraph ConsumerSvc["Consumer (clickhouse-sink group)"]
            C[Kafka Consumer\nmicro-batch INSERT]
        end

        CH["ClickHouse 26.8 LTS\nvelocity_lab.events\n:8123"]
        DASH["Dashboard\nnginx + vanilla JS\n:3001"]
    end

    subgraph Browser["Student Browser"]
        UI[Dashboard UI\nVelocity meters\nKafka Anatomy\nClickHouse Storage\nQuery Lab]
    end

    S1 & S2 & S3 --> P
    P -->|produce| K
    K --> KUI
    K --> C
    C -->|INSERT| CH
    META -.->|admin API| K
    META -.->|HTTP query| CH
    DASH --> UI
    UI -->|"GET /status\nGET /kafka-meta\nGET /clickhouse-stats"| META
```

---

## Services

| Service | Port | Purpose |
|---|---|---|
| Dashboard | [3001](http://localhost:3001) | Live velocity dashboard — start here |
| Kafka UI | [8080](http://localhost:8080) | Browse topics, partitions, consumer lag |
| ClickHouse | [8123](http://localhost:8123/play) | Columnar DB — run SQL in the browser |
| Collector API | [8000](http://localhost:8000/docs) | FastAPI producer — `/docs` for Swagger UI |

---

## Student Experiment Scenarios

### 1. Compare streaming protocols
The three sources each use a different protocol — HTTP RPC polling (Solana), WebSocket (Bluesky), SSE (Wikipedia). Notice how each is implemented in `collector/main.py`.

### 2. Observe consumer lag
Open Kafka UI → Consumers → `clickhouse-sink` and set **Refresh rate** to a few seconds. Click Start Collection and watch the lag metric: it shows how many messages the consumer is behind the producer. Then run `docker compose stop clickhouse`, watch the lag grow, and run `docker compose start clickhouse`: the consumer catches up and no events are lost.

### 3. Stop one source
Use the **Student Lab** panel on the dashboard → Per-Source Stream Controls. Stop Bluesky and watch the velocity bars and Relative Velocity ratio update in real time.

### 4. Query the live data
Open the **Query Lab** panel and click any pre-built query. Results come directly from ClickHouse via its HTTP interface — no driver needed.

### 5. Velocity ratio
The Relative Velocity panel shows a log-scale bar chart. Compare Bluesky with Wikipedia and with Solana. Your numbers depend on the time of day. On a linear scale the slowest stream would be almost invisible, which is why this chart uses a log scale.

---

## Cleanup

**macOS / Linux:**

```bash
./cleanup.sh    # stops containers, deletes the collected data and this project's built images
```

**Windows (CMD):**

```cmd
cleanup.bat
```

**Windows (PowerShell):**

```powershell
.\cleanup.ps1
```

**Or manually:**

```bash
docker compose down --volumes --remove-orphans
docker compose down --rmi local
```

> **Storage guard:** Collection auto-pauses if ClickHouse disk usage exceeds 5 GB (configurable via `STORAGE_LIMIT_GB` env var in `.env`). ClickHouse also deletes events after 4 hours (the `TTL` in `clickhouse-init/01-schema.sql`).

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `port is already allocated` (8000, 8080, 8123, 9092 or 3001) | Another lab is running. Stop the weekly lab (`./lab.sh stop` or `.\lab.ps1 stop` at the repo root) and any other project (`docker compose down` in its folder). |
| Dashboard says the broker is disconnected | Kafka takes 20 to 40 seconds to start. Wait, then refresh. `docker compose logs kafka --tail 30` shows progress. |
| A source shows 0 events/sec | That public stream is unreachable from your network (campus firewalls sometimes block WebSockets). The other sources keep working. |
| PowerShell won't run `quickstart.ps1` | `powershell -NoProfile -ExecutionPolicy Bypass -File .\quickstart.ps1` |
| Containers exit with code 137 | Give Docker at least 4 GB of memory. |

More help for Docker itself: [docs/TROUBLESHOOTING.md](../../docs/TROUBLESHOOTING.md) at the repository root.

---

## Platform Support

| Platform | Status | Script |
|---|---|---|
| macOS | Supported | `./quickstart.sh` / `./cleanup.sh` |
| Windows (CMD) | Supported | `quickstart.bat` / `cleanup.bat` |
| Windows (PowerShell 5.1 and 7) | Supported | `.\quickstart.ps1` / `.\cleanup.ps1` |
| Linux | Supported | `./quickstart.sh` / `./cleanup.sh` |

All application code runs inside Docker containers and is fully platform-independent. The helper scripts simply wrap `docker compose` commands for convenience.
