"""Step 2 · Consumer groups (about 4 minutes)
Two teams read the same `orders` topic:
  - the warehouse runs several packing consumers in ONE group: they share the work
  - analytics runs its own group: it gets its own full copy of every message
Then the warehouse adds more consumers than there are partitions.

Run:  python labs/lesson07/step2_groups.py      (after step 1)
"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from minikafka import KafkaAdminClient, KafkaConsumer  # noqa: E402


def drain(consumers):
    """Each consumer polls in turn until nobody gets anything; then commits."""
    got = Counter()
    while True:
        n = 0
        for c in consumers:
            batch = c.poll(max_records=500)
            k = sum(len(v) for v in batch.values())
            got[c.member] += k
            n += k
        if n == 0:
            break
    for c in consumers:
        c.commit()
    return got


def show(consumers):
    for c in consumers:
        parts = sorted(tp.partition for tp in c.assignment())
        print(f"      {c.member}: partitions {parts if parts else 'none (idle)'}")


def main():
    admin = KafkaAdminClient()
    admin.require_topic("orders")
    for g in ("warehouse", "analytics"):
        admin.delete_group(g)                         # start clean if you run this step twice
    w = [KafkaConsumer("orders", group_id="warehouse", client_id=f"packer-{i}") for i in (1, 2)]
    print("1. Group 'warehouse', 2 consumers. Partition assignment:")
    show(w)
    got = drain(w)
    print(f"   Messages read: {', '.join(f'{m}: {n:,}' for m, n in sorted(got.items()))}  (total {sum(got.values()):,})")

    a = KafkaConsumer("orders", group_id="analytics", client_id="dashboard")
    got_a = drain([a])
    print(f"\n2. Group 'analytics', 1 consumer: read {got_a['dashboard']:,} messages, the same topic in full")

    w += [KafkaConsumer("orders", group_id="warehouse", client_id=f"packer-{i}") for i in (3, 4)]
    print("\n3. The warehouse adds packer-3 and packer-4. After the rebalance:")
    show(w)
    got = drain(w)
    print(f"   New messages read after the rebalance: {sum(got.values())} (everything was already committed)")


if __name__ == "__main__":
    main()
