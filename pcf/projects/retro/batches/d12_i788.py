# ruff: noqa: E501, I001
"""D12, I788: F721 attacked, pass lean is partly the quarterback's (D12_bets.md).

Odds: 30% it breaks; kept share 70% (80% 40% to 95%). Pass rule (written before the run): pairs are the same
head coach on the same team in consecutive seasons (second season 2006-2024; 200+ pass-or-run calls both
seasons); the main starter is the QB with the most dropbacks. r of pass rate over expected (league-season level
removed) between the seasons, same-QB pairs against new-QB pairs. F721 BREAKS if the new-QB r is below the
same-QB r with a 90% interval on the difference (pairs resampled) that excludes 0 AND the new-QB r keeps under
half of the same-QB r. Second outcome: the same split for readability.
"""

from pcf.core.seal import seal

seal()

import time  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from d12_common import Out, S, SEED, c, call_frames, demeaned, plays_ext, profile_table, r_of  # noqa: E402

out = Out("d12_i788")
out(f"I788 start {time.strftime('%H:%M')}")
pr = call_frames()["pass"]
p = plays_ext()
qb = (
    p.filter((c("qb_dropback") == 1) & c("passer_player_id").is_not_null())
    .group_by("team", "season", "passer_player_id").agg(n=pl.len())
    .sort(["team", "season", "n", "passer_player_id"], descending=[False, False, True, False])
    .unique(["team", "season"], keep="first", maintain_order=True)
    .select("team", "season", main_qb="passer_player_id")
)


def pairs(df: pl.DataFrame, y=None, measure: str = "oe") -> pl.DataFrame:
    t = demeaned(profile_table(df, "unit", y, 200), ["oe", "surprise"])
    t = t.with_columns(team=c("unit").str.split("|").list.get(0)).join(qb, on=["team", "season"], how="left")
    j = t.join(t.with_columns(season=c("season") - 1), on=["unit", "season"], suffix="_n")
    j = j.filter(c("season").is_between(2005, 2023) & c("main_qb").is_not_null() & c("main_qb_n").is_not_null())
    return j.with_columns(same=(c("main_qb") == c("main_qb_n")))


def read(j: pl.DataFrame, m: str, seed: int = SEED, draws: int = 2000) -> dict:
    s, n = j.filter(c("same")), j.filter(~c("same"))
    a1, b1, a2, b2 = (x.to_numpy() for x in (s[m], s[f"{m}_n"], n[m], n[f"{m}_n"]))
    rng = np.random.default_rng(seed)
    d, kept = [], []
    for _ in range(draws):
        i, k = rng.integers(0, len(a1), len(a1)), rng.integers(0, len(a2), len(a2))
        rs, rn = np.corrcoef(a1[i], b1[i])[0, 1], np.corrcoef(a2[k], b2[k])[0, 1]
        d.append(rn - rs)
        kept.append(rn / rs if rs > 0.05 else np.nan)
    rs, rn = r_of(a1, b1), r_of(a2, b2)
    return {"r_same": rs, "r_new": rn, "n_same": len(a1), "n_new": len(a2), "diff": rn - rs, "d_lo": float(np.quantile(d, 0.05)), "d_hi": float(np.quantile(d, 0.95)), "kept": rn / rs, "k_lo": float(np.nanquantile(kept, 0.05)), "k_hi": float(np.nanquantile(kept, 0.95))}


def show(k: dict, label: str) -> str:
    return f"{label}: same-QB r {k['r_same']:+.3f} ({k['n_same']} pairs), new-QB r {k['r_new']:+.3f} ({k['n_new']} pairs); difference {k['diff']:+.3f} (90% {k['d_lo']:+.3f} to {k['d_hi']:+.3f}); kept {100 * k['kept']:.0f}% (90% {100 * k['k_lo']:.0f}% to {100 * k['k_hi']:.0f}%)"


j = pairs(pr)
oe = read(j, "oe")
out(show(oe, "pass rate over expected"))
rd = read(j, "surprise")
out(show(rd, "readability (second outcome)"))
# rows by era
rows = []
for lo, hi in ((2006, 2012), (2013, 2018), (2019, 2024)):
    jj = j.filter((c("season") + 1).is_between(lo, hi))
    k = read(jj, "oe", draws=500)
    out(f"  second season {lo}-{hi}: same {k['r_same']:+.3f} ({k['n_same']}), new {k['r_new']:+.3f} ({k['n_new']}), kept {100 * k['kept']:.0f}%")
    rows.append({"test": "kept share", "season": hi, "gain": k["kept"]})
# a league copy: no coach effect at all; the gap should sit near zero
rng = np.random.default_rng(SEED + 3)
gaps = []
for _ in range(19):
    jc = pairs(pr, S.draw(pr, None, rng))
    k = read(jc, "oe", draws=50)
    gaps.append(k["r_new"] - k["r_same"])
out(f"19 league copies (no coach effect): new-QB minus same-QB r ranges {min(gaps):+.3f} to {max(gaps):+.3f}")
# planted-effect check (W37): lean wholly the coach's, then wholly the QB's
units = pr["unit"].unique().to_list()
qbs = qb["main_qb"].unique().to_list()
rng = np.random.default_rng(SEED + 4)
cs = {u: rng.choice([-0.3, 0.3]) for u in units}
qs = {q: rng.choice([-0.3, 0.3]) for q in qbs}
pq = pr.with_columns(team2=c("unit").str.split("|").list.get(0)).join(qb.rename({"team": "team2"}), on=["team2", "season"], how="left")
z = S.logit(pr["p"].to_numpy())
for name, shift in (("lean wholly the coach's", np.array([cs[u] for u in pr["unit"]])), ("lean wholly the QB's", np.array([qs.get(q, 0.0) for q in pq["main_qb"]]))):
    yp = (rng.random(pr.height) < S.expit(z + shift)).astype(float)
    k = read(pairs(pr, yp), "oe", draws=500)
    out(f"  planted ({name}): same-QB r {k['r_same']:+.3f}, new-QB r {k['r_new']:+.3f}, kept {100 * k['kept']:.0f}%")
breaks = oe["d_hi"] < 0 and oe["kept"] < 0.5
out(f"\nPASS RULE (F721 breaks: difference's 90% interval below 0 AND kept under 50%): {'F721 BREAKS' if breaks else 'F721 HOLDS'}")
pl.DataFrame(rows).write_csv("d12_i788_seasons.csv")
out(f"I788 end {time.strftime('%H:%M')}")
out.save()
