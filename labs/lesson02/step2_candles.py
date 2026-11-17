"""Step 2 · Pull 24 hours of prices
A candle summarises one time bucket: the lowest, highest, first and last price
and the volume traded. We pull 24 hours of 15-minute candles for three coins,
look at the raw payload, give it column names and types, and store it as Parquet.

Run:  python labs/lesson02/step2_candles.py          (recorded replay: same numbers for everyone)
      python labs/lesson02/step2_candles.py --live   (the last 24 hours from the real API)
"""
import argparse
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from cb import COINS, get, reset_replay_limit

OUT = Path("data/lesson02")
COLUMNS = ["time", "low", "high", "open", "close", "volume"]   # the order Coinbase documents


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    src = "live" if ap.parse_args().live else "replay"
    OUT.mkdir(parents=True, exist_ok=True)
    reset_replay_limit()

    params = {"granularity": 900}                      # 900 seconds = 15 minutes
    if src == "live":
        end = datetime.now(timezone.utc).replace(second=0, microsecond=0)
        params |= {"start": (end - timedelta(hours=24)).isoformat(), "end": end.isoformat()}

    print("1. Pull: one call per coin   GET /products/{id}/candles?granularity=900")
    frames, calls, t0 = [], 0, time.perf_counter()
    for coin in COINS:
        r, used, _ = get(f"/products/{coin}/candles", params, source=src)
        calls += 1
        rows = r.json()
        if coin == COINS[0]:
            raw_first, raw_second = rows[0], rows[1]
        df = pd.DataFrame(rows, columns=COLUMNS)
        df.insert(0, "coin", coin)
        frames.append(df)
        print(f"   {coin}: {len(rows)} candles")
    secs = time.perf_counter() - t0
    print(f"   source: {used} · {calls} calls · {secs:.2f} s")

    print("\n2. The payload, exactly as it arrived (first two rows for BTC-USD):")
    print(f"   {raw_first}\n   {raw_second}")
    print(f"   Each row is a list of {len(raw_first)} numbers with no field names. The API documents the order:")
    print(f"   {COLUMNS}")
    print(f"   Prices arrive as {type(raw_first[1]).__name__}, time as {type(raw_first[0]).__name__} (seconds since 1970, UTC).")
    order = "newest first" if raw_first[0] > raw_second[0] else "oldest first"
    print(f"   Rows are {order}.")

    candles = pd.concat(frames, ignore_index=True)
    candles["time"] = pd.to_datetime(candles["time"], unit="s", utc=True).dt.tz_convert("Asia/Singapore")
    candles = candles.sort_values(["coin", "time"]).reset_index(drop=True)
    candles.to_parquet(OUT / "candles.parquet", index=False)
    print(f"\n3. Named, typed, sorted and saved: {len(candles)} rows × {candles.shape[1]} columns → data/lesson02/candles.parquet")
    print(f"   From {candles.time.min():%d %b %H:%M} to {candles.time.max():%d %b %H:%M} Singapore time.")
    print(candles.head(3).to_string(index=False))

    print("\n4. Ask for too much: a whole week of 15-minute candles in one call")
    end = datetime.fromtimestamp(raw_first[0], timezone.utc)
    r, used, _ = get("/products/BTC-USD/candles",
                     {"granularity": 900, "start": (end - timedelta(days=7)).isoformat(), "end": end.isoformat()}, source=src)
    wanted = 7 * 24 * 4
    print(f"   status {r.status_code}: {r.json().get('message') if r.status_code != 200 else 'ok'}")
    print(f"   A week is {wanted} candles; the API returns at most 300 a call, so a week needs {-(-wanted // 300)} calls.")


if __name__ == "__main__":
    main()
