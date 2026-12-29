"""Step 3 · Run a MapReduce job the Hadoop Streaming way (about 5 minutes)
Question from Finance: purchases and revenue per device (ios, android, web).

What Hadoop does, and what this script shows you:
  1. one MAP task per block, run on a DataNode that holds that block (data locality)
  2. each map task runs mapper.py, reading its block on stdin
  3. SHUFFLE: map output is sorted by key and sent to the reducers
  4. each REDUCE task runs reducer.py on its sorted keys

A block boundary can cut a line in half. Hadoop's rule: a map task skips the
partial first line of its block (the previous task owns it) and reads on into
the next block to finish its own last line.

Run:  python labs/lesson06/step3_mapreduce.py      (after step 1)
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from labs.needs import need  # noqa: E402
from minihdfs import ROOT, MiniHDFS  # noqa: E402

PATH = "/logs/clicks_1212.csv"
REDUCERS = 2


def partition(key, reducers):
    """Hadoop's default HashPartitioner: (key.hashCode() & Integer.MAX_VALUE) % reducers."""
    h = 0
    for ch in key:
        h = (31 * h + ord(ch)) & 0xFFFFFFFF
    return (h & 0x7FFFFFFF) % reducers


def run(script, text):
    return subprocess.run([sys.executable, str(HERE / script)], input=text, capture_output=True,
                          text=True, check=True).stdout


def main():
    need(ROOT / "namenode/fsimage.json", 6, 1)
    fs = MiniHDFS()
    if PATH not in fs.meta["files"]:
        raise SystemExit("The click log is not in the cluster any more. Run Week 6 step 1 again.")
    blocks = fs.meta["files"][PATH]["blocks"]
    data = [fs.read_block(b) for b in blocks]

    print(f"Input: {PATH}, {len(blocks)} blocks -> {len(blocks)} map tasks\n")
    map_out, cut_lines = [], 0
    for i, (b, (node, chunk)) in enumerate(zip(blocks, data)):
        if i > 0:                                   # skip the partial first line
            chunk = chunk[chunk.index(b"\n") + 1:]
        if i < len(blocks) - 1 and not data[i][1].endswith(b"\n"):
            nxt = data[i + 1][1]                    # finish our last line from the next block
            chunk += nxt[:nxt.index(b"\n") + 1]
            cut_lines += 1
        text = chunk.decode()
        out = run("mapper.py", text).splitlines()
        map_out += out
        print(f"   map task {i + 1}: blk_{b['id']} on {node}  {text.count(chr(10)):>8,} lines in  {len(out):>6,} records out")
    print(f"\n1. Lines cut in half by a block boundary: {cut_lines} (each was read by exactly one map task)")

    # shuffle: partition by key, then sort inside each partition
    parts = {r: [] for r in range(REDUCERS)}
    for rec in map_out:
        parts[partition(rec.split("\t")[0], REDUCERS)].append(rec)
    print(f"2. Shuffle: {len(map_out):,} records sorted and sent to {REDUCERS} reduce tasks "
          f"({', '.join(f'reducer {r + 1}: {len(v):,}' for r, v in parts.items())})")

    print("3. Reduce output (device, purchases, revenue):")
    for r in range(REDUCERS):
        if not parts[r]:
            print(f"      reducer {r + 1}:  (no keys were sent here)")
            continue
        for line in run("reducer.py", "\n".join(sorted(parts[r])) + "\n").splitlines():
            dev, n, rev = line.split("\t")
            print(f"      reducer {r + 1}:  {dev:<8} {int(n):>7,} purchases   S${float(rev):>14,.2f}")

    # check against a plain pandas answer
    import pandas as pd
    df = pd.read_csv("data/lesson06/clicks_1212.csv")
    p = df[df.event_type == "purchase"]
    print(f"\nCheck with pandas on one machine: {len(p):,} purchases, S${(p.price * p.quantity).sum():,.2f} total. "
          f"MapReduce total: {len(map_out):,} purchases.")
    print("\nOn a real cluster the same two files run as:\n"
          "   mapred streaming -input /logs/clicks_1212.csv -output /out/by_device \\\n"
          "     -mapper mapper.py -reducer reducer.py -file mapper.py -file reducer.py")


if __name__ == "__main__":
    main()
