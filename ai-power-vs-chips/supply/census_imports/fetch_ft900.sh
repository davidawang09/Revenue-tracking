#!/usr/bin/env bash
# Download monthly Census FT-900 Excel releases and keep only the exhibits we use.
# Usage: fetch_ft900.sh OUT_DIR FIRST_YYMM LAST_YYMM
# Plain HTTPS through the session proxy; no custom headers.
set -euo pipefail
OUT="$1"; FIRST="$2"; LAST="$3"
mkdir -p "$OUT/zips"
yy=${FIRST:0:2}; mm=${FIRST:2:2}
while :; do
  ym="${yy}${mm}"
  dest="$OUT/$ym"
  if [ ! -f "$dest/exh7.xlsx" ]; then
    url="https://www.census.gov/foreign-trade/Press-Release/ft900/ft900xlsx_${ym}.zip"
    if curl -sS -f -m 180 -o "$OUT/zips/$ym.zip" "$url"; then
      mkdir -p "$dest"
      python3 -I -c '
import sys, zipfile, re, os
z = zipfile.ZipFile(sys.argv[1]); d = sys.argv[2]
keep = re.compile(r"(^|/)(exh7|exh8|exh14|exh16|exh16a|exh1s)\.xlsx?$", re.I)
for i in z.infolist():
    name = os.path.basename(i.filename)
    if keep.search(i.filename) and name and not name.startswith("."):
        with z.open(i) as src, open(os.path.join(d, name), "wb") as dst:
            dst.write(src.read())
' "$OUT/zips/$ym.zip" "$dest"
      rm -f "$OUT/zips/$ym.zip"
      echo "ok $ym $(ls "$dest" | tr '\n' ' ')"
    else
      echo "miss $ym"
    fi
  fi
  [ "$ym" = "$LAST" ] && break
  m=$((10#$mm + 1)); y=$((10#$yy))
  if [ $m -gt 12 ]; then m=1; y=$((y + 1)); fi
  yy=$(printf "%02d" $y); mm=$(printf "%02d" $m)
done
