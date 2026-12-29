"""Optional: step 1's idea on a REAL Kafka broker (Apache Kafka in KRaft mode).

Start the broker once (a separate download of about 320 MB):
    docker compose --profile week07 up -d
Then run:
    docker compose exec lab python labs/lesson07/real_kafka.py

It creates the `orders` topic with 3 partitions, produces the same 4,635 order
messages keyed by order_id, and reads them back with a consumer group. Kafka's
default partitioner uses the same murmur2 hash as the mini cluster, so each order
lands in the same partition as in step 1. (The few messages without an order_id
have no key, and each client spreads those in its own way.)
"""
import json
import os
import sys
from collections import Counter

from kafka import KafkaConsumer, KafkaProducer
from kafka.admin import KafkaAdminClient, NewTopic
from kafka.errors import TopicAlreadyExistsError

sys.path.insert(0, os.getcwd())
from sim.orders import order_log  # noqa: E402

BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP", "kafka:9092")
TOPIC = "orders_real"


def main():
    admin = KafkaAdminClient(bootstrap_servers=BOOTSTRAP, client_id="is459-admin")
    try:
        admin.create_topics([NewTopic(TOPIC, num_partitions=3, replication_factor=1)])
    except TopicAlreadyExistsError:
        admin.delete_topics([TOPIC])
        import time
        time.sleep(2)
        admin.create_topics([NewTopic(TOPIC, num_partitions=3, replication_factor=1)])

    producer = KafkaProducer(bootstrap_servers=BOOTSTRAP,
                             key_serializer=lambda k: k.encode() if k else None,
                             value_serializer=lambda v: json.dumps(v).encode())
    msgs = order_log()
    futures = [producer.send(TOPIC, key=m.get("order_id"), value=m) for m in msgs]
    producer.flush()
    parts = Counter(f.get(timeout=30).partition for f, m in zip(futures, msgs) if m.get("order_id"))
    print(f"Produced {len(msgs):,} messages to '{TOPIC}' on {BOOTSTRAP}")
    print("Keyed messages per partition:", dict(sorted(parts.items())))

    consumer = KafkaConsumer(TOPIC, bootstrap_servers=BOOTSTRAP, group_id="real-warehouse",
                             auto_offset_reset="earliest", enable_auto_commit=False,
                             consumer_timeout_ms=5000)
    got = Counter(r.partition for r in consumer)
    consumer.commit()
    print("Read back by group 'real-warehouse':", dict(sorted(got.items())), f"total {sum(got.values()):,}")
    consumer.close()
    print("\nNow try the real command-line tools, for example:\n"
          "  docker compose exec kafka /opt/kafka/bin/kafka-consumer-groups.sh "
          "--bootstrap-server localhost:9092 --describe --group real-warehouse")


if __name__ == "__main__":
    main()
