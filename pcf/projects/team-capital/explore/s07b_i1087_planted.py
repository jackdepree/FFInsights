"""I1087's planted check, second version. The first planted a cluster whose members were mostly one group of positions, so position dummies
already carried the +1.0 (lift +0.03). Here the plant goes on a cluster that cuts across positions, and the expected lift is computed per row:
planted size x (1 - the share of that position's players inside the cluster), because the baseline already knows the position."""
import numpy as np, pandas as pd, common as C, fitlib as F, dealprep as D
src = open("s07_i1087.py", encoding="utf-8").read().split("res = {}")[0]
exec(src)
tr = v[v.Y < 2024]; f = prep(tr, None)
km = KMeans(10, n_init=5, random_state=0).fit(f(tr)); allab = km.predict(f(v))
ptr = pd.crosstab(tr.pos, km.predict(f(tr)), normalize="index")      # share of each position's training players in each cluster
score = {}
for c in range(10):
    mm = (allab == c) & (v.Y == 2024).values & (v.pos != "QB").values
    score[c] = np.mean([1 - ptr.loc[p, c] for p in v.pos[mm]]) if mm.sum() > 40 else 0
print("expected-lift score by cluster:", {k: round(x, 2) for k, x in score.items()})
big = max(score, key=score.get); mem = (allab == big).astype(float); m24 = (v.Y == 2024).values
exp = np.mean([1 - ptr.loc[p, big] for p in v.pos[(mem == 1) & m24]])
print("planting on cluster", big, "| members in 2024:", int(((mem == 1) & m24).sum()), "| expected lift per planted point (baseline knows position):", round(exp, 2))
for delta in [0.0, 1.0, 2.0]:
    x = v.copy(); x[D.T] = x[D.T] + delta * mem
    pa = walk_cl(x, D.T, named, use_cl=False); pb = walk_cl(x, D.T, named)
    te = m24 & (mem == 1); g = D.cgain(x, pa, pb, B=200, mask=pd.Series(m24, index=x.index))
    print(f"  planted +{delta}: 2024 gain {g[0]:+.2f}% (90% {g[1]:+.2f} to {g[2]:+.2f}); mean lift for members {np.nanmean((pb - pa)[te]):+.2f} (expected about {delta*exp:+.2f})")
    pbs = walk_cl(x, D.T, named, shuffle_seed=99); print(f"     labels shuffled: 2024 gain {D.cgain(x, pa, pbs, B=20, mask=pd.Series(m24, index=x.index))[0]:+.2f}%")
