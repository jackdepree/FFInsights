"""Version 4 (RULES_V4.md): five receivers against seven coverage defenders, no pass rush, many plays
at once. Yards and seconds; the line of scrimmage is y = 0, the ball is at x = 0.

Receivers run their routes whatever the defence does (bar a jam), so their paths are worked out
first. The defenders move step by step, the quarterback reads at his clock, the ball flies, and every
defender near it has a die. All dice are drawn up front: change one thing and the luck stays.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sim import ATTACH, FIXED, HOLE, KNOBS, LANE, _accelerate, _cap, _len, _position

F = np.float32
DT = 0.05
STEPS = 220  # 11 s
WIDE = 26.0
FIELD = 26.65  # a ball past this is out of bounds
MEN = ("X", "H", "Y", "Z", "B")
START = np.array([(-19, 0), (-10, -0.5), (5, 0), (19, -0.5), (1.5, -6)], F)
DEF = ("CB1", "NB", "SS", "CB2", "LB", "FS", "LB2")  # the first five take MEN in Cover 1

# route: waypoints (yd inward, yd upfield, share of top speed there) from where they line up
ROUTES = {
    "hitch": ([(0, 7, 0.2), (0.3, 5.5, 0.0)], True),
    "out": ([(0, 3.5, 0.45), (-8, 3.8, 0.0)], True),
    "slant": ([(0, 3.5, 0.75), (4.5, 8.0, 0.0)], True),  # sits in the window
    "drag": ([(0, 2.5, 0.7), (30, 4.0, 1.0)], False),
    "in": ([(0, 11.5, 0.5), (25, 12.0, 1.0)], False),
    "deepout": ([(0, 11.5, 0.5), (-9, 12.0, 0.0)], True),
    "go": ([(0, 70, 1.0)], False),
    "post": ([(0, 11, 0.7), (20, 45, 1.0)], False),
    "corner": ([(0, 11, 0.6), (-12, 27, 1.0)], False),
    "swing": ([(-6, 1.0, 0.8), (-12, 4.0, 1.0)], False),
    "angle": ([(-3, 4.0, 0.5), (3, 8.5, 0.0)], True),
}
NAMES = tuple(ROUTES)
READY = dict(go=1.8, swing=1.0)  # s; other routes are ready at their first break
# name: routes for X, H, Y, Z, B and the order the quarterback reads them. Judgments.
CONCEPTS = {
    "slant-flat": (("slant", "out", "hitch", "slant", "swing"), "XHZYB"),
    "mesh": (("corner", "drag", "drag", "post", "swing"), "HYZXB"),
    "stick": (("hitch", "out", "hitch", "hitch", "angle"), "YHXZB"),
    "four verticals": (("go", "post", "in", "go", "angle"), "HYXZB"),
    "flood": (("go", "deepout", "drag", "go", "swing"), "XHYZB"),
    "dagger": (("in", "go", "drag", "deepout", "swing"), "HXZYB"),
    "smash": (("hitch", "corner", "out", "in", "swing"), "HYZXB"),
}
READ = dict(open=2.0, sd=0.5, early=0.3, far=40.0)  # yd of room, its noise, s before the break he'll throw
ZONE_DEEP = {0: -17.0, 5: 0.0, 3: 17.0}  # defender: the middle of his third
ZONE_UNDER = {1: (-13.0, 7.0), 6: (-4.5, 8.0), 4: (4.5, 8.0), 2: (13.0, 7.0)}
ZONE = dict(reach=8.0, lean=0.8, roam=7.0, deep_floor=12.0, over=3.0, pace=0.75)
LB_TOP = HOLE["top"]
# RULES_V41.md: the four switches, read only when they are on
TOP = dict(over=3.0, ahead=1.0, turn=6.0, start=9.0, gain=2.5)
END = dict(after=2.0, back=0.35, away=3.0)
LEAN = dict(ahead=0.6, closing=4.0)
ALL = frozenset({"top", "end", "miss", "lean"})
# RULES_V42.md: four more switches
CHOICE = dict(gap=0.3, room=2.0)
TURN = dict(side=5.5**2 / 3.0, at=1.5)  # yd/s^2 sideways, above this speed
V42 = frozenset({"top", "miss", "lean", "sit", "read", "check", "turn"})
# RULES_V43.md: four switches for what the CEO saw
V43 = V42 | {"mirror", "rally", "cut", "pick"}  # "qb" (the path test) failed and is off
CUT = ((0.0, 45.0, 90.0, 180.0), (1.0, 0.70, 0.47, 0.20))  # degrees turned, share of top kept
QB = dict(close=0.5, far=5.0, path=(0.25, 0.5, 0.75))


def draws(n: int, seed: int) -> dict:
    g = np.random.default_rng([seed, 41])
    u = lambda *shape: g.random((n, *shape)).astype(F)  # noqa: E731
    z = lambda *shape: g.standard_normal((n, *shape)).astype(F)  # noqa: E731
    return dict(
        u_concept=u(), u_clock=u(), u_side=u(), u_drop=u(), u_pick=u(),
        u_press=u(4), u_jam=u(4), u_read=u(5), u_play=u(7), u_lane=u(7),
        z_cush=z(4), z_depth=z(5), z_open=z(5), z_x=z(), z_y=z(),
    )  # fmt: skip


def mix_weights(mix: dict) -> np.ndarray:
    """How often each combination is called: the mix of routes run nearest the real mix targeted."""
    a = np.array([[c[0].count(r) / 5 for c in CONCEPTS.values()] for r in NAMES])
    b = np.array([mix[r] for r in NAMES])
    w = np.full(len(CONCEPTS), 1 / len(CONCEPTS))
    for _ in range(20000):  # least squares, every combination at 3% or more, summing to 1
        w = np.maximum(w - 0.3 * a.T @ (a @ w - b), 0.03)
        w /= w.sum()
    return w


def inputs() -> dict:
    t = json.loads((Path(__file__).parent / "real_v4.json").read_text())
    t["weights"] = mix_weights(t["mix"]).tolist()
    later = Path(__file__).parent / "real_v41.json"
    if later.exists():
        v = json.loads(later.read_text())
        t["times41"] = v["times"]
    need = Path(__file__).parent / "need_v42.json"
    if need.exists():
        v = json.loads(need.read_text())
        t["need"], t["miss42"] = v["g"], v["miss"]
    later = Path(__file__).parent / "need_v43.json"
    if later.exists():
        v = json.loads(later.read_text())
        t["need43"], t["miss43"] = v["g"], v["miss"]
    fit = Path(__file__).parent / "miss_v41.json"
    if fit.exists():
        t["miss"] = json.loads(fit.read_text())
    return t


def tracks(
    route: np.ndarray,
    start: np.ndarray,
    inward: np.ndarray,
    deeper: np.ndarray,
    end: bool = False,
    sit: bool = False,
):
    """Each receiver's path, (STEPS + 1, n, 5, 2), and when he made his first break."""
    n = len(route)
    k = max(len(w) for w, _ in ROUTES.values())
    way = np.zeros((len(NAMES), k, 3), F)
    last = np.zeros(len(NAMES), int)
    stops = np.array([ROUTES[r][1] for r in NAMES])
    for i, r in enumerate(NAMES):
        w = ROUTES[r][0]
        if not ROUTES[r][1]:  # still running at the end: put the last point far down the same line
            a, b = np.array(w[-2] if len(w) > 1 else (0, 0, 0)), np.array(w[-1])
            w = [*w[:-1], (*(b[:2] + 4 * (b[:2] - a[:2])), b[2])]
        way[i] = w + [w[-1]] * (k - len(w))
        last[i] = len(w) - 1
    r = route.ravel()
    wp = way[r].copy()
    wp[:, :, 0] *= inward.ravel()[:, None]
    wp[:, :-1, 1] += np.where(last[r] > 0, deeper.ravel(), 0)[:, None].astype(F)
    base = start.reshape(-1, 2)
    wp[:, :, :2] += base[:, None]
    pos, vel = base.copy(), np.zeros_like(base)
    at = np.zeros(len(r), int)
    t_break = np.full(len(r), np.inf, F)
    top = np.full(len(r), FIXED["top"], F)
    burst, brake = np.full(len(r), FIXED["burst"], F), np.full(len(r), FIXED["brake"], F)
    rows = np.arange(len(r))
    set_ready = np.full(len(r), np.inf, F)
    for name, sec in READY.items():
        set_ready[r == NAMES.index(name)] = sec
    path = np.zeros((STEPS + 1, len(r), 2), F)
    path[0] = pos
    for s in range(1, STEPS + 1):
        target = wp[rows, at, :2]
        to = target - pos
        dist = _len(to)
        reached = (dist < 0.6) & (at < last[r])
        t_break = np.where(reached & (at == 0), (s - 1) * DT, t_break).astype(F)
        at = at + reached
        share = wp[rows, at, 2]
        to = wp[rows, at, :2] - pos
        dist = _len(to)
        vb = share * top
        speed = np.minimum(top, np.sqrt(vb**2 + 2 * brake * dist))
        final = (at == last[r]) & stops[r]
        speed = np.where(final, np.minimum(speed, np.sqrt(2 * brake * 0.5 * dist)), speed)
        want = to / (dist[:, None] + 1e-6) * speed[:, None]
        want[np.abs(pos[:, 0] + want[:, 0] * 0.2) > WIDE, 0] = 0
        if end or sit:  # finished: he works back toward the quarterback
            since = s * DT - np.where(np.isfinite(set_ready), set_ready, t_break)
            home = np.array((0.0, -7.0), F) - pos
            home = home / (_len(home)[:, None] + 1e-6) * (END["back"] * top)[:, None]
            done_ = (since > END["after"]) & (stops[r] | (not sit))  # sit: only if it stops
            want = np.where(done_[:, None], home, want)
        new = _accelerate(vel, want.astype(F), burst, brake, DT).astype(F)
        pos = pos + (vel + new) * F(DT / 2)
        vel = new
        out = np.abs(pos[:, 0]) > WIDE  # he runs up the sideline rather than over it
        pos[out, 0] = np.clip(pos[out, 0], -WIDE, WIDE)
        vel[out, 0] = 0
        path[s] = pos
    ready = t_break.reshape(n, 5)
    for name, s in READY.items():
        ready = np.where(route == NAMES.index(name), s, ready)
    return path.reshape(STEPS + 1, n, 5, 2), ready.astype(F)


def at_time(path: np.ndarray, t: np.ndarray) -> np.ndarray:
    """``path`` (T, n, m, 2) read at times ``t`` (n, m), between steps."""
    x = np.clip(t / DT, 0, STEPS - 1e-3)
    lo = x.astype(int)
    w = (x - lo)[..., None].astype(F)
    n, m = t.shape
    i, j = np.arange(n)[:, None], np.arange(m)[None]
    return path[lo, i, j] * (1 - w) + path[lo + 1, i, j] * w


def _turn(vel: np.ndarray, new: np.ndarray) -> np.ndarray:
    """A man at speed can turn only so hard: cap the change across his heading."""
    speed = _len(vel)
    head = vel / (speed[..., None] + 1e-9)
    dv = new - vel
    along = (dv * head).sum(-1, keepdims=True) * head
    across = dv - along
    held = vel + along + _cap(across, F(TURN["side"] * DT))
    return np.where((speed > TURN["at"])[..., None], held, new).astype(F)


def _cut(vel, want, new, top, brake) -> np.ndarray:
    """A hard change of direction is paid for in speed: slow along your heading, then turn."""
    speed, aim = _len(vel), _len(want)
    cos = (vel * want).sum(-1) / (speed * aim + 1e-9)
    angle = np.degrees(np.arccos(np.clip(cos, -1, 1)))
    keep = np.interp(angle, CUT[0], CUT[1]) * top
    slow = (angle > 20) & (speed > keep) & (aim > 0.5)
    planted = vel * np.maximum(1 - brake * DT / (speed + 1e-9), 0)[..., None]
    return np.where(slow[..., None], planted, new).astype(F)


def clearance(qb, aim, flight, pd, vd, top, react) -> np.ndarray:
    """Yards to spare for each receiver, (n, 5): how far short of the ball's path the best placed
    defender falls, where the ball is low enough to reach."""
    there = pd + vd * F(react)
    low = np.full(aim.shape[:2], np.inf, F)
    for part in QB["path"]:
        point = qb[:, None] + (aim - qb[:, None]) * F(part)  # short of the catch point
        height = LANE["hand"] + 0.5 * LANE["gravity"] * flight**2 * part * (1 - part)
        reach = FIXED["catch"] + QB["close"] * top[:, None] * np.maximum(part * flight - react, 0)[..., None]
        short = (_len(point[:, :, None] - there[:, None]) - reach).min(-1)
        low = np.where(height < LANE["high"], np.minimum(low, short), low)
    return low


def choose(clear, open_, order) -> np.ndarray:
    """Between open men: the first in his order, unless another is far more open. Claude's
    placeholder for the CEO's call (RULES_V43.md): swap this function."""
    rows = np.arange(len(order))
    first = order[rows, np.take_along_axis(open_, order, 1).argmax(1)]
    best = np.where(open_, clear, -np.inf).argmax(1)
    far = clear[rows, best] - clear[rows, first] > QB["far"]
    return np.where(far & open_.any(1), best, first)


def play(
    dr: dict,
    man: bool,
    data: dict,
    knobs: dict | None = None,
    *,
    concept: np.ndarray | None = None,
    t_throw: np.ndarray | None = None,
    qb: np.ndarray | tuple = (0.0, -7.0),
    record: bool = False,
    sw: frozenset = frozenset(),
    far: float | None = None,
) -> dict:
    """Play len(dr['u_clock']) passes in one coverage: Cover 1 (``man``) or Cover 3.

    For the join with the pocket: ``t_throw`` and ``qb`` can be given per play, and ``t_want`` (the
    clock) is always returned."""
    f, a = FIXED, ATTACH
    K = {**KNOBS, **(knobs or {})}
    mirror_sw, rally_sw, cut_sw, qb_sw = (k in sw for k in ("mirror", "rally", "cut", "qb"))
    pick_sw = qb_sw or "pick" in sw
    top_sw, end_sw, miss_sw, lean_sw = (k in sw for k in ("top", "end", "miss", "lean"))
    sit_sw, read_sw, check_sw, turn_sw = (k in sw for k in ("sit", "read", "check", "turn"))
    far = READ["far"] if far is None else far
    g_need = data.get("need", 0.0) if read_sw else 0.0
    spread = data["miss42"] if read_sw and "miss42" in data else data.get("miss")
    if pick_sw:
        g_need = data.get("need43", 0.0)
        spread = data.get("miss43", data.get("miss"))
    n = len(dr["u_clock"])
    rows = np.arange(n)
    qb = np.broadcast_to(np.asarray(qb, F), (n, 2))
    names = list(CONCEPTS)
    if concept is None:
        concept = np.searchsorted(np.cumsum(data["weights"]), dr["u_concept"])
        concept = np.minimum(concept, len(names) - 1)
    route = np.array([[NAMES.index(r) for r in CONCEPTS[c][0]] for c in names])[concept]
    order = np.array([[MEN.index(m) for m in CONCEPTS[c][1]] for c in names])[concept]

    start = np.repeat(START[None], n, 0).copy()
    start[:, 4, 0] *= np.where(dr["u_side"] < 0.5, -1, 1)
    inward = np.where(start[..., 0] > 0, -1.0, 1.0).astype(F)
    inward[:, 4] = np.where(start[:, 4, 0] > 0, -1, 1)  # for the back, "out" is his own side
    path, ready = tracks(route, start, inward, 0.6 * dr["z_depth"], end_sw, sit_sw)

    # the jam (press, Cover 1): the receiver gets going late
    cush = np.clip(data.get("cushion", 6.23) + f["cushion_sd"] * dr["z_cush"], 1.0, 10.0).astype(F)
    press = man & (dr["u_press"] < a["press"])
    cush = np.where(press, a["press_cush"], cush).astype(F)
    jam_good = press & (dr["u_jam"] < a["jam_good"])
    jam_poor = press & (dr["u_jam"] > 1 - a["jam_poor"])
    late = np.zeros((n, 5), F)
    late[:, :4] = np.where(jam_good, 0.33, np.where(press & ~jam_good & ~jam_poor, 0.1, 0))
    step_t = np.arange(STEPS + 1)[:, None, None] * F(DT)
    x = np.clip((step_t - late[None]) / DT, 0, STEPS - 1e-3)
    lo = x.astype(int)
    w_ = (x - lo)[..., None].astype(F)
    i, j = rows[None, :, None], np.arange(5)[None, None]
    path = path[lo, i, j] * (1 - w_) + path[lo + 1, i, j] * w_
    ready = ready + late
    vel = np.zeros_like(path)
    vel[1:] = (path[1:] - path[:-1]) / F(DT)

    # the clock
    times = np.asarray(data["times41" if end_sw or sit_sw else "times"], F)
    t_want = times[np.minimum((dr["u_clock"] * len(times)).astype(int), len(times) - 1)]
    t_want = np.clip(t_want, 0.8, 5.5).astype(F)
    T = t_want if t_throw is None else np.asarray(t_throw, F)

    # where the seven start
    pd = np.zeros((n, 7, 2), F)
    lev = inward[:, :5] * F(0.7)
    if man:
        pd[:, :4, 0] = start[:, :4, 0] + lev[:, :4]
        pd[:, :4, 1] = cush
        pd[:, 4] = np.stack([start[:, 4, 0] * (1.0 if mirror_sw else 1.5), np.full(n, 4.5)], -1)
        pd[:, 5] = (0.0, 13.0)
        pd[:, 6] = (0.0, 6.0)
    else:
        for k, x0 in ZONE_DEEP.items():
            pd[:, k] = (x0, 13.0 if k == 5 else TOP["start"] if top_sw else 7.0)
        for k, land in ZONE_UNDER.items():
            pd[:, k] = (land[0] * 0.85, 5.0)
    vd = np.zeros_like(pd)
    top = np.full((n, 7), f["top"], F)
    top[:, [4, 6]] = LB_TOP
    burst = np.where(top < f["top"], top / F(1.4), f["burst"]).astype(F)
    brake = np.full((n, 7), f["brake"], F)

    base = F(K["react"])
    good = dr["u_read"] < 0.25
    poor = dr["u_read"] > 0.75
    lag_break = np.where(good, base * 0.5, np.where(poor, base + K["bite"], base)).astype(F)
    turned = np.zeros((n, 5), bool)
    drove = np.zeros((n, 5), bool)
    hip = np.zeros(n, bool)
    looked = np.zeros(n, bool)

    thrown = np.zeros(n, bool)
    done = np.zeros(n, bool)
    target = np.zeros(n, int)
    t_arr = np.full(n, np.inf, F)
    ball = np.zeros((n, 2), F)
    room = np.zeros(n, F)
    adj = np.zeros((n, 2), F)
    lane = np.full((n, 7), 99, F)
    end_r = np.zeros((n, 2), F)
    end_d = np.zeros((n, 7, 2), F)
    frames = [] if record else None
    away = np.zeros(n, bool)
    turn_i = np.zeros(n, int)  # which man in the order he is on
    when = np.take_along_axis(np.minimum(ready, 6.0), order, 1)  # when he looks at each
    for j in range(1, 5):
        when[:, j] = np.maximum(when[:, j], when[:, j - 1] + CHOICE["gap"])

    for s in range(STEPS):
        t = F(s * DT)
        # ---- receivers now (the target leaves his route for the ball) ----
        pr = path[s].copy()
        ramp = np.clip((t - T - f["see_ball"]) / np.maximum(t_arr - T - f["see_ball"], 0.1), 0, 1)
        ramp = np.where(thrown, ramp, 0).astype(F)
        pr[rows, target] += adj * ramp[:, None]
        pr[..., 0] = np.clip(pr[..., 0], -FIELD, FIELD)

        # ---- the quarterback's read ----
        clock = ~thrown & (t >= T)
        looking = np.zeros(n, bool)
        if read_sw:
            looking = ~thrown & ~clock & (turn_i < 5) & (t >= when[rows, np.minimum(turn_i, 4)])
        if (clock | looking).any():
            aim_t = np.full((n, 5), t + 0.8, F)
            for _ in range(4):
                aim = at_time(path, aim_t)
                flight = _len(aim - qb[:, None]) / F(f["ball"])
                aim_t = (t + flight).astype(F)
            # what he can see: the room each man has as he looks, not where the ball will land
            open_ = _len(pr[:, :, None] - pd[:, None]).min(-1) + READ["sd"] * dr["z_open"]
            is_ready = t >= ready - (0 if pick_sw else READ["early"])
            in_arm = aim[..., 1] <= far  # he won't throw it further than that
            is_ready &= in_arm
            enough = open_ >= CHOICE["room"] + g_need * np.maximum(aim[..., 1], 0)
            seen_open = is_ready & ((open_ >= READ["open"]) & (enough | (not read_sw)))
            if qb_sw:  # and nobody who can get into the ball's path before it gets there
                seen_open &= clearance(qb, aim, aim_t - t, pd, vd, top, K["react"]) >= 0
            in_order = np.take_along_axis(seen_open, order, 1)
            first = order[rows, in_order.argmax(1)]
            score = np.where(is_ready, open_, open_ - 100 - 100 * ~in_arm)
            pick_to = np.where(in_order.any(1), first, score.argmax(1))
            none = ~in_order.any(1)
            now = clock
            if pick_sw:
                pick_to = choose(open_, seen_open, order)
                none = ~seen_open.any(1)
                take = looking & ~none
                turn_i = turn_i + (looking & ~take)
                short = np.where(is_ready, _len(aim - qb[:, None]), np.inf).argmin(1)
                pick_to = np.where(none, short, pick_to)
                now = clock | take
            elif read_sw:  # one man at a time; at the clock, the shortest throw
                on = order[rows, np.minimum(turn_i, 4)]
                take = looking & in_arm[rows, on] & enough[rows, on]
                turn_i = turn_i + (looking & ~take)
                short = _len(aim - qb[:, None]).argmin(1)
                pick_to = np.where(take, on, short)
                none = ~take & ~enough[rows, short]
                now = clock | take
            elif check_sw:
                short = _len(aim - qb[:, None]).argmin(1)
                pick_to = np.where(none, short, pick_to)
                none = none & ~enough[rows, short]
            target = np.where(now, pick_to, target)
            spot = aim[rows, pick_to]
            dist = _len(spot - qb)
            if miss_sw:  # the spread grows with the depth of the throw
                err = spread["a"] + spread["b"] * np.maximum(spot[:, 1], 0)
            else:
                err = K["err"] * (0.4 + 0.03 * dist)
            thrown_to = spot + np.stack([dr["z_x"], dr["z_y"]], -1) * err[:, None]
            ball = np.where(now[:, None], thrown_to, ball).astype(F)
            t_arr = np.where(now, aim_t[rows, pick_to], t_arr).astype(F)
            room = np.where(now, open_[rows, pick_to], room).astype(F)
            can = np.minimum(0.5 * f["burst"] * np.maximum(dist / f["ball"] - 0.3, 0) ** 2, 2.5)
            miss = thrown_to - spot
            adj = np.where(now[:, None], _cap(miss, can.astype(F)), adj).astype(F)
            if end_sw or check_sw:  # nobody open late in the play: over the sideline
                gone = clock & none if check_sw else now & (T >= END["away"]) & none
                ball = np.where(gone[:, None], np.array((30.0, 5.0), F), ball).astype(F)
                t_arr = np.where(gone, t + F(0.8), t_arr).astype(F)
                adj = np.where(gone[:, None], 0, adj).astype(F)
                away |= gone
            T = np.where(now & read_sw, t, T).astype(F)  # when it left his hand
            thrown = thrown | now

        # ---- the ball arrives ----
        arrive = thrown & ~done & (t >= t_arr)
        if arrive.any():
            end_r[arrive] = pr[rows, target][arrive]
            end_d[arrive] = pd[arrive]
            done |= arrive
        if record:
            frames.append(dict(t=float(t), r=pr.copy(), d=pd.copy(), done=done.copy()))
        if done.all():
            break

        sees = thrown & (t >= T + f["see_ball"] + base)
        left = np.maximum(t_arr - t, DT)[:, None, None]
        drive = _cap((ball[:, None] - pd) / left, top)
        if rally_sw:  # full speed at the ball, braking only to stop on it
            gap_b = ball[:, None] - pd
            far_b = _len(gap_b)
            drive = gap_b / (far_b[..., None] + 1e-6) * np.minimum(top, np.sqrt(2 * brake * far_b))[..., None]
            can_get = far_b <= top * left[..., 0] + f["catch"]

        # ---- what each defender sees of each receiver: a little late ----
        def seen(lag, s=s):  # lag (n, 5)
            tb = np.maximum(s * DT - lag, 0)
            return at_time(path, tb) + at_time(vel, tb) * np.minimum(lag, s * DT)[..., None]

        want = np.zeros_like(pd)
        cap = top.copy()
        if man:
            since = t - ready  # ready is the break (or, on a go and a swing, a set time)
            lag = np.where((since >= 0) & (since < 0.8), lag_break, base).astype(F)
            if t < a["beaten"][1]:
                lag[:, :4] += np.where(jam_poor, a["beaten"][0], 0).astype(F)
            tb = np.maximum(t - lag, 0)
            p_old, v_old = at_time(path, tb), at_time(vel, tb)
            mine = p_old + v_old * np.minimum(lag, t)[..., None]
            d5, vd5 = pd[:, :5], vd[:, :5]
            speed = _len(v_old)
            cut = (np.abs(v_old[..., 0]) > 0.6 * v_old[..., 1]) & (speed >= 1.0)
            drove |= cut | ((v_old[..., 1] < 1.0) & (t > 0.8))
            turned |= (d5[..., 1] - mine[..., 1] < a["flip"]) | drove
            hip_at = mine + np.stack(
                [np.sign(lev) * a["hip"][0], np.full((n, 5), a["hip"][1], F)], -1
            )
            chase = _cap(v_old + (hip_at - d5) * a["gain"], top[:, :5])
            give = np.stack(
                [
                    (mine[..., 0] + lev - d5[..., 0]) * 2.0,
                    np.clip(v_old[..., 1] * 0.8, 0, top[:, :5]),
                ],
                -1,
            )
            want[:, :5] = np.where(
                turned[..., None], chase, _cap(give, top[:, :5] * a["back"])
            )
            # the back's man waits at the line until the back crosses it
            want[:, 4, 1] = np.where(
                (pd[:, 4, 1] < 1.0) & ~thrown, np.maximum(want[:, 4, 1], 0), want[:, 4, 1]
            )
            if mirror_sw:  # over the back, after him, never against the way he is going
                goal4 = np.stack(
                    [mine[:, 4, 0], np.maximum(mine[:, 4, 1] + a["hip"][1], 1.0)], -1
                ).astype(F)
                to4 = _cap(v_old[:, 4] + (goal4 - d5[:, 4]) * a["gain"], top[:, 4]).astype(F)
                to4[:, 0] = np.where(to4[:, 0] * v_old[:, 4, 0] > 0, to4[:, 0], 0)
                to4[:, 0] = np.where(np.abs(v_old[:, 4, 0]) < 0.5, 0, to4[:, 0])
                want[:, 4] = to4
            # the target's man looks back only hip to hip
            is_man = target < 5
            di, ri = pd[rows, target], pr[rows, target]
            look_now = thrown & is_man & (t_arr - t <= K["look"]) & (t >= T + f["see_ball"])
            first_look = look_now & ~looked
            if first_look.any():
                gap = di - ri
                facing = ((vd[rows, target] * (qb - di)).sum(-1) > 0) | (
                    _len(vd[rows, target]) < 2.0
                )
                eyes = (gap[:, 1] >= -a["hip_behind"]) & ((_len(gap) <= a["hip_near"]) | facing)
                hip = np.where(first_look, eyes, hip)
                looked |= first_look
            chosen = np.where(hip[:, None], drive[rows, target], want[rows, target])
            want[rows, target] = np.where(look_now[:, None], chosen, want[rows, target])

            # the safety: deep, shading the deepest
            late_all = seen(np.full((n, 5), base, F))
            deep = late_all[..., 1].argmax(1)
            deepest = late_all[rows, deep]
            over, gain, near_ = 4.0, 2.0, 2.0
            if top_sw:
                v_all = at_time(vel, np.full((n, 5), max(t - base, 0), F))
                soon = late_all[..., 1] + v_all[..., 1] * TOP["ahead"]
                deep = soon.argmax(1)
                deepest = late_all[rows, deep].copy()
                deepest[:, 1] = soon[rows, deep]
                over, gain, near_ = TOP["over"], TOP["gain"], TOP["turn"]
            goal = np.stack(
                [deepest[:, 0] * 0.6, np.maximum(14.0, deepest[:, 1] + over)], -1
            ).astype(F)
            want[:, 5] = (goal - pd[:, 5]) * gain
            cap[:, 5] = np.where(
                pd[:, 5, 1] > deepest[:, 1] + near_, top[:, 5] * 0.65, top[:, 5]
            )
            # the spare man: the nearest receiver coming at him, else sit
            to = late_all - pd[:, None, 6]
            vel_now = vel[s]
            coming = (_len(to) < HOLE["near"]) & ((to * vel_now).sum(-1) < 0)
            near_i = np.where(coming, _len(to), 99).argmin(1)
            aim_h = late_all[rows, near_i] + vel_now[rows, near_i] * F(0.3)
            home = np.broadcast_to(np.array((0.0, 6.0), F), (n, 2))
            goal = np.where(coming.any(1)[:, None], aim_h, home)
            want[:, 6] = (goal - pd[:, 6]) * 3.0
            cap[:, 6] = np.where(coming.any(1), top[:, 6], top[:, 6] * HOLE["step"])
            free = (5, 6)
        else:
            late_all = seen(np.full((n, 5), base, F))
            vel_late = at_time(vel, np.full((n, 5), max(t - base, 0), F))
            ys, xs = late_all[..., 1], late_all[..., 0]
            for k, home_x in ZONE_DEEP.items():
                if home_x == 0:
                    mine = np.abs(xs) <= 9
                else:
                    mine = xs * np.sign(home_x) > 9
                deep = np.where(mine, ys, -99).argmax(1)
                has = mine.any(1)
                threat = late_all[rows, deep]
                if top_sw:  # where the deepest will be, not where he is
                    soon = ys + vel_late[..., 1] * TOP["ahead"]
                    deep = np.where(mine, soon, -99).argmax(1)
                    threat = late_all[rows, deep].copy()
                    threat[:, 1] = soon[rows, deep]
                gx = np.where(has, 0.8 * threat[:, 0] + 0.2 * home_x, home_x)
                gy = np.maximum(
                    ZONE["deep_floor"], np.where(has, threat[:, 1] + ZONE["over"], 0)
                )
                gain, near_ = (TOP["gain"], TOP["turn"]) if top_sw else (1.5, 2.0)
                want[:, k] = (np.stack([gx, gy], -1) - pd[:, k]) * gain
                cap[:, k] = np.where(
                    has & (threat[:, 1] > pd[:, k, 1] - near_), top[:, k], top[:, k] * 0.65
                )
            for k, land in ZONE_UNDER.items():
                land = np.array(land, F)
                d_land = _len(late_all - land)
                mine = (d_land < ZONE["reach"]) & (ys < 15) & (ys > -5)
                near_i = np.where(mine, d_land, 99).argmin(1)
                lean, pace = ZONE["lean"], ZONE["pace"]
                if lean_sw:  # the man coming into the area, and where he is going
                    soon = late_all + vel_late * F(LEAN["ahead"])
                    d_soon = _len(soon - land)
                    mine = (d_soon < ZONE["reach"]) & (soon[..., 1] < 15) & (soon[..., 1] > -5)
                    score = d_soon + np.where(d_soon < d_land, 0, LEAN["closing"])
                    near_i = np.where(mine, score, 99).argmin(1)
                    lean, pace = 1.0, 1.0
                    threat = soon[rows, near_i] + np.array((0.0, 1.0), F)
                else:
                    threat = late_all[rows, near_i] + np.array((0.0, 1.0), F)
                goal = land * (1 - lean) + threat * lean
                goal = land + _cap(goal - land, ZONE["roam"])
                goal = np.where(mine.any(1)[:, None], goal, land)
                want[:, k] = (goal - pd[:, k]) * 2.5
                cap[:, k] = top[:, k] * pace
            free = range(7)
        if turn_sw:  # heading for a spot: no faster than he can stop at it (want = gap x 2.5)
            for k in free:
                stop = np.sqrt(2 * brake[:, k] * _len(want[:, k]) / 2.5 + 0.01)
                want[:, k] = _cap(want[:, k], stop)
        if rally_sw and man:  # anyone who can get there, not only the man on the target
            for k in range(5):
                go_ = sees & can_get[:, k]
                want[:, k] = np.where(go_[:, None], drive[:, k], want[:, k])
                cap[:, k] = np.where(go_, top[:, k], cap[:, k])
        for k in free:  # eyes on the quarterback: go to the ball once it is thrown
            want[:, k] = np.where(sees[:, None], drive[:, k], want[:, k])
            cap[:, k] = np.where(sees, top[:, k], cap[:, k])

        want = _cap(want, cap).astype(F)
        new = _accelerate(vd, want, burst, brake, DT).astype(F)
        new = _cap(vd + _cap(new - vd, F(f["jolt"] * DT)), top).astype(F)
        if turn_sw:
            new = _turn(vd, new)
        if cut_sw:
            new = _cut(vd, want, new, top, brake)
        new[done] = 0
        pd = pd + (np.where(done[:, None, None], 0, vd) + new) * F(DT / 2)
        vd = new
        apart = pd[:, :, None] - pr[:, None]  # no standing inside a receiver
        d = _len(apart) + 1e-9
        push = np.where(d < f["body"], f["body"] - d, 0) / d
        pd = (pd + (apart * push[..., None]).sum(2) * (~done)[:, None, None]).astype(F)

        # ---- hands in the throwing lane ----
        fly = thrown & ~done
        if fly.any():
            tf = np.where(fly, t_arr - T, 1.0).clip(DT)
            along = np.clip((t - T) / tf, 0, 1)
            here = qb + (ball - qb) * along[:, None]
            height = LANE["hand"] + 0.5 * LANE["gravity"] * tf**2 * along * (1 - along)
            low = fly & (height < LANE["high"]) & (_len(ball - here) > f["catch"]) & (along > 0)
            dist = _len(pd - here[:, None])
            may = (low & (t >= T + f["see_ball"]))[:, None]
            lane = np.where(may, np.minimum(lane, dist), lane)

    out = _resolve(dr, K, end_r, end_d, ball, target, man, hip, lane)
    for k in ("complete", "pick", "broken_up", "dropped"):
        out[k] = out[k] & ~away
    out.update(
        concept=concept, route=route[rows, target], target=target, t_want=t_want, T=T,
        t_arr=t_arr, spot=ball, air=ball[:, 1], room=room, hip=hip, press=press, done=done, away=away,
    )  # fmt: skip
    if record:
        out["frames"] = frames
        out["routes"] = route
    return out


def _resolve(dr, K, pr, pd, ball, target, man, hip, lane) -> dict:
    """What happens when the ball arrives: every defender near it has his own die."""
    f = FIXED
    n = len(ball)
    rows = np.arange(n)
    d_r = _len(ball - pr)
    d_d = _len(ball[:, None] - pd)
    sep = _len(pr[:, None] - pd)
    catchable = (d_r <= f["catch"]) & (np.abs(ball[:, 0]) <= FIELD)
    looks = np.ones((n, 7), bool)
    if man:  # the five in man watch their own man; only the target's, hip to hip, sees the ball
        looks[:, :5] = False
        looks[rows, target] = hip
    near = np.where(catchable[:, None], np.where(looks, np.minimum(d_d, sep), sep), d_d)
    close = np.clip(1 - np.maximum(near - f["body"], 0) / K["reach"], 0, 1)
    lead = np.clip((d_r[:, None] - d_d) / f["body"], -1, 1)
    p = np.clip(K["pbu"] * close, 0, 1)
    p = np.clip(_position(p, close, np.where(looks, K["edge"] * lead, 0)), 0, 1)
    p = np.where(catchable[:, None] | ((d_d <= f["catch"]) & looks), p, 0)
    plays = dr["u_play"] < p
    best = np.where(plays, p, -1).argmax(1)
    any_play = plays.any(1)
    share = 1 + lead[rows, best]
    pick = any_play & looks[rows, best] & (dr["u_pick"] < np.clip(K["pick"] * share, 0, 1))

    reach = K["lane"] * np.clip(1 - np.maximum(lane - LANE["near"], 0) / LANE["arm"], 0, 1)
    hands = dr["u_lane"] < reach
    hit = hands.any(1)
    # a hand on the way comes first
    pick = np.where(hit, dr["u_pick"] < K["pick"], pick)
    broken = (hit | any_play) & ~pick
    drop = catchable & ~any_play & ~hit & (dr["u_drop"] < f["drop"])
    complete = catchable & ~any_play & ~hit & ~drop
    by = np.where(hit, hands.argmax(1), np.where(any_play, best, -1))
    return dict(
        complete=complete, pick=pick, broken_up=broken, dropped=drop, catchable=catchable,
        by=by, lane_hit=hit, sep=sep.min(1), end_r=pr, end_d=pd,
    )  # fmt: skip
