# The learning path: how the labs build on each other

You follow one shop, ShopLah, from its 12.12 sale to a full data platform. Each week adds one part and uses something you already have. Solid arrows are files or messages used again. Dotted arrows are ideas used again.

```mermaid
flowchart TB
  w1["Week 1 · The 5Vs<br/>generate, check, decide"]
  w2["Week 2 · APIs<br/>pages, limits, polling"]
  w3["Week 3 · Queues and documents<br/>land raw data"]
  w4["Week 4 · Lake to star schema<br/>partitions, cost per query"]
  w5["Week 5 · Spark<br/>partitions and shuffle"]
  w6["Week 6 · HDFS and MapReduce<br/>blocks, replicas, sort"]
  w7["Week 7 · Kafka<br/>topics, groups, failures"]
  w8["Week 8 · Tuning Spark<br/>stages, skew, broadcast"]
  pb(["Project: blockchain-ingestion"])
  pc(["Project: campusstream-agent-lab"])
  pv(["Project: velocity-showdown"])
  w1 -- "events.parquet" --> w5
  w1 -- "events.parquet" --> w6
  w3 -- "orders in the lake" --> w4
  w3 -- "same order messages" --> w7
  w1 -. "Parquet, DuckDB" .-> w4
  w1 -. "data quality" .-> w3
  w2 -. "cursors, 429" .-> w3
  w4 -. "partitioned folders" .-> w5
  w5 -. "shuffle" .-> w6
  w6 -. "replication" .-> w7
  w5 -. "stages, tasks" .-> w8
  w6 -. "uneven reducers" .-> w8
  w2 -. "polling an API" .-> pb
  w4 -. "SQL on columns" .-> pc
  w7 -. "a real broker" .-> pv
```

## Week by week

| Week | You need | Data it reuses | Leads to |
| --- | --- | --- | --- |
| 1 · [The 5Vs of a flash sale](../labs/lesson01/README.md) | Nothing. Start here. | none | Week 5 runs Spark on this week's `events.parquet`<br>Week 6 stores the same click log in HDFS<br>Week 4 puts a price on this week's CSV or Parquet choice (step 4) |
| 2 · [Collecting data from a real API](../labs/lesson02/README.md) | Nothing from Week 1. The replay runs inside the lab. | none | Week 3 reads another API with pages, a key and a rate limit<br>Week 7 polls again, but from Kafka |
| 3 · [Queues, documents and a landing zone](../labs/lesson03/README.md) | Nothing from earlier weeks. MongoDB is optional. | none | Week 4's crawler finds the orders you land in step 3<br>Week 7 sends the same 4,635 order messages through Kafka |
| 4 · [From a data lake to a star schema](../labs/lesson04/README.md) | Nothing is required. With Week 3 step 3 done, your catalogue has one more table. | Week 3's `data/lake/loading/source=shoplah_orders/`, if it is there | Week 5 writes Parquet partitioned by time slot, like step 3 here<br>The campusstream project puts an AI agent on top of SQL like step 4 |
| 5 · [Spark on your laptop](../labs/lesson05/README.md) | Week 1 step 1. If you skipped it, step 1 here makes the data for you. | Week 1's `events.parquet` and `products.csv` | Week 6 does the shuffle from step 2 by hand<br>Week 8 finds out why a Spark job is slow |
| 6 · [HDFS and MapReduce](../labs/lesson06/README.md) | Week 1 step 1. If you skipped it, step 1 here makes the data for you. | Week 1's `events.parquet`, written out as a CSV click log | Week 7 has replicas, leaders and failures again, for messages instead of files |
| 7 · [Kafka topics, groups and failures](../labs/lesson07/README.md) | Nothing. Step 1 creates the messages. | The same order log as Week 3 (`sim/orders.py`) | The velocity-showdown project runs a real Kafka broker with three live streams |
| 8 · [Tuning a slow Spark job](../labs/lesson08/README.md) | Nothing. The first step you run makes the data. Do Week 5 first if Spark is new to you. | none | Your own jobs: read the numbers, change one thing, measure again |

## Missed a week?

One command runs all of a week's steps in order and leaves its files in `data/` for the later weeks:

| macOS | Windows |
| --- | --- |
| `./lab.sh week 1` | `.\lab.ps1 week 1` |

If you start a step too early, it tells you which step to run first.

## Connect the weeks

One optional exercise per week. Each one links two labs.

1. **Week 1.** Step 5 lists five kinds of bad data. Write down which ones you would drop. In Week 3 you meet bad data again, this time while it is still arriving.
2. **Week 2.** Compare step 4 with Week 1 step 3. In which one can you miss an event, and why?
3. **Week 3.** Open `fetch_rivalmart()` in `step2_documents.py`. Which lines handle the two problems you met in Week 2 step 3?
4. **Week 4.** Look for `shoplah_orders` in the output of step 2. Which lab and step put it in the lake? If it is missing, run `week 3` with the launcher and crawl again.
5. **Week 5.** Week 1 step 4 ranks products by units sold in the first 10 minutes. Step 3 here ranks them by revenue over the whole hour. Is the winner the same? Why could it differ?
6. **Week 6.** Add up the revenue in step 3 and compare it with Week 5 step 2. They are close but not equal. Read the filters in both scripts: which rows does one count that the other leaves out?
7. **Week 7.** Step 1 says some messages had no order_id. Find the same number in the output of Week 3 step 1. What did Week 3 do with those messages, and what happens to them here?
8. **Week 8.** Compare step 4 with the two reducers in Week 6 step 3. What do the two cases have in common?

## After the weekly labs: the projects

| Project | Do it after | What is new |
| --- | --- | --- |
| [velocity-showdown](../projects/velocity-showdown/README.md) | Week 7 | A real Kafka broker and three live public streams, stored in ClickHouse |
| [blockchain-ingestion](../projects/blockchain-ingestion/README.md) | Week 2 (Week 4 helps) | A collector that runs unattended: retries, safety limits, data quality, compression, a dashboard |
| [campusstream-agent-lab](../projects/campusstream-agent-lab/README.md) | Week 4 | A local AI model plans the query; your job is to check its evidence |
