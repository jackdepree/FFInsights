# ruff: noqa: E501, I001, B905
"""D13 Haiku, I922: the new starter's own time to throw beside the flat shift (design and pass rule: D13_haiku_bets.md)."""

from __future__ import annotations

import numpy as np
import polars as pl

import n4_common as N
from d13h_common import B, COPIES, SEED, Out, c, f_ci, gain_ci, raw, rd, slope_ci

O = Out("d13_haiku_i922")
K = 150  # shrink to the league, in dropbacks


def qb_ttt() -> pl.DataFrame:
    """Per QB and game: the mean time to throw of his dropbacks up to the game before (shrunk), minus the league mean."""
    db = rd(B + "interim/line-play/dropbacks.parquet").select("game_id", "play_id", "season", "passer_player_id")
    t = rd(B + "interim/dline_play_build/ttt.parquet", "season") if False else pl.scan_parquet(B + "interim/dline_play_build/ttt.parquet").filter(c("game_id") < "2025").collect()
    x = db.join(t, on=["game_id", "play_id"]).drop_nulls("passer_player_id").filter(c("time_to_throw").is_between(0.5, 12))
    g = x.group_by("passer_player_id", "game_id").agg(s=c("time_to_throw").sum(), n=pl.len()).sort("passer_player_id", "game_id")
    g = g.with_columns(cs=c("s").cum_sum().over("passer_player_id") - c("s"), cn=c("n").cum_sum().over("passer_player_id") - c("n"))
    lg = x.group_by("game_id").agg(s=c("time_to_throw").sum(), n=pl.len()).sort("game_id").with_columns(ls=c("s").cum_sum() - c("s"), ln=c("n").cum_sum() - c("n"))
    lg = lg.with_columns(lm=pl.when(c("ln") > 2000).then(c("ls") / c("ln")))
    return g.join(lg.select("game_id", "lm"), on="game_id").with_columns(term=(c("cs") + K * c("lm")) / (c("cn") + K) - c("lm")).select(qb_id="passer_player_id", game_id="game_id", term="term", hist="cn")


def cpoe_team() -> pl.DataFrame:
    fs = raw("pbp", range(2016, 2025)).select("game_id", "posteam", "cpoe", "pass_attempt", "season")
    return fs.filter(c("pass_attempt") == 1, c("cpoe").is_not_null()).group_by("game_id", team="posteam").agg(cpoe=c("cpoe").mean(), ncp=pl.len())


def run_wf(d: pl.DataFrame, termcol: str, ycol: str = "y", first: int = 2018):
    """Walk-forward on flagged rows: baseline = flat shift (intercept), alternative = intercept + slope on the term."""
    ea, eb, keys, seas, bs, pooled = [], [], [], [], [], []
    for T in range(first, 2025):
        tr = d.filter(c("season") < T)
        te = d.filter(c("season") == T)
        if te.height == 0:
            continue
        m = (tr["mean"] - 0).to_numpy()
        r = (tr[ycol] - tr["mean"]).to_numpy()
        x = tr[termcol].to_numpy()
        X = np.column_stack([np.ones(len(x)), x])
        b = np.linalg.lstsq(X, r, rcond=None)[0]
        s0 = r.mean()
        yt = te[ycol].to_numpy()
        p0 = te["mean"].to_numpy() + s0
        p1 = te["mean"].to_numpy() + b[0] + b[1] * te[termcol].to_numpy()
        eb.append((yt - p0) ** 2)
        ea.append((yt - p1) ** 2)
        keys.append(N.wkey(te))
        seas.append(np.full(te.height, T))
        bs.append(b[1])
    ea, eb, keys, seas = map(np.concatenate, (ea, eb, keys, seas))
    by = {int(s): float(1 - ea[seas == s].sum() / eb[seas == s].sum()) for s in np.unique(seas)}
    return gain_ci(ea, eb, keys), by, np.array(bs)


def permute_terms(d: pl.DataFrame, seed: int) -> pl.DataFrame:
    rng = np.random.default_rng(seed)
    out = []
    for s in sorted(d["season"].unique().to_list()):
        q = d.filter(c("season") == s)
        out.append(q.with_columns(term_p=pl.Series(rng.permutation(q["term"].to_numpy()))))
    return pl.concat(out)


def main() -> None:
    gw = N.gateway()
    ev = N.events(gw.source)
    off = N.history("team-efficiency", "off_next3_ridge", gw).join(ev, on=["game_id", "team"], how="left", suffix="_e")
    tt = qb_ttt()
    d = off.filter(c("qb_change_1_4")).join(tt, on=["qb_id", "game_id"], how="left")
    cp = cpoe_team()
    d = d.join(cp, on=["game_id", "team"], how="left")
    n_all = d.height
    O(f"== I922: flagged rows (games 1-4 after an in-season QB change) 2016-2024: {n_all}; change events (new starter-seasons) {d.select('qb_id', 'season', 'team').unique().height}")
    O(f"   with the new starter's own time-to-throw history (150+ dropbacks seen: {d.filter(c('hist') >= 150).height}; any: {d.filter(c('hist') > 0).height}); the rest get term 0")
    d = d.with_columns(term=c("term").fill_null(0.0))
    sd = float(d.filter(c("hist") > 0)["term"].std())
    O(f"   term (own mean time to throw, shrunk, less league): mean {d['term'].mean():+.3f} s, sd {sd:.3f} s among those with history; flat shift mean miss {d['miss'].mean():+.4f} EPA a play")
    d = d.with_columns(zt=c("term") / sd)
    g, by, bs = run_wf(d, "zt")
    O(f"   test seasons 2018-2024: flagged rows scored {sum(d.filter(c('season') == s).height for s in by)}")
    O(f"   adding the term to the flat shift: gain in squared error {f_ci(g, 100, '%')}; slope per sd of term, by season of fit {', '.join(f'{b:+.4f}' for b in bs)}")
    O("   by season: " + ", ".join(f"{s} {100 * v:+.2f}" for s, v in by.items()))
    O.season("term", by)
    # pooled slope (descriptive): miss on the term, flagged rows, 2016-2024, weeks resampled
    xc = (d["zt"] - d["zt"].mean()).to_numpy()
    yc = (d["miss"] - d["miss"].mean()).to_numpy()
    sl = slope_ci(xc, yc, N.wkey(d))
    O(f"   pooled slope of the miss on the term (EPA a play per sd, all flagged rows): {f_ci(sl, 1, '', 4)}")
    # second outcome: team completion rate over expected
    dc = d.drop_nulls("cpoe")
    xc2 = (dc["zt"] - dc["zt"].mean()).to_numpy()
    yc2 = (dc["cpoe"] - dc["cpoe"].mean()).to_numpy()
    s2 = slope_ci(xc2, yc2, N.wkey(dc))
    O(f"   second outcome: the team's completion rate over expected on the term (points per sd): {f_ci(s2, 1, '', 3)}; {dc.height} rows")
    O(f"   sign agrees with the EPA slope: {np.sign(sl[0]) == np.sign(s2[0])}")
    # copies
    cps = []
    for k in range(COPIES):
        dp = permute_terms(d, SEED + k).with_columns(zt=c("term_p") / sd)
        cps.append(run_wf(dp, "zt")[0][0])
    O(f"   19 copies (terms swapped across change events within each season): gain best {100 * max(cps):+.2f}%, mean {100 * np.mean(cps):+.2f}%")
    # W37, planted on the outcome in a fake league (terms permuted, so the real link is erased)
    plant = -0.05
    dpl = permute_terms(d, SEED + 77).with_columns(zt=c("term_p") / sd)
    dpl_pl = dpl.with_columns(y=c("y") + plant * c("zt"))
    gp, _, bp = run_wf(dpl_pl, "zt")
    dpl_none = run_wf(dpl, "zt")
    X = np.column_stack([np.ones(dpl_pl.height), dpl_pl["zt"].to_numpy()])
    rr = (dpl_pl["y"] - dpl_pl["mean"]).to_numpy()
    bpool = np.linalg.lstsq(X, rr, rcond=None)[0][1]
    bnone = np.linalg.lstsq(np.column_stack([np.ones(dpl.height), dpl["zt"].to_numpy()]), (dpl["y"] - dpl["mean"]).to_numpy(), rcond=None)[0][1]
    O(f"   W37: planted {plant:+.3f} EPA a play per sd in a fake league: pooled slope {bpool:+.4f} ({100 * bpool / plant:.0f}% back), walk-forward gain {f_ci(gp, 100, '%')}; nothing planted: slope {bnone:+.4f}, gain {f_ci(dpl_none[0], 100, '%')}")
    ok = (bpool / plant >= 0.6) and (dpl_none[0][1] <= 0 <= dpl_none[0][2] or dpl_none[0][0] < 0.01) and gp[1] > 0
    O(f"        planted check passes (>= 60% back, gain seen with the plant, none without): {ok}")
    O("== pass rule: gain >= 5% with interval above zero:", bool(g[0] >= 0.05 and g[1] > 0), "| beats best copy:", bool(g[0] > max(cps)), "| second outcome sign agrees:", bool(np.sign(sl[0]) == np.sign(s2[0])), "| planted check:", ok)
    O.save()


if __name__ == "__main__":
    main()
