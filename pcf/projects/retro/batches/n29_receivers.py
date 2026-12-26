# ruff: noqa: E501
"""N29: I1098 (the QB's lift in a receiver's season projection), and the forecast halves of H311 and H312.
Rules: N29_bets.md. Writes n29_receivers.txt and _seasons.csv."""

from __future__ import annotations

import numpy as np
from n29_common import (  # fmt: skip
    COPIES,
    LAST,
    SEED,
    Out,
    c,
    data_dir,
    gain,
    keep,
    names,
    pbp,
    pl,
    positions,
    roster,
    seas,
    seasons_table,
    throws,
    txt,
)
from n29_measures import scheme_scores, yacoe

from pcf.composites.player_opportunity import season as S
from pcf.validation.crossed import crossed_effects

out = Out("n29_receivers")
CELLS_FROM = 2009  # no ids on incompletions before (DATA_SOURCES.md, targets 2003-2008)
TEST, EARLIER, TRAIN_FROM = list(range(2018, LAST + 1)), list(range(2012, 2018)), 2010

d = pbp(CELLS_FROM)
t = throws(d).filter(c("receiver_player_id").is_not_null() & c("passer").is_not_null())
cells = t.group_by("season", r="receiver_player_id", q="passer").agg(
    t=pl.len(), y=c("receiving_yards").fill_null(0).sum(), air=c("air_yards").fill_null(0).sum()
)
ro = roster()
pos = positions(ro)
cells = cells.join(
    pos.select(r="gsis_id", season="season", pos="pos"), on=["r", "season"], how="inner"
).filter(c("pos").is_in(["WR", "TE", "RB"]))
ss = (
    cells.sort(["t", "q"], descending=[True, False])
    .group_by("season", "r", maintain_order=True)
    .agg(
        pos=c("pos").first(), qb=c("q").first(), t=c("t").sum(), y=c("y").sum(), air=c("air").sum()
    )
)

# week-1 team and depth-chart QB1: known at the start of week 1
w1 = ro.filter(c("week") == 1).select("gsis_id", "season", "team", "game_id")
depth = seasons_table(
    "player_game",
    "depth",
    range(CELLS_FROM, LAST + 1),
    ["gsis_id", "game_id", "season", "depth", "depth_position"],
)
qb1 = (
    depth.filter((c("depth_position") == "QB") & (c("depth") == 1))
    .join(w1, on=["gsis_id", "game_id", "season"])
    .sort("gsis_id")
    .group_by("season", "team")
    .agg(qb1=c("gsis_id").first())
)
eff = S.efficiency(S.plays()).select("gsis_id", "season", "sh_targets")

frames = []
for s in range(TRAIN_FROM, LAST + 1):
    past = ss.filter(c("season").is_between(s - 3, s - 1))
    mu = (
        ss.filter(c("season") < s)
        .group_by("pos")
        .agg(mu=c("y").sum() / c("t").sum(), amu=c("air").sum() / c("t").sum())
    )
    w = (
        past.with_columns(w=pl.lit(0.5) ** (s - 1 - c("season")))
        .group_by(r="r")
        .agg(wt=(c("t") * c("w")).sum(), wy=(c("y") * c("w")).sum(), wa=(c("air") * c("w")).sum())
    )
    last = ss.filter(c("season") == s - 1).select("r", t1="t", old_qb="qb")
    now = ss.filter(c("season") == s).select("r", "pos", "t", "y", "air", main_qb="qb")
    x = (
        now.join(last, on="r")
        .filter((c("t") >= 30) & (c("t1") >= 30))
        .join(w, on="r")
        .join(mu, on="pos")
    )
    x = x.with_columns(
        season=pl.lit(s),
        ypt3=(c("wy") + 60 * c("mu")) / (c("wt") + 60),
        adot3=(c("wa") + 60 * c("amu")) / (c("wt") + 60),
        y_ypt=c("y") / c("t"),
    )
    x = x.join(w1.filter(c("season") == s).select(r="gsis_id", team="team"), on="r").join(
        qb1.filter(c("season") == s).drop("season"), on="team"
    )
    x = x.join(pos.filter(c("season") == s - 1).select(r="gsis_id", yrs="yrs"), on="r", how="left")
    x = x.join(
        eff.filter(c("season") == s).select(r="gsis_id", sh="sh_targets"), on="r", how="left"
    )
    frames.append(x)
F = (
    pl.concat(frames, how="diagonal_relaxed")
    .with_columns(c("sh").fill_null(0.0), c("yrs").fill_null(0))
    .sort("season", "r")
)
out(
    f"rows {F.height} (30+ targets both seasons), of which week-1 QB1 is not last season's main passer: {(F['qb1'] != F['old_qb']).sum()}"
)

# ---- lift: fit on earlier seasons, without the receiver
allcells = cells.select("season", "r", "q", "pos", "t", "y")
cache: dict = {}


def lifts(s: int, without: str) -> dict:
    a = allcells.filter((c("season") < s) & (c("r") != without))
    a = a.with_columns(e=c("y") - c("t") * (c("y").sum().over("pos") / c("t").sum().over("pos")))
    return crossed_effects(a, "r", "q", "t", "e", 60.0, 150.0)


gap, gap_main = np.zeros(F.height), np.zeros(F.height)
for i, (s, r, new, old, main) in enumerate(
    F.select("season", "r", "qb1", "old_qb", "main_qb").iter_rows()
):
    if new != old or main != old:
        f = cache.setdefault((s, r), lifts(s, r))
        gap[i] = f.get(new, 0.0) - f.get(old, 0.0) if new != old else 0.0
        gap_main[i] = f.get(main, 0.0) - f.get(old, 0.0) if main != old else 0.0
changed = (F["qb1"] != F["old_qb"]).to_numpy()
F = F.with_columns(gap=pl.Series(gap), gap_main=pl.Series(gap_main), changed=pl.Series(changed))

BASE = ["ypt3", "sh", "adot3", "yrs", "wr", "te"]
F = F.with_columns(wr=(c("pos") == "WR").cast(pl.Float64), te=(c("pos") == "TE").cast(pl.Float64))


def walk(
    frame: pl.DataFrame, feats, test, y: str = "y_ypt", train_from: int = TRAIN_FROM
) -> np.ndarray:
    pred = np.full(frame.height, np.nan)
    season = frame["season"].to_numpy()
    X = frame.select(feats).to_numpy().astype(float)
    Y = frame[y].to_numpy().astype(float)
    for s in test:
        tr, te = (season >= train_from) & (season < s), season == s
        b = S.M.ols(X[tr], Y[tr])
        pred[te] = S.M.predict(b, X[te])
    return pred


def score(frame, feat, test, rows_mask, y="y_ypt", train_from=TRAIN_FROM, base_feats=BASE):
    base = walk(frame, base_feats, test, y, train_from)
    new = walk(frame, [*base_feats, feat], test, y, train_from)
    m = rows_mask & np.isin(frame["season"].to_numpy(), test)
    truth = frame[y].to_numpy()[m]
    ea, eb = (new[m] - truth) ** 2, (base[m] - truth) ** 2
    g = gain(ea, eb, frame["r"].to_numpy()[m], frame["season"].to_numpy()[m])
    mae = (float(np.abs(new[m] - truth).mean()), float(np.abs(base[m] - truth).mean()))
    return g, mae, int(m.sum()), new, base


out(
    "\n== I1098: yards per target, receivers whose QB changes (week-1 QB1), baseline with and without the lift gap"
)
for label, test in (("2018-2024", TEST), ("earlier 2012-2017", EARLIER)):
    g, mae, n, _, _ = score(F, "gap", test, changed)
    out(
        f"  {label}: gain {txt(g)} n={n}; MAE {mae[1]:.3f} -> {mae[0]:.3f} yards a target ({100 * (mae[0] / mae[1] - 1):+.2f}%)"
    )
    out(f"    by season {seas(g[3])}")
    keep(out, f"I1098 {label}", g)
g, mae, n, new, base = score(F, "gap", TEST, changed)
out(
    f"  spread of the lift gap among changers: sd {F.filter(c('changed'))['gap'].std():.3f} yards a target"
)
tr = F.filter(c("changed") & c("season").is_in(TEST))
b = S.M.ols(
    F.filter(c("season") < 2025).select([*BASE, "gap"]).to_numpy().astype(float),
    F["y_ypt"].to_numpy(),
)
out(f"  the gap's coefficient on all rows 2010-2024: {b[-1]:+.2f} yards a target per yard of gap")
# ceiling: the main passer he actually had (hindsight)
gm = gain(
    *[
        (walk(F, f, TEST) - F["y_ypt"].to_numpy())[changed & np.isin(F["season"].to_numpy(), TEST)]
        ** 2
        for f in ([*BASE, "gap_main"], BASE)
    ],
    F["r"].to_numpy()[changed & np.isin(F["season"].to_numpy(), TEST)],
    F["season"].to_numpy()[changed & np.isin(F["season"].to_numpy(), TEST)],
)
out(f"  ceiling (the passer he in fact had most, hindsight, not usable): {txt(gm)}")
# copies and planted
rng = np.random.default_rng(SEED)
season_arr = F["season"].to_numpy()


def shuffled(values: np.ndarray, mask: np.ndarray) -> np.ndarray:
    v = values.copy()
    for s in np.unique(season_arr[mask]):
        i = np.flatnonzero(mask & (season_arr == s))
        v[i] = values[rng.permutation(i)]
    return v


copies = []
for _ in range(COPIES):
    G = F.with_columns(gap=pl.Series(shuffled(gap, changed)))
    copies.append(score(G, "gap", TEST, changed)[0][0])
out(
    f"  copies (the gap shuffled among changers within season): max {100 * max(copies):+.2f}%, mean {100 * np.mean(copies):+.2f}%; real beats {sum(g[0] > x for x in copies)} of {COPIES}"
)
for k in (0.25, 0.5):
    P = F.with_columns(y_ypt=c("y_ypt") + k * pl.when(c("changed")).then(c("gap")).otherwise(0.0))
    gp = score(P, "gap", TEST, changed)[0]
    out(f"  planted +{k} yards per yard of gap: gain {txt(gp)}")
hit = 0
for _ in range(100):
    G = F.with_columns(gap=pl.Series(shuffled(gap, changed)))
    P = G.with_columns(y_ypt=c("y_ypt") + 0.5 * pl.when(c("changed")).then(c("gap")).otherwise(0.0))
    hit += score(P, "gap", TEST, changed)[0][1] > 0
out(
    f"  power: a planted +0.5 effect (on a shuffled gap, 100 draws) clears the interval rule {hit} of 100 times"
)
null_hits = 0
for _ in range(100):
    null_hits += (
        score(F.with_columns(gap=pl.Series(shuffled(gap, changed))), "gap", TEST, changed)[0][1] > 0
    )
out(f"  nothing planted (shuffled gap) clears it {null_hits} of 100 times")

# season receiving yards beside: player-opportunity's next-season targets x yards a target
po = pl.read_parquet(
    data_dir()
    / "outputs"
    / "player-opportunity"
    / "next_season"
    / "83e35ff8acab4ed38fe0111b5710995f"
    / "history.parquet"
)
tq = po.filter(c("quantity").str.contains("target")).select(
    r="gsis_id", season="season", tpg="mean"
)
if tq.height:
    _, _, _, new, base = score(F, "gap", TEST, changed)
    J = (
        F.with_columns(pn=pl.Series(new), pb=pl.Series(base))
        .filter(c("changed") & c("season").is_in(TEST))
        .join(tq, on=["r", "season"])
    )
    games = np.where(J["season"].to_numpy() >= 2021, 17, 16)
    vol = J["tpg"].to_numpy() * games
    ea, eb = (
        (vol * J["pn"].to_numpy() - J["y"].to_numpy()) ** 2,
        (vol * J["pb"].to_numpy() - J["y"].to_numpy()) ** 2,
    )
    gs = gain(ea, eb, J["r"].to_numpy(), J["season"].to_numpy())
    out(
        f"  season receiving yards (player-opportunity's targets x yards a target): {txt(gs)} n={J.height}"
    )

# football look: the biggest lift gaps in 2024
nm = names(ro)
big = F.filter(c("changed") & (c("season") == 2024)).sort("gap")
for row in [*big.head(3).iter_rows(named=True), *big.tail(3).iter_rows(named=True)]:
    out(
        f"    2024 {nm.get(row['r'])}: {nm.get(row['old_qb'])} -> {nm.get(row['qb1'])}, gap {row['gap']:+.2f}, yards a target {row['ypt3']:.2f} expected, {row['y_ypt']:.2f} got"
    )

# ---- the forecast halves of H311 and H312, on all rows of the same frame
out(
    "\n== H311 pays: his yards after the catch over expected on short throws (last season) added to the baseline"
)
ya = yacoe().select(r="gsis_id", season=c("season") + 1, yac="yacoe")
G = (
    F.join(ya, on=["r", "season"], how="left")
    .with_columns(c("yac").fill_null(0.0))
    .sort("season", "r")
)
everyone = np.ones(G.height, bool)
for label, test in (("2018-2024", TEST), ("earlier 2012-2017", EARLIER)):
    g = score(G, "yac", test, everyone)[0]
    out(f"  {label}: {txt(g)}; by season {seas(g[3])}")
    keep(out, f"H311 pays {label}", g)

out(
    "\n== H312 pays: the scheme score (last season) added to the baseline; FTN from 2022, so only 2024 has a fit on an earlier season"
)
sc = scheme_scores().select(r="gsis_id", season=c("season") + 1, scheme="scheme")
H = F.join(sc, on=["r", "season"], how="inner").sort("season", "r")
g = score(H, "scheme", [2024], np.ones(H.height, bool), train_from=2023)[0]
out(f"  2024 only, n={int((H['season'] == 2024).sum())}: {txt(g)}")
keep(out, "H312 pays 2024", g)
out.save()
