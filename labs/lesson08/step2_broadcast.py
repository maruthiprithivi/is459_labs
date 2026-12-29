"""Step 2 · Broadcast the lookup (about 4 minutes)
One table is large and the other is small. Instead of shuffling both, Spark can send a full
copy of the small one to every executor, so the large one stays where it is. That is a
BROADCAST join, and it takes one changed word: customers becomes broadcast(customers).

Run:  python labs/lesson08/step2_broadcast.py      (after step 1; runs it for you if needed)
Reads step 1's numbers and report. Writes data/lesson08/report_fast/.
"""
import json
import subprocess
import sys

from pyspark.sql import functions as F

from nightly import HOME, Watch, arguments, finish, get_spark, join_used, make_data, nightly_report, size, tables

SLOW, FAST = HOME / "report_slow", HOME / "report_fast"


def main():
    args = arguments(__doc__)
    make_data(args.orders)
    if not (SLOW / "_metrics.json").exists():
        print("Step 1's results are missing, so it runs first.\n", flush=True)
        subprocess.run([sys.executable, "labs/lesson08/step1_slow.py", "--orders", str(args.orders)], check=True)
    before = json.loads((SLOW / "_metrics.json").read_text())

    spark = get_spark("step2-broadcast")
    orders, customers = tables(spark)
    report = nightly_report(orders, F.broadcast(customers))         # the only change
    with Watch(spark) as job:
        report.write.mode("overwrite").parquet(str(FAST))

    print("1. The same report, before and after one change:")
    rows = [("Join", before["join"], join_used(report)),
            ("Stages", before["stages"], len(job.stages)),
            ("Shuffled", size(before["shuffle"]), size(job.total("shuffleWriteBytes"))),
            ("Spilled to disk", size(before["spill"]), size(job.total("diskBytesSpilled"))),
            ("Job time", f"{before['seconds']:.1f} s", f"{job.seconds:.1f} s")]
    print(f"   {'':<18}{'Step 1':>20}{'Step 2':>20}")
    for name, a, b in rows:
        print(f"   {name:<18}{a:>20}{b:>20}")

    slow, fast = spark.read.parquet(str(SLOW)), spark.read.parquet(str(FAST))
    same = slow.count() == fast.count() and slow.exceptAll(fast).isEmpty()
    print(f"2. Same answer? {'Yes' if same else 'No'} ({fast.count()} report rows compared)")
    print("3. The new plan (read it from the bottom up; Exchange means a shuffle):")
    report.explain()
    finish(spark, args.hold)
    if not same:
        raise SystemExit("The reports differ. Run step 1 again, then step 2.")


if __name__ == "__main__":
    main()
