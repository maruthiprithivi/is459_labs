# AGENTS.md: guide for coding agents

You are probably helping one of two people:

- **A student** in IS459 Big Data Architecture (SMU) who wants to set up their laptop, run this week's lab, or fix an error. Most are new to Docker and the terminal, and about half use Windows.
- **An instructor or contributor** changing a lab. Read [docs/TEACHING-GUIDE.md](docs/TEACHING-GUIDE.md) as well.

This repository holds **code only**: lab scripts, the simulator, the Docker setup and guides. Lecture slides and answer keys are deliberately not here.

## Map

| Path | What it is | Notes for agents |
| --- | --- | --- |
| `README.md` | Student entry point | Keep it short; link out |
| `lab.sh`, `lab.ps1` | Launchers for the weekly labs (macOS/Linux, Windows) | Same subcommands in both. `lab.sh` must run on macOS's bash 3.2; `lab.ps1` on Windows PowerShell 5.1 |
| `docker-compose.yml` | Weekly lab services: `lab`, `sim`; `mongo` (profile `week03`), `kafka` (profile `week07`) | Compose project name `is459`; containers `is459-*` |
| `image/` | The one lab image (Python 3.12, JupyterLab, pandas, DuckDB, Polars, PySpark + Java 21, kafka-python…) | Library change = new image tag (see docs/CONTAINER.md) |
| `sim/` | FastAPI simulator on :8000: ShopLah stream/orders, RivalMart site/API, Coinbase replay (`/cb`), mini Kafka (`/kafka`) | Mounted read-only into the containers |
| `labs/lessonNN/` | Week N lab: `README.md` (steps, 5 questions), `stepN_*.py`, notebook | Steps write only to `data/lessonNN/` |
| `labs/selftest.py` | Runs every weekly step with small data | The definitive "does it work" check |
| `data/` | Student outputs, on the laptop | Git-ignored. Never delete it without asking |
| `labs/needs.py` | `need(path, week, step)`: the "run that step first" message | Use it in every step that reads another step's file |
| `docs/` | SETUP, LEARNING-PATH (generated), TROUBLESHOOTING, ARCHITECTURE, CONTAINER, TEACHING-GUIDE | |
| `tools/lab_docs.py` | Regenerates the connections, diagram and command table in each lab README, `docs/ARCHITECTURE.md` and `docs/LEARNING-PATH.md` | Edit them there, not in the READMEs |
| `playground/` | Week 6 and 7 exercises that run in the browser | Runs `sim/kafka.py`, `labs/lesson07/minikafka.py` and `labs/lesson06/minihdfs.py` unchanged. After changing any of them, run `python3 tools/test_playground.py` |
| `site/`, `tools/build_site.py` | The student website, built from the lab READMEs and `docs/` into `_site/` (git-ignored) | Edit the Markdown, not the pages. See [site/README.md](site/README.md) |
| `tools/site_output.py`, `tools/site_diagrams.mjs` | Refresh the sample output (values blanked) and the drawn diagrams on the website | Run after changing a step's output or a diagram |
| `tools/test_launchers.py` | Tests `lab.sh` and `lab.ps1` with a fake `docker` | Run after changing either launcher |
| `tools/check_links.py` | Checks every relative link in the Markdown files | Run before committing docs |
| `tools/pin_packages.py` | Writes `constraints.txt` (exact versions of the indirect Python packages) next to each `requirements.txt` | Run after changing a `requirements.txt` |
| `tools/scan_images.py` | Scans every Docker image for known vulnerabilities | Exceptions need a reason in `tools/grype.yaml` |
| `projects/` | Three standalone Docker labs, independent of the weekly labs | See [projects/AGENTS.md](projects/AGENTS.md) |

Week numbers and folders match: Week 7 is `labs/lesson07/`. The launcher takes the week number: `./lab.sh step 7 1` runs `labs/lesson07/step1_*.py` inside the `lab` container.

## Helping a student set up the right lab

Work out three things first: their **operating system**, the **week**, and whether they've **done setup before**. Then give commands for their system only.

| Situation | macOS / Linux | Windows (PowerShell) |
| --- | --- | --- |
| First time | `./lab.sh setup` | `powershell -NoProfile -ExecutionPolicy Bypass -File .\lab.ps1 setup` |
| A new week | `./lab.sh update` then `./lab.sh start` | `.\lab.ps1 update` then `.\lab.ps1 start` |
| Week 3 (needs MongoDB) | `./lab.sh start 3` | `.\lab.ps1 start 3` |
| Week 7 real broker (optional) | `docker compose --profile week07 up -d` | same |
| Run a step | `./lab.sh step <week> <n> [options]` | `.\lab.ps1 step <week> <n> [options]` |
| Catch up on a missed week | `./lab.sh week <week>` | `.\lab.ps1 week <week>` |
| Verify everything (own test data) | `./lab.sh check` | `.\lab.ps1 check` |
| Diagnose | `./lab.sh doctor` | `.\lab.ps1 doctor` |

Order matters inside a week: later steps read files earlier steps wrote (for example Week 5 reads Week 1's `data/lesson01/events.parquet`, so Week 1 step 1 must have run). Each step's docstring says what it reads, a step that is missing its input names the step to run first, and [docs/LEARNING-PATH.md](docs/LEARNING-PATH.md) shows the links between weeks.

Standalone projects start from their own folder (`cd projects/<name>`), with their own scripts. They share ports with the weekly labs, so stop one before starting another.

## Troubleshooting playbook

1. **Ask for (or run) the doctor report**: `./lab.sh doctor` / `.\lab.ps1 doctor`. It shows Docker and Compose versions, engine OS/arch/memory, container states, who owns each port, the simulator health check and recent logs.
2. **Read it top-down** and match the first problem:

| Doctor shows | Meaning | Fix |
| --- | --- | --- |
| `docker version` fails or `engine` missing | Docker Desktop not running | Start Docker Desktop, wait for *Engine running* |
| `os=windows` | Docker in Windows-containers mode | Docker icon › Switch to Linux containers |
| `mem=` under about 3.5 GB | Too little memory for Spark/Week 1 | Raise Docker memory (macOS Settings › Resources; Windows `.wslconfig`, see docs/SETUP.md) |
| A port owned by `program …` or a non-`is459-` container | Port clash | Stop that program/project, or remap the left port in `docker-compose.yml` |
| `is459-sim` not healthy, `(sim not reachable)` | Simulator crashed or still starting | `docker compose logs sim --tail 40`; usually a Python error in `sim/` after a bad edit or a stale image |
| Containers `Exited (137)` | Out of memory | More Docker memory; Week 1: `--events 200000` |
| `not a git checkout` | Downloaded as ZIP | `update` won't work; download a fresh ZIP each week |

3. **Common errors outside the doctor**: PowerShell "running scripts is disabled", `permission denied: ./lab.sh`, `ModuleNotFoundError` (stale image: `update`), `git pull` conflicts. All are in [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md); link the matching section rather than improvising.
4. **Confirm the fix** with `./lab.sh check`, which should end `All lab steps passed.`

Prefer fixes that don't touch files in the repo. If a student must edit `docker-compose.yml` (for a port), show the one-line change and tell them `git stash` will be needed before the next `update`.

## Rules

- **Never write answers to the lab questions** into this repository, a README, code comments or a commit. Help a student understand how to find a number in their output; don't hand them the number for graded discussion.
- **Don't change seeds, sample sizes or default arguments** in step scripts: every laptop must print the same numbers, and the class discussion depends on them. Add a new option instead.
- **Don't add slides, lecture decks or instructor material** here.
- **Keep both platforms working.** A change to `lab.sh` needs the same change in `lab.ps1`. In docs, give the macOS and Windows command side by side. Paths inside the container always use forward slashes.
- **Commands must be one line.** No `\` or backtick continuations in student-facing commands: they break when pasted into the other shell.
- **Windows scripts (`.ps1`, `.bat`) are plain ASCII.** Windows PowerShell 5.1 misreads other characters, and a long dash can stop the script from running.
- **Ports bind to `127.0.0.1`** in every compose file.
- **Don't delete `data/` or Docker volumes** without telling the student exactly what will be lost and getting a yes.
- **Pinned versions stay pinned** (images by tag or digest, Python packages by exact version, GitHub Actions by commit). Move a pin only for a security fix or a feature a lab needs, and run every check afterwards.

## Verifying a change

```bash
python3 tools/check_links.py                                   # Markdown links resolve
python3 tools/test_launchers.py                                # lab.sh and lab.ps1 (no Docker needed)
python3 -m compileall -q labs sim tools                        # Python parses
pip install -r site/requirements.txt && python3 tools/build_site.py   # the website builds and its links work
python3 tools/pin_packages.py --check                          # indirect Python packages are pinned (needs uv)
python3 tools/scan_images.py                                   # no fixable serious vulnerability in our images (needs Docker)
docker compose config -q                                       # weekly compose file is valid
for d in projects/*/; do (cd "$d" && docker compose config -q); done
./lab.sh check                                                 # every weekly step runs (needs Docker)
python3 tools/lab_docs.py && git diff --stat                   # regenerated docs are committed
```

Without Docker, the weekly steps also run natively: install `image/requirements.txt` (plus Java 21 for Weeks 5 and 8), start the simulator with `uvicorn sim.app:app --port 8000`, and run `SIM_URL=http://127.0.0.1:8000 python labs/selftest.py`.

CI runs on every pull request, on `main`, and every Monday. `.github/workflows/ci.yml` checks the files, tests the launchers on macOS and Windows, and builds, starts, verifies and scans the standalone projects. `.github/workflows/image.yml` builds the lab image on an Intel/AMD and an ARM machine, walks the student path in it (every step, Week 3 with MongoDB, a real Kafka broker) and scans it. Only `main` publishes to GHCR, and only when `image/` changed: each new image is an 800 MB download for every student.
