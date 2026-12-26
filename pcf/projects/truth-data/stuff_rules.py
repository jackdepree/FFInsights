"""H370 and H371 from one frame at the handoff (STUFF_RULES.md). Made-up plays only:

    python projects/truth-data/stuff_rules.py

Nothing here opens a file. When the real file is read (after the rules are reviewed), a caller
passes its rows through `standardise` and `causes`, and prints totals only.

A frame is standardised: u = yards downfield of the line of scrimmage, v = yards across the
field, both velocities in yards a second, the offense running toward +u.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import polars as pl

LINE = ("T", "G", "C", "OT", "OG", "TE")  # "lineman" for H370; LINE_STRICT is reported beside it
LINE_STRICT = ("T", "G", "C", "OT", "OG")


@dataclass(frozen=True)
class Settings:
    ahead: float = 0.3  # seconds each player is carried along his velocity
    engage: float = 1.6  # yards: touching
    block_reach: float = 3.0  # yards: a blocker this near can be in the way, or just beaten
    between: float = 1.2  # yards off the defender-to-back line that still counts as in the way
    passed: float = 0.3  # yards nearer the back than his blocker
    penetration: float = 1.0  # yards behind the line
    threat_u: float = 3.5  # a threat is at most this far downfield of the line
    threat_v: float = 7.0  # and at most this far across from the back
    lineman: tuple[str, ...] = LINE
    speed: float = 6.0  # yards a second, back and defender alike, for the lanes
    tackle: float = 1.0  # yards a defender reaches
    better: float = 0.15  # seconds of margin a lane needs to count as open
    turn: float = 45.0  # degrees: the widest cut the back could still make


GRID = [
    replace(Settings(), **{k: x})
    for k, xs in (
        ("ahead", (0.0, 0.6)),
        ("engage", (1.2, 2.0)),
        ("block_reach", (2.5, 4.0)),
        ("threat_u", (2.5, 4.5)),
        ("lineman", (LINE_STRICT,)),
        ("turn", (30.0, 60.0)),
        ("tackle", (0.7, 1.3)),
    )
    for x in xs
]


# ---------------------------------------------------------------- the raw columns (assumed)
def standardise(play: pl.DataFrame) -> pl.DataFrame:
    """The 22 rows of one play in the 2020 competition's columns (from memory; checked against the
    file's own header before anything is counted) into pid, role, pos, u, v, vu, vv."""
    r = play.row(0, named=True)
    left = r["PlayDirection"] == "left"
    own = r["FieldPosition"] == r["PossessionTeam"] or r["YardLine"] == 50
    los = 10 + (r["YardLine"] if own else 100 - r["YardLine"])
    offense = "home" if r["PossessionTeam"] == r["HomeTeamAbbr"] else "away"
    rad = np.radians(play["Dir"].fill_null(0).to_numpy())  # 0 degrees = +Y, 90 = +X
    s = play["S"].to_numpy()
    x, y = play["X"].to_numpy(), play["Y"].to_numpy()
    sign = -1.0 if left else 1.0
    role = np.where(play["Team"].to_numpy() == offense, "block", "def")
    role = np.where(play["NflId"].to_numpy() == r["NflIdRusher"], "back", role)
    role = np.where((play["Position"].to_numpy() == "QB") & (role == "block"), "qb", role)
    return pl.DataFrame(
        {
            "pid": play["NflId"],
            "role": role,
            "pos": play["Position"],
            "u": (120 - x if left else x) - los,
            "v": (53.3 - y if left else y),
            "vu": sign * s * np.sin(rad),
            "vv": sign * s * np.cos(rad),
        }
    )


# ---------------------------------------------------------------- the three causes
def _between(d, b, r):
    """How far along the defender-to-back line the blocker sits (0 to 1), and how far off it."""
    line = r - d
    t = float((b - d) @ line / max(line @ line, 1e-9))
    return t, float(np.linalg.norm(b - d - min(max(t, 0.0), 1.0) * line))


def _match(ok, dist, s):
    """(blocker, defender) pairs, who holds whom: the shortest eligible pair first, then the next
    among those still free. Making as many pairs as possible instead handed a spare lineman a
    man he wasn't blocking, and unblocked defenders were missed."""
    pairs, busy, held = [], set(), set()
    for _, i, j in sorted((dist[i, j], i, j) for i, j in zip(*np.nonzero(ok), strict=True)):
        if i not in busy and j not in held:
            pairs.append((i, j))
            busy.add(i)
            held.add(j)
    return pairs


def causes(frame: pl.DataFrame, s: Settings = Settings()) -> dict:
    """{"beaten", "unblocked", "better_hole"}: True or False; better_hole is None where the
    back's heading can't be read."""
    pos = frame.select("u", "v").to_numpy()
    vel = frame.select("vu", "vv").to_numpy()
    at = pos + s.ahead * vel
    role = frame["role"].to_numpy()
    back = int(np.flatnonzero(role == "back")[0])
    r = at[back]
    blockers = np.flatnonzero(role == "block")
    defs = np.flatnonzero(role == "def")
    line = np.isin(frame["pos"].to_numpy(), s.lineman)

    dist = np.array([[np.linalg.norm(at[b] - at[d]) for d in defs] for b in blockers])
    ok = np.zeros_like(dist, dtype=bool)
    for i, b in enumerate(blockers):
        for j, d in enumerate(defs):
            t, off = _between(at[d], at[b], r)
            in_way = 0.05 < t < 0.95 and off <= s.between and dist[i, j] <= s.block_reach
            ok[i, j] = dist[i, j] <= s.engage or in_way
    holds = {int(defs[j]): int(blockers[i]) for i, j in _match(ok, dist, s)}

    def passed(d, b):
        t, off = _between(at[d], at[b], r)
        nearer = np.linalg.norm(at[d] - r) < np.linalg.norm(at[b] - r) - s.passed
        return nearer and not (0.0 < t < 1.0 and off <= s.between)

    threats = [d for d in defs if at[d, 0] <= s.threat_u and abs(at[d, 1] - r[1]) <= s.threat_v]
    beaten, unblocked, held = False, False, set()
    used = set(holds.values())
    for d in sorted(defs, key=lambda d: np.linalg.norm(at[d] - r)):
        b = holds.get(int(d))
        lost = None
        if b is not None and (passed(d, b) or at[d, 0] < -s.penetration):
            lost = b
        elif b is None:
            free = [
                k
                for k in blockers
                if k not in used
                and line[k]
                and np.linalg.norm(at[k] - at[d]) <= s.block_reach
                and passed(d, k)
            ]
            if free:
                lost = min(free, key=lambda k: np.linalg.norm(at[k] - at[d]))
                used.add(lost)
        if b is not None and lost is None:
            held.add(int(d))
        if d in threats:
            if lost is not None:
                beaten |= bool(line[lost])
            elif b is None:
                unblocked = True

    return {
        "beaten": bool(beaten),
        "unblocked": bool(unblocked),
        "better_hole": _better_hole(at, vel[back], back, threats, held, s),
    }


def _better_hole(at, heading, back, threats, held, s: Settings):
    """A blocked defender closes only the ground he stands on; a free or beaten one closes any
    point he reaches before the back. Defenders beyond `threat_u` can't stuff the run, so they
    close nothing."""
    r = at[back]
    speed = np.linalg.norm(heading)
    if speed < 1.0 or heading[0] <= 0.3 * speed or r[0] >= 1.0:
        return None
    mouth = 1.0  # a lane ends a yard past the line
    taken = r[1] + heading[1] / heading[0] * (mouth - r[0])

    def margin(v):
        end = np.array([mouth, v])
        worst = np.inf
        for f in np.linspace(0.3, 1.0, 8):
            q = r + f * (end - r)
            t_back = np.linalg.norm(q - r) / s.speed
            for d in threats:
                gap = np.linalg.norm(at[d] - q) - s.tackle
                if int(d) in held:
                    worst = min(worst, gap / s.speed if gap < 0 else np.inf)
                else:
                    worst = min(worst, max(gap, 0.0) / s.speed - t_back)
        return worst

    if margin(taken) > 0:
        return False
    angle = lambda v: np.degrees(np.arctan2(v - r[1], mouth - r[0]))  # noqa: E731
    near = [v for v in r[1] + np.arange(-8, 9.0) if abs(angle(v) - angle(taken)) <= s.turn]
    return bool(any(margin(v) > s.better for v in near))


# ---------------------------------------------------------------- the two verdicts
CAUSES = ("beaten", "unblocked", "better_hole")


def h370(stuffs: pl.DataFrame, gains: pl.DataFrame, draws: int = 2000, seed: int = 370) -> dict:
    """`stuffs` and `gains` (runs of 4 yards or more): one row a run with game_id and the three
    flags (None counts as not shown). `raw` is the share of stuffs showing a cause; `net` takes
    off the same flag's share on gains, which is its false-alarm rate. A run with two causes
    counts in both (`every`) or half in each (`split`). Ranges by resampling games."""
    games = sorted(set(stuffs["game_id"].to_list()) | set(gains["game_id"].to_list()))
    pick = np.random.default_rng(seed).integers(0, len(games), (draws, len(games)))
    base = pl.DataFrame({"game_id": games}, schema={"game_id": stuffs["game_id"].dtype})

    def sums(t: pl.DataFrame, split: bool):
        t = t.with_columns(pl.col(CAUSES).fill_null(False).cast(pl.Float64))
        if split:
            n = pl.sum_horizontal(CAUSES)
            t = t.with_columns([pl.col(k) / pl.when(n > 0).then(n).otherwise(1) for k in CAUSES])
        g = t.group_by("game_id").agg(*[pl.col(k).sum() for k in CAUSES], n=pl.len())
        g = base.join(g, on="game_id", how="left", maintain_order="left").fill_null(0)
        return g.select(CAUSES).to_numpy(), g["n"].to_numpy()

    out = {}
    for name, split in (("every", False), ("split", True)):
        got = {}
        for label, t in (("stuffs", stuffs), ("gains", gains)):
            m, n = sums(t, split)
            got[label] = (m.sum(0) / n.sum(), m[pick].sum(1) / n[pick].sum(1)[:, None])
        point = {"raw": got["stuffs"][0], "net": got["stuffs"][0] - got["gains"][0]}
        drawn = {"raw": got["stuffs"][1], "net": got["stuffs"][1] - got["gains"][1]}
        out[name] = {}
        for k in ("raw", "net"):
            a, b, c = drawn[k].T
            out[name][k] = {
                "share": dict(zip(CAUSES, point[k].tolist(), strict=True)),
                "order": float(np.mean((a > b) & (b > c))),
                "beaten_first": float(np.mean(a > b)),
                "unblocked_second": float(np.mean(b > c)),
            }
    return out


def h370_verdict(primary: dict, grid: list[dict]) -> str:
    """`primary` is `h370(...)` at the main settings; `grid` holds its "every" part at each other
    setting. Held: the order in 90% of draws, raw and net, counted both ways; every cause's net
    share above 0; and the order, raw and net, in 8 of 10 other settings.
    Failed: only the wrong hole above the unblocked defender, raw and net, in 90% of draws and in
    8 of 10 other settings. An unblocked defender above a beaten lineman reads unclear: a block
    lost long ago looks like no block, so that reversal can't be trusted."""

    def ordered(part):
        return all(
            part[k]["beaten_first"] > 0.5 and part[k]["unblocked_second"] > 0.5
            for k in ("raw", "net")
        )

    def reversed_(part):
        return all(part[k]["unblocked_second"] < 0.5 for k in ("raw", "net"))

    every = primary["every"]
    if (
        all(primary[w][k]["order"] >= 0.9 for w in ("every", "split") for k in ("raw", "net"))
        and all(v > 0 for v in every["net"]["share"].values())
        and np.mean([ordered(g) for g in grid]) >= 0.8
    ):
        return "held"
    if (
        all(every[k]["unblocked_second"] <= 0.1 for k in ("raw", "net"))
        and np.mean([reversed_(g) for g in grid]) >= 0.8
    ):
        return "failed"
    return "unclear"


def _spread(back: np.ndarray, miss: np.ndarray, base: float) -> float:
    """The share of one carry's variance that lies between backs, beyond luck."""
    _, inv = np.unique(back, return_inverse=True)
    n = np.bincount(inv)
    mean = np.bincount(inv, miss) / n
    within = ((miss - mean[inv]) ** 2).sum() / (len(miss) - len(n))
    grand = miss.mean()
    between = (n * (mean - grand) ** 2).sum() / (len(n) - 1)
    n0 = (n.sum() - (n**2).sum() / n.sum()) / (len(n) - 1)
    return float((between - within) / n0 / (base * (1 - base)))


def h371(stuff: pl.DataFrame, short: pl.DataFrame, draws: int = 1000, seed: int = 371) -> dict:
    """`stuff` and `short`: one row per carry with back, y (0 or 1) and p (the chance from the
    picture alone, fit on other seasons). Backs are resampled, the same draw for both."""
    rng = np.random.default_rng(seed)
    parts = []
    for t in (stuff, short):
        ids = t["back"].to_numpy()
        parts.append((ids, (t["y"] - t["p"]).to_numpy(), float(t["y"].mean())))
    backs = np.unique(np.concatenate([p[0] for p in parts]))
    rows = [[np.flatnonzero(p[0] == b) for b in backs] for p in parts]
    got = np.empty((draws, 2))
    for i in range(draws):
        pick = rng.integers(0, len(backs), len(backs))
        for k, (_, miss, base) in enumerate(parts):
            idx = [rows[k][j] for j in pick if len(rows[k][j])]
            label = np.repeat(np.arange(len(idx)), [len(z) for z in idx])
            got[i, k] = _spread(label, miss[np.concatenate(idx)], base)
    st, sh = (_spread(*p) for p in parts)
    lo, hi = np.percentile(got, [5, 95], axis=0)
    gap = got[:, 1] - got[:, 0]
    verdict = "unclear"
    if np.mean(gap > 0) >= 0.9 and lo[1] > 0:
        verdict = "held"
    elif np.mean(gap < 0) >= 0.9 and lo[0] > 0:
        verdict = "failed"
    return {
        "stuff": (st, lo[0], hi[0]),
        "short": (sh, lo[1], hi[1]),
        "short_above": float(np.mean(gap > 0)),
        "verdict": verdict,
    }


# ---------------------------------------------------------------- made-up plays, causes planted
def _p(role, pos, u, v, vu=0.0, vv=0.0):
    return [role, pos, float(u), float(v), float(vu), float(vv)]


def clean_play() -> list[list]:
    """A zone run to the right of centre with every near defender held and nothing planted."""
    line = [_p("block", q, -0.3, v, 0.5) for q, v in zip("TGCGT", (-3, -1.5, 0, 1.5, 3), strict=True)]
    te = [_p("block", "TE", -0.3, 4.6, 1.0)]
    wr = [_p("block", "WR", -0.2, v, 3.0) for v in (-19, 19)]
    front = [_p("def", "DE", 0.7, v) for v in (-3, -1.4, 1.6, 3.1)]
    backers = [_p("def", "LB", 4.8, v) for v in (-9.0, 0.3, 4.8)]
    deep = [_p("def", "DB", u, v) for u, v in ((7, -19), (7, 19), (12, -8), (12, 8))]
    ball = [_p("qb", "QB", -4.5, -1.0), _p("back", "RB", -4.5, 0.0, 5.0, 0.0)]
    return line + te + wr + front + backers + deep + ball


def _set(rows, i, **kw):
    cols = ("role", "pos", "u", "v", "vu", "vv")
    for k, x in kw.items():
        rows[i][cols.index(k)] = x


# row numbers in clean_play: line 0-4 (LT, LG, C, RG, RT), TE 5, WR 6-7, front 8-11,
# linebackers 12-14, deep 15-18, QB 19, back 20
def plant(kind: str) -> list[list]:
    rows = clean_play()
    if kind in ("beaten", "beaten+unblocked"):  # the man over the right guard is past him
        _set(rows, 10, u=-1.6, v=0.9, vu=-2.0, vv=-0.5)
    if kind in ("unblocked", "beaten+unblocked"):  # a corner comes off the right edge, no one near
        _set(rows, 16, u=0.5, v=-6.0, vu=-1.0, vv=4.0)
    if kind == "bad hole":  # the right guard's man is held in the gap the back runs at
        _set(rows, 20, v=0.0, vu=4.5, vv=1.6)
        _set(rows, 10, u=0.4, v=1.6)
        _set(rows, 3, u=-0.6, v=1.6, vu=0.0)
    if kind == "beaten long ago":  # the same beaten man, now 5 yards past everyone
        _set(rows, 10, u=-3.6, v=0.8, vu=-3.0)
    if kind == "left unblocked by design":  # the backside end, read by the quarterback
        _set(rows, 0, u=0.8, v=-1.0)
        _set(rows, 8, u=0.3, v=-6.0)
    return rows


def frame(rows: list[list], noise: float = 0.0, rng=None) -> pl.DataFrame:
    out = pl.DataFrame(rows, schema=["role", "pos", "u", "v", "vu", "vv"], orient="row")
    if noise:
        out = out.with_columns(
            pl.col(k) + pl.Series(rng.normal(0, noise, out.height)) for k in ("u", "v", "vu", "vv")
        )
    return out


KINDS = (
    "nothing planted",
    "beaten",
    "unblocked",
    "bad hole",
    "beaten+unblocked",
    "beaten long ago",
    "left unblocked by design",
)


def confusion(n: int = 300, noise: float = 0.35, s: Settings = Settings()) -> pl.DataFrame:
    """For each planted play, how often each cause is reported over jittered copies."""
    out = []
    for kind in KINDS:
        rng = np.random.default_rng(1)
        rows = plant("nothing" if kind == "nothing planted" else kind)
        got = [causes(frame(rows, noise, rng), s) for _ in range(n)]
        out.append(
            {"planted": kind}
            | {k: np.mean([bool(g[k]) for g in got]) for k in CAUSES}
            | {"heading unread": np.mean([g["better_hole"] is None for g in got])}
        )
    return pl.DataFrame(out)


def made_up_backs(stuff_sd: float, short_sd: float, seed: int, backs=90, carries=(100, 500)):
    """Carries by made-up backs whose own chances differ by the given standard deviations."""
    rng = np.random.default_rng(seed)
    n = rng.integers(*carries, backs)
    out = []
    for base, sd, share in ((0.18, stuff_sd, 1.0), (0.45, short_sd, 0.4)):
        m = np.maximum((n * share).astype(int), 2)
        back = np.repeat(np.arange(backs), m)
        p = np.clip(rng.normal(base, 0.08, len(back)), 0.01, 0.99)  # the picture
        own = rng.normal(0, sd, backs)[back]
        y = rng.random(len(back)) < np.clip(p + own, 0, 1)
        out.append(pl.DataFrame({"back": back, "p": p, "y": y.astype(float)}))
    return out


def mixture(
    mix: dict[str, float],
    n: int = 4000,
    noise: float = 0.35,
    seed: int = 2,
    s: Settings = Settings(),
) -> pl.DataFrame:
    """Flags for `n` made-up stuffed runs, each a jittered copy of a planted play drawn with the
    shares in `mix`, over 200 made-up games."""
    rng = np.random.default_rng(seed)
    kinds = rng.choice(list(mix), n, p=list(mix.values()))
    rows = {k: plant(k) for k in mix}
    got = [causes(frame(rows[k], noise, rng), s) for k in kinds]
    return pl.DataFrame(got).with_columns(game_id=pl.Series(rng.integers(0, 200, n)))


def main() -> None:
    pl.Config.set_tbl_rows(20)
    pl.Config.set_float_precision(2)
    print("== one noiseless play of each kind")
    for kind in KINDS:
        print(f"{kind:26s}", causes(frame(plant(kind))))
    print("== 300 jittered copies of each (0.35 yards, 0.35 yards a second): share reported")
    print(confusion())
    print("== the same over the other settings: the lowest and highest share for each cell")
    every = pl.concat([confusion(100, s=s) for s in GRID])
    print(
        every.group_by("planted", maintain_order=True).agg(
            *[pl.format("{}-{}", pl.col(k).min().round(2), pl.col(k).max().round(2)).alias(k) for k in CAUSES]
        )
    )
    print("== H370 on made-up mixtures of stuffed runs; gains are the play with nothing planted")
    gains = mixture({"nothing": 1.0}, seed=3)
    for label, mix in (
        ("the hunch's order", {"beaten": 0.45, "unblocked": 0.35, "bad hole": 0.20}),
        ("unblocked first", {"beaten": 0.35, "unblocked": 0.45, "bad hole": 0.20}),
        ("half the beaten long ago", {"beaten": 0.225, "beaten long ago": 0.225, "unblocked": 0.35, "bad hole": 0.20}),
        ("no bad holes at all", {"beaten": 0.55, "unblocked": 0.45}),
    ):
        got = h370(mixture(mix), gains)["every"]
        for k in ("raw", "net"):
            share = ", ".join(f"{c} {v:+.2f}" for c, v in got[k]["share"].items())
            print(f"{label:26s} {k}: {share}; the order in {got[k]['order']:.2f} of draws")
    print("== H371 on made-up backs: 40 runs of each planted pair")
    for label, st, sh in (
        ("no difference in either", 0.0, 0.0),
        ("short gains only, 4 points", 0.0, 0.04),
        ("stuffs only, 4 points", 0.04, 0.0),
        ("short gains only, 2 points", 0.0, 0.02),
        ("both, 3 points", 0.03, 0.03),
    ):
        got = [h371(*made_up_backs(st, sh, seed), draws=200)["verdict"] for seed in range(40)]
        print(f"{label:28s}", {v: got.count(v) for v in ("held", "failed", "unclear")})


if __name__ == "__main__":
    main()
