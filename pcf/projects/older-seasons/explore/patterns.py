"""The six patterns (METHOD.md, step 3), each read from a cell table and one lineup column, and
the comparison of two readings. Used by step3.py, plant.py and step4.py."""

from __future__ import annotations

import functools

import common as k
import numpy as np
import polars as pl

c = pl.col
SIDES = ("offense", "defense")
PATTERNS = {
    "P1": "personnel by team",
    "P2": "who plays together",
    "P3": "off after a big gain",
    "P4": "rotation by drive",
    "P5": "snaps by score",
    "P6": "on/off numbers",
}
SIGNED = ("P2", "P5", "P6")
UNIT = ["team", "season", "unit"]
B = 1000


@functools.lru_cache(maxsize=None)
def play_info(season: int) -> pl.DataFrame:
    pbp = k.raw(season)[0]
    return pbp.select(
        "game_id", c("play_id").cast(pl.Int64), "play_type", "yards_gained", "xpass",
        "score_differential", "rusher_player_id", "receiver_player_id",
        is_pass=c("pass").cast(pl.Float64),
    )  # fmt: skip


def cells_of(t: pl.DataFrame, col: str) -> pl.DataFrame:
    """The cells with `on` = the lineup column `col`, joined to the play's facts."""
    keep = ["game_id", "play_id", "side", "team", "gsis_id", "season", "n", "group", "full", "sd",
            "fixed_drive"]  # fmt: skip
    out = t.select(*keep, on=c(col).cast(pl.Int8))
    info = pl.concat([play_info(s) for s in sorted(out["season"].unique().to_list())])
    out = out.join(info, on=["game_id", "play_id"], how="left")
    lead = pl.when(c("side") == "offense").then(c("score_differential")).otherwise(
        -c("score_differential"))  # fmt: skip
    return out.with_columns(lead=lead).sort("game_id", "side", "team", "gsis_id", "n")


def p1(t: pl.DataFrame, side: str) -> pl.DataFrame:
    on = c("on") == 1
    per = t.group_by("game_id", "play_id", "team", "season").agg(
        **{g: (on & (c("group") == g)).sum() for g in ("RB", "TE", "WR", "DB")}
    )
    hit = ((c("RB") == 1) & (c("TE") == 1) & (c("WR") == 3)) if side == "offense" else c("DB") >= 5
    return per.group_by("team", "season").agg(value=hit.mean()).with_columns(unit=c("team"))


def p2(t: pl.DataFrame, side: str) -> pl.DataFrame:
    """Within-game correlation of two part-time teammates' being on, pooled over the season."""
    part = t.filter(~c("full")).sort("game_id", "team", "gsis_id", "n")
    rows = []
    for (game, team), d in part.group_by("game_id", "team", maintain_order=True):
        ids = d["gsis_id"].unique(maintain_order=True).to_list()
        plays, row = np.unique(d["n"].to_numpy(), return_inverse=True)
        col = d["gsis_id"].replace_strict(ids, range(len(ids)), return_dtype=pl.Int64).to_numpy()
        x = np.zeros((len(plays), len(ids)))
        x[row, col] = d["on"].to_numpy()
        n = len(plays)
        s = x.sum(0)
        cov = x.T @ x - np.outer(s, s) / n
        var = np.diag(cov)
        a, b = np.triu_indices(len(ids), 1)
        order = np.argsort(np.array(ids))
        rank = np.empty(len(ids), int)
        rank[order] = np.arange(len(ids))
        swap = rank[a] > rank[b]
        a, b = np.where(swap, b, a), np.where(swap, a, b)
        arr = np.array(ids)
        rows.append(pl.DataFrame({
            "team": team, "season": d["season"][0], "a": arr[a], "b": arr[b],
            "cov": cov[a, b], "va": var[a], "vb": var[b], "n": np.full(len(a), n),
        }))  # fmt: skip
    per = (
        pl.concat(rows)
        .group_by("team", "season", "a", "b")
        .agg(c("cov").sum(), c("va").sum(), c("vb").sum(), c("n").sum())
        .filter((c("n") >= 200) & (c("va") > 1e-9) & (c("vb") > 1e-9))
    )
    return per.select(
        "team", "season", unit=c("a") + "+" + c("b"), value=c("cov") / (c("va") * c("vb")).sqrt()
    )


def p3(t: pl.DataFrame, side: str) -> pl.DataFrame:
    big = t.filter(
        (c("on") == 1) & (c("yards_gained") >= 20) & c("play_type").is_in(["pass", "run"])
    )
    if side == "offense":
        big = big.filter(
            (c("gsis_id") == c("rusher_player_id")) | (c("gsis_id") == c("receiver_player_id"))
        )
    nxt = t.filter(c("sd")).select(
        "game_id", "team", "gsis_id", n=c("n") - 1, off=1 - c("on").cast(pl.Float64)
    )
    j = big.join(nxt, on=["game_id", "team", "gsis_id", "n"])
    return j.group_by("team", "season").agg(value=c("off").mean()).with_columns(unit=c("team"))


def p4(t: pl.DataFrame, side: str) -> pl.DataFrame:
    drive = ["game_id", "team", "fixed_drive"]
    snaps = t.select(*drive, "n").unique().group_by(drive).len().filter(c("len") >= 3)
    part = t.filter(~c("full")).join(snaps.select(drive), on=drive)
    per = part.group_by("team", "season", "gsis_id", "game_id", "fixed_drive").agg(
        on=c("on").max(), plays=pl.len()
    )
    per = per.group_by("team", "season", "gsis_id").agg(value=c("on").mean(), plays=c("plays").sum())
    return per.filter(c("plays") >= 100).select("team", "season", "value", unit=c("gsis_id"))


def p5(t: pl.DataFrame, side: str) -> pl.DataFrame:
    up, down = c("lead") >= 8, c("lead") <= -8
    per = t.group_by("team", "season", "gsis_id").agg(
        up=c("on").filter(up).mean(), nu=up.sum(), dn=c("on").filter(down).mean(), nd=down.sum()
    )
    per = per.filter((c("nu") >= 50) & (c("nd") >= 50))
    return per.select("team", "season", unit=c("gsis_id"), value=c("up") - c("dn"))


def p6(t: pl.DataFrame, side: str) -> pl.DataFrame:
    x = t.filter(c("play_type").is_in(["pass", "run"]) & c("xpass").is_not_null()).with_columns(
        proe=c("is_pass") - c("xpass")
    )
    on, off = c("on") == 1, c("on") == 0
    per = x.group_by("team", "season", "gsis_id").agg(
        a=c("proe").filter(on).mean(), na=on.sum(), b=c("proe").filter(off).mean(), nb=off.sum()
    )
    per = per.filter((c("na") >= 50) & (c("nb") >= 50))
    return per.select("team", "season", unit=c("gsis_id"), value=c("a") - c("b"))


FUNCS = {"P1": p1, "P2": p2, "P3": p3, "P4": p4, "P5": p5, "P6": p6}


def read(t: pl.DataFrame, col: str, only=None) -> dict[tuple[str, str], pl.DataFrame]:
    """{(pattern, side): units} from the lineup in `col`."""
    cells = cells_of(t, col)
    out = {}
    for side in SIDES:
        s = cells.filter(c("side") == side)
        for p, f in FUNCS.items():
            if only is None or (p, side) in only:
                out[(p, side)] = f(s, side).select(*UNIT, "value").drop_nulls().sort(UNIT)
    return out


def _stats(x: np.ndarray, y: np.ndarray) -> tuple[float, float, float]:
    """(r, SD ratio, mean ratio) of filled x against true y."""
    return (
        float(np.corrcoef(x, y)[0, 1]),
        float(x.std(ddof=1) / y.std(ddof=1)),
        float(x.mean() / y.mean()),
    )


def compare(filled: pl.DataFrame, true: pl.DataFrame) -> dict:
    """Filled against true on the units both have, with 95% intervals from resampled
    team-seasons."""
    j = filled.join(true, on=UNIT, suffix="_true").sort(UNIT)
    x, y = j["value"].to_numpy(), j["value_true"].to_numpy()
    r, sd, mean = _stats(x, y)
    keys = j.select(pl.struct("team", "season").rank("dense").cast(pl.Int64) - 1).to_series()
    keys = keys.to_numpy()
    groups = [np.where(keys == g)[0] for g in range(keys.max() + 1)]
    rng = np.random.default_rng(k.SEED)
    boots = np.array([
        _stats(x[i], y[i])
        for i in (np.concatenate([groups[g] for g in rng.integers(0, len(groups), len(groups))])
                  for _ in range(B))
    ])  # fmt: skip
    q = np.nanquantile(boots, [0.025, 0.975], axis=0)
    return {
        "units": len(x), "r": r, "sd_ratio": sd, "mean_ratio": mean, "r_ci": q[:, 0],
        "sd_ci": q[:, 1], "mean_ci": q[:, 2], "true_mean": float(y.mean()),
        "true_sd": float(y.std(ddof=1)),
    }  # fmt: skip


def size_ok(pattern: str, s: dict) -> bool:
    ok = 0.9 <= s["sd_ratio"] <= 1.1
    if pattern not in SIGNED:
        ok = ok and 0.9 <= s["mean_ratio"] <= 1.1
    return ok


def kept(pattern: str, s: dict) -> bool:
    return s["r"] >= 0.8 and size_ok(pattern, s)


def line(pattern: str, side: str, s: dict) -> str:
    mean = "      -     " if pattern in SIGNED else (
        f"{s['mean_ratio']:.2f} [{s['mean_ci'][0]:.2f},{s['mean_ci'][1]:.2f}]")  # fmt: skip
    return (
        f"{pattern} {side:8s} {PATTERNS[pattern]:22s} units {s['units']:5d}  "
        f"r {s['r']:.2f} [{s['r_ci'][0]:.2f},{s['r_ci'][1]:.2f}]  "
        f"spread x{s['sd_ratio']:.2f} [{s['sd_ci'][0]:.2f},{s['sd_ci'][1]:.2f}]  mean x{mean}  "
        f"(true mean {s['true_mean']:+.3f}, SD {s['true_sd']:.3f})"
    )
