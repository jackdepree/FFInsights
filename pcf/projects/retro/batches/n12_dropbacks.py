# ruff: noqa: E501
"""Night batch N12, environment v2: I228, why dropbacks' weather tax goes to 0 before 2016 (the
CEO, 2026-11-28, sending W14's flag back for a fix; the rung stays shipped until this runs).

Environment's dropbacks walk (`run.mix`): the linear tax (the baseline plus the 11 conditions)
against the baseline, +0.39% on 2016-2024 and -0.01% on 2008-2015. The row's three candidates, each
looked at on both windows (fixed before the run, 2026-11-29):
1. **Fewer bad-weather games earlier:** the tax's gain by season and by weather bucket (bad weather,
   the rest), and each window's share of bad-weather team-games. If the earlier tax pays on bad
   weather as the test seasons' does, the pooled tie is dilution, not a broken tax.
2. **The league's drift in dropbacks** (I213's level term): the tax with a season term,
   (season - 2012) / 10, in both the baseline and the linear rung.
3. **Dropbacks counted differently in older play-by-play:** the outcome recounted as pass
   attempts plus sacks (no scrambles), and as attempts plus sacks plus scrambles (the team's scramble
   rate times its dropbacks), each with its own previous-8 means (environment's `prior_means`), and
   the uncounted part (dropbacks less attempts and sacks) by season.
Weeks resampled (1,000 draws, environment's `gain`).

Discovery only. Gains per season (W13) to `n12_dropbacks_seasons.csv`. The 2025 vault is never read.

Odds (the row's, written 2026-11-28 before any test; not changed here): 40% a cause shows and its
fix makes the earlier seasons clearly positive; the earlier-seasons gain after the fix about +0.2%
(80% -0.2% to +0.6%), the test seasons' unchanged within +-0.1%.

Pass rule (written before the run): a look is **a fix** if the tax's gain on 2008-2015 is clearly
positive with it (90% interval above 0) and its 2016-2024 gain is within 0.1 points of the shipped
+0.39%. The bet holds if a fix is found. Look 1 can't be a fix (it changes no forecast); it
**explains** the tie if the tax's gain on bad-weather games is clearly positive on 2008-2015 too.

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n12_dropbacks.py > projects/retro/batches/n12_dropbacks.txt
"""

from __future__ import annotations

from pathlib import Path

import polars as pl
from n12_common import EARLIER, SEED, TEST, base_cols, load, mix_rows

from pcf.experts.environment import data as D
from pcf.experts.environment import ladder as L

c = pl.col
OUT = Path(__file__).with_name("n12_dropbacks_seasons.csv")
WINDOWS = (("2016-2024", TEST), ("2008-2015", EARLIER))


def tax_gain(x: pl.DataFrame, o: str, Ts: list[int], extra: list[str] = ()) -> tuple[pl.DataFrame, pl.DataFrame]:
    b = [*base_cols(o), *extra]
    return L.walk(x, o, [*b, *D.TEAM_X], Ts), L.walk(x, o, b, Ts)


def main() -> None:
    _, t = load()
    t = t.with_columns(
        yr=(c("season") - 2012) / 10,
        pass_sacks=(c("attempts") + c("sacks_suffered")).cast(pl.Float64),
        pass_sacks_scr=(c("attempts") + c("sacks_suffered") + c("scramble_rate") * c("dropbacks")).cast(pl.Float64),
        uncounted=(c("dropbacks") - c("attempts") - c("sacks_suffered")).cast(pl.Float64),
    )
    t = D.prior_means(t, ["pass_sacks", "pass_sacks_scr"])
    per = []
    print("I228: dropbacks' weather tax on both windows: by season and weather, with the league's level, and counted another way (weeks resampled)\n")
    x = mix_rows(t, "dropbacks")
    bad_all = x.filter(D.bad_weather())
    print("## 1. Fewer bad-weather games earlier?")
    for lab, Ts in WINDOWS:
        lin, base = tax_gain(x, "dropbacks", Ts)
        xs = x.filter(c("season").is_in(Ts))
        bad = bad_all.filter(c("season").is_in(Ts))["game_id"].unique()
        rest = xs.filter(~c("game_id").is_in(bad.implode()))["game_id"].unique()
        g_all, g_bad, g_rest = L.gain(lin, base, seed=SEED), L.gain(lin, base, bad, SEED), L.gain(lin, base, rest, SEED)
        share = xs.filter(c("game_id").is_in(bad.implode())).height / xs.height
        print(f"- {lab}: all {g_all.fmt()}; bad weather ({100 * share:.0f}% of team-games) {g_bad.fmt()}; the rest {g_rest.fmt()}")
        for s, v in L.by_season(lin, base).items():
            bs = L.by_season(lin, base, bad).get(s, float("nan"))
            per.append({"look": "shipped", "window": lab, "season": s, "gain": v, "gain_bad": bs})
    print("  by season (all / bad weather): " + ", ".join(f"{r['season']} {100 * r['gain']:+.2f}/{100 * r['gain_bad']:+.1f}" for r in sorted(per, key=lambda r: r["season"])))
    wind = x.filter(~c("dome")).group_by(c("season").is_in(TEST).alias("test")).agg(c("wind").mean(), (c("wind") >= 15).mean().alias("w15"), (c("precip") >= 0.02).mean().alias("wet"), (c("cold") >= 10).mean().alias("cold40"))
    print("  outdoor conditions by window (test true = 2016-2024): " + "; ".join(f"test {r['test']}: wind {r['wind']:.1f} mph, 15+ mph {100 * r['w15']:.1f}%, wet {100 * r['wet']:.1f}%, 40F or colder {100 * r['cold40']:.1f}%" for r in wind.sort("test").iter_rows(named=True)))
    print("\n## 2. The league's level (a season term in both rungs)")
    fixes = {}
    for lab, Ts in WINDOWS:
        lin, base = tax_gain(x, "dropbacks", Ts, ["yr"])
        g = L.gain(lin, base, seed=SEED)
        fixes[("level", lab)] = g
        print(f"- {lab}: the tax with the level term {g.fmt()}")
        for s, v in L.by_season(lin, base).items():
            per.append({"look": "level", "window": lab, "season": s, "gain": v, "gain_bad": None})
    print("\n## 3. Counted another way")
    un = t.filter(c("season") >= 2006).group_by("season").agg(c("uncounted").mean(), (c("uncounted") / c("dropbacks")).mean().alias("share"), c("scramble_rate").mean()).sort("season")
    print("  dropbacks less attempts and sacks, a team-game (and as a share; the scramble rate): " + ", ".join(f"{s} {u:.2f} ({100 * sh:.1f}%; {100 * sr:.1f}%)" for s, u, sh, sr in un.iter_rows()))
    for o, lab0 in (("pass_sacks", "attempts plus sacks"), ("pass_sacks_scr", "attempts plus sacks plus scrambles")):
        xo = mix_rows(t, o)
        for lab, Ts in WINDOWS:
            lin, base = tax_gain(xo, o, Ts)
            g = L.gain(lin, base, seed=SEED)
            fixes[(o, lab)] = g
            print(f"- {lab0}, {lab}: the tax {g.fmt()}")
            for s, v in L.by_season(lin, base).items():
                per.append({"look": o, "window": lab, "season": s, "gain": v, "gain_bad": None})
    pl.DataFrame(per).write_csv(OUT)
    ship = 0.0039
    found = [k for k in ("level", "pass_sacks", "pass_sacks_scr") if fixes[(k, "2008-2015")].clear() and abs(fixes[(k, "2016-2024")].share - ship) < 0.001]
    print(f"\n== a fix (2008-2015 clear, 2016-2024 within 0.1 points of +0.39%): {found or 'none'}")


if __name__ == "__main__":
    main()
