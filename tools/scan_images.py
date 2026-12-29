"""Check every Docker image the labs use for known vulnerabilities, with Grype.

    python3 tools/scan_images.py                              # everything; builds the project images first
    python3 tools/scan_images.py .                            # the weekly labs only
    python3 tools/scan_images.py projects/velocity-showdown   # one project

It fails when:
  - an image that we build has a high or critical vulnerability that an update would fix.
    What we accept, each with its reason, is in tools/grype.yaml.
  - any image has a vulnerability that is known to be exploited (CISA's list), accepted or not.
It only warns about the rest in an image that others publish (MongoDB, ClickHouse...): we can't patch
those, only move to a newer tag when there is one.

Needs only Docker. GitHub runs it on every pull request and every Monday.
"""
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = [".", *sorted(str(p.parent.relative_to(ROOT)) for p in ROOT.glob("projects/*/*compose.y*ml"))]
GRYPE = "anchore/grype:v0.124.0@sha256:4a04a5aa499cf7b31034a7a64adc098d642ab35b76535db878503dfacf8e9a77"
SERIOUS = ("Critical", "High")


def run(cmd, cwd=ROOT):
    return subprocess.run(cmd, cwd=cwd, check=True, text=True, stdout=subprocess.PIPE).stdout


def images_of(folder):
    """{image: do we build it?} for every service in the folder's compose file."""
    compose, where = ["docker", "compose", "--profile", "*"], ROOT / folder
    config = json.loads(run([*compose, "config", "--format", "json"], cwd=where))
    found = {}
    for name, service in config["services"].items():
        image = service.get("image") or f"{config['name']}-{name}"
        found[image] = "build" in service
        if "image" not in service:
            print(f"Building {image}...", flush=True)
            run([*compose, "build", "--pull", "--quiet", name], cwd=where)
        elif subprocess.run(["docker", "image", "inspect", image], capture_output=True).returncode:
            run(["docker", "pull", "--quiet", image])
    return found


def scan(image):
    """High and critical findings as {(id, package, version): details}, and a count of the others."""
    report = json.loads(run([
        "docker", "run", "--rm", "-v", "/var/run/docker.sock:/var/run/docker.sock", "-v", "is459-grype-db:/db",
        "-e", "GRYPE_DB_CACHE_DIR=/db", "-v", f"{ROOT / 'tools/grype.yaml'}:/grype.yaml:ro",
        GRYPE, f"docker:{image}", "--config", "/grype.yaml", "--by-cve", "--quiet", "-o", "json"]))
    found, lower = {}, Counter()
    for accepted, matches in ((False, report["matches"]), (True, report.get("ignoredMatches") or [])):
        for m in matches:
            v, a = m["vulnerability"], m["artifact"]
            if v["severity"] not in SERIOUS:
                lower[v["severity"]] += 1
                continue
            path = a["locations"][0]["path"] if a["locations"] else ""
            found[v["id"], a["name"], a["version"], path] = {
                "severity": v["severity"], "accepted": accepted, "exploited": bool(v.get("knownExploited")),
                "fix": ", ".join(v["fix"]["versions"][:3]) if v["fix"]["state"] == "fixed" else ""}
    return found, sum(lower.values())


def main():
    failed = 0
    for folder in sys.argv[1:] or FOLDERS:
        for image, built in images_of(folder).items():
            found, lower = scan(image)
            todo = {k: f for k, f in found.items() if f["exploited"] or (built and f["fix"] and not f["accepted"])}
            fixable = sum(bool(f["fix"]) and not f["accepted"] for f in found.values())
            print(f"\n{'FAIL' if todo else 'WARN' if fixable else 'PASS'}  {image}{'' if built else '  (published by others)'}\n"
                  f"      high or critical: {fixable} with a fix, {sum(not f['fix'] for f in found.values())} with no fix yet, "
                  f"{sum(f['accepted'] for f in found.values())} accepted; lower: {lower}", flush=True)
            for (cve, name, version, path), f in sorted(todo.items(), key=lambda t: (not t[1]["exploited"], t[1]["severity"], t[0])):
                print(f"      {f['severity']:<8} {cve}  {name} {version}  fixed in: {f['fix'] or 'no fix yet'}  {path}"
                      + ("  KNOWN TO BE EXPLOITED" if f["exploited"] else ""))
            failed += bool(todo)
    if failed:
        raise SystemExit(f"\n{failed} image(s) need an update. Move to the version shown, or explain the exception in tools/grype.yaml.")
    print("\nNothing known to be exploited, and nothing serious left to update in the images we build."
          "\nFor a WARN, look for a newer tag.")


if __name__ == "__main__":
    main()
