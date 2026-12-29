"""A small client for the mini Kafka cluster in the simulator (sim/kafka.py).

The class and method names follow kafka-python, the library you would use with a
real broker, so the step scripts read like real Kafka code:

    producer = KafkaProducer()
    producer.send("orders", key="O0001", value={...})
    producer.flush()

    consumer = KafkaConsumer("orders", group_id="warehouse", client_id="c1")
    batch = consumer.poll(max_records=500)     # {TopicPartition: [ConsumerRecord, ...]}
    consumer.commit()
"""
import os
from collections import defaultdict, namedtuple

import requests

from labs.needs import how_to_run

SIM = os.environ.get("SIM_URL", "http://localhost:8000")
TopicPartition = namedtuple("TopicPartition", "topic partition")
ConsumerRecord = namedtuple("ConsumerRecord", "topic partition offset key value")
RecordMetadata = namedtuple("RecordMetadata", "topic partition offset")


def _post(path, body=None):
    r = requests.post(f"{SIM}/kafka{path}", json=body or {}, timeout=30)
    if r.status_code >= 400:
        raise RuntimeError(r.json().get("detail", r.text))
    return r.json()


def _get(path, **params):
    r = requests.get(f"{SIM}/kafka{path}", params=params, timeout=30)
    r.raise_for_status()
    return r.json()


class KafkaAdminClient:
    def reset_cluster(self):
        _post("/reset")

    def create_topic(self, name, num_partitions=3, replication_factor=3):
        return _post("/topics", {"name": name, "partitions": num_partitions, "replication": replication_factor})

    def describe_topic(self, name):
        return _get("/describe", topic=name)

    def require_topic(self, name):
        """The mini cluster lives in memory, so a restart of the lab empties it."""
        if name not in _get("/topics"):
            raise SystemExit(f"\nThe mini cluster has no '{name}' topic yet (it is empty after a restart of the lab). "
                             f"Run Week 7 step 1 first:\n{how_to_run(7, 1)}")

    def stop_broker(self, broker):
        return _post(f"/broker/{broker}/stop")

    def start_broker(self, broker):
        return _post(f"/broker/{broker}/start")

    def delete_group(self, group):
        return _post(f"/group/{group}/delete")

    def lag(self, group):
        return _get("/lag", group=group)


class KafkaProducer:
    """Buffers records and sends them in batches, like a real producer."""

    def __init__(self, batch_size=500):
        self.batch_size, self.buffer, self.results = batch_size, defaultdict(list), []

    def send(self, topic, key=None, value=None):
        self.buffer[topic].append({"key": key, "value": value})
        if len(self.buffer[topic]) >= self.batch_size:
            self._send_topic(topic)

    def _send_topic(self, topic):
        recs = self.buffer.pop(topic, [])
        if recs:
            out = _post("/produce", {"topic": topic, "records": recs})["results"]
            self.results += [dict(r, topic=topic) for r in out]

    def flush(self):
        for topic in list(self.buffer):
            self._send_topic(topic)
        done, self.results = self.results, []
        return done                                  # one result per record: partition + offset, or an error


class KafkaConsumer:
    def __init__(self, topic, group_id, client_id):
        self.topic, self.group, self.member = topic, group_id, client_id
        _post("/join", {"group": group_id, "topic": topic, "member": client_id})

    def assignment(self):
        parts = _get("/assignment", group=self.group)["assignment"].get(self.member, [])
        return {TopicPartition(self.topic, p) for p in parts}

    def poll(self, max_records=500):
        out = defaultdict(list)
        for r in _get("/poll", group=self.group, member=self.member, max_records=max_records)["records"]:
            out[TopicPartition(self.topic, r["partition"])].append(
                ConsumerRecord(self.topic, r["partition"], r["offset"], r["key"], r["value"]))
        return dict(out)

    def commit(self):
        return _post("/commit", {"group": self.group, "member": self.member})

    def close(self):
        """Leave the group. A crash looks the same to the group once heartbeats stop."""
        _post("/leave", {"group": self.group, "topic": self.topic, "member": self.member})
