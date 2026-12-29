"""A mini Kafka cluster for Lesson 7, served over HTTP at /kafka.

Teaching model of the parts of Kafka the lecture covers, with Kafka's real rules:
- 3 brokers; topics split into partitions; each partition has a leader and
  follower replicas, and an in-sync replica set (ISR)
- keyed records go to partition murmur2(key) % partitions, exactly like
  Kafka's default partitioner, so the same key always lands in the same partition
- consumer groups: partitions are shared out with Kafka's range assignor; each
  group keeps its own committed offsets; members joining or leaving trigger a
  rebalance, and consumers restart from the last COMMITTED offset
- stopping a broker moves leadership to another in-sync replica; a partition
  with no in-sync replica left goes offline

It is not Kafka (no disk, no wire protocol); the lab README shows the real
commands, and labs/lesson07/real_kafka.py runs the same idea on a real broker.
"""
import threading

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/kafka", tags=["mini Kafka (Lesson 7)"])
LOCK = threading.Lock()
BROKERS = [1, 2, 3]
STATE = {}


def reset_state():
    STATE.clear()
    STATE.update({"up": {b: True for b in BROKERS}, "topics": {}, "groups": {}, "rr": 0})


reset_state()


def murmur2(data: bytes) -> int:
    """Kafka's murmur2 hash (org.apache.kafka.common.utils.Utils.murmur2)."""
    m, r, length = 0x5BD1E995, 24, len(data)
    h = (0x9747B28C ^ length) & 0xFFFFFFFF
    for i in range(length // 4):
        k = data[4 * i] | data[4 * i + 1] << 8 | data[4 * i + 2] << 16 | data[4 * i + 3] << 24
        k = (k * m) & 0xFFFFFFFF
        k ^= k >> r
        k = (k * m) & 0xFFFFFFFF
        h = (h * m) & 0xFFFFFFFF
        h ^= k
    extra, idx = length % 4, length & ~3
    if extra >= 3:
        h ^= data[idx + 2] << 16
    if extra >= 2:
        h ^= data[idx + 1] << 8
    if extra >= 1:
        h ^= data[idx]
        h = (h * m) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * m) & 0xFFFFFFFF
    h ^= h >> 15
    return h


def partition_for(key, n):
    if key is None:
        STATE["rr"] += 1
        return STATE["rr"] % n
    return (murmur2(str(key).encode()) & 0x7FFFFFFF) % n


def _topic(name):
    if name not in STATE["topics"]:
        raise HTTPException(404, f"unknown topic {name}")
    return STATE["topics"][name]


def _group(name):
    if name not in STATE["groups"]:
        raise HTTPException(404, f"unknown consumer group {name}: no consumer has joined it yet")
    return STATE["groups"][name]


def _broker(broker):
    if broker not in BROKERS:
        raise HTTPException(404, f"unknown broker {broker}: this cluster has brokers {BROKERS}")


# ---------------------------------------------------------------- admin

class NewTopic(BaseModel):
    name: str
    partitions: int = 3
    replication: int = 3


@router.post("/reset")
def reset():
    with LOCK:
        reset_state()
    return {"ok": True}


@router.post("/topics")
def create_topic(t: NewTopic):
    with LOCK:
        live = [b for b in BROKERS if STATE["up"][b]]
        if t.replication > len(live):
            raise HTTPException(400, f"replication factor {t.replication} is larger than the {len(live)} live brokers")
        parts = []
        for p in range(t.partitions):
            reps = [live[(p + k) % len(live)] for k in range(t.replication)]
            parts.append({"log": [], "leader": reps[0], "replicas": reps, "isr": list(reps)})
        STATE["topics"][t.name] = {"partitions": parts, "replication": t.replication}
    return describe(t.name)


@router.get("/topics")
def list_topics():
    return sorted(STATE["topics"])


@router.get("/describe")
def describe(topic: str):
    t = _topic(topic)
    return {"topic": topic, "brokers": {b: ("up" if STATE["up"][b] else "down") for b in BROKERS},
            "partitions": [{"partition": i, "leader": p["leader"], "replicas": p["replicas"], "isr": p["isr"],
                            "end_offset": len(p["log"])} for i, p in enumerate(t["partitions"])]}


@router.post("/broker/{broker}/stop")
def stop_broker(broker: int):
    _broker(broker)
    with LOCK:
        STATE["up"][broker] = False
        moved = []
        for name, t in STATE["topics"].items():
            for i, p in enumerate(t["partitions"]):
                if broker in p["isr"]:
                    p["isr"].remove(broker)
                if p["leader"] == broker:
                    p["leader"] = p["isr"][0] if p["isr"] else None
                    moved.append({"topic": name, "partition": i, "new_leader": p["leader"]})
    return {"stopped": broker, "leadership_changes": moved}


@router.post("/broker/{broker}/start")
def start_broker(broker: int):
    _broker(broker)
    with LOCK:
        STATE["up"][broker] = True
        for t in STATE["topics"].values():
            for p in t["partitions"]:
                if broker in p["replicas"] and broker not in p["isr"]:
                    p["isr"].append(broker)        # catches up from the leader
                if p["leader"] is None and broker in p["replicas"]:
                    p["leader"] = broker
    return {"started": broker}


# ---------------------------------------------------------------- produce

class Record(BaseModel):
    key: str | None = None
    value: dict | str | None = None


class Batch(BaseModel):
    topic: str
    records: list[Record]


@router.post("/produce")
def produce(b: Batch):
    with LOCK:
        t = _topic(b.topic)
        n = len(t["partitions"])
        out = []
        for r in b.records:
            pi = partition_for(r.key, n)
            p = t["partitions"][pi]
            if p["leader"] is None:
                out.append({"partition": pi, "error": "partition offline: no in-sync replica"})
                continue
            p["log"].append({"key": r.key, "value": r.value})
            out.append({"partition": pi, "offset": len(p["log"]) - 1})
    return {"results": out}


# ---------------------------------------------------------------- consumer groups

class Member(BaseModel):
    group: str
    topic: str
    member: str


def _rebalance(g):
    """Kafka's RangeAssignor: sorted members get contiguous ranges of partitions."""
    n = len(_topic(g["topic"])["partitions"])
    members = sorted(g["members"])
    g["assignment"] = {m: [] for m in members}
    if members:
        per, extra = divmod(n, len(members))
        start = 0
        for i, m in enumerate(members):
            size = per + (1 if i < extra else 0)
            g["assignment"][m] = list(range(start, start + size))
            start += size
    g["position"] = dict(g["committed"])         # restart from the last COMMITTED offset
    g["generation"] += 1


@router.post("/join")
def join(m: Member):
    with LOCK:
        g = STATE["groups"].setdefault(m.group, {"topic": m.topic, "members": set(), "assignment": {},
                                                  "committed": {}, "position": {}, "generation": 0})
        g["members"].add(m.member)
        _rebalance(g)
        return {"generation": g["generation"], "assignment": g["assignment"]}


@router.post("/leave")
def leave(m: Member):
    """A clean close, or a crash noticed when the member's heartbeats stop: either way, a rebalance."""
    with LOCK:
        g = _group(m.group)
        g["members"].discard(m.member)
        _rebalance(g)
        return {"generation": g["generation"], "assignment": g["assignment"]}


@router.post("/group/{group}/delete")
def delete_group(group: str):
    with LOCK:
        STATE["groups"].pop(group, None)
    return {"deleted": group}


@router.get("/assignment")
def assignment(group: str):
    g = _group(group)
    return {"generation": g["generation"], "assignment": g["assignment"]}


@router.get("/poll")
def poll(group: str, member: str, max_records: int = 500):
    with LOCK:
        g = _group(group)
        t = _topic(g["topic"])
        out, budget = [], max_records
        for pi in g["assignment"].get(member, []):
            p = t["partitions"][pi]
            if p["leader"] is None:
                continue
            pos = g["position"].get(str(pi), 0)
            chunk = p["log"][pos: pos + budget]
            out += [{"partition": pi, "offset": pos + i, **rec} for i, rec in enumerate(chunk)]
            g["position"][str(pi)] = pos + len(chunk)
            budget -= len(chunk)
            if budget <= 0:
                break
        return {"records": out}


class Commit(BaseModel):
    group: str
    member: str


@router.post("/commit")
def commit(c: Commit):
    """Commit the member's current positions (what it has processed) for its partitions."""
    with LOCK:
        g = _group(c.group)
        for pi in g["assignment"].get(c.member, []):
            if str(pi) in g["position"]:
                g["committed"][str(pi)] = g["position"][str(pi)]
        return {"committed": g["committed"]}


@router.get("/lag")
def lag(group: str):
    g = _group(group)
    t = _topic(g["topic"])
    owner = {pi: m for m, ps in g["assignment"].items() for pi in ps}
    rows = []
    for pi, p in enumerate(t["partitions"]):
        c = g["committed"].get(str(pi), 0)
        rows.append({"partition": pi, "end_offset": len(p["log"]), "committed": c,
                     "lag": len(p["log"]) - c, "owner": owner.get(pi)})
    return {"group": group, "topic": g["topic"], "partitions": rows}
