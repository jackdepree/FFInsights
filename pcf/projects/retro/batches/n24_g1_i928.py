# ruff: noqa: E501
"""N24 g1, I928 (Haiku's dream): a rookie's jersey-number band beside the draft pick. Test: retro/dreams13/haiku.md as
written, with the changes in N24_g1_bets.md. Run from pcf/: PYTHONPATH=src PCF_DATA_DIR=<main>/pcf/data python <this>"""
from __future__ import annotations

import numpy as np
import polars as pl

import n24_g1_common as K  # noqa: F401  (seal)
from pcf.experts.draft_slot import data as D
from pcf.experts.draft_slot import model as M
from pcf.experts.draft_slot import run as RUN
from pcf.experts.draft_slot import walk as W

c = pl.col
out = K.Out("n24_g1_i928")
TEST, EARLIER = RUN.TEST, RUN.EARLIER
BANDS = ("b20", "b50", "b80")  # base band 1-19


def band(n):
    return pl.when(n < 20).then(0).when(n < 50).then(1).when(n < 80).then(2).otherwise(3)


frames = D.Frames()
view = frames.view()
pg = view.table("player_game", seasons=list(range(2013, 2025))).select("gsis_id", "season", "game_id", "jersey_number")
pg = pg.with_columns(num=c("jersey_number").cast(pl.Int64, strict=False)).drop_nulls("num").sort("game_id")
# his number in his first season on a game roster (the rookie season is the first row we have for him)
first = pg.group_by("gsis_id").agg(season=c("season").min()).join(pg, on=["gsis_id", "season"]).group_by("gsis_id").agg(num=c("num").first())
bands = first.with_columns(band=band(c("num")))
steps = [W.Step(frames, s, vacancy=False) for s in RUN.CLASSES]
rung = M.structured_rung
rows = []
for s in steps:
    past = W.inner_oos(s.train, rung).filter(c("k") == 1).with_columns(part=pl.lit("past"), step=pl.lit(s.cls))
    test = s.test.filter(c("k") == 1).with_columns(pred=pl.Series(rung(s.train, s.test).tolist()[: s.test.height] if False else rung(s.train, s.test)[(s.test["k"] == 1).to_numpy()], dtype=pl.Float64), part=pl.lit("test"), step=pl.lit(s.cls))
    for part in (past, test):
        rows.append(part.select("step", "part", "cls", "gsis_id", "group", "pick", "k", "season", "rel", "pred"))
A = pl.concat(rows).join(bands, on="gsis_id", how="left")
out("== N24 g1, I928: jersey-number band beside draft-slot's pick prior (year-1 relative usage, shipped rung 2-structured)")
tt = A.filter(c("part") == "test")
for cl in (TEST, EARLIER):
    x = tt.filter(c("cls").is_in(list(cl)))
    out(f"  classes {cl[0]}-{cl[-1]}: {x.height} year-1 rookies, {int(x['band'].is_not_null().sum())} with a number ({100 * x['band'].is_not_null().mean():.0f}%); "
        f"any usage {100 * (x.filter(c('band').is_not_null())['rel'] > 0).mean():.0f}% with number vs {100 * (x.filter(c('band').is_null())['rel'] > 0).mean():.0f}% without (that gap is the week-1 selection the test avoids)")
out("  band shares among rookies with a number: " + ", ".join(f"{b}: {100 * (tt['band'] == b).sum() / tt['band'].is_not_null().sum():.0f}%" for b in range(4)))


def design(df, with_band, with_pos, bnd=None):
    cols = [np.ones(df.height), df["pred"].to_numpy()]
    b = (df["band"] if bnd is None else bnd).to_numpy()
    if with_pos:
        g = df["group"].to_numpy()
        cols += [(g == x).astype(float) for x in D.GROUPS[1:]]
    if with_band:
        cols += [(b == k).astype(float) for k in (1, 2, 3)]
    return np.column_stack(cols)


def run(A, with_pos, bnd_col="band", target="rel", seasons=TEST):
    """Both models fit on each step's past rows (earlier classes, out of sample), scored on its test rows."""
    ea, eb, ids, cls = [], [], [], []
    coef = []
    for s in sorted(A["step"].unique().to_list()):
        P = A.filter((c("step") == s) & (c("part") == "past") & c(bnd_col).is_not_null())
        T = A.filter((c("step") == s) & (c("part") == "test") & c(bnd_col).is_not_null() & c(target).is_not_null())
        if P.height < 150 or T.height == 0 or s not in seasons:
            continue
        ya = P[target].to_numpy()
        # the base and the new fit on the same rows
        for nm, wb in (("b", False), ("n", True)):
            X = design(P.with_columns(band=c(bnd_col)), wb, with_pos)
            beta = np.linalg.lstsq(X, ya, rcond=None)[0]
            p = np.clip(design(T.with_columns(band=c(bnd_col)), wb, with_pos) @ beta, 0, M.CAP)
            e = (T[target].to_numpy() - p) ** 2
            if nm == "b":
                eb.append(e); ids.append(T["gsis_id"].to_numpy()); cls.append(T["cls"].to_numpy())
            else:
                ea.append(e); coef.append(beta[-3:])
    ea, eb, ids, cls = (np.concatenate(x) for x in (ea, eb, ids, cls))
    g = W.gain(eb, ea, ids, K.SEED)
    by = {int(k): float(1 - ea[cls == k].sum() / eb[cls == k].sum()) for k in np.unique(cls)}
    return g, by, np.mean(coef, axis=0), len(ids)


def fmt(g):
    return f"{100 * g[0]:+.2f}% (90% {100 * g[1]:+.2f} to {100 * g[2]:+.2f})"


out("\n== The test (base = a line on the pick prior; new adds the three band dummies; both fit on earlier classes' out-of-sample rows)")
res = {}
for pos in (False, True):
    g, by, co, n = run(A, pos)
    e, by_e, _, ne = run(A, pos, seasons=list(range(2017, 2021)))
    res[pos] = g
    out(f"  {'position held (group dummies in both)' if pos else 'beside the pick only'}: {fmt(g)} on {n} rookies; by class {', '.join(f'{k}: {100 * v:+.1f}' for k, v in sorted(by.items()))}; "
        f"earlier 2017-20: {fmt(e)}; band coefficients 20-49/50-79/80-99 in relative usage {np.round(co, 3).tolist()}")

out("\n-- 19 copies: bands shuffled among rookies of the same position and class")
bs = bands.join(A.select("gsis_id", "group", "cls").unique("gsis_id"), on="gsis_id")
cop = {False: [], True: []}
for k in range(K.COPIES):
    rng = np.random.default_rng(K.SEED + k)
    new = []
    for _, g in bs.group_by("group", "cls"):
        b = g["band"].to_numpy().copy(); rng.shuffle(b); new.append(g.with_columns(band_c=pl.Series(b)))
    Ak = A.drop("band").join(pl.concat(new).select("gsis_id", "band_c"), on="gsis_id", how="left")
    for pos in (False, True):
        cop[pos].append(run(Ak, pos, bnd_col="band_c")[0][0])
for pos in (False, True):
    out(f"  {'position held' if pos else 'pick only'}: copies' best {100 * max(cop[pos]):+.2f}%, mean {100 * np.mean(cop[pos]):+.2f}%")

out("\n== W37 planted check: +0.05 snap share planted for rookies whose shuffled band is 50-79 (bands with no link)")
bench = float(np.mean(list(next(iter(steps)).bench.values())))
rng = np.random.default_rng(K.SEED + 77)
new = []
for _, g in bs.group_by("group", "cls"):
    b = g["band"].to_numpy().copy(); rng.shuffle(b); new.append(g.with_columns(band_t=pl.Series(b)))
Ap = A.join(pl.concat(new).select("gsis_id", "band_t"), on="gsis_id", how="left")
for amount, tag in ((0.05, "planted"), (0.0, "nothing planted")):
    Q = Ap.with_columns(rel_p=c("rel") + (c("band_t") == 2).cast(pl.Float64) * amount / bench)
    g, by, co, n = run(Q.drop("band").rename({"band_t": "band"}), False, target="rel_p")
    out(f"  {tag} (+{amount} snap share = +{amount / bench:.3f} relative; mean bench {bench:.2f}): gain {fmt(g)}; the 50-79 coefficient {co[1]:.3f} relative = {co[1] * bench:+.3f} snap share")

out("\n== Verdict against the dream's pass rule (>= 3% beside the pick, 80% interval above zero, beats the best of 19 copies, holds with position held)")
for pos in (False, True):
    g = res[pos]
    out(f"  {'position held' if pos else 'pick only'}: {fmt(g)}; copies' best {100 * max(cop[pos]):+.2f}%")
ok = all(res[p][0] >= 0.03 and res[p][1] > 0 and res[p][0] > max(cop[p]) for p in (False, True))
out(f"  I928: {'PASS' if ok else 'does not pass'}")
out.save()
