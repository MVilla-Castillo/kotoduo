#!/usr/bin/env bash
set -euo pipefail

salida="${1:-recursos.csv}"
total=$(free -m | awk '/Mem:/ {print $2}')
echo "hora,cpu_pct,ram_usada_mib,ram_total_mib" > "$salida"
vmstat -n -t -S M 2 | awk -v total="$total" 'NR > 3 { print $NF "," 100 - $15 "," total - $4 - $5 - $6 "," total; fflush() }' >> "$salida"
