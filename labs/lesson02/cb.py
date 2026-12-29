"""Small client for the Coinbase Exchange public market-data API.

LIVE   https://api.exchange.coinbase.com   the real thing: no key, 10 requests a second per IP
REPLAY http://sim:8000/cb                  a recorded copy inside the lab, same paths and shapes

`get()` tries the source you ask for. If the live API cannot be reached (no Wi-Fi,
a firewall, a 5xx) or refuses (403, 451, or 429 because the whole class shares one
campus IP address), it tells you and uses the replay, so the lab never stops.
"""
import os
import time

import requests

LIVE = "https://api.exchange.coinbase.com"
REPLAY = os.environ.get("SIM_URL", "http://localhost:8000") + "/cb"
HEADERS = {"User-Agent": "IS459-lab/2026 (student exercise)", "Accept": "application/json"}
COINS = ["BTC-USD", "ETH-USD", "SOL-USD"]
_warned = False


def get(path, params=None, source="live"):
    """Returns (response, source_used, seconds)."""
    global _warned
    if source == "live":
        try:
            t0 = time.perf_counter()
            r = requests.get(LIVE + path, params=params, headers=HEADERS, timeout=6)
            is_json = "json" in r.headers.get("content-type", "")      # a Wi-Fi login page is HTML
            if r.status_code < 500 and r.status_code not in (403, 429, 451) and is_json:
                return r, "live", time.perf_counter() - t0
            reason = f"HTTP {r.status_code}" if r.status_code != 200 else "the answer was not JSON"
        except requests.RequestException as e:
            reason = type(e).__name__
        if not _warned:
            print(f"   (live API not available: {reason}. Using the recorded replay instead.)")
            _warned = True
    t0 = time.perf_counter()
    r = requests.get(REPLAY + path, params=params, headers=HEADERS, timeout=10)
    return r, "replay", time.perf_counter() - t0


def reset_replay_limit():
    """Refill the replay's rate-limit bucket, so each step starts fresh."""
    requests.get(REPLAY + "/reset", timeout=10)
