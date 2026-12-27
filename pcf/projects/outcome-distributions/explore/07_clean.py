"""Step 7, H283: clean each past week's running with that week's passing efficiency, and use
what is left (the miss against the expected day) to set next week's floor and ceiling."""

from __future__ import annotations

import importlib

import numpy as np
import od
import polars as pl

c = pl.col
KEYS = od.KEYS
WINDOW = 6
r2 = importlib.import_module("round2")


def schedule() -> pl.DataFrame:
    return od.table("team_game/schedule").select("game_id", "team", "season", "kickoff")


def team_days() -> pl.DataFrame:
    """Per team-game: passing EPA a dropback, designed-run count and yards."""
    p = od.table("play/pbp").filter(c("play_type").is_in(["pass", "run"]) & c("epa").is_not_null()
                                    & (c("qb_kneel") == 0))
    t = p.group_by("game_id", team="posteam").agg(
        pass_eff=c("epa").filter(c("qb_dropback") == 1).mean(),
        carries=(c("qb_dropback") != 1).sum(),
        rush_yds=c("yards_gained").filter(c("qb_dropback") != 1).sum())
    return t.join(schedule(), on=["game_id", "team"]).sort("kickoff", "game_id", "team").drop_nulls()


def expected(t: pl.DataFrame) -> pl.DataFrame:
    """What a day's passing alone would predict for the run, fit on earlier seasons; `shift_*` is
    that expectation minus the average day."""
    out = []
    for season in range(2017, 2025):
        past = t.filter(c("season") < season)
        now = t.filter(c("season") == season)
        x = past["pass_eff"].to_numpy()
        new = []
        for col in ("carries", "rush_yds"):
            coef = np.polyfit(x, past[col].to_numpy().astype(float), 2)
            new.append(pl.Series(f"shift_{col}", np.polyval(coef, now["pass_eff"].to_numpy()) - past[col].mean()))
        out.append(now.with_columns(new))
    return pl.concat(out)


def swapped(t: pl.DataFrame, seed: int) -> pl.DataFrame:
    """A copy: each team-game is cleaned with another team's passing that week."""
    rng = np.random.default_rng(seed)
    week = c("game_id").str.slice(0, 7)
    g = t.with_columns(_r=pl.Series(rng.random(t.height))).with_row_index("_i")
    vals = g.sort(week, "_r").select("pass_eff").with_columns(g.sort(week, "_i")["_i"]).sort("_i")
    return t.with_columns(vals["pass_eff"])


def games() -> pl.DataFrame:
    """Every rostered RB's games: his carries and rushing yards (0 if he played without one)."""
    st = od.table("player_game/stats").select(*KEYS, "carries", "rushing_yards")
    ro = od.table("player_game/roster").select(*KEYS, "team", "position").filter(c("position") == "RB")
    snaps = od.table("player_game/snaps").select(*KEYS, "offense_snaps")
    g = ro.join(snaps, on=KEYS).filter(c("offense_snaps") > 0).join(st, on=KEYS, how="left")
    return g.join(schedule(), on=["game_id", "team"]).with_columns(
        c("carries", "rushing_yards").fill_null(0).cast(pl.Float64))


def history(g: pl.DataFrame, e: pl.DataFrame) -> pl.DataFrame:
    """Per player-game, from his earlier games: mean and spread of the raw and the cleaned lines."""
    d = g.join(e.select("game_id", "team", "shift_carries", "shift_rush_yds",
                        team_c="carries", team_y="rush_yds"), on=["game_id", "team"], how="left")
    share = (c("carries") / c("team_c")).fill_nan(0).fill_null(0).clip(0, 1)
    d = d.with_columns(
        cl_car=c("carries") - share * c("shift_carries").fill_null(0),
        cl_yds=c("rushing_yards") - share * c("shift_rush_yds").fill_null(0)).sort("gsis_id", "kickoff")
    cols = []
    for name, col in (("raw_car", "carries"), ("raw_yds", "rushing_yards"), ("cl_car", "cl_car"),
                      ("cl_yds", "cl_yds")):
        past = c(col).shift(1)
        cols += [past.rolling_mean(WINDOW, min_samples=1).over("gsis_id").alias(f"{name}_m"),
                 past.rolling_std(WINDOW, min_samples=2).over("gsis_id").alias(f"{name}_s")]
    return d.with_columns(cols).select(*KEYS, *[x.meta.output_name() for x in cols])


RAW = ["raw_car_m", "raw_car_s", "raw_yds_m", "raw_yds_s"]
CLEAN = ["cl_car_m", "cl_car_s", "cl_yds_m", "cl_yds_s"]


def main() -> None:
    f = r2.parts(od.frame().with_columns(mean=c("r1")))
    days = team_days()
    e = expected(days)
    g = games()
    rb = c("position") == "RB"

    def attach(hist):
        d = f.join(hist, on=KEYS, how="left", maintain_order="left")
        return d.with_columns(
            mean=c("r1"), rmean=c("m_rush_yds"),
            ry=pl.when(c("y").is_not_null()).then(c("a_rush_yds").fill_null(0).cast(pl.Float64)))

    d = attach(history(g, e))
    copies = [attach(history(g, expected(swapped(days, s)))) for s in range(1, od.COPIES + 1)]
    rows = od.on_rows_keys().join(d.filter(rb).select(KEYS), on=KEYS, how="semi")
    for target, mean, label in (("ry", "rmean", "rushing yards"), ("y", "mean", "fantasy points")):
        kw = dict(target=target, mean=mean, keep=rb)
        none = od.qr_walk(d, **kw).join(rows, on=KEYS, how="semi")

        def run(frame, cols, kw=kw):
            base = od.qr_walk(frame, **kw)
            return od.qr_walk(frame, cols, levels=(0.1, 0.9), base=base, **kw).join(rows, on=KEYS, how="semi")

        raw = run(d, RAW)
        clean = run(d, CLEAN)
        both = run(d, RAW + CLEAN)
        width = lambda x: float((x["q90"] - x["q10"]).mean())  # noqa: E731
        print(f"\n== H283, {label} ({clean.height} RB rows): mean width none {width(none):.2f}, raw history "
              f"{width(raw):.2f}, cleaned {width(clean):.2f}, both {width(both):.2f}; corr raw/cleaned "
              f"{d.select(pl.corr('raw_yds_m', 'cl_yds_m', method='pearson')).item():.3f}")
        od.record(f"H283 {label}: raw history vs none", raw, none)
        od.record(f"H283 {label}: cleaned replaces raw", clean, raw, [od.compare(run(k, CLEAN), raw)["gain"] for k in copies])
        print(f"   {od.by_level(clean, raw)}")
        od.record(f"H283 {label}: cleaned joins raw", both, raw, [od.compare(run(k, RAW + CLEAN), raw)["gain"] for k in copies])
        print(f"   {od.by_level(both, raw)}")

    # W37: passing-driven noise written into past games (the team's total, and each back's share of
    # it), which cleaning should take back out
    z = (c("pass_eff") - c("pass_eff").mean()) / c("pass_eff").std()
    print(f"\n   what a day's passing moves the expected team rushing yards by: sd {e['shift_rush_yds'].std():.1f}")
    for size in (30.0, 80.0):
        loud_days = days.with_columns(rush_yds=c("rush_yds") + size * z)
        loud = g.join(loud_days.select("game_id", "team", k=size * z, team_y="rush_yds", team_c="carries"),
                      on=["game_id", "team"], how="left")
        share = (c("carries") / c("team_c")).fill_nan(0).fill_null(0).clip(0, 1)
        loud = loud.with_columns(rushing_yards=c("rushing_yards") + share * c("k").fill_null(0))
        p = attach(history(loud.drop("k", "team_y", "team_c"), expected(loud_days)))
        # the cleaning itself: does cleaned history get back to the quiet history?
        q = p.join(d.select(*KEYS, true="cl_yds_m"), on=KEYS).filter(rb).drop_nulls(["true", "raw_yds_m", "cl_yds_m"])
        print(f"   {size:.0f} yards: correlation with the quiet cleaned history, raw "
              f"{q.select(pl.corr('true', 'raw_yds_m')).item():.3f}, cleaned {q.select(pl.corr('true', 'cl_yds_m')).item():.3f}")
        # and give the quiet history a real hold on the width, so the lines have something to find
        p = p.join(d.select(*KEYS, true="cl_yds_m"), on=KEYS, how="left", maintain_order="left")
        p = od.plant_width(p, "true", 0.3, mean="rmean", target="ry")
        kw = dict(target="ry", mean="rmean", keep=rb)
        base = od.qr_walk(p, **kw)
        a, b = (od.qr_walk(p, cols, levels=(0.1, 0.9), base=base, **kw).join(rows, on=KEYS, how="semi")
                for cols in (CLEAN, RAW))
        print(f"   planted passing-driven noise, {size:.0f} team yards per sd: cleaned vs raw "
              f"{od.fmt(od.compare(a, b))}", flush=True)

    # W32: the team's rushing yards and margin, raw against cleaned team history
    team = e.sort("team", "kickoff").with_columns(
        cl=c("rush_yds") - c("shift_rush_yds")).with_columns(
        raw_m=c("rush_yds").shift(1).rolling_mean(WINDOW, min_samples=1).over("team"),
        cl_m=c("cl").shift(1).rolling_mean(WINDOW, min_samples=1).over("team"))
    pre = od.table("team_game/pregame").select("game_id", "team", "spread")
    res = od.table("team_game/result").select("game_id", "team", "margin")
    team = team.join(pre, on=["game_id", "team"]).join(res, on=["game_id", "team"]).drop_nulls(
        ["raw_m", "cl_m", "spread"])
    team = team.with_columns(week_id=c("season") * 100 + c("game_id").str.slice(5, 2).cast(pl.Int32)).sort(
        "week_id", "game_id", "team")
    week, season = team["week_id"].to_numpy(), team["season"].to_numpy()
    for target in ("rush_yds", "margin"):
        y = team[target].to_numpy().astype(float)
        loss = {}
        for name in ("raw_m", "cl_m"):
            x = np.column_stack([np.ones(team.height), team["spread"].to_numpy(), team[name].to_numpy()])
            q = np.full((team.height, 3), np.nan)
            for step in np.unique(week[np.isin(season, od.TEST)]):
                tr, te = week < step, week == step
                for i, tau in enumerate(od.LEVELS):
                    q[te, i] = x[te] @ od.fit_q(x[tr], y[tr], np.ones(tr.sum()), tau, iters=80)
            t = team.select(c("team").alias("gsis_id"), "game_id", "season", "week_id").with_columns(
                y=pl.Series(y), q10=pl.Series(q[:, 0]), q50=pl.Series(q[:, 1]), q90=pl.Series(q[:, 2]))
            loss[name] = od.with_loss(t.filter(c("q10").is_not_nan()))
        od.record(f"H283 W32 team {target}: cleaned vs raw history", loss["cl_m"], loss["raw_m"])
    od.save_results("clean")


if __name__ == "__main__":
    main()
