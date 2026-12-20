# Seed check (WP115)

The gap model and the reconciliation, run again with 10 other seeds (20270101 to 20270110) beside the model's own seed (20261208). Written by rebuild/seed_check.py; every value is in rebuild/out/seed_check.json.

- Our seed gives the stored outputs: gap results yes, reconciliation yes (apart from the path it records).
- Shown values that hold on every seed: 54 of 107 numbers; 24 of 37 in the call table.
- Largest move of a call-table share: 0.27 points (Chips are the limit: the model's own weights (70% base, 30% government pace), 2027).
- Largest move of a reconciled share: 0.12 points (Chips are the limit: outside views weighted in, 2027).
- Largest move of a call-table GW number: 0.10 GW (Power switched on (grid plus on-site load), 2029).
- Largest move of a share of any group: 0.40 points (Chips are the limit: Money caps chips, power is slow, 2029).
- Largest move of a GW number of any group: 0.20 GW (Usable power for AI chips, P90, 2029).
- Call-table shares whose whole percent changes with the seed: 1 (Chips are the limit: the model's own weights (70% base, 30% government pace) | 2027).
- Call-table numbers where the mean of all seeds shows another value than ours: 6 (Gap: chips minus usable power | 2027: -3.6, mean -3.5; Usable power for AI chips | 2028: 41.4, mean 41.3; Power switched on (grid plus on-site load) | 2029: 43.4, mean 43.3; Usable power for AI chips | 2029: 43.8, mean 43.7; Gap: chips minus usable power | 2029: -13.1, mean -13.0; Power switched on (grid plus on-site load) | 2030: 45.4, mean 45.3).
- Stores that do not round from their raw value: 0.

A share moves in points; a GW number in GW. "Read" says whether the spread is of the raw value (the script's own unrounded result) or of the stored value. The mean of all seeds (for a number read as stored, the mean of the stores) is the best guess of the value with no noise from the draws.

## Shown values that change with the seed

| Group | Number | Year | Ours | Other seeds show | Read | Ours, value | Others, range | Mean of all seeds shows | Largest move |
|---|---|---|---|---|---|---|---|---|---|
| call table | Chips are the limit: base model | 2026 | 6% | 6% x8; 5.5% x2 | raw | 5.608 | 5.535 to 5.670 | 6% | 0.07 points |
| call table | Power switched on (grid plus on-site load) | 2027 | 28.8 | 28.8 x9; 28.7 x1 | raw | 28.798 | 28.740 to 28.793 | 28.8 | 0.06 GW |
| call table | Gap: chips minus usable power | 2027 | -3.6 | -3.5 x10 | stored | -3.600 | -3.500 to -3.500 | -3.5 | 0.10 GW |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2027 | 64.5% | 64% x5; 64.5% x4; 65% x1 | raw | 64.532 | 64.264 to 64.568 | 64.5% | 0.27 points |
| call table | Chips that can fill US sites | 2028 | 29.1 | 29.1 x9; 29.0 x1 | raw | 29.069 | 29.040 to 29.094 | 29.1 | 0.03 GW |
| call table | Power switched on (grid plus on-site load) | 2028 | 39.8 | 39.8 x8; 39.7 x2 | raw | 39.794 | 39.735 to 39.807 | 39.8 | 0.06 GW |
| call table | Usable power for AI chips | 2028 | 41.4 | 41.3 x10 | stored | 41.400 | 41.300 to 41.300 | 41.3 | 0.10 GW |
| call table | Power switched on (grid plus on-site load) | 2029 | 43.4 | 43.3 x10 | raw | 43.366 | 43.265 to 43.343 | 43.3 | 0.10 GW |
| call table | Usable power for AI chips | 2029 | 43.8 | 43.7 x6; 43.8 x4 | stored | 43.800 | 43.700 to 43.800 | 43.7 | 0.10 GW |
| call table | Gap: chips minus usable power | 2029 | -13.1 | -13.0 x10 | stored | -13.100 | -13.000 to -13.000 | -13.0 | 0.10 GW |
| call table | Chips that can fill US sites | 2030 | 32.5 | 32.5 x7; 32.4 x3 | raw | 32.513 | 32.423 to 32.504 | 32.5 | 0.09 GW |
| call table | Power switched on (grid plus on-site load) | 2030 | 45.4 | 45.3 x7; 45.4 x3 | raw | 45.397 | 45.314 to 45.387 | 45.3 | 0.08 GW |
| call table | Usable power for AI chips | 2030 | 45.7 | 45.7 x6; 45.6 x4 | stored | 45.700 | 45.600 to 45.700 | 45.7 | 0.10 GW |
| ranges | Chips that can fill US sites, P10 | 2026 | 20.4 | 20.4 x9; 20.5 x1 | stored | 20.400 | 20.400 to 20.500 | 20.4 | 0.10 GW |
| ranges | Power switched on (grid plus on-site load), P90 | 2026 | 18.8 | 18.8 x8; 18.7 x2 | stored | 18.800 | 18.700 to 18.800 | 18.8 | 0.10 GW |
| ranges | Usable power for AI chips, P10 | 2026 | 12.4 | 12.4 x7; 12.5 x3 | stored | 12.400 | 12.400 to 12.500 | 12.4 | 0.10 GW |
| ranges | Usable power for AI chips, P90 | 2026 | 21.1 | 21.1 x9; 21.0 x1 | stored | 21.100 | 21.000 to 21.100 | 21.1 | 0.10 GW |
| ranges | Gap: chips minus usable power, P90 | 2026 | 10.0 | 10.0 x9; 9.9 x1 | stored | 10.000 | 9.900 to 10.000 | 10.0 | 0.10 GW |
| four worlds | Chips are the limit: Money is ample, power is slow | 2026 | 3.5% | 3.5% x9; 3% x1 | stored | 3.500 | 3.400 to 3.500 | 3.5% | 0.10 points |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2026 | 3.5% | 3.5% x9; 3% x1 | stored | 3.500 | 3.400 to 3.500 | 3.5% | 0.10 points |
| ranges | Power switched on (grid plus on-site load), P10 | 2027 | 21.9 | 21.8 x9; 21.9 x1 | stored | 21.900 | 21.800 to 21.900 | 21.8 | 0.10 GW |
| ranges | Power switched on (grid plus on-site load), P90 | 2027 | 37.4 | 37.4 x5; 37.3 x5 | stored | 37.400 | 37.300 to 37.400 | 37.4 | 0.10 GW |
| ranges | Usable power for AI chips, P10 | 2027 | 24.3 | 24.3 x6; 24.2 x4 | stored | 24.300 | 24.200 to 24.300 | 24.3 | 0.10 GW |
| ranges | Usable power for AI chips, P90 | 2027 | 41.8 | 41.8 x9; 41.9 x1 | stored | 41.800 | 41.800 to 41.900 | 41.8 | 0.10 GW |
| ranges | Gap: chips minus usable power, P10 | 2027 | -12.8 | -12.8 x7; -12.7 x2; -12.9 x1 | stored | -12.800 | -12.900 to -12.700 | -12.8 | 0.10 GW |
| ranges | Gap: chips minus usable power, P90 | 2027 | 4.2 | 4.2 x9; 4.3 x1 | stored | 4.200 | 4.200 to 4.300 | 4.2 | 0.10 GW |
| four worlds | Chips are the limit: Money is ample, power is slow | 2027 | 11% | 11% x9; 11.5% x1 | stored | 11.300 | 11.300 to 11.500 | 11% | 0.20 points |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2027 | 18% | 18% x6; 18.5% x4 | stored | 18.300 | 18.300 to 18.500 | 18% | 0.20 points |
| ranges | Chips that can fill US sites, P10 | 2028 | 23.1 | 23.1 x9; 23.0 x1 | stored | 23.100 | 23.000 to 23.100 | 23.1 | 0.10 GW |
| ranges | Chips that can fill US sites, P90 | 2028 | 35.9 | 35.9 x9; 36.0 x1 | stored | 35.900 | 35.900 to 36.000 | 35.9 | 0.10 GW |
| ranges | Power switched on (grid plus on-site load), P10 | 2028 | 29.6 | 29.6 x6; 29.5 x4 | stored | 29.600 | 29.500 to 29.600 | 29.6 | 0.10 GW |
| ranges | Power switched on (grid plus on-site load), P90 | 2028 | 52.4 | 52.4 x9; 52.3 x1 | stored | 52.400 | 52.300 to 52.400 | 52.4 | 0.10 GW |
| ranges | Usable power for AI chips, P10 | 2028 | 30.8 | 30.8 x7; 30.7 x3 | stored | 30.800 | 30.700 to 30.800 | 30.8 | 0.10 GW |
| ranges | Usable power for AI chips, P90 | 2028 | 54.4 | 54.4 x5; 54.3 x5 | stored | 54.400 | 54.300 to 54.400 | 54.4 | 0.10 GW |
| ranges | Gap: chips minus usable power, P10 | 2028 | -25.1 | -25.1 x5; -25.0 x5 | stored | -25.100 | -25.100 to -25.000 | -25.1 | 0.10 GW |
| ranges | Gap: chips minus usable power, P90 | 2028 | -1.2 | -1.1 x5; -1.2 x5 | stored | -1.200 | -1.200 to -1.100 | -1.2 | 0.10 GW |
| ranges | Chips that can fill US sites, P10 | 2029 | 22.1 | 22.1 x5; 22.2 x5 | stored | 22.100 | 22.100 to 22.200 | 22.1 | 0.10 GW |
| ranges | Chips that can fill US sites, P90 | 2029 | 41.3 | 41.3 x5; 41.2 x4; 41.4 x1 | stored | 41.300 | 41.200 to 41.400 | 41.3 | 0.10 GW |
| ranges | Power switched on (grid plus on-site load), P10 | 2029 | 33.3 | 33.3 x8; 33.2 x2 | stored | 33.300 | 33.200 to 33.300 | 33.3 | 0.10 GW |
| ranges | Power switched on (grid plus on-site load), P90 | 2029 | 55.7 | 55.7 x7; 55.6 x2; 55.8 x1 | stored | 55.700 | 55.600 to 55.800 | 55.7 | 0.10 GW |
| ranges | Usable power for AI chips, P90 | 2029 | 56.4 | 56.3 x7; 56.4 x2; 56.2 x1 | stored | 56.400 | 56.200 to 56.400 | 56.3 | 0.20 GW |
| ranges | Gap: chips minus usable power, P10 | 2029 | -26.7 | -26.7 x6; -26.6 x4 | stored | -26.700 | -26.700 to -26.600 | -26.7 | 0.10 GW |
| ranges | Gap: chips minus usable power, P90 | 2029 | -0.0 | 0.0 x5; 0.1 x4; -0.0 x1 | stored | -0.000 | 0.000 to 0.100 | 0.0 | 0.10 GW |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2029 | 89% | 88.5% x6; 89% x2; 88% x2 | stored | 88.600 | 88.400 to 88.600 | 88.5% | 0.20 points |
| ranges | Chips that can fill US sites, P90 | 2030 | 47.2 | 47.2 x7; 47.3 x2; 47.1 x1 | stored | 47.200 | 47.100 to 47.300 | 47.2 | 0.10 GW |
| ranges | Power switched on (grid plus on-site load), P10 | 2030 | 33.8 | 33.8 x9; 33.9 x1 | stored | 33.800 | 33.800 to 33.900 | 33.8 | 0.10 GW |
| ranges | Power switched on (grid plus on-site load), P90 | 2030 | 59.8 | 59.7 x8; 59.8 x2 | stored | 59.800 | 59.700 to 59.800 | 59.7 | 0.10 GW |
| ranges | Usable power for AI chips, P90 | 2030 | 62.2 | 62.1 x6; 62.0 x3; 62.2 x1 | stored | 62.200 | 62.000 to 62.200 | 62.1 | 0.20 GW |
| ranges | Gap: chips minus usable power, P10 | 2030 | -31.0 | -31.0 x8; -30.9 x2 | stored | -31.000 | -31.000 to -30.900 | -31.0 | 0.10 GW |
| ranges | Gap: chips minus usable power, P90 | 2030 | 4.5 | 4.5 x6; 4.6 x4 | stored | 4.500 | 4.500 to 4.600 | 4.5 | 0.10 GW |
| other blends | Chips are the limit: equal weights | 2030 | 53.5% | 54% x7; 53.5% x3 | raw | 53.547 | 53.488 to 53.599 | 53.5% | 0.06 points |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2030 | 81.5% | 81% x7; 82% x2; 81.5% x1 | stored | 81.500 | 81.300 to 81.600 | 81% | 0.20 points |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2030 | 29% | 29% x6; 29.5% x4 | stored | 29.300 | 29.300 to 29.500 | 29% | 0.20 points |

## All numbers: call table

| Group | Number | Year | Ours | Other seeds show | Read | Ours, value | Others, range | Mean of all seeds shows | Largest move |
|---|---|---|---|---|---|---|---|---|---|
| call table | Chips that can fill US sites | 2026 | 22.3 | 22.3 x10 | raw | 22.310 | 22.306 to 22.317 | 22.3 | 0.01 GW |
| call table | Power switched on (grid plus on-site load) | 2026 | 14.7 | 14.7 x10 | raw | 14.729 | 14.704 to 14.714 | 14.7 | 0.02 GW |
| call table | Usable power for AI chips | 2026 | 16.2 | 16.2 x10 | stored | 16.200 | 16.200 to 16.200 | 16.2 | 0.00 GW |
| call table | Gap: chips minus usable power | 2026 | 6.1 | 6.1 x10 | stored | 6.100 | 6.100 to 6.100 | 6.1 | 0.00 GW |
| call table | Chips are the limit: base model | 2026 | 6% | 6% x8; 5.5% x2 | raw | 5.608 | 5.535 to 5.670 | 6% | 0.07 points |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2026 | 4% | 4% x10 | raw | 4.227 | 4.176 to 4.278 | 4% | 0.05 points |
| call table | Chips are the limit: outside views weighted in | 2026 | 6% | 6% x10 | raw | 6.347 | 6.301 to 6.394 | 6% | 0.05 points |
| call table | Chips that can fill US sites | 2027 | 28.6 | 28.6 x10 | raw | 28.597 | 28.588 to 28.614 | 28.6 | 0.02 GW |
| call table | Power switched on (grid plus on-site load) | 2027 | 28.8 | 28.8 x9; 28.7 x1 | raw | 28.798 | 28.740 to 28.793 | 28.8 | 0.06 GW |
| call table | Usable power for AI chips | 2027 | 32.1 | 32.1 x10 | stored | 32.100 | 32.100 to 32.100 | 32.1 | 0.00 GW |
| call table | Gap: chips minus usable power | 2027 | -3.6 | -3.5 x10 | stored | -3.600 | -3.500 to -3.500 | -3.5 | 0.10 GW |
| call table | Chips are the limit: base model | 2027 | 71% | 71% x10 | raw | 71.224 | 70.992 to 71.267 | 71% | 0.23 points |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2027 | 64.5% | 64% x5; 64.5% x4; 65% x1 | raw | 64.532 | 64.264 to 64.568 | 64.5% | 0.27 points |
| call table | Chips are the limit: outside views weighted in | 2027 | 46% | 46% x10 | raw | 45.818 | 45.695 to 45.836 | 46% | 0.12 points |
| call table | Chips that can fill US sites | 2028 | 29.1 | 29.1 x9; 29.0 x1 | raw | 29.069 | 29.040 to 29.094 | 29.1 | 0.03 GW |
| call table | Power switched on (grid plus on-site load) | 2028 | 39.8 | 39.8 x8; 39.7 x2 | raw | 39.794 | 39.735 to 39.807 | 39.8 | 0.06 GW |
| call table | Usable power for AI chips | 2028 | 41.4 | 41.3 x10 | stored | 41.400 | 41.300 to 41.300 | 41.3 | 0.10 GW |
| call table | Gap: chips minus usable power | 2028 | -12.2 | -12.2 x10 | stored | -12.200 | -12.200 to -12.200 | -12.2 | 0.00 GW |
| call table | Chips are the limit: base model | 2028 | 92% | 92% x10 | raw | 92.358 | 92.175 to 92.367 | 92% | 0.18 points |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2028 | 90% | 90% x10 | raw | 89.782 | 89.603 to 89.785 | 90% | 0.18 points |
| call table | Chips are the limit: outside views weighted in | 2028 | 57% | 57% x10 | raw | 56.877 | 56.775 to 56.852 | 57% | 0.10 points |
| call table | Chips that can fill US sites | 2029 | 30.6 | 30.6 x10 | raw | 30.599 | 30.556 to 30.633 | 30.6 | 0.04 GW |
| call table | Power switched on (grid plus on-site load) | 2029 | 43.4 | 43.3 x10 | raw | 43.366 | 43.265 to 43.343 | 43.3 | 0.10 GW |
| call table | Usable power for AI chips | 2029 | 43.8 | 43.7 x6; 43.8 x4 | stored | 43.800 | 43.700 to 43.800 | 43.7 | 0.10 GW |
| call table | Gap: chips minus usable power | 2029 | -13.1 | -13.0 x10 | stored | -13.100 | -13.000 to -13.000 | -13.0 | 0.10 GW |
| call table | Chips are the limit: base model | 2029 | 90% | 90% x10 | raw | 90.007 | 89.795 to 90.063 | 90% | 0.21 points |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2029 | 88% | 88% x10 | raw | 88.240 | 88.014 to 88.266 | 88% | 0.23 points |
| call table | Chips are the limit: outside views weighted in | 2029 | 58% | 58% x10 | raw | 58.407 | 58.318 to 58.428 | 58% | 0.09 points |
| call table | Chips that can fill US sites | 2030 | 32.5 | 32.5 x7; 32.4 x3 | raw | 32.513 | 32.423 to 32.504 | 32.5 | 0.09 GW |
| call table | Power switched on (grid plus on-site load) | 2030 | 45.4 | 45.3 x7; 45.4 x3 | raw | 45.397 | 45.314 to 45.387 | 45.3 | 0.08 GW |
| call table | Usable power for AI chips | 2030 | 45.7 | 45.7 x6; 45.6 x4 | stored | 45.700 | 45.600 to 45.700 | 45.7 | 0.10 GW |
| call table | Gap: chips minus usable power | 2030 | -12.9 | -12.9 x10 | stored | -12.900 | -12.900 to -12.900 | -12.9 | 0.00 GW |
| call table | Chips are the limit: base model | 2030 | 83% | 83% x10 | raw | 83.197 | 82.938 to 83.240 | 83% | 0.26 points |
| call table | Chips are the limit: the model's own weights (70% base, 30% government pace) | 2030 | 81% | 81% x10 | raw | 80.814 | 80.565 to 80.847 | 81% | 0.25 points |
| call table | Chips are the limit: outside views weighted in | 2030 | 55% | 55% x10 | raw | 55.029 | 54.927 to 55.098 | 55% | 0.10 points |
| call table | Break-even power switched on: chips the limit in half of runs | 2027 | 25.9 | 25.9 x10 | stored | 25.900 | 25.900 to 25.900 | 25.9 | 0.00 GW |
| call table | Break-even power switched on: chips the limit in half of runs | 2028 | 27.9 | 27.9 x10 | stored | 27.900 | 27.900 to 27.900 | 27.9 | 0.00 GW |

## All numbers: ranges

| Group | Number | Year | Ours | Other seeds show | Read | Ours, value | Others, range | Mean of all seeds shows | Largest move |
|---|---|---|---|---|---|---|---|---|---|
| ranges | Chips that can fill US sites, P10 | 2026 | 20.4 | 20.4 x9; 20.5 x1 | stored | 20.400 | 20.400 to 20.500 | 20.4 | 0.10 GW |
| ranges | Chips that can fill US sites, P90 | 2026 | 24.3 | 24.3 x10 | stored | 24.300 | 24.300 to 24.300 | 24.3 | 0.00 GW |
| ranges | Power switched on (grid plus on-site load), P10 | 2026 | 11.6 | 11.6 x10 | stored | 11.600 | 11.600 to 11.600 | 11.6 | 0.00 GW |
| ranges | Power switched on (grid plus on-site load), P90 | 2026 | 18.8 | 18.8 x8; 18.7 x2 | stored | 18.800 | 18.700 to 18.800 | 18.8 | 0.10 GW |
| ranges | Usable power for AI chips, P10 | 2026 | 12.4 | 12.4 x7; 12.5 x3 | stored | 12.400 | 12.400 to 12.500 | 12.4 | 0.10 GW |
| ranges | Usable power for AI chips, P90 | 2026 | 21.1 | 21.1 x9; 21.0 x1 | stored | 21.100 | 21.000 to 21.100 | 21.1 | 0.10 GW |
| ranges | Gap: chips minus usable power, P10 | 2026 | 1.3 | 1.3 x10 | stored | 1.300 | 1.300 to 1.300 | 1.3 | 0.00 GW |
| ranges | Gap: chips minus usable power, P90 | 2026 | 10.0 | 10.0 x9; 9.9 x1 | stored | 10.000 | 9.900 to 10.000 | 10.0 | 0.10 GW |
| ranges | Chips that can fill US sites, P10 | 2027 | 24.8 | 24.8 x10 | stored | 24.800 | 24.800 to 24.800 | 24.8 | 0.00 GW |
| ranges | Chips that can fill US sites, P90 | 2027 | 32.7 | 32.7 x10 | stored | 32.700 | 32.700 to 32.700 | 32.7 | 0.00 GW |
| ranges | Power switched on (grid plus on-site load), P10 | 2027 | 21.9 | 21.8 x9; 21.9 x1 | stored | 21.900 | 21.800 to 21.900 | 21.8 | 0.10 GW |
| ranges | Power switched on (grid plus on-site load), P90 | 2027 | 37.4 | 37.4 x5; 37.3 x5 | stored | 37.400 | 37.300 to 37.400 | 37.4 | 0.10 GW |
| ranges | Usable power for AI chips, P10 | 2027 | 24.3 | 24.3 x6; 24.2 x4 | stored | 24.300 | 24.200 to 24.300 | 24.3 | 0.10 GW |
| ranges | Usable power for AI chips, P90 | 2027 | 41.8 | 41.8 x9; 41.9 x1 | stored | 41.800 | 41.800 to 41.900 | 41.8 | 0.10 GW |
| ranges | Gap: chips minus usable power, P10 | 2027 | -12.8 | -12.8 x7; -12.7 x2; -12.9 x1 | stored | -12.800 | -12.900 to -12.700 | -12.8 | 0.10 GW |
| ranges | Gap: chips minus usable power, P90 | 2027 | 4.2 | 4.2 x9; 4.3 x1 | stored | 4.200 | 4.200 to 4.300 | 4.2 | 0.10 GW |
| ranges | Chips that can fill US sites, P10 | 2028 | 23.1 | 23.1 x9; 23.0 x1 | stored | 23.100 | 23.000 to 23.100 | 23.1 | 0.10 GW |
| ranges | Chips that can fill US sites, P90 | 2028 | 35.9 | 35.9 x9; 36.0 x1 | stored | 35.900 | 35.900 to 36.000 | 35.9 | 0.10 GW |
| ranges | Power switched on (grid plus on-site load), P10 | 2028 | 29.6 | 29.6 x6; 29.5 x4 | stored | 29.600 | 29.500 to 29.600 | 29.6 | 0.10 GW |
| ranges | Power switched on (grid plus on-site load), P90 | 2028 | 52.4 | 52.4 x9; 52.3 x1 | stored | 52.400 | 52.300 to 52.400 | 52.4 | 0.10 GW |
| ranges | Usable power for AI chips, P10 | 2028 | 30.8 | 30.8 x7; 30.7 x3 | stored | 30.800 | 30.700 to 30.800 | 30.8 | 0.10 GW |
| ranges | Usable power for AI chips, P90 | 2028 | 54.4 | 54.4 x5; 54.3 x5 | stored | 54.400 | 54.300 to 54.400 | 54.4 | 0.10 GW |
| ranges | Gap: chips minus usable power, P10 | 2028 | -25.1 | -25.1 x5; -25.0 x5 | stored | -25.100 | -25.100 to -25.000 | -25.1 | 0.10 GW |
| ranges | Gap: chips minus usable power, P90 | 2028 | -1.2 | -1.1 x5; -1.2 x5 | stored | -1.200 | -1.200 to -1.100 | -1.2 | 0.10 GW |
| ranges | Chips that can fill US sites, P10 | 2029 | 22.1 | 22.1 x5; 22.2 x5 | stored | 22.100 | 22.100 to 22.200 | 22.1 | 0.10 GW |
| ranges | Chips that can fill US sites, P90 | 2029 | 41.3 | 41.3 x5; 41.2 x4; 41.4 x1 | stored | 41.300 | 41.200 to 41.400 | 41.3 | 0.10 GW |
| ranges | Power switched on (grid plus on-site load), P10 | 2029 | 33.3 | 33.3 x8; 33.2 x2 | stored | 33.300 | 33.200 to 33.300 | 33.3 | 0.10 GW |
| ranges | Power switched on (grid plus on-site load), P90 | 2029 | 55.7 | 55.7 x7; 55.6 x2; 55.8 x1 | stored | 55.700 | 55.600 to 55.800 | 55.7 | 0.10 GW |
| ranges | Usable power for AI chips, P10 | 2029 | 33.6 | 33.6 x10 | stored | 33.600 | 33.600 to 33.600 | 33.6 | 0.00 GW |
| ranges | Usable power for AI chips, P90 | 2029 | 56.4 | 56.3 x7; 56.4 x2; 56.2 x1 | stored | 56.400 | 56.200 to 56.400 | 56.3 | 0.20 GW |
| ranges | Gap: chips minus usable power, P10 | 2029 | -26.7 | -26.7 x6; -26.6 x4 | stored | -26.700 | -26.700 to -26.600 | -26.7 | 0.10 GW |
| ranges | Gap: chips minus usable power, P90 | 2029 | -0.0 | 0.0 x5; 0.1 x4; -0.0 x1 | stored | -0.000 | 0.000 to 0.100 | 0.0 | 0.10 GW |
| ranges | Chips that can fill US sites, P10 | 2030 | 21.8 | 21.8 x10 | stored | 21.800 | 21.800 to 21.800 | 21.8 | 0.00 GW |
| ranges | Chips that can fill US sites, P90 | 2030 | 47.2 | 47.2 x7; 47.3 x2; 47.1 x1 | stored | 47.200 | 47.100 to 47.300 | 47.2 | 0.10 GW |
| ranges | Power switched on (grid plus on-site load), P10 | 2030 | 33.8 | 33.8 x9; 33.9 x1 | stored | 33.800 | 33.800 to 33.900 | 33.8 | 0.10 GW |
| ranges | Power switched on (grid plus on-site load), P90 | 2030 | 59.8 | 59.7 x8; 59.8 x2 | stored | 59.800 | 59.700 to 59.800 | 59.7 | 0.10 GW |
| ranges | Usable power for AI chips, P10 | 2030 | 32.9 | 32.9 x10 | stored | 32.900 | 32.900 to 32.900 | 32.9 | 0.00 GW |
| ranges | Usable power for AI chips, P90 | 2030 | 62.2 | 62.1 x6; 62.0 x3; 62.2 x1 | stored | 62.200 | 62.000 to 62.200 | 62.1 | 0.20 GW |
| ranges | Gap: chips minus usable power, P10 | 2030 | -31.0 | -31.0 x8; -30.9 x2 | stored | -31.000 | -31.000 to -30.900 | -31.0 | 0.10 GW |
| ranges | Gap: chips minus usable power, P90 | 2030 | 4.5 | 4.5 x6; 4.6 x4 | stored | 4.500 | 4.500 to 4.600 | 4.5 | 0.10 GW |

## All numbers: other blends

| Group | Number | Year | Ours | Other seeds show | Read | Ours, value | Others, range | Mean of all seeds shows | Largest move |
|---|---|---|---|---|---|---|---|---|---|
| other blends | Chips are the limit: outside view | 2026 | 8% | 8% x10 | raw | 8.176 | 8.134 to 8.215 | 8% | 0.04 points |
| other blends | Chips are the limit: equal weights | 2026 | 14% | 14% x10 | raw | 14.255 | 14.156 to 14.263 | 14% | 0.10 points |
| other blends | Chips are the limit: outside view | 2027 | 31% | 31% x10 | raw | 30.891 | 30.818 to 30.944 | 31% | 0.07 points |
| other blends | Chips are the limit: equal weights | 2027 | 48% | 48% x10 | raw | 48.305 | 48.225 to 48.315 | 48% | 0.08 points |
| other blends | Chips are the limit: outside view | 2028 | 35% | 35% x10 | raw | 34.936 | 34.875 to 34.944 | 35% | 0.06 points |
| other blends | Chips are the limit: equal weights | 2028 | 54% | 54% x10 | raw | 54.188 | 54.118 to 54.180 | 54% | 0.07 points |
| other blends | Chips are the limit: outside view | 2029 | 38% | 38% x10 | raw | 38.264 | 38.206 to 38.327 | 38% | 0.06 points |
| other blends | Chips are the limit: equal weights | 2029 | 56% | 56% x10 | raw | 55.631 | 55.576 to 55.658 | 56% | 0.06 points |
| other blends | Chips are the limit: outside view | 2030 | 38% | 38% x10 | raw | 37.734 | 37.721 to 37.831 | 38% | 0.10 points |
| other blends | Chips are the limit: equal weights | 2030 | 53.5% | 54% x7; 53.5% x3 | raw | 53.547 | 53.488 to 53.599 | 53.5% | 0.06 points |

## All numbers: four worlds

| Group | Number | Year | Ours | Other seeds show | Read | Ours, value | Others, range | Mean of all seeds shows | Largest move |
|---|---|---|---|---|---|---|---|---|---|
| four worlds | Chips are the limit: Money caps chips, power arrives | 2026 | 8% | 8% x10 | stored | 7.900 | 7.800 to 7.900 | 8% | 0.10 points |
| four worlds | Chips are the limit: Money is ample, power arrives | 2026 | 8% | 8% x10 | stored | 7.900 | 7.800 to 7.900 | 8% | 0.10 points |
| four worlds | Chips are the limit: Money is ample, power is slow | 2026 | 3.5% | 3.5% x9; 3% x1 | stored | 3.500 | 3.400 to 3.500 | 3.5% | 0.10 points |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2026 | 3.5% | 3.5% x9; 3% x1 | stored | 3.500 | 3.400 to 3.500 | 3.5% | 0.10 points |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2027 | 67% | 67% x10 | stored | 67.200 | 67.000 to 67.200 | 67% | 0.20 points |
| four worlds | Chips are the limit: Money is ample, power arrives | 2027 | 56% | 56% x10 | stored | 56.300 | 56.000 to 56.200 | 56% | 0.30 points |
| four worlds | Chips are the limit: Money is ample, power is slow | 2027 | 11% | 11% x9; 11.5% x1 | stored | 11.300 | 11.300 to 11.500 | 11% | 0.20 points |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2027 | 18% | 18% x6; 18.5% x4 | stored | 18.300 | 18.300 to 18.500 | 18% | 0.20 points |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2028 | 90% | 90% x10 | stored | 89.800 | 89.600 to 89.800 | 90% | 0.20 points |
| four worlds | Chips are the limit: Money is ample, power arrives | 2028 | 67% | 67% x10 | stored | 67.200 | 67.000 to 67.200 | 67% | 0.20 points |
| four worlds | Chips are the limit: Money is ample, power is slow | 2028 | 5% | 5% x10 | stored | 5.300 | 5.300 to 5.400 | 5% | 0.10 points |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2028 | 22% | 22% x10 | stored | 22.300 | 22.200 to 22.400 | 22% | 0.10 points |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2029 | 89% | 88.5% x6; 89% x2; 88% x2 | stored | 88.600 | 88.400 to 88.600 | 88.5% | 0.20 points |
| four worlds | Chips are the limit: Money is ample, power arrives | 2029 | 68% | 68% x10 | stored | 68.200 | 67.900 to 68.100 | 68% | 0.30 points |
| four worlds | Chips are the limit: Money is ample, power is slow | 2029 | 9% | 9% x10 | stored | 9.200 | 9.200 to 9.400 | 9% | 0.20 points |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2029 | 28% | 28% x10 | stored | 27.700 | 27.700 to 28.100 | 28% | 0.40 points |
| four worlds | Chips are the limit: Money caps chips, power arrives | 2030 | 81.5% | 81% x7; 82% x2; 81.5% x1 | stored | 81.500 | 81.300 to 81.600 | 81% | 0.20 points |
| four worlds | Chips are the limit: Money is ample, power arrives | 2030 | 62% | 62% x10 | stored | 62.200 | 62.100 to 62.300 | 62% | 0.10 points |
| four worlds | Chips are the limit: Money is ample, power is slow | 2030 | 13% | 13% x10 | stored | 12.900 | 12.900 to 13.100 | 13% | 0.20 points |
| four worlds | Chips are the limit: Money caps chips, power is slow | 2030 | 29% | 29% x6; 29.5% x4 | stored | 29.300 | 29.300 to 29.500 | 29% | 0.20 points |

