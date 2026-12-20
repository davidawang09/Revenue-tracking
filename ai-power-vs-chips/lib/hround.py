"""One rounding rule for every script (WP109): half-up, away from zero, as the doc rounds.

Python's round() rounds the binary value to the nearest even digit on a tie: round(3.125, 2) is 3.12, and
round(5.115, 2) is 5.11 because 5.115 is stored as 5.11499... in binary. Decimal input that picks up float
noise on the way (0.35 * 5 = 1.7499999999999998) misses the tie too. hround() reads the float as its
shortest decimal text, takes it to 9 decimals first (so a value within 5e-10 of a half counts as on it),
then rounds half-up. Values that are not on a tie round exactly as round() rounds them.

    hround(3.125, 2) -> 3.13    hround(-0.95, 1) -> -1.0    hround(2.5) -> 3 (an int, as round(2.5) gives)
    hround(5, 2) -> 5           hround(Decimal("0.125"), 2) -> Decimal("0.13")

hdec(x, nd) gives the same result as a Decimal, and hfmt(x, nd) as text with nd decimals, for formatters.
hq(d, q) is d.quantize(q, rounding=ROUND_HALF_UP) with the same 9-decimal pre-round, for Decimal code.
hset(x, nd) is hround(x, nd) for a set value: a number that a script sets to a stated precision and then uses
as an input (a scenario multiplier, a rate applied as given, a copy of another script's store made the same
way). rebuild/raw_runner.py leaves it in place, because its call to hround() comes from this file.
Ints and bools pass through as round() gives them; NaN and infinities as round() gives them.
"""
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP, localcontext

__all__ = ["hround", "hdec", "hfmt", "hq", "hset"]
_NINE = Decimal("1e-9")
_ONE = Decimal(1)


def _dec(x, nd):
    """Half-up Decimal of a float or Decimal x at nd decimals, after the 9-decimal pre-round."""
    with localcontext() as c:
        c.prec = 80
        d = x if isinstance(x, Decimal) else Decimal(repr(float(x)))
        if nd < 9 and d.as_tuple().exponent < -9:
            d = d.quantize(_NINE, rounding=ROUND_HALF_EVEN)
        return d.quantize(_ONE.scaleb(-nd), rounding=ROUND_HALF_UP)


def hround(x, nd=None):
    """round(x, nd), but half-up on a tie. Returns what round() returns: an int for nd=None, else a float
    (a Decimal for a Decimal x)."""
    if x is None or isinstance(x, (bool, int)):
        return round(x) if nd is None else round(x, nd)
    k = 0 if nd is None else int(nd)
    if isinstance(x, Decimal):
        q = _dec(x, k)
        return int(q) if nd is None else q
    f = float(x)
    if f != f or f in (float("inf"), float("-inf")):
        return round(x) if nd is None else round(x, nd)
    q = _dec(f, k)
    return int(q) if nd is None else float(q)


def hdec(x, nd):
    """The half-up value of x at nd decimals, as a Decimal."""
    if isinstance(x, (bool, int)):
        return Decimal(x).quantize(_ONE.scaleb(-nd)) if nd > 0 else Decimal(round(x, nd))
    return _dec(x, int(nd))


def hfmt(x, nd):
    """The half-up value of x at nd decimals, as text with exactly nd decimals ("3.10", "-1.0")."""
    return format(hdec(x, nd), "f")


def hq(d, q):
    """d.quantize(q, rounding=ROUND_HALF_UP) for a Decimal d, after the 9-decimal pre-round: a value within 5e-10
    of a half counts as on it, so float noise carried into a Decimal (Decimal(repr(0.35 * 5))) rounds as the
    decimal value would."""
    q = q if isinstance(q, Decimal) else Decimal(q)
    nd = -q.as_tuple().exponent
    with localcontext() as c:
        c.prec = 80
        if nd < 9 and d.as_tuple().exponent < -9:
            d = d.quantize(_NINE, rounding=ROUND_HALF_EVEN)
        return d.quantize(q, rounding=ROUND_HALF_UP)


def hset(x, nd=None):
    """A set value: x rounded as hround() rounds it, for a number that a script sets to a stated precision and then
    uses as an input (a scenario multiplier, a rate applied as given, or a copy of another script's store made the
    same way). The rounding is part of the input, not of a result: rebuild/raw_runner.py leaves it in place, because
    the call to hround() comes from this file, not from the script (WP109)."""
    return hround(x, nd)
