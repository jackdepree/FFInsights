"""player-style, second look (2026-12-08): H195's forecast test, effectiveness within role, the
play-by-play measures from 2009, and tackle measures on road games.

Pass rules and odds: projects/player-style/BRIEF.md, "The second look's pass rules and odds"
(commit 9064010), written before this ran. Builds on first_look.py (same tables and measures).

Run from pcf/:  python projects/player-style/explore/second_look.py
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402
from sklearn.linear_model import RidgeCV  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

from pcf.config import get_config  # noqa: E402
from pcf.validation import owners  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import first_look as fl  # noqa: E402

c = pl.col
HERE = Path(__file__).parent
DRAWS = 1000
RNG = np.random.default_rng(1)
ROLES_RUN = "696a3f0b827f48549dfc9e3393655df1"
BASE = {"WR": ("targets", 30), "TE": ("targets", 30), "RB": ("touch", 50), "QB": ("dropbacks", 150),
        "DL": ("snaps", 200), "LB": ("snaps", 200), "DB": ("snaps", 200)}  # fmt: skip
USAGE = {"WR": ("targets", "db"), "TE": ("targets", "db"), "RB": ("touch", "snaps"),
         "DL": ("tackles", "snaps"), "LB": ("tackles", "snaps"), "DB": ("tackles", "snaps")}  # fmt: skip
PBP_ONLY = ["air_target", "yac_catch", "yacoe_catch", "catch_oe", "qb_air", "qb_yac", "qb_yacoe", "qb_cpoe", "qb_scramble",
            "run_outside", "run_middle", "tackle_outside", "tackle_middle", "assisted_share"]  # fmt: skip


def build(j: pl.DataFrame, first: int, last: int) -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    """Season sums per player (s), per player-half (h), per player-game (g), as in the first look."""
    f = fl.on_field(j) if "offense_players" in j.columns else None
    e = fl.events(j)
    g = e if f is None else f.join(e, on=["pid", "game_id", "season", "week"], how="full", coalesce=True)
    num_cols = [k for k, v in g.schema.items() if v in (pl.Float64, pl.UInt32, pl.Int64, pl.Int32) and k not in ("season", "week")]
    g = g.with_columns(*[c(k).fill_null(0).cast(pl.Float64) for k in num_cols])
    for col in ("rec_yds", "rush_yds", "carries", "targets"):
        if col not in g.columns:
            g = g.with_columns(pl.lit(0.0).alias(col))
    g = g.with_columns(scrim=c("rush_yds") + c("rec_yds"), touch=c("carries") + c("targets"), half=(c("week") % 2))
    if "team" not in g.columns:
        g = g.join(team_of_play(j), on=["pid", "game_id"], how="left")
    pos = positions(first, last)
    wt = c("snaps").sum() if "snaps" in g.columns else pl.len()
    team = g.filter(c("team").is_not_null()).group_by("pid", "season", "team").agg(n=wt)
    team = team.sort(["pid", "season", "n", "team"], descending=[False, False, True, False]).unique(["pid", "season"], keep="first", maintain_order=True).select("pid", "season", "team")
    sums = [k for k in g.columns if k not in ("pid", "game_id", "season", "week", "team", "side", "half")]
    s = g.group_by("pid", "season").agg(*[c(k).sum() for k in sums]).join(pos, on=["pid", "season"], how="inner").join(team, on=["pid", "season"], how="left")
    return s, g, pos


def team_of_play(j: pl.DataFrame) -> pl.DataFrame:
    """pid, game_id, team: the side he was on, from the plays he's named in (play-by-play only seasons)."""
    off = ["receiver_player_id", "passer_player_id", "rusher_player_id"]
    dfn = [x for x in j.columns if x.endswith("_player_id") and x not in off]
    parts = [j.select("game_id", pid=c(x), team="posteam") for x in off] + [j.select("game_id", pid=c(x), team="defteam") for x in dfn]
    t = pl.concat(parts).drop_nulls().group_by("pid", "game_id", "team").len()
    return t.sort(["pid", "game_id", "len"], descending=[False, False, True]).unique(["pid", "game_id"], keep="first", maintain_order=True).select("pid", "game_id", "team")


def positions(first: int, last: int) -> pl.DataFrame:
    fs = [str(f) for y in range(first, last + 1) for f in sorted((fl.raw("rosters") / f"season={y}").glob("*.parquet"))]
    r = pl.concat([pl.scan_parquet(f).select("season", "gsis_id", "position") for f in fs], how="vertical_relaxed").filter(c("season") <= last).collect().drop_nulls()
    r = r.sort("gsis_id", "season", "position").unique(["gsis_id", "season"], keep="first", maintain_order=True)
    return r.select(pid="gsis_id", season=c("season").cast(pl.Int32), group=c("position").replace_strict(fl.GROUP, default=None)).drop_nulls()


def pbp_only(first: int, last: int) -> pl.DataFrame:
    """Plays from play-by-play alone, with participation's columns empty (route, coverage, clock)."""
    fs = [str(f) for y in range(first, last + 1) for f in sorted((fl.raw("pbp") / f"season={y}").glob("*.parquet"))]
    p = pl.concat([pl.scan_parquet(f).select(fl.PBP) for f in fs], how="vertical_relaxed")
    p = p.filter((c("season_type") == "REG") & c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0) & (c("season") <= last))
    p = p.with_columns(c("play_id").cast(pl.Int64), c("season").cast(pl.Int32), c("week").cast(pl.Int32)).collect()
    z = pl.lit(0.0)
    return p.with_columns(ttt=z, ttt_n=z, press=z, press_n=z, rt_n=z, screen=z, deep=z)


def roles() -> pl.DataFrame:
    h = pl.read_parquet(get_config().zone("outputs") / "roles-archetypes" / ROLES_RUN / "history.parquet")
    h = h.sort(["gsis_id", "season", "snaps"], descending=[False, False, True]).unique(["gsis_id", "season"], keep="first", maintain_order=True)
    t = [x for x in h.columns if x.startswith("t") and x[1].isdigit()]
    return h.select(*t, pid="gsis_id", season=c("season").cast(pl.Int32), role=c("role").fill_null("none"))


def follows(s: pl.DataFrame, m: str, grp: str, seasons=None) -> tuple[bool, dict]:
    num, den, _, fl_col, flo = fl.MEASURES[m]
    a = s.filter((c("group") == grp) & (c(fl_col) >= flo) & (c(den) > 0)).with_columns(rate=c(num) / c(den))
    nx = a.select("pid", season=c("season") - 1, rate_n=c("rate"), team_n=c("team"))
    p = a.join(nx, on=["pid", "season"]).with_columns(moved=(c("team") != c("team_n")).fill_null(False))
    if seasons is not None:
        p = p.filter(c("season").is_in(seasons))
    p = p.rename({"rate": m, "rate_n": f"{m}_n"})
    if p.filter(c("moved")).height < 8:
        return False, {}
    k = owners.kept(p, m, seed=0, draws=DRAWS)
    d = p.with_columns(c(m) - c(m).mean().over("season"), c(f"{m}_n") - c(f"{m}_n").mean().over("season"))
    lo, hi = owners._boot(d.filter(c("moved")), m, f"{m}_n", 0, DRAWS)
    k["mv_lo"], k["mv_hi"], k["kept_lo"], k["kept_hi"] = lo, hi, *owners.kept_interval(p, m, seed=0, draws=DRAWS)
    return bool(k["stayers"] >= 0.2 and k["share_kept"] >= 0.5 and lo > 0), k


def effective(s: pl.DataFrame, m: str, grp: str, by: list[str], seasons=None) -> tuple[bool | None, float, float, float]:
    num, den, _, fl_col, flo = fl.MEASURES[m]
    en, ed = fl.EFF.get(grp, (None, None))
    if en is None:
        return None, np.nan, np.nan, np.nan
    a = s.filter((c("group") == grp) & (c(fl_col) >= flo) & (c(den) > 0) & (c(ed) > 0)).with_columns(rate=c(num) / c(den), eff=c(en) / c(ed))
    if seasons is not None:
        a = a.filter(c("season").is_in(seasons))
    a = a.with_columns(c("rate") - c("rate").mean().over(by), c("eff") - c("eff").mean().over(by))
    r, lo, hi = fl.r_boot(a["pid"].to_numpy(), a["rate"].to_numpy(), a["eff"].to_numpy(), draws=DRAWS)
    return bool(abs(r) >= 0.3 and (lo > 0 or hi < 0)), r, lo, hi


def sort_of(fol: bool, eff: bool | None) -> str:
    if eff is None:
        return "follows (no effectiveness measure)" if fol else "team's (no effectiveness measure)"
    return {(True, True): "TALENT", (True, False): "STYLE", (False, True): "system's", (False, False): "usage/scorer"}[(fol, eff)]


def gain(y, yhat) -> tuple[float, float]:
    return float(np.sum((y - yhat) ** 2)), float(np.sum(y**2))


def main() -> None:
    out = fl.Out("second_look")
    j = fl.plays()
    s, g, pos = build(j, fl.FIRST, fl.LAST)
    rl = roles()
    s = s.join(rl, on=["pid", "season"], how="left").with_columns(c("role").fill_null("none"))
    out(f"player-seasons 2016-2024: {s.height:,}; with a roles-archetypes role: {s.filter(c('role') != 'none').height:,}")

    # ---------------------------------------------------------- 1. effectiveness within role, every cell sorted again
    first = pl.read_csv(HERE / "first_look_cells.csv")
    out("\n== 1. every cell sorted again with effectiveness within role (season, group and fine role out; QB within position)")
    cells = []
    for row in first.iter_rows(named=True):
        m, grp = row["measure"], row["group"]
        if m not in fl.MEASURES:
            continue
        by = ["season", "group"] if grp == "QB" else ["season", "group", "role"]
        eff, r, lo, hi = effective(s, m, grp, by)
        new = "noise" if row["sort"] == "noise" else sort_of(bool(row["follows"]), eff)
        cells.append({"measure": m, "group": grp, "follows": bool(row["follows"]), "eff_pos": row["eff_r"], "eff_role": r, "eff_role_lo": lo, "eff_role_hi": hi, "sort_first": row["sort"], "sort_role": new})
        flag = "  <== CHANGED" if new != row["sort"] else ""
        ep = row["eff_r"] if row["eff_r"] is not None else np.nan
        out(f"{m:15} {grp:3} eff within position {ep:+.2f} -> within role {r:+.2f} ({lo:+.2f} to {hi:+.2f}): {row['sort']} -> {new}{flag}")
    ct = pl.DataFrame(cells)
    ct.write_csv(HERE / "second_look_cells.csv")
    ch = ct.filter(c("sort_first") != c("sort_role"))
    out(f"cells that changed sort: {ch.height} (Claude 60% for 5+); TE shotgun: {ct.filter((c('measure') == 'shotgun') & (c('group') == 'TE'))['sort_role'].to_list()} (Claude 75% it leaves talent)")
    out("the sort, counted (within role): " + "; ".join(f"{a} {b}" for a, b in ct.group_by("sort_role").len().sort("len", descending=True).rows()))

    # ---------------------------------------------------------- 2. H195's forecast test
    out("\n== 2. H195: sort on seasons through 2020, forecast movers' next seasons 2021-2024")
    early_pairs, early_eff = [2016, 2017, 2018, 2019], [2016, 2017, 2018, 2019, 2020]
    sort_e = {}
    for row in ct.iter_rows(named=True):
        m, grp = row["measure"], row["group"]
        if row["sort_first"] == "noise":
            continue
        fol, _ = follows(s, m, grp, early_pairs)
        by = ["season", "group"] if grp == "QB" else ["season", "group", "role"]
        eff, *_ = effective(s, m, grp, by, early_eff)
        sort_e[(m, grp)] = sort_of(fol, eff)
    for grp in fl.OFF + fl.DEF:
        out(f"  early sort {grp}: talent {[m for (m, gg), v in sort_e.items() if gg == grp and v == 'TALENT']}; style {[m for (m, gg), v in sort_e.items() if gg == grp and v == 'STYLE']}")
    res = {"eff": {"talent": [], "style": []}, "use": {"talent": [], "style": []}}
    obv = []
    used = []
    for grp in ["QB", "RB", "WR", "TE", "DL", "LB", "DB"]:
        tal = [m for (m, gg), v in sort_e.items() if gg == grp and v == "TALENT"]
        sty = [m for (m, gg), v in sort_e.items() if gg == grp and v == "STYLE"]
        if not tal or not sty:
            out(f"  {grp}: skipped (talent {len(tal)}, style {len(sty)} cells; both needed)")
            continue
        bcol, bfl = BASE[grp]
        en, ed = fl.EFF[grp]
        a = s.filter((c("group") == grp) & (c(bcol) >= bfl) & (c(ed) > 0)).with_columns(eff=c(en) / c(ed))
        by = ["season", "group"] if grp == "QB" else ["season", "group", "role"]
        a = a.with_columns(eff=c("eff") - c("eff").mean().over(by))
        if grp in USAGE:
            un, ud = USAGE[grp]
            a = a.with_columns(use=pl.when(c(ud) > 0).then(c(un) / c(ud)).otherwise(None)).with_columns(use=c("use") - c("use").mean().over("season"))
        else:
            a = a.with_columns(use=pl.lit(None, pl.Float64))
        feats = []
        for m in tal + sty:
            num, den, _, fl_col, flo = fl.MEASURES[m]
            a = a.with_columns(pl.when((c(fl_col) >= flo) & (c(den) > 0)).then(c(num) / c(den)).otherwise(None).alias(f"x_{m}"))
            a = a.with_columns((c(f"x_{m}") - c(f"x_{m}").mean().over("season")).fill_null(0.0))
            feats.append(f"x_{m}")
        tcols = [x for x in a.columns if x.startswith("t") and len(x) > 1 and x[1].isdigit() and "_" in x]
        nx = a.select("pid", season=c("season") - 1, eff_n=c("eff"), use_n=c("use"), team_n=c("team"))
        p = a.join(nx, on=["pid", "season"]).with_columns(moved=(c("team") != c("team_n")).fill_null(False))
        tr = p.filter(c("season") <= 2019)
        te = p.filter((c("season") >= 2020) & c("moved"))
        used.append(f"{grp} (talent {tal}, style {sty}; train pairs {tr.height}, test movers {te.height})")
        for target in ("eff", "use"):
            if target == "use" and grp not in USAGE:
                continue
            trt = tr.filter(c(f"{target}_n").is_not_null())
            tet = te.filter(c(f"{target}_n").is_not_null())
            for kind, cols in (("talent", [f"x_{m}" for m in tal]), ("style", [f"x_{m}" for m in sty])):
                mdl = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 4, 25))).fit(trt.select(cols).to_numpy(), trt[f"{target}_n"].to_numpy())
                yhat = mdl.predict(tet.select(cols).to_numpy())
                y = tet[f"{target}_n"].to_numpy()
                res[target][kind].append(pl.DataFrame({"pid": tet["pid"], "grp": grp, "y": y, "yhat": yhat}))
        # 3. the obvious-input check: own last effectiveness and the role table, with and without talent
        if tcols:
            base_cols = ["eff", *tcols]
            trt = tr.filter(c("eff_n").is_not_null()).with_columns(*[c(x).fill_null(0.0) for x in tcols])
            tet = te.filter(c("eff_n").is_not_null()).with_columns(*[c(x).fill_null(0.0) for x in tcols])
            preds = {}
            for kind, cols in (("base", base_cols), ("base+talent", base_cols + [f"x_{m}" for m in tal])):
                mdl = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 4, 25))).fit(trt.select(cols).to_numpy(), trt["eff_n"].to_numpy())
                preds[kind] = mdl.predict(tet.select(cols).to_numpy())
            obv.append(pl.DataFrame({"pid": tet["pid"], "grp": grp, "y": tet["eff_n"].to_numpy(), "b": preds["base"], "bt": preds["base+talent"]}))
    out("  groups used: " + " | ".join(used))

    def pooled(dt: pl.DataFrame, dsy: pl.DataFrame) -> tuple[float, float, float, float, float]:
        y, a, b = dt["y"].to_numpy(), dt["yhat"].to_numpy(), dsy["yhat"].to_numpy()
        pid = dt["pid"].to_numpy()

        def g_(idx):
            s0 = np.sum(y[idx] ** 2)
            return 1 - np.sum((y[idx] - a[idx]) ** 2) / s0, 1 - np.sum((y[idx] - b[idx]) ** 2) / s0
        allidx = np.arange(len(y))
        ga, gb = g_(allidx)
        u, inv = np.unique(pid, return_inverse=True)
        diffs = []
        for _ in range(DRAWS):
            w = np.bincount(RNG.integers(0, len(u), len(u)), minlength=len(u))[inv]
            x, z = g_(np.repeat(allidx, w))
            diffs.append(x - z)
        lo, hi = np.quantile(diffs, [0.05, 0.95])
        return ga, gb, ga - gb, float(lo), float(hi)

    verdict = {}
    for target, label in (("eff", "next season's effectiveness (within role)"), ("use", "next season's usage")):
        dt = pl.concat(res[target]["talent"])
        ds = pl.concat(res[target]["style"])
        ga, gb, d, lo, hi = pooled(dt, ds)
        verdict[target] = (d, lo, hi)
        out(f"  {label}, movers 2021-2024 pooled ({dt.height} rows): talent {100 * ga:+.2f}%, style {100 * gb:+.2f}%; talent minus style {100 * d:+.2f} points (90% {100 * lo:+.2f} to {100 * hi:+.2f})")
        for grp in dt["grp"].unique(maintain_order=True).to_list():
            t1, s1 = dt.filter(c("grp") == grp), ds.filter(c("grp") == grp)
            s0 = np.sum(t1["y"].to_numpy() ** 2)
            out(f"      {grp}: n {t1.height}; talent {100 * (1 - np.sum((t1['y'] - t1['yhat']).to_numpy() ** 2) / s0):+.2f}%, style {100 * (1 - np.sum((s1['y'] - s1['yhat']).to_numpy() ** 2) / s0):+.2f}%")
    d_e, lo_e, _ = verdict["eff"]
    d_u = verdict["use"][0]
    held = bool(d_e > 0 and lo_e > 0 and d_u <= 0)
    out(f"H195 as registered (talent beats style on effectiveness with the interval above 0, AND style at least as good on usage): {'HELD' if held else 'failed'}")
    out(f"  part 1 (effectiveness): {'yes' if d_e > 0 and lo_e > 0 else 'no'}; part 2 (style at least as good on usage): {'yes' if d_u <= 0 else 'no'}")
    if obv:
        o = pl.concat(obv)
        y, b, bt = o["y"].to_numpy(), o["b"].to_numpy(), o["bt"].to_numpy()
        pid = o["pid"].to_numpy()
        s0 = np.sum(y**2)
        g0, g1 = 1 - np.sum((y - b) ** 2) / s0, 1 - np.sum((y - bt) ** 2) / s0
        u, inv = np.unique(pid, return_inverse=True)
        dd = []
        for _ in range(DRAWS):
            w = np.bincount(RNG.integers(0, len(u), len(u)), minlength=len(u))[inv]
            idx = np.repeat(np.arange(len(y)), w)
            s1 = np.sum(y[idx] ** 2)
            dd.append((np.sum((y[idx] - b[idx]) ** 2) - np.sum((y[idx] - bt[idx]) ** 2)) / s1)
        lo, hi = np.quantile(dd, [0.05, 0.95])
        out(f"\n== 3. the obvious-input check (movers 2021-2024, {o.height} rows): own last effectiveness and the role table {100 * g0:+.2f}%; with talent {100 * g1:+.2f}%; talent adds {100 * (g1 - g0):+.2f} points (90% {100 * lo:+.2f} to {100 * hi:+.2f}); Claude 30% it clearly adds")

    # ---------------------------------------------------------- 4. play-by-play measures from 2009
    out("\n== 4. play-by-play measures, 2009-2024 (more movers); kept and follows")
    j9 = pbp_only(2009, 2015)
    s9, g9, pos9 = build(j9, 2009, 2015)
    # the 2016-2024 seasons from the first look's frame, play-by-play columns only, to keep one definition
    s_all = pl.concat([s9.select([x for x in s9.columns if x in s.columns]), s.select([x for x in s9.columns if x in s.columns])], how="diagonal_relaxed")
    for m in PBP_ONLY:
        for grp in fl.MEASURES[m][2]:
            fol, k = follows(s_all, m, grp)
            fol16, k16 = follows(s, m, grp)
            if not k:
                continue
            out(f"{m:15} {grp:3} 2009-2024: movers {k['movers']:4d}, stayers {k['stayers']:+.2f}, movers {k['movers_r']:+.2f} ({k['mv_lo']:+.2f}), kept {100 * k['share_kept']:4.0f}% ({100 * k['kept_lo']:.0f} to {100 * k['kept_hi']:.0f}) {'FOLLOWS' if fol else '-------'} | 2016-2024 {'FOLLOWS' if fol16 else '-------'} ({k16.get('movers', 0)} movers)")

    # ---------------------------------------------------------- 5. tackle measures on road games
    out("\n== 5. tackle measures on road games only (his home scorer drops out)")
    home = j.select("game_id", home_team=c("game_id").str.split("_").list.get(3)).unique()
    rg = g.join(home, on="game_id").filter(c("team").is_not_null() & (c("team") != c("home_team")))
    rs = rg.group_by("pid", "season").agg(*[c(k).sum() for k in ("tackles", "assisted", "t_out", "t_mid", "t_gap_n")]).join(pos, on=["pid", "season"]).join(
        s.select("pid", "season", "team"), on=["pid", "season"], how="left")
    for m, (num, den, flo) in {"assisted_share": ("assisted", "tackles", 12), "tackle_outside": ("t_out", "t_gap_n", 12), "tackle_middle": ("t_mid", "t_gap_n", 12)}.items():
        for grp in fl.DEF:
            a = rs.filter((c("group") == grp) & (c(den) >= flo)).with_columns(rate=c(num) / c(den))
            nx = a.select("pid", season=c("season") - 1, rate_n=c("rate"), team_n=c("team"))
            p = a.join(nx, on=["pid", "season"]).with_columns(moved=(c("team") != c("team_n")).fill_null(False)).rename({"rate": m, "rate_n": f"{m}_n"})
            k = owners.kept(p, m, seed=0, draws=DRAWS)
            d = p.with_columns(c(m) - c(m).mean().over("season"), c(f"{m}_n") - c(f"{m}_n").mean().over("season"))
            lo, hi = owners._boot(d.filter(c("moved")), m, f"{m}_n", 0, DRAWS)
            fol = bool(k["stayers"] >= 0.2 and k["share_kept"] >= 0.5 and lo > 0)
            out(f"{m:15} {grp}: pairs {p.height}, movers {k['movers']}; stayers {k['stayers']:+.2f}, movers {k['movers_r']:+.2f} ({lo:+.2f} to {hi:+.2f}); kept {100 * k['share_kept']:.0f}% {'FOLLOWS' if fol else '-------'}")
    out.save()


if __name__ == "__main__":
    main()
