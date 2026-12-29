# Teaching guide: how the weekly labs are built

For instructors and anyone (person or agent) adding or changing a weekly lab. Students don't need this file.

## The class shape every lab serves

Each IS459 class has a 60 to 90 minute lecture, then a **30-minute local lab**, then a separate AWS hands-on. The local lab is:

1. **15 to 20 minutes running and exploring:** 3 to 6 steps, each a small script that prints what it did. Longer steps are marked homework.
2. **10 to 15 minutes of discussion:** exactly **five questions** in the lab README, each answerable only from the student's own output. Pairs find the numbers, then the whole class discusses them in the room.

Answer keys are never committed. They live in an instructor-only file outside this repository.

## One story per week

Every lab follows one concrete case so students have something to hold on to:

| Week | Story |
| --- | --- |
| 1 | ShopLah's 12.12 flash sale: one million events, one decision (what to restock at 00:15) |
| 2 | ShopLah wants to accept crypto on 12.12 and needs live prices from the Coinbase public API |
| 3 | The sale is over: 4,635 order messages wait on the queue; some are broken, duplicated, late or out of order |
| 4 | Finance asks which region earned the most on 13 December |
| 5 | The data is outgrowing one machine: test the Spark job locally before paying for EMR |
| 6 | The click log is too big for one disk: store it in HDFS, lose a DataNode, run MapReduce |
| 7 | At midnight on 12.12 five teams need every order: Kafka carries them, then a consumer and a broker fail |
| 8 | The nightly 12.12 sales report finishes too late: read Spark's own numbers, change one thing, measure again |

## Rules for lab code

- **Deterministic.** Every generator takes a fixed seed, so every laptop prints the same numbers and answers can be checked. Week 2 step 1 (live prices) and the timings in Weeks 5 and 8 are the only exceptions, and the README says so.
- **Offline by default.** The only network call is Week 2's Coinbase public API (no key, 10 requests a second per IP, shared by the whole class behind one campus IP, so some students may get the replay). Every live call has a recorded replay in `sim/` (`/cb`), used automatically when the network fails and for all discussion numbers. CoinGecko's keyless tier (about 5 calls a minute per IP) is not usable in class.
- **Fictional data.** Shops, products, users and shop prices are invented. Don't use real people or companies except for public reference data like Week 2's prices.
- **One step, one idea.** Each `stepN_*.py` starts with a docstring: what it teaches, how to run it, which earlier step's files it reads. It writes only under `data/lessonNN/`.
- **Build on earlier weeks.** Reuse an earlier week's files or idea where it fits, and add the link to `BUILDS` in `tools/lab_docs.py`. A step that reads another step's file calls `need()` from `labs/needs.py`, so a student who skipped it gets a command to run, not a traceback.
- **Fallbacks.** If a step needs an optional service (MongoDB in Week 3, a real Kafka broker in Week 7), it falls back to a stand-in when the service isn't running and says so.
- **Teaching models for clusters.** Hadoop and Kafka are too heavy to run as real multi-node clusters on a student laptop. Weeks 6 and 7 use small Python models that follow the real rules: Mini HDFS (`labs/lesson06/minihdfs.py`: NameNode metadata, four DataNodes, 16 MB blocks, replication 3, fsck, re-replication, real Hadoop Streaming mapper and reducer) and Mini Kafka (`sim/kafka.py`: three brokers, leaders and in-sync replicas, Kafka's murmur2 partitioner checked against Kafka's test vectors, the range assignor, committed offsets, lag, leader election). The real tools stay available (`labs/lesson07/real_kafka.py` with the `week07` profile).
- **Numbers on lecture material come from real lab runs**, labelled "measured on one laptop". Never invent a benchmark.

## The container strategy

One image (`ghcr.io/maruthiprithivi/is459-lab:<tag>`) is downloaded in Week 1 and reused all term. See [CONTAINER.md](CONTAINER.md). In short:

- A new Python library is pinned in `image/requirements.txt` and means a new image tag (`2026.1` → `2026.2`). Avoid mid-term bumps: each is another 1.5 GB download for students.
- New services go in `docker-compose.yml` under a profile (`week03`: MongoDB, `week07`: Kafka), so Week 1 stays light.
- Spark runs inside the lab image in local mode (pyspark + Java 21), UI on port 4040.

## Adding or changing a lab (checklist)

1. Create or edit `labs/lessonNN/` with `stepN_*.py` files, a `README.md` (use case, steps table, five questions, going further) and a notebook.
2. Need fake data or a fake service? Add routes to `sim/` or a compose profile. Seed everything.
3. Add the steps to `labs/selftest.py` with small data and run it: `./lab.sh check`.
4. Update the diagrams and the macOS/Windows command tables: edit the diagram for that week in `tools/lab_docs.py`, then run `python3 tools/lab_docs.py` from the repository root. It rewrites the generated block in each lab README (between `<!-- generated:arch -->` markers) and `docs/ARCHITECTURE.md`.
5. Record the numbers students will see, with the machine they came from, in the instructor answer file.
6. Open a pull request. CI checks links, compose files and both launchers, builds the image and runs every step in it. Merging publishes a new image only when `image/` changed.
