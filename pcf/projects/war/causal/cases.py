"""The CEO's nine absences (CASES_RULES.md). `--open` prints the results; without it only the planted check runs."""

import os
import sys

import numpy as np
import polars as pl

D = os.environ["PCF_DATA_DIR"] + "/raw/nflverse/"
c = pl.col
DRAWS = 4000


def read(name, years, columns=None):
    frames = [
        pl.read_parquet(f"{D}{name}/season={y}", columns=columns).with_columns(season=pl.lit(y))
        for y in years
    ]
    return pl.concat(frames, how="diagonal_relaxed")


YEARS = range(2021, 2025)
COLS = """game_id play_id week season_type posteam defteam play_type qb_dropback qb_scramble pass_attempt sack
epa receiving_yards pass_location receiver_player_id passer_player_id qb_hit_1_player_id qb_hit_2_player_id
sack_player_id half_sack_1_player_id half_sack_2_player_id""".split()
P = read("pbp", YEARS, COLS).filter(
    (c("season_type") == "REG") & (c("week") < 18) & c("epa").is_not_null()
)
F = read("ftn_charting", [2024], ["nflverse_game_id", "nflverse_play_id", "is_play_action"])
F = F.select(
    game_id="nflverse_game_id",
    play_id=c("nflverse_play_id").cast(P["play_id"].dtype),
    pa="is_play_action",
)
P = P.join(F.unique(["game_id", "play_id"]), on=["game_id", "play_id"], how="left")
R = read("rosters", YEARS, ["gsis_id", "full_name", "position", "depth_chart_position"])


def pid(name, position):
    ids = R.filter((c("full_name") == name) & (c("position") == position))["gsis_id"].unique()
    assert len(ids) == 1, (name, ids)
    return ids[0]


WRS = R.filter(c("position") == "WR")["gsis_id"].unique().to_list()
EDGES = (
    R.filter(c("depth_chart_position").is_in(["DE", "OLB"]))["gsis_id"].drop_nulls().unique().to_list()
)
S = read("snap_counts", YEARS).filter((c("game_type") == "REG") & (c("week") < 18))
hit_columns = [x for x in COLS if x.startswith(("qb_hit", "sack_p", "half"))]
P = P.with_columns(
    edge=pl.any_horizontal([c(x).is_in(EDGES).fill_null(False) for x in hit_columns]).cast(float),
    wr=c("receiver_player_id").is_in(WRS).fill_null(False),
    yards=c("receiving_yards").fill_null(0.0),
)
pair = [pid("Tyreek Hill", "WR"), pid("Jaylen Waddle", "WR")]
P = P.with_columns(
    wr_yards=pl.when(c("wr")).then(c("yards")).otherwise(0.0),
    pair_yards=pl.when(c("receiver_player_id").is_in(pair)).then(c("yards")).otherwise(0.0),
)
drop = c("qb_dropback") == 1
wide = (c("pass_attempt") == 1) & c("pass_location").is_in(["left", "right"])
middle = (c("pass_attempt") == 1) & (c("pass_location") == "middle") & c("wr")
run = (c("play_type") == "run") & (c("qb_scramble").fill_null(0) != 1)


def passer(name):
    # scrambles carry no passer id, so a quarterback's dropbacks are his throws and sacks
    return c("passer_player_id") == pid(name, "QB")


addison = c("receiver_player_id") == pid("Jordan Addison", "WR")
# name, star, team, side, seasons, last week, plays all, plays his, value all, value his, sign, across seasons
CASES = [
    ("Tagovailoa", "Tua Tagovailoa", "MIA", "posteam", [2024], 17, drop, drop, "wr_yards", "pair_yards", -1, 0),
    ("McCaffrey", "Christian McCaffrey", "SF", "posteam", [2024], 17, drop & c("pa"), drop & c("pa") & passer("Brock Purdy"), "epa", "epa", -1, 0),
    ("Jefferson", "Justin Jefferson", "MIN", "posteam", [2023], 8, (c("pass_attempt") == 1) & c("wr"), addison & passer("Kirk Cousins"), "yards", "yards", -1, 0),
    ("Kelce", "Travis Kelce", "KC", "posteam", [2023, 2024], 17, middle, middle, "epa", "epa", -1, 0),
    ("Johnson", "Lane Johnson", "PHI", "posteam", [2021, 2022, 2023, 2024], 17, drop, drop & passer("Jalen Hurts"), "epa", "epa", -1, 0),
    ("Jones", "Chris Jones", "KC", "defteam", [2023], 17, drop, drop, "edge", "edge", -1, 0),
    ("Hutchinson", "Aidan Hutchinson", "DET", "defteam", [2024], 17, wide, wide, "epa", "epa", 1, 0),
    ("Greenlaw", "Dre Greenlaw", "SF", "defteam", [2023, 2024], 17, run, run, "epa", "epa", 1, 1),
    ("Diggs", "Trevon Diggs", "DAL", "defteam", [2022, 2023], 17, wide, wide, "epa", "epa", 1, 1),
]  # fmt: skip


def games(case):
    _, star, team, side, seasons, last, pop, his, value_all, value_his, sign, _ = case
    other = "defteam" if side == "posteam" else "posteam"
    q = P.filter(c("season").is_in(seasons))
    g = (
        q.filter(his & (c(side) == team) & (c("week") <= last))
        .group_by("season", "week", opp=c(other))
        .agg(n=pl.len(), v=c(value_his).mean())
    )
    usual = (
        q.filter(pop & (c(side) != team)).group_by("season", opp=c(other)).agg(u=c(value_all).mean())
    )
    on = (
        S.filter(
            (c("player") == star)
            & (c("team") == team)
            & (pl.sum_horizontal("offense_snaps", "defense_snaps") >= 10)
        )
        .select("season", "week")
        .with_columns(on=pl.lit(True))
    )
    g = g.join(usual, on=["season", "opp"], how="left").join(on, on=["season", "week"], how="left")
    g = g.with_columns(out=c("on").is_null(), x=sign * (c("v") - c("u"))).sort("season", "week")
    assert g["x"].null_count() == 0
    return g


def gap(x, n, out):
    return np.average(x[out], weights=n[out]) - np.average(x[~out], weights=n[~out])


rng = np.random.default_rng(27)


def shuffles(g, across, k=DRAWS):
    out, season = g["out"].to_numpy(), g["season"].to_numpy()
    blocks = [np.arange(len(out))] if across else [np.where(season == s)[0] for s in np.unique(season)]
    res = np.zeros((k, len(out)), bool)
    for i in range(k):
        for b in blocks:
            res[i, b] = out[rng.permutation(b)]
    return res


data = []
for case in CASES:
    g = games(case)
    x, n = g["x"].to_numpy(), g["n"].to_numpy()
    W = shuffles(g, case[-1])
    null = np.array([gap(x, n, w) for w in W])
    data.append((case[0], g, x, n, W, null, null.mean(), null.std()))
    print(f"{case[0]:11} games out {g['out'].sum()}, in {(~g['out']).sum()}; plays out {n[g['out'].to_numpy()].sum()}, in {n[~g['out'].to_numpy()].sum()}")

# Planted: a shift of d of each case's luck spread, laid on random "out" games
Z = np.array([(d[5] - d[6]) / d[7] for d in data])
cut = np.quantile(Z, 0.9, axis=1, keepdims=True)
sizes = np.arange(0, 3, 0.05)
rate = np.array([(Z + s >= cut).mean() for s in sizes])
size = sizes[np.argmin(abs(rate - 4 / 9))]
mean_null = Z.mean(axis=0)
print(f"planted size {size:.2f} luck-spreads a case: strong {9 * (Z + size >= cut).mean():.1f} of 9")
print(f"nine together found {(mean_null + size >= np.quantile(mean_null, 0.95)).mean():.0%}; false alarms 5% by design")
count = (Z >= cut).sum(axis=0)
print("luck alone, strong cases 0..5:", [f"{(count == k).mean():.0%}" for k in range(6)], f"4+: {(count >= 4).mean():.1%}")

if "--open" in sys.argv:
    print("\ncase        with    without  damage  luck does as much")
    zs, strong = [], 0
    for name, g, x, n, W, null, m, sd in data:
        out = g["out"].to_numpy()
        real = gap(x, n, out)
        p = (1 + (null >= real - 1e-12).sum()) / (1 + len(null))
        zs.append((real - m) / sd)
        strong += p <= 0.10
        print(f"{name:11} {np.average(x[~out], weights=n[~out]):+.3f}  {np.average(x[out], weights=n[out]):+.3f}  {real:+.3f}  {p:.0%}{'  STRONG' if p <= 0.10 else ''}")
    pooled = (1 + (mean_null >= np.mean(zs)).sum()) / (1 + DRAWS)
    print(f"strong {strong} of 9; leaning {sum(z > 0 for z in zs)}; together {np.mean(zs):+.2f} luck-spreads, luck does as much {pooled:.0%}")
