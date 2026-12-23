# Wafer capacity by node, customers, chips and power, 2026-2028 (WP134)

All shares are estimates. No foundry publishes capacity or customer shares by node.
As counted = chips that the trackers count for each wafer bought. Die level = the build from the
die (die_build.md), for Nvidia's two GPU families.

## 1. Capacity by node (TSMC, thousand wafers a year)

| Node | 2026 | 2027 | 2028 | Wafers a month, k | Label |
|---|---|---|---|---|---|
| 2 nm | 766 (736-797) | 1529 (1456-1591) | 2684 (2450-2907) | 94 / 181 / 260 in December | Fs/E |
| 3 nm | 1873 (1851-1893) | 2491 (2435-2543) | 2857 (2731-2991) | 185 / 222 / 251 in December | Fs/E |
| 5/4 nm | 2280 (1800-2760) | 2160 (1680-2640) | 2040 (1440-2640) | 190 / 180 / 170, year average | E |

## 2. Revenue by node against wafers (check)

| Quarter | Node | Share of wafer revenue | Revenue, $B | Wafers a month implied, k (high, mode, low price) | Reported capacity, k a month | Reading |
|---|---|---|---|---|---|---|
| 2Q26 | N2 | 3% | 1.05 | 11 / 12 / 12 | 55 | output at 0.21 of capacity (ramp) |
| 2Q26 | N3 | 30% | 10.49 | 130 / 152 / 175 | 150 | $23.3k of revenue a wafer start |
| 2Q26 | N5 | 33% | 11.54 | 145 / 203 / 241 | - | no capacity report |
| 3Q26 | N2 | 8% | 3.25 | 34 / 36 / 39 | 70 | output at 0.52 of capacity (ramp) |
| 3Q26 | N3 | 33% | 13.41 | 166 / 194 / 224 | 165 | $27.1k of revenue a wafer start |
| 3Q26 | N5 | 28% | 11.38 | 143 / 200 / 237 | - | no capacity report |
| 3Q26 | N7 | 10% | 4.06 | 123 / 135 / 151 | - | no capacity report |

2 nm in the first half of 2026: starts implied by revenue 144k against 330k of reported capacity (0.44). The 2 nm numbers for 2026 in this file are capacity; output was lower.

## 3. Who uses 3 nm (thousand wafers)

| Item | 2026 | 2027 | 2028 |
|---|---|---|---|
| Capacity | 1873 | 2491 | 2857 |
| AI wafers started in the year (share of node) | 1069 (57.1%) | 2052 (82.4%) | 2498 (87.4%) |
| Smartphones | 437 (23.3%) | in the next row | in the next row |
| PCs and other (2026); phones, PCs and other (2027, 2028) | 367 (19.6%) | 439 (17.6%) | 359 (12.6%) |
| AI wafers that feed the year's shipments | 711 | 1752 | 2372 |

Wafers that the year's AI chips need, as counted (share of the node; share of the AI need):

| Vendor | 2026 | 2027 |
|---|---|---|
| Nvidia | 132 (7%; 25.8%) | 1085 (43.6%; 56.5%) |
| Google | 248 (13.2%; 48.4%) | 446 (17.9%; 23.2%) |
| Amazon | 70 (3.7%; 13.7%) | 203 (8.1%; 10.6%) |
| AMD | 18 (1%; 3.5%) | 35 (1.4%; 1.8%) |
| Other ASICs | 44 (2.3%; 8.6%) | 153 (6.1%; 8%) |
| Total | 512 (27.3%) | 1922 (77.2%) |
| Need over the AI wafers that feed the year | 0.72 | 1.1 |
| Nvidia at the die-level conversion | 92 (4.9%; 19.5%) | 705 (28.3%; 45.7%) |
| Total with Nvidia at die level, over the AI wafers | 0.66 | 0.88 |

The 2027 total is the sum of the vendors' P50s; the logic model's P50 of the total is 1928. The model's own ratio for 2027 is supply over need = 0.89: it adds the dies banked in 2026 to supply, and the 2026 calibration and the yield gain to need.

By wafers started in calendar 2026 (E): Nvidia 356-443k (19%-23.6% of the node); all AI vendors 809-963k, against 1069k AI wafers started in the model.

The same wafers by design house (share of the node; share of the AI need):

| Design house | 2026 | 2027 |
|---|---|---|
| Nvidia | 132 (7%; 25.8%) | 1085 (43.6%; 56.5%) |
| AMD | 18 (1%; 3.5%) | 35 (1.4%; 1.8%) |
| Broadcom (Google's TPUs, Meta, OpenAI, other XPUs) | 284 (15.2%; 55.5%) | 570 (22.9%; 29.7%) |
| Amazon (own design, with Alchip and Marvell) | 70 (3.7%; 13.7%) | 203 (8.1%; 10.6%) |
| Microsoft (Maia) | 8 (0.4%; 1.6%) | 29 (1.2%; 1.5%) |

## 4. Who uses 2 nm (thousand wafers)

| Item | 2026 | 2027 | 2028 |
|---|---|---|---|
| Capacity | 766 | 1529 | 2684 |
| Apple | 368 (48%) [Fs] | 593 (38.8%; 30.6-46.9%) [E] | 702 (26.2%; 20.9-32%) [E] |
| AI accelerators, wafers for the year's shipments | 7 (0.9%) | 52 (3.4%) | 369 (13.7%) |
| of which Nvidia | 0 | 0 | not split; its 2028 GPU is reported on the A16 node |
| of which AMD; Amazon | 6; 0 | 32; 19 | not split |
| Other phone chips, PC chips and server CPUs | 51.1% | 57.8% | 60.1% |
| Apple's share if every Apple wafer were on 2 nm (ceiling) | 100% | 100% | 58.1% |

## 5. Who uses 5/4 nm (thousand wafers)

| Item | 2026 | 2027 | 2028 |
|---|---|---|---|
| Output (mode) [E] | 2280 | 2160 | 2040 |
| Nvidia as counted (share) | 735 (32.2%) | 345 (16%) | 70 (3.5%) |
| Nvidia at die level (share) | 359 (15.8%) | 167 (7.7%) | 34 (1.7%) |
| Google (Broadcom), older parts | 8 (0.4%) | - | - |
| Amazon, older parts | 28 (1.2%) | - | - |
| AMD, older parts | 2 (0.1%) | - | - |
| AI total as counted | 774 (34%) | | |

## 6. 2028: wafers by vendor (E)

Plan GW / (the vendor's 2027 facility kW per wafer x 1.08). 3 nm and 2 nm together.

| Vendor | kW per wafer, 2027 | Wafers for the 2028 plan, k | Share of the AI need, Nvidia's low plan | Share, Nvidia's high plan |
|---|---|---|---|---|
| Nvidia | 19.3 | 1410-2228 | 44.8% | 56.2% |
| Google | 21.9 | 787 | 25% | 19.9% |
| Amazon | 21.3 | 496 | 15.8% | 12.5% |
| AMD | 54.2 | 162 | 5.2% | 4.1% |
| Other ASICs | 23.7 | 289 | 9.2% | 7.3% |
| Total need | | 3145-3963 | | |
| AI wafers in the model | | 2744 (2590-2913) | supply over need 0.87 | 0.69 |

The A16 node (the 2 nm family with backside power) is inside the 2 nm numbers of 2028.

## 7. Chips and power by vendor

| Vendor | 2026 packages, M | kW | facility GW | 2027 packages, M | kW | facility GW | 2028 packages, M | kW | facility GW |
|---|---|---|---|---|---|---|---|---|---|
| Nvidia | 6.51 | 1.43 | 17.63 | 7.86 | 1.92 | 28.19 | 6.2-9.8 | 2.5 | 29.5-46.6 |
| Google | 3.21 | 0.93 | 5.65 | 5.05 | 1.04 | 9.77 | 7 | 1.4 | 18.6 |
| Amazon | 1.81 | 0.59 | 2.02 | 3.11 | 0.81 | 4.72 | 5 | 1.2 | 11.4 |
| AMD | 0.64 | 1.47 | 1.78 | 0.94 | 2.07 | 3.63 | 2 | 2.5 | 9.5 |
| Other ASICs | 0.5 | 0.9 | 0.86 | 1.68 | 1.16 | 3.63 | 3 | 1.3 | 7.4 |
| Total | 12.66 | | 27.93 | 18.72 (17.32-20.21) | | 50.07 (46.04-54.52) | 23.2-26.8 | | 76.4-93.5 |

kW = chip power a package. Facility GW = chip GW x 1.9. 2026 = counted; 2027 = plans; 2028 = forecasts.

## 8. From wafers to power (facility GW)

| Item | 2026 | 2027 | 2028 |
|---|---|---|---|
| Chips counted (2026) or wanted (2027, 2028), world | 27.93 | 50.07 (46.04-54.52) | 76.4-93.5 |
| What the wafers allow, as counted | no limit (wafers 1.38 times the need) | 46.08 (41.77-50.59) | 61.92 (54.14-70.31) |
| What the wafers allow, Nvidia's main 2027 GPU at die level | | 52.24 (46.9-58.62) | 72.67 (62.6-83.71) |
| Packages the wafers allow, as counted, M | | 17.2 | 17.8-18.8 |
| What the model ships, world | 29.7 (27.5-32.2) | 41.1 (36.3-46.2) | 45.9 (37.3-55.2) |
| What the model ships to US sites | 22.3 (20.4-24.3) | 28.6 (24.8-32.7) | 29.1 (23.1-35.9) |
| US power switched on in the year | 14.7 (11.6-18.8) | 28.8 (21.9-37.4) | 39.8 (29.6-52.4) |

## 9. Cross-checks

Nvidia's payments to TSMC in 2025: $23.2B [Fs]. Less packaging ($6.7B, 5.5-7.9) and other wafers ($3B, 2-5) [E], $13.5B (10.3-15.7) is left for AI wafers. At $21.2k to $26.5k a wafer (Morgan Stanley's 2025 figures) that buys 565k wafers (387-742). Morgan Stanley projected 535k. The chips that the tracker counted in 2025 need 233k at the die-level conversion; the payment would then be $57.8k a wafer.

Packaging (CoWoS) wafers by customer, Morgan Stanley through trade press [Fs], against our model:

| Customer | 2026 MS | 2026 ours | 2027 MS | 2027 ours (P50) |
|---|---|---|---|---|
| Nvidia | 744k (53.4%) | 595k | 1228k (45.6%) | 884k |
| AMD (MS counts server CPUs too) | 130k (9.3%) | 105k | 530k (19.7%) | 142k |
| Broadcom (ours for 2027: Google only) | 300k (21.5%) | 150k | 484k (18%) | 447k |
| Total | 1394k | | 2694k | |

Morgan Stanley's packaging wafers for Nvidia in 2027 are 1.39 times the wafers that our Nvidia plan needs.

## 10. Other fabs

| Fab | AI use | Capacity | Timing | In the US buyers' fleet, 2026-2028 |
|---|---|---|---|---|
| Samsung (Taylor, Texas; 2 nm) | Tesla's AI5 (split with TSMC) and AI6 chips | contract about 16k wafer starts a month at first; talks of about 40k | volume in 2H27 | small, from late 2027; these chips are for cars, robots and Tesla's own training |
| Intel (18A; 14A later) | Intel's own CPUs; a first outside 18A customer, not named in our sources | not disclosed | outside 14A customers in 2028-2029 | not material for accelerators; Intel's packaging (EMIB-T) is in the packaging model |
| SMIC (7 nm class) | Huawei Ascend and other Chinese accelerators | 45k wafers a month at end-2025, 60k in 2026, 80k in 2027 (SemiAnalysis); 18k AI wafers a month at best by 2027 (Morgan Stanley) | now | none; these chips stay in China |
