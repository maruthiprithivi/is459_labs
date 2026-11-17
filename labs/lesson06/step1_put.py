"""Step 1 · Put the 12.12 click log into HDFS (about 4 minutes)
ShopLah wants to keep every click from every sale, for years. One file can
grow bigger than any single disk, so HDFS cuts it into blocks and spreads
copies of each block over several DataNodes.

Run:  python labs/lesson06/step1_put.py
Then try the commands yourself:  python labs/lesson06/hdfs.py -ls /logs
"""
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from minihdfs import MB, MiniHDFS  # noqa: E402

EVENTS = Path("data/lesson01/events.parquet")
LOG = Path("data/lesson06/clicks_1212.csv")


def make_log():
    if not EVENTS.exists():
        print("Lesson 1 data not found: generating it (about 20 seconds)...")
        subprocess.run([sys.executable, "labs/lesson01/step1_generate.py"], check=True)
    import pandas as pd
    LOG.parent.mkdir(parents=True, exist_ok=True)
    pd.read_parquet(EVENTS).to_csv(LOG, index=False)


def main():
    stale = not EVENTS.exists() or not LOG.exists() or LOG.stat().st_mtime < EVENTS.stat().st_mtime
    if stale:
        make_log()
    fs = MiniHDFS.format(datanodes=4, block_mb=16, replication=3)
    fs.mkdir("/logs")
    info = fs.put(LOG, "/logs/clicks_1212.csv")

    size = LOG.stat().st_size
    print(f"Local file: {LOG}  {size / MB:.1f} MB, {sum(1 for _ in open(LOG)) - 1:,} click events\n")
    print("Cluster: 4 DataNodes (dn1-dn4), block size 16 MB (real HDFS: 128 MB), replication 3\n")
    print(f"1. Blocks: {len(info['blocks'])}")
    for b in info["blocks"]:
        print(f"      blk_{b['id']}  {b['size'] / MB:5.1f} MB  on {', '.join(b['nodes'])}")
    print(f"   The last block is {info['blocks'][-1]['size'] / MB:.1f} MB: blocks are 'up to' 16 MB, not padded.")
    usage = fs.usage()
    total = sum(usage.values())
    print(f"\n2. Bytes stored across the cluster: {total / MB:.1f} MB for a {size / MB:.1f} MB file ({total / size:.0f}x)")
    for d, b in usage.items():
        print(f"      {d}  {b / MB:6.1f} MB")
    per_node = Counter(n for b in info["blocks"] for n in b["nodes"])
    print(f"\n   Replicas per DataNode: {dict(sorted(per_node.items()))}")
    print("\nThe NameNode's metadata is in data/lesson06/hdfs/namenode/fsimage.json. Open it: it is small.")


if __name__ == "__main__":
    main()
