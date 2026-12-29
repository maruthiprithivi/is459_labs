# Troubleshooting

Start here: run the doctor. It checks Docker, ports, containers and the simulator, and prints a report.

| macOS | Windows |
| --- | --- |
| `./lab.sh doctor` | `.\lab.ps1 doctor` |

Find your error below. If it isn't here, post the doctor report, the command you ran and the full error in the course Slack.

## Contents

- [Docker](#docker)
- [Windows](#windows)
- [macOS](#macos)
- [Ports](#ports)
- [Images and downloads](#images-and-downloads)
- [Running steps](#running-steps)
- [Week-specific](#week-specific)
- [Updating](#updating)
- [Standalone projects](#standalone-projects)
- [Start completely fresh](#start-completely-fresh)

## Docker

**`Cannot connect to the Docker daemon` / `error during connect` / "Docker is installed but not running"**
Docker Desktop isn't running. Open it and wait for *Engine running* (bottom-left of its window), then rerun.

**`docker: command not found` / `'docker' is not recognized`**
Docker Desktop isn't installed, or the terminal was opened before installing it. Install it ([SETUP.md](SETUP.md)), then open a **new** Terminal or PowerShell window.

**`docker compose` is not a docker command / `unknown shorthand flag: 'd'`**
Your Docker is too old (it only has the old `docker-compose`). Update Docker Desktop.

**A container keeps restarting, or exits with code 137**
It ran out of memory. Give Docker at least 4 GB (macOS: Settings › Resources; Windows: see [Windows memory](SETUP.md#windows)). Close other heavy apps. For Week 1, generate a smaller sale: `./lab.sh step 1 1 --events 200000`.

## Windows

### Windows: running scripts is disabled

`.\lab.ps1 : File ... cannot be loaded because running scripts is disabled on this system`

Run it this way, which allows it for this one command only:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\lab.ps1 setup
```

Or allow your own scripts permanently (no admin needed): `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. If the file came from a downloaded ZIP, also run `Unblock-File .\lab.ps1`.

**`WSL 2 installation is incomplete` / `WSL kernel needs updating`**
In PowerShell: `wsl --update`, then restart Docker Desktop. If WSL isn't installed at all: `wsl --install` (as administrator), then restart the laptop.

**"Virtualization is not enabled" / "Hardware assisted virtualization must be enabled"**
Virtualization is switched off in the laptop's firmware (BIOS/UEFI). Restart into the firmware settings (usually F2, F10 or Del at boot) and enable *Intel VT-x*, *AMD-V* or *SVM*. On a company laptop, ask your IT team.

**Docker says it is in Windows-containers mode / `no matching manifest for windows/amd64`**
Right-click the Docker icon › *Switch to Linux containers…*

**Files show `^M` or a step fails with `bad interpreter` inside the container**
Git converted line endings. The repository's `.gitattributes` prevents this for new clones; for an old clone run `git config core.autocrlf input`, delete the folder and clone again.

**It's very slow on Windows**
Keep the `is459_labs` folder on your local drive (for example `Documents`), not in OneDrive or on a network drive. Exclude the folder from real-time antivirus scanning if your policy allows.

## macOS

**`permission denied: ./lab.sh`**
The file lost its executable flag (common after downloading a ZIP). Run `bash lab.sh setup`, or fix it once with `chmod +x lab.sh`.

**"Docker.app is damaged" or it won't open on an Intel Mac**
You installed the Apple Silicon build. Download the *Intel* build instead.

**`zsh: command not found: docker` right after installing**
Open Docker Desktop once (it installs the command), then open a new Terminal window.

## Ports

**`Bind for 127.0.0.1:8000 failed: port is already allocated` (or 8888)**
Something else uses the port. Common culprits: another lab from `projects/` (they use 8000 too), a local Jupyter, or a dev server. The doctor's *ports* section names it.

- Another IS459 project: stop it from its folder with `docker compose down`.
- Your own program: stop it, or move the lab to other ports by editing the left-hand number in `docker-compose.yml`, for example `"127.0.0.1:8889:8888"`, and then open `http://localhost:8889`.

**The page at localhost:8888 or :8000 won't load**
Check the containers are up: `docker compose ps` should show `is459-lab` and `is459-sim` as *running* (sim as *healthy*). If not: `./lab.sh start`. On Windows, use `http://localhost:8888` rather than `127.0.0.1`.

## Images and downloads

**`manifest unknown` / `denied` / `not found` when pulling `ghcr.io/maruthiprithivi/is459-lab`**
The published image isn't reachable. `setup` then builds the same image on your laptop automatically (about 5 minutes). To do it by hand: `docker compose build lab`, then `docker compose up -d`.

**`Package 'openjdk-17-jre-headless' has no installation candidate` / `Build failed` during setup**
Your copy of the labs is from before this was fixed. Run `git pull` in the `is459_labs` folder (or download a fresh ZIP), then run `setup` again.

**`toomanyrequests: You have reached your unauthenticated pull rate limit`**
Docker Hub limits downloads per network, and the whole class shares the campus network. Sign in to Docker Desktop with a free Docker account, or use a phone hotspot for this one download. It affects MongoDB (Week 3), Kafka (Week 7) and the projects, so download them at home before class.

**Download stalls on campus Wi-Fi**
Try again later or on another network; Docker resumes partial downloads. `setup` downloads about 800 MB once.

**`no space left on device`**
Free some disk, then clean old Docker data: `docker system prune` (removes stopped containers and unused images; your `data/` folder is not touched).

## Running steps

**`The lab is not running. Start it with ./lab.sh start`**
Start the containers first.

**`service "lab" is not running`**
Same: `./lab.sh start`. If it was running and stopped, `docker compose logs lab --tail 40` shows why.

**`ModuleNotFoundError` inside the container**
Your image is older than the labs. Run `./lab.sh update` (it runs `git pull` and pulls the new image), then `./lab.sh start`.

**`This step reads data/..., which Week 1 step 1 makes`**
Steps build on each other. Run the command the message shows, then your step again. To run a whole week in order: `./lab.sh week 1` (Windows: `.\lab.ps1 week 1`).

**`Connection refused` to `http://sim:8000`**
The simulator isn't healthy yet, or crashed. `docker compose logs sim --tail 40`, then `./lab.sh start`.

**Linux: `Permission denied` when you change or delete files in `data/`**
The container writes them as root. Take them over with `sudo chown -R $USER data`. macOS and Windows don't have this problem.

**My numbers don't match my neighbour's**
You may have made the data with a different `--events` value. Run Week 1 step 1 again without options. Every dataset is seeded, so the numbers should match, apart from Week 2 step 1 (live prices) and the timings in Weeks 5 and 8 (your CPU). Rerun the earlier steps of that week in order: later steps read files the earlier ones wrote in `data/`.

## Week-specific

| Week | Symptom | Fix |
| --- | --- | --- |
| 1 | Step 1 slow or killed | `./lab.sh step 1 1 --events 200000` |
| 2 | Step 1 prints `live API not available` | The real Coinbase API wasn't reachable (Wi-Fi, firewall). The lab still works; your step 1 numbers come from the recording. |
| 2 | `429 Too Many Requests` | Expected in step 3: it's the lesson. Elsewhere, wait a second and rerun. |
| 3 | Step 2 prints `Could not reach MongoDB` | Start with `./lab.sh start 3` (Windows: `.\lab.ps1 start 3`). Without MongoDB the step uses an in-memory stand-in, which is fine for class. |
| 5, 8 | http://localhost:4040 (the Spark UI) doesn't open | It only exists while a Spark step runs. Run `./lab.sh step 5 1 --hold` (Windows: `.\lab.ps1 step 5 1 --hold`) and open it before you press Enter. |
| 5, 8 | `Java gateway process exited` | Not enough memory for Spark: give Docker 4 GB or more, close other apps, rerun. |
| 6 | A DataNode stays dead | Step 2 kills one on purpose. Rerun step 1 to rebuild the cluster, or revive it: `docker compose exec lab python labs/lesson06/hdfs.py revive dn2` (use the name step 2 printed). |
| 7 | `The mini cluster has no 'orders' topic yet` | The mini cluster lives in memory, so `stop`, a restart or `check` empties it. Run step 1 again. |
| 7 | Results differ after rerunning step 2 or 3 | The mini cluster keeps state between runs. Run steps 1, 2 and 3 again in order: step 1 resets the cluster. |
| 7 | Real broker: `NoBrokersAvailable` | Start it first: `docker compose --profile week07 up -d`, wait 20 seconds. |

## Updating

**`git pull` says "Your local changes would be overwritten"**
You edited a lab file. Keep your version aside, then update:

```bash
git stash          # puts your edits aside
git pull
git stash pop      # brings them back (fix any conflict it reports)
```

Or, if you don't need your edits: `git checkout -- labs` then `git pull`.

**Downloaded as a ZIP and want the new week**
Download a fresh ZIP. Copy your old `data/` folder into the new one if you want to keep earlier outputs.

## Standalone projects

The projects under `projects/` are separate Docker apps. Each folder has its own README and its own troubleshooting notes. Run them from their own folder, one at a time, and stop the weekly lab first (`./lab.sh stop`), because they share ports 8000, 8123 and 3001.

| Project | Its guide |
| --- | --- |
| velocity-showdown | [README](../projects/velocity-showdown/README.md#troubleshooting) |
| blockchain-ingestion | [docs/TROUBLESHOOTING.md](../projects/blockchain-ingestion/docs/TROUBLESHOOTING.md) |
| campusstream-agent-lab | [README](../projects/campusstream-agent-lab/README.md) and its `preflight` command |

## Start completely fresh

This deletes the lab containers and MongoDB's data, then starts again. Your `data/` folder stays unless you delete it yourself.

```bash
docker compose --profile week03 --profile week07 down --volumes
./lab.sh setup        # Windows: .\lab.ps1 setup
```
