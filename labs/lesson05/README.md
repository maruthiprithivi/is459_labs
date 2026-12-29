# Lesson 5 lab: Spark on your laptop

**Use case.** ShopLah's sale data will soon be too big for one machine, so the team is moving its jobs to Spark on Amazon EMR. Before paying for a cluster, you run the same PySpark job on your laptop. Spark's "local mode" uses your laptop's cores the way EMR uses worker nodes.

**Time:** about 30 minutes in class: 15 to 20 minutes to run and explore, then 10 to 15 minutes of discussion. **You need:** the lab container running. The first run reuses Lesson 1's events (or generates them in about 20 seconds).

<!-- generated:arch -->
## How this week connects

| | |
| --- | --- |
| **You need** | Week 1 step 1. If you skipped it, step 1 here makes the data for you. |
| **Data it reuses** | Week 1's `events.parquet` and `products.csv` |
| **Ideas it builds on** | Week 1's CSV and Parquet race, now with Spark in it<br>Week 4's partitioned folders |
| **Leads to** | Week 6 does the shuffle from step 2 by hand<br>Week 8 finds out why a Spark job is slow |

**Connect the weeks (optional).** Week 1 step 4 ranks products by units sold in the first 10 minutes. Step 3 here ranks them by revenue over the whole hour. Is the winner the same? Why could it differ?

The whole route is in [the learning path](../../docs/LEARNING-PATH.md).

## How the lab fits together

```mermaid
flowchart LR
  w1[("data/lesson01/events.parquet<br/>(from Week 1)")]
  subgraph laptop["Your laptop: lab container"]
    subgraph spark["Spark in local mode · UI at localhost:4040"]
      drv["driver"] --> ex["executors<br/>(your CPU cores)"]
    end
    s1["1 · Partitions and lazy evaluation"]
    s2["2 · Run a Spark job<br/>revenue per 10-min slot"]
    s3["3 · Spark vs pandas vs DuckDB"]
    o1[("events_split/")]
    o2[("revenue_by_slot/ part files")]
  end
  w1 --> s1 --> o1
  s1 & s2 -.-> spark
  o1 --> s2 --> o2
  w1 --> s3 --> out(["timings on screen"])
```

## Run it on macOS or Windows

Open the `is459_labs` folder in Terminal (macOS) or PowerShell (Windows). The launcher runs the same step inside the container on both systems, so your numbers match everyone else's.

| | macOS (Terminal) | Windows (PowerShell) |
| --- | --- | --- |
| Start the lab | `./lab.sh start` | `.\lab.ps1 start` |
| Step 1 | `./lab.sh step 5 1` | `.\lab.ps1 step 5 1` |
| Step 2 | `./lab.sh step 5 2` | `.\lab.ps1 step 5 2` |
| Step 3 | `./lab.sh step 5 3` | `.\lab.ps1 step 5 3` |
| All steps in order | `./lab.sh week 5` | `.\lab.ps1 week 5` |
| Something wrong? | `./lab.sh doctor` | `.\lab.ps1 doctor` |

The longer `docker compose exec lab python labs/...` commands below do exactly the same thing and also work in both shells. If PowerShell blocks the script, see [Windows: scripts are disabled](../../docs/TROUBLESHOOTING.md#windows-running-scripts-is-disabled).
<!-- /generated:arch -->

## The in-class path (15 to 20 minutes)

| Step | Command | Minutes |
| --- | --- | --- |
| 1 · Partitions and lazy evaluation | `docker compose exec lab python labs/lesson05/step1_spark_basics.py` | 5 |
| 2 · Run a Spark job | `docker compose exec lab python labs/lesson05/step2_job.py` | 5 |
| 3 · Spark, pandas or DuckDB? | `docker compose exec lab python labs/lesson05/step3_compare.py` | 3 |

While a step runs, open the Spark UI at http://localhost:4040. For a longer look, keep step 1 open until you press Enter: `docker compose exec lab python labs/lesson05/step1_spark_basics.py --hold`

## Lab questions

1. **Partitions.** How many partitions did Spark make, and how many cores does it have? Why might your number differ from your neighbour's?
2. **Lazy evaluation.** How long did `filter + select` take, compared with `count()`? What was Spark doing in each?
3. **The job's output.** How many time-slot folders and files did step 2 write? Which 10 minutes earned the most, and how fast did revenue fall after that?
4. **Shuffle.** Which line in step 2 forces data to move between tasks? Which part of MapReduce does it match?
5. **Right tool.** Which engine was fastest on your laptop? At what data size would you move this job to EMR, and why?

## Going further

- In the Spark UI, open the job from step 2. How many stages does it have, and where is the shuffle boundary?
- Change `spark.sql.shuffle.partitions` in `spark_session.py` from 8 to 2 and to 64. What happens to the run time and the number of output files?
- Original AWS version (EMR cluster, StackOverflow survey data, Athena): see the Week 5 lab guide on eLearn.
