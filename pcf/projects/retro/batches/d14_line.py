"""D14: I921 (backup starts against the spread). `python d14_line.py power` or `run`.
The line: nflverse `spread_line` (near the closing line, known at kickoff)."""

# ruff: noqa: E501, I001

from __future__ import annotations

import sys

import numpy as np
import polars as pl

from d14_common import SEED, Out, c, mean_ci, part, raw_status, team_games


def frame() -> pl.DataFrame:
    """Team-games 2009-2024 where one side's regular starter is out: cover margin of that side."""
    tg = team_games(2009)
    starts: dict[tuple, dict] = {}
    last: dict[str, str] = {}
    regular = []
    for row in tg.select("team", "season", "qb_id").iter_rows(named=True):
        key = (row["team"], row["season"])
        if key not in starts:
            prev = starts.get((row["team"], row["season"] - 1))
            starts[key] = {}
            last[row["team"]] = max(prev, key=prev.get) if prev else None
        cnt = starts[key]
        regular.append(max(cnt, key=cnt.get) if cnt else last[row["team"]])
        if row["qb_id"]:
            cnt[row["qb_id"]] = cnt.get(row["qb_id"], 0) + 1
    tg = tg.with_columns(regular=pl.Series(regular, dtype=pl.String))
    inj = part("player_game", "injury", 2009, ["gsis_id", "game_id", "report_status"]).rename({"gsis_id": "regular"})
    ros = raw_status(2016).rename({"gsis_id": "regular"})
    tg = tg.join(inj, on=["regular", "game_id"], how="left", maintain_order="left").join(ros, on=["regular", "season", "week", "team"], how="left", maintain_order="left")
    out = (c("report_status") == "Out").fill_null(False) | (c("status").is_in(["RES", "INA"])).fill_null(False)
    tg = tg.with_columns(backup=(c("qb_id") != c("regular")).fill_null(False) & out, listed=(c("qb_id") != c("regular")).fill_null(False) & (c("report_status") == "Out").fill_null(False),
                         cover=c("margin") + c("spread")).drop_nulls(["cover", "regular"])
    both = tg.filter(c("backup")).group_by("game_id").len().filter(c("len") > 1)["game_id"]
    return tg.filter(~c("game_id").is_in(both.implode())).sort("season", "week", "team")


def stat(b: pl.DataFrame):
    cov = b["cover"].to_numpy().astype(float)
    wk = (b["season"] * 100 + b["week"]).to_numpy()
    m = mean_ci(cov, wk)
    nz = cov != 0
    rate = mean_ci((cov[nz] > 0).astype(float), wk[nz])
    rng = np.random.default_rng(SEED)
    _, inv = np.unique(wk[nz], return_inverse=True)
    n = inv.max() + 1
    s, k = np.bincount(inv, (cov[nz] > 0).astype(float), n), np.bincount(inv, minlength=n)
    w = rng.multinomial(n, np.full(n, 1 / n), size=4000)
    lo80 = float(np.percentile((w @ s) / (w @ k), 10))
    return m, rate, lo80, int(nz.sum())


def rules(m, rate, lo80, n) -> tuple[bool, bool]:
    real = m[1] > 0 and rate[0] > 0.5
    pays = rate[0] >= 0.545 and n >= 300 and lo80 > 0.524
    return real, pays


def power(f: pl.DataFrame, R: Out) -> None:
    b = f.filter(c("backup"))
    n, sd = b.height, float(f["cover"].std())
    R(f"I921 power: {n} backup-start games 2009-2024; cover margin sd over all games {sd:.1f} points")
    rng = np.random.default_rng(SEED)
    all_cov = f["cover"].to_numpy().astype(float)
    wk = (b["season"] * 100 + b["week"]).to_numpy()
    for label, shift in (("nothing", 0.0), ("+1 point of cover rate (about +0.35 points)", 0.35), ("+4.5 points of cover rate (about +1.6 points)", 1.6), ("+3 points of margin", 3.0)):
        hits = np.zeros(2)
        rates = []
        for _ in range(200):
            cov = rng.choice(all_cov - all_cov.mean(), n) + shift
            d = pl.DataFrame({"cover": cov, "season": wk // 100, "week": wk % 100})
            m, rate, lo80, nn = stat(d)
            hits += rules(m, rate, lo80, nn)
            rates.append(rate[0])
        R(f"  planted {label}: cover rate {np.mean(rates):.1%}; 'real' rule passes {hits[0]/200:.0%}, the dream's betting rule passes {hits[1]/200:.0%}")


def run(f: pl.DataFrame, R: Out) -> None:
    b = f.filter(c("backup"))
    m, rate, lo80, n = stat(b)
    real, pays = rules(m, rate, lo80, n)
    R(f"I921: {b.height} backup-start games 2009-2024 ({n} without a push); regular starter out (injury report Out, or reserve/inactive 2016 on); line nflverse spread_line, near closing, known at kickoff")
    R(f"  cover margin of the backup's team {m[0]:+.2f} points (90% {m[1]:+.2f} to {m[2]:+.2f}); cover rate {rate[0]:.1%} (90% {rate[1]:.1%} to {rate[2]:.1%}; 80% low end {lo80:.1%})")
    R(f"  verdict: real {'held' if real else 'failed'}; pays (54.5% and 80% low end above 52.4%) {'yes' if pays else 'no'}")
    rng = np.random.default_rng(SEED)
    seas = f["season"].to_numpy()
    bs = b["season"].to_numpy()
    cov_all = f["cover"].to_numpy().astype(float)
    copies = []
    for _ in range(19):
        pick = np.concatenate([rng.choice(np.flatnonzero(seas == s), int((bs == s).sum()), replace=False) for s in np.unique(bs)])
        v = cov_all[pick]
        copies.append((v[v != 0] > 0).mean())
    R(f"  19 copies (as many random team-games a season): cover rate {min(copies):.1%} to {max(copies):.1%}; real beats {sum(rate[0] > v for v in copies)}")
    pl_cov = b.with_columns(cover=c("cover") + 1.6)
    R(f"  planted +1.6 points on the real backup games: cover rate {stat(pl_cov)[1][0]:.1%} (+{stat(pl_cov)[1][0]-rate[0]:.1%}); margin +{stat(pl_cov)[0][0]-m[0]:.2f}")
    strict = f.filter(c("listed"))
    sm, sr, slo, sn = stat(strict)
    R(f"  strict (injury report Out only, every season): {strict.height} games, margin {sm[0]:+.2f} ({sm[1]:+.2f} to {sm[2]:+.2f}), cover {sr[0]:.1%}")
    for s in sorted(set(bs)):
        v = b.filter(c("season") == s)["cover"].to_numpy()
        R.season("I921", s, (v[v != 0] > 0).mean(), len(v), "backup cover rate")
    for lo, hi in ((2009, 2015), (2016, 2024)):
        sub = b.filter(c("season").is_between(lo, hi))
        mm, rr, _, nn = stat(sub)
        R(f"  {lo}-{hi}: {sub.height} games, margin {mm[0]:+.2f} ({mm[1]:+.2f} to {mm[2]:+.2f}), cover {rr[0]:.1%}")
    R("  by season, cover %: " + ", ".join(f"{row['season']} {100*row['value']:.0f}" for row in R.seasons))


if __name__ == "__main__":
    mode = sys.argv[1]
    f = frame()
    R = Out(f"d14_line_{mode}")
    (power if mode == "power" else run)(f, R)
    R.save()
