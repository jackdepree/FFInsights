"""Step 4, game script: H280 (causal design), I1022, H279, I1021, I1027."""

from __future__ import annotations

import glob

import numpy as np
import od
import polars as pl

from pcf.validation.compare import block_interval

c = pl.col
KEYS = od.KEYS
rng0 = np.random.default_rng(0)


def pbp() -> pl.DataFrame:
    return od.table("play/pbp").select(
        "game_id", "season", "week", "posteam", "defteam", "game_half", "play_type", "epa",
        "qb_kneel", "rusher_player_id", "receiver_player_id", "total_home_score", "total_away_score",
        "home_team", "game_seconds_remaining", "yards_gained", "qb_dropback", "play_id")


def boot(x: np.ndarray, y: np.ndarray, weeks: np.ndarray, k: int = 2000) -> tuple:
    """OLS coefficients with a 90% interval from resampling weeks."""
    ids, inv = np.unique(weeks, return_inverse=True)
    p = x.shape[1]
    xx, xy = np.zeros((len(ids), p, p)), np.zeros((len(ids), p))
    np.add.at(xx, inv, x[:, :, None] * x[:, None, :])
    np.add.at(xy, inv, x * y[:, None])
    est = np.linalg.solve(xx.sum(0), xy.sum(0))
    rng = np.random.default_rng(0)
    draws = []
    for _ in range(k):
        i = rng.integers(0, len(ids), len(ids))
        draws.append(np.linalg.solve(xx[i].sum(0), xy[i].sum(0)))
    lo, hi = np.percentile(draws, [5, 95], axis=0)
    return est, lo, hi


# ------------------------------------------------------------------ H280
def h280_table(p: pl.DataFrame) -> pl.DataFrame:
    plays = p.filter(c("play_type").is_in(["pass", "run"]) & c("epa").is_not_null())
    first = plays.filter(c("game_half") == "Half1")
    d1 = first.group_by("game_id", team="defteam").agg(def1h=-c("epa").mean())
    o1 = first.group_by("game_id", team="posteam").agg(off1h=c("epa").mean())
    half = p.filter(c("game_half") == "Half1").sort("play_id").group_by("game_id").agg(
        h=c("total_home_score").max(), a=c("total_away_score").max(), home=c("home_team").first())
    runs = p.filter((c("play_type") == "run") & (c("qb_kneel") == 0) & c("rusher_player_id").is_not_null())
    ro = od.table("player_game/roster").select(*KEYS, "position")
    runs = runs.join(ro, left_on=["rusher_player_id", "game_id"], right_on=KEYS, how="inner")
    rb = runs.filter(c("position") == "RB").group_by(
        "game_id", team="posteam", gsis_id="rusher_player_id").agg(
        car=pl.len(), car2=(c("game_half") != "Half1").sum(), car1=(c("game_half") == "Half1").sum())
    # the lead back: most carries over the team's previous four games, among backs who played
    st = od.table("player_game/stats").join(ro, on=KEYS).filter(c("position") == "RB")
    sched = od.table("team_game/schedule").select("game_id", "team", "kickoff", "season")
    team_of = od.table("player_game/roster").select(*KEYS, "team")
    st = st.join(team_of, on=KEYS).join(sched.drop("season"), on=["game_id", "team"])
    st = st.sort("gsis_id", "kickoff").with_columns(
        usual=c("carries").fill_null(0).shift(1).rolling_mean(4, min_samples=1).over("gsis_id"),
        pts=(c("fantasy_points") + c("fantasy_points_ppr")) / 2)
    lead = st.filter(c("usual").is_not_null()).sort("usual", descending=True).unique(
        ["game_id", "team"], keep="first", maintain_order=True).select(
        "game_id", "team", "gsis_id", game_pts="pts", game_car="carries")
    lead = lead.join(rb.select("game_id", "team", "gsis_id", "car2"),
                     on=["game_id", "team", "gsis_id"], how="left").with_columns(c("car2").fill_null(0))
    team_rb = rb.group_by("game_id", "team").agg(team_car2=c("car2").sum(), team_car=c("car").sum())
    pre = od.table("team_game/pregame").select("game_id", "team", "season", "spread")
    res = od.table("team_game/result").select("game_id", "team", "margin")
    d = pre.join(d1, on=["game_id", "team"]).join(o1, on=["game_id", "team"]).join(
        half, on="game_id").join(res, on=["game_id", "team"]).join(team_rb, on=["game_id", "team"]).join(
        lead.drop("gsis_id"), on=["game_id", "team"], how="left")
    d = d.with_columns(
        half_margin=pl.when(c("team") == c("home")).then(c("h") - c("a")).otherwise(c("a") - c("h")),
        week_id=c("game_id").str.slice(0, 4).cast(pl.Int32) * 100 + c("game_id").str.slice(5, 2).cast(pl.Int32))
    opn = od.table("team_game/openers", [2023, 2024]).select("game_id", "team", "open_spread")
    d = d.join(opn, on=["game_id", "team"], how="left")
    return d.drop_nulls(["def1h", "off1h", "spread", "half_margin", "car2"]).sort("week_id", "game_id", "team")


def effect(d: pl.DataFrame, y: str, controls: list[str], treat: str) -> tuple:
    g = d.drop_nulls([y, *controls, treat])
    x = np.column_stack([np.ones(g.height), g[treat].to_numpy().astype(float),
                         *[g[n].to_numpy().astype(float) for n in controls]])
    est, lo, hi = boot(x, g[y].to_numpy().astype(float), g["week_id"].to_numpy())
    return est[1], lo[1], hi[1], g.height


def h280(p: pl.DataFrame) -> None:
    d = h280_table(p)
    cut = d["def1h"].quantile(0.8)
    d = d.with_columns(top=(c("def1h") >= cut).cast(pl.Float64),
                       def_sd=c("def1h") / c("def1h").std())
    print(f"== H280: {d.height} team-games 2016-2024; 'top fifth' = first-half defensive EPA saved >= "
          f"{cut:.3f} a play")
    for treat in ("top", "def_sd"):
        print(f"-- {treat}")
        for y in ("car2", "team_car2", "game_car", "game_pts", "margin"):
            for controls in (["spread", "off1h"], ["spread", "off1h", "half_margin"]):
                e, lo, hi, n = effect(d, y, controls, treat)
                print(f"  {y:10s} given {'+'.join(controls):28s}: {e:+.2f} ({lo:+.2f} to {hi:+.2f}) n {n}")
    seasons = {s: round(float(effect(d.filter(c("season") == s), "car2", ["spread", "off1h"], "top")[0]), 2)
               for s in range(2016, 2025)}
    print("  lead back 2nd-half carries by season:", seasons)
    o = d.filter(c("open_spread").is_not_null())
    e, lo, hi, n = effect(o, "car2", ["open_spread", "off1h"], "top")
    print(f"  with the opener in place of the closing spread (2023-24): {e:+.2f} ({lo:+.2f} to {hi:+.2f}) n {n}")
    nulls = []
    for s in range(1, od.COPIES + 1):
        rng = np.random.default_rng(s)
        g = d.with_columns(_r=pl.Series(rng.random(d.height))).with_row_index("_i")
        vals = g.sort("week_id", "_r").select("top").with_columns(g.sort("week_id", "_i")["_i"]).sort("_i")
        nulls.append(effect(d.with_columns(vals["top"]), "car2", ["spread", "off1h"], "top")[0])
    real = effect(d, "car2", ["spread", "off1h"], "top")[0]
    print(f"  shuffled within week: largest {max(nulls):+.2f}, smallest {min(nulls):+.2f}; real {real:+.2f} "
          f"beats {sum(real > n for n in nulls)}/{od.COPIES}")
    fake = d.with_columns(car2=c("car2") + 2 * c("top"))
    print(f"  planted +2 carries after a top-fifth half: {effect(fake, 'car2', ['spread', 'off1h'], 'top')[0]:+.2f} "
          f"(expected {real + 2:+.2f})")


# ------------------------------------------------------------------ I1022
def i1022(f: pl.DataFrame) -> None:
    (path,) = glob.glob(f"{od.os.environ['PCF_DATA_DIR']}/outputs/team-efficiency/off_next3_change/"
                        "0d6fc9fb783b4198aafb17dc3f730bf1/history.parquet")
    h = pl.read_parquet(path).select("game_id", "team", own_def="def_rating")
    res = od.table("team_game/result").select("game_id", "team", "margin", "points_against")
    j = h.join(res, on=["game_id", "team"])
    print(f"\n== I1022: def_rating against points allowed r {np.corrcoef(j['own_def'], j['points_against'])[0, 1]:+.3f}")
    sp = od.spread_open().with_columns(total=pl.coalesce(
        c("open_total"), 2 * pl.lit(0.0) + pl.lit(None, pl.Float64)))
    elo = f.select("game_id", "team", "elo_pts", "elo_margin").unique(["game_id", "team"])
    sp = sp.join(elo.select("game_id", "team", elo_total=2 * c("elo_pts") - c("elo_margin")),
                 on=["game_id", "team"], how="left")
    sp = sp.select("game_id", "team", "exp_margin", total=pl.coalesce("total", "elo_total"))
    d = f.join(sp, on=["game_id", "team"], how="left", maintain_order="left").join(
        h, on=["game_id", "team"], how="left", maintain_order="left")
    d = d.with_columns(carries=c("a_carries").cast(pl.Float64),
                       ecar=c("po_carries_if_plays").cast(pl.Float64))
    d = d.with_columns(carries=pl.when(c("y").is_not_null()).then(c("carries").fill_null(0)))
    rb = c("position") == "RB"
    rows = od.on_rows_keys().join(d.filter(rb).select(KEYS), on=KEYS, how="semi")
    kw = dict(base_cols=["exp_margin", "total"], target="carries", mean="ecar", keep=rb, score=rows,
              how="row")
    od.column_test("I1022 carries: own defense rating beside the opening line", d, ["own_def"], **kw)
    od.planted("I1022 carries", d, ["own_def"], **kw)
    # a planted level effect, the claim's own shape: +1 carry per sd of the defense rating
    z = (c("own_def") - c("own_def").mean()) / c("own_def").std()
    g = d.with_columns(carries=c("carries") + z.fill_null(0))
    out = od.column_test("planted +1 carry per sd", g, ["own_def"], verbose=False, **kw)
    print(f"planted +1 carry per sd: gain {od.fmt(out)}, beats {out['beaten']}/{out['copies']}")
    # W32: the margin, beyond the spread
    m = d.filter(c("season").is_in(od.TEST)).select("game_id", "team", "own_def", "exp_margin").unique(
        ["game_id", "team"]).join(res, on=["game_id", "team"]).drop_nulls()
    x = np.column_stack([np.ones(m.height), m["own_def"].to_numpy() / m["own_def"].std(), m["exp_margin"].to_numpy()])
    weeks = m["game_id"].str.slice(0, 7).to_numpy()
    est, lo, hi = boot(x, m["margin"].to_numpy().astype(float), weeks)
    print(f"  W32 margin per sd of the rating beyond the expected margin, 2022-24: {est[1]:+.2f} "
          f"({lo[1]:+.2f} to {hi[1]:+.2f}) points")


# ------------------------------------------------------------------ H279, I1021, I1027
def games_table(p: pl.DataFrame) -> pl.DataFrame:
    """One row per played player-game 2016-2024: his touches, efficiency, and how the team did on
    the plays that weren't his (EPA) and by the final margin."""
    plays = p.filter(c("play_type").is_in(["pass", "run"]) & c("epa").is_not_null() & (c("qb_kneel") == 0))
    team = plays.group_by("game_id", team="posteam").agg(s=c("epa").sum(), n=pl.len())
    mine = pl.concat([
        plays.select("game_id", "epa", gsis_id="receiver_player_id", team="posteam"),
        plays.select("game_id", "epa", gsis_id="rusher_player_id", team="posteam")]).drop_nulls()
    mine = mine.group_by("game_id", "team", "gsis_id").agg(ms=c("epa").sum(), mn=pl.len())
    st = od.table("player_game/stats")
    ro = od.table("player_game/roster").select(*KEYS, "position", "team")
    sched = od.table("team_game/schedule").select("game_id", "team", "kickoff")
    res = od.table("team_game/result").select("game_id", "team", "margin")
    z = lambda n: c(n).fill_null(0)  # noqa: E731
    d = st.join(ro, on=KEYS).join(sched, on=["game_id", "team"]).join(res, on=["game_id", "team"])
    d = d.join(team, on=["game_id", "team"]).join(mine, on=["game_id", "team", "gsis_id"], how="left")
    d = d.with_columns(
        others=(c("s") - z("ms")) / (c("n") - z("mn")),
        tgt=z("targets"), car=z("carries"),
        pts=(c("fantasy_points") + c("fantasy_points_ppr")) / 2,
        rec_pts=0.5 * z("receptions") + 0.1 * z("receiving_yards") + 6 * z("receiving_tds"),
        rush_pts=0.1 * z("rushing_yards") + 6 * z("rushing_tds"))
    d = d.with_columns(
        eff=pl.when(c("position") == "RB").then(
            pl.when(c("car") >= 4).then(c("rush_pts") / c("car")))
        .otherwise(pl.when(c("tgt") >= 2).then(c("rec_pts") / c("tgt"))),
        ypt=pl.when(c("tgt") >= 2).then(z("receiving_yards") / c("tgt")),
        vol=c("tgt").cast(pl.Float64))
    return d.filter(c("position").is_in(["RB", "WR", "TE"])).select(
        *KEYS, "season", "position", "kickoff", "others", "margin", "eff", "ypt", "vol", "car", "tgt",
        "pts").sort("gsis_id", "kickoff")


def standardize(g: pl.DataFrame) -> pl.DataFrame:
    """z-scores on constants fit on 2016-2018, by position."""
    out = []
    for part in g.partition_by("position"):
        past = part.filter(c("season") <= 2018)
        for n in ("others", "margin", "eff", "ypt", "vol"):
            part = part.with_columns(((c(n) - past[n].mean()) / past[n].std()).alias(f"z_{n}"))
        out.append(part)
    return pl.concat(out).sort("gsis_id", "kickoff")


def within_slope(g: pl.DataFrame, y: str, x: str) -> tuple:
    """Pooled slope of y on x inside player-seasons, 90% from resampling weeks."""
    d = g.drop_nulls([x, y]).filter(pl.len().over("gsis_id", "season") >= 6)
    d = d.with_columns(dx=c(x) - c(x).mean().over("gsis_id", "season"),
                       dy=c(y) - c(y).mean().over("gsis_id", "season"))
    w = d.group_by(d["kickoff"].dt.strftime("%G%V")).agg(xy=(c("dx") * c("dy")).sum(),
                                                         xx=(c("dx") ** 2).sum()).sort("kickoff")
    xy, xx = w["xy"].to_numpy(), w["xx"].to_numpy()
    rng = np.random.default_rng(0)
    i = rng.integers(0, len(w), (2000, len(w)))
    lo, hi = np.percentile(xy[i].sum(1) / xx[i].sum(1), [5, 95])
    return xy.sum() / xx.sum(), lo, hi, d.height


def mechanism(g: pl.DataFrame) -> None:
    for pos in (["WR", "TE"], ["RB"]):
        d = g.filter(c("position").is_in(pos))
        print(f"-- {'+'.join(pos)}: per sd of team play, in sd of the player's outcome")
        for x in ("z_others", "z_margin"):
            for y, label in (("z_eff", "points a touch" if pos == ["RB"] else "points a target"),
                             ("z_ypt", "yards a target"), ("z_vol", "targets")):
                s, lo, hi, n = within_slope(d, y, x)
                s24 = within_slope(d.filter(c("season") >= 2022), y, x)[0]
                print(f"   {x:9s} {label:16s} {s:+.3f} ({lo:+.3f} to {hi:+.3f}) n {n}; 2022-24 {s24:+.3f}")


def hedge_history(g: pl.DataFrame, x: str = "z_others", k: float = 16.0) -> pl.DataFrame:
    """Per player-game, from his earlier games only: the slopes of efficiency and volume on team
    play (shrunk as if by `k` games of no relation), the hedge (efficiency slope minus volume
    slope), and the slope of points on the final margin."""
    d = g.sort("gsis_id", "kickoff")
    cols = {}
    for y, name, src in (("z_eff", "b_eff", x), ("z_vol", "b_vol", x), ("pts", "b_pts", "z_margin")):
        ok = c(y).is_not_null() & c(src).is_not_null()
        xv = pl.when(ok).then(c(src)).otherwise(0.0)
        yv = pl.when(ok).then(c(y)).otherwise(0.0)
        past = lambda e: e.cum_sum().over("gsis_id") - e  # noqa: E731
        n, sx, sy = past(ok.cast(pl.Float64)), past(xv), past(yv)
        sxy, sxx = past(xv * yv), past(xv * xv)
        cov = sxy - sx * sy / pl.max_horizontal(n, pl.lit(1.0))
        var = sxx - sx * sx / pl.max_horizontal(n, pl.lit(1.0))
        cols[name] = cov / (var + k)
    return d.with_columns(**cols).with_columns(hedge=c("b_eff") - c("b_vol")).select(
        *KEYS, "hedge", "b_eff", "b_vol", "b_pts")


def repeat(g: pl.DataFrame, pos: list[str]) -> None:
    d = g.filter(c("position").is_in(pos)).drop_nulls(["z_eff", "z_vol", "z_others"])
    d = d.with_columns(half=(pl.int_range(pl.len()).over("gsis_id", "season") % 2))

    def hedge(by: list[str], min_n: int) -> pl.DataFrame:
        return d.group_by(by).agg(
            n=pl.len(),
            h=(pl.cov("z_others", "z_eff") - pl.cov("z_others", "z_vol")) / c("z_others").var(),
            tied=pl.corr("z_vol", "z_eff")).filter(c("n") >= min_n)

    halves = hedge(["gsis_id", "season", "half"], 4)
    w = halves.filter(c("half") == 0).join(halves.filter(c("half") == 1), on=["gsis_id", "season"],
                                           suffix="_b").drop_nulls().drop_nans()
    yrs = hedge(["gsis_id", "season"], 8)
    nxt = yrs.join(yrs.with_columns(season=c("season") - 1), on=["gsis_id", "season"], suffix="_b")
    nxt = nxt.drop_nulls().drop_nans()
    print(f"   {'+'.join(pos)} hedge size: split-half r {np.corrcoef(w['h'], w['h_b'])[0, 1]:+.3f} (n {w.height}); "
          f"season to season r {np.corrcoef(nxt['h'], nxt['h_b'])[0, 1]:+.3f} (n {nxt.height}); "
          f"targets-efficiency tie split-half r {np.corrcoef(w['tied'], w['tied_b'])[0, 1]:+.3f}")


def h279(f: pl.DataFrame, p: pl.DataFrame) -> None:
    g = standardize(games_table(p))
    print("\n== H279 / I1027: does efficiency rise and volume fall as the team plays better?")
    mechanism(g)
    print("-- does a player's hedge repeat?")
    repeat(g, ["WR", "TE"])
    repeat(g, ["RB"])
    hist = hedge_history(g)
    share = g.with_columns(t=c("tgt").cum_sum().over("gsis_id") - c("tgt"),
                           r=c("car").cum_sum().over("gsis_id") - c("car")).select(
        *KEYS, tshare=c("t") / (c("t") + c("r") + 1))
    d = f.join(hist, on=KEYS, how="left", maintain_order="left").join(
        share, on=KEYS, how="left", maintain_order="left")
    lead = f.filter(c("position") == "RB").group_by("game_id", "team").agg(
        lead=c("po_carries_if_plays").max())
    d = d.join(lead, on=["game_id", "team"], how="left", maintain_order="left")
    d = d.with_columns(bigback=(c("lead") >= 13).cast(pl.Float64))
    d = d.with_columns(hedge=c("hedge").fill_null(0), b_eff=c("b_eff").fill_null(0),
                       b_vol=c("b_vol").fill_null(0), b_pts=c("b_pts").fill_null(0),
                       tshare=c("tshare").fill_null(0))
    d = d.with_columns(hedge_big=c("hedge") * c("bigback"), abs_pts=c("b_pts").abs(),
                       hedge_tshare=c("hedge") * c("tshare"))
    on = od.on_rows_keys()
    for label, pos in (("WR+TE", ["WR", "TE"]), ("RB", ["RB"])):
        keep = c("position").is_in(pos)
        rows = on.join(d.filter(keep).select(KEYS), on=KEYS, how="semi")
        name = "H279" if label == "WR+TE" else "I1027"
        kw = dict(levels=(0.1, 0.9), how="player", keep=keep, score=rows)
        od.column_test(f"{name} {label}: past hedge on the width", d, ["hedge"], **kw)
        od.planted(f"{name} {label}", d, ["hedge"], a=-0.15, **kw)
        if name == "H279":
            od.column_test("H279 with a high-volume back beside him", d, ["hedge_big"],
                           base_cols=["hedge", "bigback"], **kw)
            od.planted("H279 big back", d, ["hedge_big"], a=-0.3, base_cols=["hedge", "bigback"], **kw)
        else:
            od.column_test("I1027 by share of work from targets", d, ["hedge_tshare"],
                           base_cols=["hedge", "tshare"], **kw)
    print("\n== I1021: script sensitivity (past points on the final margin) on the width")
    for label, pos in (("WR+TE", ["WR", "TE"]), ("RB", ["RB"]), ("WR+TE+RB", ["RB", "WR", "TE"])):
        keep = c("position").is_in(pos)
        rows = on.join(d.filter(keep).select(KEYS), on=KEYS, how="semi")
        kw = dict(levels=(0.1, 0.9), how="player", keep=keep, score=rows)
        od.column_test(f"I1021 {label}", d, ["b_pts", "abs_pts"], **kw)
    keep = c("position").is_in(["RB", "WR", "TE"])
    od.planted("I1021", d, ["b_pts"], levels=(0.1, 0.9), how="player", keep=keep,
               score=on.join(d.filter(keep).select(KEYS), on=KEYS, how="semi"))


def main() -> None:
    f = od.frame()
    p = pbp()
    h280(p)
    i1022(f)
    h279(f, p)
    od.save_results("script")


if __name__ == "__main__":
    main()
