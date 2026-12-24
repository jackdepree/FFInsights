# ruff: noqa: E501
"""H318 and I1123: does a QB own part of the yards after the catch, past the first-down line and short of it?

Expected yards after the catch: fit on earlier seasons only (2006 on; scored 2009-2024), ten game-resampled
tree fits averaged. Leftover yards are split into a receiver effect (his whole career) and a QB-season effect,
both shrunk, fit together (receivers held). Accuracy is held by taking out the part that goes with the QB's
completion rate over expected (CPOE) on the same kind of throw. A QB's part = it repeats next season.
"""

import common as K
import numpy as np
import polars as pl
from common import c, say
from scipy import sparse
from scipy.sparse.linalg import spsolve
from sklearn.ensemble import HistGradientBoostingRegressor

SEASONS = range(2009, K.LAST + 1)
FEATS = ["air_yards", "past", "ydstogo", "down", "yardline_100", "left", "right", "shotgun", "score_differential"]
LAM_R, LAM_Q = 30.0, 60.0  # pseudo-completions of shrinkage
MIN = 40


def expected():
    d = K.pbp(range(2006, K.LAST + 1)).filter(c("play_type") == "pass", c("two_point_attempt").fill_null(0) == 0,
                                              c("air_yards").is_not_null(), c("down").is_not_null(), c("passer_player_id").is_not_null())
    d = d.with_columns((c("air_yards") >= c("ydstogo")).cast(pl.Int8).alias("past"), (c("pass_location") == "left").fill_null(False).cast(pl.Int8).alias("left"),
                       (c("pass_location") == "right").fill_null(False).cast(pl.Int8).alias("right"))
    comp = d.filter(c("complete_pass") == 1, c("yards_after_catch").is_not_null(), c("receiver_player_id").is_not_null())
    rng = np.random.default_rng(1)
    out = []
    for s in SEASONS:
        tr, te = comp.filter(c("season") < s), comp.filter(c("season") == s)
        x, y = tr.select(FEATS).to_numpy().astype(float), tr["yards_after_catch"].to_numpy().astype(float)
        g = K.codes(tr["game_id"])
        rows = np.split(np.argsort(g, kind="stable"), np.flatnonzero(np.diff(np.sort(g))) + 1)
        xt = te.select(FEATS).to_numpy().astype(float)
        p = 0
        for _ in range(10):
            take = np.concatenate([rows[i] for i in rng.integers(0, len(rows), len(rows))])
            p = p + HistGradientBoostingRegressor(max_iter=120, learning_rate=0.06, max_leaf_nodes=31, min_samples_leaf=200).fit(x[take], y[take]).predict(xt) / 10
        out.append(te.with_columns(pl.Series("res", te["yards_after_catch"].to_numpy() - p)))
    acc = d.filter(c("cpoe").is_not_null()).group_by("season", c("passer_player_id").alias("qb"), "past").agg((c("cpoe").mean() / 100).alias("cpoe"))
    return pl.concat(out), acc


def effects(res, rec, qbs, nrec, nqbs):
    """Receiver and QB-season effects, fit together with shrinkage."""
    n = len(res)
    rows = np.arange(n)
    x = sparse.csr_matrix((np.ones(2 * n), (np.r_[rows, rows], np.r_[rec, nrec + qbs])), shape=(n, nrec + nqbs))
    a = (x.T @ x + sparse.diags(np.r_[np.full(nrec, LAM_R), np.full(nqbs, LAM_Q)])).tocsc()
    return spsolve(a, x.T @ (res - res.mean()))[nrec:]


class Group:
    def __init__(self, comp, acc, past):
        d = comp.filter(c("past") == past)
        self.d = d
        self.res = d["res"].to_numpy()
        self.rec = K.codes(d["receiver_player_id"])
        key = [f"{a}|{b}|{t}" for a, b, t in zip(d["season"], d["passer_player_id"], d["posteam"], strict=True)]
        season_qb = np.asarray([f"{a}|{b}" for a, b in zip(d["season"], d["passer_player_id"], strict=True)])
        self.keys, self.qbs = np.unique(season_qb, return_inverse=True)
        team = pl.DataFrame({"k": season_qb, "t": [k.split("|")[2] for k in key]}).group_by("k").agg(c("t").mode().first())
        self.info = pl.DataFrame({"k": self.keys, "i": np.arange(len(self.keys))}).join(team, on="k").sort("i").with_columns(
            c("k").str.split("|").list.get(0).cast(pl.Int32).alias("season"), c("k").str.split("|").list.get(1).alias("qb"),
            pl.Series("n", np.bincount(self.qbs)))
        self.info = self.info.join(acc.filter(c("past") == past).drop("past").with_columns(c("season").cast(pl.Int32)), on=["season", "qb"], how="left").sort("i")

    def table(self, res=None, qbs=None, minimum=MIN):
        res = self.res if res is None else res
        qbs = self.qbs if qbs is None else qbs
        e = effects(res, self.rec, qbs, self.rec.max() + 1, len(self.keys))
        t = self.info.with_columns(pl.Series("e", e)).filter(c("n") >= minimum, c("cpoe").is_not_null())
        # hold accuracy: within season, take out the part of the effect that goes with CPOE
        t = t.with_columns((c("e") - c("e").mean().over("season")).alias("e"), (c("cpoe") - c("cpoe").mean().over("season")).alias("cp"))
        b = float((t["e"] * t["cp"]).sum() / (t["cp"] ** 2).sum())
        return t.with_columns((c("e") - b * c("cp")).alias("v"))


def pairs(t):
    return t.join(t.with_columns((c("season") - 1).alias("season")), on=["season", "qb"], suffix="_n")


def rep(p, idx=None):
    a, b = p["v"].to_numpy(), p["v_n"].to_numpy()
    return K.corr(a, b) if idx is None else K.corr(a[idx], b[idx])


def main():
    comp, acc = expected()
    say(f"Completions scored 2009-2024: {comp.height}; past the sticks (air yards >= yards to go): {int(comp['past'].sum())}.")
    g = {1: Group(comp, acc, 1), 0: Group(comp, acc, 0)}
    rng = np.random.default_rng(2)
    out = {}
    for past, name in ((1, "past the sticks"), (0, "short of them")):
        t = g[past].table()
        p = pairs(t)
        out[past] = p
        say(f"\n{name}: {t.height} QB-seasons with {MIN}+ completions, {p.height} consecutive-season pairs.")
        for label, q in (("all", p), ("same team", p.filter(c("t") == c("t_n"))), ("new team", p.filter(c("t") != c("t_n")))):
            if q.height < 10:
                say(f"  {label}: {q.height} pairs, too few")
                continue
            lo, hi = K.boot_stat(lambda i, q=q: rep(q, i), q["qb"])
            true_sd = np.sqrt(max(float(np.cov(q["v"], q["v_n"])[0, 1]), 0))
            say(f"  {label}: repeat {rep(q):+.3f} [{lo:+.3f}, {hi:+.3f}] on {q.height} pairs; lasting spread between QBs {true_sd:.2f} yards a completion")
        null = []
        for _ in range(19):
            s = g[past].qbs.copy()
            for season in SEASONS:
                i = np.flatnonzero(g[past].d["season"].to_numpy() == season)
                s[i] = s[rng.permutation(i)]
            null.append(rep(pairs(g[past].table(qbs=s))))
        say(f"  19 copies (QB names shuffled within season): {min(null):+.3f} to {max(null):+.3f}")
        names = np.unique(g[past].d["passer_player_id"].to_numpy().astype(str), return_inverse=True)[1]
        for size in (0.0, 0.2, 0.4):
            add = size * rng.standard_normal(names.max() + 1)[names]
            say(f"    planted: QB trait with spread {size:.1f} yards added -> repeat {rep(pairs(g[past].table(res=g[past].res + add))):+.2f}")

    j = out[1].join(out[0], on=["season", "qb"], suffix="_s")
    say(f"\nPast minus short, same {j.height} QB pairs:")

    def diff(i, a="v", b="v_n"):
        return K.corr(j[a].to_numpy()[i], j[b].to_numpy()[i]) - K.corr(j[a + "_s"].to_numpy()[i], j[b + "_s"].to_numpy()[i])

    every = np.arange(j.height)
    lo, hi = K.boot_stat(diff, j["qb"])
    say(f"  difference in repeat {diff(every):+.2f} [{lo:+.2f}, {hi:+.2f}]")
    # equal sample: cut each QB-season's short completions down to his past-the-sticks count
    n_past = dict(zip(g[1].keys, np.bincount(g[1].qbs), strict=True))
    eq, matched = [], []
    for _ in range(10):
        keep = np.zeros(len(g[0].res), bool)
        for k, code in zip(g[0].keys, range(len(g[0].keys)), strict=True):
            i = np.flatnonzero(g[0].qbs == code)
            keep[rng.choice(i, min(len(i), n_past.get(k, 0)), replace=False)] = True
        sub = Group(g[0].d.filter(pl.Series(keep)).drop("res").with_columns(pl.Series("res", g[0].res[keep])), acc, 0)
        ps = pairs(sub.table())
        eq.append(rep(ps))
        matched.append(out[1].join(ps, on=["season", "qb"], suffix="_s"))
    say(f"  short throws cut to the same count as past-the-sticks ones: repeat {np.nanmean(eq):+.2f} (ten draws {min(eq):+.2f} to {max(eq):+.2f}); past-the-sticks {rep(out[1]):+.2f}")

    def gap(t, i):
        return K.corr(t["v"].to_numpy()[i], t["v_n"].to_numpy()[i]) - K.corr(t["v_s"].to_numpy()[i], t["v_n_s"].to_numpy()[i])

    ci = np.array([K.boot_stat(lambda i, t=t: gap(t, i), t["qb"], 300) for t in matched]).mean(axis=0)
    say(f"  matched counts, past minus short: {np.mean([gap(t, np.arange(t.height)) for t in matched]):+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}] (ends averaged over the ten draws)")

    say("\nThe CEO's named QBs (read after the measure was fixed; yards after the catch a completion past the sticks, over expected, receivers and accuracy held):")
    names = comp.group_by(c("passer_player_id").alias("qb")).agg(c("passer_player_name").first())
    t = g[1].table(minimum=1).join(names, on="qb", how="left")
    ranked = t.filter(c("n") >= MIN).with_columns(c("v").rank(descending=True).over("season").alias("rank"), pl.len().over("season").alias("of"))
    for who, side in (("B.Purdy", "best"), ("M.Stafford", "best"), ("J.Burrow", "best"), ("J.Goff", "best"),
                      ("J.McCarthy", "worst"), ("M.Penix", "worst"), ("A.Richardson", "worst")):
        r = ranked.filter(c("passer_player_name").str.starts_with(who)).sort("season")
        if not r.height:
            r2 = t.filter(c("passer_player_name").str.starts_with(who))
            say(f"  {who} ({side}): no season with {MIN}+ such completions through 2024 (completions: {int(r2['n'].sum())})")
            continue
        w = float((r["v"] * r["n"]).sum() / r["n"].sum())
        say(f"  {who} ({side}): weighted {w:+.2f} yards; " + ", ".join(f"{x['season']} {x['v']:+.2f} ({int(x['rank'])} of {x['of']}, {x['n']} catches)" for x in r.iter_rows(named=True)))


if __name__ == "__main__":
    main()
