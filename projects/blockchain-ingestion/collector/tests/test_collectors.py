"""Collector tests against a fake Bitcoin and Solana API. No internet or ClickHouse needed.

Run in the container:  docker compose exec collector python -m unittest discover -s tests -v
"""
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from aiohttp import web

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main  # noqa: E402
from collectors.bitcoin_collector import BitcoinCollector  # noqa: E402
from collectors.solana_collector import SolanaCollector  # noqa: E402

HASH = "0" * 60 + "beef"


class FakeClickHouse:
    """Keeps inserted rows, and is as strict about their shape as clickhouse_connect."""

    def __init__(self, state=None):
        self.rows, self.state = {}, state

    def insert(self, table, data, column_names="*"):
        for row in data:
            if isinstance(row, dict) or column_names == "*" or len(row) != len(column_names):
                raise TypeError("insert() needs rows as sequences plus column_names")
            self.rows.setdefault(table, []).append(dict(zip(column_names, row)))

    def query(self, sql):
        return type("Result", (), {"result_rows": [self.state]})


class FakeChains:
    """latest: newest Solana slot. skipped: slots without a block."""

    def __init__(self, latest=105, skipped=(), error=None):
        self.latest, self.skipped, self.error = latest, set(skipped), error

    async def solana(self, request):
        body = await request.json()

        def answer(**kw):
            return web.json_response({"jsonrpc": "2.0", "id": 1, **kw})
        if self.error:
            return answer(error={"code": self.error, "message": "fake error"})
        if body["method"] == "getSlot":
            return answer(result=self.latest)
        slot, options = body["params"]
        if options["maxSupportedTransactionVersion"] < 1:      # what the real network answers
            return answer(error={"code": -32015, "message": "Transaction version (1) is not supported by the requesting client"})
        if slot in self.skipped:
            return answer(error={"code": -32007, "message": f"Slot {slot} was skipped"})
        txs = [{"meta": {"fee": 5000, "err": None}, "transaction": {"signatures": [f"{slot}-{i}".ljust(88, "x")]}}
               for i in range(60)]
        return answer(result={"blockHeight": slot - 1, "blockhash": "B" * 44, "blockTime": 1767000000,
                              "parentSlot": slot - 1, "previousBlockhash": "A" * 44, "transactions": txs})

    async def bitcoin(self, request):
        path = request.path
        if path == "/blocks/tip/height":
            return web.Response(text="900000")
        if path.startswith("/block-height/"):
            return web.Response(text=HASH)
        if path.endswith("/txids"):
            return web.json_response([f"{i:064x}" for i in range(40)])
        if path.startswith("/block/"):
            return web.json_response({"id": HASH, "timestamp": 1767000000, "previousblockhash": HASH, "merkle_root": HASH,
                                      "difficulty": 1.5e14, "nonce": 1, "size": 1500000, "weight": 3990000, "tx_count": 2500})
        txid = path.rsplit("/", 1)[1]
        return web.json_response({"txid": txid, "size": 250, "weight": 600, "vin": [{}], "vout": [{}, {}],
                                  "fee": 0 if int(txid, 16) == 0 else 1200})


class CollectorTests(unittest.IsolatedAsyncioTestCase):
    async def serve(self, chains):
        app = web.Application()
        app.router.add_post("/solana", chains.solana)
        app.router.add_get("/{tail:.*}", chains.bitcoin)
        runner = web.AppRunner(app)
        await runner.setup()
        self.addAsyncCleanup(runner.cleanup)
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        return f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}"

    async def test_solana_steps_over_skipped_slots(self):
        url = await self.serve(FakeChains(latest=105, skipped={101, 102, 104}))
        db, collector = FakeClickHouse(), SolanaCollector(url + "/solana")
        collector.last_slot = 99
        for _ in range(4):
            await collector.collect(db)
        self.assertEqual([b["slot"] for b in db.rows["solana_blocks"]], [100, 103, 105])
        self.assertEqual(len(db.rows["solana_transactions"]), 150)      # 50 of the 60 in each block

    async def test_every_cycle_records_a_metric(self):
        url = await self.serve(FakeChains())
        db = FakeClickHouse()
        await SolanaCollector(url + "/solana").collect(db)
        await BitcoinCollector(url).collect(db)
        metrics = db.rows["collection_metrics"]
        self.assertEqual([(m["source"], m["records_collected"], m["error_count"]) for m in metrics],
                         [("solana", 51, 0), ("bitcoin", 26, 0)])

    async def test_api_error_is_counted_not_hidden(self):
        url = await self.serve(FakeChains(error=429))
        db = FakeClickHouse()
        await SolanaCollector(url + "/solana").collect(db)
        self.assertEqual(db.rows["collection_metrics"][0]["error_count"], 1)
        self.assertIn("429", db.rows["collection_metrics"][0]["error_message"])

    async def test_bitcoin_coinbase_warning_reaches_data_quality(self):
        url = await self.serve(FakeChains())
        db = FakeClickHouse()
        await BitcoinCollector(url).collect(db)
        warnings = [q for q in db.rows["data_quality"] if q["record_type"] == "transaction"]
        self.assertEqual(len(warnings), 1)
        self.assertIn("coinbase", warnings[0]["warnings"])

    async def test_safety_limits(self):
        naive_now = datetime.now(timezone.utc).replace(tzinfo=None)      # what clickhouse_connect returns
        with patch.dict("os.environ", MAX_COLLECTION_TIME_MINUTES="10", MAX_DATA_SIZE_GB="5"):
            for minutes, size, expected in ((1, 0, True), (11, 0, False), (1, 6 * 1024**3, False)):
                db = FakeClickHouse(state=(naive_now - timedelta(minutes=minutes), 1, size))
                within, reason = await main.check_safety_limits(db)
                self.assertEqual(within, expected, reason)


if __name__ == "__main__":
    unittest.main()
