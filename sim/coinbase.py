"""Replay of the Coinbase Exchange public market-data API (Lesson 2).

The lab calls the real API at https://api.exchange.coinbase.com first. This router
serves a recorded copy of the same endpoints under /cb, so the lab still works
without internet and every student gets the same numbers for the discussion.

  GET /cb/products                         the three recorded products
  GET /cb/products/{id}                    one product
  GET /cb/products/{id}/ticker             latest trade, bid and ask (?tick=N moves the clock N x 2 s)
  GET /cb/products/{id}/candles            [time, low, high, open, close, volume], newest first
  GET /cb/products/{id}/trades             newest first, 100 a page, CB-AFTER / CB-BEFORE cursors

Like the real API it allows 10 requests a second per client with a burst of 15,
then answers 429.
"""
import json
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/cb", tags=["Coinbase replay (Lesson 2)"])
SNAP = json.loads((Path(__file__).parent / "replay" / "coinbase_snapshot.json").read_text())
PRODUCTS = {p["id"]: p for p in SNAP["products"]}
RATE, BURST = 10.0, 15.0
_bucket = defaultdict(lambda: [BURST, time.monotonic()])   # client -> [tokens, last refill]


def _limited(request: Request):
    """Token bucket: 10 requests a second, burst of 15, per client address.

    The bucket refills only after a pause of a tenth of a second (the time one token takes).
    So a client that never pauses is refused at the same request on a fast and on a slow laptop.
    """
    b = _bucket[request.client.host if request.client else "?"]
    now = time.monotonic()
    if now - b[1] >= 1 / RATE:
        b[0] = min(BURST, b[0] + (now - b[1]) * RATE)
    b[1] = now
    if b[0] < 1:
        return JSONResponse({"message": "Public rate limit exceeded"}, status_code=429,
                            headers={"Retry-After": "1"})
    b[0] -= 1
    return None


def _missing(pid):
    return JSONResponse({"message": "NotFound"}, status_code=404) if pid not in PRODUCTS else None


def _epoch(value):
    """Accept ISO 8601 (2026-11-16T09:00:00Z) or epoch seconds, like the real API."""
    try:
        return int(float(value))
    except ValueError:
        return int(datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc).timestamp())


@router.get("/reset")
def reset(request: Request):
    """Refill this client's rate-limit bucket (used between lab steps)."""
    _bucket.pop(request.client.host if request.client else "?", None)
    return {"ok": True}


@router.get("/products")
def products(request: Request):
    return _limited(request) or SNAP["products"]


@router.get("/products/{pid}")
def product(pid: str, request: Request):
    return _limited(request) or _missing(pid) or PRODUCTS[pid]


@router.get("/products/{pid}/ticker")
def ticker(pid: str, request: Request, tick: int = -1):
    """Latest trade. `tick` is only in the replay: tick=N answers as if N x 2 seconds
    had passed since the start of the recorded 15 minutes; without it you get the last trade."""
    err = _limited(request) or _missing(pid)
    if err:
        return err
    trades = SNAP["trades"][pid]                       # newest first
    if tick >= 0:
        t0 = _epoch(trades[-1]["time"][:19] + "Z")
        seen = [t for t in trades if _epoch(t["time"][:19] + "Z") <= t0 + tick * 2]
        last = seen[0] if seen else trades[-1]
    else:
        last = trades[0]
    price = float(last["price"])
    inc = float(PRODUCTS[pid]["quote_increment"])
    volume = sum(c[5] for c in SNAP["candles"][pid])
    return {"ask": f"{price + inc:.2f}", "bid": f"{price - inc:.2f}", "volume": f"{volume:.8f}",
            "trade_id": last["trade_id"], "price": f"{price:.2f}", "size": last["size"],
            "time": last["time"], "rfq_volume": "0"}


@router.get("/products/{pid}/candles")
def candles(pid: str, request: Request, granularity: int = 900, start: str = "", end: str = ""):
    err = _limited(request) or _missing(pid)
    if err:
        return err
    if granularity != SNAP["granularity"]:
        return JSONResponse({"message": f"The replay only has granularity={SNAP['granularity']} (15 minutes). "
                                        "Ask the live API for 60, 300, 3600, 21600 or 86400."}, status_code=400)
    rows = SNAP["candles"][pid]                        # newest first
    asked = len(rows)
    if start and end:
        try:
            a, b = _epoch(start), _epoch(end)
        except ValueError:
            return JSONResponse({"message": "start and end must be ISO 8601 times"}, status_code=400)
        asked = (b - a) // granularity
        rows = [r for r in rows if a <= r[0] <= b]
    if asked > 300:
        return JSONResponse({"message": "granularity too small for the requested time range. "
                                        "Count of aggregations requested exceeds 300"}, status_code=400)
    return rows


@router.get("/products/{pid}/trades")
def trades(pid: str, request: Request, limit: int = 100, after: int = 0, before: int = 0):
    """Newest first. `after` returns trades older than that trade_id (the next page)."""
    err = _limited(request) or _missing(pid)
    if err:
        return err
    limit = max(1, min(limit, 100))
    rows = SNAP["trades"][pid]
    if after:
        rows = [t for t in rows if t["trade_id"] < after]
    if before:
        rows = [t for t in rows if t["trade_id"] > before]
    page = rows[:limit]
    headers = {}
    if page:
        headers["CB-BEFORE"] = str(page[0]["trade_id"])
        if len(rows) > limit:
            headers["CB-AFTER"] = str(page[-1]["trade_id"])
    return JSONResponse(page, headers=headers)
