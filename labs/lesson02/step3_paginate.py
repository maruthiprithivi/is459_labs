"""Step 3 · Pages and rate limits
The trades endpoint has every single trade, far too many for one response.
It returns 100 at a time, with a cursor in the CB-AFTER header that points
to the next (older) page. We collect 1,000 trades politely. Then we go too
fast on purpose and meet HTTP 429.

Run:  python labs/lesson02/step3_paginate.py
"""
import time
from pathlib import Path

import pandas as pd

from cb import get, reset_replay_limit

OUT = Path("data/lesson02")
WANT = 1000


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    print(f"1. A polite client: {WANT:,} BTC-USD trades, 100 a page, a short pause between calls")
    reset_replay_limit()
    rows, calls, cursor, t0 = [], 0, None, time.perf_counter()
    while len(rows) < WANT:
        params = {"limit": 100} | ({"after": cursor} if cursor else {})
        r, used, _ = get("/products/BTC-USD/trades", params, source="replay")
        calls += 1
        rows.extend(r.json())
        cursor = r.headers.get("CB-AFTER")
        if calls == 1:
            print(f"   page 1: {len(r.json())} trades, header CB-AFTER = {cursor} (ask for trades older than this id)")
        if not cursor:
            break
        time.sleep(0.12)                               # stay under 10 requests a second
    secs = time.perf_counter() - t0
    trades = pd.DataFrame(rows[:WANT])
    print(f"   {len(trades):,} trades in {calls} calls, {secs:.1f} s, no errors")
    print(f"   one trade: {rows[0]}")
    print(f"   price arrived as {type(rows[0]['price']).__name__}, size as {type(rows[0]['size']).__name__}")
    trades["price"] = trades["price"].astype(float)
    trades["size"] = trades["size"].astype(float)
    trades["time"] = pd.to_datetime(trades["time"], utc=True)
    trades.to_parquet(OUT / "trades.parquet", index=False)
    print(f"   saved → data/lesson02/trades.parquet ({trades.time.min():%H:%M:%S} to {trades.time.max():%H:%M:%S} UTC)")

    print("\n2. An impatient client: 30 calls with no pause")
    reset_replay_limit()
    codes = [get("/products/BTC-USD/trades", {"limit": 100}, source="replay")[0] for _ in range(30)]
    status = [r.status_code for r in codes]
    print("   " + " ".join("ok " if s == 200 else "429" for s in status[:20]) + " ...")
    if 429 not in status:
        raise SystemExit("   No call was refused: this laptop is busy, so the calls were not fast enough. "
                         "Close other programs and run the step again.")
    first = status.index(429) + 1
    print(f"   {status.count(200)} answered, {status.count(429)} refused. The first 429 was request number {first}.")
    refused = codes[first - 1]
    print(f"   the 429 said: {refused.json()['message']!r} with header Retry-After: {refused.headers.get('Retry-After')}")

    print("\n3. Back off and try again")
    wait = float(refused.headers.get("Retry-After", 1))
    print(f"   waiting {wait:.0f} s, as the server asked ...")
    time.sleep(wait)
    r, _, _ = get("/products/BTC-USD/trades", {"limit": 100}, source="replay")
    print(f"   status {r.status_code}: the server answers again.")
    print("   The real API has the same limit: 10 requests a second per IP address, bursts of up to 15.")


if __name__ == "__main__":
    main()
