# Lesson 4 lab: from a data lake to a star schema

**Use case.** A week after 12.12, ShopLah's lake holds order files from the shop, customer profiles from the app and the product catalogue. Finance asks: *which region brought in the most revenue on 13 December?* You will crawl the lake, build a star schema and answer the question for the least money.

This is the local version of the AWS pipeline: S3 zones are folders, the Glue crawler and job are Python with DuckDB, Athena is DuckDB SQL over Parquet, and the chart stands in for QuickSight.

**Time:** about 30 minutes in class: 15 to 20 minutes to run and explore, then 10 to 15 minutes of discussion. **You need:** the lab container running.

<!-- generated:arch -->
## How this week connects

| | |
| --- | --- |
| **You need** | Nothing is required. With Week 3 step 3 done, your catalogue has one more table. |
| **Data it reuses** | Week 3's `data/lake/loading/source=shoplah_orders/`, if it is there |
| **Ideas it builds on** | Week 1's Parquet and DuckDB, now with partitions and a price per query |
| **Leads to** | Week 5 writes Parquet partitioned by time slot, like step 3 here<br>The campusstream project puts an AI agent on top of SQL like step 4 |

**Connect the weeks (optional).** Look for `shoplah_orders` in the output of step 2. Which lab and step put it in the lake? If it is missing, run `week 3` with the launcher and crawl again.

The whole route is in [the learning path](../../docs/LEARNING-PATH.md).

## How the lab fits together

```mermaid
flowchart LR
  subgraph laptop["Your laptop: lab container only (the lake is a folder)"]
    s1["1 · Land raw data<br/>(AWS: S3 loading zone)"]
    s2["2 · Crawl and catalogue<br/>(AWS: Glue crawler + Data Catalog)"]
    s3["3 · ETL to a star schema<br/>(AWS: Glue ETL · here DuckDB)"]
    s4["4 · Query and chart<br/>(AWS: Athena + QuickSight)"]
    l1[("lake/loading/<br/>orders CSV · customers JSON · catalogue")]
    l2[("lake/catalog.json")]
    l3[("lake/curated/<br/>fact + dimension tables")]
    l4[("revenue_by_region.png")]
  end
  s1 --> l1 --> s2 --> l2
  l1 & l2 --> s3 --> l3 --> s4 --> l4
```

## Run it on macOS or Windows

Open the `is459_labs` folder in Terminal (macOS) or PowerShell (Windows). The launcher runs the same step inside the container on both systems, so your numbers match everyone else's.

| | macOS (Terminal) | Windows (PowerShell) |
| --- | --- | --- |
| Start the lab | `./lab.sh start` | `.\lab.ps1 start` |
| Step 1 | `./lab.sh step 4 1` | `.\lab.ps1 step 4 1` |
| Step 2 | `./lab.sh step 4 2` | `.\lab.ps1 step 4 2` |
| Step 3 | `./lab.sh step 4 3` | `.\lab.ps1 step 4 3` |
| Step 4 | `./lab.sh step 4 4` | `.\lab.ps1 step 4 4` |
| All steps in order | `./lab.sh week 4` | `.\lab.ps1 week 4` |
| Something wrong? | `./lab.sh doctor` | `.\lab.ps1 doctor` |

The longer `docker compose exec lab python labs/...` commands below do exactly the same thing and also work in both shells. If PowerShell blocks the script, see [Windows: scripts are disabled](../../docs/TROUBLESHOOTING.md#windows-running-scripts-is-disabled).
<!-- /generated:arch -->

## The in-class path (15 to 20 minutes)

| Step | Command | Minutes | AWS service it stands for |
| --- | --- | --- | --- |
| 1 · Land raw data | `docker compose exec lab python labs/lesson04/step1_land.py` | 2 | S3 loading zone |
| 2 · Crawl and catalogue | `docker compose exec lab python labs/lesson04/step2_crawl.py` | 3 | Glue crawler, Data Catalog |
| 3 · ETL to a star schema | `docker compose exec lab python labs/lesson04/step3_etl.py` | 4 | Glue ETL job, curated zone |
| 4 · Query and chart | `docker compose exec lab python labs/lesson04/step4_query.py` | 4 | Athena, QuickSight |

## Lab questions

1. **Schema drift.** Which column did the crawler flag, and in which file? Would a data warehouse accept that file without a change? Would a data lake?
2. **Lost rows.** How many rows are in `fact_sales`, compared with the raw orders? Where did the missing rows go, and is that acceptable?
3. **The answer.** Which region earned the most on 13 December, and roughly how much? Open `data/lesson04/revenue_by_region.png`.
4. **The bill.** How many bytes did each version (A, B, C) scan? At 100,000 times the size, what does each query cost on Athena at US$5 per TB?
5. **Star schema.** How many joins did the revenue-by-region query need? What would a snowflake schema add?

## Going further

- Load the column that step 3 left out. Which table does it belong in?
- Write the Athena-style query for revenue by product category per day, and estimate its cost.
- Original AWS version (Glue, Athena, QuickSight with movies, shopping and rice-production data): see the Week 4 lab guide on eLearn.
