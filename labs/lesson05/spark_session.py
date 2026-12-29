"""Shared helpers for the Lesson 5 Spark steps: one SparkSession setup and the
input data. If you have not run Lesson 1, step 1 generates its events."""
import os
import subprocess
import sys
from pathlib import Path

EVENTS = Path("data/lesson01/events.parquet")
SPLIT = Path("data/lesson05/events_split")


def events_path():
    """Lesson 1's events, rewritten as 8 Parquet files so Spark can read them in parallel."""
    parts = list(SPLIT.glob("*.parquet"))
    complete = len(parts) == 8                     # fewer means an earlier run was interrupted
    stale = complete and EVENTS.exists() and EVENTS.stat().st_mtime > min(p.stat().st_mtime for p in parts)
    if not complete or stale:
        if not EVENTS.exists():
            print("Lesson 1 data not found: generating it (about 20 seconds)...")
            subprocess.run([sys.executable, "labs/lesson01/step1_generate.py"], check=True)
        import pyarrow.parquet as pq
        table = pq.read_table(EVENTS)
        SPLIT.mkdir(parents=True, exist_ok=True)
        step = -(-table.num_rows // 8)
        for i in range(8):
            pq.write_table(table.slice(i * step, step), SPLIT / f"part-{i}.parquet")
    return SPLIT


def get_spark(name):
    import warnings
    warnings.filterwarnings("ignore")          # hide PySpark's pandas-version notice
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    from pyspark.sql import SparkSession
    spark = (SparkSession.builder.master("local[*]").appName(name)
             .config("spark.ui.port", "4040")
             .config("spark.ui.showConsoleProgress", "false")   # it overwrites our own output lines
             .config("spark.sql.shuffle.partitions", "8")
             .config("spark.sql.session.timeZone", "Asia/Singapore")
             .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    return spark
