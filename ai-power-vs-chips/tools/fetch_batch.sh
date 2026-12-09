#!/usr/bin/env bash
# Usage: fetch_batch.sh <list.tsv>   (each line: name<TAB>url)
# Plain HTTP GET (no browser spoofing). Each page goes into its own new directory.
OUT=${OUT:-$PWD/pages}
HERE=$(cd "$(dirname "$0")" && pwd)
while IFS=$'\t' read -r name url; do
  [ -z "$name" ] && continue
  d="$OUT/$name"
  mkdir -p "$d"
  code=$(curl -s -L --max-time 30 -o "$d/page.html" -w "%{http_code} %{size_download}" "$url")
  echo "$url" > "$d/url.txt"
  if [[ "$code" == 200* ]]; then
    python3 -I "$HERE/html2text.py" "$d/page.html" "$d/page.txt" >/dev/null 2>&1
    words=$(wc -w < "$d/page.txt" 2>/dev/null)
    echo "$name  $code  words=$words"
  else
    echo "$name  $code  FAILED"
  fi
done < "$1"
