"""Runs every lab step end to end with small data. Used by CI before the image
is published, and by the teaching team to check a laptop:  python labs/selftest.py"""
import os
import subprocess
import sys

STEPS = [
    "labs/lesson01/step1_generate.py --events 50000",
    "labs/lesson01/step2_variety.py",
    "labs/lesson01/step3_collect.py --seconds 4 --batch 2",
    "labs/lesson01/step4_formats.py",
    "labs/lesson01/step5_quality.py",
    "labs/lesson01/step6_decision.py",
    "labs/lesson02/step1_explore.py --replay",
    "labs/lesson02/step2_candles.py",
    "labs/lesson02/step3_paginate.py",
    "labs/lesson02/step4_poll.py",
    "labs/lesson02/step5_value.py",
    "labs/lesson03/step1_queue.py",
    "labs/lesson03/step2_documents.py --mock",
    "labs/lesson03/step3_landing.py",
    "labs/lesson04/step1_land.py",
    "labs/lesson04/step2_crawl.py",
    "labs/lesson04/step3_etl.py",
    "labs/lesson04/step4_query.py",
    "labs/lesson06/step1_put.py",
    "labs/lesson06/step2_failure.py",
    "labs/lesson06/step3_mapreduce.py",
    "labs/lesson07/step1_produce.py",
    "labs/lesson07/step2_groups.py",
    "labs/lesson07/step3_failures.py",
]
SPARK_STEPS = [
    "labs/lesson05/step1_spark_basics.py",
    "labs/lesson05/step2_job.py",
    "labs/lesson05/step3_compare.py",
    "labs/lesson08/step1_slow.py --orders 200000",
    "labs/lesson08/step2_broadcast.py --orders 200000",
    "labs/lesson08/step3_cores.py --orders 200000",
    "labs/lesson08/step4_skew.py --orders 200000",
    "labs/lesson08/step5_small_files.py --orders 200000",
    "labs/lesson08/step6_cache.py --orders 200000",
    "labs/lesson08/step7_udf.py --orders 200000",
]


def run(cmd, cwd="."):
    print(f"\n=== {cmd}")
    r = subprocess.run(cmd, shell=True, cwd=cwd)
    if r.returncode:
        sys.exit(f"FAILED: {cmd}")


for step in STEPS:
    run(f"{sys.executable} {step}")
os.environ["PYTHONPATH"] = os.pathsep.join(filter(None, [os.environ.get("PYTHONPATH", ""), "labs/lesson05"]))
for step in SPARK_STEPS:
    run(f"{sys.executable} {step}")
print("\nAll lab steps passed.")
