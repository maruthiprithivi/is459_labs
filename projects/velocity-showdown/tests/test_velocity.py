"""Tests for the collector and the consumer with an in-memory stand-in for Kafka.

No Docker or internet needed. From projects/velocity-showdown:
    pip install -r collector/requirements.txt -r consumer/requirements.txt
    python -m unittest discover -s tests -v
"""
import asyncio
import importlib.util
import json
import sys
import time
import types
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


collector = load("velocity_collector", ROOT / "collector/main.py")
consumer = load("velocity_consumer", ROOT / "consumer/main.py")


class FakeConsumer:
    """Hands out queued events; remembers what was committed."""

    def __init__(self, values):
        self.values, self.position, self.committed = values, 0, 0

    async def getmany(self, timeout_ms, max_records):
        chunk = self.values[self.position:self.position + min(max_records, 40)]
        if not chunk:
            await asyncio.sleep(timeout_ms / 1000)
        self.position += len(chunk)
        return {"partition-0": [types.SimpleNamespace(value=v, offset=i) for i, v in enumerate(chunk)]} if chunk else {}


def event(i):
    return {"source": "solana", "event_type": "slot", "slot": i, "summary": f"Slot {i}",
            "timestamp": datetime.now(timezone.utc).isoformat()}


class ConsumerTests(unittest.IsolatedAsyncioTestCase):
    async def test_batches_are_grouped_not_one_insert_per_event(self):
        with patch.object(consumer, "BATCH_SECONDS", 0.2):
            fake = FakeConsumer([event(i) for i in range(620)])
            sizes = [len(await consumer.next_batch(fake)) for _ in range(2)]
        self.assertEqual(sizes, [500, 120])

    async def test_a_quiet_stream_still_flushes(self):
        with patch.object(consumer, "BATCH_SECONDS", 0.2):
            rows = await consumer.next_batch(FakeConsumer([event(1)]))
        self.assertEqual(len(rows), 1)
        self.assertEqual(json.loads(rows[0][5]), {"slot": 1})

    async def test_broken_event_is_skipped(self):
        with patch.object(consumer, "BATCH_SECONDS", 0.2):
            rows = await consumer.next_batch(FakeConsumer([event(1), {"timestamp": "not a date"}, event(2)]))
        self.assertEqual(len(rows), 2)

    async def test_clickhouse_outage_is_retried_not_dropped(self):
        calls = []

        class FlakyClickHouse:
            def insert(self, table, rows, column_names):
                calls.append(len(rows))
                if len(calls) < 3:
                    raise ConnectionError("down")

        real_sleep = asyncio.sleep
        with patch.object(consumer.asyncio, "sleep", lambda s: real_sleep(0)):
            await consumer.insert_with_retry(FlakyClickHouse(), [["row"]] * 7)
        self.assertEqual(calls, [7, 7, 7])


class CollectorTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.running = []

        async def fake_source(session, producer):
            self.running.append(1)
            try:
                await asyncio.sleep(3600)
            finally:
                self.running.pop()

        async def fake_producer():
            return object()

        for target, name, value in ((collector, "COLLECTORS", dict.fromkeys(collector.COLLECTORS, fake_source)),
                                    (collector, "get_producer", fake_producer)):
            p = patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)
        collector.stop_all()

    async def test_speed_meter_is_not_capped_at_20(self):
        ts = collector.state["sources"]["bluesky"]["ts"]
        ts.clear()
        for _ in range(450):
            ts.append(time.time())
        self.assertEqual(collector.eps("bluesky"), 45.0)
        ts.clear()

    async def test_stop_then_start_never_doubles_a_source(self):
        for _ in range(3):
            await collector.start()
            await asyncio.sleep(0.05)
            self.assertEqual(len(self.running), 3)
            await collector.stop()
        await asyncio.sleep(0.05)
        self.assertEqual(self.running, [])

    async def test_one_source_can_stop_and_resume(self):
        await collector.start()
        await collector.stop_source("bluesky")
        await asyncio.sleep(0.05)
        self.assertEqual(len(self.running), 2)
        self.assertFalse((await collector.status())["sources"]["bluesky"]["running"])
        await collector.start_source("bluesky")
        await asyncio.sleep(0.05)
        self.assertEqual(len(self.running), 3)
        await collector.stop()

    async def test_start_reports_kafka_not_ready(self):
        async def broken():
            raise ConnectionError("no broker")
        with patch.object(collector, "get_producer", broken), self.assertRaises(HTTPException) as caught:
            await collector.start()
        self.assertEqual(caught.exception.status_code, 503)
        self.assertFalse(collector.state["is_running"])

    async def test_start_clears_the_storage_warning(self):
        collector.state["paused_reason"] = "storage_limit"
        await collector.start()
        self.assertIsNone((await collector.status())["paused_reason"])
        await collector.stop()


if __name__ == "__main__":
    unittest.main()
