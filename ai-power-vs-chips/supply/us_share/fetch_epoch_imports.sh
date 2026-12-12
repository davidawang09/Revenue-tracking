#!/usr/bin/env bash
# Usage: fetch_epoch_imports.sh <out_dir>
# Downloads Epoch AI's "AI chip imports" country file (CC BY 4.0, https://epoch.ai/data/ai-chip-imports)
# with a plain HTTP GET. extract_epoch_imports.py reads ai_chip_trade_by_country.csv.
set -euo pipefail
out=${1:?usage: fetch_epoch_imports.sh <out_dir>}
mkdir -p "$out"
curl -sSfL --max-time 60 -o "$out/ai_chip_trade_by_country.csv" https://epoch.ai/data/ai_chip_trade/ai_chip_trade_by_country.csv
ls -la "$out"
