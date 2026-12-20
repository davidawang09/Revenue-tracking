# Link check (WP116)

The gap model and the reconciliation, run again with other values of the links between the gap model's draws, one link at a time: the chip-power link (stored 0.3) at 0, 0.15, 0.5, 0.7; the year-to-year link (stored 0.7) at 0.5, 0.9; and the grid-on-site link (stored 0.09, through the chip draw alone) at -0.3, 0, 0.3, 0.6. Two more runs set the chip-power link at 0.5 and 0.7 with the grid-on-site link held at 0.09, to split its two effects. Every run uses the model's own seed (20261208), so each run uses the same random numbers and a move is the effect of the link alone. Written by rebuild/link_check.py; every value is in rebuild/out/link_check.json. Column keys: cp = chip-power link, year = year-to-year link, go = grid-on-site link.

- The stored links give the stored outputs: gap results yes, reconciliation yes (apart from the path it records).
- Shown values that hold in every run: 15 of 107 numbers; 9 of 37 in the call table.
- Largest move, chip-power link: a call-table share 2.29 points (Chips are the limit: the model's own weights (70% base, 30% government pace), 2028); a call-table GW number 0.30 GW (Gap: chips minus usable power, 2027).
- Largest move, year-to-year link: a call-table share 1.08 points (Chips are the limit: the model's own weights (70% base, 30% government pace), 2028); a call-table GW number 0.10 GW (Usable power for AI chips, 2027).
- Largest move, grid-on-site link: a call-table share 5.18 points (Chips are the limit: base model, 2027); a call-table GW number 0.30 GW (Usable power for AI chips, 2028).
- Largest move, chip-power link, grid-on-site link held: a call-table share 5.35 points (Chips are the limit: base model, 2027); a call-table GW number 0.10 GW (Gap: chips minus usable power, 2027).
- Call-table shares that cross one half in a run: 0.
- Largest move of a share with outside views weighted in, any run: 1.57 points.
- Stores that do not round from their raw value: 0.

## The links each run implies

From the model's own lines: the grid and on-site scores correlate at cp^2 + (1 - cp^2) x k, where k is the weight of the grid score's own part in the on-site score (0 as stored). The 2028 chip score leans on the chip score by b = min(rho28 / year-to-year link, 0.99), with rho28 = 0.517 (model/results/chip_inputs_v4.json). Its link to the 2027 chip score is b x the year-to-year link, and its link to the 2028 power scores is b x the chip-power link. At a year-to-year link below rho28 / 0.99, b is at its cap and the 2027-2028 chip link falls below rho28.

| Run | Year-to-year link | Chip-power link | k | Grid with on-site | b (2028 chip) | 2027-2028 chip link | 2028 chip with power |
|---|---|---|---|---|---|---|---|
| stored | 0.7 | 0.3 | 0.000 | 0.090 | 0.739 | 0.517 | 0.222 |
| cp 0 | 0.7 | 0 | 0.000 | 0.000 | 0.739 | 0.517 | 0.000 |
| cp 0.15 | 0.7 | 0.15 | 0.000 | 0.023 | 0.739 | 0.517 | 0.111 |
| cp 0.5 | 0.7 | 0.5 | 0.000 | 0.250 | 0.739 | 0.517 | 0.369 |
| cp 0.7 | 0.7 | 0.7 | 0.000 | 0.490 | 0.739 | 0.517 | 0.517 |
| year 0.5 | 0.5 | 0.3 | 0.000 | 0.090 | 0.990 (cap) | 0.495 | 0.297 |
| year 0.9 | 0.9 | 0.3 | 0.000 | 0.090 | 0.574 | 0.517 | 0.172 |
| go -0.3 | 0.7 | 0.3 | -0.429 | -0.300 | 0.739 | 0.517 | 0.222 |
| go 0 | 0.7 | 0.3 | -0.099 | 0.000 | 0.739 | 0.517 | 0.222 |
| go 0.3 | 0.7 | 0.3 | 0.231 | 0.300 | 0.739 | 0.517 | 0.222 |
| go 0.6 | 0.7 | 0.3 | 0.560 | 0.600 | 0.739 | 0.517 | 0.222 |
| cp 0.5, go held | 0.7 | 0.5 | -0.213 | 0.090 | 0.739 | 0.517 | 0.369 |
| cp 0.7, go held | 0.7 | 0.7 | -0.784 | 0.090 | 0.739 | 0.517 | 0.517 |

## Two effects of the chip-power link

A stronger chip-power link narrows the gap, because chips and power then move together. It also links the grid and on-site scores to each other (at the square of the link), and that widens power. The held runs keep the second effect out. P90 less P10 and the medians (P50), in GW, from the shown values; the base model's shares from the raw values, at one decimal.

| Run | Grid with on-site | 2027 power on, P90 less P10 | 2027 gap, P90 less P10 | 2027 power on, P50 | 2027 gap, P50 | 2028 power on, P90 less P10 | 2028 gap, P90 less P10 | Base model 2027 | Base model 2028 |
|---|---|---|---|---|---|---|---|---|---|
| stored | 0.090 | 15.5 | 17.0 | 28.8 | -3.6 | 22.8 | 23.9 | 71.2% | 92.4% |
| cp 0 | 0.000 | 15.0 | 18.7 | 28.8 | -3.6 | 22.0 | 26.0 | 69.5% | 90.1% |
| cp 0.15 | 0.023 | 15.2 | 17.7 | 28.8 | -3.6 | 22.2 | 24.8 | 70.5% | 91.4% |
| cp 0.5 | 0.250 | 16.5 | 16.6 | 28.8 | -3.5 | 24.4 | 23.4 | 71.5% | 93.0% |
| cp 0.7 | 0.490 | 17.8 | 16.7 | 28.7 | -3.3 | 26.5 | 23.8 | 70.8% | 93.0% |
| cp 0.5, go held | 0.090 | 15.6 | 15.4 | 28.8 | -3.5 | 22.8 | 21.7 | 73.5% | 94.5% |
| cp 0.7, go held | 0.090 | 15.5 | 13.5 | 28.8 | -3.5 | 22.9 | 19.3 | 76.6% | 96.8% |
| go -0.3 | -0.300 | 12.9 | 13.8 | 28.9 | -3.7 | 18.6 | 19.7 | 76.4% | 95.8% |
| go 0 | 0.000 | 15.0 | 16.3 | 28.8 | -3.6 | 21.9 | 23.0 | 72.3% | 93.1% |
| go 0.3 | 0.300 | 16.8 | 18.5 | 28.7 | -3.5 | 24.8 | 25.8 | 69.2% | 90.5% |
| go 0.6 | 0.600 | 18.4 | 20.4 | 28.6 | -3.4 | 27.3 | 28.4 | 66.8% | 88.1% |
| year 0.5 | 0.090 | 15.6 | 16.9 | 28.8 | -3.5 | 22.8 | 22.9 | 71.4% | 93.3% |
| year 0.9 | 0.090 | 15.4 | 17.2 | 28.8 | -3.6 | 22.8 | 24.5 | 71.2% | 91.7% |

## The call-table shares: the chip-power and year-to-year links

Chips are the limit, as the doc shows it, with the move from the stored links in points.

| Share | Year | stored | cp 0 | cp 0.15 | cp 0.5 | cp 0.7 | year 0.5 | year 0.9 |
|---|---|---|---|---|---|---|---|---|
| base | 2026 | 6% | 7% (+1.1) | 6% (+0.5) | 5% (-0.3) | 5% (-0.3) | 5% (-0.4) | 6% (+0.4) |
| own weights | 2026 | 4% | 5% (+1.0) | 5% (+0.4) | 4% (-0.3) | 4% (-0.3) | 4% (-0.3) | 5% (+0.4) |
| reconciled | 2026 | 6% | 7% (+0.8) | 7% (+0.3) | 6% (-0.2) | 6% (-0.3) | 6% (-0.3) | 7% (+0.3) |
| base | 2027 | 71% | 69.5% (-1.7) | 70.5% (-0.7) | 71.5% (+0.3) | 71% (-0.4) | 71% (+0.1) | 71% (-0.0) |
| own weights | 2027 | 64.5% | 63% (-1.1) | 64% (-0.4) | 65% (+0.0) | 64% (-0.7) | 65% (+0.1) | 65% (+0.0) |
| reconciled | 2027 | 46% | 46% (+0.3) | 46% (+0.2) | 45.5% (-0.3) | 45% (-0.7) | 46% (-0.0) | 46% (+0.0) |
| base | 2028 | 92% | 90% (-2.2) | 91% (-1.0) | 93% (+0.7) | 93% (+0.7) | 93% (+1.0) | 92% (-0.6) |
| own weights | 2028 | 90% | 87.5% (-2.3) | 89% (-1.0) | 90% (+0.7) | 90% (+0.5) | 91% (+1.1) | 89% (-0.6) |
| reconciled | 2028 | 57% | 56% (-0.5) | 57% (-0.2) | 57% (-0.1) | 56.5% (-0.4) | 57% (+0.2) | 57% (-0.2) |
| base | 2029 | 90% | 88% (-2.1) | 89% (-1.0) | 91% (+1.0) | 92% (+1.6) | 91% (+0.5) | 90% (+0.0) |
| own weights | 2029 | 88% | 86% (-2.1) | 87% (-1.0) | 89% (+1.0) | 90% (+1.6) | 89% (+0.6) | 88% (+0.0) |
| reconciled | 2029 | 58% | 58% (-0.5) | 58% (-0.2) | 59% (+0.2) | 58.5% (+0.1) | 59% (+0.2) | 58% (+0.0) |
| base | 2030 | 83% | 82% (-1.6) | 82.5% (-0.7) | 84% (+0.6) | 84% (+0.9) | 83% (-0.1) | 84% (+0.8) |
| own weights | 2030 | 81% | 79% (-1.6) | 80% (-0.7) | 81% (+0.6) | 81.5% (+0.7) | 81% (-0.1) | 82% (+0.8) |
| reconciled | 2030 | 55% | 55% (-0.3) | 55% (-0.1) | 55% (-0.0) | 55% (-0.3) | 55% (+0.1) | 55% (+0.2) |

## The call-table shares: the grid-on-site link and the held runs

Chips are the limit, as the doc shows it, with the move from the stored links in points.

| Share | Year | stored | go -0.3 | go 0 | go 0.3 | go 0.6 | cp 0.5, go held | cp 0.7, go held |
|---|---|---|---|---|---|---|---|---|
| base | 2026 | 6% | 4% (-1.4) | 5% (-0.3) | 6% (+0.7) | 7% (+1.8) | 5% (-0.9) | 4% (-1.8) |
| own weights | 2026 | 4% | 3% (-1.2) | 4% (-0.3) | 5% (+0.7) | 6% (+1.6) | 3.5% (-0.8) | 3% (-1.5) |
| reconciled | 2026 | 6% | 5% (-0.9) | 6% (-0.2) | 7% (+0.5) | 8% (+1.4) | 6% (-0.6) | 5% (-1.2) |
| base | 2027 | 71% | 76% (+5.2) | 72% (+1.0) | 69% (-2.0) | 67% (-4.4) | 73.5% (+2.2) | 77% (+5.3) |
| own weights | 2027 | 64.5% | 68% (+3.9) | 65% (+0.8) | 63% (-1.5) | 61% (-3.3) | 66% (+1.5) | 68% (+3.5) |
| reconciled | 2027 | 46% | 46% (+0.5) | 46% (+0.1) | 46% (-0.2) | 45.5% (-0.4) | 46% (-0.1) | 45.5% (-0.3) |
| base | 2028 | 92% | 96% (+3.4) | 93% (+0.8) | 90.5% (-1.8) | 88% (-4.2) | 94.5% (+2.1) | 97% (+4.5) |
| own weights | 2028 | 90% | 94% (+3.9) | 91% (+0.9) | 88% (-2.0) | 85% (-4.5) | 92% (+2.3) | 95% (+4.9) |
| reconciled | 2028 | 57% | 58% (+1.5) | 57% (+0.3) | 56% (-0.7) | 55% (-1.6) | 57% (+0.5) | 58% (+1.2) |
| base | 2029 | 90% | 92% (+2.1) | 90.5% (+0.5) | 89% (-1.1) | 87.5% (-2.5) | 92% (+1.9) | 94% (+4.0) |
| own weights | 2029 | 88% | 90.5% (+2.3) | 89% (+0.5) | 87% (-1.1) | 86% (-2.7) | 90% (+2.0) | 92% (+4.2) |
| reconciled | 2029 | 58% | 59% (+1.0) | 59% (+0.2) | 58% (-0.5) | 57% (-1.1) | 59% (+0.6) | 60% (+1.3) |
| base | 2030 | 83% | 85.5% (+2.3) | 84% (+0.5) | 82% (-1.1) | 81% (-2.6) | 85% (+1.6) | 87% (+3.6) |
| own weights | 2030 | 81% | 83% (+2.3) | 81% (+0.5) | 80% (-1.1) | 78% (-2.6) | 82% (+1.6) | 84% (+3.5) |
| reconciled | 2030 | 55% | 56% (+0.9) | 55% (+0.2) | 55% (-0.4) | 54% (-1.0) | 55% (+0.3) | 56% (+0.8) |

## The call-table GW numbers: the chip-power and year-to-year links

As the doc shows it, with the move from the stored links in GW.

| Number | Year | stored | cp 0 | cp 0.15 | cp 0.5 | cp 0.7 | year 0.5 | year 0.9 |
|---|---|---|---|---|---|---|---|---|
| Chips that can fill US sites | 2026 | 22.3 | 22.3 (+0.00) | 22.3 (+0.00) | 22.3 (+0.00) | 22.3 (+0.00) | 22.3 (+0.00) | 22.3 (+0.00) |
| Power switched on (grid plus on-site load) | 2026 | 14.7 | 14.7 (+0.00) | 14.7 (+0.00) | 14.7 (-0.02) | 14.7 (-0.03) | 14.7 (-0.00) | 14.7 (+0.00) |
| Usable power for AI chips | 2026 | 16.2 | 16.2 (+0.00) | 16.2 (+0.00) | 16.2 (+0.00) | 16.2 (+0.00) | 16.2 (+0.00) | 16.2 (+0.00) |
| Gap: chips minus usable power | 2026 | 6.1 | 6.1 (+0.00) | 6.1 (+0.00) | 6.1 (+0.00) | 6.1 (+0.00) | 6.1 (+0.00) | 6.1 (+0.00) |
| Chips that can fill US sites | 2027 | 28.6 | 28.6 (+0.00) | 28.6 (+0.00) | 28.6 (+0.00) | 28.6 (+0.00) | 28.6 (-0.01) | 28.6 (+0.00) |
| Power switched on (grid plus on-site load) | 2027 | 28.8 | 28.8 (+0.02) | 28.8 (+0.02) | 28.8 (-0.05) | 28.7 (-0.13) | 28.8 (-0.01) | 28.8 (+0.01) |
| Usable power for AI chips | 2027 | 32.1 | 32.2 (+0.10) | 32.2 (+0.10) | 32.1 (+0.00) | 32.0 (-0.10) | 32.1 (+0.00) | 32.2 (+0.10) |
| Gap: chips minus usable power | 2027 | -3.6 | -3.6 (+0.00) | -3.6 (+0.00) | -3.5 (+0.10) | -3.3 (+0.30) | -3.5 (+0.10) | -3.6 (+0.00) |
| Chips that can fill US sites | 2028 | 29.1 | 29.1 (+0.00) | 29.1 (+0.00) | 29.1 (+0.00) | 29.1 (+0.00) | 29.1 (+0.00) | 29.1 (+0.01) |
| Power switched on (grid plus on-site load) | 2028 | 39.8 | 39.8 (+0.06) | 39.8 (+0.04) | 39.7 (-0.09) | 39.6 (-0.20) | 39.8 (-0.02) | 39.8 (+0.04) |
| Usable power for AI chips | 2028 | 41.4 | 41.4 (+0.00) | 41.4 (+0.00) | 41.3 (-0.10) | 41.1 (-0.30) | 41.3 (-0.10) | 41.4 (+0.00) |
| Gap: chips minus usable power | 2028 | -12.2 | -12.3 (-0.10) | -12.3 (-0.10) | -12.1 (+0.10) | -12.0 (+0.20) | -12.2 (+0.00) | -12.3 (-0.10) |
| Chips that can fill US sites | 2029 | 30.6 | 30.6 (+0.00) | 30.6 (+0.00) | 30.6 (+0.00) | 30.6 (+0.00) | 30.6 (-0.03) | 30.6 (+0.02) |
| Power switched on (grid plus on-site load) | 2029 | 43.4 | 43.4 (+0.04) | 43.4 (+0.03) | 43.3 (-0.04) | 43.2 (-0.14) | 43.4 (-0.01) | 43.4 (+0.03) |
| Usable power for AI chips | 2029 | 43.8 | 43.9 (+0.10) | 43.8 (+0.00) | 43.8 (+0.00) | 43.7 (-0.10) | 43.8 (+0.00) | 43.8 (+0.00) |
| Gap: chips minus usable power | 2029 | -13.1 | -13.1 (+0.00) | -13.1 (+0.00) | -13.0 (+0.10) | -12.8 (+0.30) | -13.1 (+0.00) | -13.1 (+0.00) |
| Chips that can fill US sites | 2030 | 32.5 | 32.5 (+0.00) | 32.5 (+0.00) | 32.5 (+0.00) | 32.5 (+0.00) | 32.5 (-0.06) | 32.5 (+0.02) |
| Power switched on (grid plus on-site load) | 2030 | 45.4 | 45.5 (+0.06) | 45.4 (+0.03) | 45.3 (-0.06) | 45.2 (-0.17) | 45.4 (-0.04) | 45.5 (+0.05) |
| Usable power for AI chips | 2030 | 45.7 | 45.8 (+0.10) | 45.7 (+0.00) | 45.7 (+0.00) | 45.6 (-0.10) | 45.7 (+0.00) | 45.8 (+0.10) |
| Gap: chips minus usable power | 2030 | -12.9 | -13.0 (-0.10) | -13.0 (-0.10) | -12.8 (+0.10) | -12.6 (+0.30) | -12.9 (+0.00) | -13.0 (-0.10) |
| Break-even power switched on: chips the limit in half of runs | 2027 | 25.9 | 25.9 (+0.00) | 25.9 (+0.00) | 25.9 (+0.00) | 25.9 (+0.00) | 25.9 (+0.00) | 25.9 (+0.00) |
| Break-even power switched on: chips the limit in half of runs | 2028 | 27.9 | 27.9 (+0.00) | 27.9 (+0.00) | 27.9 (+0.00) | 28.0 (+0.10) | 27.9 (+0.00) | 27.9 (+0.00) |

## The call-table GW numbers: the grid-on-site link and the held runs

As the doc shows it, with the move from the stored links in GW.

| Number | Year | stored | go -0.3 | go 0 | go 0.3 | go 0.6 | cp 0.5, go held | cp 0.7, go held |
|---|---|---|---|---|---|---|---|---|
| Chips that can fill US sites | 2026 | 22.3 | 22.3 (+0.00) | 22.3 (+0.00) | 22.3 (+0.00) | 22.3 (+0.00) | 22.3 (+0.00) | 22.3 (+0.00) |
| Power switched on (grid plus on-site load) | 2026 | 14.7 | 14.7 (+0.01) | 14.7 (+0.00) | 14.7 (-0.01) | 14.7 (-0.03) | 14.7 (-0.01) | 14.7 (-0.01) |
| Usable power for AI chips | 2026 | 16.2 | 16.2 (+0.00) | 16.2 (+0.00) | 16.2 (+0.00) | 16.2 (+0.00) | 16.2 (+0.00) | 16.2 (+0.00) |
| Gap: chips minus usable power | 2026 | 6.1 | 6.1 (+0.00) | 6.1 (+0.00) | 6.1 (+0.00) | 6.1 (+0.00) | 6.1 (+0.00) | 6.1 (+0.00) |
| Chips that can fill US sites | 2027 | 28.6 | 28.6 (+0.00) | 28.6 (+0.00) | 28.6 (+0.00) | 28.6 (+0.00) | 28.6 (+0.00) | 28.6 (+0.00) |
| Power switched on (grid plus on-site load) | 2027 | 28.8 | 28.9 (+0.13) | 28.8 (+0.03) | 28.7 (-0.06) | 28.6 (-0.17) | 28.8 (+0.01) | 28.8 (-0.01) |
| Usable power for AI chips | 2027 | 32.1 | 32.3 (+0.20) | 32.2 (+0.10) | 32.1 (+0.00) | 31.9 (-0.20) | 32.1 (+0.00) | 32.1 (+0.00) |
| Gap: chips minus usable power | 2027 | -3.6 | -3.7 (-0.10) | -3.6 (+0.00) | -3.5 (+0.10) | -3.4 (+0.20) | -3.5 (+0.10) | -3.5 (+0.10) |
| Chips that can fill US sites | 2028 | 29.1 | 29.1 (+0.00) | 29.1 (+0.00) | 29.1 (+0.00) | 29.1 (+0.00) | 29.1 (+0.00) | 29.1 (+0.00) |
| Power switched on (grid plus on-site load) | 2028 | 39.8 | 40.0 (+0.23) | 39.8 (+0.05) | 39.7 (-0.11) | 39.5 (-0.28) | 39.8 (-0.00) | 39.8 (-0.02) |
| Usable power for AI chips | 2028 | 41.4 | 41.6 (+0.20) | 41.4 (+0.00) | 41.2 (-0.20) | 41.1 (-0.30) | 41.4 (+0.00) | 41.3 (-0.10) |
| Gap: chips minus usable power | 2028 | -12.2 | -12.5 (-0.30) | -12.3 (-0.10) | -12.1 (+0.10) | -11.9 (+0.30) | -12.2 (+0.00) | -12.2 (+0.00) |
| Chips that can fill US sites | 2029 | 30.6 | 30.6 (+0.00) | 30.6 (+0.00) | 30.6 (+0.00) | 30.6 (+0.00) | 30.6 (+0.00) | 30.6 (+0.00) |
| Power switched on (grid plus on-site load) | 2029 | 43.4 | 43.5 (+0.12) | 43.4 (+0.03) | 43.3 (-0.06) | 43.2 (-0.17) | 43.4 (+0.01) | 43.3 (-0.03) |
| Usable power for AI chips | 2029 | 43.8 | 43.9 (+0.10) | 43.8 (+0.00) | 43.7 (-0.10) | 43.6 (-0.20) | 43.8 (+0.00) | 43.8 (+0.00) |
| Gap: chips minus usable power | 2029 | -13.1 | -13.2 (-0.10) | -13.1 (+0.00) | -13.0 (+0.10) | -12.9 (+0.20) | -13.0 (+0.10) | -13.0 (+0.10) |
| Chips that can fill US sites | 2030 | 32.5 | 32.5 (+0.00) | 32.5 (+0.00) | 32.5 (+0.00) | 32.5 (+0.00) | 32.5 (+0.00) | 32.5 (+0.00) |
| Power switched on (grid plus on-site load) | 2030 | 45.4 | 45.6 (+0.16) | 45.4 (+0.04) | 45.3 (-0.09) | 45.2 (-0.22) | 45.4 (+0.01) | 45.4 (+0.01) |
| Usable power for AI chips | 2030 | 45.7 | 45.9 (+0.20) | 45.7 (+0.00) | 45.6 (-0.10) | 45.5 (-0.20) | 45.7 (+0.00) | 45.7 (+0.00) |
| Gap: chips minus usable power | 2030 | -12.9 | -13.2 (-0.30) | -13.0 (-0.10) | -12.8 (+0.10) | -12.6 (+0.30) | -12.9 (+0.00) | -12.8 (+0.10) |
| Break-even power switched on: chips the limit in half of runs | 2027 | 25.9 | 25.9 (+0.00) | 25.9 (+0.00) | 25.9 (+0.00) | 25.9 (+0.00) | 25.9 (+0.00) | 25.9 (+0.00) |
| Break-even power switched on: chips the limit in half of runs | 2028 | 27.9 | 27.9 (+0.00) | 27.9 (+0.00) | 27.9 (+0.00) | 27.9 (+0.00) | 27.9 (+0.00) | 27.9 (+0.00) |

## Every number read

Largest move in any run of each family; "read" says whether the move is of the raw value (the script's own unrounded result) or of the stored value.

| Group | Number | Year | Stored shows | Read | Chip-power link | Year-to-year link | Grid-on-site link | Chip-power link, grid-on-site held | Holds |
|---|---|---|---|---|---|---|---|---|---|
| call table | Chips that can fill US sites | 2026 | 22.3 | raw | 0.00 GW | 0.00 GW | 0.00 GW | 0.00 GW | yes |
| call table | Power switched on (grid plus on-site load) | 2026 | 14.7 | raw | 0.03 GW | 0.00 GW | 0.03 GW | 0.01 GW | yes |
| call table | Usable power for AI chips | 2026 | 16.2 | stored | 0.00 GW | 0.00 GW | 0.00 GW | 0.00 GW | yes |
| call table | Gap: chips minus usable power | 2026 | 6.1 | stored | 0.00 GW | 0.00 GW | 0.00 GW | 0.00 GW | yes |
| call table | Chips are the limit: base model | 2026 | 6% | raw | 1.12 points | 0.43 points | 1.81 points | 1.83 points | no |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2026 | 4% | raw | 0.97 points | 0.36 points | 1.63 points | 1.52 points | no |
| call table | Chips are the limit: outside views weighted in | 2026 | 6% | raw | 0.81 points | 0.29 points | 1.36 points | 1.22 points | no |
| call table | Chips that can fill US sites | 2027 | 28.6 | raw | 0.00 GW | 0.01 GW | 0.00 GW | 0.00 GW | yes |
| call table | Power switched on (grid plus on-site load) | 2027 | 28.8 | raw | 0.13 GW | 0.01 GW | 0.17 GW | 0.01 GW | no |
| call table | Usable power for AI chips | 2027 | 32.1 | stored | 0.10 GW | 0.10 GW | 0.20 GW | 0.00 GW | no |
| call table | Gap: chips minus usable power | 2027 | -3.6 | stored | 0.30 GW | 0.10 GW | 0.20 GW | 0.10 GW | no |
| call table | Chips are the limit: base model | 2027 | 71% | raw | 1.74 points | 0.13 points | 5.18 points | 5.35 points | no |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2027 | 64.5% | raw | 1.12 points | 0.09 points | 3.88 points | 3.52 points | no |
| call table | Chips are the limit: outside views weighted in | 2027 | 46% | raw | 0.72 points | 0.04 points | 0.51 points | 0.34 points | no |
| call table | Chips that can fill US sites | 2028 | 29.1 | raw | 0.00 GW | 0.01 GW | 0.00 GW | 0.00 GW | yes |
| call table | Power switched on (grid plus on-site load) | 2028 | 39.8 | raw | 0.20 GW | 0.04 GW | 0.28 GW | 0.02 GW | no |
| call table | Usable power for AI chips | 2028 | 41.4 | stored | 0.30 GW | 0.10 GW | 0.30 GW | 0.10 GW | no |
| call table | Gap: chips minus usable power | 2028 | -12.2 | stored | 0.20 GW | 0.10 GW | 0.30 GW | 0.00 GW | no |
| call table | Chips are the limit: base model | 2028 | 92% | raw | 2.25 points | 0.99 points | 4.25 points | 4.46 points | no |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2028 | 90% | raw | 2.29 points | 1.08 points | 4.46 points | 4.91 points | no |
| call table | Chips are the limit: outside views weighted in | 2028 | 57% | raw | 0.46 points | 0.25 points | 1.57 points | 1.21 points | no |
| call table | Chips that can fill US sites | 2029 | 30.6 | raw | 0.00 GW | 0.03 GW | 0.00 GW | 0.00 GW | yes |
| call table | Power switched on (grid plus on-site load) | 2029 | 43.4 | raw | 0.14 GW | 0.03 GW | 0.17 GW | 0.03 GW | no |
| call table | Usable power for AI chips | 2029 | 43.8 | stored | 0.10 GW | 0.00 GW | 0.20 GW | 0.00 GW | no |
| call table | Gap: chips minus usable power | 2029 | -13.1 | stored | 0.30 GW | 0.00 GW | 0.20 GW | 0.10 GW | no |
| call table | Chips are the limit: base model | 2029 | 90% | raw | 2.14 points | 0.54 points | 2.53 points | 3.98 points | no |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2029 | 88% | raw | 2.13 points | 0.55 points | 2.68 points | 4.15 points | no |
| call table | Chips are the limit: outside views weighted in | 2029 | 58% | raw | 0.52 points | 0.21 points | 1.08 points | 1.29 points | no |
| call table | Chips that can fill US sites | 2030 | 32.5 | raw | 0.00 GW | 0.06 GW | 0.00 GW | 0.00 GW | yes |
| call table | Power switched on (grid plus on-site load) | 2030 | 45.4 | raw | 0.17 GW | 0.05 GW | 0.22 GW | 0.01 GW | no |
| call table | Usable power for AI chips | 2030 | 45.7 | stored | 0.10 GW | 0.10 GW | 0.20 GW | 0.00 GW | no |
| call table | Gap: chips minus usable power | 2030 | -12.9 | stored | 0.30 GW | 0.10 GW | 0.30 GW | 0.10 GW | no |
| call table | Chips are the limit: base model | 2030 | 83% | raw | 1.61 points | 0.78 points | 2.60 points | 3.56 points | no |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2030 | 81% | raw | 1.56 points | 0.75 points | 2.62 points | 3.45 points | no |
| call table | Chips are the limit: outside views weighted in | 2030 | 55% | raw | 0.26 points | 0.17 points | 0.96 points | 0.76 points | no |
| call table | Break-even power switched on: chips the limit in half of runs | 2027 | 25.9 | stored | 0.00 GW | 0.00 GW | 0.00 GW | 0.00 GW | yes |
| call table | Break-even power switched on: chips the limit in half of runs | 2028 | 27.9 | stored | 0.10 GW | 0.00 GW | 0.00 GW | 0.00 GW | no |
| ranges | Chips that can fill US sites, P10 | 2026 | 20.4 | stored | 0.00 GW | 0.00 GW | 0.00 GW | 0.00 GW | yes |
| ranges | Chips that can fill US sites, P90 | 2026 | 24.3 | stored | 0.00 GW | 0.00 GW | 0.00 GW | 0.00 GW | yes |
| ranges | Power switched on (grid plus on-site load), P10 | 2026 | 11.6 | stored | 0.20 GW | 0.00 GW | 0.30 GW | 0.00 GW | no |
| ranges | Power switched on (grid plus on-site load), P90 | 2026 | 18.8 | stored | 0.30 GW | 0.10 GW | 0.40 GW | 0.00 GW | no |
| ranges | Usable power for AI chips, P10 | 2026 | 12.4 | stored | 0.30 GW | 0.10 GW | 0.50 GW | 0.00 GW | no |
| ranges | Usable power for AI chips, P90 | 2026 | 21.1 | stored | 0.40 GW | 0.20 GW | 0.50 GW | 0.00 GW | no |
| ranges | Gap: chips minus usable power, P10 | 2026 | 1.3 | stored | 0.30 GW | 0.10 GW | 0.50 GW | 0.60 GW | no |
| ranges | Gap: chips minus usable power, P90 | 2026 | 10.0 | stored | 0.30 GW | 0.10 GW | 0.50 GW | 0.70 GW | no |
| other blends | Chips are the limit: outside view | 2026 | 8% | raw | 0.62 points | 0.21 points | 1.06 points | 0.85 points | no |
| other blends | Chips are the limit: equal weights | 2026 | 14% | raw | 0.53 points | 0.19 points | 0.84 points | 0.68 points | no |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2026 | 8% | stored | 0.80 points | 0.30 points | 1.30 points | 1.20 points | no |
| four worlds | Chips are the limit: Money is ample, power arrives | 2026 | 8% | stored | 0.80 points | 0.30 points | 1.30 points | 1.20 points | no |
| four worlds | Chips are the limit: Money is ample, power is slow | 2026 | 3.5% | stored | 0.80 points | 0.30 points | 1.40 points | 1.40 points | no |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2026 | 3.5% | stored | 0.80 points | 0.30 points | 1.40 points | 1.40 points | no |
| ranges | Chips that can fill US sites, P10 | 2027 | 24.8 | stored | 0.00 GW | 0.00 GW | 0.00 GW | 0.00 GW | yes |
| ranges | Chips that can fill US sites, P90 | 2027 | 32.7 | stored | 0.00 GW | 0.00 GW | 0.00 GW | 0.00 GW | yes |
| ranges | Power switched on (grid plus on-site load), P10 | 2027 | 21.9 | stored | 1.10 GW | 0.10 GW | 1.40 GW | 0.10 GW | no |
| ranges | Power switched on (grid plus on-site load), P90 | 2027 | 37.4 | stored | 1.20 GW | 0.10 GW | 1.50 GW | 0.00 GW | no |
| ranges | Usable power for AI chips, P10 | 2027 | 24.3 | stored | 1.30 GW | 0.10 GW | 1.60 GW | 0.00 GW | no |
| ranges | Usable power for AI chips, P90 | 2027 | 41.8 | stored | 1.40 GW | 0.10 GW | 1.80 GW | 0.00 GW | no |
| ranges | Gap: chips minus usable power, P10 | 2027 | -12.8 | stored | 0.80 GW | 0.10 GW | 1.80 GW | 1.70 GW | no |
| ranges | Gap: chips minus usable power, P90 | 2027 | 4.2 | stored | 0.90 GW | 0.10 GW | 1.60 GW | 1.80 GW | no |
| other blends | Chips are the limit: outside view | 2027 | 31% | raw | 1.26 points | 0.08 points | 1.92 points | 2.93 points | no |
| other blends | Chips are the limit: equal weights | 2027 | 48% | raw | 0.50 points | 0.02 points | 0.13 points | 0.46 points | no |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2027 | 67% | stored | 1.00 points | 0.10 points | 3.40 points | 3.20 points | no |
| four worlds | Chips are the limit: Money is ample, power arrives | 2027 | 56% | stored | 1.00 points | 0.10 points | 1.50 points | 0.20 points | no |
| four worlds | Chips are the limit: Money is ample, power is slow | 2027 | 11% | stored | 1.80 points | 0.10 points | 3.30 points | 4.10 points | no |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2027 | 18% | stored | 2.00 points | 0.10 points | 3.10 points | 4.50 points | no |
| ranges | Chips that can fill US sites, P10 | 2028 | 23.1 | stored | 0.00 GW | 0.00 GW | 0.00 GW | 0.00 GW | yes |
| ranges | Chips that can fill US sites, P90 | 2028 | 35.9 | stored | 0.00 GW | 0.00 GW | 0.00 GW | 0.00 GW | yes |
| ranges | Power switched on (grid plus on-site load), P10 | 2028 | 29.6 | stored | 1.70 GW | 0.00 GW | 2.10 GW | 0.00 GW | no |
| ranges | Power switched on (grid plus on-site load), P90 | 2028 | 52.4 | stored | 2.00 GW | 0.00 GW | 2.40 GW | 0.10 GW | no |
| ranges | Usable power for AI chips, P10 | 2028 | 30.8 | stored | 1.70 GW | 0.10 GW | 2.20 GW | 0.00 GW | no |
| ranges | Usable power for AI chips, P90 | 2028 | 54.4 | stored | 2.00 GW | 0.10 GW | 2.40 GW | 0.00 GW | no |
| ranges | Gap: chips minus usable power, P10 | 2028 | -25.1 | stored | 1.00 GW | 0.50 GW | 2.40 GW | 2.30 GW | no |
| ranges | Gap: chips minus usable power, P90 | 2028 | -1.2 | stored | 1.10 GW | 0.50 GW | 2.10 GW | 2.30 GW | no |
| other blends | Chips are the limit: outside view | 2028 | 35% | raw | 0.71 points | 0.08 points | 0.43 points | 1.06 points | no |
| other blends | Chips are the limit: equal weights | 2028 | 54% | raw | 0.38 points | 0.11 points | 0.82 points | 0.51 points | no |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2028 | 90% | stored | 2.20 points | 1.00 points | 4.20 points | 4.60 points | no |
| four worlds | Chips are the limit: Money is ample, power arrives | 2028 | 67% | stored | 0.80 points | 0.30 points | 3.20 points | 2.60 points | no |
| four worlds | Chips are the limit: Money is ample, power is slow | 2028 | 5% | stored | 1.40 points | 0.30 points | 2.30 points | 2.70 points | no |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2028 | 22% | stored | 1.60 points | 0.80 points | 2.30 points | 4.10 points | no |
| ranges | Chips that can fill US sites, P10 | 2029 | 22.1 | stored | 0.00 GW | 0.50 GW | 0.00 GW | 0.00 GW | no |
| ranges | Chips that can fill US sites, P90 | 2029 | 41.3 | stored | 0.00 GW | 0.70 GW | 0.00 GW | 0.00 GW | no |
| ranges | Power switched on (grid plus on-site load), P10 | 2029 | 33.3 | stored | 1.40 GW | 0.10 GW | 1.80 GW | 0.00 GW | no |
| ranges | Power switched on (grid plus on-site load), P90 | 2029 | 55.7 | stored | 1.60 GW | 0.10 GW | 2.10 GW | 0.10 GW | no |
| ranges | Usable power for AI chips, P10 | 2029 | 33.6 | stored | 1.40 GW | 0.20 GW | 1.70 GW | 0.00 GW | no |
| ranges | Usable power for AI chips, P90 | 2029 | 56.4 | stored | 1.50 GW | 0.20 GW | 2.00 GW | 0.00 GW | no |
| ranges | Gap: chips minus usable power, P10 | 2029 | -26.7 | stored | 1.20 GW | 0.10 GW | 1.80 GW | 2.30 GW | no |
| ranges | Gap: chips minus usable power, P90 | 2029 | -0.0 | stored | 1.30 GW | 0.30 GW | 1.50 GW | 2.30 GW | no |
| other blends | Chips are the limit: outside view | 2029 | 38% | raw | 0.78 points | 0.02 points | 0.08 points | 0.76 points | no |
| other blends | Chips are the limit: equal weights | 2029 | 56% | raw | 0.19 points | 0.11 points | 0.61 points | 0.60 points | no |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2029 | 89% | stored | 1.90 points | 0.50 points | 2.50 points | 3.90 points | no |
| four worlds | Chips are the limit: Money is ample, power arrives | 2029 | 68% | stored | 1.00 points | 0.20 points | 1.90 points | 2.60 points | no |
| four worlds | Chips are the limit: Money is ample, power is slow | 2029 | 9% | stored | 1.70 points | 0.20 points | 1.40 points | 3.00 points | no |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2029 | 28% | stored | 1.20 points | 0.10 points | 0.80 points | 2.00 points | no |
| ranges | Chips that can fill US sites, P10 | 2030 | 21.8 | stored | 0.00 GW | 0.70 GW | 0.00 GW | 0.00 GW | no |
| ranges | Chips that can fill US sites, P90 | 2030 | 47.2 | stored | 0.00 GW | 1.30 GW | 0.00 GW | 0.00 GW | no |
| ranges | Power switched on (grid plus on-site load), P10 | 2030 | 33.8 | stored | 1.70 GW | 0.10 GW | 2.10 GW | 0.00 GW | no |
| ranges | Power switched on (grid plus on-site load), P90 | 2030 | 59.8 | stored | 1.80 GW | 0.20 GW | 2.30 GW | 0.10 GW | no |
| ranges | Usable power for AI chips, P10 | 2030 | 32.9 | stored | 1.80 GW | 0.80 GW | 2.20 GW | 0.00 GW | no |
| ranges | Usable power for AI chips, P90 | 2030 | 62.2 | stored | 2.10 GW | 1.30 GW | 2.70 GW | 0.10 GW | no |
| ranges | Gap: chips minus usable power, P10 | 2030 | -31.0 | stored | 1.20 GW | 1.30 GW | 2.30 GW | 2.40 GW | no |
| ranges | Gap: chips minus usable power, P90 | 2030 | 4.5 | stored | 1.40 GW | 0.50 GW | 1.70 GW | 2.50 GW | no |
| other blends | Chips are the limit: outside view | 2030 | 38% | raw | 0.80 points | 0.20 points | 0.14 points | 0.96 points | no |
| other blends | Chips are the limit: equal weights | 2030 | 53.5% | raw | 0.31 points | 0.06 points | 0.56 points | 0.26 points | no |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2030 | 81.5% | stored | 1.40 points | 0.70 points | 2.40 points | 3.20 points | no |
| four worlds | Chips are the limit: Money is ample, power arrives | 2030 | 62% | stored | 0.40 points | 0.40 points | 1.50 points | 1.30 points | no |
| four worlds | Chips are the limit: Money is ample, power is slow | 2030 | 13% | stored | 1.40 points | 0.60 points | 1.40 points | 2.60 points | no |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2030 | 29% | stored | 1.00 points | 0.40 points | 0.70 points | 1.70 points | no |
