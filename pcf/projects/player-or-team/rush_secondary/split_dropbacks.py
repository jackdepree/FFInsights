# ruff: noqa: E501
"""I1673 corrected after review: split the yards shortfall on dropbacks faced, so a sack's lost throw counts as the sacks'. Run from pcf/."""
import glob
import os

import numpy as np
import polars as pl

D = os.environ["PCF_DATA_DIR"]
FOUR = [(2021, "CHI"), (2021, "SF"), (2024, "NYG"), (2018, "ARI")]
w = pl.concat([pl.read_parquet(glob.glob(f"{D}/raw/nflverse/team_stats/season={y}/*.parquet")[0], columns=["season", "season_type", "opponent_team", "attempts", "completions", "passing_yards", "passing_tds", "passing_interceptions", "sacks_suffered", "sack_yards_lost"]) for y in range(1999, 2025)], how="vertical_relaxed").filter((pl.col("season_type") == "REG") & pl.col("opponent_team").is_not_null())
t = w.group_by("season", "opponent_team").agg(g=pl.len(), att=pl.col("attempts").sum(), comp=pl.col("completions").sum(), yds=pl.col("passing_yards").sum(), td=pl.col("passing_tds").sum(), it=pl.col("passing_interceptions").sum(), sk=pl.col("sacks_suffered").sum(), sy=pl.col("sack_yards_lost").sum().abs()).sort("season", "opponent_team")
m = lambda e: e.mean().over("season")  # noqa: E731
t = t.with_columns(db=(pl.col("att") + pl.col("sk")) / pl.col("g"), sr=pl.col("sk") / (pl.col("att") + pl.col("sk")), ypa=pl.col("yds") / pl.col("att"), lost=pl.col("sy") / pl.col("sk"), net=(pl.col("yds") - pl.col("sy")) / pl.col("g"), cp=pl.col("comp") / pl.col("att"), ig=pl.col("it") / pl.col("g"), tg=pl.col("td") / pl.col("g"),
                   Lypa=(pl.col("yds").sum() / pl.col("att").sum()).over("season"), Llost=(pl.col("sy").sum() / pl.col("sk").sum()).over("season"))
t = t.with_columns(Ldb=m(pl.col("db")), Lsr=m(pl.col("sr")), rn=pl.col("net") - m(pl.col("net")))
# yards below the league, positive = fewer yards allowed. Each part is one step from the league to the team.
# league net a dropback: (1 - sack rate) x yards a throw - sack rate x yards a sack
t = t.with_columns(fewer=-(pl.col("db") - pl.col("Ldb")) * ((1 - pl.col("Lsr")) * pl.col("Lypa") - pl.col("Lsr") * pl.col("Llost")),
                   sacks=pl.col("db") * ((pl.col("sr") - pl.col("Lsr")) * (pl.col("Lypa") + pl.col("Llost")) + pl.col("sr") * (pl.col("lost") - pl.col("Llost"))),
                   per=-pl.col("db") * (1 - pl.col("sr")) * (pl.col("ypa") - pl.col("Lypa")))
t = t.with_columns(top=pl.col("net").rank("ordinal").over("season") <= 10, ts=pl.col("sr").rank("ordinal", descending=True).over("season") <= 10, poor=(pl.col("cp") > m(pl.col("cp"))).cast(pl.Int32) + (pl.col("ig") < m(pl.col("ig"))).cast(pl.Int32) + (pl.col("tg") > m(pl.col("tg"))).cast(pl.Int32),
                   four=pl.struct("season", "opponent_team").map_elements(lambda s: (s["season"], s["opponent_team"]) in FOUR, return_dtype=pl.Boolean))


def spread(v, g):
    rng = np.random.default_rng(5)
    u = np.unique(g)
    where = [v[g == k] for k in u]
    return np.std([np.concatenate([where[j] for j in rng.integers(0, len(u), len(u))]).mean() for _ in range(2000)])


tell = pl.col("top") & pl.col("ts") & (pl.col("poor") >= 2) & ~pl.col("four")
for lab, f in (("tell", tell), ("other top 10", pl.col("top") & ~(pl.col("ts") & (pl.col("poor") >= 2)) & ~pl.col("four"))):
    x = t.filter(f)
    a, b, c = (x[k].to_numpy() for k in ("fewer", "sacks", "per"))
    print(f"{lab}: {x.height} team-seasons, below {-x['rn'].mean():.1f}; fewer dropbacks {a.mean():+.1f}, sacks {b.mean():+.1f}, yards a throw {c.mean():+.1f}, left over {-x['rn'].mean() - (a + b + c).mean():+.2f}")
    for name, v in (("sacks", b), ("fewer dropbacks less sacks", a - b)):
        se = max(spread(v, x["opponent_team"].to_numpy()), spread(v, x["season"].to_numpy()))
        print(f"   {name} {v.mean():+.1f} ({v.mean() - 1.645 * se:+.1f} to {v.mean() + 1.645 * se:+.1f})")
    print(f"   dropbacks' share of dropbacks plus sacks {a.mean() / (a.mean() + b.mean()):.0%}")
print(t.filter("four").sort("season").select("season", "opponent_team", "rn", "fewer", "sacks", "per"))
