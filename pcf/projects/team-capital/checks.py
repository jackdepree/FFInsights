"""Power checks before any scored run: each test on synthetic outcomes, with a planted effect and
with nothing planted. No real effect is computed here (the gate uses control rows only).

    PYTHONPATH=src uv run python projects/team-capital/checks.py [a gate b]
"""

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import run_common as R
import score as S

REPS = 40


def permuted_noise(resid: np.ndarray, season: np.ndarray, rng) -> np.ndarray:
    out = resid.copy()
    for t in np.unique(season):
        i = np.flatnonzero(season == t)
        out[i] = resid[rng.permutation(i)]
    return out


def a_checks() -> None:
    a = R.a_panel().filter(pl.col("y").is_not_null())
    season, _, aging, m, e, _ = S.a_arrays(a)
    resid = a["y"].to_numpy() - aging  # real misses, permuted below so no pay link survives
    z = (m[:, 1] - m[:, 1].mean()) / m[:, 1].std()
    ez = (e[:, 1] - m[:, 1]) / (e[:, 1] - m[:, 1]).std()
    var = np.var(resid)
    plants = {
        "nothing": (0.0, 0.0),
        "march 0.8% (brief's expected)": (np.sqrt(0.008 * var), 0.0),
        "eve 2.5% (brief's expected)": (np.sqrt(0.008 * var), np.sqrt(0.025 * var)),
    }
    for name, (b, be) in plants.items():
        march, eve = 0, 0
        for rep in range(REPS):
            y = aging + permuted_noise(resid, season, np.random.default_rng(rep)) + b * z + be * ez
            r = S.a_test(a, y, draws=300)
            march += S.march_ships(r)
            eve += S.a_ships(r["eve_vs_march"], r["eve_copies"])
        print(f"A, {name}: March ships in {march}/{REPS}, eve ships in {eve}/{REPS}", flush=True)


def gate_checks() -> None:
    g = R.gate_panel()
    n_treated_share = float(g["treated"].mean())
    control = g.filter(~pl.col("treated"))  # the real treated rows' outcomes are never read
    y = control["y_team"].to_numpy()
    for name, effect in {"nothing": 0.0, "-4 points (brief's expected)": -0.04,
                         "-10 points": -0.10}.items():  # fmt: skip
        holds, below, matched = 0, 0, []
        for rep in range(200):
            fake = np.random.default_rng(rep).random(control.height) < 0.5
            panel = control.with_columns(treated=pl.Series(fake))
            yy = np.where(fake, np.clip(y + effect, 0, None), y)
            r = S.gate_test(panel, yy)
            below += r["effect"][2] < 0
            holds += S.gate_holds(r)
            matched.append(r["matched"])
        print(f"gate, {name}: effect interval below zero in {below}/200, gate holds in "
              f"{holds}/200 ({np.mean(matched):.0f} matched of {control.height} control rows; "
              f"the real panel is {g.height} rows, {n_treated_share:.0%} treated)", flush=True)  # fmt: skip


def b_checks() -> None:
    b = S.b_frame(R.b_panel().filter(pl.col("between")))
    real = b["y"].to_numpy()
    season = b["Y"].to_numpy()
    x = np.column_stack([np.ones(len(real)), S.line_x(b)])
    fitted = x @ np.linalg.lstsq(x, real, rcond=None)[0]
    resid = real - fitted
    war = np.nan_to_num(b["war_z_1"].to_numpy().astype(float))
    share = np.nan_to_num(b["share_1"].to_numpy().astype(float))
    age = np.nan_to_num(b["age"].to_numpy().astype(float), nan=27.0)
    wear = np.log1p(np.nan_to_num(b["career_snaps"].to_numpy().astype(float)))
    wear = (wear - wear.mean()) / wear.std()
    rank = (war > 1.0).astype(float)
    var = np.var(resid)
    for name in ("nothing", "planted"):
        for rep in range(3):
            y = fitted + permuted_noise(resid, season, np.random.default_rng(rep))
            if name == "planted":
                # B: an interaction no straight line holds; I1140: wear worth about 1.5% of the
                # error; I1145: the top-WAR players priced above the rest
                y = y + 3.0 * np.clip(war, 0, None) * share * (age < 29) + np.sqrt(0.015 * var) * wear
                y = y + 2.2 * rank * (fitted >= 3)
            y = np.clip(y, 0.1, None)
            r = S.b_test(b, y, draws=300)
            w = S.wear_test(b, y, r["preds"]["b"], copies=4, draws=300)
            s = S.star_part(b, y, r["preds"]["b"], draws=300)
            print(f"B, {name} #{rep}: vs comps {r['vs_comps']['gain']:+.1f}% (lo {r['vs_comps']['lo']:+.1f}), "
                  f"vs line {r['vs_line']['gain']:+.1f}% (lo {r['vs_line']['lo']:+.1f}); wear {w['wear']['gain']:+.2f}% "
                  f"(lo {w['wear']['lo']:+.2f}, copies max {max(w['copies']):+.2f}); star miss on 5%+ "
                  f"{s['low_before']:.2f} -> {s['low_after']:.2f} (cut lo {s['low_cut'][1]:+.2f}), all deals "
                  f"{s['all']['gain']:+.2f}%, ships {S.star_ships(s)}", flush=True)  # fmt: skip


if __name__ == "__main__":
    which = sys.argv[1:] or ["a", "gate", "b"]
    for w in which:
        {"a": a_checks, "gate": gate_checks, "b": b_checks}[w]()
