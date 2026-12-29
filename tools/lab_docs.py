"""Regenerates the connections table, architecture diagram and macOS/Windows command table in every
weekly lab README, and writes docs/ARCHITECTURE.md and docs/LEARNING-PATH.md. Run from the repo root. Idempotent."""
import re, pathlib, glob

ROOT = pathlib.Path('.')

D = {}
D[1] = """flowchart LR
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
  s6 --> out(["restock decision at 00:15"])"""
D[2] = """flowchart LR
  subgraph lab["lab container"]
    direction TB
    s1["1 · Call a real API"]
    s2["2 · Pull 24 h of candles<br/>3 calls, 300 per call"]
    s3["3 · Pages and rate limits<br/>CB-AFTER cursor, 429"]
    s4["4 · Poll for new trades"]
    s5["5 · Value: one decision"]
  end
  cb[("Coinbase Exchange public API<br/>internet · no key")]
  rp[["sim container :8000<br/>/cb replay: same paths, recorded data"]]
  subgraph data["data/lesson02/"]
    c[("candles.parquet")]
    t[("trades.parquet")]
  end
  s1 -- "live (replay if offline)" --> cb
  s2 -- "replay by default<br/>(--live: real API)" --> rp
  s3 --> rp
  s4 --> rp
  s2 --> c
  s3 --> t
  c --> s5
  s5 --> out(["is a 15-minute price hold safe?"])"""
D[3] = """flowchart LR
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
  o1 --> s3 --> o3"""
D[4] = """flowchart LR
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
  l1 & l2 --> s3 --> l3 --> s4 --> l4"""
D[5] = """flowchart LR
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
  w1 --> s3 --> out(["timings on screen"])"""
D[6] = """flowchart LR
  w1[("Week 1 click log")]
  subgraph laptop["Your laptop: lab container"]
    subgraph hdfs["Mini HDFS (Python model of HDFS rules)"]
      nn["NameNode<br/>hdfs/namenode/fsimage.json"]
      dn1[("dn1")]
      dn2[("dn2")]
      dn3[("dn3")]
      dn4[("dn4")]
      nn --- dn1 & dn2 & dn3 & dn4
    end
    s1["1 · Put the click log<br/>16 MB blocks × 3 replicas"]
    s2["2 · A DataNode dies<br/>fsck, re-replicate"]
    s3["3 · MapReduce<br/>mapper.py → reducer.py"]
  end
  w1 --> s1 --> hdfs
  s2 -- "kill / revive" --> hdfs
  hdfs --> s3 --> out(["revenue per device"])"""
D[7] = """flowchart LR
  subgraph lab["lab container · kafka-python style client"]
    direction TB
    s1["1 · Produce orders<br/>with and without a key"]
    s2["2 · Consumer groups<br/>warehouse + analytics"]
    s3["3 · Break things<br/>crash a consumer, stop a broker"]
  end
  subgraph sim["sim container · mini Kafka at :8000/kafka"]
    direction TB
    t1[["orders · orders_nokey<br/>3 partitions each"]]
    t2[["payments_rf3 · payments_rf1"]]
    br[("brokers 1 · 2 · 3<br/>leaders + in-sync replicas")]
    t1 & t2 --- br
  end
  real[("optional real Kafka broker<br/>profile week07 · kafka:9092")]
  s1 -- produce --> t1
  t1 -- "poll + commit offsets" --> s2
  s3 -- "produce, then stop broker 1" --> t2
  s1 -. "real_kafka.py" .-> real"""
D[8] = """flowchart LR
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
  spark -. "stages, tasks, shuffle, spill" .-> ui"""

TITLES = {1: 'The 5Vs of a flash sale', 2: 'Collecting data from a real API', 3: 'Queues, documents and a landing zone',
          4: 'From a data lake to a star schema', 5: 'Spark on your laptop', 6: 'HDFS and MapReduce', 7: 'Kafka topics, groups and failures',
          8: 'Tuning a slow Spark job'}

# How the weeks build on each other. "data" is a real file link, "idea" is a concept used again.
# "connect" is an optional exercise that needs both weeks. Never put an answer here.
BUILDS = {
    1: dict(needs="Nothing. Start here.",
            data=[], ideas=[],
            leads=["Week 5 runs Spark on this week's `events.parquet`", "Week 6 stores the same click log in HDFS",
                   "Week 4 puts a price on this week's CSV or Parquet choice (step 4)"],
            connect="Step 5 lists five kinds of bad data. Write down which ones you would drop. In Week 3 you meet bad data again, this time while it is still arriving."),
    2: dict(needs="Nothing from Week 1. The replay runs inside the lab.",
            data=[], ideas=["Week 1 step 3 received a live stream. This week you have to ask for data yourself"],
            leads=["Week 3 reads another API with pages, a key and a rate limit", "Week 7 polls again, but from Kafka"],
            connect="Compare step 4 with Week 1 step 3. In which one can you miss an event, and why?"),
    3: dict(needs="Nothing from earlier weeks. MongoDB is optional.",
            data=[], ideas=["Week 1's data checks (duplicates, bad values), now on messages", "Week 2's cursor pages and HTTP 429, now in `step2_documents.py`"],
            leads=["Week 4's crawler finds the orders you land in step 3", "Week 7 sends the same 4,635 order messages through Kafka"],
            connect="Open `fetch_rivalmart()` in `step2_documents.py`. Which lines handle the two problems you met in Week 2 step 3?"),
    4: dict(needs="Nothing is required. With Week 3 step 3 done, your catalogue has one more table.",
            data=["Week 3's `data/lake/loading/source=shoplah_orders/`, if it is there"], ideas=["Week 1's Parquet and DuckDB, now with partitions and a price per query"],
            leads=["Week 5 writes Parquet partitioned by time slot, like step 3 here", "The campusstream project puts an AI agent on top of SQL like step 4"],
            connect="Look for `shoplah_orders` in the output of step 2. Which lab and step put it in the lake? If it is missing, run `week 3` with the launcher and crawl again."),
    5: dict(needs="Week 1 step 1. If you skipped it, step 1 here makes the data for you.",
            data=["Week 1's `events.parquet` and `products.csv`"], ideas=["Week 1's CSV and Parquet race, now with Spark in it", "Week 4's partitioned folders"],
            leads=["Week 6 does the shuffle from step 2 by hand", "Week 8 finds out why a Spark job is slow"],
            connect="Week 1 step 4 ranks products by units sold in the first 10 minutes. Step 3 here ranks them by revenue over the whole hour. Is the winner the same? Why could it differ?"),
    6: dict(needs="Week 1 step 1. If you skipped it, step 1 here makes the data for you.",
            data=["Week 1's `events.parquet`, written out as a CSV click log"], ideas=["Week 5's partitions and shuffle, now as HDFS blocks and a sort you can see"],
            leads=["Week 7 has replicas, leaders and failures again, for messages instead of files"],
            connect="Add up the revenue in step 3 and compare it with Week 5 step 2. They are close but not equal. Read the filters in both scripts: which rows does one count that the other leaves out?"),
    7: dict(needs="Nothing. Step 1 creates the messages.",
            data=["The same order log as Week 3 (`sim/orders.py`)"], ideas=["Week 3's queue and offsets", "Week 6's replication and failures", "Week 2's polling"],
            leads=["The velocity-showdown project runs a real Kafka broker with three live streams"],
            connect="Step 1 says some messages had no order_id. Find the same number in the output of Week 3 step 1. What did Week 3 do with those messages, and what happens to them here?"),
    8: dict(needs="Nothing. The first step you run makes the data. Do Week 5 first if Spark is new to you.",
            data=[], ideas=["Week 5's partitions and shuffle, now with Spark's own numbers", "Week 6's reducers, which did not get equal shares either"],
            leads=["Your own jobs: read the numbers, change one thing, measure again"],
            connect="Compare step 4 with the two reducers in Week 6 step 3. What do the two cases have in common?"),
}


def builds_block(n):
    b = BUILDS[n]
    rows = [f"| **You need** | {b['needs']} |"]
    if b["data"]:
        rows.append(f"| **Data it reuses** | {'<br>'.join(b['data'])} |")
    if b["ideas"]:
        rows.append(f"| **Ideas it builds on** | {'<br>'.join(b['ideas'])} |")
    rows.append(f"| **Leads to** | {'<br>'.join(b['leads'])} |")
    return ("## How this week connects\n\n| | |\n| --- | --- |\n" + "\n".join(rows) + "\n\n"
            f"**Connect the weeks (optional).** {b['connect']}\n\n"
            "The whole route is in [the learning path](../../docs/LEARNING-PATH.md).\n")


def steps(n):
    d = ROOT / f'labs/lesson{n:02d}'
    return sorted(int(re.match(r'step(\d+)_', p.name).group(1)) for p in d.glob('step*_*.py'))

def run_block(n):
    rows = [f'| Start the lab | `./lab.sh start{" 3" if n == 3 else ""}` | `.\\lab.ps1 start{" 3" if n == 3 else ""}` |']
    for s in steps(n):
        rows.append(f'| Step {s} | `./lab.sh step {n} {s}` | `.\\lab.ps1 step {n} {s}` |')
    rows.append(f'| All steps in order | `./lab.sh week {n}` | `.\\lab.ps1 week {n}` |')
    rows.append('| Something wrong? | `./lab.sh doctor` | `.\\lab.ps1 doctor` |')
    return ("## Run it on macOS or Windows\n\n"
            "Open the `is459_labs` folder in Terminal (macOS) or PowerShell (Windows). The launcher runs the same step "
            "inside the container on both systems, so your numbers match everyone else's.\n\n"
            "| | macOS (Terminal) | Windows (PowerShell) |\n| --- | --- | --- |\n" + "\n".join(rows) + "\n\n"
            "The longer `docker compose exec lab python labs/...` commands below do exactly the same thing and also work in "
            "both shells. If PowerShell blocks the script, see [Windows: scripts are disabled](../../docs/TROUBLESHOOTING.md#windows-running-scripts-is-disabled).\n")

def arch_block(n):
    return f"## How the lab fits together\n\n```mermaid\n{D[n]}\n```\n"

START = '<!-- generated:arch -->'; END = '<!-- /generated:arch -->'
for n in range(1, 9):
    p = ROOT / f'labs/lesson{n:02d}/README.md'
    s = p.read_text()
    s = s.replace('is459-labs', 'is459_labs')
    # drop the old ASCII diagram section (Week 2) and any previous generated block
    s = re.sub(r'## How the lab fits together\n\n```\n.*?```\n\n', '', s, flags=re.S)
    s = re.sub(re.escape(START) + r'.*?' + re.escape(END) + r'\n\n', '', s, flags=re.S)
    block = f"{START}\n{builds_block(n)}\n{arch_block(n)}\n{run_block(n)}{END}\n\n"
    i = s.index('## The in-class path')
    s = s[:i] + block + s[i:]
    p.write_text(s)

# docs/ARCHITECTURE.md
out = ["# How the labs fit together",
       "",
       "Diagrams for every lab in this repository. GitHub draws them from the Mermaid source; in an editor without Mermaid, read the arrows as \"feeds\". Each weekly lab README carries its own copy next to the steps.",
       "",
       "## The weekly lab platform",
       "",
       "One image, started twice by `docker-compose.yml`, plus two optional services behind profiles. Your laptop's `labs/` and `data/` folders are mounted into the container, so code updates arrive with `git pull` and outputs survive restarts.",
       "",
       "```mermaid",
       """flowchart LR
  you(["You: browser + Terminal / PowerShell"])
  subgraph docker["Docker Desktop · compose project is459"]
    lab["lab · JupyterLab + Python + Spark<br/>127.0.0.1:8888 (and :4040 for the Spark UI)"]
    sim["sim · FastAPI simulator<br/>127.0.0.1:8000"]
    mongo[("mongo · MongoDB 8<br/>profile week03 · :27017")]
    kafka[("kafka · Apache Kafka 4.4 KRaft<br/>profile week07 · :29092")]
  end
  subgraph disk["Your laptop's folders"]
    labs["labs/ (code, read-write)"]
    data[("data/ (outputs)")]
    simsrc["sim/ (read-only)"]
  end
  you -- "lab.sh / lab.ps1 → docker compose exec lab python …" --> lab
  you -- http --> lab & sim
  lab -- "SIM_URL=http://sim:8000" --> sim
  lab -. week 3 .-> mongo
  lab -. "week 7, optional" .-> kafka
  labs --- lab
  data --- lab
  simsrc --- sim
  sim -. "Week 2 step 1 only" .-> net[("Coinbase public API")]""",
       "```",
       "",
       "| Simulator route | Week | What it serves |",
       "| --- | --- | --- |",
       "| `/shoplah/products.json`, `/shoplah/stream` | 1 | Products and a bursty server-sent event stream |",
       "| `/cb/...` | 2 | Replay of the Coinbase Exchange public API, with its paging and rate limit |",
       "| `/shoplah/orders`, `/rival/api/products` | 3 | The orders topic after the sale; a competitor API with keys, cursors and 429s |",
       "| `/robots.txt`, `/rival/catalogue`, `/rival/product/...` | lecture demo | A small shop website for crawling examples |",
       "| `/kafka/...` | 7 | A three-broker mini Kafka cluster |",
       ""]
for n in range(1, 9):
    out += [f"## Week {n}: {TITLES[n]}", "", f"Steps and questions: [labs/lesson{n:02d}](../labs/lesson{n:02d}/README.md)", "",
            "```mermaid", D[n], "```", ""]
out += ["## Standalone projects", "",
        "| Project | Diagram |", "| --- | --- |",
        "| Velocity Showdown | [projects/velocity-showdown/README.md#architecture](../projects/velocity-showdown/README.md#architecture) |",
        "| Blockchain ingestion | [projects/blockchain-ingestion/README.md#architecture-diagram](../projects/blockchain-ingestion/README.md#architecture-diagram) |",
        "| CampusStream agent lab | [projects/campusstream-agent-lab/ARCHITECTURE.md](../projects/campusstream-agent-lab/ARCHITECTURE.md) (production and local-lab SVGs) |",
        ""]
(ROOT / 'docs/ARCHITECTURE.md').write_text("\n".join(out))

# docs/LEARNING-PATH.md
path = ["# The learning path: how the labs build on each other",
        "",
        "You follow one shop, ShopLah, from its 12.12 sale to a full data platform. Each week adds one part and uses something you already have. Solid arrows are files or messages used again. Dotted arrows are ideas used again.",
        "",
        "```mermaid",
        """flowchart TB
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
  w7 -. "a real broker" .-> pv""",
        "```",
        "",
        "## Week by week",
        "",
        "| Week | You need | Data it reuses | Leads to |", "| --- | --- | --- | --- |"]
for n in sorted(BUILDS):
    b = BUILDS[n]
    path.append(f"| {n} · [{TITLES[n]}](../labs/lesson{n:02d}/README.md) | {b['needs']} | {'<br>'.join(b['data']) or 'none'} | {'<br>'.join(b['leads'])} |")
path += ["",
         "## Missed a week?",
         "",
         "One command runs all of a week's steps in order and leaves its files in `data/` for the later weeks:",
         "",
         "| macOS | Windows |", "| --- | --- |", "| `./lab.sh week 1` | `.\\lab.ps1 week 1` |",
         "",
         "If you start a step too early, it tells you which step to run first.",
         "",
         "## Connect the weeks",
         "",
         "One optional exercise per week. Each one links two labs.",
         ""]
path += [f"{n}. **Week {n}.** {BUILDS[n]['connect']}" for n in sorted(BUILDS)]
path += ["",
         "## After the weekly labs: the projects",
         "",
         "| Project | Do it after | What is new |", "| --- | --- | --- |",
         "| [velocity-showdown](../projects/velocity-showdown/README.md) | Week 7 | A real Kafka broker and three live public streams, stored in ClickHouse |",
         "| [blockchain-ingestion](../projects/blockchain-ingestion/README.md) | Week 2 (Week 4 helps) | A collector that runs unattended: retries, safety limits, data quality, compression, a dashboard |",
         "| [campusstream-agent-lab](../projects/campusstream-agent-lab/README.md) | Week 4 | A local AI model plans the query; your job is to check its evidence |",
         ""]
(ROOT / 'docs/LEARNING-PATH.md').write_text("\n".join(path))
print('ok')
