# ruff: noqa: E501, I001
"""D12, I784: readability of the whole game plan (D12_bets.md).

Odds: 50%; r +0.35 (80% +0.10 to +0.55). Pass rule (written before the run): a call type passes if the
season-to-season r of a head coach's surprise (league-season level removed) has a 90% interval above 0
and is above the best of 19 signal-free copies; the idea passes if 2+ of the 4 types (personnel: 11 vs
other; formation: shotgun/pistol vs under center; motion; play action) pass. Run from pcf/ with PYTHONPATH=src.
"""

from pcf.core.seal import seal

seal()

import time  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from d12_common import COPIES, Out, S, SEED, c, call_frames, copy_r, demeaned, f_r, next_pairs, planted, profile_table, r_ci, r_of  # noqa: E402

t0 = time.strftime("%H:%M")
out = Out("d12_i784")
out(f"I784 start {t0}")
frames = call_frames()
TYPES = {"p11": ("personnel (11 vs other)", 200), "shotgun": ("formation (shotgun/pistol)", 200), "motion": ("motion", 200), "pa": ("play action (on passes)", 100)}
passed, seasons = {}, []
for k, (label, min_n) in TYPES.items():
    df = frames[k]
    t = demeaned(profile_table(df, "unit", None, min_n), ["surprise", "oe"])
    a, b, j = next_pairs(t, "surprise")
    obs = r_ci(a, b)
    cps = copy_r(df, "surprise", SEED + list(TYPES).index(k), min_n)
    best = float(np.nanmax(cps))
    # odd-even weeks within the season
    odd = demeaned(profile_table(df.filter(c("week") % 2 == 1), "unit", None, min_n // 2), ["surprise"])
    even = demeaned(profile_table(df.filter(c("week") % 2 == 0), "unit", None, min_n // 2), ["surprise"])
    jj = odd.join(even, on=["unit", "season"], suffix="_e")
    split = r_of(jj["surprise"].to_numpy(), jj["surprise_e"].to_numpy())
    # follows the coach: by head coach across teams
    th = demeaned(profile_table(df.filter(c("hc").is_not_null()), "hc", None, min_n), ["surprise"])
    team = df.group_by("hc", "season", "team").agg(n=pl.len()).sort("n", descending=True).unique(["hc", "season"], keep="first", maintain_order=True).select("hc", "season", "team")
    th = th.join(team, on=["hc", "season"])
    jm = th.join(th.with_columns(season=c("season") - 1), on=["hc", "season"], suffix="_n")
    mv = jm.filter(c("team") != c("team_n"))
    out(f"\n== {label}: {t.height} unit-seasons, {len(a)} season pairs ({sorted(df['season'].unique().to_list())[0]}-{sorted(df['season'].unique().to_list())[-1]})")
    out(f"  surprise repeat: {f_r(obs)}; copies' best {best:+.3f}; odd-even weeks r {split:+.3f}")
    out(f"  pass-or-run-style check on pass lean (oe) repeat for the same calls: r {r_of(*next_pairs(t, 'oe')[:2]):+.3f}")
    if mv.height >= 5:
        out(f"  coach moved teams: {mv.height} pairs, r {r_of(mv['surprise'].to_numpy(), mv['surprise_n'].to_numpy()):+.3f}")
    else:
        out(f"  coach moved teams: only {mv.height} pairs")
    ok = obs[1] > 0 and obs[0] > best
    passed[k] = ok
    out(f"  PASS ({label}): {'YES' if ok else 'no'}")
    for s in sorted(j['season'].unique().to_list()):
        m = j.filter(c("season") == s)
        seasons.append({"test": k, "season": int(s), "gain": r_of(m["surprise"].to_numpy(), m["surprise_n"].to_numpy())})

# planted-effect check (W37) on formation: units made more or less predictable (z scaled 0.6 or 1.4), fixed per unit
out("\nplanted-effect check (W37), formation: each unit's calls drawn from the model sharpened (x1.4) or flattened (x0.6)")
df = frames["shotgun"]
rng = np.random.default_rng(SEED)
units = df["unit"].unique().to_list()
scale = {u: (1.4 if rng.random() < 0.5 else 0.6) for u in units}
z = S.logit(df["p"].to_numpy()) * np.array([scale[u] for u in df["unit"].to_list()])
yp = (rng.random(df.height) < S.expit(z)).astype(float)
for name, y in (("planted", yp), ("nothing planted (calls drawn from the model)", (rng.random(df.height) < df["p"].to_numpy()).astype(float))):
    t = demeaned(profile_table(df, "unit", y, 200), ["surprise"])
    a, b, _ = next_pairs(t, "surprise")
    out(f"  {name}: {f_r(r_ci(a, b))}")
cps = copy_r(df, "surprise", SEED + 7, 200)
out(f"  the copies (as in the test) reach at most {max(cps):+.3f}")
# seed sensitivity of the copies' best (the FTN types have only 25 season pairs, so 19 copies swing)
for k in ("p11", "shotgun", "motion", "pa"):
    mn = TYPES[k][1]
    bests = [float(np.nanmax(copy_r(frames[k], "surprise", SEED + 100 * (i + 1), mn))) for i in range(5)]
    t = demeaned(profile_table(frames[k], "unit", None, mn), ["surprise"])
    a, b, _ = next_pairs(t, "surprise")
    out(f"  seed check, {k}: observed r {r_of(a, b):+.3f}; best of 19 copies over 5 seed sets {min(bests):+.3f} to {max(bests):+.3f}; observed above all five: {r_of(a, b) > max(bests)}")
n = sum(passed.values())
out(f"\nPASS RULE: {n} of 4 call types pass (idea passes at 2+): {'YES' if n >= 2 else 'no'}")
pl.DataFrame(seasons).write_csv("d12_i784_seasons.csv")
out(f"I784 end {time.strftime('%H:%M')}")
out.save()
