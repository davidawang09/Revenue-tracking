"""Tie watch (WP109): run one of our scripts with its rounding points watched, and log each point where a value
sits on a half at the rounding precision (a tie; a value within 5e-10 of a half counts as on it) and the result
differs from half-up, the doc's rule (lib/hround.py). The script's results stay exactly as Python gives them:
the watch changes no output.

Watched: round(); format(); f-string fields with a .N f or .N % spec; "%" formatting; str.format();
Decimal.quantize(). hround() is half-up by construction and is not watched. A point inside a print() call is
marked "print" (console only). Code that the script reads from another file and runs is not watched.

Usage (rebuild/tie_check.py calls it): python3 -I rebuild/tie_watch.py <log.jsonl> <script> [args ...]
"""
import ast
import atexit
import builtins
import json
import os
import re
import string
import sys
import types
from decimal import Decimal, ROUND_HALF_UP, ROUND_HALF_EVEN, localcontext

LOG = sys.argv[1]
SCRIPT = os.path.abspath(sys.argv[2])
HITS = {}
_round = builtins.round
_format = builtins.format
_ONE = Decimal(1)
_HALF = Decimal("0.5")
_SPEC = re.compile(r"^(?P<pre>.*?)\.(?P<nd>\d+)(?P<typ>[fF%])$")
_PCT = re.compile(r"%(?:\((?P<key>[^)]*)\))?(?P<flags>[-+ #0]*)(?P<width>\*|\d+)?(?:\.(?P<prec>\*|\d+))?"
                  r"(?P<typ>[diouxXeEfFgGcrsa%])")


def _pre(d, nd):
    """The 9-decimal pre-round (half-even), only when rounding to fewer than 9 decimals."""
    if nd < 9 and d.as_tuple().exponent < -9:
        return d.quantize(Decimal("1e-9"), rounding=ROUND_HALF_EVEN)
    return d


def _tie(d, nd):
    t = abs(d.scaleb(nd))
    return t - t.to_integral_value(rounding="ROUND_DOWN") == _HALF


def _hit(kind, line, value, nd, got, want, note=""):
    printed = isinstance(line, str)
    ln = int(line[:-1]) if printed else line
    k = (kind, ln, printed)
    h = HITS.get(k)
    if h is None:
        h = HITS[k] = {"kind": kind, "line": ln, "print": printed, "count": 0, "examples": []}
    h["count"] += 1
    if len(h["examples"]) < 4:
        h["examples"].append({"value": value, "nd": nd, "python": got, "half_up": want, "note": note})


def _check_float(f, nd, got_text, kind, line, note=""):
    """f: a float as rounded; nd: decimals; got_text: Python's result as text (digits only)."""
    if f != f or f in (float("inf"), float("-inf")):
        return
    with localcontext() as c:
        c.prec = 80
        d = _pre(Decimal(repr(f)), nd)
        if not _tie(d, nd):
            return
        want = d.quantize(_ONE.scaleb(-nd), rounding=ROUND_HALF_UP)
        try:
            got = Decimal(got_text)
        except Exception:
            return
        if got != want:
            _hit(kind, line, repr(f), nd, got_text, format(want, "f"), note)


def _check_dec(d, nd, got, kind, line, note=""):
    with localcontext() as c:
        c.prec = 80
        dd = _pre(d, nd)
        if not _tie(dd, nd):
            return
        want = dd.quantize(_ONE.scaleb(-nd), rounding=ROUND_HALF_UP)
        if Decimal(got) != want:
            _hit(kind, line, str(d), nd, str(got), format(want, "f"), note)


def _num(v):
    return isinstance(v, (float, int, Decimal)) and not isinstance(v, bool) or type(v).__name__ in (
        "float64", "float32", "float16", "longdouble")


def _check_spec(v, spec, got, kind, line):
    if not isinstance(spec, str):
        return
    m = _SPEC.match(spec)
    if not m or not _num(v):
        return
    nd = int(m.group("nd"))
    typ = m.group("typ")
    try:
        if isinstance(v, Decimal):
            d = v.scaleb(2) if typ == "%" else v
            _check_dec(d, nd, Decimal(_format(d, ".%df" % nd)), kind, line, spec)
            return
        if isinstance(v, int):
            if typ != "%":
                return
        f = float(v) * (100 if typ == "%" else 1)
        _check_float(f, nd, _format(f, ".%df" % nd), kind, line, spec)
    except Exception:
        pass


def T_round(line):
    def w(x, nd=None):
        r = _round(x) if nd is None else _round(x, nd)
        try:
            if x is None or isinstance(x, (bool, int)):
                return r
            k = 0 if nd is None else int(nd)
            if isinstance(x, Decimal):
                _check_dec(x, k, Decimal(r), "round", line, "Decimal")
                return r
            if hasattr(x, "shape") and getattr(x, "shape", ()) != ():
                _hit("round_array", line, type(x).__name__, k, "", "")
                return r
            f = float(x)
            _check_float(f, k, repr(float(r)), "round", line)
        except Exception:
            pass
        return r
    return w


def T_format(line):
    def w(v, spec="", *a):
        r = _format(v, spec, *a)
        _check_spec(v, spec, r, "format", line)
        return r
    return w


def T_fstr(v, spec, line):
    r = _format(v, spec)
    _check_spec(v, spec, r, "fstring", line)
    return r


def T_mod(left, right, line):
    r = left % right
    if not isinstance(left, str) or "%" not in left:
        return r
    try:
        i = 0
        for m in _PCT.finditer(left):
            typ = m.group("typ")
            if typ == "%":
                continue
            if m.group("width") == "*":
                i += 1
            if m.group("prec") == "*":
                i += 1
            if m.group("key") is not None:
                v = right[m.group("key")]
            elif isinstance(right, tuple):
                v = right[i]
                i += 1
            else:
                v = right
                i += 1
            if typ in "fF" and m.group("prec") not in (None, "*"):
                _check_spec(v, ".%sf" % m.group("prec"), None, "percent_op", line)
    except Exception:
        pass
    return r


_FMT = string.Formatter()


def T_sfmt(obj, line):
    f = obj.format
    if not isinstance(obj, str):
        return f

    def w(*a, **k):
        r = f(*a, **k)
        try:
            auto = 0
            for lit, name, spec, conv in _FMT.parse(obj):
                if name is None:
                    continue
                if name == "" or name[0] in ".[":
                    name = str(auto) + name
                    auto += 1
                v, _ = _FMT.get_field(name, a, k)
                if conv is None and spec and "{" not in spec:
                    _check_spec(v, spec, None, "str_format", line)
        except Exception:
            pass
        return r
    return w


def T_quant(obj, line):
    q = obj.quantize
    if not isinstance(obj, Decimal):
        return q

    def w(*a, **k):
        r = q(*a, **k)
        try:
            exp = a[0] if a else k.get("exp")
            e = Decimal(exp).as_tuple().exponent
            if isinstance(e, int):
                rnd = a[1] if len(a) > 1 else k.get("rounding")
                _check_dec(obj, -e, r, "quantize", line, str(rnd))
        except Exception:
            pass
        return r
    return w


class Tx(ast.NodeTransformer):
    depth = 0  # > 0 inside a print() call

    def _c(self, name, *args):
        return ast.Call(func=ast.Name(id=name, ctx=ast.Load()), args=list(args), keywords=[])

    def _ln(self, node):
        return ast.Constant("%dp" % node.lineno if self.depth else node.lineno)

    def visit_Call(self, node):
        is_print = isinstance(node.func, ast.Name) and node.func.id == "print"
        self.depth += is_print
        self.generic_visit(node)
        self.depth -= is_print
        f = node.func
        ln = self._ln(node)
        if isinstance(f, ast.Name) and f.id == "round":
            node.func = self._c("T_round", ln)
        elif isinstance(f, ast.Name) and f.id == "format":
            node.func = self._c("T_format", ln)
        elif isinstance(f, ast.Attribute) and f.attr == "format":
            node.func = self._c("T_sfmt", f.value, ln)
        elif isinstance(f, ast.Attribute) and f.attr == "quantize":
            node.func = self._c("T_quant", f.value, ln)
        return node

    def visit_BinOp(self, node):
        self.generic_visit(node)
        if isinstance(node.op, ast.Mod):
            return ast.copy_location(self._c("T_mod", node.left, node.right, self._ln(node)), node)
        return node

    def visit_FormattedValue(self, node):
        self.generic_visit(node)
        if node.format_spec is not None and node.conversion == -1:
            node.value = self._c("T_fstr", node.value, node.format_spec, self._ln(node))
            node.format_spec = None
        return node


def _dump():
    rec = {"script": os.path.relpath(SCRIPT), "argv": sys.argv[1:],
           "hits": sorted(HITS.values(), key=lambda h: (h["line"], h["kind"], h["print"]))}
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")


atexit.register(_dump)
src = open(SCRIPT, encoding="utf-8").read()
tree = Tx().visit(ast.parse(src, SCRIPT))
ast.fix_missing_locations(tree)
code = compile(tree, SCRIPT, "exec")
mod = types.ModuleType("__main__")
mod.__file__ = SCRIPT
mod.__dict__.update(T_round=T_round, T_format=T_format, T_fstr=T_fstr, T_mod=T_mod, T_sfmt=T_sfmt,
                    T_quant=T_quant, __builtins__=builtins)
sys.modules["__main__"] = mod
sys.argv = sys.argv[2:]
exec(code, mod.__dict__)
