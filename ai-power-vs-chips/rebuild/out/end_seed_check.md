# End-seed check (WP121)

The gap model and the reconciliation with the seed check's 10 seeds (20270101 to 20270110) and the model's own seed (20261208), at the two link settings of the book-links check. Written by rebuild/end_seed_check.py; every value is in rebuild/out/end_seed_check.json.

- narrow (cp0.7_year0.5): chip-power link 0.7, year-to-year link 0.5, grid-on-site link 0.09.
- wide (cp0_go0.6): chip-power link 0, year-to-year link 0.7, grid-on-site link 0.6.
- The own seed gives the pair-links numbers at both ends: yes. Stores not rounded once: 0.
- Call-table shares on the other side of one half on some seed: 0 (none).
- Shown values that hold on every seed: 45 (narrow) and 52 (wide) of 107 numbers; in the call table 18 (narrow) and 18 (wide) of 37.
- Largest seed move at the ends, 2026-2028: a call-table share 0.27 points (Chips are the limit: the model's own weights (70% base, 30% government pace), 2027; cp0.7_year0.5; at the stored links 0.27); with outside views 0.16 points (2027; cp0.7_year0.5); a GW number, as shown, 0.1 GW (Gap: chips minus usable power, 2026; cp0_go0.6).
- Largest seed move at the ends, 2029-2030: a call-table share 0.30 points (Chips are the limit: the model's own weights (70% base, 30% government pace), 2029; cp0_go0.6; at the stored links 0.23); with outside views 0.21 points (2029; cp0_go0.6); a GW number, as shown, 0.1 GW (Chips that can fill US sites, 2029; cp0.7_year0.5).
- At the stored links (seed check): a call-table share 0.27 points, with outside views 0.12 points, a GW number 0.1 GW.
- A call-table share's seed move at an end against its noise at the stored links: median 0.99 times, largest 2.40 times (30 pairs).
- Numbers with a seed move above their noise at the stored links: narrow 12 in 2026-2028 and 15 in 2029-2030; wide 20 in 2026-2028 and 21 in 2029-2030.
- Call-table numbers where the mean of the eleven seeds shows another value than the own seed: 14 (cp0_go0.6 Gap: chips minus usable power | 2026: 6.1, mean 6.2; cp0_go0.6 Gap: chips minus usable power | 2027: -3.4, mean -3.3; cp0.7_year0.5 Chips are the limit: outside views weighted in | 2027: 45.5%, mean 45%; cp0_go0.6 Usable power for AI chips | 2028: 41.1, mean 41.0; cp0_go0.6 Power switched on (grid plus on-site load) | 2029: 43.2, mean 43.1; cp0.7_year0.5 Usable power for AI chips | 2029: 43.8, mean 43.7; cp0_go0.6 Gap: chips minus usable power | 2029: -12.9, mean -12.8; cp0.7_year0.5 Chips that can fill US sites | 2030: 32.5, mean 32.4; cp0.7_year0.5 Power switched on (grid plus on-site load) | 2030: 45.4, mean 45.3; cp0_go0.6 Power switched on (grid plus on-site load) | 2030: 45.2, mean 45.1; cp0_go0.6 Usable power for AI chips | 2030: 45.5, mean 45.4; cp0_go0.6 Gap: chips minus usable power | 2030: -12.7, mean -12.6; cp0_go0.6 Chips are the limit: the model's own weights (70% base, 30% government pace) | 2030: 76.5%, mean 76%; cp0_go0.6 Break-even power switched on: chips the limit in half of runs | 2028: 27.9, mean 28.0).

## Each share of the call table: the band over the links and the seeds

As the doc shows them. Pair-links runs: the 24 runs on the model's own seed. With the seeds at the ends: those runs and the 20 runs here.

| Share | Stored | Pair-links runs | With the seeds at the ends | narrow, eleven seeds | wide, eleven seeds |
|---|---|---|---|---|---|
| Chips are the limit: base model, 2026 | 6% | 3-9% | 3-9% | 3-3.5% | 8.5-9% |
| Chips are the limit: the model's own weights (70% base, 30% government pace), 2026 | 4% | 2-7.5% | 2-7.5% | 2-2.5% | 7% |
| Chips are the limit: outside views weighted in, 2026 | 6% | 5-9% | 5-9% | 5% | 9% |
| Chips are the limit: base model, 2027 | 71% | 65-77% | 65-77% | 76-77% | 65-65.5% |
| Chips are the limit: the model's own weights (70% base, 30% government pace), 2027 | 64.5% | 60-68% | 60-68% | 68% | 60% |
| Chips are the limit: outside views weighted in, 2027 | 46% | 45-46% | 45-46% | 45-45.5% | 45.5-46% |
| Chips are the limit: base model, 2028 | 92% | 86-99% | 85.5-99% | 99% | 85.5-86% |
| Chips are the limit: the model's own weights (70% base, 30% government pace), 2028 | 90% | 83-98% | 83-98% | 98% | 83% |
| Chips are the limit: outside views weighted in, 2028 | 57% | 55-59% | 55-59% | 59% | 55% |
| Chips are the limit: base model, 2029 | 90% | 85-94% | 85-94% | 94% | 85% |
| Chips are the limit: the model's own weights (70% base, 30% government pace), 2029 | 88% | 83-93% | 83-93% | 92.5-93% | 83% |
| Chips are the limit: outside views weighted in, 2029 | 58% | 57-60% | 57-60% | 60% | 57% |
| Chips are the limit: base model, 2030 | 83% | 79-89% | 79-89% | 85.5-86% | 79% |
| Chips are the limit: the model's own weights (70% base, 30% government pace), 2030 | 81% | 76.5-86% | 76-86% | 83% | 76-76.5% |
| Chips are the limit: outside views weighted in, 2030 | 55% | 54-56% | 54-56% | 55.5-56% | 54% |

## Seed moves at the ends against the noise at the stored links

| Group | Number | Year | Noise at the stored links | narrow: move (range shown) | wide: move (range shown) |
|---|---|---|---|---|---|
| call table | Chips that can fill US sites | 2026 | 0.01 GW | 0.01 (22.3) | 0.01 (22.3) |
| call table | Power switched on (grid plus on-site load) | 2026 | 0.02 GW | 0.02 (14.7) | 0.02 (14.7) |
| call table | Usable power for AI chips | 2026 | 0.00 GW | 0.00 (16.2) | 0.00 (16.1) |
| call table | Gap: chips minus usable power | 2026 | 0.00 GW | 0.00 (6.1) | 0.10 (6.1-6.2) |
| call table | Chips are the limit: base model | 2026 | 0.07 points | 0.08 (3-3.5%) | 0.15 (8.5-9%) |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2026 | 0.05 points | 0.06 (2-2.5%) | 0.12 (7%) |
| call table | Chips are the limit: outside views weighted in | 2026 | 0.05 points | 0.04 (5%) | 0.11 (9%) |
| call table | Chips that can fill US sites | 2027 | 0.02 GW | 0.02 (28.6) | 0.02 (28.6) |
| call table | Power switched on (grid plus on-site load) | 2027 | 0.06 GW | 0.04 (28.7-28.8) | 0.07 (28.6) |
| call table | Usable power for AI chips | 2027 | 0.00 GW | 0.00 (32.1) | 0.00 (31.9) |
| call table | Gap: chips minus usable power | 2027 | 0.10 GW | 0.10 (-3.5 to -3.4) | 0.10 (-3.4 to -3.3) |
| call table | Chips are the limit: base model | 2027 | 0.23 points | 0.22 (76-77%) | 0.12 (65-65.5%) |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2027 | 0.27 points | 0.27 (68%) | 0.21 (60%) |
| call table | Chips are the limit: outside views weighted in | 2027 | 0.12 points | 0.16 (45-45.5%) | 0.13 (45.5-46%) |
| call table | Chips that can fill US sites | 2028 | 0.03 GW | 0.04 (29.0-29.1) | 0.03 (29.0-29.1) |
| call table | Power switched on (grid plus on-site load) | 2028 | 0.06 GW | 0.05 (39.7-39.8) | 0.06 (39.4-39.5) |
| call table | Usable power for AI chips | 2028 | 0.10 GW | 0.10 (41.3-41.4) | 0.10 (41.0-41.1) |
| call table | Gap: chips minus usable power | 2028 | 0.00 GW | 0.00 (-12.1) | 0.10 (-11.9 to -11.8) |
| call table | Chips are the limit: base model | 2028 | 0.18 points | 0.03 (99%) | 0.14 (85.5-86%) |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2028 | 0.18 points | 0.06 (98%) | 0.18 (83%) |
| call table | Chips are the limit: outside views weighted in | 2028 | 0.10 points | 0.04 (59%) | 0.16 (55%) |
| call table | Chips that can fill US sites | 2029 | 0.04 GW | 0.05 (30.5-30.6) | 0.04 (30.6) |
| call table | Power switched on (grid plus on-site load) | 2029 | 0.10 GW | 0.09 (43.2-43.3) | 0.13 (43.1-43.2) |
| call table | Usable power for AI chips | 2029 | 0.10 GW | 0.10 (43.7-43.8) | 0.10 (43.5-43.6) |
| call table | Gap: chips minus usable power | 2029 | 0.10 GW | 0.00 (-13.0) | 0.10 (-12.9 to -12.8) |
| call table | Chips are the limit: base model | 2029 | 0.21 points | 0.10 (94%) | 0.26 (85%) |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2029 | 0.23 points | 0.09 (92.5-93%) | 0.30 (83%) |
| call table | Chips are the limit: outside views weighted in | 2029 | 0.09 points | 0.08 (60%) | 0.21 (57%) |
| call table | Chips that can fill US sites | 2030 | 0.09 GW | 0.09 (32.4-32.5) | 0.09 (32.4-32.5) |
| call table | Power switched on (grid plus on-site load) | 2030 | 0.08 GW | 0.06 (45.3-45.4) | 0.13 (45.1-45.2) |
| call table | Usable power for AI chips | 2030 | 0.10 GW | 0.10 (45.6-45.7) | 0.10 (45.4-45.5) |
| call table | Gap: chips minus usable power | 2030 | 0.00 GW | 0.10 (-12.9 to -12.8) | 0.10 (-12.7 to -12.6) |
| call table | Chips are the limit: base model | 2030 | 0.26 points | 0.22 (85.5-86%) | 0.22 (79%) |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2030 | 0.25 points | 0.21 (83%) | 0.24 (76-76.5%) |
| call table | Chips are the limit: outside views weighted in | 2030 | 0.10 points | 0.12 (55.5-56%) | 0.12 (54%) |
| call table | Break-even power switched on: chips the limit in half of runs | 2027 | 0.00 GW | 0.00 (25.9) | 0.00 (25.9) |
| call table | Break-even power switched on: chips the limit in half of runs | 2028 | 0.00 GW | 0.00 (28.0) | 0.10 (27.9-28.0) |
| ranges | Chips that can fill US sites, P10 | 2026 | 0.10 GW | 0.10 (20.4-20.5) | 0.10 (20.4-20.5) |
| ranges | Chips that can fill US sites, P90 | 2026 | 0.00 GW | 0.00 (24.3) | 0.00 (24.3) |
| ranges | Power switched on (grid plus on-site load), P10 | 2026 | 0.00 GW | 0.00 (11.6) | 0.00 (11.3) |
| ranges | Power switched on (grid plus on-site load), P90 | 2026 | 0.10 GW | 0.10 (18.7-18.8) | 0.10 (19.1-19.2) |
| ranges | Usable power for AI chips, P10 | 2026 | 0.10 GW | 0.00 (12.5) | 0.00 (12.0) |
| ranges | Usable power for AI chips, P90 | 2026 | 0.10 GW | 0.10 (20.9-21.0) | 0.00 (21.6) |
| ranges | Gap: chips minus usable power, P10 | 2026 | 0.00 GW | 0.10 (2.0-2.1) | 0.00 (0.4) |
| ranges | Gap: chips minus usable power, P90 | 2026 | 0.10 GW | 0.10 (9.2-9.3) | 0.00 (10.8) |
| other blends | Chips are the limit: outside view | 2026 | 0.04 points | 0.05 (7%) | 0.09 (10%) |
| other blends | Chips are the limit: equal weights | 2026 | 0.10 points | 0.07 (13-13.5%) | 0.11 (16%) |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2026 | 0.10 points | 0.10 (6.5-7%) | 0.10 (10%) |
| four worlds | Chips are the limit: Money is ample, power arrives | 2026 | 0.10 points | 0.10 (6.5-7%) | 0.10 (10%) |
| four worlds | Chips are the limit: Money is ample, power is slow | 2026 | 0.10 points | 0.10 (2%) | 0.10 (6%) |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2026 | 0.10 points | 0.10 (2%) | 0.10 (6%) |
| ranges | Chips that can fill US sites, P10 | 2027 | 0.00 GW | 0.00 (24.8) | 0.00 (24.8) |
| ranges | Chips that can fill US sites, P90 | 2027 | 0.00 GW | 0.00 (32.7) | 0.00 (32.7) |
| ranges | Power switched on (grid plus on-site load), P10 | 2027 | 0.10 GW | 0.10 (21.8-21.9) | 0.00 (20.5) |
| ranges | Power switched on (grid plus on-site load), P90 | 2027 | 0.10 GW | 0.10 (37.3-37.4) | 0.10 (38.8-39.0) |
| ranges | Usable power for AI chips, P10 | 2027 | 0.10 GW | 0.10 (24.3-24.4) | 0.00 (22.7) |
| ranges | Usable power for AI chips, P90 | 2027 | 0.10 GW | 0.10 (41.6-41.7) | 0.10 (43.5-43.6) |
| ranges | Gap: chips minus usable power, P10 | 2027 | 0.10 GW | 0.10 (-11.0 to -10.9) | 0.10 (-15.6 to -15.5) |
| ranges | Gap: chips minus usable power, P90 | 2027 | 0.10 GW | 0.10 (2.3-2.4) | 0.10 (6.7-6.8) |
| other blends | Chips are the limit: outside view | 2027 | 0.07 points | 0.10 (28%) | 0.07 (34%) |
| other blends | Chips are the limit: equal weights | 2027 | 0.08 points | 0.11 (48%) | 0.08 (48.5-49%) |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2027 | 0.20 points | 0.20 (70%) | 0.20 (63%) |
| four worlds | Chips are the limit: Money is ample, power arrives | 2027 | 0.30 points | 0.40 (56-56.5%) | 0.20 (55%) |
| four worlds | Chips are the limit: Money is ample, power is slow | 2027 | 0.20 points | 0.20 (7%) | 0.10 (16%) |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2027 | 0.20 points | 0.20 (14%) | 0.10 (23%) |
| ranges | Chips that can fill US sites, P10 | 2028 | 0.10 GW | 0.00 (23.1) | 0.10 (23.0-23.1) |
| ranges | Chips that can fill US sites, P90 | 2028 | 0.10 GW | 0.10 (35.9-36.0) | 0.10 (35.9-36.0) |
| ranges | Power switched on (grid plus on-site load), P10 | 2028 | 0.10 GW | 0.10 (29.5-29.6) | 0.10 (27.4-27.5) |
| ranges | Power switched on (grid plus on-site load), P90 | 2028 | 0.10 GW | 0.10 (52.4-52.5) | 0.20 (54.7-54.9) |
| ranges | Usable power for AI chips, P10 | 2028 | 0.10 GW | 0.10 (30.7-30.8) | 0.10 (28.6-28.7) |
| ranges | Usable power for AI chips, P90 | 2028 | 0.10 GW | 0.10 (54.3-54.4) | 0.20 (56.7-56.9) |
| ranges | Gap: chips minus usable power, P10 | 2028 | 0.10 GW | 0.10 (-21.2 to -21.1) | 0.20 (-28.8 to -28.6) |
| ranges | Gap: chips minus usable power, P90 | 2028 | 0.10 GW | 0.00 (-5.1) | 0.10 (2.2-2.3) |
| other blends | Chips are the limit: outside view | 2028 | 0.06 points | 0.04 (33.5-34%) | 0.15 (36%) |
| other blends | Chips are the limit: equal weights | 2028 | 0.07 points | 0.03 (55%) | 0.11 (53%) |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2028 | 0.20 points | 0.10 (98%) | 0.10 (83-83.5%) |
| four worlds | Chips are the limit: Money is ample, power arrives | 2028 | 0.20 points | 0.10 (71%) | 0.30 (63-64%) |
| four worlds | Chips are the limit: Money is ample, power is slow | 2028 | 0.10 points | 0.00 (2%) | 0.20 (9%) |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2028 | 0.10 points | 0.30 (13.5-14%) | 0.30 (26%) |
| ranges | Chips that can fill US sites, P10 | 2029 | 0.10 GW | 0.10 (22.5-22.6) | 0.10 (22.1-22.2) |
| ranges | Chips that can fill US sites, P90 | 2029 | 0.10 GW | 0.10 (40.5-40.6) | 0.10 (41.2-41.4) |
| ranges | Power switched on (grid plus on-site load), P10 | 2029 | 0.10 GW | 0.10 (33.2-33.3) | 0.10 (31.4-31.5) |
| ranges | Power switched on (grid plus on-site load), P90 | 2029 | 0.10 GW | 0.20 (55.6-55.8) | 0.10 (57.6-57.8) |
| ranges | Usable power for AI chips, P10 | 2029 | 0.00 GW | 0.10 (33.5-33.6) | 0.10 (31.8-31.9) |
| ranges | Usable power for AI chips, P90 | 2029 | 0.20 GW | 0.10 (56.3-56.4) | 0.10 (58.2-58.3) |
| ranges | Gap: chips minus usable power, P10 | 2029 | 0.10 GW | 0.10 (-24.7 to -24.6) | 0.20 (-29.8 to -29.6) |
| ranges | Gap: chips minus usable power, P90 | 2029 | 0.10 GW | 0.10 (-2.4 to -2.3) | 0.10 (2.8-3.0) |
| other blends | Chips are the limit: outside view | 2029 | 0.06 points | 0.08 (37.5-38%) | 0.12 (39%) |
| other blends | Chips are the limit: equal weights | 2029 | 0.06 points | 0.06 (56%) | 0.13 (55%) |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2029 | 0.20 points | 0.10 (93%) | 0.30 (84%) |
| four worlds | Chips are the limit: Money is ample, power arrives | 2029 | 0.30 points | 0.10 (70.5-71%) | 0.40 (65%) |
| four worlds | Chips are the limit: Money is ample, power is slow | 2029 | 0.20 points | 0.10 (6-6.5%) | 0.20 (12-12.5%) |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2029 | 0.40 points | 0.20 (25.5-26%) | 0.40 (29.5-30%) |
| ranges | Chips that can fill US sites, P10 | 2030 | 0.00 GW | 0.10 (22.4-22.5) | 0.00 (21.8) |
| ranges | Chips that can fill US sites, P90 | 2030 | 0.10 GW | 0.10 (45.9-46.0) | 0.10 (47.1-47.3) |
| ranges | Power switched on (grid plus on-site load), P10 | 2030 | 0.10 GW | 0.10 (33.7-33.8) | 0.10 (31.7-31.8) |
| ranges | Power switched on (grid plus on-site load), P90 | 2030 | 0.10 GW | 0.20 (59.7-59.9) | 0.20 (61.9-62.1) |
| ranges | Usable power for AI chips, P10 | 2030 | 0.00 GW | 0.10 (32.2-32.3) | 0.10 (30.7-30.8) |
| ranges | Usable power for AI chips, P90 | 2030 | 0.20 GW | 0.10 (63.2-63.3) | 0.20 (64.6-64.8) |
| ranges | Gap: chips minus usable power, P10 | 2030 | 0.10 GW | 0.10 (-30.3 to -30.2) | 0.20 (-34.8 to -34.6) |
| ranges | Gap: chips minus usable power, P90 | 2030 | 0.10 GW | 0.20 (2.5-2.7) | 0.10 (7.7-7.9) |
| other blends | Chips are the limit: outside view | 2030 | 0.10 points | 0.15 (37%) | 0.11 (38-38.5%) |
| other blends | Chips are the limit: equal weights | 2030 | 0.06 points | 0.10 (54%) | 0.08 (53%) |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2030 | 0.20 points | 0.20 (84%) | 0.30 (77-78%) |
| four worlds | Chips are the limit: Money is ample, power arrives | 2030 | 0.10 points | 0.20 (63%) | 0.30 (60%) |
| four worlds | Chips are the limit: Money is ample, power is slow | 2030 | 0.20 points | 0.10 (11%) | 0.20 (16%) |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2030 | 0.20 points | 0.30 (28%) | 0.30 (31%) |
