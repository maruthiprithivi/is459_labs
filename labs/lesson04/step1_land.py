"""Step 1 · Land a week of raw data from three sources (about 2 minutes)
ShopLah's data lake receives, every day:
  - orders     CSV files from the shop (one file per day)
  - customers  JSON lines from the mobile app (nested address)
  - products   one CSV from the catalogue team

Days 1-6 look the same. On day 7 the shop team added a column without telling
anyone. That is schema drift, and the crawler in step 2 should catch it.

Run:  python labs/lesson04/step1_land.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from sim.catalogue import products

LAKE = Path("data/lake/loading")
REGIONS = {"North": ["Woodlands", "Yishun", "Sembawang"], "East": ["Tampines", "Bedok", "Pasir Ris"],
           "West": ["Jurong", "Clementi", "Bukit Batok"], "Central": ["Bishan", "Toa Payoh", "Novena"],
           "North-East": ["Punggol", "Sengkang", "Hougang"]}


def main(rows_per_day: int = 30000, seed: int = 404):
    rng = np.random.default_rng(seed)
    cat = pd.DataFrame(products())
    (LAKE / "source=catalogue").mkdir(parents=True, exist_ok=True)
    cat[["product_id", "name", "category", "price"]].to_csv(LAKE / "source=catalogue/products.csv", index=False)

    # Customers: nested JSON, like an app would send.
    cust_dir = LAKE / "source=app_customers"
    cust_dir.mkdir(parents=True, exist_ok=True)
    with open(cust_dir / "customers.jsonl", "w") as f:
        for i in range(1, 20001):
            region = str(rng.choice(list(REGIONS), p=[.12, .30, .20, .13, .25]))
            town = str(rng.choice(REGIONS[region]))
            f.write(json.dumps({"customer_id": f"C{i:05d}", "joined": f"20{rng.integers(19, 27)}-0{rng.integers(1, 10)}-15",
                                "address": {"town": town, "region": region}, "tier": str(rng.choice(["basic", "plus", "vip"], p=[.7, .25, .05]))}) + "\n")

    weights = 1 / np.arange(1, len(cat) + 1) ** 0.8
    weights = rng.permutation(weights / weights.sum())
    total = 0
    for d in range(7):
        day = pd.Timestamp("2026-12-12") + pd.Timedelta(days=d)
        n = int(rows_per_day * (2.5 if d == 0 else 1))     # sale day is busier
        idx = rng.choice(len(cat), size=n, p=weights)
        df = pd.DataFrame({
            "order_id": [f"{day:%m%d}-{i:06d}" for i in range(n)],
            "order_time": (day + pd.to_timedelta(rng.integers(0, 86400, n), unit="s")).strftime("%Y-%m-%d %H:%M:%S"),
            # about 1.5% are guest checkouts with no app profile: "GUEST"
            "customer_id": np.where(rng.random(n) < 0.015, "GUEST", [f"C{c:05d}" for c in rng.integers(1, 20001, n)]),
            "product_id": cat["product_id"].to_numpy()[idx],
            "quantity": rng.choice([1, 1, 1, 2, 3], size=n),
            "unit_price": cat["price"].to_numpy()[idx],
            "channel": rng.choice(["app", "web", "store"], size=n, p=[.6, .3, .1]),
        })
        if d == 6:
            df["voucher_code"] = np.where(rng.random(n) < 0.2, "XMAS10", "")   # the surprise column
        folder = LAKE / f"source=shop_orders/dt={day:%Y-%m-%d}"
        folder.mkdir(parents=True, exist_ok=True)
        df.to_csv(folder / "orders.csv", index=False)
        total += n
        print(f"   {folder / 'orders.csv'}   {n:>7,} rows")
    print(f"\nLanded {total:,} orders, 20,000 customers and {len(cat)} products in {LAKE}")


if __name__ == "__main__":
    main()
