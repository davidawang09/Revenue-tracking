"""Text of the doc tab "Bottlenecks and rent", built from the model outputs.

Usage (from ai-power-vs-chips/):  python3 -I docgen/gen_rent_tab.py <out_dir>
Writes <out_dir>/rent_tab.md. Numbers come from the JSON outputs (half-up rounding);
the sentences are in this file. Run it after build_dram.py, build_catalog.py,
build_rent.py and build_catalog.py (again).
"""
import json, re, os, sys
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
HERE = (sys.argv[1].rstrip('/') + '/') if len(sys.argv) > 1 else './'
R = json.load(open(ROOT + 'supply/rent/out/rent_balance_raw.json'))  # WP76: raw values, so each shown number is rounded once
LG = json.load(open(ROOT + 'catalog/out/bottleneck_ledger.json'))
D = json.load(open(ROOT + 'supply/dram/out/dram_balance.json'))
G = json.load(open(ROOT + 'model/results/gap_results_v4.json'))
BM = json.load(open(ROOT + 'supply/binding_map/out/binding_map.json'))['who_binds']['weighted_70_30']  # WP105: shares from the binding map, not typed in
OLD = open(ROOT + 'docgen/static/rent_tab_sources.md', encoding='utf-8').read()

def h(x, nd=0):
    return str(hq(Decimal(str(x)), Decimal(1).scaleb(-nd)))
def b(x):
    return h(x, 1) if abs(x) < 9.95 else "{:,}".format(int(h(x, 0)))
def pct(x, nd=0):
    # A share on a rounding edge (x.5%) shows one decimal, so it does not
    # read one point high (WP105).
    v = Decimal(str(x)) * 100
    if nd == 0 and abs(v) % 1 == Decimal('0.5'):
        nd = 1
    return h(v, nd) + '%'
def sp(x, nd=1):
    v = Decimal(str(x)) * 100
    t = h(abs(v), nd)
    return ('+' if v > 0 else '−' if v < 0 else '') + t + '%'
def rng(v):
    return "%s (%s–%s)" % (b(v[1]), b(v[0]), b(v[2]))
def gapf(g):
    return ('+' if g > 0 else '−') + h(abs(g), 1)

L = {o['id']: o for o in R['rent_links']}
order = sorted(L, key=lambda k: -L[k]['rent_now_b'][1])
pool = R['pool']; ck = R['checks']; V = R['valve']; C = R['cases']
T = pool['total_b']; GB = pool['by_group_b']; gs = pool['group_share_p50']; ps = pool['by_side_b']['power']
led = {(r['link_id'], r['year']): r for r in LG['rows']}
base = {r['year']: r for r in G['base']}
sc = {c: {r['year']: r for r in rows} for c, rows in G['scenarios'].items()}
suf = D['sufficiency']; pr = D['prices_6dp']; fr = D['for_rent_model']; W = D['wafers']; BT = D['bits']; DM = D['demand']   # WP108: prices from the six-decimal display twin
AC = D['ai_content_per_facility_gw_b']; GS = D['general_servers_five_hyperscalers']; hc = fr['hbm_contract_against_need']
W25 = D['ws25_2029_2030']; S25 = W25['standard_dram']; H25 = W25['hbm']; N25 = W25['nand']; WF = W25['wafers']
def pq(x, signed=False):
    # half-up percent; one more digit when the value sits on a rounding edge (x.5)
    v = Decimal(str(x)) * 100
    nd = 1 if (hq(abs(v), Decimal('0.1')) % 1) == Decimal('0.5') else 0
    return sp(x, nd) if signed else pct(x, nd)
mem_now = GB['memory']['2026']
mem_ai_now = sum(L[k]['rent_now_in_ai_bill_b'][1] for k in ('memory_dram', 'memory_hbm', 'memory_nand'))

label_now = {
 'memory_dram': "Standard DRAM: Samsung, SK hynix, Micron, CXMT",
 'memory_nand': "NAND flash and SSDs: Samsung, SK hynix, Kioxia, Micron, SanDisk",
 'memory_hbm': "HBM: SK hynix, Samsung, Micron",
 'nvidia': "Merchant accelerators: Nvidia", 'tsmc': "Leading-edge logic and CoWoS: TSMC",
 'custom_asic': "Custom-chip design partners: Broadcom", 'generation_owners': "Owners of existing power plants: PJM generators",
 'labor_contractors': "Site labor and electrical contractors", 'optics': "Optical modules and lasers: Innolight, Eoptolink",
 'turbines': "Gas turbines, engines and fuel cells: GE Vernova, Siemens Energy",
 'transformers': "Transformers and high-voltage gear: HD Hyundai Electric, Siemens Energy, Hyosung",
 'cooling_electrical': "Cooling and in-building electrical gear: Vertiv",
 'shells': "Data-center developers and landlords: Digital Realty, private developers",
 'substrates': "Substrates, T-glass and laminates: Nittobo, Ibiden, Unimicron",
 'racks': "Rack and server assembly: Quanta, Wiwynn, Foxconn"}
basis = {
 'memory_dram': "SK hynix Q3 2026: operating margin 80% on KRW 104.6T of revenue [F]. Samsung's chip division: KRW 106.5T of profit on KRW 147.1T [F2]. Micron's August quarter: revenue $54.2B, operating margin about 81% [F2]. Normal 28% [E]. CXMT is sized, not measured [E]. The split of each maker's profit by product is an estimate.",
 'memory_nand': "Kioxia, July–September: operating profit ¥1,995B on revenue ¥2.48T, 80% [F2]. SanDisk: revenue $11.0B in the quarter, gross margin 85% [F2]. The NAND parts of Samsung, SK hynix and Micron by split [E]. Normal 8% [E].",
 'memory_hbm': "Revenue about $65B a year: 4.3 EB at about $15 per GB (WS3), and SK hynix's HBM revenue of KRW 9.4T in Q2 [F2]. Margin 57–62% against a normal 32% [E]. Not measured: no maker reports HBM profit.",
 'nvidia': "Q3 FY2027: operating income $77.9B on revenue $115.8B, 67% [F2]. Normal 39%, its FY2020–FY2023 level [E].",
 'tsmc': "Q3 2026: operating margin 58.7% on $46.7B [F2]. Normal 42% [E]. AI is about 35% of revenue [E].",
 'custom_asic': "Broadcom AI revenue $22.3B in Q4 FY2026 [F2]. AI operating margin 58–62%, which the 61% margin of the chip segment allows, against 25% for design-service peers [E].",
 'generation_owners': "PJM capacity at $329 per MW-day on 134 GW, against about $95 before 2025 [F2, E]. PJM's market monitor puts the data-center part at $29.4B over the last four auctions, about $7.4B a year [F2].",
 'labor_contractors': "EMCOR electrical margin 13.3% against 7.5% [F2, E]. Data-center trades are paid about 32% more (WS9). Mostly estimated.",
 'optics': "Innolight: net margin 31%, gross margin 46.6% [F2]. Normal operating margin 12% [E].",
 'turbines': "GE Vernova Power margin 21.4% (+800 bp in a year). Siemens Energy gas 16.4% (13%) [F2]. Normal 10–11% [E].",
 'transformers': "HD Hyundai Electric 24.1%. Siemens Energy grid 18.9% [F2]. Normal 7–8% [E].",
 'cooling_electrical': "Vertiv adjusted operating margin 25.2% [F2]. Normal 12% [E].",
 'shells': "Digital Realty: 11.6% expected yield on a $22B, 1.5 GW pipeline [F2]. Normal 7–9% [E]. Applied to about 5 GW of leases [E].",
 'substrates': "T-glass prices +30% in 2026 [F2]. The profit pool is small [E].",
 'racks': "Quanta gross margin 4.75% (6.84% a year before) [F2]. No excess margin."}
def lr(i, y): return h(led[(i, y)]['headroom_ratio_p50'], 2)
ledst = {
 'memory_dram': "Short: bits made are %s× bits wanted in 2026 and %s× in 2027; surplus in 2028 (%s×)" % (lr('dram', 2026), lr('dram', 2027), lr('dram', 2028)),
 'memory_nand': "Short in 2026 (%s×); surplus from 2027 (%s×)" % (lr('nand', 2026), lr('nand', 2027)),
 'memory_hbm': "Loose in GW (%s× in 2027): the makers plan about %s more bits than the model's chip count needs" % (lr('hbm', 2027), pct(hc['planned_over_needed']['2027'][1])),
 'nvidia': "Chips sold out in 2026–2027; money binds from 2028", 'tsmc': "N3/N2 logic tight in 2027 (%s×)" % lr('logic', 2027),
 'custom_asic': "Volume contracted", 'generation_owners': "Power binds in 2026–2027; PJM is 6.8 GW short of its reliability need",
 'labor_contractors': "Loose nationally (%s× in 2027); short in 20%% of runs in 2028" % lr('labor', 2027),
 'optics': "Loose (%s× in 2026, %s× in 2028)" % (lr('optics', 2026), lr('optics', 2028)),
 'turbines': "On-site power is part of the link that binds in 2026–2027",
 'transformers': "Loose against the data-center need alone; the whole market is tight",
 'cooling_electrical': "Liquid cooling tight in 2027 (%s×) and 2028 (%s×)" % (lr('cooling', 2027), lr('cooling', 2028)),
 'shells': "Power binds in 2026–2027; idle power from 2028", 'substrates': "Tight in 2027 (%s×)" % lr('substrates', 2027),
 'racks': "Loose (%s× in 2027)" % lr('racks', 2027)}
vd = L['memory_dram']['volume_index_p50']
why = {
 'memory_dram': "2027: short by %s; contract prices rise through 1H27 and level off; %s of volume is price-locked. 2028: a surplus of %s if announced fabs are carried out; prices fall from 1Q28 while bits sold rise by %s, so the year's rent holds and the exit rate does not. 2029–2030 (WS25): at the year-before price, bits on offer are %s× and %s× the bits wanted; the price is about %s× the 3Q26 level by 2030 and rent per bit %s× the level now, on %s× the bits sold now. The widest range." % (
     pct(abs(suf['standard_dram']['2027'][1]), 1), pct(L['memory_dram']['locked_share_p50']['2027']), pct(suf['standard_dram']['2028'][1]), pct(vd['2028'] / vd['2027'] - 1),
    lr('dram', 2029), lr('dram', 2030), h(S25['price_vs_3q26']['base']['2030'][1], 2), h(L['memory_dram']['spot_index_p50']['2030'], 2), h(vd['2030'], 2)),
 'memory_nand': "Supply passes demand in 2027 (bits +25–30%% [F]); contract prices fall from 1Q27. Volume holds the 2027 rent; price takes the 2028 rent. 2029–2030 (WS25): bits on offer are %s× and %s× the bits wanted; the price is %s× the 3Q26 level by 2030 and rent per bit %s× the level now, but bits sold rise to %s× the level now, so the rent rises again." % (
     lr('nand', 2029), lr('nand', 2030), h(N25['price_vs_3q26']['2030'][1], 2), h(L['memory_nand']['spot_index_p50']['2030'], 2), h(L['memory_nand']['volume_index_p50']['2030'], 2)),
 'memory_hbm': "2027 is contracted: price +121%% and bits +50–60%% [F]. Buyers need fewer bits than the makers plan, so the 2028 volume and price are open. 2029–2030 (WS25): the makers plan %s and %s more bits than the chip count needs; bits sold grow by %s and %s a year, and rent per bit falls to %s× the 2026 level by 2030 (%s× in 2028)." % (
     pq(H25['planned_over_needed']['2029'][1]), pq(H25['planned_over_needed']['2030'][1]), pct(H25['bits_sold_growth']['2029'][1], 1), pct(H25['bits_sold_growth']['2030'][1], 1),
     h(L['memory_hbm']['spot_index_p50']['2030'], 2), h(L['memory_hbm']['spot_index_p50']['2028'], 1)),
 'nvidia': "The Q4 guide already cuts the operating margin from 67% to about 63%. Volume lifts 2027. From 2028 money sets the chip count, and custom chips pass Nvidia in GW in 2029.",
 'tsmc': "Earns little for a sole source. Reports say prices rise by up to 10% from January 2027 [Fs], while N3 is tight (1.11).",
 'custom_asic': "The margin holds and volume grows from 8.9 GW to 27.9 GW (WS21).",
 'generation_owners': "Locked by the cleared auctions and the $175–325 collar through 2029/30. Open in both directions after that.",
 'labor_contractors': "Follows the power build, half a year ahead. Falls when idle power slows new starts.",
 'optics': "Supply is 1.6× demand in 2027 and 2.6× in 2028, and margins are three times normal. The first link to lose its rent.",
 'turbines': "GE Vernova prices its 2026 orders about 50% above 2025's per kW (10–20 points like for like), and the book covers 5–6 years [F]. Reported rent rises whatever new orders do.",
 'transformers': "Makers hold 4–5 years of orders. New plants arrive in 2027–2029.",
 'cooling_electrical': "Tight in 2027 (1.10) and 2028 (1.22). Ships half a year ahead of the power build. New orders slow when idle power builds.",
 'shells': "Grows as leases signed in 2025–2027 deliver. It holds only if the tenant pays (WS17, WS18).",
 'substrates': "Tight in 2027 (1.11). Loose in 2028, after T-glass capacity triples.",
 'racks': "No rent to lose."}
fo = {
 'memory_dram': "Fixed: agreements cover more than half of SK hynix's 2027–2028 capacity; some carry price ceilings or floors [F]. Open: the 2028 price.",
 'memory_hbm': "Fixed: 2027 volume and price [F]. Open: the 2028 talks (2H 2027), with planned bits about %s above the need." % pct(hc['planned_over_needed']['2027'][1]),
 'memory_nand': "Fixed: Kioxia aims at 50% cover in 2028 [F]. Open: contract prices from 1Q27.",
 'nvidia': "Fixed: the Q4 guide (gross margin 71–72%) [F2]. Open: prices when money binds in 2028.",
 'custom_asic': "Fixed: Broadcom's fiscal 2027 AI revenue guide of $125B [F2]. Open: the partner's margin as buyers design more in-house.",
 'tsmc': "Fixed: 2027 prices [Fs]. Open: a second rise for 2028.",
 'optics': "Open: prices, with supply at 1.6× demand in 2027.",
 'substrates': "Fixed: T-glass prices (Nittobo plans no further rise) [F]. Open: a 20% shortfall of materials in 2027 would raise them.",
 'racks': "No rent.",
 'cooling_electrical': "Fixed: the 2027 backlog. Open: orders after idle power builds in 2028.",
 'turbines': "Fixed: the order book (GE Vernova: 122 GW of backlog and slots) [F2]. Open: prices of new slots.",
 'transformers': "Fixed: 4–5 years of orders. Open: new plants in 2027–2029.",
 'generation_owners': "Fixed: PJM auctions cleared through 2029/30, the last year of the price collar (the result of 22 December 2026 was at the cap). Open: the price after May 2030.",
 'shells': "Fixed: leases signed in 2025–2027. Open: whether each tenant pays.",
 'labor_contractors': "Open: follows site starts."}

md = []
md.append("# Bottlenecks and rent")
md.append("<?claude block asof?> · model v4.11 · `supply/rent/build_rent.py` (WS23, WS24, WS25) · `supply/dram/build_dram.py` · `catalog/out/bottleneck_ledger.csv`")
v28 = V['2028']['cases']; both = v28['nvidia_to_normal_and_memory_halves']
md.append("[I] **Bottom line.** The bottleneck and the rent are not at the same link. Usable power limits new US AI capacity in 2026 (supply is 0.73× the chips that arrive), but power-side suppliers earn only about $%sB a year above a normal margin, %s of the pool. About $%sB a year of supplier rent (P10–P90 $%s–%sB, at the Q3 2026 run rate) sits where sellers can change prices fast: memory $%sB (standard DRAM $%sB, NAND $%sB, HBM $%sB), Nvidia $%sB, TSMC $%sB and custom-chip partners $%sB. About $%sB of chip-side rent is inside the AI IT bill, which is about a third (%s) of what buyers pay for AI IT." % (
    b(ps['2026'][1]), pct(ck['power_side_share_of_pool_now']), b(T['2026'][1]), b(T['2026'][0]), b(T['2026'][2]), b(mem_now[1]),
    b(L['memory_dram']['rent_now_b'][1]), b(L['memory_nand']['rent_now_b'][1]), b(L['memory_hbm']['rent_now_b'][1]), b(L['nvidia']['rent_now_b'][1]),
    b(L['tsmc']['rent_now_b'][1]), b(L['custom_asic']['rent_now_b'][1]), b(ck['chip_side_rent_in_ai_bill_now_b'][1]), pct(ck['chip_side_rent_in_ai_bill_share_of_ai_it_spend'])))
md.append("[I] **2027 and 2028.** The pool rises to about $%sB in 2027 (P10–P90 $%s–%sB) and holds at about $%sB in 2028 ($%s–%sB). 2027 is mostly contracted: HBM volume and price are final (rent $%sB to $%sB), long-term agreements cover more than half of the capacity of SK hynix, and standard DRAM is short by %s (short in %s of runs; counted in WS24). 2028 is not contracted, and the year average hides a falling exit rate: by our count standard DRAM moves to a surplus of %s, and its contract price ends 2028 at %s× the 3Q26 level against %s× on the year average. If the cycle turns one quarter earlier, the 2028 pool is about $%sB. If the makers are right and the shortage lasts, it is about $%sB." % (
    b(T['2027'][1]), b(T['2027'][0]), b(T['2027'][2]), b(T['2028'][1]), b(T['2028'][0]), b(T['2028'][2]), b(L['memory_hbm']['rent_now_b'][1]), b(L['memory_hbm']['rent_path_b']['2027'][1]),
    pct(abs(suf['standard_dram']['2027'][1]), 1), pct(suf['p_short']['2027']), pct(suf['standard_dram']['2028'][1]), h(pr['standard_dram_base']['exit_2028_vs_3q26'][1], 2), h(pr['standard_dram_base']['avg_2028_vs_3q26'][1], 2),
    b(C['memory_turns_in_4q27']['pool_b']['2028'][1]), b(C['memory_shortage_to_2030']['pool_b']['2028'][1])))
md.append("[I] **2029–2030.** From 2028 the binding link is money (%s of runs), so buyers get leverage. The pool falls to about $%sB in 2029 (P10–P90 $%s–%sB) and is about $%sB in 2030 ($%s–%sB). Memory in 2029–2030 comes from a counted balance, fab by fab (WS25), not from the rule. Standard DRAM is in surplus: at the year-before price, bits on offer are %s× the bits wanted in 2029 and %s× in 2030, and the contract price falls to %s× the 3Q26 level in 2029 and %s× in 2030. Bits sold still rise to %s× the 2026 level by 2030, so memory rent is $%sB in 2029 and $%sB in 2030. Memory's share falls from %s to %s. The share of custom-chip partners, the foundry and the power side rises from %s to %s. Power-side rent still rises in the income statement ($%sB to $%sB), because order books and leases signed in 2025–2027 convert; $%sB of the 2030 number is the developers' lease premium, which is paid only if tenants pay." % (
    pct(BM['2028']['money']), b(T['2029'][1]), b(T['2029'][0]), b(T['2029'][2]), b(T['2030'][1]), b(T['2030'][0]), b(T['2030'][2]), lr('dram', 2029), lr('dram', 2030),
    h(S25['price_vs_3q26']['base']['2029'][1], 2), h(S25['price_vs_3q26']['base']['2030'][1], 2), h(S25['bits_sold_index']['base']['2030'][1], 1), b(GB['memory']['2029'][1]), b(GB['memory']['2030'][1]),
    pct(gs['memory']['2026']), pct(gs['memory']['2030']), pct(gs['foundry_custom']['2026'] + gs['power_side']['2026']),
    pct(gs['foundry_custom']['2030'] + gs['power_side']['2030']), b(ps['2026'][1]), b(ps['2030'][1]), b(L['shells']['rent_path_b']['2030'][1])))
md.append("[I] Rent and idle power are two sides of one number. When money sets the chip count, a price cut buys more chips: if Nvidia's excess margin went to normal and memory prices halved, the same budgets would buy about %s GW more US chips in 2028, %s of the gap between chips and power. So either the chip suppliers keep the rent and the power sits idle, or the rent falls and the chips fill the power. **Conviction:** high on the 2026 split (%s of it comes from reported company numbers); medium on 2027 (contracts, and a counted memory balance); low on the 2028–2030 levels, most of all memory." % (
    h(both['extra_us_gw'], 1), pct(both['share_of_gap_closed']), pct(ck['measured_share_of_pool_now'])))
md.append("[F2] **Correction, 13 December 2026.** The first version of this tab put the pool at $700B a year and memory at $481B. That count left out Kioxia, SanDisk and CXMT, and it under-sized Micron (its August quarter: revenue $54.2B, gross margin 87%). The numbers here replace it. The ranking of the links did not change; the size of memory did.")

md.append("## Where the bottlenecks are, by year")
md.append("[E] The call by year from gap model v4.11 (200,000 runs; the weighted view puts 30% on the government-pace power case).")
md.append("| Year | Link that sets new US AI capacity most often | US chips, GW | Usable power, GW | Gap, GW | Chips bind, weighted | Idle at year end |\n|---|---|---|---|---|---|---|")
who = {2026: "Usable power (%s of runs)" % pct(BM['2026']['power']), 2027: "Mixed: power %s, money %s, substrates %s, N3 logic %s" % tuple(pct(BM['2027'][k]) for k in ('power', 'money', 'substrates', 'logic')), 2028: "Money (%s); power %s" % (pct(BM['2028']['money']), pct(BM['2028']['power'])), 2029: "Money (physical chip ceilings not built for 2029–2030)", 2030: "Money (physical chip ceilings not built for 2029–2030)"}
for c in LG['calls']:
    y = c['year']; g = c['gap_gw_p50']
    idle = ("%s GW of chips" % h(c['idle_chips_end_gw_p50'], 1)) if c['idle_chips_end_gw_p50'] > 0 else ("%s GW of power" % h(c['idle_power_end_gw_p50'], 1))
    md.append("| %d | %s | %s | %s | %s | %s | %s |" % (y, who[y], h(c['us_chips_gw_p50'], 1), h(c['usable_power_gw_p50'], 1), gapf(g), pct(c['p_chips_bind_weighted']), idle))
md.append("[E] The ledger: supply over demand at P50, link by link. Chip links are in global facility GW; power links are in US facility GW; the two memory rows compare bits made with bits wanted. A link binds at 1.02 or less, or when it sets US additions in 30% of runs or more; it is tight below 1.25.")
names = {}; cells = {}
for r in LG['rows']:
    names[r['link_id']] = r['link']
    ra = r.get('headroom_ratio_p50'); st = r['status']
    if st.startswith('part of usable'): cell = "%s GW" % h(r['supply_p50'], 1)
    elif st.startswith('calibrated'): cell = "calibrated"
    elif st.startswith('sets the chip'): cell = "sets the chip count"
    elif st.startswith('short (raises'): cell = "%s× short" % h(ra, 2)
    elif st == 'loose (surplus)': cell = "%s× surplus" % h(ra, 2)
    else:
        s2 = st.replace('loose (short in ', 'loose; short in ').replace(' of runs)', ' of runs')
        cell = ("%s× %s" % (h(ra, 2), s2)) if ra is not None else s2
    cells.setdefault(r['link_id'], {})[r['year']] = cell
names['dram'] = "Standard DRAM market (a price, not a cap on chips)"; names['nand'] = "NAND market (a price, not a cap on chips)"
ordl = ['power', 'grid', 'onsite', 'transformers', 'labor', 'money', 'logic', 'substrates', 'cooling', 'plans', 'hbm', 'cowos', 'racks', 'optics', 'dram', 'nand']
md.append("| Link | 2026 | 2027 | 2028 | 2029 | 2030 |\n|---|---|---|---|---|---|")
for i in ordl:
    c = cells[i]
    md.append("| %s | %s |" % (names[i], " | ".join(c.get(y, '–') for y in (2026, 2027, 2028, 2029, 2030))))
md.append("[I] Read the two tables together. In 2026 one link is short: usable power. In 2027 four links share the limit. From 2028 no physical chip link is short (every one has %s or more of headroom), and the limit is what buyers can pay for. Memory is a different kind of row: a short memory market does not stop AI chips, because AI servers are served first. It raises the price of every server, and that takes money from the chip budget." % pct(min(led[(i, 2028)]['headroom_ratio_p50'] for i in ('logic', 'substrates', 'plans', 'hbm', 'cowos', 'racks', 'optics')) - 1))
mt = sc['memory_tax']; ss = sc['substrates_20pct_short_2027']; lo = sc['low_2027_memory_and_substrates']
md.append("[E] Three downside cases for 2027, added in the depth check of 13 December (the base does not change). Memory costs more than the money model assumed: the 2027 gap moves from %s to %s GW and chips set the additions in %s of runs (base %s). Substrate materials 20%% short of the plan (Unimicron's chairman, October 2026 [F]): %s GW, %s. Both together: %s GW, %s. One offset: if cloud capex grows by 50%% in 2027 (TrendForce [F]) and not by our 41%%, US chips are about 1.2 GW higher. 2028 moves by 0.3 GW or less in all three." % (
    gapf(base[2027]['gap'][1]), gapf(mt[2027]['gap'][1]), pct(mt[2027]['p_chips_bind']), pct(base[2027]['p_chips_bind']), gapf(ss[2027]['gap'][1]), pct(ss[2027]['p_chips_bind']), gapf(lo[2027]['gap'][1]), pct(lo[2027]['p_chips_bind'])))

md.append("## Where the rent sits now")
md.append("[E] Rent here means operating profit above a normal margin: revenue × (operating margin now − the margin before the AI build), or (price now − price before) × quantity. “Now” is the latest reported quarter × 4, mostly Q3 2026.")
md.append("<?claude block chart?>")
md.append("| Link | Rent now, $B a year (P10–P90) | Share of pool | Inside the AI bill, $B | State of the link in the ledger | Basis |\n|---|---|---|---|---|---|")
for k in order:
    o = L[k]; n = o['rent_now_b']
    if n[1] == 0:
        md.append("| %s | none | 0%% | none | %s | %s |" % (label_now[k], ledst[k], basis[k])); continue
    shp = o['share_of_pool_p50']['2026']
    md.append("| %s | %s (%s–%s) | %s | %s | %s | %s |" % (label_now[k], b(n[1]), b(n[0]), b(n[2]), pct(shp) if shp >= 0.005 else '<1%', b(o['rent_now_in_ai_bill_b'][1]), ledst[k], basis[k]))
md.append("| **All 15 links** | **%s (%s–%s)** | 100%% | **%s** | | %s of the pool is from reported company numbers |" % (b(T['2026'][1]), b(T['2026'][0]), b(T['2026'][2]), b(pool['in_ai_bill_b']['2026'][1]), pct(ck['measured_share_of_pool_now'])))
md.append("[I] Three things stand out.")
md.append("- **The scarce link earns little.** Power is the 2026 bottleneck, but its sellers cannot change prices fast: utility tariffs are regulated, the PJM capacity price is capped, turbines and transformers are sold from order books with fixed prices, and leases run 10–15 years. Rent needs three things together: a scarce product, a seller that is free to re-price, and a buyer that can pay.")
md.append("- **Memory is three quarters of the pool, and the AI bill pays about %s of it.** Standard DRAM and NAND earn about $%sB a year above a normal margin. HBM, the AI product, earns about $%sB. AI takes the wafers (HBM uses %s of the three large makers' DRAM wafers in 2026 and %s in 2027), and PCs, phones and general servers pay the price. So this rent does not come from a link that limits the AI build. It comes from a standard-DRAM market that is short by about %s (WS24)." % (
    pct(mem_ai_now / mem_now[1]), b(L['memory_dram']['rent_now_b'][1] + L['memory_nand']['rent_now_b'][1]), b(L['memory_hbm']['rent_now_b'][1]),
    pct(W['hbm_share_of_big3_wafers']['2026'][1]), pct(W['hbm_share_of_big3_wafers']['2027'][1]), pct(abs(suf['standard_dram']['2026'][1]))))
md.append("- **The sole source earns a quarter of its customer's rent.** TSMC earns about $%sB above its normal margin on all its revenue, and about $%sB on AI. Nvidia earns $%sB. Rack makers earn none: their gross margins fell as AI racks grew." % (b(L['tsmc']['rent_now_b'][1]), b(L['tsmc']['rent_now_in_ai_bill_b'][1]), b(L['nvidia']['rent_now_b'][1])))
mm = R['memo']
md.append("[F2] Two layers are outside the pool. Clouds are the buyers: Google Cloud and AWS together earn about $%sB a year more operating profit than their margins of a year ago would give (36.2%% against 23.7%%; 38.7%% against 34.6%%; secondary pages, provisional), and GPU rents rose through 2026 (an H100 on a one-year contract went from $1.70 to $2.35 an hour from October 2025 to March 2026). Neoclouds have no rent: CoreWeave's adjusted operating income in Q3 2026 ($%sB) covers %s× of its net interest ($%sB)." % (
    b(mm['compute_owners']['operating_margin_gain_vs_year_ago_b']), h(mm['neocloud']['adj_operating_income_q_b'], 2), h(mm['neocloud']['interest_cover_x'], 2), h(mm['neocloud']['net_interest_q_b'], 2)))

md.append("## How the rent moves with the bottlenecks")
md.append("[E] The path is a rule, not a forecast. Each year a link's pricing power on new business is multiplied by a factor set by its state: binds ×1.15 (1.05–1.30), tight ×1.00 (0.90–1.08), loose ×0.70 for a commodity-like seller (0.50–0.85) or ×0.87 for a differentiated one (0.75–0.95). Reported rent blends prices that contracts lock with prices on new business, times volume from the gap and money models. The three memory links are the exception: their bits sold and their rent per bit come from the memory balance, WS24 for 2027–2028 and WS25 for 2029–2030, so the rule does not set memory in any year.")
md.append("| Link | State used: 2027, 2028, 2029, 2030 | 2026 | 2027 | 2028 | 2030 (P10–P90) | Why |\n|---|---|---|---|---|---|---|")
for k in order:
    o = L[k]; p = o['rent_path_b']; s = o['state_used']
    if p['2026'][1] == 0:
        md.append("| %s | %s | none | none | none | none | %s |" % (o['name'], ", ".join(s[y] for y in ('2027', '2028', '2029', '2030')), why[k])); continue
    arrow = '▲' if p['2030'][1] > p['2026'][1] * 1.05 else ('▼' if p['2030'][1] < p['2026'][1] * 0.95 else '■')
    md.append("| %s | %s | %s | %s | %s | %s %s (%s–%s) | %s |" % (o['name'], ", ".join(s[y] for y in ('2027', '2028', '2029', '2030')), b(p['2026'][1]), b(p['2027'][1]), b(p['2028'][1]), b(p['2030'][1]), arrow, b(p['2030'][0]), b(p['2030'][2]), why[k]))
md.append("| **Pool** | | **%s** | **%s** | **%s** | **%s (%s–%s)** | |" % (b(T['2026'][1]), b(T['2027'][1]), b(T['2028'][1]), b(T['2030'][1]), b(T['2030'][0]), b(T['2030'][2])))
# WP107: the pool is the median of the summed draws, so the links' medians do not add to it. Say so, with the sums
# of the rows as shown (each row rounded once), so a reader who adds the rows sees why.
def _rows_shown(y):
    return sum(Decimal(b(L[k]['rent_path_b'][y][1]).replace(',', '')) for k in order if L[k]['rent_path_b']['2026'][1] != 0)
md.append("**Totals.** [E] Each link’s figure is its own median, and the pool is the median of the summed draws. The link rows add to $%sB in 2027, $%sB in 2028 and $%sB in 2030, against pool medians of $%sB, $%sB and $%sB. The table of 2027 and 2028 below works the same way." % (
    b(_rows_shown('2027')), b(_rows_shown('2028')), b(_rows_shown('2030')), b(T['2027'][1]), b(T['2028'][1]), b(T['2030'][1])))
md.append("[I] By period:")
md.append("- **2026, power binds.** Chips wait for power (%s GW idle at year end), so energized compute is scarce. Rent shows at the layers that can re-price: GPU rents and cloud margins rise, PJM capacity clears at the cap, GE Vernova prices its 2026 gas orders about 50%% above 2025's per kW (10–20 points like for like), and data-center yields reach 11.6%%. The chip makers lose nothing: buyers take the chips anyway. Memory makers gain most: AI takes the wafers, and every other buyer pays the higher price." % h(LG['calls'][0]['idle_chips_end_gw_p50'], 1))
md.append("- **2027, four links share the limit, and memory is contracted.** The pool reaches about $%sB. HBM rent rises from $%sB to $%sB on prices that are already agreed. TSMC's rent rises by %s, because N3 logic is tight and prices rise. Nvidia's rent grows on volume while its margin falls: the Q4 guide moves about $4B a quarter of gross profit away from Nvidia, and memory cost is the likely cause [I]. Custom-chip partners' rent rises by %s on contracted volume." % (
    b(T['2027'][1]), b(L['memory_hbm']['rent_path_b']['2026'][1]), b(L['memory_hbm']['rent_path_b']['2027'][1]), pct(L['tsmc']['rent_path_b']['2027'][1] / L['tsmc']['rent_path_b']['2026'][1] - 1),
    pct(L['custom_asic']['rent_path_b']['2027'][1] / L['custom_asic']['rent_path_b']['2026'][1] - 1)))
md.append("- **2028–2030, money binds and power sits idle.** Every physical chip link has headroom, and custom chips cost the buyer about $15B per GW against about $34B for an Nvidia cluster (WS21). Rent falls first where supply is loose and the product is easy to replace: optics and NAND from 2027, standard DRAM from 1Q28, then Nvidia's margin. On the power side the model has %s GW of idle power at the end of 2028 and %s GW at the end of 2030, so new orders and new leases lose their premium, but the income statements keep rising on what was signed before." % (h(LG['calls'][2]['idle_power_end_gw_p50'], 1), h(LG['calls'][4]['idle_power_end_gw_p50'], 1)))

md.append("## 2027 and 2028 in detail")
md.append("[E] Rent in a year = rent now × volume × rent per unit. Volume is units sold against the run rate of now. Where a volume driver starts at the 2026 average, the run rate is first restated to that average, so the 2026 growth is not counted twice (WP72). The cooling-gear and contractor links lead the power build by half a year: their volume in a year follows the average of the power build in that year and the next, because makers ship the gear and contractors do the work before the power comes on (WP74). Rent per unit is the excess profit on one unit at that year's market price (now = 1). Contracts hold part of the volume at older prices (the locked share), so reported rent lags the market in both directions.")
md.append("| Link | 2027, $B (P10–P90) | 2028, $B (P10–P90) | Volume: 2027, 2028 | Rent per unit: 2027, 2028 | Locked: 2027, 2028 | What is fixed, and what is open |\n|---|---|---|---|---|---|---|")
for k in order:
    o = L[k]; p = o['rent_path_b']
    if p['2026'][1] == 0:
        md.append("| %s | none | none | %s, %s | – | – | %s |" % (o['name'], h(o['volume_index_p50']['2027'], 2), h(o['volume_index_p50']['2028'], 2), fo[k])); continue
    ls = o['locked_share_p50']
    lk = "%s, %s" % (pct(ls['2027']), pct(ls['2028'])) if '2027' in ls else "by lease"
    md.append("| %s | %s | %s | %s, %s | %s, %s | %s | %s |" % (o['name'], rng(p['2027']), rng(p['2028']), h(o['volume_index_p50']['2027'], 2), h(o['volume_index_p50']['2028'], 2),
              h(o['spot_index_p50']['2027'], 2), h(o['spot_index_p50']['2028'], 2), lk, fo[k]))
md.append("| **Pool** | **%s** | **%s** | | | | |" % (rng(T['2027']), rng(T['2028'])))
md.append("| Inside the AI bill | %s | %s | | | | |" % (rng(pool['in_ai_bill_b']['2027']), rng(pool['in_ai_bill_b']['2028'])))
md.append("[I] How to read it:")
md.append("- **2027 is the contracted year.** The range of the pool is about ±%s. HBM volume and price are final, the Nvidia guide and the TSMC price list are out, and the power-side order books are full. The open item is how far standard-DRAM contract prices still rise in 1H27 (our base: +%s on the 2027 average against 3Q26)." % (
    pct((T['2027'][2] - T['2027'][0]) / 2 / T['2027'][1]), pct(pr['standard_dram_base']['avg_2027_vs_3q26'][1] - 1)))
md.append("- **2028 is the open year.** The range is about ±%s, and standard DRAM ($%s–%sB) and NAND ($%s–%sB) are most of it. Nothing for 2028 is priced yet: the HBM talks come in 2H 2027, and no buyer has guided 2028 capex." % (
    pct((T['2028'][2] - T['2028'][0]) / 2 / T['2028'][1]), b(L['memory_dram']['rent_path_b']['2028'][0]), b(L['memory_dram']['rent_path_b']['2028'][2]), b(L['memory_nand']['rent_path_b']['2028'][0]), b(L['memory_nand']['rent_path_b']['2028'][2])))
md.append("- **The 2028 average hides the exit rate.** In the base, standard-DRAM rent is $%sB in 2028 against $%sB in 2027, because bits sold rise by %s while the price falls through the year. The price ends 2028 at %s× the 3Q26 level. A reader who extrapolates the 2028 average into 2029 is too high: the WS25 balance gives $%sB for 2029." % (
    b(L['memory_dram']['rent_path_b']['2028'][1]), b(L['memory_dram']['rent_path_b']['2027'][1]), pct(vd['2028'] / vd['2027'] - 1), h(pr['standard_dram_base']['exit_2028_vs_3q26'][1], 2), b(L['memory_dram']['rent_path_b']['2029'][1])))
md.append("- **HBM is contracted for the vendors' plan, not for the model's chip count.** The makers plan HBM bits at %s× their 2026 shipments in 2027. The %s GW of chips in our model need %s× (%s–%s). The difference is about %s (%s to %s), or about $%sB at 2027 prices. In the rent path, buyers take half of it. So either the chip count is higher than our model says (the ledger shows HBM at %s× the need), or buyers hold HBM stock at the end of 2027 and the 2028 talks start from a surplus." % (
    h(hc['planned_bits_index']['2027'][1], 2), h(hc['chips_global_gw_used']['2027'][1], 1), h(hc['needed_bits_index']['2027'][1], 2), h(hc['needed_bits_index']['2027'][0], 2), h(hc['needed_bits_index']['2027'][2], 2),
    pct(hc['planned_over_needed']['2027'][1]), pct(hc['planned_over_needed']['2027'][0]), pct(hc['planned_over_needed']['2027'][2]), h(hc['excess_2027_value_b'][1]), lr('hbm', 2027)))
md.append("[E] Contract-price paths behind the memory rows (3Q26 = 1, P50):")
qs = list(pr['standard_dram_base']['index_by_quarter_p50'].keys())
md.append("| Path | " + " | ".join(qs) + " | Average 2027 | Average 2028 |\n|---|" + "---|" * (len(qs) + 2))
for key, nm in (('standard_dram_base', "Standard DRAM, base (TrendForce base case; pace E)"), ('standard_dram_bear', "Standard DRAM, the turn comes in 4Q27"), ('standard_dram_makers', "Standard DRAM, the makers' view"), ('nand_base', "NAND, base")):
    v = pr[key]
    md.append("| %s | %s | %s | %s |" % (nm, " | ".join(h(v['index_by_quarter_p50'][q], 2) for q in qs), h(v['avg_2027_vs_3q26'][1], 2), h(v['avg_2028_vs_3q26'][1], 2)))
DI = json.load(open(ROOT + 'supply/dram/inputs/dram_inputs.json'))
def find(d, key):
    if isinstance(d, dict):
        if key in d: return d[key]
        for v in d.values():
            r = find(v, key)
            if r is not None: return r
    return None
hg = find(DI, 'hbm_asp_growth_2028')
md.append("[F] HBM is priced by the year: the blended price rises by 121%% in 2027 (TrendForce, 29 September 2026). For 2028 we assume a change of %s (%s to %s) on the 2027 price [E]: the talks come in 2H 2027, with more bits planned than needed and with standard-DRAM prices at their turn." % (sp(hg[1] - 1, 0), sp(hg[0] - 1, 0), sp(hg[2] - 1, 0)))

md.append("## Memory: the balance behind three quarters of the pool")
md.append("[E] WS24 counts standard DRAM from the supply side: wafer capacity by maker and by new fab, less the wafers that HBM takes, times bits per wafer. Demand is bits by use (servers %s of 2026 demand, phones %s, PCs %s). 100,000 runs; `supply/dram/build_dram.py`." % (pct(DM['share_2026']['server']), pct(DM['share_2026']['mobile']), pct(DM['share_2026']['pc'])))
md.append("| | 2026 | 2027 | 2028 |\n|---|---|---|---|")
tw = W['total_effective_k_wpm']
md.append("| DRAM wafer capacity in use, thousand a month | %s | %s | %s |" % tuple("{:,}".format(int(h(tw[y][1]))) for y in ('2026', '2027', '2028')))
md.append("| HBM share of the three large makers' wafers | %s | %s | %s |" % tuple(pct(W['hbm_share_of_big3_wafers'][y][1]) for y in ('2026', '2027', '2028')))
md.append("| Wafers left for standard DRAM, growth | | %s | %s |" % (sp(W['standard_growth']['2027'][1]), sp(W['standard_growth']['2028'][1])))
md.append("| Standard-DRAM bits made, growth | | %s (%s to %s) | %s (%s to %s) |" % tuple(pq(BT['standard_supply_growth'][y][i], True) for y in ('2027', '2028') for i in (1, 0, 2)))
md.append("| Standard-DRAM bits wanted, growth | | %s (%s to %s) | %s (%s to %s) |" % tuple(pq(DM['standard_demand_growth'][y][i], True) for y in ('2027', '2028') for i in (1, 0, 2)))
md.append("| Bits made against bits wanted | %s (%s to %s) | %s (%s to %s) | %s (%s to %s) |" % tuple(sp(suf['standard_dram'][y][i]) for y in ('2026', '2027', '2028') for i in (1, 0, 2)))
md.append("| Share of runs that are short | %s | %s | %s |" % tuple(pct(suf['p_short'][y]) for y in ('2026', '2027', '2028')))
md.append("| NAND: bits made over bits wanted | %s× | %s× | %s× |" % (lr('nand', 2026), lr('nand', 2027), lr('nand', 2028)))
md.append("| Memory inside one facility GW of AI, $B | %s | %s | %s |" % tuple(h(AC['total'][y][1], 1) for y in ('2026', '2027', '2028')))
md.append("| Memory share of the AI IT bill | %s | %s | %s |" % tuple(pct(AC['memory_share_of_ai_it_bill'][y][1]) for y in ('2026', '2027', '2028')))
md.append("| General-server memory at the five US hyperscalers, $B (share of their capex) | %s (%s) | %s (%s) | %s (%s) |" % tuple(x for y in ('2026', '2027', '2028') for x in (b(GS['memory_bill_b'][y][1]), pct(GS['share_of_capex'][y][1]))))
md.append("[I] What the count says:")
md.append("- **2027 stays short because HBM takes the new wafers.** Wafers for standard DRAM grow by only %s in 2027. The new fabs (SK hynix M15X and Yongin, Micron in Idaho and Taiwan, Samsung P5) ramp in 2H 2027 and give real output in 2028 [F: TrendForce, 30 July and 6 October 2026]." % pct(W['standard_growth']['2027'][1], 1))
ks = suf['demand_growth_2028_that_keeps_a_3pct_shortfall']; na = suf['if_no_2028_adds']
md.append("- **2028 turns, and it is hard to stop.** About %s of the 2028 wafer growth is installed by the end of 2027. To keep a 3%% shortfall in 2028, demand for bits would have to grow by %s (%s–%s); our count has %s. With no capacity added in 2028 at all, the market is still in surplus by %s (short in %s of runs)." % (
    pct(W['share_of_2028_growth_installed_by_end_2027'][1]), pct(ks[1]), pct(ks[0]), pct(ks[2]), pct(DM['standard_demand_growth']['2028'][1]), pct(na['sufficiency_2028'][1]), pct(na['p_short'])))
md.append("- **Outside views differ on 2028, not on 2027.** TrendForce's base case [F]: contract-price rises narrow through 2027, level off in 2H27, and prices fall in 2028; in its bear case the fall starts in 4Q27. The makers say tight through fiscal 2028 (Micron) or through 2030 (SK hynix's CEO) [F]. Shortfall for 2027: %s here, 3.6%% at Gartner, 5.1%% at Goldman [F2], low-to-mid teens at SemiAnalysis." % pct(abs(suf['standard_dram']['2027'][1]), 1))
md.append("- **Memory is a tax on the chip budget in 2027.** Memory is %s of the AI IT bill in 2027 against %s in 2026, and general-server memory takes %s of hyperscaler capex against %s. As a model case this lowers what money can buy by about 8%% in 2027, and the 2027 gap moves from %s to %s GW. TrendForce's count is higher [F]: memory is 68%% of the large clouds' 2027 capex, against about 39%% on our count. So our tax may be too small, not too large." % (
    pct(AC['memory_share_of_ai_it_bill']['2027'][1]), pct(AC['memory_share_of_ai_it_bill']['2026'][1]), pct(GS['share_of_capex']['2027'][1]), pct(GS['share_of_capex']['2026'][1]), gapf(base[2027]['gap'][1]), gapf(mt[2027]['gap'][1])))
tfc = ck['memory_revenue_2027_against_trendforce']
md.append("- **Check against revenue.** The 2027 revenue that the rent links imply is $%sB for DRAM with HBM, against TrendForce's $%sB, and $%sB for NAND, against $%sB [F]." % (
    b(tfc['dram_with_hbm_implied_b']), b(tfc['dram_trendforce_b']), b(ck['memory_revenue_implied_b']['memory_nand']['2027']), b(fr['outside_revenue_2027']['nand_2027_b'])))

md.append("[E] WS25 (2026-12-18) carries the count to 2030, fab by fab: wafer adds by maker and by fab from the makers' plans and press reports, the HBM wafers that the chip count needs, and bits wanted at the year-before price. The price is the one that clears the market, with a floor from the long-term agreements. 100,000 runs; `supply/dram/build_dram.py` (section 8); inputs in `supply/dram/inputs/dram_2030_inputs.json`. The supply tab gives the wafers by maker.")
md.append("| | 2029 | 2030 |\n|---|---|---|")
md.append("| DRAM wafer capacity in use, thousand a month | %s | %s |" % tuple("{:,}".format(int(h(WF['total_effective_k_wpm'][y][1]))) for y in ('2029', '2030')))
md.append("| HBM wafers, thousand a month (2028: %s) | %s | %s |" % (("{:,}".format(int(h(W['hbm_k_wpm']['2028'][1]))),) + tuple("{:,}".format(int(h(WF['hbm_k_wpm'][y][1]))) for y in ('2029', '2030'))))
md.append("| Wafers left for standard DRAM, growth | %s | %s |" % tuple(sp(WF['standard_growth'][y][1]) for y in ('2029', '2030')))
# WP108: the growths shown at whole percents read the six-decimal twins (rounded once from the raw values);
# WP110: a growth whose three-decimal store sits on a rounding edge shows one decimal (pq)
md.append("| Standard-DRAM bits on offer at full use, growth | %s (%s to %s) | %s (%s to %s) |" % tuple(pq(S25['supply_full_use_growth_6dp'][y][i], True) for y in ('2029', '2030') for i in (1, 0, 2)))
md.append("| Standard-DRAM bits wanted at the year-before price, growth | %s (%s to %s) | %s (%s to %s) |" % tuple(pq(S25['wanted_growth_at_last_price_6dp'][y][i], True) for y in ('2029', '2030') for i in (1, 0, 2)))
md.append("| Bits on offer against bits wanted | %s (%s to %s) | %s (%s to %s) |" % tuple(sp(S25['on_offer_over_wanted_at_last_price'][y][i]) for y in ('2029', '2030') for i in (1, 0, 2)))
md.append("| Standard-DRAM contract price, 3Q26 = 1 | %s (%s–%s) | %s (%s–%s) |" % tuple(h(S25['price_vs_3q26']['base'][y][i], 2) for y in ('2029', '2030') for i in (1, 0, 2)))
md.append("| Standard-DRAM operating margin | %s (%s–%s) | %s (%s–%s) |" % tuple(pq(S25['operating_margin']['base'][y][i]) for y in ('2029', '2030') for i in (1, 0, 2)))
md.append("| HBM: the makers' plan over the need of the chip count | %s (%s to %s) | %s (%s to %s) |" % tuple(pq(H25['planned_over_needed'][y][i], True) for y in ('2029', '2030') for i in (1, 0, 2)))
md.append("| NAND contract price, 3Q26 = 1 | %s (%s–%s) | %s (%s–%s) |" % tuple(h(N25['price_vs_3q26'][y][i], 2) for y in ('2029', '2030') for i in (1, 0, 2)))
br = WF['standard_change_2029_bridge_k_wpm_p50']; c25 = W25['checks']; t28 = c25['if_2028_hbm_wafers_had_followed_bits_sold']
md.append("[I] What the count adds for 2029–2030:")
md.append("- **2029 is the surplus year.** Three things add wafers for standard DRAM at once: fabs that start in 2028 run for a full year (%sk a month), new adds in 2029 (%sk), and HBM wafers that are freed (%sk), because the HBM need grows more slowly than the makers' plan. Wafers for standard DRAM grow by %s; bits wanted grow by only %s at the year-before price. The price falls by about %s from the 2028 average to clear the market (Omdia: −30%% [F2])." % (
    br['2028_adds_that_produce_from_2029'], br['2029_adds_in_year'], br['hbm_wafers_freed'], pct(WF['standard_growth']['2029'][1], 1), pct(S25['wanted_growth_at_last_price_6dp']['2029'][1]), pct(abs(c25['ours_dram_price_2029_vs_2028'][1]))))
md.append("- **2030 stays in surplus, but less.** Wafers for standard DRAM grow by only %s while bits wanted grow by %s, so the surplus narrows to about %s. The price holds near the 2029 level (%s× against %s×)." % (
    pct(WF['standard_growth']['2030'][1], 1), pct(S25['wanted_growth_at_last_price_6dp']['2030'][1]), pct(S25['on_offer_over_wanted_at_last_price']['2030'][1]), h(S25['price_vs_3q26']['base']['2030'][1], 2), h(S25['price_vs_3q26']['base']['2029'][1], 2)))
md.append("- **Rent per bit halves; it does not go to zero.** The 3Q26 price is far above cost, so the base still earns an operating margin of about %s on standard DRAM in 2029 (bear case: %s). Rent per bit is %s× the level now and bits sold are %s× the level now, so standard-DRAM rent is $%sB in 2030 against $%sB in 2026." % (
    pq(S25['operating_margin']['base']['2029'][1]), pq(S25['operating_margin']['bear']['2029'][1]), h(L['memory_dram']['spot_index_p50']['2030'], 2), h(vd['2030'], 2), b(L['memory_dram']['rent_path_b']['2030'][1]), b(L['memory_dram']['rent_path_b']['2026'][1])))
md.append("- **Past downturns, for scale.** Micron's average DRAM price fell by 52%% in fiscal 2009, and its gross margin was −9%% for the year; in 2022 the average DRAM price fell by 31.4%% in 3Q and 34.4%% in 4Q, and the chained falls from peak to trough were about 60%% (2018–2019) and 70%% (2022–2023) [F2, E]. Our base falls by %s from the peak quarter of 2027 to the 2030 average: about the size of the 2009 fall and less than the chained falls, from a much higher margin." % pq(abs(S25['peak_quarter_2027_to_2030_average'][1])))
md.append("- **A check on 2028.** WS24 keeps the 2028 HBM wafers at the makers' plan. If the makers had moved the HBM wafers that buyers do not take to standard DRAM in 2028, the 2028 surplus would be %s, not %s. So our 2028 memory rent leans high, not low." % (sp(t28['standard_dram_sufficiency_2028'][1]), sp(t28['ws24_sufficiency_2028'][1])))
md.append("- **Outside views.** Omdia (December 2026): price −30%% in 2029 and output +27%% [F2]; ours −%s and +%s after the makers hold back output. Citrini: general DRAM short in 2030 (supply %s EB against demand %s EB) [F2]; ours sells %s EB with %s EB on offer at full use. SK Group's chairman sees wafer supply short by more than 20%% through 2030 [F2]; that is our makers' case, with a 2030 price of %s× the 3Q26 level." % (
    pct(abs(c25['ours_dram_price_2029_vs_2028'][1])), pct(c25['ours_dram_bits_made_growth_2029_after_cuts'][1]), c25['citrini_2030_general_dram_eb']['supply'], c25['citrini_2030_general_dram_eb']['demand'],
    h(c25['ours_2030_standard_dram_eb']['sold'][1], 0), h(c25['ours_2030_standard_dram_eb']['full_use_supply'][1], 1), h(S25['price_vs_3q26']['makers']['2030'][1], 2)))

md.append("## The price valve: rent against idle power")
md.append("[I] In 2028–2030 the chip count is money over price. The idle-power numbers in this document assume that sellers hold their prices. The table shows what a price cut would buy, at the same budgets. Memory is %s of the AI IT bill in 2028." % pct(V['2028']['memory_share_of_ai_it_bill'], 1))
md.append("| If | Money freed in 2028, $B | More US chips in 2028, GW | Share of the 2028 gap (%s GW) | More US chips in 2030, GW | Share of the 2030 gap (%s GW) |\n|---|---|---|---|---|---|" % (gapf(V['2028']['gap_gw_p50']), gapf(V['2030']['gap_gw_p50'])))
lab = {'nvidia_price_minus_10pct': "Nvidia cuts its prices by 10%", 'nvidia_excess_margin_to_normal': "Nvidia's excess margin goes to normal (28 points of revenue)", 'memory_price_halves': "Memory prices halve", 'nvidia_to_normal_and_memory_halves': "Both of the last two"}
for k in lab:
    a = V['2028']['cases'][k]; c = V['2030']['cases'][k]
    md.append("| %s | %s | %s | %s | %s | %s |" % (lab[k], h(a['freed_b'], 0), h(a['extra_us_gw'], 1), pct(a['share_of_gap_closed']), h(c['extra_us_gw'], 1), pct(c['share_of_gap_closed'])))
md.append("[I] The supply side could deliver this in 2028: TSMC's N3/N2 logic allows 62 GW against the 46 GW that money funds. For a portfolio this is a hedge. In the years when money binds, equity in the chip suppliers and credit on the power side pull in opposite directions: if suppliers hold prices, power sits idle and power-side credit carries the cost (WS17: $16B of cash charges in 2030 at P50, $46B at P90); if prices fall, the power fills and the supplier margins pay for it. The memory count says that part of this valve opens without any decision by a seller: a surplus in 2028 lowers memory prices.")

md.append("## What moves the pool")
md.append("| Case | Pool in 2027, $B | Pool in 2028, $B (P10–P90) | Pool in 2030, $B (P10–P90) | What changes |\n|---|---|---|---|---|")
md.append("| Base | %s | %s | %s | |" % (b(T['2027'][1]), rng(T['2028']), rng(T['2030'])))
cl = {'memory_shortage_to_2030': "Memory shortage lasts to 2030 (the makers' view)", 'memory_turns_in_4q27': "The memory cycle turns in 4Q27 (TrendForce's bear case)", 'nvidia_keeps_pricing': "Nvidia keeps its Q4-guide margin to 2030", 'tsmc_reprices_twice': "TSMC raises prices again for 2028", 'power_orders_stop_in_2028': "Idle power stops power-side orders a year early"}
g0 = pool['by_group_p50_b']
for k in cl:
    c = C[k]
    diffs = []
    for g, nm in (('memory', 'memory'), ('merchant_gpu', 'Nvidia'), ('foundry_custom', 'foundry and custom'), ('power_side', 'power side')):
        for y in ('2028', '2030'):
            d = c['group_p50_b'][g][y] - g0[g][y]
            if abs(d) >= 0.5 and (y == '2030' or g == 'memory'):
                diffs.append("%s $%sB in %s (base $%sB)" % (nm, b(c['group_p50_b'][g][y]), y, b(g0[g][y])))
    md.append("| %s | %s | %s | %s | %s |" % (cl[k], b(c['pool_b']['2027'][1]), rng(c['pool_b']['2028']), rng(c['pool_b']['2030']), "; ".join(diffs)))
md.append("[I] Memory is the swing. Between the makers' view and an early turn of the cycle, the pool moves by about $%sB in 2028 and $%sB in 2030. No other case moves the 2030 pool by more than about $%sB." % (
    b(C['memory_shortage_to_2030']['pool_b']['2028'][1] - C['memory_turns_in_4q27']['pool_b']['2028'][1]), b(C['memory_shortage_to_2030']['pool_b']['2030'][1] - C['memory_turns_in_4q27']['pool_b']['2030'][1]), b(C['nvidia_keeps_pricing']['pool_b']['2030'][1] - T['2030'][1])))

md.append("## What it means for a lender and for an equity book")
md.append("[I] Rent is the cushion that pays debt and supports margins. Rank each link by how much rent it earns, how long its prices are locked, and who pays it. This ranks how long the rent lasts. It is not a valuation, and there are no price targets here. The market checks on the main tab compare this rent with what reported prices pay for: credit and the memory makers (18 December), and the turbine makers, the PJM plant owners, Nvidia, Broadcom and Vertiv (19 December). The other links have no such check yet.")
sh = L['shells']['rent_path_b']['2030']
# WP146: the plant owners' sentence follows the stored reading of the plant-owner check, not a fixed phrase
_IPP = json.load(open(ROOT + 'supply/power_street/out/ipp_check.json'))
_iv, _it = _IPP['display']['companies']['vst'], _IPP['display']['companies']['tln']
assert _IPP['result_2029_30']['date'] == '2026-12-22'      # the 2029/30 auction has cleared, so the lock runs through that year
assert _IPP['display']['k_ours']['p50'] == 0.9              # the '0.9 of it at our P50' of the sentence
_IPP_LAST = '2029/30'
if _iv['k_reading'].startswith('about none') and _it['k_reading'].startswith('about none'):
    _IPP_PAYS = "The share prices of Vistra and Talen pay for the PJM capacity rent to mid-2030 and about none of it after, against 0.9 of it at our P50"
else:
    assert _it['k_reading'].startswith('about none') and _iv['k_reading'].startswith('part of the rent')
    _kv = '{:.2f}'.format(Decimal(str(_iv['k_at_10pct'])))
    assert Decimal(_kv) == Decimal(str(_iv['k_at_10pct'])) and 0.25 <= _iv['k_at_10pct'] < 0.75
    _IPP_PAYS = ("Talen's share price pays for the PJM capacity rent to mid-2030 and about none of it after; Vistra's pays for part of it after (k " + _kv + "), against 0.9 of it at our P50")
md.append("- **Locked and still rising in the income statement:** turbine and transformer makers (order books of 4–6 years, priced in 2025–2026) and owners of existing plants in PJM (capped but cleared through " + _IPP_LAST + ", with the collar to mid-2030). The risk is new orders after 2028, not the book in hand. GE Vernova's share price already pays for its 2030 turbine rent kept for good after 2032 (main tab, turbine makers) [E]. " + _IPP_PAYS + " (main tab, plant owners) [E].")
# WP148: the Broadcom and Nvidia sentences follow the stored readings of their checks, not fixed prices and returns
_MON = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December')


def _px_txt(inp_path):
    """'$398.38 on 24 December' from a Street input's price block (the stored price and its date)."""
    pr = json.load(open(ROOT + inp_path))['company']['price']
    v = '{:,.2f}'.format(Decimal(str(pr['central'])))
    assert Decimal(v.replace(',', '')) == Decimal(str(pr['central']))
    return '$%s on %d %s' % (v, int(pr['date'][8:10]), _MON[int(pr['date'][5:7]) - 1])


def _irr_txt(d):
    """'6.5–9.7%' from a check's display block: the return a year on our P50 with no rent after the path and with it kept."""
    i = d['irr_pct']['money']
    return '{:.1f}–{:.1f}%'.format(Decimal(str(i['k0'])), Decimal(str(i['k1'])))


_AVD = json.load(open(ROOT + 'supply/power_street/out/avgo_check.json'))['display']
_NVC = json.load(open(ROOT + 'supply/power_street/out/nvda_check.json'))
_NVD = _NVC['display']
assert 0.9 <= _AVD['k_at_10pct']['money'] <= 1.25 and _AVD['irr_pct']['money']['k1'] < 10      # 'about all of its 2030 AI rent kept for good'
md.append("- **Rising with volume:** custom-chip partners, and TSMC, which has pricing power that it has not used. Broadcom's share price (" + _px_txt('supply/power_street/inputs/avgo_street.json') + ") already pays for our custom-chip path with about all of its 2030 AI rent kept for good: a buyer earns " + _irr_txt(_AVD) + " a year on our P50 (main tab, Broadcom) [E].")
_nk = _NVD['k_at_10pct']['money']
if 0.4 <= _nk <= 0.65:
    _NV_PAYS = ("already pays for this path, with about half of its 2030 rent kept after 2030: a buyer earns " + _irr_txt(_NVD) + " a year on our P50")
else:
    assert _nk > 1.25 and _NVD['irr_pct']['money']['k1'] < _NVC['valuation']['hurdle'] * 100 and _NVD['k_reading_money'] == 'more than the 2030 rent kept for good'
    _nkt = '{:.2f}'.format(Decimal(str(_nk)))
    assert Decimal(_nkt) == Decimal(str(_nk))
    _NV_PAYS = ("pays for more than this path with its 2030 rent kept for good (k " + _nkt + "): a buyer earns " + _irr_txt(_NVD) + " a year on our P50, below the 10% cost of equity")
    assert _NVC['valuation']['hurdle'] == 0.10
md.append("- **Contracted for one more year:** HBM. The 2027 volume and price are final. 2028 is open, and the makers plan more bits than our chip count needs. By the WS25 count the plan stays %s and %s above the need in 2029 and 2030, and rent per bit falls by %s from 2028 to 2030." % (
    pq(H25['planned_over_needed']['2029'][1]), pq(H25['planned_over_needed']['2030'][1]), pq(1 - L['memory_hbm']['spot_index_p50']['2030'] / L['memory_hbm']['spot_index_p50']['2028'])))
md.append("- **Largest and most exposed:** standard DRAM, NAND and Nvidia. All three are at record margins. By our count NAND turns first (2027), standard DRAM next (prices from 1Q28) and Nvidia when money binds (2028). Nvidia's share price (%s) %s (main tab, Nvidia) [E]. Memory has the worst base rate: each earlier peak reversed in 4–6 quarters. The agreements slow the fall; they do not stop it, because many reset the price each year. By the WS25 count the standard-DRAM price falls by %s from the peak quarter of 2027 to the 2030 average, about the size of the 2008–2009 fall and less than the 2022–2023 fall (about 70%% from peak to trough). The price starts so far above cost that the base still earns an operating margin of about %s in 2029 (%s in the bear case)." % (
    _px_txt('supply/power_street/inputs/nvda_street.json'), _NV_PAYS.replace('%', '%%') % (),
    pq(abs(S25['peak_quarter_2027_to_2030_average'][1])), pq(S25['operating_margin']['base']['2029'][1]), pq(S25['operating_margin']['bear']['2029'][1])))
md.append("- **Already loose:** optics. Margins are three times normal while supply runs to 2.6× demand in 2028.")
md.append("- **No rent, and debt to carry:** rack makers and neoclouds. A neocloud buys from three links that earn rent (Nvidia, landlords, plant owners) and sells at fixed prices.")
md.append("- **Rent on paper:** developers. The rule gives them $%sB a year by 2030 (P10–P90 $%s–%sB) if every tenant pays. That is of the same order as the cost that WS17 puts on idle power in 2030 ($16B at P50, $46B at P90). A lease to an investment-grade cloud and a lease to a lab or a neocloud carry the same rent and very different risk." % (b(sh[1]), b(sh[0]), b(sh[2])))

md.append("## Signposts")
md.append("- **14 and about 17 December 2026:** Oracle reports (capex and the lab contracts); Micron reports its September–November quarter (gross margin against 87%, and its view of 2027 contract prices).\n- **15 December 2026:** PJM closes the 2029/30 capacity auction. A clear at the cap again keeps the plant owners' rent through mid-2030.\n- **January 2027:** TSMC's 2027 prices take effect; TSMC reports Q4 2026 (operating-margin guide 56.5–58.5%).\n- **Late January 2027:** SK hynix and Samsung report Q4 2026. Watch the operating margin against 80% and 77%, and their capex plans and fab dates (Samsung P5, SK hynix Yongin), which set the 2029–2030 supply (WS25).\n- **28 January to 4 February 2027:** the Q4 2026 capex guides (WS14). They set money for 2027 and 2028, and so who has leverage.\n- **Late February 2027:** Nvidia reports Q4 FY2027. Gross margin against the 71–72% guide, and the Q1 FY2028 revenue guide against about $134B (our money path) and about $142B (Nvidia's own 2027 outlook).\n- **Early March 2027:** Broadcom reports Q1 FY2027. The Q2 FY2027 AI revenue guide against about $29.3B (our money path and Broadcom's own outlook), $27.5B (our P10) and $31.2B (our P90).\n- **Each quarter of 2027:** TrendForce's contract prices. Our base has the first fall in standard DRAM in 1Q28. A fall in 4Q27 is the bear case (2028 pool about $__BEAR__B). NAND should fall from 1Q27.\n- **2H 2027:** the 2028 HBM talks. A price cut or a volume cut says that buyers hold stock.\n- **Each quarter:** the price per kW of new turbine orders and the count of slot reservations (GE Vernova: 63 GW to 58 GW in Q3); gross margins at Innolight and Eoptolink (46–48%); the yield on new data-center developments (Digital Realty: 11.6%); GPU rental indices (H100 at $2.35–2.92 an hour).".replace('__BEAR__', b(C['memory_turns_in_4q27']['pool_b']['2028'][1])))

sens = {x['driver']: x for x in W25['sensitivity_p50']}
def sv(k, side): return h(sens[k][side]['price_2029'], 2)
SENS25 = ("- **The 2029–2030 memory balance counts announced fabs (WS25).** Fab dates and sizes come from maker statements and press reports [F2]; the split of new fabs between HBM and standard DRAM, the pace of tool-in and how much output the makers hold back are ours [E]. How much the makers hold back moves the 2029 price most (%s× to %s× the 3Q26 level between its P10 and P90), then the price elasticity of demand (%s× to %s×) and the chip count (%s× to %s×).\n" % (
    sv('makers hold back output: P10 / P90', 'low'), sv('makers hold back output: P10 / P90', 'high'), sv('price elasticity of demand: P10 / P90', 'low'), sv('price elasticity of demand: P10 / P90', 'high'),
    sv('chips: gap model P10 / P90', 'low'), sv('chips: gap model P10 / P90', 'high')))
md.append("## Method and limits")
md.append("- **Normal margins are estimates.** Each one comes from the company's own history before the AI build, from memory; sec.gov does not open from this environment, so they are not checked against filings. A normal margin that is 5 points higher cuts Nvidia's rent by about $22B and memory's by about $55B.\n- **The split of memory profit by product is an estimate.** Each maker's total profit is the reported one. How much of it is standard DRAM, HBM or NAND is our split, so an error moves rent between the three memory links and not the total. HBM and CXMT are not measured.\n- **The 2028 memory price is an estimate of pace.** TrendForce gives the direction (down in 2028). The size of the fall (about 10% a quarter from 2Q28 for standard DRAM) is ours. Wafer capacity by maker comes from press reports and research notes, not from filings.\n" + SENS25 + "- **The path after 2028 is a rule, except for memory.** One draw per link carries through all years, so a link that prices well keeps doing so. The three memory links share part of that draw (correlation 0.6). The factors are in `supply/rent/inputs/rent_inputs.json` and can be changed.\n- **Not counted:** AMD, CPUs and networking silicon outside Broadcom; YMTC; regulated utilities (they earn a regulated return on a larger base, which is growth, not rent); land; the labs.\n- **One link's rent is the next link's cost.** Nvidia pays TSMC and the memory makers. The links are not double counted, because each is measured at its own margin.")
md.append("The full supply-and-demand build for each link is in <?claude block sup?>. The files, the model history, the data access and the audit of every 2027–2028 input are in <?claude block db?>.")
m = re.search(r'\nSources\. Results:.*', OLD, flags=re.S)
old_src = m.group(0).strip()
assert old_src.count('\n\n') == 0, 'sources paragraph has blank lines'
new_src = (" Memory (WS24), TrendForce pages read in full: [2027 DRAM outlook, 27 Nov 2026](https://www.trendforce.com/presscenter/news/20261127-13327.html); [2027 revenue, 25 Nov 2026](https://www.trendforce.com/presscenter/news/20261125-13321.html); [NAND 2027, 19 Nov 2026](https://www.trendforce.com/presscenter/news/20261119-13314.html); [memory share of cloud capex, 25 Aug 2026](https://www.trendforce.com/presscenter/news/20260825-13198.html); [HBM configurations, 4 Aug 2026](https://www.trendforce.com/presscenter/news/20260804-13166.html); [2027 memory market diverges, 30 Jul 2026](https://www.trendforce.com/presscenter/news/20260730-13158.html); [HBM share of DRAM wafers, 29 Sep 2026](https://www.trendforce.com/news/2026/09/29/news-samsung-sees-hbm-taking-nearly-30-of-industry-dram-capacity-in-2027-up-from-20-currently/); [new capacity of the three large makers, 6 Oct 2026](https://www.trendforce.com/news/2026-10-06/news-micron-sees-tighter-memory-supply-through-fy28-when-will-the-big-threes-new-capacity-arrive/); [CXMT and YMTC, 24 Sep 2026](https://www.trendforce.com/news/2026/09/24/news-cxmt-ymtc-ramp-memory-capacity-but-chinas-ai-cloud-boom-could-soak-up-new-supply-through-2027/); [Kioxia, 31 Jul 2026](https://www.trendforce.com/news/2026/07/31/news-kioxia-1qfy26-gross-margin-hits-80-reaffirms-50-lta-target-for-2028/). Through search text: [Micron FQ4 FY2026 remarks](https://s25.q4cdn.com/621799436/files/doc_financials/2026/q4/Q4-FY26-Prepared-Remarks.pdf); [SanDisk FQ1 FY2027](https://www.sandisk.com/company/newsroom/press-releases/2026/2026-10-29-sandisk-reports-fiscal-first-quarter-2027-financial-results); [Kioxia, Blocks and Files](https://www.blocksandfiles.com/flash/2026/11/02/kioxias-ssd-revenues-explode/5306907); [Gartner](https://www.gartner.com/en/documents/8042733). Substrates: [Unimicron's warning, TrendForce, 20 Oct 2026](https://www.trendforce.com/news/2026/10/20/news-unimicron-warns-of-ic-substrate-crunch-up-to-30-month-equipment-lead-times-20-material-gap-in-2027/); [Nittobo, TrendForce, 6 Aug 2026](https://www.trendforce.com/news/2026/08/06/news-nittobo-raises-fy2027-net-profit-forecast-by-jpy-3b-no-further-t-glass-price-hikes-planned/).")
md.append(old_src + new_src)
out = "\n\n".join(md)
while "|\n\n|" in out:
    out = out.replace("|\n\n|", "|\n|")
open(HERE + 'rent_tab.md', 'w', encoding='utf-8').write(out)
print('chars', len(out), 'blocks', sorted(set(re.findall(r'<\?claude block (\w+)\?>', out))), 'dq', out.count('"'))
