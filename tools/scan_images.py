"""Check every Docker image the labs use for known vulnerabilities, with Grype.

    python3 tools/scan_images.py                              # everything; builds the project images first
    python3 tools/scan_images.py .                            # the weekly labs only
    python3 tools/scan_images.py projects/velocity-showdown   # one project

Fails when an image has a high or critical vulnerability that an update would fix. Findings we
accept, each with its reason, are in tools/grype.yaml. Needs only Docker. GitHub runs it on every
pull request and once a week (.github/workflows/security.yml).
"""
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = [".", *sorted(str(p.parent.relative_to(ROOT)) for p in ROOT.glob("projects/*/*compose.y*ml"))]
GRYPE = "anchore/grype:v0.124.0"
SERIOUS = ("Critical", "High")


def run(cmd, cwd=ROOT, **kw):
    return subprocess.run(cmd, cwd=cwd, check=True, text=True, stdout=subprocess.PIPE, **kw).stdout


def images_of(folder):
    where = ROOT / folder
    if folder != ".":
        print(f"Building {folder}...", flush=True)
        run(["docker", "compose", "build", "--pull", "--quiet"], cwd=where)
    found = sorted(set(run(["docker", "compose", "--profile", "*", "config", "--images"], cwd=where).split()))
    for image in found:                              # a pinned digest can't change, a tag can: pull what is missing
        if subprocess.run(["docker", "image", "inspect", image], capture_output=True).returncode:
            run(["docker", "pull", "--quiet", image])
    return found


def scan(image):
    report = json.loads(run([
        "docker", "run", "--rm", "-v", "/var/run/docker.sock:/var/run/docker.sock", "-v", "is459-grype-db:/db",
        "-e", "GRYPE_DB_CACHE_DIR=/db", "-v", f"{ROOT / 'tools/grype.yaml'}:/grype.yaml:ro",
        GRYPE, f"docker:{image}", "--config", "/grype.yaml", "--by-cve", "--quiet", "-o", "json"]))
    seen, counts, todo = set(), Counter(), []
    for m in report["matches"]:
        v, a = m["vulnerability"], m["artifact"]
        key = (v["id"], a["name"], a["version"])
        if key in seen:
            continue
        seen.add(key)
        fixes = v["fix"]["versions"] if v["fix"]["state"] == "fixed" else []
        counts[v["severity"], bool(fixes)] += 1
        if v["severity"] in SERIOUS and fixes:
            where = a["locations"][0]["path"] if a["locations"] else ""
            todo.append((v["severity"], v["id"], f"{a['name']} {a['version']}", ", ".join(fixes[:3]), where))
    return counts, sorted(todo), len(report.get("ignoredMatches") or [])


def main():
    failed = 0
    for folder in sys.argv[1:] or FOLDERS:
        for image in images_of(folder):
            counts, todo, accepted = scan(image)
            serious = sum(n for (sev, _), n in counts.items() if sev in SERIOUS)
            print(f"\n{'FAIL' if todo else 'PASS'}  {image}\n      high or critical: {len(todo)} with a fix, "
                  f"{serious - len(todo)} with no fix yet, {accepted} accepted in tools/grype.yaml; "
                  f"lower: {sum(counts.values()) - serious}", flush=True)
            for row in todo:
                print("      " + " | ".join(row))
            failed += bool(todo)
    if failed:
        raise SystemExit(f"\n{failed} image(s) need an update. Raise the version shown, or explain the exception in tools/grype.yaml.")
    print("\nNo image has a high or critical vulnerability with a fix available.")


if __name__ == "__main__":
    main()
