"""For the teaching team: record a fresh replay from the real Coinbase API.

The replay in sim/replay/coinbase_snapshot.json is what the lab uses when the
live API is out of reach, and what the discussion answers are based on. Run this
on your own laptop (not inside the container: the sim folder is read-only there)
to replace it with the last 24 hours. It only needs Python 3.

    python3 labs/lesson02/record_snapshot.py
    docker compose restart sim
    docker compose exec lab python labs/selftest.py        # then update instructor/ANSWERS.md

It makes about 45 calls, half a second apart.
"""
import json
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

LIVE = "https://api.exchange.coinbase.com"
COINS = ["BTC-USD", "ETH-USD", "SOL-USD"]
OUT = Path(__file__).resolve().parents[2] / "sim" / "replay" / "coinbase_snapshot.json"


def call(path):
    req = urllib.request.Request(LIVE + path, headers={"User-Agent": "IS459-lab/2026 (recorder)"})
    with urllib.request.urlopen(req, timeout=15) as r:
        body = json.loads(r.read())
        time.sleep(0.5)
        return body, r.headers


def main():
    end = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    start = end - timedelta(hours=24)
    stamp = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")
    snap = {"note": f"Recorded from the Coinbase Exchange public API: 15-minute candles from {stamp(start)} to {stamp(end)}, "
                    "and the 1,200 most recent trades per coin at the time of recording.",
            "recorded_until": stamp(end), "granularity": 900, "products": [], "candles": {}, "trades": {}}
    for coin in COINS:
        snap["products"].append(call(f"/products/{coin}")[0])
        rows, _ = call(f"/products/{coin}/candles?granularity=900&start={stamp(start)}&end={stamp(end)}")
        snap["candles"][coin] = [r for r in rows if r[0] < end.timestamp()]
        trades, cursor = [], None
        while len(trades) < 1200:
            page, headers = call(f"/products/{coin}/trades?limit=100" + (f"&after={cursor}" if cursor else ""))
            trades += page
            cursor = headers.get("CB-AFTER")
            if not cursor:
                break
        snap["trades"][coin] = trades[:1200]
        print(f"{coin}: {len(snap['candles'][coin])} candles, {len(snap['trades'][coin])} trades")
    OUT.write_text(json.dumps(snap))
    print(f"Wrote {OUT}. Restart the simulator, run the lab steps and update the answer key.")


if __name__ == "__main__":
    main()
