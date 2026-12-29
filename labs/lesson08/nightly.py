"""Shared by the Week 8 steps: the seeded 12.12 data, one small Spark session, the
nightly report itself, and a reader for the numbers the Spark UI shows.

Not a step. The first step you run makes the data in data/lesson08 (about 20 seconds).
"""
import argparse
import gzip
import json
import os
import shutil
import sys
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

HOME = Path("data/lesson08")
ORDERS = HOME / "orders"
CUSTOMERS = HOME / "customers"
CLICKS = HOME / "clicks.csv.gz"
READY = HOME / "ready.json"             # written last, so an interrupted run is noticed
N_ORDERS = 4_000_000
N_CUSTOMERS = 300_001
SEED = 1212
SLOTS = 4                               # the same on every laptop, so task counts match


def arguments(doc):
    ap = argparse.ArgumentParser(description=doc.strip().splitlines()[0])
    ap.add_argument("--hold", action="store_true", help="keep the Spark UI open until you press Enter")
    ap.add_argument("--orders", type=int, default=N_ORDERS, help="smaller data for a quick check; class numbers need the default")
    return ap.parse_args()


# ---------------------------------------------------------------- the data

def make_data(orders=N_ORDERS):
    """Write orders, customers and the click log once; later steps reuse them."""
    want = {"orders": orders, "customers": N_CUSTOMERS, "seed": SEED}
    if READY.exists() and json.loads(READY.read_text()) == want:
        return
    print(f"Making the 12.12 data in {HOME}: {orders:,} orders (once, about 20 seconds)...", flush=True)
    import numpy as np
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    READY.unlink(missing_ok=True)
    for old in (ORDERS, CUSTOMERS, HOME / "report_slow", HOME / "report_fast"):
        shutil.rmtree(old, ignore_errors=True)
    ORDERS.mkdir(parents=True)
    CUSTOMERS.mkdir(parents=True)
    rng = np.random.default_rng(SEED)

    def pick(values, n, p):
        return pa.DictionaryArray.from_arrays(rng.choice(len(values), n, p=p).astype("int32"), values).cast(pa.string())

    # Customer 0 is a placeholder row for shoppers who check out without an account.
    ids = np.arange(N_CUSTOMERS, dtype="int64")
    pq.write_table(pa.table({
        "customer_id": ids,
        "segment": pick(["new", "regular", "gold"], N_CUSTOMERS, [0.35, 0.5, 0.15]),
        "region": pick(["Central", "East", "North", "North-East", "West"], N_CUSTOMERS, [0.2, 0.2, 0.15, 0.25, 0.2]),
    }), CUSTOMERS / "part-0.parquet")

    midnight = np.datetime64("2026-12-11T16:00:00", "us")       # 12 December 00:00 in Singapore
    files = 8
    for i in range(files):
        n = orders // files + (i < orders % files)
        first = sum(orders // files + (j < orders % files) for j in range(i))
        second = (rng.exponential(5 * 3600, n) % 86400 * 1e6).astype("int64")
        buyer = np.where(rng.random(n) < 0.4, 0, rng.integers(1, N_CUSTOMERS, n))
        pq.write_table(pa.table({
            "order_id": np.arange(first, first + n, dtype="int64"),
            "customer_id": buyer,
            "ordered_at": pa.array(midnight + second.astype("timedelta64[us]"), pa.timestamp("us", tz="UTC")),
            "status": pick(["paid", "cancelled", "pending"], n, [0.92, 0.05, 0.03]),
            "items": rng.integers(1, 6, n),
            "amount": np.round(rng.gamma(2.0, 45.0, n) + 5, 2),
            "shipping": rng.choice([0.0, 1.99, 3.49], n),
            "channel": pick(["ios", "android", "web"], n, [0.45, 0.4, 0.15]),
        }), ORDERS / f"part-{i}.parquet")

    # One gzip file, the way the web server ships its log.
    left = orders * 3 // 8
    with gzip.GzipFile(CLICKS, "wb", compresslevel=4, mtime=0) as out:
        while left:
            n = min(left, 250_000)
            left -= n
            sec = np.sort(rng.integers(0, 86400, n))
            clock = np.char.add(np.datetime_as_string(np.datetime64("2026-12-12T00:00:00") + sec.astype("timedelta64[s]")), "+08:00")
            browser = pick(["Mozilla/5.0 (iPhone; CPU iPhone OS 19_1) ShopLah/8.2.1", "Mozilla/5.0 (Linux; Android 16) ShopLah/8.1.0",
                            "Mozilla/5.0 (Windows NT 10.0; Win64) Browser/140.0"], n, [0.45, 0.4, 0.15])
            source = pick(["push", "email", "search", "live"], n, [0.4, 0.2, 0.25, 0.15])

            def text(numbers):
                return pa.array(numbers).cast(pa.string())
            lines = pc.binary_join_element_wise(
                pa.array(clock), text(rng.integers(1, N_CUSTOMERS, n)),
                pc.binary_join_element_wise("https://shoplah.example/p/", text(rng.integers(1, 5001, n)), "?utm_source=", source,
                                            "&campaign=1212&pos=", text(rng.integers(1, 61, n)), ""),
                browser, text(rng.integers(20, 3000, n)), "|")
            out.write(("\n".join(lines.to_pylist()) + "\n").encode())
    READY.write_text(json.dumps(want))


# ---------------------------------------------------------------- Spark

def get_spark(name, **settings):
    """Spark with four task slots and little memory, like one small executor."""
    import warnings
    warnings.filterwarnings("ignore")                      # hide PySpark's pandas-version notice
    os.environ["PYSPARK_PYTHON"] = sys.executable
    os.environ["SPARK_LOCAL_IP"] = "0.0.0.0"               # so your browser can reach the UI in the container
    from pyspark.sql import SparkSession
    conf = {
        "spark.ui.port": "4040",
        "spark.ui.showConsoleProgress": "false",
        "spark.driver.host": "127.0.0.1",
        "spark.driver.memory": "1g",
        "spark.hadoop.parquet.hadoop.vectored.io.enabled": "false",   # or the UI undercounts Input
        "spark.sql.session.timeZone": "Asia/Singapore",
        "spark.sql.shuffle.partitions": "200",             # Spark's default
        "spark.sql.autoBroadcastJoinThreshold": "-1",      # production switched automatic broadcasts off
        **{k.replace("__", "."): str(v) for k, v in settings.items()},
    }
    builder = SparkSession.builder.master(f"local[{SLOTS}]").appName(name)
    for key, value in conf.items():
        builder = builder.config(key, value)
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def tables(spark):
    return spark.read.parquet(str(ORDERS)), spark.read.parquet(str(CUSTOMERS))


def nightly_report(orders, customers):
    """Paid 12.12 sales per customer segment, region and hour."""
    from pyspark.sql import functions as F
    return (orders.filter(F.col("status") == "paid")
            .join(customers, "customer_id")
            .groupBy("segment", "region", F.hour("ordered_at").alias("hour"))
            .agg(F.count("*").alias("orders"),
                 F.sum("items").alias("items"),
                 F.sum(F.col("amount").cast("decimal(12,2)")).alias("sales"),
                 F.sum(F.col("shipping").cast("decimal(12,2)")).alias("shipping")))


def finish(spark, hold):
    if hold:
        input(f"\nSpark UI: http://localhost:{urlparse(spark.sparkContext.uiWebUrl).port}  Press Enter to stop... ")
    spark.stop()


# ---------------------------------------------------------------- the Spark UI's numbers

class Watch:
    """Times a block of work, then reads its stages from the Spark UI's REST API.

        with Watch(spark) as w: df.write...
        w.seconds, w.stages, w.tasks(stage)
    """

    def __init__(self, spark):
        sc = spark.sparkContext
        self.sc = sc
        self.url = f"http://127.0.0.1:{urlparse(sc.uiWebUrl).port}/api/v1/applications/{sc.applicationId}"
        # A laptop's proxy settings must not catch a call to the container itself.
        self.open = urllib.request.build_opener(urllib.request.ProxyHandler({})).open

    def get(self, path):
        with self.open(self.url + path, timeout=20) as reply:
            return json.load(reply)

    def settled(self):
        """The UI hears about finished work a moment later, so wait until it has caught up."""
        self.sc._jsc.sc().listenerBus().waitUntilEmpty()
        return self.get("/stages")

    def __enter__(self):
        self.before = {s["stageId"] for s in self.settled()}
        self.start = time.perf_counter()
        return self

    def __exit__(self, *error):
        self.seconds = time.perf_counter() - self.start
        if error[0] is None:
            self.stages = sorted((s for s in self.settled() if s["stageId"] not in self.before and s["status"] == "COMPLETE"),
                                 key=lambda s: s["stageId"])

    def tasks(self, stage):
        return self.get(f"/stages/{stage['stageId']}/{stage['attemptId']}/taskList?length=10000")

    def total(self, field):
        return sum(s[field] for s in self.stages)


def size(n):
    return "-" if not n else f"{n / 1e6:,.1f} MB" if n >= 1e5 else f"{n / 1e3:,.1f} KB"


def stage_seconds(stage):
    from datetime import datetime
    a, b = (datetime.strptime(stage[k], "%Y-%m-%dT%H:%M:%S.%fGMT") for k in ("submissionTime", "completionTime"))
    return (b - a).total_seconds()


def show_stages(stages, names):
    print(f"   {'Stage':<34}{'Time':>7}{'Tasks':>7}{'Input':>11}{'Shuffle in':>12}{'Shuffle out':>13}{'Spill (disk)':>14}")
    for s, name in zip(stages, names):
        print(f"   {s['stageId']:>2} {name:<31}{stage_seconds(s):>6.1f}s{s['numCompleteTasks']:>7}{size(s['inputBytes']):>11}"
              f"{size(s['shuffleReadBytes']):>12}{size(s['shuffleWriteBytes']):>13}{size(s['diskBytesSpilled']):>14}")


def join_used(df):
    """The join in the plan Spark finally ran (call it after the action)."""
    plan = df._jdf.queryExecution().executedPlan().toString()
    return next((j for j in ("BroadcastHashJoin", "SortMergeJoin", "ShuffledHashJoin") if j in plan), "no join")
