"""The rows behind H347 to H350 (METHOD.md): one frame per test, centred on position and season,
in raw units. Reuses picks/build.py for loading, main teams, centring groups and floors.

Run from pcf/ (PYTHONPATH=src, PCF_DATA_DIR at the data folder):
`python projects/player-or-team/links/links_build.py` prints counts of players only.
Seasons 2016-2024; 2025 is never read.
"""

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "picks"))

import build as P  # noqa: E402  (picks/build.py)

from pcf.data.gateway import TableSource  # noqa: E402

c = pl.col
KEY = P.KEY
PLAY = ["game_id", "play_id"]
MIN_DROPBACKS = 200  # H349
RB_GROUP = {"RB": "RB", "FB": "RB", "HB": "RB"}


def load(src=None) -> dict[str, pl.DataFrame]:
    """picks' inputs, plus the man or zone call on each play."""
    src = src or TableSource(seasons=list(P.SEASONS))
    data = P.load(src)
    data["coverage"] = P.part(src, "play", "participation").select(
        "game_id", c("play_id").cast(pl.Int64), cover="defense_man_zone_type")
    data["weeks"] = P.part(src, "player_game", "roster").select("game_id", "week").unique("game_id")
    return data


def centre(seasons: pl.DataFrame, cols: list[str]) -> pl.DataFrame:
    """group × season means over the qualified player-seasons (`ok`)."""
    return seasons.filter(c("ok")).group_by("group", "season").agg(*[c(x).mean().alias(f"m_{x}") for x in cols])


def paired(q: pl.DataFrame, x: list[str], y: list[str]) -> pl.DataFrame:
    """Season s (`x_`) against s+1 (`y_`), centred, for players qualified in both years' floors.
    `q`: every player-season over the floor with `group` and `ok` (may be a first season). The
    first season decides who is in; the second needs only the floor and is centred with its own
    group (the first season's group if it has none). `season` is the first season."""
    cols = sorted(set(x) | set(y))
    means = centre(q, cols)
    first = q.filter(c("ok")).select(*KEY, "team", "group", *x)
    nxt = q.select("gsis_id", (c("season") - 1).alias("season"), *[c(v).alias(f"y_{v}") for v in y],
                   new_team="team", new_group="group")  # fmt: skip
    p = first.join(nxt, on=KEY).with_columns(new_group=c("new_group").fill_null(c("group")),
                                             moved=c("team") != c("new_team"))  # fmt: skip
    p = p.join(means.select("group", "season", *[c(f"m_{v}") for v in x]), on=["group", "season"], how="left")
    after = means.select(new_group="group", season=c("season") - 1, *[c(f"m_{v}").alias(f"n_{v}") for v in y])
    p = p.join(after, on=["new_group", "season"], how="left")
    return p.select(
        "gsis_id", "season", "group", "new_group", "team", "new_team", "moved",
        *[(c(v) - c(f"m_{v}")).alias(f"x_{v}") for v in x],
        *[(c(f"y_{v}") - c(f"n_{v}")).alias(f"y_{v}") for v in y],
    ).sort("gsis_id", "season")


# ---------------------------------------------------------------- H347: cushion


def receiver_weeks(data: dict) -> pl.DataFrame:
    """NGS weekly cushion and separation rows with the team, week and season position."""
    mt = P.main_teams(data, "offense")
    r = data["roster"].select("gsis_id", "game_id", "season", "team", roster_pos="position")
    w = data["ngs"].join(r, on=["gsis_id", "game_id"]).join(data["weeks"], on="game_id", how="left")
    w = w.join(mt.select(*KEY, "position"), on=KEY, how="left")
    return w.with_columns(position=c("position").fill_null(c("roster_pos")))


def team_mates(weeks: pl.DataFrame, means: pl.DataFrame, who: pl.DataFrame, stat: str) -> pl.DataFrame:
    """For each row of `who` (gsis_id, season, team): the target-weighted average of the team's
    other WR and TE that season, each week centred on his position's season mean first.
    Columns gsis_id, season, b."""
    value = {"cushion": "cush", "separation": "sep"}[stat]
    w = weeks.filter(c("position").is_in(["WR", "TE"]) & c(value).is_not_null()).with_columns(
        group=c("position").replace_strict(P.GROUP["receiver"], return_dtype=pl.Utf8))
    w = w.join(means.select("group", "season", m=f"m_{stat}"), on=["group", "season"])
    w = w.with_columns(n=(c(value) - c("m")) * c("tg"))
    team = w.group_by("season", "team").agg(tn=c("n").sum(), tt=c("tg").sum())
    own = w.group_by("gsis_id", "season", "team").agg(on=c("n").sum(), ot=c("tg").sum())
    s = who.join(team, on=["season", "team"]).join(own, on=["gsis_id", "season", "team"], how="left")
    s = s.with_columns(c("on", "ot").fill_null(0)).filter(c("tt") > c("ot"))
    return s.select("gsis_id", "season", b=(c("tn") - c("on")) / (c("tt") - c("ot")))


def own_half(weeks: pl.DataFrame, means: pl.DataFrame, who: pl.DataFrame, stat: str) -> pl.DataFrame:
    """The player's own target-weighted, centred value on one team, from the weeks given."""
    value = {"cushion": "cush", "separation": "sep"}[stat]
    w = weeks.filter(c(value).is_not_null()).group_by("gsis_id", "season", "team").agg(
        v=(c(value) * c("tg")).sum() / c("tg").sum())
    s = who.join(w, on=["gsis_id", "season", "team"])
    s = s.join(means.select("group", "season", m=f"m_{stat}"), on=["group", "season"])
    return s.select("gsis_id", "season", b=c("v") - c("m"))


def coverage_faced(data: dict) -> pl.DataFrame:
    """gsis_id, season: the share of man among his on-field dropbacks charted man or zone, in
    games for his main team."""
    mt = P.main_teams(data, "offense")
    mine = P.own_games(data, mt, "offense").select("gsis_id", "game_id", "season", "team")
    db = data["pbp"].filter(c("qb_dropback") == 1).select(PLAY)
    cov = data["coverage"].filter(c("cover").is_in(["MAN_COVERAGE", "ZONE_COVERAGE"]))
    db = db.join(cov, on=PLAY).select(*PLAY, man=(c("cover") == "MAN_COVERAGE").cast(pl.Float64))
    on = data["on_field"].filter(c("side") == "offense").select(*PLAY, "gsis_id", "team")
    f = on.join(mine, on=["gsis_id", "game_id", "team"]).join(db, on=PLAY)
    return f.group_by(KEY).agg(man=c("man").mean())


def cushion_rows(data: dict, seasons: pl.DataFrame | None = None) -> pl.DataFrame:
    """One row per receiver move (WR, TE, 30+ targets both seasons): own last season (a_), new
    team's other receivers this season (b_), the same the season before he arrived (p_), his new
    number (y_), split halves of a and b for the noise correction, coverage and depth."""
    s = P.receivers(data) if seasons is None else seasons
    q = P.qualified(s, "receiver").filter(c("floor") >= P.FLOOR["receiver"])
    stats = ["cushion", "separation", "adot"]
    p = paired(q, stats, stats).filter(c("moved"))
    weeks = receiver_weeks(data)
    means = centre(q, stats)
    before = p.select("gsis_id", "season", "team", "group")  # season s, old team
    after = p.select("gsis_id", (c("season") + 1).alias("season"), team="new_team", group="new_group")
    prior = p.select("gsis_id", "season", team="new_team")
    back = [c("gsis_id"), (c("season") - 1).alias("season")]
    for stat, short in (("cushion", "cush"), ("separation", "sep")):
        p = p.join(team_mates(weeks, means, after, stat).select(*back, c("b").alias(f"b_{short}")),
                   on=KEY, how="left")  # fmt: skip
        p = p.join(team_mates(weeks, means, prior, stat).rename({"b": f"p_{short}"}), on=KEY, how="left")
        for half, parity in (("1", 1), ("2", 0)):
            w = weeks.filter(c("week") % 2 == parity)
            p = p.join(own_half(w, means, before, stat).rename({"b": f"a{half}_{short}"}), on=KEY, how="left")
            p = p.join(team_mates(w, means, after, stat).select(*back, c("b").alias(f"b{half}_{short}")),
                       on=KEY, how="left")  # fmt: skip
    p = p.rename({"x_cushion": "a_cush", "x_separation": "a_sep", "y_cushion": "y_cush", "y_separation": "y_sep",
                  "y_adot": "depth"})  # fmt: skip
    man = coverage_faced(data)
    p = p.join(man.select(*back, "man"), on=KEY, how="left")
    # centred on the new position and season, over the qualified receivers
    qm = q.filter(c("ok")).join(man, on=KEY).group_by("group", "season").agg(mm=c("man").mean())
    p = p.join(qm.select(new_group="group", season=c("season") - 1, mm="mm"), on=["new_group", "season"], how="left")
    p = p.with_columns(man=c("man") - c("mm")).drop("mm", "x_adot")
    return p.drop_nulls(["a_cush", "b_cush", "y_cush", "a_sep", "b_sep", "y_sep"]).sort("gsis_id", "season")


# ---------------------------------------------------------------- H348, H350: rushers


def rusher_seasons(data: dict) -> pl.DataFrame:
    """picks' rusher seasons plus the counts H348 and H350 need."""
    base = P.rushers(data)
    mt = P.main_teams(data, "defense")
    mine = P.own_games(data, mt, "defense").select("gsis_id", "game_id", "season", "team")
    pbp = data["pbp"]

    def long(ids: list[str], plays: pl.DataFrame, extra: list[str]) -> pl.DataFrame:
        out = pl.concat([plays.select(*PLAY, *extra, team="defteam", gsis_id=i) for i in ids])
        out = out.filter(c("gsis_id").is_not_null()).unique([*PLAY, "gsis_id"], maintain_order=True)
        return out.join(mine, on=["gsis_id", "game_id", "team"])

    plays = pbp.with_columns(passed=c("qb_dropback") == 1)
    tfl = long(P.TFL_IDS, plays.filter(c("sack") == 0), [])
    sk = long(list(P.SACK_IDS), plays.filter(c("sack") == 1), [])
    tackles = long(P.TACKLE_IDS, plays.filter(c("sack") == 0), ["yards_gained", "passed"])
    other = tackles.join(tfl.select(*PLAY, "gsis_id"), on=[*PLAY, "gsis_id"], how="anti")
    near = c("yards_gained") <= 2  # includes the few below 0 that got no tackle-for-loss credit
    o = other.group_by(KEY).agg(
        other_n=pl.len(), near_n=near.sum(), far_n=(~near).sum(),
        run_n=(~c("passed")).sum(), pass_n=c("passed").sum(),
        run_near_n=(~c("passed") & near).sum(), run_far_n=(~c("passed") & ~near).sum(),
        pass_near_n=(c("passed") & near).sum(), pass_far_n=(c("passed") & ~near).sum())  # fmt: skip
    nt = tfl.group_by(KEY).agg(nstfl_n=pl.len())

    # hits and sacks on the dropbacks he was charted on; a sack is a hit even where
    # play-by-play gave no hit credit
    on = data["on_field"].filter(c("side") == "defense").select(PLAY).unique()
    charted = pbp.filter(c("qb_dropback") == 1).join(on, on=PLAY, how="semi")
    hit_ids = long(P.HIT_IDS, charted, [])
    sack_ids = long(list(P.SACK_IDS), charted, [])
    hits = pl.concat([hit_ids.select(*PLAY, *KEY), sack_ids.select(*PLAY, *KEY)]).unique([*PLAY, "gsis_id"])
    hits = hits.group_by(KEY).agg(hit_n=pl.len())
    nosack = hit_ids.join(sack_ids.select(*PLAY, "gsis_id"), on=[*PLAY, "gsis_id"], how="anti")
    nosack = nosack.group_by(KEY).agg(nshit_n=pl.len())

    games = P.own_games(data, mt, "defense")
    snaps = games.group_by(KEY).agg(dsnaps=c("defense_snaps").sum())
    s = base
    for part in (o, nt, hits, nosack, snaps):
        s = s.join(part, on=KEY, how="left")
    counts = [x for x in s.columns if x.endswith("_n") and x not in ("tkl_n",)]
    s = s.with_columns(c(counts).fill_null(0))
    per_snap = {k: c(f"{k}_n") / c("dsnaps") for k in
                ("other", "near", "far", "run", "pass", "run_near", "run_far", "pass_near", "pass_far")}  # fmt: skip
    return s.with_columns(
        **per_snap,
        big=(c("sacks_count") + c("nstfl_n")) / c("dsnaps"),
        press=c("pressure_rate"),
        sack=c("sacks"),
        hit=c("hit_n") / c("floor"),
        hit_nosack=c("nshit_n") / c("floor"),
        hit_pbp=c("qb_hit_rate"),
        # whole counts for the thinning
        tackle_count=(c("tackles") * c("dsnaps")).round().cast(pl.Int64),
    )  # fmt: skip


def rusher_qualified(seasons: pl.DataFrame) -> pl.DataFrame:
    """2018-2024, 150+ pass-play snaps, picks' groups and outside-linebacker rule."""
    q = P.qualified(seasons, "rusher")
    return q.filter(c("floor") >= P.FLOOR["rusher"])


H348_X = ["big", "press", "other", "near", "far", "run", "pass", "run_near", "run_far", "pass_near", "pass_far"]
H350_X = ["sack", "hit", "hit_nosack", "hit_pbp", "press"]


def rusher_rows(seasons: pl.DataFrame) -> pl.DataFrame:
    """One row per back-to-back rusher pair, x_ season s and y_ season s+1, for H348 and H350."""
    q = rusher_qualified(seasons)
    cols = sorted(set(H348_X) | set(H350_X))
    p = paired(q, cols, ["big", "sack"])
    return p.drop_nulls([*[f"x_{v}" for v in cols], "y_big", "y_sack"])


def team_rows(data: dict) -> pl.DataFrame:
    """Team defenses, back-to-back seasons 2018-2024: hit and sack rate per dropback faced."""
    pbp = data["pbp"].filter((c("qb_dropback") == 1) & (c("season") >= 2018))
    hit = (c("qb_hit_1_player_id").is_not_null() | c("qb_hit_2_player_id").is_not_null() | (c("sack") == 1))
    t = pbp.group_by(c("defteam").alias("team"), "season").agg(
        sack=(c("sack") == 1).mean(), hit=hit.mean())
    t = t.with_columns(c("sack") - c("sack").mean().over("season"), c("hit") - c("hit").mean().over("season"))
    nxt = t.select("team", (c("season") - 1).alias("season"), y_sack="sack")
    p = t.join(nxt, on=["team", "season"]).rename({"sack": "x_sack", "hit": "x_hit"})
    # the team is the unit that is resampled
    return p.with_columns(gsis_id=c("team"), group=pl.lit("team")).sort("gsis_id", "season")


# ---------------------------------------------------------------- H349: target share


def catch_seasons(data: dict) -> pl.DataFrame:
    """One row per offensive player-season on his main team, with no target floor: receptions per
    dropback on the field (rprr), targets per dropback (tprr), target share in games played."""
    mt = P.main_teams(data, "offense")
    mine = P.own_games(data, mt, "offense").select("gsis_id", "game_id", "season", "team")
    pbp = data["pbp"]
    tg = pbp.filter((c("play_type") == "pass") & (c("sack") == 0) & c("receiver_player_id").is_not_null())
    tg = tg.select(*PLAY, gsis_id="receiver_player_id", team="posteam", rec=c("complete_pass").cast(pl.Float64))
    own = tg.join(mine, on=["gsis_id", "game_id", "team"]).group_by(KEY).agg(targets=pl.len())
    team = tg.group_by("game_id", "team").agg(tm=pl.len())
    tm = mine.join(team, on=["game_id", "team"]).group_by(KEY).agg(tm_tgt=c("tm").sum())
    db = pbp.filter(c("qb_dropback") == 1).select(PLAY)
    on = data["on_field"].filter(c("side") == "offense").select(*PLAY, "gsis_id", "team")
    rt = on.join(mine, on=["gsis_id", "game_id", "team"]).join(db, on=PLAY)
    rt = rt.join(tg.select(*PLAY, "gsis_id", "rec", thrown=pl.lit(1)), on=[*PLAY, "gsis_id"], how="left")
    rt = rt.group_by(KEY).agg(floor=pl.len(), rec=c("rec").sum(), on_tgt=c("thrown").sum())
    s = mt.join(rt, on=KEY).join(own, on=KEY, how="left").join(tm, on=KEY, how="left")
    return s.with_columns(c("targets").fill_null(0)).with_columns(
        rprr=c("rec") / c("floor"), tprr=c("on_tgt") / c("floor"), share=c("targets") / c("tm_tgt")
    ).select(*KEY, "team", "position", "floor", "rprr", "tprr", "share")


def catch_rows(seasons: pl.DataFrame, groups: dict[str, str]) -> pl.DataFrame:
    """Back-to-back pairs with 200+ dropbacks on the field in both."""
    q = seasons.with_columns(group=c("position").replace_strict(groups, default=None, return_dtype=pl.Utf8))
    q = q.filter(c("floor") >= MIN_DROPBACKS).with_columns(ok=c("group").is_not_null())
    return paired(q, ["rprr", "tprr", "share"], ["rprr"]).drop_nulls(["x_rprr", "x_share", "y_rprr"])


def build_all(data: dict) -> dict[str, pl.DataFrame]:
    seasons = rusher_seasons(data)
    catches = catch_seasons(data)
    return {
        "h347": cushion_rows(data),
        "rusher_seasons": seasons,
        "rushers": rusher_rows(seasons),
        "teams": team_rows(data),
        "h349": catch_rows(catches, P.GROUP["receiver"]),
        "h349_rb": catch_rows(catches, RB_GROUP),
    }


def counts(name: str, f: pl.DataFrame) -> dict:
    out = {"rows": name, "pairs": f.height, "players": f["gsis_id"].n_unique(),
           "first_season": f["season"].min(), "last_pair_season": f["season"].max() + 1}  # fmt: skip
    if "moved" in f.columns:
        mv = f.filter(c("moved"))
        out |= {"mover_pairs": mv.height, "mover_players": mv["gsis_id"].n_unique()}
    return out


def main() -> None:
    pl.Config.set_tbl_cols(12)
    pl.Config.set_tbl_rows(40)
    b = build_all(load())
    h = b["h347"]
    rows = [counts("H347 receiver moves", h),
            counts("H347 with the season before he arrived", h.drop_nulls(["p_cush", "p_sep"])),
            counts("H347 with coverage (2018 on)", h.drop_nulls(["man", "depth"])),
            counts("H347 split halves", h.drop_nulls([f"{x}{k}_{s}" for x in "ab" for k in "12" for s in ("cush", "sep")])),
            counts("H348 and H350 rushers", b["rushers"]), counts("H350 team defenses", b["teams"]),
            counts("H349 WR and TE", b["h349"]), counts("H349 running backs", b["h349_rb"])]  # fmt: skip
    print(pl.DataFrame(rows, infer_schema_length=None))
    for k in ("h347", "rushers", "h349"):
        print(k, "by group:", b[k].group_by("group").len().sort("group").rows())


if __name__ == "__main__":
    main()
