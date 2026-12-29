"""Tests lab.sh and lab.ps1 against a fake `docker`, so no Docker is needed.

    python3 tools/test_launchers.py

Runs every launcher this computer has: bash for lab.sh, and Windows PowerShell 5.1
(powershell) and PowerShell 7 (pwsh) for lab.ps1. Both must behave the same.
"""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FAKE = r'''
import json, os, sys
a = sys.argv[1:]
with open(os.environ["FAKE_LOG"], "a") as f:
    f.write(json.dumps(a) + "\n")
mode = os.environ.get("FAKE_MODE", "ok").split(",")
line = " ".join(a)
if a[:1] == ["info"]:
    if "engine-down" in mode: sys.exit(1)
    print("windows x86_64 16000000000" if "windows-mode" in mode else "linux x86_64 16000000000")
elif a[:1] == ["ps"]:
    if "port-taken" in mode and "publish=8000" in line: print("velocity-collector")
elif "pull" in a:
    if "no-image" in mode or "no-build" in mode:
        print("denied", file=sys.stderr); sys.exit(1)
elif "build" in a:
    if "no-build" in mode:
        print("E: no installation candidate", file=sys.stderr); sys.exit(100)
elif "ps" in a and "--services" in a:
    if "stopped" not in mode: print("lab\nsim")
elif "exec" in a and any("step2_" in x for x in a) and "step2-fails" in mode:
    sys.exit(3)
'''


def launchers():
    found = []
    if os.name != "nt" and shutil.which("bash"):
        # On a Mac, test with the old bash 3.2 that students have, not a newer one from Homebrew.
        bash = "/bin/bash" if sys.platform == "darwin" else shutil.which("bash")
        found.append(("bash", [bash, str(ROOT / "lab.sh")]))
    for exe in ("powershell", "pwsh"):
        path = os.environ.get("PWSH") if exe == "pwsh" and os.environ.get("PWSH") else shutil.which(exe)
        if path:
            found.append((exe, [path, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "lab.ps1")]))
    return found


# (command, fake mode, should it succeed?, text that must appear, docker call that must (or, with !, must not) happen)
CASES = [
    ("help", "ok", True, "catch up", None),
    ("preflight", "ok", True, "Compose file valid", None),
    ("preflight", "engine-down", False, "not running", None),
    ("preflight", "windows-mode", False, "Linux containers", None),
    ("preflight", "port-taken", False, "velocity-collector", None),
    ("setup", "ok", True, "Lab is ready", "!build lab"),
    ("setup", "no-image", True, "Lab is ready", "build lab"),
    ("setup", "no-build", False, "update", "!up -d"),
    ("start 3", "ok", True, "Lab is ready", "--profile week03 up -d"),
    ("step 7 1", "ok", True, "step 7 2", "python labs/lesson07/step1_produce.py"),
    ("step 1 1 --events 5", "ok", True, "step 1 2", "step1_generate.py --events 5"),
    ("step 07 3", "ok", True, "last step of Week 7", "step3_failures.py"),
    ("step 1 9", "ok", False, "No step 9", "!exec"),
    ("step x 1", "ok", False, "must be a number", "!exec"),
    ("step 1 1", "stopped", False, "start", "!exec"),
    ("step 1 2", "step2-fails", False, "", "step2_variety.py"),
    ("week 3", "ok", True, "Week 3 done", "step3_landing.py"),
    ("week 3", "step2-fails", False, "stopped", "!step3_landing.py"),
    ("week", "ok", False, "Use:", "!exec"),
    ("check", "ok", True, "", "labs/selftest.py"),
    ("check", "stopped", False, "not running", "!exec"),
    ("stop", "ok", True, "", "down"),
    ("doctor", "ok", True, "doctor", None),
    ("nonsense", "ok", False, "Unknown command", None),
]


def ascii_only():
    """Windows PowerShell 5.1 reads a script without a BOM as Windows-1252. There a UTF-8 long
    dash ends in a byte that means a closing quote, and the script no longer parses."""
    bad = [str(p.relative_to(ROOT)) for ext in ("ps1", "bat") for p in ROOT.rglob(f"*.{ext}")
           if "node_modules" not in p.parts and not p.read_bytes().isascii()]
    assert not bad, f"These Windows scripts must be plain ASCII: {bad}"
    print("PASS  Windows scripts are plain ASCII")


def main():
    ascii_only()
    found, failures = launchers(), 0
    assert found, "No bash or PowerShell found"
    with tempfile.TemporaryDirectory(prefix="fake docker ") as tmp:
        tmp = Path(tmp)
        (tmp / "fake.py").write_text(FAKE)
        if os.name == "nt":
            (tmp / "docker.cmd").write_text(f'@"{sys.executable}" "{tmp / "fake.py"}" %*\n')
        else:
            exe = tmp / "docker"
            exe.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{tmp / "fake.py"}" "$@"\n')
            exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
        for name, launcher in found:
            for command, mode, success, text, call in CASES:
                log = tmp / "calls"
                log.write_text("")
                env = {**os.environ, "PATH": f"{tmp}{os.pathsep}{os.environ['PATH']}", "FAKE_LOG": str(log), "FAKE_MODE": mode}
                r = subprocess.run(launcher + command.split(), env=env, cwd=tempfile.gettempdir(), text=True, errors="replace",
                                   stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
                calls = "\n".join(" ".join(json.loads(x)) for x in log.read_text().splitlines())
                ok = (r.returncode == 0) == success and text in r.stdout
                if call:
                    ok = ok and ((call[1:] not in calls) if call[0] == "!" else (call in calls))
                print(f"{'PASS' if ok else 'FAIL'}  {name}: {command} [{mode}]")
                if not ok:
                    failures += 1
                    print(f"--- exit {r.returncode}\n{r.stdout}\n--- docker calls\n{calls}\n---")
    sys.exit(f"{failures} failed" if failures else 0)


if __name__ == "__main__":
    main()
