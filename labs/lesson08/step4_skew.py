"""Step 4 · One hot key (about 4 minutes)
A shuffle join sends all rows with the same key to the same task. If one key has far more rows
than the rest, one task gets most of the work: that is SKEW. This step looks for such a key,
then runs the shuffle join twice, with the skew handling of adaptive query execution (AQE)
off and on.

AQE leaves anything under 256 MB alone, which is more than this whole lab, so we lower its
limits to laptop size. We also use 16 partitions and stop AQE merging them, so that you can
see every task. On a cluster you would keep the defaults.

Run:  python labs/lesson08/step4_skew.py
"""
from statistics import median

from pyspark.sql import functions as F

from nightly import Watch, arguments, finish, get_spark, make_data, tables


def main():
    args = arguments(__doc__)
    make_data(args.orders)
    spark = get_spark("step4-skew", spark__sql__shuffle__partitions=16,
                      spark__sql__adaptive__coalescePartitions__enabled="false",
                      spark__sql__adaptive__advisoryPartitionSizeInBytes="4m",
                      spark__sql__adaptive__skewJoin__skewedPartitionThresholdInBytes="8m")
    if args.orders < 1_000_000:                       # a quick check has too little data for 8 MB
        spark.conf.set("spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes", "200k")
        spark.conf.set("spark.sql.adaptive.advisoryPartitionSizeInBytes", "100k")
    orders, customers = tables(spark)

    print("1. The customer_id values with the most orders:")
    total = orders.count()
    for r in orders.groupBy("customer_id").count().orderBy(F.desc("count"), "customer_id").limit(4).collect():
        print(f"      customer_id {r['customer_id']:>6}   {r['count']:>9,} orders   {r['count'] / total:6.2%}")

    joined = orders.join(customers, "customer_id")
    joined.limit(1).collect()                         # warm-up, so the two runs start equal
    print("2. The shuffle join, one line per task:")
    for number, setting in enumerate(("false", "true")):
        spark.conf.set("spark.sql.adaptive.skewJoin.enabled", setting)
        with Watch(spark) as job:
            orders.join(customers, "customer_id").write.format("noop").mode("overwrite").save()
        join = job.stages[-1]
        tasks = sorted(((t["taskMetrics"]["shuffleReadMetrics"]["recordsRead"], t["duration"] / 1000)
                        for t in job.tasks(join)), reverse=True)
        rows = [r for r, _ in tasks]
        print(f"\n   AQE skew handling {'on' if number else 'off'}: {len(tasks)} tasks, job time {job.seconds:.1f} s")
        for r, seconds in tasks:
            print(f"   {r:>10,} rows {seconds:>6.1f} s  {'#' * max(1, round(50 * r / total))}")
        print(f"   Biggest task {rows[0]:,} rows, median {median(rows):,.0f} rows")
    finish(spark, args.hold)


if __name__ == "__main__":
    main()
