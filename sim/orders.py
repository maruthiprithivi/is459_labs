"""ShopLah order events as they come off a message queue (Lesson 3).

After the 12.12 sale, every order produces three messages on the `orders`
topic: created, paid and shipped. Real queues are messy, so this log contains
a known, fixed amount of trouble:

- duplicates: the same message delivered twice (at-least-once delivery)
- out of order: some "shipped" messages arrive before "paid"
- late events: some messages arrive long after they happened
- poison messages: broken messages that belong in a dead-letter queue

The log is generated from a fixed seed, so every student sees the same numbers.
"""
import random
from datetime import datetime, timedelta, timezone

SGT = timezone(timedelta(hours=8))
START = datetime(2026, 12, 12, 0, 0, tzinfo=SGT)


def order_log(n_orders: int = 1500, seed: int = 1212):
    rng = random.Random(seed)
    msgs = []
    seq = 0

    def msg(order_id, kind, event_time, amount, items):
        nonlocal seq
        seq += 1
        return {
            "message_id": f"M{seq:06d}",
            "topic": "orders",
            "order_id": order_id,
            "type": kind,
            "event_time": event_time,
            "amount": amount,
            "items": items,
        }

    for i in range(1, n_orders + 1):
        oid = f"O{i:05d}"
        created = START + timedelta(seconds=rng.expovariate(1 / 600) % 3600)
        paid = created + timedelta(seconds=rng.randint(5, 120))
        shipped = paid + timedelta(minutes=rng.randint(20, 240))
        items = rng.choice([1, 1, 1, 2, 2, 3])
        amount = round(rng.uniform(12, 1800), 2)
        for kind, t in (("created", created), ("paid", paid), ("shipped", shipped)):
            m = msg(oid, kind, t, amount, items)
            delay = rng.uniform(0.2, 30)                     # normal: a few seconds on the wire
            if rng.random() < 0.02:
                delay = rng.uniform(6 * 60, 40 * 60)         # late: 6 to 40 minutes
            m["_arrival"] = t + timedelta(seconds=delay)
            msgs.append(m)
        if rng.random() < 0.04:                              # shipped arrives before paid
            msgs[-1]["_arrival"] = msgs[-2]["_arrival"] - timedelta(seconds=rng.uniform(1, 20))

    # Poison messages: broken in four different ways.
    for k, m in enumerate(rng.sample(msgs, 24)):
        problem = k % 4
        if problem == 0:
            m["order_id"] = None
        elif problem == 1:
            m["topic"] = "ordrs"
        elif problem == 2:
            m["amount"] = "N/A"
        else:
            m["notes"] = "x" * 6000                          # bigger than the 4 KB message limit

    # Duplicates: at-least-once delivery redelivers about 3% of messages.
    for m in rng.sample(msgs, int(len(msgs) * 0.03)):
        d = dict(m)
        d["_arrival"] = m["_arrival"] + timedelta(seconds=rng.uniform(1, 90))
        msgs.append(d)

    msgs.sort(key=lambda m: m["_arrival"])
    out = []
    for offset, m in enumerate(msgs):
        m = dict(m)
        m["offset"] = offset
        m["event_time"] = m["event_time"].isoformat(timespec="seconds")
        m["arrival_time"] = m.pop("_arrival").isoformat(timespec="seconds")
        out.append(m)
    return out
