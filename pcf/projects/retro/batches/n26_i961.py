# ruff: noqa: E501
"""N26, I961 then I710: a QB rushing row (carries per team game), then qb-talent's carry share in its yards.
Rules: N26_bets.md. Run from pcf/: PYTHONPATH=src PCF_DATA_DIR=<main>/pcf/data python projects/retro/batches/n26_i961.py"""

from __future__ import annotations

import glob
import warnings

import numpy as np
import polars as pl

import n26_common as N  # noqa: F401  (seal)
import n10b_measures as T
from pcf.baselines.crude import yardstick as Y
from pcf.experts.qb_talent.share import carry_share_before

warnings.filterwarnings("ignore")
c = pl.col
KS, WINDOW, SEEDS = (2, 4, 8, 16), 16, (1, 2, 3, 4, 5)
WALK, TEST, EARLY = list(range(2017, N.LAST + 1)), list(range(2019, N.LAST + 1)), [2017, 2018]
out = N.Out("n26_i961")
out(f"== N26, I961 and I710. Started {N.now()}")

board = Y.load_board("qb_rushing", "next")
rows = board.features.select("gsis_id", "game_id", "season", "week", "part_play").join(
    board.outcomes.select("gsis_id", "game_id", yards="y"), on=["gsis_id", "game_id"], how="left", maintain_order="left")
assert rows["yards"].null_count() == 0

# ---- every earlier QB game (strictly before the row's week enters)
sched = T.part("team_game", "schedule", range(2010, N.LAST + 1)).select("game_id", "season", c("week").cast(pl.Int32), "game_type").unique("game_id")
st = T.part("player_game", "stats", range(2010, N.LAST + 1)).drop("season", "week", strict=False)
st = st.join(sched.filter(c("game_type") == "REG"), on="game_id").filter(c("gsis_id").is_in(rows["gsis_id"].unique()))
st = st.with_columns(chances=c("attempts").fill_null(0) + c("sacks_suffered").fill_null(0) + c("carries").fill_null(0),
                     carries=c("carries").fill_null(0), rushing_yards=c("rushing_yards").fill_null(0))
played = st.filter(c("chances") > 0).with_columns(t=c("season") * 100 + c("week")).sort("gsis_id", "t")
rows = rows.join(st.select("gsis_id", "game_id", "carries"), on=["gsis_id", "game_id"], how="left", maintain_order="left")
out(f"  board rows {rows.height:,}; with a stats row {1 - rows['carries'].null_count() / rows.height:.3f}; QB games read {played.height:,} (seasons {played['season'].min()}-{played['season'].max()})")
rows = rows.with_columns(c("carries").fill_null(0))
yards_check = rows.join(st.select("gsis_id", "game_id", "rushing_yards"), on=["gsis_id", "game_id"], how="left")
out(f"  board's yards against the stats table: mean absolute difference {float((yards_check['yards'] - yards_check['rushing_yards'].fill_null(0)).abs().mean()):.4f} yards")

hist = {i: (d["t"].to_numpy(), d["carries"].to_numpy().astype(float), d["rushing_yards"].to_numpy().astype(float),
            d["chances"].to_numpy().astype(float)) for (i,), d in played.group_by(["gsis_id"], maintain_order=True)}
n_row = rows.height
games_n, car16, yds16, car4, share = (np.full(n_row, np.nan) for _ in range(5))
starts = played.filter(c("attempts") >= 5)  # the share's games, as the yardstick's test of it used
shist = {i: (d["t"].to_numpy(), d["carries"].to_numpy().astype(float), d["chances"].to_numpy().astype(float))
         for (i,), d in starts.group_by(["gsis_id"], maintain_order=True)}
for k, (i, s, w) in enumerate(rows.select("gsis_id", "season", "week").iter_rows()):
    t_row = s * 100 + w
    games_n[k] = 0
    if i in hist:
        t, car, yds, _ = hist[i]
        hi = int(np.searchsorted(t, t_row, side="left"))
        if hi:
            lo = max(hi - WINDOW, 0)
            games_n[k], car16[k], yds16[k] = hi - lo, car[lo:hi].sum(), yds[lo:hi].sum()
            car4[k] = car[max(hi - 4, 0):hi].mean()
    if i in shist:
        t, car, ch = shist[i]
        hi = int(np.searchsorted(t, t_row, side="left"))
        lo = max(hi - WINDOW, 0)
        if hi - lo >= 4 and ch[lo:hi].sum() > 0:
            share[k] = car[lo:hi].sum() / ch[lo:hi].sum()

pkg = carry_share_before(starts.select(id="gsis_id", season="season", week="week", carries="carries", chances="chances"))
chk = rows.with_columns(mine=pl.Series(share).fill_nan(None)).join(pkg, left_on=["gsis_id", "season", "week"], right_on=["id", "season", "week"])
out(f"  share against the package's carry_share_before on {chk.height:,} rows: largest difference {float((chk['mine'] - chk['carry_share']).abs().max()):.6f}; covered {np.isfinite(share).mean():.3f} of rows")

season, week = rows["season"].to_numpy(), rows["week"].to_numpy()
pp, car, yds = rows["part_play"].to_numpy().astype(float), rows["carries"].to_numpy().astype(float), rows["yards"].to_numpy().astype(float)
cluster = season * 100 + week


def averages(s):
    """QB carries a game played and yards a carry, from games before season s."""
    g = played.filter(c("season") < s)
    return float(g["carries"].mean()), float(g["rushing_yards"].sum() / g["carries"].sum())


def pulled(s, k):
    avg_c, avg_y = averages(s)
    n = games_n
    w = n / (n + k)
    per_game = np.where(n > 0, w * np.nan_to_num(car16 / np.maximum(n, 1)) + (1 - w) * avg_c, avg_c)
    with np.errstate(invalid="ignore", divide="ignore"):
        ypc = np.where(np.nan_to_num(car16) > 0, w * np.nan_to_num(yds16 / car16) + (1 - w) * avg_y, avg_y)
    obvious = np.where(n > 0, np.nan_to_num(car4), avg_c)
    return pp * per_game, pp * per_game * ypc, pp * obvious


def line(X, y, s):
    """Fit on board rows of seasons before s, predict season s."""
    tr, te = season < s, season == s
    b = N.M.ols(X[tr], y[tr])
    return np.clip(N.M.predict(b, X[te]), 0, None), N.M.predict(b, X[tr])


# ====================================================================== I961: the row
row_c, obv_c, K_OF = np.full(n_row, np.nan), np.full(n_row, np.nan), {}
prod, prod_y = np.zeros(n_row), np.zeros(n_row)
for s in WALK:
    tr, te = season < s, season == s
    fits = {k: line(pulled(s, k)[0][:, None], car, s) for k in KS}
    K_OF[s] = min(KS, key=lambda k: float(((fits[k][1] - car[tr]) ** 2).mean()))
    row_c[te] = fits[K_OF[s]][0]
    obv_c[te] = line(pulled(s, K_OF[s])[2][:, None], car, s)[0]
out("\n== I961, the row: squared error on carries. Pull k by season: " + " ".join(f"{s % 100}:{k}" for s, k in K_OF.items()))
for label, seasons in (("2019-2024", TEST), ("2017-2018", EARLY)):
    m = np.isin(season, seasons)
    g = N.gain((row_c[m] - car[m]) ** 2, (obv_c[m] - car[m]) ** 2, cluster[m], season[m])
    out(f"  row against the obvious count, {label}: {N.txt(g)}; {N.seas(g[3])}; {int(m.sum()):,} rows")
    out(f"    mean absolute miss: row {np.abs(row_c[m] - car[m]).mean():.3f} carries, obvious {np.abs(obv_c[m] - car[m]).mean():.3f}; mean actual {car[m].mean():.2f}")
    N.keep(out, f"I961 carries {label}", g)


# ====================================================================== I710: the share in the row's yards
def yards_walk(extra=None, y=yds):
    """The row's yards: a line on product, product x yards a carry, and `extra` if given."""
    pred = np.full(n_row, np.nan)
    for s in WALK:
        a, b, _ = pulled(s, K_OF[s])
        cols = [a, b]
        if extra is not None:
            cols.append(np.where(np.isfinite(extra), extra, np.nanmedian(extra[season < s])))
        pred[season == s] = line(np.column_stack(cols), y, s)[0]
    return pred


def score(a, b, seasons, y=yds):
    m = np.isin(season, seasons)
    return N.gain((a[m] - y[m]) ** 2, (b[m] - y[m]) ** 2, cluster[m], season[m])


def moved(x, seed):
    """x moved among QBs of the same week."""
    rng, v = np.random.default_rng(seed), x.copy()
    for t in np.unique(cluster):
        ix = np.flatnonzero(cluster == t)
        v[ix] = x[rng.permutation(ix)]
    return v


base_y, with_y = yards_walk(), yards_walk(share)
out("\n== I710, the bet: the row's yards with the carry share against without")
for label, seasons in (("2019-2024", TEST), ("2017-2018 (reversal check)", EARLY)):
    g = score(with_y, base_y, seasons)
    out(f"  {label}: {N.txt(g)}; {N.seas(g[3])}")
    N.keep(out, f"I710 share in the row {label[:9]}", g)
copies = [score(yards_walk(moved(share, N.SEED + k)), base_y, TEST)[0] for k in range(N.COPIES)]
out(f"  19 copies (share moved within week): best {N.pct(max(copies))}, mean {N.pct(float(np.mean(copies)))}")

# planted: a shuffled twin of the share
twin = moved(share, N.SEED + 500)
z = np.where(np.isfinite(twin), twin, np.nanmedian(twin))
z = (z - z.mean()) / z.std()
m = np.isin(season, TEST)
a = float(np.sqrt(0.02 * np.mean((base_y[m] - yds[m]) ** 2)))
planted = yds + a * z
for label, y in (("planted 2%", planted), ("nothing planted", yds)):
    g = score(yards_walk(twin, y), yards_walk(None, y), TEST, y)
    out(f"  {label}: the twin adds {N.txt(g)}")

# ====================================================================== beside what is used today
out("\n== Beside today's forecast, 2019-2024 (squared error on yards)")
saved = pl.read_parquet(glob.glob(str(N.data_dir() / "outputs" / "crude-forecaster" / "qb_rushing_next_lasso" / "*" / "history.parquet"))[0])
pub = rows.join(saved.select("gsis_id", "game_id", pub="mean"), on=["gsis_id", "game_id"], how="left", maintain_order="left")["pub"].to_numpy()
assert np.isfinite(pub[m]).all()
for label, x in (("the row without the share", base_y), ("the row with the share", with_y)):
    g = score(x, pub, TEST)
    out(f"  {label} against the published crude forecast: {N.txt(g)}; {N.seas(g[3])}")
    N.keep(out, f"I710 {label} vs published", g)

row_in = np.where(np.isfinite(row_c), row_c, pulled(2017, 8)[0])  # 2016 has no earlier fit: the raw product
added = board.features.with_columns(
    qb_row=pl.Series(row_in),
    carry_share=pl.Series(np.where(np.isfinite(share), share, np.nanmedian(share[season <= 2018]))),
)


def seeds(extra, feats=None):
    runs = [board.forecast((), extra=extra, feats=feats, seed=sd).sort("gsis_id", "game_id") for sd in SEEDS]
    mean = np.mean([r["mean"].to_numpy() for r in runs], axis=0)
    j = rows.join(runs[0].select("gsis_id", "game_id").with_columns(p=pl.Series(mean)), on=["gsis_id", "game_id"], how="left", maintain_order="left")
    return j["p"].to_numpy()


crude = seeds([])
out(f"  the crude forecast rerun here (five seeds) against the saved one: mean absolute difference {np.abs(crude[m] - pub[m]).mean():.3f} yards")
for label, extra in (("the share", ["carry_share"]), ("the row's carries", ["qb_row"]), ("the row's carries and the share", ["qb_row", "carry_share"])):
    g = score(seeds(extra, added), crude, TEST)
    out(f"  crude + {label} against crude: {N.txt(g)}; {N.seas(g[3])}")
    N.keep(out, f"I710 crude + {label}", g)

for label, x in (("published crude", pub), ("row without share", base_y), ("row with share", with_y)):
    out(f"  root mean squared miss, {label}: {np.sqrt(np.mean((x[m] - yds[m]) ** 2)):.2f} yards")
out(f"\n== Finished {N.now()}")
out.save()
