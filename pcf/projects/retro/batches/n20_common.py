"""N20 shared harness: roles-archetypes v2's space, walk-forward, with and without new columns.

Run from pcf/ with PYTHONPATH=src and PCF_DATA_DIR pointing at the main data folder (read only:
v2's caches are copied into this worktree first). Seasons 2016-2024; the 2025 vault is never read.
"""

# ruff: noqa: E501, E702, E731, I001, N806
from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource
from pcf.experts.roles_archetypes_v2 import data as D
from pcf.experts.roles_archetypes_v2 import embed as E

c = pl.col
HERE = Path(__file__).resolve().parent
LOCAL = Path(__file__).resolve().parents[3] / "data" / "interim" / "n20"
TEST, EARLIER = (2021, 2022, 2023, 2024), (2018, 2019, 2020)
ALPHA = 10.0  # ridge on standardised inputs, fixed for both arms
PASSCATCH = ["WR", "TE", "RB"]
OFF_POS, DEF_POS = PASSCATCH, ["DL", "LB", "CB", "S"]


def _local_cache() -> None:
    """Copy v2's caches here and point the package at the copy, so nothing writes to the main data."""
    dst = LOCAL / "roles_v2"
    if not dst.exists():
        shutil.copytree(get_config().zone("interim") / "roles_v2", dst)
    D.cache_dir = lambda: dst


# ------------------------------------------------------------------ the new sums
def extra_games(season: int) -> pl.DataFrame:
    """Per player-game sums the new columns need, plus NGS separation."""
    f = LOCAL / f"extra_{season}.parquet"
    if f.exists():
        return pl.read_parquet(f)
    v = Gateway(TableSource(seasons=[season])).view(
        END_OF_TIME, "retrospective", {"play": ("pbp", "participation"), "player_game": ("roster", "ngs")}
    )
    j = v.table("play", seasons=[season]).filter(
        (c("season_type") == "REG") & c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0)
    )
    f64 = pl.Float64
    mz = c("defense_man_zone_type")
    db = (c("qb_dropback") == 1).fill_null(False)
    j = j.with_columns(
        gun=(c("shotgun") == 1).fill_null(False).cast(f64),
        man=(db & (mz == "MAN_COVERAGE")).fill_null(False).cast(f64),
        mzn=(db & mz.is_in(["MAN_COVERAGE", "ZONE_COVERAGE"])).fill_null(False).cast(f64),
    )
    keys = ["gsis_id", "game_id"]
    ids = lambda col: c(col).str.split(";")
    off = j.select("game_id", "gun", gsis_id=ids("offense_players")).explode("gsis_id")
    off = off.filter(c("gsis_id") != "").group_by(keys).agg(off_snaps=pl.len().cast(f64), gun_snaps=c("gun").sum())
    deff = j.select("game_id", "man", "mzn", gsis_id=ids("defense_players")).explode("gsis_id")
    deff = deff.filter(c("gsis_id") != "").group_by(keys).agg(man_db=c("man").sum(), mz_db=c("mzn").sum())
    routed = j.filter(
        (c("pass_attempt") == 1) & (c("sack") == 0) & c("receiver_player_id").is_not_null() & (c("route").fill_null("") != "")
    ).select("game_id", gsis_id="receiver_player_id", screen=(c("route") == "SCREEN").cast(f64))
    tg = routed.group_by(keys).agg(tgt_rt=pl.len().cast(f64), screens=c("screen").sum())
    road = c("defteam") != c("game_id").str.split("_").list.get(3)
    tk = pl.concat(
        [
            j.filter(c(col).is_not_null() & road).select(
                "game_id", gsis_id=c(col), ast=pl.lit(0.0 if col.startswith("solo") else 1.0)
            )
            for col in D.TACKLES
        ]
    ).group_by(keys).agg(rd_tk=pl.len().cast(f64), rd_ast=c("ast").sum())
    pg = v.table("player_game", seasons=[season])
    ngs = pg.select("gsis_id", "game_id", sep="ngs_rec_avg_separation", ngs_n=c("ngs_rec_targets").cast(f64))
    ngs = ngs.filter(c("sep").is_not_null() & (c("ngs_n") > 0)).with_columns(sep_sum=c("sep") * c("ngs_n")).drop("sep")
    out = off
    for t in (deff, tg, tk, ngs):
        out = out.join(t, on=keys, how="full", coalesce=True)
    out = out.with_columns(season=pl.lit(season, pl.Int32))
    LOCAL.mkdir(parents=True, exist_ok=True)
    out.write_parquet(f)
    return out


SUMS = ["off_snaps", "gun_snaps", "man_db", "mz_db", "tgt_rt", "screens", "rd_tk", "rd_ast", "sep_sum", "ngs_n"]
# name: (numerator, denominator and exposure count, half-weight)
LEFTOVERS = {
    "screen share": ("screens", "tgt_rt", 10.0),
    "road assisted share": ("rd_ast", "rd_tk", 10.0),
    "man share": ("man_db", "mz_db", 20.0),
    "shotgun share": ("gun_snaps", "off_snaps", 20.0),
}
SEP_COLS = ["separation above average", "separation below average"]
SEP_K = 10.0


def load() -> pl.DataFrame:
    """v2's season frame (29 rates) with the new sums, the leftover rates and the usage targets."""
    _local_cache()
    s, _ = D.frames()
    games, _ = D.build()
    x = pl.concat([extra_games(y) for y in D.SEASONS], how="diagonal_relaxed")
    # only games v2 counts (regular season, his snaps)
    x = x.join(games.select("gsis_id", "game_id"), on=["gsis_id", "game_id"], how="semi")
    x = x.group_by("gsis_id", "season").agg(*[c(k).sum().fill_null(0.0) for k in SUMS])
    # v2's frame holds rates under the sums' names, so the usage targets come from the raw game sums
    raw = games.group_by("gsis_id", "season").agg(
        *[c(k).sum().cast(pl.Float64).alias(f"n_{k}") for k in ("targets", "db_snaps", "carries", "run_snaps", "pass_tk", "pressure", "r_air", "rec_yds")]
    )
    s = s.join(x, on=["gsis_id", "season"], how="left").join(raw, on=["gsis_id", "season"], how="left")
    s = s.with_columns(*[c(k).fill_null(0.0) for k in SUMS])
    for name, (num, den, k) in LEFTOVERS.items():
        e = c(den) / (c(den) + k)
        s = s.with_columns((pl.when(c(den) > 0).then(c(num) / c(den)).otherwise(0.0) * e).alias(name), e.alias(f"e_{name}"))
    div = lambda a, b: pl.when(c(b) > 0).then(c(a) / c(b))
    return s.with_columns(
        u_tgt=div("n_targets", "n_db_snaps"),
        u_carry=div("n_carries", "n_run_snaps"),
        u_passtk=div("n_pass_tk", "n_db_snaps"),
        u_press=div("n_pressure", "n_db_snaps"),
        u_depth=div("n_r_air", "n_targets"),
        u_screen=div("screens", "tgt_rt"),
        u_yds=div("n_rec_yds", "n_db_snaps"),
    ).sort("gsis_id", "season")


def with_separation(s: pl.DataFrame, upto: int) -> pl.DataFrame:
    """The two separation columns, the average taken over seasons through `upto` only."""
    f = s.filter(c("season") <= upto)
    mean = f["sep_sum"].sum() / f["ngs_n"].sum()
    dev = pl.when(c("ngs_n") > 0).then(c("sep_sum") / c("ngs_n") - mean).otherwise(0.0)
    e = c("ngs_n") / (c("ngs_n") + SEP_K)
    return s.with_columns(
        (dev.clip(0, None) * e).alias(SEP_COLS[0]),
        ((-dev).clip(0, None) * e).alias(SEP_COLS[1]),
        *[e.alias(f"e_{k}") for k in SEP_COLS],
    )


def shuffled(s: pl.DataFrame, groups: list[list[str]], seed: int) -> pl.DataFrame:
    """Each group of columns (moved together) goes to another player of the same season and position."""
    rng = np.random.default_rng(seed)
    key = (s["season"].cast(pl.Utf8) + s["pos"]).to_numpy()
    out = []
    for cols in groups:
        order = np.arange(s.height)
        for g in np.unique(key):
            idx = np.flatnonzero(key == g)
            order[idx] = idx[rng.permutation(len(idx))]
        out += [pl.Series(k, s[k].to_numpy()[order]) for k in cols]
    return s.with_columns(out)


# ------------------------------------------------------------------ the space, walk-forward
def codes(s: pl.DataFrame, names: list[str], T: int) -> pl.DataFrame:
    """PCA and gate fit on seasons before T, placing those seasons: v0-v7 and a0-a7 per row.

    A man/zone column enters only if half the fit seasons have the data (participation: 2018 on)."""
    f = s.filter(c("season") < T)
    if np.mean([y >= 2018 for y in range(2016, T)]) < 0.5:
        names = [n for n in names if n != "man share"]
    X = f.select(names).to_numpy()
    Ex = f.select([f"e_{n}" for n in names]).to_numpy()
    sc = E.Scale(X)
    placed = E.freeze(E.fit_pca(sc(X)), sc, sc(X), Ex)
    _, A, V = placed.place(X, Ex)
    cols = [pl.Series(f"v{k}", V[:, k]) for k in range(E.K)] + [pl.Series(f"a{k}", A[:, k]) for k in range(E.K)]
    return f.select("gsis_id", "season").with_columns(cols)


CODE_COLS = [f"v{k}" for k in range(E.K)] + [f"a{k}" for k in range(E.K)]
POSITIONS = sorted(set(D.COARSE.values()))


def pairs(s: pl.DataFrame, target: str, positions: list[str], need: pl.Expr | None, extra: list[str]) -> pl.DataFrame:
    """Season S rows beside season S+1's target. `extra` are more columns of season S to hold fixed."""
    a = s.filter(c("pos").is_in(positions))
    if need is not None:
        a = a.filter(need)
    b = s if need is None else s.filter(need)
    nx = b.select("gsis_id", season=c("season") - 1, y=c(target), team_n=c("team"))
    p = a.select("gsis_id", "season", "team", "pos", own=c(target), *extra).join(nx, on=["gsis_id", "season"])
    p = p.drop_nulls(["own", "y", *extra])
    return p.with_columns(moved=c("team") != c("team_n"), t=c("season") + 1)


def team_rate(s: pl.DataFrame, num: str, den: str) -> pl.DataFrame:
    """The team's pass-catchers' rate in season S, less the season's average (known before S+1)."""
    g = s.filter(c("pos").is_in(PASSCATCH)).group_by("team", "season").agg(tr=c(num).sum() / c(den).sum())
    return g.with_columns(tr=c("tr") - c("tr").mean().over("season"))


def ridge(Xtr: np.ndarray, y: np.ndarray, Xte: np.ndarray) -> np.ndarray:
    mu, sd = Xtr.mean(0), Xtr.std(0)
    sd = np.where(sd > 1e-9, sd, 1.0)
    A, B = (Xtr - mu) / sd, (Xte - mu) / sd
    w = np.linalg.solve(A.T @ A + ALPHA * np.eye(A.shape[1]), A.T @ (y - y.mean()))
    return y.mean() + B @ w


def design(p: pl.DataFrame, fixed: list[str]) -> np.ndarray:
    onehot = np.column_stack([(p["pos"] == q).to_numpy().astype(float) for q in POSITIONS])
    return np.column_stack([onehot, p.select(["own", *fixed, *CODE_COLS]).to_numpy()])


class Target:
    """One next-season target: its pairs and what is held fixed beside the space's codes."""

    def __init__(self, name, pairs_, fixed, movers):
        self.name, self.p, self.fixed, self.movers = name, pairs_, fixed, movers


def usage_targets(s: pl.DataFrame) -> list[Target]:
    """v1's approved no-noise target: next season's per-snap rates, against position and his own."""
    return [
        Target("targets a pass snap", pairs(s, "u_tgt", OFF_POS, None, []), [], False),
        Target("carries a run snap", pairs(s, "u_carry", OFF_POS, None, []), [], False),
        Target("pass tackles a pass snap", pairs(s, "u_passtk", DEF_POS, None, []), [], False),
        Target("pressures a pass snap", pairs(s, "u_press", DEF_POS, None, []), [], False),
    ]


def mover_targets(s: pl.DataFrame, depth: bool = False) -> list[Target]:
    """R2's target: a mover's depth, screen share and targets a dropback on his new team (30+
    targets), beside his own last season and the new team's rate. `depth` also holds his depth."""
    out = []
    for name, col, num, den, need in (
        ("depth of target", "u_depth", "n_r_air", "n_targets", c("n_targets") >= 30),
        ("screen share", "u_screen", "screens", "tgt_rt", c("tgt_rt") >= 30),
        ("targets a dropback", "u_tgt", "n_targets", "n_db_snaps", c("n_targets") >= 30),
    ):
        extra = ["u_depth"] if depth and col != "u_depth" else []
        p = pairs(s, col, PASSCATCH, need, extra)
        p = p.join(team_rate(s, num, den).rename({"team": "team_n"}), on=["team_n", "season"], how="left")
        out.append(Target(name, p.with_columns(tr=c("tr").fill_null(0.0)).sort("gsis_id", "season"), ["tr", *extra], True))
    return out


def yard_target(s: pl.DataFrame, movers: bool = True) -> list[Target]:
    """Movers' next-season receiving yards a dropback on the field, beside his own yards and depth."""
    p = pairs(s, "u_yds", PASSCATCH, None, ["u_depth", "n_targets"]).filter(c("n_targets") >= 30)
    p = p.join(team_rate(s, "n_r_air", "n_db_snaps").rename({"team": "team_n"}), on=["team_n", "season"], how="left")
    return [Target("receiving yards a dropback", p.with_columns(tr=c("tr").fill_null(0.0)).sort("gsis_id", "season"), ["tr", "u_depth"], movers)]


# ------------------------------------------------------------------ scoring
def errors(s: pl.DataFrame, names: list[str], targets: list[Target], years, sep: bool = False) -> pl.DataFrame:
    """Squared errors (over the target's training variance) for one space, one row per scored pair."""
    out = []
    for T in years:
        sT = with_separation(s, T - 1) if sep else s
        z = codes(sT, names, T)
        for tg in targets:
            p = tg.p.join(z, on=["gsis_id", "season"], how="inner", maintain_order="left")
            tr, te = p.filter(c("t") < T), p.filter(c("t") == T)
            if tg.movers:
                te = te.filter(c("moved"))
            if not tr.height or not te.height:
                continue
            y = tr["y"].to_numpy()
            pred = ridge(design(tr, tg.fixed), y, design(te, tg.fixed))
            err = (te["y"].to_numpy() - pred) ** 2 / y.var()
            out.append(te.select("gsis_id", "t", target=pl.lit(tg.name)).with_columns(e=pl.Series(err)))
    return pl.concat(out)


def gain(base: pl.DataFrame, new: pl.DataFrame, draws: int = 2000) -> dict:
    """The share of the base arm's squared error the new arm removes, players resampled (90%)."""
    d = base.join(new.rename({"e": "e2"}), on=["gsis_id", "t", "target"])
    assert d.height == base.height == new.height
    u, inv = np.unique(d["gsis_id"].to_numpy(), return_inverse=True)
    a = np.bincount(inv, weights=d["e"].to_numpy(), minlength=len(u))
    b = np.bincount(inv, weights=d["e2"].to_numpy(), minlength=len(u))
    out = {"gain": 1 - b.sum() / a.sum(), "n": d.height, "players": len(u)}
    if draws:
        w = np.random.default_rng(0).multinomial(len(u), np.full(len(u), 1 / len(u)), size=draws)
        out["lo"], out["hi"] = np.quantile(1 - (w @ b) / (w @ a), [0.05, 0.95])
    return out


def fmt(g: dict) -> str:
    return f"{100 * g['gain']:+.2f}% (90% {100 * g['lo']:+.2f} to {100 * g['hi']:+.2f}; {g['n']} rows, {g['players']} players)"


def plant(s: pl.DataFrame, tg: Target, column: str, size: float, seed: int = 0, sep: bool = False) -> Target:
    """A target with a known effect of `column` (season S) and no real link to any new column:
    a ridge on the shipped columns' codes, its residuals shuffled, plus the planted part (`size`
    of the residual variance, orthogonal to the shipped inputs)."""
    rng = np.random.default_rng(seed)
    sT = with_separation(s, 2024) if sep else s
    z = codes(sT, D.RN, 2025).join(sT.select("gsis_id", "season", col=c(column)), on=["gsis_id", "season"])
    p = tg.p.join(z, on=["gsis_id", "season"], how="inner", maintain_order="left")
    X, y = design(p, tg.fixed), p["y"].to_numpy()
    fit = ridge(X, y, X)
    res = y - fit
    zc = p["col"].to_numpy()
    zc = zc - ridge(X, zc, X)
    add = zc / zc.std() * np.sqrt(size) * res.std()
    y2 = fit + rng.permutation(res) + add
    return Target(tg.name, p.drop(*CODE_COLS, "col").with_columns(y=pl.Series(y2)), tg.fixed, tg.movers)
