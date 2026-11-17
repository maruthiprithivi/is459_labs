"""Step 5 · Value: one decision
ShopLah wants to let shoppers pay with crypto on 12.12. At checkout it shows a
price in the coin and holds it for 15 minutes while the shopper pays. If the
coin moves in those 15 minutes, ShopLah wins or loses the difference.
Which coin can it safely offer? Answer from the candles you saved in step 2.

Run:  python labs/lesson02/step5_value.py
"""
from pathlib import Path

import pandas as pd

OUT = Path("data/lesson02")
LIMIT = 0.5          # ShopLah accepts a move of up to 0.5% during the 15-minute hold


def main():
    f = OUT / "candles.parquet"
    if not f.exists():
        raise SystemExit("Run step 2 first: python labs/lesson02/step2_candles.py")
    c = pd.read_parquet(f)
    c["move_pct"] = (c["close"] / c["open"] - 1).abs() * 100      # how far the price moved inside 15 minutes

    print(f"{len(c)} candles, {c.coin.nunique()} coins, {c.time.min():%d %b %H:%M} to {c.time.max():%d %b %H:%M} Singapore time\n")
    print(f"   {'coin':<10}{'biggest 15-min move':<22}{'when':<15}{'on a US$100 basket':<21}windows over {LIMIT}%")
    rows = []
    for coin, g in c.groupby("coin"):
        worst = g.loc[g.move_pct.idxmax()]
        over = int((g.move_pct > LIMIT).sum())
        rows.append((coin, worst.move_pct, over))
        print(f"   {coin:<10}{f'{worst.move_pct:.2f}%':<22}{f'{worst.time:%d %b %H:%M}':<15}"
              f"{f'US${worst.move_pct:.2f}':<21}{over} of {len(g)}")
    steadiest = min(rows, key=lambda r: r[1])
    wildest = max(rows, key=lambda r: r[1])
    print(f"\n   Steadiest: {steadiest[0]} (worst move {steadiest[1]:.2f}%). Most volatile: {wildest[0]} (worst move {wildest[1]:.2f}%).")
    safe = [r[0] for r in rows if r[2] == 0]
    print(f"   Coins that stayed inside {LIMIT}% in every 15-minute window: {', '.join(safe) if safe else 'none'}.")
    print("\n   Decide: does ShopLah shorten the hold, add a margin to the price, or refresh the quote more often?")
    print("   Each choice changes how often you must call the API.")


if __name__ == "__main__":
    main()
