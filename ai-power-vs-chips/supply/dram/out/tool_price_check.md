# The 2028 DRAM price response to the chip-tool slip (WP126)

Model output (E). As of 2026-12-21. Source: `supply/dram/tool_price_check.py`. WP125's cases (`supply/dram/tool_slip_check.md`) with the base 2028 DRAM price let respond to the smaller 2028 surplus.

Rule (signals check, WP48): the fall that clears a 2028 surplus s is s / e at the exit (4Q28 on the 2027 average). Each 2028 quarter's fall in the base path is scaled by F = 1 - (s_stored - s_case) / (e x X), X the base path's exit fall. Only the base path responds; the bear and makers' paths and HBM prices stay as stored, so the four-world result is a low side. The cost per bit is the stored one.

| | Stored | HBM held | HBM first |
| --- | --- | --- | --- |
| 2028 supply over wanted bits, P50 | 11.90% | 8.58% | 5.02% |
| F at e = 0.3 / 0.382 (base path's own) / 0.5 | 1 | 0.645 / 0.721 / 0.787 | 0.264 / 0.422 / 0.558 |

Base exit fall X = 31.1%; the base path's own elasticity e0 = 0.382 (the signals check reads 0.382 from the stored values).

## 2028: the base DRAM price at e0

| Case | 2028 average / 2027 average | 2028 average (3Q26 = 1) | 4Q28 | Rent per bit 2028 (now = 1) | DRAM rent 2028 (now = 1) | Bits sold 2028 (2026 = 1) |
| --- | --- | --- | --- | --- | --- | --- |
| Model as stored | 0.812 | 0.979 | 0.830 | 1.01 | 1.41 | 1.428 |
| HBM held | 0.865 | 1.042 | 0.934 | 1.09 | 1.53 | 1.429 |
| HBM first | 0.921 | 1.109 | 1.046 | 1.18 | 1.62 | 1.403 |

The lost and late cases are the same in 2028.

## 2029-2030: the WS25 base case at e0

| Case | DRAM price 2029 / 2030 (3Q26 = 1) | Change 2029 / 2030 | Rent per bit 2029 / 2030 | DRAM rent 2029 / 2030 (now = 1) | Year-end wafers 2029 (k wpm) | Deferral 2029 |
| --- | --- | --- | --- | --- | --- | --- |
| Model as stored | 0.586 / 0.580 | -39.0% / -1.4% | 0.48 / 0.48 | 0.90 / 1.03 | 3075 | 63% |
| HBM held, adds lost | 0.810 / 0.769 | -21.6% / -5.3% | 0.78 / 0.73 | 1.31 / 1.45 | 2696 | 45% |
| HBM held, adds a year late | 0.760 / 0.620 | -26.4% / -18.2% | 0.71 / 0.53 | 1.23 / 1.14 | 3091 | 45% |
| HBM first, adds lost | 0.879 / 0.820 | -20.4% / -6.7% | 0.87 / 0.80 | 1.45 / 1.58 | 2715 | 26% |
| HBM first, adds a year late | 0.817 / 0.659 | -26.0% / -19.2% | 0.78 / 0.58 | 1.35 / 1.25 | 3110 | 26% |

## Micron at e0 (price 678.07; hurdle 10% a year)

| Case | EPS FY2028 / FY2029 / FY2030 (base) | Return, base: k0 / kept | Return, four worlds: k0 / kept | Value at 10%, base: k0 / kept | Group at 10% (base) |
| --- | --- | --- | --- | --- | --- |
| Model as stored | 196.5 / 151.5 / 151.6 | 4.6% / 46.8% | 10.1% / 55.8% | 610 / 1544 | only if rent lasts |
| HBM held, adds lost | 201.2 / 182.8 / 190.7 | 7.95% / 55.9% | 14.8% / 69.0% | 652 / 1870 | only if rent lasts |
| HBM held, adds a year late | 201.2 / 179.9 / 169.15 | 7.2% / 51.6% | 13.6% / 63.0% | 642 / 1703 | only if rent lasts |
| HBM first, adds lost | 205.3 / 196.85 / 202.1 | 9.55% / 58.6% | 16.8% / 73.0% | 672 / 1971 | only if rent lasts |
| HBM first, adds a year late | 205.3 / 192.85 / 178.9 | 8.7% / 54.1% | 14.3% / 64.3% | 661 / 1790 | only if rent lasts |

k0: the buyer's return a year at the price with no rent after FY2030; kept: with the FY2030 EPS held. Four worlds: the memory check's cases weighted by the rent model's world odds (only the base case responds here). The Street's FY2028 EPS range is 188.00 to 230.55.

## Against WP125 and the elasticity band

| Case | FY2028 EPS: stored / WP125 / WP126 / price only | Base k0: stored / WP125 / WP126 / price only | Base k0 at e = 0.3 / e0 / 0.5 | FY2028 EPS at e = 0.3 / e0 / 0.5 |
| --- | --- | --- | --- | --- |
| HBM held, adds lost | 196.5 / 196.5 / 201.2 / 201.5 | 4.6% / 6.45% / 7.95% / 8.0% | 8.3% / 7.95% / 7.55% | 202.5 / 201.2 / 200.0 |
| HBM held, adds a year late | 196.5 / 196.5 / 201.2 / 201.5 | 4.6% / 5.7% / 7.2% / 7.25% | 7.6% / 7.2% / 6.9% | 202.5 / 201.2 / 200.0 |
| HBM first, adds lost | 196.5 / 196.5 / 205.3 / 206.8 | 4.6% / 6.6% / 9.55% / 9.7% | 10.4% / 9.55% / 8.8% | 208.0 / 205.3 / 202.9 |
| HBM first, adds a year late | 196.5 / 196.5 / 205.3 / 206.8 | 4.6% / 5.8% / 8.7% / 8.9% | 9.5% / 8.7% / 7.9% | 208.0 / 205.3 / 202.9 |

Price only: the 2027-2028 volumes as stored (with HBM held, fewer HBM bits are sold in 2028; with HBM first, fewer standard DRAM bits).

Memory-tax factor on the money ceiling, 2028 (the money model's memory_tax case, a case only): stored 0.990; at e0 0.973 (HBM held) and 0.956 (HBM first).

## The memory-tax channel: the 2028 call

A higher 2028 DRAM price takes more of each buyer's money (WS24's memory tax). The reconciliation's low chip world (10% of the reconciled weight) and the gap model's memory_tax case take the 2028 money ceiling x the chip inputs' memory-tax factor (stored 0.989); here that factor x (the case's first-order factor / the stored one). Our money world has no memory tax, so the base and the inside view do not move.

| Case | First-order factor 2028 | Chip inputs' factor 2028 | Low world 2028 chips P50 (global GW) | Reconciled 2028 | Outside view 2028 | Equal weights 2028 | Memory-tax case 2028 (our power) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Model as stored | 0.990 | 0.989 | 45.77 | 56.9% | 34.9% | 54.2% | 92.9% |
| HBM held, e = 0.3 | 0.969 | 0.968 | 44.83 | 57.0% | 35.1% | 54.5% | 93.9% |
| HBM held, e0 | 0.973 | 0.973 | 45.03 | 57.0% | 35.1% | 54.4% | 93.7% |
| HBM held, e = 0.5 | 0.977 | 0.977 | 45.20 | 57.0% | 35.0% | 54.4% | 93.5% |
| HBM first, e = 0.3 | 0.947 | 0.946 | 43.81 | 57.2% | 35.3% | 54.8% | 94.9% |
| HBM first, e0 | 0.956 | 0.955 | 44.23 | 57.1% | 35.2% | 54.7% | 94.5% |
| HBM first, e = 0.5 | 0.964 | 0.963 | 44.60 | 57.1% | 35.2% | 54.6% | 94.1% |

Base model 2028 (our power, our chips, no memory tax): 92.4%. Reconciled 2029 / 2030 at e0: 58.5% / 55.1% (HBM held) and 58.6% / 55.3% (HBM first), against 58.4% / 55.0% as stored.

Checks: the stored balance and the stored memory check come back exactly through the patches; each sharing mode's 2028 balance equals WP125's; e0 is within 0.005 of the signals check's; the memory check fails no check but one that ties the cost path to the case (the cost per bit is held at the stored base): base_case_reproduces_rent_per_bit in 16 of the 16 runs.
