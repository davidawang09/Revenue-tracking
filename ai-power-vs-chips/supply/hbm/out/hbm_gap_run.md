# The 2028 HBM slip inside the model's own draws (WP124)

Model output (E). The WP123 cases of 2028 HBM bit growth, put into the chip inputs' own draws (50000 draws) and the gap model's 20 reconciliation worlds (200000 draws). With no 2028 HBM cap, every stored cell and blend comes back exactly.

| 2028 HBM case | Stack rule | HBM cap, GW: P50 (P10-P90) | HBM sets the capacity | 2028 global chips P50, GW: low / ours / money x1.3 / at capacity | Reconciled 2028 | Outside view 2028 |
| --- | --- | --- | --- | --- | --- | --- |
| Model as stored (no 2028 HBM cap) | - | - | - | 45.4 / 45.9 / 55.7 / 59.1 | 56.9% | 34.9% |
| plan | 12hi | 74.2 (65.3-84.0) | 5.4% | 45.4 / 45.9 / 55.6 / 58.9 | 57.0% | 35.0% |
| plan | lever | 95.2 (81.0-112.6) | 0.1% | 45.4 / 45.9 / 55.7 / 59.1 | 56.9% | 34.9% |
| no_wafers | 12hi | 61.0 (53.9-68.8) | 42.6% | 45.4 / 45.9 / 54.5 / 56.7 | 58.4% | 36.5% |
| no_wafers | lever | 78.2 (66.8-92.3) | 3.8% | 45.4 / 45.9 / 55.6 / 58.9 | 56.9% | 35.0% |
| no_growth | 12hi | 53.1 (47.3-59.3) | 81.1% | 44.9 / 45.3 / 51.1 / 52.0 | 62.3% | 40.8% |
| no_growth | lever | 68.1 (58.5-79.9) | 18.6% | 45.4 / 45.9 / 55.3 / 58.2 | 57.4% | 35.5% |

WP123 bounds (the two high chip worlds at our chip world's cells): reconciled 66.1%, outside view 47.7%.

Points of the reconciled 2028 share by chip world (no new HBM wafers, 12-high kept): low 0.02; ours 0.10; money_x1_3 0.55; at_capacity 0.87.

2029-2030 carry the 2028 cut at the model's growth (an upper bound for those years).
