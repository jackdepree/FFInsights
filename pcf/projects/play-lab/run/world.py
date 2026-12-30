"""One running play: the men, the blocks, the defense and the tackle. Rules: RULES.md and RULES_V1_1.md to RULES_V1_9.md RULES_V2_0.md, RULES_V2_1.md, RULES_V2_2.md, RULES_V2_3.md, RULES_V2_4.md and RULES_V2_5.md.

Units are yards and seconds. The line of scrimmage is y = 0 and the offense moves toward +y. Every
play is built going right; ``mirror`` only flips it on screen. All dice are drawn before the play
(``draws``), so two backs on the same play get the same blocking and the same luck.

Movement and bodies are copied and simplified from the passing lab (``../pocket_shape/sim6.py``).
"""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass, field
from itertools import accumulate
from math import atan2, cos, exp, hypot, sin, sqrt
from pathlib import Path

import numpy as np

DT = 0.05
T_MAX = 8.0
T_HANDOFF = 0.85  # s from the snap
BODY, ENGAGE, HOLD = 0.7, 1.1, 0.8
BRAKE, JOLT, APPROACH = 10.0, 30.0, 8.0
BLIND = "flow"  # a linebacker who cannot see the back: "flow" with the linemen, or "hold"
REACT = 0.25  # s after the back shows before a man who was blind attacks
CLOSE = 1.5  # yd/s toward the line while blind
MIN_HOLD = 0.8  # s of contact before a block can be beaten
BEAT_RATE = 0.09  # chance a second of beating an even block
LB_BEAT = 0.35  # the same for a linebacker
EARLY = True  # linebackers step downhill on the linemen's first move
FIRST_MOVE = 0.2  # s before their read that they start
EARLY_SPEED, EARLY_FLOOR = 3.0, 1.5  # yd/s downhill, and the y they stop at
EYES = False  # off since 1.7. In that step, one who sees the back shades toward where he is heading
EYE_SPEED, EYE_GAIN = 4.0, 2.0  # most yd/s sideways, and yd/s per yard of error
CLIMB = True  # the double-team helper leaves when his linebacker gets there
SHOVE, ARRIVE, LEVEL, LATEST = 0.3, 2.5, 1.0, 1.0  # s of shove, yd to reach, yd of depth, s
BODIES = True  # a second tight end or a fullback for a receiver
BODY_SHARE = {6: (0.35, 0.0), 7: (0.75, 0.0), 8: (1.0, 0.19)}  # chance of a first, and a second, extra
EXTRA = True  # the man left over is the farthest from the run, and cannot commit early
WAIT = 0.25  # s after the handoff he still stands his ground
RETRY = True  # a missed block is tried again with a fresh die
LAST_LINE = True  # 1.8, off in 1.9, on again in 2.0: the deep safety stays deep until the back is past the line
SAFE_DEPTH = 10.0  # yd, the shallowest he aims before then
COME_OFF = True  # a held man comes off his block when the back gets near, past the line
OFF_REACH, OFF_RATE = 5.0, 1.5  # yd, and chance a second of beating an even block then
LAST_MAN = False  # 1.9, off since 2.0: the deepest free man ahead of the back stays in front of him
CUSHION, CONTROL, ATTACK = 5.0, 0.7, 3.0  # yd he keeps, part of top speed, yd at which he goes
HELP, LAST_FLOOR, DEEPER = 2.5, 8.0, 2.0  # yd: help near the back, his floor, a new last man
HELP_REACH = 6.0  # yd, how near the back the last man must be for help to count
FAR_CUT = False  # 1.9, off since 2.0: the far corner runs to a point downfield of the back
FAR_AHEAD, FAR_NEAR = 12.0, 3.0  # yd
REAL_FINISH = True  # past HAND_AT the gain is drawn from real runs (decision 0164)
HAND_AT = 5.0  # yd
_TABLE = [tuple(map(int, row.split(","))) for row in Path(__file__).with_name("real_gains.csv").read_text().split()[1:]]
GAIN_YARDS = [g for g, _ in _TABLE]
GAIN_UPTO = list(accumulate(n for _, n in _TABLE))
NO_HEAD_ON_FALL = True  # brought down by a man in front, he gains no more
SPEED_BREAKS = True  # a slow back breaks fewer tackles
CREEP = True  # the CEO's free safety: under control until the back breaks free
CUSHION_ONE, CUSHION_PLAY, CUSHION_BACK, SPLIT = 9.5, 7.5, 11.0, 4.0  # yd from the ball
SEES_FREE = True  # from the handoff, a front or box man with no blocker on him sees the back
SIX_WIDTH = 0.0  # box-of-6 linebackers: 0 at 2.2's spots, 1 at a 7's outside two (2.3 tried 1 and missed)
# guesses with names so the settings search can move them (RULES_SEARCH.md)
MISS_P = 0.0  # 2.4: chance a defender misses the play: free or off his block he makes no tackle (a die, not a model)
PUSH = 0.8  # yd/s an even block moves upfield
SPREAD = 0.7  # spread of a man's strength from play to play
TACKLE_P = 0.28  # chance a free man's try brings the back down
FALL = 0.6  # yd the back falls forward at full speed
OVERHANG = (-6.5, 3.0, "corner")  # the replaced receiver's man, outside the box
DEEPEST = -2.0  # y a blocker will go back to after the handoff
LUNGE_REACH, LUNGE_P, LUNGE_MISS = 1.8, 0.35, 1.5  # yd, chance, s lost on a miss
TAU = 1.4  # s to top speed
RELEASE, WEAK = 0.5, 1.0  # s a receiver runs before blocking; how much weaker he is at it
CORNER_LATE = 0.4  # s a corner reads run after a linebacker would
EDGE_OUT, EDGE_MIN = 3.0, 7.0  # yd outside the back, and never inside this x, while setting the edge
ROUND = (0, 20, -20, 40, -40, 60, -60, 80, -80)  # headings tried to get round a body
ROUND_WIDE = (*ROUND, 100, -100, 120, -120)  # free defenders after the handoff
# Top speeds (yd/s): combine 40-yard medians by position, 2012-2024 (RULES.md)
TOP = dict(edge=9.93, interior=9.20, lb=10.10, safety=10.36, tackle=8.89, guard=8.81, te=9.90, back=10.36, qb=8.0, receiver=10.5, corner=10.5)

SPOTS = dict(
    LT=(-3.0, -0.5, "tackle"),
    LG=(-1.5, -0.5, "guard"),
    C=(0.0, -0.5, "guard"),
    RG=(1.5, -0.5, "guard"),
    RT=(3.0, -0.5, "tackle"),
    TE=(4.4, -0.5, "te"),
    QB=(0.0, -3.0, "qb"),
    RB=(0.0, -7.0, "back"),
    WL=(-18.0, -0.5, "receiver"),
    WR=(18.0, -0.5, "receiver"),
    SL=(-9.0, -1.0, "receiver"),
)
FRONT = dict(
    LE=(-3.9, 0.6, "edge"), NT=(-0.5, 0.6, "interior"), DT=(2.0, 0.6, "interior"), RE=(4.9, 0.6, "edge")
)
BACKERS = {
    6: dict(LLB=(-1.8, 4.5, "lb"), RLB=(1.8, 4.5, "lb")),
    7: dict(LLB=(-3.0, 4.5, "lb"), MLB=(0.0, 4.5, "lb"), RLB=(3.4, 4.5, "lb")),
}
BACKERS[8] = dict(BACKERS[7], SS=(6.0, 6.0, "safety"))
DEEP = (0.0, 12.0, "safety")
CORNERS = dict(LCB=(-18.0, 5.0, "corner"), RCB=(18.0, 5.0, "corner"))
SLOT = dict(NB=(-9.0, 4.0, "corner"))  # the slot defender, boxes of 6 and 7
SAFETIES = ("FS", "S2")
RECEIVERS = ("WL", "WR", "SL")
LINEMEN = ("LT", "LG", "C", "RG", "RT")
SPARES = ("TE2", "FB")  # the second tight end and the fullback
AIM = dict(zone=1.5, gap=3.8)  # x at the line the play is called to


def assignments(run: str, box: int, extras: int = 0) -> tuple[dict, dict]:
    """Who each blocker takes, and which linebacker each double-team helper climbs to.

    ``extras`` is how many receivers have been swapped for a second tight end and a fullback.
    """
    near = "LLB" if box == 6 else "MLB"
    if run == "zone":
        take = dict(LT="LE", LG="NT", C="NT", RG="DT", RT="DT", TE="RE")
        climb = dict(RT="RLB", C=near)
    else:
        take = dict(LT="LE", LG="RE", C="NT", RG="DT", RT="DT", TE="RLB")
        climb = dict(RT=near)
    take.update(WL="LCB", WR="RCB", SL="NB" if box < 8 else "FS")
    over = {6: [], 7: ["LLB"], 8: ["SS", "LLB"]}[box]  # box men with nobody, five linemen and a tight end
    if EXTRA and box >= 7:  # leave the backside end, not the backside linebacker
        take["LT"] = "LLB"
        over = {7: ["LE"], 8: ["SS", "LE"]}[box]
    if box == 6:
        over = ["NB"]
    for receiver, spare, man in zip(("SL", "WL")[:extras], ("TE2", "FB"), over, strict=False):
        del take[receiver]
        take[spare] = man
    return take, climb


def lineup(box: int, extras: int = 0) -> dict:
    """Eleven men a side: where each starts."""
    spots = dict(SPOTS, **FRONT, **BACKERS[box], **CORNERS, FS=DEEP)
    if box == 6 and SIX_WIDTH:
        for n in ("LLB", "RLB"):
            (x6, y, role), x7 = BACKERS[6][n], BACKERS[7][n][0]
            spots[n] = (x6 + SIX_WIDTH * (x7 - x6), y, role)
    if box < 8:
        spots.update(SLOT)
    if box == 6:
        spots.update(FS=(7.0, 12.0, "safety"), S2=(-7.0, 12.0, "safety"))
    if extras:  # the second tight end goes to the side of the man he takes
        del spots["SL"]
        spots["TE2"] = (5.8, -0.5, "te") if box == 8 else (-4.4, -0.5, "te")
        if box < 8:
            spots["NB"] = OVERHANG
    if extras > 1:
        del spots["WL"]
        spots["FB"] = (-2.0, -4.5, "te")
        spots["LCB"] = OVERHANG
    return spots


def draws(seed: int, i: int) -> dict:
    g = np.random.default_rng([seed, i])
    names = [*SPOTS, *FRONT, "LLB", "MLB", "RLB", "SS", "FS", *CORNERS, *SLOT, "S2"]
    d = dict(
        strength={m: float(g.normal(0, SPREAD)) for m in names},
        shed={m: g.exponential(size=8).tolist() for m in names},
        whiff={m: float(g.random()) for m in names},
        tackle={m: g.random(8).tolist() for m in names},
        read={m: float(np.clip(g.normal(0.45, 0.08), 0.3, 0.7)) for m in names},
        noise=g.standard_normal((100, 12)).tolist(),
        lane=float(g.random()),
        mirror=bool(g.random() < 0.5),
    )
    more = np.random.default_rng([seed, i, 17])  # its own stream, so the dice above stay as they were
    for m in ("TE2", "FB"):
        d["strength"][m] = float(more.normal(0, SPREAD))
        d["whiff"][m] = float(more.random())
    d["whiff_more"] = {m: more.random(8).tolist() for m in [*names, "TE2", "FB"]}
    d["bodies"] = float(more.random())
    d["finish"] = float(np.random.default_rng([seed, i, 23]).random())
    miss = np.random.default_rng([seed, i, 29])
    d["miss"] = {m: float(miss.random()) for m in [*names, "TE2", "FB"]}
    return d


def real_gain(u: float) -> float:
    """The gain of the real run of 5+ yards that sits at share ``u`` of them, shortest first."""
    return float(GAIN_YARDS[bisect_right(GAIN_UPTO, u * GAIN_UPTO[-1])])


@dataclass
class Man:
    name: str
    role: str
    x: float
    y: float
    offense: bool
    vx: float = 0.0
    vy: float = 0.0
    top: float = 9.0
    strength: float = 0.0
    on: list = field(default_factory=list)  # names of men he is locked with
    cool: float = 0.0  # no tackle or block try before this time
    goal: tuple = (0.0, 0.0)  # where he is trying to get, for the jam check

    @property
    def speed(self) -> float:
        return hypot(self.vx, self.vy)


def _toward(m: Man, x: float, y: float, speed: float, stop: bool = True) -> tuple[float, float]:
    dx, dy = x - m.x, y - m.y
    d = hypot(dx, dy) + 1e-9
    s = min(speed, d * 4.0, sqrt(2 * BRAKE * d)) if stop else speed
    return dx / d * s, dy / d * s


def intercept(dm, x: float, y: float, vx: float, vy: float, most: float = 3.0) -> tuple[float, float]:
    """Where to run to meet a man moving at (vx, vy), going flat out: at most ``most`` s ahead."""
    rx, ry = x - dm.x, y - dm.y
    a = vx * vx + vy * vy - dm.top * dm.top
    b = 2 * (rx * vx + ry * vy)
    c = rx * rx + ry * ry
    lead = most
    if abs(a) < 1e-6:
        if b < 0:
            lead = -c / b
    elif (disc := b * b - 4 * a * c) >= 0:
        times = [t for t in ((-b - sqrt(disc)) / (2 * a), (-b + sqrt(disc)) / (2 * a)) if t > 0]
        if times:
            lead = min(times)
    lead = min(lead, most)
    return x + vx * lead, y + vy * lead


def _round_bodies(
    m: Man, want: tuple, men: dict, skip: str, reach: float = 1.8, headings: tuple = ROUND
) -> tuple[float, float]:
    """Of the headings tried, the one with most room that still gets closer."""
    s = hypot(*want)
    if s < 0.3:
        return want
    base = atan2(want[1], want[0])
    near = [o for o in men.values() if o is not m and o.name not in (skip, "QB") and abs(o.x - m.x) < reach + 0.4 and abs(o.y - m.y) < reach + 0.4]
    best, best_score = want, -9e9
    for deg in headings:
        a = base + deg * 0.0174533
        ux, uy = cos(a), sin(a)
        hit = 0.0
        for o in near:
            ahead = (o.x - m.x) * ux + (o.y - m.y) * uy
            side = abs((o.x - m.x) * -uy + (o.y - m.y) * ux)
            if 0 < ahead < reach and side < 0.75:
                hit = max(hit, reach - ahead)
        score = cos(deg * 0.0174533) - 0.9 * hit
        if score > best_score + 1e-9:
            best, best_score = (ux * s, uy * s), score
    return best


class Play:
    def __init__(self, run: str, box: int, dice: dict):
        self.broke_free = False  # no free man of the front seven left ahead of the back
        self.last: str | None = None  # the last man, while there is one
        self.run_call, self.box, self.dice, self.aim = run, box, dice, AIM[run]
        self.extras = sum(dice["bodies"] < p for p in BODY_SHARE[box]) if BODIES else 0
        spots = lineup(box, self.extras)
        self.men = {
            n: Man(n, r, x, y, n in SPOTS or n in SPARES, top=TOP[r], strength=dice["strength"][n])
            for n, (x, y, r) in spots.items()
        }
        for n in RECEIVERS:
            if n in self.men:
                self.men[n].strength -= WEAK
        self.home = {n: x for n, (x, _, _) in spots.items()}
        self.take, self.climb = assignments(run, box, self.extras)
        self.misses: dict = {}  # blocker -> blocks he has missed
        self.backers = [n for n in self.men if n in ("LLB", "MLB", "RLB", "SS")]
        self.unblocked = [
            n for n, m in self.men.items()
            if not m.offense and n not in SAFETIES and n not in {*self.take.values(), *self.climb.values()}
        ]
        self.unblocked_snap = [n for n in FRONT if n not in self.take.values()]
        if run == "gap":
            self.unblocked_snap.append("RE")  # the puller's man: nobody has him at the snap
        self.assigned = {*self.take.values(), *self.climb.values()}  # who has a blocker at the snap
        self.beaten: set = set()  # (blocker, defender) pairs that are over
        self.since: dict = {}  # when a blocker got hold
        self.cum: dict = {n: 0.0 for n in self.men}
        self.sheds: dict = {n: 0 for n in self.men}
        self.tries: dict = {n: 0 for n in self.men}
        self.pulled = False
        self.fill_start: dict = {}
        self.lost: dict = {}  # defender -> where he last saw the back
        self.blind: set = set()  # defenders who cannot see the back right now
        self.dark: dict = {}  # linebacker who was blind -> when the back showed (None: not yet)
        self.t = 0.0
        self.end = ""
        self.yards = None
        self.broken: list = []
        self.sheds_log: list = []
        self.was_blocked: set = set()  # defenders a blocker has got hold of
        self.first_hit = None  # (back's y, defender, how he got there)
        self.gap_to_back: dict = {}  # defender -> distance to the back one step ago
        self.lunges: list = []  # (time, defender) of missed lunges
        self.line_time = None
        self.line_x = None
        self.shoulder = False  # the back has lowered it
        self.climb_depth: list = []  # linebacker's depth when a climber first got hold
        self.climbed: set = set()  # climbers who have left their double team
        self.counted: set = set()  # climbers whose linebacker is in climb_depth

    # ---- blocks ----
    def release(self, blocker: str) -> None:
        for d in list(self.men[blocker].on):
            self.men[d].on.remove(blocker)
        self.men[blocker].on.clear()

    def _blocks(self) -> None:
        men, t = self.men, self.t
        for b, d in list(self.take.items()):
            bm, dm = men[b], men[d]
            if bm.on or t < bm.cool or (b, d) in self.beaten or (b == "LG" and self.run_call == "gap" and not self.pulled):
                continue
            if hypot(bm.x - dm.x, bm.y - dm.y) >= ENGAGE or len(dm.on) >= 2:
                continue
            if (d in (*self.backers, *SAFETIES) or b in RECEIVERS) and not dm.on:  # a block on the move can miss
                p = 1 / (1 + exp(-(1.2 + bm.strength - dm.strength)))
                k = self.misses.get(b, 0)
                fresh = RETRY and k and b not in RECEIVERS
                die = self.dice["whiff_more"][b][min(k - 1, 7)] if fresh else self.dice["whiff"][b]
                if die > p:
                    self.misses[b] = k + 1
                    bm.cool = t + 1.0
                    continue
            if d == self.climb.get(b) and b not in self.counted and not dm.on:
                self.counted.add(b)
                self.climb_depth.append(dm.y)
            bm.on.append(d)
            dm.on.append(b)
            self.was_blocked.add(d)
            self.since[b] = t

        for d, dm in men.items():  # beating a block
            if dm.offense or not dm.on:
                continue
            if t - min(self.since[b] for b in dm.on) < MIN_HOLD - 1e-9:
                continue
            off = sum(men[b].strength for b in dm.on) / len(dm.on)
            rate = (LB_BEAT if dm.role == "lb" else BEAT_RATE) * exp(0.8 * (dm.strength - off)) * (0.35 if len(dm.on) > 1 else 1.0)
            back = men["RB"]
            if COME_OFF and back.y > 0 and hypot(back.x - dm.x, back.y - dm.y) <= OFF_REACH:
                rate = OFF_RATE * exp(0.8 * (dm.strength - off)) * (0.35 if len(dm.on) > 1 else 1.0)
            self.cum[d] += rate * DT
            if self.cum[d] >= self.dice["shed"][d][self.sheds[d]]:
                for b in list(dm.on):
                    self.beaten.add((b, d))
                    self.release(b)
                    men[b].cool = t + 0.7
                self.sheds_log.append((round(t, 2), d))
                dm.cool = 0.0
                self.cum[d], self.sheds[d] = 0.0, min(self.sheds[d] + 1, 7)

        for b, lb in list(self.climb.items()):  # leaving a double team
            d = self.take[b]
            if d == lb or b in self.climbed:  # one climb each
                continue
            partner = any(o != b for o in men[d].on)
            if CLIMB:
                shoved = b in self.since and men[b].on and t - self.since[b] >= SHOVE - 1e-9
                there = hypot(men[lb].x - men[b].x, men[lb].y - men[b].y) < ARRIVE or men[lb].y - men[b].y < LEVEL
                go = t >= LATEST - 1e-9 or (shoved and partner and there)
            else:
                near = hypot(men[lb].x - men[d].x, men[lb].y - men[d].y) < 3.5 or men[lb].y < 3.0
                held = b in self.since and men[b].on and t - self.since[b] >= 0.5
                go = t >= 1.4 or (held and near and partner)
            if go:
                self.release(b)
                self.take[b] = lb
                self.climbed.add(b)

        back = men["RB"]
        for b in (*LINEMEN, "TE", *SPARES):  # a free blocker takes the nearest free defender ahead of the back
            if b not in men:
                continue
            bm = men[b]
            if bm.on or (b == "LG" and self.run_call == "gap" and not self.pulled):
                continue
            d = self.take.get(b)
            if d and (b, d) not in self.beaten and not (len(men[d].on) >= 1 and b not in self.climb and t > 1.4):
                continue
            free = [
                (hypot(m.x - bm.x, m.y - bm.y), n) for n, m in men.items()
                if not m.offense and not m.on and m.y > back.y and (b, n) not in self.beaten
                and (t < T_HANDOFF or m.y >= DEEPEST)
            ]
            if free and min(free)[0] < 6.0:
                self.take[b] = min(free)[1]

    # ---- what each man wants ----
    def _clear(self, dm: Man, x: float, y: float, skip: str) -> bool:
        """No body within 0.4 yd of his line of sight to (x, y)."""
        lx, ly = x - dm.x, y - dm.y
        length2 = lx * lx + ly * ly + 1e-9
        for o in self.men.values():
            if o is dm or o.name in (skip, "QB") or o.name in dm.on:
                continue
            along = ((o.x - dm.x) * lx + (o.y - dm.y) * ly) / length2
            if 0.05 < along < 0.95 and hypot(o.x - dm.x - along * lx, o.y - dm.y - along * ly) < 0.4:
                return False
        return True

    def _sees_back(self, dm: Man) -> tuple:
        back = self.men["RB"]
        free = SEES_FREE and self.t >= T_HANDOFF and not dm.on and (dm.name in FRONT or dm.name in self.backers)
        if not free and not self._clear(dm, back.x, back.y, "RB"):
            self.blind.add(dm.name)
            return self.lost.get(dm.name, (0.0, -4.5, 0.0, 0.0))
        self.blind.discard(dm.name)
        self.lost[dm.name] = (back.x, back.y, back.vx, back.vy)
        return self.lost[dm.name]

    def _flow_step(self, dm: Man, close: float = CLOSE, floor: float = 1.0) -> tuple:
        """Step with the linemen he can see and close slowly: no sight of the back needed."""
        seen = [self.men[k].vx for k in LINEMEN if self._clear(dm, self.men[k].x, self.men[k].y, k)]
        vx = sum(seen) / len(seen) if seen else 0.0
        vy = -close if dm.y > floor else 0.0
        dm.goal = (dm.x + vx, max(dm.y - close, floor))
        return vx, vy

    def _defense(self, n: str) -> tuple:
        dm, t = self.men[n], self.t
        bx, by, bvx, bvy = self._sees_back(dm)
        dist = hypot(bx - dm.x, by - dm.y)
        chase = intercept(dm, bx, by, bvx, bvy)
        free = EXTRA and n not in self.assigned and (n in FRONT or n in self.backers)
        if free and t < T_HANDOFF + WAIT - 1e-9:  # the keep or the cutback might be his: he stands
            dm.goal = (dm.x, dm.y)
            return 0.0, 0.0
        if dm.role in ("edge", "interior"):
            if n in self.unblocked_snap and not free:  # the kicked end stays home until the back is near
                back = self.men["RB"]
                if hypot(back.x - dm.x, back.y - dm.y) > 4.0 and back.y < 0:
                    dm.goal = (FRONT[n][0] - 1.0, -0.5)
                    return _toward(dm, *dm.goal, 0.6 * dm.top)
            if t < 0.6:  # get off the ball into his gap
                x0 = FRONT[n][0]
                dm.goal = (x0, -1.0)
                return _toward(dm, x0, -1.0, 0.6 * dm.top, stop=False)
            dm.goal = chase
            return _toward(dm, *chase, dm.top, stop=False)
        if dm.role == "corner":
            return self._corner(dm)
        if n in SAFETIES:
            return self._safety(dm, bx, by, bvx)
        blind = n in self.blind
        if blind:
            self.dark[n] = None
        elif n in self.dark and self.dark[n] is None:
            self.dark[n] = t
        early = EARLY and dm.role == "lb"
        if t < self.dice["read"][n] - (FIRST_MOVE if early else 0.0):  # read: a slow step
            dm.goal = (dm.x, dm.y)
            return 0.0, -0.5
        if early and t < T_HANDOFF:  # downhill on the linemen's first move, ball or no ball
            v = self._flow_step(dm, EARLY_SPEED, EARLY_FLOOR)
            if not EYES or blind:
                return v
            flow = [m.vx for k, m in self.men.items() if k in LINEMEN and not (k == "LG" and self.run_call == "gap")]
            gx = bx + 0.4 * bvx + 0.6 * sum(flow) / len(flow)
            vx = max(-EYE_SPEED, min(EYE_SPEED, EYE_GAIN * (gx - dm.x)))
            dm.goal = (dm.x + vx, dm.goal[1])
            return vx, v[1]
        if blind or (n in self.dark and t - self.dark[n] < REACT - 1e-9):
            if BLIND == "hold":
                dm.goal = (dm.x, dm.y)
                return 0.0, 0.0
            return self._flow_step(dm, EARLY_SPEED, EARLY_FLOOR) if early else self._flow_step(dm)
        self.dark.pop(n, None)
        if dist < 6.0 or by > 0.0:
            dm.goal = chase
            return _toward(dm, *chase, dm.top, stop=False)
        flow = [m.vx for k, m in self.men.items() if k in LINEMEN and not (k == "LG" and self.run_call == "gap")]
        dm.goal = (bx + 0.4 * bvx + 0.6 * sum(flow) / len(flow), 1.0)
        return _toward(dm, *dm.goal, 0.75 * dm.top)

    def _last(self) -> str | None:
        """The deepest free defender ahead of the back, kept until another is well deeper."""
        back, t = self.men["RB"], self.t
        able = {n: m.y for n, m in self.men.items() if not m.offense and not m.on and t >= m.cool and m.y > back.y}
        if not able:
            self.last = None
            return None
        deep = max(able, key=able.get)
        if self.last not in able or able[deep] > able[self.last] + DEEPER:
            self.last = deep
        return self.last

    def _last_man(self, n: str) -> tuple | None:
        """Square to the back and in control; None once it is time to go and get him."""
        dm, back = self.men[n], self.men["RB"]
        near = hypot(back.x - dm.x, back.y - dm.y)
        if near <= ATTACK or (near <= HELP_REACH and any(
            not m.offense and not m.on and k != n and hypot(back.x - m.x, back.y - m.y) <= HELP
            for k, m in self.men.items()
        )):
            return None
        x, y = back.x + 0.3 * back.vx, back.y + CUSHION
        if back.y < 0:
            y = max(y, LAST_FLOOR)
        dm.goal = (max(-26.0, min(26.0, x)), y)
        vx, vy = back.vx + 2.0 * (dm.goal[0] - dm.x), back.vy + 2.0 * (y - dm.y)
        cap = CONTROL * dm.top
        k = min(1.0, cap / (hypot(vx, vy) + 1e-9))
        return vx * k, vy * k

    def _far_cut(self, n: str) -> tuple | None:
        dm, back = self.men[n], self.men["RB"]
        if dm.role != "corner" or back.y <= 0 or hypot(back.x - dm.x, back.y - dm.y) <= FAR_NEAR:
            return None
        other = [m for k, m in self.men.items() if k != n and m.role == "corner" and not m.offense]
        if any(abs(m.x - back.x) > abs(dm.x - back.x) for m in other):
            return None
        dm.goal = (max(-26.0, min(26.0, back.x + back.vx)), back.y + FAR_AHEAD)
        return _toward(dm, *dm.goal, dm.top, stop=False)

    def _corner(self, dm: Man) -> tuple:
        """Read late, set the edge outside the back, then tackle from outside in."""
        back, t = self.men["RB"], self.t
        if t < self.dice["read"][dm.name] + CORNER_LATE:
            dm.goal = (dm.x, dm.y + 3.0)
            return 0.0, 1.0
        side = 1.0 if self.home[dm.name] > 0 else -1.0
        d = hypot(back.x - dm.x, back.y - dm.y)
        if back.y < 0 and d > 5.0:
            dm.goal = (side * max(side * back.x + EDGE_OUT, EDGE_MIN), 1.0)
            return _toward(dm, *dm.goal, 0.75 * dm.top)
        gx, gy = intercept(dm, back.x, back.y, back.vx, back.vy)
        if d > 2.5:
            gx += 1.5 * side
        dm.goal = (max(-26.0, min(26.0, gx)), gy)
        return _toward(dm, *dm.goal, dm.top, stop=False)

    def _broke(self) -> bool:
        """Past the line with no unblocked, recovered man of the front seven downfield; it stays so."""
        back, t = self.men["RB"], self.t
        if not self.broke_free and back.y > 0:
            self.broke_free = not any(
                (n in FRONT or n in self.backers) and not m.offense and not m.on and t >= m.cool and m.y > back.y
                for n, m in self.men.items()
            )
        return self.broke_free

    def _creep(self, dm: Man) -> tuple | None:
        """Under control to his spot off the ball; None once it is time to go."""
        back = self.men["RB"]
        if self.broke_free or hypot(back.x - dm.x, back.y - dm.y) <= ATTACK:
            return None
        x, cushion = back.x, CUSHION_ONE
        if "S2" in self.men:
            side = 1.0 if self.home[dm.name] > 0 else -1.0
            x += SPLIT * side
            cushion = CUSHION_PLAY if side == (1.0 if back.x >= 0 else -1.0) else CUSHION_BACK
        y = back.y + cushion
        if back.y < 0:
            y = max(y, SAFE_DEPTH)
        dm.goal = (max(-26.0, min(26.0, x)), y)
        return _toward(dm, *dm.goal, CONTROL * dm.top)

    def _safety(self, dm: Man, bx: float, by: float, bvx: float) -> tuple:
        """Stay over the top, then run to where the back will be."""
        back, t = self.men["RB"], self.t
        two = "S2" in self.men
        side = 1.0 if self.home[dm.name] > 0 else -1.0
        if CREEP and t >= T_HANDOFF and (v := self._creep(dm)) is not None:
            return v
        if t >= T_HANDOFF:  # from deep he always sees the ball
            gx, gy = intercept(dm, back.x, back.y, back.vx, back.vy, most=1.5)
            if back.y < 0:
                alley = not two or side == (1.0 if back.x >= 0 else -1.0)
                gy = max(gy, SAFE_DEPTH if LAST_LINE else 4.0 if alley else 8.0)
            near = hypot(back.x - dm.x, back.y - dm.y) < 6.0 or back.y > 0.0
            dm.goal = (max(-26.0, min(26.0, gx)), gy)
            hold = LAST_LINE and back.y < 0  # waiting: he pulls up on his spot
            return _toward(dm, *dm.goal, dm.top if near else 0.75 * dm.top, stop=hold)
        if t < 0.6:
            dm.goal = (dm.x, dm.y)
            return 0.0, 0.0
        dm.goal = (bx + (5.0 * side if two else 0.0), max(by + 7.0, SAFE_DEPTH if LAST_LINE else 8.0))
        return (bvx + 2.0 * (dm.goal[0] - dm.x), 2.0 * (dm.goal[1] - dm.y))

    def _blocker(self, n: str) -> tuple:
        bm, t = self.men[n], self.t
        if n == "LG" and self.run_call == "gap" and not self.pulled:  # behind the line, then out
            if bm.x >= 1.5:
                self.pulled = True
            else:
                bm.goal = (3.0, -1.5)
                return _toward(bm, 3.0, -1.5, bm.top, stop=False)
        if n in RECEIVERS and t < RELEASE:  # off the line before he blocks
            bm.goal = (bm.x, bm.y + 3.0)
            return 0.0, 0.6 * bm.top
        floor = DEEPEST if t >= T_HANDOFF else -9.0
        d = self.take.get(n)
        if d is None or (n, d) in self.beaten:
            bm.goal = (bm.x, bm.y + 3.0)
            return 0.0, 0.5 * bm.top
        dm = self.men[d]
        if n == "LG" and self.run_call == "gap":  # the kick-out: meet the end, from inside
            gx, gy = intercept(bm, dm.x - 0.4, dm.y, dm.vx, dm.vy)
            gy = max(gy, floor)
            bm.goal = (gx, gy)
            return _toward(bm, gx, gy, bm.top, stop=False)
        side = 1.0 if self.aim > dm.x else -1.0
        gx = dm.x + 0.2 * dm.vx + 0.4 * side
        gy = max(dm.y + 0.2 * dm.vy - 0.2, -0.3 if t < 0.6 else floor)
        bm.goal = (gx, gy)
        v = _toward(bm, gx, gy, bm.top, stop=False)
        return v if t < T_HANDOFF else _round_bodies(bm, v, self.men, d)

    def _engaged(self, d: str, want: dict) -> None:
        """A held defender and whoever has him move together."""
        dm = self.men[d]
        blockers = [self.men[b] for b in dm.on]
        off = sum(b.strength for b in blockers) / len(blockers)
        vy = PUSH + 0.6 * (off - dm.strength) + (0.8 if len(blockers) > 1 else 0.0)
        vy = min(max(vy, -1.0), 2.5)
        toward = 1.0 if self.men["RB"].x > dm.x else -1.0
        guarded = any((b.x - dm.x) * toward > 0.15 for b in blockers)
        vx = toward * (0.35 if guarded else 0.7)
        want[d] = (vx, vy)
        side = 1.0 if self.aim > dm.x else -1.0
        if dm.on[0] == "LG" and self.run_call == "gap":
            side = -side
        for k, bm in enumerate(blockers):
            ox = side * 0.5 * (1 if k == 0 else -1)
            h = hypot(ox, 1.0)
            gx, gy = dm.x + ox / h * HOLD, dm.y - 1.0 / h * HOLD
            want[bm.name] = (vx + 4 * (gx - bm.x), vy + 4 * (gy - bm.y))
            bm.goal = dm.goal if not bm.goal else bm.goal

    def wants(self, back_want: tuple) -> dict:
        men, want = self.men, {}
        if CREEP and self.t >= T_HANDOFF:
            self._broke()
        last = self._last() if LAST_MAN and self.t >= T_HANDOFF else None
        for n, m in men.items():
            if n == "RB":
                want[n] = back_want
            elif n == "QB":
                want[n] = _toward(m, 0.0, -4.8, 6.0) if self.t < T_HANDOFF else _toward(m, -3.0, -5.0, 3.0)
            elif m.on:
                continue
            elif m.offense:
                want[n] = self._blocker(n)
            else:
                v = None
                if self.t >= T_HANDOFF:
                    if LAST_MAN and n == last:
                        v = self._last_man(n)
                    if v is None and FAR_CUT:
                        v = self._far_cut(n)
                if v is None:
                    v = self._defense(n)
                if self.t >= T_HANDOFF:
                    v = _round_bodies(m, v, men, "RB", 3.0, ROUND_WIDE)
                elif self.t >= 0.6:
                    v = _round_bodies(m, v, men, "RB")
                want[n] = v
        for n, m in men.items():
            if not m.offense and m.on:
                self._engaged(n, want)
        return want

    # ---- movement and bodies ----
    def move(self, want: dict) -> None:
        men = self.men
        new = {}
        for n, m in men.items():
            wx, wy = want[n]
            dvx, dvy = wx - m.vx, wy - m.vy
            speeding = dvx * m.vx + dvy * m.vy >= 0 and wx * wx + wy * wy > m.vx**2 + m.vy**2
            limit = (JOLT if m.on else m.top / TAU if speeding else BRAKE) * DT
            k = min(1.0, limit / (hypot(dvx, dvy) + 1e-9))
            new[n] = [m.vx + dvx * k, m.vy + dvy * k]
        bodies = [m for m in men.values() if m.name != "QB"]
        near = []
        for i, a in enumerate(bodies):
            for b in bodies[i + 1 :]:
                dx, dy = b.x - a.x, b.y - a.y
                if abs(dx) < 2.5 and abs(dy) < 2.5 and b.name not in a.on:
                    d = hypot(dx, dy) + 1e-9
                    # the back and a free tackler are meant to meet: stop them overlapping, no braking
                    pair = (a, b) if a.name == "RB" else (b, a)
                    meet = pair[0].name == "RB" and not pair[1].offense and not pair[1].on
                    near.append((a.name, b.name, dx / d, dy / d, d - BODY, meet))
        for _ in range(3):
            for i, j, nx, ny, room, meet in near:
                if room <= 0:
                    allow = room * 3.0
                else:
                    allow = room / DT if meet else sqrt(2 * APPROACH * room)
                over = (new[i][0] - new[j][0]) * nx + (new[i][1] - new[j][1]) * ny - allow
                if over <= 0:
                    continue
                ti = max(new[i][0] * nx + new[i][1] * ny, 0.0)  # the man charging is the one stopped
                tj = max(-(new[j][0] * nx + new[j][1] * ny), 0.0)
                share = (ti + 1e-3) / (ti + tj + 2e-3)
                new[i][0] -= nx * over * share
                new[i][1] -= ny * over * share
                new[j][0] += nx * over * (1 - share)
                new[j][1] += ny * over * (1 - share)
        for n, m in men.items():
            vx, vy = new[n]
            dvx, dvy = vx - m.vx, vy - m.vy
            k = min(1.0, JOLT * DT / (hypot(dvx, dvy) + 1e-9))
            vx, vy = m.vx + dvx * k, m.vy + dvy * k
            k = min(1.0, m.top / (hypot(vx, vy) + 1e-9))
            vx, vy = vx * k, vy * k
            m.x += (m.vx + vx) * DT / 2
            m.y += (m.vy + vy) * DT / 2
            m.vx, m.vy = vx, vy

    # ---- the tackle ----
    def tackle(self) -> None:
        men, back = self.men, self.men["RB"]
        if self.t < T_HANDOFF:
            return
        close = sorted(
            (hypot(m.x - back.x, m.y - back.y), n) for n, m in men.items() if not m.offense
        )
        for d, n in close:
            m = men[n]
            held = bool(m.on)
            before = self.gap_to_back.get(n)
            self.gap_to_back[n] = d
            if not held and self.dice["miss"][n] < MISS_P:  # wrong gap or bad angle: he is not in this play
                continue
            passing = before is not None and d > before and 1.0 <= d < LUNGE_REACH
            if passing and not held and self.t >= m.cool and all(n != who for _, who in self.lunges):
                self._hit(n)
                if self.dice["tackle"][n][7] < LUNGE_P:
                    ahead = NO_HEAD_ON_FALL and m.y > back.y
                    self.end, self.yards = f"tackle:{n}", back.y + (0.0 if ahead else 1.0)
                    return
                self.lunges.append((round(self.t, 2), n))
                m.cool = self.t + LUNGE_MISS
                m.vx *= 0.3
                m.vy *= 0.3
                continue
            if d >= (0.9 if held else 1.0) or self.t < m.cool:
                continue
            self._hit(n)
            if held:
                p = 0.8
            else:
                heading = back.speed + 1e-9
                facing = ((m.x - back.x) * back.vx + (m.y - back.y) * back.vy) / (heading * (d + 1e-9))
                p = TACKLE_P + (0.2 if facing < 0.5 else 0.0)
                if any(o != n and od < 1.5 and not men[o].on for od, o in close):
                    p -= 0.15
            k = min(self.tries[n], 7)
            self.tries[n] += 1
            square = self.shoulder and not held
            if square:
                p = 0.15
            if SPEED_BREAKS and not square:
                p *= min(1.0, back.speed / back.top)
            if self.dice["tackle"][n][k] < p:
                back.vx *= 0.55
                back.vy *= 0.55
                m.vx *= 0.5
                m.vy *= 0.5
                m.cool = self.t + 1.0
                self.broken.append((round(self.t, 2), n, held))
            else:
                self.end = f"tackle:{n}"
                fall = 2.0 + 2.0 * min(back.speed / back.top, 1.0) if square else FALL * back.speed / back.top
                if NO_HEAD_ON_FALL and not square and m.y > back.y:
                    fall = 0.0
                self.yards = back.y + fall
                return

    def _hit(self, n: str) -> None:
        """Note the first tackle try or lunge, and how that defender got there."""
        if self.first_hit is None:
            how = (
                "still blocked" if self.men[n].on
                else "beat a block" if any(d == n for _, d in self.sheds_log)
                else "left by his blocker" if n in self.was_blocked
                else "never blocked"
            )
            self.first_hit = (self.men["RB"].y, n, how)

    def step(self, back_want: tuple) -> None:
        self._blocks()
        self.move(self.wants(back_want))
        self.t = round(self.t + DT, 2)
        back = self.men["RB"]
        if self.line_time is None and back.y >= 0:
            self.line_time, self.line_x = self.t, back.x
        if REAL_FINISH and self.t >= T_HANDOFF and back.y >= HAND_AT:
            self.end, self.yards = "drawn", real_gain(self.dice["finish"])
            return
        self.tackle()
        if not self.end:
            if back.y >= 30:
                self.end, self.yards = "gone", 30.0
            elif abs(back.x) > 26:
                self.end, self.yards = "out of bounds", back.y
            elif self.t >= T_MAX:
                self.end, self.yards = "time", back.y
