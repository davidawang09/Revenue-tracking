"""Rebuild check (WP102): run every command of the README "How to run" block from the repo's own inputs, record the
files each script reads and writes, and re-run every command whose inputs changed until a pass changes nothing.

Usage (from ai-power-vs-chips/):
  python3 -I rebuild/rebuild_check.py rebuild/inputs/rebuild_inputs.json <work_dir> [<main tab export.md>] [data/x=data/y ...]
  python3 -I rebuild/rebuild_check.py rebuild/inputs/rebuild_inputs.json --plan [data/x=data/y ...]
  python3 -I rebuild/rebuild_check.py rebuild/inputs/rebuild_inputs.json --order <traces folder of an earlier run>

<work_dir>      a scratch folder outside the repo: the traces and the doc scripts' text go there.
export          a markdown export of the doc's main tab, for docgen/check_call_table.py (without it, that line is skipped).
data/x=data/y   use the download folder data/y where the block names data/x (adds to or replaces the inputs' "maps").
--plan          print each line of the block with the command that would run, or why it is skipped; run nothing.
--order         test the order of the block as it is now against the traces of an earlier run (matched by script),
                and print each line that reads a file before the line that writes it, inside a loop or not; run nothing.

What a run does:
  1. Reads the lines between the two fences after "## How to run" in the README. Lines that start with # are notes.
  2. Skips installs, downloads, the PDF render and the stale scan (inputs: skip_prefixes, skip_contains), and any line
     whose download folder or file is not on this machine. <out_dir> becomes <work_dir>/docgen.
  3. Pass 1 runs every other line in block order under rebuild/trace_run.py, which records the repo files the script
     opens. Before and after each line it hashes every file of this folder (not data/), so each change has one line.
  4. Each later pass re-runs, in block order, only the lines that read a file that changed after they last ran. It stops
     at a fixed point (a pass whose re-runs change nothing) or after max_passes. A failed line is not re-run.
  5. Writes rebuild/out/rebuild_check.json and rebuild/out/rebuild_check.md: each changed file with the line that changed
     it and why (in pass 1, "cascade" if the line read a file that an earlier line changed, else "stale on its own";
     later, "re-run" with the changed files that made the line run again); the lines that read a file before the line
     that first writes it; the loops (scripts that read each other's outputs); a dependency order.

It changes the repo's outputs in place, as running the block by hand would; `git diff` then shows what was stale. It
does not need a clean tree: changes are counted against the tree at the start, and the files that differed from the last
commit at the start are listed. Limits: a child process's own reads are not traced (only the repo files named in its
arguments count as reads), and size_reads stands in for reads that the open hook cannot see (the catalog sizes every
registry file without opening it). Standard library only.
"""
import glob
import hashlib
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import time
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TRACE = os.path.join(HERE, "trace_run.py")
OUT = os.path.join(HERE, "out")
TOP_SKIP = {".git", "data", "node_modules"}


def git(*a):
    return subprocess.run(["git"] + list(a), cwd=ROOT, capture_output=True, text=True, check=True).stdout


def head_blobs():
    out = {}
    for row in git("ls-tree", "-r", "-z", "HEAD", "--", ".").split("\0"):
        if row:
            meta, path = row.split("\t", 1)
            out[path] = meta.split()[2]
    return out


_cache = {}


def blob(path):
    """git's blob id of a file in this folder (None if absent), cached on size and modification time."""
    full = os.path.join(ROOT, path)
    try:
        st = os.stat(full)
    except (FileNotFoundError, NotADirectoryError):
        return None
    if not os.path.isfile(full):
        return None
    key = (st.st_size, st.st_mtime_ns)
    hit = _cache.get(path)
    if hit and hit[0] == key:
        return hit[1]
    with open(full, "rb") as fh:
        data = fh.read()
    h = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    _cache[path] = (key, h)
    return h


def snapshot():
    """Blob of every file of this folder except data/, .git, node_modules and bytecode."""
    out = {}
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = sorted(d for d in dn if d != "__pycache__" and not (dp == ROOT and d in TOP_SKIP))
        for f in fn:
            if f.endswith(".pyc"):
                continue
            p = os.path.relpath(os.path.join(dp, f), ROOT)
            h = blob(p)
            if h:
                out[p] = h
    return out


def registry_files(reg):
    files = set()
    for a in json.load(open(os.path.join(ROOT, reg), encoding="utf-8"))["assets"]:
        for p in a["paths"]:
            full = os.path.join(ROOT, p)
            if os.path.isdir(full):
                for dp, dn, fn in os.walk(full):
                    dn[:] = [d for d in dn if d != "__pycache__"]
                    files.update(os.path.relpath(os.path.join(dp, f), ROOT) for f in fn)
            elif os.path.isfile(full):
                files.add(os.path.normpath(p))
    return files


def block_lines(readme):
    lines = open(os.path.join(ROOT, readme), encoding="utf-8").read().split("\n")
    start = next(i for i, l in enumerate(lines) if l.strip() == "## How to run")
    fence = [i for i in range(start, len(lines)) if lines[i].startswith("```")][:2]
    return [l.strip() for l in lines[fence[0] + 1:fence[1]] if l.strip() and not l.strip().startswith("#")]


def map_cmd(cmd, maps):
    for k in sorted(maps, key=len, reverse=True):
        cmd = re.sub(r"(?<![\w/.-])" + re.escape(k) + r"(?=[\s/]|$)", maps[k], cmd)
    return cmd


def missing_data(cmd):
    miss = []
    for tok in re.findall(r"(?<![\w/.-])(data/[^\s'\";|&]+)", cmd):
        if any(c in tok for c in "*?["):
            if not glob.glob(os.path.join(ROOT, tok)):
                miss.append(tok)
        elif not os.path.exists(os.path.join(ROOT, tok)):
            miss.append(tok)
    return sorted(set(miss))


def child_files(procs):
    """Repo files named in the arguments of child processes (their own reads are not traced)."""
    out = set()
    for argv in procs:
        for x in argv[1:]:
            if x.startswith("-"):
                continue
            p = os.path.normpath(x)
            if os.path.isabs(p):
                if not p.startswith(ROOT + os.sep):
                    continue
                p = os.path.relpath(p, ROOT)
            if os.path.isfile(os.path.join(ROOT, p)) and "__pycache__" not in p:
                out.add(p)
    return out


def plan(P, work, export, maps, check_data=True):
    steps = []
    for n, line in enumerate(block_lines(P["readme"]), 1):
        rec = {"n": n, "line": line, "skip": None, "runs": []}
        skip = next((why for pre, why in P["skip_prefixes"].items() if line.startswith(pre)), None)
        skip = skip or next((why for s, why in P["skip_contains"].items() if s in line), None)
        if not skip and not line.startswith("python3 "):
            skip = "not a python line"
        cmd = line
        for ph, sub in P["work_placeholders"].items():
            cmd = cmd.replace(ph, os.path.join(work, sub) if work else "<work_dir>/" + sub)
        if not skip and P["export_placeholder"] in cmd:
            if export:
                cmd = cmd.replace(P["export_placeholder"], export)
            elif work is not None:
                skip = "needs a main-tab export (pass one as an argument)"
        if not skip and "<" in cmd.replace(P["export_placeholder"], "").replace("<work_dir>", ""):
            skip = "placeholder"
        if not skip:
            cmd = map_cmd(cmd, maps)
            miss = missing_data(cmd) if check_data else []
            if miss:
                skip = "download not on this machine: " + ", ".join(miss)
        rec["skip"] = skip
        if not skip:
            body = cmd[len("python3 -I "):] if cmd.startswith("python3 -I ") else "--path0 " + cmd[len("python3 "):]
            words = shlex.split(body)
            rec["script"] = words[1] if words[0] == "--path0" else words[0]
            rec["body"], rec["cmd"] = body, cmd
        steps.append(rec)
    return steps


def sccs(nodes, edges):
    index, low, on, stack, comps, counter = {}, {}, set(), [], [], [0]
    for v0 in nodes:
        if v0 in index:
            continue
        index[v0] = low[v0] = counter[0]
        counter[0] += 1
        stack.append(v0)
        on.add(v0)
        work = [(v0, iter(sorted(edges[v0])))]
        while work:
            u, it = work[-1]
            pushed = False
            for w in it:
                if w not in index:
                    index[w] = low[w] = counter[0]
                    counter[0] += 1
                    stack.append(w)
                    on.add(w)
                    work.append((w, iter(sorted(edges[w]))))
                    pushed = True
                    break
                if w in on:
                    low[u] = min(low[u], index[w])
            if pushed:
                continue
            work.pop()
            if work:
                low[work[-1][0]] = min(low[work[-1][0]], low[u])
            if low[u] == index[u]:
                comp = []
                while True:
                    w = stack.pop()
                    on.discard(w)
                    comp.append(w)
                    if w == u:
                        break
                comps.append(comp)
    return comps


def analyse(steps):
    """steps: dicts with n, script, reads, writes (content reads only). Order issues, loops, a dependency order."""
    first_writer = {}
    for r in steps:
        for p in r["writes"]:
            first_writer.setdefault(p, r["n"])
    scripts, pos = [], {}
    for r in steps:
        if r["script"] not in pos:
            pos[r["script"]] = r["n"]
            scripts.append(r["script"])
    reads_by, writes_by = defaultdict(set), defaultdict(set)
    for r in steps:
        reads_by[r["script"]] |= set(r["reads"])
        writes_by[r["script"]] |= set(r["writes"])
    edges = defaultdict(set)
    for a in scripts:
        for b in scripts:
            if a != b and writes_by[a] & reads_by[b]:
                edges[a].add(b)
    comps = sccs(scripts, edges)
    comp_of = {v: i for i, c in enumerate(comps) for v in c}
    script_at = {r["n"]: r["script"] for r in steps}
    order_issues = []
    for r in steps:
        for p in r["reads"]:
            w = first_writer.get(p)
            if w is not None and w > r["n"]:
                order_issues.append({"n": r["n"], "script": r["script"], "reads": p, "first_written_by": w,
                                     "writer": script_at[w], "in_loop": comp_of[script_at[w]] == comp_of[r["script"]]})
    loops = []
    for c in sorted(comps, key=lambda c: min(pos[v] for v in c)):
        if len(c) > 1:
            c = sorted(c, key=lambda v: pos[v])
            links = [{"from": a, "to": b, "files": sorted(writes_by[a] & reads_by[b])[:4]}
                     for a in c for b in c if a != b and writes_by[a] & reads_by[b]]
            loops.append({"scripts": c, "links": links})
    cedges, indeg = defaultdict(set), defaultdict(int)
    for a in scripts:
        for b in edges[a]:
            ca, cb = comp_of[a], comp_of[b]
            if ca != cb and cb not in cedges[ca]:
                cedges[ca].add(cb)
                indeg[cb] += 1
    key = lambda i: min(pos[v] for v in comps[i])
    ready = sorted([i for i in range(len(comps)) if indeg[i] == 0], key=key)
    order = []
    while ready:
        i = ready.pop(0)
        order.extend(sorted(comps[i], key=lambda v: pos[v]))
        for j in cedges[i]:
            indeg[j] -= 1
            if indeg[j] == 0:
                ready.append(j)
        ready.sort(key=key)
    return order_issues, loops, order


def order_mode(P, tdir, maps):
    traces = {}
    for f in sorted(glob.glob(os.path.join(tdir, "*.json"))):
        t = json.load(open(f, encoding="utf-8"))
        rw = traces.setdefault(t["script"], {"reads": set(), "writes": set()})
        rw["reads"] |= set(t["reads"]) | child_files(t["subprocess"])
        rw["writes"] |= set(t["writes"]) | set(t["read_and_write"])
    steps, missing = [], []
    for rec in plan(P, None, None, maps, check_data=False):
        if rec["skip"]:
            continue
        t = traces.get(rec["script"])
        if not t:
            missing.append((rec["n"], rec["script"]))
            continue
        steps.append({"n": rec["n"], "script": rec["script"], "writes": sorted(t["writes"]),
                      "reads": sorted(t["reads"] - t["writes"] - {rec["script"]})})
    issues, loops, order = analyse(steps)
    outside = [o for o in issues if not o["in_loop"]]
    print("lines with a trace: %d; without: %d %s" % (len(steps), len(missing), missing))
    print("order issues: %d (%d outside a loop)" % (len(issues), len(outside)))
    for o in outside:
        print("  OUTSIDE line %d %s reads %s, first written by line %d %s" % (
            o["n"], o["script"], o["reads"], o["first_written_by"], o["writer"]))
    for i, lp in enumerate(loops, 1):
        print("loop %d: %s" % (i, ", ".join(lp["scripts"])))
    by = defaultdict(set)
    for o in issues:
        if o["in_loop"]:
            by[(o["n"], o["script"])].add((o["first_written_by"], o["writer"]))
    for (n, s), ws in sorted(by.items()):
        print("  in loop: line %d %s <- %s" % (n, s, ", ".join("%d %s" % w for w in sorted(ws))))
    return 1 if outside else 0


def run_line(rec, tr, timeout):
    cmdline = "python3 -I %s %s %s" % (shlex.quote(TRACE), shlex.quote(tr), rec["body"])
    p = subprocess.Popen(["bash", "-c", cmdline], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         start_new_session=True)
    try:
        out, err = p.communicate(timeout=timeout)
        return p.returncode, out or "", err or ""
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGTERM)
        out, err = p.communicate()
        return "timeout", out or "", err or ""


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        sys.exit(__doc__)
    assert os.path.abspath(os.getcwd()) == ROOT, "run from " + ROOT
    P = json.load(open(args[0], encoding="utf-8"))
    maps = dict(P.get("maps", {}))
    rest = args[2:] if args[1] != "--order" else args[3:]
    export = None
    for a in rest:
        if "=" in a:
            k, v = a.split("=", 1)
            maps[k.rstrip("/")] = v.rstrip("/")
        else:
            export = os.path.abspath(a)
    if args[1] == "--plan":
        for rec in plan(P, None, export, maps):
            print("%3d %s" % (rec["n"], ("SKIP (%s): %s" % (rec["skip"], rec["line"][:100])) if rec["skip"] else rec["cmd"]))
        return
    if args[1] == "--order":
        sys.exit(order_mode(P, args[2], maps))

    work = os.path.abspath(args[1])
    assert not (work + os.sep).startswith(ROOT + os.sep), "the work folder must be outside the repo"
    tdir = os.path.join(work, "traces")
    os.makedirs(tdir, exist_ok=True)
    os.makedirs(os.path.join(work, "docgen"), exist_ok=True)
    steps = plan(P, work, export, maps)
    size_reads = {s: registry_files(reg) for s, reg in P.get("size_reads", {}).items() if not s.startswith("_")}

    head = head_blobs()
    state = snapshot()
    start = dict(state)
    dirty_at_start = sorted(p for p in set(start) | set(head) if start.get(p) != head.get(p))
    events, changed_so_far = [], set()
    max_passes, timeout = int(P.get("max_passes", 4)), int(P.get("timeout_s", 2400))
    fixed_point, passes_run = False, 0
    t_start = time.time()
    for k in range(1, max_passes + 1):
        passes_run, ran, changed_in_pass = k, 0, 0
        for rec in steps:
            if rec["skip"] or (rec["runs"] and rec["runs"][-1]["exit"] != 0):
                continue
            trigger = []
            if k > 1:
                trigger = sorted(p for p, h in rec["read_blobs"].items() if state.get(p) != h)
                if not trigger:
                    continue
            tr = os.path.join(tdir, "p%d_%03d.json" % (k, rec["n"]))
            t0 = time.time()
            code, out, err = run_line(rec, tr, timeout)
            sec = round(time.time() - t0, 1)
            ran += 1
            t = (json.load(open(tr, encoding="utf-8")) if os.path.exists(tr)
                 else {"reads": [], "writes": [], "read_and_write": [], "subprocess": []})
            now = snapshot()
            changed = sorted(p for p in set(state) | set(now) if state.get(p) != now.get(p))
            state = now
            writes = set(t["writes"]) | set(t["read_and_write"]) | set(changed)
            reads = (set(t["reads"]) | child_files(t["subprocess"])) - writes - {rec["script"]}
            sreads = size_reads.get(rec["script"], set()) - writes - reads
            for p in changed:
                if k == 1:
                    why = sorted((reads | sreads) & changed_so_far)
                    kind = "cascade" if why else "stale on its own"
                else:
                    why, kind = trigger, "re-run"
                events.append({"pass": k, "n": rec["n"], "script": rec["script"], "path": p, "kind": kind,
                               "because": why[:6]})
            changed_so_far |= set(changed)
            changed_in_pass += len(changed)
            rec["reads"], rec["writes"] = sorted(reads), sorted(writes)
            rec["size_reads"] = len(sreads)
            rec["subprocess"] = [" ".join(a)[:160].replace(work, "<work_dir>") for a in t["subprocess"]][:6]
            rec["read_blobs"] = {p: state.get(p) for p in reads | sreads}
            run = {"pass": k, "exit": code, "sec": sec, "changed": changed}
            if k > 1:
                run["trigger"] = trigger[:6]
            if code != 0:
                run["err_tail"] = err[-1500:].replace(work, "<work_dir>")
            rec["runs"].append(run)
            print("pass %d line %d %s exit %s %ss changed %d" % (k, rec["n"], rec["script"], code, sec, len(changed)),
                  flush=True)
        print("pass %d: %d lines run, %d file changes" % (k, ran, changed_in_pass), flush=True)
        if k > 1 and changed_in_pass == 0:
            fixed_point = True
            break

    run_steps = [r for r in steps if r["runs"]]
    issues, loops, order = analyse(run_steps)
    final_changed = sorted(p for p in changed_so_far if state.get(p) != start.get(p))
    failed = [r["n"] for r in run_steps if r["runs"][-1]["exit"] != 0]
    out = {
        "_about": ("WP102 rebuild check: every command of the README run block, run from the repo's own inputs, with "
                   "each script's reads and writes traced, re-run until a pass changes nothing. Written by "
                   "rebuild/rebuild_check.py; see its docstring."),
        "run": {"date_utc": time.strftime("%Y-%m-%d", time.gmtime(t_start)), "inputs": args[0], "maps": maps,
                "export": os.path.basename(export) if export else None, "passes": passes_run,
                "fixed_point": fixed_point, "lines": len(steps), "lines_run": len(run_steps),
                "lines_failed": failed, "lines_skipped": len(steps) - len(run_steps),
                "minutes": round((time.time() - t_start) / 60, 1), "files_hashed": len(state),
                "dirty_at_start": dirty_at_start},
        "changed_files": [{"path": p, "events": [e for e in events if e["path"] == p]} for p in final_changed],
        "changed_back": sorted(changed_so_far - set(final_changed)),
        "order_issues": issues,
        "loops": loops,
        "dependency_order": order,
        "steps": [{k2: v for k2, v in r.items() if k2 not in ("read_blobs", "body", "cmd")} for r in steps],
    }
    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(os.path.join(OUT, "rebuild_check.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)

    loop_of = {s: i for i, lp in enumerate(loops, 1) for s in lp["scripts"]}
    md = ["# Rebuild check (WP102), %s" % out["run"]["date_utc"], "",
          "Every python line of the README \"How to run\" block, run from the repo's own inputs by "
          "`rebuild/rebuild_check.py`, with the files each script reads and writes traced. Later passes re-run only "
          "the lines whose inputs changed.", "",
          "- Lines: %d; run: %d; skipped: %d; failed: %s." % (len(steps), len(run_steps), out["run"]["lines_skipped"],
                                                             ", ".join(map(str, failed)) or "none"),
          "- Passes: %d. Fixed point: %s." % (passes_run, "yes" if fixed_point else "no (raise max_passes)"),
          "- Download folders: " + ("; ".join("%s = %s" % kv for kv in sorted(maps.items())) or "as named") + ".",
          "- Files that differed from the last commit at the start: %d." % len(dirty_at_start), "",
          "## Files that changed against the tree at the start", ""]
    if final_changed:
        md += ["| File | Changed by (pass, line, script) | Why (first change) |", "|---|---|---|"]
        for c in out["changed_files"]:
            first = c["events"][0]
            md.append("| `%s` | %s | %s%s |" % (
                c["path"], "; ".join("%d, %d, `%s`" % (e["pass"], e["n"], e["script"]) for e in c["events"]),
                first["kind"], (": reads " + ", ".join("`%s`" % b for b in first["because"][:3])) if first["because"] else ""))
    else:
        md.append("None: every output that this block makes is current.")
    if out["changed_back"]:
        md += ["", "Changed and then back to the start: " + ", ".join("`%s`" % p for p in out["changed_back"]) + "."]
    md += ["", "## Lines that read a file before the line that first writes it", "",
           "In one pass such a line uses the file as it was; the next pass re-runs the line if the file changed. "
           "Inside a loop this cannot be avoided."]
    if issues:
        by = defaultdict(set)
        for o in issues:
            by[(o["n"], o["script"], o["in_loop"])].add(o["first_written_by"])
        md += ["", "| Line | Script | Reads a file first written by line | Inside a loop |", "|---|---|---|---|"]
        for (n, s, inl), ws in sorted(by.items()):
            md.append("| %d | `%s` | %s | %s |" % (n, s, ", ".join(map(str, sorted(ws))), "yes" if inl else "no"))
    else:
        md += ["", "None."]
    md += ["", "## Loops: scripts that read each other's outputs", ""]
    for i, lp in enumerate(loops, 1):
        md.append("%d. %s" % (i, ", ".join("`%s`" % s for s in lp["scripts"])))
    if not loops:
        md.append("None.")
    md += ["", "## A dependency order (a loop's scripts keep block order)", ""]
    md += ["%d. `%s`%s" % (i, s, " (loop %d)" % loop_of[s] if s in loop_of else "") for i, s in enumerate(order, 1)]
    md += ["", "## Lines not run", "", "| Line | Command | Why |", "|---|---|---|"]
    for r in steps:
        if r["skip"]:
            txt = r["line"][:70].replace("|", "\\|") + ("…" if len(r["line"]) > 70 else "")
            md.append("| %d | `%s` | %s |" % (r["n"], txt, r["skip"]))
    open(os.path.join(OUT, "rebuild_check.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("rebuild check: %d lines run, %d failed, %d passes, fixed point %s, %d files changed" % (
        len(run_steps), len(failed), passes_run, fixed_point, len(final_changed)))


if __name__ == "__main__":
    main()
