# ruff: noqa: E501
"""N8 / I416: a receiver measured on Next Gen Stats' separation. Does separation carry across a team
move better than yards a target and catch rate, and does it improve next season's yards a target?
NGS season rows (week 0), regular season, 2016-2024, WR/TE with >= MINT targets in both seasons."""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.config import get_config

c = pl.col
MINT = 40
rng = np.random.default_rng(get_config().seed)
PATH = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/ngs_receiving/ngs_receiving.parquet"

d = (
    pl.scan_parquet(PATH).filter(c("season") <= 2024).collect()
    .filter((c("week") == 0) & (c("season_type") == "REG") & (c("season") <= 2024) & c("player_position").is_in(["WR", "TE"]))
    .select("season", "player_gsis_id", "team_abbr", "targets", "avg_separation", "avg_cushion", "yards", "catch_percentage", "avg_intended_air_yards")
    .with_columns(ypt=c("yards") / c("targets"), cp=c("catch_percentage"))
    .filter(c("targets") >= MINT)
)
print(f"qualified player-seasons {d.height}; by season: {dict(d.group_by('season').len().sort('season').iter_rows())}")
a = d.rename({k: f"{k}_0" for k in d.columns if k not in ("player_gsis_id",)})
b = d.rename({k: f"{k}_1" for k in d.columns if k not in ("player_gsis_id",)}).with_columns(season_0=c("season_1") - 1)
p = a.join(b, on=["player_gsis_id", "season_0"]).with_columns(moved=c("team_abbr_0") != c("team_abbr_1"))
print(f"pairs {p.height}; movers {p['moved'].sum()}; stayers {p.height - p['moved'].sum()}")
# coverage: qualified rows against all WR/TE with >=40 targets in the player stats is not available here; report NGS rows only

METRICS = ["avg_separation", "avg_cushion", "ypt", "cp", "avg_intended_air_yards"]


def corr(x, y):
    return float(np.corrcoef(x, y)[0, 1])


def boot(fn, df, n=1000):
    idx = np.arange(df.height)
    v = [fn(df[rng.choice(idx, len(idx))]) for _ in range(n)]
    return np.percentile(v, [5, 95])


print("\n== carry: r of year t with year t+1, by metric (90% interval, players resampled)")
rows = []
for m in METRICS:
    for lab, sub in (("movers", p.filter(c("moved"))), ("stayers", p.filter(~c("moved")))):
        f = lambda s, m=m: corr(s[f"{m}_0"].to_numpy(), s[f"{m}_1"].to_numpy())
        lo, hi = boot(f, sub)
        r = f(sub)
        rows.append((m, lab, sub.height, r, lo, hi))
        print(f"{m:24s} {lab:8s} n={sub.height:4d} r={r:+.3f} ({lo:+.3f} to {hi:+.3f})")
mv = p.filter(c("moved"))
print("\n== movers' carry minus yards a target's carry (90% interval, same resample)")
for m in METRICS:
    if m == "ypt":
        continue
    f = lambda s, m=m: corr(s[f"{m}_0"].to_numpy(), s[f"{m}_1"].to_numpy()) - corr(s["ypt_0"].to_numpy(), s["ypt_1"].to_numpy())
    lo, hi = boot(f, mv)
    print(f"{m:24s} gap {f(mv):+.3f} ({lo:+.3f} to {hi:+.3f})")

print("\n== prior: next season's yards a target from last season's, leave-one-season-out, squared error")
def fitpred(tr, te, cols):
    X = np.column_stack([np.ones(tr.height)] + [tr[k].to_numpy() for k in cols])
    w = tr["targets_1"].to_numpy()
    beta = np.linalg.lstsq(X * np.sqrt(w)[:, None], tr["ypt_1"].to_numpy() * np.sqrt(w), rcond=None)[0]
    Xt = np.column_stack([np.ones(te.height)] + [te[k].to_numpy() for k in cols])
    return Xt @ beta
seasons = sorted(p["season_0"].unique().to_list())
def run(cols_a, cols_b):
    out, sea = [], {}
    for s in seasons:
        te, tr = p.filter(c("season_0") == s), p.filter(c("season_0") != s)
        ea = (te["ypt_1"].to_numpy() - fitpred(tr, te, cols_a)) ** 2
        eb = (te["ypt_1"].to_numpy() - fitpred(tr, te, cols_b)) ** 2
        out.append((ea, eb, te["targets_1"].to_numpy()))
        sea[s] = 1 - (eb * te["targets_1"].to_numpy()).sum() / (ea * te["targets_1"].to_numpy()).sum()
    return out, sea
base = ["ypt_0"]
for lab, extra in (("+separation", ["avg_separation_0"]), ("+separation+cushion", ["avg_separation_0", "avg_cushion_0"]), ("+catch rate", ["cp_0"])):
    out, sea = run(base, base + extra)
    ea = np.concatenate([o[0] for o in out]); eb = np.concatenate([o[1] for o in out]); w = np.concatenate([o[2] for o in out])
    g = 1 - (eb * w).sum() / (ea * w).sum()
    idx = np.arange(len(ea)); bs = [1 - (eb[i] * w[i]).sum() / (ea[i] * w[i]).sum() for i in (rng.choice(idx, len(idx)) for _ in range(1000))]
    lo, hi = np.percentile(bs, [5, 95])
    print(f"{lab:22s} gain over yards-a-target alone {100*g:+.2f}% (90% {100*lo:+.2f}% to {100*hi:+.2f}%); per season {{{', '.join(f'{k}: {100*v:+.1f}%' for k, v in sea.items())}}}")
    pl.DataFrame({"season": list(sea), "gain": list(sea.values())}).write_csv(f"projects/retro/batches/n8_i416_seasons_{lab.strip('+').replace('+','_').replace(' ','_')}.csv")
