# ruff: noqa: E501
"""Night batch N2, stabilization v2: I183, the opponent-adjusted faced rate as a forecast (I155's
pays test).

Next game's faced rate for a defense (pass rate over expected, shotgun, no-huddle: the three
"faced" tendencies), centred by the league's rate in the season's earlier weeks (last season's in
week 1), so nothing after kickoff is read:
- **base:** the opponent offense's usual: its centred rate in this season's earlier games plus
  last season's, pulled by its reliability, worth k_o plays (stabilization's `opponent_usual`,
  rebuilt here walk-forward: k_o fit on seasons before the test season, the league rate known
  before the week), times one slope;
- **new:** the base plus the defense's own adjusted faced rate: its faced rate in this season's
  earlier games less (the league rate plus each opponent's usual at the time), shrunk by its own
  k_d (fit on seasons before), times a second slope.
Both slopes are fit walk-forward (weighted by the game's plays, no intercept, on earlier seasons'
games only). Defenses resampled (2,000 draws). Week-1 games carry no defense part and score the
same under both, so they are left out of the score.

Discovery only. Test seasons 2018-2024 (the row's); the earlier-seasons check (W14) on 2008-2017,
which the walk forecasts and nobody scored. Gains per season (W13) to `n2_faced_seasons.csv`. The
2025 vault is never read.

Odds (the row's, written 2026-11-26 before any test; not changed here): 35% the defense's part
adds clearly for 1+ of 3 (the season r didn't rise, F129); size 1-3% of the error.

Pass rule (written before the run, 2026-11-29): a rate counts if the new forecast beats the base
on 2018-2024 with a 90% interval above 0 (defenses resampled) **and** beats all 19 copies in which
the defense part is moved to another defense of the same season and week and the slopes refit.
I183 graduates if 1+ of 3 counts. The size is scored on the rates that count (1-3%). Earlier
seasons are reported for each; a reversal there (interval below 0) is flagged (W14 as amended).

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n2_faced.py > projects/retro/batches/n2_faced.txt
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.experts.stabilization import data as D
from pcf.experts.stabilization import evaluate as E
from pcf.validation import stabilize as S

c = pl.col
SEED = 183
TEST = list(range(2018, 2025))
EARLY = list(range(2008, 2018))
FACED = ("proe", "shotgun", "no_huddle")
LABEL = {"proe": "pass rate over expected faced", "shotgun": "shotgun rate faced", "no_huddle": "no-huddle rate faced"}
OUT = Path(__file__).with_name("n2_faced_seasons.csv")
COPIES = 19


def league_before(off: pl.DataFrame) -> pl.DataFrame:
    """Per season-week: the league rate over the season's earlier weeks; week 1 (or the first
    week played) takes last season's whole rate."""
    wk = off.group_by("season", "week").agg(num=c("num").sum(), den=c("den").sum()).sort("season", "week")
    wk = wk.with_columns(cn=c("num").cum_sum().over("season") - c("num"), cd=c("den").cum_sum().over("season") - c("den"))
    whole = off.group_by("season").agg(lw=c("num").sum() / c("den").sum()).with_columns(season=c("season") + 1)
    wk = wk.join(whole, on="season", how="left")
    return wk.select("season", "week", lmp=pl.when(c("cd") > 0).then(c("cn") / c("cd")).otherwise(c("lw")))


def k_from(g: pl.DataFrame, col: str, ent: str) -> float:
    """k (plays) from games' centred counts `col`: team-seasons' rates and the game noise."""
    ts = g.group_by(ent, "season").agg(dv=c(col).sum(), den=c("den").sum()).filter(c("den") > 0)
    rows = ts.with_columns(x=c("dv") / c("den"))
    gm = g.join(rows.select(ent, "season", rate="x"), on=[ent, "season"]).with_columns(num=c(col), n_games=pl.len().over(ent, "season"))
    sigma2, tau2 = S.components(rows, gm, key=(ent, "season"))
    return S.k_of(sigma2, tau2)


def usual(off: pl.DataFrame, k: float) -> pl.DataFrame:
    """Per offense-game: its usual centred rate before the game (earlier games this season plus
    last season's pulled rate worth k plays)."""
    ts = off.group_by("team", "season").agg(dv=c("dev").sum(), n=c("den").sum())
    prior = ts.select("team", season=c("season") + 1, prior=c("dv") / (c("n") + k))
    o = off.sort("team", "season", "week").with_columns(
        cdv=c("dev").cum_sum().over("team", "season") - c("dev"), cn=c("den").cum_sum().over("team", "season") - c("den"))
    o = o.join(prior, on=["team", "season"], how="left").with_columns(c("prior").fill_null(0.0))
    return o.select(offense="team", game_id="game_id", usual=(c("cdv") + k * c("prior")) / (c("cn") + k))


def frame(tg: pl.DataFrame, m: str) -> pl.DataFrame:
    off = tg.filter((c("side") == "off") & (c("measure") == m) & (c("den") > 0))
    de = tg.filter((c("side") == "def") & (c("measure") == m) & (c("den") > 0))
    lm = league_before(off)
    off = off.join(lm, on=["season", "week"]).with_columns(dev=c("num") - c("lmp") * c("den"))
    de = de.join(lm, on=["season", "week"]).rename({"opponent": "offense"})
    out = []
    for s in sorted(de["season"].unique().to_list()):
        if s < EARLY[0]:
            continue
        ko = k_from(off.filter(c("season") < s), "dev", "team")
        u = usual(off.filter(c("season") <= s), ko)
        d = de.filter(c("season") <= s).join(u, on=["offense", "game_id"], how="left").with_columns(c("usual").fill_null(0.0))
        d = d.with_columns(adj=c("num") - (c("lmp") + c("usual")) * c("den"))
        kd = k_from(d.filter(c("season") < s), "adj", "team")
        x = d.filter(c("season") == s).sort("team", "week").with_columns(
            ca=c("adj").cum_sum().over("team") - c("adj"), cd=c("den").cum_sum().over("team") - c("den"), gi=pl.int_range(pl.len()).over("team"))
        x = x.with_columns(dpart=c("ca") / (c("cd") + kd), y=c("num") / c("den") - c("lmp"), w=c("den"), k_o=pl.lit(ko), k_d=pl.lit(kd))
        out.append(x)
    return pl.concat(out).rename({"team": "gsis_id"})


def fit(f: pl.DataFrame, dcol: str = "dpart") -> pl.DataFrame:
    f = f.sort("season", "gsis_id", "week")
    y, w, s = f["y"].to_numpy(), f["w"].to_numpy(), f["season"].to_numpy()
    u, d = f["usual"].to_numpy(), f[dcol].to_numpy()
    fb, bb = S.walk_slopes(u.reshape(-1, 1), y, w, s, min_rows=200)
    fn, bn = S.walk_slopes(np.column_stack([u, d]), y, w, s, min_rows=200)
    return f.with_columns(base=pl.Series(fb), new=pl.Series(fn), b_usual=pl.Series(bn[:, 0]), b_def=pl.Series(bn[:, 1])).with_columns(c("base", "new", "b_usual", "b_def").fill_nan(None))


def main() -> None:
    tg = D.team_games()
    per, counted = [], []
    print("I183: next game's faced rate, the opponent's usual against it plus the defense's adjusted faced rate (defenses resampled; week 1 left out)\n")
    for m in FACED:
        f = fit(frame(tg, m))
        sc = f.filter(c("gi") > 0)
        te, ea = sc.filter(c("season").is_in(TEST)), sc.filter(c("season").is_in(EARLY))
        g, ge = E.gain(te, "new", "base", seed=SEED), E.gain(ea, "new", "base", seed=SEED)
        cp = []
        for i in range(COPIES):
            fs = E.shuffled(f, ["dpart"], ("season", "week"), SEED + 100 + i)
            fs = fit(fs).filter((c("gi") > 0) & c("season").is_in(TEST))
            cp.append(E.sse_gain(fs, "new", "base"))
        ok = g.clear and g.gain > max(cp)
        counted += [m] if ok else []
        te0 = te.with_columns(zero=pl.lit(0.0))
        gz = E.gain(te0, "base", "zero", seed=SEED)
        print(f"- {LABEL[m]} ({te.height} defense-games 2018-2024): the defense part {g.fmt()}; best of {COPIES} copies {100 * max(cp):+.2f}%; earlier 2008-2017 ({ea.height}): {ge.fmt()}{'  COUNTS' if ok else ''}{'  EARLIER REVERSES' if ok and ge.hi < 0 else ''}")
        print(f"    the base (the opponent's usual) against the league rate alone: {gz.fmt()}; slopes (2024): usual {float(te.filter(c('season') == 2024)['b_usual'].mean()):.2f}, defense part {float(te.filter(c('season') == 2024)['b_def'].mean()):.2f}; k_o {float(te['k_o'].mean()):.0f} plays, k_d {float(te['k_d'].mean()):.0f} plays")
        for s in TEST + EARLY:
            x = sc.filter(c("season") == s)
            if x.drop_nulls(["new", "base"]).height:
                per.append({"rate": m, "season": s, "window": "test" if s in TEST else "earlier", "gain": E.sse_gain(x, "new", "base"), "games": x.height})
    pl.DataFrame(per).write_csv(OUT)
    print(f"\n== the defense's part counts (clear and beats all {COPIES} copies) for {len(counted)} of 3: {', '.join(counted) or 'none'} (the bar: 1+)")
    p = pl.DataFrame(per)
    for m in FACED:
        x = p.filter((c("rate") == m) & (c("window") == "test")).sort("season")
        print(f"  {m} by test season: " + ", ".join(f"{r['season']} {100 * r['gain']:+.2f}%" for r in x.iter_rows(named=True)))


if __name__ == "__main__":
    main()
