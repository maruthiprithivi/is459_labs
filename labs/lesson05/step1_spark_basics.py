"""Step 1 · Meet Spark: partitions and lazy evaluation (about 5 minutes)
Spark splits data into PARTITIONS and works on them in parallel, one TASK per
partition. Transformations (filter, select, groupBy) are LAZY: Spark only
writes a plan. Work happens when you call an ACTION (count, show, write).

We run Spark in "local mode": your laptop's cores play the role of an EMR
cluster's worker nodes. Open the Spark UI at http://localhost:4040 while it runs.

Run:  python labs/lesson05/step1_spark_basics.py
      python labs/lesson05/step1_spark_basics.py --hold   (keeps the UI open until you press Enter)
"""
import argparse
import time
from pathlib import Path

from spark_session import events_path, get_spark


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hold", action="store_true")
    args = ap.parse_args()
    spark = get_spark("step1-basics")
    df = spark.read.parquet(str(events_path()))

    print(f"1. Partitions Spark made from the files: {df.rdd.getNumPartitions()}")
    print(f"   Cores Spark may use (local[*]):        {spark.sparkContext.defaultParallelism}")

    df.filter(df.price > 0).select("price")          # warm-up: the first plan also loads Spark's planner
    t = time.perf_counter()
    purchases = df.filter(df.event_type == "purchase").select("product_id", "price", "quantity")
    t_plan = time.perf_counter() - t
    t = time.perf_counter()
    n = purchases.count()
    t_count = time.perf_counter() - t
    print(f"2. filter + select took {t_plan * 1000:6.1f} ms   (lazy: only a plan)")
    print(f"   count() took         {t_count * 1000:6.1f} ms   (action: real work) -> {n:,} purchases")

    t = time.perf_counter()
    purchases.cache().count()
    purchases.count()
    t_cached = time.perf_counter() - t
    print(f"3. After cache(), two more counts took {t_cached * 1000:.0f} ms in total")

    print("4. The physical plan Spark will run:")
    purchases.explain()
    if args.hold:
        input("Spark UI: http://localhost:4040  (Jobs, Stages, Storage). Press Enter to stop... ")
    spark.stop()


if __name__ == "__main__":
    main()
