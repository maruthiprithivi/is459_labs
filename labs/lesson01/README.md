# Lesson 1 lab: the 5Vs of a flash sale

**Use case.** It is 00:00 on 12.12. ShopLah, a Singapore online shop, opens its biggest sale of the year. In the first hour a million clickstream events arrive. At 00:15 the operations lead asks one question: *which products do we restock right now?*

You will feel each of the 5Vs while answering it.

**Time:** about 30 minutes in class: 15 to 20 minutes to run and explore (the path below), then 10 to 15 minutes of discussion, about 45 minutes for every step. **You need:** the lab container running before class (see the main README).

<!-- generated:arch -->
## How this week connects

| | |
| --- | --- |
| **You need** | Nothing. Start here. |
| **Leads to** | Week 5 runs Spark on this week's `events.parquet`<br>Week 6 stores the same click log in HDFS<br>Week 4 puts a price on this week's CSV or Parquet choice (step 4) |

**Connect the weeks (optional).** Step 5 lists five kinds of bad data. Write down which ones you would drop. In Week 3 you meet bad data again, this time while it is still arriving.

The whole route is in [the learning path](../../docs/LEARNING-PATH.md).

## How the lab fits together

```mermaid
flowchart LR
  subgraph laptop["Your laptop (Docker)"]
    subgraph lab["lab container"]
      s1["1 · Generate the sale<br/>seeded generator"]
      s2["2 · Explore three shapes<br/>(homework)"]
      s3["3 · Collect the live stream<br/>(homework)"]
      s4["4 · Compare formats<br/>pandas + DuckDB"]
      s5["5 · Check quality"]
      s6["6 · Make the decision"]
    end
    subgraph sim["sim container :8000"]
      st[["ShopLah event stream<br/>/shoplah/stream"]]
    end
    subgraph data["data/lesson01/ (on your laptop)"]
      f1[("reviews.jsonl · app.log")]
      f2[("live/ batches")]
      f3[("events.csv · events.parquet<br/>same rows, two formats")]
      f4[("events_clean.parquet")]
    end
  end
  s1 --> f1 & f3
  f1 & f3 --> s2
  st -- "server-sent events" --> s3 --> f2
  f3 --> s4
  f3 --> s5 --> f4 --> s6
  s6 --> out(["restock decision at 00:15"])
```

## Run it on macOS or Windows

Open the `is459_labs` folder in Terminal (macOS) or PowerShell (Windows). The launcher runs the same step inside the container on both systems, so your numbers match everyone else's.

| | macOS (Terminal) | Windows (PowerShell) |
| --- | --- | --- |
| Start the lab | `./lab.sh start` | `.\lab.ps1 start` |
| Step 1 | `./lab.sh step 1 1` | `.\lab.ps1 step 1 1` |
| Step 2 | `./lab.sh step 1 2` | `.\lab.ps1 step 1 2` |
| Step 3 | `./lab.sh step 1 3` | `.\lab.ps1 step 1 3` |
| Step 4 | `./lab.sh step 1 4` | `.\lab.ps1 step 1 4` |
| Step 5 | `./lab.sh step 1 5` | `.\lab.ps1 step 1 5` |
| Step 6 | `./lab.sh step 1 6` | `.\lab.ps1 step 1 6` |
| All steps in order | `./lab.sh week 1` | `.\lab.ps1 week 1` |
| Something wrong? | `./lab.sh doctor` | `.\lab.ps1 doctor` |

The longer `docker compose exec lab python labs/...` commands below do exactly the same thing and also work in both shells. If PowerShell blocks the script, see [Windows: scripts are disabled](../../docs/TROUBLESHOOTING.md#windows-running-scripts-is-disabled).
<!-- /generated:arch -->

## The in-class path (15 to 20 minutes)

| Step | Command | Minutes |
| --- | --- | --- |
| 1 · Generate the sale | `docker compose exec lab python labs/lesson01/step1_generate.py` | 3 |
| 4 · Compare formats | `docker compose exec lab python labs/lesson01/step4_formats.py` | 3 |
| 5 · Check quality | `docker compose exec lab python labs/lesson01/step5_quality.py` | 4 |
| 6 · Make the decision | `docker compose exec lab python labs/lesson01/step6_decision.py` | 4 |

Steps 2 and 3 (variety and the live collector) are homework. Keep your output on screen: the lab question slides are answered from it.

## Lab questions (answer from your output)

1. How many times smaller is `events.parquet` than `events.csv`? What would that do to a year of sale data in the cloud?
2. How long did pandas on CSV take, compared with DuckDB on Parquet? Why the gap?
3. Which quality problem has the most rows? Would you drop, fix or flag them?
4. Which product sells out first, and at which minute? Would you restock it now?
5. How many purchases happened in the first 15 minutes? If the dashboard updated hourly, what would operations have missed?

The step-by-step guide follows.

Run every command from the `is459_labs` folder on your laptop, prefixed with `docker compose exec lab`, or from a JupyterLab terminal without the prefix.

## Step 1 · Volume: generate the sale

```bash
docker compose exec lab python labs/lesson01/step1_generate.py
```

This creates one hour of the sale in `data/lesson01/`: about a million events, plus reviews and app logs.

**Question 1.** How big is `events.csv` compared with `events.parquet`? Both hold exactly the same rows.

## Step 2 · Variety: three shapes of data

```bash
docker compose exec lab python labs/lesson01/step2_variety.py
```

**Question 2.** Which of the three files could you load straight into a spreadsheet? Which needs pattern matching before you can count anything? What breaks if a review arrives with a field you have never seen?

## Step 3 · Velocity: a local data collector

```bash
docker compose exec lab python labs/lesson01/step3_collect.py --seconds 60 --batch 10
```

The collector listens to ShopLah's live stream (http://localhost:8000/shoplah/stream) and writes one Parquet file every 10 seconds into `data/lesson01/live/`. That is micro-batching.

Try `--batch 2` and `--batch 30`.

**Question 3.** What do you gain and lose with smaller batches? If the dashboard must be no more than 5 seconds out of date, which batch size works?

## Step 4 · Volume again: does the format matter?

```bash
docker compose exec lab python labs/lesson01/step4_formats.py
```

The same question is answered twice: pandas reading the CSV, and DuckDB reading the Parquet file.

**Question 4.** Note both times and the file sizes. Why can a columnar file answer "units per product" without reading every column?

## Step 5 · Veracity: can we trust it?

```bash
docker compose exec lab python labs/lesson01/step5_quality.py
```

**Question 5.** For each problem found (duplicates, missing users, negative prices, future timestamps, unknown products), would you drop, fix or flag the rows? Who should decide?

## Step 6 · Value: one decision

```bash
docker compose exec lab python labs/lesson01/step6_decision.py
```

**Question 6.** Would you restock all five products shown? What would you want to know first? (Hint: is the first 15 minutes a fair guide to the next 45?)

## Hand in

Bring your five answers to the class discussion. Two or three sentences each is enough.

## Going further

- Run step 1 with `--events 5000000` and repeat step 4. Does the gap between CSV and Parquet grow? Then run step 1 again without the option: Weeks 5 and 6 use this data.
- Write a DuckDB query that finds the minute with the most purchases.
