"""The five quick football looks of the build (BRIEF.md): I1125-I1128 and I1130, on real plays.
Regular season, never 2025. Run from pcf/: PYTHONPATH=src python projects/game-simulator/explore/looks.py

Each test has a planted check: a known fake effect added to the real data must come back."""

# ruff: noqa: E501
from __future__ import annotations

import numpy as np
import polars as pl

c = pl.col
ROOT = "data/tables"
BOOT = 500


def read(source: str, seasons: range, columns: list[str]) -> pl.DataFrame:
    assert max(seasons) <= 2024
    return pl.concat(
        [pl.read_parquet(f"{ROOT}/play/{source}/season={s}/*.parquet").select(columns) for s in seasons],
        how="vertical_relaxed",
    )


PBP = ["game_id", "play_id", "season", "season_type", "posteam", "defteam", "home_team", "away_team", "qtr", "down",
       "ydstogo", "yardline_100", "score_differential", "half_seconds_remaining", "no_huddle", "play_type", "drive",
       "order_sequence", "qb_dropback", "sack", "qb_hit", "passer_id", "rusher_id", "air_yards", "complete_pass",
       "yards_after_catch", "penalty_type", "penalty_team", "pass_attempt"]  # fmt: skip


def plays(seasons: range) -> pl.DataFrame:
    p = read("pbp", seasons, PBP).filter(c("season_type") == "REG")
    return p.with_columns(play_id=c("play_id").cast(pl.Int64)).sort("game_id", "order_sequence")


def with_part(p: pl.DataFrame, source: str, seasons: range, columns: list[str]) -> pl.DataFrame:
    x = read(source, seasons, ["game_id", "play_id", *columns]).with_columns(play_id=c("play_id").cast(pl.Int64))
    return p.join(x, on=["game_id", "play_id"], how="left", maintain_order="left")


def situation(p: pl.DataFrame) -> pl.DataFrame:
    return p.with_columns(
        dist=c("ydstogo").cut([3, 7, 10]).cast(pl.String),
        field=c("yardline_100").cut([20, 50]).cast(pl.String),
        score=c("score_differential").cut([-9, -1, 0, 8]).cast(pl.String),
    )


def boot(values: np.ndarray, weights: np.ndarray | None = None, seed: int = 0) -> tuple[float, float, float]:
    """The weighted mean over units (games, team-seasons) and its 95% interval."""
    w = np.ones(values.size) if weights is None else weights
    rng = np.random.default_rng(seed)
    i = rng.integers(0, values.size, (BOOT, values.size))
    b = (values[i] * w[i]).sum(1) / w[i].sum(1)
    return float((values * w).sum() / w.sum()), float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))


def show(label: str, got: tuple[float, float, float]) -> None:
    print(f"  {label:60s}{got[0]:+8.4f}  ({got[1]:+.4f} to {got[2]:+.4f})")


# --- I1125 ---------------------------------------------------------------------------------------


def effective(codes: np.ndarray) -> float:
    """The effective number of choices: exp of the entropy of the shares."""
    _, n = np.unique(codes, return_counts=True)
    s = n / n.sum()
    return float(np.exp(-(s * np.log(s)).sum()))


def variety(x: pl.DataFrame, what: str, flag: str, rng, draws: int = 20) -> tuple[float, float, float]:
    """Choices with `flag` on over choices with it off, less 1, in each team-season and down group,
    both sides cut to the same number of plays (a smaller sample shows fewer choices)."""
    out, weight = [], []
    for _, g in x.filter(c(what).is_not_null(), c(what) != "").group_by(["season", "posteam", "down"], maintain_order=True):
        f = g[flag].to_numpy()
        v = g[what].to_numpy()
        a, b = v[f], v[~f]
        n = min(a.size, b.size)
        if n < 10:
            continue
        ea = np.mean([effective(rng.choice(a, n, replace=False)) for _ in range(draws)])
        eb = np.mean([effective(rng.choice(b, n, replace=False)) for _ in range(draws)])
        out.append(ea / eb - 1)
        weight.append(n)
    return boot(np.array(out), np.array(weight, float))


def i1125() -> None:
    seasons = range(2016, 2025)
    p = with_part(plays(seasons), "participation", seasons, ["offense_formation", "offense_personnel", "defense_coverage_type", "defense_personnel"])
    p = p.filter(c("play_type").is_in(["run", "pass"]), c("down") <= 3)
    p = p.with_columns(nh=c("no_huddle") == 1, two=c("half_seconds_remaining") <= 120)
    rng = np.random.default_rng(0)
    print("I1125: variety with the flag on against off, 2016-2024 (-0.15 = 15% fewer choices)")
    for flag, label in (("nh", "no-huddle"), ("two", "last 2:00 of a half")):
        for what in ("offense_formation", "offense_personnel", "defense_personnel", "defense_coverage_type"):
            show(f"{label}: {what}", variety(p, what, flag, rng))
    # planted: huddled plays cut to their two commonest formations half the time, flagged at random
    q = p.filter(c("offense_formation").is_not_null(), ~c("nh"))
    fake = rng.random(q.height) < 0.15
    top = q["offense_formation"].mode()[0]
    f = q["offense_formation"].to_numpy().copy()
    show("planted: nothing flagged at random", variety(q.with_columns(fake=pl.Series(fake)), "offense_formation", "fake", rng))
    hit = fake & (rng.random(q.height) < 0.3)
    f[hit] = top
    show("planted: 30% of flagged plays forced to one formation", variety(q.with_columns(fake=pl.Series(fake), offense_formation=pl.Series(f)), "offense_formation", "fake", rng))


# --- I1126 ---------------------------------------------------------------------------------------


def after_minus_before(x: pl.DataFrame, what: str, event: str, reach: int = 2) -> tuple[float, float, float]:
    """The mean of `what` (less its QB-season-situation mean) on the `reach` dropbacks after an event,
    less the same on the `reach` before it in the same game: the placebo takes out the matchup."""
    x = x.with_columns(res=c(what) - c(what).mean().over("season", "passer_id", "down", "dist"))
    k = ["game_id", "passer_id"]
    after = pl.any_horizontal([c(event).shift(i).over(k).fill_null(False) for i in range(1, reach + 1)])
    before = pl.any_horizontal([c(event).shift(-i).over(k).fill_null(False) for i in range(1, reach + 1)])
    x = x.with_columns(after=after & ~before, before=before & ~after).filter(c("res").is_not_null(), ~c(event))
    g = x.group_by("game_id", maintain_order=True).agg(
        sa=c("res").filter(c("after")).sum(), na=c("after").sum(), sb=c("res").filter(c("before")).sum(), nb=c("before").sum()
    )
    a = g.select("sa", "na", "sb", "nb").to_numpy().astype(float)
    rng = np.random.default_rng(0)
    stat = lambda m: m[:, 0].sum() / m[:, 1].sum() - m[:, 2].sum() / m[:, 3].sum()  # noqa: E731
    b = [stat(a[rng.integers(0, len(a), len(a))]) for _ in range(BOOT)]
    return float(stat(a)), float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))


def i1126() -> None:
    seasons = range(2016, 2025)
    p = situation(with_part(plays(seasons), "participation", seasons, ["time_to_throw"]))
    d = p.filter(c("qb_dropback") == 1, c("passer_id").is_not_null(), c("down").is_not_null())
    d = d.with_columns(
        sacked=(c("sack") == 1), hit=(c("qb_hit") == 1) | (c("sack") == 1),
        ttt=c("time_to_throw"), depth=c("air_yards"),
        short=pl.when(c("air_yards").is_not_null()).then((c("air_yards") <= 2).cast(pl.Float64)),
    )  # fmt: skip
    print("I1126: the 2 dropbacks after less the 2 before, 2016-2024")
    for event in ("sacked", "hit"):
        for what, label in (("ttt", "time to throw, s"), ("depth", "air yards"), ("short", "share thrown 2 yards or less")):
            show(f"after {event}: {label}", after_minus_before(d, what, event))
    k = ["game_id", "passer_id"]
    aft = c("sacked").shift(1).over(k).fill_null(False) | c("sacked").shift(2).over(k).fill_null(False)
    planted = d.with_columns(ttt=c("ttt") - pl.when(aft).then(0.05).otherwise(0.0))
    show("planted: -0.05 s after a sack", after_minus_before(planted, "ttt", "sacked"))


# --- I1127 ---------------------------------------------------------------------------------------


def front_snaps(p: pl.DataFrame, seasons: range) -> pl.DataFrame:
    """For each play, how far the defensive linemen on the field are past their usual snap count."""
    ros = pl.concat([pl.read_parquet(f"{ROOT}/player_game/roster/season={s}/*.parquet") for s in seasons], how="diagonal_relaxed")
    pos = "position" if "position" in ros.columns else "pos"
    pid = "gsis_id" if "gsis_id" in ros.columns else "player_id"
    dl = ros.filter(c(pos).is_in(["DE", "DT", "NT", "DL"])).select(season="season", player=pid).unique()
    on = (
        p.filter(c("play_type").is_in(["run", "pass"]), c("defense_players").is_not_null())
        .select("game_id", "play_id", "season", player=c("defense_players").str.split(";"))
        .explode("player")
        .with_columns(before=pl.int_range(pl.len()).over("game_id", "player"))
        .join(dl, on=["season", "player"], how="semi", maintain_order="left")
    )
    # each lineman against his own usual count at that quarter, so starters and backups don't differ
    q = p.select("game_id", "play_id", "qtr")
    on = on.join(q, on=["game_id", "play_id"], how="left", maintain_order="left")
    on = on.with_columns(extra=c("before") - c("before").mean().over("season", "player", "qtr"))
    return on.group_by("game_id", "play_id", maintain_order=True).agg(front=c("extra").mean(), n=pl.len())


def slope(x: pl.DataFrame, y: str, xs: list[str], cells: list[str]) -> list[tuple[float, float, float]]:
    """Coefficients of `xs` on `y`, both less their means in `cells`, resampling games."""
    z = x.drop_nulls([y, *xs]).with_columns([(c(v) - c(v).mean().over(cells)).alias(f"d_{v}") for v in [y, *xs]])
    games = z["game_id"].rank("dense").to_numpy().astype(int) - 1
    a, b = z.select([f"d_{v}" for v in xs]).to_numpy(), z[f"d_{y}"].to_numpy()
    n, k = games.max() + 1, a.shape[1]
    xx, xy = np.zeros((n, k, k)), np.zeros((n, k))
    np.add.at(xx, games, a[:, :, None] * a[:, None, :])
    np.add.at(xy, games, a * b[:, None])
    rng = np.random.default_rng(0)
    est = np.linalg.solve(xx.sum(0), xy.sum(0))
    bs = []
    for _ in range(BOOT):
        i = rng.integers(0, n, n)
        bs.append(np.linalg.solve(xx[i].sum(0), xy[i].sum(0)))
    lo, hi = np.quantile(bs, [0.025, 0.975], axis=0)
    return [(float(est[j]), float(lo[j]), float(hi[j])) for j in range(k)]


def i1127() -> None:
    seasons = range(2016, 2025)
    p = situation(with_part(plays(seasons), "participation", seasons, ["was_pressure", "defense_players"]))
    run_pass = c("play_type").is_in(["run", "pass"])
    p = p.with_columns(run_so_far=(run_pass.cast(pl.Int32).cum_sum().over("game_id", "posteam") - run_pass.cast(pl.Int32)) / 10)
    p = p.join(front_snaps(p, seasons), on=["game_id", "play_id"], how="left", maintain_order="left")
    d = p.filter(c("qtr") == 4, c("qb_dropback") == 1, c("down").is_not_null(), c("front").is_not_null())
    d = d.with_columns(pressure=c("was_pressure").cast(pl.Float64), front10=c("front") / 10)
    cells = ["season", "posteam", "down", "dist", "score"]
    print(f"I1127: fourth-quarter pressure rate, 2016-2024, {d.drop_nulls('pressure').height} dropbacks")
    a, b = slope(d, "pressure", ["run_so_far", "front10"], cells)
    show("per 10 more plays the offense has run", a)
    show("per 10 snaps more than his usual, linemen on the field", b)
    rng = np.random.default_rng(0)
    planted = d.with_columns(pressure=c("pressure") + 0.01 * c("front10") + pl.Series(rng.normal(0, 1e-9, d.height)))
    show("planted: +0.01 per 10 linemen snaps (the change)", tuple(u - v for u, v in zip(slope(planted, "pressure", ["run_so_far", "front10"], cells)[1], (b[0], b[0], b[0]))))


# --- I1128 ---------------------------------------------------------------------------------------


def i1128() -> None:
    seasons = range(2022, 2025)
    p = situation(with_part(plays(seasons), "ftn", seasons, ["is_play_action"]))
    is_run = (c("play_type") == "run").cast(pl.Int32)
    p = p.with_columns(runs=(is_run.cum_sum().over("game_id", "drive") - is_run).clip(0, 3).cast(pl.Float64))
    d = p.filter(c("is_play_action"), c("pass_attempt") == 1, c("sack") != 1, c("down").is_not_null())
    d = d.with_columns(done=c("complete_pass").cast(pl.Float64), yac=c("yards_after_catch").cast(pl.Float64))
    cells = ["season", "down", "dist", "field"]
    print(f"I1128: play action by runs earlier in the drive (0, 1, 2, 3+), 2022-2024, {d.height} throws")
    for y, label in (("done", "completion, per earlier run"), ("yac", "yards after catch, per earlier run")):
        show(label, slope(d, y, ["runs"], cells)[0])
    base = slope(d, "done", ["runs"], cells)[0][0]
    rng = np.random.default_rng(0)
    planted = d.with_columns(done=pl.when((rng.random() >= 0) & (pl.Series(rng.random(d.height)) < 0.02 * c("runs"))).then(1.0).otherwise(c("done")))
    show("planted: about +0.007 per run (the change)", tuple(u - base for u in slope(planted, "done", ["runs"], cells)[0]))


# --- I1130 ---------------------------------------------------------------------------------------


def i1130() -> None:
    seasons = range(2006, 2025)
    p = plays(seasons).filter(c("down").is_not_null(), c("posteam").is_not_null())
    p = p.with_columns(
        fs=((c("penalty_type") == "False Start") & (c("penalty_team") == c("posteam"))).fill_null(False).cast(pl.Float64),
        road=(c("posteam") == c("away_team")).cast(pl.Float64),
        late=((c("qtr") == 4) & (c("score_differential").abs() <= 8)).cast(pl.Float64),
    )  # fmt: skip
    p = p.with_columns(both=c("road") * c("late"), one=pl.lit("x"))
    print(f"I1130: false starts a snap, 2006-2024, {int(p['fs'].sum())} of {p.height}")
    for road in (0.0, 1.0):
        for late in (0.0, 1.0):
            r = p.filter(c("road") == road, c("late") == late)["fs"].mean()
            print(f"    {'road' if road else 'home'} {'late and close' if late else 'other snaps':15s}{r:.4f}")
    a, b, ab = slope(p, "fs", ["road", "late", "both"], ["season"])
    show("road against home (not late and close)", a)
    show("late and close (home)", b)
    show("road and late together, beyond the two", ab)

    def bunch(x: pl.DataFrame, rng) -> tuple[float, float]:
        """False starts that have another in the same drive, against the same with flags shuffled
        among the team's snaps in the game."""
        g = x.select("game_id", "posteam", "drive", "fs").sort("game_id", "posteam")
        team = g.select(pl.struct("game_id", "posteam").rank("dense")).to_series().to_numpy()
        drive = g.select(pl.struct("game_id", "posteam", "drive").rank("dense")).to_series().to_numpy().astype(int)
        f = g["fs"].to_numpy()

        def share(v: np.ndarray) -> float:
            n = np.bincount(drive, weights=v)
            return float(n[n >= 2].sum() / v.sum())

        null = [share(f[np.lexsort((rng.random(f.size), team))]) for _ in range(200)]
        return share(f), float(np.mean(null)), float(np.quantile(null, 0.975))

    rng = np.random.default_rng(0)
    got = bunch(p, rng)
    print(f"  false starts with another in the drive: real {got[0]:.4f}, shuffled {got[1]:.4f} (97.5th {got[2]:.4f})")
    f = p["fs"].to_numpy().copy()
    nxt = np.flatnonzero(f == 1) + 1
    nxt = nxt[(nxt < f.size) & (rng.random(nxt.size) < 0.05)]
    f[nxt] = 1
    got = bunch(p.with_columns(fs=pl.Series(f)), rng)
    print(f"  planted (5% of false starts repeat on the next snap): real {got[0]:.4f}, shuffled {got[1]:.4f} (97.5th {got[2]:.4f})")


if __name__ == "__main__":
    for test in (i1125, i1126, i1127, i1128, i1130):
        test()
        print()
