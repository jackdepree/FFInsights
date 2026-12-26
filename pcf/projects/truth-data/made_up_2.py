"""The second set of made-up plays for STUFF_RULES.md: six new fronts and runs, written after the
matching was chosen on the first set, committed, then scored once. Nothing is tuned on it.

    python projects/truth-data/made_up_2.py
"""

from __future__ import annotations

import numpy as np
import polars as pl
import stuff_rules as R

O, D = "block", "def"


def _p(role, pos, u, v, vu=0.0, vv=0.0):
    return [role, pos, float(u), float(v), float(vu), float(vv)]


def _line(u=-0.3, vu=0.6):
    return {
        name: _p(O, pos, u, v, vu)
        for name, pos, v in (("lt", "T", -3), ("lg", "G", -1.5), ("c", "C", 0), ("rg", "G", 1.5), ("rt", "T", 3))
    }


def _men(role, pos, spots):
    return {name: _p(role, pos, *spot) for name, spot in spots.items()}


def inside_zone_left():
    """Shotgun, one tight end left, four-man front, nickel."""
    base = _line() | _men(O, "TE", {"te": (-0.3, -4.6, 0.8)}) | _men(
        O, "WR", {"x": (-0.2, -18, 3), "z": (-0.2, 17, 3), "slot": (-0.8, 10, 3)}
    )
    base |= {"qb": _p("qb", "QB", -4.5, 1.0), "rb": _p("back", "RB", -4.5, 0.0, 5.0, -1.2)}
    base |= _men(D, "DL", {"e1": (0.7, -3.6), "t1": (0.7, -0.9), "t2": (0.7, 0.9), "e2": (0.7, 3.6)})
    base |= _men(D, "LB", {"w": (4.8, -1.8), "m": (4.8, 1.8)})
    base |= _men(D, "DB", {"nb": (4, 10), "c1": (6, -18), "c2": (6, 17), "s1": (11, -7), "s2": (11, 7)})
    plants = {
        "beaten": {"t1": {"u": -1.5, "v": -0.4, "vu": -2.0, "vv": -0.5}},
        "unblocked": {"s2": {"u": 0.5, "v": 6.0, "vu": -1.0, "vv": -4.0}},
        "bad hole": {"rb": {"vu": 4.5, "vv": 1.2}, "t2": {"u": 0.4}},
        "beaten long ago": {"t1": {"u": -3.6, "v": 0.0, "vu": -3.0}},
    }
    return base, plants


def power_right():
    """Two backs, tight end right, fullback kicking out the end man."""
    base = _line() | _men(O, "TE", {"te": (-0.3, 4.6, 0.8)}) | _men(O, "FB", {"fb": (-0.8, 5.6, 3.0, 0.5)})
    base |= _men(O, "WR", {"x": (-0.2, -17, 3), "z": (-0.2, 17, 3)})
    base |= {"qb": _p("qb", "QB", -1.5, 0.0), "rb": _p("back", "RB", -6.0, -0.5, 5.0, 1.8)}
    base |= _men(D, "DL", {"e1": (0.7, -3.2), "t1": (0.7, -0.8), "t2": (0.7, 1.8), "e2": (0.7, 4.6)})
    base |= _men(D, "LB", {"w": (4.6, -3.5), "m": (4.6, 0.0), "sam": (1.0, 6.0)})
    base |= _men(D, "DB", {"c1": (6, -17), "c2": (6, 17), "s1": (11, -6), "s2": (11, 6)})
    plants = {
        "beaten": {"t2": {"u": -1.5, "v": 1.2, "vu": -2.0}},
        "unblocked": {"w": {"u": 0.5, "v": -5.0, "vu": -1.0, "vv": 2.0}},
        "bad hole": {"rb": {"vu": 5.0, "vv": 1.6}, "t2": {"u": 0.4}},
        "beaten long ago": {"t2": {"u": -4.0, "v": 0.6, "vu": -3.0}},
    }
    return base, plants


def outside_zone_right():
    """Two tight ends right, three-man front with outside linebackers on the line."""
    base = _line() | _men(O, "TE", {"te": (-0.3, 4.6, 0.8, 1.0), "te2": (-0.5, 6.1, 1.0, 1.5)})
    base |= _men(O, "WR", {"x": (-0.2, -16, 3), "z": (-0.2, 15, 3)})
    base |= {"qb": _p("qb", "QB", -1.5, 0.0), "rb": _p("back", "RB", -6.0, 0.0, 4.0, 4.0)}
    base |= _men(D, "DL", {"e1": (0.7, -2.3), "nt": (0.7, 0.0), "e2": (0.7, 2.3)})
    base |= _men(D, "LB", {"o1": (0.7, -4.0), "o2": (0.7, 5.4), "i1": (4.8, -1.2), "i2": (4.8, 1.5)})
    base |= _men(D, "DB", {"c1": (6, -16), "c2": (6, 15), "s1": (11, -6), "s2": (11, 6)})
    plants = {
        "beaten": {"e2": {"u": -1.5, "v": 2.9, "vu": -2.0, "vv": 1.0}},
        "unblocked": {"i1": {"u": 0.4, "v": -5.4, "vu": -1.0, "vv": 2.0}},
        "bad hole": {"rb": {"vu": 4.5, "vv": 1.8}, "e2": {"u": 0.4}},
        "beaten long ago": {"e2": {"u": -4.0, "v": 2.0, "vu": -3.0}},
    }
    return base, plants


def heavy_dive():
    """Short yardage: two tight ends and a fullback against six on the line."""
    base = _line() | _men(O, "TE", {"te": (-0.3, 4.5, 0.8), "te2": (-0.3, -4.5, 0.8)})
    base |= _men(O, "FB", {"fb": (-3.0, -1.5, 3.0)}) | _men(O, "WR", {"x": (-0.2, 14, 3)})
    base |= {"qb": _p("qb", "QB", -1.2, 0.0), "rb": _p("back", "RB", -6.0, 0.0, 5.0, 0.0)}
    base |= _men(
        D,
        "DL",
        {"d1": (0.7, -4.8), "d2": (0.7, -2.8), "d3": (0.7, -0.8), "d4": (0.7, 0.8), "d5": (0.7, 2.8), "d6": (0.7, 4.8)},
    )
    base |= _men(D, "LB", {"w": (4.5, -1.5), "m": (4.5, 1.5)})
    base |= _men(D, "DB", {"c1": (5, 14), "s1": (8, -5), "s2": (9, 5)})
    plants = {
        "beaten": {"d4": {"u": -1.5, "v": 0.3, "vu": -2.0}},
        "unblocked": {"m": {"u": 0.5, "v": 6.5, "vu": -1.0, "vv": -1.0}},
        "bad hole": {"rb": {"vu": 4.5, "vv": 2.3}, "d5": {"u": 0.4}},
        "beaten long ago": {"d4": {"u": -4.0, "v": 0.3, "vu": -3.0}},
    }
    return base, plants


def shotgun_draw():
    """The line sets to pass and the rushers come to them; a light box."""
    base = _line(u=-1.2, vu=-0.5) | _men(O, "TE", {"te": (-0.6, 4.6, 0.5)})
    base |= _men(O, "WR", {"x": (-0.2, -18, 4), "z": (-0.2, 18, 4), "slot": (-0.5, -10, 4)})
    base |= {"qb": _p("qb", "QB", -4.5, 1.0), "rb": _p("back", "RB", -4.5, -1.0, 4.0, 0.5)}
    base |= _men(D, "DL", {"e1": (-0.2, -3.8, -1.5), "t1": (-0.2, -1.2, -1.5), "t2": (-0.2, 1.2, -1.5), "e2": (-0.2, 3.8, -1.5)})
    base |= _men(D, "LB", {"m": (5.0, 0.5)})
    base |= _men(D, "DB", {"nb": (5, -10), "db": (5, 8), "c1": (7, -18), "c2": (7, 18), "s1": (13, -7), "s2": (13, 7)})
    plants = {
        "beaten": {"t2": {"u": -2.2, "v": 0.6, "vu": -2.0}},
        "unblocked": {"m": {"u": 0.3, "v": -6.2, "vu": -2.0, "vv": 2.0}},
        "bad hole": {"rb": {"vu": 4.0, "vv": 1.9}},
        "beaten long ago": {"t2": {"u": -4.2, "v": 1.0, "vu": -3.0}},
    }
    return base, plants


def toss_left():
    """A wide toss against five down linemen, the fullback leading."""
    base = _line() | _men(O, "TE", {"te": (-0.3, -4.6, 0.8, -1.0)}) | _men(O, "FB", {"fb": (-2.5, -4.0, 2.0, -4.0)})
    base |= _men(O, "WR", {"x": (-0.2, -14, 2, 1), "z": (-0.2, 16, 3)})
    base |= {"qb": _p("qb", "QB", -1.5, 0.0), "rb": _p("back", "RB", -5.0, -3.0, 2.5, -5.0)}
    base |= _men(D, "DL", {"e1": (0.7, -5.2), "t1": (0.7, -2.6), "nt": (0.7, 0.0), "t2": (0.7, 2.6), "e2": (0.7, 5.2)})
    base |= _men(D, "LB", {"w": (4.5, -2.0), "m": (4.5, 2.0)})
    base |= _men(D, "DB", {"c1": (1.5, -14), "c2": (6, 16), "s1": (9, -8), "s2": (11, 6)})
    plants = {
        "beaten": {"e1": {"u": -1.5, "v": -5.8, "vu": -1.5, "vv": -2.0}},
        "unblocked": {"c1": {"u": 0.2, "v": -9.0, "vu": 0.0, "vv": 3.0}},
        "bad hole": {"rb": {"vu": 5.0, "vv": -0.7}},
        "beaten long ago": {"e1": {"u": -4.0, "v": -7.0, "vu": -2.0, "vv": -2.0}},
    }
    return base, plants


PLAYS = (inside_zone_left, power_right, outside_zone_right, heavy_dive, shotgun_draw, toss_left)
KINDS = ("nothing", "beaten", "unblocked", "bad hole", "beaten+unblocked", "beaten long ago")


def plant(play, kind: str) -> list[list]:
    base, plants = play()
    cols = ("role", "pos", "u", "v", "vu", "vv")
    for part in kind.split("+") if kind != "nothing" else []:
        for name, change in plants[part].items():
            for k, x in change.items():
                base[name][cols.index(k)] = x
    rows = list(base.values())
    assert len(rows) == 22 and sum(r[0] == D for r in rows) == 11 and sum(r[0] == "back" for r in rows) == 1
    return rows


def confusion(kind: str, n: int = 300, s: R.Settings = R.Settings()) -> list[dict]:
    out = []
    for play in PLAYS:
        rng = np.random.default_rng(1)
        rows = plant(play, kind)
        got = [R.causes(R.frame(rows, 0.35, rng), s) for _ in range(n)]
        out.append({k: float(np.mean([bool(g[k]) for g in got])) for k in R.CAUSES})
    return out


def mixture(mix: dict[str, float], n: int, seed: int, s: R.Settings = R.Settings()) -> pl.DataFrame:
    """Made-up runs, each a jittered copy of one of the six plays with one cause planted."""
    rng = np.random.default_rng(seed)
    kinds = rng.choice(list(mix), n, p=list(mix.values()))
    which = rng.integers(0, len(PLAYS), n)
    rows = {(k, i): plant(p, k) for k in mix for i, p in enumerate(PLAYS)}
    got = [R.causes(R.frame(rows[k, i], 0.35, rng), s) for k, i in zip(kinds, which, strict=True)]
    return pl.DataFrame(got, schema=dict.fromkeys(R.CAUSES, pl.Boolean)).with_columns(
        game_id=pl.Series(rng.integers(0, 200, n))
    )


MIXES = (
    ("the hunch's order", {"beaten": 0.45, "unblocked": 0.35, "bad hole": 0.20}),
    ("unblocked first", {"beaten": 0.35, "unblocked": 0.45, "bad hole": 0.20}),
    ("half the beaten long ago", {"beaten": 0.225, "beaten long ago": 0.225, "unblocked": 0.35, "bad hole": 0.20}),
    ("hole over unblocked", {"beaten": 0.45, "unblocked": 0.20, "bad hole": 0.35}),
)


def main() -> None:
    print("== 300 jittered copies: share flagged, the mean over the six plays (lowest-highest)")
    for kind in KINDS:
        got = confusion(kind)
        print(
            f"{kind:18s}",
            "  ".join(
                f"{k} {np.mean([g[k] for g in got]):.2f} ({min(g[k] for g in got):.2f}-{max(g[k] for g in got):.2f})"
                for k in R.CAUSES
            ),
        )
    print("== by play: the planted cause found, and each flag with nothing planted")
    for kind in ("nothing", "beaten", "unblocked", "bad hole"):
        for play, g in zip(PLAYS, confusion(kind), strict=True):
            print(f"{kind:10s} {play.__name__:20s}", " ".join(f"{g[k]:.2f}" for k in R.CAUSES))
    print("== mixtures of 4,000 stuffs; gains are the plays with nothing planted")
    gains = mixture({"nothing": 1.0}, 4000, 3)
    grid_gains = [mixture({"nothing": 1.0}, 1500, 3, s) for s in R.GRID]
    for label, mix in MIXES:
        main_ = R.h370(mixture(mix, 4000, 2), gains)
        for k in ("raw", "net"):
            part = main_["every"][k]
            share = ", ".join(f"{c} {v:+.2f}" for c, v in part["share"].items())
            print(f"{label:26s} {k}: {share}; the order in {part['order']:.2f} of draws")
        grid = [R.h370(mixture(mix, 1500, 2, s), g)["every"] for s, g in zip(R.GRID, grid_gains, strict=True)]
        print(f"{label:26s} verdict: {R.h370_verdict(main_, grid)}")


if __name__ == "__main__":
    main()
