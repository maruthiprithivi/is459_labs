# The IS459 Lab Container

Students download one image in Week 1 and use it for every lab in the term.

## The image

| | |
|---|---|
| Name | `ghcr.io/maruthiprithivi/is459-lab:2026.1` (also tagged `latest`) |
| Base | `python:3.12-slim-trixie` (Debian 13, the current stable release) |
| Platforms | linux/amd64 and linux/arm64 (Intel, AMD and Apple Silicon) |
| Size | about 800 MB to download, 2 to 3 GB on disk (Java and Spark are most of it) |
| Built by | `.github/workflows/image.yml` when `image/` changes on `main` |

What is inside (pinned in `image/requirements.txt`; the packages they need are pinned in `image/constraints.txt`):

| Purpose | Packages |
|---|---|
| Notebooks | jupyterlab 4.6.6, nbformat 5.11.1 |
| Data | pandas 3.1.1, pyarrow 26.0.1, polars 2.1.0, duckdb 2.0.0 |
| Collection | requests 2.34.2, httpx 0.28.1, parsel 1.12.1, Scrapy 2.20.0 |
| Simulator | fastapi 0.162.2, uvicorn 0.54.0, sse-starlette 3.7.0 |
| Documents (Week 3) | pymongo 4.19.0, mongomock 4.3.0 |
| Charts (Week 4) | matplotlib 3.11.2 |
| Spark (Weeks 5 and 8) | pyspark 4.3.0, with openjdk-21-jre-headless from apt |
| Kafka client (Week 7, optional real broker) | kafka-python 2.3.3 |
| Linux tools | curl, less, nano, tree, jq, procps, tini |

## The services

`docker-compose.yml` starts the same image twice, plus MongoDB in Week 3 and an optional Kafka broker in Week 7:

| Service | What it runs | Port (laptop only) |
|---|---|---|
| `lab` | JupyterLab with no token; students run step scripts here | 127.0.0.1:8888 |
| `sim` | `uvicorn sim.app:app`: the ShopLah event stream and orders queue, the RivalMart website and API | 127.0.0.1:8000 |
| `lab` (Spark UI) | Shown only while a Spark step runs (Weeks 5 and 8) | 127.0.0.1:4040 |
| `mongo` | `mongo:8.0`, profile `week03` only; data in the `mongo-data` volume | 127.0.0.1:27017 |
| `kafka` | Apache Kafka 4.4.0 in KRaft mode, profile `week07` only (optional), built on first use from [`projects/velocity-showdown/kafka/`](../projects/velocity-showdown/kafka/Dockerfile); `kafka:9092` inside the network | 127.0.0.1:29092 |

Inside the network, the lab reaches the simulator at `http://sim:8000` (the `SIM_URL` variable). Ports bind to 127.0.0.1 so nobody else on campus Wi-Fi can reach a student’s Jupyter.

Folders mounted from the laptop:

- `labs/` holds the code; `git pull` updates it each week.
- `data/` holds outputs, which survive `docker compose down`.
- `sim/` is mounted read-only.

## The simulator (`sim/`)

| Route | Used in | Behaviour |
|---|---|---|
| `/shoplah/products.json` | Week 1 | 79 products with stock levels |
| `/shoplah/stream?rate=` | Week 1 | Server-sent events in bursts, like a flash sale |
| `/cb/products`, `/cb/products/{id}/ticker`, `/candles`, `/trades` | Week 2 | Replay of the Coinbase Exchange public API (`sim/coinbase.py`, data in `sim/replay/coinbase_snapshot.json`): real 15-minute candles for BTC, ETH and SOL, a generated trade tape, cursor pages of 100 (`CB-AFTER`), 10 requests/s with a burst of 15, then 429. `/cb/reset` refills the limit |
| `/robots.txt` | Lecture demo | Blocks `/rival/admin/` and `/rival/cart`; `Crawl-delay: 1` |
| `/rival/catalogue?page=` | Lecture demo | 12 products per page, prices in three formats, a “Next” link |
| `/rival/product/{slug}` | Lecture demo | Detail table: SKU, category, price, availability, rating |
| `/rival/api/products` | Week 3 | Needs `X-Api-Key: is459-student`; cursor pages; 5 requests/s, then 429 with `Retry-After` |
| `/kafka/...` | Week 7 | A mini Kafka cluster: `/reset`, `/topics`, `/describe?topic=`, `/broker/{id}/stop` and `/start`, `/produce`, `/join`, `/leave`, `/assignment`, `/poll`, `/commit`, `/lag?group=`, `/group/{group}/delete`. Three brokers, murmur2 key partitioning, range assignor, leader election from the ISR |
| `/shoplah/orders?offset=&limit=` | Week 3 | The orders topic after the sale: 4,635 messages with offsets and arrival times, among them duplicates, late events, events out of order and poison messages |

All data is generated from fixed seeds, so every student sees the same products and every lab answer can be checked.

## Releasing a new image version

1. Pin the new library in `image/requirements.txt`, then run `python3 tools/pin_packages.py` (needs `pip install uv`). It updates `image/constraints.txt`.
2. Change the tag in `docker-compose.yml` and in `.github/workflows/image.yml` (`2026.1` → `2026.2`).
3. Open a pull request. CI builds the image for Intel/AMD and for ARM laptops, runs every lab in it and scans it. Nothing is published yet.
4. Merge. CI does the same again on `main`, then publishes the two images it tested under one tag.
5. Tell students: `./lab.sh update` (Windows: `.\lab.ps1 update`).

Avoid changing versions mid-term unless a lab needs it. Each new version is another 800 MB download for students on slow connections.

## Keeping it safe

- **Supported versions.** Debian 13, Python 3.12 and Java 21 all still get security fixes. The build installs Debian's latest ones.
- **Exact versions.** Every Python package is pinned, including the indirect ones. `tools/pin_packages.py` skips anything published in the last 7 days, because most hijacked packages are found within days. GitHub Actions are pinned to a commit.
- **Scanned before publishing.** `tools/scan_images.py` checks every image the labs use, MongoDB and Kafka included. In an image we build, a high or critical vulnerability that has a fix stops the release. In an image others publish (MongoDB, ClickHouse) it is a warning, because only a newer tag can fix it. Anything known to be exploited stops the release in both. The exceptions, each with a reason, are in `tools/grype.yaml`.
- **Less Spark.** `image/slim_spark.py` removes the parts of Spark that no lab uses (Hive, Kubernetes, YARN, Spark Connect) and patches the libraries in `image/spark-jars.txt`. The build stops with a message if a new Spark version no longer matches.
- **Checked every Monday.** Both workflows test and scan again, and GitHub emails you if one fails. If the lab image needs a fix, open **Actions › Test and publish the lab image › Run workflow** on `main`, then tell students to run `update`.
- **Reachable only from the laptop.** Ports bind to 127.0.0.1, and Jupyter refuses any name other than `localhost`. Jupyter has no password and runs as root inside its container, so never publish its port to a network.

## Adding services for later weeks

Put heavier services behind a compose profile, so Week 1 stays light:

MongoDB (Week 3) and Kafka (Week 7) already work this way. The Kafka service has two listeners: `INTERNAL://kafka:9092` for the lab container and `EXTERNAL://localhost:29092` for tools on the laptop. Students run `docker compose --profile week07 up -d` in that week only, and only if they want the real broker. MongoDB uses the official image. Kafka uses the official release on a newer Java, because the official image still has two critical vulnerabilities. The lab image stays the single place for Python libraries.

## One-time setup for the course owner

1. The public GitHub repository is `maruthiprithivi/is459_labs`.
2. In the repository settings, allow GitHub Actions to write packages. The workflow then publishes to GHCR.
3. After the first run, open the package on GitHub and set its visibility to **Public**, so students can pull without logging in. The last step of the workflow fails until you do; re-run it afterwards.
4. On a clean laptop, test with `./lab.sh setup && ./lab.sh check` (Windows: `.\lab.ps1 setup` then `.\lab.ps1 check`).

Fallback: if the registry is unavailable, `docker compose up -d --build` builds the same image locally from `image/` in about 5 minutes.
