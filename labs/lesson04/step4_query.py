"""Step 4 · Query the lake like Athena, then chart it (about 3 minutes)
Athena charges US$5 per terabyte it scans, so HOW you store data decides what
a question costs. We ask one question three ways and count the bytes read:

  "Revenue by region on 13 December"

  A. raw CSV            every byte of every orders file
  B. curated Parquet    only the columns the query needs
  C. Parquet + partition only the 13 December folder

Then we save a bar chart, the job QuickSight would do.

Run:  python labs/lesson04/step4_query.py
"""
from pathlib import Path

import duckdb
import pyarrow.parquet as pq

from labs.needs import need

RAW = Path("data/lake/loading/source=shop_orders")
CUR = Path("data/lake/curated")
OUT = Path("data/lesson04")
SCALE = 100_000          # pretend the lake is 100,000x bigger, like a real company's
PRICE_PER_TB = 5.0


def parquet_bytes(files, cols):
    total = 0
    for f in files:
        meta = pq.ParquetFile(f).metadata
        for rg in range(meta.num_row_groups):
            g = meta.row_group(rg)
            for c in range(g.num_columns):
                if g.column(c).path_in_schema in cols:
                    total += g.column(c).total_compressed_size
    return total


def main():
    need(CUR / "dim_customer.parquet", 4, 3)
    OUT.mkdir(parents=True, exist_ok=True)
    dims = [CUR / "dim_customer.parquet"]
    a = sum(p.stat().st_size for p in RAW.rglob("orders.csv")) + RAW.parent.joinpath("source=app_customers/customers.jsonl").stat().st_size
    fact_all = sorted((CUR / "fact_sales").rglob("*.parquet"))
    fact_13 = sorted((CUR / "fact_sales" / "dt=2026-12-13").rglob("*.parquet"))
    fact_columns = {"customer_key", "revenue"}
    b = parquet_bytes(fact_all, fact_columns) + parquet_bytes(dims, {"customer_key", "region"})
    c = parquet_bytes(fact_13, fact_columns) + parquet_bytes(dims, {"customer_key", "region"})

    rows = duckdb.sql(f"""
        SELECT d.region, round(sum(f.revenue)) AS revenue
        FROM read_parquet('{CUR}/fact_sales/dt=2026-12-13/*.parquet') f
        JOIN read_parquet('{CUR}/dim_customer.parquet') d USING (customer_key)
        GROUP BY d.region ORDER BY revenue DESC""").fetchall()

    print("Revenue by region, 13 December:")
    for region, rev in rows:
        print(f"   {region:<11} S${rev:>12,.0f}")
    print("\nBytes scanned for that one question:")
    for label, n in (("A. raw CSV", a), ("B. Parquet, 2 columns", b), ("C. Parquet + partition", c)):
        cost = n * SCALE / 1e12 * PRICE_PER_TB
        print(f"   {label:<24} {n / 1e6:>8.2f} MB   at {SCALE:,}x scale: US${cost:>9,.2f} per query")
    print(f"\nC reads {a / c:,.0f}x fewer bytes than A.")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh([r[0] for r in rows][::-1], [r[1] for r in rows][::-1], color="#1F5AE0")
    ax.set_title("ShopLah revenue by region, 13 Dec 2026")
    ax.set_xlabel("S$")
    fig.tight_layout()
    fig.savefig(OUT / "revenue_by_region.png", dpi=150)
    print(f"Chart saved to {OUT / 'revenue_by_region.png'} (open it in JupyterLab)")


if __name__ == "__main__":
    main()
