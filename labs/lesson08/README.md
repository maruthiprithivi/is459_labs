# Lesson 8 lab: Tuning a slow Spark job

**Use case.** Every night, ShopLah joins the day's orders with its customer table to report sales by customer segment, region and hour. After 12.12 the report no longer finishes on time. Someone suggests a bigger cluster. You read Spark's own numbers first, change one thing at a time, and measure again.

Spark runs inside the lab container with four task slots and 1 GB of memory, like one small executor. The data is seeded, so task counts, rows and shuffle sizes match on every laptop. Times do not: they depend on your processor and on how many CPUs Docker may use. Each step reads its numbers from the Spark UI's REST API and prints them for you.

**Time:** about 30 minutes in class: 15 to 20 minutes to run and explore, then 10 to 15 minutes of discussion. **You need:** the lab container running, and Docker with at least 4 GB of memory. The first step you run makes the data in `data/lesson08/` (about 20 seconds, 100 MB). Nothing from earlier weeks is needed, but Week 5 explains partitions and the shuffle.

<!-- generated:arch -->
## How this week connects

| | |
| --- | --- |
| **You need** | Nothing. The first step you run makes the data. Do Week 5 first if Spark is new to you. |
| **Ideas it builds on** | Week 5's partitions and shuffle, now with Spark's own numbers<br>Week 6's reducers, which did not get equal shares either |
| **Leads to** | Your own jobs: read the numbers, change one thing, measure again |

**Connect the weeks (optional).** Compare step 4 with the two reducers in Week 6 step 3. What do the two cases have in common?

The whole route is in [the learning path](../../docs/LEARNING-PATH.md).

## How the lab fits together

```mermaid
flowchart LR
  subgraph data["data/lesson08/ (made by the first step you run)"]
    o[("orders/<br/>4 million rows")]
    c[("customers/<br/>small lookup")]
    g[("clicks.csv.gz<br/>one gzip file")]
  end
  subgraph spark["lab container · Spark with 4 task slots"]
    s1["1 · Find the slow stage"]
    s2["2 · Broadcast the lookup"]
    s3["3 · Idle cores<br/>runs A and B"]
    s4["4 · One hot key<br/>AQE off, then on"]
    hw["5 to 7 · Homework<br/>files, cache, Python functions"]
  end
  ui["Spark UI + REST API<br/>localhost:4040"]
  r1[("report_slow/")]
  r2[("report_fast/")]
  r3[("clicks_A/ · clicks_B/")]
  o & c --> s1 --> r1
  o & c --> s2 --> r2
  r1 -- "before and after" --> s2
  g --> s3 --> r3
  o & c --> s4 --> t(["rows per task, on screen"])
  o & c --> hw
  spark -. "stages, tasks, shuffle, spill" .-> ui
```

## Run it on macOS or Windows

Open the `is459_labs` folder in Terminal (macOS) or PowerShell (Windows). The launcher runs the same step inside the container on both systems, so your numbers match everyone else's.

| | macOS (Terminal) | Windows (PowerShell) |
| --- | --- | --- |
| Start the lab | `./lab.sh start` | `.\lab.ps1 start` |
| Step 1 | `./lab.sh step 8 1` | `.\lab.ps1 step 8 1` |
| Step 2 | `./lab.sh step 8 2` | `.\lab.ps1 step 8 2` |
| Step 3 | `./lab.sh step 8 3` | `.\lab.ps1 step 8 3` |
| Step 4 | `./lab.sh step 8 4` | `.\lab.ps1 step 8 4` |
| Step 5 | `./lab.sh step 8 5` | `.\lab.ps1 step 8 5` |
| Step 6 | `./lab.sh step 8 6` | `.\lab.ps1 step 8 6` |
| Step 7 | `./lab.sh step 8 7` | `.\lab.ps1 step 8 7` |
| All steps in order | `./lab.sh week 8` | `.\lab.ps1 week 8` |
| Something wrong? | `./lab.sh doctor` | `.\lab.ps1 doctor` |

The longer `docker compose exec lab python labs/...` commands below do exactly the same thing and also work in both shells. If PowerShell blocks the script, see [Windows: scripts are disabled](../../docs/TROUBLESHOOTING.md#windows-running-scripts-is-disabled).
<!-- /generated:arch -->

## The in-class path (15 to 20 minutes)

| Step | Command | Minutes |
| --- | --- | --- |
| 1 · Find the slow stage | `docker compose exec lab python labs/lesson08/step1_slow.py` | 4 |
| 2 · Broadcast the lookup | `docker compose exec lab python labs/lesson08/step2_broadcast.py` | 4 |
| 3 · Idle cores | `docker compose exec lab python labs/lesson08/step3_cores.py` | 4 |
| 4 · One hot key | `docker compose exec lab python labs/lesson08/step4_skew.py` | 4 |

The Spark UI is at http://localhost:4040 while a step runs. Add `--hold` to any step to keep it open, for example `./lab.sh step 8 1 --hold` (Windows: `.\lab.ps1 step 8 1 --hold`), then press Enter to finish. Stage numbers can skip: Spark also numbers stages it reuses instead of running.

## Homework

| Step | Command | Minutes |
| --- | --- | --- |
| 5 · Small files | `docker compose exec lab python labs/lesson08/step5_small_files.py` | 5 |
| 6 · Recompute or cache? | `docker compose exec lab python labs/lesson08/step6_cache.py` | 5 |
| 7 · Python functions in a Spark job | `docker compose exec lab python labs/lesson08/step7_udf.py` | 4 |

## Lab questions

Answer these from your own output, then we discuss them in class (10 to 15 minutes).

1. **The evidence.** In step 1, which stage ran longest, and how much data did it read from the shuffle and spill to disk? The job asked for 200 shuffle partitions: how many tasks did the join stage really have, and who decided that?
2. **Broadcast.** Compare the two columns in step 2. What happened to the data shuffled, the spill and the job time? When would broadcasting a table be a bad idea?
3. **Idle cores.** In step 3, how many tasks parsed the log in each run, and how did the job times compare? What extra work did run B do to get there, and how could the web server make it unnecessary?
4. **Skew.** In step 4, how does the biggest task compare with the median, in rows, with AQE's skew handling off and then on? What does the hot `customer_id` stand for, and do those orders need this join at all?
5. **Your method.** For each fix in steps 2 to 4, which number told you it was needed? On a slow job you have never seen, which one would you look at first?

## Going further

- **Salt the key.** In a copy of `step4_skew.py`, give every order a random `salt` from 0 to 7, copy each customer eight times (once per salt), and join on both columns with AQE's skew handling off. How big is the biggest task now, and what did it cost?
- **Skip the join.** Send the hot key's orders around the join and add them back with `unionByName`. Is it faster than salting?
- **Let Spark choose.** Step 1 runs with automatic broadcasts switched off, as in this shop's production settings. In `nightly.py`, change `spark.sql.autoBroadcastJoinThreshold` from `-1` to `10485760` (Spark's default, 10 MB) and run step 1 again. Which join does Spark pick? Change it back afterwards.
- Which of homework steps 5 to 7 would help the nightly report most? Use your numbers to argue for one.
- Spark's own guides: [SQL performance tuning](https://spark.apache.org/docs/latest/sql-performance-tuning.html) and [the web UI](https://spark.apache.org/docs/latest/web-ui.html).

**Start again from clean data:** delete the folder `data/lesson08` and run step 1.
