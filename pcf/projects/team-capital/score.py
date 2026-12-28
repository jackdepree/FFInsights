"""team-capital's tests as functions of a panel and an outcome, so the planted checks (checks.py)
run the same code as the scored run (run.py)."""

import numpy as np
import polars as pl

from pcf.experts.team_capital import fit as F
from pcf.experts.team_capital import gate as G

A_TESTS = list(range(2018, 2025))
B_TESTS = list(range(2020, 2025))
PAY = ["has", "lpay", "rank", "age"]
WEAR = ["career_snaps", "career_games", "career_touches", "snaps_3", "games_3", "touches_3"]
STATS = [
    "targets", "receiving_yards", "receiving_tds", "receiving_air_yards", "carries",
    "rushing_yards", "rushing_tds", "passing_yards", "passing_tds", "def_sacks", "def_qb_hits",
    "def_tackles_solo", "def_tackles_for_loss", "def_interceptions", "def_pass_defended",
]  # fmt: skip
B_COLS = [
    "age", "years_in", "draft_overall", "last_cap", "n_deals", "share_1", "share_2", "war_z_1",
    "war_z_2", "war_fwd_1", "war_fwd_2", *STATS, "snaps", "games", "snaps_2", "games_2", *WEAR,
    "group_code",
]  # fmt: skip
GROUPS = ["QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB"]
STAR_PRICE = 4.0  # B's own first forecast, cap points: who the star part is for


# ---------------- A: pay beside aging ----------------
def a_arrays(a: pl.DataFrame):
    season = a["Y"].to_numpy()
    ids = a["gsis_id"].to_numpy()
    aging = a["aging"].to_numpy()
    m = a.select([f"m_{k}" for k in PAY]).to_numpy().astype(float)
    e = a.select([f"e_{k}" for k in PAY]).to_numpy().astype(float)
    keys = (a["Y"].cast(pl.String) + a["pos"]).to_numpy()
    return season, ids, aging, m, e, keys


def a_test(a: pl.DataFrame, y: np.ndarray, copies: int = F.COPIES, draws: int = F.DRAWS,
           eve: bool = True) -> dict:  # fmt: skip
    """March: aging plus pay in force against aging, and against the same line without pay (the
    brief's test is the first; the second isolates pay). Eve: the March model with this
    offseason's dated deals against March."""
    season, ids, aging, m, e, keys = a_arrays(a)

    def walk(x):
        return F.ols_walk(x, y, season, A_TESTS)

    base = np.where(np.isin(season, A_TESTS), aging, np.nan)
    recal = walk(aging[:, None])
    march = walk(np.column_stack([aging, m]))
    out = {
        "march_vs_aging": F.gain(y, base, march, ids, season, draws=draws),
        "march_vs_line": F.gain(y, recal, march, ids, season, draws=draws),
    }
    mixed = [walk(np.column_stack([aging, F.shuffle_within(m, keys, s)])) for s in range(copies)]
    out["march_copies"] = [F.gain(y, base, p, ids, season, draws=2)["gain"] for p in mixed]
    out["march_line_copies"] = [F.gain(y, recal, p, ids, season, draws=2)["gain"] for p in mixed]
    if eve:
        new = walk(np.column_stack([aging, e]))
        out["eve_vs_march"] = F.gain(y, march, new, ids, season, draws=draws)
        out["eve_copies"] = [
            F.gain(y, march, walk(np.column_stack([aging, F.shuffle_within(e, keys, s)])), ids,
                   season, draws=2)["gain"]
            for s in range(copies)
        ]  # fmt: skip
        out["preds"] = {"march": march, "eve": new}
    return out


def march_ships(r: dict) -> bool:
    """The brief's test (beats aging) and, added before any score, the same against aging's
    forecast refit by the same line without pay: without it the refit alone would pass."""
    return a_ships(r["march_vs_aging"], r["march_copies"]) and a_ships(
        r["march_vs_line"], r["march_line_copies"]
    )


def a_ships(g: dict, copies: list[float]) -> bool:
    """Interval above zero, above every shuffled copy, and at least 5 of the 7 seasons."""
    return g["lo"] > 0 and g["gain"] > max(copies) and sum(v > 0 for v in g["by"].values()) >= 5


# ---------------- B: the next deal ----------------
def b_frame(b: pl.DataFrame) -> pl.DataFrame:
    return b.with_columns(
        draft_overall=pl.col("draft_overall").fill_null(300),
        group_code=pl.col("group").replace_strict({g: i for i, g in enumerate(GROUPS)}),
    ).sort("Y", "gsis_id")


def matrix(b: pl.DataFrame, cols: list[str]) -> np.ndarray:
    return b.select(cols).to_numpy().astype(float).clip(-1e9, 1e9)


def filled(b: pl.DataFrame, cols: list[str], value: float = -1.0) -> np.ndarray:
    return np.nan_to_num(matrix(b, cols), nan=value)


def line_x(b: pl.DataFrame) -> np.ndarray:
    """The plain line: last deal, age, position and snaps."""
    last = np.log(np.clip(np.nan_to_num(b["last_cap"].to_numpy().astype(float), nan=0.3), 0.3, None))
    age = np.nan_to_num(b["age"].to_numpy().astype(float), nan=27.0)
    share = np.nan_to_num(b["share_1"].to_numpy().astype(float))
    group = b["group"].to_numpy()
    return np.column_stack([last, age, share] + [(group == g).astype(float) for g in GROUPS[1:]])


def comps(b: pl.DataFrame, y: np.ndarray, tests=B_TESTS, k: int = 5) -> np.ndarray:
    """The usual way: the average of the five closest players' deals, from earlier years."""
    x = np.column_stack([
        np.nan_to_num(b["age"].to_numpy().astype(float), nan=27.0),
        np.log(np.clip(np.nan_to_num(b["last_cap"].to_numpy().astype(float), nan=0.3), 0.3, None)),
        np.nan_to_num(b["share_1"].to_numpy().astype(float)),
        np.nan_to_num(b["war_z_1"].to_numpy().astype(float)),
    ])  # fmt: skip
    x = (x - x.mean(0)) / x.std(0)
    season, group = b["Y"].to_numpy(), b["group"].to_numpy()
    out = np.full(len(y), np.nan)
    for i in np.flatnonzero(np.isin(season, tests)):
        pool = np.flatnonzero((season < season[i]) & (group == group[i]))
        near = pool[np.argsort(((x[pool] - x[i]) ** 2).sum(1))[:k]]
        out[i] = y[near].mean()
    return out


def b_fit(b: pl.DataFrame, y: np.ndarray, cols: list[str], tests=B_TESTS) -> np.ndarray:
    return F.trees_walk(filled(b, cols), y, b["Y"].to_numpy(), tests)


def b_test(b: pl.DataFrame, y: np.ndarray, draws: int = F.DRAWS) -> dict:
    season, ids = b["Y"].to_numpy(), b["gsis_id"].to_numpy()
    full = b_fit(b, y, B_COLS, [2019, *B_TESTS])
    pred = np.where(np.isin(season, B_TESTS), full, np.nan)
    plain = comps(b, y)
    line = F.ols_walk(line_x(b), y, season, B_TESTS)
    return {
        "vs_comps": F.gain(y, plain, pred, ids, season, draws=draws),
        "vs_line": F.gain(y, line, pred, ids, season, draws=draws),
        "line_vs_comps": F.gain(y, plain, line, ids, season, draws=draws),
        "preds": {"b": full, "comps": plain, "line": line},
    }


def wear_test(b: pl.DataFrame, y: np.ndarray, full: np.ndarray, copies: int = F.COPIES,
              draws: int = F.DRAWS) -> dict:  # fmt: skip
    """I1140: career and recent snaps, years in the league known either way. `full`: B with them."""
    season, ids = b["Y"].to_numpy(), b["gsis_id"].to_numpy()
    without = b_fit(b, y, [c for c in B_COLS if c not in WEAR])
    pred = np.where(np.isin(season, B_TESTS), full, np.nan)
    out = {"wear": F.gain(y, without, pred, ids, season, draws=draws)}
    out["no_2023"] = F.gain(y, without, pred, ids, season, mask=season != 2023, draws=draws)
    x = filled(b, B_COLS)
    at = [B_COLS.index(c) for c in WEAR]
    keys = (b["Y"].cast(pl.String) + b["group"]).to_numpy()
    out["copies"] = []
    for s in range(copies):
        z = x.copy()
        z[:, at] = F.shuffle_within(x[:, at], keys, s)
        p = F.trees_walk(z, y, season, B_TESTS, fits=3)
        out["copies"].append(F.gain(y, without, p, ids, season, draws=2)["gain"])
    return out


def star_columns(b: pl.DataFrame, full: np.ndarray) -> np.ndarray:
    """What the star correction reads. The rank is among all players at the position, not among
    the year's signers, who aren't known until the year's signings are over."""
    return np.column_stack([
        full, np.nan_to_num(b["top3"].to_numpy().astype(float)),
        np.nan_to_num(b["war_rank_1"].to_numpy().astype(float)),
        np.nan_to_num(b["war_z_1"].to_numpy().astype(float)),
        np.nan_to_num(b["age"].to_numpy().astype(float), nan=27.0),
    ])  # fmt: skip


def star_part(b: pl.DataFrame, y: np.ndarray, full: np.ndarray, draws: int = F.DRAWS) -> dict:
    """I1145: for those B first prices at STAR_PRICE or more, a second least-squares part fit on
    what B missed by in earlier seasons' such players: the price of the position's biggest recent
    deals and where the player ranks at it."""
    season, ids = b["Y"].to_numpy(), b["gsis_id"].to_numpy()
    cols = star_columns(b, full)
    eligible = np.nan_to_num(full, nan=0.0) >= STAR_PRICE
    new = full.copy()
    for t in B_TESTS:
        past = eligible & (season < t) & ~np.isnan(full)
        now = eligible & (season == t)
        x = np.column_stack([np.ones(len(y)), cols])
        coef = np.linalg.lstsq(x[past], (y - full)[past], rcond=None)[0]
        new[now] = full[now] + x[now] @ coef
    pred = np.where(np.isin(season, B_TESTS), full, np.nan)
    big = (y >= 5) & ~np.isnan(pred)
    w, inv = F.clusters(ids[big], draws)
    n = w.shape[1]
    low0 = np.bincount(inv, (y - pred)[big], n)
    low1 = np.bincount(inv, (y - new)[big], n)
    cnt = np.bincount(inv, minlength=n)
    cut = (w @ (low0 - low1)) / (w @ cnt)
    return {
        "eligible": F.gain(y, pred, new, ids, season, mask=eligible, draws=draws),
        "all": F.gain(y, pred, new, ids, season, draws=draws),
        "low_before": float((y - pred)[big].mean()),
        "low_after": float((y - new)[big].mean()),
        "low_cut": (float((low0 - low1).sum() / cnt.sum()), *np.percentile(cut, [5, 95]).tolist()),
        "preds": new,
    }


def star_ships(s: dict) -> bool:
    """The claim as worded: the miss on 5%+ deals shrinks (interval above zero) without the
    error over all deals getting worse."""
    return s["low_cut"][1] > 0 and s["all"]["gain"] >= 0


# ---------------- the gate ----------------
def gate_test(g: pl.DataFrame, y_team: np.ndarray | None = None) -> dict:
    """I1143. The change in snap share from t-1 to t, treated less matched controls."""
    y = g["y_team"].to_numpy() if y_team is None else y_team
    ids = g["gsis_id"].to_numpy()
    s1 = g["share_1"].to_numpy()
    s2 = g["share_2"].to_numpy().astype(float)
    ti, ci = G.match(g, G.EFFECT_MATCH)
    effect = G.mean_ci(G.difference(y - s1, ti, ci), ids[ti])
    level = G.mean_ci(G.difference(y, ti, ci), ids[ti])
    have = g.with_row_index("row").filter(pl.col("share_3").is_not_null() & pl.col("share_2").is_not_null())
    rows = have["row"].to_numpy()
    pt, pc = G.match(have.drop("row"), G.TREND_MATCH)
    trend = G.mean_ci(G.difference((s1 - s2)[rows], pt, pc), ids[rows][pt])
    return {
        "effect": effect, "level": level, "trend": trend, "matched": len(ti),
        "treated": int(g["treated"].sum()), "rows": (ti, ci),
    }  # fmt: skip


def gate_holds(r: dict) -> bool:
    return r["effect"][2] < 0 and r["trend"][1] <= 0 <= r["trend"][2]
