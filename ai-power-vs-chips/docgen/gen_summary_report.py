#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Summary report for the investor: one self-contained HTML file.

Usage:  python3 -I docgen/gen_summary_report.py [out_dir]      (default: report/)
Output: <out_dir>/ai_power_vs_chips_summary.html

The numbers come from the model outputs (gap model, ledger, rent, memory, credit, lab chains, audit,
catalog). They are rounded half-up on the stored values. The sentences are in this script. Facts that the
models do not hold (positioning rules, conversion factors, dated releases) are copied from the working doc.
Run it again after any model re-run; docgen/render_report_pdf.js makes the PDF copy.
"""
import html
import json
import os
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
AS_OF = "20 December 2026"
DOC = "https://claude.ai/artifact/R99aBXCYACC5Cx6ohLAihD"
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December")


def iso_long(d):
    """2026-12-19 -> 19 December 2026 (WP82: dates read from output files)."""
    return "%d %s %s" % (int(d[8:10]), MONTHS[int(d[5:7]) - 1], d[:4])


def iso_span(a, b):
    """2026-12-07, 2026-12-18 -> 7 to 18 December 2026 (WP102: footer dates read from output files)."""
    if a == b:                     # WP150: one date, not a span ("30 to 30 December")
        return iso_long(a)
    if a[:7] == b[:7]:
        return "%d to %s" % (int(a[8:10]), iso_long(b))
    return "%s to %s" % (iso_long(a), iso_long(b))


def J(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


G = J("model/results/gap_results_v4.json")
SL = J("sites/out/site_ledger.json")          # named-site ledger (sites/site_ledger.py)
EV27 = SL["evidence_2027"]                    # evidence grades of the 2027 power number
EV28 = SL["evidence_2028"]                    # evidence grades of the 2028 power number
_SE8 = EV28["grid_by_region"]["SERC"]          # Georgia Power dates SERC's 2028 grid hookups (load by the winter of 2028/29)
_SE8_THR = _SE8["model_2027_gw"] + _SE8["no_named_site_mw"] / 1000.0
_SE8_LOW = (EV28["grades"]["1"]["total_gw"] + EV28["grades"]["2"]["total_gw"] - _SE8["no_named_site_mw"] / 1000.0) / SL["breakeven_2028"]["base_gw"]
_ER8 = EV28["grid_by_region"]["ERCOT"]         # ERCOT's verified Batch Zero base load dates ERCOT's 2028 grid hookups (load in the 2028 study year)
_ER8_THR = _ER8["model_2027_gw"] + _ER8["no_named_site_mw"] / 1000.0
_ER8_LOW = (EV28["grades"]["1"]["total_gw"] + EV28["grades"]["2"]["total_gw"] - _ER8["no_named_site_mw"] / 1000.0) / SL["breakeven_2028"]["base_gw"]
_TX8 = EV28["texas"]; _TXC = {c["id"]: c for c in _TX8["freeze_cases"]}   # Texas share of 2028 power and the freeze cases (sites/texas_freeze.py)
assert _TX8["chances_from"], "run sites/texas_freeze.py, then sites/site_ledger.py, before this report"
def _txr(cid): return _TXC[cid]["chance_chips_limit"]["reconciled"]
_BR = SL["on_time_base_rates"]; assert _BR, "run sites/arrival_rates.py, then sites/site_ledger.py, before this report"
_BRC = {c["id"]: c for c in _BR["cases"]}     # on-time base rates by evidence grade (sites/arrival_rates.py; WORKPLAN row 36)
def _brp(cid, y): return _BRC[cid]["power_gw"][str(y)]
def _brc(cid, y, k="reconciled_chip_mix"): return _BRC[cid][f"chance_chips_limit_{y}"][k]
def _brr(y): return f"{hu(_brp('low', y), 1)}{NDASH}{hu(_brp('high', y), 1)}"
def _vsb(v, lo, hi): return "below" if v < lo else ("above" if v > hi else "at")
_CBR = J("supply/credit/out/credit_balance.json")["views"].get("base_rates")   # credit at on-time base rates (WORKPLAN row 37)
assert _CBR, "run sites/arrival_rates.py, then supply/credit/build_credit.py, before this report"
def _cic(cid, y): return _CBR["cases"][cid]["idle_chips"][str(y)]["mean_economic_carry_b"]   # idle-chip carry, $B mean
def _ccx(cid, g, i=1): return _CBR["cases"][cid]["idle_chips_by_holder"]["2027"][g]["economic_carry_pct_of_capex"][i]   # % of 2027 capex
_DS = J("supply/credit/out/debt_by_site.json")     # named AI debt by site and power evidence (supply/credit/debt_by_site.py; WORKPLAN row 38)
_JG = {y: sorted(m, key=lambda g: -m[g])[0] for y, m in _DS["sites"]["jupiter"]["grade_mix"].items()}   # main grade of Jupiter's power by year (WP137)
JUP_GRADE = f"grade {_JG['2027']}" if _JG["2027"] == _JG["2028"] else f"grade {_JG['2027']} for 2027 and grade {_JG['2028']} for 2028"
_DSA, _DSS = _DS["totals"]["all"], _DS["totals"]["site"]
_DSJ = {i["id"]: i for i in _DS["instruments"]}["jupiter_loan"]
_DSJ_LATE = _DSJ["late_b"]["2027"]["mid"] + _DSJ["late_b"]["2028"]["mid"]
_DS_MISO = _DS["totals"]["by_region_share"]["MISO"]          # a stored share, rounded once from the unrounded dollars (WP152)
_BT = J("sites/out/ontime_backtest.json")     # back-test of the on-time base rates with named projects (sites/ontime_backtest.py; WORKPLAN row 39)
_MX = J("recon/out/mix_check.json")           # 2027 grid / hybrid / on-site split against Rystad and PJM's preview (recon/mix_check.py; WP30)
CHN = J("chain/out/chain.json")               # the chip chain, wafers to tokens, 2025-2030 (chain/build_chain.py; WP31)
SB = J("supply/standby/out/standby_balance.json")  # standby generators made against needed, 2026-2030 (WP32)
PB = J("supply/standby/out/pjm_backup_check.json")  # a PJM backup rule on the same draws; DOE's 2026 orders to PJM (WP43)
VLK = J("supply/grid/out/valley_link_check.json")   # Valley Link's new dates and a Dominion-zone hookup hold, 2029-2030 (WP45)
RMC = J("supply/grid/out/room_2029_2030.json")   # the room in 2029-2030 and the PJM 2029/30 auction rule (WP46)
RSK = J("supply/grid/out/risks_2029_2030.json")  # named 2029-2030 risks and cases the other way (WP47)
NUMW = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}
GS = J("supply/gas/out/gas_balance.json")          # gas burned for US AI power against EIA and outside views (WP32)
SC = J("supply/screen/out/screen.json")             # local moratoriums on the model's draws, China's mineral deadlines, screen (WP33)
SK = J("supply/screen/out/shocks.json")             # shock ladder: named power shocks alone and together against the room (WP34)
SO = J("supply/screen/inputs/screen_inputs.json")["state_orders"]   # state orders on new large loads and the 2027 sessions: hand-kept facts (WP151)
assert "backtest" in _BRC, "run sites/ontime_backtest.py, then sites/arrival_rates.py and sites/site_ledger.py, before this report"
_BTG = _BT["by_grade"]
_BT23 = (_BTG["2o"]["on_time"] + _BTG["3"]["on_time"], _BTG["2o"]["n"] + _BTG["3"]["n"])   # grades 2 on-site and 3: phases on time, phases
_OV8 = sorted(o["mid_gw"] for o in EV28["outside_views"])     # the outside views of 2028 power that make the median, on our basis
LEDGER = J("catalog/out/bottleneck_ledger.json")["rows"]
R = J("supply/rent/out/rent_balance_raw.json")  # WP76: raw values, so each shown number is rounded once
D = J("supply/dram/out/dram_balance.json")
HBB = J("supply/hbm/out/hbm_balance.json")   # HBM balance (WS3): the chip-tool screen row (WP122)
HSC = J("supply/hbm/out/hbm_slip_check.json")   # HBM room if the tool shortage stops the 2028 HBM adds (WP123)
HGR = J("supply/hbm/out/hbm_gap_run.json")   # the 2028 HBM slip inside the model's own draws (WP124)
TSL = J("supply/dram/out/tool_slip_check.json")   # the chip-tool slip through the memory balance to Micron (WP125)
TPC = J("supply/dram/out/tool_price_check.json")   # the 2028 DRAM price response to the chip-tool slip (WP126)
A = J("catalog/out/audit_2027_2028.json")
_HY = J("supply/bridge_to_grid/out/hybrid_check_ercot.json")   # on-site plant beside a grid hookup (ERCOT survey; supply/bridge_to_grid/check_hybrid_ercot.py)
_HYT = {c["case"]: c for c in A["tornado"]}
assert all(c in _HYT for c in ("hybrid_ercot", "hybrid_us_x2", "hybrid_us_flat")), "run model/gap_model_v4.py, then catalog/build_audit_2027_2028.py, before this report"
C = J("supply/credit/out/credit_balance.json")
MC = J("supply/credit/out/market_check.json")
GR = J("supply/credit/out/gpu_rent_check.json")      # GPU rents against a rented GB300's break-even (supply/credit/gpu_rent_check.py; WP58)
GRI = J("supply/credit/inputs/gpu_rent_inputs.json")
BK = J("supply/money/out/backlog_check.json")      # the five cloud sellers' backlog against our money (supply/money/backlog_check.py; WP59)
LP = J("supply/money/out/lab_payer_check.json")    # the labs' compute bills against their plans (supply/money/lab_payer_check.py; WP60)
FC = J("supply/money/out/funding_check.json")      # the five big cloud buyers' capex against their cash flow and funding room (supply/money/funding_check.py; WP61)
MLD = J("supply/money/out/money_ladder.json")     # the money tests together, beside the power shocks (supply/money/money_ladder.py; WP62)
FB = J("supply/optics/out/fiber_check.json")      # fiber, cable and connectivity against the AI build, 2026-2028 (supply/optics/fiber_check.py; WP63)
FG = J("supply/optics/out/fiber_gap_run.json")    # the fiber test inside the gap model's 20 reconciliation worlds, 2027-2029 (supply/optics/fiber_gap_run.py; WP64)
OSR = J("recon/out/one_sided_run.json")    # the items not in the call, run together on the gap model's draws (recon/one_sided_run.py; WP129)
TSR = J("recon/out/two_sided_run.json")    # both sides together: the chip-side items with the named power shocks (recon/two_sided_run.py; WP130)
TSC = {c["id"]: c for c in TSR["cases"]}
TEV = TSR["even_points_gw"]
MS = J("supply/dram/out/street_check.json")     # memory makers: the Street and the share price against our memory path (supply/dram/street_check.py; WORKPLAN row 46)     # market prices against our map (supply/credit/market_check.py; WORKPLAN row 45)
TS = J("supply/power_street/out/turbine_check.json")      # turbine makers: what the share prices pay for, against our turbine path (supply/power_street/turbine_check.py; WP68)
TSI = J("supply/power_street/inputs/turbine_street.json")  # its hand-kept inputs (prices, records, outlooks)
IP = J("supply/power_street/out/ipp_check.json")           # PJM plant owners: what the share prices pay for, against the rent model's PJM capacity path (supply/power_street/ipp_check.py; WP70)
IPI = J("supply/power_street/inputs/ipp_street.json")      # its hand-kept inputs (prices, guides, PJM facts, plant sales)
R30 = IP["result_2029_30"]                                  # PJM's 2029/30 result of 22 December 2026 against the reading rule (WP132)
R30Y = [x for x in RMC["auction"]["shortfalls"] if x["id"] == "result"][0]   # the same shortfall in years of PJM data-center growth
NV = J("supply/power_street/out/nvda_check.json")          # Nvidia: what the share price pays for, against our money path (supply/power_street/nvda_check.py; WP71)
NVI = J("supply/power_street/inputs/nvda_street.json")     # its hand-kept inputs (price, results, guide, Street EPS, signals)
AV = J("supply/power_street/out/avgo_check.json")          # Broadcom: what the share price pays for, against our money path (supply/power_street/avgo_check.py; WP73)
AVI = J("supply/power_street/inputs/avgo_street.json")     # its hand-kept inputs (price, results, guides, outlooks, Street EPS, financing, signals)
VR = J("supply/power_street/out/vrt_check.json")           # Vertiv: what the share price pays for, against the rent model's cooling-gear link (supply/power_street/vrt_check.py; WP75)
VRI = J("supply/power_street/inputs/vrt_street.json")      # its hand-kept inputs (price, results, guides, frame, Street targets, signals)
BOOK = J("supply/power_street/out/book_check.json")          # one view across the checked names: the buyer's return at today's price, by world, against one 10% hurdle (supply/power_street/book_check.py; WP77)
_PD = sorted(v["price_date"] for v in BOOK["names"].values())   # share-price dates of the ten checked names (footer; WP102)
SG = J("supply/dram/out/signals_check.json")     # memory signals of 17-18 December against our memory path (supply/dram/signals_check.py; WP48)
CH = J("supply/chains/out/chains_balance.json")
U = J("supply/us_share/out/us_share_balance.json")
CAT = J("catalog/out/catalog.json")
RC = J("recon/out/recon.json")                # test against outside reports (recon/build_recon.py)
_SC = J("rebuild/out/seed_check.json")["summary"]   # the call's numbers on ten other seeds (rebuild/seed_check.py; WP115)
_LC = J("rebuild/out/link_check.json")   # the call at other links between the model's draws (rebuild/link_check.py; WP116)
assert all(_LC["reproduces_stored"].values()) and not _LC["summary"]["direction_changes"], "the link check changed a call: read rebuild/out/link_check.md"
_LC_CP = sorted({s["rho_cp"] for s in _LC["settings"]}); _LC_YR = sorted({s["rho_years"] for s in _LC["settings"]})
_LC_GO = sorted({s["implied_links"]["grid_onsite"] for s in _LC["settings"] if s["family"] in ("stored", "grid-onsite")})
_OCR = J("rebuild/out/ontime_check.json")   # the on-time rows and the break-evens on the same seeds and links (rebuild/ontime_check.py; WP117)
_OC = _OCR["summary"]
assert all(_OC["own_run_reproduces"].values()) and _OC["records_match"] and not _OC["failed"] and not _OC["other_files_changed"] \
    and _OC["odds_direction_holds"], "the on-time check failed or changed a call: read rebuild/out/ontime_check.md"
_OC_LM = _OC["largest_move"]
_SCR = J("rebuild/out/seed_check.json")["rows"]   # each number on each seed, as the doc shows it (WP115)
_OL = J("rebuild/out/other_links_check.json")   # the call at the gap model's other links (rebuild/other_links_check.py; WP118)
assert all(_OL["reproduces_stored"].values()) and not _OL["stores_not_from_raw"] and not _OL["summary"]["direction_changes"], \
    "the other-links check changed a call or failed: read rebuild/out/other_links_check.md"
_PL = J("rebuild/out/pair_links_check.json")   # the call with the three links of the link check moved together (rebuild/pair_links_check.py; WP119)
assert all(_PL["reproduces_stored"].values()) and _PL["reproduces_link_check"]["same"] and not _PL["stores_not_from_raw"] \
    and not _PL["summary"]["direction_changes"], "the pair-links check changed a call or failed: read rebuild/out/pair_links_check.md"
_ESD = J("rebuild/out/end_seed_check.json")   # the call on the seed check's ten seeds at the two ends of the links' ranges (rebuild/end_seed_check.py; WP121)
assert _ESD["summary"]["reproduces_pair_links"] and not _ESD["summary"]["direction_changes"] \
    and not _ESD["summary"]["band_direction_changes"], "the end-seed check failed or changed a call: read rebuild/out/end_seed_check.md"
GB_AMPLE = J("supply/power_street/out/guide_book.json")["display"]["points"]["ample_signpost"]["guide_sum_b"]   # $B
_BL = J("rebuild/out/book_links_check.json")   # every line of the run order at the two ends: credit, rent and the book (rebuild/book_links_check.py; WP120)
_BLE = {e["name"]: e for e in _BL["summary"]["ends"].values()}
_BLR = {r["name"]: r["result"] for r in _BL["runs"]}
_BL_GEN, _BL_SIDE = "docgen/gen_summary_report.py", ["recon/one_sided_run.py", "recon/two_sided_run.py"]   # this report; the two side runs of the reconciliation (WP149)
assert set(_BLE) == {"narrow", "wide"} and not _BL["summary"]["any_group_change"] and all(
    e["call_equal_to_pair_links"][0] == e["call_equal_to_pair_links"][1] and not e["band_changes"]
    and e["failed_lines"] in ([_BL_GEN], _BL_SIDE + [_BL_GEN]) for e in _BLE.values()), \
    "the book-links check changed the call, a group or the band, or a line failed that the text does not name: read rebuild/out/book_links_check.md"
# WP149: the ends at which the two side runs stopped, on tests of their own that hold at our links (the tests are changed
# since, so that both run at the ends). The text says why they stopped, so the stored error lines are checked. Each state
# has its own wording: no end (the record of 2026-12-21), one end, both ends
_BL_STOP = [n for n in ("narrow", "wide") if _BLE[n]["failed_lines"] != [_BL_GEN]]
for _n in _BL_STOP:
    _f = {x["script"]: x["run_again"]["last_error_line"] for x in _BLR[_n]["rebuild"]["failed_lines"]}
    assert _f[_BL_SIDE[0]].startswith("AssertionError: ('small_sites_fiber', '") \
        and _f[_BL_SIDE[1]] == "AssertionError: ('inside_view', '2026')", "the WP149 text names the tests at which the two side runs stop"
_BL_END_T = {"narrow": "the end with a strong chip\u2013power link", "wide": "the end with no chip\u2013power link"}
# the wording below is for one record only: both ends, on the commit before the change to the tests
assert not _BL_STOP or (len(_BL_STOP) == 2 and _BL["commit"].startswith("3ca01c9") and _BL["date_utc"] == "2026-12-31"), \
    "the two side runs stopped again in a later record of the book-links check: the WP149 text does not cover it"
_BL_STOP_T = "" if not _BL_STOP else (
    " At %s, two side runs stopped on tests of their own that hold at our links: the items not in the call, run together, "
    "and both sides together (the test against outside reports, above). No number of credit, rent or the book reads them. "
    "The record is of the scripts before a change to two tests of the first run; with the change, both runs finish at both ends "
    "(run once by hand, not stored)."
    % "both ends")
_LAB = {"base": "Chips are the limit: base model", "reconciled": "Chips are the limit: outside views weighted in"}


def _span(vals):
    """Shown values as the doc shows a range: one value, or the lowest to the highest."""
    v = sorted(set(vals), key=lambda s: float(s.rstrip("%").replace(MINUS, "-")))
    if len(v) == 1:
        return v[0]
    return (v[0].rstrip("%") if v[-1].endswith("%") else v[0]) + NDASH + v[-1]


def _row1(rows, label, year):
    r = [x for x in rows if x["group"] == "call table" and x["label"] == label and x["year"] == year]
    assert len(r) == 1, (label, year)
    return r[0]


def _sc_span(key, year):
    """A call share on our seed and the ten others, as the doc shows it."""
    r = _row1(_SCR, _LAB[key], year)
    return _span([r["ours"]["shown"]] + [s["shown"] for s in r["seeds"].values()])


def _ol_span(key, year):
    """A call share over the other-links runs, as the doc shows it."""
    return _span([a["shown"] for a in _row1(_OL["rows"], _LAB[key], year)["at"].values()])


def _pl_span(key, year):
    """A call share over the pair-links runs, as the doc shows it."""
    return _span([a["shown"] for a in _row1(_PL["rows"], _LAB[key], year)["at"].values()])


def _es_span(key, year):
    """A call share over the end-seed runs (our seed and the ten others at each end), as the doc shows it."""
    ends = _row1(_ESD["rows"], _LAB[key], year)["ends"].values()
    return _span([e["own"]["shown"] for e in ends] + [x["shown"] for e in ends for x in e["seeds"].values()])


def _ol_share_move(years):
    """The largest move of a call-table share in the other-links runs, in points, over the given years."""
    return max(max(x["largest_move"].values()) for x in _OL["rows"]
               if x["group"] == "call table" and x["unit"] == "share" and x["year"] in years)


assert all(all(x["within_seed_noise"].values()) for x in _OL["rows"]
           if x["group"] == "call table" and x["year"] in ("2027", "2028")), "an other link moves a 2027-2028 call number outside the seed noise"
_LC_SHARE = max(_LC["summary"][k]["move"] for k in _LC["summary"] if k.startswith("largest_move_call_table_share_"))
_LC_GW = max(_LC["summary"][k]["move"] for k in _LC["summary"] if k.startswith("largest_move_call_table_gw_"))
_OL_GW = max(_OL["summary"][f]["largest_move_call_table_gw"]["move"] for f in _OL["families"])
_ANY_SHARE = max(_LC_SHARE, _ol_share_move(("2026", "2027", "2028", "2029", "2030")))
_PL_GW = max(_PL["summary"][k]["move"] for k in _PL["summary"] if k.startswith("largest_move_call_table_gw_"))   # as shown
_PL_SHARE = max(_PL["summary"][k]["move"] for k in _PL["summary"] if k.startswith("largest_move_call_table_share_"))
_PL_REC = _PL["summary"]["largest_move_reconciled_any_run"]
_SC_OURS = {(x["group"], x["label"], x["year"]): x["ours"]["shown"] for x in _SCR}   # each number at our seed and links, as shown
_ES_GW = max(abs(float(v["shown"].replace("\u2212", "-")) - float(_SC_OURS[(x["group"], x["label"], x["year"])].replace("\u2212", "-")))
             for x in _ESD["rows"] if x["group"] == "call table" and x["unit"] == "GW"
             for e in x["ends"].values() for v in [e["own"], *e["seeds"].values()])   # GW, as shown, against ours (as the other rows)


def _bl(path, side="run"):
    """One number of the book-links record at both ends ([narrow, wide]); side "commit" gives our links (equal at both)."""
    out = []
    for n in ("narrow", "wide"):
        d = _BLR[n]
        for k in path:
            d = d[k]
        out.append(d[side])
    if side == "commit":
        assert out[0] == out[1], (path, out)
        return out[0]
    return out


def _bl_oc(year):
    """The on-time share (mid case, reconciled chip mix) at the two ends, as the doc shows it: lowest to highest; checked
    to reach past the on-time check's own range on at least one side, as the text says."""
    v = [_BLR[n]["ontime"]["numbers"][f"Chips are the limit at on-time base rates (back-test), reconciled chip mix | mid case | {year}"]["run"]
         for n in ("narrow", "wide")]
    v = sorted(v, key=lambda x: float(x.rstrip("%")))
    lo, hi = (float(x.rstrip("%")) for x in _OC["odds_range"][f"mid case, {year}"])
    assert float(v[0].rstrip("%")) <= lo and float(v[1].rstrip("%")) >= hi and (float(v[0].rstrip("%")) < lo or float(v[1].rstrip("%")) > hi)
    return v[0].rstrip("%") + "\u2013" + v[1]


_BL_RET = max(e["largest_return_move"]["points"] for e in _BLE.values())       # points of a return, base path or weighted
_BL_RENT = max(e["rent_pool_largest_move_b"] for e in _BLE.values())            # $B, the rent pool's P50
# WP149: Broadcom's return weighted over the four worlds, with the rent kept, at our links and at the ends. A sentence
# only when an end puts it on the other side of the hurdle (two decimals: the stored 4-decimal fractions as percents)
_BL_AV = {n: _BLR[n]["book"]["names"]["avgo"]["weighted_kept"] for n in ("narrow", "wide")}
_BL_AVK = {n: _BLR[n]["book"]["shown"]["avgo"]["kept_pct"] for n in ("narrow", "wide")}   # our path, rent kept: [commit, run], as shown
# WP150: is the record's book the book now? When prices moved after the record, the record's findings are of the earlier
# book: the text says so, and what it carries over to the book now is marked as an inference. Each state has its wording
_BL_BN = _BLR["narrow"]["book"]["names"]
assert all(_BLR["wide"]["book"]["names"][i][m]["commit"] == _BL_BN[i][m]["commit"]
           for i in _BL_BN for m in ("k0", "kept", "weighted_k0", "weighted_kept"))
_BL_SAME_BOOK = all(_BL_BN[i]["k0"]["commit"] == BOOK["names"][i]["k0"] and _BL_BN[i]["kept"]["commit"] == BOOK["names"][i]["kept"]
                    for i in BOOK["names"])
assert BOOK["names"]["avgo"]["group"] == "does_not_clear" and all(v[0] == v[1] for v in _BL_AVK.values())
assert not _BL_SAME_BOOK or _BL_AV["narrow"]["commit"] == _BL_AV["wide"]["commit"] == BOOK["names"]["avgo"]["weighted"]["kept"]
_BL_AV_OVER = [n for n in ("narrow", "wide") if (_BL_AV[n]["run"] >= BOOK["hurdle"]) != (_BL_AV[n]["commit"] >= BOOK["hurdle"])]
_p2 = lambda x: f"{Decimal(str(x)) * 100:.2f}"            # a stored 4-decimal fraction as a percent with two decimals


def _bl_wk(i):
    """WP150: a name's return weighted over the four worlds with the rent kept: now, in the record, and the record's moves at
    the two ends in points (from the shown two-decimal percents)."""
    rec = _BL_BN[i]["weighted_kept"]["commit"]
    mv = sorted(Decimal(_p2(_BLR[n]["book"]["names"][i]["weighted_kept"]["run"])) - Decimal(_p2(rec)) for n in ("narrow", "wide"))
    now = Decimal(_p2(BOOK["names"][i]["weighted"]["kept"]))
    return {"now": now, "rec": Decimal(_p2(rec)), "mv": mv, "low": now + mv[0], "high": now + mv[1]}


def _bl_book_lead():
    """WP150: the lead of the book part of the links paragraph."""
    if _BL_SAME_BOOK:
        return " The book does not change:"
    pds = sorted(set(x["price_date"] for x in BOOK["display"]["rows"]))
    # the earlier book's price dates are not in the record: the words below are for this record only
    assert len(pds) == 1 and _BL["commit"].startswith("3ca01c9") and pds[0] == "2026-12-30"
    return (f" The record is of the book before the closes of {_ts_date(pds[0])} went in (prices of 16 to 28 December), and the "
            f"ends are not run again on the new prices. In the record the book does not change:")


def _bl_av_t():
    """The sentence on Broadcom's weighted return at the ends (empty when no end crosses the hurdle)."""
    if not _BL_SAME_BOOK:
        return _bl_new_book_t()
    if not _BL_AV_OVER:
        return ""
    assert _BL_AV["narrow"]["commit"] < BOOK["hurdle"], "the WP149 sentence is written for a return below the hurdle at our links"
    p2 = lambda x: f"{Decimal(str(x)) * 100:.2f}%"
    at = " and ".join("%s at %s" % (p2(_BL_AV[n]["run"]), _BL_END_T[n]) for n in _BL_AV_OVER)
    return (f" Broadcom{RSQ}s return weighted over the four worlds, with the rent kept, is {p2(_BL_AV['narrow']['commit'])} at our links and {at}: "
            f"the links decide on which side of the {pc(BOOK['hurdle'])} hurdle it falls. Its group is set on our path "
            f"({hu(_BL_AVK['narrow'][0], 1)}% with the rent kept) and does not change.")


def _bl_new_book_t():
    """WP150: what the record of the links' ends says about the book now, when the prices moved after it. Two parts: the
    names whose group-deciding return is within the record's largest move of the hurdle, and the two weighted returns
    with the rent kept that sit near the hurdle. Every number is read from the record and the book; the carry-over to the
    new prices is called an inference in the text."""
    h, reach = BOOK["hurdle"], _BL_RET / 100.0
    order = [x["id"] for x in BOOK["display"]["rows"]]
    near = [(i, m) for i in order for m in ("k0", "kept") if abs(BOOK["names"][i][m] - h) <= reach + 1e-12]
    assert near and all(m == "k0" for _, m in near), near          # the wording below: returns with no rent after the path
    for i, m in near:      # the same in all four worlds now, and unmoved at both ends in the record
        assert BOOK["names"][i]["weighted"][m] == BOOK["names"][i][m]
        assert all(_BLR[n]["book"]["names"][i][m]["move"] == 0.0 for n in ("narrow", "wide")), (i, m)
    nm = lambda i: BOOK["names"][i]["name"]
    andl = lambda xs: xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
    words = {1: "one name sits", 2: "two names sit", 3: "three names sit"}[len(near)]
    t1 = (f" On the new prices {words} within {hu(_BL_RET, 2)} points of the hurdle on the return that sets the group: "
          f"{andl([f'{nm(i)} ({_p2(BOOK["names"][i][m])}% with no rent after the path)' for i, m in near])}. "
          f"These returns are the same in all four worlds and did not move at either end in the record, so the prices set "
          f"these groups, not the links (an inference: the ends are not run on these prices).")
    nv, av = _bl_wk("nvda"), _bl_wk("avgo")
    hp = Decimal(str(h)) * 100
    assert _BL_AV_OVER == ["narrow"] and av["rec"] < hp and nv["rec"] < hp          # the record: Broadcom's crossed at one end
    assert nv["low"] > hp and av["low"] > hp and nv["now"] > hp and av["now"] > hp   # now: both above at both ends, if moved alike
    assert all(BOOK["names"][i]["group"] == "does_not_clear" for i in ("nvda", "avgo"))
    sgd = lambda d: (MINUS if d < 0 else "+") + f"{abs(d):.2f}"
    row = {x["id"]: x for x in BOOK["display"]["rows"]}
    t2 = (f" Weighted over the four worlds with the rent kept, Nvidia earns {nv['now']:.2f}% and Broadcom {av['now']:.2f}% at our "
          f"links on the new prices ({nv['rec']:.2f}% and {av['rec']:.2f}% in the record, where one end put Broadcom{RSQ}s above "
          f"the hurdle). In the record the links moved the two returns by {sgd(nv['mv'][0])} to {sgd(nv['mv'][1])} and "
          f"{sgd(av['mv'][0])} to {sgd(av['mv'][1])} points. At that size both stay above the {pc(h)} hurdle at both ends, "
          f"Broadcom{RSQ}s by {av['low'] - hp:.2f} points (an inference): read both as about {pc(h)}. Neither sets a group: the "
          f"groups are set on our path ({hu(row['nvda']['kept_pct'], 1)}% and {hu(row['avgo']['kept_pct'], 1)}% with the rent kept).")
    return t1 + t2


def _bl_av_note():
    """One sentence for Broadcom's note (empty when no end crosses the hurdle): the weighted return at the two ends."""
    if not _BL_SAME_BOOK:
        av = _bl_wk("avgo")
        hp = Decimal(str(BOOK["hurdle"])) * 100
        assert av["low"] > hp
        sgd = lambda d: (MINUS if d < 0 else "+") + f"{abs(d):.2f}"
        return (f" The check of the links{RSQ} ends, made before these prices went in, moved this k = 1 return by "
                f"{sgd(av['mv'][0])} to {sgd(av['mv'][1])} points: read it as about {pc(BOOK['hurdle'])} (section 8).")
    if not _BL_AV_OVER:
        return ""
    p2 = lambda x: f"{Decimal(str(x)) * 100:.2f}%"
    lo, hi = sorted(_BL_AV[n]["run"] for n in ("narrow", "wide"))
    assert lo < BOOK["hurdle"] <= hi, "the WP149 note is written for ends on both sides of the hurdle"
    return (f" At the two ends of the links{RSQ} ranges the k = 1 return is {p2(lo)} and {p2(hi)}: the links decide on which "
            f"side of the {pc(BOOK['hurdle'])} hurdle it falls (section 8).")


_BL_C8 = ["credit", "sets_expected_cost_b", "reconciled", "2028", "total_mean_from_groups_b"]   # idle cost, outside views weighted in
_BL_O8 = ["idle_odds_reconciled", "end_2028 chips above 20 GW"]
_BL_T = {k: (_BLE["narrow"]["guide_turns"][k], _BLE["wide"]["guide_turns"][k]) for k in ("turn_2027_central", "turn_2028_central")}
_BL_B27 = {n: _BLE[n]["guide_b_2027"] for n in ("narrow", "wide")}
_BL_CP = {r["name"]: r["rho_cp"] for r in _BL["runs"]}
_BL_OCGW = max(abs(float(x["run"]) - float(x["commit"])) for n in ("narrow", "wide")
               for k, x in _BLR[n]["ontime"]["numbers"].items() if k.startswith("Power switched on"))   # GW, as shown
_BL_W27 = _BL_B27["narrow"]["rows_at_or_above_half"]
assert all(b["turn"] is not None for b in _BL_B27.values()) and _BL_B27["wide"]["holds_to_grid_end"] \
    and not _BL_B27["narrow"]["holds_to_grid_end"] and len(_BL_W27["sums_at_or_above_half"]) == 1 \
    and _BL_CP["narrow"] > _BL_CP["wide"] == 0, "the WP120 text says reading B turns 2027 at both ends, in one band with a strong link"
assert _BLE["narrow"]["guide_book_checks_failed"] == ["the turns and our points are in order"] and not _BLE["wide"]["guide_book_checks_failed"] \
    and _BL_T["turn_2028_central"][0] > GB_AMPLE > _BL_T["turn_2028_central"][1], "the WP120 text says the ample signpost turns 2028 only at the wide end"
_ANY_REC = max(_LC["summary"]["largest_move_reconciled_any_link"],
               max(max(x["largest_move"].values()) for x in _OL["rows"] if x["label"] == _LAB["reconciled"] and x["group"] == "call table"))


def _lc_range(key):
    """A call share over the link check's settings, as the doc shows it: one value, or the lowest to the highest."""
    lo, hi = _LC["summary"]["call_share_shown_range"][key]
    return lo if lo == hi else lo.rstrip("%") + "\u2013" + hi


def _oc_range(key):
    """An on-time share over the on-time check's runs, as the doc shows it: one value, or the lowest to the highest."""
    lo, hi = _OC["odds_range"][key]
    return lo if lo == hi else lo.rstrip("%") + "\u2013" + hi


def _oc_shown(row_start, part, year):
    """A GW number of the on-time check over all its runs, as the call table shows it: one value, or the lowest to the highest."""
    r = [x for x in _OCR["rows"] if x["row"].startswith(row_start) and x["part"] == part and x["year"] == year]
    assert len(r) == 1, (row_start, part, year)
    v = sorted({a["shown"] for a in r[0]["at"].values()}, key=float)
    return v[0] if len(v) == 1 else v[0] + "\u2013" + v[-1]


def _oc_be(year):
    """The simple break-even over the on-time check's runs, as the call table shows it."""
    lo, hi = _OC["simple_break_even_range"][year]
    return lo if lo == hi else lo + "\u2013" + hi


RT = {t["id"]: t for t in RC["tests"]}
_GS = {y: next((r["mid"] for r in RT[f"power_{y}"]["rows"] if r["id"] == f"gs_us_{y}"), None) for y in (2027, 2028)}   # Goldman Sachs's US note of 2026-11-24
assert all(_GS.values()), "Goldman Sachs's US note is missing from recon/out/recon.json"
RB = RC["blends"]                            # the calls under four sets of weights
WB = J("recon/out/weights_breakeven.json")  # how far the world weights must move, and what a 2027 count does (recon/weights_breakeven.py; WP97)
_WBA = WB["part_a_weights"]
_WBP = WB["part_b_readings"]["power"]
_WBK = "%.2f" % WB["part_b_readings"]["s_m_central"]
_WB8 = _WBA["years"]["2028"]
_WBT = {y: _WBP["turn"][_WBK][y] for y in ("2027", "2028")}            # the count (GW, our basis) at which each year turns
_WBR = [min(_WBP["turn"][k]["2028"] for k in _WBP["turn"]), max(_WBP["turn"][k]["2028"] for k in _WBP["turn"])]
_WBL = _WBP["signposts"][_WBK]["low"]                                  # one count at the 23 GW signpost
_WBD = _WBP["predictive"][_WBK]
assert _WBA["years"]["2027"]["lean"] == "power" and _WB8["lean"] == "chips", "WP97 text assumes 2027 leans to power and 2028 to chips after the test"
CGR = J("recon/out/capex_guide_reading.json")  # the January capex guides as a reading (recon/capex_guide_reading.py; WP98)
_CGA, _CGB = CGR["turns"]["A"], CGR["turns"]["B"]
_CGT = {y: _CGA["s_g 0.05, face"][y]["turn"] for y in ("2027", "2028")}            # reading A (central): the guide sum ($B) at which each year turns
_CGE = {y: sorted(_CGA[f"s_g {s}, face"][y]["turn"] for s in ("0.03", "0.10")) for y in ("2027", "2028")}   # guide error 3% and 10%
_CGL = {y: _CGA["s_g 0.05, guides_10pct_low"][y]["turn"] for y in ("2027", "2028")}  # if the guides run 10% below the year's capex
_CGB8 = _CGB["s_g 0.05, face"]["2028"]["turn"]                                       # reading B (the bound): 2028 only
_CGB7 = [r["p_chips_bind_reading_b"]["2027"] for r in CGR["rows"]] + [r["p"] for r in CGR["p2027_low_scan_b"]]
_CGP = CGR["predictive"]
_CGW = {r["guide_sum_b"]: r for r in CGR["rows"]}
assert _CGT["2027"] == CGR["turn_2027_central"] and _CGT["2028"] == CGR["turn_2028_central"]
assert all(_CGB[k]["2027"]["turn"] is None for k in _CGB) and _CGB8 and max(_CGB7) < 0.5, "WP98 text assumes reading B turns 2028 but never 2027"
assert _CGT["2027"] < 1055 < 1100 < _CGT["2028"], "WP98 text assumes the $1,055B signpost and the consensus sit between the turns"
assert OSR["check"]["small_sites_and_fiber_raise_2027_and_2028"] is True and OSR["check"]["tool_slip_raises_2028"] is True, \
    "an item not in the call lowers a share at our links (the two flags are findings since WP149): read recon/out/one_sided_run.md"
assert CGR["rows"][0]["guide_sum_b"] == 800 and CGR["rows"][-1]["guide_sum_b"] == 1500
GB = J("supply/power_street/out/guide_book.json")  # what the January capex guides do to the book (supply/power_street/guide_book.py; WP99)
assert not GB["checks_failed"] and sorted(GB["movers"]) == ["avgo", "mu", "nvda"] and "micron_inside_worlds" in GB, "WP99/WP100 text assumes three moving names (in any order: the book ranks them; WP148), the WP100 Micron block and no failed check"

YEARS = [2026, 2027, 2028, 2029, 2030]
BASE = {r["year"]: r for r in G["base"]}
WGT = G["weighted"]                      # P(chips set the level), weighted view
WHO = {r["year"]: r for r in G["who_binds"]["weighted"]}
SCEN = G["scenarios"]
_NC = J("sites/out/nerc_check.json")      # NERC's dated area forecasts against the regional grid numbers (sites/nerc_check.py; WORKPLAN row 49)
assert (all(abs(_NC["bear"]["stored"][str(y)]["inside_view"] - WGT[str(y)]) < 1e-9 for y in (2027, 2028))
        and _NC["totals"]["2027"]["undated_regions"]["regions"] == ["SERC", "SPP", "WECC"]), "run sites/nerc_check.py after the gap model and recon, before this report"
_NCU = _NC["totals"]["2027"]["undated_regions"]; _NCB = {r["id"]: r for r in _NC["bear"]["runs"]}; _NCD = _NC["dc_part"]
_EM = J("gov/out/ercot_large_load_monthly.json")   # ERCOT's own monthly count of large load approved and drawn, 2026 (WP84; gov/ercot_moo.py)
_EMC, _EMN, _EMO = (_EM["model_check"][k] for k in ("ercot_count_2026", "approvals_needed_2027", "ours_gw"))
_ES = {c["id"]: c for c in J("gov/out/ercot_side_run.json")["cases"]}   # the same count and three 2027 cases through the gap model and the reconciliation (gov/ercot_side_run.py)
assert (all(_ES["base"]["years"][str(y)]["base_runs"] == BASE[y]["p_chips_bind"] for y in (2026, 2027, 2028))
        and all(abs(_ES["base"]["years"][str(y)]["reconciled"] - RB["reconciled"]["p_chips_bind"][str(y)]) < 0.0015 for y in (2026, 2027, 2028))
        and _EMO["2027"] == _ES["base"]["ercot_out"]["2027"][:3]), "run gov/ercot_side_run.py after the gap model and recon, before this report"
_EG = J("gov/out/ercot_gen_forecast.json")   # ERCOT's generation side rebuilt on its resource lists, and the room against our ERCOT path (WP85; gov/ercot_gen_forecast.py)
_EGM = _EG["model_check"]
assert all(_EGM["ours_gw"][y] == _EMO[y] for y in ("2026", "2027", "2028")), "run gov/ercot_gen_forecast.py after gov/ercot_moo.py, before this report"
_GI = J("gov/out/ercot_gis.json")   # ERCOT's interconnection queue project by project, last year's slips and the room to 2030 (WP86; gov/ercot_gis.py)
_GIM, _GIR = _GI["model_check"], _GI["rooms"]
_GIF = _GI["fate_ia_signed"]["due_by_2026_11"]["by_group"]["all"]
assert (all(_GIR[y]["our_new_load_mw"][p] == _EGM["our_new_load_by_summer_mw"][y][p] for y in ("2027", "2028") for p in ("p50", "p90"))
        and all(abs(_GIR[y]["list"]["reference_now"]["room_mw"] - _EGM["room_at_reference_margins"][y]["reference_now"]["room_mw"]) < 0.5 for y in ("2027", "2028"))
        and all(_GIR[y]["drifted"]["zero"]["covers"]["p90"] for y in ("2027", "2028", "2029", "2030"))
        and all(abs(_GIR[y]["drifted"]["reference_now"]["room_mw"] - _GIR[y]["our_new_load_mw"]["p50"]) < 250 for y in ("2028", "2029"))
        and _GIR["2030"]["drifted"]["reference_now"]["room_mw"] < _GIR["2030"]["our_new_load_mw"]["p50"] - 250), "run gov/ercot_gis.py after gov/ercot_gen_forecast.py, before this report"
_EP = J("gov/out/eia_pipeline.json")   # EIA-860M generation pipeline by region: on-time base rates and new plants against our data-center grid adds (WP87; gov/eia_pipeline.py)
_EPS = _EP["summary"]
_EPU = {h: _EP["expected"][h]["US (seven regions)"] for h in ("H1", "H2")}
_E86M = J("gov/out/eia_monthly.json")["firm_due"]   # EIA-860M month on month: the November 2026 list against the October list (WP135; gov/eia_monthly.py)
_EPG = J("supply/grid/out/grid_balance.json")["regions"]
assert (all(abs(_EPU[h]["dc_adds_p50_gw"] - sum(_EPG[r][y][1] for r in _EPG)) < 0.05 for h, y in (("H1", "2027"), ("H2", "2028")))
        and all(abs(_EPU[h]["net_added_mw"]["central"] / 1000 / _EPU[h]["dc_adds_p50_gw"] - _EPS["net_added_to_dc_p50"][h]) < 0.0005 for h in ("H1", "H2"))
        and all(_EP["expected"][h]["PJM"]["firm_listed_mw"] < 100 for h in ("H1", "H2"))
        and _EPS["on_time_share_due_12m_firm_not_started"] < 0.01), "run gov/eia_pipeline.py after the grid model, before this report"
_NM = J("gov/out/nerc_margins.json")   # NERC's 2025 reserve margins by region against our data-center grid path (WP88; gov/nerc_margins.py)
_NMS, _NMH = _NM["summary"], _NM["summary"]["hold"]
_NMF = {k: v["nerc"]["p50"] for k, v in _NMS["first_summer_short"].items()}   # first summer with no room at the reference margin, our P50 path, NERC's lists as printed
_PNL = J("gov/out/pjm_newer_lists.json")   # PJM's newer supply lists (EIA-860M October 2026, PJM's expedited track) against NERC's 2029-2030 PJM shortfall (WP91; gov/pjm_newer_lists.py)
_PNC = _PNL["cases"]
def _pns(k, y):   # GW short on our P50 path in summer y, case k of WP91, shown once
    return hu(-_PNC[k]["room_on_our_path_gw"][y]["p50"], 1)
assert (_PNC["nerc"]["room_on_our_path_gw"] == {y: _NM["regions"]["PJM"]["by_year"][y]["room_on_our_path_gw"]["nerc"] for y in ("2029", "2030")}
        and all(_PNC[k]["first_summer_short"] == {"p50": 2029, "p90": 2029} for k in ("listed", "rates", "listed_retire_late", "rates_retire_late"))
        and all(_PNC[k]["room_on_our_path_gw"]["2030"]["p50"] < -10 for k in ("listed", "rates"))
        and _PNC["listed"]["room_on_our_path_gw"]["2029"]["p50"] > _PNC["rates"]["room_on_our_path_gw"]["2029"]["p50"]), "re-read the WP91 sentences: gov/out/pjm_newer_lists.json moved"
_MSL = J("gov/out/miso_spp_newer_lists.json")   # MISO's and SPP's expedited projects and EIA's newer list against NERC's 2029-2030 shortfall (WP92; gov/miso_spp_newer_lists.py)
_MSC = _MSL["cases"]
_MS3 = ("listed", "rates", "rates_firm_only")    # the dated cases on NERC's retirements
def _msr(r, y, p, sign=1):   # "a-b" GW range over the three dated cases, region r, summer y, path p; each value shown once
    v = sorted(sign * _MSC[r][k]["room_on_our_path_gw"][y][p] for k in _MS3)
    return f"{hu(v[0], 1)}{NDASH}{hu(v[-1], 1)}"
assert (all(_MSC[r]["nerc"]["room_on_our_path_gw"][y][p] == _NM["regions"][r]["by_year"][y]["room_on_our_path_gw"]["nerc"][p] for r in ("MISO", "SPP") for y in ("2029", "2030") for p in ("p50", "p90"))
        and all(_MSC["MISO"][k]["first_summer_short"] == {"p50": None, "p90": 2030} for k in _MS3)
        and all(_MSC["SPP"][k]["first_summer_short"] == {"p50": None, "p90": None} for k in _MS3 + ("listed_retire_late", "rates_retire_late"))
        and all(_MSC["MISO"][k]["room_on_our_path_gw"]["2030"]["p50"] > 0.25 for k in _MS3)
        and all(_MSC["MISO"][k]["room_on_our_path_gw"]["2030"]["p90"] < -0.25 for k in _MS3)
        and _MSL["eia_oct_2026"]["MISO"]["not_started_share_of_new_firm_by_july_2030"] > 0.8 and _MSL["eia_oct_2026"]["SPP"]["not_started_share_of_new_firm_by_july_2030"] > 0.7), "re-read the WP92 sentences: gov/out/miso_spp_newer_lists.json moved"
_DH = J("gov/out/doe_held_units.json")   # units held open by DOE's emergency orders against the 2029-2030 room (WP101; gov/doe_held_units.py)
_DHC = _DH["cases"]
assert (all(_DHC["MISO"][a]["room_on_our_path_gw"] == _MSC["MISO"][b]["room_on_our_path_gw"] for a, b in (("as_dated", "listed"), ("at_rates", "rates")))
        and all(_DHC["PJM"][a]["room_on_our_path_gw"] == _PNC[b]["room_on_our_path_gw"] for a, b in (("as_dated", "listed"), ("at_rates", "rates")))
        and _DH["miso_coal_dated_2026_held_share"] > 0.99
        and _DHC["MISO"]["as_dated"]["room_on_our_path_gw"]["2030"]["p90"] < -1 < -0.5 < _DHC["MISO"]["as_dated_held"]["room_on_our_path_gw"]["2030"]["p90"] < 0
        and _DHC["PJM"]["as_dated_no_retire"]["room_on_our_path_gw"]["2030"]["p50"] < -5), "re-read the WP101 sentences: gov/out/doe_held_units.json moved"
assert (_NMS["areas_parsed"] == 23
        and all(_NMH["base"][y]["base_p"] == BASE[int(y)]["p_chips_bind"] and abs(_NMH["base"][y]["reconciled"] - RB["reconciled"]["p_chips_bind"][y]) < 0.0015 for y in ("2028", "2029", "2030"))
        and _NMF["PJM"] == 2029 and _NMF["MISO"] == 2030 and all(_NMF[k] is None for k in ("ERCOT", "SERC", "SPP", "WECC", "NY/NE"))
        and _NMS["ercot_margin_no_curtailment"]["2028"] < 0 < _NMS["ercot_margin_no_curtailment"]["2027"]), "run gov/nerc_margins.py after the grid model, the gap model and recon, before this report"


def _esp(cid, k="base_runs"):
    """The 2027 chance that chips are the limit in one ERCOT side-run case (base runs or reconciled)."""
    return _ES[cid]["years"]["2027"][k]


def _esl(k="base_runs"):
    """Points of the 2027 chance per GW of ERCOT data-center hookups in 2027 (slow to fast case)."""
    gw = _ES["count_2026_fast_2027"]["ercot_out"]["2027"][1] - _ES["count_2026_slow_2027"]["ercot_out"]["2027"][1]
    return (_esp("count_2026_fast_2027", k) - _esp("count_2026_slow_2027", k)) / gw * 100


def _egr(y, tag="zero"):
    """Room for new ERCOT load at the summer net peak, GW, on ERCOT's November 2026 resource list (WP85)."""
    return hu(_EGM["room_at_reference_margins"][y][tag]["room_mw"] / 1000, 1)


def _egc(y):
    """What the room to ERCOT's current reference margin covers of our new ERCOT load by the summer peak (WP85)."""
    r = _EGM["room_at_reference_margins"][y]["reference_now"]
    return "covers our P90" if r["covers_p90"] else "covers our P50, not our P90" if r["covers_p50"] else "does not cover our P50"


def _egm(y, case):
    """Summer net-peak reserve margin on ERCOT's November 2026 resource list, our rebuild (WP85)."""
    return _EG["rebuilt"]["dec2026"]["summer %s net" % y]["margin"][case]


def _gis30():
    """GW by which the room to ERCOT's reference margin falls short of our P50 new load in summer 2030 on last year's drift (WP86): the difference of the two shown values."""
    return hu(_q(_GIR["2030"]["our_new_load_mw"]["p50"] / 1000, 1) - _q(_GIR["2030"]["drifted"]["reference_now"]["room_mw"] / 1000, 1), 1)


def _ncdm():
    """The model's grid numbers as a share of the data-center part of NERC's 2027 growth, SERC and WECC."""
    a, b = (pc(_NCD[k]["2027"]["model_as_share"]) for k in ("SERC", "WECC"))
    return a if a == b else f"{a} and {b}"

MINUS, NDASH, TIMES, DOT = chr(0x2212), chr(0x2013), chr(0xD7), chr(0xB7)
HELLIP, RSQ, LDQ, RDQ = chr(0x2026), chr(0x2019), chr(0x201C), chr(0x201D)
E = html.escape


# ---------------------------------------------------------------- numbers (half-up) ----
def _q(x, nd):
    d = hq(Decimal(str(x)), Decimal(1).scaleb(-nd))
    return abs(d) if d == 0 else d


def hu(x, nd=0):
    d = _q(x, nd)
    return (MINUS if d < 0 else "") + f"{abs(d):,.{nd}f}"


def sg(x, nd=1):
    d = _q(x, nd)
    return (MINUS if d < 0 else "+" if d > 0 else "") + f"{abs(d):,.{nd}f}"


def _lvl_base_ok(i, key):
    """WP146: the book stores the move from the price to a level, so its base is the price. A sentence of the form
    'the price is N% above (or below) its level' has the level as its base. It may quote the stored move only when both
    bases give the same whole percent; this assert fails where they differ, and the sentence must then give the level's
    move from the price instead ('the level is N% below the price')."""
    n = BOOK["names"][i]
    P, L = Decimal(str(n["price"])), Decimal(str(n["lv"][key]))
    a_, b_ = hu(abs((L / P - 1) * 100), 0), hu(abs((P / L - 1) * 100), 0)
    r_ = [x for x in BOOK["display"]["rows"] if x["id"] == i][0]
    assert a_ == b_ == hu(abs(Decimal(str(r_["move_pct"][key]))), 0), (i, key, a_, b_, r_["move_pct"][key])
    return True


def share_word(k, word, lo, hi):
    """WP150: the words for a share of the rent. The fixed word of the state the sentence was written for (for example
    'about half' for 0.45-0.60) stays inside its own range; outside it the share is given as a percentage rounded once to
    the nearest 5% from the stored k."""
    k = Decimal(str(k))
    if Decimal(str(lo)) <= k <= Decimal(str(hi)):
        return word
    assert Decimal("0.1") < k < Decimal("0.9"), k
    return f"about {int(_q(k * 20, 0)) * 5}%"


def _nv_state():
    """WP148: Nvidia's price against our money path. 'at': the price pays for our P50 with about half of the 2030 rent kept
    ($119.22). 'above': it needs more than the 2030 rent kept for good, so a buyer earns less than the cost of equity even
    with the rent kept ($141.83). The fixed sentences of the Nvidia items exist for these two states only."""
    d = NV["display"]
    k, i, h = d["k_at_10pct"]["money"], d["irr_pct"]["money"], NV["valuation"]["hurdle"] * 100
    if 0.4 <= k <= 0.65 and i["k0"] < h <= i["k1"]:
        return "at"
    assert k > 1.25 and i["k1"] < h and d["k_reading_money"] == "more than the 2030 rent kept for good", (k, i)
    return "above"


def _nv_px():
    """WP148: the price facts of the Nvidia items, from the input and the book: the price, its date, the price before, the
    rise since (rounded once from the two stored prices), the walk-away level and the level's move from the price."""
    pr = NVI["company"]["price"]
    row = [x for x in BOOK["display"]["rows"] if x["id"] == "nvda"][0]
    assert pr["central"] == NV["display"]["price"] == row["price"] and pr["date"] == row["price_date"]
    out = {"date": _ts_date(pr["date"]), "walk": hu(row["levels"]["kept"], 0), "walk_move": row["move_pct"]["kept"],
           "buy_lo": hu(row["levels"]["worst_k0"], 0), "buy_hi": hu(row["levels"]["weighted_k0"], 0)}
    if "previous" in pr:
        out["prev"] = hu(Decimal(str(pr["previous"]["central"])), 2)
        out["prev_date"] = _ts_date(pr["previous"]["date"])
        out["rise"] = (Decimal(str(pr["central"])) / Decimal(str(pr["previous"]["central"])) - 1) * 100
    return out


def _nv_cell():
    """WP148: the Nvidia sentence of the positions table on the Decision page."""
    d = NV["display"]
    i = d["irr_pct"]["money"]
    rng = f"{hu(i['k0'], 1)}{NDASH}{hu(i['k1'], 1)}%"
    if _nv_state() == "at":
        return (f"At ${hu(d['price'], 2)} Nvidia{RSQ}s price already pays for our P50 money path, with about half of the 2030 rent "
                f"kept after 2030: a buyer earns {rng} a year on it, so our money view gives no short and only a small edge (section 4).")
    return (f"At ${hu(d['price'], 2)} Nvidia{RSQ}s price pays for more than our P50 money path with the 2030 rent kept for good "
            f"(k = {hu(d['k_at_10pct']['money'], 2)}): a buyer earns {rng} a year on it, below the {pc(NV['valuation']['hurdle'])} "
            f"cost of equity, so our money view gives no long and, on valuation alone, no short (section 4).")


def _nv_vs_av():
    """WP148: Nvidia against Broadcom on our money view, from the two checks' returns on our P50. 'nvda': Nvidia earns more
    at both ends. 'split': Nvidia earns more with no rent after our path and Broadcom more with the rent kept."""
    n, a = NV["display"]["irr_pct"]["money"], AV["display"]["irr_pct"]["money"]
    if n["k0"] > a["k0"] and n["k1"] > a["k1"]:
        assert _nv_state() == "at"
        return "nvda"
    assert n["k0"] > a["k0"] and n["k1"] < a["k1"] and _nv_state() == "above", (n, a)
    return "split"


def pc(x, nd=0):
    """Percent, half-up once. A whole-percent share on a rounding edge (x.5%)
    shows one decimal, so it does not read one point high (WP105)."""
    d = Decimal(str(x)) * 100
    if nd == 0 and abs(d) % 1 == Decimal("0.5"):
        return hu(d, 1) + "%"
    return hu(d, nd) + "%"


def spc(x, nd=1):
    return sg(Decimal(str(x)) * 100, nd) + "%"


def pce(x):
    """Percent, half-up, with one decimal when the value sits on a rounding edge (64.5%)."""
    d = Decimal(str(x)) * 100
    return hu(d, 1 if abs(d) % 1 == Decimal("0.5") else 0) + "%"


def hue(x):
    """Number, half-up, with one decimal when the value sits on a rounding edge (136.5)."""
    d = Decimal(str(x))
    return hu(d, 1 if abs(d) % 1 == Decimal("0.5") else 0)


def hue1(x):
    """Number, half-up, with one decimal; two when the value sits on a rounding edge (19.65)."""
    d = Decimal(str(x))
    return hu(d, 2 if (abs(d) * 10) % 1 == Decimal("0.5") else 1)


def dash(s):
    """En dash between two numbers, for ranges in text that comes from the JSON files. ISO dates (2026-11-24) keep their hyphens."""
    parts = re.split(r"(\b\d{4}-\d{2}-\d{2}\b)", s)
    return "".join(p if i % 2 else re.sub(r"(?<=\d)-(?=\d)", NDASH, p) for i, p in enumerate(parts))


def lbs(s):
    """Label chips for the bracket labels in (escaped) text that comes from the JSON files."""
    for a, b in (("[F, secondary]", "Fs"), ("[F]", "F"), ("[E]", "E"), ("[I]", "I"), ("[S]", "S")):
        s = s.replace(a, lb(b))
    return s


def rg(a, nd=1):
    lo, hi = a[0], a[-1]
    if _q(lo, nd) < 0 or _q(hi, nd) < 0:
        return f"{sg(lo, nd)} to {sg(hi, nd)}"
    return f"{hu(lo, nd)}{NDASH}{hu(hi, nd)}"


def bn(x):
    """$B with one decimal under 10, none above."""
    return hu(x, 1) if abs(float(x)) < 9.95 else hu(x, 0)


def bne(x):
    """As bn, but with one decimal when a value of 10 or more sits on a rounding edge (73.5), so it is not rounded twice."""
    return hu(x, 1) if abs(float(x)) < 9.95 else hue(x)


def lb(s):
    return f'<span class="lb">{s}</span>'


def table(head, rows, num=(), cls="", colw=None):
    cg = ""
    if colw:
        cg = "<colgroup>" + "".join(f'<col style="width:{w}">' for w in colw) + "</colgroup>"
    th = "".join(f'<th class="n">{c}</th>' if i in num else f"<th>{c}</th>" for i, c in enumerate(head))
    body = []
    for r in rows:
        if isinstance(r, str):                      # group header row
            body.append(f'<tr class="grp"><td colspan="{len(head)}">{r}</td></tr>')
            continue
        tds = []
        for i, c in enumerate(r):
            extra = ""
            if isinstance(c, tuple):
                c, extra = c
            k = ("n " if i in num else "") + extra
            tds.append(f'<td class="{k.strip()}">{c}</td>' if k.strip() else f"<td>{c}</td>")
        body.append("<tr>" + "".join(tds) + "</tr>")
    wide = "w5" if len(head) >= 5 else ("w4" if len(head) == 4 else "")
    cls = (cls + " " + wide).strip()
    return (f'<div class="tw"><table class="{cls}">{cg}<thead><tr>{th}</tr></thead><tbody>'
            + "".join(body) + "</tbody></table></div>")


def keep(t):
    """Mark a short table so that print does not split it over two pages."""
    return t.replace('<div class="tw">', '<div class="tw keep">', 1)


def legend(items):
    return ('<div class="legend">' + "".join(
        f'<span><i class="b-{c}"></i>{E(n)}</span>' for n, c in items) + "</div>")


def hit(x, y, w, h, tip, cls="hit"):
    t = E(tip, quote=True)
    a = E(tip.replace("|", "; "), quote=True)
    return (f'<rect class="{cls}" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'data-tip="{t}" tabindex="0" role="img" aria-label="{a}"/>')


# ---------------------------------------------------------------- chart 1: chips against power ----
def chart_gap():
    W, H = 880, 368
    ml, mr, mt, mb = 40, 10, 24, 84
    pw, ph = W - ml - mr, H - mt - mb
    ymax = 70.0

    def y(v):
        return mt + ph * (1 - v / ymax)

    band = pw / 5
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="US chip additions against usable power for AI, '
         f'2026 to 2030. The table below gives every value.">']
    for t in range(0, 71, 10):
        o.append(f'<line class="grid" x1="{ml}" x2="{W - mr}" y1="{y(t):.1f}" y2="{y(t):.1f}"/>')
        o.append(f'<text class="tick" x="{ml - 8}" y="{y(t) + 4:.1f}" text-anchor="end">{t}</text>')
    o.append(f'<line class="axis" x1="{ml}" x2="{W - mr}" y1="{y(0):.1f}" y2="{y(0):.1f}"/>')
    o.append(f'<text class="tick" x="{ml - 8}" y="{mt - 12}" text-anchor="end">GW</text>')
    for i, yr in enumerate(YEARS):
        r = BASE[yr]
        cx = ml + band * (i + 0.5)
        c, p, g = r["chip_us"], r["power_ai"], r["gap"]
        w = WGT[str(yr)]
        tip = "|".join([
            str(yr),
            f"{hu(c[1], 1)} GW {DOT} US chip additions ({rg(c)})",
            f"{hu(p[1], 1)} GW {DOT} usable power for AI ({rg(p)})",
            f"{sg(g[1], 1)} GW {DOT} gap, chips less power ({rg(g)})",
            f"{pce(w)} {DOT} runs in which chips set the level (weighted view of the model)",
            f"{pce(RB['reconciled']['p_chips_bind'][str(yr)])} {DOT} the same, after the test against outside reports"])
        o.append('<g class="yr">')
        o.append(f'<rect class="bandbg" x="{cx - band / 2 + 3:.1f}" y="{mt - 8}" width="{band - 6:.1f}" '
                 f'height="{ph + 8}" rx="6"/>')
        for a, cls, dx in ((c, "blue", -13), (p, "orange", 13)):
            x = cx + dx
            o.append(f'<rect class="f-{cls} rng" x="{x - 4:.1f}" y="{y(a[2]):.1f}" width="8" '
                     f'height="{y(a[0]) - y(a[2]):.1f}" rx="4"/>')
            o.append(f'<circle class="f-{cls} dot" cx="{x:.1f}" cy="{y(a[1]):.1f}" r="5.5"/>')
        if i == 0:
            o.append(f'<text class="dl" x="{cx - 9:.1f}" y="{y(c[2]) - 8:.1f}" text-anchor="end">Chips</text>')
            o.append(f'<text class="dl" x="{cx + 9:.1f}" y="{y(p[2]) - 8:.1f}" text-anchor="start">Power</text>')
        o.append(f'<text class="xl" x="{cx:.1f}" y="{y(0) + 23:.1f}" text-anchor="middle">{yr}</text>')
        o.append(f'<text class="xs" x="{cx:.1f}" y="{y(0) + 43:.1f}" text-anchor="middle">'
                 f'Gap {sg(g[1], 1)} GW</text>')
        o.append(f'<text class="xs" x="{cx:.1f}" y="{y(0) + 61:.1f}" text-anchor="middle">'
                 f'Chips set the level: {pce(w)}</text>')
        o.append(hit(cx - band / 2, mt - 8, band, H - mt + 4, tip))
        o.append("</g>")
    o.append("</svg>")
    return "".join(o)


# ---------------------------------------------------------------- chart 2: who sets the level ----
WHO_PARTS = [("power", "Power", "orange", "inw"),
             ("money", "Money (buyers’ budgets)", "blue", "inw"),
             ("substrates", "Substrates and T-glass", "aqua", "inw"),
             ("logic", "N3/N2 logic wafers", "yellow", "ink"),
             ("other", "Other chip links", "violet", "inw")]


def who_rows():
    out = []
    for yr in (2026, 2027, 2028):
        r = WHO[yr]
        d = {k: Decimal(str(r.get(k, 0.0))) for k in ("power", "money", "substrates", "logic")}
        d["other"] = sum(Decimal(str(r.get(k, 0.0))) for k in ("purchases", "hbm", "cowos", "chips_2026_supply"))
        out.append((yr, d))
    return out


def chart_who():
    W = 880
    x0, bw, bh, pitch, top = 52, 824, 28, 46, 4
    rows = who_rows()
    H = top + pitch * len(rows) - (pitch - bh) + 4
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Share of model runs in which each link sets US AI '
         f'additions, 2026 to 2028. The table below gives every value.">']
    for j, (yr, d) in enumerate(rows):
        yy = top + j * pitch
        o.append(f'<text class="xl" x="0" y="{yy + bh / 2 + 4.5:.1f}">{yr}</text>')
        vis = [(k, n, c, tc) for k, n, c, tc in WHO_PARTS if d[k] > 0]
        tot = sum(d[k] for k, _, _, _ in vis)
        usable = bw - 2 * (len(vis) - 1)
        x = float(x0)
        for k, n, c, tc in vis:
            w = float(d[k] / tot) * usable
            txt = pc(d[k], 1)
            tip = f"{yr} {DOT} {n}|{txt} of runs (weighted view)"
            o.append('<g class="seg">')
            o.append(f'<rect class="f-{c} v" x="{x:.1f}" y="{yy}" width="{max(w, 1.0):.1f}" height="{bh}" rx="4"/>')
            if w >= len(txt) * 7.4 + 14:
                o.append(f'<text class="{tc}" x="{x + 8:.1f}" y="{yy + bh / 2 + 4.5:.1f}">{txt}</text>')
            o.append(hit(x - 1, yy - 4, max(w, 1.0) + 2, bh + 8, tip))
            o.append("</g>")
            x += w + 2
    o.append("</svg>")
    return "".join(o)


# ---------------------------------------------------------------- stacked columns (shared) ----
def _col(o, x, w, y0, y1, cls, top_seg, tip):
    """One column segment from y1 (top) to y0 (bottom); rounded data-end on the top segment only."""
    h = max(y0 - y1, 0.8)
    o.append('<g class="seg">')
    if top_seg:
        r = min(4.0, h / 2, w / 2)
        o.append(f'<path class="f-{cls} v" d="M{x:.1f},{y0:.1f} L{x:.1f},{y1 + r:.1f} Q{x:.1f},{y1:.1f} '
                 f'{x + r:.1f},{y1:.1f} L{x + w - r:.1f},{y1:.1f} Q{x + w:.1f},{y1:.1f} {x + w:.1f},{y1 + r:.1f} '
                 f'L{x + w:.1f},{y0:.1f} Z"/>')
    else:
        o.append(f'<rect class="f-{cls} v" x="{x:.1f}" y="{y1:.1f}" width="{w:.1f}" height="{h:.1f}"/>')
    o.append(hit(x - 9, y1 - 1, w + 18, h + 2, tip))
    o.append("</g>")


RENT_GROUPS = [("memory", "Memory (standard DRAM, NAND, HBM)", "blue", ("memory",)),
               ("merchant_gpu", "Merchant accelerators (Nvidia)", "green", ("merchant_gpu",)),
               ("fc", "TSMC, custom-chip partners and other chip links", "violet", ("foundry_custom", "other_chip")),
               ("power_side", "Power side", "orange", ("power_side",))]


def chart_rent():
    W, H = 880, 356
    ml, mt, mb = 52, 26, 34
    ph = H - mt - mb
    pw = 590
    ymax = 1300.0
    gp, tot, shr = R["pool"]["by_group_p50_b"], R["pool"]["total_b"], R["pool"]["group_share_p50"]

    def y(v):
        return mt + ph * (1 - v / ymax)

    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Supplier rent by group, 2026 to 2030, in billions of '
         f'dollars a year. The table below gives every value.">']
    for t in (0, 300, 600, 900, 1200):
        o.append(f'<line class="grid" x1="{ml}" x2="{ml + pw}" y1="{y(t):.1f}" y2="{y(t):.1f}"/>')
        o.append(f'<text class="tick" x="{ml - 8}" y="{y(t) + 4:.1f}" text-anchor="end">{t:,}</text>')
    o.append(f'<line class="axis" x1="{ml}" x2="{ml + pw}" y1="{y(0):.1f}" y2="{y(0):.1f}"/>')
    o.append(f'<text class="tick" x="{ml - 8}" y="{mt - 12}" text-anchor="end">$B</text>')
    band, cw = pw / 5, 22.0
    for i, yr in enumerate(YEARS):
        ys = str(yr)
        cx = ml + band * (i + 0.5)
        cum = 0.0
        for j, (gid, name, cls, keys) in enumerate(RENT_GROUPS):
            v = sum(gp[k][ys] for k in keys)
            s = sum(Decimal(str(shr[k][ys])) for k in keys)
            y0 = y(cum) - (2 if j else 0)
            y1 = y(cum + v)
            tip = f"{yr} {DOT} {name}|${bn(v)}B a year (P50)|{pc(s, 1)} of the pool"
            _col(o, cx - cw / 2, cw, y0, y1, cls, j == len(RENT_GROUPS) - 1, tip)
            if i == len(YEARS) - 1:
                short = {"memory": "Memory", "merchant_gpu": "Nvidia", "fc": "TSMC, custom chips, other chip links",
                         "power_side": "Power side"}[gid]
                o.append(f'<text class="dl" x="{cx + cw / 2 + 12:.1f}" y="{(y0 + y1) / 2 + 4:.1f}">{short}</text>')
            cum += v
        o.append(f'<text class="cap" x="{cx:.1f}" y="{y(cum) - 8:.1f}" text-anchor="middle">${hu(tot[ys][1])}B</text>')
        o.append(f'<text class="xl" x="{cx:.1f}" y="{y(0) + 22:.1f}" text-anchor="middle">{yr}</text>')
    o.append("</svg>")
    return "".join(o)


CREDIT_GROUPS = [("ig4", "Microsoft, Alphabet, Amazon, Meta", "blue"), ("oracle", "Oracle", "green"),
                 ("neo", "Neoclouds and SpaceX/xAI", "magenta"), ("labs", "OpenAI and Anthropic (direct)", "yellow"),
                 ("other", "Sovereign, enterprise, other", "aqua")]


def chart_credit():
    W, H = 880, 318
    mt, mb = 40, 34
    ph = H - mt - mb
    ymax = 45.0
    panels = [("chips_by_group_mean_b", "Cost of chips that wait for power", 44, 380),
              ("power_by_group_mean_b", "Cost of power that waits for chips", 496, 380)]
    cc = C["chart_expected_cost_b"]

    def y(v):
        return mt + ph * (1 - v / ymax)

    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Expected yearly cost of idle capacity by who carries it, '
         f'2026 to 2030, in billions of dollars. The table below gives every value.">']
    for key, title, x0, pw in panels:
        o.append(f'<text class="pt" x="{x0}" y="14">{title}</text>')
        for t in (0, 10, 20, 30, 40):
            o.append(f'<line class="grid" x1="{x0}" x2="{x0 + pw}" y1="{y(t):.1f}" y2="{y(t):.1f}"/>')
            o.append(f'<text class="tick" x="{x0 - 8}" y="{y(t) + 4:.1f}" text-anchor="end">{t}</text>')
        o.append(f'<line class="axis" x1="{x0}" x2="{x0 + pw}" y1="{y(0):.1f}" y2="{y(0):.1f}"/>')
        o.append(f'<text class="tick" x="{x0 - 8}" y="{mt - 12}" text-anchor="end">$B</text>')
        band, cw = pw / 5, 22.0
        for i, yr in enumerate(YEARS):
            d = cc[str(yr)][key]
            cx = x0 + band * (i + 0.5)
            cum = 0.0
            vis = [(g, n, c) for g, n, c in CREDIT_GROUPS if d[g] > 0]
            for j, (g, n, c) in enumerate(vis):
                v = d[g]
                y0 = y(cum) - (2 if j else 0)
                y1 = y(cum + v)
                what = "chips that wait for power" if key.startswith("chips") else "power that waits for chips"
                tip = f"{yr} {DOT} {n}|${hue1(v)}B {DOT} expected cost of {what} (mean)"
                _col(o, cx - cw / 2, cw, y0, y1, c, j == len(vis) - 1, tip)
                cum += v
            o.append(f'<text class="cap" x="{cx:.1f}" y="{y(cum) - 8:.1f}" text-anchor="middle">'
                     f'{"$" + hu(cum, 0) + "B" if cum > 0 else "0"}</text>')
            o.append(f'<text class="xl" x="{cx:.1f}" y="{y(0) + 22:.1f}" text-anchor="middle">{yr}</text>')
    o.append("</svg>")
    return "".join(o)


# ---------------------------------------------------------------- chart 5: memory contract prices ----
QTRS = ["3Q26", "4Q26", "1Q27", "2Q27", "3Q27", "4Q27", "1Q28", "2Q28", "3Q28", "4Q28"]


def price_path(key):
    q = D["prices_6dp"][key]["index_by_quarter_p50"]       # WP108: the display twin, so each shown index is rounded once
    return [1.0] + [q[k] for k in QTRS[1:]]


def chart_price():
    W, H = 880, 306
    mt, mb = 40, 34
    ph = H - mt - mb
    lo, hi = 0.6, 1.3
    series_a = [("standard_dram_makers", "Makers’ view", "aqua"), ("standard_dram_base", "Base case", "blue"),
                ("standard_dram_bear", "Bear case", "orange")]
    series_b = [("nand_base", "Base case", "blue")]
    panels = [("Standard DRAM contract price", 44, 370, series_a), ("NAND contract price", 580, 170, series_b)]

    def y(v):
        return mt + ph * (1 - (v - lo) / (hi - lo))

    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Contract price paths for standard DRAM and NAND, index '
         f'with the third quarter of 2026 equal to 1. The table below gives every value.">']
    for title, x0, pw, series in panels:
        step = pw / (len(QTRS) - 1)
        o.append(f'<text class="pt" x="{x0}" y="14">{title}</text>')
        for t in (0.6, 0.8, 1.0, 1.2):
            o.append(f'<line class="grid" x1="{x0}" x2="{x0 + pw}" y1="{y(t):.1f}" y2="{y(t):.1f}"/>')
            o.append(f'<text class="tick" x="{x0 - 8}" y="{y(t) + 4:.1f}" text-anchor="end">{t:.1f}</text>')
        o.append(f'<line class="ref" x1="{x0}" x2="{x0 + pw}" y1="{y(1.0):.1f}" y2="{y(1.0):.1f}"/>')
        o.append(f'<text class="tick" x="{x0 + pw + 12}" y="{y(1.0) + 4:.1f}">3Q26 level 1.00</text>')
        for k in (0, 3, 6, 9):
            o.append(f'<text class="tick" x="{x0 + step * k:.1f}" y="{H - mb + 20}" text-anchor="middle">{QTRS[k]}</text>')
        paths = [(name, cls, price_path(key)) for key, name, cls in series]
        for name, cls, v in paths:
            pts = " ".join(f"{x0 + step * k:.1f},{y(val):.1f}" for k, val in enumerate(v))
            o.append(f'<polyline class="ln s-{cls}" points="{pts}"/>')
        for name, cls, v in paths:
            ex, ey = x0 + pw, y(v[-1])
            o.append(f'<circle class="f-{cls} dot" cx="{ex:.1f}" cy="{ey:.1f}" r="4.5"/>')
            o.append(f'<text class="dl" x="{ex + 12:.1f}" y="{ey + 4:.1f}">{name} {hu(v[-1], 2)}</text>')
        for k, qn in enumerate(QTRS):
            xx = x0 + step * k
            tip = "|".join([f"{title}, {qn} (3Q26 = 1.00)"] + [f"{hu(v[k], 2)} {DOT} {name}" for name, cls, v in paths])
            o.append('<g class="q">')
            o.append(f'<line class="cross" x1="{xx:.1f}" x2="{xx:.1f}" y1="{mt}" y2="{mt + ph}"/>')
            for name, cls, v in paths:
                o.append(f'<circle class="f-{cls} dot pk" cx="{xx:.1f}" cy="{y(v[k]):.1f}" r="4"/>')
            o.append(hit(xx - step / 2, mt - 4, step, ph + 8, tip))
            o.append("</g>")
    o.append("</svg>")
    return "".join(o)


CSS = """
:root{color-scheme:light}
*{box-sizing:border-box}
html{background:#f1f2f4}
body{margin:0;font:15px/1.52 system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:#191919;
  -webkit-text-size-adjust:100%}
.page{max-width:968px;margin:0 auto;background:#fff;padding:40px 44px 60px}
.viz-root{--surface:#fff;--ink:#191919;--ink2:#666;--grid:#e7e7e7;--axis:#c2c2c2;--s-blue:#257de0;--s-orange:#f47230;
  --s-aqua:#00b894;--s-yellow:#f2a600;--s-magenta:#ee7fac;--s-green:#008a17;--s-violet:#6a4ce2}
.kick{font-size:12.5px;letter-spacing:.06em;text-transform:uppercase;color:#666;margin:0 0 8px}
h1{font-size:29px;line-height:1.18;margin:0 0 8px;letter-spacing:-.012em}
.sub{font-size:17px;color:#444;margin:0 0 10px;line-height:1.4}
.meta{font-size:13px;color:#666;margin:0 0 22px}
h2{font-size:20.5px;line-height:1.25;margin:44px 0 10px;padding-top:16px;border-top:1px solid #dcdcdc}
h2 .no{color:#8a8a8a;font-weight:500;margin-right:8px}
h3{font-size:15.5px;margin:24px 0 6px}
p{margin:8px 0}
ul,ol{margin:6px 0 10px;padding-left:20px}
li{margin:4px 0}
a{color:#1b64be}
.lead{font-size:17.5px;line-height:1.42;font-weight:600;margin:0 0 10px}
.call{background:#f3f7fd;border:1px solid #d3e2f6;border-radius:10px;padding:18px 22px 14px;margin:0 0 16px}
.call ul{margin:8px 0 8px}
.call li{margin:7px 0}
ul.pts{margin:6px 0 12px;padding-left:22px}
ul.pts li{margin:5px 0}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:14px 0 8px}
.tile{border:1px solid #e1e1e1;border-radius:10px;padding:12px 14px 11px;background:#fff}
.tile .v{font-size:25px;font-weight:650;line-height:1.15;letter-spacing:-.01em}
.tile .l{font-size:12.5px;color:#555;margin-top:5px;line-height:1.36}
.lb{display:inline-block;font-size:10.5px;font-weight:600;line-height:1;color:#555;border:1px solid #c9c9c9;
  border-radius:4px;padding:2px 4px;margin:0 1px;vertical-align:1.5px;white-space:nowrap;letter-spacing:.02em}
.box{border:1px solid #e1e1e1;border-radius:10px;padding:12px 18px;margin:12px 0}
.box h3{margin-top:6px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.note{font-size:12.5px;color:#666;line-height:1.45}
.conv{font-size:13px;color:#444;margin:6px 0 0}
.conv b{color:#191919}
.upd{font-size:13.5px;line-height:1.46;color:#2b2b2b;border-left:3px solid #257de0;padding:1px 0 1px 12px;margin:10px 0}
table.grid2 td,table.grid2 th{text-align:center}table.grid2 td.kw,table.grid2 th:first-child{text-align:left}
table.grid2 .big{font-size:19px;font-weight:650;display:block;line-height:1.2}
.toc{font-size:13.5px;columns:2;column-gap:28px;margin:10px 0 0;padding:0;list-style:none}
.toc li{margin:3px 0;break-inside:avoid}
.toc a{text-decoration:none}
.tw{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:13px;line-height:1.4;margin:8px 0 6px}
th,td{padding:6px 8px;border-bottom:1px solid #ececec;text-align:left;vertical-align:top}
th{font-weight:600;color:#444;border-bottom:1px solid #c9c9c9;font-size:12.5px;vertical-align:bottom}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
td.n{white-space:nowrap}
tr.grp td{font-weight:600;background:#f7f7f7;color:#333;font-size:12.5px;padding:5px 8px}
td.k{font-weight:600;white-space:nowrap}
td.kw{font-weight:600}
.nw{white-space:nowrap}
.r2{display:block;color:#777;font-weight:400;font-size:.93em}
.lk{display:flex;justify-content:space-between;align-items:baseline;gap:12px}
.lk+.lk{margin-top:5px;padding-top:5px;border-top:1px dotted #d6d6d6}
.lk .pth{flex:none;white-space:nowrap;font-variant-numeric:tabular-nums;font-weight:600}
.box a{overflow-wrap:anywhere}
td.dim{color:#8a8a8a}
table.heat td.c{text-align:center;white-space:nowrap;font-variant-numeric:tabular-nums}
table.heat th.c{text-align:center}
td.h3{background:#1757ac;color:#fff}
td.h2{background:#84b9f3;color:#0b0b0b}
td.h3,td.h2{border-bottom:2px solid #fff;border-left:2px solid #fff}
.key{display:inline-block;width:11px;height:11px;border-radius:2px;margin:0 5px 0 12px;vertical-align:-1px}
figure{margin:16px 0 6px}
figure .ft{font-weight:600;font-size:14.5px;margin:0 0 2px}
figure .fs{font-size:12.5px;color:#666;margin:0 0 8px;line-height:1.4}
figcaption{font-size:12.5px;color:#666;margin-top:6px;line-height:1.45}
.legend{display:flex;flex-wrap:wrap;gap:5px 18px;font-size:12.5px;color:#444;margin:2px 0 8px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:-1px}
.b-blue{background:var(--s-blue)}.b-orange{background:var(--s-orange)}.b-aqua{background:var(--s-aqua)}
.b-yellow{background:var(--s-yellow)}.b-magenta{background:var(--s-magenta)}.b-green{background:var(--s-green)}
.b-violet{background:var(--s-violet)}.b-grey{background:#b7bcc4}.b-ink{background:#3a3a3a}
svg{display:block;width:100%;height:auto;overflow:visible}
svg text{font-family:inherit;font-size:12px;fill:var(--ink2)}
svg .tick{font-variant-numeric:tabular-nums}
svg .xl{font-size:13px;font-weight:600;fill:var(--ink)}
svg .xs{font-size:12px;fill:#444}
svg .dl{font-size:12px;fill:#333}
svg .cap{font-size:12px;font-weight:600;fill:var(--ink);font-variant-numeric:tabular-nums}
svg .pt{font-size:13px;font-weight:600;fill:var(--ink)}
svg .inw{font-size:12px;font-weight:600;fill:#fff}
svg .ink{font-size:12px;font-weight:600;fill:#0b0b0b}
svg .grid{stroke:var(--grid);stroke-width:1}
svg .axis{stroke:var(--axis);stroke-width:1}
svg .ref{stroke:var(--ink2);stroke-width:1.5;stroke-dasharray:6 4}
svg .ln{fill:none;stroke-width:2;stroke-linejoin:round;stroke-linecap:round}
.f-blue{fill:var(--s-blue)}.f-orange{fill:var(--s-orange)}.f-aqua{fill:var(--s-aqua)}.f-yellow{fill:var(--s-yellow)}
.f-magenta{fill:var(--s-magenta)}.f-green{fill:var(--s-green)}.f-violet{fill:var(--s-violet)}
.s-blue{stroke:var(--s-blue)}.s-orange{stroke:var(--s-orange)}.s-aqua{stroke:var(--s-aqua)}
.f-grey{fill:#b7bcc4}.f-ink{fill:#3a3a3a}
svg .ow{stroke:var(--s-blue);stroke-width:2.5;stroke-linecap:round}
svg .rng{opacity:.3}
svg .dot{stroke:var(--surface);stroke-width:2}
svg .hit{fill:transparent;outline:none;cursor:default}
svg .bandbg{fill:#f1f4f8;opacity:0}
svg g.yr:hover .bandbg,svg g.yr:focus-within .bandbg{opacity:1}
svg g.yr:hover .rng,svg g.yr:focus-within .rng{opacity:.45}
svg g.seg:hover .v,svg g.seg:focus-within .v{filter:brightness(1.12) saturate(1.05)}
svg .cross{stroke:var(--axis);stroke-width:1;opacity:0}
svg .pk{opacity:0}
svg g.q:hover .cross,svg g.q:hover .pk,svg g.q:focus-within .cross,svg g.q:focus-within .pk{opacity:1}
#tip{position:fixed;display:none;pointer-events:none;background:#191919;color:#fff;font-size:12.5px;line-height:1.42;
  padding:8px 11px;border-radius:7px;max-width:340px;z-index:20;box-shadow:0 3px 12px rgba(0,0,0,.22)}
#tip .tt-h{font-weight:600;margin-bottom:3px;color:#d9d9d9}
.foot{margin-top:36px;padding-top:14px;border-top:1px solid #dcdcdc;font-size:12.5px;color:#666}
@media screen and (max-width:760px){.page{padding:22px 16px 40px}.tiles{grid-template-columns:1fr 1fr}.two{grid-template-columns:1fr}
  .toc{columns:1}h1{font-size:24px}.tile .v{font-size:21px}.tw table.w5{min-width:720px}.tw table.w4{min-width:560px}}
@page{size:A4;margin:13mm 12mm 14mm}
@media print{
  html{background:#fff}
  body{font-size:10.3pt}
  .page{max-width:none;padding:0}
  #tip{display:none!important}
  h2{break-after:avoid;margin-top:26px}
  h3,.note.pre,.lead{break-after:avoid}
  .note.aft{break-before:avoid}
  .tw.keep,.kb{break-inside:avoid}
  tr.grp,.kn{break-after:avoid;page-break-after:avoid}
  figure,.box,.call,.tile,tr,.tiles,li{break-inside:avoid}
  .two{display:block}
  .two .box{break-inside:auto;-webkit-box-decoration-break:clone;box-decoration-break:clone}
  .call.dec{break-inside:auto;-webkit-box-decoration-break:clone;box-decoration-break:clone}
  a{color:inherit;text-decoration:none}
  .toc{display:none}
  table{font-size:8.6pt}
  th{font-size:8.3pt}
  .note,figcaption,figure .fs,.legend{font-size:8.4pt}
  .foot{margin-top:8px;padding-top:7px;font-size:8.2pt;line-height:1.35;break-before:avoid}
  .box{padding:9px 16px 7px;margin:9px 0}
  .box li{margin:2px 0}
  th,td{padding:5px 8px}
  table.stk .dimr{display:block}
  table.stk th,table.stk td{padding:4px 5px}
}
"""

JS = """
(function(){
  var tip=document.getElementById('tip');
  function fill(el){
    while(tip.firstChild){tip.removeChild(tip.firstChild);}
    var lines=(el.getAttribute('data-tip')||'').split('|');
    for(var i=0;i<lines.length;i++){
      var d=document.createElement('div');
      if(i===0){d.className='tt-h';}
      d.textContent=lines[i];
      tip.appendChild(d);
    }
    tip.style.display='block';
  }
  function place(x,y){
    var w=tip.offsetWidth,h=tip.offsetHeight;
    var px=Math.min(window.innerWidth-w-8,Math.max(8,x+14));
    var py=y-h-14; if(py<8){py=y+18;}
    tip.style.left=px+'px'; tip.style.top=py+'px';
  }
  function hide(){tip.style.display='none';}
  var els=document.querySelectorAll('[data-tip]');
  for(var k=0;k<els.length;k++){(function(el){
    el.addEventListener('pointermove',function(e){fill(el);place(e.clientX,e.clientY);});
    el.addEventListener('pointerleave',hide);
    el.addEventListener('focus',function(){fill(el);var r=el.getBoundingClientRect();place(r.left+r.width/2,r.top+8);});
    el.addEventListener('blur',hide);
  })(els[k]);}
  window.addEventListener('scroll',hide,{passive:true});
})();
"""


# ================================================================ text sections ====
def h2(no, anchor, title):
    return f'<h2 id="{anchor}"><span class="no">{no}</span>{title}</h2>'


TOC = [("decision", "Decision page for the investment committee"), ("call", "The call"), ("recon", "Test against outside reports"),
       ("means", "1. What it means for the investment view"),
       ("gap", "2. Chips against power, year by year"), ("links", "3. Where the bottlenecks are"),
       ("rent", "4. Who earns the rent"), ("memory", "5. Memory: the part that swings"),
       ("credit", "6. Credit: who carries the cost"), ("scen", "7. Scenarios and what moves the call"),
       ("solid", "8. How solid the work is"), ("cat", "9. Catalysts and signposts"),
       ("built", "10. How it was built and where it lives"), ("conv", "Appendix. Conversion factors")]


def sec_header():
    toc = "".join(f'<li><a href="#{a}">{E(t)}</a></li>' for a, t in TOC)
    return f"""
<header>
<p class="kick">Summary of the work to date {DOT} for the investment view</p>
<h1>US AI build-out: chips against power, 2026{NDASH}2030</h1>
<p class="sub">Where the bottlenecks are, who earns the rent, and who carries the cost when chips and power do not match.</p>
<p class="meta">As of {AS_OF} {DOT} gap model v4.11 (base of 13 December 2026, last run 20 December): 200,000 draws, {len(SCEN)} cases {DOT} tested against {RC['basis']['n_figures']} figures from {RC['basis']['n_sources']} outside sources (17{NDASH}{int(RC['basis']['as_of'][8:10])} December 2026) {DOT} credit, rent and lab chains in four worlds {DOT} desk research {DOT} dollar values are US$ billions a year unless noted</p>
<ul class="toc">{toc}</ul>
</header>"""


def sec_call():
    b26, b27, b28, b30 = BASE[2026], BASE[2027], BASE[2028], BASE[2030]
    w26, w27, w28 = WHO[2026], WHO[2027], WHO[2028]
    pool, shr = R["pool"]["total_b"], R["pool"]["group_share_p50"]
    rb = RB["reconciled"]["p_chips_bind"]            # after the test against outside reports
    e30 = RB["reconciled"]["end_2030"]
    be = RC["breakeven_power"]
    lo27, hi27 = be["our_chips"]["2027"]["total_on_gw"], be["chips_at_capacity"]["2027"]["total_on_gw"]
    lo28, hi28 = be["our_chips"]["2028"]["total_on_gw"], be["chips_at_capacity"]["2028"]["total_on_gw"]
    ip30, ic30 = e30["p_idle_power_gt_gw"]["20"], e30["p_idle_chips_gt_gw"]["20"]
    tiles = [
        (f"{sg(b26['gap'][1], 1)} GW", "2026 gap: chips above usable power. Power is the limit. Outside reports confirm it."),
        (f"{pce(WGT['2027'])} → {pce(rb['2027'])}",
         "2027: chance that chips, not power, are the limit. The model alone, then after the test against outside reports."),
        (f"{pce(WGT['2028'])} → {pce(rb['2028'])}",
         "2028: the same chance. It depends on the power that is delivered and on the buyers’ budgets."),
        (f"{pce(ip30)} / {pce(ic30)}",
         "End-2030, after the test: chance of more than 20 GW of power without chips / of chips without power."),
        (f"${hu(pool['2026'][1])}B → ${hu(pool['2027'][1])}B",
         f"Supplier rent above a normal margin, 2026 to 2027 (P50, base case). ${hu(pool['2030'][1])}B in 2030."),
        (f"{pc(shr['memory']['2026'])} → {pc(shr['memory']['2030'])}",
         "Memory’s share of the rent, 2026 to 2030: the largest part and the most exposed"),
    ]
    th = "".join(f'<div class="tile"><div class="v">{v}</div><div class="l">{l}</div></div>' for v, l in tiles)
    return f"""
<section id="call">
<div class="call">
<p class="lead">Power sets the pace of the US AI build in 2026. In 2027 and 2028 the build is near balance. Our model says that chips, and then the buyers’ budgets, become the limit. Outside forecasts of power bracket ours for 2027 and 2028 and are lower from 2029; with them the odds are close to even. Plan for both outcomes.</p>
<p class="upd"><b>Changed on 17 December 2026, after a test against outside reports; updated on {AS_OF}.</b> We compared our numbers with {RC['basis']['n_figures']} figures from {RC['basis']['n_sources']} outside sources (next section). Our chip counts and the 2026 call hold. Our power path is inside the outside views for 2027 and 2028 (Goldman Sachs’s US note of 24 November 2026 gives {hu(_GS[2027])} and {hu(_GS[2028])} GW), and from 2029 it is above every outside view except SemiAnalysis, so it is no longer the only case that we use. On 18 December we added on-time base rates by evidence grade: they cut our 2027 power below the break-even and leave 2028 above it. Each point below gives two numbers: “model” is the model alone, and “after the test” is the model with the outside views weighted.</p>
<ul>
<li><b>2026: power binds.</b> About {hu(b26['chip_us'][1], 1)} GW of AI chips arrive in the US. Only about {hu(b26['power_ai'][1], 1)} GW of power is usable for them. About {hu(b26['idle_chips_end'][1], 1)} GW of chips wait for sites at year-end. Power sets the level in {pc(w26['power'])} of runs. Outside reports agree: vacancy is 1{NDASH}2%, and all four large buyers say that they are short of capacity {lb('Fs')}.</li>
<li><b>2027: near balance.</b> Chips {hu(b27['chip_us'][1], 1)} GW against usable power of {hu(b27['power_ai'][1], 1)} GW. Chips set the level in {pce(WGT['2027'])} of runs (model) and in {pce(rb['2027'])} after the test. No single link dominates in the model: power sets the level in {pce(w27['power'])} of runs, money in {pce(w27['money'])}, substrates in {pce(w27['substrates'])} and logic wafers in {pce(w27['logic'])}. The odds are even when {hu(lo27, 1)}{NDASH}{hu(hi27, 1)} GW of data-center power switches on. Our path is {hu(b27['total_on'][1], 1)} GW. The outside median is {hu(RT['power_2027']['outside_median'], 1)} GW. If each evidence grade arrives at the rate that 2025{NDASH}2026 projects kept, 2027 gets {hu(_brp('mid', 2027), 1)} GW ({_brr(2027)}), and chips set the level in only {pce(_brc('mid', 2027))} of runs {lb('I')}.</li>
<li><b>2028: the model says that money binds; the test says near balance.</b> Chips {hu(b28['chip_us'][1], 1)} GW against usable power of {hu(b28['power_ai'][1], 1)} GW. Chips set the level in {pce(WGT['2028'])} of runs (model), and in {pc(w28['money'])} of runs the limit is money. After the test the figure is {pce(rb['2028'])}. Below about {hu(lo28)} GW of power switched on, power is the limit. Above about {hu(hi28)} GW, chips are. Our path is {hu(b28['total_on'][1], 1)} GW. The outside median is {hu(RT['power_2028']['outside_median'], 1)} GW. At the on-time rates of 2025{NDASH}2026 projects, 2028 gets {hu(_brp('mid', 2028), 1)} GW ({_brr(2028)}), and chips set the level in {pce(_brc('mid', 2028))} of runs {lb('I')}.</li>
<li><b>2029{NDASH}2030: the risk has two sides.</b> In the model, power without chips grows to about {hu(b30['idle_power_end'][1])} GW by end-2030 ({rg(b30['idle_power_end'], 0)}) if nobody cuts a plan. After the test the two tails are about equal: {pce(ip30)} for more than 20 GW of power without chips, and {pce(ic30)} for more than 20 GW of chips without power. Builders and buyers will cut plans first. Read these numbers as pressure on plans and prices, not as a forecast of empty halls.</li>
</ul>
<p class="conv"><b>Conviction after the test:</b> high for 2026, low for the direction in 2027, medium-low for 2028, low for 2029{NDASH}2030. All numbers are our estimates {lb('E')} in facility GW at design peak. Ranges are P10{NDASH}P90 of the base case. “Model” probabilities are the weighted inside view: 70% base case, 30% power at the pace of government data. “After the test” probabilities use the weights in the next section.</p>
</div>
<div class="tiles">{th}</div>
<div class="box">
<h3>What this report is, and what it is not</h3>
<ul>
<li><b>It is</b> a bottom-up map of supply, demand, economic rent and credit exposure along the US AI build, from wafers to energized sites. It tells you where the fundamentals point, with ranges and with the evidence grade of each input.</li>
<li><b>It is not a valuation.</b> No market-price feed was available. There are no price targets here; the returns in section 4 are what today’s price earns on each path, not a forecast. For credit, section 1 sets prices reported in the press (to 18 December 2026) against our map; for the memory makers, section 5 does the same with earnings estimates and the share price; for the turbine makers, the PJM plant owners, Nvidia, Broadcom and Vertiv, section 4 does it with the share price (19 December 2026). For other equity, the open question is how much of this path the price already carries.</li>
<li><b>Desk research only.</b> We did no expert calls and no channel checks. Primary research on grid energization dates and on HBM allocations would raise conviction most.</li>
<li><b>Sections 1 to 7 describe the base case of the model.</b> The rent and credit numbers are conditional on it. After the test against outside reports, that case is the most likely of four, not the only one. The decision page and sections 4 and 6 also give the rent and the credit cost in each of the four worlds.</li>
<li><b>Labels:</b> {lb('F')} fact from a document that we opened in full {DOT} {lb('F2')} or {lb('Fs')} reported number from a secondary source or from search-result text {DOT} {lb('E')} our estimate {DOT} {lb('I')} inference {DOT} {lb('S')} speculation.</li>
<li><b>Numbers:</b> each is rounded once, half-up, from its raw value; a share on a rounding edge (0.535) shows one more decimal (53.5%). Rows rounded on their own can miss a total by one unit in the last place. Where a table gives medians (P50), its total is the median of the summed draws, not the sum of the rows’ medians. The model’s draws come from one fixed seed, and the links between them are our judgment. Other seeds move a share in {LDQ}The call in numbers{RDQ} by {hu(_SC['largest_move_call_table_shares']['max_move'], 2)} points or less, so read the shares to the whole percent. Other values of the links, alone or together, move the model{RSQ}s shares by up to {hu(max(_ANY_SHARE, _PL_SHARE), 1)} points, but no share crosses one half (section 8).</li>
</ul>
</div>
</section>"""


# ---------------------------------------------------------------- decision page (WP6, 18 December 2026) ----
VL = J("supply/money/out/money_balance.json")["vendor_lens"]   # money against the chip makers' own outlooks
RWW = R["worlds"]["worlds"]                    # rent by world (supply/rent/build_rent.py)
CVW, CVS = C["views"]["worlds"], C["views"]["sets"]   # credit by world and by set of weights
FW4 = {w["id"]: w for w in RC["four_worlds"]["sets"]["reconciled"]}
WORLDS = ["caps_arrives", "ample_arrives", "caps_slow", "ample_slow"]
MEM_CASE = {"base": "base case", "memory_shortage_to_2030": "shortage to 2030", "memory_turns_in_4q27": "turns in 4Q 2027"}


def D_(x):
    return Decimal(str(x))


def wname(w):
    return RC["four_worlds"]["texts"][w]["name"]


def r10(x):
    """Half-up to the nearest 10 (for outside figures quoted as 'about')."""
    return hu(_q(D_(x) / 10, 0) * 10)


def span(vals, f=hue):
    lo, hi = min(vals), max(vals)
    return f(lo) if f(lo) == f(hi) else f"{f(lo)}{NDASH}{f(hi)}"


def span_pc(vals):
    lo, hi = pc(min(vals)), pc(max(vals))
    return lo if lo == hi else f"{lo[:-1]}{NDASH}{hi}"


def pcr(lo, hi):
    return span_pc([lo, hi])


def cost(src, y):
    """Idle-capacity cost in one year: mean, P90, mean on chips, mean on power ($B a year)."""
    c = src["chart_expected_cost_b"][y]
    return (c["total_mean_b"], c["total_p90_b"], sum(D_(v) for v in c["chips_by_group_mean_b"].values()),
            sum(D_(v) for v in c["power_by_group_mean_b"].values()))


def holder(src, y, g):
    c = src["chart_expected_cost_b"][y]
    return D_(c["chips_by_group_mean_b"][g]) + D_(c["power_by_group_mean_b"][g])


def chip_share(w, y="2028"):
    """Chip side's P50 rent over the P50 of the whole pool."""
    return D_(RWW[w]["by_side_p50_b"]["chips"][y]) / D_(RWW[w]["pool_b"][y][1])


def call_table():
    """The call in numbers: the same rows as the Decision-page table of the doc (WORKPLAN row 42;
    docgen/check_call_table.py checks the doc's copy against the same files)."""
    ins, rec = RB["inside_view"]["p_chips_bind"], RB["reconciled"]["p_chips_bind"]
    be = RC["breakeven_power"]["our_chips"]
    yrs = [2026, 2027, 2028, 2029, 2030]

    def row(name, f):
        return [name] + [f(y) for y in yrs]

    def only(y, f):
        return f(y) if y in (2027, 2028) else chr(0x2014)

    rows = [
        row("Chips that can fill US sites", lambda y: hu(BASE[y]["chip_us"][1], 1)),
        row("Power switched on (grid plus on-site load)", lambda y: hu(BASE[y]["total_on"][1], 1)),
        row("Usable power for AI chips", lambda y: hu(BASE[y]["power_ai"][1], 1)),
        row("Gap: chips minus usable power", lambda y: hu(BASE[y]["gap"][1], 1)),
        row("Chips are the limit: base model", lambda y: pce(BASE[y]["p_chips_bind"])),
        row("Chips are the limit: the model’s own weights (70% base, 30% government pace)", lambda y: pce(ins[str(y)])),
        row("Chips are the limit: outside views weighted in", lambda y: pce(rec[str(y)])),
        row(f"Power switched on at on-time base rates (low{NDASH}high case; back-test)",
            lambda y: only(y, lambda y: f"{hu(_brp('mid', y), 1)} ({_brr(y)}; {hue1(_brp('backtest', y))})")),
        row("Chips are the limit at on-time base rates (back-test), reconciled chip mix",
            lambda y: only(y, lambda y: f"{pce(_brc('mid', y))} ({pce(_brc('backtest', y))})")),
        row("Break-even power switched on: simple; chips the limit in half of runs",
            lambda y: only(y, lambda y: f"{hu(SL['breakeven_' + str(y)]['power_switched_on_gw'], 1)}; {hu(be[str(y)]['total_on_gw'], 1)}")),
    ]
    return table(["Facility GW of new US AI capacity, medians, model v4.11", "2026", "2027", "2028", "2029", "2030"],
                 rows, num=(1, 2, 3, 4, 5), colw=["40%", "12%", "12%", "12%", "12%", "12%"])


def equity_line():
    """WP80: the decision box's line for equity: the book's groups at the 10% hurdle, the names that keep their group
    across the hurdle band, and the age of the prices (from book_check.json)."""
    rows = BOOK["display"]["rows"]
    WORD = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}
    HS = BOOK["hurdle_band"]["hurdles"]
    assert ["%.2f" % h for h in HS] == ["0.08", "0.09", "0.10", "0.11", "0.12"] and BOOK["hurdle"] == 0.10

    def andj(xs):
        return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]

    grp = {g: [r["name"] for r in rows if r["group"] == g] for g in ("clears", "only_if_rent_lasts", "does_not_clear")}
    assert sum(len(v) for v in grp.values()) == len(rows) == 10 and all(grp.values())
    for g, v in grp.items():                                  # the same names, in the same order, as the book's groups
        assert v == [next(r["name"] for r in rows if r["id"] == i) for i in BOOK["groups"][g]["names"]], g
    holds = [r["name"] for r in rows if r["band_holds"]]
    stale = sum(1 for r in rows if r["price_stale"])
    assert all(r["price_date"][:8] == "2026-12-" for r in rows) and 0 < len(holds) < 10 and 0 <= stale < 10
    days = sorted(int(r["price_date"][8:10]) for r in rows)
    # WP150: one wording for each state of the prices' dates (one day for all ten; a span with or without old prices)
    if days[0] == days[-1]:
        assert stale == 0
        px_t = f"The prices are the closes of {days[0]} December 2026, read from search text (below)."
    elif stale == 0:
        px_t = f"The prices are from {days[0]} to {days[-1]} December 2026; none is more than seven days old (below)."
    else:
        px_t = f"The prices are from {days[0]} to {days[-1]} December 2026, and {WORD[stale]} are more than seven days old (below)."
    return (f"<b>For equity, on our map {lb('I')}:</b> at a {pc(BOOK['hurdle'])} hurdle, {andj(grp['clears'])} clear with no rent "
            f"after our path; {andj(grp['only_if_rent_lasts'])} clear only if the rent lasts; {andj(grp['does_not_clear'])} miss even "
            f"with the rent kept. Only {andj(holds)} keep their group at every hurdle from {pc(HS[0])} to {pc(HS[-1])} a year, so for "
            f"the other {WORD[len(rows) - len(holds)]} the group says as much about the hurdle as about the stock. {px_t}")


def _book_stale_t(st):
    """WP150: the sentence on the age of the book's prices, for each state (some old; none old and one date; none old)."""
    WORD = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven", 8: "Eight", 9: "Nine"}
    if st:
        return f"{WORD[st]} of the ten prices are more than a week old."
    pds = sorted(set(x["price_date"] for x in BOOK["display"]["rows"]))
    assert not BOOK["stale_prices"]
    if len(pds) == 1:
        return f"All ten prices are closes of {_ts_date(pds[0])}, read from search text."
    return "No price is more than a week old."


def sec_decision():
    # WP142: where Micron's price sits against our base (7% of the FY2030 rent kept at $678.07; 16% at $760.19)
    _mk = MS["fiscal_2029_2030"]["terminal_eps_at_price"]["base"]["share_of_fy2030_rent_kept"]
    mu_dec = ("Micron’s price pays for it with almost no rent after fiscal 2030" if _mk < 0.10 else
              f"Micron’s price pays for it and for {pc(_mk)} of the fiscal 2030 rent after it")
    ins, rec = RB["inside_view"]["p_chips_bind"], RB["reconciled"]["p_chips_bind"]
    wt = {w: D_(RWW[w]["p_world"]) for w in WORLDS}
    slow, ample, caps = wt["caps_slow"] + wt["ample_slow"], wt["ample_arrives"] + wt["ample_slow"], wt["caps_arrives"] + wt["caps_slow"]
    csh = [chip_share(w) for w in WORLDS]

    # four worlds, one row each, then the mix
    def row(name, p, pcb, ip, ic, c28, c30, r28, r30):
        return [name, p, pcb, f"{hu(ip, 1)} / {hu(ic, 1)}",
                f"{hu(c28[0], 1)} <span class='dimr'>({hu(c28[2], 1)} / {hu(c28[3], 1)})</span>",
                f"{hu(c30[0], 1)} <span class='dimr'>({hu(c30[2], 1)} / {hu(c30[3], 1)})</span>",
                f"{hue(r28[1])} <span class='dimr'>({hue(r28[0])}{NDASH}{hue(r28[2])})</span>",
                f"{hue(r30[1])} <span class='dimr'>({hue(r30[0])}{NDASH}{hue(r30[2])})</span>"]
    frows = []
    for w in WORLDS:
        f = FW4[w]
        frows.append(row((f"<b>{E(wname(w))}</b>", "kw"), pc(wt[w]), pce(f["p_chips_bind"]["2028"]),
                         f["end_2030"]["mean_idle_power_gw"], f["end_2030"]["mean_idle_chips_gw"],
                         cost(CVW[w], "2028"), cost(CVW[w], "2030"), RWW[w]["pool_b"]["2028"], RWW[w]["pool_b"]["2030"]))
    e30 = RB["reconciled"]["end_2030"]
    mip, mic = e30["mean_idle_power_gw"], e30["mean_idle_chips_gw"]
    for k, v in (("mean_idle_power_gw", mip), ("mean_idle_chips_gw", mic)):   # the blend is the weighted mean of the worlds
        assert abs(sum(wt[w] * D_(FW4[w]["end_2030"][k]) for w in WORLDS) - D_(v)) <= D_("0.1"), k
    prw = R["worlds"]["pool_reconciled_b"]
    frows.append(row(("<b>Reconciled mix</b>", "kw"), "100%", pce(rec["2028"]), mip, mic, cost(CVS["reconciled"], "2028"),
                     cost(CVS["reconciled"], "2030"), prw["2028"], prw["2030"]))
    four = table(["World", f"Weight {lb('E')}", "Chips are the limit, 2028", "Idle at end-2030, mean GW: power / chips",
                  "Idle cost 2028, $B mean (chips / power)", "Idle cost 2030, $B mean (chips / power)",
                  "Rent pool 2028, $B P50 (P10–P90)", "Rent pool 2030, $B P50 (P10–P90)"],
                 frows, num=(1, 2, 3, 4, 5, 6, 7), cls="stk", colw=["20%", "7%", "9%", "12%", "13%", "13%", "13%", "13%"])
    ic8 = cost(CVS["inside_view"], "2028")
    ic0 = cost(CVS["inside_view"], "2030")

    # what to do, by position (numbers from the four worlds)
    held = {w: CVW[w]["idle_chips"]["2028"] for w in WORLDS}
    chips28 = {w: cost(CVW[w], "2028")[2] for w in WORLDS}
    neo_sh = D_(CVS["reconciled"]["chart_expected_cost_b"]["2028"]["chips_by_group_mean_b"]["neo"]) / cost(CVS["reconciled"], "2028")[2]
    ca = CVW["caps_arrives"]
    ora = (ca["idle_power"]["2028"]["base_case"]["by_group"]["oracle"]["p_cash_above_10pct_ocf"],
           ca["idle_power"]["2030"]["base_case"]["by_group"]["oracle"]["p_cash_above_10pct_ocf"])
    g = {w: RWW[w]["group_p50_b"] for w in WORLDS}
    lk = {w: RWW[w]["by_link_p50_b"] for w in WORLDS}
    nv30_3 = [g[w]["merchant_gpu"]["2030"] for w in WORLDS if w != "ample_arrives"]
    prow = [
        [("GPU-backed debt, GPU leases, neocloud capacity contracts", "kw"), f"Power is slow ({pc(slow)})",
         f"Idle chips held at end-2028 (P50): {span([held[w]['idle_stock_end_gw_held'][1] for w in ('caps_slow', 'ample_slow')], lambda x: hu(x, 1))} GW, "
         f"${span([held[w]['it_value_idle_end_b'][1] for w in ('caps_slow', 'ample_slow')])}B of hardware; none when power arrives. "
         f"Idle-chip cost: ${span([chips28[w] for w in ('caps_slow', 'ample_slow')])}B a year in 2028, against "
         f"${span([chips28[w] for w in ('caps_arrives', 'ample_arrives')])}B when power arrives. At on-time base rates: "
         f"${hu(_cic('mid', 2027))}B in 2027 and ${hu(_cic('mid', 2028))}B in 2028 (${hu(_cic('base', 2027))}B and ${hu(_cic('base', 2028))}B at the model’s power; ${hu(_cic('backtest', 2027))}B and ${hu(_cic('backtest', 2028))}B at the back-test rates of named projects)",
         f"Lend against energized capacity: draws tied to energization, step-in rights, hyperscaler or Nvidia backstops. "
         f"Neoclouds carry {pc(neo_sh)} of the weighted 2028 idle-chip cost"],
        [("Data-center shells, leases and on-site plants without a strong tenant", "kw"),
         f"Money caps chips and power arrives ({pc(wt['caps_arrives'])})",
         f"Idle power at end-2030: {hu(FW4['caps_arrives']['end_2030']['mean_idle_power_gw'], 1)} GW (mean). Its cost: "
         f"${hue(cost(ca, '2028')[3])}B a year in 2028, ${hue(cost(ca, '2030')[3])}B in 2030. Oracle’s fixed charges on idle power "
         f"pass 10% of its 2028 operating cash flow in {pc(ora[0])} of runs in 2028 and {pc(ora[1])} in 2030",
         "Underwrite contracted capacity, not energy used: hell-or-high-water leases, investment-grade guarantors, "
         "take-or-pay power. Size bridge plants on what the contract pays after the grid hookup"],
        [(f"Named project loans, site bonds and SPV bonds (${hu(_DSS['total_b'])}B closed in 2025{NDASH}2026)", "kw"), "Power is slow at grade-3 sites",
         f"At on-time base rates (mid): ${hu(_DSS['late_b']['2027']['mid'], 1)}B of the site debt due in 2027 and "
         f"${hu(_DSS['late_b']['2028']['mid'], 1)}B of that due in 2028 waits past its year (${hu(_DSS['late_b']['2027']['backtest'], 1)}B and ${hu(_DSS['late_b']['2028']['backtest'], 1)}B at the back-test rates); Project Jupiter is ${hu(_DSJ_LATE, 1)}B of it at the mid rates. "
         f"{pc(_DSA['on_or_grade_1_share'])} of all named AI debt sits on power that is on or grade 1",
         f"Prefer grade-1 sites with investment-grade tenants or backstops. Price Jupiter on a 2029 first-power date. "
         f"MISO holds {pc(_DS_MISO)} of the named debt: watch the utilities’ dates there"],
        [("Memory and Nvidia (equity)", "kw"), f"Money caps chips ({pc(caps)})",
         f"2028 rent: memory ${span([g[w]['memory']['2028'] for w in WORLDS])}B, Nvidia "
         f"${span([g[w]['merchant_gpu']['2028'] for w in WORLDS])}B. 2030: Nvidia ${span(nv30_3)}B in three worlds; "
         f"${hue(g['ample_arrives']['merchant_gpu']['2030'])}B only when money is ample and power arrives",
         f"The largest rent, and the one that depends most on the world. The Street’s 2028 Nvidia number needs the "
         f"money-ample worlds ({pc(ample)}): size to that probability, and update it each quarter from the token counts and GPU rents. {_nv_cell()} Memory: through fiscal 2028 the Street fits our base; for fiscal 2029{NDASH}2030 our counted balance (WS25) is above the Street, and {mu_dec}, so there is no edge (section 5)"],
        [("TSMC, custom chips, gas turbines, generation owners", "kw"), "No world: the rent holds in all four",
         f"2028 rent: TSMC ${span([lk[w]['tsmc']['2028'] for w in WORLDS])}B, custom chips "
         f"${span([lk[w]['custom_asic']['2028'] for w in WORLDS])}B, turbines ${span([lk[w]['turbines']['2028'] for w in WORLDS], lambda x: hu(x, 1))}B, "
         f"generation owners ${span([lk[w]['generation_owners']['2028'] for w in WORLDS], lambda x: hu(x, 1))}B",
         "Rent that does not depend on which side is short: the steadiest way to own the theme. "
         f"Broadcom’s price (${hu(AV['display']['price'], 2)}) pays for our custom-chip path only if about all of the 2030 AI rent is kept for good: a buyer earns "
         f"{hu(AV['display']['irr_pct']['money']['k0'], 1)}{NDASH}{hu(AV['display']['irr_pct']['money']['k1'], 1)}% a year on our P50, against "
         f"{hu(NV['display']['irr_pct']['money']['k0'], 1)}{NDASH}{hu(NV['display']['irr_pct']['money']['k1'], 1)}% for Nvidia (section 4). "
         "The turbine rent is steady to 2032, but GE Vernova’s price already pays for our "
         "2030 turbine rent kept for good; Siemens Energy’s pays for none of it after its order book (section 4). The PJM plant owners’ "
         f"capacity rent is locked to May 2030; after it, {_ipp_pays()[0]}, against {hu(IP['display']['k_ours']['p50'], 1)} "
         "of it at our P50 (section 4). PJM’s 2029/30 auction cleared at the cap again (22 December); FERC’s order on the backstop is the next test"],
        [("Transformers, electrical contractors", "kw"), "They gain when power is slow",
         f"2030 rent when power is slow: transformers ${hu(lk['caps_slow']['transformers']['2030'], 1)}B (against "
         f"${hu(lk['caps_arrives']['transformers']['2030'], 1)}B), contractors ${hu(lk['caps_slow']['labor_contractors']['2030'], 1)}B "
         f"(${hu(lk['caps_arrives']['labor_contractors']['2030'], 1)}B); shells fall to ${hue(lk['caps_slow']['shells']['2030'])}B "
         f"(${hue(lk['caps_arrives']['shells']['2030'])}B)",
         "A small hedge for the power-slow worlds"],
        [("Cooling and electrical gear (Vertiv)", "kw"), f"Power is slow ({pc(slow)})",
         f"Cooling-gear rent: ${hu(lk['caps_arrives']['cooling_electrical']['2027'], 1)}B in 2027 and ${hu(lk['caps_arrives']['cooling_electrical']['2028'], 1)}B in 2028 when power arrives, "
         f"${hu(lk['caps_slow']['cooling_electrical']['2027'], 1)}B and ${hu(lk['caps_slow']['cooling_electrical']['2028'], 1)}B when it is slow; "
         f"${span([lk[w]['cooling_electrical']['2030'] for w in WORLDS], lambda x: hu(x, 1))}B in 2030. On our link path Vertiv{RSQ}s 2027 sales are "
         f"${hu(VR['display']['revenue_b']['w_arrives']['2027'], 1)}B when power arrives and ${hu(VR['display']['revenue_b']['w_slow']['2027'], 1)}B when it is slow, and the shares are worth "
         f"${hu(VR['display']['value_per_share']['w_arrives']['k0'])}{NDASH}{hu(VR['display']['value_per_share']['w_arrives']['k1'])} and "
         f"${hu(VR['display']['value_per_share']['w_slow']['k0'])}{NDASH}{hu(VR['display']['value_per_share']['w_slow']['k1'])} (k = 0 to k = 1)",
         f"At ${_vr_px()} Vertiv{RSQ}s price pays for its own 2030 frame (about ${hu(VR['display']['frame_end_2030_b'], 1)}B of sales at a 27% margin, kept for good). "
         f"On our link path a buyer earns {hu(VR['display']['irr_pct']['lead']['k0'], 1)}{NDASH}{hu(VR['display']['irr_pct']['lead']['k1'], 1)}% a year: no long. No short before the 2027 sales guide (February 2027), because our 2027 sales "
         f"(${hu(VR['display']['revenue_b']['lead']['2027'], 1)}B) are above the frame{RSQ}s (${hu(VR['display']['rule_2027_sales_b']['frame_rate'], 1)}B); the gap is in 2029{NDASH}2030 (section 4)"],
    ]
    pos = table(["Position", "Hurt most when", f"Numbers by world {lb('E')}", f"Stance {lb('I')}"], prow,
                colw=["18%", "15%", "36%", "31%"])

    # where we differ from the Street: the vendor lens
    n7, n8 = VL["years"]["2027"]["nvidia"], VL["years"]["2028"]["nvidia"]
    t7, t8 = VL["years"]["2027"]["total"], VL["years"]["2028"]["total"]
    sc = VL["capex_scale_to_fund_nvidia_outlook"]
    s27, s28 = pc(D_(sc["2027"]["capex_scale_on_all_buyers"]) - 1), pc(D_(sc["2028"]["capex_scale_on_all_buyers"]) - 1)
    bc, am, b8 = VL["years"]["2027"]["broadcom"], VL["years"]["2027"]["amd"], VL["years"]["2028"]["broadcom"]
    beat = sorted(D_(v) - 1 for v in RC["capex_base_rate"]["actual_over_year_ahead_consensus"].values())
    cx = RT["capex_2027"]["ours"]

    def tri(a):
        return f"{hue(a[1])} <span class='dimr'>({hue(a[0])}{NDASH}{hue(a[2])})</span>"
    vrows = [
        ["Nvidia data-center revenue: its own outlook for 2027; Street compilations for 2028, calendar year, $B",
         tri(n7["outlook_cy_b_p10_p50_p90"]), tri(n8["outlook_cy_b_p10_p50_p90"])],
        ["Nvidia revenue that the buyers’ budgets fund in our model, $B", tri(n7["funded_b_p10_p50_p90"]), tri(n8["funded_b_p10_p50_p90"])],
        ["Chance that the outlook needs more money than the budgets give", pce(n7["p_outlook_above_funded"]), pce(n8["p_outlook_above_funded"])],
        ["Capex beat, on every buyer, that funds the outlook", s27, s28],
        ["Chance that the chips this money buys pass the factories’ ceiling", pce(t7["p_gw_if_met_above_physical"]), pce(t8["p_gw_if_met_above_physical"])],
    ]
    vtab = table(["Money test against the chip makers’ outlooks", "2027", "2028"], vrows, num=(1, 2), colw=["60%", "20%", "20%"])
    return f"""
<section id="decision">
<h2>Decision page for the investment committee</h2>
<div class="call dec">
<p class="lead"><b>The call (as of {AS_OF}):</b> power is the limit in 2026. From 2027 the limit can be on either side.</p>
<ul>
<li><b>Outside forecasts weighted in:</b> chips are the limit in {pce(rec['2027'])} of cases in 2027, {pce(rec['2028'])} in 2028 and {pce(rec['2030'])} in 2030 {lb('E')} (the model alone: {pce(ins['2027'])}, {pce(ins['2028'])} and {pce(ins['2030'])}).</li>
<li><b>On-time base rates:</b> if each evidence grade of our power path arrives at the rate that 2025{NDASH}2026 projects kept, 2027 power falls to {hu(_brp('mid', 2027), 1)} GW, below the break-even. Chips are then the limit in {pce(_brc('mid', 2027))} of cases in 2027 and {pce(_brc('mid', 2028))} in 2028 {lb('I')}.</li>
<li><b>Back-test:</b> {_BT['n_phases']} phases of named 2025{NDASH}2026 projects give {hue1(_brp('backtest', 2027))} GW for 2027, and chips are then the limit in {pce(_brc('backtest', 2027))} of 2027 cases {lb('E')}; we keep the mid rates.</li>
</ul>
<p><b>What it means {lb('I')}:</b> underwrite AI credit to survive both directions, because the loss changes sides with the pace of power.</p>
<ul>
<li><b>Slow power leaves chips idle and hurts GPU lenders.</b> At the on-time rates of past projects this is the nearer risk: {hu(_BRC['mid']['idle_chips_end_2027_gw'][1], 1)} GW of chips wait for power at the end of 2027 (median, in our chip path; {hu(_CBR['cases']['mid']['idle_chips']['2027']['idle_stock_end_gw'][1], 1)} GW on the reconciled chip mix), and the yearly cost of idle chips (depreciation and financing) in 2027 rises from ${hu(_cic('base', 2027))}B to ${hu(_cic('mid', 2027))}B (mean, on the reconciled chip mix), and to ${hu(_cic('backtest', 2027))}B at the back-test rates of named projects. Against their 2027 capex, OpenAI and Anthropic with their SPVs carry the most ({hu(_ccx('mid', 'labs'))}%; {hu(_ccx('mid', 'labs', 2))}% at P90), then the neoclouds and xAI ({hu(_ccx('mid', 'neo'))}%) and Oracle ({hu(_ccx('mid', 'oracle'))}%) {lb('E')}.</li>
<li><b>Named AI debt is not the weak spot:</b> {pc(_DSA['on_or_grade_1_share'])} of ${hu(_DSA['total_b'])}B of named 2025{NDASH}2026 loans and bonds sits on power that is on or has grade-1 evidence, and a year of interest on its late part is about ${hu(_DS['interest_on_late_debt_mid_b']['total']['2027'], 2)}B in 2027 (${hu(_DS['interest_on_late_debt_backtest_b']['total']['2027'], 2)}B at the back-test rates) {lb('E')}; the exception is Project Jupiter (${hu(_DSJ['size_b'])}B on grade-3 power, quoted 89{NDASH}91 cents).</li>
<li><b>Fast power with capped money leaves sites idle and hurts landlords and plant owners.</b></li>
<li><b>The scarcity rent (profit above a normal margin) sits on the chip side:</b> it earns {span_pc(csh)} of the 2028 rent pool in each of the four worlds below {lb('E')}.</li>
<li>{equity_line()}</li>
</ul>
<p class="conv"><b>Conviction:</b> high for 2026; low for the direction in 2027; medium-low for 2028; low for 2029{NDASH}2030.</p>
<ul class="conv">
<li><b>2027:</b> documents with a 2027 date support {pc(EV27['grades']['1']['share'] + EV27['grades']['2']['share'])} of the power that the model switches on; if more than {pc((BASE[2027]['total_on'][1] - EV27['breakeven']['power_switched_on_gw']) / (EV27['grades']['3']['total_gw'] + EV27['grades']['4']['total_gw']))} of the rest slips, power is the limit {lb('I')}. On-time base rates by evidence grade give 2027 {hu(_brp('mid', 2027), 1)} GW ({_brr(2027)}), {_vsb(_brp('high', 2027), EV27['breakeven']['power_switched_on_gw'], 1e9)} the break-even of {hu(EV27['breakeven']['power_switched_on_gw'], 1)} GW {lb('I')}.</li>
<li><b>2028:</b> documents support {pc(EV28['grades']['1']['share'] + EV28['grades']['2']['share'])}; if more than {pcr(EV28['breakeven']['path_scaled']['slip_share_of_grades_3_and_4'], EV28['breakeven']['simple']['slip_share_of_grades_3_and_4'])} of the rest slips, power is the limit. The outside views go from {hu(_OV8[0], 1)} to {hu(_OV8[-1], 1)} GW with a median of {hu(EV28['outside_median_gw'], 1)} GW ({_vsb(EV28['outside_median_gw'], EV28['breakeven']['simple']['power_switched_on_gw'], EV28['breakeven']['path_scaled']['power_switched_on_gw'])} the break-even of {hu(EV28['breakeven']['simple']['power_switched_on_gw'], 1)}{NDASH}{hu(EV28['breakeven']['path_scaled']['power_switched_on_gw'], 1)} GW), and on-time base rates give {hu(_brp('mid', 2028), 1)} GW ({_brr(2028)}) {lb('I')}.</li>
<li><b>Texas</b> holds {pcr(_TX8['share'], _TX8['share_high'])} of the 2028 number: with no new Texas power in 2028, the reconciled chance that chips are the limit falls from {pce(_txr('base'))} to {pcr(_txr('no_new_texas_power_pro_rata'), _txr('no_new_texas_power_texas_sites'))} {lb('I')}.</li>
<li><b>The first hard test of the money side</b> is the 2027 capex guides of Alphabet, Amazon, Meta and Microsoft (about 28 January to 4 February 2027).</li>
<li><b>What turns the call</b> {lb('E')}: the world weights are our judgment, so we measured how far they must move. 2028 turns to power with {_q(_WB8['a_turn_at_b_now'] * 100, 0) - _q(_WBA['a_now'] * 100, 0)} more points of weight on the slow power worlds ({pc(_WBA['a_now'])} to {pc(_WB8['a_turn_at_b_now'])}), or with a full-year 2027 count of US power switched on of {hu(_WBT['2028'])} GW or less (our basis). Money alone turns 2028 only if the weight on ample money rises from {pc(_WBA['b_now'])} to {pc(_WB8['b_turn_at_a_now'])}, or if the January sum of the four 2027 capex guides is about ${r10(_CGT['2028'])}B or more (a guide also moves the chips inside each world). 2027 turns to chips at a count of about {hu(_WBT['2027'])} GW, or at a guide sum of about ${r10(_CGT['2027'])}B or less if a weak guide does not also slow the power build. Section 9 has the tests.</li>
</ul>
</div>
<h3>The call in numbers</h3>
<p class="kn">New US AI capacity in facility GW (medians) and the share of model runs in which chips, not power, are the limit {lb('E')}. The on-time base rates and the break-evens cover 2027{NDASH}2028 only. The doc’s Decision page has the same table.</p>
{call_table()}
<h3>Four worlds</h3>
<p class="kn">Two questions sort the outcomes into four worlds: does power arrive at our pace or near it, and does money cap the chips? Each world runs on the same draws {lb('E')}. Compare the rows: when power is slow, chips wait and the cost is on chips; when power arrives and money caps chips, sites wait and the cost moves to power assets by 2030.</p>
{four}
<p class="note aft">Idle cost = depreciation and capital charge on idle chips, plus fixed charges on idle power, $B a year (mean of the runs; 2030 includes one-off costs of cancelled plans). Rent = revenue × (margin now − normal margin). The mix uses the reconciled weights of the test against outside reports. Before the test (the inside view: 70% base case, 30% government pace) the idle cost was ${hu(ic8[0], 1)}B in 2028 and ${hu(ic0[0], 1)}B in 2030. Sources: recon/out/recon.json, supply/credit/out/credit_balance.json, supply/rent/out/rent_balance.json.</p>
<h3>What to do, by position</h3>
<p class="kn">Each exposure is hurt in a different world. Numbers are model outputs {lb('E')} across the four worlds; the stance is our inference {lb('I')}.</p>
{pos}
<p class="note aft">The rent numbers show who earns the scarcity, not what the market already pays for it. Sections 1, 4 and 5 compare it with prices for credit, for the turbine makers, the PJM plant owners, Nvidia, Broadcom and Vertiv, and for the memory makers; we have not done this for the other stocks.</p>
{book_block()}
{levels_block()}
{band_block()}
{guide_book_block()}
<h3>Where we differ from the Street</h3>
<p>{lb('E')} <b>We see less money for chips than the Street does.</b> Buyers’ budgets fund about ${hue(n7['funded_b_p10_p50_p90'][1])}B of Nvidia data-center revenue in calendar 2027 and ${hue(n8['funded_b_p10_p50_p90'][1])}B in 2028.</p>
<ul class="pts">
<li>Nvidia’s own outlook comes to about ${hue(n7['outlook_cy_b_p10_p50_p90'][1])}B for calendar 2027. Street compilations reach about ${r10(n8['outlook_cy_b_p10_p50_p90'][1])}{NDASH}{r10(n8['outlook_cy_b_p10_p50_p90'][2])}B for 2028 (FactSet about ${r10(n8['outlook_cy_b_p10_p50_p90'][0])}B) {lb('Fs')}.</li>
<li>To fund those numbers, every buyer’s capex must beat its current path by {s27} in 2027 and by {s28} in 2028.</li>
<li>Broadcom’s and AMD’s 2027 outlooks fit our budgets: Broadcom’s takes {pc(bc['xpu_share_of_served_custom_spend_p10_p50_p90'][1])} of the custom-chip spend of the buyers it serves (plausible {pcr(*bc['plausible_band'])}), and AMD’s takes {pc(am['ai_gpu_share_of_funded_amd_cluster_p10_p50_p90'][1])} of the AMD-cluster spend (plausible {pcr(*am['plausible_band'])}). So in 2027 the gap is specific to Nvidia.</li>
<li>In 2028 Broadcom’s projection (about $230B of AI revenue in fiscal 2028 {lb('Fs')}) also needs more money than the budgets give. It would take {pc(b8['xpu_share_of_served_custom_spend_p10_p50_p90'][1])} of the custom-chip spend of the buyers it serves, above the plausible band in {pce(b8['p_share_above_band'])} of draws.</li>
</ul>
{keep(vtab)}
<p>{lb('I')} <b>A {s27} capex beat in 2027 is plausible; no published forecast shows a {s28} beat in 2028.</b></p>
<ul class="pts">
<li>Capex beat the year-ahead consensus by {pcr(beat[0], beat[-1])} in each of 2024{NDASH}2026.</li>
<li>A {s28} beat in 2028 needs the top of that history. Published capex forecasts for 2028 run +9% (consensus) to +17% growth, and SemiAnalysis’s accelerator capex +21% {lb('Fs')}.</li>
<li>If the money comes, it buys mostly price, not more chips: in 2027 the chips it would fund pass the factories’ ceiling in {pce(t7['p_gw_if_met_above_physical'])} of draws. So a capex beat raises the chip makers’ rent first and the GW count second.</li>
<li>The test is the 2027 guides of Alphabet, Amazon, Meta and Microsoft: ${hu(cx[1])}B or less says money caps chips; more than ${hu(cx[2])}B says money is ample. A sum of about ${r10(_CGT['2027'])}B or less turns 2027 to chips, and about ${r10(_CGT['2028'])}B or more turns 2028 to power (WP98). Section 9 gives the signposts that point to a world: the capex guides, and the 2027 delivery counts from March 2027.</li>
</ul>
{street_tokens()}
{street_credit()}
{street_turbines()}
{street_plant_owners()}
{street_nvidia()}
{street_broadcom()}
{street_vertiv()}
</section>"""


# ---------------------------------------------------------------- test against outside reports ----
RECON_ROWS = [
    ("Power", [
        ("power_2026", "Power switched on, 2026"), ("power_2027", "Power switched on, 2027"),
        ("power_2028", "Power switched on, 2028"), ("power_5y", "Power switched on, 2026" + NDASH + "2030"),
        ("grid_5y", "of which grid hookups, 2026" + NDASH + "2030"),
        ("onsite_5y", "of which on-site plants, 2026" + NDASH + "2030")]),
    ("Chips and money", [
        ("chips_2026", "Global AI chips, 2026"), ("chips_2027", "Global AI chips, 2027"),
        ("chips_2028", "Global AI chips, 2028"), ("chips_2030", "Global AI chips, 2030"),
        ("capex_2027", "Capex of the four large buyers, 2027"), ("capex_2028", "Capex of the four large buyers, 2028"),
        ("nvidia_fy28", "Nvidia revenue that buyers fund, 2027")]),
]
SCORE_GROUPS = [
    ("US data-center power switched on (grid plus on-site plants), GW at design peak", [
        ("power_2026", "2026"), ("power_2027", "2027"), ("power_2028", "2028"),
        ("power_2026_2028", "2026" + NDASH + "2028, total"), ("power_5y", "2026" + NDASH + "2030, total")]),
    ("Its two parts, GW", [
        ("grid_2026", "Grid hookups, 2026"), ("grid_5y", "Grid hookups, 2026" + NDASH + "2030"),
        ("onsite_2026", "On-site plants (nameplate), 2026"),
        ("onsite_2026_2028", "On-site plants (nameplate), 2026" + NDASH + "2028, total"),
        ("onsite_5y", "On-site plants (nameplate), 2026" + NDASH + "2030")]),
    ("AI chips, GW of facility power", [
        ("chips_2026", "Global shipments, 2026"), ("chips_2027", "Global shipments, 2027"),
        ("chips_2028", "Global shipments, 2028"), ("chips_2030", "Global shipments, 2030"),
        ("need_2026_2028", "US chips, 2026" + NDASH + "2028 (Morgan Stanley calls this the power need)"),
        ("us_ai_stock_2030", "US AI capacity in service in 2030, from the 2026" + NDASH + "2030 cohorts")]),
    ("Money, $B", [
        ("capex_2027", "Capex of Alphabet, Amazon, Meta and Microsoft, 2027"),
        ("capex_2027_big5", "Capex of the four plus Oracle, 2027"),
        ("capex_2028", "Capex of the four, 2028"),
        ("nvidia_fy28", "Nvidia data-center revenue that buyers fund, calendar 2027"),
        ("nvidia_2028", "Nvidia data-center revenue that buyers fund, calendar 2028")]),
    ("Energy, TWh", [("energy_2030", "US data-center electricity use in 2030 on our path")]),
]
W_NAMES_P = [("ours", "our path"), ("gov_pace", "the government pace"), ("pace_25gw", "about 25 GW a year"),
             ("pace_17gw", "about 17 GW a year"), ("sa_like", "a SemiAnalysis-like path")]
W_NAMES_C = [("ours", "our count, in which money caps chips"), ("money_x1_3", "buyers that spend 30% more"),
             ("at_capacity", "buyers that take all the supply"), ("low", "the low case")]


def _rc_fmt(t, v, big=None):
    if t["unit"].startswith("$"):
        return "$" + hu(v) + "B"
    return hue(v) if (abs(v) if big is None else big) >= 100 else hu(v, 1)


def _rc_rng(t, lo, hi):
    if lo == hi:
        return _rc_fmt(t, lo)
    if t["unit"].startswith("$"):
        return f"${hu(lo)}{NDASH}{hu(hi)}B"
    big = max(abs(lo), abs(hi))
    return f"{_rc_fmt(t, lo, big)}{NDASH}{_rc_fmt(t, hi, big)}"


def _rc_unit(t):
    return "" if t["unit"].startswith("$") else (" TWh" if "TWh" in t["unit"] else " GW")


def _rc_ours(t):
    lo, mid, hi = t["ours"]
    if t["ours_kind"].startswith("lbnl_use"):
        return (f"{_rc_fmt(t, lo)} / {_rc_fmt(t, mid)} / {_rc_fmt(t, hi)}"
                "<span class='r2'>(three use factors)</span>")
    return f"{_rc_fmt(t, mid)}<span class='r2'>({_rc_rng(t, lo, hi)})</span>"


def chart_recon():
    W = 880
    x0, x1 = 318, 716            # plot: each outside figure as a share of our number, 0% to 200%
    rh, gh, top = 30, 32, 34
    n = sum(len(it) for _, it in RECON_ROWS)
    H = top + gh * len(RECON_ROWS) + rh * n + 6

    def x(v):
        return x0 + (x1 - x0) * min(max(float(v), 0.0), 2.0) / 2.0

    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Outside figures as a share of our number, for {n} '
         f'comparisons. The table below gives every value.">']
    for tk in (0.0, 0.5, 1.0, 1.5, 2.0):
        o.append(f'<line class="{"ref" if tk == 1.0 else "grid"}" x1="{x(tk):.1f}" x2="{x(tk):.1f}" '
                 f'y1="{top - 4}" y2="{H - 4}"/>')
        o.append(f'<text class="tick" x="{x(tk):.1f}" y="{top - 12}" text-anchor="middle">{hu(tk * 100)}%</text>')
    o.append(f'<text class="tick" x="{W}" y="{top - 12}" text-anchor="end">Ours | outside median</text>')
    yy = float(top)
    for gname, items in RECON_ROWS:
        o.append(f'<text class="xl" x="0" y="{yy + gh / 2 + 7:.1f}">{E(gname)}</text>')
        yy += gh
        for tid, label in items:
            t = RT[tid]
            lo, mid, hi = t["ours"]
            olo, ohi = t["outside_range"]
            om = t["outside_median"]
            cy = yy + rh / 2
            ya, yb = cy - 5, cy + 6          # lane of the outside figures, lane of our number
            rng = _rc_rng(t, olo, ohi)
            tip = "|".join([
                label,
                f"Ours: {_rc_fmt(t, mid)}{_rc_unit(t)} ({_rc_rng(t, lo, hi)})",
                f"Outside, on our basis: {rng}{_rc_unit(t)} {DOT} {t['n_outside']} figure" + ("s" if t["n_outside"] != 1 else ""),
                f"Outside median: {_rc_fmt(t, om)}{_rc_unit(t)} {DOT} ours is {spc(t['ours_vs_outside_median_pct'] / 100, 0)} against it",
                dash(t["verdict"])])
            o.append('<g class="yr">')
            o.append(f'<rect class="bandbg" x="0" y="{yy + 1:.1f}" width="{W}" height="{rh - 2}" rx="5"/>')
            o.append(f'<text class="xs" x="12" y="{cy + 4:.1f}">{E(label)}</text>')
            if ohi > olo:
                o.append(f'<rect class="f-grey" x="{x(olo / mid):.1f}" y="{ya - 4:.1f}" '
                         f'width="{max(x(ohi / mid) - x(olo / mid), 2.0):.1f}" height="8" rx="4"/>')
            o.append(f'<rect class="f-ink" x="{x(om / mid) - 1.5:.1f}" y="{ya - 6:.1f}" width="3" height="12" rx="1.5"/>')
            o.append(f'<line class="ow" x1="{x(lo / mid):.1f}" x2="{x(hi / mid):.1f}" y1="{yb:.1f}" y2="{yb:.1f}"/>')
            o.append(f'<circle class="f-blue dot" cx="{x(1.0):.1f}" cy="{yb:.1f}" r="4.5"/>')
            o.append(f'<text class="tick" x="{W}" y="{cy + 4:.1f}" text-anchor="end">{_rc_fmt(t, mid)} | '
                     f'{_rc_fmt(t, om)}{_rc_unit(t)}</text>')
            o.append(hit(0, yy, W, rh, tip))
            o.append("</g>")
            yy += rh
    o.append("</svg>")
    return "".join(o)


def sec_recon():
    bs = RC["basis"]
    acc = bs["sources_by_access"]
    ins, rec, out, eq = (RB[k] for k in ("inside_view", "reconciled", "outside_view", "equal_weights"))
    cc = RC["chip_ceilings"]
    ss = cc["sell_side_supply_2028_on_our_basis_gw"]
    beat = sorted(Decimal(str(v)) - 1 for v in RC["capex_base_rate"]["actual_over_year_ahead_consensus"].values())
    p5, g5, o5 = RT["power_5y"], RT["grid_5y"], RT["onsite_5y"]
    sums = G["recon_sums"]
    on_load, on_np = Decimal(str(sums["btm"]["2026_2030"][1])), Decimal(str(sums["btm_nameplate"]["2026_2030"][1]))
    gap_all = Decimal(str(p5["ours"][1])) - Decimal(str(p5["outside_median"]))
    gap_grid = Decimal(str(g5["ours"][1])) - Decimal(str(g5["outside_median"]))
    gap_on = on_load - Decimal(str(o5["outside_median"])) * on_load / on_np
    gap_rest = gap_all - gap_grid - gap_on
    orow = {r["id"]: r for r in o5["rows"]}
    gs_on, cv = orow["gs_btm_5y"]["on_our_basis"][0], orow["cleanview_uc"]["on_our_basis"]
    ev = RC["evidence"]["direction_2028"]
    en = [b["mean_energized_2026_2030_gw"] for b in (ins, rec, out, eq)]

    # scorecard: every test, in groups
    assert {i for _, it in SCORE_GROUPS for i, _ in it} == set(RT)
    srows = []
    for gname, items in SCORE_GROUPS:
        srows.append(E(gname))
        for tid, label in items:
            t = RT[tid]
            cb, ca = t["conviction_before"], t["conviction_after"]
            vs = "ours " + spc(t["ours_vs_outside_median_pct"] / 100, 0)
            if t["ours_kind"].startswith("lbnl_use"):
                vs += ", first value"
            srows.append([E(label), _rc_ours(t), _rc_rng(t, *t["outside_range"]),
                          f"{_rc_fmt(t, t['outside_median'])}<span class='r2'>({vs})</span>",
                          dash(E(t["verdict"])), E(ca) if ca == cb else f"{E(cb)} → {E(ca)}"])
    score = table(["What we compare", f"Ours: P50 (P10{NDASH}P90)", "Outside range, on our basis",
                   "Outside median (ours against it)", "Verdict", "Conviction, before → after"],
                  srows, num=(1, 2, 3), colw=["27%", "12%", "12%", "13%", "24%", "12%"])

    # the calls under four sets of weights
    def col(b):
        e8, e0, p = b["end_2028"], b["end_2030"], b["p_chips_bind"]
        return [pce(p["2027"]), pce(p["2028"]), pce(p["2030"]),
                pce(e8["p_idle_power_gt_gw"]["20"]), pce(e8["p_idle_chips_gt_gw"]["20"]),
                pce(e0["p_idle_power_gt_gw"]["20"]), pce(e0["p_idle_chips_gt_gw"]["20"]),
                pce(e0["p_neither_stock_above_20_gw"]), hue(b["mean_energized_2026_2030_gw"])]
    names = ["Chips are the limit, 2027", "Chips are the limit, 2028", "Chips are the limit, 2030",
             "More than 20 GW of power without chips, end-2028", "More than 20 GW of chips without power, end-2028",
             "More than 20 GW of power without chips, end-2030", "More than 20 GW of chips without power, end-2030",
             "Neither, end-2030", f"US AI capacity that starts in 2026{NDASH}2030, GW (mean)"]
    cols = [col(b) for b in (ins, rec, out, eq)]
    odds = table(["", "Inside view (before the test)", "Reconciled (our judgment)", "Outside view (stress test)",
                  "Equal weights (no judgment)"],
                 [[(names[i], "kw")] + [c[i] for c in cols] for i in range(len(names))], num=(1, 2, 3, 4),
                 colw=["36%", "16%", "16%", "16%", "16%"])
    wp, wc = rec["weights"]["power"], rec["weights"]["chips"]
    wtxt_p = "; ".join(f"{pc(wp[k])} on {nm}" for k, nm in W_NAMES_P)
    wtxt_c = "; ".join(f"{pc(wc[k])} on {nm}" for k, nm in W_NAMES_C)
    why = rec["why"][4:] if rec["why"].startswith("[E] ") else rec["why"]
    linked = [r["p_chips_bind"]["2028"] for r in RC["blends_with_linked_sides"]["rows"] if r["weights"] == "reconciled"]
    lk = pce(min(linked)) if pce(min(linked)) == pce(max(linked)) else f"{pce(min(linked))}{NDASH}{pce(max(linked))}"

    # four worlds
    fw = RC["four_worlds"]
    frows = []
    for w in fw["sets"]["reconciled"]:
        tx = fw["texts"][w["id"]]
        frows.append([f"<b>{E(tx['name'])}</b><span class='r2'>{dash(E(tx['who']))}</span>", pc(w["p_world"]),
                      pce(w["p_chips_bind"]["2028"]), pce(w["end_2030"]["p_idle_power_gt_20_gw"]),
                      pce(w["end_2030"]["p_idle_chips_gt_20_gw"]), hu(w["mean_energized_2026_2030_gw"]),
                      E(tx["rent"]), E(tx["risk"])])
    four = table(["World, and who holds this view", f"Weight {lb('E')}", "Chips are the limit, 2028",
                  "Power without chips, more than 20 GW, end-2030", "Chips without power, more than 20 GW, end-2030",
                  f"Capacity that starts, 2026{NDASH}2030, GW", "Where the rent stays", "Where the credit risk sits"],
                 frows, num=(1, 2, 3, 4, 5), colw=["21%", "7%", "8%", "10%", "10%", "8%", "18%", "18%"])

    # what flips the call
    be = RC["breakeven_power"]
    brow = []
    for y in ("2027", "2028"):
        t = RT["power_" + y]
        brow.append([(y, "k"), hu(be["our_chips"][y]["total_on_gw"], 1), hu(be["chips_at_capacity"][y]["total_on_gw"], 1),
                     f"{hu(t['ours'][1], 1)} ({hu(t['ours'][0], 1)}{NDASH}{hu(t['ours'][2], 1)})",
                     hu(t["outside_median"], 1), f"{hu(t['outside_range'][0], 1)}{NDASH}{hu(t['outside_range'][1], 1)}"])
    flip = table(["Year", "Even odds if money caps chips (our count)", "Even odds if buyers take all supply",
                  f"Our path, P50 (P10{NDASH}P90)", "Outside median", "Outside range"], brow, num=(1, 2, 3, 4, 5))
    lo28, hi28 = be["our_chips"]["2028"]["total_on_gw"], be["chips_at_capacity"]["2028"]["total_on_gw"]

    # back-test, revisions, limits
    bt = table(["Test", "Ours", "Outside measure", "Result"],
               [[(dash(E(b["item"])), "kw"), dash(E(b["ours"])), dash(E(b["outside"])), dash(E(b["result"]))]
                for b in RC["backtest"]], colw=["20%", "25%", "25%", "30%"])
    rv = table(["Who", "What", "The forecast at each update", "Change"],
               [[(E(r["who"]), "kw"), E(r["what"]),
                 " → ".join(f"{hu(v)} <span class='dimr'>({E(d)})</span>" for d, v in r["path"]), spc(r["change"], 0)]
                for r in RC["revisions"]], num=(3,), colw=["20%", "30%", "40%", "10%"])
    uc = RC["under_construction"]
    up = uc["paths"]
    nc = "".join(f"<li>{lbs(dash(E(x)))}</li>" for x in RC["not_checked"])
    ms_need, ms_sup = RT["need_2026_2028"]["outside_median"], {r["id"]: r for r in RT["power_2026_2028"]["rows"]}["ms_supply"]["mid"]
    us3, gl3 = sums["chip_us"]["2026_2028"][1], sums["chip_global"]["2026_2028"][1]
    return f"""
<section>
<h2 id="recon">Test against outside reports: what holds and what does not</h2>
<p><b>The chip side and the 2026 call hold. Our power path is inside the outside views for 2027 and 2028. From 2029 it does not hold as a point value: only SemiAnalysis is above it.</b> We put {bs['n_figures']} figures from {bs['n_sources']} outside sources on our basis (new US facility GW a year at design peak) and scored {bs['n_tests']} of our numbers against them. The sources are government and reliability bodies (LBNL for the Department of Energy, EIA, Census, NERC), utilities, industry research (S&amp;P and 451 Research, BloombergNEF, Wood Mackenzie, JLL, CBRE, SemiAnalysis, Epoch AI) and sell-side research (Goldman Sachs, Morgan Stanley, JPMorgan, Nomura, Bernstein). We read {acc['[F]']} of them in the original {lb('F')}. The other {acc['[F, secondary]']} came through press reports and search summaries {lb('Fs')}. Outside figures are as of {iso_long(bs['as_of'])}. Each figure has a kind. Forecasts and actual counts make the outside median. Floors (projects in operation or under construction) and ceilings (equipment reserved, supply limits) are bounds, shown apart. Plans and history are shown only.</p>
<ul>
<li><b>Holds.</b> Power is the limit in 2026. Global chips shipped in 2026 and 2027: {hu(RT['chips_2026']['ours'][1], 1)} and {hu(RT['chips_2027']['ours'][1], 1)} GW, against outside medians of {hu(RT['chips_2026']['outside_median'], 1)} and {hu(RT['chips_2027']['outside_median'], 1)} GW. Vendors{RSQ} reported quarters give {pc(CHN['checks']['epoch_measured_2026']['share_measured'])} of Epoch AI{RSQ}s 2026 count; at the latest guides that count gives {hu(CHN['checks']['epoch_measured_2026']['facility_gw']['epoch_filled_at_guides'][0], 1)}{NDASH}{hu(CHN['checks']['epoch_measured_2026']['facility_gw']['epoch_filled_at_guides'][1], 1)} GW, our P10, and power still binds (WP56) {lb('F')} / {lb('E')}. The 2028 factory ceiling for chips: {hu(cc['capacity_ceiling_2028_gw_p10_p50_p90'][1], 1)} GW, against {hu(ss['nom_2028'], 1)} GW (Nomura), {hu(ss['bern_2028'], 1)} GW (Bernstein) and {hu(ss['sa_chips_2028'], 1)} GW (SemiAnalysis before its cut).</li>
<li><b>Inside the range.</b> US power switched on in 2027: {hu(RT['power_2027']['ours'][1], 1)} GW, against an outside median of {hu(RT['power_2027']['outside_median'], 1)} GW. In 2028: {hu(RT['power_2028']['ours'][1], 1)} GW, against {hu(RT['power_2028']['outside_median'], 1)} GW, with the outside views at {hu(_OV8[0], 1)}{NDASH}{hu(_OV8[-1], 1)} GW. Goldman Sachs’s US note of 24 November 2026 ({hu(_GS[2027])} GW in 2027 and {hu(_GS[2028])} GW in 2028, cut for past delays) moved the 2028 median up from 23.3 GW {lb('Fs')}. Read with hybrid sites in both of its shares, Rystad’s 2027 split agrees with ours on on-site power: a quarter of more than 30 GW is {hu(_MX['rystad_2027_on_our_basis']['onsite_all_gw'][0], 1)}{NDASH}{hu(_MX['rystad_2027_on_our_basis']['onsite_all_gw'][1], 1)} GW on our basis, against our {hu(_MX['ours']['2027']['onsite_load_gw'], 1)} GW. Its higher total is in PJM: about {hu(_MX['pjm_2027']['rystad_2027_gw'][0])} GW, against our {hu(_MX['pjm_2027']['ours_hookups_2027_gw'][1], 1)} GW and the {hu(_MX['pjm_2027']['preview']['implied_hookups_2027_gw_low_mid_high'][0], 1)}{NDASH}{hu(_MX['pjm_2027']['preview']['implied_hookups_2027_gw_low_mid_high'][2], 1)} GW that PJM’s own preview of 18 December implies {lb('I')}. If the 15% that does not rely on the grid is all of Rystad’s on-site power, 2027 is {hu(_MX['combos_2027']['strict_reading']['gw'][0], 1)}{NDASH}{hu(_MX['combos_2027']['strict_reading']['gw'][1], 1)} GW, at the break-even. On-time base rates by evidence grade give less: {hu(_brp('mid', 2027), 1)} GW in 2027 and {hu(_brp('mid', 2028), 1)} GW in 2028 {lb('I')}. A back-test of those rates with named projects gives {hue1(_brp('backtest', 2027))} GW and {hu(_brp('backtest', 2028), 1)} GW {lb('E')}.</li>
<li><b>Does not hold as a point value.</b> US power switched on in 2026{NDASH}2030: {hu(p5['ours'][1])} GW, against an outside median of {hu(p5['outside_median'], 1)} GW. On-site power is {pc(gap_on / gap_all)} of that gap. We have {hu(on_np, 1)} GW of on-site nameplate. Goldman Sachs has {hu(gs_on)} GW. Cleanview counts {hu(cv[0])}{NDASH}{hu(cv[1])} GW in operation or under construction.</li>
<li><b>Open.</b> Does money cap chips in 2028? Our count gives {hu(RT['chips_2028']['ours'][1], 1)} GW. Supply models in which buyers take all supply give {hu(min(ss.values()), 1)}{NDASH}{hu(max(ss.values()), 1)} GW. Capex beat the year-ahead consensus by {pc(beat[0])} to {pc(beat[-1])} in each of 2024{NDASH}2026. Of the outside views that take a side on 2028, {len(ev['against'])} say that power stays short and {len(ev['for'])} support a limit from chips or money.</li>
<li><b>Stable.</b> About {hu(min(en))}{NDASH}{hu(max(en))} GW of US AI capacity starts in 2026{NDASH}2030 under every set of weights. The volume is robust. Which side waits is not.</li>
</ul>
<figure class="viz-root">
<p class="ft">We are inside the outside views on power for 2027{NDASH}2028, above them on five-year power, and below them on chips and money from 2028</p>
<p class="fs">Each outside figure as a share of our number (our P50 = 100%). Grey bar = range of the outside figures on our basis. Dark mark = their median. Blue = our P50 with our P10{NDASH}P90 range (for capex: our mode with our low{NDASH}high range).</p>
{legend([("Range of the outside figures", "grey"), ("Outside median", "ink"), ("Our number and our range", "blue")])}
{chart_recon()}
<figcaption>A row with one outside figure shows the median mark only. On five-year power and on chips, the differences push our model the same way: more power and fewer chips than the outside views mean that chips become the limit sooner. For 2028 power the outside median is above ours, because of Goldman Sachs’s US note. Source: recon/out/recon.json.</figcaption>
</figure>
{score}
<p class="note aft">Conviction is ours {lb('E')}. “Ours against it” = our P50 ÷ the outside median − 1. For capex our number is the mode, with the low and the high of our range. The full list of {bs['n_figures']} figures, with each conversion, is in recon/out/scorecard.md.</p>
<h3>The calls, before and after the test</h3>
<p class="kn">We ran the model in 20 worlds: 5 power paths × 4 chip cases, on the same draws. Then we blended the worlds with four sets of weights. The reconciled set is our judgment {lb('E')}. The other three show how much the result depends on that judgment.</p>
{odds}
<p class="note aft"><b>Reconciled weights</b> {lb('E')}. Power: {wtxt_p}. Chips: {wtxt_c}. <b>Why.</b> {dash(E(why))} <b>Checks.</b> With equal weight on each of the 20 worlds, the 2028 figure is {pce(eq['p_chips_bind']['2028'])}. If more money goes together with more power (a correlation of 0.3 to 0.7 between the two sides), it is {lk}.</p>
<h3>Four worlds</h3>
<p class="kn">Two questions sort the 20 worlds into four. Does power arrive at our pace or near it? Does money cap the chips? The base case of this report is the first world.</p>
{four}
<h3>What flips the call</h3>
<p>The table gives the US power switched on, in GW, at which the odds are even. <b>For 2028: below about {hu(lo28)} GW, power is the limit. Above about {hu(hi28)} GW, chips are the limit. Between the two, the buyers’ money decides.</b> {dash(E(RT['power_2028']['who_is_more_likely_right']))}</p>
<p>For 2027 the even point ({hu(be['our_chips']['2027']['total_on_gw'], 1)}{NDASH}{hu(be['chips_at_capacity']['2027']['total_on_gw'], 1)} GW) is inside the range that we defend from site evidence ({hu(EV27['scenarios']['onsite_tracker_pace']['total_on'][1], 1)}{NDASH}{hu(BASE[2027]['total_on'][1], 1)} GW). So 2027 is a coin toss, and the range matters more than the point. At the on-time rates of 2025{NDASH}2026 projects, 2027 gets {hu(_brp('mid', 2027), 1)} GW ({_brr(2027)}), below the even point: the base rates tip 2027 to power {lb('I')}.</p>
<p><b>The items not in the call, together (WP129).</b> Small sites (WP81), fiber (WP64), the 2028 HBM slip (WP124) and its memory tax (WP126) all lean toward chips as the limit, and the call folds none of them in. Run together in the gap model{RSQ}s own draws, they move the reconciled share in which chips are the limit from {pc(OSR['steps']['stored']['blends']['reconciled']['2027'])} to {pc(OSR['steps']['all']['blends']['reconciled']['2027'])} in 2027 and from {pc(OSR['steps']['stored']['blends']['reconciled']['2028'])} to {pc(OSR['steps']['all']['blends']['reconciled']['2028'])} in 2028 {lb('E')}. At the on-time base rates, 2027 stays a power year even with every item: {pc(OSR['base_rate_reading']['mid']['stored']['2027'])} becomes {pc(OSR['base_rate_reading']['mid']['all']['2027'])}, and {pc(OSR['base_rate_reading']['backtest']['stored']['2027'])} becomes {pc(OSR['base_rate_reading']['backtest']['all']['2027'])} at the back-test rates {lb('E')}. So 2027 turns on how much power arrives on time, not on the chip-side items {lb('I')}. Source: recon/out/one_sided_run.json.</p>
<p><b>Both sides together (WP130).</b> The named power shocks of the shock ladder (a Jupiter slip, generator rules, moratoriums, PJM and Northern Virginia hookup holds) lean the other way, and each side was run before with the other side as stored. Run together on the same draws, with every chip-side item, the reconciled 2027 share is {pc(TSC['base']['all']['blends']['reconciled']['2027'])} with no shock and {pc(TSC['jupiter']['all']['blends']['reconciled']['2027'])} if the Jupiter project slips a year, but {pc(TSC['standby_half']['all']['blends']['reconciled']['2027'])} if grid rules push generator cover to half of load and {pc(TSC['pjm_hold_likely']['all']['blends']['reconciled']['2027'])} in the likely PJM case {lb('E')}. The chip-side items are worth about {hu(TEV['2027']['all_to_the_call']['cut_gw'], 1)} GW of 2027 power: a same-year cut of that size takes the share back to the call{RSQ}s {pc(TSR['the_call_reconciled']['2027'])} {lb('E')}. As stored, {hu(-TEV['2027']['stored_to_one_half']['cut_gw'], 1)} GW more power in 2027 makes the odds even; with every chip-side item, a cut of {hu(TEV['2027']['all_to_one_half']['cut_gw'], 1)} GW does. So the direction of 2027 turns on about 1 GW of 2027 power, a few percent of what we expect to switch on {lb('I')}. 2028 leans to chips unless 2028 power shocks pass about {hu(TEV['2028']['all_to_one_half']['cut_gw'], 1)} GW ({hu(TEV['2028']['stored_to_one_half']['cut_gw'], 1)} GW as stored) {lb('E')}. Source: recon/out/two_sided_run.json.</p>
{keep(flip)}
<h3>The back-test: 2025 and 2026</h3>
<p>For the two years with reported results, the model was within 3% on the chips sold and within 4{NDASH}11% on the power added. Two years of back-test cannot confirm the 2028 power path: that path depends on on-site plants and grid hookups that do not exist yet.</p>
{bt}
<h3>Why we differ on power, and who is more likely right</h3>
<ul>
<li><b>Where the gap is.</b> For 2026{NDASH}2030 we are {hu(gap_all, 1)} GW above the outside median. The grid line is {hu(gap_grid, 1)} GW of that ({pc(gap_grid / gap_all)}), on-site power is {hu(gap_on, 1)} GW ({pc(gap_on / gap_all)}), and the rest is {hu(gap_rest, 1)} GW ({pc(gap_rest / gap_all)}).</li>
<li><b>What is under construction.</b> JLL counts {hu(uc['jll_north_america_mid_2026_gw'])} GW under construction in North America (mid-2026). Wood Mackenzie counts {hu(uc['wood_mackenzie_us_q3_2026_gw'])} GW in the US (Q3 2026) {lb('Fs')}. From mid-2026 to the end of 2028 our path switches on {hu(up['ours']['gw_mid_2026_to_end_2028'], 1)} GW: {pc(up['ours']['share_of_jll'])} of JLL’s count and {pc(up['ours']['share_of_wood_mackenzie'])} of Wood Mackenzie’s. The pace of about 25 GW a year needs {hu(up['pace_25gw']['gw_mid_2026_to_end_2028'], 1)} GW ({pc(up['pace_25gw']['share_of_jll'])} and {pc(up['pace_25gw']['share_of_wood_mackenzie'])}). So our path needs almost every project that is now under construction to finish by the end of 2028. That is possible. It leaves no room for delay {lb('I')}.</li>
<li><b>Morgan Stanley’s shortfall.</b> Its US power need through 2028 is {hu(ms_need)} GW, against {hu(ms_sup)} GW of supply. The need equals our count of global chips for 2026{NDASH}2028 ({hu(gl3, 1)} GW). Our US count is {hu(us3, 1)} GW. With our US count the shortfall is about {hu(Decimal(str(us3)) - Decimal(str(ms_sup)))} GW, not {hu(Decimal(str(ms_need)) - Decimal(str(ms_sup)))} GW {lb('I')}. We could not read its conversion from chips to US power.</li>
<li><b>Outside forecasts move up.</b> {dash(E(RC['revisions_note']))}</li>
</ul>
{keep(rv)}
<p><b>Our judgment</b> {lb('I')}. On chips and money the outside views are more likely right than our base for 2028: capex beat the consensus three years in a row, and our money count is the input with the weakest evidence. On power for 2027{NDASH}2028 the outside views now bracket our path, and on-time base rates by evidence grade sit below it ({hu(_brp('mid', 2027), 1)} and {hu(_brp('mid', 2028), 1)} GW). On power for 2029{NDASH}2030 the truth is more likely between the outside median and our path than at either end: the outside forecasts keep moving up, but our path needs every project to finish on time. So we give our own base case about one third of the weight, not all of it.</p>
<h3>What we could not check</h3>
<ul>{nc}</ul>
<p class="note aft">What would raise confidence most: the primary sell-side notes (to check their units and conversions), and expert calls on energization dates for 2027{NDASH}2028.</p>
</section>"""


def link_path(lid, years=("2026", "2027", "2028", "2030")):
    for l in R["rent_links"]:
        if l["id"] == lid:
            return " → ".join(bn(l["rent_path_b"][y][1]) for y in years)
    raise KeyError(lid)


# ---------------------------------------------------------------- tokens and the money side (WP57, 18 December 2026) ----
def street_tokens():
    """Street item on the Decision page: scarce tokens are the best case against our money view (chain step 8, WP57)."""
    ml = CHN["step8_tokens"]["money_link"]
    y8, tk, mp = ml["by_year"]["2028"], ml["tokens_2028"], ml["money_vs_physical_2028"]
    us = y8["us_chips_gw_p50_by_chip_path"]
    nv = {w: v["by_link_p50_b"]["nvidia"]["2028"] for w, v in R["worlds"]["worlds"].items()}  # WP76: raw values (the chain keeps the stored copy)
    cx = RT["capex_2027"]["ours"]
    r20, be = GR["rent_levels"]["after_20pct"], GR["break_even_usd_per_gpu_hr_at_modes"]
    p10 = GR["money_cases"]["cases"]["neo_p10_path"]
    bf, bc = BK["five_sellers"], BK["cases"]["cases"]
    lc, lk = LP["both_labs"]["coverage_scaled_p10_p50_p90"], LP["both_labs"]["money_cut_gw_p10_p50_p90"]
    lpc = LP["cases"]["cases"]["p50"]
    fcz, fcl = FC["cases"]["cases"], FC["cuts"]["closed"]["total_gw_p10_p50_p90"]
    mwk, md27, mbs = MLD["combos"]["weak_no_choice"], MLD["combos"]["disappoint_2027"], MLD["base"]
    mr28, mpr = MLD["room"]["reconciled_2028_to_power"], _mlad_ranges()["power"]
    return f"""<p>{lb('I')} <b>Scarce tokens are the best case against our money view; they matter most in 2028.</b></p>
<ul class="pts">
<li>At the latest 4{NDASH}6× a year, token demand outgrows the fleet in 2028 in {pcr(tk['p_short_base']['4x'], tk['p_short_base']['6x'])} of draws (break-even {hu(tk['breakeven_growth_x_a_year_p50'], 2)}× a year; at 4× on Epoch{RSQ}s trends, {pcr(*sorted(tk['p_short_at_4x_epoch_trends']))}) {lb('E')}. Scarce tokens hold token prices and lab revenue, which fund capex beats {lb('I')}.</li>
<li>Unlike 2027, money, not the physical ceiling, caps chips in 2028: the money ceiling is below the physical ceiling in {pc(mp['p_money_below_physical'])} of draws ({hu(mp['money_ceiling_global_gw_p50'], 1)} against {hu(mp['physical_ceiling_global_gw_p50'], 1)} GW of global chips). So a beat buys GW as well as price: US chips {hu(us['money_x1_3'], 1)}{NDASH}{hu(us['at_capacity'], 1)} GW against {hu(us['ours'], 1)} GW, and Nvidia{RSQ}s 2028 rent ${span([nv['ample_arrives'], nv['ample_slow']])}B against ${span([nv['caps_arrives'], nv['caps_slow']])}B {lb('E')}.</li>
<li>The 2028 call still leans to chips. In the reconciled view, chips are the limit in {pc(y8['p_chips_limit_money_caps_chips'])} of runs when money caps chips and in {pc(y8['p_chips_limit_money_ample'])} when it is ample. Power becomes the likelier limit only if the money-ample worlds pass {pc(y8['money_ample_weight_for_one_half'])} ({pc(ml['weights']['money_ample'])} now). In the base model, chips stay the limit even at the physical ceiling ({pce(y8['p_chips_limit_base_model_by_chip_path']['at_capacity'])} of runs) {lb('E')}.</li>
<li>The test is the token counts that Google and Microsoft report each quarter. Growth of 5× a year or more into mid-2027, with the four capex guides above ${hu(cx[2])}B, moves weight to the money-ample worlds; 3× or less leaves money as the cap {lb('I')}.</li>
<li>GPU rents give the first price test, and it is mixed. Blackwell rents fell about 10% in November and some multiyear rates 20% or more, while the H100 index and Google{RSQ}s API prices rose {lb('Fs')}. At ${hu(r20['usd_per_gpu_hr'], 2)} an hour a new GB300 still clears backstopped debt (${hu(be['backstopped_ddtl']['5'], 2)} break-even), but it misses a neocloud{RSQ}s own cost of capital in {pc(r20['p_miss_neocloud_funding'])} of draws. Even neocloud capex at its P10 adds only {hu(p10['2028_delta']['p_chips_bind_pts'], 1)} points to the 2028 chance that chips bind {lb('E')} (<a href="#gpurents">section 1</a>).</li>
<li>Cloud backlogs give the order-book test, and they show no money shortfall. The five cloud sellers{RSQ} AI backlog pays for {hu(bf['gw_sold_p10_p50_p90'][1], 1)} GW on full contracts, {hu(bf['cover_of_2026_2027_build_p10_p50_p90'][1], 2)}{TIMES} what our money builds for them under contract in 2026{NDASH}2027. Bookings in the latest quarter ({hu(bf['gw_booked_per_yr_latest_q_pace_p10_p50_p90'][1], 1)} GW a year) about match their 2028 contracted build. Back at the 12-month pace, the 2028 chance that chips bind falls {hu(-bc['pace_12m_p50']['2028_delta']['p_chips_bind_pts'], 1)} points {lb('E')} (<a href="#backlog">section 1</a>).</li>
<li>The labs{RSQ} own plans give the payer test, and they fall short in 2028. OpenAI{RSQ}s and Anthropic{RSQ}s plans cover {hu(lc['2027'][1], 2)} of the compute bill our money view implies for them in 2027 and {hu(lc['2028'][1], 2)} in 2028 (scaled so that 2026 is paid). Unless they beat their plans or raise more, our 2028 money falls {hu(lk['2028'][1], 1)} GW and the 2028 chance that chips bind rises {hu(lpc['2028_delta']['p_chips_bind_pts'], 1)} points {lb('E')} (<a href="#labpayer">section 1</a>).</li>
<li>The cloud buyers{RSQ} cash flow gives the funding test: they can pay, so the risk is choice. Even with bond and stock markets shut in 2027{NDASH}2028, Alphabet, Amazon, Microsoft, Meta and Oracle leave only {hu(fcl['2027'][1], 1)} GW (2027) and {hu(fcl['2028'][1], 1)} GW (2028) of our money unpaid (P50). If the four investment-grade names hold free cash flow at zero in 2028, our 2028 money falls {hu(fcz['fcf_zero_2028']['cut_gw']['2028'], 1)} GW and the 2028 chance that chips bind rises {hu(fcz['fcf_zero_2028']['2028_delta']['p_chips_bind_pts'], 1)} points; if they also do it in 2027, the 2027 chance rises {hu(fcz['fcf_zero_2027_2028']['2027_delta']['p_chips_bind_pts'], 1)} points and the reconciled 2027 view turns to chips ({pc(FC['reconciled_2027']['now'])} to {pc(FC['reconciled_2027']['by_case']['fcf_zero_2027_2028']['p_chips_limit_reconciled'])}) {lb('E')} (<a href="#funding">section 1</a>).</li>
<li>Taken together, the money tests lean the call but power decides it. With no capex choice (the labs pay only what their plans allow, Oracle builds at its guided pace, neocloud capex at its P10), our money falls {hu(mwk['cut_gw_6dp']['2027'], 1)} GW in 2027 and {hu(mwk['cut_gw_6dp']['2028'], 1)} GW in 2028, and the reconciled chance that chips are the limit goes from {pc(mbs['2027']['reconciled'])} to {pc(mwk['2027']['reconciled'])} (2027) and from {pc(mbs['2028']['reconciled'])} to {pc(mwk['2028']['reconciled'])} (2028). The named power shocks move it {hu(mpr['2027'][0])}{NDASH}{hu(mpr['2027'][1])} points in 2027 and {hu(mpr['2028'][0])}{NDASH}{hu(mpr['2028'][1])} points in 2028. Only a free-cash-flow choice from 2027 by the big four clouds turns 2027 to chips ({pc(md27['2027']['reconciled'])} with the weak case); 2028 turns to power only with about {pc(mr28['money_change_gw_6dp'] / MLD['money_gw_p50_all_buyers']['2028'])} more money {lb('E')} (<a href="#moneyladder">section 1</a>).</li>
</ul>"""


# ---------------------------------------------------------------- market check (WP22, 18 December 2026) ----
def street_credit():
    """Third Street item on the Decision page: credit prices the payer, not the power (from the market check)."""
    pr = {p["id"]: p for p in MC["pairs"]}
    g_lo = pr["pair_meta"]["market_gap_bp"][0] / 100
    g_hi = pr["pair_coreweave_meta"]["market_gap_bp"][1] / 100
    l_lo, l_hi = sorted([pr["pair_meta"]["late_share_gap_pt"], pr["pair_coreweave_meta"]["late_share_gap_pt"]])
    assert l_hi < 10, "a pair with one payer shows a wide gap again: rewrite this item"
    return f"""<p>{lb('I')} <b>Credit: no gap is left between price and power in the two pairs with one payer.</b></p>
<ul class="pts">
<li>At issue, the second leg cost {hu(g_lo, 1)}{NDASH}{hu(g_hi, 2)} points more in two pairs with one payer (El Paso over Hyperion for Meta; DDTL 4.5 over DDTL 4 for CoreWeave’s Meta contract). With the evidence of 26 December 2026 (El Paso Electric’s filed plan; the owner’s date for the Dalton campus), our map puts only {hu(l_lo)}{NDASH}{hu(l_hi)} points more of its 2027{NDASH}2028 dollars late {lb('E')}. The wider gap in our earlier map came from our own weak grades for the two sites.</li>
<li>Where trouble is in the news (Project Jupiter, CoreWeave’s unsecured bonds, Oracle’s CDS), the price already carries it, and power data adds nothing.</li>
<li>The test now is a slip: the price of El Paso or DDTL 4.5 if a 2027 power date moves. <a href="#market">Section 1</a> sets the prices against our map.</li>
</ul>"""


# ---------------------------------------------------------------- turbine makers (WP68, 19 December 2026) ----
def _ts_date(iso):
    y, m, d = iso.split("-")
    return f"{int(d)} {('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December')[int(m) - 1]}"


def street_turbines():
    """Fourth Street item on the Decision page: turbine makers, above the Street on earnings to 2028 and below the share
    price after 2032 (from the display block of turbine_check.json, rounded once from the raw values)."""
    g = TS["display"]["gev"]
    sp = TS["rent_model"]["turbine_spot_index_p50"]
    eb = TS["multiples"]["gev"]["ebitda_b"]
    o28 = TSI["gev"]["outlook_2028"]
    xb = TS["display"]["backlog_reading"]["x_bar_whole"]
    return f"""<p>{lb('I')} <b>Turbine makers: we are above the company and the Street on earnings to 2028, and below the share price after 2032.</b></p>
<ul class="pts">
<li>To 2028 the order books carry 2025{NDASH}2026 prices into revenue. Our GE Vernova Power margin is {hu(g['margin_path_pct']['2028'], 1)}% in 2028, against the company’s {pc(o28['power_margin'])} outlook (set in January 2026). Our adjusted EBITDA is ${hu(g['earnings_b']['2027'], 1)}B in 2027 and ${hu(g['earnings_b']['2028'], 1)}B in 2028, against the Street’s ${hu(eb['street_2027'], 1)}B for 2027 and the company’s ${hu(eb['company_outlook_2028'], 1)}B outlook for 2028 {lb('E')}.</li>
<li>After the order book (2033 on), our map has new-order prices falling as power turns loose (spot index {hu(sp['2030'], 2)} in 2030; 2026 = 1). GE Vernova’s price already pays for our 2030 turbine rent kept for good (k = {hu(g['k']['ours_p50'], 2)}); Siemens Energy’s pays for none of it {lb('E')}.</li>
<li>The test is GE Vernova’s January 2027 call (the 2027 Power guide and the 2026 change in the margin in its equipment backlog: our 2029{NDASH}2030 path needs about {hu(xb[0])}{NDASH}{hu(xb[1])} points, the 2025 pace) and its spring 2027 Capital Markets Day (a 2030 floor). <a href="#turbine-street">Section 4</a> gives the check.</li>
</ul>"""


def turbine_street_block():
    """What the share prices of GE Vernova and Siemens Energy pay for, against the rent model's turbine path (WP68)."""
    d = TS["display"]
    g, s = d["gev"], d["siemens_energy"]
    sp = TS["rent_model"]["turbine_spot_index_p50"]
    gi, si = TSI["gev"], TSI["siemens_energy"]
    pe = next((k, v) for k, v in TS["multiples"]["gev"]["pe_on_street_eps"].items() if k.startswith("2027 (Barchart"))
    eps27 = pe[0].split()[-1].rstrip(")")
    caps = D_(RWW["caps_arrives"]["p_world"]) + D_(RWW["caps_slow"]["p_world"])
    gr, sr = gi["record_close"], si["record_close"]
    gs_normal = TS["rent_model"]["parts_mid"]["Siemens Energy Gas Services"][1]
    s_need = (f"{hu(s['steady_margin_pct_whole']['ours_p50'])}% ({hu(s['steady_margin_pct_six_cases'][0], 1)}{NDASH}{hu(s['steady_margin_pct_six_cases'][1], 1)}%)"
              if s["k"]["ours_p50"] > 0 else f"below the {pc(gs_normal)} normal")
    rows = [
        ["Share of our 2030 gas-turbine rent kept after 2032 (k), our P50 path; below 0, the price is below the value with no rent",
         hu(g["k"]["ours_p50"], 2), hu(s["k"]["ours_p50"], 2)],
        ["k on our turbine and grid-gear paths", hu(g["k"]["ours_both_links"], 2), hu(s["k"]["ours_both_links"], 2)],
        ["k on the company’s own margins", hu(g["k"]["company"], 2), hu(s["k"]["company"], 2)],
        ["Value a share with no rent after the order book; with the 2030 rent kept for good",
         f"${hu(g['value_per_share_k0']['ours_p50'])}; ${hu(g['value_per_share_k1']['ours_p50'])}",
         f"€{hu(s['value_per_share_k0']['ours_p50'])}; €{hu(s['value_per_share_k1']['ours_p50'])}"],
        ["Gas margin the price needs for good after 2032, our P50 path (range in six cases)",
         f"{hu(g['steady_margin_pct_whole']['ours_p50'])}% ({hu(g['steady_margin_pct_six_cases'][0], 1)}{NDASH}{hu(g['steady_margin_pct_six_cases'][1], 1)}%)", s_need],
        ["Long-run growth the price needs with no rent after the order book",
         f"{hu(g['growth_no_rent_pct']['ours_p50'], 1)}% a year", f"{hu(s['growth_no_rent_pct']['ours_p50'], 1)}% a year"],
        [f"k at the 2026 record close (${hu(gr['value'], 2)} on {_ts_date(gr['date'])}; €{hu(sr['value'], 2)} on {_ts_date(sr['date'])}), on today’s path",
         hu(g["sensitivity_k"]["record_price_on_todays_path"], 2), hu(s["sensitivity_k"]["record_price_on_todays_path"], 2)],
    ]
    t = table([f"What the price pays for {lb('E')}", f"GE Vernova (about ${hu(gi['price']['central'])}; ${hu(g['market_value_b'], 1)}B)",
               f"Siemens Energy (€{hu(si['price']['central'], 2)}; €{hu(s['market_value_b'], 1)}B)"], rows, num=(1, 2),
              colw=["56%", "22%", "22%"])
    mp = g["margin_path_pct"]
    mu = d["turbine_multiplier_p50"]
    br, bq = d["backlog_reading"], gi["q3_call_2026_10_28"]
    bw = gi["backlog_reading"]["weight_2026_change"]
    b5, b15, b20 = br["rows"]["5"], br["rows"]["15"], br["rows"]["20"]
    es = br["equipment_share_pct"]
    # WP148: the dates, the Siemens Energy reading and the fall from the records are read from the stored values
    assert g["k"]["ours_p50"] >= 0.9 and s["k"]["ours_p50"] < 0.1      # the lead: 'kept for good' and 'none of it'
    pds = sorted([gi["price"]["date"], si["price"]["date"]])
    kb = s["k"]["ours_both_links"]
    if abs(kb) <= 0.1:
        se_both = "k is about 0: the price pays for the order book and nothing after"
    else:
        assert 0.15 <= kb <= 0.35, kb
        se_both = (f"k is {hu(kb, 2)}: the price pays for the order book and {share_word(kb, 'about a quarter', 0.22, 0.28)} "
                   f"of the 2030 rent after it")
    below = {c: (1 - Decimal(str(x["price"]["central"])) / Decimal(str(x["record_close"]["value"]))) * 100 for c, x in (("g", gi), ("s", si))}
    assert below["g"] > 0 and below["s"] > 0
    assert gi["price"]["central"] > gi["price"]["previous"]["central"] and si["price"]["central"] > si["price"]["previous"]["central"]
    fell = (f"Both shares fell about a third from their 2026 records by mid-December, on doubts about data-center financing and "
            f"a buyer’s charge on power equipment {lb('Fs')}.")
    since = (f" They have recovered part of the fall since: at the prices above, GE Vernova is {hu(below['g'], 0)}% below its "
             f"record and Siemens Energy {hu(below['s'], 0)}% {lb('E')}.")
    px_note = f"The prices are search results (GE Vernova: {gi['price']['kind']}; Siemens Energy: {si['price']['kind']})."
    gev_full = "full" if g["k"]["ours_p50"] <= 1.1 else "more than full"      # k = 1: the 2030 rent kept for good
    return f"""
<h3 id="turbine-street">What the market prices for turbine makers (prices of {iso_span(pds[0], pds[1])})</h3>
<p class="note pre">Conviction: medium that GE Vernova’s price is full against our path; low on Siemens Energy as the cheaper way to own the same rent. GE Vernova’s results documents, its 28 October call transcript and its 3 December conference transcript are read in full {lb('F')}; Siemens Energy’s figures, the share prices and the Street come from search results {lb('Fs')}; the earnings paths and k are ours {lb('E')}. Source: <code>supply/power_street/out/turbine_check.json</code>.</p>
<p><b>GE Vernova’s share price already pays for our 2030 turbine rent kept for good. Siemens Energy’s price pays for none of it after its order book.</b> We built each maker’s earnings to 2030 on our turbine path: the rent model’s margin path for the gas business, and the company’s own targets for the other segments. Then we asked how much of the 2030 rent the price keeps after the order books run out in 2032. k = 0 means none of it; k = 1 means all of it, for good.</p>
{keep(t)}
<ul>
<li><b>The rent to 2032 is steady in all four worlds.</b> The order books are full and part-paid: GE Vernova expects to be sold out through 2032 by the end of 2027, and its customers pay about 20% of a contract about six years before delivery {lb('F')}. In our model idle power from 2028 cuts new-order prices (spot index {hu(sp['2027'], 2)} in 2027, {hu(sp['2028'], 2)} in 2028, {hu(sp['2029'], 2)} in 2029 and {hu(sp['2030'], 2)} in 2030; 2026 = 1), but those orders reach revenue only after 2032 {lb('I')}.</li>
<li><b>GE Vernova: the price is {gev_full} against our path.</b> It needs a Power margin of about {hu(g['steady_margin_pct_whole']['ours_p50'])}% held for good after 2032. Compare 12.5% in 2024, 14.7% in 2025 and 21.4% in Q3 2026 {lb('F')}, the company’s {pc(gi['outlook_2028']['power_margin'])} outlook for 2028 and our 2030 P50 of {hu(mp['2030'], 1)}%. With no rent after 2032 it needs growth of {hu(g['growth_no_rent_pct']['ours_p50'], 1)}% a year for good. k is {hu(g['k_range_rates_8_10_growth_3_4'][0], 2)}{NDASH}{hu(g['k_range_rates_8_10_growth_3_4'][1], 2)} at discount rates of 8{NDASH}10% and growth of 3{NDASH}4%, and 1 or more in {hu(g['grid_share_k_at_or_above_1_pct'])}% of a {g['grid_points']}-point grid. The stock trades at {hu(pe[1], 1)}{TIMES} the Street’s 2027 EPS (${eps27}) and {hu(TS['multiples']['gev']['ev_ebitda_ours_p50']['2028'], 1)}{TIMES} our 2028 EBITDA {lb('E')}.</li>
<li><b>Siemens Energy: the price pays for less than its own plan.</b> On our gas path, with the company’s targets for the rest of the group, the price is {hu(s['price_over_value_k0']['ours_p50'], 2)} of the value with no gas-turbine rent after FY2032 ({hu(s['price_over_value_k0']['company'], 2)} on its own plan). On our paths for both gas and grid gear, {se_both}. The discount sits on the plan (wind, the grid targets, special items), not on the turbine rent {lb('I')}. The stock trades at {hu(TS['multiples']['se']['pe_on_fy2027_net_income_guide'], 1)}{TIMES} its FY2027 net income guide and {hu(TS['multiples']['se']['ev_profit_ours_p50']['2030'], 1)}{TIMES} our FY2030 profit {lb('E')}.</li>
<li><b>What to do.</b> No new long on the turbine rent at these prices. On our P50 path GE Vernova’s price would pay for the order book alone at about ${hu(g['value_per_share_k0']['ours_p50'])} a share. Siemens Energy over GE Vernova has low conviction: wind, the plan risk and data from search results. For credit: the deposits and the order books make both makers’ earnings to 2032 steady in all four worlds.</li>
<li><b>The fall from the records came on our money fear, timed early.</b> {fell} That is our “money caps chips” worlds ({pc(caps)} of the reconciled weight).{since} Our map agrees on new-order prices after 2028 but puts the effect after the order book. At its June record, GE Vernova’s price paid for {hu(g['sensitivity_k']['record_price_on_todays_path'], 2)} times our 2030 rent kept for good {lb('E')}.</li>
<li><b>What would change it.</b> GE Vernova’s 4Q26 call (late January 2027): the 2027 Power guide and the 2026 change in the margin in its equipment backlog (+11 points in Power in 2025, after +3 in each of 2023 and 2024 {lb('F')}); our 2029{NDASH}2030 path needs about {hu(br['x_bar_whole'][0])}{NDASH}{hu(br['x_bar_whole'][1])} points, the 2025 pace {lb('E')}. Its Capital Markets Day (spring 2027), with a 2030 floor. New gas contracts in 2027: the end-2027 goal of at least 150 GW on contract needs at least about {r10(d['orders_floor_2027_gw'])} GW of new contracts {lb('E')}, against 11 GW in Q3 2026. Siemens Energy’s Q1 FY2027 (February 2027). Any cancellation in which a buyer gives up its deposit.</li>
<li><b>The January test, in numbers (WP69).</b> GE Vernova said on 28 October that the margin in backlog will grow {LDQ}substantially more{RDQ} in 2026 than in 2025 {lb('F')}. Its prepared remarks give that in dollars (2025: about ${hu(bq['margin_dollars_in_equipment_backlog_2025_b'])}B), and the equipment backlog grew {pc(bq['equipment_backlog_yoy_q3_2026'])} in a year, so the words do not fix the points; read in points, they put k below {hu(br['k_at_2025_pace'], 2)} {lb('I')}. With the company’s {pc(gi['outlook_2028']['power_margin'])} outlook as the base, k is {hu(b5['k'], 2)} at +5 points, {hu(b15['k'], 2)} at +15 and {hu(b20['k'], 2)} at +20, with a Power margin of {hu(b20['power_margin_pct']['2029'], 1)}% in 2029 and {hu(b20['power_margin_pct']['2030'], 1)}% in 2030 {lb('E')}. Even at +20 the price needs a Power margin of about {hu(b20['steady_margin_pct_whole'])}% for good after 2032, and the value of the order book alone moves only from ${hu(b5['value_per_share_k0'])} to ${hu(b20['value_per_share_k0'])} a share, against a price of about ${hu(gi['price']['central'])}. The print tests the path to 2032; the price rests on the rent after 2032 {lb('I')}.</li>
</ul>
<p class="note aft">Method {lb('E')}: our margin = normal + (now − normal) × the rent model’s excess-margin multiplier (turbines at the P50: {hu(mu['2027'], 2)}, {hu(mu['2028'], 2)}, {hu(mu['2029'], 2)} and {hu(mu['2030'], 2)} in 2027{NDASH}2030), so GE Vernova Power runs at {hu(mp['2027'], 1)}%, {hu(mp['2028'], 1)}%, {hu(mp['2029'], 1)}% and {hu(mp['2030'], 1)}%. Value = cash conversion × earnings to 2030, then 2031{NDASH}2032 with the 2030 rent held, then a perpetuity on normal earnings plus k × the 2030 rent; 9% discount rate, 3% growth, no net cash. With the normal Power margin at the 2024 or 2025 level (12.5% or 14.7%, not 11%), GE Vernova’s k is {hu(g['sensitivity_k']['normal_at_2024_margin'], 2)} or {hu(g['sensitivity_k']['normal_at_2025_margin'], 2)}: the read holds. {px_note} GE Vernova gives two 2026 price figures {lb('F')}: full-year gas orders about {pc(bq['price_per_kw_full_year_vs_2025'])} above 2025’s per kW, with the mix and the rise during 2025 included, and new contracts {bq['guide_2026_orders_vs_4q25_pts'][0]}{NDASH}{bq['guide_2026_orders_vs_4q25_pts'][1]} points above the end of 2025 like for like. The rent model quotes the first; our path uses neither directly. The January test (WP69) starts from the company’s path ({pc(gi['outlook_2028']['power_margin'])} from 2028) and adds the 2026 change × the equipment share of Power revenue ({hu(es['2027'])}{NDASH}{hu(es['2030'])}% in 2027{NDASH}2030), at weights {', '.join('%g' % bw[y] for y in ('2027', '2028', '2029'))} and {'%g' % bw['2030']} in 2027{NDASH}2030; the company’s own 2028 outlook implies {hu(br['company_outlook_pass_through'], 2)} a point, close to the 2028 equipment share of {hu(es['2028'])}%.</p>"""


# ---------------------------------------------------------------- PJM plant owners (WP70, 19 December 2026) ----
_IP_NAMES = (("ceg", "Constellation"), ("vst", "Vistra"), ("tln", "Talen"), ("nrg", "NRG"))


def _ip_k(c):
    """k at a 10% cost of equity, with the reading when k is not a useful reading."""
    k = hu(c["k_at_10pct"], 2)
    return f"{k} (not a useful reading)" if "not a useful reading" in c["k_reading"] else k


def _ip_m(c, prices=("300", "250", "175")):
    """Cut in the 2029/30 capacity rent at the given clearing prices, $M before tax (from the display block)."""
    v = [f"${hu(abs(c['rule_rent_change_m'][p]))}M" for p in prices]
    return f"{v[0]}, {v[1]} or {v[2]}"


def _ipp_pays():
    """WP146: what the prices of Vistra and Talen pay for after the collar, read from the k readings of ipp_check.json
    (the phrase for the rent table, and the phrase for the dated-tests table)."""
    c = IP["display"]["companies"]
    v, t = c["vst"], c["tln"]
    if v["k_reading"].startswith("about none") and t["k_reading"].startswith("about none"):
        return ("the prices of Vistra and Talen pay for about none of it",
                "The prices of Vistra and Talen already pay for about that")
    assert t["k_reading"].startswith("about none") and v["k_reading"].startswith("part of the rent")
    return (f"Talen’s price pays for about none of it and Vistra’s for part of it (k {hu(v['k_at_10pct'], 2)})",
            f"Talen’s price already pays for about that, and Vistra’s pays for part of the rent (k {hu(v['k_at_10pct'], 2)})")


def street_plant_owners():
    """Fifth Street item on the Decision page: PJM plant owners, above the prices of Vistra and Talen on the capacity rent
    after the collar (from the display block of ipp_check.json, rounded once from the raw values)."""
    d = IP["display"]
    v, t, ko = d["companies"]["vst"], d["companies"]["tln"], d["k_ours"]
    assert ko["p50"] > max(v["k_at_10pct"], t["k_at_10pct"])          # "we are above the prices"
    if v["k_reading"].startswith("about none") and t["k_reading"].startswith("about none"):
        pays_ = (f"At a 10% cost of equity the prices of Vistra and Talen pay for about none of it after the collar (k "
                 f"{hu(v['k_at_10pct'], 2)} and {hu(t['k_at_10pct'], 2)}).")
    else:       # WP146: after the rise of December, Vistra's price pays for part of the rent
        w6 = d["wp146"]
        assert t["k_reading"].startswith("about none") and v["k_reading"].startswith("part of the rent")
        assert w6["vst"]["side_k0"] == "above the level" and w6["tln"]["side_k0"] == "at or below the level"
        _tl_row = [x for x in BOOK["display"]["rows"] if x["id"] == "tln"][0]
        _tl_mv = _tl_row["move_pct"]["k0"]                        # stored at 0 dp, rounded once from the raw level
        assert float(_tl_mv) == int(_tl_mv) and _tl_mv > 0 and _tl_row["levels"]["k0"] == w6["tln"]["level_k0"]
        _tl_below = "%d" % int(_tl_mv)
        assert _lvl_base_ok("tln", "k0")
        pays_ = (f"At a 10% cost of equity Talen’s price pays for about none of it after the collar (k {hu(t['k_at_10pct'], 2)}) and "
                 f"Vistra’s for part of it (k {hu(v['k_at_10pct'], 2)}): Vistra’s price is now above its buy level "
                 f"(${hu(w6['vst']['level_k0'], 0)}), and Talen’s is {_tl_below}% below its own (${hu(w6['tln']['level_k0'], 0)}).")
    return f"""<p>{lb('I')} <b>PJM plant owners: on the capacity rent after the collar we are above the prices of Vistra and Talen.</b></p>
<ul class="pts">
<li>The collar holds PJM’s capacity price at the ${hu(IPI['pjm']['cap'])} cap to 31 May 2030. Our rent model keeps {hu(ko['p50'], 1)} of the capacity rent at the cap after it (P50; {hu(ko['p10'], 1)}{NDASH}{hu(ko['p90'], 1)} at P10{NDASH}P90).</li>
<li>{pays_} If our P50 holds, a buyer at today’s price earns {hu(v['irr_gain_k0_to_ours_p50_points'], 1)} points a year more on Vistra and {hu(t['irr_gain_k0_to_ours_p50_points'], 1)} on Talen than if the price goes back to normal {lb('E')}.</li>
<li>PJM’s 2029/30 auction cleared at the cap again on 22 December, {hu(R30['short_gw'], 1)} GW short of the requirement ({hu(IP['display']['wp144']['shortfall']['counting_the_plans_gw']['2029/30'], 1)} GW when the capacity that utilities hold above their obligation is counted). The tests now are FERC’s order on PJM’s backstop rules and any filing to extend the collar. <a href="#ipp-street">Section 4</a> gives the check.</li>
</ul>"""


def ipp_street_block():
    """What the share prices of Constellation, Vistra, Talen and NRG pay for, against the rent model's PJM capacity path (WP70)."""
    d = IP["display"]
    cs, ko, tg, pv = d["companies"], d["k_ours"], d["together"], d["private"]
    rm, va = IP["rent_model"], IP["valuation"]
    pj = IPI["pjm"]
    a8, un = pj["auction_2028_29"], pj["uncapped_simulation"]
    w4, x7 = d["wp144"], IP["detail_2029_30"]["agreement"]      # WP144: PJM's detailed 2029/30 report
    t4lo, t4hi = sorted(v["irr_k0_pct"] for v in w4["sensitivity"]["tln"].values())
    pds = [IPI["companies"][k]["price"]["date"] for k, _ in _IP_NAMES]      # the dates of the four closes
    dy = {r["dy"]: r["price"] for r in pj["delivery_years"]}
    ceg, vst, tln, nrg = (cs[k] for k, _ in _IP_NAMES)
    rows = []
    for k, n in _IP_NAMES:
        c, pr = cs[k], IPI["companies"][k]["price"]
        i = c["irr_pct"]
        dd, mm = _ts_date(pr["date"]).split()
        rows.append([n, f"${hu(pr['central'], 2)} ({dd} {mm[:3]}); ${hu(c['market_value_b'], 1)}B",
                     f"{hu(c['rent_share_of_2027_fcf_pct'])}%",
                     f"{hu(i['k0'], 1)}% / {hu(i['ours_p50'], 1)}% / {hu(i['pjm_uncapped'], 1)}%",
                     _ip_k(c), f"{hu(c['stake_pct'])}%"])
    t = table([f"Company {lb('E')}", "Price (date); market value", "Capacity rent after tax, share of 2027 cash flow",
               f"Return at today’s price: k = 0 / our P50 (k = {hu(ko['p50'], 1)}) / PJM uncapped (k = {hu(d['k_uncapped'], 1)})",
               "k the price pays for at a 10% cost of equity", "Value at stake after the collar (share of market value)"],
              rows, num=(2, 3, 4, 5), colw=["14%", "20%", "14%", "22%", "15%", "15%"])
    plo = min(pv["premium_per_kw"].values())
    phi = max(pv["premium_scaled_per_kw"].values())
    klo = min(pv["rough_k"].values())
    khi = max(pv["rough_k_scaled"].values())
    tq = IPI["companies"]["tln"]["debt_like_b"]["flows"]
    tsold = sum(tq.values())
    # WP146: the share prices after the 2029/30 result. Every phrase below reads the stored outputs.
    w6, PM, kb = d["wp146"], IP["price_moves"]["by_company"], d["k_by_hurdle"]
    assert list(w6) == [k for k, _ in _IP_NAMES]
    NM6 = dict(_IP_NAMES)
    kr = {k: cs[k]["k_reading"] for k in ("vst", "tln")}
    lv6 = lambda k_: "$" + hu(w6[k_]["level_k0"], 0)
    mv6 = [PM[k]["move"] * 100 for k in w6]
    if kr["vst"].startswith("about none") and kr["tln"].startswith("about none"):
        lead_ = ("The share prices of Vistra and Talen pay for PJM’s capacity rent at the cap until the price collar ends in May 2030, "
                 "and about none of it after.")
        vt_title = "Vistra and Talen: the price pays for a return to normal."
    else:
        assert kr["tln"].startswith("about none") and kr["vst"].startswith("part of the rent") and min(mv6) > 0
        lead_ = (f"The four share prices rose {hu(min(mv6), 0)}{NDASH}{hu(max(mv6), 0)}% from "
                 f"{iso_span(min(w6[k]['previous_date'] for k in w6), max(w6[k]['previous_date'] for k in w6))[:-5].replace(' to ', NDASH)} "
                 f"to {iso_span(min(pds), max(pds))[:-5].replace(' to ', NDASH)}. Talen’s still pays for PJM’s "
                 f"capacity rent at the cap until the price collar ends in May 2030 and about none of it after (k = "
                 f"{hu(tln['k_at_10pct'], 2)}). Vistra’s now pays for part of the rent after the collar (k = {hu(vst['k_at_10pct'], 2)}).")
        vt_title = "Talen: the price still pays for a return to normal. Vistra: the price now pays for part of the rent."
    # WP150: the state of the four prices. 'closes': all four are closes of one day after the result (30 December);
    # before that the kinds were mixed (WP146: Talen's an intraday figure, Vistra's from the session before the result)
    kinds6 = [w6[k]["price_kind"] for k in w6]
    closes6 = len(set(pds)) == 1 and set(kinds6) <= {"a close, two pages", "a close, one page"} \
        and all(w6[k]["after_result"] == w6[k]["price"] for k in w6)
    assert w6["tln"]["side_k0"] == "at or below the level" and (closes6 or "intraday" in w6["tln"]["price_kind"])
    if closes6:
        # both readings are 'about none' again, Vistra's price is above its buy level and Talen's just below its own
        assert w6["vst"]["side_k0"] == "above the level" and kr["vst"].startswith("about none") and vst["k_at_10pct"] > 0
        assert cs["vst"]["irr_pct"]["ours_p50"] >= 10 > cs["vst"]["irr_pct"]["k0"] and tln["irr_pct"]["k0"] >= 10
        assert 0 < PM["tln"]["price_to_level_k0"] < 0.03 and -0.03 < PM["vst"]["price_to_level_k0"] < 0
        one_page = [NM6[k] for k in w6 if w6[k]["price_kind"] == "a close, one page"]
        assert one_page == ["Talen"]
        todo_ = (f"<li><b>What to do.</b> The variant is thin in both names. At ${hu(w6['tln']['price'], 2)} a buyer of Talen "
                 f"earns {hu(tln['irr_pct']['k0'], 1)}% a year with no rent after the collar, and our P50 adds "
                 f"{hu(tln['irr_gain_k0_to_ours_p50_points'], 1)} points; but its buy level ({lv6('tln')}) is only "
                 f"{hu(PM['tln']['price_to_level_k0'] * 100, 1)}% above the price. Vistra{RSQ}s buy level ({lv6('vst')}) is "
                 f"{hu(-PM['vst']['price_to_level_k0'] * 100, 1)}% below its price (${hu(w6['vst']['price'], 2)}): a buyer earns "
                 f"{hu(vst['irr_pct']['k0'], 1)}% a year with no rent after the collar and 10% only if k is "
                 f"{hu(vst['k_at_10pct'], 2)} or more; our P50 adds {hu(vst['irr_gain_k0_to_ours_p50_points'], 1)} points. So we "
                 f"add no new long in Vistra above {lv6('vst')}, and Talen is a buy on our map only at or below {lv6('tln')}. k is "
                 f"set by policy, not by the shortfall, so the signals are FERC’s order on the backstop rules (PJM asked for it by "
                 f"29 January 2027) and any filing to extend the collar. No change to the call. Conviction is low: prices, guides "
                 f"and share counts come from search snippets, and Talen’s close is from one page. Around 10%, one point on the "
                 f"cost of equity moves k by {hu(kb['step_per_point']['vst'][0], 2)}{NDASH}{hu(kb['step_per_point']['vst'][1], 2)} "
                 f"for Vistra and {hu(kb['step_per_point']['tln'][0], 2)}{NDASH}{hu(kb['step_per_point']['tln'][1], 2)} for Talen, "
                 f"against a gap of {hu(kb['gap_ours_p10_p90'], 1)} between our P10 and P90 {lb('I')}.</li>")
    elif w6["vst"]["side_k0"] == "above the level":
        assert "one session before the result" in w6["vst"]["price_kind"] and cs["vst"]["irr_pct"]["ours_p50"] >= 10 > cs["vst"]["irr_pct"]["k0"]
        todo_ = (f"<li><b>What to do.</b> The variant has narrowed. Talen is what is left of it: at ${hu(w6['tln']['price'], 2)} a buyer "
                 f"earns {hu(tln['irr_pct']['k0'], 1)}% a year with no rent after the collar, and our P50 adds "
                 f"{hu(tln['irr_gain_k0_to_ours_p50_points'], 1)} points. Vistra’s buy level ({lv6('vst')}) is now "
                 f"{hu(-PM['vst']['price_to_level_k0'] * 100, 0)}% below its price (${hu(w6['vst']['price'], 2)}): our P50 still adds "
                 f"{hu(vst['irr_gain_k0_to_ours_p50_points'], 1)} points, but a new buyer earns 10% a year only if k is "
                 f"{hu(vst['k_at_10pct'], 2)} or more, so we add no new long above {lv6('vst')}. k is set by policy, not by the "
                 f"shortfall, so the signals are FERC’s order on the backstop rules (PJM asked for it by 29 January 2027) and any filing "
                 f"to extend the collar. No change to the call. Conviction is low: prices, guides and share counts come from search "
                 f"snippets, Vistra’s price is from the session before the result and Talen’s is an intraday figure. Around 10%, one "
                 f"point on the cost of equity moves k by {hu(kb['step_per_point']['vst'][0], 2)}{NDASH}{hu(kb['step_per_point']['vst'][1], 2)} "
                 f"for Vistra and {hu(kb['step_per_point']['tln'][0], 2)}{NDASH}{hu(kb['step_per_point']['tln'][1], 2)} for Talen, "
                 f"against a gap of {hu(kb['gap_ours_p10_p90'], 1)} between our P10 and P90 {lb('I')}.</li>")
    else:
        todo_ = (f"<li><b>What to do.</b> The variant is in Vistra and Talen: our P50 adds {hu(vst['irr_gain_k0_to_ours_p50_points'], 1)} "
                 f"and {hu(tln['irr_gain_k0_to_ours_p50_points'], 1)} points a year to the return at today’s price. But k is set by "
                 f"policy, not by the shortfall, so the signals are FERC’s order on the backstop rules (PJM asked for it by 29 January "
                 f"2027) and any filing to extend the collar. No change to the call. Conviction is low: prices, guides and share counts "
                 f"come from search snippets. Around 10%, one point on the cost of equity moves k by "
                 f"{hu(kb['step_per_point']['vst'][0], 2)}{NDASH}{hu(kb['step_per_point']['vst'][1], 2)} for Vistra and "
                 f"{hu(kb['step_per_point']['tln'][0], 2)}{NDASH}{hu(kb['step_per_point']['tln'][1], 2)} for Talen, against a gap of "
                 f"{hu(kb['gap_ours_p10_p90'], 1)} between our P10 and P90 {lb('I')}.</li>")
    # the moves around the result
    ru = [k for k in w6 if w6[k]["after_result"] is not None]          # names with a figure after the result
    no_after = [k for k in w6 if w6[k]["after_result"] is None]
    assert ru and all(PM[k]["run_up"] > abs(PM[k]["reaction"]) for k in ru)        # "most of the rise came before the result"
    pd0 = [w6[k]["previous_date"] for k in w6]
    andl = lambda xs: xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
    run_txt = andl([f"{NM6[k]} {sg(PM[k]['run_up'] * 100, 1)}%" + (" (implied from the move of the next session)" if w6[k]["before_result_implied"] else "")
                    for k in ru])
    rea_txt = andl([f"{NM6[k]} {sg(PM[k]['reaction'] * 100, 1)}%" for k in ru])
    lvl_txt = andl([f"{NM6[k]} {sg(PM[k]['price_to_level_k0'] * 100, 1)}%" for k in sorted(w6, key=lambda k: -PM[k]["price_to_level_k0"])])
    na_txt = "".join(f" For {NM6[k]} we found the close of {_ts_date(w6[k]['price_date'])} only ({sg(PM[k]['move'] * 100, 1)}% from its earlier price) "
                     f"and no dated price after the result." for k in no_after)
    oq = w6["tln"]["other_quotes"]
    assert not oq or oq[0]["price_to_level_k0_pct"] > 0
    oq_txt = (f" A second page gives a last close of ${hu(oq[0]['price'], 2)} for Talen without a clear date; that price is "
              f"{hu(oq[0]['price_to_level_k0_pct'], 1)}% below the buy level, and its return at k = 0 is {hu(oq[0]['irr_k0_pct'], 1)}%."
              if oq else "")
    kinds_txt = "; ".join(f"{NM6[k]} {_ts_date(w6[k]['price_date'])} ({w6[k]['price_kind'].replace(chr(39), RSQ)})" for k in w6)
    if closes6:
        # WP150: the 'after' price is some sessions after the result, so the move since the result holds other news too
        assert not no_after and not oq and len(set(w6[k]["after_result"] is not None for k in w6)) == 1
        assert len(set(PM[k]["after_result_date"] for k in w6)) == 1 and PM["ceg"]["after_result_date"] == pds[0] > "2026-12-24"
        nrg_sig = [x for x in IPI["signals"] if x["id"] == "nrg_tx_new_plant_ppa"]
        assert len(nrg_sig) == 1 and "30 December 2026" in nrg_sig[0]["what"]
        n2 = sum(1 for k in w6 if w6[k]["price_kind"] == "a close, two pages")
        assert n2 == 3
        down = [k for k in w6 if PM[k]["reaction"] < 0]
        assert len(down) == 3
        px_bullet_150 = (
            f"<li><b>The share prices after the result (read on {iso_long(IP['as_of'])[:-5]}).</b> At the closes of "
            f"{_ts_date(pds[0])} the four prices are {hu(min(mv6), 1)}{NDASH}{hu(max(mv6), 1)}% above the prices of "
            f"{iso_span(min(pd0), max(pd0))[:-5]} that this check carried at first {lb('Fs')}. Most of the rise came before the "
            f"result of 22 December: {run_txt} to the last price before it. From that price to the close of {_ts_date(pds[0])} "
            f"the moves are: {rea_txt} {lb('E')}. Three of the four have given back part of the rise. These sessions hold other "
            f"news too (NRG{RSQ}s agreement in Texas of {_ts_date(pds[0])} is one), so the moves do not measure the result alone, "
            f"and we have not established what moved the prices before it {lb('I')}. The move from each price to its buy level "
            f"(k = 0) is now: {lvl_txt} {lb('E')}. All four figures are closes of {_ts_date(pds[0])} from search text: "
            f"Talen{RSQ}s from one page, the other three from two pages each {lb('Fs')}.</li>")
    px_bullet = (f"<li><b>The share prices after the result (read on {iso_long(IP['as_of'])[:-5]}).</b> The four prices rose "
                 f"{hu(min(mv6), 1)}{NDASH}{hu(max(mv6), 1)}% from the prices of {iso_span(min(pd0), max(pd0))[:-5]} that this check "
                 f"carried {lb('Fs')}. Most of the rise came before the result of 22 December: {run_txt} to the last price before it. "
                 f"After it the moves were small: {rea_txt} {lb('E')}.{na_txt} So the result itself, a clear at the cap, moved the "
                 f"prices little; we have not established what moved them before it {lb('I')}. The move from each price to its buy "
                 f"level (k = 0) is now: {lvl_txt} {lb('E')}.{oq_txt} The four figures are of mixed kinds: {kinds_txt} {lb('Fs')}.</li>")
    if closes6:
        px_bullet = px_bullet_150
    sens = IP["detail_2029_30"]["sensitivity_2029_30_mw"]
    cross = [(k, b) for k in sens for b, v in sens[k]["bases"].items() if not v["side_k0_same"]]
    t4lo_txt = hu(t4lo, 1)
    if not cross:
        side_ = ", and no name changes side of the 10% hurdle"
    else:
        assert cross == [("tln", "cleared_plus_agreements")], cross
        # the low end shows as 10.0% at one place but is below the hurdle: show it as stored (two places)
        cpa = sens["tln"]["bases"]["cleared_plus_agreements"]
        assert cpa["irr_k0"] < 0.10 and t4lo == w4["sensitivity"]["tln"]["cleared_plus_agreements"]["irr_k0_pct"]
        # WP150: at one place the low end read 10.0% at $433.97 (shown then with two places); at $437.03 it reads 9.9%
        on_edge = hu(cpa["irr_k0"] * 100, 1) == "10.0"
        if on_edge:
            t4lo_txt = hu(Decimal(str(cpa["irr_k0"])) * 100, 2)
        side_ = (f". On the basis that counts Talen’s agreements the return is {'just ' if on_edge else ''}below 10%: Talen needs k = "
                 f"{hu(w4['sensitivity']['tln']['cleared_plus_agreements']['k_at_10pct'], 2)} to earn 10%. No other name changes side")
    px_when = ("" if not no_after else
               " " + andl([NM6[k] + "’s" for k in no_after]) + " price is from before the result; the other "
               + {1: "one is", 2: "two are", 3: "three are"}[len(ru)] + " from after it.")
    return f"""
<h3 id="ipp-street">What the market prices for PJM plant owners (prices of {iso_span(min(pds), max(pds))}; PJM’s detailed report read on {iso_long(IPI["pjm"]["auction_2029_30_detail"]["read"])[:-5]})</h3>
<p class="note pre">Conviction: low. PJM’s 2028/29 and 2029/30 auction reports, the 2029/30 results workbook, planning parameters and lists of resources in utility plans, its pages on the result, the price collar and the 2029/30 auction, and its backstop filing of 9 November 2026 are read in full {lb('F')}; the company guides, share prices and plant sales come from search results {lb('Fs')}; the values and k are ours {lb('E')}. Source: <code>supply/power_street/out/ipp_check.json</code>.</p>
<p><b>{lead_} Our rent model keeps {hu(ko['p50'], 1)} of it.</b> We valued the four largest PJM plant owners on their own free-cash-flow guides, with the capacity rent above the pre-2025 normal (${hu(rm['normal'][1])} a MW-day) taken out and put back by path. k = 0 means the price goes back to normal after 31 May 2030; k = 1 means it stays at the cap (${hu(pj['cap'])}) for good.</p>
{keep(t)}
<ul>
<li><b>The collar locks the rent to May 2030.</b> PJM cleared 2028/29 at the ${hu(dy['2028/29'], 2)} cap in every zone (2027/28 at ${hu(dy['2027/28'], 2)}), {hu(a8['short_mw'])} MW short of its reliability requirement and at a {pc(a8['irm_cleared'], 1)} reserve margin against {pc(a8['irm_target'])} {lb('F')}. The four hold {hu(tg['share_of_pjm_cleared_pct'])}% of the cleared capacity. Their capacity rent at the cap is about ${hu(tg['rent_full_year_b'], 1)}B a year before tax, {hu(tg['share_of_rent_model_capacity_part_pct'])}% of the rent model’s P50 for PJM capacity (${hu(rm['capacity_part_rent_b'][1], 1)}B) {lb('E')}.</li>
<li><b>{vt_title}</b> At a 10% cost of equity k is {hu(vst['k_at_10pct'], 2)} for Vistra and {hu(tln['k_at_10pct'], 2)} for Talen. If our P50 holds, a buyer at today’s price earns {hu(vst['irr_pct']['ours_p50'], 1)}% a year on Vistra ({hu(vst['irr_pct']['k0'], 1)}% at k = 0) and {hu(tln['irr_pct']['ours_p50'], 1)}% on Talen ({hu(tln['irr_pct']['k0'], 1)}%) {lb('E')}. Talen has the most at stake: the rent is {hu(tln['rent_share_of_2027_fcf_pct'])}% of its 2027 cash flow, and {hu(tln['stake_pct'])}% of its market value rests on the rent after the collar ({hu(tln['stake_ai_pct'])}% from AI load, at the rent model’s AI share of {hu(rm['ai_share'][1], 2)}) {lb('E')}.</li>
<li><b>Constellation and NRG: k is not the reading.</b> Constellation’s price returns only {hu(ceg['irr_pct']['k0'], 1)}{NDASH}{hu(ceg['irr_pct']['k1'], 1)}% a year on its own outlook: it rests on its nuclear contracts with data-center buyers and its growth, not on the capacity rent. NRG’s price returns {hu(nrg['irr_pct']['k0'], 1)}% a year even with no rent after the collar: most of its cash flow is retail, which the market prices at a higher return {lb('I')}.</li>
<li><b>Outside readings put k above 0.</b> PJM’s own run of 2029/30 without the collar cleared at ${hu(un['2029/30'], 2)} on the same offers (${hu(un['comed_2029_30'], 2)} in ComEd; ${hu(un['maac_2029_30'], 2)} in MAAC), which is k = {hu(d['k_uncapped'], 1)}; the run of 2028/29 gave ${hu(un['2028/29'], 2)} (k = {hu(w4['without_the_collar']['2028/29']['k'], 1)}). PJM says it does not know how offers would have changed {lb('F')}. Aurora Energy Research says new plants need {LDQ}significantly more{RDQ} than ${hu(pj['cap'])} {lb('F')}. The 2026 plant sales put a premium of about ${hu(plo)}{NDASH}{hu(phi)} per kW on PJM gas plants, which pays for k of about {hu(klo, 1)}{NDASH}{hu(khi, 1)} (rough) {lb('I')}.</li>
<li><b>The case for k near 0 is policy.</b> FERC accepted the collar as {LDQ}time-limited{RDQ} but has already extended it once (28 April 2026) {lb('F')}. PJM’s backstop procurement for new capacity starts on 1 March 2027, with its charges on the load-serving entities of new large loads. PJM asked FERC to waive the tariff’s backstop auction and use that procurement instead if 2029/30 cleared short a third time. It did, on 22 December, and PJM said the procurement would start in March 2027 upon FERC approval {lb('F')}. Jefferies equity analysts expect reforms {LDQ}toward a continuing operating cost model with materially lower prices{RDQ} {lb('F')}. Each takes k toward 0.</li>
{todo_}
<li><b>The 22 December result.</b> PJM cleared 2029/30 at the cap across its region (${hu(R30['price'], 2)}/MW-day), {hu(IPI['pjm']['auction_2029_30']['short_mw'])} MW short of its reliability requirement ({hu(IPI['pjm']['auction_2029_30']['short_prior_mw'])} MW a year before) and with {hu(IPI['pjm']['auction_2029_30']['new_gen_mw'])} MW of new and uprated plants {lb('F')}. The lock now runs to May 2030. The cap for that year is ${hu(R30['price_minus_cap_scale'], 2)} above the ${hu(IPI['pjm']['cap'])} that this check carried, which adds ${hu(R30['rent_change_2029_30_m']['tln'])}M to Talen’s 2029/30 rent before tax (${hu(R30['rent_change_2029_30_m']['vst'])}M at Vistra) and moves no name into another group {lb('E')}. By the WP46 rule the rent model’s 2029 plant-owner rent stays capped: the price is not below about $300, and new generation is below about 2 GW. PJM said the cap is {LDQ}apparently less than existing generation can get in bilateral contracts{RDQ} {lb('F')}; that supports k above 0, and the next point gives a first price {lb('I')}.</li>
<li><b>PJM’s detailed report (read on 28 December).</b> The stated shortfall leaves out the capacity that utilities hold in their own plans above their obligation: {hu(w4['utility_plans']['above_gw']['2029/30'], 1)} GW, against {hu(w4['utility_plans']['above_gw']['2028/29'], 1)} GW a year before {lb('E')}. PJM says the plans hold it for load above its forecast {lb('F')}. With that capacity counted, the shortfall is {hu(w4['shortfall']['counting_the_plans_gw']['2029/30'], 1)} GW ({hu(w4['shortfall']['counting_the_plans_gw']['2028/29'], 1)} GW a year before) {lb('E')}. Talen cleared {hu(w4['companies']['tln']['mw_2029_30'])} MW ({hu(w4['companies']['tln']['mw_2028_29'])} MW a year before) and has capacity agreements outside the auction of about {hu(w4['agreement']['total_gw'], 1)} GW for 2029/30 {lb('Fs')}; two of its plants are new in PJM’s list of resources in utility plans {lb('F')}. One agreement states its revenue: {hu(x7['mw'])} MW for {x7['delivery_years']} delivery years for about ${hu(x7['revenue_m_a_year'])}M a year. That is about ${hu(w4['agreement']['price'])} per MW-day, {hu(w4['agreement']['above_the_2029_30_cap_pct'])}% above the 2029/30 cap, or k = {hu(w4['agreement']['k'], 1)}, and {x7['delivery_years_after_the_collar']} of the {x7['delivery_years']} years are after the collar {lb('E')}. It is one agreement, and its buyer is not named in what we read, so our P50 stays {lb('I')}. Vistra cleared {hu(w4['companies']['vst']['mw_2029_30'])} MW, Constellation {hu(w4['companies']['ceg']['mw_2029_30'])} MW and NRG {hu(w4['companies']['nrg']['mw_2029_30'])} MW {lb('Fs')}. On the 2029/30 MW the return at k = 0 is {hu(w4['sensitivity']['vst']['cleared_2029_30']['irr_k0_pct'], 1)}% for Vistra and {t4lo_txt}{NDASH}{hu(t4hi, 1)}% for Talen (stored case: {hu(vst['irr_pct']['k0'], 1)}% and {hu(tln['irr_pct']['k0'], 1)}%){side_} {lb('E')}.</li>
{px_bullet}
</ul>
<p class="note aft">Method {lb('E')}: value = the companies’ free-cash-flow guides for 2027{NDASH}2030 (after interest, before growth spending), each year with its capacity rent, then a perpetuity on the cash flow without rent plus k {TIMES} the full-year rent at the cap; {pc(va['hurdle'])} cost of equity ({hu(Decimal(str(va['cost_of_equity'][0])) * 100)}{NDASH}{pc(va['cost_of_equity'][-1])} in the grid), {pc(va['growth'][1])} growth, {pc(va['tax_rate'])} tax. Talen’s sold capacity cash (${hu(tsold, 1)}B; a third-party schedule) is a claim ahead of the shares. The guides’ energy margins, which rose with AI load, are treated as lasting; if they are temporary too, the prices pay for even less after the collar. Prices are the newest dated figures found in search text {lb('Fs')}; see the last point above. The 2029/30 price is PJM’s result of 22 December (${hu(R30['price'], 2)}/MW-day) {lb('F')}; k keeps its ${hu(IPI['pjm']['cap'])} scale.{px_when}</p>"""


# ---------------------------------------------------------------- Nvidia (WP71, 19 December 2026) ----
_NV_ROWS = (("money", "Our money path (funded revenue, P50)"), ("money_p10", "Our money path at P10"),
            ("money_p90", "Our money path at P90"),
            ("w_caps_arrives", None), ("w_caps_slow", None), ("w_ample_slow", None), ("w_ample_arrives", None),
            ("outlook", f"Nvidia{RSQ}s 2027 outlook, held flat"))


def _nv_label(pid, lab):
    """Row label: a path name, or a world's name with its reconciled weight."""
    if lab:
        return lab
    w = pid[2:]
    return f"{wname(w)} ({pc(RWW[w]['p_world'])})"


def street_nvidia():
    """Sixth Street item on the Decision page: Nvidia, below the Street on earnings, with the share price already at our
    money path (from the display block of nvda_check.json, rounded once from the raw values)."""
    d = NV["display"]
    i, k, e, g, rg = d["irr_pct"], d["k_at_10pct"], d["eps_2027"], d["eps_gap_money_vs_street_pct"], d["rule_q1_guide_b"]
    se = d["street_fy2028_eps"]
    px = _nv_px()
    if _nv_state() == "at":
        assert k["outlook"] < 0.25
        title = "the share price is already at our path"
        pays = (f"the price pays for our P50 with about half of the 2030 rent kept after 2030 (k = {hu(k['money'], 2)}), or for "
                f"Nvidia{RSQ}s own outlook held flat with none of it (k = {hu(k['outlook'], 2)})")
        so = (f"So the short side of our money view is already in the price: the gap with the Street is in earnings, not in the "
              f"share price {lb('I')}.")
    else:
        assert 0.4 <= k["outlook"] <= 0.65 and px["walk_move"] < 0 and px["rise"] > 0 and _lvl_base_ok("nvda", "kept")
        title = "the share price is now above our path"
        pays = (f"the price pays for more than our P50 with the 2030 rent kept for good (k = {hu(k['money'], 2)}), or for "
                f"Nvidia{RSQ}s own outlook held flat with {share_word(k['outlook'], 'about half', 0.45, 0.6)} of the 2030 rent kept "
                f"after 2030 (k = {hu(k['outlook'], 2)})")
        so = (f"So the price is no longer at our path: after a rise of {hu(px['rise'], 0)}% from the close of {px['prev_date']} "
              f"(${px['prev']}) it is {hu(-px['walk_move'], 0)}% above our walk-away level (${px['walk']}) {lb('E')}. Our money "
              f"view gives no long, and no short on valuation alone; the gap with the Street is still in earnings {lb('I')}.")
    return f"""<p>{lb('I')} <b>Nvidia: we are below the Street on earnings, and {title}.</b></p>
<ul class="pts">
<li>Our money path funds ${hu(d['funded_2027_b'][1])}B of Nvidia data-center revenue in calendar 2027. Our 2027 EPS (${hu(e['money'], 2)}) is {hu(-g[1])}{NDASH}{hu(-g[0])}% below the Street{RSQ}s FY2028 EPS (${hu(se[0], 2)}{NDASH}{hu(se[1], 2)}, from before the fall) put on a calendar basis {lb('E')}.</li>
<li>At ${hu(d['price'], 2)} ({_ts_date(NVI['company']['price']['date'])}) {pays}. A buyer earns {hu(i['money']['k0'], 1)}% a year on our P50 if the margin goes back to normal after 2030, and {hu(i['money']['k1'], 1)}% if the rent lasts {lb('E')}.</li>
<li>{so}</li>
<li>The test is the Q1 FY2028 revenue guide (late February 2027): about ${hu(rg['money'])}B tracks our money path, about ${hu(rg['outlook'])}B Nvidia{RSQ}s own 2027 outlook. <a href="#nvda-street">Section 4</a> gives the check.</li>
</ul>"""


def edge_ret(shown, raw_frac):
    """WP148: a shown return (one decimal, rounded once by its check) that sits on the hurdle while the stored value is on
    one side of it shows the stored value's two decimals (the rounding-edge rule of the method note). So a weighted return
    of 9.98% a year does not read as a return that meets the 10% hurdle."""
    hd = Decimal(str(BOOK["hurdle"])) * 100
    rw = Decimal(str(raw_frac)) * 100
    if Decimal(str(shown)) == hd and rw != hd:
        assert hq(rw, Decimal("0.1")) == hd, (shown, raw_frac)
        return f"{rw:.2f}"
    return hu(shown, 1)


def nvda_street_block():
    """What Nvidia's share price pays for, against our money path and the rent model's merchant-GPU rent (WP71)."""
    d = NV["display"]
    i, k, pt, ww = d["irr_pct"], d["k_at_10pct"], d["paths_table"], d["worlds_weighted_irr_pct"]
    pp, pq, e, pe = d["parts_b"], d["parts_pct"], d["eps_2027"], d["pe"]
    rg, bd, xs = d["rule_q1_guide_b"], d["rule_band_b"], d["excess_pct_money"]
    va, rm = NV["valuation"], NV["rent_model"]
    co = NVI["company"]
    q4, sc, q3 = co["q4_fy27_guide"], co["supply_commitments_b"], co["q3_fy27"]
    se, sh = d["street_fy2028_eps"], co["shares_m"]
    nk = d["normal_k"]
    m = pt["money"]
    rows = []
    for pid, lab in _NV_ROWS:
        p = pt[pid]
        rows.append([_nv_label(pid, lab), f"{hu(p['rev_2027_b'])} / {hu(p['rev_2028_b'])} / {hu(p['rev_2030_b'])}",
                     f"{hu(p['margin_2027_pct'])}% / {hu(p['margin_2030_pct'])}%",
                     f"{hu(i[pid]['k0'], 1)}% / {hu(i[pid]['k1'], 1)}%", hu(k[pid], 2)])
    t = table([f"Path {lb('E')}", "Data-center revenue 2027 / 2028 / 2030 ($B)", "Operating margin 2027 / 2030",
               f"Return at ${hu(d['price'], 2)}: k = 0 / k = 1", "k the price pays for at a 10% cost of equity"],
              rows, num=(1, 2, 3, 4), colw=["32%", "20%", "14%", "17%", "17%"])
    p10, p90 = pt["money_p10"], pt["money_p90"]
    caps_lo = min(i["w_caps_arrives"]["k0"], i["w_caps_slow"]["k0"])
    caps_hi = max(i["w_caps_arrives"]["k0"], i["w_caps_slow"]["k0"])
    caps_lo1 = min(i["w_caps_arrives"]["k1"], i["w_caps_slow"]["k1"])
    caps_hi1 = max(i["w_caps_arrives"]["k1"], i["w_caps_slow"]["k1"])
    caps_w = D_(RWW["caps_arrives"]["p_world"]) + D_(RWW["caps_slow"]["p_world"])
    px, hd = _nv_px(), va["hurdle"] * 100
    caps_txt = (f"the two money-caps worlds ({pc(caps_w)} of the reconciled weight) return {hu(caps_lo, 1)}{NDASH}{hu(caps_hi, 1)}% "
                f"at k = 0 and {hu(caps_lo1, 1)}{NDASH}{hu(caps_hi1, 1)}% at k = 1")
    out_txt = (f"on the outlook held flat a buyer earns {hu(i['outlook']['k0'], 1)}{NDASH}{hu(i['outlook']['k1'], 1)}%, and when "
               f"money is ample and power arrives {hu(i['w_ample_arrives']['k0'], 1)}{NDASH}{hu(i['w_ample_arrives']['k1'], 1)}%")
    if _nv_state() == "at":
        assert NVI["company"]["price"]["date"] == "2026-12-15"       # the record-low facts below are those of that close
        lead = (f"Nvidia{RSQ}s share price already pays for our money path, which is below the Street{RSQ}s. At ${hu(d['price'], 2)} "
                f"a buyer earns about the cost of equity on our P50")
        fall_li = (f"<b>The fall took the price to our worlds</b> {lb('I')}. Nvidia closed at ${hu(d['price'], 2)} on "
                   f"{px['date']}, 50% below its record close ($239.24, 6 October) and the lowest close since May 2025 {lb('Fs')}. "
                   f"Its last report and outlook came on 17 November. At this price {caps_txt}, about the cost of equity {lb('E')}.")
        todo_li = (f"<b>What to do.</b> No position on our money view alone. The short side of our view (money caps chips from 2028) "
                   f"is already in the price, so there is no short at ${hu(d['price'])}. A long needs Nvidia{RSQ}s outlook or the "
                   f"money-ample worlds: {out_txt}. Our P10 ({hu(i['money_p10']['k0'], 1)}% at k = 0) and P90 "
                   f"({hu(i['money_p90']['k1'], 1)}% at k = 1) sit about equally far from the {pc(va['hurdle'])} cost of equity: "
                   f"the skew is mildly positive and the edge is small {lb('I')}.")
        buyback = f"Buybacks at ${hu(d['price'])} add value per share on any path that holds"
        conv = "that the price is fair against our path"
    else:
        # WP148: the price is above the walk-away level on our P50; the texts below are checked against the stored numbers
        pv = NVI["company"]["price"]["previous"]
        assert pv["central"] == 119.22 and pv["date"] == "2026-12-15"   # the record-low facts below are those of that close
        nine = [x for x in BOOK["display"]["rows"] if x["id"] == "nvda"][0]["band_groups"]["0.09"]
        assert nine == "only_if_rent_lasts" and _lvl_base_ok("nvda", "kept") and px["walk_move"] < 0
        assert caps_hi1 < hd and i["w_ample_slow"]["k1"] < hd and i["w_ample_arrives"]["k0"] < hd < i["w_ample_arrives"]["k1"]
        # WP150: at $136.67 our P90 path earns the cost of equity with no rent after 2030 (10.01%; below it at $141.83)
        assert i["outlook"]["k0"] < hd < i["outlook"]["k1"] and i["money_p90"]["k0"] <= hd < i["money_p90"]["k1"]
        dn = Decimal(str(hd)) - Decimal(str(i["money_p10"]["k0"]))       # from the shown values
        up = Decimal(str(i["money_p90"]["k1"])) - Decimal(str(hd))
        assert dn > up > 0
        assert d["levels"]["money"]["k1"] < d["price"] < d["levels"]["outlook"]["k1"]
        lead = (f"Nvidia{RSQ}s share price now pays for more than our money path, which is below the Street{RSQ}s. At "
                f"${hu(d['price'], 2)} a buyer earns less than the cost of equity on our P50")
        n_below = sum(1 for w_ in ("w_caps_arrives", "w_caps_slow", "w_ample_slow", "w_ample_arrives") if i[w_]["k1"] < hd)
        assert n_below == 3
        fall_li = (f"<b>The rebound took the price above the value of three of our four worlds</b> {lb('I')}. Nvidia closed at ${hu(d['price'], 2)} on "
                   f"{px['date']}, {hu(px['rise'], 0)}% above its close of {px['prev_date']} (${px['prev']}); that close was 50% "
                   f"below its record close ($239.24, 6 October) and the lowest close since May 2025 {lb('Fs')}. Its last report "
                   f"and outlook came on 17 November. At this price {caps_txt}, below the cost of equity. Only the world where "
                   f"money is ample and power arrives clears it, and only with the rent kept "
                   f"({hu(i['w_ample_arrives']['k0'], 1)}{NDASH}{hu(i['w_ample_arrives']['k1'], 1)}%) {lb('E')}.")
        todo_li = (f"<b>What to do.</b> No position on our money view alone. There is no long at ${hu(d['price'])}: on our P50 a "
                   f"buyer earns less than the {pc(va['hurdle'])} cost of equity even with the rent kept. A long needs a stronger "
                   f"path and the rent kept: {out_txt}. There is no short on valuation alone: the price is "
                   f"{hu(-px['walk_move'], 0)}% above our walk-away level (${px['walk']}), a buyer still earns "
                   f"{hu(i['money']['k0'], 1)}{NDASH}{hu(i['money']['k1'], 1)}% a year on our P50, and at a 9% cost of equity the "
                   f"price is between its two levels (<a href=\"#band\">the hurdle band</a>). Our P10 "
                   f"({hu(i['money_p10']['k0'], 1)}% at k = 0) is {hu(dn, 1)} points under the {pc(va['hurdle'])} cost of equity, "
                   f"and our P90 ({hu(i['money_p90']['k1'], 1)}% at k = 1) is {hu(up, 1)} points over it: the skew is now "
                   f"negative, and the edge is small {lb('I')}.")
        if ww["k1"] >= hd:
            # WP150: weighted over the four worlds with the rent kept the return is above the hurdle; one world carries it
            assert i["money"]["k1"] < hd and n_below == 3 and NV["worlds_weighted_irr"]["irr_k1"] > va["hurdle"]
            todo_li = todo_li.replace(
                "A long needs a stronger",
                f"Weighted over the four worlds with the rent kept the return is {hu(ww['k1'], 1)}%, but one world carries it: "
                f"only the world where money is ample and power arrives is above the {pc(va['hurdle'])} cost of equity. A long "
                f"needs a stronger")
            assert "but one world carries it" in todo_li
        buyback = (f"Buybacks at ${hu(d['price'])} add value per share only on a path that is worth more than the price")
        conv = "that the price is above the value of our path"
    return f"""
<h3 id="nvda-street">What the market prices for Nvidia (price of {px['date']} 2026)</h3>
<p class="note pre">Conviction: low to medium. Nvidia{RSQ}s results and guide, the share price and the Street{RSQ}s estimates come from search results {lb('Fs')}; the paths, values and k are ours {lb('E')}. Source: <code>supply/power_street/out/nvda_check.json</code>.</p>
<p><b>{lead}: {hu(i['money']['k0'], 1)}% a year if the margin goes back to normal after 2030, and {hu(i['money']['k1'], 1)}% if the 2030 rent is kept for good.</b> We valued Nvidia on its data-center revenue by path, with the rent model{RSQ}s operating margin: {hu(m['margin_2027_pct'])}% in 2027, falling to {hu(m['margin_2030_pct'])}% in 2030 as the rent shrinks. Then we asked how much of the 2030 rent the price keeps after 2030. k = 0 means the margin goes back to normal ({pc(rm['normal'][1])}); k = 1 means the 2030 margin is kept for good.</p>
{keep(t)}
<p class="note aft">Calendar years, non-China. Weighted over the four worlds, a buyer earns {hu(ww['k0'], 1)}% (k = 0) to {edge_ret(ww['k1'], NV['worlds_weighted_irr']['irr_k1'])}% (k = 1). Edge Computing (${hu(NVI['company']['edge']['annual_b'], 1)}B a year) is valued at the normal margin on every path.</p>
<ul>
<li><b>Parts of the price</b> {lb('E')}. On our money path at {pc(va['hurdle'])}, the normal business (a {pc(rm['normal'][1])} margin in every year) is worth ${hu(pp['normal_business_b'])}B, {hu(pq['normal_business_b'])}% of the ${hu(d['market_value_b'])}B market value. The rent of 2027{NDASH}2030 adds ${hu(pp['rent_2027_2030_b'])}B ({hu(pq['rent_2027_2030_b'])}%). The other ${hu(pp['rent_after_2030_priced_b'])}B ({hu(pq['rent_after_2030_priced_b'])}%) is rent after 2030: the price needs a steady operating margin of {hu(d['steady_margin_pct']['money'])}% after 2030, against {hu(m['margin_2030_pct'])}% in 2030 on our path.</li>
<li><b>Earnings: we are below the Street.</b> Our 2027 EPS is ${hu(e['money'], 2)} on the money path and ${hu(e['outlook'], 2)} on Nvidia{RSQ}s outlook {lb('E')}. The Street{RSQ}s FY2028 EPS, from before the fall, is ${hu(se[0], 2)}{NDASH}{hu(se[1], 2)} {lb('Fs')}. Put on a calendar basis (${hu(d['street_cy2027_eps'][0], 2)}{NDASH}{hu(d['street_cy2027_eps'][1], 2)}), ours is {hu(-d['eps_gap_money_vs_street_pct'][1])}{NDASH}{hu(-d['eps_gap_money_vs_street_pct'][0])}% below it. At ${hu(d['price'], 2)} the stock trades at {hu(pe['money_2027'], 1)}{TIMES} our 2027 EPS and {hu(pe['street_fy2028'][0], 1)}{NDASH}{hu(pe['street_fy2028'][1], 1)}{TIMES} the Street{RSQ}s {lb('E')}.</li>
<li>{fall_li}</li>
<li>{todo_li}</li>
<li><b>The test in numbers: the Q1 FY2028 revenue guide (late February 2027).</b> Nvidia guides Q4 FY2027 at ${hu(q4['revenue_b'])}B {chr(0xB1)}{pc(q4['band'])} over {q4['weeks']} weeks, with a gross margin of {pcr(q4['gross_margin'][0], q4['gross_margin'][1])} and no China data-center compute {lb('Fs')}. Per week, that guide is {hu(d['q4_weekly_vs_q3_pct'], 1)}% above Q3 {lb('E')}. A Q1 FY2028 guide (13 weeks) of about ${hu(rg['money'])}B tracks our money path (${hu(d['funded_2027_b'][1])}B in calendar 2027). About ${hu(rg['outlook'])}B tracks Nvidia{RSQ}s outlook (${hu(d['outlook_2027_b'])}B), which is also our P90; about ${hu(rg['money_p10'])}B tracks our P10 {lb('E')}. At the ends of the Q4 band the two marks move to ${hu(bd['low']['money'])}{NDASH}{hu(bd['high']['money'])}B and ${hu(bd['low']['outlook'])}{NDASH}{hu(bd['high']['outlook'])}B. A guide of $140B or more says money is above our P50: then test the vendor lens (WP1) and the start of the rent model{RSQ}s Nvidia path {lb('I')}.</li>
<li><b>Bear and bull</b> {lb('E')}. Bear: on our P10 path (${hu(p10['rev_2027_b'])}B in 2027, ${hu(p10['rev_2030_b'])}B in 2030) a buyer earns {hu(i['money_p10']['k0'], 1)}{NDASH}{hu(i['money_p10']['k1'], 1)}%. The ${hu(sc['value'])}B of supply commitments, mostly multiyear memory with about ${hu(sc['in_fy2028'])}B in FY2028 {lb('Fs')}, would then cut the margin as well as the volume. Bull: on our P90 path (${hu(p90['rev_2027_b'])}B in 2027, ${hu(p90['rev_2030_b'])}B in 2030) a buyer earns {edge_ret(i['money_p90']['k0'], NV['paths']['money_p90']['irr_k0'])}{NDASH}{hu(i['money_p90']['k1'], 1)}%{' (the low end is on the hurdle)' if Decimal(str(i['money_p90']['k0'])) == Decimal(str(BOOK['hurdle'])) * 100 else ''}. {buyback} (Q3 FY2027: ${hu(q3['buybacks_b'], 1)}B, with ${hu(q3['buyback_authorization_left_b'], 1)}B of authorization left {lb('Fs')}).</li>
<li><b>China</b> {lb('Fs')} / {lb('I')}. On 15 December Nvidia halted shipments to Chinese customers of four AI chips that meet US export rules (L20, RTX Pro 5000, RTX Pro 5500 and RTX Pro 6000D); the reason and the length are not known. China is outside our basis, and the Q4 guide already has no China data-center compute, so our path does not move. A lasting halt takes away upside that the price may have counted.</li>
<li><b>Conviction: low to medium</b> {conv}. The valuation settings move k more than our P10{NDASH}P90 does: across 243 cases (cost of equity {pcr(va['cost_of_equity'][0], va['cost_of_equity'][-1])}, growth {pcr(va['growth'][0], va['growth'][-1])}, normal margin {pcr(rm['normal'][0], rm['normal'][-1])}, cash conversion {hu(va['cash_conversion'][0], 2)}{NDASH}{hu(va['cash_conversion'][-1], 2)}, price {chr(0xB1)}{pc(va['price_band'])}), k runs from {hu(d['grid_k'][0], 2)} to {hu(d['grid_k'][1], 2)} (median {hu(d['grid_k_median'], 2)}), with k {chr(0x2265)} 0 in {hu(d['grid_share_k_ge_0_pct'])}% and k {chr(0x2265)} 1 in {hu(d['grid_share_k_ge_1_pct'])}% {lb('E')}. At a {pc(rm['normal'][0])} normal margin k is {hu(nk['0.34'], 2)}; at {pc(rm['normal'][-1])} it is {hu(nk['0.47'], 2)}. What would change it: the Q1 FY2028 guide against ${hu(rg['money'])}B and ${hu(rg['outlook'])}B; the Q4 gross margin against the {pcr(q4['gross_margin'][0], q4['gross_margin'][1])} guide; and the supply commitments (a cut says Nvidia sees less demand).</li>
</ul>
<p class="note aft">Method {lb('E')}: value = owner cash flow for 2027{NDASH}2030, then a perpetuity from 2031, plus net cash (${hu(d['net_cash_b'], 1)}B) and the cash from 26 October to 31 December less the December dividend (${hu(d['stub_cash_b'], 1)}B). Owner cash flow = (data-center revenue {TIMES} (normal margin + the rent model{RSQ}s excess margin) + Edge Computing {TIMES} normal margin) {TIMES} (1 {MINUS} {pc(va['tax_rate'])} tax) {TIMES} {hu(va['cash_conversion'][1], 2)} cash conversion. The excess margin is the rent model{RSQ}s P50 rent {chr(0xF7)} its revenue: {hu(xs['2027'], 1)}%, {hu(xs['2028'], 1)}%, {hu(xs['2029'], 1)}% and {hu(xs['2030'], 1)}% in 2027{NDASH}2030 ({hu(d['excess_now_pct'], 1)}% now). The perpetuity carries the normal margin plus k {TIMES} the 2030 excess margin and grows {pc(va['growth'][1])} a year, between our path{RSQ}s own growth in 2029{NDASH}2030 (about 1%) and nominal GDP. The price, the guide and the Street{RSQ}s EPS come from search snippets {lb('Fs')}; the Street{RSQ}s EPS is from before the fall. The share count ({hu(sh['value'])} million; {hu(sh['range'][0])}{NDASH}{hu(sh['range'][1])} in the range) moves k by 0.04. The check has no line for businesses that our model does not count.</p>"""


# ---------------------------------------------------------------- Broadcom (WP73, 19 December 2026) ----
_AV_ROWS = (("money", "Our money path (served custom-chip spend, P50)"), ("money_p10", "Our money path at P10"),
            ("money_p90", "Our money path at P90"),
            ("w_caps_arrives", None), ("w_caps_slow", None), ("w_ample_slow", None), ("w_ample_arrives", None),
            ("rent_link", f"The rent model{RSQ}s link path (Broadcom keeps its 2026 share of all custom-chip spend)"),
            ("outlook", f"Broadcom{RSQ}s outlook for 2027{NDASH}2028, then all buyers{RSQ} custom-chip spend"))


def _pts(x):
    """'4 points', '1 point': half-up once from the raw difference."""
    t = hu(x)
    return f"{t} point" + ("" if t == "1" else "s")


def street_broadcom():
    """Seventh Street item on the Decision page: Broadcom, a little below the Street on 2027 earnings, with a share price
    that needs the AI rent to last (from the display block of avgo_check.json, rounded once from the raw values)."""
    d = AV["display"]
    i, k, e, g = d["irr_pct"], d["k_at_10pct"], d["eps_2027"], d["eps_gap_money_vs_street_pct"]
    rg, f8, se, sc = d["rule_q2_ai_guide_b"], d["rule_fy2028_ai_b"], d["street_fy2027_eps"], d["street_cy2027_eps"]
    co = AVI["company"]
    ar, scm = d["annual_report"], co["fy26_10k"]["supply_commitments_b"]             # WP143
    oc_, ah = ar["commitments_fy2028_over_cost_pct"], ar["commitments_ahead_of_need_b"]
    assert oc_["money"] > oc_["broadcom_view"] > 100 and ah["money"] > 0
    nvm = NV["display"]["irr_pct"]["money"]
    if _nv_vs_av() == "nvda":
        nv_av = (f"So on our money view Nvidia is the better buy of the two: Nvidia{RSQ}s price is at our path, and Broadcom{RSQ}s "
                 f"is above it unless the AI rent lasts for good {lb('I')}.")
    else:
        nv_av = (f"So on our money view neither is a buy: both prices are above our paths. Nvidia earns more with no rent after "
                 f"our path ({hu(nvm['k0'], 1)}% against {hu(i['money']['k0'], 1)}%), and Broadcom earns more if the rent lasts "
                 f"({hu(i['money']['k1'], 1)}% against {hu(nvm['k1'], 1)}%) {lb('I')}.")
    return f"""<p>{lb('I')} <b>Broadcom: we are a little below the Street on 2027 earnings, and the share price needs the AI rent to last.</b></p>
<ul class="pts">
<li>Our money path funds ${hu(d['revenue_money_b']['2027'])}B of Broadcom AI revenue in calendar 2027, the same as Broadcom{RSQ}s FY2027 outlook (${hu(co['fy27_ai_outlook_b']['value'])}B) put on a calendar basis. Our 2027 EPS (${hu(e['money'], 2)}) is {hu(-g[1])}{NDASH}{hu(-g[0])}% below the Street{RSQ}s FY2027 EPS (${hu(se[0], 2)}{NDASH}{hu(se[1], 2)}) put on a calendar basis (${hu(sc[0], 2)}{NDASH}{hu(sc[1], 2)}) {lb('E')}.</li>
<li>The gap is in 2028: our money path gives about ${hu(f8['money'])}B of FY2028 AI revenue, against Broadcom{RSQ}s September view of about ${hu(f8['broadcom_view'])}B (first item above) {lb('E')}.</li>
<li>Broadcom has bought supply for its own view. Its annual report shows ${hu(scm['fy2028'], 1)}B of long-term supply commitments for FY2028: {hu(oc_['broadcom_view'])}% of the cost of sales that its view needs at today{RSQ}s cost share, and {hu(oc_['money'])}% of what our path needs. If FY2028 comes in on our path, about ${hu(ah['money'])}B of that supply is ahead of need {lb('Fs')} / {lb('E')}.</li>
<li>At ${hu(d['price'], 2)} ({_ts_date(co['price']['date'])}) the price pays for our P50 only if about all of the 2030 AI rent is kept for good (k = {hu(k['money'], 2)}). A buyer earns {hu(i['money']['k0'], 1)}% a year on our P50 if the AI margin goes back to normal after 2030, and {hu(i['money']['k1'], 1)}% if the rent lasts: below the {pc(AV['valuation']['hurdle'])} cost of equity at both ends {lb('E')}.</li>
<li>{nv_av}</li>
<li>The test is the Q2 FY2027 AI revenue guide (early March 2027): about ${hu(rg['money'], 1)}B tracks our money path and Broadcom{RSQ}s own outlook, about ${hu(rg['money_p10'], 1)}B our P10 and about ${hu(rg['money_p90'], 1)}B our P90. <a href="#avgo-street">Section 4</a> gives the check.</li>
</ul>"""


def avgo_street_block():
    """What Broadcom's share price pays for, against our money path and the rent model's custom-chip rent (WP73)."""
    d = AV["display"]
    i, k, pt, ww = d["irr_pct"], d["k_at_10pct"], d["paths_table"], d["worlds_weighted_irr_pct"]
    pp, pq, e, pe = d["parts_b"], d["parts_pct"], d["eps_2027"], d["pe"]
    rg, rq, f8, xs = d["rule_q2_ai_guide_b"], d["rule_q_growth_pct"], d["rule_fy2028_ai_b"], d["excess_pct_money"]
    se, sc, g = d["street_fy2027_eps"], d["street_cy2027_eps"], d["eps_gap_money_vs_street_pct"]
    va, rm, co, fi, gm = AV["valuation"], AV["rent_model"], AV["company"], AV["financing"], AV["grid_money"]
    ci = AVI["company"]
    q1, sh, ol = ci["q1_fy27_guide"], ci["shares_m"], ci["fy27_ai_outlook_b"]
    nk, nf, inf = d["normal_k"], d["k_no_fade"], d["irr_no_fade_pct"]
    raw, nvi = AV["paths"], NV["display"]["irr_pct"]["money"]
    nv_better = (", so Nvidia is the better buy of the two." if _nv_vs_av() == "nvda" else
                 ": more than Broadcom with no rent after our path and less if the rent lasts, so neither is the better buy.")
    m = pt["money"]
    rows = []
    for pid, lab in _AV_ROWS:
        p = pt[pid]
        rows.append([_nv_label(pid, lab), f"{hu(p['rev_2027_b'])} / {hu(p['rev_2028_b'])} / {hu(p['rev_2030_b'])}",
                     f"{hu(p['margin_2027_pct'])}% / {hu(p['margin_2030_pct'])}%",
                     f"{hu(i[pid]['k0'], 1)}% / {hu(i[pid]['k1'], 1)}%", hu(k[pid], 2)])
    t = table([f"Path {lb('E')}", "AI revenue 2027 / 2028 / 2030 ($B)", "AI operating margin 2027 / 2030",
               f"Return at ${hu(d['price'], 2)}: k = 0 / k = 1", "k the price pays for at a 10% cost of equity"],
              rows, num=(1, 2, 3, 4), colw=["32%", "20%", "14%", "17%", "17%"])
    p10, p90, cs, aa = pt["money_p10"], pt["money_p90"], pt["w_caps_slow"], pt["w_ample_arrives"]
    gr = [D_(v["ai_growth_2030"]) for v in raw.values()]
    dk = max(abs(D_(v["k"]) - D_(raw["money"]["k_at_hurdle"])) for v in AV["shares_sensitivity"].values())
    below = (D_(va["hurdle"]) - D_(raw["money_p10"]["irr_k0"])) * 100
    above = (D_(raw["money_p90"]["irr_k1"]) - D_(va["hurdle"])) * 100
    # WP143: the guarantee terms and the FY2026 10-K block (display values, rounded once in avgo_check.py)
    ar, rv, tk = d["annual_report"], fi["rvg"], ci["fy26_10k"]
    oc, jn, scm, cn = rv["october_2026"], rv["june_2026"], tk["supply_commitments_b"], tk["concentration"]
    rc, shr, oa, oc_, ce = (ar["rvg_cost_at_peak_b"], ar["rvg_share_of_market_value_pct"], ar["commitments_fy2028_over_ai_pct"],
                           ar["commitments_fy2028_over_cost_pct"], ar["cost_share_at_which_equal_pct"])
    assert oc["liability_at_fy2026_end_b"] == 0 and rv["secured_loans_drawn_b"] == 0 and rc["0.725"] == 0
    assert oc["lease_years"] == 5 and oc["peak_when"] == "the second quarter of fiscal 2028"      # the words of the bullet
    assert ar["commitments_move_b"]["fy2027"] < 0 < ar["commitments_move_b"]["fy2028"]
    assert d["ai_margin_allowed_pct"][0] <= ar["ai_margin_at_other_semis_margin_pct"] <= d["ai_margin_allowed_pct"][1]
    q4, may = ci["q4_fy26"], scm["at_2026_05_03"]
    ah, ty, ss = ar["commitments_ahead_of_need_b"], ar["commitments_two_years_b"], ar["sales_supported_b"]
    sx = ar["sales_supported_over_performance_obligations_x"]
    # the words of the two bullets: "sized for the view and not for our path", "fell", "rose", "agrees in direction"
    assert oc_["money"] > oc_["broadcom_view"] > 100 and ce["money"] > ce["broadcom_view"] > ar["semis_cost_share_pct"]
    assert ce["broadcom_view"] - ar["semis_cost_share_pct"] < 10 < ce["money"] - ar["semis_cost_share_pct"]
    assert may["fy2027"] > scm["fy2027"] and may["fy2028"] < scm["fy2028"] and q1["gross_margin"] < 0.73
    assert ah["money_p10"] > ah["money"] > ah["money_p90"] > 0 and shr["with_loans"] < 5 and sx["fit_cost_share"] > 1
    owed = pc(oc["share_of_lease_owed"], 1)
    m132 = hu(D_(scm["total_by_quarter_end"]["2025-11"]) * 1000)
    return f"""
<h3 id="avgo-street">What the market prices for Broadcom (price of {_ts_date(ci['price']['date'])} 2026; annual report read on 27 December)</h3>
<p class="note pre">Conviction: low to medium. Broadcom{RSQ}s results, guides and outlooks, the share price and the Street{RSQ}s estimates come from search results {lb('Fs')}; the paths, values and k are ours {lb('E')}. Source: <code>supply/power_street/out/avgo_check.json</code>.</p>
<p><b>Broadcom{RSQ}s share price pays for our custom-chip path only if about all of the 2030 AI rent is kept for good. At ${hu(d['price'], 2)} a buyer earns less than the cost of equity on our P50: {hu(i['money']['k0'], 1)}% a year if the AI margin goes back to normal after 2030, and {hu(i['money']['k1'], 1)}% if the 2030 AI rent is kept for good.</b> We valued Broadcom on its AI revenue by path, with the rent model{RSQ}s custom-chip margin: an AI operating margin of {hu(m['margin_2027_pct'])}% in 2027 and {hu(m['margin_2030_pct'])}% in 2030 on our P50. Then we asked how much of the 2030 AI rent the price keeps after 2030. k = 0 means the AI margin goes back to normal ({pc(rm['normal'][1])}); k = 1 means the 2030 AI margin is kept for good.</p>
{keep(t)}
<p class="note aft">Calendar years; Broadcom{RSQ}s fiscal year ends in early November. Weighted over the four worlds, a buyer earns {hu(ww['k0'], 1)}% (k = 0) to {edge_ret(ww['k1'], AV['worlds_weighted_irr']['irr_k1'])}% (k = 1).{_bl_av_note()} Other chips (${hu(co['other_semis_b'], 1)}B a year) and software (${hu(co['software_b']['2027'], 1)}B in 2027, +{pc(ci['software']['growth_to_2030'])} a year) are valued at their own margins ({pc(co['other_semis_margin'])} and {pc(co['software_margin'])}) on every path.</p>
<ul>
<li><b>Parts of the price</b> {lb('E')}. On our money path at {pc(va['hurdle'])}, the normal business (a {pc(rm['normal'][1])} AI margin in every year, with other chips and software at their own margins) is worth ${hu(pp['normal_business_b'])}B, {hu(pq['normal_business_b'])}% of the ${hu(d['market_value_b'])}B market value. The AI rent of 2027{NDASH}2030 adds ${hu(pp['rent_2027_2030_b'])}B ({hu(pq['rent_2027_2030_b'])}%). The other ${hu(pp['rent_after_2030_priced_b'])}B ({hu(pq['rent_after_2030_priced_b'])}%) is AI rent after 2030: the price needs a steady AI operating margin of {hu(d['steady_ai_margin_pct']['money'])}% after 2030, against {hu(m['margin_2030_pct'])}% in 2030 on our path.</li>
<li><b>Earnings: we are a little below the Street.</b> Our calendar-2027 EPS is ${hu(e['money'], 2)} on the money path (${hu(e['money_p10'], 2)} at P10, ${hu(e['money_p90'], 2)} at P90) {lb('E')}. The Street{RSQ}s FY2027 EPS after the results is ${hu(se[0], 2)}{NDASH}{hu(se[1], 2)} {lb('Fs')}. Put on a calendar basis (${hu(sc[0], 2)}{NDASH}{hu(sc[1], 2)}), ours is {hu(-g[1])}{NDASH}{hu(-g[0])}% below it. At ${hu(d['price'], 2)} the stock trades at {hu(pe['money_2027'], 1)}{TIMES} our 2027 EPS and {hu(pe['street_fy2027'][0], 1)}{NDASH}{hu(pe['street_fy2027'][1], 1)}{TIMES} the Street{RSQ}s FY2027 EPS. On 2028 it trades at {hu(pe['money_2028'], 1)}{TIMES} our EPS (${hu(d['eps_2028']['money'], 2)}) and {hu(pe['broadcom_fy2028_view'], 1)}{TIMES} Broadcom{RSQ}s September view of FY2028 EPS (above ${hu(ci['fy28_ai_view_b']['eps_above'])}) {lb('E')}.</li>
<li><b>What the price pays for</b> {lb('I')}. On our P50 a buyer reaches {pc(va['hurdle'])} a year only if about all of the 2030 AI rent is kept for good (k = {hu(k['money'], 2)}). Only Broadcom{RSQ}s own outlook (k = {hu(k['outlook'], 2)}) and the world where money is ample and power arrives (k = {hu(k['w_ample_arrives'], 2)}) leave room. When money caps chips and power is slow, the price needs {hu(raw['w_caps_slow']['k_at_hurdle'], 1)} times the 2030 AI rent kept for good.</li>
<li><b>What to do.</b> {lb('I')} No new long on our money view: a buyer earns {hu(i['money']['k0'], 1)}{NDASH}{hu(i['money']['k1'], 1)}% a year on our P50, below the {pc(va['hurdle'])} cost of equity even if the rent lasts. On the same money view Nvidia gives {hu(nvi['k0'], 1)}{NDASH}{hu(nvi['k1'], 1)}%{nv_better} A short needs Broadcom to cut its FY2028 view of about ${hu(f8['broadcom_view'])}B toward our ${hu(f8['money'])}B, and we have no date for that; Broadcom{RSQ}s outlook gives {hu(i['outlook']['k0'], 1)}{NDASH}{hu(i['outlook']['k1'], 1)}%, and the world where money is ample and power arrives {hu(i['w_ample_arrives']['k0'], 1)}{NDASH}{hu(i['w_ample_arrives']['k1'], 1)}%. So we do not short on valuation alone. The skew is mildly negative: our P10 ({hu(i['money_p10']['k0'], 1)}% at k = 0) is about {_pts(below)} below the {pc(va['hurdle'])} cost of equity, and our P90 ({hu(i['money_p90']['k1'], 1)}% at k = 1) only about {_pts(above)} above it.</li>
<li><b>The test in numbers: the Q2 FY2027 AI revenue guide (early March 2027).</b> Broadcom guides Q1 FY2027 AI revenue at ${hu(q1['ai_revenue_b'])}B (+209%) and raised its FY2027 AI outlook to ${hu(ol['value'])}B from ${hu(ol['before'])}B {lb('Fs')}. On a calendar basis that outlook is about ${hu(d['revenue_outlook_b']['2027'])}B, the same as our money path {lb('E')}. A Q2 FY2027 AI guide of about ${hu(rg['money'], 1)}B ({hu(rq['money'], 1)}% a quarter) tracks both; about ${hu(rg['money_p10'], 1)}B tracks our P10 and about ${hu(rg['money_p90'], 1)}B our P90 {lb('E')}. For 2028 the test is Broadcom{RSQ}s next FY2028 view: our money path gives about ${hu(f8['money'])}B of FY2028 AI revenue (${hu(f8['money_p10'])}{NDASH}{hu(f8['money_p90'])}B at P10{NDASH}P90), against its September view of about ${hu(f8['broadcom_view'])}B {lb('Fs')}. The ${hu(f8['broadcom_view'])}B needs Broadcom{RSQ}s XPUs to take about {pc(d['xpu_share_2028_outlook'])} of the custom-chip spend of the buyers it serves, above the plausible {pcr(*d['share_band'])} in {pc(d['p_above_band_2028'], 1)} of draws {lb('E')}.</li>
<li><b>Bear and bull</b> {lb('E')}. Bear: on our P10 path (${hu(p10['rev_2027_b'])}B in 2027, ${hu(p10['rev_2030_b'])}B in 2030) a buyer earns {hu(i['money_p10']['k0'], 1)}{NDASH}{hu(i['money_p10']['k1'], 1)}%. When money caps chips and power is slow, the 2030 AI margin falls to {hu(cs['margin_2030_pct'])}% and a buyer earns {hu(i['w_caps_slow']['k0'], 1)}{NDASH}{hu(i['w_caps_slow']['k1'], 1)}%. Bull: on our P90 path (${hu(p90['rev_2027_b'])}B in 2027, ${hu(p90['rev_2030_b'])}B in 2030) a buyer earns {hu(i['money_p90']['k0'], 1)}{NDASH}{hu(i['money_p90']['k1'], 1)}%, and on Broadcom{RSQ}s outlook {hu(i['outlook']['k0'], 1)}{NDASH}{hu(i['outlook']['k1'], 1)}%. When money is ample and power arrives, the 2030 AI margin rises to {hu(aa['margin_2030_pct'])}% and a buyer earns {hu(i['w_ample_arrives']['k0'], 1)}{NDASH}{hu(i['w_ample_arrives']['k1'], 1)}%. Rack systems that carry more memory would lower the AI margin on every path; the first sign is the Q1 FY2027 gross margin guide (about {pc(q1['gross_margin'])}, from 73%) {lb('Fs')}.</li>
<li><b>Vendor credit</b> {lb('Fs')} / {lb('I')}. Bank of America, Blackstone, Citi and Morgan Stanley committed ${hu(fi['spv_b'])}B to a vehicle that buys Broadcom{RSQ}s XPUs and networking and leases them to Anthropic on five-year leases, with deliveries from 2027. Broadcom{RSQ}s annual report (read from search text on 27 December) caps its residual-value guarantees for that vehicle at ${hu(oc['cap_b'])}B and puts their peak at about ${hu(oc['peak_b'])}B in {oc['peak_when']}. Broadcom pays only if the lessee defaults: {owed} of the lease amounts still owed, less what the racks fetch on a re-lease or sale. At the peak that is ${hu(rc['0'], 1)}B if the racks fetch nothing, ${hu(rc['0.5'], 1)}B if they fetch half of what is owed, and nothing at {owed} or more {lb('E')}. Reports of the filings add an earlier guarantee of about ${hu(jn['cap_b'])}B (June 2026, an {pc(jn['share_of_lease_owed'])} threshold) and up to ${hu(rv['secured_loan_commitments_b'], 1)}B of secured loans for rack purchases, none drawn. The two caps (${hu(ar['rvg_caps_b'])}B) are {hu(shr['two_caps'], 1)}% of the market value, and {hu(shr['with_loans'], 1)}% with the loans {lb('E')}. That is still small against the price. But vendor credit is now a programme, not one deal, and the annual report says that some customers want to lease and not buy. If lease demand or chip values fall (as <a href="#gpurents">GPU rents</a> did in November), Broadcom carries part of the loss. It sits in our worlds where money caps chips, not in our P50.</li>
<li><b>The annual report (10-K)</b> {lb('Fs')} / {lb('E')}. We read it from search text on 27 December; one summary dates the filing 16 December 2026. The margin test of this check passes. Semiconductor solutions earned an operating margin of {hu(ar['semis_margin_pct']['fy26'], 1)}% in FY2026 ({hu(ar['semis_margin_pct']['fy25'], 1)}% in FY2025; {pc(q4['semis_operating_margin'])} in Q4), and AI was {hu(ar['ai_share_of_semis_pct']['fy26'])}% of the segment for the year ({hu(ar['ai_share_of_semis_pct']['q4'])}% in Q4). At the other-chip margin of this check ({pc(co['other_semis_margin'])}) the full-year figures give an AI margin of {hu(ar['ai_margin_at_other_semis_margin_pct'], 1)}%, inside the {hu(d['ai_margin_allowed_pct'][0])}{NDASH}{hu(d['ai_margin_allowed_pct'][1])}% that the Q4 figures allow. Software earned {hu(ar['software_margin_pct']['fy26'], 1)}% for the year, by difference ({pc(co['software_margin'])} in Q4). Also in the 10-K: ${hu(tk['performance_obligations_b'], 1)}B of contracted future sales (performance obligations, for the whole company); one distributor at {pc(cn['one_distributor_share'])} of revenue ({pc(cn['one_distributor_share_fy25'])} in FY2025); and the top five end customers at about {pc(cn['top_five_end_customers_share'])} (about {pc(cn['top_five_end_customers_share_fy25'])}).</li>
<li><b>Supply bought ahead</b> {lb('Fs')} / {lb('E')} / {lb('I')}. The new number in the 10-K is the supply that Broadcom has committed to buy: ${hu(scm['total'], 1)}B of long-term supply commitments at 1 November (${m132}M a year before), {hu(ar['commitments_over_fcf_x']['total'], 1)} times the free cash flow of FY2026. Of that, ${hu(scm['fy2027'], 1)}B is for FY2027, ${hu(scm['fy2028'], 1)}B for FY2028 and ${hu(scm['fy2029'], 1)}B for FY2029. The FY2028 line is {hu(oa['broadcom_view'])}% of Broadcom{RSQ}s FY2028 AI view (${hu(f8['broadcom_view'])}B) and {hu(oa['money'])}% of our money path (${hu(f8['money'])}B). At the segment{RSQ}s Q4 cost share ({hu(ar['semis_cost_share_pct'])}% of revenue) it is {hu(oc_['broadcom_view'])}% of the cost of sales that Broadcom{RSQ}s view needs and {hu(oc_['money'])}% of what our path needs. It fits the view at a cost share of {hu(ce['broadcom_view'])}%, which agrees in direction with the Q1 FY2027 gross-margin guide (about {pc(q1['gross_margin'])}, from 73%) {lb('E')}. So the commitments are sized for Broadcom{RSQ}s view and not for our path {lb('I')}. If FY2028 comes in on our path, about ${hu(ah['money'])}B of that supply is ahead of need (${hu(ah['money_p90'])}B at our P90, ${hu(ah['money_p10'])}B at our P10) {lb('E')}. Two more points. First, between 3 May and 1 November the FY2027 line fell from ${hu(may['fy2027'], 1)}B to ${hu(scm['fy2027'], 1)}B and the FY2028 line rose from ${hu(may['fy2028'], 1)}B to ${hu(scm['fy2028'], 1)}B, while the two years together went from ${hu(ty['at_2026_05_03'], 1)}B to ${hu(ty['at_2026_11_01'], 1)}B. The simplest reading is that supply moved from FY2027 into FY2028 {lb('I')}. But Broadcom raised its FY2027 AI outlook to ${hu(ol['value'])}B (from ${hu(ol['before'])}B) on 9 December, so the move does not show in its own sales view, and we do not know the cause. The Q2 FY2027 guide (early March) is the test. Second, the commitments support about ${hu(ss['fit_cost_share'])}B of sales at a {hu(ce['broadcom_view'])}% cost share, {hu(sx['fit_cost_share'], 1)} times the contracted future sales. On these figures Broadcom, and not its customers, carries the difference, unless the supply contracts can be cancelled or customers back them in another way {lb('I')}. The search text does not say what the commitments buy or how firm they are.</li>
<li><b>Google</b> {lb('Fs')} / {lb('I')}. A November report said that Google cut its planned 2027 TPU orders from Broadcom. Citi said in December that Google is asking for more, not less, and puts Broadcom{RSQ}s sales to Google at $34.4B in FY2027 and $43.6B in FY2028. Alphabet is the largest buyer in our vendor lens. If Google moves part of its design work to another partner, Broadcom moves toward our P10, but the custom-chip spend does not change.</li>
<li><b>Conviction: low to medium</b> that the price is rich against our path. The valuation settings move k more than our P10{NDASH}P90 does ({hu(k['money_p90'], 2)}{NDASH}{hu(k['money_p10'], 2)}): across {gm['points']} cases (cost of equity {pcr(va['cost_of_equity'][0], va['cost_of_equity'][-1])}, growth {pcr(va['growth'][0], va['growth'][-1])}, normal margin {pcr(rm['normal'][0], rm['normal'][-1])}, cash conversion {hu(va['cash_conversion'][0], 2)}{NDASH}{hu(va['cash_conversion'][-1], 2)}, price {chr(0xB1)}{pc(va['price_band'])}), k runs from {hu(d['grid_k'][0], 2)} to {hu(d['grid_k'][1], 2)} (median {hu(d['grid_k_median'], 2)}), with k {chr(0x2265)} 1 in {hu(d['grid_share_k_ge_1_pct'])}% {lb('E')}. At a {pc(rm['normal'][0])} normal margin k is {hu(nk['0.2'], 2)}; at {pc(rm['normal'][-1])} it is {hu(nk['0.3'], 2)}. With no fade after 2030 (growth at {pc(va['growth'][1])} from 2031), k is {hu(nf['money'], 2)} and a buyer earns {hu(inf['money']['k0'], 1)}{NDASH}{hu(inf['money']['k1'], 1)}%. What would change it: the Q2 FY2027 AI guide against ${hu(rg['money_p10'], 1)}B, ${hu(rg['money'], 1)}B and ${hu(rg['money_p90'], 1)}B; Broadcom{RSQ}s next FY2028 view against ${hu(f8['broadcom_view'])}B; Google{RSQ}s TPU orders; the AI margin as rack systems carry more memory; and the FY2028 line of the supply commitments in the next quarterly report (March 2027).</li>
</ul>
<p class="note aft">Method {lb('E')}: value = owner cash flow for 2027{NDASH}2030, then five fade years (2031{NDASH}2035) in which AI growth falls in a straight line to {pc(va['growth'][1])}, then a perpetuity that grows {pc(va['growth'][1])} a year; less net debt (${hu(d['net_debt_b'], 1)}B), plus the cash from 2 November to 31 December less the December dividend (${hu(d['stub_cash_b'], 1)}B). The fade is ours: on every path AI revenue still grows {pcr(min(gr), max(gr))} in 2030. Owner cash flow = (AI revenue {TIMES} AI margin + other chips {TIMES} {pc(co['other_semis_margin'])} + software {TIMES} {pc(co['software_margin'])}) {TIMES} (1 {MINUS} {pc(va['tax_rate'])} tax) {TIMES} {hu(va['cash_conversion'][1], 2)} cash conversion. The AI margin is the normal {pc(rm['normal'][1])} plus the rent model{RSQ}s excess margin (rent {chr(0xF7)} revenue): {hu(xs['2027'], 1)}%, {hu(xs['2028'], 1)}%, {hu(xs['2029'], 1)}% and {hu(xs['2030'], 1)}% in 2027{NDASH}2030 ({hu(d['excess_now_pct'], 1)}% now). After 2030 it is the normal margin plus k {TIMES} the 2030 excess margin. AI revenue = the custom-chip spend of the buyers Broadcom serves (Alphabet, Meta, Anthropic and OpenAI) {TIMES} a {pc(d['xpu_share_2027'])} XPU share (the share that Broadcom{RSQ}s own 2027 outlook takes) + AI networking. The price, the guides, the outlooks and the Street{RSQ}s EPS come from search snippets {lb('Fs')}. The share count ({hu(sh['value'])} million; {hu(sh['range'][0])}{NDASH}{hu(sh['range'][1])} in the range) moves k by {hu(dk, 2)} at most.</p>"""

# ---------------------------------------------------------------- Vertiv (WP75, 19 December 2026) ----
_VR_ROWS = (("lead", f"The rent model{RSQ}s link path (half a year ahead of our power path; AI share 60%, P50)"),
            ("lead_ai_p10", "The link path at an AI share of 45%"),
            ("lead_ai_p90", "The link path at an AI share of 75%"),
            ("w_arrives", None), ("w_slow", None),
            ("global_chips", "The link path on the global AI chip build (non-China), not US power"),
            ("same_year", "The link path counted in the same year as the power (the rule before WP74)"),
            ("lead_frame_margin", f"The link path{RSQ}s sales at Vertiv{RSQ}s margin frame (27% in 2030)"),
            ("frame_end", f"Vertiv{RSQ}s frame, end point: its 2030 level from 2025 at 21% a year"),
            ("frame_rate", f"Vertiv{RSQ}s frame, rate: 21% a year from 2026"))


def _vr_label(pid, lab):
    """Row label: a path name, or one of the two power worlds with its reconciled weight (the money worlds do not move
    the link's sales)."""
    if lab:
        return lab
    name = "Power arrives" if pid == "w_arrives" else "Power is slow"
    return f"{name} (both money worlds, {hu(VR['display']['world_prob_pct'][pid])}%)"


def _vr_sales_share():
    """Share of the k = 1 value gap (price less the link path) that the frame's end-point sales close; the rest is the
    margin frame on the link path's sales. From the raw bridge, rounded once."""
    b = VR["bridge_k1_per_share"]
    gap = D_(b["price"]) - D_(b["link_path"])
    share = (D_(b["sales_to_frame_end"]) - D_(b["margin_to_frame"])) / gap
    assert Decimal("0.6") <= share <= Decimal("0.73"), share     # the text says "about two thirds"
    return share


def book_block():
    """One view across the checked names (WP77): the buyer's return a year at today's price on our P50 map, with no rent after
    our path (k = 0) and with the last path-year rent kept, in each world, against one 10% hurdle (from the display block of
    book_check.json, each number rounded once from the raw values; the short stances and tests are hand-kept in book_inputs.json)."""
    d, N = BOOK["display"], BOOK["names"]
    R = {x["id"]: x for x in d["rows"]}
    WL = {"Money caps chips, power is slow": "when money caps chips and power is slow", "power is slow": "when power is slow"}
    LINK = {"nvda": "nvda-street", "avgo": "avgo-street", "vrt": "vrt-street", "gev": "turbine-street", "sie": "turbine-street",
            "ceg": "ipp-street", "vst": "ipp-street", "tln": "ipp-street", "nrg": "ipp-street", "mu": "memory-street"}
    IPP = ("ceg", "vst", "tln", "nrg")
    WORD = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven", 8: "Eight", 9: "Nine"}

    def p1(x):
        return hu(x, 1) + "%"

    def price(i):
        x = R[i]
        cur = "EUR " if x["currency"].startswith("EUR") else "$"
        v = Decimal(str(x["price"]))
        txt = cur + hu(v, 0 if v == v.to_integral_value() else 2)
        return f"{txt} ({_ts_date(x['price_date'])}{', estimate' if N[i]['price_label'] == 'E' else ''})"

    def names(g):
        ns = [R[i]["name"] for i in BOOK["groups"][g]["names"]]
        return ", ".join(ns[:-1]) + " and " + ns[-1]

    rows = []
    for x in d["rows"]:
        i = x["id"]
        if x["worst_label"] == "the same in all four":
            w = f"{p1(x['weighted_pct']['k0'])} (the same in all four)"
        else:
            w = f"{p1(x['weighted_pct']['k0'])} ({p1(x['worst_pct']['k0'])} {WL[x['worst_label']]})"
        rows.append([f'<a href="#{LINK[i]}">{x["name"]}</a>, {price(i)}', f"{p1(x['k0_pct'])} / {p1(x['kept_pct'])}", w,
                     hu(x["k_hurdle"], 2) + ("*" if i in IPP else ""), N[i]["test_short"].replace("'", RSQ),
                     N[i]["stance_short"].replace("'", RSQ)])
    t = table(["Name, price (date)", f"Return a year on our P50, k = 0 / rent kept {lb('E')}",
               f"Over the four worlds, k = 0: weighted (worst) {lb('E')}", f"Rent kept that 10% needs (k) {lb('E')}",
               "Next dated test", f"Stance {lb('I')}"],
              rows, num=(1, 3), colw=["19%", "13%", "20%", "10%", "18%", "20%"])
    side = d["side_mean_k0_by_world_pct"]
    pw = side["power"].values()
    mu, nv, av = R["mu"], R["nvda"], R["avgo"]
    pr = {(q["long"], q["short"]): q for q in BOOK["pairs_every_world"]}
    na, sg_ = pr.get(("nvda", "avgo")), pr[("sie", "gev")]
    assert not sg_["fails_on_cross_case"]
    assert sg_["min_gap_pct"]["k0"] == sg_["max_gap_k0_pct"]       # the text says "in every world" with one number
    sg_txt = (f"Siemens Energy over GE Vernova: {hu(sg_['min_gap_pct']['k0'], 1)} points in every world and "
              f"{hu(sg_['company_views_pct']['k0'], 1)} on their own margins, and it holds when GE Vernova meets its own margins.")
    if na is not None:
        assert na["fails_on_cross_case"]
        pairs_li = (f"<li><b>Two pairs hold in every world on our map</b> {lb('I')}. Nvidia over Broadcom: "
                    f"{hu(na['min_gap_pct']['k0'], 1)}{NDASH}{hu(na['max_gap_k0_pct'], 1)} points a year at k = 0 in each world, and "
                    f"{hu(na['company_views_pct']['k0'], 1)} points on each company{RSQ}s own outlook; it fails when Broadcom meets "
                    f"its own outlook with the rent kept ({p1(av['company_pct']['kept'])}, against {p1(nv['kept_pct'])} for Nvidia on "
                    f"our path). {sg_txt} Conviction is low on both.</li>")
    else:
        # WP148: at $141.83 Nvidia no longer beats Broadcom in every world with the rent kept
        kn = next(q for q in BOOK["key_pairs"] if (q["long"], q["short"]) == ("nvda", "avgo"))["not_in_every_world"]
        assert kn["holds_in_every_world_by_case"] == {"k0": True, "kept": False}
        assert kn["gap_pct"]["kept"]["min"] < 0 < kn["gap_pct"]["kept"]["max"] and kn["gap_pct"]["k0"]["min"] > 0
        fw = [w for w, k in kn["fails_in"]]
        assert all(k == "kept" for w, k in kn["fails_in"]) and len(fw) == len(set(fw))
        WN = {"caps_arrives": "money caps chips and power arrives", "ample_arrives": "money is ample and power arrives",
              "ample_slow": "money is ample and power is slow", "caps_slow": "money caps chips and power is slow"}
        assert len(fw) == 2, "the text names two worlds"
        gmin, gmax = kn["gap_pct"]["kept"]["min"], kn["gap_pct"]["kept"]["max"]
        pairs_li = (f"<li><b>One pair holds in every world on our map; Nvidia over Broadcom no longer does</b> {lb('I')}. {sg_txt} "
                    f"Conviction is low. Nvidia over Broadcom still holds with no rent after our path: "
                    f"{hu(kn['gap_pct']['k0']['min'], 1)}{NDASH}{hu(kn['gap_pct']['k0']['max'], 1)} points a year at k = 0 in each "
                    f"world. With the rent kept it fails in {WORD[len(fw)].lower()} of the four worlds (when {WN[fw[0]]}, and when "
                    f"{WN[fw[1]]}): Broadcom earns up to {hu(-gmin, 1)} points a year more, and Nvidia at most {hu(gmax, 1)} more "
                    f"in the other worlds. At ${hu(Decimal(str(nv['price'])), 2)} Nvidia{RSQ}s return with the rent kept is {p1(nv['kept_pct'])} on our "
                    f"path, against {p1(av['kept_pct'])} for Broadcom. This pair is not a position on our map.</li>")
    st = len(BOOK["stale_prices"])
    # WP142: the weighted mean may sit on the hurdle (10.1% at $678.07) or below it (4.5% at $760.19)
    if mu["weighted_pct"]["k0"] >= BOOK["hurdle"] * 100:
        mu_wm = (f"The weighted mean is {p1(mu['weighted_pct']['k0'])}, but one world carries it (a spread of "
                 f"{hu(mu['world_spread_k0_pct'], 1)} points), so the stance stays no position.")
    else:
        assert mu["worlds_pct"]["ample_arrives"]["k0"] > BOOK["hurdle"] * 100 > max(
            mu["worlds_pct"][w]["k0"] for w in mu["worlds_pct"] if w != "ample_arrives")
        mu_wm = (f"The weighted mean is {p1(mu['weighted_pct']['k0'])}, below the {pc(BOOK['hurdle'])} hurdle, and only one "
                 f"world clears it (a spread of {hu(mu['world_spread_k0_pct'], 1)} points), so the stance stays no position.")
    # WP146: the plant owners' variant is read from the groups (Vistra left the first group at $148.84)
    if R["vst"]["group"] == "clears" and R["tln"]["group"] == "clears":
        variant_ = f"and the plant owners{RSQ} variant (Vistra, Talen) waits on FERC{RSQ}s order on PJM{RSQ}s backstop rules."
    else:
        assert R["tln"]["group"] == "clears" and R["vst"]["group"] == "only_if_rent_lasts"
        variant_ = (f"and Talen, what is left of the plant owners{RSQ} variant, waits on FERC{RSQ}s order on PJM{RSQ}s backstop rules. "
                    f"Vistra has left this group: at its new price a buyer earns {pc(BOOK['hurdle'])} a year only if k is "
                    f"{hu(R['vst']['k_hurdle'], 2)} or more of the capacity rent at the cap after the collar.")
    # WP150: the sentences that name the group that clears, by state (Siemens Energy in it or not)
    CL = BOOK["groups"]["clears"]["names"]
    assert set(CL) <= {"nrg", "sie", "tln", "vst"} and "nrg" in CL and "tln" in CL
    locked_ = (f"PJM{RSQ}s price collar to May 2030; Siemens Energy{RSQ}s order book" if "sie" in CL else
               f"PJM{RSQ}s price collar to May 2030")
    # the names with a deciding return on the hurdle (book_check.json, on_the_hurdle): none before; Siemens Energy at EUR 139.96
    OH = BOOK["on_the_hurdle"]
    KT_ = {"k0": "with no rent after our path", "kept": "with the rent kept"}
    if not OH:
        hurdle_t = ""
    else:
        assert len(OH) == 1
        _k1 = {"k0": "k0_pct", "kept": "kept_pct"}[OH[0][1]]
        hurdle_t = (f"One group is on the line: {R[OH[0][0]]['name']}{RSQ}s return {KT_[OH[0][1]]} is "
                    f"{_p2(N[OH[0][0]][OH[0][1]])}% ({hu(R[OH[0][0]][_k1], 1)}% at one decimal; each is rounded once from the "
                    f"unrounded return), within {hu(Decimal(str(J('supply/power_street/inputs/book_inputs.json')['near_hurdle'])) * 100, 2)} "
                    f"points of the hurdle. ")
    if "sie" in CL:
        clears_ = f"Siemens Energy only as a pair over GE Vernova, {variant_}"
    else:
        # WP150: NRG and Talen clear; Siemens Energy and Vistra sit just above their buy levels
        assert CL == ["nrg", "tln"] and R["sie"]["group"] == R["vst"]["group"] == "only_if_rent_lasts"
        assert _lvl_base_ok("tln", "k0") and 0 < R["sie"]["k_hurdle"] < R["vst"]["k_hurdle"] < 0.25
        clears_ = (f"NRG gives no position on the capacity rent, and Talen waits on FERC{RSQ}s order on PJM{RSQ}s backstop rules "
                   f"with its price {hu(R['tln']['move_pct']['k0'], 0)}% below its buy level. Siemens Energy has left this group "
                   f"at its new price, and Vistra stays outside it: a buyer earns {pc(BOOK['hurdle'])} a year only if k is "
                   f"{hu(R['sie']['k_hurdle'], 2)} or more for Siemens Energy (of the 2030 turbine rent after its order book) and "
                   f"{hu(R['vst']['k_hurdle'], 2)} or more for Vistra (of the capacity rent at the cap after the collar). Siemens "
                   f"Energy stays a pair over GE Vernova only.")
    # WP150: the conviction line. When a return is on the hurdle, the groups as they are get low conviction
    n_move = WORD[sum(1 for x in d['rows'] if not x['band_holds'])].lower()
    hb_ = BOOK['hurdle_band']['hurdles']
    if not OH:
        conv_ = (f"medium that the three groups hold at a {pc(BOOK['hurdle'])} hurdle ({n_move} of the ten change group between "
                 f"{pc(hb_[0])} and {pc(hb_[-1])}: see <a href=\"#band\">the hurdle band</a>)")
    else:
        NEAR_B = 3          # percent, as in the entry levels below
        nearl = [x["id"] for x in d["rows"] if min(abs(x["move_pct"]["k0"]), abs(x["move_pct"]["kept"])) <= NEAR_B]
        assert len(nearl) == 4
        conv_ = (f"medium on the order of the names; low that the groups hold as they are, because one return is on the hurdle "
                 f"and {WORD[len(nearl)].lower()} prices are within {NEAR_B}% of a level (see <a href=\"#levels\">the entry levels</a>), "
                 f"and {n_move} of the ten change group between {pc(hb_[0])} and {pc(hb_[-1])} (see <a href=\"#band\">the hurdle band</a>)")
    if st:
        act_ = " Refresh the old prices before acting on any row."
    elif IPI["companies"]["tln"]["price"]["kind"] == "a close, one page":
        act_ = f" Talen{RSQ}s close is from one page: confirm it before acting on its row."
    else:
        act_ = ""
    return f"""
<h3 id="book">One view across the checked names (as of {iso_long(BOOK['as_of'])})</h3>
<p>{lb('I')} <b>At today{RSQ}s prices {WORD[len(BOOK['groups']['clears']['names'])].lower()} of the ten checked names clear 10% a year with no scarcity rent after our path: {names('clears')}. Their return comes from their other businesses and from rent that is already locked ({locked_}). {names('only_if_rent_lasts')} clear 10% only if part of their rent lasts after our path. {names('does_not_clear')} miss 10% even if the rent is kept for good.</b> {hurdle_t}Each market check now gives the same measure: the return a year that a buyer earns at today{RSQ}s price on our P50 map (the discount rate at which the value equals the price), with no rent after our path (k = 0) and with the last path-year rent kept for good. One hurdle for all ten names: {pc(BOOK['hurdle'])} a year, the cost of equity that most of the checks use. It is a screen, not each company{RSQ}s cost of capital: the plant owners carry debt, and NRG is mostly retail power, which the market prices at a higher return.</p>
{keep(t)}
<p class="note aft">* The plant owners{RSQ} k is a share of the capacity rent at the cap. Our P50 keeps 0.9 of it, so {LDQ}rent kept{RDQ} for them is our P50 held. For Constellation and NRG, k is not a useful reading: their prices rest on other businesses. Micron{RSQ}s {LDQ}rent kept{RDQ} is a sale at the end of fiscal 2030 at 10{TIMES} earnings that stay at the fiscal 2030 level, about eight times its EPS at normal margins: an upper bound, not a case. {_book_stale_t(st)} Source: <code>supply/power_street/out/book_check.json</code>.</p>
<ul>
<li><b>The world view sits on the chip side</b> {lb('I')}. At k = 0 the three chip names (Nvidia, Broadcom, Micron) average {p1(side['chips']['ample_arrives'])} a year when money is ample and power arrives, and {p1(side['chips']['caps_slow'])} when money caps chips and power is slow. The seven power-side names average {hu(min(pw), 1)}{NDASH}{p1(max(pw))} in every world: the rent model gives the turbine and capacity rent the same in all four worlds, and Vertiv moves {hu(R['vrt']['world_spread_k0_pct'], 1)} points.</li>
{pairs_li}
<li><b>Micron has the most torque to the world</b> {lb('I')}: {p1(mu['k0_pct'])} a year at k = 0 on our P50, {p1(mu['worlds_pct']['ample_arrives']['k0'])} when money is ample and power arrives (the memory shortage lasts to 2030) and {p1(mu['worlds_pct']['caps_slow']['k0'])} when money caps chips and power is slow. {mu_wm}</li>
<li><b>What to do</b> {lb('I')}. No new outright long in the {WORD[len(BOOK['groups']['only_if_rent_lasts']['names']) + len(BOOK['groups']['does_not_clear']['names'])].lower()} names that miss 10% with no rent after our path: {names('only_if_rent_lasts')} need part of their rent to last, and {names('does_not_clear')} miss 10% even with it kept. The {WORD[len(BOOK['groups']['clears']['names'])].lower()} that clear do so on locked rent and other businesses: {clears_}{act_} <b>Conviction:</b> {conv_}; {'low on each pair' if na is not None else 'low on the pair'}.</li>
</ul>"""


def levels_block():
    """Entry levels for the checked names (WP78): the value per share at the 10% hurdle from each check, as a buy level (no rent
    after our path, our P50, with the world-weighted and the worst world's level) and a walk-away level (the rent kept), and the
    move from the price to each (from the display block of book_check.json, each rounded once from the raw values; the PJM
    bullet reads the levels in the reading rule of ipp_check.json)."""
    d, N = BOOK["display"], BOOK["names"]
    R = {x["id"]: x for x in d["rows"]}
    WL = {"Money caps chips, power is slow": "when money caps chips and power is slow", "power is slow": "when power is slow"}
    LINK = {"nvda": "nvda-street", "avgo": "avgo-street", "vrt": "vrt-street", "gev": "turbine-street", "sie": "turbine-street",
            "ceg": "ipp-street", "vst": "ipp-street", "tln": "ipp-street", "nrg": "ipp-street", "mu": "memory-street"}
    STAR = ("ceg", "vst", "tln", "nrg", "mu")
    GL = {"clears": "Price below the buy level", "only_if_rent_lasts": "Price between the two levels",
          "does_not_clear": "Price above the walk-away level"}
    WORD = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven", 8: "Eight", 9: "Nine"}

    def cur(i):
        return "EUR " if R[i]["currency"].startswith("EUR") else "$"

    def lv(i, k):
        return cur(i) + hu(R[i]["levels"][k], 0)

    def mv(i, k):
        return sg(R[i]["move_pct"][k], 0) + "%"

    def price(i):
        x = R[i]
        v = Decimal(str(x["price"]))
        txt = cur(i) + hu(v, 0 if v == v.to_integral_value() else 2)
        return f"{txt} ({_ts_date(x['price_date'])}{', estimate' if N[i]['price_label'] == 'E' else ''})"

    for x in d["rows"]:                     # the groups by level are the groups by return (book_check checks it)
        assert x["group"] == N[x["id"]]["level_group"], x["id"]
    rows, last = [], None
    for x in d["rows"]:
        i = x["id"]
        if x["group"] != last:
            rows.append(GL[x["group"]])
            last = x["group"]
        if x["worst_label"] == "the same in all four":
            b, m = f"{lv(i, 'k0')} (the same in all four)", mv(i, "k0")
        else:
            b = f"{lv(i, 'k0')} ({lv(i, 'weighted_k0')}; {lv(i, 'worst_k0')} {WL[x['worst_label']]})"
            m = f"{mv(i, 'k0')} ({mv(i, 'weighted_k0')}; {mv(i, 'worst_k0')})"
        rows.append([f'<a href="#{LINK[i]}">{x["name"]}</a>, {price(i)}', b, m, lv(i, "kept") + ("*" if i in STAR else ""),
                     mv(i, "kept")])
    t = table(["Name, price (date)", f"Buy level: no rent after our path, P50 (weighted; worst world) {lb('E')}",
               f"Move to the buy level {lb('E')}", f"Walk-away level: rent kept {lb('E')}", f"Move to the walk-away level {lb('E')}"],
              rows, num=(2, 3, 4), colw=["25%", "31%", "16%", "13%", "15%"])
    G = {g: [x["id"] for x in d["rows"] if x["group"] == g] for g in GL}
    nv, mu, vs, av = R["nvda"], R["mu"], R["vst"], R["avgo"]
    # WP148: Nvidia may sit between its levels ($119.22) or above its walk-away level ($141.83)
    nv_above = nv["group"] == "does_not_clear"
    assert av["group"] == "does_not_clear" and {"mu"} <= set(G["only_if_rent_lasts"]) <= {"nvda", "mu", "vst", "sie"}
    assert nv_above != ("nvda" in G["only_if_rent_lasts"])
    # WP146: the plant owner near its buy level is read from the data (Vistra at $137.04; Talen at $433.97)
    near = min((i for i in G["clears"] if i in ("vst", "tln")), key=lambda i: R[i]["move_pct"]["k0"])
    # WP148: a call is near a line when the price is within NEAR_ percent of a level (read from the stored moves)
    NEAR_ = 3
    near_buy = [i for i in G["clears"] if 0 <= R[i]["move_pct"]["k0"] <= NEAR_]
    near_walk = [i for i in G["does_not_clear"] if 0 < -R[i]["move_pct"]["kept"] <= NEAR_]
    assert near in near_buy and _lvl_base_ok(near, "k0") and _lvl_base_ok("avgo", "kept")   # WP146: 'N% below its buy level', 'N% above its walk-away level'
    # WP150: the names between their levels whose buy level is within NEAR_ percent below the price
    near_above = [i for i in G["only_if_rent_lasts"] if 0 < -R[i]["move_pct"]["k0"] <= NEAR_]
    old_near = near_buy == [near] and near_walk == ["avgo"] and not nv_above      # the state of WP146: one plant owner and Broadcom
    new_near = near_buy == ["sie", near] and near_walk == [] and nv_above         # the state of WP148: Siemens Energy and one plant owner
    # the state of WP150: Talen just below its buy level, Siemens Energy and Vistra just above theirs, Broadcom near its walk-away level
    st150 = near_buy == [near] == ["tln"] and near_walk == ["avgo"] and nv_above and near_above == ["sie", "vst"]
    assert [old_near, new_near, st150].count(True) == 1, (near_buy, near_walk, near_above, nv_above)
    near_title = "Four calls sit near a line" if st150 else "Two calls sit near a line"
    vs_between = vs["group"] == "only_if_rent_lasts"
    assert nv["levels"]["worst_k0"] < nv["levels"]["k0"] < nv["levels"]["weighted_k0"]
    # WP142: the price may sit above the weighted level too (760.19 against 691); the sentence below says where it is
    assert mu["levels"]["worst_k0"] < mu["levels"]["k0"] < mu["levels"]["weighted_k0"] and mu["levels"]["k0"] < mu["price"]
    mu_px = cur("mu") + hu(Decimal(str(mu["price"])), 2)
    mu_at = f" At {mu_px} the price is above both." if mu["price"] > mu["levels"]["weighted_k0"] else f" At {mu_px} the price is between the two."
    far = [-R[i]["move_pct"]["k0"] for i in G["does_not_clear"]]
    far_kept = [-R[i]["move_pct"]["kept"] for i in G["does_not_clear"] if i != "avgo"]
    assert min(far) > 0 and min(far_kept) > 0
    age = N[near]["price_age_days"]
    ipd = IP["display"]["companies"]
    cap_, flo_ = "325", "175"
    dmax = max(ipd[c]["rule_level_k0"][cap_] - ipd[c]["rule_level_k0"][flo_] for c in ("ceg", "vst", "tln", "nrg"))
    # WP132: the 2029/30 result ($337.83) is above the rule's $325 scale, so a level may sit above the rule's cap row
    dres = max(R[c]["levels"]["k0"] - ipd[c]["rule_level_k0"][cap_] for c in ("ceg", "vst", "tln", "nrg"))
    dres_kept = max(R[c]["levels"]["kept"] - ipd[c]["rule_level_signal"][cap_] for c in ("ceg", "vst", "tln", "nrg"))
    assert all(0 <= R[c]["levels"]["k0"] - ipd[c]["rule_level_k0"][cap_] <= 2 for c in ("ceg", "vst", "tln", "nrg"))
    assert all(0 <= R[c]["levels"]["kept"] - ipd[c]["rule_level_signal"][cap_] <= 2 for c in ("ceg", "vst", "tln", "nrg"))
    assert all(R[c]["levels"]["k0"] == ipd[c]["levels"]["k0"] for c in ("ceg", "vst", "tln", "nrg"))
    # WP146: the rule was read before the result, at the prices of that time (price.previous in the input)
    ipc = IPI["companies"]
    prev = {c: ipc[c]["price"]["previous"]["central"] for c in ("ceg", "vst", "tln", "nrg")}
    prev_d = [ipc[c]["price"]["previous"]["date"] for c in ("ceg", "vst", "tln", "nrg")]
    grp_at = lambda px, a, b: "clears" if px <= a else ("does_not_clear" if px > b else "only_if_rent_lasts")
    lvh = IP["levels_at_hurdle"]["per_share"]
    assert ipd["vst"]["rule_level_k0"][flo_] > prev["vst"]
    for c in ("ceg", "vst", "tln", "nrg"):           # "no clearing price in the rule moved a plant owner into another group"
        g0 = grp_at(prev[c], lvh[c]["k0"], lvh[c]["ours_p50"])
        for row in IP["companies"][c]["reading_rule_2029_30"].values():
            assert grp_at(prev[c], row["level_k0"], row["level_signal"]) == g0, (c, row["price"], g0)
    npx = lambda i: cur(i) + hu(Decimal(str(R[i]["price"])), 2)
    if vs_between:
        # WP146: Vistra's sentence gives the level's move from the price (the stored base); Talen's may give either base
        assert _lvl_base_ok("tln", "k0")
        moved_ = (f" The prices have moved since: Vistra{RSQ}s buy level is now {hu(-vs['move_pct']['k0'], 0)}% below its price "
                  f"({npx('vst')}), and Talen{RSQ}s price ({npx('tln')}) is {hu(R['tln']['move_pct']['k0'], 0)}% below its buy level.")
        assert R["tln"]["group"] == "clears" and vs["move_pct"]["k0"] < 0 < vs["move_pct"]["kept"]
        near_note = (f", and the price is an intraday figure of {_ts_date(R[near]['price_date'])}"
                     if "intraday" in ipc[near]["price"].get("kind", "") else f", and the price is {age} days old")
        cross_ = (f" Vistra crossed its buy level in the update of {iso_long(IPI['as_of'])[:-5]}: the buy level is "
                  f"{hu(-vs['move_pct']['k0'], 0)}% below its price, and the walk-away level is {hu(vs['move_pct']['kept'], 0)}% above it.")
        first_ = (f" Get a dated close for Talen and Vistra, and refresh Broadcom{RSQ}s price, first." if old_near else
                  " Get a dated close for Talen and Vistra first.")
        vst_zone = f"Vistra is a buy at {lv('vst', 'k0')} or less, "
        zone_title = "Nvidia and Micron have a zone, not one price; Vistra has one level"
        vst_line = (f" Vistra has the same buy level in all four worlds ({lv('vst', 'k0')}); we add no new long above it, and its "
                    f"walk-away level is {lv('vst', 'kept')}.")
    else:
        moved_, cross_, vst_zone, vst_line = "", "", "", ""
        near_note = f", and the price is {age} days old"
        first_ = " Refresh these two prices first."
        zone_title = "The two names between their levels have a zone, not one price"

    def rl(c, key, p):
        return "$" + hu(ipd[c][key][p], 0)

    nm = lambda ids: ", ".join(R[i]["name"] for i in ids[:-1]) + " and " + R[ids[-1]]["name"]
    if old_near:
        zone_lead = (f"{nm(G['only_if_rent_lasts'])} sit between their two levels: on our map {vst_zone}Nvidia "
                     f"{'at' if vs_between else 'is a buy at'} {lv('nvda', 'worst_k0')}{NDASH}{hu(nv['levels']['weighted_k0'], 0)} and "
                     f"Micron at {lv('mu', 'worst_k0')}{NDASH}{hu(mu['levels']['k0'], 0)}.")
        near_lead = (f"Two calls sit near a line: {R[near]['name']}{RSQ}s price is {hu(R[near]['move_pct']['k0'], 0)}% below its buy "
                     f"level, and Broadcom{RSQ}s is {hu(-av['move_pct']['kept'], 0)}% above its walk-away level.")
        near_li = (f"{R[near]['name']}{RSQ}s price is {hu(R[near]['move_pct']['k0'], 0)}% below its buy level{near_note}: a "
                   f"{hu(R[near]['move_pct']['k0'], 0)}% rise puts {R[near]['name']} in {LDQ}clears 10% only if the rent lasts{RDQ}. "
                   f"Broadcom{RSQ}s price is {hu(-av['move_pct']['kept'], 0)}% above its walk-away level: a "
                   f"{hu(-av['move_pct']['kept'], 0)}% fall puts Broadcom in the same group.{cross_}{first_}")
        nv_at = ""
        far_li = (f"<b>Four names are far from their levels</b> {lb('I')}. {nm(G['does_not_clear'])} need falls of "
                  f"{hu(min(far), 0)}{NDASH}{hu(max(far), 0)}% to reach their buy levels, and "
                  f"{nm([i for i in G['does_not_clear'] if i != 'avgo'])} need falls of {hu(min(far_kept), 0)}{NDASH}"
                  f"{hu(max(far_kept), 0)}% only to reach their walk-away levels.")
        assert len(G["does_not_clear"]) == 4
    elif new_near:
        # WP148: Nvidia above its walk-away level; Siemens Energy and Talen near their buy levels; Broadcom not near a line
        assert vs_between and _lvl_base_ok("sie", "k0") and _lvl_base_ok("nvda", "kept")
        sie_p = TSI["siemens_energy"]["price"]
        assert sie_p["central"] == R["sie"]["price"] and sie_p["date"] == R["sie"]["price_date"] and "close" in sie_p["kind"]
        sie_rise = (Decimal(str(sie_p["central"])) / Decimal(str(sie_p["previous"]["central"])) - 1) * 100
        assert sie_rise > 0
        zone_lead = (f"{nm(G['only_if_rent_lasts'])} sit between their two levels: on our map {vst_zone}and Micron at "
                     f"{lv('mu', 'worst_k0')}{NDASH}{hu(mu['levels']['k0'], 0)}. Nvidia has left this group: its price "
                     f"({npx('nvda')}) is {hu(-nv['move_pct']['kept'], 0)}% above its walk-away level ({lv('nvda', 'kept')}).")
        both = R["sie"]["move_pct"]["k0"] == R[near]["move_pct"]["k0"]
        near_lead = (f"Two calls sit near a line: the prices of Siemens Energy and {R[near]['name']} are each "
                     f"{hu(R[near]['move_pct']['k0'], 0)}% below their buy levels." if both else
                     f"Two calls sit near a line: Siemens Energy{RSQ}s price is {hu(R['sie']['move_pct']['k0'], 0)}% below its buy "
                     f"level, and {R[near]['name']}{RSQ}s is {hu(R[near]['move_pct']['k0'], 0)}% below its buy level.")
        near_li = (f"Siemens Energy{RSQ}s price ({npx('sie')}, the close of {_ts_date(sie_p['date'])}) is "
                   f"{hu(R['sie']['move_pct']['k0'], 0)}% below its buy level ({lv('sie', 'k0')}), after a rise of {hu(sie_rise, 0)}% "
                   f"since {_ts_date(sie_p['previous']['date'])}: a {hu(R['sie']['move_pct']['k0'], 0)}% rise puts Siemens Energy in "
                   f"{LDQ}clears 10% only if the rent lasts{RDQ}. {R[near]['name']}{RSQ}s price is "
                   f"{hu(R[near]['move_pct']['k0'], 0)}% below its buy level{near_note}: a {hu(R[near]['move_pct']['k0'], 0)}% rise "
                   f"puts {R[near]['name']} in the same group. Broadcom is no longer near a line: its price is "
                   f"{hu(-av['move_pct']['kept'], 0)}% above its walk-away level.{cross_} Nvidia crossed its walk-away level in the "
                   f"update of {iso_long(NVI['as_of'])[:-5]}: the walk-away level is {hu(-nv['move_pct']['kept'], 0)}% below its "
                   f"price.{first_}")
        nv_at = (f" At {npx('nvda')} Nvidia’s price is above this zone and above its walk-away level ({lv('nvda', 'kept')}).")
        far_all = [-R[i]["move_pct"]["kept"] for i in G["does_not_clear"]]
        assert min(far_all) > 0
        far_li = (f"<b>{WORD[len(G['does_not_clear'])]} names are far from their buy levels</b> {lb('I')}. "
                  f"{nm(G['does_not_clear'])} need falls of {hu(min(far), 0)}{NDASH}{hu(max(far), 0)}% to reach their buy levels, "
                  f"and falls of {hu(min(far_all), 0)}{NDASH}{hu(max(far_all), 0)}% only to reach their walk-away levels "
                  f"(Broadcom {hu(-av['move_pct']['kept'], 0)}%, Nvidia {hu(-nv['move_pct']['kept'], 0)}%).")
        assert min(far_all) == -av["move_pct"]["kept"]
    else:
        # WP150: Siemens Energy has crossed its buy level from below and sits between its levels; Talen is the one name just
        # below its buy level and Vistra is just above its own; Broadcom is near its walk-away level; Nvidia is above its own
        assert st150 and vs_between and all(_lvl_base_ok(i, "k0") for i in ("sie", "vst", "tln")) and _lvl_base_ok("nvda", "kept")
        sie_p, tln_p = TSI["siemens_energy"]["price"], ipc["tln"]["price"]
        assert sie_p["central"] == R["sie"]["price"] and sie_p["date"] == R["sie"]["price_date"] and "close" in sie_p["kind"]
        assert tln_p["kind"] == "a close, one page" and tln_p["date"] == R["tln"]["price_date"] == R["sie"]["price_date"]
        assert TSI["as_of"] == BOOK["as_of"]              # 'in this update': the turbine input and the book carry one date
        up = lambda i, k: hu(-R[i]["move_pct"][k], 0)       # the price is N% above the level (both bases agree, checked above)
        dn = lambda i, k: hu(R[i]["move_pct"][k], 0)        # the price is N% below the level
        mx = max(R["tln"]["move_pct"]["k0"], -R["sie"]["move_pct"]["k0"], -R["vst"]["move_pct"]["k0"], -av["move_pct"]["kept"])
        assert mx <= NEAR_
        zone_lead = (f"{nm(G['only_if_rent_lasts'])} sit between their two levels: on our map Siemens Energy is a buy at "
                     f"{lv('sie', 'k0')} or less, Vistra at {lv('vst', 'k0')} or less and Micron at "
                     f"{lv('mu', 'worst_k0')}{NDASH}{hu(mu['levels']['k0'], 0)}. Siemens Energy has joined this group: its price "
                     f"({npx('sie')}) is {up('sie', 'k0')}% above its buy level.")
        near_lead = (f"Four calls sit near a line: Talen{RSQ}s price is {dn('tln', 'k0')}% below its buy level, the prices of "
                     f"Siemens Energy and Vistra are {up('sie', 'k0')}% and {up('vst', 'k0')}% above theirs, and Broadcom{RSQ}s is "
                     f"{up('avgo', 'kept')}% above its walk-away level.")
        near_li = (f"Talen{RSQ}s price ({npx('tln')}, the close of {_ts_date(tln_p['date'])} from one page) is "
                   f"{dn('tln', 'k0')}% below its buy level ({lv('tln', 'k0')}): a rise of that size puts Talen in "
                   f"{LDQ}clears 10% only if the rent lasts{RDQ}. Siemens Energy{RSQ}s price ({npx('sie')}, the close of "
                   f"{_ts_date(sie_p['date'])}) is {up('sie', 'k0')}% above its buy level ({lv('sie', 'k0')}): it crossed the level "
                   f"in this update, and a fall of that size puts it back below the level. Vistra{RSQ}s price ({npx('vst')}) is "
                   f"{up('vst', 'k0')}% above its buy level ({lv('vst', 'k0')}): a fall of that size puts Vistra below it. "
                   f"Broadcom{RSQ}s price ({npx('avgo')}) is {up('avgo', 'kept')}% above its walk-away level ({lv('avgo', 'kept')}): "
                   f"a fall of that size puts Broadcom in {LDQ}clears 10% only if the rent lasts{RDQ}. Each of these four groups "
                   f"turns on a price move of {hu(mx, 0)}% or less: read the four names as on a line, not as on one side of it. "
                   f"Nvidia{RSQ}s price is {up('nvda', 'kept')}% above its walk-away level ({lv('nvda', 'kept')}). Talen{RSQ}s close "
                   f"is from one page: confirm it first.")
        zone_title = "Nvidia and Micron have a zone, not one price; Siemens Energy and Vistra have one level each"
        vst_line = (f" Siemens Energy and Vistra have the same buy level in all four worlds ({lv('sie', 'k0')} and "
                    f"{lv('vst', 'k0')}); we add no new long above them, and their walk-away levels are {lv('sie', 'kept')} and "
                    f"{lv('vst', 'kept')}.")
        nv_at = (f" At {npx('nvda')} Nvidia’s price is above this zone and above its walk-away level ({lv('nvda', 'kept')}).")
        far_all = [-R[i]["move_pct"]["kept"] for i in G["does_not_clear"]]
        assert min(far_all) > 0 and min(far_all) == -av["move_pct"]["kept"]
        far_li = (f"<b>{WORD[len(G['does_not_clear'])]} names are far from their buy levels</b> {lb('I')}. "
                  f"{nm(G['does_not_clear'])} need falls of {hu(min(far), 0)}{NDASH}{hu(max(far), 0)}% to reach their buy levels, "
                  f"and falls of {hu(min(far_all), 0)}{NDASH}{hu(max(far_all), 0)}% only to reach their walk-away levels "
                  f"(Broadcom {hu(-av['move_pct']['kept'], 0)}%, Nvidia {hu(-nv['move_pct']['kept'], 0)}%).")
    return f"""
<h3 id="levels">Entry levels for the checked names (as of {iso_long(BOOK['as_of'])})</h3>
<p>{lb('I')} <b>{WORD[len(G['clears'])]} of the ten names trade below their buy level, and {WORD[len(G['does_not_clear'])].lower()} trade above their walk-away level. {zone_lead} {near_lead}</b> The buy level is the most a buyer can pay and still earn {pc(BOOK['hurdle'])} a year with no scarcity rent after our path (k = 0, our P50). The walk-away level is the price above which a buyer earns less than {pc(BOOK['hurdle'])} a year even if the rent is kept for good. Each level is the value per share at {pc(BOOK['hurdle'])} a year from the name{RSQ}s own market check, so it does not depend on the price: the levels stay valid when prices move, but the moves to them do not. The levels give the same three groups as the returns above.</p>
{keep(t)}
<p class="note aft">* For the plant owners the walk-away level is our P50 held (0.9 of the capacity rent at the cap kept after the collar), and all their levels rest on the companies{RSQ} own cash-flow guides, which our map does not test. Micron{RSQ}s walk-away level is a sale at the end of fiscal 2030 at 10{TIMES} earnings that stay at the fiscal 2030 level: an upper bound, not a case. Each move is rounded once from the raw level. Source: <code>supply/power_street/out/book_check.json</code>.</p>
<ul>
<li><b>{near_title}</b> {lb('I')}. {near_li}</li>
<li><b>{zone_title}</b> {lb('I')}. Nvidia: no position above {lv('nvda', 'weighted_k0')}; scale in from {lv('nvda', 'weighted_k0')} (weighted over the four worlds) through {lv('nvda', 'k0')} (our P50) to {lv('nvda', 'worst_k0')} (money caps chips and power is slow).{nv_at} Micron: start at {lv('mu', 'k0')}, not at the weighted {lv('mu', 'weighted_k0')}, because one world carries that level ({cur('mu')}{hu(mu['levels']['worlds_k0']['ample_arrives'], 0)} a share when money is ample and power arrives); full size at {lv('mu', 'worst_k0')}.{mu_at}{vst_line}</li>
<li>{far_li} A stock can stay above its walk-away level for years when the market asks less than 10% a year; Constellation{RSQ}s nuclear contracts are the clear case. So these are not short signals on their own: the stances above stand.</li>
<li><b>PJM{RSQ}s result of 22 December leaves the plant owners{RSQ} buy levels in place</b> {lb('E')}. The auction cleared at the ${hu(R30['price'], 2)} cap, so the lock runs to May 2030. The cap is ${hu(R30['price_minus_cap_scale'], 2)} above the ${cap_} that the check carried, which adds ${hu(max(dres, dres_kept), 0)} a share or less to the levels. The buy levels are: Vistra ${hu(ipd['vst']['levels']['k0'], 0)}, Talen ${hu(ipd['tln']['levels']['k0'], 0)}, NRG ${hu(ipd['nrg']['levels']['k0'], 0)} and Constellation ${hu(ipd['ceg']['levels']['k0'], 0)}. Before the result, at the prices of {iso_span(min(prev_d), max(prev_d))[:-5]}, we measured that a clear at the ${flo_} floor would cut them by ${hu(dmax, 0)} a share or less, and that no clearing price from ${flo_} to ${cap_} moved a plant owner into another group.{moved_}</li>
<li><b>What to do</b> {lb('I')}. Use the levels as limit prices on our map, not as price targets; the stances do not change. <b>Conviction:</b> medium on the order of the names; low on each level, because each level rests on its own check{RSQ}s inputs (mostly from search text) and on one {pc(BOOK['hurdle'])} hurdle.</li>
</ul>"""


def band_block():
    """The hurdle band (WP79): the groups and entry levels of the ten checked names at hurdles of 8, 9, 10, 11 and 12% a year
    (from the display rows and the hurdle_band block of book_check.json, each number rounded once from the raw values; the
    Micron sentence reads the valuation settings of memory_street.json and the levels of street_check.json)."""
    d, HB = BOOK["display"], BOOK["hurdle_band"]
    R = {x["id"]: x for x in d["rows"]}
    LINK = {"nvda": "nvda-street", "avgo": "avgo-street", "vrt": "vrt-street", "gev": "turbine-street", "sie": "turbine-street",
            "ceg": "ipp-street", "vst": "ipp-street", "tln": "ipp-street", "nrg": "ipp-street", "mu": "memory-street"}
    WORD = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven", 8: "Eight", 9: "Nine"}
    HS = HB["hurdles"]
    HK = ["%.2f" % h for h in HS]
    assert HK == ["0.08", "0.09", "0.10", "0.11", "0.12"] and BOOK["hurdle"] == 0.10
    lo, mid, hi = HK[0], HK[2], HK[-1]
    GW = {"clears": "clears", "only_if_rent_lasts": "needs rent", "does_not_clear": "misses"}

    def p1(x):
        return hu(x, 1) + "%"

    def cur(i):
        return "EUR " if R[i]["currency"].startswith("EUR") else "$"

    def price(i):
        x = R[i]
        v = Decimal(str(x["price"]))
        txt = cur(i) + hu(v, 0 if v == v.to_integral_value() else 2)
        return f"{txt} ({_ts_date(x['price_date'])}{', estimate' if BOOK['names'][i]['price_label'] == 'E' else ''})"

    def lv(i, h, k):
        return cur(i) + hu(R[i]["band_levels"][h][k], 0)

    def lv3(i, k):
        a, b, c = (hu(R[i]["band_levels"][h][k], 0) for h in (lo, mid, hi))
        if cur(i) == "$":
            return f"${a} / ${b} / ${c}"
        return f"{cur(i)}{a} / {b} / {c}"

    def mv(i, h, k):
        return sg(R[i]["band_move_pct"][h][k], 0) + "%"

    def runs(i):
        g = [R[i]["band_groups"][h] for h in HK]
        if len(set(g)) == 1:
            return f"{GW[g[0]]} at all five"
        out, s = [], 0
        for j in range(1, len(g) + 1):
            if j == len(g) or g[j] != g[s]:
                a, b = HS[s], HS[j - 1]
                rng = pc(a) if s == j - 1 else f"{hu(Decimal(str(a)) * 100, 0)}{NDASH}{pc(b)}"
                out.append(f"{GW[g[s]]} at {rng}")
                s = j
        return "; ".join(out)

    for x in d["rows"]:                     # the group at 10% is the WP77 group; holding means one group at all five
        assert x["band_groups"][mid] == x["group"], x["id"]
        assert x["band_holds"] == (len(set(x["band_groups"].values())) == 1), x["id"]
    band = f"{hu(Decimal(str(HS[0])) * 100, 0)}{NDASH}{pc(HS[-1])}"
    hold = [x["id"] for x in d["rows"] if x["band_holds"]]
    move = [x["id"] for x in d["rows"] if not x["band_holds"]]
    hold_in = [x["id"] for x in d["rows"] if x["band_holds_inner"]]
    assert hold == ["nrg", "mu", "ceg", "vrt"] and len(move) == 6 and set(hold) <= set(hold_in) <= set(hold) | {"tln", "gev"}
    C = HB["counts"]
    cl = lambda h: [x["id"] for x in d["rows"] if x["band_groups"][h] == "clears"]
    join = [i for i in cl(lo) if i not in cl(mid)]          # WP146: read from the data (Nvidia; Vistra too at $148.84)
    # WP148: Nvidia clears at 8% at $119.22 and not at $141.83
    # WP150: Siemens Energy clears at 8% and 9% and not at 10% at EUR 139.96
    assert cl(hi) == ["nrg"] and set(cl(mid)) < set(cl(lo)) and join and set(join) <= {"nvda", "vst", "sie"}
    assert all(C[h]["clears"] == len(cl(h)) for h in HK)
    # WP150: the returns within near_hurdle of a hurdle of the band (none before; Siemens Energy and Vistra at the closes of 30 December)
    NEARH = J("supply/power_street/inputs/book_inputs.json")["near_hurdle"]
    if not HB["on_a_line"]:
        line_t = f"No return is within {hu(Decimal(str(NEARH)) * 100, 2)} points of a band hurdle."
    else:
        KT = {"k0": "with no rent after our path", "kept": "with the rent kept"}
        for i_, h_, k_ in HB["on_a_line"]:          # each listed return is within the distance, in exact decimals
            assert abs(Decimal(str(BOOK["names"][i_][k_])) - Decimal(h_)) <= Decimal(str(NEARH))
        pts = [f"{R[i_]['name']}{RSQ}s {KT[k_]} ({_p2(BOOK['names'][i_][k_])}%, against {pc(float(h_))})" for i_, h_, k_ in HB["on_a_line"]]
        nw = {1: "One return is", 2: "Two returns are", 3: "Three returns are"}[len(pts)]
        line_t = (f"{nw} within {hu(Decimal(str(NEARH)) * 100, 2)} points of a band hurdle: "
                  f"{pts[0] if len(pts) == 1 else ', '.join(pts[:-1]) + ' and ' + pts[-1]}. At {'that hurdle the group is' if len(pts) == 1 else 'those hurdles the groups are'} on the line.")
    rows = []
    for title, ids in ((f"Holds its group across {band}", hold), (f"Changes group inside {band}", move)):
        rows.append(title)
        for i in ids:
            x = R[i]
            rows.append([f'<a href="#{LINK[i]}">{x["name"]}</a>, {price(i)}', f"{p1(x['k0_pct'])} / {p1(x['kept_pct'])}",
                         runs(i), lv3(i, "k0"), lv3(i, "kept") + ("*" if i in ("ceg", "vst", "tln", "nrg", "mu") else "")])
    t = table(["Name, price (date)", f"Return a year: no rent after our path / rent kept {lb('E')}",
               f"Group at {hu(Decimal(str(HS[0])) * 100, 0)}{NDASH}{pc(HS[-1])} {lb('I')}",
               f"Buy level at {hu(Decimal(str(HS[0])) * 100, 0)} / {hu(Decimal(str(HS[2])) * 100, 0)} / {pc(HS[-1])} {lb('E')}",
               f"Walk-away level at {hu(Decimal(str(HS[0])) * 100, 0)} / {hu(Decimal(str(HS[2])) * 100, 0)} / {pc(HS[-1])} {lb('E')}"],
              rows, num=(1, 3, 4), colw=["23%", "14%", "25%", "19%", "19%"])
    # two points on the hurdle against the move from the price to the buy level at 10%
    nine = [i for i in R if i != "mu"]
    up = [R[i]["band_level_change_pct"]["k0"][0] for i in nine]
    dn = [R[i]["band_level_change_pct"]["k0"][1] for i in nine]
    small = [x["id"] for x in d["rows"] if abs(x["move_pct"]["k0"]) < min(x["band_level_change_pct"]["k0"][0],
                                                                          -x["band_level_change_pct"]["k0"][1])]
    assert {"tln", "sie", "vst"} <= set(small) <= {"tln", "sie", "vst", "nvda"}, small
    small = sorted(small, key=lambda i: abs(R[i]["move_pct"]["k0"]))
    for x in d["rows"]:                     # the shown move at 10% is the WP78 move
        assert x["band_move_pct"][mid]["k0"] == x["move_pct"]["k0"] and x["band_move_pct"][mid]["kept"] == x["move_pct"]["kept"]
    mu = R["mu"]
    mch = mu["band_level_change_pct"]
    assert mch["k0"] == [4.0, -4.0] and max(abs(v) for v in mch["kept"]) <= 6 and min(abs(v) for v in mch["kept"]) >= 5
    MSV = J("supply/dram/inputs/memory_street.json")["valuation"]
    lvl = MS["fiscal_2029_2030"]["buyer_return_at_price"]["levels_by_hurdle"]["base"][mid]["normal"]
    term = (MSV["terminal_pe"][1] * MS["fiscal_2029_2030"]["eps_at_normal_margins"]["base"]["FY2030"]
            / (1 + MSV["discount_rate"][1]) ** (MSV["years_to_fy2028_end"] + 2))
    cash = 1 - term / lvl
    assert MSV["terminal_pe"][1] == 10.0 and MSV["discount_rate"][1] == 0.10 and 0.75 <= cash <= 0.85, cash
    nv, vs, ts, se, gv, av, ce = R["nvda"], R["vst"], R["tln"], R["sie"], R["gev"], R["avgo"], R["ceg"]
    nvg = [nv["band_groups"][h] for h in HK]
    nv_old = nvg == ["clears", "only_if_rent_lasts", "only_if_rent_lasts", "does_not_clear", "does_not_clear"]      # at $119.22
    nv_new = nvg == ["only_if_rent_lasts", "only_if_rent_lasts", "does_not_clear", "does_not_clear", "does_not_clear"]  # WP148: at $141.83
    assert nv_old or nv_new, nvg
    nv_lv5 = (f"Its buy level on our P50 is {lv('nvda', '0.08', 'k0')} at 8%, {lv('nvda', '0.09', 'k0')} at 9%, "
              f"{lv('nvda', '0.10', 'k0')} at 10%, {lv('nvda', '0.11', 'k0')} at 11% and {lv('nvda', '0.12', 'k0')} at 12%.")
    nv_zone = (f"The zone of ${hu(nv['levels']['worst_k0'], 0)}{NDASH}{hu(nv['levels']['weighted_k0'], 0)} above is a zone at "
               f"{pc(BOOK['hurdle'])}.")
    if nv_old:
        assert nv["band_move_pct"]["0.09"]["k0"] == -1.0 and nv["price"] > nv["band_levels"]["0.11"]["kept"]
        nv_li = (f"<b>Nvidia is the hurdle call</b> {lb('I')}. {nv_lv5} At 9% the price (${hu(nv['price'], 2)}) is "
                 f"{hu(-nv['band_move_pct']['0.09']['k0'], 0)}% above the buy level; at 11% and above it is above even the "
                 f"walk-away level ({lv('nvda', '0.11', 'kept')} at 11%). {nv_zone}")
    else:
        # the price is above the buy level at every hurdle of the band; the walk-away level decides the group
        assert all(nv["band_move_pct"][h]["k0"] < 0 for h in HK)
        assert nv["band_move_pct"]["0.09"]["kept"] > 0 > nv["band_move_pct"][mid]["kept"]
        nv_li = (f"<b>Nvidia is a hurdle call at its walk-away level</b> {lb('I')}. {nv_lv5} The price (${hu(nv['price'], 2)}) "
                 f"is above all five: the buy level at 8% is {hu(-nv['band_move_pct']['0.08']['k0'], 0)}% below the price. The "
                 f"walk-away level decides the group. At 8% and 9% it is {lv('nvda', '0.08', 'kept')} and "
                 f"{lv('nvda', '0.09', 'kept')}, above the price (by {hu(nv['band_move_pct']['0.09']['kept'], 0)}% at 9%), so Nvidia "
                 f"clears those hurdles only if the rent lasts. At {pc(BOOK['hurdle'])} it is {lv('nvda', mid, 'kept')}, "
                 f"{hu(-nv['band_move_pct'][mid]['kept'], 0)}% below the price, and Nvidia misses even with the rent kept. {nv_zone}")
    assert vs["band_groups"][hi] == "does_not_clear" and vs["kept_pct"] < HS[-1] * 100
    assert av["band_groups"]["0.09"] == "only_if_rent_lasts" and av["band_groups"][mid] == "does_not_clear"
    assert av["band_move_pct"]["0.09"]["kept"] > 0 and gv["band_groups"][mid] == "does_not_clear"
    gv_at9 = gv["band_groups"]["0.09"] == "only_if_rent_lasts"       # at $744; at $796.57 GE Vernova needs 8% (WP148)
    assert gv_at9 != nv_new, "the two wordings below are those of the states before and after WP148"
    if gv_at9:
        assert gv["band_move_pct"]["0.09"]["kept"] > 0
        nine_li = (f"<b>At 9%, Broadcom and GE Vernova clear only if the rent lasts</b> {lb('I')}: their returns with the rent kept "
                   f"are {p1(av['kept_pct'])} and {p1(gv['kept_pct'])}. GE Vernova{RSQ}s walk-away level at 9% is "
                   f"{lv('gev', '0.09', 'kept')}, {hu(gv['band_move_pct']['0.09']['kept'], 0)}% above its price; Broadcom{RSQ}s is "
                   f"{lv('avgo', '0.09', 'kept')}, {hu(av['band_move_pct']['0.09']['kept'], 0)}% above.")
    else:
        assert gv["band_groups"][lo] == "only_if_rent_lasts" and gv["band_groups"]["0.09"] == "does_not_clear"
        assert gv["band_move_pct"]["0.09"]["kept"] < 0 < gv["band_move_pct"][lo]["kept"]
        nine_li = (f"<b>At 9%, Broadcom and Nvidia clear only if the rent lasts; GE Vernova needs 8%</b> {lb('I')}. With the rent "
                   f"kept, the returns are {p1(av['kept_pct'])} for Broadcom, {p1(nv['kept_pct'])} for Nvidia and "
                   f"{p1(gv['kept_pct'])} for GE Vernova. Broadcom{RSQ}s walk-away level at 9% is {lv('avgo', '0.09', 'kept')}, "
                   f"{hu(av['band_move_pct']['0.09']['kept'], 0)}% above its price. GE Vernova{RSQ}s walk-away level at 9% is "
                   f"{lv('gev', '0.09', 'kept')}, {hu(-gv['band_move_pct']['0.09']['kept'], 0)}% below its price; at "
                   f"{pc(HS[0])} it is {lv('gev', lo, 'kept')}, {hu(gv['band_move_pct'][lo]['kept'], 0)}% above.")
    assert ce["kept_pct"] < 8.0 and ce["band_move_pct"][lo]["kept"] < 0
    ce_just = -3 < ce["band_move_pct"][lo]["kept"]          # WP146: only just (2% at $243.23) or with room (at $275.06)
    edge = {i: min(abs(R[i][k] - h * 100) for k in ("k0_pct", "kept_pct") for h in HS) for i in ("nrg", "mu", "vrt")}
    assert min(edge.values()) >= 1.0, edge
    nm = lambda ids: ", ".join(R[i]["name"] for i in ids[:-1]) + " and " + R[ids[-1]]["name"]
    cnt = "; ".join(f"{pc(h)} {C[k]['clears']}/{C[k]['only_if_rent_lasts']}/{C[k]['does_not_clear']}" for h, k in zip(HS, HK))
    join_txt = (nm(join) + " join") if len(join) > 1 else (R[join[0]]["name"] + " joins")
    small_txt = ", ".join(f"{R[i]['name']} ({sg(R[i]['move_pct']['k0'], 0)}%)" for i in small[:-1]) + \
        f" and {R[small[-1]]['name']} ({sg(R[small[-1]]['move_pct']['k0'], 0)}%)"
    pw3 = sorted((vs, ts, se), key=lambda x: x["k0_pct"])
    assert pw3[0] is vs
    pw3_txt = (f"{pw3[0]['name']} clears only up to {p1(pw3[0]['k0_pct'])}, {pw3[1]['name']} up to {p1(pw3[1]['k0_pct'])} and "
               f"{pw3[2]['name']} up to {p1(pw3[2]['k0_pct'])}")
    hlist = ", ".join(hu(Decimal(str(h)) * 100, 0) for h in HS[:-1]) + " and " + pc(HS[-1])
    return f"""
<h3 id="band">The hurdle band: groups and levels at {hu(Decimal(str(HS[0])) * 100, 0)}{NDASH}{pc(HS[-1])} (as of {iso_long(BOOK['as_of'])})</h3>
<p>{lb('I')} <b>{WORD[len(move)]} of the ten groups change between hurdles of {pc(HS[0])} and {pc(HS[-1])} a year. {WORD[len(hold)]} hold: NRG clears, Micron clears only if the rent lasts, and Constellation and Vertiv miss even with the rent kept. {WORD[len(cl(lo))]} names clear at {pc(HS[0])} ({join_txt}); only NRG clears at {pc(HS[-1])}.</b> The groups and levels above use one {pc(BOOK['hurdle'])} hurdle. Here the same ten names are read at {hlist} a year: the range of rates that the six checks use themselves (9{NDASH}11% for Nvidia, Broadcom, Vertiv and the plant owners; 8{NDASH}10% for the turbine makers; 9{NDASH}12% for Micron). A name clears a hurdle when its return with no rent after our path is at or above it, so each return is also the highest hurdle that the name clears.</p>
{t}
<p class="note aft">{LDQ}Needs rent{RDQ}: clears the hurdle only if the rent lasts. Each level is the value per share at that hurdle from the name{RSQ}s own market check, rounded once from the raw value. * For the plant owners the walk-away level is our P50 held; Micron{RSQ}s is an upper bound. Count (clears / needs rent / misses): {cnt}. {line_t} Source: <code>supply/power_street/out/book_check.json</code>.</p>
<ul>
<li><b>For {WORD[len(small)].lower()} names the hurdle decides the call more than the price does</b> {lb('I')}. Two points on the hurdle (from {pc(BOOK['hurdle'])} to {pc(HS[0])} or {pc(HS[-1])}) move the buy level of nine names by {sg(min(up), 0)}% to {sg(max(up), 0)}% and {sg(max(dn), 0)}% to {sg(min(dn), 0)}%. For {small_txt}, the move from the price to the buy level at {pc(BOOK['hurdle'])} is smaller than either change. Micron is the exception: its buy level moves only {hu(mch['k0'][0], 0)}% each way, because its check ends in a fixed {hu(MSV['terminal_pe'][1], 0)}{TIMES} multiple on the earnings after fiscal 2030, and about four-fifths of its buy level is cash to fiscal 2030.</li>
<li>{nv_li}</li>
<li><b>The long side of the power layer is the most exposed</b> {lb('I')}. With no rent after our path, {pw3_txt}. With the rent kept, Vistra misses above {p1(vs['kept_pct'])}. NRG clears at every hurdle in the band, but on retail power, which our map does not test.</li>
<li>{nine_li} {'Constellation holds only just' if ce_just else 'Constellation holds with room'}: with the rent kept its return is {p1(ce['kept_pct'])}, so at {pc(HS[0])} its walk-away level ({lv('ceg', lo, 'kept')}) is {hu(-ce['band_move_pct'][lo]['kept'], 0)}% below its price.</li>
<li><b>What to do</b> {lb('I')}. State the hurdle first. Read the groups at {pc(BOOK['hurdle'])} as before, but treat only the {WORD[len(hold)].lower()} names that hold across {band} as firm readings. For the other {WORD[len(move)].lower()}, a group says as much about the hurdle as about the stock. The stances and the levels above do not change. <b>Conviction:</b> medium that the {WORD[len(hold)].lower()} hold{' (Constellation only just)' if ce_just else ''}; low on the other {WORD[len(move)].lower()} groups across hurdles.</li>
</ul>"""


def guide_book_block():
    """What the January capex guides do to the book (WP99): the world-weighted returns and buy levels of the three names that
    move, by guide sum, on the central reading of WP98 (from the display block of guide_book.json, each number rounded once
    from the raw values; the 'about' sums are rounded to $10B from the raw crossings). WP100: Micron's memory case moves
    inside each world at the memory model's response to the chip count (display.micron_modes)."""
    D, N, h = GB["display"], BOOK["names"], BOOK["hurdle"]
    P, X = D["points"], {n: {x["measure"]: x for x in GB["crossings"][n]} for n in GB["movers"]}
    XD = {n: {x["measure"]: x for x in D["crossings"][n]} for n in GB["movers"]}
    assert sorted(GB["still"]) == sorted(i for i in N if N[i]["side"] == "power"), "WP99 text assumes the power-side names do not move"
    ROWS = [("no_guide", "None (the book now)"), ("g1000", None), ("turn_2027", "2027 turns to chips"), ("our_modes", "our four modes"),
            ("consensus", "about the consensus"), ("turn_2028", "2028 turns to power"), ("ample_signpost", "the ample signpost"),
            ("g1300", None)]
    ORDER = ["nvda", "avgo", "mu"]
    WORD = {"nvda": "Nvidia", "avgo": "Broadcom", "mu": "Micron"}

    def rp(x):                               # a shown return: one decimal, or the extra decimals of the rounding-edge rule
        d = Decimal(str(x))
        return (f"{d:.1f}" if d == hq(d, Decimal("0.1")) else f"{d}").replace("-", MINUS) + "%"

    def gsum(pid):
        return f"{P[pid]['guide_sum_b']:,.0f}"

    def rr(a, b):                            # a range of shown returns: 8.5{NDASH}9.9%
        return rp(a)[:-1] + NDASH + rp(b)

    rng = [pid for pid, _ in ROWS[1:]]
    wk = lambda n, k: [P[pid]["names"][n]["weighted_pct"][k] for pid in rng]
    mv = lambda n: [P[pid]["names"][n]["level_move_from_price_pct"] for pid in rng]
    # the text's claims, checked against the numbers
    assert X["mu"]["weighted k0"]["direction"] == "rises above" and len(GB["crossings"]["mu"]) == 1
    assert X["nvda"]["weighted kept"]["direction"] == "rises above"
    # WP148: at $141.83 Nvidia's weighted return with no rent after our path does not reach the hurdle at any sum of the grid
    nv_k0_cross = "weighted k0" in X["nvda"]
    assert not nv_k0_cross or X["nvda"]["weighted k0"]["direction"] == "rises above"
    assert X["avgo"]["weighted kept"]["direction"] == "rises above" and "weighted k0" not in X["avgo"]
    # WP142: with no guide Micron's weighted return may sit on the hurdle (10.1% at $678.07) or below it (4.5% at $760.19)
    mu_ng, mu_cs = P["no_guide"]["names"]["mu"]["weighted_pct"]["k0"], P["consensus"]["names"]["mu"]["weighted_pct"]["k0"]
    assert h * 100 > mu_cs and mu_ng > mu_cs
    assert max(wk("nvda", "k0")) < h * 100 and max(wk("avgo", "k0")) < h * 100
    assert all(P[pid]["names"]["nvda"]["level_weighted_k0"] < N["nvda"]["price"] for pid, _ in ROWS)
    assert all(m < 0 for m in mv("avgo")) and P["g1300"]["w_ample_pct"] >= 95
    assert P["g1300"]["ratio_pct"]["ample"]["2028"] < 0 < P["consensus"]["ratio_pct"]["ample"]["2028"]
    x13 = GB["predictive"]["x1_3_world_implied_p50_b"]
    assert P["g1300"]["guide_sum_b"] < x13
    rows = []
    for pid, lab in ROWS:
        q = P[pid]
        g = lab if q["guide_sum_b"] is None else (gsum(pid) + (f": {lab}" if lab else ""))
        cells = [f"{rp(q['names'][n]['weighted_pct']['k0'])} / {rp(q['names'][n]['weighted_pct']['kept'])}<br>"
                 f"${q['names'][n]['level_weighted_k0']:,.2f}" for n in ORDER]
        rows.append([g, f"{q['w_ample_pct']:.0f}%"] + cells)
    t = table(["Sum of the four 2027 capex guides, $B", "Money-ample weight"] +
              [f"{WORD[n]} (${N[n]['price']:,.2f}, {_ts_date(N[n]['price_date'])}) {lb('E')}" for n in ORDER],
              rows, num=(1, 2, 3, 4), colw=["28%", "12%", "20%", "20%", "20%"])
    E_ = D["expected_both_channels_pct"]
    mu_x, nv_x, nv_k, av_k = X["mu"]["weighted k0"], X["nvda"].get("weighted k0"), X["nvda"]["weighted kept"], X["avgo"]["weighted kept"]
    pd = lambda n, m: XD[n][m]["p_pct"]
    po = lambda n, m: XD[n][m]["p_other_side_pct"]
    mu_map = P["no_guide"]["names"]["mu"]["p50_pct"]
    mu_lo, mu_hi = P["g1000"]["names"]["mu"]["p50_pct"], P["g1300"]["names"]["mu"]["p50_pct"]
    mk = [P[pid]["names"]["mu"]["p50_pct"]["k0"] for pid in rng]
    assert all(b >= a for a, b in zip(mk, mk[1:])), "WP100 text assumes Micron on our map rises with the guide sum"
    MM = D["micron_modes"]
    MX = {md: GB["micron_inside_worlds"]["crossings"][md]["weighted k0"] for md in ("weights_only", "within", "from_2027")}
    assert all(len(v) == 1 and v[0]["direction"] == "rises above" for v in MX.values())
    assert abs(MX["within"][0]["guide_sum_b"] - mu_x["guide_sum_b"]) < 1e-6, "the main crossing is the within-world one"
    mxd = {md: MM["crossings"][md]["weighted k0"][0] for md in MX}
    EL29 = GB["micron_inside_worlds"]["elasticities_used"]["within"]["base"]["2029"]
    if mu_ng >= h * 100:
        mu_lead = (f"With no guide, Micron{RSQ}s world-weighted return with no rent after our path is {rp(mu_ng)}, on the hurdle. "
                   f"A sum of about ${r10(mu_x['guide_sum_b'])}B or more lifts it over {pc(h)} (a {pd('mu', 'weighted k0'):g}% chance "
                   f"on our weights); at about the consensus ($1,100B) it falls to {rp(mu_cs)}.")
    else:
        mu_lead = (f"With no guide, Micron{RSQ}s world-weighted return with no rent after our path is {rp(mu_ng)}, below the "
                   f"{pc(h)} hurdle. Only a sum of about ${r10(mu_x['guide_sum_b'])}B or more lifts it over {pc(h)} "
                   f"(a {pd('mu', 'weighted k0'):g}% chance on our weights); at about the consensus ($1,100B) it is {rp(mu_cs)}.")
    # the weighted buy level against the price: above it from the crossing sum (the weighted return is 10% where they meet)
    mu_lv = lambda pid: P[pid]["names"]["mu"]["level_weighted_k0"]
    mu_lvl_txt = (f"${mu_lv('g1000'):,.2f} at $1,000B to ${mu_lv('consensus'):,.2f} at $1,100B and ${mu_lv('turn_2028'):,.2f} at "
                  f"${gsum('turn_2028')}B")
    if mu_lv("turn_2028") < N["mu"]["price"]:
        assert mu_lv("g1300") > N["mu"]["price"] and mu_x["guide_sum_b"] > P["turn_2028"]["guide_sum_b"]
        mu_lvl_txt += f" (${mu_lv('g1300'):,.2f} at $1,300B)"
    mx10 = [r10(MX[md][0]["guide_sum_b"]) for md in ("weights_only", "within", "from_2027")]
    if len(set(mx10)) == 1:
        mu_modes = (f"The crossing is at about ${mx10[0]}B in all three runs: with the weights alone "
                    f"({mxd['weights_only']['p_pct']:g}%), with each world{RSQ}s memory case moving at the memory model{RSQ}s response "
                    f"to the chip count ({mxd['within']['p_pct']:g}%), and with that response from 2027 "
                    f"({mxd['from_2027']['p_pct']:g}%; an upper bound). Before rounding the three sums are "
                    f"${MX['weights_only'][0]['guide_sum_b']:,.0f}B, ${MX['within'][0]['guide_sum_b']:,.0f}B and "
                    f"${MX['from_2027'][0]['guide_sum_b']:,.0f}B.")
    else:
        mu_modes = (f"With the weights alone, the crossing is at about ${mx10[0]}B ({mxd['weights_only']['p_pct']:g}%); with each "
                    f"world{RSQ}s memory case moving at the memory model{RSQ}s response to the chip count, it is about ${mx10[1]}B "
                    f"({mxd['within']['p_pct']:g}%), and about ${mx10[2]}B ({mxd['from_2027']['p_pct']:g}%) with that response from "
                    f"2027 (an upper bound).")
    up10 = lambda e: f"{(1.1 ** e - 1) * 100:.1f}%"
    assert EL29["dram_price"] > 0 and EL29["hbm_bits_sold"] > 0, "WP100 text assumes more chips lift the DRAM price and HBM bits"
    nv_rng = rr(min(wk('nvda', 'k0')), max(wk('nvda', 'k0')))
    if nv_k0_cross:
        nv_lead = (f"Nvidia stays at {nv_rng} for sums from $1,000B to $1,300B and clears {pc(h)} only at about "
                   f"${r10(nv_x['guide_sum_b'])}B or more ({pd('nvda', 'weighted k0'):g}%).")
    else:
        g_top = D["grid"][-1]["guide_sum_b"]
        nv_top = max(x["names"]["nvda"]["weighted_pct"]["k0"] for x in D["grid"])
        assert nv_top < h * 100 and g_top == max(x["guide_sum_b"] for x in D["grid"]) and g_top > P["g1300"]["guide_sum_b"]
        nv_lead = (f"Nvidia stays at {nv_rng} for sums from $1,000B to $1,300B and does not clear {pc(h)} at any sum up to "
                   f"${g_top:,.0f}B ({rp(nv_top)} at most).")
    if nv_k["guide_sum_b"] < P["g1000"]["guide_sum_b"]:          # the rent-kept case clears at every sum of the table (at $119.22)
        nv_kept = (f"With the rent kept, its return drops under {pc(h)} only on a sum under about ${r10(nv_k['guide_sum_b'])}B "
                   f"({po('nvda', 'weighted kept'):g}%).")
    else:                                                          # WP148: at $141.83 the rent-kept case needs a strong guide
        assert P["consensus"]["guide_sum_b"] < nv_k["guide_sum_b"] < P["g1300"]["guide_sum_b"]
        assert P["consensus"]["names"]["nvda"]["weighted_pct"]["kept"] < h * 100 < P["g1300"]["names"]["nvda"]["weighted_pct"]["kept"]
        if r10(nv_k["guide_sum_b"]) == r10(P["consensus"]["guide_sum_b"]):
            # WP150: at $136.67 the crossing sits on the consensus sum itself, so the two sums are not both shown as 'about'
            assert P["consensus"]["guide_sum_b"] == 1100.0
            nv_kept = (f"With the rent kept, its return passes {pc(h)} at about the consensus sum itself: at "
                       f"${nv_k['guide_sum_b']:,.0f}B on our grid (a {pd('nvda', 'weighted kept'):g}% chance of that sum or more); "
                       f"at $1,100B it is {rp(P['consensus']['names']['nvda']['weighted_pct']['kept'])}.")
        else:
            nv_kept = (f"With the rent kept, its return passes {pc(h)} only at a sum of about ${r10(nv_k['guide_sum_b'])}B or more "
                       f"({pd('nvda', 'weighted kept'):g}%); at about the consensus ($1,100B) it is "
                       f"{rp(P['consensus']['names']['nvda']['weighted_pct']['kept'])}.")
    # WP150: the mean over the guide sums against the book's weighted return, as shown (equal before; Micron 8.8% against 8.7%)
    BK_ = {x["id"]: x["weighted_pct"]["k0"] for x in BOOK["display"]["rows"]}
    e_diff = [n for n in ("nvda", "avgo", "mu") if rp(E_[n]["k0"]) != rp(BK_[n])]
    assert all(abs(Decimal(str(E_[n]["k0"])) - Decimal(str(BK_[n]))) <= Decimal("0.1") for n in ("nvda", "avgo", "mu"))
    e_t = lambda n: rp(E_[n]["k0"]) + (f" ({rp(BK_[n])} in the book)" if n in e_diff else "")
    e_lead = "are the book’s" if not e_diff else "are the book’s to 0.1 points"
    return f"""
<h3 id="guides-book">What the January capex guides do to the book (as of {iso_long(GB['as_of'])})</h3>
<p>{lb('E')} <b>The guide sum moves three of the ten names, and Micron most. {mu_lead} {nv_lead} Broadcom stays at {rr(min(wk('avgo', 'k0')), max(wk('avgo', 'k0')))}.</b> We read each sum of the four 2027 capex guides with the central reading of section 9: the guide moves the chips, not the power build. So it moves the weight on the money-ample worlds ({P['no_guide']['w_ample_pct']:.0f}% before the guide) and the chips inside each world, and the seven power-side names do not move. Each return is world-weighted, a year, at today{RSQ}s price, from the name{RSQ}s own market check.</p>
{t}
<p class="note aft">Each cell: the return a year with no rent after our path / with the rent kept; below it, the buy level (the world-weighted value per share at {pc(h)} with no rent after our path). Inside each world, Nvidia{RSQ}s and Broadcom{RSQ}s revenue moves with the world{RSQ}s chips after the guide (2028 held through 2030), with the margin per unit kept. Micron{RSQ}s memory case moves too, at the memory model{RSQ}s own response to the chip count (2029{NDASH}2030 prices and bits; in 2027{NDASH}2028 only the bear case{RSQ}s HBM bits); on our map it runs from {rp(mu_lo['k0'])} / {rp(mu_lo['kept'])} at $1,000B to {rp(mu_hi['k0'])} / {rp(mu_hi['kept'])} at $1,300B ({rp(mu_map['k0'])} / {rp(mu_map['kept'])} now). Source: <code>supply/power_street/out/guide_book.json</code>.</p>
<ul>
<li><b>The guide spreads the returns; it does not move their mean</b> {lb('E')}. Over the spread of guide sums that our weights expect, the mean weighted returns {e_lead}: Nvidia {e_t('nvda')}, Broadcom {e_t('avgo')} and Micron {e_t('mu')} with no rent after our path.</li>
<li><b>Micron is the name the guide decides</b> {lb('I')}. Its weighted buy level moves from {mu_lvl_txt}, against a price of ${N['mu']['price']:,.2f}. The most likely sums, near the consensus, put its weighted case under the hurdle: a {po('mu', 'weighted k0'):g}% chance of a sum under about ${r10(mu_x['guide_sum_b'])}B.</li>
<li><b>Micron{RSQ}s memory response inside each world is small next to the weights</b> {lb('E')}. {mu_modes} The response is small: in the base case, 10% more chips in 2029 lift the standard DRAM price about {up10(EL29['dram_price'])} and HBM bits about {up10(EL29['hbm_bits_sold'])}. From $1,000B to $1,300B it moves Micron{RSQ}s weighted return by {MM['max_within_move_1000_1300_pts']['k0']:.1f} points or less with no rent after our path ({MM['max_within_move_pts']['k0']:.1f} points at the low end of the grid, $800B); the makers{RSQ} case, which the money-ample world where power arrives carries, does not respond in the memory model.</li>
<li><b>Nvidia needs a lower price, not a stronger guide</b> {lb('I')}. Its weighted buy level stays under the price for every sum up to $1,300B (${P['g1300']['names']['nvda']['level_weighted_k0']:,.2f} there). A $1,300B guide makes the money-ample worlds almost certain ({P['g1300']['w_ample_pct']:.0f}%), but it is below the about ${r10(x13)}B that the 30%-more-money world needs, so the chips inside those worlds fall a little. {nv_kept}</li>
<li><b>Broadcom: the guide decides only whether the rent-kept case clears</b> {lb('I')}. Its weighted return with the rent kept passes {pc(h)} at a sum of about ${r10(av_k['guide_sum_b'])}B or more ({pd('avgo', 'weighted kept'):g}%). With no rent after our path it stays at {rr(min(wk('avgo', 'k0')), max(wk('avgo', 'k0')))}, and its buy level stays {-max(mv('avgo')):.1f}{NDASH}{-min(mv('avgo')):.1f}% under the price.</li>
<li><b>What to do</b> {lb('I')}. The stances do not change before the guides (late January to early February 2027): no position in Micron or Nvidia, and no new long in Broadcom. On a sum of about ${r10(mu_x['guide_sum_b'])}B or more, re-test a Micron long on the money-ample worlds; on our map it still needs the memory rent to last. On a sum near the consensus or below, Micron{RSQ}s weighted case is under the hurdle at today{RSQ}s price. <b>Conviction:</b> medium on the direction of each move; low on the sums, which rest on the central reading and on each check{RSQ}s inputs.</li>
</ul>"""


def _vr_px():
    """WP150: Vertiv's price as shown: whole dollars for the earlier estimate ($181), two decimals for a close ($180.58)."""
    v = Decimal(str(VR["display"]["price"]))
    return hu(v, 0 if v == v.to_integral_value() else 2)


def _vr_at_price(v):
    """WP150: the words beside the frame end-point value. 'the price' only when the shown value is the shown price ($181);
    with the close of 30 December the value ($182) is within 1% of the price ($180.58), so the text says so."""
    px = Decimal(str(VR["display"]["price"]))
    if hu(v) == hu(px) and px == px.to_integral_value():
        return "the price"
    assert abs(Decimal(str(v)) / px - 1) < Decimal("0.02"), (v, px)
    return f"about the price (${_vr_px()})"


def street_vertiv():
    """Eighth Street item on the Decision page: Vertiv, whose price pays for its own 2030 frame; our cooling-gear link
    path is worth less, from 2029 (from the display block of vrt_check.json, rounded once from the raw values)."""
    d = VR["display"]
    i, k, v, rs, r = d["irr_pct"], d["k_at_10pct"], d["value_per_share"], d["revenue_b"], d["rule_2027_sales_b"]
    co = VRI["company"]
    _vr_sales_share()
    return f"""<p>{lb('I')} <b>Vertiv: the share price pays for Vertiv{RSQ}s own 2030 frame; our cooling-gear path is worth less, from 2029.</b></p>
<ul class="pts">
<li>At ${_vr_px()} ({_ts_date(co['price']['date'])}) the price is the value of Vertiv{RSQ}s frame end point: about ${hu(d['frame_end_2030_b'], 1)}B of sales in 2030 (21% a year from 2025) at a 27% margin kept for good (k = {hu(k['frame_end'], 2)}) {lb('E')}.</li>
<li>Our cooling-gear link path (the rent model{RSQ}s P50, half a year ahead of our power path) gives ${hu(rs['lead']['2027'], 1)}B of sales in 2027 and ${hu(rs['lead']['2030'], 1)}B in 2030, with the margin falling from {hu(d['m_now_pct'], 1)}% to {hu(d['margin_pct']['lead']['2030'], 1)}% as idle power slows new orders. On it the shares are worth ${hu(v['lead']['k0'])}{NDASH}{hu(v['lead']['k1'])} and a buyer earns {hu(i['lead']['k0'], 1)}{NDASH}{hu(i['lead']['k1'], 1)}% a year {lb('E')}.</li>
<li>The gap is after 2028, not in 2027: our 2027 sales are above the frame{RSQ}s (${hu(r['frame_rate'], 1)}B). About two thirds of the gap in value is sales after 2028 and one third is margin {lb('E')}. The Street{RSQ}s average target is ${hu(d['street_avg_target'], 2)} ({d['street_n']} analysts, about 2 December) {lb('Fs')}; we have no citable Street EPS for 2027.</li>
<li>So there is no long on our path, and no short before the data turn: the near-term data favor the company {lb('I')}.</li>
<li>The test is the 2027 sales guide (February 2027): about ${hu(r['lead'], 1)}B tracks our link path, about ${hu(r['q4_run_rate_flat'], 1)}B the Q4 run rate held flat (and the frame), ${hu(r['same_year'], 1)}B or more the gear counted in the same year as the power. <a href="#vrt-street">Section 4</a> gives the check.</li>
</ul>"""


def vrt_street_block():
    """What Vertiv's share price pays for, against the rent model's cooling-gear link (WP75)."""
    d = VR["display"]
    i, k, v, ww = d["irr_pct"], d["k_at_10pct"], d["value_per_share"], d["worlds_weighted_irr_pct"]
    rs, mg, pp, pq, sm = d["revenue_b"], d["margin_pct"], d["parts_b"], d["parts_pct"], d["steady_margin_pct"]
    br, ng, n30, nr = d["bridge_per_share"], d["need_growth_pct"], d["need_2030_sales_b"], d["need_growth_by_rate_pct"]
    ep, pe, r, rq, nk = d["eps"], d["pe"], d["rule_2027_sales_b"], d["rule_q_growth_pct"], d["normal_k"]
    va, rm, gl, co = VR["valuation"], VR["rent_model"], VR["grid_lead"], VR["company"]
    ci = VRI["company"]
    q4, sh = ci["q4_2026_guide"]["sales_b"], ci["shares_m"]
    rows = []
    for pid, lab in _VR_ROWS:
        rows.append([_vr_label(pid, lab), f"{hu(rs[pid]['2027'], 1)} / {hu(rs[pid]['2028'], 1)} / {hu(rs[pid]['2030'], 1)}",
                     f"{hu(mg[pid]['2027'], 1)}% / {hu(mg[pid]['2030'], 1)}%",
                     f"{hu(i[pid]['k0'], 1)}% / {hu(i[pid]['k1'], 1)}%", hu(k[pid], 2),
                     f"${hu(v[pid]['k0'])} / ${hu(v[pid]['k1'])}"])
    t = table([f"Path {lb('E')}", "Sales 2027 / 2028 / 2030 ($B)", "Adjusted operating margin 2027 / 2030",
               f"Return at ${_vr_px()}: k = 0 / k = 1", "k the price pays for at a 10% cost of equity",
               "Value a share, k = 0 / k = 1"],
              rows, num=(1, 2, 3, 4, 5), colw=["30%", "16%", "13%", "14%", "13%", "14%"])
    ss = _vr_sales_share()
    assert va['fade_years'] == 5, va['fade_years']           # the text says "five fade years"
    lg = ((D_(VR["paths"]["lead"]["revenue_b"]["2030"]) / D_(co["sales_2026_guide_mid_b"])) ** (D_(1) / D_(4)) - 1)
    dk = max(abs(D_(x["k"]) - D_(VR["paths"]["lead"]["k_at_hurdle"])) for x in VR["shares_sensitivity"].values())
    le = chr(0x2264)
    return f"""
<h3 id="vrt-street">What the market prices for Vertiv (19 December 2026)</h3>
<p class="note pre">Conviction: low. Vertiv{RSQ}s results, guides and frame, the share price and the Street{RSQ}s targets come from search results {lb('Fs')}; the paths, values and k are ours {lb('E')}. Source: <code>supply/power_street/out/vrt_check.json</code>.</p>
<p><b>Vertiv{RSQ}s share price pays for Vertiv{RSQ}s own 2030 frame, not for our cooling-gear path. At ${_vr_px()} a buyer earns {hu(i['lead']['k0'], 1)}% a year on our path if the margin goes back to normal after 2030, and {hu(i['lead']['k1'], 1)}% if the 2030 margin is kept for good. On the frame{RSQ}s end point (about ${hu(d['frame_end_2030_b'], 1)}B of sales in 2030 at a 27% margin) the price is fair: {hu(i['frame_end']['k1'], 1)}% at k = 1.</b> We valued Vertiv on its sales by path: the rent model{RSQ}s cooling-gear link (its P50 margin, half a year ahead of our power path, WP74), Vertiv{RSQ}s own long-range frame and the two power worlds. Then we asked how much of the 2030 excess margin (the margin above a normal {pc(rm['normal'][1])}) the price keeps after 2030. k = 0 means the margin goes back to normal; k = 1 means the 2030 margin is kept for good.</p>
{keep(t)}
<p class="note aft">Calendar years. The money worlds do not change the link{RSQ}s sales, so the four worlds become two. Weighted over them, a buyer earns {hu(ww['k0'], 1)}% (k = 0) to {hu(ww['k1'], 1)}% (k = 1). Value a share is at a {pc(va['hurdle'])} cost of equity.</p>
<ul>
<li><b>Parts of the price</b> {lb('E')}. On the link path at {pc(va['hurdle'])}, the normal business (a {pc(rm['normal'][1])} margin in every year) is worth ${hu(pp['normal_business_b'])}B, {hu(pq['normal_business_b'])}% of the ${hu(d['market_value_b'])}B market value. The excess margin of 2027{NDASH}2030 adds ${hu(pp['rent_2027_2030_b'])}B ({hu(pq['rent_2027_2030_b'])}%). The other ${hu(pp['rent_after_2030_priced_b'])}B ({hu(pq['rent_after_2030_priced_b'])}%) is excess margin after 2030: on the link path{RSQ}s sales the price needs a steady margin of {hu(sm['lead'])}% after 2030, against {hu(mg['lead']['2030'], 1)}% in 2030 on our path. So the price needs more sales than our path, not only a margin that lasts.</li>
<li><b>Bridge, a share at k = 1</b> {lb('E')}. Our link path gives ${hu(br['link_path'])}. Vertiv{RSQ}s margin frame on the same sales gives ${hu(br['margin_to_frame'])}; the frame{RSQ}s end-point sales give ${hu(br['sales_to_frame_end'])}, {_vr_at_price(br['sales_to_frame_end'])}. Sales after 2028 make up about two thirds of the gap ({pc(ss)}), and the margin about one third.</li>
<li><b>Growth the price needs</b> {lb('E')}. At k = 1 and a {pc(va['hurdle'])} cost of equity, the price needs sales to grow {hu(ng['frame_margin'], 1)}% a year from 2026 at Vertiv{RSQ}s margin frame (${hu(n30['frame_margin'], 1)}B in 2030), or {hu(ng['rent_margin'], 1)}% at the rent model{RSQ}s margin path (${hu(n30['rent_margin'], 1)}B). Our link path grows {pc(lg, 1)} a year (to ${hu(rs['lead']['2030'], 1)}B). At a 9% or 11% cost of equity the frame needs {hu(nr['frame_0.09'], 1)}% or {hu(nr['frame_0.11'], 1)}%.</li>
<li><b>Earnings</b> {lb('E')}. On the link path our EPS is ${hu(ep['lead']['2027'], 2)} in 2027 and ${hu(ep['lead']['2028'], 2)} in 2028; on the frame rate ${hu(ep['frame_rate']['2027'], 2)} and ${hu(ep['frame_rate']['2028'], 2)}. At ${_vr_px()} the stock trades at {hu(pe['guide_2026'], 1)}{TIMES} the FY2026 guide{RSQ}s adjusted EPS (${hu(d['eps_2026_guide'], 2)}), {hu(pe['lead_2027'], 1)}{TIMES} our 2027 EPS and {hu(pe['lead_2028'], 1)}{TIMES} our 2028 EPS ({hu(pe['frame_rate_2027'], 1)}{TIMES} the frame{RSQ}s 2027). Our EPS falls after 2028 (${hu(ep['lead']['2030'], 2)} in 2030), while the frame{RSQ}s rises to ${hu(ep['frame_rate']['2030'], 2)}. On the 2026 guide our formula gives ${hu(d['eps_2026_formula'], 2)} against Vertiv{RSQ}s ${hu(d['eps_2026_guide'], 2)}. We have no citable Street EPS for 2027 after the Q3 raise; the Street{RSQ}s average target is ${hu(d['street_avg_target'], 2)} ({d['street_n']} analysts, about 2 December) {lb('Fs')}.</li>
<li><b>What the price pays for</b> {lb('I')}. The price is Vertiv{RSQ}s frame end point with its 27% margin kept for good (k = {hu(k['frame_end'], 2)}). On our link path the price needs {hu(k['lead'], 2)} times the 2030 excess margin kept for good, a steady margin of {hu(sm['lead'])}%: that is a question of sales, not of margin. Only the frame rate (k = {hu(k['frame_rate'], 2)}) leaves room.</li>
<li><b>What to do.</b> {lb('I')} No long: on our link path a buyer earns {hu(i['lead']['k0'], 1)}{NDASH}{hu(i['lead']['k1'], 1)}% a year ({hu(ww['k0'], 1)}{NDASH}{hu(ww['k1'], 1)}% weighted over the worlds), below the {pc(va['hurdle'])} cost of equity even if the 2030 margin lasts, and the shares are worth ${hu(v['lead']['k0'])}{NDASH}{hu(v['lead']['k1'])}. No short before the 2027 guide: our 2027 sales (${hu(rs['lead']['2027'], 1)}B) are above the frame{RSQ}s (${hu(r['frame_rate'], 1)}B), and organic orders more than doubled in Q3, so the near-term data favor the company. Our case against the price is about 2029{NDASH}2030, when idle power slows new orders; Vertiv{RSQ}s orders and backlog through 2027 are the first test of it. The shares have already fallen {hu(d['fall_from_high_pct'])}% from their high close (about ${hu(d['high_close'])} in May) {lb('Fs')}.</li>
<li><b>The test in numbers: the 2027 sales guide (with the Q4 2026 results, February 2027).</b> Vertiv guides Q4 2026 sales at ${hu(q4[0], 2)}{NDASH}{hu(q4[1], 2)}B, about {hu(d['rule_over_2026']['q4_run_rate_flat'], 1)}{TIMES} the 2026 average, and expects {ci['outlook_2027']['text']} {lb('Fs')}. From the Q4 guide{RSQ}s midpoint (${hu(co['q4_2026_guide_mid_b'], 2)}B), a 2027 sales guide of about ${hu(r['lead'], 1)}B ({hu(rq['lead'], 1)}% growth a quarter) tracks our link path; about ${hu(r['q4_run_rate_flat'], 1)}B (the Q4 run rate held flat, which is also the frame{RSQ}s 21%) is below it; ${hu(r['lead_ai_p10'], 1)}{NDASH}{hu(r['lead_ai_p90'], 1)}B is our AI-share range (45{NDASH}75%); ${hu(r['same_year'], 1)}B or more ({hu(rq['same_year'], 1)}% a quarter) says the gear tracks the power build in the same year, and we would re-run the rent model with a shorter lead {lb('E')}.</li>
<li><b>Bear and bull</b> {lb('E')}. Bear: when power is slow, sales are ${hu(rs['w_slow']['2027'], 1)}B in 2027 and ${hu(rs['w_slow']['2030'], 1)}B in 2030, and a buyer earns {hu(i['w_slow']['k0'], 1)}{NDASH}{hu(i['w_slow']['k1'], 1)}%; on the global chip build (not US power) {hu(i['global_chips']['k0'], 1)}{NDASH}{hu(i['global_chips']['k1'], 1)}%. Bull: Vertiv{RSQ}s frame rate gives {hu(i['frame_rate']['k0'], 1)}{NDASH}{hu(i['frame_rate']['k1'], 1)}%; the link counted in the same year {hu(i['same_year']['k0'], 1)}{NDASH}{hu(i['same_year']['k1'], 1)}%. More liquid-cooling content per GW, or faster growth abroad, would lift Vertiv above the link path: the link holds content per GW flat and counts US power only.</li>
<li><b>Conviction: low</b> that the price is rich against our path. Across {gl['points']} cases (cost of equity {pcr(va['cost_of_equity'][0], va['cost_of_equity'][-1])}, growth {pcr(va['growth'][0], va['growth'][-1])}, normal margin {pcr(rm['normal'][0], rm['normal'][-1])}, cash conversion {hu(va['cash_conversion'][0], 2)}{NDASH}{hu(va['cash_conversion'][-1], 2)}, price {chr(0xB1)}{pc(va['price_band'])}), k runs from {hu(d['grid_k'][0], 2)} to {hu(d['grid_k'][1], 2)} (median {hu(d['grid_k_median'], 2)}); k {le} 1 in {hu(d['grid_share_k_le_1_pct'])}% of cases and k {le} 2 in {hu(d['grid_share_k_le_2_pct'])}% {lb('E')}. The return at k = 1 runs from {hu(d['grid_irr_k1_pct'][0], 1)}% to {hu(d['grid_irr_k1_pct'][1], 1)}%: below {pc(va['hurdle'])} in every case. At a {pc(rm['normal'][0])} normal margin k is {hu(nk['0.09'], 2)}; at {pc(rm['normal'][-1])} it is {hu(nk['0.15'], 2)}. The share count ({hu(sh['value'])} million, our estimate; {hu(sh['range'][0])}{NDASH}{hu(sh['range'][1])} million) moves k by {hu(dk, 2)} at most. Conviction is low because the link{RSQ}s volume is a proxy: it holds content per GW flat and Vertiv{RSQ}s sales outside AI data centers flat. What would change it: the 2027 sales guide against ${hu(r['q4_run_rate_flat'], 1)}B, ${hu(r['lead'], 1)}B and ${hu(r['same_year'], 1)}B; organic orders in Q4 2026; and the 2027 margin guide against the frame{RSQ}s rise.</li>
</ul>
<p class="note aft">Method {lb('E')}: value = owner cash flow for 2027{NDASH}2030, then five fade years (2031{NDASH}2035) in which sales growth falls in a straight line to {pc(va['growth'][1])}, then a perpetuity that grows {pc(va['growth'][1])} a year; plus net cash (${hu(d['net_cash_b'], 2)}B at 30 September) and the cash of Q4 2026 (${hu(d['stub_cash_b'], 2)}B). Owner cash flow = sales {TIMES} adjusted operating margin {TIMES} (1 {MINUS} {pc(va['tax_rate'])} tax) {TIMES} {hu(va['cash_conversion'][1], 2)} cash conversion. On the link path, sales = the 2026 guide midpoint (${hu(d['r26_b'], 2)}B) {TIMES} (1 + AI share {TIMES} (the link{RSQ}s volume index {MINUS} 1)); the volume index comes from the rent model (the US power build, half a year ahead), and the margin is the rent model{RSQ}s P50 ({hu(d['m_now_pct'], 1)}% now, {hu(mg['lead']['2030'], 1)}% in 2030). The price, the results, the guides and the frame come from search snippets {lb('Fs')}; the share count is ours.</p>"""


# ---------------------------------------------------------------- GPU rents (WP58, 18 December 2026) ----
def gpu_rent_block():
    """GPU rents against a rented GB300's break-even, and what a fall in rents does to the money side (WP58)."""
    be, rl, op = GR["break_even_usd_per_gpu_hr_at_modes"], GR["rent_levels"], GR["opex"]
    mc, bf = GR["money_cases"], GR["backstop_floor"]
    c20, c10 = mc["cases"]["neo_minus_20"], mc["cases"]["neo_p10_path"]
    dq, do = mc["cases"]["neo_delay_q"], mc["cases"]["neo_delay_q_once"]   # WP90: neocloud deliveries a quarter late
    assert dq["2028_delta"]["p_chips_bind_pts"] == 0 and dq["2028_delta"]["chip_us_p50"] == 0 and do["2028_delta"]["chip_us_p50"] > 0, "re-read the WP90 delay sentence"
    rates = GRI["capital"]["named_rates"]
    lift = Decimal(str(op["credit_model_implied_usd_per_gpu_hr"])) - Decimal(str(op["usd_per_gpu_hr_at_modes"]))
    names = [("gb300_6yr_fixed_before", "6-year rate before the fall"), ("after_10pct_nov", f"After November{RSQ}s 10% fall"),
             ("after_20pct", "After a 20% fall"), ("after_35pct", "After a 35% fall"), ("nvidia_backstop_floor", f"Nvidia{RSQ}s backstop floor")]
    rows = [[n, hu(rl[k]["usd_per_gpu_hr"], 2), hu(rl[k]["revenue_b_per_facility_gw_yr"], 2), pc(rl[k]["p_miss_neocloud_funding"]),
             pc(rl[k]["p_miss_backstopped_funding"]), spc(rl[k]["buyer_room_5yr"]["neocloud_p50"]["room_vs_it_cost"], 0)] for k, n in names]
    t = table(["GB300 rent", "$ per GPU-hour", "Revenue, $B per facility GW-year", "Misses, neocloud money (share of draws)",
               "Misses, backstopped money (share of draws)", "Buyer’s room over our cluster price (10%, 5 years)"], rows,
              num=(1, 2, 3, 4, 5), colw=["24%", "12%", "16%", "16%", "16%", "16%"])
    sh = mc["neocloud_share_of_money_gw_p50"]
    tp = GR["token_price_room_2027_vintage"]["after_20pct"]
    return f"""
<h3 id="gpurents">GPU rents against a rented GB300{RSQ}s break-even (WP58, 18 December 2026)</h3>
<p class="note pre">Conviction: medium on the break-evens (our cluster price, EIA power prices); low on the rent level, because nobody publishes the new 6-year GB300 rate and the 20% fall rests on one report. Rents are as reported {lb('Fs')} (<a href="https://dealroom.co/news/179144-blackwell-gpu-rental-prices-fall-10-in-november-the-first-monthly-drop-a/">Dealroom, SemiAnalysis data</a>; <a href="https://dealroom.co/news/177299-nvidia-gpu-rental-rates-slide-20-as-servers-pile-up/">Dealroom, The Information</a>; <a href="https://www.silicondata.com/products/silicon-index/h100">Silicon Data</a>); break-evens, shares and cases are ours {lb('E')}. At the credit model{RSQ}s running cost the break-evens rise by ${hu(lift, 2)} an hour. Source: <code>supply/credit/out/gpu_rent_check.json</code>.</p>
<p><b>The fall in Blackwell rents fits the call and moves it little.</b> Blackwell rents fell about 10% in November and some multiyear rates 20% or more {lb('Fs')}. At our 2026 cluster price (${hu(GR['it_cost']['b_per_facility_gw_mode']['2026'], 1)}B per facility GW), a new GB300 earns its cost of capital at ${hu(be['backstopped_ddtl']['5'], 2)} an hour on backstopped debt ({pc(rates['backstopped_ddtl'], 1)}, 5 years), ${hu(be['neocloud_p50']['5'], 2)} at a neocloud{RSQ}s {pc(rates['neocloud_p50'])} and ${hu(be['coreweave_bonds_nov26']['5'], 2)} at CoreWeave{RSQ}s bond yield ({pc(rates['coreweave_bonds_nov26'], 1)}) {lb('E')}.</p>
{t}
<ul>
<li><b>Read-through to the call {lb('E')}.</b> Neoclouds are about {pc(sh['2027'])} of the money GW. Neocloud capex 20% lower adds {hu(c20['2027_delta']['p_chips_bind_pts'], 1)} points to the chance that chips bind in 2027 and {hu(c20['2028_delta']['p_chips_bind_pts'], 1)} in 2028; at its P10 path, {hu(c10['2027_delta']['p_chips_bind_pts'], 1)} and {hu(c10['2028_delta']['p_chips_bind_pts'], 1)} points (base model).</li>
<li><b>Nvidia{RSQ}s customer checks (WP90) {lb('F')}.</b> Nvidia now asks AI clouds to check their customers and the companies that buy compute through them, keep the records and report possible breaches of the US remote-access rule of 19 November 2026; two people told CNBC that neoclouds expect slower deliveries (<a href="https://www.tomshardware.com/tech-industry/artificial-intelligence/nvidias-new-rules-force-ai-clouds-to-track-who-really-rents-their-ai-gpus-move-targets-chinese-remote-access-risks-shipment-delays">Tom{RSQ}s Hardware, 19 December 2026</a>). If every neocloud delivery slips a quarter, 2027 US chips fall {hu(-dq['2027_delta']['chip_us_p50'], 1)} GW at P50 and the 2027 chance that chips bind rises {hu(dq['2027_delta']['p_chips_bind_pts'], 1)} points; 2028 does not move {lb('E')}. A one-time slip gives 2028 {hu(do['2028_delta']['chip_us_p50'], 1)} GW back.</li>
<li><b>The 2027 vintage is not at risk from the GB300 rent {lb('E')}.</b> Rubin makes {hu(GR['rubin_over_gb300_tokens_per_mw'], 1)}{TIMES} the tokens per MW of a GB300 (chain), so a 2027 cluster clears 10% money unless the price per token falls more than {pc(tp['max_token_price_fall_10pct'])} from today{RSQ}s GB300 rate at ${hu(rl['after_20pct']['usd_per_gpu_hr'], 2)}.</li>
<li><b>Nvidia{RSQ}s floor covers the lender, not the owner {lb('E')}.</b> At ${hu(bf['usd_per_gpu_hr'], 2)} an hour the debt service cover is {hu(bf['debt_service_cover_5yr'], 2)}{TIMES} on a {pc(bf['loan_share'])} loan at {pc(rates['backstopped_ddtl'], 1)} over 5 years.</li>
<li><b>Reading rule {lb('I')}.</b> Rents should keep easing in 2027 as idle chips get power. Multiyear GB300 rents below about ${hu(be['neocloud_p50']['5'], 2)} for two quarters keep money as the cap; rents back above ${hu(rl['gb300_6yr_fixed_before']['usd_per_gpu_hr'], 2)} in 2027 mean power is late or tokens are scarce.</li>
</ul>"""


# ---------------------------------------------------------------- cloud backlog (WP59, 18 December 2026) ----
def backlog_block():
    """The five cloud sellers' contracted backlog against the capacity our money builds for them (WP59)."""
    S, F, cz = BK["sellers"], BK["five_sellers"], BK["cases"]["cases"]
    day = {"2026-09-30": "30 Sep", "2026-11-30": "30 Nov"}
    def bk(x):
        return hu(x, 1 if float(x) % 1 else 0)
    rows = [[n, f"{bk(s['backlog_b'])} ({day[s['as_of']]})", f"{sg(s['change_12m_b'], 0)} / {sg(s['change_q_b'], 0)}",
             hue(s["ai_backlog_b_p10_p50_p90"][1]), hu(s["gw_sold_p10_p50_p90"][1], 1), hu(s["contracted_build_gw_p50"]["2028"], 1),
             f"{hu(s['gw_booked_per_yr_12m_pace_p10_p50_p90'][1], 1)} / {hu(s['gw_booked_per_yr_latest_q_pace_p10_p50_p90'][1], 1)}",
             hu(s["k_flow_2028_latest_q_pace_p50"], 2) + TIMES] for n, s in S.items()]
    rows.append([("<b>Five sellers</b>", ""), f"<b>{hue(F['backlog_b'])}</b>", f"<b>{sg(F['change_12m_b'], 0)} / {sg(F['change_latest_q_b'], 0)}</b>",
                 f"<b>{hue(F['ai_backlog_b_p10_p50_p90'][1])}</b>", f"<b>{hu(F['gw_sold_p10_p50_p90'][1], 1)}</b>",
                 f"<b>{hu(F['contracted_build_gw_p10_p50_p90']['2028'][1], 1)}</b>",
                 f"<b>{hu(F['gw_booked_per_yr_12m_pace_p10_p50_p90'][1], 1)} / {hu(F['gw_booked_per_yr_latest_q_pace_p10_p50_p90'][1], 1)}</b>",
                 f"<b>{hu(F['k_flow_2028_latest_q_pace_p10_p50_p90'][1], 2)}{TIMES}</b>"])
    t = table(["Seller", "Backlog, $B (as of 2026)", "Change, $B: 12 months / latest quarter", "AI part, $B (P50)", "GW sold on full contracts",
               "Contracted build 2028, GW", "GW booked a year: 12-month pace / latest quarter", "Latest-quarter bookings over the 2028 build"],
              rows, num=(1, 2, 3, 4, 5, 6, 7), colw=["13%", "12%", "13%", "9%", "11%", "11%", "16%", "15%"])
    nv, cu = F["contract_value_5yr_b_per_gw_nvidia_custom_p50"]
    nd = F["signpost_net_adds_needed_per_q_b_p10_p50_p90"]
    ml = CHN["step8_tokens"]["money_link"]
    ms = S["Microsoft"]
    return f"""
<h3 id="backlog">Contracted cloud backlog against our 2027{NDASH}2028 money (WP59, 18 December 2026)</h3>
<p class="note pre">Conviction: medium-low. The backlogs are reported {lb('Fs')} (<a href="https://www.zacks.com/stock/news/3018768/microsoft-q1-earnings-beat-estimates-as-cloud-accelerates">Zacks, Microsoft</a>; <a href="https://www.zacks.com/stock/news/3037305/does-alphabet-s-561b-cloud-backlog-give-the-stock-revenue-visibility">Zacks, Alphabet</a>; <a href="https://geekwire.com/2026/aws-growth-hits-39-its-fastest-in-nearly-five-years-as-amazon-misses-on-earnings/">GeekWire, AWS</a>; <a href="https://cryptobriefing.com/oracle-backlog-revenue-conversion-12-months/">Crypto Briefing, Oracle</a>; <a href="https://fourweekmba.com/ai-coreweave-tops-its-q3-guide-backlog-jumps-27-to-132-5b/">FourWeekMBA, CoreWeave</a>). The AI shares, the contracted share of each seller{RSQ}s build and the contract value per GW are ours {lb('E')}; each moves the GW figures by about 15{NDASH}25%. The test covers {pc(F['contracted_share_of_money_gw_p50']['2028'])} of the 2028 money GW. Source: <code>supply/money/out/backlog_check.json</code>.</p>
<p><b>The cloud backlog supports our 2027{NDASH}2028 money for the five cloud sellers; it shows no shortfall.</b> Microsoft, Alphabet, Amazon, Oracle and CoreWeave held ${hue(F['backlog_b'])}B of contracted backlog at their latest quarter, about {pc(F['ai_share_p50'])} of it AI {lb('E')}. Our contract values come from our own cluster costs and a markup set on the Oracle{NDASH}OpenAI contract ($300B for about 4.5 GW over about five years {lb('Fs')}): ${hu(nv)}B per GW for 5 years of Nvidia capacity and ${hu(cu)}B for custom chips {lb('E')}.</p>
{t}
<ul>
<li><b>2026{NDASH}2027 is sold {lb('E')}.</b> The AI backlog pays for {hu(F['gw_sold_p10_p50_p90'][1], 1)} GW ({hu(F['gw_sold_p10_p50_p90'][0], 1)}{NDASH}{hu(F['gw_sold_p10_p50_p90'][2], 1)}) on full contracts: {hu(F['cover_of_2026_2027_build_p10_p50_p90'][1], 2)}{TIMES} what our money builds for these sellers under contract in 2026{NDASH}2027. So {hu(F['sold_beyond_2026_2027_build_gw_p10_p50_p90'][1], 1)} GW is already sold into 2028, most of it at Oracle.</li>
<li><b>2028 rests on new bookings {lb('E')}.</b> Net adds fell to ${hu(F['change_latest_q_b'])}B in the latest quarter from ${hu(F['change_per_q_avg_12m_b'])}B a quarter over the year. Bookings sold {hu(F['gw_booked_per_yr_12m_pace_p10_p50_p90'][1], 1)} GW a year over 12 months and {hu(F['gw_booked_per_yr_latest_q_pace_p10_p50_p90'][1], 1)} GW a year in the latest quarter, against a 2028 contracted build of {hu(F['contracted_build_gw_p10_p50_p90']['2028'][1], 1)} GW. At the latest pace the 2028 chance that chips bind moves {sg(cz['q3_pace_p50']['2028_delta']['p_chips_bind_pts'], 1)} points ({sg(cz['q3_pace_p10']['2028_delta']['p_chips_bind_pts'], 1)} at its P10); back at the 12-month pace, {sg(cz['pace_12m_p50']['2028_delta']['p_chips_bind_pts'], 1)} points, with {sg(cz['pace_12m_p50']['2028_delta']['chip_us_p50'], 1)} GW of US chips (base model). The risk this test shows is on the money-ample side.</li>
<li><b>Microsoft is the weak seller.</b> Its commercial RPO was flat at ${hu(ms['backlog_b'])}B in the latest quarter, and all of its June-quarter growth came from customers outside frontier model companies {lb('Fs')}. It books about {hu(ms['gw_booked_per_yr_latest_q_pace_p10_p50_p90'][1], 1)} GW a year against a {hu(ms['contracted_build_gw_p50']['2028'], 1)} GW contracted 2028 build {lb('E')}.</li>
<li><b>Reading rule {lb('I')}.</b> Net adds of about ${hu(nd[1])}B a quarter across the five (${hu(nd[0])}{NDASH}{hu(nd[2])}B) keep bookings level with the 2028 build. The latest quarter added ${hu(F['change_latest_q_b'])}B (Oracle {MINUS}$26B net, with $42B of new contracts). Two more quarters below ${hu(nd[0])}B support money short of the 2028 build (our base: money caps chips). Two quarters near ${hu(F['change_per_q_avg_12m_b'])}B support the money-ample side. 2028 changes to power only at a money-ample weight of {pc(ml['by_year']['2028']['money_ample_weight_for_one_half'])} ({pc(ml['weights']['money_ample'])} now).</li>
<li><b>Limits {lb('E')}.</b> Counted as negative bookings, Oracle{RSQ}s contract removals cut the latest pace to {hu(F['gw_booked_per_yr_latest_q_pace_oracle_net_of_removals_p10_p50_p90'][1], 1)} GW a year. Microsoft{RSQ}s GW leave out about {hu(ms['resold_neocloud_gw_p50'], 1)} GW it rents from neoclouds, which those neoclouds build. A seller that books more than its build may sell more of the same capacity rather than build more, so the money-ample case is an upper bound.</li>
</ul>"""


# ---------------------------------------------------------------- lab payer check (WP60, 19 December 2026) ----
def lab_payer_block():
    """OpenAI's and Anthropic's compute bills on our money view against what their own plans can pay (WP60)."""
    LB, BL, cz = LP["labs"], LP["both_labs"], LP["cases"]["cases"]
    ck, base = LP["checks"], LP["cases"]["base"]
    p50, nm = cz["p50"], cz["new_money"]
    oa, an = LB["OpenAI"], LB["Anthropic"]
    rows = []
    for nme, d in (("OpenAI", oa), ("Anthropic", an)):
        for y in ("2026", "2027", "2028"):
            cov = d["coverage_scaled_p10_p50_p90"].get(y)
            need = d["revenue_needed_b_p10_p50_p90"].get(y)
            rows.append([nme if y == "2026" else "", y, hu(d["purchases_gw_p10_p50_p90"][y][1], 1), hu(d["live_gw_p10_p50_p90"][y][1], 1),
                         hu(d["bill_b_p10_p50_p90"][y][1]), hu(d["can_pay_b_p10_p50_p90"][y][1]),
                         f"{hu(cov[1], 2)} ({hu(cov[0], 2)}{NDASH}{hu(cov[2], 2)})" if cov else "1 (scaled)",
                         f"{hu(need[1])} ({hu(d['revenue_plan_b_mode'][y])})" if need else NDASH])
    for y in ("2027", "2028"):
        cov = BL["coverage_scaled_p10_p50_p90"][y]
        rows.append([("<b>Both labs</b>", "") if y == "2027" else "", f"<b>{y}</b>", f"<b>{hu(BL['purchases_gw_p10_p50_p90'][y][1], 1)}</b>", NDASH,
                     f"<b>{hu(BL['bill_b_p10_p50_p90'][y][1])}</b>", f"<b>{hu(BL['can_pay_b_p10_p50_p90'][y][1])}</b>",
                     f"<b>{hu(cov[1], 2)} ({hu(cov[0], 2)}{NDASH}{hu(cov[2], 2)})</b>", NDASH])
    t = table(["Lab", "Year", "Chips bought for it, GW", "Live, GW (average)", "Compute bill, $B", "Plans can pay, $B",
               "Coverage, scaled to 2026", "Revenue needed, $B (plan)"],
              rows, num=(2, 3, 4, 5, 6, 7), colw=["11%", "7%", "12%", "11%", "12%", "12%", "19%", "16%"])
    ls = ck["lab_share_of_money_gw_p50"]
    m = BL["money_gw_p50_all_buyers"]
    lk = BL["money_cut_gw_p10_p50_p90"]
    return f"""
<h3 id="labpayer">Who pays in the end: the labs{RSQ} compute bills against their plans (WP60, {AS_OF})</h3>
<p class="note pre">Conviction: low-medium. The labs{RSQ} plans are reported second hand and change often {lb('Fs')} (<a href="https://thenextweb.com/news/openai-cash-burn-45-billion-2026-the-information">The Next Web, OpenAI{RSQ}s 2026 burn and 2027 plan</a>; <a href="https://www.tomshardware.com/tech-industry/artificial-intelligence/openai-projections-point-to-a-massive-usd278-billion-cash-burn-through-2030-that-exceeds-the-national-budgets-of-indonesia-and-norway-usd856-billion-compute-tab-outpaces-tenfold-revenue-surge">Tom{RSQ}s Hardware, the FT{RSQ}s 2026{NDASH}2030 figures</a>; <a href="https://techcrunch.com/2026/11/03/anthropic-is-still-grappling-with-the-economics-of-compute/">TechCrunch, Anthropic{RSQ}s Q3 compute</a>; <a href="https://fourweekmba.com/ai-anthropics-895b-compute-commitments-69-8b-due-in-a-year/">FourWeekMBA, Anthropic{RSQ}s commitments</a>; <a href="https://stocktwits.com/news-articles/markets/equity/anthropic-reportedly-projects-up-to-200-b-in-2028-revenue-as-ipo-draws-near/cZo6sAZRJKn">Stocktwits (Reuters), Anthropic{RSQ}s 2028 projection</a>). The shares of each buyer{RSQ}s chips that serve each lab (WS18), the rents, the timing and the 2026 scaling are ours {lb('E')}. Source: <code>supply/money/out/lab_payer_check.json</code>.</p>
<p><b>The two labs{RSQ} own plans pay for most of our 2027 lab build but for only about three quarters of our 2028 lab build.</b> {pc(ls['2027'])[:-1]}{NDASH}{pc(ls['2028'])} of the chips our money buys in 2027{NDASH}2028 serve OpenAI or Anthropic {lb('E')}. On our money view their compute bills grow {hu(oa['bill_growth_2026_2028_p50'], 1)}{TIMES} (OpenAI) and {hu(an['bill_growth_2026_2028_p50'], 1)}{TIMES} (Anthropic) from 2026 to 2028; their plans grow spend (revenue plus cash burn) {hu(oa['spend_growth_2026_2028_p50'], 1)}{TIMES} and {hu(an['spend_growth_2026_2028_p50'], 1)}{TIMES} {lb('E')}. Coverage is what the plans can pay over the bill, scaled per draw so that each lab{RSQ}s 2026 bill is paid.</p>
{t}
<ul>
<li><b>OpenAI is short in both years {lb('E')}.</b> Our view needs about ${hu(oa['revenue_needed_b_p10_p50_p90']['2027'][1])}B of 2027 revenue at its planned ${hu(oa['burn_plan_b_mode']['2027'])}B burn (plan about ${hu(oa['revenue_plan_b_mode']['2027'])}B {lb('Fs')}), or a burn of about ${hu(oa['burn_needed_b_p10_p50_p90']['2027'][1])}B. Its 2026 burn already ran 80% above plan {lb('Fs')}.</li>
<li><b>Anthropic pays for 2027 but not for 2028 {lb('E')}.</b> Its plan takes burn to about zero in 2028 while its own TPU purchases rise by more than half. It needs about ${hu(an['revenue_needed_b_p10_p50_p90']['2028'][1])}B of 2028 revenue (its projection: $190{NDASH}200B {lb('Fs')}) or a burn of about ${hu(an['burn_needed_b_p10_p50_p90']['2028'][1])}B.</li>
<li><b>Read-through to the call {lb('E')}.</b> If the hosts cut purchases for the capacity the labs cannot pay for, our money falls {hu(lk['2027'][1], 1)} GW in 2027 ({pc(lk['2027'][1] / m['2027'])}) and {hu(lk['2028'][1], 1)} GW in 2028 ({pc(lk['2028'][1] / m['2028'])}; {hu(lk['2028'][0], 1)}{NDASH}{hu(lk['2028'][2], 1)} GW). The base chance that chips bind rises {hu(p50['2027_delta']['p_chips_bind_pts'], 1)} points in 2027 ({pc(base['2027']['p_chips_bind'])} to {pc(p50['2027']['p_chips_bind'])}) and {hu(p50['2028_delta']['p_chips_bind_pts'], 1)} points in 2028 ({pc(base['2028']['p_chips_bind'])} to {pc(p50['2028']['p_chips_bind'])}). With new money (burn at the top of its range) the 2028 cut is still {hu(nm['cut_gw']['2028'], 1)} GW. This supports money capping chips, our base; it flips no year.</li>
<li><b>Checks {lb('E')}.</b> Anthropic{RSQ}s amended S-1 lists $69.8B of commitments due in the 12 months to September 2027 {lb('Fs')}: {pc(ck['anthropic_commitments_12m_over_our_bill_p50'])} of our bill for that period; short-term compute ($5.0B of its $10B Q3 compute bill {lb('Fs')}) fits the rest. OpenAI{RSQ}s 2026{NDASH}2028 bill on our view (${hu(ck['openai_bill_2026_2028_b_p10_p50_p90'][1])}B) is {pc(ck['openai_bill_2026_2028_share_of_ft_five_years_p50'])} of the FT{RSQ}s $856B of compute and infrastructure for 2026{NDASH}2030 {lb('Fs')}.</li>
<li><b>Reading rule {lb('I')}.</b> Watch OpenAI{RSQ}s IPO (targeted for the first half of 2027) and Anthropic{RSQ}s first annual report (by about the end of March 2027). OpenAI revenue toward ${hu(oa['revenue_needed_b_p10_p50_p90']['2027'][1])}B in 2027, or Anthropic 2028 guidance near ${hu(an['revenue_needed_b_p10_p50_p90']['2028'][1])}B, pays for our lab build and supports the money-ample side; burns held near plan support the cut. Each 10 points off the money-ample weight adds {hu(LP['wp57_link_2028']['pts_per_10pts_off_ample_weight'], 1)} points to the reconciled 2028 chance that chips are the limit (WP57); we keep 45%.</li>
<li><b>Limits {lb('E')}.</b> The 2026 scaling assumes that 2026{RSQ}s ratio of spend to our bill holds; without it the 2028 cut is {hu(cz['raw_p50']['cut_gw']['2028'], 1)} GW. Capacity live before 2026 stays in the 2028 bill (${hu(ck['pre_2026_capacity_bill_2028_b_p50'])}B). A host may carry unpaid capacity idle or re-let it instead of cutting purchases.</li>
</ul>"""


# ---------------------------------------------------------------- funding check (WP61, 19 December 2026) ----
# ---------------------------------------------------------------- money against power (WP62) ----
LADDER_POWER = [("standby_full", "Full generator cover (tail case)", "WP34", "alone", ("2027",)),
                ("rystad", "Rystad: moratoriums into 2028", "WP34", "alone", ()),
                ("no_new_texas_power_pro_rata", "No new Texas power in 2028", "WP12", "alone", ()),
                ("standby_half", "Generator cover at half of load", "WP34", "alone", ()),
                ("pjm_hold", "PJM states hold 2028 hookups", "WP35", "alone", ()),
                ("sa", "SemiAnalysis moratorium count in 2027", "WP34", "alone", ()),
                ("nova_hold", "Northern Virginia holds hookups, 2027" + NDASH + "28", "WP42", "alone", ()),
                ("ercot_pause_to_end_2028", "ERCOT pauses new load to end-2028", "WP12", "alone", ()),
                ("jupiter", "Jupiter slips a year", "WP34", "alone", ()),
                ("bear_2028", "Rystad + Jupiter + half cover", "WP34", "together", ("2028",)),
                ("pjm_hold_likely", "PJM hold + Jupiter + half cover", "WP35", "together", ()),
                ("bear_2027", "SemiAnalysis count + Jupiter + half cover", "WP34", "together", ()),
                ("holds_2028", "PJM hold + ERCOT pause, 2028", "WP35", "together", ())]
LADDER_MONEY = [("fcf_zero_2027_2028", "Big four: free cash flow at zero from 2027", "alone", ()),
                ("labs_p90", "Labs fall further short (P90)", "alone", ()),
                ("labs_p50", "Labs pay only what their plans allow", "alone", ()),
                ("fcf_zero_2028", "Big four: free cash flow at zero in 2028", "alone", ()),
                ("neo_p10", "Neocloud capex at its P10", "alone", ()),
                ("closed", "Bond and stock markets shut", "alone", ()),
                ("oracle_plan", "Oracle builds at its guided pace", "alone", ()),
                ("bookings_p10", "Cloud bookings at the low pace (2028)", "alone", ()),
                ("bookings_12m", "Bookings back at the 12-month pace (upside)", "alone", ()),
                ("disappoint_2027", "Weak case + free cash flow at zero from 2027", "together", ("2027", "2028")),
                ("disappoint_2028", "Weak case + free cash flow at zero in 2028", "together", ()),
                ("weak_no_choice", "Weak case: labs + Oracle + neoclouds", "together", ())]
LAG_NOTE = {"pjm_hold": "a 2028 cut; the 2027 move comes through the install lag",
            "holds_2028": "a 2028 cut; the 2027 move comes through the install lag",
            "sa": "a 2027 cut; the 2028 move comes through the install lag"}


def _mlad_ranges():
    """Point ranges of the named shocks that cut each year (power: how far down; money: how far up), as in money_ladder.py."""
    b = {y: MLD["base"][y]["reconciled"] for y in ("2027", "2028")}
    out = {"power": {}, "money": {}, "combos": {}}
    for y in ("2027", "2028"):
        pw = [(b[y] - c["reconciled"][y]) * 100 for c in MLD["power_ladder"]["cases"] if c["cut_gw"].get(y, 0) > 0]
        mn = [(c[y]["reconciled"] - b[y]) * 100 for c in MLD["singles"].values() if c["side"] == "down" and c["cut_gw"][y] > 0]
        out["power"][y] = (min(pw), max(pw))
        out["money"][y] = (min(mn), max(mn))
        out["combos"][y] = max((c[y]["reconciled"] - b[y]) * 100 for c in MLD["combos"].values())
    return out


def _ladder_rows():
    P = {c["id"]: c for c in MLD["power_ladder"]["cases"]}
    S, C = MLD["singles"], MLD["combos"]
    rows = []
    for pid, nm, ts, kind, lab in LADDER_POWER:
        c = P[pid]
        rows.append(dict(side="power", kind=kind, name=nm, test=ts, v={y: c["reconciled"].get(y) for y in ("2027", "2028")},
                         lab=lab, note=LAG_NOTE.get(pid)))
    for mid, nm, kind, lab in LADDER_MONEY:
        c = (C if kind == "together" else S)[mid]
        rows.append(dict(side="money", kind=kind, name=nm, test="WP62" if kind == "together" else c["test"],
                         v={y: (c[y]["reconciled"] if c["cut_gw"][y] != 0 else None) for y in ("2027", "2028")}, lab=lab, note=None))
    return rows


def chart_ladder():
    """Each named shock's reconciled chance that chips are the limit, 2027 and 2028: power shocks grey, money shocks blue (WP62)."""
    rows = _ladder_rows()
    b = {y: MLD["base"][y]["reconciled"] for y in ("2027", "2028")}
    W, rh, y0, pw, dmax = 880, 18, 84, 236, 0.75
    X0 = {"2027": 330, "2028": 626}

    def px(y, v):
        return X0[y] + v / dmax * pw
    ys, yy, prev = [], y0, None
    for r in rows:
        if prev is not None and r["side"] != prev["side"]:
            yy += 36
        elif prev is not None and r["kind"] != prev["kind"]:
            yy += 8
        ys.append(yy)
        yy += rh
        prev = r
    yend = ys[-1] + 12
    H = yend + 26
    col = {"power": ("f-grey", "#b7bcc4"), "money": ("f-blue", "var(--s-blue)")}
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Reconciled chance that chips are the limit in 2027 and 2028 '
         f'for each named power and money shock. The text around the chart gives the ranges.">']
    mfirst = ys[[r["side"] for r in rows].index("money")]
    for side, yh, txt in (("power", y0 - 22, f"Power shocks (WP12, WP34{NDASH}WP42)"), ("money", mfirst - 22, f"Money shocks (WP58{NDASH}WP62)")):
        o.append(f'<circle class="{col[side][0]}" cx="16" cy="{yh - 4}" r="4.5"/>')
        o.append(f'<text class="xl" x="27" y="{yh}">{txt}</text>')
    for y in ("2027", "2028"):
        x0 = X0[y]
        o.append(f'<text class="xl" x="{x0}" y="18">{y}</text>')
        for t in (0.25, 0.75):
            o.append(f'<line class="grid" x1="{px(y, t):.1f}" x2="{px(y, t):.1f}" y1="{y0 - 34}" y2="{yend}"/>')
        for t in (0, 0.25, 0.5, 0.75):
            o.append(f'<text class="tick" x="{px(y, t):.1f}" y="{yend + 18}" text-anchor="middle">{pc(t)}</text>')
        xh, xb = px(y, 0.5), px(y, b[y])
        o.append(f'<line class="ref" x1="{xh:.1f}" x2="{xh:.1f}" y1="{y0 - 40}" y2="{yend}"/>')
        o.append(f'<line style="stroke:var(--ink2);stroke-width:1.5" x1="{xb:.1f}" x2="{xb:.1f}" y1="{y0 - 40}" y2="{yend}"/>')
        lo = b[y] < 0.5
        o.append(f'<text class="xs" x="{xb + (-5 if lo else 5):.1f}" y="{y0 - 46}" text-anchor="{"end" if lo else "start"}">base {pc(b[y])}</text>')
        o.append(f'<text class="xs" x="{xh + (5 if lo else -5):.1f}" y="{y0 - 46}" text-anchor="{"start" if lo else "end"}">50%</text>')
    for r, yv in zip(rows, ys):
        o.append(f'<text class="dl" x="12" y="{yv + 4}">{E(r["name"])}</text>')
        for y in ("2027", "2028"):
            v = r["v"][y]
            if v is None:
                continue
            xb, xv = px(y, b[y]), px(y, v)
            d = _q((v - b[y]) * 100, 0)
            tip = "|".join([f"{r['name']} ({r['test']}), {y}",
                            f"{pc(v)} {DOT} chance that chips are the limit, reconciled (base {pc(b[y])}; {sg(d, 0) if d else '0'} points)"]
                           + ([r["note"][0].upper() + r["note"][1:]] if r["note"] else []))
            o.append('<g class="q">')
            o.append(f'<line style="stroke:{col[r["side"]][1]};stroke-width:2" x1="{xb:.1f}" x2="{xv:.1f}" y1="{yv}" y2="{yv}"/>')
            o.append(f'<circle class="{col[r["side"]][0]} dot" cx="{xv:.1f}" cy="{yv}" r="5"/>')
            if y in r["lab"]:
                left = v < b[y]
                o.append(f'<text class="cap" x="{xv + (-9 if left else 9):.1f}" y="{yv + 4}" text-anchor="{"end" if left else "start"}">{pc(v)}</text>')
            o.append(hit(X0[y] - 8, yv - rh / 2, pw + 16, rh, tip))
            o.append("</g>")
    o.append("</svg>")
    return "".join(o)


def moneyladder_block():
    """The money tests of WP58-WP61 alone and together, beside the stored power shocks (WP62)."""
    S, C, b, rm = MLD["singles"], MLD["combos"], MLD["base"], MLD["room"]
    wk, d28, d27 = C["weak_no_choice"], C["disappoint_2028"], C["disappoint_2027"]
    r27, r28 = rm["reconciled_2027_to_chips"], rm["reconciled_2028_to_power"]
    tot, up, rg_ = MLD["money_gw_p50_all_buyers"], S["bookings_12m"], _mlad_ranges()
    pw, mn, cb = rg_["power"], rg_["money"], rg_["combos"]
    wkly = {y: max((S[k][y]["reconciled"] - b[y]["reconciled"]) * 100 for k in ("labs_p90", "neo_p10")) for y in ("2027", "2028")}
    return f"""
<h3 id="moneyladder">Money against power: the money tests together, beside the power shocks (WP62, {AS_OF})</h3>
<p class="note pre">Conviction: medium-high that money alone does not turn 2027 or 2028 unless Alphabet, Amazon, Microsoft and Meta choose free-cash-flow discipline from 2027, which their signals so far run against; high that no single named money signal turns 2028 toward power. No new source: this block combines the money balance, the WP58{NDASH}WP61 tests, the WP34{NDASH}WP42 shock ladder and the reconciliation {lb('E')}. Source: <code>supply/money/out/money_ladder.json</code>.</p>
<p><b>Money shocks lean the call; power shocks decide it.</b> Each named power shock lowers the reconciled chance that chips are the limit by {hu(pw['2027'][0])} to {hu(pw['2027'][1])} points in 2027 and by {hu(pw['2028'][0])} to {hu(pw['2028'][1])} points in 2028. Each named money shortfall raises it by {hu(mn['2027'][0])} to {hu(mn['2027'][1])} points in 2027 and {hu(mn['2028'][0])} to {hu(mn['2028'][1])} points in 2028, and the combined money cases by up to {hu(cb['2027'])} and {hu(cb['2028'])} points {lb('E')}. Only one money choice turns a year: if the big four clouds hold free cash flow at zero from 2027, the 2027 chance passes one half ({pc(d27['2027']['reconciled'])} with the weak case) {lb('E')}.</p>
<figure class="viz-root keep">
<p class="ft">Power shocks move the call by up to {hu(max(pw['2027'][1], pw['2028'][1]))} points; money shocks by up to {hu(max(cb['2027'], cb['2028']))}</p>
<p class="fs">Reconciled chance that chips are the limit, by named shock (20 worlds). Solid line: base; dashed line: 50%, where the likelier limit flips.</p>
{chart_ladder()}
<figcaption>Grey: power shocks as stored (WP34{NDASH}WP42; the Texas cases from WP12); their combinations add cuts, so they are upper bounds, and a cut in one year can move the other through the install lag. Blue: money shocks re-run in gap model v4.11; each changes only our chip path. Source: <code>supply/money/out/money_ladder.json</code> and <code>supply/screen/out/shocks.json</code>.</figcaption>
</figure>
<ul>
<li><b>The weak case {lb('E')}.</b> With no capex choice (the labs pay only what their plans allow, Oracle builds at its guided pace, neocloud capex at its P10), our money falls {hu(wk['cut_gw_6dp']['2027'], 1)} GW in 2027 and {hu(wk['cut_gw_6dp']['2028'], 1)} GW in 2028 ({pc(wk['share_of_money']['2027'])} and {pc(wk['share_of_money']['2028'])}). Chips are then the limit in {pc(wk['2027']['p_chips_bind'])} and {pc(wk['2028']['p_chips_bind'])} of base runs ({pc(b['2027']['p_chips_bind'])} and {pc(b['2028']['p_chips_bind'])} now). With the free-cash-flow choice in 2028 the 2028 cut is {hu(d28['cut_gw_6dp']['2028'], 1)} GW; from 2027 the 2027 cut is {hu(d27['cut_gw_6dp']['2027'], 1)} GW.</li>
<li><b>The money room {lb('E')}.</b> 2027 turns to chips if our 2027 money falls {hu(-r27['money_change_gw_6dp'], 1)} GW ({pc(-r27['money_change_gw_6dp'] / tot['2027'])}). 2028 turns to power only if our 2028 money rises {hu(r28['money_change_gw_6dp'], 1)} GW ({pc(r28['money_change_gw_6dp'] / tot['2028'])}), close to the money-ample world that we already weight at 45%; cloud bookings back at the 12-month pace give {hu(-up['cut_gw_6dp']['2028'], 1)} GW of it. In the base model no money rise flips either year: at 1.6 times our money, chips are still the limit in {pc(rm['base_2027_to_power']['p_chips_bind_at_f_high'])} (2027) and {pc(rm['base_2028_to_power']['p_chips_bind_at_f_high'])} (2028) of runs, because the physical ceilings bind.</li>
<li><b>Who carries it {lb('I')}.</b> A money shock cuts chips, not the power build, so power waits for chips: {hu(wk['2028_delta']['idle_power_end_p50'], 1)}{NDASH}{hu(d27['2028_delta']['idle_power_end_p50'], 1)} GW more idle power at end-2028 in the combined cases. That hurts landlords and plant owners in the money-caps worlds and does not raise the chip makers{RSQ} rent.</li>
<li><b>Reading rule {lb('I')}.</b> The Q4 2026 capex guides (late January to early February 2027) are the one money signal that can turn 2027 by itself. The labs{RSQ} own plans (from February 2027) and GPU rents (monthly) set the weak case; each moves the reconciled chance by {hu(wkly['2027'])} points or less in 2027 and {hu(wkly['2028'])} points or less in 2028. For 2028 the money signal that matters is the upside: the 2028 capex guides (from the second half of 2027) and cloud bookings. Power stays the main test of both years: the EIA-860M (monthly; next on 26 January 2027) and the 2027 delivery counts (from March 2027) move the call more than any money signal except the 2027 capex choice.</li>
<li><b>Limits {lb('E')}.</b> The combination works on medians buyer by buyer, so the combined cases are central values, not a joint distribution; where two tests cut the same buyer the larger cut counts, plus the labs{RSQ} unpaid bill where a cash-flow rule binds. The {LDQ}low{RDQ} chip path and the two money-ample paths keep their stored values, so the moves toward chips are, if anything, a little small. For the free-cash-flow choice from 2027 alone, this re-run and WP61{RSQ}s line method both give about 52.5% for 2027; it shows as {pc(S['fcf_zero_2027_2028']['2027']['reconciled'])} here and {pc(MLD['wp61_line_method_2027']['fcf_zero_2027_2028'])} in WP61.</li>
</ul>"""


def funding_block():
    """Can the five big cloud buyers pay for the 2027-2028 capex on our money view, and what if they choose not to (WP61)."""
    CO, FV, CT, cz = FC["companies"], FC["five"], FC["cuts"], FC["cases"]["cases"]
    ck, base = FC["checks"], FC["cases"]["base"]
    m4 = sum(CO[c]["capex_mode_b"]["2027"] for c in ("Alphabet", "Amazon", "Microsoft", "Meta"))
    assert _CGT["2027"] < m4 < _CGT["2028"], "WP98 text assumes our four modes sit between the guide turns"
    sp, cl, fz = ck["sp_2027_capex_b"], CT["closed"]["by_company_gw_p50"], CT["fcf_zero_2027_2028"]["by_company_gw_p50"]

    def gw(x):
        return "nil" if _q(x, 1) == 0 else hu(x, 1)

    rows = []
    for n, c in CO.items():
        nd = c["net_debt_to_ocf_2028_p50"]
        rows.append([n + (" (cash capex)" if sp[n]["ours_basis"] == "cash capex" else ""), hu(c["money_gw_p50"]["2027"], 1),
                     f"{hu(sp[n]['ours_p10_p50_p90'][1])} ({hu(sp[n]['sp'])})",
                     hu(c["ocf_b_p10_p50_p90"]["2027"][1]),
                     f"{hu(c['need_b_p10_p50_p90']['2027'][1])} / {hu(c['need_b_p10_p50_p90']['2028'][1])}",
                     hu(c["cash_above_floor_end_2026_b_p50"]), "net cash" if nd < 0 else hu(nd, 2) + TIMES,
                     f"{gw(cl[n]['2027'])} / {gw(cl[n]['2028'])}", f"{gw(fz[n]['2027'])} / {gw(fz[n]['2028'])}"])
    tc = CT["closed"]["total_gw_p10_p50_p90"]
    tz = CT["fcf_zero_2027_2028"]["total_gw_p10_p50_p90"]
    rows.append([("<b>The five</b>", ""), f"<b>{hu(FV['money_gw_p50']['2027'], 1)}</b>",
                 f"<b>{hu(ck['sp_2027_capex_sum_b']['ours_p50'])} ({hu(ck['sp_2027_capex_sum_b']['sp'])})</b>",
                 f"<b>{hu(FV['ocf_b_p10_p50_p90']['2027'][1])}</b>",
                 f"<b>{hu(FV['need_b_p10_p50_p90']['2027'][1])} / {hu(FV['need_b_p10_p50_p90']['2028'][1])}</b>",
                 f"<b>{hu(FV['cash_above_floor_end_2026_b_p50'])}</b>", NDASH,
                 f"<b>{gw(tc['2027'][1])} / {gw(tc['2028'][1])}</b>", f"<b>{gw(tz['2027'][1])} / {gw(tz['2028'][1])}</b>"])
    t = table(["Company", "Money GW, 2027", "Capex 2027, $B (S&P Global)", "Operating cash flow 2027, $B", f"Outside money needed, $B: 2027 / 2028 ({MINUS} is a surplus)",
               "Cash above needs, end 2026, $B", "Net debt over cash flow, end 2028", "GW unpaid, markets shut: 2027 / 2028",
               "GW cut, free cash flow at zero: 2027 / 2028"],
              rows, num=(1, 2, 3, 4, 5, 6, 7, 8), colw=["11%", "8%", "12%", "10%", "12%", "10%", "11%", "13%", "13%"])
    ab, ap = CT["ability"]["total_gw_p10_p50_p90"], CT["ability"]["p_any_cut"]
    c50, c90, op = cz["closed_p50"], cz["closed_p90"], cz["oracle_plan"]
    h8, z8, z78 = cz["fcf_half_2028"], cz["fcf_zero_2028"], cz["fcf_zero_2027_2028"]
    al = FV["money_gw_p50_all_buyers"]
    ls, lt, le = ck["lseg_2027_ocf_b"], ck["lseg_2027_cash_capex_b"], ck["epoch_trend_2027_b"]
    w6 = ck["wp60_link_2028"]
    ws = ck["ws21_big5_ocf_2028_b"]
    oc = ck["oracle_capex_over_plan_b_p50"]
    nd, sh = FV["need_b_p10_p50_p90"], FV["need_share_of_cash_capex_p50"]
    return f"""
<h3 id="funding">Can the big cloud buyers pay? Capex against cash flow and funding room (WP61, {AS_OF})</h3>
<p class="note pre">Conviction: high that the five can pay for our 2027{NDASH}2028 capex; medium-low on whether they choose to. The 2026 results, payouts, balances and fund raising are reported {lb('Fs')} (<a href="https://news.microsoft.com/source/2026/10/28/microsoft-announces-first-quarter-results-2/">Microsoft</a>; <a href="https://ppc.land/alphabets-free-cash-flow-drops-to-negative-9-1bn-despite-26-2bn-profit/">PPC Land, Alphabet</a>; <a href="https://www.constellationr.com/insights/news/aws-q3-revenue-growth-surges-39-capex-stings-amazons-cash-flow">Constellation Research, Amazon</a>; <a href="https://www.morningstar.com/news/pr-newswire/20261021sf75627/meta-reports-third-quarter-2026-results">Meta</a>; <a href="https://www.constellationr.com/insights/news/oracles-q2-better-expected-negative-free-cash-flow-stings">Constellation Research, Oracle</a>; <a href="https://axios.com/2026/10/29/ai-hyperscalers-stock-debt">Axios</a>; <a href="https://insight.factset.com/hyperscalers-tap-external-financing-as-ai-capex-outruns-cash-flow">FactSet</a>), and so are the outside estimates (<a href="https://www.barchart.com/story/news/4202571/ai-infrastructure-investment-to-exceed-1-3-trillion-by-2027-sp-global-ratings-says">S&amp;P Global Ratings, via Barchart</a>; <a href="https://live.euronext.com/en/financial-news/analysis-ai-investment-boom-puts-big-techs-free-cash-flow-under-pressure">LSEG consensus, via Reuters</a>). Epoch AI{RSQ}s cash-flow series we opened {lb('F')} (<a href="https://epoch.ai/data-insights/hyperscaler-capex-vs-cash-flow">Epoch AI</a>). The capex is our money view; the cash-flow paths, year-end balances, cash floors and debt limits are ours {lb('E')}. Source: <code>supply/money/out/funding_check.json</code>.</p>
<p><b>The five big cloud buyers can pay for our 2027{NDASH}2028 capex; the risk is that they choose not to.</b> Alphabet, Amazon, Microsoft, Meta and Oracle buy {pc(FV['share_of_money_gw']['2027'])} of the chips in our 2027 money view ({hu(FV['money_gw_p50']['2027'], 1)} of {hu(al['2027'], 1)} GW). After dividends and the buybacks they keep, they need about ${hu(nd['2027'][1])}B of outside money in 2027 (${hu(nd['2027'][0])}{NDASH}{hu(nd['2027'][2])}B) and ${hu(nd['2028'][1])}B in 2028 (${hu(nd['2028'][0])}{NDASH}{hu(nd['2028'][2])}B): {pc(sh['2027'])} and {pc(sh['2028'])} of their cash capex {lb('E')}. New debt paid for {pc(ck['factset_debt_share_of_capex'])} of their capex in the 12 months to June 2026 {lb('Fs')}. They raised about ${hu(ck['raised_2026_b'][1])}B of bonds and stock in 2026 against a 2026 need of about ${hu(ck['need_2026_b_p10_p50_p90'][1])}B, so they enter 2027 with about ${hu(FV['cash_above_floor_end_2026_b_p50'])}B of cash above operating needs {lb('E')}.</p>
{t}
<ul>
<li><b>They can pay {lb('E')}.</b> With debt held to rating limits, the money they cannot raise is nil in 2027 and in 2028 at P50 ({gw(ab['2027'][2])} GW in 2027 at P90, all Oracle; some cut in {pc(ap['2027'])} of draws). With bond and stock markets shut for both years, {hu(c50['cut_gw']['2027'], 1)} GW goes unpaid in 2027 and {hu(c50['cut_gw']['2028'], 1)} GW in 2028 (P90 {hu(c90['cut_gw']['2027'], 1)} and {hu(c90['cut_gw']['2028'], 1)} GW): Oracle in 2027, Amazon and Oracle in 2028. The base chance that chips bind rises {hu(c50['2027_delta']['p_chips_bind_pts'], 1)} points in 2027 and {hu(c50['2028_delta']['p_chips_bind_pts'], 1)} in 2028. Oracle at its guided pace takes {hu(op['cut_gw']['2027'], 1)} GW in 2027 and {hu(op['cut_gw']['2028'], 1)} GW in 2028. The balance sheets do not cap chips.</li>
<li><b>Choice is the risk {lb('E')}.</b> If the four investment-grade names pay for capex and dividends from operating cash flow alone in 2028 (no buybacks, no new money) and Oracle builds at its guided pace, our 2028 money falls {hu(z8['cut_gw']['2028'], 1)} GW ({pc(z8['cut_gw']['2028'] / al['2028'])}) and the 2028 chance that chips bind rises {hu(z8['2028_delta']['p_chips_bind_pts'], 1)} points ({pc(base['2028']['p_chips_bind'])} to {pc(z8['2028']['p_chips_bind'])}); half that discipline takes {hu(h8['cut_gw']['2028'], 1)} GW. If they also do it in 2027, our 2027 money falls {hu(z78['cut_gw']['2027'], 1)} GW ({pc(z78['cut_gw']['2027'] / al['2027'])}) and the 2027 chance rises {hu(z78['2027_delta']['p_chips_bind_pts'], 1)} points ({pc(base['2027']['p_chips_bind'])} to {pc(z78['2027']['p_chips_bind'])}). In the base model no year flips. In the reconciled view the 2027 case takes the 2027 chance that chips are the limit from {pc(FC['reconciled_2027']['now'])} to {pc(FC['reconciled_2027']['by_case']['fcf_zero_2027_2028']['p_chips_limit_reconciled'])}, so the 2027 lean turns to chips (2028 already leans to chips).</li>
<li><b>The signals so far run the other way {lb('Fs')}.</b> Alphabet and Amazon guide 2027 capex up {LDQ}significantly{RDQ} and {LDQ}meaningfully{RDQ}. Alphabet and Meta stopped buybacks and sold stock rather than cut capex. Microsoft guides positive free cash flow for FY2027, and Oracle from the second half of FY2028.</li>
<li><b>Checks {lb('E')}.</b> Our 2027 capex for the five (${hu(ck['sp_2027_capex_sum_b']['ours_p50'])}B, Microsoft on a cash basis) matches S&amp;P Global{RSQ}s estimate (${hu(ck['sp_2027_capex_sum_b']['sp'])}B) in total but not in mix. It is about ${hu(lt['ours_p10_p50_p90'][1] - lt['lseg'])}B above the July LSEG consensus (${hu(lt['lseg'])}B), which had the five{RSQ}s 2027 free cash flow near zero; our operating cash flow matches it (${hu(ls['ours_p10_p50_p90'][1])}B against ${hu(ls['lseg'])}B). Epoch AI{RSQ}s trend gives capex at {hu(le['capex_over_ocf'], 2)}{TIMES} operating cash flow in 2027; ours is {hu(le['ours_capex_over_ocf_p50'], 2)}{TIMES}. Our 2028 cash flow (${hu(FV['ocf_b_p10_p50_p90']['2028'][0])}{NDASH}{hu(FV['ocf_b_p10_p50_p90']['2028'][2])}B) sits inside the WS21 range (${hu(ws['ws21'][0])}{NDASH}{hu(ws['ws21'][2])}B).</li>
<li><b>Link to the lab test (WP60) {lb('E')}.</b> If the hosts build anyway and OpenAI and Anthropic pay only what their plans allow, the five{RSQ}s 2028 operating cash flow falls by about ${hu(w6['five_2028_cash_flow_hit_b'])}B and their 2028 need rises to about ${hu(w6['need_2028_with_hit_b_p50'])}B. The money they cannot raise stays nil at P50 ({hu(w6['ability_cut_2028_gw_p50_p90'][1], 1)} GW at P90).</li>
<li><b>Reading rule {lb('I')}.</b> On the Q4 2026 calls (late January to early February 2027), 2027 capex guides at or above our modes (Alphabet ${hu(CO['Alphabet']['capex_mode_b']['2027'])}B, Amazon ${hu(CO['Amazon']['capex_mode_b']['2027'])}B, Microsoft ${hu(CO['Microsoft']['capex_mode_b']['2027'])}B with finance leases, Meta ${hu(CO['Meta']['capex_mode_b']['2027'])}B) with buybacks still off support our view. Summed, the four guides turn 2027 to chips at about ${r10(_CGT['2027'])}B or less and 2028 to power at about ${r10(_CGT['2028'])}B or more; our four modes sum to ${hu(m4)}B, where neither year turns (WP98). A guide that holds capex near operating cash flow after dividends points to the 2027 choice case ({hu(z78['cut_gw']['2027'], 1)} GW). Oracle{RSQ}s capex in its third and fourth FY2027 quarters (about March and June 2027) tests its $61{NDASH}71B a year pace, about ${hu(oc['2027'])}B below our 2027 median. Each 10 points off the money-ample weight adds {hu(FC['wp57_link_2028']['pts_per_10pts_off_ample_weight'], 1)} points to the reconciled 2028 chance that chips are the limit (WP57); we keep 45%.</li>
<li><b>Limits {lb('E')}.</b> A 10% miss on the five{RSQ}s 2027 operating cash flow moves the 2027 need by about $95B; it does not change who can pay. Leases are left out on both sides. The debt limits decide the {LDQ}ability{RDQ} case only for Oracle. A capex cut removes the same share of each company{RSQ}s AI chips; one that cuts non-AI capex first loses fewer chips.</li>
</ul>"""


def market_block():
    """Reported credit prices against our power map: pairs with one payer, and the names where stress is already priced."""
    pr = {p["id"]: p for p in MC["pairs"]}
    hy, ep = pr["pair_meta"]["map"]
    eps = _DS["utility_plan_shortfall"]["el_paso"]["instruments"][0]      # stress case: the utility's own shortfall falls on the site's grid load
    assert eps["id"] == ep["id"]
    d4, d45 = pr["pair_coreweave_meta"]["map"]
    a45 = _DS["alt_grade_case"]["dalton_meta"]["instruments"][0]          # sensitivity: the grade before the re-grade of the Dalton site
    assert a45["id"] == d45["id"]
    b45 = _DS["alt_grade_case"]["dalton_meta"]["builder_rate_case"]            # the back-test's own rate for this kind of builder
    assert b45["instruments"][0]["id"] == d45["id"]
    fr, jp = pr["pair_oracle_sites"]["map"]
    bd = {b["id"]: b for b in MC["bonds"]}
    cd = {q["id"]: q for q in MC["cds"]}
    orc, neo, dr = MC["oracle"], MC["neoclouds"], MC["drift_2026"]
    g_lo = pr["pair_meta"]["market_gap_bp"][0] / 100
    g_hi = pr["pair_coreweave_meta"]["market_gap_bp"][1] / 100
    l_meta = pr["pair_meta"]["late_share_gap_pt"]
    l_lo, l_hi = sorted([l_meta, pr["pair_coreweave_meta"]["late_share_gap_pt"]])
    assert l_hi < 10, "a pair with one payer shows a wide gap again: rewrite this block"
    o = lambda k: ", ".join(pc(orc[k][y]) for y in ("2028", "2029", "2030"))
    cw = [bd["crwv_975_2031_nov24"]["ytm_pct"][0], bd["crwv_975_2031_late_nov"]["ytm_pct"][0]]
    rows = [
        ["Meta SPV bonds: Hyperion ($27.3B) and El Paso ($12.4B)",
         f"Hyperion 6.581% (A+, October 2025), about 96 cents in late July 2026 ({hu(bd['meta_beignet_jul']['ytm_pct'][0], 1)}% to maturity {lb('E')}). El Paso 7.534% (27 July 2026; later near 96 cents), about 0.4 points over Hyperion (FT)",
         f"Hyperion: {pc(hy['grade_1_share_of_2027_2028_due'])} of its 2027{NDASH}2028 dollars on grade-1 power, {pc(hy['late_mid_2027_2028_share_of_due'])} late at mid rates. El Paso: {pc(ep['grade_1_share_of_2027_2028_due'])} on grade 1, {pc(ep['late_mid_2027_2028_share_of_due'])} late ({pc(eps['late_share_of_2027_2028_due'])} if El Paso Electric’s own 2028 capacity shortfall falls on this load); ${bn(ep['after_2028_b'])}B funds load that the utility’s forecast dates 2029",
         f"Priced on Meta’s name. Hyperion is still the cleaner leg, but the gap in our map is now {hu(l_meta)} points of late share at mid rates, so the edge is small"],
        ["CoreWeave GPU loans against its Meta contract: DDTL 4 ($8.5B) and DDTL 4.5 ($4.3B)",
         "SOFR + 225 bp (A3, 30 March 2026); SOFR + 300 bp (A- Fitch, Baa1 Moody’s, A (low) Morningstar DBRS; 14 December 2026; due December 2032)",
         f"DDTL 4: grade 1; {pc(d4['late_mid_2027_share_of_2027_due'])} of its 2027 draw late. DDTL 4.5: grade 1 since 26 December 2026 (press reports place its GPUs at Core Scientific’s Dalton campus, and the owner dates the rest of that campus early 2027 {lb('Fs')}); {pc(d45['late_mid_2027_share_of_2027_due'])} of its 2027 draw (${bn(d45['late_mid_2027_b'])}B) late ({pc(b45['instruments'][0]['late_share_of_2027_due'])} at the back-test rate of miners and neoclouds), or {pc(a45['late_mid_share_of_2027_2028_due'])} (${bn(a45['late_b']['2027']['mid'])}B) if that campus is not the loan’s 2027 site",
         "No power gap is left in our map. The 75 bp is close to the sector’s widening in 2026 (AAA data-center CMBS about +60 bp by October), and the Moody’s rating is one notch lower (Baa1 against A3). No edge from power data"],
        ["Oracle-tenant site loans: Vantage Frontier ($23.25B) and Project Jupiter ($18B)",
         f"Frontier about SOFR + 250 bp at launch; no later price found. Jupiter 89{NDASH}91 cents (FT, 18 September 2026); one sale near 85. Oracle’s force majeure notice could defer the rent by up to three years",
         f"Frontier: grade 1, {pc(fr['late_mid_2027_2028_share_of_due'])} late. Jupiter: {JUP_GRADE}, {pc(jp['late_mid_2027_2028_share_of_due'])} late (${bn(jp['late_mid_2027_b'] + jp['late_mid_2028_b'])}B); first power in 2029",
         "The news is in Jupiter’s price, and we agree. Ask for a Frontier price"],
        ["Oracle (BBB-, Baa2)",
         f"5-year CDS {hu(cd['oracle_cds_nov24']['spread_bp'])} bp (24 November) to a record {hu(cd['oracle_cds_dec4']['spread_bp'], 2)} bp (4 December). Implied 5-year default chance {hu(cd['oracle_cds_nov24']['pd_5y_risk_neutral'] * 100)}{NDASH}{pc(cd['oracle_cds_dec4']['pd_5y_risk_neutral'])} {lb('E')}",
         f"Chance that its charges on idle power pass 10% of operating cash flow in 2028, 2029 and 2030: {o('inside_view_base')} (base); {o('caps_arrives_world')} if chips stay capped and power arrives",
         "The CDS prices the funding gap and OpenAI, not idle power. No edge from power data"],
        ["CoreWeave unsecured bonds",
         f"9.75% notes due 2031 at 74{NDASH}76 cents in late November ({hu(min(cw), 1)}{NDASH}{hu(max(cw), 1)}% {lb('E')}); 5-year CDS 1,155{NDASH}1,314 bp (452 bp in early June). Implied default chance {hu(cd['coreweave_cds_nov_low']['pd_5y_risk_neutral'] * 100)}{NDASH}{pc(cd['coreweave_cds_nov_high']['pd_5y_risk_neutral'])} {lb('E')}",
         f"Neoclouds and SpaceX/xAI: ${hu(neo['economic_carry_b_p10_p50_p90'][1], 1)}B of idle-chip cost in 2027 (P50; ${hu(neo['economic_carry_b_p10_p50_p90'][2], 1)}B at P90), {hu(neo['economic_carry_pct_of_capex_p10_p50_p90'][1], 2)}% of their capex",
         "The price is about leverage and refinancing, which our map does not model. Prefer secured loans with an investment-grade offtaker on grade-1 power"],
    ]
    t = table([f"Credit (payer)", f"Market price and date {lb('Fs')}", f"Our map {lb('E')}", f"Read {lb('I')}"], rows,
              colw=["19%", "31%", "31%", "19%"])
    df = dr["apld_new_issue_ytm_pct"]["apld_df1"]
    ni = MC["new_issues_dec_2026"]                                          # the two site-note issues of December 2026
    pn = _DS["pending"]; pw = pn["with_pending"]
    pids = [x["id"] for x in pn["instruments"]]
    if pids == ["apld_computeco4", "wulf_raylan"]:      # both issues wait for a closing (the state from 26 December 2026 to 1 January 2027)
        pt = pn["pending_totals"]; pb = pn["builder_rate_2027"]
        assert pn["instruments"][0]["status"].endswith("no closing statement found by 2026-12-28")        # the phrase below states this
        assert pn["instruments"][1]["status"].endswith("closing expected on 2026-12-28; no closing statement found late on that day")
        assert pt["late_share_of_due"]["2027"]["mid"] == pt["late_share_of_due"]["2028"]["mid"]
        psv = pn["instruments"][1]["ledger_slip_view"]
        new_issue_li = f"""<li><b>Two new issues wait for a closing (checked on 26 and 28 December 2026).</b> Applied Digital’s Delta Forge 1 notes ($1.49B) and TeraWulf’s Kentucky notes ($5.25B) are priced {lb('Fs')}. We found no closing statement for either: the first was expected to close on or around 11 December and the second on 28 December. So neither is in the totals above. Both sites are in MISO and both are grade 1 in our map, which puts {pc(pt['late_share_of_due']['2027']['mid'])} of their 2027{NDASH}2028 dollars late. Yet the Kentucky notes yield {hu(ni['wulf_ky_ytm_pct'][0], 1)}{NDASH}{hu(ni['wulf_ky_ytm_pct'][1], 1)}%, {hu(ni['payer_gap_same_maturity_pt'][0], 1)}{NDASH}{hu(ni['payer_gap_same_maturity_pt'][1], 1)} points more than the Delta Forge 1 notes {lb('E')}. Our map sees the same power grade in both, so the gap goes with the payer and the deal, not with power evidence {lb('I')}: Anthropic, with Google’s support only from the final hall, against a high investment-grade hyperscaler, in a deal {hu(pn['instruments'][1]['size_b'] / pn['instruments'][0]['size_b'], 1)} times as large. The tenant also bears {ni['wulf_ky_coupon_split_pct']['tenant']} points of the Kentucky coupon {lb('Fs')}: ${hu(1000 * ni['wulf_ky_tenant_interest_b_per_year'])}M a year, {pc(ni['wulf_ky_tenant_interest_share_of_avg_lease_revenue'], 1)} of the lease’s average yearly revenue {lb('E')}. The lab pays part of its landlord’s credit cost. With the two issues the map would hold {pw['instruments']} instruments and ${hu(pw['total_b'], 1)}B, {pc(pw['miso_share_of_total'], 1)} of it in MISO ({pc(pw['miso_share_of_total_now'], 1)} now). At the on-time record of miners and neoclouds, {pc(pb['late_share_of_2027_due'])} of their 2027 dollars would be late (${hu(pb['late_2027_b'], 1)}B of ${hu(pb['due_2027_b'], 1)}B), and the site ledger’s own slip view expects only {pc(psv['on_time_share'])} of the first Kentucky phase, which the company dates to late 2027, inside the year {lb('E')}.</li>"""
    else:                                               # one issue closed and is in the totals; the other waits (WP152)
        assert pids == ["apld_computeco4"], pids
        ky = {i["id"]: i for i in _DS["instruments"]}["wulf_raylan"]; dfp = pn["instruments"][0]
        m = re.search(r"no closing statement found by (\d{4}-\d{2}-\d{2})$", dfp["status"])
        assert m and m.group(1) == _DS["as_of"], dfp["status"]          # the check date in the title is the map's date
        chk = m.group(1)
        mp = {x["id"]: x for x in ni["map"]}
        assert mp["wulf_raylan"]["status"] == "closed on %s; in the totals" % ky["closed"]
        l0, l1 = mp["apld_computeco4"]["late_mid_2027_2028_share_of_due"], mp["wulf_raylan"]["late_mid_2027_2028_share_of_due"]
        assert pc(l0) == pc(l1)                           # one figure for both issues
        assert all(mp[k]["grade_1_share_of_2027_2028_due"] == 1.0 for k in mp)                 # "both are grade 1"
        assert _DS["sites"]["hawesville"]["region"] == "MISO" and pn["sites"]["delta_forge_1"]["region"] == "MISO"
        pwb = pw["builder_rate_2027"]; assert pwb["instruments"] == ["wulf_raylan", "apld_computeco4"]
        assert pw["instruments"] == len(_DS["instruments"]) + 1 and ky["builder_rate_case"]["builder"] == "miner_neocloud"
        psv = ky["ledger_slip_view"]
        new_issue_li = f"""<li><b>One of the two December issues closed; the other waits (checked on {iso_long(chk)}).</b> TeraWulf’s Kentucky notes (${hu(ky['size_b'], 2)}B) closed on {iso_long(ky['closed'])} {lb('Fs')} and are in the totals above. Applied Digital’s Delta Forge 1 notes (${hu(dfp['size_b'], 2)}B) are priced {lb('Fs')}; we found no closing statement (the release expected the closing on or around {iso_long(dfp['closing_expected'])}), so they are in no total. Both sites are in MISO and both are grade 1 in our map, which puts {pc(l0)} of their 2027{NDASH}2028 dollars late. Yet the Kentucky notes yield {hu(ni['wulf_ky_ytm_pct'][0], 1)}{NDASH}{hu(ni['wulf_ky_ytm_pct'][1], 1)}%, {hu(ni['payer_gap_same_maturity_pt'][0], 1)}{NDASH}{hu(ni['payer_gap_same_maturity_pt'][1], 1)} points more than the Delta Forge 1 notes {lb('E')}. Our map sees the same power grade in both, so the gap goes with the payer and the deal, not with power evidence {lb('I')}: Anthropic, with Google’s support only from the final hall, against a high investment-grade hyperscaler, in a deal {hu(ky['size_b'] / dfp['size_b'], 1)} times as large. The tenant also bears {ni['wulf_ky_coupon_split_pct']['tenant']} points of the Kentucky coupon {lb('Fs')}: ${hu(1000 * ni['wulf_ky_tenant_interest_b_per_year'])}M a year, {pc(ni['wulf_ky_tenant_interest_share_of_avg_lease_revenue'], 1)} of the lease’s average yearly revenue {lb('E')}. The lab pays part of its landlord’s credit cost. With the Kentucky notes the map holds {len(_DS['instruments'])} instruments and ${hu(_DSA['total_b'], 1)}B, {pc(pw['miso_share_of_total_now'], 1)} of it in MISO; with the Delta Forge 1 notes it would hold {pw['instruments']} and ${hu(pw['total_b'], 1)}B ({pc(pw['miso_share_of_total'], 1)} in MISO). At the on-time record of miners and neoclouds, {pc(pwb['late_share_of_2027_due'])} of the two issues’ 2027 dollars would be late (${hu(pwb['late_2027_b'], 1)}B of ${hu(pwb['due_2027_b'], 1)}B), and the site ledger’s own slip view expects only {pc(psv['on_time_share'])} of the first Kentucky phase, which the company dates to late 2027, inside the year {lb('E')}.</li>"""
    return f"""
<h3 id="market">What the credit market prices, against our map (prices of 18 December 2026; map of {iso_long(_DS['as_of'])})</h3>
<p class="note pre">Conviction: low on the pattern “the market prices news, not missing power evidence” (it now rests on Project Jupiter alone), and low on the size of any mispricing (we have seen few draw terms and no long-stop date). Prices are as reported {lb('Fs')}; yields, default chances and shares are ours {lb('E')}. Source: <code>supply/credit/out/market_check.json</code>.</p>
<p><b>Price and power evidence now agree in the two pairs with one payer.</b> At issue, the second leg cost {hu(g_lo, 1)}{NDASH}{hu(g_hi, 2)} points more, and our map now puts only {hu(l_lo)}{NDASH}{hu(l_hi)} points more of its 2027{NDASH}2028 dollars late. The wider gap in our earlier map came from our own weak grades for two sites. Filed and reported evidence has replaced both: El Paso Electric’s plan (El Paso) and the owner’s delivery date (Dalton). One case is left where the market moved on news and not on missing documents: Project Jupiter fell only after its permit and pipeline delays reached the press.</p>
{t}
<ul>
<li><b>What to do.</b> No pair trade from power data: the gap in our map is {hu(l_lo)}{NDASH}{hu(l_hi)} points. Before a view on one credit, check its site against the owner’s and the utility’s documents: a default grade for unnamed load overstated the risk at both second legs. In DDTL 4.5 the payer’s payments start only when it accepts each batch of GPUs {lb('Fs')}, so read the acceptance terms. For a new deal with an investment-grade payer on a grade-3 site, ask for draws only against energized halls, rent from financial close, or a long-stop date after the site’s realistic power date.</li>
<li><b>Two questions for every AI credit.</b> When does the payer’s support start: at close, at energization or at the start of the final hall? (Google’s backstop for TeraWulf’s Kentucky campus starts at the final hall {lb('Fs')}.) When can the payer walk away, and what is the collateral worth then?</li>
<li><b>The sector premium rose for every site.</b> Applied Digital’s new site notes yield {hu(df[0], 1)}{NDASH}{hu(df[1], 1)}% (December) against 7.0% (June), base rates included {lb('E')}; data-center CMBS spreads widened {hu(dr['sasb_data_center_bp'])} bp from June to October {lb('Fs')}. TeraWulf paid a coupon of {hu(ni['wulf_coupon_pct']['2025-10 (Lake Mariner)'], 2)}% in October 2025 and {hu(ni['wulf_coupon_pct']['2026-12 (Kentucky)'], 2)}% in December 2026 for sites with the same lab as end tenant {lb('Fs')}. Grade-1 paper now pays more for the same map risk.</li>
{new_issue_li}
</ul>"""


def sec_means():
    w28 = WHO[2028]
    rb = RB["reconciled"]["p_chips_bind"]            # after the test against outside reports
    e28, e30 = RB["reconciled"]["end_2028"], RB["reconciled"]["end_2030"]
    fw = {w["id"]: Decimal(str(w["p_world"])) for w in RC["four_worlds"]["sets"]["reconciled"]}
    cg = RC["worlds"]["paths"]["chip_global_p50"]
    shr = R["pool"]["group_share_p50"]
    mem_nv = Decimal(str(shr["memory"]["2026"])) + Decimal(str(shr["merchant_gpu"]["2026"]))
    rise26 = Decimal(str(shr["foundry_custom"]["2026"])) + Decimal(str(shr["power_side"]["2026"]))
    rise30 = Decimal(str(shr["foundry_custom"]["2030"])) + Decimal(str(shr["power_side"]["2030"]))
    nv = {l["id"]: l for l in R["rent_links"]}["nvidia"]["rent_path_b"]
    ip30 = C["idle_power"]["2030"]["cases"]["base"]["by_group"]
    nand = D["sufficiency"]["nand_2027"]
    gwp = R["checks"]["gw_by_platform_p50"]
    hb = D["for_rent_model"]["hbm_contract_against_need"]
    dev = {l["id"]: l for l in R["rent_links"]}["shells"]["rent_path_b"]["2030"]
    neo = R["memo"]["neocloud"]
    views = table(
        [f"The common view {lb('I')}", f"What the work shows {lb('E')}", "The test, with its date"],
        [["Power is the limit on AI to 2030.",
          f"True for 2026, and outside reports confirm it. For 2027 and 2028 the common view is too sure, but it is not wrong. In the model, chips set the level in {pce(WGT['2027'])} of the 2027 runs and in {pce(WGT['2028'])} of the 2028 runs (the limit is money in {pc(w28['money'])}). After the test against outside reports the figures are {pce(rb['2027'])} and {pce(rb['2028'])}: near balance. The power side keeps its order books to 2028. After that its growth depends on plans that have no chips yet.",
          "2027 capex guides (28 January and 4 February 2027). TSMC results (14 January). Power delivered in 2027 (the counts of JLL, Wood Mackenzie and CBRE, each quarter). Energization data each month (EIA-860M)."],
         ["Scarcity pays the whole chain. Memory and Nvidia earn the most, so they are the way to own the theme.",
          f"Memory and Nvidia earn {pc(mem_nv)} of the rent now. It is also the part that turns first. NAND goes to surplus in 2027 ({pc(nand['p_surplus'])} of runs). Standard DRAM contract prices fall from 1Q 2028 in the base case. Nvidia’s rent falls when money binds: ${bn(nv['2027'][1])}B in 2027, ${bn(nv['2030'][1])}B in 2030. The part that still rises is contracted or grows with volume: TSMC, the custom-chip partners and the power side. Its share rises from {pc(rise26)} to {pc(rise30)} by 2030.",
          f"TrendForce contract prices each quarter. SK hynix and Samsung results (late January). Nvidia’s gross margin against the 71{NDASH}72% guide and its Q1 FY2028 revenue guide against about ${hu(NV['display']['rule_q1_guide_b']['money'])}B (late February). Broadcom’s Q2 FY2027 AI revenue guide against about ${hu(AV['display']['rule_q2_ai_guide_b']['money'], 1)}B (early March). The 2028 HBM talks (2H 2027)."],
         ["If AI is overbuilt, the hyperscalers pay for it.",
          f"They carry the largest share and can afford it: their idle-power charges in 2030 are {hu(ip30['ig4']['cash_pct_of_2028_ocf'][1], 1)}% of operating cash flow at P50 and {hu(ip30['ig4']['cash_pct_of_2028_ocf'][2], 1)}% at P90. The weak points are Oracle ({hu(ip30['oracle']['cash_pct_of_2028_ocf'][1], 1)}% at P50, {hu(ip30['oracle']['cash_pct_of_2028_ocf'][2], 1)}% at P90) and every paper that depends on the labs’ ability to pay: neocloud bonds, loans on lab sites, landlord CMBS and ABS.",
          "Oracle lease commitments: $263B not yet started at 30 November, against $288B at 31 August (10-Q); the next 10-Q is due in March 2027. Stargate delivery against plan. OpenAI and Anthropic funding rounds."]],
        colw=["24%", "48%", "28%"])
    def lk(*pairs):
        return "".join(f'<div class="lk"><span>{n}</span><span class="pth">{p}</span></div>' for n, p in pairs)

    opt28 = next(r for r in LEDGER if r["link_id"] == "optics" and r["year"] == 2028)["headroom_ratio_p50"]
    fbm = R["memo"]["fiber_makers"]                     # the fiber makers in the rent model (memo row; WP63)
    nvr = [gwp[str(y)]["nvidia"] for y in (2027, 2028, 2029, 2030)]
    nv_rng = f"{hu(min(nvr), 1)} to {hu(max(nvr), 1)} GW"
    cu26, cu30 = gwp["2026"]["custom"], gwp["2030"]["custom"]
    v10 = R["valve"]["2028"]["cases"]["nvidia_price_minus_10pct"]["extra_us_gw"]
    dur = table(
        ["How long the rent lasts", "Link (who), with rent in $B: now → 2027 → 2028 → 2030", "What sets it", "What to watch"],
        [[("Locked and rising", "kw"),
          lk(("Gas turbines, engines, fuel cells (GE Vernova, Siemens Energy)", link_path("turbines")),
             ("Transformers and high-voltage gear", link_path("transformers"))),
          "Order books of 4 to 6 years, priced in 2025 and 2026. The risk is new orders after 2028, not the book in hand.",
          f"Price per kW of new turbine orders; GE Vernova’s slot reservations (58 GW at Q3 2026, next to 64 GW of firm backlog) {lb('F2')}"],
         [("Capped, then open", "kw"),
          lk(("Owners of existing power plants (PJM generators; nuclear contracts)", link_path("generation_owners"))),
          "Capacity prices cleared through 2029/30, the last year of the PJM price collar (to May 2030).",
          "FERC’s order on PJM’s backstop rules (PJM asked for it by 29 January 2027); any filing to extend the collar (PJM’s 2029/30 auction cleared at the cap on 22 December 2026)"],
         [("Rising with volume", "kw"),
          lk(("Custom-chip partners (Broadcom; Marvell, MediaTek, Alchip, GUC)", link_path("custom_asic")),
             ("TSMC (leading-edge logic, CoWoS)", link_path("tsmc"))),
          f"Custom accelerators grow from {hu(cu26, 1)} GW in 2026 to {hu(cu30, 1)} GW in 2030 worldwide. Nvidia stays at {nv_rng} a year from 2027 {lb('E')}. TSMC is the only source at the leading edge; reports point to price rises of up to 10% from January 2027 {lb('Fs')}.",
          f"Broadcom’s Q2 FY2027 AI revenue guide (early March 2027) against about ${hu(AV['display']['rule_q2_ai_guide_b']['money'], 1)}B, our money path {lb('E')}; TSMC results and 2027 prices (January)"],
         [("Contracted one more year", "kw"), lk(("HBM (SK hynix, Samsung, Micron)", link_path("memory_hbm"))),
          f"2027 is under contract: the blended price rises 121% (TrendForce) {lb('F')}. The makers’ 2027 bits are {pc(hb['planned_over_needed']['2027'][1])} above what our chip count needs (about ${hu(hb['excess_2027_value_b'][1])}B of product).",
          "The 2028 HBM talks in 2H 2027: a price cut or a volume cut says that buyers hold stock"],
         [("Largest and most exposed", "kw"),
          lk(("Standard DRAM", link_path("memory_dram")), ("NAND", link_path("memory_nand")),
             ("Merchant accelerators (Nvidia)", link_path("nvidia"))),
          f"Spot scarcity (memory) and a full order book (Nvidia). All three are at record margins. Earlier memory downturns cut contract prices by 10 to 20% a quarter {lb('E')}. The long-term agreements slow the fall; many reset the price each year.",
          "Contract prices each quarter (first DRAM fall expected in 1Q 2028); memory operating margins against 80% and 77%; Nvidia gross margin"],
         [("Already loose", "kw"),
          lk(("Optical modules and lasers", link_path("optics")), ("Substrates and T-glass", link_path("substrates"))),
          f"Optics supply runs to {hu(opt28, 1)}{TIMES} demand in 2028, and operating margins are about three times normal {lb('E')}. "
          f"Fiber and cable are the exception: glass is short to 2028, and the fiber makers{RSQ} data-center rent rises from about ${hu(fbm['data_center_part_b'][1], 1)}B now to ${hu(fbm['forward_data_center_b']['base']['2028']['data_center_rent_b'][1], 1)}B in 2028 (memo, WP63) {lb('E')}.",
          f"Gross margins at Innolight and Eoptolink (46.6% and 48.5% in H1 2026) {lb('F2')}"],
         [("No rent, and debt to carry", "kw"), lk(("Rack makers; neoclouds", "none")),
          f"A neocloud buys from three links that earn rent (Nvidia, landlords, plant owners) and sells at fixed prices. CoreWeave’s operating income covers {hu(neo['interest_cover_x'], 2)}{TIMES} of its net interest {lb('F2')}.",
          f"GPU rental prices (H100 index: $2.00 an hour in December 2025, $3.01 in November 2026) {lb('Fs')}; refinancing terms"],
         [("Rent on paper", "kw"), lk(("Data-center developers and landlords", link_path("shells"))),
          f"The 2030 number (P10{NDASH}P90 ${bn(dev[0])}{NDASH}{bn(dev[2])}B) exists only if every tenant pays. A lease to an investment-grade cloud and a lease to a lab carry the same rent and very different risk.",
          f"Yield on new developments (Digital Realty: 11.6%) {lb('F2')}; the tenant mix of new leases"]],
        colw=["14%", "38%", "27%", "21%"])
    return f"""
<section>
{h2('1', 'means', 'What it means for the investment view')}
<p>Three results differ from the common view. Each one has a test with a date. The first result is weaker after the test against outside reports: read it as “near balance in 2027 and 2028”, not as “chips are the limit”.</p>
{views}
<div class="two">
<div class="box">
<h3>For a credit book</h3>
<p class="note pre">Conviction: high on who carries the cost, medium on its size {lb('E')}.</p>
<ul>
<li><b>After the test against outside reports, the risk has two sides.</b> At the end of 2028 the chance of more than 20 GW of chips without power is {pce(e28['p_idle_chips_gt_gw']['20'])}. The chance of more than 20 GW of power without chips is {pce(e28['p_idle_power_gt_gw']['20'])}. At the end of 2030 the two are {pce(e30['p_idle_chips_gt_gw']['20'])} and {pce(e30['p_idle_power_gt_gw']['20'])}. Do not underwrite only one of them. The rules below hold in both cases. Revenue that is tied to contracted capacity is safer than revenue that is tied to energy used.</li>
<li>Prefer senior debt on energized capacity that is leased to an investment-grade tenant, or that has an investment-grade or Nvidia guarantee.</li>
<li>For sites that deliver in 2028, underwrite the tenant’s ability to buy chips, not only the power date. Haircut OpenAI-linked leases that rest on Oracle or on SPV credit, unless a hyperscaler backstops them.</li>
<li>Lend against GPUs only with draws tied to site energization and to a signed offtake start date. In 2026 the makers delivered about 2.4× the on-site GW that switched on.</li>
<li>Oracle: the risk of empty halls peaks in 2029{NDASH}2030. Prefer paper that matures before 2029, or add protection through 2030.</li>
<li>Treat project loans on lab-dependent sites (Project Jupiter) as wrong-way risk. Prefer SPV bonds of the Hyperion type (T+225 bp against +88 and +98 bp for Meta’s own 20- and 30-year bonds) {lb('F')}.</li>
<li>Underwrite energized MW, not delivered MW, and facility MW, not lease MW. Grid MW equal to lease MW serves only about 73{NDASH}83% of the leased IT load at peak.</li>
<li>Avoid new Texas on-site gas projects without air permits until the 2027 session ends (31 May 2027). A permit stop would hold {hu(_TX8['permit_stop_nameplate_mw'] / 1000, 1)} GW of the on-site nameplate that our model switches on in Texas in 2028. Price first-time developers at a 200{NDASH}300 bp premium, or avoid them.</li>
<li>Utilities are protected: the new large-load tariffs set minimum bills of 60{NDASH}85% for 12 to 14 years {lb('F')}.</li>
</ul>
</div>
<div class="box">
<h3>For an equity book</h3>
<p class="note pre">Conviction: medium on the order of the turns, low on their exact quarter {lb('E')}.</p>
<ul>
<li><b>The bottleneck and the rent are not at the same link.</b> Power binds in 2026, but the power side earns {pc(shr['power_side']['2026'])} of the rent. Rent needs a scarce product, a seller that is free to re-price and a buyer that can pay.</li>
<li><b>Rank each holding by how long its rent lasts</b>, not by how large it is now. The table below gives that order.</li>
<li><b>When money binds, chip prices become the lever.</b> In 2028 a 10% cut in Nvidia’s prices buys {hu(v10, 1)} GW more US capacity. Chip-supplier margins and power-side utilization then pull in opposite directions (section 4).</li>
<li><b>Custom chips take the growth.</b> By our count Nvidia ships {nv_rng} a year from 2027 to 2030 worldwide. Custom accelerators grow from {hu(cu26, 1)} to {hu(cu30, 1)} GW between 2026 and 2030 (about {hu(cu30 / cu26, 1)}{TIMES}).</li>
<li><b>The pair that the model points to</b> {lb('I')}: contracted and volume-linked rent (TSMC, custom-chip partners, turbine and transformer makers) against spot rent that turns (NAND first, then standard DRAM, then merchant accelerators). Two legs are now tested against prices: GE Vernova’s price already pays for its turbine rent kept for good (section 4), and Micron’s price pays for our memory path through fiscal 2030 with almost no rent after it (section 5). At today’s prices neither leg gives an edge.</li>
<li><b>The rent paths are for the base case.</b> After the test against outside reports that case has about {pc(fw['caps_arrives'])} of the weight {lb('E')}. If money is ample ({pc(fw['ample_arrives'] + fw['ample_slow'])} weight), global chips in 2028 are {hu(cg['money_x1_3'][2], 1)}{NDASH}{hu(cg['at_capacity'][2], 1)} GW, not {hu(cg['ours'][2], 1)} GW, and the chip-side rent turns later. If power is slow ({pc(fw['ample_slow'] + fw['caps_slow'])} weight), the power side stays scarce beyond 2028, but fewer GW are built, so its rent does not rise: the rent moves inside the power side, to transformers and contractors. Section 4 gives the pool in each world.</li>
</ul>
</div>
</div>
{market_block()}
{gpu_rent_block()}
{backlog_block()}
{lab_payer_block()}
{funding_block()}
{moneyladder_block()}
<h3>Rent by how long it lasts</h3>
<p class="note pre">Rent = revenue × (operating margin now − normal margin), $B a year at P50 {lb('E')}. “Now” is the latest reported quarter × 4 (mostly Q3 2026). The normal margins are estimates from each company’s history; they are not checked against filings.</p>
{dur}
</section>"""


def sec_gap():
    def cell(v, fmt=hu):
        return f"{fmt(v[1], 1)}<span class='r2'>({rg(v)})</span>"

    rows = []
    for yr in YEARS:
        r = BASE[yr]
        ic, ipw = r["idle_chips_end"], r["idle_power_end"]
        if ipw[1] > 0:
            stock = f"{hu(ipw[1], 1)} GW of power has no chips<span class='r2'>({rg(ipw, 1)})</span>"
        elif ic[1] > 0:
            stock = f"{hu(ic[1], 1)} GW of chips wait for power<span class='r2'>({rg(ic, 1)})</span>"
        else:
            stock = "near zero"
        rows.append([(str(yr), "k"), cell(r["chip_us"]), cell(r["power_ai"]), cell(r["gap"], sg),
                     pc(r["p_chips_bind"]), pce(WGT[str(yr)]), pce(RB["reconciled"]["p_chips_bind"][str(yr)]), stock])
    t1 = table(["Year", "US chip additions, GW", "Usable power for AI, GW", "Gap: chips less power, GW",
                "Chips set the level: base case", "Chips set the level: weighted view",
                "Chips set the level: after the test against outside reports",
                f"Stock at year-end in the base case, P50 (P10{NDASH}P90)"],
               rows, num=(1, 2, 3, 4, 5, 6), colw=["6%", "12%", "12%", "13%", "10%", "10%", "13%", "24%"])
    build = [("Global AI chips shipped, facility GW", "chip_global"), ("Grid hookups for US data centers", "grid"),
             ("On-site plants: load served", "btm_load"), ("Power switched on (grid plus on-site, less sites that move from on-site to grid)", "total_on"),
             ("Usable power for AI (after the AI share, the install lag and reused halls)", "power_ai")]
    t2 = table(["P50, GW"] + [str(y) for y in YEARS],
               [[n] + [hu(BASE[y][k][1], 1) for y in YEARS] for n, k in build], num=(1, 2, 3, 4, 5))
    us = U["us_share"]
    w22 = U["ws22_2029_2030"]["us_share"]
    ck = G["checks"]
    gov = {r["year"]: r for r in SCEN["power_at_gov_pace"]}
    return f"""
<section>
{h2('2', 'gap', 'Chips against power, year by year')}
<figure class="viz-root">
<p class="ft">In the base case of the model, 2026 is the last year in which chips wait for power</p>
<p class="fs">US AI chip additions and usable power for AI, facility GW added in each year. Dot = P50, bar = P10{NDASH}P90 (base case).</p>
{legend([("US chip additions", "blue"), ("Usable power for AI", "orange")])}
{chart_gap()}
<figcaption>Gap = chips less power, at P50. “Chips set the level” is the share of runs in which US chip additions are below usable power (weighted view of the model). After the test against outside reports the odds for 2027 and 2028 are near even: see the table below and the test section. Source: model/gap_model_v4.py, v4.11.</figcaption>
</figure>
{t1}
<h3>How each side is counted</h3>
{t2}
<ul>
<li><b>Chips.</b> Global shipments are the lowest of six ceilings in each run: vendor plans, HBM, CoWoS packaging, substrates, N3/N2 logic wafers and money (2026{NDASH}2028). For 2029{NDASH}2030 the level comes from money by buyer; the physical ceilings are not built for those years. The US takes {pc(us['2026'][1], 1)} of new AI chips in 2026, {pc(us['2028'][1], 1)} in 2028 and {pc(w22['2030'][1], 1)} in 2030 {lb('E')}.</li>
<li><b>Power.</b> Grid hookups come from the operators’ large-load schedules by region (PJM, ERCOT, MISO, the Southeast, SPP, the West), cut by a realization rate. On-site load comes from turbines, engines and fuel cells that switch on, less the load that a later grid hookup counts again (bridge sites). ERCOT’s survey of 429 sites shows a second overlap: on-site plant beside a hookup that already covers the load. We size it at {hu(_HY['flow_gw']['2027'][1], 2)} GW in 2027 and {hu(_HY['flow_gw']['2028'][1], 2)} GW in 2028 (up to twice that US-wide); it lowers the chance that chips set the 2027 level by {hu(abs(_HYT['hybrid_ercot']['d_p_2027']) * 100, 0)}{NDASH}{hu(abs(_HYT['hybrid_us_x2']['d_p_2027']) * 100, 0)} points. At ERCOT’s rate on every US grid GW, an extreme bound ({hu(_HY['us_flat_rate_extreme']['flow_gw']['2027'][1], 2)} GW in 2027), chips still set the 2027 level in {pce(_HYT['hybrid_us_flat']['p_chips_bind_2027'])} of runs. We then take the AI share of new data-center power ({pc(BASE[2026]['ai_share'][1])} in 2026) and adjust for the months between delivery and power-on.</li>
<li><b>Unit.</b> One watt of chip power needs 1.88 W at the facility, counted product by product {lb('E')}. Epoch’s bases are 2.23× and 2.5×. This choice matters: see section 7.</li>
<li><b>The weighted view</b> gives 30% to a case in which power arrives at the pace of government data. In that case the 2027 gap is {sg(gov[2027]['gap'][1], 1)} GW and chips set the level in {pc(gov[2027]['p_chips_bind'])} of runs.</li>
<li><b>Site check.</b> A site-by-site build does not confirm the 2027 power number. Named sites support {hu(SL['summary']['2027']['named_mw'] / 1000, 1)} GW of the {hu(BASE[2027]['total_on'][1], 1)} GW that the model switches on in 2027 ({pc(SL['summary']['2027']['named_share'])}) {lb('Fs')}. For 2026 the same site tracker shows {pc(SL['summary']['2026']['tracker_share'])} of the number in the model. Documents with a 2027 date (named sites, utility filings, grid-operator audits, issued permits) support {hu(EV27['grades']['1']['total_gw'] + EV27['grades']['2']['total_gw'], 1)} GW ({pc(EV27['grades']['1']['share'] + EV27['grades']['2']['share'])}) {lb('F')}. The grid line has good support: PJM utilities filed {hu(EV27['pjm']['filed_as_capacity_2027_gw'][0], 1)} to {hu(EV27['pjm']['filed_as_capacity_2027_gw'][1], 1)} GW of firm load for 2027 against {hu(EV27['grid_by_region']['PJM']['model_gw'][1], 1)} GW in the model, and ERCOT verified {hu(EV27['grid_by_region']['ERCOT']['document_gw'][0], 1)} to {hu(EV27['grid_by_region']['ERCOT']['document_gw'][1], 1)} GW of ready loads against {hu(EV27['grid_by_region']['ERCOT']['model_gw'][1], 1)} GW. The part below shows, region by region, where and when grid power is available. The on-site line has weak support: plants with an issued permit, a known tenant and a 2027 date are {pc(EV27['onsite_by_permit_class']['P1']['share'])} of the project list, and {pc(EV27['onsite_by_permit_class']['P4']['share'])} waits for a permit {lb('F2')}. Chips set the level in 2027 only if power switched on is more than about {hu(SL['breakeven_2027']['power_switched_on_gw'], 0)} GW {lb('I')}. The evidence supports {hu(EV27['scenarios']['onsite_tracker_pace']['total_on'][1], 1)} to {hu(BASE[2027]['total_on'][1], 1)} GW for 2027. For 2028, documents with a 2028 date support {hu(EV28['grades']['1']['total_gw'] + EV28['grades']['2']['total_gw'], 1)} GW of the {hu(BASE[2028]['total_on'][1], 1)} GW ({pc(EV28['grades']['1']['share'] + EV28['grades']['2']['share'])}) {lb('F')}. Chips set the level in 2028 only if power switched on is more than about {hu(SL['breakeven_2028']['power_switched_on_gw'], 0)} to {hu(SL['breakeven_2028']['path_scaled_gw'], 0)} GW. Thus {pcr(EV28['breakeven']['simple']['share_of_grades_3_and_4'], EV28['breakeven']['path_scaled']['share_of_grades_3_and_4'])} of the rest must arrive. The median of the outside views ({hu(EV28['outside_median_gw'], 1)} GW) is {_vsb(EV28['outside_median_gw'], EV28['breakeven']['simple']['power_switched_on_gw'], EV28['breakeven']['path_scaled']['power_switched_on_gw'])} that bar. If each evidence grade arrives at the rate that 2025{NDASH}2026 projects kept, 2028 gets {hu(_brp('mid', 2028), 1)} GW ({_brr(2028)}) and 2027 gets {hu(_brp('mid', 2027), 1)} GW ({_brr(2027)}), below its bar {lb('I')}. A back-test with {_BT['n_phases']} phases of named 2025{NDASH}2026 projects puts grade 1 at {pc(_BTG['1']['share_on_time'])} of its phases on time ({pc(_BTG['1']['mw_share_on_time'])} of the MW; {pc(_BT['case_rates']['g1'])} when weighted by the builders of the ledger), and grades 2 on-site and 3 at {hue(_BT23[0])} of {_BT23[1]}. With a prior at the mid rates it gives {hue1(_brp('backtest', 2027))} GW for 2027 and {hu(_brp('backtest', 2028), 1)} GW for 2028 {lb('E')}. We keep the mid rates and score the open phases again in January 2027. Texas holds {pcr(_TX8['share'], _TX8['share_high'])} of the 2028 number and {pc(_TX8['share_of_all_documented'])} of its documented part, because ERCOT’s verified load dates the Texas grid line {lb('I')}. With no new Texas power in 2028, {hu(_TXC['no_new_texas_power_pro_rata']['power_left_gw'], 1)}{NDASH}{hu(_TXC['no_new_texas_power_texas_sites']['power_left_gw'], 1)} GW is left, still above the bar, but the reconciled chance that chips are the limit falls from {pce(_txr('base'))} to {pcr(_txr('no_new_texas_power_pro_rata'), _txr('no_new_texas_power_texas_sites'))}. ERCOT’s pause to the end of 2028 alone takes it to {pce(_txr('ercot_pause_to_end_2028'))}; a pause that ends by mid-2027 moves Texas load into 2028 and raises it to {pce(_txr('ercot_pause_to_mid_2027'))} {lb('I')}. The full tables are in report/site_ledger_2027.html.</li>
<li><b>Other forecasts.</b> SemiAnalysis’s site count gives about {hu(ck['sa_2027_us_dc_facility'])} GW (2027) and {hu(ck['sa_2028_us_dc_facility'])} GW (2028) of new US data-center power on our facility basis {lb('Fs')}, against {hu(ck['model_2027_total_on_p50'], 1)} and {hu(ck['model_2028_total_on_p50'], 1)} GW that switch on in our base {lb('E')}. On global chips for 2028 the two agree ({hu(ck['sa_2028_chips_global_facility'], 1)} against {hu(ck['model_2028_chips_global_p50'], 1)} GW). If SemiAnalysis is right on power, the surplus of power is far larger (the Overbuild scenario in section 7). SemiAnalysis is above ours on power in every year, and Goldman Sachs’s US note of 24 November 2026 is above ours for 2028 ({hu(_GS[2028])} GW). The outside median is {hu(RT['power_2027']['outside_median'], 1)} GW for 2027 and {hu(RT['power_2028']['outside_median'], 1)} GW for 2028 (see the test against outside reports).</li>
</ul>
{where_power_block()}
</section>"""


LINK_ROWS = [("Power side", [("power", "Usable power for AI"), ("transformers", "HV transformers and switchgear"),
                             ("labor", "Electricians"), ("standby", "Standby generators (US)"),
                             ("gas", "Gas for AI power (EIA output growth over AI burn)")]),
             ("Chip side", [("money", "Money (what buyers can pay for)"), ("logic", "N3/N2 logic wafers"),
                            ("substrates", "ABF substrates and T-glass"), ("cooling", "Liquid cooling"),
                            ("plans", "Vendor build plans"), ("racks", "Rack assembly"), ("hbm", "HBM"),
                            ("cowos", "CoWoS packaging"), ("optics", "Optics")]),
             ("Memory markets (price, not a cap on chips)", [("dram", "Standard DRAM"), ("nand", "NAND flash")])]


def heat_cell(row):
    if row is None or row.get("headroom_ratio_p50") is None:
        return ("–", "c dim")
    st = row["status"]
    ratio = hu(row["headroom_ratio_p50"], 2) + TIMES
    if st.startswith("calibrated"):
        return ("–", "c dim")
    if st.startswith("binds"):
        return (f"{ratio} {DOT} binds", "c h3")
    if st.startswith("short"):
        return (f"{ratio} {DOT} short", "c h3")
    if st.startswith("tight"):
        return (f"{ratio} {DOT} tight", "c h2")
    return (f"{ratio} {DOT} loose", "c")


def chain_block():
    """Section 3 opens with the chip chain: wafers, chips and HBM, vendor revenue, GW, US power and tokens, 2025-2030 (WP31)."""
    ys = ["2025", "2026", "2027", "2028", "2029", "2030"]
    s1, s3, s4 = CHN["step1_wafers"], CHN["step3_chips_and_hbm"], CHN["step4_revenue_b"]
    s5, s6, s7 = CHN["step5_reconciliation"], CHN["step6_gw"], CHN["step7_power"]["by_year"]
    tk, dm = CHN["step8_tokens"]["results"], CHN["step8_tokens"]["demand_checks"]
    nv, bc, am = s4["Nvidia data center"], s4["Broadcom AI (XPUs and AI networking)"], s4["AMD AI GPUs"]
    v27, v28 = VL["years"]["2027"], VL["years"]["2028"]

    def mid(v):
        return v[1] if isinstance(v, list) else v

    def cells(f):
        return [NDASH if f(y) is None else f(y) for y in ys]

    def num(f, nd=0):
        return cells(lambda y: None if f(y) is None else hu(f(y), nd))

    def money(d):
        return cells(lambda y: None if d.get(y, {}).get("value") is None else bn(mid(d[y]["value"])))

    def custom(y):
        # WP108: summed from the six-decimal display twin, so the shown sum is rounded once
        return sum(Decimal(str(v)) for k, v in s3[y]["units_by_vendor_m_6dp"].items() if k not in ("Nvidia", "AMD"))

    rows = ["Wafers, thousand in the year",
            ["N3/N2 logic wafers needed for AI chips " + lb("E")] + num(lambda y: None if y == "2025" else s1[y]["n3_n2_need_calibrated_ws4b_k"]),
            ["TSMC N3/N2 starts for AI chips " + lb("E")] + num(lambda y: s1[y].get("tsmc_ai_n3_n2_supply_k")),
            ["CoWoS-class wafers needed " + lb("E")] + num(lambda y: s1[y].get("cowos_needed_at_chip_count_k")),
            ["CoWoS-class capacity for accelerators " + lb("Fs")] + num(lambda y: s1[y].get("cowos_for_accelerators_k")),
            ["HBM wafers a month " + lb("E")] + num(lambda y: mid(s1[y]["hbm_k_wpm"])),
            "Chips and HBM",
            ["Accelerator packages, millions " + lb("E")] + num(lambda y: s3[y]["units_m"], 1),
            [f"{HELLIP} Nvidia"] + num(lambda y: s3[y]["units_by_vendor_m"]["Nvidia"], 2),
            [f"{HELLIP} custom chips (Google, Amazon, others)"] + num(custom, 2),
            [f"{HELLIP} AMD"] + num(lambda y: s3[y]["units_by_vendor_m"]["AMD"], 2),
            ["HBM in the chips, EB " + lb("E")] + num(lambda y: s3[y]["hbm_in_chips_eb"], 2),
            "Revenue and money, $B",
            ["Nvidia data center: reported, guided, outlook " + lb("F") + " " + lb("Fs")]
            + cells(lambda y: None if nv[y].get("value") is None else bn(mid(nv[y]["value"])) + (" (Street)" if y == "2028" else "")),
            ["Nvidia: what its buyers fund " + lb("E")]
            + cells(lambda y: bn(s5["2026"]["nvidia_funded_b"]) if y == "2026" else (bn(mid(nv[y]["funded"])) if nv[y].get("funded") else None)),
            ["Broadcom AI (XPUs and networking) " + lb("F") + " " + lb("Fs")] + money(bc),
            ["AMD AI GPUs " + lb("E") + " " + lb("Fs")] + money(am),
            ["AI IT spend that buyers fund " + lb("E")] + num(lambda y: mid(s5[y]["ai_it_spend_funded_b"]) if y in s5 else None),
            "GW of facility power",
            ["AI chips shipped worldwide " + lb("E")] + num(lambda y: s6[y]["chip_global_epoch"] if y == "2025" else s6[y]["chip_global"][1], 1),
            [f"{HELLIP} to US sites " + lb("E")] + num(lambda y: s6[y]["chip_us"] if y == "2025" else s6[y]["chip_us"][1], 1),
            ["US data-center power switched on " + lb("E")] + num(lambda y: s7[y]["us_power_on_p50"] if y == "2025" else s7[y]["us_power_on"][1], 1),
            "Tokens",
            ["Tokens at today" + RSQ + "s use, quadrillion a month " + lb("E")]
            + cells(lambda y: hu(tk["realized_quadrillion_per_month"][y][1], 1 if y == "2025" else 0)),
            ["Growth, " + TIMES + " the year before (P10" + NDASH + "P90) " + lb("E")]
            + cells(lambda y: None if y not in tk["growth_realized_6dp"] else
                    f'{hu(tk["growth_realized_6dp"][y][1], 1)} ({hu(tk["growth_realized_6dp"][y][0], 1)}{NDASH}{hu(tk["growth_realized_6dp"][y][2], 1)})')]
    t = table(["P50"] + ys, rows, num=(1, 2, 3, 4, 5, 6), colw=["31%"] + ["11.5%"] * 6)

    a27, c27 = s1["2027"], s3["2027"]
    sl_logic = 1 - a27["n3_n2_need_calibrated_ws4b_k"] / a27["tsmc_ai_n3_n2_supply_k"]
    sl_pack = 1 - a27["cowos_needed_at_chip_count_k"] / a27["cowos_for_accelerators_k"]
    sl_hbm = 1 - c27["hbm_shipment_basis_eb"] / c27["hbm_made_eb"][1]
    tot, nvl, bro, amd = v27["total"], v27["nvidia"], v27["broadcom"], v27["amd"]
    b28 = v28["broadcom"]
    pk = CHN["step4_check_revenue_per_package"]["nvidia_k_usd"]
    cross = next(y for y in ys[1:] if s6[y]["by_platform_p50"]["custom"] > s6[y]["by_platform_p50"]["nvidia"])
    gr = tk["growth_realized_6dp"]    # WP108: six-decimal display twin, shown at one decimal
    first = sorted([dm["microsoft_qoq_annualized"], dm["google_api_yoy_2026_10"], dm["google_all_surfaces_2025_05_to_2026_05"]])
    return f"""
<h3>The chip chain, 2025{NDASH}2030: wafers to chips, revenue, GW and tokens</h3>
<p>In 2027 the wafers can make more AI chips than buyers will pay for, so money, not wafers, sets the count {lb('E')}. Logic wafers have {pc(sl_logic)} slack, packaging {pc(sl_pack)} and HBM {pc(sl_hbm)}. Buyers fund {hu(tot['money_gw_funded_p10_p50_p90'][1], 1)} GW against {hu(tot['physical_ceiling_gw_p10_p50_p90'][1], 1)} GW at the tightest physical link, and the model ships {hu(s5['2027']['chip_gw_p50'], 1)} GW: {hu(c27['units_m'], 1)} million packages with {hu(c27['hbm_in_chips_eb'], 1)} EB of HBM. Scaled to the vendors{RSQ} 2027 plan, the chain gives the counts of the accelerator, HBM and logic-wafer workstreams within 5%.</p>
{t}
<ul>
<li><b>Revenue against the outlooks.</b> Nvidia{RSQ}s 2027 outlook (${hu(nvl['outlook_cy_b_p10_p50_p90'][1])}B) needs {hu(nvl['gw_outlook_p10_p50_p90'][1], 1)} GW; its buyers fund {hu(nvl['gw_funded_p10_p50_p90'][1], 1)} GW (${hu(nvl['funded_b_p10_p50_p90'][1])}B), so the outlook is {hu(nvl['outlook_over_funded_p10_p50_p90'][1], 2)}{TIMES} what they fund ({pc(nvl['p_outlook_above_funded'])} of draws above 1). Broadcom (${hu(bro['ai_revenue_cy_b_p10_p50_p90'][1])}B) and AMD (${hu(amd['ai_gpu_revenue_b_p10_p50_p90'][1])}B) fit inside what their buyers fund; Broadcom{RSQ}s 2028 path (${hu(b28['ai_revenue_cy_b_p10_p50_p90'][1])}B) needs {pc(b28['xpu_share_of_served_custom_spend_p10_p50_p90'][1])} of its buyers{RSQ} custom-chip spend, above the {hu(Decimal(str(b28['plausible_band'][0])) * 100)}{NDASH}{pc(b28['plausible_band'][1])} band in {pc(b28['p_share_above_band'])} of draws {lb('E')}. TrendForce{RSQ}s 3Q26 ranking matches our XPU share of Broadcom{RSQ}s AI revenue (about 75%) and shows MediaTek and Qualcomm (with Amazon) moving into custom chips, so more designers bid for that spend (WP51) {lb('F')}. Chinese clouds move part of their 2027 Nvidia budgets to local chips: Tencent{RSQ}s whole budget (at least RMB 30 billion, about $4.2B) is about {pc(Decimal('4.2') / Decimal(str(nvl['outlook_cy_b_p10_p50_p90'][1])), 1)} of Nvidia{RSQ}s outlook, and our chip count is outside China (WP52) {lb('I')}. Memory caps that move: Chinese HBM3E covers about 800,000 accelerators against Huawei{RSQ}s target of about 2 million for 2027 (WP53) {lb('F')}.</li>
<li><b>The mix.</b> Nvidia ships fewer packages from 2027 ({hu(s3['2026']['units_by_vendor_m']['Nvidia'], 1)} million in 2026, {hu(s3['2030']['units_by_vendor_m']['Nvidia'], 1)} million in 2030), and its revenue per package rises (${hu(pk['2026'])} thousand in 2026, ${hu(pk['2027_funded'])} thousand in 2027 at what buyers fund). Custom chips pass Nvidia in GW in {cross} {lb('E')}.</li>
<li><b>Tokens.</b> The fleet makes {hu(tk['realized_quadrillion_per_month']['2027'][1])} quadrillion tokens a month in 2027 at today{RSQ}s use, {hu(gr['2027'][1], 1)}{TIMES} 2026. Growth falls to {hu(gr['2028'][1], 1)}{TIMES} in 2028 and to {hu(gr['2029'][1], 1)}{TIMES} and {hu(gr['2030'][1], 1)}{TIMES} in 2029{NDASH}2030, below the {hu(first[0], 1)}{NDASH}{hu(first[-1], 1)}{TIMES} that Microsoft and Google showed in 2026. Unless token demand slows to about 2{TIMES} a year by 2029, the fleet falls behind it {lb('I')}. The latest counts still grow {hu(dm['google_api_yoy_2026_10'])}{NDASH}{hu(dm['bytedance_doubao_yoy_2026_12'])}{TIMES} a year (Google{RSQ}s API in October; ByteDance{RSQ}s Doubao in December, 400 trillion tokens a day, in China and outside our basis), so demand keeps pace with the fleet in 2027 (WP52) {lb('F')} / {lb('I')}. Even at Google{RSQ}s use level the fleet absorbs growth of only {hu(CHN['step8_tokens']['token_balance']['breakeven_growth_x_a_year']['2028'][1], 1)}{TIMES} a year through 2028 and {hu(CHN['step8_tokens']['token_balance']['breakeven_growth_x_a_year']['2030'][1], 1)}{TIMES} through 2030: at 4{TIMES} a year it runs short in 2029 ({pc(CHN['step8_tokens']['token_balance']['p_short']['4x']['2029'])} of draws), and at 5{NDASH}6{TIMES} in 2028 ({hu(Decimal(str(CHN['step8_tokens']['token_balance']['p_short']['5x']['2028'])) * 100)}{NDASH}{pc(CHN['step8_tokens']['token_balance']['p_short']['6x']['2028'])}) (WP53) {lb('E')}. Outside data agree on 2026: Epoch AI{RSQ}s count of chips sold gives inference capacity growth of {hu(CHN['step8_tokens']['epoch_check']['epoch_growth_q2_2025_to_q2_2026'], 1)}{TIMES} from mid-2025 to mid-2026, against our {hu(CHN['step8_tokens']['epoch_check']['ours_capacity_growth_x']['2026'][1], 1)}{TIMES}; on Epoch{RSQ}s trends the fleet absorbs only {hu(CHN['step8_tokens']['epoch_check']['cases']['compute_trend']['breakeven_growth_x_a_year']['2028'][1], 1)}{NDASH}{hu(CHN['step8_tokens']['epoch_check']['cases']['inference_trend']['breakeven_growth_x_a_year']['2028'][1], 1)}{TIMES} a year through 2028, so the shortfall comes sooner, not later (WP55) {lb('F')} / {lb('E')}.</li>
<li><b>Bear case.</b> If buyers fund Nvidia{RSQ}s outlook (capex about {pc(VL['capex_scale_to_fund_nvidia_outlook']['2027']['capex_scale_on_all_buyers'] - 1)} higher), the chips wanted rise to {hu(tot['money_gw_if_nvidia_outlook_met_p10_p50_p90'][1], 1)} GW, above the tightest physical link in {pc(tot['p_gw_if_met_above_physical'])} of draws, and logic and substrates, not money, set 2027 {lb('E')}. The token levels rest on benchmarks of one model class; Google{RSQ}s own count puts our use factor about {hu(CHN['step8_tokens']['google_check']['ratio_google_over_ours_p50'], 1)}{TIMES} too low. The growth rates are firmer than the levels.</li>
</ul>
<p class="note">Source: <code>chain/build_chain.py</code> on the model outputs and <code>chain/inputs/chain_inputs.json</code>; 2025 is a reference year. Full tables: <code>chain/out/chain_table.md</code>; in the doc, the main tab{RSQ}s section {LDQ}Chip chain, 2025{NDASH}2030{RDQ}.</p>"""


def _wpf(r):
    """First summer with no room at the reference margin on our path, P50 / P90 (WP88; ERCOT on its own lists, WP86)."""
    if r == "ERCOT":
        d50 = [_GIR[y]["drifted"]["reference_now"]["room_mw"] - _GIR[y]["our_new_load_mw"]["p50"] for y in ("2027", "2028", "2029", "2030")]
        d90 = [_GIR[y]["drifted"]["reference_now"]["room_mw"] - _GIR[y]["our_new_load_mw"]["p90"] for y in ("2027", "2028", "2029", "2030")]
        f50 = next((2027 + i for i, d in enumerate(d50) if d <= -250), None)   # within 250 MW counts as about even (the WP86 rule)
        f90 = next((2027 + i for i, d in enumerate(d90) if d <= -250), None)
        ev = [2027 + i for i, d in enumerate(d50) if abs(d) < 250]
        a = (str(f50) if f50 else "none to 2030") + (f" (about even in {ev[0]}{NDASH}{ev[-1]})" if len(ev) > 1 else f" (about even in {ev[0]})" if ev else "")
        return a + " / " + (str(f90) if f90 else "none to 2030")
    f = _NMS["first_summer_short"][r]["nerc"]
    return " / ".join(str(f[k]) if f[k] else "none to 2030" for k in ("p50", "p90"))


def _wpr(r):
    """Room at the reference margin on our P50 path, summers 2028-2030, GW of peak load (WP88; ERCOT on its own lists with last year's drift, WP86)."""
    if r == "ERCOT":
        v = [hu(_q(_GIR[y]["drifted"]["reference_now"]["room_mw"] / 1000, 1) - _q(_GIR[y]["our_new_load_mw"]["p50"] / 1000, 1), 1) for y in ("2028", "2029", "2030")]
        return " / ".join(v) + f"<span class='r2'>on ERCOT{RSQ}s own lists</span>"
    return " / ".join(hu(_NM["regions"][r]["by_year"][y]["room_on_our_path_gw"]["nerc"]["p50"], 1) for y in ("2028", "2029", "2030"))


_WPL = {   # [I] what limits grid power for data centers in each region, 2027-2030 (WP84-WP88)
    "PJM": f"Plants: the auctions clear short now, and NERC{RSQ}s margin falls below the reference level in 2029 ({_pns('listed', '2029')}{NDASH}{_pns('rates', '2029')} GW short in 2029 on PJM{RSQ}s newer lists, WP91)",
    "ERCOT": "Approvals to energize, then curtailment at the summer peak",
    "MISO": f"Plants from 2030 on NERC{RSQ}s table (its winter is tighter); with the expedited (ERAS) gas on EIA{RSQ}s newer list, room to 2030 at P50 and {_msr('MISO', '2030', 'p90', -1)} GW short in 2030 at P90 (WP92)",
    "SERC": "The hookup work; SERC-East plans to a 22% winter target",
    "WECC": "The hookup work; two areas show high loss-of-load hours in 2029",
    "SPP": f"The hookup work; thin at P90 by 2030 on NERC{RSQ}s table, with room to 2030 on EIA{RSQ}s newer list (WP92)",
    "NY/NE": "A small path, with room to 2030",
}
assert (_NMS["first_summer_short"]["SPP"]["nerc"] == {"p50": None, "p90": 2030}
        and all(_NMS["first_summer_short"][k]["nerc"] == {"p50": None, "p90": None} for k in ("SERC", "WECC", "NY/NE"))
        and _NMS["first_summer_short"]["PJM"]["nerc"] == {"p50": 2029, "p90": 2029} and _NMS["first_summer_short"]["MISO"]["nerc"] == {"p50": 2030, "p90": 2029}
        and "22%" in _NM["facts"]["serc_east_22"]["quote"] and _NM["facts"]["pjm_short_2029"]["quote"].endswith("in 2029")
        and set(_WPL) == set(_EPG)), "the limits by region in the report no longer match gov/out/nerc_margins.json"


def where_power_block():
    """Where and when grid power is available, by region, 2027-2030 (WP89): WS11 adds, WP87 new plants, WP88 reserve margins, WP84-WP86 for ERCOT."""
    regs = ["PJM", "ERCOT", "MISO", "SERC", "WECC", "SPP", "NY/NE"]
    rows = [[(r, "k"),
             f"{hu(_EPG[r]['2027'][1], 1)} / {hu(_EPG[r]['2028'][1], 1)}",
             f"{hu(_EP['expected']['H1'][r]['net_added_mw']['central'] / 1000, 1)} / {hu(_EP['expected']['H2'][r]['net_added_mw']['central'] / 1000, 1)}",
             _wpr(r), _wpf(r), _WPL[r]] for r in regs]
    t = table(["Region", "Our data-center grid adds, facility GW, P50: 2027 / 2028", "New plants, net summer GW (EIA-860M): to Oct 2027 / Oct 2028",
               "Room at the reference margin on our P50 path, GW of peak load: summer 2028 / 2029 / 2030", "First summer short: P50 / P90",
               f"What limits grid power there {lb('I')}"],
              rows, num=(1, 2, 3), colw=["9%", "14%", "15%", "20%", "15%", "27%"])
    er = [_NM["regions"]["ERCOT"]["by_year"][y]["room_on_our_path_gw"]["nerc"]["p50"] for y in ("2028", "2029", "2030")]
    sh = _NMS["pjm_miso_share_of_our_grid_adds"]
    return f"""
<div class="kb">
<h3 id="where-power">Where and when grid power is available, by region, 2027{NDASH}2030</h3>
<p class="kn">Grid power for our 2027{NDASH}2028 path is there outside Texas, thinnest in PJM. From 2029 it runs out first in PJM, then in MISO in 2030 (on EIA{RSQ}s newer list only at P90, WP92); together they carry {pcr(sh['2029'], sh['2030'])} of our grid adds in those years. In Texas the limits are approvals to energize and curtailment at the peak; in SERC, SPP and the West it is the hookup work (substations, lines, queues), not plants {lb('I')}.</p>
{keep(t)}
</div>
<p class="note">Bases differ. Our adds are facility GW (WS11). New plants are net summer GW: firm plants that arrive on time, storage at half credit, less the retirements that go ahead (WP87). Room is GW of summer peak load at the region{RSQ}s reference reserve margin, less our data-center load above the data-center growth that NERC{RSQ}s forecast already holds (WP88; NERC{RSQ}s 2025 Long-Term Reliability Assessment). ERCOT{RSQ}s room is on ERCOT{RSQ}s own resource lists with last year{RSQ}s drift, at its {pc(_GIM['reference_margins']['now'], 2)} reference margin (WP86); NERC{RSQ}s table shows {hu(min(er), 0)}{NDASH}{hu(max(er), 0)} GW of room for ERCOT, because it counts most new large load as curtailed at the summer peak.</p>
<ul>
<li><b>New plants.</b> EIA{RSQ}s monthly list of planned generators gives the supply side for every region (WP87): in the last two years {pc(_EPS['on_time_share_due_12m_firm'])} of the firm MW (gas, nuclear and other dispatchable plants) due within a year was running on time, but almost none of the {hu(_EPS['firm_not_started_due_12m_mw'] / 1000, 1)} GW that still waited for its approvals {lb('F')}. On those rates, new plants (storage at half credit, less the retirements that go ahead) add {hu(_EPU['H1']['net_added_mw']['central'] / 1000, 1)} GW in the 12 months to October 2027, {pc(_EPS['net_added_to_dc_p50']['H1'])} of our {hu(_EPU['H1']['dc_adds_p50_gw'], 1)} GW of data-center grid adds at P50, and {hu(_EPU['H2']['net_added_mw']['central'] / 1000, 1)} GW in the next 12 months, {pc(_EPS['net_added_to_dc_p50']['H2'])} of {hu(_EPU['H2']['dc_adds_p50_gw'], 1)} GW; only {pc(_EPU['H2']['firm_building_mw'] / _EPU['H2']['firm_listed_mw'])} of the firm MW due in that second window is under construction. PJM has almost no new firm MW listed in either window. The rest must come out of existing reserve margins, slower retirements, imports and on-site power; that is a risk to the grid line, most of all in PJM, which the PJM hold case on our shock ladder already carries {lb('I')}.</li>
<li><b>PJM and MISO (WP88).</b> On NERC{RSQ}s 2025 resource lists, at each region{RSQ}s reference reserve margin, PJM has {hu(_NMS['pjm_room_p50_gw']['2028'], 1)} GW of room on our P50 path in summer 2028 and is {hu(-_NMS['pjm_room_p50_gw']['2029'], 1)} GW short in {_NMF['PJM']} ({hu(-_NMS['pjm_room_p50_gw']['2030'], 1)} GW in 2030); with {pc(_NMS['late_rates']['tier1_late_share'])} of its new plants a year late (the EIA-860M rate), it is short at P90 from {_NMS['first_summer_short']['PJM']['tier1_late']['p90']}. MISO is {hu(-_NMS['miso_room_p50_gw']['2030'], 1)} GW short in {_NMF['MISO']} (from {_NMS['first_summer_short']['MISO']['nerc']['p90']} at P90) {lb('E')}. PJM{RSQ}s capacity auctions already cleared {hu(_NM['pjm']['auction_short_gw_ucap']['2027/28'], 1)} GW (2027/28) and {hu(_NM['pjm']['auction_short_gw_ucap']['2028/29'], 1)} GW (2028/29) short, on an accredited basis {lb('F')}. PJM{RSQ}s newer lists narrow 2029 but not 2030 (WP91): EIA{RSQ}s October 2026 list adds {hu(_PNL['eia_oct_2026_pjm']['h3']['firm_shared_new_since_2025_mw'] / 1000, 2)} GW of shared-grid firm units for 2029 that were not on its list a year earlier, none of them started, and PJM{RSQ}s expedited track has approved {hu(_PNL['eit']['total_mwc_mw'] / 1000, 2)} GW of capacity rights for 31 July 2029, most of it batteries {lb('F')}. With them PJM is {_pns('listed', '2029')} GW short in 2029 on our P50 path as dated and {_pns('rates', '2029')} GW at the EIA-860M arrival rates, and {_pns('listed', '2030')}{NDASH}{_pns('rates', '2030')} GW short in 2030; it is still short from 2029 at P50 and P90 {lb('E')}. MISO{RSQ}s and SPP{RSQ}s expedited projects are not in NERC{RSQ}s table either (WP92; NERC puts MISO{RSQ}s at over {hu(_NMS['upside_not_in_table_gw']['miso_eras_summer_by_2030'])} GW of summer capacity by 2030): EIA{RSQ}s October 2026 list already holds {hu(_MSL['eia_oct_2026']['MISO']['new_firm_dated_by_july_mw']['2030']['firm'] / 1000, 2)} GW of MISO shared-grid firm units dated by July 2030 that were not on its list a year earlier, and {hu(_MSL['eia_oct_2026']['SPP']['new_firm_dated_by_july_mw']['2030']['firm'] / 1000, 2)} GW in SPP, nearly all gas and most of it not started {lb('F')}. With them MISO has {_msr('MISO', '2030', 'p50')} GW of room in 2030 on our P50 path (NERC as printed: {hu(-_NMS['miso_room_p50_gw']['2030'], 1)} GW short) and is {_msr('MISO', '2030', 'p90', -1)} GW short at P90; SPP has room to 2030 at P50 and P90 {lb('E')}. DOE{RSQ}s emergency orders hold {hu(_DH['held_by_region']['MISO']['summer_mw'] / 1000, 2)} GW of MISO coal and {hu(_DH['held_by_region']['PJM']['summer_mw'] / 1000, 2)} GW in PJM open (summer, EIA); NERC leaves these units out of its resources, and the MISO units are all the MISO coal that EIA{RSQ}s October 2026 list dates to retire in 2026 (WP101) {lb('F')}. Renewed to 2030, the orders cut MISO{RSQ}s 2030 P90 shortfall as dated from {hu(-_DHC['MISO']['as_dated']['room_on_our_path_gw']['2030']['p90'], 1)} to {hu(-_DHC['MISO']['as_dated_held']['room_on_our_path_gw']['2030']['p90'], 1)} GW, but PJM is still {hu(-_DHC['PJM']['as_dated_no_retire']['room_on_our_path_gw']['2030']['p50'], 1)} GW short in 2030 at P50 even with no retirements after summer 2026 {lb('S')}: PJM{RSQ}s gap is load growth, which orders that keep old plants open cannot close {lb('I')}. If PJM and MISO hold all data-center growth from their first short summer, the reconciled chance that chips are the limit falls from {pce(RB['reconciled']['p_chips_bind']['2029'])} to {pce(_NMH['pjm_and_miso']['2029']['reconciled'])} in 2029 and from {pce(RB['reconciled']['p_chips_bind']['2030'])} to {pce(_NMH['pjm_and_miso']['2030']['reconciled'])} in 2030 {lb('S')}.</li>
<li><b>ERCOT.</b> ERCOT’s own monthly count is the weak point: approved large load grew {hu(_EM['summary']['approved_mw']['change'] / 1000, 1)} GW in 2026 and has not moved since July, so ERCOT data centers added {hu(min(_EMC['data_centers_gw_on_approved'][0], _EMC['data_centers_gw_on_drawn'][0]), 1)}{NDASH}{hu(max(_EMC['data_centers_gw_on_approved'][2], _EMC['data_centers_gw_on_drawn'][2]), 1)} GW, below our low end of {hu(_EMO['2026'][0], 1)} GW {lb('I')}. In a copy of the model (not folded in), that takes 2026 power from {hu(_ES['base']['years']['2026']['total_on'][1], 1)} to {hu(_ES['count_2026']['years']['2026']['total_on'][1], 1)} GW and leaves 2027 about where it is. The 2027 ERCOT hookups in our P50 need approvals at {hu(_EMN['p50_x_pace_before_pause'], 1)} times their pace before the pause, and each GW short takes about {hu(_esl(), 0)} points off the 2027 chance that chips are the limit (WP84) {lb('I')}. ERCOT’s own generation does not hold that path back. On its resource list of 30 November 2026, the summer net peak has room for {_egr('2027')} GW of new load in 2027 and {_egr('2028')} GW in 2028 before the margin reaches zero, against our P90 of {hu(_EGM['our_new_load_by_summer_mw']['2027']['p90'] / 1000, 1)} and {hu(_EGM['our_new_load_by_summer_mw']['2028']['p90'] / 1000, 1)} GW. To ERCOT’s {pc(_EGM['reference_margins']['now'], 2)} reference margin the room is {_egr('2027', 'reference_now')} GW in 2027, which {_egc('2027')}, and {_egr('2028', 'reference_now')} GW in 2028, which {_egc('2028')}. ERCOT has published no reserve margin since December 2025; its next report is due in May 2027 (WP85) {lb('E')}. ERCOT’s monthly interconnection reports add the supply pipeline: of {hu(_GIM['gas_queue_mw'] / 1000, 1)} GW of gas in its queue in November 2026, {hu(_GIM['gas_ia_mw'] / 1000, 1)} GW has a signed agreement and {hu(_GIM['gas_ia_with_financial_security_mw'] / 1000, 1)} GW has financial security, and {pc(_GIF['share']['listed_later'])} of last year’s signed MW due within the year moved to a later date (median {hu(_GIF['later_median_months_mw_weighted'], 0)} months) {lb('F')}. On last year’s drift in ERCOT’s list, the room to the reference margin about equals our P50 in 2028 and 2029 and is {_gis30()} GW short of it in 2030; a zero margin still covers our P90 to 2030 (WP86) {lb('E')}. NERC{RSQ}s 2025 margins for ERCOT assume that most new large load curtails at the summer peak; with no curtailment, the 2028 margin is {pc(_NMS['ercot_margin_no_curtailment']['2028'], 1)} {lb('E')}.</li>
<li><b>SERC, SPP and the West.</b> NERC’s forecasts of peak demand by area (January 2026) leave room for the grid line in every region: in SERC, SPP and the West, which have no dated load list, our grid numbers need {pc(_NCU['share_needed'])} of NERC’s growth in all loads for 2027 {lb('E')}. If data centers are only half of that growth, 2027 power falls by {hu(_NC['bear']['cuts']['2027']['cut_gw'], 1)} GW and the reconciled chance that chips are the limit falls from {pce(RB['reconciled']['p_chips_bind']['2027'])} to {pce(_NCB['nerc_dc_half']['2027']['reconciled'])}; power stays above the break-even {lb('I')}. NERC{RSQ}s resource lists keep room there to 2030: with New York{NDASH}New England, together {hu(_NMS['room_outside_pjm_miso_ercot_p50_gw']['2027'], 1)} GW in 2027 and {hu(_NMS['room_outside_pjm_miso_ercot_p50_gw']['2030'], 1)} GW in 2030 on our P50 path; SPP is short only at P90 in {_NMS['first_summer_short']['SPP']['nerc']['p90']} {lb('E')}. There the hookup work (substations, lines, queues) limits our path, not plants; SERC-East plans to a 22% winter reserve margin that the summer numbers do not show {lb('I')}.</li>
</ul>"""


def wp32_block():
    """Two more power links as side checks: standby generators and gas (WP32)."""
    b27, b26 = SB["by_year"]["2027"], SB["by_year"]["2026"]
    g, ck, st = GS["by_year"], GS["checks"], GS["steo_2026_12"]
    jt = GS["jupiter_slip_test"]["2027"]
    be = EV27["breakeven"]["power_switched_on_gw"]
    gm = R["memo"]["standby_gensets"]                     # the generator-set makers in the rent model (WP36)
    gck = gm["check_supply_vs_need_2026_2028_gw"]
    gcv = [v for v in gck["us_cover_at_which_supply_meets_need_p50"].values()]
    gsh = {c["id"]: c for c in SK["cases"]}["standby_half"]
    return f"""
<h3>Two more power links: standby generators and gas</h3>
<p>Neither caps 2027 at today{RSQ}s designs, but each has a tail that could {lb('E')}: a rule on backup for standby sets, and pipelines in the Southwest for gas. Both are side checks: they read the model and change no output.</p>
<ul>
<li><b>Standby generators.</b> US makers ship {hu(b27['supply_us_gw'][1], 1)} GW of sets in 2027 against {hu(b27['need_us_gw']['base'][1], 1)} GW of need ({hu(b27['ratio_us']['base'][1], 2)}{TIMES}; short in {pc(b27['p_short_us']['base'])} of runs). The AI build rests on low backup cover: about 0.35 MW of sets per MW on AI halls on the grid, against 1.15 on other halls. Sets run short above a cover of {hu(SB['cover_at_which_us_supply_meets_need']['2027'][1], 2)}: under grid rules (0.5{NDASH}0.8) in {pc(b27['p_short_us']['grid_rules'])} of 2027 runs, and at one-to-one cover in {pc(b27['p_short_us']['full_backup'])}, with about {hu(b27['ai_grid_gw_waiting_for_sets']['full_backup']['p50'], 1)} GW of 2027 AI grid power waiting for sets {lb('E')}. Cummins, Caterpillar, mtu and Generac earn the rent if cover goes up {lb('I')}.</li>
<li><b>PJM already uses the sets.</b> DOE gave PJM {NUMW[PB['doe_orders_pjm_2026']['count']]} emergency orders in 2026, in force on {PB['doe_orders_pjm_2026']['days_in_force']} days, that let it call on backup generators at data centers before rolling blackouts; DOE counts more than {PB['doe_unused_backup_gw_us']} GW of unused backup generation in the US {lb('F')}. If new PJM load must bring one-to-one backup from mid-2027 (PJM asks for a firm curtail-or-backup tool), US sets run short in {pc(PB['cases']['pjm_one_to_one']['by_year']['2027']['p_short_us'])} of 2027 runs and {pc(PB['cases']['pjm_one_to_one']['by_year']['2028']['p_short_us'])} of 2028 runs, against {pc(PB['base']['2027']['p_short_us'])} and {pc(PB['base']['2028']['p_short_us'])}, and the makers{RSQ} 2028 data-center rent rises from ${hu(gm['forward_data_center_b']['base']['2028']['data_center_rent_b'][1], 1)}B to ${hu(gm['forward_data_center_b']['pjm_one_to_one']['2028']['data_center_rent_b'][1], 1)}B {lb('E')}. With grid-rule cover (0.5{NDASH}0.8) in PJM only, they run short in {pc(PB['cases']['pjm_grid_rules']['by_year']['2028']['p_short_us'])} of 2028 runs. Chips still bind: at the P50 no AI power waits for sets in 2027 and {hu(PB['cases']['pjm_one_to_one']['by_year']['2028']['ai_grid_gw_waiting_for_sets']['p50'], 1)} GW waits in 2028 {lb('E')}.</li>
<li><b>PJM{RSQ}s filings and the permits.</b> PJM filed ride-through rules and interruptible interim services with FERC on 16 November 2026; on 22 July 2026 about {hu(max(e['mw'] for e in PB['wp44']['pjm_load_transfer_events']) / 1000, 1)} GW of data-center load in PJM moved to on-site generators in one grid disturbance {lb('F')}. If the rule starts with the filed services on 16 March 2027, one-to-one cover leaves US sets short in {pc(PB['wp44']['sensitivities']['services_from_2027_03_16']['cases']['pjm_one_to_one']['by_year']['2027']['p_short_us'])} of 2027 runs, against {pc(PB['cases']['pjm_one_to_one']['by_year']['2027']['p_short_us'])} {lb('E')}. Under EPA{RSQ}s 2025 reading, emergency sets in PJM cannot run for demand response {lb('F')}, and Virginia asks Tier 4-equivalent limits on permits applied for from 1 July 2026 {lb('Fs')}. Tier 4 controls add about ${hu(PB['wp44']['tier4_aftertreatment']['usd_per_kw'][1])} per kW, {pc(PB['wp44']['tier4_aftertreatment']['share_of_p50_set_price'][1])} of a set{RSQ}s price {lb('E')}, which favors makers with Tier 4 lines, gas engines and batteries {lb('I')}.</li>
<li><b>Who earns it now.</b> Caterpillar, Cummins, Rolls-Royce mtu and Generac earn about ${hu(gm['rent_now_b'][1], 1)}B a year above a normal margin (${hu(gm['rent_now_b'][0], 1)}{NDASH}{hu(gm['rent_now_b'][2], 1)}B), ${hu(gm['data_center_part_b'][1], 1)}B of it on data-center sales: about {pc(gm['p50_against_power_side_rent_now'])} of the power side{RSQ}s rent {lb('E')}. Their order books, full into 2028, fit a higher cover than our base: all makers{RSQ} output over 2026{NDASH}2028 is {hu(gck['supply_over_need']['base'], 2)}{TIMES} the need at the base cover, and US supply meets need only at a cover of {hu(min(gcv), 2)}{NDASH}{hu(max(gcv), 2)}. Either buyers keep more cover (half cover takes 2027 to {pc(gsh['2027']['base_p'])}) or they order ahead of need, and the makers face an order gap in 2028 {lb('I')}. The test is their Q4 2026 results, late January to late February 2027.</li>
<li><b>Gas.</b> AI halls burn {hu(g['2027']['gas_total_bcfd'][1], 1)} Bcf/d more in 2027 than in 2025, and {hu(g['2030']['gas_total_bcfd'][1], 1)} Bcf/d more by 2030 {lb('E')}. The 2027 growth ({hu(ck['ai_gas_growth_2027_bcfd'][1], 1)} Bcf/d) is {pc(ck['share_of_eia_2027_dry_production_growth'][1])} of EIA{RSQ}s growth in dry output, and EIA sees Henry Hub at ${hu(st['henry_hub_spot']['2027'], 2)} in 2027: not a national limit {lb('F')} {lb('E')}. New Mexico and Arizona are short of pipeline capacity until Q4 2029 {lb('Fs')}.</li>
<li><b>What EIA does not carry.</b> EIA{RSQ}s December 2026 outlook grows 2027 electricity sales by {hu(st['electricity_sales_growth_twh']['2027'], 1)} TWh and keeps gas burn for power flat, against {hu(ck['grid_ai_energy_growth_2027_twh'][1])} TWh of grid energy for our AI halls alone. Either EIA is low or our grid path is high; EIA{RSQ}s monthly sales for 2027 will tell {lb('I')}.</li>
<li><b>Bear case.</b> Project Jupiter (New Mexico) slips to 2029 for lack of gas: 2027 power falls {hu(jt['load_lost_gw'][0], 1)}{NDASH}{hu(jt['load_lost_gw'][1], 1)} GW, to {hu(jt['total_on_after_gw'][0], 1)}{NDASH}{hu(jt['total_on_after_gw'][1], 1)} GW, still above the break-even of {hu(be, 1)} GW {lb('I')}.</li>
</ul>
<p class="note">Source: <code>supply/standby/build_standby.py</code> and <code>supply/gas/build_gas.py</code> (40,000 draws each) on maker disclosures, EIA{RSQ}s Short-Term Energy Outlook of December 2026 and the model outputs. The PJM rule: <code>supply/standby/pjm_backup_check.py</code> on the same draws, with DOE{RSQ}s orders and PJM{RSQ}s emergency procedure (WP43), PJM{RSQ}s FERC filings of 16 November 2026 and the permit rules (WP44). In the doc: the supply tab{RSQ}s section {LDQ}Standby generators and gas for AI power (WP32){RDQ}; the makers{RSQ} rent: <code>supply/rent/build_rent.py</code> (memo row) and the rent tab{RSQ}s section {LDQ}Generator-set makers, outside the pool (WP36){RDQ}.</p>"""


def wp151_items():
    """State orders on new large loads and the state sessions of 2027 (WP151, work-plan row 150 (c)): two bullets of the
    moratorium section. Facts come from the block state_orders of the screen inputs; our own exposure comes from the site
    ledger and the stored Texas cases. Every sentence that depends on a state of the data is guarded by an assert."""
    pj, gs, ss = SO["pjm_states"], SO["goldman"], SO["sessions_2027"]
    assert pj["hold_on_record_after_the_auction"] is False, "a state hold is on record: write the sentence for that state"
    assert pj["monitor_call"]["date"] == R30["date"], "the monitor's call is no longer of the auction's day: check the sentence"
    de = pj["delaware"]
    assert de["status"].startswith("no final order found"), "Delaware's docket has an order: write the sentence for that state"
    _led = json.dumps([EV27["onsite_rows"], EV28["onsite_rows"], SL["lines"]])
    assert "Delaware" not in _led and '"DE"' not in _led, "the ledger has a Delaware row: the sentence is wrong"
    a = (f"<li><b>State orders in PJM (check of {iso_long(SO['as_of'])}).</b> Our searches found no state order that holds new large loads "
         f"after PJM{RSQ}s auction cleared {hu(R30['short_gw'], 1)} GW short {lb('Fs')}. PJM{RSQ}s market monitor called on {iso_long(pj['monitor_call']['date'])} "
         f"for a halt to new data-center hookups that cannot be served reliably {lb('Fs')}. The call has no force alone: FERC denied the monitor{RSQ}s "
         f"complaint on the same question on {iso_long(pj['ferc_order']['date'])}, because it did not show that PJM breaks its tariff or a rule, and "
         f"FERC said that the denial is unrelated to the gravity of the issue {lb('F')}. So a hold needs a PJM filing that FERC accepts, or an order "
         f"of a state {lb('I')}. The one state pause that the searches found in PJM is Delaware{RSQ}s of {MONTHS[int(de['order_date'][5:7]) - 1]} "
         f"{de['order_date'][:4]}: no new load of {de['threshold_mw']} MW or more in one utility{RSQ}s area until a large-load tariff is in place, and no "
         f"final order was found {lb('Fs')}; the site ledger has no Delaware site.</li>")
    tx = ss["texas"]
    assert gs["states_named"] == ["Texas", "Georgia", "Michigan"] and gs["texas_share_text"] == "about a quarter"
    assert any(r[0] == iso_long(tx["session"]["to"]) and r[1].startswith("Texas legislative session ends") for r in CATALYSTS), "the tracker's session row moved"
    serc = EV28["grid_by_region"]["SERC"]
    m = re.search(r"quarterly large-load report of (\d{4}-\d{2}-\d{2}) expects its committed customers to draw ([\d,]+) MW by the winter of 2028/29; "
                  r"projects that broke ground are ([\d,]+) MW of it", serc["note"])
    assert m and serc["note"].startswith("Georgia Power's quarterly large-load report"), "the Southeast note of the site ledger changed: read it again"
    ga_all, ga_built = int(m.group(2).replace(",", "")), int(m.group(3).replace(",", ""))
    ga_left = Decimal(ga_built) / 1000 - Decimal(str(serc["model_2027_gw"]))      # after the model's whole 2027 Southeast number (the ledger's bridge)
    assert ga_built < ga_all and ga_left > Decimal(str(serc["model_gw"][1])), "the Georgia sentence says 'above the model's 2028 number'"
    nm = {y: [r for r in ev["onsite_rows"] if r.get("state") == "NM"] for y, ev in (("2027", EV27), ("2028", EV28))}
    assert all(len(v) == 1 and "Jupiter" in v[0]["project"] for v in nm.values()), "the New Mexico rows are no longer one project"
    assert any(c["id"] == "jupiter" for c in SK["cases"]), "the shock ladder has no rung for that project's slip"
    b = (f"<li><b>State sessions in 2027: Texas, Georgia and Michigan.</b> Secondary reports of a Goldman Sachs note put about "
         f"{pc(gs['share_likely_to_tighten'])} of planned US capacity in states that are likely to tighten data-center rules, with Texas alone "
         f"{gs['texas_share_text']}; the note expects temporary pauses in {gs['states_named'][0]}, {gs['states_named'][1]} and {gs['states_named'][2]} "
         f"that leave most projects with permits alone {lb('Fs')}. That is close to our Texas weight, {pcr(_TX8['share'], _TX8['share_high'])} of the "
         f"2028 number (SemiAnalysis: about {pc(_TX8['semianalysis_share'])}), and it puts the risk on projects that file now for 2028 and later {lb('I')}. "
         f"Texas: most bills filed for the session, which ends on {iso_long(tx['session']['to'])}, would take effect on {iso_long(tx['most_bills_effective'])} "
         f"{lb('Fs')}; the stored cases bound a stop there: a permit stop takes the reconciled chance that chips are the limit in 2028 from "
         f"{pce(_txr('base'))} to {pce(_txr('texas_permit_stop'))}, and no new Texas power in 2028 takes it to "
         f"{pcr(_txr('no_new_texas_power_pro_rata'), _txr('no_new_texas_power_texas_sites'))} {lb('E')}. Georgia: projects that broke ground are "
         f"{ga_built:,} MW of the {ga_all:,} MW that Georgia Power{RSQ}s committed customers draw by the winter of 2028/29 (its report of {iso_long(m.group(1))}) "
         f"{lb('Fs')}; after the model{RSQ}s whole 2027 Southeast number ({hu(serc['model_2027_gw'], 1)} GW) that leaves {hu(ga_left, 1)} GW, above the "
         f"model{RSQ}s {hu(serc['model_gw'][1], 1)} GW for 2028, so a pause that spares projects under construction does not cut our 2028 number {lb('I')}. "
         f"Michigan has no state line in the ledger, and a pause in all three states at once is not yet a case in the shock ladder (open). "
         f"New Mexico{RSQ}s session takes up a moratorium bill {lb('Fs')}; our New Mexico rows are one project, {nm['2027'][0]['nameplate_2027_mw']:,} MW of "
         f"on-site nameplate in 2027 and {nm['2028'][0]['nameplate_2028_mw']:,} MW in 2028, and its slip is already a rung of the ladder {lb('E')}.</li>")
    return a + "\n" + b


def wp33_block():
    """Local moratoriums on the model's draws, China's mineral deadlines and four more links (WP33)."""
    M = SC["moratoria"]; cs = {c["id"]: c for c in M["cases"]}
    b, s, j, ry = cs["base"], cs["sa_all_2027"], cs["sa_and_jupiter_2027"], cs["rystad_into_2028"]
    room = M["room_gw"]; fac = room["2027"]["sa_count_facility_gw"]
    w28 = D["wafers"]["share_of_2028_growth_installed_by_end_2027"]          # P10/P50/P90 share of 2028 growth already in by end-2027
    cn = {c["case"]: c for c in A["tornado"]}["china_reopens"]             # WS12 China case (China buys US chips again)
    assert {r["id"] for r in SC["screen"]} >= {"chip_tools", "us_export_package"}, "run supply/screen/build_screen.py (WP122 rows)"
    return f"""
<h3>A new risk to the call: local moratoriums</h3>
<p>SemiAnalysis counts {hu(M['sa_delayed_it_gw']['value'], 1)} GW of US IT capacity delayed by local moratoriums and New York{RSQ}s order {lb('Fs')}. That is {hu(fac[0], 1)}{NDASH}{hu(fac[2], 1)} GW of facility power, against {hu(room['2027']['to_half_bar_gw'], 1)} GW of room in 2027 before chips stop binding in half of the runs {lb('E')}. The larger risk sits in 2028: moratoriums freeze new applications, and 2028 projects file now {lb('I')}.</p>
<ul>
<li><b>On the model{RSQ}s draws.</b> If all of the count was due in 2027, 2027 power is {hu(s['2027']['total_on'][1], 1)} GW and chips bind in {pc(s['2027']['base_p'])} of runs (was {pc(b['2027']['base_p'])}), {pc(s['2027']['reconciled'])} reconciled (was {pc(b['2027']['reconciled'])}). With the Jupiter slip as well, 2027 power is {hu(j['2027']['total_on'][1], 1)} GW, just above the break-even of {hu(M['bars_gw']['2027']['simple'], 1)} GW {lb('E')}.</li>
<li><b>Rystad{RSQ}s long case.</b> If moratoriums run into 2028 (about 12 GW delayed), 2028 power is {hu(ry['2028']['total_on'][1], 1)} GW and chips bind in {pc(ry['2028']['base_p'])} of runs (was {pc(b['2028']['base_p'])}), {pc(ry['2028']['reconciled'])} reconciled. 2027 falls to {pc(ry['2027']['base_p'])}, because chips shipped late in 2027 go live on power switched on early in 2028 {lb('E')}.</li>
{wp151_items()}
<li><b>China{RSQ}s mineral deadlines.</b> The suspension of the October 2025 rare-earth controls ends on 10 January 2027, and that of the ban on US-bound gallium, germanium and antimony on 27 January 2027 {lb('Fs')}. In November the first US-bound gallium since June 2023 shipped: 505 kg, about 2% of the gallium metal the US imported in 2025 {lb('Fs')}. So licenses can flow, but so far at a small volume {lb('I')}. Yttrium, the base of turbine-blade coatings, is short now. A lapse hits cooling gear, optics, GaN power parts and turbine coatings, mostly for 2028{NDASH}2030 {lb('I')}.</li>
<li><b>Five more links screened.</b> HBM TC bonders (no shortage found), 800 V DC power gear (Kyber racks slipped to 2028), PCB and laminate (tight until H2 2027), InP lasers (short now; a Chinese substrate maker adds 240,000 wafers a year from 1Q27 and plans 750,000) and high-capacitance MLCCs for AI servers (short in 1Q27{NDASH}2Q27, and Murata sees no new capacity before 2028; Murata, Samsung Electro-Mechanics and Yageo earn the rent; WP50{NDASH}WP51) do not change the 2027 power number {lb('I')}.</li>
<li><b>Chip tools and the US export package (WP122).</b> Short parts for chip tools, mass flow controllers above all, can slip tool deliveries from January 2027, and ASML says its planned capacity falls short of orders in 2027 and 2028 {lb('F')}. 2027 memory output comes mostly from tools already in, so the risk falls on the 2028 memory adds: {pcr(1 - w28[2], 1 - w28[0])} of 2028 DRAM wafer growth needs tools installed during 2028, and with no 2028 adds standard DRAM is short in {pc(D['sufficiency']['if_no_2028_adds']['p_short'])} of 2028 draws (against {pc(D['sufficiency']['p_short']['2028'])}) {lb('E')}. At 12-high stacks, 2028 HBM still covers {hu(HBB['check_2028']['gw_cap_if_12hi_kept_p10_p50_p90'][1])} GW of chips at the P50, above every global chip path of the reconciliation, and with no 2028 adds the memory model keeps HBM’s wafers and cuts standard DRAM {lb('E')}. So the shortage keeps memory tight for longer, and it cuts the AI GW only if a slip also hits HBM’s own steps, such as TSV etch and stacking {lb('I')}. If it does, and HBM gets no new wafers in 2028, the count falls to {hu(HSC['cases']['no_wafers']['gw_cap_12hi_p10_p50_p90'][1], 1)} GW at the P50 (WP123): still above our 2028 path in {pc(1 - HSC['cases']['no_wafers']['p_cap_below_path']['ours'], 1)} of draws, but below the money {TIMES}1.3 and at-capacity paths in {pc(HSC['cases']['no_wafers']['p_cap_below_path']['money_x1_3'], 1)} and {pc(HSC['cases']['no_wafers']['p_cap_below_path']['at_capacity'], 1)}, which can only move 2028 further toward chips {lb('E')}. In the model{RSQ}s own draws that move is small: the reconciled 2028 share goes from {pc(HGR['model_as_stored']['blends']['reconciled']['2028'], 1)} to {pc(HGR['cases']['no_wafers']['rules']['12hi']['blends']['reconciled']['2028'], 1)}, against a bound of {pc(HGR['wp123_bounds_2028']['reconciled'], 1)} (WP124) {lb('E')}. Through the memory balance the same slip lifts the 2029 DRAM price but leaves Micron below 10% a year on our base path (WP125) {lb('E')}. The Senate passed the export-control package on 20 December and the House on 21 December (331–0). It now goes to the president, and it lapses if it is still unsigned when this Congress ends on 3 January. Our path has no China sales of US AI chips, so the law would not move the call. It makes our China case less likely: if China bought US chips again, chips would be the limit in {pc(cn['p_chips_bind_2027'])} and {pc(cn['p_chips_bind_2028'])} of base runs (against {pc(A['call']['2027']['p_chips_bind_base'])} and {pc(A['call']['2028']['p_chips_bind_base'])}) {lb('E')}. ASML (about 20% of its 2026 sales from China) and Nvidia{RSQ}s China upside carry the risk {lb('F')}.</li>
</ul>
<p class="note">Source: <code>supply/screen/build_screen.py</code> (four cases on the gap model{RSQ}s draws in the 20 worlds of the reconciliation) on SemiAnalysis, Rystad, Data Center Watch, Modo Energy and press reports; the chip-tool and export rows (WP122) and the November gallium shipment (WP128) on TrendForce, with <code>supply/dram/out/dram_balance.json</code>, <code>supply/hbm/out/hbm_balance.json</code> and the audit{RSQ}s China case. In the doc: the supply tab{RSQ}s section {LDQ}Local moratoriums, China{RSQ}s mineral deadlines and four more links (WP33){RDQ}.</p>"""


def wp63_block():
    """Fiber, cable and connectivity against the US AI build, 2026-2028 (WP63), and the fiber test inside the gap model's
    own draws in the 20 reconciliation worlds (WP64). A check, not a cap in the gap model."""
    by, cl, co, fm = FB["by_year"], FB["call_link"], FB["cost"], R["memo"]["fiber_makers"]
    u26, u27, u28 = (by[y]["bottom_up"] for y in ("2026", "2027", "2028"))
    t27 = by["2027"]["trendforce_intensity"]
    sc, fw = FB["top_down"]["scale_to_match_trendforce"], fm["forward_data_center_b"]
    cs, b0, wt = FG["cases"], FG["base_reconciled"], FG["weighted"]["reconciled"]
    bo, bq, to, tq = (cs[k]["reconciled"] for k in ("bottom_up|own", "bottom_up|queue", "trendforce_intensity|own",
                                                     "trendforce_intensity|queue"))
    ln = FG["straight_line_read_2027_wp63"]
    wp, pts = cs["bottom_up|own"]["wait_mean_by_chip_path"], cs["bottom_up|own"]["points_by_chip_path"]["2027"]
    r28 = [c["reconciled"]["2028"] for c in cs.values()]
    fair, cor, sw = FG["named_checks"]["fairwater_wisconsin"], FG["named_checks"]["corning"], FG["sweep"]
    gr = cor["growth_fkm_per_accelerator_p50"]
    acc = fair["ours_2026_fkm_per_accelerator"]
    sq, sg_ = sw["turns_2027_to_chips"]["queue"], sw["world_dc_fiber_growth_2027_p50"]
    return f"""
<h3 id="fiber">Fiber, cable and connectivity: short to 2028, and enough to put 2027 near a coin toss (WP63{NDASH}WP64, {AS_OF})</h3>
<p>The world is short of optical fiber to 2028. TrendForce puts the 2026 shortfall at 180 million fiber-km against demand of 577 million, with plants at 92% use, inventory down from four months to one, leading makers booked into 1Q 2027 and spot prices at 2.8{NDASH}5{TIMES} their 2025 level; a new preform line takes 18{NDASH}24 months {lb('F')}. For the US AI build this is a price and lead-time bottleneck now and a real GW risk in 2027{NDASH}2028: run through the gap model{RSQ}s own draws, fiber moves the 2027 reconciled chance that chips are the limit from {pc(b0['2027'])} to about {pc(wt['2027'])}, and 2028 from {pc(b0['2028'])} to about {pc(wt['2028'])} (four cases, weighted) {lb('E')}. It is a check, not a cap in the gap model: the call numbers do not change.</p>
<ul>
<li><b>Fiber per GW, bottom-up.</b> From the optical ports per GW (WS5), fibers per link, link lengths and 1.35{TIMES} for spares and structured cabling, plus 0.8 million fiber-km per GW between sites: {hu(by['2026']['total_m_fkm_per_gw'][1], 2)}, {hu(by['2027']['total_m_fkm_per_gw'][1], 2)} and {hu(by['2028']['total_m_fkm_per_gw'][1], 2)} million fiber-km per GW in 2026, 2027 and 2028 {lb('E')}. The US AI build needs {hu(u27['need_us_ai_m_fkm'][1])} million fiber-km in 2027 ({hu(u27['need_us_ai_m_fkm'][0])}{NDASH}{hu(u27['need_us_ai_m_fkm'][2])}), {pc(u27['us_share_of_non_china_output'][1])} of non-Chinese output ({pc(u26['us_share_of_non_china_output'][1])} in 2026) {lb('E')}.</li>
<li><b>When fiber caps chips.</b> In 2026 the AI build got its fiber at a high price: the reports name telecom and broadband builds that wait, not AI halls that stand idle {lb('I')}. If other users give up about 10 points of share a year from there, as they did in 2026, fiber caps US chips in {pc(u27['p_ceiling_below_chips_us'])} of 2027 draws and {pc(u28['p_ceiling_below_chips_us'])} of 2028 draws, and {hu(cl['bottom_up']['us_gw_cut_mean'], 1)} GW of US chips wait in 2027 on average (P90 {hu(cl['bottom_up']['us_gw_cut_p90'], 1)}) {lb('E')}.</li>
<li><b>Inside the gap model (WP64).</b> Run in all 20 worlds of the reconciliation, with the chips that wait carried into the next year, fiber moves 2027 from {pc(b0['2027'])} to {pc(bo['2027'])} when the shortfall falls on the year{RSQ}s own installs, and {('leaves it at ' + pc(bq['2027'])) if pc(bq['2027']) == pc(b0['2027']) else ('to ' + pc(bq['2027']))} when buyers put this year{RSQ}s halls first and fiber bought ahead for 2028 waits {lb('E')}. WP63{RSQ}s straight line ({pc(ln['bottom_up'])}) read only our chip path, and there it was about right. But fiber caps every chip path, hardest the paths with the most chips: {hu(wp['money_x1_3']['2027'], 1)} and {hu(wp['at_capacity']['2027'], 1)} GW wait on the money {TIMES}1.3 and at-capacity paths, against {hu(wp['ours']['2027'], 1)} GW on ours, and those two paths add {hu(pts['money_x1_3'] + pts['at_capacity'], 1)} points {lb('E')}. 2028 goes to {span_pc(r28)}: the chips that wait arrive, but 2028 owes their fiber and has its own shortfall {lb('E')}. Fiber is booked on the chip side, with the rest of the chip supply chain (cabling is IT spend): a draw where fiber holds chips below power counts as chips binding. Booked as hall fit-out on the power side, the same shortfall would lean the call toward power; the energized GW would not change {lb('I')}.</li>
<li><b>TrendForce{RSQ}s case.</b> TrendForce{RSQ}s data-center shares (18{NDASH}20% of 2026 demand, 30{NDASH}35% in 2027) imply {hu(sc['2026'][1], 1)}{TIMES} our fiber per GW in 2026 and {hu(sc['2027'][1], 1)}{TIMES} in 2027. At those shares fiber caps US chips in {pc(t27['p_ceiling_below_chips_us'])} of 2027 draws and {hu(cl['trendforce_intensity']['us_gw_cut_mean'], 1)} GW wait on average; 2027 goes to {pc(to['2027'])} chips if the shortfall falls on the year{RSQ}s own installs and {pc(tq['2027'])} if fiber bought ahead waits first {lb('E')}. The shares imply fiber per accelerator up {hu(gr['trendforce_case_2026_2027'], 1)}{TIMES} by 2027 and {hu(gr['trendforce_case_2026_2028'], 1)}{TIMES} by 2028, against Corning{RSQ}s 1.3{NDASH}1.5{TIMES} for optical content per GPU by 2028 and our {hu(gr['ours_2026_2028'], 1)}{TIMES}. They likely hold fiber bought ahead, so we weight this case at a quarter {lb('I')}.</li>
<li><b>Named checks on fiber per GW (WP64).</b> Microsoft says its Fairwater site in Wisconsin links hundreds of thousands of GPUs with enough fiber to circle the Earth 4.5 times, about {hu(fair['fiber_km_stated'] / 1000)},000 km {lb('F')}. On our site ledger (442 MW and 176,000 accelerators in 2026) that is {hu(fair['if_strand_km']['fkm_per_accelerator'], 1)} fiber-km per accelerator if it counts strands, or {hu(fair['if_cable_km_8_fibers']['fkm_per_accelerator'], 1)}{NDASH}{hu(fair['if_cable_km_16_fibers']['fkm_per_accelerator'], 1)} if it counts cables of 8{NDASH}16 fibers, against our {hu(acc[0], 1)}{NDASH}{hu(acc[2], 1)} (P10{NDASH}P90) {lb('I')}. Corning models about 16 fibers per GPU for scale-out {lb('Fs')}; our links give about {cor['ours_fibers_per_accelerator_without_spares']['2026'][1]} per accelerator for scale-out, front-end and storage together. The checks bracket our fiber per GW; they do not narrow it {lb('I')}.</li>
<li><b>Lead times move GW between years.</b> Large buyers wait about 20 weeks for cable and smaller buyers up to a year {lb('F')}. The GW that slip out of 2027 are about the GW that slip in from 2026 (net {hu(cl['net_slip_2027_us_gw'][1], 1)} GW) {lb('E')}.</li>
<li><b>Price does not stop builds.</b> Fiber and connectivity cost about ${hu(co['2027']['per_gw_b'][1], 2)}B per GW in 2027, {pc(co['2027']['share_of_it_price_per_gw'][1], 1)} of the IT price; bare fiber at 5{TIMES} and connectivity at +30% add about {pc(co['2027']['shock_extra_share_of_it_price'][1], 1)} {lb('E')}. Corning{RSQ}s Enterprise sales alone run at {hu(FB['corning_check']['corning_enterprise_over_our_2026_market_p50'], 2)}{TIMES} our 2026 market, so our dollars per GW are likely low {lb('I')}.</li>
<li><b>Who earns it.</b> Corning, Fujikura and Prysmian earn about ${hu(fm['rent_now_b'][1], 1)}B a year above a normal margin (${hu(fm['rent_now_b'][0], 1)}{NDASH}{hu(fm['rent_now_b'][2], 1)}B), ${hu(fm['data_center_part_b'][1], 1)}B of it on data-center sales. On the base path the data-center part rises to ${hu(fw['base']['2027']['data_center_rent_b'][1], 1)}B in 2027 and ${hu(fw['base']['2028']['data_center_rent_b'][1], 1)}B in 2028 (${hu(fw['trendforce']['2028']['data_center_rent_b'][1], 1)}B at TrendForce{RSQ}s shares) {lb('E')}. It is a memo row, outside the pool. The bear case for the makers: fewer spare fibers per trunk, more copper, higher lane rates and new preform lines from 2028 {lb('I')}.</li>
<li><b>What to watch.</b> The growth of data-center fiber demand in 2027 (TrendForce, CRU): if buyers put this year{RSQ}s halls first, 2027 turns to chips when it reaches about {hu(sq['world_dc_fiber_growth_2027_p50'], 2)}{TIMES} (our path {hu(sg_['ours'], 2)}{TIMES}; TrendForce{RSQ}s shares {hu(sg_['trendforce'], 2)}{TIMES}); if the shortfall falls on the year{RSQ}s own installs, 2027 has turned already on our path. Preform and draw starts: more than about 15% a year of new output turns the market from short to tight. Corning{RSQ}s Optical Communications margin (Q4 results, late January 2027) and Fujikura{RSQ}s operating margin: a fall while volumes grow means the rent passes to buyers {lb('I')}.</li>
</ul>
<p class="note">Source: <code>supply/optics/fiber_check.py</code> (200,000 draws) and <code>supply/optics/fiber_gap_run.py</code> (WP64: the gap model{RSQ}s 200,000 draws in the 20 worlds of the reconciliation) on TrendForce (19 October 2026), Tom{RSQ}s Hardware (16 May 2026, and on Microsoft{RSQ}s Fairwater site), Converge Digest (Corning{RSQ}s fibers per GPU), the Nvidia{NDASH}Corning, Corning{NDASH}Meta and Corning{NDASH}Amazon releases, Corning{RSQ}s and Prysmian{RSQ}s Q3 2026 results, Fujikura{RSQ}s first half and forecast, CRU, Huatai (through SCMP), Lumen and Microsoft. The makers{RSQ} rent: <code>supply/rent/build_rent.py</code> (memo row). In the doc: the supply tab{RSQ}s section {LDQ}Fiber, cable and connectivity: short to 2028, and enough to put 2027 near a coin toss (WP63, WP64){RDQ} and the rent tab{RSQ}s section {LDQ}Fiber, cable and connectivity makers, outside the pool (WP63){RDQ}.</p>"""

def wp34_block():
    """Shock ladder: named power shocks alone and together against the 2027 and 2028 room (WP34; PJM cases, WP35; Northern Virginia hold, WP42)."""
    cs = {c["id"]: c for c in SK["cases"]}
    b, ju, sh, ry, sa, b27, sf, b28 = (cs[k] for k in ("base", "jupiter", "standby_half", "rystad", "sa",
                                                     "bear_2027", "standby_full", "bear_2028"))
    pj, pjl, h28, nv = (cs[k] for k in ("pjm_hold", "pjm_hold_likely", "holds_2028", "nova_hold"))
    room, bars = SK["room_gw"], SK["bars_gw"]
    short = {"base": "Base (no cut)", "jupiter": "Jupiter slips a year", "standby_half": "Generator cover at half of load",
             "sa": "SemiAnalysis moratorium count", "rystad": "Rystad: moratoriums into 2028",
             "bear_2027": "SemiAnalysis + Jupiter + half cover", "bear_2028": "Rystad + Jupiter + half cover",
             "standby_full": "Full generator cover (tail)", "pjm_hold": "PJM states hold 2028 hookups",
             "pjm_hold_likely": "PJM hold + Jupiter + half cover", "holds_2028": "PJM hold + ERCOT pause (2028)",
             "nova_hold": "Northern Virginia holds hookups, 2027-2028"}

    def yr(c, y):
        d = c[y]
        return [hu(d["cut_gw"], 1), hu(d["total_on"][1], 1), f"{pc(d['base_p'])} ({pc(d['reconciled'])})"]

    rows = [[E(short[c["id"]])] + yr(c, "2027") + yr(c, "2028") for c in (b, ju, sh, sa, ry, pj, nv, b27, b28, pjl, h28, sf)]
    t = keep(table(["Shock", "2027 cut, GW", "2027 power on, GW", "2027 chips bind", "2028 cut, GW",
                    "2028 power on, GW", "2028 chips bind"], rows, num=(1, 2, 3, 4, 5, 6)))
    tx = {c["id"]: c for c in SK["texas_2028"]}["no_new_texas_power_pro_rata"]["2028"]
    return f"""
<h3>Shocks that land together</h3>
<p>No likely shock flips 2027 on its own, except Rystad{RSQ}s freeze into 2028; two or three together do {lb('E')}. The room before chips stop binding in half of the runs is {hu(room['2027']['to_half_bar_gw'], 1)} GW in 2027 and {hu(room['2028']['to_half_bar_gw'], 1)} GW in 2028. The shocks are not exclusive: the same year can have a moratorium count, a gas-limited Jupiter and a backup rule.</p>
{t}
<p class="note">Chips bind = share of the base runs in which chips, not power, set US additions; in brackets, the reconciled weights. Power on = P50 of US facility GW switched on.</p>
<ul>
<li><b>One shock at a time.</b> SemiAnalysis{RSQ}s count ({hu(sa['2027']['cut_gw'], 1)} GW) and generator cover at half of load ({hu(sh['2027']['cut_gw'], 1)} GW) take 2027 to a coin flip ({pc(sa['2027']['base_p'])} and {pc(sh['2027']['base_p'])}; base {pc(b['2027']['base_p'])}). Rystad{RSQ}s freeze flips 2027 alone ({pc(ry['2027']['base_p'])}), because it also cuts the power switched on early in 2028 that takes late-2027 chips {lb('E')}.</li>
<li><b>Shocks together.</b> SemiAnalysis{RSQ}s count, the Jupiter slip and half cover cut {hu(b27['2027']['cut_gw'], 1)} GW: 2027 power is {hu(b27['2027']['total_on'][1], 1)} GW, under the {hu(bars['2027']['simple'], 1)} GW break-even, and chips bind in {pc(b27['2027']['base_p'])} of runs ({pc(b27['2027']['reconciled'])} reconciled). Rystad{RSQ}s freeze with the Jupiter slip and half cover takes 2028 to {pc(b28['2028']['base_p'])} ({pc(b28['2028']['reconciled'])}) {lb('E')}. The cuts are added, so the combinations are upper bounds.</li>
<li><b>2028.</b> No single shock flips 2028 in the base runs; Texas with no new power in 2028 (WP12) gives {pc(tx['base_p'])}. Full generator cover ({hu(sf['2027']['cut_gw'], 1)} GW in 2027, {hu(sf['2028']['cut_gw'], 1)} GW in 2028) is the tail and the largest single lever {lb('I')}.</li>
<li><b>PJM{RSQ}s shortfall and FERC{RSQ}s orders.</b> FERC rejected PJM{RSQ}s plan to curtail new large loads first (9 October 2026) and left the curtailment order to the states, so PJM hookups go on; PJM is more than 6.8 GW short from June 2027, and the 2027 risk is emergency cuts at sites already on {lb('F')}. If PJM states hold 2028 hookups to 1-in-10 (CRA{RSQ}s smallest gap, {hu(pj['2028']['cut_gw'], 1)} GW), chips still bind in {pc(pj['2028']['base_p'])} of 2028 runs ({pc(pj['2028']['reconciled'])} reconciled); with WP12{RSQ}s ERCOT pause, {pc(h28['2028']['base_p'])} ({pc(h28['2028']['reconciled'])}) {lb('E')}. PJM{RSQ}s operations chief now warns of controlled outages from as early as summer 2027 in parts of Maryland, DC and Northern Virginia (16 December 2026) {lb('F')}. Northern Virginia is about a fifth of PJM{RSQ}s 2027 data-center growth in our inputs, so a hold on new hookups there through 2028 ({hu(nv['2027']['cut_gw'], 1)} GW in 2027, {hu(nv['2028']['cut_gw'], 1)} GW in 2028) leaves chips binding in {pc(nv['2027']['base_p'])} of 2027 runs and {pc(nv['2028']['base_p'])} of 2028 runs ({pc(nv['2027']['reconciled'])} and {pc(nv['2028']['reconciled'])} reconciled) {lb('E')}.</li>
<li><b>NERC{RSQ}s large-load rules.</b> NERC{RSQ}s first standards for computational loads of 50 MW or more (studies, data and protection) go to FERC by 31 December 2026 {lb('F')}. Not a 2027 limit; a study-time and cost risk for 2028 hookups still in the queue {lb('I')}.</li>
</ul>
<p class="note">Source: <code>supply/screen/build_shocks.py</code> (twelve cases on the gap model{RSQ}s draws in the 20 worlds of the reconciliation, with the install-lag credit; the two Texas cases from WP12) on the WP32 and WP33 outputs, CRA{RSQ}s 2028 gap for PJM, the Dominion-zone utility filings (the Northern Virginia hold), FERC{RSQ}s order in ER26-3515 and NERC{RSQ}s Large Loads Action Plan. In the doc: the main tab{RSQ}s fourth risk and its chart.</p>"""


def sec_links():
    led = {(r["link_id"], r["year"]): r for r in LEDGER}
    rows = []
    for grp, items in LINK_ROWS:
        rows.append(grp)
        for lid, name in items:
            who = next(r["who"] for r in LEDGER if r["link_id"] == lid)
            rows.append([name, E(who)] + [heat_cell(led.get((lid, y))) for y in (2026, 2027, 2028)])
    heat = table(["Link", "Who supplies it", ("2026"), ("2027"), ("2028")], rows, cls="heat",
                 colw=["24%", "34%", "14%", "14%", "14%"])
    heat = heat.replace("<th>2026</th>", '<th class="c">2026</th>').replace("<th>2027</th>", '<th class="c">2027</th>') \
               .replace("<th>2028</th>", '<th class="c">2028</th>')
    wr = who_rows()
    t = table(["Share of runs"] + [n for _, n, _, _ in WHO_PARTS],
              [[(str(yr), "k")] + [pc(d[k], 1) if d[k] > 0 else "–" for k, _, _, _ in WHO_PARTS] for yr, d in wr],
              num=(1, 2, 3, 4, 5))
    p29, p30 = led[("power", 2029)], led[("power", 2030)]
    vlr = {r["id"]: r for r in VLK["runs"]}
    vlf, vfa = vlr["full"], VLK["facility"]
    rmr, rmh, rms = RMC["room"], {h["id"]: h for h in RMC["auction"]["hold_cases"]}["all_2029"], RMC["stored"]
    rsk = {q["id"]: q for q in RSK["rows"]}
    rsk_n = sum(1 for q in RSK["rows"] if q["2029"]["reconciled"] < 0.5 or q["2030"]["reconciled"] < 0.5)
    rsk_top = max(max(q["2029"]["reconciled"], q["2030"]["reconciled"]) for q in RSK["offsets"])
    l27 = {k: led[(k, 2027)]["headroom_ratio_p50"] for k in ("money", "logic", "substrates", "power", "cooling")}
    l28 = {k: led[(k, 2028)]["headroom_ratio_p50"] for k in ("money", "cooling", "logic", "power")}
    return f"""
<section>
{h2('3', 'links', 'Where the bottlenecks are')}
{chain_block()}
<figure class="viz-root">
<p class="ft">The limit moves from power (2026) to no single link (2027) to money (2028)</p>
<p class="fs">Share of model runs in which each link sets US AI additions (weighted view).</p>
{legend([(n, c) for _, n, c, _ in WHO_PARTS])}
{chart_who()}
<figcaption>“Other chip links” = vendor plans, HBM and CoWoS; for 2026 it is all chip supply, which the model does not split by link. For 2029{NDASH}2030 money sets the chip level in every run, because the physical chip ceilings are not built for those years.</figcaption>
</figure>
{t}
<h3>Every link on one scale: supply over demand</h3>
<p class="note pre">Ratio of what the link can supply to what the build asks of it, at P50 {lb('E')}. A link <b>binds</b> at 1.02× or less, or when it sets US additions in 30% or more of runs. It is <b>tight</b> below 1.25×. A dash means that the model has no ceiling for that link and year.
<span class="key" style="background:#1757ac"></span>binds or short <span class="key" style="background:#84b9f3"></span>tight</p>
{heat}
<ul>
<li><b>2026.</b> Only power binds ({hu(led[('power', 2026)]['headroom_ratio_p50'], 2)}×). Transformers and electricians are loose. Memory is short, which raises prices; AI servers are served first, so it does not cap GW.</li>
<li><b>2027.</b> Five links sit within about 12% of demand: money {hu(l27['money'], 2)}×, liquid cooling {hu(l27['cooling'], 2)}×, logic wafers {hu(l27['logic'], 2)}×, substrates {hu(l27['substrates'], 2)}× and power {hu(l27['power'], 2)}×. The link that slips first sets the year. This is why conviction for 2027 is the lowest.</li>
<li><b>2028.</b> Money is at {hu(l28['money'], 2)}×. Every physical link has room: cooling {hu(l28['cooling'], 2)}×, logic {hu(l28['logic'], 2)}×, power {hu(l28['power'], 2)}×.</li>
<li><b>2029{NDASH}2030.</b> Power stays at {hu(p29['headroom_ratio_p50'], 2)}× and {hu(p30['headroom_ratio_p50'], 2)}× of the chips that money can buy. Power is short in {pc(p30['p_supply_below_demand'])} of 2030 runs. PJM{RSQ}s new 765 kV line into Northern Virginia (Valley Link) now arrives in January 2030{NDASH}May 2031, not June 2029, and costs ${hu(vfa['new_musd'] / 1000, 1)}B (2026 dollars) against ${hu(vfa['orig_musd'] / 1000, 1)}B (2024 dollars) {lb('F')}. If all Dominion-zone data-center growth waits for it, power falls by {hu(vlf['2029']['cut_gw'], 1)} GW in 2029 and {hu(vlf['2030']['cut_gw'], 1)} GW in 2030, and chips still bind in {pc(vlf['2029']['base_p'])} and {pc(vlf['2030']['base_p'])} of runs ({pc(vlf['2029']['reconciled'])} and {pc(vlf['2030']['reconciled'])} reconciled) {lb('E')}. The slip moves where campuses go, not the call. The larger signal is cost: it goes to transmission builders, land owners and 765 kV gear makers (WP45) {lb('I')}. The room is narrow in the reconciled view: in the model{RSQ}s own draws, {hu(rmr['y2029']['2029']['base_p']['gw'], 1)} GW of power in 2029 and {hu(rmr['y2030']['2030']['base_p']['gw'], 1)} GW in 2030 can fail to switch on before chips bind in fewer than half of the runs, but only {hu(rmr['y2029']['2029']['reconciled']['gw'], 1)} and {hu(rmr['y2030']['2030']['reconciled']['gw'], 1)} GW in the reconciled view {lb('E')}. PJM{RSQ}s 2029/30 capacity auction cleared {hu(R30['short_gw'], 1)} GW short on 22 December {lb('F')}, about {hu(R30Y['years_of_pjm_dc_growth'], 1)} years of PJM{RSQ}s data-center growth at our P50 {lb('E')}. It moves the call only through holds on new load: if states hold all of PJM{RSQ}s data-center growth for July 2029, chips bind in {pc(rmh['2028']['reconciled'])} of reconciled runs in 2028 ({pc(rms['2028']['reconciled'])} now) and {pc(rmh['2029']['reconciled'])} in 2029 (WP46) {lb('S')}. Of {len(RSK['rows'])} named risks, only on-site power at the outside trackers{RSQ} pace ({pc(rsk['onsite_outside']['2029']['base_p'])} in 2029) and every money input at P90 ({pc(rsk['money_top']['2030']['base_p'])} in 2030) take the model{RSQ}s own draws below half. In the reconciled view {rsk_n} of them take 2029 or 2030 below half, while the {len(RSK['offsets'])} named cases the other way reach {pc(rsk_top)} at most, so the skew is against the call (WP47) {lb('E')}.</li>
</ul>
{wp32_block()}
{wp33_block()}
{wp34_block()}
{wp63_block()}
</section>"""


RENT_LINK_ORDER = [("Memory", "memory", ["memory_dram", "memory_nand", "memory_hbm"]),
                   ("Merchant accelerators", "merchant_gpu", ["nvidia"]),
                   ("Foundry and custom chips", "foundry_custom", ["custom_asic", "tsmc"]),
                   ("Other chip links", "other_chip", ["optics", "substrates", "racks"]),
                   ("Power side", "power_side", ["shells", "labor_contractors", "generation_owners", "turbines",
                                                 "cooling_electrical", "transformers"])]
CASE_NAMES = [("memory_shortage_to_2030", "Makers’ view: the memory shortage lasts to 2030"),
              ("memory_turns_in_4q27", "Memory turns early: contract prices fall from 4Q 2027"),
              ("nvidia_keeps_pricing", "Nvidia holds its margin to 2030"),
              ("tsmc_reprices_twice", "TSMC raises prices again for 2028"),
              ("power_orders_stop_in_2028", "Idle power stops new power-side orders in 2028")]
VALVE_NAMES = [("nvidia_price_minus_10pct", "Nvidia cuts prices by 10%"),
               ("nvidia_excess_margin_to_normal", "Nvidia’s margin goes to normal"),
               ("memory_price_halves", "Memory prices halve"),
               ("nvidia_to_normal_and_memory_halves", "Both")]


def who_short(s):
    """Drop the (measured) and (not measured) notes; the text gives the measured share."""
    return re.sub(r"\s*\((?:not )?measured\)", "", s)


def pcs(x):
    """Percent; one decimal when the share is under 1%."""
    return pc(x, 1) if Decimal(str(x)) < Decimal("0.0095") else pc(x)


def sec_rent():
    P = R["pool"]
    links = {l["id"]: l for l in R["rent_links"]}
    rows = []
    for gname, gid, ids in RENT_LINK_ORDER:
        gp = P["by_group_p50_b"][gid]
        rows.append(f"{gname}: {bne(gp['2026'])} → {bne(gp['2027'])} → {bne(gp['2028'])} → {bne(gp['2030'])} "
                    f"({pcs(P['group_share_p50'][gid]['2026'])} of the pool now, {pcs(P['group_share_p50'][gid]['2030'])} in 2030)")
        for i in ids:
            l = links[i]
            p = l["rent_path_b"]
            now = p["2026"][1]
            x30 = (hu(p["2030"][1] / now, 1) + TIMES) if now > 0 else "–"
            st = l["state_used"]
            rows.append([E(l["name"]), E(who_short(l["who"])),
                         bn(now) if now > 0 else "none", bn(p["2027"][1]) if now > 0 else "none",
                         bn(p["2028"][1]) if now > 0 else "none", bn(p["2030"][1]) if now > 0 else "none", x30,
                         f"{st['2027']} → {st['2028']} → {st['2030']}"])
    tot = P["total_b"]
    rows.append([("<b>Pool</b>", ""), f"P10{NDASH}P90 in 2030: {hu(tot['2030'][0])}{NDASH}{hu(tot['2030'][2])}",
                 f"<b>{hu(tot['2026'][1])}</b>", f"<b>{hu(tot['2027'][1])}</b>", f"<b>{hu(tot['2028'][1])}</b>",
                 f"<b>{hu(tot['2030'][1])}</b>", hu(tot["2030"][1] / tot["2026"][1], 1) + TIMES, ""])
    ia = P["in_ai_bill_b"]
    rows.append(["Of which inside the AI bill", "the rest is paid by buyers of PCs, phones and general servers",
                 hu(ia["2026"][1]), hu(ia["2027"][1]), hu(ia["2028"][1]), hu(ia["2030"][1]),
                 hu(ia["2030"][1] / ia["2026"][1], 1) + TIMES, ""])
    t = table(["Link", "Who", "Now", "2027", "2028", "2030", "2030 over now", "State 2027 → 2028 → 2030"],
              rows, num=(2, 3, 4, 5, 6), colw=["23%", "27%", "7%", "7%", "7%", "7%", "8%", "14%"])
    crow = [["Base case", hu(tot["2027"][1]), hu(tot["2028"][1]), hu(tot["2030"][1]), ""]]
    for cid, cname in CASE_NAMES:
        c = R["cases"][cid]["pool_b"]
        d28 = c["2028"][1] - tot["2028"][1]
        crow.append([cname, hu(c["2027"][1]), hu(c["2028"][1]), hu(c["2030"][1]), sg(d28, 0)])
    tc = table(["Case", "Pool 2027", "2028", "2030", "2028 against base"], crow, num=(1, 2, 3, 4))
    v28, v30 = R["valve"]["2028"], R["valve"]["2030"]
    vrow = [[vn, f"${hu(v28['cases'][vid]['freed_b'])}B", f"{sg(v28['cases'][vid]['extra_us_gw'], 1)} GW",
             pc(v28["cases"][vid]["share_of_gap_closed"]), f"{sg(v30['cases'][vid]['extra_us_gw'], 1)} GW",
             pc(v30["cases"][vid]["share_of_gap_closed"])] for vid, vn in VALVE_NAMES]
    tv = table(["Lever", "Money freed, 2028", "More US capacity, 2028", "Share of the 2028 gap closed",
                "More US capacity, 2030", "Share of the 2030 gap closed"], vrow, num=(1, 2, 3, 4, 5),
               colw=["30%", "13%", "15%", "14%", "14%", "14%"])
    # rent in the four worlds (supply/rent/build_rent.py, key worlds)
    rw = R["worlds"]
    wts = {w: D_(RWW[w]["p_world"]) for w in WORLDS}

    def poolc(pb, y):
        return f"{hue(pb[y][1])} <span class='dimr'>({hue(pb[y][0])}{NDASH}{hue(pb[y][2])})</span>"
    rwr = []
    for w in WORLDS:
        v = RWW[w]
        od = v["orders_deferred_mean_gw"]
        rwr.append([(f"<b>{E(wname(w))}</b>", "kw"), pc(v["p_world"]), MEM_CASE.get(v["memory_case"], v["memory_case"]),
                    f"{hue1(od['2028'])} / {hue1(od['2030'])}", hue(v["pool_b"]["2027"][1]), poolc(v["pool_b"], "2028"),
                    poolc(v["pool_b"], "2030"), pc(chip_share(w))])
    od8 = sum(wts[w] * D_(RWW[w]["orders_deferred_mean_gw"]["2028"]) for w in WORLDS)
    od0 = sum(wts[w] * D_(RWW[w]["orders_deferred_mean_gw"]["2030"]) for w in WORLDS)
    prc, pbs = rw["pool_reconciled_b"], rw["pool_base_b"]
    rwr.append([("<b>Reconciled mix</b>", "kw"), "100%", "by world", f"{hue1(od8)} / {hue1(od0)}", hue(prc["2027"][1]),
                poolc(prc, "2028"), poolc(prc, "2030"), "–"])
    rwr.append([("<b>Base case (the table above)</b>", "kw"), "–", "base case", "–", hue(pbs["2027"][1]),
                poolc(pbs, "2028"), poolc(pbs, "2030"), "–"])
    rwt = table(["World", f"Weight {lb('E')}", "Memory case", "Orders deferred, mean GW: 2028 / 2030", "Pool 2027, P50",
                 "Pool 2028, P50 (P10–P90)", "Pool 2030, P50 (P10–P90)", "Chip side, share of the 2028 pool"],
                rwr, num=(1, 3, 4, 5, 6, 7), cls="stk", colw=["20%", "7%", "12%", "12%", "9%", "15%", "15%", "10%"])

    def spread_share(y):
        pl = {w: D_(RWW[w]["pool_b"][y][1]) for w in WORLDS}
        hi, lo = max(WORLDS, key=lambda w: pl[w]), min(WORLDS, key=lambda w: pl[w])
        mem = {w: D_(RWW[w]["group_p50_b"]["memory"][y]) for w in (hi, lo)}
        return (mem[hi] - mem[lo]) / (pl[hi] - pl[lo])
    grow = [w for w in WORLDS if RWW[w]["pool_b"]["2030"][1] > RWW[w]["pool_b"]["2028"][1]]
    assert len(grow) == 1
    gw_ = grow[0]
    pw28 = {w: RWW[w]["by_side_p50_b"]["power"]["2028"] for w in WORLDS}
    rw_html = f"""<h3>Rent in the four worlds</h3>
<p>{lb('E')} The four worlds of the test against outside reports, run through the rent model on the same draws. Volumes are each world’s P50 paths, less the orders that buyers defer. From 2028, slow power moves the power links one step tighter and the chip links one step looser, and ample money moves the chip links one step tighter. The memory case follows the world.</p>
{rwt}
<ul>
<li>{lb('I')} <b>Memory sets the size of the pool.</b> It makes {pc(spread_share('2028'))} of the gap between the largest and the smallest world in 2028, and {pc(spread_share('2030'))} in 2030.</li>
<li>{lb('I')} <b>Only one world grows after 2028:</b> {E(wname(gw_)[:1].lower() + wname(gw_)[1:])} (${hue(RWW[gw_]['pool_b']['2028'][1])}B in 2028, ${hue(RWW[gw_]['pool_b']['2030'][1])}B in 2030). In the other three the pool falls by 2030.</li>
<li>{lb('I')} <b>The chip side keeps {span_pc([chip_share(w) for w in WORLDS])} of the 2028 pool in every world.</b> Slow power does not move rent from chips to power. The power side builds fewer GW (${span([pw28[w] for w in ('caps_slow', 'ample_slow')])}B of power-side rent in 2028, against ${span([pw28[w] for w in ('caps_arrives', 'ample_arrives')])}B when power arrives), and its rent moves to transformers and contractors, away from shells.</li>
</ul>"""
    ck = R["checks"]
    return f"""
<section>
{h2('4', 'rent', 'Who earns the rent')}
<p><b>The rent pool is ${hu(tot['2026'][1])}B a year now (P10{NDASH}P90 {hu(tot['2026'][0])}{NDASH}{hu(tot['2026'][2])}), peaks near ${hu(tot['2027'][1])}B in 2027{NDASH}2028 and falls to ${hu(tot['2030'][1])}B in 2030 {lb('E')}.</b> Memory is the swing: it is {pc(P['group_share_p50']['memory']['2026'])} of the pool, and the whole range of outcomes for 2028 comes from the memory price.</p>
<figure class="viz-root">
<p class="ft">Memory carries the pool; the foundry, custom-chip and power groups are the ones that grow</p>
<p class="fs">Supplier rent by group, $B a year at P50. Rent = profit above a normal margin.</p>
{legend([(n, c) for _, n, c, _ in RENT_GROUPS])}
{chart_rent()}
<figcaption>Segments are group medians. The label on each column is the median of the total, so the two differ by up to about 1%. Source: supply/rent/build_rent.py and supply/dram/build_dram.py (100,000 draws).</figcaption>
</figure>
<h3>Rent by link, $B a year at P50</h3>
{t}
<ul>
<li>{lb('I')} <b>Chip-side rent inside the AI bill</b> is ${hu(ck['chip_side_rent_in_ai_bill_now_b'][1])}B, {pc(ck['chip_side_rent_in_ai_bill_share_of_ai_it_spend'])} of AI IT spend at the Q3 2026 run rate (${hu(ck['ai_it_spend_q3_2026_run_rate_b'])}B). Nvidia’s excess is {pc(ck['nvidia_excess_share_of_its_revenue'])} of its revenue.</li>
<li>{lb('I')} <b>The power side earns ${bn(ck['power_side_rent_now_b'][1])}B</b>, {pc(ck['power_side_share_of_pool_now'])} of the pool, in the year in which power is the bottleneck. Its prices are regulated, capped, in fixed-price order books or in 10- to 15-year leases.</li>
<li>{lb('E')} <b>{pc(ck['measured_share_of_pool_now'])} of the pool now is measured</b> from reported margins of named companies. The rest is estimated for companies that do not report the segment.</li>
</ul>
{rw_html}
{turbine_street_block()}
{ipp_street_block()}
{nvda_street_block()}
{avgo_street_block()}
{vrt_street_block()}
<h3>What moves the pool</h3>
{tc}
<h3>The price valve: what a fall in chip prices buys when money binds</h3>
<p>In 2028 the buyers’ budgets set the level, and {hu(v28['idle_power_end_gw_p50'])} GW of power has no chips. A lower chip price turns the same budget into more GW {lb('E')}.</p>
{tv}
<p class="note aft">Reading {lb('I')}: suppliers hold the lever that fills the idle power. Equity in chip suppliers and credit on the power side pull in opposite directions when money binds. A buyer with leverage (a hyperscaler with its own chips) gains from both.</p>
</section>"""


def memory_street_block():
    """WP24: Micron and the Korean makers, the Street and the share price against our memory path."""
    mu, kr, va = MS["micron"], MS["korea"], MS["valuation"]
    cs, st = mu["cases"], mu["street_range"]
    cons = next(e for e in mu["street"] if e["who"].startswith("Consensus, normalized"))
    wb = next(e for e in mu["street"] if e["who"] == "Wedbush")
    dr = MS["dram_2028_over_2027_by_case_6dp"]           # WP108: the display twin, rounded once when shown
    e28 = lambda c: cs[c]["fiscal_years"]["FY2028"]["eps"]
    below = lambda c: pc(1 - e28(c) / cons["fy2028"])
    rows = [
        ["Base: TrendForce’s direction (prices fall from 1Q28), our pace", hu(dr["base"], 2),
         f"${hu(e28('base'))} (+{hu((cs['base']['eps_fy2028_over_fy2027'] - 1) * 100)}% on fiscal 2027)",
         f"At the low end; the consensus is about ${hu(cons['fy2028'])}"],
        ["Bear: TrendForce’s bear case (the turn in 4Q27)", hu(dr["bear"], 2), f"${hu(e28('bear'))}", f"{below('bear')} below the consensus"],
        ["Half-price DRAM in 2028 (the size of the GF Securities and Bernstein calls)", hu(dr["half"], 2), f"${hu(e28('half'))}", f"{below('half')} below the consensus"],
        ["Makers’ view: the shortage lasts through 2030 (SK hynix)", hu(dr["makers"], 2), f"${hu(e28('makers'))}",
         f"Above; Wedbush’s ${hu(wb['fy2028'])} needs this case"],
    ]
    t = table([f"Case {lb('E')}", "DRAM price, 2028 average against 2027", "Micron EPS, fiscal 2028 (to August)",
               f"Against the Street (${hu(st['fy2028'][0])}{NDASH}{hu(st['fy2028'][1])})"], rows, num=(1,), colw=["37%", "17%", "20%", "26%"])
    ck, pe = mu["checks_against_reported"], va["pe_on_fy2028_consensus"]
    ie, fall = va["implied_normalized_eps_from_fy2029"], va["implied_fall_from_fy2028_consensus"]
    sf, rr, rw = va["street_fy2030_vs_fy2028"], va["our_memory_rent_2030_vs_2028_micron_mix"], va["our_memory_rent_2030_vs_2028_was_rule"]
    kb = kr["cases"]["base"]
    F = MS["fiscal_2029_2030"]; ep, vps, te = F["our_eps"], F["value_per_share"], F["terminal_eps_at_price"]
    dy = MS["case_prices"]["dram_year_avg_by_case"]; fv = F["our_fy2030_vs_fy2028"]; sfy = F["street_fy2030"]
    ps, dp, mid = F["price_scale_fy2030_for_implied_eps"], F["dram_price_fy2030"], F["share_prices"][1]
    nm = F["eps_at_normal_margins"]; lo = F["lowest_fy2030_op_margin"]
    cn = {"base": "Base: the WS25 balance", "bear": "Bear: the cycle turns in 4Q27", "half": "Half-price DRAM in 2028, then the bear path", "makers": "Makers’ view: short through 2030"}
    rows2 = [[cn[c], hu(dy[c]['2030'], 2), f"${hue(ep[c]['FY2029'])} / ${hue(ep[c]['FY2030'])}", spc(fv[c], 0), f"${hu(vps['normal'][c]['central'])}", f"${hu(vps['hold'][c]['central'])}"]
             for c in ("base", "bear", "half", "makers")]
    rows2.append([f"The Street {lb('Fs')}", "–", f"– / ${hu(sfy['normalized'])}{NDASH}{hu(sfy['gaap'])}", f"{spc(sf['gaap'], 0)} to {spc(sf['normalized'], 0)}", f"Share price ${hu(va['prices'][0])}{NDASH}{hu(va['prices'][-1])}", "–"])
    t2 = table([f"Case {lb('E')}", "DRAM price, 2030 average (3Q26 = 1)", "Micron EPS, fiscal 2029 / 2030", "Fiscal 2030 against fiscal 2028",
                "Value a share if no rent is left after fiscal 2030", "Value a share if the fiscal 2030 EPS holds"], rows2, num=(1, 2, 3, 4, 5), colw=["30%", "12%", "15%", "13%", "15%", "15%"])
    k30 = {c: kr["cases"][c]["2030"]["combined_with_non_memory_krw_t"][1] for c in ("base", "bear")}
    bg, sp, pr, sv = SG["bit_growth"], SG["surplus_2028"], SG["price_2028"], SG["spot_vs_contract"]
    s22 = next(r for r in sp["at_makers_pace"] if abs(r["total_growth"] - 0.22) < 1e-9)
    p22, pbase = pr["avg_2028_over_avg_2027"]["at_makers_pace"][1], pr["avg_2028_over_avg_2027"]["cases"]["base"]
    op22 = SG["operating_profit_2028_standard_dram_vs_base"][1]
    meet = int(_q(Decimal(str(sv["module_spot_that_meets_2027_contract_usd"][1])) / 100, 0)) * 100
    # WP125: the chip-tool slip through the memory balance to Micron (supply/dram/tool_slip_check.py)
    tsc, tmv = TSL["cases"], TSL["micron_moves_vs_stored"]
    tsl = [c for c in tsc if c != "stored"]
    late = [c for c in tsl if tsc[c]["delay_to_2029"]]
    tk0 = lambda c: tsc[c]["micron"]["buyer_return"]["base"]["normal"]
    twk = lambda c: tsc[c]["micron"]["buyer_return_worlds"]["normal"]["weighted_mean"]
    tvl = lambda c: tsc[c]["micron"]["value_per_share_at_10pct"]["base"]["normal"]
    tch = lambda c: tsc[c]["ws25"]["base"]["dram_price_change_vs_year_before_p50"]["2029"]
    tp30 = lambda c: tsc[c]["ws25"]["base"]["dram_price_with_lta_floor_p50"]["2030"]
    p1 = lambda x: pc(x, 2 if (Decimal(str(x)) * 1000) % 1 == Decimal("0.5") else 1)   # one decimal; two on a rounding edge (WP105)
    r1 = lambda v: p1(min(v)) if p1(min(v)) == p1(max(v)) else f"{p1(min(v))[:-1]}{NDASH}{p1(max(v))}"
    assert max(tk0(c) for c in tsl) < 0.10 and all(
        tsc[c]["micron"]["group_at_10pct"]["base"] == tsc["stored"]["micron"]["group_at_10pct"]["base"] for c in tsl)
    # WP150: the group on the four-world return. Below $760.19 it did not change in any slip case; at $698.22 it turns to
    # 'clears' in all four (the four-world return passes 10%), and the makers' case carries the crossing
    tw_up = [c for c in tsl if tsc[c]["micron"]["group_at_10pct"]["worlds_weighted"] != tsc["stored"]["micron"]["group_at_10pct"]["worlds_weighted"]]
    if not tw_up:
        tw_note = ""
    else:
        assert tw_up == tsl and twk("stored") < 0.10 and all(twk(c) >= 0.10 for c in tsl)
        assert all(tsc[c]["micron"]["group_at_10pct"]["worlds_weighted"] == "clears" for c in tsl)
        assert max(tmv[c]["weighted_k0_with_makers_case_as_stored"] for c in tsl) < 0.1015
        tw_note = (f" So in all {['', 'one', 'two', 'three', 'four'][len(tsl)]} cases the four-world return passes the 10% hurdle "
                   f"at this price, and the makers{RSQ} case decides it: without that case{RSQ}s rise the return stays at about "
                   f"10% or below. The group on our base path does not change.")
    # WP126: the 2028 DRAM price response to the chip-tool slip (supply/dram/tool_price_check.py)
    pcs, pmv, pbl = TPC["cases"], TPC["moves_e0"], TPC["memory_tax_channel"]["blends"]
    pcl = [c for c in pcs if c != "stored"]
    pst = pcs["stored"]["micron"]
    pbe = lambda c, e: pcs[c]["by_elasticity"][e]["micron"]
    pk0 = lambda c, e: pbe(c, e)["buyer_return"]["base"]["normal"]
    pep = lambda c, fy: pbe(c, "e0")["eps"]["base"][fy]
    pel, pe0 = TPC["rule"]["elasticity_band"], TPC["rule"]["base_implied_elasticity"]
    pclr = [(c, e) for c in pcl for e in ("e_low", "e0", "e_high") if pk0(c, e) >= 0.10]
    assert all(pbe(c, "e0")["group_at_10pct"]["base"] == pst["group_at_10pct"]["base"] for c in pcl)
    pbest = max((pk0(c, e), c, e) for c in pcl for e in ("e_low", "e0", "e_high"))
    assert pbest[1:] == ("hbm_first_lost", "e_low") and pclr in ([], [("hbm_first_lost", "e_low")])
    if pclr:                                 # at $678.07 one case cleared 10%; at $760.19 (WP142) none does
        p_clear = f"Only HBM first with the adds lost, at an elasticity of {hu(pel[0], 1)}, clears 10% ({p1(pbest[0])}) {lb('E')}."
    else:
        p_clear = (f"No case clears 10%: the highest is HBM first with the adds lost, at an elasticity of {hu(pel[0], 1)} "
                   f"({p1(pbest[0])}) {lb('E')}.")
    e2 = lambda x: hu(x, 2)
    # WP142: the texts that depend on where the price sits against our base (read from the stored values)
    BRP, AR = F["buyer_return_at_price"], va["after_results"]
    MSI = J("supply/dram/inputs/memory_street.json")["micron"]
    q1, q2 = MSI["fq1_fy2027"], MSI["fq2_fy2027_guide"]
    bdc = BRP["display_pct"]["by_case"]["base"]
    kshare = te["base"]["share_of_fy2030_rent_kept"]
    thin = kshare < 0.10
    assert BRP["price"] == mid == AR["price"] and (bdc["normal"] < 10 < bdc["hold"])
    assert abs(BOOK["hurdle"] - 0.10) < 1e-12 and "(10%, 10x, 0.875)" in F["terminal_basis"]   # the share kept is solved at 10%
    px_txt = f"${hu(BRP['price'], 2)} ({_ts_date(BRP['price_date'])})"
    ms_lead = (f"Micron{RSQ}s share price pays for that path with almost no rent after fiscal 2030." if thin else
               f"Micron{RSQ}s share price pays for that path and for {pc(kshare)} of the fiscal 2030 rent after it.")
    ms_head2 = ("The share price pays for our base through fiscal 2030 and for little after it." if thin else
                f"The share price pays for our base through fiscal 2030 and for {pc(kshare)} of the fiscal 2030 rent after it.")
    ms_edge = ("the price equals our base through fiscal 2030 with almost no rent after it" if thin else
               f"at {px_txt} a buyer earns {hu(bdc['normal'], 1)}% a year on our base with no rent after fiscal 2030, and "
               f"{pc(BOOK['hurdle'])} a year needs {pc(kshare)} of the fiscal 2030 rent to last")
    half_txt = "about half of our base" if 0.45 <= ps["central"] <= 0.55 else f"{hu(ps['central'], 2)}{TIMES} our base"
    assert half_txt == "about half of our base"
    beat, gm = AR["fq1_eps_beat_pct"], AR["fq2_guide_mid_over_consensus_before_pct"]
    assert ck["fq2_fy2027_eps_model_inside_guide"] and AR["first_day_after_results"] < 0 and AR["since_close_before_results"] < 0
    assert min(beat) > 0 and min(gm) > 0 and AR["price_over_before_wp142"] > 0
    ie_ar = AR["implied_normalized_eps_from_fy2029"]
    VDM = AR["if_valuation_date_moved_to_price_date"]
    assert VDM["days"] >= 0 and MS["checks"]["wp142_valuation_date_effect_is_small"] and VDM["price_date"] == AR["price_date"]
    if VDM["days"] == 0:
        # WP150: the valuation date is the price date, so there is no shift to report
        assert VDM["valuation_date"] == VDM["price_date"] and VDM["level_change"] == 0
        vd_t = (f"The valuation date and the year settings are now those of the price date ({_ts_date(VDM['price_date'])}), so "
                f"the levels and the returns carry no gap between the two dates. ")
    else:
        vd_t = (f"The valuation date and the year settings stay as of {_ts_date(VDM['valuation_date'])}; moving them to "
                f"{_ts_date(VDM['price_date'])} would lift each level by {pc(VDM['level_change'], 2)} (the buy level from "
                f"${hu(VDM['level_base_normal'][0], 2)} to ${hu(VDM['level_base_normal'][1], 2)}) and move the returns by "
                f"{hu(100 * VDM['max_abs_return_move']['normal'], 1)} point or less with no rent after fiscal 2030 and by "
                f"{hu(100 * VDM['max_abs_return_move']['hold'], 1)} point or less with the rent kept {lb('E')}. ")
    ms_after = (f"<li><b>After the 17 December results (WP142).</b> Micron reported fiscal first-quarter revenue of "
                f"${hu(q1['revenue_reported_b'], 2)}B and non-GAAP EPS of ${hu(q1['eps_non_gaap'], 2)}, against a consensus of "
                f"${hu(q1['consensus_before']['eps_non_gaap'][0], 2)}{NDASH}{hu(q1['consensus_before']['eps_non_gaap'][1], 2)}, and "
                f"guided the second quarter to ${hu(q2['revenue_b'])}B and EPS of ${hu(q2['eps_non_gaap_range'][0], 2)}{NDASH}"
                f"{hu(q2['eps_non_gaap_range'][1], 2)}, against a consensus of ${hu(q2['eps_consensus_before'][0], 2)}{NDASH}"
                f"{hu(q2['eps_consensus_before'][1], 2)} {lb('Fs')}. Our model gives ${hu(ck['fq2_fy2027_eps_model'], 2)} for the "
                f"second quarter, inside the guide {lb('E')}. The shares closed at ${hu(AR['close_before_results'], 2)} on 17 December, "
                f"before the results, fell {pc(-AR['first_day_after_results'], 1)} on 18 December and closed at ${hu(AR['price'], 2)} on "
                f"{_ts_date(AR['price_date'])}: {pc(-AR['since_close_before_results'], 1)} below the close before the results {lb('Fs')}. "
                f"That gives back {pce(AR['share_of_run_up_given_back'])} of the rise from the ${hu(AR['price_before_wp142'], 2)} that this "
                f"check used before (an estimate for 7 December) {lb('E')}. We found no compiled consensus dated after the results. A bridge "
                f"(the first-quarter beat plus the guide mid-point less its consensus) lifts the fiscal 2027 consensus from "
                f"${hu(AR['fy2027_consensus_before'], 2)} to about ${hu(AR['fy2027_consensus_bridge'], 2)} and moves the implied EPS from "
                f"${hu(ie_ar['at_price'], 1)} to ${hu(ie_ar['at_price_and_bridge'], 1)}; the price alone moved it from "
                f"${hu(ie_ar['at_price_before_wp142'], 1)} to ${hu(ie_ar['at_price'], 1)} {lb('E')}. A beat and a guide above the consensus, "
                f"and the shares fell: the market is pricing how long the rent lasts, not the next quarter {lb('I')}. "
                f"{vd_t}"
                f"Source: <code>supply/dram/out/street_check.json</code> (<code>valuation.after_results</code>).</li>")
    return f"""
<h3 id="memory-street">What the market prices for memory makers ({iso_long(MS['as_of'])})</h3>
<p class="note pre">Conviction: low. Earnings estimates, prices and targets are as reported {lb('Fs')}; the EPS paths and the implied numbers are ours {lb('E')}. Source: <code>supply/dram/out/street_check.json</code>.</p>
<p><b>Through fiscal 2028 the Street and our memory path agree. For fiscal 2029{NDASH}2030 our counted memory balance (WS25) is above the Street, and {ms_lead}</b> We built Micron’s earnings by fiscal year from our memory path (price, bits and cost per bit for standard DRAM, HBM and NAND) and set them against the Street and the share price. The path runs through fiscal 2030 on the WS25 balance.</p>
{keep(t)}
{keep(t2)}
<ul>
<li><b>2027 fits.</b> Our base gives fiscal 2027 EPS of ${hu(cs['base']['eps_fy2027_with_actual_fq1'])} (the reported first quarter plus the model) against the Street’s ${hu(st['fy2027'][0])}{NDASH}{hu(st['fy2027'][1])} {lb('Fs')}. For the December quarter the model gives ${hu(ck['fq2_fy2027_revenue_model_b'], 1)}B, inside Micron’s guide of ${hu(ck['fq2_fy2027_guide_b'][0], 1)}{NDASH}{hu(ck['fq2_fy2027_guide_b'][2], 1)}B. For Samsung and SK hynix our base gives {hu(kb['2027']['combined_with_non_memory_krw_t'][1])} trillion won of 2027 operating profit, {pc(kb['2027_over_consensus'] - 1)} above the consensus of {hu(kr['consensus_2027_krw_t'], 1)} trillion won (15 December); the consensus fits our bear case {lb('E')}.</li>
<li><b>{ms_head2}</b> At ${hu(va['prices'][0])}{NDASH}{hu(va['prices'][-1])}, Micron trades at {hu(pe[0], 2)}{NDASH}{hu(pe[-1], 2)}× the fiscal 2028 consensus. The price equals the value of the fiscal 2027{NDASH}2028 consensus plus 10× a normalized EPS of about ${hue(ie['central'])} from fiscal 2029 (range ${hu(ie['low'])}{NDASH}{hu(ie['high'])}): about {pc(-fall['central'])} below the fiscal 2028 peak (range {pce(-fall['high'])[:-1]}{NDASH}{pc(-fall['low'])}) {lb('E')}. Our base does not fall that far: to earn ${hue(ie['central'])} in fiscal 2030, memory prices would have to be {half_txt} ({hu(ps['central'], 2)}×; {hu(ps['low'], 2)}{NDASH}{hu(ps['high'], 2)}×), and standard DRAM about {hu(dp['at_implied_eps_vs_3q26_6dp'], 2)}× the 3Q26 price. Run our base to fiscal 2030 instead, and the price leaves about ${hu(te['base']['eps_from_fy2031'])} of EPS a year from fiscal 2031: {pc(te['base']['share_of_fy2030_rent_kept'])} of the fiscal 2030 rent kept, against about ${hu(nm['base']['FY2030'])} at normal margins. With no rent after fiscal 2030 the base is worth about ${hu(vps['normal']['base']['central'])} a share (${hu(vps['normal']['base']['low'])}{NDASH}{hu(vps['normal']['base']['high'])} at a 9{NDASH}12% cost of equity, 8{NDASH}12× and cash conversion of 0.75{NDASH}1.0), {pc(1 - vps['normal']['base']['central'] / mid)} below the ${hu(mid)} central price {lb('E')}. The Street’s fiscal 2030 estimates (${hu(sfy['normalized'])}{NDASH}{hu(sfy['gaap'])}) are {hu(-sf['gaap'] * 100)}{NDASH}{pc(-sf['normalized'])} below the peak {lb('Fs')}; our base is {pc(-fv['base'])} below. Our rent model puts 2030 memory rent, on Micron’s mix, {pc(-rr['p50'])} below 2028 at the median and {pc(-rr['p10'])} below at P10 (was {pc(-rw['p50'])} and {pc(-rw['p10'])} on the rule) {lb('E')}.</li>
<li><b>What to do.</b> No position. The counted balance (WS25) removes the reason we gave before (the 2029{NDASH}2030 number came from a rule), but it does not give an edge: {ms_edge}. The stock is cheap only if memory rent lasts past 2030; our model stops at 2030, and the base rate says the rent does not last (each earlier peak reversed in 4{NDASH}6 quarters). The bear case is worth about ${hu(vps['normal']['bear']['central'])} a share with no rent after fiscal 2030. For credit: no case brings the memory makers near a loss through fiscal 2030. The lowest fiscal 2030 operating margin is {pce(lo['margin'])} (the {lo['case']} case), and Samsung and SK hynix together earn {hu(k30['bear'])} trillion won of operating profit in 2030 even in the bear case (base {hu(k30['base'])}). Watch DRAM contract prices in the first half of 2027, the makers’ capex guides and fab dates in late January 2027 (Samsung P5, SK hynix Yongin and Micron’s Idaho fabs set 2029 supply) and the 2028 HBM price talks.</li>
{ms_after}
<li><b>New signals, 17{NDASH}18 December (WP48).</b> Micron sees industry DRAM bit shipments grow in the low-20% range in 2027 and 2028 {lb('F')}. That fits our 2027 (+{pc(bg['2027']['ours_total_dram_bit_supply_growth'][1], 1)}) but not our 2028 (+{pc(bg['2028']['ours_total_dram_bit_supply_growth'][1], 1)}; P10 {pc(bg['2028']['ours_total_dram_bit_supply_growth'][0], 1)}) {lb('E')}. At 22% in 2028 the standard DRAM surplus is about +{pc(s22['surplus_2028'])}, not +{pc(sp['base'])}, and the price falls about {pc(1 - Decimal(str(p22)))} on 2027, not {pc(1 - Decimal(str(pbase)))} {lb('E')}. Calendar 2028 standard DRAM operating profit is then about {pc(Decimal(str(op22)) - 1)} above our base {lb('E')}. The other way: 32 GB server module spot fell {pc(sv['fall_from_peak'])}, and Alibaba, ByteDance and Tencent seek to cut their long-term memory contracts (not confirmed) {lb('F')}. Spot is still {hu(sv['spot_over_contract_4q26']['latest'], 1)}× our 4Q26 contract price a GB and meets our 2027 price near ${meet:,} a module {lb('E')}. Our base stays between the two, and no input moves. Phones (WP52): smartphone production fell {pc(-Decimal(str(SG['phones']['q3_2026_yoy'])), 1)} on the year in 3Q26 {lb('F')}; our 2027 mobile DRAM bits already fall {pc(1 - Decimal(str(SG['phones']['sensitivity']['ours_mobile_2027_p10_p50_p90'][1])))} at P50, and a 10% fall moves the 2027 standard DRAM balance only from {spc(SG['phones']['sensitivity']['standard_balance_2027_p50'])} to {spc(SG['phones']['sensitivity']['standard_balance_2027_if_mobile_minus_10pct'])}, still short {lb('E')}. Watch Samsung’s and SK hynix’s 2028 bit-growth guides in late January 2027 and module spot against about ${meet:,}. Source: <code>supply/dram/out/signals_check.json</code>.</li>
<li><b>NAND (WP49).</b> Near-term NAND is weak: Micron sees high NAND stock at Chinese consumer customers, spot prices for TLC 512Gb NAND wafers fell 20%, and Buffalo cut the prices of 30 Japan-only external SSDs by up to 60% {lb('F')}. That fits our 2027 NAND surplus of about +{pc(Decimal(str(SG['nand']['ours']['ratio_2027_p50'])) - 1)} {lb('E')}. But Micron sees industry NAND bit shipments grow in the low-to-mid-20% range a year, slower in 2027 than in 2028 {lb('F')}. Our 2028 NAND price path (a set TrendForce pace; 2028 average {hu(SG['nand']['ours']['price_avg_2028_over_avg_2027'][1], 2)} of 2027) falls more than our own clearing rule gives: {hu(SG['nand']['price_2028']['avg_2028_over_avg_2027_rule_at_our_surplus'][1], 2)} at our surplus and {hu(SG['nand']['price_2028']['avg_2028_over_avg_2027_rule_at_micron_pace'][1], 2)} at Micron’s pace {lb('E')}. Calendar 2028 NAND revenue is then {pc(Decimal(str(SG['nand']['revenue_2028_nand_vs_base']['rule_at_our_surplus'])) - 1)}{NDASH}{pc(Decimal(str(SG['nand']['revenue_2028_nand_vs_base']['rule_at_micron_pace'])) - 1)} above our base {lb('E')}. November NAND contract prices fell for the first time since late 2024, and TrendForce sees falls from 1Q27 that may deepen through 2027 {lb('F')}: that is the main bear case for this read (WP50). Supply backs the read: Samsung adds little NAND wafer capacity for 18{NDASH}24 months, and no new Korean or Japanese NAND fab makes wafers before 2029 (WP51) {lb('F')}. We flag this as upside risk and move no input until the NAND makers’ 4Q26 results (late January to February 2027). Source: <code>supply/dram/out/signals_check.json</code>.</li>
<li><b>A chip-tool slip (WP125).</b> If the tool shortage stops every maker’s 2028 DRAM wafer adds, the 2029 base-case DRAM price falls {r1([-tch(c) for c in tsl])} on 2028, not {p1(-tch('stored'))}, and Micron’s return a year at ${hu(tsc['stored']['micron']['price'], 2)} with no rent after fiscal 2030 rises from {p1(tk0('stored'))} to {r1([tk0(c) for c in tsl])}: still below 10%, so the stance does not change {lb('E')}. Its buy level at 10% rises from ${hue(tvl('stored'))} to ${span([tvl(c) for c in tsl])}. A slip of one year is mostly a 2029 event: once the adds arrive, the 2030 price is back near our base ({span([tp30(c) for c in late], lambda x: hu(x, 3))} against {hu(tp30('stored'), 3)}) {lb('E')}. The makers’ case gives {span_pc([tmv[c]['makers_case_share_of_weighted_k0_move'] for c in tsl])} of the rise in the four-world return (from {p1(twk('stored'))} to {r1([twk(c) for c in tsl])}): it prices each year off the year before, so a lasting cut compounds there. With that case as stored, the four-world return is {r1([tmv[c]['weighted_k0_with_makers_case_as_stored'] for c in tsl])} {lb('E')}.{tw_note} Fiscal 2028 EPS does not move, because the 2027{NDASH}2028 prices are inputs here, so this is a low side {lb('I')}. Source: <code>supply/dram/out/tool_slip_check.json</code>.</li>
<li><b>A 2028 price response to the slip (WP126).</b> If the base 2028 DRAM price responds to the smaller 2028 surplus (the signals check’s rule, at our path’s own elasticity of {hu(pe0, 3)}; we also run {hu(pel[0], 1)} and {hu(pel[1], 1)}), Micron’s fiscal 2028 EPS rises from ${e2(pst['eps']['base']['FY2028'])} to ${span([pep(c, 'FY2028') for c in pcl], e2)} and its fiscal 2029 EPS from ${e2(pst['eps']['base']['FY2029'])} to ${span([pep(c, 'FY2029') for c in pcl], e2)} {lb('E')}. The return a year at ${hu(pst['price'], 2)} with no rent after fiscal 2030 rises from {p1(pst['buyer_return']['base']['normal'])} to {r1([pk0(c, 'e0') for c in pcl])} ({r1([pmv[c]['base_k0']['wp125'] for c in pcl])} with the price as an input), still below 10%, and the buy level at 10% is ${span([pbe(c, 'e0')['value_per_share_at_10pct']['base']['normal'] for c in pcl])} {lb('E')}. {p_clear} Through the memory tax the reconciled 2028 share moves only from {p1(pbl['stored']['reconciled']['2028'])} to {r1([pbl[k]['reconciled']['2028'] for k in pbl if k != 'stored'])} across the three elasticities {lb('E')}. No position; we re-test the long if the makers’ late-January plans cut the 2028 DRAM adds and keep HBM growth {lb('I')}. Source: <code>supply/dram/out/tool_price_check.json</code>.</li>
</ul>"""


def sec_memory():
    S = D["sufficiency"]
    sd = S["standard_dram"]
    hb = D["for_rent_model"]["hbm_contract_against_need"]
    ms = D["for_rent_model"]["memory_share_of_ai_it_bill"]
    rows = [["Standard DRAM: bits made less bits wanted"] + [f"{spc(sd[y][1])} <span class='dimr'>({spc(sd[y][0])} to {spc(sd[y][2])})</span>" for y in ("2026", "2027", "2028")],
            ["Standard DRAM: runs in which it is short"] + [pc(S["p_short"][y]) for y in ("2026", "2027", "2028")],
            ["NAND: bits made less bits wanted", "short", f"{spc(S['nand_2027']['sufficiency'][1])} <span class='dimr'>(surplus in {pc(S['nand_2027']['p_surplus'])} of runs)</span>", "surplus"],
            ["HBM: makers’ planned bits over the bits that our chip count needs", "–"] + [f"{spc(hb['planned_over_needed'][y][1], 0)} <span class='dimr'>({spc(hb['planned_over_needed'][y][0], 0)} to {spc(hb['planned_over_needed'][y][2], 0)})</span>" for y in ("2027", "2028")],
            ["Memory’s share of the AI IT bill"] + [pc(ms[y][1], 1) for y in ("2026", "2027", "2028")]]
    t = table([f"P50 {lb('E')}", "2026", "2027", "2028"], rows, num=(1, 2, 3))
    paths = [("Standard DRAM, base case", "standard_dram_base"), ("Standard DRAM, bear case (TrendForce, 27 November 2026)", "standard_dram_bear"),
             ("Standard DRAM, makers’ view", "standard_dram_makers"), ("NAND, base case", "nand_base")]
    tp = table(["Contract price index, 3Q26 = 1.00"] + QTRS[1:],
               [[n] + [hu(v, 2) for v in price_path(k)[1:]] for n, k in paths], num=tuple(range(1, 10)))
    ov = S["outside_views"]
    mt = {c["case"]: c for c in A["tornado"]}["memory_tax"]
    exit28 = D["prices_6dp"]["standard_dram_base"]["exit_2028_vs_3q26"]
    na = S["if_no_2028_adds"]
    W5 = D["ws25_2029_2030"]; s5, h5, n5, w5 = W5["standard_dram"], W5["hbm"], W5["nand"], W5["wafers"]
    c5 = W5["checks"]; br5 = w5["standard_change_2029_bridge_k_wpm_p50"]; t28 = c5["if_2028_hbm_wafers_had_followed_bits_sold"]
    PL = {o["id"]: o for o in R["rent_links"]}; GB5 = R["pool"]["by_group_b"]["memory"]
    rng5 = lambda v, f: f"{f(v[1])} <span class='dimr'>({f(v[0])} to {f(v[2])})</span>"
    r5 = [["Wafers left for standard DRAM, growth"] + [spc(w5['standard_growth'][y][1]) for y in ('2029', '2030')],
          ["HBM wafers, thousand a month (2028: " + hu(D['wafers']['hbm_k_wpm']['2028'][1]) + ")"] + [hu(w5['hbm_k_wpm'][y][1]) for y in ('2029', '2030')],
          ["Standard DRAM: bits on offer against bits wanted at the year-before price"] + [rng5(s5['on_offer_over_wanted_at_last_price'][y], spc) for y in ('2029', '2030')],
          ["Standard DRAM: contract price, 3Q26 = 1"] + [rng5(s5['price_vs_3q26']['base'][y], lambda v: hu(v, 2)) for y in ('2029', '2030')],
          ["Standard DRAM: operating margin"] + [rng5(s5['operating_margin']['base'][y], pce) for y in ('2029', '2030')],
          ["HBM: makers’ planned bits over the bits that our chip count needs"] + [rng5(h5['planned_over_needed'][y], lambda v: spc(v, 0)) for y in ('2029', '2030')],
          ["NAND: contract price, 3Q26 = 1"] + [rng5(n5['price_vs_3q26'][y], lambda v: hu(v, 2)) for y in ('2029', '2030')],
          ["Memory rent, $B a year (P10{NDASH}P90)".replace('{NDASH}', NDASH)] + [rng5(GB5[y], hu) for y in ('2029', '2030')]]
    t5 = table([f"WS25, P50 {lb('E')}", "2029", "2030"], r5, num=(1, 2))
    return f"""
<section>
{h2('5', 'memory', 'Memory: the part that swings')}
<p><b>Standard DRAM is short in 2026 and 2027 and moves to surplus in 2028. NAND turns one year earlier. HBM is sold for 2027 at a fixed price, in a volume that is larger than our chip count needs {lb('E')}.</b> Conviction: medium on the direction, low on the quarter.</p>
{t}
<figure class="viz-root">
<p class="ft">Base case: standard DRAM contract prices peak in 2027 and fall from 1Q 2028; NAND falls from 1Q 2027</p>
<p class="fs">Contract price index at P50, third quarter of 2026 = 1.00. Left: three views of standard DRAM. Right: NAND.</p>
{legend([("Base case", "blue"), ("Bear case (standard DRAM)", "orange"), ("Makers’ view (standard DRAM)", "aqua")])}
{chart_price()}
<figcaption>The direction for 2028 is TrendForce’s {lb('F')}; the pace of the fall is our estimate {lb('E')}. The makers say that the shortage lasts to 2030 (SK hynix) {lb('F')}. Source: supply/dram/build_dram.py.</figcaption>
</figure>
{tp}
<ul>
<li><b>Why it turns.</b> HBM takes the new wafers in 2026 and 2027 ({pc(D['wafers']['hbm_share_of_big3_wafers']['2027'][1])} of the big three’s DRAM wafers in 2027). New fabs arrive from mid-2027: SK hynix Yongin and M15X, Micron Idaho, Samsung P5 {lb('F')}. Without the 2028 additions, standard DRAM stays near balance in 2028 ({spc(na['sufficiency_2028'][1])}; short in {pc(na['p_short'])} of runs).</li>
<li><b>The exit rate matters more than the average.</b> In the base case the standard DRAM contract price leaves 2028 at {hu(exit28[1], 2)} of the 3Q26 level (P10{NDASH}P90 {hu(exit28[0], 2)}{NDASH}{hu(exit28[2], 2)}).</li>
<li><b>Memory also taxes the build.</b> Memory is {pc(ms['2027'][1])} of the AI IT bill in 2027. If that cost takes budget from accelerators, the 2027 gap is {sg(mt['gap_2027'], 1)} GW against {sg(BASE[2027]['gap'][1], 1)} GW, and chips set the level in {pc(mt['p_chips_bind_2027'])} of base-case runs.</li>
<li><b>2029{NDASH}2030, counted fab by fab (WS25).</b> 2029 is the surplus year: fabs that start in 2028 run for a full year ({br5['2028_adds_that_produce_from_2029']}k wafers a month), new adds give {br5['2029_adds_in_year']}k and HBM frees {br5['hbm_wafers_freed']}k, because the HBM need grows more slowly than the makers’ plan. The price falls about {pc(-c5['ours_dram_price_2029_vs_2028'][1])} from the 2028 average (Omdia: {spc(c5['omdia_dram_price_2029_vs_2028'], 0)} {lb('F2')}). Rent per bit halves, but bits sold double and the 3Q26 price is far above cost, so memory rent is ${hu(GB5['2029'][1])}B in 2029 and ${hu(GB5['2030'][1])}B in 2030 {lb('E')}. If the makers had moved unsold HBM wafers to standard DRAM in 2028, the 2028 surplus would be {spc(t28['standard_dram_sufficiency_2028'][1])}, not {spc(t28['ws24_sufficiency_2028'][1])}: the 2028 memory rent leans high.</li>
<li><b>Outside views differ on 2027</b>: Gartner {spc(ov['Gartner (Jun 2026)']['2027'])} {lb('F2')}, Goldman {spc(ov['Goldman']['2027'])} {lb('F2')}, SemiAnalysis “{ov['SemiAnalysis']['2027']}” {lb('F')}, against our {spc(sd['2027'][1])}. If SemiAnalysis is right, the DRAM rent lasts longer and the makers’ case in section 4 applies.</li>
</ul>
{t5}
{memory_street_block()}
</section>"""


def sec_credit():
    cc = C["chart_expected_cost_b"]
    t1 = table(["Expected cost of idle capacity, $B a year"] + [str(y) for y in YEARS],
               [["Mean"] + [hu(cc[str(y)]["total_mean_b"], 1) for y in YEARS],
                ["P50"] + [hu(cc[str(y)]["total_p50_b"], 1) for y in YEARS],
                ["P90"] + [hu(cc[str(y)]["total_p90_b"], 1) for y in YEARS],
                ["Of the mean: chips that wait for power"] + [hu(sum(cc[str(y)]["chips_by_group_mean_b"].values()), 1) for y in YEARS],
                ["Of the mean: power that waits for chips"] + [hu(sum(cc[str(y)]["power_by_group_mean_b"].values()), 1) for y in YEARS]],
               num=(1, 2, 3, 4, 5))
    ip = C["idle_power"]
    b30 = ip["2030"]["cases"]["base"]["by_group"]
    rows = []
    for g, n, _ in CREDIT_GROUPS:
        x = b30[g]
        ocf = (f"{hu(x['cash_pct_of_2028_ocf'][1], 1)}% <span class='dimr'>({hu(x['cash_pct_of_2028_ocf'][2], 1)}%)</span>"
               if "cash_pct_of_2028_ocf" in x else "–")
        p10 = pc(x["p_cash_above_10pct_ocf"]) if "p_cash_above_10pct_ocf" in x else "–"
        rows.append([n, f"{hue1(x['cash_fixed_charges_b'][1])} <span class='dimr'>({hue1(x['cash_fixed_charges_b'][2])})</span>", ocf, p10])
    t2 = table(["Tenant group", "Cash charges on idle power in 2030, $B: P50 (P90)", "As % of 2028 operating cash flow: P50 (P90)",
                "Runs above 10% of operating cash flow"], rows, num=(1, 2, 3), colw=["34%", "24%", "24%", "18%"])
    orow = []
    for cid, cn in (("base", "Base split of idle power"), ("lab_chain", "Idle power follows the lab chains"),
                    ("site_ledger", "Split by the site ledger")):
        orow.append([cn] + [pc(ip[y]["cases"][cid]["by_group"]["oracle"]["p_cash_above_10pct_ocf"]) for y in ("2028", "2029", "2030")]
                    + [f"{hu(ip['2030']['cases'][cid]['by_group']['oracle']['cash_pct_of_2028_ocf'][1], 1)}% ({hu(ip['2030']['cases'][cid]['by_group']['oracle']['cash_pct_of_2028_ocf'][2], 1)}%)"])
    t3 = table(["Oracle: runs in which idle-power charges exceed 10% of operating cash flow", "2028", "2029", "2030",
                "2030 charges as % of cash flow: P50 (P90)"], orow, num=(1, 2, 3, 4))
    e27, e28 = CH["end_2027"]["chains"], CH["end_2028"]["chains"]
    lrow = []
    for n in ("OpenAI", "Anthropic", "xAI"):
        a, b = e27[n], e28[n]
        lrow.append([n, f"{hu(a['dedicated_power_gw'][1], 1)} / {hu(b['dedicated_power_gw'][1], 1)}",
                     f"{hu(a['chips_gw'][1], 1)} / {hu(b['chips_gw'][1], 1)}",
                     f"{hu(-b['power_minus_chips_gw'][1], 1)} <span class='dimr'>({hu(-b['power_minus_chips_gw'][2], 1)}{NDASH}{hu(-b['power_minus_chips_gw'][0], 1)})</span>"])
    e26, e27h, e28h = (f'<span class="nw">end-{y}</span>' for y in (2026, 2027, 2028))
    t4 = table([f"Lab chain, GW from {e26} (P50)", f"Dedicated power: {e27h} / {e28h}", f"US chips: {e27h} / {e28h}",
                f"Chips above dedicated power, {e28h}"], lrow, num=(1, 2, 3), colw=["28%", "24%", "24%", "24%"])
    ex = table(["Exposure", "Size", "Label"], [[E(e["item"]), E(e["value"]), lb(E(e["label"]))] for e in C["exposures"]],
               colw=["30%", "62%", "8%"])
    mp = table(["Quoted prices from published sources (not a live feed)", "Level", "Label"],
               [[E(e["item"]), E(e["value"]), lb(E(e["label"]))] for e in C["market_prices"]], colw=["30%", "62%", "8%"])
    ob = table(["Layer", "Who owes", "Who pays last", "Protection"],
               [[E(o["layer"]), E(o["obligor"]), E(o["pays_last"]), E(o["protections"])] for o in C["obligor_map"]],
               colw=["17%", "20%", "28%", "35%"])
    ic26, ic27 = C["idle_chips"]["2026"], C["idle_chips"]["2027"]
    can = C["cancellations"]["2029_2030"]
    chk = C["checks"]["cash_fixed_charge_per_gw_yr_b"]
    # credit in the four worlds (supply/credit/build_credit.py, key views)
    cwr = []

    def crow(name, wtxt, src):
        c8, c0 = cost(src, "2028"), cost(src, "2030")
        return [(f"<b>{name}</b>", "kw"), wtxt, f"{hu(c8[0], 1)} <span class='dimr'>({hu(c8[1], 1)})</span>",
                f"{hu(c8[2], 1)} / {hu(c8[3], 1)}", f"{hu(c0[0], 1)} <span class='dimr'>({hu(c0[1], 1)})</span>",
                f"{hu(c0[2], 1)} / {hu(c0[3], 1)}"]
    for w in WORLDS:
        cwr.append(crow(E(wname(w)), pc(RWW[w]["p_world"]), CVW[w]))
    for nm, k in (("Reconciled mix", "reconciled"), ("Inside view (the rest of this section)", "inside_view"),
                  ("Outside view (stress test)", "outside_view"), ("Equal weights", "equal_weights")):
        cwr.append(crow(nm, "–", CVS[k]))
    cwt = table(["World or set of weights", f"Weight {lb('E')}", "2028: mean (P90), $B", "2028: chips / power, $B",
                 "2030: mean (P90), $B", "2030: chips / power, $B"], cwr, num=(1, 2, 3, 4, 5),
                colw=["30%", "8%", "15%", "16%", "15%", "16%"])
    slow_sh = [cost(CVW[w], "2028")[2] / D_(cost(CVW[w], "2028")[0]) for w in ("caps_slow", "ample_slow")]
    assert min(slow_sh) > D_("0.99")
    neo_x = holder(CVW["ample_slow"], "2028", "neo") / holder(CVW["caps_arrives"], "2028", "neo")
    lab_x = holder(CVW["ample_slow"], "2028", "labs") / holder(CVW["caps_arrives"], "2028", "labs")
    ca0, mx0, iv0 = cost(CVW["caps_arrives"], "2030"), cost(CVS["reconciled"], "2030"), cost(CVS["inside_view"], "2030")
    aa0 = cost(CVW["ample_arrives"], "2030")
    mix_x = D_(mx0[0]) / D_(iv0[0])
    return f"""
<section>
{h2('6', 'credit', 'Credit: who carries the cost')}
<p><b>Who carries the cost depends on the pace of power and on money {lb('I')}.</b> When power arrives and money caps chips, the cost moves from chips (2026{NDASH}2027) to power (2028{NDASH}2030), and from balance sheets that can carry it to tenants on long leases that cannot. When power is slow, it stays on chips and on the neoclouds and labs that hold them. With ample money and power that arrives, it splits (2030: ${hue(aa0[2])}B on chips, ${hue(aa0[3])}B on power). Conviction: high on who carries the cost in each world, low on which world comes, medium on the size.</p>
<p class="upd"><b>Re-run on the reconciled weights (18 December 2026).</b> The credit model now runs in each of the four worlds of the test against outside reports, on the same draws (table below). The cost changes sides with the pace of power. The rest of this section uses the inside view of the model (70% base case, 30% government pace), in which power waits for chips from 2028.</p>
{cwt}
<ul>
<li>{lb('I')} <b>Who pays.</b> When power is slow, more than 99% of the 2028 cost sits on chips, with the holders of chips. With ample money and slow power, neoclouds carry {hu(neo_x, 1)}{TIMES} and the labs {hu(lab_x, 1)}{TIMES} the cost that they carry when money caps chips and power arrives. In that last world the cost moves to power assets by 2030 (${hue(ca0[3])}B of ${hue(ca0[0])}B).</li>
<li>{lb('I')} <b>The mix costs about {hu(mix_x, 1)}{TIMES} the inside view by 2030</b> (${hu(mx0[0], 1)}B against ${hu(iv0[0], 1)}B a year, mean), because it gives weight to the worlds in which power is slow.</li>
</ul>
<figure class="viz-root">
<p class="ft">Idle chips cost the most in 2027; idle power costs more from 2029</p>
<p class="fs">Expected cost of idle capacity by who carries it, $B a year (mean of all runs). Idle chips: depreciation and financing on chips that wait. Idle power: rent, minimum bills and owner costs on halls that wait.</p>
{legend([(n, c) for _, n, c in CREDIT_GROUPS])}
{chart_credit()}
<figcaption>The means are well above the P50 in 2028{NDASH}2030 because the cost has a long tail. The credit model draws each run from the weighted view (70% base case, 30% government pace). Source: supply/credit/build_credit.py on gap model v4.11.</figcaption>
</figure>
{t1}
<ul>
<li><b>Idle chips.</b> {hu(ic26['idle_stock_end_gw'][1], 1)} GW of chips wait at end-2026 on the weighted view ({rg(ic26['idle_stock_end_gw'])}; the base case has {hu(BASE[2026]['idle_chips_end'][1], 1)}), about ${hu(ic26['it_value_idle_end_b'][1])}B of IT. The 2027 carry is ${hu(ic27['economic_carry_b'][1], 1)}B at P50 and ${hu(ic27['economic_carry_b'][2], 1)}B at P90. The holders turn it into revenue when sites energize, so it is a timing cost.</li>
<li><b>Idle power.</b> A tenant pays about ${hu(chk['ig4'][1], 2)}B a year in cash for each idle facility GW if it is a hyperscaler and about ${hu(chk['oracle'][1], 2)}B if it is Oracle {lb('E')}. Builders cancel or defer about {hu(can['cancelled_or_deferred_gw'][1], 0)} GW in 2029{NDASH}2030 (P90 {hu(can['cancelled_or_deferred_gw'][2], 0)}), at a one-off cost of ${hu(can['one_off_cost_b'][1], 1)}B (P90 ${hu(can['one_off_cost_b'][2], 0)}B).</li>
</ul>
{t2}
<p class="note aft">A dash means that the model sets no operating cash flow for the group.</p>
{t3}
<p class="note aft">Reading {lb('I')}: for Oracle the trigger is two events together: the Stargate sites deliver on time and OpenAI is short of money. Oracle’s five Stargate campuses plan 7.1 GW; 3.4 GW is expected by end-2028 {lb('E')}.</p>
<h3>The lab chains: power signed against chips funded</h3>
{t4}
<p class="note aft">{len(CH['sites'])} campuses; {hu(sum(s['plan_add_2027_gw'] + s['plan_add_2028_gw'] for s in CH['sites']), 1)} GW planned for 2027{NDASH}2028 and {hu(sum(s['exp_add_2027_gw'] + s['exp_add_2028_gw'] for s in CH['sites']), 1)} GW expected in service by end-2028 {lb('E')}. The labs hold more chips than dedicated power, so their own halls fill first. Idle power sits in the general pool, with the landlords and tenants that built for demand that has no chips.</p>
<h3>Who owes what</h3>
{ob}
<h3>Exposures on the record</h3>
{ex}
{mp}
</section>"""


SENS = [("sa_like_power", "Power arrives at SemiAnalysis’s pace (no haircut)"),
        ("low_2027_memory_and_substrates", "Memory takes budget and substrates are 20% short in 2027"),
        ("memory_tax", "Memory prices take budget from accelerators"),
        ("texas_freeze", "Texas: 15% of 2028 power slips one year"),
        ("no_money_cap", "No budget limit in 2027"),
        ("jll_mix", "AI share of new power from JLL’s leasing mix"),
        ("power_at_gov_pace", "Power at the pace of government data (30% of the weighted view)"),
        ("gerstner_like_build", "Only 25 GW of power switches on in 2027"),
        ("epoch_site", "Facility basis of 2.23× chip watts (Epoch, site files)"),
        ("onsite_tracker_pace", "On-site plants switch on at the outside trackers’ pace"),
        ("supply_delivers", "Upper bound on chips: no substrate, logic or money limit"),
        ("epoch_flat", "Facility basis of 2.5× chip watts (Epoch, flat)")]


def sec_scen():
    def gp(case, yr):
        return {r["year"]: r for r in SCEN[case]}[yr]["gap"][1]
    b = BASE
    wp, wc = (RB["reconciled"]["weights"][k] for k in ("power", "chips"))
    arr = Decimal(str(wp["ours"])) + Decimal(str(wp["gov_pace"]))        # power at our pace or at the government pace
    cap = Decimal(str(wc["low"])) + Decimal(str(wc["ours"]))             # money caps chips
    slow = Decimal(str(wp["pace_25gw"])) + Decimal(str(wp["pace_17gw"]))
    over = Decimal(str(wp["sa_like"]))
    w1 = Decimal(str(RC["four_worlds"]["sets"]["reconciled"][0]["p_world"]))

    def pw(p, was):
        return f"{pc(p)}<span class='r2'>(was {was})</span>"

    srow = [
        [("Base", "k"), pw(arr * cap, "50%"), sg(b[2027]["gap"][1], 1), sg(b[2028]["gap"][1], 1),
         "Power binds in 2026; chips and then money from 2027.",
         "2026: GPU loans that wait for sites. 2028: shells, on-site plants and leases at OpenAI-linked sites."],
        [("Slower build", "k"), pw(slow, "25%"), sg(gp("gerstner_like_build", 2027), 1),
         f"{sg(gp('texas_freeze', 2028), 1)} to {sg(gp('gerstner_like_build', 2028), 1)}",
         "Only about 25 GW of power switches on in 2027; Texas freezes part of 2028.",
         "GPU loans and neocloud contracts in 2027; Texas on-site gas projects."],
        [("Chip money returns", "k"), pw(arr * (1 - cap), "15%"), sg(gp("chips_up", 2027), 1),
         f"{sg(gp('chips_at_capacity_2028', 2028), 1)} to {sg(gp('sa_precut_chips', 2028), 1)}",
         "Budgets rise again; buyers take what the chip links allow.",
         "Pressure moves to TSMC N3, substrate and T-glass makers; power is nearly full."],
        [("Overbuild", "k"), pw(over, "10%"), sg(gp("sa_like_power", 2027), 1), sg(gp("sa_like_power", 2028), 1),
         "Power arrives as SemiAnalysis counts it; chips stay at the post-cut level.",
         "Speculative shells, powered land, first-time developers, on-site plants at low load."]]
    ts = table(["Scenario", f"Probability {lb('E')}", "2027 gap, GW", "2028 gap, GW", "What it looks like", "Who is hurt"],
               srow, num=(1, 2, 3), colw=["13%", "9%", "9%", "12%", "27%", "30%"])
    tor = {c["case"]: c for c in A["tornado"]}
    rows = [["Base case", sg(b[2027]["gap"][1], 1), pc(b[2027]["p_chips_bind"]), sg(b[2028]["gap"][1], 1), pc(b[2028]["p_chips_bind"])]]
    for cid, cn in SENS:
        c = tor[cid]
        rows.append([cn, sg(c["gap_2027"], 1), pc(c["p_chips_bind_2027"]), sg(c["gap_2028"], 1), pc(c["p_chips_bind_2028"])])
    tt = table(["Model case (one change at a time)", "2027 gap, GW", "Chips set the level", "2028 gap, GW", "Chips set the level"],
               rows, num=(1, 2, 3, 4))
    cs = A["case_stats"]
    n = len(A["tornado"])
    return f"""
<section>
{h2('7', 'scen', 'Scenarios and what moves the call')}
{ts}
<p class="note aft"><b>The probabilities changed on 17 December 2026, after the test against outside reports.</b> They come from the reconciled weights {lb('E')}. Base = power at our pace or at the government pace ({pc(arr)}) {TIMES} money caps chips ({pc(cap)}). Slower build = power at about 25 GW or about 17 GW a year ({pc(slow)}). Chip money returns = the same power as in the base ({pc(arr)}) {TIMES} money is ample ({pc(1 - cap)}). Overbuild = the SemiAnalysis-like power path ({pc(over)}). The “four worlds” table in the test section groups the same cases by two questions. Its first world ({pc(w1)}) is the Base scenario plus the part of Overbuild in which money caps chips. The gaps in this table are those of the model cases, which did not change.</p>
<h3>What moves 2027 and 2028</h3>
<p>Across the {n} one-change model cases the 2027 gap runs from {sg(cs['2027']['gap_p50_min'], 1)} to {sg(cs['2027']['gap_p50_max'], 1)} GW; {cs['2027']['cases_within_2gw_of_base']} cases are within 2 GW of the base, and chips set the level in more than half of the runs in {cs['2027']['cases_p_chips_bind_above_half']} cases. For 2028 the range is {sg(cs['2028']['gap_p50_min'], 1)} to {sg(cs['2028']['gap_p50_max'], 1)} GW, and chips set the level in {cs['2028']['cases_p_chips_bind_above_half']} of {n} cases {lb('E')}. These cases change one input of our own model. They do not test the model against other forecasters: the test section does that, with {sum(1 for k in SCEN if k.startswith('recon_'))} more cases.</p>
{tt}
<h3>What would change the view</h3>
<ul>
<li><b>Budgets.</b> The base has cloud capex up 41% in 2027. Guides at +50% add about 1.2 GW of US chips. A 2028 guide of “up again” would lift the money limit, which sets {pc(WHO[2028]['money'])} of 2028 runs and has the weakest evidence grade.</li>
<li><b>On-site power.</b> If on-site plants switch on at the pace that outside trackers show, power binds again in 2027 (gap {sg(tor['onsite_tracker_pace']['gap_2027'], 1)} GW) and 2029{NDASH}2030 are near balance.</li>
<li><b>The unit.</b> On Epoch’s facility bases (2.23× or 2.5× chip watts, against 1.88× measured here) chips set the 2027 level in only {pc(tor['epoch_site']['p_chips_bind_2027'])} or {pc(tor['epoch_flat']['p_chips_bind_2027'])} of runs.</li>
<li><b>The AI share.</b> If the unnamed 23% of 2026 leasing in JLL’s data is all non-AI, 2027 is a coin flip ({pc(tor['jll_mix']['p_chips_bind_2027'])}).</li>
<li><b>Memory.</b> If the makers are right and the shortage lasts to 2030, the rent pool is ${hu(R['cases']['memory_shortage_to_2030']['pool_b']['2028'][1])}B in 2028, not ${hu(R['pool']['total_b']['2028'][1])}B, and memory keeps taxing budgets.</li>
</ul>
</section>"""


def plain(s):
    """Take the internal workstream and case names out of the audit text."""
    s = s.replace("(WS10 trackers)", "(monthly trackers)")
    s = s.replace("(new case substrates_20pct_short_2027)", "(a model case tests a 20% shortfall; see section 7)")
    return re.sub(r"\s*\(WS\d+[a-z]?\)", "", s)


def sec_solid():
    rl = {l["id"]: l for l in R["rent_links"]}
    nv5 = rl["nvidia"]["revenue_now_p50_b"] * 0.05
    mem5 = sum(rl[i]["revenue_now_p50_b"] for i in ("memory_dram", "memory_nand", "memory_hbm")) * 0.05
    ds = A["depth_score"]
    grade = {}
    for y in ("2027", "2028"):
        for gname, ids in ds[y]["rows_by_grade"].items():
            for i in ids:
                grade[(i, y)] = gname
    rows = []
    for r in A["inputs"]:
        rows.append([E(r["name"]), E(r["side"]), (grade.get((r["id"], "2027"), "–"), "c"),
                     (grade.get((r["id"], "2028"), "–"), "c"), E(plain(r["gap"])), E(plain(r["fix"]))])
    t = table(["Input", "Side", "2027", "2028", "The weak point", "What fixes it, and when"], rows, cls="heat",
              colw=["17%", "8%", "5%", "5%", "35%", "30%"])
    t = t.replace("<th>2027</th>", '<th class="c">2027</th>').replace("<th>2028</th>", '<th class="c">2028</th>')
    gr = A["grades"]
    w27, w28 = ds["2027"]["weighted"], ds["2028"]["weighted"]
    blocked = table(["Source", "What we could not open", "Cost to the work"],
                    [[E(b["host"]), E(b["what"]), E(b["cost"])] for b in CAT["blocked_sources"]],
                    colw=["24%", "36%", "40%"])
    nf = "".join(f"<li>{E(x)}</li>" for x in A["not_fixed"])
    sl, ol = _LC["stored_links"], _OL["stored_links"]

    def nw(x):
        return f'<span class="nw">{x}</span>'

    def fam(f):
        lo, hi = _OL["values"][f]
        return f"{lo:g}{NDASH}{hi:g} ({ol[f]:g})"

    go_lo = (MINUS if _LC_GO[0] < 0 else "") + format(abs(_LC_GO[0]), "g")
    own = [["Seed (<code>seed_check.md</code>)",
            "Ten other seeds for the random draws; every input and link as ours",
            f"{nw(_sc_span('base', '2027'))} {DOT} {nw(_sc_span('reconciled', '2027'))}",
            f"{nw(_sc_span('base', '2028'))} {DOT} {nw(_sc_span('reconciled', '2028'))}",
            f"{hu(_SC['largest_move_call_table_gw']['max_move'], 1)} GW or less"],
           ["Links between chips, power and the years (<code>link_check.md</code>)",
            f"Chip{NDASH}power link {_LC_CP[0]:g}{NDASH}{_LC_CP[-1]:g} ({sl['rho_cp']:g}); year-to-year link {_LC_YR[0]:g}{NDASH}{_LC_YR[-1]:g} "
            f"({sl['rho_years']:g}); grid{NDASH}on-site link {go_lo} to {_LC_GO[-1]:g} ({sl['grid_onsite']:g})",
            f"{nw(_lc_range('base 2027'))} {DOT} {nw(_lc_range('reconciled 2027'))}",
            f"{nw(_lc_range('base 2028'))} {DOT} {nw(_lc_range('reconciled 2028'))}",
            f"{hu(_LC_GW, 1)} GW or less"],
           ["The same three links together (<code>pair_links_check.md</code>)",
            f"The three links at the ends of those ranges, two or three at a time, in every mix the model allows ({_PL['summary']['runs']} runs)",
            f"{nw(_pl_span('base', '2027'))} {DOT} {nw(_pl_span('reconciled', '2027'))}",
            f"{nw(_pl_span('base', '2028'))} {DOT} {nw(_pl_span('reconciled', '2028'))}",
            f"{hu(_PL_GW, 1)} GW or less"],
           ["Ten seeds at the links\u2019 ends (<code>end_seed_check.md</code>)",
            f"The ten seeds above at the two mixes of those links that move the 2028 share most: a strong chip{NDASH}power link with a "
            f"weak year-to-year link, and no chip{NDASH}power link with a strong grid{NDASH}on-site link ({_ESD['summary']['runs']} runs)",
            f"{nw(_es_span('base', '2027'))} {DOT} {nw(_es_span('reconciled', '2027'))}",
            f"{nw(_es_span('base', '2028'))} {DOT} {nw(_es_span('reconciled', '2028'))}",
            f"{hu(_ES_GW, 1)} GW or less"],
           ["The other links (<code>other_links_check.md</code>)",
            f"Year-to-year link of the US share, AI share, provisioning, reuse and non-AI base draws {fam('slow')}, and of chip growth "
            f"{fam('growth')}; the chip weight in the 2029{NDASH}2030 growth score {fam('mix')}; the bridge double count{RSQ}s link with the grid {fam('bridge')}",
            f"{nw(_ol_span('base', '2027'))} {DOT} {nw(_ol_span('reconciled', '2027'))}",
            f"{nw(_ol_span('base', '2028'))} {DOT} {nw(_ol_span('reconciled', '2028'))}",
            f"{hu(_OL_GW, 1)} GW or less"]]
    own_t = table(["Test (record)", "What we changed (ours in brackets)", "2027: base model " + DOT + " with outside views",
                   "2028: base model " + DOT + " with outside views", "Move of a GW number in the call table"], own,
                  colw=["20%", "38%", "14%", "14%", "14%"])
    return f"""
<section>
{h2('8', 'solid', 'How solid the work is')}
<p><b>2027 rests on counted inputs of middle quality. 2028 rests on budgets that no buyer has guided.</b> Each of the 19 inputs has a grade for how it was read, not for how likely it is to be right.</p>
<p class="upd"><b>Two different checks.</b> The grades in this section say how well each input was read. The test against outside reports (17 December 2026) asks a different question: do our outputs agree with the numbers of other forecasters and with reported results? Its answer: the chip side and 2026 agree, the power path from 2028 is above every outside view but one, and the money input stays the weakest.</p>
<ul>
<li><b>2027:</b> weighted by how often each input sets the level, {pc(w27['B'])} of the call is grade B and {pc(w27['C'])} is grade C. No input is grade A or D.</li>
<li><b>2028:</b> {pc(w28['D'])} of the call is grade D, because money sets the level and the 2028 budgets are an assumed path. The first guides come between 28 January and 4 February 2027.</li>
<li><b>Power evidence:</b> documents with a date support {pc(EV27['grades']['1']['share'] + EV27['grades']['2']['share'])} of the power that the model switches on in 2027 and {pc(EV28['grades']['1']['share'] + EV28['grades']['2']['share'])} in 2028 {lb('F')}. In 2028 most of the rest ({pc((EV28['grades']['3']['onsite_gw'] + EV28['grades']['4']['onsite_gw']) / (EV28['grades']['3']['total_gw'] + EV28['grades']['4']['total_gw']))}) is on-site plants with no permit record, or with a permit but no tenant or date; signed utility load with no year is {hu(EV28['grades']['3']['grid_gw'], 1)} GW {lb('I')}.</li>
</ul>
<p class="note pre"><b>A</b> {E(gr['A'])} <b>B</b> {E(gr['B'])} <b>C</b> {E(gr['C'])} <b>D</b> {E(gr['D'])}</p>
{t}
<h3>The model{RSQ}s own choices against the call</h3>
<p>The gap model draws from one fixed seed, and the links between its draws are our judgment. We ran the gap model and the reconciliation again with other seeds and links, one change at a time and then three links together, and read each number of {LDQ}The call in numbers{RDQ} as the doc shows it. The share columns give the chance that chips are the limit, in the base model and with outside views weighted in. In no run does a share cross one half. Each record is in <code>rebuild/out/</code>.</p>
{own_t}
<p><b>Rows at on-time base rates.</b> They come from the site scripts, which run on the same draws. On all {_OC['runs']} runs of the first two tests (ours, ten seeds and twelve link settings), power at on-time base rates shows {_oc_shown('Power switched on', 'mid case', '2027')} GW in 2027 and {_oc_shown('Power switched on', 'mid case', '2028')} GW in 2028 (mid case), and the simple break-even {_oc_be('2027')} GW and {_oc_be('2028')} GW. The chances at on-time base rates move more with the links: chips are the limit in {_oc_range('mid case, 2027')} of runs in 2027 and {_oc_range('mid case, 2028')} in 2028, each on its side of one half (<code>ontime_check.md</code>).</p>
<p><b>Credit, rent and the book at the links{RSQ} ends.</b> At the two mixes of the end-seed row we ran every line of the run order again (<code>book_links_check.md</code>).{_BL_STOP_T}{_bl_book_lead()} no name changes its group at a 10% hurdle, the counts at 8{NDASH}12% and the names that hold at every hurdle stay, and no return moves by more than {hu(_BL_RET, 2)} points.{_bl_av_t()} The rent pool moves by ${hu(_BL_RENT, 1)}B or less. Power at on-time base rates moves by {hu(_BL_OCGW, 1)} GW or less; chips are the limit at on-time base rates in {_bl_oc('2027')} of runs in 2027 and {_bl_oc('2028')} in 2028 (mid case), a wider range than above, but each share stays on its side of one half. Credit moves with the spread of the gap: with outside views weighted in, idle capacity costs ${hu(_bl(_BL_C8, 'commit'))}B a year in 2028 at our links and ${hu(min(_bl(_BL_C8)))}{NDASH}{hu(max(_bl(_BL_C8)))}B at the ends (section 6), and the chance of more than 20 GW of idle chips at the end of 2028 is {pc(_bl(_BL_O8, 'commit'))}, against {pc(min(_bl(_BL_O8))).rstrip('%')}{NDASH}{pc(max(_bl(_BL_O8)))}. The January guides turn 2027 to chips at ${hu(min(_BL_T['turn_2027_central']))}{NDASH}{hu(max(_BL_T['turn_2027_central']))}B or less at the ends (${hu(CGR['turn_2027_central'])}B at our links), but 2028 to power at ${hu(min(_BL_T['turn_2028_central']))}{NDASH}{hu(max(_BL_T['turn_2028_central']))}B or more (${hu(CGR['turn_2028_central'])}B): the 2028 turn rests on the links, and with a strong chip{NDASH}power link a sum at the ample signpost (${hu(GB_AMPLE)}B) no longer turns 2028. If a weak guide also slows the power build, 2027 turns at both ends, with a strong link only in a narrow band of sums (section 9).</p>
<p class="note"><b>How to read the call.</b> The seed moves a share by {hu(_SC['largest_move_call_table_shares']['max_move'], 2)} points or less: read the shares to the whole percent and the GW medians to about 0.1 GW. The links move the base-model shares by up to {hu(_ANY_SHARE, 1)} points, and the shares with outside views weighted in by {hu(_ANY_REC, 1)} points or less. Moved together, they move the model{RSQ}s shares (the base model and its own weights) by up to {hu(_PL_SHARE, 1)} points, and the shares with outside views by {hu(_PL_REC, 1)} points or less. The other links move the 2027 and 2028 shares by {hu(_ol_share_move(('2027', '2028')), 2)} points or less, inside the seed noise; they move the 2029{NDASH}2030 shares by up to {hu(_ol_share_move(('2029', '2030')), 1)} points.</p>
<div class="two">
<div class="box">
<h3>Not fixed by any contract or guide yet</h3>
<ul>{nf}</ul>
</div>
<div class="box">
<h3>Limits of the method</h3>
<ul>
<li>Desk research only: no expert calls, no channel checks.</li>
<li>Normal margins in the rent model are estimates from memory of each company’s history. A normal margin that is 5 points higher cuts Nvidia’s rent by about ${hu(nv5)}B and memory’s by about ${hu(mem5)}B.</li>
<li>TSMC N3 and N2 capacity rests on search-result text. It is the least well read of the links that can set 2027.</li>
<li>The links between the model’s draws (such as {_LC['stored_links']['rho_years']:g} from year to year and {_LC['stored_links']['rho_cp']:g} between chips and power) and the 30% weight on the government-pace case are set by judgment. The table above shows how far the links move the call.</li>
<li>The weights of the reconciled view are set by judgment too. With equal weight on each of the 20 worlds the 2028 figure is {pce(RB['equal_weights']['p_chips_bind']['2028'])}, against {pce(RB['reconciled']['p_chips_bind']['2028'])}. Most outside figures came from press reports and search summaries, not from the primary notes.</li>
<li>No market-price feed. The credit check (section 1), the turbine, plant-owner, Nvidia, Broadcom and Vertiv checks (section 4) and the memory check (section 5) use prices and estimates reported in the press; for other equity the work cannot say what is in the price.</li>
</ul>
</div>
</div>
<h3>Sources that did not open</h3>
{blocked}
</section>"""


_CG = RC["worlds"]["paths"]["chip_global_p50"]
_NVL = VL["years"]["2027"]["nvidia"]          # calendar-year basis (vendor lens)
_CX = RT["capex_2027"]["ours"]
_CV = {r["id"]: r for r in RT["onsite_5y"]["rows"]}["cleanview_uc"]["on_our_basis"][1]

_CN = {c["case"]: c for c in A["tornado"]}["china_reopens"]   # WS12 China case (WP122 catalyst row)
CATALYSTS = [
    ("14 Dec 2026", "Oracle results (reported)", "Capex guide kept at $90–95B; backlog down to $638B; customers and vendors pay for $110B of outlays", "No change for 2027. More of the chip risk moves to Oracle’s customers and vendors. The 10-Q shows $263B of leases not yet started (was $288B at 31 August), well below the $300B trigger of the credit view"),
    ("17 Dec 2026", "Micron results (reported); ERCOT report at the Texas PUC", "Micron: gross margin 87.0%; FQ2 guide $68B at about 87%; the HBM market about triples in 2027 to near $200B, with 2027 HBM prices and volumes set. Texas: ERCOT’s filing for the meeting (16 December) says that approvals to energize resume now for verified base loads that meet the energization conditions; it does not name the nine Batch Zero data centers (about 5 GW of peak load) that ERCOT had asked to connect, and we found no commission order by 18 December. The TCEQ permit pause had ended by 28 November. ERCOT’s data-center report (10 December): 429 facilities ask for 177.4 GW; their combined peak is 85 GW in 2028 and 155 GW in 2030 (self-reported; ERCOT calls it an upper bound)", "Micron is inside our range (our 2027 HBM revenue is about 3.4× 2026): no change. The ERCOT requests are many times our ERCOT hookups (about 20 GW in 2027–2030): no change. The restart backs our ERCOT hookups for 2027 (3.8 GW, against 8.8–9.7 GW of verified near-term loads, as approved capacity). The Texas rules still move 2027–2028 grid hookups by several GW"),
    ("18 Dec 2026 and 15 Jan 2027", "PJM review of utility load requests (done), then the 2027 load forecast", "Preview: CRA’s data-center path for PJM is 16.2 GW in 2027 (a step of about 4.7 GW of July peak, above our 4.3 GW) and 37.7 GW in 2030, at about our P70–P80; PJM’s own path is higher. The forecast sets the large-load additions that PJM accepts for 2027, against the 9.7–10.5 GW that utilities filed and the 6.7 GW in our model", "Less than 6.7 GW: power is slower, and we cut the power-arrives worlds by 5 points. The preview points the other way, toward chips as the limit"),
    ("21 Dec 2026 (checked 24 Dec)", "Air permits for on-site plants. Abilene: still a draft after the Texas public meeting of 21 December, with requests for a contested-case hearing on file. Jupiter: New Mexico’s public hearing has no new date. Nexus Hubbard: one report expects the Texas decision in mid-January. We check again from 20 January 2027", "A final permit for Abilene or Nexus Hubbard (0.5 GW and 0.3 GW of 2027 on-site nameplate); a hearing date and a gas supply for Jupiter (0.8 GW)", "A refusal: power is slower, and we cut the power-arrives worlds by 5 points. Jupiter now counts as dated after 2027 in the site ledger (grade 4), and the stored slip case applies"),
    ("21 Dec 2026 (passed), then by 3 Jan 2027", "House vote on the US chip export-control package (AI Overwatch, Chip Security and MATCH Acts): passed 331–0, after the Senate on 20 December. It now goes to the president",
     "A signature, a veto or no action: the bill lapses if it is still unsigned when this Congress ends on 3 January. The package bars Blackwell-class chips to China for at least 18 months, caps H200-class sales to China at 50% of US volume, asks for location checks on chips shipped abroad, and curbs chip-tool sales and servicing in China",
     "No change to the call: our path has no China sales of US AI chips. The law would make our China case (chips the limit in " + pc(_CN["p_chips_bind_2027"]) + " and " + pc(_CN["p_chips_bind_2028"]) + " of base runs) less likely. ASML (about 20% of its 2026 sales from China) and Nvidia’s China upside carry the risk; fewer China tool orders can free slots for memory fabs elsewhere"),
    ("22 Dec 2026 (at the cap)", "PJM 2029/30 capacity auction: cleared at $" + hu(R30["price"], 2) + "/MW-day, " + hu(R30["short_gw"], 1) + " GW short, " + hu(R30["new_gen_gw"], 1) + " GW of new and uprated plants", "FERC’s order on PJM’s backstop procurement (PJM proposes it for March 2027); PJM’s non-firm service for new large loads; state orders that hold new load (none found at the check of " + iso_long(SO["as_of"])[:-5] + "; PJM’s market monitor asked for a halt on " + iso_long(SO["pjm_states"]["monitor_call"]["date"])[:-5] + ")",
     "A state or PJM hold on new load: we run the matching hold case (WP46). A filing to extend the collar past May 2030: k moves toward 0 for the plant owners (section 4). PJM’s detailed report (read on 28 December): the shortfall is " + hu(IP["display"]["wp144"]["shortfall"]["counting_the_plans_gw"]["2029/30"], 1) + " GW when the capacity that utilities hold above their obligation is counted, and one seven-year contract prices capacity after the collar at about $" + hu(IP["display"]["wp144"]["agreement"]["price"], 0) + "/MW-day"),
    ("23 Dec 2026 (in), then monthly", "EIA-860M (November list in; the December list on 26 Jan 2027); DOE's rule under EO 14421 (proposed on 23 Dec: a case-by-case review, no ban of an equipment class; comments to about 27 Feb 2027)",
     "On-site plants that switch on each month. Firm MW for the shared grid due by October 2027 and by October 2028: " + hu(_E86M["H1"]["november_list"]["shared_mw"] / 1000, 1) + " GW and " + hu(_E86M["H2"]["november_list"]["shared_mw"] / 1000, 1) + " GW on the November list (" + hu(_EPU["H1"]["firm_listed_mw"] / 1000, 1) + " and " + hu(_EPU["H2"]["firm_listed_mw"] / 1000, 1) + " on the October list), " + pc(_E86M["H1"]["november_list"]["share_building"]) + " and " + pc(_E86M["H2"]["november_list"]["share_building"]) + " under construction, almost none in PJM (WP87, WP135)",
     "A faster on-site pace, or more of the 2028 firm list under construction, moves 2027–2028 toward chips as the limit. More than about a third of the 2028 firm list moving past October 2028, or PJM’s list staying near zero while retirements go ahead, moves 2028 toward power as the limit"),
    ("By 31 Dec 2026 (est.)", "Chevron’s investment decision on the Kilby plant for Microsoft (West Texas)", "A final decision, then a Texas air permit, for the 1.5 GW of on-site nameplate that our model switches on at Kilby in 2028", "No decision by early 2027: 2028 power is slower, and Kilby leaves grade 2 for 2028"),
    ("Dec 2026 to Jan 2027 (est.)", "NERC’s 2026 Long-Term Reliability Assessment (the 2025 edition came out on 29 January 2026)",
     "Growth in peak demand for 2027 in SERC, SPP and the West: " + hu(_NCU["nerc_growth_mw"] / 1000, 1) + " GW (all loads) in the 2025 edition. Our grid numbers there need " + pc(_NCU["share_needed"]) + " of it, and " + _ncdm() + " of the data-center part that we estimate for SERC and the West. Reserve margins against the reference levels: in the 2025 edition PJM has " + hu(_NMS["pjm_room_p50_gw"]["2028"], 1) + " GW of room on our P50 path in summer 2028 and is short from " + str(_NMF["PJM"]) + "; MISO is short from " + str(_NMF["MISO"]) + ". Whether PJM’s expedited projects and MISO’s ERAS projects enter Tier 1, the planned plants that NERC counts (WP88)",
     "Lower growth moves us toward the bear case: data centers at half of NERC’s growth take " + hu(_NC["bear"]["cuts"]["2027"]["cut_gw"], 1) + " GW off 2027 power, and the reconciled chance that chips are the limit in 2027 goes from " + pce(RB["reconciled"]["p_chips_bind"]["2027"]) + " to " + pce(_NCB["nerc_dc_half"]["2027"]["reconciled"]) + ". PJM short in 2028, or MISO in 2029: power runs out sooner in the two regions that carry about " + pc(_NMS["pjm_miso_share_of_our_grid_adds"]["2029"]) + " of our 2029 grid adds. On the 2025 edition, a hold in both from their first short summer takes the reconciled chance for 2029 and 2030 to " + pce(_NMH["pjm_and_miso"]["2029"]["reconciled"]) + " and " + pce(_NMH["pjm_and_miso"]["2030"]["reconciled"]) + " (WP88)"),
    ("Early Jan 2027 (est.), then monthly", "ERCOT’s interconnection status report (GIS; the December 2026 report first)",
     "Signed gas due in 2028: " + hu(_GI["snapshots"]["2026-11"]["gas_by_cod_year"]["2028"]["ia_mw"] / 1000, 1) + " GW in November 2026, " + hu(_GI["snapshots"]["2026-11"]["gas_by_cod_year"]["2028"]["ia_fs_mw"] / 1000, 1) + " GW of it with financial security. Last year " + pc(1 - _GIM["gas_due_2028_kept_after_one_year"]) + " of the signed gas due in 2028 was cancelled within a year, and " + pc(sum(_GI["fate_ia_signed"]["due_2026_12_to_2027_05"]["by_group"]["all"]["share"].get(k, 0) for k in ("listed_same_date", "listed_earlier"))) + " of the signed MW due by the summer 2027 peak kept its date",
     "Signed 2028 gas held and secured: Texas keeps about its " + pc(_GIM["reference_margins"]["now"], 2) + " reference margin on our path in 2028–2029. Cancellations or slips above last year’s rates: Texas falls below the reference from 2028 on our P50 path, with more SB6 curtailment hours and more of the Texas build on on-site power (WP86)"),
    ("Mid-Jan 2027 (est.)", "TSMC Q4 2026 results and 2027 guide (date not confirmed; 14 or 21 January)", "N3/N2 and CoWoS capacity; capex; the effect of 2027 prices on margin", "Raises or lowers the logic ceiling (sets " + pc(WHO[2027]["logic"]) + " of 2027 runs); tests TSMC’s pricing power"),
    ("19 Jan 2027", "The new Texas governor takes office (Hinojosa promised a stop on data-center approvals until the Legislature acts)",
     "Orders to TCEQ on data-center permits; data-center bills named as emergency items for the session",
     "A permit stop holds " + hu(_TX8["permit_stop_nameplate_mw"] / 1000, 1) + " GW of Texas on-site nameplate for 2028: the reconciled chance that chips are the limit in 2028 goes from " + pce(_txr("base")) + " to " + pce(_txr("texas_permit_stop")) + ". ERCOT’s pause to the end of 2028: " + pce(_txr("ercot_pause_to_end_2028")) + ". No new Texas power in 2028: " + pcr(_txr("no_new_texas_power_pro_rata"), _txr("no_new_texas_power_texas_sites"))),
    ("19 Jan 2027 (est.), then monthly", "ERCOT’s Monthly Operational Overview: large load approved to energize and drawn (December data first; June data in mid-July)",
     "Approved load against " + hu(_EMN["approved_total_by_mid_2027_gw"]["p50"]) + " GW by June 2027 (" + hu(_EM["summary"]["approved_mw"]["last"] / 1000, 1) + " GW in November, flat since July); drawn load against growth of about 200 MW a month (" + hu(_EM["summary"]["drawn_mw"]["mw_per_month"]) + " MW a month in 2026)",
     hu(_EMN["approved_total_by_mid_2027_gw"]["p50"]) + " GW or more by June: our " + hu(_EMO["2027"][1], 1) + " GW of 2027 ERCOT hookups holds. Under " + hu(_EMN["approved_total_by_mid_2027_gw"]["p10"]) + " GW: our low end or below, and the 2027 chance that chips are the limit falls to " + pcr(_esp("count_2026_slow_2027"), _esp("count_2026_p10_2027")) + " of base runs (" + pcr(_esp("count_2026_slow_2027", "reconciled"), _esp("count_2026_p10_2027", "reconciled")) + " reconciled; WP84)"),
    ("Late Jan 2027", "SK hynix and Samsung results", "Operating margin against 80% and 77%; capex for 2028 capacity", "More 2028 capacity brings the DRAM surplus forward"),
    ("Late Jan to mid-Feb 2027 (est.)", "Corning Q4 2026 results; Fujikura’s October–December results",
     "Corning’s Optical Communications margin against 22.4% of sales in Q3 2026 and Enterprise growth (+84% in Q3); new multi-year fiber deals; Fujikura’s operating margin",
     "A margin that falls while volumes grow says the fiber rent passes to buyers. More multi-year deals and price rises say the shortage runs into 2027 deliveries: fiber caps US chips in " + pc(FB["by_year"]["2027"]["bottom_up"]["p_ceiling_below_chips_us"]) + " of 2027 draws on our fiber per GW and " + pc(FB["by_year"]["2027"]["trendforce_intensity"]["p_ceiling_below_chips_us"]) + " at TrendForce’s shares (WP63); in the gap model’s own draws, in all 20 reconciliation worlds, that puts 2027 at " + pcr(FG["cases"]["bottom_up|queue"]["reconciled"]["2027"], FG["cases"]["bottom_up|own"]["reconciled"]["2027"]) + " chips on our fiber per GW and " + pcr(FG["cases"]["trendforce_intensity|queue"]["reconciled"]["2027"], FG["cases"]["trendforce_intensity|own"]["reconciled"]["2027"]) + " at TrendForce’s shares, against " + pc(FG["base_reconciled"]["2027"]) + " in the call (WP64)"),
    ("28 Jan and 4 Feb 2027", "Hyperscaler results: 2027 capex guides", "Growth against the +41% in our base; any word on 2028. For Alphabet, Amazon, Meta and Microsoft together: $" + hu(_CX[1]) + "B or less says that money caps chips; more than $" + hu(_CX[2]) + "B says that money is ample", "The largest single input: sets money for 2027 and 2028. Global chips in 2028 are about " + hu(_CG["ours"][2]) + " GW if money caps them and " + hu(_CG["money_x1_3"][2]) + "–" + hu(_CG["at_capacity"][2]) + " GW if it does not. A sum of about $" + r10(_CGT["2027"]) + "B or less turns 2027 to chips; about $" + r10(_CGT["2028"]) + "B or more turns 2028 to power (WP98)"),
    ("Late Jan 2027 (est.)", "GE Vernova Q4 2026 results and orders (date not yet set; the 4Q25 call was on 28 January 2026)", "Price per kW of new orders; slot reservations (58 GW in Q3); the 2027 Power guide and the 2026 change in the margin in its equipment backlog (+11 points in 2025); new gas contracts in 2027 (its end-2027 goal needs at least about " + r10(TS["display"]["orders_floor_2027_gw"]) + " GW)",
     "Falling reservations say that power-side orders slow before 2028. Our 2029–2030 turbine path needs a backlog-margin rise of about " + hu(TS["display"]["backlog_reading"]["x_bar_whole"][0]) + "–" + hu(TS["display"]["backlog_reading"]["x_bar_whole"][1]) + " points, the 2025 pace; a small rise says the 2026 price gains went to cost. The share price already pays for our 2030 turbine rent kept for good (section 4)"),
    ("By 29 Jan 2027 (asked)", "FERC’s order on PJM’s Reliability Backstop Procurement rules (filing ER27-454; the procurement starts on 1 March 2027)",
     "Whether FERC accepts the rules, with their charges on the load-serving entities of new large loads, and PJM’s waiver of the tariff’s backstop auction if 2029/30 clears short",
     "New supply bought outside the auction takes the plant owners’ rent after the collar toward none (k toward 0). " + _ipp_pays()[1] + "; our P50 keeps " + hu(IP["display"]["k_ours"]["p50"], 1) + " of it (section 4)"),
    ("29 Jan to 31 Mar 2027", "ERCOT: the final Batch Zero classes (withdrawals and cuts until 29 January; the commission decides contested cases by 31 March), then the Batch Zero study (report on 8 October 2027)",
     "The verified data-center base load in ERCOT’s 2028 study year (Advancing, Committed and net-metering loads): " + hu(_ER8["dated_by_end_2028_gw"][0], 1) + "–" + hu(_ER8["dated_by_end_2028_gw"][1], 1) + " GW after the December audit, against " + hu(_ER8_THR, 1) + " GW of ERCOT grid hookups in our model for 2027 and 2028",
     "Below " + hu(_ER8_THR, 1) + " GW: ERCOT leaves grade 2 for 2028, and the dated share of 2028 power falls from " + pc(EV28["grades"]["1"]["share"] + EV28["grades"]["2"]["share"]) + " to about " + pc(_ER8_LOW) + ". A new stop into the second half of 2027 moves Texas load from 2027 into 2028"),
    ("Mid-Feb 2027 (est.)", "Georgia Power’s quarterly large-load report for the fourth quarter of 2026 (Georgia PSC)",
     "The load that committed customers will draw by the winter of 2028/29: " + hu(_SE8["dated_by_end_2028_gw"][0], 1) + " GW in the reports of November 2025 and May 2026, against " + hu(_SE8_THR, 1) + " GW of SERC grid hookups in our model for 2027 and 2028",
     "Below " + hu(_SE8_THR, 1) + " GW: SERC leaves grade 2 for 2028, and the dated share of 2028 power falls from " + pc(EV28["grades"]["1"]["share"] + EV28["grades"]["2"]["share"]) + " to about " + pc(_SE8_LOW)),
    ("Mid-Feb 2027 (est.)", "Vertiv Q4 2026 results and the 2027 guide",
     "The 2027 sales guide against about $" + hu(VR["display"]["rule_2027_sales_b"]["lead"], 1) + "B (the rent model’s cooling-gear link, half a year ahead of our power path), about $" + hu(VR["display"]["rule_2027_sales_b"]["q4_run_rate_flat"], 1) + "B (the Q4 run rate held flat; also Vertiv’s 21% frame) and $" + hu(VR["display"]["rule_2027_sales_b"]["same_year"], 1) + "B (the gear counted in the same year as the power); organic orders and the 2027 margin guide",
     "Near $" + hu(VR["display"]["rule_2027_sales_b"]["lead"], 1) + "B: the link path holds, and the price still needs Vertiv’s 2030 frame. Near $" + hu(VR["display"]["rule_2027_sales_b"]["q4_run_rate_flat"], 1) + "B or below: fewer halls are fitted for late 2027 and 2028, a sign that power arrives below our path. $" + hu(VR["display"]["rule_2027_sales_b"]["same_year"], 1) + "B or more: the gear tracks the power build in the same year; re-run the rent model with a shorter lead (section 4)"),
    ("Late Feb 2027 (est. 24 Feb)", "Nvidia Q4 FY2027 results and the Q1 FY2028 guide", "Gross margin against the 71–72% guide; the fiscal 2028 outlook, about $" + hue(_NVL["outlook_cy_b_p10_p50_p90"][1]) + "B of data-center revenue in calendar 2027, against the $" + hue(_NVL["funded_b_p10_p50_p90"][1]) + "B that our buyers fund; the Q1 FY2028 revenue guide against about $" + hu(NV["display"]["rule_q1_guide_b"]["money"]) + "B (our money path) and about $" + hu(NV["display"]["rule_q1_guide_b"]["outlook"]) + "B (Nvidia’s outlook)",
     "A lower margin is the price valve at work. An outlook at or above that level says that money is ample. At $" + hu(NV["display"]["price"], 2) + " the share price " + ("already pays for our money path" if _nv_state() == "at" else "pays for more than our money path with the rent kept") + "; a guide of $140B or more says money is above our P50 (section 4)"),
    ("Feb–Mar 2027, quarterly", "Year-end counts of JLL, Wood Mackenzie and CBRE", "US data-center capacity delivered and under construction. A 2027 pace of 26 GW or more (about 6.5 GW a quarter) supports our power path; 23 GW or less supports the slower pace", "Decides whether power arrives or is slow. On our basis, a full-year 2027 count of " + hu(_WBT["2028"]) + " GW or less turns 2028 to power, and about " + hu(_WBT["2027"]) + " GW or more turns 2027 to chips (WP97). With the capex guides it points to one of the four worlds in the table above"),
    ("Early Mar 2027 (est.)", "Broadcom Q1 FY2027 results, the Q2 FY2027 AI revenue guide and the fiscal 2028 view",
     "The Q2 FY2027 AI revenue guide against about $" + hu(AV["display"]["rule_q2_ai_guide_b"]["money"], 1) + "B (our money path and Broadcom’s own outlook), about $" + hu(AV["display"]["rule_q2_ai_guide_b"]["money_p10"], 1) + "B (our P10) and about $" + hu(AV["display"]["rule_q2_ai_guide_b"]["money_p90"], 1) + "B (our P90); the fiscal 2028 AI view against about $" + hu(AV["display"]["rule_fy2028_ai_b"]["broadcom_view"]) + "B (our money path gives about $" + hu(AV["display"]["rule_fy2028_ai_b"]["money"]) + "B); the gross margin as rack systems carry more memory",
     "Near $" + hu(AV["display"]["rule_q2_ai_guide_b"]["money_p10"], 1) + "B, or a fiscal 2028 view cut toward $" + hu(AV["display"]["rule_fy2028_ai_b"]["money"]) + "B: toward chips (money) as the limit. Above about $" + hu(AV["display"]["rule_q2_ai_guide_b"]["money_p90"], 1) + "B with about $" + hu(AV["display"]["rule_fy2028_ai_b"]["broadcom_view"]) + "B held: the buyers Broadcom serves fund more custom chips than our money path. At $" + hu(AV["display"]["price"], 2) + " the share price needs about all of the 2030 AI rent kept for good (section 4)"),
    ("Each quarter of 2027", "TrendForce contract prices", "NAND should fall from 1Q 2027; standard DRAM first falls in 1Q 2028", "A DRAM fall in 4Q 2027 is the bear case (2028 pool about $" + hu(R["cases"]["memory_turns_in_4q27"]["pool_b"]["2028"][1]) + "B)"),
    ("May 2027 (est.)", "ERCOT’s report on capacity, demand and reserves (CDR), the first since December 2025, on a load forecast built from the Batch Zero list",
     "The 2027 summer margin on the new forecast. On ERCOT’s November 2026 resource list our rebuild gives " + pc(_egm("2027", "ercot_dec2025_forecast"), 1) + " at ERCOT’s December 2025 load forecast and " + pc(_egm("2027", "actuals_path_p50"), 1) + " on actual 2026 load plus our path (net-peak hour)",
     "10% or more for 2027 and above zero for 2028: generation does not hold back Texas approvals. Below zero for 2027: ERCOT can lean on SB6 curtailment, and on-site power becomes the main Texas path (WP85)"),
    ("31 May 2027", "Texas legislative session ends", "Rules for large loads and on-site gas; any stop on new data-center power; most bills filed so far would take effect on " + iso_long(SO["sessions_2027"]["texas"]["most_bills_effective"]), "Decides whether Texas on-site projects are financeable, and whether a stop reaches 2028 power (Texas is " + pcr(_TX8["share"], _TX8["share_high"]) + " of it)"),
    ("2H 2027", "The 2028 HBM talks", "Volume and price for 2028", "A cut says that buyers hold stock from the 2027 contracts"),
    ("End of 2027", "On-site power in operation or under construction (Cleanview; EIA-860M)", "About 38 GW or more supports our on-site line; less than about 30 GW does not. The count was " + hu(_CV, 1) + " GW in October 2026", "On-site power is the largest part of our gap to the outside views on power"),
]


def sec_cat():
    t = table(["Date", "Event", "What to look for", "What it does to the view"],
              [[(E(a), "k"), E(b), E(c), E(d)] for a, b, c, d in CATALYSTS], colw=["14%", "21%", "32%", "33%"])
    fw = {w["id"]: w for w in RC["four_worlds"]["sets"]["reconciled"]}

    def cell(wid):
        w = fw[wid]
        ss = RC["four_worlds"]["texts"][wid]["short_side"]
        return (f"<span class='big'>{pce(w['p_chips_bind']['2028'])}</span>"
                f"<span class='r2'>weight {pc(w['p_world'])} {DOT} short side: {E(ss[:1].lower() + ss[1:])}</span>")
    g2 = table(["Chance that chips are the limit in 2028", "Power arrives: 2027 deliveries of 26 GW or more",
                "Power is slow: 2027 deliveries of 23 GW or less"],
               [[(f"Money caps chips: 2027 capex of ${hu(_CX[1])}B or less", "kw"), cell("caps_arrives"), cell("caps_slow")],
                [(f"Money is ample: 2027 capex above ${hu(_CX[2])}B", "kw"), cell("ample_arrives"), cell("ample_slow")]],
               cls="grid2", colw=["34%", "33%", "33%"])
    return f"""
<section>
{h2('9', 'cat', 'Catalysts and signposts')}
<p>The next ten weeks carry most of the tests. The results season of late January and early February sets the money input for 2027 and 2028.</p>
<h3>The two signposts that decide the 2027{NDASH}2028 call</h3>
<p>The test against outside reports left two open questions. Does money cap chips? Does power arrive? Each one has a dated signpost with a threshold. Together they point to one of four worlds {lb('E')}.</p>
{keep(g2)}
<p class="note aft">Capex is that of Alphabet, Amazon, Meta and Microsoft together. Deliveries are new US data-center capacity in 2027 as JLL, Wood Mackenzie and CBRE count it. Between the thresholds the result does not point to a world. The weights are our judgment after the test.</p>
<p><b>One reading moves the weights; it does not pick a world</b> {lb('E')}. We measured how far the weights must move (<code>recon/weights_breakeven.py</code>). The odds are linear in the weights. For a 2027 count we used the model’s own runs as the evidence: the {hu(WB['part_b_readings']['runs_per_cell'])} runs of each of the {WB['part_b_readings']['cells_checked']} worlds, re-run and checked against the stored results. 2028 turns to power when the weight on the slow power worlds rises from {pc(_WBA['a_now'])} to {pc(_WB8['a_turn_at_b_now'])}, or with a full-year 2027 count of {hu(_WBT['2028'])} GW or less on our basis ({hu(_WBR[0], 1)}{NDASH}{hu(_WBR[1], 1)} GW for a count error of {pcr(WB['part_b_readings']['s_m'][0], WB['part_b_readings']['s_m'][-1])}). Money alone turns 2028 only if the weight on ample money rises from {pc(_WBA['b_now'])} to {pc(_WB8['b_turn_at_a_now'])}. 2027 turns to chips when the slow weight falls to {pc(_WBA['years']['2027']['a_turn_at_b_now'])}, or at a count of about {hu(_WBT['2027'])} GW. So the 23 GW signpost sits at the model’s own turn for 2028, but one count there moves the weight on the slow power worlds only from {pc(_WBA['a_now'])} to {pc(_WBL['w_slow'])}, and 2028 sits at {pce(_WBL['p_chips_bind']['2028'])}. The reconciled weights expect a count of {hu(_WBD['p10_p50_p90_gw'][1], 1)} GW (P10 {hu(_WBD['p10_p50_p90_gw'][0], 1)}, P90 {hu(_WBD['p10_p50_p90_gw'][2], 1)}), so a count turns one of the two years in {_q(_WBD['p_below_turn_2028'] * 100, 0) + _q(_WBD['p_at_or_above_turn_2027'] * 100, 0)}% of outcomes ({pc(_WBD['p_below_turn_2028'])} below the 2028 turn, {pc(_WBD['p_at_or_above_turn_2027'])} at or above the 2027 turn).</p>
<p><b>The capex guides can turn a year</b> {lb('E')}. We read the January sum of the four 2027 capex guides (Alphabet, Amazon, Meta and Microsoft) against the model (<code>recon/capex_guide_reading.py</code>). In the money model, their 2027 capex has a correlation of {hu(CGR['link']['rho_zG_z2027'], 2)} with the 2027 money ceiling. In our central reading the guide moves the chips but not the power build, because most of the power that switches on in 2027 is built or under way {lb('I')}. Then a sum of ${hu(_CGT['2027'])}B or less turns 2027 to chips (${hu(_CGE['2027'][0])}{NDASH}{hu(_CGE['2027'][1])}B for a guide error from 3% to 10%), and a sum of ${hu(_CGT['2028'])}B or more turns 2028 to power (${hu(_CGE['2028'][0])}{NDASH}{hu(_CGE['2028'][1])}B). Between the two, neither year turns: at $1,100B, about the consensus for the same four companies, 2027 stays at {pce(_CGW[1100.0]['p_chips_bind']['2027'])} and 2028 is at {pce(_CGW[1100.0]['p_chips_bind']['2028'])}. If a weak guide also slows the power build (our bound), no sum from $800B to $1,500B turns 2027 ({pc(min(_CGB7))} to {pc(max(_CGB7), 1)}), and 2028 turns at ${hu(_CGB8)}B. That rests on our chip{NDASH}power link ({hu(_LC['stored_links']['rho_cp'], 1)}): at the ends of the links{RSQ} ranges (section 8), reading B turns 2027 too, at ${hu(_BL_B27['wide']['turn'])}B or less with no chip{NDASH}power link, and with a strong link ({hu(_BL_CP['narrow'], 1)}) only on the rows from ${hu(_BL_W27['sums_at_or_above_half'][0][0])}B to ${hu(_BL_W27['sums_at_or_above_half'][0][1])}B, where the share peaks at {pc(_BL_W27['highest']['p'], 1)}. If the guides run 10% below the year{RSQ}s capex, both turns are 10% lower: ${hu(_CGL['2027'])}B and ${hu(_CGL['2028'])}B. Our weights expect a sum near ${hu(_CGP['p10_p50_p90_b'][1])}B (P10 ${hu(_CGP['p10_p50_p90_b'][0])}B, P90 ${hu(_CGP['p10_p50_p90_b'][2])}B): at or below the 2027 turn in {pc(_CGP['p_at_or_below_turn_2027_a'])} of outcomes and at or above the 2028 turn in {pc(_CGP['p_at_or_above_turn_2028_a'])}. No model number moves.</p>
<h3>All dated events</h3>
{t}
<p class="note aft">Each quarter also: GPU rental indices, gross margins at Innolight and Eoptolink, fiber prices and lead times (TrendForce, CRU), the yield on new data-center developments, Census data-center construction (C30) and server imports (FT-900).</p>
</section>"""


def sec_built():
    mm = CAT["model_map"]
    t = table(["Version", "Date", "Kind", "What it added", "What it replaced"],
              [[(E(m["version"]), "k"), (E(m["date"]), "nw"), E(m["kind"]), E(m["what"]), E(m.get("replaces", "–"))] for m in mm],
              colw=["10%", "11%", "13%", "41%", "25%"])
    std = "".join(f"<li>{E(x)}</li>" for x in CAT["still_top_down"])
    return f"""
<section>
{h2('10', 'built', 'How it was built and where it lives')}
<p><b>The first model (6 December 2026) was top-down: analyst forecasts of chips and of power, with ranges. Between 10 and 13 December each top-down input was replaced by a bottom-up count.</b> The database now holds {CAT['n_assets']} data assets in {CAT['n_files']} files, a ledger of {len(LEDGER)} link-by-year rows and {len(SCEN)} model cases.</p>
{t}
<p class="note aft">WS numbers are the workstreams in README.md. A row gives the figures of its date. Later work moved some of them: the on-time base rates after the Nexus Hubbard permit (WP28), and the outside medians after Rystad’s outlooks (WP29). The decision page has the current figures.</p>
<div class="two">
<div class="box">
<h3>Still top-down</h3>
<ul>{std}</ul>
</div>
<div class="box">
<h3>Where to find it</h3>
<ul>
<li><b>The working doc</b> (five tabs: the main report; the reconciliation with outside reports; bottlenecks and rent; the supply chain, bottom-up; the database and model map): <a href="{DOC}">{DOC}</a></li>
<li><b>The test against outside reports.</b> <code>recon/inputs/outside_reports.json</code> holds the {RC['basis']['n_figures']} outside figures, each with its source, date, label and conversion. <code>recon/build_recon.py</code> makes <code>recon/out/recon.json</code> and <code>recon/out/scorecard.md</code>. Run it after each gap-model run. Then <code>recon/weights_breakeven.py</code> measures how far the weights must move and what a 2027 count does (<code>recon/out/weights_breakeven.json</code>; WP97). <code>recon/capex_guide_reading.py</code> reads the January capex guides in two ways and finds the sum that turns each year (<code>recon/out/capex_guide_reading.json</code>; WP98).</li>
<li><b>Views by world.</b> Credit, rent and the lab chains in the four worlds and under each set of weights: the keys <code>views</code> and <code>worlds</code> in <code>supply/credit/out/credit_balance.json</code>, <code>supply/rent/out/rent_balance.json</code> and <code>supply/chains/out/chains_balance.json</code>. The money test against the chip makers’ outlooks: <code>vendor_lens</code> in <code>supply/money/out/money_balance.json</code>.</li>
<li><b>The repository folder</b> <code>ai-power-vs-chips/</code>: README.md (every workstream), WORKPLAN.md (open rows with dates), catalog/out/CATALOG.md (every dataset), model/ and supply/ (scripts, inputs, outputs).</li>
<li><b>This report</b> is generated by <code>docgen/gen_summary_report.py</code> from the model outputs. Run it again after a model re-run.</li>
<li><b>Upkeep.</b> A scheduled task checks for dated releases twice a day and updates the models and the doc when a release is due.</li>
</ul>
</div>
</div>
</section>"""


CONV = [
    ("Nvidia revenue per facility GW", "Blackwell $20–22B; Vera Rubin $27–30B"),
    ("Custom accelerators per facility GW", "$6–8B for the chips; $11–13B with hosts and network"),
    ("IT, all-in, per facility GW", "GB300 about $25B; Vera Rubin about $32–34B (IT is about 70% of site cost)"),
    ("Shell and core per GW", "About $9.5B; $12–16B with cooling and electrical"),
    ("Power per GW of load", "On-site $2.3–3.0B; grid-served $2.5–4B"),
    ("Full site per AI-usable GW", "$35–48B; power is under 10% of it"),
    ("Debt per GW", "Shell and power $11–15B; GPUs $15–25B; full stack $26–40B (central about $33B)"),
    ("GPU rental", "$1 per GPU-hour is about $3.2B per GW-year (Blackwell)"),
    ("Facility watts per chip watt", "1.88× measured here; Epoch uses 2.23× and 2.5×"),
    ("Delivery on time", "Only 50–60% of planned capacity comes online on time (Goldman)"),
    ("Scale", "US data-center installed base about 47 GW at end-2025 (BNEF); our 2026" + NDASH + "2030 base case adds about "
     + hu(sum(BASE[y]["power_ai"][1] for y in YEARS)) + " GW of usable power for AI and about "
     + hu(sum(BASE[y]["chip_us"][1] for y in YEARS)) + " GW of AI chips (sums of the yearly P50 values)"),
]


def sec_conv():
    t = table(["Measure", f"Factor {lb('E')}"], [[E(a), E(b)] for a, b in CONV], colw=["34%", "66%"])
    return f"""
<section>
<h2 id="conv">Appendix. Conversion factors</h2>
<p class="note pre">Use these to turn GW into revenue, capex and debt. They are our estimates unless a source is named.</p>
{t}
<p class="foot">Generated on {AS_OF}. The base of gap model v4.11 dates from 13 December 2026; the test against outside reports uses outside figures as of {iso_long(RC['basis']['as_of'])}; the share prices of the ten checked names are from {iso_span(_PD[0], _PD[-1])}. On 20 December 2026 every script was re-run from the repo’s own inputs (WP102): 24 files moved by small amounts, and the call did not move. Numbers are rounded half-up. This is research for the reader’s own investment process. It has no valuation, no price targets and no recommendation to buy or sell a security.</p>
</section>"""


def build():
    body = "".join([sec_header(), sec_decision(), sec_call(), sec_recon(), sec_means(), sec_gap(), sec_links(), sec_rent(), sec_memory(),
                    sec_credit(), sec_scen(), sec_solid(), sec_cat(), sec_built(), sec_conv()])
    return ("<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            "<meta name=\"color-scheme\" content=\"light\">\n"
            f"<title>US AI build-out: chips against power, 2026{NDASH}2030. Summary for the investment view</title>\n"
            "<style>" + CSS + ".dimr{color:#777;font-weight:400}\ncode{font-size:12.5px;background:#f4f4f4;padding:1px 4px;border-radius:3px}\n</style>\n</head>\n<body>\n<div class=\"page\">\n"
            + body + "\n</div>\n<div id=\"tip\" role=\"tooltip\"></div>\n<script>" + JS + "</script>\n</body>\n</html>\n")


if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "report")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "ai_power_vs_chips_summary.html")
    doc = build()
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)
    print(f"wrote {path} ({len(doc):,} chars)")
