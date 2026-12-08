"""D8, I580: a team's unit rating against the 8 teams with the nearest archetype mix (D8_bets.md).

Run from pcf/:  python projects/retro/batches/d8_i580.py
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.config import get_config  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import d8_common as C  # noqa: E402

c = pl.col
PEERS, COPIES = 8, 19
GROUPS = {"offense": ("RB", "WR", "TE"), "defense": ("DL", "LB", "DB")}
out = C.Out("d8_i580")


def roles() -> pl.DataFrame:
    p = get_config().zone("outputs") / "roles-archetypes" / "*" / "history.parquet"
    h = pl.scan_parquet(p).filter(c("season") <= C.LAST).select("gsis_id", "season", "side", "role", "snaps").collect()
    # his main role in a season, to be read the season after
    return h.sort(["snaps", "role", "gsis_id"], descending=[True, False, False]).unique(["gsis_id", "season", "side"], keep="first", maintain_order=True).select("gsis_id", "side", "role", season=c("season") + 1)


def mixes(sn: pl.DataFrame, sched: pl.DataFrame, side: str, ro: pl.DataFrame) -> tuple[pl.DataFrame, list[str]]:
    """game_id, team, season, week and the share of each role (last season's), from earlier games."""
    col = f"{side}_snaps"
    x = sn.filter(c("group").is_in(GROUPS[side]) & (c(col) > 0)).select("gsis_id", "team", "season", "week", n=c(col))
    r = ro.filter(c("side") == side)
    cur = x.join(r.select("gsis_id", "season", "role"), on=["gsis_id", "season"], how="left").with_columns(c("role").fill_null("no role"))
    # last season's snaps of the same team, labelled with the roles of that same season
    prev = x.with_columns(season=c("season") + 1).join(r.select("gsis_id", "season", "role"), on=["gsis_id", "season"], how="left").with_columns(c("role").fill_null("no role"))
    names = sorted(set(cur["role"].unique().to_list()) | set(prev["role"].unique().to_list()))
    games = sched.filter(c("season") >= 2017)
    earlier = games.join(cur.rename({"week": "w0", "n": "n"}), on=["team", "season"]).filter(c("w0") < c("week"))
    first = games.join(earlier.select("game_id", "team").unique(), on=["game_id", "team"], how="anti").join(prev.drop("week"), on=["team", "season"])
    both = pl.concat([earlier.select("game_id", "team", "season", "week", "role", "n"), first.select("game_id", "team", "season", "week", "role", "n")])
    s = both.group_by("game_id", "team", "season", "week", "role").agg(n=c("n").sum())
    s = s.with_columns(sh=c("n") / c("n").sum().over("game_id", "team"))
    wide = s.pivot(on="role", index=["game_id", "team", "season", "week"], values="sh").fill_null(0.0)
    return wide.sort("season", "week", "team"), [n for n in names if n in wide.columns]


def relative(wide: pl.DataFrame, names: list[str], rating: str, rng=None) -> pl.DataFrame:
    """The team's rating less the mean rating of the `PEERS` teams that week nearest in mix
    (`rng`: peers drawn at random instead, the copy)."""
    parts = []
    for _, g in wide.group_by("season", "week", maintain_order=True):
        M = g.select(names).to_numpy()
        v = g[rating].to_numpy()
        d = ((M[:, None, :] - M[None, :, :]) ** 2).sum(-1)
        np.fill_diagonal(d, np.inf)
        rel = np.empty(len(v))
        for i in range(len(v)):
            if rng is None:
                near = np.argsort(d[i], kind="stable")[:PEERS]
            else:
                near = rng.choice(np.delete(np.arange(len(v)), i), PEERS, replace=False)
            rel[i] = v[i] - v[near].mean()
        parts.append(g.select("game_id", "team").with_columns(rel=pl.Series(rel)))
    return pl.concat(parts)


def main() -> None:
    sched, sn, ro, te = C.schedule(), C.snaps(), roles(), C.ratings()
    wide = {}
    for side, rating in (("offense", "off_rating"), ("defense", "def_rating")):
        w, names = mixes(sn, sched, side, ro)
        w = w.join(te.select("game_id", "team", rating), on=["game_id", "team"]).sort("season", "week", "team")
        wide[side] = (w, names, rating)
        out(f"{side}: {w.height:,} team-games, roles {names}")
        out(f"  share of snaps with no role last season: {w['no role'].mean():.2f}")

    def rels(rng=None) -> pl.DataFrame:
        a = relative(*wide["offense"], rng).rename({"rel": "off_rel"})
        b = relative(*wide["defense"], rng).rename({"rel": "def_rel"})
        return a.join(b, on=["game_id", "team"])

    m = C.margins().filter(c("season") >= 2017).join(C.elo(), on="game_id")
    p, _ = C.voe_plays()
    epa = p.group_by("game_id", team=c("posteam")).agg(epa=c("epa").mean(), plays=pl.len())

    def frames(rel: pl.DataFrame):
        t = te.join(rel, on=["game_id", "team"])
        g = m
        for side, col in (("h", "home_team"), ("a", "away_team")):
            g = g.join(t.rename({"team": col, "off_rating": f"{side}_off", "def_rating": f"{side}_def", "off_rel": f"{side}_orel", "def_rel": f"{side}_drel"}), on=["game_id", col])
        g = g.with_columns(d_off=c("h_off") - c("a_off"), d_def=c("h_def") - c("a_def"), d_orel=c("h_orel") - c("a_orel"), d_drel=c("h_drel") - c("a_drel")).sort("season", "week", "game_id")
        u = sched.filter(c("season") >= 2017).join(t.select("game_id", "team", "off_rating", "off_rel"), on=["game_id", "team"])
        u = u.join(t.select("game_id", opponent="team", opp_def="def_rating", opp_drel="def_rel"), on=["game_id", "opponent"])
        u = u.join(epa, on=["game_id", "team"]).with_columns(h=c("home").cast(pl.Float64)).sort("season", "week", "game_id", "team")
        return g, u

    rel = rels()
    g, u = frames(rel)
    base_m, add_m = ["elo", "d_off", "d_def"], ["d_orel", "d_drel"]
    base_u, add_u = ["off_rating", "opp_def", "h"], ["off_rel", "opp_drel"]
    res = {"margin": C.gain(g, base_m, base_m + add_m, "result"), "epa": C.gain(u, base_u, base_u + add_u, "epa", "plays")}
    null = {"margin": [], "epa": []}
    for k in range(COPIES):
        gc, uc = frames(rels(np.random.default_rng(1000 + k)))
        null["margin"].append(C.gain(gc, base_m, base_m + add_m, "result", draws=1)["gain"])
        null["epa"].append(C.gain(uc, base_u, base_u + add_u, "epa", "plays", draws=1)["gain"])
    for k, label in (("margin", "next game's margin, beside Elo and the two rating differences"), ("epa", "offense's EPA a play, beside its rating and the opponent's defense")):
        r = res[k]
        ok = r["lo"] > 0 and r["gain"] > max(null[k])
        out(f"\n{label}\n  relative ratings added: {C.txt(r)}; copies' best {100 * max(null[k]):+.2f}% -> {'PASS' if ok else 'fail'}")
        out(f"  by season (%): {C.seasons_txt(r['by'])}")
        out.season(f"I580 {k}", r["by"])
    r = np.corrcoef(rel.join(te, on=["game_id", "team"]).select("off_rel", "off_rating", "def_rel", "def_rating").to_numpy().T)
    out(f"\nr of the relative rating with the plain rating: offense {r[0, 1]:.3f}, defense {r[2, 3]:.3f}")
    # the obvious-input check: is it the mix itself?
    out("\nthe mix itself (each side's role shares, home minus away) in place of the relative ratings:")
    gm = g
    cols = []
    for side, (w, names, _) in wide.items():
        keep = [n for n in names if n != "no role"]
        for pre, team in (("h", "home_team"), ("a", "away_team")):
            gm = gm.join(w.select("game_id", c("team").alias(team), *[c(n).alias(f"{pre}_{side}_{n}") for n in keep]), on=["game_id", team], how="left")
        gm = gm.with_columns([(c(f"h_{side}_{n}") - c(f"a_{side}_{n}")).alias(f"mix_{side}_{n}") for n in keep])
        cols += [f"mix_{side}_{n}" for n in keep]
    gm = gm.sort("season", "week", "game_id")
    out(f"  margin: {C.txt(C.gain(gm, base_m, base_m + cols, 'result'))}")
    out.save()


main()
