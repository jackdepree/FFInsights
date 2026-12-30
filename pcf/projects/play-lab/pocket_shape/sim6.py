"""Version 1.3b (RULES_SHAPE2.md): sim5 with a pass set, a corner that must be turned, the new miss
rule and one hitch step. With ``on=()`` it is sim3 (test_sim6.py checks it). Numbers in shape2.py.
"""

from __future__ import annotations

import numpy as np
import shape as h
import shape2 as h2
import shape3 as h3
import shape4 as h4
import shape5 as h5
import shape6 as h6
import shape7 as h7
import sim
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
    on: tuple = (),
) -> dict:
    """Simulate len(dr['u_t']) dropbacks. Same arguments and outputs as ``sim.run``."""
    f, g = FIXED, FIX2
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
    loose0_all = loose0.copy()
    if "loose" in on:  # 1.6 (RULES_SHAPE8.md): nobody took him, so he is free from the snap
        free = loose0.copy()
    quick = (kind == 1) & (dr["u_snap"] < K["snap"]) & present & ~loose0
    touched = np.zeros((n, NR), bool)  # a blocker has had him
    clean = np.zeros(n, bool)  # pressure came from a man no blocker had touched

    pi, pj = np.triu_indices(N, 1)
    here = np.concatenate([present, used_b, [True]])
    pi, pj = pi[here[pi] & here[pj]], pj[here[pi] & here[pj]]
    with_qb = pj == N - 1

    ids = np.arange(n)
    E_win, E_lose, E_esc = dr["e_win"], dr["e_lose"], dr["e_esc"]
    R, lr, dbl_k = K["R"], K["lr"][:, 0], K["d"]
    U, ps = dr["u_sack"], K["ps"]
    prim0, helper0 = prim, helper
    PATH, RIDE, MOVE, SET, PAST, AGAIN, QBM = (c in on for c in h2.CHANGES)
    PUSH, RIDDEN = "push" in on, "ridden" in on
    BEND = "bend" in on  # read here: the loop below reuses the name ``on``
    RETRY = "retry" in on
    LATE, HEADON, DODGE = (c in on for c in ("late", "headon", "dodge"))  # 1.0 (RULES_SHAPE11.md)
    d5 = h2.draws(n, 1) if "u_slight" not in dr else dr
    path = h2.pick_path(d5["u_path"], kind) if PATH else np.zeros((n, NR), int)
    again_u = d5["u_again"]
    sign = np.where(rp[..., 0] >= 0, 1.0, -1.0).astype(F)
    turned = np.zeros((n, NR), bool)
    down_until = np.full((n, NR), np.inf, F)
    tries = np.zeros((n, NR), int)
    saw = np.zeros((n, NR), bool)
    kinds = kind
    m_all = w * (sp - feet) + (1 - w) * (po - stren)
    ride_speed = (h.CONTACT * np.exp(h.K * m_all / 2)).astype(F)
    push_in = (h3.PUSH_EVEN * np.exp(h.K * m_all / 2)).astype(F)
    width = np.where(
        (kind[None] == 0) & MOVE, np.clip(h.CORNER - 0.5 * (sp - feet), 1.5, 3.5), h.CORNER
    ).astype(F)
    width = np.abs(rp[..., 0]) + width - h.CORNER  # up the field at his own width, then turn
    slight_u = d5["u_slight"]
    cool = np.zeros((n, NR), bool)  # just missed: can't try again until he has been away
    miss_at = np.full((n, NR), np.nan, F)
    again_at = np.full((n, NR), -np.inf, F)  # 1.8: when a man who missed may try again
    late_r = K["late"][:, 0] if LATE else np.zeros(n, F)  # per second, in an even match
    psf = K["psf"] if HEADON else K["ps"]  # the first try of a man nobody blocked
    e_late = dr["e_late"] if LATE else np.zeros((n, NR), F)
    lateh = np.zeros((n, NR), F)  # the late die, run so far
    u_dodge = dr["u_dodge"] if DODGE else np.zeros((n, NR, 5), F)
    past_until = np.zeros((n, NR), F)  # he carries on past until then
    past_dir = np.zeros((n, NR, 2), F)
    step_until = np.zeros(n, F)  # the QB steps aside until then
    step_dir = np.zeros((n, 2), F)
    back_gap = np.full((n, NR), np.nan, F)  # first return after a miss
    stepped = np.zeros(n, bool)
    TURN, OUT_, ESC, AROUND = (c in on for c in ("turn", "out", "escape", "around"))
    gone = np.zeros((n, NR), bool)  # too far behind him to matter
    esc = np.zeros(n, F)  # 0 in the pocket, else the side he left by
    t_esc = np.full(n, np.inf, F)
    stuck = np.zeros((n, NR), F)  # s spent getting nowhere with nobody holding him
    going = np.zeros((n, NR), F)  # s left of stepping round
    way = np.zeros((n, NR), F)
    EARLY, ANCHORED, CHOOSE, SHALLOW_, CHASE = (c in on for c in ("early", "anchor", "choose", "shallow", "chase"))
    past_by = h5.SHALLOW if SHALLOW_ else h2.PAST_QB
    turn_at = h5.SHALLOW if SHALLOW_ else h4.TURN_AT
    warn = np.zeros(n, F)  # s he has been under threat
    AFTER = "after" in on
    planted = np.zeros((n, NR), bool)  # has planted and turned, once
    plant = np.zeros((n, NR), F)  # s the foot has been down
    COST, COUNTER = "cost" in on, "counter" in on
    through = np.zeros((n, NR), F)  # until when getting through a block still slows him
    lane_t = np.zeros((n, NR), F)  # s the inside has been open
    t_counter = np.full((n, NR), np.inf, F)
    quick_all = quick.copy()
    PICK = "decide" in on  # 1.9 (RULES_SHAPE12.md): he picks what to do at first pressure
    knob = lambda k, d: np.broadcast_to(np.asarray(K.get(k, d), F).reshape(-1), (n,)).astype(F)
    q_dec, q_hot, q_bail = knob("q", 0.5), knob("hot", 0.3), knob("bail", 2.0)
    q_after = knob("after", 0.0)  # added to every pressured ball (RULES_FREEZE.md)
    u_choice = dr["u_choice"] if PICK else np.zeros(n, F)
    e_bail = dr["e_bail"] if PICK else np.zeros(n, F)
    act = np.full(n, -1)  # 0 throws early, 1 steps or slides, 2 bails, 3 holds
    move_to = np.zeros((n, 2), F)
    keep_names = ("t_press", "t_sack", "release", "t_win", "first_r", "t_miss", "clean", "miss_at", "back_gap", "t_esc", "t_counter", "sack_by", "choice")
    final = dict(
        t_press=t_press.copy(),
        t_sack=t_sack.copy(),
        release=release.copy(),
        t_win=t_win.copy(),
        first_r=first_r.copy(),
        t_miss=t_miss.copy(),
        clean=clean.copy(),
        miss_at=miss_at.copy(),
        back_gap=back_gap.copy(),
        t_esc=t_esc.copy(),
        t_counter=t_counter.copy(),
        sack_by=np.full(n, -1),
        choice=np.full(n, -1),
    )
    sack_by = np.full(n, -1)  # the rusher who made the sack
    frames = [] if record else None

    steps = int(round(T_MAX / dt))
    for s in range(steps + 1):
        t = s * dt
        if not record and s % 4 == 0 and done.sum() > 0.25 * len(done):
            now = (t_press, t_sack, release, t_win, first_r, t_miss, clean, miss_at, back_gap, t_esc, t_counter, sack_by, act)
            for name, val in zip(keep_names, now, strict=True):
                final[name][ids] = val
            keep = ~done
            (ids, pos, vel, pres, pr_i, hl_i, has_h, prim, helper, rate_win, rate_lose, push, top,
             burst, free, latched, h_latched, stun, cum_w, cum_l, n_lose, t_win, first_r, t_press,
             t_sack, release, done, E_win, E_lose, E_esc, R, lr, dbl_k, U, ps, missed, t_miss,
             seen, loose0, quick, touched, clean, path, again_u, sign, turned, down_until, tries, saw, ride_speed, width, slight_u, cool, miss_at, back_gap, stepped, gone, esc, t_esc, stuck, going, way, push_in, warn, planted, plant, through, lane_t, t_counter, again_at, sack_by, late_r, psf, e_late, lateh, u_dodge, past_until, past_dir, step_until, step_dir, q_dec, q_hot, q_bail, u_choice, e_bail, act, move_to, q_after) = (x[keep] for x in (
                ids, pos, vel, pres, pr_i, hl_i, has_h, prim, helper, rate_win, rate_lose, push,
                top, burst, free, latched, h_latched, stun, cum_w, cum_l, n_lose, t_win, first_r,
                t_press, t_sack, release, done, E_win, E_lose, E_esc, R, lr, dbl_k, U, ps, missed,
                t_miss, seen, loose0, quick, touched, clean, path, again_u, sign, turned, down_until, tries, saw, ride_speed, width, slight_u, cool, miss_at, back_gap, stepped, gone, esc, t_esc, stuck, going, way, push_in, warn, planted, plant, through, lane_t, t_counter, again_at, sack_by, late_r, psf, e_late, lateh, u_dodge, past_until, past_dir, step_until, step_dir, q_dec, q_hot, q_bail, u_choice, e_bail, act, move_to, q_after))
            n = len(ids)
            rows = np.arange(n)[:, None]
        rp, bp, qb = pos[:, :NR], pos[:, NR : NR + NB], pos[:, -1]

        # ---- has anything ended the play? ----
        done |= ~done & (t >= release)
        to_qb = qb[:, None] - rp
        dist_q = np.sqrt((to_qb * to_qb).sum(-1))
        live = ~done
        if AGAIN:  # a slight whiff gets up; the others must get away before trying again
            up = missed & (t >= down_until)
            missed &= ~up
            down_until = np.where(up, np.inf, down_until).astype(F)
            cool &= ~(dist_q > h2.REARM)
        if RETRY:  # 1.8 (RULES_SHAPE10.md): he recovers, then tries again if in reach
            cool = t < again_at - 1e-4
        reach = live[:, None] & free & pres & ~missed & ~cool & (dist_q < f["sack"])
        k_ = np.clip(tries - 1, 0, 3)[..., None]
        die = np.where(tries > 0, np.take_along_axis(again_u, k_, 2)[..., 0], U)
        need = np.where((tries == 0) & loose0, psf, ps) if HEADON else ps
        down = reach & (die < need)
        miss = reach & ~down
        back = reach & np.isfinite(miss_at) & np.isnan(back_gap)
        back_gap = np.where(back, t - miss_at, back_gap).astype(F)
        miss_at = np.where(miss & np.isnan(miss_at), t, miss_at).astype(F)
        t_miss = np.where(miss, t, t_miss).astype(F)
        if AGAIN:
            sl = np.take_along_axis(slight_u, np.clip(tries, 0, 4)[..., None], 2)[..., 0] < h2.SLIGHT
            missed |= miss & sl
            down_until = np.where(miss & sl, t + h2.SLIGHT_WAIT, down_until).astype(F)
            cool |= miss  # a slight one too, until the wait ends
            cool &= ~(missed & (t + dt >= down_until))
            tries += miss
            again_at = np.where(miss, t + h2.SLIGHT_WAIT, again_at).astype(F)
        else:
            missed |= miss
        if DODGE and miss.any():  # half the time he carries on past, half the time the QB steps
            coin = np.take_along_axis(u_dodge, np.clip(tries - 1, 0, 4)[..., None], 2)[..., 0] < 0.5
            past = miss & coin
            past_until = np.where(past, t + 0.3, past_until).astype(F)
            past_dir = np.where(past[..., None], _unit(vel[:, :NR] + 1e-6), past_dir).astype(F)
            stepping = miss & ~coin
            who = stepping.argmax(1)
            away = _unit(qb - rp[np.arange(n), who] + 1e-6)
            side_ = np.stack([-away[:, 1], away[:, 0]], -1)
            side_ *= np.where((side_[:, 0] * away[:, 0]) < 0, -1.0, 1.0)[:, None]
            some = stepping.any(1)
            step_until = np.where(some, t + 0.3, step_until).astype(F)
            step_dir = np.where(some[:, None], side_, step_dir).astype(F)
        hit = down.any(1)
        held_off = (latched | h_latched) & ~free
        near = pres & (dist_q < np.where(QBM & held_off, np.minimum(R, h.BLOCKED_PRESSURE), R))
        first = live & near.any(1) & np.isinf(t_press)
        if first.any():
            t_press[first] = t
            first_r[first] = near[first].argmax(1)
            clean[first] = ~touched[first, first_r[first]]
            release[first] = t + E_esc[first] / lr[first]
            if PICK:
                i = np.flatnonzero(first)
                j = first_r[i]
                i, j = i[saw[i, j]], j[saw[i, j]]  # a man he hasn't seen gives no choice
                good = np.array((0.70, 0.225, 0.075, 0.0), F)
                bad = np.array((0.125, 0.0, 0.65, 0.225), F)
                odds = q_dec[i, None] * good + (1 - q_dec[i, None]) * bad
                blocked = ~free[i, j]  # a judgment: half as likely to throw or bail, he steps instead
                cut = odds[:, [0, 2]].sum(1) / 2
                odds[blocked, 0] /= 2
                odds[blocked, 2] /= 2
                odds[blocked, 1] += cut[blocked]
                c = np.minimum((u_choice[i, None] > odds.cumsum(1)).sum(1), 3)
                act[i] = c
                away = np.where(qb[i, 0] >= pos[i, j, 0], 1.0, -1.0)
                hot_i = q_hot[i]
                release[i[c == 1]] = t + 0.5 + hot_i[c == 1]
                move_to[i[c == 1]] = qb[i[c == 1]] + np.stack([away[c == 1], np.ones((c == 1).sum())], -1)
                b = i[c == 2]
                release[b] = t + 0.5 + e_bail[b] * np.maximum(q_bail[b] - 0.5, 0.1)
                move_to[b] = np.stack([away[c == 2] * h4.ESCAPE_X, np.full(len(b), -12.0)], -1)
                new_esc = b[esc[b] == 0]
                esc[new_esc] = away[c == 2][esc[b] == 0]
                t_esc[new_esc] = t
                release[first] += q_after[first]
                early = i[c == 0]
                release[early] = np.minimum(T[ids[early]], t + hot_i[c == 0] + q_after[early])
        t_sack[hit] = t
        sack_by = np.where(hit, down.argmax(1), sack_by)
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
                    cool=cool.copy(),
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
        through = np.where(beat, t + h7.THROUGH_FOR, through).astype(F)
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
        if MOVE:  # no die: he is free when the blocker can no longer hold him
            qb_now = qb[:, None]
            on_him = (latched | h_latched) & ~free & live[:, None]
            gap1 = np.sqrt(((bp[rows, pr_i] - rp) ** 2).sum(-1))
            gap2 = np.sqrt(((bp[rows, hl_i] - rp) ** 2).sum(-1))
            mine = np.sqrt(((qb_now - rp) ** 2).sum(-1))
            his1 = np.sqrt(((qb_now - bp[rows, pr_i]) ** 2).sum(-1))
            his2 = np.sqrt(((qb_now - bp[rows, hl_i]) ** 2).sum(-1))
            lost = (np.where(latched, gap1, np.inf) > h.LOST) & (np.where(h_latched, gap2, np.inf) > h.LOST)
            past = (mine + h.GOAL_SIDE < np.where(latched, his1, np.inf)) & (
                mine + h.GOAL_SIDE < np.where(h_latched, his2, np.inf)
            )
            win = on_him & (lost | past)
            wider = latched & (path == 1) & (sign * (bp[rows, pr_i][..., 0] - rp[..., 0]) > h.BACK_IN)
            path = np.where(wider, 0, path)
        free |= win
        t_win = np.where(win, t, t_win)
        latched &= ~win
        h_latched &= ~win
        through = np.where(win, t + h7.THROUGH_FOR, through).astype(F)
        if COUNTER and t >= h7.CUT_AFTER:  # the blocker has set wide and left the inside
            open_ = (kinds == 0) & latched & ~h_latched & ~free & live[:, None] & (dist_q < h7.CUT_NEAR)
            open_ &= rp[..., 1] >= qb[:, None, 1] + h7.CUT_FRONT
            open_ &= sign * (bp[rows, pr_i][..., 0] - rp[..., 0]) >= h7.CUT_WIDE
            open_ &= h7.lane_clear(rp, qb, bp, pr_i, used_b)
            lane_t = np.where(open_, lane_t + dt, 0).astype(F)
            cut = open_ & (lane_t >= h7.CUT_FOR - 1e-6)
            free |= cut
            t_win = np.where(cut, t, t_win)
            t_counter = np.where(cut, t, t_counter).astype(F)
            latched &= ~cut
            path = np.where(cut, 0, path)
            through = np.where(cut, t + h7.THROUGH_FOR, through).astype(F)
        if TURN:  # carried behind him, he turns back and the blocker cannot turn with him
            back_in = (latched | h_latched) & ~free & (path == 1) & live[:, None]
            back_in &= rp[..., 1] <= qb[:, None, 1] - turn_at
            free |= back_in
            t_win = np.where(back_in, t, t_win)
            latched &= ~back_in
            h_latched &= ~back_in
        if LATE and t >= 2.5 - 1e-4:  # a stand-in: no rule says how he does it
            stuck_on = (latched | h_latched) & ~free & live[:, None] & pres
            rate = late_r[:, None] * (ride_speed / h.CONTACT) ** 2  # exp(h.K x the matchup margin)
            lateh = np.where(stuck_on, lateh + rate * dt, lateh).astype(F)
            slip = stuck_on & (lateh >= e_late)
            free |= slip
            t_win = np.where(slip, t, t_win)
            latched &= ~slip
            h_latched &= ~slip
            through = np.where(slip, t + h7.THROUGH_FOR, through).astype(F)
        if OUT_ and not CHASE:  # with chase he turns and comes from behind instead
            gone |= pres & (rp[..., 1] <= qb[:, None, 1] - h4.OUT_AT)
            gone &= ~(qb[:, None, 1] - rp[..., 1] <= h4.BACK_AT)
        lose = (not MOVE) & contest & ~win & (cum_l >= np.take_along_axis(E_lose, n_lose[..., None], 2)[..., 0])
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
        if PATH:
            held_ = (latched | h_latched) & ~free
            if BEND:  # 1.7: a held man is not carried behind him before turning in
                held_ = np.zeros_like(held_)
            spot, turned = h2.heading(rp, qb, path, turned | free, sign, width, held_, PAST, past_by)
            u_path_ = _unit(spot - rp)
        else:
            u_path_ = u
        go = _unit(u_path_ + perp * np.clip(turn, -1.5, 1.5)[..., None]) * top[:, :NR, None]
        slow = np.where(stun > 0, F(0), push * np.where(h_latched, dbl_k, F(1)))
        if RIDE:
            slow = np.where(stun > 0, F(0), np.minimum(ride_speed, top[:, :NR]) * np.where(h_latched, dbl_k, F(1)))
        if PUSH:  # only a man going around rides fast; anyone else pushes
            drive = np.minimum(push_in, top[:, :NR]) * np.where(h_latched, dbl_k, F(1))
            slow = np.where((path == 1) | (stun > 0), slow, drive)
        want[:, :NR] = np.where(blocked[..., None], u_path_ * slow[..., None], go)
        if AROUND:  # a man nobody holds who is getting nowhere steps sideways out of the jam
            far_off = np.sqrt(((qb[:, None] - rp) ** 2).sum(-1)) > 2.0
            unheld = pres & ~blocked & ~missed & ~gone & far_off & (t > 0.8)
            slow_ = np.sqrt((vel[:, :NR] ** 2).sum(-1)) < h4.STUCK_SPEED
            stuck = np.where(unheld & slow_, stuck + dt, 0).astype(F)
            start = (stuck > h4.STUCK_FOR) & (going <= 0)
            near_b = ((bp[:, None] - rp[:, :, None]) ** 2).sum(-1) < 1.5**2
            mid = (near_b * bp[:, None, :, 0]).sum(-1) / np.maximum(near_b.sum(-1), 1)
            way = np.where(start, np.where(rp[..., 0] >= mid, 1.0, -1.0), way).astype(F)
            going = np.where(start, h4.ROUND_FOR, np.maximum(going - dt, 0)).astype(F)
            side_step = _unit(np.stack([way, 0.3 * u[..., 1]], -1)) * top[:, :NR, None]
            want[:, :NR] = np.where(((going > 0) & unheld)[..., None], side_step, want[:, :NR])
        if AFTER:  # what an edge man does once he is past depends on the QB (the CEO's)
            edge_ = (kinds == 0) & pres & ~blocked & ~missed & live[:, None]
            rel_y = rp[..., 1] - qb[:, None, 1]
            rolled = (esc != 0) & (t - t_esc >= h6.ROLL_REACT - 1e-6)
            his_side = edge_ & rolled[:, None] & (sign == esc[:, None]) & (rel_y <= h6.ROLL_LEVEL)
            turning = edge_ & ~his_side & ~planted & (rel_y <= -h6.PAST_AT)
            slow_enough = np.sqrt((vel[:, :NR] ** 2).sum(-1)) < h6.PLANT_SPEED
            plant = np.where(turning & slow_enough, plant + dt, plant).astype(F)
            planted |= plant >= h6.PLANT - 1e-6
            want[:, :NR] = np.where((turning & ~planted)[..., None], 0, want[:, :NR])
            outside = sign * (rp[..., 0] - qb[:, None, 0]) >= h6.OUTSIDE_OK
            spot_x = qb[:, None, 0] + sign * h6.OUTSIDE
            spot_ = np.stack([spot_x, np.broadcast_to(qb[:, None, 1], spot_x.shape)], -1)
            aim = np.where(outside[..., None], qb[:, None], spot_).astype(F)
            contain = _unit(aim - rp) * top[:, :NR, None]
            want[:, :NR] = np.where(his_side[..., None], contain, want[:, :NR])
        if COST:  # getting through a block slows him, and he gathers himself near the QB
            unheld_c = pres & ~((latched | h_latched) & ~free)
            cap_r = np.where(unheld_c, h7.gather_cap(dist_q), np.inf)
            cap_r = np.where(t < through - 1e-6, np.minimum(cap_r, h7.THROUGH_SPEED), cap_r)
            sp_c = np.sqrt((want[:, :NR] ** 2).sum(-1)) + 1e-9
            want[:, :NR] *= np.minimum(1, cap_r / sp_c)[..., None].astype(F)
        want[:, :NR] *= (pres & ~missed & ~gone)[..., None]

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
            if SET and not helping:  # kick back and out: meet him where he is going
                ahead_ = man + vel[ri, k_] * h2.LEAD
                to_qb_ = _unit(qb[ri] - ahead_)
                meet = ahead_ + to_qb_ * h2.STAND
                goal = np.where(((kinds[k_] == 0) & ~on)[:, None], meet, goal)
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

        if QBM:  # he reacts only to men he has seen
            rel_q = rp - qb[:, None]
            far_q = np.sqrt((rel_q * rel_q).sum(-1)) + 1e-9
            saw |= rel_q[..., 1] / far_q >= g["field"]
            goal_q, moving = h.qb_goal(qb, rp, saw & pres & ~missed, f["qb_set"])
            if RIDDEN:  # only a held outside man he has seen, level with him or behind
                ridden = (latched | h_latched) & ~free & (path == 1) & saw & pres & ~missed
                stepped |= (ridden & (rp[..., 1] <= qb[:, None, 1])).any(1)
            else:
                stepped |= goal_q[:, 1] > f["qb_set"] + 0.01  # one hitch step, and he stays there
            goal_q[:, 1] = np.where(stepped, f["qb_set"] + h2.HITCH, f["qb_set"])
            moving |= stepped
            if ESC:
                others = pos[:, :-1]
                rel_o = others - qb[:, None]
                far_o = np.sqrt((rel_o * rel_o).sum(-1)) + 1e-9
                there = here[None, :-1]
                crowd = there & (far_o < h4.CROWD) & (rel_o[..., 1] > -0.3)
                shove = -(crowd * rel_o[..., 0] / far_o).sum(-1)
                if EARLY:  # he moves on what is coming, not on who has arrived
                    held_q = (latched | h_latched) & ~free
                    danger, level_edge = h5.threats(qb, vel[:, -1], pos, vel, here, kinds, pres, missed | gone, held_q)
                    warn = np.where(danger.any(1) & ~done, warn + dt, 0).astype(F)
                    ready = warn >= h5.REACT - 1e-6
                    shove = -(danger * rel_o[..., 0] / far_o).sum(-1)
                    side_to = qb[:, 0] + np.clip(shove, -1, 1) * h5.SLIDE
                    goal_q[:, 0] = np.where(ready, side_to, goal_q[:, 0])
                    stepped |= ready & level_edge.any(1)
                    goal_q[:, 1] = np.where(stepped, f["qb_set"] + h2.HITCH, f["qb_set"])
                    crowd = crowd & False
                    moving |= ready
                    if CHOOSE:
                        step_y = f["qb_set"] + h2.HITCH
                        xs = np.stack(
                            [np.clip(qb[:, 0] + d_, -h5.ANCHOR, h5.ANCHOR) for d_ in (0, -h5.SLIDE, h5.SLIDE)], 1
                        )
                        ys = np.stack([np.full(n, y_, F) for y_ in (step_y, f["qb_set"], f["qb_set"])], 1)
                        spots = np.stack([xs, ys], -1).astype(F)
                        unheld_ = pres & ~missed & ~gone & ~held_q
                        space, near_r = h5.roomy(spots, pos, vel, here, unheld_)
                        best = np.where(space, near_r, -1).argmax(1)
                        take = ready & space.any(1)
                        goal_q = np.where(take[:, None], spots[np.arange(n), best], goal_q)
                        stepped |= take & (best == 0)
                goal_q[:, 0] = np.where(
                    crowd.any(1), qb[:, 0] + np.clip(shove, -1, 1) * h4.CROWD_STEP, goal_q[:, 0]
                )
                moving |= crowd.any(1)
                closing_in = (there & (far_o < h4.POCKET)).sum(-1) >= 2
                threat = pres & ~missed & ~gone & (far_q < h4.OPEN)
                left = ~(threat & (rel_q[..., 0] < -0.5)).any(1)
                right = ~(threat & (rel_q[..., 0] > 0.5)).any(1)
                lean = (np.where(there & (far_o < h4.POCKET), rel_o[..., 0], 0)).sum(-1)
                pick = np.where(left & right, np.where(lean > 0, -1.0, 1.0), np.where(left, -1.0, 1.0))
                leave = (t >= h4.ESCAPE_AFTER) & closing_in & (left | right) & (esc == 0) & ~done
                if CHOOSE:  # only when no spot has space, to the side with fewer men
                    live_r = pres & ~missed & ~gone
                    on_l, on_r = live_r & (rel_q[..., 0] < -0.5), live_r & (rel_q[..., 0] > 0.5)
                    near_l = np.where(on_l, far_q, 99).min(1)
                    near_r_ = np.where(on_r, far_q, 99).min(1)
                    more = on_l.sum(1) - on_r.sum(1)
                    pick = np.where(more > 0, 1.0, np.where(more < 0, -1.0, np.where(near_l >= near_r_, -1.0, 1.0)))
                    leave = (t >= h4.ESCAPE_AFTER) & ready & ~space.any(1) & (esc == 0) & ~done
                esc = np.where(leave, pick, esc).astype(F)
                t_esc = np.where(leave, t, t_esc).astype(F)
                if ANCHORED:
                    goal_q[:, 0] = np.clip(goal_q[:, 0], -h5.ANCHOR, h5.ANCHOR)
                goal_q[:, 0] = np.where(esc != 0, esc * h4.ESCAPE_X, goal_q[:, 0])
                moving |= esc != 0
            to_q = goal_q - qb
            far = np.sqrt((to_q * to_q).sum(-1))
            top_q = np.where(moving, h.QB_MOVE, f["qb_speed"])
            top_q = np.where(esc != 0, h4.ESCAPE_SPEED, top_q)
            speed = np.minimum(np.minimum(top_q, far * 3.0), np.sqrt(2 * g["brake"] * far))
            want[:, -1] = _unit(to_q) * speed[:, None]

        if PICK and ((act == 1) | (act == 2)).any():  # his choice overrides where he was going
            to_c = move_to - qb
            far_c = np.sqrt((to_c * to_c).sum(-1))
            top_c = np.where(act == 2, h4.ESCAPE_SPEED, h.QB_MOVE)
            v_c = _unit(to_c) * np.minimum(top_c, far_c * 3.0)[:, None]
            want[:, -1] = np.where(((act == 1) | (act == 2))[:, None], v_c, want[:, -1])

        if PAST:  # he has to slow to turn the corner
            turn_y = h2.turn_depth(qb, path, (latched | h_latched) & ~free, True, past_by)
            at_corner = (path == 1) & (np.abs(rp[..., 1] - turn_y) < h2.TURN_ZONE)
            sp_ = np.sqrt((want[:, :NR] ** 2).sum(-1))
            cut = np.where(at_corner, np.minimum(1, h2.TURN_SPEED / (sp_ + 1e-9)), 1)
            want[:, :NR] *= cut[..., None]

        if DODGE:
            want[:, :NR] = np.where((t < past_until)[..., None], past_dir * top[:, :NR, None], want[:, :NR])
            want[:, -1] = np.where((t < step_until)[:, None], step_dir * 3.5, want[:, -1])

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

    now = (t_press, t_sack, release, t_win, first_r, t_miss, clean, miss_at, back_gap, t_esc, t_counter, sack_by, act)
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
        choice=final["choice"],
        first=final["first_r"],
        t_win=final["t_win"],
        t_miss=final["t_miss"],
        unblocked=final["clean"],
        t_esc=final["t_esc"],
        t_counter=final["t_counter"],
        sack_by=final["sack_by"],
        quick=quick_all,
        miss_at=final["miss_at"],
        back_gap=final["back_gap"],
        loose0=loose0_all,
        kind=kinds,
        prim=prim0,
        helper=helper0,
        traits_r=tr,
        traits_b=tb,
    )
    if record:
        out["frames"] = frames
    return out
