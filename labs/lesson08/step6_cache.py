"""Step 6 · Recompute or cache? (homework, about 5 minutes)
Spark is lazy, so each action starts again from the files. Here three reports use the same joined
table. First each one rebuilds it; then cache() keeps it in memory after the first report.

Run:  python labs/lesson08/step6_cache.py --hold    (then open the Storage tab of the Spark UI)
"""
from pyspark.sql import functions as F

from nightly import Watch, arguments, finish, get_spark, make_data, size, tables


def main():
    args = arguments(__doc__)
    make_data(args.orders)
    spark = get_spark("step6-cache")
    orders, customers = tables(spark)
    enriched = (orders.filter(F.col("status") == "paid").join(customers, "customer_id")
                .select("segment", "region", F.hour("ordered_at").alias("hour"), "amount"))   # only what the reports use
    enriched.groupBy("segment").count().collect()                                             # warm-up

    results = {}
    for name in ("no cache", "cache()"):
        if name == "cache()":
            enriched.cache()
        for column in ("segment", "region", "hour"):
            with Watch(spark) as job:
                enriched.groupBy(column).agg(F.sum("amount")).collect()
            results[name, column] = job.seconds

    print(f"   {'Report by':<12}{'no cache':>12}{'cache()':>12}")
    for column in ("segment", "region", "hour"):
        print(f"   {column:<12}{results['no cache', column]:>10.1f} s{results['cache()', column]:>10.1f} s")
    print(f"   {'all three':<12}" + "".join(f"{sum(v for (n, _), v in results.items() if n == name):>10.1f} s"
                                            for name in ("no cache", "cache()")))
    stored = job.get("/storage/rdd")
    disk = sum(r["diskUsed"] for r in stored)
    print(f"\nThe cache holds {size(sum(r['memoryUsed'] for r in stored))} in memory and {size(disk) if disk else 'nothing'} on disk.")
    print("The first cached report also fills the cache: compare it with the first report without one.")
    if args.hold:
        input("Storage tab: http://localhost:4040/storage/  Press Enter to stop... ")
    enriched.unpersist()
    finish(spark, False)


if __name__ == "__main__":
    main()
