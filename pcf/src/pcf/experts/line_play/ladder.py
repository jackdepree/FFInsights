"""line-play's ladder (BRIEF.md, "The ladder"; decision 0064, calls 19-30).

**The features**, each known before the row's kickoff:
- `m_sh`: the line's sacks-and-hits over expected over its previous 8 games (opponent-adjusted),
  pulled toward 0 by k dropbacks; k from `stabilize.components` on team-seasons of the seasons
  before the row's (`k_through(t - 1)`).
- `m_pf`: the same for PFR's weekly pressures (its previous 8 *known* games), 2018 on.
- `m_yb`: the same for PFR's yards before contact a carry (run blocking), 2018 on.
- `prior_p` (rung 2): last completed season's retrospective rating, its pressure over expected
  (participation) a dropback pulled by its own k; `prior_yb` for runs.
- `five_pm`, `l5` (rung 3): the expected five's mean plus-minus from last season (0 for a lineman
  with none) and log(1 + their snaps together).
- `qb_pm` (I300): the starter's own part of the pressure, last season's ridge.
- `e_sh_<h>` (I301): a decaying sum of every earlier game, half-life h games.

**The rungs** are walk-forward weighted least squares with an intercept (rung 0 is the intercept
alone: the league average of the target over earlier seasons). Gains are shares of the weighted
squared error, with 90% intervals resampling team-seasons. A rung ships if it clears the one below
it (its interval above 0); a tie goes to the simpler rung (rule k).
"""

# ruff: noqa: E501

from __future__ import annotations

import csv

import numpy as np
import polars as pl

from pcf.experts.line_play import common as K
from pcf.experts.line_play import frame as F
from pcf.experts.line_play import ridge as RG
from pcf.validation import stabilize as st

c = pl.col
TEST = tuple(range(2018, 2025))
TEST_RUN = tuple(range(2019, 2025))
EARLIER = tuple(range(2008, 2016))
HALF_LIVES = (4.0, 8.0, 16.0, 32.0)
RATES = {
    "sh": ("sh_adj", "n"),
    "pf": ("pf_adj", "pf_n"),
    "yb": ("yb_adj", "car"),
    "poe": ("poe_sum", "pn"),
}
GAINS: list[dict] = []


def k_through(g: pl.DataFrame, rate: str) -> dict[int, float]:
    """k for a rate, fit on team-seasons up to and including each season."""
    num, den = RATES[rate]
    s, games = F.season_rows(g, num, den)
    if rate == "sh":  # 2006 has no last-season cells (its residuals are empty): burn-in
        s, games = s.filter(c("season") > F.D.FIRST), games.filter(c("season") > F.D.FIRST)
    out = {}
    for t in sorted(s["season"].unique().to_list()):
        rows = s.filter(c("season") <= t)
        gg = games.filter(c("season") <= t)
        if rows.height < 20:
            continue
        s2, t2 = st.components(rows, gg, key=("team", "season"))
        out[int(t)] = st.k_of(s2, t2)
    return out


def _ewm(g: pl.DataFrame, x: str, n: str, h: float) -> tuple[np.ndarray, np.ndarray]:
    """Decaying sums over every earlier game of the team (all known before the next kickoff)."""
    lam = 0.5 ** (1 / h)
    gs = g.select("team", x, n).with_row_index("r")
    sx, sn = np.zeros(g.height), np.zeros(g.height)
    for _, part in gs.group_by("team"):
        r, xv, nv = part["r"].to_numpy(), np.nan_to_num(part[x].to_numpy()), part[n].to_numpy()
        ax = an = 0.0
        for i, j in enumerate(r):
            sx[j], sn[j] = ax, an
            ax, an = lam * ax + xv[i], lam * an + nv[i]
    return sx, sn


def features(refresh: bool = False) -> pl.DataFrame:
    path = F.D.cache_dir() / "features.parquet"
    if path.exists() and not refresh:
        return pl.read_parquet(path)
    g = F.team_games().sort("kickoff", "team").with_columns(poe_sum=c("poe") * c("pn"))
    ks = {r: k_through(g, r) for r in RATES}
    # k for season t is fit through t - 1; a source's first season borrows its own (call 20)
    kk = {r: c("season").map_elements(lambda t, r=r: ks[r].get(int(t) - 1, ks[r].get(int(t), float("nan")) if int(t) == min(ks[r]) else float("nan")),
                                     return_dtype=pl.Float64) for r in RATES}  # fmt: skip
    g = g.with_columns(k_sh=kk["sh"], k_pf=kk["pf"], k_yb=kk["yb"], k_poe=kk["poe"])
    g = g.with_columns(
        m_sh=c("sh_adj_p8") / (c("n_p8") + c("k_sh")),
        m_pf=(c("pf_adj_p8") / (c("pf_nn_p8") + c("k_pf"))).fill_null(0.0),
        m_yb=(c("yb_adj_p8") / (c("car_p8") + c("k_yb"))).fill_null(0.0),
    )
    # rung 2: last completed season's retrospective ratings, pulled by the k known then
    ts = g.group_by("team", "season").agg(ps=c("poe_sum").sum(), pn_s=c("pn").sum(), ys=(c("yb_oe") * c("car")).sum(),
                                          cn=c("car").sum(), k_poe_end=c("k_poe").first(), k_yb_end=c("k_yb").first())  # fmt: skip
    kp, ky = ks["poe"], ks["yb"]
    ts = ts.with_columns(
        prior_p=pl.when(c("pn_s") > 0).then(c("ps") / (c("pn_s") + c("season").map_elements(lambda t: kp.get(int(t), np.nan), return_dtype=pl.Float64))),
        prior_yb=pl.when(c("cn") > 0).then(c("ys") / (c("cn") + c("season").map_elements(lambda t: ky.get(int(t), np.nan), return_dtype=pl.Float64))),
    )  # fmt: skip
    g = g.join(
        ts.select("team", season=c("season") + 1, prior_p="prior_p", prior_yb="prior_yb"),
        on=["team", "season"],
        how="left",
    )
    # rung 3 and I300: last season's plus-minus for the expected five and the starter
    v = RG.values()
    vl = v.filter(~c("qb")).select("pid", season=c("season") + 1, pm="pm")
    e = (
        g.select("game_id", "team", "season", "five_ids")
        .filter(c("five_ids").is_not_null())
        .explode("five_ids")
    )
    e = e.join(vl.rename({"pid": "five_ids"}), on=["five_ids", "season"], how="left").with_columns(
        c("pm").fill_null(0.0)
    )
    fm = e.group_by("game_id", "team").agg(
        five_pm=c("pm").mean(), five_known_pm=c("pm").ne(0).sum()
    )
    g = g.join(fm, on=["game_id", "team"], how="left")
    vq = v.filter(c("qb")).select(qb_id="pid", season=c("season") + 1, qb_pm="pm")
    g = g.join(vq, on=["qb_id", "season"], how="left").with_columns(
        c("qb_pm").fill_null(0.0), l5=(c("five_snaps") + 1).log()
    )
    # I301: decaying sums
    for h in HALF_LIVES:
        sx, sn = _ewm(g, "sh_adj", "n", h)
        g = g.with_columns(pl.Series(f"e_sh_{int(h)}", sx / (sn + g["k_sh"].to_numpy())))
    # rest-of-season targets: this game and the rest of its season
    g = (
        g.sort("kickoff", "team")
        .with_columns(
            rp=c("poe_sum").reverse().cum_sum().reverse().over("team", "season"),
            rpn=c("pn").reverse().cum_sum().reverse().over("team", "season"),
            ry=(c("yb_oe") * c("car"))
            .fill_null(0.0)
            .reverse()
            .cum_sum()
            .reverse()
            .over("team", "season"),
            rcar=c("car").fill_null(0.0).reverse().cum_sum().reverse().over("team", "season"),
            rs=(c("sh_oe") * c("n")).reverse().cum_sum().reverse().over("team", "season"),
            rn=c("n").reverse().cum_sum().reverse().over("team", "season"),
        )
        .with_columns(
            poe_rest=c("rp") / c("rpn"), yb_rest=c("ry") / c("rcar"), sh_rest=c("rs") / c("rn")
        )
    )
    g = g.with_columns(
        ts_id=c("team") + c("season").cast(pl.Utf8),
        wk=c("season").cast(pl.Utf8) + "-" + c("week").cast(pl.Utf8),
    )
    g.write_parquet(path)
    (F.D.cache_dir() / "k.txt").write_text(repr(ks), encoding="utf-8")
    return g


def arr(g: pl.DataFrame, cols) -> np.ndarray:
    return (
        np.column_stack([g[x].cast(pl.Float64).to_numpy() for x in cols])
        if cols
        else np.zeros((g.height, 0))
    )


def walk(g: pl.DataFrame, cols, y: str, w: str, min_rows: int = K.MIN_FIT) -> np.ndarray:
    X = arr(g, cols)
    return K.walk_ols(
        X,
        g[y].to_numpy(),
        g[w].cast(pl.Float64).to_numpy(),
        g["season"].to_numpy(),
        min_rows,
        intercept=True,
    )


def log_gain(
    target: str, horizon: str, comparison: str, y, w, base, model, season, gd: dict
) -> None:
    for t, v in K.per_season(y, w, base, model, season).items():
        GAINS.append(
            {
                "target": target,
                "horizon": horizon,
                "comparison": comparison,
                "season": t,
                "gain": round(v, 6),
            }
        )
    GAINS.append({"target": target, "horizon": horizon, "comparison": comparison, "season": "pooled", "gain": round(gd["gain"], 6),
                  "lo": round(gd["lo"], 6), "hi": round(gd["hi"], 6)})  # fmt: skip


def write_gains() -> None:
    p = K.report_dir() / "gains_by_season.csv"
    old = []
    if p.exists():
        with p.open(encoding="utf-8") as f:
            old = list(csv.DictReader(f))
    keys = {(r["target"], r["horizon"], r["comparison"]) for r in GAINS}
    rows = [r for r in old if (r["target"], r["horizon"], r["comparison"]) not in keys] + GAINS
    with p.open("w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(
            f, fieldnames=["target", "horizon", "comparison", "season", "gain", "lo", "hi"]
        )
        wr.writeheader()
        wr.writerows(rows)
    GAINS.clear()


def compare(out: K.Report, g: pl.DataFrame, y: str, w: str, base: np.ndarray, model: np.ndarray, label: str,
            target: str, horizon: str, seasons, seed: int = 0) -> dict:  # fmt: skip
    m = np.isin(g["season"].to_numpy(), seasons)
    yy, ww = g[y].to_numpy()[m], g[w].cast(pl.Float64).to_numpy()[m]
    gd = K.gain(yy, ww, base[m], model[m], g["ts_id"].to_numpy()[m], seed=seed)
    ps = K.per_season(yy, ww, base[m], model[m], g["season"].to_numpy()[m])
    log_gain(target, horizon, label, yy, ww, base[m], model[m], g["season"].to_numpy()[m], gd)
    verdict = "clears" if K.clear(gd) else ("below" if K.below(gd) else "tie")
    out(f"- {label}: {K.fmt(gd)} -> {verdict}", f"    by season: {K.per_season_txt(ps)}")
    gd["per_season"] = ps
    gd["verdict"] = verdict
    return gd


def copies(out: K.Report, g: pl.DataFrame, cols, y: str, w: str, base: np.ndarray, label: str, seasons, n: int = K.COPIES,
           min_rows: int = K.MIN_FIT, group: str = "wk") -> dict:  # fmt: skip
    """The expert's bar: the rung against `n` copies of its columns shuffled among teams in the same
    week (or `group`), each refit through the same walk; plus the range score against the league
    average's range, and the copies' best."""
    X = arr(g, cols)
    yv, wv, tg = g[y].to_numpy(), g[w].cast(pl.Float64).to_numpy(), g["season"].to_numpy()
    fc = K.walk_ols(X, yv, wv, tg, min_rows, intercept=True)
    m = np.isin(tg, seasons) & np.isfinite(fc) & np.isfinite(base) & np.isfinite(yv) & (wv > 0)
    ids = g["ts_id"].to_numpy()
    real = K.gain(yv[m], wv[m], base[m], fc[m], ids[m])
    null = []
    for k in range(1, n + 1):
        Z = K.shuffle_within(X, g[group].to_numpy(), seed=k)
        f = K.walk_ols(Z, yv, wv, tg, min_rows, intercept=True)
        mm = m & np.isfinite(f)
        null.append(
            1 - np.sum(wv[mm] * (yv[mm] - f[mm]) ** 2) / np.sum(wv[mm] * (yv[mm] - base[mm]) ** 2)
        )
    sd_m = K.range_sd(yv, fc, wv, wv, tg, min_rows)
    sd_b = K.range_sd(yv, base, wv, wv, tg, min_rows)
    mm = m & np.isfinite(sd_m) & np.isfinite(sd_b)
    rm, rb = (
        K.pinball(yv[mm], fc[mm], sd_m[mm], wv[mm]),
        K.pinball(yv[mm], base[mm], sd_b[mm], wv[mm]),
    )
    cover = float(
        np.average(
            (yv[mm] >= fc[mm] - K.Z80 * sd_m[mm]) & (yv[mm] <= fc[mm] + K.Z80 * sd_m[mm]),
            weights=None,
        )
    )
    counts = bool(real["lo"] > 0 and real["gain"] > max(null))
    out(f"- {label}: {K.fmt(real)}; 19 copies' best {100 * max(null):+.2f}% -> {'counts' if counts else 'does not count'}; "
        f"range score {100 * (1 - rm / rb):+.2f}% better than the league average's range; 80% range covers {cover:.1%}")  # fmt: skip
    return {
        **real,
        "copies_max": float(max(null)),
        "counts": counts,
        "range_gain": float(1 - rm / rb),
        "coverage": cover,
    }
