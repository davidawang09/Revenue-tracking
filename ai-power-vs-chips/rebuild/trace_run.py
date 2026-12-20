"""Run one repo script and record which files in this folder it opens to read and to write (WP102).

Usage (from ai-power-vs-chips/): python3 -I rebuild/trace_run.py <trace.json> [--path0] <script.py> [args...]
--path0 puts the script's folder first on sys.path, for a README line that runs python3 without -I.

It uses a Python audit hook on the 'open' and 'subprocess.Popen' events (standard library only) and then runs the
script with runpy, as `python3 -I <script.py> [args...]` would. A file opened only to read counts as a read; a file
opened with w, a, x or + (or os.open write flags) counts as a write. Paths outside the current folder, bytecode and
__pycache__ are left out. The arguments of child processes are kept, so the caller can count the repo files a child
gets (a child's own opens are not traced). The trace is written at exit, also when the script fails.
"""
import atexit
import json
import os
import runpy
import sys

trace_path = sys.argv[1]
rest = sys.argv[2:]
path0 = False
if rest and rest[0] == "--path0":
    path0, rest = True, rest[1:]
script, args = rest[0], rest[1:]
ROOT = os.path.abspath(os.getcwd())
WFLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC
state = {"on": True}
reads, writes, procs = set(), set(), []


def rel(p):
    try:
        p = os.fsdecode(p)
    except TypeError:
        return None
    a = os.path.abspath(p)
    if not a.startswith(ROOT + os.sep):
        return None
    r = os.path.relpath(a, ROOT)
    if "__pycache__" in r or r.endswith(".pyc"):
        return None
    return r


def hook(event, a):
    if not state["on"]:
        return
    if event == "open":
        path, mode, flags = a
        if isinstance(path, int):
            return
        r = rel(path)
        if r is None:
            return
        w = any(c in mode for c in "wax+") if isinstance(mode, str) else bool((flags or 0) & WFLAGS)
        (writes if w else reads).add(r)
    elif event == "subprocess.Popen":
        try:
            argv = a[1] if isinstance(a[1], (list, tuple)) else [a[1]]
            procs.append([os.fsdecode(x) for x in argv])
        except Exception:
            procs.append(["?"])


def dump():
    state["on"] = False
    with open(trace_path, "w", encoding="utf-8") as fh:
        json.dump({"script": script, "args": args, "reads": sorted(reads - writes), "writes": sorted(writes),
                   "read_and_write": sorted(reads & writes), "subprocess": procs}, fh, indent=1)


atexit.register(dump)
sys.addaudithook(hook)
sys.argv = [script] + args
if path0:
    sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
runpy.run_path(script, run_name="__main__")
