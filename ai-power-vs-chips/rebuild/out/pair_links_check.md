# Pair-links check (WP119)

The gap model and the reconciliation, run again with the three links of the link check moved together: the chip-power link (cp; stored 0.3) at 0 and 0.7, the year-to-year link (year; stored 0.7) at 0.5 and 0.9, and the grid-on-site link (go; stored 0.09) at -0.3 and 0.6, in every combination that the model allows. The grid-on-site link keeps its value when the chip-power link moves. At cp 0.7, no weight gives go -0.3, so 3 runs are left out: 24 runs. Every run uses the model's own seed (20261208), so each run uses the same random numbers and a move is the effect of the links alone. Written by rebuild/pair_links_check.py; every value is in rebuild/out/pair_links_check.json.

- The stored links give the stored outputs: gap results yes, reconciliation yes (apart from the path it records).
- The 5 runs that move one link as the link check did give the link check's numbers exactly: yes.
- Shown values that hold in every run: 13 of 107 numbers; 7 of 37 in the call table.
- Largest move with one link moved, 2026-2028: a call-table share 5.35 points (Chips are the limit: base model, 2027; cp 0.7; seed noise 0.23); a call-table GW number, as shown, 0.3 GW (Power switched on (grid plus on-site load), 2028; go 0.6).
- Largest move with one link moved, 2029-2030: a call-table share 4.15 points (Chips are the limit: the model's own weights (70% base, 30% government pace), 2029; cp 0.7; seed noise 0.23); a call-table GW number, as shown, 0.3 GW (Gap: chips minus usable power, 2030; go -0.3).
- Numbers outside the seed noise with one link moved: 52 in 2026-2028, 40 in 2029-2030.
- Largest move with two links moved, 2026-2028: a call-table share 8.18 points (Chips are the limit: the model's own weights (70% base, 30% government pace), 2028; cp 0.7, year 0.5; seed noise 0.18); a call-table GW number, as shown, 0.3 GW (Gap: chips minus usable power, 2027; year 0.5, go 0.6).
- Largest move with two links moved, 2029-2030: a call-table share 5.68 points (Chips are the limit: base model, 2030; cp 0.7, year 0.9; seed noise 0.26); a call-table GW number, as shown, 0.4 GW (Gap: chips minus usable power, 2030; cp 0.7, go 0.6).
- Numbers outside the seed noise with two links moved: 55 in 2026-2028, 40 in 2029-2030.
- Largest move with three links moved, 2026-2028: a call-table share 6.77 points (Chips are the limit: the model's own weights (70% base, 30% government pace), 2028; cp 0, year 0.5, go 0.6; seed noise 0.18); a call-table GW number, as shown, 0.4 GW (Usable power for AI chips, 2028; cp 0, year 0.5, go 0.6).
- Largest move with three links moved, 2029-2030: a call-table share 4.88 points (Chips are the limit: the model's own weights (70% base, 30% government pace), 2029; cp 0, year 0.9, go 0.6; seed noise 0.23); a call-table GW number, as shown, 0.4 GW (Gap: chips minus usable power, 2030; cp 0, year 0.9, go -0.3).
- Numbers outside the seed noise with three links moved: 54 in 2026-2028, 40 in 2029-2030.
- Call-table shares that cross one half in a run: 0.
- Largest move of a share with outside views weighted in, any run: 2.80 points.
- Largest interaction of a 2026-2028 call-table share (a two-link move less the sum of its two one-link moves): 2.54 points.
- Stores that do not round from their raw value: 0.

## The range of each call-table share

Lowest and highest value over the 24 runs, as the doc shows it, the raw value at two decimals, and the run that gives it.

| Share | Year | Stored | Lowest | Run | Highest | Run | Same side of one half |
|---|---|---|---|---|---|---|---|
| base | 2026 | 6% | 3% (3.42) | cp 0.7, year 0.5 | 9% (9.18) | cp 0, year 0.9, go 0.6 | yes |
| own weights | 2026 | 4% | 2% (2.44) | cp 0.7, year 0.5 | 7.5% (7.50) | cp 0, year 0.9, go 0.6 | yes |
| reconciled | 2026 | 6% | 5% (4.93) | cp 0.7, year 0.5 | 9% (9.14) | cp 0, year 0.9, go 0.6 | yes |
| base | 2027 | 71% | 65% (65.37) | cp 0, year 0.9, go 0.6 | 77% (76.67) | cp 0.7, year 0.5 | yes |
| own weights | 2027 | 64.5% | 60% (60.31) | cp 0, go 0.6 | 68% (68.45) | year 0.5, go -0.3 | yes |
| reconciled | 2027 | 46% | 45% (44.99) | cp 0.7, year 0.5, go 0.6 | 46% (46.42) | cp 0, year 0.9, go -0.3 | yes |
| base | 2028 | 92% | 86% (85.67) | cp 0, go 0.6 | 99% (99.29) | cp 0.7, year 0.5 | yes |
| own weights | 2028 | 90% | 83% (82.98) | cp 0, go 0.6 | 98% (97.96) | cp 0.7, year 0.5 | yes |
| reconciled | 2028 | 57% | 55% (54.90) | cp 0, year 0.5, go 0.6 | 59% (58.70) | year 0.5, go -0.3 | yes |
| base | 2029 | 90% | 85% (85.24) | cp 0, year 0.9, go 0.6 | 94% (94.30) | cp 0.7, year 0.9 | yes |
| own weights | 2029 | 88% | 83% (83.36) | cp 0, year 0.9, go 0.6 | 93% (92.75) | cp 0.7, year 0.9 | yes |
| reconciled | 2029 | 58% | 57% (56.77) | cp 0, go 0.6 | 60% (59.88) | cp 0.7, year 0.9 | yes |
| base | 2030 | 83% | 79% (78.79) | cp 0, go 0.6 | 89% (88.88) | cp 0.7, year 0.9 | yes |
| own weights | 2030 | 81% | 76.5% (76.51) | cp 0, go 0.6 | 86% (86.44) | cp 0.7, year 0.9 | yes |
| reconciled | 2030 | 55% | 54% (53.77) | cp 0, go 0.6 | 56% (56.35) | cp 0.7, year 0.9 | yes |

## The 2027 and 2028 call-table shares in each run

Chips are the limit, as the doc shows it, with the move of the share's raw value from the stored links in points (0.0: less than 0.05 points).

| Run | Links moved | base 2027 | own weights 2027 | reconciled 2027 | base 2028 | own weights 2028 | reconciled 2028 |
|---|---|---|---|---|---|---|---|
| stored | 0 | 71% | 64.5% | 46% | 92% | 90% | 57% |
| cp 0 | 1 | 69% (-2.4) | 63% (-1.7) | 46% (+0.2) | 89% (-3.0) | 87% (-3.0) | 56% (-0.7) |
| year 0.5 | 1 | 71% (+0.1) | 65% (+0.1) | 46% (0.0) | 93% (+1.0) | 91% (+1.1) | 57% (+0.2) |
| go -0.3 | 1 | 76% (+5.2) | 68% (+3.9) | 46% (+0.5) | 96% (+3.4) | 94% (+3.9) | 58% (+1.5) |
| go 0.6 | 1 | 67% (-4.4) | 61% (-3.3) | 45.5% (-0.4) | 88% (-4.2) | 85% (-4.5) | 55% (-1.6) |
| year 0.9 | 1 | 71% (0.0) | 65% (0.0) | 46% (0.0) | 92% (-0.6) | 89% (-0.6) | 57% (-0.2) |
| cp 0.7 | 1 | 77% (+5.3) | 68% (+3.5) | 45.5% (-0.3) | 97% (+4.5) | 95% (+4.9) | 58% (+1.2) |
| cp 0, year 0.5 | 2 | 69% (-2.4) | 63% (-1.6) | 46% (+0.2) | 89% (-3.0) | 87% (-3.1) | 56% (-0.7) |
| cp 0, go -0.3 | 2 | 72% (+1.1) | 66% (+1.1) | 46% (+0.6) | 92.5% (+0.2) | 90% (+0.3) | 57% (+0.5) |
| cp 0, go 0.6 | 2 | 65% (-5.8) | 60% (-4.2) | 46% (-0.2) | 86% (-6.7) | 83% (-6.8) | 55% (-2.0) |
| cp 0, year 0.9 | 2 | 69% (-2.5) | 63% (-1.7) | 46% (+0.2) | 89.5% (-2.9) | 87% (-3.0) | 56% (-0.7) |
| year 0.5, go -0.3 | 2 | 76.5% (+5.2) | 68% (+3.9) | 46% (+0.5) | 97% (+4.5) | 95% (+5.2) | 59% (+1.8) |
| year 0.5, go 0.6 | 2 | 67% (-4.2) | 61% (-3.2) | 45% (-0.4) | 89% (-3.4) | 86% (-3.6) | 56% (-1.3) |
| year 0.9, go -0.3 | 2 | 76% (+5.1) | 68% (+3.9) | 46% (+0.5) | 95% (+2.7) | 93% (+3.1) | 58% (+1.3) |
| year 0.9, go 0.6 | 2 | 67% (-4.4) | 61% (-3.2) | 45.5% (-0.3) | 88% (-4.7) | 85% (-4.9) | 55% (-1.6) |
| cp 0.7, year 0.5 | 2 | 77% (+5.4) | 68% (+3.6) | 45.5% (-0.3) | 99% (+6.9) | 98% (+8.2) | 59% (+1.8) |
| cp 0.7, go 0.6 | 2 | 70% (-1.6) | 63% (-1.5) | 45% (-0.8) | 92% (-0.3) | 89% (-0.5) | 56% (-0.8) |
| cp 0.7, year 0.9 | 2 | 76% (+5.2) | 68% (+3.4) | 45.5% (-0.3) | 95% (+2.8) | 93% (+3.0) | 58% (+0.8) |
| cp 0, year 0.5, go -0.3 | 3 | 72.5% (+1.3) | 66% (+1.2) | 46% (+0.6) | 92.5% (+0.1) | 90% (+0.3) | 57% (+0.5) |
| cp 0, year 0.5, go 0.6 | 3 | 65.5% (-5.7) | 60% (-4.2) | 46% (-0.2) | 86% (-6.7) | 83% (-6.8) | 55% (-2.0) |
| cp 0, year 0.9, go -0.3 | 3 | 72% (+1.2) | 66% (+1.1) | 46% (+0.6) | 93% (+0.2) | 90% (+0.4) | 57% (+0.5) |
| cp 0, year 0.9, go 0.6 | 3 | 65% (-5.9) | 60% (-4.2) | 46% (-0.1) | 86% (-6.6) | 83% (-6.7) | 55% (-2.0) |
| cp 0.7, year 0.5, go 0.6 | 3 | 70% (-1.4) | 63% (-1.4) | 45% (-0.8) | 95% (+2.3) | 92% (+2.3) | 57% (-0.2) |
| cp 0.7, year 0.9, go 0.6 | 3 | 69.5% (-1.8) | 63% (-1.6) | 45% (-0.7) | 90.5% (-1.8) | 88% (-2.1) | 56% (-1.1) |

## The 2029 and 2030 call-table shares in each run

Chips are the limit, as the doc shows it, with the move of the share's raw value from the stored links in points (0.0: less than 0.05 points).

| Run | Links moved | base 2029 | own weights 2029 | reconciled 2029 | base 2030 | own weights 2030 | reconciled 2030 |
|---|---|---|---|---|---|---|---|
| stored | 0 | 90% | 88% | 58% | 83% | 81% | 55% |
| cp 0 | 1 | 87.5% (-2.5) | 86% (-2.5) | 58% (-0.7) | 81% (-2.1) | 79% (-2.0) | 55% (-0.4) |
| year 0.5 | 1 | 91% (+0.5) | 89% (+0.6) | 59% (+0.2) | 83% (-0.1) | 81% (-0.1) | 55% (+0.1) |
| go -0.3 | 1 | 92% (+2.1) | 90.5% (+2.3) | 59% (+1.0) | 85.5% (+2.3) | 83% (+2.3) | 56% (+0.9) |
| go 0.6 | 1 | 87.5% (-2.5) | 86% (-2.7) | 57% (-1.1) | 81% (-2.6) | 78% (-2.6) | 54% (-1.0) |
| year 0.9 | 1 | 90% (0.0) | 88% (0.0) | 58% (0.0) | 84% (+0.8) | 82% (+0.8) | 55% (+0.2) |
| cp 0.7 | 1 | 94% (+4.0) | 92% (+4.2) | 60% (+1.3) | 87% (+3.6) | 84% (+3.5) | 56% (+0.8) |
| cp 0, year 0.5 | 2 | 88% (-1.8) | 86% (-1.8) | 58% (-0.5) | 81.5% (-1.7) | 79% (-1.7) | 55% (-0.3) |
| cp 0, go -0.3 | 2 | 89% (-0.6) | 88% (-0.6) | 59% (+0.2) | 83% (-0.1) | 81% (0.0) | 55% (+0.3) |
| cp 0, go 0.6 | 2 | 85% (-4.8) | 83% (-4.8) | 57% (-1.6) | 79% (-4.4) | 76.5% (-4.3) | 54% (-1.3) |
| cp 0, year 0.9 | 2 | 87% (-2.6) | 86% (-2.7) | 58% (-0.7) | 81% (-1.9) | 79% (-1.8) | 55% (-0.3) |
| year 0.5, go -0.3 | 2 | 93% (+2.8) | 91% (+2.9) | 60% (+1.2) | 86% (+2.5) | 83% (+2.5) | 56% (+0.9) |
| year 0.5, go 0.6 | 2 | 88% (-2.2) | 86% (-2.3) | 57% (-1.0) | 80% (-2.9) | 78% (-2.9) | 54% (-0.9) |
| year 0.9, go -0.3 | 2 | 92% (+2.1) | 90.5% (+2.2) | 59% (+1.0) | 86% (+3.0) | 84% (+3.0) | 56% (+1.1) |
| year 0.9, go 0.6 | 2 | 87.5% (-2.5) | 86% (-2.6) | 57% (-1.0) | 81.5% (-1.7) | 79% (-1.8) | 54% (-0.8) |
| cp 0.7, year 0.5 | 2 | 94% (+4.1) | 93% (+4.3) | 60% (+1.3) | 86% (+2.5) | 83% (+2.4) | 56% (+0.5) |
| cp 0.7, go 0.6 | 2 | 91% (+0.9) | 89% (+0.9) | 58% (-0.2) | 83% (+0.2) | 81% (+0.1) | 54.5% (-0.5) |
| cp 0.7, year 0.9 | 2 | 94% (+4.3) | 93% (+4.5) | 60% (+1.5) | 89% (+5.7) | 86% (+5.6) | 56% (+1.3) |
| cp 0, year 0.5, go -0.3 | 3 | 90% (+0.2) | 88.5% (+0.3) | 59% (+0.4) | 84% (+0.5) | 81% (+0.6) | 55.5% (+0.5) |
| cp 0, year 0.5, go 0.6 | 3 | 86% (-4.2) | 84% (-4.3) | 57% (-1.5) | 79% (-4.2) | 77% (-4.2) | 54% (-1.2) |
| cp 0, year 0.9, go -0.3 | 3 | 89% (-0.8) | 87.5% (-0.8) | 58.5% (+0.1) | 83% (-0.1) | 81% (0.0) | 55% (+0.4) |
| cp 0, year 0.9, go 0.6 | 3 | 85% (-4.8) | 83% (-4.9) | 57% (-1.6) | 79% (-4.0) | 77% (-4.0) | 54% (-1.2) |
| cp 0.7, year 0.5, go 0.6 | 3 | 91% (+1.1) | 89% (+1.0) | 58% (-0.1) | 82% (-0.9) | 80% (-1.0) | 54% (-0.7) |
| cp 0.7, year 0.9, go 0.6 | 3 | 91% (+1.3) | 89.5% (+1.3) | 58% (0.0) | 85.5% (+2.3) | 83% (+2.1) | 55% (-0.1) |

## The 2027 and 2028 call-table GW numbers in each run

As the doc shows it, with the difference from the shown value at the stored links in GW.

| Run | Chips that can fill US sites 2027 | Power switched on 2027 | Usable power for AI chips 2027 | Gap 2027 | Chips that can fill US sites 2028 | Power switched on 2028 | Usable power for AI chips 2028 | Gap 2028 | Break-even power switched on 2027 | Break-even power switched on 2028 |
|---|---|---|---|---|---|---|---|---|---|---|
| stored | 28.6 | 28.8 | 32.1 | -3.6 | 29.1 | 39.8 | 41.4 | -12.2 | 25.9 | 27.9 |
| cp 0 | 28.6 (0.0) | 28.8 (0.0) | 32.1 (0.0) | -3.6 (0.0) | 29.1 (0.0) | 39.8 (0.0) | 41.4 (0.0) | -12.2 (0.0) | 25.9 (0.0) | 27.9 (0.0) |
| year 0.5 | 28.6 (0.0) | 28.8 (0.0) | 32.1 (0.0) | -3.5 (+0.1) | 29.1 (0.0) | 39.8 (0.0) | 41.3 (-0.1) | -12.2 (0.0) | 25.9 (0.0) | 27.9 (0.0) |
| go -0.3 | 28.6 (0.0) | 28.9 (+0.1) | 32.3 (+0.2) | -3.7 (-0.1) | 29.1 (0.0) | 40.0 (+0.2) | 41.6 (+0.2) | -12.5 (-0.3) | 25.9 (0.0) | 27.9 (0.0) |
| go 0.6 | 28.6 (0.0) | 28.6 (-0.2) | 31.9 (-0.2) | -3.4 (+0.2) | 29.1 (0.0) | 39.5 (-0.3) | 41.1 (-0.3) | -11.9 (+0.3) | 25.9 (0.0) | 27.9 (0.0) |
| year 0.9 | 28.6 (0.0) | 28.8 (0.0) | 32.2 (+0.1) | -3.6 (0.0) | 29.1 (0.0) | 39.8 (0.0) | 41.4 (0.0) | -12.3 (-0.1) | 25.9 (0.0) | 27.9 (0.0) |
| cp 0.7 | 28.6 (0.0) | 28.8 (0.0) | 32.1 (0.0) | -3.5 (+0.1) | 29.1 (0.0) | 39.8 (0.0) | 41.3 (-0.1) | -12.2 (0.0) | 25.9 (0.0) | 27.9 (0.0) |
| cp 0, year 0.5 | 28.6 (0.0) | 28.8 (0.0) | 32.1 (0.0) | -3.6 (0.0) | 29.1 (0.0) | 39.8 (0.0) | 41.3 (-0.1) | -12.2 (0.0) | 25.9 (0.0) | 27.9 (0.0) |
| cp 0, go -0.3 | 28.6 (0.0) | 28.9 (+0.1) | 32.3 (+0.2) | -3.7 (-0.1) | 29.1 (0.0) | 40.0 (+0.2) | 41.6 (+0.2) | -12.5 (-0.3) | 25.9 (0.0) | 27.9 (0.0) |
| cp 0, go 0.6 | 28.6 (0.0) | 28.6 (-0.2) | 31.9 (-0.2) | -3.4 (+0.2) | 29.1 (0.0) | 39.5 (-0.3) | 41.1 (-0.3) | -11.9 (+0.3) | 25.9 (0.0) | 27.9 (0.0) |
| cp 0, year 0.9 | 28.6 (0.0) | 28.8 (0.0) | 32.2 (+0.1) | -3.6 (0.0) | 29.1 (0.0) | 39.8 (0.0) | 41.4 (0.0) | -12.3 (-0.1) | 25.9 (0.0) | 27.9 (0.0) |
| year 0.5, go -0.3 | 28.6 (0.0) | 28.9 (+0.1) | 32.3 (+0.2) | -3.7 (-0.1) | 29.1 (0.0) | 40.0 (+0.2) | 41.6 (+0.2) | -12.4 (-0.2) | 25.9 (0.0) | 27.9 (0.0) |
| year 0.5, go 0.6 | 28.6 (0.0) | 28.6 (-0.2) | 31.9 (-0.2) | -3.3 (+0.3) | 29.1 (0.0) | 39.5 (-0.3) | 41.1 (-0.3) | -11.9 (+0.3) | 25.9 (0.0) | 28.0 (+0.1) |
| year 0.9, go -0.3 | 28.6 (0.0) | 28.9 (+0.1) | 32.3 (+0.2) | -3.7 (-0.1) | 29.1 (0.0) | 40.0 (+0.2) | 41.6 (+0.2) | -12.5 (-0.3) | 25.9 (0.0) | 27.9 (0.0) |
| year 0.9, go 0.6 | 28.6 (0.0) | 28.6 (-0.2) | 32.0 (-0.1) | -3.4 (+0.2) | 29.1 (0.0) | 39.6 (-0.2) | 41.1 (-0.3) | -11.9 (+0.3) | 25.9 (0.0) | 28.0 (+0.1) |
| cp 0.7, year 0.5 | 28.6 (0.0) | 28.8 (0.0) | 32.1 (0.0) | -3.5 (+0.1) | 29.1 (0.0) | 39.8 (0.0) | 41.3 (-0.1) | -12.1 (+0.1) | 25.9 (0.0) | 28.0 (+0.1) |
| cp 0.7, go 0.6 | 28.6 (0.0) | 28.6 (-0.2) | 31.9 (-0.2) | -3.3 (+0.3) | 29.1 (0.0) | 39.5 (-0.3) | 41.1 (-0.3) | -11.9 (+0.3) | 25.9 (0.0) | 28.0 (+0.1) |
| cp 0.7, year 0.9 | 28.6 (0.0) | 28.8 (0.0) | 32.1 (0.0) | -3.5 (+0.1) | 29.1 (0.0) | 39.8 (0.0) | 41.3 (-0.1) | -12.2 (0.0) | 25.9 (0.0) | 27.9 (0.0) |
| cp 0, year 0.5, go -0.3 | 28.6 (0.0) | 28.9 (+0.1) | 32.3 (+0.2) | -3.7 (-0.1) | 29.1 (0.0) | 40.0 (+0.2) | 41.6 (+0.2) | -12.5 (-0.3) | 25.9 (0.0) | 27.9 (0.0) |
| cp 0, year 0.5, go 0.6 | 28.6 (0.0) | 28.6 (-0.2) | 31.9 (-0.2) | -3.3 (+0.3) | 29.1 (0.0) | 39.5 (-0.3) | 41.0 (-0.4) | -11.9 (+0.3) | 25.9 (0.0) | 28.0 (+0.1) |
| cp 0, year 0.9, go -0.3 | 28.6 (0.0) | 28.9 (+0.1) | 32.3 (+0.2) | -3.7 (-0.1) | 29.1 (0.0) | 40.0 (+0.2) | 41.6 (+0.2) | -12.5 (-0.3) | 25.9 (0.0) | 27.9 (0.0) |
| cp 0, year 0.9, go 0.6 | 28.6 (0.0) | 28.6 (-0.2) | 32.0 (-0.1) | -3.4 (+0.2) | 29.1 (0.0) | 39.6 (-0.2) | 41.1 (-0.3) | -12.0 (+0.2) | 25.9 (0.0) | 28.0 (+0.1) |
| cp 0.7, year 0.5, go 0.6 | 28.6 (0.0) | 28.6 (-0.2) | 31.9 (-0.2) | -3.3 (+0.3) | 29.1 (0.0) | 39.5 (-0.3) | 41.0 (-0.4) | -11.9 (+0.3) | 25.9 (0.0) | 28.0 (+0.1) |
| cp 0.7, year 0.9, go 0.6 | 28.6 (0.0) | 28.6 (-0.2) | 31.9 (-0.2) | -3.3 (+0.3) | 29.1 (0.0) | 39.5 (-0.3) | 41.1 (-0.3) | -11.9 (+0.3) | 25.9 (0.0) | 28.0 (+0.1) |

## The links each run implies

From the model's own lines (see rebuild/link_check.md): k is the weight of the grid score's own part in the on-site score; b is the 2028 chip score's lean on the chip score, min(rho28 / year-to-year link, 0.99), with rho28 = 0.517.

| Run | Year-to-year link | Chip-power link | Grid with on-site | k | b (2028 chip) | 2028 chip with power |
|---|---|---|---|---|---|---|
| stored | 0.7 | 0.3 | 0.090 | 0.000 | 0.739 | 0.222 |
| cp 0 | 0.7 | 0 | 0.090 | 0.090 | 0.739 | 0.000 |
| year 0.5 | 0.5 | 0.3 | 0.090 | 0.000 | 0.990 (cap) | 0.297 |
| go -0.3 | 0.7 | 0.3 | -0.300 | -0.429 | 0.739 | 0.222 |
| go 0.6 | 0.7 | 0.3 | 0.600 | 0.560 | 0.739 | 0.222 |
| year 0.9 | 0.9 | 0.3 | 0.090 | 0.000 | 0.574 | 0.172 |
| cp 0.7 | 0.7 | 0.7 | 0.090 | -0.784 | 0.739 | 0.517 |
| cp 0, year 0.5 | 0.5 | 0 | 0.090 | 0.090 | 0.990 (cap) | 0.000 |
| cp 0, go -0.3 | 0.7 | 0 | -0.300 | -0.300 | 0.739 | 0.000 |
| cp 0, go 0.6 | 0.7 | 0 | 0.600 | 0.600 | 0.739 | 0.000 |
| cp 0, year 0.9 | 0.9 | 0 | 0.090 | 0.090 | 0.574 | 0.000 |
| year 0.5, go -0.3 | 0.5 | 0.3 | -0.300 | -0.429 | 0.990 (cap) | 0.297 |
| year 0.5, go 0.6 | 0.5 | 0.3 | 0.600 | 0.560 | 0.990 (cap) | 0.297 |
| year 0.9, go -0.3 | 0.9 | 0.3 | -0.300 | -0.429 | 0.574 | 0.172 |
| year 0.9, go 0.6 | 0.9 | 0.3 | 0.600 | 0.560 | 0.574 | 0.172 |
| cp 0.7, year 0.5 | 0.5 | 0.7 | 0.090 | -0.784 | 0.990 (cap) | 0.693 |
| cp 0.7, go 0.6 | 0.7 | 0.7 | 0.600 | 0.216 | 0.739 | 0.517 |
| cp 0.7, year 0.9 | 0.9 | 0.7 | 0.090 | -0.784 | 0.574 | 0.402 |
| cp 0, year 0.5, go -0.3 | 0.5 | 0 | -0.300 | -0.300 | 0.990 (cap) | 0.000 |
| cp 0, year 0.5, go 0.6 | 0.5 | 0 | 0.600 | 0.600 | 0.990 (cap) | 0.000 |
| cp 0, year 0.9, go -0.3 | 0.9 | 0 | -0.300 | -0.300 | 0.574 | 0.000 |
| cp 0, year 0.9, go 0.6 | 0.9 | 0 | 0.600 | 0.600 | 0.574 | 0.000 |
| cp 0.7, year 0.5, go 0.6 | 0.5 | 0.7 | 0.600 | 0.216 | 0.990 (cap) | 0.693 |
| cp 0.7, year 0.9, go 0.6 | 0.9 | 0.7 | 0.600 | 0.216 | 0.574 | 0.402 |

## Every number read

Largest move in any run with one, two and three links moved; a star marks a move larger than the seed noise. "Read" says whether the move is of the raw value (the script's own unrounded result) or of the stored value.

| Group | Number | Year | Stored shows | Read | Seed noise | One link | Two links | Three links | Holds |
|---|---|---|---|---|---|---|---|---|---|
| call table | Chips that can fill US sites | 2026 | 22.3 | raw | 0.01 | 0.00 | 0.00 | 0.00 | yes |
| call table | Power switched on (grid plus on-site load) | 2026 | 14.7 | raw | 0.02 | 0.03 * | 0.04 * | 0.04 * | yes |
| call table | Usable power for AI chips | 2026 | 16.2 | stored | 0.00 | 0.00 | 0.10 * | 0.10 * | no |
| call table | Gap: chips minus usable power | 2026 | 6.1 | stored | 0.00 | 0.00 | 0.10 * | 0.00 | no |
| call table | Chips are the limit: base model | 2026 | 6% | raw | 0.07 | 1.83 * | 3.07 * | 3.57 * | no |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2026 | 4% | raw | 0.05 | 1.63 * | 2.80 * | 3.27 * | no |
| call table | Chips are the limit: outside views weighted in | 2026 | 6% | raw | 0.05 | 1.36 * | 2.39 * | 2.80 * | no |
| call table | Chips that can fill US sites | 2027 | 28.6 | raw | 0.02 | 0.01 | 0.01 | 0.01 | yes |
| call table | Power switched on (grid plus on-site load) | 2027 | 28.8 | raw | 0.06 | 0.17 * | 0.19 * | 0.19 * | no |
| call table | Usable power for AI chips | 2027 | 32.1 | stored | 0.00 | 0.20 * | 0.20 * | 0.20 * | no |
| call table | Gap: chips minus usable power | 2027 | -3.6 | stored | 0.10 | 0.20 * | 0.30 * | 0.30 * | no |
| call table | Chips are the limit: base model | 2027 | 71% | raw | 0.23 | 5.35 * | 5.84 * | 5.86 * | no |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2027 | 64.5% | raw | 0.27 | 3.88 * | 4.23 * | 4.23 * | no |
| call table | Chips are the limit: outside views weighted in | 2027 | 46% | raw | 0.12 | 0.51 * | 0.79 * | 0.82 * | no |
| call table | Chips that can fill US sites | 2028 | 29.1 | raw | 0.03 | 0.01 | 0.01 | 0.01 | yes |
| call table | Power switched on (grid plus on-site load) | 2028 | 39.8 | raw | 0.06 | 0.28 * | 0.29 * | 0.29 * | no |
| call table | Usable power for AI chips | 2028 | 41.4 | stored | 0.10 | 0.30 * | 0.30 * | 0.40 * | no |
| call table | Gap: chips minus usable power | 2028 | -12.2 | stored | 0.00 | 0.30 * | 0.30 * | 0.30 * | no |
| call table | Chips are the limit: base model | 2028 | 92% | raw | 0.18 | 4.46 * | 6.93 * | 6.66 * | no |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2028 | 90% | raw | 0.18 | 4.91 * | 8.18 * | 6.77 * | no |
| call table | Chips are the limit: outside views weighted in | 2028 | 57% | raw | 0.10 | 1.57 * | 1.97 * | 1.98 * | no |
| call table | Chips that can fill US sites | 2029 | 30.6 | raw | 0.04 | 0.03 | 0.03 | 0.03 | yes |
| call table | Power switched on (grid plus on-site load) | 2029 | 43.4 | raw | 0.10 | 0.17 * | 0.18 * | 0.20 * | no |
| call table | Usable power for AI chips | 2029 | 43.8 | stored | 0.10 | 0.20 * | 0.20 * | 0.20 * | no |
| call table | Gap: chips minus usable power | 2029 | -13.1 | stored | 0.10 | 0.20 * | 0.30 * | 0.30 * | no |
| call table | Chips are the limit: base model | 2029 | 90% | raw | 0.21 | 3.98 * | 4.77 * | 4.77 * | no |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2029 | 88% | raw | 0.23 | 4.15 * | 4.85 * | 4.88 * | no |
| call table | Chips are the limit: outside views weighted in | 2029 | 58% | raw | 0.09 | 1.29 * | 1.64 * | 1.62 * | no |
| call table | Chips that can fill US sites | 2030 | 32.5 | raw | 0.09 | 0.06 | 0.06 | 0.06 | yes |
| call table | Power switched on (grid plus on-site load) | 2030 | 45.4 | raw | 0.08 | 0.22 * | 0.26 * | 0.24 * | no |
| call table | Usable power for AI chips | 2030 | 45.7 | stored | 0.10 | 0.20 * | 0.30 * | 0.20 * | no |
| call table | Gap: chips minus usable power | 2030 | -12.9 | stored | 0.00 | 0.30 * | 0.40 * | 0.40 * | no |
| call table | Chips are the limit: base model | 2030 | 83% | raw | 0.26 | 3.56 * | 5.68 * | 4.25 * | no |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2030 | 81% | raw | 0.25 | 3.45 * | 5.62 * | 4.16 * | no |
| call table | Chips are the limit: outside views weighted in | 2030 | 55% | raw | 0.10 | 0.96 * | 1.32 * | 1.21 * | no |
| call table | Break-even power switched on: chips the limit in half of runs | 2027 | 25.9 | stored | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| call table | Break-even power switched on: chips the limit in half of runs | 2028 | 27.9 | stored | 0.00 | 0.00 | 0.10 * | 0.10 * | no |
| ranges | Chips that can fill US sites, P10 | 2026 | 20.4 | stored | 0.10 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Chips that can fill US sites, P90 | 2026 | 24.3 | stored | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Power switched on (grid plus on-site load), P10 | 2026 | 11.6 | stored | 0.00 | 0.30 * | 0.40 * | 0.30 * | no |
| ranges | Power switched on (grid plus on-site load), P90 | 2026 | 18.8 | stored | 0.10 | 0.40 * | 0.40 * | 0.40 * | no |
| ranges | Usable power for AI chips, P10 | 2026 | 12.4 | stored | 0.10 | 0.50 * | 0.50 * | 0.50 * | no |
| ranges | Usable power for AI chips, P90 | 2026 | 21.1 | stored | 0.10 | 0.50 * | 0.70 * | 0.70 * | no |
| ranges | Gap: chips minus usable power, P10 | 2026 | 1.3 | stored | 0.00 | 0.60 * | 0.90 * | 1.10 * | no |
| ranges | Gap: chips minus usable power, P90 | 2026 | 10.0 | stored | 0.10 | 0.70 * | 0.80 * | 0.90 * | no |
| other blends | Chips are the limit: outside view | 2026 | 8% | raw | 0.04 | 1.06 * | 1.92 * | 2.26 * | no |
| other blends | Chips are the limit: equal weights | 2026 | 14% | raw | 0.10 | 0.84 * | 1.55 * | 1.85 * | no |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2026 | 8% | stored | 0.10 | 1.30 * | 2.30 * | 2.70 * | no |
| four worlds | Chips are the limit: Money is ample, power arrives | 2026 | 8% | stored | 0.10 | 1.30 * | 2.30 * | 2.70 * | no |
| four worlds | Chips are the limit: Money is ample, power is slow | 2026 | 3.5% | stored | 0.10 | 1.40 * | 2.50 * | 2.90 * | no |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2026 | 3.5% | stored | 0.10 | 1.40 * | 2.50 * | 2.90 * | no |
| ranges | Chips that can fill US sites, P10 | 2027 | 24.8 | stored | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Chips that can fill US sites, P90 | 2027 | 32.7 | stored | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Power switched on (grid plus on-site load), P10 | 2027 | 21.9 | stored | 0.10 | 1.40 * | 1.40 * | 1.40 * | no |
| ranges | Power switched on (grid plus on-site load), P90 | 2027 | 37.4 | stored | 0.10 | 1.50 * | 1.60 * | 1.50 * | no |
| ranges | Usable power for AI chips, P10 | 2027 | 24.3 | stored | 0.10 | 1.60 * | 1.60 * | 1.70 * | no |
| ranges | Usable power for AI chips, P90 | 2027 | 41.8 | stored | 0.10 | 1.80 * | 1.90 * | 2.00 * | no |
| ranges | Gap: chips minus usable power, P10 | 2027 | -12.8 | stored | 0.10 | 1.80 * | 2.80 * | 2.90 * | no |
| ranges | Gap: chips minus usable power, P90 | 2027 | 4.2 | stored | 0.10 | 1.80 * | 2.60 * | 2.60 * | no |
| other blends | Chips are the limit: outside view | 2027 | 31% | raw | 0.07 | 2.93 * | 2.95 * | 2.91 * | no |
| other blends | Chips are the limit: equal weights | 2027 | 48% | raw | 0.08 | 0.46 * | 0.49 * | 0.52 * | no |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2027 | 67% | stored | 0.20 | 3.40 * | 3.80 * | 3.80 * | no |
| four worlds | Chips are the limit: Money is ample, power arrives | 2027 | 56% | stored | 0.30 | 1.50 * | 1.60 * | 1.50 * | no |
| four worlds | Chips are the limit: Money is ample, power is slow | 2027 | 11% | stored | 0.20 | 4.10 * | 4.90 * | 4.90 * | no |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2027 | 18% | stored | 0.20 | 4.50 * | 4.60 * | 4.60 * | no |
| ranges | Chips that can fill US sites, P10 | 2028 | 23.1 | stored | 0.10 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Chips that can fill US sites, P90 | 2028 | 35.9 | stored | 0.10 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Power switched on (grid plus on-site load), P10 | 2028 | 29.6 | stored | 0.10 | 2.10 * | 2.10 * | 2.20 * | no |
| ranges | Power switched on (grid plus on-site load), P90 | 2028 | 52.4 | stored | 0.10 | 2.40 * | 2.50 * | 2.50 * | no |
| ranges | Usable power for AI chips, P10 | 2028 | 30.8 | stored | 0.10 | 2.20 * | 2.20 * | 2.20 * | no |
| ranges | Usable power for AI chips, P90 | 2028 | 54.4 | stored | 0.10 | 2.40 * | 2.50 * | 2.50 * | no |
| ranges | Gap: chips minus usable power, P10 | 2028 | -25.1 | stored | 0.10 | 2.40 * | 3.90 * | 3.70 * | no |
| ranges | Gap: chips minus usable power, P90 | 2028 | -1.2 | stored | 0.10 | 2.30 * | 3.90 * | 3.40 * | no |
| other blends | Chips are the limit: outside view | 2028 | 35% | raw | 0.06 | 1.06 * | 1.36 * | 1.15 * | no |
| other blends | Chips are the limit: equal weights | 2028 | 54% | raw | 0.07 | 0.82 * | 0.98 * | 0.86 * | no |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2028 | 90% | stored | 0.20 | 4.60 * | 7.90 * | 6.30 * | no |
| four worlds | Chips are the limit: Money is ample, power arrives | 2028 | 67% | stored | 0.20 | 3.20 * | 3.80 * | 3.60 * | no |
| four worlds | Chips are the limit: Money is ample, power is slow | 2028 | 5% | stored | 0.10 | 2.70 * | 4.00 * | 4.00 * | no |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2028 | 22% | stored | 0.10 | 4.10 * | 8.50 * | 3.70 * | no |
| ranges | Chips that can fill US sites, P10 | 2029 | 22.1 | stored | 0.10 | 0.50 * | 0.50 * | 0.50 * | no |
| ranges | Chips that can fill US sites, P90 | 2029 | 41.3 | stored | 0.10 | 0.70 * | 0.70 * | 0.70 * | no |
| ranges | Power switched on (grid plus on-site load), P10 | 2029 | 33.3 | stored | 0.10 | 1.80 * | 1.90 * | 1.90 * | no |
| ranges | Power switched on (grid plus on-site load), P90 | 2029 | 55.7 | stored | 0.10 | 2.10 * | 2.20 * | 2.10 * | no |
| ranges | Usable power for AI chips, P10 | 2029 | 33.6 | stored | 0.00 | 1.70 * | 1.90 * | 1.90 * | no |
| ranges | Usable power for AI chips, P90 | 2029 | 56.4 | stored | 0.20 | 2.00 * | 2.10 * | 2.00 * | no |
| ranges | Gap: chips minus usable power, P10 | 2029 | -26.7 | stored | 0.10 | 2.30 * | 3.10 * | 3.00 * | no |
| ranges | Gap: chips minus usable power, P90 | 2029 | -0.0 | stored | 0.10 | 2.30 * | 2.90 * | 2.90 * | no |
| other blends | Chips are the limit: outside view | 2029 | 38% | raw | 0.06 | 0.76 * | 0.94 * | 0.94 * | no |
| other blends | Chips are the limit: equal weights | 2029 | 56% | raw | 0.06 | 0.61 * | 0.83 * | 0.81 * | no |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2029 | 89% | stored | 0.20 | 3.90 * | 4.50 * | 4.50 * | no |
| four worlds | Chips are the limit: Money is ample, power arrives | 2029 | 68% | stored | 0.30 | 2.60 * | 3.20 * | 3.00 * | no |
| four worlds | Chips are the limit: Money is ample, power is slow | 2029 | 9% | stored | 0.20 | 3.00 * | 3.60 * | 3.20 * | no |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2029 | 28% | stored | 0.40 | 2.00 * | 2.10 * | 1.90 * | no |
| ranges | Chips that can fill US sites, P10 | 2030 | 21.8 | stored | 0.00 | 0.70 * | 0.70 * | 0.70 * | no |
| ranges | Chips that can fill US sites, P90 | 2030 | 47.2 | stored | 0.10 | 1.30 * | 1.30 * | 1.30 * | no |
| ranges | Power switched on (grid plus on-site load), P10 | 2030 | 33.8 | stored | 0.10 | 2.10 * | 2.20 * | 2.20 * | no |
| ranges | Power switched on (grid plus on-site load), P90 | 2030 | 59.8 | stored | 0.10 | 2.30 * | 2.50 * | 2.40 * | no |
| ranges | Usable power for AI chips, P10 | 2030 | 32.9 | stored | 0.00 | 2.20 * | 2.90 * | 2.90 * | no |
| ranges | Usable power for AI chips, P90 | 2030 | 62.2 | stored | 0.20 | 2.70 * | 4.10 * | 4.10 * | no |
| ranges | Gap: chips minus usable power, P10 | 2030 | -31.0 | stored | 0.10 | 2.40 * | 4.50 * | 4.80 * | no |
| ranges | Gap: chips minus usable power, P90 | 2030 | 4.5 | stored | 0.10 | 2.50 * | 3.80 * | 3.00 * | no |
| other blends | Chips are the limit: outside view | 2030 | 38% | raw | 0.10 | 0.96 * | 1.54 * | 1.43 * | no |
| other blends | Chips are the limit: equal weights | 2030 | 53.5% | raw | 0.06 | 0.56 * | 0.64 * | 0.62 * | no |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2030 | 81.5% | stored | 0.20 | 3.20 * | 5.20 * | 3.80 * | no |
| four worlds | Chips are the limit: Money is ample, power arrives | 2030 | 62% | stored | 0.10 | 1.50 * | 2.30 * | 1.90 * | no |
| four worlds | Chips are the limit: Money is ample, power is slow | 2030 | 13% | stored | 0.20 | 2.60 * | 4.40 * | 2.80 * | no |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2030 | 29% | stored | 0.20 | 1.70 * | 2.70 * | 1.90 * | no |
