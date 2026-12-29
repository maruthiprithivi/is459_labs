# Lesson 7 lab: Kafka topics, consumer groups and failures

**Use case.** At midnight on 12.12, five ShopLah teams want the same order events: the warehouse, payments, email, fraud checks and analytics. Instead of each team calling the shop, the shop writes every event once to Kafka, and each team reads at its own pace. You produce the sale's order events into a topic, share them out with consumer groups, then break a consumer and a broker.

The cluster is a mini Kafka inside the simulator (`sim/kafka.py`): 3 brokers, partitions with leaders and in-sync replicas, Kafka's own murmur2 key partitioner, the range assignor for consumer groups, committed offsets, lag and leader election. The client (`minikafka.py`) uses kafka-python's names, so the code reads like real Kafka code. A real broker is optional (see the end).

**Time:** about 30 minutes in class: 15 to 20 minutes to run and explore, then 10 to 15 minutes of discussion. **You need:** the lab container running.

<!-- generated:arch -->
## How this week connects

| | |
| --- | --- |
| **You need** | Nothing. Step 1 creates the messages. |
| **Data it reuses** | The same order log as Week 3 (`sim/orders.py`) |
| **Ideas it builds on** | Week 3's queue and offsets<br>Week 6's replication and failures<br>Week 2's polling |
| **Leads to** | The velocity-showdown project runs a real Kafka broker with three live streams |

**Connect the weeks (optional).** Step 1 says some messages had no order_id. Find the same number in the output of Week 3 step 1. What did Week 3 do with those messages, and what happens to them here?

The whole route is in [the learning path](../../docs/LEARNING-PATH.md).

## How the lab fits together

```mermaid
flowchart LR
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
  s1 -. "real_kafka.py" .-> real
```

## Run it on macOS or Windows

Open the `is459_labs` folder in Terminal (macOS) or PowerShell (Windows). The launcher runs the same step inside the container on both systems, so your numbers match everyone else's.

| | macOS (Terminal) | Windows (PowerShell) |
| --- | --- | --- |
| Start the lab | `./lab.sh start` | `.\lab.ps1 start` |
| Step 1 | `./lab.sh step 7 1` | `.\lab.ps1 step 7 1` |
| Step 2 | `./lab.sh step 7 2` | `.\lab.ps1 step 7 2` |
| Step 3 | `./lab.sh step 7 3` | `.\lab.ps1 step 7 3` |
| All steps in order | `./lab.sh week 7` | `.\lab.ps1 week 7` |
| Something wrong? | `./lab.sh doctor` | `.\lab.ps1 doctor` |

The longer `docker compose exec lab python labs/...` commands below do exactly the same thing and also work in both shells. If PowerShell blocks the script, see [Windows: scripts are disabled](../../docs/TROUBLESHOOTING.md#windows-running-scripts-is-disabled).
<!-- /generated:arch -->

## The in-class path (15 to 20 minutes)

| Step | Command | Minutes |
| --- | --- | --- |
| 1 · Topics, partitions and keys | `docker compose exec lab python labs/lesson07/step1_produce.py` | 4 |
| 2 · Consumer groups | `docker compose exec lab python labs/lesson07/step2_groups.py` | 4 |
| 3 · A consumer crashes, then a broker | `docker compose exec lab python labs/lesson07/step3_failures.py` | 5 |

Peek at the cluster any time: http://localhost:8000/kafka/describe?topic=orders and http://localhost:8000/kafka/lag?group=warehouse

## Lab questions

Answer these from your own output, then we discuss them in class (10 to 15 minutes).

1. **Keys and ordering.** How many messages went to each partition of `orders`? How many orders had their events split across partitions, with a key and without one? Kafka only keeps order inside a partition: why must the shop key its messages by order_id?
2. **Consumer groups.** In the warehouse group, how many messages did each packer read? How many did the analytics group read, and why is that number different?
3. **Too many consumers.** After packer-3 and packer-4 joined, which packer was idle? What does that tell you about choosing the number of partitions?
4. **A consumer crashes.** What was the total lag right after ful-2 crashed, and how many messages were processed twice? Is that acceptable for packing? For charging a card?
5. **A broker stops.** Which partition changed leader, and how many of the 300 payments were lost on the replication-1 topic?

## Going further

- Run `step3_failures.py` with broker 2 instead of 1 (edit `stop_broker(1)`). Which partitions move now?
- **A real broker (optional, about 320 MB to download, built once on your laptop):**

  ```bash
  docker compose --profile week07 up -d
  docker compose exec lab python labs/lesson07/real_kafka.py
  docker compose exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list
  docker compose exec kafka /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic orders_real --from-beginning --max-messages 5
  ```

  Kafka's default partitioner uses the same murmur2 hash as the mini cluster, so each order lands in the same partition as in step 1. The counts can differ by a few: messages without an order_id have no key, and each Kafka client spreads those in its own way.
- **Challenge from the original deck:** send Week 2's Scrapy items (from the AWS session), or the trades in `data/lesson02/trades.parquet`, to a Kafka topic instead of a file.
- Original AWS version (Kafka installed on EC2 with ZooKeeper, console producer and consumer, topic commands): see the original Kafka slides (the AWS hands-on section).
