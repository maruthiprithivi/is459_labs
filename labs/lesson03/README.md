# Lesson 3 lab: queues, documents and a landing zone

**Use case.** The 12.12 sale is over. Every ShopLah order produced three messages on the `orders` queue: created, paid, shipped. Before anyone builds a report, you must get those messages in safely, store RivalMart's product data as documents, and land everything in the data lake.

**Time:** about 30 minutes in class: 15 to 20 minutes to run and explore, then 10 to 15 minutes of discussion. **You need:** the lab container running. For MongoDB, start it once before class (it is a separate download of about 300 MB):

```bash
docker compose --profile week03 pull
docker compose --profile week03 up -d
```

No MongoDB? Add `--mock` to step 2 and it uses an in-memory stand-in with the same commands.

<!-- generated:arch -->
## How this week connects

| | |
| --- | --- |
| **You need** | Nothing from earlier weeks. MongoDB is optional. |
| **Ideas it builds on** | Week 1's data checks (duplicates, bad values), now on messages<br>Week 2's cursor pages and HTTP 429, now in `step2_documents.py` |
| **Leads to** | Week 4's crawler finds the orders you land in step 3<br>Week 7 sends the same 4,635 order messages through Kafka |

**Connect the weeks (optional).** Open `fetch_rivalmart()` in `step2_documents.py`. Which lines handle the two problems you met in Week 2 step 3?

The whole route is in [the learning path](../../docs/LEARNING-PATH.md).

## How the lab fits together

```mermaid
flowchart LR
  subgraph laptop["Your laptop (Docker)"]
    subgraph sim["sim container :8000"]
      q[["ShopLah orders queue<br/>/shoplah/orders (4,635 messages)"]]
      api[["RivalMart API<br/>/rival/api/products"]]
    end
    subgraph lab["lab container"]
      s1["1 · Consume the queue<br/>by offset"]
      s2["2 · Store documents"]
      s3["3 · Land in the lake"]
    end
    mongo[("mongo container :27017<br/>profile week03")]
    subgraph data["data/lesson03/"]
      o1[("orders_clean / dlq / late .jsonl")]
      o3[("lake/loading/source=shoplah_orders/<br/>hourly folders")]
    end
  end
  q --> s1 --> o1
  api --> s2 --> mongo
  s2 -. "no MongoDB running" .-> mm[("in-memory stand-in<br/>mongomock")]
  o1 --> s3 --> o3
```

## Run it on macOS or Windows

Open the `is459_labs` folder in Terminal (macOS) or PowerShell (Windows). The launcher runs the same step inside the container on both systems, so your numbers match everyone else's.

| | macOS (Terminal) | Windows (PowerShell) |
| --- | --- | --- |
| Start the lab | `./lab.sh start 3` | `.\lab.ps1 start 3` |
| Step 1 | `./lab.sh step 3 1` | `.\lab.ps1 step 3 1` |
| Step 2 | `./lab.sh step 3 2` | `.\lab.ps1 step 3 2` |
| Step 3 | `./lab.sh step 3 3` | `.\lab.ps1 step 3 3` |
| All steps in order | `./lab.sh week 3` | `.\lab.ps1 week 3` |
| Something wrong? | `./lab.sh doctor` | `.\lab.ps1 doctor` |

The longer `docker compose exec lab python labs/...` commands below do exactly the same thing and also work in both shells. If PowerShell blocks the script, see [Windows: scripts are disabled](../../docs/TROUBLESHOOTING.md#windows-running-scripts-is-disabled).
<!-- /generated:arch -->

## The in-class path (15 to 20 minutes)

| Step | Command | Minutes |
| --- | --- | --- |
| 1 · Consume the queue | `docker compose exec lab python labs/lesson03/step1_queue.py` | 5 |
| 2 · Store documents | `docker compose exec lab python labs/lesson03/step2_documents.py` | 5 |
| 3 · Land in the lake | `docker compose exec lab python labs/lesson03/step3_landing.py` | 3 |

Keep the output on screen: the lab questions in the slides are answered from it.

## Lab questions

Answer these from your own output, then we discuss them in class (10 to 15 minutes).

1. **Dead letters.** How many messages went to the dead-letter queue, and for which reasons? Who should look at them, and what should happen next?
2. **Duplicates and order.** How many duplicates were dropped? How many orders show "shipped" before "paid"? Would a FIFO queue fix either?
3. **Late events.** With a 5-minute cut-off, how many events were dropped? Re-run with `--late-minutes 30`. What did you gain, and what did the report lose?
4. **Documents.** How many different document shapes did MongoDB store? How would a relational table hold the same products?
5. **Landing zone.** An analyst only needs orders from 02:00 to 03:00. How many files must the query read, and why does the folder layout matter?

## Going further

- Change step 2 to also store the clean orders from step 1 as documents, then write an aggregation pipeline for revenue per hour.
- In MongoDB Compass (connect to `mongodb://localhost:27017`), find the 6 products with no rating.
- Original AWS version of this lab (MongoDB on EC2, S3 loading zone): see the Week 3 lab guide on eLearn.
