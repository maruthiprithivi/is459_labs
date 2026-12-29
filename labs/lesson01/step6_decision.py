"""Step 6 · Value: a million events, one decision
At 00:15 the operations lead asks: "Which products do we restock right now?"
Use the clean data to answer with evidence.

Run:  python labs/lesson01/step6_decision.py
"""
from pathlib import Path

import duckdb

from labs.needs import need

D = Path("data/lesson01")
CLEAN = f"'{D / 'events_clean.parquet'}'"
PR = f"'{D / 'products.csv'}'"


def main():
    need(D / "events_clean.parquet", 1, 5, made_from=D / "events.parquet")
    print("The funnel, first 15 minutes:")
    print(duckdb.sql(f"""
        SELECT event_type, count(*) AS events
        FROM {CLEAN}
        WHERE event_time < TIMESTAMPTZ '2026-12-12 00:15:00+08:00'
        GROUP BY event_type ORDER BY events DESC
    """).df().to_string(index=False))

    print("\nRestock now: at the pace of the first 15 minutes, these sell out soonest")
    print(duckdb.sql(f"""
        SELECT p.name, p.stock, sum(e.quantity)::INT AS sold_in_15_min,
               round(p.stock / (sum(e.quantity) / 15.0), 0)::INT AS sells_out_at_minute
        FROM {CLEAN} e JOIN {PR} p USING (product_id)
        WHERE e.event_type = 'purchase'
          AND e.event_time < TIMESTAMPTZ '2026-12-12 00:15:00+08:00'
        GROUP BY p.name, p.stock
        ORDER BY p.stock / sum(e.quantity), p.name LIMIT 5   -- unrounded, so ties print the same everywhere
    """).df().to_string(index=False))
    print("\nYour turn: would you restock all five? What else would you want to know first?")


if __name__ == "__main__":
    main()
