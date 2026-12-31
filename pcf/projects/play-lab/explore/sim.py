"""The pocket: many dropbacks at once. Rules: ../RULES.md. Units: yards, seconds; line of scrimmage y=0.

Every random number is drawn up front (``draws``), so two runs that differ in one setting or one trait
share their dice and give a paired difference.
"""

from __future__ import annotations

import numpy as np

F = np.float32
NR = NB = 6  # rusher and blocker slots; blocker slot 5 is the back
LINE = ["LT", "LG", "C", "RG", "RT", "RB"]
LINE_X = [-3.0, -1.5, 0.0, 1.5, 3.0]
SET_Y = np.array([-2.2, -1.6, -1.4, -1.6, -2.2, -4.5], F)  # where each blocker sets up
T_MAX = 8.0

# The seven searched knobs (RULES.md). Defaults are only a starting point.
KNOBS = dict(lw=0.15, v0=0.7, R=1.6, lr=2.0, k=0.6, d=0.4, ps=0.5)

# Everything fixed by hand.
FIXED = dict(
    dt=0.05,
    engage=1.1,  # centres this near are in contact
    body=0.7,  # closest two bodies may be
    sack=0.9,  # a free rusher this near the QB has him
    hold=0.8,  # rusher-to-blocker spacing in a block
    lose_rate=0.5,
    stun=0.7,
    trait_sd=0.7,
    back_trait=-1.0,
    w_edge=0.75,  # weight of speed-vs-feet in an edge match-up
    w_in=0.25,
    speed_bonus=0.04,  # top speed per speed point
    block_speed=4.5,
    block_acc=6.0,
    back_speed=6.0,
    back_acc=7.0,
    qb_speed=4.0,
    qb_acc=5.0,
    qb_start=-5.0,
    qb_set=-8.0,
)

# kind: 0 edge, 1 interior, 2 linebacker. (x, y, kind, label)
_E = [(-4.3, 1.0, 0, "LE"), (4.3, 1.0, 0, "RE")]
_I = [(-1.4, 1.0, 1, "LDT"), (1.4, 1.0, 1, "RDT")]
FRONTS = {
    3: [(-3.6, 1.0, 0, "LE"), (0.0, 1.0, 1, "NT"), (3.6, 1.0, 0, "RE")],
    4: [_E[0], _I[0], _I[1], _E[1]],
    5: [_E[0], _I[0], _I[1], _E[1], (2.2, 4.5, 2, "LB")],  # LB side flips per play
    6: [_E[0], _I[0], _I[1], _E[1], (-2.2, 4.5, 2, "LB1"), (2.2, 4.5, 2, "LB2")],
}
TOP = np.array([6.5, 5.5, 7.0], F)
ACC = np.array([7.0, 6.0, 7.0], F)


def draws(n: int, seed: int) -> dict:
    """All the dice for n plays. The same for any rush size and any setting."""
    g = np.random.default_rng(seed)
    return dict(
        tr=g.standard_normal((n, NR, 2)).astype(F),  # speed, power
        tb=g.standard_normal((n, NB, 2)).astype(F),  # feet, strength
        e_win=g.exponential(size=(n, NR)).astype(F),
        e_lose=np.cumsum(g.exponential(size=(n, NR, 24)), axis=2).astype(F),
        u_t=g.random(n).astype(F),
        e_esc=g.exponential(size=n).astype(F),
        u_sack=g.random((n, NR)).astype(F),  # does the rusher who reaches him bring him down
        side=(g.random(n) < 0.5),
    )


def _layout(n_rush: int, side: np.ndarray):
    """Start spots, kinds and who blocks whom, for every play (two mirror images)."""
    n = len(side)
    front = FRONTS[n_rush]
    pos = np.zeros((n, NR, 2), F)
    kind = np.zeros(NR, int)
    present = np.zeros(NR, bool)
    for i, (x, y, k, _) in enumerate(front):
        pos[:, i] = (x, y)
        kind[i], present[i] = k, True
    for i in range(n_rush, NR):
        pos[:, i] = (300 + 10 * i, 300)
    if n_rush == 5:
        pos[:, 4, 0] = np.where(side, -2.2, 2.2)
    prim = np.full((n, NR), -1)
    help_ = np.full((n, NR), -1)
    for s in (False, True):
        rows = side == s
        x = pos[rows][0, :n_rush, 0] if rows.any() else None
        if x is None:
            continue
        p, h = _assign(n_rush, x, s)
        prim[rows, :n_rush] = p
        help_[rows, :n_rush] = h
    return pos, kind, present, prim, help_


def _assign(n_rush: int, x: np.ndarray, s: bool):
    """The blocking rule: order-keeping match, spare men help, the back takes a linebacker."""
    from itertools import combinations

    left = list(range(n_rush))
    prim = [-1] * n_rush
    if n_rush == 6:
        back_man = 4 if s else 5  # the linebacker on the back's side
        prim[back_man] = 5
        left.remove(back_man)
    order = sorted(left, key=lambda i: x[i])
    best = min(
        combinations(range(5), len(order)),
        key=lambda c: sum(abs(x[r] - LINE_X[b]) for r, b in zip(order, c, strict=True)),
    )
    for r, b in zip(order, best, strict=True):
        prim[r] = b
    help_ = [-1] * n_rush
    for spare in [b for b in range(5) if b not in best]:
        open_ = [r for r in left if help_[r] < 0]
        # nearest teammate's man; ties go inside, then to this play's side
        r = min(
            open_,
            key=lambda r: (
                abs(LINE_X[prim[r]] - LINE_X[spare]),
                abs(x[r]),
                x[r] if s else -x[r],
            ),
        )
        help_[r] = spare
    return prim, help_


def _unit(v):
    return v / (np.sqrt((v * v).sum(-1, keepdims=True)) + 1e-6)


def _steer(pos, vel, want, top, acc, dt):
    """New velocity toward direction ``want`` at ``top`` speed, limited by burst."""
    goal = want * top[..., None]
    dv = goal - vel
    mag = np.sqrt((dv * dv).sum(-1)) + 1e-6
    step = np.minimum(1.0, acc * dt / mag)
    return vel + dv * step[..., None]


def t_win_init(n: int) -> np.ndarray:
    return np.full((n, NR), np.inf, F)


def run(
    n_rush: int,
    dr: dict,
    throw_q: np.ndarray,
    knobs: dict | None = None,
    *,
    dt: float | None = None,
    block_add: np.ndarray | None = None,
    hold_add: float = 0.0,
    record: bool = False,
) -> dict:
    """Simulate len(dr['u_t']) dropbacks. Knobs may be scalars or one value per play.

    ``throw_q`` is a sorted sample of real throw times; ``block_add`` (6 x 2) shifts blockers'
    feet and strength; ``hold_add`` makes the QB hold the ball that much longer.
    """
    f = FIXED
    dt = f["dt"] if dt is None else dt
    n = len(dr["u_t"])
    K = {**KNOBS, **(knobs or {})}
    K = {a: np.broadcast_to(np.asarray(v, F), (n,))[:, None] for a, v in K.items()}
    rp, kind, present, prim, helper = _layout(n_rush, dr["side"])
    rows = np.arange(n)[:, None]

    tr = dr["tr"] * F(f["trait_sd"])
    tb = dr["tb"] * F(f["trait_sd"])
    tb[:, 5] = f["back_trait"]
    if block_add is not None:
        tb = tb + np.asarray(block_add, F)[None]

    bp = np.zeros((n, NB, 2), F)
    for b, x in enumerate(LINE_X):
        bp[:, b] = (x, -1.0)
    side = dr["side"]
    bp[:, 5, 0] = np.where(side, -1.6, 1.6)
    bp[:, 5, 1] = f["qb_start"] - 1.0
    used_b = np.zeros(NB, bool)
    used_b[:5] = True
    if n_rush == 6:
        used_b[5] = True
    else:
        bp[:, 5] = (400, 400)
    rv, bv = np.zeros_like(rp), np.zeros_like(bp)
    qb = np.zeros((n, 2), F)
    qb[:, 1] = f["qb_start"]
    qv = np.zeros_like(qb)

    pres = np.broadcast_to(present, (n, NR))
    pr_i = np.where(prim < 0, 0, prim)
    hl_i = np.where(helper < 0, 0, helper)
    has_h = helper >= 0
    sp, po = tr[..., 0], tr[..., 1]
    feet, stren = tb[rows, pr_i, 0], tb[rows, pr_i, 1]
    w = np.where(kind == 0, f["w_edge"], f["w_in"]).astype(F)
    m = w * (sp - feet) + (1 - w) * (po - stren)
    rate_win = K["lw"] * np.exp(K["k"] * m)
    rate_lose = f["lose_rate"] * np.exp(-K["k"] * m)
    push = K["v0"] * np.exp(K["k"] * (po - stren) / 2)
    top_r = TOP[kind] * (1 + f["speed_bonus"] * sp)
    acc_r = np.broadcast_to(ACC[kind], (n, NR))
    top_b = np.array([f["block_speed"]] * 5 + [f["back_speed"]], F)
    acc_b = np.array([f["block_acc"]] * 5 + [f["back_acc"]], F)

    T = throw_q[np.minimum((dr["u_t"] * len(throw_q)).astype(int), len(throw_q) - 1)]
    T = np.maximum(T.astype(F) + F(hold_add), 0.6)
    release = T.copy()
    t_press = np.full(n, np.inf, F)
    t_sack = np.full(n, np.inf, F)
    done = np.zeros(n, bool)

    free = np.zeros((n, NR), bool)
    latched = np.zeros((n, NR), bool)
    h_latched = np.zeros((n, NR), bool)
    stun = np.zeros((n, NR), F)
    cum_w = np.zeros((n, NR), F)
    cum_l = np.zeros((n, NR), F)
    n_lose = np.zeros((n, NR), int)
    t_win = np.full((n, NR), np.inf, F)
    t_reach = np.full(n, -1)  # which rusher first pressured

    # Pairs that may not overlap: 6 rushers (0-5) and 6 blockers (6-11).
    pi, pj = np.triu_indices(NR + NB, 1)
    here = np.concatenate([present, used_b])
    pi, pj = pi[here[pi] & here[pj]], pj[here[pi] & here[pj]]
    mixed = (pi < NR) & (pj >= NR)
    ids = np.arange(n)  # which plays the working arrays hold
    E_win, E_lose, E_esc = dr["e_win"], dr["e_lose"], dr["e_esc"]
    R, lr, dd_ = K["R"], K["lr"][:, 0], K["d"]
    prim0, helper0 = prim, helper
    U, ps = dr["u_sack"], K["ps"]
    missed = np.zeros((n, NR), bool)  # reached the QB and whiffed; he is out of the play
    t_miss = np.full((n, NR), np.inf, F)
    final = dict(t_miss=t_miss.copy(), t_press=t_press.copy(), t_sack=t_sack.copy(), release=release.copy(),
                 t_win=t_win_init(n), first=np.full(n, -1))
    frames = [] if record else None

    steps = int(round(T_MAX / dt))
    for s in range(steps + 1):
        t = s * dt
        if not record and s % 4 == 0 and done.sum() > 0.25 * len(done):
            for name, val in (("t_press", t_press), ("t_sack", t_sack), ("release", release),
                              ("t_win", t_win), ("first", t_reach), ("t_miss", t_miss)):
                final[name][ids] = val
            keep = ~done
            (ids, rp, rv, bp, bv, qb, qv, pres, pr_i, hl_i, has_h, prim, helper, rate_win,
             rate_lose, push, top_r, acc_r, free, latched, h_latched, stun, cum_w, cum_l, n_lose,
             t_win, t_reach, t_press, t_sack, release, done, E_win, E_lose, E_esc, R, lr, dd_,
             side, U, ps, missed, t_miss) = (x[keep] for x in (
                ids, rp, rv, bp, bv, qb, qv, pres, pr_i, hl_i, has_h, prim, helper, rate_win,
                rate_lose, push, top_r, acc_r, free, latched, h_latched, stun, cum_w, cum_l,
                n_lose, t_win, t_reach, t_press, t_sack, release, done, E_win, E_lose, E_esc, R,
                lr, dd_, side, U, ps, missed, t_miss))
            n = len(ids)
            rows = np.arange(n)[:, None]
        # ---- has anything ended the play? ----
        done |= ~done & (t >= release)
        to_qb = qb[:, None] - rp
        dist_q = np.sqrt((to_qb * to_qb).sum(-1))
        live = ~done
        reach = live[:, None] & free & pres & ~missed & (dist_q < f["sack"])
        down = reach & (U < ps)
        missed |= reach & ~down
        t_miss = np.where(reach & ~down, t, t_miss).astype(F)
        hit = down.any(1)
        near = pres & (dist_q < R)
        first = live & near.any(1) & np.isinf(t_press)
        if first.any():
            t_press[first] = t
            t_reach[first] = near[first].argmax(1)
            # his timing is gone: he gets rid of it when he can, sooner or later than planned
            release[first] = t + E_esc[first] / lr[first]
        t_sack[hit] = t
        done |= hit
        if record:
            frames.append(
                dict(
                    t=t,
                    r=rp.copy(),
                    b=bp.copy(),
                    q=qb.copy(),
                    free=free.copy(),
                    latched=latched.copy(),
                    h_latched=h_latched.copy(),
                    stun=(stun > 0).copy(),
                    done=done.copy(),
                    missed=missed.copy(),
                )
            )
        if done.all():
            break

        # ---- contact and dice ----
        d_pr = bp[rows, pr_i] - rp
        new = pres & ~free & ~latched & live[:, None] & ((d_pr * d_pr).sum(-1) < f["engage"] ** 2)
        if new.any():
            back = 1 - f["engage"] / (np.sqrt((d_pr * d_pr).sum(-1)) + 1e-6)
            rp = rp + np.where(new[..., None], d_pr * back[..., None], 0).astype(F)
        latched |= new
        d_hl = bp[rows, hl_i] - rp
        h_latched |= has_h & pres & ~free & ((d_hl * d_hl).sum(-1) < (f["engage"] + 0.1) ** 2)
        dbl = np.where(h_latched, dd_, F(1))
        contest = (latched | h_latched) & (stun <= 0) & live[:, None]
        cum_w += np.where(contest, rate_win * dbl * dt, 0)
        cum_l += np.where(contest, rate_lose * dt, 0)
        stun = np.maximum(stun - dt, 0)
        win = contest & (cum_w >= E_win)
        free |= win
        t_win = np.where(win, t, t_win)
        latched &= ~win
        h_latched &= ~win
        lose = contest & ~win & (cum_l >= np.take_along_axis(E_lose, n_lose[..., None], 2)[..., 0])
        stun = np.where(lose, f["stun"], stun)
        n_lose = np.minimum(n_lose + lose, 23)

        # ---- movement ----
        # QB drops to his set point and stops.
        rv0, bv0, qv0 = rv, bv, qv.copy()
        gap = F(f["qb_set"]) - qb[:, 1]
        want_vy = np.clip(gap * 3.0, -f["qb_speed"], f["qb_speed"])
        qv[:, 1] += np.clip(want_vy - qv[:, 1], -f["qb_acc"] * dt * 2, f["qb_acc"] * dt)
        qb = qb + np.where(done[:, None], 0, (qv0 + qv) * F(dt / 2))

        u = _unit(qb[:, None] - rp)
        blocked = (latched | h_latched) & ~free
        # Rushers: run at the QB, going round any blocker in the way.
        rel = bp[:, None] - rp[:, :, None]  # n, rusher, blocker, 2
        ahead = (rel * u[:, :, None]).sum(-1)
        perp = np.stack([-u[..., 1], u[..., 0]], -1)
        side_ = (rel * perp[:, :, None]).sum(-1)
        own = (np.arange(NB)[None, None] == prim[:, :, None]) & ~free[:, :, None]
        block = (ahead > 0) & (ahead < 1.6) & (np.abs(side_) < 0.9) & ~own
        away = np.where(side_ > 0, -1.0, 1.0) * np.clip(1.0 - np.abs(side_) / 0.9, 0.3, 1.0)
        turn = (np.where(block, away, 0.0) * np.where(block, 1.6 - ahead, 0.0)).sum(-1)
        want = _unit(u + perp * np.clip(turn, -1.5, 1.5)[..., None])
        rv_new = _steer(rp, rv, want.astype(F), top_r, acc_r, dt)
        slow = np.where(stun > 0, F(0), push * np.where(h_latched, dd_, F(1)))
        rv = np.where(blocked[..., None], u * slow[..., None], rv_new).astype(F)
        rv = np.where((~pres | done[:, None] | missed)[..., None], 0, rv).astype(F)

        # Blockers: get between the man and the QB.
        b_goal = bp.copy()
        chase = np.zeros((n, NB), bool)
        engaged_b = np.zeros((n, NB), bool)
        for who, helping in ((prim, False), (helper, True)):
            ri, k_ = np.nonzero(who >= 0)
            b = who[ri, k_]
            man = rp[ri, k_]
            uu = u[ri, k_]
            is_free = free[ri, k_]
            on = (h_latched if helping else latched)[ri, k_]
            # point where the line from rusher to QB crosses the set depth
            depth = np.clip((man[:, 1] - SET_Y[b]) / np.maximum(-uu[:, 1], 0.2), f["hold"], None)
            goal = man + uu * depth[:, None]
            if helping:
                sgn = np.sign(bp[ri, b, 0] - man[:, 0] + 1e-3)
                close = man + uu * 0.5 + np.stack([sgn * 0.75, np.zeros_like(sgn)], -1)
                goal = np.where(on[:, None], close, goal + np.stack([sgn * 0.5, sgn * 0], -1))
            else:
                goal = np.where(on[:, None], man + uu * f["hold"], goal)
            goal = np.where(is_free[:, None], man, goal)  # beaten: chase
            b_goal[ri, b] = goal
            chase[ri, b] = is_free
            engaged_b[ri, b] = on
        to = b_goal - bp
        far = np.sqrt((to * to).sum(-1))
        top = np.where(chase, 2.0, top_b[None])
        want_v = _unit(to) * np.minimum(top, far * 5.0)[..., None]
        dv = want_v - bv
        mag = np.sqrt((dv * dv).sum(-1)) + 1e-6
        acc = np.where(engaged_b, 30.0, acc_b[None])
        bv = (bv + dv * np.minimum(1.0, acc * dt / mag)[..., None]).astype(F)
        bv = np.where((~used_b[None] | done[:, None])[..., None], 0, bv).astype(F)

        # a free rusher slides round a blocker he is touching instead of running into him
        gap_b = bp[:, None] - rp[:, :, None]  # n, rusher, blocker, 2
        gd = np.sqrt((gap_b * gap_b).sum(-1)) + 1e-6
        near_b = (gd < f["body"] + 0.1) & free[:, :, None]
        if near_b.any():
            for b in range(NB):
                unit_b = gap_b[:, :, b] / gd[:, :, b, None]
                inward = (rv * unit_b).sum(-1)
                turn_ = near_b[:, :, b] & (inward > 0)
                if not turn_.any():
                    continue
                # keep his speed, point it along the blocker's side (the side he is already on)
                tan = np.stack([-unit_b[..., 1], unit_b[..., 0]], -1)
                tan *= np.where((rv * tan).sum(-1) >= 0, F(1), F(-1))[..., None]
                speed_ = np.sqrt((rv * rv).sum(-1))[..., None]
                rv = np.where(turn_[..., None], tan * speed_, rv).astype(F)

        moving = ~done[:, None, None]
        rp = rp + np.where((blocked | missed)[..., None], rv, (rv0 + rv) / 2) * moving * F(dt)
        bp = bp + (bv0 + bv) * moving * F(dt / 2)

        # ---- nobody runs through anybody ----
        allp = np.concatenate([rp, bp], 1)
        loose = np.concatenate([free, np.zeros((n, NB), bool)], 1)
        rows_c = np.flatnonzero(~done)
        for _ in range(3):
            sub = allp[rows_c]
            diff = sub[:, pj] - sub[:, pi]
            d2 = (diff * diff).sum(-1)
            row, pair = np.nonzero(d2 < f["body"] ** 2)
            if not len(row):
                break
            dist = np.sqrt(d2[row, pair]) + 1e-6
            push_v = diff[row, pair] * ((f["body"] - dist) / dist)[:, None]
            real_row = rows_c[row]
            # a free rusher does the moving when he meets a blocker
            share = np.where(mixed[pair] & loose[real_row, pi[pair]], F(1), F(0.5))
            at_i = real_row * (NR + NB) + pi[pair]
            at_j = real_row * (NR + NB) + pj[pair]
            for c in (0, 1):
                flat = np.bincount(at_i, -push_v[:, c] * share, n * (NR + NB))
                flat += np.bincount(at_j, push_v[:, c] * (1 - share), n * (NR + NB))
                allp[..., c] += flat.reshape(n, NR + NB).astype(F)
            rows_c = rows_c[np.unique(row)]
        rp, bp = allp[:, :NR], allp[:, NR:]

        # the QB has a body too: once pressured he gives ground rather than let a man stand in him
        # (free rushers are left out, since reaching him is the sack die)
        hot = ~done & np.isfinite(t_press)
        if hot.any():
            solid = np.concatenate([(pres & ~free) | missed, np.ones((n, NB), bool)], 1)
            away = qb[:, None] - allp
            d = np.sqrt((away * away).sum(-1)) + 1e-6
            over = np.where(solid & hot[:, None], np.maximum(f["body"] - d, 0), 0)
            qb = (qb + (away * (over / d)[..., None]).sum(1)).astype(F)

    for name, val in (("t_press", t_press), ("t_sack", t_sack), ("release", release),
                      ("t_win", t_win), ("first", t_reach), ("t_miss", t_miss)):
        final[name][ids] = val
    t_press, t_sack, release = final["t_press"], final["t_sack"], final["release"]
    t_win, t_reach, prim, helper = final["t_win"], final["first"], prim0, helper0
    sack = np.isfinite(t_sack)
    out = dict(
        pressure=np.isfinite(t_press),
        sack=sack,
        time=np.where(sack, t_sack, np.minimum(release, T_MAX)),
        T=T,
        t_press=t_press,
        first=t_reach,
        t_win=t_win,
        t_miss=final["t_miss"],
        prim=prim,
        helper=helper,
        traits_r=tr,
        traits_b=tb,
    )
    if record:
        out["frames"] = frames
    return out


BINS = np.array([0, 2.0, 2.5, 3.0, 4.0, np.inf])


def summary(
    out: dict, shape: tuple[int, int] | None = None, scramble: tuple[float, float] = (0.0, 0.0)
) -> np.ndarray:
    """Pressure rate, sack rate, five curve bins and the five bins' play counts.

    With ``shape=(settings, plays)`` gives one row per setting. ``scramble`` is the share of
    pressured and of unpressured non-sack plays that are runs, which the curve leaves out.
    """
    shape = shape or (1, len(out["sack"]))
    pr = out["pressure"].reshape(shape)
    sk = out["sack"].reshape(shape)
    tm = out["time"].reshape(shape)
    cols = [pr.mean(1), sk.mean(1)]
    counts = []
    for lo, hi in zip(BINS[:-1], BINS[1:], strict=True):
        m = (tm >= lo) & (tm < hi) & ~sk
        hot = (pr & m).sum(1) * (1 - scramble[0])
        c = hot + (~pr & m).sum(1) * (1 - scramble[1])
        cols.append(hot / np.maximum(c, 1))
        counts.append(c)
    return np.stack(cols + counts, 1)
