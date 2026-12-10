# Work plan: supply chain, bottom-up

Started 2026-12-10. The user asked for proper bottom-up analysis for
institutional investment, with more granularity on the supply chain, and for
the work to continue after usage caps reset.

## Where the work goes

- Doc: https://claude.ai/artifact/R99aBXCYACC5Cx6ohLAihD
  (project c37e8f8c-a35a-4dc0-8f1c-545e7ba30978).
- Tab "Supply chain, bottom-up": file 3d853b0b-105a, body node 6a03d22f-e028.
  Each workstream fills one pending block there: `replace` the pending block
  with `## <heading>` + body (`"as":"markdown"`, no guard needed for a pending
  block). Charts: one `batch` (widget + embed), then a screenshot read.
- Main tab body node bcfdcfd1-da3a: update it where a number changes (chip-side
  tables, power-side tables, bottom line, signposts).
- Repo: scripts and data under `ai-power-vs-chips/supply/<workstream>/`.
  Commit and push to `claude/bold-clarke-4osjaw` after each workstream, then
  mark it done below.

## Rules

- Primary and government sources first. Open the pages we take numbers from.
- Labels: [F] fact, [F, secondary] fact from press or extracts, [E] estimate,
  [I] inference, [S] speculation.
- Plain HTTP requests only: no browser spoofing, no personal details in
  requests. Downloads go in their own new folder; run Python on them with -I.
- Style: ASD-STE100 about 80% of the way; answer first; diagrams where they help.

## Workstreams

| # | Workstream | Pending block (tab body 6a03d22f-e028) | Status |
|---|---|---|---|
| 1 | US arrivals: Census imports of servers and parts (HS 8471, 8473), by month and country | m3xvjp5kpc2.311 | done 2026-12-10: FT-900 end-use, ATP by country, NAICS duty; about 20 GW (13-30) arrives in 2026 |
| 2 | Accelerators by product: CoWoS wafers by customer, packages per wafer, units, power, IT GW | m3xvjp5kpc2.312 | done 2026-12-10: 2027 plan 50 GW (46-55) vs model 44; CoWoS 83% used; HBM +71% needed; 2028 capacity ~1.8x demand forecasts |
| 3 | HBM by maker: wafers, bits, HBM4 qualification, stacks per accelerator | m3xvjp5kpc2.313 | done 2026-12-10: HBM 6.6 EB in 2027 (+55%) vs need 6.3 on a shipment basis; ceiling 53 GW vs plan 50 and CoWoS 61; P(short) 0.25; 8-high lifts it to 59; price $15 to $31.5/GB; 2026 residual 0.48 EB hints chips ~32 GW |
| 3b | Model v4: fold WS2-3 into the chip path (2027 toward 49-50 GW; test 2026 at 30-32 GW); update main-tab numbers | main tab | open |
| 4 | Substrates and T-glass by maker | m3xvjp5kpc2.314 | open |
| 5 | Optics and networking: transceivers per GPU, lasers, switch chips | m3xvjp5kpc2.315 | open |
| 6 | Racks: ODM output (Foxconn, Quanta, Wistron, Wiwynn), liquid cooling | m3xvjp5kpc2.316 | open |
| 7 | Gas turbines, engines and fuel cells by maker | m3xvjp5kpc2.317 | open |
| 8 | Transformers and switchgear | m3xvjp5kpc2.318 | open |
| 9 | Electricians and construction labor (BLS) | m3xvjp5kpc2.319 | open |
| 10 | Monthly trackers (refresh after each workstream) | m3xvjp5kpc2.320 | open |
| 0 | Binding map, drawn (do after 1-8) | m3xvjp5kpc2.310 | open |

After 0-10: deepen where a number in the doc is weakest (one source, or wide
range), and fold changed inputs into a model v4.

## Notes for later workstreams

- api.census.gov is allowed but now needs an API key in a `key` query
  parameter, which the network-secret form cannot add. We use the keyless FT-900
  Excel releases on www.census.gov instead (`supply/census_imports/fetch_ft900.sh`).
  HS6-by-country detail needs the key: the user would add CENSUS_API_KEY as an
  environment variable, and a new session picks it up.
- News sites outside the allowlist cannot be opened (WebFetch fails too). Prefer
  allowed hosts: www.tomshardware.com, www.trendforce.com, www.sec.gov,
  investor.nvidia.com, investor.tsmc.com, newsletter.semianalysis.com,
  www.datacenterdynamics.com, www.utilitydive.com.

## Resume

Scheduled task `trig_01RVT7paAaMJta7xs3gsuT3J` ("Supply-chain deep dive:
resume every 5 hours") fires into this session at minute 39 every 5 hours
(UTC). When all work is done, disable it with update_trigger (enabled=false).
