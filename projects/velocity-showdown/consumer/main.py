"""
Velocity Showdown — Kafka Consumer → ClickHouse
================================================
Reads from all three velocity topics and persists events to ClickHouse.
Consumer group: clickhouse-sink

Students can observe this consumer's offset lag in Kafka UI at localhost:8080
under Consumers → clickhouse-sink.
"""

import asyncio, json, os, time
from datetime import datetime, timezone

import clickhouse_connect
from aiokafka import AIOKafkaConsumer

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP",   "localhost:9092")
CH_HOST         = os.getenv("CLICKHOUSE_HOST",   "localhost")
CH_PASS         = os.getenv("CLICKHOUSE_PASSWORD","velocity_pass")

BATCH_SECONDS, BATCH_ROWS = 2.0, 500
COLUMNS = ["source", "event_type", "event_time", "collected_at", "summary", "metadata"]
TOPICS = ["velocity.solana", "velocity.bluesky", "velocity.wikipedia"]


def get_ch():
    return clickhouse_connect.get_client(
        host=CH_HOST, port=8123, username="default",
        password=CH_PASS, database="velocity_lab"
    )


def to_row(ev: dict) -> list:
    now = datetime.now(timezone.utc)
    return [
        ev.get("source", ""),
        ev.get("event_type", ""),
        datetime.fromisoformat(ev["timestamp"]) if ev.get("timestamp") else now,
        now,
        ev.get("summary", "")[:400],
        json.dumps({k: v for k, v in ev.items() if k not in ("source", "event_type", "timestamp", "summary")}),
    ]


async def next_batch(consumer) -> list:
    """
    Micro-batch: everything that arrives in BATCH_SECONDS, at most BATCH_ROWS events.
    ClickHouse likes a few big inserts much better than many small ones. The time limit
    also means that the last events of a stream that goes quiet are not left waiting.
    """
    rows, deadline = [], time.monotonic() + BATCH_SECONDS
    while len(rows) < BATCH_ROWS and (left := deadline - time.monotonic()) > 0:
        batches = await consumer.getmany(timeout_ms=int(left * 1000), max_records=BATCH_ROWS - len(rows))
        for msgs in batches.values():
            for msg in msgs:
                try:
                    rows.append(to_row(msg.value))
                except (ValueError, TypeError, AttributeError) as e:
                    print(f"[consumer] Skipped a broken event at offset {msg.offset}: {e}", flush=True)
    return rows


async def insert_with_retry(ch, rows: list):
    """Keep trying: while ClickHouse is down the events stay safe in Kafka and the lag grows."""
    while True:
        try:
            ch.insert("events", rows, column_names=COLUMNS)
            return
        except Exception as e:
            print(f"[consumer] ClickHouse write error, retrying in 3 s: {e}", flush=True)
            await asyncio.sleep(3)


async def consume():
    ch = get_ch()

    consumer = AIOKafkaConsumer(
        *TOPICS,
        bootstrap_servers=KAFKA_BOOTSTRAP,
        group_id="clickhouse-sink",      # students see this in Kafka UI
        auto_offset_reset="earliest",
        enable_auto_commit=False,        # we commit ourselves, after the insert
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
    )
    await consumer.start()
    print(f"[consumer] Started. Subscribed to: {TOPICS}")

    try:
        while True:
            rows = await next_batch(consumer)
            if not rows:
                continue
            await insert_with_retry(ch, rows)
            # Commit AFTER the insert. If the consumer dies in between, Kafka delivers these
            # events again: at-least-once delivery, so a few duplicates but no lost events.
            await consumer.commit()
            print(f"[consumer] Flushed {len(rows)} events to ClickHouse", flush=True)
    finally:
        await consumer.stop()


if __name__ == "__main__":
    asyncio.run(consume())
