# US AI power build-out vs. chip supply, 2026–2030

This folder holds the model, the site data and the government data behind the
research doc "US AI power build-out vs. chip supply chain, 2026–2030"
(Claude doc, private: https://claude.ai/artifact/R99aBXCYACC5Cx6ohLAihD).

## What the model does

- Unit: new US facility GW per calendar year, at design peak load (IT plus
  cooling and losses). The chip count uses 1.9 × chip TDP per chip (IT 1.58 ×
  TDP at a PUE of 1.2). Since v4.6 each run scales that count by WS15's
  measured facility watts per chip for the year's product mix (US mix 1.91 /
  1.88 / 1.88 × TDP in 2026-2028).
- Chips: global chip-fillable GW × US share × power-capping factor × the WS15
  factor.
- Power: grid GW energized + on-site (behind-the-meter, BTM) nameplate ÷ the
  overbuild ob, less the bridge double count, shifted for the install lag,
  then × AI share, + reused MW. Since v4.5 the AI share comes from non-AI
  energy growth, drawn in each run (WS13). Since v4.7 ob is WS16's measured
  nameplate per GW of load (1.39 / 1.40 / 1.44 in 2026-2028, not a flat 1.5),
  and bridge sites that later get a grid hookup are not counted twice (WS16).
  Since v4.8 the 2029-2030 grid hookups come from WS19's region-by-region
  build (27.6 / 30.3 GW P50), not the v4.2 placeholder (29 / 31). Since v4.9
  the 2029-2030 on-site nameplate comes from WS20's maker-by-maker build
  (23.0 / 22.9 GW P50), not the v4.2 placeholder (26 / 30).
- Gap = chips − power. Positive: power binds. Negative: chips bind.
- Monte Carlo with 200,000 draws. Shocks carry across years (AR(1)); chip and
  power shocks correlate. Seeds are fixed, so the results reproduce exactly.
- All inputs are analyst estimates built from cited anchors. The doc gives the
  anchors, sources and dates.
- Credit view (WS17): `supply/credit/build_credit.py` reads the model's results
  and the WS4c money model, and puts the cost of idle chips and idle power on
  holders and tenants. It does not feed the model.
- Lab chains (WS18): `supply/chains/build_chains.py` puts 20 campuses that serve
  OpenAI, Anthropic and xAI on a site ledger, fills each with the chips its
  chain can pay for, and finds where idle power lands. Its split is a WS17 case.
  It does not feed the model.

## What the government data adds (2026-12-09)

Five lenses test our power path from the bottom up: grid-operator load
forecasts (PJM, MISO, ERCOT), EIA's Short-Term Energy Outlook, EIA-861M state
meter data, Census construction spending and EIA-860M planned plants. They
agree with the model on where power is short (Texas, PJM, MISO in 2028). They
do not agree on the pace: meters, the STEO and Census show about half of it so
far. Model v3 keeps the v2 base and adds two cases:

| Case | Grid power vs base, 2026–2030 | P(chips bind) 2026 / 2027 / 2028 |
|---|---|---|
| Base (v2, unchanged) | 1.00 each year | 24% / 64% / 83% |
| ERCOT pause to mid-2027 | 0.88, 0.88, 1.07, 1, 1 | 6% / 49% / 87% |
| Power at the government pace | 0.75, 0.70, 0.80, 0.85, 0.85 | 1% / 23% / 71% |
| Weighted: 70% base, 30% government pace | — | 17% / 52% / 79% |

`gov/out/gov_ledger.json` sets Epoch's frontier campuses and chips against
EIA-860M firm plants (gas and nuclear), EIA-861M meters and PJM's large-load
adjustments, by grid region.

## What the OpenRouter data adds (2026-12-09)

OpenRouter's "State of AI 2026" (data through 2026-11-30) is a demand check. It
changes no model input. `demand/openrouter_bridge.py` turns the report's
figures into a rough bridge from tokens to dollars, GPUs and megawatts:

| Measure | Result [E] |
|---|---|
| Growth, week of Jan 5 to week of Nov 23 | paid tokens 52×, paid spend 8.4× (report); compute about 6–12× (ours) |
| Late-November run-rate | $1.1–1.6B a year of spend; 20,000–90,000 H100e; 17–150 MW (central about 54 MW) |
| Size against new US AI capacity in 2026 (about 20 GW) | 0.1–0.8% (central about 0.3%) |
| Price elasticity of paid tokens | about −2.2 (Jan–Nov); about −1.0 (Oct 5 to Nov 23, the spend pause) |
| One agentic token, in cached-input units | 4.5 (Dec–Jan) to 1.9 (Nov); re-reading cached context is now 47% of the cost |

The report's figures come from its text only: openrouter.ai was not reachable
from our network, so they are not checked against its chart data. They carry
the label F, secondary. The assumptions (paid share, margins, GPU-hour prices,
active parameters, kW per GPU) are ours and sit in the inputs file.

## What the Census import data add (2026-12-10)

Supply-chain workstream 1. Census FT-900 releases, January 2022 to October 2026.

| Result | Value |
|---|---|
| Net imports of computers, parts, chips and telecom gear, October 2026 | $85.6B a month, 6.4x the 2023 average [F] |
| AI hardware arriving in the US in 2026 | about 20 GW (range 13-30) [E]; model: chips 20.8, power 18.7 |
| Arrival pace, October 2026 | about 30 GW a year at 2026 prices, 25 at Vera Rubin prices [E] |
| Power gear imports, October 2026 vs 2023 | 1.4x, against 4.5x for AI hardware [F] |
| Duty paid in 2026 | computers and electronics 1.6%; electrical equipment 13.8%; machinery 12.6% [F] |
| Taiwan plus Mexico share of advanced-technology imports, Jan-Oct 2026 | 38% ($425B of $1,115B) [F] |

## What the accelerator count adds (2026-12-10)

Supply-chain workstream 2. Epoch AI chip-sales data (CC BY 4.0) for 2024-2026, vendor plans for 2027.
Facility GW = chip power x 1.9, the model's basis. Non-China vendors.

| Result | Value |
|---|---|
| 2026 shipped | 12.7M accelerators, 27.9 GW (model: 28) [E] |
| 2027 plan | 18.7M accelerators, 50.1 GW (46.0-54.6) [E]; model: 44 (37-53) |
| 2027 by vendor | Nvidia 28.2, Google TPU 9.8, Amazon 4.7, AMD 3.6, other ASICs 3.6 GW [E] |
| Nvidia check | FY28 data-center revenue ~$693B / $22-27B per GW = 28 GW (27-30) [E] |
| CoWoS use | 95% in 2026; 83% (73-94%) in 2027; P(CoWoS binds 2027) ~2% [E] |
| HBM needed | 2.9 EB (2026) -> 4.9 EB (2027), +71% [E]; tested in workstream 3 |
| 2028 | packaging capacity ~83 GW (75-91) and vendor plans 76-116 GW, against ~46 GW in the model and SemiAnalysis [E] |

## What the HBM count adds (2026-12-10)

Supply-chain workstream 3. HBM supply by maker (wafers x bits per wafer) against
the workstream-2 product plan, on a shipment basis (pipeline, assembly loss,
China, stock). 20,000 draws. 1 EB = 1 billion GB.

| Result | Value |
|---|---|
| 2026 HBM shipped | 4.27 EB (4.14-4.41): TrendForce supply and SemiAnalysis demand, blended [E] |
| 2026 bridge | 2.89 EB in the chips we count; 0.62 pipeline and loss; 0.11 China; 0.16 stock; 0.48 (0.24-0.73) not explained [E] |
| 2027 supply | 6.63 EB (6.17-7.11), +55%: SK hynix 3.12, Samsung 2.20, Micron 1.28 [E] |
| 2027 need, shipment basis | 6.27 EB (5.76-6.82), +47%; content in chips 4.86 EB, +68% [E] |
| 2027 balance | surplus of 5.5% of need at the median (p10-p90: 17% surplus to 5% short); P(short) 0.25; P(short > 10%) 0.02 [E] |
| 2027 ceilings, facility GW | HBM at plan specs 53 (48-58); with an 8-high shift 59 (53-65); CoWoS 61 (54-67); plan 50 [E] |
| Price | $15/GB in 2026 to $31.5/GB in 2027; HBM revenue $64B to $208B; about $80B more spend from price alone [E] |
| Who pays | HBM cost per facility GW: Rubin $1.1B to $2.3B (+4% on IT cost); custom ASICs $1.9B to $4.4B (+21%) [E] |
| 2028 | supply 9.3 EB (8.5-10.1); GW cap 74 (65-84) with 12-high, 106 (90-125) with 8-high, against ~46 in the model [E] |

The 0.48 EB that the 2026 bridge does not explain is about 17% of our count. If
it sits in chips that Epoch does not list, 2026 chips were about 32 GW (30-34),
not 28. Model v4 puts only about a quarter of it in chips (+1.1 GW): the rest is
more likely HBM4 build-ahead and stock. The WS2 Nvidia revenue check (21 vs 17.6
GW) used $18.5B of Nvidia revenue per GW; on units, Nvidia earns about $21-22B
per GW, and then revenue fits the count.

## What the substrate check adds (2026-12-10)

Supply-chain workstream 4. ABF film, T-glass and FC-BGA substrate capacity by
maker; facts in `supply/substrates/inputs/substrate_facts.json`, model ranges in
`model/inputs/chip_inputs_v4.json` (block `substrate`).

| Result | Value |
|---|---|
| 2027 substrate and T-glass ceiling | 45.8 GW (40.1-52.2) of facility power, worldwide [E] |
| Against other 2027 limits | purchases after execution 46.7; HBM 57 (with part of the 8-high lever); CoWoS 61; vendor plans 50 [E] |
| Which limit sets 2027 | substrates 55% of runs, purchases 43%, HBM 1%, CoWoS under 1% [E] |
| P(substrates below vendor plans) | 79% [E] |
| Tighter of the two | T-glass in 59% of runs: Nittobo (about 90% share) adds capacity only from mid-2027 [F2] |
| 2028 substrate ceiling | 65.5 GW (55.4-77.5), above the ~46 GW that buyers fund [E] |
| 2027 chips across input cases | 41.0 (T-glass slow) to 45.9 (substrates and T-glass both fast) [E] |

With the N3 logic cap in the model (v4.1, below), substrates set the 2027 level
in 40% of runs, and the input cases give 40.8 (T-glass slow) to 44.2 (both fast):
when substrates deliver, N3 logic caps 2027 instead.

## What the N3 logic check adds (2026-12-11)

Supply-chain workstream 4b. TSMC N3 and N2 wafer starts by month, the AI share
of them, and the logic wafers that each accelerator and its system silicon
(host CPUs, switches, NICs, optical DSPs) need. Inputs with sources in
`supply/logic_wafers/inputs/logic_inputs.json`; model
`supply/logic_wafers/build_logic.py`; output `supply/logic_wafers/out/logic_balance.json`.

| Result | Value |
|---|---|
| N3 wafer starts | 1.87M in 2026, 2.49M in 2027, 2.86M in 2028; about 185k a month at end-2026 and 222k at end-2027 (TrendForce anchors) [F/E] |
| AI share of N3 | 58% in 2026 and 86% in 2027 (SemiAnalysis) [F] |
| AI N3 starts for 2027 shipments | 1.75M (1.67-1.83) with a 4-month lag, plus about 0.07M dies banked in 2026 [E] |
| N3 that the 50 GW plan needs | 1.93M at the trackers' per-wafer figures: 1.52M for accelerators, 0.40M for system silicon. 42.9 GW of the plan is on N3 or N2; 7.2 GW is B300 on 4nm [E] |
| Why it is tight | N3-dependent GW grows 4.2x (10.3 GW in 2026 to 42.9 in the plan) while AI N3 starts for shipments grow 2.5x: Nvidia moves from Blackwell on 4nm to Rubin on N3 [E] |
| 2027 logic ceiling | 46.1 GW (41.8-50.6) of facility power, worldwide; below the 50 GW plan in 85% of runs [E] |
| Cases | trackers' figures only 45.7; all of the 2026 excess counted as need 35.1 (too low against TSMC's CoWoS plan); none of it, with the 2027 yield gain, 50.6 [E] |
| What moves it | wafers per GW, not TSMC capacity: Rubin at 10 per wafer 50.2; all per-wafer figures x1.5 53.1; system silicon x1.5 43.7, x0.5 48.5; N3 slow or fast 46.0-46.2; lag 3-6 months 44.9-46.8 [E] |
| 2028 logic ceiling | 61.9 GW (54.1-70.3); below the 65.5 GW substrate ceiling in 64% of runs [E] |

The 2026 calibration is the open question. On the trackers' per-wafer figures,
the chips Epoch counts in 2026 needed about 0.51M N3 wafers, but about 0.71M AI
N3 wafers were started for them (SemiAnalysis's share). If all of that excess
is real need per chip, 2027 logic carries only 35 GW. In 2026, CoWoS was the
limit (95% used, WS2), so most of the excess is more likely dies that waited
for packaging; the model counts 0-80% of it as need (mode 30%) and carries part
of the rest into 2027 as a die bank. Textbook die yields give two to three times
more packages per wafer than the trackers; the model keeps the trackers' figures.

## What the money check adds (2026-12-11)

Supply-chain workstream 4c. Can buyers pay for what supply can make? Per draw:
buyer capex x AI-IT share x platform mix (Nvidia, custom, AMD) / IT price per
facility GW, calibrated so that 2026 spend reproduces 2026 shipments (29.3 GW).
Eleven buyers: the four big hyperscalers, Oracle, neoclouds, SpaceX/xAI,
OpenAI and Anthropic direct, sovereign and other, China. Inputs with sources in
`supply/money/inputs/money_inputs.json`; model `supply/money/build_money.py`;
output `supply/money/out/money_balance.json`.

| Result | Value |
|---|---|
| 2026 calibration | buyers' AI-IT spend $587B before calibration; it implies $359B of Nvidia revenue vs about $370B actual for CY2026; k = 1.08 (0.98-1.18) [E] |
| IT price per facility GW, $B (2026 / 2027 / 2028) | Nvidia 26.7 / 31.4 / 33.7; custom 12.0 / 13.9 / 14.8; AMD 16.0 / 19.0 / 20.2; blended 21.6 / 23.8 / 24.5 [E] |
| AI-IT spend, calibrated | $631B in 2026, $1,030B (886-1,196) in 2027, $1,136B (925-1,371) in 2028 [E] |
| 2027 money ceiling | 43.3 GW (37.5-50.0) vs the lowest physical ceiling 43.8 (39.6-48.1); money is lower in 53% of runs; v4.1 chips with the money cap 40.9 [E] |
| 2028 money ceiling | 46.3 GW (37.8-55.7) vs 2028 capacity 59.6; money is lower in 93% of runs; SemiAnalysis post-cut 45.6 [E] |
| By platform, 2027 | Nvidia 23.5 GW, custom 16.5, AMD 3.2 (physical allocation: Nvidia 27.1, custom 13.6, AMD 2.4); 2028: Nvidia 22.8, custom 20.0, AMD 3.4 [E] |
| Nvidia check | buyers fund $576B (491-675) of Nvidia DC revenue in CY2027 vs an FY28 guide of about $693B; gap $118B (17-205); guide above funded in 93% of runs [E] |
| What funds the guide | every buyer's 2027 capex x1.21 (AI-IT spend $1,241B), or levered and equity-funded buyers at the top of their ranges ($712B funded); Big-4 at Morgan Stanley's numbers alone funds $617B [E] |
| Funding of 2027 GW | Big-4 IG 57%, Oracle 6%, neoclouds and SpaceX/xAI (levered) 17%, OpenAI and Anthropic direct (equity) 12%, sovereign, other and China 8% [E] |

2026 to 2027 waterfall (means, GW): 29.3 shipped in 2026, +17.5 from capex
growth, +2.0 from a higher AI-IT share, +2.2 from the shift to custom chips and
AMD, -7.4 from the higher price per GW (Rubin, HBM, wafers, DRAM) = 43.6.

Tornado on the 2027 money ceiling (p50 43.3 GW; swing in GW between the p10
and p90 of each input): AI-IT share 5.7, hyperscaler capex 4.9, SpaceX/xAI
capex 3.0, OpenAI and Anthropic direct 2.7, Nvidia revenue per GW 2.7, custom
and AMD share 2.2, neocloud capex 1.4, sovereign and other 1.1, HBM cost for
custom chips 0.8, Nvidia share of cluster IT 0.3.

Capex cases (money ceiling p50, GW, 2027 / 2028; chips with the money cap):

| Case | 2027 money | 2028 money | P(money < physical), 2027 | Chips 2027 / 2028 | Nvidia revenue funded, 2027 |
|---|---|---|---|---|---|
| Base | 43.3 | 46.3 | 53% | 40.9 / 46.3 | $576B |
| Big-4 at top of range (= Morgan Stanley Nov-2026) | 47.2 | 51.5 | 26% | 42.3 / 51.0 | $617B |
| Big-4 at bottom of range | 39.8 | 40.4 | 77% | 39.1 / 40.4 | $538B |
| Levered and equity-funded buyers at top | 51.5 | 59.6 | 6% | 42.8 / 56.7 | $712B |
| All buyers at top | 56.5 | 66.4 | 1% | 42.9 / 59.1 | $778B |
| 2027 capex flat on 2026 (all buyers) | 27.5 | — | 100% | 27.5 / — | $375B |

Correction to workstream 3: WS3 priced all 2027 ASIC HBM at the HBM4 rate
($35.5/GB), +$2.56B per GW. Most 2027 ASICs (TPU 8t/8i, Trainium3, Maia 200)
use HBM3E, which is still about 56% of ASIC HBM bits in 2028 (Counterpoint).
WS4c uses a 75/25 HBM3E/HBM4 blend (about $23.5/GB): +$1.05B per GW
(0.55-1.75). So WS3's ASIC dollar figures are too high: the ASIC IT cost rise
from HBM price is about 9%, not 21.5%, and the extra 2027 spend from HBM price
is about $55B, not $81B [E]. WS3's GB and GW ceilings do not change.

## What the optics check adds (2026-12-11)

Supply-chain workstream 5. Can optical modules and lasers serve the chips that
the other limits let through? Per draw: chips (model v4.2) x 800G-equivalent
port-ends per facility GW (product mix from WS2; ports per accelerator; copper
AEC and CPO netted; spares) = need; 800G+ module forecasts x AI share, less
Chinese AI demand = supply; supply / intensity = the GW optics can serve. Unit:
one 800G module = 1, one 1.6T = 2, one 3.2T = 4. Inputs with sources in
`supply/optics/inputs/optics_inputs.json`; model `supply/optics/build_optics.py`
(50,000 draws, seed 20261214); output `supply/optics/out/optics_balance.json`.

| Result | 2026 | 2027 | 2028 |
|---|---|---|---|
| Chips, GW (v4.2) | 29.3 | 41.4 | 46.3 |
| Need per facility GW, M 800G-eq | 1.86 (1.57-2.16) | 2.01 (1.72-2.33) | 2.17 (1.84-2.55) |
| Need, M 800G-eq | 54.4 (45.7-63.8) | 83.0 (69.0-98.9) | 99.8 (77.4-126.9) |
| Module supply, M 800G-eq | 86.5 (74.6-100.0) | 166.5 (138.8-207.1) | 313.1 (250.0-389.7) |
| Supply for our chips (AI share, less China) | 68.6 (57.6-81.0) | 133.8 (108.7-169.8) | 259.4 (202.9-326.6) |
| GW optics can serve | 37.0 (29.4-46.4) | 66.8 (51.6-87.7) | 119.6 (89.7-157.9) |
| P(optics below chips) | 10.3% | 0.9% | 0% |

Ports per accelerator (800G-eq, P50): B300 6.0, Rubin NVL72 10.1, Rubin Ultra
12.3, TPU 8 3.3, Trainium 3 1.1, Trainium 4 1.9, MI450 8.3, other custom 3.5.
Need per GW by product (M, P50): B300 2.30, Rubin 2.53, Rubin Ultra 2.30, TPU 8t
1.59, TPU 8i 1.76, Trainium 3 0.81, Trainium 4 0.83, MI450 1.96.

Cases (median GW optics can serve; P below chips), 2026 / 2027 / 2028: ports at
the top with no AEC or CPO 26.5 (77%) / 45.5 (30%) / 78.4 (1%); no AEC or CPO
35.5 (15%) / 61.5 (3%) / 106.2 (0%); module supply at the bottom of forecasts
26.7 (74%) / 46.2 (22%) / 73.8 (1%). At the 50 GW 2027 vendor plan, need is
100.8M 800G-eq and supply is below it in 8.6% of runs.

Lasers, 2027: 215M 200G lanes (176-261); at a 45% EML share, 96M EMLs (73-125)
against 116M of supply (99-135): short in 21% of runs at our chips and 51% at
the plan. Supply allows an EML share of 0.54 (0.42-0.69); the other lanes go to
silicon photonics, which needs about 43M CW lasers against about 296M.

US ban on Chinese modules (case): 2027 US chips need 56.4M 800G-eq against
54.3M of non-Chinese supply; optics binds in 55% of runs, about 0.8 GW of US
chips without optics at the median (P90 7.8 GW); no effect in 2028.

Counts and dollars: about 63M modules (52-75) and 0.31M 102.4T-equivalent
switch chips in 2027; module forecasts of 100-144M are 1.6-2.3x our need.
Optics spend for our chips $27.8B in 2026 (TrendForce: $26B AI transceiver
market), $40.8B in 2027, $42.6B in 2028; about $0.95-1.0B per facility GW, 4%
of the IT price per GW. The model does not change: optics is not a cap in v4.2.

## What the rack and liquid-cooling check adds (2026-12-11)

Supply-chain workstream 6. Can rack builders (Foxconn, Quanta, Wistron and the
other ODMs) and liquid cooling serve the chips that the other limits let
through? Per draw: chips (model v4.2) x product mix (WS2) / (packages per rack x
facility kW per package) = racks; Nvidia rack-scale racks x ODM slots per rack
(GB300 rack = 1; VR200 0.9-1.5; Kyber 1.8-3.5) = slots needed; end-2026 slots per
month x 12 x ramp = slots available; liquid-cooled GW = rack-scale GW + server
GW x liquid share, against 2026 liquid GW x slack x cooling-maker capacity
growth. Inputs with sources in `supply/racks/inputs/racks_inputs.json`; model
`supply/racks/build_racks.py` (50,000 draws, seed 20261215); output
`supply/racks/out/racks_balance.json`.

| Result | 2026 | 2027 | 2028 |
|---|---|---|---|
| Chips, GW (v4.2) | 29.3 | 41.4 | 46.3 |
| Nvidia rack-scale GW | 13.5 (12.2-14.9) | 19.0 (16.9-21.1) | 23.2 (19.0-27.7) |
| Nvidia rack-scale racks, thousands | 68.9 (62.3-76.3) | 71.6 (63.7-79.8) | 69.5 (56.8-82.9) |
| Mix GB300 / VR200 / Rubin Ultra / Kyber, thousands | 68.9 GB-class | 20.6 / 46.2 / 4.8 / 0 | 4.7 / 46.0 / 13.7 / 4.9 |
| ODM slots needed / available, thousands | - | 81 (70-94) / 134 (108-161) | 88 (70-108) / 162 (129-199) |
| P(rack builders short) | - | 0.5% (6% at the 50 GW plan) | 0.5% |
| GW rack builders can serve | - | 53.6 (46.7-61.2) | 65.8 (55.3-77.9) |
| Liquid-cooled GW | 21.6 (20.1-23.2) | 35.8 (32.0-39.5) | 42.4 (34.8-50.5) |
| Liquid share of GW / of packages | 74% / 69% | 87% / 83% | 92% / 90% |
| NVL72 output value, $B | 286 (249-330) | 469 (409-536) | 569 (461-688) |

Forecast checks: 2026 NVL72 racks 60k (KeyBanc, Nomura) to 70-80k (Morgan
Stanley); June 2026 output about 8,000 racks (Morgan Stanley via Taiwan press);
2027 75k (Nomura) to +50% (TrendForce). Racks per facility GW: GB300 NVL72
5,321; VR200 NVL72 3,472; Rubin Ultra NVL72 2,606; Kyber NVL144 1,303; MI450
Helios 3,291; TPU 8t 7,622; HGX B300 (24 per rack) 15,964. Rubin needs about 35%
fewer racks, quick disconnects and rack-cooling dollars per GW than GB300, so in
2027 racks grow 4% and quick disconnects 4% while GW grows 41% and liquid-cooled
GW 66%.

TrendForce's > $710B 2027 NVL72 value is about 29 GW (27-31) of Nvidia
rack-scale accelerators at our rack prices, against 19.0 in v4.2 and 23.1 at the
vendor plan: it needs the plan's volume and about 25% higher prices.

Liquid cooling, 2027: supply (2026 x 1.0-1.15 x 1.35-2.1) 39.3 GW (34.0-45.3)
against need 35.8; short in 21.6% of runs, by about 2.0 GW (P90 5.4); US part
above the 4.7 GW 2027 power headroom in 0.8% of runs. CDU capacity needed 17.8 /
29.5 / 34.9 rated GW. Dell'Oro's > $12B 2026 market is about $0.56B per
liquid-cooled GW; at that rate 2027 needs about $20B, against about $15B on a
straight path to Dell'Oro's $30B in 2030.

Vera Rubin slip (case): Rubin GW in 2027 17.4 (15.6-19.2). A one-quarter slip
beyond plan (35% [E]) moves 2.9 GW (2.2-3.6) into 2028, 1.7 beyond v4.2's
execution cut (1.1 GW US); two quarters (10% [E]) moves 5.3 GW (4.0-6.6), 4.1
beyond the cut (2.8 GW US). ODM burn-in power in 2027: about 126 MW (95-166) of
racks under test at any time.

Dollars: rack-level cooling $6.2B / $8.9B / $9.6B, about $0.21B per facility GW
(0.9% of the IT price); power and thermal gear for halls about $2.3B per facility
GW at Vertiv's $2.75-3.5M per MW of IT (about 10% of the IT price), about $95B
for 2027's new AI GW. The model does not change: racks and cooling are not a cap
in v4.2; a Rubin slip and a cooling squeeze are timing cases.

## What the turbine, engine and fuel-cell check adds (2026-12-11)

Supply-chain workstream 7. Can the makers of on-site power equipment deliver the
on-site (behind-the-meter, BTM) nameplate that the gap model assumes for US AI
data centers (new nameplate 3.75 / 12 / 21 GW at p50 in 2026-2028)? Two lenses,
per draw. Supply lens: each maker's output x the share that goes to US
data-center sites = deliveries; deliveries (spread evenly in a year) switch on
after a lag of lambda years (0-2), solved in each draw so that 2026 matches the
actual 2026 adds (3.9 GW, 3.2-4.6, from Cleanview and SemiAnalysis counts); plus
heavy-duty frames inside the fence. Project lens: named projects + frames + a
long tail, with one common execution factor (loading 0.6). The WS7 blend is half
of each. Inputs with sources in `supply/turbines/inputs/turbines_inputs.json`;
model `supply/turbines/build_turbines.py` (50,000 draws, seed 20261216); output
`supply/turbines/out/turbines_balance.json`.

| Result, GW of nameplate | 2026 | 2027 | 2028 |
|---|---|---|---|
| Delivered to US data-center sites | 8.9 (6.7-11.4) | 15.4 (12.0-19.2) | 19.5 (15.1-24.5) |
| of which gas engines / turbines / fuel cells | 4.5 / 3.5 / 0.9 | 7.8 / 5.8 / 1.7 | 9.5 / 7.5 / 2.4 |
| Heavy-duty frames switched on | 0.2 (0.0-0.6) | 1.3 (0.5-2.5) | 5.2 (2.8-8.0) |
| Supply lens, switched on | 3.9 (3.2-4.6) | 10.7 (8.5-13.0) | 20.8 (16.4-25.6) |
| Project lens, switched on | - | 13.6 (8.3-19.7) | 22.9 (13.8-32.9) |
| WS7 blend (case onsite_ws7) | 3.9 (3.2-4.6) | 12.2 (8.9-15.8) | 21.8 (15.7-28.7) |
| Model v4.2 btm_np (base) | 3.75 (2.8-5.0) | 12 (7-18) | 21 (12-32) |
| Trackers' pace (case onsite_tracker_pace) | - | 6 (3-9) | 10 (5-16) |

Lag: 11.2 months at p50 (8.2-15.6), more than 12 months in 34% of draws. 2026
deliveries were 2.4 times (1.7-3.5) the GW that switched on; about 8.3 GW
(4.8-12.0) of delivered machines waited for gas, permits or gear at end-2026.
Largest makers for US data-center sites in 2027: INNIO 2.4 GW, GE Vernova
aeroderivatives 2.1, Bloom 1.7, Caterpillar gensets 1.7, Wartsila 1.4; no maker
above 16% of the total.

Gap-model cases (base unchanged, checked row by row): onsite_ws7 puts P(chips
bind) at 77% in 2027 (base 75%) and 90% in 2028 (base 87%), gap -4.7 and -10.5
GW; onsite_tracker_pace puts it at 51% and 64%, gap -0.1 and -2.9 GW, and the
cumulative gap by end-2028 at -0.2 GW (base -12.1). Outside counts: Cleanview
4.9 GW running and 15.8 GW under construction (November 2026), 5-13 GW running at
end-2027 (our base about 17.5); SemiAnalysis 75 GW of firm orders and a path to
40 GW or more by 2028.

Grid side, EIA-860M (October 2026): planned gas 10.7 GW (2027) and 19.7 GW
(2028), of which 5.0 and 3.3 GW are under construction. With 24-36 months to
build a combined-cycle plant and 12-18 for simple-cycle and engine plants, about
6.6 GW (5.4-7.8) can come on line in 2027 and 10.4 GW (7.8-13.1) in 2028. Large
and medium gas turbines that reach the US: about 25 / 27 / 29 GW a year
(2026-2028) [E]. Turbines do not cap the grid side; construction, permits and
interconnection do. This supports the 30% weight on power_at_gov_pace; it
changes no model input.

Dollars: all-in $1,500-2,000/kW for engines and turbines and $3,000-4,000/kW for
fuel cells (SemiAnalysis); at ~$1,800/kW and 1.5x overbuild, about $2.7B per GW
of facility load, about 11% of the ~$24B per GW blended accelerator price (WS4c).

## What the transformer and switchgear check adds (2026-12-11)

Supply-chain workstream 8. Do transformers and switchgear cap the power path
that the gap model assumes? Need, per draw: the model's grid adds (HV units
serve a mix of this year's and next year's adds, because they arrive before
power-on), the WS7 on-site nameplate by type, and EIA-860M grid gas, times a
bill of materials per GW: main transformers at the campus substation, utility
network units, step-up transformers (GSUs) for gas, MV unit substations, MV and
HV breakers and LV line-ups. Supply: US large power transformers (LPTs, about
100 MVA and up) from DOE's 2019 count (754 units) grown by Wood Mackenzie's
demand growth, less the shortfall (1,300 units in 2026, 1,050-1,600), plus
10-12% a year from new plants, less an EO 14421 cut. Other buyers take what the
2026 shortfall implies (+5% a year); data-center buyers can take up to 35% of
supply (25-45%) [S]. We keep the draws where 2026 does not bind (87%), because
2026 grid adds came in. Inputs with sources in
`supply/transformers/inputs/transformers_inputs.json`; Census pool in
`supply/transformers/inputs/census_extract.json` (from
`supply/transformers/extract_census.py`); model
`supply/transformers/build_transformers.py` (50,000 draws, seed 20261217);
output `supply/transformers/out/transformers_balance.json`.

| Result | 2026 | 2027 | 2028 |
|---|---|---|---|
| Large transformers, data-center-driven (units) | 264 (171-420) | 329 (207-535) | 375 (237-607) |
| US LPT supply (units) | 1,300 (1,047-1,599) | 1,400 (1,114-1,748) | 1,547 (1,215-1,958) |
| Data-center share of supply | 20% (13-34%) | 24% (14-40%) | 24% (15-42%) |
| P(data-center need > max share), after the 2026 fit | - | 10.3% | 13.1% |
| Grid GW lost in a year that binds, median (P90) | - | 1.4 (4.5) | 3.1 (9.4) |
| HV breakers | 451 | 562 | 636 |
| GSUs for aeroderivatives and engines | 60 | 174 | 261 |
| MV unit substations (3 MVA) | 11,250 | 17,141 (11,502-25,237) | 20,792 (13,749-30,992) |
| MV breakers | 13,725 | 21,341 | 26,187 |

LPTs per GW of grid load: 11.0 (7.1-17.2). Latest order date at the median lead
time plus install, for power-on in December 2027 / December 2028: large
transformers and GSUs 2025-Q1 / 2026-Q1; HV breakers and 5-50 MVA substation
units 2025-Q4 / 2026-Q4; MV switchgear 38 kV 2026-Q1 / 2027-Q1, 15 kV 2026-Q3 /
2027-Q3; pad-mounts 2026-Q4 / 2027-Q4. So the 2028 grid path rests on orders
already placed.

Gap-model case (base unchanged, checked row by row): hv_gear_binds takes the
17.1% of draws where data-center need passes the max share in 2027 or 2028 and
cuts grid adds by the median loss in those draws (2.5% in 2027, 8.6% in 2028).
P(chips bind) is 72% in 2027 and 81% in 2028 (base 75% and 87%); gap -4.0 and
-7.7 GW; cumulative gap by end-2028 -9.0 GW (base -12.1). P(bind) before the
2026 fit at a fixed max share: 25% gives 45% / 47% (2027 / 2028); 30% gives
28% / 31%; 35% gives 17% / 19%; 45% gives 6% / 7%. EO 14421 adds about 2-4
points.

Census pool: M3 electrical equipment (NAICS 3353) shipments $42.7B (2019) to
$56.4B (2025), +6.6% in January-October 2026; unfilled orders $28.8B (October
2026), 5.8 months of shipments (3.9 in 2019, 6.7 at end-2022). FT-900 imports of
generators, transformers and parts $30.3B (2021) to $49.3B (2025). The pool
grows 5-7% a year in dollars while data-center need for MV gear grows 50%+ in
2027, so data centers take share from other buyers.

## What the electrician check adds (2026-12-11)

Supply-chain workstream 9. Do electricians cap the power path that the gap
model assumes? Need, per draw: electrician hours for the campuses that power on
in a year = craft hours per facility MW (all trades, 11,000; 6,500-18,000) x
electrician share (45%; 36-54%) x (1 - prefab)^(year - 2026) x MW, spread over
the year of power-on (55%; 45-65%), the year before and the year before that
(5%). On-site gas plants add 1,200 electrician hours per MW of nameplate (WS7
blend). FTE = hours / 2,300. Supply: OEWS electricians at electrical
contractors (548,159, May 2025, via the IEC) plus 10% self-employed, growing 3%
a year (1.5-4.5%). Data-center sites can take at most 20% of that pool (15-28%)
[S] before work slips; after a year that binds, that share rises by up to 6
points (wages, overtime, travelers, prefab) [S]. We keep the draws where 2026
does not bind (94%), because 2026 power-on came in. Inputs with sources in
`supply/labor/inputs/labor_inputs.json`; state shares in
`supply/labor/inputs/state_customers.json` (from
`supply/labor/extract_state_customers.py` and EIA-861M); model
`supply/labor/build_labor.py` (50,000 draws, seed 20261218); output
`supply/labor/out/labor_balance.json`.

| Result | 2026 | 2027 | 2028 |
|---|---|---|---|
| Electrician FTE on data-center sites (thousand) | 56.1 (32.7-91.1) | 79.9 (46.6-130.8) | 94.2 (54.5-154.5) |
| of which at on-site gas plants | 3.7 | 8.2 | 11.9 |
| Construction electricians, the pool (thousand) | 620 | 637 | 656 |
| Need as a share of the pool | 9.1% (5.3-14.8%) | 12.6% (7.3-20.6%) | 14.4% (8.3-23.6%) |
| Growth in need vs growth in the pool (thousand FTE) | +23.0 vs +18.0 | +23.5 vs +18.5 | +13.5 vs +19.1 |
| P(need > cap), after the 2026 fit | - | 13.3% | 19.9% |
| Power-on GW that slips in a year that binds, median (P10-P90) | - | 4.5 (0.9-10.0) | 6.4 (1.0-21.6) |

Electrician hours per facility MW: 4,723 (2,724-7,674) in 2026 and 4,333 in
2028; all trades 10,665 (6,405-16,790). Site checks (all trades, per MW):
Stargate Abilene 12,000-17,500, Meta Hyperion 9,000-13,000, CSIS about 10,400,
Apollo tracker 5,400-13,000, Microsoft Fairwater 4,500-27,000 (its 12.1 million
hours do not name the MW). P(bind in 2027 or 2028) is 21.7%. By hours per MW:
top third 46.5%, bottom third 2.9%. By pool growth: 0-2% a year 24.2%, 3.5-7%
19.9%. At a fixed cap share of 15% / 20% / 25% / 30%: 27% / 13% / 6% / 3% in
2027 and 41% / 22% / 11% / 5% in 2028.

Census check (a floor, because C30 may miss part of the build): about $80B of
data-center construction put in place in 2026 x 45% electrical x 30% field
labor / ($125 an hour x 2,300 hours) = 36.9k FTE (22.9-57.4), against the
model's 56.1k. If the 2026 FTE must be at most 1.0x / 1.5x / 2.0x the Census
figure, P(bind) is 3.4% / 8.1% / 12.9%.

Cost: electrician labor is $0.57M per MW (0.31-0.98), 5.0% of JLL's 2026
shell-and-core cost ($11.3M/MW); a 30% pay premium adds $0.17M per MW; a
quarter of delay costs $1.25-2.19M per MW. So builders outbid other work
(housing, LNG, fabs, utility T&D).

States (named campuses only, 33% of the model's 2027 power-on and 34% of 2028;
site list of 2026-12-15 and model v4.11): need as a share of the state's
electricians (OEWS x EIA-861M share of residential customers; Texas 66.7k
against 71k reported), 2027 / 2028: NM 42% / 58%, ND 22% / 0%, IA 19% / 1%, LA
14% / 19%, WI 10% / 17%, MS 15% / 15%, IN 10% / 10%, TX 9% / 5%, OH 8% / 1%.
Wisconsin was 20% / 22% before the tracker moved Fairwater's second building
to September 2028.

Gap-model case (base unchanged, checked row by row): labor_binds takes the
21.7% of draws where need passes the cap in 2027 or 2028 and cuts power-on
(grid and on-site load) by the median loss in those draws (4.5% in 2027, 9.2%
in 2028, 3% in 2029 after part of it comes back). P(chips bind) is 68% in 2027
and 77% in 2028 (base 75% and 87%); gap -3.1 and -6.3 GW; cumulative gap by
end-2028 -6.7 GW (base -12.1). The mean over all draws is 1.8% / 2.4% / 1.9%
less power-on in 2027-2029. Not a cap; a slip risk at remote mega-sites.

## What the monthly trackers add (2026-12-11)

Supply-chain workstream 10. Thirteen series that move a number in the doc, each
with its latest value, its next release date and the level that would move the
weighted view toward power binding or toward chips binding. Inputs and dates,
each with a label, in `supply/trackers/inputs/trackers_inputs.json`; script
`supply/trackers/build_trackers.py`; outputs `supply/trackers/out/trackers.json`
(chart rows, a 33-release calendar from 11 December 2026 to 12 March 2027, and
the tracker values) and `supply/trackers/out/trackers_table.md` (the doc
table). The script takes latest values from the repo outputs where we have
them (FT-900 from WS1, EIA-860M gas from WS7, EIA-861M meters, the STEO, M3 from
WS8, C30, BLS from WS9), so a re-run after each data pull refreshes the table.
Date labels: F = set by the agency or company on a page we opened (Census, EIA,
DOE, PJM); F2 = set, but seen only in search results (Micron, the BLS jobs
report, the ERCOT report, the Texas PUC comment date); E = our estimate from
past timing.

- First window, 14-24 December: Texas PUC comments on the draft large-load
  contract (14th, F2); ERCOT's data-center RFI report at the PUC, and Micron
  fiscal Q1 (17th, F2); PJM 2029/30 auction results (about the 22nd, E; the
  auction opened on 9 December); EIA-860M and the Electric Power Monthly (23rd,
  F); DOE rules under EO 14421 (due the 24th, F).
- FT-900, October 2026: net imports $85.6B, +162% y/y, = 29.7 GW a year at 2026
  $/GW but 25.3 GW (16.1-34.6) at 2027 $/GW, when Rubin racks cost more per GW.
  Model v4.2 has 28.1 GW of 2027 US chips, which needs about $94B a month; about
  $107B a month (33 GW a year) would fill the 32.8 GW of usable power. GW a year
  = 12 x (net imports - $14.5B non-AI baseline) x 0.8 accelerator share / $27B
  per facility GW (2027, central).
- Meters (EIA-861M): US commercial load +7.0 GW in the 12 months to September
  2026 (+5.9 GW the year before), raw. The December STEO has +4.1 GW for 2027
  with normal weather, so the weather-adjusted pace is likely under the 7 GW
  line.
- ERCOT data-center RFI (preliminary, 5 November): 433 of 465 loads answered,
  about 177 GW; 166 GW from loads of 75 MW or more; 33 projects above 1 GW hold
  36%; West 73 GW, South 49, North 45, Houston 10; 169 facilities ask for power
  before 2028 and 260 from 2028.
- Rule: a monthly series changes a model input only after two releases past its
  line; an event (PJM, ERCOT, DOE, capex guides, Nvidia's outlook) triggers a
  re-run of the workstream and the gap model in the same week.

No model number changes in WS10. The doc's WS1 paragraph now compares the
import pace at 2027 prices with model v4.2.

## What the binding map adds (2026-12-11)

Supply-chain workstream 0. Every link from wafers to energized US sites on one
scale, 2026-2028: the link's ceiling divided by the flow it must carry (1.0 =
the link binds), and, per year, the share of model runs in which each link sets
US AI additions. Script `supply/binding_map/build_binding_map.py` reads the
chip model, the gap model and the WS1-WS9 outputs (no new draws) and writes
`supply/binding_map/out/binding_map.json` and `binding_map_table.md`.

- Who binds (70% base, 30% government pace): 2026 power 92%; 2027 power 37%,
  money 32%, substrates 15%, N3 logic 11%, other chip links 5% (HBM and CoWoS
  under 1%); 2028 money 78%, power 17%, N3 logic 3%, substrates 2%. Base case:
  2027 money 38%, power 25%, substrates 18%, logic 13%; 2028 money 81%.
- Headroom at the median flow (ceiling / flow): 2027 money 1.05, substrates
  1.11, N3 1.11, liquid cooling 1.10, vendor plans 1.21, racks 1.29, HBM 1.38,
  CoWoS 1.47, optics 1.61; usable power / US chips 1.17; transformers 1.57;
  electricians 1.62. 2028: money 1.00, N3 1.34, substrates 1.41, HBM 1.60,
  CoWoS 1.78, optics 2.58; vendor plans 1.65-2.50.
- Energized with carry-over (base medians): 18.7 / 28.8 / 29.7 GW (77 GW over
  2026-2028). Idle chips at year end 3.0 / 0 / 0 GW; idle power 0 / 1.8 / 12.1 GW
  (P10-P90 at end-2028: 0-35). Runs with idle power at year end: base 11% / 58%
  / 77%, 70/30 view 8% / 43% / 66%. At the government pace, chips wait (7.5 GW
  at end-2026, 9.9 at end-2027, 4.0 at end-2028).
- Method: the gap model draws 2027 and 2028 chips from the chip model's results,
  so the two are joined by rank. `model/chip_inputs_v4.py` writes
  `binding_by_rank_bin` (the share of draws where each link sets the chip level,
  by 5% rank bin); `model/gap_model_v4.py` reads it and writes `who_binds`, plus
  `energized`, `cum_energized`, `idle_chips_end`, `idle_power_end` and
  `p_idle_power_end` per year. Outputs only: every earlier number in both
  results files is unchanged (checked key by key).

## What the grid check adds (2026-12-12)

Supply-chain workstream 11. The question: how many facility GW of data centers
on grid power start to run each year, 2026-2028? Model v4.2 used 17 / 25 / 27 GW
(p50), well above the record (BNEF: about 10 GW in one year). Script
`supply/grid/build_grid.py` (Monte Carlo, 200,000 draws, seed 20261219) reads
`supply/grid/inputs/grid_inputs.json`, the EIA-861M state table, the government
ledger, the WS1 arrivals and the v4.2 results, and writes
`supply/grid/out/grid_balance.json`.

| Year | Lens | GW, P10 / P50 / P90 | v4.2 P50 |
|---|---|---|---|
| 2026 | EIA-861M meters (A1) | 8.6 / 11.4 / 15.1 | |
| 2026 | PJM data-center peaks, scaled by PJM's share of US adds (A2) | 9.3 / 12.7 / 17.1 | |
| 2026 | Region sum (A3) | 9.3 / 12.0 / 15.3 | |
| 2026 | **Result: equal mix of A1-A3** | **9.1 / 12.0 / 15.9** | 17 |
| 2027 | **Result: region sum** (A2 check 19.7) | **14.8 / 20.3 / 27.4** | 25 |
| 2028 | **Result: region sum** (A2 check 25.0) | **17.9 / 25.2 / 34.6** | 27 |

- 2026 is 29% below v4.2, and the v4.2 median (17 GW) is above the WS11 P90.
  WS11 is below the v4.2 P10 in 85% of runs for 2026, 31% for 2027 and 11% for
  2028.
- Meters [F]: EIA-861M commercial load rose 7.0 GW in the 12 months to
  September 2026. Less the non-data-center trend (0.6 GW) and the summer heat
  (0.7), plus data centers on industrial rates (0.5), over load per GW in the
  first year (0.67), that reads about 9 GW for 2025; grown at the PJM, Southern
  and ERCOT pace it gives about 11 GW for 2026 [E].
- PJM [F]: data-center July peaks rose from 2.0 GW (2019) to 8.2 GW (2025). Our
  2026 is 11.3 GW from utility actuals (Dominion, NOVEC, AEP, ComEd, PSEG, PPL),
  then 15.6 / 21.3 / 26.8 GW for 2027-2029 from utility filings with haircuts
  [E]. Peak per GW of new capacity 0.75 (0.65-0.85). PJM's 2023 forecast was
  22-31% low; its 2025 forecast is about 10% high for 2026 against our estimate.
- By region (P50; 2026 / 2027 / 2028): PJM 4.9 / 6.7 / 7.5; ERCOT 1.6 / 3.8 / 4.8;
  SERC 1.7 / 2.8 / 3.5; MISO 1.3 / 3.0 / 4.0; WECC 1.3 / 2.2 / 2.8; SPP 0.9 / 1.4
  / 1.8; NY/NE 0.1 / 0.2 / 0.3. PJM's share of the sum falls from 41% to 30% as
  ERCOT and MISO grow. ERCOT is low in 2026 because it paused energization of
  new large data-center and crypto loads from August [F].
- Cross-checks, not in the result: the EIA STEO implies about 7 GW for 2026;
  BNEF's record is about 10 GW in one year; Sightline expects about 12 GW in 2026
  (6-8 GW if 30-50% slips); SemiAnalysis's 21 / 43 GW (2026 / 2027) and
  Gerstner's 25 GW (2027) count all power sources, on-site included.
- 2026 check: chips that land in the US (WS1 20.3 GW; model 21.7) against power
  switched on (grid 12.0 + on-site load 2.5 = 14.5 GW). At October's arrival
  rate (29.7 GW a year), 2-3 months from delivery to switch-on hold 5-7 GW of
  chips in the pipeline, so most of the 2026 gap is the normal pipeline [I].
- What would move it: EIA-861M. Weather-adjusted meter growth above about
  10 GW a year into mid-2027 points to 15 GW or more of 2026 hookups; below
  about 6 GW a year points to about 9 GW. About 8 GW a year fits the 12 GW base.
  ERCOT's large-load queue sets the 2027 Texas pace.

## What the US-share check adds (2026-12-12)

Supply-chain workstream 12. The question: what share of the world's new AI
chips (all vendors except Huawei and Cambricon, facility-GW basis) lands at US
sites each year? Model v4.3 used 75% / 72% / 69% / 67% / 65% (p50, 2026-2030),
an estimate with no direct measure behind it. Scripts:
`supply/us_share/fetch_epoch_imports.sh` (plain HTTP GET of Epoch AI's chip
imports by country, CC BY 4.0), `supply/us_share/extract_epoch_imports.py`
(shares by quarter and half-year) and `supply/us_share/build_us_share.py`
(Monte Carlo, 200,000 draws, seed 20261220), which writes
`supply/us_share/out/us_share_balance.json`.

| Period | US share of chip power, world less China's own chips | Same, on compute (H100e) |
|---|---|---|
| 2024 | 60.8% | 64.2% |
| 2025 | 71.8% | 73.8% |
| 2025 H2 | 77.0% | 77.6% |
| 2026 H1 | **78.6%** | 78.3% |

Epoch's counts [F]; the basis (China's own chips left out, as in our global
count) is ours [E]. Epoch's own text: 78% of new compute in H1 2026, 72% in
2025, and 72% of the 27.4M H100e that arrived from 2022 to June 2026.

| Year | US share, P10 / P50 / P90 [E] | v4.3 P50 | Non-US chips, GW (P50) |
|---|---|---|---|
| 2026 | 74.0 / **76.5** / 78.8% | 75% | 6.9 |
| 2027 | 70.0 / **73.7** / 76.9% | 72% | 10.9 |
| 2028 | 64.4 / **69.5** / 74.0% | 69% | 14.1 |
| 2029 | 62.2 / **67.5** / 72.2% | 67% | |
| 2030 | 59.7 / **65.4** / 70.6% | 65% | |

- 2026 anchor: 78.6% in H1 2026 (sd 1.5 points). H2 (61% of the year's chips)
  sits 0-4 points lower (P50 1.5) as Gulf, Korean and European sites start.
  Chips kept in Taiwan (0-0.8 points) and undeclared non-US arrivals (0-1.5)
  come off, because customs data cannot see them. Result 76.5% (74.0-78.8).
- 2027-2028: WS4c chip GW by buyer times each buyer's US share, scaled so that
  the 2026 mix equals the anchor. Against 2026, in P50 points: the mix moves to
  US-heavy buyers (xAI, Anthropic, OpenAI, Alphabet) +1.7 / +2.0; named moves
  abroad by buyer (Microsoft in Norway, the UK, Portugal, the UAE and India;
  Stargate UAE through OpenAI and Oracle; Humain with Amazon and xAI; neoclouds
  in Europe and DayOne sites in Asia; sovereign buyers in Korea, Australia and
  the EU) −2.7 / −4.7; an ex-US acceleration (SemiAnalysis, 2026-10-19) −1.5 /
  −4.0. 2029-2030: 0.5-3.5 points lower each year.
- Top non-US destinations in H1 2026 [F, Epoch]: EU 5.3%, Malaysia 2.8%, India
  2.7%, China 2.2% (imported chips), Australia 1.8%.
- Cases: `china_reopens` (China buys H200-class chips at scale, 1.5 / 2.5 GW in
  2027 / 2028) gives 70.8% / 65.7%; `ex_us_surge` (top of the ex-US range:
  Gulf, Europe and India on time) gives 70.7% / 63.5%.
- What it means: the US share is higher than v4.3 in 2026-2027 and about the
  same from 2028. The chance that WS12 sits below the v4.3 P50 is 22% (2026),
  27% (2027) and 45% (2028).
- Limits: customs data show arrival, not operation. Epoch's data stop at June
  2026, so H2 2026 and later years are our estimates.
- What would move it [I]: Epoch's next quarterly update (2026 Q3). A US share
  below about 75% in H2 2026 points to the low end (the `ex_us_surge` path);
  78% or more keeps 2027 near 74%.

## What the AI-share check adds (2026-12-12)

Supply-chain workstream 13. Three questions on the power side: what share of
new US data-center power serves AI chips; how much credit the model gives for
chips that ship late in a year and go live early in the next (the install
lag); and how many GW of AI racks go on power that was already on (reuse).
Model v4.4 used an AI share of 85% / 88% / 89% (2026-2028), a 2-month lag and
reuse of 0.8 / 1.2 / 1.5 GW, all estimates with no direct measure behind them.
Script: `supply/ai_share/build_ai_share.py` (Monte Carlo, 200,000 draws, seed
20261212) reads `supply/ai_share/inputs/ai_share_inputs.json`, the v4.4
results and the government ledger, and writes
`supply/ai_share/out/ai_share_balance.json`.

Two lenses on the AI share:

- Lens A, the base: non-AI power from energy growth. New non-AI power a year =
  growth in US non-AI IT energy (conventional servers, storage, non-AI network,
  work that leaves old enterprise rooms) × PUE / 8.76 / load factor. Anchors:
  LBNL's 2025 update (LBNL-2001758, 18 June 2026, CC BY 4.0) puts conventional
  servers at +1.2 TWh a year on its 2024-2030 reference path, against +4.5 TWh
  a year in 2018-2024 [F]; IEA has conventional servers at +9% a year
  worldwide [F, secondary]. Result: 1.44 GW a year (1.04-1.97) [E]. AI agents
  also need CPU and storage fleets beyond the chip model's 1.9 × TDP basis (k):
  1.9% of AI adds in 2026 and 2.0-2.2% later [E], from IDC's 2Q26 count
  (non-accelerated server units +16.7%, against a +3-5% trend) [F, secondary]
  and SemiAnalysis on Microsoft Fairwater (a 48 MW CPU and storage building
  beside a 295 MW GPU cluster) [F]. AI share = (1 − non-AI / total) / (1 + k)
  in each draw, held to 70-98%.
- Lens B, a case (`jll_mix`): JLL's 2026 tenant mix (hyperscalers 59%,
  neoclouds 11%, pure-play AI 7%, other 23%) [F] with our AI fraction for each
  group [E] gives 82% / 84% / 85%. JLL does not name the other 23%. At the H1
  2026 pace (25 GW absorbed) it is about 11 GW a year; even at 45% AI, the
  rest is three to four times what non-AI server growth can use [I]. Enterprise
  deals run 500 kW to 3 MW, so the other group is mostly colocation resold to
  the same AI buyers [I]. Lens B over-counts non-AI, so it is a case, not the
  base.
- A floor [F]: Epoch's frontier campuses alone add 9.5 GW in 2027 and 13.6 GW
  in 2028 (33% and 34% of new power; tracker download of 2026-12-15. The first
  download gave 9.4 and 15.2 GW, 33% and 38%); Epoch lists only the largest AI
  sites.

| Year | AI share in model v4.5, P10 / P50 / P90 | v4.4 P50 | Lens B (JLL) P50 | Non-AI GW, lens A at the v4.4 path (P50) |
|---|---|---|---|---|
| 2026 | 85.2 / **89.6** / 92.5% | 85% | 81.6% | 1.7 |
| 2027 | 91.2 / **93.6** / 95.3% | 88% | 83.5% | 2.0 |
| 2028 | 92.4 / **94.5** / 96.0% | 89% | 84.7% | 2.3 |
| 2029 | 92.8 / 94.8 / 96.3% | 89% | 85.0% | 2.4 |
| 2030 | 92.9 / 95.0 / 96.5% | 89% | 85.2% | 2.5 |

The model's share uses each run's own total after the lag shift, so it sits a
little above lens A at the v4.4 median path (88.4% / 93.0% / 94.3%).

- Install lag [E; parts F, secondary]: chips count when the vendor ships; they
  go live after rack build and test (0.75-2.0 months in 2026, 1.0-2.5 from
  2027; Blackwell takes 3-4 × Hopper's test time and Rubin up to 7 ×, per
  TrendForce), transport (0.25-1.0) and site bring-up (0.5-2.5; xAI's 19 days
  from first rack to training is the fast end). Total: 3.3 months (2.7-4.0) in
  2026 and 3.65 months (3.0-4.4) from 2027, against 2 in v4.4. The credit is
  now centered: L/12 × (add rate at the year's end − add rate at its start),
  where the rate at a year boundary is the geometric mean of the two annual
  adds around it. The v4.4 form read the year-end rate from the year before,
  so it ran high when growth slows. Credit in AI GW (model v4.5): 1.9 / 3.9 /
  2.7 / 1.7 / 1.4 (v4.4: 0.3 / 3.0 / 2.0 / 1.1 / 0.7).
- Reuse [E; named projects F, secondary]: AI racks on power that was already
  on, so they are not in WS11's new hookups. Bitcoin mines converted on their
  old load; in 2026, by name (facility GW): Core Scientific 0.33, IREN
  Childress 0.23, Galaxy Helios Phase I 0.17, TeraWulf Lake Mariner 0.10, Riot
  0.04. Also GPU retirements (A100 and V100 first, then Hopper at a 5-year life
  in 2028-2029), non-AI halls re-let to AI and enterprise AI servers in old
  rooms. Total 1.3 / 1.4 / 1.6 / 2.0 / 2.2 GW (v4.4: 0.8 / 1.2 / 1.5 / 1.8 /
  2.2). Miners' new sites (Hut 8 River Bend, Galaxy Helios Phase II, Cipher
  Barber Lake) are new hookups, not reuse. The April 2028 halving cuts mining
  revenue in half, which pushes more running mines to convert.
- Effect at the v4.4 median path: +2.3 / +2.4 / +2.8 GW of AI-usable power in
  2026-2028 (AI share +0.5 / +1.4 / +2.1; lag +1.4 / +0.8 / +0.7; reuse +0.5 /
  +0.2 / +0.05).
- What it means [I]: all three inputs add power, and the AI share adds the
  most. LBNL's reference path leaves little room for non-AI growth, so 93-95%
  of new power from 2027 serves AI, not 88-89%. In model v4.5 the 2027 gap
  moves from −0.3 to −3.0 GW (AI share −1.9, lag −0.6, reuse −0.2), and chips
  bind in 69% of 2027 runs.
- Market facts that fit [F, secondary]: JLL midyear 2026, 66 GW under
  construction in North America, 95% pre-committed, vacancy 1%; Nadella
  (October 2025), chips in inventory with no warm shells to plug them into;
  CoreWeave, revenue ramps over the months after capacity enters service.
  Microsoft told Bloomberg (10 September 2026) that about 2 of its 12 GW is
  "AI-specific"; we read that as purpose-built AI sites only, since its
  general halls also host inference GPUs [I].
- Limits: lens A rests on one US study (LBNL) for non-AI growth, and the lag
  has no direct measure. The leasing lens is the main way the share could be
  lower.
- What would move it [I]: hyperscaler 10-Ks (January-February 2027: owned and
  leased MW, AI share of capex) and JLL's year-end 2026 report (about March
  2027: tenant mix). A tenant mix with the other 23% mostly non-AI points to
  the `jll_mix` case (2027 chips bind in 48% of runs); LBNL's flat path with no
  agentic CPU fleets (`lbnl_cpu_flat`) gives 76%.

## What the facility-power check adds (2026-12-12)

Supply-chain workstream 15. One question on the chip side: how many facility
watts does each chip need? Through v4.5 the model used one factor for every
chip, 1.9 × chip TDP (IT all-in 1.58 × TDP at a PUE of 1.2). Script:
`supply/facility_power/build_facility_power.py` (Monte Carlo, 200,000 draws,
seed 20261215) reads `supply/facility_power/inputs/facility_power_inputs.json`,
the WS2 Epoch rollup (product mix) and the WS6 racks inputs (rack-scale
shares), and writes `supply/facility_power/out/facility_power_balance.json`.

Method: facility W per W of TDP, m = r × o × PUE, for 20 products.

- r, in-rack kW per package over the TDP basis [F; parts F, secondary]: rack
  power ÷ packages, so CPUs, NICs, switch trays, fans and power-supply losses
  are in. Sources: Nvidia DGX user guides (GB200, B300), HPE and Lenovo GB300
  NVL72 sheets, TrendForce on GB300 and Vera Rubin, Microsoft Fairwater (136
  kW racks), Google TPU pages, AWS Trainium pages; SemiAnalysis for Rubin,
  Kyber and Helios [F, secondary]. Our estimates where nothing is published
  (TPU 8, Trainium4, MTIA, Maia, OpenAI XPU) [E].
- o, IT outside the rack [E; anchors F]: scale-out network, storage and
  management, 1.10-1.16 for GPU halls and 1.07-1.13 for TPU pods (Microsoft
  Fairwater: a 48 MW CPU and storage building beside a 295 MW GPU cluster).
- PUE, design peak by owner [F, Epoch; E]: Epoch AI's sites give Amazon 1.204,
  Google 1.212, Microsoft 1.293, Meta 1.309, xAI 1.328, Oracle 1.40 and
  CoreWeave 1.413 (all 61 US sites 1.282; Nvidia sites 1.327, TPU sites 1.210,
  Trainium sites 1.204). Peak, not annual: the power side (WS11 grid, WS7
  on-site) counts facility capacity.
- The US mix weights each product by its share of the year's chip GW, tilted
  by each family's US share.

| Year | Facility W per W of TDP, US mix, P10 / P50 / P90 | IT ÷ TDP (P50) | Peak PUE (P50) | Factor on the 1.9 basis (P50) | P(above 1.9) |
|---|---|---|---|---|---|
| 2026 | 1.81 / **1.91** / 2.02 | 1.50 | 1.28 | 1.007 | 56% |
| 2027 | 1.77 / **1.88** / 2.00 | 1.49 | 1.27 | 0.991 | 43% |
| 2028 | 1.77 / **1.88** / 2.00 | 1.50 | 1.25 | 0.989 | 41% |

- What it shows [I]: the 1.9 basis is close, but for the wrong reasons. IT
  per W of TDP is about 1.50, not 1.58: rack power per package is 1.31-1.46 ×
  TDP for the main GPUs (B200, B300, R200, MI355, MI450) and 1.14-1.15 × for
  TPUs, and IT outside the rack adds 10-16%. Peak PUE at AI sites is
  1.25-1.28, not 1.20. The two errors offset. 2029-2030 carry 2028.
- By product (facility kW per package, P50) [E from F]: H100 1.90, B200 2.60,
  B300 2.79, R200 4.44, VR300 (Kyber) 6.25, MI355 2.82, MI450 4.56, TPU v7
  1.43, TPU 8t 1.66, TPU 8i 1.50, Trainium2 0.96, Trainium3 1.47, Trainium4
  2.16, MTIA 2.89, Maia 1.79, OpenAI XPU 2.18. Multiples of TDP: B300 1.99,
  R200 1.93, VR300 2.23, TPUs 1.49-1.51.
- Pull on the 2027 US multiple against 1.9 [E]: Nvidia +0.036, TPU −0.086,
  Trainium +0.014, AMD +0.006, other ASICs +0.012. TPUs pull it down: low
  in-rack overhead at Google's PUE.
- Epoch AI's bases: a flat 2.5 × TDP is 1.32 × our basis; its site method (IT
  1.74 × TDP at US peak PUE 1.282) is 2.23 × TDP, or 1.17 ×. The product data
  do not support either for the whole fleet; they fit Nvidia sites at
  neocloud PUEs.
- Site checks [F, secondary; E]: Stargate Abilene, model IT 901 MW vs 832 MW
  disclosed (+8%; all eight buildings and 455,000 GPUs, from Oracle's call of
  2026-12-14; the first version used an estimated chip count and showed −4%); Colossus 2, model IT 218 MW vs 200 MW of cooling (+9%);
  Microsoft Fairwater rack 136 kW vs 140 kW (−3%); Anthropic on Google TPUs,
  one million chips need 1.43 GW (1.34-1.54) at the facility vs "well over a
  gigawatt" (the 1.9 basis gives 1.82 GW, Epoch's 2.5 × 2.40 GW).
- Provisioning (prov) [F for the direction; E for the size]: Microsoft POLCA
  (inference draws at most about 80% of provisioned power), Nvidia's GB300
  power smoothing (grid peak −30% on training, best case) and Vera Rubin Max-Q
  (about 18% under Max-P, SemiAnalysis) support the model's factor of 1.00 /
  0.96 / 0.93 / 0.91 / 0.90 (2026-2030). Each 0.01 moves 2027 US chips by
  about 0.35 GW. Cases `prov_deep` (a POLCA-style path) and `prov_1` (no
  capping) test it.
- Credit point [I]: a lease MW is critical IT. Peak facility load is 1.2-1.4 ×
  IT, so grid MW equal to the lease MW serves only 73-83% of the leased IT.
- Limits: rack figures are vendor maxima at nominal clocks; real draw at a
  site can sit below them (that is the prov factor, not m). Trainium3 chip
  power is not published (low conviction); VR300 and MI450 are at medium
  conviction.

## What the bridge-to-grid check adds (2026-12-12)

Supply-chain workstream 16. Two questions on the on-site (behind-the-meter)
line of the power side. (1) How much facility load does one GW of on-site
nameplate carry at design peak (ob = nameplate ÷ facility peak load)? (2) How
much on-site load is a bridge that a grid hookup replaces later, so that the
utility count adds the same load again? Through v4.6 the model divided on-site
nameplate by a flat 1.5 (1.35-1.65) and counted no bridge. Script:
`supply/bridge_to_grid/build_bridge.py` (Monte Carlo, 200,000 draws, seed
20261216) reads `supply/bridge_to_grid/inputs/bridge_inputs.json` and the WS7
turbine output, and writes `supply/bridge_to_grid/out/bridge_balance.json`.

Method, part 1: ob = (1 + spares) ÷ (hot-day derate × altitude derate ×
part-load margin × (1 − plant auxiliaries)), drawn per technology. The fleet
ob weights each technology by its share of what is energized that year (WS7
maker deliveries by class, lagged 11 months, plus heavy-duty frames).

| Technology | ob P50 (P10-P90) | Anchor | Share of energized nameplate, 2027 / 2028 |
|---|---|---|---|
| High-speed gas engines (Jenbacher J620/J624, Caterpillar G3520, Enchanted Rock) | 1.25 (1.19-1.31) | [F, secondary] Vantage Frontier: 2.3-2.58 GW of engines for 1.4 GW of IT = 1.10-1.32 per facility MW | 32% / 23% |
| Medium-speed engines (Wärtsilä 34SG, Bergen, Everllence) | 1.37 (1.30-1.46) | [F, secondary] 26 × 11 MW engines for 200 MW = 1.43 | 14% / 15% |
| Aeroderivative turbines (LM2500XPRESS, LM6000, TM2500) | 1.58 (1.48-1.70) | [F, secondary] 9 × 30 MW for 200 MW = 1.35 at ISO; 10-11 units in hot climates = 1.5-1.65 | 22% / 20% |
| Industrial turbines and mixed plants (Solar Titan, SGT-400) | 1.59 (1.48-1.71) | [F, secondary] Meta Socrates South: 306 MW for 200 MW = 1.53 | 13% / 9% |
| Fuel cells (Bloom) | 1.18 (1.13-1.23) | [F] Bloom datasheet: ISO rating, −20 to 45 °C | 9% / 9% |
| Heavy-duty frames (7HA, J-class) | 1.71 (1.54-1.91) | [F, secondary] Kilby: two large GE Vernova units plus Solar units, 2.67 GW | 11% / 25% |
| Fleet | 1.39 / 1.40 / 1.44 (2026 / 2027 / 2028) | [I] Cleanview's 4.9 GW of on-site gas running for SemiAnalysis's ~3 GW of IT = 1.13-1.23; reads low, because hybrid sites count IT that the grid also serves | — |

Method, part 2: the double count in year t = on-site load running at end-2025
that switches in t, plus, for each earlier year's on-site build, its load ×
bridge share × share that switches in t × k. k is the share of switched
equipment that stays on site (backup, peaking, a utility resource) or leaves
AI work; the rest moves to new AI sites and serves load that no maker
delivery counts, so it offsets. Switch lags are lognormal by row (long tail
P50 3.5 years, Bloom sites 6.5, islands 5, xAI Southaven 1.0); k is 0.6-0.9
by row.

- Bridge share of each year's on-site nameplate (P50) [E]: 49% in 2026, 33%
  in 2027 and 2028, 50% in 2029-2030. By count of sites most are bridges
  (SemiAnalysis); by GW the islands weigh more (Vantage Frontier, Meta
  Socrates North and South, Project Jupiter, Kilby, Goodnight buildings 5-6).
- Named bridges [F, F secondary]: xAI Colossus 2 (69 temporary turbines out
  by July 2027 under the MDEQ order, a permanent 1.2 GW plant), xAI Colossus 1
  (about half came off at the first MLGW substation), Crusoe Abilene (stays
  as backup), Meta El Paso (EPE's 366 MW McCloud plant for up to 5 years from
  2027), Conduit Power (5-year first term, then "remain as backup or move"),
  AWS and Cologix through AEP Ohio (Bloom, 6- and 15-year contracts),
  Enchanted Rock's 470 MW bridge-to-grid deal (stays as backup and peaking).
- Rules [F]: EPA's NSPS KKKKa (January 2026) lets a temporary turbine keep
  that status for 24 months at most; the PJM Board (16 January 2026) curtails
  new large loads first if they do not bring their own generation by 1 June
  2027; ERCOT Batch Zero study results are due 9 April 2027.
- Results [E]: on-site load 2.7 / 8.5 / 14.5 / 17.8 / 20.4 GW in 2026-2030
  (at a flat 1.5 in the same draws: 2.5 / 8.0 / 14.0 / 17.3 / 20.0). Double
  count 0.07 / 0.27 /
  0.26 / 0.48 / 1.08 GW (P90 2030: 2.3); 2.2 GW (1.1-4.2) in 2026-2030. Net
  effect on usable power +0.13 / +0.25 / +0.23 / 0.0 / −0.53 GW.
- What it shows [I]: the two corrections nearly cancel through 2028, and the
  double count is a 2029-2030 issue: grid waits are 3-5 years in PJM and
  ERCOT, and the largest on-site plants are islands by design. It is largest
  when the grid comes fast (`bridge_fast`: 1.8 GW in 2029, 3.9 GW in 2030),
  the world with the most idle power, so it trims idle power and does not
  change who binds. The larger on-site risk is less overbuild than we assume
  (`ob_frontier_like`, fleet at 1.18), which makes chips bind harder.
- Credit point [I]: by 2030 about 2 GW of bridge plant stays after its site's
  grid hookup, much of it on 5-15-year energy-as-a-service and power
  contracts, so those tenants pay for power twice. Underwrite a bridge on what
  the contract pays after the hookup, and on whether the plant can sell to
  the utility or must move.
- Limits: the technology mix leans on WS7 maker deliveries, not site counts;
  derates and spares for Rubin-era loads (larger load steps) are estimates.
  Conviction: high that the on-site line is not overstated through 2028;
  medium after 2029.

## Who carries idle chips and idle power: the WS17 credit view (2026-12-12)

Supply-chain workstream 17. Who pays for idle capacity, and when? Gap model
v4.7 gives the idle stocks: chips without power (cumulative gap above zero,
mostly 2026-2027) and power without chips (cumulative gap below zero, mostly
2028-2030). The WS4c money model gives each buyer's capex draws. Script:
`supply/credit/build_credit.py` (Monte Carlo, 200,000 draws, seed 20261217,
numpy only) reads `supply/credit/inputs/credit_inputs.json`,
`model/results/gap_results_v4.json`, `supply/money/out/money_balance.json` and
`supply/money/inputs/money_inputs.json`, and writes
`supply/credit/out/credit_balance.json`. It does not feed the gap model.

Method [E]:
- The cumulative gap in each year and scenario is a two-piece normal fitted to
  the model's P10 / P50 / P90, chained across years with the correlation that
  the model's yearly increments imply (0.87-0.93). Each year's innovation
  loads on a money factor (beta 0.55 in 2027, 0.8 in 2028-2030), so runs in
  which money is short are runs with more idle power. Each draw picks the base
  (70%) or the government-pace (30%) scenario. The simulated chance of idle
  power at year end matches the model in every year (0.039 / 0.356 / 0.696 /
  0.829 / 0.871 against 0.042 / 0.35 / 0.688 / 0.827 / 0.872).
- Idle chips: average stock x the WS4c blended IT cost per facility GW x
  (depreciation of 17-25% a year + the holder's cost of funds). Holders by
  share of accelerator spend, US weight and a tilt for who waits longest for
  power. Cash carry = the financing part only. EBITDA delayed = $8-15B of
  revenue per facility GW-year x 60-75%.
- Idle power: average built stock x fixed charges per facility GW-year, P50:
  rent $1.24B (lessee), owner cash upkeep $0.18B or owner economic $1.59B,
  utility minimum bills $0.07B, on-site capacity $0.07B. Cash charge by
  tenant: IG four $0.80B, Oracle $1.30B, neoclouds $1.07B, labs $1.21B, other
  $1.01B. In 2029-2030 only 40-70% and 15-45% of the new idle power is built;
  the rest is cancelled or deferred at about $1.3B per GW once.
- Idle power goes to tenants by a rule. Base: half pro rata to the 2027-2028
  pipeline (IG four 50%, neoclouds and xAI 17%, Oracle 15%, other 10%, labs
  8%), half to pipeline share x the tenant's own 2028 money shortfall. Cases:
  `pro_rata`, `shortfall_only`, `lab_chain` (Oracle, the labs and half of the
  neoclouds first, up to 40-80% of their pipeline), `ig_pullback` (IG four
  2028 capex at the low end of their ranges) and `site_ledger` (the WS18 split:
  lab halls fill first, so the labs hold under 1% of idle power; drawn from the
  ledger's band, half linked to the group's own money shortfall, on its own
  random stream so the other cases keep their numbers).

Results [E]:

| | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---|---|---|---|---|
| Expected economic cost, $B | 17.7 | 36.0 | 40.1 | 54.0 | 71.2 |
| P50 (P90), $B | 17.8 (29.3) | 30.3 (75.3) | 28.0 (88.9) | 43.8 (100.8) | 60.1 (132.0) |
| of which chips without power, expected | 17.7 | 36.0 | 29.0 | 19.0 | 16.8 |
| of which power without chips, expected (cancellations) | 0 | 0 | 11.1 | 35.0 (9.9) | 54.4 (18.7) |
| Cash charges for empty halls, P50 (P90), $B | - | - | 4.2 (19.9) | 12.5 (39.2) | 19.6 (52.0) |
| Oracle: P(cash charges > 10% of 2028 OCF), base (lab chain first) | - | - | 7% (27%) | 24% (48%) | 34% (57%) |
| Oracle: the same, site ledger (WS18) | - | - | 5% | 23% | 36% |

- Idle chips by holder, 2027 economic carry P50 (P90), $B: IG four 12.6
  (31.6), 1.2% of capex; Oracle 2.8 (7.0); neoclouds and xAI 8.8 (22.3), with
  EBITDA delayed 9.7 (24.8); OpenAI and Anthropic direct 5.0 (12.7), 5.8% of
  capex; other 0.8 (2.0). Idle chips at end-2026: 5.9 GW (P90 9.6), $127B of
  IT at cost.
- Idle power by tenant, 2030 cash P50 (P90), $B: IG four 7.1 (20.9), 0.8%
  (2.3%) of 2028 OCF; Oracle 3.4 (13.5), 6.1% (24.3%); neoclouds and xAI 2.5
  (9.3); labs 1.4 (5.6); other 1.6 (6.5). IG four P90 stays under 4% of OCF
  in every case (3.7% in `ig_pullback`).
- Cancellations in 2029-2030: 19.4 GW (P90 40.9), one-off cost $25.1B (P90
  $59.9B).
- Primary facts [F]: Virginia SCC final order in PUR-2025-00058 (GS-5 class
  from 1 Jan 2027 for loads of 25 MW and more: 85% of contracted T&D demand
  and 60% of generation demand as minimums, at least 14 years, collateral up
  to 60% of minimum charges); PUCT Project 58481, new 16 TAC 25.194 (order
  filed 18 Sep 2026, loads of 75 MW and more: $100,000 study fee, $50,000 per
  MW of security, CIAC not refundable, capacity reallocated after a 24-month
  milestone miss); BIS Bulletin 140 and the December 2026 Quarterly Review;
  Epoch AI's SEC XBRL series on hyperscaler capex and cash flow.
- What it shows [I]: the cost of idle capacity moves from chips (2026-2027)
  to power (2028-2030), and onto the tenants that signed long leases and
  utility contracts. The IG four carry it easily. Oracle's risk is a
  2029-2030 slow bleed whose size depends on whether idle power falls first
  on the lab-dependent chain. Utilities are protected by the new tariffs. One
  risk, the labs' ability to pay in 2028-2030, sits under Oracle's bonds,
  neocloud bonds, lab-site project loans and landlord CMBS and ABS.
- Site ledger (WS18, added later on 2026-12-12): with the site-level split,
  the lab-chain share of 2028 cash falls from 41% to 34%; the labs' share from
  10% to 1%; neoclouds and xAI rise from 16% to 24% and other tenants from 12%
  to 17%. Oracle's 2030 cash is 3.8 (11.6), 6.7% (20.9%) of 2028 OCF; P(> 20%)
  is 11% (base 14%).
- Re-run on model v4.8 (WS19, 2026-12-13): expected cost 17.7 / 36.0 / 40.1 /
  53.1 / 70.0 $B in 2026-2030 (P90 29 / 75 / 89 / 99 / 129); Oracle
  P(cash > 10% of 2028 OCF) 7% / 23% / 33% (lab chain first 27% / 47% / 56%;
  site ledger 5% / 23% / 35%); 2029-2030 cancellations 18.8 GW (P90 39.4),
  one-off $24B (P90 $58B). The calls do not change.
- Re-run on model v4.9 (WS20, 2026-12-13): expected cost 17.7 / 36.0 / 40.0 /
  50.5 / 64.0 $B in 2026-2030 (P90 29 / 75 / 90 / 96 / 120); cash fixed
  charges 4.0 / 11.2 / 16.6 $B in 2028-2030 at P50 (P90 19.5 / 36.7 / 46.6);
  Oracle P(cash > 10% of 2028 OCF) 7% / 22% / 30% (lab chain first 26% / 46% /
  53%; site ledger 5% / 21% / 31%); 2029-2030 cancellations 14.2 GW (P90
  32.0), one-off $18.4B (P90 $46.8B). The calls do not change; the 2029-2030
  tail is smaller because less on-site power waits for chips.
- Limits: the base splits idle power by a rule (the WS18 site ledger is the
  site-level check); the 2029-2030 OCF ratios use 2028 OCF; the cancellation
  shares and costs are estimates; neocloud and lab OCF ratios are not
  computed. Conviction: high on who carries the cost; medium on its size.

## Lab chains, site by site: the WS18 site ledger (2026-12-12)

Supply-chain workstream 18. Is the power signed for a lab matched by the chips
funded for it? Twenty US campuses that serve OpenAI, Anthropic and xAI
(Stargate, Microsoft Fairwater and the Crusoe Abilene expansion, Amazon's
Trainium campuses, CoreWeave, Fluidstack and TeraWulf lab leases, Colossus 2)
go on one ledger with their planned phases (facility MW at design peak, dated).
Script: `supply/chains/build_chains.py` (Monte Carlo, 200,000 draws, seed
20261218, numpy only, about 13 s) reads `supply/chains/inputs/chains_inputs.json`,
the WS4c money model (`supply/money/inputs/money_inputs.json`,
`supply/money/out/money_balance.json`), the WS12 US-share inputs
(`supply/us_share/inputs/us_share_inputs.json`), `model/results/gap_results_v4.json`
and `supply/credit/inputs/credit_inputs.json`, and writes
`supply/chains/out/chains_balance.json`. It does not feed the gap model; its
`for_credit_model.site_ledger_shares_2028` block is the WS17 `site_ledger` case.

Method [E]:
- Slip per campus: lognormal from a P50 and P90 in months (1.5-14 and 5-26),
  linked by a common factor (turbines, transformers, labor, permits; 0.35), a
  host factor (0.25) and, for OpenAI campuses, the lab money factor (0.15).
  Cancel and option odds where they apply (Jupiter 5%, Lordstown 35%, River
  Bend expansion signed 45%). A phase counts in year Y if its date plus slip
  falls in (Y, Y+1].
- Chips per chain: WS4c buyer money (facility GW, the same money and lab
  factors as WS17) x WS12 US weight x the share of each buyer's chips that
  serves the chain (Oracle 65-88% for OpenAI, Microsoft 25-55%, Amazon
  25-50% for Anthropic, SpaceX/xAI 65-92% for xAI, and so on). Each run scales
  buyers so their US sum is the gap model's US chips.
- Fill order in each lab hall: the host's chips for the chain; second fillers
  (the lab's own chips where it is the lessee); bring-your-own-chips (OpenAI and
  Anthropic chips still without a hall, 30-85%, mode 60%); re-letting to other
  labs' homeless chips (0-50%, mode 20%; xAI at 0.3 of that); the rest is
  dedicated idle power, capped at the model's idle power in the same run. The
  pool (all capacity not dedicated to a lab) is split as the WS17 base, with
  the labs' pool pipeline cut by their homeless chips.

Results [E] (P50, facility GW added from end-2026):

| Chain | Dedicated power end-2027 / end-2028 | Plan if on time, end-2028 | US chips end-2027 / end-2028 | Chips above power, end-2028 (P10-P90) | Own chips with no own hall, end-2028 (mean) |
|---|---|---|---|---|---|
| OpenAI | 2.0 / 5.8 | 9.6 | 5.2 / 10.4 | 4.7 (2.2-7.4) | 1.05 |
| Anthropic | 1.2 / 3.3 | 3.5 | 5.8 / 12.8 | 9.6 (7.3-12.2) | 4.9 |
| xAI | 0.56 / 0.58 | 0.6 | 2.1 / 4.3 | 3.7 (2.3-5.6) | 3.7 |

- Campuses: 15.5 GW planned for 2027-2028, 11.1 GW in service by end-2028
  (17.4 and 12.7 GW before the tracker moved Fairwater Wisconsin; the OpenAI
  row of the table is also from the run of 2026-12-15).
  Oracle's five Stargate campuses: 7.1 GW planned, 3.4 GW expected (Jupiter 0.2
  of 2.45 GW; P(last phase by end-2028) 20-30% at Shackelford, Saline and Port
  Washington).
- Idle power at end-2028: model P50 8.3 GW (mean 12.2); dedicated lab halls
  hold a mean of 0.15 GW (P90 0.58). Oracle's Stargate halls: mean 0.88 GW idle
  after its own chips, 0.45 after bring-your-own-chips, 0.14 after re-letting
  (P90 0.34); P(> 1 GW) 4%. Lab chips are 36% of the chips that fill the pool.
- Site-ledger split of idle power, 2028 (idle-weighted; P10-P90 when idle): IG
  four 46% (28-62%), Oracle 16% (6-34%), neoclouds and xAI 22% (8-37%), labs
  0.6% (0-1.3%), other 16% (6-32%).
- Cases, end-2028, P(Oracle's Stargate halls > 1 GW idle): no
  bring-your-own-chips 8%; no re-letting 14%; neither 27%; OpenAI money -30%
  18% (model idle mean 14.5 GW); all labs' money -30% 29% (18.6 GW); Jupiter on
  time 23%; all campuses on time 54% (OpenAI's power then above its chips in 51%
  of runs); xAI money at the S-1 run rate 5% (xAI homeless chips 1.6 GW, model
  idle mean 14.2 GW); Anthropic signs 2 GW more for 2028 6% (1.3 GW of it in
  service by end-2028).
- Checks: US chips 2027-2028 P50 57.9 GW vs 57.7 in the gap model; model idle
  at end-2028 P50 8.3 GW, P(idle) 0.695 (WS17 0.696); with no slips, OpenAI's
  dedicated power is 10.5 GW vs 10.7 GW of plan at the modes; the three chains
  take 48% of US chips in 2027-2028; shares sum to 1.00.
- What it shows [I]: lab campuses fill first and are rarely idle in 2027-2028,
  because every lab chain has more chips than dedicated power. Idle power sits
  in the general pool, and lab money shocks show up there. For Oracle the 2028
  trigger is two things at once: Stargate halls on time and OpenAI short of
  money; today slips protect it. Anthropic needs about 4.7-4.9 GW more hosting
  for its own chips by end-2028. xAI has about 3.7 GW of chips with no known
  2028 US campus: either WS4c's xAI money is too high (revisit in WS14) or new
  campuses will follow.
- Limits: 20 campuses, not every lab lease; chain shares at shared campuses
  (Fairwater 60%, CoreWeave 45%, Amazon 75% / 10%) are estimates; no lab has yet
  put its own chips in a rival's hall, so re-letting is a low-mode guess; slips
  are analyst estimates against Epoch's dates. Conviction: high that lab halls
  fill first; medium on the size of pool idle power and on who holds it.
- After model v4.8 (WS19, 2026-12-13) the chain script was re-run: model idle
  power at end-2028 P50 8.2 GW (mean 12.1), P(idle) 0.693; the site-ledger
  shares do not change.
- After model v4.9 (WS20, 2026-12-13) it was re-run again: model idle power at
  end-2028 P50 8.0 GW (mean 11.9), P(idle) 0.689; the site-ledger shares do not
  change.
- After the site tracker's new dates (2026-12-15, WORKPLAN row 28) it was
  re-run with new Fairwater Wisconsin phases: 443 MW in September 2028,
  1,103 MW in February 2029 and 828 MW in March 2030 (before: 443 MW in
  mid-2027 and 2 x 915 MW in 2028). OpenAI's dedicated power falls from 2.2 to
  2.0 GW at end-2027 and from 6.8 to 5.8 GW at end-2028. Its chips above
  dedicated power rise from 3.7 to 4.7 GW (P10-P90 2.2-7.4). Dedicated lab
  halls hold a mean of 0.12 GW of idle power (before 0.15; P90 0.44). Oracle's
  Stargate halls: 0.88 GW idle after its own chips, 0.43 after
  bring-your-own-chips, 0.12 after re-letting; P(> 1 GW) 3.7% (before 4.1%).
  Cases, P(Oracle's halls > 1 GW idle): OpenAI money -30% 15% (before 18%);
  all labs' money -30% 26% (29%); Jupiter on time 22% (23%); all campuses on
  time 53% (54%), and OpenAI's power is then above its chips in 27% of runs
  (51%). Site-ledger split of idle power, 2028: IG four 47% (29-62%), Oracle
  16% (6-34%), neoclouds and xAI 21% (8-37%), labs 0.6%, other 16% (6-31%);
  these shares are now in `supply/credit/inputs/credit_inputs.json`. With no
  slips, OpenAI's dedicated power is 9.4 GW against 9.6 GW of plan. Reading
  [I]: a delay at a Microsoft site leaves more OpenAI chips without their own
  hall, so Oracle's halls are a little less likely to stand idle.

## What the 2029-2030 grid check adds (2026-12-13)

Supply-chain workstream 19. The question: how many facility GW of data centers
on grid power start to run in 2029 and 2030, region by region? Model v4.2 to
v4.7 used a placeholder of 29 / 31 GW (P50), and that placeholder drives the
2029-2030 idle power. The WS19 block of `supply/grid/build_grid.py` (block
`ws19_2029_2030` in `supply/grid/inputs/grid_inputs.json`) draws 2029-2030
after every WS11 draw, so 2026-2028 do not change. Same basis as WS11 (IT ×
1.2); PJM from July data-center peak increments over peak per GW (0.65-0.85),
energized as the mean of this year's and next year's increments; the other
regions from ISO and utility evidence with a shared national factor and AR(1)
regional shocks. Pages were read with `supply/grid_2030/fetch_ws19.sh` (plain
HTTP GET; each file in its own new folder).

| Region | 2029, P10 / P50 / P90 GW | 2030, P10 / P50 / P90 GW | Share of the sum, P50 | Basis (short) |
|---|---|---|---|---|
| PJM | 4.9 / 7.7 / 11.5 | 5.3 / 8.7 / 13.3 | 28% / 29% | July increments +5.5 / +6.0 / +7.0 GW (2029-2031) vs PJM's 2026 load forecast +6.1 / +11.4 / +7.8 and the CRA soft path +6.5 / +6.5 / +8 [F, E] |
| ERCOT | 3.0 / 5.5 / 8.5 | 3.0 / 6.0 / 9.5 | 20% / 19% | Batch Zero audit: 40.7 GW of base load not yet energized passes verification; data centers ~29 GW of it; WS11 takes 8.6 GW in 2027-2028 and the rest arrives at 75-85% over 2029-2031 [F, E] |
| MISO | 2.5 / 4.5 / 7.5 | 2.5 / 5.0 / 8.5 | 16% / 16% | MISO 2026 forecast ~20 GW of data centers by 2030 (current path); we take about 60-65% [F, E] |
| SERC | 2.3 / 4.0 / 6.5 | 2.3 / 4.3 / 7.0 | 15% / 14% | Southern 21 GW signed + 7 GW late stage; Georgia Power 16.1 GW committed; Duke 7.8 GW signed [F2, E] |
| WECC | 1.6 / 3.0 / 4.8 | 1.6 / 3.2 / 5.2 | 11% / 10% | APS 4.7 GW committed over ten years; SRP ~7 GW of large loads; reserve margins near 10% [F2, E] |
| SPP | 1.0 / 2.0 / 3.5 | 1.0 / 2.2 / 4.0 | 7% / 7% | FERC-approved HILLGA / CHILL pathways; Modo +5.1 GW by 2030; Evergy ~2.6 GW signed [F, F2, E] |
| NY/NE | 0.1 / 0.3 / 0.8 | 0.1 / 0.4 / 0.9 | 1% / 1% | New York moratorium on new large hyperscale sites (EO 62) [F] |
| **US** | **19.1 / 27.6 / 38.5** | **20.3 / 30.3 / 43.1** | | v4.2 placeholder 19 / 29 / 41 and 20 / 31 / 45 |

- The P50 is 5% (2029) and 2% (2030) below the placeholder, and the P90 is
  lower (38.5 vs 41; 43.1 vs 45). Sum of grid hookups 2026-2030: 115.4 GW
  (P50).
- PJM's data-center July peak on our path: 26.8 GW (22.3-31.6) in 2029, 32.9
  (26.7-40.1) in 2030, 39.8 (31.9-49.4) in 2031. PJM's 2026 load forecast:
  27.4 / 38.8 / 46.6 GW. CRA's independent forecast (PJM Load Analysis
  Subcommittee, 2026-11-02, read off the chart, ±1 GW): soft supply limit
  25.0 / 31.5 / 39.5, probability-adjusted utility submissions 27.0 / 33.5 /
  41.0, hard 1-in-10 limit 15.8 / 20.0 / 30.5 (shortfall 11.5 GW in 2030) [F].
- Supply adequacy [F]: the 2028/29 PJM capacity auction cleared 6,831 MW UCAP
  short of the reliability requirement with 525 MW of new and uprated
  generation; the 2029/30 auction opened on 2026-12-09 (forecast peak
  171,916 MW, cap $337.83/MW-day); PJM proposes to drop new large loads that do
  not bring their own capacity from the 2029/30 demand curve. NERC: PJM's
  anticipated reserve margin falls below the reference level from 2029 [F2].
- Signed pipelines run far above what the grid can connect [F2]: AEP 84 GW of
  contracted load by 2031; Dominion 12.2 GW under ESAs, 9.8 GW under
  construction letters, 32.8 GW in engineering; ERCOT's queue 445.8 GW by 2033.
  We count hookups, not contracts.
- Cases (grid P50, 2029 / 2030): `pjm_at_2026_load_forecast` 31.7 / 34.5 GW
  (PJM at its own forecast, no haircut); `pjm_at_1in10` 23.8 / 30.5 (CRA hard
  path less ~1 GW islanded on-site load); `all_regions_at_plan` 43.3 / 48.0
  (PJM at its forecast and every other region at its P90).
- What would move it: the 2029/30 PJM auction result (shortfall and new
  generation), PJM's 2027 load forecast (January 2027), ERCOT's Batch Zero
  energization pace in 2027, and MISO's 2027 forecast. A PJM path at the 1-in-10
  limit takes about 3.8 GW off 2029.
- Limits: PJM is the only region with a time series of data-center peaks; the
  other regions are ranges from ISO forecasts and utility pipelines with
  haircuts [E]. Conviction: medium on the level, high that hookups stay far
  below signed contracts.

## What the 2029-2030 on-site check adds (2026-12-13)

Supply-chain workstream 20. The question: how much new on-site
(behind-the-meter) nameplate do US AI data centers switch on in 2029 and 2030?
Model v4.2 to v4.8 used a placeholder of 26 / 30 GW (P50), and with WS19's grid
path it drives the 2029-2030 idle power. The WS20 block of
`supply/turbines/build_turbines.py` (block `ws20_2029_2030` in
`supply/turbines/inputs/turbines_inputs.json`) draws three lenses in the same
50,000 runs as WS7, so 2026-2028 do not change and a bad year for the makers is
also a bad year for the projects. (1) Supply lens, the ceiling: the 2029-2030
output of 17 makers × the share that goes to US data centers, lagged to first
power as in WS7. (2) Orders lens: the supply lens × (booked share + fill × open
share), plus seven heavy-duty frame projects. (3) Project lens: the same frames,
13 named campus rows and a long tail not yet announced. The base is half the
orders lens and half the project lens, from the same draw. Facility load =
nameplate ÷ about 1.43 (WS16).

| GW of nameplate unless a share | 2029, P50 (P10-P90) | 2030, P50 (P10-P90) |
|---|---|---|
| Slots for US data centers (supply lens, before the lag) | 22.4 (17.2-28.2) | 24.2 (18.0-31.1) |
| Share of the slots booked today [E] | 55% (40-70%) | 30% (15-45%) |
| Share of open slots that buyers fill [E] | 60% (30-90%) | 60% (30-90%) |
| Orders lens: energized (lagged deliveries plus frames) | 24.0 (18.4-30.1) | 22.6 (16.0-30.1) |
| Heavy-duty frames energized | 4.8 (2.2-7.9) | 4.1 (1.6-7.6) |
| Named campuses, not frames | 11.8 (6.7-17.7) | 10.5 (5.3-16.9) |
| Long tail, not yet announced | 5.0 (1.5-10.0) | 8.0 (2.5-15.0) |
| Project lens | 22.0 (13.3-32.3) | 23.2 (13.3-35.0) |
| **Base: half orders, half projects** | **23.0 (16.4-30.6)** | **22.9 (15.4-31.7)** |
| Facility load of the base | 15.8 (11.2-21.2) | 15.8 (10.5-22.0) |
| Supply-ceiling case (`onsite_ws20_supply_ceiling`) | 24.4 | 26.7 |
| Low-fill case: buyers fill 30% of open slots (`onsite_ws20_low_fill`) | 21.5 (15.3-28.6) | 19.4 (12.9-27.4) |
| v4.8 placeholder | 26 | 30 |

- Makers [E]: four carry about half of the 2029 slots: Bloom, INNIO,
  Caterpillar's G3500 line and GE Vernova's aero units (52% of the P50 sum);
  gas engines carry 48%. A slip at any one of the four moves the year by about
  1 GW.
- Booked share [E]: in February 2026 Jefferies put small-unit makers at about
  65% booked for 2028 and 33% for 2029, and frame makers above 90% and 70%
  [F2]. Orders since then (INNIO, FTAI, Baker Hughes, Caterpillar, Doosan from
  May 2029, about 20 GW of behind-the-meter orders in Q2 2026 per SemiAnalysis)
  take 2029 to about 55%; Caterpillar takes engine orders out to 2029 and
  turbine orders into 2030 [F].
- Named frames [F]/[F2]: Homer City (4.5 GW, seven GE 7HA.02, about 3.7 GW for
  data centers, no tenant named), Chevron and Microsoft's Project Kilby in West
  Texas (2.67 GW, first power 2028), xAI Southaven (Doosan 380 MW class units)
  and others.
- Outside views [F2]: Enverus 31.6 GW of new behind-the-meter generation in
  2026-2030 (29.6 GW gas); Rystad about 140 GW planned and a risked on-site gas
  burn of about 3.0 Bcf/d by 2030 (about 28.5 GW of our nameplate); Cleanview
  116 GW announced, 4.9 GW operating and 15.8 GW under construction (November
  2026); RBC 101 GW of behind-the-meter gas announced. They imply about 6 GW a
  year in 2029-2030, the case `onsite_outside_views`.
- Gas check [E]: our path burns 6.5 Bcf/d in 2029 and 8.9 Bcf/d in 2030 (P10-P90
  6.5-11.9) if every plant runs as main supply at 75%, about three times
  Rystad's risked figure and more than RBC's 6.1 Bcf/d for all data-center gas.
  The two views meet only if most units become backup or stand-by at
  grid-connected sites (WS16 counts about 3 GW of facility load moved to the
  grid by 2030) or go to other work.
- What would move it: the makers' Q4 results (late January to February 2027)
  and their 2030 bookings by mid-2027 (more than half booked: toward the supply
  ceiling; less than 30%: toward low fill); Kilby's final investment decision
  (expected by end-2026) and a named tenant at Homer City; Cleanview below about
  13 GW running at end-2027 (toward the outside views); gas laterals and firm
  gas contracts for the West Texas and Wyoming campuses.
- Limits: maker output and US shares for 2029-2030 are [E] from capacity plans
  and order news; the booked shares are estimates; the outside views count
  projects, not maker slots, and we cannot reconcile them fully. Conviction:
  medium on 2029 (about 55% booked), low on 2030 (about 30%); high that gas
  supply, not machines, is the harder limit if the base path is built.

## What the 2029-2030 money check adds (2026-12-13)

Supply-chain workstream 21. The question: how many GW of new accelerators can
buyers pay for in 2029 and 2030, buyer by buyer? Model v3 to v4.9 grew global
chips by a flat ×1.08 a year after 2028 (P10-P90 0.90-1.28). The WS21 block of
`supply/money/build_money.py` (block `ws21_2029_2030` in
`supply/money/inputs/money_inputs.json`; seed 20261221, 50,000 draws) starts
from each WS4c draw for 2028 (capex, AI-IT share of capex, chip mix and price
per facility GW, buyer by buyer) and moves each buyer on with its own draws.
(1) The IG four (Alphabet, Amazon, Microsoft, Meta): capex = operating cash flow
(OCF) × capex/OCF. OCF growth is 4-24% in 2029 (mode 13%) and 3-22% in 2030
(mode 12%); capex/OCF falls about 5-10% a year at the mode. (2) Oracle, the
neoclouds, SpaceX/xAI, Anthropic and OpenAI (the chips they buy themselves) and
sovereign and other buyers: a growth range per buyer. (3) China: $0-30B a year
of US chips. The draws load on three shared factors (the AI capex cycle, lab
revenue and credit), each carried from 2029 to 2030 (correlation 0.6-0.8),
plus each buyer's own noise. At the mode the AI-IT share rises about 1.5 points
a year, custom chips gain 0-5 points of each buyer's mix a year (AMD 0-2), and
the price per facility GW rises about 3-5% a year. Growth = GW in year y ÷ GW
in year y − 1, so the 2026 calibration cancels.

| P50 (P10-P90) | 2028 | 2029 | 2030 |
|---|---|---|---|
| Capex, all buyers, $B | 1,853 (1,566-2,151) | 1,941 (1,588-2,356) | 2,047 (1,564-2,671) |
| AI-IT spend, calibrated, $B | 1,136 (925-1,371) | 1,219 (965-1,532) | 1,311 (972-1,762) |
| Blended price per facility GW, $B | 24.5 (23.3-25.9) | 24.4 (22.5-26.5) | 24.3 (21.5-27.2) |
| Money GW: Nvidia / custom chips / AMD | 22.8 / 20.0 / 3.4 | 22.1 / 23.9 / 3.8 | 21.7 / 27.9 / 4.2 |
| **Money GW, all** | **46.3 (37.8-55.7)** | **50.0 (39.6-62.6)** | **54.1 (40.2-72.4)** |
| Growth for the gap model | | 1.086 (0.947-1.228) | 1.086 (0.956-1.224) |
| Nvidia revenue in the clusters that buyers fund, $B | 601 (483-732) | 606 (475-767) | 613 (451-833) |
| Big-5 capex less OCF, $B (before dividends and buybacks) | 172 (35-302) | 74 (−88 to 247) | −13 (−222 to 233) |

- By buyer, money GW 2028 → 2030 at P50: Alphabet 9.2 → 10.8, Amazon 6.7 →
  8.1, Microsoft 4.6 → 5.3, Meta 5.0 → 5.5, Oracle 2.4 → 2.1, neoclouds 4.2 →
  4.5, SpaceX/xAI 3.3 → 3.3, Anthropic direct 5.0 → 6.6, OpenAI direct 2.1 →
  2.3, sovereign and other 3.4 → 4.2, China 0.3 → 0.3. The IG four fund about
  55% of the GW; their capex grows 4-5% a year at P50 while their OCF grows
  about 12-14% [E].
- What moves 2030 money most (input at its P10 and P90, same draws): lab
  revenue 46.1 → 63.3 GW (17.2), price per GW 46.4 → 63.6 (17.1), the AI capex
  cycle 49.0 → 59.2 (10.1), credit 49.5 → 59.0 (9.5), memory prices 49.8 →
  58.7 (8.9), IG OCF growth 51.3 → 57.0 (5.7), AI-IT share 51.3 → 56.8 (5.4),
  the shift to custom chips and AMD 52.2 → 56.0 (3.9).
- From 2028 to 2030 (means): capex growth adds 6.9 GW, a higher AI-IT share
  2.1 GW and the shift to custom chips and AMD 2.9 GW; higher prices per GW take
  3.1 GW off. Custom chips pass Nvidia in GW in 2029 at P50.
- Outside views [Fs]: SemiAnalysis's accelerator capex after its 13 November
  cut grows 5.0% in 2029 and 16.0% in 2030 (our 2030 growth is below it in 78%
  of runs; on its path 2030 money is 57.0 GW); Vanguard's consensus hyperscaler
  capex dips 8% in 2029 and rises 9% in 2030 (51.6 GW); the Street has Nvidia at
  about $0.90-0.94T in FY2029 and $1.09T in FY2030, against $0.61T a year in the
  clusters that buyers fund here; Huang's $3-4T of AI infrastructure a year by
  2030, against all-buyer capex of $2.05T (P90 $2.67T).
- Funding: the Big-5 gap between capex and OCF closes by 2030 at P50 (capex
  above OCF in 72% of 2029 runs and 47% of 2030 runs). The swing buyers are the
  labs and the levered builders, about 36% of the 2029 GW: Oracle 4%, neoclouds
  and SpaceX/xAI 15.5%, OpenAI and Anthropic direct 16.6%.
- What would move it: OpenAI's and Anthropic's revenue against plan (about half
  of plan: toward about 46 GW worldwide in 2030; at or above plan: about 63 GW);
  credit for levered builders (CoreWeave bond yields above 16%, Oracle at BBB−,
  AI-related debt issuance a record $599B in 2026); the IG four's 2027 capex
  guides (late January to early February 2027); Rubin Ultra and Feynman system
  prices, HBM4E contracts and the DRAM path; Broadcom's FY2028 XPU outlook.
- Limits: the growth ranges, factor loadings and correlations are [E] and
  [S]; SemiAnalysis's figures come from second-hand reports and search
  summaries; the Street's Nvidia figure is total revenue, ours is Nvidia's
  revenue content in the clusters that buyers fund. Conviction: medium on the
  2029-2030 median, low on the tails.

## What the 2029-2030 US-share check adds (2026-12-13)

Supply-chain workstream 22. The question: what share of the world's new AI
chips goes to US sites in 2029 and 2030? Model v4.4 to v4.10 extended WS12 by
trend: 0.5-3.5 points off the share each year after 2028, which gave 67.5% and
65.4%, with no named cause. The WS22 block of
`supply/us_share/build_us_share.py` (block `ws22_2029_2030` in
`supply/us_share/inputs/us_share_inputs.json`; seed 20261220, 200,000 draws)
runs after every WS12 draw, so 2026-2028 do not change, and builds 2029-2030
two ways from each 2028 draw.

(1) Buyer lens: WS21's GW by buyer (`supply/money/out/money_balance.json`;
Alphabet 9.9 / 10.8 GW, Amazon 7.3 / 8.1, Anthropic direct 6.0 / 6.6, Meta
5.2 / 5.5, Microsoft 4.9 / 5.3, neoclouds 4.4 / 4.5, sovereign, enterprise and
other 3.8 / 4.2, SpaceX/xAI 3.3 / 3.3, OpenAI direct 2.2 / 2.3, Oracle 2.2 /
2.1 in 2029 / 2030; money P50 50.0 / 54.1 GW) x each buyer's US share. Each
buyer starts from its 2028 share and moves more GW abroad. Then one net term,
in points of all US buyers' GW, adds five named drivers (P50, 2029 / cumulative
2030; plus = toward sites abroad): sovereign and inference demand abroad
+1.5 / +3.24; US local opposition after the midterms +0.5 / +1.25; the BIS
remote-access rule and the China halt −1.0 / −2.07; Gulf security −0.3 /
−0.7; the pull of idle US power −0.5 / −1.25. Net +0.21 / +0.45. Effects on
the buyer lens against 2028, in points of US share: buyer mix −0.07 / −0.24,
moves abroad −1.36 / −2.71, the net term −0.21 / −0.44.

(2) Region lens: the ratio of non-US to US chips starts from each draw's 2028
value and moves with the growth of data-center supply by region in JLL's 2026
Global Data Center Outlook (Americas 17% a year to 2030, Asia-Pacific 12%, EMEA
10%; the US about 90% of the Americas; China's part of Asia-Pacific taken
out), plus an error term of −3 to +7 points a year, because AI chips can move
differently from all supply. The ratio falls about 4% a year at P50
(multiplier 0.958).

Base = the mean of the two lenses in each draw.

| US share of new AI chips | 2029, P50 (P10-P90) | 2030, P50 (P10-P90) |
|---|---|---|
| Base (model v4.11) | 68.9% (63.7-73.6) | 68.3% (62.6-73.4) |
| Buyer lens | 67.7% (62.0-72.9) | 65.8% (58.9-72.3) |
| Region lens | 70.2% (65.0-74.7) | 70.8% (65.4-75.5) |
| WS12 extension (v4.4-v4.10) | 67.5% (62.2-72.2) | 65.4% (59.7-70.6) |
| Ledger lens (outside view) | 75.6% (69.8-80.5) | 74.1% (67.2-80.0) |
| Case: ex-US surge | 65.0% | 60.5% |
| Case: policy tight | 72.4% | 75.3% |
| Case: China reopens (2.5 GW a year, 1.0-4.5) | 65.4% | 65.0% |

For reference, the 2028 share from WS12 is 69.5% (64.4-74.0). Chips outside
the US at the money P50: about 14.1 GW in 2028, 15.5 GW in 2029 and 17.2 GW in
2030 (buyer lens 16.2 / 18.5; region lens 14.9 / 15.8; WS12 extension 16.3 /
18.7). The base is above the WS12 extension's P50 in 64% of 2029 draws and 75%
of 2030 draws.

What the 2024-2026 evidence shows (all in `outside_views` of the output):

- Epoch AI chip imports [F]: the US share of chip power, world less China's
  own chips, was 60.8% in 2024, 71.8% in 2025 (77.0% in H2) and 78.6% in H1
  2026. Rising, not falling.
- 10-K country tables [F2: search results; SEC pages not reachable]: the US
  share of the year's increase in long-lived assets was 62.3% (FY2025) and
  67.9% (FY2026) at Microsoft, 72.9% at Alphabet (2025) and 92.4% at Meta
  (2025).
- Synergy Research [F2]: the US share of hyperscale capacity rose from 52%
  (2022) to 55% (Q3 2025).
- Epoch frontier data centers [F]: tracked sites hold 41.6 GW in the US and
  4.4 GW elsewhere outside China by end-2028 (90%).
- The other way: Deloitte [F2] expects AI compute outside the US and China to
  go from 10% (2025) to 20% (2030), and SemiAnalysis [F] wrote on 2026-10-19
  that the ex-US build-out accelerates sharply in 2027 and gains share in 2028.

The ledger lens: a 12-region ledger of AI power added per year outside the US,
from announced plans with a cut for what gets built. P50, 2026 → 2030, GW a
year: Europe 1.0 → 2.0; Gulf 0.35 → 1.0; India 0.25 → 0.9; Southeast Asia
1.2 → 0.8; Australia and New Zealand 0.15 → 0.5; Korea 0.15 → 0.4; Japan
0.2 → 0.35; Canada 0.1 → 0.3; Latin America 0.05 → 0.2; Taiwan 0.05 ->
0.15; other 0.05 → 0.15; China (US chips, onshore) 0.23 → 0.1. Total 3.87
(3.36-4.42) → 7.89 (6.02-10.0), a ratio of 2.04x (1.61-2.53). We use only the
growth: non-US chips in 2030 = non-US chips in 2026 (6.89 GW, 6.21-7.60) x
that ratio. It gives a US share of 75.6% / 74.1%, six to seven points above
the base, because it starts from the measured 2026 level: its growth finds
about 10 GW of chips outside the US in 2028, against the 14 GW that a 69.5%
US share needs. Either the ledger misses capacity (it counts named AI sites,
not chips in cloud regions and enterprise rooms) or the fall to 2028 in WS12 is
too steep. It is a case, not the base, and it is the main open point for WS14.

What moves the 2030 share most (swing in points between each input's P10 and
P90; `tornado_2030_p50`): moves abroad by buyer 3.14; sovereign and inference
demand 2.98; the region lens's error term 2.04; US local opposition 1.99; the
idle-power pull 1.99; export rules 1.69; Gulf security 0.99.

Conviction: medium that the 2030 share is within 5 points of 68%; high that
the share does not decide the 2029-2030 view (no lens or case closes the gap);
low on the 2028 level that both lenses start from.

Checks: every WS12 output is the same as before; the case `us_share_ws12`
matches v4.10 on every shared key; 2026-2028 do not change in the gap model.
Signposts: Epoch's quarterly chip-import file (a second half of 2026 at or
above 78% says the fall has not begun); the 10-K country tables (Alphabet and
Meta in February 2027, Microsoft in July 2027); the final BIS remote-access
rule and Gulf license terms; state sessions January-June 2027; Nvidia's
sovereign revenue; Stargate UAE phase 2 and Humain's first 84 MW; JLL's next
outlook.

## Economic rent by link: who earns it and how it moves (WS23; corrected with WS24) (2026-12-13)

The user asked (2026-12-13) where the bottlenecks are and how economic rent
changes with them. `supply/rent/build_rent.py` (100,000 draws, seed 20261213)
measures, for 15 links, the operating profit above a normal margin ("rent"),
and moves it through 2030. It reads gap model v4.11, the money model (WS4c,
WS21), the credit view (WS17), the US share (WS22), the bottleneck ledger and
the memory balance (WS24, next section). It does not feed the gap model, so no
gap number changes.

Correction (2026-12-13). The first run put the pool at $700 B a year and memory
at $481 B. That count left out Kioxia, SanDisk and CXMT, and it under-sized
Micron (August quarter: revenue $54.2 B, gross margin 87% [F2]). Memory is now
three links (standard DRAM, HBM, NAND). For 2027-2028 their volume and rent per
bit come from the memory balance and not from the rule. The numbers below
replace the first run. The ranking of the links did not change; the size of
memory did.

Update (2026-12-18, WS25). For 2029 and 2030 the three memory links now take
volume and rent per bit from the memory balance for 2029-2030 (WS25, two
sections down), not from the rule. The 2030 numbers in the tables below are the
run of 2026-12-13. After WS25 [I]: the 2030 pool is $1,085 B (P10-P90
676-1,572; was $914 B); memory is $765 B (was $594 B), 71% of the pool (was
65%); the 2029 pool is $986 B (was $1,047 B). 2030 cases: the makers' view
$2,530 B (was $2,012 B); TrendForce's bear case $699 B (was $769 B); Nvidia
keeps its margin $1,141 B (was $971 B); TSMC raises prices again $1,093 B (was
$923 B); idle power stops orders early $1,076 B (was $906 B). 2027 and 2028 do
not change. The rule still sets every link outside memory after 2028.

How it is measured:

- Rent now = revenue x (operating margin now - normal margin); or (price now -
  normal price) x quantity (PJM capacity); or excess yield x cost x leased
  stock (developers); or a direct range (substrates, nuclear contracts, the
  wage premium). "Now" is the latest reported quarter x 4, mostly Q3 2026.
  "Normal" is the company's own margin before the AI build [E: from memory, not
  checked against filings, because sec.gov does not open here].
- Each link has an AI share: the part of its rent that the AI bill pays.
- Forward rule [E]. Each year a link's pricing power on new business is
  multiplied by a factor set by its state: binds 1.15 (1.05-1.30), tight 1.00
  (0.90-1.08), loose 0.70 (0.50-0.85) for a commodity-like seller or 0.87
  (0.75-0.95) for a differentiated one; "capped" holds at 1.0. Reported rent =
  2026 rent x volume x (locked share + (1 - locked share) x that index). Order
  books ramp to the backlog price; leases carry the yield of the year in which
  they were signed. One draw per link carries through all years.
- Memory in 2027-2028 [E]. Bits sold and rent per bit of the three memory links
  are copied from `supply/dram/out/dram_balance.json` (`for_rent_model`), and
  the rule starts in 2029. The three links share part of one draw (correlation
  0.6). The script checks the copy (`checks.ws24_inputs_match`).
- Volume comes from the models: global chips, US usable power, Nvidia revenue
  in funded clusters and custom-chip spend (P50 in 2030, 2026 = 1: 1.81 / 2.82
  / 1.59 / 4.05).

Rent in $B a year, P50 (P10-P90):

| Link | Who | Now | Of which measured | Inside the AI bill | State used, 2027-2030 | 2027 | 2028 | 2030 |
|---|---|---|---|---|---|---|---|---|
| Standard DRAM (DDR5, LPDDR; without HBM) | Samsung, SK hynix, Micron, CXMT | 387 (352-424) | 353 | 33 | binds, loose, loose, loose | 530 | 548 | 354 (143-695) |
| HBM | SK hynix, Samsung, Micron | 18 (13-23) | 0 | 18 | binds, tight, loose, loose | 81 | 72 | 62 (25-129) |
| NAND flash and SSDs | Samsung, SK hynix, Kioxia, Micron, SanDisk | 229 (213-245) | 229 | 34 | loose, loose, loose, loose | 275 | 248 | 160 (54-341) |
| Merchant accelerators | Nvidia (data center) | 122 (88-145) | 122 | 122 | tight, loose, loose, loose | 153 | 135 | 103 (56-160) |
| Custom-chip design partners | Broadcom (measured); Marvell, MediaTek, Alchip, GUC (not measured) | 20 (12-27) | 20 | 20 | tight, tight, tight, tight | 42 | 53 | 76 (40-124) |
| Leading-edge logic and CoWoS | TSMC | 31 (24-37) | 31 | 11 | binds, tight, tight, tight | 39 | 42 | 45 (28-68) |
| Optical modules and lasers | Innolight, Eoptolink (measured); Coherent, Lumentum, Fabrinet and DSP makers (not measured) | 7.0 (5.3-9.4) | 3.8 | 6.2 | loose, loose, loose, loose | 6.4 | 5.0 | 2.8 (0.7-6.7) |
| Substrates, T-glass and laminates | Nittobo, Ibiden, Unimicron, Resonac, MGC | 1.0 (0.5-1.8) | 0 | 0.6 | tight, loose, loose, loose | 1.2 | 0.9 | 0.5 (0.1-1.3) |
| Rack and server assembly | Quanta, Wiwynn, Foxconn | 0 (0-0) | 0 | 0 | loose, loose, loose, loose | 0 | 0 | 0 (0-0) |
| Cooling and in-building electrical gear | Vertiv (measured); Schneider, Eaton, nVent, Delta (not measured) | 4.6 (3.0-6.8) | 2.3 | 2.7 | tight, tight, loose, loose | 7.2 | 8.7 | 6.9 (3.6-12) |
| Gas turbines, engines and fuel cells | GE Vernova, Siemens Energy (measured); MHI, Caterpillar, Bloom (not measured) | 5.0 (3.6-6.5) | 3.5 | 1.7 | binds, loose, loose, loose | 6.8 | 8.8 | 12 (7.8-18) |
| Transformers and high-voltage gear | HD Hyundai Electric, Siemens Energy Grid Technologies, Hyosung (measured); Hitachi Energy, GE Vernova Electrification, Eaton (not measured) | 4.9 (3.4-6.9) | 2.3 | 1.2 | tight, tight, tight, loose | 5.4 | 5.9 | 6.2 (3.5-10) |
| Owners of existing power plants | PJM generators (Constellation, Vistra, Talen and others); nuclear contracts | 13 (11-15) | 12 | 8.2 | capped, capped, capped, open | 13 | 13 | 12 (6.1-20) |
| Data-center developers and landlords | Digital Realty and private developers with powered sites | 2.5 (1.1-4.4) | 0 | 2.5 | binds, loose, loose, loose | 7.3 | 14 | 27 (11-50) |
| Site labor and electrical contractors | Electricians and other trades; EMCOR (measured), Quanta, IES, MYR (not measured) | 10 (6.5-15) | 0.4 | 8.7 | tight, tight, loose, loose | 19 | 23 | 12 (4.6-25) |
| **Pool** | | **853 (802-903)** | 778 | 269 | | **1,189** | **1,190** | **914 (584-1,416)** |

2027 and 2028 by link, $B a year, P50 (P10-P90). Volume and rent per unit are
against now (= 1). "Locked" is the share of the year's volume at prices set
before that year.

| Link | 2027 | 2028 | Volume, 2027 / 2028 | Rent per unit, 2027 / 2028 | Locked, 2027 / 2028 |
|---|---|---|---|---|---|
| Standard DRAM (DDR5, LPDDR; without HBM) | 530 (468-601) | 548 (420-708) | 1.14 / 1.40 | 1.28 / 1.01 | 30% / 20% |
| HBM | 81 (50-123) | 72 (39-121) | 1.32 / 1.24 | 3.50 / 3.30 | 0% / 0% |
| NAND flash and SSDs | 275 (240-312) | 248 (171-339) | 1.23 / 1.46 | 0.98 / 0.71 | 23% / 12% |
| Merchant accelerators | 153 (109-190) | 135 (91-180) | 1.49 / 1.55 | 0.85 / 0.74 | 0% / 0% |
| Custom-chip design partners | 42 (25-59) | 53 (31-78) | 2.15 / 2.77 | 1.00 / 1.00 | 33% / 0% |
| Leading-edge logic and CoWoS | 39 (29-48) | 42 (30-55) | 1.13 / 1.19 | 1.15 / 1.15 | 33% / 0% |
| Optical modules and lasers | 6.4 (4.2-9.3) | 5.0 (2.4-8.3) | 1.35 / 1.49 | 0.70 / 0.49 | 0% / 0% |
| Substrates, T-glass and laminates | 1.2 (0.6-2.2) | 0.9 (0.4-1.8) | 1.25 / 1.36 | 1.00 / 0.70 | 1% / 0% |
| Rack and server assembly | 0 | 0 | 1.38 / 1.55 | - | - |
| Cooling and in-building electrical gear | 7.2 (4.6-11) | 8.7 (5.3-14) | 1.59 / 1.93 | 1.00 / 1.00 | 33% / 0% |
| Gas turbines, engines and fuel cells | 6.8 (4.8-9.1) | 8.8 (6.0-13) | 1.10 / 1.21 | 1.15 / 1.00 | 100% / 100% |
| Transformers and high-voltage gear | 5.4 (3.7-7.6) | 5.9 (4.0-8.5) | 1.10 / 1.21 | 1.00 / 1.00 | 75% / 50% |
| Owners of existing power plants | 13 (11-15) | 13 (11-15) | 1.00 / 1.00 | 1.00 / 1.00 | 71% / 41% |
| Data-center developers and landlords | 7.3 (3.2-13) | 14 (5.9-25) | 2.97 / 5.52 | 1.15 / 0.80 | by lease |
| Site labor and electrical contractors | 19 (12-27) | 23 (14-35) | 1.83 / 2.32 | 1.00 / 1.00 | 17% / 0% |
| **Pool** | **1,189 (1,081-1,307)** | **1,190 (978-1,439)** | | | |
| Inside the AI bill | 422 (360-487) | 421 (348-504) | | | |

- [I] **The bottleneck and the rent are not at the same link.** Usable power
  binds in 2026 (0.73x), but power-side suppliers earn $41 B, 5% of the pool.
  Chip-side suppliers earn $812 B. Rent needs a scarce product, a seller that
  is free to re-price and a buyer that can pay; power-side prices are
  regulated, capped (the PJM collar), in fixed-price order books or in 10-15
  year leases.
- [I] Chip-side rent inside the AI bill is $243 B (206-274), 35% of AI IT spend
  at the Q3 2026 run rate ($702 B). Nvidia's excess is 28% of its revenue.
- [I] Memory is the largest pool ($634 B, 74% of it now and 65% in 2030), and
  the AI bill pays about 13% of it. The rent comes from the whole DRAM and NAND
  market: by the count in WS24, bits made are 0.95x of bits wanted for standard
  DRAM in 2026 and 0.97x for NAND, because HBM takes the new wafers.
- [E] The pool is $1,189 B in 2027 (1,081-1,307) and $1,190 B in 2028
  (978-1,439), and $914 B in 2030 by the rule. 2027 is the contracted year
  (P10-P90 about +/-10%). 2028 is open (about +/-19%), and its average hides a
  lower exit rate: the standard-DRAM contract price ends 2028 at 0.83x the 3Q26
  level against 0.98x on the year average, and the rule gives $451 B of
  standard-DRAM rent in 2029 against $548 B in 2028.
- [E] Foundry plus custom-chip partners plus the power side go from 11% to 22%
  of the pool. Power-side rent rises ($41 B to $80 B) because order books and
  leases convert; $27 B of the 2030 number is the developers' lease premium,
  against WS17 cash charges on idle power of $16 B at P50 and $46 B at P90.
- [E] HBM is contracted for the vendors' plan, not for the model's chip count.
  The makers plan HBM bits at 1.55x of 2026 in 2027; the chips in the gap model
  need 1.21x (1.05-1.39). The difference is 28% (11%-49%), about $44 B at 2027
  prices. In the rent path buyers take half of it.
- 91% of the 2026 pool comes from reported company numbers [F2]; the rest is
  sized [E] (CXMT, HBM margins, the split of memory profit by product, other
  optics, turbine and transformer makers, contractors).

The price valve [I]. When money sets the chip count (2028-2030), a price cut
buys more chips at the same budgets: extra GW = freed $ / (AI IT spend - freed
$) x total GW x US share. So rent and idle power are two sides of one number.
Memory is 24.4% of the AI IT bill in 2028 (WS24).

| If | Money freed in 2028, $B | More US chips in 2028, GW | Share of the 2028 gap (-12.2 GW) | More US chips in 2030, GW | Share of the 2030 gap (-12.9 GW) |
|---|---|---|---|---|---|
| Nvidia cuts its prices by 10% | 60 | 1.8 | 15% | 1.8 | 14% |
| Nvidia's excess margin goes to normal | 170 | 5.7 | 46% | 5.6 | 44% |
| Memory prices halve | 138 | 4.5 | 37% | 4.1 | 32% |
| Both of the last two | 308 | 12.0 | 98% | 11.2 | 87% |

Cases (pool, $B a year, P50 with P10-P90), on common random numbers:

| Case | 2027 | 2028 | 2030 |
|---|---|---|---|
| Base | 1,189 (1,081-1,307) | 1,190 (978-1,439) | 914 (584-1,416) |
| Memory shortage lasts to 2030 (the makers' view) | 1,225 (1,118-1,343) | 1,559 (1,356-1,804) | 2,012 (1,503-2,683) |
| The memory cycle turns in 4Q27 (TrendForce's bear case) | 1,137 (1,023-1,256) | 992 (795-1,213) | 769 (504-1,170) |
| Nvidia keeps its Q4-guide margin to 2030 | 1,189 (1,081-1,307) | 1,211 (998-1,461) | 971 (638-1,475) |
| TSMC raises prices again for 2028 | 1,189 (1,081-1,307) | 1,197 (985-1,446) | 923 (593-1,424) |
| Idle power stops power-side orders a year early | 1,189 (1,080-1,307) | 1,180 (968-1,429) | 906 (576-1,408) |

Limits. Normal margins are estimates. The split of each memory maker's profit
into standard DRAM, HBM and NAND is an estimate (the maker totals are
reported); HBM margins and CXMT are not measured; YMTC, Nanya and Winbond are
not counted. Outside memory in 2027-2028 the path is a rule with stated factors
(`supply/rent/inputs/rent_inputs.json`), not a forecast. AMD, CPUs, networking
silicon outside Broadcom, regulated utilities, land and the labs are not
counted. Clouds and neoclouds are memo lines, outside the pool: Google Cloud
and AWS earn about $23 B a year more operating profit than their year-ago
margins would give; CoreWeave's adjusted operating income covers 0.43x of its
net interest (Q3 2026) [F2]. Since WP36 (2026-12-18) the generator-set makers
are a third memo line: about $3.1 B a year above a normal margin, $1.4 B of
it on data centers (section "Generator-set makers in the rent model").

The catalog joins a rent note to every ledger row (`links` in the output).

## Memory balance 2026-2028: standard DRAM, HBM and NAND (WS24) (2026-12-13)

Why. Memory is about three quarters of the supplier-rent pool, and the first
rent run set the memory states by judgment. `supply/dram/build_dram.py`
(100,000 draws, seed 20261214) counts the market from the supply side. It reads
the HBM balance (WS3), the money inputs and output (WS4c, WS21) and gap model
v4.11. The base of the gap model does not change.

Method:

1. Standard DRAM supply: wafer capacity by maker (Samsung, SK hynix, Micron,
   CXMT, others; year-end levels and yearly adds from named fabs), less the
   wafers that HBM takes (WS3 for 2026-2027; a growth range for 2028), times
   bits per wafer.
2. Standard DRAM demand by use (servers 46% of 2026 bits, phones 25%, PCs 12%,
   other 17%): 2026 shares x growth by year.
3. Sufficiency = bits made / bits wanted - 1, chained from the 2026 shortfall.
   State by year: binds (short), tight (sold out), loose (buyers have a
   choice).
4. Contract-price paths by quarter (3Q26 = 1) from TrendForce's guides: base,
   bear (the turn comes in 4Q27) and the makers' view; one NAND path. Rent per
   bit = price x (1 - normal margin) - unit cost.
5. Memory inside one facility GW of AI (HBM, host DRAM, SSD) and its share of
   the AI IT bill.
6. The memory bill for general-purpose servers at the five US hyperscalers
   against their capex, and from it the factors of a "memory tax" case for the
   money model.

Results, P50 (P10 to P90):

| | 2026 | 2027 | 2028 |
|---|---|---|---|
| DRAM wafer capacity in use, thousand wafers a month | 1,964 | 2,182 | 2,495 |
| HBM share of the three large makers' wafers | 26.1% | 34.0% | 31.6% |
| Wafers for standard DRAM, growth | | +2.8% (+0.9% to +4.7%) | +17.6% (+8.4% to +25.4%) |
| Standard DRAM bits made, growth | | +17.2% (+12.5% to +21.8%) | +33.8% (+22.6% to +44.2%) |
| Standard DRAM bits wanted, growth | | +14.2% (+10.5% to +17.7%) | +16.4% (+11.0% to +21.8%) |
| Sufficiency of standard DRAM (negative = short) | -5.0% (-8.5% to -1.5%) | -2.5% (-8.5% to +3.7%) | +11.9% (-0.5% to +24.9%) |
| Share of runs that are short | 97% | 70% | 11% |
| NAND: bits made / bits wanted | 0.97 | 1.04 | 1.04 |
| Standard DRAM contract price, year average (3Q26 = 1) | | 1.21 (1.11-1.31) | 0.98 (0.77-1.23) |
| the same at the end of the year | | 1.21 (1.08-1.36) | 0.83 (0.60-1.14) |
| the same if the turn comes in 4Q27 (year average) | | 1.14 (1.04-1.23) | 0.80 (0.61-1.01) |
| the same on the makers' view (year average) | | 1.23 (1.14-1.34) | 1.26 (1.09-1.48) |
| NAND contract price, year average (3Q26 = 1) | | 0.97 (0.87-1.07) | 0.75 (0.56-0.98) |
| HBM price against 2026 | | 2.21 (1.70-2.40) | 2.02 (1.52-2.47) |
| Memory inside one facility GW of AI, $B | 4.68 (3.71-5.90) | 7.34 (5.89-9.02) | 5.99 (4.61-7.66) |
| Memory share of the AI IT bill | 21.7% | 30.8% | 24.4% |
| General-server memory at the five US hyperscalers, $B (share of their capex) | 151 (18.5%) | 262 (22.7%) | 240 (19.2%) |

- [E] 2027 stays short because HBM takes the new wafers: wafers for standard
  DRAM grow by 2.8%. The new fabs (SK hynix M15X and Yongin, Micron in Idaho
  and Taiwan, Samsung P5) ramp in 2H 2027 and give real output in 2028 [F:
  TrendForce, 30 July and 6 October 2026].
- [E] 2028 turns, and it is hard to stop. About 64% (50%-75%) of the 2028 wafer
  growth is installed by the end of 2027. To keep a 3% shortfall in 2028,
  demand for bits would have to grow by 34% (21%-48%); the count has 16%. With
  no capacity added in 2028, the market is still in surplus by 5% (short in 30%
  of runs).
- [I] The count supports TrendForce's base case (contract prices level off in
  2H27 and fall in 2028 [F]) against the makers' view (tight through fiscal
  2028 at Micron, through 2030 at SK hynix [F]). Shortfall for 2027: 2.5% here,
  3.6% at Gartner and 5.1% at Goldman [F2], low-to-mid teens at SemiAnalysis
  [F]. NAND turns first: surplus of 3.8% in 2027 (surplus in 81% of runs).
- [E] HBM against need. The makers plan HBM bits at 1.55x of 2026 in 2027 and
  1.88x in 2028. The chip count of the gap model needs 1.21x (1.05-1.39) and
  1.14x (0.85-1.48). Planned over needed in 2027: +28% (+11% to +49%), or 1.45
  EB, about $44 B (19-73) at 2027 prices. So either the chip count is higher
  than the model says, or buyers hold HBM stock at the end of 2027 and the 2028
  talks start from a surplus.
- [E] The memory tax. Memory is 31% of the AI IT bill in 2027 against 22% in
  2026, and general-server memory takes 23% of hyperscaler capex against 19%.
  Factors on capex for the money case: 0.892 (hyperscalers) and 0.974 (others)
  in 2027, 0.983 and 0.998 in 2028; at first order money buys 7.5% fewer GW in
  2027 and 1.1% fewer in 2028. TrendForce counts DRAM and NAND at 47% of the
  large clouds' capex in 2026 and 68% in 2027 [F]; that count includes HBM and
  all AI-cluster memory, and it is still higher than ours (about 28% and 39%),
  so the tax may be too small. TrendForce also has cloud capex +50% in 2027
  against +41% here, which is worth about +1.2 GW of US chips.

What it feeds:

- The rent model: the three memory links for 2027-2028 (block `for_rent_model`,
  copied by hand into `supply/rent/inputs/rent_inputs.json`; the rent script
  checks the copy).
- The ledger: two rows per year for 2026-2028 (`dram`, `nand`; block
  `for_ledger`). They show a price state (short or surplus), not a cap on
  chips: AI servers are served first.
- The money script: case `memory_tax_2027_2028 (WS24)` (block
  `for_money_case`).
- Three cases in the chip and gap models. They use no new random draws, so the
  base and the older cases do not change (v4.11, 70 cases):

| Case | What it does | 2027 gap P50, GW | P(chips bind) 2027 | 2028 gap P50, GW |
|---|---|---|---|---|
| base | | -3.6 | 71% | -12.2 |
| `memory_tax` | The money ceiling is lower by the memory tax (`memory_tax_factor` in `model/inputs/chip_inputs_v4.json`) | -5.0 | 79% | -12.5 |
| `substrates_20pct_short_2027` | Substrate materials are 20% short of the plan in 2027 (Unimicron's chairman, October 2026 [F]) | -5.2 | 80% | -12.2 |
| `low_2027_memory_and_substrates` | Both together | -6.0 | 84% | -12.5 |

- A 2028 liquid-cooling row (WS6 extended; `cdu_capacity_growth_2028` = 1.3,
  range 1.15-1.5 [E, assumed]): supply 51.7 GW (44.1-60.5) against a need of
  42.4 GW, ratio 1.22, short in 13% of runs. The binding map and the ledger
  carry it.

Limits. Wafer capacity by maker comes from press reports and one research note,
not from filings. In-year yield of new capacity, bits per wafer and demand
growth by use are estimates. The 2028 pace of price declines is an estimate
(TrendForce gives the direction only), and so is NAND in 2028. Cost per bit and
normal margins are from memory of company history. The base of the money model
still uses the WS4c cluster prices: the memory tax is a case, to be folded into
the base with WS14. The 17 sources are in `supply/dram/inputs/dram_inputs.json`
(`_sources`).

## Memory balance 2029-2030, fab by fab (WS25) (2026-12-18)

Why. Until 2026-12-18 the rent model set memory in 2029 and 2030 by its forward
rule, and memory is about 70% of the 2030 rent pool. The Street check (row 46,
2026-12-18) showed that Micron's share price carries a deep fall after 2028. So the 2029-2030 memory path needed a count, not a rule. Section 8
of `supply/dram/build_dram.py` extends WS24's balance by two years. It reuses
WS24's 100,000 draws for 2026-2028 and the gap model's chip count run by run,
and draws the new inputs on its own stream (seed 20261218, 2029), so no WS24
number moves. Inputs: `supply/dram/inputs/dram_2030_inputs.json` (hand-kept; 31
web sources, all search results, and two model files). Output: block
`ws25_2029_2030` in `supply/dram/out/dram_balance.json`.

How it is counted:

- Wafers by maker. End-2028 capacity from WS24, plus the fab adds of 2029 and
  2030 with their dates: SK hynix (Yongin Y1 and Y2, M15X), Samsung (P4, P5,
  the Yongin cluster), Micron (Idaho ID1 and ID2, Taiwan, Hiroshima, New York),
  CXMT and others. Plans and dates are F (press reports through TrendForce,
  Tom's Hardware and others); size and timing are E. Makers defer adds when the
  price falls [E].
- HBM. Need = the gap model's global chip power x HBM gigabytes per kW of
  chips, which rises with each GPU generation [E, from Nvidia's roadmap]. Plan
  = the makers' HBM bits, +20% to +40% a year [E; SK hynix sees the AI memory
  market grow about 30% a year to 2030, and Yole HBM bits +31% a year, F2]. Buyers take
  part of the HBM above need and use stock carried out of 2028 [E]. HBM wafers
  = bits sold / bits per wafer; HBM wafers that buyers do not take go back to
  standard DRAM.
- Standard DRAM. Bits on offer = (effective wafers - HBM wafers) x bits per
  wafer. Bits wanted at the year-before price, by segment: AI hosts (from the
  chip count), general servers, mobile, PCs, other [E; IDC, Dell'Oro and
  Kiatnakin Phatra as checks]. The price that clears comes from a price
  elasticity of demand (0.25-0.6) and the makers' discipline: they hold back
  output as the price falls (0.2-0.7 of the fall; about 0.2-0.3 in 2019 and
  0.6-0.7 in 2022-2023, F2), and they do not sell below a 20-40% operating
  margin [E]. Long-term agreements set a floor under part of the volume [F2 for
  the agreements, E for the size].
- NAND. A smaller balance of bits on offer and bits wanted with the same price
  logic [E].
- Cases on the same draws. Makers: demand grows as the makers expect, buyers
  take the whole HBM plan, no fab slips (the shortage-to-2030 view of SK Group's
  chairman). Bear: buyers take no HBM above need and use all their HBM stock in
  2029; makers keep building and cut little; prices start from WS24's bear
  path. Eight sensitivities move one input from P10 to P90 with the rest at
  P50.

Results (P50, P10-P90 in brackets):

| | 2029 | 2030 |
|---|---|---|
| Effective DRAM wafers, k a month | 2,863 (2,756-2,970) | 3,147 (3,006-3,292) |
| HBM wafers, k a month | 501 (318-700) | 593 (356-875) |
| Standard DRAM wafers, growth | +25.2% (+13.5% to +39.7%) | +7.9% (+0.8% to +14.7%) |
| Standard DRAM bits on offer at full use, growth | +38.9% | +19.7% |
| Bits wanted at the year-before price, growth | +8.2% | +14.8% |
| On offer over wanted | +46.6% (+23.8% to +72.9%) | +19.6% (+4.3% to +38.1%) |
| DRAM contract price, 3Q26 = 1: base | 0.586 (0.37-0.83) | 0.579 (0.36-0.83) |
| makers' case / bear case | 1.296 / 0.309 | 1.428 / 0.328 |
| Standard DRAM operating margin, base | 74% (56-83.5%) | 74.5% (56-84%) |
| HBM plan over need | +46.3% (-3.9% to +125%) | +60.6% (-3.2% to +173%) |
| HBM revenue, base, $B | 150 (79-257) | 174 (80-332) |
| NAND price, 3Q26 = 1 | 0.671 (0.47-0.95) | 0.628 (0.42-0.94) |

Why standard DRAM wafers jump in 2029 (P50, k a month): 2028 adds that produce
from 2029 (279), 2029 adds (84) and HBM wafers freed when buyers take only what
the chips need (108): 475 in all.

Sensitivities (2029 DRAM price at P50 with one input at P10 / P90): makers hold
back output 0.489 / 0.675; price elasticity of demand 0.502 / 0.653; chips (the
gap model's P10 / P90) 0.527 / 0.652; general-server demand 0.559 / 0.615;
bits per wafer 0.615 / 0.558; HBM gigabytes per kW 0.565 / 0.611; HBM above
need taken by buyers 0.571 / 0.601; fab adds deferred 0.581 / 0.590.

Checks against outside views and history:

- Omdia (15 December 2026): 2029 DRAM price -30%, output +27%. Ours: -39%
  (-60% to -22%); bits made +17.6% after cuts (capacity +37.8%).
- Citrini: 2030 general DRAM supply 91 EB against demand of 120 EB (short).
  Ours: 94.0 EB sold, 111.5 EB at full use; no shortfall in the base.
- SK Group's chairman: wafers short by more than 20% through 2030. That is our
  makers' case, not our base.
- Yole: 2030 HBM revenue about $98 B. Ours: $174 B ($80-332 B); our HBM
  content per chip rises faster.
- Dell'Oro: server DRAM about $10 per GB in 2026 to about $5 by 2030. Ours:
  2030 server DRAM per GB at 0.74x 2026 (0.45-1.06).
- The 2028 check: if the HBM wafers that buyers did not take in 2028 had gone
  to standard DRAM, WS24's 2028 surplus would be +22.9% (not +11.9%).
- History: the fall from the peak quarter of 2027 to the 2030 average is
  -52.5% (-70% to -36%). That is about the 2008-2009 fall (Micron's DRAM
  average selling price -52% in fiscal 2009) and less than the chained falls of
  2018-2019 (about -60%) and 2022-2023 (about -70%).

What it changes [I]:

- Rent model: the 2030 pool is $1,085 B (was $914 B under the rule); memory
  $765 B (was $594 B). 2030 by link: standard DRAM $402 B, NAND $284 B, HBM
  $59 B (medians, so they do not add to the memory median). Across the four worlds of the reconciliation the 2030 spread is
  $2,112 B, and memory is 87% of it. The rent-tab section and charts carry it.
- Micron (`supply/dram/street_check.py`, now to fiscal 2030): base EPS $151.5
  in fiscal 2029 and $151.6 in fiscal 2030; bear $84.4 and makers $409.3 in
  fiscal 2030. At $650-727 the share price is about our base value to fiscal
  2030 ($610 a share with no rent after it) plus EPS of about $28 a year from
  fiscal 2031. No edge, no position.
- Credit: no case brings the makers near a loss through fiscal 2030 (lowest
  fiscal 2030 operating margin 57.5%, bear case).
- Ledger: four new rows (standard DRAM and NAND in 2029 and 2030; all loose).

Limits. Fab adds after 2028 come from press reports of plans; dates slip, and
the DRAM share of Samsung P5 and Yongin is an estimate. HBM gigabytes per kW,
the share of HBM above need that buyers take, the elasticity and the discipline
are estimates with no history at this scale. NAND is a smaller model and its
cases stay on the rule. The bear case takes TrendForce's direction, not its
numbers, after 2028. Next (row 47 f): Samsung's and SK hynix's capex plans in
late January 2027.

## Depth check of 2027 and 2028: the audit of every input (2026-12-13)

The user asked (2026-12-13) to make sure that 2027 and 2028 are thorough.
`catalog/build_audit_2027_2028.py` reads the hand-kept
`catalog/audit_inputs_2027_2028.json` (19 inputs: what each is counted from,
the evidence, the cross-check, the gap and the next fix), the ledger, the gap
results (all 70 cases), the memory balance and the rent output. It writes
`catalog/out/audit_2027_2028.md` and `.json`. It has no random draws.

A grade says how an input was read, by stated rules. It is not a probability
that the input is right.

- A: Counted from named units (plants, fabs, sites, contracts) in primary
  documents opened in full, with an independent cross-check within 10%.
- B: Counted from named units; the key inputs come from documents opened in
  full (primary, or trade press that names its source); an independent
  cross-check within 25%.
- C: Counted or built from anchors, but key inputs rest on search-result text
  (pages not opened), or on estimated ratios, or the cross-check is more than
  25% off or absent.
- D: Assumed: a path, a share or a correlation set by judgment. No company or
  operator document states it.

Depth score: the share of the weight on "who sets US additions" (share of runs;
weighted view, base view in brackets) that rests on each grade.

| Year | A | B | C | D | Inputs by grade |
|---|---|---|---|---|---|
| 2027 | 0.0% (0.0%) | 30.1% (25.9%) | 69.9% (74.1%) | 0.0% (0.0%) | 0 A, 10 B, 9 C, 0 D |
| 2028 | 0.0% (0.0%) | 6.5% (4.8%) | 9.4% (8.8%) | 84.1% (86.4%) | 0 A, 4 B, 12 C, 3 D |

| Input | Grade 2027 | Grade 2028 | Sets US additions, 2027 / 2028 (weighted) | Move of the gap P50 in its test cases, GW: 2027; 2028 | Next fix |
|---|---|---|---|---|---|
| Grid hookups for data centers | B | B | 25% / 7% | 0.0 to +3.8; -2.3 to +5.7 | ERCOT RFI report and Texas PUC comments (14-24 Dec 2026); PJM 2027 load forecast (January 2027); EIA-861M each month |
| On-site power (turbines, engines, fuel cells): load served | C | C | 11% / 4% | -18.1 to +5.7; -37.1 to +6.9 | EIA-860M each month (the December release is due about 24 Dec 2026); maker results in late January 2027 (GE Vernova slots, Caterpillar, Bloom) |
| AI share of new data-center power | B | B | 0% / 0% | -1.3 to +3.4; -1.5 to +4.1 | LBNL and IDC updates; hyperscaler notes on non-AI capacity |
| Install lag and reused power | C | C | 0% / 0% | +1.8 to +2.8; +1.0 to +2.6 | Census imports against energized sites, each month (WS10 trackers) |
| Facility watts per chip watt (the unit conversion) | B | B | 0% / 0% | -1.4 to +9.4; -2.3 to +9.5 | Site disclosures as Vera Rubin racks energize (1H 2027) |
| Large transformers and switchgear | B | B | 0% / 0% | +0.7; +2.8 | Maker order books (Hitachi Energy, Siemens Energy, HD Hyundai Electric) in January-February 2027 |
| Electricians | C | C | 0% / 0% | +1.7; +4.1 | Contractor backlogs and wage data (EMCOR, Quanta Services) each quarter |
| Vendor build plans (what Nvidia, Google, Amazon and AMD intend to ship) | B | C | 5% / 0% | 0.0 to +2.2; 0.0 to +8.9 | Nvidia Q4 FY2027 results (late February 2027); TSMC CoWoS plans in January 2027 |
| CoWoS packaging | B | C | 0% / 0% | no case; no case | TSMC January 2027 results |
| HBM | B | C | 0% / 0% | no case; no case | SK hynix and Samsung Q4 2026 results (late January 2027) |
| ABF substrates and T-glass | C | C | 16% / 2% | -1.6 to +3.1; 0.0 to +9.9 | Ibiden, Unimicron and Nittobo results (late January to early February 2027); equipment lead times (now up to 30 months) |
| TSMC N3 and N2 logic wafers | C | C | 11% / 3% | +1.7 to +5.8; +8.4 to +17.6 | TSMC Q4 2026 results and 2027 capex guide (mid-January 2027); access to investor.tsmc.com |
| Money (what buyers can pay for) | C | D | 33% / 84% | -2.4 to +5.8; -0.3 to +17.6 | Capex guides, 28 January to 4 February 2027 (WS14); Oracle's 10-Q for November 2026 (lease commitments); Nvidia in late February 2027 |
| Optical modules and lasers | C | C | 0% / 0% | no case; no case | Innolight, Coherent and Lumentum results |
| Rack assembly | C | C | 0% / 0% | no case; no case | ODM monthly sales (10th of each month); Nvidia's ramp comments |
| Liquid cooling | C | D | 0% / 0% | no case; no case | Vertiv and Schneider capacity statements (January-February 2027) |
| US share of new AI chips | B | C | 0% / 0% | -1.1 to 0.0; -2.5 to 0.0 | Epoch's H2 2026 import file; 10-K country tables (February 2027); BIS rules |
| Standard DRAM market (price, not a cap on chips) | B | C | 0% / 0% | -1.4; -0.3 | Contract prices each quarter (TrendForce); maker capex guides in late January 2027; Micron on about 17 December 2026 |
| NAND market (price, not a cap on chips) | B | D | 0% / 0% | no case; no case | Contract prices each quarter; Kioxia and SanDisk results (late January to February 2027) |

- [I] The direction of the call is robust. Chips set the US additions with a
  probability above 50% in 64 of 70 cases for 2027 and in 69 of 70 for 2028.
- [I] The 2027 level is not robust. Over the cases the gap P50 runs from -21.7
  to +5.8 GW (base -3.6); 56 cases are within 2 GW of the base, and in 6 cases
  power is the limit at the P50 (`epoch_flat`, `epoch_site`,
  `gerstner_like_build`, `onsite_tracker_pace`, `power_at_gov_pace`,
  `supply_delivers`). For 2028 the range is -49.3 to +5.4 GW (base -12.2), and
  power is the limit only in `supply_delivers`.
- [I] 2028 rests on money: it sets the level in 84% of runs, and no buyer has
  guided 2028 capex, so the input is assumed (grade D).
- [E] Narrow-range flag (a C or D input whose P10-P90 range is narrow claims
  more than its evidence gives): logic in 2027; cowos, money, cooling,
  us_share, dram, nand in 2028.
- Fixed for 2027-2028 (each with its label): HBM 2027: volume and price final
  at SK hynix; blended price +121%, bits +50-60% [F]; memory long-term
  agreements: more than 50% of SK hynix's planned 2027 and 2028 capacity (14
  customers); Kioxia on track for 50% cover in 2028; some agreements carry
  price ceilings or floors [F]; new memory fabs: SK hynix Yongin first
  cleanroom February 2027, M15X 40k to 80k wafers a month in 2027; Micron Idaho
  and Tongluo around mid-2027, then a gap to 2H 2028; Samsung P5 tools from 2Q
  2027 [F]; substrates: Nittobo 3x T-glass capacity by the year to March 2029;
  Ibiden 2.5x AI-server substrate area by fiscal 2028; Samsung
  Electro-Mechanics Sejong line in September 2028; tool lead times up to 30
  months [F]; Broadcom: fiscal 2027 AI revenue guide raised to $125B [F2];
  Nvidia: Q4 FY2027 revenue guide $130B, gross margin 71-72% [F2]; on-site
  power: GE Vernova backlog plus slot reservations 122 GW, at least 150 GW by
  end-2027 [F2]; grid: large-load schedules by zone and utility for 2027 and
  2028 (PJM Table B-9b; ERCOT Batch Zero; MISO; SPP) [F].
- Not fixed [E]: 2027 capex in dollars (guides come 28 January to 4 February
  2027); 2028 capex (no guide); 2028 HBM volume and price (talks in 2H 2027);
  2028 memory contract prices (TrendForce base case: down from 1Q 2028; makers:
  tight); the 2027-2028 switch-on pace of on-site plants; TSMC N3 and N2
  capacity for 2028.

Run it after the catalog and the rent script, because it reads both. It stops
with exit code 1 if a check fails.

```bash
python3 -I catalog/build_audit_2027_2028.py
```

## Named sites against the model: the site ledger (2026-12-14)

`sites/site_ledger.py` answers one question. How much of the model's "power
switched on" has a named site behind it? For 2027 the answer is 49% (47%
before the tracker download of 2026-12-15).

The model does not build 2027 from sites. Grid hookups (20.3 GW) are seven
regional ranges that we set from utility and grid-operator data [E]. On-site
load (8.5 GW) comes from equipment deliveries by maker [E]. The ledger is a
check on both lines. It joins four lists and counts each site one time:

1. Epoch AI's tracker of 79 US campuses (download of 2026-12-15).
2. Five phases from the lab-chain ledger (WS18). The company dates these
   phases earlier than the tracker, or the tracker does not list the site.
3. Ten on-site power projects from WS7 at sites that the tracker does not date.
4. Two sites from other public sources (`sites/inputs/extra_sites.json`).

| | 2026 | 2027 | 2028 |
|---|---|---|---|
| Model: power switched on, GW, P50 (P10 to P90) | 14.7 (11.6 to 18.8) | 28.8 (21.9 to 37.4) | 39.8 (29.6 to 52.4) |
| Tracked sites on the tracker's dates, GW | 11.4 | 9.5 | 13.6 |
| Share of the model's P50 | 78% | 33% | 34% |
| Named sites from other public sources, GW | 0.1 | 0.5 | -0.3 |
| All named sites, GW | 11.5 | 14.1 | 16.4 |
| Share of the model's P50 | 78% | 49% | 41% |
| No named site, GW | 3.2 | 14.7 | 23.4 |

What the numbers show:

- Grid line in 2027: named sites cover 6.7 GW of 20.3 GW (33%). Cover by
  region: MISO 122%, NY/NE 98%, PJM 21%, SPP 18%, WECC 17%, ERCOT 15%, SERC 10%.
- On-site line in 2027: named sites cover 6.0 GW of 8.5 GW (70%). In
  the equipment view, 58% of the nameplate is at one named site, 30% names
  a maker or a buyer, and 11% is a long tail with no names.
- 2026 is the control year. Meter data support the model's 2026 number, and
  the tracker shows 78% of it. For 2027 the tracker shows 33%. Tracker
  steps by half-year: 5.9 and 5.5 GW in 2026, 3.9 and 5.5 GW in 2027.
- Thus the model needs 14.7 GW in 2027 from capacity that no public site
  list dates: later phases at tracked campuses, cloud and colocation sites
  outside the tracker, and on-site plants with no named site [I]. Utility
  data and equipment orders support this part. Site data do not.
- Break-even [I]: chips are the limit in 2027 (P50) only if power switched on
  is more than about 25 GW. The base case has 28.8 GW. If only the
  named sites deliver, power is the limit in 2027.
- Tracker dates slip. The lab-chain model expects 4.2 GW from 6.1 GW of
  planned 2027 capacity at its 20 campuses.

Changes in the tracker [Fs]. The download of 2026-12-14 moved Microsoft
Fairwater Wisconsin: Building 2 (443 MW) moved from 2027 to September 2028,
and the end-2028 value fell from 2,715 MW to 885 MW. Epoch gives the power
supply as the probable cause: the gas plants for this load start in phases
from 2027 to the middle of 2028. The download of 2026-12-15 raised Meta
Prometheus (Ohio) to 1,083 MW at the end of 2026 (before 878 MW) and to
1,848 MW at the end of 2027 (before 1,128 MW). The site tables in
`sites/out/`, the regional ledger, the lab-chain model and the credit model
now use the download of 2026-12-15 (WORKPLAN row 28; the log section below
has the entry). The table and the bullets above show the new values.

Limits. The supply class of each site (grid, on-site, both) is our estimate
[E]; four sites have both supplies. A tracker step is the full design power
of a building on its first day, and metered load increases more slowly. This
is why named sites are more than the model's number in some regions in 2026.
The named-site total uses planned dates, not dates after slips.

Outputs: `sites/out/site_ledger.tsv` (one row for each site or project),
`sites/out/site_ledger.json` (roll-ups) and `report/site_ledger_2027.html`
(the page for the reader). The next section grades the part that has no
named site by its documents.

## Evidence for the 2027 power number: permits and utility documents (2026-12-14)

The user asked for more data on the part of the 2027 number that has no named
site: air permits for on-site power, and utility hookup data from sources
other than Epoch. `sites/site_ledger.py` now reads three evidence files and
grades the 28.8 GW by quality of evidence.

- `sites/inputs/onsite_permits.json`: air permits and siting approvals for 20
  on-site plants (18 on 2026-12-14; two Ohio plants were added on 2026-12-15), a permit class (P1 to P6) for each of the 25 rows of the WS7
  project list, and three trackers of on-site power.
- `sites/inputs/utility_evidence.json`: documents of utilities and grid
  operators by region (nine PJM utility filings of 2026-09-29, ERCOT's audit
  and survey of 2026-12-10, Georgia Power, Duke, APS, Evergy), and checks
  against S&P 451 Research, JLL and Sightline.
- `sites/inputs/extra_sites.json`: named sites from sources other than Epoch.

The grades [E]. Grade 1: a named site with a 2027 date; an on-site plant also
has an issued permit and a known tenant. Grade 2: a document of a utility or
a grid operator gives firm load with a 2027 date and no site names; or the
owner of an on-site plant dates it to 2027 under a customer contract. Grade 3:
a document with no 2027 date, or a permit that is not final. Grade 4: no
document.

| Grade | Grid, GW | On-site load, GW | Total, GW | Share |
|---|---|---|---|---|
| 1. Site and date | 6.0 | 1.6 | 7.6 | 27% |
| 2. Firm contract and date | 8.6 | 0.4 | 9.0 | 31% |
| 3. Document with no 2027 date, or permit not final | 5.5 | 2.7 | 8.2 | 28% |
| 4. No document | 0.2 | 3.8 | 4.1 | 14% |
| Model, P50 | 20.3 | 8.5 | 28.8 | 100% |

What the evidence shows:

- Grid line. Nine PJM utilities filed 6.4 to 7.6 GW of summer-peak increase
  for 2027 and 8.2 GW for 2028 [F]; the model uses 4.3 and 5.8 GW. With the
  model's own conversion the filings are 9.7 to 10.5 GW of connected capacity
  in calendar 2027, and the model has 6.7 GW (64% to 69%). ERCOT inspected 26
  loads (9,660 MW) that are ready and projected 23 loads (8,833 MW) to
  energize in the first half of 2027 [F]; the model has 3.8 GW (39% to 43%).
  SERC, WECC and SPP have signed load or load under construction with no year
  (5.5 GW of the model's number).
- On-site line. The project list has 13.15 GW of nameplate in 2027. 19% has
  an issued permit, a known tenant and a 2027 date (Frontier 2,582 MW, xAI
  Southaven 1,200 MW, El Paso 366 MW). 5% has an owner's date (Williams). 8%
  has a permit and no tenant (Fermi, GW Ranch). 24% waits for a permit
  (Jupiter, Abilene, Goodnight, Joule, Monarch, Anthropic). 43% has no permit
  record. 2% is dated to 2028 by its owner (Kilby). The model's 12 GW of
  nameplate is above Cleanview's high case (8.1 GW of starts in 2027).
- Other named sites add 0.5 GW in 2027 (Galaxy Helios Phase II, Applied
  Digital Polaris Forge 2). Public sources add few sites.
- Independent totals. S&P 451 Research has 20 GW of IT load in 2027 for the US
  and Canada (24 to 26 GW of facility power). The model is 11% to 20% higher.
  S&P's number grows 2.5 times from 2026, and the model's grows 2.0 times.
- Break-even [I]. The 2027 call needs more than about 25.1 GW. With the grid at
  its median, on-site plants must supply 6.7 GW of nameplate. Plants with a
  permit, a tenant and a date cover 4.0 to 4.8 GW, and owner-dated plants add
  1.2 GW (1.0 GW before EdgeConneX's 216 MW plant in New Albany, Ohio was
  added on 2026-12-15). Thus 0.7 to 1.5 GW more must come from the 8.0 GW
  that waits for a permit, or from fleets (before 0.9 to 1.7 GW).
- Texas is at least 6.7 GW of the 28.8 GW (23%). ERCOT paused approvals to
  energize on 2026-08-03. The governor-elect promised a stop on new
  data-center permits and takes office on 2027-01-19.

Reading [I]. The documents support the grid line. The on-site line has
support between 4.2 GW of load (the trackers' pace; case
`onsite_tracker_pace`) and 8.5 GW (the model). Thus the evidence supports
24.3 to 28.8 GW for 2027, and the model's median is at the top of this range.
The gap model is not changed.

Limits. The grades are our classes [E]. Utility documents do not name sites.
Permit facts come from agency notices and reports [F2]; one permit document
was read in full (Abilene, TCEQ 182126: 39 turbines, about 1,330 MW, emissions
calculated at 8,760 hours a year). A full site list with dates needs a
commercial database (datacenterHawk, DC Byte, Aterio, Cleanview or S&P 451).
The numbers are in `sites/out/site_ledger.json` under `evidence_2027`.

## Test against outside reports: the reconciliation (2026-12-17)

The user asked: "Work harder and reconcile with reports so that I have
confidence in your conclusions". `recon/` puts published outside numbers on
the basis of the model (new US facility GW for each year at design peak) and
scores the model against them.

- `recon/inputs/outside_reports.json` (hand-kept): 41 sources, 54 figures,
  28 evidence items, 20 tests, 8 back-test rows and 5 revision paths. Each
  figure has its publisher, date, label, a quality grade (A to C), the value
  as published and the conversion to our basis. We read 12 sources in the
  original [F]. The other 29 came through press reports and search summaries
  [F, secondary]. Outside figures are as of 2026-12-16.
- `recon/build_recon.py`: no random draws of its own. It reads the gap results
  (base and cases), the chip inputs and the money model. It writes
  `recon/out/recon.json` and `recon/out/scorecard.md`.
- The gap model gained six cases for this test. The base did not change
  (76 cases now). `recon_money_x1_1`, `_x1_2` and `_x1_3` multiply the money
  ceilings of 2027 and 2028 by 1.1, 1.2 and 1.3. `recon_power_25gw_pace` and
  `recon_power_17gw_pace` set the power switched on in 2027-2030 to about 25 GW
  and 17 GW a year. `recon_power_ms_supply` is Morgan Stanley's supply for
  2026-2028. Two new blocks in `model/results/gap_results_v4.json`:
  `recon_sums` (multi-year sums by draw) and `recon_grid` (5 power paths x
  4 chip cases on the same draws, and a sweep of the power path).

**Result: the chip side and the 2026 call hold. The power path from 2028 does
not hold as a point value.**

| Test | Ours, P50 (P10-P90) | Outside range | Outside median | Ours against it | Conviction after |
|---|---|---|---|---|---|
| Power switched on, 2026, GW | 14.7 (11.6-18.8) | 9.5-18.2 | 12.6 | +17% | High |
| Power switched on, 2027, GW | 28.8 (21.9-37.4) | 10.0-43.2 | 21.3 | +35% | Medium |
| Power switched on, 2028, GW | 39.8 (29.6-52.4) | 15.1-74.6 | 23.3 | +71% | Low |
| Power switched on, 2026-2030, GW | 173 (139-214) | 71-276 | 94.5 | +83% | Low |
| Grid hookups, 2026-2030, GW | 116 (88-152) | 76.5-119 | 91.2 | +28% | Medium |
| On-site nameplate, 2026-2030, GW | 82.6 (59-111) | 14-75 | 19.7 | +319% | Low |
| Global chips, 2026, GW | 29.7 (27.5-32.2) | 20.0-29.0 | 28.6 | +4% | High |
| Global chips, 2027, GW | 41.1 (36.3-46.2) | 35.0-43.6 | 39.8 | +3% | Medium |
| Global chips, 2028, GW | 45.9 (37.3-55.2) | 45.6-63.5 | 55.9 | -18% | Medium |
| Capex of the four large buyers, 2027, $B | 1,055 (910-1,225) | 1,100-1,200 | 1,150 | -8% | Medium to low |
| Nvidia data-center revenue that buyers fund, 2027, $B | 576 (491-675) | 656-707 | 684 | -16% | Medium to low |

The other nine tests are in `recon/out/scorecard.md`. Only SemiAnalysis is
above our power path. On-site power is 56% of our gap to the outside median
for 2026-2030 (grid 32%, the rest 12%). Our 2028 chip ceiling from the
factories (59.6 GW) is within 2-7% of Nomura, Bernstein and SemiAnalysis
before its cut (60.6-63.5 GW): the supply-chain count is confirmed. Our
45.9 GW is what the buyers can pay for, and that money count is the open
question.

**The calls under four sets of weights** [E]. The model was run in 20 worlds
(5 power paths x 4 chip cases). The reconciled weights are our judgment:
power 35% our path, 25% the government pace, 25% about 25 GW a year, 10% about
17 GW a year, 5% a SemiAnalysis-like path; chips 45% our count, 25% money
x 1.3, 20% all that the factories can make, 10% the low case.

| | Inside view (before) | Reconciled | Outside view (stress test) | Equal weights |
|---|---|---|---|---|
| Chips are the limit, 2027 | 64.5% | 46% | 31% | 48% |
| Chips are the limit, 2028 | 90% | 57% | 35% | 54% |
| Chips are the limit, 2030 | 81% | 55% | 38% | 54% |
| More than 20 GW of power without chips, end-2028 | 24% | 16% | 13% | 27% |
| More than 20 GW of chips without power, end-2028 | 3% | 24% | 42% | 30% |
| More than 20 GW of power without chips, end-2030 | 64% | 36.5% | 22% | 40% |
| More than 20 GW of chips without power, end-2030 | 6% | 33.5% | 55% | 38% |
| US AI capacity that starts in 2026-2030, GW (mean) | 142 | 136.5 | 128 | 133 |

Chips are the limit in most runs in 9 of the 20 worlds for 2027 and in 11 of
20 for 2028. With a positive link between money and power (correlation 0.3 to
0.7) the reconciled 2028 figure stays at 57%.

**Four worlds** (reconciled weights): money caps chips and power arrives 36%
(chips are the limit in 2028 in 90% of runs); money is ample and power arrives
29% (67%); money caps chips and power is slow 19% (22%); money is ample and
power is slow 16% (5%).

**What flips the call.** The odds are even when the power switched on is
25.9-27.3 GW in 2027 and 27.9-36.1 GW in 2028 (low end: money caps chips; high
end: buyers take all that the factories can make). Our path is 28.8 and
39.8 GW. The outside median is 21.3 and 23.3 GW. Projects under construction
(JLL 66 GW in North America at mid-2026; Wood Mackenzie 80 GW in the US at
Q3 2026) support 25-35 GW a year in 2027-2028. Our path needs 76 GW from
mid-2026 to the end of 2028: 115% of JLL's count and 95% of Wood Mackenzie's.

**Back-test, 2025 and 2026.** 2025 power added: 12.4 GW against S&P's
+12.9 GW (4% lower; about 11% lower on a grid-only basis). 2026 Nvidia
data-center revenue from our chip count: $359B against about $370B (3% lower).
2026 on-site power: 3.75 GW against 2.9-3.9 GW. Metered commercial load
(EIA-861M, +7.0 GW of average load in the year to September 2026) against our
grid hookups of 11.8 GW a year: the two agree at a use factor of 59%; we are
16% lower at LBNL's 50% and 18% higher at 70%. Caution: Census construction
spending (+50%) supports about 22 GW in 2027, not 28.8 GW; this is a weak test
because Census counts structures only.

**What changed in the conclusions.**

- 2026: power is the limit. Conviction high (was medium-high).
- 2027: near balance, 46% (the model alone: 64.5%). Conviction low for the
  direction. Plan on about 26 GW of power; defend 24.3-28.8 GW.
- 2028: near balance with a tilt to chips and money, 57% (the model alone:
  90%). Conviction medium-low. Our P10 (29.6 GW) is a better planning number
  for power than our P50.
- 2029-2030: the risk has two sides (36.5% power without chips, 33.5% chips
  without power, 30% neither, at the end of 2030).
- Scenario weights: base 33% (was 50%), slower build 35% (was 25%), chip money
  returns 27% (was 15%), overbuild 5% (was 10%).
- The volume is robust: 128-142 GW of US AI capacity starts in 2026-2030 under
  every set of weights.

**Signposts that select a world.** (1) 2027 capex guides of Alphabet, Amazon,
Meta and Microsoft (28 January to 4 February 2027): $1,055B or less says that
money caps chips; more than $1,225B says that money is ample. (2) Power
delivered in 2027 (JLL, Wood Mackenzie and CBRE counts, February-March 2027
and then each quarter): 26 GW or more supports our path; 23 GW or less
supports the outside median. (3) On-site power in operation or under
construction at the end of 2027: about 38 GW or more supports our on-site
line; less than about 30 GW does not (20.7 GW in October 2026, Cleanview).

**Limits.** We could not read the primary notes of the sell-side and of most
industry researchers; their numbers are [F, secondary]. Goldman Sachs's unit
(IT load or facility power) and Morgan Stanley's conversion from chips to US
power are not in the summaries. The weights are judgment; equal weights give
54% for 2028. The credit, rent and lab-chain models were not re-run on the
reconciled weights: WORKPLAN row 31 (done on 2026-12-18; see the next
section).

Where it is shown: the doc tab "Reconciliation with outside reports" (12
sections, 5 charts), the main tab (bottom line, call table, scenario weights,
conviction, credit view, signposts, and the sixteenth "What changed" section),
and the summary report (the call, the test section, sections 1, 2, 6, 7, 8
and 9). Run `recon/build_recon.py` after each gap-model run, and then the
summary report.

## Credit, rent and lab chains by world (WORKPLAN row 31 (a), 2026-12-18)

The test against outside reports (previous section) changed the weights of
the gap model's 20 worlds. This step carries those weights through the three
models that come after the gap model: credit (who carries idle capacity),
rent (who earns the scarcity rent) and the lab chains (which campuses stand
empty). The base results of the three models did not change, except for one
new credit rule (below). Each output has a new block: `views` in
`supply/credit/out/credit_balance.json` and `supply/chains/out/chains_balance.json`,
`worlds` in `supply/rent/out/rent_balance.json`.

**How** [E].

- The gap model now saves the cumulative gap of each world (`cum_gap` in the
  `recon_grid` cells; nothing else in the results changed). The credit and
  chain scripts rebuild each draw's cumulative gap from the cell's P10, P50
  and P90 with the two-piece rule that they already use for the base. Each
  draw takes one cell with the cell's weight. Check: the inside view (our
  power path 70%, the government pace 30%, our chips) gives back the base
  exactly in both scripts.
- Credit, one new input (`chip_deferral` in `supply/credit/inputs/credit_inputs.json`):
  when chips wait for power, buyers take only part of the next year's chips
  (50-90% in 2028, 25-65% in 2029, 15-45% in 2030); the rest are orders
  deferred. This is the mirror of the rule for idle power. It changes the base
  from 2028: the mean economic cost of idle chips goes from $29.2B to $28.7B
  in 2028, $19.8B to $18.0B in 2029 and $19.5B to $14.4B in 2030 (a year).
- Rent: each world's chip and power paths are the weighted P50s of its cells,
  with chips less the orders deferred (credit views). Status rule: where power
  is slow, the power links are one step tighter from 2028 and the chip links
  one step looser; where money is ample, the chip links are one step tighter
  from 2028; 2027 stays as in the base. Memory: the makers' case (shortage to
  2030) where money is ample and power arrives; TrendForce's bear case (the
  turn in 4Q27) where money caps chips and power is slow. Like the base rule,
  this is a scenario tool, not a forecast.
- Lab chains: chips, sites, slips and fills do not change. Only the model's
  idle power (the cap in step 5) and the split of the pipeline move.

**Credit: the risk changes place by world.** Mean expected economic cost,
$B a year, idle chips | idle power:

| World or view (weight) | 2028 | 2029 | 2030 |
|---|---|---|---|
| Money caps chips, power arrives (36%) | 26.6 \| 15.4 | 17.1 \| 39.8 | 13.9 \| 54.9 |
| Money is ample, power arrives (29%) | 42.2 \| 10.7 | 42.6 \| 25.2 | 43.4 \| 34.3 |
| Money caps chips, power is slow (19%) | 101.4 \| 0.9 | 127.5 \| 2.1 | 143.9 \| 3.4 |
| Money is ample, power is slow (16%) | 131.0 \| 0.4 | 186.3 \| 0.5 | 223.0 \| 0.8 |
| Reconciled weights | 62.1 \| 8.9 | 72.6 \| 22.1 | 80.7 \| 30.4 |
| Inside view (before the test) | 28.7 \| 10.8 | 18.0 \| 30.3 | 14.4 \| 42.9 |

- With the reconciled weights the expected cost of idle capacity is $71B in
  2028 (inside view $40B), $95B in 2029 ($48B) and $111B in 2030 ($57B).
  Idle chips cost about seven times idle power in 2028 (inside view: about
  2.7 times).
- Who holds the idle chips (reconciled, 2028, mean $B): the four large
  buyers 26.0, neoclouds 18.3, labs 10.4, Oracle 5.8, others 1.7.
- Idle chips held at the end of 2028, P50 (P90): reconciled 3.9 GW
  (28.4 GW; $96B and $697B of IT); money caps chips and power is slow
  16.5 GW ($404B); money is ample and power is slow 23.5 GW ($576B).
- Orders deferred (reconciled, mean): $30B (1.2 GW) in 2028, $60B (2.5 GW) in
  2029, $98B (4.0 GW) in 2030. Where power is slow: $50-97B in 2028 and
  $157-276B in 2030. This is a risk for the suppliers' order books as well as
  for the buyers.
- Idle power is worst where money caps chips and power arrives (our base):
  cash charges $10B in 2028 and $26B in 2030 (mean, base allocation), and
  Oracle's charges are above 10% of its 2028 operating cash flow in 12% of
  runs in 2028 and 34% in 2030 (reconciled: 7% and 18%).
- [I] The two risks almost exclude each other: where power is slow, idle power
  is near zero; where power arrives, idle chips cost three to ten times less.
  A book that lends to both chip holders and landlords is hedged against the
  world, not against the cycle.

**Rent: the chip side keeps the pool in every world; memory makes the swing.**
Pool P50, $B: 2027 / 2028 / 2030 (2028 by side: chips | power):

| World | Pool | 2028 by side |
|---|---|---|
| Money caps chips, power arrives | 1,186 / 1,190 / 912 | 1,113 \| 76 |
| Money is ample, power arrives | 1,237 / 1,660 / 2,225 | 1,583 \| 76 |
| Money caps chips, power is slow | 1,125 / 956 / 703 | 894 \| 62 |
| Money is ample, power is slow | 1,192 / 1,211 / 921.5 | 1,149 \| 62 |
| Reconciled (each draw takes one world) | 1,191 / 1,247 / 1,039 | |
| Base | 1,189 / 1,190 / 914 | |

- Memory sets the swing: $449B in 2030 where money caps chips and power is
  slow, $1,693B where money is ample and power arrives.
- Rent that holds in all four worlds (2028 P50 range, $B): Nvidia 129-193,
  TSMC 35.5-54, custom chips 44-76.5, turbines 8.8 (order books are locked),
  generation owners 12.8 (capacity-market rule), transformers 5.9-6.4.
- Where power is slow, rent moves to transformers (2030: $9.4B against $6.2B)
  and electricians and contractors (2030: $17.5B against $12.4B). Shells earn
  less in total (2030: $18B against $27B) because fewer GW are delivered,
  although each GW earns more.

**Lab chains: the split by holder does not change; the size does.** In every
world the four large buyers hold 46-48% of the idle power at the end of 2028,
neoclouds 21%, Oracle 15-16%, others 16% and the labs less than 1%. The
model's idle power at the end of 2028 (mean) is 16.3 GW where money caps chips
and power arrives, 10.8 GW where money is ample and power arrives, and
0.2-0.9 GW where power is slow (reconciled 9.2 GW; inside view 11.9 GW).
Oracle's run-rate charges at the end of 2028 are above 10% of its 2028
operating cash flow in 18% of runs where money caps chips and power arrives,
10% with the reconciled weights (inside view 13.5%) and less than 1% where
power is slow.

Run order: the gap model, the credit script, the chain script, the catalog,
the rent script (it reads the credit views), the catalog again, then the
reconciliation and the summary report. `recon/build_recon.py` gives the same
output as before (checked).

## Refinements of 2026-12-18: money against the chip makers, on-site evidence, power per chip and the decision page

The user asked: "Use up all my model usage in refining and making this
better". This pass worked on the weakest points that the test against outside
reports found (the two sections above), in six work packages (WP1 to WP6).

**Result: the base case of the gap model did not change (v4.11, 76 cases).
The 2026 call holds, and 2027 and 2028 stay near balance (chips are the limit
in 46% and 57% of cases after the test). What changed: the disagreement with
the Street on money is now specific to Nvidia in 2027, the on-site path for
2026-2028 is inside the outside range, and the credit and rent views come in
four worlds, not one path.**

**WP1. Money against the chip makers' own outlooks** [E]. Block `vendor_lens`
in `supply/money/out/money_balance.json`; inputs `vendor_outlooks` in
`supply/money/inputs/money_inputs.json`. Each vendor's outlook for its AI
revenue, put on a calendar-year basis, against the spend that buyers fund in
the model. The block has its own random generator, so no WS4c or WS21 result
changes.

| | 2027 | 2028 |
|---|---|---|
| Nvidia data-center revenue, calendar year, $B: its own outlook (2027), Street compilations (2028) | 671 (656-689) | 838 (700-878) |
| Nvidia revenue that the buyers fund in the model, $B | 576 (491-675) | 601 (483-732) |
| Chance that the outlook needs more money than the buyers fund | 89% | 95% |
| Capex beat on every buyer that funds the outlook | 17% | 35% |
| Chance that the chips this money buys pass the factories' ceiling | 80% | 24% |
| Broadcom: XPU share of the custom-chip spend of the buyers it serves (plausible 45-70%) | 59% | 80% |
| AMD: AI-GPU share of the AMD-cluster spend (plausible 55-80%) | 70% | - |

- 2027: the outlooks of Broadcom and AMD fit the money that the buyers fund.
  Nvidia's needs capex x 1.17. If it is met, the chips are 47 GW at our
  prices, above the factories' ceiling (43.8 GW, P50) in 80% of draws: the
  extra money buys price (rent to the chip makers), not more GW.
- 2028: the Street's Nvidia numbers and Broadcom's projection (about $230B of
  AI revenue in fiscal 2028 [F, secondary]) need capex x 1.35. Capex beat the
  year-ahead consensus by 25-39% in 2024-2026, so the 2027 beat is plausible;
  the 2028 beat needs the top of that history, and no published capex
  forecast for 2028 shows it (+9% to +17%; SemiAnalysis's accelerator capex
  +21%).
- Reconciliation: the Nvidia figures are now on a calendar basis (we are
  9-16% lower for 2027, was 12-19% on the fiscal basis); new test
  `nvidia_2028` (28-32% below the Street's compilations, 14% below FactSet:
  the largest gap in the money tests); new evidence group `money_camps`;
  scorecard section 11. The weights did not change.

**WP2. On-site power: forecasts apart from floors and ceilings** [E].

- Each outside figure has a kind: forecast, actual, floor, ceiling, plan or
  history. Only forecasts and actual counts make the outside median. Floors
  (plants in operation or under construction) and ceilings (equipment
  reserved, supply limits) are bounds, shown apart. Plans and history are
  shown only.
- New outside figures: forecasts of Enverus (28-32 GW in 2026-2030),
  Jefferies (about 25 GW), Rystad (about 27 GW, from gas burn), SemiAnalysis
  (towards 40 GW or more by 2028) and Open Factory (about 15 GW running at the
  end of 2028); counts of Cleanview (19-21 GW operating or under
  construction, gas only) and GridGlasses (36-38 GW, wider). The database now
  has 64 figures from 56 sources (12 read in the original [F], 44 through
  press reports and search summaries [F, secondary]) and 22 tests, as of
  2026-12-18.
- New test `onsite_2026_2028`: ours 36.6 GW (23.2-53.4) against outside
  forecasts of 13-62 GW on our basis (median 31.5 GW): 16% above the median,
  inside the range. Conviction low to medium-low. The five-year test stays
  contested: ours 82.6 GW against forecasts of 14-32 GW, and the equipment
  reserved (75 GW, SemiAnalysis) is below our five-year total. The gap is in
  2029-2030 (46 GW from maker capacity and US shares, with fewer named
  projects). Conviction low.
- Turbines: Frontier (Shackelford, Texas) moves 0.3 GW of its 2027 mode to
  2028 (2027: 1.1 GW, was 1.4; 2028: 0.6 GW, was 0.3) on the dated permit and
  first-building evidence. Only the `onsite_ws7` case of the gap model moves;
  the base on-site inputs are kept.

**WP3. Power per chip: two GB300-era site pairs** [E]
(`supply/facility_power/`). Nscale Loughton (plan, IT basis): the model is
1.3% lower. xAI Colossus 2 (facility basis): the model is 0.4% lower (2% at
the site's PUE). No input change: GB300 fits. Vera Rubin still has no site
pair (WORKPLAN row 30, decided with row 26).

**WP4. Grid releases.** The outcome of the Texas PUC open meeting of
2026-12-17 and Oracle's 10-Q for 30 November 2026 were not found in the
searches of 2026-12-18. Both stay open (WORKPLAN row 25, items (b) and (a2)).
PJM's review of the utility load requests (row 29 (a)) is due from
2026-12-18 22:00 UTC.

**WP5. Credit, rent and lab chains by world**: the section above. The model
run after WP2 moved only the `onsite_ws7` case; the credit, chain, rent and
reconciliation outputs did not change.

**WP6. Where it is shown.**

- Main tab of the doc: a decision page for the investment committee at the
  top (the call, the four worlds, what to do by position, where we differ
  from the Street, the signposts that select a world) and the seventeenth
  "What changed" section.
- Other tabs: "Reconciliation with outside reports" (vendor lens, kinds, the
  on-site test), "Bottlenecks and rent" (rent in the four worlds, with a
  chart), "Supply chain, bottom-up" (credit by world, Frontier, the site
  checks) and "Database and model map" (as of 2026-12-18).
- Summary report: a decision page before the call; "Rent in the four worlds"
  in section 4; credit by world in section 6, whose lead now says who pays in
  each world; the Nvidia catalyst row on a calendar basis ($671B against the
  $576B that buyers fund); the keys `views`, `worlds` and `vendor_lens` in
  section 10.
- Catalog: `catalog/build_catalog.py` counted a JSON key named "rows" as
  lines of a CSV file, so the permit list showed 705 rows; it has 25. Fixed.
  The catalog is as of 2026-12-18 (34 assets, 162 files, 49 ledger rows, no
  problems).

## Dated releases checked against the model: the log (from 2026-12-14)

WORKPLAN row 25 lists the dated releases. Each scheduled run adds one entry
here. An entry says what the release gave, where that sits in the model's
range, and what was changed.

### Oracle, fiscal Q2 2027 (reported 2026-12-14; checked 2026-12-15)

Result: no change to the gap model (v4.11). The numbers are inside the ranges
of `supply/money/inputs/money_inputs.json` (source note `orcl_q2fy27`). All
Oracle numbers are [F, secondary]: the text of the release and the call from
search results. This session cannot open Oracle's site or the SEC filings.

- Capex: $30.8B in the quarter to 30 November and $59.3B in the first half of
  fiscal 2027. Oracle kept the full-year guide at $90-95B gross (about $70B
  net), so the second half is about $31-36B [E]. Calendar 2026 is about $94B
  [E: FY26 $55.7B less about $20.5B in its first half, plus $59.3B], against
  75 / 85 / 95 in the model: inside the range, at its top. The model's 2026
  chips come from shipments, so this moves nothing.
- 2027 and 2028 [I]: the guided second-half pace is $61-71B a year. The
  model's medians are $100B (ranges 70-130 and 50-150). Oracle's own capex is
  probably 10% to 20% below the medians. Oracle pays for 2.48 GW of the
  43.3 GW that buyers can pay for in 2027 and 2.35 GW of 46.3 GW in 2028, so
  the effect is 0.4 to 0.5 GW, about 1% of the money ceiling. Not changed
  here; WORKPLAN row 14 re-builds money by buyer after the capex guides.
- Funding: free cash flow -$24.4B in the quarter; about -$5B guided for the
  second half; positive from the second half of fiscal 2028; at least $30B
  in fiscal 2029. Customers and vendors pay for about $110B of outlays: $40B
  of customer prepayments, $45B of customer-provided hardware and $25B of
  vendor financing. New outside capital through fiscal 2030 is limited to
  $20B. [I] Chip risk moves from Oracle to its customers and to the vendors.
- Backlog (RPO): $638B, down $26B in the quarter. New contracts were $42B
  (Meta and Google named). Oracle removed contracts under the BIS interim
  final rule on remote access to chips (November 2026) and gave no size.
  [I] The removed contracts are at least about $46B: 664 + 42 - 638 = 68,
  less at most $22.1B of revenue. They are capacity outside the US, so the
  US share in the model is more likely too low than too high.
- Sites: Abilene is fully delivered (all eight buildings, 455,000 GB200 GPUs,
  832 MW of IT load); the site ledger already has it in 2026. Shackelford
  has its last permit and delivers from January 2027; the tracker dates its
  first 588 MW to November 2027 (`sites/inputs/onsite_permits.json`, entry
  `frontier`). Oracle takes less than 35 days from power to revenue; the
  model's site bring-up step has a mode of 1.25 months.
- Facility power for each chip (WS15 site check, re-run): Abilene gives
  1.83 kW of IT load for each GPU. The model has 1.98 kW for B200 (P10-P90
  1.89-2.07), so the model is 8% higher; Colossus 2 gives the same direction
  (+9%). At the facility level Abilene is inside the model's range (about
  1,165-1,200 MW against 1,156-1,319 MW). The gap-model inputs did not
  change (`gap_model_cases` is identical after the re-run). [I] If the
  same error holds for all GPU sites, the chips of 2027 need up to 6% less
  power and the 2027 break-even moves from 25.1 GW to about 23.5 GW. Open as
  WORKPLAN row 30.
- Not yet read: Oracle's 10-Q for 30 November 2026 (lease commitments not yet
  commenced, $288B at 31 August). WORKPLAN row 25, item (a2).

### Site tracker (Epoch AI), download of 2026-12-15 (WORKPLAN row 28)

Result: no change to the gap model (v4.11). The site list is a check on the
model's power number. It is not a model input. Two campuses changed [Fs]:

| Campus | End-2026, MW | End-2027, MW | End-2028, MW |
|---|---|---|---|
| Meta Prometheus (Ohio), before | 878 | 1,128 | 1,328 |
| Meta Prometheus, now | 1,083 | 1,848 | 1,848 |
| Microsoft Fairwater Wisconsin, before | 442 | 885 | 2,715 |
| Microsoft Fairwater Wisconsin, now | 442 | 442 | 885 |
| All 79 US campuses, before | 18,855 | 28,245 | 43,411 |
| All 79 US campuses, now | 19,060 | 28,522 | 42,101 |

- Fairwater Wisconsin: Building 2 (443 MW) is now dated to September 2028,
  Buildings 3 to 6 (1,103 MW) to February 2029 and Buildings 7 to 9 (828 MW)
  to March 2030. Microsoft plans to complete Building 2 in mid-2028. Epoch
  gives the power supply as the probable cause.
- Meta Prometheus: Epoch now counts three older buildings and a tent that
  ran from mid-2025 (228 MW). It dates more buildings to 2027: the last
  tents on Williams' Socrates North plant (February 2027), three Vantage
  buildings (January, April and July 2027), six tents on a temporary AEP
  supply of up to 250 MW (May 2027) and two EdgeConneX buildings on an
  off-grid 216 MW plant (September 2027).
- What moved in the database. Tracked sites in 2027: 9.5 GW (before 8.9 GW).
  All named sites in 2027: 14.1 GW of 28.8 GW, 49% (before 13.6 GW, 47%).
  2026: 11.5 GW of 14.7 GW, 78% (before 11.6 GW, 79%). 2028: 16.4 GW of
  39.8 GW, 41% (before 16.6 GW, 42%). The tracker's own total (the "floor"
  in the AI-share section): 9.5 GW of adds in 2027 and 13.6 GW in 2028
  (before 9.4 and 15.2 GW).
- The evidence grades do not move (27% / 31% / 28% / 14%). Prometheus takes
  power from the grid and from on-site plants, and the bridge counts such a
  site only through its on-site plants. This is conservative.
- On-site evidence. `sites/inputs/onsite_permits.json` has two more plants
  from the tracker's text [Fs]: EdgeConneX PowerConneX II (216 MW, all
  engines by June 2027, class P2) and Williams' Socrates the Younger (permit
  for 250 MW, second half of 2028, class P6). Owner-dated plants are now
  1.2 GW (before 1.0 GW). Thus the 2027 call needs 0.7 to 1.5 GW more from
  plants that wait for a permit (before 0.9 to 1.7 GW). The EdgeConneX plant
  is not yet tied to a row of the on-site project list; WORKPLAN row 29 (g)
  is the follow-up.
- Lab chains (WS18). OpenAI's dedicated power: 2.0 GW at end-2027 and 5.8 GW
  at end-2028 (before 2.2 and 6.8 GW). OpenAI's chips above its dedicated
  power at end-2028: 4.7 GW (before 3.7 GW). The 20 campuses plan 15.5 GW
  for 2027-2028 and 11.1 GW is expected (before 17.4 and 12.7 GW).
- Credit (WS17, `site_ledger` case only). Share of the cash cost of idle
  power: IG four 38.2% (before 37.5%), Oracle 21.3% (21.6%), neoclouds
  23.3% (23.6%). Oracle, runs in which idle-power charges exceed 10% of
  operating cash flow: 5% / 20% / 29% in 2028 / 2029 / 2030 (before 5% / 21%
  / 30%). The base case and the lab-chain case did not change.
- Labor (WS9, state table only): Wisconsin 10% / 17% of the state's
  electricians in 2027 / 2028 (before 20% / 22%); Ohio 8% / 1%.
- Checks. `supply/ai_share/out/ai_share_balance.json` changed only in
  `epoch_floor`, and `supply/labor/out/labor_balance.json` only in
  `hot_spots`. The blocks that the gap model reads are identical. Thus the
  gap model needs no new run.

Reading [I]. (1) The named-site share of the 2027 number went up by two
points because one campus was counted again. It is still about half.
(2) One download moved one campus by 0.7 GW in a year. A site tracker is
evidence with its own error; it is not a census. (3) The Fairwater delay is
a grid delay at a hyperscaler's own site. It moves about 1 GW of OpenAI's
2028 chips to other halls, and it lowers a little the chance that Oracle's
Stargate halls stand idle.

Doc check in the same run (no model change). We compared the credit section
and the 2029-2030 case table in the doc's supply tab with the outputs. Three
tables and one chart still showed model v4.10 for 2029-2030: the tenant
table, the rule table and the cancellations table of WS17, the chart
`idle-cost-by-carrier`, and the WS21 case table. They now show v4.11. For
example, Oracle's cash for empty halls in 2030 is $2.8B at P50 (P90 $11.8B),
not $2.9B ($12.0B), and the base 2030 gap is -12.9 GW, not -14.3 GW. The
text of those sections already gave the v4.11 values. Also,
`supply/chains/build_chains.py` and `supply/credit/build_credit.py` wrote an
old gap-model version into their outputs ("v4.8" and "v4.9"). The labels are
now neutral. Both scripts ran again: only those two labels changed in the
outputs.

### Micron, fiscal Q1 2027 (reported 2026-12-17; checked 2026-12-17)

Result: no change to the gap model (v4.11) or to the memory and rent inputs.
The numbers are inside the ranges of `supply/dram/inputs/dram_inputs.json`
and the memory links of `supply/rent/inputs/rent_inputs.json`. All Micron
numbers are [F, secondary]: the release, the slides and the call from search
results. This session cannot open Micron's investor site or the SEC filings.

- Quarter to 3 December 2026: revenue $63.6B (+17% on the quarter);
  non-GAAP gross margin 87.0%, about the same as in FQ4 (87%); non-GAAP EPS
  $39.93.
- Guide for FQ2: revenue $68B +/- $1.5B; gross margin about 87%. The CFO
  said that FQ1 is the low point for fiscal 2027 margins, and that prices
  keep rising for the rest of the year, but more slowly.
- HBM: Micron sees the HBM market about triple in calendar 2027, to near
  $200B. Prices and volumes for 2027 are set, at prices well above 2026.
- Against the model [I]. (1) DRAM prices: the base case has the standard
  DRAM index rise more slowly into mid-2027 (1.125 in 4Q26, 1.187 in 1Q27,
  1.211 from 2Q27) and turn down in 1Q 2028. "Higher, but more slowly" fits
  the base case. (2) HBM: the base case has 2027 HBM revenue at about 3.4x
  2026 (price 2.21x and bits 1.55x; the low ends of both ranges give 2.55x,
  the high ends 3.84x). "Triple" is inside the range, a little below the
  median. Near $200B is also about 3x the model's HBM revenue now ($65B).
  (3) Margin: the model's 2027 HBM operating margin is 80% at P50. A gross
  margin of 87% for the whole company fits that.
- Not tested yet: HBM bit growth for 2028 (the signpost threshold is 40%).
  Micron gave no 2028 figure. The test moves to the SK hynix and Samsung
  results in late January.

### Texas PUC open meeting (2026-12-17) and Oracle's 10-Q: not yet found (checked 2026-12-17)

No result yet. Two search batches found no report of the PUC's decisions at
the open meeting of 17 December, and no text of Oracle's 10-Q for 30
November. Both items stay open (WORKPLAN row 25, items (b) and (a2)). The
next run looks again with one search for each.

Facts found before the meeting [F, secondary]:

- ERCOT's Batch Zero eligibility report (2026-12-10): 234 of 252 large loads
  qualified, 155,555 MW of 166,798 MW. This is the whole queue of large
  loads, of all types and stages. One outlet gives other counts (344
  projects, 180,072 MW). The model already uses this report by pathway
  (40.7 GW not yet energized, WS19), so nothing changes.
- ERCOT keeps the pause on approvals to energize new data centers and crypto
  loads of 75 MW and more until the reviews end. The model already has the
  pause (from 2026-08-03).
- On 2026-12-07 ERCOT asked the PUC to let nine Batch Zero data centers
  connect, about 5 GW of peak load, for discussion on 17 December. [I] If the
  PUC agrees, this fits the model's 2027 ERCOT range for data-center hookups
  (2.0 / 3.8 / 6.0 GW): in October 2026, 9.5 GW was approved and 5.1 GW drew
  power (54%), so 5 GW of approvals is about 2.7 GW of load in the first
  year. The nine sites may be part of the 8.9 GW that was next in line before
  the pause (2.0 GW for Q1 2027 and 6.9 GW for Q2 2027; PUCT, 2026-08-20).
- Batch Zero studies start again in January 2027. The PUC's rules under
  SB 6 are due by 2026-12-31.
- Oracle: the last figure is $288B of leases not yet commenced at
  2026-08-31 (about $260B at 2026-05-31), with start dates from FQ2 2027 to
  fiscal 2029.

### Permits, utility documents and site regions for 2027 (WORKPLAN row 29 (c), (d), (e), (g); checked 2026-12-18)

Result: no evidence grade moves. Documents with a 2027 date support 16.4 GW,
57% of the 28.8 GW that the model switches on in 2027 (16.6 GW and 58%
before; the smaller Frontier step of 2026-12-18 took 0.16 GW out of grade 1).
The grades are: 1, site and date, 7.5 GW (26%); 2, firm contract and date,
9.0 GW (31%); 3, document with no 2027 date, 8.2 GW (29%); 4, no document,
4.1 GW (14%). The break-even for the 2027 call stays about 25.1 GW. One error
was fixed: Amazon's New Carlisle campus is in PJM, not MISO.

- (c) Air permits [F, secondary]:
  - Monarch (West Virginia): final permit R14-0042, issued 2026-12-04 to
    Monarch Cloud Campus LLC (Nscale), for 2.16 GW of 864 gas engine
    generator sets. No tenant and no first-power date. P4 to P3 (grade 3).
  - Joule (Utah): approval orders DAQE-AN162810001-26 (site 1, January 2026)
    and DAQE-AN162920001-26 (site 4), two of the six sites. No tenant. P4 to
    P3 (grade 3).
  - Abilene (Texas, TCEQ 182126): still a draft. A public meeting on the draft
    permits is set for 2026-12-21.
  - Project Jupiter (New Mexico): no decision. Reports differ on whether the
    hearing of 2026-12-07 took place.
  - Goodnight (Texas, Crusoe plant, 933 MW): still pending. Google has signed
    no offtake for the plant.
  - Effect: permits that are pending or in draft now cover 5.4 GW of
    nameplate (8.0 GW before). 19% of the 2027 project list waits for a
    permit (24% before), and 13% has a permit with no tenant or no date (8%
    before). Both classes are grade 3, so no grade moves.
- (d) Utility documents for SERC, WECC and SPP [F, secondary]: Georgia Power
  (Q3 2026: 89.9 GW pipeline, 16.1 GW committed, 10.6 GW broke ground; no load
  by year); Evergy (Q3 2026 call: about 2.6 GW of signed service agreements for
  2026-2028; data-center demand from 350-400 MW now to about 2,250 MW in 2030
  and 3,100 MW later); NV Energy (2026 IRP: about 6 GW of Rule 9 line-extension
  agreements, about 84% in the north; no load by year); SRP: nothing found. No
  document gives a 2027 date, so SERC, WECC and SPP stay grade 3. Flag [I]:
  Evergy's own ramp is about 0.5 GW a year, slow against the model's 1.4 GW for
  all of SPP in 2027. Evergy is one of several SPP utilities, so the flag does
  not cut the model.
- (e) Supply class and region. Goodnight [F, secondary; the sources
  disagree]: the first phase (four buildings, up to 530 MW) would share an
  interconnection point with the 265.5 MW Goodnight wind farm under a Texas
  net-metering application (a PUC order reportedly followed in July 2026). The
  county judge said that the campus draws from ERCOT, although the county is
  in SPP. One source puts completion in late 2028 or early 2029. The ledger
  keeps Goodnight's 2027 step (1,294 MW in Epoch's tracker) as on-site power
  through its pending gas permit, in grade 3: a move to the grid would raise it
  to grade 1 on Epoch's date alone. New Carlisle: the utility is Indiana
  Michigan Power (AEP), in PJM; `sites/site_rollup.py` had the campus in MISO.
  The campus adds nothing in 2027 (1,244 MW at the end of 2026 and of 2027), so
  the 2027 grades do not move. By end-2028, MISO's frontier campuses are
  10.9 GW and 16.3M H100e (28% of the total; 13.2 GW, 18.1M and 31% before)
  and PJM's are 9.9 GW and 11.5M H100e (20%; 7.6 GW, 9.8M and 17% before).
  PJM's campus adds in 2027-2028 (4.6 GW) are now above its planned firm plant
  (3.3 GW, none under construction). The grid model reads only the meter data
  of `gov/out/gov_ledger.json`, so the gap model does not change.
- (g) New Albany, Ohio [F, secondary]: EdgeConneX PowerConneX I (120 MW, all
  engines by February 2027) and PowerConneX II (216 MW, in service in the
  first half of 2027); a 430 MW plant is proposed. The engine maker was not
  found, so the plants are not tied to a maker's row. A split of Meta
  Prometheus into its grid and on-site parts would move power only between
  grades 1 and 2, so grades 1 and 2 together would not change. The item is
  closed.
- The 60% rule of row 29 [I]: grades 1 and 2 are 57%. PJM's review (item (a))
  cannot raise them, because the PJM line is grade 2 already. The reconciled
  weights already lower the base case: the base world has 36% of the weight,
  and the worlds in which power arrives have 65%. The inside view put all of
  the weight in that world; our own power path alone fell from 70% to 35%.
  A further cut would count the same weak point twice: the
  outside-reports test that set those weights rests on it (on-site plants
  with no permit, tenant or date). Trigger for a further cut of 5 points from
  the power-arrives worlds: PJM accepts less than the model's 6.7 GW for 2027,
  or New Mexico refuses Jupiter's permit, or Texas refuses Abilene's.
- A fix in the inputs: the status "issued for two of six sites" (Joule) was
  not a status that `site_ledger.py` knows, so its HTML step stopped. The
  status is now "issued", and the two sites are in the permit field.

Files: `sites/inputs/onsite_permits.json`, `sites/inputs/utility_evidence.json`,
`sites/site_rollup.py`, `sites/out/` (rollup, detail, ledger),
`gov/out/gov_ledger.json`, `report/site_ledger_2027.html`, the summary report
and `catalog/`.

### Evidence grades for 2028 power (extension of WORKPLAN row 29; 2026-12-18)

Result: documents with a 2028 date support 13.7 GW, 34% of the 39.8 GW that
the model switches on in 2028 (57% for 2027). The grades are: 1, site and
date, 6.6 GW (17%); 2, firm contract and date, 7.0 GW (18%); 3, document with
no 2028 date, 17.4 GW (44%); 4, no document, 8.7 GW (22%). The grid line has
fair support (47% of its 25.2 GW is in grades 1 and 2). The on-site line has
little (12% of its 14.5 GW). The gap model and the call do not change.

- Method. The grades are those of 2027, with a 2028 date. Two rules are new:
  a document with no year counts for 2028 only for the part that is left
  after the model's 2027 number in the same region, and load above the low
  end of such a document goes to grade 4. The PJM filings stop at 2028, so
  the conversion to calendar 2028 takes the 2029 increase as equal to the
  2028 increase [E].
- Grid [F, secondary]: PJM utilities filed a rise of 8,157 MW in summer peak
  from 2027 to 2028: 10.9 GW of capacity at the model's peak use of 0.75,
  against the model's 7.5 GW. The part with no named site (5.65 GW) is grade
  2. MISO's named sites with a 2028 step (4.9 GW) cover the model's 4.0 GW
  (grade 1). ERCOT (Batch Zero, 8.8-9.7 GW, less the model's 3.8 GW for
  2027), SERC (15.6 GW less 2.8 GW), WECC (4.9 GW less 2.2 GW) and SPP
  (2.6 GW less 1.4 GW) are grade 3. What is left in SPP (1.2 GW) is 0.4 GW
  short of the model's need, and NY/NE (0.3 GW) has no document. Both go to
  grade 4, with the 0.5 GW difference between the grid median and the sum of
  the regional medians.
- On-site [F, secondary]: each row of the project list has a 2028 class
  (`cls_2028`). P1: 0.65 GW of nameplate (Frontier, Meta El Paso). P2:
  2.1 GW (Meta and Williams 0.6 GW; Chevron and Microsoft at Kilby 1.5 GW).
  P3: 5.2 GW. P4: 3.0 GW. P5: 11.5 GW (51%). P6: none. Two rows change class.
  Kilby is P6 for 2027 and P2 for 2028: Chevron's Energy Forge One signed a
  20-year power purchase agreement with Microsoft on 2026-06-22 for a 2.67 GW
  off-grid plant near Pecos, with first power targeted for 2028; the
  investment decision is due by the end of 2026, construction has not
  started and no Texas permit was found. xAI Mississippi is P1 for 2027 and
  P5 for 2028: no permit was found for the 2028 additions.
- What the call needs [I]: chips are the limit in 2028 only above about
  26.8 GW of power switched on (the base case with 2028 changed alone) or
  27.9 GW (the whole power path scaled; `recon/out/recon.json`,
  `breakeven_power`). That needs 13.1-14.3 GW of the 26.1 GW in grades 3 and
  4 (50-54%). A slip of more than 11.9-13.0 GW (46-50%) makes power the
  limit. If money is ample, the bar is 36.1 GW, and a slip of more than
  3.7 GW (14%) makes power the limit. The outside median for 2028 is
  23.3 GW, below the bar.
- Weights [I]: no change. The reconciled weights give 35% to the worlds in
  which power is slow, and the chance that chips are the limit in 2028 is
  57% (90% in the inside view). A further cut would count the same weak
  point twice. Trigger: grade 2028 again after PJM's 2027 load forecast
  (January 2027) and at the end of June 2027. If documents with a 2028 date
  then support less than half of the 2028 number, cut the power-arrives
  worlds by 5 points.

Files: `sites/inputs/onsite_permits.json` (`classes_2028`, `cls_2028`,
`why_2028`), `sites/inputs/utility_evidence.json` (`kind_2028`,
`note_2028`), `sites/site_ledger.py`, `sites/out/site_ledger.json`
(`evidence_2028`, `breakeven_2028`), `report/site_ledger_2027.html`
(section 7), the summary report and `catalog/`.

### Dated utility load for 2028 in SERC, WECC and SPP (WORKPLAN rows 32 (c) and 29 (d); 2026-12-18)

Result: Georgia Power dates SERC's 2028 grid hookups. Documents with a 2028
date now support 17.2 GW, 43% of the 39.8 GW that the model switches on in
2028 (was 13.7 GW, 34%). Grade 2 is 10.5 GW, 26% (was 7.0 GW, 18%). Grade 3
is 13.9 GW, 35% (was 17.4 GW, 44%). Grades 1 and 4 do not change. Grades 1
and 2 now hold 61% of the grid line (was 47%). The gap model, the weights and
the call do not change.

- SERC [F, secondary]: Georgia Power's quarterly large-load reports (third
  quarter of 2025; first quarter of 2026, filed 2026-05-15) expect the
  committed customers to draw 7,800 MW by the winter of 2028/29. Projects
  that broke ground were 6,800 MW of it at 2026-03-31 (12,400 MW of
  contracts, 31 customers). The bridge takes 7.8 GW as capacity, with no
  increase for peak use [E], and takes out the model's whole SERC number for
  2027 (2.8 GW). This leaves 5.0 GW, more than the model's 3.5 GW for 2028,
  thus SERC 2028 moves from grade 3 to grade 2. The cover holds unless these
  customers drew more than 1.5 GW before 2027 (4.1 GW with the model's
  conversion, load divided by 0.75). The winter of 2028/29 starts in
  December 2028: this is the same half-year overlap as in the PJM
  conversion. The Georgia PSC site refuses this repository's requests, thus
  the numbers come from search-result text of the filing and from Utility
  Dive. Duke (5.2 GW of its 7.8 GW under construction; first energy in the
  second half of 2027 and into 2028; full load in the early 2030s) and TVA
  give no load by year.
- WECC [F, secondary]: APS's 2025 rate case dates 3,296 MW of data-center
  load to 2028 (1,215 MW that existed and 2,081 MW new). The new part is less
  than the model's 2.2 GW for WECC in 2027, thus it gives no 2028 date, and
  WECC stays in grade 3 (APS's 4.9 GW with no year, less 2.2 GW). SRP (a
  300 MW data center from 2027; 1,275 MW of large-customer load in January
  2026) and NV Energy give no load by year. Reading [I]: of all regions,
  WECC's 5.0 GW for 2027 and 2028 together has the least dated support. APS
  dates about 2.1 GW of new load (2.8 GW of capacity at 0.75) to 2028, and
  the rest must come from SRP, NV Energy and the Northwest.
- SPP [F, secondary]: OG&E (contracts with Google; load and ramp as in its
  2026 resource plan; 600 MW of capacity bought), PSO, OPPD and Xcel's SPS
  give no load by year. SPP does not change: 1.2 GW in grade 3 and 0.4 GW in
  grade 4.
- Code: `sites/site_ledger.py` now accepts a 2028 date outside PJM through
  `dated_by_end_2028_gw` (load by the end of 2028). Like a document with no
  year, it counts only after the model's 2027 number in the region. Signed
  load with no year in the same region covers what the dated document does
  not (grade 3), and the rest goes to grade 4. The shares of grades 3 and 4
  in `breakeven` now have four decimals, thus the report rounds 57.47% to
  57%, not 58%.
- What the call needs [I]: 9.6-10.8 GW of the 22.6 GW in grades 3 and 4
  (43-47%; was 50-54%). A slip of more than 11.9-13.0 GW (53-57%; was
  46-50%) makes power the limit. If money is ample, the bar is 36.1 GW, and a
  slip of more than 3.7 GW (16%) makes power the limit. The outside median
  (23.3 GW) is still below the bar. The test of row 32 (b) is due after
  PJM's 2027 load forecast (January 2027): at 43%, the dated share is still
  below half, and the rule then cuts the power-arrives worlds by 5 points.
- Trigger: Georgia Power's next quarterly report (fourth quarter of 2026,
  about mid-February 2027, estimated). SERC stays in grade 2 for 2028 while
  the committed load for the winter of 2028/29 is 6.3 GW or more. Below
  that, the dated share falls back to about 34%.

Files: `sites/inputs/utility_evidence.json` (SERC `kind_2028`,
`dated_by_end_2028_gw`, `dated_2028_basis`; new facts for SERC, WECC and
SPP), `sites/site_ledger.py`, `sites/out/site_ledger.json`,
`report/site_ledger_2027.html` (sections 3c and 7), the summary report (the
conviction line, the site check and a catalyst row) and `catalog/`.

### On-site rows with no permit record, 2028 (WORKPLAN row 33; 2026-12-18)

Result: AEP's contract with Google dates the Wyoming fuel cells to 2028.
Documents with a 2028 date now support 17.4 GW, 44% of the 39.8 GW that the
model switches on in 2028 (was 17.2 GW, 43%). Grade 2 is 10.8 GW, 27% (was
10.5 GW, 26%). Grade 3 is 14.0 GW, 35% (was 13.9 GW). Grade 4 is 8.4 GW, 21%
(was 8.7 GW, 22%). On-site rows with no permit record or no single site (P5)
are now 10.9 GW of the 22.5 GW of 2028 nameplate, 49% (was 11.5 GW, 51%).
The gap model, the weights and the call do not change.

- Google Wyoming fuel cells (0.39 GW of 2028 nameplate), P5 to P2 [F,
  secondary]: AEP's Cheyenne Fuel Cell LLC (about 92% AEP, 8% funds advised
  by Basalt) will own a 702 MW Bloom plant near Cheyenne and sell its power
  to Google under a 20-year contract; AEP invests about $4 billion, starts
  construction in 2026 and dates full operation to the end of 2028. No air
  permit for the fuel cells was found. The model has 0.34 GW of this plant
  in 2027 and 0.39 GW in 2028 (from SemiAnalysis's 900 MW); the plant is
  0.70 GW, thus about 0.04 GW of the 2028 step has no document [I]. The 2027
  class stays P5: AEP gives no date for first power.
- Google Wyoming J-class plant (0.21 GW of 2028 nameplate), P5 to P3 [Fs]:
  Oil and Gas Watch lists Wyoming air permit P0040709 for Tallgrass's
  Cheyenne Power Hub as final on 2026-07-02 (modified on 2026-08-31; draft of
  2026-05-20), and one newsletter says that the permit covers 42 turbines.
  Other trackers still show a draft. Google said that it will buy power from
  the Tallgrass and Black Hills plants. No first-power date: phase 1 has two
  Mitsubishi M501JAC units (about 1,150 MW), allocated on 2026-05-15, and a
  frame needs 24-30 months from delivery to power, thus the model's 0.21 GW
  in 2028 can move to 2029 [I]. The permit list now has two Cheyenne
  entries (the Tallgrass plant, issued per the tracker, and AEP's fuel cells,
  none found); the 2027 pool of issued permits with no date (P3) grows from
  22.3 to 23.4 GW of nameplate. The 2027 grades do not change (the model has
  no capacity from this plant in 2027).
- xAI [F, secondary]: no permit was found for the five 380 MW Doosan units
  or for the 2028 additions in Mississippi; one blog reports that a job
  listing for the Doosan plant moved from Memphis to Texas, thus the site is
  not confirmed. In July 2026 Mississippi set dates to retire the temporary
  turbines; xAI had asked for more time because supply-chain delays held up
  the 41 permanent turbines. Both rows stay P5.
- Fuel cells [F, secondary]: a fuel-cell plant needs only a minor permit in
  most states, and some exempt it (Ohio's minor-source permit for AEP's
  fuel cells for AWS, October 2025; Bloom says New Jersey exempts its
  units; the Bay Area district exempts most units). Thus for fuel cells the
  test is a customer contract with a date (P2), not a permit record. Bloom's
  results for the third quarter of 2026 give no deliveries by year, thus the
  Bloom fleet row (1.1 GW) stays P5. That row names AEP among its buyers:
  AEP's Wyoming plant has its own row and must not also be in the fleet row
  (check at the next refresh of the project list).
- Not in the project list: SpaceX's application to TCEQ (2026-11-13) for up
  to 4.3 GW of Bloom fuel cells at Starbase (with the site's turbines, a
  major source). The next refresh of the list should test it for 2028 (P4
  while the application is pending).
- What the call needs [I]: 9.4-10.5 GW of the 22.4 GW in grades 3 and 4
  (42-47%; was 43-47%). A slip of more than 11.9-13.0 GW (53-58%; was
  53-57%) makes power the limit. If money is ample, the bar is 36.1 GW, and a
  slip of more than 3.7 GW (17%) makes power the limit. The outside median
  (23.3 GW) is still below the bar. Without SERC's dated load, the dated
  share would be about 35%.
- Not searched in this pass (two search batches): Microsoft's other
  on-site leases, Wartsila, Liberty / PowerBridge, Nexus Hubbard and the two
  Bergen engine rows (3.0 GW of 2028 nameplate together). They are in
  WORKPLAN row 33 (b).

Files: `sites/inputs/onsite_permits.json` (two rows, two permit entries, two
notes), `sites/site_ledger.py` (text only: the new P2 row is named, the P5
share is computed, and section 7b has the fuel-cell rule),
`sites/out/site_ledger.json`, `report/site_ledger_2027.html` (sections 4 and
7), the summary report (the conviction line, the site check and the
Georgia Power catalyst row change through the numbers) and `catalog/`.

### ERCOT grid load with a 2028 date (WORKPLAN row 34; 2026-12-18)

Result: ERCOT's verified Batch Zero base load dates the model's 2028 ERCOT
grid number. Documents with a 2028 date now support 22.1 GW, 56% of the
39.8 GW that the model switches on in 2028 (was 17.4 GW, 44%). Grade 2 is
15.5 GW, 39% (was 10.8 GW, 27%). Grade 3 is 9.3 GW, 23% (was 14.0 GW, 35%).
Grade 4 does not change (8.4 GW, 21%). The grid line is now 80% in grades 1
and 2 (was 61%). The gap model, the weights and the call do not change.

- What the documents say [F]: base load in ERCOT's Batch Zero needs no
  further study by ERCOT, and ERCOT's filing on the 2026 long-term load
  forecast (PUC Project 59772, 2026-05-18) calls the Batch Zero forecast a
  firm forecast for which transmission will be built. The chart in the Batch
  Zero update to the ERCOT board (2026-09-14/15) gives base load by study
  year from 2028; its labels give, for the 2028 study year, Advancing loads
  19,434 MW, Committed loads 2,548 MW and net-metering loads 400 MW (22,382
  MW together), plus the near-term loads that date 2027 (stability-study
  loads 5,278 MW and Permian loads 1,864 MW). The totals check: base load
  66,359 MW in 2032 (66.4 GW in the deck) and studied load 125.4 GW.
- The audit of 2026-12-10 [F]: 57 Advancing loads qualified (31,215 MW in
  all years) and 12 were disqualified (7,589 MW); all 14 Committed loads
  (6,183 MW) and the net-metering load (1,200 MW) qualified. Advancing loads
  had to show purchase orders (or similar documents) for all equipment with
  lead times of 18 months or more, for delivery before the requested
  energization date.
- Data-center share [F; the share is I]: all 245 Batch Zero large loads that
  could continue answered ERCOT's data-center survey, and Batch Zero held 252
  loads that had not energized (362 less 110); 20 of the 22 sites with crypto
  mining are below 75 MW. Thus about 97% of these loads are data centers. The
  same survey gives developers' own gross peak demand (not verified; base and
  studied load): 25.8 GW in 2027 and 85.0 GW in 2028.
- The bridge [E]: low end 13.3 GW = (22,382 MW less all 7,589 MW of
  disqualified load) times 0.9 for loads that are not data centers; high end
  22.4 GW (the September numbers). Taken as capacity, with no increase for
  peak use. The near-term loads that date 2027 are not counted again, and
  the model's whole ERCOT number for 2027 (3.8 GW) comes out. This leaves
  9.5 to 18.6 GW against the 4.7 GW of the model's 2028 ERCOT number that has
  no named site. The study year is read as the end of 2028; if the study
  case is the summer peak, this is cautious.
- Where the cover breaks [I]: ERCOT stays in grade 2 while the verified
  data-center base load for the 2028 study year is 8.5 GW or more, that is,
  unless more than 36% of the 13.3 GW slips past 2028 or fails. ERCOT's own
  cut from the history of computational loads (32%) leaves 9.0 GW, a margin
  of 0.5 GW. Below 8.5 GW the dated share falls back to about 44%.
- The pause [F, secondary]: ERCOT's pause on new energizations of data
  centers of 75 MW or more (2026-08-03) had not ended in public reports at
  the check of 2026-12-18. On 2026-12-07 ERCOT asked the commission to let it
  energize nine data centers (nearly 5 GW of peak demand) that the audit
  held. The commission took up the reports on 2026-12-17; no outcome was
  found. A pause into the second half of 2027 moves Texas load from 2027 into
  2028; a pause into 2028 hurts both years.
- What the call needs [I]: 4.6-5.8 GW of the 17.7 GW in grades 3 and 4
  (26-33%; was 42-47%). A slip of more than 11.9-13.0 GW (67-74%; was
  53-58%) makes power the limit. If money is ample, the bar is 36.1 GW, and a
  slip of more than 3.7 GW (21%; was 17%) makes power the limit. The outside
  median (23.3 GW) is still below the bar. Without ERCOT's dated load the
  dated share would be about 44%; without SERC's, about 47%.

Files: `sites/inputs/utility_evidence.json` (ERCOT `kind_2028`,
`dated_by_end_2028_gw`, `dated_2028_basis`, the note, the caveat and five
new facts), `sites/site_ledger.py` (text only: ERCOT in the list of 2028
documents, the ERCOT basis under table 7a, the threshold, and readings that
follow the numbers), `sites/out/site_ledger.json`,
`report/site_ledger_2027.html` (sections 3 and 7), the summary report (a new
ERCOT catalyst row; the conviction line, the site check and the Georgia
Power row change through the numbers; the sentence on the rest of 2028 is
now computed) and `catalog/`.

### Texas in the 2028 power number, and a Texas-freeze test (WORKPLAN row 35; 2026-12-18)

Result: Texas has 7.7 GW (19%) of the 39.8 GW that the model switches on in
2028: 4.8 GW of ERCOT grid hookups and 2.9 GW of on-site load at
8 rows with a Texas site. The rows for more than one site
(10.5 GW of nameplate) have no state; if they are in Texas in the
same proportion as the rows with a state (38%), Texas has 10.3 GW (26%) [E].
SemiAnalysis puts Texas at about 30%. Texas is the best-documented part of
the number: 80% of it is in grades 1 and 2 (the whole number: 56%), thus
Texas holds 28% of the documented 2028 power. Without Texas, documents
support 50% of the rest. The gap model, the weights and the call do not
change; the reconciled chance for 2028 now has a stated Texas sensitivity.

- The test [I]: each case takes a Texas part out of the 2028 median and
  compares the rest with the break-even (26.8 GW simple, 27.9 GW
  path-scaled). `sites/texas_freeze.py` runs each case on the gap model's
  draws (2028 changed; the mid-2027 pause also changes 2027) and weights the
  20 worlds as the reconciliation does.

| Case for 2028 | Change, GW | Power, GW | Above the break-even, GW | Rest that must arrive | Chips the limit: inside view; reconciled |
|---|---|---|---|---|---|
| Base case |  | 39.8 | 11.9–13.0 | 26–33% | 89.8%; 56.9% |
| ERCOT's pause to mid-2027 (the model's case; load moves into 2028) | +1.9 | 41.7 | 13.8–14.9 |  | 93.0%; 61.6% |
| Texas permit stop (on-site plants with no issued permit) | −2.5 | 37.3 | 9.4–10.5 | 35–42% | 84.5%; 50.7% |
| ERCOT's pause to the end of 2028 | −4.8 | 35.0 | 7.1–8.2 | 53–60% | 78.4%; 45.1% |
| The model's Texas case (2028 power x0.85) | −6.0 | 33.8 | 5.9–7.1 |  | 74.4%; 41.7% |
| No new Texas power: rows at a Texas site | −7.7 | 32.1 | 4.2–5.3 | 67–74% | 67.4%; 36.6% |
| No new Texas power: also a pro-rata share of multi-site rows [E] | −10.3 | 29.5 | 1.6–2.7 | 80–88% | 55.1%; 28.9% |
| No new Texas power: SemiAnalysis's share (about 30%) | −11.9 | 27.9 | 0.0–1.1 |  | 46.4%; 24.2% |

- What it shows [I]: no single Texas action makes power the limit at the
  median of our model. With no new Texas power in 2028, 29.5–32.1 GW is
  left, above the break-even, but the cushion falls to 1.6–5.3 GW,
  67–88% of the rest with no document must arrive (now 26–33%), and a slip of
  more than 12–33% makes power the limit (now 67–74%). The reconciled view is
  already close to even: ERCOT's pause to the end of 2028 alone takes it to
  45.1%. A pause that ends by mid-2027 moves Texas load into 2028 and
  raises it to 61.6%: the timing decides the sign.
- Will Texas stop [F, secondary]: the governor-elect promised a stop on all
  data-center approvals until the Legislature acts (scope, start and length
  not defined). A law firm (Ashurst Perkins Coie) notes that a Texas
  governor has no clear statutory power for a binding statewide stop; a
  near-term pause would come through directions to TCEQ (as on 2026-09-21),
  and a lasting one needs the Legislature. Needham says that Texas
  energizations planned for 2027 can slip to 2028. We treat a stop of all
  new Texas power through 2028 as a tail case, and a pause on new permits
  in the first half of 2027 as a real chance [I].
- How to run: `sites/site_ledger.py`, then `sites/texas_freeze.py` (about two
  minutes), then `sites/site_ledger.py` again. The ledger shows the chances
  only when the multipliers in `sites/out/texas_freeze_2028.json` match its
  cases. The script runs the part of `model/gap_model_v4.py` before the
  scenario loop and writes none of the model's outputs; its base case must
  give the stored chances (89.8% and 56.9%).

Files: `sites/inputs/onsite_permits.json` (new `texas_2028` block:
SemiAnalysis's share and three facts), `sites/site_ledger.py` (the Texas block
in `evidence_2028.texas`, section 7d, and one sentence in the analyst's
reading and in the top box), `sites/texas_freeze.py` (new),
`sites/out/texas_freeze_2028.json` (new), `sites/out/site_ledger.json`,
`report/site_ledger_2027.html`, the summary report (the conviction line, the
site check, a line under "What to do", a new catalyst row for 19 Jan 2027
and a longer row for the end of the session) and `catalog/`.

### On-time base rates and Goldman Sachs's US note (WORKPLAN row 36; 2026-12-18)

Result [I]: if each evidence grade arrives at the rate that 2025-2026
projects kept, the model's 2027 power falls from 28.8 GW to 21.1 GW
(17.6-23.8), below the break-even of 25.1 GW. The chance that chips are the
limit in 2027 falls from 69% to 15% (our power path with the reconciled mix
of chip worlds; 2-33% from the low to the high rates). 2028 gets 33.9 GW
(28.5-36.6), above the break-even of 26.8-27.9 GW, and the chance is 70%
(49-77%; the model as it is: 83%). Goldman Sachs's US note of 2026-11-24
pulls the other way: 28 GW in 2027 and 52 GW in 2028, after its own cut for
delays. The reconciled weights, the blends and the headline chances (46% for
2027, 57% for 2028) do not change.

- The rates [E] (`sites/inputs/arrival_base_rates.json`, low / mid / high):
  grade 1 0.8 / 0.9 / 1.0; grade 2 grid 0.9 / 1.0 / 1.0 (the model already
  takes only 64-69% of PJM's filings, 70% of Georgia Power's and 26-51% of
  ERCOT's audited load); grade 2 on-site 0.6 / 0.7 / 0.8; grade 3
  0.35 / 0.5 / 0.65; grade 4 0.2 / 0.35 / 0.5. Of the 2027 slip, 50 / 70 / 90%
  arrives in 2028. The low case also multiplies the 2028 rates of grades 3
  and 4 by 50/60 (Goldman's two-year rate against its one-year rate).
- The evidence: Goldman Sachs [F, secondary]: about 60% of the capacity due
  in the next 12 months arrives on time, about 50% over two years, and 72%
  within four quarters in its record. SemiAnalysis [F] (2026-06-18): its
  year-end 2026 hyperscaler forecast moved about 1% in six months; the delays
  cluster in announcements; projects with site control, equipment, a hookup
  or vertical construction keep to schedule. Currence (formerly Sightline
  Climate) [F, secondary]: 30-50% of the large 2026 capacity is likely late;
  more than a quarter of 2025's expected capacity missed its date. Cleanview
  [F, secondary]: of about 90 GW of on-site plans, 1.2% is under
  construction. Global Energy Monitor [F, secondary]: about 45 GW of
  data-center gas plans moved their start year later in the first half of
  2026. NERC [F]: areas cut their load forecasts for the observed rate of
  completion (ERCOT's summer peak estimate went from 112 GW to 90.5-98 GW).

| Case | 2027, GW | 2028, GW | Chips the limit, 2027: our chips; reconciled mix | 2028: our chips; mix; chips at capacity | Power waits at end-2028 (mix) | Chips wait at end-2027, GW | At end-2028, GW |
|---|---|---|---|---|---|---|---|
| The model as it is | 28.8 | 39.8 | 71%; 69% | 92%; 83%; 66% | 65% | 2.4 | 0.0 |
| Mid rates; 70% of the 2027 slip in 2028 | 21.1 | 33.9 | 16%; 15% | 83%; 70%; 47% | 31% | 12.0 | 4.2 |
| Low rates; 50% of the slip; 2028 grades 3-4 x 50/60 | 17.6 | 28.5 | 2%; 2% | 64%; 49%; 25% | 12% | 16.8 | 13.9 |
| High rates; 90% of the slip | 23.8 | 36.6 | 35%; 33% | 88%; 77%; 56% | 45% | 8.6 | 0.0 |
| Mid rates; none of the 2027 slip in 2028 | 21.1 | 28.6 | 13%; 12% | 62%; 46%; 23% | 18% | 12.7 | 10.4 |
| Mid rates; grid part of grade 3 kept | 23.9 | 34.0 | 34%; 32% | 82%; 68%; 45% | 38% | 8.8 | 1.5 |
| Mid rates; 70% of the 2028 slip in 2029 | 21.1 | 33.9 | 16%; 15% | 86%; 73%; 51% | 34% | 12.0 | 3.2 |

- What it shows [I]: at the base rates, power becomes the more likely limit
  in 2027, and chips stay the more likely limit for 2028. The stocks move
  more than the yearly flow: 12 GW of chips wait for power at the end of 2027
  (median), and the chance that power waits for chips at the end of 2028
  falls from 65% to 31%. The credit risk moves from idle power (landlords,
  utilities) in 2028 to idle chips (GPU lenders, neoclouds) in 2027-2028.
  Most of the 2028 cushion comes from the 2027 slip that arrives in 2028:
  with none of it, 2028 gets 28.6 GW and the chance is 46%.
- Why the weights stay [I]: the base rates can count a delay two times.
  Goldman's risk-adjusted 28 GW for 2027 equals our number, thus a part of
  our grades 3 and 4 is already an estimate of what arrives. With the grid
  part of grade 3 kept, 2027 gets 23.9 GW (chance 32%). The base-rate mid for
  2028 (33.9 GW) is at the centre of the reconciled mix (mean 34.65 GW).
  Base rates pull down; Goldman's US note pulls up.
- Reconciliation database: a new source `gs_us_2026_11_24` and four figures
  (`gs_us_2026` 18, `gs_us_2027` 28, `gs_us_2028` 52, `gs_us_2026_2028`
  98 GW; quality B). The earlier Goldman figures (a global note read for the
  US) stay for the record, out of the median. The outside medians move:
  2027 from 23.2 to 26.5 GW (ours +9%, within 10%); 2028 from 23.3 to
  52.0 GW (ours -23%; range 15.1-74.6); 2026-2028 from 67.2 to 85.5 GW (ours
  -2%). Conviction after the test: 2028 Medium to low (was Low); 2026-2028
  Medium (was Medium to low). The five-year test does not change (+83%).
- Project Jupiter [F]: SemiAnalysis moved its first power to 2029 (the gas
  pipeline needs a full FERC review). The ledger has 800 MW of its nameplate
  in 2027 and 1,400 MW in 2028 (class P4). The re-check from 2026-12-22
  (row 29) tests a change of class.
- How to run: `sites/site_ledger.py`, then `sites/arrival_rates.py` (about
  45 seconds), then `sites/site_ledger.py` again. The ledger shows section 7e
  only when the grades in `sites/out/arrival_base_rates.json` match its own.
  The script's base case must give the stored chances (checked to 0.0015).
  `sites/gap_head.py` is the shared loader of the gap model.

Files: `sites/inputs/arrival_base_rates.json` (new, hand-kept),
`sites/gap_head.py` (new), `sites/arrival_rates.py` (new),
`sites/out/arrival_base_rates.json` (new), `sites/site_ledger.py` (the 2028
outside median now comes from the reconciliation and lists only the views in
its median; `on_time_base_rates` in the JSON; section 7e with a chart; one
sentence in the top box for each year and in the analyst's reading),
`recon/inputs/outside_reports.json`, `recon/out/`,
`report/site_ledger_2027.html`, the summary report
(`docgen/gen_summary_report.py`: the call, the decision page, the conviction
line, the test against outside reports, the site check; ISO dates now keep
their hyphens) and `catalog/`.

A fix on the same day: `recon/build_recon.py` now rounds the distance from
the outside median half-up from the exact ratio (new key
`ours_vs_outside_median_pct`), not from the ratio already rounded to three
decimals. 2028 power reads -23% (was -24% in the scorecard and the report);
five-year on-site power reads +216% (was +217% in the report). No other
value moves. A second fix: the base-rate table in section 7e of
`report/site_ledger_2027.html` shows a power value that sits on a rounding
edge with two decimals. The case that keeps the grid part of grade 3 gets
33.95 GW in 2028 (was shown as 34.0; the stored value is 33.95, and the sum
from the grade totals is 33.950). `sites/site_ledger.py` has the new helper
`hue`; no other cell moves.

### Credit at on-time base rates (WORKPLAN row 37; 2026-12-18)

Question: at the on-time rates of row 36, who carries the chips that wait
for power, and what does it cost?

Answer [E]: at the mid rates the cost of idle chips (depreciation and
financing) in 2027 is $61.45B (mean), against $35.5B at the model's power on
the same chip mix. In 2028 it is $76.85B ($30.1B), because the chips that
wait at the end of 2027 are still waiting for part of 2028. The charges on
idle power in 2028 fall from $7.0B to $1.8B. So at base rates the cost of the
build moves forward and changes sides: in 2027-2028 it sits with the holders
of chips, not with landlords and plant owners.

Method: `sites/arrival_rates.py` now also writes the gap model's rows for
2026-2030 for each case and chip path (`gap_rows` in
`sites/out/arrival_base_rates.json`). `supply/credit/build_credit.py` runs
its steps 1-4 on them (key `views.base_rates`): our power path times each
case's factors, and the four chip paths with the reconciled chip weights
(low 0.1, ours 0.45, money x 1.3 0.25, at capacity 0.2). The case `base` is
the same mix with the model's power as it is, so the move from it is the
effect of the rates alone. No other credit output moves.

| Mean unless noted; reconciled chip mix | Model's power | Mid rates | Low to high rates |
|---|---|---|---|
| Idle chips at end-2027, P50 (P10-P90), GW | 2.8 (0-14.0) | 12.4 (1.8-21.8) | 9.0-17.2 |
| Hardware value of those chips, P50, $B | 66 | 295 | 214-409 |
| Cost of idle chips in 2027, $B | 35.5 | 61.45 | 51.0-77.8 |
| of which financing (cash), P50, $B | 7.9 | 17.3 | 14.0-21.9 |
| Cost of idle chips in 2028, $B | 30.1 | 76.85 | 56.1-116.6 |
| Chip orders deferred in 2028, GW ($B) | 0.26 (6.4) | 0.53 (13.0) | 0.38-1.05 |
| Charges on idle power in 2028 (cash), $B | 7.0 | 1.8 | 0.4-3.3 |
| Total idle cost, 2027 / 2028, $B | 35.5 / 40.8 | 61.45 / 79.6 | 51.0-77.8 / 61.1-117.2 |

Who carries it in 2027 at the mid rates (cost P50; share of the group's own
2027 capex, P50 and P90): Microsoft, Alphabet, Amazon and Meta $25.8B (2.4%,
4.1%); neoclouds and SpaceX/xAI $17.9B (5.75%, 10.5%); OpenAI and Anthropic
with their SPVs $10.2B (11.7%, 21.4%); Oracle $5.6B (5.6%, 10.0%); sovereign
and other $1.6B (1.1%, 2.1%). The neoclouds' delayed EBITDA in 2027 is $19.6B
(P50; $9.1B at the model's power).

Reading [I]: against capex, the labs' SPVs are the most exposed, then the
levered neoclouds and Oracle; in dollars the four investment-grade buyers
carry the most, but at about 2% of capex. For a credit book this makes
2027 energization dates the first test of GPU-backed loans and lab-chain
compute contracts. Rent: no new run. The rent model's 2027 states already
have turbines and shells binding and the other power links tight, and in
2028 chips are still the limit in 70% of runs at the mid rates, so the
states do not move. Base rates cut the power links' volume in 2027 (the
work slips with the power), not their margin.

Limits: the holders of idle chips are the 2027 buyers in the money model's
funding split (x US weight x delay tilt), as in the base view. Chips bought
for 2027 are not cut when power is late (2027 orders are mostly contracted);
if buyers defer them or send them abroad, the carry is lower and the risk
moves to the chip makers' 2028 orders. The credit model fits a two-piece
normal to each case's quantiles, so its idle-chip P50 (12.4 GW on the chip
mix) differs a little from the gap model's (12.0 GW in our chip path).

How to run: `sites/arrival_rates.py`, then `supply/credit/build_credit.py`
(about 70 seconds), then the report. The credit script reads
`sites/out/arrival_base_rates.json` (an optional 7th argument); without
`gap_rows` it skips the block and says so.

Files: `sites/arrival_rates.py` (`gap_rows`, and a check that the base
case's rows in our chip path are the model's base rows),
`sites/out/arrival_base_rates.json`, `supply/credit/build_credit.py`
(section 6), `supply/credit/out/credit_balance.json` (`views.base_rates`),
`docgen/gen_summary_report.py` (the credit line of "What it means", and
the GPU-lender row of the decision page), `report/` and
`catalog/`.

### Named AI debt by site and power evidence (WORKPLAN row 38; 2026-12-18)

Question: which named AI loans and bonds sit on power that may be late, and
how much of that debt waits past its year at the on-time base rates?

Answer [E]: little of it. We listed 22 named US instruments of $1B or more
that finance one site or one contract (2025-2026; $165B: $134.8B of site
debt, $30.2B GPU-backed). 80% of the dollars sit on power that is on by the
end of 2026 or has grade-1 evidence. At the mid rates $9.4B of the debt due
in 2027 and $13.0B of the debt due in 2028 is late: 19% and 17% of the debt
due, against 27% and 28% of the model's power GW. One year of interest on
the late debt is $0.65B in 2027 and $0.81B in 2028, about 1% of the $61.45B
idle-chip cost of 2027. Project Jupiter ($18B; fuel cells with a pending
permit; quoted 89-91 cents) is $9.0B of the late debt.

Method: each instrument in `supply/credit/inputs/debt_by_site.json`
(hand-kept) names its site. `supply/credit/debt_by_site.py` reads the site
ledger (`sites/out/site_ledger.tsv` and `.json`): each site's new power by
year, and the grade of each step with the rules of `sites/site_ledger.py`
(a named grid site with a dated step is grade 1; an on-site plant takes the
grade of its permit class; load with no named site takes the grade of its
region's utility evidence). The debt is split across the site's years in
proportion to the MW, unless the instrument names its phase. Late = 1 minus
the on-time rate of the grade (`sites/inputs/arrival_base_rates.json`; mid
0.9 for grade 1, 0.5 for grade 3, 0.35 for grade 4). Three sites need more
than the ledger [E]: Meta El Paso (El Paso Electric's filing: more than 440
MW in 2027, up to 1 GW by 2029, a 366 MW islanded plant; the rest has no
named source), CoreWeave's DDTL 4.5 (about 60,000 GPUs at Dalton GA in
secondary reports; the ledger's Dalton site is 40 MW, so most of the load is
SERC grid with no named site, grade 3 in 2027) and IREN Childress (its own
energized ERCOT connection; not in the ledger).

| Power of the site | Site debt, $B | GPU-backed, $B | Total, $B | Late at mid rates, $B |
|---|---|---|---|---|
| On by the end of 2026 | 14.9 | 15.5 | 30.4 | 0 |
| Steps in 2027, grade 1 | 30.7 | 8.6 | 39.3 | 3.9 |
| Steps in 2027, grades 3-4 | 7.2 | 3.7 | 10.9 | 5.5 |
| Steps in 2028, grade 1 | 61.8 | 0.5 | 62.3 | 6.2 |
| Steps in 2028, grade 3 | 13.6 | 0 | 13.6 | 6.8 |
| Dated after 2028 (El Paso) | 6.5 | 0 | 6.5 | not counted |
| No site named (Lambda) | 0 | 1.9 | 1.9 | not counted |
| Total | 134.8 | 30.2 | 165.0 | 22.5 |

Who carries it (late at mid rates, 2027 / 2028): developers $79.4B ($4.0B /
$10.2B, mostly Jupiter); hyperscaler SPVs $39.7B ($1.7B / $2.8B); neoclouds
$26.7B ($2.4B / $0.05B); miners and colocation firms $15.7B ($1.0B / 0; all
on or grade 1); xAI $3.5B ($0.35B / 0). By region: MISO $65.4B (40%), ERCOT
$39.4B, WECC $30.4B (Jupiter and El Paso), SERC $7.8B, New York $3.2B, and
$18.7B at several sites.

Reading [I], conviction medium: slow power hits the holders of chips first,
not the named site lenders; a late site delays the rent, and the lender
carries about a year of interest on the late part. Lenders finance named
sites with permits and tenants, so named debt sits on better evidence than
the average GW. The named exposures that need work are few and large:
Jupiter (price it on SemiAnalysis's 2029 first-power date, not on the plan;
its value turns on the lease's outside date and on Oracle's credit, which we
have not seen), the El Paso notes, CoreWeave's DDTL 4.5, and the MISO
cluster, where the named sites are 22% more than the model's regional number
in both years.

Sensitivities [E]: low rates $15.0B late in 2027 and $22.1B in 2028; high
rates $3.9B and $4.8B. With the model's MISO cap (82% of the named MISO MW
arrive): $12.5B and $20.4B (mid). With SemiAnalysis's 2029 date for Jupiter:
$11.6B and $19.8B (mid). Still late at the end of 2028 (mid; 70% of the 2027
slip lands in 2028): $15.9B. GPU-backed debt late in 2027 (mid): $2.8B; the
chips behind it lose at least $0.46-0.69B of value in a year of waiting.
Cross-check: Epoch AI counts about $15.2B of loans for the Fluidstack /
Anthropic campuses; the three Fluidstack sites in the ledger hold $8.2B.

Limits: sizes are facility sizes at closing, not drawn amounts. The split of
a loan across a site's years by MW, the CoreWeave fleet mix (the eight
CoreWeave sites in the ledger) and the El Paso and Dalton splits are
estimates. Corporate bonds of the hyperscalers, Oracle and CoreWeave,
converts, equity and facilities outside the US are out of scope. Most terms
come from press reports, not loan documents (sec.gov is blocked). Late means
late in its year, not a loss: the base rates give no default rate.

How to run: `python3 -I supply/credit/debt_by_site.py` (under a second),
after `sites/site_ledger.py`, `sites/arrival_rates.py` and
`supply/credit/build_credit.py`; then the report and the catalog.

Files: `supply/credit/inputs/debt_by_site.json` (hand-kept: edit the text,
do not re-dump), `supply/credit/debt_by_site.py`,
`supply/credit/out/debt_by_site.json`, `docgen/gen_summary_report.py` (a
line in "What it means" and a row of the decision page), `report/`,
`catalog/registry.json` (new asset `credit_debt_by_site`; `ws17_credit` now
lists its own three files).

### Back-test of the on-time base rates with named projects (WORKPLAN row 39; 2026-12-18)

Question: do the on-time base rates of row 36 hold for named projects? Of
the named US AI-campus phases that had a first-power date in 2026 (and some
in 2025) at the end of the year before, how much switched on in that year,
by the evidence grade that each phase had then?

Answer [E]: the rates hold for grade 1 when the builders are weighted as in
the ledger, and they are too high for grades 2 on-site and 3. Grade 1 kept
70% of its 20 phases (80% of the MW). Hyperscalers and established
developers kept 5.5 of 6 phases; miners and neoclouds kept 66%. Grades 2
on-site and 3 kept 1 of 7 phases, and none of the 6 that were due in 2026;
four of the 7 are first projects of new companies. With a prior at the
row-36 mid rates (the weight of 6 phases) and grade 1 weighted by the
builders of the ledger, 2027 gets 19.65 GW (mid 21.1 GW) and 2028 gets
33.1 GW (mid 33.9 GW). We keep the mid rates and add the back-test as a
case, `backtest`, beside them. The mid for grades 2 on-site and 3 moves if
the re-score of January 2027 keeps the back-test below it.

| Grade at the anchor | Phases | On time (count) | 90% interval | On time (MW) | Mid rate | Back-test rate |
|---|---|---|---|---|---|---|
| 1 | 20 | 70% | 52-84% | 80% | 0.90 | 0.86 in 2027, 0.91 in 2028 |
| 2 on-site | 3 | 0% | 0-44% | 0% | 0.70 | 0.47 |
| 3 | 4 | 25% | 5-65% | 10% | 0.50 | 0.40 |
| 4 | none | - | - | - | 0.35 | 0.28 (grade 3 x 0.7) |
| 2 on the grid | none | - | - | - | 1.00 | 1.00 (not tested) |

Carry-in (the part of the late power that arrives within 12 months): 0.70
at the mid; 0.70 in the back-test (by grade, after the prior: grade 1 0.77,
grade 2 on-site 0.63, grades 3 and 4 0.69, weighted by the 2027 slip).

| Case `backtest` against the mid (reconciled chip mix) | Mid rates | Back-test rates |
|---|---|---|
| Power switched on in 2027 / 2028, GW | 21.13 / 33.94 | 19.65 / 33.12 |
| Chips are the limit in 2027 / 2028 | 15% / 70% | 8% / 68% |
| Idle chips at the end of 2027, GW (median) | 12.0 | 13.9 |
| Idle-chip cost in 2027 / 2028, $B (mean) | 61.45 / 76.85 | 67.76 / 88.26 |
| Named AI debt late in 2027 / 2028, $B | 9.4 / 13.0 | 12.0 / 13.7 |
| A year of interest on the late debt in 2027, $B | 0.65 | 0.82 |

Variants, 2027 / 2028 GW [E]: grade 1 not weighted by builder 18.79 /
32.7; prior with the weight of 3 phases 19.07 / 32.74, of 12 phases 20.17 /
33.45; no prior (raw shares) 17.59 / 31.81; without Joule (its date at the
anchor is not certain) 20.14 / 33.63; the grid part of grade 3 at the mid
20.2 / 33.13; the three open phases all late 19.54 / 33.23, all on time
19.79 / 32.99.

Method: a phase is in the test if, at the end of the year before its due
year (the anchor), an owner, developer, tenant or tracker gave it first
power in the due year. It gets the grade that the rules of the site ledger
give it at the anchor. We score the share of each phase that is switched on
by 31 December of the due year, the share switched on (or still dated and
being built) within the next 12 months, and the rest. A phase that is not
finished at 18 December, but that its owner still dates to the fourth
quarter, gets a split [E]. Intervals are Jeffreys intervals. The posterior
is (mid x n0 + on-time phases) / (n0 + phases). Grade 1 is the posterior of
each builder weighted by that builder's share of the ledger's grade-1 MW in
2027 and 2028 (hyperscalers 35% and 64%, developers 39% and 35%, miners and
neoclouds 22% and 1%, new entrants 4% and 0%). Power uses the formula of
`sites/arrival_rates.py`. 13 projects are left out, each with its reason in
the input (no dated promise for the site, a date moved before the anchor, a
hookup and not a data-center phase, and so on).

Limits: 27 phases is a small sample. The grade-2 on-site sample (Frontier,
Poolside, Jupiter) is not like the ledger's 2027 grade 2 on-site (mostly
Williams's plants for Meta). The grade-3 sample is on-site plants of new
companies, while 67% of the ledger's 2027 grade 3 is grid load (the variant
with the grid part at the mid gives 20.2 GW). Three phases are open at
2026-12-18 (TeraWulf CB-4, Cipher Barber Lake, IREN Horizons 2-4). Joule's
date at the anchor is not certain. Outcomes come from company releases and
press, mostly through search results [F, secondary]. The ledger still holds
300 MW at Lordstown for 2027; the pilot there did not switch on, and taking
it out would cut 0.17-0.19 GW at the mid rates (WORKPLAN row 39 (b)).

How to run: `python3 -I sites/ontime_backtest.py` (under a second), after
`sites/site_ledger.py`; then `sites/arrival_rates.py` (about 56 seconds),
`sites/site_ledger.py` again, `supply/credit/build_credit.py` (about 69
seconds) and `supply/credit/debt_by_site.py`; then the report and the
catalog. The script checks its Beta functions, the builder sums against the
ledger, every source id in the input (each URL once) and that the row-36 mid
rates give the stored mid power.

Files: `sites/inputs/ontime_backtest.json` (new, hand-kept: edit the text,
do not re-dump), `sites/ontime_backtest.py` (new),
`sites/out/ontime_backtest.json` (new), `sites/arrival_rates.py` (the case
`backtest`, with its own grade-1 rate for 2028),
`sites/inputs/arrival_base_rates.json` (the case), `sites/site_ledger.py`
(a paragraph in section 7e), `supply/credit/debt_by_site.py` (the case, and
`interest_on_late_debt_backtest_b`), `supply/credit/out/credit_balance.json`
and `supply/credit/out/debt_by_site.json` (the case),
`docgen/gen_summary_report.py` (sentences in the call, "What it means", the
decision page, the test against outside reports and the site check),
`report/`, `catalog/registry.json` (new asset `sites_ontime_backtest`; model
map "v4.11 + back-test").

### The doc checked against model v4.11 (WORKPLAN row 40; 2026-12-18)

[I] No conclusion moves, and no model input or output changed. The
current-state text of the doc's main tab and supply tab still had some
numbers from older runs. They now match `model/results/gap_results_v4.json`
and `supply/credit/out/credit_balance.json`, with the old value shown as
"(was ...)". The main tab's twenty-eighth What-changed section lists each
correction. The largest are:

- On-site overbuild 1.39-1.44x by plant mix (WS16), not a flat 1.5x: 2027
  power is 28.8 GW (not 28.5), and on-site load is 8.5 and 14.5 GW in 2027
  and 2028 (not 8 and 14).
- On-site nameplate in 2029 and 2030 is 23.0 and 22.9 GW (WS20), not 26 and
  30. The 2026-2030 power path is 173 GW switched on and 181 GW usable
  (P50 of the sum), not the 190 and 183 GW of model v4.2.
- The cost of idle capacity is $48B in 2029 and $57B in 2030 (mean; P90
  $88B, $92B and $111B in 2028-2030), not $50B and $62B, after the
  order-deferral rule of 2026-12-18. Power capex for 2026-2030 is about
  $500B, not $525B.
- Named-site adds in 2028: MISO 5.6 GW and PJM 2.2 GW, not 6.7 and 1.1
  (New Carlisle is in PJM).

The reconciliation, rent and database tabs, the summary report and this
README had no stale value outside dated records. Dated sections (here and
in the doc) keep the numbers of their own run.

### Oracle's 10-Q for the quarter to 30 November 2026 (WORKPLAN row 25 (a2); checked 2026-12-18)

[F, secondary] Leases that Oracle signed but that have not started: $263B at
30 November, against $288B at 31 August (15-19-year terms, starting in
fiscal 2027 to 2029). Contracted backlog (RPO): $638B, against $664B at 31
August and $523B a year before; the 10-Q says backlog was cut for contracts
that Oracle canceled or will not serve. sec.gov refuses plain requests
here, so the 10-Q was read from search extracts; three secondary sources give
the same $263B.

[I] Part of the $25B fall is leases that started in the quarter (they move
onto the balance sheet), so it does not mean that Oracle owes less. The
split is in the 10-Q's lease note, which we could not open. The credit
view's trigger for Oracle (leases not yet started above $300B with no
matching OpenAI prepayment) is further away. No number in the model moves:
the lease amount is a text exposure in the credit model, not an input.

Files: `supply/credit/inputs/credit_inputs.json` (text only: two exposures,
two basis notes and the source `oracle_q2fy27_10q`),
`supply/credit/out/credit_balance.json` (the exposure text),
`docgen/gen_summary_report.py` (the watch list and the catalyst row) and
`report/`.

### The main tab's change log moved to the end (WORKPLAN row 41; 2026-12-18)

The 31 dated "What changed" sections of the main tab (154 blocks, about half
of the tab) sat between the Bottom line and the analysis. They now sit, in the
same order, at the end of the tab under "Change log, newest first", and a line
under the date line links to them. The tab now reads: Decision page, Bottom
line, then the analysis (chips side, power side, the gap by year, sites,
bottlenecks, government data, credit, signposts, CIO key, method), then the
change log. No number changed; a markdown export before and after shows the
moved text unchanged. New dated sections go at the top of the log.

### The main tab, easier to read (WORKPLAN row 42; 2026-12-18)

The Decision page now opens with a table, "The call in numbers": for each
year of 2026-2030, the chips that can fill US sites, the power switched on, the
usable power, the gap, and the chance that chips are the limit on three bases
(the base model; the model's own weights; outside views weighted in); for
2027-2028, the power at on-time base rates and the break-evens. Each cell comes
from `model/results/gap_results_v4.json`, `recon/out/recon.json` or
`sites/out/arrival_base_rates.json`; `docgen/check_call_table.py` checks the
table against those files. The Bottom line's longest paragraph (993
words) is now a lead and nine topic bullets, and the two long signpost bullets
are grouped by theme. No number changed. The summary report (HTML and PDF)
has the same table on its Decision page, built from the same files
(`call_table()` in `docgen/gen_summary_report.py`).

### The main tab, second pass (WORKPLAN row 43; 2026-12-18)

The Decision page's three long paragraphs ("The call", "What it means",
"Conviction") and the Bottom line's long blocks (the weights after the test,
the credit items, the two conviction paragraphs) are now a lead and bullets.
The conviction block now leads with the view after the test against outside
reports, then gives the base model's reasons. No number changed, with three
additions for clarity: the 12.0 GW of chips that wait at the end of 2027 at
on-time base rates is in our chip path (12.4 GW on the reconciled chip mix
that the credit model uses); the Project Jupiter loan's $9.0B of late debt is
$2.2B in 2027 and $6.8B in 2028; and the 2027 binding shares at the 70/30
weights now show their rounding edge (64.5% chips, 35.5% power, 32.5% money;
were shown as 65%, 35% and 33%) in the main and supply tabs, the audit input
(`catalog/audit_inputs_2027_2028.json`) and the summary report (`pce` in
`docgen/gen_summary_report.py`).

The summary report's Decision page has the same form: "The call", "What it
means" and "Conviction" are a lead and bullets (`sec_decision()` in
`docgen/gen_summary_report.py`), and the conviction bullets give the
break-even where they said "that bar" (25.1 GW for 2027; 26.8-27.9 GW for
2028). A diff of the number tokens on the page before and after found no
number lost or added, apart from the 2028 break-even that is now written out.

### The main tab, third pass (WORKPLAN row 44; 2026-12-18)

The last long current-state blocks of the main tab are now a lead and
bullets: the Bottom line items on grid power, on-site power, chips that reach
US sites, what caps chips worldwide and 2029-2030 (which now leads with its
result); "How well 2027 and 2028 are sourced"; the binding map; the two
"Where we differ from the Street" paragraphs; the credit items for 2026,
bridges and the marginal chip dollar; and the signposts, which now give one
signpost a line. The summary report's "Where we differ" has the same form.
No number changed: the checks are a number-token diff of the tab, the change
log compared byte for byte, the chip count and `docgen/check_call_table.py`.

### What the credit market prices, against our map (WORKPLAN row 45; 2026-12-18)

`supply/credit/market_check.py` sets the reported prices of named AI credits
(`supply/credit/inputs/market_prices.json`, hand-kept, as of 2026-12-18) next
to our power map (`supply/credit/out/debt_by_site.json`) and the credit model
(`supply/credit/out/credit_balance.json`). It computes yields to maturity
(semiannual coupons; a range where the maturity month is not known) and
CDS-implied 5-year default chances (1 - exp(-5 s / (1 - R)), R = 40%; they are
risk-neutral, so they are not forecasts). It joins three pairs of instruments
with one payer each to the grades and late shares of the map, and writes
`supply/credit/out/market_check.json` and `market_check.md`.

Result [I]: the credit market prices who pays and news of trouble, not missing
power evidence. For Meta (Hyperion against El Paso) and for CoreWeave's loans
against its Meta contract (DDTL 4 against DDTL 4.5), the leg with weak power
evidence cost only 0.4-0.75 points more at issue, while our map puts 19-40
points more of its 2027-2028 dollars late at mid rates. Project Jupiter fell to
89-91 cents only after its permit and pipeline delays reached the press. Where
stress is already priced (Oracle's CDS at 385 bp, about a 27% risk-neutral
5-year default chance; CoreWeave's unsecured 2031 notes at 74-76 cents, 17-18%),
power data adds nothing. New Applied Digital site notes yield 9.6-9.8% in
December against 7.0% in June. The main tab has the section "What the market
prices, against our map", with links from the decision page, and the summary
report has a short version in section 1. The decision page of both lists the
finding as the third item of "Where we differ from the Street" ("Credit prices
the payer, not the power"). Next (row 45): fold Applied Digital's
Delta Forge 1 notes and TeraWulf's Kentucky notes into `debt_by_site.json` when
their closings are found, and look for a secondary price for El Paso and DDTL 4.5.

### Memory makers: what the Street prices, against our path (WORKPLAN row 46; 2026-12-18)

`supply/dram/street_check.py` builds Micron's earnings by fiscal year, and the
operating profit of SK hynix and Samsung memory by calendar year, from our
memory path: WS24's contract-price paths and bits, and the rent model's rent
per bit and maker split. It sets them against the Street's estimates and
Micron's share price (`supply/dram/inputs/memory_street.json`, hand-kept, 26
sources, all search results). Four cases: base; bear (TrendForce: the turn in
4Q27); makers (the shortage lasts through 2030); half (the 2028 DRAM average at
half of 2027, the size of the GF Securities and Bernstein calls). Output:
`supply/dram/out/street_check.json` and `street_check.md`.

Result [I]: through fiscal 2028 the Street and our path agree; after 2028
Micron's price carries a much deeper fall than the Street or our rent model.

- Micron fiscal 2028 EPS: base $197 (+8% on fiscal 2027), bear $162, half
  $136, makers $250, against the Street's $188-231 (consensus about $205).
  Base fiscal 2027: $182 against $163-175. The model's December quarter
  ($69.3B) is inside Micron's guide ($66.5-69.5B); its September quarter
  ($60.1B) is below the $63.6B reported, so actual prices rose faster.
- Samsung plus SK hynix: base 2027 operating profit 1,159 trillion won, 8%
  above the consensus of 1,072.9 trillion won; the consensus fits our bear case.
- At $650-727 Micron trades at 3.18-3.55x the fiscal 2028 consensus. The price
  implies a normalized EPS of about $47.5 from fiscal 2029 (range $32-75), 77%
  below the fiscal 2028 peak (63-84%). The Street's fiscal 2030 is 25-36%
  below the peak; the rent model's 2030 memory rent, on Micron's mix, is 34%
  below 2028 at P50 and 74% below at P10.
- No position from this: our 2029-2030 memory number is the rent model's rule,
  not a balance. Next (row 46 d): a memory balance for 2029-2030, fab by fab.

Update (2026-12-18, row 47). WS25 now counts 2029-2030, and the script runs to
fiscal 2030 (section "Fiscal 2029-2030" of `street_check.md`). Micron EPS in
fiscal 2030: base $151.6 (-22.9% on fiscal 2028), bear $84.4, makers $409.3,
half $87.1; the Street $131.4 (normalized) and $141 (GAAP). The implied $47.5
needs fiscal 2030 memory prices at 0.504 of our base (0.431-0.636), or
standard DRAM at about 0.285 of 3Q26. Value per share with no rent after fiscal
2030: base $610 ($496-718), bear $505, makers $957, half $477. At $678 the price
pays for EPS of $28.4 from fiscal 2031 in the base (7.3% of the fiscal 2030
rent kept). Our memory rent in 2030 against 2028, on Micron's mix: P10 -66.2%,
P50 -16.9%, P90 +47.2% (was -74.3%, -34.2%, +32.2% on the rule). Reading [I]:
the price pays for our base to fiscal 2030 and little after it. No edge, no
position.

### PJM's review of data-center load (2026-12-18), ERCOT's data-center report (2026-12-10) and the Texas PUC meeting (2026-12-17) (WORKPLAN rows 29 (a), 29 (b), 25 (b) and 34 (a); checked 2026-12-18)

Result: no change to the gap model (v4.11) or to the grid inputs. The new data
are cross-checks in `supply/grid/inputs/grid_inputs.json`
(`ws19_2029_2030.cross_checks`: `cra_pjm_dc_hybrid_20261218_gw` and
`ercot_rfi_gross_peak_gw`). `supply/grid/build_grid.py` ran again: only these
two keys are new in `supply/grid/out/grid_balance.json`. Doc: main tab,
signposts table (rev 942): the rows "PJM 2027 load forecast", "ERCOT Batch
Zero studies; MISO 2027 load forecast", "Texas PUC large-load contract" and
"Later: FERC final rule, ERCOT Batch Zero restart, Texas on-site gas permits";
the bullet "What to watch next" of the 2028 evidence section (rev 943). Supply
tab, grid section (rev 661): the signpost bullets for PJM's review and the PUC
meeting, and a source line for this check.

PJM, Load Analysis Subcommittee, 2026-12-18, item 4 [F] (plain download from
pjm.com):

- Method for the 2027 load forecast: only firm requests (an ESA or a
  construction contract, with permits) count through 2030; non-firm requests
  count only from 2031. Ramps shorter than 3 years are extended. Use reaches
  70% in year 4 (PJM saw 50-70% in more than 200 projects that started since
  2021). DQE's data-center request is out; the data-center requests of all
  other utilities are in.
- CRA's hybrid data-center forecast for PJM (slide 31): 16.2, 22.7, 29.1 and
  37.7 GW in 2027-2030 (44.6 GW in 2031). PJM's adjusted submission (slide 6,
  read from the chart, +/-1 GW): about 16.5, 23.5, 31 and 41 GW.
- Rule (Manual 19, Attachment B): if PJM's preliminary total is inside CRA's
  5-95% band, the final is the average of that total, CRA's baseline and the
  states' sum where given; if it is outside, the average of CRA's baseline and
  the states' sum.
- Next: documents from the submitters by 2027-01-08; the 2027 load forecast
  by 2027-01-15; LAS review on 2027-01-26.

Against the model [I]:

- The 2026 forecast had 15.9, 21.3, 27.4 and 38.8 GW in 2027-2030. CRA's
  hybrid is earlier, not lower: 2027-2029 are higher and 2030 is 1.1 GW lower.
  Its 2030 step is 8.6 GW (was 11.4 GW, -25%), past the 20% trigger of the
  signposts row, but the 2030 level falls only 3% (37.7-41 GW against
  38.8 GW). The January check tests the level as well as the step.
- Our PJM data-center July peak (`grid_balance.json`, P10/P50/P90): 2027
  14.0/15.6/17.2; 2028 18.2/21.3/24.4; 2029 22.3/26.8/31.6; 2030
  26.7/32.9/40.1 GW. CRA's hybrid is inside P10-P90 in every year, at about
  P70-P80. PJM's adjusted path runs from about P75 (2027) to about P90 (2030).
- Basis: PJM gives forecast load; our path is hookups after the cut for PJM's
  capacity shortfall (WS19). So a forecast above our P50 is what we expect if
  PJM keeps its view. The preview leans toward chips binding.
- Row 29's rule (cut the power-arrives worlds by 5 points if PJM accepts less
  than the model's 6.7 GW of 2027 facility power): on the preview, PJM's 2027
  step is about 4.7 GW of July peak (16.2 against 11.5 GW), above the model's
  4.3 GW, so the rule does not trigger yet.

ERCOT, Data Center State and Community Impact Report, 2026-12-10 (PUC Project
59142) [F] (plain download from ercot.com; 146 pages):

- 433 of 465 facilities answered the RFI; 429 are in the analysis. Requested
  grid demand 177.4 GW. Combined gross peak (Figure B.1.1; non-coincident,
  self-reported, not verified; ERCOT reads it as an upper bound): 25.8, 85.0,
  125.7, 154.5, 169.9 and 184.3 GW in 2027-2032. 349 facilities (about
  131 GW) ask for power by end-2028. West zone 73 GW, South 49, North 45,
  Houston 10.
- On site: about 185 GW of nameplate, of which about 93 GW is backup (71 GW
  diesel) and about 60 GW is primary (much of it solar, wind or batteries).
  Only 51 sites could carry their 2032 peak on site, and only 14 plan no net
  draw from the grid. For loads that ask for power before 2028, 64% of the
  dated on-site nameplate comes after the site first takes grid power.
  Contracted off-site power is about 24 GW (5.4 GW running).
- Context in the report: about 474 GW of large loads in ERCOT's queue (June
  2026); record peak 91.1 GW (2026-07-22); base demand about 111 GW in 2032
  before new large loads (preliminary 2026 long-term forecast); Batch Zero
  classes of September 2026: 66.4 GW base and 127.9 GW studied. Project-level
  data is posted in January 2027.

Against the model [I]: these are requests, not supply. Our ERCOT data-center
grid adds are 3.8, 4.8, 5.5 and 6.0 GW in 2027-2030 (P50; P90 6.0, 8.0, 8.5
and 9.5), about 20 GW in all. The requests are many times that, so the report
gives no reason to raise ERCOT hookups; the Batch Zero study (2027) sets what
connects. The on-site answers fit the model: our on-site line counts plant
that runs the site (turbines, engines and fuel cells), not backup (WS7, WS16,
WS20). For credit: about 131 GW asks for power by end-2028 on a grid with a
91.1 GW record peak, so most of these projects will get power later than they
plan. The credit view already carries this delay risk for Texas (WORKPLAN
row 35, the Texas-freeze test); no change.

Texas PUC open meeting, 2026-12-17: no public outcome found by 2026-12-18
10:30 UTC (two searches). Status at 28 November [F, secondary] (Foley): the
TCEQ permit pause has ended; ERCOT's pause on approvals to energize data
centers (from 2026-08-03) has no public end. ERCOT's request of 2026-12-07 to
let nine Batch Zero data centers connect (about 5 GW of peak) is in the entry
of 2026-12-17 above. The next run looks again (rows 25 (b), 29 (b), 34 (a)).

### TSMC, November 2026 sales (reported 2026-12-10; checked 2026-12-18)

Result: no change. [F, secondary] NT$561.9B in November, +63.5% on the year
and -4.3% on October's record (NT$586.9B); January-November NT$5,047.5B,
+45.3% (TSMC release via search; Focus Taiwan). October and November give
about 68% of the Q4 guide (FourWeekMBA). [I] Sales track the ramp, with no
sign that CoWoS or N3 output fell short. Analysts say the BIS remote-access
rule of 19 November could delay some orders; `supply/us_share/inputs/`
already carries that rule (WS22). The date of the Q4 results is not
confirmed (estimates: 14 or 21 January 2027); the summary report now says
"mid-January (est.)". Doc: main tab, signposts row "TSMC November sales"
(rev 944).

### On-site plant beside a grid hookup: the ERCOT survey test (WORKPLAN row 48; 2026-12-18)

Result: no change to the base of the gap model (v4.11); three cases are new
(79, was 76). In our numbers the second on-site double count is about 0.2 GW
a year. The call holds: in all three cases, the extreme bound included, chips
set the US additions with a probability above 50% in 2027 and in 2028.

The question [I]. WS16 removes one double count: a bridge site runs on-site
plant first, and a later grid hookup counts the same load again. A second
pattern is possible: a site has a grid hookup that covers its whole load, and
on-site plant runs beside it or stands by. That plant adds no peak power, but
our on-site line (maker deliveries / ob) can count it as new power.

ERCOT's survey [F] (Data Center State and Community Impact Report, 10 December
2026, filed with the PUC; 433 of 465 facilities answered, 429 analyzed;
sections B.1, B.3 and B.6, pages 33-47; plain download from ercot.com):

- Gross peak in 2032: 184.3 GW; requested grid demand: 177.4 GW (Large Loads:
  169 and 163 GW). So on-site plant serves at most 6.9 GW of peak beyond the
  grid request.
- On-site nameplate: 185 GW. By role: backup 93 GW (71 GW diesel), primary
  60 GW (56 GW of it can run in parallel with the grid), curtailment only
  2 GW, role not given 29 GW. By fuel: diesel 71, batteries 51, gas 39, solar
  and wind 22 GW. By status: 86% planning, 1% permitted, 10% under
  construction, 3% operating.
- 76 sites plan to run on-site plant as primary; 51 of them can cover their
  2032 peak with it; 14 plan no net draw from the grid. The West zone holds
  35 GW of the primary plant.
- Loads that ask for power before 2028: 42 GW of dated on-site nameplate; 64%
  comes online after energization, 35% within six months of it and 17% more
  than a year later.

The check [E] (`supply/bridge_to_grid/check_hybrid_ercot.py`, 200,000 draws,
seed 20261218; input `supply/bridge_to_grid/inputs/hybrid_check_inputs.json`,
hand-kept; output `supply/bridge_to_grid/out/hybrid_check_ercot.json`):

- Gas primary plant: 31.2 GW (29.0-33.2), or 0.169 GW per GW of gross peak.
  The redundant share (gas primary that serves no peak beyond the grid
  request, in load terms) is 0.728 (0.693-0.760).
- Upper side: every GW of our ERCOT grid adds (WS11 for 2026-2028, WS19 for
  2029-2030; P50 1.6 / 3.8 / 4.8 / 5.5 / 6.0 GW) sits at a site like the
  survey average, and its plant runs on the survey's timing (mode: 55% by the
  end of the hookup year, 80% a year later; 80% of it in our on-site line).
- The flow of the double count, P50 [P10-P90]: 2026 0.06; 2027 0.16
  [0.08-0.27]; 2028 0.22 [0.11-0.39]; 2029 0.26; 2030 0.29 GW. The sum to
  2030 is 1.0 GW [0.52-1.7]. For the US we take up to twice that (2.0 GW by
  2030), because most large on-site plants outside Texas in our list are
  islands (Project Jupiter, Meta Socrates, Monarch) or bridges that WS16
  already treats.
- Extreme bound: ERCOT's rate on every GW of US grid adds, with the same grid
  draw: 0.44 / 0.93 / 1.19 / 1.36 / 1.50 GW (P50; 2027 P10-P90 0.63-1.35),
  5.4 GW by 2030. It needs no new random numbers, so the first two cases do
  not move when it is added.
- WS16's `bridge_fast` case already adds more than the ERCOT flow in every
  year except 2027 (0.11 against 0.16 GW).

Gap-model cases (`model/gap_model_v4.py`, block 22; base unchanged; each adds
its flow to the WS16 base double count, drawn with the same Z["dc"]):

| Case | 2027 power on, GW | P(chips bind) 2027 | 2028 power on, GW | P(chips bind) 2028 |
|---|---|---|---|---|
| base | 28.8 | 0.712 | 39.8 | 0.924 |
| `hybrid_ercot` | 28.6 | 0.702 | 39.6 | 0.920 |
| `hybrid_us_x2` | 28.5 | 0.691 | 39.3 | 0.915 |
| `hybrid_us_flat` (extreme bound) | 27.8 | 0.653 | 38.6 | 0.900 |

- Audit (`catalog/out/audit_2027_2028.md`): the three cases join the on-site
  row. Chips set the US additions with a probability above 50% in 70 of 79
  cases for 2027 and in 76 of 79 for 2028 (was 67 of 76 and 73 of 76); 62 and
  49 cases are within 2 GW of the base gap (was 59 and 46).
- Why it is small [I]: our ERCOT grid line adds only 3.8-6.0 GW a year (P50)
  against 177 GW of requests, and most of the plant in our on-site line sits
  at islands (Vantage Frontier, Kilby, Project Jupiter, Meta Socrates) or at
  bridges.
- What the survey shows [I]: counts of on-site nameplate overstate new power
  (at Texas grid sites half of it is backup, and the primary plant serves at
  most 6.9 GW of 2032 peak beyond the grid request). Most near-term Texas
  sites plan the grid first (64% of the dated plant comes after the hookup),
  so on-site plant cannot quickly take the place of a long ERCOT pause. That
  supports the Texas-freeze case (`sites/texas_freeze.py`).

A fix on the way: `docgen/gen_db_tab.py` said that power limits 2028 in one
case only. The audit has three such cases since the outside-report cases of
17 December (`recon_power_17gw_pace`, `recon_power_25gw_pace`,
`supply_delivers`); the script now takes the count and the names from the
audit. `recon/build_recon.py` ran again after the gap model; its outputs did
not change.

Doc: supply tab, section "Check of 18 December 2026: on-site plant beside a
grid hookup" after WS16 (rev 664); main tab, a paragraph after the on-site
paragraph, the risk bullet on bridge sites, the direction bullet and the
thirty-first change-log entry (rev 951); database tab, the counts, the 2028
power-limited cases and the update of 2026-12-18 (rev 108; commit 0360425);
summary report, the Power item of the method.

### NERC's dated forecasts against the regional grid numbers (WORKPLAN row 49; 2026-12-18)

Result: no change to the base of the gap model (v4.11), to its 79 cases or to
the evidence grades. NERC's forecasts of peak demand by area leave room for
the 2027 grid number of every region. In SERC, SPP and the West, which have
no dated document for data-center load, the 2027 grid numbers need 59% of
NERC's growth in all loads. A bear case (data centers are only half of that
growth) cuts 2027 power by 1.0 GW, and the call holds.

The question [I]. The 2027 grid line rests on utility documents with a year
in PJM and ERCOT and on named sites in MISO and NY/NE. In SERC, SPP and the
West (6.4 GW of the 2027 grid median) the documents have no year; in 2028
SERC has one (Georgia Power). We could not get the utility filings by year:
the Georgia PSC refused automated requests before; aps.com, nvenergy.com,
efis.psc.mo.gov and wecc.org are not on this session's network allowlist;
and www.ferc.gov (FERC Form 714) returned HTTP 403 to a plain request
(`data/ferc714_20261218/` holds only that page; not used). NERC's forecasts
are the official numbers with a year for every area, so we test against them.

Sources [F] (plain downloads; the three PDFs in `data/nerc_ltra_20261218/`,
the article in `data/utilitydive_20261218/`):

- NERC, 2025 Long-Term Reliability Assessment (published 2026-01-29): the
  "Demand, Resources, and Reserve Margins" table of each assessment area,
  total internal demand 2026-2035, from the areas' own forecasts of 2025.
  https://www.nerc.com/globalassets/our-work/assessments/nerc_ltra_2025.pdf
- NERC, 2026 Summer Reliability Assessment (May 2026) and 2026-2027 Winter
  Reliability Assessment (November 2026): demand and resource tables.
  https://www.nerc.com/globalassets/our-work/assessments/nerc_sra_2026.pdf
  https://www.nerc.com/globalassets/programs/rapa/ra/2026-2027_wra.pdf
- Utility Dive, 2026-01-30 [F, secondary]: NERC's ten-year summer peak
  forecast grows by 224 GW; "New data centers account for most of the
  projected increase."
  https://www.utilitydive.com/news/nerc-10-year-peak-demand-forecast-jumps-24-on-new-data-center-loads/810955/

The check [E] (`sites/nerc_check.py`; input
`sites/inputs/nerc_area_forecasts.json`, hand-kept; output
`sites/out/nerc_check.json`):

- Growth in calendar 2027 for a summer area: half of the summer 2028 peak
  less the summer 2026 peak (the mean of the two increases that bracket the
  year); for WECC-Northwest (a winter peak), the 2027/28 winter less the
  2026/27 winter. Capacity = growth / peak use (0.75; 0.65-0.85 for the
  range), the model's own conversion of PJM's filings. Share needed = the
  model's grid number x 0.75 / NERC's growth.
- Areas: SERC = Central, East and Southeast; WECC = Basin, Northwest, Rocky
  Mountain and Southwest; NY/NE = New York and New England. Florida and
  California are left out (no AI campus in our lists); with them, SERC needs
  52% and WECC 36%.

| Region | Model 2027 grid, GW (P10 / P50 / P90) | Evidence for data-center load | NERC's 2027 growth as capacity, GW | Share needed at P50 | at P90 |
|---|---|---|---|---|---|
| PJM | 4.8 / 6.7 / 8.8 | document with a year | 7.4 | 91% | 120% |
| ERCOT | 2.0 / 3.8 / 6.0 | document with a year | 17.9 | 21% | 33% |
| MISO | 1.8 / 3.0 / 4.8 | named sites | 6.0 | 50% | 81% |
| SERC | 1.6 / 2.8 / 4.4 | document with no year | 4.8 | 58% | 91% |
| WECC | 1.2 / 2.2 / 3.5 | document with no year | 3.9 | 57% | 90% |
| SPP | 0.8 / 1.4 / 2.3 | document with no year | 2.1 | 65% | 107% |
| NY/NE | 0.1 / 0.2 / 0.5 | named sites | 0.4 | 45% | 112% |
| All seven | 20.1 (sum of P50s) | | 42.5 | 47% | |

- In 2028 the seven regions need 60% (24.7 GW against 40.9 GW), and SPP and
  the West (SERC has a year for 2028) need 65%.
- PJM calibration [E]: NERC's PJM growth in 2027 is 5,522 MW. The data-center
  July peak of PJM's 2025 forecast, which NERC's numbers rest on, grows by
  5,411 MW (98%). The utilities' filings of 2026-09-29 grow by 7,281-7,860 MW
  (1.32-1.42 times NERC). Thus NERC's forecast is a low bar where data
  centers grow fast: it can show that a regional number is too high, not
  that it is too low.
- The data-center part [E]: from NERC's area text (SERC-Southeast 0.9,
  Georgia Power's growth is nearly all data centers; SERC-East 0.247, its
  large-load adjustment; SERC-Central 0, data centers are sensitivities and
  not in its base forecast; the WECC areas, large-load additions through 2035
  as a share of growth, times 0.8 from WECC's large-load risk assessment of
  2025, F2). Data centers are 61% of SERC's 2027 growth (3.0 GW as capacity)
  and 60% of the West's (2.3 GW). The model's 2027 numbers are 95% of these
  parts. In 2028 the SERC number is 124% of its part, but SERC has a year for
  2028. NERC gives no data-center split for SPP (its new requests include
  data centers, pipelines, oil and gas, irrigation, industry and crypto).
- Freshness [F]: NERC's winter forecasts for 2026/27 are above those for the
  winter before by 4.9% in SERC, 6.0% in the West (14.6% in WECC-Southwest)
  and 3.7% in SPP. The summer 2026 assessment (May) is 1.9 GW above the
  January forecast in SERC and 0.7 GW above in the West, but 0.36 GW below in
  SPP, 2.6 GW below in PJM and 11.4 GW below in ERCOT. NERC says that changes
  in models and methods also move these numbers.

Bear case [E]: in SERC, SPP and the West, data centers are only 50% of NERC's
growth, and the model's median above that cap is cut: 2027 SERC 0.39, SPP
0.33 and WECC 0.26 GW (0.985 GW); 2028 SPP 0.585 and WECC 0.485 GW (1.07 GW;
SERC has a year for 2028). The cut runs as a grid multiplier (0.9515 in 2027,
0.9575 in 2028) on the gap model's own draws in all 20 worlds of the
reconciliation, as `sites/texas_freeze.py` does; the base gives the stored
chances. This case is harder than NERC's own reading: NERC says new data
centers are most of its ten-year growth for the whole bulk system.

| Case | 2027 power on, GW | P(chips bind) 2027: base / inside view / reconciled | 2028 power on, GW | P(chips bind) 2028: base / inside view / reconciled |
|---|---|---|---|---|
| base | 28.8 | 0.712 / 0.645 / 0.458 | 39.8 | 0.924 / 0.898 / 0.569 |
| `nerc_dc_half` | 27.8 | 0.650 / 0.582 / 0.407 | 38.7 | 0.910 / 0.882 / 0.549 |

- 2027 power stays above the break-even of 25.1 GW (`sites/out/site_ledger.json`,
  `evidence_2027.breakeven`).
- Grades [I]: no change. SERC, SPP and the West stay in grade 3: NERC's
  forecast has a year, but it counts all loads, it does not name data-center
  load and it is not a contract.
- Audit: the grid row of `catalog/out/audit_2027_2028.md` lists the check
  (asset `sites_nerc_check`); the case count stays 79, because the bear case
  runs outside the gap model.

A fix on the same day: `recon/inputs/outside_reports.json` gave NERC's 2025
assessment (entry `nerc_ltra_2025`) as a search summary with the POWER
magazine URL. It now points to the NERC PDF, read in full (label [F]); NERC's
executive summary (p. 8) gives the 224 GW of ten-year growth and the 132 GW
of the 2024 report that the recon's revision path uses. `recon/build_recon.py`
ran again: only the source counts moved (13 [F] and 44 [F, secondary], was 12
and 45); the summary report and the reconciliation tab show them. The same
page says that new data centers account for most of the projected increase
in North American demand over ten years, so the bear case now cites NERC [F],
with Utility Dive as a second source.

Doc: supply tab, the sub-section "A dated check for 2027: NERC's forecasts by
area" in the grid section and a signpost (rev 665); database tab, the asset
row, a known gap and the update of 2026-12-18 (rev 109); main tab, the 2027
conviction bullet, a row in the signposts table and the thirty-second
change-log entry (rev 954). Summary report: a sentence in the site check and
a catalysts row (NERC's 2026 assessment).

Files: `sites/inputs/nerc_area_forecasts.json` (new, hand-kept: edit the
text, do not re-dump), `sites/nerc_check.py` (new), `sites/out/nerc_check.json`
(new), `sites/site_ledger.py` (section 3d and a sentence in the analyst's
reading), `report/site_ledger_2027.html`, `docgen/gen_summary_report.py`,
`report/`, `catalog/registry.json` (new asset `sites_nerc_check`),
`catalog/audit_inputs_2027_2028.json` (the grid row), `catalog/out/`.

How to run: `python3 -I sites/nerc_check.py` (about 59 seconds) after the gap
model and `recon/build_recon.py`; then `sites/site_ledger.py` and the summary
report. Next: NERC's 2026 assessment (December 2026 to January 2027,
estimated; WORKPLAN row 49 (a)).

### On-site rows with no permit or date, 2027 and 2028 (WORKPLAN row 33 (b) and (d); 2026-12-18)

Result: one class moves. The Texas air regulator (TCEQ) is reviewing an air
permit for the gas plant of Nexus Hubbard, so that row moves from P5 (no
permit record) to P4 (permit pending) in 2027 and 2028, thus from grade 4 to
grade 3. The other rows that row 33 (b) names stay P5: each has dated orders
or a dated plan, but no tenant and no permit that we could find. The gap
model, its cases, the weights and the call do not change. On-time 2027 power
at the mid rates rises by 0.03 GW, to 21.16 GW (shown as 21.2 GW; was 21.13
GW, shown as 21.1 GW).

Grades [E] (`sites/out/site_ledger.json`, `evidence_2027` and `evidence_2028`):

| Year | Grade 3, GW (share) | Grade 4, GW (share) | Grades 1 and 2, GW (share) |
|---|---|---|---|
| 2027 | 8.42 (29.2%; was 8.22, 28.5%) | 3.94 (13.7%; was 4.14, 14.4%) | 16.44 (57%; no change) |
| 2028 | 9.56 (24.0%; was 9.30, 23.4%) | 8.10 (20.3%; was 8.35, 21.0%) | 22.14 (56%; no change) |

- On-site list, 2027: P4 2,706 MW, 21.1% of the nameplate (was 2,406 MW,
  18.7%); P5 5,354 MW, 41.7% (was 5,654 MW, 44.0%). 2028: P4 3,407 MW (was
  3,007 MW); P5 10,520 MW, 46.8% (was 10,920 MW, 48.6%).
- Pending permits (permit records of class P4): 6.04 GW of nameplate (was
  5.42 GW).
- Texas, 2028 on-site: grade 3 1.29 GW and grade 4 0.26 GW (was 1.04 and
  0.52 GW). The Texas-freeze cases do not change.

Search results by row (one search batch; [F] for a company release, [F,
secondary] for the rest; each row's text and sources are in
`sites/inputs/onsite_permits.json`):

- Nexus Hubbard, Hill County, TX (0.3 GW of 2027 nameplate, 0.4 GW of 2028;
  P5 to P4) [F, secondary]: a public comment period on the air permit ran from
  2026-09-24 to 2026-10-23, and the permit is not on Public Citizen's list of
  the data-center permits that TCEQ issued after its halt (November 2026).
  Baxtel shows the permit as pending. A filing lists 30 Everllence 18V51/60G
  engines of 20.4 MW (612 MW) and diesel generators. The first phase is
  500-612 MW; no tenant is named. New permit record `nexus` (612 MW, status
  pending). The full plan (7.2 GW) is a note, not in the model.
- Wartsila US (0.8 / 0.9 GW; stays P5) [F]: the four US orders of 2026 that
  serve data centers date operation to 2028 or later: 412 MW in Ohio (early
  2028), a 429 MW utility plant (late 2028 to early 2029), 282 MW for an
  independent producer (deliveries 2028, full operation 2029) and Liberty
  Energy's order (deliveries 2029-2030). No order with a 2027 date was found,
  thus the 0.8 GW in 2027 rests on earlier orders with no public date [I].
- Liberty / PowerBridge (0.15 / 0.4 GW; stays P5) [F]: a joint venture of
  July 2026 for a 2 GW West Texas campus; the first phase of about 300 MW
  expects first power in the fourth quarter of 2027; Bergen delivers more than
  500 MW from the second half of 2027. No tenant, no permit.
- Crusoe / Bergen (0.35 / 0.2 GW; stays P5) [F]: about 750 MW (438 MW firm,
  310 MW letter of intent) for more than one site, phased through 2027; no
  site is named.
- E-Finity / Bergen (0.3 / 0.1 GW; stays P5) [F, secondary]: one islanded
  400 MW plant (36 engines) at an East Coast site with no name; first engines
  shipped in December 2025; up to 400 MW in the first quarter of 2027 (reports
  of 2025); no report in 2026 and no permit. The row text said "engine orders
  for more than one site"; it is corrected.
- Microsoft other BTM (0.4 / 1.0 GW; stays P5) [F]: Crusoe's 900 MW Abilene
  campus for Microsoft (2026-03-27) is the Crusoe Abilene expansion row, so
  this row must not count it. If SemiAnalysis's "more than 2 GW through
  leases" includes Abilene, the other leases are more than 1.1 GW, against
  1.4 GW in this row for 2027 and 2028 [I].
- Google Wyoming, J-class (0 / 0.21 GW; stays P3) [F, secondary]: Tallgrass
  has not dated first power. Installation of the first M501JAC was to start as
  early as July 2026 (Tallgrass and Mitsubishi Power), and one report expects
  the first phase to run in 2027. The 0.21 GW in 2028 is plausible; the note
  of row 33 (a) that it can move to 2029 is withdrawn [I].
- Row 33 (d) and other checks: still no Wyoming air permit for AEP's fuel
  cells and no permit for xAI's Doosan units. Project Jupiter: no decision
  found after the hearing of 2026-12-07 (stays P4). Crusoe Abilene: permit
  182126 is still a draft, and a separate application (182267, Abilene Data
  Center Campus Master Association) exists; the row already holds this.
  Anthropic: a 710 MW plant has a pending air permit and the sites are not
  public (stays P4). Public Citizen lists SpaceX's Boca Chica plant among the
  November 2026 approvals; whether that covers the fuel cells was not found.

On-time base rates [E] (`sites/out/arrival_base_rates.json`; the back-test in
`sites/out/ontime_backtest.json`; the rates themselves do not change, only the
grade mix):

| Case | 2027 power, GW | 2028 power, GW |
|---|---|---|
| mid | 21.16 (was 21.13) | 33.96 (was 33.94) |
| low | 17.66 (was 17.64) | 28.49 (was 28.47) |
| high | 23.80 (was 23.77) | 36.58 (was 36.57) |
| back-test | 19.67 (was 19.65) | 33.14 (was 33.12) |

- Chance that chips are the limit at base rates, 2027: 0.152 (was 0.150),
  back-test 0.084 (was 0.083); 2028 does not change (0.696; back-test 0.676).
- Idle chips at the end of the year (median, mid rates): 12.0 GW in 2027 (no
  change) and 4.1 GW in 2028 (was 4.2 GW); back-test 13.8 and 6.5 GW (was 13.9
  and 6.6 GW).
- Credit (`supply/credit/out/credit_balance.json`, `views.base_rates`): the
  mean idle-chip cost is $61.37B in 2027 and $76.65B in 2028 at the mid rates
  (was $61.45B and $76.85B), and $67.59B and $87.95B at the back-test rates
  (was $67.76B and $88.26B). P10-P90 of idle chips at the end of 2027:
  1.8-21.7 GW (was 1.8-21.8). The IG four's P50 cost in 2027 is $25.74B (was
  $25.76B). The labs' SPVs at the back-test rates: 12.9% of 2027 capex (was
  13.0%). In `supply/credit/out/debt_by_site.json` only the idle-chip cost
  moves; the late named debt does not change ($9.4B and $13.0B at the mid
  rates). The rent and audit outputs do not change.

Two flags for row 33 (c) and the turbine review of row 26 [I]: (1) the 0.8 GW
of Wartsila nameplate in 2027 has no order with a 2027 date; (2) the
Microsoft other row may double count up to 0.3 GW with the Crusoe Abilene
row. Bear case: if both are right and all of it falls in 2027, the 2027
on-site line is too high by up to 1.1 GW of nameplate, about 0.7 GW of power
(at the ledger's ratio of load to list nameplate, 0.66), so 2027 power is
about 28.1 GW, still above the break-even of 25.1 GW. That is a smaller cut
than the NERC bear case of row 49 (1.0 GW). The inputs stay until the model
run of row 26, because the project list sits in
`supply/turbines/inputs/turbines_inputs.json`.

Doc: main tab (the decision lines, the call table, the credit bullets and the
conviction text, with "(was ...)"; the thirty-third change-log entry; rev
973), reconciliation tab (rev 93), supply tab (the credit view at base rates,
its table and the back-test section; rev 675), rent tab (rev 42), database
tab (the `sites_evidence_2027` row; rev 111). `docgen/check_call_table.py`
gives "bad 0". Summary report: the base-rate numbers and the on-site permit
share ("21% waits for a permit"; was 19%).

Files: `sites/inputs/onsite_permits.json` (hand-kept: seven row texts, the new
permit record `nexus`, the Wyoming record `cheyenne`, two notes),
`sites/out/site_ledger.json` and `.tsv`, `sites/out/arrival_base_rates.json`,
`sites/out/ontime_backtest.json`, `report/site_ledger_2027.html`,
`supply/credit/out/credit_balance.json`, `supply/credit/out/debt_by_site.json`,
`catalog/registry.json` (22 on-site plants), `catalog/out/`, `report/`. No
code changes.

How to run: `sites/site_ledger.py`, `sites/ontime_backtest.py`,
`sites/arrival_rates.py` (about 50 seconds), the ledger again,
`supply/credit/build_credit.py` (about 66 seconds),
`supply/credit/debt_by_site.py`, the catalog, rent, the catalog again, the
audit, `docgen/gen_db_tab.py` and the summary report. No gap-model run: the
on-site model inputs do not change. Next: row 33 (c) with row 26 (from
2027-01-14); row 33 (e), the TCEQ decision on Nexus Hubbard, with the Abilene
and Jupiter check of row 29 (from 2026-12-22).

### Rystad Energy's outlooks in the reconciliation (WP29; 2026-12-18)

Result [I]: Rystad's risked path agrees with our 2027-2028 power and not with
our 2029-2030 pace. Four outside medians move. The gap model, the weights, the
20 worlds and the call do not change.

What Rystad says [F, secondary] (search summaries and press reports; Rystad's
pages are not on this session's allowlist, so we did not read them):

- Outlook of 2026-12-09, "Looking ahead: Energy predictions for 2027": more
  than 30 GW of US data-center capacity comes online in 2027, and nearly 95% of
  it is under construction; about 10 GW is in PJM; 85% depends on the grid;
  about 30% of the pipeline is at high risk of delay; moratoriums delay 2-3 GW
  if they end in 2027 and about 12 GW if they run into 2028.
- Note of 2026-11-20, "Blue wave likely to change terms of US data center
  growth, but not the pace": 300 GW announced for 2027-2030 (77% in states with
  a Democratic governor); 121 GW after Rystad's risk cuts, of which about 49 GW
  is in 2029-2030 (of 191 GW planned for those years); about half of the
  capacity planned for 2027-2028 is under construction or roofed, and 16% still
  needs approval; a Texas pause delays about 3 GW in the base case and more
  than 10 GW if it lasts one more year; slow building moves nearly a third of
  the 2027-2028 capacity past its year.

On our basis [I] (Rystad does not state IT or facility power, so the factor is
1.0 to 1.2, as if IT; for the multi-year tests our 2026, 14.7 GW, is added and
only Rystad's part gets the factor):

| Datapoint | Test | As published | On our basis, GW | Grade |
|---|---|---|---|---|
| rystad_2027 | power_2027 | more than 30 GW | 30.0-36.0 | B |
| rystad_2028 | power_2028 | about 42 GW (121 - 49 - 30) [I] | 42.0-50.4 | C |
| rystad_2026_2028 | power_2026_2028 | about 72 GW (121 - 49) + our 2026 | 86.7-101.1 | C |
| rystad_5y | power_5y | 121 GW + our 2026 | 135.7-159.9 | B |

Tests (`recon/out/recon.json`):

| Test | Outside median, GW | Ours, GW | Ours against the median | Sources |
|---|---|---|---|---|
| power_2027 | 28.0 (was 26.5) | 28.8 | +3%, within 10% (was +9%) | 4 (was 3) |
| power_2028 | 49.1 (was 52.0) | 39.8 | -19% (was -23%) | 4 (was 3) |
| power_2026_2028 | 93.9 (was 85.5) | 83.7 | -11%, inside the range (was -2%, within 10%) | 3 (was 2) |
| power_5y | 97.9 (was 94.5) | 173.3 | +77% (was +83%) | 8 (was 7) |

- The database: 72 figures (was 68), 59 sources (was 57; 13 [F] and 46 [F,
  secondary], was 13 and 44) and 45 evidence items (was 42). Verdicts: 6
  within 10% of the outside median (was 7), 14 at 10-35% (was 13), 2 outliers.
- The five-year gap to the outside median is 75.4 GW (was 78.8 GW): grid 25.2
  GW (33%), on-site power 39.6 GW (53%), the rest 10.6 GW (14%; was 14.0 GW).
  The grid and on-site medians do not move.
- Our five-year power is now 8% above the highest outside view other than
  SemiAnalysis (Rystad read as IT; was 40% above Goldman Sachs).
- P(chips bind) does not change: 0.712 and 0.924 in the base, 0.458 and 0.569
  reconciled.

What it means [I]:

- Rystad's 2027-2028 (about 72 GW) is 5% above our 68.6 GW, and its 2027
  (more than 30 GW) is above our 28.8 GW. A second bottom-up count supports our
  path through 2028. The 72 GW is 66% of the about 109 GW planned for
  2027-2028, which agrees with Rystad's own view that nearly a third slips.
- Rystad keeps only about 49 GW for 2029-2030 (49-59 GW on our basis), against
  our 88.8 GW. Our 2029-2030 pace, mostly on-site power, stays the weakest
  number. At Rystad's pace, most of the 37 GW of power that waits for chips at
  the end of 2030 does not appear, and 2029-2030 come close to balance.
- Bear case: Rystad's moratorium case (about 12 GW late if moratoriums run into
  2028) is about twice our Texas-freeze case (14% of 2028 power, about 5.6 GW).
  If all of it falls in 2028, 2028 power is about 28 GW, at the top of the 2028
  break-even (26.8-27.9 GW), and the 2028 call is a coin toss.
- The share of 2027 power under construction differs by source: nearly 95% at
  Rystad, about 82% at Goldman Sachs (23 of 28 GW), less than 10 of more than
  25 GW at Sightline.

Also corrected: the texts of `recon/inputs/outside_reports.json` (the verdict
and "who" texts of the four tests, and the note on the reconciled weights)
still had the base rates from before WP28 (21.1 GW and 17.6-23.8 for 2027,
24.7 GW in grades 1 to 3, 33.9 GW for 2028); they now carry 21.2 GW,
17.7-23.8, 24.9 GW and 34.0 GW. The reconciliation tab's judgment for 2028
still compared our number with an outside median of 23 GW (from before
Goldman Sachs's US note); it now reads 28.5-36.6 GW on the base rates, against
39.8 GW (ours) and 49.1 GW (outside median).

Checked and not added: the Utility Dive article of 2026-09-29 (its BNEF and
Cleanview points are in the database already or superseded); no December 2026
release of S&P / 451 Research or Grid Strategies was found.

Doc: reconciliation tab (sections 1, 3, 9, 10 and 13, the scorecard rows, the
two charts, two source rows; rev 129), main tab (the 2027 and 2028 decision
lines, the weights and conviction text, the full-test paragraph and the
thirty-fourth change-log entry; rev 984), database tab (the
`recon_outside_reports` row and an update note for WP28 and WP29; rev 112).
`docgen/check_call_table.py` gives "bad 0". Summary report: the outside
medians, the five-year gap split and the Rystad check.

Files: `recon/inputs/outside_reports.json` (hand-kept: two sources, four
datapoints, three evidence items and the texts above), `recon/out/recon.json`,
`recon/out/scorecard.md`, `catalog/registry.json` (the publishers of the recon
asset), `catalog/out/`, `report/`. No code changes.

How to run: `recon/build_recon.py` (arguments as in the run order),
`sites/nerc_check.py` (about 56 seconds; its output does not change), the
catalog, rent, the catalog again, the audit, `docgen/gen_db_tab.py` and the
summary report with its PDF. No gap-model run.

Sources [F, secondary]: Rystad Energy,
https://www.rystadenergy.com/news/energy-predictions-for-2027 and
https://www.rystadenergy.com/insights/blue-wave-likely-to-change-terms-of-us-data-center-growth-but-not-the-pace;
coverage: https://mgrid.org/2026/12/11/rystad-expects-30-gw-of-new-u-s-data-centers-in-2027-and-159-gw-of-battery-additions-worldwide/,
https://www.pv-magazine.com/2026/12/10/rystad-forecasts-159-gw-of-new-battery-storage-and-462-gw-of-solar-in-2027/,
https://www.indexbox.io/blog/rystad-energy-maps-2027-energy-outlook-renewables-batteries-and-data-center-demand/,
https://oilprice.com/Energy/Energy-General/US-Data-Center-Boom-Faces-a-New-Political-Reality.html,
https://finscans.com/news/2026/11/20/us-data-center-buildout-faces-121-gw-forecast-amid-new
and https://fourweekmba.com/ai-democratic-governors-to-lead-77-of-us-data-center-pipeline/.

### The 2027 mix: grid, hybrid and on-site (WP30; 2026-12-18)

Result [I]: Rystad's 2027 split matches our on-site power, and its extra 2027
power is in PJM. The call holds; no model input changes.

Rystad's outlook of 9 December gives two shares for 2027 [F, secondary]: about
85% of the data centers due in 2027 rely on the public grid (pv magazine USA),
and on-site generation is about a quarter of new installations (pv magazine).
The two add to 110%, so we read hybrid sites (on-site power and a grid
connection) as in both: grid only 75%, hybrid 10%, on-site only 15% [I]. In our
model the hybrid part is the bridge power at sites that later join the grid
(33% of the 2027 on-site load, `supply/bridge_to_grid/out/bridge_balance.json`).

| 2027, GW on our basis | Rystad (share x more than 30 GW, x 1.0 to 1.2) | Ours (P50) |
|---|---|---|
| All power switched on | 30.0-36.0 | 28.8 |
| Relies on the grid (grid only and hybrid) | 25.5-30.6 (85%) | 23.1 (80%) |
| ... in PJM | 10.0-12.0 | 6.7 (4.8-8.8) |
| ... outside PJM | 15.5-18.6 | 16.4 |
| On-site (hybrid and on-site only) | 7.5-9.0 (25%) | 8.5 (30%) |
| On-site only | 4.5-5.4 (15%) | 5.7 (20%) |

- On-site power agrees on that reading. Our dated documents (permits with a
  tenant and a date, and owner dates) cover 3.7-4.3 GW of the 8.5 GW of 2027
  on-site load (5.2-6.0 GW of nameplate at the 2027 overbuild of 1.40), so
  Rystad supports the part that has no document yet.
- The difference is PJM. PJM's own preview of 2026-12-18 (CRA's hybrid path:
  16.2 GW of data-center July peak in 2027 and 22.7 GW in 2028, from 11.5 GW in
  PJM's 2026 forecast for 2026) gives 6.6-8.6 GW of 2027 hookups with the
  model's conversion (mean of the July steps of 2027 and 2028 / peak use 0.85,
  0.75, 0.65). That is about 0.8 GW more than our 6.7 GW at the middle; Rystad's
  10-12 GW is above the whole range. PJM's 2027 load forecast (by 2027-01-15)
  settles it (WORKPLAN row 29 (a)).
- The call holds: the lower of each part (our grid-reliant power and Rystad's
  on-site-only power) gives 27.6 GW, 2.5 GW above the 2027 break-even of 25.1 GW.
- Bear case: if the 15% that does not rely on the grid is all of the on-site
  power (no hybrid sites), our grid hookups plus 4.5-5.4 GW give 24.8-25.7 GW,
  at the break-even. That reading does not fit Rystad's own quarter, but our
  documents (3.7-4.3 GW) cannot rule it out.
- Outside on-site shares: Goldman Sachs 13% (2026-2030; a share of new
  generation, not of load), Rystad 25% (2027), Enverus 36% (2026-2030),
  SemiAnalysis more than 50% (from 2028). Ours: 30% (2027), 37% (2028) and 33%
  (2026-2030).

Also corrected: the reconciliation tab's signpost row for on-site power still
said 50% of the five-year gap (it is 53% since WP29).

Doc: reconciliation tab (section 9: the mix paragraph, table and five bullets;
the 2027 verdict row, the on-site signpost row, the Rystad source row, the file
table and the run line of section 13; rev 133), main tab (the 2027 bullet of
the bottom line, the PJM signpost row and the thirty-fifth change-log entry;
rev 987), database tab (an update note for WP30; rev 113). `docgen/check_call_table.py`
gives "bad 0". Summary report: one sentence in the reconciliation section.

Files: `recon/inputs/outside_reports.json` (hand-kept: the block `mix_2027`),
`recon/mix_check.py` (new), `recon/out/mix_check.json` (new),
`docgen/gen_summary_report.py` (the sentence), `catalog/out/` (41 assets in 204
files), `report/`.

How to run: `python3 -I recon/mix_check.py` after `recon/build_recon.py` (it
reads the outside reports, the gap results, the bridge balance, the grid
balance and inputs, `gov/out/pjm_b9b.json` and the site ledger), then the
catalog, rent, the catalog again, the audit and the summary report with its PDF.
No gap-model run.

Sources: https://pv-magazine-usa.com/2026/12/11/rystad-forecasts-159-gw-of-new-battery-storage-and-462-gw-of-solar-in-2027/
and https://www.pv-magazine.com/2026/12/10/rystad-forecasts-159-gw-of-new-battery-storage-and-462-gw-of-solar-in-2027/
[F, secondary]; PJM Load Analysis Subcommittee, 2026-12-18, item 4,
https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2026/20261218/20261218-item-04---pjm-large-load-adjustments-2027-load-forecast-presentation.pdf [F].

### The chip chain, wafers to tokens (WP31; 2026-12-18)

Result [I]: in 2027 money, not wafers, sets how many AI chips ship. Logic,
packaging and HBM all have slack in 2027 (10%, 32% and 26% at P50). Nvidia's
2027 outlook ($671B) needs buyers' capex about 17% above what they fund now
($576B for Nvidia). The fleet's token output grows 4.9x in 2027 and falls below
2x a year by 2029. The call holds; no model input changes.

The user asked for one chain, by year, 2025-2030 (2025 and 2026 for reference):
wafers, growth by supplier, chips and HBM, vendor AI revenue, the reconciliation
with the vendors' outlooks, GW, where and when the power is ready, and tokens.
`chain/build_chain.py` builds it from the workstream outputs; only step 8 (tokens)
has new inputs.

| Step | 2027 answer (P50; P10-P90) | Label |
|---|---|---|
| 1. Wafers | Logic: 1,687k N3/N2 wafers needed with host CPUs, switches and NICs, against 1,878k TSMC starts for AI chips (90% used). Packaging: 1,575k CoWoS-class wafers needed, against 2,323k of CoWoS-class capacity for accelerators (TSMC 2,400k and Intel EMIB-T 180k, less other uses; 68% used). Memory: 582k HBM wafers a month (7.0M in the year), 24% of DRAM wafers | E |
| 2. Growth by supplier | TSMC N3/N2 starts for AI chips 2.62x; TSMC CoWoS 1.88x; HBM wafers 1.43x (SK hynix 1.33x, Samsung 1.43x, Micron 1.65x); DRAM wafers 1.13x (CXMT 1.26x) | F, secondary / E |
| 3. Chips and HBM | 14.8M accelerator packages (Nvidia 6.34M, Google 3.92M, Amazon 2.52M, other ASICs 1.31M, AMD 0.67M); 258 GB of HBM a package; 3.81 EB in the chips shipped; 4.92 EB needed with yield, spares and channel stock, against 6.62 EB made | E |
| 4. AI revenue | Nvidia data center $671B (656-689) on its outlook; Broadcom AI $137B (132-142); AMD AI GPUs $42B (41-44); HBM makers $190B inside the chip price | F, secondary / E |
| 5. Reconciliation | Buyers fund $1,030B of AI IT spend (43.3 GW); the outlooks need $1,126B (47.2 GW); the tightest physical link takes $1,102B (43.8 GW). Nvidia outlook / funded = 1.17 (P 0.889 that the outlook is above what is funded) | I |
| 6. GW | 41.1 GW of AI chips (36.3-46.2): Nvidia 24.1, custom 14.3, AMD 2.7; US 28.6 GW (74%) | E |
| 7. Power, where and when | 28.8 GW switched on in the US: grid 20.3 (PJM 6.7, ERCOT 3.8, MISO 3.0, SERC 2.8, WECC 2.2, SPP 1.4, NY/NE 0.2) and on site 8.5; 32.1 GW ready for AI chips with reused halls; P(chips are the limit) 0.71; 2.4 GW of chips still wait for power at year end | E |
| 8. Tokens | 191 quadrillion a month at today's use (109-328), 4.92x 2026 (3.84-6.30); 1,005 quadrillion at benchmark | E / I |

The chain by year (P50):

| | 2025 | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---:|---:|---:|---:|---:|---:|
| N3/N2 wafers needed (k) | - | 581 | 1,687 | 2,154 | 2,353 | 2,570 |
| CoWoS-class wafers needed (k) | - | 1,159 | 1,575 | 1,765 | 1,912 | 2,073 |
| HBM wafers a month (k) | 343 | 407 | 582 | 612 | 501 | 593 |
| Accelerator packages (M) | 8.7 | 13.3 | 14.8 | 15.6 | 17.5 | 19.6 |
| HBM in the chips shipped (EB) | 1.23 | 3.05 | 3.81 | 4.44 | 4.95 | 5.49 |
| Nvidia data center ($B) | 185 | 370 | 671 | 838 | - | - |
| AI IT spend buyers fund ($B) | - | 631 | 1,030 | 1,136 | 1,219 | 1,311 |
| Global AI chips (GW) | 13.3 | 29.7 | 41.1 | 45.9 | 49.7 | 53.9 |
| US power switched on (GW) | 12.4 | 14.7 | 28.8 | 39.8 | 43.4 | 45.4 |
| Tokens at today's use (quadrillion a month) | 6.2 | 39 | 191 | 578 | 1,114 | 2,016 |

- It ties to the workstreams. At WS2's plan the chain counts 17.99M units against
  18.72M (0.961), 4.65 EB of HBM against WS3's 4.86 EB (0.957) and 2,234k N3/N2
  wafers against WS4b's 2,234k (1.000). GW by vendor adds to the chip count in
  every year.
- Revenue against the outlooks. Nvidia's revenue per package goes from $41k
  (2025) and $52k (2026) to $91k (2027, funded) and $119k (2028, funded). In 2028
  the outlook is 1.35x what buyers fund and Broadcom's $245B needs 80% of the
  custom-chip spend at its buyers (band 45-70%; P 0.785 above the band).
- The mix moves. Custom chips pass Nvidia in GW in 2029 (23.9 GW against 22.1).
- Tokens. Benchmark tokens a second per all-in MW (InferenceMAX/InferenceX,
  Nvidia, CoreWeave): Hopper 0.1-0.55M, Blackwell 1-5.5M, Rubin 6-37M. The fleet
  is six years of vintages less idle US chips. "Today's use" = inference share x
  load x workload; Google's own token count over its TPU fleet gives 0.256
  against our 0.174 (ratio 1.47), so our level is likely low and the growth path
  is the stronger number. Demand grew 2.9x (Microsoft) to 6.7x (Google, all
  surfaces) in 2026; the fleet grows 4.92x in 2027, 3.06x in 2028 and 1.92x in 2029.

Bear case [I]: if buyers fund Nvidia's outlook (capex about 17% higher), the
chips wanted rise to 47.2 GW, above the tightest physical link in 80% of draws,
and logic and substrates, not money, set 2027. If buyers fund only today's plans,
Nvidia's 2027 data-center revenue is about $95B (14%) below its outlook. The
token levels rest on vendor and SemiAnalysis benchmarks and on a use factor that
Google's count puts about 1.5x too low; the growth rates are firmer than the
levels.

Conviction: high that wafers and packaging do not set the 2027 count; medium on
the vendor split; low on token levels; medium on token growth.

Doc: main tab (section "Chip chain, 2025-2030" with the diagram and the token
chart, rev 988-992; the thirty-sixth change-log entry, rev 993), database tab
(asset row, known gap and the update of 2026-12-18; rev 114).
`docgen/check_call_table.py` gives "bad 0". Summary report: a new sub-section at
the top of section 3 ("The chip chain, 2025-2030").

Files: `chain/build_chain.py` (new), `chain/inputs/chain_inputs.json` (new,
hand-kept), `chain/out/chain.json` and `chain/out/chain_table.md` (new),
`catalog/registry.json` (asset `chain_wafers_to_tokens`), `catalog/out/` (42
assets in 208 files), `docgen/gen_summary_report.py` (the sub-section),
`report/`.

How to run: `python3 -I chain/build_chain.py` (no arguments; 40,000 token draws,
under a second) after the workstreams, the money script, the memory balance and
the gap model; then the catalog, rent, the catalog again, the audit and the
summary report with its PDF. No gap-model run.

Sources [F, secondary unless marked]:
https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-fourth-quarter-and-fiscal-2026 ;
https://investors.broadcom.com/news-releases/news-release-details/broadcom-inc-announces-fourth-quarter-and-fiscal-year-2025 ;
https://www.fool.com/earnings/call-transcripts/2025/12/12/broadcom-avgo-q4-2025-earnings-call-transcript/ ;
https://ir.amd.com/news-events/press-releases/detail/1276/amd-reports-fourth-quarter-and-full-year-2025-financial-results ;
https://apps.digitimes.com/news/a20251210PD218.html ;
https://wccftech.com/nvidias-cowos-demand-is-expected-to-see-a-massive-yearly-rise-driven-by-strong-orders/amp/ ;
https://wccftech.com/nvidias-cowos-ai-chip-packaging-demand-to-be-foreshadowed-in-2027-by-amd-due-to-agentic-ai-cpu-ramp-says-morgan-stanley ;
https://www.trendforce.com/presscenter/news/20251030-12762.html ;
https://trendforce.com/presscenter/news/20250522-12589.html ;
https://newsletter.semianalysis.com/p/inferencemax-open-source-inference ;
https://github.com/InferenceMAX/InferenceMAX/issues/293 ;
https://inferencex.semianalysis.com/blog/gb200-nvl72-vs-b200-disagg-deepseek-r1-fp4-dynamo-trt ;
https://inferencex.semianalysis.com/compare/deepseek-r1-gb200-vs-mi355x/8k-1k ;
https://developer.nvidia.com/blog/scaling-token-factory-revenue-and-ai-efficiency-by-maximizing-performance-per-watt/ ;
https://developer.nvidia.com/blog/nvidia-vera-rubin-and-blackwell-set-a-new-standard-for-agentic-ai-performance-per-watt/ ;
https://www.coreweave.com/blog/nvidia-vera-rubin-nvl72-on-coreweave-10x-more-tokens-per-megawatt-than-blackwell ;
https://news.lavx.hu/article/rubin-nvl72-delivers-67x-performance-per-dollar-on-agentic-inference-semianalysis-benchmark-finds ;
https://blog.google/alphabet/investor-presentation-june-2026/ ;
https://techjacksolutions.com/ai-brief/google-reports-32-quadrillion-monthly-tokens-at-io-2026-the/ ;
https://businessanalytics.substack.com/p/openais-api-hits-15-billion-tokens ;
https://futurumgroup.com/insights/microsoft-q3-fy-2026-earnings-show-cloud-growth-with-capacity-still-tight/ ;
https://cryptobriefing.com/epoch-ai-inference-surpass-training-2030/ ;
https://presenc.ai/research/inference-vs-training-compute-split-2026

### Two more power-side bottlenecks: standby generators and gas (WP32; 2026-12-18)

Result [I]: neither caps 2027 at today's designs, and the call holds. Standby
sets cover the 2027 US need 1.28x (short in 21% of runs), because AI halls
carry little backup (about 0.35 MW of sets per MW, against 1.15 on other
halls). Above a cover of 0.65 sets run short: under grid rules (0.5-0.8) in 47%
of 2027 runs, at one-to-one cover in 96%, with about 9.2 GW of 2027 AI grid
power waiting for sets. Gas is ample nationally: AI halls add 2.0 Bcf/d of burn
in 2027, 37% of EIA's growth in dry output. The gas risk is regional (New Mexico
and Arizona are short of pipeline capacity until Q4 2029) and in EIA's outlook,
which does not carry our AI ramp.

The user asked (message 18) to add bottlenecks found while refining the work.
These two were not counted: the gap model takes grid hookups and on-site plants
as the power links, and neither needs standby sets or tests the gas behind them.

| | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---:|---:|---:|---:|---:|
| US standby need, today's designs (GW of sets) | 8.9 | 13.6 | 16.9 | 18.2 | 19.6 |
| US standby supply (GW of sets) | 12.7 | 17.4 | 21.8 | 24.2 | 26.9 |
| Supply / need; P(short), today's designs | 1.44; 10% | 1.28; 21% | 1.29; 22% | 1.33; 20% | 1.37; 19% |
| Supply / need; P(short), grid rules | 1.18; 23% | 1.02; 47% | 1.02; 47% | 1.05; 43% | 1.08; 40% |
| Supply / need; P(short), one-to-one cover | 0.76; 89% | 0.63; 96% | 0.63; 95% | 0.64; 93% | 0.66; 91% |
| Gas burned for AI halls since 2026 (Bcf/d) | 0.67 | 2.71 | 5.57 | 8.66 | 11.77 |
| ... on-site plants | 0.22 | 1.08 | 2.57 | 4.33 | 6.06 |
| ... grid power for AI halls | 0.44 | 1.56 | 2.87 | 4.15 | 5.47 |

- Standby supply = each maker's data-center revenue / about $0.6B per GW of
  sets, grown at its stated capacity plan, x its US share. Makers (world; US
  GW, 2027 P50): Cummins 9.1; 5.0, Caterpillar 6.8; 4.1, Rolls-Royce mtu 6.2;
  2.8, Generac 3.2; 2.9 (0.7 in 2026; its capacity triples by Q3 2027), Rehlko
  2.8; 1.4, Chinese makers 9.1; 0.3, others 3.3; 0.8. US need 2026-2030 is 78
  (54-112) GW at today's designs and 159 (123-201) GW at one-to-one cover,
  against 55 GW of US data-center diesel installed by 2024 [F, secondary].
- Gas: on-site = the gap model's on-site share of AI load x load factor 0.68 x
  the heat rate of the WS7 class mix x a 5% part-load penalty; grid = the rest x
  a 0.55 gas share of new grid energy x 7.3 MMBtu/MWh x 5% losses. EIA's
  December 2026 outlook [F]: dry output +4.8 and +5.5 Bcf/d in 2026-2027, power
  burn flat at 37.5 Bcf/d in 2027, electricity sales +53.7 TWh in 2027 against
  +100 (74-127) TWh of grid energy for our AI halls alone, Henry Hub $3.02.
- 2030: our 11.8 (9.1-15.0) Bcf/d is 2.3x the median of four outside views
  (Goldman Sachs 3.3, S&P Global Ratings 4.5, PwC 5.8, RBC 6.1), the same gap as
  our 2026-2030 power (77% above the outside median in the reconciliation).
- Regions (named on-site projects, 2027 GW energized; Bcf/d at full output):
  Texas 4.00; 0.80 (ample), Southwest 0.80; 0.13 (short to Q4 2029),
  Appalachia 0.95; 0.21 (ample), Southeast 1.19; 0.26, Mountain 1.45; 0.29, not
  located 4.46; 0.85.
- Binding map: two new side-check links, "Standby generators (US)" (1.44x /
  1.28x / 1.29x in 2026-2028) and "Gas for AI power (US)" (EIA output growth
  over AI burn growth: 7.17x and 2.71x in 2026-2027; no EIA outlook for 2028).
  The existing rows do not change. The run also refreshed the WS7 check load of
  the on-site link to the current turbines balance (2027: 8.03 GW, was 8.11);
  that value is not shown in the doc.

Bear case [I]: Project Jupiter (New Mexico, 2.45 GW of Bloom fuel cells), the
only named on-site project in a gas-short region, slips to 2029. The model
carries 0.8 GW of its nameplate in 2027 and 1.4 GW in 2028; the slip takes
0.57-0.68 GW of load out of 2027 and 0.97-1.19 GW out of 2028, so 2027 power
goes from 28.8 to 28.1-28.2 GW, above the 25.1 GW break-even. The model input
moves at the next refresh of the on-site project list (WORKPLAN rows 26 and
29). A backup rule that pushes cover above 0.65 MW per MW would delay AI grid
halls in the same way as a grid slip.

Conviction: high that gas is not a national limit in 2027; medium that standby
sets do not bind in 2027 (the cover is the swing input, and the evidence for
it is one broker survey and one Microsoft design); low on the 2030 gas level,
which moves with our power path.

Doc: supply tab (section "Standby generators and gas for AI power (WP32)" with
four tables; two rows in the binding-map links table; rev 676-677), main tab
(two power-input rows, the signposts sub-section "Added on 2026-12-18" and the
thirty-seventh change-log entry; rev 994), database tab (two asset rows, two
known gaps and the update of 2026-12-18; rev 117). Summary report: a sub-section
at the end of section 3 and two rows in its heat table.

Files: `supply/standby/build_standby.py`, `supply/standby/inputs/standby_inputs.json`
(hand-kept), `supply/standby/out/standby_balance.json` and `standby_table.md`;
`supply/gas/build_gas.py`, `supply/gas/inputs/gas_inputs.json` (hand-kept),
`supply/gas/out/gas_balance.json` and `gas_table.md` (all new);
`supply/binding_map/build_binding_map.py` and its outputs (two links);
`catalog/registry.json` (assets `standby_gensets_balance` and
`gas_for_ai_power`), `catalog/out/` (44 assets in 216 files; ledger 58 rows),
`docgen/gen_summary_report.py`, `report/`.

How to run: `python3 -I supply/standby/build_standby.py` and
`python3 -I supply/gas/build_gas.py` (no arguments; 40,000 draws each, under a
second) after the gap model and `supply/turbines/build_turbines.py`; then the
binding map, the catalog, rent, the catalog again, the audit and the summary
report with its PDF. No gap-model run.

Sources: EIA Short-Term Energy Outlook, December 2026 (downloaded) [F]:
https://www.eia.gov/outlooks/steo/archives/dec26.pdf ; EIA Today in Energy [F]:
https://www.eia.gov/todayinenergy/detail.php?id=67707 ; Utility Dive (pages
read) [F]:
https://www.utilitydive.com/news/arizona-utilities-aps-srp-transwestern-gas-pipeline-data-center/757040/ ;
https://www.utilitydive.com/news/caterpillar-posts-highest-sales-quarter-ever-data-centers-q3-2026/873586/ .
Search text [F, secondary]:
https://quartr.com/events/cummins-inc-cmi-investor-day-2026_3ehQvIwY ;
https://www.nasdaq.com/articles/boring-industrial-stock-helping-power-ai-data-centers ;
https://quartr.com/events/cummins-inc-cmi-16th-annual-wells-fargo-industrials-materials-conference_3ehQvq9r ;
https://www.streetinsider.com/dr/news.php?id=27294838 ;
https://www.manufacturingdive.com/news/caterpillar-triple-power-generation-capacity-raises-2030-targets-q1-2026/819078/ ;
https://thesynthesisai.substack.com/p/the-bypass ;
https://mtu-solutions.com/eu/en/pressreleases/2026/Strong-results-and-record-investments-Rolls-Royce-Power-Systems-continues-on-growth-path.html ;
https://qz.com/rolls-royce-earnings-defense-ai-data-centers-073026 ;
https://www.rolls-royce.com/media/press-releases/2026/09-07-2026-rr-cuts-ribbon-on-new-usd-24m-expansion-in-mankato-minnesota.aspx ;
https://www.zacks.com/stock/news/3036497/can-generac-s-data-center-push-unlock-a-multi-year-growth-cycle ;
https://www.businesswire.com/news/home/20260601364088/en/Rehlko-Expands-Assembly-Capacity-in-Wisconsin-to-Meet-Accelerating-Data-Center-Power-Demand ;
https://lasvegassun.com/news/2026/jun/17/rehlko-and-liebherr-partner-on-strategic-capacity-/ ;
https://longbridge.com/en/news/299747624 ;
https://www.chinadailyhk.com/article/631937 ;
https://blogs.microsoft.com/blog/2025/11/12/infinite-scale-the-architecture-behind-the-azure-ai-superfactory/ ;
https://pv-magazine-usa.com/2026/07/15/data-center-power-shifts-favor-bess-solid-state-transformers/ ;
https://www.latitudemedia.com/news/the-data-center-boom-is-a-diesel-generator-boom/ ;
https://breatheproject.org/reports-studies/diesel-generators-at-data-centers-status-impacts-and-protective-practices/ ;
https://capitol.texas.gov/tlodocs/89R/analysis/html/SB00006H.HTM ;
https://www.aol.com/news/5-6b-texas-arizona-gas-204700495.html ;
https://rbnenergy.com/daily-posts/blog/new-permian-takeaway-capacity-coming-online-gas-production-could-soar ;
https://www.worldpipelines.com/special-reports/05082026/rbac-inc-can-new-pipeline-capacity-keep-up-with-permian-production/amp/ ;
https://www.ogj.com/pipelines-transportation/pipelines/article/55378380/permian-gas-pipeline-debottlenecking-advancing-at-full-speed ;
https://www.goldmansachs.com/pdfs/insights/pages/generational-growth-ai-data-centers-and-the-coming-us-power-surge/report.pdf ;
https://spglobal.com/ratings/en/research/articles/241022-data-centers-more-gas-will-be-needed-to-feed-u-s-growth-13290987 ;
https://www.pwc.com/us/en/industries/energy-utilities-resources/library/natural-gas-infrastructure-ai-data-centers.html ;
https://www.rbccm.com/en/insights/2026/05/natural-gas-powers-the-data-center-boom ;
https://cleanview.co/reports/behind-the-meter-data-centers .
Project Jupiter's 2029 date: SemiAnalysis (2026-06-18), as already held in the
site ledger.

### More bottlenecks screened: local moratoriums, China's mineral deadlines and four more links (WP33; 2026-12-18)

Result [I]: local moratoriums are the one new risk that can move the call, and
the risk sits in 2028 more than 2027. SemiAnalysis counts 2.3 GW of US IT
capacity delayed by moratoriums (2.6-3.2 GW of facility power, 2.9 at P50).
That is the same size as the 2027 room before chips stop binding in half of
the runs (28.8 GW against 25.9 GW). If all of the count was due in 2027, chips
bind in 54% of 2027 runs (was 71%) and 33% reconciled (was 46%). Rystad's case,
with moratoriums into 2028 (about 12 GW delayed), takes 2028 to 52% (was 92%)
and 26% reconciled. China's mineral controls have two deadlines in January
2027; yttrium, the base of turbine-blade coatings, is short now. HBM bonders,
800 V DC gear, PCB and laminate, and InP lasers do not change the 2027 power
number. No model input, grade, base number or case changes.

Why [I]: the model's on-time base rates (WP13, WP16) come from 2025-2026
projects, which had their approvals before the 2026 surge of moratoriums (294
local moratoriums from January to July 2026, per CRA for PJM). Moratoriums
freeze new applications, so they hit projects that file in 2026-2027 and switch
on in 2028.

Moratoriums on the gap model's draws (US facility GW switched on; P(chips bind)
in the base draws; the inside view; reconciled):

| Case | Label | 2027 cut | 2027 power on, P50 (P10-P90) | 2027 P(chips bind) | 2028 cut | 2028 power on, P50 (P10-P90) | 2028 P(chips bind) |
|---|---|---|---|---|---|---|---|
| Base (no cut) | - | 0.0 | 28.8 (21.9-37.4) | 71%; 64.5%; 46% | 0.0 | 39.8 (29.6-52.4) | 92%; 90%; 57% |
| SemiAnalysis count, all due in 2027 | [E] | 2.9 | 25.9 (19.6-33.6) | 54%; 47%; 33% | 0.0 | 39.8 (29.6-52.4) | 93%; 91%; 58% |
| SemiAnalysis count and the Jupiter slip | [E] | 3.6 | 25.2 (19.1-32.8) | 48%; 41%; 29% | 1.2 | 38.6 (28.7-50.9) | 92%; 89%; 56% |
| Rystad: moratoriums run into 2028 | [E] | 2.5 | 26.3 (19.9-34.1) | 45%; 39%; 28% | 12.0 | 27.7 (20.0-37.1) | 52%; 49%; 26% |

- The cut is a grid multiplier on the draws of its year, in all 20 worlds of
  the reconciliation (the method of `sites/nerc_check.py`); the base run must
  give the stored chances. The 2.9 GW is an upper bound for 2027: it takes all
  of SemiAnalysis's count as due in 2027.
- Rystad's case lowers 2027 too, with a smaller 2027 cut: chips shipped late in
  2027 go live on power switched on early in 2028 (the install-lag credit).
- China [F, secondary]: the suspension of the October 2025 rare-earth controls
  ends on 2027-01-10 (second extension, 2026-11-09); the suspension of the ban
  on US-bound gallium, germanium and antimony ends on 2027-01-27 (extended
  2026-11-24). The April 2025 controls (samarium, gadolinium, terbium,
  dysprosium, lutetium, scandium, yttrium) stay in force; yttrium shipments to
  the US fell about 75% in 2026, and two coating makers paused lines.
- Screen [I]: HBM TC bonders (no shortage found; about 50 sets in HBM4 use at
  SK hynix), 800 V DC gear (Kyber racks slipped to 2028), PCB and laminate
  (tight until H2 2027; WS4), InP lasers (short now; WS5).
- Investors [I]: approvals become a bottleneck of their own in 2028. Sites
  with zoning, approvals and power in hand earn that rent; buyers that must
  start new sites in 2027 pay it. Gas-turbine makers carry a coating risk
  (yttrium) that their order books do not show.

Bear case [I]: Rystad's long case (above), with a lapse of China's rare-earth
suspension in January that slows cooling gear and turbine coatings for
2028-2030.

Conviction [I]: medium that moratoriums alone do not flip 2027 (the 2.9 GW is
an upper bound); low on 2028 (it turns on whether moratoriums end in 2027); low
on China's January decisions; high that HBM bonders and 800 V DC gear do not
bind in 2027.

Doc: supply tab, section "Local moratoriums, China's mineral deadlines and four
more links (WP33)" (rev 678-679); main tab: a third risk in the conviction
list, the sub-section "Added on 2026-12-18: moratoriums and China's mineral
deadlines (WP33)" with three signposts, and the thirty-eighth change-log entry
(rev 995); database tab: asset row, known gap and the update of 2026-12-18
(rev 118). The summary report has a sub-section in section 3.

Files: `supply/screen/build_screen.py`, `supply/screen/inputs/screen_inputs.json`
(hand-kept; 20 sources), `supply/screen/out/screen.json` and `screen_table.md`
(all new); `catalog/registry.json` (asset `moratoria_and_minerals_screen`),
`catalog/out/` (45 assets in 220 files; ledger 58 rows),
`docgen/gen_summary_report.py`, `report/`.

How to run: `python3 -I supply/screen/build_screen.py` (no arguments; about 90
seconds) after the gap model, `recon/build_recon.py`, `sites/site_ledger.py`
and `supply/gas/build_gas.py`; then the catalog, rent, the catalog again, the
audit and the summary report with its PDF. No gap-model run.

Sources (search text [F, secondary] unless marked):
https://newsletter.semianalysis.com/p/everyone-says-datacenter-moratoriums ;
https://aiweekly.co/alerts/semianalysis-just-23-gw-of-us-datacenters-delayed-by-moratoriums ;
https://www.benzinga.com/node/61897669 ;
https://www.rystadenergy.com/news/energy-predictions-for-2027 ;
https://www.tomshardware.com/tech-industry/artificial-intelligence/more-than-75-data-center-build-outs-worth-usd130-billion-have-been-successfully-blocked-in-the-first-four-months-of-2026-bipartisan-opposition-mounts-nationwide-over-fears-of-soaring-power-and-water-costs ;
https://www.bisnow.com/news/national/data-center-community-relations/community-backlash-upends-billions-of-dollars-in-new-data-center-projects ;
https://modoenergy.com/research/us-data-center-cancellations-local-opposition-2026 ;
https://www.route-fifty.com/artificial-intelligence/2026/07/community-opposition-helped-block-170b-data-center-projects-report-finds/415143/ ;
https://www.datacenterknowledge.com/data-center-construction/new-york-data-center-moratorium-state-pauses-projects-over-50-mw ;
https://www.spglobal.com/energy/en/news-research/latest-news/metals/110926-china-extends-rare-earth-export-suspension-to-january-2027 ;
https://www.thomsonreuters.com/en-us/help/onesource-global-trade/regulatory-insights/2026/november-9th/china-extends-rare-earth-export-controls-2027 ;
https://www.spglobal.com/energy/en/news-research/latest-news/metals/112426-china-extends-pause-on-us-minerals-ban-to-january-2027 ;
https://www.ibtimes.com/china-extends-us-critical-mineral-export-suspension-3810139 ;
https://www.aol.com/articles/exclusive-rare-earth-crisis-brewing-145246419.html ;
https://spectrum.ieee.org/rare-earth-shortage ;
https://www.mining.com/web/ge-vernova-working-with-us-government-to-boost-stocks-of-yttrium/ ;
https://developer.nvidia.com/blog/nvidia-800-v-hvdc-architecture-will-power-the-next-generation-of-ai-factories/ ;
https://www.vertiv.com/zh-CN/solutions/800-VDC-power-architectures-for-AI-data-centers/ ;
https://spectrum.ieee.org/data-center-dc-2676581047 ;
https://www.trendforce.com/news/2026/06/09/news-sk-hynix-reportedly-places-44-2bn-won-tc-bonder-order-with-hanmi-accelerating-hbm4-ramp-up/ ;
https://www.trendforce.com/news/2025/12/12/news-sk-hynix-reportedly-places-hbm4-tc-bonder-order-with-asmpt-as-hanmi-hanwha-patent-clash-heats-up/ ;
https://www.trendforce.com/news/2025/07/16/news-hanmi-reportedly-eyes-hybrid-bonders-by-2027-says-tc-bonders-sufficient-for-hbm4-hbm5/ .
CRA's count of local moratoriums [F] is held in `sites/inputs/utility_evidence.json`.

### Shock ladder: which power shocks flip 2027 and 2028, and NERC's large-load rules (WP34; 2026-12-18)

Result [I]: no likely shock flips 2027 alone, but two or three together do.
The larger single shocks take 2027 to a coin flip: SemiAnalysis's moratorium
count (2.9 GW) leaves chips binding in 54% of runs, generator cover at half of
load (2.6 GW) 53%, the Jupiter slip (0.7 GW) 67% (base: 71%). Rystad's freeze
into 2028 flips 2027 alone (45%), because it also cuts the power switched on
early in 2028. SemiAnalysis's count, the Jupiter slip and half cover together
cut 6.2 GW: 2027 power is 22.6 GW, under the 25.1 GW break-even, and chips bind
in 27% of runs (17% reconciled). In 2028 no single shock flips the base runs;
Rystad's freeze with the Jupiter slip and half cover takes 2028 to 30% (16%
reconciled). NERC's large-load rules are not a 2027 limit. No model input,
grade, base number or case changes.

Why [I]: WP32 and WP33 tested each shock alone against the room. The room is
2.9 GW in 2027 (to the line where chips bind in half of the runs) and 11.9 GW
in 2028. The shocks are not exclusive: the same 2027 can have a moratorium
count, a gas-limited Jupiter and a backup rule.

Shock ladder on the gap model's draws (US facility GW; P(chips bind) in the
base draws; the inside view; reconciled):

| Shock | Label | 2027 cut | 2027 power on, P50 (P10-P90) | 2027 P(chips bind) | 2028 cut | 2028 power on, P50 (P10-P90) | 2028 P(chips bind) |
|---|---|---|---|---|---|---|---|
| Base (no cut) | - | 0.0 | 28.8 (21.9-37.4) | 71%; 65%; 46% | 0.0 | 39.8 (29.6-52.4) | 92%; 90%; 57% |
| Jupiter slips a year (WP32) | [E] | 0.7 | 28.1 (21.3-36.5) | 67%; 60%; 42% | 1.2 | 38.6 (28.7-50.9) | 91%; 88%; 54% |
| Generator cover at half of load, mean (WP32) | [E] | 2.6 | 26.2 (19.8-34.0) | 53%; 46%; 32% | 3.4 | 36.4 (26.9-48.0) | 87%; 84%; 50% |
| Rystad: moratoriums into 2028 (WP33) | [F, secondary] | 2.5 | 26.3 (19.9-34.1) | 45%; 39%; 28% | 12.0 | 27.7 (20.0-37.1) | 52%; 49%; 26% |
| SemiAnalysis moratorium count in 2027 (WP33) | [E] | 2.9 | 25.9 (19.6-33.6) | 54%; 47%; 33% | 0.0 | 39.8 (29.6-52.4) | 93%; 91%; 58% |
| SemiAnalysis count + Jupiter + cover at half | [E] | 6.2 | 22.6 (17.0-29.4) | 27%; 22%; 17% | 4.6 | 35.2 (26.0-46.5) | 86%; 82%; 49% |
| Full generator cover, P50 (tail) | [E] | 9.2 | 19.5 (14.6-25.6) | 8%; 6%; 7% | 11.4 | 28.3 (20.5-37.9) | 61%; 57%; 31% |
| Rystad + Jupiter + cover at half | [E] | 5.8 | 23.0 (17.3-29.9) | 20%; 16%; 13% | 16.6 | 23.0 (16.1-31.6) | 30%; 28%; 16% |
| ERCOT pauses new grid load to the end of 2028 (WP12, stored) | [E] | - | - | - | 4.8 | 35.0 (25.8-46.2) | 82%; 78%; 45% |
| No new Texas power in 2028, pro rata (WP12, stored) | [E] | - | - | - | 10.4 | 29.4 (21.9-38.7) | 60%; 55%; 29% |

- Each cut is a grid multiplier on the draws of its year in all 20 worlds of
  the reconciliation, with the install-lag credit (a 2028 cut also lowers
  2027), the method of `sites/nerc_check.py` and `supply/screen/build_screen.py`.
  The base run must give the stored chances (within 0.0015). The cut sizes come
  from the WP32 and WP33 outputs: the Jupiter slip from the gas balance, the
  generator cover from the standby balance (grid-rule mean and full cover,
  P50), the moratorium counts from the screen.
- The combinations add their cuts, so they are upper bounds: a site that a
  moratorium holds up needs no generator set, and Jupiter may be inside the
  moratorium count.
- The two Texas cases are read from `sites/out/texas_freeze_2028.json` (WP12);
  their cut is the base P50 less the case P50.
- NERC [F]: the board approved two new registry entities (computational load
  owner and operator; 50 MW or more on lines of 100 kV or more) on
  2026-10-08. FERC's order of 2026-07-16 sets 2026-12-31 for the standards and
  registry criteria, and March 2027 for an action plan. The first standards
  (CLO-001-1 to CLO-003-1) cover studies, data and protection; more come from
  2027. NERC's Level 3 alert (May 2026) has no ride-through standard yet; PJM
  and ERCOT (NOGRR282, NPRR1308) work on their own ride-through rules
  [F, secondary]. Our read [I]: not a 2027 limit; a 2028 study-time and cost
  risk for loads still in the queue.
- Investors [I]: generator cover is the largest single lever in both years,
  and grid rules set it (Texas SB 6 counts backup that can serve half of a
  site's load). Cummins, Caterpillar, mtu and Generac earn the rent if cover
  goes up; UPS, battery and protection makers (Vertiv, Eaton, Schneider
  Electric) if ride-through rules come.

Bear case [I]: the 2027 combination (27%; 17% reconciled), or Rystad's freeze
with the Jupiter slip and half cover, which takes 2028 to 30%.

Conviction [I]: unchanged. Low for the direction in 2027 (two or three
plausible shocks flip it); medium-low for 2028 (it holds against any single
shock in the base runs, but the reconciled chance is near the line); high that
NERC's first standards do not bind 2027.

Doc: main tab: a fourth risk with the shock-ladder chart in the conviction
list, the sub-section "Added on 2026-12-18: shocks that land together and
NERC's large-load rules (WP34)" with two signposts, and the thirty-ninth
change-log entry (rev 996-997); supply tab: a fifth link in the screen table
(NERC's large-load rules), a pointer under the moratorium chart, the script
bullet and the sources (rev 682-683); database tab: asset row, known gap and
the update of 2026-12-18 (rev 121). The summary report has a sub-section in section 3.

Files: `supply/screen/build_shocks.py`, `supply/screen/out/shocks.json` and
`shocks_table.md` (all new); `supply/screen/inputs/screen_inputs.json` (25
sources; the `shocks` block and the seventh screen row), `supply/screen/out/`
`screen.json` and `screen_table.md`; `catalog/registry.json` (asset
`shock_ladder`), `catalog/out/` (46 assets in 223 files; ledger 58 rows),
`docgen/gen_summary_report.py`, `report/`.

How to run: `python3 -I supply/screen/build_shocks.py` (no arguments; about 2
minutes) after `supply/screen/build_screen.py`; then the catalog, rent, the
catalog again, the audit and the summary report with its PDF. No gap-model run.

Sources: https://www.nerc.com/globalassets/initiatives/large-loads-action-plan/llap-quarterly-update-q3-2026.pdf [F] ;
https://www.nerc.com/globalassets/initiatives/large-loads-action-plan/large-loads-faqs.pdf [F] ;
https://www.utilitydive.com/news/data-center-load-disruptions-nerc-alert-recommendations/818036/ [F] ;
https://www.publicpower.org/periodical/article/nerc-seeks-ferc-approval-add-two-new-entities-registry-criteria-tied-large-computation-loads [F, secondary] ;
https://www.powermag.com/nerc-pjm-advance-computational-load-reliability-requirements-as-large-load-transfers-raise-stability-concerns/ [F, secondary] .
The plain downloads are kept in `data/wp34_nerc/` (not in git).

### PJM's capacity shortfall and FERC's 2026 large-load orders (WP35; 2026-12-18)

Result [I]: FERC's 2026 orders keep PJM hookups going, so PJM does not cut
2027 power; the 2027 risk is how connected sites run in emergencies. The 2028
risk is a state hold on new hookups. If PJM states hold 2028 hookups to what
PJM can serve at 1-in-10, CRA's smallest 2028 gap (3.9 GW of peak, 5.2 GW of
facility power) waits: 2028 power is 34.6 GW and chips still bind in 81% of
runs (44% reconciled; base 92% and 57%). With WP12's ERCOT pause the two holds
cut 10.0 GW: 61% (31% reconciled). With the Jupiter slip and generator cover
at half of load, the hold takes 2027 to 42% and 2028 to 64%. No model input,
grade, base number or case changes.

Facts [F]:
- FERC, 197 FERC 61,019 (ER26-3515, 2026-10-09): accepted PJM's Large Load
  definition (50 MW or more at one site) and registry, effective 2026-10-12;
  rejected the Interim Resource Adequacy Service (new large loads without new
  capacity curtailed first), Bring Your Own New Capacity and the removal of new
  large loads from the 2029/30 demand curve. PJM may refile. FERC said the
  states should set which retail loads are curtailed first (Utility Dive).
- PJM's answer (2026-09-23): the 2027/28 auction left PJM more than 6,800 MW
  short of its reliability requirement, with 7,641 MW of demand resources
  relied on; on 2026-07-22 nearly 4,000 MW of data-center load tripped offline
  in Virginia; PJM asked DOE for 202(c) orders to run data-center backup
  generation in emergencies.
- CRA's review for PJM's Load Analysis Subcommittee (2026-11-02): deployment
  may exceed what PJM can serve at 1-in-10 and still occur; in the
  abundant-power case 3.9 GW of 2028 peak is not served at 1-in-10; the soft
  and hard views differ by 11.5 GW in 2030.
- FERC approved SPP's conditional high impact large load service (CHILLS;
  non-firm service for up to seven years) in June 2026, after HILL and HILLGA
  in January 2026 [F]. FERC sent section 206 show-cause orders to all six
  RTOs on 2026-06-18; answers were due 2026-08-17; MISO's large-load study
  filings drew deficiency letters on 2026-11-30 and 2026-12-01; NYISO
  (ER27-529) and CAISO (ER27-532) filings are open [F, secondary]. FERC denied
  the market monitor's complaint (EL26-30) in April 2026 [F, secondary].
- PJM's backstop filing (ER27-454, 2026-11-09): PJM expects to start its
  Reliability Backstop Procurement on 2027-03-01; its charges go to the
  load-serving entities of new large loads (growth from the 2026 summer peak
  to the expected 2028/29 peak), unless a large load signs five-year deals for
  new capacity in service before 2032/33. If the 2029/30 auction clears short
  again, PJM asks to skip a separate backstop auction.

Method [E]: one new unit and three ladder cases in `supply/screen/inputs/`
`screen_inputs.json`. The PJM hold is CRA's peak gap divided by PJM's peak-to-
facility ratio (`supply/grid/inputs/grid_inputs.json`, `pjm.u_peak` P50 0.75),
cut from the 2028 grid line with the install-lag credit (so 2027 moves too).
The two-holds case adds WP12's ERCOT pause (its 4.8 GW cut in 2028 P50) as a
unit; WP12's stored case stays in the Texas rows.

| Case | 2027 cut | 2027 power on, P50 (P10-P90) | 2027 P(chips bind) | 2028 cut | 2028 power on, P50 (P10-P90) | 2028 P(chips bind) |
|---|---|---|---|---|---|---|
| Base (no cut) | 0.0 | 28.8 (21.9-37.4) | 71%; 65%; 46% | 0.0 | 39.8 (29.6-52.4) | 92%; 90%; 57% |
| PJM states hold 2028 hookups to 1-in-10 | 0.0 | 28.8 (21.9-37.4) | 68%; 61%; 43% | 5.2 | 34.6 (25.5-45.7) | 81%; 77%; 44% |
| PJM hold + Jupiter + cover at half | 3.3 | 25.5 (19.3-33.1) | 42%; 36%; 26% | 9.8 | 29.9 (21.8-39.9) | 64%; 61%; 33% |
| PJM hold + ERCOT pause, 2028 | 0.0 | 28.8 (21.9-37.4) | 64%; 57%; 40% | 10.0 | 29.7 (21.6-39.6) | 61%; 57%; 31% |

(P(chips bind): base draws; inside view; reconciled. The 2027 power line does
not move when only 2028 is cut; the 2027 chance does, because late-2027 chips
go live on power switched on early in 2028.)

Investors [I]: owners of existing PJM plants keep earning capacity prices at
the cap, and builders of new PJM capacity gain from five-year deals that new
large loads sign to offset the backstop charges; on-site and backup makers (Bloom, GE Vernova, Cummins, Caterpillar)
gain if PJM states set curtail-first rules; sites already connected gain
against sites still in the queue. A voluntary non-firm service, like SPP's
CHILLS, is the upside for hookups, but PJM has no such service yet.

Bear case [I]: a third PJM auction short at the price cap (results about
2026-12-22), then state holds in Pennsylvania, Ohio or Virginia with WP12's
ERCOT pause: 2028 at 61% (31% reconciled).

Conviction [I]: unchanged. Low for the direction in 2027; medium-low for 2028.
High that FERC's orders do not cut 2027 hookups in PJM; low on what the PJM
states do.

Doc: main tab: the fourth-risk bullet, the sub-section "Added on 2026-12-18:
PJM's capacity shortfall and FERC's large-load orders (WP35)" with four
signposts, the shock-ladder chart (three PJM rows) and the fortieth change-log
entry (rev 998-1001); supply tab: a sixth link in the screen table, the script
bullet, a pointer and the sources (rev 684-689); database tab: the two asset
rows, the known gap and the update of 2026-12-18 (rev 122-129). The summary
report's shock section shows the PJM cases.

Files: `supply/screen/inputs/screen_inputs.json` (33 sources; units
`pjm_hold` and `ercot_pause`, three ladder cases, the eighth screen row),
`supply/screen/build_shocks.py`, `supply/screen/out/` (`screen.json`,
`screen_table.md`, `shocks.json`, `shocks_table.md`), `catalog/registry.json`
(text of `moratoria_and_minerals_screen` and `shock_ladder`), `catalog/out/`
(46 assets in 223 files; ledger 58 rows), `docgen/gen_summary_report.py`,
`report/`.

How to run: as WP34 (`supply/screen/build_screen.py`, then
`supply/screen/build_shocks.py`, about 3 minutes); then the catalog, rent, the
catalog again, the audit and the summary report with its PDF. No gap-model run.

Sources: https://www.pjm.com/pjmfiles/directory/etariff/FercOrders/9207/20261009-er26-3515-000.pdf [F] ;
https://www.pjm.com/-/media/DotCom/documents/ferc/filings/2026/20260923-er26-3515-000.pdf [F] ;
https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2026/20261102/20261102-item-03---charles-river-associates-review-of-data-center-forecast.pdf [F] ;
https://www.utilitydive.com/news/ferc-pjm-large-load-interconnection-iras-byonc/832716/ [F] ;
https://www.utilitydive.com/news/ferc-spp-chills-large-load-transmission-service/822211/ [F] ;
https://www.mcguirewoods.com/client-resources/alerts/2026/6/ferc-issues-section-206-show-cause-orders-directing-all-six-rtos-isos-to-justify-or-reform-large-load-integration-rules/?post_id=107222 [F, secondary] ;
https://www.hklaw.com/en/insights/publications/2026/11/rtos-isos-answer-fercs-large-load-orders [F, secondary] ;
https://www.foley.com/insights/publications/2026/12/ferc-large-load-tariffs-compliance-filing-comment-deadlines-imminent/ [F, secondary] ;
https://www.nysrc.org/wp-content/uploads/2026/04/NYSRC-LLWG-4-Att.-9-FERC-Denies-PJM-LL-Complaint.pdf [F, secondary] ;
https://www.pjm.com/pjmfiles/directory/etariff/FercDockets/9977/20261109%20er27-454-000.pdf [F] .
The plain downloads are kept in `data/wp35_flex/` (not in git).

### Stale numbers, past dates and totals that do not add (WP107; 2026-12-20)

Result [I]: after WP97-WP106 no number in the tabs or the report is stale
against the repo outputs. Three signposts still spoke of a date that has
passed as if it were ahead; they now say what happened. A new check of every
table's total row found 11 total cells in 6 tables whose rows add to less
than the total by more than rounding, with no word on why. For example, the
rent tab's links add to $1,164B in 2028 against a pool of $1,176B. None is
an error. Each such total is the median (P50) of the summed draws, and each
row is that row's own median. Parts whose ranges reach further above their
median than below it, or that are zero in many draws (idle power), add to
less than the median of their sum. Each of these tables now has a "Totals."
note with the sums of its rows as shown (the rent tab's second pool table is
covered by the note above it). Two more tables whose gaps fit inside the
rounding room but have the same cause, the makers' output and the frames,
have one too, and the main tab's Model list states the rule. One cell showed
a stored value with two decimals at one decimal in a table that shows
another value at two: Wartsila's 2027 output for US data centers, 1.35 GW,
showed as 1.4 beside MaK's 0.35. It now shows 1.35. The call does not move.

How we checked [E]:
- Stale numbers: `docgen/stale_scan.py` with base a268298 (WP96), against
  the 23 input and output files that changed since, on fresh exports of
  the five tabs and on the report's text. We read by hand each hit that the
  WP105 scan had not already cleared. Each is another quantity that shows
  the same digits as an old value (for example 133k electricians, beside
  CoreWeave's old $133B AI backlog). The guide-to-book numbers (WP99,
  WP100) match `supply/power_street/out/guide_book.json`.
- Past dates: each date before 20 December 2026 in the tabs and the report
  that stands near a word for the future ("due", "will", "expected" and so
  on), read by hand. Three spoke of a passed date as ahead: comments on
  the Texas commission's draft large-load contract (due 14 December; main
  and supply tabs) and the bidding window of PJM's 2029/30 auction (closed
  15 December; main tab). They now use the past tense. The auction's
  results (22 December) are still ahead.
- Totals: the new `docgen/total_scan.py` reads every table in the five tab
  exports and the report's HTML. For each total row it adds the rows above
  it as shown and sets the sum against the total as shown (the middle
  value of a low-mid-high cell). It puts each column in one class: ok (they
  match), rounding (the gap is within half a unit in the last shown place
  of each row and of the total), explained (the header, the total row, the
  lines near the table or a "Totals." note says why), notsum (the gap is
  more than a quarter of the total: a ratio, a share or a scenario, not a
  sum) or hand (look at it). "All ..." rows that name a case (all bridges
  move, all growth waits, an [S] row) are scenarios, not totals. On the
  exports from before WP107 it gives 11 hand cells: the supply tab's HBM
  table (2027), install lag (2026 and from 2027), idle power by tenant
  (2028-2030) and cancellations (2029, 2030), and the rent tab's two pool
  tables (2028 and 2030; 2028). On the exports after WP107 it gives none:
  ok 33, rounding 22, explained 34, notsum 25.
- Each gap was checked in the script that makes the table. The pool is a
  sum of the links' draws (`supply/rent/build_rent.py`); the tenants' idle
  power and cancellations, the makers' output, the HBM makers and the
  regions' 2029-2030 hookups come from draws of their own sums; the
  install lag is the sum of three triangle draws whose ranges reach
  further above their most likely value than below it.

The notes [E]:
- Supply tab: HBM (6.63 EB against 6.60 for the makers' medians; the 2027
  shares add to 99%), makers' output to US data centers (15.4 GW against
  14.9), frames (1.1 and 5.0 GW against 1.3 and 5.2), install lag (the
  steps' most likely values add to 3.0 and 3.25 months against total
  medians of 3.3 and 3.65; the step rows give each step's low, most likely
  and high ends, the total row P10, P50 and P90), idle power by tenant
  ($3.2B against $4.0B in 2028, $13.0B against $16.0B in 2030; the idle
  chips table above works the same way) and cancellations ($5.1B against
  $6.2B in 2029, $8.2B against $9.8B in 2030). The 2029-2030 regional
  table's total cell now says that regional medians, P10s and P90s do not
  add to the total's.
- Rent tab: after the pool table, the links add to $1,171B, $1,164B and
  $1,050B in 2027, 2028 and 2030 against pool medians of $1,175B, $1,176B
  and $1,084B. `docgen/gen_rent_tab.py` now writes this note from the rows
  as shown.
- Main tab: item 8 of the Model list, "Rounding and totals".
- Report: a "Numbers" item in "What this report is" states the same rule.
  Its tables have no gap beyond rounding.

Limits: the scan reads the first number of a cell (or the middle of a
low-mid-high cell), so a cell that gives two numbers is checked on the
first. It finds a total row by its first words; a total with another name
is missed. A table copied from an output by hand can still differ from the
output itself: the scan checks only that the table agrees with itself.
Several outputs store P50s with two decimals (for example the turbine and
credit outputs), so a value such as 3.95 can show as 4.0 at one decimal
although the raw value may sit below 3.95. Row 125 keeps this open.

How to run: from `ai-power-vs-chips/`, `python3 -I docgen/total_scan.py
<out_stem> main=<main.md>:<last line before the change logs>
supply=<supply.md> rent=<rent.md> recon=<recon.md> db=<db.md>
report=report/ai_power_vs_chips_summary.html`. It writes <out_stem>.json
and <out_stem>.md; exit 1 when a hand cell is left.

### Numbers on a rounding edge: the report against the doc (WP106; 2026-12-20)

Result [I]: after WP105 the summary report still rounded 19 stored values
that sit exactly on a rounding edge half-up, in 34 places. For 16 of them
the doc shows the same value the same way (59.6 GW for a stored 59.55) or
does not show it. Three did not match: the doc shows the extra decimal and
the report did not. They are the credit table's 2030 cash charges on idle
power for the IG four ($5.75B; the report said 5.8) and for the neoclouds
($2.05B; 2.1), and the 2030 chip orders deferred in the world where money
is ample and power is slow (11.25 GW; 11.3). The report now shows them as
the doc does, and the tips of its idle-cost chart follow the same rule
($3.35B, $8.45B and $6.35B). One table did not add up. In the cloud
backlog table (WP59; main tab and report) CoreWeave's AI part showed $133B
against a whole backlog of $132.5B, and the five sellers' backlog showed
$2,587B against parts that add to $2,586.5B. `supply/money/backlog_check.py`
stored the AI parts rounded to whole $B; it now stores 4 decimals, so
CoreWeave's AI part shows $132.5B, and the total shows $2,586.5B. The call
does not move.

How we checked [E]:
- A copy of the report generator marks each number that it rounds from a
  value exactly on an edge: 25 places in the text and 7 tips in its charts,
  for 19 values. Two places round twice, so there are 34 roundings.
- Each value was looked for in the five tab exports and in the doc's chart
  code. The doc shows 16 of them half-up, as the report does, or not at all:
  26.55 and 0.35 (the four worlds' credit cost; 26.6 and 0.4), 59.55 (the 2028
  physical ceiling, 59.6 GW; main and reconciliation tabs), 0.65 (0.7 GW unpaid
  in 2027 with markets shut), 2,586.5 (the backlog total, now 2,586.5; see
  above), 2.25 (Oracle's contracted 2028 build, 2.3 GW, which keeps its
  column's parts adding to 14.7; xAI's P10), 2.55 (2.6-6.6 GW), 6.65 (6.7 GW),
  1.125 and 1.105 (the 4Q26 memory price index, 1.13 and 1.11), 1.025 (1.03),
  0.285 (about 0.29x) and 5.35 (only in the report). The doc's idle-cost chart
  gives its values with two decimals.
- In the backlog table each column's parts were added and set against its
  total. The reported columns and the GW columns add up. The AI part's total
  ($1,778B) is the P50 of the five sellers' sum, not the sum of their P50s
  ($1,779.2B; the parts as shown add to $1,778.5B); its header now says P50, in
  the doc and the report.
- The patched backlog check's output differs from the last commit only in
  the AI parts (each by less than $0.5B), the verdict's $2,586.5B and its
  markdown table. The report differs only in the cells, tips, header and
  sentence named here.

Rule [I]: shares and percents on an edge show one more decimal everywhere
(WP104, WP105). Other numbers are rounded half-up once to the decimals that
their place shows, unless their table already shows an edge with one more
decimal (the report's rent pools, the supply tab's credit table, the rent
tab's four worlds, the backlog table's totals) or the parts of a column
must add to its total. Where the doc and the report show the same stored
value, they show it the same way.

Generators: `docgen/gen_summary_report.py` uses `hue1` (one decimal, two
on an edge) for the credit table's cash charges, the four worlds' deferred
orders and the idle-cost chart's tips, and `hue` (whole; one decimal on an
edge) for the backlog table's AI parts and totals.
`supply/money/backlog_check.py` stores its AI parts with 4 decimals and
writes whole $B (one decimal on an edge) in its verdict and table.

Limits: no full scan of non-share numbers in the doc was made. Their edges
depend on the decimals that each place shows, so such a scan needs a hand
check of each table; WP105's limit for hand-copied supply-tab tables also
holds here.

Rebuild check (row 120 (a)) after WP105, 2026-12-20: 118 lines, 102 run,
16 skipped, 0 failed; 2 passes; a fixed point; no output changed
(`rebuild/out/rebuild_check.md`).

### Shares on a rounding edge in the tabs and the report (WP105; 2026-12-20)

Result [I]: 34 numbers in the text of the doc's tabs and 26 in the summary
report showed a stored share that sits exactly on a rounding edge as the
whole percent above it, half a point high (54% for a stored 0.535). Each one
now shows one decimal, as the WP93 rule says (53.5%). The main tab's shock
chart had four such values. Three generators now follow the rule. No stored
value moves, and no number of the call sits on an edge (the reconciled 2027
share is 0.458, 46%). The call does not move.

How we checked [E]:
- We listed every stored share in the current output files that sits
  exactly on a whole-percent edge: 1,224 values in 70 files. Three scans
  looked for each one shown as a whole percent in the five tab exports: by
  a topic word near the number (for the 336 values whose key names a
  chance, a weight or a share above a band), by the values beside it in the
  same output that the same line also shows, and back from each chance that
  a line gives to the edge values that round to it. Each hit was read by
  hand. The report was checked through its generator (below) and by the
  first scan on its text. Dated paragraphs, change logs and "(was ...)"
  notes keep their numbers.
- Main tab, 22 numbers: the chance that tokens fall short in 2028 at 4x on
  Epoch's trends, 46.5-73.5% (chain step 8; twice); chips are the limit in
  2028 in 45.5% of reconciled runs when money is ample (chain step 8's
  money link; `chain/out/chain.json`); a neocloud misses its own cost of
  capital after a 20% rent fall in 23.5% of runs
  (`supply/credit/out/gpu_rent_check.json`; text and table); capex held at
  free cash flow near zero takes the reconciled 2027 chance from 46% to
  52.5% (`supply/money/out/funding_check.json`; three places; one dropped
  "about", since 0.525 is exact); free cash flow at zero from 2027 turns
  2027 to chips, 55.5% (`supply/money/out/money_ladder.json`; twice);
  Oracle's implied default chance, 62-66.5%
  (`supply/credit/out/market_check.json`); 2028 standard DRAM operating
  profit about 11.5% above our base (`supply/dram/out/signals_check.json`);
  the moratoria case, chips bind in 53.5%
  (`supply/screen/out/screen.json`); the larger single shocks take 2027 to
  45-53.5% and three together to 19.5-42%
  (`supply/screen/out/shocks.json`); Broadcom's share above the 45-70% band
  in 78.5% of 2028 runs (`supply/power_street/out/avgo_check.json`; twice);
  the US share of chips at P50, 76.5% in 2026 and 69.5% in 2028 (chain step
  6; two cells and the text); Oracle's cash charges pass 10% of its 2028
  operating cash flow in 52.5% of 2030 runs if idle power falls first on
  the lab chain (`supply/credit/out/credit_balance.json`; twice).
- The shock chart (main tab): four values (53.5%, 85.5%, 19.5% and 29.5%)
  and its title (45-53.5%; 19.5-42%). Its labels were placed again so that
  the longer ones do not cross a line.
- Supply tab, 7 numbers: WP63's straight-line read of fiber, 47.5%
  (`supply/optics/out/fiber_check.json`); the moratoria case's coin flip,
  53.5%; Oracle's 2030 lab-chain chance, 52.5% (twice); three cells of the
  WS17 credit table, 43.5%, 52.5% and 13.5%.
- Rent tab, 5 numbers: who binds in 2027, power 35.5% and money 32.5%;
  chips bind in 2027 in 64.5% of weighted runs; general-server memory takes
  18.5% of hyperscaler capex in 2026 (twice); the bit growth that would
  keep a 3% shortfall in 2028, P10 20.5%.
- Report, 26 numbers: the main-tab text that it shares, the WP62 ladder
  chart's 2027 label and tips (55.5%), the shock table (53.5%, 85.5%, 19.5%
  and 29.5%), WP63's straight line (47.5%), the credit table (52.5%) and the
  audit's tornado row "Only 25 GW of power switches on in 2027" (43.5%),
  which only the report shows.
- Checked and not moved: the other cells of the credit table, and the
  reconciliation tab's idle-stock blends and physical-ceiling chances,
  match their files with no value on an edge.

Generators: `docgen/gen_summary_report.py` (`pc`), `docgen/gen_rent_tab.py`
(`pct`) and `chain/build_chain.py` (`pc`, which the table's `pct` now uses)
show a whole percent exactly on a rounding edge with one decimal. The rent
tab's who-binds cells for 2026-2028 now read the binding map's weighted
shares (`supply/binding_map/out/binding_map.json`); they were typed in. The
report's funding line drops "about" before 52.5%. `chain/out/chain_table.md`
moves in two lines (the US share row; the token line); `chain/out/chain.json`
does not move. The rent and audit outputs do not move. The chart manifest
marks the shock chart as checked in WP105; the chart scan finds no hit.

Limits: the scans find a number only near a topic word, a value beside it or
a chance word, so a supply-tab table copied by hand from an output before
WP105 may still show an edge share half a point high. 64 other scripts
format whole percents for their own outputs and still round half-up at the
edge; the JSON files that the doc and the report read hold the raw values.
Numbers that are not shares are outside this workstream. The report still
rounds 19 stored values on an edge half-up, in 34 places (26.55 shows as
26.6). In three places the doc shows the extra decimal and the report does
not: the WS17 credit table's 2030 cash charges for the IG four (5.75) and
for the neoclouds (2.05), $B, and the rent tab's 2030 deferred orders in the
world where money is ample and power is slow (11.25 GW). Row 123 keeps them
open.

Rebuild check (row 120 (a)) after WP103 and WP104, 2026-12-20: 118 lines,
102 run, 16 skipped, 0 failed; 2 passes; a fixed point; no output changed
(`rebuild/out/rebuild_check.md`). An earlier run for WP103 was cut at line
91 of 118 by a container restart, with no change to that point. The
database tab's rebuild row now gives 118 steps, as that record does (it said
117).

### Chart labels, sources and rounding edges (WP104; 2026-12-20)

Result [I]: one of the doc's 65 charts carried an old model version, one
showed rounding edges the wrong way, and six read a file that their
manifest line did not list. The supply tab's US arrivals chart (WS1, Census
imports) drew its two 2026 lines from model v4.4: chips for US sites 22.2
GW and power for AI 13.5 GW. Model v4.11 gives 22.3 GW and 16.2 GW. With
the right power line, arrivals reach the 2026 power level in Q2 2026 (about
16 GW a year: 15.9 against 16.2) and pass it in Q3 (22.9 GW a year), as the
text beside the chart already said. The chart said that they passed it in
Q2. Its lines, title and caption are fixed in the doc. The call does not
move.

How we checked [E]:
- Model versions: we listed every "v4.x" in each chart's code and caption
  and read each one that is not v4.11. 18 charts name an older version on
  purpose: a comparison with an old run, an old placeholder, the chip model
  (v4.2 for 2026-2028), or the supply tab's v4.9 labels, which the tab's
  opening note covers. We checked that note against the results file: the
  2026-2028 base rows last moved in v4.9 (2028 moved in v4.8 and v4.9).
- Run counts: 31 captions give a number of runs or draws. Each one matches
  the "draws" of its script's inputs and output (gap model 200,000, chip
  model 50,000, chain 40,000, HBM 20,000, and so on).
- Dates: for each caption with an as-of or run date we listed the commits
  that changed its source files after that date. Each change sits in a part
  that the chart does not show (scenario rows, new cross-checks, a new
  section, a text field), so no date moves. The three main-tab charts dated
  "model v4.11, 2026-12-13" show base rows that have not moved since then.
- Sources: we looked for each of the 2,289 numbers with decimals in the
  charts' data in the files that each chart's manifest line lists. Six
  charts read a file that the line did not list: the arrivals chart and the
  WS22 chart (the gap results), the HBM check chart (its 2028 HBM and
  packaging rows, `supply/hbm/out/hbm_balance.json`), the electricians
  chart (its SemiAnalysis rows, `supply/labor/out/labor_outside_check.json`),
  the measured-share chart (its measured quarters,
  `supply/us_share/inputs/epoch_imports_extract.json`) and the rack chart
  (its vendor-plans line, 50.1 GW, `supply/accelerators/out/plan_2027.json`;
  the racks script draws the plan again, median 50.0). The six lines now
  list them, so the scan sees a change in those files. Nine charts work some
  numbers out: running sums, a remainder, region sums, ratios, a midpoint,
  and order dates as year fractions. Each one is traced by hand and listed.
- Rounding edges: the WP93 rule shows a value that sits exactly on a
  rounding edge with one more decimal (a stored 0.325 is 32.5%). The binding
  chart showed 35%, 33% and 65% for power, money and the chip side in 2027,
  and rack assembly short in 0% of runs; it now shows 35.5%, 32.5%, 64.5%
  and 0.5%. Three scripts did not follow the rule: the binding map's table
  (Python's round gave 32% and 0%), the audit and the DB tab (half-up gave
  33%). They now show the edge: 3 values in the binding table (money 2027
  32.5%; rack assembly short in 0.5% of runs in 2027 and 2028), 29 in the
  audit's markdown output (for example on-site 2027 10.5%, money 2027 32.5%
  and case rows such as `grid_v4_7` 2028 92.5%) and 9 in the DB tab. Where
  shares add to 100% (the 2028 depth weights by grade), one share on an
  edge puts the whole year at one decimal, so the parts still add up: 6.5%,
  9.4% and 84.1% (base 4.8%, 8.8% and 86.4%), not 6.5%, 9% and 84%. No JSON
  value moves. The supply tab's text had the same three shares (now 64.5%,
  35.5% and 32.5%).
- One stale number: the supply tab's grid section said that power binds in
  2026 in 99% of runs. That was v4.3 and v4.4; since v4.5 it is 96%. Fixed.
- Text: the main tab's current-state text names an older model version 122
  times. Each one gives a past value or a value that v4.11 leaves the same:
  v4.11 changed no 2026-2028 row in any case and no power-side input, as the
  tab's Method section says. The summary report names older versions only in
  its table of model versions.
- Output files: one output file describes itself with an old version. The
  binding map said "re-run 2026-12-12 on gap model v4.7", but it reads the
  current gap results (v4.11). The script now says so, and its grid and
  on-site links say since which version the gap model has them. Only those
  strings move in `supply/binding_map/out/binding_map.json`.

New in `docgen/chart_scan.py`: a label check and a value check. With
markdown exports of the tabs (`main=<file>`, `supply=<file>`,
`recon=<file>`, `rent=<file>`) and, optionally, the folder of chart code,
the scan lists each model version that a chart's caption or code names. A
version that is not the manifest's "model_version" and not on the chart's
"labels_ok" list is a label hit. A chart whose caption the scan cannot find
is listed too: its title moved. With the code folder, the scan also looks
for each number with decimals in a chart's data in its listed sources (at
the number's decimals, half-up, at scale 1, 100, 0.001 or 1000) and lists
the numbers it cannot find. The manifest's "values_ok" list holds the
worked-out numbers that a hand check traced (the number, or "key:<name>"
for all numbers under one key), and the chart's "check" note says how. A
number found can still be a chance match: the check shows that each number
has a place to come from, not that the chart is right. The manifest now has
"model_version" (v4.11), "labels_ok" for 18 charts and "values_ok" for 9.
After the next model version, set "model_version": every chart that names
v4.11 is then a hit until someone checks it.

How to run: from `ai-power-vs-chips/`, `python3 -I docgen/chart_scan.py
auto docgen/charts_manifest.json <out.json> <code_dir> main=<main.md>
supply=<supply.md> recon=<recon.md> rent=<rent.md>`. The code folder holds
each chart's code as `<widget>.jsx` (the doc's widget read); the exports
come from the doc's Export menu (markdown). Without the code folder the
scan checks the captions only.

### Chart audit: every chart's data against the repo outputs (WP103; 2026-12-20)

Result [I]: 9 of the doc's 65 charts and diagrams showed a number or a label
that no longer matched the repo, and the text beside one more chart did not
add up. All are fixed in the doc. None moves the call, its weights, the book,
an entry level or a stance. The stale scan of WP66 reads the text of the
tabs, not the data inside a chart, so no chart had been checked since it was
drawn.

How we checked [E]:
- We read each chart's code from the doc and mapped it to the repo files its
  numbers come from (now in `docgen/charts_manifest.json`).
- For each chart we found the commit at which it was last published. We then
  listed each number in its code that equals an old value of a changed output
  at that commit (at the number's own decimals) but not the value now, and
  checked each hit by hand. Most were other values that round the same.
- We checked the charts with no hit value by value against their outputs.
- We read each chart's labels, as-of dates and model versions, and the text
  beside each chart that changed. Where a shown value sat near a rounding
  edge, we re-ran the script in a scratch copy of the repo for the raw value
  (the WP93 rule: round once, from raw values).

Stale numbers and labels [E]:
- Main tab, four worlds: the rent numbers were from before WP72 and WP74.
  The 2028 rent pool is $1,176B, $1,645B, $945B and $1,200B by world (were
  $1,190B, $1,660B, $956B and $1,211B); the power side's part is $66B where
  power arrives and $55B where it is slow (were $76B and $62B).
- Supply tab, electricians (WS9): the need rows were from before the WP102
  rebuild: 47,800 in 2026 and 75,600 in 2027 (were 47,900 and 75,700).
- Supply tab, on-site power in 2029-2030 (WS20): the end-2028 P10 is 30.6 GW
  (was 30.7; the Frontier move of 18 December).
- Supply tab, the WS16 bridge: 2029-2030 were from before WS20 set the
  2029-2030 on-site path. Against v4.6, on-site load gains 0.70 GW in 2029
  and 0.78 GW in 2030 (were 0.49 and 0.55), and the 2030 double count is
  1.07 GW (P90 2.26; were 1.08 and 2.33). Net: +0.1 to +0.2 GW a year to 2029
  and -0.3 GW in 2030 (was +0.1 to +0.25 GW a year to 2028 and -0.5 GW in
  2030). Beside it, the cumulative double count for 2026-2030 is 2.1 GW
  (1.1-4.1; was 2.2, 1.1-4.2), and two bullets give model v4.11's idle power:
  10.0 GW at end-2028 (P90 33.4), and at end-2030 30.5 GW in the bridge_fast
  case against 36.6 GW in the base (were v4.7's 10.4, 34.2, 42.0 and 48.3).
- Supply tab, the WS21 money cases: the gaps and chances were from model
  v4.10. In v4.11 the 2030 gap in the base is -12.9 GW and chips bind in 83%
  of runs (were -14.3 GW and 86%). In the other eleven cases the gaps narrow
  by 1.0-2.0 GW and the chances fall by 1-6 points. The fill line is about
  76 GW (was 79): 2030 power for AI over the 2030 US-to-global chip ratio
  (0.60). The case table below the chart had the v4.11 values since 15
  December; its heading and the chart's caption now say v4.11.
- Supply tab, the release calendar: its "Today" marker sat at 11 December.
  It now says "As of 20 Dec", the releases that are out are faded, and it has
  the two dated releases that `supply/trackers/out/trackers.json` added
  (ERCOT's last day for Batch Zero withdrawals and cuts, 29 January 2027
  [F]; FERC's transmission pricing for computational loads, 3 March 2027
  [F2]).
- Supply tab, US share (WS12): the model panel said "share used, 2026-2030",
  but since v4.11 the model takes 2029-2030 from WS22. The panel head now
  says "WS12 path (2029-2030: see WS22)".

Rounded twice [E]:
- Reconciliation tab, the 20 worlds (chart and table): the SemiAnalysis-like
  power path sums to 299 GW for 2026-2030 (was 298; raw 298.6). The column
  now says that it is the sum of the yearly medians (the scorecard's 173 GW
  is the median of the sum). The government pace gives 77.3 GW for 2026-2028
  (was 75.6, which no current output gives), against Morgan Stanley's 73 GW.
  The same text in `recon/inputs/outside_reports.json` is fixed, and
  `recon/out/recon.json` is rebuilt (only that text moves).
- Reconciliation tab, the text beside the gap bridge: "40 GW of the 75 GW",
  25 GW and 11 GW added to 76. It now gives the chart's steps: 39.6 GW of
  75.4 GW, 25.2 GW and 10.6 GW (53%, 33% and 14%).
- Main tab, regions: the chips added by region (data values with two
  decimals) were differences of rounded values. Rounded once they are 12.02,
  7.19, 6.66 and 0.23 million H100e for ERCOT, PJM, WECC and NY/NE (were
  12.03, 7.18, 6.65 and 0.24). The labels and the 42.9 total do not move.

What does not change [I]: the call, its weights, the book, the entry levels
and the stances. Each move sits inside one chart's topic. The outputs that
the call reads did not move.

New: `docgen/chart_scan.py` and `docgen/charts_manifest.json`. The manifest
lists every chart (tab, widget, embed, title), the repo files its numbers
come from, and the workstream that last checked it ("checked"). The scan
compares each chart's sources at the commit of that check with the files
now. It lists the charts whose sources changed and, with the charts' code
saved as files, the numbers that match an old value but not the new one. It
finds old numbers only: a stale as-of date, a model version or a label that
no longer fits needs a read of the chart, and the caption sits in the doc.
Two charts were mapped to too few files (the WS21 chart to the money output
only, the regions chart without the site list); the manifest now lists
those files. One base commit for all charts misses a chart whose output
moved before that base (the WS16 bridge's output moved on 13 December, a day
after the chart was drawn), so each chart keeps its own check.

How to run: from `ai-power-vs-chips/`, `python3 -I docgen/chart_scan.py
auto docgen/charts_manifest.json <out.json>` lists the charts whose sources
moved since their last check. Save the code of each listed chart (the doc's
widget read) as `<code_dir>/<widget>.jsx` and run it again with `<code_dir>`
as a fourth argument for the numbers to check. When a chart is fixed or
checked, set its "checked" to that workstream.

### Rebuild check: every script re-run from the repo's inputs (WP102; 2026-12-20)

Result [I]: the repo rebuilds from its own inputs, and the call does not move.
We re-ran every python line of the run block in "How to run" below, in order,
from the repo's inputs and the dated download folders. 102 lines ran in pass 1
with no failure, and pass 2 changed nothing (a fixed point). 24 output files
had gone stale since their inputs last moved. Every move is small: levels move
by about 1% or less, and one growth rate by 4 points. Data-center builds need
47,800 electricians in 2026 (was 47,900), and the on-site nameplate that
drives step-up and pad-mount units is 12.1 GW in 2027 (was 12.2 GW). No number
of the call, its weights, the book or a stance moves.

What the check does [E]:
- `rebuild/rebuild_check.py` (new) reads the lines between the fences of "How
  to run" below. It skips installs, downloads, the PDF render and the stale
  scan, and it maps each download folder that the block names to a dated
  folder given on the command line.
- `rebuild/trace_run.py` (new) runs one script under an open hook and records
  the repo files that the script opens to read and to write. After each line,
  the check hashes every file of the project (not `data/`), so each change has
  one line.
- Pass 1 runs every line. A change is "stale on its own" when the line read no
  file that an earlier line had changed, and "cascade" when it did. Each later
  pass re-runs, in block order, only the lines that read a file that changed
  after they last ran, up to a pass that changes nothing (at most four passes).
- It writes `rebuild/out/rebuild_check.json` and `.md`: each changed file with
  its line and why, the lines that read a file before the line that first
  writes it, the loops (scripts that read each other's outputs) and a
  dependency order.
- `--plan` prints the command of each line, or why it is skipped, and runs
  nothing. `--order <traces folder>` tests the order of the block against the
  traces of an earlier run.

Run results [F] (our run, 2026-12-20; 117 lines in the block, 15 skipped):

| Pass | Lines run | Failed | Files changed | Seconds |
| --- | --: | --: | --: | --: |
| 1 | 102 | 0 | 24 (26 changes) | 2,985.9 |
| 2 | 4 | 0 | 0 | 1.4 |

Pass 2 re-ran `supply/labor/build_labor.py`, `sites/site_ledger.py` and the
catalog (twice), because a file that each reads changed after it ran in pass 1.

Stale outputs and their causes [E] (pass 1; the first three are "stale on its own"):
- `supply/transformers/out/transformers_balance.json`: it had not run since
  the turbine output moved. New on-site nameplate, which drives step-up and
  pad-mount units: 12.1 GW in 2027 (was 12.2) and 22.0 GW in 2028 (was 21.8).
  Unit substations 15,313 in 2027 and 20,315 in 2028 (were 15,332 and
  20,286); step-up units (GSUs) for aeroderivatives and engines grow 188% in
  2027 (was 192%).
- `supply/labor/out/labor_balance.json`: it had not run since small moves in
  the gap and turbine outputs. Electricians needed: 47,800 in 2026 and 75,600
  in 2027 (were 47,900 and 75,700); supply against need 2.62x in 2026 and
  1.71x in 2027 (were 2.61x and 1.70x); where electricians run short,
  power-on falls 10.9% in 2028 (was 10.8%).
- `supply/credit/out/market_check.json` and `.md`: older than
  `supply/credit/out/credit_balance.json`, which they read. Oracle's chance of
  idle-power cash above 10% of its operating cash flow at on-time base rates:
  6.3% in 2029 and 12.5% in 2030 (were 6.2% and 12.4%); the doc shows whole
  percents (6% and 12%), which do not move.
- Text only: the shock table, the Texas freeze test and the ERCOT side run
  changed only in text that they copy from their inputs (the WP43 and WP44
  notes of the screen inputs; the "why" text of
  `recon/inputs/outside_reports.json`). The tool files them as cascade,
  because a file that they read changed earlier in the pass, but they were
  stale before the run.
- Cascade from the moves above: the gap model's labor_binds case (2028 gap
  -8.0 GW, was -8.1; the base does not move), the binding map, the WS9
  outside check (its P90 hours move by 1-2 hours; the doc's rounded values
  stay), the WP40 mechanical check, the rent model (the electrician ratios
  above), the catalog and its ledger, the 2027-2028 audit (the electricians
  row moves the 2028 gap by +4.2 GW, was +4.1) and the summary report.

The run order [E]: the block is now in dependency order (a topological order
of the traced reads and writes; the run lines keep their arguments). Ten
scripts that wrote committed outputs were not in the block: the 2029-2030
room, valley-link and risks scripts, the four money checks (backlog, lab
payer, funding, money ladder), the GPU rent check, the break-even weights and
the capex-guide reading. They are in it now. 54 reads of a file come before
the line that writes it, in 6 lines, and all of them are inside three loops:
the model loop (`supply/money/build_money.py`,
`supply/us_share/build_us_share.py`, `supply/labor/build_labor.py`,
`model/gap_model_v4.py`, `supply/dram/build_dram.py`), the site loop
(`sites/site_ledger.py`, `sites/ontime_backtest.py`, `sites/texas_freeze.py`,
`sites/arrival_rates.py`) and a loop of 21 scripts around the catalog, the
rent model, the chain and the market checks. The second pass of the check
closes them. On the old block (commit eeb7fbf), with the traces of this run,
`--order` counts 143 such reads, 91 of them outside any loop (in 16 lines), so
one pass in block order could leave an output stale. Every other script in
the repo is a helper that only prints (`gov/eia_peek.py`, `gov/pjm_ll.py`,
`gov/pjm_mid.py`), a shared module (`sites/gap_head.py`), a download script or
an old model version.

A rounding fix [E]: `supply/labor/mechanical_check.py` (WP40) rounded some
values twice. It now rounds once from raw values, and a value exactly on a
rounding edge shows one more decimal (the WP93 rule). Electricians bind in
21.5% of 2028 draws (the raw value is 0.215; it showed as 21%); mechanical
crews become the tighter trade only below a capable share of about 0.58 (was
0.57). In the WP40 table the 2027 ratio of mechanical crews to need is 0.44
(0.21-0.93; the low end was 0.22), the 2028 mechanical need is 66 thousand
(37-112; was 65) and the 2028 ratio is 0.54 (0.27-1.15; the high end was
1.14).

A wording fix [E]: the WP40 bear case on the supply tab mixed two scales. It
now says that mechanical crews bind in 45% of 2028 draws, that these draws
include every draw where electricians bind, and that on WS9's scale (20% for
electricians alone, against 21.5% in this reduced form) labor as a whole binds
in about 41% of 2028 runs.

Report dates [E]: the summary report is dated 20 December 2026. Its book,
entry-level, hurdle-band and January-guide headings now read their date from
`book_check.json` and `guide_book.json` (19 December 2026, the date of the
price files), not from the report date. Its footer said that the outside
figures were as of 18 December; it now reads that date from
`recon/out/recon.json` (19 December 2026) and the share-price dates from
`book_check.json` (7 to 18 December 2026).

Doc numbers [E]: `docgen/stale_scan.py` on fresh exports of the main,
supply, rent and database tabs (base `eeb7fbf`, the 13 changed JSON outputs)
found no shown number that this run made stale beyond those above. One step
further back it did: the turbine output that left the transformer balance
stale moved on 18 December (the Frontier row moved 0.3 GW of on-site
nameplate from 2027 to 2028), and five places in the doc still gave WS7's
check from before that move. The main tab's power-side paragraph and its
on-site table, and the supply tab's on-site lead and chart, now read 12.0 GW
(8.8-15.7) in 2027 and 22.0 GW (15.8-28.8) in 2028 (were 12.2 (8.9-15.8) and
21.8 (15.7-28.7)); the chart's project lens reads 13.4 (8.0-19.5) and 23.1
(14.0-33.2) GW (were 13.6 and 22.9), as the supply tab's project table
already did. The supply tab's case bullet now gives P(chips bind) 73% in
2027 on model v4.11 (was 74% on v4.9); 2028 stays 95%. Each value is rounded
once from the raw draws of `supply/turbines/build_turbines.py`. The gap
model's base on-site input did not move, so the call does not move.

Reading [I]: a script that is not re-run after its inputs move can leave a
shown number a digit off, as here; none of the stale outputs fed the call.
The check now runs after each workstream that changes a script or an input of
the block, and at least once a week (WORKPLAN, "After every workstream").

Conviction: unchanged.

What changed:
- `rebuild/trace_run.py`, `rebuild/rebuild_check.py`,
  `rebuild/inputs/rebuild_inputs.json` (hand-kept) and `rebuild/out/` (new).
- `README.md`: the run block in dependency order with the ten scripts added,
  the note after it (the dated folders and the command), the files table and
  this section.
- `supply/labor/mechanical_check.py` and its outputs (the rounding fix).
- The regenerated outputs listed in `rebuild/out/rebuild_check.md`.
- `docgen/gen_summary_report.py`: the report date, the four book headings and
  the footer (above).
- `catalog/registry.json`: a new asset, rebuild_check. The catalog has 61
  assets in 354 files; the ledger keeps 58 rows.
- The doc: the supply tab (transformer table and growth rates; electrician
  need, ratios and slips; the WP40 lead, table and bear case), the
  binding-map chart (three electrician rows), the rent tab (two ratios), the
  electricians row and its signpost on the main tab, the main tab's date and
  call line, the 105th change log and the database tab (an asset row, its
  limit, a dated paragraph, the depth-check row and the count); WS7's
  on-site check in five places (the main tab's power-side paragraph and
  on-site table, the supply tab's on-site lead, its case bullet and its
  chart).

Checked and not folded:
- Feeds swept at about 01:00 UTC on 20 December 2026 (PJM Inside Lines,
  SemiAnalysis, Tom's Hardware, Utility Dive, EIA Today in Energy, DOE, Epoch
  AI, GE Vernova, TrendForce, ERCOT): nothing new since the 22:43 UTC sweep
  of 19 December (WP101).

Open: (a) the check after each workstream that changes a script or an input
of the block, and weekly; (b) a child process's own reads are not traced, so
a script that starts another script is checked only on the files named in its
arguments; (c) a new Epoch or agency download gives new numbers: name its
dated folder in the command (WORKPLAN row 120).

How to run (from `ai-power-vs-chips/`; about 50 minutes for pass 1; the
export is optional):
```
python3 -I rebuild/rebuild_check.py rebuild/inputs/rebuild_inputs.json <work_dir> <main tab export.md> data/epoch=data/epoch_20261215 data/epoch_chips=data/epoch_chips_20261218_s17 data/epoch_imports=data/wp102_epoch_imports data/gov=data/wp102_gov data/census_ft900=data/wp102_ft900
python3 -I catalog/build_catalog.py
```

Sources: none new (our scripts and inputs; the dated download folders named
above, not in git).

### Units held open by DOE's emergency orders against the 2029-2030 room (WP101; 2026-12-19)

Result [I]: retirements drive MISO's tightening, load growth drives PJM's,
and DOE's coal orders only help the first. DOE's three orders of 19 December
2026 keep 1.49 GW of MISO coal (summer) and 0.43 GW in Colorado available into
March 2027. With the orders that NERC lists for Michigan, Pennsylvania and
Washington, 4.68 GW of summer capacity is held open: 2.82 GW in MISO,
0.76 GW in PJM, 1.10 GW in the West and none in SPP. NERC leaves these units
out of its resources. If the orders run to 2030, MISO's 2030 P90 gap on our
path as dated about closes (-2.3 GW becomes -0.1 GW) [S]. PJM stays 9.9 GW
short in 2030 at P50 even if nothing retires after summer 2026. No model
number moves and the call is unchanged.

Facts [F] (pages read; each quote is checked by the script against the saved
page or the PDF):
- DOE, 19 December 2026: a new order keeps one unit of a two-unit Minnesota
  coal plant (1,703 MW nameplate for both units) available from 31 December
  2026 to 31 March 2027 (MISO). Renewals keep more than 950 MW of coal at two
  Indiana plants (due to shut at the end of 2025; under orders since 23
  December 2025) available from 19 December 2026 to 18 March 2027 (MISO), and a
  Colorado unit (more than 446 MW; due to shut at the end of 2025; 77,260 MWh
  in January-September 2026) from 26 December 2026 to 24 March 2027 (the order
  directs SPP; EIA and NERC place the unit in the West). DOE says nearly 25 GW
  of coal and other dispatchable plant has been "saved from going offline"
  since January 2025; that figure is wider than the units under orders.
- NERC, 2026 Summer and 2026-2027 Winter Reliability Assessments: six plants
  are under 202(c) orders (Michigan, Indiana twice, Pennsylvania, Washington,
  Colorado; Table 5 gives the order ends), and "These plants and units were
  not incorporated into the anticipated resources" of their areas. NERC's
  2025 long-term table drops a unit once its owner gives a formal retirement
  notice (resource categories, PDF page 168), so we read the held units as
  outside its 2029-2030 room too [I].
- EIA-860M (October 2025 and 2026 lists; matched on plant and generator codes,
  totals only): the held MISO units are 2.82 GW of summer capacity, which is
  all of the MISO coal that the October 2026 list dates to retire in 2026.
  2.14 GW of them had dates at the end of 2025 or early 2026 on the October 2025
  list; the owners moved the dates to late 2026 as the orders ran on. MISO
  coal listed to retire later: 2.37 GW in 2027, 4.75 GW in 2028, 1.13 GW in 2029
  and 0.88 GW in 2030. EIA's nameplate and winter MW agree with NERC's Table 5
  within 1 MW for every listed plant.

Room on our path at the reference margin, GW (below zero is short) [E] / [S]:

| Case | MISO 2029, P50 / P90 | MISO 2030, P50 / P90 | PJM 2029, P50 / P90 | PJM 2030, P50 / P90 |
| --- | --: | --: | --: | --: |
| NERC as printed (WP88) | 3.3 / -1.4 | -4.3 / -11.3 | -6.1 / -11.8 | -15.4 / -24.3 |
| Newer lists as dated (WP91, WP92) [E] | 8.5 / 3.9 | 4.8 / -2.3 | -2.6 / -8.3 | -11.9 / -20.8 |
| At WP87's arrival rates [E] | 7.4 / 2.8 | 2.7 / -4.3 | -4.3 / -10.0 | -12.8 / -21.6 |
| As dated, units under DOE orders kept [S] | 10.8 / 6.2 | 7.0 / -0.1 | -2.0 / -7.7 | -11.3 / -20.2 |
| At the rates, units under DOE orders kept [S] | 9.7 / 5.1 | 5.0 / -2.1 | -3.7 / -9.4 | -12.2 / -21.0 |
| As dated, no retirements after summer 2026 (upper bound) [S] | 19.1 / 14.5 | 20.4 / 13.4 | -0.5 / -6.2 | -9.9 / -18.7 |

How the cases work [E]: a held unit adds its EIA net summer MW, divided by one
plus the area's reference margin, to WP91's (PJM) and WP92's (MISO) newer-list
cases. 0.38 GW of new gas turbines at one held MISO plant (dated December 2027;
approved, not started) may use the held units' grid connection, so the held
case nets it out. The upper bound adds back NERC's whole fall in
existing-certain capacity from summer 2026 (MISO 14.9 GW by 2030, from 123.5 to
108.6 GW; PJM 1.8 GW; SPP 0.27 GW) and the held units dated before summer 2026
(MISO 2.14 GW, PJM 0.76 GW). SPP has no held unit, so its rows do not move
except in the upper bound (+0.2 GW); they stay as in WP92.

Reading [I]:
- MISO: the held units are about the size of MISO's 2030 P90 gap as dated, and
  the fall in NERC's MISO existing-certain capacity (14.9 GW to 2030) is
  larger than our P50 MISO data-center add to 2030 (11.0 GW). So in MISO the
  federal tool works: renewals to 2030 make MISO the region with the most room for the
  2029-2030 build. At WP87's arrival rates MISO is still 2.1 GW short at P90
  with the held units; the new gas arriving on time matters more.
- PJM: NERC's PJM existing-certain capacity falls only 1.8 GW from 2026 to
  2030, so no retirement order can close its 12-13 GW gap at P50 (as dated
  and at the rates). PJM's
  2029-2030 shortage is load growth against slow new build. For the PJM plant
  owners, the 2029-2030 scarcity does not rest on retirements, so DOE's
  retirement orders do not weaken it.
- The call: unchanged. Power has room in MISO and SPP in most cases, and PJM,
  the binding region, stays short. That supports "chips bind" in 2029-2030 at
  the national level and says where the build can go when PJM cannot take it.
- Policy risk [S]: each order runs about 90 days. The held case needs
  renewals past January 2029, when the administration changes, and no court
  ruling against them.

Conviction: unchanged. The held case is [S]; the as-dated and at-the-rates
rows of WP91 and WP92 stay the central reading for 2029-2030.

Checked and not folded:
- DOE's Tennessee order of 15 December 2026 (WP65): the air permit lets one of
  its two units run at a time, and EIA's October 2026 list already dates the
  units' retirements to the end of 2028 and 2034, so it adds nothing to NERC's
  table.
- The Pennsylvania order: NERC lists it to 20 November 2026; a renewal was not
  read, so its 0.6 GW in PJM is shown only in the held rows.
- Feeds swept at about 23:00 UTC (PJM Inside Lines, SemiAnalysis, Tom's
  Hardware, Utility Dive, EIA Today in Energy, Epoch AI, GE Vernova,
  TrendForce, ERCOT): nothing new since the 19:28 UTC sweep (WP96) that bears
  on a bottleneck.

What changed:
- `gov/doe_held_units.py` (new) reads EIA's October 2025 and 2026 workbooks
  (operating and planned sheets), NERC's three assessments (pdftotext; each
  quote and Table 5 value checked against its page), DOE's saved pages (each
  quote checked) and the WP88, WP91 and WP92 outputs. It asserts the held
  totals, the match with NERC's and DOE's figures, the held share of MISO's
  2026 coal retirements, the same-plant units, each sentence of the reading,
  and that no plant, owner or county name reaches the outputs.
- `gov/inputs/doe_held_units.json` (new, hand-kept): the eight orders (state,
  market, EIA codes, NERC Table 5 values, order dates), the 7 NERC and 10 DOE
  quotes, the cut-off date and the check values.
- `gov/out/doe_held_units.json` and `gov/out/doe_held_units.md` (new): the
  held units, the cases, the reading and the signposts.
- `catalog/registry.json`: a new asset, gov_doe_held_units. The catalog has
  60 assets in 349 files; the ledger keeps 58 rows.
- The doc: a new MISO and PJM bullet in "Reserve margins by region", a
  signpost row in "Added on 2026-12-09", the 104th change log and the
  database tab (an asset row, its limit, a dated
  paragraph and the count). The summary report: two sentences in the PJM and
  MISO bullet of the where-and-when section.

Open: the order renewals (Michigan by 12 February 2027; Washington by 11
March; Indiana by 18 March; Colorado by 24 March; Minnesota by 31 March), the
Pennsylvania renewal, NERC's 2026 assessment (about January 2027; does it
count units under orders?) and the held units' dates on each EIA-860M list
from 23 December 2026 (WORKPLAN row 119).

How to run (from `ai-power-vs-chips/`; about 15 seconds):
```
python3 -I gov/doe_held_units.py gov/inputs/doe_held_units.json gov/out/doe_held_units.json gov/out/nerc_margins.json gov/out/pjm_newer_lists.json gov/out/miso_spp_newer_lists.json gov/inputs/eia_pipeline.json data/wp87_eia860m data/nerc_ltra_20261218 data/wp101_sweep
```

Sources:
https://www.energy.gov/articles/energy-department-keeps-minnesota-coal-plant-online-prevent-blackouts [F] ;
https://www.energy.gov/newsroom [F] (the Indiana and Colorado orders of 19 December 2026) ;
https://www.nerc.com/globalassets/our-work/assessments/nerc_sra_2026.pdf [F] ;
https://www.nerc.com/globalassets/programs/rapa/ra/2026-2027_wra.pdf [F] ;
https://www.nerc.com/globalassets/our-work/assessments/nerc_ltra_2025.pdf [F] ;
https://www.eia.gov/electricity/data/eia860m/xls/october_generator2026.xlsx [F] ;
https://www.eia.gov/electricity/data/eia860m/archive/xls/october_generator2025.xlsx [F] .
The plain downloads are kept in `data/wp101_sweep/`, `data/nerc_ltra_20261218/`
and `data/wp87_eia860m/` (not in git).

### Micron's memory case inside each world of the guide reading (WP100; 2026-12-19)

Result [E]: in WP99, Micron moved with the January guide sum by the world
weights only (one memory case per world). Now each world's memory case also
moves with that world's chips after the guide, at the memory model's own
response to the global chip count. Micron's world-weighted return with no
rent after the path (k = 0) clears 10% at a sum of $1,174B or more (WP99:
$1,178B), still a 34% chance on our weights; with the 2029 response also
applied from 2027 (an upper bound), at $1,170B (35%). At $1,100B, about the
consensus, it is 6.8% (WP99: 6.7%). From $1,000B to $1,300B the move inside
the worlds is 0.3 points or less (k = 0) and 0.7 points or less (rent kept); over
the whole grid it is at most 1.2 and 3.1 points, at the low end ($800B). On our
map, Micron now runs from 4.3% / 46.1% at $1,000B to 5.4% / 48.7% at
$1,300B (4.6% / 46.8% with no guide). Nvidia and Broadcom do not change. No
model number moves, and the book's groups and stances stay the same.

Micron, world-weighted return a year (k = 0 / rent kept) and world-weighted
buy level, by mode; our map in the last column [E]:

| Guide sum | Weights only (WP99) | Inside each world (WP100) | Response from 2027 (upper bound) | Our map (WP100) |
| --- | --- | --- | --- | --- |
| none (the book now) | 10.1% / 55.8%; $691.13 | 10.1% / 55.8%; $691.13 | 10.1% / 55.8%; $691.13 | 4.6% / 46.8% |
| $950B | 3.5% / 42.9%; $599.68 | 3.0% / 41.6%; $593.63 | 2.5% / 41.2%; $587.24 | 4.0% / 45.5% |
| $1,000B | 4.4% / 44.6%; $612.11 | 4.2% / 43.9%; $608.97 | 3.9% / 43.8%; $605.77 | 4.3% / 46.1% |
| $1,033B (2027 turns to chips) | 5.1% / 46.0%; $621.54 | 5.0% / 45.7%; $620.17 | 4.9% / 45.6%; $618.81 | 4.4% / 46.5% |
| $1,055B (our four modes) | 5.6% / 46.9%; $628.32 | 5.6% / 46.9%; $628.11 | 5.6% / 46.8%; $627.90 | 4.6% / 46.8% |
| $1,100B (about the consensus) | 6.7% / 49.1%; $643.84 | 6.8% / 49.5%; $645.53 | 7.0% / 49.6%; $647.21 | 4.8% / 47.2% |
| $1,110B (the P50 of the sum on our weights) | 7.0% / 49.7%; $647.91 | 7.2% / 50.1%; $649.95 | 7.3% / 50.2%; $651.96 | 4.8% / 47.3% |
| $1,212B (2028 turns to power) | 13.0% / 61.5%; $731.95 | 13.3% / 62.2%; $735.00 | 13.5% / 62.4%; $738.02 | 5.2% / 48.1% |
| $1,225B (the ample signpost) | 14.3% / 64.2%; $750.45 | 14.6% / 64.7%; $753.04 | 14.8% / 64.8%; $755.66 | 5.2% / 48.2% |
| $1,300B | 19.9% / 75.0%; $827.50 | 19.8% / 74.9%; $827.07 | 19.8% / 74.9%; $826.93 | 5.4% / 48.7% |

Method [E]:
- The memory model (`supply/dram/build_dram.py`) now writes
  `ws25_2029_2030.chip_response_by_case`: for each case (base, makers, bear)
  and for 2029 and 2030, the median of four series with the global chip
  count at its P10 and at its P90 (2029: 36.8 and 65.5 GW; 2030: 36.9 and
  76.5 GW), and the arc elasticity ln(median at P90 / median at P10) /
  ln(P90 / P10). The rest of its output does not change (checked: the file
  is the same apart from the new key, and the run log is the same).
- Elasticities, base / bear (the makers' case is 0 in every series):
  2029: standard DRAM average price 0.37 / 0.46; standard DRAM bits sold −0.06 / −0.12; HBM bits sold 0.81 / 1.19; HBM price 0.23 / 0.28;
  2030: standard DRAM average price 0.42 / 0.53; standard DRAM bits sold −0.07 / −0.13; HBM bits sold 0.85 / 0.94; HBM price 0.30 / 0.36.
- Inside each world (`guide_book.py`): each world's memory case
  (caps_arrives and ample_slow: base; ample_arrives: makers; caps_slow: bear)
  moves with its money group's chip ratio after the guide (2027; the 2028
  ratio held for 2029-2030): each of the four series in 2029-2030 is
  multiplied by the ratio to the case's elasticity. In 2027-2028 the series
  do not move (contracts and the makers' plans), except the bear case's HBM
  bits (elasticity 1). The memory check's value and return code
  (`supply/dram/street_check.py`, run without its output step) solves the
  return and the buy level. Our map reads the base case with the 'ours'
  ratios.
- Modes: weights only (WP99's numbers, kept for comparison), inside each
  world (the main tables) and the 2029 response from 2027 (an upper bound,
  because contracts fix most of 2027-2028).
- Rejected: reading the guide as a move between the memory cases (base to
  bear or to the makers' case) would imply an elasticity of about 3.6, about
  nine times the memory model's own.
- Checks (27; 7 new): the memory check run here gives its stored case
  returns; the makers' case does not respond (all its elasticities are 0);
  unmoved cases give the book's world returns and levels; 5% more chips raise
  the base and bear cases' value and leave the makers' case as it is; the
  inside-world grid is the main grid's Micron; with no guide the three modes
  show the same returns; the inside-world points are the main table's Micron.
  The weights-only mode gives WP99's points, grid and crossing back (checked
  once against WP99's stored output).

Stances [I]: no change before the guides. On a sum of about $1,170B or more,
re-test a Micron long at the weighted level (WP99: about $1,180B); on our map
it still needs the memory rent to last. On a sum near the consensus or
below, keep Micron out at today's price.

Limits: reading B (a weak guide also slows the power build) is not mapped.
The response is the memory model's own (an arc elasticity over the chips'
P10-P90 in 2029-2030), a property of the model, not a measured market
elasticity. The makers' case does not respond, by the memory model's
construction (the makers hold their plan). NAND and the cost per bit do not
move with the chips. Micron's kept case stays an upper bound.

Outputs: `supply/power_street/out/guide_book.json` (`micron_inside_worlds`:
the rule, the case by world, the elasticities used by mode, the grid and the
crossings by mode, the largest moves; `display.micron_modes`),
`supply/power_street/out/guide_book.md` (a Micron table by mode) and
`supply/dram/out/dram_balance.json` (`ws25_2029_2030.chip_response_by_case`).
Doc: the main tab's January-guide section (lead, chart, table, note and a
new bullet), the conviction line of the decision page, the hundred-and-third
change log and the database tab (dated paragraph). Report: the same block on
the Decision page.

How to run: the memory model first (about 16 seconds), then the memory check
and `supply/power_street/guide_book.py` (about 2 seconds); the run order is
in "How to run" below.

### What the January capex guides do to the book (WP99; 2026-12-19)

Result [E]: the January sum of the four 2027 capex guides moves three of the
ten names in the book check, and Micron most. In WP98's central reading (the
guide moves the chips, not the power build), the seven power-side names do
not move. With no guide, Micron's world-weighted return a year at today's
price, with no rent after the path (k = 0), is 10.1%, on the 10% hurdle. A
sum of $1,178B or more lifts it over 10% (a 34% chance on our weights); at
$1,100B, about the consensus, it is 6.7%, and at $1,000B 4.4%. Nvidia's
weighted return with no rent after the path stays at 8.5-9.9% for sums from
$1,000B to $1,300B and passes 10% only at $1,405B or more (10%); with the
rent kept it stays at or above 10% for every sum of $951B or more (97%).
Broadcom's stays at 6.3-6.9% with no rent after the path; with the rent kept
it passes 10% at $1,129B or more (44%). Over the guide sums that our weights
expect, the mean weighted returns are the book's: the guide spreads the
returns but does not move their mean. No model number moves, and the book's
groups (on our map) and stances stay the same.

World-weighted return a year, k = 0 / rent kept [E]:

| Guide sum | Money-ample weight | Nvidia | Broadcom | Micron |
| --- | --- | --- | --- | --- |
| none (the book now) | 45% | 9.3% / 11.5% | 6.6% / 10.1% | 10.1% / 55.8% |
| $1,000B | 15% | 8.5% / 10.4% | 6.3% / 9.2% | 4.4% / 44.6% |
| $1,033B (2027 turns to chips) | 19% | 8.7% / 10.7% | 6.4% / 9.4% | 5.1% / 46.0% |
| $1,055B (our four modes) | 21% | 8.9% / 10.9% | 6.5% / 9.5% | 5.6% / 46.9% |
| $1,100B (about the consensus) | 27% | 9.2% / 11.2% | 6.6% / 9.8% | 6.7% / 49.1% |
| $1,212B (2028 turns to power) | 61% | 9.8% / 12.2% | 6.9% / 10.8% | 13.0% / 61.5% |
| $1,225B (the ample signpost) | 68% | 9.9% / 12.4% | 6.9% / 10.9% | 14.3% / 64.2% |
| $1,300B | 97% | 9.9% / 12.6% | 6.9% / 11.3% | 19.9% / 75.0% |

Buy levels [E] (the world-weighted value per share at 10% with no rent after
the path; the price in brackets), with no guide, then at $1,000B, $1,100B,
$1,212B and $1,300B: Nvidia ($119.22) $109.73, $100.36, $108.37, $116.78 and
$117.89; Micron ($678.07) $691.13, $612.11, $643.84, $731.95 and $827.50;
Broadcom ($391.05) $233.62, $217.54, $230.87, $245.51 and $248.30.

Method [E]:
- Weights. The book's four worlds are a product of two axes: money (caps or
  ample) and power (arrives or slow). The power split is the same in both
  money worlds (65% arrives; the script checks it), so a guide moves only the
  money axis. The money-ample weight at each sum is WP98's.
- Inside each world. The rent model builds each money world's chip volume
  from the weighted mean of its chip worlds' cell medians (gap model, recon
  grid). Here each cell median moves by its chip world's posterior-to-prior
  P50 ratio from WP98 (2027 and 2028; the at-capacity world's 2028 by its
  2027 ratio), and the chip worlds' weights inside each money world move to
  WP98's. Nvidia's and Broadcom's revenue in each world scales by that ratio
  (2027 by the 2027 ratio; 2028-2030 by the 2028 ratio), with the excess
  margin per unit kept. Each check's own value and return code, run without
  its output step, solves the return and the buy level. At $1,100B the 2028
  chips rise 2.4% in the money-caps worlds and 2.3% in the money-ample
  worlds. At $1,300B the money-ample worlds' 2028 chips fall 2.5%, because
  $1,300B is below the $1,381B that the money x 1.3 world implies.
- Our map reads the 'ours' chip world. Far above our modes that world keeps
  little weight (3% at $1,300B), so the weighted returns are the measure.
- Micron's world returns are the rent model's memory cases (one case per
  world), so only the weights move them; on our map it stays at 4.6% / 46.8%.
- Variant: if the guide moves only 2027-2028 revenue, Nvidia's weighted
  return is 8.8% at $1,000B (not 8.5%) and 9.7% at $1,225B (not 9.9%).
- The hurdle band (WP79): Micron's crossing (k = 0) is $1,140B at 8% and
  $1,203B at 12%; Nvidia's is $911B at 8% and $1,074B at 9%.
- Checks (20): the power split, the prior weights, the rent model's chip
  paths (to its 0.1 GW rounding), each check's stored returns, the book's
  world and weighted returns and levels with no guide, the rebuilt
  distribution of the guide sum against WP98's nine stored points (within
  0.25 points), the mean money-ample weight over that distribution (45.1%
  against 45.0%), the mean weighted returns (the book's), and the chart
  rows (`display.grid`) against the named points where the sums meet.

Stances [I]: the stances do not change before the guides. Micron is the name
the guide decides: on a sum of about $1,180B or more, re-test a Micron long on
the money-ample worlds (on our map it still needs the memory rent to last); on
a sum near the consensus or below, its weighted case is under the hurdle at
today's price. Nvidia needs a lower price, not a stronger guide: its weighted
buy level stays under the price for every sum up to $1,300B. Broadcom's buy
level stays 36.5-44.4% under the price.

WP98 open (d), first evidence [E]: 57% of the 2027 power in the site ledger
(16.4 of 28.8 GW) is grade 1 or 2: a named site with a 2027 date, load dated
to 2027 in a utility's document, or an on-site plant with a permit and a
tenant, or with a signed contract. We read most of it as built or under way
before the guides arrive [I]. That supports reading A for 2027, but it does
not measure construction directly.

Limits: reading B (a weak guide also slows the power build) is not mapped;
the margin per unit stays as it is in each world; Micron has one memory case
per world.

Outputs: `supply/power_street/out/guide_book.json` (4 decimals; the display
block holds the shown values, each rounded once from the raw values) and
`supply/power_street/out/guide_book.md`. Doc: main tab section "What the
January capex guides do to the book" (chart, table and notes) and the
hundred-and-second change log; database tab (dated paragraph). Report: a block
after the hurdle band on the Decision page.

How to run (about a second), after `recon/capex_guide_reading.py` and
`supply/power_street/book_check.py`:
`python3 -I supply/power_street/guide_book.py`

WP100 (2026-12-19) also moves Micron's memory case inside each world; the
Micron numbers above are WP99's weights-only mode. See the WP100 section
above for the current ones.

### The January capex guides as a reading (WP98; 2026-12-19)

Result [E]: we read the January 2027 capex guides of Alphabet, Amazon, Meta
and Microsoft as one number, their sum (each on the company's own
definition; Microsoft's on a calendar year), and measured which sum turns
each year. In reading A (central), a sum of $1,033B or less turns 2027 to
chips ($986-1,042B for a guide error of 10% to 3%), and a sum of $1,212B or
more turns 2028 to power ($1,171-1,316B for an error of 3% to 10%). Between
the two, neither year turns. In reading B (the bound), no sum turns 2027
(41% to 49.6% from $800B to $1,500B) and 2028 turns at $1,227B. No model
number moves; the call, its weights and its conviction stay the same.

The link [E]:
- In the money model the four companies' 2027 capex sums to $996B (P10),
  $1,062B (P50) and $1,131B (P90). Its normal score correlates 0.70 with the
  score of the 2027 money ceiling; the 2028 ceiling adds nothing once the
  2027 ceiling is known.
- Each chip world implies its own sum: ours and the low case take the money
  model's draws; money x 1.3 needs $1,295-1,471B; the at-capacity world
  needs $1,039-1,225B (the capex that pays for every chip that supply can
  make in 2027, at our prices and shares).
- A guide has a lognormal error s_g around the sum that each draw implies
  (0.05 central; 0.03 and 0.10 for the ranges). A guide read 10% low is the
  face reading at G/0.9, so its turns are 0.9 times the face turns (the
  script asserts this).

Two readings [E]:
- Reading A (central): the guide moves chips only. Each chip world's chip
  triple (P50, P10, P90 for 2027 and 2028) moves to its posterior given the
  guide, and the chip-world weights move by the mean likelihood. The power
  draws stay. This is the method of WP62's money ladder. A January guide
  changes chip orders within the year, while most of the power that
  switches on in 2027 is built or under way [I].
- Reading B (bound): the guide moves chips and power together. The gap
  model's runs are read by their chip ranks, so the model's link between
  the chip and power draws (0.3) carries a weak guide into slower power as
  well. In our power and chip worlds the chance that chips bind in 2027 is
  flat across the deciles of the global chip draw (0.71 at the bottom, 0.73
  at the top, in a diagnostic run that is not stored), so no sum turns 2027.
- The script checks that each re-run world equals the stored results, that
  reading A with no guide equals the reconciled blend, and that a flat
  likelihood moves nothing.

Check against WP62 [E]: at reading A's 2027 turn ($1,033B), our 2027 money
median falls 2.2% (43.3 to 42.3 GW) and the weight on the money-ample
worlds falls from 45% to 18.5%. WP62 turns 2027 with a money factor of
0.9032 and the weights fixed. So WP98 confirms WP62's reading rule (a low
guide can turn 2027 by itself) under reading A, and reading B bounds it.

What our weights expect [E]: P10 $991B, P50 $1,110B, P90 $1,407B. The sum is
at or below the 2027 turn in 22% of outcomes and at or above the 2028 turn
in 29% (reading B: 27.5%). If the guides run 10% below the year's actual
capex, the reading-A turns are $930B and $1,091B. We have not yet measured
that gap for 2024-2026 (WORKPLAN row 116 (b)).

With the 2027 count of WP97 [E]: in reading A, guides of $1,100B and a count
of 23 GW leave 2028 at 52%; guides of $1,200B, 42%. Guides of $1,000B and a
count of 26 GW put 2027 at 56%.

Outputs: `recon/out/capex_guide_reading.json` (4 decimals) and
`recon/out/capex_guide_reading.md`. Doc: recon tab section 6 (paragraph,
chart with both readings, table and notes), the rule in section 11, the
top list and the files table; main tab top box, signposts intro,
conviction paragraph, the 2028 money item of the token test, the WP61
reading rule, the capex row of the signposts chart and the
hundred-and-first change log; database tab (dated paragraph). Report: the
conviction list, section 9, the catalysts row for the guides and the build
notes.

How to run (about 7-8 minutes), after `recon/build_recon.py` and
`recon/weights_breakeven.py`; it also reads the money ladder of WP62
(`supply/money/out/money_ladder.json`):
`python3 -I recon/capex_guide_reading.py . recon/out/capex_guide_reading.json
recon/out/capex_guide_reading.md`

### Break-even weights and the 2027 power count (WP97; 2026-12-19)

Result [E]: the world weights of the reconciled view are our judgment, so we
measured how far they must move to turn each year, and what one measured 2027
count of US power switched on does to them. 2028 turns to power when the
weight on the slow power worlds rises from 35% to 46%, or with a full-year
2027 count of 23 GW or less on our basis (22.2-23.4 GW for a count error of
10-25%). Money alone turns 2028 only if the weight on the money-ample chip
worlds rises from 45% to 78%. 2027 turns to chips when the slow weight falls
to 26%, or at a count of about 27 GW (26.7-27.2). No model number moves; the
call, its weights and its conviction stay the same.

Part A, the weights [E]:
- The reconciled odds are linear in the 20 world weights. We group the worlds
  as in the four-worlds table (power arrives: SemiAnalysis-like, ours,
  government pace; power is slow: 25 GW and 17 GW a year; money caps chips:
  low, ours; money is ample: money x 1.3, at capacity), keep the reconciled
  mix inside each group, and solve P(a, b) = 50% for a (the slow weight, now
  35%) with b held at 45%, and for b (the ample weight) with a held at 35%.
  The script checks that P(35%, 45%) equals the reconciled blend in
  `recon/out/recon.json`.
- Turn weights by year: 2027 a 26% (b 1%); 2028 a 46% (b 78%); 2029 a 49%
  (b 87.6%); 2030 a 45% (b 72.6%). No weight turns 2026.
- The smallest single moves of weight: 2027, 4.2 points from the 17 GW pace
  to the SemiAnalysis-like path; 2028-2030, 7.0-10.6 points from our power
  path to the 17 GW pace. On the chip side the smallest moves are 21.8-36.2
  points. So power evidence, not money evidence, settles 2028.

Part B, one 2027 count [E]:
- The script runs the model source up to the grid build (nothing is written)
  and re-runs the 20 worlds with the model's own seed. Each world's chance
  that chips bind, power P50 and chip P50 must equal the stored results; all
  20 do.
- The likelihood of a count R in each run is lognormal around that run's
  2027 power switched on, with error s_m (0.10, 0.15 central, 0.25). The
  posterior reweights the runs, so a low count also lowers the later years
  inside each world. With world-level lognormals only (no link between the
  years), the 2028 turn would be 21.6 GW.
- At 23 GW the slow weight rises only from 35% to 39%, and 2028 sits at 50%.
  The hand-set signpost of 2026-12-17 marks the 2028 turn, but one count does
  not select the slow world. So the rule in section 11 of the recon tab now
  moves the weights by what each reading shows, not straight to one cell.
- The reconciled weights expect a count of 25.7 GW (P10 16.9, P90 38.4). A
  count turns one of the two years in 81% of outcomes (36% below the 2028
  turn, 45% at or above the 2027 turn).
- A 2027 count of global chips moves 2028 less: 2028 turns at 57.6 GW, above
  the expected P90 of 52.4 GW (a 3.5% chance).

Outputs: `recon/out/weights_breakeven.json` (4 decimals) and
`recon/out/weights_breakeven.md`. Doc: recon tab section 6 (table, chart and
notes), sections 11 and 13 and the top list; main tab top box, signposts
intro, conviction paragraph and the hundredth change log; database tab
(dated paragraph; 59 assets in 339 files). Report: the conviction list,
section 9, the catalysts row for the delivery counts (it now says that 23 GW
or less supports the slower pace, as the doc does, not the outside median)
and the build notes.

How to run (about 10 s), after `recon/build_recon.py`:
`python3 -I recon/weights_breakeven.py recon/inputs/outside_reports.json
model/results/gap_results_v4.json recon/out/recon.json model/gap_model_v4.py
recon/out/weights_breakeven.json recon/out/weights_breakeven.md`

### Stale check after WP84-WP95: past December signposts read as results (WP96; 2026-12-19)

Result [I]: no current number in the doc, the summary report or the site
ledger was stale. Some text still spoke of mid-December events as future; it
now gives their results. No model number moves.

How we checked [E]:
- We listed each numeric leaf that changed in the model outputs since WP83
  (commit 11f36f8): `catalog/out/catalog.json`, `recon/out/recon.json`,
  `sites/out/nerc_check.json`, `sites/out/ontime_backtest.json` and
  `supply/credit/out/gpu_rent_check.json`; and since WP92 (commit bb53a21)
  for the three gov outputs that WP93 stored at four decimals
  (`gov/out/nerc_margins.json`, `gov/out/pjm_newer_lists.json` and
  `gov/out/miso_spp_newer_lists.json`). Outputs that are new since WP83 have
  no older value to look for.
- `docgen/stale_scan.py` wrote each old value the way the doc shows numbers
  and searched the exports of all five tabs, the summary report and the
  ledger (as text): 198 old renderings for the first set and 93 for the
  second. A scratch filter (not in the repo) kept a hit only when nearby
  words named the same region or link and year.
- Every hit was a different number that shows the same, a dated paragraph
  or an existing "(was ...)" note. The counts match the outputs: 75 figures
  from 60 sources and 22 tests (recon); 59 assets in 336 files (catalog).
- Hand reads of the time words near past dates found the stale text below.

What was stale [F] (text, not numbers):
- Main tab: the signposts intro and the old signposts chart still showed
  2026-12-08 as today and Oracle (2026-12-14) as the next test; the method
  section gave the first recon counts (54 figures, 20 tests) and a data date
  of 2026-12-18.
- Supply tab: the trackers intro and "The first window" still listed
  14-17 December as ahead.
- Site ledger: the ERCOT evidence item said that no outcome was found, and
  the dated-events paragraph still listed 2026-12-17 and 2026-12-18 as
  ahead.

What changed:
- Doc: the signposts intro (the reported tests, the next power tests and the
  later chip and money tests), the old chart (the six reported signposts in
  grey; PJM's auction, about 2026-12-22, next; as of 2026-12-19) and its
  caption, the method counts (first and current), the data date
  (2026-12-19), the trackers intro and three result sentences, and the
  ninety-ninth change log.
- Repo: one evidence text in `sites/inputs/onsite_permits.json` (ERCOT's
  filing of 2026-12-16 for the meeting of 2026-12-17, PUC Project 59142 item
  108: approvals to energize resume for verified base loads; no commission
  order found by 2026-12-18) and the dated-events paragraph in
  `sites/site_ledger.py` (next: the Abilene permit meeting on 2026-12-21,
  PJM's 2027 load forecast by 2027-01-15 and the new Texas governor on
  2027-01-19).

Outputs that change: `report/site_ledger_2027.html` (text only) and
`catalog/out/catalog.json` (file sizes and dates). `sites/out/site_ledger.json`,
the summary report (HTML and PDF) and every model output stay the same.

How to run: `python3 -I sites/site_ledger.py data/epoch_20261215`, then the
catalog, rent, the catalog again and the audit.

### SemiAnalysis's 2026 figure in the 2026 tests: the 2026 call inverted (WP95; 2026-12-19)

Result [I]: the 2026 call holds (power is the limit; conviction high). Its
strongest outside challenge was not in our 2026 test: SemiAnalysis's forecast
of June 2026 (+21 GW of US data-center power in 2026, above our P90 of 18.8
GW), although SemiAnalysis was already in the 2027, 2028 and 2026-2030 tests.
We added it to the 2026 and 2026-2028 power tests. Ours stays inside both
ranges. No model number moves.

What we added [F] (the free part of the post of 2026-06-25, read in full on
2026-12-19):
- "record datacenter buildout in the US, going from +21GW in 2026 to +84GW by
  2030", from a chart named "Expected Datacenter US Gross Power Demand". The
  free part does not state the unit, so low = 21 GW as facility power and
  high = x 1.2 = 25.2 GW as if IT. Grade B. Datapoint `sa_2026` in
  `recon/inputs/outside_reports.json` (source semianalysis_btm_2026; the source
  label stays [F, secondary] because its "3 GW of IT at end-2026" is not on the
  page).
- Our sum for 2026-2028, already on our basis: 21 or 25.2 GW (2026), plus
  34-36 GW of IT x 1.2 (2027), plus 62.2 GW of IT x 1.2 (2028) = 136.4-143.0
  GW. Grade C (three figures of different dates, the same ones as in the 2026,
  2027 and 2028 tests). Datapoint `sa_2026_2028`.

Results [I] (`recon/out/recon.json`, `recon/out/scorecard.md`):
- 2026 power switched on: 5 outside measures (was 4), range 9.5-25.2 GW (was
  9.5-18.0), median 13.3 GW (was 12.6). Ours, 14.7 GW, is 11% above the
  median (was 17%): inside the range and above its median.
- 2026-2028 power switched on: 4 outside measures (was 3), range 73.0-143.0 GW
  (was 73.0-101.1), median 95.9 GW (was 93.9). Ours, 83.7 GW, is 13% below the
  median (was 11%): 15% above Morgan Stanley's supply (73 GW), 3-17% below
  Rystad's risked path with our 2026 (87-101 GW), 15% below Goldman Sachs's US
  path (98 GW) and 39-41% below SemiAnalysis's sum.
- 75 outside figures (was 73) from 60 sources; 22 tests. The three groups
  (within 10%, 10-35%, more than 50% from the median) keep their counts.

The call, inverted [E]: the reconciliation grid already has a world like
SemiAnalysis's. In it, 19.7 GW is switched on in 2026 (P10-P90 17.5-22.4),
usable power is 22.9 GW against 22.3 GW of US chips, the gap is -0.6 GW (-4.1
to +2.7) and chips are the limit in 58% of runs: a tie. Why the call holds:
- the measures made late in 2026 sit below that world: Goldman Sachs's US note
  of 2026-11-24 (18 GW, after a cut for past delays) and the EIA meter series
  through September;
- vacancy is 1-2%, and the four large buyers said they are short of capacity;
- SemiAnalysis counts buildings as they finish, so a finished hall that waits
  for power counts [I].
So the weight on the SemiAnalysis-like world stays 5%, and the reconciled
chance that chips are the limit in 2026 stays 6.3% (5.6% in the base model).
The weights are hand-set in the inputs; they are not computed from the tests.
What would change it [I]: a measured 2026 count near 20 GW switched on would
make 2026 a tie and cut the 2026 conviction to medium. The next readings are
the EIA meter data for October-December 2026 (early 2027) and SemiAnalysis's
next count.

Rounding fixed [E]: `recon/build_recon.py` took each test's median from mids
that it had already rounded to one decimal. It now takes the median from raw
mids (round once, the WP93 rule). Only the new 2026-2028 median is affected
(95.948 shows 95.9; it would have shown 96.0). Three unshown 3-decimal ratios
also move (grid_5y, chips_2026, chips_2027); no shown number moves.

Wording fixed [F]: the sightline_us_2026_gw note in
`supply/grid/inputs/grid_inputs.json` now matches the Tom's Hardware page
(about 12 GW due in 2026, about a third of it, about 4 GW, under active
construction; SemiAnalysis read the same data as about 5 GW).
`supply/grid/build_grid.py` reads only the number (12), so no output moves.

Outputs that change: `recon/out/recon.json`, `recon/out/scorecard.md`,
`catalog/out/CATALOG.md` and `catalog/out/catalog.json` (75 datapoints), and
the summary report (HTML and PDF: the two test rows, the figure count in four
places and the weights note). Doc: the reconciliation tab (chart, tables and
text), the main tab (the figure count, the 2026 conviction note and the
ninety-eighth change log) and the database tab.

How to run: the recon with its 7 arguments, then the catalog, rent, the
catalog again and the audit; then `docgen/gen_summary_report.py` and the PDF
render.

Source [F] (page read on 2026-12-19):
https://newsletter.semianalysis.com/p/us-grid-constraints-towards-40gw

### Evidence upgrade: the pages behind search-text facts, read in full (WP94; 2026-12-19)

Result [F]: we opened 14 pages behind 12 facts that came from search text and
read each one in full. Most facts hold as written. Four wordings were wrong in
detail and are fixed; three sets of details are not on the cited page and are
now marked so; one open doubt in the on-time back-test is settled. No model
number moves and the call is unchanged.

Confirmed as written [F] (page read on 2026-12-19):
- Duke: 7.8 GW signed in a 15.4 GW data-center pipeline.
- TVA: its load forecast is approaching its Higher Growth Economy case,
  mainly due to data centers.
- NERC: peak demand "forecast to rise by over 224 GW" over 10 years, and "New
  data centers for artificial intelligence and the digital economy account for
  most of the projected increase" (checked against NERC's own PDF; the 24% is
  Utility Dive's figure).
- FirstEnergy: 7.9 GW of data-center load contracted through 2036 (up from
  6.4 GW).
- Caterpillar: power-generation sales +30% on data-center demand; a $78B
  backlog.
- SemiAnalysis "Towards 40GW+ of BTM by 2028?": "well over half of new US
  datacenters in 2028+" behind the meter.
- SemiAnalysis on labor: Sterling, Comfort and EMCOR backlogs about 60% higher
  and operating margins about 170 bp higher since March.
- Abilene: a contractor pays $20/h while data centers pay up to $35/h plus
  overtime; homes take up to two months longer.

Fixed [F] (the inputs now match the pages):
- Georgia Power: "18 of 28 broke ground" refers to all 28 committed projects
  (11 GW), not to the 7.8 GW for winter 2028/29. Added from testimony to the
  Georgia PSC: 24% of the data-center projects that entered the large-load
  pipeline since the 2023 update were removed (33 projects, 11,332 MW, about
  five a quarter). `sites/inputs/utility_evidence.json`.
- El Paso Electric: the Texas PUC approved the 366 MW, about $500M gas plant on
  2026-12-03 with a hold-harmless term (Meta pays all costs); the site runs
  islanded for a bridge period of up to five years from 2027. The equipment
  line is not on this page; it stays, marked as from a search summary of
  another report. `sites/inputs/onsite_permits.json`.
- Sightline (via Tom's Hardware): about 12 GW was due in 2026, about a third of
  it (about 4 GW) under active construction, and close to half delayed or
  canceled. "About 5 GW" is SemiAnalysis's reading of the same data, now named
  so. `sites/inputs/arrival_base_rates.json`.
- Texas pay: the 32% premium (Skillit) and the per diem are not on the Abilene
  page; they stay as [F, secondary]. `supply/labor/inputs/labor_inputs.json`.

Not on the cited pages (now marked in the access fields; labels stay [F,
secondary]): Caterpillar's $3.42B, the +75% sales to users and "the top pacing
factor" (the page's "+4% sales to end users" is Resource Industries);
SemiAnalysis's "3 GW of IT at end-2026" (not in the free part of the BTM
post). `recon/inputs/outside_reports.json`. The recon script does not show
these fields, so its outputs do not change.

Settled: BNEF dated its Joule interview 2026-02-27, after the back-test's
anchor (2025-12-31), and it still gave compute in temporary structures by
Q4 2026. So the phase stays in the test and its label goes from F2 to F.
`sites/ontime_backtest.py` now writes "none" when no phase has an uncertain
anchor date; the "no_uncertain_anchor" check now equals the central case
(2027 19.67 GW and 2028 33.14 GW, were 20.17 and 33.65 in that check). The checks range stays 18.8-20.2 GW.

Outputs that change: `report/site_ledger_2027.html` (three texts),
`sites/out/ontime_backtest.json` (the check above) and
`sites/out/nerc_check.json` (a source note). The site ledger, the arrival
rates, the recon, rent, audit and summary report do not change.

Found on the way (open): `supply/labor/out/labor_balance.json` was built
before five later gap-model runs. A fresh run moves shown labor numbers by 0.1
or less (for example 2027 electricians 76.0 to 75.9 thousand). The gap
model's labor_binds side case reads this file, so the refresh goes with the
next gap-model run; the labor outputs stay as committed.

How to run: the sites chain (`sites/site_ledger.py data/epoch_20261215`,
`sites/ontime_backtest.py`, `sites/arrival_rates.py`, the ledger again),
`sites/nerc_check.py`, the recon with its 7 arguments, then the catalog, rent,
the catalog again and the audit. The pages are kept in `data/wp94_evidence/`
(not in git).

Sources (all [F], pages read on 2026-12-19):
https://www.utilitydive.com/news/firstenergy-data-center-pipeline-maidsville/873149/ ;
https://newsletter.semianalysis.com/p/us-grid-constraints-towards-40gw ;
https://www.utilitydive.com/news/caterpillar-posts-highest-sales-quarter-ever-data-centers-q3-2026/873586/ ;
https://www.tomshardware.com/tech-industry/artificial-intelligence/half-of-planned-us-data-center-builds-have-been-delayed-or-canceled-growth-limited-by-shortages-of-power-infrastructure-and-parts-from-china-the-ai-build-out-flips-the-breakers ;
https://www.utilitydive.com/news/nerc-10-year-peak-demand-forecast-jumps-24-on-new-data-center-loads/810955/ ;
https://www.utilitydive.com/news/texas-puc-approves-el-paso-electrics-500m-gas-plant-to-serve-meta-data-ce/876401/ ;
https://epoch.ai/data/ai-data-centers ;
https://about.bnef.com/insights/data-centers/us-data-center-builder-goes-off-grid-to-speed-deployments/ ;
https://www.utilitydive.com/news/georgia-power-large-load-data-centers/806300/ ;
https://www.utilitydive.com/news/historic-election-night-wont-change-growth-focus-at-duke-energy-executi/873965/ ;
https://www.utilitydive.com/news/tva-proposes-7-to-26-gw-natural-gas-2026-irp/823520/ ;
https://www.tomshardware.com/tech-industry/artificial-intelligence/exploding-ai-data-center-build-outs-delay-texas-housing-projects-data-centers-high-demand-for-electricians-prices-out-contractors-homes-now-take-two-months-longer-to-complete ;
https://newsletter.semianalysis.com/p/is-the-us-running-out-of-people-to .

### Round once in the gov chain: WP88 and WP91 keep 4 decimals (WP93; 2026-12-19)

Result [E]: two shown numbers were rounded twice and are now rounded once
from the raw values; no number in the doc or the report changes, and no model
number moves.
- WP88 (`gov/out/nerc_margins.json`) stored GW at 2 decimals. WP91 and WP92
  read those values, so a raw room of, say, 8.4499 GW was stored as 8.45 and
  then shown as 8.5. WP88 now stores GW at 4 decimals (its own displays
  already round from the raw values, so `gov/out/nerc_margins.md` does not
  change).
- WP91 (`gov/pjm_newer_lists.py`) rounded its cases to 2 decimals and built
  its text from them. It now keeps the raw values for its text and stores 4
  decimals.
- The two numbers that change, both only in the gov outputs and the README:
  PJM's 2030 room as dated with storage at 80% credit, -11.2 GW (was -11.3,
  `gov/out/pjm_newer_lists.md`), and MISO's 2030 P50 room as dated with
  planned retirements a year late, 8.4 GW (was 8.5,
  `gov/out/miso_spp_newer_lists.md` and the WP92 table below).
- The check: a scratch run of all three scripts at 8 decimals gives the same
  `.md` files, and every value in the three JSON files rounds to the same
  0, 1 and 2 decimals as the 8-decimal value (4 values in
  `nerc_margins.json` differ at 2 decimals only; nothing shows them at 2
  decimals).

### MISO's and SPP's expedited projects and EIA's newer list against NERC's 2029-2030 shortfall (WP92; 2026-12-19)

Result [I]: with the units new on EIA's list, MISO has room on our P50 path
to 2030 and SPP has room at P50 and P90; PJM is now the one large region
short from 2029 on every list. NERC's 2025 assessment puts MISO 4.3 GW short
of its reference margin on our P50 path in summer 2030 (and 1.4 GW short at
P90 in 2029) and SPP 1.8 GW short at P90 in 2030 (WP88), but it leaves out
both regions' expedited projects. On EIA's newer list MISO has 1.2-4.8 GW of
room in 2030 at P50 and is 2.3-5.9 GW short at P90; SPP's 2030 P90 gap turns
to 0.7-2.5 GW of room. No model number moves and the call is unchanged.

Why NERC's table is out of date for MISO and SPP [F] (the script checks each
quote against its page of the PDF):
- page 9: "Most new resources brought in through recently approved expedited
  resource programs are not included in the 2025 LTRA risk assessment."
- page 15: "ERAS projects are not in the model for the 2025 LTRA. If ERAS
  projects come in as currently planned, the projected reserve margin
  shortfall would be eliminated."
- page 16: the summer capacity from ERAS "is expected to grow to over 20 GW by
  summer 2030"; ERAS projects and data as of July 2026 go into the 2026 LTRA.
- page 34: MISO's ERAS round one holds about 4 GW of gas of the 20 GW
  submitted; SPP's expedited study holds about 9 GW of gas winter capacity;
  most expedited additions applied to come on-line before 2030.
- page 62: nearly 8 GW of gas, 2.2 GW of solar and 1.8 GW of batteries joined
  SPP's queue after July 2025 and are not in the 2025 model.

The newer list [F] (EIA-860M, October 2026, planned sheet; units not on the
October 2025 list; shared-grid units only; totals only):
- MISO: 6.88 GW of firm units dated by July 2030 (1.97 GW by July 2028,
  1.49 GW August 2028-July 2029, 3.42 GW August 2029-July 2030), of which
  2.92 GW combined cycle and nearly all the rest gas turbines and engines;
  84% not started. 4.45 GW more is dated after July 2030. New storage:
  3.64 GW by July 2029 and 4.27 GW by July 2030. New solar (9.87 GW by July
  2030) is not counted.
- SPP: 3.27 GW of firm units dated by July 2030 (0.12, 1.40 and 1.75 GW in
  the same windows), of which 1.27 GW combined cycle; 81% not started. New
  storage: 1.75 GW by July 2029 and 1.95 GW by July 2030.

| Case | MISO 2029, P50 / P90 | MISO 2030, P50 / P90 | SPP 2029, P50 / P90 | SPP 2030, P50 / P90 |
| --- | --: | --: | --: | --: |
| NERC as printed (WP88) | 3.3 / -1.4 | -4.3 / -11.3 | 3.3 / 1.0 | 1.8 / -1.8 |
| Newer list as dated [E] | 8.5 / 3.9 | 4.8 / -2.3 | 5.7 / 3.4 | 6.0 / 2.5 |
| At WP87's arrival rates [E] | 7.4 / 2.8 | 2.7 / -4.3 | 5.0 / 2.7 | 4.9 / 1.3 |
| At the rates, firm units only [E] | 6.1 / 1.5 | 1.2 / -5.9 | 4.5 / 2.1 | 4.3 / 0.7 |
| As dated, retirements a year late [E] | 9.8 / 5.2 | 8.4 / 1.4 | 5.8 / 3.4 | 6.0 / 2.5 |
| At the rates, retirements a year late [E] | 8.7 / 4.1 | 6.4 / -0.6 | 5.0 / 2.7 | 4.9 / 1.3 |
| Upper bound: NERC's own expedited figures in full [S] | 11.9 / 7.2 | 15.7 / 8.7 | 12.2 / 9.9 | 10.7 / 7.1 |

Room is GW of summer peak load at each region's reference margin on our path,
on WP88's basis; below zero is short. First summer short on the newer list:
MISO none to 2030 at P50 and 2030 at P90 (none to 2030 as dated with
retirements late); SPP none to 2030 in every newer case.

How the cases work [E]: a unit counts only if it is new on EIA's list since
October 2025. NERC collected its data in mid-2025 and says MISO's
signed-agreement additions are mostly solar with small amounts of gas, so the
new gas is outside its Tier 1. Firm units count in full and storage at half
credit (MISO as dated, P50, 2029 / 2030: 7.8 / 3.9 GW at 30%, 9.6 / 6.0 GW at
80%). A unit dated in the 12 months to July of the summer takes WP87's 12-24
month rate (firm not started 64%, approved 95%, early construction 70%;
storage not started 21%); a unit dated earlier takes the two-years-on rate
(firm not started 94%). WP91's stricter rule (less NERC's own Tier 1 rise
after 2028) leaves MISO's 2029 as NERC prints it, MISO 3.5 GW short at P50 in
2030 and SPP 0.4 GW short at P90 in 2030. 1.52 GW of MISO's new firm units
sit at plants whose coal units are to retire (none in SPP): they add in the
dated cases, but in the late-retirement cases both may not run at once, so
those cases may overstate MISO by up to that much (MISO's 2030 P90 room as
dated with retirements late would be -0.1 GW).

What it takes [E]: on NERC's table MISO needs 4.26 GW more at P50 and
11.31 GW more at P90 in 2030 to reach its reference margin on our path. On
the newer list, the 2030 P90 gap closes if about 2.3 GW more firm units dated
by July 2030 join EIA's list and arrive as dated (6.7 GW at the arrival rate
for units not yet started).

What changed:
- `gov/miso_spp_newer_lists.py` (new) reads NERC's PDF (pdftotext; checks
  each quote against its page), EIA's October 2025 and 2026 planned sheets and
  the October 2026 operating sheet (MISO and SPP only; totals by window,
  group, status and whether a unit is new on the list), WP87's rates
  (`gov/out/eia_pipeline.json`) and WP88's room (`gov/out/nerc_margins.json`).
  It asserts the check values, the first summers short, the case order, that
  shown parts add, that the new firm MW are gas, and that no name token
  reaches the outputs.
- `gov/inputs/miso_spp_newer_lists.json` (new, hand-kept): the 17 NERC
  quotes with pages, NERC's expedited figures for the upper bound, the EIA
  check values, the rate cohorts and the summer month.
- `gov/out/miso_spp_newer_lists.json` and `gov/out/miso_spp_newer_lists.md`
  (new): the cases, the list totals, the quotes, the reading and the
  signposts.
- `docgen/gen_summary_report.py`: the MISO and SPP limits in the
  where-and-when table, the lead above it, and the MISO sentence in the PJM
  and MISO bullet; it asserts the WP92 cases.
- `catalog/registry.json`: a new asset, gov_miso_spp_newer_lists. The catalog
  has 59 assets in 336 files; the ledger keeps 58 rows.
- The doc: the MISO and SPP rows of the chain step 7 table, the lead and the
  paragraph around it, a bullet in "Reserve margins by region", a signposts
  row in "Added on 2026-12-09", the ninety-sixth change log, and the database
  tab (an asset row, its limit, a dated paragraph and the count).

Sources [F]:
https://www.nerc.com/globalassets/our-work/assessments/nerc_ltra_2025.pdf ;
https://www.eia.gov/electricity/data/eia860m/ ;
https://www.eia.gov/electricity/data/eia860m/xls/october_generator2026.xlsx ;
https://www.eia.gov/electricity/data/eia860m/archive/xls/october_generator2025.xlsx .
MISO's own ERAS pages are not read (the MISO site refuses plain requests), and
no SPP list is known. The plain downloads are kept in `data/wp87_eia860m/`
and `data/nerc_ltra_20261218/` (not in git).

Open: the EIA-860M list each month from 23 December 2026 (do MISO's and SPP's
new units for 2029-2030 move to approved or building, or slip?) and NERC's
2026 assessment (about January 2027; ERAS and SPP's expedited projects in
Tier 1). Re-run `gov/miso_spp_newer_lists.py` after `gov/eia_pipeline.py` or
`gov/nerc_margins.py`, then the report (WORKPLAN row 110).

### PJM's newer supply lists against NERC's 2029-2030 PJM shortfall (WP91; 2026-12-19)

Result [I]: PJM still runs out first, from summer 2029, but the 2029 gap is
smaller than NERC's table shows, and 2030 is the year PJM binds. NERC's 2025
assessment puts PJM 6.1 GW short of its reference margin on our P50 path in
summer 2029 and 15.4 GW short in 2030 (WP88). On PJM's newer lists the 2029
shortfall is 2.6 GW as dated and 4.3 GW at the EIA-860M arrival rates
(1.4-3.1 GW if planned retirements run a year late); 2030 stays 11.9-12.8 GW
short. No model number moves and the call is unchanged.

Why NERC's table is out of date [F]: it was set on PJM's 2025 data. Its PJM
Tier 1 goes from 14,521 MW (2028) to 14,709 MW (2029) and does not grow in
2030, and it leaves out PJM's expedited projects. NERC says that since that
data PJM "projected an additional 8.3 GW of Tier 1 summer resource capacity
over the next seven years" and that "many of these projects continue to be
slowed or stopped" (page 17); the expedited projects "were not far enough
along to include" (page 8).

The newer lists [F]:
- EIA-860M, October 2026 (planned sheet): 2.74 GW of shared-grid firm units
  in PJM (net summer) dated November 2028 to October 2029, all not started
  (0.5 GW combined cycle, 2.1 GW turbines and engines, 0.1 GW other), all
  dated by July 2029. 2.18 GW is new on the list since October 2025; 0.56 GW
  was on the 2024 and 2025 lists, and 0.52 GW of it moved a year later on
  each list. Units built for named data-center campuses (2.5 GW in that
  window) are left out, as in WP87.
- PJM's Expedited Interconnection Track (EIT) workbook, fetched 2026-12-19:
  four approved requests, 2.53 GW of capacity rights (0.37 GW gas, 2.16 GW
  batteries), all for 31 July 2029; applied July-August 2026 and accepted
  September-October 2026. None of the four sites is on EIA's list (checked
  by name in a scratch run; the repo keeps no names). The request numbers run
  to ET26-0008, so four requests are not listed.
- PJM's queue statistics (18 November 2026): 430 projects with signed
  agreements (47.5 GW; 22 of them gas) and 801 in study (194.5 GW; 150 gas).

| Case | Summer 2029, P50 / P90 (GW) | Summer 2030, P50 / P90 (GW) | First summer short, P50 / P90 |
| --- | --: | --: | --- |
| NERC as printed (WP88) | -6.1 / -11.8 | -15.4 / -24.3 | 2029 / 2029 |
| Newer lists as dated [E] | -2.6 / -8.3 | -11.9 / -20.8 | 2029 / 2029 |
| Newer lists at WP87's arrival rates [E] | -4.3 / -10.0 | -12.8 / -21.6 | 2029 / 2029 |
| As dated, retirements a year late [E] | -1.4 / -7.1 | -11.9 / -20.8 | 2029 / 2029 |
| At the rates, retirements a year late [E] | -3.1 / -8.8 | -12.8 / -21.6 | 2029 / 2029 |
| Upper bound: all of NERC's later PJM Tier 1 (8.3 GW) and the EIT projects by the year [S] | 3.7 / -2.0 | -5.7 / -14.5 | 2030 / 2029 |

Room is GW of summer peak load at PJM's reference margin on our path, on
WP88's basis. How the cases work [E]: an EIA unit counts only if it is new on
the list since October 2025 (units on the 2025 list had 2027-2028 dates then
and may be in NERC's Tier 1 already; counting them too moves each case by
0.56 GW), less NERC's own 2029 Tier 1 rise (0.19 GW). Storage counts at half
credit (30% and 80% tested: -3.0 and -1.9 GW in 2029 as dated). The arrival
rates are WP87's for units not yet started: 64% of firm MW and 21% of storage
MW due in 12-24 months ran on time; two years on, 94% and 36%. No cohort
measures units due 24-36 months out. On WP87's cohorts, units still not
started within 12 months of their date almost never run on time, so the
October 2027 and 2028 lists will show which 2029 units are real.

The auction [I]: up to 5.27 GW of new capacity on these lists could offer in
PJM's 2029/30 auction (about 22 December 2026): 2.74 GW on EIA's list and
2.53 GW of EIT capacity rights. The 2028/29 auction cleared 0.5 GW of new and
uprated plants. WP46's rule opens the plant owners' 2029 rent if more than
about 2 GW of new generation clears.

What changed:
- `gov/pjm_newer_lists.py` (new) reads the three October EIA-860M workbooks
  (planned sheets; PJM only; totals by group, status and whether a unit is new
  on the list), WP87's rates (`gov/out/eia_pipeline.json`) and WP88's PJM room
  (`gov/out/nerc_margins.json`), and checks the EIT workbook against the
  hand-kept rows. It asserts the check values, that every dated case is short
  from 2029 at P50 and P90, and that no name token reaches the outputs.
- `gov/inputs/pjm_newer_lists.json` (new, hand-kept): the four EIT rows
  (request number, status, fuel, state, zone, MW and dates; no names), the
  queue totals, the NERC quotes, the EIA check values and the rate cohorts.
- `gov/out/pjm_newer_lists.json` and `gov/out/pjm_newer_lists.md` (new): the
  cases, the lists' totals, the reading and the signposts.
- `docgen/gen_summary_report.py`: the PJM limit in the where-and-when table
  and two sentences in the PJM and MISO bullet; it asserts the WP91 cases.
- `catalog/registry.json`: a new asset, gov_pjm_newer_lists. The catalog has
  58 assets in 332 files; the ledger keeps 58 rows.
- The doc: the PJM row of the chain step 7 table and the paragraph under it,
  a bullet in "Reserve margins by region", a signposts row in "Added on
  2026-12-09", the ninety-fifth change log, and the database tab (an asset
  row, its limit, a dated paragraph and the count).

Sources [F]:
https://www.pjm.com/planning/service-requests/non-cycle-study-request/expedited-interconnection-track ;
https://www.pjm.com/-/media/DotCom/planning/services-requests/eit-request-status.xlsx ;
https://www.pjm.com/-/media/DotCom/planning/services-requests/interconnection-state-level-statistics.pdf ;
https://www.eia.gov/electricity/data/eia860m/ ;
https://www.nerc.com/globalassets/our-work/assessments/nerc_ltra_2025.pdf .
The plain downloads are kept in `data/wp91_pjm/` (not in git).

Open: PJM's 2029/30 auction (22 December 2026); the EIA-860M list each month
from 23 December 2026 (do PJM's 2029 units move to approved or building?);
the EIT workbook (more approved requests or new dates); and NERC's 2026
assessment (about January 2027). Re-run `gov/pjm_newer_lists.py` after
`gov/eia_pipeline.py` or `gov/nerc_margins.py`, then the report (WORKPLAN
row 109).

### Nvidia's customer checks for AI clouds, and a neocloud delivery-delay case (WP90; 2026-12-19)

Result [I]: a small step toward chips in 2027, inside the money cases that
are already on the decision page. If Nvidia's new customer checks hold every
neocloud delivery back by a quarter, US chips in 2027 fall 0.4 GW at P50 and
the 2027 chance that chips are the limit rises 2.1 points (base model); 2028
does not move, and idle power at the end of 2028 rises 0.4 GW. If the slip
happens only once, 2028 gets 0.6 GW back (-1.2 points). No model number
moves and the call is unchanged.

The fact [F]: Nvidia asks AI cloud providers to check their customers and
the companies that buy compute through them, keep the records, show them to
Nvidia on request, and report found or possible breaches of the US
remote-access rule of 19 November 2026. Two people told CNBC that neoclouds
expect slower Nvidia deliveries because of the checks (Tom's Hardware,
19 December 2026, citing CNBC; page fetched):
https://www.tomshardware.com/tech-industry/artificial-intelligence/nvidias-new-rules-force-ai-clouds-to-track-who-really-rents-their-ai-gpus-move-targets-chinese-remote-access-risks-shipment-delays
Nobody has reported how long the delay is; a quarter is our assumption [E].

| Case (base model) | Money factor 2027 / 2028 | US chips, P50, 2027 / 2028 (GW) | Chance that chips are the limit, 2027 / 2028 | Idle power at end-2028, P50 (GW) |
| --- | --: | --: | --: | --: |
| Base | 1 / 1 | 28.6 / 29.1 | 71.2% / 92.4% | 10.0 |
| Every neocloud delivery a quarter late (`neo_delay_q`) | 0.9756 / 1.0 | 28.2 / 29.1 | 73.3% / 92.4% | 10.4 |
| One slip of a quarter (`neo_delay_q_once`) | 0.9756 / 1.0228 | 28.2 / 29.7 | 73.3% / 91.2% | 9.7 |

How the cases work [E]: neoclouds hold 9.7% of our money GW in 2027 and 9.1%
in 2028 at P50 (4.20 of 43.08 GW and 4.19 of 46.0 GW). In the quarter-late
case a quarter of each year's neocloud GW moves into the next year, so 2027
loses about 2.4% of its money GW and 2028 gets back what it loses (factor
1.0). In the one-slip case a quarter of the 2027 neocloud GW arrives in 2028
on top of 2028's own (factor 1.0228). The physical ceilings do not move. The
script reruns the chip inputs and the gap model on their own draws (common
random numbers) and writes nothing to the model's results. In 2027 the
quarter-late case sits between the WP58 cases for a 20% cut in neocloud
capex (+1.7 points) and the P10 rent path (+2.2 points); unlike them, it
gives 2028 back.

What changed:
- `supply/credit/inputs/gpu_rent_inputs.json` (hand-kept): a seventh
  observation (the customer checks [F]), its source, and the two money cases.
- `supply/credit/out/gpu_rent_check.json` and `gpu_rent_check.md`: re-run
  with five money cases; the base and the three WP58 cases do not change (the
  script asserts the saved base).
- `docgen/gen_summary_report.py`: a bullet in the GPU-rent part of the
  report. The script asserts that the quarter-late case does not move 2028
  and that the one-slip case adds to 2028.
- `catalog/registry.json`: credit_market_check gains the source, the limit
  (the length of the delay is not reported) and the doc places; the catalog
  counts 7 observations. Still 57 assets in 328 files; the ledger keeps 58
  rows.
- The doc: a bullet in the GPU-rent section of the main tab, a signposts row
  ("Neocloud deliveries under Nvidia's customer checks"), the ninety-fourth
  change log, and the database tab (the row count, the limit and a dated
  paragraph).

The sweep: the feeds after WP89 (PJM Inside Lines, Utility Dive, EIA Today
in Energy, DOE news, Epoch AI data insights, GE Vernova, TrendForce news and
press center, SemiAnalysis, ERCOT news and Tom's Hardware). Only Tom's
Hardware had new items that bear on the analysis. Also noted [F]: a Japanese
PC builder now ships new PCs with used memory, one more sign of the consumer
DRAM squeeze that our memory balance already holds. No other item moves a
number. The plain downloads are kept in `data/wp90_sweep/` (not in git).

Open: Nvidia's Q4 FY2027 data-center revenue (late February 2027) and the
neoclouds' Q4 results (February-March 2027) will show the length of the
delay. If they report one, set it in the case and re-run
`supply/credit/gpu_rent_check.py`, then the report and the doc's GPU-rent
bullet and signposts row (WORKPLAN row 108).

### Where and when grid power is available, by region, 2027-2030: one table (WP89; 2026-12-19)

Result [I]: grid power for our 2027-2028 path is there outside Texas,
thinnest in PJM. From 2029 it runs out first in PJM, then in MISO in 2030;
together they carry 45-46% of our grid adds in those years. In Texas the
limits are approvals to energize and curtailment at the summer peak; in SERC,
SPP and the West it is the hookup work (substations, lines, queues), not
plants. No new data and no new script. No model number moves and the call is
unchanged.

| Region | Our DC grid adds, P50, 2027 / 2028 (GW) | New plants to Oct 2027 / Oct 2028 (GW, net) | Room on our P50 path, summers 2028 / 2029 / 2030 (GW) | First summer short, P50 / P90 |
| --- | --: | --: | --: | --- |
| PJM | 6.7 / 7.5 | 0.1 / 0.0 | 3.9 / -6.1 / -15.4 | 2029 / 2029 |
| ERCOT (ERCOT's own lists) | 3.8 / 4.8 | 3.7 / 1.7 | 0.0 / 0.1 / -1.9 | 2030 (about even in 2028-2029) / 2028 |
| MISO | 3.0 / 4.0 | 0.0 / 2.3 | 5.3 / 3.3 / -4.3 | 2030 / 2029 |
| SERC | 2.8 / 3.5 | 2.5 / 0.0 | 14.4 / 11.6 / 8.9 | none to 2030 / none to 2030 |
| WECC | 2.2 / 2.8 | 2.8 / 3.3 | 18.2 / 15.0 / 12.0 | none to 2030 / none to 2030 |
| SPP | 1.4 / 1.8 | 1.1 / 0.5 | 4.8 / 3.3 / 1.8 | none to 2030 / 2030 |
| NY/NE | 0.2 / 0.3 | 0.2 / 0.0 | 5.4 / 5.1 / 4.9 | none to 2030 / none to 2030 |

Bases: our adds are facility GW (WS11 for 2027-2028). New plants are net
summer GW: firm plants that arrive on time, storage at half credit, less the
retirements that go ahead (WP87). Room is GW of summer peak load at the
region's reference reserve margin, less our data-center load above the
data-center growth that NERC's forecast already holds (WP88). For ERCOT the
room is on ERCOT's own resource lists with last year's drift, at its 13.75%
reference margin (WP86); NERC's table shows 13-14 GW of room for ERCOT,
because it counts most new large load as curtailed at the summer peak.

What changed:
- `docgen/gen_summary_report.py`: a new part of the gap section, "Where and
  when grid power is available, by region, 2027-2030". It holds the table
  above with a sixth column, what limits grid power in each region [I]: PJM,
  plants (the auctions clear short now, and NERC's margin falls below the
  reference level in 2029); ERCOT, approvals to energize, then curtailment at
  the summer peak; MISO, plants from 2030 (its winter is tighter) unless the
  expedited (ERAS) projects arrive; SERC, WECC and SPP, the hookup work
  (SERC-East plans to a 22% winter target; two WECC areas show high
  loss-of-load hours in 2029; SPP is thin at P90 by 2030); NY/NE, a small path
  with room to 2030. Under the table: a note on the bases and four bullets
  (new plants; PJM and MISO; ERCOT; SERC, SPP and the West). They hold the
  EIA, NERC and ERCOT text that was in the Site check bullet. The Site check
  now keeps the site-ledger evidence (about 2,100 characters; it was about
  11,000). In print, the heading, the lead and the table stay on one page.
- The script asserts the first summer short in each region (PJM 2029 / 2029,
  MISO 2030 / 2029, SPP none / 2030; SERC, WECC and NY/NE none to 2030), the
  NERC quotes that the limits column rests on (SERC-East's 22% winter target,
  PJM short in 2029), and that the table's regions are the grid model's
  regions.
- ERCOT's first summer short uses the WP86 rooms on the drifted list, in MW:
  short when our load is more than 250 MW above the room, "about even" within
  250 MW. Our P50 load is about even with the room in 2028 and 2029 and
  1.9 GW above it in 2030; our P90 load is above it from 2028. The room shown
  is the difference of the two shown values.
- The doc: the same table in chain step 7 of the main tab, with the note on
  the bases and one paragraph; they replace the WP87 and WP88 paragraphs, and
  no number in them changes. The ninety-third change log.

Open: re-run the report with each run of `gov/nerc_margins.py`,
`gov/eia_pipeline.py`, `gov/ercot_gis.py` or the grid model (the report
asserts the first summer short in each region, so a change stops the report
until the text is checked).

### Reserve margins by region from NERC's long-term assessment: where grid power runs out, 2027-2030 (WP88; 2026-12-19)

Result [I]: on NERC's 2025 numbers, power for our 2027-2028 grid path is there
outside Texas, thinnest in PJM. At each region's reference reserve margin,
PJM has 11.2 GW of room on our P50 path in summer 2027 and 3.9 GW in 2028,
then it is 6.1 GW short in 2029 and 15.4 GW short in 2030. MISO is 4.3 GW
short in 2030 (from 2029 at P90). SERC, SPP, WECC and NY/NE keep room to 2030
(together 45.3 GW in 2027 and 27.6 GW in 2030; SPP is short only at P90 in
2030). ERCOT's margins rest on large loads that curtail at the summer peak, so
ERCOT's own newer lists (WP85, WP86) stay our Texas test. PJM and MISO carry
45% of our grid data-center adds in 2029 and 46% in 2030. No model number
moves and the call is unchanged.

What we read [F]:
- NERC, 2025 Long-Term Reliability Assessment (published 2026-01-29),
  https://www.nerc.com/globalassets/our-work/assessments/nerc_ltra_2025.pdf
  (the plain download of WORKPLAN row 49, in `data/nerc_ltra_20261218/`). All
  23 assessment-area tables ("Demand, Resources, and Reserve Margins": total
  internal demand, demand response, net internal demand, existing-certain
  resources with net firm transfers, Tier 1, anticipated and reference
  margins, 2026-2035) and Table 2 (every area's anticipated and reference
  margins).
- NERC's text on PJM, MISO, ERCOT, SERC-East and WECC: 24 quotes, each found
  on its page by the script (risk categories, PJM's expedited projects, MISO's
  ERAS projects and its new plant mix, ERCOT's demand response and large-load
  curtailment, SERC-East's winter target).
- Our data-center grid adds by region (WS11 for 2026-2028, WS19 for
  2029-2030), the WP27 data-center shares, the EIA-860M late rates (WP87),
  ERCOT's own lists (WP85) and the WP46 hold case.

How it works [E]:
- `gov/nerc_margins.py` reads the PDF text (pdftotext), finds each area table
  and parses its rows. It checks that net internal demand = total internal
  demand - demand response in every area and year, and that the anticipated
  margin = (existing-certain + Tier 1) / net internal demand - 1 against the
  area table's margin row and Table 2.
- Three areas print margins that their own rows do not give (SERC-Central and
  SERC-Southeast in all five years, MRO-Manitoba Hydro in 2026). There the
  lowest of the three margins sets the resources (11 area-years; the output
  lists each).
- Load room at the reference margin = resources / (1 + reference margin) - net
  internal demand, by area, summed to our seven regions (PJM, ERCOT, MISO,
  SERC, SPP, WECC, NY/NE). WECC-Northwest peaks in winter; we use its winter
  numbers.
- Room on our path = load room - (our new data-center load since summer 2026 -
  the data-center growth that NERC's forecast already holds). Our load =
  facility GW x 0.75 peak use, with half of each year's adds in place by its
  summer. NERC's data-center part: 98% of PJM's load growth (our PJM
  calibration), NERC's own figures in MISO (6 GW by 2027, 14 GW by 2030) and
  ERCOT, our WP27 shares in SERC and WECC, and 75% in SPP and NY/NE (bear case:
  half everywhere).
- Late cases at the EIA-860M rates (WP87): 32% of Tier 1 late (not MISO, whose
  Tier 1 already carries a three-year delay ramp) and 73% of planned
  retirements late.
- Hold case [S]: a region holds all data-center growth from the first July its
  room on our P50 path is gone (PJM: WP46's case for July 2029-2031; MISO: July
  2030-2031). The cut runs on the gap model's own draws in the 20
  reconciliation worlds, with the code of `supply/grid/room_2029_2030.py`; the
  PJM-only case gives back WP46.

What it shows (GW of summer peak load; room on our path, P50 / P90) [E]:

| Region | 2027 | 2028 | 2029 | 2030 | First summer short, P50 / P90 |
|---|---:|---:|---:|---:|---|
| PJM | 11.2 / 9.9 | 3.9 / 0.7 | -6.1 / -11.8 | -15.4 / -24.3 | 2029 / 2029 (2028 at P90 with Tier 1 late) |
| MISO | 5.4 / 4.5 | 5.3 / 2.7 | 3.3 / -1.4 | -4.3 / -11.3 | 2030 / 2029 |
| SERC | 13.8 / 12.9 | 14.4 / 12.1 | 11.6 / 7.7 | 8.9 / 3.0 | none to 2030 |
| SPP | 5.8 / 5.3 | 4.8 / 3.5 | 3.3 / 1.0 | 1.8 / -1.8 | none / 2030 |
| WECC | 21.0 / 20.2 | 18.2 / 16.4 | 15.0 / 11.8 | 12.0 / 7.4 | none to 2030 |
| NY/NE | 4.7 / 4.5 | 5.4 / 5.0 | 5.1 / 4.3 | 4.9 / 3.8 | none to 2030 |
| ERCOT (NERC basis) | 12.4 / 12.1 | 13.7 / 13.2 | 13.4 / 12.5 | 12.9 / 11.8 | none to 2030 (on curtailment) |

- PJM [F]: NERC puts PJM's anticipated margin below its reference level in
  2029 and rates PJM high risk from 2029. NERC's surplus at the reference
  margin (installed basis) is 12.8 GW (2027), 3.9 GW (2028) and -8.3 GW
  (2029); PJM's auctions (accredited basis) already cleared 6.5 GW (2027/28)
  and 6.8 GW (2028/29) short. PJM's expedited projects (8.3 GW of Tier 1
  summer capacity over seven years) are not in NERC's risk analysis. [I] The
  auctions are the tighter test now; on NERC's installed basis PJM runs out in
  2029.
- MISO [F]: NERC rates MISO high risk from 2028, with winter the tighter
  season. MISO's new plant is mostly solar, with some batteries and wind, and
  the small amount of new gas does not offset planned retirements. MISO's ERAS
  projects (over 20 GW of summer capacity by 2030) are not in NERC's table.
  [I] If they arrive on time, they close MISO's 2030 gap.
- ERCOT [F] / [E]: NERC's margin (30.5% in 2027, 31.8% in 2028) counts most
  new large load as curtailable at the summer peak: 17.2 of 21.7 GW in 2027
  and 32.7 of 38.6 GW in 2028. With no curtailment the margin is 7.9% in 2027
  and -5.2% in 2028. To hold 13.75% on our P50 path, large loads curtail 3.8
  GW at the 2027 peak and 16.9 GW at the 2028 peak.
- Other regions [F]: SERC-East plans to a 22% winter target that the summer
  table does not show; WECC-Basin and WECC-Northwest show 310 and 85
  loss-of-load hours in 2029 despite their margins.
- Hold case [S]: if PJM holds from July 2029 (WP46), chips bind in 39% of
  reconciled runs in 2029 and 38% in 2030 (58% and 55% now). If MISO also holds
  from July 2030: 31% and 26%. This is a stress case, not our base: it assumes
  that MISO's ERAS projects do not arrive and that MISO holds new data-center
  load rather than curtails it.

Checks: the 24 quotes are found on their pages; all 23 tables parse; the
net-internal-demand identity holds everywhere and the margin identity in 20
of 23 areas; the base draws give back the stored chances; the PJM hold gives
back WP46 within 0.0015.

Fix in this workstream: the first output rounded GW to two decimals and then
rounded the tables again, so one SERC-Central margin showed 18.5% in one table
and 18.4% in another. The script now keeps raw values, rounds each shown
number once (half up; a value on a rounding edge shows one more decimal, so
ERCOT's reference margin shows 13.75%) and rounds the JSON only at the end.

Signposts: NERC's 2026 Long-Term Reliability Assessment (about January 2027):
PJM's and MISO's margins against their reference levels for 2027-2030,
whether PJM's expedited projects and MISO's ERAS projects enter Tier 1, and
ERCOT's curtailment line. PJM's 2029/30 auction (about 22 December 2026), read
against NERC's 2029 shortfall. Toward chips as the limit: the expedited and
ERAS projects enter Tier 1, or PJM's 2028 room holds. Toward power as the
limit: PJM's 2028 or MISO's 2029 margin below its reference level.

How to run: the WP88 line in "How to run" (about 80 seconds); then the
catalog, rent, the catalog again, the audit and the summary report with its
PDF. No gap-model run. The outputs keep NERC area names and totals only.

### New power plants by region from EIA's generator list: what arrives on time, and when (WP87; 2026-12-19)

Result [I]: new plants cover about half of our 2027 data-center grid adds and
about a third of our 2028 adds, and almost none in PJM. With storage at half
credit and less the retirements that go ahead, the plants on EIA-860M add 10.5
GW net in the 12 months to October 2027 (52% of our 20.1 GW of data-center
grid adds at P50) and 7.9 GW in the 12 months to October 2028 (32% of 24.7
GW). At 30% and 80% storage credit the cover is 35-78% in 2027 and 25-43% in
2028. The rest has to come out of existing reserve margins, slower
retirements, imports and on-site power. PJM has 30 MW and 29 MW of firm
capacity listed for its shared grid in the two windows, against 6.7 and 7.5
GW of our data-center adds; PJM's 2028/29 auction counted 0.5 GW of new
generation and cleared 6.8 GW short [F]. That is the PJM hold case already on
our shock ladder. No model number moves and the call is unchanged.

What we read [F]:
- EIA's Preliminary Monthly Electric Generator Inventory (Form EIA-860M),
  https://www.eia.gov/electricity/data/eia860m/ (released 24 November 2026
  with October 2026 data; next release 23 December 2026). It covers existing
  and proposed units at plants with 1 MW or more of combined nameplate
  capacity; the capacities are EIA's preliminary estimates.
- The October workbooks of 2024, 2025 and 2026:
  https://www.eia.gov/electricity/data/eia860m/archive/xls/october_generator2024.xlsx;
  https://www.eia.gov/electricity/data/eia860m/archive/xls/october_generator2025.xlsx;
  https://www.eia.gov/electricity/data/eia860m/xls/october_generator2026.xlsx.
  Sheets read: Operating, Planned, Retired, Canceled or Postponed (the Puerto
  Rico sheets are skipped). Units are matched across lists on plant ID and
  generator ID.
- Our data-center grid adds by region (WS11 for 2027-2028; WS19 for
  2029-2030) and ERCOT's GIS gas (WP86).

How it works [E]:
- `gov/eia_pipeline.py` reads each list, checks the sheet totals, and maps
  each unit's balancing authority to our seven regions (PJM, ERCOT, MISO,
  SERC, SPP, WECC, NY/NE).
- Groups: gas combined cycle (about 24-36 months to build), gas turbines and
  engines (12-18 months), nuclear, other firm (coal, oil, hydro, geothermal,
  biomass, waste), storage, solar, wind. Firm = the two gas groups, nuclear
  and other firm.
- Status classes: building, over half done or complete (V, TS); building,
  half done or less (U); approved, not started (T); approvals pending or not
  started (L, P, OT).
- Fate: each unit due within 12 months on the October 2024 and 2025 lists,
  and each unit due in 12-24 months on the October 2024 list, is found again
  a year or two later: operating, later date, canceled, or not found.
- Rates: the share of MW operating by the end of its window, by group, status
  and horizon. A thin cell (under 300 MW) falls back first, for the 12-24
  month horizon, to the same group and status due within 12 months; then to
  all groups at the same status (at least 1,000 MW); then to the group's
  overall rate.
- Retirements: the share of MW due to retire within 12 months that retired on
  time, by region where the basis is large enough (PJM 3%), else national
  (27%).
- Expected: the October 2026 list by 12-month window (to October 2027, 2028,
  2029 and 2030), region, group and status, times the rates. Units for two
  named data-center campuses are kept apart (they are in our on-site line).
  Net added = firm expected + storage expected at 50% credit - retirements
  expected.
- Range for firm MW expected: the lowest and highest of three counts
  (status-weighted rates; unstarted and approved units at the rates for all
  groups; listed MW x the measured ratio of realized to listed firm MW).
- Comparison: data-center adds (facility GW) against net summer capacity one
  for one; load growth that is not data centers is left out, so the gap shown
  is the least that has to come from elsewhere.

What it shows (net summer GW) [E]:

| Window | Firm listed (shared grid) | Under construction | Firm expected | Storage expected | Retirements expected | Net added | Our data-center adds P50 | Cover |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Nov 2026 to Oct 2027 | 6.0 | 5.3 | 4.9 (4.8-5.1) | 17.0 | 2.9 | 10.5 | 20.1 | 52% |
| Nov 2027 to Oct 2028 | 12.6 | 3.4 | 6.9 (5.0-16.9) | 8.6 | 3.3 | 7.9 | 24.7 | 32% |

- Realized firm capacity: 3.3 GW (12 months to October 2025) and 6.1 GW (to
  October 2026), against 14.9 and 17.2 GW of storage [F].
- On time within 12 months: 68% of all MW and 78% of firm MW; of the 1.4 GW of
  firm MW still waiting for approvals, almost none. In 12-24 months (one
  cohort): 38% of all MW, 76% of firm, 29% of storage [F].
- Planned retirements: 27% of the MW due within 12 months retired on time;
  PJM 3% [F].
- The list to October 2028: 27% under construction, 5% approved but not
  started, 68% still waiting for approvals. Of that last part, 2.7 GW is
  combined-cycle plant, which we do not expect by October 2028: none of the
  0.8 GW of such MW in our 12-month cohorts arrived [E].
- By region, net added against our P50 (GW), to October 2027: PJM 0.1 / 6.7,
  ERCOT 3.7 / 3.8, MISO 0.0 / 3.0, SERC 2.5 / 2.8, SPP 1.1 / 1.4, WECC 2.8 /
  2.2, NY/NE 0.2 / 0.2; to October 2028: PJM 0.0 / 7.5, ERCOT 1.7 / 4.8, MISO
  2.3 / 4.0, SERC 0.0 / 3.5, SPP 0.5 / 1.8, WECC 3.3 / 2.8, NY/NE 0.0 / 0.3
  [E].
- Later windows, firm listed: to October 2029 SPP leads with 5.7 GW (PJM 2.7,
  MISO 2.7, SERC 2.1, ERCOT 2.0); to October 2030 MISO 7.5 GW. Lists three
  and four years out are incomplete by design [F].
- ERCOT gas on EIA's list (nameplate) is 2.4 GW for 2027 and 4.8 GW for 2028,
  against 1.9 and 9.1 GW of gas with signed agreements in ERCOT's GIS report
  (WP86) [F].

Method fix in this workstream: a first pass pooled all gas. Its 12-24 month
rate for gas still waiting for approvals (66%) came almost all from
combustion turbines. Splitting gas into combined cycle and turbines and
engines took the 2028 firm MW expected from 8.7 to 6.9 GW and the 2028 cover
from 39% to 32%; 2027 did not move (52%).

Fix in the report: the 23-24 December catalyst row said that a faster on-site
pace moves 2027 toward power as the limit. More power switched on moves the
call toward chips as the limit; the row now says so and adds the WP87 watch
items.

Signposts: each monthly EIA-860M release (next 23 December 2026, November
data): firm MW due by October 2027 and October 2028 by region, the share under
construction, combined-cycle MW still waiting for approvals, slips past the
window and cancellations, and planned retirements moved later. Toward chips
as the limit: firm MW for the shared grid due by October 2028 holds near 13 GW
with more of it under construction, and gas for PJM's shared grid gets listed
for 2028-2029. Toward power as the limit: more than about a third of the 2028
list moves past October 2028, or PJM's firm list stays near zero while
retirements go ahead. The downloads are in `data/wp87_eia860m/` (not in git).
The workbooks name plants, owners and counties; the outputs keep totals by
region, group and status only.

How to run: the WP87 lines in "How to run" (about 40 seconds); then the
catalog, rent, the catalog again, the audit and the summary report with its
PDF. No gap-model run.

### ERCOT's interconnection queue project by project: signed gas, last year's slips and the room to 2030 (WP86; 2026-12-19)

Result [I]: generation does not stop our ERCOT path at a zero margin through
2030, but on our path Texas runs at about its 13.75% reference margin from
2028. Of 94.4 GW of gas in ERCOT's queue in November 2026, only 17.3 GW has a
signed interconnection agreement and 6.3 GW has financial security, about the
same as the 6.3 GW of gas on ERCOT's December 2026 list. On last year's drift
in the list, the room at the summer net-peak hour to the 13.75% reference is
6.5 GW in 2028 and 11.9 GW in 2029 (about our P50 of 6.5 and 11.8 GW) and
15.9 GW in 2030 (1.9 GW short of our 17.8 GW); at a zero margin it covers our
P90 every summer to 2030. Our P90 path needs 2.0, 5.8 and 14.4 GW of firm
capacity beyond signed gas in 2028, 2029 and 2030. That means more hours in
which SB6 lets ERCOT curtail new large loads, and higher scarcity prices. The
first limit on our Texas path is still approvals (Batch Zero). No model number
moves and the call is unchanged.

What we read [F]:
- ERCOT's Generator Interconnection Status (GIS) reports (report type 15933),
  one workbook a month from November 2025 to November 2026: 13 workbooks
  (product page https://www.ercot.com/mp/data-products/data-product-details?id=PG7-200-ER;
  document list https://www.ercot.com/misapp/servlets/IceDocListJsonWS?reportTypeId=15933;
  each workbook at https://www.ercot.com/misdownload/servlets/mirDownload?doclookupId=<DocID>,
  e.g. November 2026 doclookupId=1305373207). The project sheet lists each
  large project that has asked for a full interconnection study (inactive
  projects are left out), with its fuel, MW, projected COD and milestones:
  signed interconnection agreement, financial security or notice to proceed,
  air permit, and the planning-model test (Planning Guide 6.9(1)). Side sheets
  list commissioning approvals, cancellations and inactive projects; the
  summary sheet and the trend sheet (monthly MW by fuel from November 2023)
  check the totals.
- ERCOT's December 2025 CDR and December 2026 resource list, through the WP85
  rebuild (gov/out/ercot_gen_forecast.json), for the drift and the room.

How it works [E]:
- `gov/ercot_gis.py` reads each workbook's project sheet (header row and
  sub-header asserted; no duplicate INRs), its side sheets, its summary and its
  trend sheet. Each month it checks that signed gas in the project list equals
  the summary's signed gas, and that the gas queue equals the trend sheet (to
  1 MW); all 13 months pass.
- Fate: each project with a signed agreement in November 2025 is found again
  in November 2026: commercial operation (a commissioning approval), same or
  earlier date, later date (MW-weighted median slip), cancelled or inactive,
  or not found (101.6 MW). Windows: due within the year, due by the summer
  2027 peak, due in the second half of 2027, due in 2028.
- Last six months: projects that met the planning-model test and were due from
  December 2025 to May 2026, against commercial operation by the 22 July 2026
  peak; applied fuel by fuel to the 1.7 GW of planned capacity at the 2027
  net-peak hour on the December 2026 list, the miss is 0.7 GW.
- Drift: the change in each summer's capacity at the net-peak hour between the
  December 2025 and December 2026 lists at the same horizon (18 to 6 months
  ahead is seen on summer 2027, 30 to 18 on 2028, 42 to 30 on 2029, 54 to 42
  on 2030). Pipeline drift (new storage, solar and wind at ERCOT's ELCC
  shares, and new thermal) is split from fleet one-offs (existing thermal
  ratings, switchable and mothballed units); only pipeline drift is carried
  forward, chained (2028 one step, 2029 two, 2030 three).
- Room: rebuilt capacity at the summer net-peak hour less the held load
  (WP85), with the drift, against our new ERCOT load (the WP85 path for
  2027-2028; the WS19 ERCOT adds for 2029-2030, P50 5.5 and 6.0 GW, with the
  P90s added year on year), at margins of zero, 13.75% and 22%.
- Signed gas pool: gas with signed agreements in November 2026, due from
  December 2026 to before June of each summer and not on the December 2026
  list (matched by INR); kept after last year's cancellation rate for signed
  2028 gas (19%); less the new thermal that the drift already counts.

What it shows (summer net-peak hour, GW) [E]:

| Summer | Drift | Room, list, 13.75% | Room, drifted, 0% | Room, drifted, 13.75% | Our new load P50 (P90) |
|---|---:|---:|---:|---:|---:|
| 2027 | 0.0 | 4.3 | 15.1 | 4.3 | 2.0 (3.1) |
| 2028 | -2.4 | 8.6 | 17.8 | 6.5 | 6.5 (10.3) |
| 2029 | -1.6 | 13.3 | 24.1 | 11.9 | 11.8 (18.7) |
| 2030 | +4.0 | 12.4 | 28.8 | 15.9 | 17.8 (27.9) |

- Gas in the queue each November: 15.5 GW (2023), 27.2 GW (2024), 52.7 GW
  (2025), 94.4 GW (2026). Signed gas: 6.0 GW (November 2025), 14.6 GW (May
  2026), 17.3 GW (November 2026), 9.1 GW of it due in 2028 [F].
- Signed projects due within the year (35.8 GW): 40% in commercial operation,
  3% same date, 55% later (median 11 months), 2% cancelled or inactive; gas
  88% in commercial operation, storage 56%, solar 35%, wind 13%. Due by the
  summer 2027 peak (18.4 GW): 17% same date, 71% later, 12% cancelled or
  inactive. Signed gas due in 2028 (3.3 GW): 81% same date, 19% cancelled [F].
- Planning-model projects due December 2025 to May 2026: 32% of 21.0 GW in
  commercial operation by the 22 July 2026 peak (gas 95%, storage 47%, solar
  25%, wind 0%) [F].
- Signed gas not on the list, due before each summer: 3.1 GW (2028), 5.1 GW
  (2029), 6.4 GW (2030), with 0.02 GW of it with financial security. Firm
  capacity beyond signed gas to hold 13.75%: P90 2.0, 5.8 and 14.4 GW; P50
  2.8 GW in 2030 only [E].
- At ERCOT's proposed 22% reference the drifted room is -1.1 GW (2027), 0.9
  GW (2028), 6.0 GW (2029) and 9.6 GW (2030) [E].

Signposts: each monthly GIS report (about the first business day): signed gas
by COD year and its share of the gas queue; the on-time share, cancellations
and financial security of signed 2027-2028 gas against last year's base
rates; and, with ERCOT's May 2027 CDR, summer 2027-2028 capacity against the
December 2026 list and the drift. The downloads are in `data/wp86_ercot_gis/`
(not in git). The workbooks name developers, counties and projects; the
outputs keep totals only.

### ERCOT's generation side for 2027-2028: reserve margins rebuilt on each resource list (WP85; 2026-12-19)

Result [I]: generation does not stop our ERCOT path in 2027-2028; approvals
do. On ERCOT's resource list of 30 November 2026, the summer net peak has room
for 15.1 GW of new load after November 2026 in 2027 and 20.1 GW in 2028 before
the reserve margin reaches zero, against our new ERCOT load of 2.0 GW (P90 3.1
GW) and 6.5 GW (P90 10.3 GW) by each summer peak. To ERCOT's 13.75% reference
margin the room is 4.3 GW in 2027 (it covers our P90) and 8.6 GW in 2028 (it
covers our P50, not our P90). The risk is in ERCOT's own load case: at ERCOT's
December 2025 load forecast the summer net-peak margin is 4.8% in 2027 and
-6.7% in 2028, and SB6 lets ERCOT curtail large loads before and during grid
emergencies. That favors on-site and standby power at Texas sites. No model
number moves and the call is unchanged.

What we read [F]:
- ERCOT's Report on the Capacity, Demand and Reserves (CDR) of December 2025,
  workbook and PDF: the last CDR with a load forecast and reserve margins
  (https://www.ercot.com/files/docs/2025/12/19/CapacityDemandandReservesReport_December2025.xlsx).
- ERCOT's generation resource reports of May 2026 (April snapshot) and
  December 2026 (30 November snapshot), issued in place of the May and December
  2026 CDRs, with no load forecast and no reserve margin
  (https://www.ercot.com/files/docs/2026/05/18/Generation_Resource_Forecast_May2026.xlsx;
  https://www.ercot.com/files/docs/2026/12/18/Generation_Resource_Forecast_December2026.xlsx;
  both linked from https://www.ercot.com/gridinfo/resource).
- PUCT Project No. 55999: ERCOT's requests of 18 May and 17 November 2026 to
  skip the CDRs, and the commission's order of 17 December 2026
  (https://interchange.puc.texas.gov/Documents/55999_240_1645523.PDF;
  https://interchange.puc.texas.gov/Documents/55999_313_1703163.PDF;
  https://interchange.puc.texas.gov/Documents/55999_325_1711283.PDF). ERCOT has
  no long-term load forecast until the Batch Zero list is final ("at least
  early 2027"); the next CDR is due in May 2027.
- ERCOT's Monthly Operational Overviews of 2026 (the WP84 downloads): the
  queue by fuel and the monthly peaks.

How the rebuild works [E]:
- `gov/ercot_gen_forecast.py` rebuilds ERCOT's protocol capacity for each
  season, year and hour (summer peak HE17, net peak HE21; winter HE8 and HE19)
  from the unit lists: thermal units (operating, unconfirmed retirements at
  the year's value, planned), switchable units net of those not available,
  mothballed units with return dates, RMR, hydro, private networks and DC ties
  as in the CDR, and each wind, solar and storage class times ERCOT's capacity
  credit (ELCC) share. On the December 2025 list the rebuild matches ERCOT's
  own totals (largest difference 0.0 MW), so we use the same method on the 2026
  lists with ERCOT's December 2025 load cases.
- Load cases: ERCOT's December 2025 forecast, its SB6 curtailment case, its two
  bookends, and our actuals-based path. The path: ERCOT's firm load less its
  own new large-load forecast; plus the large load at the July 2026 peak
  (ERCOT's 2026 large-load forecast, 7.6 GW, less the 3.0 GW by which the 2026
  peak of 91.1 GW fell short of ERCOT's forecast: 4.6 GW, close to the 4.4 GW
  drawn in July in ERCOT's own count); plus drawn growth to November 2026
  (WP84); plus half of each year's ERCOT data-center adds by each summer peak
  at full draw, and non-data-center large load at the 2026 pace. A 2 GW weather
  band. Tight case: every add of the year drawing by the peak, and a peak 2 GW
  hotter (our P90 still fits, at margins of 8.4% in 2027 and 4.1% in 2028).
- The units planned for summer 2027 and 2028 in the December 2025 CDR are
  matched in the December 2026 list by interconnection number, then by name
  and name prefix (two thermal plants run under new unit names); 109 MW of
  thermal is not found.

What it shows (summer reserve margins on the December 2026 list) [E]:

| Summer | ERCOT forecast | SB6 curtailment | TSP loads + SB6 | Actuals path P50 (P10-P90) |
|---|---:|---:|---:|---:|
| 2027 peak hour | 5.2% | 20.8% | 11.5% | 15.8% (17.0-14.4%) |
| 2027 net-peak hour | 4.8% | 23.0% | 12.1% | 17.1% (18.5-15.5%) |
| 2028 peak hour | -1.9% | 28.2% | 17.4% | 19.4% (23.2-14.8%) |
| 2028 net-peak hour | -6.7% | 26.6% | 14.4% | 16.6% (21.0-11.5%) |

ERCOT's published December 2025 margins at its own forecast: 2027 11.4% /
10.5%, 2028 -1.3% / -6.2% [F].

- Capability for summer 2027 fell from the December 2025 list to the December
  2026 list: storage -4.2 GW, solar -5.2 GW, wind -1.0 GW, dispatchable -2.4
  GW; counted ERCOT's way, -6.1 GW at the peak hour and -4.9 GW at the
  net-peak hour. Summer 2028: -0.7 / -0.5 GW. Summer 2029: +8.1 / +5.3 GW
  [F] / [E].
- Of 29.4 GW of storage, solar and wind planned for summer 2027, 43% is in
  service, 13% is still due by June 2027, 35% has a later date and 9% is not
  on the list. Of the thermal units, 79% is in service [F].
- Since December 2025: Sandy Creek 1 (933 MW) is out until 2028, Gregory Power
  (365 MW) is mothballed, and switchable capacity available fell from 1,338 MW
  to 623 MW [F].
- Planned thermal on the December 2026 list (summer MW, cumulative): 426 by
  2027, 3,001 by 2028 (2,472 MW of it with Texas Energy Fund loans), 5,963 by
  2029. Gas in ERCOT's queue grew from 57.4 GW (January 2026) to 94.4 GW
  (November), about 15 times the 6.3 GW of gas on the planned list; battery
  fell from 178.7 to 160.1 GW and solar from 162.1 to 155.8 GW [F].
- Winter at ERCOT's forecast on the December 2026 list: 2027/28 0.1% at the
  morning peak and 4.4% at the net peak; 2028/29 -4.8% and -1.2% [E].

Signposts: ERCOT's May 2027 CDR (the 2027 summer margin at 10% or more and the
2028 margin above zero, against a 2027 margin below zero); the next resource
list (how much of the 3.7 GW of storage, solar and wind still due by June 2027
is in service); gas in the queue against gas with signed agreements. The
downloads are in `data/wp85_ercot_cdr/` and `data/wp85_puct/` (not in git).

### ERCOT's own monthly count of approved and drawn large load (WP84; 2026-12-19)

Result [I]: ERCOT's own monthly reports show less new large load in 2026 than
our ERCOT inputs, but the gap is small for the call. Approved load grew 0.7 GW
in 2026 and has not moved since July; drawn load grew 0.8 GW. At 70-80% data
centers, that is 0.5-0.6 GW of data-center load, below the low end (1.0 GW) of
our 2026 ERCOT number (P50 1.6 GW). In a copy of the model (not folded in), it
lowers 2026 power from 14.7 to 14.4 GW and moves the 2027 chance that chips are
the limit by less than a point. 2027 is the swing: each GW of ERCOT data-center
hookups in 2027 moves the 2027 chance by about 5 points (base runs; about 4.5
points reconciled). No model number moves and the call is unchanged.

What we read [F]:
- ERCOT's Monthly Operational Overview for each month from January to November
  2026 (board papers on www.ercot.com; the links are in
  `gov/inputs/ercot_llis_2026.json`, the PDFs in `data/wp84_ercot/`, not in
  git). Each issue has one sentence on large loads: "Of the X MW that have
  received Approval to Energize, ERCOT has observed a non-simultaneous monthly
  peak consumption of Y MW in <month>". Drawn load is the sum of each load's
  own peak in the month. `gov/ercot_moo.py` reads the sentence with pdftotext
  and keeps ERCOT's words beside the numbers.
- The queue table (large load by stage and by the year it asks to start) in
  the January to July issues; ERCOT dropped it after July. The table is an
  image, so we typed it from the page image (`queue_tables` in the input
  file); the script checks each column sum against the table's total.

| Month 2026 | Approved (MW) | Drawn (MW) | Drawn share |
|---|---:|---:|---:|
| January | 8,787 | 4,049 | 46.1% |
| February | 9,043 | 4,037 | 44.6% |
| March | 9,042 | 4,008 | 44.3% |
| April | 9,012 | 4,006 | 44.5% |
| May | 9,062 | 4,145 | 45.7% |
| June | 8,926 | 3,966 | 44.4% |
| July | 9,456 | 4,370 | 46.2% |
| August | 9,456 | 4,316 | 45.6% |
| September | 9,456 | 4,132 | 43.7% |
| October | 9,456 | 5,115 | 54.1% |
| November | 9,456 | 4,833 | 51.1% |

What it shows [F] / [I]:
- Approved load rose 669 MW and has been flat for five months (the pause on
  new data-center and crypto loads from 3 August). The pace before the pause
  was 112 MW a month (1.34 GW a year). Approved load fell in March, April and
  June (a load left or was cut).
- Drawn load rose 784 MW (78 MW a month), with a peak of 5,115 MW in October.
  ERCOT's May text calls a 139 MW rise a "slight decrease"; we keep the
  numbers as printed and list the month (`summary.word_mismatch`).
- Queue: load asking to start by the end of 2027 grew from 85.0 GW (January)
  to 203.5 GW (July), and by 2030 from 237.2 to 446.8 GW; all years to 2033
  came to 467.4 GW in July. Load with its studies done for a start by 2027
  grew from 8.3 to 42.0 GW. Of the 66.9 GW asking to run by the end of 2026
  (July table), 14.1% had approval to energize by November and 7.2% drew
  power [I]: the queue is a list of requests, not supply.
- Correction: approved load in February 2026 was 9.0 GW (9,043 MW), not the
  8.9 GW of the secondary source that the doc gave before.

The model check [E] / [I] (`model_check` in
`gov/out/ercot_large_load_monthly.json`):
- Our ERCOT data-center grid adds (`supply/grid/out/grid_balance.json`,
  regions.ERCOT; P10 / P50 / P90, facility GW): 1.0 / 1.6 / 2.4 in 2026,
  2.0 / 3.8 / 6.0 in 2027 and 2.5 / 4.8 / 8.0 in 2028.
- ERCOT's 2026 count at 70-80% data centers: 0.47-0.54 GW on approvals and
  0.55-0.63 GW on drawn load, below our P10.
- The approvals that our 2027 values need (our adds over a 75% data-center
  share): 2.67 / 5.07 / 8.0 GW. The approved total is then 10.8 / 12.0 /
  13.5 GW by mid-2027 and 12.1 / 14.5 / 17.5 GW by the end of 2027 (9.5 GW
  now). Our P50 needs 33% of the 15.5 GW in line (6.6 GW ready but blocked,
  2.0 GW for Q1 2027, 6.9 GW for Q2 2027) and 3.8 times the pace before the
  pause.

The side run (`gov/ercot_side_run.py`; about 2 minutes) puts each case into
copies of the grid build (`supply/grid/build_grid.py`, run in memory), the gap
model's 20 worlds and the reconciliation weights. The base case gives the
stored values (checked).

| Case | ERCOT adds, P50 (GW) | 2026 power, P50 (GW) | 2027 power, P50 (GW) | 2027 chance chips bind: base / inside / reconciled | 2028: base / reconciled |
|---|---|---:|---:|---|---|
| Base (our inputs) | 1.6 / 3.8 / 4.8 | 14.7 | 28.8 | 71.2% / 64.5% / 45.8% | 92.4% / 56.9% |
| ERCOT's 2026 count | 0.7 in 2026 | 14.4 | 28.8 | 71.5% / 64.8% / 46.1% | 92.4% / 56.9% |
| + 2027 at the 2026 pace | 1.0 in 2027 | 14.4 | 26.0 | 54.4% / 47.8% / 33.2% | 93.1% / 58.0% |
| + 2027 at our low end | 2.0 in 2027 | 14.4 | 27.1 | 61.7% / 54.9% / 38.3% | 92.8% / 57.6% |
| + ready loads approved early | 6.0 in 2027 | 14.4 | 31.0 | 81.5% / 75.6% / 55.7% | 91.8% / 56.0% |

The cases [E]: the 2026 case is ERCOT's count with room for loads under 75 MW
and for late-December approvals after the restart (0.4 / 0.7 / 1.5 GW, P10 /
P50 / P90). The 2027 cases keep it and set 2027 to 0.6 / 1.0 / 1.5 GW (the pace
before the pause), 1.5 / 2.0 / 2.7 GW (about our P10) and 4.5 / 6.0 / 7.5 GW
(most of the ready loads and the Q1 2027 loads approved in the first half).
2028 stays as in WS11.

Why it is not folded in [I]: ERCOT's count leaves out loads under 75 MW; ERCOT
enters only one of the three methods behind our 2026 grid number (the sum of
regions; the other two are meters and PJM scaled); approvals restarted on
16 December, after the November data; and the 2026 move is 0.3 GW of 14.7 GW.

Signposts [E]: the ERCOT drawn-share row now uses ERCOT's own numbers (51% in
November; the doc gave about 55% from a secondary source) with thresholds on
drawn-load growth: about 200 MW a month or more in the first half of 2027
says approved load becomes used load; under about 100 MW a month, as in 2026,
says it does not. A new row reads approvals by June 2027: 12 GW or more is on
our path; under 11 GW is our low end or below (the 2027 chance 54-62% of base
runs, 33-38% reconciled).

What changed in the doc and report:
- Main tab: the ERCOT list ("ERCOT: the pause in numbers") gives ERCOT's own
  monthly count and a new queue item; the "Energized but idle" item gives the
  November numbers (about 40-50% of capacity draws power, was 40-55%); the
  monthly test paragraph gives 51%; the signpost table has the edited
  drawn-share row and the new approvals row; the section "Signposts that
  select a world" names ERCOT's monthly report as the first power reading of
  2027, and its chart has a new ERCOT row; the eighty-eighth change log.
- Supply tab: the ERCOT row of the WS11 grid table gives ERCOT's own monthly
  count and the side-run result.
- Database tab: the new asset's row, the count (53 data assets in 312 files)
  and a dated paragraph.
- Summary report: one sentence in the site check (section on how each side is
  counted) and a row in the table of dated events (19 January 2027, then
  monthly). The PDF is regenerated (75 pages; the row is on page 69).
- Catalog: the new asset gov_ercot_large_load_monthly (53 assets in 312
  files).

### Signposts with past dates and a stale-number check of the summary report (WP83; 2026-12-19)

Result [I]: no number in the summary report is stale. One signpost with a past
date (ERCOT's audit report of 10 December) gave no result; it now does, from
facts already in the doc and the repo. No model number moves and the call is
unchanged.

How we checked [E]:
- The summary report's text (the HTML as text) went through the context check
  of WP82 (`docgen/stale_scan.py` with base d552b70, then a filter that keeps
  a match only when the nearby words name the same link or group and year as
  the output that moved). It kept 41 places; each one is another value that
  rounds to the same figure.
- We read each signpost on the main tab whose date is 19 December 2026 or
  before (the signposts section, its dated tables and the chart "Signposts
  that select a world") and each event in the report's table of dated events.
  Broadcom (9 December), TSMC's November sales (10 December), Oracle
  (14 December), the Texas PUC meeting and Micron (17 December) and the PJM
  review of utility load requests (18 December) already give their results in
  the tables. The PJM 2029/30 auction result comes on 22 December.

What changed [F]:
- Main tab, the signpost row "ERCOT grid audit report": it gave only the
  10 December target. It now gives the result: the audit disqualified 18 of
  the 252 Batch Zero loads (11.2 GW); all 26 loads (9.7 GW) that had passed
  every study passed it; on 16 December ERCOT told the commission that
  approvals to energize resume for verified base loads that meet the
  energization conditions, and that the Batch Zero study restarts in January
  2027; a 400 MW data center in Temple paused construction until its
  developer's complaint about the reclassification is settled (Tom's
  Hardware, 12 December, citing Bloomberg) [F, secondary]. As in the Oracle
  row, the name now carries the result: "(reported: neutral for 2027)" [I],
  because the restart backs the model's 3.8 GW of ERCOT hookups in 2027.
- Main tab, the chart "Signposts that select a world": the PJM review of
  18 December now shows its result ("Done Dec 18: CRA path earlier, not lower;
  leans to chips"), as in the PJM load-forecast row. It gave only the reading
  rule before ("Accepted load below filed load: power slower").
- Summary report: the table of dated events now runs in date order (the
  `CATALYSTS` list in `docgen/gen_summary_report.py`). The 22 December auction
  stood above the events of 17 and 18 December, and the Kilby decision (by
  31 December) stood above the releases of 23 and 24 December. The PDF is
  regenerated (75 pages; the table is on pages 68-69).
- Main tab: the eighty-seventh change log. No database-tab paragraph: the
  registry does not change.

Files: `docgen/gen_summary_report.py`, `report/ai_power_vs_chips_summary.html`
and `.pdf`.

How to run: the report (section "How to run"). No model run.

### Stale-number check of the supply, reconciliation and main tabs after WP67-WP81 (WP82; 2026-12-19)

Result [I]: no current-state number on the three tabs is stale. Four dates
were behind and are now current, and the supply tab has a new note on model
versions. No model number moves and the call is unchanged.

How we checked [E]:
- `docgen/stale_scan.py` with base d552b70 (WP66) against the outputs that
  changed since then: the chain, the reconciliation, the site ledger, the
  memory street check, the labor outside check, the rent balance and the
  screen. (The six market checks and the raw rent file are new since the base,
  so the scan skips them.) It found 1,591 places where an old value could
  stand: 619 on the main tab (before the change logs), 847 on the supply tab
  and 125 on the reconciliation tab.
- Two filters kept the matches to read by hand: each match near words for
  rent, pool or labor, and every reconciliation and chain match (168); and
  each match whose nearby words name the same link and year as the output
  that moved (98).
- Every match is another value that rounds to the same figure (for example,
  76.5% is the US share of 2026 chips; the scan matched it to an old
  custom-chip rent of $76.5B in one world), or an old value given on purpose
  in a "(was ...)" note or a change log. The rent numbers that the supply tab
  shows match `supply/rent/out/rent_balance.json`: memory $670B in 2029 and
  $765B in 2030; the labor link $15B and $17B in 2027 and 2028, its wage part
  $9B and $10B; the fiber makers' $3.3B ($2.1B on data-center sales); the
  generator-set makers' $3.1B ($1.4B).
- We compared the base results of model v4.9, v4.10 and v4.11
  (`model/results/gap_results_v4_9.json`, `gap_results_v4_10.json` and
  `gap_results_v4.json`): no 2026-2028 value moves. So the supply tab's
  2026-2028 numbers labeled model v4.9 or v4.10 hold for v4.11.

What changed [F]:
- Main tab: the header now says updated 2026-12-19 (was 2026-12-18), and the
  call line says "as of 19 December 2026" (was 2026-12-18), as the summary
  report does.
- Supply tab: the header said "Data as of 11 December 2026". It now says that
  each section gives the date of its data, from 11 to 19 December 2026, and
  that model v4.10 and v4.11 changed only 2029-2030.
- Summary report: the test section said that the outside figures are as of
  18 December 2026. It now reads the date from `recon/out/recon.json`
  (`basis.as_of`, 2026-12-19 since WP67) through a new helper, `iso_long`, in
  `docgen/gen_summary_report.py`. The PDF is regenerated (75 pages).
- Main tab: the eighty-sixth change log. No database-tab paragraph: the
  registry does not change.

Files: `docgen/gen_summary_report.py`, `report/ai_power_vs_chips_summary.html`
and `.pdf`.

How to run: the report (section "How to run"). No model run.

### News sweep after WP80: small sites, a West Virginia halt, Texas phantom load and Colossus 3 (WP81; 2026-12-19)

Result [F] / [I]: no model number moves and the call is unchanged. Since WP79
the feeds have one new data-center item (Tom's Hardware on small sites, 19
December). Its links and the Tom's data-centers tag led to older items that
were not yet in the repo. Four go into the inputs as text or as a screen row:

- Small sites for inference (the twelfth screen row) [F] / [E]. Microsoft and
  Prime Group Holdings, the largest US self-storage operator, plan to turn 347
  self-storage sites into small inference data centers. The first (Marietta,
  Georgia; 18 MW) is due to start in December 2026, and the whole plan takes
  about 10 years. Nvidia is in talks with Brightspeed to fit out about 130 old
  telco buildings (about 1 GW in all; cooling and local permits still
  needed). OpenAI and Anthropic seek 20-30 MW deals while gigawatt campuses
  lag. Sites this small are below the large-load lists of WS11 and the site
  ledger, so the model does not count them [I]. We put 0.05-1.0 GW of extra
  power in 2027 (about 0.3 GW) and 0.2-2.5 GW by the end of 2028 (about
  0.8 GW) [E]. At the shock ladder's slopes near the base (about 5 points a
  GW in 2027 and about 2.5 in 2028), that adds about 1.5 points to the
  reconciled 2027 chance that chips are the limit and about 2 points in 2028
  [E]. We do not fold it in: the pace is a guess, and small sites meet the
  same local opposition as large ones (90.5% of 10,202 public comments at 906
  local meetings in 2026 were against data centers [F]). Who earns the rent
  [I]: owners of buildings that already have power and fiber, the hosts that
  fit them out, and makers of small, fan-cooled and closed-loop gear.
- A West Virginia halt (the Monarch row of the on-site ledger) [F]. Tom's
  Hardware reports (2026-12-11, citing Bloomberg) that Nscale will halt
  construction of its West Virginia data center because of financing
  problems. In September it reported an Anthropic deal of about $45B for
  about 460 MW at a West Virginia development of Nscale. The Monarch row
  (300 MW of nameplate in 2027, 700 MW in 2028) keeps class P3 [I]: the final
  air permit is still the record, the base rates already cut grade 3 by half
  or more, and the halt has one secondhand source. As grade 4 in 2027 (a test
  on a copy of the repo), the row moves the base-rate cases by 0.03 GW or
  less: the back-test's 2027 power from 19.67 to 19.65 GW, the mid case from
  21.16 to 21.13 GW and the low case from 17.66 to 17.64 GW; the odds move by
  0.2 points or less [E]. The shown mid and low cases would each fall by
  0.1 GW (21.2 to 21.1; 17.7 to 17.6). The row's 2028 text now says that the
  2028 step needs new money.
- ERCOT's audit (the ERCOT facts of the utility evidence) [F]. ERCOT's audit
  of 2026-12-10 reclassified 18 of the 252 Batch Zero loads. One of them, a
  400 MW data center under construction in Temple, paused construction until
  its developer's complaint about the reclassification is settled (Tom's
  Hardware, 11 and 12 December, citing Bloomberg).
- Phantom load (the same facts) [F] / [I]. Wood Mackenzie estimates that
  about two-thirds of the power that AI data centers ask of utilities and
  grid operators will not be built: developers file at several utilities, or
  several projects chase one customer. If one-third of the developers' own
  plans in ERCOT's December report is built (8.6 GW of the 25.8 GW of peak in
  2027; 28.3 GW of the 85.0 GW in 2028), the model's ERCOT grid adds (3.8 GW
  in 2027; 8.6 GW by the end of 2028) are 44% and 30% of it [I]. Our ERCOT
  numbers come from verified loads and studies, not from requests, so the
  phantom share does not reach them.

Checked and not folded:
- Colossus 3 [F] / [I]. SpaceX won a 7-2 zoning vote in Cochise County,
  Arizona, on 9 December 2026 for a $50B, 6 GW campus. It still needs permits
  and final approval, aims to finish construction by the end of 2028, and
  promised $3.6B for substations, transmission lines and batteries (Tom's
  Hardware, 2026-12-10, citing Bloomberg). No power source, utility contract
  or generation permit is public. Arizona's interstate gas pipelines are full
  until the Transwestern / Desert Southwest expansion in late 2029 (the WP32
  gas balance), so on-site gas power at this scale is at best a 2029 claim
  on the same turbine and engine makers [I]. It is not in the 2027-2028
  numbers. Watch its power source (WORKPLAN row 99 (b)).
- SpaceX's "10 GW in 2027" (Tom's Hardware, 2026-11-05, on SemiAnalysis):
  already in the money inputs (our 2027 mode for SpaceX/xAI is about 2-3 GW
  added; SemiAnalysis's 6-8 GW case sits at and above the high end).
  Colossus 2's temporary turbines and their phase-out by July 2027 are in
  WS16.
- More than 300 local bans that delayed three projects, with 2.3 GW held up
  against 38 GW due online in 2027 (Tom's Hardware, 2026-10-18, on
  SemiAnalysis): already in the WP33 moratorium cases.
- Texas permits (Tom's Hardware, 2026-10-24 and 2026-11-27): TCEQ suspended 17
  stormwater construction permits for data centers and shut its automatic
  filing portal in October; in late November the state lifted the freeze on
  approvals for more than 1,800 projects (about 474 GW of requests) before the
  governor-elect takes office. Already in this README: the TCEQ pause ended
  (status of 28 November), ERCOT restarted energizations for verified base
  load (WP37), the governor-elect's promised stop, and the Texas-freeze test
  of WORKPLAN row 35.
- New York's year-long ban on new data centers above 50 MW (the same Tom's
  pages): our NY/NE row already carries a moratorium; small.
- Amazon dropped plans for four Northern Virginia data centers after local
  opposition; the land goes to housing (the same Tom's pages). No names or
  dates are given, so the item cannot be matched to the ledger. PJM's January
  2027 load forecast is where such drops show [I].
- H.R. 9340, the Ratepayer Protection Act (passed by the House; Tom's
  Hardware, 2026-09-18): loads of 100 MW or more would pay the full
  incremental cost of grid upgrades made for them, also if they leave; states
  have two years after enactment to consider it. Cost allocation is in the
  BAAJA screen row and the credit view; no 2027-2028 effect [I].
- SemiAnalysis, Utility Dive, PJM Inside Lines, EIA, DOE, ERCOT, GE Vernova,
  TrendForce and Epoch AI: no new item since the WP79 sweep.

Conviction: the call and its conviction do not change. The halt points the
same way as the base rates (late power); the small sites point the other way
(a little more power). Both are small next to the room (2.9 GW to the half bar
in 2027, 11.9 GW in 2028).

Changes:
- `supply/screen/inputs/screen_inputs.json` (hand-kept): the small_sites row
  and four Tom's Hardware sources. `supply/screen/out/screen.json` and
  `screen_table.md` gain the row; the moratorium cases do not change.
- `sites/inputs/onsite_permits.json` (hand-kept): the Monarch row's 2027 and
  2028 texts and the permit note (class P3 in both years, unchanged).
- `sites/inputs/utility_evidence.json` (hand-kept): two ERCOT facts (the
  Temple pause; the phantom-load estimate with the 44% and 30% comparison).
- `sites/out/site_ledger.json` and `report/site_ledger_2027.html`: the Monarch
  texts. No number changes; the base rates and the back-test are not re-run
  (they read grades only).
- `catalog/registry.json`: the screen's record (12 screen rows) and sources
  (WP63's fiber sources were missing and are added). Catalog: 52 assets, 306
  files, ledger rows 58, problems 0. The rent model, the audit and the
  summary report do not change.
- Doc: supply tab (the screen table gains the small-sites row), main tab (the
  eighty-fifth change log), database tab (the screen's row and a dated
  paragraph).
- WORKPLAN row 99.

How to run:
```
python3 -I sites/site_ledger.py data/epoch_20261215
python3 -I supply/screen/build_screen.py
python3 -I catalog/build_catalog.py
```

Sources:
https://www.tomshardware.com/tech-industry/data-centers/firm-plans-to-turn-self-storage-sites-into-tiny-ai-data-centers-with-microsoft-partnership-residents-protest-proposed-sites-as-developer-says-projects-are-solely-for-that-local-community [F] ;
https://www.tomshardware.com/tech-industry/data-centers/nvidia-wants-to-repurpose-over-130-old-telco-buildings-as-tiny-data-centers-report-claims-company-in-talks-with-brightspeed-after-pitching-idea-to-parent-company-apollo-global-management [F] ;
https://www.tomshardware.com/tech-industry/data-centers/openai-and-anthropic-are-reportedly-seeking-out-smaller-data-center-deals-to-meet-current-demand-20-30-mw-facilities-to-provide-capacity-as-mega-structures-undergo-construction [F] ;
https://www.tomshardware.com/tech-industry/data-centers/america-hates-data-centers-new-database-reveals-more-than-90-percent-of-10-000-public-comments-are-negative-only-21-percent-mention-ai-73-percent-of-meetings-had-no-data-center-supporters-water-is-the-number-one-concern [F] ;
https://www.tomshardware.com/tech-industry/data-centers/two-thirds-of-planned-texas-data-centers-dont-have-customers-yet-as-phantom-ai-projects-increase-power-requests-risk-driving-homeowners-utility-prices-much-higher [F] ;
https://www.tomshardware.com/tech-industry/data-centers/spacex-wins-vote-for-controversial-usd50-billion-6-gigawatt-colossus-3-ai-data-center-in-arizona-despite-huge-public-opposition-residents-boo-approval-after-nearly-10-hour-hearing-which-saw-concerns-raised-over-water-power-and-wildlife [F] ;
https://www.tomshardware.com/tech-industry/data-centers/spacex-plans-to-build-more-data-center-compute-than-googles-entire-lifetime-capacity-in-just-1-5-years-analysts-say-target-is-realistic-spacex-to-build-staggering-10-gigawatts-of-compute-in-2027-alone [F] ;
https://www.tomshardware.com/tech-industry/data-centers/300-plus-local-data-center-bans-have-only-delayed-just-three-us-projects-bans-much-more-bark-than-bite-only-2-3-gigawatts-of-data-centers-are-held-up-versus-38-gigawatts-expected-online-in-2027 [F] ;
https://www.tomshardware.com/tech-industry/data-centers/house-passes-act-to-make-ai-data-centers-pay-for-grid-upgrades-to-minimize-impact-on-residents-measure-directs-states-to-consider-adoption-of-federal-standard-within-two-years-of-passing [F] .
The Nscale halt is cited in `sites/inputs/onsite_permits.json`.
The Texas permit pages of 24 October and 27 November were read but are not
cited by address here. The plain downloads are kept in `data/wp81_sweep/` and
`data/wp81_sweep2/` (not in git).

### The decision page read again: a line for equity and one stale share (WP80; 2026-12-19)

Result [I]: no model number moves and the call is unchanged. The top of the
Decision page (doc and summary report) gets a line for equity from the book
of the ten checked names, and one stale number is fixed. The call-table check
now also reads the top of the page, so this kind of stale number is found.

What changed:
- A line for equity [I]. "What it means" spoke only to credit and to where
  the rent sits. It now also gives the three groups at the 10% hurdle (NRG,
  Talen, Siemens Energy and Vistra clear with no rent after our path; Nvidia
  and Micron clear only if the rent lasts; GE Vernova, Constellation,
  Broadcom and Vertiv miss even with the rent kept), the four names that keep
  their group at every hurdle from 8% to 12% a year (NRG, Micron,
  Constellation and Vertiv) and the age of the prices (7-18 December 2026;
  six are more than seven days old). The report builds the line from
  `supply/power_street/out/book_check.json` (`equity_line()` in
  `docgen/gen_summary_report.py`; it checks that the names and their order
  are the book's groups). The doc's line is hand-kept.
- A stale share [E]. The same list said that the chip side earns 94-95% of
  the 2028 rent pool in each world. Since WP74 it is 94-96% (94.3%, 95.9%,
  95.3% and 94.1% by world: the chip side's P50 over the pool's P50, from the
  worlds block of `supply/rent/out/rent_balance.json`). The WP74 change log
  had the new value; this line kept the old one. The report computes the
  share and was right. `docgen/stale_scan.py` compares numbers with stored
  output values, and this share is not stored, so the scan could not find it.
- The check. `docgen/check_call_table.py` now also checks seven phrases at
  the top of the Decision page, in the current-state text only (before the
  first dated change log): the odds with outside views weighted in (and the
  model alone), the 2027 power at on-time base rates, the two break-evens,
  the odds at on-time base rates, the back-test, the chip side's share of the
  2028 rent pool and the line for equity. On the export before this fix it
  gives "bad 2" (the share and the missing line); after it, "bad 0".
- The report's first page. The decision box no longer has to stay on one
  page in print, so the call starts on page 1 (before, page 1 held only the
  title). The PDF has 75 pages (was 76).

Limits: the phrase checks match the doc's words exactly. A change of wording
at the top of the page needs the same change in `top_box()` of the check.
The other numbers at the top of the page (the idle-chip costs, the document
shares, the outside medians and the Texas cases) are still checked by hand,
against the report, which computes each one; they match.

Files: `docgen/check_call_table.py`; `docgen/gen_summary_report.py`;
`report/ai_power_vs_chips_summary.html` and `.pdf`; the doc's main tab (the
line, the share and the eighty-fourth change log; rev 1176).

How to run (from ai-power-vs-chips/): export the main tab as markdown, then
`python3 -I docgen/check_call_table.py . <export.md>` (bad 0), and
`python3 -I docgen/gen_summary_report.py` then
`node docgen/render_report_pdf.js` for the report.

### The hurdle band: groups and entry levels at 8-12% a year (WP79; 2026-12-19)

Result [I]: no model number moves and the call is unchanged. The groups and
entry levels of WP77 and WP78 used one 10% hurdle. They now come at five
hurdles: 8, 9, 10, 11 and 12% a year. The band covers the rates that the six
checks use themselves: 9-11% for Nvidia, Broadcom, Vertiv and the plant
owners, 8-10% for the turbine makers (central 9%) and 9-12% for Micron. Six
of the ten groups change between 8% and 12%. Four hold: NRG clears, Micron
clears only if the rent lasts, and Constellation and Vertiv miss even with
the rent kept. Five names clear at 8% (Nvidia joins); only NRG clears at
12%. Inside 9-11%, five groups hold (Talen also).

The ten names [E] (price; return a year with no rent after our path / with
the rent kept, which is also the highest hurdle that the name clears in
each case; group at 8 / 9 / 10 / 11 / 12%; buy level at 8 / 10 / 12%;
walk-away level at 8 / 10 / 12%):
- NRG ($97.08): 16.1% / 17.4%; clears at all five; $197 / $156 / $129;
  $218 / $171 / $141.
- Talen ($378.56): 11.4% / 13.9%; clears up to 11%, only if the rent lasts
  at 12%; $561 / $438 / $359; $713 / $550 / $446.
- Siemens Energy (EUR 123.02): 10.9% / 12.3%; clears up to 10%, then only if
  the rent lasts; EUR 192 / 139 / 109; EUR 230 / 163 / 127.
- Vistra ($137.04): 10.2% / 11.4%; clears up to 10%, only if the rent lasts
  at 11%, misses at 12%; $176 / $139 / $116; $201 / $158 / $130.
- Nvidia ($119.22): 8.9% / 10.8%; clears at 8%, only if the rent lasts at
  9-10%, misses at 11-12%; $135 / $105 / $87; $170 / $130 / $106.
- Micron ($678.07): 4.6% / 46.8%; only if the rent lasts at all five;
  $633 / $610 / $587; $1,633 / $1,544 / $1,462 (an upper bound).
- GE Vernova (about $744): 7.0% / 9.1%; only if the rent lasts at 8-9%,
  misses at 10-12%; $616 / $459 / $371; $911 / $650 / $505.
- Constellation ($243.23): 6.8% / 7.8%; misses at all five;
  $203 / $160 / $133; $237 / $185 / $152.
- Broadcom ($391.05): 6.6% / 9.8%; only if the rent lasts at 8-9%, misses at
  10-12%; $304 / $231 / $187; $517 / $380 / $298.
- Vertiv (about $181): 4.9% / 7.0%; misses at all five; $98 / $78 / $66;
  $151 / $116 / $94.
- Count (clears / only if the rent lasts / misses): 8% 5/3/2; 9% 4/4/2;
  10% 4/2/4; 11% 2/3/5; 12% 1/3/6. No return is within 0.05 points of a
  band hurdle.

What it shows [I]:
- For four names the hurdle decides the call more than the price does. Two
  points on the hurdle (from 10% to 8% or 12%) move the buy level of nine
  names by +26% to +38% and -16% to -21%. For Vistra (+2%), Siemens Energy
  (+13%), Talen (+16%) and Nvidia (-12%), the move from the price to the buy
  level at 10% is smaller than either change. Micron is the exception: its
  buy level moves only 4% each way (its walk-away level 5-6%), because its
  check ends in a fixed 10x multiple on the earnings after fiscal 2030, not
  in a growing perpetuity, and about four-fifths of its buy level is cash to
  fiscal 2030.
- Nvidia is the hurdle call. Its buy level on our P50 is $135 at 8%, $118 at
  9%, $105 at 10%, $95 at 11% and $87 at 12%. At 9% the price ($119.22) is
  1% above the buy level; at 11% and above it is above even the walk-away
  level ($116 at 11%). The WP78 zone of $95-110 is a zone at 10%.
- The long side of the power layer is the most exposed. With no rent after
  our path, Vistra clears only up to 10.2%, Siemens Energy up to 10.9% and
  Talen up to 11.4%. With the rent kept, Vistra misses above 11.4%. NRG
  clears at every hurdle in the band, but on retail power, which our map
  does not test.
- Broadcom and GE Vernova move to "only if the rent lasts" at 9% (their
  returns with the rent kept are 9.8% and 9.1%). GE Vernova's walk-away
  level at 9% is $759, 2% above its price; Broadcom's is $438, 12% above.
- One of the four that hold is near the edge of the band. Constellation's
  return with the rent kept is 7.8%, so at 8% its walk-away level ($237) is
  only 2% below its price. The returns that set the groups of NRG, Micron
  and Vertiv are at least 1 point from the nearest band hurdle.
- What to do: state the hurdle first. Read the groups at 10% as before, but
  treat only the four names that hold across 8-12% as firm readings. For the
  other six, a group says as much about the hurdle as about the stock. The
  stances of WP77 and the levels of WP78 do not change. Conviction: medium
  that the four hold (Constellation only just); low on the other six groups
  across hurdles.

Method [E]:
- Each of the six checks gives its value per share at 8, 9, 10, 11 and 12%
  on the paths that `book_check.py` reads (`levels_by_hurdle`): Nvidia and
  Broadcom on the money path, Vertiv on the lead path, at k = 0 and k = 1;
  the plant owners at k = 0 and on our P50 held (k = 0.9); the turbine makers
  on our P50 path at k = 0 and k = 1; Micron at normal margins after fiscal
  2030 and with the fiscal 2030 EPS held. Three checks in each: at 10% the
  levels equal the WP78 levels; the price is at or below a level exactly
  when the return is at or above that hurdle; the levels fall as the hurdle
  rises.
- `book_check.py`: the group at each hurdle from the two returns, checked
  against the levels; the change in each level from 10% to 8% and 12%; the
  move from the price to each level, rounded once from the raw values
  (`hurdle_band.moves`); the names that hold their group across 8-12% and
  across 9-11%; the count by group; and the names whose return is within
  0.05 points of a band hurdle (none). Seven new checks: 25 in all. Inputs:
  `hurdle_band`, `hurdle_band_inner` and `hurdle_band_basis` in
  `book_inputs.json`.
- A fix in `ipp_check.py`: the list of failed checks is now taken after
  every check. Before, the two WP78 reading-rule checks ran after the list
  was taken; both passed, so no output value changed.
- No existing output value changed: each check gained new keys only (a
  flattened compare against the WP78 outputs: 0 changed, 0 removed).

Limits: the band tests the screen, not each company's cost of capital; it
sets no hurdle by name. The returns and levels rest on the same inputs as
WP77 and WP78, most of them from search text, and the plant owners' levels
rest on their own guides. Micron's walk-away level is an upper bound. The
band holds each path fixed: if a higher hurdle comes with higher rates, the
paths also move (for example, the money that funds chips), and the checks
do not model that. Six prices are more than seven days old.

Files: `supply/power_street/{nvda,avgo,vrt,ipp,turbine,book}_check.py` and
their outputs (new keys only); `supply/power_street/inputs/book_inputs.json`
(the band); `supply/dram/street_check.py` and its outputs (new keys only);
`catalog/registry.json` (WP79 text on seven assets), `catalog/out/`;
`docgen/gen_summary_report.py` (a block on the decision page), `report/`;
doc: the main tab (a new section "The hurdle band" with a chart, after
"Entry levels for the checked names", and the eighty-third change log) and
the database tab (a dated paragraph).

How to run: no change; the six checks, then `book_check.py` (section "How
to run"). No gap-model run.

### Entry levels for the checked names: the value per share at the 10% hurdle (WP78; 2026-12-19)

Result [I]: no model number moves and the call is unchanged. Each of the six
market checks now gives two entry levels for each name: the value per share
at the 10% hurdle, from the check's own value function. The buy level is the
value with no rent after our path (k = 0) on our P50: at or below it, a buyer
earns at least 10% a year even if the rent stops when our path ends. The
walk-away level is the value with the rent kept (k = 1; for the plant owners
our P50 held, k = 0.9; for Micron the fiscal 2030 EPS held): above it, a
buyer earns less than 10% a year even if the rent lasts for good. The levels
do not depend on the price, so they stay valid when the price moves. The
groups that they give are the same as the WP77 groups (a check).

The ten names [E] (price and date; buy level on our P50, with the level
weighted over the four worlds and the worst world's level where they differ,
and the move from the price; walk-away level and move):
- Price below the buy level: NRG ($97.08, 9 Dec) $156, +60%; $171, +76%.
  Talen ($378.56, 9 Dec) $438, +16%; $550, +45%. Siemens Energy (EUR 123.02,
  11 Dec) EUR 139, +13%; EUR 163, +33%. Vistra ($137.04, 9 Dec) $139, +2%;
  $158, +15%. Each level is the same in all four worlds.
- Price between the levels: Nvidia ($119.22, 15 Dec) $105, -12% (weighted
  $110, -8%; $95, -20% when money caps chips and power is slow); $130, +9%.
  Micron ($678.07, 7 Dec) $610, -10% (weighted $691, +2%; $505, -26% when
  money caps chips and power is slow); $1,544, +128% (an upper bound).
- Price above the walk-away level: GE Vernova (about $744, 16 Dec) $459,
  -38%; $650, -13%. Constellation ($243.23, 7 Dec) $160, -34%; $185, -24%.
  Broadcom ($391.05, 18 Dec) $231, -41% (weighted $234, -40%; $201, -49% when
  money caps chips and power is slow); $380, -3%. Vertiv (about $181, 16 Dec)
  $78, -57% (weighted $71, -60%; $57, -68% when power is slow); $116, -36%.

What it shows [I]:
- Two group calls sit near a line. Vistra is 2% below its buy level, and its
  price is ten days old: a 2% rise moves it to "clears only if the rent
  lasts". Broadcom is 3% above its walk-away level: a 3% fall moves it to the
  same group.
- The two names between their levels have a zone on our map, not one price:
  Nvidia $95-110 (from the worst world to the weighted level; $105 on our
  P50) and Micron $505-691 ($610 on our P50). Micron's weighted level is
  above its price only because one world (money ample, power arrives) is
  worth $957 a share; on our P50 it needs a 10% fall.
- GE Vernova, Constellation, Broadcom and Vertiv need falls of 34-57% to
  reach their buy levels. GE Vernova, Constellation and Vertiv need falls of
  13-36% only to reach their walk-away levels.
- The plant owners' levels rest on the companies' own cash-flow guides,
  which our map does not test; so do the moves of Vistra, Talen and NRG to
  their buy levels (2-60%). NRG's +60% mostly shows the higher return that
  the market asks of a retail power business, not more rent on our map.
- PJM's 22 December result moves the plant owners' buy levels by $7 a share
  or less. A clear at the $175 floor in place of the $325 cap takes Vistra
  from $139 to $138 (price $137.04), Talen from $438 to $431, NRG from $156
  to $155 and Constellation from $160 to $159. On the signal (k after the
  collar falls with the clearing price) the levels with the rent kept fall
  more: Vistra from $158 to $144 and Talen from $550 to $469. No clearing
  price from $175 to $325 moves a plant owner into another group.
- What to do: use the levels as limit prices on our map, not as targets.
  Nvidia: no position above $110; scale in from $110 (weighted) through
  $105 (our P50) to $95 (the worst world). Micron: start at $610, not at the
  weighted $691, because one world carries that level; full size at $505.
  Do not chase GE Vernova, Constellation or Vertiv. The stances of WP77 do
  not change. Conviction: medium on the order of the names, low on each
  level.

Method [E]:
- `nvda_check.py`, `avgo_check.py` and `vrt_check.py` (in
  `supply/power_street/`): the value per share at the hurdle on each path at
  k = 0 and k = 1 (`levels_at_hurdle.per_share`), their mean weighted over
  the worlds (Vertiv: over its two power cases, by world weight) and the
  worst world; `display.levels`. A check: the price is at or below a path's
  level exactly when the return on that path is at or above 10%.
- `ipp_check.py`: the value per share at the hurdle on each of the six paths
  (`levels_at_hurdle`), two checks (value is linear in k; price and return
  agree), a table in the `.md`; and the levels on each clearing price of the
  2029/30 reading rule (`level_k0`, `level_ours_p50`, `level_signal`;
  `display.companies.*.rule_level_k0` and `rule_level_signal`), with two
  checks.
- `turbine_check.py`: the value per share at 10% for each company and case
  at k = 0 and k = 1 (`levels_at_hurdle`; the check's central rate stays 9%).
- `supply/dram/street_check.py`: the value per share at 10% by case (no rent
  after fiscal 2030 and the fiscal 2030 EPS held) and by world, and the
  weighted mean (`fiscal_2029_2030.buyer_return_at_price.levels_at_hurdle`).
- `book_check.py`: reads the levels (raw and shown) for each name, sets the
  group by level, and the move from the price to each level, rounded once
  from the raw values (`move_pct`); five new checks (the groups by level
  equal the groups by return; the lowest level is in the worst-return world;
  the kept level is above the k = 0 level; the weighted level is inside the
  world range; the shown levels match the raw): 18 checks.
- No existing output value changed: each check gained new keys only (a
  flattened compare against the WP77 outputs: 0 changed, 0 removed).

Limits: one 10% hurdle for all names is a screen, not each company's cost of
capital. A level is only as good as its check's inputs, most of them from
search text, and the plant owners' levels rest on their own guides. Micron's
walk-away level is an upper bound. A stock can trade above its walk-away
level for years if the market asks less than 10% (Constellation's nuclear
contracts are the clear case). Six prices are more than seven days old; the
levels are not, but the moves are.

Files: `supply/power_street/{nvda,avgo,vrt,ipp,turbine,book}_check.py` and
their outputs (new keys only); `supply/dram/street_check.py` and its outputs
(new keys only); `catalog/registry.json` (WP78 text on seven assets),
`catalog/out/`; `docgen/gen_summary_report.py` (a block on the decision
page), `report/`; doc: the main tab (a new section "Entry levels for the
checked names" with a chart, after "One view across the checked names", and
the eighty-second change log) and the database tab (a dated paragraph).

How to run: no change; the six checks, then `book_check.py` (section "How
to run"). No gap-model run.

### One view across the checked names: the buyer's return at today's price (WP77; 2026-12-19)

Result [I]: no model number moves and the call is unchanged. The six market
checks (turbine makers, PJM plant owners, Nvidia, Broadcom, Vertiv, memory)
now give one common measure: the buyer's return a year at today's price on
our P50 map, that is, the discount rate at which the value on our path
equals the price. Each shows it with no rent after our path (k = 0) and with
the last path-year rent kept for good. A new script reads the six checks and
ranks the ten names against one 10% hurdle. At today's prices four of the
ten clear 10% with no rent after our path, on their other businesses and on
rent that is already locked; Nvidia and Micron clear it only if part of
their rent lasts; Broadcom, GE Vernova, Constellation and Vertiv miss it
even with the rent kept.

The ten names [E] (price and date; k = 0 / rent kept; over the four worlds
at k = 0, weighted and worst):
- Clear 10% with no rent after the path: NRG ($97.08, 9 Dec) 16.1% / 17.4%;
  Talen ($378.56, 9 Dec) 11.4% / 13.9%; Siemens Energy (EUR 123.02, 11 Dec)
  10.9% / 12.3%; Vistra ($137.04, 9 Dec) 10.2% / 11.4%. Each is the same in
  all four worlds.
- Clear 10% only if the rent lasts: Nvidia ($119.22, 15 Dec) 8.9% / 10.8%
  (weighted 9.3%; 8.1% when money caps chips and power is slow); Micron
  ($678.07, 7 Dec) 4.6% / 46.8% (weighted 10.1%; -3.9% when money caps chips
  and power is slow, 29.0% when money is ample and power arrives).
- Miss 10% even with the rent kept: GE Vernova (about $744, 16 Dec) 7.0% /
  9.1%; Constellation ($243.23, 7 Dec) 6.8% / 7.8%; Broadcom ($391.05,
  18 Dec) 6.6% / 9.8% (6.0% when money caps chips and power is slow); Vertiv
  (about $181, 16 Dec) 4.9% / 7.0% (weighted 4.6%; 3.9% when power is slow).
- For the plant owners "rent kept" is our P50 held (k = 0.9 of the capacity
  rent at the cap). The k that 10% needs: Nvidia 0.57, Micron 0.07,
  Broadcom 1.08, GE Vernova 1.50, Vertiv 2.75; below 0 for Siemens Energy,
  Vistra, Talen and NRG.

What it shows [I]:
- The world view sits on the chip side. At k = 0 the three chip names
  average 15.6% a year when money is ample and power arrives and 3.4% when
  money caps chips and power is slow. The seven power-side names average
  9.5-9.6% in every world: the rent model gives the turbine and capacity
  rent the same in all four worlds, and Vertiv moves 1.1 points.
- Pairs that hold in every world at k = 0 and with the rent kept, within a
  layer: Nvidia over Broadcom (2.1-3.3 points a year at k = 0; 2.1 on the
  companies' own views; it fails in the cross case with the rent kept:
  Broadcom on its own view 11.8% against Nvidia on our path 10.8%);
  Siemens Energy over GE Vernova (3.9 points in every world; 4.2 on their
  own margins; it holds in the cross case); and among the plant owners
  Vistra, Talen and NRG over Constellation, Talen and NRG over Vistra, and
  NRG over Talen. Conviction is low on each pair.
- Micron has the most torque to the world: a spread of 32.9 points at
  k = 0 across the worlds, so its weighted 10.1% (11.0% on the weighted
  value) rests on one world. The stance stays no position.
- What to do: no new outright long in the six names that miss 10% with no
  rent after our path (Nvidia and Micron need part of their rent to last;
  GE Vernova, Constellation, Broadcom and Vertiv miss 10% even with it
  kept). The four that clear do so on locked rent and other businesses:
  Siemens Energy only as a pair over GE Vernova, and the plant owners'
  variant (Vistra, Talen) waits on PJM's 22 December result. Refresh the six
  prices that are more than seven days old before acting on any row.

Method [E]:
- `supply/power_street/turbine_check.py`, new step 7: the buyer's return a
  year (function `irr_for`) for each company and case at k = 0 and k = 1,
  and k at a 10% rate (`HURDLE`, `K_HURDLE`; the check's central rate stays
  9%). GE Vernova 7.0% / 9.1% on our P50 (6.9% / 8.2% on its own margins);
  Siemens Energy 10.9% / 12.3% (11.1% / 13.0%). k at 10%: GE Vernova 1.50,
  Siemens Energy -0.64.
- `supply/dram/street_check.py`, new step 6: the buyer's return a year at
  the price 678.07 (bisection from -50% to 200%; also at 727.00 and 650.00)
  for each case with no rent after fiscal 2030 and with the fiscal 2030 EPS
  held (sold at 10x the EPS from fiscal 2031 at the end of fiscal 2030); by
  world through the rent model's memory case (base; the shortage to 2030 =
  makers; the turn in 4Q27 = bear), the weighted mean and the rate on the
  weighted value; k at 10% (base 0.07).
- `supply/power_street/book_check.py` (new): reads the six checks' outputs,
  `supply/rent/out/rent_balance.json` (the world weights; the links that
  are flat across the worlds) and `supply/power_street/inputs/book_inputs.json`
  (hand-kept: the hurdle and its basis, the ten names with their layer,
  side, check, rent link, next dated test and stance, and the dates of
  three prices). Groups: clears when k = 0 is at or above 10%; only if the
  rent lasts when k = 0 is below 10% and the kept case at or above it;
  misses when the kept case is below 10%. Pairs: A over B when A's return
  is higher in every world at k = 0 and with the rent kept, with the gap on
  the companies' own views and on the cross case (A on our path, B on its
  own view). The `display` block rounds once, half-up, from the raw values;
  a difference it shows is the difference of two shown values. 13 checks.

Limits: one hurdle for all names is a screen, not each company's cost of
capital (the plant owners carry debt, NRG is mostly retail power, and the
turbine check values the enterprise at a central 9%). The prices are from 7
to 18 December and six are more than seven days old. Each return rests on
its own check's inputs, most of them from search text. Micron's kept case
(the fiscal 2030 EPS held, about eight times its EPS at normal margins) is
an upper bound, not a case. The pairs leave out borrow cost, beta and factor
exposure.

Files: new `supply/power_street/book_check.py`,
`supply/power_street/inputs/book_inputs.json`,
`supply/power_street/out/book_check.json` (with a `display` block) and
`.md`; `supply/power_street/turbine_check.py` and its outputs;
`supply/dram/street_check.py` and its outputs (new keys only);
`catalog/registry.json` (new asset `book_check`: 52 assets),
`catalog/out/` (52 assets in 306 files; ledger 58 rows);
`docgen/gen_summary_report.py` (a block on the decision page), `report/`;
doc: the main tab (a new section "One view across the checked names" with a
chart, before "Where we differ from the Street", and the eighty-first change
log) and the database tab (a dated paragraph and the file count).

How to run: after the six checks (section "How to run"),
`python3 -I supply/power_street/book_check.py` from `ai-power-vs-chips/`
(under 1 second). No gap-model run.

### Rent display: each shown number rounded once from the model's value (WP76; 2026-12-19)

Result [I]: no model number moves and the call is unchanged. Some rent
numbers in the doc and the summary report were rounded twice: the rent
script stores most results at one decimal, and the doc scripts then rounded
the stored values again. A value just below a half was stored as a half and
then shown one step too high. For example, DRAM rent now is $386.488B: it
was stored as $386.5B and shown as $387B.

The fix [E]: `supply/rent/build_rent.py` now also writes
`supply/rent/out/rent_balance_raw.json`: the same structure as
`rent_balance.json`, with every rounded value at six decimals (the means
over the four worlds by weight are taken over the raw world values). Only
the three scripts that write the doc and the report read it:
`docgen/gen_rent_tab.py`, `docgen/gen_rent_chart.py` and
`docgen/gen_summary_report.py`. So each shown number is rounded once,
half-up, from the model's own value. `rent_balance.json` is byte for byte
the same as before, so the scripts that compute from it (the five market
checks, the chip chain, the audit, the catalog, the labor and memory
checks) get the same inputs and give the same results.

How it works: in `build_rent.py`, `q()` returns the rounded P10, P50 and P90
as a list that also keeps them at six decimals, and `_rf()` does the same
for each other rounded number; after the main output, `_raw()` writes the
same tree with the six-decimal values. `gen_rent_chart.py` writes the chart
data at six decimals (function `r6`, which stops if a value sits on a tie
for the chart's own rounding to 0 or 1 decimal) and now also writes the
data rows of the chart by world (`rent_worlds_rows.txt`), which were typed
by hand before. `gen_summary_report.py` takes Nvidia's 2028 rent by world
from the rent output, not from the chain output (which keeps the stored
copy).

Shown numbers that change [E] (before -> now):
- Rent tab (from `gen_rent_tab.py`): standard DRAM rent now 387 -> 386
  (bottom line, rent-now table, path table and text); NAND's share of
  memory rent now 27% -> 26%; existing PJM plant owners now (11-15) ->
  (10-15) and 2% -> 1% of the pool, and (11-15) -> (10-15) in 2027 and
  2028; data-center developers 14 -> 13 in 2028 and 27 -> 26 in 2030 (and
  "$26B" twice in the text); 2028 ranges: NAND (171-339) -> (170-339), HBM
  (50-123) -> (49-122), turbines (6.0-13) -> (6.0-12). The script's output
  also moved where the doc already had the right number from an earlier
  hand edit: inside the AI bill now 281 -> 280, TSMC in 2027 37 (28-45) ->
  36 (27-45), custom-chip growth 68% -> 67%, the power side in 2030 $74B ->
  $73B and the case counts 1,790 -> 1,789 and 985 -> 984.
- Main tab: Nvidia's 2028 rent across the worlds $116-173.5B -> $116-174B
  and TSMC's $33-50.5B -> $33-50B (position table); the Nvidia item in
  "Where we differ from the Street" $141-173.5B -> $141-174B; a new
  eightieth change log.
- Charts: the rent chart by link takes six-decimal values (it already had
  two hand-set values, 73.48 and 36.45); in the chart by world the
  high-to-low ratio in 2030 is x3.9 for optical modules (was x3.8) and x1.4
  for site labor (was x1.5), and the 2030 means over the worlds in the
  tooltips are 12.3 for turbines (was 12.2) and 4.9 for cooling gear (was
  5.0).
- Summary report: the same main-tab fixes; the TSMC path 31, 37, 39, 42 ->
  31, 36, 39, 42; DRAM rent now 387 -> 386; the developers' path 2.5, 7.3,
  14, 27 -> 2.5, 7.3, 13, 26 (10.6x -> 10.7x); the power side in 2030 73.5
  -> 73; turbine growth 2.4x -> 2.5x and transformer growth 1.3x -> 1.2x;
  inside the AI bill now 281 -> 280; memory 2029 P10 340 -> 339.

Files: `supply/rent/build_rent.py`, the new
`supply/rent/out/rent_balance_raw.json` (`rent_balance.json` unchanged),
`docgen/gen_rent_tab.py`, `docgen/gen_rent_chart.py`,
`docgen/gen_summary_report.py`, `report/`, `catalog/out/` (51 assets in 302
files; ledger 58 rows); doc: the rent tab (tables and text), its two charts,
the main tab (three numbers and the eightieth change log) and the database
tab (a dated paragraph and the file count).

How to run: the rent chain (section "How to run"); the rent script writes
both files. Then the doc scripts and the summary report. No gap-model run.

### Vertiv: what the share price pays for, against the rent model's cooling-gear link (WP75; 2026-12-19)

Result [I]: at about $181 (16 December 2026) Vertiv's price pays for Vertiv's
own long-range frame: sales of about $26.5B in 2030 (about 16% a year from
2026) at a 27% adjusted operating margin kept for good (k 1.00 at a 10% cost
of equity). On the rent model's link path (sales follow the US power build
half a year ahead: $19.2B in 2027 and $22.9B in 2030; the margin holds at
25.2% to 2028 and falls to 22% in 2030, when idle power slows new orders)
the shares are worth $78-116, and a buyer at today's price earns 4.9-7.0% a
year. The price needs 2.75 times the 2030 excess margin kept for good. With
Vertiv's margin frame on our sales the value is still $136 a share. On our
model the price leaves no margin of safety: no long. Not a short before
February 2027 either: our 2027 path ($19.2B) is above the frame's ($17.7B),
so the 2027 guide is more likely to beat the frame than to miss it. Our case
against the price is about 2029-2030. Conviction in the reading: low. The
call, its weights and its conviction do not change, and no model number
moves.

Method [E] (`supply/power_street/vrt_check.py`):
- Sales paths for 2027-2030 from the 2026 guide midpoint ($14.65B): the rent
  model's link path, $14.65B x (1 + a x (D - 1)), with D the US power build
  half a year on (WP74) and a the link's AI share (45% / 60% / 75%); the
  same-year path (the rule before WP74); the two power cases of the
  reconciliation's worlds (the two money worlds of each case share one power
  path); the link path on the global (non-China) chip build; and Vertiv's
  frame as a rate (21% a year from 2026) and as an end point (its 2030 level
  from 2025, about $26.5B, in equal steps).
- Margin on the rent model's paths: the normal 12% + (25.2% - 12%) x the
  cooling link's reported multiplier (1.0 in 2027-2028, 0.87 in 2029, 0.76
  in 2030). In the worlds the multiplier moves with the world's link rent per
  unit of volume: where power is slow the link stays tight and the multiplier
  is 1.56x the base's by 2030. Frame paths: 24.0% (the 2026 guide midpoint)
  to 27% in 2030 in a straight line.
- Owner cash flow = sales x margin x (1 - 20% tax) x 0.85 cash conversion
  (grid 0.75-0.95; in Q3 2026 adjusted free cash flow of $652M was 0.75 of
  about $0.87B of after-tax adjusted operating profit). After 2030 sales
  growth fades over five years to g = 2%, then a perpetuity with the normal
  margin + k x the 2030 excess margin. Plus net cash ($0.78B at 30
  September 2026) and the cash of Q4 2026 ($0.76B, E). Mid-year discounting.

The return at today's price, by path [E] (sales in $B, adjusted operating
margin in brackets):

| Path | 2027 | 2030 | Return, k = 0 | Return, k = 1 | k at 10% | Value a share, k = 0 / 1 |
|---|---|---|---|---|---|---|
| The link path, AI share 45% | 18.1 (25.2%) | 20.8 (22.0%) | 4.6% | 6.5% | 3.25 | $72 / $105 |
| The link path (P50, AI share 60%) | 19.2 (25.2%) | 22.9 (22.0%) | 4.9% | 7.0% | 2.75 | $78 / $116 |
| The link path, AI share 75% | 20.4 (25.2%) | 24.9 (22.0%) | 5.2% | 7.5% | 2.34 | $85 / $126 |
| The same-year path (before WP74) | 23.3 (25.2%) | 30.7 (22.0%) | 6.1% | 8.7% | 1.55 | $103 / $153 |
| World: power is slow | 14.1 (25.4%) | 15.5 (27.7%) | 3.9% | 6.1% | 3.15 | $57 / $97 |
| World: power arrives | 19.5 (25.3%) | 23.3 (22.1%) | 5.0% | 7.0% | 2.70 | $79 / $117 |
| The link path on the global chip build | 16.7 (25.2%) | 19.8 (22.0%) | 4.6% | 6.5% | 3.28 | $70 / $104 |
| The link path's sales at Vertiv's margin frame | 19.2 (24.8%) | 22.9 (27.0%) | 5.0% | 8.0% | 1.80 | $81 / $136 |
| Vertiv's frame, end point | 17.0 (24.8%) | 26.5 (27.0%) | 6.1% | 10.0% | 1.00 | $100 / $181 |
| Vertiv's frame, rate (21% a year) | 17.7 (24.8%) | 31.4 (27.0%) | 7.3% | 11.9% | 0.55 | $123 / $228 |

- Weighted over the worlds (power arrives 65%, power is slow 35%): 4.6%
  (k = 0) and 6.7% (k = 1).
- The parts of the $70B price on the link path at 10%: the normal business
  $25B (35%); the excess margin of 2027-2030 $6B (8%); the excess margin
  after 2030 that the price pays for $40B (57%).
- Bridge at k = 1, a share: the link path $116; with Vertiv's margin frame
  on the same sales $136; with the frame's end-point sales $181, which is
  the price. Sales after 2028 make up about two thirds of the gap ($45 of
  $65) and the margin about one third ($21).
- The growth the price needs at k = 1: 15.9% a year from 2026 at Vertiv's
  margin frame (2030 sales $26.4B), or 19.9% at the rent model's margin path
  ($30.3B). At a 9% or 11% cost of equity: 12.9% or 18.7% at the frame
  margin. The link path grows 11.8% a year to 2030, most of it in 2027.
- EPS and P/E at $181: 25.3x the FY2026 guide's adjusted EPS ($7.15); 18.1x
  our 2027 EPS on the link path ($10.00) and 16.3x in 2028 ($11.11); 20.0x
  the frame's 2027 EPS ($9.05). Our 2027 EPS is above the frame's; our
  2029-2030 EPS falls ($10.73 and $10.39) while the frame's rises ($14.05
  and $17.49 on the rate path).
- Grid (243 points: cost of equity 9-11%, growth 1-3%, normal margin 9-15%,
  cash conversion 0.75-0.95, price +/-15%): k from 0.69 to 7.03 (median
  2.71); k is 1 or less in 1% of the points. Returns: 2.7-7.7% at k = 0 and
  4.8-9.6% at k = 1, below 10% in every point.

Reading rule [E]: calendar-2027 sales = the Q4 2026 guide midpoint ($4.41B)
x (q + q^2 + q^3 + q^4). A 2027 sales guide (February 2027) of about $19.2B
tracks the link path (3.5% a quarter; $18.1-20.4B over the AI-share range);
about $17.7B is the Q4 run rate held flat, which is also the frame's 21%;
$23.3B or more points to the same-year path (11.4% a quarter), which WP74
replaced. A guide at or above $19.2B fits our 2027 and says little about
2029-2030: the test of our case against the price is the order trend in
2028 and the US power build for 2029-2030.

What else bears on it [F, secondary]:
- The price fell about 52% from a 12-month high close of about $376 (May
  2026) and about 43% over six months; it rose 7.7% on 16 December
  (Trefis).
- The Street's average target is $308.68 from 25 analysts (21 Buy, 3 Hold,
  1 Sell; Benzinga, about 2 December). No citable 2027 EPS consensus after
  the Q3 raise is in hand.
- Q3 2026: sales +61% (organic +55%); organic orders more than doubled;
  adjusted operating margin 25.2%; the FY2026 sales guide raised by $650M;
  the adjusted EPS guide $7.10-7.20. For 2027 Vertiv said "continued
  significant above-market organic sales growth and further margin
  expansion".
- Net cash about $0.78B and liquidity $6.2B at 30 September 2026.

Limits: the link volume follows the US power build only. It holds content
per GW flat and Vertiv's sales outside AI data centers flat, and it gives
sales outside the US no path of their own (on the global chip build the
path is lower: $19.8B in 2030). The margin path is the rent model's P50.
The price is an estimate from a reported move; the share count (388
million) is our estimate; the fade after 2030 is ours.

Files: `supply/power_street/inputs/vrt_street.json` (hand-kept: valuation
settings, company facts, the Q3 2026 results, the FY2026 and Q4 2026
guides, the 2027 outlook in words, the long-range frame, the Street's
average target, the reading-rule basis, 7 signals and 10 sources, each with
its label), `supply/power_street/vrt_check.py` (22 checks; "checks failed
0"), the outputs `supply/power_street/out/vrt_check.json` (with a `display`
block rounded once from the raw values) and `.md`; `catalog/registry.json`
(new asset `vrt_street_check`: 51 assets), `catalog/out/` (51 assets in 301
files; ledger 58 rows), `docgen/gen_rent_tab.py` (the market-check note),
`docgen/gen_db_tab.py` (the model map now names the market checks of
WP68-WP75), `docgen/gen_summary_report.py` (the Vertiv block, the position
row and the dated events), `report/`.

A fix from WP74: the main tab's position table still gave the contractor
rent by world from before WP74. It now gives $12.5B when power is slow and
$8.6B when it arrives, in 2030 (the rent model's output; was $17.4B and
$12.3B). The summary report already had the WP74 numbers.

How to run: the rent chain (section "How to run"), then
`python3 -I supply/power_street/vrt_check.py` from `ai-power-vs-chips/`
(under 1 second; it reads the rent inputs and output and the gap results, so
run it after the rent script). No gap-model run.

Sources: https://investors.vertiv.com/news/news-details/2026/Vertiv-Reports-Strong-Third-Quarter-2026-with-Net-Sales-Growth-of-61-Organic-Orders-Growth-over-100-and-Diluted-EPS-Growth-of-91-Adjusted-Diluted-EPS-Growth-of-78-Raises-Full-Year-2026-Guidance-Across-All-Key-Metrics/ [F, secondary] ;
https://www.sec.gov/Archives/edgar/data/0001674101/000162828026067707/q32026exhibit991vrt10282026.htm [F, secondary] ;
https://www.benzinga.com/node/62664061 [F, secondary] ;
https://cryptobriefing.com/vertiv-20-22-revenue-growth-2030/ [F, secondary] ;
https://quartr.com/events/vertiv-holdings-co-vrt-q3-2026_ozNH5KWH [F, secondary] ;
https://www.earningswhispers.com/article/VRT/2610281445 [F, secondary] ;
https://www.trefis.com/stock/vrt/articles/635902/what-is-behind-the-move-in-vertiv-stock-2/2026-12-17 [F, secondary] ;
https://www.fool.com/investing/2026/10/28/why-vertiv-stock-soared-today/ [F, secondary] ;
https://jp.benzinga.com/quote/VRT/price-targets [F, secondary] ;
https://fourweekmba.com/ai-vertiv-lifts-2026-sales-guide-by-650m-as-its-orders-double/ [F, secondary] .

### Rent model: the cooling-gear and contractor links lead the power build (WP74; 2026-12-19)

Result [E]: the cooling-gear link and the contractor link now count their
volume half a year ahead of the US power build. The power side earns $54B
in 2027, $65B in 2028 and $73B in 2030 (was $59B, $74B and $79B). The pool
is $1,175B, $1,176B and $1,084B (was $1,181B, $1,186B and $1,090B). The
call, its weights and its conviction do not change: the money model, the
gap model and the call do not read the rent model.

The fix [F, secondary] / [E]: the two links used the US power build of the
same year as their volume driver (`power_us`: 1.0 in 2026, 1.98 in 2027,
2.56 in 2028, 2.70 in 2029, 2.82 in 2030). But makers ship cooling and
electrical gear before the power comes on, and contractors earn their
revenue as they build. We found the error while we scoped a check of
Vertiv:
- Counted in the same year, the cooling link put Vertiv's 2027 sales at
  1.59x its 2026 average (P50 AI share 60%), about $23.3B on the $14.65B
  midpoint of its 2026 guide.
- Vertiv's Q4 2026 guide ($4.31-4.51B; midpoint $4.41B) x4 is about 1.2x
  the 2026 average [F, secondary]. To reach $23.3B, sales must grow about
  11% each quarter through 2027, against 2% from Q3 to Q4 2026 [E].
- With a lead of half a year, 2027 is 1.31x ($19.2B), about 3.5% a quarter
  [E]. That is still above the Q4 run rate held flat ($17.7B) and above
  20-22% growth on 2026 ($17.6-17.9B), the rate of Vertiv's long-range
  frame of May 2026 [F, secondary].

The rule [E] (`supply/rent/build_rent.py`, function `drv_at`): for a link
with `lead_years` f, the volume driver in year y is
((1 - f) x P(y) + f x P(y+1)) / ((1 - f) x P(2026) + f x P(2027)), with P
the power build; P(2031) = P(2030)^2 / P(2029). The four worlds use their
own power path over the base 2026 value. f = 0.5 (range 0.25-1.0) on
`cooling_electrical` and `labor_contractors` in
`supply/rent/inputs/rent_inputs.json`. No other link uses the power build,
so no other link moves.

Rent by link, P50, $B (was -> now):

| Line | 2026 (now) | 2027 | 2028 | 2030 |
| --- | --- | --- | --- | --- |
| Cooling and electrical gear | 4.6 -> 4.6 | 6.7 -> 5.5 | 8.0 -> 6.1 | 6.4 -> 4.8 |
| Site labor and contractors | 10.3 -> 10.3 | 18.7 -> 14.7 | 23.3 -> 16.6 | 12.0 -> 8.5 |
| Power side (group) | 40.7 -> 40.7 | 58.9 -> 53.6 | 74.4 -> 65.4 | 79.3 -> 73.5 |
| Pool | 864.5 -> 864.5 | 1,180.6 -> 1,175.3 | 1,185.5 -> 1,176.4 | 1,089.6 -> 1,084.1 |
| Inside the AI bill | 280.5 -> 280.5 | 415.2 -> 411.0 | 418.9 -> 411.6 | 412.7 -> 408.0 |
| Reconciled over the four worlds | 864.5 -> 864.5 | 1,182.1 -> 1,177.2 | 1,242.4 -> 1,234.3 | 1,191.5 -> 1,185.3 |

What it means [I]:
- The power side is a smaller part of the pool: 5.6% in 2028 and 6.9% in
  2030 (was 6.3% and 7.3%). The chip side earns 94-96% of the 2028 pool in
  each world (was 94-95%).
- The lead lowers every later year, not only 2027: rent now (2026) already
  pays for gear shipped for the 2027 power build, so the growth from 2026
  is smaller. The cooling volume is 1.44x the 2026 level in 2030 (was
  1.93x); the contractor volume is 1.79x (was 2.54x).
- In the worlds, slow power cuts the 2028 power side to $55B, against $66B
  when power arrives (was $61B and $76B). The 2030 pool runs from $625B to
  $2,750B (was $632B to $2,756B).
- The labor check still agrees: our wage-premium rent for site labor is $9B
  in 2027 and $10B in 2028 at P50 (was $11B and $14B), inside
  SemiAnalysis's $6-11B and $9-16B (`supply/labor/out/labor_outside_check.md`).
- The chip links, rent now, memory and the Nvidia, Broadcom, turbine and
  plant-owner checks do not change (none of them reads these two links).

Limits: one lead for all makers and contractors; the lead is ours (E), from
the gap between the same-year path and Vertiv's Q4 guide; Vertiv is the only
measured cooling maker, so the check rests on one company's guide.

Files: `supply/rent/build_rent.py` (`drv_at`, the docstring and the
`lead_years` field in the output), `supply/rent/inputs/rent_inputs.json`
(`lead_years` and its range on the two links, the forward bases and the
labor part basis), `supply/rent/out/rent_balance.json`,
`supply/labor/out/labor_outside_check.json` and `.md`,
`docgen/gen_rent_tab.py` (the two link notes and the method line),
`docgen/gen_summary_report.py` (new helper `bne`, so the power side in 2030
shows 73.5 and is not rounded twice), `report/`, `catalog/out/` (50 assets
in 297 files; ledger 58 rows).

How to run: the rent chain (section "How to run"; about 15 seconds). No
gap-model run.

Sources: https://investors.vertiv.com/news/news-details/2026/Vertiv-Reports-Strong-Third-Quarter-2026-with-Net-Sales-Growth-of-61-Organic-Orders-Growth-over-100-and-Diluted-EPS-Growth-of-91-Adjusted-Diluted-EPS-Growth-of-78-Raises-Full-Year-2026-Guidance-Across-All-Key-Metrics/ [F, secondary] ;
https://www.benzinga.com/node/62664061 [F, secondary] ;
https://cryptobriefing.com/vertiv-20-22-revenue-growth-2030/ [F, secondary] .

### Broadcom: what the share price pays for, and the rent model's custom-chip margin (WP73; 2026-12-19)

Result [I]: at $391.05 (close of 18 December 2026) a buyer of Broadcom earns
about 6.6% a year if our P50 money path holds and the AI margin goes back to
normal after 2030, and 9.8% if the 2030 AI rent is kept for good. Both are
below our 10% cost of equity. The price pays for our path with about all of
the 2030 AI rent kept for good (k 1.08 at 10%), or for Broadcom's own outlook
(fiscal 2027 AI revenue $125B; about $230B in fiscal 2028) with about half of
it (k 0.52). Our calendar-2027 EPS ($20.38) is only 3-5% below the Street's
FY2027 EPS put on a calendar basis, so we differ from the Street on 2028 and
after, not on 2027. On our model the price leaves no margin of safety: no new
long. Of the two chip makers, Nvidia (8.9-10.8% at $119.22, WP71) is the
better buy on our path. Conviction in the reading: low to medium. The call,
its weights and its conviction do not change; the rent model does (below).

The fix [E]: the check found that the rent model's custom-chip margin was
too low. The rent model took Broadcom's AI operating margin at 40-54% (P50
47%). In Q4 FY2026 Broadcom's semiconductor segment earned a 61% operating
margin on $26.5B of revenue, and $22.3B of that revenue was AI [F, secondary].
If the other $4.2B of chip revenue earns 50-80%, the AI margin is 57-63%. At
47%, the other chips would need a margin of about 135%, which is not
possible. The consolidated figures agree: a gross margin of 73%, software at
a 94% gross and 83% operating margin, and $23.6B of non-GAAP operating
income give a chip-segment operating margin of about 61% and a gross margin
of about 66%. The rent model now uses 58-62% (P50 60%), in
`supply/rent/inputs/rent_inputs.json` (the part "Broadcom AI semiconductors"
of `custom_asic`, with the derivation in its basis). The normal margin stays at 20-30% (P50
25%). With the fix our calendar-2027 EPS is 3-5% below the Street's; at 47%
it was 8-10% below.

Rent by link, P50, $B (was -> now):

| Line | 2026 (now) | 2027 | 2028 | 2030 |
| --- | --- | --- | --- | --- |
| Custom chips (Broadcom) | 19.7 -> 31.2 | 32.9 -> 52.3 | 41.7 -> 67.0 | 59.6 -> 97.6 |
| Foundry and custom (group) | 50.4 -> 62.1 | 69.2 -> 88.7 | 81.5 -> 106.7 | 103.5 -> 140.8 |
| Pool | 852.9 -> 864.5 | 1,161.2 -> 1,180.6 | 1,160.7 -> 1,185.5 | 1,052.6 -> 1,089.6 |
| Inside the AI bill | 268.8 -> 280.5 | 395.8 -> 415.2 | 394.0 -> 418.9 | 375.4 -> 412.7 |
| Reconciled over the four worlds | 852.9 -> 864.5 | 1,162.4 -> 1,182.1 | 1,216.4 -> 1,242.4 | 1,154.9 -> 1,191.5 |

What it means [I]:
- Custom chips now earn as much rent as TSMC: $31B a year now (P10-P90
  $26-36B). Their rent passes Nvidia's in 2030 in the inside view ($98B
  against $92B). In the four worlds the 2028
  custom-chip rent runs from $55B to $96B (was $34-60B).
- Memory's share of the pool falls from 73% in 2026 to 70% in 2030 (was 74%
  and 73%). The share of custom chips, the foundry and the power side rises
  from 12% to 20% (was 11% and 18%).
- The chip side earns 94-95% of the 2028 pool in each world (was 93-95%).
  By 2030 foundry and custom earn more than Nvidia in all four worlds; where
  money caps chips and power is slow, the two are about level ($82B and
  $81B).
- The cases keep their order. 2028: memory shortage to 2030 $1,553.8B,
  memory turns in 4Q27 $987.8B, Nvidia keeps pricing $1,204.8B, TSMC
  reprices twice $1,192.5B, power orders stop $1,175.4B. 2030: memory
  shortage $2,534.3B (was $2,497.3B).
- The money model, the gap model and the call do not read the rent model,
  so they do not change. The Nvidia, memory, turbine and plant-owner checks
  keep their numbers (the Nvidia check reads only the merchant-GPU link).

Method [E] (`supply/power_street/avgo_check.py`):
- AI revenue paths for 2027-2030: our money path (the custom-chip spend of
  the buyers Broadcom serves, from the money model's vendor lens, x the XPU
  share 0.59, plus networking at the Q4 FY2026 ratio; P10 / P50 / P90:
  $118 / 137 / 158B in 2027); the rent model's link path (Broadcom keeps its
  2026 share of all custom spend: $151B); the four worlds of the
  reconciliation; Broadcom's outlook for 2027-2028, then all buyers' custom
  spend ($137B in 2027, $245B in calendar 2028).
- AI operating margin = the normal 25% + the rent model's excess margin: 60%
  in 2027 to 59% in 2030 on our path (48% in 2030 where money caps chips and
  power is slow; 79% where money is ample and power arrives). Other chips
  ($16.9B a year) earn the margin that, with the AI margin, gives the
  reported 61% segment margin (66%); software ($35.6B, +5% a year to 2030)
  earns 83%.
- Owner cash flow = operating income x (1 - 17% tax) x 0.80 cash
  conversion (grid 0.72-0.88). After 2030, AI growth fades over five years
  from the path's 2030 growth (about 19%) to g = 2%, then a perpetuity with
  the normal margin + k x the 2030 excess margin. Less net debt ($28.6B),
  plus the cash from 2 November to 31 December 2026 less the December
  dividend ($7.7B). Mid-year discounting.

The return at today's price, by path [E] (AI revenue in $B, AI operating
margin in brackets):

| Path | 2027 | 2030 | Return, k = 0 | Return, k = 1 | k at 10% |
|---|---|---|---|---|---|
| Our money path at P10 | 118 (60%) | 211 (59%) | 6.0% | 8.6% | 1.59 |
| Our money path (P50) | 137 (60%) | 262 (59%) | 6.6% | 9.8% | 1.08 |
| Our money path at P90 | 158 (60%) | 320 (59%) | 7.3% | 11.1% | 0.69 |
| The rent model's link path | 151 (60%) | 284 (59%) | 6.9% | 10.3% | 0.91 |
| World: money caps chips, power is slow | 134 (60%) | 230 (48%) | 6.0% | 7.8% | 2.40 |
| World: money caps chips, power arrives | 134 (60%) | 258 (59%) | 6.5% | 9.6% | 1.14 |
| World: money is ample, power is slow | 144 (60%) | 271 (59%) | 6.5% | 9.5% | 1.18 |
| World: money is ample, power arrives | 144 (60%) | 314 (79%) | 7.3% | 12.6% | 0.47 |
| Broadcom's outlook, then all buyers' custom spend | 137 (60%) | 358 (59%) | 7.8% | 11.8% | 0.52 |

- Weighted over the four worlds: 6.6% (k = 0) and 10.1% (k = 1).
- The parts of the $1,928B price on our money path at 10%: the normal
  business $989B (51%); the AI rent of 2027-2030 $148B (8%); the AI rent
  after 2030 that the price pays for $791B (41%). The price needs a steady
  AI operating margin of 62% after 2030, against 59% in 2030 on our path.
- With no fade (one perpetuity at g from 2031, the Nvidia check's form): k
  1.70 and 5.9-8.4% on our path.
- EPS and P/E at $391.05: 19.2x our calendar-2027 EPS ($20.38; P10 $18.48,
  P90 $22.51); 19.6-20.1x the Street's FY2027 EPS ($19.48-19.96); 13.0x
  Broadcom's fiscal 2028 view of EPS above $30; 15.7x our calendar-2028 EPS
  ($24.87), 12.4x on the outlook path ($31.45).
- Grid (243 points: cost of equity 9-11%, growth 1-3%, normal margin
  20-30%, cash conversion 0.72-0.88, price +/-10%): k from -0.04 to 2.65
  (median 1.07); k is 0 or more in nearly all points and 1 or more in 53%.
  Returns: 4.4-9.2% at k = 0 and 7.2-12.7% at k = 1. Normal margin 20% /
  30%: k 1.25 / 0.90.

Reading rules [E]: calendar-2027 AI revenue = Q1 FY2027 AI revenue ($26B
guide) x (1/3 + q + q^2 + q^3 + 2/3 x q^4), with q a steady growth a
quarter. A Q2 FY2027 AI revenue guide (early March 2027) of about $29.3B
tracks our money path and Broadcom's outlook (they agree in 2027); about
$27.5B points to our P10 and about $31.2B to our P90. For 2028 the test is
Broadcom's next fiscal 2028 AI view: our path means about $166B (P10 $134B,
P90 $203B), against $230B in September. The vendor lens puts the $230B at
80% of the served buyers' custom-chip spend, above the plausible 45-70% in
78.5% of draws.

What else bears on it [F, secondary]:
- Vendor financing: banks and Blackstone committed $63B to a vehicle that
  buys Broadcom XPUs and networking and leases them to Anthropic from 2027.
  Broadcom gives residual-value support equal to the first lien, reported at
  about $43.5B. It is not in the value: a tail cost of up to about 2% of the
  market value, in the money-caps-chips worlds. It also says that a large
  buyer needs vendor credit to buy.
- Google: a November report said Google cut its planned 2027 TPU orders;
  Citi said in December that Google asks for more, and put Broadcom's sales
  to Google at $34.4B in FY2027 and $43.6B in FY2028.
- The Street after the results: FY2027 EPS $19.96 (Citi) and $19.48
  (Bernstein); targets $515 (Citi), $475 (Bernstein, cut from $575) and $420
  (Melius, about 12x its FY2029 EPS of $34.25). The Street raised its
  estimates and cut its multiples.
- Capital return: FY2026 free cash flow $45.3B; the dividend up 11% to
  $0.72 a quarter; a new $20B buyback through 2027. Net debt about $28.6B.

Limits: AI revenue is calendar-year and Broadcom's fiscal year ends in early
November (one factor puts the Street's FY2027 EPS on a calendar basis); the
rent model's margin path is P50 only; a shift to rack systems with more
pass-through memory would lower the AI margin; the fade after 2030 is ours;
the residual-value support is not in the value; the price, the guide and
the Street's numbers come from search snippets.

Files: `supply/power_street/inputs/avgo_street.json` (hand-kept: valuation
settings, company facts, Q4 FY2026 results by segment, the Q1 FY2027 guide,
the fiscal 2027 and 2028 AI views, capital return, the Street, the vehicle,
the reading-rule settings, 7 signals and 25 sources, each with its label),
`supply/power_street/avgo_check.py` (21 checks; "checks failed 0"), the
outputs `supply/power_street/out/avgo_check.json` (with a `display` block
rounded once from the raw values) and `.md`;
`supply/rent/inputs/rent_inputs.json` (the custom-chip margin now and its
basis), `supply/rent/out/rent_balance.json`, `docgen/gen_rent_tab.py` (the
custom-chip basis, the market-check note, the "Rising with volume" bullet
and an early-March signpost), `docgen/gen_summary_report.py` (the Broadcom
block, the position row and the dated events), `report/`,
`catalog/registry.json` (new asset `avgo_street_check`: 50 assets),
`catalog/out/` (50 assets in 297 files; ledger 58 rows). The chain and the
labor outside check read the rent output; they do not change.

How to run: the rent chain (section "How to run"), then
`python3 -I supply/power_street/avgo_check.py` from `ai-power-vs-chips/`
(about 1 second; it reads the money output and the rent inputs and output,
so run it after the rent script). No gap-model run.

Sources: https://investors.broadcom.com/news-releases/news-release-details/broadcom-inc-announces-fourth-quarter-and-fiscal-year-2026 [F, secondary] ;
https://www.sec.gov/Archives/edgar/data/0001730168/000173016826000089/avgo-11012026x8kxex99.htm [F, secondary] ;
https://futurumgroup.com/insights/broadcom-raises-fy-2027-ai-guidance-to-125-billion-as-xpus-take-share/ [F, secondary] ;
https://dataconomy.com/2026/12/08/broadcom-targets-230-billion-in-ai-chip-revenue-by-2028/ [F, secondary] ;
https://aistockwire.com/blog/broadcom-avgo-q4-fy2026-earnings-ai-target-125-billion-december-2026 [F, secondary] ;
https://www.benzinga.com/markets/tech/26/10/62608696/broadcom-anthropic-63-billion-financing-banks-blackstone-ai-chips [F, secondary] ;
https://www.investtimes.com/article/broadcom-63-billion-anthropic-chip-financing-vendor-credit-risk [F, secondary] ;
https://www.benzinga.com/content/64020567/broadcom-q4-2026-earnings-call-transcript [F, secondary] ;
https://guptadeepak.com/earnings/broadcom-q4-fy2026/ [F, secondary] ;
https://www.gurufocus.com/news/9249090 [F, secondary] .
The other sources (the price history, the Street notes and the segment
pages) are listed in `avgo_street.json`.

### Rent model: forward volume counted against the run rate (WP72; 2026-12-19)

Result [E]: the rent model counted part of the 2026 ramp twice for seven
parts by company. With the fix, forward rent is $28B lower in 2027 and $32B
lower in 2030: the pool is $1,161B in 2027 (P10-P90 $1,055-1,278B) and
$1,053B in 2030 ($645-1,540B), was $1,189B and $1,085B. Memory does not
change, so its share of the pool goes up (77% in 2027 and 73% in 2030; was
75% and 71%). The rent model feeds no model of the call, so the call, its
weights and its conviction do not change. The Nvidia check (WP71) keeps every
number that the doc and the report show; it drops the rent model's own
revenue path, because that path now equals our money path.

The fault: "rent now" is the latest quarter x 4 (the run rate) x the margin
above normal. For the years after 2026 the script multiplies rent now by a
volume index. On four drivers (global chips, US power, Nvidia revenue and
custom-chip spend) that index is the growth from the calendar-2026 average.
Revenue grew in each quarter of 2026, so the last run rate is above the 2026
average, and the growth from the average to 2027 went on a base that already
held part of it. Nvidia: the run rate is $430.4B (Q3 FY2027 x 4), the money
model's funded 2026 revenue is $386.6B and the 2027 driver is 1.49. The old
path gave $641B of 2027 revenue, 11% above our money path ($576B), which puts
the same driver on the 2026 average. Broadcom: the custom-chip volume index
(2.15 in 2027) on the Q4 FY2026 run rate ($89.2B) gave about $192B of 2027 AI
revenue, against Broadcom's fiscal 2027 AI outlook of $125B (raised on
9 December 2026) [F, secondary]. We found the fault when we scoped a Broadcom
check.

The fix [E] (`supply/rent/build_rent.py`, section 2):
- Each of the seven parts has a fixed factor in
  `supply/rent/inputs/rent_inputs.json`: `run_rate_over_2026` (the run rate
  over the 2026 average), with `run_rate_over_2026_range` and
  `run_rate_basis` (the numbers and their labels).
- Before the volume index goes on, the script restates the link's rent now to
  the 2026 average (each such part's rent / its factor). So 2027 = the 2026
  average x the driver, as in the money model.
- Rent now (2026) does not change. The factor is fixed, not drawn, so the
  other draws stay the same and the range is for reading. A part with no
  factor does not change: memory (it comes from the counted balances), the
  links on an order book or a status path, and the other parts of a link.
- New output per link in `supply/rent/out/rent_balance.json`:
  `rent_now_on_2026_average_b`.

The factors:

| Part (link) | Run rate | 2026 average | Factor (range) | Label |
| --- | --- | --- | --- | --- |
| Nvidia data center (merchant GPU) | $430.4B (Q3 FY2027 x 4) | $386.6B (money model, funded: $370B booked / 0.957) | 1.113 (1.09-1.163) | E; 1.163 on the booked base |
| Broadcom AI (custom chips) | $89.2B (Q4 FY2026 x 4) | about $70B (fiscal 2026 about $58B, moved to the calendar year) | 1.274 (1.24-1.31) | Fs and E |
| TSMC (foundry) | Q3 2026 x 4 | 2026 revenue | 1.07 (1.03-1.12) | E; no TSMC data used |
| Innolight (optics) | RMB 111.2B (Q3 2026 RMB 27.8B x 4) | about RMB 99B (H1 RMB 41.8B, Q3, Q4 RMB 26-33B) | 1.13 (1.10-1.17) | F2, Fs and E |
| Eoptolink (optics) | Q3 2026 x 4 | near the run rate (Q3 revenue fell 13% q/q) | 0.99 (0.95-1.04) | F2 and E |
| Vertiv (cooling and electrical) | $17.25B (Q3 2026 $4.313B x 4) | $14.65B (midpoint of the raised 2026 guide, $14.45-14.85B) | 1.178 (1.162-1.194) | F2 |
| EMCOR (contractors) | Q3 2026 x 4 | the 2026 year | 1.08 (1.03-1.13) | E |

Rent by link, P50, $B (was -> now):

| Link | 2027 | 2028 | 2030 |
| --- | --- | --- | --- |
| Merchant GPU (Nvidia) | 152.5 -> 137.0 | 135.0 -> 121.3 | 102.5 -> 92.1 |
| Custom chips | 41.9 -> 32.9 | 53.1 -> 41.7 | 76.0 -> 59.6 |
| TSMC | 39.0 -> 36.5 | 42.0 -> 39.2 | 44.7 -> 41.8 |
| Optics | 6.4 -> 6.0 | 5.0 -> 4.7 | 2.8 -> 2.7 |
| Cooling and electrical | 7.2 -> 6.7 | 8.7 -> 8.0 | 6.9 -> 6.4 |
| Contractors | 18.7 -> 18.7 | 23.4 -> 23.3 | 12.1 -> 12.0 |
| Pool | 1,189.3 -> 1,161.2 | 1,189.9 -> 1,160.7 | 1,084.5 -> 1,052.6 |
| Inside the AI bill | 422.0 -> 395.8 | 421.4 -> 394.0 | 405.2 -> 375.4 |
| Reconciled over the four worlds | 1,190.7 -> 1,162.4 | 1,246.7 -> 1,216.4 | 1,185.9 -> 1,154.9 |

What it means [I]:
- The order of who earns the rent does not change: memory first, then
  Nvidia. Nvidia's rent peaks in 2027 ($137.0B) and falls when money binds
  ($92.1B in 2030).
- The part that still rises (TSMC, the custom-chip partners and the power
  side) is smaller: foundry and custom $69.2B in 2027 and $103.5B in 2030
  (was $80.7B and $122.9B). Its share of the pool goes from 11% in 2026 to
  18% in 2030 (was 19%).
- The cases keep their order. Power orders stop in 2028: $1,150.6B in 2028
  (was $1,179.7B). Nvidia keeps pricing: $1,179.9B in 2028 (was $1,211.3B).
  Memory shortage to 2030: $2,497.3B in 2030 (was $2,529.7B).

Effect on the Nvidia check (WP71) [E]:
- The rent model's Nvidia revenue path now equals the money path ($576B
  against $576B in 2027, $599B against $601B in 2028; a new check holds it
  within 1.5%). The check drops that path: 8 paths (was 9). The doc's WP71
  table loses its row, and the P/E line shows Nvidia's outlook ($14.96, 8.0x)
  in its place.
- The returns (8.9% and 10.8% on the money path), k (0.57), our 2027 EPS
  ($12.91) and the reading rule do not change. The rent model's Nvidia path in
  the check's summary is now $137.0B in 2027 and $92.1B in 2030. In the
  check's display block the 2029 rent on the money path rounds to $105B (was
  $106B); neither the doc nor the report uses it.

The doc: the rent tab (tables, text, both charts and a correction note),
the main tab (position rows, the scarce-tokens item, the Nvidia section and
the seventy-sixth change log) and the database tab (the nvda_street_check row
and a dated note).

Files: `supply/rent/build_rent.py`, `supply/rent/inputs/rent_inputs.json`,
`supply/rent/out/rent_balance.json`, `supply/power_street/nvda_check.py` and
`out/nvda_check.json` and `.md`, `docgen/gen_rent_tab.py`,
`docgen/gen_summary_report.py`, `report/`, `catalog/registry.json` (the path
count of nvda_street_check), `catalog/out/` (49 assets in 293 files; ledger
58 rows), `chain/out/` and `supply/labor/out/labor_outside_check.json` (they
read the rent output).

How to run (section "How to run"): the catalog, the rent script, the catalog
again and the audit; then the chain, the labor outside check, the market
checks (memory, turbines, plant owners, Nvidia) and the summary report with
its PDF. No gap-model run.

Sources: https://investors.vertiv.com/news/news-details/2026/Vertiv-Reports-Strong-Third-Quarter-2026-with-Net-Sales-Growth-of-61-Organic-Orders-Growth-over-100-and-Diluted-EPS-Growth-of-91-Adjusted-Diluted-EPS-Growth-of-78-Raises-Full-Year-2026-Guidance-Across-All-Key-Metrics/ [F, secondary] ;
https://www.rttnews.com/3704234/vertiv-raises-2026-guidance.aspx [F, secondary] ;
https://www.thestandard.com.hk/finance/article/340637/Zhongji-Innolights-H1-2026-net-profit-surges-24-times-to-13-bln-yuan-on-growing-overseas-demand [F, secondary] ;
https://quartr.com/events/zhongji-innolight-co-300308-q3-2026_F9u9zq70 [F, secondary] .
The other numbers come from the rent inputs and the money model, with the
sources named there.

### Nvidia: what the share price pays for, against our money path (WP71; 2026-12-19)

Result [I]: at $119.22 (close of 15 December 2026), a buyer of Nvidia earns
about 8.9% a year if our P50 money path holds and the margin goes back to
normal after 2030, and 10.8% if the 2030 margin lasts. That is about our
10% cost of equity: the price pays for our path, with about half of the
2030 rent kept after 2030 (k 0.57 at 10%). So the short side of our view
(money caps chips from 2028, and Nvidia's rent falls) is in the price. Our
2027 EPS ($12.91) is 13-20% below the Street's FY2028 EPS ($15.33-16.65, from
before the fall) put on a calendar basis; at 9.2x our EPS the price does not
need the Street's number. No model number moves; the call, its weights and its
conviction do not change. Conviction in the reading: low to medium (the
price, the share count and the Street's EPS come from search snippets; k
moves with the normal margin and with growth after 2030, so read the
return on each path first).

The question: the rent model counts Nvidia's data-center operating margin
above a normal margin (P50 39%) as rent: $122.1B a year at the Q3 FY2027 run
rate. On our path money caps chips from 2028, so the rent falls to $102.5B in
2030 (the excess margin falls from 28.3% of revenue to 15.0%). The stock
closed at $119.22 on 15 December, 50% below its record close of 6 October.
What does the price pay for?

Method [E] (`supply/power_street/nvda_check.py`):
- Revenue paths for 2027-2030: our money path (the money model's funded
  Nvidia revenue, P10 / P50 / P90: $491 / 576 / 675B in 2027); the rent
  model's own path (the run rate x the volume index: $641B in 2027); the
  four worlds of the reconciliation; Nvidia's own 2027 outlook ($671B,
  vendor lens) held flat at the 2027 margin.
- Operating margin = the normal margin + the rent model's excess margin
  (rent / revenue) for each year: 63% in 2027, 59%, 56% and 54% in 2030.
  After 2030: normal + k x the 2030 excess margin, on revenue that grows at
  g. Edge Computing ($32.8B a year) earns the normal margin.
- Owner cash flow = operating income x (1 - 17% tax) x cash conversion
  (0.85; grid 0.75-0.95). Plus net cash ($45.0B) and the cash from 26 October
  to 31 December 2026 less the December dividend ($33.7B). Mid-year
  discounting. Growth after 2030: 2% (grid 1-3%), between our path's own
  growth of Nvidia's revenue in 2029-2030 (about 1% a year, as custom
  chips take share) and nominal GDP.

The return at today's price, by path [E] (revenue in $B, operating margin
in brackets):

| Path | 2027 | 2030 | Return, k = 0 | Return, k = 1 | k at 10% |
|---|---|---|---|---|---|
| Our money path, funded revenue at P10 | 491 (63%) | 451 (54%) | 7.1% | 8.6% | 2.08 |
| Our money path (P50) | 576 (63%) | 613 (54%) | 8.9% | 10.8% | 0.57 |
| Our money path, funded revenue at P90 | 675 (63%) | 833 (54%) | 11.3% | 13.6% | -0.52 |
| The rent model's own path (run rate x volume index) | 641 (63%) | 684 (54%) | 9.8% | 11.8% | 0.10 |
| World: money caps chips, power is slow | 564 (63%) | 536 (54%) | 8.1% | 9.8% | 1.12 |
| World: money caps chips, power arrives | 564 (63%) | 601 (54%) | 8.8% | 10.6% | 0.64 |
| World: money is ample, power is slow | 603 (63%) | 632 (54%) | 9.3% | 11.2% | 0.36 |
| World: money is ample, power arrives | 603 (63%) | 733 (62%) | 10.6% | 13.8% | -0.16 |
| Nvidia's 2027 outlook held flat at the 2027 margin | 671 (63%) | 671 (63%) | 9.9% | 13.0% | 0.02 |

- Weighted over the four worlds: 9.3% (k = 0) and 11.5% (k = 1). The bear
  world (money caps chips, power is slow) gives 8.1% and 9.8%; the bull
  world (money is ample, power arrives) 10.6% and 13.8%.
- The parts of the $2,885B price on our money path at 10%: the normal
  business (the normal margin in every year) $2,279B (79%); the rent of
  2027-2030 $271B (9%); the rent after 2030 that the price pays for $335B
  (12%).
- P/E at $119.22: 9.2x our 2027 EPS ($12.91); 8.3x on the rent model's path
  ($14.32); 7.2-7.8x the Street's FY2028 EPS.
- Grid (243 points: cost of equity, growth, normal margin, cash conversion,
  price): k from -1.78 to 3.69 (median 0.48); k is 0 or more in 69% of the
  points. The return at k = 0 runs from 5.8% to 13.6%.
- Normal margin: at 34% the price pays for k 1.05 (return 8.0% at k = 0); at
  47%, k -0.20 (10.4%).

Reading rule for the Q1 FY2028 guide (late February 2027; the date is not
set): Q4 FY2027 has 14 weeks, so per week the $130B guide is only 4.2%
above Q3. A Q1 FY2028 revenue guide (13 weeks) of about $134B tracks our
money path (11.5% a quarter, per week); about $142B tracks Nvidia's own 2027
outlook, which is also our P90 ($675B). At the edges of the Q4 band: $131-136B
for our path and $139-144B for the outlook. A guide near $125B puts 2027 at
our P10 ($491B).

What else bears on it [F, secondary]:
- China: Nvidia halted shipments to Chinese customers of four AI chips that
  meet US export rules (L20, RTX Pro 5000, RTX Pro 5500, RTX Pro 6000D;
  15 December 2026; the reason and the length are not known). This is
  outside our non-China basis, and the Q4 guide already assumes no China
  data-center compute.
- Supply commitments: $390B at 25 October 2026 (from $279B), mostly
  multiyear memory; about $203B falls in FY2028. If money caps chips harder
  than our P50, the margin falls below our path, not only the volume.
- Capital return: $28.1B in Q3 ($22.1B buybacks, $6.0B dividends); $227.3B
  of buyback authorization left. Buybacks at $119 add value per share if
  the path holds; they do not change the path.

Limits: the rent model's margin path is P50 only (the spread comes from the
funded revenue and the worlds); the price is the close of 15 December from
press pages (no feed); the share count (24,200 million) is our estimate;
debt is from 26 April 2026; the Street's EPS figures are from before the
fall.

Files: `supply/power_street/inputs/nvda_street.json` (hand-kept: valuation
settings, company facts, the Street's FY2028 EPS, the China halt, the
reading-rule settings, 7 signals, 19 sources, each with its label),
`supply/power_street/nvda_check.py` (16 checks; "checks failed 0"), the
outputs `supply/power_street/out/nvda_check.json` (with a `display` block
rounded once from the raw values) and `.md`; `catalog/registry.json` (new
asset `nvda_street_check`: 49 assets); `docgen/gen_rent_tab.py` (the
market-check note, the "Largest and most exposed" bullet and the
late-February signpost); `docgen/gen_summary_report.py` (the Nvidia block
in section 4, the Street item, the position row and its note, the dated
events; the PDF is 65 pages).

How to run: `python3 -I supply/power_street/nvda_check.py` from
`ai-power-vs-chips/` (well under 1 second; it reads the money output and
the rent inputs and output, so run it after the rent script).

Sources: https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-third-quarter-fiscal-2027 [F, secondary] ;
https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Announces-Financial-Results-for-Third-Quarter-Fiscal-2027/default.aspx [F, secondary] ;
https://www.guru3d.com/story/nvidia-q3-fy2027-usd-1158-billion-revenue-data-center-usd-1076-billion-usd-130-billion-q4/ [F, secondary] ;
https://www.jonpeddie.com/news/nvidia-third-quarter-revenue-doubles-to-115-8-billion/ [F, secondary] ;
https://fourweekmba.com/ai-nvidia-has-227-3b-of-buybacks-left-4-2x-its-53-5b-cash/ [F, secondary] ;
https://fourweekmba.com/ai-nvidias-supply-commitments-hit-390b-7-3x-its-cash-pile/ [F, secondary] ;
https://magica.com/news/nvidia-supply-commitments-390-billion-memory [F, secondary] ;
https://siliconanalysts.com/market/nvidia-locks-in-390b-supply-commitments-mostly-memory-margin-guide-cut-on-hbm-co-2026-11-20 [F, secondary] ;
https://last10k.com/sec-filings/nvda/0001045810-26-000088.htm [F, secondary] ;
https://s201.q4cdn.com/141608511/files/doc_financials/2027/q1/927dc2d6-a76c-4006-9f34-8769b2c665fb.pdf [F, secondary] ;
https://heygotrade.com/en/news/nvidia-nvda-stock-news-december-16-2026 [F, secondary] ;
https://www.wealthprofessional.ca/investments/equity-markets/nvidia-sinks-to-its-lowest-close-since-may-2025-and-pulls-the-dow-into-the-red-for-2026/394265 [F, secondary] ;
https://stockanalysis.com/news/nvidia-stock-halves-from-october-record/ [F, secondary] ;
https://www.newstribune.com/news/2026/dec/15/nvidia-halts-china-shipments-of-several-ai-chips-that-meet-us-export-rules-sources-say/ [F, secondary] ;
https://thenextweb.com/news/nvidia-stops-china-ai-chip-shipments [F, secondary] ;
https://www.zacks.com/stock/quote/NVDA/detailed-estimates [F, secondary] ;
https://finance.yahoo.com/quote/nvda/analysis [F, secondary] ;
https://www.fool.com/investing/2026/08/30/nvidia-stock-overvalued-2028-buy-nvda/ [F, secondary] ;
https://247wallst.com/investing/2026/09/29/nvidia-stock-is-at-its-cheapest-valuation-since-2015/ [F, secondary].

### PJM plant owners: what the share prices pay for, against our capacity path (WP70; 2026-12-19)

Result [I]: at a 10% cost of equity, the share prices of Vistra and Talen
pay for the PJM capacity rent at the cap until the price collar ends (31 May
2030) and about none of it after (k -0.10 and -0.48). The rent model's P50 keeps
0.9 of it in 2030, so on this rent our view is above these two prices. If
our P50 holds, a buyer at today's price earns 1.3 points a year more on
Vistra and 2.4 on Talen than if the price goes back to normal. Constellation's
price rests on its nuclear contracts and growth, and NRG's on its retail
business: for these two, k is not a useful reading, and the return on each
path is. No model number moves; the call, its weights and its conviction do
not change. Conviction in the reading: low (prices, guides and share counts
from search snippets; k moves more with one point of cost of equity than
across our P10-P90).

The question: the rent model counts PJM capacity payments above the
pre-2025 level as rent (`generation_owners`, part 1: P50 $11.5B a year). The
collar holds the price at the cap through May 2030. After it, the rent
model's 2030 multiplier is 0.5 / 0.9 / 1.5 (P10 / P50 / P90). What do the
prices of the four largest PJM plant owners pay for?

What PJM said [F] (2028/29 auction report, 14 July 2026):
- 138,317.8 MW UCAP cleared, plus 10,863.8 MW of FRR; 6,831.3 MW below the
  reliability requirement (6,516 MW for 2027/28). All of PJM cleared at the
  cap of $325.00; 2027/28 cleared at $333.44. New generation and uprates:
  524.7 MW. Total $16.4B.
- Without the collar, on the same offers, 2028/29 would have cleared at
  $554.72 ($776.69 in ComEd; about $29.7B). PJM says that it does not know
  how offers would have changed.
- It cleared at a 14.4% installed reserve margin against 20%: the second
  auction in a row more than one point below. The tariff (Attachment DD,
  section 16) requires a Reliability Backstop Auction after three in a row.
  PJM has asked FERC to waive it for a third short year and to run its
  Reliability Backstop Procurement instead, from 1 March 2027; its charges
  go to the load-serving entities of new large loads (filing ER27-454, 9
  November 2026).
- FERC accepted the collar (cap about $325, floor $175) for 2028/29 and
  2029/30 on 28 April 2026 as a "time-limited price collar" (PJM Inside
  Lines). The 2029/30 window ran 9-15 December 2026; PJM posts the result
  on 22 December after 4 p.m. Eastern.

The four companies [F, secondary, and E]:

| Company | Price (close) | Market value ($B) | 2027 cash-flow guide, mid ($B) | Yield | Cleared MW used | Capacity rent at the cap ($B a year, before tax) | Rent after tax / 2027 cash flow |
|---|---|---|---|---|---|---|---|
| Constellation | $243.23 (7 Dec) | 87.9 | 4.2 | 4.8% | 18,875 | 1.58 | 29% |
| Vistra | $137.04 (9 Dec) | 46.5 | 4.7 | 10.1% | 13,074 | 1.10 | 18% |
| Talen | $378.56 (9 Dec) | 16.5 | 1.625 | 9.9% | 10,180 | 0.85 | 41% |
| NRG | $97.08 (9 Dec) | 20.4 | 3.15 | 15.4% | 6,839 | 0.57 | 14% |

Together they hold 34% of PJM's cleared 2028/29 capacity; their capacity
rent at the cap is $4.1B a year before tax, 36% of the rent model's P50 for
this part.

Method [E] (`supply/power_street/ipp_check.py`):
- Capacity rent = cleared MW x (price - normal) x days, by delivery year:
  2026/27 $329.17, 2027/28 $333.44, 2028/29 $325.00, and 2029/30 at the cap
  until the result (S). Normal = $95 (the rent model's mid). After the
  collar the price = normal + k x (cap - normal).
- Value of the shares = the companies' own free-cash-flow guides for
  2027-2030 (cash to shareholders after interest, before growth spending)
  with each year's rent, then a perpetuity from 2031 on the cash flow
  without rent plus k x the full-year rent; mid-year discounting; tax 25%;
  growth 1% after the last guide. Talen's capacity cash sold on 1 October
  2026 ($1.5B, a third-party schedule) is a claim ahead of the shares.
- Readings: the return (IRR) at today's price on six paths; the k the price
  pays for at a 10% cost of equity; the value at stake after the collar
  (k = 1 less k = 0) as a share of market value. Grid: cost of equity
  9/10/11%, growth 0/1/2%, price +/-7%, the cleared-MW basis (Vistra) and
  the sold capacity cash (Talen).

The return at today's price, by the path after the collar [E]:

| Company | k = 0 (normal) | Our 2030 P10 (k 0.5) | Our P50 (k 0.9) | Cap held (k 1) | Our P90 (k 1.5) | PJM uncapped (k 2.0) | P50 less k = 0 (points) |
|---|---|---|---|---|---|---|---|
| Constellation | 6.8% | 7.4% | 7.8% | 7.9% | 8.5% | 9.0% | +1.0 |
| Vistra | 10.2% | 10.9% | 11.4% | 11.6% | 12.2% | 12.9% | +1.3 |
| Talen | 11.4% | 12.8% | 13.9% | 14.1% | 15.4% | 16.5% | +2.4 |
| NRG | 16.1% | 16.8% | 17.4% | 17.6% | 18.3% | 18.9% | +1.3 |

What the price pays for at a 10% cost of equity [E]:

| Company | k | Steady capacity price | Value at stake after the collar (share of market value) | Each $10/MW-day after the collar | AI part of the stake (x 0.64) | Grid k |
|---|---|---|---|---|---|---|
| Constellation | 2.98 | $781 | 11% | 0.5% | 7% | 0.69 to 5.70 |
| Vistra | -0.10 | $71 | 15% | 0.6% | 10% | -2.37 to 2.09 |
| Talen | -0.48 | below $0 | 33% | 1.4% | 21% | -1.41 to 0.41 |
| NRG | -3.39 | below $0 | 18% | 0.8% | 11% | -4.69 to -1.83 |

Reading rule for the 22 December result [E] (k after the collar on the
signal = 0.9 x (price - 95) / (325 - 95)):

| Company | Rent change for 2029/30 at $300 / $250 / $175 ($M, before tax) | Return at $325 / $300 / $250 / $175, k on the signal |
|---|---|---|
| Constellation | -172 / -517 / -1,033 | 7.8% / 7.7% / 7.5% / 7.1% |
| Vistra | -119 / -358 / -716 | 11.4% / 11.3% / 11.0% / 10.5% |
| Talen | -93 / -279 / -557 | 13.9% / 13.6% / 13.0% / 12.1% |
| NRG | -62 / -187 / -374 | 17.4% / 17.2% / 16.9% / 16.4% |

- At the cap with a shortfall of up to about 7 GW (WP46): no change. A
  third clear more than one point below the reserve margin triggers the
  tariff's backstop auction, or (if FERC grants PJM's waiver) leaves the
  backstop procurement of 1 March 2027 to buy the new supply. Either way
  new supply comes outside the auction, which pushes k down.
- Below about $300, or more than about 2 GW of new generation: the rent
  model's 2029 plant-owner rent goes from capped to open (WP46), and the
  lower price is also a signal for the price after the collar.

Private-market cross-check [I, rough]: Constellation's five PJM gas plants
sold to LS Power for about $1,136 per kW (a sale required by FERC and DOJ);
Cogentrix (about 56% in PJM) went to Vistra for about $727 per kW; NRG's six
plants outside PJM go to LS Power for about $816 per kW. The PJM premium is
$320 per kW against NRG's plants and $409 against Cogentrix ($930 scaled to a
fleet with no PJM plants). The capacity rent to May 2030 is worth about $159
per kW after tax; after the collar, kept for good, about $411. So the
private buyers paid for k of about 0.4-1.9: above the k of the Vistra and
Talen prices. Deal prices are enterprise values for fleets of different
age, efficiency and market, so this is a rough check only.

What it means [I]:
- Our rent model's P50 (k 0.9) is a variant view against the prices of
  Vistra and Talen. The case for it: PJM's own uncapped run (k about 2.0),
  the shortfall (6.8 GW and growing), and Aurora Energy Research's view that
  new plants need "significantly more" than $325 (Utility Dive).
- The case against it: the collar is "time-limited" but was extended once;
  a backstop auction, or the reforms "toward a continuing operating cost
  model with materially lower prices" that Jefferies equity analysts expect
  (Utility Dive), take k toward 0.
- Talen has the most at stake: the rent is 41% of its 2027 cash flow, and
  33% of its market value rests on the rent after the collar. The AI part
  (x 0.64) is 21% of its market value.
- The guides also carry energy margins that rose with AI load; the check
  treats them as lasting. If part of them is also temporary, the prices
  pay for even less after the collar.

Files: `supply/power_street/inputs/ipp_street.json` (hand-kept: valuation
settings, PJM facts, four companies, three plant sales, 6 signals, 30
sources, each with its label), `supply/power_street/ipp_check.py` (13
checks; "checks failed 0"), the outputs
`supply/power_street/out/ipp_check.json` (with a `display` block rounded
once from the raw values) and `.md`; `catalog/registry.json` (new asset
`ipp_street_check`: 48 assets); `docgen/gen_rent_tab.py` (the market-check
note); `docgen/gen_summary_report.py` (the plant-owner block in section 4,
the Street item, the dated events). The PJM report and pages are kept in
`data/wp70_ipp/` (not in git).

How to run: `python3 -I supply/power_street/ipp_check.py` from
`ai-power-vs-chips/` (about 1 second; it reads the rent inputs and output,
so run it after the rent script).

Sources: https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2028-2029/2028-2029-bra-results-report.pdf [F] ;
https://insidelines.pjm.com/pjm-capacity-auction-procures-138318-mw-of-generation-resources-as-work-continues-to-address-growing-electricity-demand/ [F] ;
https://insidelines.pjm.com/ferc-approves-capacity-auction-price-collar-to-next-two-capacity-auctions/ [F] ;
https://insidelines.pjm.com/pjm-capacity-auction-for-2029-2030-delivery-year-opens/ [F] ;
https://www.pjm.com/pjmfiles/directory/etariff/FercDockets/9977/20261109%20er27-454-000.pdf [F] ;
https://www.utilitydive.com/news/pjm-capacity-prices-hit-price-cap-reserve-shortfall/825282/ [F] ;
https://www.utilitydive.com/news/pjm-board-backstop-auction-data-center-interconnection/809967/ [F] ;
https://www.constellationenergy.com/news/2026/11/constellation-reports-third-quarter-2026-results.html [F, secondary] ;
https://www.fool.com/earnings/call-transcripts/2026/05/11/constellation-ceg-q1-2026-earnings-transcript/ [F, secondary] ;
https://fortune.com/company-assets/1449/quartr/quarterly-report-10-q-1e93c-2026-05-11-16-47-27.pdf [F, secondary] ;
https://massive.com/quote/ceg.md [F, secondary] ;
https://www.coinglass.com/stocks/CEG [F, secondary] ;
https://pro.stockalarm.io/quote/CEG.md [F, secondary] ;
https://www.constellationenergy.com/news/2026/11/constellation-completes-divestiture-of-legacy-calpine-pjm-generation-assets-to-ls-power.html [F, secondary] ;
https://www.powermag.com/constellation-to-sell-4-4-gw-of-pjm-gas-power-assets-to-ls-power-for-5b-in-regulatory-divestiture/ [F, secondary] ;
https://investor.vistracorp.com/news-events/news-releases/detail/346/vistra-reports-third-quarter-2026-results [F, secondary] ;
https://investor.vistracorp.com/news-events/news-releases/detail/345/vistra-completes-acquisition-of-cogentrix-energy-expanding-diverse-generation-fleet [F, secondary] ;
https://investor.vistracorp.com/2026-01-05-Vistra-Adds-to-its-Industry-Leading-Generation-Portfolio-with-Acquisition-of-Cogentrix?asPDF=1 [F, secondary] ;
https://www.aaii.com/investingideas/article/572873-why-vistra-corp8217s-vst-stock-is-up-856 [F, secondary] ;
https://kalshi.com/stocks/vst [F, secondary] ;
https://finviz.com/news/414066/talen-energy-reports-third-quarter-2026-results-reaffirms-2026-guidance-and-introduces-2027-guidance [F, secondary] ;
https://www.webull.com/news/15860275687810048 [F, secondary] ;
https://fourweekmba.com/ai-talen-filing-1-5b-of-pjm-capacity-cash-sold-for-buybacks/ [F, secondary] ;
https://markets.financialcontent.com/wss/quote?Symbol=nq%3Atln [F, secondary] ;
https://finviz.com/news/418862/nrg-energy-reports-third-quarter-2026-results-reaffirms-2026-financial-guidance-and-initiates-2027-guidance [F, secondary] ;
https://www.sec.gov/Archives/edgar/data/0001013871/000101387126000025/nrg-20260930.htm [F, secondary] ;
https://www.nrg.com/assets/documents/insights/white-papers-and-webinars/pjm-bra-results-july2026.pdf [F, secondary] ;
https://upstox.com/us-stocks/nrg-share-price/ [F, secondary] ;
https://fool.com/investing/2026/11/10/constellation-and-vistra-get-the-headlines-these-2 [F, secondary] ;
https://www.spglobal.com/market-intelligence/en/news-insights/articles/2026/10/pjm-auction-delay-complicates-independent-power-producers-stock-price-recovery-106494914 [F, secondary] .

### GE Vernova's January test: the 2026 change in the margin in Power's backlog (WP69; 2026-12-19)

Result [I]: our turbine path needs GE Vernova's 2026 change in the margin
in Power's equipment backlog to be about 11-12 points, the 2025 pace. A
smaller change makes the price fuller against our path; a larger change
makes it less full. Across 5-20 points, k goes from 1.27 to 0.68, but the
value of the order book alone moves only from $508 to $540 a share, against
a price of about $744. The January print tests the path to 2032; the price
rests on the rent after 2032. No model input or output moves, the call is
unchanged, and "no new long on the turbine rent at these prices" holds.

Correction to WP68 [F]: the WP68 limits note said the rent inputs' "about
50%" did not match GE Vernova's "+10-20 points like-for-like". GE Vernova's
3Q 2026 call (28 October 2026) gives both figures:
- "Full year 2026 Gas orders pricing per kW will be approximately 50%
  higher than full year 2025 orders": full year against full year, per kW,
  with the mix and the rise during 2025 included;
- orders "up 10 to 20 points relative to the fourth quarter" of 2025: like
  for like. Q3 alone was more than 20% above 4Q 2025, on higher-priced
  turbines and more aeroderivatives; the 4Q price per kW is expected below
  Q3 (fewer aeroderivatives, more 50 Hz units).
The two figures have different bases, so there is no conflict. The rent
inputs' text now says so (no rent number moves); the doc's rent tab and
main tab are corrected. The dated WP68 text above is left as it was.

What GE Vernova said about the margin in backlog [F]:
- Prepared remarks: in 2026 "the growth in equipment margin and backlog"
  will be "substantially larger than that of 2025, which was approximately
  $8 billion at improved margin rates". This is in dollars, not points.
- Q&A: the margin in backlog for 2026 "is going to grow substantially more
  this year than last year", with a reference back to the prepared
  remarks; the change in Power is shown on the January 2027 call.
- The equipment backlog was $104B at 30 September 2026, up 92% in a year
  (Prolec's backlog included). Growth of that size alone adds margin
  dollars, so the dollars do not fix the points. Read in points (above
  +11), the words put k below 0.96 [I].

Method [E] (`supply/power_street/turbine_check.py`, "backlog reading"):
- X = the 2026 change in the average contribution margin of Power's
  equipment backlog, in points (2023: +3; 2024: +3; 2025: +11 [F]).
- Power margin = the company's path (21% in 2027; 22% in 2028-2030, set in
  January 2026 with the 2025 change known) + equipment share x weight x X.
  Services margins and the fixed-cost ratio are held.
- Equipment share = 1 - services / Power revenue on the path. Services grow
  5% a year from FY2025's $13.08B (first nine months of 2026: +4.7% [F]),
  so the share is 42%, 48%, 53%, 55% and 57% in 2026-2030.
- Weight of the 2026 change in each year's shipments: 0 in 2027 (the 2026
  orders are not for 2027 delivery, GE Vernova, 3 December [F]), 0.5 in
  2028, 1 in 2029-2030 [E]. A 2027 change is left at 0.
- Check: the company's own 2028 outlook implies a pass-through of
  (22% - 14.7%) / (3 + 11 points) = 0.52 a point, against a 2028 equipment
  share of 0.53. The rule fits the company's own numbers.
- The bar: the X that puts the company's path on our P50 path is 11.7
  points in 2029 and 11.2 points in 2030. In 2028 it is about 15 points,
  because only half of the 2028 shipments carry the 2026 change; 2028 is a
  small part of the value.

| X (points) | Power margin 2028 / 2029 / 2030 | Adjusted EBITDA 2028 / 2030 ($B) | k | Steady Power margin the price needs | Value a share, k = 0 | Growth needed with no rent after the order book |
|---|---|---|---|---|---|---|
| 5 | 23.3% / 24.8% / 24.9% | 11.9 / 14.8 | 1.27 | 28.5% | $508 | 5.3% |
| 11 | 24.9% / 28.1% / 28.3% | 12.4 / 16.1 | 0.96 | 27.6% | $521 | 5.2% |
| 15 | 26.0% / 30.3% / 30.6% | 12.7 / 17.0 | 0.82 | 27.0% | $529 | 5.2% |
| 20 | 27.3% / 33.1% / 33.4% | 13.2 / 18.1 | 0.68 | 26.2% | $540 | 5.1% |

Our P50 path: 26.1% / 28.5% / 28.4%; k 0.94. The Power margin in 2027 is
21% in every row (the company path; ours is 23.9%).

What it means [I]:
- The print decides whether our 2029-2030 Power margins are right. It does
  not decide the stock: even at +20 points the price needs a Power margin
  of about 26% held for good after 2032, against 12.5% in 2024 and 14.7% in
  2025.
- A change near +5 points says the 2026 price gains went to cost; then our
  rent path is too high, the rent model's turbine multiplier for 2029-2030
  should be tested, and the price is fuller still (k about 1.27).
- A change of +15 points or more says the order book carries more margin
  than our path; k falls to 0.82 or less, but the order book alone is
  still worth only about $529-540 a share.

Files: `supply/power_street/inputs/turbine_street.json` (gev:
`q3_call_2026_10_28`, `backlog_reading`; a new signal
`gev_price_full_year`; 25 sources, 8 signals), `turbine_check.py` (the
backlog block, three new checks; "checks failed 0"), the outputs
`supply/power_street/out/turbine_check.json` (`backlog_reading`;
`display.backlog_reading`) and `.md`; the rent inputs' turbine basis
(text); `docgen/gen_rent_tab.py` (text matching the doc);
`docgen/gen_summary_report.py` (the January test in section 4, the Street
item and the dated events). The transcript is kept in `data/wp69_gev/`
(not in git).

Sources: https://www.gevernova.com/sites/default/files/gev_webcast_transcript_10282026.pdf [F] ;
https://www.gevernova.com/sites/default/files/gev_webcast_presentation_10282026.pdf [F] ;
https://www.gevernova.com/sites/default/files/gev_webcast_presentation_01282026.pdf [F] ;
https://www.gevernova.com/sites/default/files/goldman-sachs-industrials-and-materials-conference-2026-ge-vernova-transcript.pdf [F] .

### Turbine makers: what the share prices pay for, against our turbine path (WP68; 2026-12-19)

Result [I]: GE Vernova's share price already pays for our 2030 turbine rent
kept for good. Siemens Energy's price pays for none of it after its order
book. The turbine rent to 2032 is steady in all four worlds, because the
order books are full and part-paid; at GE Vernova that steadiness is in the
price. No model input or output moves, and the call is unchanged.

Question: the rent model has the gas-turbine rent rising to 2029-2030 as
orders priced in 2025-2027 reach revenue, while new-order prices fall from
2028, when power turns loose (spot index 1.15 in 2027, 1.0 in 2028, 0.87 in
2029, 0.76 in 2030). How much of that rent does each maker's share price
already pay for, and for how long? Until now the market checks covered
credit and the memory makers only.

Method [E] (`supply/power_street/turbine_check.py`):
- Our margin in a covered segment = normal margin + (margin now - normal) x
  the rent model's excess-margin multiplier (turbines at the P50: 1.24,
  1.45, 1.68, 1.67 for 2027-2030). GE Vernova Power: 23.9%, 26.1%, 28.5%,
  28.4% (normal 11%, now 21.4%). Siemens Energy Gas Services: 17.9%, 19.3%,
  20.8%, 20.7% for FY2027-FY2030 (normal 10%, now 16.4%).
- Earnings 2026-2030: every segment at the company's guides and targets
  (the company case), or the covered segment on our path and every other
  segment at the company's targets (our cases). GE Vernova: adjusted EBITDA;
  Siemens Energy: profit before special items, fiscal years to September.
- Value = cash conversion x earnings for 2027-2030; then 2031-2032 with the
  2030 rent held (GE Vernova expects to be sold out through 2032 by the end
  of 2027); then a perpetuity on the normal earnings plus k x the 2030 rent,
  growing at g. k solves value = market value: k = 0 means no rent after
  the order book, k = 1 means the 2030 rent kept for good. Central: discount
  rate 9%, growth 3%, cash conversion 0.80 of adjusted EBITDA (GE Vernova)
  and 0.75 of profit (Siemens Energy), no net cash (the cash is held
  against equipment that customers paid for in advance). The grid has 486
  points (discount rate, growth, conversion, price, shares, net cash).

What the prices pay for [E]:

| | GE Vernova | Siemens Energy |
|---|---|---|
| Price; market value | about $744 (16 December); $194.9B | EUR 123.02 (11 December); EUR 104.0B |
| k on our P50 turbine path | 0.94 | -1.25 |
| k on our turbine and grid-gear paths | 1.09 | -0.03 |
| k on the company's own margins | 1.66 | -0.96 |
| Value a share at k = 0 and k = 1 (our P50 path) | $525 and $759 | EUR 161 and EUR 191 |
| Long-run growth the price needs with no rent after the order book (our P50 path) | 5.2% a year | 0.7% a year |
| k at discount rates of 8-10% and growth of 2-4% (our P50 path) | 0.03 to 2.01 | -2.24 to -0.08 |
| k at the 2026 record price, on today's path | 2.78 ($1,174.86, 30 June) | 0.89 (EUR 187.62, 24 April) |

- GE Vernova: at about $744 the price needs a Power margin of about 27%
  (26.5-29.9% in the six cases) held for good after 2032. Compare: 12.5%
  in 2024, 14.7% in 2025 and 21.4% in Q3 2026 [F], the company's 22%
  outlook for 2028 (set in January 2026) and our 2030 P50 of 28.4%. With
  no rent after 2032, it needs growth of 5.2% a year for good.
- Siemens Energy: on our gas path, with the company's targets for the rest
  of the group, the price is 0.77 of the value with no gas-turbine rent
  after FY2032 (0.75 on its own plan). On our paths for both gas and grid gear,
  the price pays for the order book and nothing after (k about 0). The
  discount is on the plan (wind, the grid targets, special items), not on
  the turbine rent.
- Multiples: GE Vernova 30.5x the Street's 2027 EPS ($24.38, Barchart),
  20.8x the Street's 2027 EBITDA (MarketScreener) and 15.3x our 2028
  EBITDA. Siemens Energy 20.8x its FY2027 net income guide (about EUR 5bn)
  and 7.4x our FY2030 profit before special items.

Reading [I]:
1. The turbine rent is steady to 2032 in all four worlds: the order books
   are full, and customers pay about 20% of a contract about six years
   before delivery (GE Vernova). Idle power from 2028 reaches the makers'
   income through new-order prices, after the order book.
2. GE Vernova's price already pays for about all of that rent kept after
   2032 (k = 0.94). On our map new-order prices fall from 2028, so the
   price is full: it needs the
   power side to stay short after 2028 (against our call), long-run growth
   near 5% (services on a larger fleet), or a lower discount rate. The
   steadiness is in the earnings to 2032, not in the stock.
3. Siemens Energy prices less than its own plan even on our lower gas path.
   The turbine rent costs less there, but it comes with the wind business
   and the plan risk, and its data are search snippets.
4. Both shares fell about a third from their 2026 records on doubts about
   data-center financing and a buyer's charge on power equipment: the
   market's fear is our "money caps chips" worlds (55% of the reconciled
   weight). Our map agrees on the direction for new orders after 2028, but
   puts the effect after the order book.

Conviction: medium that GE Vernova's price is full against our path (k is
0.94 at the central settings, 0.03-1.50 at discount rates of 8-10% and
growth of 3-4%, and 1 or more in 34% of the grid); low on Siemens Energy as
the cheaper way to own the same rent.

Signals with dates:
- GE Vernova's January 2027 call: the 2027 Power guide and the 2026 change
  in the margin in equipment backlog (2025: +11 points in Power, after +3
  in 2023 and in 2024). A rise of 10 points or more supports our path; a
  small rise says the 2026 price gains went to cost.
- GE Vernova's Capital Markets Day (spring 2027): the 2027-2030 guide and a
  2030 floor.
- New gas contracts in 2027: the end-2027 floor (at least 150 GW on
  contract, against at least 130 GW at end-2026, with about 22 GW shipped)
  needs at least about 40 GW (E), against 11 GW in Q3 2026 and 15-20 GW
  expected in Q4. A slower pace tests the price, not the earnings to 2032.
- Siemens Energy's Q1 FY2027 (February 2027): the Gas Services margin
  against the 18-20% guide (one source).
- Any cancellation or deferral where a buyer gives up its deposit.

Changed:
- New: `supply/power_street/inputs/turbine_street.json` (hand-kept),
  `supply/power_street/turbine_check.py`, and its outputs
  `supply/power_street/out/turbine_check.json` and `.md`.
- `catalog/registry.json`: a new asset, `power_street_check` (47 assets,
  285 files). Catalog, rent, catalog and audit re-run: no number moved.
- The doc: a turbine-check section on the main tab, the position table and
  the note under it, the seventy-second change log; the database tab (an
  asset row, its counts and a dated paragraph).
- The summary report (`docgen/gen_summary_report.py`): a turbine section in
  section 4 (after the rent in the four worlds), the turbine sentence in the
  position table, a turbine item under "Where we differ from the Street", the
  GE Vernova row of the dated events, and the four sentences that said only
  credit and memory were checked against prices. The PDF is 61 pages (was 59).
- The output JSON keeps a `display` block: the numbers that the doc and the
  report show, rounded half-up once from the raw values. The report reads
  them as they are. A first draft printed some numbers from the 3-place JSON
  values, which rounds twice: GE Vernova's k on the company's margins showed
  1.67 (raw 1.6647), k with the 2024 normal margin 1.01 (raw 1.0155) and the
  2028 multiplier 1.46 (raw 1.4545). The markdown now rounds once from the raw
  values too.

Limits:
- The normal margins are the rent model's: GE Vernova Power 11% and
  Siemens Energy Gas Services 10%. Both segments earned more lately: Power
  12.5% in 2024 and 14.7% in 2025 [F], Gas Services 13% in FY2025
  [F, secondary]. With the normal at those levels (our P50 path), k is 1.02
  or 1.19 for GE Vernova, and the steady Power margin the price needs is
  27.6% or 28.1% (27.3% at 11%); for Siemens Energy k is -2.78. A higher
  normal makes GE Vernova's price look fuller, not emptier.
- The prices are search snippets: no close for 17-18 December was found.
  The GE Vernova price of about $744 is the 15 December close of about
  $706 (39.9% below the record of $1,174.86) plus the 16 December move of
  about 5.3% (StockStory).
- The 2027-2030 revenue paths and the 2029-2030 company margins are our
  estimates. Siemens Energy's FY2027 segment guides come from one source;
  its net cash (EUR 8B) and share count (845M) are estimates.
- The rent model's multiplier is applied here to revenue paths that also
  carry price, so the 2030 rent here (GE Vernova Power $6.8B) is above the
  rent model's own part rent ($6.2B, which grows with capacity only).
- The rent inputs' text says GE Vernova's 2026 orders are priced about 50%
  above 2025's. GE Vernova's own figure is +10-20 points like-for-like
  against the end of 2025 [F]. The rent path does not use the 50% directly:
  its multiplier of 1.7 needs about 8-10% more net price with unit costs
  flat. The dated input text is left as it is.

How to run: `python3 -I supply/power_street/turbine_check.py` from
`ai-power-vs-chips/` (under a second; it prints "checks failed 0"), after the
rent script; then the catalog, the audit and the summary report. The GE Vernova documents are
kept in `data/wp68_gev/` (not in git).

Sources: https://www.gevernova.com/sites/default/files/gev_webcast_pressrelease_10282026.pdf [F] ;
https://www.gevernova.com/sites/default/files/gev_webcast_presentation_10282026.pdf [F] ;
https://www.gevernova.com/sites/default/files/gev_webcast_presentation_01282026.pdf [F] ;
https://www.gevernova.com/sites/default/files/goldman-sachs-industrials-and-materials-conference-2026-ge-vernova-transcript.pdf [F] ;
https://www.gevernova.com/news/press-releases [F] ;
https://247wallst.com/investing/2026/12/16/ge-vernova-doubles-its-dividend-for-the-second-time-in-12-months/ [F, secondary] ;
https://stockstory.org/us/stocks/nyse/gev/news/why-up-down/why-ge-vernova-stock-is-up-today [F, secondary] ;
https://swingtradebot.com/news-articles/22849038-heres-why-ge-vernova-gev-fell [F, secondary] ;
https://www.barchart.com/story/news/3073231/earnings-preview-what-to-expect-from-ge-vernovas-report [F, secondary] ;
https://uk.marketscreener.com/quote/stock/GE-VERNOVA-INC-167654523/finances/ [F, secondary] ;
https://energynews.pro/en/ge-vernova-shares-fall-after-softbank-loss-on-power-equipment-orders [F, secondary] ;
https://www.siemens-energy.com/us/en/home/press-releases/earnings-release-q4-fy-2026--siemens-energy-reports-a-record-yea.html [F, secondary] ;
https://morningstar.com/news/dow-jones/202611111319/siemens-energy-targets-steeper-profit-gains-through-2030 [F, secondary] ;
https://greentechlead.com/wind/siemens-energy-revenue-jumps-15-5-to-e44-2-billion-orders-hit-e68-1-billion-backlog-reaches-record-e164-billion-56470 [F, secondary] ;
https://www.turbomachinerymag.com/view/siemens-energy-fy2026-record-backlog-164-billion-gas-services-orders [F, secondary] ;
https://aktiencheck.de/artikel/siemens-energy-aktie-dax-verlierer-des-tages-2026-12-11 [F, secondary] .
The other sources (buyback notices, share counts) are listed in the input file.

### BloombergNEF's own outlook page in the reconciliation (WP67; 2026-12-19)

Result [F] / [I]: our 2026 grid number sits closer to the record year than
the database said, and our 2026-2030 on-site total is above all of the
on-site gas that has a date. No test range or median, blend, world, weight
or conviction moves.

Read [F]: BloombergNEF, "Six Things to Know About BNEF's New US Data Center
Capacity Outlook" (2026-07-29; the outlook came out on 2026-07-21):
https://about.bnef.com/insights/data-centers/six-things-to-know-about-bnefs-new-us-data-center-capacity-outlook/
The page is kept in `data/wp67_bnef/` (not in git).

What the page says [F]:
- US data-center capacity of 118 GW in 2030 (52% above December 2025) and
  194 GW in 2035; the pipeline grew by 101 GW after December 2025.
- The most new data-center demand that the US grid has connected in one
  year: about 10 GW (BNEF's estimate).
- 124 GW of on-site gas announced for data centers; 56% of it has a target
  commissioning date; about 50 GW is speculative, with no timeline. At
  today's pace, 48 GW of on-site gas is needed by 2035.
- An AI-chip case (Bloomberg Intelligence's chip sales) adds 207 GW in the
  US in 2023-2033, 63 GW more than BNEF expects to be built, because of
  energy limits (AI servers only).
- Time to develop a site: hyperscalers 5.3 years, others 8.4 years.

Changed:
- `recon/inputs/outside_reports.json` (hand-kept): a new source
  (`bnef_2026_07_page`, [F]); the record row (`bnef_record`) now cites it
  and gives about 10 GW (was 7.1 GW, from Latitude Media's summary of the
  same outlook); a new plan row (`bnef_onsite_plan`, test onsite_5y:
  69.4-124.0 GW of nameplate, from the dated part to all that is announced,
  in any year; gas plants only); the who text of the 2026 grid test (our
  12.0 GW is 1.0 to 1.2 times BNEF's record year; was 1.2 to 1.7 times) and
  the verdict and who text of the five-year on-site test; `as_of`
  2026-12-19 (was 2026-12-18).
- `recon/build_recon.py` and `recon/mix_check.py` re-run: 73 figures (was
  72) from 60 sources (was 59; 14 read in full, was 13). Only the rows and
  texts of the grid_2026 and onsite_5y tests changed. A history or plan row
  does not set a test's range or median, so the ranges, medians, rule
  checks, floors and ceilings are unchanged, and so are all blends, worlds
  and `recon/out/mix_check.json`.
- `catalog/registry.json`: the as-of date of recon_outside_reports
  (2026-12-19). Catalog, rent, catalog and audit re-run: no number moved.
- `docgen/gen_summary_report.py`: the date range of the outside figures on
  the report's first page now comes from the database's as-of date (17-19
  December 2026). The report and its PDF re-made (59 pages).
- The doc: the counts on the main, reconciliation and database tabs (the
  reconciliation tab's scorecard heading still said 68 outside figures,
  from before WP29); the reconciliation tab's five-year on-site row and
  on-site bullet; a source row; a dated paragraph in the database tab; the
  seventy-first change log on the main tab.

Why the on-site read matters [I]: our on-site power for 2026-2030 (82.6 GW,
P10-P90 59.0-111.3, nameplate, all types) is above BNEF's dated on-site gas
(about 69 GW, in any year). BNEF's figure is gas plants only, and ours also
holds fuel cells, so the two do not match one to one. Even so, our total
needs all of the dated part and more, from projects with no date or not yet
announced. This is the gap the reconciliation already shows (the outside
median for on-site power is 26.1 GW; ours is about 3.2 times it), and it
supports the "not confirmed" verdict for 2029-2030. It does not move
2026-2028, where our on-site sum (36.6 GW) is inside the outside range
(13.0-62.0 GW).

Checks: `docgen/stale_scan.py` (base d552b70) on the five tabs: all hits
are other values (usable power of 32.1 GW in 2027, $13.0B of late debt and
the like) or rows that moved down one place in tests[9]; no stale number.
`docgen/check_call_table.py`: bad 0. The database tab compare still gives
rows same 100 diff 14, bullets same 16 diff 2.

### The doc checked again after WP64 and WP65 (WP66; 2026-12-19)

Result [I]: no stale number on the decision page or in the current-state
text of the five tabs and the summary report. Two passages were unclear and
now say what they measure. No model input or output changed, and the call
and its conviction do not change.

Checked:
- The decision page, number by number, against the outputs: idle chips at
  the end of 2027 (12.0, 2.4 and 12.4 GW); the idle-chip cost at on-time
  base rates ($61.37B in 2027 and $76.65B in 2028; $35.5B and $30.1B at the
  model's power; back-test $67.59B and $87.95B); the four worlds (16.5-23.5
  GW held idle at the end of 2028, $404-576B of hardware, an idle-chip cost
  of $101-131B a year in 2028, 45.5 GW of idle power in 2030 where money caps
  chips and power arrives); the base rates (2027: 21.2 GW, 17.7-23.8,
  back-test 19.7; 2028: 34.0 GW, 28.5-36.6, back-test 33.1); the
  break-evens (25.1 and 25.9 GW in 2027; 26.8 and 27.9 GW in 2028); the
  document shares (57% and 56%); the outside medians (28.0 and 49.1 GW);
  Texas (19-26% of 2028; 29-37% and 45% in the Texas cases); named debt
  ($30.2B GPU-backed; $135B of site debt, late $6.7B and $13.0B, back-test
  $8.5B and $13.7B). All match.
- The rest of the current-state text: the main tab before its change log,
  the supply, rent, reconciliation and database tabs, and the summary
  report. A new scan, `docgen/stale_scan.py`, lists each number that matches
  an output value at WP17 (commit cfe02b5) but not the value now, for the
  eight outputs whose values changed since (the reconciliation, arrival base
  rates, site ledger, binding map, credit, grid, rent and trackers). Each hit
  was checked by hand: all were other values that round the same, or notes
  that give the old value on purpose. The outputs first written after WP17
  (chain, NERC check, market check, DRAM, signals, Street check, screen,
  shocks, PJM backup check) changed no number after their first commit.

Changed:
- Summary report, section 10, and the database tab's model map: two version
  rows of 2026-12-18 ("v4.11 + base rates" and "v4.11 + back-test") keep the
  figures of that date (2027 21.1 GW, 17.6-23.8; 2028 33.9 GW; outside
  medians 26.5 and 52.0 GW; back-test 19.65 GW and an idle-chip cost of
  $67.76B and $88.26B). WP28 and WP29 moved them later. The rows stay as
  records (`catalog/registry.json` is not changed); a note with the table now
  says that a row gives the figures of its date and that the decision page
  has the current figures (`docgen/gen_summary_report.py`,
  `docgen/gen_db_tab.py`; the report with its PDF; the doc's database tab).
- Main tab, four worlds: "the cost of idle assets (chips and power) is
  $102-131B a year in 2028, and idle chips are $101-131B of it". The
  position table gives the idle-chip cost only ($101-131B). Both numbers were
  right; the sentence now says which is which. The seventieth change log
  records both changes.
- New `docgen/stale_scan.py`.

How to run: from `ai-power-vs-chips/`, `python3 -I docgen/stale_scan.py
<base_commit> <export.md> <max_line> <output.json> ...` on a markdown export
of a tab (max_line: the line before its dated change logs); `PATHRE` keeps
only the leaves whose file and path match. Check each hit by hand.

### News sweep after WP64: TVA's winter reserve and DOE's coal orders (WP65; 2026-12-19)

Result [F] / [I]: one new item touches our numbers, and it moves none.
TVA told DOE on 30 November 2026 that, without an emergency order, it
expects to miss its winter planning reserve margin by about 1,000 MW. DOE's
emergency order of 15 December keeps both coal units at Cumberland (2,210 MW
nameplate; Unit 1 was to close at the end of 2026, Unit 2 at the end of 2028)
available to 14 March 2027. The air permit lets only one unit run at a time,
which cuts winter capacity by up to 1,055 MW [F]. TVA gives no load by year,
so no evidence grade moves, and Colossus 2 has on-site turbines and batteries.
The read of SERC changes: adequate for Georgia Power's sites, tight at TVA in
winter, so Colossus 2's grid draw is at risk in cold snaps [I]. In the
2029-2030 table, TVA's part of SERC (about 1 GW a year with others) is the
softest [I].

Checked and not folded [F]:
- DOE's order of 12 December keeps Centralia Unit 2 (730 MW, Washington)
  available to 11 March 2027. It renews an order in place since the end of
  2025. DOE cites NERC: WECC-Northwest expects to need 527 MW of imports at
  the winter peak. Our WECC sites are mostly in Arizona, New Mexico and
  Oregon; no number moves.
- DOE's conditional loan of up to $4.3B to Fervo (16 December): about 400 MW
  of enhanced geothermal in Utah in two phases, with 600 MW more possible;
  hyperscalers cover the full cost of the contracted power. No dates; too
  small for 2027-2028.
- EIA (18 December): planned nuclear uprates add about 1,049 MW by 2034,
  about 60% of it in PJM. Too small and too late for 2027-2028.
- Utility Dive, PJM Inside Lines, SemiAnalysis, Tom's Hardware, TrendForce,
  Epoch AI, GE Vernova and ERCOT: nothing new since WP48-WP56 that bears on
  a bottleneck (the newest items are already in this README).

Conviction: the call and its conviction do not change.

Changes:
- `sites/inputs/utility_evidence.json` (hand-kept): a TVA fact in SERC.
- `report/site_ledger_2027.html`: the SERC list. `sites/out/site_ledger.json`
  and `.tsv` do not change.
- Doc: main tab (the SERC and TVA row of the grid-by-region table: supply
  signal, tightest item and read; the sixty-ninth change log), supply tab
  (the SERC row of the 2029-2030 by-region table).
- WORKPLAN row 83. Open (a): an energy emergency or a curtailment of large
  loads at TVA before 14 March 2027, or a renewal of the Cumberland order,
  would mark SERC-Central as short in 2027 (from 2027-03-15).

How to run:
```
python3 -I sites/site_ledger.py data/epoch_20261215
```

Sources:
https://www.energy.gov/articles/energy-department-keeps-tennessee-coal-plant-online-prevent-blackouts [F] ;
https://www.energy.gov/articles/energy-secretary-keeps-northwest-coal-electric-generating-unit-online [F] ;
https://www.energy.gov/articles/energy-department-announces-43-billion-loan-fervo-energy-worlds-largest-enhanced [F] ;
https://www.eia.gov/todayinenergy/detail.php?id=68644 [F] .
The plain downloads are kept in `data/wp65_sweep/` (not in git).

### Fiber inside the gap model: the 20 reconciliation worlds, 2027-2029 (WP64; 2026-12-19)

Result [E] / [I]: counted, fiber puts 2027 at about a coin toss and leans 2028
further to chips. It does not change the call's numbers. WP63 read the fiber
cap through a straight line on WP62's room, on our chip path only. WP64 runs
the same fiber test inside the gap model's own draws, in all 20 worlds of the
reconciliation (5 power paths x 4 chip paths), and carries the chips that
wait into the next year. On our bottom-up fiber per GW, the 2027 reconciled
chance that chips are the limit goes from 46% to 52% when the shortfall falls
on the year's own installs (the line said 48%), and to 46% when buyers put
this year's halls first and the shortfall falls on fiber bought ahead for
2028. At TrendForce's data-center shares it goes to 77% and 50% (the line said
59%). The line was about right on our chip path (1.6 points against 1.7), but
fiber caps every chip path and caps hardest the paths with the most chips: on
the money x1.3 and at-capacity paths 1.8 and 2.3 GW of US chips wait on
average in 2027 (0.7 GW on ours), and those two paths add 4.2 of the 6.0
points. 2028 goes to 58-67% (from 57%): the chips that wait arrive, but 2028
owes the fiber they lack and has its own shortfall. Weighted (bottom-up 75%,
TrendForce 25%; each placement half), fiber puts 2027 at 52% and 2028 at 61%,
against 46% and 57% without it. In our own world (our power, our chips) the
chips that wait cost about 1.2 GW of energized US AI load by the end of 2028
(mean, weighted); they arrive in 2029. The call, the weights and the
conviction do not change: fiber is a check, not a cap in the gap model.

| Reconciled chance that chips are the limit | 2027 | 2028 | 2029 |
|---|---|---|---|
| Base (no fiber test; the call) | 46% | 57% | 58% |
| WP63 straight-line read, bottom-up / TrendForce | 48% / 59% | no read | no read |
| Bottom-up fiber per GW, shortfall on own installs | 52% | 59% | 54% |
| Bottom-up, shortfall on fiber bought ahead first | 46% | 58% | 58% |
| TrendForce's shares, shortfall on own installs | 77% | 67% | 37% |
| TrendForce's shares, shortfall on fiber bought ahead first | 50% | 65% | 51% |
| Weighted (bottom-up 75%, TrendForce 25%; placements half each) | 52% | 61% | 53% |

| Our world (our power, our chips) | Chips bind 2027 / 2028 / 2029 | US GW that wait, mean 2027 (P90) | 2028 (P90) | Draws that flip to chips, 2027 | Energized US AI GW by end-2028, change (mean) |
|---|---|---|---|---|---|
| Base | 71% / 92% / 90% | - | - | - | - |
| Bottom-up, own installs | 75% / 93% / 87% | 0.73 (3.01) | 0.98 (3.23) | 3% | -0.74 |
| Bottom-up, bought ahead first | 71% / 93% / 90% | 0.04 (0.0) | 0.16 (0.0) | 0% | -0.11 |
| TrendForce's shares, own installs | 92% / 94% / 70% | 5.63 (9.67) | 6.82 (16.03) | 21% | -5.51 |
| TrendForce's shares, bought ahead first | 74% / 94% / 85% | 0.66 (2.73) | 1.72 (6.65) | 3% | -1.30 |

| US chips that wait for fiber, mean GW (own installs) | Bottom-up 2027 | Bottom-up 2028 | TrendForce 2027 | TrendForce 2028 |
|---|---|---|---|---|
| Low chip path | 0.33 | 0.74 | 3.98 | 5.41 |
| Our chip path | 0.73 | 0.98 | 5.63 | 6.82 |
| Money x1.3 | 1.76 | 3.09 | 8.37 | 14.49 |
| At capacity | 2.30 | 4.75 | 9.28 | 17.76 |

Method [E] (`supply/optics/fiber_gap_run.py`, 200,000 draws, fiber seed
20261219):
1. The gap model: the script runs the head of `model/gap_model_v4.py` (to the
   reconciliation grid) and the 20 worlds. It asserts the base against
   `model/results/gap_results_v4.json`, all 100 stored cells (5 power x 4
   chip paths x 5 years) against `recon/out/recon.json`, and the blended
   chances against the reconciliation and the money ladder.
2. The fiber draws: the same draws, in the same order, as
   `supply/optics/fiber_check.py`. Fed the chip chain's draws in place of the
   gap model's, the test gives the fiber check's results exactly (27.3% and
   12.0% of draws capped in 2027 and 2028 on our fiber per GW; 95.1% and
   53.9% at TrendForce's shares).
3. The US test, each year: the fiber the US build can get (its 2026 share of
   non-Chinese output, plus the share other users give up each year, times
   output) against the fiber the year's chips need plus the fiber owed for
   chips that waited.
4. Where the shortfall falls: on the year's own installs (WP63's reading), or
   first on fiber bought ahead for next year's halls (the part of next year's
   chips whose cabling goes in this year), before this year's halls.
5. Carry: chips that wait leave the year and join the next, and the fiber
   they lack is owed next year. 2029 gets the 2028 chips that waited, with no
   fiber test.
6. The 2026 anchor and TrendForce's scale are set per draw on our chip path
   and kept in every world. Power does not depend on chips in the gap model
   (asserted), so chips that wait do not free power for other users.
7. Weighted case: bottom-up 75%, TrendForce's shares 25%; each placement
   half. Sensitivities: no carry (each year on its own), the anchor per world,
   and a sweep of fiber per GW in 2027-2028 times g (0.8-1.5).
8. Booking: fiber is booked on the chip side, with the rest of the chip
   supply chain (cabling is IT spend, about 0.8% of the IT price per GW in
   2027). A draw where fiber holds chips below power counts as chips binding:
   power is not the limit there, and the chips wait for cabling, not for
   wafers or money. Booked as hall fit-out on the power side, the same
   shortfall would lean the call toward power; the energized GW would not
   change.
The script reads the gap model, the reconciliation, the money ladder, the
fiber check, the chain, the optics balance and the site detail, and writes
only its own outputs.

Checks [E] / [I]:
- Microsoft said its Fairwater site in Wisconsin has enough fiber to circle
  the Earth 4.5 times (about 180,000 km) [F]. On our site row (442 MW and
  about 176,000 accelerators in 2026), read as strand-km that is about 1.0
  fkm per accelerator (0.41M fkm per GW), below our P10 (1.6); read as
  cable-km of 8-16 fibers a cable, it is 8.2-16.4, at or above our P90 (7.4).
  The statement brackets our range on both sides and does not narrow it.
- Corning models about 16 fibers per GPU for scale-out in a 576-GPU scale-up
  design (about 160 if scale-up goes all-optical) and optical content per GPU
  up 1.3-1.5x by 2028 [F, secondary]. Our links give about 25 fibers per
  accelerator in 2026 before spares (16-34; 33 with spares), for scale-out,
  front-end and storage together: the two agree. Our fiber-km per accelerator
  rises 1.38x by 2027 and 1.64x by 2028 (fibers 1.31x by 2028; the rest is
  longer links and optical scale-up). TrendForce's shares imply 1.86x and 2.23x, well
  above both, which is why that case gets a quarter of the weight.
- Sweep: with the shortfall on own installs, 2027 turns to chips at g 0.95
  (world data-center fiber demand up 1.30x in 2027); with fiber bought ahead
  first, at g 1.36 (1.85x). Our path is 1.36x; TrendForce's shares imply
  1.83x. 2028 is above one half at every g from 0.8 to 1.5.
- No carry (each year tested on its own, WP63's reading): 2028 is 61%
  (bottom-up) and 71% (TrendForce); 2027 does not change. The anchor per
  world: 2027 is 51% and 76%.

Bear case for this read [I]: (1) where the shortfall falls drives 2027 as
much as fiber per GW does (on our fiber per GW, 6.0 points with the
shortfall on own installs against 0.3 with fiber bought ahead first; at
TrendForce's shares, 30.9 against 3.8), and we have no data on which buyers
wait; (2) the valves are not counted: fewer spare fibers, more copper, higher
lane rates, Chinese makers' plants outside China and US cable makers buying
bare fiber abroad each make a cap less likely than shown; (3) 2029 gets the
2028 chips that waited with no fiber test, so if fiber is still short in
2029, 2029 leans less to power than shown.

Conviction: the call and its conviction do not change. On this check: medium
that counting fiber leans 2027 and 2028 toward chips on the reconciled view
(all four cases move both years that way); low on the size (2027 runs from
46% to 77% across the four cases).

Reading rule:
- The 2026 anchor fixes the level of fiber per GW, so the test turns on how
  fast data-center fiber demand grows after 2026 against output. When the
  shortfall falls on fiber bought ahead first, 2027 turns to chips if world
  data-center fiber demand grows about 1.85x in 2027 (our path 1.36x;
  TrendForce's shares 1.83x).
- Who waits: reports of AI halls or GPU deliveries that wait for cabling in
  2027 point to the own-installs case (2027 at 52-77% chips); reports that
  only telecom builds and orders for later years wait point to the
  bought-ahead-first case (46-50%).
- New preform lines that lift 2027-2028 output more than about 15% a year, or
  a data-center share at or under our path, keep fiber a price story.

Changes:
- New: `supply/optics/fiber_gap_run.py` and the outputs
  `supply/optics/out/fiber_gap_run.json` and `fiber_gap_run.md`.
- `supply/optics/inputs/fiber_inputs.json` (hand-kept): a `calibration_wp64`
  block (Fairwater Wisconsin, Corning's fibers per GPU, the case weights, the
  sweep) and two sources; `supply/optics/fiber_check.py` re-run with no
  output change.
- `supply/screen/inputs/screen_inputs.json`: the fiber row's 2027 and 2028
  text and its coverage; `supply/screen/out/screen.json` and
  `screen_table.md` re-run (only that row moved).
- `catalog/registry.json` (ws5_optics). The catalog holds 46 assets in 281
  files (was 278). Rent and the audit: no output change. Dram not run (no
  memory, money or gap input moved).
- `docgen/gen_summary_report.py` and the report with its PDF: the fiber
  block in section 3 gives the gap-model result, the named checks and the
  sweep; the Corning and Fujikura catalyst row adds the WP64 range.
- Doc: supply tab (the WP63 subsection retitled, with the WP64 table, the
  named checks, signposts and sources; the screen row), main tab (the fiber
  row in the bottleneck table, the fiber signpost bullet and the sixty-eighth
  change log), database tab (the WP64 update, the ws5_optics row, 281 files).

How to run: `python3 -I supply/optics/fiber_gap_run.py
supply/optics/inputs/fiber_inputs.json supply/optics/out` (about 21 seconds),
after the fiber check. Re-run it after the gap model, the reconciliation, the
fiber check or the money ladder change; its asserts stop it if the stored
cells move.

Sources: page read [F]:
https://www.tomshardware.com/tech-industry/artificial-intelligence/microsoft-announces-worlds-most-powerful-ai-data-center-315-acre-site-to-house-hundreds-of-thousands-of-nvidia-gpus-and-enough-fiber-to-circle-the-earth-4-5-times .
Search text [F, secondary]: https://convergedigest.com/?p=114229 ;
https://www.corning.com/optical-communications/worldwide/en/home/the-signal-network-blog/2026-data-center-predictions.html .
The page read is kept in `data/wp64_fiber/` (not in git).

### Fiber, cable and connectivity: optical fiber for the AI build against fiber output (WP63; 2026-12-19)

Result [E] / [I]: fiber is a price and lead-time bottleneck now and a
second-rank GW risk for the US build in 2027. It does not change the call.
TrendForce puts the 2026 shortfall at 180 million fiber-km (M fkm) against
577M of demand, with plants at 92% use, inventory down from four months to
one, leading makers booked into 1Q27, spot prices at 2.8-5x their 2025 level and a
shortage to at least 2028; a new preform line takes 18-24 months [F]. On our
fiber per GW, built bottom-up from the WS5 optical ports, the US AI build
needs 41% of non-Chinese fiber output in 2027 (36% in 2026). With 2026 taken
as served and other users giving up about 10 points of share a year (4-18),
fiber caps US chips in 27% of 2027 draws and 12% of 2028 draws, and 0.74 GW
of US chips wait in 2027 on average (P90 3.04). Read on WP62's room (2.33
points per GW), the 2027 reconciled chance that chips are the limit goes
from 46% to about 48%. At TrendForce's data-center shares, which imply 1.17x
our fiber per GW in 2026 and 1.58x in 2027, the cap comes in 95% of 2027
draws, 5.64 GW wait on average, and 2027 turns to chips (about 59%). Price
does not stop builds: fiber and connectivity are 0.8% of the IT price per GW
in 2027, and 5x bare fiber adds about 0.7%. Corning, Fujikura and Prysmian
earn about $3.27B a year above a normal margin, $2.06B of it on data centers
(a memo row in the rent model, outside the pool). The call, the weights and
the conviction do not change.

| US AI build against fiber, P50 (P10-P90) | 2026 | 2027 | 2028 |
|---|---|---|---|
| US AI chips (facility GW; chain step 6) | 22.3 (20.4-24.3) | 28.6 (24.8-32.7) | 29.1 (23.1-35.9) |
| Fiber per GW inside the halls (M fkm) | 1.66 (0.74-3.31) | 1.83 (0.83-3.69) | 2.07 (0.91-4.28) |
| Fiber per GW with links between sites (M fkm) | 2.59 (1.44-4.34) | 2.77 (1.54-4.71) | 3.01 (1.64-5.28) |
| Fiber per accelerator inside the halls (fkm) | 3.7 (1.6-7.4) | 5.1 (2.3-10.3) | 6.1 (2.7-12.6) |
| US AI need (M fkm) | 63 (35-106) | 79 (43-138) | 89 (46-162) |
| World output (M fkm) | 400 (380-440) | 445 (411-491) | 510 (461-573) |
| Non-Chinese output (M fkm) | 174 (151-199) | 192 (165-222) | 219 (187-257) |
| World output over wanted demand | 0.72 (0.63-0.81) | 0.73 (0.62-0.84) | 0.79 (0.64-0.94) |
| US AI share of non-Chinese output | 36% (20%-62%) | 41% (22%-73%) | 41% (21%-76%) |
| Chance fiber caps US chips: ours / at TrendForce's shares | served | 27% / 95% | 12% / 54% |
| US GW that wait for fiber, mean (P90): ours | - | 0.74 (3.04) | 0.51 (0.96) |
| US GW that wait for fiber, mean (P90): at TrendForce's shares | - | 5.64 (9.55) | 2.51 (7.68) |
| Fiber and connectivity per GW, $B (share of the IT price) | 0.18 (0.8%) | 0.20 (0.8%) | 0.22 (0.9%) |

| Fiber makers (memo row; proxy margin) | Rent now, $B a year (P10-P90) | Data-center part, $B |
|---|---|---|
| Corning Optical Communications (segment net income, 22.4% of sales in Q3 2026) | 0.90 (0.69-1.11) | 0.58 (0.42-0.75) |
| Fujikura (company operating margin; FY2026 forecast 24.4%) | 2.08 (1.77-2.46) | 1.35 (0.99-1.76) |
| Prysmian Digital Solutions (segment adjusted EBITDA, 25.0%) | 0.28 (0.23-0.34) | 0.13 (0.08-0.18) |
| All three | 3.27 (2.89-3.70) | 2.06 (1.67-2.51) |

Forward data-center rent of the three [E]: on the base path $3.18B in 2027
(2.51-3.99) and $4.48B in 2028 (3.34-6.05); at TrendForce's shares $3.63B
(2.87-4.56) and $5.67B (4.23-7.66). The market binds in both years (output
over wanted demand 0.73 and 0.79), so the pool's margin rule raises the rent
per fiber-km about 15% a year; data-center fiber served grows 1.33x (2027)
and 1.62x (2028) over 2026. The three earn about 47% as much as the optics
link's rent now ($7.0B). Not measured: Sumitomo Electric, Furukawa Electric
(OFS), Amphenol (CommScope's former connectivity business), YOFC, Hengtong,
FiberHome, ZTT, STL, HFCL, the preform-glass makers (Shin-Etsu, Heraeus),
Panduit and Belden.

Method [E] (`supply/optics/fiber_check.py`, 200,000 draws, seed 20261219):
1. Fiber per GW inside the halls = port-ends per GW (WS5) / 2 x fibers per
   800G-equivalent link (12 in 2026, 10 in 2027, 9 in 2028, as lanes move
   from 100G to 200G) x mean link length (0.11, 0.13 and 0.15 km) x 1.35 for
   trunk spares and structured cabling, plus optical scale-up from 2027.
   Between sites: 0.8M fkm per GW (0.3-1.6), anchored on Lumen (34M new
   intercity fiber miles by the end of 2028), Verizon-Corning (129M fkm for
   2027-2032, in TrendForce's release) and Microsoft's AI WAN (120,000 new
   fiber miles).
2. Need by year: fiber per GW x (70% of the year's GW + 30% of the next
   year's; cabling goes in 3-9 months before the racks), for US AI chips,
   non-US non-Chinese AI chips, China's AI chips (served by Chinese makers)
   and non-AI data centers (2.5-7.0 GW a year at 0.25-0.8 of AI fiber per GW).
3. Supply: world output = TrendForce's 577M fkm of 2026 demand less its 180M
   shortfall (about 400M), growing 10% (2027) and 14% (2028) at the P50;
   non-Chinese makers hold about 43% of it (Huatai, 2025, through SCMP).
4. The 2026 anchor: in 2026 the AI build got its fiber at a high price (the
   reports name telecom and broadband builds that wait, not idle AI halls),
   so each draw's 2026 share is taken as served, and the share data centers
   can take rises by 0.04-0.18 points a year (P50 0.10; cap 0.85), as it did
   from under 5% in 2024 (CRU) to 18-20% in 2026 (TrendForce). This removes
   the level of fiber per GW from the test and keeps its growth.
5. TrendForce case: our fiber per GW scaled so the world data-center total
   matches TrendForce's shares (18-20% of 2026 demand; 30-35% in 2027); 2028
   keeps the 2027 scale.
6. The call: a linear read of WP62's room (`supply/money/out/money_ladder.json`:
   2027 turns to chips at a 1.8 GW cut in US chips, about 2.33 points per
   GW), 2027 only. Lead-time slips (buyers without multi-year deals, 10-28% of
   US GW) move GW from one year into the next: 0.58 GW out of 2027 at the P50
   against 0.46 GW in from 2026 (net 0.12 GW). A 2027 cut moves chips into
   2028, where they need fiber too, so there is no read on 2028.
7. Cost: bare fiber at $10-11 per fkm (P50), structured cabling and
   connectivity at $100 per fkm inside the halls, outside-plant cable at $15
   between sites; a shock case at 5x bare fiber and +30% connectivity.
The script reads the chain, the optics balance, the money balance and the
money ladder and writes only its own outputs. Fiber is not a cap in the gap
model.

Checks [E]:
- Two outside reads say our fiber per GW may be low: TrendForce's shares
  (1.17x in 2026, 1.58x in 2027) and Corning's Enterprise sales, whose $6.0B
  run rate is 1.13x our whole 2026 non-China AI fiber and connectivity market
  ($5.3B, P50); a ratio of 0.4-0.7 would fit a leading but not sole supplier.
  At 2.5x our dollars, fiber and connectivity are still about 2% of the IT
  price per GW.
- Without the 2026 anchor (fixed claimable shares, sensitivity rows), the US
  build is short at a 50% claimable share of non-Chinese output in 22%
  (2026), 34% (2027) and 33% (2028) of draws on our fiber per GW; the 2026
  value is the reason for the anchor, because no AI hall was reported idle
  for want of fiber in 2026.
- Per accelerator, 3.7-6.1 fkm inside the halls against Corning's 16 fibers
  per GPU for scale-out alone [F, secondary]: the order of size fits.

Bear case for this read [I]: (1) if TrendForce's data-center shares are
right for the US build, fiber turns 2027 to chips on its own (about 59%);
(2) connectivity products (high-density trunks, MPO/MMC connectors,
small-diameter fiber) can be shorter than glass, and Corning reported tight
supply of its newest high-density products; this check counts fiber-km, not
connector capacity; (3) for the fiber makers the bear case is fast: fewer
spare fibers in trunk cables (1.35 to 1.1 cuts fiber per GW by about a
fifth), more copper, higher lane rates and new preform lines from 2028 can
end the shortage; (4) germanium for preforms is a cost risk, not a volume
cap, if China's ban on US sales returns after 2027-01-27.

Conviction: the call and its conviction do not change (high for 2026: power
is the limit; low for the direction in 2027; medium-low for 2028; low for
2029-2030). On this check: high that fiber prices and lead times stay tight
to 2028 (TrendForce, CRU, Corning, the Chinese makers and the broadband
builders all say so); medium-low that fiber stays a price story for the US
build in 2027 (the answer turns on fiber per GW, which we know to within
about 2x either way); low on the size of the 2027 GW effect.

Reading rule:
- TrendForce's or CRU's 2027 data-center share: at or under about 28% of
  world output, fiber stays a price story; a 30-35% share that holds into
  2027 deliveries makes it a 2027 GW risk for the US build.
- Preform and draw starts: a line takes 18-24 months, so more than about 15%
  a year of new world output in 2027-2028 turns the market from short to
  tight.
- Corning's Optical Communications margin (Q4 results, late January 2027)
  and Fujikura's operating margin: a fall while volumes grow means the rent
  passes to buyers.

Changes:
- New: `supply/optics/inputs/fiber_inputs.json` (hand-kept),
  `supply/optics/fiber_check.py`, and the outputs
  `supply/optics/out/fiber_check.json` and `fiber_check.md`.
- `supply/rent/inputs/rent_inputs.json` and `supply/rent/build_rent.py`: the
  memo `fiber_makers` (reads `for_rent` of the fiber check) and a sentence in
  the optics ledger note; `supply/rent/out/rent_balance.json` re-run (the pool
  does not change).
- `supply/screen/inputs/screen_inputs.json`: an eleventh screen row (`fiber`);
  `supply/screen/out/screen.json` and `screen_table.md` re-run.
- `catalog/registry.json` (ws5_optics, ws23_rent,
  moratoria_and_minerals_screen). The catalog holds 46 assets in 278 files
  (was 274). The audit: no output change. Dram not run (no memory, money or
  gap input moved).
- `docgen/gen_summary_report.py` and the report with its PDF: a fiber block
  at the end of section 3, a fiber sentence in the rent table's optics row,
  and a catalyst row for Corning's and Fujikura's results.
- Doc: supply tab (a screen-table row and a WP63 subsection before the racks
  section), rent tab (a fiber-makers memo section, a signpost bullet and a
  sentence in the optics bullet), database tab (the WP63 update; the
  ws5_optics, ws23_rent and screen rows; 278 files), main tab (a fiber row in
  the bottleneck table, a sub-bullet under chip supply and the sixty-seventh
  change log).

How to run: `python3 -I supply/optics/fiber_check.py
supply/optics/inputs/fiber_inputs.json supply/optics/out` (about 2 seconds),
then the rent script (its memo reads the fiber check), the catalog chain and
the summary report with its PDF. Re-run the screen only if its inputs move.

Sources: pages read [F]:
https://www.trendforce.com/presscenter/news/20261019-13275.html ;
https://www.tomshardware.com/tech-industry/ai-data-centers-are-consuming-fiber-optic-cable-faster-than-suppliers-can-make-it .
Search text [F, secondary]:
https://nvidianews.nvidia.com/news/nvidia-and-corning-announce-long-term-partnership-to-strengthen-us-manufacturing-for-ai-infrastructure ;
https://www.tomshardware.com/tech-industry/artificial-intelligence/nvidia-invests-usd300-million-in-corning-to-build-three-new-us-based-optical-fiber-plants-ai-infrastructure-deal-would-boost-fiber-production-capacity-by-over-50-percent ;
https://www.corning.com/worldwide/en/about-us/news-events/news-releases/2026/03/corning-and-meta-celebrate-start-of-construction-on-cable-manufacturing-expansion-in-north-carolina-to-support-ai-buildout.html ;
https://www.corning.com/worldwide/en/about-us/news-events/news-releases/2026/06/amazon-announces-agreement-with-corning-to-boost-us-fiber-optics-manufacturing-creating-1000-advanced-manufacturing-jobs-in-north-carolina.html ;
https://247wallst.com/cards/corning-q3-2026-earnings-glw-01m5ygjxkpmss5xt8bhdwb8b4d ;
https://fourweekmba.com/ai-corning-optical-sales-jump-44-as-its-gen-ai-sales-double/ ;
https://www.crugroup.com/en/communities/thought-leadership/2026/optical-fibre-prices-rise-as-preform-availability-tightens/ ;
https://www.scmp.com/tech/tech-trends/article/3352907/how-nvidias-corning-pact-shines-light-chinas-dominant-role-global-fibre-supply ;
https://www.nasdaq.com/press-release/lumen-accelerates-multi-billion-dollar-network-expansion-meet-soaring-ai-demand-2025 ;
https://www.lumen.com/blog/en-us/ai-fundamentally-transforming-internets-physical-architecture ;
https://news.microsoft.com/source/features/ai/from-wisconsin-to-atlanta-microsoft-connects-datacenters-to-build-its-first-ai-superfactory/ ;
https://w.media/fujikura-to-triple-fiber-capacity-with-%c2%a5300bn-ai-push/ ;
https://thenextweb.com/news/fujikura-fibre-optic-cable-price-hike-data-centres ;
https://www.prysmian.com/en/media/press-releases/prysmian-to-exceed-2028-financial-targets-two-years-early-raises-2026-guidance-again-after-its-best-quarter-to-date ;
https://www.cobank.com/knowledge-exchange/ais-growing-pull-on-the-supply-chain-creates-challenges-for-broadband-operators ;
https://broadbandbreakfast.com/some-bead-winners-seeing-tight-fiber-market/ ;
https://www.lightreading.com/fttx/conexon-slows-some-builds-citing-severely-constrained-fiber-supply .
The two pages read are kept in `data/wp63_fiber/` (not in git).

### Money against power: the money tests together, beside the power shocks (WP62; 2026-12-19)

Result [E] / [I]: money shocks lean the call; power shocks decide it. WP58-WP61
each tested one part of our 2027-2028 money (GPU rents and the neoclouds,
cloud bookings, the labs' ability to pay, the big cloud buyers' cash flow),
and each moved the call by a few points. The risks behind them are linked
(weak AI returns would show in all four at once), so this test puts them
together. With no capex choice (the labs pay only what their plans allow,
Oracle builds at its guided pace, neocloud capex at its P10), our money falls
3.07 GW in 2027 and 7.33 GW in 2028 (7% and 16% of 43.08 and 46.00 GW).
Chips are then the limit in 78% and 98% of base runs (71% and 92% now), and
the reconciled chance goes from 46% to 49% (2027) and from 57% to 62%
(2028). If Alphabet, Amazon, Microsoft and Meta also hold free cash flow at
zero in 2028, 2028 money falls 10.68 GW (23%; reconciled 64%). If they start
in 2027, 2027 money falls 8.29 GW (19%) and the reconciled 2027 chance
reaches 56%: 2027 turns to chips. That free-cash-flow choice from 2027 is the
only money path that turns a year (alone it gives 52.5%). Beside it, each
named power shock lowers the reconciled chance by 4 to 38 points in 2027 and
by 2 to 41 points in 2028; each named money shortfall raises it by 1 to 7
points in 2027 and 1 to 5 points in 2028, and the combined money cases by up
to 10 and 8 points. The room: 2027 turns to chips if our 2027 money falls
4.17 GW (10%); 2028 turns to power only if our 2028 money rises 11.26 GW
(24%). In the base model no money rise flips either year: at 1.6 times our
money, chips are still the limit in 63% (2027) and 67% (2028) of runs,
because the physical ceilings bind. The call, the weights and the conviction
do not change.

| Money case | Test | Money cut 2027 / 2028, GW | Chips the limit, base runs 2027 / 2028 (71% / 92% now) | Reconciled 2027 / 2028 (46% / 57% now) | Move, points 2027 / 2028 | Idle power end-2028, change, GW |
|---|---|---|---|---|---|---|
| Oracle builds at its guided pace | WP61 | 0.74 / 0.89 | 73% / 93% | 46% / 58% | +1 / +1 | +0.8 |
| Bond and stock markets shut in 2027-2028 (median) | WP61 | 0.65 / 1.13 | 73% / 94% | 46% / 58% | +1 / +1 | +0.9 |
| Neocloud capex at its P10 after the rent turn | WP58 | 1.12 / 2.09 | 73% / 95% | 47% / 58% | +1 / +2 | +1.6 |
| Cloud bookings at the low end of the latest quarter's pace (2028) | WP59 | 0 / 0.97 | 71% / 93% | 46% / 58% | 0 / +1 | +0.5 |
| OpenAI and Anthropic pay only what their plans allow; hosts cut purchases (median) | WP60 | 1.71 / 4.82 | 75% / 97% | 47% / 60% | +1 / +4 | +3.5 |
| The labs fall short: P90 of the cut | WP60 | 2.45 / 6.61 | 77% / 98% | 48% / 62% | +2 / +5 | +5.0 |
| The four hold free cash flow at zero in 2028; Oracle at its pace | WP61 | 0 / 4.91 | 71% / 97% | 46% / 60% | 0 / +4 | +3.0 |
| The same choice from 2027 | WP61 | 6.08 / 4.91 | 86% / 97% | 52% / 60% | +7 / +4 | +5.9 |
| Upside: cloud bookings back at the 12-month pace (2028) | WP59 | 0 / -6.65 | 71% / 84% | 46% / 52% | 0 / -4 | -3.5 |
| Weak case, no capex choice: labs + Oracle + neoclouds (sum of units 3.6 / 7.8) | combined | 3.07 / 7.33 | 78% / 98% | 49% / 62% | +3 / +5 | +5.7 |
| Returns disappoint in 2028: the weak case + the four at zero free cash flow in 2028 (sum of units 3.6 / 12.7) | combined | 3.07 / 10.68 | 78% / 99% | 49% / 64% | +3 / +8 | +7.9 |
| Returns disappoint from 2027: the weak case + the four at zero free cash flow in 2027-2028 (sum of units 9.7 / 12.7) | combined | 8.29 / 10.68 | 91% / 99% | 56% / 64% | +10 / +8 | +10.9 |

| Power shock (stored, `supply/screen/out/shocks.json`) | Test | Power cut 2027 / 2028, GW | Reconciled 2027 (move, points) | Reconciled 2028 (move, points) |
|---|---|---|---|---|
| Jupiter slips a year | WP34 | 0.68 / 1.19 | 42% (-4) | 54% (-2) |
| Generator cover at half of load (mean) | WP34 | 2.6 / 3.4 | 32% (-14) | 50% (-7) |
| Rystad: moratoriums into 2028 | WP34 | 2.5 / 12.0 | 28% (-18) | 26% (-31) |
| SemiAnalysis moratorium count in 2027 | WP34 | 2.88 / 0 | 33% (-13) | 58% (+1)* |
| SemiAnalysis count + Jupiter + cover at half | WP34 | 6.16 / 4.59 | 17% (-29) | 49% (-8) |
| Full generator cover (P50; a tail case) | WP34 | 9.2 / 11.4 | 7% (-38) | 31% (-26) |
| Rystad + Jupiter + cover at half | WP34 | 5.78 / 16.59 | 13% (-32) | 16% (-41) |
| PJM states hold 2028 hookups to 1-in-10 | WP35 | 0 / 5.2 | 43% (-3)* | 44% (-13) |
| PJM hold + Jupiter + cover at half | WP35 | 3.28 / 9.79 | 26% (-20) | 33% (-24) |
| PJM hold + ERCOT pause, 2028 | WP35 | 0 / 10.0 | 40% (-6)* | 31% (-26) |
| Northern Virginia holds new hookups, 2027-2028 | WP42 | 1.2 / 2.51 | 39% (-7) | 52% (-5) |
| ERCOT pauses new grid load to the end of 2028 | WP12 | - / 4.8 | - | 45% (-12) |
| No new Texas power in 2028, pro rata | WP12 | - / 10.4 | - | 29% (-28) |

\* No cut in that year: the move comes through the install lag of the gap
model. The ranges in the result count only the shocks that cut the year. The
power moves are against the WP62 base (45.81% and 56.88%); the ladder's stored
base is 45.79% and 56.89%.

Method [E] (`supply/money/money_ladder.py`):
1. Units: the median case of each money test as a money factor on our chip
   path by year (the factor each test used; 1 - cut / total money where a
   test gives the cut), so each single reproduces its own test. Upside: cloud
   bookings back at the 12-month pace (WP59).
2. Combinations, buyer by buyer (medians). Each lab's median cut (WP60) is
   spread over its hosts by its purchases that year, scaled so the two labs
   sum to WP60's median for both. At Alphabet, Amazon, Microsoft and Meta the
   cut is the larger of the labs' cut there and the free-cash-flow cut (WP61
   company median) plus the labs' unpaid bill at that host, turned into GW at
   the host's cash capex (only where the free-cash-flow rule cuts at the
   median). At Oracle it is the larger of the labs' cut there and the
   guided-pace cut plus the unpaid bill (Oracle's outside money is capped, so
   a lower cash flow lowers its capex). At the neoclouds it is the larger of
   the labs' cut and the neocloud P10 cut (WP58). Other hosts take the labs'
   cut. Each lab's unpaid bill is its median bill x (1 - its median scaled
   coverage), as in WP61's link to WP60.
3. Each case runs through the heads of `model/chip_inputs_v4.py` and
   `model/gap_model_v4.py` on their own draws (common random numbers) under
   the five power paths of the reconciliation. The case replaces our chip
   path; the 'low', money x 1.3 and physical-ceiling chip paths keep their
   stored values (`recon/out/recon.json`), and the weights are kept.
4. Room: the money factor on our chip path (2027 alone or 2028 alone) at which
   the reconciled chance that chips are the limit crosses one half (bisection,
   14 steps, factors 0.6-1.6); the base model's flips are searched the same
   way.
5. The power ladder (`supply/screen/out/shocks.json`) and WP57's money-ample
   side (`chain/out/chain.json`) are read as stored.
The script writes only its own outputs and feeds no model.

Checks [E]:
- The script asserts that the base runs reproduce the saved chip inputs, the
  saved gap model and the stored worlds of the reconciliation, and that each
  single reproduces its own test's base chance within 0.2 points.
- The combined cuts are below the sums of their units (weak case 3.07 / 7.33
  GW against 3.57 / 7.80 GW), because the labs' cut and the Oracle and
  neocloud cuts fall on the same buyers. By buyer, the 2028 weak-case cut is
  neoclouds 2.09, Anthropic (direct) 1.53, Oracle 1.19, Amazon 1.00,
  Microsoft 0.47, OpenAI (direct) 0.44, Alphabet 0.39 and others 0.21 GW.
- The free-cash-flow choice from 2027 alone gives a reconciled 2027 chance of
  0.5248 in this re-run and 0.525 by WP61's line between our chip path and
  the 'low' path. Both are 52.5% to one decimal; this test shows 52% and WP61
  53%.

Bear case for this read [I]: (1) the combination uses medians, but in a real
downturn the units would come at their tails together. With the labs at P90,
the 2027 sum of units is 4.31 GW (2.45 + 0.74 + 1.12), past the 4.17 GW room,
so a joint tail could turn 2027 without a capex choice (the sum is an upper
bound); (2) the two sides are not like for like: the money side is medians of
tested cases, the power side is named scenarios (some of them tails, such as
full generator cover) and its combinations are upper bounds, so the ladder
shows reach, not probability; (3) a money case moves only our chip path; the
'low' path would fall too, so the moves toward chips are a little small; (4)
on the upside, cloud bookings back at the 12-month pace take the reconciled
2028 chance to 52% (59% of the 11.26 GW room); a 2028 capex guide well above
our path would turn 2028 to power, which is the money-ample world that we
weight at 45% (WP57).

Conviction: the call and its conviction do not change (high for 2026: power
is the limit; low for the direction in 2027; medium-low for 2028; low for
2029-2030). On this test: medium-high that money alone does not turn 2027 or
2028 unless Alphabet, Amazon, Microsoft and Meta choose free-cash-flow
discipline from 2027, which their signals so far run against; high that no
single named money signal turns 2028 toward power (it takes money about a
quarter above our path, close to the money-ample world that we already weight
at 45%).
Reading rule:
- Q4 2026 calls (late January to early February 2027), with WP61's reading
  rule: a guide that holds capex near operating cash flow after dividends is
  the one money signal that turns 2027 by itself (reconciled 52.5% for the
  choice alone, 56% with the weak case).
- The labs' own plans (from February 2027) and GPU rents (monthly) set the
  weak case. Each moves the reconciled 2027 chance by 2 points or less and the
  2028 chance by 5 points or less.
- For 2028 the money signal that matters is the upside: the 2028 capex guides
  (from the second half of 2027) and cloud bookings. Our 2028 money would have
  to rise 11.26 GW (24%) to make power the likelier limit; bookings back at
  the 12-month pace give 6.65 GW of it.
- Power stays the main test of both years: PJM's auction (about 22
  December), the EIA-860M (23 December) and the 2027 delivery counts (from
  March 2027) move the call more than any money signal except the 2027 capex
  choice.

Changes:
- New: `supply/money/inputs/money_ladder_inputs.json` (hand-kept: 9 units
  with their source paths, 3 combinations, the combination rule, the host map,
  the room search and the power-ladder and money-ample references),
  `supply/money/money_ladder.py`, and the outputs
  `supply/money/out/money_ladder.json` and `money_ladder.md`.
- `catalog/registry.json` (ws4c_ws21_money: title, record, count, source,
  gap and feeds). The catalog holds 46 assets in 274 files (was 270). Rent
  and audit: no output change. Dram not run (no memory, money or gap input
  moved).
- `docgen/gen_summary_report.py` and the report with its PDF: a ninth bullet
  in the token item of "Where we differ from the Street", and a
  money-against-power block with a chart after the funding block (section 1).
- Doc: main tab (sixty-sixth change log; a ninth bullet in the token item; a
  money-against-power paragraph, chart and three bullets after the WP34 shock
  ladder in the conviction section), database tab (the WP62 update; the
  ws4c_ws21_money row and its gap note; 274 files).

How to run: `python3 -I supply/money/money_ladder.py
supply/money/inputs/money_ladder_inputs.json supply/money/out` (about 3
minutes), then the catalog chain and the summary report with its PDF.

Sources: no new source. The units come from
`supply/credit/out/gpu_rent_check.json` (WP58),
`supply/money/out/backlog_check.json` (WP59), `lab_payer_check.json` (WP60)
and `funding_check.json` (WP61); the power ladder from
`supply/screen/out/shocks.json`; the base and the worlds from
`recon/out/recon.json` and `chain/out/chain.json`.

### Hyperscaler funding: can the five big cloud buyers pay for our 2027-2028 capex? (WP61; 2026-12-19)

Result [E] / [I]: the five big cloud buyers can pay for our 2027-2028 capex;
whether they choose to is the open question. Alphabet, Amazon, Microsoft,
Meta and Oracle buy 63% of the chips in our 2027 money view (27.3 of 43.1 GW
at P50) and about 60% in 2028. On our view their cash capex runs ahead of their
operating cash flow (1.18x in 2027 and 1.08x in 2028 at P50). After dividends
and the buybacks they keep, they need about $244B of outside money in 2027
(P10-P90 $171-318B) and $164B in 2028 ($48-273B): 22% and 14% of their cash
capex, against 32% of capex paid with new debt in the 12 months to June 2026
(FactSet). They raised about $370B of bonds and stock in 2026 against a 2026
need of about $113B, so they enter 2027 with about $465B of cash above
operating needs. With debt held to rating limits, the money they cannot raise
is nil in 2027 and 2028 at P50 (0.31 GW in 2027 at P90, all Oracle). With
bond and stock markets shut for both years, 0.65 GW goes unpaid in 2027 and
1.13 GW in 2028 (P90 1.02 and 2.46 GW): Oracle in 2027, Amazon and Oracle in
2028. The balance sheets do not cap chips. The risk is choice: if the four
investment-grade names pay for capex and dividends from operating cash flow
alone in 2028 and Oracle builds at its guided pace, our 2028 money falls 4.91
GW (11%) and the base chance that chips are the limit rises 4.3 points (92%
to 97%). If they do it in 2027 as well, our 2027 money falls 6.08 GW (14%)
and the 2027 chance rises 14.5 points (71% to 86%); in the reconciled view
the 2027 chance goes from 46% to about 53%, so the 2027 lean turns to chips.
In the base model no case flips a year.

| Company | Money GW 2027 / 2028 (P50) | Cash capex $B 2027 / 2028 | Operating cash flow $B 2027 / 2028 | Payouts $B 2027 / 2028 | Outside money needed $B 2027 / 2028 | Cash above floor, end 2026, $B | Net debt, end 2026, $B | Net debt / cash flow, end 2028 | Unpaid with markets shut $B 2027 / 2028 (P50; P90) |
|---|---|---|---|---|---|---|---|---|---|
| Alphabet | 9.13 / 9.19 | 319 / 332 | 246 / 279 | 16.4 / 17.6 | 90 / 70 | 231 | -135 | 0.09 | 0 / 0; 0 / 0 |
| Amazon | 6.58 / 6.67 | 308 / 319 | 231 / 262 | 0 / 0 | 76 / 55 | 98 | 35 | 0.64 | 0 / 33.0; 6.8 / 82.1 |
| Microsoft (capex 235 / 266 with finance leases) | 4.28 / 4.64 | 188 / 212 | 252 / 291 | 42.4 / 44.9 | -22 / -35 | 30 | -24 | net cash | 0 / 0; 0 / 0 |
| Meta | 4.82 / 4.98 | 200 / 212 | 151 / 168 | 8.7 / 9.1 | 58 / 53 | 97 | -9 | 0.47 | 0 / 0; 0 / 19.6 |
| Oracle | 2.48 / 2.35 | 100 / 100 | 66 / 85 | 6.9 / 7.2 | 41 / 22 | 9 | 116 | 1.92 | 25.6 / 15.3; 42.8 / 42.3 |
| The five | 27.29 / 27.83 | 1,116 / 1,171 | 947 / 1,086 | 75 / 79 | 244 / 164 | 465 | - | - | GW: 0.65 / 1.13; 1.02 / 2.46 |

| Case (base model) | Money cut 2027 / 2028, GW | Chips the limit, change 2027 / 2028 (points) | US chips 2028 P50, GW | Idle power end-2028 P50, GW | Reconciled 2027 (46% now) |
|---|---|---|---|---|---|
| Ability: cash flow, cash, debt to the rating limit, new stock (median) | 0 / 0 | 0 / 0 | 0 | 0 | 46% |
| Ability, P90 of the cut | 0.31 / 0 | +0.6 / 0 | 0 | +0.1 | 46% |
| Markets shut in 2027-2028 (median) | 0.65 / 1.13 | +1.3 / +1.2 | -0.7 | +0.9 | 46% |
| Markets shut, P90 of the cut | 1.02 / 2.46 | +2.0 / +2.4 | -1.5 | +1.8 | 47% |
| Oracle at its guided pace (median) | 0.74 / 0.89 | +1.5 / +0.9 | -0.6 | +0.7 | 46% |
| 2028: the four close half of their cash gap after payouts; Oracle at its pace | 0 / 2.89 | 0 / +2.8 | -1.8 | +1.7 | 46% |
| 2028: the four hold free cash flow at zero; Oracle at its pace | 0 / 4.91 | 0 / +4.3 | -3.1 | +3.0 | 46% |
| 2027 and 2028: the four hold free cash flow at zero; Oracle at its pace | 6.08 / 4.91 | +14.5 / +4.3 | -3.1 | +5.9 | 53% |

What was reported [F, secondary] (search text unless marked):
- Epoch AI [F] (page and chart data opened on 2026-12-19): the five's
  operating cash flow $602.8B and cash capex $411.6B in 2025; Q1 2026
  $157.9B and $148.4B; trend +23% and +70% a year; capex passes cash flow
  about Q3 2026 (Oracle already, Amazon now, Alphabet about Q1 2027, Meta
  about Q3 2027, Microsoft about Q3 2028).
- LSEG consensus (Reuters, July 2026): the five's operating cash flow up
  about $340B from 2025 to 2027 and capex up about $534B, so free cash flow
  near zero in 2027.
- S&P Global Ratings (27 Aug 2026, before the Q3 results): capex above $1.3T
  in 2027 for six hyperscalers (SpaceX included); negative free operating
  cash flow at all six in 2026 and 2027, recovery not before 2029; 2027
  capex Alphabet $357B, Amazon $319B, Microsoft $189B, Meta $164B, Oracle
  $95B. One summary says Microsoft stays free-cash-flow positive.
- Alphabet Q3 2026 (28 Oct): operating cash flow $42.3B (-13%) and $127.1B
  in nine months (+13%); capex $51.4B; free cash flow -$9.1B; no buybacks in
  2026 ($45.7B in 2025); cash and securities $265.1B; long-term debt
  $125.1B. Stock sale of $84.75B priced in early June 2026; a 100-year
  sterling bond in February.
- Amazon (Q3 2026 and bonds): twelve-month operating cash flow $168.3B
  (+29%), free cash flow -$42.4B; bonds of about $54B in March, CHF 2.82B in
  May, $24.9B in July and a $13B three-year convertible on 2 December.
- Microsoft (FY2026 and FQ1 FY2027): FY2026 operating cash flow $182.9B,
  cash capex $115.95B, free cash flow $67.0B; July-September 2026 operating
  cash flow $58.0B, cash capex $39.4B, free cash flow $18.6B, $10.2B
  returned; expects positive free cash flow in FY2027.
- Meta (Q3 2026 and raises): operating cash flow $32.8B, capex $34.9B, free
  cash flow -$2.1B; no buybacks in nine months; bonds of $25B (April) and $15B
  plus EUR 9B (November); stock of about $35-37.5B in November and a $60B
  at-the-market program from January 2027.
- Oracle (FQ2 FY2027 and its funding plan): operating cash flow $6.4B, capex
  $30.8B, free cash flow -$24.4B; FY2027 capex $90-95B gross, about $70B net;
  free cash flow about -$5B in the second half of FY2027, positive from the
  second half of FY2028; new outside capital through FY2030 limited to $20B;
  S&P BBB- since 9 July 2026.
- Raised in 2026: the five sold $326B of stock and bonds to late October (S&P
  Global); hyperscaler bonds above $370.7B by later in the year; FactSet: new
  debt paid for 32% of capex in the 12 months to June 2026.

Method [E] (`supply/money/funding_check.py`; 200,000 draws, seed 6161):
1. Capex by company and year = the money view's triangles
   (`supply/money/inputs/money_inputs.json`, capex_b) with the money view's
   structure (a common cycle factor, year persistence, company noise).
   Microsoft's capex includes finance leases; 75-80-85% of it is cash in the
   year.
2. Operating cash flow = our triangles by company and year (anchored on the
   2026 results, S&P Global's 2027 estimates and the LSEG consensus). A common
   factor per year loads 0.4 on the capex cycle (a year with more AI spend is
   also a year with more cloud revenue) and has weight 0.5 in each company's
   draw; company noise and the common factor carry 0.8 from 2027 into 2028;
   2026 is drawn on its own.
3. Need = cash capex + dividends + the buyback floor - operating cash flow.
4. Ability case: contracted stock and other funding first; then net debt up
   to the rating limit (net debt at most 0.75-1.0-1.5x operating cash flow
   for the AA-class names, 0.5-0.8-1.2x for Meta, 2.0-2.5-3.0x for Oracle)
   less the net debt already held; then the rest of the new stock; what is
   left is unfunded. Net debt carries from year to year.
5. Closed case: no new bonds or stock beyond what is contracted (Meta's 2027
   at-the-market $22.5B and Oracle's vendor financing); buybacks stop; the
   need is paid from cash above a floor (Alphabet 20-30-45, Amazon 25-35-50,
   Microsoft 20-30-40, Meta 10-20-30, Oracle 5-10-15 $B).
6. GW cut = the company's money GW x min(1, unfunded / cash capex). Oracle
   plan case: Oracle's money GW x max(0, capex - plan) / capex, with plan
   paces of 61-70-80 (2027) and 50-62-75 (2028) $B. Free-cash-flow cases: the
   four investment-grade names cut capex by share x max(0, cash capex +
   dividends - operating cash flow); Oracle at its guided pace.
7. Cases through the heads of `model/chip_inputs_v4.py` and
   `model/gap_model_v4.py` on common random numbers, after the script asserts
   that both reproduce the saved base (as in WP58-WP60).
8. Reconciled 2027: the WP57 grouping of `recon/out/recon.json`. Our chip
   path's US P50 falls by the case's 2027 change; under each power path the
   chance moves along the line from the 'ours' to the 'low' chip path (US
   P50 28.6 and 26.1 GW); the 'low' and money-ample paths and all weights are
   kept. Under our power path the line gives 86.2% against the gap model's
   85.7% for the 2027 case.
The script writes only its own outputs and feeds no model.

Checks [E]:
- S&P Global's 2027 capex for the five is $1,124B against our $1,116B
  (Microsoft on a cash basis); the mix differs (Alphabet $357B against $319B;
  Amazon $319B against $308B; Meta $164B against $200B; Oracle $95B against
  $100B). Its 2027 free cash flow: Alphabet -$82.7B (ours -$73B), Amazon
  -$60.1B (-$76B), Meta -$3.5B (-$49B).
- The July LSEG consensus for 2027: operating cash flow $942.8B (ours
  $947B), cash capex $945.6B (ours $1,116B, about $170B more), free cash
  flow -$2.8B (ours -$168B before payouts).
- Epoch AI's trend puts 2027 capex at 1.33x operating cash flow; ours is
  1.18x.
- WS21's 2028 operating cash flow for the big five is $950-1,050-1,150B;
  ours is $1,027-1,086-1,146B.
- 2026: a need of $113B (96-132) against about $370B raised, so about $257B
  of cash built.
- Microsoft's 2027 free cash flow is positive in all draws, as Microsoft
  guides for FY2027.
- Oracle's capex is above its guided pace in 99.5% (2027) and 96.5% (2028)
  of draws, by $30B and $38B at P50.
- WP60 link: OpenAI's 2028 shortfall ($58B, 58% of it with the five) and
  Anthropic's ($50B, 41%) take about $54B off the five's 2028 operating cash
  flow (Amazon $20.0B, Microsoft $14.0B, Oracle $12.6B, Alphabet $7.2B). The
  2028 need rises to $218B; the money they cannot raise stays nil at P50
  (0.77 GW at P90).

Bear case for this read [I]: (1) our cash-flow paths may be too high if AI
revenue lags; a 10% miss on the five's 2027 operating cash flow raises the
2027 need by about $95B, which does not change who can fund; (2) the choice:
after two years of negative free cash flow, boards may hold it near zero,
above all if returns on the 2026-2027 build disappoint; that takes 4.9 GW in
2028, and 6.1 GW in 2027 if it starts a year early; (3) leases and
partner-funded campuses move building costs off the balance sheet, while the
test counts the chips at cash; (4) a cut of Oracle below BBB- or a negative
outlook at Meta (AA-) makes the debt limits bind earlier; (5) the capex cut
falls on AI and other capex in proportion; a company that cuts AI first loses
more chips; (6) Oracle's guided pace is $30-38B below our medians; if
customer-provided hardware buys the difference outside Oracle's capex, the
Oracle plan case cuts no chips.

Conviction: the call and its conviction do not change (high for 2026: power
is the limit; low for the direction in 2027; medium-low for 2028; low for
2029-2030). On this check: high that the five can pay (with markets shut, 2.5
GW or less goes unpaid in each year at P90, and they pre-funded 2027 in 2026);
medium-low on whether they choose to. Holding free cash flow at zero in 2028
needs capex cuts that neither the companies' signals so far nor S&P Global
(no recovery in free cash flow before 2029) point to, but it is a real path
if returns on the 2026-2027 build disappoint. New signpost: the five's capex
guides, buybacks and bond and stock sales.
Reading rule:
- Q4 2026 calls (late January to early February 2027): 2027 capex guides at
  or above our modes (Alphabet $315B, Amazon $305B, Microsoft $235B with
  finance leases, Meta $200B) with buybacks still off support our view and
  its funding. A guide that holds capex near operating cash flow after
  dividends points to the 2027 choice case (6.1 GW; reconciled 2027 from 46%
  to about 53%).
- Issuance in the first half of 2027: our view needs about $244B of outside
  money in 2027. Use of Meta's $60B at-the-market program, more Alphabet
  stock or bonds, and Amazon's bond pace show the money arriving. A quiet
  half with no capex cut means cash on hand is paying, as the closed case
  allows.
- Oracle: capex in its third and fourth FY2027 quarters (about March and June
  2027) against its $61-71B a year pace. Oracle at its pace takes 0.7 GW off
  our 2027 money and 0.9 GW off 2028.
- Each 10 points taken off the money-ample weight adds 2.1 points to the
  reconciled 2028 chance that chips are the limit (WP57); we keep 45%.

Changes:
- New: `supply/money/inputs/funding_inputs.json` (hand-kept: capex basis,
  Microsoft's cash share of capex, operating cash flow paths and their links,
  dividends, buybacks and buyback floors, cash and debt at the end of 2026,
  cash floors, debt limits, new stock and other funding, Oracle's guided
  pace, the 2026 raises, the S&P Global, LSEG, Epoch AI and FactSet checks, 8
  cases, 10 observations and sources), `supply/money/funding_check.py`, and
  the outputs `supply/money/out/funding_check.json` and `funding_check.md`.
- `catalog/registry.json` (ws4c_ws21_money: title, record, count, source,
  gap and feeds). The catalog holds 46 assets in 270 files (was 266). Rent
  and audit: no output change. Dram not run (no memory, money or gap input
  moved).
- `docgen/gen_summary_report.py` and the report with its PDF: an eighth
  bullet in the token item of "Where we differ from the Street", and a
  funding block with a table after the lab payer block (section 1).
- Doc: main tab (sixty-fifth change log; an eighth bullet in the token item;
  a funding row in the signposts table; a funding block with a table in the
  market check), database tab (the WP61 update; the ws4c_ws21_money row and
  its gap note; 270 files).

How to run: `python3 -I supply/money/funding_check.py
supply/money/inputs/funding_inputs.json supply/money/out` (about 9
seconds), then the catalog chain and the summary report with its PDF.

Sources (search text [F, secondary]; Epoch AI [F]):
- [Epoch AI: hyperscaler capex against cash flow](https://epoch.ai/data-insights/hyperscaler-capex-vs-cash-flow) [F]
- [Reuters analysis via Euronext: free cash flow under pressure (LSEG consensus)](https://live.euronext.com/en/financial-news/analysis-ai-investment-boom-puts-big-techs-free-cash-flow-under-pressure)
- [S&P Global Ratings: AI infrastructure investment above $1.3T by 2027](https://press.spglobal.com/2026-08-27-AI-Infrastructure-Investment-To-Exceed-1-3-Trillion-By-2027,-S-P-Global-Ratings-Says)
- [Barchart: the S&P Global Ratings report](https://www.barchart.com/story/news/4202571/ai-infrastructure-investment-to-exceed-1-3-trillion-by-2027-sp-global-ratings-says)
- [Motley Fool: hyperscaler capex and cash flow](https://fool.com/investing/2026/09/06/hyperscalers-driving-ai-capex-cash-flow)
- [PPC Land: Alphabet's free cash flow](https://ppc.land/alphabets-free-cash-flow-drops-to-negative-9-1bn-despite-26-2bn-profit/)
- [FourWeekMBA: Alphabet's buybacks in 2026](https://fourweekmba.com/ai-google-parents-buybacks-hit-0-in-2026-as-capex-hits-51-4b/)
- [Neoteo: Alphabet's Q3 2026](https://www.neoteo.com/en/alphabets-q3-2026-results-search-and-cloud-grow-free-cash-flow-is-negative)
- [Let's Data Science: Alphabet's cash burn](https://letsdatascience.com/blog/google-cloud-doubled-alphabet-burned-9-billion-cash)
- [The Star: Alphabet's $84.75B stock sale](https://www.thestar.com.my/tech/tech-news/2026/06/03/alphabet-to-raise-8475-billion-in-upsized-equity-offering-to-fund-ai-ambitions)
- [The Next Web: Alphabet's equity offering](https://thenextweb.com/news/alphabet-just-raised-85-billion-for-ai-smashing-the-largest-equity-offering-in-history)
- [Fortune: big tech borrowing and century bonds](https://www.fortune.com/2026/03/07/big-tech-trillion-dollar-borrowing-ai-century-bonds)
- [Constellation Research: Amazon's Q3 cash flow](https://www.constellationr.com/insights/news/aws-q3-revenue-growth-surges-39-capex-stings-amazons-cash-flow)
- [Neoteo: Amazon's Q3 2026](https://www.neoteo.com/en/amazon-q3-2026-earnings-aws-grew-39-12-month-free-cash-flow-turned-negative)
- [Blofin: how Amazon finances the AI build](https://blofin.com/academy/education/amznx/how-amazon-is-financing-the-ai-build)
- [Yahoo Finance: Amazon's record bond](https://finance.yahoo.com/news/amazon-raises-54b-record-bond-144705950.html)
- [Bloomberg Law: Amazon's Swiss franc bond](https://news.bloomberglaw.com/capital-markets/amazon-sells-swiss-franc-bond-offering-in-record-six-parts-2)
- [Bloomberg Government: Amazon's convertible bond](https://news.bgov.com/capital-markets/amazon-com-raises-13-billion-in-convertible-bond-offering-2)
- [Microsoft: FQ1 FY2027 results](https://news.microsoft.com/source/2026/10/28/microsoft-announces-first-quarter-results-2/)
- [StockAnalysis: Microsoft's cash flow statement](https://stockanalysis.com/stocks/msft/financials/cash-flow-statement/)
- [Winbuzzer: Microsoft's free cash flow](https://winbuzzer.com/2026/10/29/microsofts-free-cash-flow-beats-forecasts-despite-ai-spending-xcxwbn/)
- [Zacks: Microsoft's Q1](https://www.zacks.com/stock/news/3018768/microsoft-q1-earnings-beat-estimates-as-cloud-accelerates)
- [investingLive: Microsoft's FY2027 capex and cash flow](https://investinglive.com/stocks/microsoft-sees-170bn-capex-in-fiscal-2027-but-says-it-will-stay-cash-flow-positive/)
- [Meta: Q3 2026 results (Morningstar)](https://www.morningstar.com/news/pr-newswire/20261021sf75627/meta-reports-third-quarter-2026-results)
- [Bloomberg Government: Meta's bond sale](https://news.bgov.com/capital-markets/meta-looks-to-raise-as-much-as-25-billion-with-jumbo-bond-sale)
- [PPC Land: Meta's euro bonds](https://ppc.land/meta-borrows-eur9bn-in-euros-at-up-to-6-4-until-2065/)
- [IFR: Meta's stock sales](https://www.ifre.com/equities/2505746/meta-sells-stock-that-doesnt-exist-in-us97.5bn-ai-funding-push)
- [Semafor: Meta's nonvoting shares](https://semafor.com/article/10/21/2026/meta-plans-nonvoting-shares-eyeing-more-stock-sales-to-fund-its-ai-dreams)
- [Oracle: equity and debt financing plan for 2026](https://investor.oracle.com/investor-news/news-details/2026/Oracle-announces-Equity-and-Debt-Financing-Plan-for-Calendar-Year-2026/)
- [Oracle: Q2 FY2027 results](https://investor.oracle.com/investor-news/news-details/2026/Oracle-announces-Strong-Q2-Results-beating-revenue-guidance-by-nearly-1-billion/default.aspx)
- [Motley Fool: Oracle's Q2 call](https://fool.com/investing/2026/12/15/5-things-oracle-revealed-on-its-q2-earnings-call)
- [Constellation Research: Oracle's Q2 free cash flow](https://www.constellationr.com/insights/news/oracles-q2-better-expected-negative-free-cash-flow-stings)
- [Axios: hyperscalers' stock and debt](https://axios.com/2026/10/29/ai-hyperscalers-stock-debt)
- [Crypto Briefing: big tech bond surge](https://cryptobriefing.com/big-tech-corporate-bond-surge-ai-investments/)
- [Tech Insider: hyperscaler bonds](https://tech-insider.org/?p=54154)
- [FactSet: hyperscalers tap external financing](https://insight.factset.com/hyperscalers-tap-external-financing-as-ai-capex-outruns-cash-flow)

### Lab payers: OpenAI's and Anthropic's compute bills against their plans (WP60; 2026-12-19)

Result [E] / [I]: the labs' own plans pay for most of our 2027 lab build and
for about three quarters of our 2028 lab build. On our money view 37-40% of
the chips bought in 2027-2028 serve OpenAI or Anthropic (WS18 shares; 37.4%
and 39.9% of the money GW at P50). Their compute bills grow 4.2x (OpenAI) and
4.5x (Anthropic) from 2026 to 2028, to about $224B and $191B; their plans grow
spend (revenue plus cash burn) 3.1x and 3.4x. Scaled so that each lab's 2026
bill is paid, the plans cover 0.91 (0.81-1.01) of the two labs' 2027 bill and
0.74 (0.64-0.85) of the 2028 bill (below 1 in 87% and in more than 99% of
draws). OpenAI is short in both years (0.76 and 0.74). Anthropic pays for 2027
(1.09; below 1 in 26% of draws) but not for 2028 (0.74): its plan takes burn
to about zero in 2028 while its own TPU purchases rise by more than half. If
the hosts cut purchases for the capacity the labs cannot pay for, our money
falls 1.7 GW in 2027 (4%) and 4.8 GW in 2028 (10%; P10-P90 2.6-6.6 GW). The
base chance that chips are the limit then rises 3.6 points in 2027 (71% to
75%) and 4.3 points in 2028 (92% to 97%), with 3.0 GW fewer US chips and 3.5
GW more idle power at the end of 2028 (P50). This supports money capping
chips (our base); it flips no year.

| Lab | Year | Purchases GW (P50) | Live GW (P50) | Bill $B (P10-P50-P90) | Plans can pay $B (P50) | Coverage, scaled to 2026 (P10-P90) | Revenue needed $B (plan) |
|---|---|---|---|---|---|---|---|
| OpenAI | 2026 | 5.8 | 4.6 | 47-53-60 | 60 | 1 (scaled) | - |
| OpenAI | 2027 | 8.2 | 10.8 | 119-131-144 | 113 | 0.76 (0.67-0.86) | 150 (105) |
| OpenAI | 2028 | 8.6 | 18.9 | 205-224-244 | 186 | 0.74 (0.62-0.86) | 252 (165) |
| Anthropic | 2026 | 4.9 | 3.4 | 38-42-46 | 50 | 1 (scaled) | - |
| Anthropic | 2027 | 7.9 | 9.1 | 96-105-114 | 135 | 1.09 (0.92-1.28) | 128 (140) |
| Anthropic | 2028 | 9.8 | 17.5 | 175-191-207 | 168 | 0.74 (0.59-0.92) | 278 (195) |
| Both labs | 2027 | 16.1 | - | 218-236-255 | 248 | 0.91 (0.81-1.01) | - |
| Both labs | 2028 | 18.3 | - | 386-414-444 | 354 | 0.74 (0.64-0.85) | - |

| Case (base model) | Money cut 2027 / 2028, GW | Chips the limit, change 2027 / 2028 (points) | US chips 2028 P50, GW | Idle power end-2028 P50, GW |
|---|---|---|---|---|
| Median cut (spend scaled to 2026) | 1.71 / 4.82 | +3.6 / +4.3 | -3.0 | +3.5 |
| Labs fall short: P90 of the cut | 2.45 / 6.61 | +5.3 / +5.3 | -4.1 | +5.0 |
| Labs at the good end: P10 of the cut | 1.00 / 2.55 | +2.0 / +2.5 | -1.6 | +1.8 |
| Median cut without the 2026 scaling | 0.98 / 2.70 | +2.0 / +2.6 | -1.7 | +1.9 |
| OpenAI raises no new money (burn at most $40B in 2027 and $25B in 2028) | 1.95 / 6.59 | +4.2 / +5.3 | -4.1 | +4.8 |
| Both labs raise more (burn at the top of its range: OpenAI $70B and $115B, Anthropic $60B and $45B) | 0.79 / 2.82 | +1.6 / +2.8 | -1.8 | +1.9 |

What was reported [F, secondary] (search text, reported January to December 2026):
- OpenAI, 2026 and the 2027 plan (The Information, through The Next Web and
  others, 1-3 Dec 2026): about $45B of cash burn in 2026, 80% above the $25B
  plan; 2026 revenue about $35B (raised about 16% during the year); 2027
  plan: revenue about $105B and burn about $40B; the IPO targeted for the
  first half of 2027.
- OpenAI, five-year plan (FT, September 2026): $278B of negative free cash
  flow over 2026-2030 (about $305B in May); revenue from $36B (2026) to $350B
  (2030); $856B of compute and infrastructure; the cash raised could run out
  by 2028 without a new round.
- OpenAI funding: $122B of committed capital closed on 31 Mar 2026 at $852B
  post-money; a revolving credit line of about $4.7B; a confidential IPO
  filing on 8 Jun 2026.
- OpenAI capacity: about 1.9 GW of compute at the end of 2025 (0.6 GW in
  2024); annual recurring revenue near $70B in late September 2026 (Axios),
  about $50B by the FT's count (8 Oct).
- Anthropic revenue: $16.3B in H1 2026 and $17B in Q3 ($11.5B in Q2); run
  rate above $65B at the end of July and about $81B at 31 Oct, with more than
  $100B expected by the end of 2026; an internal 2028 projection of
  $190-200B.
- Anthropic compute: 58% of revenue in Q3 2026 (48% in Q2): $10B in the
  quarter, $5.0B of it under short-term commitments at a higher unit cost.
- Anthropic commitments (amended S-1): about $895B of purchase commitments
  and leases; $69.8B due in the 12 months after 30 Sep 2026; $447.5B before
  the end of 2030; about $213.8B subject to termination rights or
  conditions; $125-150B more of Google TPU expected for 2028-2031 outside
  the table.
- Anthropic IPO: priced on 18 Nov 2026 at $83; $81.3B plus a $26B private
  placement (about $107B).
- Epoch AI [F] (WP55): Anthropic's compute and infrastructure spend grows
  about 4x a year, about $39B a year in Q3 2026; OpenAI's about 3x a year.

Method [E] (`supply/money/lab_payer_check.py`; 200,000 draws, seed 6060):
1. Purchases for a lab by host and year = the host's money GW (P50,
   `supply/money/out/money_balance.json`) x the lab's share of the host's
   chips (WS18 funder shares in `supply/chains/inputs/chains_inputs.json`,
   drawn; the 2027-2028 shares also for 2026). The labs' own chips ("OpenAI
   (direct)", "Anthropic (direct)") count in full.
2. Live GW in a year = live at the end of 2025 (OpenAI 1.6-1.9-2.4 GW,
   Anthropic 0.8-1.2-1.6 GW) + purchases two years before + the year
   before's purchases x 0.80-0.90-0.97 + the year's purchases x
   0.30-0.45-0.60.
3. Bill (cash) = rented live GW x the host's rent per GW-year (the WP59
   5-year contract values in `supply/money/out/backlog_check.json`;
   neoclouds, SpaceX/xAI and other hosts at CoreWeave's rate) x the vintage
   factor (the IT cost per facility GW of the purchase year over 2027's;
   capacity live before 2026 at the 2026 factor and a base host mix). For
   chips a lab buys itself, the cash part pays the price in the purchase
   year (`money_balance.json`, by platform) plus the hosting opex while live
   ($2.76B per GW-year at P50, WP58); the financed part (OpenAI 30-50-70%,
   Anthropic 0-15-30%) pays the 10%, 5-year break-even rent (price x CRF +
   opex) while live.
4. What a lab can pay = (revenue + cash burn) x the compute share of its
   cash spend (OpenAI 0.65-0.75-0.85, Anthropic 0.70-0.80-0.88), which
   drifts linearly to 2028 (OpenAI -0.05 to +0.08, Anthropic -0.08 to
   +0.06).
5. Coverage = what the lab can pay / the bill. Per draw each lab's spend is
   scaled so that its 2026 coverage is 1 (2026 was paid; the scale is 0.89
   for OpenAI and 0.84 for Anthropic at P50). With a fixed compute share the
   scaled coverage is the growth of the lab's spend over the growth of its
   bill: a growth test, free of the 2026 level errors.
6. Money link: the shortfall (bill - scaled spend) / the year's average
   cash cost per live GW = the excess live GW, capped at the year's
   purchases. The hosts cut that many GW of the lab's purchases in the same
   year, spread over hosts by the lab's purchases with each, x the host's
   pass-through (Oracle 0.6-0.8-1.0, neoclouds 0.5-0.7-0.9, Microsoft,
   Amazon and Alphabet 0.1-0.3-0.5, SpaceX/xAI 0.2-0.4-0.6, sovereign and
   other 0.3-0.5-0.7, the labs' own chips 1). 2027 first; then 2028 with the
   2027 excess removed. Money factor = 1 - cut / money GW (P50).
7. Cases through the heads of `model/chip_inputs_v4.py` and
   `model/gap_model_v4.py` on common random numbers, after the script
   asserts that both reproduce the saved base (as in WP58-WP59).
8. Signposts: the revenue each lab needs for a scaled coverage of 1 at its
   planned burn, and the burn it needs at its planned revenue.
The script writes only its own outputs and feeds no model.

Checks [E]:
- Anthropic's bill for the 12 months to September 2027 is $89B (82-97) on
  our view; the $69.8B of S-1 commitments due in that period is 78% of it,
  and short-term compute ($5.0B of its $10B Q3 compute bill) fits the rest.
- Epoch AI's $39B a year for Anthropic in Q3 2026 lies between our 2026 bill
  without the cash price of Anthropic's own chips ($25B) and our full 2026
  bill ($42B).
- OpenAI's 2026-2028 bill on our view is $408B (373-447); its plans can pay
  $358B (313-407). The bill is 48% of the FT's $856B of compute and
  infrastructure for 2026-2030.
- Capacity live before 2026 is kept through 2028 at the 2026 rent: $31B of
  the two labs' 2028 bill (7%).

Bear case for this read [I]: (1) the 2026 scaling assumes that 2026's ratio
of spend to our bill holds; if part of the 2026 gap is short-term compute
bought at a premium (half of Anthropic's Q3 compute), the scaling is too
harsh, and without it the 2028 cut is 2.7 GW, not 4.8 GW; (2) the plans are
reported second hand and change often: OpenAI raised its 2026 revenue about
16% during the year, and Anthropic's run rate rose from above $65B to about
$81B in three months; a repeat in 2027-2028 closes much of the gap; (3) new
money from the IPOs and private rounds funds burns above plan, although the
"both labs raise more" case still cuts 2.8 GW of 2028 money; (4) a host may
carry unpaid capacity idle or re-let it at lower rents (WP58) instead of
cutting purchases one for one; (5) the WS18 shares are set for 2027-2028,
and the bill moves one for one with them; (6) rents are WP59's contract
values, and discounts, prepayments or equity-for-compute terms change the
cash timing.

Conviction: the call and its conviction do not change (high for 2026: power
is the limit; low for the direction in 2027; medium-low for 2028; low for
2029-2030). On this check: low-medium. The direction (the labs' plans pay for
less than our 2028 lab build) holds in more than 99% of draws within the
plan ranges and in all six cases; the size (2.6-6.6 GW of 2028 money) does
not. New signpost: OpenAI's and Anthropic's revenue and cash burn (OpenAI's
IPO filing, targeted for the first half of 2027; Anthropic's first annual
report, by about the end of March 2027).
Reading rule:
- OpenAI, 2027: our money view needs about $150B of 2027 revenue at the
  planned $40B burn (plan about $105B), or a burn of about $93B at the
  planned revenue. Revenue on a path toward $150B, or a raise that funds a
  burn near $93B, pays for our OpenAI build; a burn held near $40B supports
  the cut (1.6 GW of money in 2027 and 1.8 GW in 2028 at P50).
- Anthropic, 2028: 2028 guidance near $278B, or a plan to burn about $84B
  in 2028, pays for our 2028 build; burn held near zero supports the cut
  (3.0 GW of 2028 money at P50).
- Each 10 points taken off the money-ample weight adds 2.1 points to the
  reconciled 2028 chance that chips are the limit (WP57). This test argues
  for less weight on the money-ample side; we keep 45% until the labs' 2027
  results show whether they beat their plans again.

Changes:
- New: `supply/money/inputs/lab_payer_inputs.json` (hand-kept: the labs'
  revenue and burn plans, compute shares, capacity at the end of 2025,
  timing, the host mix, the financed share of own chips, pass-through, 6
  cases, 4 checks, 9 observations and sources),
  `supply/money/lab_payer_check.py`, and the outputs
  `supply/money/out/lab_payer_check.json` and `lab_payer_check.md`.
- `catalog/registry.json` (ws4c_ws21_money: title, record, count, source,
  gap and feeds). The catalog holds 46 assets in 266 files (was 262). Rent
  and audit: no output change. Dram not run (no memory, money or gap input
  moved).
- `docgen/gen_summary_report.py` and the report with its PDF: a seventh
  bullet in the token item of "Where we differ from the Street", and a lab
  payer block with a table after the cloud backlog block (section 1).
- Doc: main tab (sixty-fourth change log; a seventh bullet in the token
  item; a lab payer row in the signposts table; a lab payer block with a
  table in the market check), database tab (the WP60 update; the
  ws4c_ws21_money row and its gap note; 266 files).

How to run: `python3 -I supply/money/lab_payer_check.py
supply/money/inputs/lab_payer_inputs.json supply/money/out` (about 7
seconds), then the catalog chain and the summary report with its PDF.

Sources (search text [F, secondary]; Epoch AI [F]):
- [The Next Web: OpenAI's 2026 cash burn](https://thenextweb.com/news/openai-cash-burn-45-billion-2026-the-information)
- [Dealroom: OpenAI's 2026 cash burn 80% above plan](https://dealroom.co/news/177750-openai-s-2026-cash-burn-hits-45b-80-above-plan/)
- [FourWeekMBA: OpenAI's 2026 cash burn about 1.8x its plan](https://fourweekmba.com/ai-openais-2026-cash-burn-seen-at-45b-about-1-8x-its-plan/)
- [TechNews: OpenAI's 2026 cash burn](https://finance.technews.tw/2026/12/03/openai-expects-to-burn-45bn-in-cash-this-year/)
- [Tom's Hardware: OpenAI's $278B cash burn through 2030](https://www.tomshardware.com/tech-industry/artificial-intelligence/openai-projections-point-to-a-massive-usd278-billion-cash-burn-through-2030-that-exceeds-the-national-budgets-of-indonesia-and-norway-usd856-billion-compute-tab-outpaces-tenfold-revenue-surge)
- [TechRepublic: OpenAI compute costs](https://www.techrepublic.com/article/news-openai-compute-costs-280-billion-cash-burn/)
- [Crypto Briefing: OpenAI's $278B cash burn](https://cryptobriefing.com/openai-projects-278b-cash-burn-through-2030/)
- [The Decoder: OpenAI's cash burn forecast](https://the-decoder.com/openai-adds-111-billion-to-its-cash-burn-forecast-as-ai-costs-spiral-beyond-projections/)
- [OpenAI: funding](https://openai.com/index/accelerating-the-next-phase-ai/)
- [Yahoo Finance: OpenAI closes its $122B round](https://finance.yahoo.com/markets/stocks/articles/openai-closes-122bn-funding-round-093126735.html)
- [TechCrunch: OpenAI files confidentially for an IPO](https://techcrunch.com/2026/06/08/following-anthropic-openai-files-confidentially-for-ipo/)
- [SiliconANGLE: OpenAI's capacity, 1.9 GW in 2025](https://siliconangle.com/2026/01/19/openai-reveals-data-center-capacity-tripled-1-9gw-2025/)
- [Yahoo Finance: OpenAI's capacity triples](https://finance.yahoo.com/news/openai-computing-capacity-triples-1-183801881.html)
- [Axios: OpenAI's ARR near $70B](https://axios.com/2026/09/29/scoop-openais-annual-recurring-revenue-nears-70b)
- [Bloomberg Law: OpenAI's annualized revenue near $50B (FT)](https://news.bloomberglaw.com/states-of-play/openais-annualized-revenue-nears-50-billion-ft-says)
- [Axios: Anthropic's run rate](https://axios.com/2026/08/17/anthropic-revenue-run-rate-ipo-openai)
- [Gulf News: Anthropic above a $100B pace](https://gulfnews.com/world/americas/anthropic-on-track-to-top-100-billion-revenue-pace-ahead-of-potential-ipo-1.500680887)
- [Stocktwits (Reuters): Anthropic's 2028 projection](https://stocktwits.com/news-articles/markets/equity/anthropic-reportedly-projects-up-to-200-b-in-2028-revenue-as-ipo-draws-near/cZo6sAZRJKn)
- [Yahoo Finance: Anthropic's IPO valuation and $190B](https://finance.yahoo.com/technology/ai/articles/anthropic-ipo-valuation-hinges-190b-180823607.html)
- [TechCrunch: Anthropic and the economics of compute](https://techcrunch.com/2026/11/03/anthropic-is-still-grappling-with-the-economics-of-compute/)
- [FourWeekMBA: Anthropic's compute bill, 48% of revenue](https://fourweekmba.com/ai-anthropic-runs-compute-as-one-pool-bill-is-48-of-revenue/)
- [FourWeekMBA: Anthropic's $895B of commitments](https://fourweekmba.com/ai-anthropics-895b-compute-commitments-69-8b-due-in-a-year/)
- [Bloomberg Law: Anthropic's IPO filing](https://news.bloomberglaw.com/financial-accounting/anthropic-ipo-filing-reveals-nearly-900-billion-in-future-debt)
- [Fortune: Anthropic's S-1 and its compute obligations](https://fortune.com/2026/10/26/anthropics-s-1-makes-clear-its-on-the-hook-for-billions-in-compute-its-customers-can-walk-at-any-time-2/)
- [Unite.AI: Anthropic's compute commitments](https://www.unite.ai/anthropic-details-long-term-compute-commitments-in-amended-ipo-filing/)
- [The Next Web: Anthropic's IPO prices at $83](https://thenextweb.com/news/anthropic-ipo-prices-83-share-1-5-trillion-record-raise)
- [Epoch AI: Anthropic's and OpenAI's compute spend growth](https://epoch.ai/data-insights/anthropic-openai-compute-spend-growth) [F]

### Contracted cloud backlog against our 2027-2028 money (WP59; 2026-12-18)

Result [E] / [I]: the cloud backlog supports our 2027-2028 money for the five
cloud sellers; it shows no shortfall so far. Microsoft, Alphabet, Amazon,
Oracle and CoreWeave held $2,587B of contracted backlog at their latest
quarter, up $1,262B in 12 months; about 69% of it is AI ($1,778B, P10-P90
1,732-1,825). At contract values from our own cluster costs ($68.3B per GW
for 5 years of Nvidia capacity, $39.8B for custom chips; $57.4B blended,
52.3-62.2), the AI backlog pays for 29.9 GW (27.4-32.9) on full contracts:
1.18x (1.06-1.33) the 25.4 GW that our money builds for these sellers under
contract in 2026-2027. So 4.6 GW (1.5-8.0) is already sold into 2028, 4.2 GW
of it at Oracle. Net adds fell to $130B in the latest quarter from $315B a
quarter over the year. Bookings sold 21.3 GW a year (19.5-23.5) over 12
months and 15.3 GW a year (14.1-16.9) in the latest quarter, against a
contracted 2028 build of 14.7 GW (32% of the 2028 money GW): flow k 1.45 and
1.05 (k below 1 in 31% of draws at the latest pace). At the latest pace the
chance that chips are the limit in 2028 moves -0.8 points (base model, base
92.4%; +1.0 at the P10 of that pace). Back at the 12-month pace it moves -8.5
points, with +3.5 GW of US chips; at the upper bound (the stock sold past
2026-2027 and a year of bookings all land in 2028), -6.6 points. So the risk
this test shows for 2028 is on the money-ample side. Microsoft is the weak
seller: its RPO was flat in the latest quarter, and it books about 0.8 GW a
year against a 2.8 GW contracted 2028 build.

| Seller | Backlog $B (as of 2026) | Change $B: 12 months / latest quarter | AI part $B (P50) | GW sold | Contracted build 2026 / 2027 / 2028 GW | GW booked a year: 12-month / latest quarter | Flow k 2028: latest quarter / 12-month |
|---|---|---|---|---|---|---|---|
| Microsoft | 677 (30 Sep) | +286 / -1 | 317 | 4.0 | 2.0 / 2.6 / 2.8 | 3.5 / 0.8 | 0.30 / 1.24 |
| Alphabet | 561 (30 Sep) | +406 / +47 | 399 | 8.6 | 2.6 / 4.1 / 4.1 | 8.3 / 4.6 | 1.12 / 2.03 |
| Amazon | 578 (30 Sep) | +378 / +82 | 381 | 6.6 | 2.9 / 4.0 / 4.0 | 6.1 / 5.5 | 1.38 / 1.53 |
| Oracle | 638 (30 Nov) | +115 / -26 | 549 | 8.7 | 2.2 / 2.4 / 2.3 | 2.1 / 2.5 | 1.11 / 0.92 |
| CoreWeave | 132.5 (30 Sep) | +77 / +28 | 133 | 2.0 | 1.2 / 1.5 / 1.5 | 1.3 / 1.9 | 1.27 / 0.88 |
| Five sellers | 2,587 | +1,262 / +130 | 1,778 | 29.9 | 10.9 / 14.5 / 14.7 | 21.3 / 15.3 | 1.05 / 1.45 |

What was reported [F, secondary]:
- Microsoft: commercial RPO $677B at 30 Sep 2026 (+73% y/y; weighted average
  duration 2.3 years), against $678B at 30 Jun 2026 (+84%). About 45% of the
  $625B at 31 Dec 2025 was OpenAI. Microsoft said that all of the June-quarter
  sequential growth came from customers outside frontier model companies, and
  that the large OpenAI contracts make backlog growth bumpy.
- Google Cloud: backlog $561B at 30 Sep 2026, from $514B at 30 Jun, $460B at
  31 Mar and $155B at 30 Sep 2025; just over 55% to be recognized within 24
  months; Cloud revenue $30.7B, about double a year earlier.
- AWS: backlog $578B at 30 Sep 2026 (weighted average remaining life 6.1
  years), from $496B at 30 Jun and about $200B a year earlier; AWS revenue
  $46.0B (+39%).
- Oracle: RPO $638B at 30 Nov 2026, down $26B in the quarter and up $115B in
  a year; $42B of new contracts in the quarter (Meta and Google named) against
  contracts removed under the November remote-access rule; 15% within 12
  months and another 39% in months 13-36.
- CoreWeave: backlog $132.5B at 30 Sep 2026, from $104.2B at 30 Jun and
  $55.6B a year earlier; more than half in contracts that start delivery by
  the end of 2026; revenue $3.66B (+168%).
- Oracle-OpenAI: about $300B over about five years for about 4.5 GW, with
  service from 2027 (about $60B a year).

Method [E] (`supply/money/backlog_check.py`; 200,000 draws, seed 20261219):
1. AI backlog per seller = the backlog a year ago x its AI share then + the
   12-month change x the AI share of the change (triangles by seller; for
   Microsoft 10-30% and 70-95%; CoreWeave 100%).
2. Contract value per facility GW over a term of T years = (IT cost per
   facility GW x CRF(10%, T) + opex per facility GW-year) x markup x T, by
   platform at the 2027 vintage, blended by each seller's 2027 mix in GW. IT
   cost from `supply/money/out/money_balance.json` (P50: Nvidia $31.4B,
   custom $13.9B, AMD $19.0B per facility GW); opex from
   `supply/credit/out/gpu_rent_check.json` ($2.76B per GW-year at P50);
   markup 1.05-1.25-1.40 over the 10%-funded break-even (anchors: Oracle-OpenAI
   at $13.3B per GW-year is 1.36x the 2026 break-even of WP58; the $4.00 GB300
   rate 1.35x; after a 20% fall 1.08x); terms 4-6 years (Amazon 5-7).
3. GW sold = AI backlog / contract value per GW (full-term equivalents).
   Microsoft's figure leaves out the neocloud capacity it rents to serve its
   backlog ($50-80B of contracts with Nscale, Nebius and IREN, from
   `supply/chains/inputs/chains_inputs.json`; about 1.0 GW), and its 12-month
   bookings drop the same amount.
4. Contracted build = money GW by buyer (P50, `money_balance.json`) x the
   contracted share of the seller's AI capacity (Microsoft 45-75%, Alphabet
   30-60%, Amazon 40-80%, Oracle and CoreWeave 90-100%). CoreWeave is also
   x its share of neocloud money (30-45%).
5. Bookings = the change in AI backlog + AI revenue recognized (Oracle's
   latest quarter: its $42B of new contracts x the AI share). GW booked a
   year at the 12-month pace and at the latest quarter x 4.
6. Flow k = GW booked a year / the 2028 contracted build (the main measure;
   what is booked in a year is delivered about a year later). Upper k = (the
   stock sold past the 2026-2027 build + one year of bookings) / the 2028
   build. Cases: the 2028 money ceiling x (1 + (k - 1) x the contracted 2028
   GW / the 2028 money GW), through the heads of `model/chip_inputs_v4.py`
   and `model/gap_model_v4.py` on common random numbers, after the script
   asserts that both reproduce the saved base. 2027 does not change (the
   stock already covers it).
7. Signpost: net backlog adds a quarter that keep bookings level with the
   2028 build = (the 2028 build / 4 x contract value per GW - AI revenue a
   quarter) / the AI share of the change.
The script writes only its own outputs and feeds no model.

Checks [E]: Oracle-OpenAI is $13.33B per GW-year, against $13.67B of revenue
per GW-year for 5-year Nvidia capacity at our P50 contract value. AI revenue
of about $48B a quarter (44-51) at about $11.5B per GW-year is 16.6 GW of
contracted AI capacity in service.

Bear case for this read [I]: (1) the AI shares, contracted shares and
contract values are ours, and each moves the GW figures by about 15-25%; a
10% error in contract value moves every GW figure by about 10%; (2) counted
as negative bookings, Oracle's contract removals cut the latest pace to 11.7
GW a year (k 0.80, below 1 in 99% of draws), so a second weak quarter at
Oracle and Microsoft would leave the 2028 build short of contracts; (3) older
contracts have fewer years left, so the stock understates the GW in service
under contract, while part of the stock pays for chips bought before 2026;
the two errors run in opposite directions; (4) a seller that books more than
its build (Alphabet, Amazon) may sell more of the same capacity rather than
build more, so k above 1 is an upper bound on extra money; (5) the test
covers 32% of the 2028 money GW: Meta, SpaceX/xAI, the labs' own chips,
sovereign buyers, other neoclouds and the sellers' own use are outside it.

Conviction: the call and its conviction do not change (high for 2026: power
is the limit; low for the direction in 2027; medium-low for 2028; low for
2029-2030). On this check: medium-low. New signpost: the five sellers' net
backlog adds a quarter, from the Q4 2026 results (Microsoft about late
January 2027, Alphabet and Amazon about early February, CoreWeave about late
February, Oracle about mid-March).
Reading rule:
- Net adds of about $188B a quarter across the five ($160-217B) keep bookings
  level with the 2028 contracted build. Two more quarters below about $160B
  support money short of the 2028 build (our base: money caps chips). Two
  quarters near $315B support the money-ample side, where power binds more
  often.
- Read Microsoft on its own (10% of the 2028 money GW). If its commercial RPO
  stays flat for two more quarters, its 2028 AI capex goes to its own use
  (Copilot, its own models) or falls short of our money.
- Each 10 points moved onto the money-ample weight takes about 2.1 points off
  the reconciled 2028 chance that chips are the limit (WP57); 2028 changes to
  power only at a money-ample weight of 78%, against 45% now.
- Rule of thumb: $100B of AI bookings pays for about 1.74 GW on full
  contracts; each $1 of Nvidia cluster capex sold to a third party needs
  about $2.18 of 5-year contracts.

Changes:
- New: `supply/money/inputs/backlog_inputs.json` (hand-kept: the five
  sellers' backlog by quarter, AI shares, AI revenue, contracted shares,
  terms, the contract-value markup, 4 cases, 6 observations and sources),
  `supply/money/backlog_check.py`, and the outputs
  `supply/money/out/backlog_check.json` and `backlog_check.md`.
- `catalog/registry.json` (ws4c_ws21_money: title, record, count, source,
  gap and feeds). The catalog holds 46 assets in 262 files (was 258). Rent
  and audit: no output change. Dram not run (no memory, money or gap input
  moved).
- `docgen/gen_summary_report.py` and the report with its PDF: a sixth bullet
  in the token item of "Where we differ from the Street", and a cloud backlog
  block with a table after the GPU rent block (section 1).
- Doc: main tab (sixty-third change log; a sixth bullet in the token item; a
  backlog row in the signposts table; a backlog block with a table in the
  market check), database tab (the WP59 update; the ws4c_ws21_money row and
  its gap note; 262 files).

How to run: `python3 -I supply/money/backlog_check.py
supply/money/inputs/backlog_inputs.json supply/money/out` (about 5 seconds),
then the catalog chain and the summary report with its PDF.

Sources (search text [F, secondary]):
- [Zacks: Microsoft Q1 FY2027](https://www.zacks.com/stock/news/3018768/microsoft-q1-earnings-beat-estimates-as-cloud-accelerates)
- [Redmond: Microsoft revenue, Azure and AI demand](https://redmondmag.com/articles/2026/10/30/microsoft-revenue-jumps-as-azure-and-ai-demand--fuel-growth.aspx)
- [24/7 Wall St.: Microsoft Q1 FY2027](https://247wallst.com/cards/microsoft-q1-2027-earnings-msft-01m6223bcjxyqzvby9cw8yzzqb)
- [Motley Fool: Microsoft's $678B under contract](https://fool.com/investing/2026/07/31/microsoft-has-678-billion-of-revenue-already-under)
- [Motley Fool: Microsoft Q4 FY2026 call transcript](https://www.fool.com/earnings/call-transcripts/2026/08/07/microsoft-msft-q4-2026-earnings-call-transcript/)
- [FourWeekMBA: Microsoft's $625B backlog, 45% from OpenAI](https://fourweekmba.com/microsofts-625b-commercial-backlog-45-from-openai/)
- [The Register: Microsoft Q2 FY2026](https://www.theregister.com/2026/01/29/microsoft_earnings_q2_2026/)
- [Zacks: Alphabet's $561B cloud backlog](https://www.zacks.com/stock/news/3037305/does-alphabet-s-561b-cloud-backlog-give-the-stock-revenue-visibility)
- [The Next Web: Google Cloud revenue doubles](https://thenextweb.com/news/google-cloud-revenue-doubles-q3-2026)
- [FourWeekMBA: Google Cloud $30.7B](https://fourweekmba.com/ai-google-cloud-revenue-doubles-to-30-7b-as-capex-hits-51-4b/)
- [9to5Google: Alphabet Q3 2026](https://9to5google.com/2026/10/28/alphabet-q3-2026-earnings/)
- [Crypto Briefing: Alphabet's $514B backlog](https://cryptobriefing.com/alphabet-cloud-backlog-514b-revenue-growth/)
- [Yahoo Finance: $460B](https://finance.yahoo.com/news/460-billion-reasons-buy-alphabet-152000022.html)
- [Constellation Research: Google Cloud backlog $155B](https://constellationr.com/insights/news/google-cloud-q3-revenue-surges-34-backlog-hits-155-billion)
- [GeekWire: AWS growth 39%](https://geekwire.com/2026/aws-growth-hits-39-its-fastest-in-nearly-five-years-as-amazon-misses-on-earnings/)
- [Datastudios: Amazon Q3 2026](https://www.datastudios.org/post/amazon-q3-2026-results-aws-39-percent-growth-46-billion-220-billion-capex)
- [BeInCrypto: AWS backlog $578B](https://beincrypto.com/aws-backlog-578-billion-sales-lag/)
- [FourWeekMBA: AWS backlog 3.6x a year of sales](https://fourweekmba.com/ai-aws-backlog-now-3-6x-a-year-of-aws-sales-up-from-1-6x/)
- [Crypto Briefing: Oracle backlog conversion](https://cryptobriefing.com/oracle-backlog-revenue-conversion-12-months/)
- [Stock Analysis: Oracle Q2 FY2027](https://stockanalysis.com/news/orcl-q2-fy2027-earnings-beat/)
- [Oracle: Q2 FY2027 results](https://investor.oracle.com/investor-news/news-details/2026/Oracle-announces-Strong-Q2-Results-beating-revenue-guidance-by-nearly-1-billion)
- [FourWeekMBA: Oracle's $664B backlog](https://fourweekmba.com/ai-oracles-664b-backlog-grew-4-8x-the-next-year-slice-1-9x/)
- [FourWeekMBA: CoreWeave backlog $132.5B](https://fourweekmba.com/ai-coreweave-tops-its-q3-guide-backlog-jumps-27-to-132-5b/)
- [Pulse 2.0: CoreWeave Q3 2026](https://pulse2.com/coreweave-record-q3-revenue-reaches-3-66-billion-as-backlog-grows-to-132-5-billion/)
- [Let's Data Science: CoreWeave Q3 2026](https://letsdatascience.com/news/coreweave-beats-q3-revenue-estimates-raises-2026-guidance-ba-f4170a31)
- [Benzinga: CoreWeave Q3 2025](https://benzinga.com/markets/earnings/25/11/48767436/coreweave-beats-q3-estimates-as-revenue-backlog-nearly-doubles)
- [Tom's Hardware: OpenAI-Oracle $300B, 4.5 GW](https://www.tomshardware.com/tech-industry/openai-signs-contract-to-buy-usd300-billion-worth-of-oracle-computing-power-over-the-next-five-years-company-needs-4-5-gigawatts-of-power-enough-to-power-four-million-homes)
- [SiliconANGLE: OpenAI and Oracle](https://siliconangle.com/2025/09/10/openai-oracle-strike-300b-cloud-computing-deal-power-ai/)

### GPU rents against a rented GB300's break-even (WP58; 2026-12-18)

Result [E] / [I]: the fall in Blackwell rents fits the call and moves it
little. At our 2026 cluster price ($26.9B per facility GW, about $71,600 per
GB300), a new GB300 earns its cost of capital at $2.75 an hour on backstopped
debt (5.9%, 5 years), $2.97 at the neocloud P50 rate (10%) and $3.42 at
CoreWeave's bond yield (17.9%). The 6-year rate before the fall ($4.00)
cleared all three. After a 20% fall ($3.20) the new GB300 misses its cost of
capital in 2% of draws on backstopped money, 24% at a neocloud's own cost of
capital and 88% at CoreWeave's bond yield; after 35% ($2.60), in 82%, 98% and
100%. Nvidia's floor ($2.36) covers the lender (debt service cover 1.06x on a
75% loan at 5.9% over 5 years) but not the owner. A buyer at 10% could pay
48% over our cluster price at $4.00, 11% at $3.20 and 17% less at $2.60.
Neocloud capex at its P10 in 2027 and 2028 moves the chance that chips are
the limit by +2.2 points in 2027 and +2.1 in 2028 (base model; base 71.2% and
92.4%); 20% lower moves it by +1.7 and +0.9. The 2027 vintage is not at risk
from the GB300 rent: at the chain's throughput (Rubin 2.4x a GB300's tokens
per MW) it clears 10% money unless the price per token falls more than 57%
from today's GB300 rate at $3.20 (50% at CoreWeave's yield).

What was reported [F, secondary]: B300 and GB300 contract prices fell about
10% month on month in November as new supply freed short-term contracts
(SemiAnalysis); multiyear rates for some leading Nvidia GPUs fell 20% or more
in a few weeks in late November (one inference-provider executive: 30-40%),
and most existing contracts keep their rates (The Information). Older chips
and token prices moved the other way: the Silicon Data H100 index was $3.19
an hour on 8 December ($2.88 on 24 October; $2.00 in December 2025), Nvidia
said on its Q3 FY2027 call that GPU rental prices are rising across
generations, and Google doubled its Gemini 4 Carbon and Argon API prices on
1 December as launch discounts ended. a16z: per-token prices fell 67% from May
to October 2026 while token spend rose 122-160%.

Method [E] (`supply/credit/gpu_rent_check.py`; 200,000 draws, seed
20261218): break-even rent per GB300-hour = (IT cost per facility GW x
CRF(rate, life) + running cost per facility GW-year) / (GB300 per facility GW
x 8,760 hours), with no value at the end of life and every contracted hour
billed. GB300 per facility GW = 1 GW / (1.4 kW x 1.9) = 375,940. IT cost =
Nvidia revenue per facility GW / Nvidia's share of cluster IT, from
`supply/money/inputs/money_inputs.json` (2026: 21.0 / 0.78 = $26.9B; 2027
$31.4B; 2028 $33.3B). Running cost at the modes, $2.69B per facility
GW-year: lease 1.23 (the credit inputs' $135 per kW of IT a month / PUE
1.32), power 0.56 (EIA industrial price $0.085 per kWh x load 0.75; Table
5.6.A, September 2026: US 9.52 cents, Texas 6.99, Virginia 9.86) and other
0.90. Draws: life 4-6 years, power price, load, other costs and the IT cost
(triangles); funding rates from the credit inputs (neocloud P50 10%, P90 16%;
backstopped DDTL 5.9%) and CoreWeave's bond yield (17.9%, WP22). Rent levels
apply the reported falls to the $4.00 6-year rate; nobody publishes the new
one. Money cases: the neocloud part of the money GW (9.7% in 2027 and 9.1% in
2028, P50, from `supply/money/out/money_balance.json`) cut by 20%, along its
P10 path (27% and 50%) and by 50%. The script runs the head of
`model/chip_inputs_v4.py` and `model/gap_model_v4.py` with the money factor
on common random numbers, after it asserts that both reproduce the saved
base. It writes only its own outputs and feeds no model.

Bear case for this read [I]: (1) one report and one executive carry the 20%
and 30-40% falls; SemiAnalysis's 10% is a monthly index figure; (2) the
running cost here is below the credit model's implied $3.84B per GW-year; at
that figure every break-even rises by $0.35 an hour, and the neocloud P50
break-even (draws) moves from $3.03 to about $3.38, above $3.20; (3) the H100
index and API list prices rose, so part of the Blackwell fall may be a supply
wave (new clusters and resold capacity that Chinese customers cancelled after
the US rules of 19 November), not a demand turn; (4) a buyer that paid less
than our cluster price, or that keeps a residual value, has a lower
break-even.

Conviction: the call and its conviction do not change (high for 2026: power
is the limit; low for the direction in 2027; medium-low for 2028; low for
2029-2030). On this check: medium on the break-evens, low on the rent level.
New signpost: GPU rents (Blackwell multiyear; H100 index), monthly.
Reading rule:
- 2027: the model has 5.9 GW of US chips waiting for power at the end of 2026
  and 3.5 GW at the end of 2027 (P50, credit model). As that stock gets
  power, rents should keep easing. Blackwell rents back above the $4.00
  6-year rate mean power is later than our 28.8 GW, or tokens are scarce
  (the money-ample side, WP57).
- 2028: multiyear GB300 rents below about $2.97 (the neocloud break-even at
  10%, 5 years) for two quarters push neocloud orders to backstopped deals
  and toward the P10 of our neocloud capex; that supports money capping chips.
- Nvidia: GPU rents are the price that funds Nvidia's price. The buyer's room
  over our cluster price at 10% fell from +48% at $4.00 to +11% at $3.20;
  below about $2.97 it is gone for the levered buyers (neoclouds and
  SpaceX/xAI, 16% of the 2028 money GW).

Changes:
- New: `supply/credit/inputs/gpu_rent_inputs.json` (hand-kept: 6
  observations, funding rates, running costs, rent levels, money cases and
  sources), `supply/credit/gpu_rent_check.py`, and the outputs
  `supply/credit/out/gpu_rent_check.json` and `gpu_rent_check.md`.
- `catalog/registry.json` (credit_market_check: title, record, count, paths,
  source, gap and feeds). The catalog holds 46 assets in 258 files (was 254).
  Rent and audit: no output change. Dram not run (no memory, money or gap
  input moved).
- `docgen/gen_summary_report.py` and the report with its PDF: a fifth bullet
  in the token item of "Where we differ from the Street", a GPU rent block
  with a table after the credit market check (section 1), and "and GPU
  rents" in the Nvidia row of "What to do, by position".
- Doc: main tab (sixty-second change log; a fifth bullet in the token item;
  "and GPU rents" in the Nvidia stance; a GPU rent row in the signposts
  table; a GPU rent block with a table in the market check), database tab
  (the WP58 update; the credit_market_check row and its gap note; 258 files).

How to run: `python3 -I supply/credit/gpu_rent_check.py
supply/credit/inputs/gpu_rent_inputs.json supply/credit/out` (about 4
seconds), then the catalog chain and the summary report with its PDF.

Sources (search text [F, secondary] unless marked):
- [Dealroom, SemiAnalysis data: Blackwell rents -10% in November](https://dealroom.co/news/179144-blackwell-gpu-rental-prices-fall-10-in-november-the-first-monthly-drop-a/)
- [Dealroom, The Information: multiyear rates -20%](https://dealroom.co/news/177299-nvidia-gpu-rental-rates-slide-20-as-servers-pile-up/)
- [AI Weekly](https://aiweekly.co/alerts/multiyear-nvidia-gpu-rental-rates-slide-20-as-servers-pile-up)
- [FourWeekMBA: 30-40% in weeks, one executive](https://fourweekmba.com/ai-nvidia-chip-rents-fell-30-40-in-weeks-one-executive-says/)
- [Gadget Review](https://www.gadgetreview.com/nvidia-gpu-rental-rates-drop-up-to-40-as-export-controls-disrupt-some-china-linked-capacity)
- [Silicon Data H100 index](https://www.silicondata.com/products/silicon-index/h100)
- [GPU Smith: H100 index methods](https://gpusmith.com/articles/en/h100-rental-price-index-methodology-comparison)
- [FourWeekMBA: H100 $2.88](https://fourweekmba.com/ai-nvidia-h100-rent-hits-2-88-an-hour-up-44-since-december/)
- [FourWeekMBA: Nvidia says GPU rents rose](https://fourweekmba.com/ai-nvidia-says-gpu-rents-rose-8-gpu-h100s-list-at-4-50-6-16/)
- [Crypto Briefing: a16z on token prices and spend](https://cryptobriefing.com/a16z-ai-token-spending-surges-prices-fall/)
- [Runtime Wire: a16z](https://runtimewire.com/article/a16z-token-prices-down-spend-up-rack-spread)
- [The Next Web: Gemini API prices double](https://thenextweb.com/news/gemini-api-prices-double-carbon-argon-flash)
- [Forkast: Gemini Flash prices from 1 January 2027](https://forkast.news/google-schedules-gemini-3-8-and-3-6-flash-api-price-increases-for-january-1-2027/)
- [EIA Electric Power Monthly, Table 5.6.A](https://www.eia.gov/electricity/monthly/epm_table_grapher.php?t=epmt_5_6_a) [F, page fetched]
The EIA page and the SemiAnalysis feed are kept in `data/wp58_eia/` and
`data/wp58_feeds/` (not in git).

### Scarce tokens against our money view: the 2028 call by money side (WP57; 2026-12-18)

Result [E] / [I]: scarce tokens are the best case against our view that
buyers fund less money for chips than the Street expects, and they matter most
in 2028. At the latest 4-6x a year, token demand outgrows the fleet in 2028 in
35-86% of draws (break-even 4.36x a year; at 4x on Epoch's trends, 47-74%).
In 2028 money, not the physical ceiling, caps chips: the money ceiling is
below the physical ceiling in 93% of draws (46.3 against 59.6 GW of global
chips, P50). So if scarce tokens bring the Street's money, the US gets
35.3-37.5 GW of chips instead of 29.1 GW, and Nvidia's 2028 rent is
$157-193B instead of $129-134B. The 2028 call still leans to chips: in the
reconciled view chips are the limit in 66% of runs when money caps chips and
in 46% when it is ample (57% blended). Power becomes the likelier 2028 limit
only if the money-ample worlds pass 78% (45% now; 2029: 88%; 2030: 73%). In
2027 the two sides give 50% and 41%. In the base model chips stay the 2028
limit even at the physical ceiling (65.5% of runs).

Method [E] (`chain/build_chain.py`, block "WP57"; no new draws): from
`recon/out/recon.json`, the chance that chips are the limit in each of the 20
worlds (`p_chips_bind_by_world`) and the reconciled weights (power: five
paths; chips: low 10%, ours 45%, money x 1.3 25%, at capacity 20%). The money
side groups the chip paths (money caps chips: low and ours; money is ample:
x 1.3 and at capacity); the power weights and the weights inside each side
stay. Break-even weight = (P_caps - 0.5) / (P_caps - P_ample). The token rows
come from the token balance (WP53) and the Epoch check (WP55); the money and
physical ceilings from `model/results/chip_inputs_v4.json`; Nvidia's rent by
world from `supply/rent/out/rent_balance.json`. Output:
`step8_tokens.money_link` in `chain/out/chain.json` and two lines in
`chain/out/chain_table.md`; no other output moves. The blended values equal
the reconciliation's in every year (the script asserts it for 2028).

Bear case for this read [I]: (1) token counts mix small and frontier models,
so 5x growth in tokens can come with flat spend (on OpenRouter, paid tokens
rose 52x in 2026 and paid spend 8.4x); (2) labs can ration scarce tokens and
raise prices without new capex; (3) the link from tokens to money is our
inference, so we do not change the weights on it.

Conviction: unchanged (high for 2026: power is the limit; low for the
direction in 2027; medium-low for 2028; low for 2029-2030). New signpost:
Google's and Microsoft's quarterly token counts. Growth of 5x a year or more
into mid-2027, with the four capex guides above $1,225B, moves weight to the
money-ample worlds; 3x or less leaves money as the cap.

Changes:
- `chain/build_chain.py`: the WP57 block, the `money_link` key under
  `step8_tokens`, a helper for half-up percentages and two lines in
  `chain/out/chain_table.md`.
- `catalog/registry.json` (chain_wafers_to_tokens: source and feeds).
  Catalog, rent and audit as before.
- `docgen/gen_summary_report.py` and the report with its PDF: a new item in
  "Where we differ from the Street" and one clause in the Nvidia row of
  "What to do, by position".
- Doc: main tab (sixty-first change log; a new item in "Where we differ from
  the Street"; one clause in the Nvidia row; a token-count row in the
  signposts table; a pointer paragraph in step 8), database tab (the update of
  2026-12-18).

How to run: `python3 -I chain/build_chain.py` (after the reconciliation,
`recon/build_recon.py`, if its inputs moved), then the catalog chain.

Sources: none new. The token counts are those of step 8:
- [Alphabet Q3 2026 release](https://www.sec.gov/Archives/edgar/data/0001652044/000165204426000080/googexhibit991q32026.htm)
- [Futurum on Microsoft's fiscal Q3 2026](https://futurumgroup.com/insights/microsoft-q3-fy-2026-earnings-show-cloud-growth-with-capacity-still-tight/)

### How much of the 2026 chip count is measured: Epoch AI's chip sales against the vendors' guides (WP56; 2026-12-18)

Result [F] / [E]: 57% of Epoch AI's 2026 count of non-China chip power
(8.15 of 14.25 GW) comes from vendors' reported quarters: Nvidia to calendar
Q3 2026 (70% of its year), and Google (34%), Amazon (35%) and AMD (28%) to
Q2. Our fill for the rest is at or a little under the latest guides.
Nvidia: our Q4 fill adds 10% in chip value on Q3, against about 14% implied
by the fiscal Q4 guide (+12% on fiscal Q3); 0.11 GW of chip power short.
Google: our second half is 1.98x the first in value (1.93x in chip power),
against 2.05-2.12x for Broadcom's XPU revenue (1.73-1.81x for all its AI
revenue); 0.06-0.14 GW short. AMD: 50% more MI450s than our fill (170,000 in
the second half) would add 0.2 GW. At the guides, Epoch's count gives
27.4-27.5 GW of facility power. That is our P10 (27.5); our P50 of 29.7 GW
is 8% above it, and chips outside Epoch's six makers (Meta, Microsoft,
OpenAI and Intel accelerators) fill part of the difference. Epoch's data,
downloaded again on 18 December, give the same rollup as the committed one
(0 differences).

Method [E] (`chain/build_chain.py`, block "WP56"; no new draws): measured
quarters are the ones not in `filled_cells_2026` of
`supply/accelerators/out/epoch_rollup.json`. Nvidia: calendar Q3 = July
(fiscal Q2) + August-September (fiscal Q3); calendar Q4 = October (fiscal
Q3) + November-December (fiscal Q4); fiscal Q3 on Q2 from Epoch's calendar
growth (1.196). Google: calendar halves from Broadcom's fiscal quarters by
month; our sources do not split fiscal Q2 and Q3 FY2026, so an even split and
a steady growth rate bound them; XPU share 60% in fiscal Q1-Q2, 75% in
fiscal Q4 and Q1 FY2027, the midpoint in Q3. Chip power short = the fill's
chip power x (guide growth / fill value growth - 1). Output:
`checks.epoch_measured_2026` in `chain/out/chain.json` and one line in
`chain/out/chain_table.md`; no other output moves.

Bear case for this read [I]: (1) Epoch's chip cost and Broadcom's revenue
are dollars, so a richer mix (TPU v7, Rubin) lifts value faster than chip
power, and the test overstates the shortfall; (2) Broadcom's XPU revenue
includes customers other than Google; (3) Amazon has no revenue test in our
sources.

Conviction: unchanged (high for 2026: power stays the limit, because at the
guided count US chips, about 20.6 GW of facility power, still exceed the
14.7 GW of power switched on; a lower count only means fewer idle chips at
year end and a smaller backlog carried into 2027; low for the direction in
2027; medium-low for 2028; low for 2029-2030).

Changes:
- `chain/build_chain.py`: the WP56 block, the `epoch_measured_2026` key under
  `checks` and one line in `chain/out/chain_table.md`.
- `chain/inputs/chain_inputs.json`: `vendor_revenue.q4_2026_check` and two
  sources (26 in all).
- `catalog/registry.json` (chain_wafers_to_tokens). Catalog, rent and audit
  as before.
- `docgen/gen_summary_report.py` and the report with its PDF: one sentence in
  the "Holds." bullet.
- Doc: main tab (sixtieth change log; a measured-share paragraph in step 3),
  database tab (the chain row, 26 sources, and the update of 2026-12-18).

How to run: to test for a new Epoch vintage,
`bash supply/accelerators/fetch_epoch_chips.sh data/<new dir>` and
`python3 -I supply/accelerators/epoch_units.py data/<new dir> supply/accelerators/inputs/epoch_fill_assumptions.json <scratch out>`,
then compare with `supply/accelerators/out/epoch_rollup.json`; then
`python3 -I chain/build_chain.py` and the catalog chain.

Sources:
- [Epoch AI: Data on AI chip sales](https://epoch.ai/data/ai-chip-sales)
- [Futurum on Broadcom's fiscal Q4 FY2026](https://futurumgroup.com/insights/broadcom-raises-fy-2027-ai-guidance-to-125-billion-as-xpus-take-share/)
- [Constellation Research on AMD's Q3 2026](https://www.constellationr.com/insights/news/amd-q3-shines-data-center-revenue-nearly-doubles)

### Outside check of the token capacity: Epoch AI's chips sold (WP55; 2026-12-18)

Result [F] / [E]: Epoch AI's December data on AI chips sold confirm our 2026
token capacity growth and, if anything, bring the shortfall of WP53 forward.
Epoch's inference capacity of chips sold to date grew 4.6x from Q2 2025 to
Q2 2026 (4.2-5.1x); our capacity at benchmark grows 4.83x from 2025 to 2026
(4.14-5.98x). For 2027 we assume a Rubin step-up (4.48x, 3.50-5.74x). If
capacity instead grows on Epoch's trends (its Q2 2026 additions carried
forward at 3.2x a year for inference capacity, or 2.5x for compute as a low
case), the fleet absorbs 4.08x (inference trend) or 3.48x (compute trend) a
year through 2028, against 4.36x in our base; at 4x a year it runs short in
2028 in 47% or 74% of draws, against 35%. Two-year capacity growth 2026-2028:
ours 12.63x, Epoch inference trend 11.21x, compute trend 8.15x.

Facts [F] (Epoch AI pages opened in full on 18 December 2026):
- Inference capacity (published 18 November 2026): agentic inference capacity
  (Inference Performance Index, GB300 equivalents) of chips sold to date grew
  4.6x against 2.6x for peak 8-bit compute; chips sold in Q2 2026 added 3.3x
  the capacity of those sold in Q2 2025, so Epoch expects growth to slow;
  fitted growth of additions 3.2x a year (inference) and 2.1x (compute);
  Blackwell families 74% of the added capacity.
- Compute additions (29 October 2026): the computing capacity of AI chips
  sold each quarter rose from 0.8 million H100e (Q1 2024) to 6.3 million
  (Q2 2026); trend 2.5x a year (2.3-2.7x); year-on-year growth of quarterly
  additions fell from 2.8x to 2.2x; no Rubin sales by Nvidia's quarter to
  July 2026.
- Build times (14 December 2026): 65 large AI campuses started since 2022
  (54 in the US) took a median of 31 months from first construction to
  100 MW of IT power; 41% came in a year or more off the median; the fastest
  reused existing buildings.
- Lab spend (18 November 2026): Anthropic's compute and infrastructure spend
  grows about 4x a year, about $39 billion a year in Q3 2026 (from its S-1);
  OpenAI's has roughly tripled each year.

Method [E] (`chain/build_chain.py`, block "WP55: outside check"; no new
draws, so no other output moves): Epoch's cumulative capacity by quarter
(Q2 2025-Q2 2026) gives its last quarterly addition; additions grow at the
fitted rate a year (quarterly factor = rate^0.25); cumulative growth to
Q2 2027 and Q2 2028 replaces our capacity growth after 2026 (mid-year to
mid-year against our year averages); our 2026 capacity, use factors and 2026
tokens stay. Break-even growth and P(short) as in WP53. Output:
`step8_tokens.epoch_check` in `chain/out/chain.json` and one line in
`chain/out/chain_table.md`.

Bear case for this read [I]: (1) Epoch's index weights long-context agentic
work; our benchmark is a mix, so the two growth rates need not match;
(2) Epoch counts chips sold, with no install lag or retirements; (3) Rubin
may lift tokens per MW more than our 2.8x step for new chips (CoreWeave
claims 10x against Blackwell), which would push the shortfall back, not
forward.

Conviction: unchanged (high for 2026; low for the direction in 2027;
medium-low for 2028; low for 2029-2030).

Changes:
- `chain/build_chain.py`: the outside check block, the `epoch_check` key and
  one line in `chain/out/chain_table.md`; no other output changes.
- `chain/inputs/chain_inputs.json`: `tokens.epoch_inference_capacity` and two
  sources (24 in all).
- `catalog/registry.json` (chain_wafers_to_tokens). Catalog, rent and audit
  as before.
- `docgen/gen_summary_report.py` and the report with its PDF: one sentence in
  the token bullet.
- Doc: main tab (fifty-ninth change log; an outside check and a spend check
  in step 8; build times in step 7; the Bottom line's Demand bullet gains the
  token balance), database tab (the chain row, 24
  sources, and the update of 2026-12-18).

How to run: `python3 -I chain/build_chain.py`; then the catalog chain.

Sources:
- [Epoch AI: Agentic inference capacity grew 4.6x in a year](https://epoch.ai/data-insights/agentic-inference-capacity-growth)
- [Epoch AI: New global AI computing capacity is doubling every 9 months](https://epoch.ai/data-insights/ai-computing-capacity-additions-doubling)
- [Epoch AI: Large AI data centers reach 100 MW in a median of 2.5 years](https://epoch.ai/data-insights/ai-data-center-build-times)
- [Epoch AI: Anthropic's compute spending is increasing by 4x per year](https://epoch.ai/data-insights/anthropic-openai-compute-spend-growth)

### Token balance and China's HBM limit (WP53; 2026-12-18)

Result [E] / [I]: a new test in step 8 of the chip chain asks how fast token
demand can grow before the fleet runs short, even if every chip ran at
Google's use level. The fleet absorbs demand growth of 6.6x a year through
2027 (4.2-13.4x), 4.4x through 2028 (3.4-6.4x), 3.3x through 2029 (2.7-4.3x)
and 2.8x through 2030 (2.4-3.5x). At 4x a year it runs short in 2029 (82% of
draws; 35% in 2028); at 5x in 2028 (69%); at 6x in 2028 (86%; 42% already in
2027); at 3x in 2030 (65%); at 2x not by 2030. The latest counts grow 4-6x a
year (WP52), so tokens stay scarce in 2028-2029: buyers want more chips than
the fleet holds, and token prices hold, which backs the money side of the
2028 outlooks [I]. Separately, memory caps China's move to local chips:
Chinese HBM3E covers about 800,000 accelerators against Huawei's target of
about 2 million for 2027 [F].

Facts [F] (Tom's Hardware page opened in full on 18 December 2026): Huawei
aims to double its AI chip deliveries in 2027 to about 2 million; Morgan
Stanley estimates that Chinese HBM3E output (CXMT and others) covers only
about 800,000 accelerators; Huawei asks customers to bring their own HBM and
offers HBM2 or HBM2E (or LPDDR5) on some products. We use only these supply
facts of the page.

Method [E] (`chain/build_chain.py`, block "WP53: token balance"; no new
draws, so no other output moves):
- Demand in a year = the tokens the fleet serves in 2026 at today's use x
  g^(year - 2026), for g = 2, 3, 4, 5 and 6.
- The most the fleet can serve = its benchmark capacity that year x the
  larger of our use factor that year (0.19-0.22 at P50 in 2027-2030) and
  Google's 2026 use factor (0.256 at P50; 0.18-0.38), per draw.
- Short when demand > the most. Break-even growth = (the most / 2026
  tokens)^(1 / (year - 2026)). Output: `step8_tokens.token_balance` in
  `chain/out/chain.json` (break-even growth, the chance of a shortfall by
  year and g, demand over the most, the use factor needed) and one line in
  `chain/out/chain_table.md`.

Bear case for this read [I]: (1) the counts mix small and frontier models,
and our capacity is in frontier-model tokens; Google's use factor carries
its own mix, but a faster move to small or distilled models gives the fleet
more room; (2) the growth rates are slowing (Google's all-surface count:
49x, then 6.7x; Microsoft about 2.9x a year), and at 3x a year or less the
fleet does not run short before 2030 (P50); (3) a 2026 start where demand
already exceeds today's use would bring the shortfall forward, and one where
the fleet idles would push it back.

Conviction: unchanged (high for 2026; low for the direction in 2027;
medium-low for 2028; low for 2029-2030).

Changes:
- `chain/build_chain.py`: the token balance block, the `token_balance` key
  and one line in `chain/out/chain_table.md`; no other output changes.
- `chain/inputs/chain_inputs.json`: one source, Tom's Hardware on Huawei's
  HBM limit (22 in all).
- `catalog/registry.json` (chain_wafers_to_tokens). Catalog: 46 assets in
  254 files, problems 0. Rent and audit unchanged.
- `docgen/gen_summary_report.py` and the report with its PDF: the token and
  revenue bullets (console errors 0).
- Doc: main tab (rev 1065: fifty-eighth change log, a token balance
  paragraph and chart in step 8 (break-even growth by year, P50 with
  P10-P90, against the latest 4-6x; the chance of a shortfall at 4x and 6x),
  a China HBM paragraph after step 5; `docgen/check_call_table.py`: bad 0),
  database tab (rev 191: the chain row and the update of 2026-12-18).

How to run: `python3 -I chain/build_chain.py` (under a second); then the
catalog chain. No gap-model run.

Sources:
[Tom's Hardware: China's Huawei asks customers to bring their own HBM memory (18 December 2026)](https://www.tomshardware.com/tech-industry/semiconductors/chinas-huawei-asks-customers-to-bring-their-own-hbm-memory-as-nvidia-pauses-shipments-targets-2-million-ai-chip-deliveries-but-chinas-homegrown-hbm3e-production-only-enough-for-800-000)

### Demand signals: ByteDance tokens, Chinese budgets and phones (WP52; 2026-12-18)

Result [I]: three TrendForce items (2-18 December) test the demand side and
change no number. (1) Token demand keeps pace with the fleet in 2027: the
latest counts grow 4-6x a year (Google's API 4.0x in October 2026;
ByteDance's Doubao 6x in December 2026), against our fleet output growth of
4.9x in 2027 (3.8-6.3x) and 3.1x in 2028. So the 4x-a-year case in step 8 is
the live one for 2028: the fleet runs short and token prices hold, which
helps buyers fund the 2028 outlooks. (2) China's move away from Nvidia is
small against Nvidia's outlook: Tencent's whole 2027 Nvidia budget (at least
RMB 30 billion, about $4.2B) is about 0.6% of the $671B outlook in step 5,
and the part that may move is about 0.3%; our chip count is non-China. (3)
Weak phones do not end the 2027 DRAM shortage: our 2027 mobile DRAM bits
already fall 3% at P50, and a 10% fall moves the 2027 standard DRAM balance
only from -2.5% to -1.0% at P50.

Facts [F] (TrendForce pages opened in full on 18 December 2026):
- ByteDance (18 December, citing The Paper, the South China Morning Post and
  Commercial Times): Doubao models process 400 trillion tokens a day, up
  sixfold year on year (about 12.2 quadrillion a month); the large-model
  business passed RMB 50 billion of annual recurring revenue by the end of
  November; Volcano Engine reports a compute shortage, gives GPUs to training
  and model-as-a-service first and has largely stopped new GPU rental orders;
  video generation is 1.4% of ByteDance's inference tokens and runs on
  repurposed chips designed five years ago, without HBM (about $30 a chip).
- Chinese clouds' 2027 Nvidia budgets (2 December, citing reports): Tencent
  planned at least RMB 30 billion (US$4.2 billion) for Nvidia chips in 2027 and
  may move up to half of its budget for buying and renting them to Chinese
  suppliers; Alibaba's planned Nvidia spending is larger and moves the same
  way (T-Head); ByteDance's own chips may meet nearly half of its 2027 needs;
  DeepSeek reserved 160,000 Huawei accelerators. We use only the budget facts
  of this page.
- Smartphones (17 December): 3Q26 production 263 million units, down about
  4.5% QoQ and 19.9% YoY, as low-cost memory stock ran out and contract prices
  kept rising; 2026 production 1.06-1.08 billion units; in 2027, DRAM prices
  that may keep rising through 1H27 push phone prices up in every segment.

Method [E]: the ByteDance count is a demand check in
`chain/inputs/chain_inputs.json` (`tokens.demand.bytedance_doubao_per_day`);
`chain/build_chain.py` writes its growth and monthly volume to
`step8_tokens.demand_checks` and reads nothing else from it (China is outside
our basis). The budget shift is a source of the chain (step 5 context, no
number read). The phone facts are in `supply/dram/inputs/memory_signals.json`
(`phones`); `supply/dram/signals_check.py` (test 7) checks that our 2027
mobile DRAM bit demand falls at P50 and that a 10% mobile fall still leaves
the 2027 standard DRAM balance short at P50. The balance after a deeper fall
is (1 + balance) x demand / (demand - cut) - 1 at P50, with the cut = the
mobile share of 2026 bits (25%) x the extra fall.

Bear case for these reads [I]: (1) the growth rates are slowing (Google's
all-surface count grew 49x to May 2025 and 6.7x to May 2026; Microsoft's is
about 2.9x a year), and ByteDance is one Chinese firm, outside our basis;
cheaper models can cut tokens per task; (2) if US curbs cut China off fully,
most of the Chinese budgets move to local chips, and Alibaba's larger budget
is not given; (3) a deeper phone fall plus PC weakness and inventory sales by
Chinese buyers could take 2027 DRAM to balance, and server demand (+33% at
P50) carries 2027.

Conviction: unchanged (high for 2026; low for the direction in 2027;
medium-low for 2028; low for 2029-2030).

Changes:
- `chain/inputs/chain_inputs.json`: the ByteDance demand check and two
  sources (21 in all).
- `chain/build_chain.py`: two ByteDance keys in `step8_tokens.demand_checks`
  and the demand line of `chain/out/chain_table.md`; no other output changes.
- `supply/dram/inputs/memory_signals.json`: the `phones` item and one source
  (12 in all).
- `supply/dram/signals_check.py`: test 7 (two checks), the `phones` key and
  a verdict line; checks 10 of 10 pass; the earlier outputs do not change.
- `catalog/registry.json` (memory_street_check, chain_wafers_to_tokens).
  Catalog: 46 assets in 254 files, problems 0. Rent and audit unchanged.
- `docgen/gen_summary_report.py` and the report with its PDF: the revenue,
  token and DRAM-signal bullets (console errors 0).
- Doc: main tab (rev 1062: fifty-seventh change log, a demand check in step 8
  of the chip chain, the China budget paragraph after step 5, the phone
  sentence in the memory bullet; `docgen/check_call_table.py`: bad 0), supply
  tab (rev 783: a memory paragraph), database tab (rev 189: two rows and the
  update of 2026-12-18).

How to run: `python3 -I chain/build_chain.py` (under a second) and
`python3 -I supply/dram/signals_check.py
supply/dram/inputs/memory_signals.json supply/dram/out` (a few seconds); then
the catalog chain. No gap-model run.

Sources:
[TrendForce: ByteDance reportedly runs AI video models on 5-year-old chips; video accounts for just 1.4% of inference tokens (18 December 2026)](https://www.trendforce.com/news/2026/12/18/news-bytedance-reportedly-runs-ai-video-models-on-five-year-old-chips-says-video-accounts-for-just-1-4-of-inference-tokens/)
[TrendForce: Tencent, Alibaba, ByteDance reportedly shift 2027 NVIDIA budgets toward domestic chips (2 December 2026)](https://www.trendforce.com/news/2026/12/02/news-tencent-alibaba-bytedance-reportedly-shift-2027-nvidia-budgets-toward-domestic-ai-chips-as-u-s-curbs-tighten/)
[TrendForce: global smartphone production falls 19.9% YoY in 3Q26 amid soaring memory prices (17 December 2026)](https://www.trendforce.com/presscenter/news/20261217-13359.html)

### Capacitors, NAND capex and custom chips (WP51; 2026-12-18)

Result [I]: four TrendForce items (29 October to 18 December) sharpen three
calls and change no number. (1) The capacitor shortage runs longer: AI CPUs
add MLCC demand, the shortage reaches MLCCs for optical modules, and Murata
says new capacity is unlikely before 2028. It stays a timing and price risk
for racks, not a GW limit. (2) Korean NAND makers hold wafers flat until 2029,
so 2028 NAND bits come mostly from migration. Our 2028 NAND bit supply growth
(20% at P50) is already below 2027 (27.5%), so our supply side fits, and this
backs the WP49 read that our 2028 NAND price path (0.77 of 2027) is low. (3)
More designers move into custom chips, which backs our read that Broadcom's
2028 projection needs 80% of the custom spend its buyers fund (above the
45-70% band in 79% of draws).

Facts [F] (TrendForce pages opened in full on 18 December 2026):
- MLCC press release (29 October): AI inference and agents drive a new wave of
  CPU demand; each CPU needs power modules and DDR5, so high-capacitance MLCC
  needs on CPU boards and memory modules rise. ODMs expect the worst high-end
  shortage in 1Q27 and 2Q27 (Vera Rubin ramps month by month from 4Q26; AMD
  buys special MLCCs for MI450). The shortage now reaches communications-grade
  MLCCs for optical modules. Consumer MLCC spot fell about 5% in early
  October; notebook ODMs expect orders down 10-15% YoY in 4Q26. Japan's import
  price index rose 24.5% YoY in September (nickel, copper and silver for
  electrodes). Murata says capacity falls far short and brought its expansion
  forward, but new capacity is unlikely before 2028. 1Q27 price talks start in
  November 2026, and Japanese makers look likely to follow Samsung
  Electro-Mechanics' price increases.
- Korean NAND capex (14 December, citing Morgan Stanley's checks via Economy
  Tribune and Seoul Economic Daily): Samsung has limited plans to add NAND
  wafer capacity for the next 18-24 months and puts its NAND money into
  migration; SK hynix expects migration to drive most of its 2027 NAND supply
  growth; SK hynix's KRW 80 trillion M17 NAND fab breaks ground in 2027 and
  runs from 1H29; Kioxia and SanDisk's Kitakami fab produces from FY2029;
  Samsung's 430+-layer V10 is behind schedule. Samsung puts about 60% of its
  NAND output into enterprise SSDs and SK hynix gets 60-70% of its NAND
  revenue from them; 3Q26 eSSD revenue: Samsung $19.21B (+34% QoQ), SK hynix
  $13.47B (+56.1%), Micron about $11.6B (+66.1%).
- Top ten IC design houses (18 December): 3Q26 revenue $168.57B (+81% YoY);
  Broadcom more than $24.6B, with XPUs about 75% of its AI semiconductor
  revenue (our input is 0.70-0.80), three XPU designs in volume in 2026 and
  one more due in each of 2027 and 2028; MediaTek ships its first AI ASIC, has
  a second custom-chip customer and plans volume of its next ASIC in 1Q28;
  Qualcomm has a multigeneration data-center deal with Amazon (custom
  inference chips and optical interconnects); Marvell has proposed to acquire
  Lumentum (already in the InP row's rent column).
- EML and CW-DFB laser chips (16 December; already in the InP row since WP41):
  TrendForce also flags policy risk after the US midterms (Democrats took both
  chambers; data centers were an election issue) and more state and local
  proposals to pause or restrict data centers.

Method [E]: the NAND facts are in `supply/dram/inputs/memory_signals.json`
(`nand.makers_capex`); `supply/dram/signals_check.py` (test 6) checks that no
new Korean or Japanese NAND fab makes wafers before 2029 and that our 2028
NAND bit supply growth at P50 is below 2027's, and writes the
`nand_makers_capex` key. The MLCC and moratoria text is in
`supply/screen/inputs/screen_inputs.json`. The 3Q26 ranking is a source in
`chain/inputs/chain_inputs.json` (a cross-check of step 4; the chain reads no
number from it).

Bear case for these reads [I]: (1) Murata's capacity can come sooner if it
buys tools ahead of plan, and consumer MLCC weakness can free some lines; (2)
the Korean makers can reverse capex fast if NAND prices hold, and Chinese
makers (YMTC) still add wafers; the November contract fall stays the bear case
for the 2028 NAND upside; (3) the new custom-chip designers may serve buyers
outside our list, so the pressure on Broadcom's share can be smaller than it
looks.

Conviction: unchanged (high for 2026; low for the direction in 2027;
medium-low for 2028; low for 2029-2030).

Changes:
- `supply/dram/inputs/memory_signals.json`: `nand.makers_capex` item, one
  source (11 in all).
- `supply/dram/signals_check.py`: test 6; checks 8 of 8 pass; the earlier
  outputs do not change.
- `supply/screen/inputs/screen_inputs.json`: the `mlcc` row (CPU demand,
  optical-module parts, 1Q27 prices, no new capacity before 2028,
  electrode-metal costs), the `moratoria` row (TrendForce's policy note), the
  `tf_eml` source text and one new source (54 in all);
  `supply/screen/build_screen.py` re-run (only `screen` and `sources` change;
  the shock ladder is not re-run).
- `chain/inputs/chain_inputs.json`: one source (19 in all); no chain output
  changes.
- `catalog/registry.json` (memory_street_check, moratoria_and_minerals_screen,
  chain_wafers_to_tokens). Catalog: 46 assets in 254 files, problems 0. Rent
  and audit unchanged.
- `docgen/gen_summary_report.py` and the report with its PDF: the
  screened-links line, the NAND bullet and the Broadcom sentence (console
  errors 0).
- Doc: main tab (rev 1060: fifty-sixth change log, the NAND bullet, a 3Q26
  cross-check after step 5 of the chip chain; `docgen/check_call_table.py`:
  bad 0), supply tab (rev 782: the MLCC row, the moratorium counts, a sources
  line, a memory paragraph), database tab (rev 187: three rows and the update
  of 2026-12-18).

How to run: `python3 -I supply/screen/build_screen.py` (about 80 seconds) and
`python3 -I supply/dram/signals_check.py
supply/dram/inputs/memory_signals.json supply/dram/out` (a few seconds); then
the catalog chain. No gap-model run.

Sources:
[TrendForce: AI inference drives CPU and DDR5 demand, with high-capacitance MLCC shortages expected to persist through 1H27 (29 October 2026)](https://www.trendforce.com/presscenter/news/20261029-13284.html)
[TrendForce: Korean giants turn cautious on NAND capex (14 December 2026)](https://www.trendforce.com/news/2026/12/14/news-korean-giants-turn-cautious-on-nand-capex-samsung-reportedly-sees-limited-wafer-expansion-for-18-24-months/)
[TrendForce: global top ten IC design houses post 81% YoY revenue growth in 3Q26 (18 December 2026)](https://www.trendforce.com/presscenter/news/20261218-13365.html)
[TrendForce: EML and CW-DFB LD chips become strategic assets in the AI era (16 December 2026)](https://www.trendforce.com/presscenter/news/20261216-13355.html)

### Capacitors, InP, Micron's fabs and the NAND contract turn (WP50; 2026-12-18)

Result [I]: four TrendForce items of 2-18 December sharpen two calls and
change no number. (1) A new 1H27 parts risk: high-capacitance MLCCs for AI
servers are short, and ODMs expect the worst in 1Q27 and 2Q27. It is a timing
and price risk for racks, not a GW limit; Murata, Samsung Electro-Mechanics
and Yageo earn the rent. (2) A Chinese InP substrate maker (Daqing Yitai)
adds 240,000 3- and 4-inch wafers a year from 1Q27 and plans 750,000, for
Chinese customers: more 2028 easing for lasers; the China license risk
stays. (3) Micron's fab dates match our Micron wafer adds (+13% in 2027 and
+27% in 2028 on the year before, within about a quarter), and construction
nears half of its FY2027 capex: capex growth overstates near-term tool adds,
which supports reading Micron's low-20% DRAM bit view (WP48) as a capacity
limit, not only discipline. (4) NAND contract prices have turned (mainstream
128Gb MLC -8.0% on the month in November, the first fall since late 2024),
and TrendForce sees falls from 1Q27 that may deepen through 2027: this fits
our 2027 NAND path and is the main bear case for the WP49 upside on the 2028
NAND price.

Facts [F] (TrendForce news pages opened in full on 18 December 2026):
- Murata (via Commercial Times and Nikkei): JPY 1 trillion of MLCC capacity
  over the five years to FY2030; the Izumo plant is full four years early;
  more than 50% of advanced MLCCs, including AI-server parts; prices raised
  to distributors. ODMs expect the worst high-end shortage in 1Q27 and 2Q27
  (Vera Rubin ramps from 4Q26; AMD buys special high-capacitance MLCCs for
  MI450). Japanese material suppliers limit raw-material sales to Taiwanese
  and Chinese passive makers. Samsung Electro-Mechanics adds about 20% at
  Tianjin; Yageo adds capacity in Kaohsiung, Suzhou, Vietnam and Mexico.
  Consumer stock is high (destocking in December and January) and spot
  prices soften.
- Daqing Yitai: 300 Phase I InP crystal furnaces in use by 1Q27 (240,000
  wafers a year); Phase II from 1H27 adds 600 (750,000 a year in all);
  6-inch samples in 1Q27, small batches in 2Q27, volume in 2H27; volume
  shipments to Chinese customers have started.
- Micron (UBS conference, 1 December): ID1 and Tongluo online in mid-2027,
  the Japan fab and ID2 in mid-2028, the Singapore NAND fab starts wafers in
  2H28; construction about one-third of capex in FY2026, near half in
  FY2027; FY2027 capex consensus in the mid-$50B range (about $30B in
  FY2026); each HBM generation and LPDDR6 need more wafers for the same bits.
- Micron (17 December): price and volume are set for all of its 2027 HBM
  supply; HBM4 passes HBM3E in early 2027; a first custom HBM5 program.
- DRAMeXchange via TrendForce (11 December): mainstream 128Gb MLC NAND
  contract -8.0% on the month to $28.2 in November; TrendForce sees NAND
  contract prices turn down in 1Q27, with falls that may deepen through 2027.

Method [E]: the Micron and NAND facts are in
`supply/dram/inputs/memory_signals.json` (`micron_fabs`, `nand.contract_turn`);
`supply/dram/signals_check.py` (test 5) sets Micron's dates against
`dram_inputs.json` wafers.makers.Micron (end-2026 375k wafers a month at P50;
adds +50k in 2027 and +115k in 2028) and writes the `micron_fabs` key. The
MLCC row and the Daqing Yitai text are in `supply/screen/inputs/screen_inputs.json`.

Bear case for these reads [I]: (1) the MLCC shortage may bite harder than a
price item if Vera Rubin rack output in 1H27 waits on a few parts; (2) the
Chinese InP wafers go to Chinese laser makers first, and US buyers may not
qualify them by 2028; (3) Micron's fab dates are its own and can slip.

Conviction: unchanged (high for 2026; low for the direction in 2027;
medium-low for 2028; low for 2029-2030).

Changes:
- `supply/dram/inputs/memory_signals.json`: `micron_fabs` block, `contract_turn`
  item, two sources (10 in all).
- `supply/dram/signals_check.py`: test 5; checks 7 of 7 pass; the earlier
  outputs do not change.
- `supply/screen/inputs/screen_inputs.json`: a tenth row (`mlcc`), the Daqing
  Yitai text in the `inp` row, two sources (53); `supply/screen/build_screen.py`
  re-run (the moratorium cases do not change, so the shock ladder is not re-run).
- `catalog/registry.json` (memory_street_check, moratoria_and_minerals_screen).
  Catalog: 46 assets in 254 files, problems 0. Rent and audit unchanged.
- `docgen/gen_summary_report.py` and the report with its PDF: the screened
  links line (five links) and the NAND bullet (console errors 0).
- Doc: main tab (rev 1059: fifty-fifth change log and two memory bullets;
  `docgen/check_call_table.py`: bad 0), supply tab (rev 780: the MLCC row and
  the InP text in the screen table, a sources line, a memory paragraph),
  database tab (rev 184: the screen and memory rows and the update of
  2026-12-18).

How to run: `python3 -I supply/screen/build_screen.py` (about 80 seconds) and
`python3 -I supply/dram/signals_check.py supply/dram/inputs/memory_signals.json
supply/dram/out` (a few seconds); then the catalog chain. No gap-model run.

Sources:
[TrendForce: Murata reportedly plans JPY 1T MLCC expansion on AI boom (18 December 2026)](https://www.trendforce.com/news/2026/12/18/news-murata-reportedly-plans-jpy-1t-mlcc-expansion-on-ai-boom-but-inventory-concerns-and-softer-spot-prices-cloud-outlook/) [F];
[TrendForce: Daqing Yitai begins volume InP shipments, targets 750K-wafer capacity in 2027 (18 December 2026)](https://www.trendforce.com/news/2026/12/18/news-daqing-yitai-semiconductor-begins-volume-inp-shipments-targets-750k-wafer-capacity-in-2027/) [F];
[TrendForce: Micron claims 2-3-node DRAM and NAND lead; construction to near half of FY27 capex (2 December 2026)](https://www.trendforce.com/news/2026/12/02/news-micron-claims-2-3-node-dram-and-nand-lead-over-chinese-rivals-construction-to-near-half-of-fy27-capex/) [F];
[TrendForce: Micron earnings preview: weakening NAND prices (11 December 2026)](https://www.trendforce.com/news/2026/12/11/news-micron-earnings-preview-weakening-nand-prices-challenge-managements-tight-supply-outlook-for-2027-28/) [F];
[TrendForce: Micron flags near-term NAND risks; first custom HBM5 program (18 December 2026)](https://www.trendforce.com/news/2026/12/18/news-micron-flags-near-term-nand-risks-and-elevated-consumer-inventories-in-china-lands-first-custom-hbm5-program/) [F].
The plain downloads are kept in `data/trendforce_20261218_s7/` (not in git).

### NAND signals against our path (WP49; 2026-12-18)

Result [I]: near-term NAND is weak, as in our base, but our 2028 NAND price
looks too low. Micron sees more pressure on near-term NAND demand and high
NAND stock at Chinese consumer customers; TLC 512Gb wafer spot fell 20%, and
Buffalo cut the prices of 30 Japan-only external SSD models by up to 60%.
That fits our 2027 NAND surplus (+3.8% at P50; a surplus in 81% of runs).
For 2028, Micron sees industry NAND bit shipments grow faster than in 2027.
At that pace 2028 is near balance (+2.0%, not +4.3%). Our 2028 NAND price
path is a set TrendForce pace (2028 average 0.77 of 2027) and is not tied to
our NAND balance: it implies a price elasticity of only 0.15. At the WS24
rule (0.3-0.5) the 2028 average is 0.91 of 2027 at our own surplus and 0.96
at Micron's pace, and calendar 2028 NAND revenue is 18% or 29% above our
base [E]. We flag this as upside risk to the 2028 NAND numbers. No model
input, grade or base number changes.

Facts [F] (pages opened in full on 18 December 2026; the inputs are in the
`nand` block of `supply/dram/inputs/memory_signals.json`):
- Micron (fiscal Q1 2027 call, 17 December, via TrendForce): industry NAND
  bit shipments grow in the low-to-mid-20% range a year, slower in 2027
  than in 2028; Micron's own NAND bit shipments grow below the industry in
  2027; fiscal Q1 NAND revenue was $16.6B, with prices up in the low-20%
  range on the quarter and bits down slightly (supply constraints); export
  licensing, data-center rules and financing, and consumer weakness weigh
  more on near-term NAND demand; NAND stock is high at Chinese consumer
  customers.
- Tom's Hardware (16 December): after a 20% drop in TLC 512Gb wafer spot
  prices, Buffalo cut the prices of 30 external SSD models sold only in
  Japan by up to 60% (MSRP models by 0.9-58.4%, open-price models by
  7.0-60.1%); most consumer SSDs rose by more than 200% from mid-2025; the
  spot fall comes mainly from weak consumer demand and channel stock sold
  for cash. A TrendForce report in the same article: Chinese enterprise SSD
  demand slows, while the US and other markets expect more in 2027.
- Already in the model (`supply/dram/inputs/dram_inputs.json`,
  prices.nand_basis): TrendForce NAND contract prices +8-13% in 4Q26,
  -0-5% in 1Q27, and every category falls from 2Q27.

Method [E] (`supply/dram/signals_check.py`, section 4; it reads
`supply/dram/out/dram_balance.json` and `supply/dram/inputs/dram_inputs.json`):
- "Low-to-mid-20% range, slower in 2027 than in 2028" is read as 20/21.5/23%
  in 2027 and 22/23.5/25% in 2028, as the bits that buyers take.
- The surplus at Micron's pace is our NAND supply index over Micron's
  shipment index, less 1.
- The base 2028 price path: the exit fall (4Q28 against the 2027 average) is
  28.0%, and the 2028 average fall is 0.82 of it. Our 2028 surplus (+4.3%)
  over the exit fall gives the implied elasticity (0.15).
- The WS24 rule (a short-run price elasticity of demand of 0.3-0.5) with the
  same shape gives the 2028 average price at our surplus and at Micron's pace.
- Calendar 2028 NAND revenue against the base: price times bits sold.

| Test | Ours [E] | At Micron's pace [E] |
|---|---|---|
| Bit growth 2027 (bits sold) | 25% (20-29%) | 21.5% (20-23%) |
| Bit growth 2028 (bits sold, P50) | 19% | 23.5% (22-25%) |
| NAND surplus 2027 | +3.8% (surplus in 81% of runs) | +4.9% (+3.7% to +6.2%) |
| NAND surplus 2028 | +4.3% | +2.0% (-0.5% to +4.5%) |
| 2028 average NAND price / 2027 average | 0.77 (our set pace; implied elasticity 0.15) | 0.96 at the WS24 rule (0.91 at our own surplus; 0.88-0.93) |
| NAND revenue, calendar 2028, against the base | 1.00 | 1.29 (1.18 at our own surplus) |

Our read [I]:
- 2027: weak, as in our base. Contract prices turn down from 1Q27, and the
  spot and retail cuts show where they go.
- 2028: Micron's shape (2027 slower than 2028) is the reverse of ours (bits
  sold +25% in 2027, +19% in 2028). If the makers hold 2027 output down,
  2028 is near balance and the 2028 price falls less than our path has it.
  The NAND part of the 2028 rent pool is then larger than our base.

Bear case for this read [I]: (1) the 2019 and 2023 NAND downturns overshot
as makers sold stock at any price, so the fall can be larger than any
elasticity rule gives; (2) Micron's figure is shipments, not output, and
makers can build stock; (3) our 2028 price path follows TrendForce's
direction, and TrendForce sees every NAND category fall from 2Q27.

Conviction: unchanged; low on the 2028 NAND price (high for 2026; low for
the direction in 2027; medium-low for 2028; low for 2029-2030).

Changes:
- `supply/dram/inputs/memory_signals.json`: new `nand` block and the
  `toms_ssd_japan` source (8 sources).
- `supply/dram/signals_check.py`: new NAND section (section 4); outputs
  `supply/dram/out/signals_check.json` and `.md` (checks: 6 of 6 pass; the
  DRAM outputs do not change).
- `catalog/registry.json`: memory_street_check (record, source, feeds).
  Catalog: 46 assets in 254 files, problems 0. Rent and audit unchanged.
- `docgen/gen_summary_report.py` and the report with its PDF: one NAND
  bullet in "What the market prices for memory makers" (console errors 0).
- Doc: main tab (rev 1057: fifty-fourth change log and a NAND bullet in the
  memory-makers section; `docgen/check_call_table.py`: bad 0), supply tab
  (rev 778: a NAND paragraph, table and read, the Japan SSD source and one
  signpost), database tab (rev 180: the memory row and the update of
  2026-12-18).

How to run: as WP48 (`python3 -I supply/dram/signals_check.py
supply/dram/inputs/memory_signals.json supply/dram/out`, a few seconds),
then the catalog chain. No gap-model run.

Sources:
[TrendForce: Micron flags near-term NAND risks, high consumer inventories in China; lands first custom HBM5 program (18 December 2026)](https://www.trendforce.com/news/2026/12/18/news-micron-flags-near-term-nand-risks-and-elevated-consumer-inventories-in-china-lands-first-custom-hbm5-program/) [F];
[Tom's Hardware: Consumer SSD prices finally start falling in Asia; Buffalo slashes external drive prices by up to 60% (16 December 2026)](https://www.tomshardware.com/pc-components/ssds/consumer-ssd-prices-finally-start-falling-in-asia-japanese-brand-buffalo-slashes-external-drive-prices-by-up-to-60-percent-as-nand-pricing-falls-globally) [F].
The plain downloads are kept in `data/trendforce_20261218_s5/` and
`data/toms_20261218_s5/` (not in git).

### Memory signals of 17-18 December against our path (WP48; 2026-12-18)

Result [I]: two new memory signals pull 2028 in opposite directions, and our
base stays between them. Micron sees industry DRAM bit shipments grow in the
low-20% range in both 2027 and 2028. That fits our 2027 (20.6%) but sits
below our 2028 (32.4%; P10 25.1%; only about 3% of our draws are as low as
22%). At 22%, the 2028 standard DRAM surplus falls from +11.9% to +2.1%, the
price that clears it falls about 3% on the 2027 average (not 19%), and
calendar 2028 standard DRAM operating profit is 12% above our base (revenue
+9%). The other way: 32 GB server module spot fell 38% from its autumn peak,
and Alibaba, ByteDance and Tencent seek to cut their long-term memory
contracts (not confirmed). Spot is still 1.63x our 4Q26 contract price a GB
[E]. No model input, grade or base number changes.

Facts [F] (pages opened in full on 18 December 2026; the inputs are in
`supply/dram/inputs/memory_signals.json`):
- Micron (fiscal Q1 2027 call, 17 December, via TrendForce): industry DRAM
  bit shipments grow in the high-20% range in 2026 and in the low-20% range
  in both 2027 and 2028; 80% of fiscal 2027 volume and about half of fiscal
  2028 under contract; 29 strategic customer agreements, none with
  China-based customers; the fiscal Q1 DRAM price rose about 10% on the
  quarter (our 4Q26 contract path: +12.5%).
- Tom's Hardware (from a TrendForce graph): 32 GB DDR5 RDIMM spot fell about
  38%, from about $2,200 at the autumn peak to just over $1,300 on 7
  December; server DRAM contract prices stay high.
- Tom's Hardware (from The Information): Alibaba, ByteDance and Tencent seek
  to buy less DRAM and NAND than agreed under long-term agreements with
  Samsung, SK hynix, CXMT and YMTC, and some want lower prices; none of the
  seven companies confirmed.
- Read with no change in 2026-2030: Micron's $25B HBM packaging plant in
  Marcy, New York (output from 2031); three more Samsung fabs in Taylor,
  Texas (up to $133B in all; Fab 2 from 2030); a Broadcom-TOPPAN
  glass-substrate pilot line in Singapore (about 15,000 sheets a month in
  2027; Phase 2 from April 2028); Nvidia's offer to rent Vera Rubin servers
  to clouds outside the US (it keeps ownership and takes about the first $5
  a GPU-hour).

Method [E] (`supply/dram/signals_check.py`; it reads
`supply/dram/out/dram_balance.json`, `supply/dram/inputs/dram_inputs.json`
and `supply/dram/out/street_check.json`):
- "Low-20% range" is read as 20-24% (P50 22%).
- Standard DRAM bit growth comes from total growth with HBM held on our path:
  g_s = (g_t - s * g_h) / (1 - s), with s = 0.116 (the HBM share of 2027
  bits) and g_h = 0.211 (HBM bit growth in 2028).
- The price that clears the surplus uses the WS24 rule (a short-run price
  elasticity of demand of 0.3-0.5) and the base path's own shape (the 2028
  average fall is 0.60 of the exit fall).
- Calendar 2028 operating profit against the base uses the base 2028 cost
  per bit (0.137 of the 3Q26 price).
- Spot against contract: the module price over 32 GB against our server
  contract price a GB (4Q26 $26.1; 2027 average $28.0).

| Test | Our path [E] | With the new signal [E] |
|---|---|---|
| DRAM bit growth, 2027 | 20.6% (16.4-24.8%) | Low-20% range: fits |
| DRAM bit growth, 2028 | 32.4% (25.1-39.6%) | Low-20% range: 3% of our draws are this low |
| Standard DRAM surplus, 2028 | +11.9% (loose) | +2.1% at 22% (+0.2% to +4.0%) |
| 2028 average price against 2027 | 0.812 (bear 0.702; makers 1.025) | 0.968 (0.919-0.997): 73% of the way to the makers' case |
| Calendar 2028 standard DRAM against the base | 1.00 | Revenue 1.088 (1.052-1.100); operating profit 1.115 (1.072-1.133) |
| 32 GB server module spot | Our contract price $26.1/GB (4Q26) | $42.6/GB, 1.63x (2.63x at the peak); meets our 2027 price near $896 a module (781-1,014), 34% lower |

Our read [I]:
- If the makers hold bit growth near 22%, 2028 is tight, not loose, and the
  memory part of the rent pool stays larger in 2028 than our base has it.
- Spot leads contract, and the Chinese talks are the first test of the
  long-term agreements signed since the second half of 2025. Both point to
  an earlier turn, as in our bear case (Micron fiscal 2028 EPS $162.5,
  against base $196.5 and makers $250.5; the Street $188-231).
- Contract cover limits both: most of 2027 is locked, and about half of
  2028 is open.

Bear case for this read [I]: (1) the low-20% figure is Micron's view of
shipments, not of output; makers can ship fewer bits than they make and
build stock, so the 2028 surplus can be larger than +2%; (2) Samsung's and
SK hynix's own 2028 plans, due in late January, may differ from Micron's;
(3) the spot fall comes from one TrendForce graph, and spot is a small part
of server DRAM sales.

Conviction: unchanged (low on the 2028 memory price; high for 2026; low for
the direction in 2027; medium-low for 2028; low for 2029-2030).

Changes:
- New `supply/dram/inputs/memory_signals.json` (hand-kept; 7 sources).
- New `supply/dram/signals_check.py`; outputs
  `supply/dram/out/signals_check.json` and `.md` (checks: 3 of 3 pass).
- `catalog/registry.json`: memory_street_check (four files; record, source,
  feeds). Catalog: 46 assets in 254 files (was 250), problems 0. Rent and
  audit unchanged.
- `docgen/gen_summary_report.py` and the report with its PDF: one bullet in
  "What the market prices for memory makers" (console errors 0).
- Doc: main tab (rev 1056: fifty-third change log, a bullet and two
  conviction triggers in the memory-makers section;
  `docgen/check_call_table.py`: bad 0), supply tab (rev 777: a check section
  and two signposts), database tab (rev 178: the memory row, the file count
  and the update of 2026-12-18).

How to run: `python3 -I supply/dram/signals_check.py
supply/dram/inputs/memory_signals.json supply/dram/out` (a few seconds),
after `supply/dram/build_dram.py` and `supply/dram/street_check.py`; then
the catalog chain. No gap-model run.

Sources:
[TrendForce: Micron flags near-term NAND risks, high consumer inventories in China; lands first custom HBM5 program (18 December 2026)](https://www.trendforce.com/news/2026/12/18/news-micron-flags-near-term-nand-risks-and-elevated-consumer-inventories-in-china-lands-first-custom-hbm5-program/) [F];
[Tom's Hardware: Finished 32GB DDR5 RDIMM spot prices fall roughly 38%](https://www.tomshardware.com/pc-components/ddr5/finished-32gb-ddr5-rdimm-spot-prices-fall-roughly-38-percent-signaling-possible-downstream-relief-while-contract-pricing-remains-stubbornly-high) [F];
[Tom's Hardware: Chinese AI hyperscalers seek to reduce memory purchases under long-term commitments](https://www.tomshardware.com/pc-components/dram/chinese-ai-hyperscalers-seek-to-reduce-memory-purchases-under-long-term-commitments-3d-nand-and-dram-demand-sinks-due-to-tight-us-chip-export-restrictions) [F];
[Tom's Hardware: Micron announces $25 billion HBM packaging facility in New York state](https://www.tomshardware.com/tech-industry/semiconductors/micron-announces-usd25-billion-hbm-packaging-facility-in-new-york-state-site-expected-to-begin-production-in-2031-create-18-000-jobs) [F];
[Tom's Hardware: Samsung expands Taylor, Texas site to five fabs in up to $133 billion plan](https://www.tomshardware.com/tech-industry/semiconductors/samsung-expands-taylor-texas-site-to-five-fabs-in-up-to-usd133-billion-plan-adds-2nm-and-below-logic-hbm-base-dies-and-packaging-support) [F];
[Tom's Hardware: Broadcom is reportedly adding a glass substrate pilot line to its AI chip supply chain](https://www.tomshardware.com/tech-industry/manufacturing/broadcom-is-reportedly-adding-a-glass-substrate-pilot-line-to-its-ai-chip-supply-chain-toppan-joint-venture-plans-a-15-000-sheet-a-month-line-in-singapore-for-2027) [F];
[Tom's Hardware: Nvidia will charge $5 per GPU-hour to rent AI servers to its customers](https://www.tomshardware.com/tech-industry/artificial-intelligence/nvidia-will-charge-usd5-per-gpu-hour-to-rent-ai-servers-to-its-customers-instead-of-selling-them-to-curb-smuggling-to-china-cloud-providers-will-get-a-cut-of-usd3-per-hour-and-profit-sharing-above-usd8-but-nvidia-reportedly-retains-hardware-ownership) [F].

### Named 2029-2030 risks against the room, both ways (WP47; 2026-12-18)

Result [I]: of 16 named risks to the 2029-2030 call (14 single, 2 pairs),
only two take the gap model's own draws below half: on-site power at the
outside trackers' pace (chips bind in 49% of 2029 runs) and every money
growth input at P90 (41% in 2030; 48% in the case's own run). In the
reconciled view (58% and 55% now), 10 of the 16 take 2029 or 2030 below
half; the largest cuts are 33 points (on-site at the outside pace, 2029) and
32 points (money at P90, 2030). Six named cases the other way lift the
reconciled view by 2 to 12 points, to 67% at most. So the 2029-2030 call has
negative skew [E]. No model input, grade or base number changes.

Facts: no new download. The cases are the gap model's stored cases
(`model/results/gap_results_v4.json`), the Valley Link check (WP45) and the
room check's hold cases (WP46); their sources are in those sections.

Method [E] (`supply/grid/risks_2029_2030.py`; the gap model's own code, seed
and 200,000 draws in the 20 worlds of the reconciliation; the base run gives
the stored chances):
- Each case becomes a GW move a year, 2028-2030: the P50 of total power on
  below the base, plus the P50 of US chips above the base. A pair adds its
  two moves. A negative move (the other way) adds power.
- The move runs as a cut on the grid line of the draws (multiplier
  k = 1 - move / grid P50; k stays above 0.2), as in WP45 and WP46.
- For stored gap cases, the cut's base-draw chance is checked against the
  case's own run: power cases agree within about 1 point, chip and unit
  cases within about 4 points, except money at P90 in 2030 (41% here, 48% in
  its own run). A P50 move does not carry the wider chip draws of that case,
  so the check reads it about 7 points too low.
- The reconciliation's own worlds (the government pace, the 25 and 17 GW
  paces, money x1.1-x1.3) are not named risks, because the reconciled view
  already weights them.

Risks against the call (move = GW against the call; chances that chips bind):

| Case | Side | Move 2029 / 2030, GW | Base draws 2029 / 2030 | Reconciled 2029 / 2030 |
|---|---|---|---|---|
| Base (no move) | - | 0 / 0 | 90% / 83% | 58% / 55% |
| Every money growth input at P90 (WS21) [S] | chips | 6.1 / 13.8 | 71% / 41% | 40% / 23% |
| On-site power at the outside trackers' pace, about 6 GW a year (WS20) [E] | power | 11.9 / 11.8 | 49% / 56% | 26% / 32% |
| States hold all PJM data-center growth for July 2029-2031 (WP46) [S] | power | 7.7 / 8.7 | 71% / 64% | 39% / 38% |
| Low on-site fill and labs at plan together [S] | combination | 3.6 / 7.9 | 81% / 64% | 48% / 37% |
| Epoch AI's facility basis, 2.23x chip TDP (WS15) [E] | unit | 5.8 / 6.1 | 79% / 71% | 46% / 44% |
| Lab revenue at or above plan (WS21) [S] | chips | 2.5 / 5.5 | 84% / 71% | 52% / 43% |
| The PJM July-2029 hold and the Valley Link hold together [S] | combination | 4.4 / 2.0 | 83% / 81% | 50% / 53% |
| PJM hookups at CRA's hard 1-in-10 limit (WS19) [E] | power | 3.8 / -0.2 | 83% / 85% | 50% / 58% |
| States hold all PJM data-center growth for July 2029 (WP46) [S] | power | 3.7 / 0 | 85% / 85% | 52% / 57% |
| Tight export rules keep more chips in the US (WS22) [S] | chips | 1.6 / 3.4 | 87% / 76% | 54% / 48% |
| The grid reaches bridge sites fast, so more on-site units are counted twice (WS16) [S] | power | 1.5 / 3.0 | 87% / 77% | 55% / 49% |
| US share from the ledger of named sites abroad (WS22) [E] | chips | 2.9 / 2.7 | 84% / 79% | 52% / 50% |
| The Dominion-zone filings' own growth waits for Valley Link (WP45) [S] | power | 1.5 / 2.8 | 87% / 78% | 55% / 49% |
| Buyers fill 30% of the open on-site slots (WS20) [S] | power | 1.1 / 2.4 | 88% / 79% | 56% / 50% |
| All Dominion-zone growth waits for Valley Link (WP45) [S] | power | 0.8 / 2.0 | 88% / 79% | 56% / 51% |
| Hybrid sites counted twice across the US, extreme bound (WP26) [S] | power | 1.5 / 1.6 | 88% / 81% | 55% / 52% |

The other way (cases that firm the call):

| Case | Side | Move 2029 / 2030, GW | Base draws 2029 / 2030 | Reconciled 2029 / 2030 | Change, reconciled, points |
|---|---|---|---|---|---|
| Lab revenue misses and credit tightens, both at P10 (WS21) [S] | chips | -3.8 / -7.1 | 95% / 92% | 67% / 67% | +8.4 / +11.9 |
| PJM hookups at PJM's own 2026 load forecast (WS19) [S] | power | -4.1 / -4.2 | 95% / 88% | 67% / 62% | +8.2 / +6.6 |
| Every buyer's capex flat in 2029 and 2030 (WS21) [S] | chips | -1.9 / -3.8 | 93% / 89% | 63% / 62% | +4.5 / +6.9 |
| Campuses abroad at the top of their range (WS22) [S] | chips | -1.7 / -3.7 | 93% / 89% | 63% / 62% | +4.1 / +6.8 |
| US data centers take every open on-site slot (WS20) [S] | power | -0.9 / -2.6 | 92% / 87% | 61% / 60% | +2.4 / +5.0 |
| The Street's capex path for the four big cloud buyers and Oracle (WS21) [E] | chips | -2.1 / -1.4 | 93% / 85% | 63% / 57% | +4.2 / +1.9 |

Our read [I]:
- Two paths break the call even in the model's own draws: on-site power at
  about 6 GW of nameplate a year (the base has about 23 GW) and capex growth
  at the top of every range. Both show early: in maker orders for turbines,
  engines and fuel cells, and in the 2027 capex guides.
- PJM holds matter less than their headlines: one year of PJM data-center
  growth held (3.7 GW) moves reconciled 2029 by 6 points; it takes three
  years held to bring 2029-2030 to 39% and 38%.
- The skew has two causes: the 25 and 17 GW pace worlds hold 35% of the
  reconciled weight (in them chips bind in 39% and 4% of 2030 runs), and the
  chip draws have a long right tail (2030 US chips P10-P90 21.8-47.2 GW about
  a P50 of 32.5 GW).

Bear case for this read [I]: (1) a P50 move run as a grid cut misses changes
in the spread; the money case reads about 7 points worse here than in its own
run; (2) the deepest stored case the other way is flat capex or a lab and
credit bust at P10; a real capex cut in 2029 is not stored, and it would lift
the call by more than 12 points; (3) the skew depends on the reconciled
weights: in the inside view the same risks cut more points, but from 88%
and 81%, so only on-site at the outside pace (47% in 2029) and money at P90
(39% in 2030) go below half.

Conviction: unchanged (high for 2026; low for the direction in 2027;
medium-low for 2028; low for 2029-2030).

Changes:
- `supply/grid/inputs/room_2029_2030_inputs.json` (hand-kept): new
  `named_risks` (14 risks, 2 pairs) and `offsets` (6 cases) blocks.
- New `supply/grid/risks_2029_2030.py`; outputs
  `supply/grid/out/risks_2029_2030.json` and `.md`.
- `catalog/registry.json`: ws11_ws19_grid (record, feeds). Catalog: 46
  assets in 250 files (was 247), problems 0. Rent and audit unchanged.
- `docgen/gen_summary_report.py` and the report with its PDF: one sentence on
  the named risks in the 2029-2030 bullet of "Where the bottlenecks are"
  (console errors 0).
- Doc: main tab (rev 1054: fifty-second change log, a 2029-2030 conviction
  sub-bullet, the 2029-2030 on-site bullet and four signpost cells;
  `docgen/check_call_table.py`: bad 0), supply tab (rev 775: a check section
  with a chart and a table in the 2029-2030 grid section), database tab
  (rev 175: the grid row, the file count and the update of 2026-12-18).

How to run: `python3 -I supply/grid/risks_2029_2030.py
supply/grid/inputs/room_2029_2030_inputs.json supply/grid/out` (about 5.5
minutes), after the gap model, `recon/build_recon.py`, the Valley Link check
and the room check; then the catalog chain. No gap-model run.

Sources: no new source. Each case's sources are in its own section: WS15
(Epoch AI's facility basis), WS16 (bridge sites), WS19 (PJM's load forecast,
CRA's 1-in-10 limit), WS20 (maker slots and outside trackers), WS21 (money),
WS22 (US share), WP26 (hybrid sites), WP45 (Valley Link) and WP46 (PJM holds).

### The room in 2029-2030 and a reading rule for PJM's 2029/30 auction (WP46; 2026-12-18)

Result [I]: in the gap model's own draws, 2029 and 2030 have wide room:
about 13 GW (2029) and 11 GW (2030) of US power can fail to switch on before
chips bind in fewer than half of the runs. In the reconciled view, which
weights the outside reports, the room is only 4.0 and 2.2 GW, about 5-9% of
the power we expect, so 2029-2030 are near a coin flip there [E]. PJM's
2029/30 capacity auction (results about 22 December 2026) does not move the
call by itself: the WS19 base already connects new data centers through PJM's
shortfall on curtailable terms, and FERC left the curtailment order to the
states. A hold on new data-center load can move it: if states hold all of
PJM's data-center growth for July 2029, chips bind in 47% of reconciled runs
in 2028 (57% now), 52% in 2029 and 57% in 2030 [S]. No model input, grade or
base number changes.

Facts [F] (from `supply/grid/inputs/grid_inputs.json`, `pjm_bra` block, and
WP35's FERC order; no new download):
- PJM 2029/30 planning parameters: forecast peak 171,916 MW; reliability
  requirement 158,712 MW UCAP (0.9232 per MW of peak); cap $337.83/MW-day.
- Shortfalls against the requirement: 6,516 MW (2027/28) and 6,831.3 MW
  (2028/29); the 2028/29 auction cleared 524.7 MW of new and uprated plants.
- FERC (ER26-3515, 9 October 2026) rejected PJM's curtail-first service
  (IRAS), Bring Your Own New Capacity and the exclusion of new large loads
  from the 2029/30 demand curve; PJM may refile; states set who is curtailed
  first. The auction opened on 9 December and bids closed on 15 December.

Method [E] (`supply/grid/room_2029_2030.py`; the gap model's own code, seed
and 200,000 draws in the 20 worlds of the reconciliation; the base run gives
the stored chances):
- Room: the cut, in GW of facility power, at which P(chips bind) reaches 0.5,
  read off a ladder of cuts (0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 14 and 16 GW)
  with straight lines between steps. Three ladders: a cut in 2029 only, in
  2030 only, and the same cut in both years. Each cut is a grid multiplier on
  the draws of its year. The install-lag credit (WS13) links the years: a
  cut in 2029 also lowers 2028 a little and raises 2030 a little. A cut is
  lost, not moved to a later year.
- Shortfall in our units: one year of PJM data-center growth (our P50 July
  2029 increment, 5,500 MW of peak) is 5.08 GW UCAP; a shortfall S needs
  S / 0.9232 of peak to wait.
- Hold cases: a hold falls on our P50 July increments (5,500 / 6,000 /
  7,000 MW for 2029 / 2030 / 2031). By the WS19 rule (calendar year Y =
  (inc_Y + inc_Y+1) / 2 / 0.75), a hold of the July-2029 increment cuts half
  from calendar 2028 and half from 2029. Held load stays out through 2030.
- Capacity payments at the cap: $337.83 x (requirement - S) x 365 days,
  against the 2026/27 measure in the rent model ($329.17 on 134,311 MW =
  $16.1B); the AI part uses the rent model's P50 AI share (0.64).

| Cut applied to | Year read | Room, base draws, GW | Room, weighted, GW | Room, reconciled, GW |
|---|---|---|---|---|
| 2029 only | 2029 | 13.3 | 12.8 | 4.0 |
| 2030 only | 2030 | 10.7 | 10.1 | 2.2 |
| The same cut in both years | 2029 | 11.7 | 11.3 | 3.5 |
| The same cut in both years | 2030 | 13.5 | 12.7 | 2.9 |

| Shortfall | GW UCAP | Peak to wait, MW | Years of PJM data-center growth | Payments at the cap, $B a year (above the 2026/27 measure; AI part) |
|---|---|---|---|---|
| As in 2028/29 [E] | 6.83 | 7,400 | 1.35 | 18.7 (+2.6; +1.7) |
| 10 GW [S] | 10.00 | 10,832 | 1.97 | 18.3 (+2.2; +1.4) |
| 15 GW [S] | 15.00 | 16,248 | 2.95 | 17.7 (+1.6; +1.0) |

| Hold case | Held July peak 2029 / 2030 / 2031, MW | Cut 2028 / 2029 / 2030, GW | Chips bind 2028 / 2029 / 2030, base draws | Weighted | Reconciled |
|---|---|---|---|---|---|
| No hold (the base) | 0 / 0 / 0 | 0 / 0 / 0 | 92% / 90% / 83% | 90% / 88% / 81% | 57% / 58% / 55% |
| Half of the July-2029 growth [S] | 2,750 / 0 / 0 | 1.8 / 1.8 / 0 | 89% / 88% / 84% | 86% / 86% / 82% | 52% / 55% / 56% |
| All of the July-2029 growth [S] | 5,500 / 0 / 0 | 3.7 / 3.7 / 0 | 84% / 85% / 85% | 80% / 83% / 83% | 47% / 52% / 57% |
| All growth for July 2029, 2030 and 2031 (the extreme) [S] | 5,500 / 6,000 / 7,000 | 3.7 / 7.7 / 8.7 | 82% / 71% / 64% | 79% / 68% / 61% | 45% / 39% / 38% |

For comparison, WP35's 2028 PJM hold (a 5.2 GW cut in 2028) gives 81% / 77%
/ 44% in 2028.

The reading rule for the results [E]:
- Clears at the cap, short by up to about 7 GW UCAP (as in 2028/29): no
  change. Plant owners get about $18.7B a year for 2029/30 at a 6.8 GW
  shortfall, $2.6B above the rent model's measure ($1.7B of it from AI load);
  the rent stays capped through May 2030.
- Clears at the cap, short by 10-15 GW UCAP (about 2-3 years of growth): the
  base stands, but the risk of a state hold rises; watch the states' orders.
  At a fixed price, a larger shortfall pays less in total ($17.7-18.3B).
- A state or PJM order holds new data-center load: run the matching hold
  case.
- Clears below about $300/MW-day, or more than about 2 GW of new generation
  clears: the hold risk falls; in the rent model, plant owners' 2029 rent
  goes from capped to open.

Our read [I]:
- The auction result is a signal about holds, not a cut in itself. Only a
  decision to hold load cuts GW, and it hits 2028 first, because load for the
  July 2029 peak switches on in the second half of 2028.
- The hold that matters is large: half a year of PJM data-center growth
  moves 2028 by 5 points in the reconciled view, a full year by 10 points.
- At the cap a larger shortfall does not raise plant owners' pay; it shows up
  as curtailable load, backup-generator runs and on-site power (WP43-WP44).
- The two views differ because the reconciled view weights outside worlds in
  which power already runs short of chips. So 2029-2030 stay low conviction,
  now with a size: a 2-4 GW miss flips the reconciled call.

Bear case for this read [I]: (1) PJM refiles a curtail-first service and the
states hold new hookups for three years: chips then bind in only 39% and 38%
of reconciled runs in 2029 and 2030; (2) a hold that moves load to 2031
instead of losing it would raise 2030 (the model stops at 2030, so the 2031
effect is not in the tables); (3) the rent model's 2026/27 measure is about
$2.6B a year below the payments at the cap for 2029/30, so the plant-owner
rent is on the low side in that year.

Conviction: unchanged (high for 2026; low for the direction in 2027;
medium-low for 2028; low for 2029-2030).

Changes:
- New `supply/grid/room_2029_2030.py` and
  `supply/grid/inputs/room_2029_2030_inputs.json` (hand-kept; PJM's numbers
  come from `grid_inputs.json` and the rent numbers from `rent_inputs.json`);
  outputs `supply/grid/out/room_2029_2030.json` and `.md`.
- `catalog/registry.json`: ws11_ws19_grid (record, feeds). Catalog: 46
  assets in 247 files (was 243), problems 0. Rent and audit unchanged.
- `docgen/gen_summary_report.py` and the report with its PDF: one sentence on
  the room and the auction rule in the 2029-2030 bullet of "Where the
  bottlenecks are" (console errors 0).
- Doc: main tab (rev 1048: fifty-first change log, a 2029-2030 conviction
  sub-bullet and the PJM auction signpost; `docgen/check_call_table.py`:
  bad 0), supply tab (rev 774: a check section in the 2029-2030 grid
  section; two WS19 lines now state FERC's 9 October order), rent tab
  (rev 50: the auction signpost), database tab (rev 172: the grid row, the
  file count and the update of 2026-12-18).

How to run: `python3 -I supply/grid/room_2029_2030.py
supply/grid/inputs/room_2029_2030_inputs.json supply/grid/out` (about 8.5
minutes), after the gap model and `recon/build_recon.py`; then the catalog
chain. No gap-model run.

Sources:
[PJM 2029/30 planning parameters](https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2029-2030/2029-2030-planning-period-parameters-for-base-residual-auction-report.pdf) [F];
[PJM 2028/29 auction results](https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2028-2029/2028-2029-bra-results-report.pdf) [F];
[PJM Inside Lines: the 2028/29 auction](https://insidelines.pjm.com/pjm-capacity-auction-procures-138318-mw-of-generation-resources-as-work-continues-to-address-growing-electricity-demand/) [F];
[PJM Inside Lines: the 2029/30 auction opens (9 December 2026)](https://insidelines.pjm.com/pjm-capacity-auction-for-2029-2030-delivery-year-opens/) [F];
[FERC order in ER26-3515, 9 October 2026 (PJM's copy)](https://www.pjm.com/pjmfiles/directory/etariff/FercOrders/9207/20261009-er26-3515-000.pdf) [F].

### Valley Link's new dates and a Northern Virginia hold in 2029-2030 (WP45; 2026-12-18)

Result [I]: PJM moved its new 765 kV backbone into the Dominion zone (Valley
Link) from 1 June 2029 to January 2030-May 2031, and its cost rose from
$2,944M (2024 dollars) to $5,115M (2026 dollars). If all Dominion-zone
data-center growth after 1 June 2029 waits for it, US grid power switched on
falls by 0.8 GW in 2029 and 2.0 GW in 2030, and chips still bind in 88% and
79% of base runs (90% and 83% with no hold; 56% and 51% reconciled, against
58% and 55%) [E]. The slip changes where 2029-2030 campuses go, not the call.
Only the upper bound, which holds all the growth in the utilities' own
filings, takes 2030 below half in the reconciled view (49%). No model input,
grade or base number changes.

Facts [F] (PDFs and pages read; plain downloads in `data/wp45_check/` and
`data/pjm_las_20261214/`, not in git):
- PJM TEAC, Reliability Analysis Update (3 November 2026), slides 13-14:
  Valley Link Transmission (Transource, Dominion Energy and FirstEnergy; RTEP
  2024 Window 1, proposals 2024-W1-967, -820 and -708), 14 items, $2,944.03M
  (2024 dollars) to $5,115.00M (2026 dollars). All items were due on
  1 June 2029. New dates: the Thornburg 500/230 kV substation 18 January 2030;
  the Joshua Falls - Yeat 765 kV line and the Yeat 765/500 kV substation (it
  cuts in the Spotsylvania-Morrisville 500 kV line) 17 January 2031; the
  Amos - Welton Spring - Rocky Point 765 kV line and the Rocky Point 765/500 kV
  substation (it loops in the Doubs-Goose Creek, Doubs-Aspen and
  Woodside-Goose Creek 500 kV lines) 31 May 2031. Drivers: construction labor
  and outside services, right-of-way and land costs, material and equipment
  costs.
- PJM Board white paper (November 2026): all scope and cost changes in the
  package add a net $3,512.39M. Vendor quotes for long-lead equipment came in
  above the concept budgets (competition from data-center construction,
  electrification, grid modernization and renewable hookups; constrained
  global manufacturing capacity). Since December 2025 PJM completed 270 System
  Impact Studies, and 615 New Service Requests withdrew.
- PJM Inside Lines (18 November 2026): Exelon's projects, needed before the
  Brandon Shores and Wagner units in Maryland can retire, rose by $783M to
  $1.69B on utility labor rates; some original dates slipped by nearly two
  years.
- PJM TEAC (3 November 2026), slides 4-6: the 2026 RTEP Window 1 drew 72
  proposals from 14 entities ($66.3B in all; 11 HVDC proposals); Board
  approvals in the first quarter of 2027.
- Large Load Adjustment filings for PJM's 2027 forecast (29 September 2026),
  July coincident peak of data-center load, MW, 2028 / 2029 / 2030 / 2031:
  Dominion LSE 5,871 / 6,661 / 7,777 / 8,898; NOVEC 3,568 / 4,403 / 5,164 /
  5,897; Rappahannock 869 / 1,346 / 1,665 / 1,871. ODEC asks 1,851 MW of
  demand (its seven planned projects all non-firm) with no yearly table, so it
  is left out.
- GE Vernova (10 November 2026): $34.5M to expand its Shreveport, Louisiana
  transformer plant (industrial and renewable-energy transformers), 175 new
  jobs on more than 630, full capacity in 2028.

Method [E on F] (`supply/grid/valley_link_check.py`; the gap model's own code,
seed and 200,000 draws; the base run gives the stored chances):
- Dominion-zone share: the filings' growth (2,102 / 2,196 / 2,060 MW for July
  2029 / 2030 / 2031) over PJM's 2026 forecast growth (6,081 / 11,444 / 7,833
  MW): 35% / 19% / 26% (the WP42 method).
- Hold: from 1 June 2029 until the backbone arrives, so the July-2030 and
  July-2031 increments wait for all of 2029-2030 and the July-2029 increment
  does not. Held July peak = share x our P50 increment (6.0 and 7.0 GW) x the
  held share (half or all); the upper-bound case holds the filings' own growth.
- The WS19 rule turns July increments into calendar-year hookups (the mean of
  two July increments, over a peak use of 0.75). Each cut is a grid
  multiplier on the gap model's draws for 2029 and 2030, in the 20 worlds of
  the reconciliation (the method of `supply/screen/build_screen.py`).

| Case | Cut 2029 / 2030, GW | Power on 2029 / 2030, GW (P50) | Chips bind, base draws | Weighted | Reconciled | Idle power end-2030, GW (P50) |
|---|---|---|---|---|---|---|
| Base, no hold | 0 / 0 | 43.4 / 45.4 | 90% / 83% | 88% / 81% | 58% / 55% | 36.6 |
| Half of the growth waits | 0.4 / 1.0 | 43.0 / 44.4 | 89% / 81% | 87% / 79% | 57% / 53% | 34.9 |
| All of the growth waits | 0.8 / 2.0 | 42.6 / 43.4 | 88% / 79% | 87% / 77% | 56% / 51% | 33.1 |
| The filings' own growth waits (upper bound) | 1.5 / 2.8 | 41.9 / 42.6 | 87% / 78% | 85% / 75% | 55% / 49% | 31.4 |

Our read [I]:
- The 2029-2030 call does not turn on Northern Virginia: the upper bound moves
  2030 power on by 2.8 GW, inside a P10-P90 range of 33.8-59.8 GW.
- The cost signal is larger than the GW signal. The grid that new campuses
  need costs about 70% more than PJM planned in 2024 (part of it is two years
  of price change), for the labor, land and gear reasons of WS8, WS9 and
  WP39-WP40. That rent goes to transmission builders, land owners and 765 kV
  gear makers; it lands on ratepayers or, under the new large-load tariffs,
  on data centers.
- Until mid-2031, Northern Virginia campuses that cannot wait need on-site
  power or curtailable service: the standby link of WP43-WP44.
- GE Vernova's Shreveport expansion is not the 765/500 kV class that Valley
  Link needs (four 765/500 kV transformers at Rocky Point and Yeat, two
  1,400 MVA 500/230 kV units at Thornburg), so the WS8 count does not change.

Bear case for this read [I]: (1) the hold reaches past the Dominion zone
(PJM's outage warning of 16 December 2026 also names Maryland and DC, where
Exelon's projects are late), so the cut is larger than here; (2) Valley Link slips again past mid-2031; our model stops at 2030, so
the 2031 effect is not in the table; (3) PJM connects the waiting load on
interim non-firm service instead: the GW cut is then near zero and the cost
moves to standby sets and curtailment.

Conviction: unchanged (high for 2026; low for the direction in 2027;
medium-low for 2028; low for 2029-2030).

Changes:
- New `supply/grid/valley_link_check.py` and
  `supply/grid/inputs/valley_link_inputs.json` (hand-kept; 9 sources); outputs
  `supply/grid/out/valley_link_check.json` and `.md`.
- `catalog/registry.json`: ws11_ws19_grid (record, source, as_of, feeds).
  Catalog: 46 assets in 243 files (was 239), problems 0. Rent and audit
  unchanged.
- `docgen/gen_summary_report.py` and the report with its PDF: one sentence
  on Valley Link in the 2029-2030 bullet of "Where the bottlenecks are"
  (console errors 0).
- Doc: main tab (rev 1046: fiftieth change log, a source bullet and a
  2029-2030 conviction sub-bullet; `docgen/check_call_table.py`: bad 0),
  supply tab (rev 771: a check section in the 2029-2030 grid section and the
  PJM screen row), rent tab (rev 49: the grid-side bullet), database tab
  (rev 169: the grid row, the file count and the update of 2026-12-18).

How to run: `python3 -I supply/grid/valley_link_check.py
supply/grid/inputs/valley_link_inputs.json supply/grid/out` (about 80
seconds), after the gap model and `recon/build_recon.py`; then the catalog
chain. No gap-model run.

Sources:
[PJM Inside Lines: PJM Board approves transmission project changes to support grid reliability (18 November 2026)](https://insidelines.pjm.com/pjm-board-approves-transmission-project-changes-to-support-grid-reliability-2/) [F];
[PJM TEAC: Reliability Analysis Update (3 November 2026)](https://www.pjm.com/-/media/DotCom/committees-groups/committees/teac/2026/20261103/20261103-item-09---reliability-analysis-update.pdf) [F];
[PJM Board white paper (November 2026)](https://www.pjm.com/-/media/DotCom/committees-groups/committees/teac/2026/20261103/20261103-pjm-board-whitepaper---november-2026.pdf) [F];
[Dominion: Large Load Adjustment request (29 September 2026)](https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2026/20260929/20260929-item-5ai---dominion_energy.pdf) [F];
[NOVEC: Large Load Adjustment request](https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2026/20260929/20260929-item-5b---novec.pdf) [F];
[Rappahannock: Large Load Adjustment request](https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2026/20260929/20260929-item-5c---rappahannock.pdf) [F];
[ODEC: Large Load Adjustment request](https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2026/20260929/20260929-item-5d---odec.pdf) [F];
[PJM Inside Lines: PJM accepts first Expedited Interconnection Track projects](https://insidelines.pjm.com/pjm-accepts-first-expedited-interconnection-track-projects/) [F];
[GE Vernova: $34.5 million Shreveport facility expansion (10 November 2026)](https://www.gevernova.com/news/press-releases/ge-vernova-invest-345-million-shreveport-facility-expansion-meet-growing-grid) [F].

### PJM's filed large-load services, the July load transfer and generator permits (WP44; 2026-12-18)

Result [I]: PJM's FERC filings of 16 November 2026 do not set a backup cover,
so the call and the base do not move. They make an early rule more likely: if
a one-to-one rule starts with PJM's filed services on 16 March 2027 (80% of
2027, against 50% in WP43), US generator sets run short in 50% of 2027 runs
(38% in WP43; US supply / need P50 1.00, was 1.09) [E]. 2028 does not change
(54%). PJM's backup sets already carried 3.9 GW of data-center load in one
grid disturbance on 22 July 2026, with no DOE order [F]. Permit rules push any
curtailment role toward Tier 4 sets, gas engines and batteries; Tier 4 controls
add about $120 per kW to a set, 20% of its price [E]. Virginia's rules touch
3-4% of US set need. No model input, grade, base number or WP43 case changes.

Facts [F] (PDFs and pages read; plain downloads in `data/wp44_check/`, not in
git):
- PJM, FERC filing ER27-522-000 (16 November 2026): voltage and frequency
  ride-through rules for Large Computational Loads (Large Loads of 50 MW or
  more with 25 MW or more served through power-electronic conversion), asked
  from 16 January 2027; existing loads comply within one year. About 10 GW of
  computational load is already in PJM. Load-transfer events of about
  1,500 MW (10 July 2024), 1,800 MW (17 February 2025) and 3,900 MW (22 July
  2026; Eastern Interconnection frequency 60.092 Hz, voltage up to about
  1.138 p.u.). Dominion's analysis: most of the tripping on 22 July was inside
  the proposed voltage envelope. The filing quotes FERC's show-cause order:
  PJM's forecast has peak growth of 32 GW from 2024 to 2030, 30 GW of it from
  data centers.
- PJM, FERC filing ER27-531-000 (16 November 2026), asked from 16 March 2027:
  interim network service (interruptible use of spare transmission while
  upgrades are built; energy only, not capacity-backed; curtailable for
  capacity or reserve shortages and adverse conditions; the customer certifies
  that it is willing and able to limit its use; one misoperation of the control
  technology bars service for up to 120 days), Firm and Non-Firm Contract
  Demand services, and Fast Energization (one-year studies instead of two; the
  window opens in late November 2027 and the first cycle ends in 2029).
- PJM Inside Lines (16 November 2026): on 22 July nearly 3.9 GW of data
  centers moved from utility power to their own on-site generators after a
  routine transmission disturbance, the largest such transfer in PJM's
  history; PJM forecasts up to 30 GW more large computational load by 2030.
  Inside Lines (9 December 2026): 2029/2030 auction results on 22 December
  after 4 p.m. ET.
- Utility Dive (11 June 2026): Virginia's 2026 law has Dominion and
  Appalachian Power offer demand response to loads of 25 MW or more and bars
  on-site diesel generators from it. Under EPA's 2025 reading (BackupPower AI),
  emergency generators in RTO or ISO territory, PJM included, cannot run for
  demand response under the 50-hour allowance; the way around is a
  non-emergency classification with Tier 4 limits, and aftertreatment costs
  $100,000 to $500,000 or more per engine.

Facts [F, secondary] (search text): EPA (May 2025) lets emergency engines run
up to 50 hours a year for demand response under conditions, inside the
100-hour non-emergency limit. Virginia's HB 507 (Va. Code 10.1-1322.6(B)) bars
DEQ from permitting data-center generators applied for on or after 1 July 2026
unless each meets a Tier 4-equivalent limit; DEQ's guidance of 9 April 2026
makes Tier 4-equivalent controls presumptive BACT (Williams Mullen;
Environment+Energy Leader).

Method [E on F] (`supply/standby/pjm_backup_check.py`, same seed and draws;
every WP43 key in the output is byte-identical):
- Filed-date sensitivity: the rule is in force from 16 March 2027, the date
  PJM asks for its services: 291 of 365 days, 79.7% of 2027, and all of 2028
  onward. An upper bound for 2027, as the services are voluntary.
- Virginia's reach: Dominion's share of PJM data-center growth (21% in 2027,
  17% in 2028; WP42's utility filings) times PJM's share of US AI grid adds,
  in each draw.
- Tier 4 adder: $100,000 / $300,000 / $500,000 per engine on 3.25 / 2.5 /
  2.0 MW sets (the standby model's price basis), against the standby model's
  P50 price of $600 per kW.

| Case | P(US short) 2027, WP43 | P(US short) 2027, rule from 16 March 2027 | US supply / need P50 2027, WP43 | Same, rule from 16 March 2027 |
|---|---|---|---|---|
| PJM grid rules | 24% | 26% | 1.22 | 1.19 |
| PJM one-to-one, batteries take part | 33% | 42% | 1.13 | 1.06 |
| PJM one-to-one | 38% | 50% | 1.09 | 1.00 |

Under one-to-one cover from 16 March 2027 the added 2027 need is 3.6 GW of
sets (P50; 2.3 GW in WP43), and AI grid power waiting for sets has a mean of
3.0 GW (2.1 GW in WP43; P50 0.0).

| Year | Virginia share of US AI grid adds | AI grid adds, GW | Sets at today's cover, GW | Sets at one-to-one, GW | Share of US need, today's cover | Tier 4 adder on those sets, $M (today's cover / one-to-one) |
|---|---|---|---|---|---|---|
| 2027 | 7% | 1.3 (1.0-1.8) | 0.6 (0.3-1.0) | 1.6 (1.1-2.1) | 4% | 71 / 189 |
| 2028 | 5% | 1.2 (0.9-1.7) | 0.5 (0.3-0.9) | 1.5 (1.0-2.0) | 3% | 66 / 175 |

The largest transfer (3.9 GW) was 39% of PJM's existing computational load.
Tier 4 controls add $31-250 per kW (middle $120), 5-42% of the P50 set price
(middle 20%).

Our read [I]:
- The filings give PJM a voluntary, interruptible path, not the firm
  curtail-or-backup tool it asked for on 16 December 2026. The base keeps the
  rule at half of 2027, and 16 March 2027 is the early bound.
- PJM's sets already carry GW of load in grid disturbances without orders.
  Ride-through rules aim to stop those trips: they cut set hours, not the sets
  a site needs.
- Fast Energization adds no GW by 2028.
- Permit limits make any curtailment role a job for Tier 4 sets, gas engines
  or batteries: Caterpillar, Cummins and Rolls-Royce mtu (Tier 4 lines),
  gas-engine makers and battery suppliers gain. The adder is a per-site cost
  (under $0.2B a year on Virginia's sets), not a US-scale shift.

Bear case for the set makers [I]: (1) FERC delays or rejects the services, and
PJM gets no firm tool in 2027: the base holds. (2) Sites meet curtailment with
batteries and load flexibility, not sets. (3) Permit limits move
curtailment-ready backup in PJM to gas engines and fuel cells, not diesel sets.

Conviction: unchanged (high for 2026; low for the direction in 2027;
medium-low for 2028; low for 2029-2030).

Changes:
- `supply/standby/inputs/pjm_backup_inputs.json` (exact replace):
  `wp44_filed_services`, `pjm_existing_computational_load_gw`,
  `pjm_load_transfer_events`, `sensitivities`, `virginia`,
  `tier4_aftertreatment` and seven `_sources` entries (16 sources, was 9).
- `supply/standby/pjm_backup_check.py`: the cases run through `case_rows`
  (output unchanged); a `wp44` block in the JSON and a WP44 section in the
  MD.
- `supply/screen/inputs/screen_inputs.json` (exact replace): four `_sources`
  entries (51 sources, was 47); the large-load row and the PJM row (2028
  verdict, rent, covered-by). The screen ran again: only those two rows and
  the source list changed.
- `catalog/registry.json`: standby_gensets_balance (record, count, source,
  host, feeds, gap) and the screen's source text. Catalog: 46 assets in 239
  files (unchanged), problems 0. Rent and audit unchanged.
- `docgen/gen_summary_report.py`: a WP44 bullet in the standby list and a
  source note; the report and its PDF (console errors 0).
- Doc: main tab (rev 1045: forty-ninth change log, a source bullet, the PJM
  curtail-first signpost row, the standby cell of the power-inputs table, the
  standby bullet and the fourth-risk bullet; `docgen/check_call_table.py`:
  bad 0), supply tab (rev 767: the large-load and PJM screen rows and a new
  section), rent tab (rev 48: the PJM paragraph), database tab (rev 165: the
  standby row, the screen count, the standby gap and the update of
  2026-12-18).

How to run: as in WP43, `python3 -I supply/standby/pjm_backup_check.py
supply/standby/inputs/pjm_backup_inputs.json supply/standby/out` (under a
second); then the catalog chain, the screen and the summary report with its
PDF. No gap-model run.

Sources:
[PJM: FERC filing ER27-522-000, ride-through requirements for Large Computational Loads (16 November 2026)](https://www.pjm.com/pjmfiles/directory/etariff/FercDockets/9995/20261116-er27-522-000.pdf) [F];
[PJM: FERC filing ER27-531-000, interim and non-firm services and Fast Energization (16 November 2026)](https://www.pjm.com/pjmfiles/directory/etariff/FercDockets/9997/20261116%20er27-531-000.pdf) [F];
[PJM Inside Lines: PJM proposes new rules to protect grid reliability as data center demand grows](https://insidelines.pjm.com/pjm-proposes-new-rules-to-protect-grid-reliability-as-data-center-demand-grows/) [F];
[PJM Inside Lines: PJM proposal would cut interconnection process time in half](https://insidelines.pjm.com/pjm-proposal-would-cut-interconnection-process-time-in-half/) [F];
[PJM Inside Lines: PJM capacity auction for 2029/2030 delivery year opens](https://insidelines.pjm.com/pjm-capacity-auction-for-2029-2030-delivery-year-opens/) [F];
[Utility Dive: Know the hurdles to using generators for demand response participation (11 June 2026)](https://www.utilitydive.com/news/navigating-demand-response-participation/822508/) [F];
[EPA: clarification to help power data centers (2025)](https://www.epa.gov/newsreleases/epa-issues-clarification-help-power-data-centers-ensure-us-ai-capital-world) [F, secondary];
[Williams Mullen: Virginia tightens air permitting for data-center backup generators](https://www.williamsmullen.com/insights/news/legal-news/virginia-tightens-air-permitting-data-center-backup-generators-tier-4) [F, secondary];
[Environment+Energy Leader: data-center backup power and air permit limits](https://www.environmentenergyleader.com/articles/print/45572-data-center-backup-power-air-permit-limits) [F, secondary].

### DOE's backup-generator orders in PJM and the standby fleet (WP43; 2026-12-18)

Result [I]: DOE already uses data-center backup sets as an emergency resource
in PJM. It gave PJM five Federal Power Act 202(c) orders in 2026, in force on
29 days, in winter, spring, summer and autumn. If PJM's new firm tool makes new
PJM load bring one-to-one backup, US generator sets go from loose to short in
54% of 2028 runs (22% in the base; US supply / need P50 0.97, was 1.29). The
set makers' 2028 data-center rent rises from $1.5B to $2.3B [E]. The call does
not move: AI grid power that waits for sets is 0.9 GW at the 2028 P50 (mean
4.3 GW, was 1.6 GW), against 11.9 GW of 2028 room. No model input, grade,
base number or other case changes.

Facts [F] (pages and PDFs read; plain downloads in `data/wp43_check/`, not in
git):
- DOE letter of 22 January 2026 to reliability coordinators and balancing
  authorities: DOE will issue 202(c) orders so that "the tens of gigawatts of
  available backup generation, which would otherwise stand idle" can run as a
  last resort before an EEA 3. Military sites and hospitals are not run early.
- PJM notice of 29 January 2026 and the Manual 13 addendum of 27 January:
  sets are called only after the EEA 1 and EEA 2 steps and all demand response
  are used. New steps 7.1 (warning) and 7.2 (action) come before the Manual
  Load Dump Warning (EEA 3). Transmission owners and retail utilities contact
  the sites.
- The five orders to PJM: 202-26-06 (26 January; 06A to 2 February; rehearing
  order 06B of 4 February; Winter Storm Fern); 202-26-23 (18-20 May; DOE said
  "more than 35 GW of unused backup generation remains available
  nationwide", and Florida had three such orders in February); 202-26-33
  (from 11:59 PM on 30 June to 3 July; 33A to 7 July); 202-26-35 (from
  11:59 PM on 14 July to 21 July); 202-26-50 (issued 12 October, in force
  13-16 October).
- Order 202-26-50: demand "at or around 111,500 MW (or higher)" on
  13 October, PJM "within 900 MW of its reserve margin on October 14, 2026",
  outages of 61,591 MW, worst in the BGE, PEPCO and Dominion zones, limits on
  the Conastone-Peach Bottom 500 kV and Crete-St. Johns 345 kV lines. Hours run
  under the order do not count toward rolling-average permit limits. The sets
  are not a capacity resource; rate recovery is available.
- Utility Dive, 19 May 2026: PJM expected reserves of less than 5,800 MW at
  the 18 May peak, with more than 40 GW of plants out for planned
  maintenance; Maryland and Virginia were most stressed.
- No December 2026 backup order to PJM was found, and no source says how many
  sets actually ran.

Facts [F, secondary] (search text): Gibson Dunn (May 2026) reads the May
order as a sign that DOE will let grid operators such as PJM rely on private
data-center backup power as a reliability resource.

Method [E on F] (`supply/standby/pjm_backup_check.py`, inputs
`supply/standby/inputs/pjm_backup_inputs.json`, hand-kept):
- The check runs the WP32 model's own code and draws (seed 2026121832, 40,000
  draws) and asserts that its base equals `standby_balance.json` exactly.
- PJM's share of US AI grid adds is the share of the sum of the chain's
  regional P50s (`chain/out/chain.json`): 33% in 2027 and 30% in 2028.
- A rule covers 50% of 2027's new PJM load and all of it from 2028 (PJM asked
  for the tool on 16 December 2026; a FERC filing and state rules take
  months). A rule is a floor, so cover = max(case cover, base cover) on the
  PJM share of the grid adds, in each draw.
- Three cases: PJM grid rules (the WP32 grid-rule cover, P50 0.63); PJM
  one-to-one (the WP32 full-backup cover, P50 1.18); and PJM one-to-one with
  batteries taking part of the added cover (triangular share 0 / 0.25 / 0.5,
  seed 2026121843).

| Case | P(US short) 2027 / 2028 | US supply / need P50, 2027 / 2028 | Added need P50, GW, 2027 / 2028 | AI grid power waiting for sets, 2028 (P50; P90; mean, GW) | Set makers' data-center rent, 2028, $B P50 (P10-P90) |
|---|---|---|---|---|---|
| Base (WP32) | 21% / 22% | 1.28 / 1.29 | - | 0.0; 6.6; 1.6 | 1.5 (1.0-2.0), loose |
| PJM grid rules | 24% / 28% | 1.22 / 1.18 | 0.6 / 1.3 | 0.0; 8.0; 1.9 | 2.0 (1.5-2.7), tight |
| PJM one-to-one, batteries take part | 33% / 45% | 1.13 / 1.04 | 1.7 / 3.8 | 0.0; 11.9; 3.5 | 2.0 (1.5-2.7), tight |
| PJM one-to-one | 38% / 54% | 1.09 / 0.97 | 2.3 / 5.1 | 0.9; 13.4; 4.3 | 2.3 (1.7-3.1), binds |
| US-wide grid rules (WP32) | 47% / 47% | 1.02 / 1.02 | - | 0.0; 11.5; 3.4 | 2.7 (2.0-3.7), binds |
| US-wide one-to-one (WP32) | 96% / 95% | 0.63 / 0.63 | - | 11.4; 21.8; 11.9 | 2.7 (2.0-3.7), binds |

In 2029 and 2030 the PJM one-to-one case gives P(US short) of 49% and 46%.
DOE's 35 GW (all sectors, unused) and WP32's 55 GW (US data-center diesel
installed in 2024) have different bases; neither feeds the model.

Our read [I]:
- PJM's backup sets are already a routine emergency resource, not a tail
  case: five orders in one year, in every season. In October PJM came within
  900 MW of its reserve margin in the same zones as its summer-2027 warning.
- A firm curtail-or-backup rule moves rent to Caterpillar, Cummins,
  Rolls-Royce mtu and Generac before it moves the GW: it takes US sets from
  loose to balanced, but only one-to-one cover across all new PJM load makes
  them bind at the 2028 P50.
- Sets do not stop the chips: in the worst PJM case, 0.9 GW of AI grid power
  waits at the 2028 P50, against 11.9 GW of 2028 room.

Bear case for the makers [I]: (1) PJM settles on curtailment without backup
(FERC rejected the IRAS proposal, so states decide), and the base holds.
(2) Batteries carry the added cover (the orders count battery storage among
backup resources); with half of it on batteries the 2028 rent stays at
$2.0B. (3) DOE keeps running the sets by order, and no rule asks for new ones.

Conviction: unchanged (high for 2026; low for the direction in 2027;
medium-low for 2028; low for 2029-2030).

Changes:
- New: `supply/standby/pjm_backup_check.py`,
  `supply/standby/inputs/pjm_backup_inputs.json` (hand-kept),
  `supply/standby/out/pjm_backup_check.json` and `pjm_backup_check.md`.
- `supply/rent/build_rent.py` and `supply/rent/inputs/rent_inputs.json` (exact
  replace): the set-maker memo reads the three PJM cases from the check
  (ratio and P(short) by year); the rent pool and every other output are the
  same.
- `supply/screen/inputs/screen_inputs.json` (exact replace): five `_sources`
  entries (47 sources, was 42) and the PJM row (2027 verdict, rent column,
  covered-by). The screen ran again: only the PJM row and the source list
  changed. The shocks did not need a rerun.
- `catalog/registry.json`: standby_gensets_balance (record, count, paths,
  source, feeds, gap) and the screen's source text. Catalog: 46 assets in 239
  files (was 235), problems 0. Audit unchanged.
- `docgen/gen_summary_report.py`: a PJM bullet in the standby list and a
  source note; the report and its PDF (console errors 0).
- Doc: main tab (rev 1036: forty-eighth change log, a source bullet, the
  PJM signpost row, the standby cell of the power-inputs table, the standby
  bullet and the fourth-risk bullet; `docgen/check_call_table.py`: bad 0),
  supply tab (rev 756: PJM screen row and a new section with the case table),
  rent tab (rev 47: three memo rows and a paragraph), database tab (rev 159:
  two rows, the standby gap and the update of 2026-12-18). Three bullets that
  WP42 and WP43 had added to the fortieth update's change-log list on the main
  tab were taken out again; their text stands in the forty-seventh and
  forty-eighth change logs and in the fourth-risk bullet.

How to run: `python3 -I supply/standby/pjm_backup_check.py
supply/standby/inputs/pjm_backup_inputs.json supply/standby/out` (under a
second; after the standby check and the chain); then the catalog chain
(catalog, rent, catalog, audit), the screen, and the summary report with its
PDF. No gap-model run.

Sources:
[DOE: Leveraging Backup Generation Facilities During Energy Emergencies (letter, 22 January 2026)](https://www.energy.gov/documents/leveraging-backup-generation-facilities-during-energy-emergencies) [F];
[DOE: Order No. 202-26-06 to PJM](https://www.energy.gov/ceser/federal-power-act-section-202c-pjm-interconnection-pjm-order-no-202-26-06) [F];
[PJM: Notice Regarding Behind the Meter Emergency Procedure (29 January 2026)](https://www.pjm.com/-/media/DotCom/committees-groups/committees/oc/postings/pjm-notice-re-behind-the-meter-emergency-procedure.pdf) [F];
[DOE: Order No. 202-26-23 to PJM](https://www.energy.gov/ceser/federal-power-act-section-202c-pjm-interconnection-llc-pjm-order-no-202-26-23) [F];
[DOE press release of 18 May 2026: backup generation for the Mid-Atlantic](https://www.energy.gov/articles/energy-secretary-issues-emergency-order-deploy-backup-generation-mid-atlantic-amid) [F];
[Utility Dive: PJM gets emergency approval to curtail data centers, large loads during hot weather (19 May 2026)](https://www.utilitydive.com/news/pjm-doe-emergency-order-curtail-data-centers/820571/) [F];
[DOE: Order No. 202-26-33 to PJM](https://www.energy.gov/ceser/federal-power-act-section-202c-pjm-interconnection-llc-pjm-order-no-202-26-33) [F];
[DOE: Order No. 202-26-35 to PJM](https://www.energy.gov/ceser/federal-power-act-section-202c-pjm-interconnection-llc-pjm-order-no-202-26-35) [F];
[DOE: Order No. 202-26-50 (PDF)](https://www.energy.gov/documents/doe-order-no-202-26-50) [F];
[Gibson Dunn: DOE's emergency order signals a new role for data centers' backup power (May 2026)](https://www.gibsondunn.com/doe-emergency-order-signals-new-role-for-data-centers-backup-power/) [F, secondary].

### PJM's warning for summer 2027 and a Northern Virginia hold (WP42; 2026-12-18)

Result [I]: PJM's operations chief warned on 16 December 2026 that controlled
outages could start as early as summer 2027 in parts of Maryland, DC and
Northern Virginia. A new case on the shock ladder holds all new Northern
Virginia (Dominion-zone) data-center hookups from the start of 2027 to the end
of 2028. It cuts 1.2 GW of 2027 facility power and 2.5 GW of 2028 facility
power. Chips still bind in 63% of 2027 runs and 88% of 2028 runs (39% and 52%
reconciled), against 71% and 92% (46% and 57%). It does not flip either year.
No model input, grade, base number, rent figure or other case changes.

Facts [F] (pages opened; plain downloads in `data/wp42_check/`, not in git):
- PJM Inside Lines, 16 December 2026 (Mike Bryson, SVP Operations):
  controlled customer outages could occur, most likely in parts of Maryland,
  Washington DC and Northern Virginia, as early as summer 2027. About 400
  generation projects (nearly 47 GW, mostly solar) have signed agreements to
  connect but are not online. Critical transmission projects are three or
  more years late because of site permits. DOE emergency orders let PJM direct
  some large loads, data centers included, to their own backup generation,
  but such orders are "neither desired, automatic nor guaranteed". PJM says it
  needs a tool to curtail new large loads, or send them to backup power, with
  certainty.
- PJM Inside Lines, 17 December 2026 (Adam Keech, SVP Market Services): a
  road map to redesign the capacity market, on a critical path in 2027: buy
  capacity closer to need, seasonal auctions, longer commitments, better
  valuation of resources, more choices for states and suppliers, stronger
  performance incentives and consumer protections.
- Utility Dive, 17 December 2026: PJM states filed a FERC complaint on PJM's
  governance. They ask for their own filing rights under Section 205 and cite
  BAAJA. A workshop on PJM's market reforms is set for 21 December.

Facts [F, secondary] (search text): in July 2022 Dominion told data-center
firms that power for some new sites in Eastern Loudoun would be late because
of transmission limits. It lifted the pause in September 2022 and then
connected new sites in steps, with reduced allocations expected through
January 2026, until a 500 kV line in southern Loudoun is built. Bloomberg
(29 August 2024, headline) reported waits of up to seven years for large
data centers in Virginia.

Method [E on F] (unit `shocks.units.nova_hold` in
`supply/screen/inputs/screen_inputs.json`; `supply/screen/build_shocks.py`):
- Dominion-zone growth in the utility filings: 2027 +0.94 GW of peak
  (Dominion LSE 5,075 MW against our 2026 estimate of 4,505 MW; NOVEC 104
  buildings against 88, at about 19.9 MW each; other DOM-zone load +20%), of
  PJM's +4.5 GW (21%). 2028 +1.18 GW (Dominion 5,871 MW; NOVEC +16 buildings;
  other +20%) of about +7 GW (17%).
- On our P50 PJM increments (`supply/grid/inputs/grid_inputs.json`: 4.3 GW of
  peak in 2027 and 5.8 GW in 2028): 0.90 GW held in 2027 and 0.98 GW more in
  2028, so 1.88 GW of peak by the end of 2028.
- Divided by PJM's peak-to-facility ratio (`u_peak`, P50 0.75): 1.20 GW of
  facility power in 2027 and 2.51 GW in 2028. The cut comes off the grid line
  of the gap model's draws in the 20 reconciliation worlds, with the
  install-lag credit, as for the other cases. The other eleven cases do not
  change.
- An upper bound for a hold: the 2022 pause lasted about two months. If
  Dominion's 2027 filing is on a billing basis, its 2027 growth is smaller
  still.

| Case | 2027 cut (GW) | 2027 power on, P50 (P10-P90) | 2027 P(chips bind): base; inside view; reconciled | 2028 cut (GW) | 2028 power on, P50 (P10-P90) | 2028 P(chips bind): base; inside view; reconciled |
|---|---|---|---|---|---|---|
| Base (no cut) | 0.0 | 28.8 (21.9-37.4) | 71%; 65%; 46% | 0.0 | 39.8 (29.6-52.4) | 92%; 90%; 57% |
| PJM states hold 2028 hookups to 1-in-10 (WP35) | 0.0 | 28.8 (21.9-37.4) | 68%; 61%; 43% | 5.2 | 34.6 (25.5-45.7) | 81%; 77%; 44% |
| Northern Virginia holds new hookups, 2027-2028 (WP42) | 1.2 | 27.6 (20.9-35.8) | 63%; 56%; 39% | 2.5 | 37.3 (27.6-49.2) | 88%; 85%; 52% |

The hold uses 41% of the 2027 room (2.9 GW) and 21% of the 2028 room
(11.9 GW) before chips stop binding in half of the base runs.

Our read [I]:
- Northern Virginia adds little new load in 2027 in the filings: most of
  PJM's growth is in AEP's zone. So in Northern Virginia the 2027 risk is how
  sites already connected run in an emergency (backup generators,
  curtailment), not the GW switched on. That costs tokens and money, and the
  gap model does not see it.
- If PJM gets the firm tool it asks for, new hookups go on as curtailable
  load. Sites with on-site or long-running backup power gain; so do the
  on-site and backup makers (Bloom, GE Vernova, Cummins, Caterpillar).
- The market road map and the governance complaint add no GW by 2028. They
  bear on how new PJM capacity is paid for from 2029.

Bear case [I]: (1) the outages come and PJM states hold hookups across PJM,
not only in Northern Virginia. That is the WP35 PJM hold (5.2 GW in 2028;
81% and 44% reconciled), and with WP12's ERCOT pause 61% (31% reconciled).
(2) A firm curtail-or-backup tool comes with run-hour or permit limits that
make new sites wait for their own firm power; then the hold spreads to other
PJM zones in 2028.

Conviction: unchanged (high for 2026; low for the direction in 2027;
medium-low for 2028; low for 2029-2030).

Changes:
- `supply/screen/inputs/screen_inputs.json` (exact replace): unit
  `nova_hold`, a ladder case, four `_sources` entries (`pjm_bryson`,
  `pjm_keech`, `ud_pjm_governance`, `dominion_2022_pause`; 42 sources, was 38)
  and the PJM screen row (2027 and 2028 verdicts, rent column).
- `supply/screen/build_shocks.py`: the `nova_hold` unit (peak GW held divided
  by `u_peak` P50), text. The screen build and the shocks ran again (about
  90 s and 200 s): only the PJM screen row, the source count and the new case
  changed.
- `docgen/gen_summary_report.py`: the NoVA row in the shock table and the PJM
  bullet; the report and its PDF (console errors 0).
- `catalog/registry.json`: shock_ladder (title, record, source, feeds, gap).
  Catalog: 46 assets in 235 files, problems 0. The rent build ran again; its
  output is byte-identical. Audit unchanged.
- Doc: main tab (rev 1029: fourth-risk bullet, two PJM bullets, a source
  bullet, forty-seventh change log; the shock-ladder chart has the new row;
  `docgen/check_call_table.py`: bad 0), supply tab (rev 747-752: PJM screen
  row, shock-ladder script bullet), database tab (rev 150-154: two rows, the
  shock_ladder gap and the update of 2026-12-18).

How to run: `python3 -I supply/screen/build_screen.py`, then
`python3 -I supply/screen/build_shocks.py` (about 3 minutes); then the catalog
chain (catalog, rent, catalog, audit) and the summary report with its PDF. No
gap-model run.

Sources:
[PJM Inside Lines: "We Are at a Reliability Crossroads" (16 December 2026)](https://insidelines.pjm.com/we-are-at-a-reliability-crossroads/) [F];
[PJM Inside Lines: Adam Keech outlines a market reform road map (17 December 2026)](https://insidelines.pjm.com/pjms-adam-keech-outlines-market-reform-roadmap/) [F];
[Utility Dive: states file a FERC complaint over PJM governance (17 December 2026)](https://www.utilitydive.com/news/states-file-ferc-complaint-over-pjm-governance-citing-permitting-reform-law/886137/) [F];
[Data Center Dynamics: Dominion to resume connecting new Loudoun data centers](https://datacenterdynamics.com/en/news/dominion-to-resume-connecting-new-loudoun-data-centers-but-capacity-still-limited) [F, secondary];
[Data Center Frontier: Dominion resumes new connections, Loudoun faces long power limits](https://www.datacenterfrontier.com/energy/article/11436951/dominion-resumes-new-connections-but-loudoun-faces-lengthy-power-constraints) [F, secondary];
[Bloomberg: data centers face a seven-year wait for power hookups in Virginia (headline)](https://www.bloomberg.com/news/articles/2024-08-29/data-centers-face-seven-year-wait-for-power-hookups-in-virginia) [F, secondary].

### BIS remote-access rule, lasers and phones (WP41; 2026-12-18)

Result [I]: the BIS rule of 19 November 2026 moves the 2027-2028 call only a
little. It can stop chips bound for Malaysia, Indonesia, Thailand and Brazil
(and Singapore) unless the buyer's parent is in the US, and some of those
chips can go to US sites instead. At our central case (+1.2 points of global
chip GW to US sites), US chip demand rises 0.5 GW at P50 in each year, and
the chance that chips bind falls from 71% to 69% in 2027 and from 92% to 91%
in 2028. The upper bound (+4.8 points) gives 60% and 88%. TrendForce's new
laser, smartphone and chip-design releases fit our inputs. No model input,
grade, base number, rent figure or case changes.

Rule facts [F, secondary] (law-firm summaries from search text; the Federal
Register is outside this session's allowlist):
- BIS issued the interim final rule on 16 November and published it on 19
  November 2026. It rescinds the AI diffusion rule.
- Licenses, case by case, for advanced chips to or within Indonesia,
  Malaysia, Singapore, Thailand and Brazil, except for buyers whose ultimate
  parent is in the US.
- Licenses for remote access by firms headquartered in China (and other
  countries of concern) to advanced chips in third countries. Firms that give
  such firms a large volume of compute must get a BIS license within 90 days
  (about 17 February 2027). New arrangements after 19 November are covered at
  once, whenever the chips were exported. The remote-access limits do not
  appear to cover chips in the US; dynamic cloud allocation is a gray area.
- Comments close about 19 January 2027 (the firms give 18-20 January).
- [F] Epoch AI's customs data (WS12): Malaysia, Indonesia, Thailand and Brazil
  took about 4.8% of global chip power in H1 2026 (world less China's own
  chips; Singapore is not in the figure).

Method [E] (`supply/us_share/bis_check.py`):
- The script loads `model/gap_model_v4.py` up to the line that runs the base
  case, so it uses the model's own simulate() and draws (seed 20261208,
  200,000 draws, common random numbers) and writes nothing to the model's
  results. It asserts that its base equals `model/results/gap_results_v4.json`
  (US chips, power on, gap, cumulative gap, P(chips bind), idle power).
- Each case adds points to the 2027 and 2028 US share (P50, P10 and P90 alike;
  clipped to 0.5-0.85, as in the model). Central: 4.8 points x 0.5 (share of
  the region's chips bought by firms with no US parent) x 0.5 (share of the
  stopped chips that go to US sites) = +1.2. Half region: +2.4. Whole region:
  +4.8 (an upper bound, not a forecast). Nobody publishes the two 0.5 shares.
- 2029-2030 do not change: WS22 already carries the rule in its net term
  (-1.0 point in 2029 and -2.07 points cumulative in 2030, P50).

| Case | Points to US | Year | US chips P50 (GW) | Gap P50 (GW) | P(chips bind) | Idle power at year end P50 (GW) |
|---|---|---|---|---|---|---|
| Base | 0 | 2027 | 28.6 | -3.6 | 71% | 0.0 |
| Base | 0 | 2028 | 29.1 | -12.2 | 92% | 10.0 |
| Central | +1.2 | 2027 | 29.1 | -3.1 | 69% | 0.0 |
| Central | +1.2 | 2028 | 29.6 | -11.7 | 91% | 9.0 |
| Half region | +2.4 | 2027 | 29.5 | -2.6 | 66% | 0.0 |
| Half region | +2.4 | 2028 | 30.1 | -11.2 | 90% | 8.0 |
| Whole region | +4.8 | 2027 | 30.5 | -1.7 | 60% | 0.0 |
| Whole region | +4.8 | 2028 | 31.1 | -10.2 | 88% | 6.1 |

Our read [I]:
- The rule points the same way as the US-share risk the doc already flags:
  our US share is more likely too low than too high. It does not change the
  call. For scale, the model's ex_us_surge case (-3 points in 2027, -6 in
  2028) moves the other way, to 77% and 96%.
- If the stopped chips are not bought at all (the money falls with them), US
  chips do not rise and the gap does not move: that is the zero case.
- Who gains and who loses: US hosts with power ready in 2027-2028 can pick up
  some orders; hosts in Johor and the rest of the region with China-HQ tenants
  lose them. TrendForce says the wider rule could also cut demand for
  switches and optical modules if it slows data-center construction [F].

Lasers [F] (TrendForce, 16 December 2026, page opened):
- EML demand reaches 876 million units and CW-DFB demand 4.071 billion units
  by 2031 (42% and 77% a year from 2025).
- A handful of makers supply EMLs (Lumentum, Broadcom, Source Photonics,
  Mitsubishi Electric), and Nvidia, Google and Meta are locking up laser
  capacity. Source Photonics targets more than 15 million EMLs a month by
  2027; Mitsubishi Electric triples EML capacity by FY2030 against FY2026;
  Broadcom adds EML, CW-DFB and VCSEL capacity over two years; Lumentum adds
  200G-per-lane EMLs.
- [I] Not a GW limit: a lane that misses an EML goes to silicon photonics with
  CW lasers. WS5 has 296 million CW lasers made against 43 million needed in
  2027, and 2027 EML need of 96 million (73-125) against supply of 116 million
  (99-135); P(EML short) is 21% at our chips. The release supports the upper
  half of our 2027 EML supply range and the shift to CW lasers. The release
  has no split by lane speed, so the WS5 draws do not change.

Phones and memory [F] (TrendForce, 17 December 2026, page opened):
- Smartphone production was 263 million in Q3 2026 (-4.5% on the quarter,
  -19.9% on the year), as low-cost memory ran out and contract prices rose.
  TrendForce sees 1.06-1.08 billion for 2026 and more pressure in 2027 as DRAM
  prices rise in H1 2027.
- [I] That fits our 2027 mobile DRAM bit demand (0.92/0.97/1.02, -3% at P50),
  so the memory balance does not change and the memory script does not run
  again.

Chip designers [F] (TrendForce, 18 December 2026, page opened): the top ten
fabless firms took $168.57B in Q3 2026 (+81% on the year); Nvidia about
$109.08B (+104%) and Broadcom more than $24.6B (custom chips about 75% of its
AI chip sales). [I] This fits the reported results already in the money
inputs (Nvidia's Q3 FY2027 data-center revenue of $107.6B; Broadcom's FY2027
AI outlook of $125B).

Also read, no change:
- SemiAnalysis, "Ingot We Trust" (17 December 2026): solar supply; nothing
  that moves 2027-2028 AI power.
- Utility Dive (18 December 2026) [F]: construction began on Broadwing, a 400
  MW gas plant with carbon capture outside Decatur, Illinois. It will serve
  Google data centers and Archer Daniels Midland; Mitsubishi Heavy Industries
  supplies the turbines and the capture system; operation starts in 2030.
  Jefferies puts the cost above $7,000/kW, against $2,157/kW for a new
  combined-cycle plant without capture (BloombergNEF, 2025 average). [I]
  Outside 2027-2028; it shows the cost of low-carbon firm gas, not a GW
  change.

Bear case [I]: two ways to be wrong. (1) Stopped chips go to US-parent
buyers in the same region (who need no license), so the US share does not
move and the check overstates the effect. (2) The license window closes with
large halls stopped and their chips sent to US sites with power ready: the
half case (+2.4 points) gives 66% in 2027 and 90% in 2028. Even the upper
bound keeps chips the limit in most runs.

Conviction: unchanged (high for 2026; low for the direction in 2027;
medium-low for 2028; low for 2029-2030).

Changes:
- New: `supply/us_share/bis_check.py`,
  `supply/us_share/inputs/bis_check_inputs.json` (hand-kept) and the outputs
  `supply/us_share/out/bis_check.json` and `.md`. Reads the head of
  `model/gap_model_v4.py` (no writes) and `model/results/gap_results_v4.json`;
  the gap model does not run again.
- `supply/screen/inputs/screen_inputs.json`: the InP row (2027 and 2028
  verdicts, rent column) and a new `_sources` entry `tf_eml`. The screen build
  ran again (about 90 s); only the InP row changed. The shocks did not run
  (their block is unchanged).
- `supply/optics/inputs/optics_inputs.json`: a note in `lasers._basis`. The
  output does not carry it, so the optics script did not run again.
- `catalog/registry.json`: ws12_ws22_us_share (record, count + cases, source,
  feeds), moratoria_and_minerals_screen (source) and ws5_optics (source).
  Catalog: 46 assets in 235 files, problems 0. The rent build ran again; its
  output is byte-identical. Audit unchanged.
- Doc: supply tab (rev 742-746: InP row and its source, a new check
  subsection with a table, a US-share signpost), main tab (rev 1028: TSMC
  signpost, sources, forty-sixth change log; `docgen/check_call_table.py`:
  bad 0), database tab (rev 149: ws12_ws22_us_share and moratoria rows, file
  count, update of 2026-12-18).

How to run:
`python3 -I supply/us_share/bis_check.py supply/us_share/inputs/bis_check_inputs.json supply/us_share/out`
(about 4 s, after the gap model); then the catalog chain (catalog, rent,
catalog, audit).

Sources:
[Akin Gump: BIS interim final rule on remote access, five countries added, AI diffusion rule rescinded](https://www.akingump.com/en/insights/alerts/bis-issues-interim-final-rule-restricting-remote-access-to-advanced-semiconductors-adding-five-countries-to-advanced-computing-license-requirements-and-formally-rescinding-ai-diffusion-rule);
[Norton Rose Fulbright: US expands advanced computing export controls (December 2026)](https://www.nortonrosefulbright.com/en/insights/publications/2026/12/us-expands-advanced-computing-export-controls-to-address-remote-access-and-diversion-risks);
[Cassidy Levy Kent: Commerce begins enforcing new remote-access controls](https://www.cassidylevy.com/news/commerce-begins-enforcing-new-remote-access-controls-on-advanced-chips/);
[TrendForce: top ten IC design houses, Q3 2026 (18 December 2026)](https://www.trendforce.com/presscenter/news/20261218-13365.html);
[TrendForce: smartphone production, Q3 2026 (17 December 2026)](https://www.trendforce.com/presscenter/news/20261217-13359.html);
[TrendForce: EML and CW-DFB lasers (16 December 2026)](https://www.trendforce.com/presscenter/news/20261216-13355.html);
[Utility Dive: construction begins on a large gas plant with carbon capture (18 December 2026)](https://www.utilitydive.com/news/construction-begins-on-large-gas-plant-with-carbon-capture-possibly-a-firs/886295/);
[SemiAnalysis: Ingot We Trust (17 December 2026)](https://newsletter.semianalysis.com/p/ingot-we-trust-musks-moves-towards).

### Labor: mechanical crews against electricians (WP40; 2026-12-18)

Result [E]: electricians stay the trade that binds first. In 50,000 seeded
draws on our build, mechanical crews (plumbers and pipefitters, HVAC
mechanics and sheet metal workers) bind in 8% of runs in 2027 and 15% in
2028; electricians bind in 13% and 21% of the same runs (WS9's own figures:
12% and 20%). Both trades bind in the same high-build runs, so adding
mechanical crews lifts WS9's P(bind) from 12% to 15% in 2027 and from 20% to
23% in 2028 (either year: 21% to 24%). No model input, grade, base number or
case changes. This closes the gap that WP39 left open ("WS9 models
electricians only").

Facts [F, secondary] (search text; bls.gov is outside this session's
allowlist):
- BLS Occupational Outlook Handbook: plumbers, pipefitters and steamfitters
  held about 510,600 jobs in 2025 (+7% to 2035); plumbing, heating and
  air-conditioning contractors employ 65% and 8% are self-employed. HVAC
  mechanics and installers held about 440,900 jobs in 2025 (+11% to 2035);
  the same contractors employ 68% and 6% are self-employed. Sheet metal
  workers held about 127,000 jobs in 2024 (+2% to 2034); the search text did
  not give their employers, so the construction share (55-75%) is our
  judgment (S).
- Texas: about 31,900 HVAC mechanics (BLS OEWS table; location quotient 0.90)
  and about 44,100 plumbers and pipefitters (a secondary site citing BLS; one
  scraped table put the same figure under another state, so it is uncertain),
  against 71,000 electricians (WS9).
- SemiAnalysis (12 December 2026): mechanical work takes about 23% of site
  hours and electrical about 40%; fewer HVAC mechanics than electricians can
  do data-center work (no figure in the free part).
- Field reports: a staffing executive puts electricians first and mechanical
  trades second at sites, and says a shift to liquid cooling is "putting a
  lot more pressure on mechanical trades" (Insurance Journal, 8 July 2026);
  a search summary cites Uptime Institute on a shortage of HVAC technicians
  with liquid-cooling experience (the page that carries the quote was not
  identified); MarketScale reports that mechanical trades constrain the
  North Texas build.

Method [E] (`supply/labor/mechanical_check.py`, seed 20261218):
- Electricians: need = a two-piece lognormal fitted to WS9's P10/P50/P90
  (correlation 0.8 between 2027 and 2028, as in WS9); cap = the max share
  (15/20/28%) x the construction-electrician pool (WS9's P10/P50/P90). This
  reduced form gives 13% and 21% against WS9's 12% and 20%; the lift is
  read as a ratio and put on WS9's figures.
- Mechanical need = electrician need x [(1 - plant share) x campus ratio +
  plant share x plant ratio]. Campus ratio 0.50/0.575/0.75 (SemiAnalysis's
  23% against 40%; liquid cooling pushes it up, prefab down; S for the
  range). Plant ratio 1.0/1.4/2.0 (pipefitters lead at gas-plant builds; S).
  Plant share = WS9's P50 on-site share of need (10.8% in 2027, 12.9% in
  2028).
- Mechanical pool = BLS jobs x (contractor + self-employed shares), plus
  sheet metal x its construction share: 373,000 + 326,000 + 83,000 = 782,000
  (2025), against WS9's 603,000 construction electricians; growth 0.4/0.8/1.5%
  a year.
- Mechanical cap = the same max-share draw x the relative capable share
  (0.50/0.75/1.00; S: no public figure) x the pool.

| Year | Trade | Need, thousand FTE | Cap, thousand FTE | Need / cap | P(bind) |
|---|---|---|---|---|---|
| 2027 | Electricians | 76 (44-127) | 128 (95-178) | 0.58 (0.31-1.08) | 13% |
| 2027 | Mechanical crews | 52 (30-90) | 120 (72-186) | 0.44 (0.22-0.93) | 8% |
| 2028 | Electricians | 92 (54-153) | 132 (98-184) | 0.69 (0.37-1.26) | 21% |
| 2028 | Mechanical crews | 65 (37-112) | 121 (73-188) | 0.54 (0.27-1.14) | 15% |

Our read [I]:
- One judgment drives the answer: the relative capable share. Mechanical
  crews become the tighter trade only below about 0.57 (2028 break-even,
  P50; 0.48-0.70), which happens in 22% of 2028 runs. P(mechanical binds in
  2028) is 50% at 0.4, 32% at 0.5, 20% at 0.6, 10% at 0.75 and 3% at 1.0.
- With a separate max-share draw for the mechanical trades (less overlap),
  WS9's 2028 P(bind) with mechanical crews is 26% (central: 23%).
- Texas is about 10% tighter on mechanical crews than the US: 1.07
  plumbers, pipefitters and HVAC mechanics per electrician, against 1.18. At
  SemiAnalysis's Texas peak (46,000 electrician seats, December 2027),
  mechanical seats are about 31,000: 41% of the state's plumbers,
  pipefitters and HVAC mechanics, against 65% of its electricians.
- Rent does not change: the wage-premium part of the labor link (2026 P50
  $6.0B) is already about twice the electricians' premium alone ($2.9B), so
  it covers mechanical crews.

Bear case [I]: a low capable share (0.5) and heavy liquid cooling (campus
ratio 0.75) together. Mechanical crews then bind in 45% of 2028 runs and
labor as a whole in about 41%, twice the central case. National counts also
miss two things: BLS lumps residential plumbers with industrial pipefitters,
and the last weeks of a build need a few factory-trained HVAC technicians to
commission chillers and coolant units. Both are local delay risks.

Conviction: unchanged (high for 2026; low for the direction in 2027;
medium-low for 2028; low for 2029-2030). Labor stays a cost and a local
delay risk, not a GW limit, in the central case.

Changes:
- New: `supply/labor/mechanical_check.py`,
  `supply/labor/inputs/mechanical_inputs.json` (hand-kept) and the outputs
  `supply/labor/out/mechanical_check.json` and `.md`. Reads
  `supply/labor/out/labor_balance.json` and `labor_outside_check.json`; the
  labor model does not run again.
- `catalog/registry.json`: ws9_labor (record, count + occupations, source,
  feeds). Catalog: 46 assets in 231 files, problems 0. The rent build ran
  again; its output is byte-identical. Audit unchanged.
- Doc: supply tab (rev 739-741: a new check subsection with a table, the
  WP39 caveat bullet, the first "What it means" bullet, scripts and
  sources), main tab (rev 1026: bottom-line clause, sources, forty-fifth
  change log; `docgen/check_call_table.py`: bad 0), database tab (rev 145:
  ws9_labor row, file count, update of 2026-12-18).

How to run:
`python3 -I supply/labor/mechanical_check.py supply/labor/inputs/mechanical_inputs.json supply/labor/out`
(under 1 s); then the catalog chain (catalog, rent, catalog, audit).

Sources:
[BLS OOH: plumbers, pipefitters and steamfitters](https://www.bls.gov/OOH/construction-and-extraction/plumbers-pipefitters-and-steamfitters.htm);
[BLS OOH: HVAC mechanics and installers](https://www.bls.gov/OOH/installation-maintenance-and-repair/heating-air-conditioning-and-refrigeration-mechanics-and-installers.htm);
[BLS OOH: sheet metal workers](https://www.bls.gov/ooh/construction-and-extraction/sheet-metal-workers.htm);
[BLS OEWS: HVAC mechanics by state](https://www.bls.gov/OES/Current/oes499021.htm);
[America by Numbers: Texas plumbers](https://americabynumbers.com/salary/plumbers-pipefitters-and-steamfitters-employment-outlook-in-texas/);
[Insurance Journal (8 July 2026)](https://www.insurancejournal.com/news/national/2026/07/08/876657.htm);
[MarketScale: North Texas data centers boom, mechanical trades constrain](https://www.marketscale.com/industries/engineering-and-construction/texas-data-center-boom-mechanical-contractors-workforce-bottleneck.md);
[SemiAnalysis: Is the US Running Out of People to Build Datacenters? (12 December 2026)](https://newsletter.semianalysis.com/p/is-the-us-running-out-of-people-to).

### Labor: SemiAnalysis's labor model against ours, and stale WS9 numbers fixed (WP39; 2026-12-18)

Result [E]: no model input, grade, base number or case changes.
SemiAnalysis's bottom-up labor model (newsletter of 12 December 2026), put
on our power-on path, agrees with WS9 on five tests: electrician hours per
facility MW, electricians needed in 2028, the electricians that sites can
draw at today's pay, need over draw, and the wage-premium rent. Electricians
stay a cost and a local delay risk in 2027-2028, not a GW limit. The two
views differ on the build (SemiAnalysis adds 1.4-1.7x our 2027 power), not
on the labor math.

Facts [F, secondary] (the free part of the post, read in full from the
newsletter feed):
- Intensity: 22,400 craft hours per MW of critical IT (16 projects,
  5,000-35,000; legacy builds about 15,000). The electrical trade takes about
  40% of site hours and mechanical about 23%. Electricians are about 31% of
  the craft workers at the November 2028 peak; helpers and other electrical
  roles make up the rest of the electrical trade's 40%.
- Build: US critical IT grows from 39 GW (end 2025) to 269 GW (2030), with
  about 34 GW added in 2027 (the reconciliation already holds these).
- Demand: about 510,000 craft workers in December 2028 (563,000 if
  stick-built); about 160,000 electricians in November 2028, its busiest
  month.
- Supply: 757,000 wage-and-salary electricians; about 75% work in
  construction and about half of those can do data-center work; the
  deployable pool is about 235,000 (late 2026), 254,000 (early 2028) and
  260,000 (November 2028).
- Pay: today's on-site premium is +142% over the state median electrician
  wage (with overtime and per diem). Pay alone needs +160% in the busiest
  month (central travel) or +138% (high travel); the full toolbox needs +99%
  to +131%. At today's pay, 32,000 seats stay empty with low travel, 14,000
  with central travel and none with high travel.
- Capex: $10.3M per MW (air-cooled) to $15.0M per MW (liquid-cooled AI
  campus); labor adds about $1.7M per MW of IT ($0.48M of extra hours, $0.78M
  of premium, $0.48M of contractor overhead).
- States: Texas needs about 46,000 electrician seats at its peak (December
  2027), Ohio and Virginia about 14,000 each (November 2028); Virginia's
  deployable local pool is about 7,700.
- Contractors: since March 2026, Sterling, Comfort Systems and EMCOR backlogs
  grew about 60% on average and operating margins rose about 170 bp; Sterling
  hires about 80 electricians a week in Texas. All-in-one modules (for
  example Vertiv OneCore) remove about 63% of MEP field hours.
- Slips: TeraWulf moved its first CB-5 hall at Lake Mariner from the second
  half of 2026 to early January 2027, and its CTO named electrical labor as a
  factor. The commutable area around Meta's Richland Parish site can absorb
  about 2,300 more workers, against a site peak above 7,500.
- Faster case (US additions +50% in 2029, +40% in 2030, +20% a year after):
  demand passes the deployable pool in April 2030, and a structural shortage
  starts by February 2032 even with the full toolbox.
- SemiAnalysis's conclusion: labor is a logistics problem, not a structural
  bottleneck for the next two years; at worst, travel delays a project by a
  couple of months.

Our check [E] (`supply/labor/out/labor_outside_check.json`; MW of IT to
facility MW at 1.2-1.456; 40-60% of the premium as rent):

| Test | SemiAnalysis on our build | Ours (WS9) |
| --- | --- | --- |
| Electrician hours per facility MW | 4,154-5,787 | 4,797 (2,745-7,957) for 2026 builds; 4,402 for 2028 |
| Electricians needed, 2028 | 87,000-121,000 | 92,000 (54,000-153,000) |
| Electricians that sites can draw at today's pay, 2028 | 128,000 / 146,000 / 160,000+ | cap 133,000 (99,000-185,000) |
| Need over draw, 2028 | 0.54-0.94 (on its own build: 1.10) | 0.69 at P50; binds in 20% of 2028 runs |
| Wage-premium rent, 2027 / 2028 ($B) | 6-11 / 9-16 | 11 / 14 at P50 (whole labor link 19 / 23) |

Our read [I]:
- 2027-2028: unchanged. Labor binds in 21% of runs (12% in 2027, 20% in
  2028); in that case chips still bind in 62% of 2027 runs and 84% of 2028
  runs.
- Hot spots: at SemiAnalysis's peaks, Texas, Ohio and Virginia need 69%, 53%
  and 73% of our state electrician estimates, so these states depend on
  travelers too, not only the remote mega-sites of WS9.
- Rent: the crews (the premium), the contractors that gather them (Sterling,
  Comfort Systems, EMCOR, IES, MYR Group, Quanta, Primoris) and the makers of
  prefab modules share it. The rent model's labor link ($19B in 2027, $23B
  in 2028 at P50) does not change.
- Gap: on all trades, SemiAnalysis's hours are 15,385-18,667 per facility
  MW, 1.42-1.73x our median of 10,821 (our P90 is 17,348). WS9 models
  electricians only, so a squeeze on mechanical crews is not tested.

Fixes [E]: the supply tab's electrician section and chart showed an earlier
run of the labor model. They now match `supply/labor/out/labor_balance.json`
(model v4.11): the need table (2028: 92.0k, was 94.4k), the chart (2028 need
92.0k, was 94.2k; cap 132.9k, was 133.8k), the need growth (+18,700 /
+27,300 / +15,600 FTE, was +18,500 / +27,500 / +18,000), the sensitivities,
the Census check (model 47,900, was 47,500) and the slip if labor binds
(2027: 4.4 GW, was 4.3; 2028: 6.4 GW, was 6.9; mean change in 2029: -0.6 GW,
was -1.7). Main tab: 15-58% of a small state's electricians (was 15-55%) and
12% of construction electricians in 2027 (was 13%). Supply tab: the
trackers script note says 32 releases (was 33, missed in WP38). The labels
"(model v4.9)" on the labor and transformer cases now say v4.11; the case
values are the same in both versions.

Changes:
- New: `supply/labor/outside_check.py`,
  `supply/labor/inputs/outside_check_inputs.json` (hand-kept) and the outputs
  `supply/labor/out/labor_outside_check.json` and `.md`. No random draws. The
  labor model itself does not run again (a re-run moves its outputs by 0.1k
  of rounding).
- `supply/rent/inputs/rent_inputs.json` (exact replace, text only): the
  wage-premium and contractor bases cite the check. The rent build ran again;
  only those two basis lines change.
- `catalog/registry.json`: ws9_labor (record, count, source, host, as-of
  2026-12-18, feeds). Catalog: 46 assets in 227 files.
- Doc: supply tab (the electrician section's numbers and chart, a new check
  subsection, scripts and sources; the transformer case labels; the trackers
  note), main tab (bottom-line clause, credit bullet, trackers cell, sources,
  forty-fourth change log), rent tab (labor row evidence), database tab
  (ws9_labor row, file count, update of 2026-12-18).

Bear case [I]: SemiAnalysis's own build, 1.4-1.7x ours in 2027, needs more
electricians than sites can draw at today's pay (1.10). If the build runs at
that pace, labor binds more often than in our 21% of runs, and the slip falls
on Texas, Ohio and Virginia too, not only on remote sites. A squeeze on
mechanical crews is outside our model.

Conviction: unchanged (high for 2026; low for the direction in 2027;
medium-low for 2028; low for 2029-2030).

How to run:
`python3 -I supply/labor/outside_check.py supply/labor/inputs/outside_check_inputs.json supply/labor/out`
(under 1 s; reads `supply/labor/out/labor_balance.json`,
`model/results/gap_results_v4.json` and `supply/rent/out/rent_balance.json`);
then the catalog chain (catalog, rent, catalog, audit).

Sources:
[SemiAnalysis: Is the US Running Out of People to Build Datacenters? (12 December 2026)](https://newsletter.semianalysis.com/p/is-the-us-running-out-of-people-to).

### News sweep: the federal permitting law, Louisiana's approval for Meta, gas-plant prices and the trackers (WP38; 2026-12-18)

Result [I]: no model input, grade, base number or case changes. The new
federal permitting law (BAAJA) adds no GW in 2027-2028: equipment, crews and
utility work set the pace, not federal permits. Its transmission parts need
FERC rules first, so most new lines from them come after 2030; it lowers the
risk that lawsuits delay gas plants, pipelines and lines in 2029-2030, which
supports the WS19 grid path. New data centers pay more for the grid (about
$55B in one rough estimate, about 1% of our buyers' AI capex for 2028-2030 of
$5.8T at P50). Louisiana's approval of Entergy's Project Evest backs Meta's
Richland Parish campus beyond 2028 and supports MISO's 2029-2030 path; we
found no plant dates, so no number moves.

Facts [F, secondary] (Utility Dive pages read with plain requests; search
text where marked):
- BAAJA (Bipartisan American Affordability and Jobs Act): Congress passed it
  on 1 December 2026 and the President signed it on 3 December. Lawsuits on
  federal approvals must come within 150 days; NEPA, Clean Water Act,
  Endangered Species Act and historic reviews get narrower; issued permits
  are protected. FERC gets backstop siting for interstate lines when a state
  does not act for a year; incumbents lose the federal right of first
  refusal; grid operators must join transmission planning and generator
  hookup studies (Section 2106, on SPP's Consolidated Planning Process). Data
  centers pay for their use of the existing grid and the upgrades they
  cause. Search text: FERC must revise its transmission pricing within 90
  days (about 3 March 2027); loads of 20 MW or more post financial assurance;
  non-firm service gets a lower rate; states keep authority over how large
  loads are served; one rough estimate puts the new charges at about $55B.
  FERC has more than 10 actions to take, with staff limits; stakeholders may
  ask FERC to delay or narrow its large-load show-cause dockets. Huron (in
  Utility Dive): permitting is not the binding constraint now; supply chains
  and labor are.
- Project Evest: the Louisiana PSC voted 4-1 on 16 December 2026 for Entergy
  Louisiana's $16B plan: seven gas plants of about 5.3 GW (5.2 GW in the March
  2026 announcement), three batteries, a new substation and more than 250
  miles of lines (240 in March) for Meta's Richland Parish campus; a 20-year
  minimum bill; more than $4B of Meta money for lines and substations; a
  separate 4-1 vote lets Entergy buy the 1.26 GW Cottonwood plant in Texas.
  With the three plants approved in 2025 (about 2.3 GW), the campus has 10
  plants and more than 7 GW; Meta says about 5 GW goes to compute. Search
  text: the first two plants are due by late 2028 and a third by the end of
  2029; we found no dates for the seven new plants.
- Gas-plant prices: LG&E and KU (PPL) put comparable new combined-cycle
  projects at $3,000-3,200/kW (was $2,800-3,000 two months before); Mill
  Creek 6 (645 MW) rose 19% to $1.68B (about $2,600/kW) after EPC bids; new
  units online Q2 2030 (E.W. Brown 12) and Q2 2031 (Mill Creek 6); their
  load pipeline is 12.4 GW, 11.1 GW of it data centers (filing of 30
  November).
- Also seen, no change: the Georgia PSC made large loads pay more of the
  fuel costs they cause (16 December; base rates frozen through 2028); 13
  groups asked DOE for transition periods in the foreign grid-equipment
  rules due by 24 December (row 25 (f)).

Our read [I]:
- 2027: no effect on GW switched on.
- 2028: small. Fewer lawsuit delays for plants and pipelines with federal
  permits; cost rules and financial assurance can thin speculative queue
  entries, as Texas's Batch Zero audit did, which helps real projects move.
- 2029-2030: supports the grid path but adds no GW; the law gives non-firm
  service a lower rate, which backs the flexible-hookup upside of WP35, but
  FERC may fold its large-load dockets into the new rules, so that upside can
  come later.
- Rent: transmission builders (including new entrants), utilities with large
  capital plans, and makers of transformers, conductors and HV gear gain;
  new data centers pay more. Utility gas ordered now lands in 2030-2031 at
  $3,000-3,200/kW, so grid power costs more; the GW we count for 2029-2030
  do not change.

Changes:
- `supply/trackers/inputs/trackers_inputs.json` (exact replace): as-of date
  2026-12-18 (was 2026-12-11); the Texas row (latest, name, watch levels, two
  new dates: ERCOT withdrawals 2027-01-29, FERC pricing about 2027-03-03);
  the Micron row (fiscal Q1 2027). The trackers build ran again; only these
  two rows change in `trackers_table.md`.
- `supply/screen/inputs/screen_inputs.json` (exact replace): a `baaja` screen
  row and four sources. The screen build ran again; only the screen rows and
  sources change. The shock ladder does not read them.
- `supply/grid/inputs/grid_inputs.json` (MISO 2029-2030 basis, text) and
  `supply/turbines/inputs/turbines_inputs.json` (combined-cycle prices,
  text): the grid and turbine builds give the same output.
- `catalog/registry.json`: trackers as-of date 2026-12-18.
- Doc: supply tab (trackers table, screen row and its sources, MISO cell),
  main tab (forty-third change log), database tab (update of 2026-12-18).

Bear case [I]: the law's cost rules raise the price of grid power for new
data centers and can slow hookups while FERC writes them; if FERC makes new
loads wait for financial assurance or new studies in 2027-2028, the 2028 PJM
and MISO lines can slip (test in WORKPLAN row 57 (b)).

Conviction: unchanged (high for 2026; low for the direction in 2027;
medium-low for 2028; low for 2029-2030).

How to run:
`python3 -I supply/trackers/build_trackers.py supply/trackers/inputs/trackers_inputs.json supply/trackers/out`;
`python3 -I supply/screen/build_screen.py` (about 80 s); then the catalog
chain (catalog, rent, catalog, audit).

Sources:
[Utility Dive: how the permitting law creates opportunity and risk for electric utilities (15 December 2026)](https://www.utilitydive.com/news/how-the-permitting-law-creates-opportunity-and-risk-for-electric-utilities/877355/);
[Utility Dive: FERC to flex new transmission powers (11 December 2026)](https://www.utilitydive.com/news/ferc-to-flex-new-transmission-powers-but-staffing-limits-pose-challenge-o/876930/);
[Utility Dive: the most consequential part of BAAJA (17 December 2026)](https://www.utilitydive.com/news/new-power-plants-wait-years-to-connect-to-the-grid-one-overlooked-provisio/875834/);
[Baker Donelson: key changes to transmission permitting and large-load customers](https://www.bakerdonelson.com/bipartisan-american-affordability-and-jobs-act-key-changes-to-transmission-permitting-and-large-load-customers);
[EC&M: Congress passes major permitting reform bill](https://www.ecmweb.com/power-quality-reliability/article/55422525/congress-passes-major-energy-and-infrastructure-permitting-reform-bill);
[BizPac Review: the $55B estimate](https://www.bizpacreview.com/2026/11/25/senate-deal-headed-to-house-could-make-data-centers-pay-55-billion-for-power-lines-1668976/);
[Utility Dive: Louisiana regulators greenlight 7 new Entergy gas plants for Meta (17 December 2026)](https://www.utilitydive.com/news/louisiana-psc-approves-52-gw-entergy-gas-plants-for-meta-data-center-campu/886172/);
[Tom's Hardware: Meta will fund seven new gas plants (28 March 2026)](https://www.tomshardware.com/tech-industry/artificial-intelligence/meta-will-fund-seven-new-gas-plants-to-power-its-7gw-louisiana-data-center);
[Fortune: Meta's 10 gas plants for Hyperion](https://fortune.com/2026/03/27/meta-hyperion-10-gas-power-plants-louisiana-entergy/);
[IEEFA: Entergy's natural gas buildout (November 2026)](https://ieefa.org/sites/default/files/2026-11/Entergy%27s%20Natural%20Gas%20Buildout_November%202026.pdf);
[Utility Dive: PPL utilities disclose 19% cost increase (7 December 2026)](https://www.utilitydive.com/news/ppl-utilities-disclose-19-cost-increase-for-kentucky-gas-fired-power-proje/876540/);
[Utility Dive: Georgia PSC orders large loads to cover more fuel costs (16 December 2026)](https://www.utilitydive.com/news/georgia-psc-orders-large-load-customers-to-cover-additional-fuel-costs/886040/);
[Utility Dive: power groups ask DOE to avoid blanket restrictions (14 December 2026)](https://www.utilitydive.com/news/power-groups-call-on-doe-to-avoid-blanket-restrictions-on-foreign-parts/877209/).

### Texas: ERCOT restarts energizations for verified base load (WP37; 2026-12-18)

Result [F/I]: ERCOT's presentation for the PUC open meeting of 17 December
(PUC Project 59142, item 108, filed 16 December) says that "the energization
process resumes for Large Loads classified as Base Load" that meet the
conditions of Planning Guide Section 9.6 and complete the energization
checklist. The pause on approvals to energize (from 3 August 2026) has ended
for verified base load. We found no commission order by 18 December, 16:20
UTC. The December classes widen the 2028 ERCOT cover: the data-center base
load for the 2028 study year is 21.2-23.6 GW (was 13.3-22.4 GW), so the
ledger's cover holds unless more than 60% of it slips or fails (was 36%).
The 2028 evidence grades do not change (grades 1 and 2: 22.1 GW, 56%), and
no model input, base number or case changes. The restart backs the model's
3.8 GW of ERCOT grid hookups for 2027. The case "ERCOT pause to mid-2027" is
now less likely; a new stop by the governor-elect (from 19 January 2027)
would bring it back.

Facts [F] (ERCOT and PUC files, read with plain requests):
- Batch Zero after verification (audit of 10 December, Table 1): base load
  208 loads, 72,776 MW; studied load 136 loads, 107,296 MW; 18 loads
  (11,237 MW) disqualified (12 base, 6 studied); excluded load 321.2 GW
  (406 projects). Base classes: (a) energized before 25 March 2022, 9,022 MW;
  (b) energized after, 15,496 MW; (c) in the May 2026 QSA/IVRT or earlier,
  6,604 MW (17 loads); (d) Permian Basin Reliability Plan, 3,056 MW;
  (e) Advancing, 31,215 MW (57 loads; 12 more, 7,589 MW, failed);
  (f) Committed, 6,183 MW; (g) net metering, 1,200 MW.
- By study year (slide 6, read from the image): classes e+f+g request
  23,586 MW by 2028, 28,480 by 2029, 31,496 by 2030 and 32,651 by 2031;
  4,986 MW of (d), (e) and (f) loads wait for a transmission project in 2028.
  Stored as the cross-check `ercot_batch_zero_by_year_mw` in
  `supply/grid/inputs/grid_inputs.json`.
- Schedule: withdrawals and cuts until 29 January 2027; study start cases
  15-22 January; the commission decides contested cases by 31 March; study
  report 8 October 2027 (the Planning Guide date was 9 April); commitment
  deadline 7 December 2027; final transmission plan 6 March 2028; ERCOT
  board April 2028.
- ERCOT's large-load page: the energization request forms (standalone and
  co-located) were revised on 15-17 December. They ask whether the load
  qualified as base load in Batch Zero and, under Texas Utilities Code
  37.0561(e), whether on-site backup can serve at least 50% of on-site
  demand, how fast the load can curtail and how fast the backup starts.
- Utility Dive (11 December) on ERCOT's data-center report: two-thirds of
  the 429 sites have no end-use customer under contract; large loads are
  three times as likely as medium loads to have one (35% against 11%).

Two fixes:
- The site ledger's stored 2028 outside median was 52.0 GW: the ledger had
  not run since WP29 added Rystad's outlooks to the reconciliation. It now
  reads 49.1 GW, the same as `recon/` and the doc. The summary report's 2028
  bullet and its site check now say 49.1 GW.
- Two readings of the 10 December audit were wrong. Table 1 gives qualified
  and disqualified loads in separate columns, so the base load not yet on is
  48.3 GW (c+d+e+f+g), not 40.7 GW (WS19 took the 7.6 GW that failed out a
  second time). And 208 loads (72.8 GW) qualify as base load; the 17 loads
  (6.6 GW) that we gave as base load are only class (c). Fixed in the
  supply tab, the main tab's swing factors, the WS19 basis in
  `supply/grid/inputs/grid_inputs.json`, the docstring of
  `model/gap_model_v4.py` and the ledger's ERCOT region note. Earlier
  README sections keep their old text.

Side run [I] on the corrected pool (a copy of the tree in the scratchpad,
not the repo): the WS19 rule (data centers 70-75% of the pool, less WS11's
8.6 GW, 75-85% of the rest over 2029-2031) gives 6.3-7.8 GW a year on
48.3 GW, against 5.5-6 GW on 40.7 GW. With the ERCOT 2029-2030 triangles
x 1.263 (6.9 and 7.6 GW, was 5.5 and 6.0), `supply/grid/build_grid.py` and
`model/gap_model_v4.py` give:

| | 2029 base | 2029 corrected pool | 2030 base | 2030 corrected pool |
|---|---|---|---|---|
| US grid hookups, GW (P50) | 27.6 | 29.0 | 30.3 | 31.9 |
| P(chips bind), base view | 90.0% | 92.1% | 83.2% | 85.4% |
| P(chips bind), inside view | 88.2% | 89.7% | 80.8% | 82.4% |

2026-2027 do not move; 2028 moves by 0.002 (92.4% to 92.6%). We keep the
model's triangles [E]: ERCOT's requests in classes e+f+g grow only 4.9 GW in
2029 and 3.0 GW in 2030, our adds already reach 36%, 50% and 64% of those
requests by 2028-2030, only 35% of large-load capacity has a customer under
contract, and the final transmission plan comes in March 2028. So the
2029-2030 power line holds about 1.5 GW a year of ERCOT upside that we do not
take, and the chance that chips bind in 2029-2030 is about 2 points higher
on the corrected pool. WORKPLAN row 56 (a) tests it against ERCOT's
project-level data (January 2027).

Changes: `sites/inputs/utility_evidence.json` (hand-kept; ERCOT
`dated_by_end_2028_gw` [21.2, 23.6], note, basis, caveat, two facts, a Texas
state-rule entry); `sites/site_ledger.py` (two text lines); the ledger and
its report; `docgen/gen_summary_report.py` (the 17 December catalyst row and
the ERCOT Batch Zero row, now "29 Jan to 31 Mar 2027");
`supply/standby/inputs/standby_inputs.json` (a sentence on the backup
questions in the forms); `supply/grid/inputs/grid_inputs.json` (basis text
and the new cross-check; the grid build ran again and only the cross-check
is new in `grid_balance.json`); `supply/bridge_to_grid/inputs/bridge_inputs.json`
(the new study dates, text only); the catalog (46 assets in 223 files,
problems 0). Rent and audit outputs do not change.

Bear case [I]: the governor-elect has promised a stop on new large
data-center loads; a stop from 19 January into the second half of 2027
moves Texas load from 2027 into 2028 (the ladder's `ercot_pause_mid2027`
case), and a stop to the end of 2028 is WP12's 45% reconciled case.
Withdrawals by 29 January and the contested cases (decided by 31 March) can
cut the 2028 classes; below 8.5 GW, ERCOT 2028 leaves grade 2 (WORKPLAN row
34 (b), from 2027-02-01 12:00 UTC). The forms ask about backup; they do not
require it.

Conviction: unchanged. 2027 low (direction), 2028 medium-low, 2026 high,
2029-2030 low.

How to run (from `ai-power-vs-chips/`):

```
python3 -I sites/site_ledger.py data/epoch_20261215
python3 -I supply/grid/build_grid.py supply/grid/inputs/grid_inputs.json supply/grid/out/grid_balance.json
python3 -I docgen/gen_summary_report.py && node docgen/render_report_pdf.js --shots <dir>
python3 -I catalog/build_catalog.py
python3 -I supply/rent/build_rent.py supply/rent/inputs/rent_inputs.json supply/rent/out/rent_balance.json
python3 -I catalog/build_catalog.py && python3 -I catalog/build_audit_2027_2028.py
```

Sources: [PUC Project 59142, item 108 (ERCOT presentation for the open
meeting of 17 December 2026)](https://interchange.puc.texas.gov/Documents/59142_108_1710810.PDF);
[ERCOT large-load integration page and forms](https://www.ercot.com/services/rq/large-load-integration);
[ERCOT Batch Zero verification and audit report (10 December 2026)](https://www.ercot.com/files/docs/2026/12/10/Batch_Zero_Verification_and_Audit_Report_2026-12-10-.pdf)
and [its cover letter](https://www.ercot.com/files/docs/2026/12/10/Cover-Letter-for-PUC-Filing-of-Batch-Zero-Eligibility-Verification-and-Audit-Report.pdf);
[ERCOT calendar, PUCT meeting of 17 December 2026](https://www.ercot.com/calendar/12172026-PUCT-Meeting);
[Utility Dive, 11 December 2026](https://www.utilitydive.com/news/most-data-centers-planned-texas-no-end-use-customer-under-contract-ercot/877057/)
[F, secondary for the report's figures]; build.inc on the nine Batch Zero
data centers (search text, not opened):
https://build.inc/insights/ercot-energize-nine-batch-zero-data-centers

### Generator-set makers in the rent model (WP36; 2026-12-18)

Result [E/I]: the four large Western makers of standby generator sets
(Caterpillar power generation, Cummins Power Systems, Rolls-Royce Power
Systems (mtu), Generac commercial and industrial) earn about $3.1 B a year
above a normal margin (P10-P90 $2.6-3.6 B), and about $1.4 B ($1.1-1.8 B) of
it on data-center sales: about 8% of the power side's rent now ($40.7 B). The
link sets timing, not money: a site without its sets cannot switch on. The
makers' order books, full into 2028, fit a higher generator cover than our
base. Summed over 2026-2028, all makers' output (121.5 GW of sets, P50) is
1.32x the need at the base cover, 1.19x under grid rules and 0.92x at full
backup, and US supply meets US need only at a cover of 0.65-0.81 MW of sets
per MW (base 0.35). Either buyers keep more cover than our base (then the
ladder's "cover at half" case applies: chips bind in 53% of 2027 runs, 32%
reconciled; base 71% and 46%), or they order ahead of need (then the makers
face an order gap in 2028). It is a memo row: no pool, link, case or world
output changes, and no model input, grade, base number or case changes.

Facts [F2, search text]:
- Cummins Q3 2026: Power Systems sales $2.29 B (+15%), EBITDA $582 M (25.4%;
  22.9% a year before); full-year guide sales +15-18% and EBITDA 25.1-25.6%;
  about $200 M of sales moved from Q3 to Q4 on supply limits.
- Caterpillar Q3 2026: power generation sales $3.42 B (+30%, data-center
  customers); Power & Energy sales $8.78 B (+18%) and profit $2.14 B (24.4%;
  21.9% a year before); backlog $78 B, nearly double a year before; capacity
  is "the top pacing factor".
- Rolls-Royce H1 2026: Power Systems underlying operating margin 20.3%
  (15.3% a year before), organic revenue +28%, data-center order book up by
  more than half, orders taken for 2028.
- Generac Q3 2026: net sales $1.29 B (+16%), commercial and industrial $553 M
  (+28%), adjusted EBITDA $256 M (19.8%); data-center backlog about $4.5 B,
  part of it an Amazon agreement.

Method [E]: memo `standby_gensets` in `supply/rent/inputs/rent_inputs.json`
(hand-kept; four parts with revenue, margin now, normal margin and
data-center share as [P10, P50, P90]) and its code in
`supply/rent/build_rent.py` (its own random stream, `memo:standby_gensets`,
so no other draw moves). Rent now = revenue x (margin now - normal margin) on
the Q3 2026 x4 run rate (Rolls-Royce: 2026 revenue of about EUR 7 B at about
1.15 USD [E]). The margins are proxies for the sets business: segment EBITDA
(Cummins), the Power & Energy segment margin (Caterpillar), the Power Systems
underlying operating margin (Rolls-Royce) and the company adjusted EBITDA
margin (Generac). Normal margins are estimates from each segment's margins in
2019-2022 [E]. Forward, data-center part, 2027-2028: each maker's unit growth
(P50 path from `supply/standby/inputs/standby_inputs.json`) x the rent per
unit by the pool's rule, with the state set by the US standby ratio of each
cover case (`supply/standby/out/standby_balance.json`) on the ledger's
thresholds (binds at 1.02 or below, tight below 1.25, loose above). The rule
does not grow with the depth of a shortage, so full backup shows the same
price as grid rules. The ledger's standby rows carry the memo as a rent note.

| Maker (segment) | Sales, $B a year | Margin now (a year before) | Normal [E] | Rent now, $B (P50) | Data-center part, $B (P50) |
|---|---|---|---|---|---|
| Caterpillar power generation | 13.7 | 24.4% (21.9%) | 15% | 1.26 | 0.68 |
| Cummins Power Systems | 9.2 | 25.4% (22.9%) | 14% | 1.04 | 0.46 |
| Rolls-Royce Power Systems (mtu) | 8.0 [E] | 20.3% (15.3%) | 10% | 0.80 | 0.28 |
| Generac commercial and industrial | 2.2 | 19.8% | 19.5% | 0.00 | 0.00 |
| Four makers (P10-P90) | 33.1 | | | 3.11 (2.62-3.60) | 1.44 (1.14-1.76) |

| Cover case (MW of sets per MW) | 2027 US supply / need (state; P(short)) | 2027 data-center rent, $B | 2028 US supply / need | 2028 data-center rent, $B |
|---|---|---|---|---|
| Base (0.35) | 1.28 (loose; 21%) | 1.5 (1.1-1.9) | 1.29 (loose; 22%) | 1.5 (1.0-2.0) |
| Grid rules (0.6) | 1.02 (binds; 47%) | 2.0 (1.6-2.6) | 1.02 (binds; 47%) | 2.7 (2.0-3.7) |
| Full backup (1.15) | 0.63 (binds; 96%) | 2.0 (1.6-2.6) | 0.63 (binds; 95%) | 2.7 (2.0-3.7) |

Investors [I]: the rent is small against the pool ($852.9 B in 2026). What
matters for the stocks is whether the order books are need or pre-orders.
Caterpillar and Cummins earn the most; Rolls-Royce has the largest margin
gain; Generac buys share with price.

Bear case [I], for the makers: data-center orders fall below shipments in
the Q4 2026 results while AI power keeps rising. Then buyers ordered ahead of
need, and margins fall back toward normal as the new capacity arrives
(Cummins +20 GW to 55 GW by 2030; Caterpillar's large engines to nearly 3x
2024; mtu Series 4000 more than doubled by the end of 2026; Generac's
large-megawatt capacity tripled by Q3 2027; WP32 sources).

Conviction [I]: medium on the size of the rent (small in every case); low on
which reading of the order books is right. The power call does not change.

Doc: rent tab: section "Generator-set makers, outside the pool (WP36)" and a
signpost (rev 43-44); main tab: a sentence under the fourth risk, the standby
row of the power-side table and the forty-first change-log entry (rev
1002-1003); supply tab: a pointer in the WP32 section (rev 690); database
tab: the rent asset row and the update of 2026-12-18 (rev 130). The summary
report's standby bullet list has the makers' rent.

Files: `supply/rent/inputs/rent_inputs.json`, `supply/rent/build_rent.py`,
`supply/rent/out/rent_balance.json` (`memo.standby_gensets`;
`links.standby`), `catalog/registry.json` (text of `ws23_rent`),
`catalog/out/` (46 assets in 223 files; ledger 58 rows),
`docgen/gen_summary_report.py`, `report/`.

How to run: the rent script, then the catalog, the rent script again, the
catalog and the audit (the WORKPLAN rule); then the summary report with its
PDF. No gap-model run.

Sources [F2, search text]: https://finviz.com/news/416836/cummins-reports-strong-third-quarter-2026-results ;
https://www.streetinsider.com/dr/news.php?id=27294838 ;
https://www.caterpillar.com/en/news/corporate-press-releases/h/3q26-results-caterpillar-inc.html ;
https://www.morningstar.com/news/pr-newswire/20261029cg83424/caterpillar-reports-third-quarter-2026-results ;
https://singjupost.com/caterpillar-inc-cat-3q-2026-earnings-call-transcript/ ;
https://www.utilitydive.com/news/caterpillar-posts-highest-sales-quarter-ever-data-centers-q3-2026/873586/ ;
https://www.rolls-royce.com/investors/results-reports-and-presentations/financial-results/rr-holdings-plc-2026-half-year-results/home.aspx ;
https://qz.com/rolls-royce-earnings-defense-ai-data-centers-073026 ;
https://www.morningstar.com/news/globe-newswire/9854730/generac-reports-third-quarter-2026-results ;
https://247wallst.com/cards/generac-q3-2026-earnings-gnrc-01m60ztbceak40kt17w5zvbg6m ;
https://quartr.com/events/generac-holdings-inc-gnrc-q3-2026_ozRASM3s .

## Model v4: the chip side, counted bottom-up (2026-12-10)

`model/chip_inputs_v4.py` turns workstreams 2-4 into chip inputs;
`model/gap_model_v4.py` runs them with the v3 power side and the same seed, so
the change from v3 comes from the inputs, not from noise. The case
`v3_chip_inputs` reproduces v3.

| Year | Global chips, GW (v3 → v4) | US chips, GW | Gap, GW | P(chips bind) | Weighted (30% government pace) |
|---|---|---|---|---|---|
| 2026 | 28.0 → 29.3 | 20.8 → 21.7 | +2.0 → +3.0 | 24% → 11% | 17% → 8% |
| 2027 | 44.0 → 44.1 | 30.0 → 30.0 | −2.6 → −2.9 | 64% → 66% | 52% → 53% |
| 2028 | 46.3 → 46.1 | 29.3 → 29.2 | −9.6 → −9.8 | 83% → 85% | 79% → 81% |

2027: vendor plans of 50 GW, less execution slips by vendor (Nvidia 96%,
Google 99%, Amazon 94%, AMD 84%, other ASICs 79% at the median) and a 10%
chance of a demand shock, give 46.7 GW of purchases; the substrate ceiling cuts
that to 44.1 (39.1-49.1). 2028: supply could carry 65-83 GW, so money sets the
level; v3's growth is kept and the median stays near SemiAnalysis's 45.6 GW.

Chip cases (US gap p50, GW, and P(chips bind); 2027 / 2028):

| Case | What changes | 2027 | 2028 | Cumulative to end-2028 |
|---|---|---|---|---|
| Base | — | −2.9 (66%) | −9.8 (85%) | −10.0 |
| `chips_up` | buyers take all that HBM, CoWoS and substrates allow in 2027 (45.3 GW); 2028 growth 1.15 | −2.1 (61%) | −6.3 (74%) | −5.6 |
| `chips_at_capacity_2028` | as `chips_up` in 2027; 2028 at the substrate ceiling, the lowest supply ceiling (65.5 GW, 55-77) | −2.1 (61%) | +2.2 (42%) | +2.9 |
| `substrates_deliver` | upper bound: no substrate cap in 2027 (49.7 GW); 2028 at the HBM 12-high ceiling (74.3 GW) | +1.0 (45%) | +7.6 (25%) | +11.3 |

So even if buyers fund all that supply can make, 2028 is near balance (+2 GW),
because substrates cap it near 65 GW. Power binds hard again only if substrates
also deliver. (Until 2026-12-11 `chips_at_capacity_2028` held what is now
`substrates_deliver`.) These are v4.0 numbers; v4.1 follows.

## Model v4.1: N3 logic inside the chip model (2026-12-11)

`model/chip_inputs_v4.py` now caps 2027 chips at the lowest of purchases, HBM,
CoWoS, substrates and N3/N2 logic, and the capacity cases use the lower of the
2028 substrate and logic ceilings. The v4.0 outputs are kept in
`model/results/chip_inputs_v4_0.json` and `model/results/gap_results_v4_0.json`.

| Year | Global chips, GW (v4.0 → v4.1) | US chips, GW | Gap, GW | P(chips bind) | Weighted (30% government pace) |
|---|---|---|---|---|---|
| 2026 | 29.3 → 29.3 | 21.7 → 21.7 | +3.0 → +3.0 | 11% → 11% | 8% → 8% |
| 2027 | 44.1 → 43.1 | 30.0 → 29.3 | −2.9 → −3.5 | 66% → 69% | 53% → 57% |
| 2028 | 46.1 → 45.1 | 29.2 → 28.5 | −9.8 → −10.5 | 85% → 87% | 81% → 84% |
| 2029 | 49.7 → 48.6 | 29.9 → 29.2 | −13.6 → −14.2 | 85% → 87% | 84% → 85% |
| 2030 | 53.6 → 52.4 | 30.9 → 30.2 | −16.6 → −17.3 | 84% → 86% | 83% → 84% |

Which limit sets 2027: substrates in 40% of runs, N3 logic 34%, purchases 26%,
HBM and CoWoS under 1%. The lowest physical ceiling is 43.8 GW (39.6-48.1) and
sits below purchases (46.7) in 74% of runs. Substrates and logic bind at about
the same level, so lifting one of them adds little: 2027 is 44.5 GW without the
substrate cap, 44.1 without the logic cap and 46.6 without both.

Chip cases (US gap p50, GW, and P(chips bind); 2027 / 2028):

| Case | What changes | 2027 | 2028 | Cumulative to end-2028 |
|---|---|---|---|---|
| Base | — | −3.5 (69%) | −10.5 (87%) | −11.3 |
| `chips_up` | buyers take all that supply allows in 2027 (43.7 GW); 2028 growth 1.15 | −3.1 (67%) | −7.4 (78%) | −7.7 |
| `chips_at_capacity_2028` | as `chips_up` in 2027; 2028 at the lower of the substrate and logic ceilings (59.6 GW, 52-67) | −3.1 (67%) | −1.7 (57%) | −2.0 |
| `substrates_deliver` | substrates stop binding, N3 logic still caps: 2027 45.7 GW; 2028 at the logic ceiling (62 GW) | −1.7 (60%) | −0.1 (50%) | +0.9 |
| `supply_delivers` | upper bound (the v4.0 `substrates_deliver`): no substrate or logic cap; 2027 49.7 GW; 2028 at the HBM 12-high ceiling (74.3 GW) | +1.0 (45%) | +7.6 (25%) | +11.3 |

So if buyers fund all that supply can make, 2028 is now a coin flip (−1.7 GW,
chips short in 57% of runs), not +2.2 GW. Power binds clearly in 2028 only if
substrates and N3 both deliver.

## Model v4.2: money inside the chip model (2026-12-11)

`model/chip_inputs_v4.py` now caps 2027 chips at the lowest of purchases, HBM,
CoWoS, substrates, N3/N2 logic and money (WS4c), and 2028 chips at the lower of
2028 capacity and 2028 money, per draw. The two money ceilings are joint
(Gaussian-copula correlation 0.66, from the rank correlation) and linked to
purchases (0.3). The v3 demand shock (10%
chance of -10%) is off: the money ceiling now carries demand-side risk.
`model/gap_model_v4.py` draws 2028 global chips from that triple, linked to
2027 (Gaussian-copula correlation 0.52), not as 2027 x growth. The v4.1 outputs are kept
in `model/results/chip_inputs_v4_1.json` and `model/results/gap_results_v4_1.json`.

| Year | Global chips, GW (v4.1 → v4.2) | US chips, GW | Gap, GW | P(chips bind) | Weighted (30% government pace) |
|---|---|---|---|---|---|
| 2026 | 29.3 → 29.3 | 21.7 → 21.7 | +3.0 → +3.0 | 11% → 11% | 8% → 8% |
| 2027 | 43.1 → 41.4 (37.0-45.6) | 29.3 → 28.1 | −3.5 → −4.7 | 69% → 75% | 57% → 63% |
| 2028 | 45.1 → 46.3 (37.9-54.8) | 28.5 → 29.1 | −10.5 → −10.1 | 87% → 87% | 84% → 83% |
| 2029 | 48.6 → 49.7 | 29.2 → 29.8 | −14.2 → −13.8 | 87% → 87% | 85% → 86% |
| 2030 | 52.4 → 53.4 | 30.2 → 30.8 | −17.3 → −16.8 | 86% → 86% | 84% → 84% |

Which limit sets 2027: money in 50% of runs, substrates 25%, N3 logic 17%,
purchases 8%, HBM and CoWoS under 1%. Without the money cap 2027 is 43.4 GW
(39.4-47.4). Money sits at par with the physical ceilings in 2027, so lifting
one physical limit adds little: 2027 is 41.7 GW without the logic cap, 42.2
without the substrate cap and 42.8 without both. The substrate sensitivity
range for 2027 chips narrows from 40.8-44.2 GW (v4.1) to 39.7-42.1.
In 2028 money is below capacity in 93% of runs: 2028 chips 46.3 GW (37.8-54.8),
growth on 2027 1.12 (0.95-1.30).

Chip cases (US gap p50, GW, and P(chips bind); 2027 / 2028). The capacity
cases are "buyers fund all that supply can make", so they have no money cap.

| Case | What changes | 2027 | 2028 | Cumulative to end-2028 |
|---|---|---|---|---|
| Base (v4.2) | — | −4.7 (75%) | −10.1 (87%) | −12.1 |
| `no_money_cap` | v4.1 chips without the money cap or the demand shock: 2027 43.4 GW; 2028 growth 1.05 | −3.3 (68%) | −10.3 (86%) | −10.9 |
| `chips_up` | buyers take all that supply allows in 2027 (43.7 GW); 2028 growth 1.15 | −3.1 (67%) | −7.4 (78%) | −7.7 |
| `chips_at_capacity_2028` | as `chips_up` in 2027; 2028 at the lower of the substrate and logic ceilings (59.6 GW) | −3.1 (67%) | −1.7 (57%) | −2.0 |
| `substrates_deliver` | substrates stop binding, N3 logic still caps: 2027 45.7 GW; 2028 at the logic ceiling (62 GW) | −1.7 (60%) | −0.1 (50%) | +0.9 |
| `supply_delivers` | no substrate or logic cap; 2027 49.7 GW; 2028 at the HBM 12-high ceiling (74.3 GW) | +1.0 (45%) | +7.6 (25%) | +11.3 |
| `power_at_gov_pace` | power side at the government-data pace | +2.5 (34%) | −5.8 (75%) | +4.0 |

So the money check moves 2027 about 1.7 GW lower (worldwide) and leaves 2028
where SemiAnalysis's post-cut number is (46.3 vs 45.6 GW). For the US the gap
is about 1.2 GW deeper in 2027 and about the same in 2028. The capacity cases
show what happens if buyers fund more than their p50 budgets: each needs
2027-2028 capex near the top of every range (see the capex cases above).

## Model v4.3: grid power from WS11 (2026-12-12)

`model/gap_model_v4.py` now takes grid power for 2026-2028 from WS11
(`supply/grid/out/grid_balance.json`, `gap_model_cases.grid_ws11`); 2029-2030
and the chip side are unchanged. The v4.2 outputs are kept in
`model/results/gap_results_v4_2.json`, and `vs_v4_2` in the results holds the
deltas.

| Year | Grid, GW (v4.2 → v4.3) | Power ready, GW | AI-usable power, GW | US chips, GW | Gap, GW | P(chips bind) | Weighted (30% government pace) |
|---|---|---|---|---|---|---|---|
| 2026 | 17.0 → 12.0 (9.1-15.9) | 19.6 → 14.6 | 18.7 → 13.5 | 21.7 | +3.0 → +8.2 | 11% → 1% | 8% → 1% |
| 2027 | 25.0 → 20.3 (14.8-27.4) | 33.1 → 28.5 | 32.8 → 29.1 | 28.1 | −4.7 → −1.0 | 75% → 57% | 63% → 50% |
| 2028 | 27.0 → 25.2 (17.9-34.6) | 41.1 → 39.6 | 39.3 → 38.5 | 29.1 | −10.1 → −9.4 | 87% → 86% | 83% → 83% |
| 2029 | 29.1 → 29.1 | 46.5 → 46.5 | 43.9 → 44.2 | 29.8 | −13.8 → −14.0 | 87% → 88% | 86% → 86% |
| 2030 | 31.1 → 31.1 | 51.1 → 51.1 | 48.2 → 48.2 | 30.8 | −16.8 → −16.8 | 86% → 86% | 84% → 84% |

- With carry-over (base medians): energized 18.7 → 13.5, 28.8 → 28.6 and
  29.7 → 32.1 GW. Chips waiting at year end 3.0 → 8.2, 0 → 7.0 and 0 → 0 GW
  (5-7 GW of the 2026 figure is the install pipeline). Idle power at the end of
  2028 12.1 → 2.6 GW (P10-P90 0-24.5).
- Who binds (70/30 view): 2026 power 92% → 99%; 2027 power 37% → 50%, money 32%
  → 25%, substrates 15% → 12%, N3 logic 11% → 9%, purchases 5% → 4%; 2028 money
  78% and power 17%, as before.
- Cases keep their own meaning: `power_at_gov_pace` keeps its v4.2 GW (12.75 /
  17.5 / 21.6 / 24.65 / 26.35 P50), so it is now a little above the base in 2026
  and about 14% below it in 2027-2028. `ercot_pause_mid2027` now cuts only 2027
  (2026 is in the base): half of WS11's ERCOT 2027 median (1.9 GW) moves from
  2027 to 2028 (grid × 0.906, then × 1.075). `gerstner_like_build` sets 2027
  power-on to 25 GW (× 0.876). WS8 and WS9 were re-run on the v4.3 path
  (P(binds) in 2027 or 2028: transformers 17% → 19%, electricians 22% → 23%),
  then the gap model again; the base does not depend on them.
- Power capex 2026-2030 [E]: about $525B ($450-605B) against $555B in v4.2. The
  grid part falls from about $360B to $330B; on-site stays about $195B.

| Case | What changes | 2027 | 2028 | Cumulative to end-2028 |
|---|---|---|---|---|
| Base (v4.3) | — | −1.0 (57%) | −9.4 (86%) | −2.6 |
| `power_at_gov_pace` | grid at its v4.2 government-pace GW | +2.5 (34%) | −5.8 (75%) | +4.0 |
| `gerstner_like_build` | 25 GW switched on in 2027 | +2.9 (30%) | −5.9 (77%) | +4.9 |
| `ercot_pause_mid2027` | 1.9 GW of Texas grid adds slip from 2027 to 2028 | +1.1 (43%) | −11.9 (91%) | −3.0 |
| `texas_freeze` | power × 0.85 in 2028, × 1.05 in 2029 | −1.0 (57%) | −3.1 (65%) | +3.8 |
| `onsite_tracker_pace` | on-site at the tracker pace (WS7) | +3.7 (26%) | −2.2 (61%) | +9.4 |
| `onsite_ws7` | on-site from WS7 maker output | −1.1 (57%) | −9.9 (90%) | −3.1 |
| `hv_gear_binds` | transformers bind (WS8) | −0.7 (55%) | −6.4 (78%) | +0.7 |
| `labor_binds` | electricians bind (WS9) | −0.6 (54%) | −4.1 (70%) | +3.2 |
| `no_money_cap` | v4.1 chips without the money cap | +0.4 (48%) | −9.6 (86%) | −1.4 |
| `chips_up` | buyers take all that supply allows in 2027 | +0.6 (46%) | −6.7 (77%) | +1.7 |
| `chips_at_capacity_2028` | as `chips_up`; 2028 at the substrate and logic ceilings | +0.6 (46%) | −1.0 (54%) | +7.4 |
| `substrates_deliver` | no substrate cap; N3 logic still caps | +1.9 (38%) | +0.6 (48%) | +10.3 |
| `supply_delivers` | no substrate or logic cap | +4.7 (24%) | +8.2 (22%) | +20.7 |
| `sa_like_power` | SemiAnalysis-like power path (own GW, unchanged) | −15.4 (>99%) | −43.0 (100%) | −55.6 |

Cells: US gap P50 in GW (positive: power binds) and P(chips bind).

So the grid check moves the 2026 call to "power binds" (99% of runs), makes
2027 a coin flip, and leaves 2028-2030 where they were: chips (money) bind in
86-88% of runs.

## Model v4.4: US share from WS12 (2026-12-12)

`model/gap_model_v4.py` now draws the US share of global chips from WS12
(`supply/us_share/out/us_share_balance.json`, `gap_model_cases.us_share_ws12`)
in place of the v4.3 estimate. The power side and global chips are unchanged.
The v4.3 outputs are kept in `model/results/gap_results_v4_3.json`, and
`vs_v4_3` in the results holds the deltas. The case `us_share_v4_3` gives the
v4.3 numbers again.

| Year | US share P50, v4.3 → v4.4 | US chips, GW | Gap, GW | P(chips bind) | Weighted (30% government pace) |
|---|---|---|---|---|---|
| 2026 | 75% → 76.5% | 21.7 → 22.2 (20.7-23.7) | +8.2 → +8.7 | 1.3% → 0.9% | 0.9% → 0.6% |
| 2027 | 72% → 73.7% | 28.1 → 28.9 (25.4-32.5) | −1.0 → −0.3 | 56.6% → 51.9% | 49.7% → 44.9% |
| 2028 | 69% → 69.5% | 29.1 → 29.4 (23.5-36.0) | −9.4 → −9.1 | 86.4% → 85.9% | 83.1% → 82.5% |
| 2029 | 67% → 67.5% | 29.8 → 30.2 | −14.0 → −13.7 | 87.6% → 87.4% | 85.7% → 85.4% |
| 2030 | 65% → 65.4% | 30.8 → 31.1 | −16.8 → −16.5 | 86.0% → 85.9% | 84.3% → 84.2% |

- With carry-over (base medians): energized 13.5 → 13.5, 28.6 → 28.8 and
  32.1 → 32.8 GW. Chips waiting at year end 8.2 → 8.7 GW (2026) and 7.0 → 8.2
  GW (2027). Idle power at the end of 2028 2.6 → 1.1 GW (P10-P90 0-22.7), in
  53% of runs (48% in the 70/30 view); on today's plans it reaches about 15 GW
  at the end of 2029 and 32 GW at the end of 2030 (P50).
- Who binds (70/30 view), 2027: power 50% → 55%, money 25% → 23%, substrates
  12% → 11%, N3 logic 9% → 8%, purchases 4% → 3.5%. 2028: money 78% → 77%,
  power 17% → 17.5%.
- `chips_follow_power` links the share draw to the power draw (rho 0.4): the
  medians stay the same and the 2027 gap range narrows a little (P10-P90 −8.6
  to +6.4, against −9.0 to +6.8).
- Racks, optics, trackers and the binding map were re-run on the v4.4 US chips
  (US chips over global 0.758 / 0.698 / 0.635). The 2027 US power headroom over
  chips falls to 0.2 GW (1.0 in v4.3), so a US cooling shortfall tops it in 20%
  of runs (13%). A two-quarter Vera Rubin slip moves 2.9 GW of US chips into
  2028. A US ban on Chinese optics modules leaves 1.6 GW (P90 8.7) of 2027 US
  chips without optics (P 60%, was 55%). FT-900 net imports must average about
  $96B a month in 2027, 12% above October's $85.6B, to carry 28.9 GW.

| Case | What changes | 2027 | 2028 | Cumulative to end-2028 |
|---|---|---|---|---|
| Base (v4.4) | — | −0.3 (52%) | −9.1 (86%) | −1.1 |
| `us_share_v4_3` | the v4.3 US share | −1.0 (57%) | −9.4 (86%) | −2.6 |
| `china_reopens` | China buys H200-class chips at scale (WS12) | −1.4 (59%) | −10.7 (90%) | −3.9 |
| `ex_us_surge` | top of the ex-US range (WS12) | −1.5 (60%) | −11.6 (92%) | −4.9 |
| `chips_follow_power` | US share moves with US power (rho 0.4) | −0.3 (52%) | −9.1 (87%) | −1.1 |
| `power_at_gov_pace` | grid at its v4.2 government-pace GW | +3.2 (29%) | −5.5 (75%) | +5.4 |
| `gerstner_like_build` | 25 GW switched on in 2027 | +3.7 (26%) | −5.6 (76%) | +6.4 |
| `ercot_pause_mid2027` | 1.9 GW of Texas grid adds slip from 2027 to 2028 | +1.9 (37%) | −11.6 (91%) | −1.5 |
| `texas_freeze` | power × 0.85 in 2028, × 1.05 in 2029 | −0.3 (52%) | −2.8 (64%) | +5.2 |
| `onsite_tracker_pace` | on-site at the tracker pace (WS7) | +4.4 (22%) | −1.9 (60%) | +10.8 |
| `onsite_ws7` | on-site from WS7 maker output | −0.3 (52%) | −9.6 (89%) | −1.6 |
| `hv_gear_binds` | transformers bind (WS8) | 0.0 (50%) | −6.1 (77%) | +2.2 |
| `labor_binds` | electricians bind (WS9) | +0.2 (49%) | −3.8 (69%) | +4.6 |
| `no_money_cap` | v4.1 chips without the money cap | +1.2 (43%) | −9.3 (85%) | +0.1 |
| `chips_up` | buyers take all that supply allows in 2027 | +1.4 (41%) | −6.4 (76%) | +3.2 |
| `chips_at_capacity_2028` | as `chips_up`; 2028 at the substrate and logic ceilings | +1.4 (41%) | −0.6 (53%) | +9.0 |
| `substrates_deliver` | no substrate cap; N3 logic still caps | +2.8 (33%) | +1.0 (46%) | +12.0 |
| `supply_delivers` | no substrate or logic cap | +5.5 (20%) | +8.7 (21%) | +22.5 |
| `sa_like_power` | SemiAnalysis-like power path (own GW, unchanged) | −14.7 (>99%) | −42.7 (100%) | −54.2 |

Cells: US gap P50 in GW (positive: power binds) and P(chips bind).

So the measured US share moves 2027 closer to an even call (chips bind in 52%
of runs, 45% in the 70/30 view) and leaves 2028-2030 where they were. The new
cases are one-sided: if China buys again or ex-US sites grow faster, fewer
chips reach US sites and chips bind in 90-92% of 2028 runs.

## Model v4.5: AI share, lag and reuse from WS13 (2026-12-12)

`model/gap_model_v4.py` now draws the AI share, the install-lag credit and
reuse from WS13 (`supply/ai_share/out/ai_share_balance.json`,
`gap_model_cases.ws13`) in each run. Power for AI = lag-shifted total × AI
share + reuse. AI share = clip((1 − base / shifted total) / (1 + k), 0.70,
0.98), where base is the non-AI GW a year (P50 1.44, 1.04-1.97) and k the
agentic CPU ratio (0.019 / 0.020 / 0.021, then 0.022). The chip side, the grid
path and the US share are unchanged, so the total switched on stays at 14.6 /
28.5 / 39.6 / 46.5 / 51.1 GW. The v4.4 outputs are kept in
`model/results/gap_results_v4_4.json`, `vs_v4_4` in the results holds the
deltas, and the case `v4_4_power_side` gives the v4.4 numbers again.

| Year | AI share P50 (P10-P90) | Lag credit, GW | Reuse, GW | Power for AI, GW: v4.4 → v4.5 (P10-P90) | US chips, GW | Gap, GW | P(chips bind) | Weighted (30% government pace) |
|---|---|---|---|---|---|---|---|---|
| 2026 | 89.6% (85.2-92.5) | 1.9 | 1.3 | 13.5 → 16.1 (12.3-20.9) | 22.2 | +8.7 → +6.1 | 0.9% → 5.1% | 0.6% → 3.7% |
| 2027 | 93.6% (91.2-95.3) | 3.9 | 1.4 | 29.1 → 31.9 (24.1-41.5) | 28.9 | −0.3 → −3.0 | 51.9% → 68.7% | 44.9% → 61.7% |
| 2028 | 94.5% (92.4-96.0) | 2.7 | 1.6 | 38.5 → 41.6 (30.7-55.1) | 29.4 | −9.1 → −12.1 | 85.9% → 91.9% | 82.5% → 89.2% |
| 2029 | 94.8% (92.8-96.3) | 1.7 | 2.0 | 44.2 → 47.8 (33.8-64.8) | 30.2 | −13.7 → −17.2 | 87.4% → 91.8% | 85.4% → 90.2% |
| 2030 | 95.0% (92.9-96.5) | 1.4 | 2.2 | 48.2 → 52.1 (34.9-73.8) | 31.1 | −16.5 → −20.2 | 85.9% → 88.9% | 84.2% → 87.4% |

- Bridge, 2027 gap P50: −0.3 (v4.4) − 1.9 (AI share) − 0.6 (lag) − 0.2
  (reuse) = −3.0 GW. The cases `ws13_share_only`, `ws13_lag_only` and
  `ws13_reuse_only` hold each input alone.
- With carry-over (base medians): energized 16.1 / 30.1 / 31.8 GW (v4.4: 13.5 /
  28.8 / 32.8). Chips waiting at year end 6.1 GW (2026) and 3.0 GW (2027),
  against 8.7 and 8.2. Idle power at the end of 2028 9.4 GW (P90 32.8; v4.4
  1.1, P90 22.7), in 72% of runs (67% in the 70/30 view); on today's plans
  about 27 GW at the end of 2029 and 48 GW at the end of 2030 (P50).
- Dollars [E]: the 6.1 GW of chips waiting at the end of 2026 is about $140B
  of hardware at $23B per facility GW. The 9.4 GW of idle power at the end of
  2028 is about $105-140B of shells and power gear at $11-15B per GW (P90 33
  GW, more than $360B), carried by tenants and their lenders.
- Who binds (70/30 view): 2026 power 96%; 2027 power 38% (55% in v4.4), money
  31%, substrates 15%, N3 logic 11%, purchases 5%; 2028 money 84%, power 11%,
  N3 logic 3%, substrates 2%. Base case 2027: money 35%, power 31%.
- Dependents re-run on v4.5: the 2027 US power headroom over chips is 3.0 GW
  (0.2 in v4.4), so a US cooling shortfall tops it in 4% of runs (20%). FT-900
  net imports must average about $96B a month in 2027 to carry the 28.9 GW of
  chips and about $104B to fill the 31.9 GW of power, against October's
  $85.6B. Labor and optics outputs do not change: they read US chips or the
  total switched on, which v4.5 leaves the same.

| Case | What changes | 2027 | 2028 | Cumulative to end-2028 |
|---|---|---|---|---|
| Base (v4.5) | — | −3.0 (69%) | −12.1 (92%) | −9.4 |
| `v4_4_power_side` | v4.4 AI share, lag and reuse | −0.3 (52%) | −9.1 (86%) | −1.1 |
| `ws13_share_only` | WS13 AI share only | −2.2 (63%) | −11.5 (90%) | −6.1 |
| `ws13_lag_only` | WS13 install lag only | −0.9 (56%) | −9.6 (88%) | −3.4 |
| `ws13_reuse_only` | WS13 reuse only | −0.5 (53%) | −9.1 (86%) | −1.9 |
| `jll_mix` | AI share from JLL's 2026 tenant mix (lens B) | +0.3 (48%) | −8.0 (84%) | −0.6 |
| `lbnl_cpu_flat` | LBNL reference path, no agentic CPU fleets | −4.3 (76%) | −13.6 (94%) | −13.1 |
| `nonai_at_2018_2024_pace` | non-AI growth at LBNL's 2018-2024 pace | −2.5 (66%) | −11.6 (91%) | −7.9 |
| `lag_2m` | 2-month lag, centered | −1.2 (58%) | −10.9 (90%) | −5.5 |
| `power_at_gov_pace` | grid at its v4.2 government-pace GW | +0.7 (45%) | −8.1 (83%) | −2.0 |
| `gerstner_like_build` | 25 GW switched on in 2027 | +1.2 (42%) | −8.8 (86%) | −1.4 |
| `ercot_pause_mid2027` | 1.9 GW of Texas grid adds slip from 2027 to 2028 | −1.2 (58%) | −14.4 (95%) | −9.7 |
| `texas_freeze` | power × 0.85 in 2028, × 1.05 in 2029 | −2.2 (64%) | −6.5 (79%) | −2.9 |
| `onsite_tracker_pace` | on-site at the tracker pace (WS7) | +2.3 (35%) | −5.3 (75%) | +3.3 |
| `onsite_ws7` | on-site from WS7 maker output | −3.1 (71%) | −12.6 (94%) | −9.9 |
| `hv_gear_binds` | transformers bind (WS8) | −2.4 (65%) | −9.3 (87%) | −5.9 |
| `labor_binds` | electricians bind (WS9) | −1.9 (62%) | −6.7 (80%) | −2.8 |
| `no_money_cap` | v4.1 chips without the money cap | −1.6 (60%) | −12.4 (91%) | −8.1 |
| `chips_up` | buyers take all that supply allows in 2027 | −1.3 (58%) | −9.4 (84%) | −5.0 |
| `chips_at_capacity_2028` | as `chips_up`; 2028 at the substrate and logic ceilings | −1.3 (58%) | −3.6 (65%) | +0.9 |
| `substrates_deliver` | no substrate cap; N3 logic still caps | 0.0 (50%) | −2.0 (58%) | +3.8 |
| `supply_delivers` | no substrate or logic cap | +2.8 (34%) | +5.7 (30%) | +14.3 |
| `china_reopens` | China buys H200-class chips at scale (WS12) | −4.1 (75%) | −13.7 (95%) | −12.1 |
| `ex_us_surge` | top of the ex-US range (WS12) | −4.2 (75%) | −14.7 (96%) | −13.1 |
| `sa_like_power` | SemiAnalysis-like power path (own GW, unchanged) | −20.8 (100%) | −47.9 (100%) | −69.4 |

Cells: US gap P50 in GW (positive: power binds) and P(chips bind).

So the measured AI share, lag and reuse tilt 2027 toward chips (69% of runs,
62% in the 70/30 view, from 52% and 45%) and leave 2028-2030 with chips. Power
still binds in 2026 (95% of runs). The risk moves the other way: powered halls
with no chips at the end of 2028 (9.4 GW at P50). The main case against is the
leasing lens (`jll_mix`), where 2027 is an even call again.

## Model v4.6: facility watts per chip from WS15 (2026-12-12)

`model/gap_model_v4.py` now draws a facility-power factor f for each year from
WS15 (`supply/facility_power/out/facility_power_balance.json`,
`gap_model_cases.fac_ws15`): f = facility W per W of TDP ÷ 1.9. US chips =
chip count × US share × prov × f_us; global chips = chip count × f_global.
The f draws carry across years (rank correlation 0.91 from 2026 to 2027, 0.97
from 2027 to 2028; 2029-2030 carry 2028). The chip count (the 1.9 basis) is
kept as `chip_global_count`, and `who_binds` still ranks it, so the binding
shares by link do not move with f. The power side is unchanged from v4.5. The
v4.5 outputs are kept in `model/results/gap_results_v4_5.json`, `vs_v4_5` in
the results holds the deltas, and the case `facility_1_9` gives the v4.5
numbers again.

| Year | f_us P50 (P10-P90) | US chips, GW: v4.5 → v4.6 (P10-P90) | Power for AI, GW | Gap, GW: v4.5 → v4.6 | P(chips bind) | Weighted (30% government pace) | Idle power at year end, P50 (P90) |
|---|---|---|---|---|---|---|---|
| 2026 | 1.007 (0.951-1.065) | 22.2 → 22.3 (20.4-24.3) | 16.1 | +6.1 → +6.2 | 5.1% → 5.2% | 3.7% → 3.9% | 0 |
| 2027 | 0.991 (0.932-1.052) | 28.9 → 28.6 (24.8-32.7) | 31.9 | −3.0 → −3.3 | 68.7% → 69.8% | 61.7% → 63.0% | 0 (10.1) |
| 2028 | 0.989 (0.929-1.051) | 29.4 → 29.1 (23.1-35.9) | 41.6 | −12.1 → −12.5 | 91.9% → 92.2% | 89.2% → 89.6% | 9.8 (33.6) |
| 2029 | 0.989 | 30.2 → 29.8 (20.8-41.7) | 47.8 | −17.2 → −17.6 | 91.8% → 92.1% | 90.2% → 90.6% | 27.7 (64.8) |
| 2030 | 0.989 | 31.1 → 30.8 (19.1-48.2) | 52.1 | −20.2 → −20.6 | 88.9% → 89.3% | 87.4% → 87.9% | 48.8 (101.9) |

- The base hardly moves: the measured multiple (1.88 in 2027) sits 1% under
  the 1.9 basis. What changes is the range we can defend. The unit was the
  largest input with no measure behind it; now it has one, and the cases show
  how far other bases would move the call.
- With carry-over (base medians): energized 16.1 / 29.9 / 31.4 GW. Chips
  waiting at year end 6.2 GW (2026) and 2.9 GW (2027). Idle power at the end of
  2028 9.8 GW (P90 33.6), in 72% of runs (67% in the 70/30 view).
- Who binds (70/30 view): 2027 power 37%, money 32%, substrates 15%, N3 logic
  11%, purchases 5% (chip side 63%); 2028 money 84%, power 10%.
- Dependents re-run on v4.6: the 2027 US power headroom over chips is 3.3 GW,
  so a US cooling shortfall tops it in 3% of runs. A one-quarter Vera Rubin
  slip moves 2.9 GW of global chips from 2027 to 2028 (two quarters 5.3 GW);
  the 2027 US gap goes from −3.3 to about −4.5 (−6.1). FT-900 net imports must
  average about $96B a month in 2027 to carry the 28.6 GW of chips and about
  $105B to fill the 31.9 GW of power, against October's $85.6B (25.3 GW at
  2027 prices).

| Case | What changes | 2027 | 2028 | Cumulative to end-2028 |
|---|---|---|---|---|
| Base (v4.6) | — | −3.3 (70%) | −12.5 (92%) | −9.8 |
| `facility_1_9` | the flat 1.9 basis (gives v4.5 again) | −3.0 (69%) | −12.1 (92%) | −9.4 |
| `pue_1_2` | WS15 rack and network watts at a PUE of 1.2 | −4.8 (78%) | −13.7 (95%) | −13.9 |
| `all_gpu_sites_other_pue` | every GPU site at the other owners' PUE (1.37) | −2.4 (65%) | −11.5 (90%) | −7.2 |
| `global_mix_for_us` | the global product mix for US chips | −3.1 (69%) | −12.3 (92%) | −9.2 |
| `epoch_site` | Epoch's site method (2.23 × TDP) for all chips | +2.0 (38%) | −7.1 (78%) | +4.6 |
| `epoch_flat` | Epoch's flat 2.5 × TDP for all chips | +6.1 (19%) | −2.9 (62%) | +16.0 |
| `prov_deep` | a POLCA-style provisioning path | −4.8 (78%) | −14.8 (96%) | −13.6 |
| `prov_1` | no provisioning factor (prov = 1) | −1.8 (62%) | −10.1 (87%) | −5.7 |
| `jll_mix` | AI share from JLL's 2026 tenant mix | −0.0 (50%) | −8.3 (85%) | −1.0 |
| `power_at_gov_pace` | grid at its v4.2 government-pace GW | +0.4 (47%) | −8.5 (84%) | −2.4 |
| `gerstner_like_build` | 25 GW switched on in 2027 | +0.9 (44%) | −9.1 (86%) | −1.9 |
| `onsite_tracker_pace` | on-site at the tracker pace (WS7) | +2.0 (37%) | −5.6 (76%) | +2.9 |
| `hv_gear_binds` | transformers bind (WS8) | −2.6 (66%) | −9.7 (87%) | −6.3 |
| `labor_binds` | electricians bind (WS9) | −2.2 (64%) | −7.0 (81%) | −3.2 |
| `texas_freeze` | power × 0.85 in 2028, × 1.05 in 2029 | −2.5 (66%) | −6.8 (80%) | −3.3 |
| `chips_at_capacity_2028` | buyers take all that supply allows; 2028 at the substrate and logic ceilings | −1.6 (60%) | −4.1 (66%) | +0.3 |
| `supply_delivers` | no substrate or logic cap | +2.5 (36%) | +5.1 (32%) | +13.6 |
| `sa_like_power` | SemiAnalysis-like power path (own GW, unchanged) | −21.0 (100%) | −48.3 (100%) | −69.8 |

Cells: US gap P50 in GW (positive: power binds) and P(chips bind).

So the unit check confirms the call and does not move it: chips bind in 2027
in 70% of runs (63% in the 70/30 view) and in 2028 in 92% (90%). The second
risk is the unit itself. Only Epoch's bases (`epoch_site`, `epoch_flat`) turn
2027 back to power (38% and 19% of runs), and the product data do not support
them for the whole fleet. A deep provisioning path (`prov_deep`) pushes 2027 to
78%.

## Model v4.7: on-site overbuild and the bridge double count from WS16 (2026-12-12)

`model/gap_model_v4.py` now reads WS16
(`supply/bridge_to_grid/out/bridge_balance.json`, `gap_model_cases.ws16`).
On-site load = on-site nameplate ÷ ob, where ob is drawn each year from WS16
with the model's own normal draw Z["ob"] (one per run, clipped to 1.0-2.0) in
place of the flat 1.5. The bridge double count, dc_t = the end-2025 base +
Σ on-site load of cohort s × φ[s, t], comes off the year's total power before
the install-lag shift and the AI share; one draw per run (Z["dc"], correlated
0.4 with the power draws) sets it. The chip side is unchanged from v4.6. The
v4.6 outputs are kept in `model/results/gap_results_v4_6.json`, `vs_v4_6` in
the results holds the deltas, and the case `v4_6_onsite` gives the v4.6
numbers again.

| Year | ob P50 | On-site load, GW: v4.6 → v4.7 | Double count, GW | Power for AI, GW: v4.6 → v4.7 | Gap, GW: v4.6 → v4.7 | P(chips bind) | Weighted (30% government pace) | Idle power at year end, P50 (P90) |
|---|---|---|---|---|---|---|---|---|
| 2026 | 1.386 | 2.5 → 2.7 | 0.07 | 16.1 → 16.2 (12.4-21.1) | +6.2 → +6.1 | 5.2% → 5.6% | 3.9% → 4.2% | 0 |
| 2027 | 1.402 | 8.0 → 8.5 | 0.26 | 31.9 → 32.1 (24.3-41.8) | −3.3 → −3.6 | 69.8% → 71.2% | 63.0% → 64.5% | 0 (10.6) |
| 2028 | 1.443 | 13.9 → 14.5 | 0.25 | 41.6 → 41.8 (30.9-55.3) | −12.5 → −12.6 | 92.2% → 92.5% | 89.6% → 89.9% | 10.4 (34.2) |
| 2029 | 1.453 | 17.2 → 17.8 | 0.47 | 47.8 → 47.6 (33.7-64.4) | −17.6 → −17.4 | 92.1% → 92.0% | 90.6% → 90.4% | 28.1 (64.9) |
| 2030 | 1.453 | 19.7 → 20.4 | 1.07 | 52.1 → 51.2 (34.2-72.6) | −20.6 → −19.7 | 89.3% → 88.4% | 87.9% → 86.9% | 48.3 (100.6) |

- The base hardly moves: less overbuild adds 0.2-0.7 GW of on-site load a
  year, and the double count takes back 0.07-0.26 GW a year through 2028.
  From 2029 the double count grows (1.07 GW in 2030), so 2030 power is 0.9 GW
  lower than in v4.6.
- With carry-over (base medians): energized 16.2 / 30.0 / 31.3 GW. Chips
  waiting at year end 6.1 GW (2026) and 2.4 GW (2027). Idle power at the end
  of 2028 10.4 GW (P90 34.2), in 73% of runs (69% in the 70/30 view).
- Who binds (70/30 view): 2026 power 96%; 2027 power 35%, money 33%,
  substrates 16%, N3 logic 11%, purchases 5% (chip side 65%); 2028 money 84%,
  power 10%.
- Dependents re-run on v4.7: the 2027 US power headroom over chips is 3.5 GW,
  so a US cooling shortfall tops it in 3% of runs. A one-quarter Vera Rubin
  slip moves the 2027 US gap from −3.6 to about −4.8 GW (two quarters −6.5).
  FT-900 net imports must average about $96B a month in 2027 to carry the
  28.6 GW of chips and about $105B to fill the 32.1 GW of power, against
  October's $85.6B. Electricians: need 47.9k / 75.9k / 94.5k FTE in
  2026-2028; P(labor binds) 12% / 22%; in `labor_binds` power-on falls 1.9%
  in 2027 and 12.4% in 2028.

| Case | What changes | 2027 | 2028 | Cumulative to end-2028 |
|---|---|---|---|---|
| Base (v4.7) | — | −3.6 (71%) | −12.6 (92%) | −10.4 |
| `v4_6_onsite` | flat 1.5 overbuild, no double count (gives v4.6 again) | −3.3 (70%) | −12.5 (92%) | −9.8 |
| `all_bridges_move` | WS16 overbuild, no double count | −3.9 (73%) | −12.9 (93%) | −11.1 |
| `bridge_fast` | grid hookups about 40% sooner, bridge share +0.15 | −3.4 (70%) | −11.9 (92%) | −9.4 |
| `bridge_slow` | grid hookups about 50% later, bridge share −0.1 | −3.7 (72%) | −12.8 (93%) | −10.7 |
| `most_bridges` | bridge share +0.2 on every row (the SemiAnalysis view) | −3.5 (71%) | −12.5 (92%) | −10.2 |
| `ob_frontier_like` | fleet ob at 1.18 (1.12-1.25), like Vantage Frontier | −5.5 (80%) | −16.2 (96%) | −16.6 |
| `epoch_site` | Epoch's site method (2.23 × TDP) for all chips | +1.7 (40%) | −7.2 (78%) | +4.0 |
| `epoch_flat` | Epoch's flat 2.5 × TDP for all chips | +5.8 (20%) | −3.1 (62%) | +15.4 |
| `jll_mix` | AI share from JLL's 2026 tenant mix | −0.2 (52%) | −8.5 (85%) | −1.6 |
| `power_at_gov_pace` | grid at its v4.2 government-pace GW | +0.2 (49%) | −8.6 (84%) | −3.0 |
| `gerstner_like_build` | 25 GW switched on in 2027 | +0.9 (44%) | −9.3 (87%) | −2.1 |
| `onsite_tracker_pace` | on-site at the tracker pace (WS7) | +2.1 (36%) | −5.6 (76%) | +2.8 |
| `onsite_ws7` | on-site from WS7 maker output | −3.7 (74%) | −13.1 (95%) | −10.9 |
| `hv_gear_binds` | transformers bind (WS8) | −2.9 (68%) | −9.8 (88%) | −6.9 |
| `labor_binds` | electricians bind (WS9) | −2.3 (65%) | −7.3 (81%) | −3.8 |
| `texas_freeze` | power × 0.85 in 2028, × 1.05 in 2029 | −2.8 (67%) | −6.9 (80%) | −3.8 |
| `ercot_pause_mid2027` | 1.9 GW of Texas grid adds slip from 2027 to 2028 | −1.8 (61%) | −14.9 (95%) | −10.7 |
| `chips_at_capacity_2028` | buyers take all that supply allows; 2028 at the substrate and logic ceilings | −1.9 (62%) | −4.2 (67%) | −0.3 |
| `supply_delivers` | no substrate or logic cap | +2.2 (37%) | +5.0 (32%) | +13.0 |
| `sa_like_power` | SemiAnalysis-like power path (own GW, unchanged) | −21.7 (100%) | −49.2 (100%) | −71.6 |

Cells: US gap P50 in GW (positive: power binds) and P(chips bind).

So the on-site count confirms the call and does not move it: chips bind in
2027 in 71% of runs (65% in the 70/30 view) and in 2028 in 92% (90%). The
double count matters for idle power after 2029, not for who binds. The on-site
risk that would move the call is less overbuild than we assume
(`ob_frontier_like`: 80% in 2027), and it points toward chips, not power.

## Model v4.8: 2029-2030 grid hookups from WS19 (2026-12-13)

`model/gap_model_v4.py` now reads the grid path `gap_model_cases.grid_ws19`
of `supply/grid/out/grid_balance.json`: WS11 for 2026-2028 (unchanged) and
WS19 for 2029-2030 in place of the v4.2 placeholder. Nothing else changes. The
v4.7 outputs are kept in `model/results/gap_results_v4_7.json`, `vs_v4_7` in
the results holds the deltas, and the case `grid_v4_7` gives the v4.7 numbers
again. 2028 moves a little because the 2028 install-lag credit (WS13) reads the
2029 grid path (+2.7 → +2.5 GW); the bridge double count does not change.

| Year | Grid, GW: v4.7 → v4.8 (P10-P90) | Power for AI, GW: v4.7 → v4.8 (P10-P90) | Gap, GW: v4.7 → v4.8 | P(chips bind) | Weighted (30% government pace) | Idle power at year end, P50 (P90): v4.7 → v4.8 |
|---|---|---|---|---|---|---|
| 2026-2027 | unchanged | unchanged | unchanged | unchanged | unchanged | unchanged |
| 2028 | 25.2 → 25.2 | 41.8 → 41.6 (30.8-55.0) | −12.6 → −12.5 | 92.5% → 92.4% | 89.9% → 89.9% | 10.4 (34.2) → 10.2 (33.9) |
| 2029 | 29.1 → 27.6 (19.1-38.6) | 47.6 → 46.2 (33.4-61.9) | −17.4 → −16.1 | 92.0% → 91.3% | 90.4% → 89.9% | 28.1 (64.9) → 26.6 (62.4) |
| 2030 | 31.1 → 30.4 (20.3-43.2) | 51.2 → 50.7 (34.4-71.0) | −19.7 → −19.2 | 88.4% → 88.3% | 86.8% → 86.8% | 48.3 (100.6) → 46.3 (96.9) |

- The grid line is in the model's own draws (P50 30.4 GW in 2030 against 30.3
  in the grid script). P(idle power at year end), 70/30 view: 68.5% / 82.2% /
  86.9% in 2028-2030 (v4.7 68.8% / 82.7% / 87.2%).
- Who binds 2028 (70/30 view): money 84%, power 10% (base 86% / 8%).
- Cases (gap P50 and P(chips bind), 2029 / 2030; idle power at end-2030, P50):

| Case | What changes | 2028 | 2029 | 2030 | Idle power end-2030 |
|---|---|---|---|---|---|
| Base (v4.8) | — | −12.5 (92%) | −16.1 (91%) | −19.2 (88%) | 46.3 (P90 96.9) |
| `grid_v4_7` | v4.2 placeholder (gives v4.7 again) | −12.6 (93%) | −17.4 (92%) | −19.7 (88%) | 48.3 (P90 100.6) |
| `grid_pjm_lf` | PJM at its 2026 load forecast | −13.0 (93%) | −20.8 (95%) | −23.4 (92%) | 55.9 (P90 108.9) |
| `grid_pjm_1in10` | PJM at the CRA 1-in-10 limit | −11.9 (92%) | −12.4 (86%) | −20.7 (90%) | 43.6 (P90 93.7) |
| `grid_all_at_plan` | PJM at its forecast, other regions at P90 | −14.5 (96%) | −34.5 (100%) | −37.3 (99%) | 84.6 (P90 128.8) |

- Dependents re-run on v4.8: credit (WS17), chains (WS18), labor (WS9; the
  gap model then runs again, because `labor_binds` reads the labor output) and
  the binding map. Electricians: 47.9k / 75.8k / 93.6k FTE in 2026-2028;
  P(labor binds) 12% / 21%; in `labor_binds` power-on falls 2.4% in 2027 and
  11.9% in 2028, and chips bind in 64% / 82% of runs. Credit: expected cost of
  idle capacity 17.7 / 36.0 / 40.1 / 53.1 / 70.0 $B in 2026-2030 (P90 29 / 75 /
  89 / 99 / 129); Oracle P(cash > 10% of 2028 OCF) 7% / 23% / 33% in 2028-2030
  (lab chain first 27% / 47% / 56%; site ledger 5% / 23% / 35%);
  cancellations 2029-2030 18.8 GW (P90 39.4), one-off $24B (P90 $58B).
  Racks, optics and trackers were not re-run: 2027 does not change, and the
  2028 US power headroom moves from about 12.7 to about 12.5 GW.

So the regional build confirms the placeholder within 1-2 GW and does not move
the call: chips bind in 2029-2030 in about 88-91% of runs. What it changes is
the range of idle power after 2028. The case that would move it is the upside
(`grid_all_at_plan`), and it points to more idle power, not less.

## Model v4.9: 2029-2030 on-site nameplate from WS20 (2026-12-13)

`model/gap_model_v4.py` now takes the 2029-2030 on-site nameplate from the WS20
path `gap_model_cases.onsite_ws20` of `supply/turbines/out/turbines_balance.json`
(23.0 / 22.9 GW at P50; P10-P90 16.4-30.6 and 15.4-31.7) in place of the v4.2
placeholder (26 / 30). WS7's 2026-2028 path does not change.
`supply/bridge_to_grid/build_bridge.py` now takes its 2029-2030 technology mix
and frames share from WS20, so the 2029-2030 overbuild moves a little (1.453 to
1.432 and 1.423 GW of nameplate per GW of load at P50). The v4.8 outputs are
kept in `model/results/gap_results_v4_8.json`, `vs_v4_8` in the results holds
the deltas, and the case `onsite_v4_8` gives the v4.8 numbers again. 2028 moves
a little because the 2028 install-lag credit (WS13) reads the 2029 path (+2.5 to
+2.3 GW).

| Year | On-site load, GW: v4.8 → v4.9 (P10-P90) | Total switched on, GW: v4.8 → v4.9 (P10-P90) | Power for AI, GW: v4.8 → v4.9 (P10-P90) | Gap, GW: v4.8 → v4.9 | P(chips bind) | Weighted (30% government pace) | Idle power at year end, P50 (P90): v4.8 → v4.9 |
|---|---|---|---|---|---|---|---|
| 2026-2027 | unchanged | unchanged | unchanged | unchanged | unchanged | unchanged | unchanged |
| 2028 | 14.5 → 14.5 | 39.8 → 39.8 | 41.6 → 41.4 (30.8-54.4) | −12.5 → −12.2 | 92.4% → 92.4% | 89.9% → 89.8% | 10.2 (33.9) → 10.0 (33.4) |
| 2029 | 17.8 → 16.0 (11.4-21.5) | 45.2 → 43.4 (33.3-55.7) | 46.2 → 43.8 (33.6-56.4) | −16.1 → −13.8 | 91.3% → 90.1% | 89.9% → 88.4% | 26.6 (62.4) → 23.9 (57.2) |
| 2030 | 20.4 → 16.0 (10.8-22.3) | 49.7 → 45.4 (33.8-59.8) | 50.7 → 45.7 (32.9-62.2) | −19.2 → −14.5 | 88.3% → 84.1% | 86.8% → 82.1% | 46.3 (96.9) → 38.8 (84.4) |

- P(idle power at year end), 70/30 view: 68.2% / 80.8% / 83.9% in 2028-2030
  (v4.8 68.5% / 82.2% / 86.9%). The install-lag credit falls in 2029-2030 (1.4
  to 0.8 and 0.6 GW) because less new on-site power arrives the next year.
- Who binds 2028 (70/30 view): money 84%, power 10% (unchanged).
- Cases (gap P50 and P(chips bind); idle power at end-2030, P50 (P90)):

| Case | What changes | 2028 | 2029 | 2030 | Idle power end-2030 |
|---|---|---|---|---|---|
| Base (v4.9) | — | −12.2 (92%) | −13.8 (90%) | −14.5 (84%) | 38.8 (P90 84.4) |
| `onsite_v4_8` | v4.2 placeholder (gives v4.8 again) | −12.5 (92%) | −16.1 (91%) | −19.2 (88%) | 46.3 (P90 96.9) |
| `onsite_ws20_supply_ceiling` | nameplate at the makers' supply for US data centers (24.4 / 26.7 GW) | −12.4 (93%) | −15.2 (92%) | −17.6 (89%) | 43.3 (P90 88.1) |
| `onsite_ws20_low_fill` | buyers fill 30% of open slots (21.5 / 19.4 GW) | −12.1 (92%) | −12.4 (88%) | −11.8 (80%) | 34.5 (P90 79.7) |
| `onsite_outside_views` | about 6 GW a year, the outside trackers' pace | −10.4 (89%) | −0.6 (52%) | −3.2 (59%) | 12.3 (P90 56.0) |

- In `onsite_outside_views` the worst tenth of runs ends 2030 with about 31 GW
  of chips that wait for power (cumulative gap P90 +30.6 GW).
- Dependents re-run on v4.9: credit (WS17), chains (WS18), labor (WS9; the gap
  model then runs again, because `labor_binds` reads the labor output) and the
  binding map. Electricians: 47.9k / 75.7k / 92.0k FTE in 2026-2028 (2028 need
  falls with the 2029 on-site path); P(labor binds) 12% / 20% (21% in 2027 or
  2028); in `labor_binds` power-on falls 3.6% in 2027 and 10.8% in 2028, and
  chips bind in 62% / 84% of runs. Credit: expected cost of idle capacity 17.7 /
  36.0 / 40.0 / 50.5 / 64.0 $B in 2026-2030 (P90 29 / 75 / 90 / 96 / 120);
  Oracle P(cash > 10% of 2028 OCF) 7% / 22% / 30% in 2028-2030 (lab chain first
  26% / 46% / 53%; site ledger 5% / 21% / 31%); cancellations 2029-2030 14.2 GW
  (P90 32.0), one-off $18.4B (P90 $46.8B). Chains: model idle power at end-2028
  P50 8.0 GW, P(idle) 0.689. Binding map: 2028 shares move by 1 point or less.
  Racks, optics and trackers were not re-run: 2027 does not change, and the
  2028 US power headroom moves from about 12.5 to 12.2 GW.
- Power capex 2026-2030 [E]: about $500B, against $520B in v4.8 (the 2029-2030
  on-site nameplate falls by about 10 GW at about $2.1B per GW).

So the maker count cuts 2029-2030 on-site nameplate by about 3 and 7 GW and
idle power at end-2030 by about 7.5 GW at P50, but it does not move the call:
chips still bind in 2029-2030 in about 82-90% of runs. The case that would
move it is the downside (`onsite_outside_views`): at about 6 GW a year,
2029-2030 come close to balance.

## Model v4.10: 2029-2030 chips from money, by buyer (WS21) (2026-12-13)

`model/gap_model_v4.py` now takes the 2029-2030 growth of global chips from the
WS21 path `ws21_2029_2030.gap_model_cases.ws21` of
`supply/money/out/money_balance.json`: 1.086 (P10-P90 0.947-1.228) in 2029 and
1.086 (0.956-1.224) in 2030, in place of the flat 1.08 (0.90-1.28) used since
v3. The model keeps its own year-to-year correlation (about 0.57; WS21 gives
0.571). 2026-2028 do not change. The v4.9 outputs are kept in
`model/results/gap_results_v4_9.json`, `vs_v4_9` in the results holds the
deltas, and the case `chips_flat_1_08` gives the v4.9 numbers again.

| Year | Chips worldwide, GW: v4.9 → v4.10 (P10-P90) | US chips, GW: v4.9 → v4.10 (P10-P90) | Gap, GW: v4.9 → v4.10 | P(chips bind) | Weighted (30% government pace) | Idle power at year end, P50 (P90): v4.9 → v4.10 |
|---|---|---|---|---|---|---|
| 2026-2028 | unchanged | unchanged | unchanged | unchanged | unchanged | unchanged |
| 2029 | 49.4 (35.2-67.8) → 49.7 (36.8-65.5) | 29.8 (20.8-41.7) → 30.0 (21.7-40.4) | −13.8 → −13.7 | 90.1% → 91.2% | 88.4% → 89.6% | 23.9 (57.2) → 23.9 (57.0) |
| 2030 | 53.2 (33.7-81.9) → 53.9 (36.9-76.5) | 30.8 (19.1-48.2) → 31.1 (20.8-45.3) | −14.5 → −14.3 | 84.1% → 86.0% | 82.1% → 83.9% | 38.8 (84.4) → 38.6 (83.6) |

- P(idle power at year end), 70/30 view: 81.1% / 84.8% in 2029-2030 (v4.9
  80.8% / 83.9%).
- Who binds 2028 (70/30 view): money 84%, power 10% (unchanged).
- Cases (gap P50 and P(chips bind); chips worldwide in 2030; idle power at
  end-2030, P50 (P90)):

| Case | What changes | 2029 | 2030 | Chips worldwide 2030, GW | Idle power end-2030 |
|---|---|---|---|---|---|
| Base (v4.10) | WS21 growth | −13.7 (91%) | −14.3 (86%) | 53.9 (36.9-76.5) | 38.6 (P90 83.6) |
| `chips_flat_1_08` | flat ×1.08 a year (gives v4.9 again) | −13.8 (90%) | −14.5 (84%) | 53.2 (33.7-81.9) | 38.8 (P90 84.4) |
| `ws21_consensus_path` | consensus hyperscaler capex (Vanguard) [Fs] | −15.7 (95%) | −15.6 (90%) | 51.5 (37.1-70.1) | 42.1 (P90 86.4) |
| `ws21_sa_nov13_spend` | SemiAnalysis spend growth after its 13 Nov cut [Fs] | −14.5 (94%) | −12.8 (86%) | 56.5 (42.7-73.6) | 38.2 (P90 82.6) |
| `ws21_capex_plateau` | capex flat after 2028 [S] | −15.5 (95%) | −17.9 (94%) | 47.6 (35.5-62.8) | 44.3 (P90 88.2) |
| `ws21_lab_miss` | labs reach half of plan [S] | −16.1 (96%) | −18.8 (95%) | 46.0 (32.8-63.2) | 45.7 (P90 89.7) |
| `ws21_credit_tight` | credit tight for levered builders [S] | −15.0 (94%) | −16.8 (91%) | 49.3 (34.1-69.7) | 42.6 (P90 87.1) |
| `ws21_lab_miss_credit_tight` | both [S] | −17.4 (97%) | −21.0 (97%) | 42.1 (30.5-57.0) | 49.3 (P90 93.0) |
| `ws21_lab_beat` | labs at or above plan [S] | −11.3 (87%) | −9.2 (75%) | 63.0 (45.5-85.0) | 31.1 (P90 76.5) |
| `ws21_price_flat` | price per GW flat [S] | −12.8 (89%) | −12.6 (83%) | 56.8 (38.9-80.7) | 36.0 (P90 81.3) |
| `ws21_price_high` | price per GW high [S] | −15.9 (95%) | −18.6 (94%) | 46.3 (31.6-65.7) | 45.3 (P90 89.6) |
| `ws21_top_of_ranges` | every growth input at P90 [S] | −7.8 (77%) | −1.3 (54%) | 76.7 (57.2-101.2) | 19.8 (P90 66.0) |

- Dependents re-run on v4.10: credit (WS17), chains (WS18) and the binding map
  (WS0). Chains and the binding map do not change (they read 2026-2028).
  Credit: expected cost of idle capacity 17.7 / 36.0 / 40.0 / 50.2 / 62.3 $B in
  2026-2030 (P90 29 / 75 / 90 / 95 / 117); Oracle P(cash > 10% of 2028 OCF)
  7% / 22% / 30% in 2028-2030 (lab chain first 26% / 46% / 54%; site ledger
  5% / 21% / 31%); cancellations 2029-2030 14.3 GW (P90 31.3), one-off $18.4B
  (P90 $45.8B); built idle power at end-2030 18.9 GW (P90 50.4); cash run rate
  for empty halls at end-2030 $18.6B (P90 $50.2B). Labor, racks, optics and
  trackers were not re-run: they read 2026-2028, which do not change.

So the money count confirms the 2029-2030 median (about 8.6% a year against
8%) and narrows the tails (2030 chips worldwide 37-77 GW at P10-P90, against
34-82 GW). The call does not move: chips bind in 2029-2030 in about 84-91% of
runs. Only every growth input at P90 (about $2.9T of all-buyer capex in 2030)
comes close to closing the 2030 gap.

## Model v4.11: 2029-2030 US share by buyer and region (WS22) (2026-12-13)

`model/gap_model_v4.py` now takes the 2029-2030 US share of global chips from
the WS22 path `gap_model_cases.us_share_ws22` of
`supply/us_share/out/us_share_balance.json`: 68.9% (P10-P90 63.7-73.6) in 2029
and 68.3% (62.6-73.4) in 2030, in place of WS12's extension (67.5% and 65.4%).
No random draw changes (only the share triples move), so chips worldwide, power
and 2026-2028 do not change. The v4.10 outputs are kept in
`model/results/gap_results_v4_10.json`, `vs_v4_10` in the results holds the
deltas, and the case `us_share_ws12` gives the v4.10 numbers again.

| Year | US chips, GW: v4.10 → v4.11 (P10-P90) | Gap, GW: v4.10 → v4.11 (P10 to P90) | P(chips bind) | Weighted (30% government pace) | Idle power at year end, P50 (P90): v4.10 → v4.11 |
|---|---|---|---|---|---|
| 2026-2028 | unchanged | unchanged | unchanged | unchanged | unchanged |
| 2029 | 30.0 (21.7-40.4) → 30.6 (22.1-41.3) | −13.7 → −13.1 (−26.7 to −0.0) | 91.2% → 90.0% | 89.6% → 88.2% | 23.9 (57.0) → 23.3 (56.4) |
| 2030 | 31.1 (20.8-45.3) → 32.5 (21.8-47.2) | −14.3 → −12.9 (−31.0 to 4.5) | 86.0% → 83.2% | 83.9% → 80.8% | 38.6 (83.6) → 36.6 (81.8) |

- P(idle power at year end), 70/30 view: 80.2% / 83.1% in 2029-2030 (v4.10
  81.1% / 84.8%).
- Who binds 2028 (70/30 view): unchanged.
- Cases (US share P50 in 2029 / 2030; gap P50 and P(chips bind); US chips in
  2030; idle power at end-2030, P50 (P90)):

| Case | What changes | US share 2029 / 2030 | 2029 | 2030 | US chips 2030, GW | Idle power end-2030 |
|---|---|---|---|---|---|---|
| Base (v4.11) | WS22: mean of the buyer lens and the region lens | 68.9% / 68.3% | −13.1 (90%) | −12.9 (83%) | 32.5 (21.8-47.2) | 36.6 (P90 81.8) |
| `us_share_ws12` | WS12's extension, 0.5-3.5 points off a year (gives v4.10 again) | 67.5% / 65.4% | −13.7 (91%) | −14.3 (86%) | 31.1 (20.8-45.3) | 38.6 (P90 83.6) |
| `ws22_buyer_lens` | the buyer lens alone [E] | 67.7% / 65.8% | −13.6 (91%) | −14.1 (86%) | 31.3 (20.9-45.7) | 38.4 (P90 83.4) |
| `ws22_region_lens` | the region lens alone [E] | 70.2% / 70.8% | −12.5 (89%) | −11.7 (81%) | 33.7 (22.6-48.9) | 34.9 (P90 80.2) |
| `ws22_ledger_lens` | non-US chips grow with the ledger of named sites abroad from the measured 2026 level [E] | 75.6% / 74.1% | −10.2 (83%) | −10.3 (77%) | 35.2 (23.6-51.2) | 31.0 (P90 76.8) |
| `ws22_policy_tight` | export rules, Gulf security and the idle-power pull at P90; sovereign demand, opposition, moves and the region term at P10 [S] | 72.4% / 75.3% | −11.5 (87%) | −9.6 (75%) | 35.9 (24.1-52.0) | 31.7 (P90 77.3) |
| `ws22_ex_us_surge` | the reverse: sovereign demand, opposition, moves and the region term at P90 [S] | 65.0% / 60.5% | −14.8 (93%) | −16.6 (90%) | 28.8 (19.3-41.8) | 42.1 (P90 86.7) |
| `china_reopens` | China takes 2.5 GW a year of US chips (1.0-4.5) [S] | 65.4% / 65.0% | −14.6 (93%) | −14.4 (86%) | 31.0 (20.7-45.0) | 42.4 (P90 87.2) |

- Other cases move with the new share: each WS21 case's 2030 gap is 1.0-2.0 GW
  smaller, and `ws21_top_of_ranges` (every growth input at P90) now closes the
  2030 gap (+0.7 GW; P(chips bind) 48%; −1.3 GW and 54% in v4.10).
  `onsite_outside_views`: P(chips bind) 49% / 55% in 2029-2030, idle power at
  end-2030 10.2 GW, idle chips at end-2030 31.0 GW at P90.
- Dependents re-run on v4.11: credit (WS17), chains (WS18), labor (WS9) and
  the binding map (WS0). Chains, labor and the binding map do not change (they
  read 2026-2028). Credit: 671 values change, all in 2029 or 2030. Expected
  cost of idle capacity 17.7 / 36.0 / 40.0 / 50.1 / 62.3 $B in 2026-2030 (P90
  29 / 75 / 90 / 96 / 118); the mix moves from idle power (P50 $24.9B and
  $36.9B in 2029-2030, was $25.6B and $39.0B) to idle chips (P90 $75.4B and
  $70.0B, was $73.0B and $59.7B). Cash charges for empty halls $11.1B (P90
  $36.5B) and $16.0B (P90 $45.9B). Oracle P(cash > 10% of 2028 OCF) 7% / 21% /
  29% in 2028-2030 (lab chain first 26% / 45% / 53%; site ledger 5% / 21% /
  30%); cancellations 2029-2030 13.0 GW (P90 30.2), one-off $16.8B (P90
  $44.0B); built idle power at end-2030 18.0 GW (P90 49.7); cash run rate for
  empty halls at end-2030 $17.7B (P90 $49.5B).

So the US keeps a little more of the 2029-2030 chips than the trend gave (about
0.6 GW more in 2029 and 1.4 GW more in 2030), and the call does not move: chips
bind in 2029-2030 in about 81-90% of runs. For lenders the total expected cost
is the same; a little of it moves from idle power to idle chips.

## The database catalog and the bottleneck ledger (2026-12-13)

`catalog/` is the index of everything above. `catalog/registry.json` is kept by
hand: one entry per data asset (32 of them, 149 files) with what one record is
(site, generator, state and month, zone, buyer, maker, product, region), the
source, how we reach it, the as-of date, the label and which model reads it. It
also holds the model map (v1 to v4.11: date, kind, what each version replaced),
the inputs that are still top-down, and the sources we cannot read in full with
what each gap costs. `catalog/build_catalog.py` checks every path, counts the
records and writes `catalog/out/`:

- `CATALOG.md`: the model map, the call by year, the bottleneck ledger, the
  data assets and the access tables in readable form.
- `catalog.json`: the same in full, with every file and its description from
  the Files table below.
- `bottleneck_ledger.csv` and `.json`: one row per link and year (49 rows):
  supply (P10, P50, P90), demand, headroom ratio, the chance that supply is
  below demand, the share of runs in which the link sets US additions, and a
  status (binds, tight, loose). Chip links for 2026-2028 come from the binding
  map (WS0); usable power for 2026-2030 and the 2029-2030 chip level come from
  gap model v4.11. If `supply/rent/out/rent_balance.json` exists (WS23), its
  rent note is joined by link. Two memory-market rows per year for 2026-2028
  (`dram`, `nand`) come from the memory balance (WS24); they show a price
  state, not a cap on chips. Liquid cooling has a 2028 row since 2026-12-13.
- `access_check.tsv`: `catalog/check_access.sh` sends one plain ranged GET per
  file that the fetch scripts use (14 files on epoch.ai, www.eia.gov,
  www.census.gov, www.pjm.com, www.ercot.com, cdn.misoenergy.org and
  interchange.puc.texas.gov). On 2026-12-13 all 14 were served.
- `audit_2027_2028.md` and `.json`: the depth check of 2027 and 2028, written
  by `catalog/build_audit_2027_2028.py` (see the section "Depth check of 2027
  and 2028" above). Run it after the catalog and the rent script.

Re-run both after every workstream:

```bash
bash catalog/check_access.sh catalog/access_urls.tsv catalog/out/access_check.tsv
python3 -I catalog/build_catalog.py
```

The script stops with exit code 1 if a listed path is missing or a count fails.

## Files

| Path | What it is |
|---|---|
| `catalog/registry.json` | Hand-kept registry: 61 data assets (2026-12-20) (record unit, source, access, as-of date, label, feeds), the model map v1 to v4.11 + back-test, the inputs still top-down, and the sources we cannot read in full |
| `catalog/build_catalog.py` | Checks every listed path, counts records, joins the README file descriptions and the access check, and builds the bottleneck ledger from the binding map and gap model v4.11 |
| `catalog/check_access.sh`, `catalog/access_urls.tsv` | Health check of the data pulls: one plain ranged GET per source file that the fetch scripts use |
| `catalog/audit_inputs_2027_2028.json` | Hand-kept audit sheet for 2027-2028: the grade rules, 19 inputs (what each is counted from, the evidence, the cross-check, the gap, the next fix, the grade by year and the model cases that test it), what is fixed by contract and what is not |
| `catalog/build_audit_2027_2028.py` | Depth check of 2027 and 2028: joins the audit sheet to the ledger, the gap results (70 cases), the memory balance and the rent output; writes the depth score, every input by year, the move of the gap in every case and rent by link for 2027-2028; no random draws; a percent exactly on a rounding edge shows one more decimal (WP104); exit code 1 if a check fails |
| `catalog/out/` | `CATALOG.md`, `catalog.json`, `bottleneck_ledger.csv`, `bottleneck_ledger.json`, `access_check.tsv`, `audit_2027_2028.md`, `audit_2027_2028.json` |
| `rebuild/trace_run.py` | Runs one repo script as `python3 -I` would and records the repo files it opens to read and to write, and the arguments of its child processes (a Python audit hook; standard library only) (WP102) |
| `rebuild/rebuild_check.py` | Rebuild check: runs every python line of the "How to run" block from the repo's inputs under `rebuild/trace_run.py`, hashes the folder after each line, re-runs the lines whose inputs changed until a pass changes nothing, and writes the changed files (which line, and why), the lines that read a file before it is written, the loops and a dependency order; `--plan` and `--order` run nothing (WP102) |
| `rebuild/inputs/rebuild_inputs.json` | Hand-kept: the README lines the rebuild check skips (installs, downloads, the PDF render, the stale scan), the work-folder placeholder, the catalog's size reads, the dated download folders of 2026-12-20, the time limit and the most passes |
| `rebuild/out/rebuild_check.json`, `rebuild/out/rebuild_check.md` | The last rebuild check: each line's runs, the changed files, the order issues, the loops and a dependency order |
| `docgen/gen_rent_tab.py`, `docgen/gen_db_tab.py` | Text of the doc tabs "Bottlenecks and rent" and "Database and model map", built from the rent, memory, catalog and audit outputs. The numbers come from the JSON files (half-up rounding; from WP76 the rent tab reads `supply/rent/out/rent_balance_raw.json`, so each rent number is rounded once; from WP104 a percent exactly on a rounding edge shows one more decimal in the DB tab, and from WP105 in the rent tab, whose who-binds cells now read `supply/binding_map/out/binding_map.json`; from WP107 a "Totals." note after the rent tab's pool table gives the sums of the link rows as shown against the pool medians); the sentences are in the scripts |
| `docgen/gen_rent_chart.py`, `docgen/static/rent_chart_tmpl.jsx` | Code of the chart in the rent tab (rent pool by group; rent by link) and, from WP76, the data rows of the chart by world (`rent_worlds_rows.txt`), built from `supply/rent/out/rent_balance_raw.json` (six decimals, so each label and tooltip is rounded once; the function `r6` stops at a rounding tie) |
| `docgen/split_parts.py` | Splits a generated tab text into parts that fit in one doc call, and checks that the parts give the text again |
| `docgen/static/rent_tab_sources.md` | Source list of the first rent run (WS23), reused by the rent-tab script |
| `docgen/gen_summary_report.py` | The summary report for the investor: one self-contained HTML file (the call, the view for a credit book and for an equity book, the gap by year, the bottlenecks, the rent, memory, credit, the scenarios, the evidence grades, the catalysts, the build history and the conversion factors; from 2026-12-18 a decision page first, and the rent and credit cost in each of the four worlds). The charts are inline SVG. The numbers come from the model outputs (half-up rounding; from WP76 the rent numbers come from `supply/rent/out/rent_balance_raw.json`, so each is rounded once; from WP105 a whole percent exactly on a rounding edge shows one more decimal; from WP106 the credit table's cash charges, the four worlds' deferred orders and the idle-cost chart's tips show one more decimal on an edge, as the doc does, and the backlog table's AI parts and totals show a whole $B with one decimal on an edge; from WP107 a "Numbers" item in "What this report is" states the rounding and totals rule); the sentences, the dated releases and the positioning rules are in the script |
| `recon/inputs/outside_reports.json` | Hand-kept database of outside reports (2026-12-19): 60 sources, 73 figures on our basis (publisher, date, label, quality grade, kind, value as published, conversion), 45 evidence items, 22 tests with verdicts and conviction, 8 back-test rows, 5 revision paths, the weights of the four views and the texts of the four worlds; the block `mix_2027` (WP30: Rystad's two 2027 shares and PJM count, and a ladder of outside on-site shares; `recon/build_recon.py` does not read it) |
| `recon/build_recon.py` | The reconciliation: scores 22 model outputs against the outside figures (forecasts and actual counts make the outside median; floors and ceilings are bounds), blends 20 worlds (5 power paths x 4 chip cases from the gap model) under four sets of weights, finds the break-even power, and writes the back-test and the revision table; no random draws of its own |
| `recon/mix_check.py`, `recon/out/mix_check.json` | The 2027 mix check (WP30): our grid, hybrid (bridge) and on-site split against Rystad's 2027 shares, PJM's own preview of 2026-12-18 and the 2027 break-even, with a ladder of outside on-site shares; changes no model output |
| `recon/out/recon.json`, `recon/out/scorecard.md` | Outputs of the reconciliation: the tests with every outside row, the blends, the four worlds, the break-even, the money ladder, the under-construction check, the back-test; the scorecard as a table with one paragraph for each test |
| `chain/build_chain.py` | The chip chain, wafers to tokens, 2025-2030 (WP31): wafers for logic, packaging and memory; growth by supplier; chips and HBM by vendor; vendor AI revenue against what buyers fund and the vendors' outlooks; GW by vendor and the US share; US power by region; tokens a month (40,000 draws); WP53 adds the token balance (the demand growth the fleet can absorb by year, even at Google's use level); WP55 adds an outside check of the capacity growth against Epoch AI's data on chips sold; WP56 adds a check of how much of the 2026 count is measured, and of our fill against the vendors' guides; WP57 links the token balance to the money side of the call (the reconciled chance that chips are the limit when money caps chips and when it is ample). From WP105 a whole percent exactly on a rounding edge shows one more decimal in `chain/out/chain_table.md`. Reads the workstream outputs, the gap model and the reconciliation, and feeds nothing back |
| `chain/inputs/chain_inputs.json` | Hand-kept inputs of the chain (2026-12-18): 26 sources (TrendForce's 3Q26 ranking of chip designers added in WP51, a cross-check of step 4; ByteDance's token count and the Chinese clouds' 2027 budget shift added in WP52; Tom's Hardware on Huawei's HBM limit added in WP53; Epoch AI's inference capacity and compute additions of chips sold added in WP55; Epoch AI's chip-sales data and the vendors' fourth-quarter guides added in WP56); 2025 references (packages, CoWoS, HBM, revenue); packages per wafer for the parts that WS4b does not cover; HBM per package; vendor revenue (reported, guided, Street, and the fourth-quarter guide check of WP56); tokens per MW by chip class, the use factors and the demand checks |
| `chain/out/chain.json`, `chain/out/chain_table.md` | Output of the chain: the eight steps by year (P50, with P10-P90 for GW and tokens), the checks against WS2, WS3 and WS4b, and the tables of the main tab's section "Chip chain, 2025-2030" |
| `supply/standby/build_standby.py` | Standby generators for US data centers, 2026-2030 (WP32): need (AI grid halls, AI on-site halls, other data centers, replacement) at today's designs, under grid rules and at one-to-one cover, against US supply by maker; P(short), the break-even cover and the AI grid power that waits for sets (40,000 draws). Reads the gap model and feeds nothing back |
| `supply/standby/inputs/standby_inputs.json` | Hand-kept inputs of the standby check (2026-12-18): 13 sources; price per GW; seven makers with 2026 data-center revenue, growth and US share; cover by hall type and the two rule cases; US replacement need; the non-US loads (non-AI and China AI) for the world check |
| `supply/standby/out/standby_balance.json`, `supply/standby/out/standby_table.md` | Output of the standby check: need, supply, ratio and P(short) by year and case, supply by maker, the break-even cover and the 2026-2030 totals; feeds the binding map's standby row |
| `supply/standby/pjm_backup_check.py` | A PJM backup rule on the standby balance (WP43): runs the WP32 model's own code and draws (the base must equal `standby_balance.json`), takes PJM's share of US AI grid adds from the chain's regional P50s and applies three cover cases (PJM grid rules, PJM one-to-one, one-to-one with batteries taking part) as floors on that share; feeds the rent model's set-maker memo. WP44: a filed-date sensitivity (rule from 16 March 2027), Virginia's share of US AI grid adds and the Tier 4 cost per kW, in a `wp44` block |
| `supply/standby/inputs/pjm_backup_inputs.json` | Hand-kept inputs of the PJM backup check (2026-12-18): DOE's five 202(c) backup-generator orders to PJM in 2026 (dates), the share of each year a rule is in force, the three cases, DOE's 35 GW of unused US backup generation; WP44: PJM's filings of 16 November 2026, PJM's 10 GW of computational load, three load transfers to on-site generators, the filed-date sensitivity, Virginia's Dominion shares and the Tier 4 aftertreatment cost; 16 sources |
| `supply/standby/out/pjm_backup_check.json`, `supply/standby/out/pjm_backup_check.md` | Output of the PJM backup check: by case and year the added need, US supply / need, P(US short), sets short and AI grid power waiting for sets, with the base and the WP32 US-wide cases; the order table |
| `supply/gas/build_gas.py` | Gas for AI power, 2026-2030 (WP32): Bcf/d for on-site plants (by technology, from the turbines and bridge outputs) and for the gas share of grid energy, against EIA's December 2026 STEO, the outside 2030 views and six supply regions; the Jupiter slip test (40,000 draws). Reads the gap model, the turbines balance and the bridge balance and feeds nothing back |
| `supply/gas/inputs/gas_inputs.json` | Hand-kept inputs of the gas check (2026-12-18): EIA STEO numbers, heat rates and load factors by technology, the gas share of marginal grid energy, outside 2030 views, the six regions with their pipeline status and the map of turbines projects to regions |
| `supply/gas/out/gas_balance.json`, `supply/gas/out/gas_table.md` | Output of the gas check: Bcf/d by year (on-site, grid, total), the checks against EIA (share of dry-output growth, sales growth, power burn), the outside views, the regions and the Jupiter test; feeds the binding map's gas row |
| `supply/screen/build_screen.py` | Screen of more bottlenecks (WP33): local moratoriums cut from the grid line of the gap model's own draws in the 20 worlds of the reconciliation (four cases; the base run must give the stored chances), China's mineral deadlines of January 2027 and ten screen rows (the seventh, NERC's large-load rules, added in WP34; the eighth, PJM's capacity shortfall and FERC's large-load orders, in WP35; the ninth, the federal permitting law BAAJA, in WP38; the tenth, high-capacitance MLCCs for AI servers, in WP50). Reads the gap model, the reconciliation, the site ledger and the gas balance; feeds nothing back (about 90 seconds) |
| `supply/screen/inputs/screen_inputs.json` | Hand-kept inputs of the screen (2026-12-18): 54 sources (TrendForce's MLCC press release added in WP51; two on MLCCs and InP substrates added in WP50; five on DOE's backup-generator orders to PJM added in WP43; four on PJM's filings and generator permits added in WP44); SemiAnalysis's and Rystad's moratorium counts, the IT-to-facility factor and the four cases; three China controls; the screen rows; the `shocks` block of WP34, WP35 and WP42 (the eight shock units, the ladder and the two stored Texas cases) |
| `supply/screen/build_shocks.py` | Shock ladder (WP34): each named power shock (the Jupiter slip, generator cover at half of load and in full, SemiAnalysis's and Rystad's moratorium counts; a PJM state hold from WP35; a Northern Virginia hold from WP42) and four combinations cut from the grid line of the gap model's draws in the 20 worlds, with the install-lag credit; adds the two stored Texas cases of WP12. Reads `screen.json`, the standby and gas balances, the gap model and the reconciliation; the base run must give the stored chances; feeds nothing back (about 3 minutes) |
| `supply/screen/out/shocks.json`, `supply/screen/out/shocks_table.md` | Output of the shock ladder: the cut units, cuts, power on and P(chips bind) (base draws, inside view, reconciled) by case and year, the room to the break-evens, the Texas cases, the summary of which shocks flip each year and the NERC screen row |
| `supply/screen/out/screen.json`, `supply/screen/out/screen_table.md` | Output of the screen: cuts, power on and P(chips bind) (base draws, inside view, reconciled) by case and year, the room to the break-evens, the China calendar and the screen table |
| `docgen/render_report_pdf.js` | PDF copy of the summary report (A4), made with the pre-installed Chromium through Playwright. `--shots <dir>` also writes a desktop and a phone screenshot and prints the phone overflow and the count of console errors |
| `docgen/check_call_table.py`, `docgen/stale_scan.py` | Checks of the doc against the outputs, on markdown exports of the tabs: the cells of "The call in numbers" on the main tab ("bad 0" when they match), and the numbers in a tab that match an output value of an earlier commit but not the value now (a list for a hand check; WP66) |
| `docgen/total_scan.py` | Check of the doc's tables against themselves (WP107), on markdown exports of the tabs and the report's HTML: each total row against the sum of the rows above it as shown (the middle value of a low-mid-high cell), in five classes (ok, rounding, explained, notsum, hand); a "Totals." note or a word in the header, the total row or the text near the table explains a gap; exit 1 while a hand item is left |
| `docgen/chart_scan.py`, `docgen/charts_manifest.json` | Check of the doc's charts against the outputs (WP103, WP104): the manifest lists every chart and diagram in the doc (tab, widget, embed, title), the repo files its numbers come from and the workstream that last checked it (hand-kept, one chart per line); the scan lists the charts whose sources changed since that check and, with the listed charts' code saved as files, the numbers in a chart that match an old value but not the value now (a list for a hand check); with markdown exports of the tabs, each model version that a chart's caption or code names other than the manifest's "model_version" and the chart's "labels_ok", and each caption it cannot find; with the code saved, each number with decimals in a chart's data that its listed sources do not hold, after the chart's "values_ok" (WP104) |
| `report/` | `ai_power_vs_chips_summary.html` and `ai_power_vs_chips_summary.pdf`: the summary report as of 2026-12-18 (gap model v4.11, with the test against outside reports, the decision page and the views by world). `site_ledger_2027.html`: the evidence for the model's 2027 and 2028 power switched on (grades, utility documents, permits) and the named-site ledger |
| `model/gap_model_v1.py` | Version 1 (2026-12-06) |
| `model/gap_model_v2.py` | Version 2 (2026-12-08): SemiAnalysis's Nov 13 chip cut, faster BTM ramp, scenarios with common random numbers |
| `model/gap_model_v3.py` | Version 3 (2026-12-09): v2 base, plus the ERCOT-pause and government-pace cases and a weighted view |
| `model/gap_model_v4.py` | Version 4.11 (2026-12-13; v4.10, v4.9, v4.8, v4.7, v4.6, v4.5, v4.4, v4.3, v4.2, v4.1 and v4.0 earlier): v3 power side, with (v4.3) grid power for 2026-2028 from WS11, read from `supply/grid/out/grid_balance.json`, and (v4.4) the US share of global chips from WS12, read from `supply/us_share/out/us_share_balance.json`; chip inputs from the supply-chain workstreams; 2028 chips drawn from min(capacity, money); cases `v3_chip_inputs`, `chips_at_capacity_2028`, `substrates_deliver`, `supply_delivers`, (v4.2) `no_money_cap`, (WS7) `onsite_ws7` and `onsite_tracker_pace`, read from `supply/turbines/out/turbines_balance.json`, (WS8) `hv_gear_binds`, read from `supply/transformers/out/transformers_balance.json`, (WS9) `labor_binds`, read from `supply/labor/out/labor_balance.json`, (WS12) `us_share_v4_3`, `china_reopens`, `ex_us_surge` and `chips_follow_power`, and (v4.5, WS13) the AI share, install-lag credit and reuse, read from `supply/ai_share/out/ai_share_balance.json`, with cases `v4_4_power_side`, `ws13_share_only`, `ws13_lag_only`, `ws13_reuse_only`, `jll_mix`, `lbnl_cpu_flat`, `nonai_at_2018_2024_pace` and `lag_2m`, and (v4.6, WS15) facility watts per chip, read from `supply/facility_power/out/facility_power_balance.json`, with cases `facility_1_9`, `pue_1_2`, `all_gpu_sites_other_pue`, `global_mix_for_us`, `epoch_site`, `epoch_flat`, `prov_deep` and `prov_1`, and (v4.7, WS16) on-site overbuild by year and the bridge double count, read from `supply/bridge_to_grid/out/bridge_balance.json`, with cases `v4_6_onsite`, `all_bridges_move`, `bridge_fast`, `bridge_slow`, `most_bridges` and `ob_frontier_like`, and (v4.8, WS19) the 2029-2030 grid path from `supply/grid/out/grid_balance.json` (`gap_model_cases.grid_ws19`), with cases `grid_v4_7`, `grid_pjm_lf`, `grid_pjm_1in10` and `grid_all_at_plan`, and (v4.9, WS20) the 2029-2030 on-site nameplate from `supply/turbines/out/turbines_balance.json` (`gap_model_cases.onsite_ws20`), with cases `onsite_v4_8`, `onsite_ws20_supply_ceiling`, `onsite_ws20_low_fill` and `onsite_outside_views`, and (v4.10, WS21) the 2029-2030 chip growth from `supply/money/out/money_balance.json` (`ws21_2029_2030.gap_model_cases.ws21`), with cases `chips_flat_1_08`, `ws21_capex_plateau`, `ws21_consensus_path`, `ws21_sa_nov13_spend`, `ws21_lab_miss`, `ws21_credit_tight`, `ws21_lab_miss_credit_tight`, `ws21_lab_beat`, `ws21_price_flat`, `ws21_price_high` and `ws21_top_of_ranges`, and (v4.11, WS22) the 2029-2030 US share from `supply/us_share/out/us_share_balance.json` (`gap_model_cases.us_share_ws22`), with cases `us_share_ws12`, `ws22_buyer_lens`, `ws22_region_lens`, `ws22_ex_us_surge`, `ws22_policy_tight` and `ws22_ledger_lens`, and (WP26, 2026-12-18; base unchanged) cases `hybrid_ercot`, `hybrid_us_x2` and `hybrid_us_flat`, read from `supply/bridge_to_grid/out/hybrid_check_ercot.json`; (WS0) outputs `who_binds` (which link sets US AI additions, joined to the chip model by rank) and, per year, energized, idle chips and idle power with carry-over |
| `model/chip_inputs_v4.py` | Builds the v4 chip inputs: 2026 count and checks, 2027 plan x execution, capped by HBM, CoWoS, substrate, N3/N2 logic and (v4.2) money ceilings; 2028 = lower of capacity (substrate, logic) and money; (WS0) `binding_by_rank_bin`, the link that sets the chip level by 5% rank bin |
| `model/inputs/chip_inputs_v4.json` | Inputs for the script above, each with its basis and label |
| `model/results/` | Model outputs (JSON); `gap_results_v4_10.json`, `gap_results_v4_9.json`, `gap_results_v4_8.json`, `gap_results_v4_7.json`, `gap_results_v4_6.json`, `gap_results_v4_5.json`, `gap_results_v4_4.json`, `gap_results_v4_3.json`, `gap_results_v4_2.json`, `gap_results_v4_1.json`, `gap_results_v4_0.json`, `chip_inputs_v4_1.json` and `chip_inputs_v4_0.json` keep the earlier versions |
| `sites/fetch_epoch.sh` | Downloads Epoch AI's data-center data (CC BY 4.0) |
| `sites/epoch_sites.py` | Builds a per-site table of US AI campuses |
| `sites/site_rollup.py` | Rolls the sites up by grid region and buyer group (New Carlisle in PJM from 2026-12-18; it was in MISO) |
| `sites/site_detail.py` | Named-chip coverage per site and "MW with no named chips" |
| `sites/site_ledger.py` | Named-site ledger and evidence grades: joins the Epoch sites, the WS18 campus phases, the WS7 on-site projects and the sites of `extra_sites.json`, counts each site one time, and compares the result with the model's grid and on-site lines for 2026-2028. For 2027 and 2028 it grades the model's numbers by evidence (named sites, utility documents, air permits), and for 2028 it gives the Texas share and the Texas-freeze cases. Section 3d shows NERC's dated check by region (`sites/out/nerc_check.json`; WP27). Writes `sites/out/site_ledger.tsv`, `sites/out/site_ledger.json` and `report/site_ledger_2027.html` |
| `sites/texas_freeze.py` | Texas-freeze cases for 2028: runs the cases that `sites/site_ledger.py` writes (`evidence_2028.texas.freeze_cases`) on the gap model's draws, with the chance that chips are the limit in the base case, the inside view and the reconciled view. Runs the part of `model/gap_model_v4.py` before the scenario loop and writes none of the model's outputs. Writes `sites/out/texas_freeze_2028.json`. Order: the ledger, this script, the ledger again |
| `sites/gap_head.py` | Shared loader: runs the part of `model/gap_model_v4.py` before the scenario loop and returns `simulate`, `summarize`, `variant`, the base, the 5 power worlds, the 4 chip worlds and the two sets of weights; writes none of the model's outputs |
| `sites/arrival_rates.py` | On-time base rates (WORKPLAN row 36): cuts each evidence grade of the 2027 and 2028 power numbers by the rate that 2025-2026 projects kept, moves a part of the 2027 slip into 2028, and runs eight cases on the gap model's draws (about 56 seconds; the eighth, `backtest`, takes its rates from `sites/out/ontime_backtest.json`); its base case must give the stored chances; writes `sites/out/arrival_base_rates.json` (power by year, the chance that chips are the limit by chip world and on the reconciled mix, idle chips and idle power at each year end); since row 37 also `gap_rows`, the gap model's rows for 2026-2030 in each chip path, for the credit model |
| `sites/inputs/arrival_base_rates.json` | Hand-kept (2026-12-18): on-time rates by grade (low, mid, high, with basis and label), the eight cases (with `backtest`, row 39) and seven evidence items (Goldman Sachs's US note, SemiAnalysis, Currence, Sightline, Cleanview, Global Energy Monitor, NERC) |
| `sites/ontime_backtest.py` | WORKPLAN row 39 (2026-12-18): back-test of the on-time base rates with 27 phases of named 2025-2026 projects; shares on time by grade (count and MW, Jeffreys intervals), posteriors with a prior at the row-36 mid, grade 1 weighted by the builders of the ledger, carry-in, power by year and eight variants; writes `sites/out/ontime_backtest.json`, whose `case_rates` are the rates of the case `backtest` in `sites/arrival_rates.py` and `supply/credit/debt_by_site.py`. Order: the ledger, this script, `sites/arrival_rates.py` |
| `sites/inputs/ontime_backtest.json` | Hand-kept (edit the text, do not re-dump; 2026-12-18): 27 phases (due year, anchor, grade at the anchor and why, builder, power, promise, MW, outcome split and status, sources, label), 13 projects left out with the reason, and 57 sources |
| `sites/nerc_check.py` | WORKPLAN row 49 (WP27, 2026-12-18): dated check of the 2027-2028 grid numbers by region against NERC's forecasts of peak demand (all loads) by assessment area: NERC's growth in each calendar year as capacity (peak use 0.75; 0.65-0.85 for the range), the share of it that each region's median and P90 need, a PJM calibration (the data-center forecast behind NERC's numbers and the utilities' filings of 2026-09-29), the data-center part in SERC and WECC, the summer and winter updates, and a bear case (data centers are only half of NERC's growth in the regions with no dated document) run on the gap model's draws in the 20 worlds of the reconciliation (about 59 seconds; its base must give the stored chances). Changes no model output; writes `sites/out/nerc_check.json`. Order: the gap model, `recon/build_recon.py`, this script, the ledger, the summary report |
| `sites/inputs/nerc_area_forecasts.json` | Hand-kept (edit the text, do not re-dump; 2026-12-18): NERC's total internal demand by assessment area and year from the 2025 Long-Term Reliability Assessment (15 areas, 2026-2035), the 2026 summer and 2026/27 winter forecasts, 9 area texts on data-center and large loads, the map of 7 regions to areas, the data-center shares [E] for SERC and WECC, the bear-case share and its basis, and 4 sources |
| `sites/out/nerc_check.json` | Output of `sites/nerc_check.py`: by region and year, NERC's growth (MW and as capacity, with the range), the share needed at the median and P90, the totals (all seven regions; the regions with no dated document), the PJM calibration, the data-center part, the freshness of the forecasts and the bear-case runs (`base`, `nerc_dc_half`) with the stored chances |
| `sites/inputs/onsite_permits.json` | Hand-kept (checked again 2026-12-18): air permits and siting approvals for 22 on-site plants (agency, permit, status, MW, tenant, first power, sources), a permit class for each row of the WS7 project list (for 2027 and for 2028), trackers of on-site power, the Texas permit rules, the Texas block for 2028 (SemiAnalysis's Texas share and three facts on a Texas stop), and notes (among them the fuel-cell rule and SpaceX's Starbase application) |
| `sites/inputs/utility_evidence.json` | Hand-kept: documents of utilities and grid operators by region (nine PJM filings of 2026-09-29 with MW by year, ERCOT's audit and survey, Georgia Power, Duke, APS, Evergy, NV Energy, SRP, OG&E, TVA; checked again 2026-12-18; a kind and a note for 2028 in each region; Georgia Power's load by the winter of 2028/29 as the 2028 date for SERC, and ERCOT's verified Batch Zero base load for the 2028 study year as the 2028 date for ERCOT), checks against independent trackers, and state rules |
| `sites/inputs/extra_sites.json` | Hand-kept: named sites with dated capacity from sources other than Epoch, and sites that were found and not counted |
| `sites/epoch_explore.py` | Quick look at the Epoch files |
| `sites/out/` | Derived site tables (Epoch data as of 2026-12) |
| `gov/fetch_gov.sh` | Downloads the EIA, Census, PJM, MISO, ERCOT and Texas PUC files |
| `gov/eia_region.py` | EIA-860M: planned and recent plants by region, year and technology |
| `gov/eia_dc.py` | EIA-860M: plants whose names or notes tie them to data centers |
| `gov/eia861m_states.py` | EIA-861M: load growth by state (average MW, trailing 12 months) |
| `gov/steo_sales.py` | EIA STEO: retail sales by sector and the implied change in average load |
| `gov/census_dc.py` | Census C30: data-center construction spending |
| `gov/pjm_b9b.py` | PJM 2026 load forecast, Table B-9b: large-load adjustments by zone |
| `gov/gov_ledger.py` | Region ledger: campuses and chips vs firm plants, meters and PJM adjustments |
| `gov/ercot_moo.py` | ERCOT Monthly Operational Overview: large load approved to energize and drawn, by month, and the queue table by start year (WP84) |
| `gov/ercot_side_run.py` | ERCOT's 2026 count and three 2027 cases through copies of the grid build, the gap model and the reconciliation (WP84) |
| `gov/inputs/ercot_llis_2026.json` | The links to ERCOT's eleven monthly overviews of 2026, the queue tables read from the page images (January-July 2026) and the side-run cases |
| `gov/ercot_gen_forecast.py` | ERCOT's resource lists (December 2025 CDR; May and December 2026 reports): reserve margins rebuilt on each list, unit slips, planned thermal, the queue by fuel, and the room against our ERCOT path (WP85) |
| `gov/inputs/ercot_gen_forecast.json` | The links to ERCOT's three resource workbooks and the commission's orders on the skipped CDRs, the 2026 peak, the load-path settings, the reference margins and the signposts |
| `gov/ercot_gis.py` | ERCOT's monthly GIS reports (November 2025 to November 2026), project by project: gas with signed agreements by COD year, last year's slips and cancellations, the last six months before the 2026 peak, the resource-list drift and the room at the summer net peak to 2030 (WP86) |
| `gov/inputs/ercot_gis.json` | The links to ERCOT's GIS product page, document list and thirteen monthly workbooks (document IDs), the snapshot months, the slip windows, the room settings and the signposts |
| `gov/eia_pipeline.py` | EIA-860M generation pipeline by region (October 2024, 2025 and 2026 lists): on-time base rates by technology and status, planned retirements that went ahead, and the firm and storage MW expected in the 12 months to October 2027 and 2028 against our data-center grid adds by region (WP87) |
| `gov/inputs/eia_pipeline.json` | The links to the EIA-860M page and its three October workbooks, the sheets, the region map, the technology groups, the status classes, the rate thresholds, the storage credit, the two data-center name tokens and the signposts |
| `gov/nerc_margins.py` | NERC's 2025 Long-Term Reliability Assessment, all 23 area tables and Table 2: reserve-margin room by region for the summers of 2027-2030 against our data-center grid path, with late cases at the EIA-860M rates, ERCOT's large-load curtailment, PJM against its auctions, and a PJM plus MISO hold case on the gap model's own draws (WP88) |
| `gov/inputs/nerc_margins.json` | The link to NERC's assessment, the years and areas expected, the table heading and row labels, the summary-table page, the margin tolerance and rule, the data-center shares (SPP and NY/NE set here), NERC's MISO data-center figures and ERCOT large-load settings, the late-case and hold-case settings, and 24 quotes from NERC's text, each with its page |
| `gov/pjm_newer_lists.py` | PJM's newer supply lists (EIA-860M October 2024-2026 planned units, PJM's Expedited Interconnection Track workbook, PJM's queue statistics) against NERC's 2029-2030 PJM shortfall on our data-center path: cases as dated, at WP87's arrival rates, with retirements a year late, and an undated upper bound; totals only, no names (WP91) |
| `gov/inputs/pjm_newer_lists.json` | PJM's four approved EIT requests (request number, status, fuel, state, zone, MW and dates; no names), PJM's queue totals of 18 November 2026, the NERC quotes, the check values for EIA's list, the arrival-rate cohorts and the summer month |
| `gov/miso_spp_newer_lists.py` | MISO's and SPP's expedited projects and EIA's newer list (EIA-860M October 2025 and 2026 planned units new on the list, NERC's 2025 LTRA text checked against its pages) against NERC's 2029-2030 MISO and SPP shortfall on our data-center path: cases as dated, at WP87's arrival rates, firm only, with retirements a year late, and NERC's expedited figures as an upper bound; totals only, no names (WP92) |
| `gov/inputs/miso_spp_newer_lists.json` | The 17 NERC quotes with pages, NERC's expedited figures for the upper bound, the check values for EIA's list, the arrival-rate cohorts, the summer month and the years |
| `gov/doe_held_units.py` | Units held open by DOE's 202(c) emergency orders (EIA-860M October 2025 and 2026 operating and planned sheets, NERC's 2026 seasonal assessments and 2025 LTRA text, DOE's order pages, each checked) against NERC's 2029-2030 room on our data-center path in MISO, PJM and SPP: cases with the held units kept and with no retirements after summer 2026; totals only, no names (WP101) |
| `gov/inputs/doe_held_units.json` | The eight orders (state, market, EIA plant and generator codes, NERC Table 5 values, order dates; no names), the 7 NERC and 10 DOE quotes with pages, the cut-off date, the same-plant rule and the check values |
| `gov/eia_peek.py`, `gov/pjm_ll.py`, `gov/pjm_mid.py` | Helpers that print a quick look at a file |
| `gov/inputs/manual_facts.json` | Facts read by hand from PDFs and filings, each with its source and a label (F fact, F2 secondary, E estimate) |
| `gov/out/` | Outputs of the scripts above (data downloaded on 2026-12-09) |
| `demand/openrouter_bridge.py` | OpenRouter State of AI 2026: tokens to dollars, GPUs and MW; agentic token cost; price elasticity; spend-pause thresholds |
| `demand/inputs/openrouter_soai2026.json` | The report's figures as stated in its text (F, secondary) and our assumptions (E), each as a low/mid/high list |
| `demand/out/openrouter_bridge.json` | Output of the bridge script |
| `supply/census_imports/fetch_ft900.sh` | Downloads Census FT-900 monthly Excel releases and keeps exhibits 7, 8, 14, 16a and the NAICS exhibit 1 |
| `supply/census_imports/build_series.py` | Monthly series 2022-2026: imports and exports by end-use line, advanced-technology imports by country, NAICS imports and duty |
| `supply/census_imports/arrivals_to_gw.py` | Turns net imports of computers, parts, chips and telecom gear into GW of AI hardware arriving in the US (low/central/high) |
| `supply/census_imports/inputs/arrivals_assumptions.json` | Baseline, accelerator share and $ per GW assumptions (E), with their basis |
| `supply/census_imports/out/` | Monthly series (CSV, JSON) and the GW bridge (Census data through October 2026) |
| `supply/accelerators/fetch_epoch_chips.sh` | Downloads Epoch AI's chip-sales data (CC BY 4.0) |
| `supply/accelerators/epoch_units.py` | Units, chip GW, H100e and cost by product, vendor and year from Epoch; fills late 2026 from stated trends |
| `supply/accelerators/inputs/epoch_fill_assumptions.json` | Late-2026 fill and missing TDPs (E) |
| `supply/accelerators/build_2027.py` | 2027 plan by vendor and product (Monte Carlo), CoWoS wafers needed vs supply, HBM exabytes, Nvidia revenue check, 2028 capacity check |
| `supply/accelerators/inputs/plans_2027.json` | Vendor plans, product mix, chip power, HBM per unit, packages per wafer, with sources and labels |
| `supply/accelerators/out/` | epoch_rollup.json and plan_2027.json |
| `supply/hbm/build_hbm.py` | HBM by maker (Monte Carlo): 2026 anchors and bridge, 2027 supply vs need on a shipment basis, responses (pro rata, 8-high, Nvidia first), GW ceilings vs CoWoS, GB per kW, price and cost per GW, 2028 caps |
| `supply/hbm/inputs/hbm_inputs.json` | TrendForce and SemiAnalysis anchors, maker shares, wafers and bits per wafer, 8-high switch, prices, 2028 growth, each with its source and label |
| `supply/hbm/out/hbm_balance.json` | Output of the HBM script |
| `supply/substrates/inputs/substrate_facts.json` | ABF film, T-glass and substrate-maker facts with sources and dates (workstream 4) |
| `supply/substrates/run_sensitivity.py` | Workstream 4 sensitivity: 2027 chips under each substrate input change; output `supply/substrates/out/sensitivity.txt` |
| `supply/logic_wafers/build_logic.py` | Workstream 4b (Monte Carlo): TSMC N3 and N2 starts by month, AI share, lag to shipments, 2026 calibration, 2027 ceiling at the WS2 plan's mix, 2028 ceiling |
| `supply/logic_wafers/inputs/logic_inputs.json` | N3/N2 capacity anchors, AI shares, packages per wafer, system silicon per package, calibration, each with its source and label |
| `supply/logic_wafers/run_sensitivity.py` | Workstream 4b sensitivity: 2027 and 2028 logic ceilings under one input change at a time; output `supply/logic_wafers/out/sensitivity.txt` |
| `supply/money/build_money.py` | Workstream 4c (Monte Carlo): buyer capex x AI-IT share x platform mix / IT price per facility GW, calibrated to 2026 shipments; physical comparison, Nvidia guide check, funding split, tornado, waterfall, capex cases; (2026-12-18) the `vendor_lens` block: the outlooks of Nvidia, Broadcom and AMD against the money that buyers fund, own generator; (WS21) the `ws21_2029_2030` block: 2029-2030 money by buyer, the growth paths that gap model v4.10 reads, tornado, outside-view checks and the Big-5 funding gap |
| `supply/money/inputs/money_inputs.json` | Capex by buyer 2026-2028, AI-IT shares, platform mix, prices per GW (Nvidia revenue per GW, custom and AMD cost build-up), each with its source and label; (WS21) the `ws21_2029_2030` block: IG cash-flow and capex/OCF paths, growth ranges by buyer, factor loadings and correlations, share, mix and price steps, outside views, cases and sources |
| `supply/money/out/money_balance.json` | Output of the money script; `for_chip_model` goes into the 'money' block of `model/inputs/chip_inputs_v4.json`; (WS21) `ws21_2029_2030`, whose `gap_model_cases` feed model v4.10; (2026-12-18) `vendor_lens`, which the reconciliation and the report read and the gap model does not |
| `supply/optics/build_optics.py` | Workstream 5 (Monte Carlo): 800G-eq optical port-ends per facility GW by product (AEC and CPO netted, spares), need vs module supply, GW optics can serve, 2027 plan check, 200G EML and CW lasers, dollars, cases (ports at top, no substitution, supply at bottom, US ban on Chinese modules), module and switch-chip counts |
| `supply/optics/inputs/optics_inputs.json` | Ports per accelerator, product GW mix, AEC/CPO shares, module forecasts by source, AI share, Chinese AI demand, prices, laser supply, ban-case shares, each with its source and label |
| `supply/optics/out/optics_balance.json` | Output of the optics script |
| `supply/racks/build_racks.py` | Workstream 6 (Monte Carlo): racks by product and form (NVL72, Kyber, Helios, servers), ODM slots needed vs end-2026 capacity and ramp, GW rack builders can serve, liquid-cooled GW vs cooling-maker growth, CDU GW, parts per GW, NVL72 value vs TrendForce, rack-cooling and hall power/thermal dollars, ODM burn-in power, Vera Rubin slip case |
| `supply/racks/inputs/racks_inputs.json` | Packages per rack, rack-scale and liquid shares by product, ODM output and ramp, slots per rack, rack values, cooling BOM, quick disconnects, cooling-maker capacity, slip-case odds, each with its source and label |
| `supply/racks/out/racks_balance.json` | Output of the racks script |
| `supply/turbines/build_turbines.py` | Workstream 7 (Monte Carlo): US on-site nameplate for AI data centers from maker output x US data-center share with a delivery-to-power lag fitted to 2026 (supply lens), named projects and heavy-duty frames (project lens), the blend against the gap model's btm_np, the EIA-860M grid-gas check and US turbine arrivals. Workstream 20 (2026-12-13): 2029-2030 by maker (17 makers × US data-center share, booked and open slots, heavy-duty frames, 13 named campuses and a long tail), half orders lens and half project lens; the gas-burn check, the outside views and the on-site path for gap model v4.9 |
| `supply/turbines/inputs/turbines_inputs.json` | Maker output and US data-center shares (Bloom, INNIO, Caterpillar, Wartsila, Bergen, GE Vernova, ProEnergy, FTAI, Boom, Siemens Energy, Solar Turbines, Baker Hughes and others), frames and named projects by year, 2026 actual adds, trackers, turbine-market data and EIA-860M gas, each with its source and label; block `ws20_2029_2030` holds the 2029-2030 maker output, shares, booked shares, frames, named campuses and outside views (WS20) |
| `supply/turbines/out/turbines_balance.json` | Output of the turbines script; `gap_model_cases` feeds the onsite_ws7 and onsite_tracker_pace cases in `model/gap_model_v4.py`; `gap_model_cases.onsite_ws20` is the 2029-2030 on-site path since v4.9 (cases `onsite_ws20_supply_ceiling`, `onsite_ws20_low_fill` and `onsite_outside_views`), and the `ws20` block holds the lenses, the gas check and the outside views |
| `supply/transformers/extract_census.py` | Workstream 8: Census M3 (NAICS 3353 shipments, new and unfilled orders) and FT-900 exhibit 8 (imports of generators, transformers and parts; electric apparatus) to a small JSON |
| `supply/transformers/inputs/census_extract.json` | Output of the Census extract: annual sums, January-October growth, backlog in months, import totals |
| `supply/transformers/build_transformers.py` | Workstream 8 (Monte Carlo): data-center need for large power transformers, GSUs, HV breakers, MV unit substations, MV breakers and LV line-ups from the model's grid path, WS7 on-site nameplate and EIA-860M grid gas; US LPT supply with new plants and an EO 14421 cut; P(bind) after the 2026 fit; order-by dates; gap-model cases |
| `supply/transformers/inputs/transformers_inputs.json` | Drivers, bill of materials per GW, LPT supply anchors (DOE, Wood Mackenzie), EO 14421 settings, the max data-center share, lead times by class, prices, supplier signals and US plant additions, each with its source and label |
| `supply/transformers/out/transformers_balance.json` | Output of the transformers script; `gap_model_cases` feeds the hv_gear_binds case in `model/gap_model_v4.py` |
| `supply/labor/extract_state_customers.py` | Workstream 9: EIA-861M residential electricity customers by state (latest month) to counts and shares |
| `supply/labor/inputs/state_customers.json` | Output of the EIA-861M extract (September 2026): customers and shares by state, the proxy for each state's electricians |
| `supply/labor/build_labor.py` | Workstream 9 (Monte Carlo): electrician FTE for data-center campuses and on-site gas plants from the model's power-on path, against construction electricians (OEWS at electrical contractors plus self-employed); P(bind) after the 2026 fit; slips and recovery; Census-dollar check; cost per MW; named campuses by state; gap-model cases |
| `supply/labor/inputs/labor_inputs.json` | Drivers, hours per MW, site evidence (Abilene, Fairwater, Hyperion, CSIS, Apollo), the pool, the max share and flex, cost, the Census check and market signals, each with its source and label |
| `supply/labor/out/labor_balance.json` | Output of the labor script; `gap_model_cases` feeds the labor_binds case in `model/gap_model_v4.py` |
| `supply/labor/outside_check.py` | WP39: SemiAnalysis's labor model (2026-12-12) set against the labor balance, the gap model's power path and the rent model's labor link; no random draws |
| `supply/labor/inputs/outside_check_inputs.json` | Hand-kept: SemiAnalysis's labor figures (F2), the IT-to-facility factors and the share of the premium taken as rent, each with its basis |
| `supply/labor/out/labor_outside_check.json` | Output of the outside check (intensity, demand, supply, balance, rent, states, verdict and caveat); `labor_outside_check.md` holds its table |
| `supply/labor/mechanical_check.py` | WP40: mechanical crews (plumbers and pipefitters, HVAC mechanics, sheet metal workers) against electricians on the labor balance; seed 20261218, 50,000 draws; shares stored exactly (5 decimals) and each percent rounded once (WP102) |
| `supply/labor/inputs/mechanical_inputs.json` | Hand-kept: BLS counts and employer shares (F2), the need ratios, the relative capable share and the max share (S), Texas counts and field reports, each with its basis |
| `supply/labor/out/mechanical_check.json` | Output of the mechanical check (need, pool, cap and P(bind) by trade and year, overlap, break-even capable share, sensitivities, Texas, verdict and caveats); `mechanical_check.md` holds its tables |
| `supply/trackers/build_trackers.py` | Workstream 10: monthly trackers. Latest values from the repo outputs (WS1, WS7, WS8, WS9, EIA-861M, STEO, C30) or from the inputs; next release dates and the lines that would move the view; writes the release calendar and the doc table |
| `supply/trackers/inputs/trackers_inputs.json` | The 13 trackers: name, chart row, how often, source URL, release dates with labels (F, F2, E), the lines toward power or chips binding, and what each feeds |
| `supply/trackers/out/trackers.json` | Output of the tracker script: chart rows, the 33-release calendar (2026-12-11 to 2027-03-12) and the tracker values |
| `supply/trackers/out/trackers_table.md` | Output of the tracker script: the tracker table in the doc |
| `supply/grid/build_grid.py` | Workstream 11 (Monte Carlo): grid-connected data-center facility GW that starts to run each year, 2026-2028. 2026 = an equal mix of EIA-861M meters, PJM data-center peaks scaled by PJM's share, and a region sum; 2027-2028 = the region sum. Cross-checks (STEO, BNEF, Sightline, SemiAnalysis, Gerstner), the 2026 chips-vs-power check, and the grid path for gap model v4.3. Workstream 19 (2026-12-13): 2029-2030 by region (PJM July increments over peak per GW; ERCOT, MISO, SERC, SPP, WECC and NY/NE ranges), drawn after every WS11 draw; cases PJM at its 2026 load forecast, PJM at the CRA 1-in-10 limit, all regions at plan; the grid path for gap model v4.8 |
| `supply/grid/inputs/grid_inputs.json` | Meter adjustments, PJM data-center peaks (actuals, forecast vintages, 2026 utility parts, 2027-2029 increments, peak per GW, PJM share), region ranges (ERCOT, MISO, SERC, SPP, WECC, NY/NE) with their basis, and tracker anchors, each with its source and label; block `ws19_2029_2030` (WS19): PJM increments 2030-2031, region ranges for 2029-2030, cases and cross-checks (CRA, PJM auctions, MISO, ERCOT, NERC, AEP, Dominion) |
| `supply/grid/out/grid_balance.json` | Output of the grid script; `gap_model_cases.grid_ws11` is the grid path in `model/gap_model_v4.py` (v4.3); `gap_model_cases.grid_ws19` adds 2029-2030 from WS19 and is the grid path since v4.8; block `ws19` holds the regions, the PJM peaks, the cases and the cross-checks |
| `supply/grid/valley_link_check.py` | WP45 check (2026-12-18): Valley Link's new dates by item and a Dominion-zone hookup hold until the backbone arrives, cut from the grid line of the gap model's own draws for 2029-2030 in the 20 worlds of the reconciliation (the base must give the stored chances); changes no model output |
| `supply/grid/inputs/valley_link_inputs.json` | Hand-kept inputs of the Valley Link check (2026-12-18): PJM's 14 Valley Link items (cost before and after, new in-service dates), the Exelon and Board-package facts, the 2026 RTEP window, the Dominion-zone Large Load Adjustment filings (Dominion LSE, NOVEC, Rappahannock; ODEC left out), PJM's 2026 forecast growth, the three hold cases and GE Vernova's Shreveport expansion; 9 sources |
| `supply/grid/out/valley_link_check.json` | Output of the Valley Link check: the items by new date, the Dominion-zone share and, per case, the cut, grid, power on, idle power and chips-bind chances (base draws, inside view, reconciled) for 2029-2030; `valley_link_check.md` gives the same as tables |
| `supply/grid/room_2029_2030.py` | WP46 check (2026-12-18): cut ladders for 2029-2030 (2029 only, 2030 only, both) on the gap model's own draws in the 20 worlds of the reconciliation, the room where chips bind in half of the runs (base draws, inside view, reconciled), the PJM 2029/30 shortfall in years of data-center growth, three PJM hold cases and the capacity payments at the cap (the base must give the stored chances); changes no model output |
| `supply/grid/inputs/room_2029_2030_inputs.json` | Hand-kept inputs of the room check (2026-12-18): the ladder cuts and years, the shortfall cases, the hold cases and the rent rule; PJM's auction numbers come from `grid_inputs.json` and the rent numbers from `rent_inputs.json`; since WP47 also the named risks (`named_risks`: 14 risks and 2 pairs) and the cases the other way (`offsets`: 6) of the named-risk check |
| `supply/grid/out/room_2029_2030.json` | Output of the room check: the ladders (2028-2030 power on, grid, idle power and chips-bind chances per cut), the room by view, the shortfall table, the hold cases and the payments at the cap; `room_2029_2030.md` gives the same as tables |
| `supply/grid/risks_2029_2030.py` | WP47 check (2026-12-18): 16 named risks to the 2029-2030 call (14 single, 2 pairs) and six named cases the other way, each as a GW move a year (power short plus chips above the base, P50) cut from the grid line of the gap model's own draws in the 20 worlds of the reconciliation; chips-bind chances (base draws, inside view, reconciled) and, for stored gap cases, a check against the case's own run (the base must give the stored chances); changes no model output |
| `supply/grid/out/risks_2029_2030.json` | Output of the named-risk check: per case, the moves for 2028-2030, the chances by view, the change from the base in points and the years below half; `risks_2029_2030.md` gives the same as two tables |
| `supply/grid_2030/fetch_ws19.sh` | Workstream 19 fetch helper: reads a list of name and URL lines, plain HTTP GET, each file in its own new folder with a text copy (pdftotext or a tag strip) |
| `supply/us_share/fetch_epoch_imports.sh` | Downloads Epoch AI's AI chip imports by country (CC BY 4.0) with a plain HTTP GET |
| `supply/us_share/extract_epoch_imports.py` | Workstream 12: Epoch chip imports to the US share of chip power and compute by quarter and half-year, world less China's own chips (from `supply/accelerators/out/epoch_rollup.json`) |
| `supply/us_share/inputs/epoch_imports_extract.json` | Output of the extract: shares by quarter and period, and the top destinations in 2026 H1 |
| `supply/us_share/build_us_share.py` | Workstream 12 (Monte Carlo): US share of global AI chips, 2026-2030. 2026 anchored to Epoch's customs data; 2027-2028 from the WS4c buyer mix with each buyer's moves abroad and an ex-US acceleration; 2029-2030 extended by trend (kept as `us_share_ws12`); cases china_reopens and ex_us_surge. Workstream 22 block (seed 20261220): 2029-2030 by buyer (WS21 GW by buyer x US share, moves abroad, a net term with five drivers) and by region (JLL supply growth), base = mean of the two lenses; a 12-region ledger of AI power added outside the US; cases ex-US surge, policy tight, China reopens and the ledger lens; a tornado on the 2030 share |
| `supply/us_share/inputs/us_share_inputs.json` | Anchor adjustments (H2 shift, Taiwan, undeclared), each buyer's 2026 US share and moves abroad, the ex-US acceleration, later years and cases, each with its source and label; (WS22) the `ws22_2029_2030` block: each buyer's 2029-2030 moves abroad, the five drivers of the net term, JLL's regional growth, the 12-region ledger and the cases |
| `supply/us_share/out/us_share_balance.json` | Output of the US-share script; `gap_model_cases.us_share_ws22` is the US share in `model/gap_model_v4.py` (v4.11: WS12 for 2026-2028, WS22 for 2029-2030); `gap_model_cases.us_share_ws12` is the v4.4-v4.10 path; the `ws22_2029_2030` block holds the lenses, the ledger, the cases, the tornado and the outside views |
| `supply/us_share/bis_check.py` | WP41: the BIS remote-access rule of 19 November 2026 on 2027-2028; loads the head of `model/gap_model_v4.py` (no writes), asserts its base equals `model/results/gap_results_v4.json`, and re-runs the model's draws with the 2027-2028 US share shifted up (central +1.2, half region +2.4, whole region +4.8 points) |
| `supply/us_share/inputs/bis_check_inputs.json` | Hand-kept inputs of the BIS check: the region's share of H1 2026 chip power (Epoch), the non-US-parent and redirect shares (E), the cases, the rule facts and the sources |
| `supply/us_share/out/bis_check.json` | Output of the BIS check (base reproduced, US share, US chips, gap, P(chips bind) and idle power by case and year, with deltas; ex_us_surge for scale; verdict and caveats); `bis_check.md` holds its table |
| `supply/rent/build_rent.py` | Workstream 23 (Monte Carlo, 100,000 draws): economic rent by link. Rent now from reported margins against a normal margin (15 links, 35 parts by company; memory in three links), the 2027-2030 path by a stated rule on the ledger states (the memory links take 2027-2028 from the memory balance, WS24, and 2029-2030 from WS25), the price valve (what a price cut buys when money binds), five cases on common random numbers, and a rent note per ledger link. Reads the gap results, the money model, the credit and US-share outputs, the bottleneck ledger and the memory balance; does not feed the gap model; (2026-12-18) `worlds`: rent in the four worlds of the reconciliation, with a link-by-link range; (2026-12-18, WP36) the memo row `standby_gensets` (the generator-set makers, outside the pool; reads the WP32 standby balance); (2026-12-19, WP72) a part measured on the latest quarter's run rate is restated to the 2026 average before the volume index goes on, so the 2026 ramp is not counted twice; (2026-12-19, WP74) a link with `lead_years` follows the power build ahead of time (function `drv_at`); (2026-12-19, WP76) it also writes `rent_balance_raw.json`, the same results with every rounded value at six decimals, for the doc scripts only |
| `supply/rent/inputs/rent_inputs.json` | Per link: who, the parts (revenue, margin now, normal margin, or price, yield or direct ranges, each with its source and label), the AI share, the state by year, contract cover and lock, order-book and lease terms; the rule factors; the valve inputs; the cases; the memo rows outside the pool (cloud owners, a neocloud and, from WP36, the generator-set makers; from WP43, three PJM backup-rule cases in their forward rent); from WP72, for seven parts, `run_rate_over_2026` (the run rate over the 2026 average) with its range and basis; from WP73, the custom-chip margin now at 58-62% (P50 60%), from Broadcom's 61% chip-segment margin; from WP74, `lead_years` 0.5 (range 0.25-1.0) on the cooling-gear and contractor links |
| `supply/rent/out/rent_balance.json` | Output of the rent script: `pool` (total, inside the AI bill, by side, by group, shares), `rent_links` (15 links: rent now, measured part, rent now on the 2026 average (WP72), path to 2030, volume, rent-per-unit and locked-share indices), `links` (the rent note that the catalog joins to the ledger), `cases`, `worlds` (from 2026-12-18), `valve`, `memo` (clouds and neoclouds) and `checks` |
| `supply/rent/out/rent_balance_raw.json` | (WP76) The same structure as `rent_balance.json`, with every rounded value at six decimals (the means over the four worlds by weight are taken over the raw world values). Only the scripts that write the doc and the report read it (`docgen/gen_rent_tab.py`, `docgen/gen_rent_chart.py`, `docgen/gen_summary_report.py`), so each shown number is rounded once, half-up, from the model's own value; the scripts that compute (the market checks, the chain, the audit, the catalog) read `rent_balance.json` |
| `supply/dram/build_dram.py` | Workstreams 24 and 25 (Monte Carlo, 100,000 draws): the memory balance 2026-2028 and, from 2026-12-18, 2029-2030 fab by fab (section 8, own random stream; block `ws25_2029_2030`). Standard DRAM wafers by maker less the wafers that HBM takes, bits made against bits wanted by use, sufficiency and state by year, contract-price paths by quarter (three DRAM paths, one NAND path), the HBM contract against need, memory inside one facility GW of AI, the general-server memory bill of the five US hyperscalers, and the hand-over blocks for the rent model, the ledger and the money case. Reads the HBM balance, the money inputs and output and the gap results; does not change the base of the gap model |
| `supply/dram/inputs/dram_inputs.json` | Wafer capacity by maker and year with the basis of each fab, the HBM wafer path, bits per wafer, demand shares and growth by use, NAND, the price paths, AI memory content per GW, general-server memory, shipments for the rent model, long-term agreements and outside views; 17 sources |
| `supply/dram/inputs/dram_2030_inputs.json` | WS25 (hand-kept, 2026-12-18): fab adds by maker for 2029-2030 with dates and the basis of each, deferral, HBM gigabytes per kW, HBM plan and take-up, bits per wafer, standard DRAM demand by segment, elasticity and maker discipline, NAND, the makers' and bear cases, outside views and past downturns; 31 web sources and two model files |
| `supply/dram/street_check.py`, `supply/dram/inputs/memory_street.json` | WP24 and WS25: Micron EPS by fiscal quarter and year to fiscal 2030, SK hynix and Samsung memory operating profit, what Micron's share price implies, value per share with and without rent after fiscal 2030; against the Street (26 sources, hand-kept); (WP77) the buyer's return a year at the price, by case and by world, and k at 10%; (WP78) the value per share at 10% by case and by world (entry levels); (WP79) the same by case at 8-12% (`levels_by_hurdle`). Output `supply/dram/out/street_check.json` and `.md` |
| `supply/power_street/turbine_check.py` | WP68 check (2026-12-19; no random draws): what the share prices of GE Vernova and Siemens Energy pay for, against the rent model's turbine path. Our margin path in a covered segment (normal + (now - normal) x the rent model's excess-margin multiplier), earnings 2026-2030 by case (our P10, P50 and P90 paths; turbine and grid-gear paths; the rent model's 'power orders stop in 2028' case; the company's margins), the share of the 2030 rent that the price keeps after the order book (k), value per share at k = 0 and 1, the implied steady margin, the long-run growth the price needs, a grid of 486 points, multiples and signals; and (WP69) a backlog reading for GE Vernova's January 2027 call: the 2026 change in the margin in Power's equipment backlog at 5, 11, 15 and 20 points, and the change our path needs; and (WP77) the buyer's return a year at today's price for each case at k = 0 and 1, and k at a 10% rate beside the central 9%; and (WP78) the value per share at 10% for each case at k = 0 and 1 (entry levels); and (WP79) the same on our P50 path at 8-12% (`levels_by_hurdle`). Output `supply/power_street/out/turbine_check.json` and `.md`; feeds no model |
| `supply/power_street/inputs/turbine_street.json` | WP68 inputs (hand-kept): prices, shares, cash and cash conversion of GE Vernova and Siemens Energy; reported segment numbers, guides and targets; the 2026-2030 revenue and margin paths with their basis; the company statements of 3 December 2026 and of the 3Q 2026 call of 28 October 2026 (GE Vernova); the backlog-reading settings (WP69); Street estimates; signals (8); 25 sources, each with its label |
| `supply/power_street/out/turbine_check.json` | Output of the WP68 check: margin and earnings paths by case, k by case, sensitivities and grid, values per share, multiples, signals and checks; the WP69 backlog reading (`backlog_reading`, `display.backlog_reading`); (WP79) `levels_by_hurdle` (the levels at 8-12%) |
| `supply/power_street/out/turbine_check.md` | Summary tables of the WP68 check and the WP69 backlog reading |
| `supply/power_street/ipp_check.py` | WP70 check (2026-12-19; no random draws): what the share prices of Constellation, Vistra, Talen and NRG pay for, against the rent model's PJM capacity path. Capacity rent by delivery year under the collar (to 31 May 2030) and k x the rent at the cap after it; the companies' free-cash-flow guides with and without the rent; the return at today's price on six paths (k = 0, the rent model's 2030 P10 / P50 / P90 held, the cap held, PJM's uncapped 2028/29 price held); the k that the price pays for at a 10% cost of equity; the value at stake after the collar; a grid; a normal-price test; a reading rule for the 2029/30 result; a private-market cross-check (2026 plant sales per kW); (WP78) the value per share at the 10% hurdle on each path and on each clearing price of the reading rule (entry levels); (WP79) the value per share at 8-12% at k = 0 and on our P50 held (`levels_by_hurdle`), and the list of failed checks taken after every check. Output `supply/power_street/out/ipp_check.json` and `.md`; feeds no model |
| `supply/power_street/inputs/ipp_street.json` | WP70 inputs (hand-kept): valuation settings, PJM facts (auction results, the uncapped simulation, the backstop trigger, the collar), the four companies (prices, shares, cash-flow guides, cleared MW, contracts, Talen's sold capacity cash), three 2026 plant sales, 6 signals and 30 sources, each with its label |
| `supply/power_street/out/ipp_check.json` | Output of the WP70 check: paths, returns, k, grid, normal-price test, reading rule, private cross-check, signals, checks and a `display` block; (WP78) `levels_at_hurdle` and the levels in the reading rule; (WP79) `levels_by_hurdle` |
| `supply/power_street/out/ipp_check.md` | Summary tables of the WP70 check |
| `supply/power_street/nvda_check.py` | WP71 check (2026-12-19; no random draws): what Nvidia's share price pays for, against our money path and the rent model's merchant-GPU rent. Data-center revenue on eight paths (our money path at P10 / P50 / P90 of funded revenue, the four worlds, Nvidia's 2027 outlook held flat; since WP72 the rent model's own path equals the money path, and a check holds it there); operating margin = normal + the rent model's excess margin; owner cash flow to 2030, then a perpetuity with k x the 2030 excess margin; the return at today's price for k = 0 and 1; the k that the price pays for at a 10% cost of equity; the parts of the price; P/E against the Street's FY2028 EPS; a grid; a reading rule for the Q1 FY2028 guide; (WP78) the value per share at the 10% hurdle on each path at k = 0 and 1, the world-weighted level and the worst world (entry levels); (WP79) the value per share on the money path at 8-12% (`levels_by_hurdle`). Output `supply/power_street/out/nvda_check.json` and `.md`; feeds no model |
| `supply/power_street/inputs/nvda_street.json` | WP71 inputs (hand-kept): valuation settings, company facts (price, shares, cash, debt, Q3 FY2027 results, the Q4 guide, the FY2028 outlook, supply commitments, Edge Computing), the Street's FY2028 EPS, the China halt, the reading-rule settings, 7 signals and 19 sources, each with its label |
| `supply/power_street/out/nvda_check.json` | Output of the WP71 check: paths, returns, k, parts of the price, EPS and P/E, grid, sensitivities, reading rule, signals, checks and a `display` block |
| `supply/power_street/out/nvda_check.md` | Summary tables of the WP71 check |
| `supply/power_street/avgo_check.py` | WP73 check (2026-12-19; no random draws): what Broadcom's share price pays for, against our money path and the rent model's custom-chip rent. AI revenue on nine paths (our money path at P10 / P50 / P90 of the served buyers' custom-chip spend x the XPU share, plus networking; the rent model's link path; the four worlds; Broadcom's outlook for 2027-2028, then all buyers' custom spend); AI operating margin = normal + the rent model's excess margin; other chips at the margin that gives the reported 61% segment margin and software at 83%; owner cash flow to 2030, a five-year fade of AI growth to g, then a perpetuity with k x the 2030 excess margin; the return at today's price for k = 0 and 1; the k that the price pays for at a 10% cost of equity; the parts of the price; EPS and P/E against the Street's FY2027 EPS; a grid; reading rules for the Q2 FY2027 AI guide and the next fiscal 2028 AI view; a check that the rent model's AI margin fits the segment margin; (WP78) the value per share at the 10% hurdle on each path at k = 0 and 1, the world-weighted level and the worst world (entry levels); (WP79) the value per share on the money path at 8-12% (`levels_by_hurdle`). Output `supply/power_street/out/avgo_check.json` and `.md`; feeds no model |
| `supply/power_street/inputs/avgo_street.json` | WP73 inputs (hand-kept): valuation settings, company facts (price, shares, cash, debt, Q4 FY2026 results by segment, the Q1 FY2027 guide, the fiscal 2027 AI outlook and the fiscal 2028 view, capital return), the Street's FY2027 EPS and targets, the Anthropic vehicle and its residual-value support, the reading-rule settings, 7 signals and 25 sources, each with its label |
| `supply/power_street/out/avgo_check.json` | Output of the WP73 check: paths, returns, k, parts of the price, EPS and P/E, grid, sensitivities, reading rules, the vehicle, signals, checks and a `display` block |
| `supply/power_street/out/avgo_check.md` | Summary tables of the WP73 check |
| `supply/power_street/vrt_check.py` | WP75 check (2026-12-19; no random draws): what Vertiv's share price pays for, against the rent model's cooling-gear link (with the half-year lead of WP74) and Vertiv's long-range frame. Sales on ten paths (the link path at AI share 45% / 60% / 75%; the same-year path; the two power cases of the worlds; the link path on the global chip build; the link path's sales at Vertiv's margin frame; the frame as an end point and as a rate); margin = normal + the rent model's excess margin times the link's multiplier, or the frame's margin; owner cash flow to 2030, a five-year fade to g, then a perpetuity with k x the 2030 excess margin; the return at today's price for k = 0 and 1; the k that the price pays for at a 10% cost of equity; the parts of the price; a bridge from the link path to the price; the growth the price needs; EPS and P/E; a grid; a reading rule for the 2027 sales guide; (WP78) the value per share at the 10% hurdle on each path at k = 0 and 1, the level weighted over the two power cases and the lower one (entry levels); (WP79) the value per share on the lead path at 8-12% (`levels_by_hurdle`). Output `supply/power_street/out/vrt_check.json` and `.md`; feeds no model |
| `supply/power_street/inputs/vrt_street.json` | WP75 inputs (hand-kept): valuation settings, company facts (price, shares, cash, debt, the Q3 2026 results, the FY2026 and Q4 2026 guides, the 2027 outlook in words, the long-range frame, 2025 sales), the frame's reading, the Street's average target, the reading-rule basis, 7 signals and 10 sources, each with its label |
| `supply/power_street/out/vrt_check.json` | Output of the WP75 check: paths, returns, k, parts of the price, the bridge, the growth needed, EPS and P/E, grid, sensitivities, reading rule, signals, checks and a `display` block |
| `supply/power_street/out/vrt_check.md` | Summary tables of the WP75 check |
| `supply/power_street/book_check.py` | WP77 check (2026-12-19; no random draws): one view across the ten checked names. Reads the outputs of the six market checks and the rent model's world weights; for each name the buyer's return a year at today's price on our P50 map with no rent after our path (k = 0) and with the last path-year rent kept, in each world and weighted, the k that 10% needs, the group against one 10% hurdle, the price age, the next dated test and the stance; pairs that hold in every world, with the companies' own views and the cross case; the mean of the chip side and the power side by world; (WP78) the entry levels for each name (the buy level at k = 0 on our P50, the world-weighted and the worst world's level; the walk-away level with the rent kept), the move from the price to each, and the group by level; (WP79) the hurdle band: the group and both levels at 8, 9, 10, 11 and 12%, the move from the price to each level, and the names that hold their group across 8-12% and 9-11%. Output `supply/power_street/out/book_check.json` and `.md`; feeds no model |
| `supply/power_street/inputs/book_inputs.json` | WP77 inputs (hand-kept): the 10% hurdle and its basis, the stale-price limit (7 days), the ten names with their layer, side, check, rent link, next dated test, stance and doc section, and the dates of the three prices that their checks do not carry; (WP79) the hurdle band (8-12%), its inner band (9-11%) and its basis |
| `supply/power_street/out/book_check.json` | Output of the WP77 check: returns by name, case and world, groups, pairs, side means by world, stale prices, checks and a `display` block; (WP78) levels (`lv`), the group by level and the moves (`move_pct`); (WP79) `hurdle_band` (hurdles, counts, holds, moves) and the band fields of each display row (`band_*`) |
| `supply/power_street/out/book_check.md` | Summary tables of the WP77 check and (WP78) the entry levels; (WP79) the hurdle band |
| `supply/power_street/guide_book.py` | WP99 check (2026-12-19; no random draws): what the January 2027 capex guides do to the book. Reads WP98's grid (recon/out/capex_guide_reading.json), the chip inputs, the gap model's recon grid, the rent output and the book check, and runs the Nvidia and Broadcom checks without their output step; for each guide sum the world weights, the money path inside each world, each moving name's world-weighted return and return on our map, group and buy level, the crossings of 8-12% and the chance of each side under our weights. WP100 (2026-12-19): also reads the memory model's chip response by case and runs the memory check's solves without its output step, so Micron's memory case moves inside each world (three modes) |
| `supply/power_street/out/guide_book.json` | Output of the WP99 check (4 decimals): the grid, ten named points, a variant with no change after 2028, the crossings, the predictive checks and a `display` block (each shown value rounded once; `display.grid` holds the doc chart's rows); WP100: `micron_inside_worlds` (Micron by mode: rule, elasticities used, grid, crossings, largest moves) and `display.micron_modes` |
| `supply/power_street/out/guide_book.md` | Summary tables of the WP99 check, with the WP100 Micron table by mode |
| `supply/dram/signals_check.py`, `supply/dram/inputs/memory_signals.json` | WP48 check (2026-12-18): the memory signals of 17-18 December against our path: DRAM bit growth against Micron's low-20% view, the 2028 standard DRAM surplus and the price that clears it at the makers' pace, calendar 2028 revenue and operating profit against the base, server module spot against our contract price, contract cover (7 sources, hand-kept); WP49 (2026-12-18) adds NAND: Micron's NAND bit-growth view against our NAND balance, the 2028 NAND price at the WS24 rule and calendar 2028 NAND revenue against the base (8 sources); WP50 adds Micron's fab dates and capex mix and the November NAND contract fall (10 sources); WP51 adds the NAND makers' capex discipline against our 2028 NAND bit supply growth (11 sources); WP52 adds 3Q26 smartphone production against our 2027 mobile DRAM bit demand (12 sources); changes no model output. Output `supply/dram/out/signals_check.json` and `.md` |
| `supply/credit/market_check.py`, `supply/credit/inputs/market_prices.json` | WP22: yields, spreads and CDS of named AI credits against our risk map (34 sources, hand-kept). Output `supply/credit/out/market_check.json` and `.md` |
| `supply/credit/gpu_rent_check.py`, `supply/credit/inputs/gpu_rent_inputs.json` | WP58: GPU rents against a rented GB300's break-even by funding rate and life (200,000 draws), the buyer's room over our cluster price, and five neocloud money cases on the chip inputs and the gap model (three for capex cuts and the P10 rent path, WP58; two for deliveries a quarter late, WP90; common random numbers; the script asserts the saved base). Inputs hand-kept (7 observations, funding rates, running costs). Output `supply/credit/out/gpu_rent_check.json` and `.md`; feeds no model |
| `supply/money/backlog_check.py`, `supply/money/inputs/backlog_inputs.json` | WP59: the five cloud sellers' contracted backlog (RPO) against the capacity our money builds for them under contract: AI backlog, GW sold on full contracts, bookings pace against the 2028 contracted build, and four money cases on the chip inputs and the gap model (200,000 draws; common random numbers; the script asserts the saved base). Inputs hand-kept (5 sellers, 6 observations). Output `supply/money/out/backlog_check.json` and `.md` (from WP106 the AI parts are stored with 4 decimals, and the verdict and table show whole $B with one decimal on an edge); feeds no model |
| `supply/money/lab_payer_check.py`, `supply/money/inputs/lab_payer_inputs.json` | WP60: OpenAI's and Anthropic's 2026-2028 compute bills on our money view (purchases by host from the WS18 shares, live GW, rents from the WP59 contract values, their own chips at cash price or break-even rent) against what their own plans can pay (revenue plus cash burn x the compute share): coverage scaled to 2026, the money cut, the revenue and burn each lab needs, and six money cases on the chip inputs and the gap model (200,000 draws; common random numbers; the script asserts the saved base). Inputs hand-kept (2 labs, 9 observations). Output `supply/money/out/lab_payer_check.json` and `.md`; feeds no model |
| `supply/money/funding_check.py`, `supply/money/inputs/funding_inputs.json` | WP61: the five big cloud buyers' (Alphabet, Amazon, Microsoft, Meta, Oracle) 2026-2028 capex on our money view against their operating cash flow, payouts, cash and debt room: the outside money needed, the money they cannot raise with debt at rating limits (ability) or with bond and stock markets shut (closed), Oracle at its guided pace, free cash flow held at zero (the choice cases), eight money cases on the chip inputs and the gap model (200,000 draws; common random numbers; the script asserts the saved base) and the 2027 cases in the reconciled view. Inputs hand-kept (5 companies, 10 observations). Output `supply/money/out/funding_check.json` and `.md`; feeds no model |
| `supply/money/money_ladder.py`, `supply/money/inputs/money_ladder_inputs.json` | WP62: the money tests of WP58-WP61 alone and together, beside the stored power shocks: 9 money units (median cases, one upside) and 3 combinations made buyer by buyer (medians; the larger cut where two tests cut the same buyer, plus the labs' unpaid bill where a cash-flow rule binds), each run through the chip inputs and the gap model under the five power paths of the reconciliation (common random numbers; the script asserts the saved base and the stored worlds); the money room that flips each year (bisection); and the power ladder as stored. Inputs hand-kept. Output `supply/money/out/money_ladder.json` and `.md`; feeds no model |
| `supply/optics/fiber_check.py`, `supply/optics/inputs/fiber_inputs.json` | WP63 check (Monte Carlo, 200,000 draws): optical fiber for AI data centers, 2026-2028. Fiber per facility GW inside the halls from the WS5 port-ends (fibers per 800G-eq link, link lengths, structured-cabling factor, optical scale-up) plus fiber between sites; need for US, other non-Chinese and Chinese AI chips and non-AI data centers (with a lead into the next year) against world and non-Chinese fiber output; the 2026 anchor (2026 served; other users give up share points each year); a TrendForce-intensity case; the chance fiber caps US chips and the GW that wait; lead-time slips between years; cost per GW against the IT price; Corning's Enterprise sales as a cross-check; a linear read of WP62's 2027 room; and a `for_rent` block for the rent memo. Inputs hand-kept. Output `supply/optics/out/fiber_check.json` and `.md`; feeds the rent memo `fiber_makers`, not the gap model |
| `supply/optics/fiber_gap_run.py` | WP64 check (200,000 draws; fiber seed 20261219): WP63's US fiber test inside the gap model's own draws, in the 20 worlds of the reconciliation (5 power paths x 4 chip paths), 2027-2029. Runs the gap model head and asserts the base, the 100 stored cells and the blends; repeats the fiber check's draws (fed the chain's chips, it gives the fiber check's results exactly); two fiber-per-GW cases (bottom-up; TrendForce's shares) and two placements of the shortfall (own installs; fiber bought ahead first); chips that wait carried into the next year with the fiber they lack; sensitivities (no carry, the anchor per world, a sweep of 2027-2028 fiber per GW); named checks (Microsoft's Fairwater Wisconsin, Corning's fibers per GPU) from `calibration_wp64` in `supply/optics/inputs/fiber_inputs.json`. Output `supply/optics/out/fiber_gap_run.json` and `.md`; feeds the summary report and the screen text, not the gap model |
| `supply/dram/out/dram_balance.json` | Output of the memory script: `wafers`, `bits`, `demand`, `sufficiency`, `prices`, `ai_content_per_facility_gw_b`, `general_servers_five_hyperscalers`, `for_money_case`, `for_rent_model`, `for_ledger`, `lta`, `context`; `ws25_2029_2030` (wafers by maker, HBM, standard DRAM, NAND, joint rent, checks, sensitivities, cases, outside views, history; WP100: `chip_response_by_case`, the response of four memory series to the global chip count by case, read by `supply/power_street/guide_book.py`) |
| `supply/ai_share/build_ai_share.py` | Workstream 13 (Monte Carlo): AI share of new US data-center power from non-AI energy growth (LBNL, IEA) and agentic CPU fleets (IDC, SemiAnalysis); the JLL tenant-mix lens; the centered install-lag credit; reused power (named bitcoin-mine conversions, GPU retirements, re-let halls, enterprise rooms); the Epoch floor; gap-model cases |
| `supply/ai_share/inputs/ai_share_inputs.json` | LBNL anchors (Figure 9 read by pixel), non-AI growth, k, JLL weights, lag parts, named reuse projects and pools, the v4.4 inputs, each with its source and label |
| `supply/ai_share/out/ai_share_balance.json` | Output of the AI-share script; `gap_model_cases.ws13` is the AI share, lag and reuse in `model/gap_model_v4.py` (v4.5) |
| `supply/facility_power/build_facility_power.py` | Workstream 15 (Monte Carlo): facility W per W of chip TDP by product (in-rack kW per package × IT outside the rack × design peak PUE by owner), weighted by each year's chip-GW mix (US mix tilted by each family's US share); the bridge from the 1.9 basis, family pulls, Epoch's bases, site checks (Abilene, Colossus 2, Anthropic on TPUs, Fairwater), provisioning evidence and gap-model cases |
| `supply/facility_power/inputs/facility_power_inputs.json` | Rack power and packages by product, TDP bases, outside-rack IT, peak PUE by owner (from Epoch AI's sites), owner mix by family, provisioning evidence and site facts, each with its source and label |
| `supply/facility_power/out/facility_power_balance.json` | Output of the facility-power script; `gap_model_cases.fac_ws15` is the facility factor in `model/gap_model_v4.py` (v4.6) |
| `supply/bridge_to_grid/build_bridge.py` | Workstream 16 (Monte Carlo): on-site nameplate per GW of facility peak load (overbuild ob) by technology (spare units, hot-day and altitude derates, part-load margin, auxiliaries) and by year over the WS7 delivery mix; the bridge-to-grid double count (bridge share, switch lag, share of equipment that stays); named bridges, rules and gap-model cases; since WS20 its 2029-2030 mix and frames share come from the `ws20` block of the turbines output |
| `supply/bridge_to_grid/inputs/bridge_inputs.json` | Derate and spare ranges by technology, bridge shares and switch lags, named bridge and on-site sites, and the rules (EPA NSPS KKKKa, PJM CIFP large-load additions, ERCOT Batch Zero), each with its source and label |
| `supply/bridge_to_grid/out/bridge_balance.json` | Output of the bridge-to-grid script; `gap_model_cases.ws16` feeds `model/gap_model_v4.py` (v4.7) |
| `supply/bridge_to_grid/check_hybrid_ercot.py` | WP26 (Monte Carlo, 200,000 draws, seed 20261218): the second on-site double count, on-site plant beside a grid hookup that already covers the load, sized from ERCOT's survey of 429 sites (10 Dec 2026) at our ERCOT grid adds (WS11 for 2026-2028, WS19 for 2029-2030) and the WS16 overbuild; the flow and stock by year, the sum to 2030, twice it for the US (upper side), ERCOT's rate on every US grid GW (extreme bound), the cover by WS16's `bridge_fast` case, and three gap-model cases |
| `supply/bridge_to_grid/inputs/hybrid_check_inputs.json` | Inputs of the WP26 check (hand-kept): the survey's figures [F] (gross peak and requested grid load, on-site nameplate by role, fuel and status, sites that plan primary or parallel running, the timing of on-site plant against energization), its source, and the assumed ranges [E] (batteries in primary, solar and wind share, gas share of the peak served on site, share running by the end of the hookup year and a year later, share counted in our on-site line, US multiplier) |
| `supply/bridge_to_grid/out/hybrid_check_ercot.json` | Output of the WP26 check; `gap_model_cases` feeds the cases `hybrid_ercot`, `hybrid_us_x2` and `hybrid_us_flat` of `model/gap_model_v4.py` (base unchanged) |
| `supply/credit/build_credit.py` | Workstream 17 (Monte Carlo): who carries idle chips (2026-2027) and idle power (2028-2030); the gap-model chain with a money factor, carry by holder, fixed charges by tenant, five allocation cases, cancellations, the obligor map and market prices; (2026-12-18) order deferral from 2028 and `views`: the same steps on the reconciled weights, the outside view, equal weights and the four worlds of `recon/`; (row 37) `views.base_rates`: the same steps on the base-rate cases of `sites/arrival_rates.py` |
| `supply/credit/inputs/credit_inputs.json` | Holder and tenant shares, costs of funds, rent, owner, utility-minimum and on-site charges, cancellation shares and costs, exposures, market prices and the obligor map, each with its source and label |
| `supply/credit/out/credit_balance.json` | Output of the credit script (with `views` by weight set and world from 2026-12-18); it does not feed the gap model |
| `supply/credit/debt_by_site.py` | WORKPLAN row 38 (2026-12-18): named AI debt by site and power evidence; maps 22 instruments ($165B, 2025-2026) to the site ledger's grades by year and applies the row 37 base rates and the row 39 back-test rates; it does not feed the gap model |
| `supply/credit/inputs/debt_by_site.json` | Hand-kept (edit the text, do not re-dump): 18 sites (ledger rows, overrides), 22 instruments (size, holder, coupon or SOFR spread, site), cross-checks and 32 sources |
| `supply/credit/out/debt_by_site.json` | Output of the debt-by-site script: buckets by year and grade, late debt at low / mid / high rates and at the back-test rates (with a year of interest), holders, regions, top exposures and checks |
| `supply/chains/build_chains.py` | Workstream 18 (Monte Carlo): lab chains site by site; 20 campuses with dated phases and slips, chips per chain from WS4c money x WS12 US weight x funder shares, the fill order (host, second fillers, bring-your-own-chips, re-letting), where idle power lands, eleven cases and the site-ledger split for WS17; (2026-12-18) `views`: the same decomposition on other weight sets and the four worlds |
| `supply/chains/inputs/chains_inputs.json` | Campuses (phases, slips, cancel and option odds, chain shares, hosts, carriers), funder shares, fill and re-let rates, the slip copula and sensitivities, each with its source and label |
| `supply/chains/out/chains_balance.json` | Output of the lab-chain script; `for_credit_model.site_ledger_shares_2028` feeds the WS17 `site_ledger` case (copied into the credit inputs); it does not feed the gap model |
| `supply/binding_map/build_binding_map.py` | Workstream 0: binding map. Each link's ceiling over the flow it must carry, 2026-2028, from the chip model, the gap model and the WS1-WS9 outputs; who binds per year (from `who_binds`); energized, idle chips and idle power with carry-over. No new draws; in the table a share exactly on a rounding edge shows one more decimal (WP104) |
| `supply/binding_map/out/binding_map.json` | Output of the binding-map script: the chain (links, owners, ceilings, ratios, binding shares), results by year and the who-binds shares (base, 70/30, government pace) |
| `supply/binding_map/out/binding_map_table.md` | Output of the binding-map script: the link table by year |
| `tools/` | Fetch helpers: plain HTTP GET, no browser spoofing |

## How to run

```
# The lines run in dependency order (WP102): each script comes after the scripts whose outputs it reads, except inside
# the three loops marked below, where scripts read each other's outputs. rebuild/rebuild_check.py (see below the block)
# runs every python line, records what each one reads and writes, and re-runs the lines whose inputs changed until a
# pass changes nothing. The whole block takes about 50 minutes; times below are from the 2026-12-20 run.

# Part 1. Downloads, extracts and the model's inputs (none of these lines reads a gap-model output)
pip install numpy pandas openpyxl
python3 model/gap_model_v3.py
# OpenRouter demand bridge; the chip chain (Part 4) reads its output
python3 -I demand/openrouter_bridge.py demand/inputs/openrouter_soai2026.json demand/out/openrouter_bridge.json
bash sites/fetch_epoch.sh data/epoch
python3 -I sites/epoch_sites.py data/epoch sites/out/epoch_us_sites.tsv
python3 -I sites/site_rollup.py sites/out/epoch_us_sites.tsv data/epoch
python3 -I sites/site_detail.py sites/out/epoch_us_sites.tsv data/epoch sites/site_rollup.py sites/out/site_detail.json

bash gov/fetch_gov.sh data/gov
python3 -I gov/eia_region.py data/gov/eia860m/oct2026.xlsx gov/out/eia_region.json
python3 -I gov/eia_dc.py data/gov/eia860m/oct2026.xlsx gov/out/eia_dc_candidates.tsv
python3 -I gov/eia861m_states.py data/gov/eia861m/sales_revenue.xlsx gov/out/eia861m_states.json
python3 -I gov/steo_sales.py data/gov/steo/STEO_m.xlsx gov/out/steo_sales.json
python3 -I gov/census_dc.py data/gov/census/privsatime.xlsx gov/out/census_dc.json
python3 -I gov/pjm_b9b.py data/gov/pjm_zone/total-load-adjustments-breakdown.xlsx gov/out/pjm_b9b.json
python3 -I gov/gov_ledger.py sites/out/epoch_us_sites.tsv sites/site_rollup.py gov/out/eia_region.json gov/out/eia861m_states.json gov/out/pjm_b9b.json gov/out/gov_ledger.json

# Census imports (supply chain, workstream 1)
supply/census_imports/fetch_ft900.sh data/census_ft900 2201 2610
python3 -I supply/census_imports/build_series.py data/census_ft900 supply/census_imports/out
python3 -I supply/census_imports/arrivals_to_gw.py supply/census_imports/out/census_imports_monthly.json supply/census_imports/inputs/arrivals_assumptions.json supply/census_imports/out/arrivals_gw.json
# Accelerators by product (supply chain, workstream 2)
bash supply/accelerators/fetch_epoch_chips.sh data/epoch_chips
python3 -I supply/accelerators/epoch_units.py data/epoch_chips supply/accelerators/inputs/epoch_fill_assumptions.json supply/accelerators/out/epoch_rollup.json
python3 -I supply/accelerators/build_2027.py supply/accelerators/out/epoch_rollup.json supply/accelerators/inputs/plans_2027.json supply/accelerators/out/plan_2027.json
# HBM by maker (supply chain, workstream 3)
python3 -I supply/hbm/build_hbm.py supply/accelerators/out/plan_2027.json supply/hbm/inputs/hbm_inputs.json supply/hbm/out/hbm_balance.json
# N3/N2 logic wafers (supply chain, workstream 4b); copy the ceilings into the 'logic' block of model/inputs/chip_inputs_v4.json
python3 -I supply/logic_wafers/build_logic.py supply/logic_wafers/inputs/logic_inputs.json supply/accelerators/inputs/plans_2027.json supply/accelerators/out/epoch_rollup.json supply/logic_wafers/out/logic_balance.json
python3 -I supply/logic_wafers/run_sensitivity.py
# Workstream 4 sensitivity (runs chip_inputs_v4.py once per case)
python3 -I supply/substrates/run_sensitivity.py
# On-site power equipment (workstreams 7 and 20): feeds the gap model's onsite_ws7 and onsite_tracker_pace cases and,
# since v4.9, its 2029-2030 on-site path (onsite_ws20), so run it before the gap model. For a fresh v4.9 run: this script,
# the bridge script (WS16), the gap model, the credit and chain scripts, WS9, the gap model again (labor_binds), then the
# binding map
python3 -I supply/turbines/build_turbines.py supply/turbines/inputs/turbines_inputs.json supply/turbines/out/turbines_balance.json
# Transformers and switchgear (workstream 8): reads the WS7 output and feeds the gap model's hv_gear_binds case, so run it after WS7 and before the gap model
mkdir -p data/m3_ws8 && for s in vsp nop uop; do curl -sS -f -o data/m3_ws8/naics$s.xlsx https://www.census.gov/manufacturing/m3/prel/historical_data/histshts/naics/naics$s.xlsx; done
supply/census_imports/fetch_ft900.sh data/ft900_ws8 2212 2610
python3 -I supply/transformers/extract_census.py data/m3_ws8 data/ft900_ws8 supply/transformers/inputs/census_extract.json
python3 -I supply/transformers/build_transformers.py supply/transformers/inputs/transformers_inputs.json supply/transformers/out/transformers_balance.json
# Grid hookups (workstream 11): reads gov/out/eia861m_states.json, gov/out/gov_ledger.json, the WS1 arrivals and the
# v4.2 results (for the comparison); its grid path feeds gap model v4.3, and its 2026-2028 grid is copied by hand into
# the WS8 drivers (grid_gw). For a fresh v4.3 run: this script, the gap model, then WS8 and WS9, then the gap model again.
# Its ws19 block (workstream 19) adds 2029-2030 by region; the grid_ws19 path feeds gap model v4.8. For a fresh v4.8 run:
# this script, the gap model, the credit and chain scripts, WS9, the gap model again (labor_binds), then the binding map
python3 -I supply/grid/build_grid.py supply/grid/inputs/grid_inputs.json supply/grid/out/grid_balance.json
# ERCOT's monthly large-load count (WP84); it reads the grid output. Its side run on the gap model's draws is in Part 3
mkdir -p data/wp84_ercot && python3 -I -c "import json,sys; print('\n'.join(json.load(open(sys.argv[1]))['overviews'].values()))" gov/inputs/ercot_llis_2026.json | while read u; do curl -sSL -o "data/wp84_ercot/$(basename "$u")" "$u"; done
python3 -I gov/ercot_moo.py gov/inputs/ercot_llis_2026.json gov/out/ercot_large_load_monthly.json data/wp84_ercot/*.pdf
# ERCOT's generation side for 2027-2028 (WP85); run after gov/ercot_moo.py
mkdir -p data/wp85_ercot_cdr && for u in $(python3 -I -c "import json,sys; d=json.load(open(sys.argv[1]))['sources']; print(' '.join(d[k]['url'] for k in ('dec2025_cdr','may2026','dec2026')))" gov/inputs/ercot_gen_forecast.json); do curl -sSL -o "data/wp85_ercot_cdr/$(basename "$u")" "$u"; done
python3 -I gov/ercot_gen_forecast.py gov/inputs/ercot_gen_forecast.json gov/out/ercot_gen_forecast.json data/wp85_ercot_cdr/CapacityDemandandReservesReport_December2025.xlsx data/wp85_ercot_cdr/Generation_Resource_Forecast_May2026.xlsx data/wp85_ercot_cdr/Generation_Resource_Forecast_December2026.xlsx data/wp84_ercot/*.pdf
# ERCOT's interconnection queue project by project (WP86); run after gov/ercot_gen_forecast.py
mkdir -p data/wp86_ercot_gis && python3 -I -c "import json,sys; [print(r['doc_id'], r['file']) for r in json.load(open(sys.argv[1]))['reports']]" gov/inputs/ercot_gis.json | while read i f; do curl -sSL -o "data/wp86_ercot_gis/$f" "https://www.ercot.com/misdownload/servlets/mirDownload?doclookupId=$i"; done
python3 -I gov/ercot_gis.py gov/inputs/ercot_gis.json gov/out/ercot_gis.json data/wp86_ercot_gis/GIS_Report_*.xlsx
# EIA-860M generation pipeline by region (WP87); run after the grid model and gov/ercot_gis.py
mkdir -p data/wp87_eia860m && python3 -I -c "import json,sys; [print(v['url']) for v in json.load(open(sys.argv[1]))['vintages']]" gov/inputs/eia_pipeline.json | while read u; do curl -sSL -o "data/wp87_eia860m/$(basename "$u")" "$u"; done
python3 -I gov/eia_pipeline.py gov/inputs/eia_pipeline.json gov/out/eia_pipeline.json supply/grid/out/grid_balance.json gov/out/ercot_gis.json data/wp87_eia860m/october_generator2024.xlsx data/wp87_eia860m/october_generator2025.xlsx data/wp87_eia860m/october_generator2026.xlsx
# Epoch's chip imports by country (workstream 12 input); the US-share script in Part 2 reads the extract
bash supply/us_share/fetch_epoch_imports.sh data/epoch_imports
python3 -I supply/us_share/extract_epoch_imports.py data/epoch_imports/ai_chip_trade_by_country.csv supply/accelerators/out/epoch_rollup.json supply/us_share/inputs/epoch_imports_extract.json
# AI share, install lag and reuse (workstream 13): reads the v4.4 results (kept in model/results/gap_results_v4_4.json)
# and the government ledger; its ws13 block feeds gap model v4.5, so run it before the gap model
python3 -I supply/ai_share/build_ai_share.py supply/ai_share/inputs/ai_share_inputs.json model/results/gap_results_v4_4.json gov/out/gov_ledger.json supply/ai_share/out/ai_share_balance.json
# Facility power per chip (workstream 15): reads the WS2 Epoch rollup (product mix) and the WS6 racks inputs; its
# fac_ws15 block feeds gap model v4.6, so run it before the gap model
python3 -I supply/facility_power/build_facility_power.py supply/facility_power/inputs/facility_power_inputs.json supply/accelerators/out/epoch_rollup.json supply/racks/inputs/racks_inputs.json supply/facility_power/out/facility_power_balance.json
# Bridge-to-grid and on-site overbuild (workstream 16): reads the WS7 and WS20 output; its ws16 block feeds gap model v4.7,
# so run it before the gap model
python3 -I supply/bridge_to_grid/build_bridge.py supply/bridge_to_grid/inputs/bridge_inputs.json supply/turbines/out/turbines_balance.json supply/bridge_to_grid/out/bridge_balance.json
# On-site plant beside a grid hookup (WP26): reads the grid output (WS11, WS19) and the WS16 output; its gap_model_cases
# block feeds three cases of the gap model (base unchanged), so run it after the grid and bridge scripts and before the gap model
python3 -I supply/bridge_to_grid/check_hybrid_ercot.py supply/bridge_to_grid/inputs/hybrid_check_inputs.json supply/grid/out/grid_balance.json supply/bridge_to_grid/out/bridge_balance.json supply/bridge_to_grid/out/hybrid_check_ercot.json
# EIA-861M customers by state for the electricians script (EIA-861M comes from gov/fetch_gov.sh)
python3 -I supply/labor/extract_state_customers.py data/gov/eia861m/sales_revenue.xlsx supply/labor/inputs/state_customers.json

# Part 2. The money, US-share, labor, gap and memory models. Loop 1: the money script reads the memory balance's
# memory-tax factors, the US-share script reads the money output, the electricians script reads the gap model's base,
# and the gap model and the memory balance read the money output. Each line uses the others' outputs as stored; when
# one of them changes, run this part again (the rebuild check does that)
# Dollar ceiling (supply chain, workstream 4c); needs the physical-only (v4.1) chip inputs;
# copy 'for_chip_model' into the 'money' block of model/inputs/chip_inputs_v4.json. Its WS21 block (workstream 21) adds
# 2029-2030 money by buyer, whose ws21 growth path feeds gap model v4.10. For a fresh v4.10 run: this script, the gap
# model, the credit and chain scripts, then the binding map
python3 -I supply/money/build_money.py supply/money/inputs/money_inputs.json model/results/chip_inputs_v4_1.json supply/hbm/out/hbm_balance.json supply/money/out/money_balance.json
# Model v4.2: chip inputs from workstreams 2-4c (substrate, logic and money ceilings inside), then the gap model
python3 -I model/chip_inputs_v4.py supply/accelerators/out/plan_2027.json supply/hbm/out/hbm_balance.json model/inputs/chip_inputs_v4.json model/results/chip_inputs_v4.json
# US share of global chips (workstream 12): reads the WS2 Epoch rollup, the WS4c buyer GW and the chip model; its
# us_share_ws12 path fed gap model v4.4-v4.10. Its WS22 block (workstream 22) builds 2029-2030 by buyer and region from the
# WS21 GW by buyer (supply/money/out/money_balance.json, so run the money script first); the us_share_ws22 path feeds gap
# model v4.11. For a fresh v4.11 run: money, this script, the gap model, then the credit script
python3 -I supply/us_share/build_us_share.py supply/us_share/inputs/us_share_inputs.json supply/us_share/inputs/epoch_imports_extract.json supply/us_share/out/us_share_balance.json
# Electricians (workstream 9): reads the base total_on in model/results/gap_results_v4.json (the labor case does not change it),
# the WS7 output and the site list, and feeds the gap model's labor_binds case. If the gap model's base moves, run this
# script and the gap model again
python3 -I supply/labor/build_labor.py supply/labor/inputs/labor_inputs.json supply/labor/out/labor_balance.json
python3 -I model/gap_model_v4.py
# Memory balance (workstream 24): reads the HBM balance, the money inputs and output and the gap results; run it before
# the catalog and the rent script. It does not change the base. Its for_money_case factors are copied by hand into the
# 'money' block of model/inputs/chip_inputs_v4.json (memory_tax_factor), and its for_rent_model block into
# supply/rent/inputs/rent_inputs.json (the three memory links). After a change in it: this script, the money script
# (case memory_tax_2027_2028), chip_inputs_v4.py, the gap model (cases memory_tax, substrates_20pct_short_2027,
# low_2027_memory_and_substrates), the racks script and the binding map (2028 cooling row), then the lines below
python3 -I supply/dram/build_dram.py supply/dram/inputs/dram_inputs.json supply/dram/out/dram_balance.json

# Part 3. Checks and models that read the gap model; none of them changes a model output
# BIS remote-access rule check for 2027-2028 (WP41; about 4 s): re-runs the gap model's draws with the 2027-2028 US share
# shifted up and asserts that its base equals model/results/gap_results_v4.json, so run it after the gap model
python3 -I supply/us_share/bis_check.py supply/us_share/inputs/bis_check_inputs.json supply/us_share/out
# Test against outside reports: reads the gap results (the recon_* cases, recon_sums and recon_grid), the chip inputs
# and the money model, so run it after the gap model and the money script, and before the summary report
python3 -I recon/build_recon.py recon/inputs/outside_reports.json model/results/gap_results_v4.json model/results/chip_inputs_v4.json supply/money/out/money_balance.json supply/money/inputs/money_inputs.json recon/out/recon.json recon/out/scorecard.md
# Lab chains, site by site (workstream 18): reads the WS4c money model, the WS12 US-share inputs, the v4.11 gap results
# and the WS17 inputs; copy its for_credit_model shares into the credit inputs (idle_power.site_ledger) and re-run
# the credit script if they change. Its views block also reads recon/inputs/outside_reports.json
python3 -I supply/chains/build_chains.py supply/chains/inputs/chains_inputs.json supply/money/inputs/money_inputs.json supply/money/out/money_balance.json supply/us_share/inputs/us_share_inputs.json model/results/gap_results_v4.json supply/credit/inputs/credit_inputs.json supply/chains/out/chains_balance.json
# NERC's dated forecasts by area against the regional grid numbers (WP27, WORKPLAN row 49; about 56 seconds). It reads the
# hand-kept sites/inputs/nerc_area_forecasts.json, the grid inputs and output, sites/inputs/utility_evidence.json, the gap
# results and the reconciliation, and runs its bear case on the gap model's draws. The ledger (section 3d) and the summary
# report read its output: both stop or skip the check if the file is out of date
python3 -I sites/nerc_check.py
# Loop 2: the named-site ledger and the three scripts that read what it wrote. The ledger reads a fresh Epoch download
# and the outputs of the grid, on-site, lab-chain and gap models, the reconciliation and the NERC check. It also lists the
# tracker dates that changed after sites/out/epoch_us_sites.tsv was made. It reads the three hand-kept evidence files in
# sites/inputs/ and grades the 2027 number by evidence.
python3 -I sites/site_ledger.py data/epoch
# Back-test of the on-time base rates with named 2025-2026 projects (row 39; under a second). It reads what the ledger
# wrote and the hand-kept sites/inputs/ontime_backtest.json, and writes sites/out/ontime_backtest.json, whose case_rates
# are the rates of the case backtest in the next script, so run it first
python3 -I sites/ontime_backtest.py
# Texas-freeze cases for 2028 (about 2.5 minutes) and on-time base rates by evidence grade (eight cases, about 54 seconds).
# Each one runs the gap model's draws on what the ledger wrote and writes its own file in sites/out/ (texas_freeze_2028.json,
# arrival_base_rates.json). Then run the ledger again: it shows their results (sections 7d and 7e) only when those files
# match its own cases and grades
python3 -I sites/texas_freeze.py
python3 -I sites/arrival_rates.py
python3 -I sites/site_ledger.py data/epoch
# The 2027 mix: grid, hybrid and on-site against Rystad's shares and PJM's preview (WP30). It reads the ledger and the
# gap results
python3 -I recon/mix_check.py
# ERCOT's side run (WP84; about 2 minutes): the gap model's draws with ERCOT's monthly count; it reads the WP84 output,
# the gap model's inputs and the reconciliation
python3 -I gov/ercot_side_run.py
# Who carries idle capacity (credit view, workstream 17): reads the v4.11 gap results and the WS4c money model;
# it does not feed the gap model, so run it after the gap model. Its views block (row 31 (a)) also reads
# recon/inputs/outside_reports.json (or a 6th argument) and the recon_grid cells of the gap results. Its base_rates block
# (row 37) reads sites/out/arrival_base_rates.json (or a 7th argument), so it runs after sites/arrival_rates.py
python3 -I supply/credit/build_credit.py supply/credit/inputs/credit_inputs.json model/results/gap_results_v4.json supply/money/out/money_balance.json supply/money/inputs/money_inputs.json supply/credit/out/credit_balance.json
# Named AI debt by site (row 38): reads the site ledger, the base rates, the back-test (row 39) and the credit outputs;
# run it after sites/site_ledger.py, sites/ontime_backtest.py, sites/arrival_rates.py and the credit script
python3 -I supply/credit/debt_by_site.py
# Market check of named AI credits against our risk map (WP22; no random draws): reads the credit and debt-by-site
# outputs. It prints "checks failed 0"
python3 -I supply/credit/market_check.py
# The optics ban case and the racks inputs take US chips over global chips and the 2027 US power headroom from the
# gap-model results by hand (model v4.7: 0.758 / 0.698 / 0.635 on the chip-count basis, which WS15, WS16, WS19 and WS20 leave
# unchanged; headroom −6.1 / 3.5 / 12.7 GW in 2026-2028, about 12.5 in 2028 on v4.8 and 12.2 on v4.9, v4.10 and v4.11; the tracker lines too); re-run them
# after the gap model
# Optics and lasers (supply chain, workstream 5); a check on the v4.2 chips, not a cap in the model
python3 -I supply/optics/build_optics.py supply/optics/inputs/optics_inputs.json model/results/chip_inputs_v4.json supply/money/out/money_balance.json supply/optics/out/optics_balance.json
python3 -I supply/racks/build_racks.py supply/racks/inputs/racks_inputs.json model/results/chip_inputs_v4.json supply/money/out/money_balance.json supply/racks/out/racks_balance.json
# Monthly trackers (workstream 10): reads the WS1, WS7, WS8 (M3), WS9 and government outputs above
python3 -I supply/trackers/build_trackers.py supply/trackers/inputs/trackers_inputs.json supply/trackers/out
# Standby generators and gas for AI power (WP32; 40,000 draws each, under a second each). They read the gap results, the
# turbines balance and the bridge balance, and the binding map reads their outputs: run them after those and before the
# binding map. Neither changes a model output
python3 -I supply/standby/build_standby.py
python3 -I supply/gas/build_gas.py
# Binding map (workstream 0): reads the chip model, the gap model and the WS1-WS9 and WP32 outputs; run after them
python3 -I supply/binding_map/build_binding_map.py . supply/binding_map/out
# Screen of more bottlenecks (WP33; about 90 seconds): local moratoriums on the gap model's draws in the 20 worlds, China's
# mineral deadlines and eight screen rows. It reads the gap results, recon/out/recon.json, sites/out/site_ledger.json and the gas
# balance: run it after those. It changes no model output
python3 -I supply/screen/build_screen.py
# Shock ladder (WP34, PJM cases from WP35; about 3.5 minutes): named power shocks and four combinations on the same draws, plus the two stored
# Texas cases. It reads supply/screen/out/screen.json and the standby and gas balances: run it after the screen. It changes
# no model output
python3 -I supply/screen/build_shocks.py
# The 2029-2030 room ladder (WP46; about 9.5 minutes): reads the gap model's draws, the reconciliation and the shock ladder
python3 -I supply/grid/room_2029_2030.py supply/grid/inputs/room_2029_2030_inputs.json supply/grid/out
# The Valley Link check (about 1.5 minutes): reads the gap model's draws and the reconciliation
python3 -I supply/grid/valley_link_check.py supply/grid/inputs/valley_link_inputs.json supply/grid/out
# Named 2029-2030 risks against the room (WP47; about 6 minutes): run it after the room ladder and the Valley Link check
python3 -I supply/grid/risks_2029_2030.py supply/grid/inputs/room_2029_2030_inputs.json supply/grid/out
# Reserve margins by region from NERC's 2025 assessment (WP88; about 75 seconds); run after the grid model, sites/nerc_check.py,
# gov/ercot_gen_forecast.py, gov/eia_pipeline.py and supply/grid/room_2029_2030.py (the PDF is the WORKPLAN row 49 download)
python3 -I gov/nerc_margins.py gov/inputs/nerc_margins.json gov/out/nerc_margins.json data/nerc_ltra_20261218/nerc_ltra_2025.pdf
# PJM's newer supply lists against NERC's 2029-2030 PJM shortfall (WP91); run after gov/eia_pipeline.py and gov/nerc_margins.py
# (the script asserts that the EIT workbook still matches the hand-kept rows in gov/inputs/pjm_newer_lists.json)
mkdir -p data/wp91_pjm && curl -sSL -o data/wp91_pjm/eit-request-status.xlsx https://www.pjm.com/-/media/DotCom/planning/services-requests/eit-request-status.xlsx
python3 -I gov/pjm_newer_lists.py gov/inputs/pjm_newer_lists.json gov/out/pjm_newer_lists.json gov/out/nerc_margins.json gov/out/eia_pipeline.json gov/inputs/eia_pipeline.json data/wp87_eia860m data/wp91_pjm/eit-request-status.xlsx
# MISO's and SPP's expedited projects and EIA's newer list against NERC's 2029-2030 shortfall (WP92); run after gov/eia_pipeline.py
# and gov/nerc_margins.py (the script checks each NERC quote against its page of the PDF; it needs pdftotext)
python3 -I gov/miso_spp_newer_lists.py gov/inputs/miso_spp_newer_lists.json gov/out/miso_spp_newer_lists.json gov/out/nerc_margins.json gov/out/eia_pipeline.json gov/inputs/eia_pipeline.json data/wp87_eia860m data/nerc_ltra_20261218/nerc_ltra_2025.pdf
# Units held open by DOE's emergency orders against the 2029-2030 room (WP101); run after gov/pjm_newer_lists.py and
# gov/miso_spp_newer_lists.py (with the NERC and DOE folders it checks each quote against its page; it needs pdftotext)
python3 -I gov/doe_held_units.py gov/inputs/doe_held_units.json gov/out/doe_held_units.json gov/out/nerc_margins.json gov/out/pjm_newer_lists.json gov/out/miso_spp_newer_lists.json gov/inputs/eia_pipeline.json data/wp87_eia860m data/nerc_ltra_20261218 data/wp101_sweep
# Break-even world weights and the 2027 power count (WP97; about 10 seconds): reads the gap model's draws and the reconciliation
python3 -I recon/weights_breakeven.py recon/inputs/outside_reports.json model/results/gap_results_v4.json recon/out/recon.json model/gap_model_v4.py recon/out/weights_breakeven.json recon/out/weights_breakeven.md

# Part 4. Rent, the chip chain and the money checks. Loop 3: the rent script reads the catalog's bottleneck ledger, the
# fiber check and the PJM backup check; the chip chain reads the rent output; the PJM backup check, the money checks and
# the fiber check read the chain. So the rent script runs twice: before the chain and after the fiber check
# Economic rent by link (workstream 23): reads the gap results, the money model, the credit and US-share outputs and
# the bottleneck ledger; it does not feed the gap model. Run the catalog first (it rebuilds the ledger), then this
# script, and the catalog again at the end of this part (it joins the rent notes to the ledger rows). Its worlds block
# reads recon/inputs/outside_reports.json, the recon_grid cells and the credit views.
# The rent script also writes supply/rent/out/rent_balance_raw.json (the same results at six decimals, WP76): only the doc scripts read it
python3 -I catalog/build_catalog.py
python3 -I supply/rent/build_rent.py supply/rent/inputs/rent_inputs.json supply/rent/out/rent_balance.json
# The chip chain, wafers to tokens, 2025-2030 (WP31; 40,000 token draws, under a second). It reads chain/inputs/chain_inputs.json
# and the outputs of WS2, WS3, WS4b, the money script, the memory balance, facility power, grid, US share, the OpenRouter bridge,
# the rent model and the gap model: run it after those. It changes no model output
python3 -I chain/build_chain.py
# A PJM backup rule on the standby balance (WP43; under a second): reads the standby model and draws and the chain's
# regional grid adds; the rent model's set-maker memo reads its output, so run it before the rent script's second run
python3 -I supply/standby/pjm_backup_check.py supply/standby/inputs/pjm_backup_inputs.json supply/standby/out
# The money checks (WP58-WP62): GPU rents (about 4 seconds), contracted backlog (about 5 seconds), who pays (about 7
# seconds), hyperscaler funding (about 9 seconds) and the two-sided ladder of money and power shocks (about 3 minutes).
# Each reads the chain and the gap model's draws, and each reads the ones before it; the ladder also reads the shock ladder
python3 -I supply/credit/gpu_rent_check.py supply/credit/inputs/gpu_rent_inputs.json supply/credit/out
python3 -I supply/money/backlog_check.py supply/money/inputs/backlog_inputs.json supply/money/out
python3 -I supply/money/lab_payer_check.py supply/money/inputs/lab_payer_inputs.json supply/money/out
python3 -I supply/money/funding_check.py supply/money/inputs/funding_inputs.json supply/money/out
python3 -I supply/money/money_ladder.py supply/money/inputs/money_ladder_inputs.json supply/money/out
# Fiber, cable and connectivity (WP63; about 2 seconds): reads chain/out/chain.json, the optics balance, the money balance
# and the money ladder as stored, and the rent script's fiber-makers memo reads its output. After a change in the chain
# or the money ladder, re-run it and then the rent script
python3 -I supply/optics/fiber_check.py supply/optics/inputs/fiber_inputs.json supply/optics/out
# Fiber inside the gap model (WP64; about 21 seconds): runs the gap model head and reads recon/out/recon.json, the fiber
# check, supply/money/out/money_ladder.json, chain/out/chain.json, the optics balance and sites/out/site_detail.json as
# stored. Re-run it after the gap model, the reconciliation, the fiber check or the money ladder change
python3 -I supply/optics/fiber_gap_run.py supply/optics/inputs/fiber_inputs.json supply/optics/out
# The rent script again (it reads the fiber check and the PJM backup check), then the catalog
python3 -I supply/rent/build_rent.py supply/rent/inputs/rent_inputs.json supply/rent/out/rent_balance.json
python3 -I catalog/build_catalog.py

# Part 5. Market checks, the book and the doc
# Market checks (no random draws): the memory makers against the Street (reads the memory balance, the rent inputs
# and output: run it after the rent script). Each prints "checks failed 0"
python3 -I supply/dram/street_check.py
# WP48 memory signals against our path (reads the memory balance, the dram inputs and the street check)
python3 -I supply/dram/signals_check.py supply/dram/inputs/memory_signals.json supply/dram/out
# WP68: the turbine makers against our turbine path (reads the rent inputs and output: run it after the rent script)
python3 -I supply/power_street/turbine_check.py
# WP70: the PJM plant owners against our capacity path (reads the rent inputs and output: run it after the rent script)
python3 -I supply/power_street/ipp_check.py
# WP71: Nvidia against our money path (reads the money output and the rent inputs and output: run it after the rent script)
python3 -I supply/power_street/nvda_check.py
# WP73: Broadcom against our money path (reads the money output and the rent inputs and output: run it after the rent script)
python3 -I supply/power_street/avgo_check.py
# WP75: Vertiv against the rent model's cooling-gear link (reads the rent inputs and output and the gap results: run it after the rent script)
python3 -I supply/power_street/vrt_check.py
# WP77-WP79: one view across the ten checked names, their entry levels and the hurdle band (reads the six checks above and the rent output: run it after them)
python3 -I supply/power_street/book_check.py
# WP98: the January capex guides as a reading (about 8 minutes): re-runs the gap model's draws by guide sum and reads the
# break-even weights and the money ladder (supply/money/out/money_ladder.json)
python3 -I recon/capex_guide_reading.py . recon/out/capex_guide_reading.json recon/out/capex_guide_reading.md
# WP99: what the January capex guides do to the book (reads WP98's output, the book check and the Nvidia and Broadcom checks: run it after them and after recon/capex_guide_reading.py)
# WP100: it also reads the memory model's chip response and runs the memory check's solves: run it after supply/dram/build_dram.py and supply/dram/street_check.py
python3 -I supply/power_street/guide_book.py
# Electricians against outside counts (WP39) and mechanical crews against electricians (WP40): read the electricians
# output, the gap results and the rent output
python3 -I supply/labor/outside_check.py supply/labor/inputs/outside_check_inputs.json supply/labor/out
python3 -I supply/labor/mechanical_check.py supply/labor/inputs/mechanical_inputs.json supply/labor/out
# Depth check of 2027-2028: reads the ledger, the gap results, the memory balance and the rent output. Then the catalog a
# last time: it records the size of every registry file, so it comes after every line that writes one
python3 -I catalog/build_audit_2027_2028.py
python3 -I catalog/build_catalog.py
# Doc tabs (when a number moved): text of the rent tab and the database tab, the code of the rent chart and (WP76) the data
# rows of the chart by world (rent_worlds_rows.txt). The rent tab, the two charts and the summary report read
# supply/rent/out/rent_balance_raw.json, so each shown rent number is rounded once.
# <out_dir> is a scratch folder outside the repo. WORKPLAN.md says how the text goes into the doc
python3 -I docgen/gen_rent_tab.py <out_dir>
python3 -I docgen/gen_db_tab.py <out_dir>
python3 -I docgen/gen_rent_chart.py <out_dir>
# Summary report for the investor (HTML, then the PDF copy). Run both after any model re-run; they write to report/.
# The PDF holds its creation time, so its bytes change from run to run; the HTML does not change
python3 -I docgen/gen_summary_report.py
node docgen/render_report_pdf.js
# Checks of the doc, on markdown exports of the tabs (WP66)
python3 -I docgen/check_call_table.py . <main tab export.md>
python3 -I docgen/stale_scan.py <base_commit> <tab export.md> <max_line> <output.json> ...
# Charts (WP103, WP104): the charts whose sources moved since their last check; run it again with a fourth argument,
# a folder with the listed charts' code (<widget>.jsx), for the numbers to check by hand and the numbers that no
# listed source holds; add markdown exports of the tabs (main=<file> supply=<file> recon=<file> rent=<file>)
# for the model versions in each chart's caption and code
python3 -I docgen/chart_scan.py auto docgen/charts_manifest.json <out.json> [<code_dir>] [main=<main.md> ...]
```

Epoch and the agencies update their data often, so a new download can give
other numbers. The rebuild check of 2026-12-20 (WP102) ran every python line
above from the repo's inputs and these dated download folders, which give the
committed outputs of the scripts that read them byte for byte:
`data/epoch_20261215` (Epoch sites), `data/epoch_chips_20261218_s17` (Epoch
chips), `data/wp102_epoch_imports` (Epoch chip imports), `data/wp102_gov`
(`gov/fetch_gov.sh`) and `data/wp102_ft900` (the 58 FT-900 releases,
2201-2610); the other folders are used as named. To run it again (about 50
minutes for the first pass; a scratch folder outside the repo; the export is
optional):

```
python3 -I rebuild/rebuild_check.py rebuild/inputs/rebuild_inputs.json <work_dir> <main tab export.md> data/epoch=data/epoch_20261215 data/epoch_chips=data/epoch_chips_20261218_s17 data/epoch_imports=data/wp102_epoch_imports data/gov=data/wp102_gov data/census_ft900=data/wp102_ft900
```

It re-runs the lines whose inputs changed until a pass changes nothing, and
writes `rebuild/out/rebuild_check.md` (what changed, which line changed it and
why). Then run the catalog once more: it records the size of the rebuild
check's own files. `--plan` prints what would run; `--order <traces folder>`
tests a new order of the block against the traces of an earlier run.

The PDFs (PJM utility notes, MISO forecast, ERCOT and PUC filings) are read by
hand; their numbers are in `gov/inputs/manual_facts.json`. The Georgia PSC site
refused automated requests (HTTP 403), so Georgia figures come from secondary
sources and carry the label F2.

## Data credit

Epoch AI, "AI data centers", https://epoch.ai/data/ai-data-centers, CC BY 4.0.
Grid regions, buyer groups and "MW with no named chips" are our mapping, not Epoch's.
US Energy Information Administration (EIA-860M, EIA-861M, Short-Term Energy
Outlook) and US Census Bureau (construction spending): US government data.
PJM, MISO, ERCOT and the Public Utility Commission of Texas: their published
forecasts and filings, linked in `gov/fetch_gov.sh`.
OpenRouter, "State of AI 2026" (December 2026): figures as stated in the report
text. Patel et al., "POLCA: Power Oversubscription in LLM Cloud Providers"
(Microsoft, https://arxiv.org/abs/2308.12908): inference clusters draw at most
about 80% of their provisioned power.
Lawrence Berkeley National Laboratory, "United States Data Center Energy Usage
Report: 2025 Update" (Smith et al., LBNL-2001758, June 2026, CC BY 4.0,
https://www.energy.gov/documents/united-states-data-center-energy-usage-report-2025-update):
server energy paths for WS13; the values we read off its Figure 9 are ours.
JLL, North America Data Center Report (year-end 2025 and midyear 2026): figures
as stated in its press releases.
Epoch AI's site data (CC BY 4.0) also give the design peak PUE by owner in WS15;
the owner groups and weights are ours. Rack and chip power for WS15 come from
vendor documents (Nvidia DGX user guides, HPE and Lenovo product sheets, Google
Cloud TPU and AWS Trainium pages) and from TrendForce and SemiAnalysis as stated
in their published text; the sources block in
`supply/facility_power/out/facility_power_balance.json` lists the URLs.
WS16 reads SemiAnalysis ("How AI labs are solving the power crisis" and "US grid
constraints: towards 40 GW"), Utility Dive (Conduit Power and ENGIE bridge power;
the Texas PUC approval of El Paso Electric's $500M gas plant for Meta), Tom's
Hardware (xAI's Southaven turbines), World Oil (Chevron and Microsoft, West Texas)
and Latitude Media (Enchanted Rock) as stated in their published text; ERCOT's
Batch Zero Verification and Audit Report (2026-12-10) and the PJM Board letter on
large-load additions (2026-01-16) and Bloom Energy's 2025 server datasheet as
published; the EPA NSPS KKKKa fact sheet (January 2026), AEP Ohio's fuel-cell
release and Cleanview's behind-the-meter report (via MIT Technology Review,
2026-11-24) as cited in secondary text, because their hosts were not reachable
from our build. The sources block in
`supply/bridge_to_grid/out/bridge_balance.json` lists the URLs.
WS17 reads the Virginia SCC final order in PUR-2025-00058, its news release
and its data-center fact sheet, and the PUCT order adopting 16 TAC 25.194
(Project 58481), as published; BIS Bulletins 120 and 140, the BIS Quarterly
Review (December 2026), JLL's North America H1 2026 report and 2026 Global
Data Center Outlook, and Epoch AI's hyperscaler capex and cash-flow series
(built from SEC XBRL data), as published; Utility Dive, SemiAnalysis, Bloomberg
Government, Yahoo Finance, FourWeekMBA and other press (Oracle, CoreWeave,
Nscale, Hyperion, GPU rents, hosting leases) as stated in their published
text. The sources block in `supply/credit/inputs/credit_inputs.json` lists the
URLs.
WS18 reads Epoch AI's Stargate site review and Frontier Data Centers hub (CC BY
4.0), and company releases from Oracle, OpenAI, Anthropic, Amazon, Microsoft,
Nvidia, AMD, Cerebras and Hut 8, as published; Bloomberg Government, DCD,
Construction Review Online, Tom's Hardware, Construction Dive, Baxtel, pv
magazine, SiliconANGLE, TechCrunch, Morningstar, WSMV, The Block, Bloomberg Law,
NBC News, S&P Global, FourWeekMBA and AI Weekly as stated in their published
text (the SpaceX S-1 figures come from that coverage, because SEC hosts were not
reachable from our build). The sources block in
`supply/chains/inputs/chains_inputs.json` lists the URLs.
WS19 reads PJM's 2026 load forecast report, the CRA independent load forecast
presented at PJM's Load Analysis Subcommittee (2026-11-02; values read off its
chart), the PJM 2028/2029 Base Residual Auction report and the 2029/2030
planning parameters, ERCOT's Batch Zero Verification and Audit Report
(2026-12-10) and ERCOT Monthly (April 2026), MISO's 2026 long-term load
forecast and the FERC order on SPP's high-impact large-load pathways (January
2026), as published; NERC's 2025 Long-Term Reliability Assessment, Modo Energy,
Baxtel, DCD, KJZZ, Utility Dive and the Q3 2026 results of AEP, Dominion,
Southern, Duke, Entergy, Evergy, APS and SRP as stated in published secondary
text. The basis notes in the `ws19_2029_2030` block of
`supply/grid/inputs/grid_inputs.json` give each source and label.
WS20 reads company results and releases from Bloom Energy, GE Vernova,
Wärtsilä, INNIO, FTAI, Baker Hughes, Bergen Engines, Boom Supersonic, Doosan,
Chevron, Williams, Liberty, Solaris and Pacifico Energy, as published; Utility
Dive (Bloom capacity, the Siemens Energy backlog, Mitsubishi, Jefferies on
equipment bookings), DCD (Homer City, Google in Wyoming), Baxtel (Caterpillar
orders to 2029), Maritime Executive, Fortune, Power Engineering (Enverus), MIT
Technology Review and the Cleanview tracker, Argus and the SemiAnalysis, Rystad,
BNEF and RBC work as stated in published secondary text or search summaries,
because the full reports are paywalled or their hosts were not reachable from
our build. The anchors and source fields in the `ws20_2029_2030` block of
`supply/turbines/inputs/turbines_inputs.json` give each source and label.
