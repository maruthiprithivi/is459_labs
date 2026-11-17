"""Step 2 · Run a Spark job, the kind you would submit to EMR (about 5 minutes)
The job: for every 10 minutes of the sale, revenue per product category,
written as Parquet partitioned by time slot. The groupBy forces a SHUFFLE: rows with the same
key must move to the same task, like the "reduce" side of MapReduce.

Run:  python labs/lesson05/step2_job.py
      On EMR the same file runs with:  spark-submit step2_job.py
"""
import time
from pathlib import Path

from pyspark.sql import functions as F

from spark_session import events_path, get_spark

OUT = Path("data/lesson05/revenue_by_slot")


def main():
    spark = get_spark("step2-job")
    t = time.perf_counter()
    events = spark.read.parquet(str(events_path()))
    products = spark.read.csv("data/lesson01/products.csv", header=True, inferSchema=True).select("product_id", "category")

    result = (events
              .filter((F.col("event_type") == "purchase") & (F.col("price") > 0))
              .withColumn("slot", F.concat(F.date_format("event_time", "HH:"),
                                           F.lpad((F.floor(F.minute("event_time") / 10) * 10).cast("string"), 2, "0")))
              .join(F.broadcast(products), "product_id")
              .groupBy("slot", "category")
              .agg(F.round(F.sum(F.col("price") * F.col("quantity")), 2).alias("revenue"),
                   F.count("*").alias("orders")))
    result.write.mode("overwrite").partitionBy("slot").parquet(str(OUT))
    took = time.perf_counter() - t

    files = list(OUT.rglob("*.parquet"))
    folders = sorted(p.name for p in OUT.glob("slot=*"))
    print(f"1. Job finished in {took:.1f}s")
    print(f"2. Output: {len(folders)} time-slot folders, {len(files)} Parquet files in {OUT}")
    top = spark.read.parquet(str(OUT)).orderBy(F.desc("revenue")).limit(5).collect()
    print("3. Top 5 time slot x category by revenue:")
    for r in top:
        print(f"      {r['slot']}  {r['category']:<8} S${r['revenue']:>12,.2f}   {r['orders']:>5} orders")
    slots = spark.read.parquet(str(OUT)).groupBy("slot").agg(F.sum("revenue").alias("rev")).orderBy("slot").collect()
    print("4. Revenue by 10-minute slot:")
    print("      " + "   ".join(f"{r['slot']} S${r['rev'] / 1e6:.1f}M" for r in slots))
    spark.stop()


if __name__ == "__main__":
    main()
