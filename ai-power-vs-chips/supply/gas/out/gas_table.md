# Natural gas for US AI data-center power, 2026-2030 (WP32)

Bcf a day, year average, more than in 2025; P50 (P10-P90). Written by supply/gas/build_gas.py.

| | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---:|---:|---:|---:|---:|
| AI halls energized since 2026, average load (GW) | 5.5 (4.1-7.2) | 21.2 (16.6-25.8) | 41.9 (34.5-49.6) | 63.2 (52.4-75.2) | 84.9 (68.8-103.4) |
| ... share on on-site power | 18% | 24% | 29% | 32% | 33% |
| On-site heat rate (MMBtu/MWh) | 9.50 | 9.37 | 9.19 | 9.26 | 9.31 |
| Gas, on-site plants | 0.22 (0.13-0.35) | 1.08 (0.65-1.70) | 2.57 (1.54-4.03) | 4.33 (2.69-6.64) | 6.06 (3.86-9.19) |
| Gas, grid power for AI halls | 0.44 (0.30-0.62) | 1.56 (1.10-2.13) | 2.87 (2.00-3.92) | 4.15 (2.87-5.70) | 5.47 (3.76-7.62) |
| Gas, total | 0.67 (0.48-0.91) | 2.71 (2.02-3.47) | 5.57 (4.32-6.99) | 8.66 (6.78-10.87) | 11.77 (9.08-15.00) |
| Grid energy for AI halls, growth (TWh) | - | 100 (74-127) | 117 (80-154) | 114 (75-156) | 118 (73-173) |

EIA, December 2026 outlook [F]: dry gas output +4.8 Bcf/d in 2026 and +5.5 in 2027; LNG exports +2.6 and +1.5; power burn 35.8, 37.5 and 37.5 Bcf/d (2025-2027); electricity sales +96.7 TWh in 2026 and +53.7 in 2027 (commercial +58.5 and +36.2); Henry Hub 3.66, 3.55 and 3.02.

2027 checks: AI gas grows 2.03 (1.52-2.59) Bcf/d, 37 (28-47)% of EIA's growth in dry output; grid energy for AI halls grows 100 (74-127) TWh against EIA's +53.7 TWh for all sales.

2030: ours 11.77 (9.08-15.00) Bcf/d against the outside median 5.15 (2.29 (1.76-2.91)x):

| Outside view | 2030, Bcf/d | Ours / theirs | P(ours above their high) |
|---|---:|---:|---:|
| Goldman Sachs | 3.3 (3.3-5.5) | 3.57 (2.75-4.55) | 100% |
| S&P Global Ratings | 4.5 (3.0-6.0) | 2.62 (2.02-3.33) | 100% |
| PwC | 5.8 (5.2-8.0) | 2.03 (1.57-2.59) | 97% |
| RBC Capital Markets | 6.1 (6.0-7.0) | 1.93 (1.49-2.46) | 99% |

Named on-site projects by region (GW energized in the year, P50; gas at full output, Bcf/d):

| Region | 2027 GW | 2027 Bcf/d | 2028 GW | 2028 Bcf/d | Gas supply |
|---|---:|---:|---:|---:|---|
| Texas | 4.00 | 0.80 | 5.47 | 1.02 | Ample: Permian output 27.6 -> 33.2 Bcf/d 2025-2027 (EIA); Waha negative on 118 of the first 131 days of 2026; 29.7 of the 44.9 Bcf/d of 2026-2027 pipeline additions start in Texas; Energy Transfer serves a Texas behind-the-meter site at 380,000 MMBtu/d |
| Southwest (NM, AZ) | 0.80 | 0.13 | 1.40 | 0.23 | Short until late 2029: Arizona's interstate pipelines are fully subscribed; the Transwestern / Desert Southwest expansion (1.5, upsized to up to 2.3 Bcf/d) is due in Q4 2029; Project Jupiter moved to 2029 for lack of pipeline capacity |
| Appalachia (PA, WV, OH) | 0.95 | 0.21 | 2.90 | 0.54 | Ample at the wellhead: Appalachian output 37.9 Bcf/d in 2027 (EIA), held back by takeaway, so local plants buy cheap gas; laterals needed |
| Southeast (MS, TN) | 1.19 | 0.26 | 1.80 | 0.37 | Served by interstate lines from the Gulf (Transco, Tennessee Gas, Texas Eastern); Transco adds 1.6 Bcf/d in 2027 (Virginia to Alabama); no shortage found |
| Mountain (UT, WY) | 1.45 | 0.29 | 2.59 | 0.50 | Wyoming sites sit on local supply; Utah depends on Kern River and in-state lines; not checked |
| Not located | 4.46 | 0.85 | 8.32 | 1.64 | Rows with no single site |

Jupiter test [I]: the model carries 0.8 GW (2027) and 1.4 GW (2028) of Bloom nameplate at Project Jupiter, the only named on-site project in a gas-short region. If it slips to 2029, on-site load falls 0.57-0.68 GW in 2027 and 0.97-1.19 GW in 2028; 2027 power on goes from 28.8 to 28.1-28.2 GW, above the 25.1 GW break-even.

