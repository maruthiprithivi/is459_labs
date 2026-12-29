#!/usr/bin/env bash
# IS459 weekly labs launcher for macOS and Linux (Windows: use lab.ps1).
#
#   ./lab.sh setup          check Docker, download or build the image, start, wait until ready
#   ./lab.sh start [WEEK]   start the lab; week 3 also starts MongoDB
#   ./lab.sh step WEEK N    run step N of that week's lab, e.g.  ./lab.sh step 7 1
#   ./lab.sh week WEEK      run all of a week's steps in order, e.g. to catch up on a week you missed
#   ./lab.sh check          run every lab step quickly on test data (your data/ is not touched)
#   ./lab.sh doctor         print a diagnostic report to paste when asking for help
#   ./lab.sh stop           stop the containers (your data/ folder stays)
#
# Written for the bash 3.2 that ships with macOS: no associative arrays, no mapfile.
set -euo pipefail
cd -- "$(dirname -- "$0")"

LAB_PORTS="8000 8888 4040"
say()  { printf '%s\n' "$*"; }
ok()   { printf 'PASS  %s\n' "$*"; }
warn() { printf 'WARN  %s\n' "$*" >&2; }
fail() { printf 'FAIL  %s\n' "$*" >&2; printf '      More help: docs/TROUBLESHOOTING.md, or run ./lab.sh doctor\n' >&2; exit 1; }

usage() {
  sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'
  exit "${1:-0}"
}

week_dir() {  # 7 -> labs/lesson07
  case "$1" in ''|*[!0-9]*) fail "WEEK must be a number from 1 to 8, got '$1'." ;; esac
  local d; d=$(printf 'labs/lesson%02d' "$((10#$1))")
  [ -d "$d" ] || fail "No lab for week $1 (looked for $d)."
  printf '%s' "$d"
}

port_owner() {  # prints a short description of whatever listens on a port, or nothing
  local p="$1" c
  c=$(docker ps --filter "publish=$p" --format '{{.Names}}' 2>/dev/null | head -1 || true)
  if [ -n "$c" ]; then printf 'container %s' "$c"; return; fi
  if command -v lsof >/dev/null 2>&1; then
    # lsof exits 1 when nothing listens; with pipefail that must not stop the script.
    { lsof -nP -iTCP:"$p" -sTCP:LISTEN 2>/dev/null || true; } | awk 'NR==2{print "program " $1 " (pid " $2 ")"}'
  elif command -v ss >/dev/null 2>&1; then
    { ss -ltnp 2>/dev/null || true; } | awk -v p=":$p" '$4 ~ p"$" {print "program " $6; exit}'
  fi
  return 0
}

preflight() {
  command -v docker >/dev/null 2>&1 || fail "Docker is not installed. Install Docker Desktop: https://www.docker.com/products/docker-desktop/"
  docker compose version >/dev/null 2>&1 || fail "Docker Compose v2 is missing. Update Docker Desktop."
  local info os arch mem
  info=$(docker info --format '{{.OSType}} {{.Architecture}} {{.MemTotal}}' 2>/dev/null) \
    || fail "Docker is installed but not running. Open Docker Desktop and wait until it says 'Engine running'."
  read -r os arch mem <<EOF
$info
EOF
  [ "$os" = linux ] || fail "Docker must run Linux containers."
  ok "Docker engine running (Linux, $arch)"
  if [ "${mem:-0}" -lt 3500000000 ] 2>/dev/null; then
    warn "Docker has $((mem / 1048576)) MiB of memory. Give it at least 4 GB (Docker Desktop > Settings > Resources)."
  else
    ok "Docker memory $((mem / 1048576)) MiB"
  fi
  local free_kb
  free_kb=$(df -Pk . | awk 'NR==2{print $4}')
  if [ "${free_kb:-0}" -lt 6000000 ]; then warn "Less than 6 GB free disk here. The lab image needs about 1.5 GB plus room for data."; else ok "Disk space"; fi
  local p o
  for p in $LAB_PORTS; do
    o=$(port_owner "$p")
    case "$o" in
      ''|'container is459-'*) ;;
      *) fail "Port $p is used by $o. Stop it first (see 'Ports' in docs/TROUBLESHOOTING.md)." ;;
    esac
  done
  ok "Ports $LAB_PORTS free or already used by this lab"
  docker compose config --quiet || fail "docker-compose.yml is not valid. Did a git pull leave a conflict?"
  ok "Compose file valid"
}

wait_ready() {
  say "Waiting for the simulator..."
  local _
  for _ in $(seq 1 60); do
    if docker compose exec -T sim curl -fsS http://localhost:8000/health >/dev/null 2>&1; then
      ok "Lab is ready"
      say ""
      say "  JupyterLab   http://localhost:8888"
      say "  Simulators   http://localhost:8000"
      say "  Next:        ./lab.sh step 1 1"
      return 0
    fi
    sleep 2
  done
  fail "The simulator did not become healthy in 2 minutes. See: docker compose logs sim --tail 40"
}

in_lab() {  # run a command in the lab container; no TTY when output is piped or scripted
  if [ -t 0 ] && [ -t 1 ]; then docker compose exec lab "$@"; else docker compose exec -T lab "$@"; fi
}

need_running() {
  grep -qx lab <<<"$(docker compose ps --status running --services 2>/dev/null)" \
    || fail "The lab is not running. Start it with ./lab.sh start"
}

say_next() {  # after week $1 step $2: what comes next
  local w=$((10#$1)) n=$(($2 + 1)) c
  for c in "$(week_dir "$w")"/step"$n"_*.py; do
    if [ -e "$c" ]; then say ""; say "Next: ./lab.sh step $w $n"; return 0; fi
  done
  say ""; say "That was the last step of Week $w. Now the questions: labs/lesson$(printf %02d "$w")/README.md"
}

profile_args() {  # week 3 adds MongoDB
  case "${1:-}" in 3|03) printf -- '--profile week03' ;; esac
}

cmd="${1:-help}"; shift || true
case "$cmd" in
  help|-h|--help) usage 0 ;;

  preflight) preflight ;;

  setup)
    preflight
    say "Downloading the lab image (about 1.5 GB, first time only)..."
    if ! docker compose pull lab; then
      warn "Could not download the image. Building it on this laptop instead (about 5 minutes)."
      docker compose build lab || fail "Build failed. The lines above say why. Get the latest fixes with ./lab.sh update, then run ./lab.sh setup again. Still failing? Send the full output to the teaching team."
    fi
    # shellcheck disable=SC2046
    docker compose $(profile_args "${1:-}") up -d || fail "Could not start the containers. See: docker compose logs --tail 40"
    wait_ready
    ;;

  start)
    # shellcheck disable=SC2046
    docker compose $(profile_args "${1:-}") up -d || fail "Could not start. Run ./lab.sh preflight to see why."
    wait_ready
    ;;

  step)
    [ $# -ge 2 ] || fail "Use: ./lab.sh step WEEK N [options], e.g. ./lab.sh step 2 1 --replay"
    w="$1"; n="$2"; d=$(week_dir "$w"); shift 2
    f=""
    for c in "$d"/step"$n"_*.py; do [ -e "$c" ] && f="$c" && break; done
    [ -n "$f" ] || fail "No step $n in $d. Steps there: $(cd "$d" && echo step*_*.py)"
    need_running
    say "> docker compose exec lab python $f $*"
    in_lab python "$f" "$@"
    say_next "$w" "$n"
    ;;

  week)
    [ $# -eq 1 ] || fail "Use: ./lab.sh week WEEK, e.g. ./lab.sh week 3"
    d=$(week_dir "$1"); need_running
    for f in "$d"/step*_*.py; do
      say ""; say "=== $f"
      in_lab python "$f" || fail "$f stopped. The lines above say why."
    done
    say ""; say "Week $1 done. Your files are in data/, ready for the weeks that build on it."
    ;;

  check)
    need_running
    in_lab python labs/selftest.py
    ;;

  shell) docker compose exec lab bash ;;

  logs) docker compose logs --tail "${1:-40}" ;;

  stop) docker compose --profile week03 --profile week07 down ;;

  update)
    git pull --ff-only || fail "git pull failed. If you edited lab files, see 'Updating' in docs/TROUBLESHOOTING.md."
    docker compose pull lab || warn "Image not updated (offline?). An image you already have still works. If you have none yet, run ./lab.sh setup."
    ;;

  doctor)
    say "=== IS459 lab doctor: paste everything below when you ask for help ==="
    say "--- system";   uname -a 2>/dev/null || true
    say "--- folder";   pwd
    say "--- git";      git log -1 --format='%h %cd %s' 2>/dev/null || say "(not a git checkout: downloaded as ZIP?)"
    say "--- docker";   docker version --format 'client {{.Client.Version}} / engine {{.Server.Version}}' 2>&1 || true
    docker info --format 'os={{.OSType}} arch={{.Architecture}} cpus={{.NCPU}} mem={{.MemTotal}}' 2>&1 || true
    say "--- compose";  docker compose version 2>&1 || true
    say "--- containers"; docker compose --profile week03 --profile week07 ps -a 2>&1 || true
    say "--- ports"
    for p in 8000 8888 27017 29092 4040; do o=$(port_owner "$p"); say "$p: ${o:-free}"; done
    say "--- sim health"; docker compose exec -T sim curl -fsS http://localhost:8000/health 2>&1 || say "(sim not reachable)"
    say "--- recent logs"; docker compose logs --tail 15 2>&1 || true
    say "--- disk"; df -h . | tail -1
    ;;

  *) say "Unknown command: $cmd"; usage 1 ;;
esac
