"""I1087 (exploratory): clusters that never see the pay. At each test year, k-means is fit on earlier deals' features only
(role coordinates, last value, plays; pay never enters), then ALL rows are labelled with that one fit, so a label means the same thing in training and test."""
import numpy as np, pandas as pd, common as C, fitlib as F, dealprep as D
from sklearn.cluster import KMeans
v, pcols, rcols, rc, base, strong = D.load()
v["off"] = v.pos.isin(["QB", "RB", "WR", "TE", "LT", "LG", "C", "RG", "RT"]).astype(float)
feat = rc + ["z_1", "lplays_1", "role_missing", "off"]
named = base + rcols + ["role_missing"]

def prep(tr, te):
    med = tr[feat].median(); mu = tr[feat].fillna(med).mean(); sd = tr[feat].fillna(med).std().replace(0, 1)
    return lambda x: ((x[feat].fillna(med) - mu) / sd).values

def walk_cl(df, target, cols, K=10, seed=0, kind="ridge", use_cl=True, shuffle_seed=None, ret_labels=False):
    pred = pd.Series(np.nan, index=df.index); lifts = {}
    for Y in D.TEST:
        tr = df[df.Y < Y]; te = df[df.Y == Y]
        f = prep(tr, te); km = KMeans(K, n_init=5, random_state=seed).fit(f(tr))
        ltr, lte = km.predict(f(tr)), km.predict(f(te))
        if shuffle_seed is not None:      # shuffle labels among players of the same position and year, train and test alike
            r = np.random.default_rng(shuffle_seed + Y)
            def shf(lab, x):
                lab = pd.Series(lab, index=x.index)
                for _, idx in x.groupby(["pos", "Y"]).groups.items(): lab[idx] = r.permutation(lab[idx].values)
                return lab.values
            ltr, lte = shf(ltr, tr), shf(lte, te)
        def oh(lab): return pd.DataFrame(np.eye(K)[lab], index=None, columns=[f"cl_{i}" for i in range(K)])
        Xtr = tr[cols].reset_index(drop=True); Xte = te[cols].reset_index(drop=True)
        if use_cl: Xtr = pd.concat([Xtr, oh(ltr)], axis=1); Xte = pd.concat([Xte, oh(lte)], axis=1)
        m = F.make_ridge() if kind == "ridge" else F.make_gbm(seed)
        if kind == "gbm": med = Xtr.median(); m.fit(Xtr.fillna(med), tr[target].values); pred[te.index] = m.predict(Xte.fillna(med))
        else: m.fit(Xtr, tr[target].values); pred[te.index] = m.predict(Xte)
        lifts[Y] = lte
    return (pred, lifts) if ret_labels else pred

res = {}
for kind in ["ridge", "gbm"]:
    pa = walk_cl(v, D.T, named, kind=kind, use_cl=False); pb = walk_cl(v, D.T, named, kind=kind)
    g = D.cgain(v, pa, pb); res[kind] = g; print(f"[{kind}] clusters beside position, age, value, plays and the named roles: {D.fg(g)}")
    ex = strong + rcols + ["role_missing"]
    pa2 = walk_cl(v, D.T, ex, kind=kind, use_cl=False); pb2 = walk_cl(v, D.T, ex, kind=kind)
    print(f"[{kind}] same, beside the stronger base (draft slot, prior pay): {D.fg(D.cgain(v, pa2, pb2))}")
sh = []
for sd in range(19):
    pa = walk_cl(v, D.T, named, use_cl=False); pb = walk_cl(v, D.T, named, shuffle_seed=1000 * (sd + 1)); sh.append(D.cgain(v, pa, pb, B=20)[0])
print(f"\nridge: real {res['ridge'][0]:+.2f}%; 19 shuffled-cluster copies mean {np.mean(sh):+.2f}, max {max(sh):+.2f}; real beats {sum(res['ridge'][0] > s for s in sh)} of 19")
sh = []
for sd in range(5):
    pa = walk_cl(v, D.T, named, kind="gbm", use_cl=False); pb = walk_cl(v, D.T, named, kind="gbm", shuffle_seed=7000 * (sd + 1)); sh.append(D.cgain(v, pa, pb, B=20)[0])
print(f"trees: real {res['gbm'][0]:+.2f}%; 5 shuffled copies mean {np.mean(sh):+.2f}, max {max(sh):+.2f}; real beats {sum(res['gbm'][0] > s for s in sh)} of 5")
for K2, sd in [(6, 1), (14, 2)]:
    pa = walk_cl(v, D.T, named, K=K2, seed=sd, use_cl=False); pb = walk_cl(v, D.T, named, K=K2, seed=sd)
    print(f"K={K2}: {D.fg(D.cgain(v, pa, pb))}")
# cluster profile in the last step (fit on deals through 2023)
tr = v[v.Y < 2024]; f = prep(tr, None); km = KMeans(10, n_init=5, random_state=0).fit(f(tr)); lab = km.predict(f(tr))
x = tr.assign(cl=lab); print("\nclusters (fit on deals through 2023): size, top positions, mean pay, mean role coordinates")
for c in range(10):
    y = x[x.cl == c]; print(c, len(y), y.pos.value_counts().head(3).to_dict(), "pay %.2f" % y[D.T].mean(), "z_1 %.2f" % y.z_1.mean())
# beside the raw coordinates: does grouping add anything beyond feeding the six usage coordinates themselves?
print("\n--- beside the raw role coordinates (same information, no clustering) ---")
for kind in ["ridge", "gbm"]:
    pa = walk_cl(v, D.T, named + rc, kind=kind, use_cl=False); pb = walk_cl(v, D.T, named + rc, kind=kind)
    print(f"[{kind}] clusters beside the named roles AND the six raw coordinates: {D.fg(D.cgain(v, pa, pb))}")
# planted check on the 2024 step: +1.0 cap point to members of the cluster (fit through 2023) whose members are most mixed across positions
print("\n--- planted check (scored on the 2024 step, the one whose labels match the planted cluster) ---")
km_f = KMeans(10, n_init=5, random_state=0).fit(f(tr)); allab = km_f.predict(f(v))
mix = {c: v[(allab == c) & (v.Y == 2024)].pos.value_counts(normalize=True).iloc[0] for c in range(10)}
big = min(mix, key=mix.get); print("  cluster", big, "top-position share of its members %.2f" % mix[big])
mem = (allab == big).astype(float)
m24 = (v.Y == 2024)
for delta in [0.0, 1.0]:
    x = v.copy(); x[D.T] = x[D.T] + delta * mem
    pa = walk_cl(x, D.T, named, use_cl=False); pb = walk_cl(x, D.T, named)
    te = m24 & (mem == 1)
    print(f"  planted +{delta}: 2024 gain {D.cgain(x, pa, pb, B=200, mask=m24)[0]:+.2f}% (90% {D.cgain(x, pa, pb, B=200, mask=m24)[1]:+.2f} to {D.cgain(x, pa, pb, B=200, mask=m24)[2]:+.2f}); mean lift for members {np.nanmean((pb - pa)[te]):+.2f} (planted {delta}), n members {int(te.sum())}")
    pbs = walk_cl(x, D.T, named, shuffle_seed=99); print(f"     labels shuffled: 2024 gain {D.cgain(x, pa, pbs, B=20, mask=m24)[0]:+.2f}%")
