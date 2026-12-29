"""Step 4 · Volume: does the storage format matter?
Ask one business question of the same million events, two ways:
  A. pandas reading the CSV file (row format, text)
  B. DuckDB reading the Parquet file (columnar, compressed)

Question: which 5 products sold the most units in the first 10 minutes?

Run:  python labs/lesson01/step4_formats.py
"""
import resource
import time
from pathlib import Path

import duckdb
import pandas as pd

from labs.needs import need

D = Path("data/lesson01")


def timed(label, fn):
    t0 = time.perf_counter()
    result = fn()
    took = time.perf_counter() - t0
    print(f"{label:<34} {took:6.2f}s")
    return result, took


def with_pandas():
    df = pd.read_csv(D / "events.csv", parse_dates=["event_time"])
    first10 = df[(df.event_type == "purchase") & (df.event_time < "2026-12-12 00:10:00+08:00")]
    return first10.groupby("product_id")["quantity"].sum().nlargest(5)


def with_duckdb():
    return duckdb.sql(f"""
        SELECT product_id, sum(quantity)::INT AS units
        FROM '{D / "events.parquet"}'
        WHERE event_type = 'purchase'
          AND event_time < TIMESTAMPTZ '2026-12-12 00:10:00+08:00'
        GROUP BY product_id ORDER BY units DESC, product_id LIMIT 5
    """).df()


def main():
    need(D / "events.parquet", 1, 1)
    csv_mb = (D / "events.csv").stat().st_size / 1e6
    pq_mb = (D / "events.parquet").stat().st_size / 1e6
    print(f"Same data on disk:  CSV {csv_mb:.0f} MB   Parquet {pq_mb:.0f} MB   ({csv_mb / pq_mb:.1f}x smaller)\n")

    a, ta = timed("A. pandas + CSV", with_pandas)
    b, tb = timed("B. DuckDB + Parquet", with_duckdb)
    print(f"\nDuckDB on Parquet was {ta / tb:.0f}x faster on this laptop.\n")
    print("Top 5 products, first 10 minutes:")
    print(b.to_string(index=False))
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    print(f"\nPeak memory of this script: {peak:.0f} MB (most of it is pandas holding the CSV)")


if __name__ == "__main__":
    main()
