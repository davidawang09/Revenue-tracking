# The chip-tool slip through the memory balance (WP125)

Model output (E). As of 2026-12-21. Source: `supply/dram/tool_slip_check.py`.

Cases: **Model as stored** (stored): The memory balance as stored. **HBM held, adds lost** (hbm_held_lost): No 2028 wafer adds at any maker, and no new HBM wafers in 2028 (as WP123 and WP124): standard DRAM keeps the wafers that HBM would have taken. The adds never come (2029-2030 adds as planned). **HBM held, adds a year late** (hbm_held_delayed): As hbm_held_lost in 2028; the adds arrive in 2029, in full, on top of the 2029 plan, and the makers' HBM plan is back on its path in 2029. **HBM first, adds lost** (hbm_first_lost): No 2028 wafer adds at any maker; HBM wafers grow as planned, out of standard DRAM (the memory model's own no-adds stress). The adds never come. The bound. **HBM first, adds a year late** (hbm_first_delayed): As hbm_first_lost in 2028; the adds arrive in 2029, in full, on top of the 2029 plan.

The 2027-2028 memory prices are TrendForce-guide paths (inputs) and do not respond to supply, so the slip shows in 2028 as a balance and in 2029-2030 as a price. The Micron result is a low side.

## 2028: standard DRAM

| Case | 2028 adds (k wpm, P50) | Year-end 2028 wafers | Supply over wanted bits, P50 (P10 to P90) | Odds of a shortfall | Binds / tight / loose |
| --- | --- | --- | --- | --- | --- |
| Model as stored | 395 | 2775 | 11.9% (-0.5% to 24.9%) | 10.9% | 6.1% / 9.4% / 84.6% |
| HBM held, adds lost | 0 | 2380 | 8.6% (-1.0% to 19.3%) | 12.8% | 6.0% / 13.6% / 80.4% |
| HBM held, adds a year late | 0 | 2380 | 8.6% (-1.0% to 19.3%) | 12.8% | 6.0% / 13.6% / 80.4% |
| HBM first, adds lost | 0 | 2380 | 5.0% (-7.0% to 17.6%) | 29.8% | 19.8% / 17.8% / 62.5% |
| HBM first, adds a year late | 0 | 2380 | 5.0% (-7.0% to 17.6%) | 29.8% | 19.8% / 17.8% / 62.5% |

## 2029-2030: the WS25 base case

| Case | DRAM price 2029 / 2030 (3Q26 = 1) | Price change 2029 | Rent per bit 2029 / 2030 (now = 1) | DRAM rent pool 2029 / 2030 (now = 1) | HBM price 2029 / 2030 (2026 = 1) | Year-end wafers 2029 (k wpm) |
| --- | --- | --- | --- | --- | --- | --- |
| Model as stored | 0.586 / 0.580 | -39.0% | 0.48 / 0.48 | 0.90 / 1.03 | 1.52 / 1.43 | 3075 |
| HBM held, adds lost | 0.760 / 0.726 | -21.4% | 0.72 / 0.68 | 1.20 / 1.34 | 1.71 / 1.59 | 2680 |
| HBM held, adds a year late | 0.713 / 0.583 | -26.2% | 0.65 / 0.48 | 1.12 / 1.04 | 1.65 / 1.43 | 3075 |
| HBM first, adds lost | 0.775 / 0.733 | -20.0% | 0.74 / 0.69 | 1.23 / 1.35 | 1.71 / 1.58 | 2680 |
| HBM first, adds a year late | 0.719 / 0.585 | -25.5% | 0.66 / 0.49 | 1.13 / 1.05 | 1.66 / 1.44 | 3075 |

## Micron (price 678.07; hurdle 10% a year)

| Case | EPS FY2029 / FY2030 (base) | Return, base: k0 / kept | Return, four worlds: k0 / kept | Share of FY2030 rent that must last for 10% (base) | Value at 10%, base: k0 / kept | Group at 10% (base) |
| --- | --- | --- | --- | --- | --- | --- |
| Model as stored | 151.5 / 151.6 | 4.6% / 46.8% | 10.1% / 55.8% | 7.3% | 610 / 1544 | only if rent lasts |
| HBM held, adds lost | 170.3 / 181.1 | 6.45% / 53.5% | 14.0% / 67.8% | 3.9% | 633 / 1784 | only if rent lasts |
| HBM held, adds a year late | 167.6 / 160.2 | 5.7% / 49.2% | 12.8% / 61.8% | 5.4% | 624 / 1622 | only if rent lasts |
| HBM first, adds lost | 171.9 / 182.7 | 6.6% / 53.9% | 15.3% / 70.6% | 3.7% | 635 / 1797 | only if rent lasts |
| HBM first, adds a year late | 168.1 / 160.8 | 5.8% / 49.3% | 12.85% / 61.9% | 5.4% | 624 / 1627 | only if rent lasts |

k0: the buyer's return a year at the price with no rent after FY2030; kept: with the FY2030 EPS held. Four worlds: the memory check's cases weighted by the rent model's world odds.

Four worlds, k0: the makers' case gives 68% / 72% / 74% / 71% of the move from the stored run (in the case order above). That case prices each year off the year before, so a lasting slip compounds there. With the makers' case as stored, the four-world k0 is 11.35% / 10.9% / 11.4% / 10.9% (stored 10.1%).

By memory case (k0 / kept): stored: base 4.6% / 46.8%, bear -3.9% / 24.7%, makers 29.0% / 92.0%, half -5.9% / 23.9%; hbm_held_lost: base 6.45% / 53.5%, bear -2.3% / 34.8%, makers 38.1% / 114.7%, half -4.4% / 33.95%; hbm_held_delayed: base 5.7% / 49.2%, bear -3.0% / 27.8%, makers 35.7% / 106.2%, half -5.0% / 27.0%; hbm_first_lost: base 6.6% / 53.9%, bear -2.3% / 35.0%, makers 42.2% / 123.5%, half -4.4% / 34.15%; hbm_first_delayed: base 5.8% / 49.3%, bear -3.0% / 28.0%, makers 35.7% / 106.2%, half -5.0% / 27.2%.

Checks: the stored case gives the stored balance and the stored memory check exactly; in the slip cases the memory check fails no check but its cost-path checks (the cost per bit is held at the stored base, so the case's rent per bit is not the WS25 base's): stored: none; hbm_held_lost: base_case_reproduces_rent_per_bit; hbm_held_delayed: base_case_reproduces_rent_per_bit; hbm_first_lost: base_case_reproduces_rent_per_bit; hbm_first_delayed: base_case_reproduces_rent_per_bit.
