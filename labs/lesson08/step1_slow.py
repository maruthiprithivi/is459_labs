"""Step 1 · Find the slow stage (about 4 minutes)
ShopLah's nightly sales report joins 4 million orders with a table of customers, and it
finishes too late. Before you change anything, look at the evidence: this step runs the job
as production does and prints the numbers the Spark UI shows for each STAGE.

Read the table like this: a wide operation (join, groupBy) ends a stage, and its rows move to
the next one in a SHUFFLE. "Spill" is data that did not fit in memory and went to disk.

Run:  python labs/lesson08/step1_slow.py
      python labs/lesson08/step1_slow.py --hold   (keeps http://localhost:4040 open)
Writes data/lesson08/report_slow/. The first run also makes the data.
"""
import json

from nightly import (HOME, Watch, arguments, finish, get_spark, join_used, make_data, nightly_report,
                     show_stages, stage_seconds, tables)

OUT = HOME / "report_slow"
METRICS = OUT / "_metrics.json"          # Spark ignores files that start with _


def main():
    args = arguments(__doc__)
    make_data(args.orders)
    spark = get_spark("step1-slow")
    orders, customers = tables(spark)
    report = nightly_report(orders, customers)
    with Watch(spark) as job:
        report.write.mode("overwrite").parquet(str(OUT))

    # The two scans run side by side, so their order can change: tell them apart by their rows.
    scans, rest = [s for s in job.stages if s["inputBytes"]], [s for s in job.stages if not s["inputBytes"]]
    scans.sort(key=lambda s: s["inputBytes"])
    stages = scans + rest
    names = ["read customers", "read orders, keep paid", "join, start the totals", "finish the totals, write"]

    print(f"1. The nightly job took {job.seconds:.1f} s. What each stage did:")
    show_stages(stages, names)
    slowest = max(stages, key=stage_seconds)
    print(f"2. Longest stage: {slowest['stageId']}, {names[stages.index(slowest)]}")
    print(f"3. Join Spark used: {join_used(report)}")
    asked = spark.conf.get("spark.sql.shuffle.partitions")
    print(f"4. Shuffle partitions asked for: {asked}. Tasks in the join stage: {stages[2]['numCompleteTasks']}")
    METRICS.write_text(json.dumps({
        "seconds": job.seconds, "stages": len(stages), "join": join_used(report),
        "shuffle": job.total("shuffleWriteBytes"), "spill": job.total("diskBytesSpilled")}))
    finish(spark, args.hold)


if __name__ == "__main__":
    main()
