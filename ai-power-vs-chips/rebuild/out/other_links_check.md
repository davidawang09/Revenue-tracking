# Other-links check (WP118)

The gap model and the reconciliation, run again with other values of the links between the gap model's draws that the link check (WP116) left as set, one link at a time: the year-to-year link of the five slow draws (US share, provisioning, AI share, reuse, non-AI base; stored 0.8) at 0.5 and 0.95; the year-to-year link of the chip growth draw (stored 0.5) at 0.2 and 0.8; the chip score's weight in the 2029-2030 growth score (stored 0.6) at 0.3 and 0.9; and the link of the bridge double-count draw with the grid (stored 0.4) at 0 and 0.8. Every run uses the model's own seed (20261208). Written by rebuild/other_links_check.py; every value is in rebuild/out/other_links_check.json. A move is compared with the seed check's noise for the same number (the largest distance of a seed's value from ours, 10 seeds).

- The stored links give the stored outputs: gap results yes, reconciliation yes (apart from the path it records).
- Shown values that hold in every run: 59 of 107 numbers; 28 of 37 in the call table.
- Year-to-year link of the five slow draws: largest move of a call-table share 0.06 points (Chips are the limit: base model, 2030; seed noise 0.26); of a call-table GW number 0.10 GW (Gap: chips minus usable power, 2027; seed noise 0.10); numbers outside the seed noise 0 of 107.
- Year-to-year link of the growth draw: largest move of a call-table share 1.35 points (Chips are the limit: base model, 2030; seed noise 0.26); of a call-table GW number 0.10 GW (Gap: chips minus usable power, 2030; seed noise 0.00); numbers outside the seed noise 26 of 107 (years 2029, 2030).
- Chip score's weight in the 2029-2030 growth score: largest move of a call-table share 0.54 points (Chips are the limit: the model's own weights (70% base, 30% government pace), 2029; seed noise 0.23); of a call-table GW number 0.10 GW (Gap: chips minus usable power, 2030; seed noise 0.00); numbers outside the seed noise 20 of 107 (years 2029, 2030).
- Bridge double-count link with the grid: largest move of a call-table share 0.24 points (Chips are the limit: base model, 2030; seed noise 0.26); of a call-table GW number 0.10 GW (Usable power for AI chips, 2030; seed noise 0.10); numbers outside the seed noise 12 of 107 (years 2029, 2030).
- Call-table shares that cross one half in a run: 0.
- Stores that do not round from their raw value: 0.

## The call-table shares

Chips are the limit, as the doc shows it, with the move from the stored links in points.

| Share | Year | Seed noise | stored | slow 0.5 | slow 0.95 | growth 0.2 | growth 0.8 | mix 0.3 | mix 0.9 | bridge 0 | bridge 0.8 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 2026 | 0.07 | 6% | 6% (+0.00) | 6% (+0.00) | 6% (+0.00) | 6% (+0.00) | 6% (+0.00) | 6% (+0.00) | 6% (+0.04) | 6% (-0.04) |
| own weights | 2026 | 0.05 | 4% | 4% (+0.00) | 4% (+0.00) | 4% (+0.00) | 4% (+0.00) | 4% (+0.00) | 4% (+0.00) | 4% (+0.03) | 4% (-0.03) |
| reconciled | 2026 | 0.05 | 6% | 6% (+0.00) | 6% (+0.00) | 6% (+0.00) | 6% (+0.00) | 6% (+0.00) | 6% (+0.00) | 6% (+0.03) | 6% (-0.03) |
| base | 2027 | 0.23 | 71% | 71% (+0.02) | 71% (+0.06) | 71% (+0.00) | 71% (+0.00) | 71% (+0.00) | 71% (+0.00) | 71% (-0.05) | 71% (+0.07) |
| own weights | 2027 | 0.27 | 64.5% | 65% (+0.03) | 65% (+0.05) | 64.5% (+0.00) | 64.5% (+0.00) | 64.5% (+0.00) | 64.5% (+0.00) | 64.5% (-0.04) | 65% (+0.05) |
| reconciled | 2027 | 0.12 | 46% | 46% (-0.00) | 46% (+0.02) | 46% (+0.00) | 46% (+0.00) | 46% (+0.00) | 46% (+0.00) | 46% (-0.00) | 46% (+0.01) |
| base | 2028 | 0.18 | 92% | 92% (-0.05) | 92% (-0.00) | 92% (-0.03) | 92% (+0.01) | 92% (+0.00) | 92% (+0.00) | 92% (-0.07) | 92% (+0.06) |
| own weights | 2028 | 0.18 | 90% | 90% (-0.04) | 90% (-0.01) | 90% (-0.03) | 90% (-0.00) | 90% (+0.00) | 90% (+0.00) | 90% (-0.08) | 90% (+0.07) |
| reconciled | 2028 | 0.10 | 57% | 57% (-0.02) | 57% (-0.01) | 57% (-0.01) | 57% (-0.02) | 57% (+0.00) | 57% (-0.01) | 57% (-0.02) | 57% (+0.03) |
| base | 2029 | 0.21 | 90% | 90% (+0.01) | 90% (+0.01) | 91% (+0.67) | 89% (-0.68) | 90% (-0.26) | 90.5% (+0.53) | 90% (-0.16) | 90% (+0.15) |
| own weights | 2029 | 0.23 | 88% | 88% (-0.01) | 88% (+0.01) | 89% (+0.68) | 88% (-0.68) | 88% (-0.28) | 89% (+0.54) | 88% (-0.16) | 88% (+0.16) |
| reconciled | 2029 | 0.09 | 58% | 58% (+0.01) | 58% (-0.00) | 59% (+0.20) | 58% (-0.21) | 58% (-0.08) | 59% (+0.15) | 58% (-0.03) | 58.5% (+0.07) |
| base | 2030 | 0.26 | 83% | 83% (-0.06) | 83% (+0.02) | 84% (+1.20) | 82% (-1.35) | 83% (-0.24) | 84% (+0.47) | 83% (-0.18) | 83% (+0.24) |
| own weights | 2030 | 0.25 | 81% | 81% (-0.05) | 81% (-0.00) | 82% (+1.15) | 79.5% (-1.29) | 81% (-0.23) | 81% (+0.43) | 81% (-0.20) | 81% (+0.23) |
| reconciled | 2030 | 0.10 | 55% | 55% (-0.03) | 55% (+0.02) | 55% (+0.29) | 55% (-0.32) | 55% (-0.03) | 55% (+0.08) | 55% (-0.10) | 55% (+0.06) |

## The call-table GW numbers

As the doc shows it, with the move from the stored links in GW.

| Number | Year | Seed noise | stored | slow 0.5 | slow 0.95 | growth 0.2 | growth 0.8 | mix 0.3 | mix 0.9 | bridge 0 | bridge 0.8 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Chips that can fill US sites | 2026 | 0.01 | 22.3 | 22.3 (+0.00) | 22.3 (+0.00) | 22.3 (+0.00) | 22.3 (+0.00) | 22.3 (+0.00) | 22.3 (+0.00) | 22.3 (+0.00) | 22.3 (+0.00) |
| Power switched on (grid plus on-site load) | 2026 | 0.02 | 14.7 | 14.7 (+0.00) | 14.7 (+0.00) | 14.7 (+0.00) | 14.7 (+0.00) | 14.7 (+0.00) | 14.7 (+0.00) | 14.7 (-0.00) | 14.7 (+0.00) |
| Usable power for AI chips | 2026 | 0.00 | 16.2 | 16.2 (+0.00) | 16.2 (+0.00) | 16.2 (+0.00) | 16.2 (+0.00) | 16.2 (+0.00) | 16.2 (+0.00) | 16.2 (+0.00) | 16.2 (+0.00) |
| Gap: chips minus usable power | 2026 | 0.00 | 6.1 | 6.1 (+0.00) | 6.1 (+0.00) | 6.1 (+0.00) | 6.1 (+0.00) | 6.1 (+0.00) | 6.1 (+0.00) | 6.1 (+0.00) | 6.1 (+0.00) |
| Chips that can fill US sites | 2027 | 0.02 | 28.6 | 28.6 (-0.00) | 28.6 (-0.00) | 28.6 (+0.00) | 28.6 (+0.00) | 28.6 (+0.00) | 28.6 (+0.00) | 28.6 (+0.00) | 28.6 (+0.00) |
| Power switched on (grid plus on-site load) | 2027 | 0.06 | 28.8 | 28.8 (+0.00) | 28.8 (+0.00) | 28.8 (+0.00) | 28.8 (+0.00) | 28.8 (+0.00) | 28.8 (+0.00) | 28.8 (+0.00) | 28.8 (-0.00) |
| Usable power for AI chips | 2027 | 0.00 | 32.1 | 32.1 (+0.00) | 32.1 (+0.00) | 32.1 (+0.00) | 32.1 (+0.00) | 32.1 (+0.00) | 32.1 (+0.00) | 32.1 (+0.00) | 32.1 (+0.00) |
| Gap: chips minus usable power | 2027 | 0.10 | -3.6 | -3.6 (+0.00) | -3.5 (+0.10) | -3.6 (+0.00) | -3.6 (+0.00) | -3.6 (+0.00) | -3.6 (+0.00) | -3.6 (+0.00) | -3.6 (+0.00) |
| Chips that can fill US sites | 2028 | 0.03 | 29.1 | 29.1 (+0.01) | 29.1 (-0.00) | 29.1 (+0.01) | 29.1 (-0.01) | 29.1 (+0.00) | 29.1 (+0.00) | 29.1 (+0.00) | 29.1 (+0.00) |
| Power switched on (grid plus on-site load) | 2028 | 0.06 | 39.8 | 39.8 (+0.00) | 39.8 (+0.00) | 39.8 (+0.00) | 39.8 (+0.00) | 39.8 (+0.00) | 39.8 (+0.00) | 39.8 (-0.00) | 39.8 (+0.01) |
| Usable power for AI chips | 2028 | 0.10 | 41.4 | 41.4 (+0.00) | 41.4 (+0.00) | 41.4 (+0.00) | 41.4 (+0.00) | 41.4 (+0.00) | 41.4 (+0.00) | 41.4 (+0.00) | 41.4 (+0.00) |
| Gap: chips minus usable power | 2028 | 0.00 | -12.2 | -12.2 (+0.00) | -12.2 (+0.00) | -12.2 (+0.00) | -12.2 (+0.00) | -12.2 (+0.00) | -12.2 (+0.00) | -12.2 (+0.00) | -12.2 (+0.00) |
| Chips that can fill US sites | 2029 | 0.04 | 30.6 | 30.6 (+0.00) | 30.6 (+0.00) | 30.6 (-0.01) | 30.6 (+0.01) | 30.6 (+0.00) | 30.6 (+0.01) | 30.6 (+0.00) | 30.6 (+0.00) |
| Power switched on (grid plus on-site load) | 2029 | 0.10 | 43.4 | 43.4 (+0.00) | 43.4 (+0.00) | 43.4 (+0.00) | 43.4 (+0.00) | 43.4 (+0.00) | 43.4 (+0.00) | 43.4 (-0.01) | 43.4 (+0.03) |
| Usable power for AI chips | 2029 | 0.10 | 43.8 | 43.8 (+0.00) | 43.8 (+0.00) | 43.8 (+0.00) | 43.8 (+0.00) | 43.8 (+0.00) | 43.8 (+0.00) | 43.8 (+0.00) | 43.8 (+0.00) |
| Gap: chips minus usable power | 2029 | 0.10 | -13.1 | -13.1 (+0.00) | -13.1 (+0.00) | -13.1 (+0.00) | -13.1 (+0.00) | -13.1 (+0.00) | -13.1 (+0.00) | -13.1 (+0.00) | -13.1 (+0.00) |
| Chips that can fill US sites | 2030 | 0.09 | 32.5 | 32.5 (-0.01) | 32.5 (-0.02) | 32.5 (-0.05) | 32.5 (+0.00) | 32.5 (-0.03) | 32.5 (-0.01) | 32.5 (+0.00) | 32.5 (+0.00) |
| Power switched on (grid plus on-site load) | 2030 | 0.08 | 45.4 | 45.4 (+0.00) | 45.4 (+0.00) | 45.4 (+0.00) | 45.4 (+0.00) | 45.4 (+0.00) | 45.4 (+0.00) | 45.4 (-0.02) | 45.4 (+0.05) |
| Usable power for AI chips | 2030 | 0.10 | 45.7 | 45.7 (+0.00) | 45.7 (+0.00) | 45.7 (+0.00) | 45.7 (+0.00) | 45.7 (+0.00) | 45.7 (+0.00) | 45.7 (+0.00) | 45.8 (+0.10) |
| Gap: chips minus usable power | 2030 | 0.00 | -12.9 | -12.9 (+0.00) | -12.9 (+0.00) | -12.9 (+0.00) | -12.8 (+0.10) | -13.0 (-0.10) | -12.9 (+0.00) | -12.9 (+0.00) | -13.0 (-0.10) |
| Break-even power switched on: chips the limit in half of runs | 2027 | 0.00 | 25.9 | 25.9 (+0.00) | 25.9 (+0.00) | 25.9 (+0.00) | 25.9 (+0.00) | 25.9 (+0.00) | 25.9 (+0.00) | 25.9 (+0.00) | 25.9 (+0.00) |
| Break-even power switched on: chips the limit in half of runs | 2028 | 0.00 | 27.9 | 27.9 (+0.00) | 27.9 (+0.00) | 27.9 (+0.00) | 27.9 (+0.00) | 27.9 (+0.00) | 27.9 (+0.00) | 27.9 (+0.00) | 27.9 (+0.00) |

## Every number read

Largest move in either run of each family, against the seed noise; "read" says whether the move is of the raw value or of the stored value. A star marks a move outside the seed noise.

| Group | Number | Year | Stored shows | Read | Seed noise | slow | growth | mix | bridge | Holds |
|---|---|---|---|---|---|---|---|---|---|---|
| call table | Chips that can fill US sites | 2026 | 22.3 | raw | 0.01 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| call table | Power switched on (grid plus on-site load) | 2026 | 14.7 | raw | 0.02 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| call table | Usable power for AI chips | 2026 | 16.2 | stored | 0.00 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| call table | Gap: chips minus usable power | 2026 | 6.1 | stored | 0.00 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| call table | Chips are the limit: base model | 2026 | 6% | raw | 0.07 points | 0.00 | 0.00 | 0.00 | 0.04 | yes |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2026 | 4% | raw | 0.05 points | 0.00 | 0.00 | 0.00 | 0.03 | yes |
| call table | Chips are the limit: outside views weighted in | 2026 | 6% | raw | 0.05 points | 0.00 | 0.00 | 0.00 | 0.03 | yes |
| call table | Chips that can fill US sites | 2027 | 28.6 | raw | 0.02 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| call table | Power switched on (grid plus on-site load) | 2027 | 28.8 | raw | 0.06 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| call table | Usable power for AI chips | 2027 | 32.1 | stored | 0.00 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| call table | Gap: chips minus usable power | 2027 | -3.6 | stored | 0.10 GW | 0.10 | 0.00 | 0.00 | 0.00 | no |
| call table | Chips are the limit: base model | 2027 | 71% | raw | 0.23 points | 0.06 | 0.00 | 0.00 | 0.07 | yes |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2027 | 64.5% | raw | 0.27 points | 0.05 | 0.00 | 0.00 | 0.05 | no |
| call table | Chips are the limit: outside views weighted in | 2027 | 46% | raw | 0.12 points | 0.02 | 0.00 | 0.00 | 0.01 | yes |
| call table | Chips that can fill US sites | 2028 | 29.1 | raw | 0.03 GW | 0.01 | 0.01 | 0.00 | 0.00 | yes |
| call table | Power switched on (grid plus on-site load) | 2028 | 39.8 | raw | 0.06 GW | 0.00 | 0.00 | 0.00 | 0.01 | yes |
| call table | Usable power for AI chips | 2028 | 41.4 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| call table | Gap: chips minus usable power | 2028 | -12.2 | stored | 0.00 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| call table | Chips are the limit: base model | 2028 | 92% | raw | 0.18 points | 0.05 | 0.03 | 0.00 | 0.07 | yes |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2028 | 90% | raw | 0.18 points | 0.04 | 0.03 | 0.00 | 0.08 | yes |
| call table | Chips are the limit: outside views weighted in | 2028 | 57% | raw | 0.10 points | 0.02 | 0.02 | 0.01 | 0.03 | yes |
| call table | Chips that can fill US sites | 2029 | 30.6 | raw | 0.04 GW | 0.00 | 0.01 | 0.01 | 0.00 | yes |
| call table | Power switched on (grid plus on-site load) | 2029 | 43.4 | raw | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.03 | yes |
| call table | Usable power for AI chips | 2029 | 43.8 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| call table | Gap: chips minus usable power | 2029 | -13.1 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| call table | Chips are the limit: base model | 2029 | 90% | raw | 0.21 points | 0.01 | 0.68 * | 0.53 * | 0.16 | no |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2029 | 88% | raw | 0.23 points | 0.01 | 0.68 * | 0.54 * | 0.16 | no |
| call table | Chips are the limit: outside views weighted in | 2029 | 58% | raw | 0.09 points | 0.01 | 0.21 * | 0.15 * | 0.07 | no |
| call table | Chips that can fill US sites | 2030 | 32.5 | raw | 0.09 GW | 0.02 | 0.05 | 0.03 | 0.00 | yes |
| call table | Power switched on (grid plus on-site load) | 2030 | 45.4 | raw | 0.08 GW | 0.00 | 0.00 | 0.00 | 0.05 | yes |
| call table | Usable power for AI chips | 2030 | 45.7 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.10 | no |
| call table | Gap: chips minus usable power | 2030 | -12.9 | stored | 0.00 GW | 0.00 | 0.10 * | 0.10 * | 0.10 * | no |
| call table | Chips are the limit: base model | 2030 | 83% | raw | 0.26 points | 0.06 | 1.35 * | 0.47 * | 0.24 | no |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2030 | 81% | raw | 0.25 points | 0.05 | 1.29 * | 0.43 * | 0.23 | no |
| call table | Chips are the limit: outside views weighted in | 2030 | 55% | raw | 0.10 points | 0.03 | 0.32 * | 0.08 | 0.10 | yes |
| call table | Break-even power switched on: chips the limit in half of runs | 2027 | 25.9 | stored | 0.00 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| call table | Break-even power switched on: chips the limit in half of runs | 2028 | 27.9 | stored | 0.00 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Chips that can fill US sites, P10 | 2026 | 20.4 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Chips that can fill US sites, P90 | 2026 | 24.3 | stored | 0.00 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Power switched on (grid plus on-site load), P10 | 2026 | 11.6 | stored | 0.00 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Power switched on (grid plus on-site load), P90 | 2026 | 18.8 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.10 | no |
| ranges | Usable power for AI chips, P10 | 2026 | 12.4 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.10 | no |
| ranges | Usable power for AI chips, P90 | 2026 | 21.1 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Gap: chips minus usable power, P10 | 2026 | 1.3 | stored | 0.00 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Gap: chips minus usable power, P90 | 2026 | 10.0 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.10 | no |
| other blends | Chips are the limit: outside view | 2026 | 8% | raw | 0.04 points | 0.00 | 0.00 | 0.00 | 0.02 | yes |
| other blends | Chips are the limit: equal weights | 2026 | 14% | raw | 0.10 points | 0.00 | 0.00 | 0.00 | 0.01 | yes |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2026 | 8% | stored | 0.10 points | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| four worlds | Chips are the limit: Money is ample, power arrives | 2026 | 8% | stored | 0.10 points | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| four worlds | Chips are the limit: Money is ample, power is slow | 2026 | 3.5% | stored | 0.10 points | 0.00 | 0.00 | 0.00 | 0.10 | no |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2026 | 3.5% | stored | 0.10 points | 0.00 | 0.00 | 0.00 | 0.10 | no |
| ranges | Chips that can fill US sites, P10 | 2027 | 24.8 | stored | 0.00 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Chips that can fill US sites, P90 | 2027 | 32.7 | stored | 0.00 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Power switched on (grid plus on-site load), P10 | 2027 | 21.9 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.10 | no |
| ranges | Power switched on (grid plus on-site load), P90 | 2027 | 37.4 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Usable power for AI chips, P10 | 2027 | 24.3 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Usable power for AI chips, P90 | 2027 | 41.8 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.10 | no |
| ranges | Gap: chips minus usable power, P10 | 2027 | -12.8 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Gap: chips minus usable power, P90 | 2027 | 4.2 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| other blends | Chips are the limit: outside view | 2027 | 31% | raw | 0.07 points | 0.01 | 0.00 | 0.00 | 0.03 | yes |
| other blends | Chips are the limit: equal weights | 2027 | 48% | raw | 0.08 points | 0.01 | 0.00 | 0.00 | 0.00 | yes |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2027 | 67% | stored | 0.20 points | 0.10 | 0.00 | 0.00 | 0.10 | yes |
| four worlds | Chips are the limit: Money is ample, power arrives | 2027 | 56% | stored | 0.30 points | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| four worlds | Chips are the limit: Money is ample, power is slow | 2027 | 11% | stored | 0.20 points | 0.00 | 0.00 | 0.00 | 0.10 | yes |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2027 | 18% | stored | 0.20 points | 0.10 | 0.00 | 0.00 | 0.10 | yes |
| ranges | Chips that can fill US sites, P10 | 2028 | 23.1 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Chips that can fill US sites, P90 | 2028 | 35.9 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Power switched on (grid plus on-site load), P10 | 2028 | 29.6 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ranges | Power switched on (grid plus on-site load), P90 | 2028 | 52.4 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.10 | no |
| ranges | Usable power for AI chips, P10 | 2028 | 30.8 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.10 | no |
| ranges | Usable power for AI chips, P90 | 2028 | 54.4 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.10 | no |
| ranges | Gap: chips minus usable power, P10 | 2028 | -25.1 | stored | 0.10 GW | 0.10 | 0.00 | 0.00 | 0.10 | no |
| ranges | Gap: chips minus usable power, P90 | 2028 | -1.2 | stored | 0.10 GW | 0.10 | 0.00 | 0.00 | 0.10 | no |
| other blends | Chips are the limit: outside view | 2028 | 35% | raw | 0.06 points | 0.01 | 0.01 | 0.05 | 0.02 | yes |
| other blends | Chips are the limit: equal weights | 2028 | 54% | raw | 0.07 points | 0.02 | 0.01 | 0.01 | 0.02 | yes |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2028 | 90% | stored | 0.20 points | 0.10 | 0.10 | 0.00 | 0.10 | yes |
| four worlds | Chips are the limit: Money is ample, power arrives | 2028 | 67% | stored | 0.20 points | 0.00 | 0.00 | 0.10 | 0.10 | yes |
| four worlds | Chips are the limit: Money is ample, power is slow | 2028 | 5% | stored | 0.10 points | 0.00 | 0.00 | 0.10 | 0.10 | yes |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2028 | 22% | stored | 0.10 points | 0.00 | 0.00 | 0.00 | 0.10 | yes |
| ranges | Chips that can fill US sites, P10 | 2029 | 22.1 | stored | 0.10 GW | 0.00 | 0.30 * | 0.20 * | 0.00 | no |
| ranges | Chips that can fill US sites, P90 | 2029 | 41.3 | stored | 0.10 GW | 0.00 | 0.50 * | 0.30 * | 0.00 | no |
| ranges | Power switched on (grid plus on-site load), P10 | 2029 | 33.3 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.10 | no |
| ranges | Power switched on (grid plus on-site load), P90 | 2029 | 55.7 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.20 * | no |
| ranges | Usable power for AI chips, P10 | 2029 | 33.6 | stored | 0.00 GW | 0.00 | 0.00 | 0.00 | 0.10 * | no |
| ranges | Usable power for AI chips, P90 | 2029 | 56.4 | stored | 0.20 GW | 0.00 | 0.00 | 0.00 | 0.20 | no |
| ranges | Gap: chips minus usable power, P10 | 2029 | -26.7 | stored | 0.10 GW | 0.10 | 0.20 * | 0.30 * | 0.20 * | no |
| ranges | Gap: chips minus usable power, P90 | 2029 | -0.0 | stored | 0.10 GW | 0.00 | 0.40 * | 0.30 * | 0.10 | no |
| other blends | Chips are the limit: outside view | 2029 | 38% | raw | 0.06 points | 0.01 | 0.12 * | 0.08 * | 0.06 | yes |
| other blends | Chips are the limit: equal weights | 2029 | 56% | raw | 0.06 points | 0.01 | 0.09 * | 0.06 * | 0.04 | no |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2029 | 89% | stored | 0.20 points | 0.00 | 0.60 * | 0.50 * | 0.20 | no |
| four worlds | Chips are the limit: Money is ample, power arrives | 2029 | 68% | stored | 0.30 points | 0.00 | 0.40 * | 0.30 | 0.10 | no |
| four worlds | Chips are the limit: Money is ample, power is slow | 2029 | 9% | stored | 0.20 points | 0.00 | 0.50 * | 0.30 * | 0.20 | no |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2029 | 28% | stored | 0.40 points | 0.00 | 0.30 | 0.30 | 0.20 | no |
| ranges | Chips that can fill US sites, P10 | 2030 | 21.8 | stored | 0.00 GW | 0.00 | 0.60 * | 0.30 * | 0.00 | no |
| ranges | Chips that can fill US sites, P90 | 2030 | 47.2 | stored | 0.10 GW | 0.00 | 1.40 * | 0.60 * | 0.00 | no |
| ranges | Power switched on (grid plus on-site load), P10 | 2030 | 33.8 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.20 * | no |
| ranges | Power switched on (grid plus on-site load), P90 | 2030 | 59.8 | stored | 0.10 GW | 0.00 | 0.00 | 0.00 | 0.30 * | no |
| ranges | Usable power for AI chips, P10 | 2030 | 32.9 | stored | 0.00 GW | 0.00 | 0.00 | 0.00 | 0.30 * | no |
| ranges | Usable power for AI chips, P90 | 2030 | 62.2 | stored | 0.20 GW | 0.00 | 0.00 | 0.00 | 0.30 * | no |
| ranges | Gap: chips minus usable power, P10 | 2030 | -31.0 | stored | 0.10 GW | 0.00 | 0.40 * | 0.50 * | 0.20 * | no |
| ranges | Gap: chips minus usable power, P90 | 2030 | 4.5 | stored | 0.10 GW | 0.00 | 1.10 * | 0.30 * | 0.10 | no |
| other blends | Chips are the limit: outside view | 2030 | 38% | raw | 0.10 points | 0.02 | 0.28 * | 0.09 | 0.05 | no |
| other blends | Chips are the limit: equal weights | 2030 | 53.5% | raw | 0.06 points | 0.02 | 0.14 * | 0.02 | 0.06 * | no |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2030 | 81.5% | stored | 0.20 points | 0.00 | 1.10 * | 0.40 * | 0.30 * | no |
| four worlds | Chips are the limit: Money is ample, power arrives | 2030 | 62% | stored | 0.10 points | 0.10 | 0.50 * | 0.10 | 0.20 * | no |
| four worlds | Chips are the limit: Money is ample, power is slow | 2030 | 13% | stored | 0.20 points | 0.10 | 0.90 * | 0.20 | 0.20 | no |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2030 | 29% | stored | 0.20 points | 0.10 | 0.60 * | 0.30 * | 0.20 | no |
