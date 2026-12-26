"""D14: I903 (the bump after a mid-season coach change against matched controls) and I1077 (the
opening-drives edge as the head coach's). `python d14_coach.py power` or `run`."""

# ruff: noqa: E501, I001, B023

from __future__ import annotations

import sys

import numpy as np
import polars as pl

from d14_common import LAST, SEED, Out, c, mean_ci, ols, part, plays, r, team_games

# ------------------------------------------------------------------ I903


def net_games() -> pl.DataFrame:
    tg = team_games(1999)
    eff = part("team_game", "efficiency", 2002, ["game_id", "team", "eff_epa", "eff_plays"])
    p = plays(1999)
    p = p.filter(c("play_type").is_in(["run", "pass"]) & c("epa").is_not_null() & (c("two_point_attempt") == 0))
    e = p.group_by("game_id", team="posteam").agg(off=c("epa").mean())
    del eff
    x = tg.join(e, on=["game_id", "team"], how="left").join(e.rename({"team": "opponent", "off": "dfn"}), on=["game_id", "opponent"], how="left")
    return x.with_columns(net=c("off") - c("dfn"), cover=c("margin") + c("spread")).drop_nulls(["net", "coach", "margin"]).sort("team", "season", "week")


def cases(x: pl.DataFrame):
    """Fired team-seasons (first in-season change, the old coach never back) and the control pool:
    every unchanged team-season at every game number."""
    fired, pool = [], []
    for (team, season), g in x.group_by(["team", "season"], maintain_order=True):
        coach, net, mar, cov = g["coach"].to_list(), g["net"].to_numpy(), g["margin"].to_numpy(), g["cover"].to_numpy().astype(float)
        changes = [i for i in range(1, len(coach)) if coach[i] != coach[i - 1]]

        def row(k):
            after = cov[k:]
            return {"team": team, "season": season, "k": k, "last4": net[k - 4:k].mean(), "win": np.mean((mar[:k] > 0) + 0.5 * (mar[:k] == 0)),
                    "before": net[:k].mean(), "gain": net[k:].mean() - net[:k].mean(), "cover": np.nanmean(after), "n_after": len(net) - k}

        if not changes:
            pool += [row(k) for k in range(4, len(net))]
        elif coach[0] not in coach[changes[0]:] and changes[0] >= 4:
            fired.append(row(changes[0]))
    return pl.DataFrame(fired), pl.DataFrame(pool)


class Pool:
    def __init__(self, pool: pl.DataFrame):
        self.k = pool["k"].to_numpy()
        self.z = np.column_stack([pool["last4"].to_numpy(), pool["win"].to_numpy()])
        self.sd = self.z.std(0)
        self.gain, self.cover, self.before = pool["gain"].to_numpy(), pool["cover"].to_numpy(), pool["before"].to_numpy()
        self.key = (pool["team"] + "_" + pool["season"].cast(pl.String)).to_numpy()
        self.at = {k: np.flatnonzero(self.k == k) for k in np.unique(self.k)}

    def nearest(self, k: int, last4: float, win: float, own: str, n: int) -> np.ndarray:
        at = self.at[k]
        at = at[self.key[at] != own]
        d = (((self.z[at] - (last4, win)) / self.sd) ** 2).sum(1)
        return at[np.argsort(d, kind="stable")[:n]]


def matched(fired: pl.DataFrame, P: Pool, random_seed: int | None = None):
    rng = np.random.default_rng(random_seed) if random_seed is not None else None
    ctl, cov, bef = [], [], []
    for row in fired.iter_rows(named=True):
        own = f"{row['team']}_{row['season']}"
        idx = rng.choice(P.at[row["k"]], 5, replace=False) if rng is not None else P.nearest(row["k"], row["last4"], row["win"], own, 5)
        ctl.append(P.gain[idx].mean())
        cov.append(P.cover[idx].mean())
        bef.append(P.before[idx].mean())
    return np.array(ctl), np.array(cov), np.array(bef)


def i903_stat(gain: np.ndarray, ctl: np.ndarray, lab: np.ndarray):
    d = mean_ci(gain - ctl, lab)
    k = mean_ci(ctl, lab)
    held = abs(d[0]) <= 0.02 and k[1] > 0
    failed = d[0] > 0.02 and d[1] > 0
    return d, k, "held" if held else "failed" if failed else "unclear"


def i903_power(fired: pl.DataFrame, pool: pl.DataFrame, R: Out) -> None:
    P = Pool(pool)
    R(f"I903 power: {fired.height} mid-season changes; pseudo-firings drawn from unchanged teams with the same kind of stretch (true difference 0)")
    near = [P.nearest(f["k"], f["last4"], f["win"], f"{f['team']}_{f['season']}", 30)[5:] for f in fired.iter_rows(named=True)]
    for delta in (0.0, 0.01, 0.04):
        tally = {"held": 0, "unclear": 0, "failed": 0}
        found = []
        for i in range(200):
            rng = np.random.default_rng(i)
            pick = np.array([rng.choice(n) for n in near])
            fake = pl.DataFrame({"team": [s.split("_")[0] for s in P.key[pick]], "season": [int(s.split("_")[1]) for s in P.key[pick]], "k": P.k[pick], "last4": P.z[pick, 0], "win": P.z[pick, 1]})
            ctl = matched(fake, P)[0]
            g = P.gain[pick] + delta
            diff = g - ctl
            se = diff.std(ddof=1) / np.sqrt(len(diff))
            est = diff.mean()
            held = abs(est) <= 0.02 and ctl.mean() - 1.645 * ctl.std() / np.sqrt(len(ctl)) > 0
            tally["held" if held else "failed" if est > 0.02 and est - 1.645 * se > 0 else "unclear"] += 1
            found.append(est)
        R(f"  true bump {delta:+.2f}: recovered {np.mean(found):+.4f} (sd {np.std(found):.4f}); held {tally['held']/200:.0%}, unclear {tally['unclear']/200:.0%}, failed {tally['failed']/200:.0%}")


def i903_run(fired: pl.DataFrame, pool: pl.DataFrame, R: Out) -> None:
    P = Pool(pool)
    ctl, cov, bef = matched(fired, P)
    gain, lab = fired["gain"].to_numpy(), np.arange(fired.height)
    d, k, verdict = i903_stat(gain, ctl, lab)
    R(f"I903: {fired.height} mid-season head coach changes 1999-2024 (regular season, 4+ games before), 5 matched controls each")
    R(f"  matching: before (season to date) fired {fired['before'].mean():+.3f} vs controls {bef.mean():+.3f} EPA a play; last 4 {fired['last4'].mean():+.3f}; win rate {fired['win'].mean():.3f}; games after {fired['n_after'].mean():.1f}")
    g = mean_ci(gain, lab)
    R(f"  fired after minus before: {g[0]:+.4f} (90% {g[1]:+.4f} to {g[2]:+.4f})")
    R(f"  controls after minus before: {k[0]:+.4f} (90% {k[1]:+.4f} to {k[2]:+.4f})")
    R(f"  fired minus controls: {d[0]:+.4f} (90% {d[1]:+.4f} to {d[2]:+.4f}); verdict by the rule: {verdict}")
    n = fired["n_after"].to_numpy()
    for kk in (4, 8):
        wt = n / (n + kk)
        R(f"  sensitivity, changes weighted n/(n+{kk}) by games after: difference {float(np.average(gain - ctl, weights=wt)):+.4f}")
    fc = fired["cover"].to_numpy()
    s = mean_ci(fc, lab)
    s2 = mean_ci(fc - cov, lab)
    R(f"  cover margin after the change, points a game: fired {s[0]:+.2f} (90% {s[1]:+.2f} to {s[2]:+.2f}); minus controls {s2[0]:+.2f} ({s2[1]:+.2f} to {s2[2]:+.2f}); line is nflverse spread_line (near closing)")
    null = [(gain - matched(fired, P, i)[0]).mean() for i in range(19)]
    nc = [matched(fired, P, i)[0].mean() for i in range(19)]
    R(f"  19 copies with random unchanged teams as controls: their after-minus-before {min(nc):+.4f} to {max(nc):+.4f}; fired minus them {min(null):+.4f} to {max(null):+.4f}")
    R(f"  planted +0.04 on the fired teams' games after: found {(gain + 0.04 - ctl).mean() - d[0]:+.4f} beyond the unplanted")
    seas = fired["season"].to_numpy()
    for lo, hi in ((1999, 2007), (2008, 2015), (2016, 2024)):
        m = (seas >= lo) & (seas <= hi)
        R(f"  {lo}-{hi}: {int(m.sum())} changes, fired {gain[m].mean():+.4f}, controls {ctl[m].mean():+.4f}, difference {(gain - ctl)[m].mean():+.4f}; cover {fc[m].mean():+.2f}")
        R.season("I903", lo, (gain - ctl)[m].mean(), int(m.sum()), "fired minus controls EPA/play, block starting")


# ------------------------------------------------------------------ I1077


def opening_plays() -> pl.DataFrame:
    """Offensive runs and passes with EPA over an expectation by down, distance and field position,
    fit on earlier seasons only; `open` marks the offense's first two drives of the game."""
    p = plays(1999).filter(c("play_type").is_in(["run", "pass"]) & c("epa").is_not_null() & (c("two_point_attempt") == 0) & c("drive").is_not_null() & c("down").is_not_null())
    p = p.with_columns(dist=c("ydstogo").clip(1, 15).cast(pl.Int32), field=(c("yardline_100") // 10).cast(pl.Int32), dn=c("down").cast(pl.Int32))
    out = []
    for s in range(2000, LAST + 1):
        fit = p.filter(c("season") < s).group_by("dn", "dist", "field").agg(exp=c("epa").mean())
        out.append(p.filter(c("season") == s).join(fit, on=["dn", "dist", "field"], how="left"))
    p = pl.concat(out).with_columns(c("exp").fill_null(0.0))
    drives = p.select("game_id", "posteam", "drive").unique().sort("game_id", "posteam", "drive")
    drives = drives.with_columns(no=pl.int_range(pl.len()).over("game_id", "posteam"))
    p = p.join(drives, on=["game_id", "posteam", "drive"], how="left")
    return p.select("game_id", "season", team="posteam", drive="drive", no="no", resid=c("epa") - c("exp"), epa="epa").sort("game_id", "team", "drive")


def coach_seasons() -> pl.DataFrame:
    tg = team_games(2000)
    k = tg.drop_nulls("coach").group_by("team", "season", "coach").len().sort("len", "coach", descending=[True, False])
    return k.group_by("team", "season", maintain_order=True).first().drop("len").sort("team", "season")


def edges(p: pl.DataFrame, opening: np.ndarray, extra: np.ndarray | None = None) -> pl.DataFrame:
    """Per team-season: opening-drive mean residual minus the rest."""
    res = p["resid"].to_numpy() if extra is None else p["resid"].to_numpy() + extra
    q = p.select("team", "season").with_columns(res=pl.Series(res), open=pl.Series(opening))
    return q.group_by("team", "season").agg(edge=c("res").filter(c("open")).mean() - c("res").filter(~c("open")).mean(),
                                            open_epa=c("res").filter(c("open")).mean(), all_epa=c("res").mean()).sort("team", "season")


def halves(cs: pl.DataFrame, e: pl.DataFrame) -> pl.DataFrame:
    """Per coach with 4+ seasons: his odd and even seasons' mean edge (by his own season order), and the
    mean edge of his teams' seasons under other coaches."""
    d = cs.join(e.select("team", "season", "edge"), on=["team", "season"])
    d = d.sort("coach", "season").with_columns(no=pl.int_range(pl.len()).over("coach"))
    h = d.group_by("coach").agg(n=pl.len(), odd=c("edge").filter(c("no") % 2 == 0).mean(), even=c("edge").filter(c("no") % 2 == 1).mean(), teams=c("team").unique()).filter(c("n") >= 4)
    other = []
    for row in h.iter_rows(named=True):
        o = d.filter(c("team").is_in(list(row["teams"])) & (c("coach") != row["coach"]))
        other.append(o["edge"].mean() if o.height else None)
    return h.with_columns(other=pl.Series(other, dtype=pl.Float64)).sort("coach")


def i1077_stat(h: pl.DataFrame, draws: int = 2000, seed: int = SEED):
    h = h.drop_nulls(["odd", "even", "other"])
    X = np.column_stack([np.ones(h.height), h["odd"].to_numpy(), h["other"].to_numpy()])
    y = h["even"].to_numpy()
    rng = np.random.default_rng(seed)
    bs = np.empty((draws, 2))
    for i in range(draws):
        k = rng.integers(0, len(y), len(y))
        bs[i] = ols(X[k], y[k])[1], r(X[k, 1], y[k])
    return ols(X, y)[1], r(X[:, 1], y), np.percentile(bs, [5, 95], axis=0), len(y)


def random_open(p: pl.DataFrame, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    d = p.select("game_id", "team", "drive").unique(maintain_order=True)
    d = d.with_columns(u=pl.Series(rng.random(d.height))).with_columns(rank=c("u").rank("ordinal").over("game_id", "team"))
    return p.join(d.select("game_id", "team", "drive", "rank"), on=["game_id", "team", "drive"], how="left", maintain_order="left")["rank"].to_numpy() <= 2


def plant(p: pl.DataFrame, cs: pl.DataFrame, opening: np.ndarray, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    coaches = sorted(cs["coach"].unique().to_list())
    eff = cs.with_columns(eff=pl.col("coach").replace_strict(dict(zip(coaches, rng.normal(0, 0.03, len(coaches)), strict=True)), return_dtype=pl.Float64))
    v = p.select("team", "season").join(eff.select("team", "season", "eff"), on=["team", "season"], how="left", maintain_order="left")["eff"].fill_null(0).to_numpy()
    return v * opening


def i1077_power(p: pl.DataFrame, cs: pl.DataFrame, R: Out) -> None:
    R("I1077 power (random drives as the opening ones, so no real signal; coach effect planted on them)")
    for sd_on in (False, True):
        hits = above = 0
        rs = []
        for i in range(40):
            op = random_open(p, 1000 + i)
            h = halves(cs, edges(p, op, plant(p, cs, op, i) if sd_on else None))
            b, rr, ci, n = i1077_stat(h, draws=500, seed=i)
            hits += ci[0, 0] > 0
            rs.append(rr)
            if sd_on:
                copies = [i1077_stat(halves(cs, edges(p, random_open(p, 5000 + 19 * i + j))), draws=1)[1] for j in range(19)] if i < 10 else []
                above += int(bool(copies) and rr > max(copies))
        R(f"  {'coach effect sd 0.03 planted' if sd_on else 'nothing planted'}: rule passes {hits / 40:.0%}; split-half r mean {np.mean(rs):+.3f}" + (f"; above all 19 copies in {above}/10" if sd_on else ""))


def i1077_run(p: pl.DataFrame, cs: pl.DataFrame, R: Out) -> None:
    op = (p["no"] < 2).to_numpy()
    e = edges(p, op)
    h = halves(cs, e)
    b, rr, ci, n = i1077_stat(h, draws=4000)
    R(f"I1077: {n} head coaches with 4+ seasons, 2000-2024 (expectation fit on earlier seasons)")
    R(f"  odd-season opening edge to even-season: r {rr:+.3f} (90% {ci[0,1]:+.3f} to {ci[1,1]:+.3f}); slope beside his teams' other coaches {b:+.3f} (90% {ci[0,0]:+.3f} to {ci[1,0]:+.3f})")
    R(f"  verdict by the rule: {'held' if ci[0,0] > 0 else 'failed' if ci[1,1] < 0.25 else 'unclear'}")
    copies = [i1077_stat(halves(cs, edges(p, random_open(p, 7000 + j))), draws=1)[1] for j in range(19)]
    R(f"  19 copies (two random drives a game): r {min(copies):+.3f} to {max(copies):+.3f}; real beats {sum(rr > v for v in copies)}")
    for lo, hi in ((2000, 2012), (2013, 2024)):
        sub = cs.filter(c("season").is_between(lo, hi))
        hh = halves(sub, e)
        b2, r2, ci2, n2 = i1077_stat(hh)
        R(f"  {lo}-{hi}: {n2} coaches with 4+ seasons, r {r2:+.3f}, slope {b2:+.3f} ({ci2[0,0]:+.3f} to {ci2[1,0]:+.3f})")
        R.season("I1077", lo, r2, n2, "split-half r, block starting")
    s = e.group_by("season").agg(m=c("edge").mean()).sort("season")
    R(f"  the league's opening edge, EPA a play: {e['edge'].mean():+.3f} (seasons {s['m'].min():+.3f} to {s['m'].max():+.3f})")
    # second outcome: next season's opening EPA beside the team's rating
    nx = e.join(e.with_columns(season=c("season") - 1), on=["team", "season"], suffix="_next")
    nx = nx.with_columns([(c(k) - c(k).mean().over("season")).alias(k) for k in ("open_epa", "all_epa", "open_epa_next")])
    X = np.column_stack([np.ones(nx.height), nx["all_epa"].to_numpy(), nx["open_epa"].to_numpy()])
    y = nx["open_epa_next"].to_numpy()
    rng = np.random.default_rng(SEED)
    bs = [ols(X[k], y[k])[2] for k in (rng.integers(0, len(y), len(y)) for _ in range(2000))]
    R(f"  next season's opening-drive EPA on this season's, beside the team's whole-season EPA ({nx.height} team-seasons): {ols(X, y)[2]:+.3f} (90% {np.percentile(bs, 5):+.3f} to {np.percentile(bs, 95):+.3f})")


if __name__ == "__main__":
    mode = sys.argv[1]
    R = Out(f"d14_coach_{mode}")
    fired, pool = cases(net_games())
    (i903_power if mode == "power" else i903_run)(fired, pool, R)
    op, cs = opening_plays(), coach_seasons()
    (i1077_power if mode == "power" else i1077_run)(op, cs, R)
    R.save()
