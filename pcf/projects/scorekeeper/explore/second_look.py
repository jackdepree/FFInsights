"""scorekeeper, second look (2026-12-08): the crew or the home team's scheme; the stadium effect alone;
and team schemes read from road games (the CEO's method) against plain and cleaned versions.

Pass rules and odds: projects/scorekeeper/BRIEF.md, "The second look's pass rules and odds" (commit 651017c).
Run from pcf/:  python projects/scorekeeper/explore/second_look.py
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.config import get_config  # noqa: E402

c = pl.col
HERE = Path(__file__).parent
RAW = get_config().zone("raw") / "nflverse"
LAST = 2024
DRAWS = 1000
RNG = np.random.default_rng(0)
LINES: list[str] = []


def out(s=""):
    print(s, flush=True)
    LINES.append(s)


PBP = ["game_id", "season", "season_type", "play_type", "home_team", "posteam", "defteam", "stadium_id", "location",
       "pass_location", "pass_length", "air_yards", "yards_after_catch", "receiver_player_id", "complete_pass", "incomplete_pass", "pass_attempt",
       "sack", "qb_dropback", "qb_scramble", "run_location", "run_gap", "qb_hit", "solo_tackle", "assist_tackle", "tackled_for_loss",
       "pass_defense_1_player_id", "yards_gained", "epa", "two_point_attempt"]  # fmt: skip
fs = [str(f) for y in range(2006, LAST + 1) for f in sorted((RAW / "pbp" / f"season={y}").glob("*.parquet"))]
p = pl.concat([pl.scan_parquet(f).select(PBP) for f in fs], how="diagonal_relaxed")
p = p.filter((c("season_type") == "REG") & c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0) & (c("location") != "Neutral")).collect()
p = p.with_columns(c("season").cast(pl.Int32))

att = (c("pass_attempt") == 1) & (c("sack").fill_null(0) == 0)
inc = att & (c("complete_pass") == 0)
cmpl = c("complete_pass") == 1
db = c("qb_dropback") == 1
run = (c("play_type") == "run") & (c("qb_scramble").fill_null(0) == 0)
tackled = (c("solo_tackle") == 1) | (c("assist_tackle") == 1)
b = pl.Float64
# name -> (value, mask, first season, linked in the first look, the side whose scheme it describes)
COLS = {
    "run_middle": ((c("run_location") == "middle").cast(b), run & c("run_location").is_not_null(), 2006, True, "posteam"),
    "run_end": ((c("run_gap") == "end").cast(b), run & c("run_location").is_in(["left", "right"]) & c("run_gap").is_not_null(), 2006, True, "posteam"),
    "assisted": ((c("assist_tackle") == 1).cast(b), tackled, 2006, True, "defteam"),
    "pass_middle": ((c("pass_location") == "middle").cast(b), att & c("pass_location").is_not_null(), 2006, True, "posteam"),
    "qb_hit": (c("qb_hit").fill_null(0).cast(b), db, 2006, True, "defteam"),
    "pd_inc": (c("pass_defense_1_player_id").is_not_null().cast(b), inc, 2006, True, "defteam"),
    "rec_named_inc": (c("receiver_player_id").is_not_null().cast(b), inc, 2009, True, "posteam"),
    "air_yards": (c("air_yards").cast(b), att & c("air_yards").is_not_null(), 2006, False, "posteam"),
    "pass_deep": ((c("pass_length") == "deep").cast(b), att & c("pass_length").is_not_null(), 2006, False, "posteam"),
    "yac": (c("yards_after_catch").cast(b), cmpl & c("yards_after_catch").is_not_null(), 2006, False, "posteam"),
    "tfl_run": (c("tackled_for_loss").fill_null(0).cast(b), run, 2006, False, "defteam"),
    "o_sack": (c("sack").fill_null(0).cast(b), db, 2006, None, "defteam"),
    "o_epa_pass": (c("epa").cast(b), db & c("epa").is_not_null(), 2006, None, "posteam"),
    "o_ypc": (c("yards_gained").cast(b), run, 2006, None, "posteam"),
}  # fmt: skip
STRONG = ["run_middle", "run_end", "assisted", "pass_middle"]
KEYS = ["game_id", "season", "posteam", "defteam", "stadium_id", "home_team"]


def cells(name):
    v, m, first, *_ = COLS[name]
    d = p.filter(m & (c("season") >= first)).select(*KEYS, v=v).drop_nulls("v")
    return d.group_by(KEYS).agg(s=c("v").sum(), n=pl.len())


def boot_r(unit, x, y):
    ok = np.isfinite(x) & np.isfinite(y)
    unit, x, y = unit[ok], x[ok], y[ok]
    est = np.corrcoef(x, y)[0, 1]
    u, inv = np.unique(unit, return_inverse=True)
    bs = []
    for _ in range(DRAWS):
        w = np.bincount(RNG.integers(0, len(u), len(u)), minlength=len(u))[inv]
        i = np.repeat(np.arange(len(x)), w)
        bs.append(np.corrcoef(x[i], y[i])[0, 1])
    lo, hi = np.nanquantile(bs, [0.05, 0.95])
    return float(est), float(lo), float(hi), int(len(x))


def boot_diff(unit, xs: dict, y, base="plain"):
    """r of each version with y, and each version's r minus the base's, 90% over teams."""
    ok = np.isfinite(y) & np.all([np.isfinite(v) for v in xs.values()], axis=0)
    unit, y = unit[ok], y[ok]
    xs = {k: v[ok] for k, v in xs.items()}
    est = {k: np.corrcoef(v, y)[0, 1] for k, v in xs.items()}
    u, inv = np.unique(unit, return_inverse=True)
    bs = {k: [] for k in xs}
    for _ in range(DRAWS):
        w = np.bincount(RNG.integers(0, len(u), len(u)), minlength=len(u))[inv]
        i = np.repeat(np.arange(len(y)), w)
        rb = np.corrcoef(xs[base][i], y[i])[0, 1]
        for k, v in xs.items():
            bs[k].append(np.corrcoef(v[i], y[i])[0, 1] - rb)
    return {k: (est[k], est[k] - est[base], *np.quantile(bs[k], [0.05, 0.95])) for k in xs}, int(len(y))


def dm(x):
    return c(x) - c(x).mean().over("season")


out("== 1. the crew or the home team's scheme: a team's home-minus-road rate on offense against the same on defense (team-seasons)")
out("   a crew counts both sides, so the two differences agree; a home team's scheme travels to its road games and cancels in each")
rows = []
CREW = {}
for name, (_, _, _, linked, _side) in COLS.items():
    d = cells(name)
    parts = []
    for role, col in (("off", "posteam"), ("def", "defteam")):
        a = d.with_columns(team=c(col), at_home=(c(col) == c("home_team")))
        a = a.group_by("team", "season", "at_home").agg(s=c("s").sum(), n=c("n").sum()).with_columns(r=c("s") / c("n"))
        a = a.with_columns(c("r") - c("r").mean().over("season", "at_home"))  # each season's league rate, home and road apart, out
        w = a.pivot(on="at_home", index=["team", "season"], values="r").rename({"true": "home", "false": "road"})
        parts.append(w.select("team", "season", (c("home") - c("road")).alias(f"d_{role}")))
    t = parts[0].join(parts[1], on=["team", "season"]).drop_nulls()
    r, lo, hi, n = boot_r(t["team"].to_numpy(), t["d_off"].to_numpy(), t["d_def"].to_numpy())
    crew = bool(r >= 0.3 and lo > 0)
    # 2. the stadium effect alone: the mean of the two differences, for the home team's main stadium; its repeat into next season, same building
    hs = d.filter(c("posteam") == c("home_team")).group_by(team="home_team", season="season").agg(stadium=c("stadium_id").mode().first())
    t = t.with_columns(C=(c("d_off") + c("d_def")) / 2).join(hs, on=["team", "season"], how="left")
    CREW[name] = t.group_by("stadium", "season").agg(C=c("C").mean())
    nx = t.select("team", "stadium", season=c("season") - 1, C_n="C")
    pr = t.join(nx, on=["team", "stadium", "season"])
    sr, slo, shi, sn = boot_r(pr["stadium"].to_numpy(), pr["C"].to_numpy(), pr["C_n"].to_numpy())
    rows.append({"column": name, "linked": linked, "r_off_def": r, "lo": lo, "hi": hi, "crew": crew, "C_repeat": sr, "C_lo": slo, "C_hi": shi, "team_seasons": n})
    tag = "outcome" if linked is None else ("linked" if linked else "unlinked")
    out(f"{name:14} {tag:8} | offense diff vs defense diff r {r:+.2f} ({lo:+.2f} to {hi:+.2f}, {n} team-seasons) {'CREW' if crew else '----'} | stadium effect alone repeats {sr:+.2f} ({slo:+.2f} to {shi:+.2f}, {sn} pairs)")
t1 = pl.DataFrame(rows)
t1.write_csv(HERE / "second_look_crew.csv")
s = t1.filter(c("column").is_in(STRONG))
w = t1.filter(c("linked") == True) .filter(~c("column").is_in(STRONG))  # noqa: E712
out(f"\nstrong four, crew's: {s['crew'].sum()} of 4 ({s.filter(c('crew'))['column'].to_list()}); the other linked three: {w['crew'].sum()} of 3 ({w.filter(c('crew'))['column'].to_list()})")
sk = t1.filter(c("column") == "o_sack").row(0, named=True)
out(f"sacks, the stadium effect alone repeats {sk['C_repeat']:+.2f} ({sk['C_lo']:+.2f} to {sk['C_hi']:+.2f}); Claude 75% within +-0.1")

out("\n== 3. a team's scheme read four ways, scored by its r with the same team's next-season ROAD-ONLY rate (season-demeaned)")
out("   plain = all games; road x3 = road games weighted 3 to 1 (the CEO's method); road only; cleaned = all games less the stadium effect fit on earlier seasons")
rows = []
for name, (_, _, _, linked, side) in COLS.items():
    if linked is None:
        continue
    d = cells(name).with_columns(team=c(side), at_home=(c(side) == c("home_team")))
    # the stadium effect each game carries, from earlier seasons only (W27): mean of the stadium's last three seasons' effect, shrunk k/(k+1)
    cr = CREW[name].drop_nulls().sort("stadium", "season")
    eff = []
    for y in range(2007, LAST + 1):
        h = cr.filter((c("season") < y) & (c("season") >= y - 3)).group_by("stadium").agg(e=c("C").mean(), k=pl.len())
        eff.append(h.select(stadium_id="stadium", season=pl.lit(y, pl.Int32), e=c("e") * c("k") / (c("k") + 1)))
    eff = pl.concat(eff)
    d = d.join(eff, on=["stadium_id", "season"], how="left").with_columns(c("e").fill_null(0.0))
    # the crew effect is home-minus-road for the home team; a game at stadium S carries S's effect, centred so the league's away average is ~0
    g = d.group_by("team", "season").agg(
        sh=c("s").filter(c("at_home")).sum(), nh=c("n").filter(c("at_home")).sum(),
        sr=c("s").filter(~c("at_home")).sum(), nr=c("n").filter(~c("at_home")).sum(),
        ce=(c("e") * c("n")).sum() / c("n").sum(),
    ).filter((c("nh") > 0) & (c("nr") > 0))  # fmt: skip
    g = g.with_columns(
        plain=(c("sh") + c("sr")) / (c("nh") + c("nr")),
        road3=(c("sh") + 3 * c("sr")) / (c("nh") + 3 * c("nr")),
        road=c("sr") / c("nr"),
    ).with_columns(cleaned=c("plain") - c("ce"))
    g = g.with_columns(*[dm(k) for k in ("plain", "road3", "road", "cleaned")])
    nx = g.select("team", season=c("season") - 1, target="road")
    pr = g.join(nx, on=["team", "season"]).filter(c("season") >= 2009)  # cleaned needs three earlier seasons for most stadiums
    res, n = boot_diff(pr["team"].to_numpy(), {k: pr[k].to_numpy() for k in ("plain", "road3", "road", "cleaned")}, pr["target"].to_numpy())
    rows.append({"column": name, "linked": linked, "n": n} | {f"{k}_r": v[0] for k, v in res.items()} | {f"{k}_diff": v[1] for k, v in res.items()} | {f"{k}_lo": v[2] for k, v in res.items()} | {f"{k}_hi": v[3] for k, v in res.items()})
    txt = " | ".join(f"{k} {v[0]:+.3f}" + ("" if k == "plain" else f" ({v[1]:+.3f}, {v[2]:+.3f} to {v[3]:+.3f})") for k, v in res.items())
    out(f"{name:14} {'linked' if linked else 'unlinked':8} n {n} | {txt}")
t3 = pl.DataFrame(rows)
t3.write_csv(HERE / "second_look_schemes.csv")
st = t3.filter(c("column").is_in(STRONG))
out(f"\nroad x3 beats plain (interval above 0) on {(st['road3_lo'] > 0).sum()} of the strong 4 (Claude 80% for 3+); road only beats road x3 on {(st['road_r'] > st['road3_r']).sum()} of 4 (point); cleaned >= road x3 on {(st['cleaned_r'] >= st['road3_r']).sum()} of 4")
lk = t3.filter(c("linked") == True)  # noqa: E712
out(f"all seven linked: road x3 beats plain on {(lk['road3_lo'] > 0).sum()}; mean gain in r: road x3 {lk['road3_diff'].mean():+.3f}, road only {lk['road_diff'].mean():+.3f}, cleaned {lk['cleaned_diff'].mean():+.3f}")
ul = t3.filter(c("linked") == False)  # noqa: E712
out(f"unlinked four: plain ties or wins against road x3 on {(ul['road3_lo'] <= 0).sum()} of 4 (Claude 70%); mean gain road x3 {ul['road3_diff'].mean():+.3f}")
(HERE / "second_look.txt").write_text("\n".join(LINES) + "\n", encoding="utf-8")
