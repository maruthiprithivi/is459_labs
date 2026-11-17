"""`hadoop fs`-style commands for the mini HDFS (see minihdfs.py).

  python labs/lesson06/hdfs.py format            # 4 DataNodes, 16 MB blocks, replication 3
  python labs/lesson06/hdfs.py -mkdir /logs
  python labs/lesson06/hdfs.py -put data/lesson06/clicks_1212.csv /logs/clicks_1212.csv
  python labs/lesson06/hdfs.py -ls /logs
  python labs/lesson06/hdfs.py -cat /logs/clicks_1212.csv      # first 5 lines
  python labs/lesson06/hdfs.py -get /logs/clicks_1212.csv data/lesson06/copy.csv
  python labs/lesson06/hdfs.py -rm /logs/clicks_1212.csv
  python labs/lesson06/hdfs.py fsck                # blocks, replicas, health
  python labs/lesson06/hdfs.py report              # bytes on each DataNode
  python labs/lesson06/hdfs.py kill dn2 | revive dn2

On real Hadoop the same commands are `hadoop fs -ls /`, `hadoop fs -put ...`,
`hdfs fsck / -files -blocks -locations` and `hdfs dfsadmin -report`.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from minihdfs import MB, MiniHDFS  # noqa: E402


def main(argv):
    if not argv:
        print(__doc__)
        return
    cmd, args = argv[0], argv[1:]
    if cmd == "format":
        MiniHDFS.format()
        print("Formatted: 4 DataNodes (dn1-dn4), block size 16 MB, replication 3")
        return
    fs = MiniHDFS()
    if cmd == "-mkdir":
        fs.mkdir(args[0])
    elif cmd == "-ls":
        for kind, path, size, rep in fs.ls(args[0] if args else "/"):
            print(f"{'d' if kind == 'dir' else '-'}  rep={rep}  {size:>12,}  {path}")
    elif cmd == "-put":
        rep = int(args[2]) if len(args) > 2 else None
        info = fs.put(args[0], args[1], rep)
        print(f"Wrote {args[1]}: {info['size'] / MB:.1f} MB in {len(info['blocks'])} blocks, replication {info['replication']}")
    elif cmd == "-cat":
        print("\n".join(fs.cat(args[0]).decode().splitlines()[:5]))
    elif cmd == "-get":
        Path(args[1]).write_bytes(fs.cat(args[0]))
        print(f"Copied to {args[1]}")
    elif cmd == "-rm":
        fs.rm(args[0])
        print(f"Deleted {args[0]}")
    elif cmd == "fsck":
        for path, info in fs.meta["files"].items():
            print(f"{path}  {info['size']:,} bytes, {len(info['blocks'])} blocks, replication {info['replication']}")
            live = set(fs.live_nodes())
            for b in info["blocks"]:
                where = ", ".join(n if n in live else f"{n}(DOWN)" for n in b["nodes"])
                print(f"   blk_{b['id']}  {b['size'] / MB:5.1f} MB  [{where}]")
        r = fs.fsck()
        print(f"\nStatus: {r['status']}  files={r['files']} blocks={r['blocks']} "
              f"under-replicated={r['under_replicated']} missing={r['missing']}")
    elif cmd == "report":
        live = fs.live_nodes()
        for d, b in fs.usage().items():
            print(f"   {d}  {'live' if d in live else 'DOWN'}  {b / MB:7.1f} MB")
    elif cmd == "kill":
        fs.kill(args[0])
        print(f"{args[0]} stopped sending heartbeats")
    elif cmd == "revive":
        fs.revive(args[0])
        print(f"{args[0]} is back")
    else:
        sys.exit(f"Unknown command {cmd}. Run with no arguments for help.")


if __name__ == "__main__":
    main(sys.argv[1:])
