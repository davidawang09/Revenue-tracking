# Work plan: supply chain, bottom-up

Started 2026-12-10. The user asked for proper bottom-up analysis for
institutional investment, with more granularity on the supply chain, and for
the work to continue after usage caps reset.

## Where the work goes

- Doc: https://claude.ai/artifact/R99aBXCYACC5Cx6ohLAihD
  (project c37e8f8c-a35a-4dc0-8f1c-545e7ba30978).
- Tab "Supply chain, bottom-up": file 3d853b0b-105a, body node 6a03d22f-e028.
  Each workstream fills one pending block there: `replace` the pending block
  with `## <heading>` + body (`"as":"markdown"`, no guard needed for a pending
  block). Charts: one `batch` (widget + embed), then a screenshot read.
- Main tab body node bcfdcfd1-da3a: update it where a number changes (chip-side
  tables, power-side tables, bottom line, signposts).
- Repo: scripts and data under `ai-power-vs-chips/supply/<workstream>/`.
  Commit and push to `claude/bold-clarke-4osjaw` after each workstream, then
  mark it done below.

## Rules

- Primary and government sources first. Open the pages we take numbers from.
- Labels: [F] fact, [F, secondary] fact from press or extracts, [E] estimate,
  [I] inference, [S] speculation.
- Plain HTTP requests only: no browser spoofing, no personal details in
  requests. Downloads go in their own new folder; run Python on them with -I.
- Style: ASD-STE100 about 80% of the way; answer first; diagrams where they help.

## Workstreams

| # | Workstream | Pending block (tab body 6a03d22f-e028) | Status |
|---|---|---|---|
| 1 | US arrivals: Census imports of servers and parts (HS 8471, 8473), by month and country | m3xvjp5kpc2.311 | done 2026-12-10: FT-900 end-use, ATP by country, NAICS duty; about 20 GW (13-30) arrives in 2026 |
| 2 | Accelerators by product: CoWoS wafers by customer, packages per wafer, units, power, IT GW | m3xvjp5kpc2.312 | done 2026-12-10: 2027 plan 50 GW (46-55) vs model 44; CoWoS 83% used; HBM +71% needed; 2028 capacity ~1.8x demand forecasts |
| 3 | HBM by maker: wafers, bits, HBM4 qualification, stacks per accelerator | m3xvjp5kpc2.313 | done 2026-12-10: HBM 6.6 EB in 2027 (+55%) vs need 6.3 on a shipment basis; ceiling 53 GW vs plan 50 and CoWoS 61; P(short) 0.25; 8-high lifts it to 59; price $15 to $31.5/GB; 2026 residual 0.48 EB hints chips ~32 GW |
| 3b | Model v4: fold WS2-4 into the chip path; update main-tab numbers | main tab | done 2026-12-11: 2026 29.3 GW (P chips 11%), 2027 44.1 (39-49; P 66%), 2028 46.1 (P 85%); capacity cases re-anchored (chips_at_capacity_2028 on substrates, +2.2 GW in 2028; substrates_deliver +7.6); main tab text, 4 charts and a 2026-12-10 change section updated |
| 4 | Substrates and T-glass by maker | m3xvjp5kpc2.314 | done 2026-12-11: 2027 ceiling 45.8 GW (40-52), sets the level in 55% of runs; T-glass the tighter part; sensitivity 41-46 GW, no case reaches the 50 GW plan; 2028 ceiling ~65 GW; doc section and chart in |
| 4b | N3 front-end wafers: AI share of N3 (SemiAnalysis: 86% in 2027), dies per wafer, GW ceiling | new block | done 2026-12-11: 2027 logic ceiling 46.1 GW (42-51), co-binds with substrates (45.8); below the 50 GW plan in 85% of runs; 2028 ~62 GW, below substrates; model v4.1: 2027 chips 43.1, P chips 69%; chips_at_capacity_2028 now -1.7 GW (57%); doc section and main-tab v4.1 updates in (2026-12-11) |
| 4c | Dollar ceiling: 2027-2028 capex by buyer / IT cost per GW (HBM and substrate prices included) | new block | done 2026-12-11 (scripts): 2027 money ceiling 43.3 GW (37.5-50.0), at par with the physical 43.8, lower in 53% of runs; 2028 46.3 vs capacity 59.6 (lower in 93%); buyers fund $576B of Nvidia revenue vs the ~$693B FY28 guide (P 93%); capex cases; doc section, chart and main-tab text in (2026-12-11) |
| 4d | Model v4.2: money ceiling inside the chip and gap models | main tab | done 2026-12-11 (scripts): 2027 chips 41.4 (37.0-45.6), money sets the level in 50% of runs; 2028 46.3; US gap 2027 -4.7 (P chips 75%, weighted 63%), 2028 -10.1 (87%); new case no_money_cap; main tab, 4 charts, signposts (new 2026-12-11 table) and sources updated (2026-12-11) |
| 5 | Optics and networking: transceivers per GPU, lasers, switch chips | m3xvjp5kpc2.315 | done 2026-12-11: optics can serve 37 / 67 / 120 GW (2026-2028) vs chips 29 / 41 / 46; P(optics < chips) 10% / 1% / 0%; 2026 tight (~75% in stress cases); 200G EMLs short in 21% of 2027 runs (51% at the 50 GW plan), met by more silicon photonics; 2027 module forecasts 1.6-2.3x our need (over-supply risk); US ban case ~1 GW (P90 8 GW) of 2027 US chips without optics; $0.95-1.0B per GW (~4% of IT); not a cap in v4.2. Doc section, chart and main-tab text in |
| 6 | Racks: ODM output (Foxconn, Quanta, Wistron, Wiwynn), liquid cooling | m3xvjp5kpc2.316 | done 2026-12-11: rack builders can serve 54 / 66 GW (2027-2028) vs chips 41 / 46; P(ODM short) 0.5% (6% at the 50 GW plan); ~72k Nvidia rack-scale racks in 2027 vs 69k in 2026 (VR racks carry 1.5x the GW); liquid-cooled GW +66% in 2027, cooling short in 22% of runs by ~2 GW (P90 5.4), US part above the 4.7 GW power headroom in <1%; Vera Rubin slip case: 1 quarter moves 2.9 GW, 2 quarters 5.3 GW from 2027 to 2028; TrendForce's $710B NVL72 value = ~29 GW at our prices (plan volume + ~25% price). Not a cap in v4.2. Doc section, chart and main-tab text in |
| 7 | Gas turbines, engines and fuel cells by maker | m3xvjp5kpc2.317 | done 2026-12-11: makers deliver 8.9 / 15.4 / 19.5 GW of nameplate to US data-center sites (2026-2028; engines 7.8, turbines 5.8, fuel cells 1.7 in 2027), plus frames 0.2 / 1.3 / 5.2 switched on; delivery-to-power lag fitted to 2026 adds (3.9 GW) is 11 months (8-16), >12 months in 34% of runs, ~8 GW waiting at end-2026; switched on: supply lens 10.7 / 20.8, project lens 13.6 / 22.9, blend 12.2 (8.9-15.8) / 21.8 (15.7-28.7) vs model 12 / 21. Not a cap; site work (gas, permits, switchgear, crews) sets the pace. Cases: onsite_ws7 P(chips) 77% / 90%; onsite_tracker_pace (6 / 10 GW) 51% / 64%, cum gap end-2028 -0.2. EIA-860M grid gas: 6.6 GW (2027), 10.4 (2028) of 10.7 / 19.7 planned. Doc section, chart and main-tab text in |
| 8 | Transformers and switchgear | m3xvjp5kpc2.318 | done 2026-12-11: data-center-driven need for large power transformers 264 / 329 / 375 units (2026-2028; 11.0 per GW of grid load), 20-24% of US LPT supply (1,300 / 1,400 / 1,547); MV unit substations 11.3k / 17.1k / 20.8k, MV breakers +56% in 2027, aero and engine GSUs +192%; after the 2026 fit P(bind) 10% (2027) and 13% (2028), 17% in either year; loss in a year that binds 1.4 GW (2027) and 3.1 GW (2028). Order-by at median lead: large units 2026-Q1 for power-on in Dec 2028 (already past), HV breakers 2026-Q4, MV gear 2027. Case hv_gear_binds: P(chips) 72% / 81%, gap -4.0 / -7.7, cum -9.0 (base -12.1). Census pool +5-7% a year in dollars; backlog 5.8 months. Not a cap; a timing and tail risk. Doc section, chart and main-tab text in |
| 9 | Electricians and construction labor (BLS) | m3xvjp5kpc2.319 | done 2026-12-11: data-center electrician need 56k / 80k / 94k FTE (2026-2028; 4,700 electrician hours per facility MW, 2,700-7,700; on-site gas plants 4k / 8k / 12k of it), 9% / 13% / 14% of ~620-660k construction electricians (OEWS at contractors + self-employed); need grows +23k a year in 2026-2027 vs the pool's +18k, so sites pull crews from housing, LNG, fabs and T&D; after the 2026 fit (94% kept) P(bind) 13% (2027), 20% (2028), 22% either; slip in a year that binds 4.5 GW (2027) and 6.4 GW (2028), partly recovered; driver is hours per MW (top third 47%, bottom 3%); Census-dollar check 37k in 2026 (a floor; P(bind) 3-13% if forced near it); labor ~5% of shell cost vs a quarter of delay ~3x the labor bill, so builders outbid other work; hot spots NM 41-56% of state electricians, WI, ND, IA, LA, MS. Case labor_binds: P(chips) 68% / 77%, gap -3.1 / -6.3, cum -6.7 (base -12.1). Not a cap; slip risk at remote mega-sites. BLS figures are from search results (www.bls.gov is not on the network allowlist). Doc section, chart and main-tab text in |
| 10 | Monthly trackers (refresh after each workstream) | m3xvjp5kpc2.320 | done 2026-12-11: 13 trackers and a 33-release calendar to 12 March 2027 (supply/trackers); first window 14-24 Dec (Texas PUC comments, ERCOT RFI report, Micron FQ1, PJM 2029/30 results, EIA-860M, DOE EO 14421 rules); FT-900 October $85.6B = 25 GW a year at 2027 $/GW (16-35), under the 28.1 GW of 2027 US chips in v4.2 (needs ~$94B a month; ~$107B fills the 32.8 GW of power); meters +7.0 GW in the year to September, raw, likely under the 7 GW line after weather; rule: two releases past a line before a model input changes, events re-run the same week; WS1 paragraph fixed to v4.2. No model change. Doc section, release-calendar chart, table and main-tab signposts in |
| 0 | Binding map, drawn (do after 1-8) | m3xvjp5kpc2.310 | done 2026-12-11: every link on one scale, ceiling / flow (supply/binding_map); who sets US AI additions, joined to the chip model by rank (new outputs binding_by_rank_bin and who_binds; no base number changes): 2026 power 92%; 2027 power 37%, money 32%, substrates 15%, N3 11%, HBM and CoWoS under 1%; 2028 money 78%, power 17% (70/30 view; base 2027 money 38%, power 25%). Headroom 2027: money 1.05, substrates and N3 1.11, cooling 1.10, HBM 1.38, CoWoS 1.47, optics 1.61; 2028 physical links 1.34-2.58 vs money 1.00. Energized with carry-over 18.7 / 28.8 / 29.7 GW; idle power end-2028 12.1 GW (0-35), in 66% of runs (70/30). Doc section, two-panel chart, two tables and a main-tab paragraph in |
| 11 | Grid-connected data-center power by region (EIA-861M, PJM, ERCOT, MISO, SERC, SPP, WECC) | new section | done 2026-12-12: grid hookups 12.0 (9.1-15.9) / 20.3 (14.8-27.4) / 25.2 (17.9-34.6) GW in 2026-2028 vs 17 / 25 / 27 in v4.2; 2026 = equal mix of meters 11.4, PJM peaks scaled 12.7, region sum 12.0; PJM 4.9 / 6.7 / 7.5, ERCOT 1.6 / 3.8 / 4.8, PJM share 41% to 30%; cross-checks STEO ~7, BNEF record ~10, Sightline ~12. Model v4.3: power binds in 99% of 2026 runs (gap +8.2), 2027 a coin flip (gap -1.0; P chips 57%, weighted 50%), 2028 86% (-9.4); energized 13.5 / 28.6 / 32.1; chips waiting 8.2 / 7.0 / 0 (5-7 GW of 2026 is the install pipeline); idle power end-2028 2.6 GW (P90 24.5) vs 12.1. Cases re-anchored (government pace in its own GW, ERCOT pause 2027 only, Gerstner = 25 GW); WS8, WS9, racks, trackers and binding map re-run. Doc supply section, main tab (new 2026-12-12 change section, 3 charts) in |
| 12 | US share of global AI chips (us_share 75% / 72% / 69%, one of the least-sourced inputs): Census arrivals vs global shipments, campuses outside the US (Gulf, Europe, Asia), export licenses, cloud-region data | new section | done 2026-12-12: Epoch AI chip imports (customs data, 16 destinations): US share of chip power, world less China's own chips, 60.8% (2024), 71.8% (2025), 78.6% (H1 2026) [F, Epoch]; WS12 US share 76.5% (74.0-78.8) / 73.7% (70.0-76.9) / 69.5% (64.4-74.0) / 67.5% / 65.4% (2026-2030) vs 75 / 72 / 69 / 67 / 65 in v4.3; 2027-2028 from the WS4c buyer mix (mix +1.7 / +2.0 points, moves abroad -2.7 / -4.7, ex-US acceleration -1.5 / -4.0); non-US chips 6.9 / 10.9 / 14.1 GW. Model v4.4: US chips 22.2 / 28.9 / 29.4 GW; gap +8.7 / -0.3 / -9.1; P(chips bind) 1% / 52% / 86% (weighted 1% / 45% / 82.5%); chips waiting 8.7 / 8.2 / 0; idle power end-2028 1.1 GW (P90 22.7). Cases us_share_v4_3 (gives v4.3 again), china_reopens (2028 -10.7, 90%), ex_us_surge (-11.6, 92%), chips_follow_power. Racks, optics, trackers and binding map re-run (2027 US power headroom 0.2 GW; optics ban case 1.6 GW, P 60%; FT-900 line about $96B a month). Doc supply section, main tab (new change section, 3 charts, signposts, CIO key) in |
| 13 | AI share of new US data-center power (ai_share 85-89%) and the install-lag credit: tenant mix in utility filings and Epoch sites, colocation vs self-build, crypto-to-AI conversions | new section | done 2026-12-12: AI share from non-AI energy growth (LBNL 2025 update, CC BY 4.0: conventional servers +1.2 TWh a year on its reference path, +4.5 in 2018-2024; IEA; IDC 2Q26 non-accelerated units +16.7% for agentic CPU fleets, k 1.9-2.2% of AI adds): non-AI 1.44 GW a year (1.04-1.97); AI share in the model 89.6% / 93.6% / 94.5% (2026-2028) vs 85 / 88 / 89 in v4.4. JLL tenant mix (hyperscalers 59%, neoclouds 11%, AI 7%, other 23%) is the jll_mix case (82-85%), not the base: its other 23% would be ~11 GW a year, several times what non-AI servers can use. Epoch frontier campuses are a floor (33-38% of new power). Install lag 3.3 months (2026) and 3.65 (from 2027), centered credit 1.9 / 3.9 / 2.7 GW (AI). Reuse 1.3 / 1.4 / 1.6 / 2.0 / 2.2 GW (2026 named mine conversions: Core Scientific 0.33, IREN 0.23, Galaxy Helios I 0.17, TeraWulf 0.10, Riot 0.04). Model v4.5: power for AI 16.1 / 31.9 / 41.6 GW; gap +6.1 / -3.0 / -12.1; P(chips bind) 5% / 69% / 92% (weighted 4% / 62% / 89%); 2027 bridge -0.3, share -1.9, lag -0.6, reuse -0.2; chips waiting 6.1 / 3.0 GW (~$140B at end-2026); idle power end-2028 9.4 GW (P90 32.8; ~$105-140B). Cases v4_4_power_side (gives v4.4 again), ws13_share_only / lag_only / reuse_only, jll_mix (2027 48%), lbnl_cpu_flat (76%), nonai_at_2018_2024_pace (66%), lag_2m (58%). Racks headroom 3.0 GW (cooling P 4%), tracker lines ($96B / $104B a month), binding map re-run; labor and optics unchanged. Doc supply section, main tab (new change section, 3 charts, signposts, conviction) in |
| 14 | 2028 money by buyer: Q4 2026 capex guides (28 Jan - 4 Feb 2027), Oracle and neocloud funding, lab revenue; refresh WS4c and the chip model | new section | waits for the 4 Feb 2027 guides |
| 15 | Facility power per accelerator: the model's 1.9 x chip-TDP basis and its provisioning factor (prov). Rack and pod power by product (GB200/GB300 NVL72, Vera Rubin, Kyber, AMD Helios, TPU pods, Trainium UltraServers), network, storage and CPU outside the rack, design PUE at AI sites, power capping and smoothing; site checks (named campuses with chip counts and MW) | new section | open |
| 16 | On-site power that turns to backup when the grid arrives (bridge-to-grid double count) and on-site derates: named bridge projects, their grid dates, equipment moved or kept | new section | open |
| 17 | Who carries idle chips and idle power (credit view): tenants, developers, neoclouds and lenders by site; lease terms, take-or-pay, project debt and ABS; what the 2028 idle-power path means for spreads | new section | open |

After 0-11: deepen where a number in the doc is weakest (one source, or wide
range), and fold changed inputs into the model (v4.5 since 2026-12-12).

## Notes for later workstreams

- WS3 correction (found in WS4c, 2026-12-11): WS3 priced all 2027 ASIC HBM at
  the HBM4 rate, so its ASIC dollar figures are too high (ASIC IT cost rise from
  HBM price about 9%, not 21.5%; extra 2027 spend from HBM price about $55B, not
  $81B). Its GB and GW ceilings are right. The doc's WS3 section needs a note.
- Nvidia CEO: Jensen Huang resigned as CEO and director on 2026-11-11 (8-K,
  announced 2026-11-12; shares -13% that day; CFO Colette Kress interim; Harvey
  C. Jones named first chair). The board reinstated him as President, CEO and
  director on 2026-11-23; an 8-K of 2026-12-09 cut his salary to $1 through
  FY28. Congressional scrutiny over chips that reached China (classified House
  Intelligence interview 2026-12-10). Sources are search results only (SEC 403;
  nvidianews, techcrunch and yahoo hosts not reachable) [F, secondary]. Leave
  personal-life reports out of the doc.

- api.census.gov is allowed but now needs an API key in a `key` query
  parameter, which the network-secret form cannot add. We use the keyless FT-900
  Excel releases on www.census.gov instead (`supply/census_imports/fetch_ft900.sh`).
  HS6-by-country detail needs the key: the user would add CENSUS_API_KEY as an
  environment variable, and a new session picks it up.
- News sites outside the allowlist cannot be opened (WebFetch fails too). Prefer
  allowed hosts: www.tomshardware.com, www.trendforce.com, www.sec.gov,
  investor.nvidia.com, investor.tsmc.com, newsletter.semianalysis.com,
  www.datacenterdynamics.com, www.utilitydive.com.

## Resume

Scheduled task `trig_01RVT7paAaMJta7xs3gsuT3J` ("Supply-chain deep dive:
resume every 5 hours") fires into this session at minute 39 every 5 hours
(UTC). When all work is done, disable it with update_trigger (enabled=false).
