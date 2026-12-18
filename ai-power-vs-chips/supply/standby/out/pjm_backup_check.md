# A PJM backup rule on the standby-generator balance (WP43)

GW of generator nameplate a year; P50 (P10-P90). The base is WP32's (today's designs). Written by supply/standby/pjm_backup_check.py.

DOE gave PJM 5 backup-generator orders in 2026, in force on 29 days. DOE says more than 35 GW of unused backup generation remains available nationwide; WP32 uses 55 GW of US data-center diesel installed in 2024.

| | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---:|---:|---:|---:|---:|
| PJM share of US grid adds | 42% | 33% | 30% | 28% | 29% |
| PJM AI grid adds, GW (P50) | 4.5 | 6.3 | 7.2 | 7.5 | 8.4 |
| Share of the year a rule is in force | 0% | 50% | 100% | 100% | 100% |
| US supply | 12.7 (11.1-14.5) | 17.4 (15.3-19.9) | 21.8 (18.9-25.0) | 24.2 (20.8-28.0) | 26.9 (22.9-31.5) |
| US need, base | 8.9 (6.4-12.4) | 13.6 (9.3-19.9) | 16.9 (11.3-25.1) | 18.2 (12.1-27.4) | 19.6 (12.7-29.9) |
| P(US short), base | 10% | 21% | 22% | 20% | 19% |
| Added need, PJM grid rules | 0.0 (0.0-0.0) | 0.6 (0.0-1.3) | 1.3 (0.0-2.9) | 1.3 (0.0-3.1) | 1.4 (0.0-3.5) |
| US supply / need, PJM grid rules | 1.44 (1.00-2.04) | 1.22 (0.84-1.77) | 1.18 (0.82-1.72) | 1.22 (0.83-1.79) | 1.26 (0.84-1.90) |
| P(US short), PJM grid rules | 10% | 24% | 28% | 25% | 23% |
| Sets short, PJM grid rules (P50; P90) | 0.0; 0.0 | 0.0; 3.1 | 0.0; 4.6 | 0.0; 4.6 | 0.0; 4.7 |
| AI grid power waiting for sets, PJM grid rules (P50; P90) | 0.0; 0.0 | 0.0; 5.5 | 0.0; 8.0 | 0.0; 8.1 | 0.0; 8.3 |
| Added need, PJM one-to-one | 0.0 (0.0-0.0) | 2.3 (1.3-3.4) | 5.1 (3.0-7.9) | 5.3 (3.0-8.3) | 6.0 (3.3-9.4) |
| US supply / need, PJM one-to-one | 1.44 (1.00-2.04) | 1.09 (0.77-1.55) | 0.97 (0.69-1.39) | 1.01 (0.70-1.47) | 1.03 (0.71-1.55) |
| P(US short), PJM one-to-one | 10% | 38% | 54% | 49% | 46% |
| Sets short, PJM one-to-one (P50; P90) | 0.0; 0.0 | 0.0; 5.1 | 0.6; 9.3 | 0.0; 9.5 | 0.0; 10.5 |
| AI grid power waiting for sets, PJM one-to-one (P50; P90) | 0.0; 0.0 | 0.0; 8.0 | 0.9; 13.4 | 0.0; 13.9 | 0.0; 15.2 |
| Added need, PJM one-to-one, batteries take part | 0.0 (0.0-0.0) | 1.7 (1.0-2.6) | 3.8 (2.1-6.1) | 3.9 (2.2-6.3) | 4.4 (2.4-7.2) |
| US supply / need, PJM one-to-one, batteries take part | 1.44 (1.00-2.04) | 1.13 (0.79-1.63) | 1.04 (0.72-1.50) | 1.07 (0.74-1.58) | 1.10 (0.74-1.67) |
| P(US short), PJM one-to-one, batteries take part | 10% | 33% | 45% | 40% | 38% |
| Sets short, PJM one-to-one, batteries take part (P50; P90) | 0.0; 0.0 | 0.0; 4.5 | 0.0; 7.9 | 0.0; 8.1 | 0.0; 8.7 |
| AI grid power waiting for sets, PJM one-to-one, batteries take part (P50; P90) | 0.0; 0.0 | 0.0; 7.3 | 0.0; 11.9 | 0.0; 12.2 | 0.0; 13.3 |
| P(US short), US-wide grid rules (WP32) | 23% | 47% | 47% | 43% | 40% |
| P(US short), US-wide one-to-one (WP32) | 89% | 96% | 95% | 93% | 91% |

DOE orders to PJM in 2026:

| Order | Days | Event |
|---|---:|---|
| 202-26-06 and 06A (2026-01-26 to 2026-02-02) | 8 | Winter Storm Fern |
| 202-26-23 (2026-05-18 to 2026-05-20) | 3 | Heat with planned outages of more than 40 GW; reserves under 5,800 MW expected at the 18 May peak |
| 202-26-33 and 33A (2026-07-01 to 2026-07-07) | 7 | Heat (in force from 11:59 PM on 30 June) |
| 202-26-35 (2026-07-15 to 2026-07-21) | 7 | Heat (in force from 11:59 PM on 14 July) |
| 202-26-50 (2026-10-13 to 2026-10-16) | 4 | Autumn outages of 61,591 MW; PJM within 900 MW of its reserve margin on 14 October; worst in the BGE, PEPCO and Dominion zones |

## PJM's filings of 16 November 2026, the load transfers and the permit limits (WP44)

PJM already serves about 10 GW of computational load. Load moved off the grid to on-site generators in 2024-07-10 (1.5 GW), 2025-02-17 (1.8 GW), 2026-07-22 (3.9 GW); the largest was 39% of the existing load. Ride-through rules (ER27-522-000) are asked from 2027-01-16; interim and non-firm services (ER27-531-000) from 2027-03-16; Fast Energization opens in late November 2027 and its first cycle ends in 2029.

Sensitivity: the rule in force from 2027-03-16 (80% of 2027; WP43 uses 50%). 2028 onward does not change.

| Case | P(US short) 2027, WP43 | P(US short) 2027, from the filed date | US supply / need P50 2027, WP43 | Same, from the filed date |
|---|---:|---:|---:|---:|
| PJM grid rules | 24% | 26% | 1.22 | 1.19 |
| PJM one-to-one | 38% | 50% | 1.09 | 1.00 |
| PJM one-to-one, batteries take part | 33% | 42% | 1.13 | 1.06 |

Virginia (Dominion zone): the part of US AI grid adds that Virginia's generator rules touch (Tier 4-equivalent limits for permits applied for from 1 July 2026; no diesel demand response).

| Year | Share of US AI grid adds | AI grid adds, GW | Sets at today's cover, GW | Sets at one-to-one cover, GW | Share of US need at today's cover |
|---|---:|---:|---:|---:|---:|
| 2027 | 7% | 1.3 (1.0-1.8) | 0.6 (0.3-1.0) | 1.6 (1.1-2.1) | 4% |
| 2028 | 5% | 1.2 (0.9-1.7) | 0.5 (0.3-0.9) | 1.5 (1.0-2.0) | 3% |

Tier 4 controls add $120 per kW to a set ($31-250), 20% of the standby model's P50 price of $600 per kW (5%-42%). On Virginia's sets (P50) that is 2027: $71M at today's cover, $189M at one-to-one; 2028: $66M at today's cover, $175M at one-to-one.
