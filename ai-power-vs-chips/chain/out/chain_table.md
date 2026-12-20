# Chip chain, wafers to tokens, 2025-2030 (WP31)

Model basis: facility GW = chip TDP x 1.9 (WS15); non-China vendors unless marked; P50 unless marked, ranges are P10-P90.
2025 and 2026 are for reference. Written by chain/build_chain.py; the numbers in the doc section come from here.

## 1. Wafers (thousand 300 mm wafers in the year, unless marked)

| | 2025 | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---:|---:|---:|---:|---:|---:|
| Logic: accelerator dies, all nodes | 594 | 1,239 | 1,419 | 1,499 | 1,631 | 1,776 |
| ... on N4 and N5 | 572 | 850 | 289 | 56 | 55 | 54 |
| ... on N3 and N2 | 22 | 389 | 1,130 | 1,443 | 1,576 | 1,722 |
| Logic: N3/N2 need with host CPUs, switches and NICs, calibrated to 2026 starts (WS4b) | - | 581 | 1,687 | 2,154 | 2,353 | 2,570 |
| Logic: TSMC N3/N2 starts for AI chips (supply) | - | 718 | 1,878 | 2,744 | - | - |
| Logic: share of that supply used | - | 81% | 90% | 78% | - | - |
| Packaging: CoWoS-class wafers needed | - | 1,159 | 1,575 | 1,765 | 1,912 | 2,073 |
| Packaging: TSMC CoWoS capacity | 690 | 1,275 | 2,400 | 3,100 | - | - |
| Packaging: Intel EMIB-T (CoWoS-equivalent) | - | - | 180 | 450 | - | - |
| Packaging: share of the capacity for accelerators used | - | 101% | 68% | 56% | - | - |
| Memory: DRAM wafers a month at year end (k) | 1,907 | 2,100 | 2,380 | 2,775 | 3,075 | 3,321 |
| Memory: HBM wafers a month (k) | 343 | 407 | 582 | 612 | 501 | 593 |
| Memory: HBM wafers in the year (millions) | 4.1 | 4.9 | 7.0 | 7.3 | 6.0 | 7.1 |
| Memory: HBM share of DRAM wafers | 18% | 19% | 24.5% | 22% | 16% | 18% |
| Memory: NAND bit supply (2026 = 1) | - | 1.00 | 1.28 | 1.53 | 1.93 | 2.44 |

## 2. Growth by supplier (x the year before, P50)

| | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---:|---:|---:|---:|---:|
| TSMC N3 starts a month, December (k) | 1.48 | 1.20 | 1.13 | - | - |
| TSMC N2 starts a month, December (k) | 2.35 | 1.93 | 1.44 | - | - |
| TSMC N3 and N2 starts for AI chips (k) | - | 2.62 | 1.46 | - | - |
| Accelerator dies at our chip count, all nodes (k) | 2.09 | 1.15 | 1.06 | 1.09 | 1.09 |
| TSMC CoWoS capacity (k) | 1.85 | 1.88 | 1.29 | - | - |
| Intel EMIB-T, CoWoS-equivalent (k) | - | - | 2.50 | - | - |
| CoWoS-class wafers needed at our chip count (k) | - | 1.36 | 1.12 | 1.08 | 1.08 |
| DRAM wafers a month, year end, all makers (k) | 1.10 | 1.13 | 1.17 | 1.11 | 1.08 |
| HBM wafers a month (k) | 1.19 | 1.43 | 1.05 | 0.82 | 1.18 |
| DRAM wafers a month, year end: Samsung (k) | 1.06 | 1.10 | 1.14 | 1.09 | 1.08 |
| DRAM wafers a month, year end: SK hynix (k) | 1.16 | 1.12 | 1.14 | 1.14 | 1.09 |
| DRAM wafers a month, year end: Micron (k) | 1.04 | 1.13 | 1.27 | 1.12 | 1.08 |
| DRAM wafers a month, year end: CXMT (k) | 1.19 | 1.26 | 1.19 | 1.09 | 1.08 |
| DRAM wafers a month, year end: Others (k) | 1.03 | 1.03 | 1.03 | 1.03 | 1.03 |
| HBM wafers a month: SK hynix (k) | 1.11 | 1.33 | - | - | - |
| HBM wafers a month: Samsung (k) | 1.14 | 1.43 | - | - | - |
| HBM wafers a month: Micron (k) | 1.60 | 1.65 | - | - | - |

## 3. Chips and HBM

| | 2025 | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---:|---:|---:|---:|---:|---:|
| Accelerator packages (millions) | 8.7 | 13.3 | 14.8 | 15.6 | 17.5 | 19.6 |
| ... Nvidia | 4.48 | 7.14 | 6.34 | 5.03 | 4.90 | 4.83 |
| ... Google | 2.70 | 3.52 | 3.92 | 5.43 | 6.52 | 7.64 |
| ... Amazon | 1.08 | 1.98 | 2.52 | 2.58 | 3.10 | 3.63 |
| ... Other ASICs | - | - | 1.31 | 1.79 | 2.15 | 2.51 |
| ... AMD | 0.44 | 0.70 | 0.67 | 0.77 | 0.87 | 0.96 |
| China domestic chips, not in the totals (millions) | 0.91 | 1.38 | - | - | - | - |
| Facility kW per package | 1.53 | 2.23 | 2.78 | 2.94 | 2.84 | 2.75 |
| Packages per logic wafer | 14.6 | 10.8 | 10.4 | 10.4 | 10.7 | 11.0 |
| Packages per CoWoS-class wafer | - | 11.5 | 9.4 | 8.8 | 9.2 | 9.4 |
| HBM per package (GB) | 142 | 229 | 258 | 285 | 282 | 280 |
| HBM in the chips shipped (EB) | 1.23 | 3.05 | 3.81 | 4.44 | 4.95 | 5.49 |
| HBM need with yield, spares and channel stock (EB) | - | - | 4.92 | 5.73 | 6.38 | 7.08 |
| HBM made, 2029-2030 sold (EB) | 2.50 | 4.27 | 6.62 | 8.01 | 6.87 | 8.52 |
| GB of HBM per HBM wafer | - | 874 | 948 | 1,091 | 1,143 | 1,197 |

## 4. AI revenue by vendor ($B, calendar years)

| | 2025 | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---:|---:|---:|---:|---:|---:|
| Nvidia data center | 185 | 370 | 671 (656-689) | 838 (700-878) | - | - |
| Broadcom AI (XPUs and AI networking) | 23 | 70 | 137 (132-142) | 245 (222-265) | - | - |
| AMD AI GPUs | 7 (6-8) | 14 (12-16) | 42 (41-44) | - | - | - |
| HBM makers (inside the chip price) | - | 64 (57-71) | 190 | 163 | 150 | 175 |
| Custom-chip clusters, AI IT spend buyers fund | - | 107 | 229 | 296 | 363 | 432 |
| AMD clusters, AI IT spend buyers fund | - | 29 | 61 | 69 | 79 | 90 |
| Nvidia clusters, AI IT spend buyers fund | - | 497 | 738 | 768 | 776 | 788 |
| Nvidia: what buyers fund | - | 387 | 576 | 601 | 606 | 613 |
| All AI IT spend buyers fund | - | 631 | 1,030 | 1,136 | 1,219 | 1,311 |
| Nvidia revenue per package (k$) | 41 | 52 | 91 | 119 | - | - |

## 5. Reconciliation ($B and GW)

| | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---:|---:|---:|---:|---:|
| AI IT spend buyers fund ($B) | 631 | 1,030 | 1,136 | 1,219 | 1,311 |
| AI IT spend the vendor outlooks need ($B) | - | 1,126 | 1,353 | - | - |
| AI IT spend the tightest physical link could take ($B) | - | 1,102 | 1,459 | 1,693 | 1,963 |
| Nvidia outlook / what buyers fund | 0.96 (booked) | 1.17 | 1.35 | 1.71 (thin) | - |
| GW the model ships | 29.7 | 41.1 | 45.9 | 49.7 | 53.9 |
| GW buyers fund (money ceiling) | 29.3 | 43.3 | 46.3 | 50.0 | 54.1 |
| GW the tightest physical link allows | - | 43.8 | 59.6 | 69.4 | 80.8 |
| GW if Nvidia's outlook is met | - | 47.2 | 54.5 | - | - |

2027 by vendor:

| Vendor | GW booked in wafers and packaging | GW the outlook needs | GW buyers fund | GW the model ships | Outlook $B | Funded $B |
|---|---:|---:|---:|---:|---:|---:|
| Nvidia | 28.2 | 27.4 | 23.5 | 24.1 | 671 | 576 |
| Custom chips | 18.1 | - | 16.5 | 14.3 | Broadcom 137 (XPUs 103) | 174 of custom spend at Broadcom's buyers (XPU share 59%) |
| AMD | 3.6 | - | 3.2 | 2.7 | 42 | 61 AMD cluster spend (GPU share 70%) |

## 6. GW to power the chips (facility GW)

| | 2025 | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---:|---:|---:|---:|---:|---:|
| Global AI chips shipped | 13.3 | 29.7 (27.5-32.2) | 41.1 (36.3-46.2) | 45.9 (37.3-55.2) | 49.7 (36.8-65.5) | 53.9 (36.9-76.5) |
| ... Nvidia | 9.3 | 19.3 | 24.1 | 22.7 | 22.1 | 21.7 |
| ... custom chips | 3.3 | 8.4 | 14.3 | 19.9 | 23.9 | 28.0 |
| ... AMD | 0.8 | 1.9 | 2.7 | 3.4 | 3.8 | 4.2 |
| US share | 72% | 76.5% | 74% | 69.5% | 69% | 68% |
| US chips | 8.6 | 22.3 | 28.6 | 29.1 | 30.6 | 32.5 |
| Chips outside the US | 4.7 | 7.4 | 12.5 | 16.8 | 19.1 | 21.4 |
| China domestic chips (not above) | 1.0 | 1.6 | - | - | - | - |

## 7. Where and when the US power is ready (facility GW switched on in the year)

| | 2025 | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---:|---:|---:|---:|---:|---:|
| US data-center power switched on | 12.4 | 14.7 | 28.8 | 39.8 | 43.4 | 45.4 |
| ... grid | - | 12.0 | 20.3 | 25.2 | 27.6 | 30.4 |
| ... on site | - | 2.7 | 8.5 | 14.5 | 16.0 | 16.0 |
| ... grid: PJM | - | 4.9 | 6.7 | 7.5 | 7.7 | 8.7 |
| ... grid: ERCOT | - | 1.6 | 3.8 | 4.8 | 5.5 | 6.0 |
| ... grid: MISO | - | 1.3 | 3.0 | 4.0 | 4.5 | 5.0 |
| ... grid: SERC | - | 1.7 | 2.8 | 3.5 | 4.0 | 4.3 |
| ... grid: SPP | - | 0.9 | 1.4 | 1.8 | 2.0 | 2.2 |
| ... grid: WECC | - | 1.3 | 2.2 | 2.8 | 3.0 | 3.2 |
| ... grid: NY/NE | - | 0.1 | 0.2 | 0.3 | 0.3 | 0.4 |
| Power ready for AI chips (with reused halls) | - | 16.2 | 32.1 | 41.4 | 43.8 | 45.7 |
| US chips that need power | 8.6 | 22.3 | 28.6 | 29.1 | 30.6 | 32.5 |
| Chips less power | - | 6.1 | -3.6 | -12.2 | -13.1 | -12.9 |
| P(chips are the limit) | - | 0.06 | 0.71 | 0.92 | 0.90 | 0.83 |
| Chips waiting for power, year end | - | 6.1 | 2.4 | 0.0 | 0.0 | 0.0 |
| Power waiting for chips, year end | - | 0.0 | 0.0 | 10.0 | 23.3 | 36.6 |

## 8. Tokens the fleet can make

| | 2025 | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---:|---:|---:|---:|---:|---:|
| AI chips in service, facility GW (year average) | 18.1 | 36.6 | 70.8 | 115.4 | 162.6 | 208.0 |
| Tokens a second per MW, fleet average (millions) | 0.97 | 2.36 | 5.40 | 9.26 | 12.67 | 17.06 |
| Tokens a second per MW, the year's new chips (millions) | 2.0 | 4.7 | 13.1 | 16.7 | 23.4 | 32.9 |
| Capacity at benchmark, quadrillion a month | 46 (32-64) | 227 (162-304) | 1,005 (688-1,462) | 2,801 (1,789-4,366) | 5,401 (3,295-8,697) | 9,294 (5,435-15,637) |
| At today's use, quadrillion a month | 6.2 (3.5-10.3) | 39.0 (22.7-64.0) | 191 (109-328) | 578 (315-1,039) | 1,114 (587-2,061) | 2,016 (1,027-3,876) |
| Growth at today's use (x a year) | - | 6.24 (5.35-7.72) | 4.92 (3.84-6.30) | 3.06 (2.67-3.42) | 1.92 (1.76-2.11) | 1.81 (1.62-2.04) |
| ... from more MW | - | 2.02 | 1.94 | 1.63 | 1.41 | 1.28 |
| ... from more tokens per MW | - | 2.38 | 2.31 | 1.73 | 1.36 | 1.34 |
| ... from a higher inference share | - | 1.29 | 1.10 | 1.09 | 1.00 | 1.06 |

Google check: Google's 3.2 quadrillion tokens a month (May 2026) over its own TPU fleet gives a use factor of 0.256 (0.180-0.379); our 2026 draw is 0.174 (0.113-0.259) (Google / ours = 1.47).
Demand growth (x a year): Google all surfaces 6.7 (May 2025 to May 2026); Google API 4.0 (Oct 2026, year on year); OpenAI API about 9.0 (annualized, Oct 2025 to Mar 2026); Microsoft about 2.9 (annualized); OpenRouter paid tokens 52x (Jan to Nov 2026); ByteDance Doubao about 6.0 (Dec 2026, year on year; about 12.2 quadrillion a month; China, outside our basis).
Token balance (WP53): demand growth the fleet can absorb even at Google's use factor (0.256), x a year from 2026, P50 (P10-P90): to 2027 6.63 (4.16-13.43), to 2028 4.36 (3.35-6.35), to 2029 3.33 (2.74-4.31), to 2030 2.84 (2.44-3.45). First year demand passes that most, at P50: 2x a year: not by 2030 (P(short) that year -); 3x a year: 2030 (P(short) that year 0.651); 4x a year: 2029 (P(short) that year 0.822); 5x a year: 2028 (P(short) that year 0.688); 6x a year: 2028 (P(short) that year 0.863).
Outside check (WP55, Epoch AI): inference capacity of chips sold to date grew 4.6 (4.2-5.1) from Q2 2025 to Q2 2026; ours grows 4.83 (4.14-5.98) from 2025 to 2026 and 12.63 from 2026 to 2028. With Epoch's additions carried forward at 3.2x a year, capacity grows 3.43 to 2027 and 3.27 to 2028 (two years 11.21); break-even growth to 2027 5.09, to 2028 4.08. At 2.5x a year (compute trend): two years 8.15; break-even to 2027 4.51, to 2028 3.48; P(short) in 2028 at 4x a year 0.735.
Measured share (WP56, Epoch AI chip sales): 57% of Epoch's 2026 count of non-China chip power is measured (8.15 of 14.25 GW); the rest is our fill. Nvidia, Q1-Q3 measured: our Q4 fill adds +10% in chip value on Q3, against about +14% implied by the fiscal Q4 guide (short by 0.11 GW of chip power). Google, Q1-Q2 measured: our H2 TPU value is 1.98x H1, against 2.05-2.12x for Broadcom's XPU revenue (short by 0.06-0.14 GW). AMD: MI450 units 50% above our fill add 0.2 GW. At the guides, Epoch's count gives 27.4-27.5 GW of facility power; ours is 29.7 (27.5-32.2).
Tokens and money (WP57, reconciliation weights): chips are the limit in 2028 in 57% of reconciled runs; 66% if money caps chips, 45.5% if money is ample (US chips 29.1 GW at our money, 35.3-37.5 GW when ample). The money-ample weight (45% now) must pass 78% for power to be the likelier 2028 limit (2029: 88%; 2030: 73%). 2027: 50% if money caps chips, 41% if ample. Base model, 2028: chips the limit in 92.4% at our money, 75.1% at money x 1.3, 65.5% at capacity. Token demand outgrows the fleet in 2028 above 4.36x a year (P50); P(short) in 2028 at 4x, 5x and 6x a year: 35%, 69%, 86% (4x on Epoch's trends: 46.5%-73.5%).
Money against the physical ceiling, 2028 (WP57): the money ceiling is 46.32 GW of global chips (P50) against a physical ceiling of 59.55 GW, and below it in 93% of draws. Nvidia's 2028 rent by world ($B, P50): caps_arrives 120.7; ample_arrives 173.5; ample_slow 140.8; caps_slow 115.7.

