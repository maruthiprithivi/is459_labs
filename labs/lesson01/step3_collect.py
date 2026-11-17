"""Step 3 · Velocity: a local data collector
Listen to ShopLah's live event stream and land it on disk in micro-batches:
one Parquet file every few seconds. This is what an ingestion layer does.

Run:  python labs/lesson01/step3_collect.py --seconds 60 --batch 10
Watch the events-per-second line move. Then look in data/lesson01/live/.
"""
import argparse
import json
import os
import time
from pathlib import Path

import httpx
import pandas as pd

SIM = os.environ.get("SIM_URL", "http://localhost:8000")
OUT = Path("data/lesson01/live")


def flush(buf, n):
    if not buf:
        return
    path = OUT / f"batch_{n:04d}.parquet"
    pd.DataFrame(buf).to_parquet(path, index=False)
    print(f"  wrote {len(buf):>5} events -> {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=int, default=60, help="how long to collect")
    ap.add_argument("--batch", type=int, default=10, help="seconds per micro-batch file")
    ap.add_argument("--rate", type=int, default=40, help="average events per second the sale sends")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    buf, batch_no, total = [], 0, 0
    start = last_flush = last_report = time.monotonic()
    since_report = 0
    print(f"Collecting from {SIM}/shoplah/stream for {args.seconds}s ...")
    with httpx.stream("GET", f"{SIM}/shoplah/stream", params={"rate": args.rate}, timeout=None) as r:
        for line in r.iter_lines():
            if not line.startswith("data: "):
                continue
            buf.append(json.loads(line[6:]))
            total += 1
            since_report += 1
            now = time.monotonic()
            if now - last_report >= 1:
                print(f"{since_report / (now - last_report):6.0f} events/s   total {total:,}")
                last_report, since_report = now, 0
            if now - last_flush >= args.batch:
                batch_no += 1
                flush(buf, batch_no)
                buf, last_flush = [], now
            if now - start >= args.seconds:
                break
    batch_no += 1
    flush(buf, batch_no)
    print(f"Done: {total:,} events in {batch_no} micro-batch files.")


if __name__ == "__main__":
    main()
