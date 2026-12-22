import sys
sys.path.insert(0,'deep')
import lib, pieces, polars as pl
stage=sys.argv[1]; keep=sys.argv[2].split(',')
fr=pieces.frame(stage)
j_full=lib.evaluate(stage,fr,[],pieces.cols(keep),'s4 full '+','.join(keep))
print(stage,'stack vs shipped:',lib.fmt(lib.gain(j_full)),'| t',round(lib.gain(j_full,'targets')[0],2),'c',round(lib.gain(j_full,'carries')[0],2))
for n in keep:
    j=pieces.increment(stage,fr,keep,n,f's4 drop {n} from '+','.join(keep))
    g=lib.gain(j)
    print(f"  piece {n:9s} adds {lib.fmt(g)} | t {lib.gain(j,'targets')[0]:+.2f} c {lib.gain(j,'carries')[0]:+.2f}",flush=True)
