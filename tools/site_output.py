"""Runs every weekly step and saves the SHAPE of its output for the website: site/output/weekN-stepM.txt.

The output is real, but the values are replaced by blanks before anything is written, because most of
them answer a lab question and AGENTS.md keeps those answers out of this repository. The rule is
"blank first": every number goes, except the few kinds listed in KEEP. HIDE names the words that
would also give an answer away, and SHORTEN cuts repeated rows whose count is an answer.

Run it like the self-test (see AGENTS.md, "Without Docker"), from the repository root, with the
simulator running:

    SIM_URL=http://127.0.0.1:8000 python tools/site_output.py          (all steps, about 2 minutes)
    SIM_URL=http://127.0.0.1:8000 python tools/site_output.py 7        (one week)

Then read the changed files before you commit them: is there an answer left?
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site/output"
BLANK = "▒" * 5                       # one fixed width, so the gap does not show how long the value was

ARGS = {(1, 3): ["--seconds", "20", "--batch", "5"], (2, 1): ["--replay"], (3, 2): ["--mock"]}

# Numbers that are part of the text, not a result.
KEEP = re.compile(r"""
    ^\s*\d\.(?=\s)                                     # "1. " at the start of a line
  | [\w.\-]*[/=][\w./=\-]*                             # paths and key=value pairs
  | \b(?:dn|packer-|ful-|orders_|payments_rf)\d\b      # names of machines, consumers and topics
  | \b(?:map\ task|reducer|broker|partition|page|poll)\ \d+\b(?=:)
  | \b(?:first|top|last)\ \d+\b | \b\d+(?=\ (?:minutes|partitions\ each|DataNodes|seconds|consumers?\b))
  | \breplication\ \d | \b(?:16|128)\ MB(?=[,)]|\ \(real) | \bHTTP\ \d+ | \bstatus\ \d+
  | \b[A-Za-z_]+\d\w*\b(?<!P\d{3})
  | \b13\ December | \bday-7\b | \b[Rr]eplication-\d | \bBroker\ 1\b | \bbroker\ 1\ stops | \bstep\ 3\b | \bStep\ [12]\b(?=\s+Step|$)
  | \b\d+-min(?:ute)?\b | \b2\ columns | \b30\ calls | \b100\ a\ page | \b100,000x | \b0\.5% | US\$100\ basket
  | \bover\ 5\ min | \b300\ payments | ^\s+\d+\s+\d+s(?=\s) | \b0[23]:00\b | \bthe\ 429\ said | \bevery\ 2\ s
""", re.X)
DATE = r"\d{4}-\d\d-\d\d(?:[T ][\d:.]+)?(?:Z|\+\d\d:\d\d)?"
NUMBER = re.compile(rf"\s*(?<![\w.])(?:{DATE}|(?:US\$|S\$\s*)?\d(?:[\d,.:]*\d)?(?:ms|[%xMs])?)(?!\w)")

# Words that answer a question. Every group () in a pattern is blanked.
HIDE = {
    (1, 2): [r"^  \{(.*?)\}  ->"],
    (1, 4): [r"^\s+(P\d{3})\s", r"^(DuckDB on Parquet) was"],
    (1, 6): [r"^\s*([A-Z][\w ]+?)\s{2,}\d+\s+\d+\s+\d+$", r"^\s*([A-Z][\w ]*?)\s+\d+\s+\d+\s+\d+$"],
    (2, 1): [r"arrived as (.*)", r"^   (Prices are text.*)"],
    (2, 2): [r"(with no field names.*)", r"^   (\['time'.*)", r"arrive as (\w+), time as (.*)\.$", r"Rows are (.*)\.",
             r"status \d+: (.*)", r"candles; (.*)"],
    (2, 3): [r"arrived as (\w+), size as (\w+)", r"^   (ok .*)", r"the 429 said: (.*)", r"^   The real API has (.*)"],
    (2, 5): [r"Steadiest: ([\w-]+)", r"Most volatile: ([\w-]+)", r"every 15-minute window: (.*)\.", r"(\d\d Nov \d\d:\d\d)(?=   )"],
    (3, 1): [r"^      (\S.*?)\s+\d+$"],
    (3, 2): [r"\(has: (.*)\)", r"^      ([A-Z]\w+)\s+\d+ products"],
    (4, 2): [r"DRIFT in (\S+): new column\(s\) (.*)"],
    (4, 3): [r"Note: the day-7 (\w+)"],
    (4, 4): [r"^   ([A-Z][\w-]+)\s+S\$"],
    (5, 1): [r"\((lazy: .*)\)", r"\((action: .*?)\)"],
    (5, 2): [r"^      (\d\d:\d\d  \w+)", r"^      (\d\d:\d\d S.*)"],
    (5, 3): [r"Fastest here: (\w+)", r"by revenue: (\w+)"],
    (6, 1): [r"on (dn.*)", r"(blocks are 'up to'.*)", r"DataNode: (\{.*\})", r"(blk_\d+)"],
    (6, 2): [r"fsck: ([A-Z-]+)", r"fsck ([A-Z-]+)", r"read (?:the file|it)\?\s+(.*)", r"Readable\?\s+(.*)", r"^3\. (The NameNode .*?):"],
    (6, 3): [r"(blk_\d+ on dn\d)", r"reducer \d:\s+(\w+)\s"],
    (7, 1): [r"^   \((.*)\)$"],
    (7, 2): [r"partitions (.*)$", r"messages, (.*)$", r"\((everything.*)\)"],
    (7, 3): [r"owner (\S+)", r"broker (\d) -> broker (\d)", r"offline partitions (.*)", r"owns: (.*)", r"by ful-2: (.*)\."],
    (8, 1): [r"^2\. Longest stage: (.*)", r"^3\. Join Spark used: (.*)"],
    (8, 2): [r"^   (?:Join|Spilled to disk)\s+(\S+(?: MB)?)\s+(\S.*)$", r"Same answer\? (\w+)"],
    (8, 3): [r"Shuffled on the way:\s+(\S.*)"],
    (8, 4): [r"(#+)$"],
    (8, 7): [r"all three\? (\w+)"],
}
# (pattern, how many matching rows to keep): the rest become one "..." row.
SHORTEN = {
    (1, 3): [(r"events/s", 3), (r"^  wrote", 1)],
    (2, 2): [(r"^   \[1", 1)],
    (2, 4): [(r"^\s+\d+\s+\d+s", 2)],
    (3, 1): [(r"^      \S", 1)],
    (3, 2): [(r"documents with", 1), (r"products   S", 2)],
    (3, 3): [(r"part-0000", 1)],
    (4, 1): [(r"orders\.csv", 2)],
    (5, 1): [(r"^(?:InMemory|\s+\+-)", 0)],
    (5, 2): [(r" orders$", 2)],
    (6, 1): [(r"blk_", 1)],
    (6, 3): [(r"map task \d", 2), (r"^      reducer", 1)],
    (8, 2): [(r"^(?:==|Adaptive|\s*[+:]|\s+:?\s*\+-)", 0)],
    (8, 4): [(r"^\s+[\d,]+ rows", 2)],
}
# The result column of the polling table would let you count the answer.
HIDE[2, 4] = [r"s\s+\S+\s+\d+\s+(new trade|nothing new)$"]


def blank(match_text):
    """Same width where there is room, so right-aligned columns stay aligned."""
    lead = len(match_text) - len(match_text.lstrip())
    return " " * (lead if lead < 2 else max(1, len(match_text) - len(BLANK))) + BLANK


def blank_word(line, a, b, right):
    """Blank line[a:b] and keep the columns after it in place."""
    pad = b - a - len(BLANK)
    if right:
        return line[:a] + " " * max(0, pad) + BLANK + line[b:] if pad >= 0 else line[:a + pad] + BLANK + line[b:]
    rest = line[b:]
    if rest.startswith("  "):
        rest = " " * pad + rest if pad > 0 else rest[-pad:]
    return line[:a] + BLANK + rest


def mask(text, key):
    out, seen, cut = [], {}, set()
    for line in text.rstrip().splitlines():
        skip = False
        for i, (pat, n) in enumerate(SHORTEN.get(key, [])):
            if re.search(pat, line):
                seen[i] = seen.get(i, 0) + 1
                if seen[i] > n:
                    skip = True
                    if i not in cut:
                        cut.add(i)
                        out.append(" " * (len(line) - len(line.lstrip())) + "...")
        if skip:
            continue
        for pat in HIDE.get(key, []):
            m = re.search(pat, line)
            if m:
                for g in range(m.lastindex or 0, 0, -1):
                    if m.group(g):
                        line = blank_word(line, *m.span(g), right=key == (1, 6))
        kept = [m.span() for m in KEEP.finditer(line)]
        safe = lambda m: any(a <= m.end() - 1 < b for a, b in kept)
        line = NUMBER.sub(lambda m: m.group() if safe(m) else blank(m.group()), line)
        out.append(line)
    return "\n".join(out) + "\n"


def main():
    only = {int(a) for a in sys.argv[1:]}
    OUT.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"}
    with tempfile.TemporaryDirectory(prefix="is459-output-") as work:
        (Path(work) / "labs").symlink_to(ROOT / "labs")
        for f in sorted((ROOT / "labs").glob("lesson*/step*_*.py")):
            key = int(f.parent.name[6:]), int(re.match(r"step(\d+)", f.name).group(1))
            if only and key[0] not in only:
                continue
            r = subprocess.run([sys.executable, str(f.relative_to(ROOT)), *ARGS.get(key, [])], cwd=work, env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            if r.returncode:
                sys.exit(f"FAILED: {f}\n{r.stderr}")
            path = OUT / f"week{key[0]}-step{key[1]}.txt"
            path.write_text(mask(r.stdout, key), encoding="utf-8")
            print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
