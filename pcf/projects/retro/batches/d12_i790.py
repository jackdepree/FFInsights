# ruff: noqa: E501, I001
"""D12, I790: referee crews and passing yards (pitch F's go test; D12_bets.md).

Odds: 25%; +0.3% (80% -0.2% to +1.0%). Pass rule (written before the run): the crew is the referee. Known-at:
`load_officials` is known at kickoff minus 2 days (known_at.officials); only games before the current (season, week)
feed a referee's rate. Crew rate: defensive pass interference plus defensive holding flags in each earlier game, minus the
league's mean for that game's season (for the season being predicted, the league's mean over its earlier weeks only),
averaged over the referee's earlier games; a game counts with 16+ earlier games. Games 2016-2024; target: the game's total
passing yards; base: least squares on the closing total; new: plus the crew rate; fit 2016-2020, held out 2021-2024.
Passes if squared error falls with a 90% interval above 0 (games resampled) and the gain is above the best of 19 copies
(crew rates shuffled across games within season). Second outcome (W32): the game's total penalty count on the crew's
earlier total-penalty rate (same design). Also reported: the crew rate's own repeat, referee-season to next season.
"""

from pcf.core.seal import seal

seal()

import time  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from d12_common import Out, SEED, c, f_gain, get_config, plant_check, plays_ext, r_ci, score  # noqa: E402

out = Out("d12_i790")
out(f"I790 start {time.strftime('%H:%M')}")
p = plays_ext()
flags = c("penalty_type").is_in(["Defensive Pass Interference", "Defensive Holding"])
g = (
    p.group_by("game_id", "season").agg(week=c("week").first(), tl=c("total_line").first(), pyds=c("passing_yards").sum(), dd=(flags & (c("penalty") == 1)).sum().cast(pl.Float64), pen=(c("penalty") == 1).sum().cast(pl.Float64))
    .filter(c("tl").is_not_null())
)
f = get_config().zone("raw") / "nflverse" / "officials" / "officials.parquet"
o = pl.scan_parquet(str(f)).filter((c("season") <= 2024) & (c("position") == "Referee")).collect()  # 2025-26 rows filtered at the read
g = g.join(o.select("game_id", ref="official_id"), on="game_id", how="inner").sort("season", "week", "game_id")
out(f"games with a referee, odds-line and play data: {g.height} (2001-2024); referees {g['ref'].n_unique()}")

# league mean per game by season, and by season up to a week (strictly before)
S_, W_ = g["season"].to_numpy(), g["week"].to_numpy()
leag = {}
for key in ("dd", "pen"):
    v = g[key].to_numpy()
    full = {int(s): float(v[S_ == s].mean()) for s in np.unique(S_)}
    before = {}
    for s in np.unique(S_):
        for w in range(1, 23):
            m = (S_ == s) & (W_ < w)
            before[(int(s), w)] = float(v[m].mean()) if m.sum() >= 20 else np.nan
    leag[key] = (full, before)


def crew_rate(key: str) -> np.ndarray:
    v = g[key].to_numpy()
    ref = g["ref"].to_numpy()
    n = len(v)
    res, cnt = np.full(n, np.nan), np.zeros(n, dtype=int)
    for i in range(n):
        if S_[i] < 2016:
            continue
        past = np.where((ref == ref[i]) & ((S_ < S_[i]) | ((S_ == S_[i]) & (W_ < W_[i]))))[0]
        cnt[i] = len(past)
        if len(past) < 16:
            continue
        full, before = leag[key]
        lm = np.array([before[(int(S_[i]), int(W_[i]))] if S_[j] == S_[i] else full[int(S_[j])] for j in past])
        ok = np.isfinite(lm)
        if ok.sum() < 16:
            continue
        res[i] = float((v[past][ok] - lm[ok]).mean())
    return res, cnt


g = g.with_columns(crew_dd=pl.Series(crew_rate("dd")[0]).fill_nan(None), crew_pen=pl.Series(crew_rate("pen")[0]).fill_nan(None), seen=pl.Series(crew_rate("dd")[1]))
d = g.filter((c("season") >= 2016) & c("crew_dd").is_not_null()).sort("game_id")
out(f"games 2016-2024 with a crew seen 16+ games before: {d.height} of {g.filter(c('season') >= 2016).height}; crew rate sd {d['crew_dd'].std():.3f} flags a game (mean flags a game {d['dd'].mean():.2f}); passing yards a game {d['pyds'].mean():.0f} (sd {d['pyds'].std():.0f})")
out(f"crew rate beside the game's own flags: r {np.corrcoef(d['crew_dd'], d['dd'])[0, 1]:+.3f}; beside passing yards: r {np.corrcoef(d['crew_dd'], d['pyds'])[0, 1]:+.3f}")
# the rate's own repeat: referee-season mean of game flags, season to next
rs = g.filter(c("season") >= 2010).group_by("ref", "season").agg(m=c("dd").mean(), n=pl.len()).filter(c("n") >= 10)
rs = rs.with_columns(m=c("m") - c("m").mean().over("season"))
jr = rs.join(rs.with_columns(season=c("season") - 1), on=["ref", "season"], suffix="_n")
rr = r_ci(jr["m"].to_numpy(), jr["m_n"].to_numpy())
out(f"a referee's flag rate, season to next season (season mean removed; 10+ games both): {len(jr)} pairs, r {rr[0]:+.3f} (90% {rr[1]:+.3f} to {rr[2]:+.3f})")
for key, lab in (("pen", "total penalties a game"), ("dd", "pass-interference and defensive-holding flags")):
    rs2 = g.filter(c("season") >= 2010).group_by("ref", "season").agg(m=c(key).mean(), n=pl.len()).filter(c("n") >= 10)
    rs2 = rs2.with_columns(m=c("m") - c("m").mean().over("season"))
    jr2 = rs2.join(rs2.with_columns(season=c("season") - 1), on=["ref", "season"], suffix="_n")
    r2_ = r_ci(jr2["m"].to_numpy(), jr2["m_n"].to_numpy())
    out(f"  referee repeat, {lab}: {len(jr2)} pairs, r {r2_[0]:+.3f} (90% {r2_[1]:+.3f} to {r2_[2]:+.3f})")
tests, train = range(2021, 2025), range(2016, 2021)
out("\n== passing yards a game on the closing total, plus the crew's rate (fit 2016-2020, held out 2021-2024)")
r = score(out, "crew rate (the idea)", d, "pyds", ["tl"], ["crew_dd"], tests, "game_id", fit_walk=False, train=train)
sd = float(d["crew_dd"].std())
pb = np.polyfit(d.filter(c("season") <= 2020)["crew_dd"].to_numpy(), d.filter(c("season") <= 2020)["pyds"].to_numpy(), 1)[0]
out(f"  slope: {pb:+.1f} passing yards per extra flag a game; per sd of the crew rate {pb * sd:+.1f} yards (of {d['pyds'].mean():.0f})")
out("\n== second outcome (W32): the game's total penalties on the crew's earlier total-penalty rate")
d2 = g.filter((c("season") >= 2016) & c("crew_pen").is_not_null()).sort("game_id")
r2 = score(out, "crew penalty rate", d2, "pen", ["tl"], ["crew_pen"], tests, "game_id", fit_walk=False, train=train)
out("\n== the obvious input: the crew's rate beside passing yards on the total alone is the base above; planted-effect check:")
plant_check(out, d, "pyds", ["tl"], ["crew_dd"], tests, "game_id", fit_walk=False, train=train)
passed = r["gain"][1] > 0 and r["clear"]
out(f"\nPASS RULE (squared error falls, 90% interval above 0, above the best copy): {'YES' if passed else 'no'}")
out(f"I790 end {time.strftime('%H:%M')}")
out.save()
