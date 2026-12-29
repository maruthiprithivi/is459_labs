"""Step 2 · Variety: three shapes of data from the same sale
  structured       events.parquet   fixed columns, every row the same shape
  semi-structured  reviews.jsonl    JSON; fields come and go, some are nested
  unstructured     app.log          free text; you parse it before you can count it

Run:  python labs/lesson01/step2_variety.py
"""
import json
import re
from collections import Counter
from pathlib import Path

import duckdb

from labs.needs import need

D = Path("data/lesson01")


def main():
    need(D / "events.parquet", 1, 1)
    print("STRUCTURED: events.parquet")
    print(duckdb.sql(f"DESCRIBE SELECT * FROM '{D / 'events.parquet'}'").df()[["column_name", "column_type"]].to_string(index=False))

    print("\nSEMI-STRUCTURED: reviews.jsonl")
    keys = Counter()
    with open(D / "reviews.jsonl") as f:
        rows = [json.loads(line) for line in f]
    for r in rows:
        keys.update(r.keys())
    for k, n in keys.most_common():
        print(f"  {k:<14} present in {n / len(rows):4.0%} of reviews")
    print("  example with nested fields:", json.dumps(next(r for r in rows if "seller_reply" in r)))

    print("\nUNSTRUCTURED: app.log")
    with open(D / "app.log") as f:
        lines = f.read().splitlines()
    print("  first line:", lines[0])
    levels = Counter(line.split()[1] for line in lines)
    timeouts = sum(1 for line in lines if re.search(r"ERROR payment timeout", line))
    print(f"  {dict(levels)}  ->  {timeouts:,} payment timeouts, found by pattern matching")


if __name__ == "__main__":
    main()
