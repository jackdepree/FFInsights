"""Batch C3, I737: does a player's code drift toward the teammates who arrived?

Workers sometimes pick up the habits of new colleagues. Roles-archetypes v2 places every player on eight shared codes: numbers that describe how he is used. This card asks whether a player who stays on his team moves, the next season, toward the codes of the new arrivals at his position.

Odds: "12%; slope +0.05 (80% -0.02 to +0.12)". Holds if the drift's slope is positive with an interval above zero on 3+ codes.

Pass rule (written before the run): PASS if 3 or more of the 6 codes are clear: slope above 0, its 90% interval above 0, and larger than all 19 shuffled copies. Otherwise FAIL.
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from n17_common import Out  # noqa: E402
from pcf.config import get_config  # noqa: E402

HERE = Path(__file__).parent
c = pl.col
KEYS = [k for k in range(2, 8)]
CODES = [f"v{k}" for k in KEYS]
COLS = ["gsis_id", "season", "team", "pos"] + [f"{p}{k}" for k in KEYS for p in ("a", "v")]


def parts(frame: pl.DataFrame, k: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The stayer change, the arrival gap and his own drift back to the position mean."""
    use = frame.filter(c(f"a{k}") >= 0.5)
    dv = (use[f"v{k}_n"] - use[f"v{k}"]).to_numpy()
    gap = (use[f"av{k}"] - use[f"v{k}"]).to_numpy()
    own = (use[f"v{k}"] - use[f"posv{k}"]).to_numpy()
    return dv, gap, own


def fit(dv: np.ndarray, gap: np.ndarray, own: np.ndarray) -> np.ndarray:
    A = np.column_stack([np.ones(len(dv)), gap, own])
    return np.linalg.lstsq(A, dv, rcond=None)[0]


def shuffled_means(am: pl.DataFrame, seed: int) -> pl.DataFrame:
    """Move arrival-mean team labels among teams with the same season and position."""
    rng = np.random.default_rng(seed)
    team = am["new_team"].to_numpy().copy()
    fs, pos = am["fs"].to_numpy(), am["pos"].to_numpy()
    for s in np.unique(fs):
        for p in np.unique(pos):
            idx = np.flatnonzero((fs == s) & (pos == p))
            if len(idx) > 1:
                team[idx] = rng.permutation(team[idx])
    return am.with_columns(pl.Series("new_team", team))


def main() -> None:
    out = Out("c3_i737_peer_drift")
    f = get_config().zone("outputs") / "roles-archetypes-v2" / "823d8d5969e24935b8f1e6c7d0af6458" / "history.parquet"
    try:
        h = pl.read_parquet(f).select(COLS)
    except Exception as exc:
        out(f"BLOCKED: history file missing or unreadable: {exc}")
        out.save()
        return

    nxt = h.select("gsis_id", (c("season") - 1).alias("season"), *[c(col).alias(f"{col}_n") for col in COLS[2:]])
    pairs = h.join(nxt, on=["gsis_id", "season"], how="inner")
    stayers = pairs.filter(c("team") == c("team_n")).with_columns(fs=c("season") + 1)
    arrivals = pairs.filter(c("team") != c("team_n")).select(
        "gsis_id", (c("season") + 1).alias("fs"), "pos",
        *[c(f"a{k}") for k in KEYS], *[c(f"v{k}") for k in KEYS], new_team="team_n",
    )
    out(f"stayer pairs: {stayers.height}; arrival rows: {arrivals.height}")
    if stayers.height != 5042 or arrivals.height != 1487:
        out("BLOCKED: reproduce counts differ")
        out.save()
        return

    am = arrivals.group_by("new_team", "fs", "pos").agg(*[c(code).mean().alias(f"a{code}") for code in CODES])
    pm = h.group_by("pos", "season").agg(*[c(code).mean().alias(f"pos{code}") for code in CODES])
    p_base = stayers.join(pm, on=["pos", "season"], how="left")
    p = p_base.join(am, left_on=["team", "fs", "pos"], right_on=["new_team", "fs", "pos"], how="inner")
    out(f"pairs with an arrival in the room: {p.height}")
    if p.height < 200:
        out("BLOCKED: fewer than 200 pairs after step 3")
        out.save()
        return

    season_rows: list[dict] = []
    clear_count = 0
    for k in KEYS:
        code = f"v{k}"
        use = p.filter(c(f"a{k}") >= 0.5)
        dv, gap, own = parts(p, k)
        beta = fit(dv, gap, own)
        b, drift = float(beta[1]), float(beta[2])

        pid = use["gsis_id"].to_numpy()
        u, inv = np.unique(pid, return_inverse=True)
        rng = np.random.default_rng(20261212)
        draws = []
        for _ in range(2000):
            w = np.bincount(rng.integers(0, len(u), len(u)), minlength=len(u))[inv]
            idx = np.repeat(np.arange(len(dv)), w)
            draws.append(float(fit(dv[idx], gap[idx], own[idx])[1]))
        lo, hi = np.quantile(draws, [0.05, 0.95])

        copies = []
        for i in range(19):
            sh = p_base.join(shuffled_means(am, 20261212 + i), left_on=["team", "fs", "pos"], right_on=["new_team", "fs", "pos"], how="inner")
            d2, g2, o2 = parts(sh, k)
            copies.append(float(fit(d2, g2, o2)[1]))
        best = max(copies)
        clear = bool(b > 0 and lo > 0 and b > best)
        clear_count += int(clear)
        out(f"{code}: rows {len(dv)}, b {b:+.4f} (90% {lo:+.4f} to {hi:+.4f}); c {drift:+.4f}; best copy {best:+.4f}; clear {'YES' if clear else 'no'}")
        out(f"  beats all 19 copies: {b > best}")

        for s in sorted(p["fs"].unique().to_list()):
            use_s = p.filter((c("fs") == s) & (c(f"a{k}") >= 0.5))
            ds, gs, os_ = parts(use_s, k)
            slope = float(fit(ds, gs, os_)[1]) if len(ds) >= 4 else float("nan")
            season_rows.append({"code": code, "season": int(s), "rows": len(ds), "slope": slope})

    pl.DataFrame(season_rows, schema=["code", "season", "rows", "slope"]).write_csv(HERE / "c3_i737_peer_drift_seasons.csv")
    out(f"clear codes: {clear_count} of 6")
    out(f"PASS RULE (3 or more of 6 codes clear): {'YES' if clear_count >= 3 else 'no'} ({clear_count} of 6)")
    out.save()


if __name__ == "__main__":
    main()
