# 0163: numba added (2026-12-30)

**Decided by:** the CEO, "Yes, install it", asked about a free package to speed up the play lab.

- **What:** numba 0.68.1 and its one helper, llvmlite 0.50.0. It turns plain Python number loops into machine code. No existing package changed (numpy stays 2.5.4).
- **Check:** a stand-in for the lab's slowest part (15 bodies kept apart, 2,000 steps) ran 40 times faster with the same answer to 15 decimals. First use compiles for about 2 seconds. The real lab has not been converted, so its gain is not known.
- **Used for:** play lab stage 2 ([`CAUSAL_MAP.md`](../../projects/play-lab/CAUSAL_MAP.md)), after the running plays look right. The fast version must give the same plays as the slow one.
