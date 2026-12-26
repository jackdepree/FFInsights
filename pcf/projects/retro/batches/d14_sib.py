"""D14: I1075 (a receiver's catches over expected minus his teammates'). `python d14_sib.py power` or `run`."""

# ruff: noqa: E501, I001

from __future__ import annotations

import sys

import numpy as np
import polars as pl

from d14_common import SEED, Out, c, gain_ci, ols, part, plays

GRID = np.array([0, 5, 10, 20, 40, 60, 90, 130, 200, 300, 500, 1000])
PRED = ("sib", "raw", "rate")


def targets() -> pl.DataFrame:
    p = plays(2007).filter((c("pass_attempt") == 1) & (c("sack") == 0) & c("receiver_player_id").is_not_null() & (c("two_point_attempt") == 0))
    cp = part("play", "xyac", 2007, ["game_id", "play_id", "pcf_cp"]).with_columns(c("play_id").cast(pl.Int64))
    ros = part("player_game", "roster", 2007, ["gsis_id", "season", "position"]).drop_nulls().unique(["gsis_id", "season"], keep="first", maintain_order=True)
    p = p.join(cp, on=["game_id", "play_id"], how="inner").drop_nulls("pcf_cp")
    p = p.join(ros, left_on=["receiver_player_id", "season"], right_on=["gsis_id", "season"], how="left")
    return p.filter(c("position") == "WR").select("season", "play_id", "game_id", rec="receiver_player_id", qb="passer_player_id", catch="complete_pass", cp="pcf_cp", yards=c("receiving_yards").fill_null(0)).sort("season", "game_id", "play_id")


def season_pairs(t: pl.DataFrame, shuffle: int | None = None) -> pl.DataFrame:
    """WR 40+ targets in s and s+1 whose main QB changed, with a teammate at 40+ from the same QB in s."""
    by_qb = t.group_by("season", "rec", "qb").agg(n=pl.len(), oe=(c("catch") - c("cp")).sum(), x=c("catch").sum())
    by_qb = by_qb.sort("season", "rec", "n", "qb", descending=[False, False, True, False])
    main = by_qb.group_by("season", "rec", maintain_order=True).first()
    tot = t.group_by("season", "rec").agg(n=pl.len(), cpoe=(c("catch") - c("cp")).mean(), rate=c("catch").mean(), ypt=c("yards").mean())
    base = main.select("season", "rec", "qb").join(tot, on=["season", "rec"]).filter(c("n") >= 40)
    mates = by_qb.filter(c("n") >= 40).select("season", "qb", mate="rec", mn="n", moe="oe")
    j = base.join(mates, on=["season", "qb"]).filter(c("mate") != c("rec"))
    m = j.group_by("season", "rec").agg(mate_cpoe=c("moe").sum() / c("mn").sum(), mate_n=c("mn").sum())
    x = base.join(m, on=["season", "rec"]).join(by_qb.select("season", "rec", "qb", qn="n", qoe="oe"), on=["season", "rec", "qb"])
    if shuffle is not None:  # teammates' average from a random other team that season
        rng = np.random.default_rng(shuffle)
        x = x.sort("season", "rec")
        vals = x["mate_cpoe"].to_numpy().copy()
        seas, qb = x["season"].to_numpy(), x["qb"].to_numpy()
        new = vals.copy()
        for i in range(len(x)):
            other = np.flatnonzero((seas == seas[i]) & (qb != qb[i]))
            new[i] = vals[rng.choice(other)]
        x = x.with_columns(mate_cpoe=pl.Series(new))
    nxt = tot.join(main.select("season", "rec", qb_next="qb"), on=["season", "rec"]).filter(c("n") >= 40).select("rec", season=c("season") - 1, y="cpoe", y_ypt="ypt", qb_next="qb_next")
    x = x.join(nxt, on=["season", "rec"]).filter(c("qb") != c("qb_next"))
    return x.with_columns(sib=c("qoe") / c("qn") - c("mate_cpoe"), raw=c("cpoe")).sort("season", "rec")


def walk(x: pl.DataFrame, first_test: int = 2016, last_test: int = 2024, y: str = "y") -> pl.DataFrame:
    """Each predictor shrunk n/(n+k) toward the training mean, k and the line fit on earlier pairs."""
    out = []
    for s in range(first_test - 1, last_test):
        tr, te = x.filter(c("season") < s), x.filter(c("season") == s)
        if te.height == 0 or tr.height < 30:
            continue
        cols = {"season": te["season"] + 1, "rec": te["rec"], "y": te[y]}
        for name in PRED:
            v, n = tr[name].to_numpy(), tr["qn" if name == "sib" else "n"].to_numpy()
            mu = v.mean()
            best = None
            for k in GRID:
                z = np.column_stack([np.ones(len(v)), (v - mu) * n / (n + k)])
                b = ols(z, tr[y].to_numpy())
                sse = float(((z @ b - tr[y].to_numpy()) ** 2).sum())
                if best is None or sse < best[0]:
                    best = (sse, k, b)
            _, k, b = best
            nt = te["qn" if name == "sib" else "n"].to_numpy()
            cols[name] = b[0] + b[1] * (te[name].to_numpy() - mu) * nt / (nt + k)
        out.append(pl.DataFrame(cols))
    return pl.concat(out)


def stat(w: pl.DataFrame) -> dict:
    lab = w["rec"].to_numpy()
    y = w["y"].to_numpy()
    se = {k: (w[k].to_numpy() - y) ** 2 for k in PRED}
    return {k: gain_ci(se["sib"], se[k], lab) for k in ("raw", "rate")}


def passes(s: dict) -> bool:
    return s["raw"][1] > 0 and s["rate"][1] > 0


def simulate(t: pl.DataFrame, seed: int, skill_sd: float = 0.03, qb_sd: float = 0.03) -> pl.DataFrame:
    rng = np.random.default_rng(seed)
    recs, qbs = t["rec"].unique().sort().to_list(), t.select("season", "qb").unique().sort("season", "qb")
    sk = t["rec"].replace_strict(dict(zip(recs, rng.normal(0, skill_sd, len(recs)), strict=True)), return_dtype=pl.Float64).to_numpy()
    qq = qbs.with_columns(e=pl.Series(rng.normal(0, qb_sd, qbs.height)))
    qe = t.select("season", "qb").join(qq, on=["season", "qb"], how="left", maintain_order="left")["e"].fill_null(0).to_numpy()
    prob = np.clip(t["cp"].to_numpy() + sk + qe, 0.01, 0.99)
    return t.with_columns(catch=pl.Series((rng.random(t.height) < prob).astype(float)))


def power(t: pl.DataFrame, R: Out) -> None:
    x = season_pairs(t)
    w = walk(x)
    R(f"I1075 power: {x.height} season pairs 2007-2024, {w.height} scored (target seasons 2016-2024)")
    for label, sk, qb in (("receiver skill 3 points, QB 3 points (the dream's plant)", 0.03, 0.03), ("receiver skill 3, QB 6", 0.03, 0.06)):
        hits, g = 0, []
        for i in range(40):
            s = stat(walk(season_pairs(simulate(t, i, sk, qb))))
            hits += passes(s)
            g.append([s["raw"][0], s["rate"][0]])
        g = np.array(g)
        R(f"  planted {label}: rule passes {hits/40:.0%}; sibling's gain over raw {g[:,0].mean():+.2%}, over catch rate {g[:,1].mean():+.2%}")


def run(t: pl.DataFrame, R: Out) -> None:
    x = season_pairs(t)
    w = walk(x)
    s = stat(w)
    R(f"I1075: {w.height} WR season pairs with a changed QB and a 40+ teammate, target seasons 2016-2024, {w['rec'].n_unique()} receivers")
    for k, name in (("raw", "raw catches over expected"), ("rate", "plain catch rate")):
        R(f"  sibling difference against {name}: {s[k][0]:+.2%} of squared error (90% {s[k][1]:+.2%} to {s[k][2]:+.2%})")
    R(f"  verdict by the rule: {'held' if passes(s) else 'failed'}")
    y = w["y"].to_numpy()
    for k in PRED:
        R(f"  r with next season, {k}: {np.corrcoef(w[k].to_numpy(), y)[0,1]:+.3f}")
    copies = [stat(walk(season_pairs(t, shuffle=i)))["raw"][0] for i in range(19)]
    R(f"  19 copies (teammates' average from a random other team): sibling over raw {min(copies):+.2%} to {max(copies):+.2%}; real beats {sum(s['raw'][0] > v for v in copies)}")
    for season in sorted(w["season"].unique()):
        sub = w.filter(c("season") == season)
        gain = 1 - ((sub["sib"] - sub["y"]) ** 2).sum() / ((sub["raw"] - sub["y"]) ** 2).sum()
        R.season("I1075", season, gain, sub.height, "sibling over raw")
    R("  by season, sibling over raw: " + ", ".join(f"{row['season']} {row['value']:+.1%} (n {row['n']})" for row in R.seasons))
    e = stat(walk(x, 2012, 2015))
    R(f"  earlier, targets 2012-2015: over raw {e['raw'][0]:+.2%} ({e['raw'][1]:+.2%} to {e['raw'][2]:+.2%}), over catch rate {e['rate'][0]:+.2%} ({e['rate'][1]:+.2%} to {e['rate'][2]:+.2%})")
    q = stat(walk(x, y="y_ypt"))
    R(f"  second outcome, next season's yards a target: over raw {q['raw'][0]:+.2%} ({q['raw'][1]:+.2%} to {q['raw'][2]:+.2%}), over catch rate {q['rate'][0]:+.2%} ({q['rate'][1]:+.2%} to {q['rate'][2]:+.2%})")
    X = np.column_stack([np.ones(x.height), x["raw"].to_numpy(), x["mate_cpoe"].to_numpy()])
    yy = x["y"].to_numpy()
    rng = np.random.default_rng(SEED)
    bs = np.array([ols(X[k], yy[k])[1:] for k in (rng.integers(0, len(yy), len(yy)) for _ in range(2000))])
    lo, hi = np.percentile(bs, [5, 95], axis=0)
    b = ols(X, yy)
    R(f"  reported: next season on his raw and his teammates' together (all {x.height} pairs, in sample): raw {b[1]:+.3f} ({lo[0]:+.3f} to {hi[0]:+.3f}), teammates {b[2]:+.3f} ({lo[1]:+.3f} to {hi[1]:+.3f})")


if __name__ == "__main__":
    mode = sys.argv[1]
    t = targets()
    R = Out(f"d14_sib_{mode}")
    (power if mode == "power" else run)(t, R)
    R.save()
