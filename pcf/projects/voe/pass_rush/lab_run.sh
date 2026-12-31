#!/bin/sh
# from pcf/: sh projects/voe/pass_rush/lab_run.sh checks|league
set -e
PY=C:/Users/jacka/Documents/GitHub/FFInsights/pcf/.venv/Scripts/python.exe
export PYTHONPATH="projects/play-lab/pocket_shape;projects/play-lab/explore;src" OMP_NUM_THREADS=1 POLARS_MAX_THREADS=2
start=$(date +%s)
p=""; for w in 0 1 2 3; do $PY -X utf8 projects/voe/pass_rush/lab.py $1 $w 4 </dev/null & p="$p $!"; done
for i in $p; do wait $i; done
$PY -X utf8 projects/voe/pass_rush/lab.py report $1 > projects/voe/pass_rush/lab_$1.txt
echo "$1 done in $(( $(date +%s) - start )) s"
cat projects/voe/pass_rush/lab_$1.txt
