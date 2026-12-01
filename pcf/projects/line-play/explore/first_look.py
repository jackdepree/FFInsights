# ruff: noqa: E501
"""line-play, the first look (2026-11-28): the noise ceiling, then H138 and H139 (continuity). Discovery only,
2016-2024 (the 2025 vault untouched). Pass rules: BRIEF.md, "The pass rules", written before this ran.

Rows:
  - dropbacks (regular season, no spikes) joined to participation. Pressure = the pressure flag, or a sack (before
    2023 the flag is empty on every sack: DATA_SOURCES). Dropbacks with no flag and no sack are left out.
  - expected pressure: the league's rate by season x down x distance (3 bands) x pass rushers (3-7, or unknown) x
    shotgun. Over expected = pressure minus that. The defense's habit (its season's mean over expected, leaving this
    game out) is taken out too, so "pressure over expected" (poe) is the line's side.
  - the line: offensive linemen on the field (C, LT, LG, RG, RT, G, T). A game's starting five = the five linemen with
    the most offensive snaps in it.
  - continuity before each game (counted from 2016, so 2016-2017 are burn-in; the tests use 2018-2024):
      five_snaps: snaps the same five were on the field together, for this team, before this game;
      five_games: games the same five started together, for this team, before this game;
      pair_games: the mean, over the ten pairs of starters, of games both started for this team before this game.
Team-game rows are saved to data/interim/line-play/ for the second look.

Run from pcf/:  python projects/line-play/explore/first_look.py > projects/line-play/explore/first_look.txt
"""

from __future__ import annotations

import itertools

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.data.gateway import Gateway

c = pl.col
FIRST, LAST = 2016, 2024
OL = ["C", "LT", "LG", "RG", "RT", "G", "T"]
rng = np.random.default_rng(get_config().seed)
OUT = get_config().zone("interim") / "line-play"
OUT.mkdir(parents=True, exist_ok=True)
src = Gateway().source


def pct(x):
    return f"{100 * x:+.2f}%"


# ---------------------------------------------------------------- dropbacks and pressure over expected
pb = src.part("play", "pbp").filter(
    (c("season_type") == "REG") & c("season").is_between(FIRST, LAST) & (c("qb_dropback") == 1) & (c("qb_spike").fill_null(0) == 0)
).select("game_id", "play_id", "season", "week", "posteam", "defteam", "down", "ydstogo", "shotgun", "sack", "passer_player_id", "passing_yards")
pa = src.part("play", "participation").select("game_id", "play_id", "was_pressure", "number_of_pass_rushers")
d = pb.join(pa, on=["game_id", "play_id"], how="inner")
d = d.with_columns(pres=pl.when(c("sack") == 1).then(1.0).otherwise(c("was_pressure").cast(pl.Float64))).filter(c("pres").is_not_null())
d = d.with_columns(
    dist=pl.when(c("ydstogo") <= 3).then(0).when(c("ydstogo") <= 7).then(1).otherwise(2),
    rush=pl.when(c("number_of_pass_rushers").is_null()).then(-1).otherwise(c("number_of_pass_rushers").clip(3, 7)),
    down=c("down").fill_null(0),
    shotgun=c("shotgun").fill_null(0),
)
d = d.with_columns(exp=c("pres").mean().over("season", "down", "dist", "rush", "shotgun"))
d = d.with_columns(res=c("pres") - c("exp"))
gsum = d.group_by("defteam", "season", "game_id").agg(gs=c("res").sum(), gn=pl.len())
gsum = gsum.with_columns(ss=c("gs").sum().over("defteam", "season"), sn=c("gn").sum().over("defteam", "season"))
gsum = gsum.with_columns(def_habit=(c("ss") - c("gs")) / (c("sn") - c("gn")))
d = d.join(gsum.select("defteam", "game_id", "def_habit"), on=["defteam", "game_id"]).with_columns(poe=c("res") - c("def_habit"))
print(f"dropbacks with a pressure read: {d.height:,} ({d['season'].min()}-{d['season'].max()}); pressure rate {d['pres'].mean():.3f}; sacks {d['sack'].mean():.3f}")
print(d.group_by("season").agg(n=pl.len(), pres=c("pres").mean(), sack=c("sack").mean()).sort("season"))

# ---------------------------------------------------------------- the line on every offensive play
of = src.part("player_play", "on_field").filter((c("side") == "offense") & c("position").is_in(OL) & c("season").is_between(FIRST, LAST))
of = of.select("game_id", "play_id", "season", team="team", pid="gsis_id")
snaps = of.group_by("game_id", "team", "pid").agg(n=pl.len())
start5 = snaps.sort(["n", "pid"], descending=[True, False]).group_by("game_id", "team", maintain_order=True).head(5)  # ties broken by id, so re-runs match
start5 = start5.group_by("game_id", "team").agg(five=c("pid").sort(), k=pl.len()).filter(c("k") == 5)
start5 = start5.with_columns(key=c("five").list.join("|"))
playline = of.group_by("game_id", "play_id", "team").agg(ids=c("pid").sort(), k=pl.len())
playline = playline.with_columns(key=pl.when(c("k") == 5).then(c("ids").list.join("|")).otherwise(None))

sched = src.part("game", "schedule").filter((c("game_type") == "REG") & c("season").is_between(FIRST, LAST)).select("game_id", "season", "week")
order = sched.sort("season", "week").with_row_index("t")

# snaps of each exact five, per team-game, cumulated before each game
fs = playline.filter(c("key").is_not_null()).group_by("game_id", "team", "key").agg(s=pl.len()).join(order, on="game_id")
fs = fs.sort("t").with_columns(cum=c("s").cum_sum().over("team", "key") - c("s"))
tg = start5.join(order, on="game_id").join(fs.select("game_id", "team", "key", five_snaps=c("cum")), on=["game_id", "team", "key"], how="left")
tg = tg.with_columns(c("five_snaps").fill_null(0))
tg = tg.sort("t").with_columns(five_games=pl.int_range(pl.len()).over("team", "key"))

# pairs of starters: games both started for this team before
pairs = tg.select("game_id", "team", "t", "five").with_columns(
    pr=c("five").map_elements(lambda f: ["|".join(p) for p in itertools.combinations(f, 2)], return_dtype=pl.List(pl.String))
).explode("pr")
pairs = pairs.sort("t").with_columns(pg=pl.int_range(pl.len()).over("team", "pr"))
pg = pairs.group_by("game_id", "team").agg(pair_games=c("pg").mean(), pair_min=c("pg").min())
tg = tg.join(pg, on=["game_id", "team"])

# the team-game's pressure
g = d.group_by("game_id", "posteam").agg(
    n=pl.len(), pres=c("pres").sum(), res=c("res").sum(), poe=c("poe").sum(), sacks=c("sack").sum(), defteam=c("defteam").first(),
    passer=c("passer_player_id").drop_nulls().mode().sort().first(), pass_yds=c("passing_yards").fill_null(0).sum(),
)
tg = tg.join(g.rename({"posteam": "team"}), on=["game_id", "team"], how="inner")
tg = tg.with_columns(rate=c("poe") / c("n"))
# the line's own rate over its previous 8 games (the simple forecast), and the season's hindsight mean (the oracle)
tg = tg.sort("t").with_columns(
    p8_poe=c("poe").shift(1).rolling_sum(8, min_samples=1).over("team"),
    p8_n=c("n").shift(1).rolling_sum(8, min_samples=1).over("team"),
)
K = 400.0  # a pull toward 0 worth 400 dropbacks for the simple forecast (fit-free; the brief's stabilization step tunes it)
tg = tg.with_columns(p8=(c("p8_poe") / (c("p8_n") + K)).fill_null(0.0))
tg = tg.with_columns(
    loo=(c("poe").sum().over("team", "season") - c("poe")) / (c("n").sum().over("team", "season") - c("n")),
)
tg = tg.sort("t", "team")  # a fixed row order, so ranks with ties match on re-runs
tg.drop("five").write_parquet(OUT / "team_game.parquet")
d.select("game_id", "play_id", "season", "week", "posteam", "defteam", "pres", "res", "poe", "sack", "passer_player_id").write_parquet(OUT / "dropbacks.parquet")
playline.select("game_id", "play_id", "team", "ids").write_parquet(OUT / "play_lines.parquet")
print(f"\nteam-games with a starting five and dropbacks: {tg.height:,}")

# ---------------------------------------------------------------- the noise ceiling
print("\n== THE NOISE CEILING (the line's pressure over expected, poe, per dropback)")
ts = tg.with_columns(half=c("week") % 2).group_by("team", "season", "half").agg(p=c("poe").sum(), n=c("n").sum())
ts = ts.pivot(on="half", index=["team", "season"], values=["p", "n"]).with_columns(a=c("p_0") / c("n_0"), b=c("p_1") / c("n_1"))
r_half = np.corrcoef(ts["a"], ts["b"])[0, 1]
print(f"split halves (odd against even weeks), team-season: r {r_half:.2f}; stepped up to a full season {2 * r_half / (1 + r_half):.2f}")
sea = tg.group_by("team", "season").agg(v=c("poe").sum() / c("n").sum(), raw=c("res").sum() / c("n").sum())
nxt = sea.with_columns(season=c("season") - 1).rename({"v": "v1", "raw": "raw1"})
ss = sea.join(nxt, on=["team", "season"])
print(f"season to season, team: r {np.corrcoef(ss['v'], ss['v1'])[0, 1]:.2f} (raw over expected, defense not taken out: {np.corrcoef(ss['raw'], ss['raw1'])[0, 1]:.2f}; {ss.height} pairs)")
print(f"spread of team-seasons: sd {sea['v'].std():.4f} a dropback (about {100 * sea['v'].std():.1f} points of pressure rate)")
t2 = tg.filter(c("season") >= 2018)
w = t2["n"].to_numpy().astype(float)
y = t2["rate"].to_numpy()


def wmse(pred):
    return float(np.sum(w * (y - pred) ** 2) / w.sum())


base = wmse(np.zeros_like(y))
for name, p in (("the line's previous 8 games, pulled (the simple forecast)", t2["p8"].to_numpy()), ("hindsight: the rest of its season (the oracle)", t2["loo"].fill_null(0).to_numpy())):
    print(f"  {name:58s}: {pct(1 - wmse(p) / base)} of a game's squared error against the league average")
print("  (a game is ~35 dropbacks, so most of a game's error is the coin flip of each dropback: the room is the oracle's line)")

# ---------------------------------------------------------------- H138: longer together, better (talent bias included)
print("\n== H138: LINES THAT HAVE PLAYED TOGETHER LONGER ARE BETTER (as worded: nothing held fixed), 2018-2024 team-games")
cl = tg.filter(c("season") >= 2018)


def wslope(df, x, ycol="rate", wcol="n", controls=()):
    X = np.column_stack([np.ones(df.height), df[x].to_numpy().astype(float), *[df[k].to_numpy().astype(float) for k in controls]])
    W = df[wcol].to_numpy().astype(float)
    Y = df[ycol].to_numpy().astype(float)
    b = np.linalg.lstsq(X * np.sqrt(W)[:, None], Y * np.sqrt(W), rcond=None)[0]
    return b[1]


def cluster_boot(df, fn, cluster, draws=1000):
    ids = df[cluster].to_numpy()
    u, inv = np.unique(ids, return_inverse=True)
    groups = [np.where(inv == i)[0] for i in range(len(u))]
    out = []
    for _ in range(draws):
        pick = rng.integers(0, len(u), len(u))
        idx = np.concatenate([groups[i] for i in pick])
        out.append(fn(df[idx]))
    return np.nanquantile(out, [0.05, 0.95])


cl = cl.with_columns(ts=c("team") + c("season").cast(pl.String), l5=(c("five_snaps") + 1).log(), lpg=(c("pair_games") + 1).log(), lfg=(c("five_games") + 1).log())
for x, label in (("lpg", "pair games (log)"), ("lfg", "games the same five started (log)"), ("l5", "snaps the same five played (log)")):
    b = wslope(cl, x)
    lo, hi = cluster_boot(cl, lambda f, x=x: wslope(f, x), "ts")
    q = cl.with_columns(qq=c(x).rank("ordinal") * 5 // (cl.height + 1)).group_by("qq").agg(v=c("poe").sum() / c("n").sum()).sort("qq")
    gap = q["v"][-1] - q["v"][0]
    print(f"  {label:36s}: slope {100 * b:+.2f} points of pressure rate per log unit (90% {100 * lo:+.2f} to {100 * hi:+.2f}); top fifth minus bottom fifth {100 * gap:+.2f} points  {'HELD (clear, less pressure)' if hi < 0 else 'not clear'}")
print("  pair games, by fifth (median pair games -> pressure over expected, points):")
q = cl.with_columns(qq=c("pair_games").rank("ordinal") * 5 // (cl.height + 1)).group_by("qq").agg(m=c("pair_games").median(), v=c("poe").sum() / c("n").sum(), n=pl.len()).sort("qq")
for r_ in q.iter_rows(named=True):
    print(f"    fifth {r_['qq'] + 1}: {r_['m']:5.1f} pair games -> {100 * r_['v']:+.2f} ({r_['n']} games)")

# side bet: beside the line's own previous 8 (talent partly held), as a next-game forecast, walk-forward by season
print("\n  side bet: continuity beside the line's previous-8 rate, next game, walk-forward (train on earlier seasons, 2019-2024 scored)")


def walk(df, feats, start=2019):
    preds = []
    for s in range(start, LAST + 1):
        tr, te = df.filter(c("season") < s), df.filter(c("season") == s)
        X = np.column_stack([np.ones(tr.height), *[tr[f].to_numpy() for f in feats]])
        Wt = tr["n"].to_numpy().astype(float)
        b = np.linalg.lstsq(X * np.sqrt(Wt)[:, None], tr["rate"].to_numpy() * np.sqrt(Wt), rcond=None)[0]
        Xe = np.column_stack([np.ones(te.height), *[te[f].to_numpy() for f in feats]])
        preds.append(te.select("game_id", "team", "season", "week", "n", "rate").with_columns(pred=pl.Series(Xe @ b)))
    return pl.concat(preds)


def gain(a, b, draws=1000):
    """share of b's weighted squared error that a removes, resampling team-seasons"""
    j = a.join(b.select("game_id", "team", pred_b="pred"), on=["game_id", "team"])
    e_a = (j["n"] * (j["rate"] - j["pred"]) ** 2).to_numpy()
    e_b = (j["n"] * (j["rate"] - j["pred_b"]) ** 2).to_numpy()
    cl_ = (j["team"] + j["season"].cast(pl.String)).to_numpy()
    u, inv = np.unique(cl_, return_inverse=True)
    sa, sb = np.bincount(inv, e_a), np.bincount(inv, e_b)
    g0 = 1 - sa.sum() / sb.sum()
    bs = []
    for _ in range(draws):
        p = rng.integers(0, len(u), len(u))
        bs.append(1 - sa[p].sum() / sb[p].sum())
    lo, hi = np.quantile(bs, [0.05, 0.95])
    return g0, lo, hi


cl2 = cl.with_columns(c("p8").fill_null(0))
b0 = walk(cl2, ["p8"])
for feats, label in ((["p8", "lpg"], "+ pair games"), (["p8", "lfg"], "+ games the five started"), (["p8", "l5"], "+ snaps of the five"), (["p8", "lpg", "lfg", "l5"], "+ all three")):
    g0, lo, hi = gain(walk(cl2, feats), b0)
    print(f"    {label:28s}: {pct(g0)} of the previous-8 forecast's squared error (90% {pct(lo)} to {pct(hi)})  {'counts' if lo > 0 else 'tie'}")

# ---------------------------------------------------------------- H139: within the same five, more snaps together, less pressure
print("\n== H139: WITHIN THE SAME FIVE, PRESSURE FALLS AS SNAPS TOGETHER GROW (line fixed effect, week-of-season taken out)")
h = tg.filter(c("season") >= 2017)  # 2017 on: the five's snaps since 2016 are counted
h = h.with_columns(c("key").count().over("team", "key").alias("ng")).filter(c("ng") >= 4)
h = h.with_columns(l5=(c("five_snaps") + 1).log(), lpg=(c("pair_games") + 1).log(), lk=c("team") + ":" + c("key"))
print(f"rows: {h.height:,} games by {h['lk'].n_unique():,} fives that started 4+ games together")


def within(df, x, extra_fe=None):
    """weighted slope of rate on x with the five's fixed effect (and week-of-season dummies), via demeaning"""
    W = df["n"].to_numpy().astype(float)
    grp = df["lk"].to_numpy() if extra_fe is None else (df["lk"] + "#" + df[extra_fe].cast(pl.String)).to_numpy()
    u, inv = np.unique(grp, return_inverse=True)
    wk = df["week"].to_numpy()
    Wd = np.column_stack([(wk == k).astype(float) for k in range(2, 19)])
    cols = np.column_stack([df[x].to_numpy().astype(float), Wd, df["rate"].to_numpy().astype(float)])
    sw = np.bincount(inv, W)
    means = np.column_stack([np.bincount(inv, W * cols[:, j]) / sw for j in range(cols.shape[1])])
    dm = cols - means[inv]
    X, Y = dm[:, :-1], dm[:, -1]
    b = np.linalg.lstsq(X * np.sqrt(W)[:, None], Y * np.sqrt(W), rcond=None)[0]
    return b[0]


for x, label, fe in (("l5", "snaps the five played together (log)", None), ("lpg", "pair games (log)", None), ("l5", "snaps together, within a five's season", "season")):
    b = within(h, x, fe)
    lo, hi = cluster_boot(h, lambda f, x=x, fe=fe: within(f, x, fe), "lk", draws=500)
    size = b * (np.log(1001) - np.log(201))
    print(f"  {label:42s}: slope {100 * b:+.3f} points per log unit (90% {100 * lo:+.3f} to {100 * hi:+.3f}); 200 -> 1,000 snaps: {100 * size:+.2f} points  {'HELD (clear)' if hi < 0 else 'not clear'}")
print("  (the CEO's size, 1-4% of the error, and Claude's, about 1 point of pressure rate from 200 to 1,000 snaps: read beside these)")

# the next-games forecast: within-line learning as a forecast term beside the previous 8 (walk-forward)
g0, lo, hi = gain(walk(cl2.with_columns(l5c=c("l5").clip(0, 8)), ["p8", "l5c"]), b0)
print(f"  as a forecast beside the previous 8 (snaps together of tonight's five): {pct(g0)} (90% {pct(lo)} to {pct(hi)})")
