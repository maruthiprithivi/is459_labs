"""Step 3 · When things fail: a consumer crashes, then a broker (about 5 minutes)
Part A: two fulfilment consumers. One processes 500 messages and commits; the
other processes 500 and crashes before committing. Watch the lag and what
happens to those 500 messages after the rebalance.
Part B: a broker stops. Watch leadership move, and compare a topic with
replication factor 3 against one with replication factor 1.

Run:  python labs/lesson07/step3_failures.py      (after step 1)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from minikafka import KafkaAdminClient, KafkaConsumer, KafkaProducer  # noqa: E402


def count(batch):
    return sum(len(v) for v in batch.values())


def lag_table(admin, group):
    rows = admin.lag(group)["partitions"]
    for r in rows:
        print(f"      partition {r['partition']}: end {r['end_offset']:,}  committed {r['committed']:,}  "
              f"lag {r['lag']:,}  owner {r['owner']}")
    return sum(r["lag"] for r in rows)


def main():
    admin = KafkaAdminClient()
    admin.require_topic("orders")
    for b in (1, 2, 3):
        admin.start_broker(b)
    admin.delete_group("fulfilment")                  # start clean if you run this step twice
    print("Part A: group 'fulfilment' with two consumers\n")
    c1 = KafkaConsumer("orders", group_id="fulfilment", client_id="ful-1")
    c2 = KafkaConsumer("orders", group_id="fulfilment", client_id="ful-2")
    n1 = count(c1.poll(max_records=500))
    c1.commit()
    n2 = count(c2.poll(max_records=500))
    print(f"   ful-1 processed {n1} and committed. ful-2 processed {n2}, then crashed before committing.")
    c2.close()                                         # the group notices the missing heartbeats
    print("\n1. Lag right after the crash (lag = end offset - committed offset):")
    total = lag_table(admin, "fulfilment")
    print(f"      total lag: {total:,}")
    print(f"\n2. After the rebalance ful-1 owns: {sorted(tp.partition for tp in c1.assignment())}")
    redo, seen = 0, 0
    while True:
        batch = c1.poll(max_records=500)
        if not batch:
            break
        for tp, recs in batch.items():
            seen += len(recs)
            if tp.partition == 2:                      # ful-2 owned partition 2 before the crash
                redo += sum(1 for r in recs if r.offset < n2)
    c1.commit()
    print(f"   ful-1 then read {seen:,} messages. Of these, {redo} had already been processed by ful-2: duplicates.")

    print("\nPart B: two new topics for payments, then broker 1 stops\n")
    admin.create_topic("payments_rf3", num_partitions=3, replication_factor=3)
    admin.create_topic("payments_rf1", num_partitions=3, replication_factor=1)
    before = {p["partition"]: p["leader"] for p in admin.describe_topic("payments_rf3")["partitions"]}
    admin.stop_broker(1)
    after = {p["partition"]: p["leader"] for p in admin.describe_topic("payments_rf3")["partitions"]}
    print("3. 'payments_rf3' (replication 3): leader per partition, before -> after")
    for p in sorted(before):
        print(f"      partition {p}: broker {before[p]} -> broker {after[p]}")
    rf1 = admin.describe_topic("payments_rf1")["partitions"]
    offline = [p["partition"] for p in rf1 if p["leader"] is None]
    print(f"4. 'payments_rf1' (replication 1): offline partitions {offline}")

    prod = KafkaProducer()
    for i in range(300):
        for t in ("payments_rf3", "payments_rf1"):
            prod.send(t, key=f"O{i:04d}", value={"order_id": f"O{i:04d}", "status": "paid"})
    res = prod.flush()
    for t in ("payments_rf3", "payments_rf1"):
        failed = sum(1 for r in res if r["topic"] == t and "error" in r)
        print(f"5. 300 payments to '{t}': {300 - failed} written, {failed} failed")
    admin.start_broker(1)
    print("\n(Broker 1 is back up, ready for the next run.)")


if __name__ == "__main__":
    main()
