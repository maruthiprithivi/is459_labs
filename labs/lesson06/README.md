# Lesson 6 lab: HDFS and MapReduce, by hand

**Use case.** ShopLah wants to keep every click from every sale, for years. Soon one log file will be bigger than any single disk, and disks fail. You put the 12.12 click log into a small HDFS cluster, break a DataNode on purpose, and run a MapReduce job the Hadoop Streaming way.

The cluster is a teaching model in Python (`minihdfs.py`): one NameNode metadata file and four DataNode folders, with HDFS's rules for blocks, replication, failure and re-replication. The block size is 16 MB instead of 128 MB so a laptop-sized file still splits into several blocks. `mapper.py` and `reducer.py` are real Hadoop Streaming scripts: they run unchanged on the Hadoop cluster from the AWS lab guide.

**Time:** about 30 minutes in class: 15 to 20 minutes to run and explore, then 10 to 15 minutes of discussion. **You need:** the lab container running. Step 1 reuses Lesson 1's events (or generates them in about 20 seconds).

<!-- generated:arch -->
## How this week connects

| | |
| --- | --- |
| **You need** | Week 1 step 1. If you skipped it, step 1 here makes the data for you. |
| **Data it reuses** | Week 1's `events.parquet`, written out as a CSV click log |
| **Ideas it builds on** | Week 5's partitions and shuffle, now as HDFS blocks and a sort you can see |
| **Leads to** | Week 7 has replicas, leaders and failures again, for messages instead of files |

**Connect the weeks (optional).** Add up the revenue in step 3 and compare it with Week 5 step 2. They are close but not equal. Read the filters in both scripts: which rows does one count that the other leaves out?

The whole route is in [the learning path](../../docs/LEARNING-PATH.md).

## How the lab fits together

```mermaid
flowchart LR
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
  hdfs --> s3 --> out(["revenue per device"])
```

## Run it on macOS or Windows

Open the `is459_labs` folder in Terminal (macOS) or PowerShell (Windows). The launcher runs the same step inside the container on both systems, so your numbers match everyone else's.

| | macOS (Terminal) | Windows (PowerShell) |
| --- | --- | --- |
| Start the lab | `./lab.sh start` | `.\lab.ps1 start` |
| Step 1 | `./lab.sh step 6 1` | `.\lab.ps1 step 6 1` |
| Step 2 | `./lab.sh step 6 2` | `.\lab.ps1 step 6 2` |
| Step 3 | `./lab.sh step 6 3` | `.\lab.ps1 step 6 3` |
| All steps in order | `./lab.sh week 6` | `.\lab.ps1 week 6` |
| Something wrong? | `./lab.sh doctor` | `.\lab.ps1 doctor` |

The longer `docker compose exec lab python labs/...` commands below do exactly the same thing and also work in both shells. If PowerShell blocks the script, see [Windows: scripts are disabled](../../docs/TROUBLESHOOTING.md#windows-running-scripts-is-disabled).
<!-- /generated:arch -->

## The in-class path (15 to 20 minutes)

| Step | Command | Minutes |
| --- | --- | --- |
| 1 · Put the click log into HDFS | `docker compose exec lab python labs/lesson06/step1_put.py` | 4 |
| 2 · A DataNode dies | `docker compose exec lab python labs/lesson06/step2_failure.py` | 4 |
| 3 · MapReduce, Hadoop Streaming style | `docker compose exec lab python labs/lesson06/step3_mapreduce.py` | 5 |

Try the `hadoop fs`-style commands any time:

```bash
docker compose exec lab python labs/lesson06/hdfs.py -ls /logs
docker compose exec lab python labs/lesson06/hdfs.py fsck
docker compose exec lab python labs/lesson06/hdfs.py kill dn3
docker compose exec lab python labs/lesson06/hdfs.py report
```

## Lab questions

Answer these from your own output, then we discuss them in class (10 to 15 minutes).

1. **Blocks and the bill.** How many blocks did the click log become, and how big is the last one? How many MB did the cluster store for that one file? Why split a file at all, and is the extra storage worth it?
2. **A DataNode dies.** With dn2 down, how many blocks were under-replicated, and could you still read the file? What did the NameNode do next?
3. **Replication 1.** With replication 1, how many blocks were lost? The single-node install in the AWS hands-on uses `dfs.replication = 1`. Fine for class; for ShopLah?
4. **Map tasks.** How many map tasks ran, and how many lines did a block boundary cut in half? Why does each map task run on a node that holds its block?
5. **Reduce.** Which device earned the most? Why did one reducer get far more records than the other?

## Going further

- Kill two DataNodes with `hdfs.py kill`, then run `hdfs.py fsck`. How many failures can a replication-3 file survive on 4 nodes? On 3?
- Change `mapper.py` to count events per `event_type` instead. Which phase changes, which stays the same?
- Original AWS version (single-node Hadoop on EC2, `hadoop fs` commands, the Python word counter with Hadoop Streaming): see the original Week 6 slides (the AWS hands-on section).
