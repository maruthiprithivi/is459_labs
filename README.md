# IS459 Big Data Architecture: Labs

All the hands-on code for IS459 at SMU in one place. Every lab runs on your own laptop in Docker, on **macOS or Windows**. You don't need a cloud account for these labs.

| You want to… | Go to |
| --- | --- |
| Set up your laptop (do this before Week 1) | [docs/SETUP.md](docs/SETUP.md) |
| Run this week's lab | [The weekly labs](#the-weekly-labs) below |
| See how the weeks build on each other, or catch up | [docs/LEARNING-PATH.md](docs/LEARNING-PATH.md) |
| Fix an error | [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) |
| See how each lab fits together | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| Try the bigger standalone labs | [projects/](projects/README.md) |
| Get help from a coding agent (Claude, Codex, Copilot…) | Point it at [AGENTS.md](AGENTS.md) |

## Quick start

Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) and [Git](https://git-scm.com/downloads), start Docker Desktop, then:

**macOS (Terminal)**

```bash
git clone https://github.com/maruthiprithivi/is459_labs.git
cd is459_labs
./lab.sh setup
```

**Windows (PowerShell)**

```powershell
git clone https://github.com/maruthiprithivi/is459_labs.git
cd is459_labs
powershell -NoProfile -ExecutionPolicy Bypass -File .\lab.ps1 setup
```

`setup` checks Docker, downloads the lab image (about 800 MB, once), starts it and waits until it's ready. Then open **http://localhost:8888** (JupyterLab) and **http://localhost:8000** (the simulators).

No Git? Use **Code › Download ZIP** on GitHub, unzip it, and open the `is459_labs` folder in Terminal or PowerShell.

## The weekly labs

One container serves every week. Each lab takes about **30 minutes of class**: 15 to 20 minutes running the steps, then 10 to 15 minutes discussing five questions you answer from your own output.

| Week | Lab | The story |
| --- | --- | --- |
| 1 | [The 5Vs of a flash sale](labs/lesson01/README.md) | ShopLah's 12.12 sale: a million events, one restock decision |
| 2 | [Collecting data from a real API](labs/lesson02/README.md) | Live crypto prices from the Coinbase public API (with a recorded replay) |
| 3 | [Queues, documents and a landing zone](labs/lesson03/README.md) | 4,635 order messages, some broken, duplicated, late or out of order |
| 4 | [From a data lake to a star schema](labs/lesson04/README.md) | Which region earned the most on 13 December? |
| 5 | [Spark on your laptop](labs/lesson05/README.md) | Test the Spark job locally before paying for EMR |
| 6 | [HDFS and MapReduce](labs/lesson06/README.md) | Store the click log in HDFS, lose a DataNode, count revenue per device |
| 7 | [Kafka topics, groups and failures](labs/lesson07/README.md) | Five teams need every order: Kafka, then a broken consumer and broker |
| 8 | [Tuning a slow Spark job](labs/lesson08/README.md) | The nightly sales report is late: find out why, then fix it |

Run a step with the launcher. The same command works on both systems; only the script name differs:

| | macOS | Windows |
| --- | --- | --- |
| Start the lab | `./lab.sh start` | `.\lab.ps1 start` |
| Week 3 (adds MongoDB) | `./lab.sh start 3` | `.\lab.ps1 start 3` |
| Run week 7, step 1 | `./lab.sh step 7 1` | `.\lab.ps1 step 7 1` |
| Run a whole week in order (to catch up) | `./lab.sh week 7` | `.\lab.ps1 week 7` |
| Check every lab works (your `data/` is not touched) | `./lab.sh check` | `.\lab.ps1 check` |
| Something's wrong | `./lab.sh doctor` | `.\lab.ps1 doctor` |
| Stop (your `data/` stays) | `./lab.sh stop` | `.\lab.ps1 stop` |
| Get next week's lab | `./lab.sh update` | `.\lab.ps1 update` |

Prefer plain Docker? `docker compose exec lab python labs/lesson07/step1_produce.py` does the same as `./lab.sh step 7 1`, in either shell. Or open JupyterLab, choose **File › New › Terminal**, and run `python labs/lesson07/step1_produce.py`.

After each step, the launcher prints the next command. If a step needs an earlier one, it tells you which.

Your outputs go to `data/` on your laptop, so they survive restarts, and later weeks use them: Weeks 5 and 6 read Week 1's sale, and Week 4 finds the orders you landed in Week 3.

## Standalone projects

Bigger, self-contained Docker labs used for guest lectures, demos and project ideas. Each has its own README, setup scripts for both systems, and an architecture diagram. Run **one at a time**: several use port 8000 like the weekly labs.

| Project | What it shows | Open |
| --- | --- | --- |
| [velocity-showdown](projects/velocity-showdown/README.md) | Three live public streams (Solana, Bluesky, Wikipedia) into Kafka and ClickHouse; compare their velocity | http://localhost:3001 |
| [blockchain-ingestion](projects/blockchain-ingestion/README.md) | Bitcoin and Solana data collected into ClickHouse, with a Next.js monitoring dashboard | http://localhost:3001 |
| [campusstream-agent-lab](projects/campusstream-agent-lab/README.md) | ClickHouse plus a small local AI model that plans queries and builds a dashboard, with its evidence shown | http://localhost:8090 |

## Repository map

```text
is459_labs/
├── README.md            you are here
├── AGENTS.md            guide for coding agents helping students or instructors (CLAUDE.md points to it)
├── lab.sh / lab.ps1     launchers for the weekly labs (macOS / Windows)
├── docker-compose.yml   the weekly lab services: lab (JupyterLab + Python), sim, and MongoDB/Kafka by profile
├── image/               the one lab image for the term (Dockerfile, pinned requirements)
├── sim/                 FastAPI simulator: ShopLah stream and orders, RivalMart, Coinbase replay, mini Kafka
├── labs/lessonNN/       one folder per week: README with steps and questions, step scripts, notebook
├── labs/selftest.py     runs every weekly step with small data, in a temporary folder (CI runs it too)
├── tools/               generates the lab docs, checks links, tests the launchers
├── data/                your outputs (git ignores it)
├── docs/                setup, learning path, troubleshooting, architecture, container and teaching guides
└── projects/            standalone labs, each runnable on its own
```

## Ground rules

- The shops, products, users and shop prices are fictional and generated on your laptop from fixed seeds, so everyone gets the same numbers. The exception is Week 2, which reads real crypto prices from the Coinbase public API (no account needed); it's a data exercise, not financial advice.
- Ports bind to `127.0.0.1`, so nobody else on campus Wi-Fi can reach your Jupyter.
- Stuck? Run `doctor`, then ask in the course Slack with the command you ran and the full output.
