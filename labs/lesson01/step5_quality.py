"""Step 5 · Veracity: can we trust the data?
Count the problems before anyone makes a decision from this data.

Run:  python labs/lesson01/step5_quality.py
"""
from pathlib import Path

import duckdb

from labs.needs import need

D = Path("data/lesson01")
EV = f"'{D / 'events.parquet'}'"
PR = f"'{D / 'products.csv'}'"

CHECKS = {
    "Duplicate events (same event_id)":
        f"SELECT count(*) - count(DISTINCT event_id) FROM {EV}",
    "Missing user_id":
        f"SELECT count(*) FROM {EV} WHERE user_id IS NULL",
    "Negative price":
        f"SELECT count(*) FROM {EV} WHERE price < 0",
    "Timestamp in the future (after the sale)":
        f"SELECT count(*) FROM {EV} WHERE event_time >= TIMESTAMPTZ '2026-12-12 01:00:00+08:00'",
    "Unknown product_id (not in catalogue)":
        f"SELECT count(*) FROM {EV} e ANTI JOIN {PR} p USING (product_id)",
}


def one(sql):
    """Run a query that returns a single number."""
    return duckdb.sql(sql).fetchall()[0][0]


def main():
    need(D / "events.parquet", 1, 1)
    total = one(f"SELECT count(*) FROM {EV}")
    print(f"Checked {total:,} events\n")
    bad_total = 0
    for name, sql in CHECKS.items():
        n = one(sql)
        bad_total += n
        print(f"  {name:<42} {n:>8,}  ({n / total:.2%})")
    print(f"\n{bad_total:,} problems found. Decide for each: drop it, fix it, or flag it?")

    clean = Path(D / "events_clean.parquet")
    duckdb.sql(f"""
        COPY (
          SELECT DISTINCT ON (event_id) e.*
          FROM {EV} e SEMI JOIN {PR} p USING (product_id)
          WHERE user_id IS NOT NULL AND price > 0
            AND event_time < TIMESTAMPTZ '2026-12-12 01:00:00+08:00'
        ) TO '{clean}' (FORMAT parquet)
    """)
    kept = one(f"SELECT count(*) FROM '{clean}'")
    print(f"Wrote {kept:,} clean events -> {clean}")


if __name__ == "__main__":
    main()
