# One view across the checked names: the buyer's return at today's price on our map (as of 2026-12-31)

Reads the six market-check outputs (supply/power_street/out/*_check.json and supply/dram/out/street_check.json). Returns are E, each check's display value (rounded half-up once from its raw value); the groups, pairs and stances are I. Source: supply/power_street/book_check.py.

k = 0: no scarcity rent after our path. Kept: the last path year's rent kept for good (k = 1; for the plant owners k = 0.9, the rent model's 2030 P50, as their k is a share of the rent at the cap). Hurdle: 10% for all ten names. The cost of equity that the Nvidia, Broadcom, Vertiv, plant-owner and memory checks use (10%). The turbine check values the enterprise at a central 9% and also gives k at 10% (WP77). One rate for all ten names: a screen, not each company's cost of capital (I). The plant owners carry debt and NRG is mostly retail power, which the market prices at a higher return.

## Clears 10% with no rent after the path

| Rank | Name | Price (date) | Return, k = 0 / kept | Range at k = 0 | Worlds, weighted (worst), k = 0 | k for 10% | Next dated test |
|---|---|---|---|---|---|---|---|
| 1 | NRG (NRG) | $106.74 (2026-12-30) | 14.7% / 15.9% | none (locked to May 2030) | 14.7% (the same in all four) | -2.86 | February 2027 (date not set) |
| 2 | Talen (TLN) | $437.03 (2026-12-30) | 10.1% / 12.3% | none (locked to May 2030) | 10.1% (the same in all four) | -0.02 | by 29 January 2027 (the date PJM asked for) |

## Clears 10% only if the rent lasts

| Rank | Name | Price (date) | Return, k = 0 / kept | Range at k = 0 | Worlds, weighted (worst), k = 0 | k for 10% | Next dated test |
|---|---|---|---|---|---|---|---|
| 3 | Siemens Energy (ENR) | EUR 139.96 (2026-12-30) | 9.9% / 11.2% | 9.9% to 10.0% | 9.9% (the same in all four) | 0.04 | February 2027 (date not set) |
| 4 | Vistra (VST) | $142.48 (2026-12-30) | 9.8% / 11.0% | none (locked to May 2030) | 9.8% (the same in all four) | 0.14 | by 29 January 2027 (the date PJM asked for) |
| 5 | Micron (MU) | $698.22 (2026-12-30) | 3.2% / 45.8% | -5.2% to 27.6% | 8.7% (Money caps chips, power is slow: -5.2%) | 0.09 | late January 2027; FQ2 in late March 2027 |

## Does not clear 10% even if the rent is kept for good

| Rank | Name | Price (date) | Return, k = 0 / kept | Range at k = 0 | Worlds, weighted (worst), k = 0 | k for 10% | Next dated test |
|---|---|---|---|---|---|---|---|
| 6 | Nvidia (NVDA) | $136.67 (2026-12-30) | 7.9% / 9.6% | 6.4% to 10.0% | 8.2% (Money caps chips, power is slow: 7.2%) | 1.27 | late February 2027 (date not set) |
| 7 | GE Vernova (GEV) | $807.05 (2026-12-30) | 6.7% / 8.7% | 6.7% to 6.8% | 6.7% (the same in all four) | 1.81 | from 28 January 2027 (date not set) |
| 8 | Broadcom (AVGO) | $393.69 (2026-12-30) | 6.6% / 9.8% | 6.0% to 7.3% | 6.6% (Money caps chips, power is slow: 6.0%) | 1.08 | early March 2027 (date not set) |
| 9 | Constellation (CEG) | $270.99 (2026-12-30) | 6.2% / 7.1% | none (locked to May 2030) | 6.2% (the same in all four) | 3.95 | February 2027 (date not set) |
| 10 | Vertiv (VRT) | $180.58 (2026-12-30) | 4.9% / 7.0% | 4.6% to 5.3% | 4.6% (power is slow: 4.0%) | 2.72 | February 2027 (date not set) |

## Entry levels at 10% (WP78)

The value per share at the hurdle, from each check. At or below the buy level (k = 0, our P50) a buyer earns at least 10% a year with no rent after our path; above the walk-away level (the rent kept) the buyer earns less than 10% even if the rent is kept for good. The levels do not depend on the price. Move: the price change to reach the level, rounded once from the raw levels.

| Name | Price | Buy level, k = 0: P50 (weighted; worst world) | Move to the buy level | Walk-away level, rent kept | Move to the walk-away level |
|---|---|---|---|---|---|
| NRG | $106.74 | $156 ($156; $156) | +46% | $172 | +61% |
| Talen | $437.03 | $440 ($440; $440) | +1% | $552 | +26% |
| Siemens Energy | EUR 139.96 | EUR 139 (EUR 139; EUR 139) | -1% | EUR 164 | +17% |
| Vistra | $142.48 | $140 ($140; $140) | -2% | $158 | +11% |
| Micron | $698.22 | $611 ($693; $506) | -12% | $1,548 | +122% |
| Nvidia | $136.67 | $106 ($110; $96) | -23% | $130 | -5% |
| GE Vernova | $807.05 | $461 ($461; $461) | -43% | $652 | -19% |
| Broadcom | $393.69 | $231 ($234; $202) | -41% | $381 | -3% |
| Constellation | $270.99 | $161 ($161; $161) | -41% | $186 | -31% |
| Vertiv | $180.58 | $79 ($72; $57) | -56% | $116 | -36% |

## The hurdle band (WP79)

The groups and the levels at hurdles of 8% / 9% / 10% / 11% / 12% a year. WP79 (2026-12-19): the 10% hurdle plus and minus 2 points. The band covers each check's own range of rates: 9-11% for Nvidia, Broadcom, Vertiv and the plant owners, 8-10% for the turbine makers and 9-12% for Micron. The inner band, 9-11%, is the range that most of the checks use. A test of the screen, not a model of each company's cost of capital (I). A name's group changes at its two returns: it clears with no rent up to its k = 0 return and clears only if the rent lasts up to its kept return. Holds: the same group at every hurdle of the band (in brackets: at 9-11%). Level change: from 10% to 8% and to 12%, from the raw levels.

| Name | Price | Return, k = 0 / kept | Group at 8% / 9% / 10% / 11% / 12% | Buy level at 8% / 10% / 12% | Walk-away level at 8% / 10% / 12% | Buy level change, 10% to 8% / 12% | Holds (9-11%) |
|---|---|---|---|---|---|---|---|
| NRG | $106.74 | 14.7% / 15.9% | clears / clears / clears / clears / clears | $198 / $156 / $130 | $219 / $172 / $142 | +26% / -17% | yes (yes) |
| Talen | $437.03 | 10.1% / 12.3% | clears / clears / clears / needs rent / needs rent | $563 / $440 / $361 | $715 / $552 / $448 | +28% / -18% | no (no) |
| Siemens Energy | EUR 139.96 | 9.9% / 11.2% | clears / clears / needs rent / needs rent / misses | EUR 192 / EUR 139 / EUR 109 | EUR 230 / EUR 164 / EUR 127 | +38% / -21% | no (no) |
| Vistra | $142.48 | 9.8% / 11.0% | clears / clears / needs rent / needs rent / misses | $176 / $140 / $116 | $201 / $158 / $131 | +26% / -17% | no (no) |
| Micron | $698.22 | 3.2% / 45.8% | needs rent / needs rent / needs rent / needs rent / needs rent | $635 / $611 / $589 | $1,637 / $1,548 / $1,467 | +4% / -4% | yes (yes) |
| Nvidia | $136.67 | 7.9% / 9.6% | needs rent / needs rent / misses / misses / misses | $135 / $106 / $88 | $170 / $130 / $106 | +28% / -17% | no (no) |
| GE Vernova | $807.05 | 6.7% / 8.7% | needs rent / misses / misses / misses / misses | $618 / $461 / $372 | $913 / $652 / $507 | +34% / -19% | no (yes) |
| Broadcom | $393.69 | 6.6% / 9.8% | needs rent / needs rent / misses / misses / misses | $304 / $231 / $187 | $518 / $381 / $299 | +32% / -19% | no (no) |
| Constellation | $270.99 | 6.2% / 7.1% | misses / misses / misses / misses / misses | $204 / $161 / $134 | $238 / $186 / $153 | +27% / -17% | yes (yes) |
| Vertiv | $180.58 | 4.9% / 7.0% | misses / misses / misses / misses / misses | $99 / $79 / $66 | $152 / $116 / $95 | +25% / -15% | yes (yes) |

Names by group at each hurdle (clears / clears only if the rent lasts / does not clear): 8% 4/4/2; 9% 4/3/3; 10% 2/3/5; 11% 1/4/5; 12% 1/2/7.
Hold their group across the band: NRG, Micron, Constellation, Vertiv. Across 9-11%: NRG, Micron, GE Vernova, Constellation, Vertiv. Returns within 0.05 points of a hurdle of the band: Siemens Energy (no rent after the path, 9.95%, against 10%); Vistra (rent kept, 11.04%, against 11%).

## By world, k = 0

| Name | caps_arrives (35.8%) | ample_arrives (29.3%) | ample_slow (15.8%) | caps_slow (19.3%) | Weighted | Basis |
|---|---|---|---|---|---|---|
| NRG | 14.7% | 14.7% | 14.7% | 14.7% | 14.7% | the same in all four worlds (the rent model's capacity rent) |
| Talen | 10.1% | 10.1% | 10.1% | 10.1% | 10.1% | the same in all four worlds (the rent model's capacity rent) |
| Siemens Energy | 9.9% | 9.9% | 9.9% | 9.9% | 9.9% | the same in all four worlds (the rent model's turbine rent) |
| Vistra | 9.8% | 9.8% | 9.8% | 9.8% | 9.8% | the same in all four worlds (the rent model's capacity rent) |
| Micron | 3.2% | 27.6% | 3.2% | -5.2% | 8.7% | the rent model's memory case in each world |
| Nvidia | 7.8% | 9.3% | 8.2% | 7.2% | 8.2% | the check's four worlds |
| GE Vernova | 6.7% | 6.7% | 6.7% | 6.7% | 6.7% | the same in all four worlds (the rent model's turbine rent) |
| Broadcom | 6.5% | 7.3% | 6.5% | 6.0% | 6.6% | the check's four worlds |
| Constellation | 6.2% | 6.2% | 6.2% | 6.2% | 6.2% | the same in all four worlds (the rent model's capacity rent) |
| Vertiv | 5.0% | 5.0% | 4.0% | 4.0% | 4.6% | power arrives / power is slow (both money worlds in each) |

Mean of the chip-side names by world, k = 0: caps_arrives 5.8%, ample_arrives 14.7%, ample_slow 6.0%, caps_slow 2.7%; power-side names: caps_arrives 8.9%, ample_arrives 8.9%, ample_slow 8.8%, caps_slow 8.8%.
Micron, the return on the probability-weighted value (not the mean of the returns): 9.6% at k = 0, 59.6% kept.

## Pairs that hold in every world (I)

A beats B in all four worlds, at k = 0 and kept, within the same layer of the chain (all pairs across layers are in the JSON). Smallest gap by world (points), and the gap on the companies' own views where both have one.

| Long | Short | Smallest gap, k = 0 / kept | Largest gap, k = 0 | On the company views, k = 0 / kept | Cross case: long on our path, short on its own view |
|---|---|---|---|---|---|
| Siemens Energy | GE Vernova | 3.2 / 2.5 | 3.2 | 3.5 / 4.0 | 3.3 / 3.4 |
| Vistra | Constellation | 3.6 / 3.9 | 3.6 | n/a | n/a |
| Talen | Constellation | 3.9 / 5.2 | 3.9 | n/a | n/a |
| Talen | Vistra | 0.3 / 1.3 | 0.3 | n/a | n/a |
| NRG | Constellation | 8.5 / 8.8 | 8.5 | n/a | n/a |
| NRG | Vistra | 4.9 / 4.9 | 4.9 | n/a | n/a |
| NRG | Talen | 4.6 / 3.6 | 4.6 | n/a | n/a |

## Stances (I) and constructions

- NRG: No position on the capacity rent: most of the cash flow is retail power and home services, which the market prices at a higher return (k is not a useful reading). Construction: as Constellation. Hurt most: No world: the rent model gives the capacity rent in all four worlds; the risk is policy (the collar, the backstop). Next test: the 4Q26 results and 2027-2028 guides (WORKPLAN row 88 (c)); PJM's 2029/30 result of 22 December is read: at the cap, so the lock runs to May 2030 (row 88 (a)) (February 2027 (date not set)).
- Talen: The most exposed to the variant: the rent is 41% of its 2027 cash flow and the price pays for about none of it after the collar; the price is just below its buy level (WP150), so it is a buy on our map only at or below that level; low conviction, no change to the call. Construction: as Constellation. Hurt most: No world: the rent model gives the capacity rent in all four worlds; the risk is policy (the collar, the backstop). Next test: FERC's order on PJM's backstop rules; any filing to extend the collar; PJM's 2029/30 result of 22 December is read: at the cap, so the lock runs to May 2030 (WORKPLAN row 88 (a)) (by 29 January 2027 (the date PJM asked for)).
- Siemens Energy: The same order-book rent at k of about 0; a relative position over GE Vernova has low conviction (the wind business, the plan risk, search-text data). Construction: as GE Vernova, on the Gas Services segment. Hurt most: No world: the rent model gives the turbine rent in all four worlds. Next test: Q1 FY2027 results: the Gas Services margin against the 18-20% guide (WORKPLAN row 86 (g)) (February 2027 (date not set)).
- Vistra: The variant is back but thin (WP150): the price pays for about none of the rent after the collar and our P50 keeps 0.9 of it, but the price is just above the buy level; no new long above the buy level; k is set by policy; low conviction, no change to the call. Construction: as Constellation. Hurt most: No world: the rent model gives the capacity rent in all four worlds; the risk is policy (the collar, the backstop). Next test: FERC's order on PJM's backstop rules; any filing to extend the collar; PJM's 2029/30 result of 22 December is read: at the cap, so the lock runs to May 2030 (WORKPLAN row 88 (a)) (by 29 January 2027 (the date PJM asked for)).
- Micron: No position: at this price our base clears 10% a year only if part of the memory rent lasts after fiscal 2030, and so do three of the four worlds; each earlier peak reversed in 4-6 quarters. Construction: our EPS by fiscal year on the memory path to FY2030 (times a cash conversion of 0.875), then a sale at 10x the EPS from FY2031; k = 0: that EPS at normal margins, k = 1: the FY2030 EPS held. The four worlds carry the rent model's memory case (base, the shortage to 2030, the turn in 4Q27). Hurt most: Money caps chips and power is slow (the memory turn in 4Q27). Next test: Samsung's and SK hynix's Q4 2026 results (the first-quarter contract prices and the HBM terms); then the FQ2 FY2027 results (late January 2027; FQ2 in late March 2027).
- Nvidia: No position on our money view alone: no long, because at this price a buyer earns less than the hurdle on our path even with the rent kept; no short on valuation alone; the edge is small. Construction: data-center revenue on our money path with the rent model's margin to 2030, then a perpetuity at 2% growth; k = the share of the 2030 rent kept after 2030. Hurt most: Money caps chips and power is slow. Next test: Q4 FY2027 results and the Q1 FY2028 guide: about $134B on our money path, about $142B on Nvidia's outlook (WORKPLAN row 89 (a)) (late February 2027 (date not set)).
- GE Vernova: No new long on the turbine rent at this price: the price already pays for our 2030 turbine rent kept for good. Construction: cash flow on our turbine path to 2030 (other segments at the company's targets), two more order-book years with the 2030 rent, then a perpetuity at 3% growth on the enterprise value with no net cash; k = the share of the 2030 rent kept after the order book. Hurt most: No world: the rent model gives the turbine rent in all four worlds. Next test: Q4 2026 results: the 2027 Power guide and the 2026 change in the margin in the equipment backlog against the bar of 11.2-11.7 points (WORKPLAN rows 86 (f), 87 (e), (f)) (from 28 January 2027 (date not set)).
- Broadcom: No new long on our money view; no short on valuation alone: a short needs Broadcom to cut its fiscal 2028 view toward ours. Construction: AI revenue on our money path with the rent model's custom-chip margin to 2030, then a 5-year fade; k = the share of the 2030 AI rent kept after 2030. Hurt most: Money caps chips and power is slow. Next test: Q1 FY2027 results and the Q2 AI guide: about $29.3B on our money path; the fiscal 2028 AI view against $166B (ours) and $230B (its September view) (WORKPLAN row 91 (a), (b)) (early March 2027 (date not set)).
- Constellation: No position: the price rests on nuclear contracts, growth and a low required return, not on the capacity rent (k is not a useful reading). Construction: the company's free-cash-flow guides with PJM capacity rent by path to May 2030, then a perpetuity at 1% growth; k = the share of the rent at the cap kept after the collar ends (our P50 keeps 0.9 of it). Hurt most: No world: the rent model gives the capacity rent in all four worlds; the risk is policy (the collar, the backstop). Next test: the 4Q26 results and 2027-2028 guides (WORKPLAN row 88 (c)); PJM's 2029/30 result of 22 December is read: at the cap, so the lock runs to May 2030 (row 88 (a)) (February 2027 (date not set)).
- Vertiv: No long; no short before the 2027 sales guide, because our 2027 sales are above the frame's; the gap is in 2029-2030. Construction: sales on the rent model's cooling-gear link (half a year ahead of our power path) with its margin to 2030, then a 5-year fade; k = the share of the 2030 excess margin kept after 2030. Hurt most: Power is slow. Next test: Q4 2026 results and the 2027 sales guide: about $19.2B on our link path, about $17.7B for the frame (WORKPLAN row 93 (a)) (February 2027 (date not set)).

No price is older than 7 days at 2026-12-31.
Rent by world in the rent model, max / min - 1 (the links taken as the same in all four worlds): generation_owners 2027 0.0%, 2028 0.0%, 2030 0.0%; turbines 2027 0.0%, 2028 0.0%, 2030 0.8%.

Checks failed: 0 []
