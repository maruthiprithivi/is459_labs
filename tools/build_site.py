"""Builds the student website into _site/ from the Markdown in this repository.

    pip install -r site/requirements.txt
    python3 tools/build_site.py
    python3 -m http.server -d _site 8080        then open http://localhost:8080

Nothing is written twice: lab pages come from each labs/lessonNN/README.md and the step scripts'
docstrings, the guides from docs/, the sample output from site/output/ (tools/site_output.py) and the
diagrams from site/diagrams/ (tools/site_diagrams.mjs). A new labs/lessonNN/ gets a page by itself.
The look is the IS459 design system, unmodified, in site/design/. Additions to it are in site/site.css.

The build stops if a link is broken, a step has no sample output, a diagram is out of date or a page
breaks one of the site's rules (see check()).
"""
import hashlib
import html
import json
import re
import shutil
import sys
from pathlib import Path

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
SITE, OUT = ROOT / "site", ROOT / "_site"
REPO = "https://github.com/maruthiprithivi/is459_labs"
MD = MarkdownIt("commonmark", {"html": True}).enable("table")
ICONS = json.loads((SITE / "design/icons/icons.json").read_text(encoding="utf-8"))["icons"]
esc = html.escape

PAGES = {"docs/SETUP.md": "setup.html", "docs/TROUBLESHOOTING.md": "fix.html", "docs/LEARNING-PATH.md": "learning-path.html",
         "projects/README.md": "projects.html", "README.md": "index.html"}
# (file, section heading) that a page needs and the Markdown must keep
QUESTIONS = "Lab questions"

# Short names for the cells of the course log. A new week falls back to its full title.
SHORT = {2: "Collect data from a real API", 3: "Queues and a landing zone", 4: "Data lake to star schema", 7: "Kafka groups and failures"}
# The browser exercises live in playground/ and are linked only when that folder exists.
EXERCISES = {6: ("hdfs.html", "Stop a DataNode in your browser"), 7: ("kafka.html", "Run a small Kafka in your browser")}
EXERCISE_FILES = ["sim/kafka.py", "labs/lesson06/minihdfs.py", "labs/lesson07/minikafka.py"]


# Lines in the READMEs and docstrings that give away a lab question, and what the website says instead.
WITHHOLD = {int(n): rules for n, rules in json.loads((ROOT / "site/withhold.json").read_text(encoding="utf-8")).items()}


def withhold(n, text):
    for pattern, new in WITHHOLD.get(n, []):
        text = re.sub(pattern, lambda _: new, text)
    return text


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def slug(heading):
    """GitHub's heading anchor, as in tools/check_links.py."""
    h = re.sub(r"[`*_]", "", heading.strip().lower())
    return re.sub(r"[^\w\- ]", "", h).replace(" ", "-")


def icon(name):
    inner = ICONS[name]["inner"].replace("TINT", "var(--pale)").replace("INK", "var(--ink)")
    return f'<svg viewBox="0 0 48 48" aria-hidden="true">{inner}</svg>'


# ---- macOS and Windows -------------------------------------------------------------------------

def to_win(cmd):
    return cmd.replace("./lab.sh", ".\\lab.ps1").replace("bash lab.sh", ".\\lab.ps1")


def both(mac, win, tag="code"):
    if mac == win:
        return f"<{tag}>{esc(mac)}</{tag}>"
    return f'<{tag} class="only-mac">{esc(mac)}</{tag}><{tag} class="only-win">{esc(win)}</{tag}>'


def launcher(cmd):
    """The long docker command for a step is the same as the launcher's short one."""
    return re.sub(r"docker compose exec lab python labs/lesson0?(\d+)/step(\d+)_\w+\.py", r"./lab.sh step \1 \2", cmd)


def strip(cell):
    return cell.strip().strip("`")


def merge_os_tables(text):
    """A table with a macOS and a Windows column becomes one command column that follows the switch."""
    def table(m):
        rows = [[c.strip() for c in re.split(r"(?<!\\)\|", r.strip().strip("|"))] for r in m.group().strip().splitlines()]
        mac = next((i for i, c in enumerate(rows[0]) if "macOS" in c), None)
        win = next((i for i, c in enumerate(rows[0]) if "Windows" in c), None)
        if mac is None or win is None:
            return m.group()
        if len(rows[0]) == 2:
            return "\n" + "\n".join(f"```os\n{strip(r[mac])}\n===\n{strip(r[win])}\n```" for r in rows[2:]) + "\n"
        out = []
        for i, r in enumerate(rows):
            cell = "Command" if i == 0 else "---" if i == 1 else f"\ue000{strip(r[mac])}\ue001{strip(r[win])}\ue002"
            out.append("| " + " | ".join(cell if j == mac else c for j, c in enumerate(r) if j != win) + " |")
        return "\n".join(out) + "\n"
    return re.sub(r"(?:^\|.*\|[ ]*\n?){2,}", table, text, flags=re.M)


def os_marks(text):
    """`./lab.sh x` (Windows: `.\\lab.ps1 x`) and a lone `./lab.sh x` both follow the switch."""
    text = re.sub(r"`docker compose exec lab python labs/lesson[^`\n]*`", lambda m: launcher(m[0]), text)
    text = re.sub(r"`(\./lab\.sh[^`]*)` \(Windows: `(\.\\lab\.ps1[^`]*)`\)", "\ue000\\1\ue001\\2\ue002", text)
    return re.sub(r"`(\./lab\.sh [^`]*)`", lambda m: f"\ue000{m[1]}\ue001{to_win(m[1])}\ue002", text)


def command(mac, win=None, note=""):
    win = to_win(mac) if win is None else win
    return (f'<div class="term-box"><div class="cmd">{both(mac, win)}<button class="btn copy">Copy</button></div>{note}</div>')


def fence(token):
    code, lang = token.content.rstrip("\n"), token.info.strip()
    if lang == "mermaid":
        return ""
    if lang == "os":
        mac, win = code.split("\n===\n")
        return command(mac, win)
    if lang == "text":
        code = re.sub(r"[ ]*\(Windows:[^)\n]*\)", "", code)
        return f'<pre class="plain" tabindex="0">{both(code, to_win(code), "span")}</pre>' if "lab.sh" in code else f'<pre class="plain" tabindex="0">{esc(code)}</pre>'
    lines = [launcher(x) for x in re.sub(r"[ ]*\\\n[ ]*", " ", code).split("\n")]    # one line per command
    lines = [re.sub(r"\s+# Windows:.*", "", x) for x in lines]
    if lang == "ini" or any(x.startswith("#") for x in lines):
        return f'<pre class="plain" tabindex="0">{esc(code)}</pre>'
    return "".join(command(x) for x in lines if x.strip())


# ---- Markdown to HTML --------------------------------------------------------------------------

def link(href, src, depth):
    """A link between Markdown files becomes a link between pages, or to GitHub if there is no page."""
    if re.match(r"(https?:|mailto:)", href):
        return href
    path, _, anchor = href.partition("#")
    if not path:
        return href
    target = (ROOT / src).parent.joinpath(path).resolve().relative_to(ROOT).as_posix()
    page = PAGES.get(target)
    lab = re.fullmatch(r"labs/lesson(\d+)(?:/README\.md)?", target)
    if lab:
        page = f"labs/week-{int(lab[1])}.html"
    if page:
        return "../" * depth + page + (f"#{anchor}" if anchor else "")
    kind = "tree" if (ROOT / target).is_dir() else "blob"
    return f"{REPO}/{kind}/main/{target}" + (f"#{anchor}" if anchor else "")


NAMES = {"TROUBLESHOOTING.md": "Fix a problem", "LEARNING-PATH.md": "The learning path", "SETUP.md": "Set up your laptop"}


def autolink(page):
    """Bare addresses become links, except inside code and existing links."""
    parts = re.split(r"(<a .*?</a>|<code.*?</code>|<pre.*?</pre>|<[^>]+>)", page, flags=re.S)
    return "".join(x if x.startswith("<") else re.sub(r"https?://[^\s<)]*[^\s<).,]", lambda m: f'<a href="{m[0]}">{m[0]}</a>', x) for x in parts)


def finish(page, src, depth):
    page = re.sub(r"\ue000(.*?)\ue001(.*?)\ue002", lambda m: both(html.unescape(m[1]), html.unescape(m[2])), page, flags=re.S)
    page = re.sub(r'<a href="([^"]*)"', lambda m: f'<a href="{esc(link(html.unescape(m[1]), src, depth))}"', page)

    page = re.sub(r">([A-Z-]+\.md)</a>", lambda m: f">{NAMES.get(m[1], m[1])}</a>", autolink(page))

    def table(m):
        heads = [re.sub("<.*?>", "", h) for h in re.findall(r"<th[^>]*>(.*?)</th>", m[0], re.S)]
        n = iter(range(10 ** 6))

        def cell(_):
            label = heads[next(n) % len(heads)]
            return f'<td data-l="{label}">' if label else '<td class="wide">'
        return re.sub(r"<td[^>]*>", cell, m[0]).replace("<table>", '<table class="tabl stack">')
    return re.sub(r"<table>.*?</table>", table, page, flags=re.S)


def md(text, src, depth=0):
    text = os_marks(merge_os_tables(re.sub(r"<!--.*?-->", "", text, flags=re.S)))
    tokens = MD.parse(text)
    for i, t in enumerate(tokens):
        if t.type == "fence":
            t.type, t.content = "html_block", fence(t) + "\n"
        elif t.type == "heading_open":
            t.attrSet("id", slug(tokens[i + 1].content))
        elif t.type == "inline":
            for c in t.children or []:
                if c.type == "code_inline":
                    c.content = launcher(c.content)
    return finish(MD.renderer.render(tokens, MD.options, {}), src, depth)


def inline(text, src, depth):
    return re.sub(r"^<p>|</p>\s*$", "", md(text, src, depth).strip())


def sections(text):
    """{heading: body} for the ## headings; the text before the first one is under ''."""
    parts = re.split(r"^## (.+)$", text, flags=re.M)
    return {"": parts[0], **{parts[i].strip(): parts[i + 1].strip() for i in range(1, len(parts), 2)}}


# ---- Diagrams ----------------------------------------------------------------------------------

def svg(name, src):
    path = SITE / f"diagrams/{name}.svg"
    source = re.search(r"```mermaid\n(.*?)\n```", src, re.S)[1]
    drawing = path.read_text(encoding="utf-8") if path.exists() else ""
    if f'data-source="{hashlib.sha256(source.encode()).hexdigest()[:12]}"' not in drawing:
        sys.exit(f"{path.relative_to(ROOT)} is missing or older than its diagram. Run tools/site_diagrams.mjs (its first lines say how).")
    return drawing.strip()


def graph(src):
    """The nodes and arrows of a Mermaid flowchart: ({id: label}, [(from, label, to)])."""
    source = re.search(r"```mermaid\n(.*?)\n```", src, re.S)[1]
    names, edges = {}, []
    shape = r'(\w+)(?:\[\[|\[\(|\(\[|\[|\()"(.*?)"(?:\]\]|\)\]|\]\)|\]|\))'
    for line in source.splitlines()[1:]:
        for m in re.finditer(shape, line):
            names[m[1]] = m[2]
        line = re.sub(shape, r"\1", line).strip()
        if line.startswith("subgraph") or not re.search(r"--|-\.", line):
            continue
        bits = re.split(r'\s*(?:--\s*"(.*?)"\s*-->|--\s*(\w+)\s*-->|-\.\s*"(.*?)"\s*\.->|-\.->|-->|---)\s*', line)
        ends, labels = bits[0::4], [a or b or c or "" for a, b, c in zip(bits[1::4], bits[2::4], bits[3::4])]
        for a, label, b in zip(ends, labels, ends[1:]):
            edges += [(x.strip(), label, y.strip()) for x in a.split("&") for y in b.split("&")]
    return names, edges


def label(text):
    first, *rest = re.split(r"<br/?>", text)
    first = re.sub(r"^\d+ · ", "", first)
    return f"<b>{esc(html.unescape(first))}</b>" + (f"<span>{esc(html.unescape(' '.join(rest)))}</span>" if rest else "")


def flow(src, steps):
    """What each step reads and what it calls or makes, as rows that also work on a phone."""
    names, edges = graph(src)
    rows = []
    for n in steps:
        me = f"s{n}"
        if me not in names:
            continue
        takes = [names[a] for a, _, b in edges if b == me and a in names]
        gives = [(names[b], how) for a, how, b in edges if a == me and b in names]
        col = lambda title, items: f"<div><small>{title}</small>" + "".join(f'<p class="thing">{i}</p>' for i in items) + "</div>" if items else "<div></div>"
        rows.append(f'<li>{col("Reads", [label(t) for t in takes])}<div class="does"><small>Step {n}</small><p>{label(names[me])}</p></div>'
                    + col("Calls or makes", [label(t) + (f"<em>{esc(how)}</em>" if how else "") for t, how in gives]).replace("<br/>", " ").replace("&lt;br/&gt;", " ") + "</li>")
    return f'<ol class="flowrows">{"".join(rows)}</ol>'


# ---- Page shell --------------------------------------------------------------------------------

MARK = ('<svg viewBox="0 0 32 32" aria-hidden="true" fill="currentColor"><rect x="1" y="3" width="8" height="7" rx="1.6"/><rect x="11" y="3" width="8" height="7" rx="1.6"/>'
        '<rect x="1" y="12.5" width="8" height="7" rx="1.6"/><rect x="11" y="12.5" width="8" height="7" rx="1.6"/><rect x="21" y="12.5" width="8" height="7" rx="1.6"/>'
        '<rect x="1" y="22" width="8" height="7" rx="1.6"/><path d="M21.6 24.8V23.8a1.2 1.2 0 0 1 1.2-1.2H24M26 22.6h1.2a1.2 1.2 0 0 1 1.2 1.2v1M28.4 26.2v1a1.2 1.2 0 0 1-1.2 1.2H26M24 28.4h-1.2a1.2 1.2 0 0 1-1.2-1.2v-1" fill="none" stroke="currentColor" stroke-width="1.2"/></svg>')
NAV = [("Labs", "index.html#labs", "labs"), ("Learning path", "learning-path.html", "path"), ("Concepts", "concepts/partitions-and-keys.html", "concepts"),
       ("Case studies", "cases/flash-sale.html", "cases"), ("Set up", "setup.html", "setup"), ("Fix a problem", "fix.html", "fix")]
SWITCH = ('<div class="seg" role="group" aria-label="Your laptop"><button data-set-os="mac" aria-pressed="false">macOS</button>'
          '<button data-set-os="win" aria-pressed="false">Windows</button></div>')
# Runs before the page paints, so the right commands show from the start. Without JavaScript both show.
EARLY = ("<script>(function(){var o;try{o=JSON.parse(localStorage.getItem('is459-os'))}catch(e){}"
         "document.documentElement.dataset.os=o==='mac'||o==='win'?o:/Win/.test(navigator.userAgent)?'win':'mac'})()</script>")


def write(path, title, body, here="", scripts=(), home=False, about=""):
    up = "../" * path.count("/")
    nav = "".join(f'<a href="{up}{href}"{" aria-current=page" if key == here else ""}>{name}</a>' for name, href, key in NAV)
    js = "".join(f'<script src="{up}site/js/{s}.js"></script>' for s in ("site", *scripts))
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{esc(title)}</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{esc(about or title)}">
<link rel="icon" href="{up}site/design/logo/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{up}site/design/fonts/fonts.css"><link rel="stylesheet" href="{up}site/design/tokens/tokens.css">
<link rel="stylesheet" href="{up}site/design/web/is459.css"><link rel="stylesheet" href="{up}site/site.css">{EARLY}</head>
<body{' class="at-home"' if home else ''}><a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap"><a class="brand" href="{up}index.html" aria-label="IS459, home">{MARK}IS459</a><nav aria-label="Main">{nav}</nav></div></header>
<main id="main">
{body}
</main>
<footer class="night"><div class="wrap"><div><p class="brand">IS459, the companion site</p><p class="small">An independent, personal site by Maruthi Prithivirajan, made for his students. It is not an official page of any university.</p></div>
<nav aria-label="More"><a href="{up}projects.html">Projects</a><a href="{REPO}">Labs on GitHub</a></nav></div></footer>
{js}</body></html>
"""
    dest = OUT / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(page, encoding="utf-8")


def opening(crumb, title, lead):
    return f'<div class="wrap open"><p class="crumb muted">{crumb}</p><h1>{title}</h1><div class="lead muted">{lead}</div>'


# ---- Lab pages ---------------------------------------------------------------------------------

def weeks():
    """What the pages need to know about each week, from its README and its scripts."""
    stories = {int(m[1]): (m[2], m[3]) for m in re.finditer(r"^\| (\d+) \| \[(.+?)\]\(labs/lesson\d+/README\.md\) \| (.+?) \|$", read("README.md"), re.M)}
    out = []
    for folder in sorted((ROOT / "labs").glob("lesson*")):
        n, src = int(folder.name[6:]), f"labs/{folder.name}/README.md"
        text = read(src)
        title = stories[n][0] if n in stories else re.match(r"# .*?: (.+)", text)[1]
        secs = sections(text)
        path = next(v for k, v in secs.items() if k.startswith("The in-class path"))
        rows = {int(m[1]): (m[2], m[3]) for m in re.finditer(r"^\| (\d+) · (.+?) \| `.+?` \| (\d+) \|", path, re.M)}
        steps = {}
        for f in sorted(folder.glob("step*_*.py")):
            steps[int(re.match(r"step(\d+)", f.name)[1])] = f
        text, path = withhold(n, text), withhold(n, path)
        secs = {k: withhold(n, v) for k, v in secs.items()}
        out.append(dict(n=n, src=src, text=text, title=title, story=stories.get(n, ("", ""))[1], secs=secs, path=path, rows=rows, steps=steps,
                        need=[s for s in steps if s in rows]))
    return out


def codes(text):
    """Escape a docstring's text, setting file names and column names as code and a leading term in bold."""
    text = re.sub(r"^(\S.*?)\s{2,}(?=\S)", "\ue003\\1\ue004: ", text)
    text = re.sub(r"(?<![\w/`])(?:[\w./-]+\.(?:py|jsonl?|csv|parquet)|\w+_\w+)\b", lambda m: f"<code>{m[0]}</code>", esc(text, quote=False))
    return text.replace("\ue003", "<b>").replace("\ue004", "</b>")


def docstring(f, n):
    """(title, paragraphs as HTML) from the script itself."""
    doc = re.match(r'\s*"""(.*?)"""', f.read_text(encoding="utf-8"), re.S)[1].replace("\\\\", "\\")
    first, _, rest = withhold(n, doc).partition("\n")
    title = re.sub(r"^Step \d+ · |\s*\(about .*?\)", "", first)
    out = []
    for block in re.split(r"\n\s*\n", rest.strip("\n")):
        if re.match(r"\s*(Run:|Start )", block):
            continue
        lines = [x for x in block.split("\n") if not re.match(r"Run:", x)]
        text, drawn = [], []
        for x in lines:
            (drawn if x.startswith("  ") else text).append(x)
        if text:
            out.append("<p>" + codes(" ".join(text)) + "</p>")
        if drawn and "\\" in "".join(drawn):
            out.append(f'<pre class="plain" tabindex="0">{esc(chr(10).join(drawn))}</pre>')
        elif drawn:                                         # a list: one item per line, wrapped lines joined
            depth = min(len(x) - len(x.lstrip()) for x in drawn)
            items = []
            for x in drawn:
                if len(x) - len(x.lstrip()) == depth or not items:
                    items.append(x.strip())
                else:
                    items[-1] += " " + x.strip()
            out.append('<ul class="b">' + "".join(f"<li>{codes(re.sub(r'^(?:[-]|[0-9]+[.])[ ]+', '', i))}</li>" for i in items) + "</ul>")
    return title, "".join(out)


def output(n, s):
    path = SITE / f"output/week{n}-step{s}.txt"
    if not path.exists():
        sys.exit(f"No sample output for week {n} step {s}. Run: python tools/site_output.py {n}")
    shown = re.sub("▒+", '<u aria-label="your value">00000</u>', esc(path.read_text(encoding="utf-8").strip("\n")))
    return f'<pre tabindex="0" role="region" aria-label="Shape of the output, values blanked">{shown}</pre>'


def step(w, s):
    title, about = docstring(w["steps"][s], w["n"])
    named = next((v for k, v in w["secs"].items() if k.startswith(f"Step {s} ·")), None)
    mac = f"./lab.sh step {w['n']} {s}"
    if s in w["rows"]:
        title = w["rows"][s][0]
    if named is not None:                                   # the README explains this step itself
        if s not in w["rows"]:
            title = re.sub(r"^Step \d+ · ", "", next(k for k in w["secs"] if k.startswith(f"Step {s} ·")))
        first = re.search(r"```bash\ndocker compose exec lab python (.+?)\n```\n?", named)
        extra = re.search(r"\.py( .+)", first[1])
        mac += extra[1] if extra else ""
        named = named.replace(first[0], "", 1)
        think = re.search(r"\*\*Question \d+\.\*\* (.+)", named)
        about = md(re.sub(r"\*\*Question \d+\.\*\* .+", "", named), w["src"], 1)
        if think:
            about += f'<div class="note">{icon("lightbulb")}<p>{inline(think[1], w["src"], 1)}</p></div>'
    when = f"Step {s}, about {w['rows'][s][1]} minutes" if s in w["rows"] else f"Step {s}, homework"
    foot = "Shape only. Your own values go in the gaps."
    if (w["n"], s) == (2, 1):
        foot += " Recorded with --replay: yours is live, unless the API can’t be reached."
    if (w["n"], s) == (3, 2):
        foot += " Recorded with --mock. With MongoDB running, the first line says you are connected."
    return (f'<section class="step" id="step-{s}"><div><h2>{inline(title, w["src"], 1)}</h2><div class="about">{about}</div><p class="muted">{when}</p>'
            f'<button class="btn" data-step="{w["n"]}-{s}">Mark as finished</button></div>'
            + command(mac, note=output(w["n"], s) + f"<p>{foot}</p>") + "</section>")


def fixes(w):
    table = re.findall(rf"^\| {w['n']} \| (.+?) \| (.+?) \|$", sections(read("docs/TROUBLESHOOTING.md"))["Week-specific"], re.M)
    src = "docs/TROUBLESHOOTING.md"
    own = "".join(f"<details><summary>{inline(a, src, 1)}</summary><p>{inline(b, src, 1)}</p></details>" for a, b in table)
    return ('<details open><summary>I don’t know what’s wrong</summary><p>Run the doctor. It checks Docker, memory, ports and the simulator. '
            f'Read it from the top and fix the first problem you see.</p>{command("./lab.sh doctor")}</details>{own}'
            '<p class="after"><a href="../fix.html">Search all the fixes</a></p>')


def lab_page(w, everyone, play):
    n, src, secs = w["n"], w["src"], w["secs"]
    intro = re.sub(r"^# .+\n", "", secs[""]).strip()
    story = re.search(r"\*\*Use case\.\*\* (.+)", intro)[1]
    rest = intro.replace(re.search(r".*\*\*Use case\.\*\* .+", intro)[0], "")
    time = re.search(r"\*\*Time:\*\* .*", rest)
    rest = rest.replace(time[0], "").strip()
    need = re.search(r"\*\*You need:\*\* (.+)", time[0])[1]
    same = {2: ("Everyone’s numbers match", "Except step 1, which is live"), 5: ("Same data for everyone", "Timings depend on your laptop")}.get(
        n, ("Everyone’s numbers match", "The data comes from a fixed seed"))
    mins = sum(int(m) for _, m in w["rows"].values())
    body = [opening(f'<a href="../index.html#labs">Labs</a>, week {n}', esc(w["title"]), inline(story, src, 1)),
            f'<div class="facts"><div><b>30 minutes in class</b>{len(w["need"])} steps, about {mins} minutes, then discussion</div>'
            f'<div><b>No cloud account</b>Docker on your laptop</div><div><b>{same[0]}</b>{same[1]}</div></div></div>',
            f'<div class="tint"><div class="wrap bar">{SWITCH}<div class="prog" data-prog="{n}" data-all="{json.dumps(w["need"])}" role="status"></div></div></div>']

    rows = re.findall(r"^\| \*\*(.+?)\*\* \| (.+?) \|$", secs.get("How this week connects", ""), re.M)
    links = "".join(f"<div><dt>{k}</dt><dd>" + "".join(f"<p>{inline(x, src, 1)}</p>" for x in v.split("<br>")) + "</dd></div>" for k, v in rows)
    start = "./lab.sh start 3" if n == 3 else "./lab.sh start"
    rest = rest.replace("docker compose --profile week03 pull\ndocker compose --profile week03 up -d", "./lab.sh start 3")
    need = need.replace("(see the main README)", "([first time? set it up](../../docs/SETUP.md))")
    if "For MongoDB" in need:
        need = "the lab container running. The command below also starts MongoDB, a separate download of about 300 MB, so run it once before class."
        rest = re.sub(r"```bash.*?```", "", rest, flags=re.S).strip()
    body.append(f'<div class="wrap two before"><section><h2 class="h-small">Before you start</h2><p>You need {inline(need, src, 1)}</p>'
                f'{command(start)}{md(rest, src, 1)}</section>'
                f'<section><h2 class="h-small">How this week connects</h2><dl class="links">{links}</dl><p><a href="../learning-path.html">See the whole learning path</a></p></section></div>')

    body.append('<div class="wrap">' + "".join(step(w, s) for s in w["steps"]) + "</div>")

    more = re.sub(r"(?:^\|.*\|\n?)+|^(?:Keep|Steps 2 and 3|The step-by-step).*$", "", w["path"], flags=re.M).strip()
    if more:
        body.append(f'<div class="tint band-s"><div class="wrap prose"><h2 class="h-small">Look inside</h2>{md(more, src, 1)}</div></div>')
    if play and n in EXERCISES and (ROOT / "playground" / EXERCISES[n][0]).exists():
        page, name = EXERCISES[n]
        body.append(f'<section class="field band-s"><div class="wrap head"><div><h2>{name}</h2><p class="lead">The same rules as the lab, with nothing to install. A way in if Docker isn’t ready yet.</p></div>'
                    f'<a class="btn main" href="../playground/{page}">Open the exercise</a></div></section>')

    qs = re.findall(r"^\d+\. (.+)$", secs[next(k for k in secs if k.startswith(QUESTIONS))], re.M)
    asked = "".join(f'<li><label for="q{i}">{inline(q, src, 1)}</label><textarea id="q{i}" data-note="{n}-{i}" rows="3" placeholder="Your answer, in two or three sentences"></textarea></li>'
                    for i, q in enumerate(qs, 1))
    body.append('<section class="wrap qs" id="questions"><div class="head"><h2>Discuss from your own output</h2><p class="muted">Bring your numbers to class. What you type here stays in this browser: nobody else can see it.</p></div>'
                f'<ol>{asked}</ol><button class="btn" data-copy-notes>Copy my answers</button></section>')

    wide = withhold(n, svg(f"week{n}", read(src)))
    connect = re.search(r"\*\*Connect the weeks \(optional\)\.\*\* (.+)", secs.get("How this week connects", ""))
    further = md(secs.get("Going further", ""), src, 1).replace("<ul>", '<ul class="b">')
    body.append(f'<section class="tint band"><div class="wrap"><div class="head"><h2>How the lab fits together</h2><p class="muted">What each step reads, and what it calls or makes.</p></div>{flow(w["text"], w["steps"])}'
                f'<details class="whole"><summary>See it as one diagram</summary><div class="scroll" tabindex="0" role="region" aria-label="Diagram of the week {n} lab">{wide}</div></details></div></section>')
    body.append(f'<div class="wrap two after-lab"><section><h2 class="h-small">If something goes wrong</h2>{fixes(w)}</section>'
                f'<section class="prose"><h2 class="h-small">Going further</h2>{further}'
                + (f'<h3>Connect the weeks</h3><p>{inline(connect[1], src, 1)}</p>' if connect else "")
                + f'<p><a href="{REPO}/tree/main/labs/lesson{n:02d}">Read the code for this lab</a></p></section></div>')
    near = {x["n"]: x for x in everyone}
    nav = "".join(f'<a class="btn" href="week-{k}.html">Week {k}: {esc(near[k]["title"])}</a>' for k in (n - 1, n + 1) if k in near)
    body.append(f'<nav class="wrap row nextprev" aria-label="Other weeks">{nav}</nav>')
    write(f"labs/week-{n}.html", f"Week {n}: {w['title']} | IS459", "\n".join(body), "labs", about=w["story"] or story)


# ---- Guides ------------------------------------------------------------------------------------

def guide(path, src, crumb, title, lead, text, here, between="", toc=None):
    names = toc or [h for h in re.findall(r"^## (.+)$", text, re.M)]
    contents = "".join(f'<a href="#{slug(h)}">{esc(re.sub("`", "", h))}</a>' for h in names)
    body = md(text, src).replace("<ul>", '<ul class="b">')
    write(path, f"{title} | IS459", f'{opening(crumb, title, lead)}</div><div class="tint"><div class="wrap bar">{SWITCH}</div></div>{between}'
          f'<div class="wrap doc guide"><nav class="toc" aria-label="On this page">{contents}</nav><article class="prose">{body}</article></div>', here, about=re.sub("<.*?>", "", lead))


def setup_page():
    src = "docs/SETUP.md"
    text = re.sub(r"^# .+\n|^- \[.*\]\(#.*\)\n", "", read(src), flags=re.M)
    lead, _, text = text.strip().partition("\n## ")
    parts = sections("## " + text)
    text = "".join(f'<div class="only-{"mac" if k == "macOS" else "win"}">\n\n## {k}\n\n{v}\n\n</div>\n\n' if k in ("macOS", "Windows") else f"## {k}\n\n{v}\n\n"
                   for k, v in parts.items() if k)
    guide("setup.html", src, "Before week 1", "Set up your laptop", inline(lead.strip(), src, 0), text, "setup",
          toc=[k for k in parts if k and k not in ("macOS", "Windows")])


def fix_page():
    src = "docs/TROUBLESHOOTING.md"
    out = []
    for name, body in sections(read(src)).items():
        if name in ("", "Contents"):
            continue
        items = []
        if name == "Week-specific":
            items = [(f"Week {a}: {b}", c) for a, b, c in re.findall(r"^\| (\d+) \| (.+?) \| (.+?) \|$", body, re.M)]
        elif name in ("Standalone projects", "Start completely fresh"):
            items = [(name if name == "Start completely fresh" else "Something is wrong in a standalone project", body)]
        else:
            for part in re.split(r"^(?=\*\*|### )", body, flags=re.M):
                head, _, rest = part.strip().partition("\n")
                if head:
                    items.append((re.sub(r"^### |^\*\*|\*\*$", "", head), rest.strip()))
        rows = "".join(f'<details id="{slug(a)}"><summary>{inline(a, src, 0)}</summary><div>{md(b, src)}</div></details>' for a, b in items)
        out.append(f'<section><h2 class="h-small" id="{slug(name)}-list">{esc(name)}</h2>{rows}</section>')
    write("fix.html", "Fix a problem | IS459",
          opening("When something breaks", "Fix a problem", "Run the doctor first. It checks Docker, ports, containers and the simulator, and prints a report. Read it from the top and fix the first problem you see.")
          + f'</div><div class="tint"><div class="wrap bar">{SWITCH}</div></div><div class="wrap doctor">{command("./lab.sh doctor")}'
          '<div class="search"><label for="find">What does the error say?</label><input id="find" type="search" placeholder="port is already allocated" autocomplete="off" spellcheck="false"><p id="found" class="small" role="status"></p></div></div>'
          f'<div class="wrap fixes">{"".join(out)}<p class="after">Not here? Post the doctor report, the command you ran and the full error in the course Slack.</p></div>', "fix",
          about="Every known error in the IS459 labs and how to fix it, for macOS and Windows.")


def lane(ws, up=""):
    cells = "".join(f'<a href="{up}labs/week-{w["n"]}.html" data-week="{w["n"]}" data-need="{json.dumps(w["need"])}"><i>{w["n"]}</i><span class="name">{esc(SHORT.get(w["n"], w["title"]))}<small class="state"></small></span></a>' for w in ws)
    return cells + f'<span><i>{ws[-1]["n"] + 1}</i>Next</span>', len(ws) + 1


def path_page(ws):
    src = "docs/LEARNING-PATH.md"
    text = read(src)
    secs = sections(text)
    lead = re.sub(r"(?s:```.*?```)|^# .+$", "", secs[""], flags=re.M).strip()
    names, edges = graph(text)
    log = f'<div class="log"><div class="lane"><h3>{icon("lab")}Labs</h3><div class="cells">{lane(ws)[0]}</div><div class="reader" aria-hidden="true"><svg viewBox="0 0 20 16"><path d="M10 0 20 16H0z"/></svg></div></div></div>'
    body = "".join(f"## {k}\n\n{v}\n\n" for k, v in secs.items() if k)
    between = (f'<section class="wrap band-s">{log}</section><section class="tint band-s wide-only"><div class="wrap"><div class="scroll pathmap" role="img" aria-label="How the seven weeks and three projects connect. The table below says the same in words.">{svg("learning-path", text)}</div></div></section>')
    guide("learning-path.html", src, "All the weeks", "The learning path", inline(lead.split("Solid arrows")[0].strip(), src, 0)
          + '<span class="wide-only"> In the map, solid arrows are files or messages used again, and dotted arrows are ideas used again.</span>', body, "path", between)


def projects_page():
    src = "projects/README.md"
    text = re.sub(r"^# .+\n", "", read(src))
    secs = sections(text)
    body = "".join(f"## {k}\n\n{v}\n\n" for k, v in secs.items() if k and k != "Where they came from")
    lead, _, table = secs[""].strip().partition("\n\n")
    guide("projects.html", src, "After the weekly labs", "Projects", inline(lead, src, 0), f"## Three projects\n\n{table}\n\n{body}", "")


def home_page(ws, play):
    cells, count = lane(ws)
    page = read("site/pages/home.html").replace("{{LABS}}", cells)
    dashed = lambda a, b: "".join(f"<span><i>{i}</i>Planned</span>" for i in range(a, b))
    last = count
    page = page.replace("{{CONCEPTS}}", dashed(1, 7) + '<a href="concepts/partitions-and-keys.html"><i>7</i>Partitions and keys</a>' + dashed(8, last) + f"<span><i>{last}</i>Next</span>")
    page = page.replace("{{CASES}}", '<a href="cases/flash-sale.html"><i>1</i>Restock a flash sale</a>' + dashed(2, last) + f"<span><i>{last}</i>Next</span>")
    page = re.sub(r"\{\{icon:([\w-]+)\}\}", lambda m: icon(m[1]), page)
    more = '<a class="btn" href="playground/hdfs.html">Open the full exercise</a>' if play else ""
    write("index.html", "IS459: learn big data by running it", page.replace("{{EXERCISE}}", more), scripts=["home"], home=True,
          about="Weekly labs, concepts and a case study for IS459 students. Everything runs on your own laptop.")


# ---- Check -------------------------------------------------------------------------------------

def check():
    bad, ids = [], {}
    pages = sorted(p for p in OUT.rglob("*.html") if "playground" not in p.relative_to(OUT).parts)
    for p in pages:
        ids[p] = set(re.findall(r'\bid="([^"]+)"', p.read_text(encoding="utf-8")))
    for p in pages:
        s, name = p.read_text(encoding="utf-8"), p.relative_to(OUT)
        for ref in re.findall(r'(?:href|src)="([^"]+)"', s):
            ref = html.unescape(ref)
            if re.match(r"(https?:|mailto:|data:)", ref):
                continue
            path, _, anchor = ref.partition("#")
            dest = (p.parent / path).resolve() if path else p
            if not dest.exists():
                bad.append(f"{name}: broken link {ref}")
            elif anchor and dest in ids and anchor not in ids[dest]:
                bad.append(f"{name}: no #{anchor} in {dest.relative_to(OUT)}")
        words = re.sub(r"<(style|script|svg).*?</\1>|<[^>]+>", " ", s, flags=re.S)
        if re.search(r"\bSMU\b|Singapore Management|\bRestricted\b", words):
            bad.append(f"{name}: names the institution. The site is independent (site/README.md)")
        plain = re.sub(r"\s+", " ", html.unescape(re.sub(r"<(style|script).*?</\1>|<[^>]+>", "", s, flags=re.S)))
        for pattern in [p for rules in WITHHOLD.values() for p, _ in rules]:
            if re.search(pattern.replace("`", ""), plain):
                bad.append(f"{name}: gives away an answer that site/withhold.json hides (redraw with tools/site_diagrams.mjs?)")
        if re.search(r"[\ue000-\ue002]|\{\{|```", s):
            bad.append(f"{name}: unfinished template text")
        if words.count("./lab.sh") != words.count(".\\lab.ps1") and "Bypass" not in words:
            bad.append(f"{name}: a macOS command without its Windows version")
        if len(re.findall(r"<h1", s)) != 1:
            bad.append(f"{name}: needs exactly one h1")
    if bad:
        sys.exit("\n".join(bad))
    print(f"Built {len(pages)} pages in {OUT.relative_to(ROOT)}/. All links work.")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)                                  # only ever the generated folder
    for part in ("design", "js"):
        shutil.copytree(SITE / part, OUT / "site" / part)
    shutil.copy(SITE / "site.css", OUT / "site/site.css")
    play = (ROOT / "playground").is_dir()
    if play:
        shutil.copytree(ROOT / "playground", OUT / "playground")
        for f in EXERCISE_FILES:
            (OUT / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / f, OUT / f)
    ws = weeks()
    home_page(ws, play)
    for w in ws:
        lab_page(w, ws, play)
    setup_page()
    fix_page()
    path_page(ws)
    projects_page()
    for path, title, here, script, about in (
            ("concepts/partitions-and-keys.html", "Partitions and keys", "concepts", "concept", "How a key decides which Kafka partition an event goes to, and what stays in order."),
            ("cases/flash-sale.html", "One hour to restock a flash sale", "cases", "case", "Four ways to collect the same events, and which of them can answer in time.")):
        write(path, f"{title} | IS459", read(f"site/pages/{Path(path).name}"), here, [script], about=about)
    check()


if __name__ == "__main__":
    main()
