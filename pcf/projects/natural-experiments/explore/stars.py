# ruff: noqa: E501
"""What kind of star was absent (METHOD.md, the 2026-12-24 addition). Reads no outcome.

Adds box_rank, value_rank, value_source and role to changes.csv (kinds A, B, D) and writes
stars_grid.csv and stars_agree.csv. Run after events.py, from pcf/:
    python projects/natural-experiments/explore/stars.py
"""

from __future__ import annotations

import bisect
from collections import defaultdict

import polars as pl

from common import HERE, LAST, c, part, team_games, zone
from rows import no_hard

WAR = "a8774897749247efa568f2b4e8a69108"
VOE = "1ac8bb36ae324e7fb24a2ab84b54a9e6"
ROLES = "696a3f0b827f48549dfc9e3393655df1"
BROAD = {"C": "OL", "G": "OL", "T": "OL", "CB": "DB", "FS": "DB", "SS": "DB", "S": "DB", "DE": "DL", "DT": "DL", "NT": "DL", "ILB": "LB", "MLB": "LB", "OLB": "LB", "FB": "RB"}
SKILL, DEFENSE = ("QB", "RB", "WR", "TE"), ("DL", "LB", "DB")
NEW = ["box_rank", "value_rank", "value_source", "role_label"]


def saved(project: str, run: str, cols: list[str]) -> pl.DataFrame:
    """A saved history, seasons before the last (the last season any change can look back to)."""
    return pl.scan_parquet(zone("outputs") / project / run / "history.parquet").select(cols).filter(c("season") < LAST).collect()


def percentiles(values: dict) -> dict:
    """key -> share of the population at or below (ties averaged)."""
    s = sorted(values.values())
    return {k: (bisect.bisect_left(s, v) + bisect.bisect_right(s, v) + 1) / 2 / len(s) for k, v in values.items()}


# ---------------------------------------------------------------- positions and box scores
tg = team_games(2012)
when = {r["game_id"]: (r["season"], r["week"]) for r in tg.select("game_id", "season", "week").unique().iter_rows(named=True)}
ro = part("player_game", "roster", 2012, ["gsis_id", "game_id", "position"]).with_columns(position=c("position").replace(BROAD), season=c("game_id").str.slice(0, 4).cast(pl.Int32))
ro = ro.drop_nulls(["gsis_id", "position"]).group_by("gsis_id", "season", "position").len().sort(["gsis_id", "season", "len", "position"], descending=[False, False, True, False]).unique(["gsis_id", "season"], keep="first", maintain_order=True)
position = {(r["gsis_id"], r["season"]): r["position"] for r in ro.iter_rows(named=True)}

n = lambda x: c(x).cast(pl.Float64).fill_null(0)  # noqa: E731
skill = n("passing_yards") / 25 + 4 * n("passing_tds") - 2 * n("passing_interceptions") + (n("rushing_yards") + n("receiving_yards")) / 10 + 6 * (n("rushing_tds") + n("receiving_tds"))
defense = (n("def_tackles_solo") + 0.5 * n("def_tackle_assists") + 4 * n("def_sacks") + n("def_tackles_for_loss") + n("def_qb_hits") + 6 * n("def_interceptions")
           + 1.5 * n("def_pass_defended") + 3 * n("def_fumbles_forced") + 6 * n("def_tds"))
cols = ["gsis_id", "game_id", "passing_yards", "passing_tds", "passing_interceptions", "rushing_yards", "rushing_tds", "receiving_yards", "receiving_tds", "def_tackles_solo", "def_tackle_assists",
        "def_sacks", "def_tackles_for_loss", "def_qb_hits", "def_interceptions", "def_pass_defended", "def_fumbles_forced", "def_tds"]
st = part("player_game", "stats", 2012, cols).select("gsis_id", "game_id", skill=skill, defense=defense)
sn = part("player_game", "snaps", 2013, ["gsis_id", "game_id", "offense_snaps", "defense_snaps"]).filter((c("offense_snaps").fill_null(0) + c("defense_snaps").fill_null(0)) > 0)
log: dict[str, dict[str, tuple[float, float]]] = defaultdict(dict)  # gsis -> game -> (skill, defense)
for g, game in sn.select("gsis_id", "game_id").iter_rows():
    if g and game in when:
        log[g][game] = (0.0, 0.0)
for g, game, a, b in st.iter_rows():
    if g and game in when:
        log[g][game] = (a, b)
by_season: dict[tuple[str, int], list] = defaultdict(list)  # (gsis, season) -> [(week, skill, defense)]
for g in sorted(log):
    for game, (a, b) in sorted(log[g].items()):
        s, w = when[game]
        by_season[(g, s)].append((w, a, b))

_box: dict = {}


def box(season: int, week: int, pos: str) -> dict:
    """gsis -> percentile among players at `pos` with 4+ games in last season plus this one before `week`."""
    if (season, week, pos) not in _box:
        ix = 1 if pos in SKILL else 2
        vals = {}
        for g in sorted({g for g, s in by_season if s in (season - 1, season)}):
            if (position.get((g, season)) or position.get((g, season - 1))) != pos:
                continue
            games = by_season.get((g, season - 1), []) + [x for x in by_season.get((g, season), []) if x[0] < week]
            if len(games) >= 4:
                vals[g] = sum(x[ix] for x in games) / len(games)
        _box[(season, week, pos)] = percentiles(vals) if vals else {}
    return _box[(season, week, pos)]


# ---------------------------------------------------------------- our value and his role, last season
war = saved("war", WAR, ["gsis_id", "season", "group", "plays", "forward_points"]).sort(["gsis_id", "season", "plays", "group"], descending=[False, False, True, False]).unique(["gsis_id", "season"], keep="first", maintain_order=True)
voe = saved("voe", VOE, ["gsis_id", "season", "group", "job", "chances", "points"]).sort("gsis_id", "season", "job")
voe = voe.group_by("gsis_id", "season", maintain_order=True).agg(total=(c("points") * c("chances")).sum())


def value_ranks(df: pl.DataFrame, col: str) -> dict:
    """(gsis, season) -> percentile at the position he held that season, within this source."""
    pools: dict = defaultdict(dict)
    for r in df.iter_rows(named=True):
        pos = position.get((r["gsis_id"], r["season"]))
        if pos and r[col] is not None:
            pools[(r["season"], pos)][r["gsis_id"]] = r[col]
    return {(g, s): p for (s, _), v in sorted(pools.items()) for g, p in percentiles(v).items()}


war_rank, voe_rank = value_ranks(war, "forward_points"), value_ranks(voe, "total")
roles = saved("roles-archetypes", ROLES, ["gsis_id", "season", "team", "snaps", "role"]).sort(["gsis_id", "season", "snaps", "team"], descending=[False, False, True, False]).unique(["gsis_id", "season"], keep="first", maintain_order=True)
role = {(r["gsis_id"], r["season"]): r["role"] for r in roles.iter_rows(named=True)}

# ---------------------------------------------------------------- the three columns
x = pl.read_csv(HERE / "changes.csv", infer_schema_length=None)
x = x.drop([k for k in [*NEW, "pos"] if k in x.columns])
added = []
for r in x.iter_rows(named=True):
    g, s, w = r["who_id"], r["season"], r["week"]
    out = {"pos": None, "box_rank": None, "value_rank": None, "value_source": None, "role_label": None}
    if r["kind"] in ("A", "B", "D") and w is not None:
        pos = "QB" if r["role"].startswith("QB") else (position.get((g, s)) or position.get((g, s - 1)))
        out["pos"] = pos
        if pos in SKILL or pos in DEFENSE:
            out["box_rank"] = box(s, w, pos).get(g)
        for source, table in (("war", war_rank), ("voe", voe_rank)):
            if (g, s - 1) in table:
                out["value_rank"], out["value_source"] = table[(g, s - 1)], source
                break
        out["role_label"] = role.get((g, s - 1))
    added.append(out)
schema = {"pos": pl.String, "box_rank": pl.Float64, "value_rank": pl.Float64, "value_source": pl.String, "role_label": pl.String}
x = pl.concat([x, pl.DataFrame(added, schema=schema)], how="horizontal")
x.write_csv(HERE / "changes.csv", float_precision=4)

# ---------------------------------------------------------------- the grid and the agreement
abd = x.filter(c("kind").is_in(["A", "B", "D"]) & c("graded"))
abd = abd.with_columns(clean_v1=c("clean"), clean_v2=no_hard())
one = abd.group_by("team", "season", "k", "who_id", maintain_order=True).agg(
    pos=c("pos").first(), box_rank=c("box_rank").first(), value_rank=c("value_rank").first(), value_source=c("value_source").first(), role_label=c("role_label").first(),
    clean_v1=c("clean_v1").any(), clean_v2=c("clean_v2").any())
top = lambda col: pl.when(c(col).is_null()).then(pl.lit("unknown")).when(c(col) > 0.8).then(pl.lit("top fifth")).otherwise(pl.lit("rest"))  # noqa: E731
one = one.with_columns(box=top("box_rank"), value=top("value_rank"))
grid = one.group_by("pos", "box", "value").agg(changes=pl.len(), clean_v1=c("clean_v1").sum(), clean_v2=c("clean_v2").sum()).sort("pos", "box", "value", nulls_last=True)
grid.write_csv(HERE / "stars_grid.csv")


def agree(d: pl.DataFrame, pos: str) -> dict:
    both = d.drop_nulls(["box_rank", "value_rank"])
    bt, vt = both["box_rank"] > 0.8, both["value_rank"] > 0.8
    return {"pos": pos, "changes": d.height, "with_box": d["box_rank"].count(), "with_value": d["value_rank"].count(), "with_role": d["role_label"].count(),
            "value_from_war": int((d["value_source"] == "war").sum()), "both_ranks": both.height,
            "rank_correlation": both.select(pl.corr("box_rank", "value_rank", method="spearman")).item() if both.height > 2 else None,
            "box_top": int(bt.sum()), "value_top": int(vt.sum()), "both_top": int((bt & vt).sum())}


rows = [agree(one.filter(c("pos") == p), p) for p in [*SKILL, "OL", *DEFENSE]] + [agree(one, "all")]
pl.DataFrame(rows).write_csv(HERE / "stars_agree.csv", float_precision=3)
pl.Config.set_tbl_rows(80)
pl.Config.set_tbl_cols(20)
pl.Config.set_tbl_width_chars(200)
print(pl.DataFrame(rows))
print(grid)
print(one.group_by("pos").agg(roles=c("role_label").drop_nulls().n_unique()).sort("pos", nulls_last=True))
