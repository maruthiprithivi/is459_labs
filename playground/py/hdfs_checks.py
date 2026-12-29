"""HDFS exercise: starting state, checks and a snapshot of the cluster for the picture.

A 5.4 MB file and 1 MB blocks on purpose, not the lab's click log, so no lab answer appears here.
"""
from itertools import combinations
from pathlib import Path

from minihdfs import MB, ROOT, MiniHDFS

SIZE = int(5.4 * MB)
PATH = "/logs/clicks.csv"
_file = b""


def _click_log():
    global _file
    if not _file:
        rows = "".join(f"2026-12-12T00:{i // 60 % 60:02d}:{i % 60:02d},U{i:06d},view,P{i % 500:04d}\n"
                       for i in range(SIZE // 30))
        _file = rows.encode()[:SIZE]
    assert len(_file) == SIZE
    Path("clicks.csv").write_bytes(_file)


def prepare(step):
    _click_log()
    fs = MiniHDFS.format(datanodes=4, block_mb=1, replication=3)
    if step != "put":
        fs.mkdir("/logs")
    if step == "repair":
        fs.put("clicks.csv", PATH)
    return {"fs": fs}


def _file_info():
    return MiniHDFS().meta["files"].get(PATH)


def check_put(names):
    fs = MiniHDFS()
    if PATH not in fs.meta["files"]:
        found = ", ".join(f"`{f}`" for f in fs.meta["files"])
        return False, (f"The file is at {found}, not at `{PATH}`." if found else
                       f"The file is not in HDFS yet. Put `clicks.csv` at `{PATH}`.")
    return True, ("The file is in. The NameNode only wrote down the path and the block list. "
                  "The blocks themselves are on the DataNodes, shown in the picture.")


def check_blocks(names):
    try:
        blocks, stored = float(names["blocks"]), float(names["stored_mb"])
    except (KeyError, TypeError, ValueError):
        return False, "Set both `blocks` and `stored_mb` to a number."
    want = -(-SIZE // MB)
    if blocks != want:
        if blocks == SIZE // MB:
            return False, "5 blocks hold only 5 MB. Where does the last 0.4 MB go?"
        if blocks == want * 3:
            return False, "That counts every copy. `blocks` is how many pieces the file is cut into, before copying."
        return False, "`blocks` is not right yet. Each block holds up to 1 MB, and the file is 5.4 MB."
    want_mb = SIZE * 3 / MB
    if abs(stored - want_mb) > 0.11:
        if abs(stored - want * 3) < 0.01:
            return False, ("The number of blocks is right. For storage, you counted the last block as a full 1 MB, "
                           "but HDFS does not pad blocks. It takes only the space it needs.")
        if abs(stored - SIZE / MB) < 0.11:
            return False, "The number of blocks is right. For storage, remember that every block is kept 3 times."
        return False, "The number of blocks is right. `stored_mb` is not: it is the file size times the number of copies."
    fs = MiniHDFS()
    if PATH not in fs.meta["files"]:
        fs.put("clicks.csv", PATH)
    return True, ("Both are right, and the file has now been put into the cluster so you can check. "
                  "The last block is smaller than the rest, and no DataNode holds the same block twice.")


def check_repair(names):
    fs = MiniHDFS()
    if "dn3" in fs.live_nodes():
        return False, ("dn3 is running again. That fixes it only if the machine comes back. "
                       "Suppose its disk is gone: how can the other three DataNodes restore the missing copies?")
    if PATH not in fs.meta["files"]:
        return False, f"`{PATH}` is gone from HDFS. Repair the copies without removing the file."
    if _file_info()["replication"] != 3:
        return False, "The file no longer asks for 3 copies. Keep replication at 3 and restore the missing copies."
    r = fs.fsck()
    if r["status"] != "HEALTHY":
        return False, (f"`fsck` still reports {r['under_replicated']} of {r['blocks']} blocks with too few copies. "
                       "The file can be read, but the next failure is more dangerous. "
                       "Tell the NameNode to copy those blocks to other DataNodes.")
    return True, ("Healthy again without dn3. The live DataNodes copied the blocks between themselves. "
                  "A real NameNode starts this by itself when a DataNode's heartbeats stop.")


def check_survive(names):
    fs = MiniHDFS()
    info = _file_info()
    if not info:
        return False, f"Put `clicks.csv` at `{PATH}` first."
    if len(fs.live_nodes()) < 4:
        return False, "Leave all 4 DataNodes running. The check tries every pair of failures for you."
    bad = [pair for pair in combinations(fs.meta["datanodes"], 2)
           if any(set(b["nodes"]) <= set(pair) for b in info["blocks"])]
    if bad:
        a, b = bad[0]
        return False, (f"I tried all 6 pairs of failures, and {len(bad)} of them lose data. For example, with {a} and {b} "
                       "down, at least one block has no copy left. Change `replication`.")
    if info["replication"] > 3:
        return False, ("The file survives every pair of failures, but it uses more storage than it needs. "
                       "Can you do it with fewer copies?")
    return True, ("I tried all 6 pairs of failures, and the file could be read every time. "
                  "The price is storage: every extra copy costs the full size of the file again.")


CHECKS = {"put": check_put, "blocks": check_blocks, "repair": check_repair, "survive": check_survive}


def snapshot():
    fs = MiniHDFS()
    live = set(fs.live_nodes())
    order, sizes = {}, {}
    for info in fs.meta["files"].values():
        for b in info["blocks"]:
            order[b["id"]] = len(order) + 1
            sizes[b["id"]] = b["size"]
    nodes = []
    for d in fs.meta["datanodes"]:
        folder = ROOT / (d if d in live else f"{d}.down")
        ids = sorted(int(p.name[4:]) for p in folder.glob("blk_*"))
        nodes.append({"name": d, "up": d in live, "mb": round(sum(sizes.get(i, 0) for i in ids) / MB, 1),
                      "blocks": [{"n": order[i], "mb": round(sizes[i] / MB, 1)} for i in ids if i in order]})
    return {"kind": "hdfs", "nodes": nodes, "dirs": fs.meta["dirs"], "status": fs.fsck()["status"],
            "files": [{"path": p, "mb": round(i["size"] / MB, 1), "blocks": len(i["blocks"]),
                       "replication": i["replication"]} for p, i in fs.meta["files"].items()]}
