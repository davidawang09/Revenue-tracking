#!/usr/bin/env bash
# Health check of the granular data pulls: one plain ranged GET (first 1 KB) per source file that our fetch
# scripts already use. No browser headers, no personal details. Usage: bash catalog/check_access.sh catalog/access_urls.tsv catalog/out/access_check.tsv
set -u
in="$1"; out="$2"
printf 'id\thttp_code\tbytes\tchecked_utc\turl\n' > "$out"
while IFS=$'\t' read -r id url; do
  [ -z "$id" ] && continue
  res=$(curl -sS -L --max-time 40 -r 0-1023 -o /dev/null -w '%{http_code}\t%{size_download}' "$url" 2>/dev/null || true)
  [ -z "$res" ] && res=$'000\t0'
  printf '%s\t%s\t%s\t%s\n' "$id" "$res" "$(date -u +%Y-%m-%dT%H:%MZ)" "$url" >> "$out"
done < "$in"
cut -f1-3 "$out"
