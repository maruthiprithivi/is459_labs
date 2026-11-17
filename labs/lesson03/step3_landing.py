"""Step 3 · Land raw data in a loading zone (about 3 minutes)
A data lake keeps raw data exactly as it arrived, in folders that say where it
came from and when. This is how files are laid out in Amazon S3 too (Week 4):

  data/lake/loading/source=<who>/dt=<day>/hour=<hh>/part-0000.jsonl

Run:  python labs/lesson03/step3_landing.py      (after step 1)
"""
import json
from collections import defaultdict
from pathlib import Path

SRC = Path("data/lesson03/orders_clean.jsonl")
ZONE = Path("data/lake/loading/source=shoplah_orders")


def main():
    if not SRC.exists():
        raise SystemExit("Run step1_queue.py first.")
    groups = defaultdict(list)
    for line in SRC.read_text().splitlines():
        m = json.loads(line)
        day, hour = m["event_time"][:10], m["event_time"][11:13]
        groups[(day, hour)].append(line)
    total = 0
    for (day, hour), lines in sorted(groups.items()):
        folder = ZONE / f"dt={day}" / f"hour={hour}"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "part-0000.jsonl"
        path.write_text("\n".join(lines) + "\n")
        total += path.stat().st_size
        print(f"   {path}   {len(lines):>5} messages")
    print(f"\n{len(groups)} files, {total / 1024:,.0f} KB in the loading zone.")
    print("Question: an analyst asks only for orders between 02:00 and 03:00. How many files must a query read?")


if __name__ == "__main__":
    main()
