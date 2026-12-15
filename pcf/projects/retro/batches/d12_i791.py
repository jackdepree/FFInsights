# ruff: noqa: E501, I001
"""D12, I791: I752 flipped, a re-hired head coach's old card as a day-one prior (D12_bets.md).

Odds: 50%; +0.15% (80% -0.05% to +0.4%). Pass rule (written before the run): head coaches 2006-2024 in the first
season of a stint with a team (not the team's coach the season before) who had a head-coach season with another
team (200+ pass-or-run calls) within the 4 seasons before; the rows are his first 4 games' pass-or-run calls.
Model A: the league situation model's logit plus the intercept that made his old season's pass rate right (the old
card's average). Model B: the same plus the team's last season's intercept. Both intercepts have the league-season
level (the mean intercept that season) removed. Passes if A's log loss is below B's with a 90% interval above 0
(games resampled). The card's slopes ("the bend") are left out (F723: +0.08%); reported beside: the average of A and
B, 2006-2015 against 2016-2024.
"""

from pcf.core.seal import seal

seal()

import time  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from d12_common import Out, S, SEED, c, call_frames, logloss  # noqa: E402

out = Out("d12_i791")
out(f"I791 start {time.strftime('%H:%M')}")
pr = call_frames()["pass"].with_columns(team_=c("unit").str.split("|").list.get(0), hc_=c("unit").str.split("|").list.get(1))
z_all = S.logit(pr["p"].to_numpy())
# intercepts per unit-season, and per team-season (the team's own calls whoever coached)
def intercepts_by(df: pl.DataFrame, key: str) -> pl.DataFrame:
    k = df.select(k=c(key) + "|" + c("season").cast(pl.String))["k"].to_numpy()
    codes, g = np.unique(k, return_inverse=True)
    z = S.logit(df["p"].to_numpy())
    a = S.intercepts(z, df["y"].to_numpy(), g, len(codes))
    n = np.bincount(g)
    parts = np.char.rpartition(codes.astype(str), "|")
    t = pl.DataFrame({key: parts[:, 0], "season": parts[:, 2].astype(np.int64), "a": a, "n": n})
    return t.with_columns(a=c("a") - c("a").mean().over("season"))  # the league-season level removed


pr = pr.with_columns(z=pl.Series(z_all))
ua = intercepts_by(pr, "unit").filter(c("n") >= 200).with_columns(team_=c("unit").str.split("|").list.get(0), hc_=c("unit").str.split("|").list.get(1))
ta = intercepts_by(pr, "team_").rename({"team_": "team_"}).filter(c("n") >= 200)
# the first season of a stint with a re-hired coach
by_hc = {}
for r in ua.iter_rows(named=True):
    by_hc.setdefault(r["hc_"], []).append((r["season"], r["team_"], r["a"]))
cases = []
for hc, lst in by_hc.items():
    lst.sort()
    for s, team, _ in lst:
        if not 2006 <= s <= 2024:
            continue
        # not the coach of this team the season before, and a head-coach season elsewhere within 4 seasons before
        if any(s2 == s - 1 and t2 == team for s2, t2, _ in lst):
            continue
        old = [(s2, t2, a2) for s2, t2, a2 in lst if s - 4 <= s2 <= s - 1 and t2 != team]
        if not old:
            continue
        s2, t2, a2 = max(old)
        own = ta.filter((c("team_") == team) & (c("season") == s - 1))
        if own.height == 0:
            continue
        cases.append({"hc_": hc, "team_": team, "season": s, "a_old": a2, "a_team": float(own["a"][0]), "old_team": t2, "old_season": s2})
cs = pl.DataFrame(cases)
out(f"re-hired head coaches (first stint season with the team; earlier head-coach season elsewhere within 4 years): {cs.height}")
# first 4 games: the stint season's own games, first four by week
rows = pr.join(cs, on=["hc_", "team_", "season"], how="inner")
rows = rows.with_columns(k=c("week").rank("dense").over("hc_", "team_", "season")).filter(c("k") <= 4)
out(f"first-4-game rows: {rows.height} calls over {rows['game_id'].n_unique()} games, {rows.select('hc_', 'team_', 'season').unique().height} coach-stints")
z = rows["z"].to_numpy()
y = rows["y"].to_numpy()
lA, lB = logloss(y, S.expit(z + rows["a_old"].to_numpy())), logloss(y, S.expit(z + rows["a_team"].to_numpy()))
lC = logloss(y, S.expit(z + 0.5 * (rows["a_old"].to_numpy() + rows["a_team"].to_numpy())))
l0 = logloss(y, S.expit(z))
g = rows["game_id"].to_numpy() + "|" + rows["team_"].to_numpy()
u, inv = np.unique(g, return_inverse=True)


def gain(base: np.ndarray, new: np.ndarray, seed: int = SEED, mask=None) -> tuple[float, float, float]:
    b0 = np.bincount(inv, base)
    n0 = np.bincount(inv, new)
    w = np.random.default_rng(seed).multinomial(len(u), np.full(len(u), 1 / len(u)), size=2000)
    gg = 100 * (1 - (w @ n0) / (w @ b0))
    return float(100 * (1 - n0.sum() / b0.sum())), float(np.quantile(gg, 0.05)), float(np.quantile(gg, 0.95))


def fmt(t) -> str:
    return f"{t[0]:+.3f}% (90% {t[1]:+.3f} to {t[2]:+.3f})"


out(f"log loss a call: league model alone {l0.mean():.4f}; + team's last season {lB.mean():.4f}; + old card {lA.mean():.4f}; average of both {lC.mean():.4f}")
gA = gain(lB, lA)
out(f"A (old card) over B (team's last season): {fmt(gA)}")
out(f"average over B: {fmt(gain(lB, lC))}; A over the league model alone: {fmt(gain(l0, lA))}; B over the league model alone: {fmt(gain(l0, lB))}")
ssn = rows["season"].to_numpy()
rws = []
for lo, hi, lab in ((2006, 2015, "2006-2015"), (2016, 2024, "2016-2024")):
    m = (ssn >= lo) & (ssn <= hi)
    out(f"  {lab}: A over B {100 * (1 - lA[m].sum() / lB[m].sum()):+.3f}% on {m.sum()} calls, {rows.filter(c('season').is_between(lo, hi)).select('hc_', 'team_', 'season').unique().height} stints")
for s in sorted(set(ssn.tolist())):
    m = ssn == s
    rws.append({"test": "A over B", "season": int(s), "gain": float(100 * (1 - lA[m].sum() / lB[m].sum()))})
# the old card's own r with the new stint's first-4 pass rate over expected, beside the team's
oe = rows.group_by("hc_", "team_", "season").agg(oe=(c("y") - c("p")).mean(), a_old=c("a_old").first(), a_team=c("a_team").first())
out(f"stint-level r of the first 4 games' pass rate over expected with the old card's intercept {np.corrcoef(oe['oe'], oe['a_old'])[0, 1]:+.3f}, with the team's {np.corrcoef(oe['oe'], oe['a_team'])[0, 1]:+.3f} ({oe.height} stints)")
# planted-effect check (W37): calls drawn with the old card's intercept true, and with the team's true
rng = np.random.default_rng(SEED + 5)
for name, a in (("old card true", rows["a_old"].to_numpy()), ("team's past true", rows["a_team"].to_numpy())):
    yp = (rng.random(len(z)) < S.expit(z + a)).astype(float)
    pA, pB = logloss(yp, S.expit(z + rows["a_old"].to_numpy())), logloss(yp, S.expit(z + rows["a_team"].to_numpy()))
    out(f"  planted ({name}): A over B {fmt(gain(pB, pA))}")
passed = gA[1] > 0
out(f"\nPASS RULE (A over B with a 90% interval above 0): {'YES' if passed else 'no'}")
pl.DataFrame(rws).write_csv("d12_i791_seasons.csv")
out(f"I791 end {time.strftime('%H:%M')}")
out.save()
