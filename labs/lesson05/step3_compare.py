"""Step 3 · Spark, pandas or DuckDB? (about 3 minutes)
The same question three ways: revenue per category from a million events.
On one laptop with this much data, Spark is often NOT the fastest. Spark pays
off when data no longer fits on one machine and you add more machines.

Run:  python labs/lesson05/step3_compare.py
"""
import time

import duckdb
import pandas as pd

from spark_session import events_path, get_spark

Q = "purchases with a positive price, revenue per product, top 5"


def timed(fn):
    t = time.perf_counter()
    out = fn()
    return time.perf_counter() - t, out


def main():
    path = events_path()

    def with_pandas():
        df = pd.read_parquet(path, columns=["event_type", "product_id", "price", "quantity"])
        df = df[(df.event_type == "purchase") & (df.price > 0)]
        return (df.price * df.quantity).groupby(df.product_id).sum().nlargest(5)

    def with_duckdb():
        return duckdb.sql(f"""SELECT product_id, sum(price * quantity) AS revenue
            FROM read_parquet('{path}/*.parquet') WHERE event_type = 'purchase' AND price > 0
            GROUP BY product_id ORDER BY revenue DESC LIMIT 5""").fetchall()

    t_spark_start, spark = timed(lambda: get_spark("step3-compare"))

    def with_spark():
        from pyspark.sql import functions as F
        df = spark.read.parquet(str(path))
        return (df.filter((F.col("event_type") == "purchase") & (F.col("price") > 0))
                  .groupBy("product_id").agg(F.sum(F.col("price") * F.col("quantity")).alias("revenue"))
                  .orderBy(F.desc("revenue")).limit(5).collect())

    results = [("pandas", *timed(with_pandas)), ("DuckDB", *timed(with_duckdb)), ("Spark", *timed(with_spark))]
    print(f"Question: {Q}\n")
    for name, secs, _ in results:
        print(f"   {name:<7} {secs:6.2f} s")
    print(f"   (Starting Spark itself took another {t_spark_start:.1f} s)")
    winner = min(results, key=lambda r: r[1])[0]
    print(f"\nFastest here: {winner}. Top product by revenue: {results[1][2][0][0]}")
    spark.stop()


if __name__ == "__main__":
    main()
