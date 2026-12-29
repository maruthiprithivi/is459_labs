"""Step 2 · A DataNode dies (about 4 minutes)
Hardware fails all the time in a big cluster. Watch what replication buys you:
kill one DataNode, check the file, let the NameNode repair it, then try the
same failure with replication 1 (what a single-node install uses).

Run:  python labs/lesson06/step2_failure.py      (after step 1)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from labs.needs import need  # noqa: E402
from minihdfs import ROOT, MiniHDFS  # noqa: E402

PATH, LOG = "/logs/clicks_1212.csv", Path("data/lesson06/clicks_1212.csv")


def readable(fs, path):
    try:
        data = fs.cat(path)
        return f"yes, {data.count(b'\n') - 1:,} events read back intact"
    except IOError as e:
        return f"NO: {e}"


def main():
    need(ROOT / "namenode/fsimage.json", 6, 1)
    fs = MiniHDFS()
    if PATH not in fs.meta["files"]:
        raise SystemExit("The click log is not in the cluster any more. Run Week 6 step 1 again.")
    for d in fs.meta["datanodes"]:
        fs.revive(d)

    print("Replication 3 on 4 DataNodes. Now dn2 stops sending heartbeats...\n")
    fs.kill("dn2")
    r = fs.fsck()
    print(f"1. fsck: {r['status']}. Under-replicated blocks: {r['under_replicated']} of {r['blocks']}, missing: {r['missing']}")
    print(f"2. Can we still read the file?  {readable(fs, PATH)}")
    copied = fs.rereplicate()
    r = fs.fsck()
    print(f"3. The NameNode copies the affected blocks to the live DataNodes: {copied} new replicas. fsck: {r['status']}")

    print("\nNow a second file with replication 1, and the same failure...")
    fs.revive("dn2")
    fs.put(LOG, "/logs/clicks_rep1.csv", replication=1)
    fs.kill("dn2")
    r1 = MiniHDFS()
    info = r1.meta["files"]["/logs/clicks_rep1.csv"]
    lost = sum(1 for b in info["blocks"] if not [n for n in b["nodes"] if n in r1.live_nodes()])
    print(f"4. Replication 1: blocks lost with dn2 down: {lost} of {len(info['blocks'])}")
    print(f"   Can we still read it?  {readable(r1, '/logs/clicks_rep1.csv')}")

    r1.rm("/logs/clicks_rep1.csv")

    print("\nBack to the replication-3 file. What if a second DataNode (dn4) also dies?")
    r1.kill("dn4")
    r3 = MiniHDFS().fsck()
    print(f"5. Two of four DataNodes down: fsck {r3['status']}, missing blocks {r3['missing']}, "
          f"under-replicated {r3['under_replicated']}. Readable?  {readable(r1, PATH)}")
    for d in ("dn2", "dn4"):
        r1.revive(d)
    print("\n(dn2 and dn4 are back and the replication-1 copy is deleted, so step 3 starts clean.)")


if __name__ == "__main__":
    main()
