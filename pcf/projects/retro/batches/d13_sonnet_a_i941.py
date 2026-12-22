# ruff: noqa: E501, I001
"""D13 Sonnet A, I941: a receiving-yards line's move and the player's snap-share miss (2024 only).
Bets and corrections: D13_sonnet_a_bets.md. Run from pcf/ with PCF_DATA_DIR set and PYTHONPATH=src;projects/retro/batches."""

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d13_sonnet_a_common import COPIES, DRAWS, SEED, Out, boot_ci, c, pct, table  # noqa: E402
from pcf.config import get_config  # noqa: E402

out = Out("d13_sonnet_a_i941")
RUN = "5a1155eaf7a94883a265e6d62b407e00"


def lines() -> pl.DataFrame:
    base = get_config().zone("outputs").parent
    d = pl.scan_parquet(base / "interim/espn_odds/props.parquet").filter(
        (c("season") == 2024) & c("market_name").str.starts_with("Total Receiving Yards") & ((c("open_line") % 1) == 0.5) & c("gsis_id").is_not_null()).collect()
    u = d.group_by("game_id", "gsis_id").agg(week=c("week").first(), stype=c("seasontype").first(), open=c("open_line").median(), cur=c("current_line").median(), position=c("position").first())
    u = u.with_columns(week=pl.when(c("stype") == 3).then(c("week") + 18).otherwise(c("week")), mv=c("cur") - c("open"))
    gl = pl.scan_parquet(base / "interim/espn_odds/game_lines.parquet").filter(c("season") == 2024).collect()
    tm = gl.group_by("game_id").agg(total_mv=(c("close_total") - c("open_total")).median())
    sd = u.group_by("gsis_id").agg(n=pl.len(), sd=c("cur").std()).filter((c("n") >= 5) & (c("sd") > 0))
    return u.join(sd, on="gsis_id").with_columns(z=c("mv") / c("sd")).join(tm, on="game_id", how="left")


def build() -> pl.DataFrame:
    base = get_config().zone("outputs")
    f = base / "participation" / "trees_week" / RUN / "history.parquet"
    h = pl.scan_parquet(f).filter(c("quantity") == "snap_share").collect().unique(["gsis_id", "game_id"], keep="last", maintain_order=True)
    pg = table("player_game", ("roster", "snaps", "stats"), [2024]).select("gsis_id", "game_id", share=c("offense_pct").fill_null(0.0))
    d = lines().join(h.select("gsis_id", "game_id", fc=c("q50")), on=["gsis_id", "game_id"]).join(pg, on=["gsis_id", "game_id"])
    d = d.with_columns(miss=100 * (c("share") - c("fc")), total_mv=c("total_mv").fill_null(0.0)).sort("gsis_id", "week")
    return d.with_columns(prev_z=c("z").shift(1).over("gsis_id"))


def X_of(d: pl.DataFrame) -> np.ndarray:
    pos = d["position"].to_numpy()
    cols = [np.ones(d.height), d["fc"].to_numpy()]
    for p in sorted(set(pos))[1:]:
        cols.append((pos == p).astype(float))
    return np.column_stack(cols)


def slope(Z: np.ndarray, x: np.ndarray, y: np.ndarray) -> float:
    Q, _ = np.linalg.qr(Z)
    xr, yr = x - Q @ (Q.T @ x), y - Q @ (Q.T @ y)
    return float(xr @ yr / (xr @ xr))


def ci(Z, x, y, games, seed=SEED):
    Q, _ = np.linalg.qr(Z)
    xr, yr = x - Q @ (Q.T @ x), y - Q @ (Q.T @ y)
    _, g = np.unique(games, return_inverse=True)
    G = g.max() + 1
    sxy, sxx = np.bincount(g, xr * yr, G), np.bincount(g, xr * xr, G)
    w = np.random.default_rng(seed).multinomial(G, np.full(G, 1 / G), size=DRAWS)
    b = (w @ sxy) / (w @ sxx)
    r = float(xr @ yr / np.sqrt((xr @ xr) * (yr @ yr)))
    return float(xr @ yr / (xr @ xr)), float(np.quantile(b, 0.05)), float(np.quantile(b, 0.95)), r


def copies(d, Z, y):
    res = []
    week = d["week"].to_numpy()
    z = d["z"].to_numpy()
    for k in range(1, COPIES + 1):
        rng = np.random.default_rng(SEED + k)
        zz = z.copy()
        for w in np.unique(week):
            m = np.flatnonzero(week == w)
            zz[m] = z[rng.permutation(m)]
        res.append(slope(Z, zz, y))
    return res


def main() -> None:
    d = build()
    out(f"Player-games with a main receiving line, an own-line sd (5+ lines) and a participation forecast: {d.height:,} (weeks {d['week'].min()}-{d['week'].max()}); moved {(d['mv'] != 0).mean():.0%}; sd of z {d['z'].std():.2f}; mean snap-share miss {d['miss'].mean():+.2f} points (sd {d['miss'].std():.1f})")
    Z, y, z = X_of(d), d["miss"].to_numpy(), d["z"].to_numpy()
    games = d["game_id"].to_numpy()
    b, lo, hi, r = ci(Z, z, y, games)
    out(f"MAIN partial slope: {b:+.3f} points of snap share per sd of move (90% {lo:+.3f} to {hi:+.3f}), partial r {r:+.3f}")
    cop = copies(d, Z, y)
    out(f"19 copies (move shuffled within week): max {max(cop):+.3f}, min {min(cop):+.3f}")
    halves = {}
    for name, m in (("weeks 1-9", d["week"] <= 9), ("weeks 10 on", d["week"] > 9)):
        dd = d.filter(m)
        bb, l2, h2, _ = ci(X_of(dd), dd["z"].to_numpy(), dd["miss"].to_numpy(), dd["game_id"].to_numpy())
        halves[name] = bb
        out(f"  {name} ({dd.height:,}): {bb:+.3f} ({l2:+.3f} to {h2:+.3f})")
    out.season("half_slope", {1: halves["weeks 1-9"], 2: halves["weeks 10 on"]})
    pv = d.filter(c("prev_z").is_not_null())
    bp, lp, hp, _ = ci(X_of(pv), pv["prev_z"].to_numpy(), pv["miss"].to_numpy(), pv["game_id"].to_numpy())
    bs, *_ = ci(X_of(pv), pv["z"].to_numpy(), pv["miss"].to_numpy(), pv["game_id"].to_numpy())
    out(f"Placebo, previous game's move ({pv.height:,}): {bp:+.3f} ({lp:+.3f} to {hp:+.3f}); this week's move on the same rows {bs:+.3f}")
    tm = d["total_mv"].to_numpy()
    zn = z - np.polyval(np.polyfit(tm, z, 1), tm)
    bn, ln, hn, _ = ci(Z, zn, y, games)
    out(f"Net of the game total's move: {bn:+.3f} ({ln:+.3f} to {hn:+.3f})")
    # who drives it: rows he did not play
    pl_ = d.filter(c("share") > 0)
    bq, lq, hq, _ = ci(X_of(pl_), pl_["z"].to_numpy(), pl_["miss"].to_numpy(), pl_["game_id"].to_numpy())
    out(f"Only games he played ({pl_.height:,}; added reading): {bq:+.3f} ({lq:+.3f} to {hq:+.3f})")
    ok_main = b >= 0.5 and lo > 0 and b > max(cop) and b > bp
    # planted: +2 points for the top quartile of z among moved lines
    thr = float(d.filter(c("mv") != 0)["z"].quantile(0.75))
    top = (d["z"] >= thr).to_numpy().astype(float)
    diff = lambda yy: float(yy[top == 1].mean() - yy[top == 0].mean())  # noqa: E731
    yp = y + 2 * top
    bpl = slope(Z, z, yp)
    cp = copies(d, Z, yp)
    out(f"PLANT +2 points to the top quartile (z >= {thr:.2f}, {int(top.sum())} rows): difference top against rest moves {diff(yp) - diff(y):+.2f} (window 1 to 3); slope {b:+.3f} -> {bpl:+.3f}; beats all copies: {'yes' if bpl > max(cp) else 'no'} (copies max {max(cp):+.3f})")

    # crude forecaster's receiving yards: fit the miss on weeks 1-9, score weeks 10 on
    from pcf.baselines.crude import yardstick as Y

    board = Y.load_board("receiving", "next")
    fc = board.forecast(()).filter(c("season") == 2024).select("gsis_id", "game_id", resid=c("y") - c("mean"))
    e = d.join(fc, on=["gsis_id", "game_id"])
    tr, te = e.filter(c("week") <= 9), e.filter(c("week") > 9)
    a = np.column_stack([np.ones(tr.height), tr["z"].to_numpy()])
    coef = np.linalg.lstsq(a, tr["resid"].to_numpy(), rcond=None)[0]
    base_c = tr["resid"].mean()
    se0 = (te["resid"].to_numpy() - base_c) ** 2
    se1 = (te["resid"].to_numpy() - (coef[0] + coef[1] * te["z"].to_numpy())) ** 2
    g, gl, gh = boot_ci(se1, se0, groups=te["game_id"].to_numpy())
    out(f"Crude receiving miss ({tr.height:,} fit, {te.height:,} scored): slope {coef[1]:+.2f} yards per sd; squared-error gain {pct(g)} (90% {pct(gl)} to {pct(gh)})")
    out(f"PASS RULE, snap share (>= 0.5 points per sd, above zero, above copies and placebo): {'YES' if ok_main else 'NO'}; crude part (>= +0.3%, above zero): {'YES' if g >= 0.003 and gl > 0 else 'NO'}")
    out.save()


if __name__ == "__main__":
    main()
