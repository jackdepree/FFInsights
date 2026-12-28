"""market, second look (2026-12-08): eight more places the closing line might be wrong (I680-I687) and
one sweep with a shuffled null (I688). Odds and pass rules: projects/IDEAS.md, commit 75240ba, before the run.

Targets: the margin beyond the closing spread (home side for game-level tests) and the total beyond the
closing total; the second outcome is the margin beyond Elo (2016-2024). Every interval is 90%, from
resampled games (or weeks, where the games of a week share news).

Run from pcf/:  python projects/market/explore/second_look.py
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import gzip  # noqa: E402
import json  # noqa: E402
import statistics  # noqa: E402
import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402
from sklearn.linear_model import LassoCV  # noqa: E402
from sklearn.model_selection import GroupKFold  # noqa: E402

from pcf.config import get_config  # noqa: E402

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1] / "retro" / "batches"))
from d9_common import SHIP, games, hist, job_sums, ratings  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
RAWZ = get_config().zone("raw")
RAW = RAWZ / "nflverse"
LAST = 2024
DRAWS = 1000
SD = 13.2
RNG = np.random.default_rng(20261208)
LINES: list[str] = []


def out(s=""):
    print(s, flush=True)
    LINES.append(s)


def f(t, d=2):
    return f"{t[0]:+.{d}f} ({t[1]:+.{d}f} to {t[2]:+.{d}f})"


def _groups(clusters):
    u, inv = np.unique(clusters, return_inverse=True)
    return [np.flatnonzero(inv == k) for k in range(len(u))]


def ols(y, X, clusters, names):
    """OLS with an intercept; each coefficient with a 90% interval from resampled clusters."""
    X = np.asarray(X, dtype=float).reshape(len(y), -1)
    X1 = np.column_stack([np.ones(len(y)), X])
    b = np.linalg.lstsq(X1, y, rcond=None)[0]
    g = _groups(clusters)
    bs = np.array([np.linalg.lstsq(X1[i], y[i], rcond=None)[0] for i in (np.concatenate([g[k] for k in RNG.integers(0, len(g), len(g))]) for _ in range(DRAWS))])
    return {n: (float(b[j + 1]), *np.quantile(bs[:, j + 1], [0.05, 0.95]).tolist()) for j, n in enumerate(names)}


def mean_ci(x, clusters):
    g = _groups(clusters)
    bs = [x[np.concatenate([g[k] for k in RNG.integers(0, len(g), len(g))])].mean() for _ in range(DRAWS)]
    return float(x.mean()), *np.quantile(bs, [0.05, 0.95]).tolist()


def z(s: pl.Expr) -> pl.Expr:
    return (s - s.mean()) / s.std()


DIV = {
    "AFC East": ["BUF", "MIA", "NE", "NYJ"], "AFC North": ["BAL", "CIN", "CLE", "PIT"], "AFC South": ["HOU", "IND", "JAX", "TEN"],
    "AFC West": ["DEN", "KC", "LV", "OAK", "LAC", "SD"], "NFC East": ["DAL", "NYG", "PHI", "WAS"], "NFC North": ["CHI", "DET", "GB", "MIN"],
    "NFC South": ["ATL", "CAR", "NO", "TB"], "NFC West": ["ARI", "LA", "STL", "SF", "SEA"],
}  # fmt: skip
DIV_OF = {t: d for d, ts in DIV.items() for t in ts}
TZ = {**{t: "P" for t in ["SEA", "SF", "OAK", "LV", "LA", "LAC", "SD"]}, **{t: "M" for t in ["DEN", "ARI"]},
      **{t: "C" for t in ["CHI", "GB", "MIN", "KC", "DAL", "HOU", "NO", "TEN", "STL"]}}  # fmt: skip

# ---------------------------------------------------------------- frames
raw = pl.scan_parquet(sorted((RAW / "schedules").rglob("*.parquet"))[0]).filter((c("season") <= LAST) & (c("game_type") == "REG")).select(
    "game_id", "gametime", "weekday", "div_game", "referee", "home_moneyline", "away_moneyline", "home_rest", "away_rest").collect()
g = games(1999, LAST).filter(c("location") != "Neutral").drop_nulls("spread_line").drop("home_rest", "away_rest").join(raw, on="game_id", how="left")
elo = hist("elo").filter((c("quantity") == "home_margin") & (c("game_id").str.slice(0, 4).cast(pl.Int32) <= LAST)).select("game_id", elo=c("mean"))
g = g.join(elo, on="game_id", how="left").with_columns(
    res=c("margin") - c("spread_line"), res_elo=c("margin") - c("elo"), tot=(c("home_score") + c("away_score")).cast(pl.Float64))
g = g.with_columns(tres=c("tot") - c("total_line"), wk=c("sw"))
out(f"games 1999-2024 with a closing spread, neutral sites out: {g.height:,}; with Elo (2016-2024): {g['elo'].is_not_null().sum():,}")

# team-game frame (for standings, form)
tg = pl.concat([
    g.select("game_id", "season", "week", team="home_team", opp="away_team", pts=c("home_score"), opp_pts=c("away_score")),
    g.select("game_id", "season", "week", team="away_team", opp="home_team", pts=c("away_score"), opp_pts=c("home_score")),
])  # fmt: skip
# every regular-season game (neutral and spreadless ones too) for the standings
allg = games(1999, LAST)
tg_all = pl.concat([
    allg.select("game_id", "season", "week", team="home_team", pts=c("home_score"), opp_pts=c("away_score")),
    allg.select("game_id", "season", "week", team="away_team", pts=c("away_score"), opp_pts=c("home_score")),
]).with_columns(w=pl.when(c("pts") > c("opp_pts")).then(1.0).when(c("pts") == c("opp_pts")).then(0.5).otherwise(0.0))  # fmt: skip

# ================================================================ I680: books disagree
out("\n== I680: books disagree (ESPN's books, 2022-2023: 2024 has ESPN BET only)")
NOT_BOOKS = {"accuscore", "teamrankings", "consensus"}
AB = {"LAR": "LA", "WSH": "WAS", "JAC": "JAX"}
rows = []
for y in (2022, 2023):
    for p in sorted((RAWZ / "espn_odds" / f"season={y}").glob("*.json.gz")):
        with gzip.open(p) as fh:
            d = json.load(fh)
        e = d["event"]
        if e.get("seasontype") != 2:
            continue
        for it in d["odds"].get("items", []):
            nm = it.get("provider", {}).get("name") or ""
            if "Live" in nm or nm in NOT_BOOKS or it.get("spread") is None:
                continue
            rows.append({"season": y, "week": e["week"], "home_team": AB.get(e["home"], e["home"]), "away_team": AB.get(e["away"], e["away"]),
                         "book": nm, "hm": -float(it["spread"]), "ou": it.get("overUnder")})  # fmt: skip
bk = pl.DataFrame(rows).with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32))
bk = bk.join(g.select("game_id", "season", "week", "home_team", "away_team", "margin", "spread_line", "elo", "wk"), on=["season", "week", "home_team", "away_team"], how="inner")
out(f"book lines matched: {bk.height:,} on {bk['game_id'].n_unique()} games; r(book's home margin, nflverse close) {np.corrcoef(bk['hm'], bk['spread_line'])[0, 1]:+.3f}")
gm = bk.group_by("game_id").agg(med=c("hm").median(), lo=c("hm").min(), hi=c("hm").max(), n=pl.len(), margin=c("margin").first(), elo=c("elo").first(), wk=c("wk").first())
gm = gm.with_columns(rng=c("hi") - c("lo"), res=c("margin") - c("med"))
out(f"books a game: median {gm['n'].median():.0f}; games where the books span 1+ point: {(gm['rng'] >= 1).sum()} of {gm.height}; 0.5 points: {(gm['rng'] >= 0.5).sum()}")
dev = bk.join(gm.select("game_id", "med", "res"), on="game_id").with_columns(d=c("hm") - c("med"))
far = dev.sort(c("d").abs(), descending=True).unique("game_id", keep="first").filter(c("d").abs() >= 1)
if far.height >= 20:
    a = ols(far["res"].to_numpy(), far["d"].to_numpy(), far["wk"].to_numpy(), ["d"])
    side = far.with_columns(s=c("res") * c("d").sign())
    out(f"games with a book 1+ point off the median ({far.height}): the margin beyond the median per point the outlier leans {f(a['d'], 2)} (PASS RULE: above 0, clear; Claude 30%, ~0.5)")
    out(f"  in points toward the outlier's side {f(mean_ci(side['s'].to_numpy(), side['wk'].to_numpy()))}; which books: " + ", ".join(f"{b} {n}" for b, n in far.group_by("book").len().sort("len", descending=True).head(6).rows()))
    fe = far.drop_nulls("elo")
    if fe.height >= 20:
        out(f"  second outcome, the margin beyond Elo per point the outlier leans: {f(ols((fe['margin'] - fe['elo']).to_numpy(), fe['d'].to_numpy(), fe['wk'].to_numpy(), ['d'])['d'])}")
else:
    out(f"games with a book 1+ point off the median: {far.height}, too few to test")
half = dev.sort(c("d").abs(), descending=True).unique("game_id", keep="first").filter(c("d").abs() >= 0.5)
a = ols(half["res"].to_numpy(), half["d"].to_numpy(), half["wk"].to_numpy(), ["d"])
out(f"[looser] a book 0.5+ off the median ({half.height} games): per point {f(a['d'], 2)}")
out("each book's own lean against the median, per point (books with 40+ games off the median):")
for b, s_ in sorted(dev.filter(c("d") != 0).partition_by("book", as_dict=True).items()):
    if s_.height >= 40:
        out(f"  {b[0]:<32} {s_.height:>4} games  {f(ols(s_['res'].to_numpy(), s_['d'].to_numpy(), s_['wk'].to_numpy(), ['d'])['d'])}")

# ================================================================ I681: spread against moneyline
out("\n== I681: the spread and the moneyline disagree (2007-2024)")


def implied(ml: pl.Expr) -> pl.Expr:
    return pl.when(ml < 0).then(-ml / (-ml + 100)).otherwise(100 / (ml + 100))


m = g.filter(c("season") >= 2007).drop_nulls(["home_moneyline", "away_moneyline"]).with_columns(ph=implied(c("home_moneyline")), pa=implied(c("away_moneyline")))
m = m.with_columns(p_ml=c("ph") / (c("ph") + c("pa")), win=pl.when(c("margin") > 0).then(1.0).when(c("margin") == 0).then(0.5).otherwise(0.0))
# the spread's win chance: a logistic fit of the win on the spread, on 2007-2012 only (earlier seasons, W27)
fit = m.filter(c("season") <= 2012)
xs, ys = fit["spread_line"].to_numpy(), fit["win"].to_numpy()
b0, b1 = 0.0, 0.15
for _ in range(50):  # Newton's method for a two-term logistic
    p = 1 / (1 + np.exp(-(b0 + b1 * xs)))
    W = p * (1 - p)
    H = np.array([[W.sum(), (W * xs).sum()], [(W * xs).sum(), (W * xs * xs).sum()]])
    gr = np.array([(ys - p).sum(), ((ys - p) * xs).sum()])
    b0, b1 = np.array([b0, b1]) + np.linalg.solve(H, gr)
m = m.with_columns(p_sp=1 / (1 + (-(b0 + b1 * c("spread_line"))).exp())).with_columns(gap=c("p_ml") - c("p_sp"), wr=c("win") - c("p_sp"))
t = m.filter(c("season") >= 2013)
out(f"spread to win chance (fit 2007-2012): {b1:.3f} a point; gap sd {t['gap'].std() * 100:.1f} points of win chance; 2013-2024 games {t.height}")
a = ols(t["wr"].to_numpy(), t["gap"].to_numpy(), t["wk"].to_numpy(), ["gap"])
out(f"wins beyond the spread's chance per point of (moneyline less spread) chance: {f(a['gap'], 2)} (1 = the moneyline is right, 0 = the spread is; PASS RULE: above 0, clear; Claude 20%, ~1)")
a = ols(t["res"].to_numpy(), (t["gap"] * 100).to_numpy(), t["wk"].to_numpy(), ["gap"])
out(f"  the margin beyond the spread per point of win-chance gap: {f(a['gap'], 3)}")
big = t.filter(c("gap").abs() >= 0.03).with_columns(s=pl.when(c("gap") > 0).then(c("wr")).otherwise(-c("wr")))
out(f"  games with a 3+ point gap ({big.height}): the side the moneyline likes wins {f(mean_ci(big['s'].to_numpy() * 100, big['wk'].to_numpy()), 1)} points beyond the spread's chance")

# ================================================================ I682: spread size, home underdogs
out("\n== I682: spread size and home underdogs (1999-2024)")
g2 = g.with_columns(bucket=pl.when(c("spread_line") < 0).then(pl.lit("home underdog"))
                    .when(c("spread_line") <= 3).then(pl.lit("home fav 0-3")).when(c("spread_line") <= 7).then(pl.lit("home fav 3.5-7"))
                    .when(c("spread_line") <= 10).then(pl.lit("home fav 7.5-10")).otherwise(pl.lit("home fav 10.5+")))  # fmt: skip
for (b,), s_ in sorted(g2.partition_by("bucket", as_dict=True).items()):
    cov = s_.filter(c("res") != 0)
    out(f"  {b:<17} {s_.height:>5} games: home margin beyond the close {f(mean_ci(s_['res'].to_numpy(), s_['wk'].to_numpy()))}; home covers {(cov['res'] > 0).mean():.3f}")
hd = g2.filter(c("bucket") == "home underdog")
out(f"PASS RULE (home underdogs beat the close, clear; Claude 20%, ~+0.3): {f(mean_ci(hd['res'].to_numpy(), hd['wk'].to_numpy()))}")
for lo, hi in ((1999, 2011), (2012, 2024)):
    s_ = hd.filter(c("season").is_between(lo, hi))
    out(f"  {lo}-{hi}: {f(mean_ci(s_['res'].to_numpy(), s_['wk'].to_numpy()))}")
he = hd.drop_nulls("elo")
out(f"  second outcome, home underdogs' margin beyond Elo (2016-2024): {f(mean_ci(he['res_elo'].to_numpy(), he['wk'].to_numpy()))}")
fav = g.with_columns(fres=c("res") * c("spread_line").sign()).filter(c("spread_line") != 0)
out(f"  the favourite's margin beyond the close per point of spread: {f(ols(fav['fres'].to_numpy(), fav['spread_line'].abs().to_numpy(), fav['wk'].to_numpy(), ['a'])['a'], 3)}")

# ================================================================ I683: travel, body clock, rest
out("\n== I683: travel, body clock and rest (1999-2024)")
d_ = g.with_columns(
    tz_h=c("home_team").replace_strict(TZ, default="E"), tz_a=c("away_team").replace_strict(TZ, default="E"),
    rest_d=(c("home_rest") - c("away_rest")).clip(-7, 7).cast(pl.Float64)).drop_nulls("rest_d")  # fmt: skip
d_ = d_.with_columns(
    west_early=((c("tz_a") == "P") & (c("tz_h") == "E") & (c("gametime") <= "13:05")).cast(pl.Float64),
    west_night=((c("tz_a") == "P") & (c("tz_h") == "E") & (c("gametime") >= "20:00")).cast(pl.Float64),
    east_late=((c("tz_a") == "E") & (c("tz_h") == "P") & (c("gametime") >= "16:00")).cast(pl.Float64),
    bye=((c("home_rest") >= 13).cast(pl.Float64) - (c("away_rest") >= 13).cast(pl.Float64)),
    short=((c("home_rest") <= 5).cast(pl.Float64) - (c("away_rest") <= 5).cast(pl.Float64)))  # fmt: skip
names = ["west_early", "west_night", "east_late", "bye", "short", "rest_d"]
d_ = d_.with_columns(*[c(k).fill_null(0.0) for k in names])
out("counts: " + ", ".join(f"{k} {int((d_[k] != 0).sum())}" for k in names))
a = ols(d_["res"].to_numpy(), d_.select(names).to_numpy(), d_["wk"].to_numpy(), names)
out("home margin beyond the close, each factor beside the others (PASS RULE: west_early above 0 for home, short below 0, bye above 0; Claude 25%, ~0.5):")
for k in names:
    out(f"  {k:<11} {f(a[k])}")
de = d_.drop_nulls("elo")
a = ols(de["res_elo"].to_numpy(), de.select(names).to_numpy(), de["wk"].to_numpy(), names)
out("  second outcome, beyond Elo (2016-2024): " + "; ".join(f"{k} {f(a[k])}" for k in ("west_early", "bye", "short")))
for lo, hi in ((1999, 2011), (2012, 2024)):
    s_ = d_.filter(c("season").is_between(lo, hi))
    bb = ols(s_["res"].to_numpy(), s_.select(names).to_numpy(), s_["wk"].to_numpy(), names)
    out(f"  {lo}-{hi}: " + "; ".join(f"{k} {f(bb[k])}" for k in ("west_early", "bye", "short")))

# ================================================================ I684: late-season motivation
out("\n== I684: late-season motivation (2002-2024, the last four weeks)")
tg_all = tg_all.filter(c("season") >= 2002).with_columns(div=c("team").replace_strict(DIV_OF, default=None)).with_columns(conf=c("div").str.slice(0, 3))
st = []
for (s,), sg in tg_all.partition_by("season", as_dict=True).items():
    lw = int(sg["week"].max())
    ngames = int(sg.group_by("team").len()["len"].max())
    k = 7 if s >= 2020 else 6
    for wk in range(lw - 3, lw + 1):
        before = sg.filter(c("week") < wk).group_by("team", "div", "conf").agg(W=c("w").sum(), gp=pl.len())
        before = before.with_columns(mx=c("W") + (ngames - c("gp")))
        cut = before.with_columns(rk=c("W").rank("ordinal", descending=True).over("conf")).filter(c("rk") == k).select("conf", cutW=c("W"))
        lead = before.group_by("div").agg(leadW=c("W").max())
        # the best a division rival can still reach, for a clinch
        riv = before.join(before.select("div", t2="team", mx2="mx"), on="div").filter(c("team") != c("t2")).group_by("team").agg(rivmx=c("mx2").max())
        x = before.join(cut, on="conf").join(lead, on="div").join(riv, on="team")
        x = x.with_columns(elim=((c("mx") < c("cutW")) & (c("mx") < c("leadW"))), clinch=(c("W") > c("rivmx")))
        st.append(x.select("team", "elim", "clinch", season=pl.lit(s).cast(pl.Int32), week=pl.lit(wk).cast(pl.Int32)))
st = pl.concat(st)
lt = g.join(st.select("season", "week", home_team="team", h_elim="elim", h_clinch="clinch"), on=["season", "week", "home_team"], how="inner").join(
    st.select("season", "week", away_team="team", a_elim="elim", a_clinch="clinch"), on=["season", "week", "away_team"], how="inner")
lt = lt.with_columns(elim=c("h_elim").cast(pl.Float64) - c("a_elim").cast(pl.Float64), clinch=c("h_clinch").cast(pl.Float64) - c("a_clinch").cast(pl.Float64))
lt = lt.with_columns(nothing=(c("h_elim") | c("h_clinch")).cast(pl.Float64) - (c("a_elim") | c("a_clinch")).cast(pl.Float64))
out(f"games {lt.height}; team-games eliminated {int(lt['h_elim'].sum() + lt['a_elim'].sum())}, division clinched {int(lt['h_clinch'].sum() + lt['a_clinch'].sum())}")
a = ols(lt["res"].to_numpy(), lt["nothing"].to_numpy(), lt["wk"].to_numpy(), ["nothing"])
out(f"home margin beyond the close per (home has nothing to play for less away): {f(a['nothing'])} (PASS RULE: below 0, clear; Claude 30%, ~-1)")
a = ols(lt["res"].to_numpy(), lt.select("elim", "clinch").to_numpy(), lt["wk"].to_numpy(), ["elim", "clinch"])
out(f"  apart: eliminated {f(a['elim'])}; clinched the division {f(a['clinch'])}")
fw = lt.filter(c("week") == c("week").max().over("season"))
a = ols(fw["res"].to_numpy(), fw.select("elim", "clinch").to_numpy(), fw["wk"].to_numpy(), ["elim", "clinch"])
out(f"  the final week alone ({fw.height} games): eliminated {f(a['elim'])}; clinched {f(a['clinch'])}")
for lo, hi in ((2002, 2012), (2013, 2024), (2016, 2024)):
    s_ = lt.filter(c("season").is_between(lo, hi))
    out(f"  {lo}-{hi} ({s_.height} games): eliminated {f(ols(s_['res'].to_numpy(), s_.select('elim', 'clinch').to_numpy(), s_['wk'].to_numpy(), ['e', 'c'])['e'])}")
le = lt.drop_nulls("elo")
out(f"  second outcome, beyond Elo (2016-2024): {f(ols(le['res_elo'].to_numpy(), le['nothing'].to_numpy(), le['wk'].to_numpy(), ['n'])['n'])}")

# ================================================================ I685: referee crews
out("\n== I685: referees (2007-2024: last season's home penalty edge and penalty rate)")
fs = [str(p) for y in range(2006, LAST + 1) for p in sorted((RAW / "pbp" / f"season={y}").glob("*.parquet"))]
pen = pl.concat([pl.scan_parquet(p).select("game_id", "season", "season_type", "home_team", "penalty", "penalty_team", "penalty_yards") for p in fs], how="diagonal_relaxed")
pen = pen.filter((c("season") <= LAST) & (c("season_type") == "REG") & (c("penalty") == 1) & c("penalty_team").is_not_null()).group_by("game_id").agg(
    n=pl.len(), edge=(pl.when(c("penalty_team") != c("home_team")).then(c("penalty_yards")).otherwise(-c("penalty_yards"))).sum()).collect()
rg = g.filter(c("season") >= 2006).drop_nulls("referee").join(pen, on="game_id", how="inner")
lg = rg.group_by("season").agg(lg_n=c("n").mean(), lg_e=c("edge").mean())
ref = rg.join(lg, on="season").group_by("referee", "season").agg(r_n=(c("n") - c("lg_n")).mean(), r_e=(c("edge") - c("lg_e")).mean(), games=pl.len())
prev = ref.filter(c("games") >= 8).select("referee", season=c("season") + 1, p_n="r_n", p_e="r_e")
cur = ref.join(prev, on=["referee", "season"], how="inner")
out(f"a referee's repeat, season to season ({cur.height} pairs): penalties a game r {np.corrcoef(cur['r_n'], cur['p_n'])[0, 1]:+.2f}; home penalty-yard edge r {np.corrcoef(cur['r_e'], cur['p_e'])[0, 1]:+.2f}")
rr = g.filter(c("season") >= 2007).join(prev, left_on=["referee", "season"], right_on=["referee", "season"], how="inner")
sd_e, sd_n = float(rr["p_e"].std()), float(rr["p_n"].std())
a = ols(rr["res"].to_numpy(), rr["p_e"].to_numpy() / sd_e, rr["wk"].to_numpy(), ["e"])
out(f"sides ({rr.height} games): home margin beyond the close per sd of last season's home edge (sd {sd_e:.1f} yards) {f(a['e'])} (PASS RULE: above 0, clear; Claude 15%, ~0.3)")
rt = rr.drop_nulls("tres")
a = ols(rt["tres"].to_numpy(), rt["p_n"].to_numpy() / sd_n, rt["wk"].to_numpy(), ["n"])
out(f"totals: the total beyond the close per sd of last season's penalty rate (sd {sd_n:.2f} a game) {f(a['n'])} (PASS RULE: clear of 0; Claude 25%, ~0.4)")
re_ = rr.drop_nulls("elo")
out(f"  second outcome, sides beyond Elo (2016-2024): {f(ols(re_['res_elo'].to_numpy(), re_['p_e'].to_numpy() / sd_e, re_['wk'].to_numpy(), ['e'])['e'])}")

# ================================================================ I686: the early-season hangover
out("\n== I686: the early-season hangover (weeks 1-4, 2017-2024)")
r = ratings()
r = r.with_columns(season=c("game_id").str.slice(0, 4).cast(pl.Int32), week=c("game_id").str.slice(5, 2).cast(pl.Int32))
# orient the defense: fit next margin on off and def ratings, 2016 only (earlier seasons)
hr = g.join(r.select("game_id", home_team="team", ho="off_rating", hd="def_rating"), on=["game_id", "home_team"]).join(
    r.select("game_id", away_team="team", ao="off_rating", ad="def_rating"), on=["game_id", "away_team"])
f16 = hr.filter(c("season") == 2016)
co = np.linalg.lstsq(np.column_stack([np.ones(f16.height), (f16["ho"] - f16["ao"]).to_numpy(), (f16["hd"] - f16["ad"]).to_numpy()]), f16["margin"].to_numpy(), rcond=None)[0]
out(f"ratings' worth in margin (fit on 2016): offense {co[1]:+.1f} a unit, defense {co[2]:+.1f} a unit")
r = r.with_columns(net=co[1] * c("off_rating") + co[2] * c("def_rating"))
wk1 = r.sort("week").group_by("team", "season").agg(net1=c("net").first())
rec = tg_all.group_by("team", season=c("season") + 1).agg(ws=c("w").mean())
hang = wk1.join(rec, on=["team", "season"], how="inner").filter(c("season") >= 2017)
co2 = np.polyfit(hang["ws"].to_numpy(), hang["net1"].to_numpy(), 1)
hang = hang.with_columns(gap=c("net1") - (co2[0] * c("ws") + co2[1]))  # efficiency beyond what last season's record says
sdg = float(hang["gap"].std())
early = g.filter(c("week") <= 4)
eh = early.join(hang.select(home_team="team", season="season", hg="gap"), on=["home_team", "season"]).join(hang.select(away_team="team", season="season", ag="gap"), on=["away_team", "season"])
eh = eh.with_columns(x=(c("hg") - c("ag")) / sdg)
a = ols(eh["res"].to_numpy(), eh["x"].to_numpy(), eh["wk"].to_numpy(), ["x"])
out(f"{eh.height} games: home margin beyond the close per sd of (home's efficiency beyond its record less away's) {f(a['x'])} (PASS RULE: above 0, clear; Claude 30%, ~0.5)")
late = g.filter(c("week").is_between(5, 8)).join(hang.select(home_team="team", season="season", hg="gap"), on=["home_team", "season"]).join(hang.select(away_team="team", season="season", ag="gap"), on=["away_team", "season"]).with_columns(x=(c("hg") - c("ag")) / sdg)
out(f"  the same in weeks 5-8 (the market should have caught up): {f(ols(late['res'].to_numpy(), late['x'].to_numpy(), late['wk'].to_numpy(), ['x'])['x'])}")
out(f"  second outcome, weeks 1-4 beyond Elo: {f(ols(eh['res_elo'].to_numpy(), eh['x'].to_numpy(), eh['wk'].to_numpy(), ['x'])['x'])}")

# ================================================================ I687: totals from pace and ratings
out("\n== I687: totals from pace and our ratings (2016-2024, weeks 3+)")
fs = [str(p) for y in range(2016, LAST + 1) for p in sorted((RAW / "pbp" / f"season={y}").glob("*.parquet"))]
pl_ = pl.concat([pl.scan_parquet(p).select("game_id", "season", "season_type", "posteam", "play_type") for p in fs], how="diagonal_relaxed")
plays = pl_.filter((c("season") <= LAST) & (c("season_type") == "REG") & c("play_type").is_in(["pass", "run"])).group_by("game_id", team="posteam").agg(n=pl.len()).collect()
pc = tg.join(plays, on=["game_id", "team"]).sort("team", "season", "week")
pc = pc.with_columns(pace=c("n").cum_sum().shift(1).over("team", "season") / c("n").cum_count().shift(1).over("team", "season"))
tt = g.filter((c("season") >= 2016) & (c("week") >= 3)).drop_nulls("tres")
tt = tt.join(pc.select("game_id", home_team="team", hp="pace"), on=["game_id", "home_team"]).join(pc.select("game_id", away_team="team", ap="pace"), on=["game_id", "away_team"])
tt = tt.join(hr.select("game_id", "ho", "hd", "ao", "ad"), on="game_id").drop_nulls(["hp", "ap"])
tt = tt.with_columns(pace=z(c("hp") + c("ap")), off=z(c("ho") + c("ao")), dfn=z(c("hd") + c("ad")))
a = ols(tt["tres"].to_numpy(), tt.select("pace", "off", "dfn").to_numpy(), tt["wk"].to_numpy(), ["pace", "off", "dfn"])
out(f"{tt.height} games: the total beyond the close per sd of: pace {f(a['pace'])}; offense ratings {f(a['off'])}; defense ratings {f(a['dfn'])} (PASS RULE: pace or offense above 0, clear; Claude 25%, ~0.4)")
for lo, hi in ((2016, 2019), (2020, 2024)):
    s_ = tt.filter(c("season").is_between(lo, hi))
    bb = ols(s_["tres"].to_numpy(), s_.select("pace", "off", "dfn").to_numpy(), s_["wk"].to_numpy(), ["pace", "off", "dfn"])
    out(f"  {lo}-{hi}: pace {f(bb['pace'])}; offense {f(bb['off'])}")

# ================================================================ I688: the sweep with a null
out("\n== I688: a sweep with a null (walk-forward lasso, tests 2019-2024; 2016-2024 inputs)")
per = job_sums(prefix="v_").select("game_id", "team", miss=pl.sum_horizontal(f"v_miss_{j}" for j in SHIP))
to = (pl.concat([pl.scan_parquet(p).select("game_id", "season", "season_type", "posteam", "interception", "fumble_lost") for p in fs], how="diagonal_relaxed")
      .filter((c("season") <= LAST) & (c("season_type") == "REG") & c("posteam").is_not_null())
      .group_by("game_id", team="posteam").agg(give=(c("interception").fill_null(0) + c("fumble_lost").fill_null(0)).sum()).collect())  # fmt: skip
form = tg.join(g.select("game_id", "spread_line", "home_team"), on="game_id").with_columns(
    ts=pl.when(c("team") == c("home_team")).then(c("spread_line")).otherwise(-c("spread_line")))
form = form.with_columns(tres_=c("pts") - c("opp_pts") - c("ts")).join(to, on=["game_id", "team"], how="left").join(
    to.select("game_id", opp="team", take="give"), on=["game_id", "opp"], how="left").sort("team", "season", "week")
form = form.with_columns(lres=c("tres_").shift(1).over("team", "season"), ltom=(c("take") - c("give")).shift(1).over("team", "season"))
sw_ = (g.filter(c("season") >= 2016).drop_nulls("elo")
       .join(d_.select("game_id", *names), on="game_id", how="left")
       .join(rr.select("game_id", "p_e", "p_n"), on="game_id", how="left")
       .join(m.select("game_id", "gap"), on="game_id", how="left")
       .join(lt.select("game_id", "elim", "clinch"), on="game_id", how="left")
       .join(tt.select("game_id", "pace", "off", "dfn"), on="game_id", how="left")
       .join(per.select("game_id", home_team="team", hm="miss"), on=["game_id", "home_team"], how="left")
       .join(per.select("game_id", away_team="team", am="miss"), on=["game_id", "away_team"], how="left")
       .join(form.select("game_id", home_team="team", h_lres="lres", h_ltom="ltom"), on=["game_id", "home_team"], how="left")
       .join(form.select("game_id", away_team="team", a_lres="lres", a_ltom="ltom"), on=["game_id", "away_team"], how="left")
       .join(hr.select("game_id", "ho", "hd", "ao", "ad"), on="game_id", how="left"))  # fmt: skip
sw_ = sw_.with_columns(edge=c("elo") - c("spread_line"), lineup=c("am") - c("hm"), dog=(c("spread_line") < 0).cast(pl.Float64), aspread=c("spread_line").abs(),
                       odiff=c("ho") - c("ao"), ddiff=c("hd") - c("ad"), div=c("div_game").cast(pl.Float64))  # fmt: skip
FEATS = ["edge", "lineup", "dog", "aspread", "spread_line", "total_line", "div", *names, "p_e", "p_n", "gap", "elim", "clinch", "pace", "off", "dfn",
         "h_lres", "a_lres", "h_ltom", "a_ltom", "odiff", "ddiff"]  # fmt: skip
sw_ = sw_.with_columns(*[c(k).cast(pl.Float64).fill_null(0.0).fill_nan(0.0) for k in FEATS]).sort("game_id")
X, y, seas = sw_.select(FEATS).to_numpy(), sw_["res"].to_numpy(), sw_["season"].to_numpy()
TESTS = range(2019, LAST + 1)


def walk(yv):
    pred = np.full(len(yv), np.nan)
    for ts in TESTS:
        tr, te = seas < ts, seas == ts
        mu, sdv = X[tr].mean(0), X[tr].std(0) + 1e-9
        Xt = (X[tr] - mu) / sdv
        folds = list(GroupKFold(n_splits=min(5, len(np.unique(seas[tr])))).split(Xt, yv[tr], seas[tr]))  # whole seasons held out
        mdl = LassoCV(cv=folds, alphas=30, max_iter=5000)
        mdl.fit(Xt, yv[tr])
        pred[te] = mdl.predict((X[te] - mu) / sdv)
        if yv is y:
            kept = [FEATS[j] for j in np.flatnonzero(np.abs(mdl.coef_) > 1e-9)]
            out(f"  {ts}: kept {len(kept)}: {', '.join(kept) if kept else '(none)'}")
    te = seas >= TESTS[0]
    return 1 - np.sum((yv[te] - pred[te]) ** 2) / np.sum((yv[te] - yv[te].mean() * 0) ** 2)


real = walk(y)
cps = []
for k in range(19):
    yy = y.copy()
    rng = np.random.default_rng(20261208 + k)
    for s_ in np.unique(seas):
        idx = np.flatnonzero(seas == s_)
        yy[idx] = yy[rng.permutation(idx)]
    cps.append(walk(yy))
out(f"{sw_.height} games, {len(FEATS)} inputs. Squared error cut against predicting 0, 2019-2024: {real * 100:+.2f}%; shuffled copies' best {max(cps) * 100:+.2f}%, median {statistics.median(cps) * 100:+.2f}%; beats {sum(real > v for v in cps)} of 19 (PASS RULE: all 19 and above 0; Claude 20%, ~0.2%)")

(HERE / "second_look.txt").write_text("\n".join(LINES) + "\n", encoding="utf-8")
