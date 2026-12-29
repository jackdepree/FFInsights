# ruff: noqa: E501
"""The deciding numbers rebuilt from the raw tables, with no code shared with the other scripts.

No model: two passer-team-seasons that share **only** one owner go together only through that owner,
so the average product of their sack rates (less the league's) is that owner's lasting spread.
Situation is taken out with plain cell means (down, distance band, shotgun, season).
"""

from __future__ import annotations

import unicodedata

import numpy as np
import polars as pl

from pcf.config import get_config

c = pl.col
ROOT = get_config().zone("interim")
TAB = ROOT.parent / "tables" / "play"


def read(table, season, cols):
    f = next((TAB / table / f"season={season}").glob("*.parquet"))
    return pl.read_parquet(f, columns=cols).with_columns(c("play_id").cast(pl.Int64))


def load() -> pl.DataFrame:
    parts = []
    for s in range(2016, 2025):
        p = read("pbp", s, ["game_id", "play_id", "season_type", "posteam", "qb_dropback", "qb_spike", "qb_kneel",
                            "two_point_attempt", "sack", "shotgun", "passer_player_id", "rusher_player_id", "down", "ydstogo"])  # fmt: skip
        p = p.filter((c("season_type") == "REG") & (c("qb_dropback") == 1) & (c("qb_spike") != 1) & (c("qb_kneel") != 1)
                     & (c("two_point_attempt").fill_null(0) != 1)).with_columns(season=pl.lit(s))  # fmt: skip
        parts.append(p.with_columns(qb=pl.coalesce("passer_player_id", "rusher_player_id"),
                                    team=c("posteam").replace({"OAK": "LV", "SD": "LAC", "STL": "LA"})))  # fmt: skip
    d = pl.concat(parts, how="vertical_relaxed").drop_nulls("qb")
    cell = ["season", "shotgun", "down", "far"]
    d = d.with_columns(far=c("ydstogo").clip(0, 20) // 3)
    return d.with_columns(r=(c("sack") - c("sack").mean().over(cell)) * 100)


def owners(d: pl.DataFrame) -> pl.DataFrame:
    lines = pl.read_parquet(ROOT / "line_play_build" / "play_lines.parquet").with_columns(c("play_id").cast(pl.Int64))
    use = lines.join(d.select("game_id", "play_id", "season", "team").rename({"team": "t"}), on=["game_id", "play_id"])
    five: dict = {}
    for row in use.explode("ids").group_by("t", "season_right" if "season_right" in use.columns else "season", "ids").len().iter_rows():
        five.setdefault((row[0], row[1]), []).append((-row[3], row[2]))
    unit, n = {}, 0
    for team, s in sorted(five):
        now = {i for _, i in sorted(five[(team, s)])[:5]}
        before = {i for _, i in sorted(five.get((team, s - 1), []))[:5]}
        if len(now & before) < 3:
            n += 1
        unit[(team, s)] = n
    co = pl.read_parquet(ROOT / "coordinators" / "coordinators.parquet").filter(c("season") <= 2024)
    call = {}
    for r in co.iter_rows(named=True):
        name = unicodedata.normalize("NFKD", r["oc_open"] or r["hc_open"] or "?").encode("ascii", "ignore").decode()
        call[({"OAK": "LV", "SD": "LAC", "STL": "LA"}.get(r["team"], r["team"]), r["season"])] = name.lower().replace(".", "").strip()
    g = d.group_by("qb", "team", "season").agg(y=c("r").mean(), n=pl.len()).sort("qb", "team", "season")
    keys = list(zip(g["team"], g["season"], strict=True))
    return g.with_columns(line=pl.Series([unit[k] for k in keys]), caller=pl.Series([call[k] for k in keys]))


def pair_spreads(g: pl.DataFrame, rng=None, boot: int = 500) -> dict:
    """For each owner: the weighted mean product of rates over pairs that share only it (different
    seasons). Range: resample that owner."""
    y, n, season = g["y"].to_numpy(), g["n"].to_numpy().astype(float), g["season"].to_numpy()
    ids = {k: np.unique(g[k].to_numpy().astype(str), return_inverse=True)[1] for k in ("qb", "line", "caller")}
    same = {k: v[:, None] == v[None, :] for k, v in ids.items()}
    w = np.minimum(n[:, None], 300) * np.minimum(n[None, :], 300)
    later = season[:, None] < season[None, :]
    out = {}
    for k in ids:
        only = same[k] & later
        for other in ids:
            if other != k:
                only &= ~same[other]
        i, j = np.nonzero(only)
        v, wt, who = y[i] * y[j], w[i, j], ids[k][i]
        m = ids[k].max() + 1
        num, den = np.bincount(who, weights=v * wt, minlength=m), np.bincount(who, weights=wt, minlength=m)
        rng = np.random.default_rng(5)
        draws = []
        for _ in range(boot):
            x = rng.integers(0, m, m)
            draws.append(num[x].sum() / max(den[x].sum(), 1))
        out[k] = {"draws": np.maximum(draws, 0), "pairs": len(i), "spread": float(num.sum() / den.sum()), "range_80": np.quantile(draws, [0.1, 0.9]).tolist()}
    return out


if __name__ == "__main__":
    d = load()
    print("dropbacks", d.height, "sacks", int(d["sack"].sum()))
    spreads = pair_spreads(owners(d))
    for name, v in spreads.items():
        print(name, {k: x for k, x in v.items() if k != "draws"})
    # the quarterback's share; each owner resampled on its own, so the range is rough
    a = np.array([spreads[k]["draws"] for k in ("qb", "line", "caller")])
    point = np.array([max(spreads[k]["spread"], 0) for k in ("qb", "line", "caller")])
    print("passer's share", round(float(point[0] / point.sum()), 3), "80%", np.quantile(a[0] / a.sum(0), [0.1, 0.9]).round(3).tolist())
    s = pl.concat([read("ftn", y, ["game_id", "play_id", "is_qb_fault_sack"]) for y in (2022, 2023, 2024)])
    f = d.filter((c("season") >= 2022) & (c("sack") == 1)).join(s, on=["game_id", "play_id"])
    print("H418:", f.height, "sacks,", int(f["is_qb_fault_sack"].sum()), "charted the passer's,", round(float(f["is_qb_fault_sack"].mean()), 4))
    print(f.group_by("season").agg(share=c("is_qb_fault_sack").mean()).sort("season"))
