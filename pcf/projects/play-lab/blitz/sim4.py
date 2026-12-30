"""A copy of ../explore/sim3.py for the blitz fix. Version 1.2's own file is left as it was.

Added arguments: ``lane`` turns on the blitz fix (lane.py); for tests, ``start`` moves a rusher's
starting spot and ``ghost`` lets one pass through every body. With none of them this is sim3
(test_sim4.py checks it). Extra outputs: ``depth`` (yards behind the line at a sack), ``switches``
and ``free_man`` (lane changes, and who was ever free).
"""

from __future__ import annotations

import numpy as np
import sim
from lane import aim
from sim import (
    FIXED,
    LINE_X,
    NB,
    NR,
    SET_Y,
    T_MAX,
    F,
    _layout,
    _unit,
    summary,
)
from speeds import forty, motion

__all__ = ["ACC", "FIX2", "KNOBS", "TOP", "draws", "run", "summary"]

KNOBS = dict(lw=0.1, v0=1.5, R=1.6, lr=2.0, k=0.6, d=0.4, ps=0.7, bust=0.08, snap=0.1)
_M = {role: motion(t) for role, t in forty().items()}
TOP = np.array([_M[r][0] for r in ("edge", "interior", "linebacker")], F)
ACC = np.array([_M[r][1] for r in ("edge", "interior", "linebacker")], F)
_B = ["tackle", "guard_center", "guard_center", "guard_center", "tackle", "back"]
BLOCK_TOP = np.array([_M[r][0] for r in _B], F)
BLOCK_ACC = np.array([_M[r][1] for r in _B], F)
FIX2 = dict(
    brake=10.0,  # yd/s², fastest a man slows or changes direction by choice
    jolt=30.0,  # yd/s², fastest contact can change his speed
    approach=8.0,  # yd/s², a man closes on another no faster than he could stop from at this rate
    react=0.25,  # s from first seeing his man to moving for him
    field=-0.17,  # sees ahead and beside: cosine of 100 degrees from straight downfield
    hide=0.35,  # yd, a body this near the line of sight hides the man
    back=0.65,  # a blocker sliding or backpedalling: share of his running speed
    late=0.75,  # s from first seeing an unblocked rusher to turning after him
)
N = NR + NB + 1  # rushers, blockers, QB


def draws(n: int, seed: int) -> dict:
    """Version 1's dice, plus those for busts and snap wins from a stream of their own."""
    g = np.random.default_rng([seed, 12])
    return dict(
        sim.draws(n, seed),
        u_bust=g.random(n).astype(F),
        u_who=g.random(n).astype(F),
        u_extra=g.random((n, NR)).astype(F),
        u_snap=g.random((n, NR)).astype(F),
    )


def _unblocked(n_rush: int, dr: dict, bust: np.ndarray) -> np.ndarray:
    """Which rushers nobody takes at the snap: one roll, plus one for each man beyond four."""
    n = len(dr["u_bust"])
    out = np.zeros((n, NR), bool)
    who = np.minimum((dr["u_who"] * n_rush).astype(int), n_rush - 1)
    out[np.arange(n), who] = dr["u_bust"] < bust[:, 0]
    out[:, 4:n_rush] |= dr["u_extra"][:, 4:n_rush] < bust
    return out


def _visible(bp, rp, who, allp, here):
    """Can each blocker slot's man be seen? (n, NR) for the rushers' blockers ``who``."""
    n = len(rp)
    rows = np.arange(n)[:, None]
    b = np.where(who < 0, 0, who)
    eye = bp[rows, b]
    line = rp - eye
    length2 = (line * line).sum(-1) + 1e-9
    ahead = line[..., 1] / np.sqrt(length2) >= FIX2["field"]
    rel = allp[:, None, : NR + NB] - eye[:, :, None]  # n, rusher, body, 2
    along = (rel * line[:, :, None]).sum(-1) / length2[..., None]
    off = rel - along[..., None] * line[:, :, None]
    block = ((off * off).sum(-1) < FIX2["hide"] ** 2) & (along > 0.05) & (along < 0.95)
    block &= here[None, None, : NR + NB]
    block &= np.arange(NR + NB)[None, None] != (NR + b)[:, :, None]  # not himself
    block &= np.arange(NR + NB)[None, None] != np.arange(NR)[None, :, None]  # nor the man
    return (who >= 0) & ahead & ~block.any(-1)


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
    start: dict | None = None,
    ghost: tuple = (),
    lane: bool = False,
    loose: bool = False,  # count a man nobody blocks as free (the 2026-12-30 bug fix; pocket 1.6)
) -> dict:
    """Simulate len(dr['u_t']) dropbacks. Same arguments and outputs as ``sim.run``."""
    f, g = FIXED, FIX2
    dt = f["dt"] if dt is None else dt
    n = len(dr["u_t"])
    K = {**KNOBS, **(knobs or {})}
    K = {a: np.broadcast_to(np.asarray(v, F), (n,))[:, None] for a, v in K.items()}
    rp, kind, present, prim, helper = _layout(n_rush, dr["side"])
    rows = np.arange(n)[:, None]
    if start:  # {rusher slot: (x, y)}; x is on the side the slot already stands on
        rp = rp.copy()
        for i, (x, y) in start.items():
            rp[:, i, 0] = np.where(rp[:, i, 0] < 0, -abs(x), abs(x))
            rp[:, i, 1] = y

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
    used_b = np.arange(NB) < (6 if n_rush == 6 else 5)
    if n_rush != 6:
        bp[:, 5] = (400, 400)
    qp = np.zeros((n, 1, 2), F)
    qp[:, :, 1] = f["qb_start"]
    pos = np.concatenate([rp, bp, qp], 1)  # n, N, 2
    vel = np.zeros_like(pos)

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
    top_b = BLOCK_TOP * F(g["back"])  # facing his man
    acc_b = BLOCK_ACC
    top_r = (TOP[kind] * (1 + f["speed_bonus"] * sp)).astype(F)
    top = np.concatenate(
        [top_r, np.broadcast_to(BLOCK_TOP, (n, NB)), np.full((n, 1), f["qb_speed"], F)], 1
    )
    burst = np.concatenate(
        [
            np.broadcast_to(ACC[kind], (n, NR)),
            np.broadcast_to(acc_b, (n, NB)),
            np.full((n, 1), f["qb_acc"], F),
        ],
        1,
    ).astype(F)
    # a held man pushes no faster than he, or the man in front of him, can move
    push = np.minimum(K["v0"] * np.exp(K["k"] * (po - stren) / 2), np.minimum(top_r, top_b[pr_i]))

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
    first_r = np.full(n, -1)
    missed = np.zeros((n, NR), bool)
    t_miss = np.full((n, NR), np.inf, F)
    seen = np.full((n, NR, 2), np.inf, F)  # when the man's blocker and helper first saw him
    loose0 = _unblocked(n_rush, dr, K["bust"]) & present
    quick = (kind == 1) & (dr["u_snap"] < K["snap"]) & present & ~loose0
    if loose:
        free = loose0.copy()
    touched = np.zeros((n, NR), bool)  # a blocker has had him
    clean = np.zeros(n, bool)  # pressure came from a man no blocker had touched

    pi, pj = np.triu_indices(N, 1)
    here = np.concatenate([present, used_b, [True]])
    pi, pj = pi[here[pi] & here[pj]], pj[here[pi] & here[pj]]
    free_of = ~(np.isin(pi, ghost) | np.isin(pj, ghost))
    pi, pj = pi[free_of], pj[free_of]
    with_qb = pj == N - 1

    ids = np.arange(n)
    E_win, E_lose, E_esc = dr["e_win"], dr["e_lose"], dr["e_esc"]
    R, lr, dbl_k = K["R"], K["lr"][:, 0], K["d"]
    U, ps = dr["u_sack"], K["ps"]
    prim0, helper0 = prim, helper
    sack_y = np.full(n, np.nan, F)
    held = np.full((n, NR), np.nan, F)
    switches = np.zeros((n, NR), int)
    free_man = np.zeros((n, NR), bool)
    keep_names = (
        "t_press", "t_sack", "release", "t_win", "first_r", "t_miss", "clean",
        "sack_y", "switches", "free_man",
    )
    final = dict(
        t_press=t_press.copy(),
        t_sack=t_sack.copy(),
        release=release.copy(),
        t_win=t_win.copy(),
        first_r=first_r.copy(),
        t_miss=t_miss.copy(),
        clean=clean.copy(),
        sack_y=sack_y.copy(),
        switches=switches.copy(),
        free_man=free_man.copy(),
    )
    frames = [] if record else None

    steps = int(round(T_MAX / dt))
    for s in range(steps + 1):
        t = s * dt
        if not record and s % 4 == 0 and done.sum() > 0.25 * len(done):
            now = (t_press, t_sack, release, t_win, first_r, t_miss, clean, sack_y, switches, free_man)
            for name, val in zip(keep_names, now, strict=True):
                final[name][ids] = val
            keep = ~done
            (ids, pos, vel, pres, pr_i, hl_i, has_h, prim, helper, rate_win, rate_lose, push, top,
             burst, free, latched, h_latched, stun, cum_w, cum_l, n_lose, t_win, first_r, t_press,
             t_sack, release, done, E_win, E_lose, E_esc, R, lr, dbl_k, U, ps, missed, t_miss,
             seen, loose0, quick, touched, clean, sack_y, held, switches, free_man) = (x[keep] for x in (
                ids, pos, vel, pres, pr_i, hl_i, has_h, prim, helper, rate_win, rate_lose, push,
                top, burst, free, latched, h_latched, stun, cum_w, cum_l, n_lose, t_win, first_r,
                t_press, t_sack, release, done, E_win, E_lose, E_esc, R, lr, dbl_k, U, ps, missed,
                t_miss, seen, loose0, quick, touched, clean, sack_y, held, switches, free_man))
            n = len(ids)
            rows = np.arange(n)[:, None]
        rp, bp, qb = pos[:, :NR], pos[:, NR : NR + NB], pos[:, -1]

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
            first_r[first] = near[first].argmax(1)
            clean[first] = ~touched[first, first_r[first]]
            release[first] = t + E_esc[first] / lr[first]
        t_sack[hit] = t
        sack_y[hit] = -qb[hit, 1]
        done |= hit
        if record:
            frames.append(
                dict(
                    t=t,
                    r=rp.copy(),
                    b=bp.copy(),
                    q=qb.copy(),
                    v=vel.copy(),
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

        # ---- who has seen whom ----
        if t < 4.0:
            for slot, who in enumerate((prim, helper)):
                look = np.isinf(seen[..., slot]) & (who >= 0)
                if look.any():
                    vis = _visible(bp, rp, who, pos, here)
                    seen[..., slot] = np.where(look & vis, t, seen[..., slot])

        # ---- contact and dice (as version 1) ----
        known = ~loose0  # a missed block is missed: nobody gets hold of him this play
        d_pr = bp[rows, pr_i] - rp
        met = pres & ~free & live[:, None] & ((d_pr * d_pr).sum(-1) < f["engage"] ** 2) & known
        beat = met & quick  # first contact, and he is through
        free |= beat
        t_win = np.where(beat, t, t_win)
        latched |= met & ~beat
        d_hl = bp[rows, hl_i] - rp
        near_h = (d_hl * d_hl).sum(-1) < (f["engage"] + 0.1) ** 2
        h_latched |= has_h & pres & ~free & near_h & known & ~quick
        touched |= met | h_latched
        dbl = np.where(h_latched, dbl_k, F(1))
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

        # ---- what each man wants to do ----
        want = np.zeros_like(pos)
        u = _unit(qb[:, None] - rp)
        blocked = (latched | h_latched) & ~free
        rel = bp[:, None] - rp[:, :, None]
        ahead = (rel * u[:, :, None]).sum(-1)
        perp = np.stack([-u[..., 1], u[..., 0]], -1)
        side_ = (rel * perp[:, :, None]).sum(-1)
        own = (np.arange(NB)[None, None] == prim[:, :, None]) & ~(free | quick | loose0)[:, :, None]
        in_way = (ahead > 0) & (ahead < 1.6) & (np.abs(side_) < 0.9) & ~own
        away = np.where(side_ > 0, -1.0, 1.0) * np.clip(1.0 - np.abs(side_) / 0.9, 0.3, 1.0)
        turn = (np.where(in_way, away, 0.0) * np.where(in_way, 1.6 - ahead, 0.0)).sum(-1)
        if ghost:  # a test: nothing to steer around
            turn[:, list(ghost)] = 0
        go = _unit(u + perp * np.clip(turn, -1.5, 1.5)[..., None]) * top[:, :NR, None]
        if lane:  # a free man heads for a clear way through
            row, who = np.nonzero((free | loose0) & pres & ~missed & live[:, None])
            if len(row):
                on_field = np.repeat(here[None, : NR + NB], len(row), 0)
                on_field[np.arange(len(row)), who] = False
                spot, held[row, who], changed = aim(
                    pos[row, who], pos[row, : NR + NB], on_field, qb[row], held[row, who]
                )
                go[row, who] = _unit(spot - pos[row, who]) * top[row, who][:, None]
                switches[row, who] += changed
                free_man[row, who] = True
        slow = np.where(stun > 0, F(0), push * np.where(h_latched, dbl_k, F(1)))
        want[:, :NR] = np.where(blocked[..., None], u * slow[..., None], go)
        want[:, :NR] *= (pres & ~missed)[..., None]

        b_goal = np.zeros_like(bp)
        b_goal[:, :5, 0] = LINE_X
        b_goal[:, :5, 1] = SET_Y[:5]
        b_goal[:, 5] = bp[:, 5]
        lead = np.zeros_like(bp)  # the man's own speed, so a blocker keeps pace with him
        chase = np.zeros((n, NB), bool)
        for slot, (who, helping) in enumerate(((prim, False), (helper, True))):
            ri, k_ = np.nonzero(who >= 0)
            b = who[ri, k_]
            man = rp[ri, k_]
            uu = u[ri, k_]
            is_free = free[ri, k_]
            on = (h_latched if helping else latched)[ri, k_]
            wait = np.where(loose0[ri, k_], g["late"], g["react"])
            knows = on | (t >= seen[ri, k_, slot] + wait)
            depth = np.clip((man[:, 1] - SET_Y[b]) / np.maximum(-uu[:, 1], 0.2), f["hold"], None)
            goal = man + uu * depth[:, None]
            if helping:
                sgn = np.sign(bp[ri, b, 0] - man[:, 0] + 1e-3)
                close = man + uu * 0.5 + np.stack([sgn * 0.75, np.zeros_like(sgn)], -1)
                goal = np.where(on[:, None], close, goal + np.stack([sgn * 0.5, sgn * 0], -1))
            else:
                goal = np.where(on[:, None], man + uu * f["hold"], goal)
            goal = np.where(is_free[:, None], man, goal)
            b_goal[ri, b] = np.where(knows[:, None], goal, b_goal[ri, b])
            chase[ri, b] = is_free & knows
            lead[ri, b] = np.where(on[:, None], vel[ri, k_], lead[ri, b])
        to = b_goal - bp
        far = np.sqrt((to * to).sum(-1))
        cap = np.where(chase, BLOCK_TOP[None], top_b[None])
        speed = np.minimum(np.minimum(cap, far * 4.0), np.sqrt(2 * g["brake"] * far))
        want[:, NR : NR + NB] = (_unit(to) * speed[..., None] + lead) * used_b[None, :, None]
        gap = F(f["qb_set"]) - qb[:, 1]
        want[:, -1, 1] = np.sign(gap) * np.minimum(
            f["qb_speed"], np.minimum(np.abs(gap) * 3.0, np.sqrt(2 * g["brake"] * np.abs(gap)))
        )

        # ---- speeding up, braking, turning ----
        dv = want - vel
        speeding = ((dv * vel).sum(-1) >= 0) & ((want * want).sum(-1) > (vel * vel).sum(-1))
        limit = np.where(speeding, burst, g["brake"]) * F(dt)
        mag = np.sqrt((dv * dv).sum(-1)) + 1e-9
        new = vel + dv * np.minimum(1, limit / mag)[..., None]

        # ---- contact: no one closes faster than he could stop from ----
        loose = np.zeros((n, N), bool)
        loose[:, :NR] = free & ~missed
        hot = np.isfinite(t_press)
        sep = pos[:, pj] - pos[:, pi]
        dist = np.sqrt((sep * sep).sum(-1)) + 1e-9
        room = dist - f["body"]
        allow = np.where(
            room > 0, np.sqrt(2 * g["approach"] * np.maximum(room, 0)), room * 3.0
        ).astype(F)
        # a free rusher and the QB are meant to meet; the QB gives way only once pressured
        skip = with_qb[None] & (~hot[:, None] | loose[:, pi])
        reachable = (room < 3.0) & ~skip & ~done[:, None]
        nrm = sep / dist[..., None]
        busy = np.flatnonzero(reachable.any(0))
        for _ in range(3):
            worst = 0.0
            for p_ in busy:  # one pair at a time, so a correction is seen by the next
                i_, j_ = pi[p_], pj[p_]
                closing = ((new[:, i_] - new[:, j_]) * nrm[:, p_]).sum(-1)
                row = np.flatnonzero(reachable[:, p_] & (closing > allow[:, p_]))
                if not len(row):
                    continue
                over = closing[row] - allow[row, p_]
                worst = max(worst, float(over.max()))
                if with_qb[p_]:
                    share = 0.0  # the QB gives way
                else:  # the man doing the charging is the one stopped
                    toward_i = np.maximum((new[row, i_] * nrm[row, p_]).sum(-1), 0)
                    toward_j = np.maximum(-(new[row, j_] * nrm[row, p_]).sum(-1), 0)
                    share = (toward_i + 1e-3) / (toward_i + toward_j + 2e-3)
                    share = share.astype(F)[:, None]
                if i_ < NR <= j_ < N - 1:  # a snap winner: the blocker gives way
                    share = np.where(quick[row, i_][:, None], 0.0, share).astype(F)
                dv_c = nrm[row, p_] * over[:, None]
                new[row, i_] -= (dv_c * share).astype(F)
                new[row, j_] += (dv_c * (1 - share)).astype(F)
            if worst < 0.05:
                break

        # ---- the hard limits, last ----
        dv = new - vel
        mag = np.sqrt((dv * dv).sum(-1)) + 1e-9
        new = vel + dv * np.minimum(1, g["jolt"] * dt / mag)[..., None]
        fast = np.sqrt((new * new).sum(-1)) + 1e-9
        new = (new * np.minimum(1, top / fast)[..., None]).astype(F)
        new = np.where((done[:, None] | ~here[None])[..., None], 0, new).astype(F)
        old = np.where(done[:, None, None], 0, vel)
        pos = pos + (old + new) * F(dt / 2)
        vel = new

    now = (t_press, t_sack, release, t_win, first_r, t_miss, clean, sack_y, switches, free_man)
    for name, val in zip(keep_names, now, strict=True):
        final[name][ids] = val
    t_press, t_sack = final["t_press"], final["t_sack"]
    sack = np.isfinite(t_sack)
    out = dict(
        pressure=np.isfinite(t_press),
        sack=sack,
        time=np.where(sack, t_sack, np.minimum(final["release"], T_MAX)),
        T=T,
        t_press=t_press,
        first=final["first_r"],
        t_win=final["t_win"],
        t_miss=final["t_miss"],
        unblocked=final["clean"],
        depth=final["sack_y"],
        switches=final["switches"],
        free_man=final["free_man"],
        prim=prim0,
        helper=helper0,
        traits_r=tr,
        traits_b=tb,
    )
    if record:
        out["frames"] = frames
    return out
