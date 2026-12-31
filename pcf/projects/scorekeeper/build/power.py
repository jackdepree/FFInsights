"""The power check, run before any scored run (BETS.md): every rule on simulated seasons, with a
planted crew effect and with nothing planted.

The skeleton is real (which teams played which games where, and how many plays each column had);
the values are dice. A play's chance = league rate + its offense's and defense's season levels
(carried over at 0.5) + the stadium's lean (planted: a crew that stays, replaced with chance
0.08 a season, spread set to the columns' observed lean spread less sampling noise).

    uv run --no-sync python projects/scorekeeper/build/power.py <cells.parquet> [sims]
"""

from __future__ import annotations

import sys

import numpy as np
import polars as pl

from pcf.core.seal import seal
from pcf.experts.scorekeeper import breaks, checks, crew, score
from pcf.experts.scorekeeper.columns import LINKED, STRONG, WEAK

c = pl.col
SEASONS = list(range(2009, 2024))  # predictor seasons (targets 2010-2024)
# league rate, crew-lean spread, team-level spread
SPEC = {
    "run_middle": (0.27, 0.14, 0.035),
    "run_end": (0.27, 0.15, 0.045),
    "assisted": (0.23, 0.083, 0.025),
    "pass_middle": (0.22, 0.055, 0.025),
    "qb_hit": (0.13, 0.018, 0.015),
    "pd_inc": (0.33, 0.033, 0.02),
    "rec_named_inc": (0.94, 0.023, 0.015),
}
PAIRS = [
    ("c3", "plain"), ("c4", "plain"), ("c3", "road3"), ("c4", "road3"), ("c4", "c3"),
    ("c4r3", "road3"),
]  # fmt: skip


def simulate(cells: pl.DataFrame, name: str, planted: bool, rng) -> pl.DataFrame:
    base, crew_sd, team_sd = SPEC[name]
    d = cells.filter(c("column") == name)
    seasons = sorted(d["season"].unique().to_list())

    def ar(keys, sd, redraw=None):
        x = rng.normal(0, sd, len(keys))
        out = {}
        for s in seasons:
            if redraw is None:
                x = 0.5 * x + rng.normal(0, sd * np.sqrt(0.75), len(keys))
            else:
                new = rng.random(len(keys)) < redraw
                x = np.where(new, rng.normal(0, sd, len(keys)), x)
            out.update({(k, s): float(v) for k, v in zip(keys, x, strict=True)})
        return out

    teams = sorted(d["posteam"].unique().to_list())
    stads = sorted(d["stadium_id"].unique().to_list())
    off, dfn = ar(teams, team_sd), ar(teams, team_sd)
    lean = ar(stads, crew_sd if planted else 0.0, redraw=0.08)
    rows = d.select("posteam", "defteam", "stadium_id", "season", "n").iter_rows()
    p, n = [], []
    for o, de, st, s, k in rows:
        p.append(base + off[o, s] + dfn[de, s] + lean[st, s])
        n.append(k)
    got = rng.binomial(np.array(n), np.clip(p, 0.01, 0.99)).astype(float)
    return d.with_columns(s=pl.Series(got), ss=pl.Series(got))


def one(cells: pl.DataFrame, planted: bool, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    sim = pl.concat([simulate(cells, n, planted, rng) for n in LINKED])
    eff = crew.walk(sim, LINKED, SEASONS)
    frames, versions, shuf = [], [], {}
    for name in STRONG:
        f = score.frame(sim, name)
        e3, e4 = score.effect_matrix(f, eff, 3), score.effect_matrix(f, eff, 4)
        a, b = score.cleaned(f, e3), score.cleaned(f, e4)
        frames.append(f)
        versions.append(
            {"plain": f.plain, "road3": f.road3, "c3": a["clean"], "c4": b["clean"],
             "c4r3": b["clean_road3"]}
        )  # fmt: skip
        shuf[name] = score.shuffled(f, e3, score.HELD)["beats"]
    out = {}
    for label, seasons in (("held", score.HELD), ("early", score.EARLY), ("all", score.EARLY + score.HELD)):
        got = score.compare(frames, versions, PAIRS, seasons)
        for a, b in PAIRS:
            key = f"{a}-{b}"
            cols = [got["columns"][n][key] for n in STRONG]
            out[f"{label} {key} mean"] = got["mean"][key]
            out[f"{label} {key} n_above"] = sum(x[1] > 0 for x in cols)
            out[f"{label} {key} n_below"] = sum(x[2] < 0 for x in cols)
    for name in WEAK:  # cleaned only if it beats raw, held out
        f = score.frame(sim, name)
        v = {"plain": f.plain, "c3": score.cleaned(f, score.effect_matrix(f, eff, 3))["clean"]}
        got = score.compare([f], [v], [("c3", "plain")], score.HELD)
        out[f"weak {name}"] = got["columns"][name]["c3-plain"][1] > 0
    out["shuffle_pass"] = sum(v >= 0.95 for v in shuf.values())
    obs = crew.observed(sim.filter(c("column").is_in(STRONG)))
    ch = checks.crew_changes(crew.by_stadium(obs))
    out["far_share"] = float((ch["z"].abs() > checks.FAR).mean())
    t = checks.tenants(obs)
    out["tenants_agree"] = int((t["p"] <= 0.05).sum())
    return out


def break_sim(kind: str, seed: int) -> str:
    """One synthetic column (a rate near 0.23) and its reader (yards), 2016-2024, with a shift of
    a sixth into 2018: in the column only (`recorder`), in both (`football`) or nowhere."""
    rng = np.random.default_rng(seed)
    rows = []
    for season in range(2016, 2025):
        after = season >= 2018 and kind != "none"
        rate = 0.23 * (1.17 if after else 1.0) + rng.normal(0, 0.003)
        yards = 4.3 * (1.17 if after and kind == "football" else 1.0) + rng.normal(0, 0.03)
        for g in range(512):
            n = 35
            key = {"season": season, "game_id": f"{season}_{g}", "neutral": False}
            s = float(rng.binomial(n, rate))
            rows.append(key | {"column": "assisted", "s": s, "n": n})
            y = float(rng.normal(yards * 27, 6.3 * np.sqrt(27)))
            rows.append(key | {"column": "o_ypc", "s": y, "n": 27})
    saved = breaks.READERS
    breaks.READERS = {"assisted": ["o_ypc"]}
    try:
        t = breaks.table(pl.DataFrame(rows))
    finally:
        breaks.READERS = saved
    if not t.height:
        return "no break listed"
    at = t.filter(c("season") == 2018)
    return at["verdict"][0] if at.height else "no break listed"


def main() -> None:
    seal()
    cells = pl.read_parquet(sys.argv[1])
    sims = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    for planted in (True, False):
        res = [one(cells, planted, 100 + i) for i in range(sims)]
        print(f"\n== {'planted' if planted else 'nothing planted'}: {sims} simulations ==")
        for label in ("held", "early", "all"):
            for a, b in PAIRS:
                key = f"{a}-{b}"
                m = np.array([r[f"{label} {key} mean"] for r in res])
                above = np.array([r[f"{label} {key} n_above"] for r in res])
                below = np.array([r[f"{label} {key} n_below"] for r in res])
                print(
                    f"{label:5} {key:12} mean gain {m[:, 0].mean():+.3f}"
                    f"  mean interval above 0 {(m[:, 1] > 0).mean():.2f}"
                    f"  below 0 {(m[:, 2] < 0).mean():.2f}"
                    f"  all four above {(above == 4).mean():.2f}"
                    f"  3+ above {(above >= 3).mean():.2f}"
                    f"  a column above {(above / 4).mean():.2f}"
                    f"  any column below {(below > 0).mean():.2f}"
                )
        for name in WEAK:
            print(f"weak {name}: cleaned beats raw held out {np.mean([r[f'weak {name}'] for r in res]):.2f}")
        sp = np.array([r["shuffle_pass"] for r in res])
        print(f"shuffle: a column passes {(sp / 4).mean():.2f}, all four {(sp == 4).mean():.2f}")
        far = np.array([r["far_share"] for r in res])
        print(f"crew changes: far share {far.mean():.4f}, share of sims over 1% {(far > 0.01).mean():.2f}")
        print(f"tenants closer than strangers: share of columns {np.mean([r['tenants_agree'] for r in res]) / 4:.2f}")
    print("\n== break table ==")
    for kind in ("recorder", "football", "none"):
        got = [break_sim(kind, i) for i in range(sims)]
        print(kind, {v: got.count(v) / sims for v in sorted(set(got))})


if __name__ == "__main__":
    main()
