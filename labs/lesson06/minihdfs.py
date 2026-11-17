"""A tiny HDFS you can see inside. Teaching model, not real Hadoop.

Real HDFS: one NameNode keeps the metadata (which file has which blocks, and
which DataNodes hold each block); DataNodes keep the blocks as plain files.
Here the "cluster" is a folder:

  data/lesson06/hdfs/namenode/fsimage.json          the NameNode's metadata
  data/lesson06/hdfs/dn1 ... dn4/blk_<id>            the blocks on each DataNode
  data/lesson06/hdfs/dn2.down                        a DataNode that has failed

Block size is 16 MB here (real HDFS: 128 MB) so a laptop-sized file still
splits into several blocks. Replication, placement, failure and re-replication
follow the HDFS rules described in the lecture.
"""
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path("data/lesson06/hdfs")
MB = 1024 * 1024


class MiniHDFS:
    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.meta_path = self.root / "namenode" / "fsimage.json"
        if not self.meta_path.exists():
            raise SystemExit("No cluster yet. Run: python labs/lesson06/hdfs.py format")
        self.meta = json.loads(self.meta_path.read_text())

    # ---- cluster setup -------------------------------------------------
    @staticmethod
    def format(datanodes=4, block_mb=16, replication=3, root=ROOT):
        root = Path(root)
        if root.exists():
            shutil.rmtree(root)
        (root / "namenode").mkdir(parents=True)
        for i in range(1, datanodes + 1):
            (root / f"dn{i}").mkdir()
        meta = {"block_size": block_mb * MB, "default_replication": replication,
                "datanodes": [f"dn{i}" for i in range(1, datanodes + 1)],
                "dirs": ["/"], "files": {}, "next_block": 1073741825}
        (root / "namenode" / "fsimage.json").write_text(json.dumps(meta, indent=1))
        return MiniHDFS(root)

    def save(self):
        self.meta_path.write_text(json.dumps(self.meta, indent=1))

    # ---- DataNode health (a "heartbeat" is simply: is the folder there?) ----
    def live_nodes(self):
        return [d for d in self.meta["datanodes"] if (self.root / d).is_dir()]

    def kill(self, node):
        (self.root / node).rename(self.root / f"{node}.down")

    def revive(self, node):
        down = self.root / f"{node}.down"
        if down.exists():
            down.rename(self.root / node)

    # ---- namespace -----------------------------------------------------
    def mkdir(self, path):
        if path not in self.meta["dirs"]:
            self.meta["dirs"].append(path)
            self.save()

    def ls(self, path="/"):
        path = path.rstrip("/") or "/"
        out = []
        for d in sorted(self.meta["dirs"]):
            if d != path and str(Path(d).parent) == path:
                out.append(("dir", d, 0, "-"))
        for f, info in sorted(self.meta["files"].items()):
            if str(Path(f).parent) == path:
                out.append(("file", f, info["size"], info["replication"]))
        return out

    def put(self, local, path, replication=None):
        rep = replication or self.meta["default_replication"]
        live = self.live_nodes()
        if rep > len(live):
            raise SystemExit(f"Replication {rep} needs {rep} live DataNodes; only {len(live)} are up.")
        if str(Path(path).parent) not in self.meta["dirs"]:
            raise SystemExit(f"No such directory: {Path(path).parent}")
        bs, blocks = self.meta["block_size"], []
        with open(local, "rb") as f:
            i = 0
            while chunk := f.read(bs):
                bid = self.meta["next_block"]
                self.meta["next_block"] += 1
                # placement: spread replicas over different DataNodes, rotating the start
                nodes = [live[(i + k) % len(live)] for k in range(rep)]
                for n in nodes:
                    (self.root / n / f"blk_{bid}").write_bytes(chunk)
                blocks.append({"id": bid, "size": len(chunk), "md5": hashlib.md5(chunk).hexdigest(), "nodes": nodes})
                i += 1
        self.meta["files"][path] = {"size": sum(b["size"] for b in blocks), "replication": rep, "blocks": blocks}
        self.save()
        return self.meta["files"][path]

    def rm(self, path):
        info = self.meta["files"].pop(path)
        for b in info["blocks"]:
            for n in b["nodes"]:
                p = self.root / n / f"blk_{b['id']}"
                if p.exists():
                    p.unlink()
        self.save()

    def read_block(self, block):
        """Read one block from the first live DataNode that has it, checking its checksum."""
        for n in block["nodes"]:
            p = self.root / n / f"blk_{block['id']}"
            if p.exists():
                data = p.read_bytes()
                if hashlib.md5(data).hexdigest() == block["md5"]:
                    return n, data
        return None, None

    def cat(self, path):
        out = bytearray()
        for b in self.meta["files"][path]["blocks"]:
            node, data = self.read_block(b)
            if data is None:
                raise IOError(f"Could not obtain block blk_{b['id']}: no live replica")
            out += data
        return bytes(out)

    # ---- health ----------------------------------------------------------
    def fsck(self):
        live = set(self.live_nodes())
        report = {"files": 0, "blocks": 0, "under_replicated": 0, "missing": 0}
        for info in self.meta["files"].values():
            report["files"] += 1
            for b in info["blocks"]:
                report["blocks"] += 1
                ok = [n for n in b["nodes"] if n in live]
                if not ok:
                    report["missing"] += 1
                elif len(ok) < info["replication"]:
                    report["under_replicated"] += 1
        report["status"] = "CORRUPT" if report["missing"] else ("HEALTHY" if not report["under_replicated"] else "UNDER-REPLICATED")
        return report

    def rereplicate(self):
        """What the NameNode does after a DataNode stops sending heartbeats."""
        live, copied = self.live_nodes(), 0
        for info in self.meta["files"].values():
            for b in info["blocks"]:
                ok = [n for n in b["nodes"] if n in live]
                if not ok:
                    continue
                src = self.root / ok[0] / f"blk_{b['id']}"
                spare = [n for n in live if n not in ok]
                while len(ok) < info["replication"] and spare:
                    tgt = spare.pop(0)
                    shutil.copyfile(src, self.root / tgt / f"blk_{b['id']}")
                    ok.append(tgt)
                    copied += 1
                b["nodes"] = ok
        self.save()
        return copied

    def usage(self):
        """Bytes stored on each DataNode, live or down."""
        out = {}
        for d in self.meta["datanodes"]:
            folder = self.root / d if (self.root / d).exists() else self.root / f"{d}.down"
            out[d] = sum(p.stat().st_size for p in folder.glob("blk_*"))
        return out
