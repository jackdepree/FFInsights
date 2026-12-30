#!/bin/sh
# the whole search, four processes; run from this folder
set -e
PY=C:/Users/jacka/Documents/GitHub/FFInsights/pcf/.venv/Scripts/python.exe
four() { p=""; for w in 0 1 2 3; do $PY -X utf8 search12.py $1 $w 4 </dev/null & p="$p $!"; done; for i in $p; do wait $i; done; echo "$1 done $(date +%T)"; }
echo "start $(date +%T)"
four screen
$PY -X utf8 search12.py fake </dev/null
four plantfine
$PY -X utf8 search12.py plant </dev/null
four fine
$PY -X utf8 search12.py report </dev/null
$PY -X utf8 search12.py blocker </dev/null
echo "end $(date +%T)"
