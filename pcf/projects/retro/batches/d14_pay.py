"""D14: I1076 (does pay a receiver's past doesn't explain forecast the target share his new team
gives him?). `python d14_pay.py power` or `run`."""

# ruff: noqa: E501, I001

from __future__ import annotations

import sys

import numpy as np
import polars as pl

from d14_common import LAST, SEED, Out, c, groups_of, ols, part, plays
from pcf.data.clean.standard import standard_teams
from pcf.data.tables.store import read_part

MOVES = range(2016, LAST + 1)


def seasons() -> pl.DataFrame:
    """One row per WR/TE season 2013-2024: share of team targets per game played, yards and depth a target."""
    ros = part("player_game", "roster", 2013, ["gsis_id", "game_id", "season", "week", "team", "position", "birth_date"])
    snaps = part("player_game", "snaps", 2013, ["gsis_id", "game_id", "offense_snaps"]).filter(c("offense_snaps") > 0)
    g = ros.join(snaps, on=["gsis_id", "game_id"]).filter(c("position").is_in(["WR", "TE"]))
    p = plays(2013).filter((c("pass_attempt") == 1) & (c("sack") == 0) & c("receiver_player_id").is_not_null() & (c("two_point_attempt") == 0))
    t = p.group_by("game_id", team="posteam", gsis_id="receiver_player_id").agg(tgt=pl.len(), yds=c("receiving_yards").fill_null(0).sum(), air=c("air_yards").sum())
    g = g.join(t.group_by("game_id", "team").agg(all=c("tgt").sum()), on=["game_id", "team"]).join(t, on=["game_id", "team", "gsis_id"], how="left")
    g = g.with_columns(c("tgt", "yds", "air").fill_null(0)).sort("gsis_id", "season", "week")
    return g.group_by("gsis_id", "season", maintain_order=True).agg(
        share=(c("tgt") / c("all")).mean(), tgt=c("tgt").sum(), yds=c("yds").sum(), air=c("air").sum(), games=pl.len(),
        first_team=c("team").first(), last_team=c("team").last(), position=c("position").last(), birth=c("birth_date").first())


def contracts() -> pl.DataFrame:
    d = read_part("contract", "signed").filter(c("season") <= LAST).select("contract_id", "gsis_id", "season", "team", "apy").collect()
    d = d.filter(c("gsis_id").is_not_null() & (c("apy") > 0)).with_columns(team=c("team").str.split("/").list.first(), season=c("season").cast(pl.Int32))
    return standard_teams(d, "team")


def sample():
    """(movers 2016-2024 with leftover pay, z-scored). The pay line for year Y is fit on WR/TE contracts
    of earlier signing years (re-signers too) whose player had 40+ targets the season before."""
    s = seasons()
    k = contracts()
    top = k.join(s.select("gsis_id", "position").unique(), on="gsis_id").unique("contract_id").sort("apy", descending=True)
    scale = {y + 1: float(top.filter(c("season") == y)["apy"].head(50).mean()) for y in range(2013, LAST)}
    prior = s.filter(c("tgt") >= 40).with_columns(season=c("season") + 1)
    j = prior.join(k, on=["gsis_id", "season"]).filter(c("season") <= LAST)
    j = j.with_columns(age=c("season") - c("birth").dt.year() - 0.0, te=(c("position") == "TE").cast(pl.Float64), ypt=c("yds") / c("tgt"))
    j = j.with_columns(age2=c("age") ** 2, lpay=(c("apy") / c("season").replace_strict(scale, return_dtype=pl.Float64)).log()).drop_nulls(["age", "lpay"])
    order = dict(by=["apy", "contract_id"], descending=[True, False])
    j = j.sort(**order).unique(["gsis_id", "season", "team"], keep="first", maintain_order=True).sort("season", "gsis_id", "team")
    cols = ["share", "age", "age2", "te", "ypt"]
    out = []
    for y in MOVES:
        tr, te = j.filter(c("season") < y), j.filter(c("season") == y)
        A = np.column_stack([np.ones(tr.height), tr.select(cols).to_numpy()])
        B = np.column_stack([np.ones(te.height), te.select(cols).to_numpy()])
        out.append(te.with_columns(left=pl.Series(te["lpay"].to_numpy() - B @ ols(A, tr["lpay"].to_numpy()))))
    m = pl.concat(out)
    after = s.select("gsis_id", "season", new_share="share", new_team="first_team", new_tgt="tgt", new_air="air")
    moved = m.filter(c("team") != c("last_team")).join(after, on=["gsis_id", "season"], how="left").sort(**order)
    def one(x):
        return x.unique(["gsis_id", "season"], keep="first", maintain_order=True).sort("season", "gsis_id")
    everyone = one(moved.filter((c("new_team") == c("team")) | c("new_team").is_null()).sort("new_team", nulls_last=True, maintain_order=True))
    m = one(moved.filter(c("new_team") == c("team")))
    m = m.with_columns(z=(c("left") - c("left").mean()) / c("left").std())
    return m, everyone, j.height


def coefs(x: pl.DataFrame, z: np.ndarray, y: np.ndarray, cols=("share",), draws: int = 2000):
    X = np.column_stack([np.ones(x.height), x.select(cols).to_numpy(), z])
    g = groups_of(x["gsis_id"].to_numpy())
    rng = np.random.default_rng(SEED)
    bs = []
    for _ in range(draws):
        i = np.concatenate([g[j] for j in rng.integers(0, len(g), len(g))])
        bs.append(ols(X[i], y[i])[-1])
    lo, hi = np.percentile(bs, [5, 95]) if draws else (0.0, 0.0)
    return float(ols(X, y)[-1]), float(lo), float(hi)


def shuffle(x: pl.DataFrame, z: np.ndarray, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    out = z.copy()
    for i in groups_of(x["position"].to_numpy()):
        out[i] = z[rng.permutation(i)]
    return out


def walk(x: pl.DataFrame, z: np.ndarray, y: np.ndarray, R: Out) -> None:
    season = x["season"].to_numpy()
    base, new, ids = [], [], []
    for s in range(2019, LAST + 1):
        tr, te = season < s, season == s
        for cols, box in ((x.select("share").to_numpy(), base), (np.column_stack([x["share"].to_numpy(), z]), new)):
            X = np.column_stack([np.ones(len(y)), cols])
            box.append((y[te] - X[te] @ ols(X[tr], y[tr])) ** 2)
        ids.append(x["gsis_id"].to_numpy()[te])
        R.season("I1076", s, 100 * (1 - new[-1].sum() / base[-1].sum()), int(te.sum()), "sq error gain, %")
    from d14_common import gain_ci

    g = gain_ci(np.concatenate(new), np.concatenate(base), np.concatenate(ids))
    R(f"  walk-forward 2019-2024 (fit on earlier move seasons): squared error {100*g[0]:+.1f}% against old share alone ({100*g[1]:+.1f} to {100*g[2]:+.1f})")
    R("  by season, %: " + ", ".join(f"{r['season']} {r['value']:+.1f} (n {r['n']})" for r in R.seasons))


def power(m: pl.DataFrame, R: Out) -> None:
    y, z = m["new_share"].to_numpy(), m["z"].to_numpy()
    R(f"I1076 power: {m.height} movers 2016-2024; leftover shuffled within position, then planted")
    for pts in (0.0, 0.012, 0.02, 0.03):
        hits, found = 0, []
        for i in range(100):
            zz = shuffle(m, z, i)
            d = coefs(m, zz, y + pts * zz, draws=300)
            hits += d[1] > 0
            found.append(d[0] - coefs(m, zz, y, draws=0)[0])
        R(f"  planted {100*pts:+.1f} points a sd: rule passes {hits}%; recovered {100*np.mean(found):+.2f}")


def run(m: pl.DataFrame, everyone: pl.DataFrame, fit_n: int, R: Out) -> None:
    y, z = m["new_share"].to_numpy(), m["z"].to_numpy()
    R(f"I1076: {m.height} movers 2016-2024 ({m['gsis_id'].n_unique()} players); pay line uses up to {fit_n} contracts of earlier years; old share {100*m['share'].mean():.1f}%, new {100*y.mean():.1f}%")
    d = coefs(m, z, y)
    R(f"  new target share per sd of unexplained pay, beside old share: {100*d[0]:+.2f} points (90% {100*d[1]:+.2f} to {100*d[2]:+.2f})")
    R(f"  verdict by the rule: {'held' if d[1] > 0 else 'failed' if d[2] < 0.012 else 'unclear'}")
    e = coefs(m, z, y, cols=("share", "age", "te", "ypt"))
    R(f"  also beside age, position and yards a target: {100*e[0]:+.2f} ({100*e[1]:+.2f} to {100*e[2]:+.2f})")
    air = (m["new_air"] / m["new_tgt"].replace(0, None)).to_numpy().astype(float)
    ok = np.isfinite(air)
    mm = m.filter(pl.Series(ok)).with_columns(adot=pl.lit(0.0))
    s = seasons().filter(c("tgt") > 0).select("gsis_id", season=c("season") + 1, old_adot=c("air") / c("tgt"))
    mm = mm.join(s, on=["gsis_id", "season"], how="left", maintain_order="left")
    a = coefs(mm, mm["z"].to_numpy(), air[ok], cols=("old_adot",))
    R(f"  second outcome, target depth (should not move): {a[0]:+.2f} yards a sd ({a[1]:+.2f} to {a[2]:+.2f})")
    copies = [coefs(m, shuffle(m, z, i), y, draws=0)[0] for i in range(19)]
    R(f"  19 copies (leftover shuffled within position): {100*min(copies):+.2f} to {100*max(copies):+.2f}; real beats {sum(d[0] > v for v in copies)}")
    p = coefs(m, z, y + 0.02 * z, draws=0)
    R(f"  planted +2 points a sd: found {100*(p[0]-d[0]):+.2f} beyond the unplanted")
    season = m["season"].to_numpy()
    for label, mask in (("2016-2019", season <= 2019), ("2020-2024", season >= 2020)):
        h = coefs(m.filter(pl.Series(mask)), z[mask], y[mask])
        R(f"  {label}: {100*h[0]:+.2f} ({100*h[1]:+.2f} to {100*h[2]:+.2f}), n {int(mask.sum())}")
    # movers who signed there but never played count as no share
    ev = everyone.with_columns(c("new_share").fill_null(0.0))
    ze = ((ev["left"] - ev["left"].mean()) / ev["left"].std()).to_numpy()
    f = coefs(ev, ze, ev["new_share"].to_numpy())
    R(f"  counting those who signed but did not play as share 0 (n {ev.height}): {100*f[0]:+.2f} ({100*f[1]:+.2f} to {100*f[2]:+.2f})")
    walk(m, z, y, R)


if __name__ == "__main__":
    mode = sys.argv[1]
    m, everyone, fit_n = sample()
    R = Out(f"d14_pay_{mode}")
    if mode == "power":
        power(m, R)
    else:
        run(m, everyone, fit_n, R)
    R.save()
