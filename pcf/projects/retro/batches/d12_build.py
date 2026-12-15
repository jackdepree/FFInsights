"""D12: build and cache the shared frames (plays, calls with the walk-forward situation fits). Run first."""
from pcf.core.seal import seal

seal()
import time

from d12_common import call_frames, plays_ext

t = time.time()
p = plays_ext()
print("plays", p.shape, f"{time.time() - t:.0f}s", flush=True)
f = call_frames()
for k, v in f.items():
    print(k, v.shape, sorted(v["season"].unique().to_list())[:2], flush=True)
print(f"{time.time() - t:.0f}s")
