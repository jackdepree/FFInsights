"""The QB tests: the passing-TD split (found by the miss map), I1001, I1000 and H272.

"R1" is round 1's line as committed (the pre-registered base). "R1 fixed" splits the team's passing
TDs by expected QB snaps (`round2.fixed_r1`); each test is shown on both.

    uv run python projects/fantasy-projections/explore/10_qb.py
"""

from __future__ import annotations

import importlib
import warnings

import numpy as np
import polars as pl

from common import KEYS, compare, fmt, load, save, season_gains
from engine import on_rows, ranges
from round2 import (COPIES, bar_rows, fixed_r1, fr, input_test, parts, planted, run_walk,
                    starter)

warnings.filterwarnings("ignore")
c = pl.col
miss = importlib.import_module("09_miss_map")
D = fr.D


def arith(f: pl.DataFrame, col: str) -> pl.DataFrame:
    """A line scored as R1 is (no fitting), ranges from earlier misses, yardstick rows."""
    return on_rows(ranges(f.filter(c("week_id") >= 201901).select(*KEYS, mean=c(col)), f), f)


def show(name: str, d: pl.DataFrame, base: pl.DataFrame, bar: pl.DataFrame) -> None:
    print(f"{name}: score {d['loss'].mean():.4f} rows {d.height}; against its base "
          f"{fmt(compare(d, base))} {season_gains(d, base)}; against ECR bar {fmt(compare(d, bar))} "
          f"{season_gains(d, bar)}", flush=True)


# ------------------------------------------------------------------ I1001
def pass_share(f: pl.DataFrame) -> pl.DataFrame:
    """Before each game: the team's passing TDs as a share of its TDs (16-game half-life, shrunk
    by 20 TDs to the league share of earlier seasons)."""
    st = fr.table("team_game/stats", range(2016, 2025)).select(
        "game_id", "team", p="passing_tds", r="rushing_tds")
    sched = fr.table("team_game/schedule").select("game_id", "team", "season", "kickoff")
    st = st.join(sched, on=["game_id", "team"]).sort("team", "kickoff")
    lg = st.group_by("season").agg(c("p").sum(), c("r").sum()).sort("season")
    lg = lg.with_columns(prior=(c("p").cum_sum() / (c("p") + c("r")).cum_sum()).shift(1)).select(
        season=c("season") + 0, prior=c("prior"))
    a, b = fr.decayed(st["p"].to_numpy().astype(float), (st["p"] + st["r"]).to_numpy().astype(float),
                      st["team"].to_numpy(), 16)
    state = st.select("team", at="kickoff").with_columns(a=pl.Series(a), b=pl.Series(b))
    x = f.select(*KEYS, "team", "season", "kickoff")
    x = fr.before(x, state, "team", "team").join(
        lg.with_columns(c("season").cast(x["season"].dtype)), on="season", how="left")
    return x.select(*KEYS, share=(c("a") + 20 * c("prior")) / (c("b") + 20))


def with_share(f: pl.DataFrame, share: pl.DataFrame, name: str) -> pl.DataFrame:
    """The expected starter's passing TDs = implied team TDs x team passing share x his snap share."""
    p = parts(f).join(share, on=KEYS, how="left", maintain_order="left").with_columns(st=starter())
    new = pl.when(c("st") & c("imp_td").is_not_null() & c("share").is_not_null()).then(
        c("imp_td") * c("share") * c("part_share")).otherwise(c("m_pass_td"))
    out = p.select((c("r1") + 4 * (new - c("m_pass_td"))).alias(name))
    return f.with_columns(out[name])


def i1001(f: pl.DataFrame, bar: pl.DataFrame) -> None:
    print("\n== The passing-TD split fix and I1001 (QB rows)")
    share = pass_share(f)
    g = with_share(f, share, "r1_share")
    q = lambda d: d.filter(c("position") == "QB")  # noqa: E731
    base, fix, own = (q(arith(g, n)) for n in ("r1", "r1_fix", "r1_share"))
    show("R1 (as committed)", base, base, q(bar))
    show("R1 fixed (split by snaps, league passing-TD slope)", fix, base, q(bar))
    show("I1001 (team's passing-TD share x implied TDs)", own, base, q(bar))
    show("I1001 against the fixed line (the team share alone)", own, fix, q(bar))
    # does the fix change the QB ranking of the mean?
    j = g.filter(c("position") == "QB").join(q(bar).select(KEYS), on=KEYS)
    for n, col in (("R1", "r1"), ("fixed", "r1_fix"), ("I1001", "r1_share")):
        print(f"   {n}: mean miss {(j['y'] - j[col]).mean():+.2f} pts, mse "
              f"{((j['y'] - j[col]) ** 2).mean():.2f}")
    # the team share against shares shuffled across teams within the week
    nulls = []
    by_team = share.join(g.select(*KEYS, "team", "week_id"), on=KEYS)
    teams = by_team.group_by("game_id", "team", "week_id").agg(c("share").first()).sort(
        "week_id", "game_id", "team")
    for seed in range(1, COPIES + 1):
        rng = np.random.default_rng(seed)
        perm = teams.with_columns(_r=pl.Series(rng.random(teams.height))).sort("week_id", "_r")
        s = teams.sort("week_id").with_columns(share=perm["share"])
        sh = by_team.select(*KEYS, "team").join(s.select("game_id", "team", "share"),
                                                on=["game_id", "team"], how="left")
        h = with_share(f, sh.select(*KEYS, "share"), "r1_null")
        nulls.append(compare(q(arith(h, "r1_null")), fix)["gain"])
    real = compare(own, fix)["gain"]
    print(f"I1001 share against {COPIES} shares shuffled across teams: {real:+.2f}%, largest "
          f"shuffled {max(nulls):+.2f}%, copies beaten {sum(real > n for n in nulls)}/{COPIES}")
    # planted: if passing TDs truly followed the team share by 1.0 pt per sd, would this find it?
    x = g.filter(c("position") == "QB")
    d = c("r1_share") - c("r1_fix")
    sd = x.select(d.std()).item()
    h = g.with_columns(y=pl.when(c("position") == "QB").then(c("y") + d / sd).otherwise(c("y")))
    print(f"planted +1.0 pt per sd of the share's correction: {fmt(compare(q(arith(h, 'r1_share')), q(arith(h, 'r1_fix'))))}")


# ------------------------------------------------------------------ I1000
def rating(f: pl.DataFrame, quantity: str) -> pl.DataFrame:
    """qb-talent's forecast of his next game's EPA per dropback. Rows without one (no dropback in
    the game) take his latest earlier value, so that a missing value can't encode the outcome."""
    h = pl.read_parquet(f"{D}/outputs/qb-talent/talent/cfa68589a8f64f238f565524d81c34f5/history.parquet")
    assert h.filter(c("train_end") > c("as_of")).height == 0
    h = h.filter(c("quantity") == quantity)
    q = f.filter(c("position") == "QB").select(*KEYS, "kickoff")
    now = q.join(h.select(*KEYS, now="mean"), on=KEYS, how="left")
    past = h.select("gsis_id", at="as_of", past="mean")
    now = fr.before(now, past, "gsis_id", "gsis_id")
    return now.select(*KEYS, qbr=c("now").fill_null(c("past")))


def composed(f: pl.DataFrame, base: str) -> pl.DataFrame:
    """Rating moved into the line: yards and passing TDs shift by k x (rating - league) x attempts,
    k fit on earlier seasons' QB misses."""
    p = parts(f).with_columns(x=(c("qbr") - c("qbr").filter(c("position") == "QB").mean()) * c("l_att"))
    out = f.with_columns(_x=p["x"].fill_null(0), _ey=p["a_pass_yds"] - p["m_pass_yds"],
                         _et=p["a_pass_td"] - p["m_pass_td"])
    fits = []
    for season in range(2020, 2025):
        past = out.filter((c("position") == "QB") & (c("season") < season) & c("y").is_not_null()
                          & (c("_x") != 0))
        x = past["_x"].to_numpy()
        fits.append({"season": season, "ky": np.polyfit(x, past["_ey"].fill_null(0).to_numpy().astype(float), 1)[0],
                     "kt": np.polyfit(x, past["_et"].fill_null(0).to_numpy().astype(float), 1)[0]})
    fits = pl.DataFrame(fits).with_columns(c("season").cast(f["season"].dtype))
    print("   composed slopes by test season:", fits.filter(c("season") >= 2022).to_dicts())
    out = out.join(fits, on="season", how="left", maintain_order="left")
    add = (0.04 * c("ky") + 4 * c("kt")) * c("_x")
    return out.with_columns(
        r1_rated=pl.when(c("position") == "QB").then(c(base) + add.fill_null(0)).otherwise(c(base))
    ).drop("_x", "_ey", "_et", "ky", "kt")


def i1000(f: pl.DataFrame, bar: pl.DataFrame) -> None:
    print("\n== I1000: qb-talent's rating on the QB line")
    qbar = bar.filter(c("position") == "QB")
    for label, quantity in (("no backup offset (Saturday-safe)", "next_game_epa_per_dropback_rung2"),
                            ("with backup-start offset (starter known ~1h before)",
                             "next_game_epa_per_dropback")):
        g = f.join(rating(f, quantity), on=KEYS, how="left", maintain_order="left")
        q = g.filter(c("position") == "QB")
        print(f"\n-- {label}: QB rows {q.height}, rating null {q['qbr'].null_count()}")
        for base in ("r1", "r1_fix"):
            out = input_test(f"I1000 lasso, beside {base}", q, [base], ["qbr"], bar=qbar)
            gap0 = compare(out["base"], qbar)["gain"]
            gap1 = compare(out["with"], qbar)["gain"]
            r1 = arith(q, base)
            print(f"   gap to bar: lasso without {gap0:+.2f}%, with {gap1:+.2f}%; the line "
                  f"unfitted {compare(r1, qbar)['gain']:+.2f}%")
            h = composed(g, base)
            show(f"   composed into {base}", arith(h, "r1_rated").filter(c("position") == "QB"),
                 arith(g, base).filter(c("position") == "QB"), qbar)
    g = f.join(rating(f, "next_game_epa_per_dropback_rung2"), on=KEYS, how="left",
               maintain_order="left").filter(c("position") == "QB")
    planted("rating", g, ["r1"], ["qbr"], 1.0)
    planted("rating, small", g, ["r1"], ["qbr"], 0.5)


# ------------------------------------------------------------------ H272
CHARTED = ["first_epa", "later_epa", "first_share", "catch", "intw", "contested", "sep"]


def qb_games() -> pl.DataFrame:
    """Per QB game, from FTN charting (known 14 days later) and Next Gen Stats receiving."""
    pbp = pl.concat([pl.read_parquet(p, columns=[
        "game_id", "play_id", "passer_player_id", "pass_attempt", "sack", "epa", "air_yards",
        "posteam"]) for s in (2022, 2023, 2024)
        for p in __import__("glob").glob(f"{D}/tables/play/pbp/season={s}/*.parquet")])
    ftn = fr.table("play/ftn", [2022, 2023, 2024]).select(
        "game_id", "play_id", "read_thrown", "is_catchable_ball", "is_interception_worthy",
        "is_contested_ball", "is_throw_away", "known_at")
    j = pbp.filter((c("pass_attempt") == 1) & (c("sack") == 0) & c("passer_player_id").is_not_null()
                   ).join(ftn.with_columns(c("play_id").cast(pbp["play_id"].dtype)),
                          on=["game_id", "play_id"])
    read = c("read_thrown").str.strip_chars()
    first, later = read == "1", read.is_in(["2", "CHK"])
    g = j.group_by("game_id", gsis_id="passer_player_id", team="posteam").agg(
        att=pl.len(), n1=first.sum(), e1=c("epa").filter(first).sum(), nl=later.sum(),
        el=c("epa").filter(later).sum(), catch=c("is_catchable_ball").sum(),
        intw=c("is_interception_worthy").sum(), contested=c("is_contested_ball").sum(),
        adot=c("air_yards").mean(), known_at=c("known_at").max())
    ngs = fr.table("player_game/ngs", [2022, 2023, 2024]).filter(
        c("ngs_rec_avg_separation").is_not_null()).select(
        *KEYS, s="ngs_rec_avg_separation", t="ngs_rec_targets", known_at="known_at")
    ros = fr.table("player_game/roster").select(*KEYS, "team")
    ngs = ngs.join(ros, on=KEYS).group_by("game_id", "team").agg(
        sep=(c("s") * c("t")).sum() / c("t").sum())
    return g.join(ngs, on=["game_id", "team"], how="left").sort("gsis_id", "known_at")


COUNTS = {  # column: (numerator, denominator, shrinkage in denominator units)
    "first_epa": ("e1", "n1", 150), "later_epa": ("el", "nl", 150), "first_share": ("n1", "att", 200),
    "catch": ("catch", "att", 200), "intw": ("intw", "att", 200),
    "contested": ("contested", "att", 200), "adot_x": ("adot_sum", "att", 200),
}


def charted(f: pl.DataFrame) -> pl.DataFrame:
    """Each QB row's charted columns before the game: his decayed (8-game half-life) rate over
    charted games known by kickoff, shrunk to the league's, minus the league's."""
    g = qb_games().with_columns(adot_sum=c("adot").fill_null(0) * c("att"))
    q = f.filter(c("position") == "QB").select(*KEYS, "team", "kickoff")
    ids = g["gsis_id"].to_numpy()
    state = g.select("gsis_id", at="known_at")
    league = g.sort("known_at").select(at="known_at", *[
        (c(n).fill_null(0).cum_sum() / c(d).cum_sum()).alias(f"lg_{k}")
        for k, (n, d, _) in COUNTS.items()])
    for k, (n, d, _) in COUNTS.items():
        a, b = fr.decayed(g[n].fill_null(0).to_numpy().astype(float),
                          g[d].fill_null(0).to_numpy().astype(float), ids, 8)
        state = state.with_columns(pl.Series(f"a_{k}", a), pl.Series(f"b_{k}", b))
    x = fr.before(q, state, "gsis_id", "gsis_id")
    one = pl.lit(1)
    x = fr.before(x.with_columns(one=one), league.with_columns(one=one), "one", "one")
    cols = [((c(f"a_{k}").fill_null(0) + s * c(f"lg_{k}")) / (c(f"b_{k}").fill_null(0) + s)
             - c(f"lg_{k}")).alias(k) for k, (_, _, s) in COUNTS.items()]
    x = x.with_columns(cols)
    # his receivers: the team's recent separation (its last games, shrunk 5 games to the league)
    t = g.group_by("game_id", "team").agg(c("sep").first(), at=c("known_at").max()).filter(
        c("sep").is_not_null()).sort("team", "at")
    a, b = fr.decayed(t["sep"].to_numpy(), np.ones(t.height), t["team"].to_numpy(), 8)
    lg = t.sort("at").select("at", lg_sep=c("sep").cum_sum() / pl.int_range(1, pl.len() + 1))
    x = fr.before(x, t.select("team", "at").with_columns(a_s=pl.Series(a), b_s=pl.Series(b)),
                  "team", "team")
    x = fr.before(x, lg.with_columns(one=one), "one", "one")
    x = x.with_columns(sep=(c("a_s").fill_null(0) + 5 * c("lg_sep")) / (c("b_s").fill_null(0) + 5)
                       - c("lg_sep"))
    return x.select(*KEYS, *[c(k).fill_null(0) for k in [*CHARTED, "adot_x"]])


def h272(f: pl.DataFrame, bar: pl.DataFrame) -> None:
    print("\n== H272: charted QB columns beside R1 with I1000")
    qbar = bar.filter(c("position") == "QB")
    g = f.join(rating(f, "next_game_epa_per_dropback_rung2"), on=KEYS, how="left",
               maintain_order="left").filter(c("position") == "QB")
    ch = charted(f)
    g = g.join(ch, on=KEYS, how="left", maintain_order="left")
    print("QB rows", g.height, "with charted history by season",
          g.group_by("season").agg(n=(c("first_share") != 0).mean().round(2)).sort("season").to_dicts())
    for base in ("r1", "r1_fix"):
        print(f"\n-- beside {base} and the rating")
        input_test("H272 all charted columns", g, [base, "qbr"], CHARTED, bar=qbar)
        input_test("  reads only", g, [base, "qbr"], ["first_epa", "later_epa", "first_share"])
        input_test("  accuracy only", g, [base, "qbr"], ["catch", "intw", "contested"])
        input_test("  his receivers' separation only", g, [base, "qbr"], ["sep"])
        input_test("  all, beside the line without the rating", g, [base], CHARTED)
    planted("charted (first read EPA)", g, ["r1", "qbr"], CHARTED, 1.0)
    planted("charted (separation)", g, ["r1", "qbr"], ["sep"], 1.0)


# ------------------------------------------------------------------ whose trait
def traits() -> None:
    """Per season (2022-2024, 150+ attempts): split-half, season to season for a QB who stays or
    moves, a team's value across a change of QB, and the pull of depth (easy throws)."""
    g = qb_games().join(fr.table("team_game/schedule").select("game_id", "season", "week").unique(
        "game_id"), on="game_id").with_columns(adot_sum=c("adot").fill_null(0) * c("att"),
                                                half=c("week") % 2)

    def rates(keys):
        x = g.group_by(keys).agg(
            *[c(n).sum() for n in ("att", "n1", "e1", "nl", "el", "catch", "intw", "contested",
                                   "adot_sum")], sep=c("sep").mean(), team=c("team").mode().first())
        return x.filter(c("att") >= (150 if "half" not in keys else 75)).with_columns(
            first_epa=c("e1") / c("n1"), later_epa=c("el") / c("nl"), first_share=c("n1") / c("att"),
            catch=c("catch") / c("att"), intw=c("intw") / c("att"),
            contested=c("contested") / c("att"), adot=c("adot_sum") / c("att"))

    r = lambda a, b: float(np.corrcoef(a, b)[0, 1]) if len(a) > 4 else float("nan")  # noqa: E731
    s = rates(["gsis_id", "season"])
    h = rates(["gsis_id", "season", "half"])
    sh = h.filter(c("half") == 0).join(h.filter(c("half") == 1), on=["gsis_id", "season"],
                                       suffix="_o")
    yy = s.join(s.with_columns(season=c("season") - 1), on=["gsis_id", "season"], suffix="_n")
    stay, move = yy.filter(c("team") == c("team_n")), yy.filter(c("team") != c("team_n"))
    ts = s.sort("att").group_by("team", "season").last()
    tt = ts.join(ts.with_columns(season=c("season") - 1), on=["team", "season"], suffix="_n")
    new_qb = tt.filter(c("gsis_id") != c("gsis_id_n"))
    print(f"\n== whose trait? QB-seasons {s.height}; odd/even pairs {sh.height}; stayers "
          f"{stay.height}, movers {move.height}; team-seasons with a new main QB {new_qb.height}")
    print(f"{'column':12s} split-half  QB stays  QB moves  team, new QB  with aDOT  with sep")
    for k in CHARTED:
        print(f"{k:12s} {r(sh[k], sh[k + '_o']):10.2f} {r(stay[k], stay[k + '_n']):9.2f} "
              f"{r(move[k], move[k + '_n']):9.2f} {r(new_qb[k], new_qb[k + '_n']):13.2f} "
              f"{r(s[k], s['adot']):10.2f} {r(s[k], s['sep']):9.2f}")


def main():
    f = fixed_r1(load("model_frame"))
    bar = bar_rows()
    save(f.select(*KEYS, "r1_fix"), "r1_fix")
    i1001(f, bar)
    i1000(f, bar)
    h272(f, bar)
    traits()


if __name__ == "__main__":
    main()
