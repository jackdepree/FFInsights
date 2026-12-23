"""Every measure (MEASURES.md), from the event table: one function for real and simulated games.

`epa_home` is our points-value of each play (home's side); `game_stats` gives one row per game;
`measures` turns any set of game rows into the five checks' 40 numbers; `h324_stats` gives the
per-game sums H324 needs."""

# ruff: noqa: E501
from __future__ import annotations

import numpy as np
import polars as pl
from data import DIST_BIN, FG, KNEEL, PASS, PEN, PUNT, RUN, SPIKE, TWO, XP

c = pl.col
ENDS = ("td", "fg", "missed", "punt", "turnover", "downs", "half")
CHECKS = {
    "Scores": ["total_mean", "total_sd", "margin_size", "by3", "by7", "blowout"],
    "Comebacks": [f"{w}_{k}" for w in ("half", "q4") for k in (3, 7, 10, 14, 17)],
    "Drives": [f"end_{e}" for e in ENDS] + ["drive_plays", "drive_minutes", "drives_game"],
    "Big plays and turnovers": [f"{w}_{m}" for w in ("big", "tov") for m in ("mean", "bunch", "none", "many")],
    "Late game": [f"{s}_{m}" for s in ("lead", "trail") for m in ("run", "nohuddle", "seconds")],
}


def epa_home(ev: pl.DataFrame, ep: np.ndarray) -> np.ndarray:
    """Points-value of every row from home's side: points scored, plus the value of the next state,
    less the value of this one. Rows of one game and half must be in order. The values add to the margin."""
    game = ev["sim"] if "sim" in ev.columns else ev["game_id"]
    gid = game.rank("dense").to_numpy().astype(np.int64)
    half = ev["half"].to_numpy()
    kind = ev["kind"].to_numpy().astype(np.int64)
    off = ev["off"].to_numpy().astype(np.int64)
    sign = 1 - 2 * off
    down = ev["down"].to_numpy().astype(np.int64)
    scrim = (kind <= 6) & (down >= 1)
    v = np.zeros(kind.size)
    v[scrim] = ep[down[scrim] - 1, DIST_BIN[np.clip(ev["togo"].to_numpy()[scrim], 0, 99)], (np.clip(ev["yl"].to_numpy()[scrim].astype(int), 1, 99) - 1) // 5]  # fmt: skip
    v[(kind == XP) | (kind == TWO)] = 1.0
    v = v * sign
    nxt = np.zeros(kind.size)
    same = (gid[1:] == gid[:-1]) & (half[1:] == half[:-1])
    nxt[:-1] = np.where(same, v[1:], 0.0)
    pts = (ev["pts_off"].to_numpy().astype(float) - ev["pts_def"].to_numpy()) * sign
    return pts + nxt - v


def _prep(ev: pl.DataFrame) -> pl.DataFrame:
    """The columns every aggregate needs, with `sim` the game's number (0..n-1)."""
    home_pts = pl.when(c("off") == 0).then(c("pts_off")).otherwise(c("pts_def")).cast(pl.Int32)
    away_pts = pl.when(c("off") == 0).then(c("pts_def")).otherwise(c("pts_off")).cast(pl.Int32)
    return ev.with_columns(hp=home_pts, ap=away_pts, scrim=(c("kind") <= 6) & (c("down") >= 1))


def game_stats(ev: pl.DataFrame) -> pl.DataFrame:
    """One row per game (`sim`), sorted by it."""
    ev = _prep(ev)
    margin = c("hp") - c("ap")
    q4 = ((c("half") == 2) & (c("clock") <= 900) & ~c("kind").is_in([XP, TWO])) | (c("half") == 3)
    ev = ev.with_columns(in_q4=q4.cum_max().over("sim"))
    g = ev.group_by("sim").agg(
        total=(c("hp") + c("ap")).sum(), margin=margin.sum(),
        half_margin=margin.filter(c("half") == 1).sum(), q4_margin=margin.filter(~c("in_q4")).sum(),
    )  # fmt: skip
    # drives
    d = ev.filter(c("scrim")).with_columns(
        start=((c("sim") != c("sim").shift(1)) | (c("half") != c("half").shift(1)) | (c("off") != c("off").shift(1))
               | ((c("pts_off").shift(1) > 0) | (c("pts_def").shift(1) > 0))).fill_null(True))  # fmt: skip
    d = d.with_columns(drive=c("start").cum_sum())
    dr = d.group_by("drive", maintain_order=True).agg(
        c("sim").first(), c("off").first(),
        last_kind=c("kind").last(), po=c("pts_off").last(), pd=c("pts_def").last(), flip=c("flip").last(), tov=c("tov").last(),
        plays=c("kind").is_in([RUN, PASS, KNEEL, SPIKE]).sum(), secs=c("dt").cast(pl.Int32).sum())  # fmt: skip
    end = (pl.when(c("po") == 6).then(pl.lit("td")).when(c("po") == 3).then(pl.lit("fg")).when(c("last_kind") == FG).then(pl.lit("missed"))
           .when(c("pd") == 2).then(pl.lit("safety")).when((c("pd") == 6) | ((c("tov") == 1) & (c("flip") == 1))).then(pl.lit("turnover"))
           .when((c("last_kind") == PUNT) & (c("flip") == 1)).then(pl.lit("punt")).when(c("flip") == 1).then(pl.lit("downs"))
           .otherwise(pl.lit("half")))  # fmt: skip
    dr = dr.with_columns(end=end)
    dg = dr.group_by("sim").agg(
        drives=pl.len(), plays=c("plays").sum(), secs=c("secs").sum(),
        *[(c("end") == e).sum().alias(f"end_{e}") for e in ENDS])  # fmt: skip
    # big plays and turnovers, per side (a punt's turnover is the receivers')
    b = ev.with_columns(
        big=c("kind").is_in([RUN, PASS]) & (c("yards") >= 20), lost=c("tov") == 1,
        loser=pl.when(c("kind") == PUNT).then(1 - c("off")).otherwise(c("off")))  # fmt: skip
    bg = b.group_by("sim").agg(
        big_h=(c("big") & (c("off") == 0)).sum(), big_a=(c("big") & (c("off") == 1)).sum(),
        tov_h=(c("lost") & (c("loser") == 0)).sum(), tov_a=(c("lost") & (c("loser") == 1)).sum())  # fmt: skip
    late = ev.filter(c("half") == 2, c("clock") <= 600, c("kind").is_in([RUN, PASS, KNEEL, SPIKE]))
    rp = c("kind").is_in([RUN, PASS])
    aggs = []
    for s, m in (("lead", c("sd") > 0), ("trail", c("sd") < 0)):
        aggs += [
            m.sum().alias(f"{s}_n"), (m & c("kind").is_in([RUN, KNEEL])).sum().alias(f"{s}_runs"), (m & rp).sum().alias(f"{s}_rp"),
            (m & rp & (c("no_huddle") == 1)).sum().alias(f"{s}_nh"), c("dt").cast(pl.Int32).filter(m & rp).sum().alias(f"{s}_used")]  # fmt: skip
    lg = late.group_by("sim").agg(aggs)
    return g.join(dg, on="sim", how="left").join(bg, on="sim").join(lg, on="sim", how="left").fill_null(0).sort("sim")


def measures(g: pl.DataFrame) -> dict[str, float]:
    """The 40 numbers of any set of game rows."""
    n = g.height
    col = {k: g[k].to_numpy().astype(float) for k in g.columns if k != "sim"}
    m, out = col["margin"], {}
    size = np.abs(m)
    out["total_mean"], out["total_sd"] = col["total"].mean(), col["total"].std()
    out["margin_size"] = size.mean()
    out["by3"], out["by7"], out["blowout"] = (size == 3).mean(), (size == 7).mean(), (size >= 17).mean()
    for w, lead in (("half", col["half_margin"]), ("q4", col["q4_margin"])):
        for k in (3, 7, 10, 14, 17):
            behind = np.abs(lead) >= k
            won = behind & (np.sign(m) == -np.sign(lead))
            out[f"{w}_{k}"] = won.sum() / max(behind.sum(), 1)
    drives = col["drives"].sum()
    for e in ENDS:
        out[f"end_{e}"] = col[f"end_{e}"].sum() / drives
    out["drive_plays"] = col["plays"].sum() / drives
    out["drive_minutes"] = col["secs"].sum() / drives / 60
    out["drives_game"] = drives / n
    for w, many in (("big", 6), ("tov", 3)):
        x = np.concatenate([col[f"{w}_h"], col[f"{w}_a"]])
        out[f"{w}_mean"], out[f"{w}_bunch"] = x.mean(), x.var() / x.mean()
        out[f"{w}_none"], out[f"{w}_many"] = (x == 0).mean(), (x >= many).mean()
    for s in ("lead", "trail"):
        out[f"{s}_run"] = col[f"{s}_runs"].sum() / col[f"{s}_n"].sum()
        out[f"{s}_nohuddle"] = col[f"{s}_nh"].sum() / col[f"{s}_rp"].sum()
        out[f"{s}_seconds"] = col[f"{s}_used"].sum() / col[f"{s}_rp"].sum()
    return out


# ---------------------------------------------------------------- the yardstick


def yardstick(real: dict[int, dict[str, float]], seasons: list[int]) -> dict:
    """sigma per measure and each check's threshold, from every pair of the given real seasons."""
    pairs = [(a, b) for i, a in enumerate(seasons) for b in seasons[i + 1 :]]
    sigma = {m: float(np.sqrt(np.mean([(real[a][m] - real[b][m]) ** 2 for a, b in pairs]))) for m in real[seasons[0]]}  # fmt: skip
    gaps = {k: np.array([distance(real[a], real[b], sigma, k) for a, b in pairs]) for k in CHECKS}
    return {"sigma": sigma, "threshold": {k: float(np.quantile(v, 0.95)) for k, v in gaps.items()},
            "median_gap": {k: float(np.median(v)) for k, v in gaps.items()}}  # fmt: skip


def distance(a: dict, b: dict, sigma: dict, check: str) -> float:
    return float(np.sqrt(np.mean([((a[m] - b[m]) / sigma[m]) ** 2 for m in CHECKS[check]])))


# ---------------------------------------------------------------- H324

SD_EDGES = (-9, -4, -1, 0, 3, 8)
NX = 1 + len(SD_EDGES) + 1 + 5  # the gap, seven margin bins, five quarters


def h324_stats(ev: pl.DataFrame, gap: np.ndarray, ep: np.ndarray):
    """Per game: odd and even drives' sums for each side (n, sum of points-value, sum of the regressors),
    the regression's cross products, and the five biggest plays each way. `gap` is by `sim`."""
    ev = _prep(ev).with_columns(epa=pl.Series(epa_home(ev, ep)))
    n = gap.size
    big = ev.group_by("sim").agg(home5=c("epa").top_k(5).sum(), away5=(-c("epa")).top_k(5).sum()).sort("sim")
    d = ev.filter(c("scrim")).with_columns(
        start=((c("sim") != c("sim").shift(1)) | (c("half") != c("half").shift(1)) | (c("off") != c("off").shift(1))
               | ((c("pts_off").shift(1) > 0) | (c("pts_def").shift(1) > 0))).fill_null(True))  # fmt: skip
    d = d.with_columns(drive=c("start").cum_sum())
    num = d.filter(c("start")).select("drive", number=pl.int_range(pl.len()).over("sim", "off"))
    p = d.join(num, on="drive", how="left", maintain_order="left").filter(c("kind").is_in([RUN, PASS, PEN]))
    sim = p["sim"].to_numpy().astype(np.int64)
    off = p["off"].to_numpy().astype(np.int64)
    parity = p["number"].to_numpy().astype(np.int64) % 2  # 0 is a side's 1st, 3rd, ... drive
    y = p["epa"].to_numpy() * (1 - 2 * off)
    half, clock = p["half"].to_numpy(), p["clock"].to_numpy()
    q = np.where(half == 3, 4, (half - 1) * 2 + (clock <= 900))
    x = np.zeros((y.size, NX))
    x[:, 0] = gap[sim] * (1 - 2 * off)
    x[np.arange(y.size), 1 + np.searchsorted(SD_EDGES, p["sd"].to_numpy())] = 1
    x[np.arange(y.size), 1 + len(SD_EDGES) + 1 + q] = 1
    cell = sim * 4 + off * 2 + parity
    cnt = np.bincount(cell, minlength=n * 4).astype(float).reshape(n, 2, 2)
    sy = np.bincount(cell, weights=y, minlength=n * 4).reshape(n, 2, 2)
    sx = np.stack([np.bincount(cell, weights=x[:, j], minlength=n * 4) for j in range(NX)], 1).reshape(n, 2, 2, NX)
    return {"cnt": cnt, "sy": sy, "sx": sx, "xtx": x.T @ x, "xty": x.T @ y,
            "home5": big["home5"].to_numpy(), "away5": big["away5"].to_numpy()}  # fmt: skip


def edges(st: dict, beta: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Each game's home edge in the odd drives and the even drives: home's mean residual less away's.
    NaN where a side has no play in that half of its drives."""
    if beta is None:
        beta = np.linalg.lstsq(st["xtx"], st["xty"], rcond=None)[0]
    with np.errstate(invalid="ignore", divide="ignore"):
        res = (st["sy"] - st["sx"] @ beta) / st["cnt"]
    e = res[:, 0] - res[:, 1]
    return e[:, 0], e[:, 1]
