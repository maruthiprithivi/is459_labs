"""End-to-end check, run inside the collector container by verify.sh and verify.ps1.

1. Sends one labelled test event through Kafka and waits for the consumer to store it in ClickHouse.
2. Starts a short collection and reports which live streams deliver events on this network.
A stream that your network blocks is a warning, not a failure: the lab works with the others.
"""
import asyncio
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone

import aiohttp
from aiokafka import AIOKafkaProducer

from main import CH_HTTP, CH_PASS, KAFKA_BOOTSTRAP, TOPICS

API = os.environ.get("COLLECTOR_URL", "http://localhost:8000")


def fail(message):
    print(f"FAIL  {message}\n      More help: README.md, Troubleshooting. Logs: docker compose logs --tail 30")
    sys.exit(1)


def call(path, method="GET"):
    with urllib.request.urlopen(urllib.request.Request(API + path, method=method), timeout=30) as r:
        return json.load(r)


async def clickhouse(sql):
    async with aiohttp.ClientSession() as s:
        async with s.post(CH_HTTP, data=sql, auth=aiohttp.BasicAuth("default", CH_PASS)) as r:
            text = await r.text()
            if r.status != 200:
                raise RuntimeError(text[:200])
            return text.strip()


async def check_pipeline():
    producer = AIOKafkaProducer(bootstrap_servers=KAFKA_BOOTSTRAP, value_serializer=lambda v: json.dumps(v).encode())
    try:
        await producer.start()
    except Exception as e:
        fail(f"Cannot reach Kafka: {e}")
    mark = f"verify {uuid.uuid4()}"
    try:
        await producer.send_and_wait(TOPICS["wikipedia"], {
            "source": "verify", "event_type": "test", "summary": mark,
            "timestamp": datetime.now(timezone.utc).isoformat()})
    finally:
        await producer.stop()
    print("PASS  Kafka accepted a test event")
    last = "not there yet"
    for _ in range(30):
        try:
            if await clickhouse(f"SELECT count() FROM velocity_lab.events WHERE summary = '{mark}'") != "0":
                await clickhouse("ALTER TABLE velocity_lab.events DELETE WHERE source = 'verify'")
                print("PASS  The consumer stored it in ClickHouse")
                return
        except Exception as e:
            last = e
        await asyncio.sleep(1)
    fail(f"The test event did not reach ClickHouse in 30 seconds ({last})")


def check_streams():
    ours = not call("/status")["is_running"]
    if ours:
        call("/start", "POST")
    try:
        before = {n: s["total"] for n, s in call("/status")["sources"].items() if s["enabled"]}
        waiting, deadline = set(before), time.monotonic() + 45
        while waiting and time.monotonic() < deadline:
            time.sleep(1)
            now = call("/status")["sources"]
            for name in sorted(waiting):
                if now[name]["total"] > before[name]:
                    print(f"PASS  Live stream works: {name}")
                    waiting.discard(name)
        for name in sorted(waiting):
            print(f"WARN  No events from {name} in 45 seconds. This network may block it; the others still work.")
    finally:
        if ours:
            call("/stop", "POST")
    return len(waiting) < len(before)


if __name__ == "__main__":
    asyncio.run(check_pipeline())
    try:
        any_stream = check_streams()
    except (urllib.error.URLError, OSError) as e:
        fail(f"The collector API does not answer: {e}")
    if any_stream:
        print("\nAll checks passed. Open http://localhost:3001")
    else:
        fail("The pipeline works, but none of the live streams can be reached. Is this laptop online?")
