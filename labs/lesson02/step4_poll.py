"""Step 4 · Poll: "anything new?"
A REST API only answers when asked. To follow a price you have to keep asking
(polling). We poll the BTC-USD ticker every 2 seconds and count how often the
answer was actually new.

Run:  python labs/lesson02/step4_poll.py          (replay: the clock is simulated, so it takes 3 seconds)
      python labs/lesson02/step4_poll.py --live   (the real API, 20 polls over 40 seconds)
"""
import argparse
import time

from cb import get, reset_replay_limit

POLLS, EVERY = 20, 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    src = "live" if ap.parse_args().live else "replay"
    reset_replay_limit()

    print(f"Polling BTC-USD every {EVERY} seconds, {POLLS} times ({src})")
    print(f"   {'poll':>4}  {'at':>5}  {'price':>10}  {'trade_id':>11}  result")
    last_id, first_id, new, same = None, None, 0, 0
    for i in range(POLLS):
        params = {"tick": i} if src == "replay" else None
        r, used, _ = get("/products/BTC-USD/ticker", params, source=src)
        if used != src:                                # live stopped answering: do not mix two sources
            if i > 0:
                raise SystemExit("   The live API stopped answering part way. Run again without --live.")
            src = used
            r, used, _ = get("/products/BTC-USD/ticker", {"tick": i}, source=src)
        t = r.json()
        changed = t["trade_id"] != last_id
        new, same = new + changed, same + (not changed)
        print(f"   {i + 1:>4}  {i * EVERY:>4}s  {float(t['price']):>10,.2f}  {t['trade_id']:>11}  {'new trade' if changed else 'nothing new'}")
        last_id = t["trade_id"]
        first_id = first_id or last_id
        time.sleep(EVERY if used == "live" else 0.12)
    happened = last_id - first_id + 1                  # trade ids count up by one
    print(f"\n   {POLLS} polls: {new} brought a new trade, {same} brought nothing new.")
    print(f"   {happened} trades happened in those {(POLLS - 1) * EVERY} seconds. Polling saw {new} of them and missed {happened - new}.")
    print(f"   Polling every {EVERY} s for a day is {24 * 3600 // EVERY:,} calls for one coin.")
    print("   Coinbase also offers a WebSocket feed, where the server pushes each trade to you as it happens.")


if __name__ == "__main__":
    main()
