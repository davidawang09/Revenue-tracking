# Chart edge check (WP113)

Charts read: 69. Findings: 0 (none). Acknowledged matches (read by hand; the manifest's edge_ok): 2. Charts with a whole-percent formatter and no edge branch, but no edge value in their data now: 4 (watch them when their data change).

| Chart | Tab | Check | Detail |
|---|---|---|---|
| none | | | |

Acknowledged:

- fb01921c-6b53 (recon), p:40.0; recon/out/capex_guide_reading.json /rows[28]/p_chips_bind/2027 = 0.4005: the 2027 point at a $1,275B guide sum (0.4004); the chart plots $850B-$1,450B in $25B steps, not the $1,475B row
- fb01921c-6b53 (recon), p:47.9; recon/out/capex_guide_reading.json /rows[11]/p_chips_bind_reading_b/2027 = 0.4785: the second reading's 2027 point at $1,050B (0.479); the $1,055B row is not plotted

Watch (no edge value now): 3754ffeb-c6db (main), e77d5542-6fc1 (main), 8c500fd6-dc99 (supply), 95f8c2bc-6405 (recon).
