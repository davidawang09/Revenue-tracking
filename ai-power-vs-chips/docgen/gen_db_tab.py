"""Text of the doc tab "Database and model map", built from the catalog and the audit.

Usage (from ai-power-vs-chips/):  python3 -I docgen/gen_db_tab.py <out_dir>
Writes <out_dir>/db_tab.md. Run it after build_catalog.py, check_access.sh and
build_audit_2027_2028.py.
"""
import json, os, sys
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
HERE=(sys.argv[1].rstrip('/')+'/') if len(sys.argv)>1 else './'
C=json.load(open(ROOT+'catalog/out/catalog.json'))
A=json.load(open(ROOT+'catalog/out/audit_2027_2028.json'))
LG=json.load(open(ROOT+'catalog/out/bottleneck_ledger.json'))
from decimal import Decimal, ROUND_HALF_UP
def hu(v, nd=0):
    return str(hq(Decimal(repr(float(v))), Decimal(1).scaleb(-nd)))
def pc(x, nd=0):
    """Percent, half-up; a value exactly on a rounding edge (0.325) shows one more decimal (32.5%)."""
    v = Decimal(repr(float(x))) * 100
    if v.scaleb(nd) % 1 == Decimal('0.5'):
        nd += 1
    return hu(v, nd)+'%'
def on_edge(x):
    """True when a share sits exactly on a rounding edge of a whole percent (0.065)."""
    return Decimal(repr(float(x))).scaleb(2) % 1 == Decimal('0.5')
def sg(x):
    x=float(x); return ('+' if x>0 else '−' if x<0 else '')+hu(abs(x),1)
NUM={0:'No',1:'One',2:'Two',3:'Three',4:'Four',5:'Five',6:'Six',7:'Seven'}
cs=A['case_stats']; ds=A['depth_score']; NC=len(A['tornado'])
md=[]
md.append("# Database and model map")
md.append("<?claude block asof?> · repo folder `ai-power-vs-chips/`, branch `claude/bold-clarke-4osjaw` · built by `catalog/build_catalog.py`")
md.append("[I] **Bottom line.** The database is %d data assets in %d files, and each asset has one script that rebuilds it. The model began top-down on 6 December 2026 (three versions). It became bottom-up between 10 and 13 December: twelve builds, and each one replaced one assumed input with a count. %s inputs are still assumed. On 13 December a depth check graded every 2027–2028 input by how it was read. The direction of the call holds in %d of %d cases for 2027 and in %d of %d for 2028. The level is weaker: %s of the weight on the 2027 level rests on search text or estimated ratios, and %s of the weight on the 2028 level rests on one assumed input, the 2028 budgets. All 14 public data pulls that the scripts use were served on 13 December 2026. Six groups of sources do not open from this environment; the last table gives the cost of each and the fix. Two fixes are yours to make: a contact string for SEC EDGAR, and a Census API key."%(C['n_assets'], C['n_files'], NUM[len(C['still_top_down'])], cs['2027']['cases_p_chips_bind_above_half'], NC, cs['2028']['cases_p_chips_bind_above_half'], NC, pc(ds['2027']['weighted']['C']), pc(ds['2028']['weighted']['D'])))
md.append("## When and how the models were built")
md.append("<?claude block dia?>")
md.append("[F] Each row is one version of the gap model (`model/gap_model_v4.py`; earlier versions are kept beside it). The gap model compares US chips with US usable power, year by year, in 200,000 runs. A row gives the figures of its date. Later work moved some of them: the on-time base rates after the Nexus Hubbard permit (WP28), and the outside medians after Rystad’s outlooks (WP29). The decision page on the main tab has the current figures.")
rows=["| Version | Date | Kind | What it added | What it replaced |","|---|---|---|---|---|"]
for m in C['model_map']:
    rows.append("| %s | %s | %s | %s | %s |"%(m['version'], m['date'], m['kind'], m['what'].replace(' x ',' × '), m.get('replaces') or '–'))
md.append("\n".join(rows))
md.append("[E] Still assumed, not counted:")
md.append("\n".join("- %s"%s for s in C['still_top_down']))
md.append("[E] These workstreams check the model or read it. They are cases or separate outputs, not inputs to the base: arrivals from customs data (WS1), optics (WS5), racks and cooling (WS6), turbines for 2026–2028 (WS7), transformers (WS8), electricians (WS9), monthly trackers (WS10), the binding map (WS0), who carries idle chips and idle power (WS17), the lab chains (WS18), rent by link (WS23), the memory balance (WS24; it feeds the rent model and three cases) and its extension to 2029–2030 (WS25; it feeds the rent model and the memory check, not the gap model), the audit of 2027–2028, the test against outside reports (recon; it adds six cases and the grid of four worlds), the views by world (credit, rent and the lab chains), the credit market check (WP22), the memory makers against the Street (WP24) and the market checks against share prices (WP68–WP75: the turbine makers, the PJM plant owners, Nvidia, Broadcom and Vertiv). The dated updates at the top of this tab name the other checks added later.")

md.append("## Audit of 2027 and 2028: how each input was read")
md.append("[E] This section answers the request of 13 December to make sure that 2027 and 2028 are thorough. Each of the %d inputs for the two years now has an evidence grade. A grade says how the input was read. It is not a probability that the input is right. Script: `catalog/build_audit_2027_2028.py`. Full output, with the sources and the cross-check of every input and the move of the gap in all %d cases: `catalog/out/audit_2027_2028.md`."%(len(A['inputs']), NC))
md.append("- **A:** counted from named units (plants, fabs, sites, contracts) in primary documents opened in full, with an independent cross-check within 10%.\n- **B:** counted from named units; the key inputs come from documents opened in full; an independent cross-check within 25%.\n- **C:** key inputs rest on search-result text or on estimated ratios, or the cross-check is more than 25% off or absent.\n- **D:** assumed. No company or operator document states it.")
rows=["| Year | Weight on A | Weight on B | Weight on C | Weight on D | Inputs by grade |","|---|---|---|---|---|---|"]
for y in ('2027','2028'):
    w=ds[y]['weighted']; bs=ds[y]['base']; n=ds[y]['count_by_grade']
    # a year's weights add to 100%: when one sits on a rounding edge, the whole row shows one decimal
    nd=1 if any(on_edge(v[g]) for v in (w, bs) for g in 'ABCD') else 0
    rows.append("| %s | %s | %s | %s | %s | %s |"%(y, *[("%s (%s)"%(pc(w[g], nd), pc(bs[g], nd)) if w[g] or bs[g] else '0%') for g in 'ABCD'], ", ".join("%d %s"%(n[g], g) for g in 'ABCD')))
md.append("\n".join(rows))
md.append("[E] The weight is the share of runs in which an input sets new US AI capacity (weighted view; the base view is in brackets). So in 2027 no input is grade A, and 70% of the weight is on grade C. In 2028 one assumed input, money, carries 84%: no buyer has guided 2028 capex.")
def mv(cm):
    if not cm or not cm.get('n_cases'): return 'no case'
    lo=cm['low']['d_gap']; hi=cm['high']['d_gap']
    return sg(lo) if lo==hi else "%s to %s"%(sg(lo), sg(hi))
def sh(x): return '–' if not x else pc(x)
rows=["| Input | Grade: 2027, 2028 | Sets US additions: 2027, 2028 | Move of the 2027 gap in its test cases, GW | Move of the 2028 gap, GW | Weakest point | Next fix |","|---|---|---|---|---|---|---|"]
for r in A['inputs']:
    y7=r['by_year']['2027']; y8=r['by_year']['2028']
    rows.append("| %s | %s, %s | %s, %s | %s | %s | %s | %s |"%(r['name'], y7['grade'], y8['grade'], sh(y7.get('sets_us_additions_weighted')), sh(y8.get('sets_us_additions_weighted')), mv(y7.get('case_moves_gw')), mv(y8.get('case_moves_gw')), r['gap'], r['fix']))
md.append("\n".join(rows))
fl=A['sign_flips']
nar={y:[r['name'] for r in A['inputs'] if r['by_year'][y].get('narrow_for_grade')] for y in ('2027','2028')}
md.append("[I] What the audit says:")
md.append("\n".join([
 "- **The direction holds.** Chips set the US additions with a probability above 50%% in %d of %d cases for 2027 and in %d of %d for 2028."%(cs['2027']['cases_p_chips_bind_above_half'], NC, cs['2028']['cases_p_chips_bind_above_half'], NC),
 "- **The 2027 level does not.** Over the cases the 2027 gap runs from %s to %s GW (base %s). %d cases are within 2 GW of the base. In %d cases power is the limit, not chips: %s. For 2028 the range is %s to %s GW (base %s), and power is the limit in %d %s: %s."%(sg(cs['2027']['gap_p50_min']), sg(cs['2027']['gap_p50_max']), sg(cs['2027']['gap_p50_base']), cs['2027']['cases_within_2gw_of_base'], len(fl['2027']['power_binds_at_p50']), ", ".join("`%s`"%c for c in fl['2027']['power_binds_at_p50']), sg(cs['2028']['gap_p50_min']), sg(cs['2028']['gap_p50_max']), sg(cs['2028']['gap_p50_base']), len(fl['2028']['power_binds_at_p50']), "case" if len(fl['2028']['power_binds_at_p50']) == 1 else "cases", ", ".join("`%s`"%c for c in fl['2028']['power_binds_at_p50'])),
 "- **Ranges that are too narrow for their evidence.** A grade C or D input with a narrow P10–P90 range claims more than its evidence gives. 2027: %s. 2028: %s."%("; ".join(nar['2027']), "; ".join(nar['2028'])),
 "- **Fixed by contract or by documents for 2027–2028:** " + "; ".join("%s [%s]"%(f['what'], f['label']) for f in A['fixed_for_2027_2028']) + ".",
 "- **Not fixed:** " + "; ".join(A['not_fixed']) + ".",
]))
md.append("## How one run flows")
md.append("Run from `ai-power-vs-chips/`. Each script reads the outputs of the one before it.")
md.append("```\npython3 supply/money/build_money.py ...        # buyers' budgets, 2026-2030 (WS4c, WS21)\npython3 supply/us_share/build_us_share.py ...  # US share of chips (WS12, WS22)\npython3 model/gap_model_v4.py                  # chips against power, 200,000 runs (v4.11)\npython3 supply/credit/build_credit.py ...      # who carries idle chips and idle power (WS17)\npython3 supply/dram/build_dram.py ...          # memory balance 2026-2028 (WS24)\npython3 -I catalog/build_catalog.py            # index, record counts, ledger; fails if a file is missing\npython3 supply/rent/build_rent.py supply/rent/inputs/rent_inputs.json supply/rent/out/rent_balance.json\nbash catalog/check_access.sh catalog/access_urls.tsv catalog/out/access_check.tsv\npython3 -I catalog/build_catalog.py            # again: joins the rent note to each ledger row\npython3 -I catalog/build_audit_2027_2028.py    # grades of the 2027-2028 inputs; all cases\n```")
md.append("The exact arguments for every script are in the run-order block of `README.md`.")
md.append("## Data assets")
md.append("[F] One row per asset. “Records” is counted from the files by the catalog script. Access: open = a public file that the scripts download again; session = facts read in this work session from filings and press pages, kept in the input files with their sources; snippet = facts from search-result text only, because the page did not open.")
rows=["| Id | What | One record is | Records | Access | As of | Label |","|---|---|---|---|---|---|---|"]
for a in C['assets']:
    rc=a.get('record_counts') or {}
    recs="; ".join("%s %s"%("{:,}".format(v) if isinstance(v,int) else v, k.split('::')[-1].split('.')[-1] or 'rows') for k,v in rc.items()) or '–'
    rows.append("| %s | %s (%s) | %s | %s | %s | %s | %s |"%(a['id'], a['title'], a['ws'], a['record'], recs, a['access'], a['as_of'], a['label']))
md.append("\n".join(rows))
gaps=[a for a in C['assets'] if a.get('gap')]
if gaps:
    md.append("[E] Known gaps:")
    md.append("\n".join("- **%s:** %s"%(a['id'], a['gap']) for a in gaps))
md.append("## Access to granular data")
md.append("[F] Health check on 13 December 2026: one plain request for the first kilobyte of each file that the fetch scripts use. All 14 were served.")
rows=["| Pull | What it gives | HTTP |","|---|---|---|"]
what={'epoch_sites':'Epoch AI: US AI campuses, site by site','epoch_chip_sales':'Epoch AI: AI chip sales by product','epoch_chip_imports':'Epoch AI: AI chip imports by country (customs data)','eia_860m':'EIA-860M: every US generator, built and planned','eia_861m':'EIA-861M: electricity sales by state and sector','eia_steo':'EIA Short-Term Energy Outlook tables','census_ft900':'Census FT-900: imports by end use, monthly','census_c30':'Census C30: data-center construction spending','pjm_b9b':'PJM: data-center load adjustments by zone','pjm_load_tables':'PJM 2026 load forecast tables','ercot_capacity':'ERCOT: capacity changes by fuel','ercot_batch_zero':'ERCOT: large-load batch study','miso_ltlf':'MISO long-term load forecast','puct_59142':'Texas PUC docket 59142 (large-load rules)'}
seen=set()
import csv
for r in csv.DictReader(open(ROOT+'catalog/out/access_check.tsv'), delimiter='\t'):
    k=r.get('id') or r.get('name') or list(r.values())[0]
    code=r.get('http_code') or r.get('http') or ''
    rows.append("| %s | %s | %s |"%(k, what.get(k,''), code))
md.append("\n".join(rows))
md.append("[F] Sources that we cannot read in full, what that costs, and the fix:")
rows=["| Host | What it holds | Status | What it costs us | What would fix it |","|---|---|---|---|---|"]
for b in C['blocked_sources']:
    rows.append("| %s | %s | %s | %s | %s |"%(b['host'], b['holds'] if 'holds' in b else b.get('what',''), b['status'], b['cost'], b['fix']))
md.append("\n".join(rows))
md.append("**Two things that you can enable.** (1) SEC EDGAR asks automated clients to declare a contact in the request header. If you give a contact string that you accept for this, filings can be read at source and the [F2] labels on company numbers become [F]. We do not send personal details without that go-ahead. (2) The Census API needs a key. If you add one in the environment's settings, imports can be read by product code and country (servers, boards, transformers).")
md.append("## How it stays current")
md.append("- A scheduled task (“Supply-chain deep dive: check dated releases twice a day”) runs at 11:39 and 23:39 UTC. It pulls the repo, takes the first open row in `WORKPLAN.md` whose date has passed, does the work, and commits. Open rows now: the December signposts (the Texas PUC meeting of 17 December (its outcome is not found yet), the PJM 2029/30 auction about 22 December, EIA-860M on 23 December and the DOE rules on 24 December; the Oracle results and 10-Q, the site-tracker refresh and Micron’s results are done), the evidence for the 2027 power number, power per chip (a Vera Rubin site pair), TSMC's January results for the N3/N2 logic row, the results season of late January (with Samsung’s and SK hynix’s capex plans, which set the 2029–2030 memory balance; row 47), the re-runs of the test against outside reports at each signpost, and WS14 (the capex guides of 28 January to 4 February 2027, which also fold the memory tax into the base). A run that finds no row whose date has passed ends at once. Until 13 December 2026 the task ran every 5 hours; all open rows now wait for dated releases, so it runs less often. To stop the task, pause or delete it in the Claude app.\n- The catalog is rebuilt after every workstream. It stops with an error if a listed file is missing or a record count fails, so the index cannot drift from the files.\n- The ledger of bottlenecks (`catalog/out/bottleneck_ledger.csv`, %d rows: link × year) is rebuilt in the same run, with the rent note for each link. The audit is rebuilt after it."%len(LG['rows']))
out="\n\n".join(md)
open(HERE+'db_tab.md','w',encoding='utf-8').write(out); print(len(out), out.count(chr(34)), out.count(chr(92)))
