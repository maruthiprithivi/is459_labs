"""End-to-end check, run inside the collector container by scripts/verify.sh and verify.ps1.

Starts a short collection, waits for a new Solana block to reach ClickHouse, checks that the
dashboard can see it, then stops. If you were already collecting, it leaves that running.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = os.environ.get("COLLECTOR_URL", "http://localhost:8000")
DASHBOARD = os.environ.get("DASHBOARD_URL", "http://dashboard:3000")


def call(url, method="GET"):
    with urllib.request.urlopen(urllib.request.Request(url, method=method), timeout=30) as r:
        return json.load(r)


def fail(message):
    print(f"FAIL  {message}\n      More help: docs/TROUBLESHOOTING.md and docker compose logs collector --tail 30")
    sys.exit(1)


def retry(what, fn, seconds):
    """Call fn until it returns something true, or give up after `seconds`."""
    deadline, last = time.monotonic() + seconds, "no answer"
    while time.monotonic() < deadline:
        try:
            result = fn()
            if result:
                return result
            last = "not there yet"
        except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
            last = e
        time.sleep(2)
    return fail(f"{what} after {seconds} seconds ({last})")


def main():
    health = retry("The collector or ClickHouse is not ready",
                   lambda: (h := call(f"{API}/health"))["status"] != "unhealthy" and h, 60)
    print(f"PASS  Collector and ClickHouse are up (collecting from: {', '.join(health['enabled_blockchains'])})")

    before = retry("The dashboard does not answer", lambda: call(f"{DASHBOARD}/api/data"), 60)
    print(f"PASS  Dashboard reads ClickHouse ({before['total_records']:,} records so far)")

    ours = not call(f"{API}/status")["is_running"]
    if ours:
        call(f"{API}/start", "POST")
    try:
        chain = "solana" if "solana" in health["enabled_blockchains"] else "bitcoin"
        after = retry(f"No new {chain} block arrived. The public {chain} API may be busy or blocked on this network",
                      lambda: (d := call(f"{DASHBOARD}/api/data"))[f"{chain}_blocks"] > before[f"{chain}_blocks"] and d, 90)
        print(f"PASS  New {chain} data reached the dashboard ({after['total_records'] - before['total_records']:,} new records)")
    finally:
        if ours:
            call(f"{API}/stop", "POST")
    print("\nAll checks passed. Open http://localhost:3001" + ("" if ours else " (your collection is still running)"))


if __name__ == "__main__":
    main()
