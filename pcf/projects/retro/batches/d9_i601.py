# ruff: noqa: E501, I001, B026
"""D9, I601: the replacement's value, beside Elo, against the missing value (D9_bets.md).

Run from pcf/:  python projects/retro/batches/d9_i601.py > projects/retro/batches/d9_i601.txt
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d9_common import DEFJ, LAST, OFFJ, SHIP, Saver, elo_margin, games, hist, job_sums, lazy, lineup, src, team_games, to_game, voe_values, wf_gain, with_ratings  # noqa: E402

from pcf.config import get_config  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
OFF_POS, DEF_POS = ["QB", "RB", "WR", "TE"], ["DL", "LB", "DB"]


def poured() -> pl.DataFrame:
    """game_id, team, gsis_id, share: the Out players' usual shares poured into the available
    players of their position group with a usual share under 50%, in order of usual share."""
    x = lineup().filter(c("position").is_in(OFF_POS + DEF_POS))
    x = x.with_columns(w=pl.when(c("position").is_in(OFF_POS)).then(c("w_off")).otherwise(c("w_def")))
    key = ["game_id", "team", "position"]
    miss = x.filter(c("out")).group_by(key).agg(miss=c("w").sum()).filter(c("miss") > 0)
    cand = x.filter(~c("out") & (c("w") < 0.5)).join(miss, on=key).sort([*key, "w", "gsis_id"], descending=[False, False, False, True, False])
    cand = cand.with_columns(room=1.0 - c("w")).with_columns(before=(c("room").cum_sum().over(key) - c("room")))
    cand = cand.with_columns(share=pl.min_horizontal(c("room"), (c("miss") - c("before")).clip(lower_bound=0.0)))
    return cand.filter(c("share") > 0).select("game_id", "team", "gsis_id", "season", "position", "share")


def from_participation() -> pl.DataFrame:
    """Skill players only: participation's saved forecast share less his usual share, where up."""
    run = "participation/trees_week/" + sorted(p.parent.name for p in (get_config().zone("outputs") / "participation" / "trees_week").glob("*/history.parquet"))[-1]
    import yaml

    reg = yaml.safe_load(Path("projects/registry.yaml").read_text(encoding="utf-8"))
    for p in reg["projects"]:
        if p["id"] == "participation" and "history_runs" in p:
            pinned = p["history_runs"]["trees_week"]
            run = "participation/trees_week/" + str(pinned[max(pinned)])
    print(f"  participation history: {run}")
    h = pl.scan_parquet(get_config().zone("outputs") / run / "history.parquet").filter(c("game_id").str.slice(0, 4).cast(pl.Int32) <= LAST).collect()
    h = h.sort("as_of").unique(["gsis_id", "game_id"], keep="last").select("gsis_id", "game_id", f="mean")
    x = lineup().filter(c("position").is_in(OFF_POS) & ~c("out")).join(h, on=["gsis_id", "game_id"], how="inner")
    return x.with_columns(share=(c("f") - c("w_off")).clip(lower_bound=0.0)).filter(c("share") > 0).select("game_id", "team", "gsis_id", "season", "position", "share")


def value_of(shares: pl.DataFrame, prefix: str) -> pl.DataFrame:
    v = voe_values().filter(c("job").is_in(SHIP))
    x = shares.join(v, left_on=["gsis_id", "season"], right_on=["gsis_id", "use_in"])
    x = x.filter((c("position").is_in(OFF_POS) & c("job").is_in(OFFJ)) | (c("position").is_in(DEF_POS) & c("job").is_in(DEFJ)))
    agg = x.group_by("game_id", "team", "job").agg(s=(c("share") * c("value")).sum())
    out = agg.pivot(on="job", index=["game_id", "team"], values="s")
    out = out.with_columns([pl.lit(0.0).alias(j) for j in SHIP if j not in out.columns]).with_columns(c(SHIP).fill_null(0.0))
    return out.select("game_id", "team", *[c(j).alias(f"{prefix}{j}") for j in SHIP])


save = Saver("d9_i601")
p = poured()
rep = value_of(p, "rep_")
part = value_of(from_participation(), "part_")
miss = job_sums(prefix="v_").select("game_id", "team", *[c(f"v_miss_{j}").alias(f"miss_{j}") for j in SHIP])
print(f"team-games with a poured share, 2019-2024: {p.filter(c('season') >= 2019).select('game_id', 'team').unique().height}")
REP, MISS, PART = [f"rep_{j}" for j in SHIP], [f"miss_{j}" for j in SHIP], [f"part_{j}" for j in OFFJ]
per = games(2016, LAST).select("game_id", team=c("home_team"))
per = pl.concat([per, games(2016, LAST).select("game_id", team=c("away_team"))])
for t in (rep, miss, part):
    per = per.join(t, on=["game_id", "team"], how="left")
per = per.with_columns(c(REP + MISS + [f"part_{j}" for j in SHIP]).fill_null(0.0))

# the change flags of the eighth look, rebuilt by running its flag section
g = games(2016, LAST)
code = Path("projects/team-strength/explore/eighth_look.py").read_text(encoding="utf-8")
code = code[code.index("# ---------------------------------------------------------------- the change flags"):code.index("# ---------------------------------------------------------------- H191")]
ns = {"pl": pl, "c": c, "games": games, "g": g, "lazy": lazy, "src": src, "hist": hist}
exec(code, ns)  # noqa: S102 (our own explore script, run unchanged)
flags, FLAGS = ns["tg"].select("game_id", "team", *ns["FLAGS"]), ns["FLAGS"]
per = per.join(flags, on=["game_id", "team"], how="left").with_columns(c(FLAGS).fill_null(0.0))

d, _ = to_game(g.join(elo_margin().select("game_id", "elo"), on="game_id"), per, FLAGS + REP + MISS + PART)
d = d.filter(c("season") >= 2017).sort("game_id")
ha = lambda cols: [f"{s}_{k}" for s in "ha" for k in cols]  # noqa: E731
print("\n== Margin (next game, walk-forward from 2017)")
wf_gain(d, "margin", ["elo"], ha(REP), 2017, save, "PASS RULE: replacement value beside Elo")
wf_gain(d, "margin", ["elo"], ha(MISS), 2017, save, "missing value beside Elo")
wf_gain(d, "margin", ["elo", *ha(FLAGS)], ha(REP), 2017, save, "replacement value beside Elo and flags")
wf_gain(d, "margin", ["elo", *ha(MISS)], ha(REP), 2017, save, "replacement value beside Elo and the missing value")
wf_gain(d, "margin", ["elo"], ha(PART), 2017, save, "participation's rise (skill) beside Elo")

print("\n== Second outcome: a team's offensive EPA a play, beside its rating and the opponent's defense")
t = with_ratings(team_games(2017))
off = [f"rep_{j}" for j in OFFJ]
dfn = [f"rep_{j}" for j in DEFJ]
t = t.join(per.select("game_id", "team", *off, *[f"miss_{j}" for j in OFFJ]), on=["game_id", "team"], how="left")
t = t.join(per.select("game_id", opponent="team", *dfn, *[f"miss_{j}" for j in DEFJ]), on=["game_id", "opponent"], how="left")
t = t.drop_nulls(["off_epa"]).with_columns(c(off + dfn + MISS).fill_null(0.0)).sort("game_id", "team")
base = ["off_rating", "opp_def_rating", "home"]
t = t.with_columns(c("home").cast(pl.Float64))
wf_gain(t, "off_epa", base, off + dfn, 2017, save, "SECOND: replacement value beside the ratings")
wf_gain(t, "off_epa", base, MISS, 2017, save, "missing value beside the ratings")
save.write()
