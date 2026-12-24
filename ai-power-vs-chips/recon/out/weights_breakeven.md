# How far the weights must move, and what a 2027 count does (WP97)

As of 2026-12-23. Written by recon/weights_breakeven.py; do not edit by hand. [E] throughout: the weights are our judgment, and this file only measures them.

## 1. The weights that turn each year

a = weight on the slow power worlds (now 35%); b = weight on the money-ample chip worlds (now 45%). The reconciled mix is kept inside each group.

| Year | P(chips bind) now | Arrives, caps | Arrives, ample | Slow, caps | Slow, ample | a that turns it (b held) | b that turns it (a held) |
|---|---|---|---|---|---|---|---|
| 2026 | 6% | 8% | 8% | 3.5% | 3.5% | - | - |
| 2027 | 46% | 67% | 56% | 18% | 11% | 26% | 1% |
| 2028 | 57% | 90% | 67% | 22% | 5% | 46% | 78% |
| 2029 | 58% | 89% | 68% | 28% | 9% | 49% | 88% |
| 2030 | 55% | 81.5% | 62% | 29% | 13% | 45% | 72.5% |

## 2. The smallest single move that turns each year

| Year | Power side: move | Points | Chip side: move | Points |
|---|---|---|---|---|
| 2026 | none turns it | - | none turns it | - |
| 2027 | 17 GW a year to SemiAnalysis-like | 4.2 | money x 1.3 to low (memory tax, substrates short) | 21.8 |
| 2028 | ours to 17 GW a year | 8.4 | ours to at capacity | 28.5 |
| 2029 | ours to 17 GW a year | 10.5 | ours to at capacity | 36.3 |
| 2030 | ours to 17 GW a year | 7.0 | ours to at capacity | 23.8 |

Moves of weight away from our own path (points to turn the year; '-' = the full move does not turn it):

| Year | power: ours to SemiAnalysis-like | power: ours to government pace | power: ours to 25 GW a year | power: ours to 17 GW a year | chips: ours to low (memory tax, substrates short) | chips: ours to money x 1.3 | chips: ours to at capacity |
|---|---|---|---|---|---|---|---|
| 2026 | - | - | - | - | - | - | - |
| 2027 | 13.3 | - | - | - | 33.8 | - | - |
| 2028 | - | - | 11.0 | 8.4 | - | 39.2 | 28.5 |
| 2029 | - | - | 15.5 | 10.5 | - | - | 36.3 |
| 2030 | - | - | 11.2 | 7.0 | - | 31.9 | 23.8 |

## 3. The four weight sets

| Set | a | b | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---|---|---|---|---|---|---|
| inside_view | 0% | 0% | 4% | 64.5% | 90% | 88% | 81% |
| reconciled | 35% | 45% | 6% | 46% | 57% | 58% | 55% |
| outside_view | 60% | 70% | 8% | 31% | 35% | 38% | 38% |
| equal_weights | 40% | 50% | 14% | 48% | 54% | 56% | 53.5% |

## 4. A measured 2027 power count (US power switched on, our basis)

Likelihood from the model's own runs (20 cells re-run and checked, 200000 runs each). Central measurement error s_m = 0.15.

| Count, GW | Weight on slow power | 2027 | 2028 | 2029 | 2030 |
|---|---|---|---|---|---|
| 16.0 | 71% | 2% | 18% | 27% | 30% |
| 18.0 | 61% | 5% | 27% | 37% | 38% |
| 20.0 | 51% | 12% | 37% | 45% | 45% |
| 21.0 | 47% | 16% | 41% | 48% | 47.5% |
| 22.0 | 43% | 21% | 46% | 52% | 50% |
| 23.0 | 39% | 27% | 50% | 54.5% | 52% |
| 24.0 | 36% | 33% | 54% | 57% | 54% |
| 25.0 | 33% | 39% | 57% | 59.5% | 56% |
| 26.0 | 30% | 45% | 60.5% | 62% | 57% |
| 27.0 | 28% | 51% | 64% | 64% | 59% |
| 28.0 | 26% | 57% | 66% | 65% | 60% |
| 30.0 | 22% | 68% | 72% | 69% | 63% |
| 33.0 | 17% | 80% | 78% | 73% | 66% |
| 36.0 | 13% | 89% | 83% | 77% | 70% |
| 40.0 | 9% | 95% | 89% | 82% | 75% |

Count at which each year turns (GW):

| s_m | 2027 | 2028 | 2029 | 2030 | 2028, world level only |
|---|---|---|---|---|---|
| 0.10 | 26.7 | 23.4 | 21.9 | 22.3 | 21.9 |
| 0.15 | 26.8 | 23.0 | 21.5 | 22.0 | 21.6 |
| 0.25 | 27.2 | 22.2 | 20.3 | 21.2 | 20.6 |

What the reconciled weights expect the count to be: P10 16.9, P50 25.7, P90 38.4 GW (s_m 0.15). Chance that it falls below the 2028 turn: 36%; chance that it reaches the 2027 turn: 45%. The hand-set signposts: 23 GW or less (chance 36%), 26 GW or more (chance 49%).

## 5. A measured 2027 chip count (global chips shipped, our basis)

| Count, GW | Weight on ample money | 2027 | 2028 | 2029 | 2030 |
|---|---|---|---|---|---|
| 32.0 | 30% | 50% | 63% | 67% | 64% |
| 36.0 | 38% | 48% | 60% | 63% | 60% |
| 40.0 | 44% | 46% | 58% | 60% | 56% |
| 41.0 | 45% | 46% | 57% | 59% | 55.5% |
| 44.0 | 49% | 45% | 56% | 57% | 53% |
| 48.0 | 53% | 43.5% | 54% | 54% | 50% |
| 50.0 | 55% | 43% | 53% | 52% | 49% |
| 54.0 | 58% | 42% | 51% | 50% | 46% |
| 58.0 | 61% | 41% | 50% | 48% | 43.5% |

Count at which each year turns (GW):

| s_m | 2027 | 2028 | 2029 | 2030 |
|---|---|---|---|---|
| 0.10 | 35.3 | 50.6 | 48.7 | 45.4 |
| 0.15 | 32.3 | 57.6 | 53.9 | 48.0 |
| 0.25 | 24.4 | 87.1 | 74.7 | 57.4 |

What the reconciled weights expect: P10 33.0, P50 41.7, P90 52.4 GW; chance of a count above the 2028 turn: 3.5%.
