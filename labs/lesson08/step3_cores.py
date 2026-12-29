"""Step 3 · Idle cores (about 4 minutes)
The web server ships its click log as one gzip file. Spark has four task slots here, but a
gzip file can only be read from the start, so Spark cannot split it. Run A parses the log as
it arrives. Run B reads it the same way, then repartitions the lines before the parsing.

Run:  python labs/lesson08/step3_cores.py
Reads data/lesson08/clicks.csv.gz. Writes data/lesson08/clicks_A/ and clicks_B/.
"""
from pyspark.sql import functions as F

from nightly import CLICKS, HOME, SLOTS, Watch, arguments, finish, get_spark, make_data, size, stage_seconds


def parse(lines):
    """The expensive part: pull each line apart and pick fields out with regular expressions."""
    part = F.split("value", r"\|")
    page, browser = part[2], part[3]
    return lines.select(
        F.to_timestamp(part[0]).alias("clicked_at"),
        part[1].cast("int").alias("customer_id"),
        F.regexp_extract(page, r"/p/(\d+)", 1).cast("int").alias("product_id"),
        F.regexp_extract(page, r"utm_source=([a-z]+)", 1).alias("source"),
        F.regexp_extract(page, r"pos=(\d+)", 1).cast("int").alias("position"),
        F.regexp_extract(browser, r"(iPhone|Android|Windows)", 1).alias("device"),
        F.regexp_extract(browser, r"(\w+)/([\d.]+)$", 2).alias("app_version"),
        F.sha2(F.concat(part[1], browser), 512).alias("visitor"),
        part[4].cast("int").alias("load_ms"))


def main():
    args = arguments(__doc__)
    make_data(args.orders)
    spark = get_spark("step3-cores")
    spark.range(1000).selectExpr("sha2(string(id), 512)").write.format("noop").mode("overwrite").save()    # warm-up
    lines = spark.read.text(str(CLICKS))
    print(f"One file, {size(CLICKS.stat().st_size)} of gzip. Task slots: {SLOTS}\n")

    took = {}
    for name, data, how in (("A", lines, "as shipped"), ("B", lines.repartition(8), "repartition(8) after the read")):
        out = HOME / f"clicks_{name}"
        with Watch(spark) as job:
            parse(data).write.mode("overwrite").parquet(str(out))
        took[name] = job.seconds
        last = job.stages[-1]                                       # the stage that parses and writes
        busy = sum(t["duration"] for t in job.tasks(last)) / 1000 / stage_seconds(last)
        print(f"Run {name} · {how}")
        print(f"   Tasks that parsed the log: {last['numCompleteTasks']}")
        print(f"   Slots busy while parsing:  {busy:.1f} of {SLOTS} on average")
        print(f"   Shuffled on the way:       {size(job.total('shuffleWriteBytes'))}")
        print(f"   Files written:             {len(list(out.glob('*.parquet')))}")
        print(f"   Job time:                  {job.seconds:.1f} s\n")
    print(f"Run A took {took['A'] / took['B']:.1f} times as long as run B.")
    finish(spark, args.hold)


if __name__ == "__main__":
    main()
