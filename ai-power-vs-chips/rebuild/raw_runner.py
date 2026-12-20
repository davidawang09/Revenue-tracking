"""Run one script with its own rounding to 1-4 decimals left out (WP110; the raw values of WP108).

rebuild/raw_check.py runs each script under this runner, on a scratch copy of this folder. When the call comes
from the script's own file, round(x, n), lib/hround.py's hround(x, n) and hq(d, q), and Decimal.quantize to 1-4
decimals keep 9 decimals instead; a rounding to whole numbers stays. Code that a script reads from another file
and runs (such as the head of the gap model) rounds as usual, so the script's own checks against stored values
still hold. A set value (lib/hround.py's hset(x, n): an input that a script sets to a stated precision) also
rounds as usual, because its call to hround() comes from lib/hround.py. Run with -O: a script's asserts on its
own rounded results would fail on raw values.

Usage: python3 -I -O rebuild/raw_runner.py <script> [args ...]
"""
import builtins
import decimal
import os
import runpy
import sys

MAIN = os.path.realpath(sys.argv[1])
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "lib"))
import hround as _h  # noqa: E402

_round, _hround, _hq, _D = builtins.round, _h.hround, _h.hq, decimal.Decimal


def _from_main():
    try:   # frame 0: this function; 1: the wrapper; 2: the caller of the wrapper
        return os.path.realpath(sys._getframe(2).f_code.co_filename) == MAIN
    except Exception:
        return False


def _raw_round(x, nd=None):
    if nd is None or nd <= 0 or not _from_main():
        return _round(x) if nd is None else _round(x, nd)
    return _round(x, 9)


def _raw_hround(x, nd=None):
    if nd is None or nd <= 0 or not _from_main():
        return _hround(x, nd)
    return _hround(x, 9)


def _exp(q):
    e = (q if isinstance(q, _D) else _D(q)).as_tuple().exponent
    return e if isinstance(e, int) else 0


def _raw_hq(d, q):
    if -4 <= _exp(q) <= -1 and _from_main():
        return d
    return _hq(d, q)


class D(_D):
    def quantize(self, exp, rounding=None, context=None):
        if -4 <= _exp(exp) <= -1 and _from_main():
            return self
        return D(_D.quantize(self, exp, rounding=rounding, context=context))


def _wrap(name):
    base = getattr(_D, name)

    def f(self, *a, **k):
        r = base(self, *a, **k)
        return D(r) if isinstance(r, _D) and not isinstance(r, D) else r
    f.__name__ = name
    return f


for _n in ("__add__", "__radd__", "__sub__", "__rsub__", "__mul__", "__rmul__", "__truediv__", "__rtruediv__",
           "__neg__", "__abs__", "__pos__", "scaleb", "__mod__"):
    setattr(D, _n, _wrap(_n))
builtins.round = _raw_round
_h.hround, _h.hq = _raw_hround, _raw_hq
decimal.Decimal = D
sys.argv = sys.argv[1:]
sys.path.insert(0, os.path.dirname(MAIN))
runpy.run_path(MAIN, run_name="__main__")
