# WP22 market check (as of 2026-12-18)

Prices are as reported (Fs) or from company releases (F). Yields, default chances, shares and gaps are our arithmetic (E).

## CDS-implied 5-year default chance (risk-neutral, R = 40%)

| Obligor | Date | Spread (bp) | Chance [E] |
|---|---|---|---|
| Oracle | 2026-11-24 | 356 | 25.7% |
| Oracle | 2026-11-30 | 371 | 26.6% |
| Oracle | 2026-12-04 | 384.87 | 27.4% |
| CoreWeave | 2026-06 (early) | 452 | 31.4% |
| CoreWeave | 2026-07 (late) | 855 | 51.0% |
| CoreWeave | 2026-11 (late) | 1,155 | 61.8% |
| CoreWeave | 2026-11 (late) | 1,314 | 66.5% |

## Yields to maturity

| Bond | Price | Settle | Yield [E] |
|---|---|---|---|
| CoreWeave 9.75% senior notes due 1 Oct 2031 (unsecured; $1.0B, priced April 2026) | 76.3 | 2026-11-24 | 17.12% |
| CoreWeave 9.75% senior notes due 1 Oct 2031, late November | 74.23 | 2026-11-28 | 17.92% |
| Applied Digital ComputeCo 9.25% senior secured notes due December 2030 (CoreWeave tenant) | 97.0 | 2025-11-20 | 10.01-10.02% |
| Applied Digital 6.75% senior secured notes due 2031 (an investment-grade hyperscaler tenant, Polaris Forge 2) | 98.0 | 2026-03-20 | 7.18-7.25% |
| Applied Digital 7.0% senior secured notes due 2031 (CoreWeave tenant, fourth building at Polaris Forge 1) | 100.0 | 2026-06-20 | 7.00% |
| APLD ComputeCo 4: 8.500% senior secured notes due 2031, $1.49B (Delta Forge 1; a 'high investment-grade' US hyperscaler tenant) | 95.607 | 2026-12-11 | 9.63-9.82% |
| Raylan Finance (TeraWulf, Hawesville, Kentucky): 10.250% senior secured notes due 2031, $5.25B (Anthropic lease; Google support from the final hall) | 97.5 | 2026-12-28 | 10.91-11.03% |
| Beignet Investor (Meta Hyperion) 6.581% notes due 2049, A+ | 96.0 | 2026-07-28 | 6.93% |

## Pairs with one payer: price gap against power-evidence gap

| Pair | Leg | Size ($B) | Grade 1 of 2027-28 due | Late at mid rates, of 2027-28 due | Weak, later or unmapped, of size | Market |
|---|---|---|---|---|---|---|
| Meta | meta_beignet | 27.3 | 100% | 10% | 0% | El Paso priced at 7.534% (27 July 2026), about 0.4 points over Hyperion (FT); Hyperion at about 96 cents then. |
|  | meta_sopaipilla | 12.4 | 32% | 18% | 45% |  |
| Meta (offtaker; CoreWeave borrows) | crwv_ddtl4 | 8.5 | 100% | 10% | 0% | DDTL 4 at SOFR + 225 bp (A3; 30 March 2026); DDTL 4.5 at SOFR + 300 bp (A- Fitch, Baa1 Moody's; 14 December 2026). |
|  | crwv_ddtl45 | 4.3 | 100% | 10% | 0% |  |
| Oracle (tenant, for OpenAI) | vantage_frontier | 23.25 | 100% | 10% | 0% | Frontier at about SOFR + 250 bp at launch (no later price found); Jupiter quoted 89-91 cents in September 2026, after its permit and pipeline delays (spread at issue not found). |
|  | jupiter_loan | 18.0 | 0% | 54% | 100% |  |

## Oracle: chance that idle-power cash charges pass 10% of operating cash flow [E]

| Case | 2028 | 2029 | 2030 |
|---|---|---|---|
| inside_view_base | 7.1% | 21.3% | 29.2% |
| reconciled | 6.8% | 14.5% | 18.3% |
| caps_arrives_world | 12.0% | 26.6% | 33.9% |
| base_rates_mid | 0.7% | 6.3% | 12.4% |
| lab_chain_first | 26.3% | 45.4% | 52.5% |

## Drift over 2026 [E]

- Data-center SASB spread: +33 bp from late June to 16 October; premium over other SASB 6 bp, then 28 bp.
- Applied Digital new-issue yields: apld_cc1 10.01-10.02%; apld_cc2 7.18-7.25%; apld_cc3 7.00%; apld_df1 9.63-9.82%; June to December change 2.63-2.83 points (from the unrounded yields).
- CoreWeave 5-year CDS: 2026-06 (early) 452 bp, 2026-07 (late) 855 bp, 2026-11 (late) 1,314 bp.
- GPU-backed loans, payer gap: 575-675 bp between no investment-grade customer and an investment-grade offtaker.

## The two site-note issues of December 2026 [E] (checked on 2027-01-02)

- Yield at issue: Applied Digital, Delta Forge 1 9.63-9.82%; TeraWulf, Kentucky 10.91-11.03%; gap at the same maturity 1.20-1.29 points.
- TeraWulf bears 8.5625 points of the coupon (a cost of 9.20-9.32% at the issue price); the tenant bears 1.6875 points, $89M a year, 9.3% of the lease's average yearly revenue.
- TeraWulf coupons: 2025-10 (Lake Mariner) 7.75%; 2026-12 (Kentucky) 10.25%; change 2.5 points.

## Checks

- ok: crwv_975_2031_late_nov: our yield within 0.5 point of the reported 17.9% (17.92)
- ok: pair_meta: legs found in debt_by_site (['meta_beignet', 'meta_sopaipilla'])
- ok: pair_coreweave_meta: legs found in debt_by_site (['crwv_ddtl4', 'crwv_ddtl45'])
- ok: pair_oracle_sites: legs found in debt_by_site (['vantage_frontier', 'jupiter_loan'])
- ok: every source id is in the sources map ([])
- ok: every source has an https URL ([])
- ok: no unused sources ([])
- ok: Oracle CDS-implied chance rises with the spread ([0.257, 0.266, 0.274])
- ok: the two December site-note issues have the same grade of power evidence in our map ([1.0, 1.0])
- ok: TeraWulf's Kentucky issue yields more than Applied Digital's Delta Forge 1 issue at the same maturity ([1.2, 1.29])
