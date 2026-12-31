# Book-links check (WP120), 2026-12-31

The gap model's chip-power, year-to-year and grid-on-site links at the two ends of the pair-links grid, with every line of the README run block run again at those links (`rebuild/book_links_check.py`). Commit 3ca01c9.

## Result

cp0.7_year0.5: no name changes its group at 10%; the largest move of a return is 0.10 points (Broadcom, weighted kept). cp0_go0.6: no name changes its group at 10%; the largest move of a return is 0.06 points (Broadcom, weighted kept).

## narrow: cp0.7_year0.5

Chip-power link 0.7, year-to-year link 0.5, grid-on-site link 0.09 (k = -0.784314): the base model's highest 2028 share in the pair-links grid and the narrowest spread of the gap.

- Rebuild: 112 lines run, failed [109, 110, 127], 3 passes, fixed point yes, 94 files changed, 118.0 minutes; the gap model ran twice.
- Failed line 109 (`recon/one_sided_run.py`, pass 1): run again alone: exit 1, AssertionError: ('small_sites_fiber', 'inside_view')
- Failed line 110 (`recon/two_sided_run.py`, pass 1): run again alone: exit 1, AssertionError: ('inside_view', '2026')
- Failed line 127 (`docgen/gen_summary_report.py`, pass 1): run again alone: exit 1, AssertionError: WP98 text assumes reading B turns 2028 but never 2027
- The call: 107 of 107 numbers equal the pair-links run.
- On-time rows of the call table, as the doc shows them (commit → run): Power switched on at on-time base rates (low–high case; back-test) | 2027: 21.1 (17.6–23.7; 19.6) → 21.1 (17.6–23.7; 19.6); Chips are the limit at on-time base rates (back-test), reconciled chip mix | 2027: 15% (8%) → 9% (4%); Break-even power switched on: simple; chips the limit in half of runs | 2027: 25.1; 25.9 → 25.1; 25.9; Power switched on at on-time base rates (low–high case; back-test) | 2028: 34.0 (28.5–36.7; 33.2) → 34.0 (28.5–36.7; 33.2); Chips are the limit at on-time base rates (back-test), reconciled chip mix | 2028: 70% (68%) → 77% (75%); Break-even power switched on: simple; chips the limit in half of runs | 2028: 26.8; 27.9 → 26.9; 28.0; each share at on-time base rates stays on its side of one half.

| Name | Group (commit → run) | k0 commit | k0 run | move | kept commit | kept run | move |
|---|---|---|---|---|---|---|---|
| NRG | clears | 14.22% | 14.22% | 0.00 | 15.44% | 15.44% | 0.00 |
| Siemens Energy | clears | 10.10% | 10.10% | 0.00 | 11.34% | 11.34% | 0.00 |
| Talen | clears | 10.09% | 10.09% | 0.00 | 12.31% | 12.31% | 0.00 |
| Vistra | only if the rent lasts | 9.37% | 9.37% | 0.00 | 10.56% | 10.56% | 0.00 |
| Micron | only if the rent lasts | -0.74% | -0.81% | −0.07 | 40.64% | 40.60% | −0.04 |
| Nvidia | does not clear | 7.67% | 7.67% | 0.00 | 9.27% | 9.27% | 0.00 |
| GE Vernova | does not clear | 6.75% | 6.75% | 0.00 | 8.71% | 8.71% | 0.00 |
| Broadcom | does not clear | 6.53% | 6.53% | 0.00 | 9.65% | 9.65% | 0.00 |
| Constellation | does not clear | 6.11% | 6.11% | 0.00 | 7.03% | 7.03% | 0.00 |
| Vertiv | does not clear | 4.93% | 4.93% | 0.00 | 6.97% | 6.97% | 0.00 |

Weighted over the four worlds (k0 / kept, %):

| Name | k0 commit | k0 run | kept commit | kept run |
|---|---|---|---|---|
| NRG | 14.22 | 14.22 | 15.44 | 15.44 |
| Siemens Energy | 10.10 | 10.10 | 11.34 | 11.34 |
| Talen | 10.09 | 10.09 | 12.31 | 12.31 |
| Vistra | 9.37 | 9.37 | 10.56 | 10.56 |
| Micron | 4.46 | 4.41 | 49.24 | 49.23 |
| Nvidia | 7.93 | 7.99 | 9.85 | 9.92 |
| GE Vernova | 6.75 | 6.75 | 8.71 | 8.71 |
| Broadcom | 6.55 | 6.60 | 9.98 | 10.08 |
| Constellation | 6.11 | 6.11 | 7.03 | 7.03 |
| Vertiv | 4.60 | 4.60 | 6.72 | 6.72 |

| Number | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---|---|---|---|---|
| Gap P10–P90 width, GW | 8.7 → 7.2 | 17.0 → 13.3 | 23.9 → 16.1 | 26.7 → 22.2 | 35.5 → 32.8 |
| Idle chips, mean economic carry, $B | 17.67 → 17.49 | 36.04 → 33.43 | 28.74 → 20.86 |  |  |
| Idle power, base case mean cash cost, $B |  |  | 7.06 → 5.84 | 14.90 → 13.12 | 19.78 → 17.81 |
| Credit, expected cost (mean), $B | 17.7 → 17.5 | 36.0 → 33.4 | 39.6 → 29.8 | 48.3 → 34.4 | 57.3 → 43.2 |
| Rent pool P50, $B | 864.5 → 864.5 | 1175.3 → 1175.3 | 1176.4 → 1176.4 | 979.1 → 979.0 | 1084.1 → 1084.0 |
| Rent pool P50 with outside views, $B | 864.5 → 864.5 | 1177.2 → 1177.2 | 1234.3 → 1234.7 | 1059.4 → 1060.0 | 1185.3 → 1186.9 |
| Idle chips, outside views weighted in, mean cost, $B | 17.72 → 17.58 | 45.46 → 43.72 | 62.09 → 56.83 |  |  |
| Idle chips at year end, outside views weighted in, P50, GW | 6.0 → 6.0 | 6.8 → 6.7 | 4.1 → 3.4 |  |  |
| Idle power, outside views weighted in, mean cash cost, $B |  |  | 5.78 → 4.95 | 11.18 → 9.81 | 14.37 → 12.73 |

Idle-chip cost in 2028 by world ($B, mean): caps_arrives 26.55 → 19.33; ample_arrives 42.21 → 35.41; ample_slow 130.96 → 129.61; caps_slow 101.44 → 98.92.

At on-time base rates (mean idle-chip cost 2027 and 2028, $B; idle chips at the end of 2027, P50, GW): mid 61.66 → 61.05, 77.03 → 71.84, 12.5 → 12.4; low 77.94 → 77.85, 116.64 → 115.39, 17.2 → 17.2; high 51.11 → 49.71, 56.15 → 49.30, 9.1 → 9.1.

Odds of more than 20 GW idle, outside views weighted in: end_2028 chips above 20 GW 0.242 → 0.208; end_2028 power above 20 GW 0.159 → 0.119; end_2030 chips above 20 GW 0.335 → 0.303; end_2030 power above 20 GW 0.365 → 0.364.

Idle cost by set of weights and by world, as the report's credit table reads it ($B a year; mean (P90), chips / power; commit → run):

| Set or world | 2028 | 2030 |
|---|---|---|
| reconciled | 71.0 (164.1), 62.1 / 8.9 → 64.4 (149.1), 56.8 / 7.6 | 111.1 (266.8), 80.7 / 30.4 → 97.4 (243.6), 69.8 / 27.7 |
| inside_view | 39.6 (88.3), 28.7 / 10.8 → 29.8 (59.0), 20.9 / 9.0 | 57.3 (110.9), 14.4 / 42.9 → 43.2 (78.2), 3.0 / 40.2 |
| outside_view | 98.8 (199.6), 90.3 / 8.5 → 95.0 (185.3), 87.3 / 7.8 | 165.3 (340.2), 139.1 / 26.2 → 155.6 (316.4), 131.3 / 24.3 |
| equal_weights | 84.7 (184.3), 67.3 / 17.4 → 80.2 (173.6), 63.7 / 16.5 | 151.1 (313.2), 98.6 / 52.5 → 141.6 (294.1), 90.9 / 50.6 |
| caps_arrives | 42.0 (91.5), 26.5 / 15.4 → 33.0 (71.7), 19.3 / 13.7 | 68.8 (150.0), 13.9 / 54.9 → 55.5 (101.7), 3.1 / 52.4 |
| ample_arrives | 52.9 (119.8), 42.2 / 10.7 → 44.4 (95.4), 35.4 / 9.0 | 77.7 (189.2), 43.4 / 34.3 → 56.7 (148.7), 26.7 / 30.0 |
| ample_slow | 131.3 (224.4), 131.0 / 0.3 → 129.7 (207.3), 129.6 / 0.1 | 223.8 (391.7), 223.0 / 0.8 → 220.5 (362.8), 220.3 / 0.1 |
| caps_slow | 102.3 (191.5), 101.4 / 0.9 → 99.2 (174.5), 98.9 / 0.2 | 147.3 (300.9), 143.9 / 3.4 → 136.9 (272.8), 135.7 / 1.2 |

Guide sums that turn the call ($B): turn_2027_central 1032.8014 → 1037.8848; turn_2028_central 1212.4303 → 1358.8961; turn_2028_b 1226.7766 → 1238.4522; turn_2028_world_level 1243.6556 → 1281.9812.

Reading B (a weak guide slows the power build too; s_g 0.05, face), the guide sum at which each year turns ($B, as stored; the share's range on the $900B–1,500B grid; commit → run): 2026 none (5.56% to 6.67%) → none (2.83% to 5.94%); 2027 none (41.00% to 49.17%) → 1213.4309, crosses back (31.37% to 52.29%); 2028 1226.7766 (47.17% to 67.47%) → 1238.4522, crosses back (47.46% to 64.96%); 2029 1349.6778 (46.58% to 73.61%) → 1423.2912 (48.95% to 73.53%); 2030 1172.1837 (42.92% to 71.83%) → 1188.1818 (43.93% to 71.21%).

Reading B's 2027 by case: s_g 0.03, face: none (40.63% to 49.61%) → 1216.2622, crosses back (23.32% to 54.49%); s_g 0.03, guides_10pct_low: none (40.63% to 48.66%) → 1495.0, crosses back (38.67% to 54.49%); s_g 0.05, face: none (41.00% to 49.17%) → 1213.4309, crosses back (31.37% to 52.29%); s_g 0.05, guides_10pct_low: none (41.00% to 48.37%) → 1092.0878, crosses back (40.25% to 52.29%); s_g 0.10, face: none (41.42% to 48.34%) → none (41.44% to 48.32%); s_g 0.10, guides_10pct_low: none (41.40% to 47.87%) → none (42.56% to 48.32%); s_g 0.05, face, world level only: none (41.03% to 49.50%) → none (39.84% to 49.87%); s_g 0.05, face, at capacity needs no extra capex: none (41.00% to 47.47%) → 1215.1032, crosses back (33.07% to 53.78%).

Reading B, 2027, the stored rows ($800B–1,500B) where chips are the limit in at least half of the weighted runs: commit no sum; highest 49.59% at $800B; run $1105–1210B; highest 52.29% at $1165B.

The guide book's failed checks (commit → run): none → the turns and our points are in order.

## wide: cp0_go0.6

Chip-power link 0, year-to-year link 0.7, grid-on-site link 0.6 (k = 0.6): the base model's lowest 2028 share in the pair-links grid and one of the widest spreads of the gap.

- Rebuild: 112 lines run, failed [109, 110, 127], 3 passes, fixed point yes, 94 files changed, 115.9 minutes; the gap model ran twice.
- Failed line 109 (`recon/one_sided_run.py`, pass 1): run again alone: exit 1, AssertionError: ('small_sites_fiber', 'outside_view')
- Failed line 110 (`recon/two_sided_run.py`, pass 1): run again alone: exit 1, AssertionError: ('inside_view', '2026')
- Failed line 127 (`docgen/gen_summary_report.py`, pass 1): run again alone: exit 1, AssertionError: WP98 text assumes reading B turns 2028 but never 2027
- The call: 107 of 107 numbers equal the pair-links run.
- On-time rows of the call table, as the doc shows them (commit → run): Power switched on at on-time base rates (low–high case; back-test) | 2027: 21.1 (17.6–23.7; 19.6) → 21.0 (17.5–23.6; 19.55); Chips are the limit at on-time base rates (back-test), reconciled chip mix | 2027: 15% (8%) → 21% (14%); Break-even power switched on: simple; chips the limit in half of runs | 2027: 25.1; 25.9 → 25.1; 25.9; Power switched on at on-time base rates (low–high case; back-test) | 2028: 34.0 (28.5–36.7; 33.2) → 33.8 (28.4–36.4; 33.0); Chips are the limit at on-time base rates (back-test), reconciled chip mix | 2028: 70% (68%) → 65% (64%); Break-even power switched on: simple; chips the limit in half of runs | 2028: 26.8; 27.9 → 26.8; 27.9; each share at on-time base rates stays on its side of one half.

| Name | Group (commit → run) | k0 commit | k0 run | move | kept commit | kept run | move |
|---|---|---|---|---|---|---|---|
| NRG | clears | 14.22% | 14.22% | 0.00 | 15.44% | 15.44% | 0.00 |
| Siemens Energy | clears | 10.10% | 10.10% | 0.00 | 11.34% | 11.34% | 0.00 |
| Talen | clears | 10.09% | 10.09% | 0.00 | 12.31% | 12.31% | 0.00 |
| Vistra | only if the rent lasts | 9.37% | 9.37% | 0.00 | 10.56% | 10.56% | 0.00 |
| Micron | only if the rent lasts | -0.74% | -0.74% | 0.00 | 40.64% | 40.64% | 0.00 |
| Nvidia | does not clear | 7.67% | 7.67% | 0.00 | 9.27% | 9.27% | 0.00 |
| GE Vernova | does not clear | 6.75% | 6.75% | 0.00 | 8.71% | 8.71% | 0.00 |
| Broadcom | does not clear | 6.53% | 6.53% | 0.00 | 9.65% | 9.65% | 0.00 |
| Constellation | does not clear | 6.11% | 6.11% | 0.00 | 7.03% | 7.03% | 0.00 |
| Vertiv | does not clear | 4.93% | 4.93% | 0.00 | 6.97% | 6.98% | +0.01 |

Weighted over the four worlds (k0 / kept, %):

| Name | k0 commit | k0 run | kept commit | kept run |
|---|---|---|---|---|
| NRG | 14.22 | 14.22 | 15.44 | 15.44 |
| Siemens Energy | 10.10 | 10.10 | 11.34 | 11.34 |
| Talen | 10.09 | 10.09 | 12.31 | 12.31 |
| Vistra | 9.37 | 9.37 | 10.56 | 10.56 |
| Micron | 4.46 | 4.46 | 49.24 | 49.24 |
| Nvidia | 7.93 | 7.90 | 9.85 | 9.81 |
| GE Vernova | 6.75 | 6.75 | 8.71 | 8.71 |
| Broadcom | 6.55 | 6.51 | 9.98 | 9.92 |
| Constellation | 6.11 | 6.11 | 7.03 | 7.03 |
| Vertiv | 4.60 | 4.60 | 6.72 | 6.72 |

| Number | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---|---|---|---|---|
| Gap P10–P90 width, GW | 8.7 → 10.4 | 17.0 → 22.4 | 23.9 → 31.0 | 26.7 → 32.7 | 35.5 → 42.6 |
| Idle chips, mean economic carry, $B | 17.67 → 17.83 | 36.04 → 39.42 | 28.74 → 37.61 |  |  |
| Idle power, base case mean cash cost, $B |  |  | 7.06 → 8.42 | 14.90 → 16.69 | 19.78 → 21.68 |
| Credit, expected cost (mean), $B | 17.7 → 17.8 | 36.0 → 39.4 | 39.6 → 50.5 | 48.3 → 62.6 | 57.3 → 72.3 |
| Rent pool P50, $B | 864.5 → 864.5 | 1175.3 → 1175.3 | 1176.4 → 1176.3 | 979.1 → 979.0 | 1084.1 → 1084.0 |
| Rent pool P50 with outside views, $B | 864.5 → 864.5 | 1177.2 → 1177.2 | 1234.3 → 1233.8 | 1059.4 → 1058.5 | 1185.3 → 1183.9 |
| Idle chips, outside views weighted in, mean cost, $B | 17.72 → 17.90 | 45.46 → 47.76 | 62.09 → 68.12 |  |  |
| Idle chips at year end, outside views weighted in, P50, GW | 6.0 → 6.0 | 6.8 → 7.0 | 4.1 → 4.7 |  |  |
| Idle power, outside views weighted in, mean cash cost, $B |  |  | 5.78 → 6.81 | 11.18 → 12.63 | 14.37 → 15.98 |

Idle-chip cost in 2028 by world ($B, mean): caps_arrives 26.55 → 34.69; ample_arrives 42.21 → 50.56; ample_slow 130.96 → 132.08; caps_slow 101.44 → 104.01.

At on-time base rates (mean idle-chip cost 2027 and 2028, $B; idle chips at the end of 2027, P50, GW): mid 61.66 → 62.68, 77.03 → 82.46, 12.5 → 12.6; low 77.94 → 78.19, 116.64 → 118.60, 17.2 → 17.3; high 51.11 → 53.27, 56.15 → 63.60, 9.1 → 9.2.

Odds of more than 20 GW idle, outside views weighted in: end_2028 chips above 20 GW 0.242 → 0.276; end_2028 power above 20 GW 0.159 → 0.193; end_2030 chips above 20 GW 0.335 → 0.358; end_2030 power above 20 GW 0.365 → 0.372.

Idle cost by set of weights and by world, as the report's credit table reads it ($B a year; mean (P90), chips / power; commit → run):

| Set or world | 2028 | 2030 |
|---|---|---|
| reconciled | 71.0 (164.1), 62.1 / 8.9 → 78.6 (182.2), 68.1 / 10.5 | 111.1 (266.8), 80.7 / 30.4 → 123.2 (290.9), 89.7 / 33.5 |
| inside_view | 39.6 (88.3), 28.7 / 10.8 → 50.5 (117.7), 37.6 / 12.9 | 57.3 (110.9), 14.4 / 42.9 → 72.3 (145.3), 25.9 / 46.4 |
| outside_view | 98.8 (199.6), 90.3 / 8.5 → 103.2 (215.5), 93.7 / 9.6 | 165.3 (340.2), 139.1 / 26.2 → 173.1 (363.1), 144.6 / 28.4 |
| equal_weights | 84.7 (184.3), 67.3 / 17.4 → 89.8 (197.8), 71.4 / 18.5 | 151.1 (313.2), 98.6 / 52.5 → 159.3 (332.7), 104.6 / 54.7 |
| caps_arrives | 42.0 (91.5), 26.5 / 15.4 → 52.0 (115.8), 34.7 / 17.3 | 68.8 (150.0), 13.9 / 54.9 → 82.8 (182.5), 24.6 / 58.2 |
| ample_arrives | 52.9 (119.8), 42.2 / 10.7 → 63.3 (147.0), 50.6 / 12.7 | 77.7 (189.2), 43.4 / 34.3 → 96.2 (226.4), 57.5 / 38.7 |
| ample_slow | 131.3 (224.4), 131.0 / 0.3 → 133.1 (242.2), 132.1 / 1.0 | 223.8 (391.7), 223.0 / 0.8 → 226.0 (417.4), 224.1 / 1.9 |
| caps_slow | 102.3 (191.5), 101.4 / 0.9 → 106.0 (209.1), 104.0 / 1.9 | 147.3 (300.9), 143.9 / 3.4 → 154.3 (325.6), 148.6 / 5.7 |

Guide sums that turn the call ($B): turn_2027_central 1032.8014 → 1017.4361; turn_2028_central 1212.4303 → 1191.1637; turn_2028_b 1226.7766 → 1184.4623; turn_2028_world_level 1243.6556 → 1226.9216.

Reading B (a weak guide slows the power build too; s_g 0.05, face), the guide sum at which each year turns ($B, as stored; the share's range on the $900B–1,500B grid; commit → run): 2026 none (5.56% to 6.67%) → none (8.01% to 10.86%); 2027 none (41.00% to 49.17%) → 1018.8173 (40.49% to 57.61%); 2028 1226.7766 (47.17% to 67.47%) → 1184.4623 (44.23% to 69.50%); 2029 1349.6778 (46.58% to 73.61%) → 1194.5493 (44.91% to 73.59%); 2030 1172.1837 (42.92% to 71.83%) → 1152.3956 (42.29% to 70.99%).

Reading B's 2027 by case: s_g 0.03, face: none (40.63% to 49.61%) → 1032.4841 (39.20% to 62.48%); s_g 0.03, guides_10pct_low: none (40.63% to 48.66%) → 929.2357 (38.11% to 53.02%); s_g 0.05, face: none (41.00% to 49.17%) → 1018.8173 (40.49% to 57.61%); s_g 0.05, guides_10pct_low: none (41.00% to 48.37%) → 916.9356 (39.53% to 51.15%); s_g 0.10, face: none (41.42% to 48.34%) → 950.285 (40.93% to 51.31%); s_g 0.10, guides_10pct_low: none (41.40% to 47.87%) → none (40.58% to 48.76%); s_g 0.05, face, world level only: none (41.03% to 49.50%) → none (41.69% to 48.69%); s_g 0.05, face, at capacity needs no extra capex: none (41.00% to 47.47%) → 983.8027 (40.63% to 53.86%).

Reading B, 2027, the stored rows ($800B–1,500B) where chips are the limit in at least half of the weighted runs: commit no sum; highest 49.59% at $800B; run $800–1015B; highest 62.56% at $800B.

The guide book's failed checks (commit → run): none → none.

