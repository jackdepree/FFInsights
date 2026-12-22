"""One piece's increment beside the kept others, on both pairs of seasons and pooled (weeks resampled across all four seasons)."""
import sys
sys.path.insert(0,'deep')
import lib, pieces, polars as pl, numpy as np
keep=sys.argv[1].split(','); piece=sys.argv[2]
js=[]
for stage in ('haiku','sonnet'):
    fr=pieces.frame(stage)
    j=pieces.increment(stage,fr,keep,piece,f's4 pooled {piece} beside '+','.join(keep))
    js.append(j)
    print(f"{stage:7s} {piece} adds {lib.fmt(lib.gain(j))} two-way {lib.fmt(lib.gain_two_way(j))}")
jj=pl.concat(js)
print(f"pooled 2019-2022 {piece} adds {lib.fmt(lib.gain(jj))} two-way {lib.fmt(lib.gain_two_way(jj))} leave-10-out {lib.fmt(lib.leave_top_out(jj,10)[0])}")
