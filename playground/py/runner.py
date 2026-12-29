"""Runs one step of an exercise: prepare a clean cluster, run the student's code, check the result.

The same file runs in the browser (worker.js) and in tools/test_playground.py.
"""
import contextlib
import importlib
import io
import json
import os
import sys
import tempfile
import traceback
from pathlib import Path

MAX_OUTPUT = 20_000


def setup(repo):
    """Put the lab's own files on the import path. repo is the folder holding sim/ and labs/."""
    import shims
    shims.install()
    sys.path[:0] = [str(repo), str(Path(repo, "labs/lesson06")), str(Path(repo, "labs/lesson07"))]
    os.chdir(tempfile.mkdtemp())         # MiniHDFS writes its cluster into data/ under the current folder


class Output(io.StringIO):
    def write(self, s):
        room = MAX_OUTPUT - self.tell()
        if room > 0:
            super().write(s[:room])
            if len(s) > room:
                super().write("\n... output cut here: too much to show")
        return len(s)


def explain_error(e, hints):
    if isinstance(e, SyntaxError) and e.filename == "your code":
        text, line = f"Python could not read line {e.lineno}: {e.msg}", e.lineno
    else:
        lines = [f.lineno for f in traceback.extract_tb(e.__traceback__) if f.filename == "your code"]
        line = lines[-1] if lines else None
        # SystemExit and RuntimeError carry the cluster's own message
        name = "" if isinstance(e, (SystemExit, RuntimeError)) else f"{type(e).__name__}: "
        text = f"{'Line ' + str(line) + ' stopped' if line else 'Your code stopped'}. {name}{e}"
    extra = [h["say"] for h in hints if h["match"] in str(e)]
    return " ".join([text.rstrip(".") + "."] + extra[:1]), line


def run(exercise, step, code, error_hints="[]"):
    """Returns JSON: status (pass, retry or error), message, line, output and the cluster to draw."""
    checks = importlib.import_module(f"{exercise}_checks")
    names = checks.prepare(step)
    names["__name__"] = "__main__"
    out, line = Output(), None
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            exec(compile(code, "your code", "exec"), names)
    except (Exception, SystemExit) as e:
        status = "error"
        message, line = explain_error(e, json.loads(error_hints))
    else:
        try:
            ok, message = checks.CHECKS[step](names)
            status = "pass" if ok else "retry"
        except Exception as e:          # the code left something the check did not expect
            status = "retry"
            message = f"Your code ran, but this step could not be checked ({type(e).__name__}: {e}). Compare it with the starting code."
    try:
        cluster = checks.snapshot()
    except Exception:
        cluster = None
    return json.dumps({"status": status, "message": message, "line": line, "output": out.getvalue(), "cluster": cluster})


def first_look(exercise, step):
    """The cluster before any code has run."""
    checks = importlib.import_module(f"{exercise}_checks")
    checks.prepare(step)
    return json.dumps(checks.snapshot())
