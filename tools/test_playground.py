"""Checks the browser exercises without a browser: python3 tools/test_playground.py

For every step, the starting code must not pass, the solution must pass, and common
wrong attempts must get the feedback written for them. Needs only Python 3.12+.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "playground/py"))
import runner  # noqa: E402

runner.setup(ROOT)

# exercise, step, (replace this in the starting code, with this), status, words the feedback must contain
ATTEMPTS = [
    ("kafka", "topic", ("=1, replication_factor=1", "=3, replication_factor=1"), "retry", "1 broker only"),
    ("kafka", "topic", ("replication_factor=1", "replication_factor=4"), "error", "only 3"),
    ("kafka", "topic", ("\"orders\", num", "\"order\", num"), "error", "unknown topic orders"),
    ("kafka", "keys", ("None", "event[\"type\"]"), "retry", "more than one partition"),
    ("kafka", "keys", ("None", "\"orders\""), "retry", "went to one partition"),
    ("kafka", "keys", ("None", "event"), "error", "A key must be text"),
    ("kafka", "keys", ("producer.flush()", ""), "retry", "No events reached"),
    ("kafka", "groups", ("group_id=\"evening\", client_id=\"packer-2\"", "group_id=\"morning\", client_id=\"packer-1\""),
     "retry", "only one packer"),
    ("kafka", "commit", ("first.close()", "first.close(); first.commit()"), "retry", "packed twice"),
    ("kafka", "commit", ("pack(batch)", "first.commit(); pack(batch)"), "pass", "committed before packing"),
    ("kafka", "commit", ("first.close()", "pass"), "retry", "still running"),
    ("kafka", "commit", ("pack(second", "print(second"), "retry", "never packed"),
    ("kafka", "replicas", ("factor=1", "factor=2"), "pass", "second failure"),
    ("kafka", "replicas", ("admin.stop_broker(3)", ""), "retry", "still up"),
    ("hdfs", "put", ("fs.put", "fs.mkdir(\"/log\"); fs.put"), "error", "does not make folders"),
    ("hdfs", "blocks", ("blocks = 0", "blocks = 5"), "retry", "last 0.4 MB"),
    ("hdfs", "blocks", ("blocks = 0", "blocks = 18"), "retry", "every copy"),
    ("hdfs", "blocks", ("0       # how many blocks", "6 #"), "retry", "`stored_mb` is not"),
    ("hdfs", "repair", ("print(fs.fsck())", "fs.revive(\"dn3\")"), "retry", "running again"),
    ("hdfs", "survive", ("replication=1", "replication=2"), "retry", "lose data"),
    ("hdfs", "survive", ("replication=1", "replication=4"), "retry", "fewer copies"),
    ("hdfs", "survive", ("replication=1", "replication=5"), "error", "only 4"),
]

failures = 0


def expect(label, result, status, words=""):
    global failures
    ok = result["status"] == status and words in result["message"] and result["cluster"]
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'}  {label}: {result['status']}")
    if not ok:
        print(f"      wanted {status} {words!r}, got: {result['message']}")


for name in ("kafka", "hdfs"):
    exercise = json.loads((ROOT / f"playground/exercises/{name}.json").read_text(encoding="utf-8"))
    for f in exercise["files"]:
        assert (ROOT / f).exists(), f"{name}.json lists a missing file: {f}"
    for step in exercise["steps"]:
        def go(code):
            return json.loads(runner.run(name, step["id"], code, json.dumps(step["errors"])))
        starter = "\n".join(step["starter"])
        expect(f"{name}/{step['id']} starting code", go(starter), "error" if step["id"] == "put" else "retry")
        expect(f"{name}/{step['id']} solution", go("\n".join(step["solution"])), "pass")
        for ex, sid, (old, new), status, words in ATTEMPTS:
            if (ex, sid) == (name, step["id"]):
                assert old in starter, f"{ex}/{sid}: starting code no longer contains {old!r}"
                expect(f"{ex}/{sid} attempt {new[:40]!r}", go(starter.replace(old, new)), status, words)

print(f"\n{failures} failed" if failures else "\nAll playground checks passed.")
sys.exit(bool(failures))
