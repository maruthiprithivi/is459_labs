"""Step 1 · Volume
Generate one hour of ShopLah's 12.12 flash sale: a million clickstream events,
plus product reviews (semi-structured JSON) and app logs (unstructured text).

Run:  python labs/lesson01/step1_generate.py            (1,000,000 events)
      python labs/lesson01/step1_generate.py --events 200000   (faster laptops-friendly run)
"""
import argparse
import json
import random
import time
from pathlib import Path

import numpy as np
import pandas as pd

from sim.catalogue import products

OUT = Path("data/lesson01")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", type=int, default=1_000_000)
    ap.add_argument("--seed", type=int, default=1212)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(args.seed)
    t0 = time.perf_counter()

    cat = pd.DataFrame(products())
    cat.to_csv(OUT / "products.csv", index=False)
    n = args.events

    # Popularity follows a long tail: a few products get most of the clicks.
    weights = 1 / np.arange(1, len(cat) + 1) ** 0.9
    weights = rng.permutation(weights / weights.sum())
    idx = rng.choice(len(cat), size=n, p=weights)

    # Traffic spikes at midnight and fades over the hour.
    secs = np.sort((rng.exponential(scale=900, size=n) % 3600).astype("int64"))
    start = pd.Timestamp("2026-12-12 00:00:00", tz="Asia/Singapore")
    event_time = start + pd.to_timedelta(secs, unit="s") + pd.to_timedelta(rng.integers(0, 1000, n), unit="ms")

    kinds = rng.choice(["view", "add_to_cart", "purchase"], size=n, p=[0.80, 0.15, 0.05])
    df = pd.DataFrame({
        "event_id": [f"E{i:07d}" for i in range(n)],
        "event_time": event_time,
        "user_id": [f"U{u:05d}" for u in rng.integers(1, 60001, n)],
        "event_type": kinds,
        "product_id": cat["product_id"].to_numpy()[idx],
        "price": cat["price"].to_numpy()[idx],
        "quantity": np.where(kinds == "purchase", rng.choice([1, 1, 1, 2], size=n), 1),
        "device": rng.choice(["ios", "android", "web"], size=n, p=[0.45, 0.4, 0.15]),
    })

    # Veracity: real data is messy. Inject a small, known amount of bad data.
    bad = rng.random(n)
    df.loc[bad < 0.003, "user_id"] = None                                    # missing user
    df.loc[(bad >= 0.003) & (bad < 0.004), "price"] *= -1                    # negative price
    df.loc[(bad >= 0.004) & (bad < 0.0045), "event_time"] += pd.Timedelta(days=365)  # clock skew
    df.loc[(bad >= 0.0045) & (bad < 0.0065), "product_id"] = "P999"          # unknown product
    dupes = df.sample(frac=0.005, random_state=args.seed)                    # retries send duplicates
    df = pd.concat([df, dupes]).sort_values("event_time", kind="stable").reset_index(drop=True)

    df.to_csv(OUT / "events.csv", index=False)
    df.to_parquet(OUT / "events.parquet", index=False)

    # Variety: semi-structured reviews (fields come and go) and unstructured logs.
    r = random.Random(args.seed)
    with open(OUT / "reviews.jsonl", "w") as f:
        for i in range(5000):
            p = r.choice(products())
            review = {"review_id": f"R{i:05d}", "product_id": p["product_id"], "stars": r.randint(1, 5),
                      "text": r.choice(["Fast delivery!", "Box was dented.", "Worth the sale price.",
                                        "Stopped working after a week.", "Exactly as described."])}
            if r.random() < 0.3:
                review["photos"] = [f"img_{r.randint(1, 999)}.jpg" for _ in range(r.randint(1, 3))]
            if r.random() < 0.2:
                review["seller_reply"] = {"text": "Thanks for your feedback!", "days_later": r.randint(1, 5)}
            f.write(json.dumps(review) + "\n")
    with open(OUT / "app.log", "w") as f:
        for i in range(20000):
            s = r.randint(0, 3599)
            ts = f"2026-12-12T00:{s // 60:02d}:{s % 60:02d}+08:00"
            line = r.choices([
                f"INFO checkout ok order=O{i:06d} ms={r.randint(80, 400)}",
                f"WARN payment slow gateway=paynow ms={r.randint(2000, 9000)}",
                f"ERROR payment timeout gateway=card user=U{r.randint(1, 60000):05d}",
                f"INFO search q=\"{r.choice(['airfryer', 'nova x12', 'earbuds'])}\" results={r.randint(0, 80)}",
            ], [70, 15, 5, 10])[0]
            f.write(f"{ts} {line}\n")

    took = time.perf_counter() - t0
    print(f"Generated {len(df):,} events in {took:.1f}s -> {OUT}/")
    for p in ["events.csv", "events.parquet", "reviews.jsonl", "app.log", "products.csv"]:
        print(f"  {p:<16} {(OUT / p).stat().st_size / 1e6:8.1f} MB")


if __name__ == "__main__":
    main()
