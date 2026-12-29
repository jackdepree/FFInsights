"""The real gaps, for readings that passed. python open.py int|fumble|line|inches|coach"""

import json
import sys
from pathlib import Path

import build
import common as c
import numpy as np
import pandas as pd

HERE = Path(__file__).parent
PLANT = json.loads((HERE / "plant.json").read_text())


def seen(which, name):
    return PLANT[which][name]["found"] >= 0.6


def read(it, bar, seed=1):
    """One gap: size, interval from the deals, whether it clears, and a by-game interval."""
    null = c.gap(it["y"], it["x"], c.deals(it["t"], it["strata"], c.B, seed))
    b = c.gap(it["y"], it["x"], it["t"])
    se = c.cluster_se(it["y"], it["x"], it["t"], it["game"])
    m = np.isfinite(it["y"])
    return dict(
        gap=round(float(b), 3),
        low=round(float(b - bar * null.std()), 3),
        high=round(float(b + bar * null.std()), 3),
        clears=bool(abs(b) / null.std() > bar),
        by_game=[round(float(b - 1.96 * se), 3), round(float(b + 1.96 * se), 3)],
        p=round(float((1 + np.sum(np.abs(null) >= abs(b))) / (1 + len(null))), 4),
        n=[int((it["t"][m] == 1).sum()), int((it["t"][m] == 0).sum())],
        rest_mean=round(float(it["y"][m & (it["t"] == 0)].mean()), 3),
    )


def balance(table, t, strata):
    """Gaps in standard deviations on facts known beforehand, and the family's verdict."""
    x = np.ones((len(t), 1))
    strata = np.asarray(strata)
    out, nulls, gaps = {}, [], []
    dummies = pd.get_dummies(pd.Series(strata)).to_numpy("float64")
    x = np.column_stack([x, dummies])
    for name in table:
        y = table[name].to_numpy("float64")
        null = c.gap(y, x, c.deals(t, strata, c.B, 7))
        b = c.gap(y, x, t)
        nulls.append(null)
        gaps.append(b)
        out[name] = float(b / np.nanstd(y))
    bar = c.family_bar(nulls)
    z = [abs(b) / n.std() for b, n in zip(gaps, nulls, strict=True)]
    named = {k: round(v, 3) for (k, v), zz in zip(out.items(), z, strict=True) if zz > bar}
    return dict(
        std_gaps={k: round(v, 3) for k, v in out.items()},
        clears_family=named,
        fails=[k for k, v in named.items() if abs(v) > 0.1],
    )


def trimmed(it, bar):
    """Lee bounds: drop a share q of the caught side from the top or the bottom."""
    m = np.isfinite(it["y"])
    y, x, t = it["y"][m], it["x"][m], it["t"][m]
    st = it["strata"][m]
    q_ = c.basis(x)
    order = np.argsort(y - q_ @ (q_.T @ y))
    order = order[t[order] == 1]
    spread = c.gap(y, x, c.deals(t, st, c.B, 1)).std()

    def at(q, side):
        k = int(round(q * len(order)))
        drop = order[len(order) - k :] if side == "top" else order[:k]
        keep = np.ones(len(y), bool)
        keep[drop] = False
        return float(c.gap(y[keep], x[keep], t[keep]))

    out = {f"q{int(q * 100)}": [round(at(q, "top"), 3), round(at(q, "bottom"), 3)]
           for q in (0.1, 0.2, 0.3)}  # fmt: skip
    b = float(c.gap(y, x, t))
    if abs(b) > bar * spread:
        side = "top" if b > 0 else "bottom"
        out["q_that_erases"] = next(
            (q / 100 for q in range(1, 61) if np.sign(b) * at(q / 100, side) <= bar * spread), None
        )
    return out


def bounce(which):
    items, ev = build.bounce(which)
    before, _ = build.bounce(which, after=False)
    bar = PLANT[which]["bar"]
    out = {"after": {}, "before": {}, "rows": {}}
    for name, it in items.items():
        later = np.isfinite(it["y"])
        out["rows"][name] = [round(float(later[it["t"] == k].mean()), 3) for k in (1, 0)]
        if seen(which, name):
            out["after"][name] = read(it, bar)
            out["before"][name] = read(before[name], bar)
            if which == "int":
                out["after"][name]["trimmed"] = trimmed(it, bar)
    facts = pd.DataFrame(
        dict(
            down=ev.down,
            togo=ev.ydstogo,
            yardline=ev.yardline_100,
            score=ev.score_differential,
            clock=ev.game_seconds_remaining,
            spread=ev.team_spread,
        )  # fmt: skip
    )
    if which == "int":
        facts["depth"] = ev.air_yards
        facts["middle"] = (ev.pass_location == "middle").astype(float)
        facts["rushers"] = ev.n_pass_rushers.astype(float)
        facts["pressure"] = ev.was_pressure.astype("float64")
        facts["shotgun"] = ev.shotgun
        facts["play_action"] = ev.is_play_action.astype("float64")
    out["before_the_play"] = balance(facts, items["C"]["t"], items["C"]["strata"])
    if which == "fumble":
        out["by_type"] = {}
        for kind in ("run", "catch", "sack", "snap"):
            k = ev.kind.to_numpy() == kind
            out["by_type"][kind] = {
                n: round(float(c.gap(it["y"][k], it["x"][k], it["t"][k])), 3)
                for n, it in items.items()
            }
    return out


def line():
    ev = build.goal_line()
    out = {
        "got_there": {
            f"at{s}": ev[ev.yardline_100 == s].got.value_counts().to_dict() for s in (1, 2)
        }
    }
    for label, e in [
        ("all", ev),
        ("no_penalty", ev[ev.got.isin(["run", "pass"]) & (ev.prev_penalty == 0)]),
    ]:
        e = e.reset_index(drop=True)
        facts = pd.DataFrame(
            dict(
                penalty=(e.got == "penalty").astype(float),
                passed=(e.got == "pass").astype(float),
                ran=(e.got == "run").astype(float),
                started_from=e.prev_yardline_100,
                second_down=(e.down == 2).astype(float),
                score=e.score_differential,
                clock=e.game_seconds_remaining,
                spread=e.team_spread,
                team_pass=e.team_pass,
                team_epa=e.team_epa,
            )  # fmt: skip
        )
        if label == "no_penalty":
            facts = facts.drop(columns="penalty")
        # down is one of the facts here, so deal inside season only
        bal = balance(facts, e.at1.to_numpy(), e.season.astype(str))
        items = build.spot_items(e)
        bar = PLANT["line"]["bar"]
        reads = {n: read(it, bar) for n, it in items.items() if seen("line", n)}
        for name, spot in [("runpass1", 1), ("runpass2", 2)]:
            s = e[e.yardline_100 == spot]
            raw = s.groupby("call_pass").td.mean() * 100
            r = reads[name]
            r["raw_td_run_pass"] = [round(float(raw[0.0]), 1), round(float(raw[1.0]), 1)]
            rr = (r["rest_mean"] + r["gap"]) / r["rest_mean"]
            rr = max(rr, 1 / rr)
            r["e_value"] = round(float(rr + np.sqrt(rr * (rr - 1))), 2)
        out[label] = dict(
            balance=bal, readings=reads, plays=[int((e.at1 == k).sum()) for k in (1, 0)]
        )
        out[label]["call_share_pass"] = [
            round(float(e[e.at1 == k].call_pass.mean() * 100), 1) for k in (1, 0)
        ]
        out[label]["td_share"] = [round(float(e[e.at1 == k].td.mean() * 100), 1) for k in (1, 0)]
    return out


def inches():
    p = c.plays()
    e = c_events = build.close_events(p, [1, 2, 3])
    out = {"made_missed": [int(e.made.sum()), int((1 - e.made).sum())]}
    third = e[e.down == 3]
    out["third_down"] = [int(third.made.sum()), int((1 - third.made).sum())]
    for name, col in [("by_distance", "ydstogo"), ("by_play", "play_type")]:
        g = e.groupby(col).made
        out[name] = {str(k): [int(s), int(n - s), round(float(s / n), 3)]
                     for k, s, n in zip(g.sum().index, g.sum(), g.count(), strict=True)}  # fmt: skip  # noqa: E501
    facts = pd.DataFrame(
        dict(
            togo=c_events.ydstogo,
            yardline=e.yardline_100,
            score=e.score_differential,
            clock=e.game_seconds_remaining,
            is_pass=(e.play_type == "pass").astype(float),
            fourth=(e.down == 4).astype(float),
            spread=e.team_spread,
        )  # fmt: skip
    )
    out["gaps"] = balance(facts, e.made.to_numpy(), e.season.astype(str))
    # the dose: the defense's plays in quarters 1-3 per one more made
    items, _ = build.inches()
    it = items["pressure"]
    faced = p[p.play_type.isin(["run", "pass"]) & p.qtr.isin([1, 2, 3])]
    faced = faced.groupby(["season", "defteam", "game_id"]).size()
    ev = build.close_events(p, [1, 2, 3]).sort_values(
        ["season", "defteam", "game_id"], kind="stable"
    )
    units = ev.groupby(["season", "defteam", "game_id"]).size()
    y = faced.reindex(units.index).to_numpy("float64")
    x = it["x"][:, :-2]  # without the fourth-quarter margin and the fourth-quarter average
    b = c.gap(y, x, it["t"])
    se = c.cluster_se(y, x, it["t"], it["game"])
    out["extra_plays_per_made"] = [
        round(float(b), 2),
        round(float(b - 1.96 * se), 2),
        round(float(b + 1.96 * se), 2),
    ]
    out["units"] = len(units)
    return out


def coach():
    items, before = build.coach()
    bar = PLANT["coach"]["bar"]
    out = {n: read(it, bar) for n, it in items.items() if seen("coach", n)}
    out["before"] = read(before["before"], bar)
    return out


if __name__ == "__main__":
    which = sys.argv[1]
    res = {"int": lambda: bounce("int"), "fumble": lambda: bounce("fumble"), "line": line,
           "inches": inches, "coach": coach}[which]()  # fmt: skip
    path = HERE / "results.json"
    all_ = json.loads(path.read_text()) if path.exists() else {}
    all_[which] = res
    path.write_text(json.dumps(all_, indent=1, default=float))
    print(which, json.dumps(res, default=float))
