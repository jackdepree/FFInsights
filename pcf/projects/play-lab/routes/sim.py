"""One receiver against one defensive back, many plays at once (RULES.md).

Yards and seconds. The line of scrimmage is y = 0, the receiver starts at x = 0, +x is toward the
middle of the field. Every die is drawn up front (``draws``) and rolled once a play, never once a
step, so two runs with one thing changed share their luck and the time step doesn't move the odds.
Movement limits are the pocket's version 1.2 (``../explore/sim3.py``).

Version 2 (RULES_V2.md) is a set of switches passed as ``sw``; with none, version 1 replays exactly.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np

F = np.float32
ROUTES = ("hitch", "out", "slant", "drag", "go")
# break point, direction after it, share of top speed at the break (None: no break)
SHAPES = {
    "hitch": ((0.0, 7.0), None, 0.2),
    "out": ((0.0, 3.0), (-1.0, 0.0), 0.45),
    "slant": ((0.0, 3.5), (1.0, 1.0), 0.75),
    "drag": ((0.0, 2.5), (1.0, 0.03), 0.7),
    "go": (None, (0.0, 1.0), 1.0),
}
SETTLE = (-0.3, 5.5)  # where a hitch comes back to
# s from the break to the ball arriving on a typical throw
AFTER = {"hitch": 0.7, "out": 0.6, "slant": 0.45, "drag": 0.9}

# The six searched knobs: (low, high). Defaults are only a starting point.
RANGES = dict(
    err=(0.1, 1.8),  # spread of the ball's placement
    react=(0.08, 0.45),  # s the defender runs behind what the receiver is doing
    bite=(0.0, 0.6),  # s more when he reads a break badly
    pbu=(0.1, 1.0),  # chance a defender right there makes a play on the ball
    reach=(0.3, 3.0),  # yd over which his chance fades to nothing
    pick=(0.0, 0.5),  # share of his plays that are interceptions
)
KNOBS = dict(err=0.6, react=0.22, bite=0.25, pbu=0.6, reach=1.5, pick=0.1)
# round three (RULES_V3.md), read only when their switches are on
KNOBS |= dict(edge=0.5, look=0.5, lane=0.3)
RANGES_V3 = dict(RANGES, edge=(0.0, 1.0), look=(0.2, 1.5), lane=(0.0, 1.0))

FIXED = dict(
    dt=0.025,  # 0.05 moved completion by up to 1.5 points when halved
    top=40 / (4.50 - 0.7),  # yd/s, median combine 40 for WRs (4.50) and CBs (4.49)
    burst=40 / (4.50 - 0.7) / 1.4,  # yd/s^2
    brake=10.0,
    jolt=30.0,
    approach=8.0,
    body=0.7,
    back=0.65,  # backpedalling: share of running speed
    flip=2.5,  # yd of cushion left when a man-coverage defender turns and runs
    qb=(14.0, -7.0),  # where the ball is thrown from
    ball=22.0,  # yd/s through the air
    see_ball=0.25,  # s from the throw to moving for the ball
    late_look=0.5,  # a man-coverage defender watches his man until this long before the ball arrives
    catch=1.5,  # yd from the ball a receiver can still catch it
    drop=0.05,
    cushion_sd=1.8,
    sideline=-8.5,
    trait_sd=0.7,
    quick_bonus=0.08,  # burst and braking per quickness point
    react_bonus=0.04,  # s of delay per defender reaction point
    read_shift=0.12,  # odds of a good or poor read per point of difference
)
# RULES_V2.md step 1
ATTACH = dict(
    press=0.35,
    press_cush=1.2,
    jam_good=0.30,
    jam_poor=0.25,
    hold_good=(0.35, 0.5),
    hold_neutral=(0.6, 0.25),  # share of top speed, s
    beaten=(0.3, 1.0),  # s more delay, for this long
    back=0.5,
    flip=4.0,
    hip=(0.7, 0.4),
    gain=6.0,  # outside the two bodies (0.7)
    hip_near=1.5,
    hip_behind=0.5,  # yd: close enough to look for the ball
)
# RULES_V2.md step 2: share of top speed until the ball is in the air. Slant, out and go are solved.
WAIT = dict(pace=dict(hitch=0.75, drag=0.75), out_wide=7.0, bounds=(0.35, 1.0))
# RULES_V2.md step 3: a free linebacker underneath
# RULES_V3.md. SETTLE: where the receiver sits, yd. LANE: the ball's arc (yd) and a hand in it.
SIT = dict(
    hitch_over=1.5, hitch_break=(4.0, 12.0), hitch_sit=(2.5, 10.0), slant_min=4.0,
    depth=(1.0, 10.0), out=7.0, drag=8.0, break_min=0.5,
)
LANE = dict(hand=2.0, high=3.0, gravity=10.7, near=0.35, arm=1.0, line=0.011)
# version 2.1 (RULES_V2.md): the break as seen, and facing the quarterback
LATE = dict(turn=0.6, moving=1.0, stopped=1.0, after=0.8, slow=2.0)
HOLE = dict(x=9.0, y=4.5, y_sd=1.0, top=40 / (4.65 - 0.7), near=6.0, step=0.6)
TRAITS = (
    "rq",
    "rr",
    "rh",
    "dq",
    "dx",
)  # receiver quickness, route, hands; defender quickness, reaction


def draws(n: int, seed: int) -> dict:
    """All the dice for n plays. The same for any route, coverage and setting."""
    g = np.random.default_rng([seed, 31])
    u = {k: g.random(n).astype(F) for k in ("u_t", "u_read", "u_play", "u_pick", "u_drop")}
    z = {k: g.standard_normal(n).astype(F) for k in ("z_cush", "z_x", "z_y")}
    tr = {k: (g.standard_normal(n) * FIXED["trait_sd"]).astype(F) for k in TRAITS}
    out = dict(**u, **z, **tr, inside=g.random(n) < 0.5)
    g2 = np.random.default_rng([seed, 32])  # version 2's dice, so version 1's don't move
    out.update({k: g2.random(n).astype(F) for k in ("u_press", "u_jam")})
    out.update({k: g2.random(n).astype(F) for k in ("u_hole", "u_hplay", "u_hpick")})
    out["z_hole"] = g2.standard_normal(n).astype(F)
    g3 = np.random.default_rng([seed, 33])  # round three's
    keys = ("u_depth", "u_lane", "u_hlane", "u_lpick", "u_line")
    out.update({k: g3.random(n).astype(F) for k in keys})
    return out


def _len(v):
    return np.sqrt((v * v).sum(-1))


def _cap(v, top):
    m = _len(v) + 1e-9
    return v * np.minimum(1, top / m)[..., None]


def _accelerate(vel, want, burst, brake, dt):
    dv = want - vel
    speeding = ((dv * vel).sum(-1) >= 0) & ((want * want).sum(-1) > (vel * vel).sum(-1))
    return vel + _cap(dv, np.where(speeding, burst, brake) * dt)


@lru_cache(maxsize=None)
def _break_table(shape: str) -> tuple[np.ndarray, np.ndarray]:
    """A full-speed cut drifts upfield: for each break point, the depth the route ends at."""
    at = np.linspace(SIT["break_min"], SIT["depth"][1], 96).astype(F)
    n, dt = len(at), FIXED["dt"]
    top = np.full(n, FIXED["top"], F)
    burst, brake = np.full(n, FIXED["burst"], F), np.full(n, FIXED["brake"], F)
    pos, vel = np.zeros((n, 2), F), np.zeros((n, 2), F)
    broke = np.zeros(n, bool)
    for _ in range(320):
        want, broke = _route_want(shape, pos, broke, top, brake, at, at)
        new = _accelerate(vel, want, burst, brake, dt).astype(F)
        pos = pos + (vel + new) * F(dt / 2)
        vel = new
    return np.maximum.accumulate(pos[:, 1]), at


def _route_want(shape, pos, broke, top, brake, depth=None, at=None):
    """Where the receiver wants to be going, and whether he has now broken."""
    point, after, share = SHAPES[shape]
    n = len(pos)
    want = np.zeros_like(pos)
    if point is None:
        want[:, 1] = top
        return want, np.zeros(n, bool)
    settle = SETTLE
    if depth is not None:  # round three: each play's own catch depth
        s = SIT
        if shape == "hitch":
            py = np.clip(depth + s["hitch_over"], *s["hitch_break"])
            point = np.stack([np.zeros(n, F), py], -1).astype(F)
            sit = np.clip(depth, *s["hitch_sit"])
            settle = np.stack([np.full(n, SETTLE[0]), sit], -1).astype(F)
        elif shape in ("out", "drag"):  # they break early enough to finish the cut at depth
            py = at
            if py is None:
                py = np.interp(np.clip(depth, *s["depth"]), *_break_table(shape))
            point = np.stack([np.zeros(n, F), py], -1).astype(F)
    to = np.array(point, F) - pos
    dist = _len(to)
    py = point[:, 1] if np.ndim(point) == 2 else point[1]
    now = ~broke & ((dist < 0.5) | (pos[:, 1] >= py - 0.15))
    broke = broke | now
    vb = share * top
    speed = np.minimum(top, np.sqrt(vb**2 + 2 * brake * dist))
    want[:] = to / (dist[:, None] + 1e-6) * speed[:, None]
    if after is None:
        to = np.array(settle, F) - pos
        dist = _len(to)
        stop = np.minimum(top * 0.6, np.sqrt(2 * brake * 0.5 * dist))
        then = to / (dist[:, None] + 1e-6) * stop[:, None]
    else:
        d = np.array(after, F) / np.hypot(*after)
        then = d[None] * top[:, None]
        if depth is not None:  # and sit down there
            if shape == "slant":
                left = (np.maximum(depth, SIT["slant_min"]) - pos[:, 1]) / d[1]
            elif shape == "out":
                left = pos[:, 0] + SIT["out"]
            else:
                left = SIT["drag"] - pos[:, 0]
            then = d[None] * np.minimum(top, np.sqrt(2 * brake * np.maximum(left, 0)))[:, None]
        out = pos[:, 0] < FIXED["sideline"]
        then = np.where(out[:, None], 0, then)
    return np.where(broke[:, None], then, want), broke


def route_pace(shape: str, inputs: dict) -> float:
    """The share of top speed that puts an average receiver's median catch point where real ones are."""
    if shape in WAIT["pace"]:
        return WAIT["pace"][shape]
    return _solve_pace(
        shape, float(np.median(inputs["times"][shape])), float(np.median(inputs["air"][shape]))
    )


@lru_cache(maxsize=None)
def _solve_pace(shape: str, T: float, air: float) -> float:
    lo, hi = WAIT["bounds"]
    qb = np.array(FIXED["qb"], F)
    dt, steps = 0.025, 320
    for _ in range(20):
        mid = (lo + hi) / 2
        path = ideal(shape, np.zeros(1, F), dt, steps, mid)[0][:, 0]
        t = T + 1.0
        for _ in range(4):
            spot = path[min(int(round(t / dt)), steps)]
            t = T + float(_len(spot - qb)) / FIXED["ball"]
        if shape == "out":  # lateral: 7 yards to the outside
            far = -spot[0] >= WAIT["out_wide"]
        else:
            far = spot[1] >= air
        lo, hi = (lo, mid) if far else (mid, hi)
    return (lo + hi) / 2


def ideal(
    shape: str, rq: np.ndarray, dt: float, steps: int, pace: float = 1.0, depth=None
) -> tuple[np.ndarray, np.ndarray]:
    """The receiver's path with nobody on him, (steps + 1, n, 2), and when he broke.
    The throw is aimed along it."""
    n = len(rq)
    boost = 1 + FIXED["quick_bonus"] * rq
    burst, brake = FIXED["burst"] * boost, FIXED["brake"] * boost
    top = np.full(n, FIXED["top"] * pace, F)
    pos, vel = np.zeros((n, 2), F), np.zeros((n, 2), F)
    broke = np.zeros(n, bool)
    path = np.zeros((steps + 1, n, 2), F)
    t_break = np.full(n, np.inf)
    for s in range(1, steps + 1):
        want, now = _route_want(shape, pos, broke, top, brake, depth)
        t_break = np.where(now & ~broke, (s - 1) * dt, t_break)
        broke = now
        new = _accelerate(vel, want, burst[:, None][:, 0], brake, dt).astype(F)
        pos = pos + (vel + new) * F(dt / 2)
        vel = new
        path[s] = pos
    return path, t_break


def run(
    shape: str,
    man: bool,
    dr: dict,
    inputs: dict,
    cushion: float,
    knobs: dict | None = None,
    *,
    dt: float | None = None,
    change: dict | None = None,
    record: bool = False,
    sw: frozenset = frozenset(),
) -> dict:
    """Play len(dr['u_t']) throws to one route.

    ``inputs``: tune.json's real quantiles of time to throw (``times``) and air yards (``air``).
    ``change``: amounts added to a trait
    or to ``cushion``, or ``sep_fixed`` / ``no_defender`` for checks.
    """
    f = FIXED
    dt = f["dt"] if dt is None else dt
    n = len(dr["u_t"])
    K = {**KNOBS, **(knobs or {})}
    K = {a: np.broadcast_to(np.asarray(v, F), (n,)) for a, v in K.items()}
    change = change or {}
    tr = {k: dr[k] + F(1) * np.asarray(change.get(k, 0), F) for k in TRAITS}
    times = np.asarray(inputs["times"][shape])
    air = np.asarray(inputs["air"][shape])
    i = np.minimum((dr["u_t"] * len(times)).astype(int), len(times) - 1)
    steps = int(round(8.0 / dt))
    wait = "wait" in sw
    at_spot, turn, lane, settle = (k in sw for k in ("spot", "turn", "lane", "settle"))
    depth = None
    if settle and shape != "go":
        j = np.minimum((dr["u_depth"] * len(air)).astype(int), len(air) - 1)
        depth = air[j].astype(F)
    pace = route_pace(shape, inputs) if wait and not settle else 1.0
    path, t_broke = ideal(shape, tr["rq"], dt, steps, pace, depth)

    qb = np.array(f["qb"], F)
    # the instant the ball arrives, between steps, so the step size can't move it
    if wait:  # set at the throw, in the loop
        t_arr = np.full(n, 0.0)
    elif shape == "go":  # a real throw's depth: the ball gets there when he does
        deep = np.maximum(air[i], 8.0)
        there = path[..., 1] >= deep[None]
        s1 = np.where(there.any(0), there.argmax(0), steps)
        y0, y1 = path[s1 - 1, np.arange(n), 1], path[s1, np.arange(n), 1]
        t_arr = (s1 - 1 + np.clip((deep - y0) / np.maximum(y1 - y0, 1e-6), 0, 1)) * dt
    else:  # off the break, early or late as this real throw was
        after = np.maximum(AFTER[shape] + times[i] - np.median(times), 0.1)
        t_arr = np.minimum(t_broke + after, steps * dt)
    t_arr = t_arr.astype(F)
    s_arr = np.clip(np.ceil(t_arr / dt - 1e-4).astype(int), 1, steps)
    frac = np.clip(t_arr / dt - (s_arr - 1), 0, 1).astype(F)[:, None]
    spot = path[s_arr - 1, np.arange(n)] * (1 - frac) + path[s_arr, np.arange(n)] * frac
    dist = _len(spot - qb)
    T_throw = np.maximum(t_arr - dist / f["ball"], 0.3).astype(F)
    scale = K["err"] * (0.4 + 0.03 * dist)
    ball = spot + np.stack([dr["z_x"], dr["z_y"]], -1) * scale[:, None]
    z = np.stack([dr["z_x"], dr["z_y"]], -1)
    if wait:  # the ball leaves on a real clock; nothing about it is known until it does
        T_throw = times[i].astype(F)
        t_arr = np.full(n, np.inf, F)
        s_arr = np.full(n, steps + 1)
        frac = np.zeros((n, 1), F)
        ball = np.zeros((n, 2), F)
        flying = np.zeros(n, bool)

    cush = np.clip(cushion + f["cushion_sd"] * dr["z_cush"], 1.0, 10.0) + change.get("cushion", 0)
    lev = np.where(dr["inside"], 0.7, -0.7).astype(F)
    a = ATTACH
    attach = man and "attach" in sw
    press = jam_good = jam_mid = jam_poor = np.zeros(n, bool)
    if attach:
        press = dr["u_press"] < a["press"]
        cush = np.where(press, a["press_cush"], cush)
        jedge = f["read_shift"] * (tr["dq"] - tr["rq"])
        jam_good = press & (dr["u_jam"] < np.clip(a["jam_good"] + jedge, 0.02, 0.9))
        jam_poor = press & (dr["u_jam"] > 1 - np.clip(a["jam_poor"] - jedge, 0.02, 0.9))
        jam_mid = press & ~jam_good & ~jam_poor
    h = HOLE
    hole = man and "hole" in sw
    there = np.zeros(n, bool)
    if hole:
        there = dr["u_hole"] < inputs["hole_share"]
        ph = np.stack([np.full(n, h["x"], F), (h["y"] + h["y_sd"] * dr["z_hole"]).astype(F)], -1)
        ph = np.where(there[:, None], ph, F(500))
        vh = np.zeros((n, 2), F)
        h_top = np.full(n, h["top"], F)
        h_burst = h_top / F(1.4)
        h_end, prev_h = ph.copy(), ph
    hip = np.zeros(n, bool)
    looked = np.zeros(n, bool)
    sit, stay, face = (attach and k in sw for k in ("sit", "stay", "face"))
    drove = np.zeros(n, bool)
    gap_release = np.full(n, np.nan, F)
    near_c, near_h = np.full(n, 99, F), np.full(n, 99, F)  # closest each got to the ball in flight
    t_near = np.zeros((2, n), F)
    pr, vr = np.zeros((n, 2), F), np.zeros((n, 2), F)
    pd = np.stack([lev, np.maximum(cush, 0.9).astype(F)], -1)
    vd = np.zeros((n, 2), F)
    top = np.full(n, f["top"], F)
    r_boost = 1 + f["quick_bonus"] * tr["rq"]
    d_boost = 1 + f["quick_bonus"] * tr["dq"]
    r_burst, r_brake = (f["burst"] * r_boost).astype(F), (f["brake"] * r_boost).astype(F)
    d_burst, d_brake = (f["burst"] * d_boost).astype(F), (f["brake"] * d_boost).astype(F)

    # the read of the break: good, neutral or poor, once a play
    edge = f["read_shift"] * (tr["dx"] - tr["rr"])
    good = dr["u_read"] < np.clip(0.25 + edge, 0.02, 0.9)
    poor = dr["u_read"] > 1 - np.clip(0.25 - edge, 0.02, 0.9)
    base = np.maximum(K["react"] - f["react_bonus"] * tr["dx"], 0.02)
    lag_break = np.where(good, base * 0.5, np.where(poor, base + K["bite"], base))

    hist_p = np.zeros((steps + 1, n, 2), F)
    hist_v = np.zeros((steps + 1, n, 2), F)
    broke = np.zeros(n, bool)
    t_break = np.full(n, np.inf, F)
    turned = np.zeros(n, bool)
    done = np.zeros(n, bool)
    end = dict(pr=pr.copy(), pd=pd.copy())
    rows = np.arange(n)
    prev_r, prev_d = pr, pd
    frames = [] if record else None

    for s in range(steps + 1):
        t = s * dt
        hist_p[s], hist_v[s] = pr, vr
        if wait:
            go_now = ~flying & (t >= T_throw)
            if go_now.any():
                k = np.flatnonzero(go_now)

                def along(tt, k=k):  # the route with nobody on him, at time tt
                    x = np.clip(tt / dt, 0, steps - 1e-3)
                    lo = np.floor(x).astype(int)
                    w_ = (x - lo)[:, None].astype(F)
                    return path[lo, k] * (1 - w_) + path[lo + 1, k] * w_

                lead = along(np.full(len(k), t))
                ta = np.full(len(k), t + 0.8, F)
                for _ in range(4):
                    aim = pr[k] + along(ta) - lead
                    ta = (t + _len(aim - qb) / f["ball"]).astype(F)
                ball[k] = aim + z[k] * (K["err"][k] * (0.4 + 0.03 * _len(aim - qb)))[:, None]
                t_arr[k] = ta
                s_arr[k] = np.clip(np.ceil(ta / dt - 1e-4).astype(int), 1, steps)
                frac[k, 0] = np.clip(ta / dt - (s_arr[k] - 1), 0, 1)
                flying = flying | go_now
        arrive = ~done & (s >= s_arr)
        if arrive.any():  # where they were at the instant, not at the step
            w_end = frac[arrive]
            end["pr"][arrive] = prev_r[arrive] * (1 - w_end) + pr[arrive] * w_end
            end["pd"][arrive] = prev_d[arrive] * (1 - w_end) + pd[arrive] * w_end
            if hole:
                h_end[arrive] = prev_h[arrive] * (1 - w_end) + ph[arrive] * w_end
        done |= arrive
        if record:
            frames.append(
                dict(
                    t=t,
                    r=pr.copy(),
                    d=pd.copy(),
                    vr=vr.copy(),
                    vd=vd.copy(),
                    done=done.copy(),
                    turned=turned.copy(),
                )
            )
            if hole:
                frames[-1].update(h=ph.copy(), vh=vh.copy())
        if done.all():
            break

        new_out = np.isnan(gap_release) & (t >= T_throw)
        if new_out.any():  # how open they are as the ball leaves
            gap_now = _len(pd - pr)
            if hole:
                gap_now = np.minimum(gap_now, _len(ph - pr))
            gap_release = np.where(new_out, gap_now, gap_release).astype(F)
        thrown = t >= T_throw + f["see_ball"]
        left = np.maximum(t_arr - t, dt)

        # ---- the receiver: his route, then the ball ----
        want_r, now_broke = _route_want(shape, pr, broke, top, r_brake, depth)
        t_break = np.where(now_broke & ~broke, t, t_break).astype(F)
        broke = now_broke
        to_ball = _cap((ball - pr) / left[:, None], top)
        # he finishes his break before he leaves the route for the ball
        want_r = np.where((thrown & (broke | (shape == "go")))[:, None], to_ball, want_r)

        # ---- the defender: what he thinks the receiver is doing ----
        since = t - t_break
        lag = np.where((since >= 0) & (since < 0.8), lag_break, base)
        if attach and t < a["beaten"][1]:
            lag = lag + np.where(jam_poor, a["beaten"][0], 0)
        back_to = np.clip(s - lag / dt, 0, s)
        lo = np.floor(back_to).astype(int)
        hi = np.minimum(lo + 1, s)
        w = (back_to - lo)[:, None].astype(F)
        p_old = hist_p[lo, rows] * (1 - w) + hist_p[hi, rows] * w
        v_old = hist_v[lo, rows] * (1 - w) + hist_v[hi, rows] * w
        seen = p_old + v_old * ((s - back_to) * dt)[:, None].astype(F)

        if man:  # eyes on the receiver until the ball is nearly there
            sees_ball = thrown & (t_arr - t <= (K["look"] if turn else f["late_look"]))
        else:
            sees_ball = thrown & (vd[:, 1] < 0.6 * f["top"])  # not with his back to the throw
        if man:
            broken = (np.abs(v_old[:, 0]) > np.abs(v_old[:, 1])) | ((v_old[:, 1] < 1.0) & (t > 0.8))
            turned |= (pd[:, 1] - seen[:, 1] < (a["flip"] if attach else f["flip"])) | broken
            if sit:  # they see the break one reaction late, stop giving ground and drive
                late = LATE
                cut = (np.abs(v_old[:, 0]) > late["turn"] * v_old[:, 1]) & (
                    _len(v_old) >= late["moving"]
                )
                drove |= cut | ((v_old[:, 1] < late["stopped"]) & (t > late["after"]))
                turned |= drove
            goal = seen + np.stack([lev, np.where(turned, 0.4, cush)], -1).astype(F)
            chase = _cap(v_old + (goal - pd) * 3.0, top)
            if attach:  # at their hip, on the side he lined up
                spot_h = seen + np.stack(
                    [np.sign(lev) * a["hip"][0], np.full(n, a["hip"][1], F)], -1
                )
                chase = _cap(v_old + (spot_h - pd) * a["gain"], top)
            # backpedalling: keeps his side of the man and gives ground no faster than he must
            give = np.stack(
                [(seen[:, 0] + lev - pd[:, 0]) * 2.0, np.clip(v_old[:, 1] * 0.8, 0, top)], -1
            )
            want_d = np.where(
                turned[:, None], chase, _cap(give, top * (a["back"] if attach else f["back"]))
            )
        else:  # zone: stay on top of him to a landmark, eyes on the quarterback
            land = np.maximum(cush + 4.0, 10.0)
            goal = np.stack([seen[:, 0] * 0.6 + lev, np.maximum(land, seen[:, 1] + 3.0)], -1)
            turned |= pd[:, 1] - seen[:, 1] < 2.0
            want_d = (goal - pd) * 1.5
            want_d = np.where(
                turned[:, None], _cap(want_d + v_old, top), _cap(want_d, top * f["back"])
            )
        drive = _cap((ball - pd) / left[:, None], top)
        if attach:  # they look back only hip to hip; trailing, they run at the man (the CEO)
            first = sees_ball & ~looked
            if first.any():
                gap = pd - pr
                behind = -(gap * vr).sum(-1) / (_len(vr) + 1e-6)
                sees = (_len(gap) <= a["hip_near"]) & (behind <= a["hip_behind"])
                if face:  # trailing is between the receiver and the line
                    facing = ~turned | (_len(vd) < LATE["slow"]) | ((vd * (qb - pd)).sum(-1) > 0)
                    sees = (gap[:, 1] >= -a["hip_behind"]) & ((_len(gap) <= a["hip_near"]) | facing)
                hip = np.where(first, sees, hip)
                looked = looked | first
            drive = np.where(hip[:, None], drive, _cap(v_old + (seen - pd) * a["gain"], top))
        want_d = np.where(sees_ball[:, None], drive, want_d).astype(F)
        if stay:  # hands on: never faster upfield than they could stop from at the hip
            on = press & (_len(pd - pr) <= a["hip_near"])
            short = np.maximum(pr[:, 1] + a["hip"][1] - pd[:, 1], 0)
            most = np.maximum(vr[:, 1], 0) + np.sqrt(2 * f["approach"] * short)
            want_d[:, 1] = np.where(on, np.minimum(want_d[:, 1], most), want_d[:, 1])
        if lane:
            fly = (t >= T_throw) & (t <= t_arr) & ~done
            if fly.any():
                g = LANE
                tf = np.where(fly, t_arr - T_throw, dt).clip(dt)
                along_ = np.clip((t - T_throw) / tf, 0, 1)[:, None].astype(F)
                at = qb + (ball - qb) * along_
                height = g["hand"] + 0.5 * g["gravity"] * tf**2 * along_[:, 0] * (1 - along_[:, 0])
                low = fly & (height < g["high"]) & (_len(ball - at) > f["catch"])
                eyes = low & sees_ball & (hip if attach else True)
                dc = np.where(eyes, _len(pd - at), 99).astype(F)
                t_near[0] = np.where(dc < near_c, t, t_near[0])
                near_c = np.minimum(near_c, dc)
                if hole:
                    dh_ = np.where(low & there, _len(ph - at), 99).astype(F)
                    t_near[1] = np.where(dh_ < near_h, t, t_near[1])
                    near_h = np.minimum(near_h, dh_)
        if change.get("no_defender"):
            want_d = np.zeros_like(want_d)
            pd = np.full_like(pd, 500)

        r_top = top
        if wait:  # paced until the ball is in the air
            r_top = np.where(thrown, top, top * F(pace)).astype(F)
            want_r = _cap(want_r, r_top)
        if attach:  # the jam
            r_top = np.where(jam_good & (t < a["hold_good"][1]), r_top * a["hold_good"][0], r_top)
            r_top = np.where(
                jam_mid & (t < a["hold_neutral"][1]), r_top * a["hold_neutral"][0], r_top
            ).astype(F)
            want_r = _cap(want_r, r_top)

        new_r = _accelerate(vr, want_r, r_burst, r_brake, dt)
        new_d = _accelerate(vd, want_d, d_burst, d_brake, dt)

        # ---- no running through each other ----
        sep = pd - pr
        d = _len(sep) + 1e-9
        nrm = sep / d[:, None]
        room = d - f["body"]
        allow = np.where(room > 0, np.sqrt(2 * f["approach"] * np.maximum(room, 0)), room * 3.0)
        toward_r = (new_r * nrm).sum(-1)
        toward_d = -(new_d * nrm).sum(-1)
        over = np.maximum(toward_r + toward_d - allow, 0)
        share = (np.maximum(toward_r, 0) + 1e-3) / (
            np.maximum(toward_r, 0) + np.maximum(toward_d, 0) + 2e-3
        )
        new_r = new_r - nrm * (over * share)[:, None]
        new_d = new_d + nrm * (over * (1 - share))[:, None]

        new_r = _cap(vr + _cap(new_r - vr, f["jolt"] * dt), r_top).astype(F)
        new_d = _cap(vd + _cap(new_d - vd, f["jolt"] * dt), top).astype(F)
        new_r[done], new_d[done] = 0, 0
        if hole:  # eyes on the quarterback: holds, steps in front of a crosser, breaks on the throw
            to_r = pr - ph
            coming = (_len(to_r) < h["near"]) & ((to_r * vr).sum(-1) < 0)
            want_h = np.where(
                coming[:, None], _cap((pr + vr * F(0.3) - ph) * F(3), h_top * h["step"]), 0
            )
            want_h = np.where(
                thrown[:, None], _cap((ball - ph) / left[:, None], h_top), want_h
            ).astype(F)
            new_h = _accelerate(vh, want_h, h_burst, np.full(n, f["brake"], F), dt)
            apart = ph - pr
            dh = _len(apart) + 1e-9
            nh = apart / dh[:, None]
            room_h = dh - f["body"]
            allow_h = np.where(
                room_h > 0, np.sqrt(2 * f["approach"] * np.maximum(room_h, 0)), room_h * 3.0
            )
            over_h = np.maximum((new_r * nh).sum(-1) - (new_h * nh).sum(-1) - allow_h, 0)
            new_r = new_r - nh * (over_h * 0.5)[:, None]
            new_h = new_h + nh * (over_h * 0.5)[:, None]
            new_r = _cap(vr + _cap(new_r - vr, f["jolt"] * dt), r_top).astype(F)
            new_h = _cap(vh + _cap(new_h - vh, f["jolt"] * dt), h_top).astype(F)
            new_h[done] = 0
            vh_old = np.where(done[:, None], 0, vh)
            prev_h = ph
            ph = ph + (vh_old + new_h) * F(dt / 2)
            vh = new_h

        vr_old = np.where(done[:, None], 0, vr)
        vd_old = np.where(done[:, None], 0, vd)
        prev_r, prev_d = pr, pd
        pr = pr + (vr_old + new_r) * F(dt / 2)
        pd = pd + (vd_old + new_d) * F(dt / 2)
        vr, vd = new_r, new_d

    looks = hip if attach else np.ones(n, bool)
    extra = dict(press=press, jam_good=jam_good, jam_poor=jam_poor, hip=hip) if attach else {}
    result = _catch(end["pr"], end["pd"], ball, dr, tr, K, change, looks, at_spot)
    if hole:  # the second man's own die, only if they are by the ball
        d_h = _len(ball - h_end)
        close = np.clip(1 - np.maximum(d_h - f["body"], 0) / K["reach"], 0, 1)
        p_his, share = K["pbu"] * close, 1.5
        if at_spot:
            lead = np.clip((_len(ball - end["pr"]) - d_h) / f["body"], -1, 1)
            p_his = _position(p_his, close, K["edge"] * lead)
            share = 1 + lead
        his = there & (d_h <= f["catch"]) & (dr["u_hplay"] < np.clip(p_his, 0, 1))
        his_pick = his & (dr["u_hpick"] < np.clip(K["pick"] * share, 0, 1))
        result["pick"] = result["pick"] | (his_pick & ~result["broken_up"])
        result["broken_up"] = (result["broken_up"] | his) & ~result["pick"]
        result["complete"] = result["complete"] & ~his
        result["dropped"] = result["dropped"] & ~his
        result["sep"] = np.minimum(result["sep"], _len(h_end - end["pr"]))
        extra.update(hole=there, hole_play=his)
    if lane:  # a hand on the ball on its way: it happens before anyone can catch it
        g = LANE

        def hand(dist):
            return K["lane"] * np.clip(1 - np.maximum(dist - g["near"], 0) / g["arm"], 0, 1)

        by_c = dr["u_lane"] < hand(near_c)
        by_h = dr["u_hlane"] < hand(near_h)
        batted = dr["u_line"] < g["line"]
        hit = (by_c | by_h) & ~batted
        picked = hit & (dr["u_lpick"] < K["pick"])
        out_ = hit | batted
        result["complete"] = result["complete"] & ~out_
        result["dropped"] = result["dropped"] & ~out_
        result["pick"] = np.where(out_, picked, result["pick"])
        result["broken_up"] = np.where(out_, hit & ~picked, result["broken_up"])
        t_hit = np.where(by_c, t_near[0], t_near[1])
        extra.update(lane_hit=hit, lane_by_corner=hit & by_c, batted=batted, t_hit=t_hit)
    return dict(
        **result,
        **extra,
        spot=ball,
        air=ball[:, 1],
        T=T_throw,
        t_arr=t_arr,
        cushion=cush,
        t_break=t_break,
        gap_release=gap_release,
        good=good,
        poor=poor,
        **({"frames": frames} if record else {}),
    )


def _position(p, close, gain):
    """Nearer the landing spot than the receiver raises the chance, farther lowers it."""
    return np.where(gain > 0, p + gain * (close - p), p * (1 + gain))


def _catch(pr, pd, ball, dr, tr, K, change, looks, spot=False) -> dict:
    """What happens when the ball arrives."""
    f = FIXED
    d_r, d_d, sep = _len(ball - pr), _len(ball - pd), _len(pr - pd)
    catchable = d_r <= f["catch"]
    # one who never looked can only play the hands, so only their distance to the receiver counts
    near = np.where(catchable, np.where(looks, np.minimum(d_d, sep), sep), d_d)
    close = np.clip(1 - np.maximum(near - f["body"], 0) / K["reach"], 0, 1)
    p_play = np.clip(K["pbu"] * close * np.exp(-0.2 * tr["rh"] * catchable), 0, 1)
    lead = np.clip((d_r - d_d) / f["body"], -1, 1)  # yards nearer the landing spot, in bodies
    if spot:
        p_play = np.clip(_position(p_play, close, np.where(looks, K["edge"] * lead, 0)), 0, 1)
    # an uncatchable ball is only the defender's if he can reach it
    p_play = np.where(catchable | ((d_d <= f["catch"]) & looks), p_play, 0)
    play = dr["u_play"] < p_play
    in_front = d_d < d_r
    share = 1 + lead if spot else np.where(in_front, 1.5, 0.5)
    pick = play & looks & (dr["u_pick"] < np.clip(K["pick"] * share, 0, 1))
    drop = dr["u_drop"] < f["drop"] * np.exp(-0.5 * tr["rh"])
    complete = catchable & ~play & ~drop
    return dict(
        complete=complete,
        pick=pick,
        broken_up=play & ~pick,
        dropped=catchable & ~play & drop,
        sep=sep,
        miss=d_r,
        catchable=catchable,
        end_r=pr,
        end_d=pd,
        nearer=d_d < d_r,
    )


def thrown(gap_release: np.ndarray) -> np.ndarray:
    """Which plays are thrown: of two looks at the route (i and i + n/2), the more open one."""
    half = gap_release.shape[-1] // 2
    first = gap_release[..., :half] >= gap_release[..., half : 2 * half]
    return np.concatenate([first, ~first], -1)
