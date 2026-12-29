"""Write constraints.txt next to each requirements.txt: exact versions of the indirect packages too.

Without it, a rebuild next month could pull different versions and break a lab that worked today.

    pip install uv
    python3 tools/pin_packages.py             # after editing a requirements.txt
    python3 tools/pin_packages.py --check     # CI: is every constraints.txt still up to date?
    python3 tools/pin_packages.py --upgrade   # newest indirect packages, for example after a security alert

Versions published in the last 7 days are skipped: most hijacked packages are found within days.
"""
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = sorted([ROOT / "image/requirements.txt", *ROOT.glob("projects/*/*/requirements.txt")])
HEADER = "# Written by tools/pin_packages.py. Edit requirements.txt, then run that script.\n"


def compile_pins(req, old, upgrade):
    cmd = ["uv", "pip", "compile", str(req), "--quiet", "--no-header", "--no-annotate", "--universal",
           "--python-version", "3.12", "--exclude-newer",
           (datetime.now(timezone.utc) - timedelta(days=7)).strftime("%Y-%m-%dT00:00:00Z")]
    if old.exists() and not upgrade:
        cmd += ["--constraint", str(old)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"{req.relative_to(ROOT)}:\n{r.stderr}")
    return HEADER + r.stdout


def names(text):
    return {re.split(r"[=\[; ]", line)[0].lower(): line for line in text.splitlines() if line and line[0] not in "# "}


def main():
    check, upgrade = "--check" in sys.argv, "--upgrade" in sys.argv
    stale = []
    for req in FILES:
        out = req.with_name("constraints.txt")
        text = compile_pins(req, out, upgrade)
        if check:
            if not out.exists() or names(text) != names(out.read_text()):
                stale.append(str(req.relative_to(ROOT)))
            continue
        out.write_text(text, newline="\n")
        print(f"{out.relative_to(ROOT)}: {len(names(text))} packages")
    if stale:
        raise SystemExit("Out of date: " + ", ".join(stale) + "\nRun: python3 tools/pin_packages.py and commit the result")


if __name__ == "__main__":
    main()
