#!/bin/sh
set -e
PY=C:/Users/jacka/Documents/GitHub/FFInsights/pcf/.venv/Scripts/python.exe
echo "start $(date +%T)"
p=""; for w in 0 1; do $PY -X utf8 freeze14.py run $w 2 </dev/null & p="$p $!"; done
for i in $p; do wait $i; done
echo "runs done $(date +%T)"
$PY -X utf8 freeze14.py freeze </dev/null
echo "end $(date +%T)"
