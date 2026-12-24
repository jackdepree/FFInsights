# Second run, from scratch, into its own folders; then compare with the committed outputs.
# bash reproduce.sh <python>   (run from this folder)
set -e
export PYTHONPATH=../../../src PYTHONIOENCODING=utf-8 OLDER_OUT=older-seasons-2
export PCF_DATA_DIR=${PCF_DATA_DIR:-C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data}
PY=$1
R=../../../data/older-seasons-2
mkdir -p $R/txt
$PY fill.py grids
$PY fill.py fit
jobs=(); for v in H N; do for s in 2013 2014 2015 2016 2017 2018; do jobs+=("fill.py season $s $v"); done; done
$PY pool.py "${jobs[@]}"
$PY step1.py > $R/txt/step1.txt
jobs=(); for v in H N; do for f in 0 1 2; do for s in 2013 2014 2015 2016 2017 2018; do jobs+=("hidden.py run $s $v $f"); done; done; done
$PY pool.py "${jobs[@]}"
$PY hidden.py score > $R/txt/step2.txt
$PY step3.py > $R/txt/step3.txt
jobs=(); for p in P4 P5; do for s in 2016 2017 2018; do jobs+=("plant.py run $p $s"); done; done
$PY pool.py "${jobs[@]}"
$PY plant.py score P4 P5 > $R/txt/plant.txt
$PY step4.py > $R/txt/step4.txt
for f in step1 step2 step3 plant step4; do
  if diff -q --strip-trailing-cr $f.txt $R/txt/$f.txt >/dev/null; then echo "SAME $f"; else echo "DIFF $f"; diff --strip-trailing-cr $f.txt $R/txt/$f.txt | head -20; fi
done
git status --short .
echo REPRODUCE DONE
