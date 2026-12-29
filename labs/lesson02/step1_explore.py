"""Step 1 · Call a real API
One HTTP GET, no key, no login: ask Coinbase which markets exist, then ask for
the latest price of three coins. Look at what comes back before you use it:
the status code, the content type, the field names and the types.

Run:  python labs/lesson02/step1_explore.py            (live, falls back to the replay)
      python labs/lesson02/step1_explore.py --replay   (recorded copy only)
"""
import argparse
import json

from cb import COINS, LIVE, get


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--replay", action="store_true")
    src = "replay" if ap.parse_args().replay else "live"

    print("1. Which markets exist?   GET /products")
    r, used, secs = get("/products", source=src)
    products = r.json()
    print(f"   source: {used} · status {r.status_code} · {r.headers.get('content-type')} · "
          f"{len(r.content):,} bytes · {secs * 1000:.0f} ms")
    print(f"   {len(products)} products. One of them, exactly as it arrived:")
    btc = next(p for p in products if p["id"] == "BTC-USD")
    print("   " + json.dumps({k: btc[k] for k in ("id", "base_currency", "quote_currency", "quote_increment", "status")}))

    print("\n2. What is the price right now?   GET /products/{id}/ticker")
    print(f"   {'coin':<9}{'price':>12}{'bid':>12}{'ask':>12}   {'time (UTC)':<21}{'ms':>5}")
    for coin in COINS:
        r, used, secs = get(f"/products/{coin}/ticker", source=src)
        t = r.json()
        print(f"   {coin:<9}{t['price']:>12}{t['bid']:>12}{t['ask']:>12}   {t['time'][:19]:<21}{secs * 1000:>5.0f}")

    print("\n3. Look at the types before you calculate.")
    print(f"   ticker['price'] arrived as {type(t['price']).__name__}: {t['price']!r}")
    print(f"   ticker['trade_id'] arrived as {type(t['trade_id']).__name__}: {t['trade_id']!r}")
    print("   Prices are text, so '9' + '1' gives '91'. Convert with float() or Decimal() first.")

    print("\n   The same request without Python:")
    print(f"   docker compose exec lab curl -s {LIVE}/products/BTC-USD/ticker")
    if used == "live":
        print("\n   These are live prices: your numbers differ from your neighbour's.")


if __name__ == "__main__":
    main()
