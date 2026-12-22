"""The misses study: where the winners' base still loses, on 2017-2020 only (the haiku files end at 2020).

    python misses.py            writes proof/misses_*.csv and proof/misses_summary.txt
    python misses.py sim        the check of the luck estimate on made-up data with a known answer

The base's forecast for season s is a per-position line on [the shipped forecast, nohist, the winners' columns of
that target], fit on played games in 2017..s-1 (the shipped forecast exists from 2017). So it is walk-forward and
leaves 2018, 2019 and 2020 (2018 is fit on one season). Nothing here reads a season after 2020.
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import sys
from pathlib import Path

import numpy as np
import polars as pl

import core
from pcf.composites.player_opportunity import model as M
from pcf.composites.player_opportunity import frame as F

c = pl.col
KEYS = core.KEYS
BASE = paths.FUNNEL / "winners_base.py"
PROOF = paths.FUNNEL / "proof"
SEASONS = (2018, 2019, 2020)
DRAWS = 1000
LUCK_BINS = 12


# ---------------------------------------------------------------- the base's walk-forward forecasts
def base_forecasts(data: dict, base_out: pl.DataFrame) -> pl.DataFrame:
    """Per player-game of 2017-2020: the base's forecast of targets and carries (given they play)."""
    b, buse = core.split_base(base_out)
    j = (data["rows"].join(data["outcomes"], on=KEYS).join(b, on=KEYS, how="left")
         .with_columns(nohist=c("hist").is_null().cast(pl.Float64)))  # fmt: skip
    out = []
    for y in core.TARGETS:
        j = j.with_columns(**{f"m_{y}": pl.lit(None, dtype=pl.Float64)})
    j = j.with_row_index("_i")
    fc = {y: np.full(j.height, np.nan) for y in core.TARGETS}
    pos = j["pos"].to_numpy()
    seas = j["season"].to_numpy()
    played = j["played"].to_numpy()
    for y in core.TARGETS:
        cols = [f"__b{k}" for k in range(len(b.columns) - 2)]
        use = buse[y]
        X = np.column_stack([
            j[f"shipped_{y}"].fill_null(0.0).to_numpy().astype(float),
            j["nohist"].to_numpy(),
            *[j[x].fill_null(0.0).to_numpy().astype(float) for x in use],
        ])
        X = np.nan_to_num(X, posinf=0.0, neginf=0.0)
        yy = j[y].to_numpy().astype(float)
        for s in SEASONS:
            for p in core.POS:
                m = pos == p
                train = m & played & (seas >= 2017) & (seas < s)
                b_ = M.ols(X[train], yy[train])
                te = m & (seas == s)
                fc[y][te] = np.clip(M.predict(b_, X[te]), 0.0, None)
        del cols
    return j.drop("_i", *[f"m_{y}" for y in core.TARGETS]).with_columns(
        **{f"m_{y}": pl.Series(fc[y]) for y in core.TARGETS}
    )


# ---------------------------------------------------------------- what was known before kickoff
def features(j: pl.DataFrame) -> pl.DataFrame:
    """Flags per player-game, each known before kickoff unless it is in POST."""
    j = j.sort("gsis_id", "gw")
    j = j.with_columns(
        prev_played=c("played").shift(1).over("gsis_id"),
        prev_team=c("team").shift(1).over("gsis_id"),
        prev2=c("played").shift(2).over("gsis_id"),
        prev3=c("played").shift(3).over("gsis_id"),
        last_t=c("targets").shift(1).over("gsis_id"),
        last_c=c("carries").shift(1).over("gsis_id"),
        n_rows_before=pl.int_range(pl.len()).over("gsis_id"),
    )
    j = j.with_columns(
        out_flag=(c("report_status").is_in(["Out", "Doubtful"]) | (c("p_active").fill_null(1.0) < 0.25)),
        key=((c("t_sh_r8").fill_null(0.0) >= 0.12) | (c("c_sh_r8").fill_null(0.0) >= 0.20)),
        grp=pl.when(c("pos") == "RB").then(pl.lit("RB")).otherwise(pl.lit("REC")),
    )
    j = j.with_columns(
        key_out=(c("key") & c("out_flag")).cast(pl.Int32),
        key_back=(c("key") & (c("prev_played") == False) & (c("p_active").fill_null(0.0) >= 0.6)).cast(pl.Int32),  # noqa: E712
    )
    tg = j.group_by("team", "game_id", "grp").agg(ko=c("key_out").sum(), kb=c("key_back").sum())
    tall = j.group_by("team", "game_id").agg(ko_all=c("key_out").sum(), kb_all=c("key_back").sum())
    j = j.join(tg, on=["team", "game_id", "grp"], how="left").join(tall, on=["team", "game_id"], how="left")
    j = j.with_columns(
        ko_same=c("ko") - c("key_out"), kb_same=c("kb") - c("key_back"),
        ko_other=(c("ko_all") - c("ko")), kb_other=(c("kb_all") - c("kb")),
    )  # fmt: skip
    # the team's starting quarterback (most pass attempts), against its previous game's
    qb = pl.read_parquet(paths.FUNNEL / "qb_starters.parquet") if (paths.FUNNEL / "qb_starters.parquet").exists() else None
    if qb is None:
        qb = starters()
    gw = j.group_by("team", "game_id").agg(gw=c("gw").first()).sort("team", "gw")
    gw = gw.join(qb.rename({"posteam": "team"}), on=["game_id", "team"], how="left").sort("team", "gw")
    gw = gw.with_columns(new_qb=(c("qb") != c("qb").shift(1).over("team")) & c("qb").shift(1).over("team").is_not_null()
                         & c("qb").is_not_null()).select("team", "game_id", "new_qb")  # fmt: skip
    j = j.join(gw, on=["team", "game_id"], how="left").with_columns(c("new_qb").fill_null(False))
    return j


def starters() -> pl.DataFrame:
    out = []
    for s in range(2016, 2021):
        pbp = F._season(s).table("play", seasons=[s]).filter(c("season_type") == "REG")
        out.append(pbp.filter((c("pass_attempt") == 1) & c("passer_player_id").is_not_null())
                   .group_by("game_id", "posteam", "passer_player_id").agg(n=pl.len()))  # fmt: skip
    q = pl.concat(out).sort(["n", "passer_player_id"], descending=True)  # ties broken by id: repeatable
    return q.group_by("game_id", "posteam", maintain_order=True).agg(qb=c("passer_player_id").first())


def groups(j: pl.DataFrame, y: str) -> tuple[dict, dict]:
    """(known before kickoff, known only after) -> {name: boolean mask over j}."""
    m = j[f"m_{y}"].to_numpy()
    ng = lambda e: np.nan_to_num(j.select(e).to_series().fill_null(False).to_numpy().astype(bool))  # noqa: E731
    gp = j["games_played"].fill_null(0).to_numpy()
    spread = j["spread"].to_numpy()
    prev_missed = ng(c("prev_played") == False)  # noqa: E712
    miss3 = ng((c("prev_played") == False) & (c("prev2") == False) & (c("prev3") == False))  # noqa: E712
    ret1 = prev_missed & ~miss3 & (gp > 0)
    ret3 = miss3 & (gp > 0)
    r8 = j[f"{y}_r8"].fill_null(0.0).to_numpy()
    last = j[f"last_{y[0]}"].fill_null(0.0).to_numpy()
    pre = {
        "a teammate out at his position (key role)": j["ko_same"].to_numpy() > 0,
        "a teammate out at the other position group": j["ko_other"].to_numpy() > 0,
        "a key teammate returns (missed last game)": (j["kb_same"].to_numpy() + j["kb_other"].to_numpy()) > 0,
        "he is back after missing last game only": ret1,
        "he is back after missing 3 or more straight": ret3,
        "new team since his last game": ng(c("prev_team").is_not_null() & (c("prev_team") != c("team"))),
        "rookie (years in league 0)": ng(c("years_exp") == 0),
        "a veteran with no earlier game in the file": ng((c("years_exp") > 0) & c("hist").is_null()),
        "1 to 4 earlier games (not a rookie)": (gp >= 1) & (gp <= 4) & ng(c("years_exp") > 0),
        "a new starting quarterback (vs team's last game)": ng(c("new_qb")),
        "expected lopsided, big favourite (spread <= -9.5)": spread <= -9.5,
        "expected lopsided, big underdog (spread >= 9.5)": spread >= 9.5,
        "high total line (>= 49)": j["total_line"].to_numpy() >= 49,
        "low total line (<= 40)": j["total_line"].to_numpy() <= 40,
        "short rest (5 days or fewer)": j["rest"].to_numpy() <= 5,
        "long rest (11 days or more)": j["rest"].to_numpy() >= 11,
        "tagged Questionable": ng(c("report_status") == "Questionable"),
        "tagged Doubtful": ng(c("report_status") == "Doubtful"),
        "tagged Probable": ng(c("report_status") == "Probable"),
        "limited practice": ng(c("practice_status").str.starts_with("Limited")),
        "weeks 1-3": j["week"].to_numpy() <= 3,
        "weeks 15 and later": j["week"].to_numpy() >= 15,
        "away": ~ng(c("home") == True),  # noqa: E712
        "age 30 or older": j["age"].fill_null(0).to_numpy() >= 30,
        "snap share rising (+15 points vs his last 8)": ng((c("snap_last") - c("snap_r8")) >= 0.15),
        "snap share falling (-15 points vs his last 8)": ng((c("snap_last") - c("snap_r8")) <= -0.15),
        f"last game's {y} far above his average (2x, at least 4)": (last >= 4) & (last >= 2 * np.maximum(r8, 0.5)),
        f"last game's {y} far below his average (half, average 3+)": (r8 >= 3) & (last <= 0.5 * r8),
        "position RB": j["pos"].to_numpy() == "RB",
        "position WR": j["pos"].to_numpy() == "WR",
        "position TE": j["pos"].to_numpy() == "TE",
        f"forecast {y}: under 0.5": m < 0.5,
        f"forecast {y}: 0.5 to 1.5": (m >= 0.5) & (m < 1.5),
        f"forecast {y}: 1.5 to 3": (m >= 1.5) & (m < 3),
        f"forecast {y}: 3 to 5": (m >= 3) & (m < 5),
        f"forecast {y}: 5 or more": m >= 5,
    }
    snaps_exp = j["snap_hat"].fill_null(j["snap_r8"]).to_numpy()
    sshare = j["snap_share"].fill_null(0.0).to_numpy()
    margin = (j["team_score"] - j["opp_score"]).to_numpy().astype(float)
    tfc = j[f"team_{y}_fc"].to_numpy()
    tact = j[f"team_{y}"].to_numpy().astype(float)
    post = {
        "he got under half his expected snaps (injury, benching or blowout)": sshare < 0.5 * np.nan_to_num(snaps_exp),
        "he got over 1.5x his expected snaps": sshare > 1.5 * np.nan_to_num(snaps_exp) + 1e-9,
        "his team won by 17 or more": margin >= 17,
        "his team lost by 17 or more": margin <= -17,
        "a one-score game (margin 8 or less)": np.abs(margin) <= 8,
        f"the team's {y} came in 25% over forecast": tact > 1.25 * tfc,
        f"the team's {y} came in 25% under forecast": tact < 0.75 * tfc,
        "a shootout (both teams' points 55 or more)": (j["team_score"] + j["opp_score"]).to_numpy() >= 55,
        "a low-scoring game (35 points or fewer)": (j["team_score"] + j["opp_score"]).to_numpy() <= 35,
    }
    return pre, post


def clean_mask(j: pl.DataFrame, pre: dict) -> np.ndarray:
    """The 'nothing unusual' games whose spread fixes the luck curve: a veteran of 16+ games, no tag, same team
    and QB, last game played, no key teammate out, ordinary lines, midseason, ordinary rest."""
    ok = (j["games_played"].fill_null(0).to_numpy() >= 16) & (j["years_exp"].to_numpy() >= 2)
    for k in ("a teammate out at his position (key role)", "a teammate out at the other position group",
              "a key teammate returns (missed last game)", "he is back after missing last game only",
              "he is back after missing 3 or more straight", "new team since his last game",
              "a new starting quarterback (vs team's last game)", "tagged Questionable", "tagged Doubtful",
              "tagged Probable", "limited practice"):  # fmt: skip
        ok &= ~pre[k]
    sp = np.abs(j["spread"].to_numpy())
    ok &= sp < 7
    ok &= (j["week"].to_numpy() >= 4) & (j["week"].to_numpy() <= 14)
    ok &= (j["rest"].to_numpy() >= 6) & (j["rest"].to_numpy() <= 9)
    return ok


# ---------------------------------------------------------------- luck
def luck_curve(m: np.ndarray, e2: np.ndarray, bins: int = LUCK_BINS):
    """The clean games' mean squared miss as a smooth function of the forecast, a*m + b*m^2 (a Poisson has b = 0
    and a = 1; a gamma-mixed one has b > 0), fit by least squares with both terms at least 0. It is an estimate of
    the variance no forecast removes; it still holds whatever the forecast misses in clean games, so it is an
    upper bound on luck."""
    X = np.column_stack([m, m**2])
    # weights 1/(1+m^2) keep the biggest forecasts from deciding the fit
    wt = 1.0 / (1.0 + m**2)
    A = (X * wt[:, None]).T @ X
    bvec = (X * wt[:, None]).T @ e2
    coef = np.linalg.solve(A, bvec)
    if (coef < 0).any():  # drop the negative term and refit the other
        k = int(np.argmax(coef))
        coef = np.zeros(2)
        coef[k] = float((X[:, k] * wt) @ e2 / ((X[:, k] * wt) @ X[:, k]))
    return lambda x: coef[0] * x + coef[1] * x**2


m_cur = [None]  # the forecast the sums are taken on (set before each table)


def stats_by_week(mask, miss, v, gw_idx, n_weeks):
    """Per week sums for one group: n, sum of misses, of squared misses, of luck variance, of forecast x miss
    and of forecast squared."""
    sel = mask
    n = np.bincount(gw_idx[sel], minlength=n_weeks).astype(float)
    s1 = np.bincount(gw_idx[sel], miss[sel], minlength=n_weeks)
    s2 = np.bincount(gw_idx[sel], miss[sel] ** 2, minlength=n_weeks)
    sv = np.bincount(gw_idx[sel], v[sel], minlength=n_weeks)
    sm = np.bincount(gw_idx[sel], (m_cur[0] * miss)[sel], minlength=n_weeks)  # sum of forecast x miss
    smm = np.bincount(gw_idx[sel], (m_cur[0] ** 2)[sel], minlength=n_weeks)  # sum of forecast squared
    return np.vstack([n, s1, s2, sv, sm, smm])


def summarize(W: np.ndarray, total_e2: np.ndarray, weights: np.ndarray | None = None) -> dict:
    """From per-week sums (4 x weeks), weights per week (1 each unless resampled)."""
    w = np.ones(W.shape[1]) if weights is None else weights
    n, s1, s2, sv, sm, smm = (W * w).sum(axis=1)
    tot = (total_e2 * w).sum()
    if n < 3 or smm <= 0:
        return {"n": n, "share": np.nan, "miss": np.nan, "luck": np.nan, "firm": np.nan, "possible": np.nan}
    # firm: the gain from one group-wide correction (scale his forecast by a single factor), less what a
    # fitted factor gains from pure noise (one parameter: about one game's variance)
    resid = max((s2 - sm**2 / smm) / n, 0.0)
    return {"n": n, "share": 100 * s2 / tot, "miss": s1 / n, "luck": 100 * sv / tot,
            "firm": 100 * (sm**2 / smm - resid) / tot, "possible": 100 * (s2 - sv) / tot}  # fmt: skip


def table(mask_dict, miss, v, gw_idx, n_weeks, rng_w, total_e2):
    rows = []
    boot = {}
    for name, mask in mask_dict.items():
        W = stats_by_week(mask, miss, v, gw_idx, n_weeks)
        pt = summarize(W, total_e2)
        bs = [summarize(W, total_e2, w) for w in rng_w]
        row = {"group": name, **pt}
        for k in ("share", "miss", "firm", "possible"):
            vals = np.array([b[k] for b in bs], dtype=float)
            row[f"{k}_lo"], row[f"{k}_hi"] = (np.nanquantile(vals, 0.05), np.nanquantile(vals, 0.95)) if pt["n"] >= 3 else (np.nan, np.nan)
        rows.append(row)
        boot[name] = W
    return pl.DataFrame(rows)



# ---------------------------------------------------------------- the diagnostics around the table
EVENT_FLAGS = [
    "a teammate out at his position (key role)", "a teammate out at the other position group",
    "a key teammate returns (missed last game)", "he is back after missing last game only",
    "he is back after missing 3 or more straight", "new team since his last game", "rookie (years in league 0)",
    "1 to 4 earlier games (not a rookie)", "a new starting quarterback (vs team's last game)",
    "expected lopsided, big favourite (spread <= -9.5)", "expected lopsided, big underdog (spread >= 9.5)",
    "short rest (5 days or fewer)", "long rest (11 days or more)", "tagged Questionable", "limited practice",
]  # fmt: skip


def overlap_lines(seasons: pl.DataFrame, pre: dict) -> list[str]:
    ev = np.column_stack([pre[k] for k in EVENT_FLAGS if pre[k].sum() > 0])
    k = ev.sum(axis=1)
    out = ["Groups overlap. Of the " + f"{len(k):,} player-games, {100 * (k == 0).mean():.0f}% carry none of the "
           f"{ev.shape[1]} event flags, {100 * (k == 1).mean():.0f}% one, {100 * (k == 2).mean():.0f}% two, "
           f"{100 * (k >= 3).mean():.0f}% three or more."]  # fmt: skip
    names = [x for x in EVENT_FLAGS if pre[x].sum() > 0]
    pairs = []
    for a in range(len(names)):
        for b in range(a + 1, len(names)):
            both = (pre[names[a]] & pre[names[b]]).sum()
            small = min(pre[names[a]].sum(), pre[names[b]].sum())
            pairs.append((both / small, names[a], names[b], int(both)))
    for frac, a, b, n in sorted(pairs, reverse=True)[:4]:
        out.append(f"  most overlapping: '{a}' and '{b}': {n:,} games, {100 * frac:.0f}% of the smaller group")
    return out


def ceiling(seasons: pl.DataFrame, y: str, pre: dict) -> list[str]:
    """Not a fix: how much of the squared error a small tree model of the miss, built on only the flags known
    before kickoff and fit on earlier seasons, removes on the next one. A measure of how much the groups could
    hold at most, as these flags see it."""
    from sklearn.ensemble import HistGradientBoostingRegressor

    m = seasons[f"m_{y}"].to_numpy()
    miss = seasons[y].to_numpy().astype(float) - m
    cols = [np.asarray(v, float) for k, v in pre.items() if not k.startswith(("forecast ", "position"))]
    X = np.column_stack([
        *cols, m, (seasons["pos"].to_numpy() == "RB").astype(float), (seasons["pos"].to_numpy() == "TE").astype(float),
        seasons["spread"].to_numpy(), seasons["total_line"].to_numpy(), seasons["rest"].to_numpy(),
        seasons["week"].to_numpy(), seasons["age"].fill_null(26).to_numpy(), seasons["games_played"].fill_null(0).to_numpy(),
        seasons["ko_same"].to_numpy(), seasons["ko_other"].to_numpy(),
    ])  # fmt: skip
    season = seasons["season"].to_numpy()
    gwv = seasons["gw"].to_numpy()
    out = []
    for test_s in (2019, 2020):
        tr, te = season < test_s, season == test_s
        mdl = HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=150, min_samples_leaf=80, random_state=0)
        mdl.fit(X[tr], miss[tr])
        pred = mdl.predict(X[te])
        e0, e1 = miss[te] ** 2, (miss[te] - pred) ** 2
        g, lo, hi = core.gain_line(e1, e0, gwv[te])
        out.append(f"  {y} {test_s} (fit on {'2018' if test_s == 2019 else '2018-2019'}): "
                   f"{g:+.2f}% of the base's squared error ({lo:+.2f} to {hi:+.2f})")  # fmt: skip
    return out


def md_tables(tabs: dict[str, pl.DataFrame]) -> str:
    def fmt(r):
        return (f"| {r['group']} | {int(r['n']):,} | {r['share']:.1f}% | {r['miss']:+.2f} | {r['luck']:.1f}% | "
                f"{r['firm']:+.2f}% ({r['firm_lo']:+.2f} to {r['firm_hi']:+.2f}) | {r['firm19']:+.2f}% | {r['possible']:+.1f}% |")  # fmt: skip

    head = ("| group | player-games | share of all squared error | average miss (actual - forecast) | luck by the curve "
            "| firm recoverable (90% interval) | firm, 2019-20 only | possible |\n|---|---:|---:|---:|---:|---:|---:|---:|\n")
    out = []
    for y, t in tabs.items():
        for kind in ("known before kickoff", "known only after the game"):
            sub = t.filter((c("kind") == kind) & (c("n") >= 30) & ~c("group").is_in(["all player-games"]))
            sub = sub.sort("firm", descending=True)
            out.append(f"#### {y}: {kind}\n\n" + head + "\n".join(fmt(r) for r in sub.iter_rows(named=True)) + "\n")
        a = t.filter(c("group") == "all player-games").row(0, named=True)
        out.append(f"All player-games, {y}: {int(a['n']):,}; luck by the curve {a['luck']:.1f}%; firm {a['firm']:+.2f}% "
                   f"({a['firm_lo']:+.2f} to {a['firm_hi']:+.2f}); possible {a['possible']:+.1f}% "
                   f"({a['possible_lo']:+.1f} to {a['possible_hi']:+.1f}).\n")  # fmt: skip
    return "\n".join(out)


def prove_mse(data, base_out) -> float:
    from prove_beside import base_mse

    return base_mse(data, base_out)[0]


def run() -> None:
    data = core.load_stage("haiku")
    base_out = core.base_output(BASE, data)
    j = base_forecasts(data, base_out)
    j = features(j)
    # the base's walk-forward error against the scorer's own, on the seasons they share (2019-2020)
    sc = j.filter(c("played") & c("season").is_in([2019, 2020]))
    lines = []
    both = (sc[f"targets"] - sc["m_targets"] + sc["carries"] - sc["m_carries"]) ** 2
    lines.append(f"base check: squared error of targets+carries, 2019-2020, this script's walk-forward base "
                 f"{both.mean():.4f}; the scorer's baseline with the same columns {prove_mse(data, base_out):.4f}")
    seasons = j.filter(c("played") & c("season").is_in(SEASONS))
    lines.append(f"Player-games scored (played): {seasons.height:,} in {SEASONS}; "
                 + ", ".join(f"{s}: {seasons.filter(c('season') == s).height:,}" for s in SEASONS))
    gwu = np.sort(seasons["gw"].unique().to_numpy())
    gw_idx_all = np.searchsorted(gwu, seasons["gw"].to_numpy())
    n_weeks = len(gwu)
    rng = np.random.default_rng(core.SEED)
    draws = rng.multinomial(n_weeks, np.full(n_weeks, 1 / n_weeks), size=DRAWS)
    results = {}
    for y in core.TARGETS:
        m = seasons[f"m_{y}"].to_numpy()
        truth = seasons[y].to_numpy().astype(float)
        miss = truth - m
        m_cur[0] = m
        pre, post = groups(seasons, y)
        cm = clean_mask(seasons, pre)
        curve = luck_curve(m[cm], miss[cm] ** 2)
        v = curve(m)
        # the Poisson floor, for the reader: variance = mean
        total_e2 = np.bincount(gw_idx_all, miss**2, minlength=n_weeks)
        pre = {"all player-games": np.ones(len(m), bool), "nothing unusual (the luck-curve games)": cm, **pre}
        t_pre = table(pre, miss, v, gw_idx_all, n_weeks, draws, total_e2).with_columns(kind=pl.lit("known before kickoff"))
        t_post = table(post, miss, v, gw_idx_all, n_weeks, draws, total_e2).with_columns(kind=pl.lit("known only after the game"))
        tab = pl.concat([t_pre, t_post]).with_columns(target=pl.lit(y))
        # the same by season for the firm and possible columns
        per = []
        for s in SEASONS:
            sm = seasons["season"].to_numpy() == s
            for name, mask in {**pre, **post}.items():
                W = stats_by_week(mask & sm, miss, v, gw_idx_all, n_weeks)
                te = np.bincount(gw_idx_all[sm], miss[sm] ** 2, minlength=n_weeks)
                r = summarize(W, te)
                per.append({"target": y, "group": name, "season": s, **r})
        pl.DataFrame(per).write_csv(PROOF / f"misses_by_season_{y}.csv")
        later = seasons["season"].to_numpy() >= 2019  # the base's weights fit on 2+ seasons
        te19 = np.bincount(gw_idx_all[later], miss[later] ** 2, minlength=n_weeks)
        f19 = {}
        for name, mask in {**pre, **post}.items():
            r19 = summarize(stats_by_week(mask & later, miss, v, gw_idx_all, n_weeks), te19)
            f19[name] = (r19["firm"], r19["miss"])
        tab = tab.with_columns(
            firm19=pl.Series([f19[g][0] for g in tab["group"]], dtype=pl.Float64),
            miss19=pl.Series([f19[g][1] for g in tab["group"]], dtype=pl.Float64),
        )
        tab.write_csv(PROOF / f"misses_{y}.csv")
        results[y] = tab
        # hindsight ceilings (not fixes): what the squared error would be if one thing had been known exactly
        tfc, tact = seasons[f"team_{y}_fc"].to_numpy(), seasons[f"team_{y}"].to_numpy().astype(float)
        sshare = seasons["snap_share"].fill_null(0.0).to_numpy()
        sexp = np.nan_to_num(seasons["snap_hat"].fill_null(seasons["snap_r8"]).to_numpy(), nan=0.0)
        for label, scale in (("the team's total known", np.where(tfc > 0.5, tact / np.maximum(tfc, 0.5), 1.0)),
                             ("his snap share known", np.where(sexp > 0.02, sshare / np.maximum(sexp, 0.02), 1.0)),
                             ("both known", np.where(tfc > 0.5, tact / np.maximum(tfc, 0.5), 1.0)
                              * np.where(sexp > 0.02, sshare / np.maximum(sexp, 0.02), 1.0))):  # fmt: skip
            orc = np.clip(m * np.clip(scale, 0, 5), 0, None)
            g, lo, hi = core.gain_line((truth - orc) ** 2, miss**2, seasons["gw"].to_numpy())
            lines.append(f"  hindsight ceiling, {y}, {label}: removes {g:.1f}% of the squared error ({lo:.1f} to {hi:.1f})")
        lines += overlap_lines(seasons, pre) if y == "targets" else []
        lines += ceiling(seasons, y, {k: v for k, v in pre.items() if k not in ("all player-games", "nothing unusual (the luck-curve games)")})
        mse = float((miss**2).mean())
        lines.append(f"{y}: base RMSE {np.sqrt(mse):.3f}; mean miss {miss.mean():+.4f}; luck-curve games {int(cm.sum()):,}; "
                     f"overall luck share by the curve {100 * float(v.sum() / (miss**2).sum()):.1f}% "
                     f"(Poisson floor {100 * float(np.nan_to_num(m).sum() / (miss**2).sum()):.1f}%)")  # fmt: skip
        # does the curve rise like a Poisson (variance = mean) or faster?
        q = np.quantile(m[cm], [0.1, 0.5, 0.9])
        lines.append(f"  luck curve at forecast {q[0]:.2f}/{q[1]:.2f}/{q[2]:.2f}: {curve(q[0]):.2f}/{curve(q[1]):.2f}/{curve(q[2]):.2f}")
    (PROOF / "misses_tables.md").write_text(md_tables(results), encoding="utf-8")
    (PROOF / "misses_summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


# ---------------------------------------------------------------- the check on made-up data
def sim() -> None:
    """Made-up league with a known answer. True mean lam; outcomes are negative binomial with a known dispersion.
    Groups: clean (forecast = lam), A (forecast too low by 25%: a real, recoverable miss), B (noisier outcomes,
    forecast right: pure luck), C (forecast noisy around lam: a real, recoverable miss that varies)."""
    out = ["Check of the luck estimate on made-up data (200,000 player-games, 3 seasons x 17 weeks, known answer)"]
    rng = np.random.default_rng(5)
    N = 200_000
    lam = np.exp(rng.normal(0.5, 0.8, N))
    g = rng.choice(["clean", "A", "B", "C"], N, p=[0.4, 0.2, 0.2, 0.2])
    gw = rng.integers(0, 51, N)
    phi = np.where(g == "B", 3.0, 1.0)  # variance = lam * (1 + (phi - 1) ... ) via NB: var = lam + lam^2 / r
    r = np.where(g == "B", 1.5, 6.0)
    y = rng.poisson(rng.gamma(r, lam / r))
    m = lam.copy()
    m[g == "A"] *= 0.75
    m[g == "C"] *= np.exp(rng.normal(0, 0.35, (g == "C").sum()))
    miss = y - m
    m_cur[0] = m
    cm = g == "clean"
    curve = luck_curve(m[cm], miss[cm] ** 2)
    v = curve(m)
    gwu = np.unique(gw)
    idx = np.searchsorted(gwu, gw)
    total_e2 = np.bincount(idx, miss**2, minlength=len(gwu))
    tot = float((miss**2).sum())
    true_luck = lam + lam**2 / r  # the variance of y given lam
    out.append(f"{'group':8s}{'true recoverable %':>20s}{'firm %':>10s}{'possible %':>12s}{'Poisson-floor possible %':>26s}   (all as % of the total squared error)")
    for name in ("clean", "A", "B", "C"):
        mask = g == name
        true_rec = 100 * float(((lam - m)[mask] ** 2).sum()) / tot
        W = stats_by_week(mask, miss, v, idx, len(gwu))
        s = summarize(W, total_e2)
        pois = 100 * float((miss[mask] ** 2 - m[mask]).sum()) / tot
        out.append(f"{name:8s}{true_rec:20.2f}{s['firm']:10.2f}{s['possible']:12.2f}{pois:26.2f}")
    out.append(f"true luck share of all squared error {100 * float(true_luck.sum()) / tot:.1f}%; "
               f"the curve's estimate {100 * float(v.sum()) / tot:.1f}%")
    out.append("Reading: 'firm' (one group-wide correction, less what a fitted factor gains from noise) is a floor: it "
               "finds A, is ~0 for B (luck only), and finds part of C (its misses vary in sign). 'possible' (squared "
               "miss beyond the clean games' luck curve) is neither floor nor ceiling: it charges B's extra luck as "
               "recoverable, overstates A (the curve is read at the wrong forecast) and understates C. Rank on 'firm'; "
               "treat 'possible' as a lead only.")
    (PROOF / "misses_sim.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    sim() if sys.argv[1:] == ["sim"] else run()
