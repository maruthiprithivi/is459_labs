"""Kafka exercise: starting state, checks and a snapshot of the cluster for the picture.

Small made-up data on purpose: 12 orders, not the lab's log, so no lab answer appears here.
"""
from collections import Counter, defaultdict

from minikafka import KafkaAdminClient, KafkaConsumer, KafkaProducer
from sim import kafka as model

# A new order starts every tick, is paid 2 ticks later and ships 4 after that, so orders overlap.
EVENTS = [{"order_id": f"O{i:02d}", "type": kind}
          for _, i, kind in sorted((i + wait, i, kind) for i in range(1, 13)
                                   for wait, kind in ((0, "created"), (2.4, "paid"), (6.7, "shipped")))]
PAYMENTS = [{"order_id": f"O{i:02d}", "type": "paid"} for i in range(1, 31)]
PACKED = []                                      # (partition, offset, already committed?) per record


def pack(batch):
    """Given to the student: pack every order event in a batch from poll()."""
    for tp, records in batch.items():
        done = max((g["committed"].get(str(tp.partition), 0) for g in model.STATE["groups"].values()), default=0)
        PACKED.extend((tp.partition, r.offset, r.offset < done) for r in records)
    print(f"packed {sum(len(r) for r in batch.values())} events")


def prepare(step):
    model.reset_state()
    PACKED.clear()
    admin = KafkaAdminClient()
    names = {"admin": admin, "KafkaAdminClient": KafkaAdminClient, "KafkaProducer": KafkaProducer,
             "KafkaConsumer": KafkaConsumer}
    if step == "keys":
        admin.create_topic("orders", num_partitions=3, replication_factor=3)
        names["events"] = [dict(e) for e in EVENTS]
    if step in ("groups", "commit"):
        admin.create_topic("orders", num_partitions=3, replication_factor=3)
        producer = KafkaProducer()
        for e in EVENTS:
            producer.send("orders", key=e["order_id"], value=e)
        producer.flush()
        names["pack"] = pack
    if step == "replicas":
        names["payments"] = [dict(p) for p in PAYMENTS]
    return names


def _s(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def _orders_by_partition(topic):
    where = defaultdict(set)
    for i, p in enumerate(model.STATE["topics"][topic]["partitions"]):
        for r in p["log"]:
            if isinstance(r["value"], dict) and "order_id" in r["value"]:
                where[r["value"]["order_id"]].add(i)
    return where


def check_topic(names):
    t = model.STATE["topics"].get("orders")
    if not t:
        return False, "There is no topic called `orders` yet. Create it with `admin.create_topic(\"orders\", ...)`."
    n, rep = len(t["partitions"]), t["replication"]
    if n != 3:
        return False, (f"`orders` has {_s(n, 'partition')}. Partitions are how a topic shares its work, "
                       "and this one needs 3. Change `num_partitions`.")
    if rep != 3:
        return False, (f"The 3 partitions are there, but each is stored on {_s(rep, 'broker')} only. "
                       "Change `replication_factor` so all 3 brokers hold a copy.")
    return True, ("3 partitions, each copied to 3 brokers. In the picture, every partition has one leader, "
                  "which takes the reads and writes. The other brokers keep copies.")


def check_keys(names):
    where = _orders_by_partition("orders")
    sent = sum(len(p["log"]) for p in model.STATE["topics"]["orders"]["partitions"])
    if sent == 0:
        return False, "No events reached the topic. Send them, then call `producer.flush()`."
    if sent != len(EVENTS) or len(where) != 12:
        return False, f"The topic holds {_s(sent, 'event')}, but there are {len(EVENTS)} to send. Send each event once."
    split = sorted(o for o, parts in where.items() if len(parts) > 1)
    used = {p for parts in where.values() for p in parts}
    if split:
        return False, (f"{len(split)} of 12 orders have their events in more than one partition, for example {split[0]}. "
                       "Kafka keeps order only inside a partition, so a reader could see `shipped` before `paid`. "
                       "Which field is the same for all three events of an order?")
    if len(used) == 1:
        return False, ("Every order stays together, but only because every event went to one partition. "
                       "The other two do nothing. Use a key that differs between orders.")
    return True, ("Each order now lives in one partition, and the orders are still shared out over the topic. "
                  "Kafka hashes the key to choose the partition, so the same key always goes to the same place.")


def _packed_report():
    times = Counter((p, o) for p, o, _ in PACKED)
    return len(times), sum(n - 1 for n in times.values())


def check_groups(names):
    once, extra = _packed_report()
    if once == 0:
        return False, "Nothing was packed. Call `pack(batch)` on what each packer polls."
    groups = model.STATE["groups"]
    if len(groups) > 1 and extra:
        return False, (f"{extra} events were packed twice. The packers are in different groups, and every group "
                       "gets its own full copy of the topic. How do you tell Kafka they are one team?")
    if max(len(g["members"]) for g in groups.values()) < 2:
        return False, ("Kafka sees only one packer in the group. Keep two consumers in the same group, "
                       "each with its own `client_id`.")
    if extra:
        return False, (f"{extra} events were packed twice. Create both consumers before either one polls, "
                       "so the partitions are shared out first.")
    if once < len(EVENTS):
        return False, f"{len(EVENTS) - once} events were never packed. Let both packers poll."
    return True, ("Every event was packed exactly once. In one group, each partition belongs to one consumer. "
                  "A team that needs its own full copy, such as analytics, would use a different group.")


def check_commit(names):
    once, extra = _packed_report()
    groups = model.STATE["groups"]
    if any("packer-1" in g["members"] for g in groups.values()):
        return False, "packer-1 is still running. Keep `first.close()`, because this step is about surviving the crash."
    if len(groups) > 1:
        return False, "packer-2 joined a different group, so it cannot see packer-1's progress. Use the same `group_id`."
    if once < len(EVENTS):
        return False, f"{len(EVENTS) - once} events were never packed. packer-2 should poll and pack whatever is left."
    if extra:
        return False, (f"{_s(extra, 'event')} {'was' if extra == 1 else 'were'} packed twice. packer-1 did the work but never told Kafka, so packer-2 "
                       "started again from the last committed offset. When should packer-1 call `first.commit()`?")
    if any(early for _, _, early in PACKED):
        return True, ("No event was missed or repeated here. One thing to change: you committed before packing. "
                      "A crash between the two would lose those events, so do the work first, then commit.")
    return True, ("packer-2 carried on exactly where packer-1 stopped. A crash after packing but before the commit "
                  "would still repeat some events, so real systems also make the work safe to repeat.")


def check_replicas(names):
    t = model.STATE["topics"].get("payments")
    if not t:
        return False, "There is no `payments` topic. Create it before the broker stops."
    if model.STATE["up"][3]:
        return False, "Broker 3 is still up. Keep `admin.stop_broker(3)`, because the point is to survive it."
    if not any(3 in p["replicas"] for p in t["partitions"]):
        return False, ("This topic never used broker 3, so the failure did not test it. "
                       "Create the topic first, with 3 partitions, then stop the broker.")
    stored = sum(len(p["log"]) for p in t["partitions"])
    lost = len(PAYMENTS) - stored
    if lost > 0:
        offline = [i for i, p in enumerate(t["partitions"]) if p["leader"] is None]
        if offline:
            return False, (f"{lost} of {len(PAYMENTS)} payments failed. The only copy of partition {offline[0]} was on "
                           "broker 3, so nothing could take over. How many brokers should hold each partition?")
        return False, f"{stored} of {len(PAYMENTS)} payments were stored. Send every payment, then call `producer.flush()`."
    if lost < 0:
        return False, f"{stored} payments were stored, but there are only {len(PAYMENTS)}. Send each one once."
    if t["replication"] == 2:
        return True, ("All 30 payments were stored. Two copies survive one broker, but a second failure "
                      "could take a partition offline. Try 3 and compare.")
    return True, ("All 30 payments were stored. Where broker 3 was the leader, a broker with an "
                  "up-to-date copy took over.")


CHECKS = {"topic": check_topic, "keys": check_keys, "groups": check_groups,
          "commit": check_commit, "replicas": check_replicas}


def snapshot():
    s = model.STATE
    topics = []
    for name, t in s["topics"].items():
        topics.append({"name": name, "partitions": [
            {"id": i, "leader": p["leader"], "replicas": p["replicas"], "isr": p["isr"], "count": len(p["log"]),
             "records": [r["value"].get("order_id", "") if isinstance(r["value"], dict) else ""
                         for r in p["log"][:60]]}
            for i, p in enumerate(t["partitions"])]})
    groups = [{"name": n, "topic": g["topic"],
               "committed": g["committed"],
               "members": [{"name": m, "partitions": ps} for m, ps in sorted(g["assignment"].items())]}
              for n, g in s["groups"].items()]
    return {"kind": "kafka", "brokers": [{"id": b, "up": up} for b, up in s["up"].items()],
            "topics": topics, "groups": groups}
