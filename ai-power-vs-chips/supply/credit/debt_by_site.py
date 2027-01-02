#!/usr/bin/env python3
"""WP15 (WORKPLAN row 38): named AI debt by site and power evidence, 2027-2028.

Reads the hand-kept list of named instruments (supply/credit/inputs/debt_by_site.json), the site ledger (sites/out/site_ledger.tsv and
sites/out/site_ledger.json), the on-time base rates (sites/inputs/arrival_base_rates.json) and the credit model's idle-chip cost
(supply/credit/out/credit_balance.json). For each instrument it gives the dollars by the year its site's power steps (on by the end of
2026, 2027, 2028) and by the evidence grade of that power (the rules of sites/site_ledger.py), then the part that is late at the low,
mid and high base rates, and at the back-test rates of named 2025-2026 projects (sites/out/ontime_backtest.json, case "backtest";
WORKPLAN row 39). Issues that are priced but have no closing on record (the input's `pending` list) are mapped with the same rules and
written to the output block `pending`; they are in no total. An issue that closes moves to `instruments` with the date of its closing
(`closed`); its row keeps the builder reading and the ledger's slip view that the pending list gave it (WP152).
Writes supply/credit/out/debt_by_site.json.

Run from the project folder: python3 -I supply/credit/debt_by_site.py
"""
import csv
import json
import os
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def P(*a):
    return os.path.join(ROOT, *a)


def load(p):
    with open(P(p)) as f:
        return json.load(f)


IN = "supply/credit/inputs/debt_by_site.json"
OUT = "supply/credit/out/debt_by_site.json"
D = load(IN)
LJ = load("sites/out/site_ledger.json")
RB = load("sites/inputs/arrival_base_rates.json")
CB = load("supply/credit/out/credit_balance.json")
CI = load("supply/credit/inputs/credit_inputs.json")
with open(P("sites/out/site_ledger.tsv")) as f:
    ROWS = {r["name"]: r for r in csv.DictReader(f, delimiter="\t")}

NAMED = ("tracked site", "company-dated phase", "site from another source")
CLS_GRADE = {"P1": 1, "P2": 2, "P3": 3, "P4": 3, "P5": 4, "P6": 4}       # as in sites/site_ledger.py
REGION_GRADE = {"dated": "2g", "undated": "3", "named": "4"}            # grid load with no named site, as in sites/site_ledger.py
YEARS = (2027, 2028)
CASES = ("low", "mid", "high")
KEYS = ("1", "2g", "2o", "3", "4")                                        # grade 2 splits into grid (2g) and on-site (2o): their rates differ
RT = RB["rates"]
BT = load("sites/out/ontime_backtest.json")["case_rates"]                # back-test rates of named 2025-2026 projects (WORKPLAN row 39)
BT_BUILDER = load("sites/out/ontime_backtest.json")["grade1_by_builder"]        # grade-1 on-time rates by kind of builder (the same back-test)
CASES = CASES + ("backtest",)
PCLS = {2027: {r["project"]: r["permit_class"] for r in LJ["evidence_2027"]["onsite_rows"]},
        2028: {r["project"]: r["permit_class_2028"] for r in LJ["evidence_2028"]["onsite_rows"]}}
KIND = {y: {k: v["kind"] for k, v in LJ["evidence_%d" % y]["grid_by_region"].items()} for y in YEARS}
MISO_CAP = {}
for y in YEARS:
    m = LJ["evidence_%d" % y]["grid_by_region"]["MISO"]
    MISO_CAP[y] = min(1.0, m["named_counted_mw"] / m["named_mw"]) if m["named_mw"] else 1.0


def rate(key, y, case):
    """On-time rate of a grade, as sites/arrival_rates.py applies it (the low case cuts the 2028 rates of grades 3 and 4)."""
    if case == "backtest":
        lead = BT["lead_2028_g3_g4"] if y == 2028 else 1.0
        return {"1": BT["g1_2028"] if y == 2028 else BT["g1"], "2g": BT["g2_grid"], "2o": BT["g2_onsite"], "3": BT["g3"] * lead, "4": BT["g4"] * lead}[key]
    lead = RT["lead_2028_g3_g4"][case] if y == 2028 else 1.0
    return {"1": RT["g1"][case], "2g": RT["g2_grid"][case], "2o": RT["g2_onsite"][case],
            "3": RT["g3"][case] * lead, "4": RT["g4"][case] * lead}[key]


def mw(name, y):
    v = ROWS[name]["add_%d_mw" % y]
    return float(v) if v not in ("", None) else 0.0


def row_mix(name, site, y):
    """MW of one ledger row in year y, by grade key."""
    r = ROWS[name]; m = mw(name, y)
    if m == 0:
        return {}
    sup = r["supply"]
    if sup == "grid":
        assert r["kind"] in NAMED, name
        return {"1": m}
    if sup == "on-site":
        g = CLS_GRADE[PCLS[y][site["permit_project"]]]
        return {("2o" if g == 2 else str(g)): m}
    if sup == "both":
        mix = site.get("both_grade_mix", {}).get(str(y))
        if mix:
            assert abs(sum(mix.values()) - 1.0) < 1e-9, (name, y)
            return {k: m * v for k, v in mix.items()}
        assert site.get("both_grid_share", 1.0) == 1.0, name
        return {"1": m}
    raise ValueError("supply of %s: %s" % (name, sup))


def site_eval(key, src=None):
    s = (D["sites"] if src is None else src)[key]
    adds = {y: 0.0 for y in (2026, 2027, 2028)}
    mix = {y: {} for y in YEARS}
    for name in s["rows"]:
        assert name in ROWS, (key, name)
        for y in adds:
            adds[y] += mw(name, y)
        for y in YEARS:
            for k, v in row_mix(name, s, y).items():
                mix[y][k] = mix[y].get(k, 0.0) + v
    named_adds = dict(adds)
    load_mw = None
    if s.get("unnamed_mw") == "gpu_load":
        kw = D["facility_kw_per_gpu_b300"]
        load_mw = [s["gpus"] * x / 1000.0 for x in kw]
        unnamed = load_mw[1] - sum(named_adds.values())
        assert unnamed > 0, key
        for yk, sh in s["years_of_unnamed_load"].items():
            y = int(yk); adds[y] += unnamed * sh
            g = REGION_GRADE[KIND[y][s["region"]]]
            mix[y][g] = mix[y].get(g, 0.0) + unnamed * sh
    ov = s.get("override", {})
    if "years" in ov:
        split = {k: float(v) for k, v in ov["years"].items()}
    else:
        pos = {"on": max(adds[2026], 0.0), "2027": max(adds[2027], 0.0), "2028": max(adds[2028], 0.0)}
        t = sum(pos.values())
        assert t > 0, key
        split = {k: v / t for k, v in pos.items() if v > 0}
    assert abs(sum(split.values()) - 1.0) < 1e-9, (key, split)
    gm = {}
    for y in YEARS:
        if str(y) in ov.get("grade_mix", {}):
            gm[y] = {k: float(v) for k, v in ov["grade_mix"][str(y)].items()}
        else:
            assert all(v >= -1e-6 for v in mix[y].values()), (key, y, mix[y])
            t = sum(mix[y].values())
            gm[y] = {k: v / t for k, v in mix[y].items() if v > 1e-6} if t > 1e-6 else {}
        if gm[y]:
            assert abs(sum(gm[y].values()) - 1.0) < 1e-9 and set(gm[y]) <= set(KEYS), (key, y, gm[y])
    return dict(text=s["text"], region=s["region"], rows=s["rows"], adds_mw={str(y): hround(v) for y, v in adds.items()},
                named_adds_mw={str(y): hround(v) for y, v in named_adds.items()},
                gpu_load_mw=[hround(x) for x in load_mw] if load_mw else None,
                split={k: hround(v, 4) for k, v in split.items()}, split_raw=split,
                grade_mix={str(y): {k: hround(v, 4) for k, v in gm[y].items()} for y in YEARS}, gm=gm,
                basis=s.get("basis") or s.get("both_basis"))


SITES = {k: site_eval(k) for k in D["sites"]}
SOFR = D["sofr_pct"]


def coupon(i):
    if i.get("rate_pct") is not None:
        return i["rate_pct"], "given"
    if i.get("spread_bp") is not None:
        return hround(SOFR + i["spread_bp"] / 100.0, 2), "SOFR %.2f%% + %d bp" % (SOFR, i["spread_bp"])
    return D["default_rate_pct"][i["holder"]], "default for %s [E]" % i["holder"]


def empty():
    return {"on": 0.0, "after": 0.0, "unmapped": 0.0, 2027: {k: 0.0 for k in KEYS}, 2028: {k: 0.0 for k in KEYS},
            "miso_g1": {2027: 0.0, 2028: 0.0}, "outside": {2027: 0.0, 2028: 0.0}}


def inst_eval(i, sites=None):
    assert abs(sum(i["sites"].values()) - 1.0) < 1e-9, i["id"]
    b = empty(); reg = {}
    for sk, w in i["sites"].items():
        se = (SITES if sites is None else sites)[sk]
        split = {k: float(v) for k, v in i["years"].items()} if "years" in i else se["split_raw"]
        assert abs(sum(split.values()) - 1.0) < 1e-9, (i["id"], sk, split)
        amt = i["size_b"] * w
        assert set(split) <= {"on", "2027", "2028", "after_2028", "unmapped"}, (i["id"], split)
        b["on"] += amt * split.get("on", 0.0)
        b["after"] += amt * split.get("after_2028", 0.0)
        b["unmapped"] += amt * split.get("unmapped", 0.0)
        for y in YEARS:
            sh = split.get(str(y), 0.0)
            if sh:
                gm = se["gm"][y]
                assert gm, (i["id"], sk, y)
                for k, v in gm.items():
                    b[y][k] += amt * sh * v
                if se["region"] == "MISO":
                    b["miso_g1"][y] += amt * sh * gm.get("1", 0.0)
                if i.get("outside_first_power", 0) > 2028:          # an outside date after 2028: all of the year's part is late
                    b["outside"][y] += amt * sh * sum(v * rate(k, y, "mid") for k, v in gm.items())
        reg[se["region"]] = reg.get(se["region"], 0.0) + amt
    tot = b["on"] + b["after"] + b["unmapped"] + sum(sum(b[y].values()) for y in YEARS)
    assert abs(tot - i["size_b"]) < 1e-6, (i["id"], tot)
    return b, reg


def late_of(b, miso_cap=False, outside=False):
    out = {}
    for y in YEARS:
        out[y] = {}
        for c in CASES:
            v = sum(b[y][k] * (1.0 - rate(k, y, c)) for k in KEYS)
            if miso_cap:
                v += b["miso_g1"][y] * rate("1", y, c) * (1.0 - MISO_CAP[y])
            if outside and c == "mid":
                v += b["outside"][y]
            out[y][c] = v
    return out


def add(a, b):
    a["on"] += b["on"]; a["after"] += b["after"]; a["unmapped"] += b["unmapped"]
    for y in YEARS:
        for k in KEYS:
            a[y][k] += b[y][k]
        a["miso_g1"][y] += b["miso_g1"][y]; a["outside"][y] += b["outside"][y]


def show(b):
    """Rounded view of a bucket set: $B on by end-2026, by year and grade, and unmapped."""
    def yr(y):
        g = {("2" if k in ("2g", "2o") else k): 0.0 for k in KEYS}
        for k in KEYS:
            g["2" if k in ("2g", "2o") else k] += b[y][k]
        return {"total": hround(sum(b[y].values()), 2), **{"grade_" + k: hround(v, 2) for k, v in g.items()}}
    t = b["on"] + b["after"] + b["unmapped"] + sum(sum(b[y].values()) for y in YEARS)
    return {"total_b": hround(t, 2), "on_by_end_2026_b": hround(b["on"], 2), "y2027_b": yr(2027), "y2028_b": yr(2028),
            "after_2028_b": hround(b["after"], 2), "unmapped_b": hround(b["unmapped"], 2)}


def r2(d):
    return {str(y): {c: hround(v, 2) for c, v in d[y].items()} for y in d}


_PHASES = {}


def builder_views(i, s, b):
    """Two readings for an instrument with one site [E]: the back-test's on-time rate for the site's kind of builder, and the site
    ledger's own expectation for a phase that the company dates. Returns the views, the instrument's 2027 dollars and their late part
    at the builder's rate (both unrounded)."""
    views = {}; due27 = sum(b[2027].values()); late27 = 0.0
    sk = list(i["sites"])[0]
    if s.get("builder") and due27 > 0:                    # the reading at the on-time record of this kind of builder
        if not _PHASES:
            _PHASES.update({x["id"]: x for x in load("sites/out/ontime_backtest.json")["phases"]})
        bb = BT_BUILDER[s["builder"]]; rb = bb["posterior"]["mean"]
        assert abs(b[2027]["1"] - due27) < 1e-9, (i["id"], "the builder reading needs an all-grade-1 year")
        own = [_PHASES[x] for x in s.get("builder_phases", [])]
        assert all(x["grade"] == "1" and x["builder"] == s["builder"] for x in own), sk
        late27 = due27 * (1.0 - rb)
        views["builder_rate_case"] = dict(builder=s["builder"], grade_1_phases=bb["n"], on_time_rate_posterior=hround(rb, 3),
                                          late_2027_b=hround(due27 * (1.0 - rb), 2), late_share_of_2027_due=hround(1.0 - rb, 3),
                                          own_grade_1_phases=len(own), own_on_time=hround(sum(x["on_time"] for x in own), 2),
                                          basis=s["builder_basis"])
    nm = [n for n in s["rows"] if ROWS[n]["kind"] == "company-dated phase" and ROWS[n]["expected_2027_mw_after_slips"] not in ("", None)]
    if nm and len(nm) == len(s["rows"]) and due27 > 0:   # the ledger's own expectation for a phase that the company dates
        e = sum(float(ROWS[n]["expected_2027_mw_after_slips"]) for n in nm); a = sum(mw(n, 2027) for n in nm)
        assert 0 < e <= a, sk
        views["ledger_slip_view"] = dict(plan_2027_mw=hround(a), expected_2027_mw_after_slips=hround(e), on_time_share=hround(e / a, 3),
                                         late_2027_b=hround(due27 * (1.0 - e / a), 2), late_share_of_2027_due=hround(1.0 - e / a, 3),
                                         basis=("The site ledger's own expectation for this company-dated phase, from the lab-chain ledger's phase "
                                                "date and slip range (sites/out/site_ledger.tsv, expected_2027_mw_after_slips) [E]. The map's "
                                                "grade-1 rate is the average of its class; a step dated late in the year has less room."))
    return views, due27, late27


carry_in = dict(RT["carry_in"], backtest=BT["carry_in"])
inst_out = []; groups = {"all": empty(), "site": empty(), "chips": empty()}; holders = {}; regions = {}
carry = {y: 0.0 for y in YEARS}; carry_g = {"site": {y: 0.0 for y in YEARS}, "chips": {y: 0.0 for y in YEARS}}
carry_bt = {y: 0.0 for y in YEARS}
builder_in = dict(ids=[], due=0.0, late=0.0)       # instruments in the totals whose site names its kind of builder (WP152)
for i in D["instruments"]:
    b, reg = inst_eval(i)
    lt = late_of(b); cp, cb = coupon(i)
    end28 = {c: lt[2027][c] * (1.0 - carry_in[c]) + lt[2028][c] for c in CASES}
    for y in YEARS:
        carry[y] += lt[y]["mid"] * cp / 100.0; carry_g[i["collateral"]][y] += lt[y]["mid"] * cp / 100.0
        carry_bt[y] += lt[y]["backtest"] * cp / 100.0
    add(groups["all"], b); add(groups[i["collateral"]], b)
    holders.setdefault(i["holder"], empty()); add(holders[i["holder"]], b)
    for k, v in reg.items():
        regions[k] = regions.get(k, 0.0) + v
    inst_out.append(dict(id=i["id"], name=i["name"], borrower=i["borrower"], kind=i["kind"], collateral=i["collateral"], holder=i["holder"],
                         size_b=i["size_b"], date=i["date"], price=i["price"], tenant=i["tenant"], backstop=i["backstop"], sites=i["sites"],
                         label=i["label"], coupon_pct=cp, coupon_basis=cb, **show(b), late_b=r2(lt),
                         late_at_end_2028_b={c: hround(v, 2) for c, v in end28.items()},
                         one_year_interest_on_late_mid_b={str(y): hround(lt[y]["mid"] * cp / 100.0, 3) for y in YEARS}))
    if i.get("closed"):                                   # an issue that came from the pending list: the date of its closing
        inst_out[-1]["closed"] = i["closed"]; inst_out[-1]["closing_basis"] = i["closing_basis"]
    s1 = D["sites"][list(i["sites"])[0]] if len(i["sites"]) == 1 else {}
    if s1.get("builder"):                                 # ... and the two readings that the pending list gave it
        views, d27, l27 = builder_views(i, s1, b)
        inst_out[-1].update(views); builder_in["ids"].append(i["id"]); builder_in["due"] += d27; builder_in["late"] += l27


def summary(b):
    s = show(b); lt = late_of(b); lc = late_of(b, miso_cap=True); lo = late_of(b, outside=True)
    due = {y: sum(b[y].values()) for y in YEARS}
    s["late_b"] = r2(lt)
    s["late_share_of_due"] = {str(y): {c: hround(lt[y][c] / due[y], 3) if due[y] else None for c in CASES} for y in YEARS}
    s["late_at_end_2028_b"] = {c: hround(lt[2027][c] * (1.0 - carry_in[c]) + lt[2028][c], 2) for c in CASES}
    s["late_with_model_miso_cap_b"] = r2(lc)
    s["late_mid_with_outside_dates_b"] = {str(y): hround(lo[y]["mid"], 2) for y in YEARS}
    s["grade_1_share_of_due"] = {str(y): hround(b[y]["1"] / due[y], 3) if due[y] else None for y in YEARS}
    s["on_or_grade_1_share"] = hround((b["on"] + b[2027]["1"] + b[2028]["1"]) / (b["on"] + b["after"] + b["unmapped"] + due[2027] + due[2028]), 3)
    s["miso_grade_1_b"] = {str(y): hround(b["miso_g1"][y], 2) for y in YEARS}
    return s


def alt_grade_case():
    """Sensitivity [E]: the late debt of a site's instruments if the site's power evidence had the grade mix of `alt_grade_mix`
    (the reading before a re-grade). With `owner_plan`, a cross-check of the loan's GPU count against the owner's MW."""
    out = {}
    for sk, s in D["sites"].items():
        am = s.get("alt_grade_mix")
        if not am:
            continue
        se = SITES[sk]
        rows = []
        for i in D["instruments"]:
            w = i["sites"].get(sk)
            if not w:
                continue
            assert "years" not in i and abs(w - 1.0) < 1e-9, i["id"]
            b0, _ = inst_eval(i); lt0 = late_of(b0)
            b = empty()
            for y in YEARS:
                sh = se["split_raw"].get(str(y), 0.0)
                if not sh:
                    continue
                mix = {k: float(v) for k, v in am[str(y)].items()} if str(y) in am else se["gm"][y]
                assert abs(sum(mix.values()) - 1.0) < 1e-9 and set(mix) <= set(KEYS), (sk, y, mix)
                for k, v in mix.items():
                    b[y][k] += i["size_b"] * sh * v
            lt = late_of(b)
            due = sum(sum(b0[y].values()) for y in YEARS)
            assert abs(due - sum(sum(b[y].values()) for y in YEARS)) < 1e-9 and due > 0, i["id"]
            rows.append(dict(id=i["id"], due_2027_2028_b=hround(due, 2), late_b=r2(lt), late_now_b=r2(lt0),
                             late_mid_share_of_2027_2028_due=hround(sum(lt[y]["mid"] for y in YEARS) / due, 3),
                             late_mid_share_of_2027_2028_due_now=hround(sum(lt0[y]["mid"] for y in YEARS) / due, 3)))
        o = dict(alt_grade_mix=am, grade_mix_now={str(y): {k: hround(v, 4) for k, v in se["gm"][y].items()} for y in YEARS},
                 instruments=rows, basis=s["alt_basis"])
        op = s.get("owner_plan")
        if op:
            b1 = op["tracker_building_1"]
            left = op["tenant_contract_mw"] - op["billing_mw_at_2026_09_30"]
            it_mw = b1["it_mw"] + left
            gpus = it_mw * b1["gpus"] / float(b1["it_mw"])
            o["owner_plan_check"] = dict(left_to_deliver_mw=hround(left), site_it_mw=hround(it_mw),
                                         it_kw_per_gpu_in_building_1=hround(1000.0 * b1["it_mw"] / b1["gpus"], 2),
                                         gpus_at_that_density=hround(gpus), loan_gpus=op["loan_gpus"],
                                         it_kw_per_loan_gpu_in_the_rest=hround(1000.0 * left / op["loan_gpus"], 2),
                                         ratio_to_loan_gpus=hround(gpus / op["loan_gpus"], 3),
                                         on_share_by_it_mw=hround(b1["it_mw"] / float(it_mw), 3),
                                         on_share_in_the_split=hround(se["split_raw"].get("on", 0.0), 3),
                                         owner_date=op["owner_date"], loan_draws_end=op["loan_draws_end"], label=op["label"])
            if op.get("builder"):
                bb = BT_BUILDER[op["builder"]]
                rb = bb["posterior"]["mean"]                      # grade-1 phases of this kind of builder that came on in their year
                rws = []
                for i in D["instruments"]:
                    if not i["sites"].get(sk):
                        continue
                    b0, _ = inst_eval(i)
                    g1 = b0[2027]["1"]; due = sum(b0[2027].values())
                    assert due > 0 and abs(g1 - due) < 1e-9, (i["id"], "the builder reading needs an all-grade-1 year")
                    rws.append(dict(id=i["id"], late_2027_b=hround(g1 * (1.0 - rb), 2), late_share_of_2027_due=hround(1.0 - rb, 3)))
                o["builder_rate_case"] = dict(builder=op["builder"], grade_1_phases=bb["n"], on_time_share_raw=hround(bb["share_on_time"], 3),
                                              late_within_12_months_share_raw=hround(bb["share_late_le_12m"], 3),
                                              on_time_rate_posterior=hround(rb, 3), instruments=rws, basis=op["builder_basis"])
        out[sk] = o
    return out


def shortfall_case():
    """Stress case [E]: a utility's own filed capacity shortfall falls on the site's grid load of that year (the grade-2 grid part)."""
    out = {}
    for sk, s in D["sites"].items():
        ps = s.get("plan_shortfall")
        if not ps:
            continue
        se = SITES[sk]; site_mw = float(ps["site_mw"])
        grid_mw = {y: se["split_raw"].get(str(y), 0.0) * se["gm"][y].get("2g", 0.0) * site_mw for y in YEARS}
        weak_mw = {y: se["split_raw"].get(str(y), 0.0) * (se["gm"][y].get("3", 0.0) + se["gm"][y].get("4", 0.0)) * site_mw for y in YEARS}
        weak_late = {y: se["split_raw"].get(str(y), 0.0) * site_mw * sum(se["gm"][y].get(k, 0.0) * (1.0 - rate(k, y, "mid")) for k in ("3", "4"))
                     for y in YEARS}
        hit_mw = {y: min(float(ps["mw"].get(str(y), 0.0)), grid_mw[y]) for y in YEARS}
        rows = []
        for i in D["instruments"]:
            w = i["sites"].get(sk)
            if not w:
                continue
            assert "years" not in i, i["id"]
            b, _ = inst_eval(i); lt = late_of(b)
            amt = i["size_b"] * w
            late = {y: lt[y]["mid"] + amt * hit_mw[y] / site_mw * rate("2g", y, "mid") for y in YEARS}
            due = sum(sum(b[y].values()) for y in YEARS)
            rows.append(dict(id=i["id"], late_mid_b={str(y): hround(lt[y]["mid"], 2) for y in YEARS},
                             late_b={str(y): hround(v, 2) for y, v in late.items()},
                             late_2027_2028_b=hround(sum(late.values()), 2), due_2027_2028_b=hround(due, 2),
                             late_share_of_2027_2028_due=hround(sum(late.values()) / due, 3),
                             late_mid_share_of_2027_2028_due=hround(sum(lt[y]["mid"] for y in YEARS) / due, 3)))
        out[sk] = dict(site_mw=hround(site_mw), plan_position_mw=ps.get("position_mw"), shortfall_mw={str(y): ps["mw"].get(str(y), 0) for y in YEARS},
                       grid_step_mw={str(y): hround(v) for y, v in grid_mw.items()},
                       shortfall_on_grid_step_mw={str(y): hround(v) for y, v in hit_mw.items()},
                       weak_step_mw={str(y): hround(v) for y, v in weak_mw.items()},
                       weak_step_late_mid_mw={str(y): hround(v) for y, v in weak_late.items()},
                       instruments=rows, basis=ps["basis"])
    return out


def pending_case():
    """Priced issues with no closing on record [E]: the same map, reported apart and kept out of every total."""
    PD = D.get("pending")
    if not PD or not PD.get("instruments"):
        return {}
    assert not set(PD["sites"]) & set(D["sites"]), "a pending site key is also a site key"
    ps = {k: site_eval(k, PD["sites"]) for k in PD["sites"]}
    both = dict(SITES); both.update(ps)

    def size(b):
        return b["on"] + b["after"] + b["unmapped"] + sum(sum(b[y].values()) for y in YEARS)
    tot = empty(); add(tot, groups["all"]); pend = empty(); reg = dict(regions); hold = {}
    rows = []; due27_all = 0.0; late27_builder = 0.0
    for i in PD["instruments"]:
        assert len(i["sites"]) == 1, i["id"]
        sk = list(i["sites"])[0]; s = PD["sites"][sk]
        b, rg = inst_eval(i, both); lt = late_of(b); cp, cb = coupon(i)
        add(tot, b); add(pend, b)
        for k, v in rg.items():
            reg[k] = reg.get(k, 0.0) + v
        hold[i["holder"]] = hold.get(i["holder"], 0.0) + i["size_b"]
        row = dict(id=i["id"], name=i["name"], borrower=i["borrower"], kind=i["kind"], collateral=i["collateral"], holder=i["holder"],
                   size_b=i["size_b"], date=i["date"], price=i["price"], status=i["status"], closing_expected=i["closing_expected"],
                   tenant=i["tenant"], backstop=i["backstop"], sites=i["sites"], label=i["label"], coupon_pct=cp, coupon_basis=cb,
                   **show(b), late_b=r2(lt),
                   late_at_end_2028_b={c: hround(lt[2027][c] * (1.0 - carry_in[c]) + lt[2028][c], 2) for c in CASES})
        views, due27, l27 = builder_views(i, s, b)
        row.update(views); due27_all += due27; late27_builder += l27
        rows.append(row)
    base = size(groups["all"]); pt = size(pend)
    hb = {k: dict(now=hround(size(holders[k]) if k in holders else 0.0, 2), with_pending=hround((size(holders[k]) if k in holders else 0.0) + v, 2))
          for k, v in hold.items()}
    return dict(about=PD["about"], rule=PD["rule"],
                sites={k: {kk: vv for kk, vv in v.items() if kk not in ("split_raw", "gm")} for k, v in ps.items()},
                instruments=rows,
                pending_totals=dict(instruments=len(rows), **summary(pend)),
                with_pending=dict(instruments=len(D["instruments"]) + len(rows), **summary(tot),
                                  by_region_b={k: hround(v, 2) for k, v in sorted(reg.items(), key=lambda x: -x[1])},
                                  miso_share_of_total=hround(reg.get("MISO", 0.0) / (base + pt), 3),
                                  miso_share_of_total_now=hround(regions.get("MISO", 0.0) / base, 3),
                                  holder_total_b=hb,
                                  builder_rate_2027=dict(
                                      instruments=builder_in["ids"] + [r["id"] for r in rows],
                                      due_2027_b=hround(builder_in["due"] + due27_all, 2), late_2027_b=hround(builder_in["late"] + late27_builder, 2),
                                      late_share_of_2027_due=(hround((builder_in["late"] + late27_builder) / (builder_in["due"] + due27_all), 3)
                                                              if builder_in["due"] + due27_all else None),
                                      basis=("The same reading for the pending issues and for the instruments in the totals whose site names its "
                                             "kind of builder [E]."))),
                builder_rate_2027=dict(due_2027_b=hround(due27_all, 2), late_2027_b=hround(late27_builder, 2),
                                       late_share_of_2027_due=hround(late27_builder / due27_all, 3) if due27_all else None,
                                       basis="The pending issues' 2027 dollars at the back-test's on-time rate of their kind of builder [E]."))


tot = groups["all"]
top = sorted(inst_out, key=lambda x: -(x["late_b"]["2027"]["mid"] + x["late_b"]["2028"]["mid"]))
dep = CI["idle_chips"]["dep_rate"]
chip_late = late_of(groups["chips"])
idle27 = CB["views"]["base_rates"]["cases"]["mid"]["idle_chips"]["2027"]["mean_economic_carry_b"]
idle27_base = CB["views"]["base_rates"]["cases"]["base"]["idle_chips"]["2027"]["mean_economic_carry_b"]
flu = sum(i["size_b"] for i in D["instruments"] if set(i["sites"]) & {"river_bend", "lake_mariner", "barber_lake"})
by_site = {}
for i in inst_out:
    for sk, w in i["sites"].items():
        by_site[sk] = hround(by_site.get(sk, 0.0) + i["size_b"] * w, 3)

OUTD = dict(
    as_of=D["as_of"],
    about=("WP15 (WORKPLAN row 38; 2026-12-18): named AI debt of 2025-2026 by site and by the evidence grade of the site's power in 2027 and "
           "2028, and the part that is late at the on-time base rates. $B of principal at closing (facility size for delayed-draw loans). "
           "A grade applies to the year in which the site's power steps: 'on by end-2026' is power that the site ledger has switched on by "
           "the end of 2026. Late = the share of a grade's power that is not switched on in its year (1 - on-time rate). The grades and "
           "rates are estimates [E]; the instruments are facts [F] or secondary facts [F2], as labelled in the input."),
    inputs=[IN, "sites/out/site_ledger.tsv", "sites/out/site_ledger.json", "sites/inputs/arrival_base_rates.json", "sites/out/ontime_backtest.json", "supply/credit/out/credit_balance.json",
            "supply/credit/inputs/credit_inputs.json"],
    rates={str(y): {c: {k: hround(rate(k, y, c), 4) for k in KEYS} for c in CASES} for y in YEARS},
    carry_in=carry_in, miso_model_cap={str(y): hround(v, 3) for y, v in MISO_CAP.items()},
    sites={k: {kk: vv for kk, vv in v.items() if kk not in ("split_raw", "gm")} for k, v in SITES.items()},
    debt_by_site_b=by_site,
    instruments=inst_out,
    totals=dict(all=summary(tot), site=summary(groups["site"]), chips=summary(groups["chips"]),
                by_holder={k: summary(v) for k, v in holders.items()},
                by_region_b={k: hround(v, 2) for k, v in sorted(regions.items(), key=lambda x: -x[1])},
                by_region_share={k: hround(v / (tot["on"] + tot["after"] + tot["unmapped"] + sum(sum(tot[y].values()) for y in YEARS)), 3)
                                 for k, v in sorted(regions.items(), key=lambda x: -x[1])}),     # from the unrounded dollars (WP152)
    top_late_mid=[dict(id=x["id"], name=x["name"], size_b=x["size_b"], late_2027_mid_b=x["late_b"]["2027"]["mid"],
                       late_2028_mid_b=x["late_b"]["2028"]["mid"], late_at_end_2028_mid_b=x["late_at_end_2028_b"]["mid"]) for x in top[:8]],
    interest_on_late_debt_mid_b=dict(total={str(y): hround(v, 2) for y, v in carry.items()},
                                     site={str(y): hround(v, 2) for y, v in carry_g["site"].items()},
                                     chips={str(y): hround(v, 2) for y, v in carry_g["chips"].items()},
                                     basis="One year of interest on the debt whose power is late in its year, at the instrument's coupon (mid rates) [E]."),
    interest_on_late_debt_backtest_b=dict(total={str(y): hround(v, 2) for y, v in carry_bt.items()},
                                          basis="As interest_on_late_debt_mid_b, at the back-test rates of sites/out/ontime_backtest.json [E]."),
    gpu_collateral=dict(late_gpu_debt_b=r2(chip_late), dep_rate=dep,
                        value_lost_one_year_floor_b={str(y): [hround(chip_late[y]["mid"] * d, 2) for d in dep] for y in YEARS},
                        basis=("Chips that wait for power lose value at the credit model's depreciation rate (low, mid, high) and earn no rent. The floor "
                               "takes the chips' value as equal to the late debt (loan-to-value 100%); at a lower loan-to-value the loss in dollars is larger [E].")),
    compare_idle_chip_cost=dict(idle_chip_cost_2027_mid_mean_b=idle27, idle_chip_cost_2027_model_power_mean_b=idle27_base,
                                named_debt_interest_on_late_2027_mid_b=hround(carry[2027], 2),
                                ratio=hround(carry[2027] / idle27, 3),
                                basis="The cost of idle chips (depreciation and financing of all chips that wait, supply/credit/out/credit_balance.json, views.base_rates) against one year of interest on the named debt whose power is late."),
    utility_plan_shortfall=shortfall_case(),
    alt_grade_case=alt_grade_case(),
    pending=pending_case(),
    builder_rate_2027=dict(instruments=builder_in["ids"], due_2027_b=hround(builder_in["due"], 2), late_2027_b=hround(builder_in["late"], 2),
                           late_share_of_2027_due=hround(builder_in["late"] / builder_in["due"], 3) if builder_in["due"] else None,
                           basis=("Instruments in the totals whose one site names its kind of builder (issues that came from the pending list): "
                                  "their 2027 dollars at the back-test's on-time rate of that kind of builder [E]. With the pending issues: "
                                  "pending.with_pending.builder_rate_2027.")),
    cross_checks=dict(fluidstack_sites_named_debt_b=hround(flu, 3), epoch_fluidstack_loans_b=15.2,
                      note=("Epoch AI counts about $15.2B of loans by five companies for the Fluidstack / Anthropic campuses. The named debt at the three "
                            "Fluidstack sites in the ledger is part of it; the rest is at sites the ledger does not hold (for example Hut 8 Beacon Point).")),
    checks=dict(instruments=len(inst_out), total_b=hround(sum(i["size_b"] for i in D["instruments"]), 3),
                buckets_b=hround(tot["on"] + tot["after"] + tot["unmapped"] + sum(sum(tot[y].values()) for y in YEARS), 3),
                pending_instruments=len(D.get("pending", {}).get("instruments", [])),
                pending_total_b=hround(sum(i["size_b"] for i in D.get("pending", {}).get("instruments", [])), 3)),
)
assert abs(OUTD["checks"]["total_b"] - OUTD["checks"]["buckets_b"]) < 1e-3
os.makedirs(os.path.dirname(P(OUT)), exist_ok=True)
with open(P(OUT), "w") as f:
    json.dump(OUTD, f, indent=1, ensure_ascii=False)
    f.write("\n")

A = OUTD["totals"]["all"]
print("named debt $B", A["total_b"], "| on by end-2026", A["on_by_end_2026_b"], "| 2027", A["y2027_b"], "| 2028", A["y2028_b"], "| after 2028", A["after_2028_b"], "| unmapped", A["unmapped_b"])
print("late mid with outside dates", A["late_mid_with_outside_dates_b"])
print("late $B", A["late_b"], "| share", A["late_share_of_due"], "| end-2028", A["late_at_end_2028_b"])
print("with MISO cap", A["late_with_model_miso_cap_b"], "| on or grade 1", A["on_or_grade_1_share"], "| MISO g1", A["miso_grade_1_b"])
for g in ("site", "chips"):
    S = OUTD["totals"][g]
    print(g, S["total_b"], "on", S["on_by_end_2026_b"], "27", S["y2027_b"]["total"], "28", S["y2028_b"]["total"], "late", S["late_b"], "end28", S["late_at_end_2028_b"])
for k, v in OUTD["totals"]["by_holder"].items():
    print("holder", k, v["total_b"], "on", v["on_by_end_2026_b"], "27", v["y2027_b"], "28", v["y2028_b"]["total"], "late mid", {y: v["late_b"][y]["mid"] for y in v["late_b"]})
print("regions", OUTD["totals"]["by_region_b"])
for x in OUTD["top_late_mid"]:
    print("top", x)
print("interest", OUTD["interest_on_late_debt_mid_b"]["total"], OUTD["interest_on_late_debt_mid_b"]["site"], OUTD["interest_on_late_debt_mid_b"]["chips"])
print("interest at the back-test rates", OUTD["interest_on_late_debt_backtest_b"]["total"])
print("gpu", OUTD["gpu_collateral"]["late_gpu_debt_b"], OUTD["gpu_collateral"]["value_lost_one_year_floor_b"])
print("compare", OUTD["compare_idle_chip_cost"])
print("fluidstack", OUTD["cross_checks"]["fluidstack_sites_named_debt_b"], "| MISO cap", OUTD["miso_model_cap"])
for k, v in SITES.items():
    print("site", k, v["adds_mw"], v["split"], v["grade_mix"])
for x in inst_out:
    if "closed" in x:
        print("closed", x["id"], x["closed"], x["size_b"], "27", x["y2027_b"], "28", x["y2028_b"], "late", x["late_b"],
              x.get("builder_rate_case", {}).get("late_2027_b"), x.get("ledger_slip_view", {}).get("late_2027_b"))
print("builder reading in the totals", OUTD["builder_rate_2027"])
PN = OUTD["pending"]
if PN:
    for x in PN["instruments"]:
        print("pending", x["id"], x["size_b"], "27", x["y2027_b"], "28", x["y2028_b"], "late", x["late_b"], x.get("builder_rate_case", {}).get("late_2027_b"),
              x.get("ledger_slip_view", {}).get("late_2027_b"))
    WP_ = PN["with_pending"]
    print("with pending", WP_["instruments"], WP_["total_b"], "27", WP_["y2027_b"]["total"], "28", WP_["y2028_b"]["total"], "late", WP_["late_b"],
          "| MISO share", WP_["miso_share_of_total_now"], "->", WP_["miso_share_of_total"], "| regions", WP_["by_region_b"], "| holders", WP_["holder_total_b"])
    print("builder reading with pending", WP_["builder_rate_2027"])
