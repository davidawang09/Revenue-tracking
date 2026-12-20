"""OpenRouter State of AI 2026 -> rough bridge from tokens to dollars, GPUs and megawatts.
Usage: python3 -I openrouter_bridge.py <inputs/openrouter_soai2026.json> <out.json>
The report's figures are [F, secondary]; every output here is our estimate [E]."""
import json, math, sys
from datetime import date
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

src, out = sys.argv[1], sys.argv[2]
d = json.load(open(src))
F, A = d["report"], d["assumptions"]
LMH = ("low", "mid", "high")
res = {"source": d["source"]}

# 1) Tokens are not dollars: price per paid token and implied price elasticity
g = F["paid_index"]
def elasticity(a, b):  # % change in tokens per % change in price, log basis
    p_a, p_b = g[a]["spend"] / g[a]["tokens"], g[b]["spend"] / g[b]["tokens"]
    return math.log(g[b]["tokens"] / g[a]["tokens"]) / math.log(p_b / p_a)
res["growth_jan5_to_nov23"] = {"paid_tokens": g["nov23"]["tokens"], "paid_spend": g["nov23"]["spend"],
                               "price_per_token": hround(g["nov23"]["spend"] / g["nov23"]["tokens"], 3)}
res["elasticity"] = {"jan5_to_nov23": hround(elasticity("jan5", "nov23"), 2),
                     "oct5_to_nov16_stall": hround(elasticity("oct5", "nov16"), 2),
                     "oct5_to_nov23": hround(elasticity("oct5", "nov23"), 2)}
res["oct5_to_nov23_change"] = {"paid_tokens": hround(g["nov23"]["tokens"] / g["oct5"]["tokens"] - 1, 3),
                               "paid_spend": hround(g["nov23"]["spend"] / g["oct5"]["spend"] - 1, 3)}

# Signpost thresholds for the spend pause (weeks counted from Monday Jan 5, 2026)
def wks(a, b):
    return (b - a).days / 7
w = wks(date(2026, 1, 5), date(2026, 10, 5))
pace = g["oct5"]["spend"] ** (1 / w)
four_months = 52 / 12 * 4
res["spend_signposts"] = {
    "jan_oct_weekly_growth": hround(pace - 1, 4),
    "jan_oct_pace_over_4_months": hround(pace ** four_months, 2),
    "past_stall_recovery_over_4_months": F["past_stall_recovery_multiple_4m"],
    "power_side_index_by_late_march_2027": hround(g["nov23"]["spend"] * F["past_stall_recovery_multiple_4m"], 1),
    "money_side_index_band": [hround(g["nov23"]["spend"] * 0.85, 1), hround(g["nov23"]["spend"] * 1.25, 1)]}
res["weekly_tokens_growth_dec1_2025_to_late_nov_2026"] = hround(
    F["weekly_tokens_last_full_week_nov_2026"] / F["weekly_tokens_week_of_2025_12_01"], 1)

# 2) Cost of one agentic token, in cached-input units, at the report's price ratios
R = F["price_ratio_vs_cached_input"]
def agent_cost(io, cache):
    i, o = io / (io + 1), 1 / (io + 1)
    parts = {"cached_reads": i * cache, "uncached_input": i * (1 - cache) * R["uncached_input"],
             "output": o * R["output"]}
    tot = sum(parts.values())
    return {"cost_units": hround(tot, 3), "shares": {k: hround(v / tot, 3) for k, v in parts.items()}}
a_jan = agent_cost(F["agentic_input_output_ratio"]["jan"], F["agentic_cache_rate"]["week_2025_12_01"])
a_nov = agent_cost(F["agentic_input_output_ratio"]["nov"], F["agentic_cache_rate"]["week_2026_11_09"])
res["agent_token_cost"] = {"dec_jan": a_jan, "nov": a_nov,
                           "change": hround(a_nov["cost_units"] / a_jan["cost_units"] - 1, 3)}

# 3) GPUs and MW behind the late-November flow, from spend
tok_wk = F["weekly_tokens_last_full_week_nov_2026"]
price = F["price_per_1m_paid_usd"]["nov23"]
spend_yr, h100e_spend = {}, {}
for k, ps, m, usd in zip(LMH, A["paid_share_of_tokens"], A["provider_gross_margin"], A["usd_per_h100e_hour"]):
    s = tok_wk * ps * price / 1e6 * 52
    spend_yr[k] = hround(s / 1e9, 2)
    h100e_spend[k] = hround(s * (1 - m) / (usd * 8760))
res["spend_per_year_busd"] = spend_yr
res["provider_gpu_cost_per_year_busd"] = {k: hround(spend_yr[k] * (1 - m), 2)
                                          for k, m in zip(LMH, A["provider_gross_margin"])}
res["h100e_from_spend"] = h100e_spend

# 4) Cross-check from compute: uncached input (prefill) and output (decode)
io, cache = F["paid_input_output_ratio"]["late_nov"], F["paid_cached_share_of_input"]["late_nov"]
tps = tok_wk / (7 * 86400)
uncached_tps = tps * io / (io + 1) * (1 - cache)
output_tps = tps / (io + 1)
h100e_flops = {}
for k, n, dec, u in zip(LMH, A["active_params_b"], A["decode_tokens_per_h100e_s"], A["avg_utilization"]):
    prefill = uncached_tps * 2 * n * 1e9 * A["prefill_attention_multiplier"] / (A["h100e_fp8_dense_flops"] * A["prefill_mfu"])
    decode = output_tps / dec
    h100e_flops[k] = {"busy": hround(prefill + decode), "installed": hround((prefill + decode) / u)}
res["token_mix_late_nov"] = {"tokens_per_s": hround(tps), "uncached_input_share": hround(io / (io + 1) * (1 - cache), 3),
                             "output_share": hround(1 / (io + 1), 4)}
res["h100e_from_compute"] = h100e_flops

# 5) Facility MW (both methods), and share of new US AI capacity in 2026
def mw(h, kw):
    return hround(h * kw * A["pue"] / 1000, 1)
lo = min(h100e_spend["low"], h100e_flops["low"]["installed"])
hi = max(h100e_spend["high"], h100e_flops["high"]["installed"])
mid = hround((h100e_spend["mid"] + h100e_flops["mid"]["installed"]) / 2)
kw = dict(zip(LMH, A["it_kw_per_h100e"]))
res["h100e_range"] = {"low": lo, "mid": mid, "high": hi}
res["facility_mw"] = {"low": mw(lo, kw["low"]), "mid": mw(mid, kw["mid"]), "high": mw(hi, kw["high"])}
res["share_of_new_us_ai_capacity_2026"] = {k: hround(v / (A["us_new_ai_capacity_2026_gw"] * 1000), 4)
                                           for k, v in res["facility_mw"].items()}

# 6) Compute growth Jan -> Nov: spend growth, adjusted for GPU-hour cost and margin changes
sg = g["nov23"]["spend"]
res["compute_growth_jan5_to_nov23"] = {k: hround(sg * f / (1 + c), 1) for k, f, c in
                                       zip(LMH, A["cost_share_of_spend_change_factor"], A["gpu_hour_cost_change_jan_nov"])}

json.dump(res, open(out, "w"), indent=1)
print(json.dumps(res, indent=1))
