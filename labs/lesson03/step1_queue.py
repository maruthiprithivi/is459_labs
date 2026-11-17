"""Step 1 · Consume a message queue (about 5 minutes)
After the 12.12 sale, ShopLah's order events sit on the `orders` topic. You
POLL the topic (ask "anything new after offset N?") until it is empty, then
deal with the four classic queue problems:

  1. poison messages  -> dead-letter queue (DLQ)
  2. duplicates       -> keep the first copy of each message_id
  3. late events      -> drop anything that arrives > 5 minutes after it happened
  4. out of order     -> find orders whose "shipped" arrived before "paid"

Run:  python labs/lesson03/step1_queue.py
      python labs/lesson03/step1_queue.py --late-minutes 30     (try a looser cut-off)
"""
import argparse
import json
import os
from collections import Counter
from datetime import datetime
from pathlib import Path

import requests

SIM = os.environ.get("SIM_URL", "http://localhost:8000")
OUT = Path("data/lesson03")
MAX_BYTES = 4096   # our queue's message size limit


def poll_all():
    offset, polls, msgs = 0, 0, []
    while True:
        r = requests.get(f"{SIM}/shoplah/orders", params={"offset": offset, "limit": 500}, timeout=10)
        r.raise_for_status()
        page = r.json()
        polls += 1
        msgs.extend(page["messages"])
        offset = page["next_offset"]
        if page["end"]:
            return msgs, polls


def why_poison(m):
    if m.get("topic") != "orders":
        return "wrong topic"
    if not m.get("order_id"):
        return "missing order_id"
    if not isinstance(m.get("amount"), (int, float)):
        return "amount is not a number"
    if len(json.dumps(m)) > MAX_BYTES:
        return "bigger than 4 KB"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--late-minutes", type=float, default=5)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    msgs, polls = poll_all()
    print(f"Polled the 'orders' topic {polls} times: {len(msgs):,} messages delivered\n")

    dlq, seen, clean, late = [], set(), [], []
    dup_count = 0
    for m in msgs:
        reason = why_poison(m)
        if reason:
            dlq.append({**m, "dlq_reason": reason, "notes": None})
            continue
        if m["message_id"] in seen:
            dup_count += 1
            continue
        seen.add(m["message_id"])
        lag = (datetime.fromisoformat(m["arrival_time"]) - datetime.fromisoformat(m["event_time"])).total_seconds()
        if lag > args.late_minutes * 60:
            late.append(m)
            continue
        clean.append(m)

    # Ordering: in arrival order, did "shipped" come before "paid" for the same order?
    first_seen = {}
    shipped_first = set()
    for m in clean:
        key = m["order_id"]
        if m["type"] == "shipped" and "paid" not in first_seen.get(key, set()):
            shipped_first.add(key)
        first_seen.setdefault(key, set()).add(m["type"])

    reasons = Counter(d["dlq_reason"] for d in dlq)
    print(f"1. Dead-letter queue:     {len(dlq):>5} messages")
    for r, n in reasons.most_common():
        print(f"      {r:<24} {n}")
    print(f"2. Duplicates dropped:    {dup_count:>5}  (same message_id delivered again)")
    print(f"3. Late, over {args.late_minutes:g} min:      {len(late):>5}  (dropped from today's report)")
    print(f"4. Shipped before paid:   {len(shipped_first):>5}  orders, in arrival order")
    print(f"\nClean messages kept:      {len(clean):>5}")

    for name, rows in (("clean", clean), ("dlq", dlq), ("late", late)):
        with open(OUT / f"orders_{name}.jsonl", "w") as f:
            for row in rows:
                f.write(json.dumps(row) + "\n")
    print(f"Written to {OUT}/orders_clean.jsonl, orders_dlq.jsonl and orders_late.jsonl")


if __name__ == "__main__":
    main()
