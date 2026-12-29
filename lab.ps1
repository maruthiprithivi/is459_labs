# IS459 weekly labs launcher for Windows PowerShell (macOS and Linux: use lab.sh).
#
#   .\lab.ps1 setup          check Docker, download or build the image, start, wait until ready
#   .\lab.ps1 start [WEEK]   start the lab; week 3 also starts MongoDB
#   .\lab.ps1 step WEEK N    run step N of that week's lab, e.g.  .\lab.ps1 step 7 1
#   .\lab.ps1 week WEEK      run all of a week's steps in order, e.g. to catch up on a week you missed
#   .\lab.ps1 check          run every lab step quickly on test data (your data\ is not touched)
#   .\lab.ps1 doctor         print a diagnostic report to paste when asking for help
#   .\lab.ps1 stop           stop the containers (your data\ folder stays)
#
# If Windows says running scripts is disabled, use:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\lab.ps1 setup
# That bypass applies to this one command only; it does not change your settings.
# Works in Windows PowerShell 5.1 and PowerShell 7.
param(
  [Parameter(Position = 0)][string]$Command = "help",
  [Parameter(Position = 1, ValueFromRemainingArguments = $true)][string[]]$Rest = @()
)
# "Continue", not "Stop": in Windows PowerShell 5.1, Stop turns any stderr line from a
# native program (docker prints progress there) into a fatal error. Exit codes are checked instead.
$ErrorActionPreference = "Continue"
Set-Location -LiteralPath $PSScriptRoot
$LabPorts = 8000, 8888, 4040

function Say($m)  { Write-Host $m }
function Ok($m)   { Write-Host "PASS  $m" -ForegroundColor Green }
function Warn($m) { Write-Host "WARN  $m" -ForegroundColor Yellow }
function Fail($m) {
  Write-Host "FAIL  $m" -ForegroundColor Red
  Write-Host "      More help: docs\TROUBLESHOOTING.md, or run .\lab.ps1 doctor"
  exit 1
}
function Usage([int]$code = 0) {
  Get-Content -LiteralPath $PSCommandPath -TotalCount 12 | Select-Object -Skip 1 | ForEach-Object { $_ -replace '^# ?', '' }
  exit $code
}
# Run a native command and return $true when it exits 0 (works on PowerShell 5.1 too).
function Run([string]$exe, [string[]]$argv, [switch]$Quiet) {
  # Out-Host keeps the command's output off the function's return value.
  if ($Quiet) { & $exe @argv *> $null } else { & $exe @argv | Out-Host }
  return ($LASTEXITCODE -eq 0)
}

# Windows PowerShell 5.1 prints a native program's stderr as a red "NativeCommandError" block.
# The doctor report turns those lines back into plain text.
filter Plain { "$_" }

function Week-Dir([string]$w) {
  if ($w -notmatch '^\d+$') { Fail "WEEK must be a number from 1 to 8, got '$w'." }
  $d = "labs/lesson{0:D2}" -f [int]$w
  if (-not (Test-Path -LiteralPath $d)) { Fail "No lab for week $w (looked for $d)." }
  return $d
}

function Port-Owner([int]$p) {
  $c = (& docker ps --filter "publish=$p" --format "{{.Names}}" 2>$null | Select-Object -First 1)
  if ($c) { return "container $c" }
  try {
    $conn = Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction Stop | Select-Object -First 1
    if ($conn) {
      $proc = Get-Process -Id $conn.OwningProcess -ErrorAction SilentlyContinue
      return "program $($proc.ProcessName) (pid $($conn.OwningProcess))"
    }
  } catch { }
  return ""
}

function Preflight {
  if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Fail "Docker is not installed. Install Docker Desktop (WSL 2 backend): https://www.docker.com/products/docker-desktop/"
  }
  if (-not (Run docker @("compose", "version") -Quiet)) { Fail "Docker Compose v2 is missing. Update Docker Desktop." }
  $info = (& docker info --format "{{.OSType}} {{.Architecture}} {{.MemTotal}}" 2>$null)
  if ($LASTEXITCODE -ne 0 -or -not $info) {
    Fail "Docker is installed but not running. Open Docker Desktop and wait until it says 'Engine running'."
  }
  $os, $arch, $mem = ($info -split '\s+')
  if ($os -ne "linux") { Fail "Docker is in Windows-containers mode. Right-click the Docker icon > 'Switch to Linux containers'." }
  Ok "Docker engine running (Linux, $arch)"
  if ([int64]$mem -lt 3500000000) {
    Warn ("Docker has {0} MiB of memory. Give WSL 2 at least 4 GB (see docs\SETUP.md, 'Windows memory')." -f [int]([int64]$mem / 1MB))
  } else { Ok ("Docker memory {0} MiB" -f [int]([int64]$mem / 1MB)) }
  $drive = (Get-Item -LiteralPath .).PSDrive
  if ($drive.Free -and $drive.Free -lt 6GB) { Warn "Less than 6 GB free on $($drive.Name):. The lab image needs about 1.5 GB plus room for data." } else { Ok "Disk space" }
  foreach ($p in $LabPorts) {
    $o = Port-Owner $p
    if ($o -and $o -notlike "container is459-*") { Fail "Port $p is used by $o. Stop it first (see 'Ports' in docs\TROUBLESHOOTING.md)." }
  }
  Ok "Ports $($LabPorts -join ' ') free or already used by this lab"
  if (-not (Run docker @("compose", "config", "--quiet"))) { Fail "docker-compose.yml is not valid. Did a git pull leave a conflict?" }
  Ok "Compose file valid"
}

function Wait-Ready {
  Say "Waiting for the simulator..."
  for ($i = 0; $i -lt 60; $i++) {
    if (Run docker @("compose", "exec", "-T", "sim", "curl", "-fsS", "http://localhost:8000/health") -Quiet) {
      Ok "Lab is ready"
      Say ""
      Say "  JupyterLab   http://localhost:8888"
      Say "  Simulators   http://localhost:8000"
      Say "  Next:        .\lab.ps1 step 1 1"
      return
    }
    Start-Sleep -Seconds 2
  }
  Fail "The simulator did not become healthy in 2 minutes. See: docker compose logs sim --tail 40"
}

# Run a command in the lab container; no TTY when input or output is redirected.
# Call it as a plain statement and read $LASTEXITCODE, so the output goes straight to the console.
function In-Lab([string[]]$argv) {
  $tty = @(); if ([Console]::IsInputRedirected -or [Console]::IsOutputRedirected) { $tty = @("-T") }
  & docker compose exec @tty lab @argv
}

function Need-Running {
  $running = (& docker compose ps --status running --services 2>$null)
  if (-not ($running -contains "lab")) { Fail "The lab is not running. Start it with .\lab.ps1 start" }
}

function Say-Next([int]$w, [int]$n) {
  $d = Week-Dir "$w"
  Say ""
  if (Get-ChildItem -LiteralPath $d -Filter "step$($n + 1)_*.py") { Say "Next: .\lab.ps1 step $w $($n + 1)" }
  else { Say "That was the last step of Week $w. Now the questions: $d/README.md" }
}

function Profile-Args([string]$w) { if ($w -eq "3" -or $w -eq "03") { return @("--profile", "week03") } else { return @() } }

$week = if ($Rest.Count -gt 0) { $Rest[0] } else { "" }
switch ($Command) {
  { $_ -in "help", "-h", "--help" } { Usage 0 }
  "preflight" { Preflight }
  "setup" {
    Preflight
    Say "Downloading the lab image (about 1.5 GB, first time only)..."
    if (-not (Run docker @("compose", "pull", "lab"))) {
      Warn "Could not download the image. Building it on this laptop instead (about 5 minutes)."
      if (-not (Run docker @("compose", "build", "lab"))) { Fail "Build failed. The lines above say why. Get the latest fixes with .\lab.ps1 update, then run .\lab.ps1 setup again. Still failing? Send the full output to the teaching team." }
    }
    if (-not (Run docker (@("compose") + (Profile-Args $week) + @("up", "-d")))) { Fail "Could not start the containers. See: docker compose logs --tail 40" }
    Wait-Ready
  }
  "start" {
    if (-not (Run docker (@("compose") + (Profile-Args $week) + @("up", "-d")))) { Fail "Could not start. Run .\lab.ps1 preflight to see why." }
    Wait-Ready
  }
  "step" {
    if ($Rest.Count -lt 2) { Fail "Use: .\lab.ps1 step WEEK N [options], e.g. .\lab.ps1 step 2 1 --replay" }
    $d = Week-Dir $Rest[0]
    $n = $Rest[1]
    $extra = @(); if ($Rest.Count -gt 2) { $extra = $Rest[2..($Rest.Count - 1)] }
    $f = Get-ChildItem -LiteralPath $d -Filter "step${n}_*.py" | Select-Object -First 1
    if (-not $f) { Fail "No step $n in $d. Steps there: $((Get-ChildItem -LiteralPath $d -Filter 'step*.py').Name -join ' ')" }
    Need-Running
    $rel = "$d/$($f.Name)"   # forward slashes: this path is used inside the Linux container
    Say "> docker compose exec lab python $rel $($extra -join ' ')"
    In-Lab (@("python", $rel) + $extra)
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Say-Next ([int]$Rest[0]) ([int]$n)
  }
  "week" {
    if ($Rest.Count -ne 1) { Fail "Use: .\lab.ps1 week WEEK, e.g. .\lab.ps1 week 3" }
    $d = Week-Dir $week
    Need-Running
    foreach ($f in (Get-ChildItem -LiteralPath $d -Filter "step*_*.py" | Sort-Object Name)) {
      Say ""; Say "=== $d/$($f.Name)"
      In-Lab @("python", "$d/$($f.Name)")
      if ($LASTEXITCODE -ne 0) { Fail "$d/$($f.Name) stopped. The lines above say why." }
    }
    Say ""; Say "Week $week done. Your files are in data\, ready for the weeks that build on it."
  }
  "check" { Need-Running; In-Lab @("python", "labs/selftest.py"); exit $LASTEXITCODE }
  "shell" { & docker compose exec lab bash }
  "logs" { $n = if ($week) { $week } else { "40" }; & docker compose logs --tail $n }
  "stop" { & docker compose --profile week03 --profile week07 down }
  "update" {
    if (-not (Run git @("pull", "--ff-only"))) { Fail "git pull failed. If you edited lab files, see 'Updating' in docs\TROUBLESHOOTING.md." }
    if (-not (Run docker @("compose", "pull", "lab"))) { Warn "Image not updated (offline?). An image you already have still works. If you have none yet, run .\lab.ps1 setup." }
  }
  "doctor" {
    Say "=== IS459 lab doctor: paste everything below when you ask for help ==="
    Say "--- system"; Say ([System.Environment]::OSVersion.VersionString); Say "PowerShell $($PSVersionTable.PSVersion)"
    Say "--- folder"; Say (Get-Location).Path
    Say "--- git"; & git log -1 --format="%h %cd %s" 2>$null; if ($LASTEXITCODE -ne 0) { Say "(not a git checkout: downloaded as ZIP?)" }
    Say "--- docker"; & docker version --format "client {{.Client.Version}} / engine {{.Server.Version}}" 2>&1 | Plain
    & docker info --format "os={{.OSType}} arch={{.Architecture}} cpus={{.NCPU}} mem={{.MemTotal}}" 2>&1 | Plain
    Say "--- compose"; & docker compose version 2>&1 | Plain
    Say "--- containers"; & docker compose --profile week03 --profile week07 ps -a 2>&1 | Plain
    Say "--- ports"; foreach ($p in 8000, 8888, 27017, 29092, 4040) { $o = Port-Owner $p; Say ("{0}: {1}" -f $p, $(if ($o) { $o } else { "free" })) }
    Say "--- sim health"; & docker compose exec -T sim curl -fsS http://localhost:8000/health 2>&1 | Plain; if ($LASTEXITCODE -ne 0) { Say "(sim not reachable)" }
    Say "--- recent logs"; & docker compose logs --tail 15 2>&1 | Plain
    Say "--- wsl"; & wsl --status 2>&1 | Select-Object -First 6
  }
  default { Say "Unknown command: $Command"; Usage 1 }
}
