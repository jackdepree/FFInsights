# ruff: noqa: E501
"""war's ratings: one row per player, season and side, in value units a play on the field (positive
is good for his side), from that season's plays (LB and DB: the season and the two before). Known
once the season is over. Readers as in the exploration's gate (BRIEF.md, decision 0098).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np
import polars as pl
import scipy.sparse as sp
from sklearn.linear_model import Ridge

from pcf.experts.war.data import JOBS_O, Frames

c = pl.col
KEYS = ["pid", "season", "side"]
LAM = 10000  # ridge penalty (the first look's choice)
TOUCH = ("QB", "RB", "WR", "TE")
ONE_SEASON, POOLED = ("OL", "DL"), ("LB", "DB")
RUSHERS = ("DL", "LB")
FLOOR = 50  # touches a player needs to set his group's replacement level
REPL_Q = 0.25
# A back's share of the play on a target to him, in the PLAYER VALUES only (decision 0140, the CEO:
# half); the passer keeps 1 minus it. One number, so a split by kind of throw can replace it.
BACK_TARGET_SHARE = 0.5


def on_field(f: Frames) -> pl.DataFrame:
    """One row per player on a play: pid, season, side, team, game_id, play_id, grp."""
    x = f.on.join(
        f.positions.select("gsis_id", "season", "grp", "grp_any"),
        on=["gsis_id", "season"],
        how="left",
    )
    return (
        x.with_columns(grp=pl.coalesce("grp", "grp_any"))
        .rename({"gsis_id": "pid"})
        .drop("grp_any", "position")
    )


def with_field(plays: pl.DataFrame, on: pl.DataFrame) -> pl.DataFrame:
    """The plays that have an on-field list: the only ones a rating may count, since its
    denominator is plays on the field."""
    return plays.join(
        on.select("game_id", "play_id").unique(), on=["game_id", "play_id"], how="semi"
    )


def meta(on: pl.DataFrame) -> pl.DataFrame:
    """Per player, season and side: plays on the field, group, main team."""
    return on.group_by(*KEYS).agg(
        n=pl.len(), grp=c("grp").first(), team=c("team").mode().sort().first()
    )


def centre(df: pl.DataFrame, col: str, by: Sequence[str] = ("season", "grp")) -> pl.DataFrame:
    return df.with_columns((c(col) - c(col).mean().over(*by)).alias(col))


# ---------------------------------------------------------------- the simple readers
def involvements(plays: pl.DataFrame) -> pl.DataFrame:
    """The plays each skill group is read on: (grp, pid, season, week, game_id, play_id, epa)."""
    db = c("qb_dropback").fill_null(0) == 1
    keys = ["season", "week", "game_id", "play_id", "epa"]
    parts = []
    for grp, who, mask in (
        ("QB", "passer_player_id", db),
        ("RB", "rusher_player_id", ~db),
        ("WR", "receiver_player_id", db),
        ("TE", "receiver_player_id", db),
    ):
        x = plays.filter(mask).select(
            *keys, *(["leverage"] if "leverage" in plays.columns else []), pid=who
        )
        parts.append(x.drop_nulls("pid").with_columns(grp=pl.lit(grp)))
    return pl.concat(parts)


# Two sets of touches (decision 0140). The WEEKLY FORECAST reads `involvements`, above, unchanged since
# version 1: a back is his runs, the passer has each dropback whole. The PLAYER VALUES read
# `value_involvements`. Don't feed the second to the forecast.
def value_involvements(
    plays: pl.DataFrame, m: pl.DataFrame, back_share: float = BACK_TARGET_SHARE
) -> pl.DataFrame:
    """`involvements` with a share `w` of each play, plus backs' targets: on a target to a back (his
    group that season is RB) the back counts `back_share` of the play and the passer 1 minus it."""
    backs = m.filter((c("side") == "o") & (c("grp") == "RB")).select(
        pid="pid", season="season", back=pl.lit(True)
    )
    keys = ["season", "week", "game_id", "play_id", "epa"]
    to_back = (
        plays.filter(c("qb_dropback").fill_null(0) == 1)
        .join(backs, left_on=["receiver_player_id", "season"], right_on=["pid", "season"])
        .select(*keys, pid="receiver_player_id")
    )
    passer = to_back.select("game_id", "play_id", grp=pl.lit("QB"), shared=pl.lit(1 - back_share))
    old = (
        involvements(plays)
        .join(passer, on=["game_id", "play_id", "grp"], how="left")
        .with_columns(w=c("shared").fill_null(1.0))
        .drop("shared")
    )
    new = to_back.with_columns(grp=pl.lit("RB"), w=pl.lit(float(back_share)))
    return pl.concat([old, new], how="diagonal_relaxed").select(old.columns)


def touch(
    plays: pl.DataFrame,
    m: pl.DataFrame,
    weight: str | None = None,
    counted: pl.DataFrame | None = None,
) -> pl.DataFrame:
    """EPA a touch over the group's 25th percentile, times touches, a play on the field. `weight`:
    weight each touch (I809's leverage). `counted`: the player values' touches
    (`value_involvements`), where a touch counts for its share `w`; the floor counts whole touches."""
    if counted is not None:
        x = counted.group_by("pid", "season", "grp").agg(
            k=pl.len(), kw=c("w").sum(), e=(c("epa") * c("w")).sum() / c("w").sum()
        )
        return _over_replacement(x, m, "kw")
    x = involvements(plays)
    if weight:
        w = c(weight).fill_null(1.0)
        e = (c("epa") * w).sum() / w.sum()
    else:
        e = c("epa").mean()
    x = x.group_by("pid", "season", "grp").agg(k=pl.len(), e=e)
    return _over_replacement(x, m, "k")


def _over_replacement(x: pl.DataFrame, m: pl.DataFrame, times: str) -> pl.DataFrame:
    x = x.join(m.filter(c("side") == "o"), on=["pid", "season", "grp"])
    repl = x.filter(c("k") >= FLOOR).group_by("season", "grp").agg(repl=c("e").quantile(REPL_Q))
    x = x.join(repl, on=["season", "grp"]).with_columns(rate=(c("e") - c("repl")) * c(times) / c("n"))
    return x.select(*KEYS, "rate")


# ---------------------------------------------------------------- the plus-minus
def plus_minus(
    plays: pl.DataFrame,
    on: pl.DataFrame,
    seasons: Sequence[int],
    y: str = "epa",
    offense_sign: float = 1.0,
    lam: float = LAM,
) -> pl.DataFrame:
    """Ridge plus-minus over the given seasons pooled: (pid, side, value, plays). `offense_sign`
    is 1 when more `y` is good for the offense (EPA) and -1 when it's bad (pressure)."""
    p = plays.filter(c("season").is_in(list(seasons)) & c(y).is_not_null()).select(
        "game_id", "play_id", y
    )
    p = p.with_row_index("i")
    o = on.filter(c("season").is_in(list(seasons))).join(
        p.select("game_id", "play_id", "i"), on=["game_id", "play_id"]
    )
    keys = (o["side"] + ":" + o["pid"]).to_numpy()
    cols, j = np.unique(keys, return_inverse=True)
    X = sp.csr_matrix((np.ones(len(j)), (o["i"].to_numpy(), j)), shape=(p.height, len(cols)))
    fit = Ridge(alpha=lam, solver="sparse_cg", tol=1e-6, max_iter=5000).fit(
        X, p[y].to_numpy().astype(float)
    )
    side = np.array([k[0] for k in cols])
    return pl.DataFrame(
        {
            "pid": [k[2:] for k in cols],
            "side": side,
            "value": np.where(side == "o", fit.coef_, -fit.coef_) * offense_sign,
            "plays": np.asarray(X.sum(axis=0)).ravel().astype(int),
        }
    )


def season_fits(
    plays: pl.DataFrame,
    on: pl.DataFrame,
    m: pl.DataFrame,
    seasons: Sequence[int],
    groups: Sequence[str],
    pooled: int = 1,
    note: Callable[[str], None] = lambda _: None,
    **kw,
) -> pl.DataFrame:
    """For each season, a plus-minus over it and the `pooled - 1` before; kept for `groups`."""
    first = min(plays["season"].unique().to_list())
    out = []
    for s in seasons:
        fit = plus_minus(plays, on, [t for t in range(s - pooled + 1, s + 1) if t >= first], **kw)
        x = fit.with_columns(season=pl.lit(s, pl.Int32)).join(
            m.filter(c("grp").is_in(list(groups))), on=["pid", "season", "side"]
        )
        out.append(x.select(*KEYS, rate="value"))
        note(f"plus-minus {'/'.join(groups)} {s}")
    return pl.concat(out)


def gate(plays, on, m, seasons, note=lambda _: None, weight: str | None = None) -> pl.DataFrame:
    """Gate WAR's reader per group, centred by season and group: (pid, season, side, g)."""
    parts = [
        touch(plays, m, weight).filter(c("season").is_in(list(seasons))),
        season_fits(plays, on, m, seasons, ONE_SEASON, 1, note),
        season_fits(plays, on, m, seasons, POOLED, 3, note),
    ]
    x = pl.concat(parts, how="vertical_relaxed").join(m, on=KEYS)
    return centre(x, "rate").select(*KEYS, g="rate")


def gate_raw(plays, on, m, seasons) -> pl.DataFrame:
    """The gate's rate before centring (for the board's points over replacement)."""
    plays = with_field(plays, on)
    parts = [
        touch(plays, m),
        season_fits(plays, on, m, seasons, ONE_SEASON, 1),
        season_fits(plays, on, m, seasons, POOLED, 3),
    ]
    return (
        pl.concat(parts, how="vertical_relaxed")
        .filter(c("season").is_in(list(seasons)))
        .join(m, on=KEYS)
    )


def value_halves(
    h: pl.DataFrame, counted: pl.DataFrame, m: pl.DataFrame, seasons, min_half: int = 30
) -> pl.DataFrame:
    """`halves` for the player values: the touch groups' halves recounted from `counted`."""
    x = (
        counted.filter(c("season").is_in(list(seasons)))
        .with_columns(half=(c("week") % 2).cast(pl.Int32))
        .group_by("grp", "pid", "season", "half")
        .agg(n=pl.len().cast(pl.Int64), v=(c("epa") * c("w")).sum() / c("w").sum())
        .join(m.filter(c("side") == "o").select("pid", "season", "grp"), on=["pid", "season", "grp"], how="semi")
        .filter(c("n") >= min_half)
        .select(h.columns)
    )
    return pl.concat([h.filter(~c("grp").is_in(list(TOUCH))), x], how="vertical_relaxed")


# ---------------------------------------------------------------- I820: rushers' hits or sacks
def hit_events(plays: pl.DataFrame) -> pl.DataFrame:
    """(game_id, play_id, pid): each rusher named on a hit or a sack."""
    cols = [
        "qb_hit_1_player_id",
        "qb_hit_2_player_id",
        "sack_player_id",
        "half_sack_1_player_id",
        "half_sack_2_player_id",
    ]
    db = plays.filter(c("qb_dropback").fill_null(0) == 1)
    return pl.concat([db.select("game_id", "play_id", pid=k).drop_nulls() for k in cols]).unique()


def pass_snaps(plays: pl.DataFrame, on: pl.DataFrame) -> pl.DataFrame:
    """One row per DL or LB on a dropback, with `h` 1 if he hit or sacked the QB."""
    db = plays.filter(c("qb_dropback").fill_null(0) == 1).select("game_id", "play_id")
    x = on.filter((c("side") == "d") & c("grp").is_in(list(RUSHERS))).join(
        db, on=["game_id", "play_id"]
    )
    return x.join(
        hit_events(plays).with_columns(h=pl.lit(1.0)), on=["game_id", "play_id", "pid"], how="left"
    ).with_columns(c("h").fill_null(0))


def hits(plays, on, seasons) -> pl.DataFrame:
    """I820: hits or sacks a pass snap for DL and LB, centred by season and group."""
    x = pass_snaps(plays, on).filter(c("season").is_in(list(seasons)))
    x = x.group_by(*KEYS).agg(rate=c("h").mean(), n=pl.len(), grp=c("grp").first())
    return centre(x, "rate").select(*KEYS, x="rate", n="n")


# ---------------------------------------------------------------- VOE's credited rate
def voe(f_voe: pl.DataFrame, m: pl.DataFrame, raw: bool = False) -> pl.DataFrame:
    """VOE's credited jobs (coverage included, as at the gate) a play on the field, centred."""
    h = f_voe.with_columns(
        tot=c("points") * c("chances"),
        side=pl.when(c("job").is_in(list(JOBS_O))).then(pl.lit("o")).otherwise(pl.lit("d")),
    )
    v = h.group_by("gsis_id", "season", "side").agg(own=c("tot").sum()).rename({"gsis_id": "pid"})
    x = m.join(v.with_columns(c("season").cast(pl.Int32)), on=KEYS, how="left").with_columns(
        v=c("own").fill_null(0) / c("n")
    )
    return x.select(*KEYS, "v", "n", "grp") if raw else centre(x, "v").select(*KEYS, "v")


# The play each of VOE's offense jobs is a chance on: job -> (play_type, the play's id column).
JOB_PLAYS = {
    "qb": ("pass", "passer_player_id"),
    "receiver": ("pass", "receiver_player_id"),
    "back": ("run", "rusher_player_id"),
}


def season_chances(f_voe: pl.DataFrame, plays: pl.DataFrame) -> pl.DataFrame:
    """`f_voe` with the offense jobs' `chances` counted from this season's plays. VOE saves them
    pooled over three seasons (at 1, 0.5 and 0.25), which is right for its rate and wrong as a
    count of plays. Defense jobs aren't pooled, so theirs stay."""
    now = pl.concat(
        [
            plays.filter((c("play_type") == kind) & c(who).is_not_null())
            .group_by(gsis_id=c(who), season=c("season").cast(pl.Int32))
            .agg(now=pl.len())
            .with_columns(job=pl.lit(job))
            for job, (kind, who) in JOB_PLAYS.items()
        ]
    )
    x = f_voe.with_columns(c("season").cast(pl.Int32)).join(
        now, on=["gsis_id", "season", "job"], how="left", maintain_order="left"
    )
    return x.with_columns(
        chances=pl.when(c("job").is_in(list(JOB_PLAYS)))
        .then(c("now").fill_null(0).cast(pl.Float64))
        .otherwise(c("chances"))
    ).drop("now")


# ---------------------------------------------------------------- the stabilization point
def halves(
    plays: pl.DataFrame, on: pl.DataFrame, m: pl.DataFrame, seasons, min_half: int = 30
) -> pl.DataFrame:
    """Each player-season's rate in odd and in even weeks: (grp, pid, season, half, n, v)."""
    weeks = plays.select("game_id", "play_id", "week")
    inv = (
        involvements(plays)
        .filter(c("season").is_in(list(seasons)))
        .with_columns(half=(c("week") % 2).cast(pl.Int32))
    )
    inv = inv.group_by("grp", "pid", "season", "half").agg(
        n=pl.len().cast(pl.Int64), v=c("epa").mean()
    )
    out = [
        inv.join(
            m.filter(c("side") == "o").select("pid", "season", "grp"),
            on=["pid", "season", "grp"],
            how="semi",
        )
    ]
    for half in (0, 1):
        for s in seasons:
            p = plays.filter((c("season") == s) & (c("week") % 2 == half))
            fit = plus_minus(
                p,
                on.join(p.select("game_id", "play_id"), on=["game_id", "play_id"], how="semi"),
                [s],
            )
            x = fit.with_columns(season=pl.lit(s, pl.Int32)).join(
                m.filter(c("grp").is_in([*ONE_SEASON, *POOLED])), on=KEYS
            )
            out.append(
                x.select(
                    "grp",
                    "pid",
                    "season",
                    half=pl.lit(half, pl.Int32),
                    n=c("plays").cast(pl.Int64),
                    v="value",
                )
            )
    # the hit reader's own K (DL and LB pass snaps), for in-season updating
    ps = (
        pass_snaps(plays, on)
        .filter(c("season").is_in(list(seasons)))
        .join(weeks, on=["game_id", "play_id"])
    )
    hh = ps.group_by("pid", "season", half=(c("week") % 2).cast(pl.Int32)).agg(
        n=pl.len().cast(pl.Int64), v=c("h").mean()
    )
    out.append(hh.select(grp=pl.lit("hits"), pid="pid", season="season", half="half", n="n", v="v"))
    return pl.concat(out, how="vertical_relaxed").filter(c("n") >= min_half)


def k_table(h: pl.DataFrame, seasons) -> pl.DataFrame:
    """(season, grp, k, r, pairs): K for season s from the split halves of seasons before it
    (the first season gets the second's). A half over n plays carries n / (n + K) of its
    difference, so K = n (1 - r) / r."""
    out = []
    first = min(h["season"].unique().to_list())
    for s in seasons:
        past = h.filter(c("season") < max(s, first + 1))
        a, b = past.filter(c("half") == 0).drop("half"), past.filter(c("half") == 1).drop("half")
        j = a.join(b, on=["grp", "pid", "season"], suffix="_b")
        for (g,), q in sorted(j.group_by("grp"), key=lambda kv: kv[0]):
            r = float(np.corrcoef(q["v"], q["v_b"])[0, 1]) if q.height > 20 else float("nan")
            n = float(((q["n"] + q["n_b"]) / 2).mean())
            r_ = min(max(r, 0.02), 0.98) if np.isfinite(r) else 0.02
            out.append(
                {
                    "season": s,
                    "grp": g,
                    "r": r,
                    "n_half": n,
                    "k": n * (1 - r_) / r_,
                    "pairs": q.height,
                }
            )
    return pl.DataFrame(out).with_columns(c("season").cast(pl.Int32))
