"""Shared by the weekly steps: a clear message when an earlier step has not run yet.

Steps build on each other through files in data/. Instead of a Python traceback, a step
that is missing its input says which step makes it and how to run it.
"""
from pathlib import Path


def how_to_run(week, step):
    return (f"  macOS:    ./lab.sh step {week} {step}\n"
            f"  Windows:  .\\lab.ps1 step {week} {step}\n"
            f"  Jupyter:  python {next(Path('labs').glob(f'lesson{week:02d}/step{step}_*.py'))}")


def need(path, week, step, made_from=None):
    """Stop with instructions if `path` is missing, or older than the file it was made from."""
    path = Path(path)
    if not path.exists():
        raise SystemExit(f"\nThis step reads {path}, which Week {week} step {step} makes. Run that first:\n"
                         f"{how_to_run(week, step)}")
    if made_from and Path(made_from).exists() and Path(made_from).stat().st_mtime > path.stat().st_mtime:
        raise SystemExit(f"\n{path} is older than {made_from}, so your numbers would be out of date.\n"
                         f"Run Week {week} step {step} again:\n{how_to_run(week, step)}")
    return path
