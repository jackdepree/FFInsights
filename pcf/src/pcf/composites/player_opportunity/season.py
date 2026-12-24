"""player-opportunity's second round, next season (decision 0077).

For every player rostered in season s-1 (running back, receiver, tight end): his targets and
carries per team game in season s, unconditional (a season he doesn't play counts 0), made at 1
March (aging's as_of). The ladder: N0 last season's rate; N1 his last two seasons (linear); N2
aging's snap share × his pulled share per snap × his team's last-season volume; N3 N2 with the
role table's level and drift (I152). Everything is read from games of seasons before s.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

from pcf.composites.player_opportunity import frame as F
from pcf.composites.player_opportunity import model as M
from pcf.config import get_config
from pcf.experts.voe import data as VD
from pcf.experts.voe import values as V

c = pl.col
AGING_RUN = "4118d457ae7a4811a0d69eac186c0782"  # aging v1 (registry history_runs)
ROLES_RUN = "696a3f0b827f48549dfc9e3393655df1"  # roles-archetypes history
Z = [f"z{i}" for i in range(6)]
KEYS = ["gsis_id", "season"]
N1_WALKS = list(range(2018, 2025))  # the seasons N1 forecasts: 2018 feeds 2019's ranges
TRAIN_FROM = 2017  # the role table's first season, so every rung trains on the same rows
# the job, the player id and whether it is a pass play, behind each side's efficiency (I962)
EFFICIENCY = {
    "targets": ("receiver", "receiver_player_id", 1),
    "carries": ("back", "rusher_player_id", 0),
}


def games_in(season: int) -> int:
    return 17 if season >= 2021 else 16


def season_table(d: pl.DataFrame) -> pl.DataFrame:
    """One row per player-season from the game rows: his team (the last), position, rostered and
    played games, targets, carries, the sums behind his share per snap, and years of experience."""
    d = d.sort("gsis_id", "season", "gw")
    s = d.group_by("gsis_id", "season").agg(
        pos=c("pos").last(), team=c("team").last(), yrs=c("years_exp").last(),
        rostered=pl.len(), played=c("played").sum(),
        targets=c("targets").sum(), carries=c("carries").sum(),
        t_num=pl.when(c("played")).then(c("t_sh")).otherwise(0.0).sum(),
        c_num=pl.when(c("played")).then(c("c_sh")).otherwise(0.0).sum(),
        snap_den=pl.when(c("played")).then(c("snap_share")).otherwise(0.0).sum(),
        snap_sum=c("snap_share").sum(),
    )
    return s.with_columns(g=c("season").map_elements(games_in, return_dtype=pl.Int64))


def team_volume(d: pl.DataFrame) -> pl.DataFrame:
    """Per team-season: targets and carries per game."""
    t = d.unique(["game_id", "team"]).group_by("team", "season").agg(
        tv_targets=c("team_targets").mean(), tv_carries=c("team_carries").mean()
    )
    return t


def aging_next() -> pl.DataFrame:
    """Aging's saved next-season forecasts (rule e), keyed player and target season: the snap share
    and the touch share (means)."""
    p = get_config().zone("outputs") / "aging" / "next_share" / AGING_RUN / "history.parquet"
    h = pl.read_parquet(p).filter(c("season") <= F.LAST)
    out = None
    for q, name in (("snap_share_next_season", "ag_snap"), ("touch_share_next_season", "ag_touch")):
        x = h.filter(c("quantity") == q).sort("as_of").unique(KEYS, keep="last")
        x = x.select(*KEYS, **{name: c("mean"), f"{name}_asof": c("as_of")})
        out = x if out is None else out.join(x, on=KEYS, how="full", coalesce=True)
    return out


def roles() -> pl.DataFrame:
    p = get_config().zone("outputs") / "roles-archetypes" / ROLES_RUN / "history.parquet"
    r = pl.read_parquet(p).filter((c("side") == "offense") & (c("season") <= F.LAST - 0))
    r = r.sort("as_of").unique(["gsis_id", "season"], keep="last")
    return r.select("gsis_id", "season", *Z, role_asof="as_of")


def efficiency(plays: pl.DataFrame) -> pl.DataFrame:
    """His EPA a target and a carry over the three seasons before the target season (weights 1,
    0.5, 0.25), pulled to 0 by VOE's amounts (60 targets, 100 carries): gsis_id, season (the
    target season), sh_targets, sh_carries. `plays` is VOE's plays table (I962)."""
    out = None
    for side, (job, player, is_pass) in EFFICIENCY.items():
        part = V.epa_xn(plays.filter(c("pass") == is_pass), player, "epa")
        v = V.value(part, V.K[job], True)
        v = v.select("gsis_id", season=c("season") + 1, **{f"sh_{side}": c("v")})
        out = v if out is None else out.join(v, on=KEYS, how="full", coalesce=True)
    return out.sort(KEYS)


def plays() -> pl.DataFrame:
    """VOE's saved plays through the last reported season."""
    return pl.scan_parquet(VD.cache_dir() / "plays.parquet").filter(c("season") <= F.LAST).collect()


def with_efficiency(x: pl.DataFrame, eff: pl.DataFrame) -> pl.DataFrame:
    """`frame`'s rows with the two efficiency columns; a player with no such plays is 0."""
    eff = eff.with_columns(c("season").cast(x["season"].dtype))
    return x.join(eff, on=KEYS, how="left", maintain_order="left").with_columns(
        c(f"sh_{side}").fill_null(0.0) for side in EFFICIENCY
    )


def n1_features(side: str) -> list[str]:
    """The next-season forecast's inputs: his last two seasons' rates, years, games, and (I962)
    his three-season efficiency at that job."""
    return [f"o1_{side}", f"o2_{side}", "has2", "yrs", "gp1", f"sh_{side}"]


def n1(x: pl.DataFrame, d: pl.DataFrame, test: Sequence[int] = N1_WALKS,
       train_from: int = TRAIN_FROM) -> pl.DataFrame:  # fmt: skip
    """The shipped next-season forecast (N1) of targets and carries a team game, and their sum.
    `x` is `frame(d)` with `with_efficiency`."""
    out = None
    for side in EFFICIENCY:
        w = walk(x, d, f"y_{side}", n1_features(side), test, train_from)
        w = w.select(*KEYS, "pos", "yrs", "team_season", f"y_{side}", "o1_targets", "o1_carries",
                     **{f"{side}_pred": c("pred")})  # fmt: skip
        out = w if out is None else out.join(w.select(*KEYS, f"{side}_pred", f"y_{side}"), on=KEYS)
    return out.with_columns(
        pred=c("targets_pred") + c("carries_pred"), y_opps=c("y_targets") + c("y_carries")
    )


def frame(d: pl.DataFrame) -> pl.DataFrame:
    """The next-season rows: input season i = s-1, target season s = i + 1, for every player
    rostered in i. Columns: his last two seasons' rates per game, the pulled shares per snap's
    numerators, the team's volume, aging's forecasts, the role table's level and change."""
    st = season_table(d)
    tv = team_volume(d)
    cols = ["pos", "team", "yrs", "rostered", "played", "targets", "carries", "t_num", "c_num", "snap_den", "snap_sum", "g"]
    cur = st.select("gsis_id", season=c("season") + 1, **{k: c(k) for k in cols})  # input season as the target's row
    prev = st.select("gsis_id", season=c("season") + 2, **{f"{k}2": c(k) for k in ("targets", "carries", "t_num", "c_num", "snap_den", "snap_sum", "played", "g")})
    x = cur.join(prev, on=KEYS, how="left")
    y = st.select("gsis_id", season=c("season"), y_targets=c("targets") / c("g"), y_carries=c("carries") / c("g"), team_next=c("team"))
    x = x.join(y, on=KEYS, how="left").with_columns(
        y_targets=c("y_targets").fill_null(0.0), y_carries=c("y_carries").fill_null(0.0)
    ).with_columns(y_opps=c("y_targets") + c("y_carries"))
    x = x.join(tv.select("team", season=c("season") + 1, tv_targets="tv_targets", tv_carries="tv_carries"), on=["team", "season"], how="left")
    x = x.with_columns(
        o1_targets=c("targets") / c("g"), o1_carries=c("carries") / c("g"),
        o2_targets=(c("targets2") / c("g2")).fill_null(0.0), o2_carries=(c("carries2") / c("g2")).fill_null(0.0),
        has2=c("g2").is_not_null().cast(pl.Float64),
        snap1=c("snap_sum") / c("g"), snap2=(c("snap_sum2") / c("g2")).fill_null(0.0),
        gp1=c("played") / c("g"), nohist=(c("played") == 0).cast(pl.Float64),
    ).with_columns(o1_opps=c("o1_targets") + c("o1_carries"), team_season=c("team") + c("season").cast(pl.String))
    x = x.join(aging_next(), on=KEYS, how="left")
    r1 = roles().select("gsis_id", season=c("season") + 1, **{f"r_{z}": c(z) for z in Z})
    r2 = roles().select("gsis_id", season=c("season") + 2, **{f"r2_{z}": c(z) for z in Z})
    x = x.join(r1, on=KEYS, how="left").join(r2, on=KEYS, how="left")
    for z in Z:
        x = x.with_columns(**{f"dz_{z}": (c(f"r_{z}") - c(f"r2_{z}")).fill_null(0.0), f"r_{z}": c(f"r_{z}").fill_null(0.0)})
    return x.filter(c("season").is_between(2014, F.LAST) & c("pos").is_in(["RB", "WR", "TE"]))


def pulled_rates(x: pl.DataFrame, s: int) -> pl.DataFrame:
    """His last two seasons' pulled opportunities per snap (targets and carries), the pull fit on
    games of seasons before s (the game rows' `pull_params`), joined as `tps1`, `cps1`, `tps2`,
    `cps2`, and their changes `d_tps`, `d_cps`."""
    return x  # replaced by `with_pulls`, which needs the game rows


def with_pulls(x: pl.DataFrame, d: pl.DataFrame, s: int) -> pl.DataFrame:
    train = list(range(2013, s))
    out = x
    for share, num, name in (("t_sh", "t_num", "tps"), ("c_sh", "c_num", "cps")):
        params = M.pull_params(d, share, train)
        for suffix, n_, den in (("1", num, "snap_den"), ("2", f"{num}2", "snap_den2")):
            tmp = out.with_columns(pos=c("pos"))
            tmp = M.pulled(tmp, n_, den, params, f"{name}{suffix}")
            out = tmp
    return out.with_columns(
        d_tps=c("tps1") - pl.when(c("g2").is_not_null()).then(c("tps2")).otherwise(c("tps1")),
        d_cps=c("cps1") - pl.when(c("g2").is_not_null()).then(c("cps2")).otherwise(c("cps1")),
        d_snap=c("snap1") - pl.when(c("g2").is_not_null()).then(c("snap2")).otherwise(c("snap1")),
    )


def walk(x: pl.DataFrame, d: pl.DataFrame, y: str, feats: Sequence[str] | callable, test: Sequence[int],
         train_from: int = 2015, raw: str | None = None, shuffle: Sequence[str] = (), seed: int = 0,
         by: Sequence[str] = ("season", "pos")) -> pl.DataFrame:  # fmt: skip
    """Walk-forward least squares per position: season s fit on rows whose targets are in
    `train_from`..s-1; the pulls (and `raw`, a product of columns) built from games before s.
    `shuffle`: columns moved among players of the same season and position before the fit (a copy)."""
    out = []
    for s in test:
        part = x.filter(c("season").is_between(train_from, s))
        part = with_pulls(part, d, s)
        if raw:
            snap = "ag_snap" if raw.startswith("ag") else "snap1"
            rate, vol = ("tps1", "tv_targets") if y.endswith("targets") else ("cps1", "tv_carries")
            part = part.with_columns(raw=c("ag_snap").fill_null(c("snap1")) * c(rate) * c(vol))
        if shuffle:
            tr = part.filter(c("season") < s)
            te = part.filter(c("season") == s)
            te = M.shuffle_within(te, list(shuffle), list(by[1:]), seed)
            tr = M.shuffle_within(tr, list(shuffle), list(by), seed)
            part = pl.concat([tr, te], how="diagonal_relaxed")
        f = list(feats(s) if callable(feats) else feats)
        for k in f:
            part = part.with_columns(c(k).fill_null(c(k).median() if part[k].dtype.is_float() else 0.0))
        tr = part.filter(c("season") < s)
        te = part.filter(c("season") == s)
        for pos in ("RB", "WR", "TE"):
            a, e = tr.filter(c("pos") == pos), te.filter(c("pos") == pos)
            if e.height == 0 or a.height < 30:
                continue
            b = M.ols(a.select(f).to_numpy().astype(float), a[y].to_numpy().astype(float))
            pred = np.clip(M.predict(b, e.select(f).to_numpy().astype(float)), 0.0, None)
            out.append(e.with_columns(pred=pl.Series(pred)))
    return pl.concat(out)


def gain(a: pl.DataFrame, b: pl.DataFrame, truth: str, rows: pl.Expr | None = None, seed: int = 0):
    """Share of b's squared error that a removes (a, b the walks' outputs on the same rows), a 90%
    interval (team-seasons resampled) and the per-season gains."""
    j = a.select("gsis_id", "season", "team_season", "pos", "yrs", a_=c("pred"), t=c(truth)).join(
        b.select("gsis_id", "season", b_=c("pred")), on=KEYS
    )
    if rows is not None:
        j = j.filter(rows)
    ea, eb = ((j["a_"] - j["t"]) ** 2).to_numpy(), ((j["b_"] - j["t"]) ** 2).to_numpy()
    g, lo, hi = M.gain(ea, eb, j["team_season"].to_numpy(), seed or get_config().seed)
    return g, lo, hi, M.by_season(ea, eb, j["season"].to_numpy())


def range_walk(pred: pl.DataFrame, truth: str, test: Sequence[int], col: str = "pred",
               scale: str | None = None) -> pl.DataFrame:  # fmt: skip
    """80% ranges for a per-game rate: z = (truth - m) / sqrt(s + 0.25), s the forecast itself
    (or `scale`, e.g. last season's rate); per position, the 10th, 50th and 90th percentiles of z
    on earlier seasons' rows give q = m + sqrt(s + 0.25) z, floored at 0 (I184's two noise terms)."""
    j = pred.with_columns(m=c(col), s=c(scale if scale else col).fill_null(0.0), t=c(truth))
    j = j.with_columns(z=(c("t") - c("m")) / (c("s") + 0.25).sqrt())
    out = []
    for s_ in test:
        tr = j.filter(c("season") < s_)
        qs = tr.group_by("pos").agg(z10=c("z").quantile(0.1), z50=c("z").quantile(0.5), z90=c("z").quantile(0.9))
        e = j.filter(c("season") == s_).join(qs, on="pos", how="left")
        sc = (c("s") + 0.25).sqrt()
        out.append(e.with_columns(
            q10=(c("m") + sc * c("z10")).clip(lower_bound=0.0),
            q50=(c("m") + sc * c("z50")).clip(lower_bound=0.0),
            q90=(c("m") + sc * c("z90")).clip(lower_bound=0.0),
        ))
    return pl.concat(out)


__all__ = ["Z", "range_walk", "aging_next", "efficiency", "frame", "gain", "games_in", "n1", "n1_features", "plays", "roles", "season_table", "walk", "with_efficiency", "with_pulls"]  # fmt: skip
