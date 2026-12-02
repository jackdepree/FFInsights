"""The pre-game replay (decision 0069, calls 7-16): each game played forward many times, drive by drive,
from both teams' recent snaps.

For a side (one team's offense against the other's defense):
- **Drives:** the offense's last-8 mean of simulated drives a game, rounded at random (a mean of 11.4
  gives 11 drives 60% of the time and 12 40%). Each drive starts at a first snap drawn from the
  offense's last-8 drive starts (yardline, down and distance together).
- **Snaps:** half from the offense's own snaps in its last 8 games, half from the snaps the defense
  allowed in its last 8 (the matchup). Within the chosen pool, the snap comes from the situation's
  bucket, mixed with the league's snaps in that bucket (the previous season's) at n/(n+5), n the
  pool's snaps in the bucket. With one bucket (rung 1, the plain shuffle) any snap can be drawn on any
  down.
- **A drawn snap** brings its yards (a red-zone snap drawn in the red zone: a share of the distance to the goal; any
  other snap keeps its yards), its
  interception (the drive ends), its fumble (lost at the league's rate), a first down by penalty, or a
  replayed down (a penalty with no snap).
- **Fourth down:** go, kick or punt at the league's frequencies for the distance band and 10-yard
  field bin (fit on earlier seasons), or (rung 4) moved by the head coach's own go habit. A field goal
  is made at the league's rate for its distance (a logistic fit on earlier seasons); a touchdown is 7.
- Plays are independent given the bucket; the clock isn't simulated; return and defensive scores,
  safeties and two-point tries are left out (the walk-forward centre shift takes them in).

Windows are a team's last 8 regular-season games before the row's kickoff, across seasons.
"""

# ruff: noqa: E501
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import polars as pl

c = pl.col
WINDOW = 8
KMIX = 5.0  # the league mix, n/(n+5) (the exploration's)
MAX_PLAYS = 40
TB = (1, 3, 6)  # distance bands on fourth down: 1, 2-3, 4-6, 7+


def bucket_full(down, togo, yl):
    """The exploration's 8 buckets: early downs or third and fourth, x 3 to go or fewer, x the red zone."""
    return (
        (down >= 3).astype(np.int64) * 4
        + (togo <= 3).astype(np.int64) * 2
        + (yl <= 20).astype(np.int64)
    )


def bucket_none(down, togo, yl):
    return np.zeros(np.shape(down), np.int64)


BUCKETS = {"situation": (bucket_full, 8), "plain": (bucket_none, 1)}


def tband(togo):
    return np.select([togo <= TB[0], togo <= TB[1], togo <= TB[2]], [0, 1, 2], 3)


def fbin(yl):
    return np.clip((yl - 1) // 10, 0, 9)


@dataclass
class League:
    """The league's tables for one season, fit on earlier seasons only."""

    policy: np.ndarray  # (4, 10, 3): go, kick, punt shares by distance band and field bin
    fg: tuple[float, float]  # the make logistic: a + b (distance - 40)
    p_lost: float
    pool: list[np.ndarray]  # per bucket: packed snaps (y, y0, flags) of the previous season


def pack(t: pl.DataFrame) -> np.ndarray:
    """Snaps as an (n, 3) int array: yards, the yardline at the snap, flags (1 interception, 2 fumble,
    4 a first down by penalty, 8 no snap counted)."""
    fl = (
        t["it"].to_numpy().astype(np.int64)
        + 2 * t["fum"].to_numpy()
        + 4 * t["fdp"].to_numpy()
        + 8 * t["nosnap"].to_numpy()
    )
    return np.column_stack(
        [t["y"].to_numpy().astype(np.int64), t["y0"].to_numpy().astype(np.int64), fl]
    )


def fit_league(
    snaps: pl.DataFrame, fourths: pl.DataFrame, season: int, bucket=bucket_full, nb: int = 8
) -> League:
    """Tables for `season` from seasons before it (from 2006; the 2007 burn-in season uses 2006)."""
    past = [s for s in range(2006, season)] or [2006]
    f4 = fourths.filter(c("season").is_in(past))
    pol = np.zeros((4, 10, 3))
    np.add.at(
        pol,
        (
            tband(f4["togo"].to_numpy()),
            fbin(f4["y0"].to_numpy().astype(np.int64)),
            f4["act"].to_numpy().astype(np.int64),
        ),
        1,
    )
    pol = (pol + 0.5) / (pol + 0.5).sum(-1, keepdims=True)
    k = f4.filter(c("act") == 1)
    x, y = k["y0"].to_numpy().astype(float) + 18 - 40, k["made"].to_numpy().astype(float)
    b = np.zeros(2)
    for _ in range(30):
        p = 1 / (1 + np.exp(-(b[0] + b[1] * x)))
        w = p * (1 - p)
        h = np.array([[w.sum(), (w * x).sum()], [(w * x).sum(), (w * x * x).sum()]])
        b = b + np.linalg.solve(h, np.array([(y - p).sum(), ((y - p) * x).sum()]))
    sp = snaps.filter(c("season").is_in(past))
    p_lost = float(sp.filter(c("fum") == 1)["lost"].mean())
    prev = snaps.filter(c("season") == max(past))
    pk = pack(prev)
    bb = bucket(prev["down"].to_numpy(), prev["togo"].to_numpy(), prev["y0"].to_numpy())
    return League(pol, (float(b[0]), float(b[1])), p_lost, [pk[bb == j] for j in range(nb)])


class Pools:
    """Every team's snaps (as offense and as defense) and drive starts, sorted so a team's last-8 window
    in a bucket is one contiguous slice."""

    def __init__(
        self,
        snaps: pl.DataFrame,
        drives: pl.DataFrame,
        games: pl.DataFrame,
        bucket=bucket_full,
        nb: int = 8,
    ):
        self.nb = nb
        tg = pl.concat(
            [
                games.select("game_id", "kickoff", team=c("home_team")),
                games.select("game_id", "kickoff", team=c("away_team")),
            ]
        )
        tg = tg.sort("team", "kickoff").with_columns(
            seq=pl.int_range(pl.len()).over("team").cast(pl.Int64)
        )
        self.teams = sorted(tg["team"].unique().to_list())
        self.tix = {t: i for i, t in enumerate(self.teams)}
        self.seq = tg.select("game_id", "team", "seq")
        T, Q = len(self.teams), int(tg["seq"].max()) + 2
        self.T, self.Q = T, Q
        key = self.seq
        for side, col in (("o", "posteam"), ("d", "defteam")):
            s = snaps.join(key.rename({"team": col}), on=["game_id", col], how="inner")
            ti = s[col].replace_strict(self.tix, return_dtype=pl.Int64).to_numpy()
            sq = s["seq"].to_numpy()
            b = bucket(s["down"].to_numpy(), s["togo"].to_numpy(), s["y0"].to_numpy())
            order = np.lexsort((sq, b, ti))
            cnt = np.zeros((T, nb, Q), np.int64)
            np.add.at(cnt, (ti, b, sq), 1)
            off = np.concatenate([[0], cnt.ravel().cumsum()]).astype(np.int64)
            # off[(t, b, q)] = where team t's bucket-b snaps of its game q start
            setattr(self, f"{side}_snaps", pack(s)[order])
            setattr(self, f"{side}_off", off[:-1].reshape(T, nb, Q))
        d = drives.filter(c("sim")).join(
            key.rename({"team": "posteam"}), on=["game_id", "posteam"], how="inner"
        )
        ti = d["posteam"].replace_strict(self.tix, return_dtype=pl.Int64).to_numpy()
        sq = d["seq"].to_numpy()
        order = np.lexsort((d["fixed_drive"].to_numpy(), sq, ti))
        cnt = np.zeros((T, Q), np.int64)
        np.add.at(cnt, (ti, sq), 1)
        self.dr_cnt = cnt
        self.dr_off = np.concatenate([[0], cnt.ravel().cumsum()])[:-1].reshape(T, Q)
        self.dr = np.column_stack(
            [d[x].to_numpy().astype(np.int64) for x in ("start", "start_down", "start_togo")]
        )[order]

    def side_keys(self, games: pl.DataFrame) -> pl.DataFrame:
        """Each game's two sides: offense team and its sequence number, defense team and its."""
        h = games.select("game_id", o=c("home_team"), d=c("away_team"), home=pl.lit(1))
        a = games.select("game_id", o=c("away_team"), d=c("home_team"), home=pl.lit(0))
        s = pl.concat([h, a]).join(self.seq.rename({"team": "o", "seq": "oq"}), on=["game_id", "o"]).join(
            self.seq.rename({"team": "d", "seq": "dq"}), on=["game_id", "d"])  # fmt: skip
        return s.with_columns(
            oi=c("o").replace_strict(self.tix, return_dtype=pl.Int64),
            di=c("d").replace_strict(self.tix, return_dtype=pl.Int64),
        )


def _window(off: np.ndarray, t, b, q):
    """[lo, hi) of team t's bucket-b snaps over its games q-8 .. q-1."""
    return off[t, b, np.maximum(q - WINDOW, 0)], off[t, b, q]


def replay(
    pools: Pools,
    league: League,
    oi,
    oq,
    di,
    dq,
    runs: int,
    rng: np.random.Generator,
    bucket=bucket_full,
    go_shift=None,
) -> np.ndarray:
    """Points for each side (offense oi at its game oq, defense di at dq), `runs` times: (sides, runs).

    `go_shift` (sides, 4): the head coach's go habit by distance band, added to the league's go share."""
    oi, oq, di, dq = (np.asarray(x, np.int64) for x in (oi, oq, di, dq))
    n_sides = oi.size
    lo = pools.dr_off[oi, np.maximum(oq - WINDOW, 0)]
    hi = pools.dr_off[oi, oq]
    ngames = np.minimum(oq, WINDOW).astype(float)
    nd = np.where(ngames > 0, (hi - lo) / np.maximum(ngames, 1), 11.0)
    slots = np.ceil(nd).astype(np.int64)
    # slot rows: side, replay, slot number
    per_side = slots * runs
    side = np.repeat(np.arange(n_sides), per_side)
    within = np.arange(side.size) - np.repeat(
        np.concatenate([[0], per_side.cumsum()[:-1]]), per_side
    )
    rep = within % runs
    slot = within // runs
    frac = nd - np.floor(nd)
    active = (slot < np.floor(nd)[side]) | (rng.random(side.size) < frac[side])
    side, rep = side[active], rep[active]
    n = side.size
    k = (lo[side] + (rng.random(n) * (hi - lo)[side]).astype(np.int64)).clip(
        0, max(len(pools.dr) - 1, 0)
    )
    yl, dn, tg = pools.dr[k, 0].copy(), pools.dr[k, 1].copy(), pools.dr[k, 2].copy()
    pts = np.zeros(n)
    alive = np.ones(n, bool)
    pc = league.policy.cumsum(-1)
    fa, fb = league.fg
    so, sd = pools.o_snaps, pools.d_snaps
    oo, od = pools.o_off, pools.d_off
    nb = pools.nb
    lp = league.pool
    for _ in range(MAX_PLAYS):
        a = np.flatnonzero(alive)
        if a.size == 0:
            break
        f = a[dn[a] == 4]
        if f.size:
            tb, fbn = tband(tg[f]), fbin(yl[f])
            pr = league.policy[tb, fbn].copy()
            if go_shift is not None:
                g = np.clip(pr[:, 0] + go_shift[side[f], tb], 0.005, 0.995)
                rest = (1 - g) / np.maximum(1 - pr[:, 0], 1e-9)
                pr = np.column_stack([g, pr[:, 1] * rest, pr[:, 2] * rest])
                cum = pr.cumsum(-1)
            else:
                cum = pc[tb, fbn]
            u = rng.random(f.size)
            act = (u > cum[:, 0]).astype(int) + (u > cum[:, 1]).astype(int)
            kk = f[act == 1]
            pm = 1 / (1 + np.exp(-(fa + fb * (yl[kk] + 18 - 40))))
            pts[kk] += 3 * (rng.random(kk.size) < pm)
            alive[f[act >= 1]] = False
            a = np.flatnonzero(alive)
            if a.size == 0:
                break
        s_ = side[a]
        b = bucket(dn[a], tg[a], yl[a])
        use_o = rng.random(a.size) < 0.5
        t_ = np.where(use_o, oi[s_], di[s_])
        q_ = np.where(use_o, oq[s_], dq[s_])
        lo_o, hi_o = _window(oo, t_, b, q_)
        lo_d, hi_d = _window(od, t_, b, q_)
        wlo, whi = np.where(use_o, lo_o, lo_d), np.where(use_o, hi_o, hi_d)
        cnt = whi - wlo
        own = rng.random(a.size) < cnt / (cnt + KMIX)
        u = rng.random(a.size)
        drawn = np.empty((a.size, 3), np.int64)
        j = wlo + (u * cnt).astype(np.int64)
        oo_ = own & use_o
        od_ = own & ~use_o
        drawn[oo_] = so[j[oo_]]
        drawn[od_] = sd[j[od_]]
        for bk in range(nb):
            m = np.flatnonzero(~own & (b == bk))
            if m.size:
                drawn[m] = lp[bk][(u[m] * len(lp[bk])).astype(np.int64)]
        y, y0, fl = drawn[:, 0], drawn[:, 1], drawn[:, 2]
        sc = (
            (yl[a] <= 20) & (y0 <= 20) & (y > 0)
        )  # a red-zone snap's gain is a share of its distance left (call 12)
        y = np.where(sc, np.ceil(y * yl[a] / np.maximum(y0, 1)).astype(np.int64), y)
        lost = ((fl & 2) > 0) & (rng.random(a.size) < league.p_lost)
        end = ((fl & 1) > 0) | lost
        alive[a[end]] = False
        g = ~end
        aa, yy, fp, ns = a[g], y[g], (fl[g] & 4) > 0, (fl[g] & 8) > 0
        yl[aa] -= yy
        td = yl[aa] <= 0
        pts[aa[td]] += 7
        alive[aa[td]] = False
        alive[aa[yl[aa] >= 100]] = False
        st = alive[aa]
        aa, yy, fp, ns = aa[st], yy[st], fp[st], ns[st]
        first = (yy >= tg[aa]) | fp
        dn[aa] = np.where(first, 1, np.where(ns, dn[aa], dn[aa] + 1))
        tg[aa] = np.where(first, np.minimum(10, yl[aa]), np.maximum(1, tg[aa] - yy))
        alive[aa[dn[aa] > 4]] = False
    out = np.bincount(side * runs + rep, weights=pts, minlength=n_sides * runs).reshape(
        n_sides, runs
    )
    return out.astype(np.float32)
