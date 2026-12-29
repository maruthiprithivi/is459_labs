"""Step 5 · Small files (homework, about 5 minutes)
The same paid orders are saved in one folder per hour, three ways. Only the number of tasks that
write changes, and with it the number of files: every task writes its own file in every folder
it has rows for. Then each copy is read back.

Run:  python labs/lesson08/step5_small_files.py
Writes data/lesson08/by_hour_many/, by_hour_merged/ and by_hour_one/.
"""
from pyspark.sql import functions as F

from nightly import HOME, Watch, arguments, finish, get_spark, make_data, size, tables

MERGE = "spark.sql.adaptive.coalescePartitions.enabled"


def main():
    args = arguments(__doc__)
    make_data(args.orders)
    spark = get_spark("step5-files", spark__sql__shuffle__partitions=50)   # the default 200 makes four times the files
    orders, _ = tables(spark)
    paid = orders.filter(F.col("status") == "paid").withColumn("hour", F.hour("ordered_at"))
    # A total per shopper and hour stands in for whatever shuffle came before the save.
    totals = paid.groupBy("customer_id", "hour").agg(F.sum("amount").alias("sales"), F.count("*").alias("orders"))
    ways = [("many", "50 partitions, not merged", "false", totals),
            ("merged", "AQE merges small partitions", "true", totals),
            ("one", "repartition by hour first", "true", totals.repartition("hour"))]

    print(f"   {'How it was saved':<30}{'Files':>7}{'Average file':>15}{'Save':>9}{'Read back':>12}")
    for name, how, merge, data in ways:
        out = HOME / f"by_hour_{name}"
        spark.conf.set(MERGE, merge)
        with Watch(spark) as save:
            data.write.mode("overwrite").partitionBy("hour").parquet(str(out))
        with Watch(spark) as read:
            spark.read.parquet(str(out)).agg(F.sum("sales")).collect()
        files = [f.stat().st_size for f in out.rglob("*.parquet")]
        print(f"   {how:<30}{len(files):>7,}{size(sum(files) / len(files)):>15}{save.seconds:>7.1f} s{read.seconds:>10.1f} s")
    print("\nSame rows each time. On S3, every file is at least one more request to list and open.")
    finish(spark, args.hold)


if __name__ == "__main__":
    main()
