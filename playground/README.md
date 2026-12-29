# Browser exercises

Two short exercises that run in a browser tab, with no Docker and nothing to install:

- **HDFS** (Week 6, 4 steps): blocks, a dead DataNode, and how many copies are enough
- **Kafka** (Week 7, 5 steps): partitions, keys, consumer groups, a crash, and a stopped broker

They are practice before the weekly labs, not a replacement. The data is different on purpose, so nothing here answers a lab question.

## Open them

From the top folder of this repository, start a small web server, then open <http://localhost:8123/playground/>. Opening the files directly does not work, because browsers block it.

| macOS | Windows |
| --- | --- |
| `python3 -m http.server 8123 --bind 127.0.0.1` | `py -m http.server 8123 --bind 127.0.0.1` |

## How it works

[Pyodide](https://pyodide.org) is Python compiled for the browser. The page downloads it from cdn.jsdelivr.net (about 6 MB, then cached) and runs it in a worker, so a loop that never ends can be stopped after 10 seconds.

The page loads the lab's own files, unchanged: `sim/kafka.py`, `labs/lesson07/minikafka.py` and `labs/lesson06/minihdfs.py`. HDFS needs nothing else. The Kafka model is normally a web service, so `py/shims.py` stands in for the small parts of FastAPI, pydantic and requests that those files use.

| File | What it holds |
| --- | --- |
| `exercises/*.json` | The text, starting code, hint and solution of each step |
| `py/*_checks.py` | The starting cluster and the check for each step, with the feedback for common mistakes |
| `py/runner.py` | Runs a student's code and reports what happened |
| `playground.js`, `worker.js` | The page, and Python in the background |
| `ds/` | Unmodified files from the IS459 design system. Remove them once the website carries its own copy |

Every run starts from a clean cluster, so steps can be done in any order.

## Change a step

Edit its JSON and its check, then run `python3 tools/test_playground.py`. For every step it confirms that the starting code does not pass, the solution does, and common wrong answers get the right explanation.
