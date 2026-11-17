"""Step 1 · Topics, partitions and keys (about 4 minutes)
The 12.12 order events (Lesson 3's queue) now go into Kafka. The `orders` topic
has 3 partitions, copied to all 3 brokers. Each message is keyed by order_id.

Watch two things: how the messages spread over the partitions, and whether
the three events of one order (created, paid, shipped) stay together.

Run:  python labs/lesson07/step1_produce.py
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from minikafka import KafkaAdminClient, KafkaProducer  # noqa: E402
from sim.orders import order_log  # noqa: E402


def spread(results, msgs):
    per_part = Counter(r["partition"] for r in results)
    parts_per_order = defaultdict(set)
    for r, m in zip(results, msgs):
        if m.get("order_id"):
            parts_per_order[m["order_id"]].add(r["partition"])
    split = sum(1 for s in parts_per_order.values() if len(s) > 1)
    return per_part, split, len(parts_per_order)


def main():
    admin = KafkaAdminClient()
    admin.reset_cluster()
    msgs = order_log()
    admin.create_topic("orders", num_partitions=3, replication_factor=3)
    admin.create_topic("orders_nokey", num_partitions=3, replication_factor=3)
    producer = KafkaProducer()

    for m in msgs:
        producer.send("orders", key=m.get("order_id"), value=m)
    keyed = producer.flush()
    for m in msgs:
        producer.send("orders_nokey", key=None, value=m)
    nokey = producer.flush()

    print(f"Produced {len(msgs):,} order messages to two topics with 3 partitions each.\n")
    per_part, split, orders = spread(keyed, msgs)
    print("1. Topic 'orders' (key = order_id): messages per partition")
    for p in sorted(per_part):
        print(f"      partition {p}: {per_part[p]:,}")
    print(f"2. Orders whose events landed in more than one partition: {split} of {orders:,}")
    per_part2, split2, _ = spread(nokey, msgs)
    print(f"\n3. Topic 'orders_nokey' (no key, spread round-robin): "
          f"{', '.join(f'p{p}: {per_part2[p]:,}' for p in sorted(per_part2))}")
    print(f"   Orders whose events landed in more than one partition: {split2:,} of {orders:,}")
    nulls = sum(1 for m in msgs if not m.get("order_id"))
    print(f"\n   ({nulls} messages had no order_id, so even in 'orders' they were spread without a key.)")

    d = admin.describe_topic("orders")
    print("\n4. Where each partition lives (leader = the broker that takes reads and writes):")
    for p in d["partitions"]:
        print(f"      partition {p['partition']}: leader broker {p['leader']}, replicas {p['replicas']}, "
              f"in sync {p['isr']}, end offset {p['end_offset']:,}")


if __name__ == "__main__":
    main()
