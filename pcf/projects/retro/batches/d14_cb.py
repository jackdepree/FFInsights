"""D14: I1073 (with a starting cornerback out, do opposing wide receivers get more of the targets?).
`python d14_cb.py power` or `run`. Descriptive: "out" is read from the game's snap counts."""

# ruff: noqa: E501, I001

from __future__ import annotations

import sys

import numpy as np
import polars as pl

from d14_common import LAST, SEED, Out, c, groups_of, ols, part, plays, team_games

FIRST = 2013


def frames():
    """(team-games of the offense with its WR share, expectation and yards; absences per defense-game)."""
    tg = team_games(FIRST).select("game_id", "team", "season", "week", "opponent").sort("season", "week", "team")
    ros = part("player_game", "roster", FIRST, ["gsis_id", "game_id", "team", "position", "depth_chart_position"])
    snaps = part("player_game", "snaps", FIRST, ["gsis_id", "game_id", "offense_snaps", "defense_snaps", "defense_pct"])
    p = plays(FIRST).filter((c("pass_attempt") == 1) & (c("sack") == 0) & c("receiver_player_id").is_not_null() & (c("two_point_attempt") == 0))
    t = p.group_by("game_id", team="posteam", gsis_id="receiver_player_id").agg(tgt=pl.len(), yds=c("receiving_yards").fill_null(0).sum())
    act = snaps.filter(c("offense_snaps") > 0).join(ros, on=["gsis_id", "game_id"]).filter(c("position").is_in(["WR", "TE", "RB", "FB"]))
    act = act.join(tg, on=["game_id", "team"]).join(t, on=["game_id", "team", "gsis_id"], how="left").with_columns(c("tgt").fill_null(0), c("yds").fill_null(0))
    team_tgt = t.group_by("game_id", "team").agg(all=c("tgt").sum())
    act = act.join(team_tgt, on=["game_id", "team"]).with_columns(share=c("tgt") / c("all")).sort("gsis_id", "season", "week")
    # each player's last 8 games before this one
    act = act.with_columns([c(k).shift(1).rolling_mean(8, min_samples=1).over("gsis_id").alias(f"{k}8") for k in ("share", "yds")])
    wr = c("position") == "WR"
    off = act.group_by("game_id", "team", "season", "week", "opponent").agg(
        wr_share=c("tgt").filter(wr).sum() / c("all").first(), own=c("share8").fill_null(0).filter(wr).sum() / c("share8").fill_null(0).sum(),
        wr_yds=c("yds").filter(wr).sum(), own_yds=c("yds8").fill_null(0).filter(wr).sum())
    off = off.sort("opponent", "season", "week").with_columns([c(a).shift(1).rolling_mean(8, min_samples=4).over("opponent").alias(b) for a, b in (("wr_share", "def_share"), ("wr_yds", "def_yds"))])
    # starting cornerbacks: 70%+ of defensive snaps in each of his last four games, out this game
    cbid = ros.filter(c("depth_chart_position") == "CB").select("gsis_id", "game_id").unique()
    played = snaps.filter(c("defense_snaps") > 0).join(ros.select("gsis_id", "game_id", "team"), on=["gsis_id", "game_id"])
    pct = {(a, b, g): v for a, g, b, v in played.select("gsis_id", "game_id", "team", "defense_pct").iter_rows()}
    is_cb = set(cbid.iter_rows())
    games: dict[str, list] = {}
    for row in tg.sort("season", "week").iter_rows(named=True):
        games.setdefault(row["team"], []).append((row["game_id"], row["season"]))
    by_team: dict[tuple, list] = {}
    for (pid, team, gid), _v in pct.items():
        by_team.setdefault((team, gid), []).append(pid)
    absent = []
    for team, seq in games.items():
        hist: dict[str, list] = {}  # player -> [(game index, snap share)]
        for i, (gid, season) in enumerate(seq):
            for pid, h in hist.items():
                recent = h[-4:]
                missed = i - 1 - recent[-1][0]  # games already missed before this one
                if len(recent) == 4 and missed < 2 and all(v >= 0.7 for _, v, _s in [(a, b, s) for a, b, s in recent]) and recent[-1][2] == season and (pid, team, gid) not in pct:
                    absent.append((gid, team, pid))
            for pid in by_team.get((team, gid), []):
                if (pid, gid) in is_cb:
                    hist.setdefault(pid, []).append((i, pct[(pid, team, gid)], season))
    a = pl.DataFrame(absent, schema=["game_id", "opponent", "gsis_id"], orient="row")
    a = a.group_by("game_id", "opponent").agg(n_out=pl.len())
    off = off.join(a, on=["game_id", "opponent"], how="left").with_columns(out=c("n_out").fill_null(0) > 0)
    return off.drop_nulls(["own", "def_share", "def_yds", "wr_share"]).sort("season", "week", "team")


def resid(x: pl.DataFrame, y: str, cols: list[str], first: int) -> pl.DataFrame:
    """y minus a line fit on earlier seasons, for seasons `first`..2024."""
    out = []
    for s in range(first, LAST + 1):
        tr, te = x.filter(c("season") < s), x.filter(c("season") == s)
        A = np.column_stack([np.ones(tr.height), tr.select(cols).to_numpy()])
        B = np.column_stack([np.ones(te.height), te.select(cols).to_numpy()])
        out.append(te.with_columns(res=pl.Series(te[y].to_numpy() - B @ ols(A, tr[y].to_numpy()))))
    return pl.concat(out)


def diff(res: np.ndarray, out: np.ndarray, lab: np.ndarray, draws: int = 2000):
    g = groups_of(lab)
    a = np.array([res[i][out[i]].sum() for i in g]), np.array([out[i].sum() for i in g])
    b = np.array([res[i][~out[i]].sum() for i in g]), np.array([(~out[i]).sum() for i in g])
    rng = np.random.default_rng(SEED)
    w = rng.multinomial(len(g), np.full(len(g), 1 / len(g)), size=draws)
    bs = (w @ a[0]) / (w @ a[1]) - (w @ b[0]) / (w @ b[1])
    return float(res[out].mean() - res[~out].mean()), float(np.percentile(bs, 5)), float(np.percentile(bs, 95))


def arrays(w: pl.DataFrame):
    return w["res"].to_numpy(), w["out"].to_numpy(), (w["opponent"] + w["season"].cast(pl.String)).to_numpy()


def moved(out: np.ndarray, lab: np.ndarray, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    z = out.copy()
    for i in groups_of(lab):
        z[i] = out[rng.permutation(i)]
    return z


def power(x: pl.DataFrame, R: Out) -> None:
    for first in (2019, 2014):
        w = resid(x, "wr_share", ["own", "def_share"], first)
        res, out, lab = arrays(w)
        R(f"I1073 power, {first}-2024: {w.height} team-games, {int(out.sum())} with a starting corner out (absences moved within the defense-season, then planted)")
        for pts in (0.0, 0.005, 0.01, 0.015):
            hits, found, within = 0, [], 0
            for i in range(100):
                z = moved(out, lab, i)
                d = diff(res + pts * z, z, lab, draws=500)
                hits += d[1] > 0
                found.append(d[0] - diff(res, z, lab, draws=1)[0])
                within += abs(d[0] - 0.01) <= 0.005
            R(f"  planted {100*pts:+.1f} points of share: rule passes {hits}%; recovered {100*np.mean(found):+.2f}" + (f"; comes back within 0.5 of +1.0 in {within}% of draws" if pts == 0.01 else ""))


def run(x: pl.DataFrame, R: Out) -> None:
    for first, label in ((2019, "2019-2024 (the dream's seasons)"), (2014, "2014-2024 (every season with snap counts)")):
        w = resid(x, "wr_share", ["own", "def_share"], first)
        res, out, lab = arrays(w)
        d = diff(res, out, lab, draws=4000)
        R(f"I1073 {label}: {w.height} team-games, {int(out.sum())} facing a defense with a starting corner out")
        R(f"  opposing WR target share over expected, corner out minus not: {100*d[0]:+.2f} points (90% {100*d[1]:+.2f} to {100*d[2]:+.2f})")
        y = resid(x, "wr_yds", ["own_yds", "def_yds"], first)
        r2, o2, l2 = arrays(y)
        e = diff(r2, o2, l2)
        R(f"  second outcome, opposing WR yards over expected: {e[0]:+.1f} yards ({e[1]:+.1f} to {e[2]:+.1f})")
        copies = [diff(res, moved(out, lab, i), lab, draws=1)[0] for i in range(19)]
        R(f"  19 copies (each absence moved to another game of the defense-season): {100*min(copies):+.2f} to {100*max(copies):+.2f}; real beats {sum(d[0] > v for v in copies)}")
        planted = diff(res + 0.01 * out, out, lab, draws=1)[0]
        R(f"  planted +1 point in the absence games: found {100*(planted - d[0]):+.2f} beyond the unplanted")
        if first == 2019:
            R(f"  verdict by the rule: {'held' if d[1] > 0 else 'failed' if d[2] < 0.005 else 'unclear'}")
            for s in sorted(w["season"].unique()):
                m = w["season"].to_numpy() == s
                R.season("I1073", s, 100 * (res[m & out].mean() - res[m & ~out].mean()), int((m & out).sum()), "WR share, points")
            R("  by season, points: " + ", ".join(f"{row['season']} {row['value']:+.2f} (n out {row['n']})" for row in R.seasons))
    w = resid(x, "wr_share", ["own", "def_share"], 2014).filter(c("season") < 2019)
    res, out, lab = arrays(w)
    d = diff(res, out, lab)
    R(f"  earlier seasons 2014-2018 alone: {100*d[0]:+.2f} points ({100*d[1]:+.2f} to {100*d[2]:+.2f}), n out {int(out.sum())}")


if __name__ == "__main__":
    mode = sys.argv[1]
    x = frames()
    R = Out(f"d14_cb_{mode}")
    (power if mode == "power" else run)(x, R)
    R.save()
