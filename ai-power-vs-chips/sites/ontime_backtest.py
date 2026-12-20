#!/usr/bin/env python3
"""Back-test of the on-time base rates with named 2025-2026 projects (WORKPLAN row 39).

The question: of the named US AI-campus phases that had a first-power date in 2026 (and some in 2025), how much switched on in that
year, by the evidence grade that each phase had at the end of the year before? And what do the observed rates do to the 2027 and 2028
power numbers?

Reads sites/inputs/ontime_backtest.json (phases, scores and sources; hand-kept), sites/inputs/arrival_base_rates.json (the rates of
WORKPLAN row 36), sites/out/site_ledger.json (the evidence grades of the model's 2027 and 2028 power) and sites/out/site_ledger.tsv (the
named grid rows, for the builders behind grade 1). Writes sites/out/ontime_backtest.json. sites/arrival_rates.py reads its case_rates
for the case "backtest"; thus run this script after sites/site_ledger.py and before sites/arrival_rates.py.

Method:
  1. On-time share by grade, with each phase counted once (count) and with each phase weighted by its facility MW (MW). A phase that is
     not finished at the as-of date, but that its owner still dates to the due year, has a split [E]; the bounds score it all late or
     all on time.
  2. Intervals: Jeffreys, Beta(s + 0.5, n - s + 0.5), 5% and 95%.
  3. Posterior: a Beta prior at the row-36 mid rate with the weight of n0 phases (6; 3 and 12 as checks). Posterior mean:
     (mid x n0 + s) / (n0 + n).
  4. Grade 1 by builder: the sample has more miner and neocloud phases than the model's grade 1. The posterior of each builder (prior at
     the row-36 mid) is weighted by that builder's share of the grade-1 MW of the ledger in 2027 and in 2028 (post-stratification).
  5. Grade 4 has no named phase with a date at the anchor. Its rate is the posterior grade-3 rate x the row-36 ratio g4 / g3 (mid) [E].
     Grade 2 on the grid (utility filings with a year, no named site) cannot be tested with named phases: it keeps the row-36 mid.
  6. Carry-in: of the late part of each grade, the share that is switched on, or still dated and being built, within 12 months, with a
     prior at the row-36 mid (n0 phases); weighted by the 2027 slip of each grade at the back-test rates.
  7. Power: the formula of sites/arrival_rates.py (delivered()) on the ledger's grades.

Usage: python3 sites/ontime_backtest.py
"""
import csv, json, math, os
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround, hset  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)


class KeepRaw(float):
    """WP109: a stored number that keeps its unrounded value: json writes the stored value, and a later step of
    this script reads the unrounded one with unr(), so each number is rounded once, from raw parts."""
    __slots__ = ("unr",)


def kr(x, nd):
    k = KeepRaw(hround(x, nd)); k.unr = float(x); return k


def unr(x):
    return getattr(x, "unr", x)

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
INP = os.path.join(HERE, "inputs", "ontime_backtest.json"); RATES = os.path.join(HERE, "inputs", "arrival_base_rates.json")
LEDGER = os.path.join(HERE, "out", "site_ledger.json"); TSV = os.path.join(HERE, "out", "site_ledger.tsv")
OUT = os.path.join(HERE, "out", "ontime_backtest.json")

D = json.load(open(INP, encoding="utf-8")); R = json.load(open(RATES, encoding="utf-8")); L = json.load(open(LEDGER, encoding="utf-8"))
SRC_IDS = [s["id"] for s in D["sources"]]
assert len(SRC_IDS) == len(set(SRC_IDS)), "a source id is used twice in the input"
_URLS = [s["url"] for s in D["sources"] if s["url"]]
assert len(_URLS) == len(set(_URLS)), "a source URL is listed twice in the input: merge the two records"
for _x in D["phases"] + D["excluded"]:
    for _s in _x["sources"]:
        assert _s in SRC_IDS, ("unknown source id", _x.get("id", _x.get("name")), _s)
RT = R["rates"]; MID = {k: RT[k]["mid"] for k in RT}
N0 = D["prior_strength"]["value"]; N0S = sorted(set([D["prior_strength"]["value"]] + D["prior_strength"]["range"]))
IT_TO_FACILITY = 1.35
GRADE_KEY = {"1": "g1", "2o": "g2_onsite", "3": "g3"}
YEARS = (2027, 2028)
GR = {y: L["evidence_%d" % y]["grades"] for y in YEARS}
T = {y: hround(sum(GR[y][g]["total_gw"] for g in "1234"), 3) for y in YEARS}


# ---------- Beta functions (no scipy) ----------
def _betacf(a, b, x):
    tiny = 1e-300; qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0; d = 1.0 - qab * x / qap; d = 1.0 / (d if abs(d) > tiny else tiny); h = d
    for m in range(1, 400):
        m2 = 2 * m
        for aa in (m * (b - m) * x / ((qam + m2) * (a + m2)), -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))):
            d = 1.0 + aa * d; d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + aa / c; c = c if abs(c) > tiny else tiny
            h *= d * c
        if abs(d * c - 1.0) < 1e-14:
            break
    return h


def betainc(a, b, x):
    """Regularized incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x))
    return bt * _betacf(a, b, x) / a if x < (a + 1.0) / (a + b + 2.0) else 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def beta_ppf(q, a, b):
    lo, hi = 0.0, 1.0
    for _ in range(80):
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if betainc(a, b, m) < q else (lo, m)
    return 0.5 * (lo + hi)


assert abs(betainc(1, 1, 0.3) - 0.3) < 1e-12 and abs(beta_ppf(0.5, 0.5, 0.5) - 0.5) < 1e-9 and abs(betainc(2, 3, 0.4) - 0.5248) < 1e-4


def jeffreys(s, n):
    if n == 0:
        return None
    lo = 0.0 if s <= 1e-9 else beta_ppf(0.05, s + 0.5, n - s + 0.5)
    hi = 1.0 if s >= n - 1e-9 else beta_ppf(0.95, s + 0.5, n - s + 0.5)
    return [hround(lo, 3), hround(hi, 3)]


def posterior(m, n0, s, n):
    a, b = m * n0 + s, (1.0 - m) * n0 + n - s
    return dict(mean=kr(a / (a + b), 4), interval_90=[hround(beta_ppf(0.05, a, b), 3), hround(beta_ppf(0.95, a, b), 3)], n0=n0)


# ---------- phases ----------
PH = D["phases"]
for p in PH:
    o = p["outcome"]
    assert abs(o["on_time"] + o["late_le_12m"] + o["later_or_cancelled"] - 1.0) < 1e-9, p["id"]
    assert p["grade_at_anchor"] in GRADE_KEY and p["builder"] in D["builders"], p["id"]
    assert o["status"] in ("observed", "pending") and (o["status"] == "pending") == ("on_time_bounds" in o), p["id"]
    m = p["mw"]
    if m["facility_mw"] is None and m["value"] is not None:
        m["facility_mw"] = hround(m["value"] * IT_TO_FACILITY) if m["basis"] == "IT" else m["value"]
assert len({p["id"] for p in PH}) == len(PH)


def score(p, bound=None):
    """(on time, late within 12 months, later or cancelled) of a phase; bound 0 or 1 moves the pending split to all late or all on time."""
    o = p["outcome"]
    if bound is None or "on_time_bounds" not in o:
        return o["on_time"], o["late_le_12m"], o["later_or_cancelled"]
    on = o["on_time_bounds"][bound]
    return on, o["on_time"] + o["late_le_12m"] - on, o["later_or_cancelled"]


def stats(ps, bound=None):
    n = len(ps)
    if n == 0:
        return None
    sc = [score(p, bound) for p in ps]
    s = sum(x[0] for x in sc); l12 = sum(x[1] for x in sc); lat = sum(x[2] for x in sc)
    mw = [(p["mw"]["facility_mw"], x) for p, x in zip(ps, sc) if p["mw"]["facility_mw"]]
    tmw = sum(w for w, _ in mw)
    return dict(n=n, on_time=hround(s, 3), share_on_time=kr(s / n, 4), share_late_le_12m=hround(l12 / n, 4), share_later_or_cancelled=hround(lat / n, 4),
                interval_90=jeffreys(s, n), n_with_mw=len(mw), facility_mw=hround(tmw),
                mw_share_on_time=kr(sum(w * x[0] for w, x in mw) / tmw, 4) if tmw else None,
                mw_share_late_le_12m=hround(sum(w * x[1] for w, x in mw) / tmw, 4) if tmw else None)


def analyse(phs):
    """On-time statistics by grade and by builder (grade 1), and the carry-in by grade, of a list of phases."""
    by_grade = {}
    for g, key in GRADE_KEY.items():
        ps = [p for p in phs if p["grade_at_anchor"] == g]
        st = stats(ps)
        st["by_due_year"] = {str(y): stats([p for p in ps if p["year_due"] == y]) for y in (2025, 2026)}
        st["bounds_share_on_time"] = [stats(ps, 0)["share_on_time"], stats(ps, 1)["share_on_time"]]
        st["row36"] = {k: RT[key][k] for k in ("low", "mid", "high")}
        st["posterior"] = {str(n0): posterior(MID[key], n0, st["on_time"], st["n"]) for n0 in N0S}
        st["posterior_mw"] = posterior(MID[key], N0, unr(st["mw_share_on_time"]) * st["n"], st["n"]) if st["mw_share_on_time"] is not None else None
        st["raw_within_row36_range"] = RT[key]["low"] <= unr(st["share_on_time"]) <= RT[key]["high"]
        by_grade[g] = st
    by_builder = {}
    for b in D["builders"]:
        ps = [p for p in phs if p["grade_at_anchor"] == "1" and p["builder"] == b]
        st = stats(ps) or dict(n=0, on_time=0.0, share_on_time=None)
        st["posterior"] = posterior(MID["g1"], N0, st["on_time"], st["n"])
        st["phases"] = [p["id"] for p in ps]
        by_builder[b] = st
    carry = {}
    for g in GRADE_KEY:
        ps = [p for p in phs if p["grade_at_anchor"] == g]
        l12 = sum(p["outcome"]["late_le_12m"] for p in ps); n_late = l12 + sum(p["outcome"]["later_or_cancelled"] for p in ps)
        obs = sum(p["outcome"]["late_le_12m"] for p in ps if p["year_due"] == 2025)
        obs_n = sum(1.0 - p["outcome"]["on_time"] for p in ps if p["year_due"] == 2025)
        carry[g] = dict(late_mass=hround(n_late, 3), within_12m=hround(l12, 3), raw=hround(l12 / n_late, 4) if n_late else None,
                        posterior=kr((MID["carry_in"] * N0 + l12) / (N0 + n_late), 4),
                        observed_2025_cohort=dict(late_mass=hround(obs_n, 3), within_12m=hround(obs, 3)))
    carry["4"] = dict(carry["3"], note="No grade-4 phase in the sample: grade 3's rate [E].")
    return dict(by_grade=by_grade, by_builder=by_builder, carry=carry)


def bounded(i):
    """Copies of the phases with each pending phase at one bound of its on-time share (0: all late within 12 months; 1: all on time)."""
    out = []
    for p in PH:
        if "on_time_bounds" in p["outcome"]:
            on, l12, lat = score(p, i)
            p = dict(p, outcome=dict(p["outcome"], on_time=on, late_le_12m=l12, later_or_cancelled=lat))
        out.append(p)
    return out


A = analyse(PH); by_grade, by_builder, carry_by_grade = A["by_grade"], A["by_builder"], A["carry"]
all_stats = stats(PH)
PH_SURE = [p for p in PH if not p.get("anchor_uncertain")]
A_SURE = analyse(PH_SURE)

# ---------- grade 1 by builder, weighted by the ledger's grade-1 MW ----------

# builder of each named grid row and each grade-1 on-site project of the ledger [E]
ROW_BUILDER = {
    "hyperscaler": ["Google Fort Wayne", "Google Cedar Rapids", "Meta Montgomery", "Google Storey County", "Google Lincoln", "AWS New Albany",
                    "Amazon Madison Mega Site", "Google Columbus", "AWS Berwick", "Amazon Ridgeland", "Meta Cheyenne", "Meta Hyperion",
                    "Anthropic-Amazon New Carlisle", "Microsoft Fairwater Wisconsin", "Google Omaha", "Meta Los Lunas"],
    "developer": ["QTS Cedar Rapids", "QTS Eagle Mountain", "Vantage TX1", "QTS Richmond 3", "Stargate Port Washington, WI - first phase",
                  "Stargate Saline Township, MI - first phase", "Hawesville, KY", "OpenAI Stargate Michigan", "OpenAI Stargate Wisconsin",
                  "STACK Infrastructure NVA02"],
    "miner_neocloud": ["CoreWeave Ellendale ND", "Anthropic River Bend", "Anthropic Lake Mariner", "CoreWeave Lancaster Greenfield site",
                       "CoreWeave Chester VA", "CoreWeave Muskogee OK", "Anthropic Barber Lake", "CoreWeave Denton TX", "Galaxy Helios, Phase II",
                       "Applied Digital Polaris Forge 2", "Coreweave Helios"],
    "new_entrant": ["OpenAI Stargate Lordstown"],
}
ONSITE_BUILDER = {"OpenAI/Oracle/Vantage Frontier": "developer", "Meta El Paso": "hyperscaler", "xAI Mississippi": "hyperscaler"}
RB_OF = {n: b for b, names in ROW_BUILDER.items() for n in names}
NAMED = ("tracked site", "company-dated phase", "site from another source")
with open(TSV, encoding="utf-8") as f:
    ROWS = list(csv.DictReader(f, delimiter="\t"))
mix = {}
for y in YEARS:
    ev = L["evidence_%d" % y]; cap = {}
    for k, v in ev["grid_by_region"].items():
        cap[k] = v["named_counted_mw"] / v["named_mw"] if v["named_mw"] else 1.0
    mw = {b: 0.0 for b in D["builders"]}; per_region = {}
    for r in ROWS:
        a = float(r["add_%d_mw" % y] or 0)
        if r["kind"] in NAMED and r["supply"] == "grid" and a != 0:
            assert r["name"] in RB_OF, ("no builder for the ledger row", r["name"])
            mw[RB_OF[r["name"]]] += a * cap[r["region"]]; per_region[r["region"]] = per_region.get(r["region"], 0.0) + a
    for k, v in ev["grid_by_region"].items():
        assert abs(per_region.get(k, 0.0) - v["named_mw"]) < 1.0, (y, k, per_region.get(k), v["named_mw"])
    assert abs(sum(mw.values()) / 1000.0 - GR[y]["1"]["grid_gw"]) < 0.002, (y, sum(mw.values()), GR[y]["1"]["grid_gw"])
    cls_key = "permit_class" if y == 2027 else "permit_class_2028"; np_key = "nameplate_%d_mw" % y
    p1 = [r for r in ev["onsite_rows"] if r[cls_key] == "P1" and r[np_key] > 0]
    p1_np = sum(r[np_key] for r in p1)
    assert abs(p1_np - ev["onsite_by_permit_class"]["P1"]["project_list_nameplate_mw"]) < 1.0
    for r in p1:
        b = [v for k, v in ONSITE_BUILDER.items() if r["project"].startswith(k)]
        assert len(b) == 1, ("no builder for the on-site row", r["project"])
        mw[b[0]] += 1000.0 * GR[y]["1"]["onsite_gw"] * r[np_key] / p1_np
    tot = sum(mw.values())
    assert abs(tot / 1000.0 - GR[y]["1"]["total_gw"]) < 0.002
    share = {b: kr(v / tot, 4) for b, v in mw.items()}
    sb = [b for b in share if by_builder[b]["share_on_time"] is not None]          # raw: builders with no phase drop out
    mix[str(y)] = dict(grade1_mw_by_builder={b: hround(v) for b, v in mw.items()}, share=share,
                       g1_posterior_weighted=hround(sum(unr(share[b]) * unr(by_builder[b]["posterior"]["mean"]) for b in share), 4),
                       g1_raw_weighted=hround(sum(unr(share[b]) * unr(by_builder[b]["share_on_time"]) for b in sb) / sum(unr(share[b]) for b in sb), 4))

# ---------- the back-test rates and the power they give ----------
G4_OVER_G3 = MID["g4"] / MID["g3"]


def case_rates(n0=N0, g1_mode="builder", raw=False, an=None, grid_g3_mid=False):
    an = an or A; bg, bb, cy = an["by_grade"], an["by_builder"], an["carry"]
    def gpost(g):
        st = bg[g]
        return unr(st["share_on_time"]) if raw else unr(posterior(MID[GRADE_KEY[g]], n0, st["on_time"], st["n"])["mean"])
    if g1_mode == "builder":
        def wraw(y):
            sh = mix[str(y)]["share"]; sb = [b for b in sh if bb[b]["share_on_time"] is not None]
            return sum(unr(sh[b]) * unr(bb[b]["share_on_time"]) for b in sb) / sum(unr(sh[b]) for b in sb)
        g1r = {y: (wraw(y) if raw else sum(unr(mix[str(y)]["share"][b]) * unr(posterior(MID["g1"], n0, bb[b]["on_time"], bb[b]["n"])["mean"]) for b in D["builders"]))
               for y in YEARS}
    else:
        g1r = {y: gpost("1") for y in YEARS}
    r = dict(g1=hset(g1r[2027], 4), g1_2028=hset(g1r[2028], 4), g2_grid=MID["g2_grid"], g2_onsite=hset(gpost("2o"), 4), g3=hset(gpost("3"), 4),
             lead_2028_g3_g4=MID["lead_2028_g3_g4"])
    r["g4"] = hset(gpost("3") * G4_OVER_G3, 4)
    if grid_g3_mid:                  # the sample's grade-3 phases are on-site plants; the grid part of grade 3 keeps the row-36 mid
        r["g3_grid"] = MID["g3"]
    # carry-in: each grade's posterior carry-in, weighted by its 2027 slip at these rates
    d27 = delivered(2027, r); slip = {"1": GR[2027]["1"]["total_gw"] - unr(d27["1"]), "2o": GR[2027]["2"]["onsite_gw"] * (1 - r["g2_onsite"]),
                                      "2g": GR[2027]["2"]["grid_gw"] * (1 - r["g2_grid"]), "3": GR[2027]["3"]["total_gw"] - unr(d27["3"]),
                                      "4": GR[2027]["4"]["total_gw"] - unr(d27["4"])}
    cg = {"1": unr(cy["1"]["posterior"]), "2o": unr(cy["2o"]["posterior"]), "2g": MID["carry_in"], "3": unr(cy["3"]["posterior"]),
          "4": unr(cy["4"]["posterior"])}
    r["carry_in"] = hset(sum(slip[g] * cg[g] for g in slip) / sum(slip.values()), 4)
    return r


def delivered(y, r):
    """GW of year y's grades that is switched on in year y, by grade (as sites/arrival_rates.py)."""
    g = GR[y]; lead = r["lead_2028_g3_g4"] if y == 2028 else 1.0; g1r = r.get("g1_2028", r["g1"]) if y == 2028 else r["g1"]
    d = {"1": g["1"]["total_gw"] * g1r, "2": g["2"]["grid_gw"] * r["g2_grid"] + g["2"]["onsite_gw"] * r["g2_onsite"],
         "3": (g["3"]["grid_gw"] * r.get("g3_grid", r["g3"]) + g["3"]["onsite_gw"] * r["g3"]) * lead, "4": g["4"]["total_gw"] * r["g4"] * lead}
    return {k: kr(v, 3) for k, v in d.items()}          # rounded as in sites/arrival_rates.py; unr() gives the raw value


def power(r):
    d27 = delivered(2027, r); d28 = delivered(2028, r)
    own27 = sum(unr(v) for v in d27.values()); own28 = sum(unr(v) for v in d28.values()); slip27 = T[2027] - own27; carry = r["carry_in"] * slip27
    return dict(power_gw={"2027": hround(own27, 2), "2028": hround(own28 + carry, 2)}, slip_2027_gw=hround(slip27, 2), carry_in_gw=hround(carry, 2),
                delivered_by_grade={"2027": {k: hround(v, 3) for k, v in d27.items()}, "2028": {k: hround(v, 3) for k, v in d28.items()}})


row36 = {lv: {k: RT[k][lv] for k in ("g1", "g2_grid", "g2_onsite", "g3", "g4", "carry_in", "lead_2028_g3_g4")} for lv in ("low", "mid", "high")}
central = case_rates()
variants = {
    "central": dict(text="Posterior (n0 = %d); grade 1 weighted by builder; carry-in from the late phases." % N0, rates=central),
    "grade1_not_by_builder": dict(text="As central, but grade 1 at its pooled rate (the sample's own mix of builders).", rates=case_rates(g1_mode="pooled")),
    "n0_low": dict(text="As central, prior of %d phases." % N0S[0], rates=case_rates(n0=N0S[0])),
    "n0_high": dict(text="As central, prior of %d phases." % N0S[-1], rates=case_rates(n0=N0S[-1])),
    "raw": dict(text="The sample's raw rates with no prior (grade 1 weighted by builder; builders with no phase drop out). Small samples: a bound, not a view.",
                rates=case_rates(raw=True)),
    "no_uncertain_anchor": dict(text="As central, without the phases whose date at the anchor is not certain (%s)." % (", ".join(p["id"] for p in PH if p.get("anchor_uncertain")) or "none"),
                                rates=case_rates(an=A_SURE)),
    "grid_grade3_at_mid": dict(text="As central, but the grid part of grade 3 (utility documents with no year) keeps the mid rate: the sample's grade-3 phases are on-site plants.",
                               rates=case_rates(grid_g3_mid=True)),
    "pending_all_late": dict(text="As central, with every pending phase late (switched on within 12 months).", rates=case_rates(an=analyse(bounded(0)))),
    "pending_all_on_time": dict(text="As central, with every pending phase on time.", rates=case_rates(an=analyse(bounded(1)))),
}
for v in variants.values():
    v.update(power(v["rates"]))
row36_power = {lv: power(r) for lv, r in row36.items()}     # the low case of row 36 also cuts the 2028 rates of grades 3 and 4 (lead_2028_g3_g4)
# WP117: sites/arrival_rates.py checks that its low, mid and high cases give these powers (the same formula on the same grades).
# Before WP117 this line held the 2027 mid at 21.13 GW (WORKPLAN row 36) within 0.06 GW, and that stopped the script at a link of
# the gap model's draws at which the grades move by 0.1 GW (rebuild/out/ontime_check.md)

# ---------- Lordstown: the ledger still has 300 MW in 2027 (grade 1, PJM) ----------
lr = [r for r in ROWS if r["name"] == "OpenAI Stargate Lordstown"][0]; lmw = float(lr["add_2027_mw"])
pjm_share = L["evidence_2027"]["grid_by_region"]["PJM"]["model_share_of_document"]
lordstown = dict(ledger_mw_2027=lmw, step_date=lr["tracker_step_date_2027"], pjm_model_share_of_filings=pjm_share,
                 effect_2027_gw={"row36_mid": [hround(-lmw / 1000.0 * s * MID["g1"], 3) for s in pjm_share],
                                 "backtest": [hround(-lmw / 1000.0 * s * central["g1"], 3) for s in pjm_share]},
                 basis=("If the PJM filings drop the site, the model's PJM number falls by the model's share of the filings; the cut is grade-1 GW at "
                        "the grade-1 rate. If the filings keep the load, the 300 MW only moves from grade 1 to grade 2 (grid), and the power number "
                        "does not fall [I]. WSJ (2026-12-12, via Baxtel): OpenAI withdrew from the site."))

res = dict(
    about=("Back-test of the on-time base rates of WORKPLAN row 36 with named 2025-2026 projects (WORKPLAN row 39). Inputs and sources: "
           "sites/inputs/ontime_backtest.json. Shares of phases (count) and of facility MW (MW) switched on by 31 December of the due year, by the "
           "grade at the end of the year before. Posterior: a Beta prior at the row-36 mid with the weight of n0 phases. case_rates: the rates that "
           "sites/arrival_rates.py uses for its case 'backtest'. power_gw: GW of facility power switched on in the year (the formula of "
           "sites/arrival_rates.py, with no gap-model draws)."),
    as_of=D["as_of"], n_phases=len(PH), n_excluded=len(D["excluded"]), prior_strength=N0, it_to_facility=IT_TO_FACILITY,
    all_grades=all_stats, by_grade=by_grade,
    by_grade_without_uncertain_anchor={g: dict(n=v["n"], share_on_time=v["share_on_time"], posterior=v["posterior"][str(N0)]["mean"]) for g, v in A_SURE["by_grade"].items()}, grade1_by_builder=by_builder, grade1_builder_mix=mix, carry_in_by_grade=carry_by_grade,
    g4_over_g3=hround(G4_OVER_G3, 4), case_rates=central, variants=variants, row36_rates=row36, row36_power=row36_power,
    totals_gw={str(y): T[y] for y in YEARS}, lordstown=lordstown,
    limits=[
        "Small sample: %d grade-1 phases, %d grade-2 on-site phases and %d grade-3 phases; no grade-4 phase."
        % (by_grade["1"]["n"], by_grade["2o"]["n"], by_grade["3"]["n"]),
        "%d phases are pending at %s and carry a split [E]. With all of them late, or all on time, 2027 power is %s or %s GW (variants "
        "pending_all_late and pending_all_on_time)." % (sum(1 for p in PH if p["outcome"]["status"] == "pending"), D["as_of"],
                                                         variants["pending_all_late"]["power_gw"]["2027"], variants["pending_all_on_time"]["power_gw"]["2027"]),
        "The grade-2 on-site sample (Vantage Frontier, Poolside, Project Jupiter) is not like the 2027 grade 2 on-site of the ledger (Williams's "
        "plants for Meta; Williams kept its 2026 date at Socrates South) [I].",
        "The grade-3 sample is on-site plants of new entrants (Fermi, CloudBurst, Joule) and one grid building (Applied Digital, 2025). %d%% of the "
        "2027 grade 3 is grid load with no year: with that part at the mid rate, 2027 gets %s GW (variant grid_grade3_at_mid) [I]."
        % (hround(100 * GR[2027]["3"]["grid_gw"] / GR[2027]["3"]["total_gw"]), variants["grid_grade3_at_mid"]["power_gw"]["2027"]),
        "Selection: the list comes from searches of company releases, trackers and news. Projects that dropped out with no notice are not in "
        "it, thus the on-time shares can be too high [I].",
        "The 12-month outcome of the 2026 late phases rests on their owners' current dates in 2027 [E]; the two late phases of 2025 both "
        "arrived within 12 months [F, secondary]."],
    phases=[dict(id=p["id"], name=p["name"], year_due=p["year_due"], grade=p["grade_at_anchor"], builder=p["builder"], power=p["power"],
                 facility_mw=p["mw"]["facility_mw"], on_time=p["outcome"]["on_time"], late_le_12m=p["outcome"]["late_le_12m"],
                 later_or_cancelled=p["outcome"]["later_or_cancelled"], status=p["outcome"]["status"], label=p["label"],
                 anchor_uncertain=bool(p.get("anchor_uncertain"))) for p in PH])
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(res, f, indent=1, ensure_ascii=False)

# ---------- print ----------
print("phases", len(PH), "excluded", len(D["excluded"]))
print("all grades: count", all_stats["share_on_time"], "MW", all_stats["mw_share_on_time"], "n", all_stats["n"])
for g, st in by_grade.items():
    print(f"grade {g}: n {st['n']} on {st['on_time']} count {st['share_on_time']} {st['interval_90']} MW {st['mw_share_on_time']} bounds {st['bounds_share_on_time']}"
          f" | row36 {st['row36']} | post {[st['posterior'][k]['mean'] for k in st['posterior']]} | in range {st['raw_within_row36_range']}"
          f" | 2025 {st['by_due_year']['2025'] and st['by_due_year']['2025']['share_on_time']} 2026 {st['by_due_year']['2026']['share_on_time']}")
for b, st in by_builder.items():
    print(f"builder {b}: n {st['n']} raw {st['share_on_time']} post {st['posterior']['mean']}")
for y, m in mix.items():
    print("mix", y, m["share"], "g1 post", m["g1_posterior_weighted"], "g1 raw", m["g1_raw_weighted"])
print("carry", {g: (v["raw"], v["posterior"]) for g, v in carry_by_grade.items()})
for k, v in variants.items():
    print(k, v["rates"], v["power_gw"])
print("row36", {lv: v["power_gw"] for lv, v in row36_power.items()})
print("lordstown", lordstown["effect_2027_gw"])
print("wrote", os.path.relpath(OUT, ROOT))
