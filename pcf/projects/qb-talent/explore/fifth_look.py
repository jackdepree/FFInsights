# ruff: noqa: E501
"""qb-talent's fifth look (2026-11-28): four ways to read his talent (pooling seasons, the clean and
pressured split, capped plays, a play-by-play rating), designed runs apart from passes, and the
next game as a second target. Pre-registered in EXPLORATION.md ("Fifth look", commit 1ee0675)
before this ran. Discovery only, 2016-2024; the vault untouched.

Run from pcf/:  python projects/qb-talent/explore/fifth_look.py > projects/qb-talent/explore/fifth_look.txt
"""

from __future__ import annotations

import itertools
import sys
import warnings
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import common as cm  # noqa: E402
import data  # noqa: E402

from pcf.data.tables.store import read_part  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
st = cm.st
LO = dict(how="left", maintain_order="left")
CAPS = [0.01, 0.025, 0.05, 0.10]
DELTAS = [0.0, 0.25, 0.5, 0.75, 1.0]
RUN_FLOOR, RUN_FLOOR2 = 20, 10


def header(t: str) -> None:
    print("\n" + "=" * 100 + "\n" + t + "\n" + "=" * 100)


def per_season(y, w, base, model, tgt) -> str:
    out = []
    for t in np.unique(tgt):
        m = (tgt == t) & np.isfinite(base) & np.isfinite(model) & np.isfinite(y)
        if m.sum() == 0:
            continue
        out.append(f"{t} {100 * (1 - np.sum(w[m] * (y[m] - model[m]) ** 2) / np.sum(w[m] * (y[m] - base[m]) ** 2)):+.1f}%")
    return "; ".join(out)


# ------------------------------------------------------------------ the dropbacks, with the split and the caps
d, _g = data.load()
d = d.with_columns(
    press=((c("sack") == 1) | ((c("has_pressure") == 1) & (c("pressure") == 1))).cast(pl.Float64),
    clean=((c("has_pressure") == 1) & (c("pressure") == 0) & (c("sack") == 0)).cast(pl.Float64),
)
for L in CAPS:
    d = d.with_columns(
        c("epa_x").clip(c("epa_x").quantile(L).over("season"), c("epa_x").quantile(1 - L).over("season")).alias(f"cap{L}")
    )
    d = d.with_columns((c(f"cap{L}") - c(f"cap{L}").mean().over("season")).alias(f"cap{L}"))  # centred on all dropbacks, as EPA over the cell is
SIG2 = float(d.filter(c("season") == 2016)["epa_x"].var())  # the per-dropback noise, from 2016 (the rating)

# QB designed runs: a run play whose rusher has 50+ dropbacks that season (I225)
qbs = d.group_by("season", "id").agg(ndb=pl.len()).filter(c("ndb") >= 50).select("season", "id")
rr = (
    read_part("play", "pbp", data.SEASONS, None)
    .filter(c("season_type") == "REG", c("play_type") == "run", c("qb_dropback") == 0, c("qb_kneel") != 1,
            c("epa").is_not_null(), c("down").is_not_null())
    .select("season", "week", "game_id", "posteam", "defteam", "rusher_player_id", "down", "ydstogo", "yardline_100", "score_differential", "epa")
    .collect()
)  # fmt: skip
rr = data._cells(rr).rename({"epa_x": "epa_r"})  # over the season's mean for all runs in the cell
runs = rr.rename({"rusher_player_id": "id"}).join(qbs, on=["season", "id"])
RG = runs.group_by("season", "week", "game_id", "id", "posteam", "defteam").agg(run_n=pl.len().cast(pl.Float64), run_epa=c("epa_r").sum())

# ------------------------------------------------------------------ QB games and QB seasons
GG = d.group_by("season", "week", "game_id", "id", "posteam", "defteam").agg(
    db=c("db").sum(), epa=c("epa_x").sum(), sq=(c("epa_x") ** 2).sum(),
    clean_n=c("clean").sum(), clean_epa=(c("epa_x") * c("clean")).sum(),
    press_n=c("press").sum(), press_epa=(c("epa_x") * c("press")).sum(),
    *[c(f"cap{L}").sum().alias(f"cap{L}") for L in CAPS],
).join(RG.select("game_id", "id", "run_n", "run_epa"), on=["game_id", "id"], **LO).with_columns(
    c("run_n").fill_null(0.0), c("run_epa").fill_null(0.0)
).with_columns(all_n=c("db") + c("run_n"), all_epa=c("epa") + c("run_epa")).sort("season", "week", "game_id", "id")
SUMS = ["db", "epa", "clean_n", "clean_epa", "press_n", "press_epa", "run_n", "run_epa", "all_n", "all_epa"] + [f"cap{L}" for L in CAPS]
main = GG.group_by("season", "id", "posteam").agg(n=c("db").sum()).sort("n", descending=True).group_by("season", "id").agg(team=c("posteam").first())
AS = GG.group_by("season", "id").agg(*[c(x).sum() for x in SUMS], n_games=pl.len()).join(main, on=["season", "id"])
# runs-only games (no dropback) count in the run season too
RS = RG.group_by("season", "id").agg(run_n=c("run_n").sum(), run_epa=c("run_epa").sum())
STAT = {  # name: (num, den, row floor column, floor)
    "epa": ("epa", "db", "db", cm.FLOOR),
    "clean": ("clean_epa", "clean_n", "db", cm.FLOOR),
    "press": ("press_epa", "press_n", "db", cm.FLOOR),
    "all": ("all_epa", "all_n", "db", cm.FLOOR),
    "run": ("run_epa", "run_n", "run_n", RUN_FLOOR),
    **{f"cap{L}": (f"cap{L}", "db", "db", cm.FLOOR) for L in CAPS},
}
_kc: dict = {}
_muc: dict = {}


def mu_of(name: str, t: int) -> float:
    """The season's pooled mean of the stat over the kept rows (the baseline's centring)."""
    if (name, t) not in _muc:
        n, dn, fc, fl = STAT[name]
        r = AS.filter(c("season") == t, c(fc) >= fl, c(dn) > 0)
        _muc[(name, t)] = float(r[n].sum() / r[dn].sum())
    return _muc[(name, t)]


def k_of(name: str, through: int) -> float:
    """Stabilization's k from the kept seasons up to 'through' (as cm.k_for)."""
    if (name, through) in _kc:
        return _kc[(name, through)]
    n, dn, fc, fl = STAT[name]
    rows = AS.filter(c("season") <= through, c(fc) >= fl, c(dn) > 0).with_columns(rate=c(n) / c(dn), den=c(dn))
    rows = rows.with_columns(x=c("rate") - (c(n).sum() / c(dn).sum()).over("season"))
    games = (
        GG.filter(c("season") <= through, c(dn) > 0).join(rows.select("season", "id", "rate"), on=["season", "id"])
        .with_columns(num=c(n), den=c(dn)).with_columns(n_games=pl.len().over("season", "id"))
    )  # fmt: skip
    k = float("nan") if rows.height < 10 or games.height < 20 else st.k_of(*st.components(rows, games, key=("id", "season")))
    _kc[(name, through)] = k
    return k


def m1_of(name: str, frame: pl.DataFrame, season_col: str = "season") -> np.ndarray:
    """His M1 for the stat in the frame's season (centred, pulled with that season's k)."""
    n, dn, _, _ = STAT[name]
    j = frame.select(season_col, "id").rename({season_col: "season"}).join(AS.select("season", "id", n, dn), on=["season", "id"], **LO)
    out = np.full(frame.height, np.nan)
    for i, (t, num, den) in enumerate(zip(j["season"], j[n], j[dn])):
        if num is None or den is None or den <= 0:
            continue
        k = k_of(name, int(t))
        if np.isfinite(k):
            out[i] = den / (den + k) * (num / den - mu_of(name, int(t)))
    return out


def choose_walk(cands: dict, y, w, tgt, prefer) -> tuple[np.ndarray, list]:
    """Per target season, the candidate with the smallest in-sample weighted error of its slope fit
    on earlier targets (ties to the earlier, simpler one in 'prefer' order); returns the walked forecast."""
    fc = np.full(len(y), np.nan)
    picks = []
    for t in np.unique(tgt):
        te, tr = tgt == t, tgt < t
        best, bkey = None, prefer[0]
        for key in prefer:
            x = cands[key]
            ok = tr & np.isfinite(x) & np.isfinite(y)
            if ok.sum() < cm.MIN_FIT:
                continue
            b = st.wls(x[ok].reshape(-1, 1), y[ok], w[ok])
            e = float(np.sum(w[ok] * (y[ok] - x[ok] * b[0]) ** 2))
            if best is None or e < best - 1e-12:
                best, bkey = e, key
        x = cands[bkey]
        fc[te] = cm.walk_ols(x, y, w, tgt)[te]
        picks.append((int(t), bkey))
    return fc, picks


# ------------------------------------------------------------------ the rating (method d): Kalman-Elo over every QB game
def run_rating(qg, qs, qgd, qsd, tau2, tau2d=0.004, upto=None, record=False):
    rows = GG if upto is None else GG.filter(c("season") <= upto)
    sea, qid, dfn, n, ep = (rows[x].to_numpy() for x in ("season", "id", "defteam", "db", "epa"))
    th, P, ls = {}, {}, {}
    ph, Pd, lsd = {}, {}, {}
    ll = 0.0
    pre_q = np.zeros(len(n))
    pre_d = np.zeros(len(n))
    for i in range(len(n)):
        q, df, s = qid[i], dfn[i], sea[i]
        if q not in th:
            th[q], P[q] = 0.0, tau2
        else:
            P[q] += qs if ls[q] != s else qg
        if df not in ph:
            ph[df], Pd[df] = 0.0, tau2d
        else:
            Pd[df] += qsd if lsd[df] != s else qgd
        ls[q], lsd[df] = s, s
        if n[i] <= 0:
            continue
        R = SIG2 / n[i]
        mu = th[q] + ph[df]
        S = P[q] + Pd[df] + R
        v = ep[i] / n[i] - mu
        ll += -0.5 * (np.log(S) + v * v / S)
        pre_q[i], pre_d[i] = th[q], ph[df]
        kq, kd = P[q] / S, Pd[df] / S
        th[q] += kq * v
        ph[df] += kd * v
        P[q] -= kq * P[q]
        Pd[df] -= kd * Pd[df]
    if not record:
        return ll
    post = rows.select("season", "week", "game_id", "id").with_columns(pre_q=pre_q, pre_d=pre_d)
    return ll, post


# ================================================================== the run
header("SETUP")
print(f"dropbacks {d.height:,}; QB games {GG.height:,}; QB designed runs {runs.height:,} (rushers with 50+ dropbacks)")
print(f"per-dropback variance (2016) {SIG2:.3f}; pressured share {d['press'].sum() / (d['press'].sum() + d['clean'].sum()):.3f}")
print("caps (2016's quantiles):", ", ".join(f"{L:.3f}: {d.filter(c('season') == 2016)['epa_x'].quantile(L):+.2f} / {d.filter(c('season') == 2016)['epa_x'].quantile(1 - L):+.2f}" for L in CAPS))

# ------------------------------------------------------------------ target 1: next season
header("TARGET 1: NEXT SEASON'S EPA PER DROPBACK (200+ both seasons, targets 2018-2024)")
S = cm.seasons(_g)
B = cm.design(_g, S, ["epa"]).filter(c("target") >= 2017)
y, w, tgt, ids, mv = (B[x].to_numpy() for x in ("y", "w", "target", "id", "mover"))
tgt = tgt.astype(int)
test = tgt >= 2018
base = cm.walk_ols(B["epa"].to_numpy(), y, w, tgt)
mine = m1_of("epa", B)
print(f"check: this script's M1 against common.py's, max difference {np.nanmax(np.abs(mine - B['epa'].to_numpy())):.2e}")
print("baseline against the league average:", cm.fmt(cm.gain(y[test], w[test], np.zeros(len(y))[test], base[test], ids[test])))
RES1 = {}


def report1(label, fc, ref=None, refname="baseline") -> None:
    ref = base if ref is None else ref
    ok = test & np.isfinite(fc)
    gd = cm.gain(y[ok], w[ok], ref[ok], fc[ok], ids[ok])
    mvs = ok & mv
    gm = cm.gain(y[mvs], w[mvs], ref[mvs], fc[mvs], ids[mvs])
    print(f"  {label:60s} vs {refname}: {cm.fmt(gd)}; movers {100 * gm['gain']:+.1f}%")
    if ref is base:
        RES1[label] = (gd, fc)
        print(f"      per season: {per_season(y[ok], w[ok], base[ok], fc[ok], tgt[ok])}")


# method a: pooling seasons
print("\nMETHOD A (I221): pooling seasons t, t-1, t-2 with weight delta^(years back)")
hist = {j: B.select("season", "id").with_columns(c("season") - j).join(AS.select("season", "id", "db", "epa"), on=["season", "id"], **LO) for j in (0, 1, 2)}
kt = np.array([k_of("epa", int(t)) for t in B["season"]])


def pooled(delta: float, name_n="db", name_e="epa", muname="epa") -> np.ndarray:
    num = np.zeros(B.height)
    den = np.zeros(B.height)
    for j in (0, 1, 2):
        if j > 0 and delta == 0:
            continue
        h = hist[j]
        nn = h[name_n].fill_null(0).to_numpy().astype(float)
        ee = h[name_e].fill_null(0).to_numpy().astype(float)
        mus = np.array([mu_of(muname, int(s)) if s >= data.FIRST else 0.0 for s in h["season"]])
        wt = delta**j
        num += wt * (ee - mus * nn)
        den += wt * nn
    return num / (den + kt)


A = {dl: pooled(dl) for dl in DELTAS}
print(f"  check: delta 0 against the baseline's M1, max difference {np.nanmax(np.abs(A[0.0] - B['epa'].to_numpy())):.2e}")
fa, picks = choose_walk(A, y, w, tgt, DELTAS)
print("  delta chosen per target:", picks)
report1("a: pooled, delta chosen walk-forward", fa)
for dl in DELTAS[1:]:
    report1(f"  (reading) a at fixed delta {dl}", cm.walk_ols(A[dl], y, w, tgt))
fa_ref = fa

# method b: clean and pressured
print("\nMETHOD B (I222): his clean and pressured rates, mixed by his next team's pressure share last season")
mc, mp = m1_of("clean", B), m1_of("press", B)
team_t = (
    d.group_by("season", "posteam").agg(tp=c("press").sum() / (c("press").sum() + c("clean").sum()))
)
nxt = B.select("season", "id", "target").join(S.select(c("season").alias("target"), "id", c("team").alias("team_b")), on=["target", "id"], **LO)
nxt = nxt.join(team_t.rename({"posteam": "team_b"}), on=["season", "team_b"], **LO)
own = B.select("season", "id").join(AS.select("season", "id", "press_n", "clean_n"), on=["season", "id"], **LO)
p_team = nxt["tp"].to_numpy().astype(float)
p_own = (own["press_n"] / (own["press_n"] + own["clean_n"])).to_numpy().astype(float)
muc = np.array([mu_of("clean", int(t)) for t in B["season"]])
mup = np.array([mu_of("press", int(t)) for t in B["season"]])
mue = np.array([mu_of("epa", int(t)) for t in B["season"]])


def mix(p):
    return (1 - p) * (muc + mc) + p * (mup + mp) - mue


print(f"  clean mean {np.mean(muc):+.3f}, pressured mean {np.mean(mup):+.3f}; next team's pressure share {np.nanmean(p_team):.3f} (sd {np.nanstd(p_team):.3f})")
fb = cm.walk_ols(np.nan_to_num(mix(p_team), nan=0.0), y, w, tgt)
report1("b: clean/pressured, his next team's pressure share", fb)
report1("  (reading) b with his own last-season pressure share", cm.walk_ols(np.nan_to_num(mix(p_own), nan=0.0), y, w, tgt))

# method c: capped plays
print("\nMETHOD C (I223): the one-season pull on capped EPA (target raw)")
C1 = {L: m1_of(f"cap{L}", B) for L in CAPS}
fc_, picks = choose_walk(C1, y, w, tgt, CAPS)  # ties go to the lightest cap (closest to raw)
print("  cap chosen per target:", picks)
report1("c: capped, level chosen walk-forward", fc_)
for L in CAPS:
    report1(f"  (reading) c at fixed cap {L}", cm.walk_ols(C1[L], y, w, tgt))

# method d: the rating
print("\nMETHOD D (I224): the play-by-play rating (Kalman-Elo), drifts chosen on 2016-2017's games")
tau2 = SIG2 / k_of("epa", 2016)
grid = list(itertools.product([0.0, 2e-5, 1e-4, 5e-4], [5e-4, 2e-3, 5e-3, 1e-2], [0.0, 2e-5, 1e-4, 5e-4], [5e-4, 2e-3, 5e-3]))
lls = [(run_rating(*gp, tau2, upto=2017), gp) for gp in grid]
lls.sort(key=lambda z: -z[0])
HP = lls[0][1]
print(f"  tau2 (new QB) {tau2:.5f}; best drifts (QB game, QB season, defense game, defense season) {HP}; log lik {lls[0][0]:.1f} (worst {lls[-1][0]:.1f})")
_, POST = run_rating(*HP, tau2, record=True)
# his rating at season end: the pre-game rating of his next game is the post value; take the last game's post by re-running one step
post_end = []
# simplest exact route: the final state after each season = the pre-game value of a hypothetical next game with no drift.
th_end = {}
sea, qid, dfn, n, ep = (GG[x].to_numpy() for x in ("season", "id", "defteam", "db", "epa"))


def season_end_ratings(qg, qs, qgd, qsd, tau2, tau2d=0.004):
    th, P, ls, ph, Pd, lsd = {}, {}, {}, {}, {}, {}
    end = {}
    for i in range(len(n)):
        q, df, s = qid[i], dfn[i], sea[i]
        if q not in th:
            th[q], P[q] = 0.0, tau2
        else:
            P[q] += qs if ls[q] != s else qg
        if df not in ph:
            ph[df], Pd[df] = 0.0, tau2d
        else:
            Pd[df] += qsd if lsd[df] != s else qgd
        ls[q], lsd[df] = s, s
        if n[i] > 0:
            S_ = P[q] + Pd[df] + SIG2 / n[i]
            v = ep[i] / n[i] - th[q] - ph[df]
            kq, kd = P[q] / S_, Pd[df] / S_
            th[q] += kq * v
            ph[df] += kd * v
            P[q] -= kq * P[q]
            Pd[df] -= kd * Pd[df]
        end[(int(s), q)] = th[q]
    return end


END = season_end_ratings(*HP, tau2)
rd = np.array([END.get((int(s), q), np.nan) for s, q in zip(B["season"], B["id"])])
fd = cm.walk_ols(np.nan_to_num(rd), y, w, tgt)
print(f"  r of the season-end rating with the baseline's M1: {cm.r(rd, B['epa'].to_numpy()):.3f}")
report1("d: the rating at season end", fd)

print("\nEACH METHOD AGAINST METHOD A")
for lab, fc in (("b", fb), ("c", fc_), ("d", fd)):
    report1(f"{lab} against a", fc, fa_ref, "a")

# ------------------------------------------------------------------ target 2: the next game
header("TARGET 2: THE NEXT GAME'S EPA PER DROPBACK (QB games with 15+ dropbacks, test seasons 2018-2024)")
# noise ceiling: odd and even dropbacks within a game
dd = d.sort("season", "week", "game_id", "play_id").with_columns(odd=(pl.int_range(pl.len()).over("game_id", "id") % 2 == 1))
hh = dd.group_by("game_id", "id", "odd").agg(e=c("epa_x").mean(), n=pl.len()).pivot(on="odd", index=["game_id", "id"], values=["e", "n"])
hh = hh.join(GG.filter(c("db") >= cm.GAME_FLOOR).select("game_id", "id", "db"), on=["game_id", "id"])
rh = cm.r(hh["e_true"].to_numpy(), hh["e_false"].to_numpy())
print(f"a game's split-half r {rh:.3f}; stepped up to a game {2 * rh / (1 + rh):.3f} (QB games {hh.height:,}; mean dropbacks {hh['db'].mean():.1f})")

# per QB game: sums before the game this season, and last two seasons' sums
G2 = GG.with_columns(
    *[(c(x).cum_sum().over("season", "id") - c(x)).alias(f"pre_{x}") for x in SUMS],
)
for j in (1, 2):
    G2 = G2.join(AS.select(c("season") + j, "id", *[c(x).alias(f"h{j}_{x}") for x in SUMS]), on=["season", "id"], **LO)
G2 = G2.join(POST, on=["season", "week", "game_id", "id"], **LO)
G2 = G2.with_columns([c(x).fill_null(0.0) for x in G2.columns if x.startswith(("h1_", "h2_", "pre_"))])
ROWS = G2.filter(c("db") >= cm.GAME_FLOOR, c("season") >= 2017)
yg = (ROWS["epa"] / ROWS["db"]).to_numpy()
wg = ROWS["db"].to_numpy().astype(float)
sg = ROWS["season"].to_numpy().astype(int)
ig = ROWS["id"].to_numpy()
tg = sg >= 2018
kg = np.array([k_of("epa", int(s) - 1) for s in sg])


def game_baseline(cols=("db", "epa"), name="epa") -> np.ndarray:
    """The brief's in-season update: prior = b_T * last season's M1 (200+ seasons only), carried as
    k dropbacks, then this season's earlier dropbacks through the same shrink."""
    n1, e1 = (ROWS[f"h1_{x}"].to_numpy().astype(float) for x in cols)
    k = np.array([k_of(name, int(s) - 1) for s in sg])
    m_last = np.where(ROWS["h1_db"].to_numpy() >= cm.FLOOR, e1 / (n1 + k), 0.0)
    # b_T: the second pull's slope, fit on season pairs with targets before T (raw-centred, as here)
    pr = AS.filter(c("db") >= cm.FLOOR).select("season", "id", c(cols[0]).alias("n_a"), c(cols[1]).alias("e_a")).join(
        AS.filter(c("db") >= cm.FLOOR).select(c("season") - 1, "id", y_b=c("epa") / c("db"), w_b=c("db")), on=["season", "id"])
    ka = np.array([k_of(name, int(s)) for s in pr["season"]])
    xa = pr["e_a"].to_numpy() / (pr["n_a"].to_numpy() + ka)
    ta = pr["season"].to_numpy() + 1
    b = {}
    for T in np.unique(sg):
        ok = (ta < T) & np.isfinite(xa)
        b[T] = st.wls(xa[ok].reshape(-1, 1), pr["y_b"].to_numpy()[ok], pr["w_b"].to_numpy()[ok].astype(float))[0] if ok.sum() >= cm.MIN_FIT else 0.0
    prior = np.array([b[s] for s in sg]) * m_last
    n0, e0 = (ROWS[f"pre_{x}"].to_numpy().astype(float) for x in cols)
    return (k * prior + e0) / (k + n0)


def gwalk(x):
    return cm.walk_ols(np.nan_to_num(x), yg, wg, sg)


bg0 = game_baseline()
bg = gwalk(bg0)
print("game baseline against the league average:", cm.fmt(cm.gain(yg[tg], wg[tg], np.zeros(tg.sum()), bg[tg], ig[tg])))
RES2 = {}


def report2(label, fc, ref=None, refname="baseline") -> None:
    ref = bg if ref is None else ref
    ok = tg & np.isfinite(fc)
    gd = cm.gain(yg[ok], wg[ok], ref[ok], fc[ok], ig[ok], draws=1000)
    print(f"  {label:60s} vs {refname}: {cm.fmt(gd)}")
    if ref is bg:
        RES2[label] = gd
        print(f"      per season: {per_season(yg[ok], wg[ok], bg[ok], fc[ok], sg[ok])}")


def gchoose(cands: dict, prefer):
    fc = np.full(len(yg), np.nan)
    picks = []
    for T in np.unique(sg[tg]):
        te, tr = sg == T, sg < T
        best, bkey = None, prefer[0]
        for key in prefer:
            x = np.nan_to_num(cands[key])
            b = st.wls(x[tr].reshape(-1, 1), yg[tr], wg[tr])
            e = float(np.sum(wg[tr] * (yg[tr] - x[tr] * b[0]) ** 2))
            if best is None or e < best - 1e-12:
                best, bkey = e, key
        fc[te] = gwalk(cands[bkey])[te]
        picks.append((int(T), bkey))
    return fc, picks


# a: the pool over this season's earlier games and the two seasons before
def gpool(delta, cols=("db", "epa")):
    num = ROWS[f"pre_{cols[1]}"].to_numpy().astype(float)
    den = ROWS[f"pre_{cols[0]}"].to_numpy().astype(float)
    for j in (1, 2):
        num = num + delta**j * ROWS[f"h{j}_{cols[1]}"].to_numpy()
        den = den + delta**j * ROWS[f"h{j}_{cols[0]}"].to_numpy()
    return num / (den + kg)


GA = {dl: gpool(dl) for dl in DELTAS}
ga, picks = gchoose(GA, DELTAS)
print("\nMETHOD A, next game: delta chosen per test season:", picks)
report2("a: pooled", ga)
for dl in DELTAS:
    report2(f"  (reading) a at fixed delta {dl}", gwalk(GA[dl]))

# b: clean and pressured, through the baseline's structure on each, mixed by his own pressure share over the same games
print("\nMETHOD B, next game")


def sub_rate(nc, ec, name):
    n_ = ROWS[f"pre_{nc}"].to_numpy() + ROWS[f"h1_{nc}"].to_numpy()
    e_ = ROWS[f"pre_{ec}"].to_numpy() + ROWS[f"h1_{ec}"].to_numpy()
    mus = np.array([mu_of(name, int(s) - 1) for s in sg])  # last season's subset mean, known
    k = np.array([k_of(name, int(s) - 1) for s in sg])
    return mus + (e_ - mus * n_) / (n_ + k)


gmc, gmp = sub_rate("clean_n", "clean_epa", "clean"), sub_rate("press_n", "press_epa", "press")
pn = ROWS["pre_press_n"].to_numpy() + ROWS["h1_press_n"].to_numpy()
cn = ROWS["pre_clean_n"].to_numpy() + ROWS["h1_clean_n"].to_numpy()
pp = (pn + 0.29 * 50) / (pn + cn + 50)
gb = gwalk((1 - pp) * gmc + pp * gmp)
report2("b: clean/pressured", gb)

# c: the baseline's structure on capped EPA
print("\nMETHOD C, next game")
GC = {L: game_baseline(("db", f"cap{L}"), f"cap{L}") for L in CAPS}
gc, picks = gchoose(GC, CAPS)
print("  cap chosen per test season:", picks)
report2("c: capped", gc)
for L in CAPS:
    report2(f"  (reading) c at fixed cap {L}", gwalk(GC[L]))

# d: the rating
print("\nMETHOD D, next game")
pq, pd_ = ROWS["pre_q"].to_numpy(), ROWS["pre_d"].to_numpy()
gd_with = gwalk(pq + pd_)
gd_wo = gwalk(pq)
report2("d: the rating, with the opponent's defense", gd_with)
report2("d: the rating, without the opponent", gd_wo)

print("\nEACH METHOD AGAINST METHOD A, next game")
for lab, fc in (("b", gb), ("c", gc), ("d with the opponent", gd_with), ("d without", gd_wo)):
    report2(f"{lab} against a", fc, ga, "a")

# ------------------------------------------------------------------ designed runs (I225)
header("DESIGNED RUNS, APART FROM PASSES (I225): QB designed runs, rushers with 50+ dropbacks")
RS2 = RS.join(main, on=["season", "id"], **LO).join(AS.select("season", "id", "n_games", "db"), on=["season", "id"], **LO)
print(f"QB seasons with designed runs {RS2.height}; 20+ carries {RS2.filter(c('run_n') >= 20).height}; 10+ {RS2.filter(c('run_n') >= 10).height}")
print(RS2.filter(c("run_n") >= 20).group_by("season").agg(n=pl.len(), carries=c("run_n").mean().round(1), epa=(c("run_epa").sum() / c("run_n").sum()).round(3)).sort("season"))
RW = runs.with_columns(odd=c("week") % 2 == 1).group_by("season", "id", "odd").agg(e=c("epa_r").sum(), n=pl.len())
RW = RW.pivot(on="odd", index=["season", "id"], values=["e", "n"]).fill_null(0)
for fl in (RUN_FLOOR, RUN_FLOOR2):
    keep = RW.filter(c("n_true") + c("n_false") >= fl, c("n_true") > 0, c("n_false") > 0)
    rr_ = cm.r((keep["e_true"] / keep["n_true"]).to_numpy(), (keep["e_false"] / keep["n_false"]).to_numpy())
    lo, hi = cm.boot_r(keep["id"].to_numpy(), (keep["e_true"] / keep["n_true"]).to_numpy(), (keep["e_false"] / keep["n_false"]).to_numpy())
    sb = lambda x: 2 * x / (1 + x)  # noqa: E731
    print(f"floor {fl}: designed-run EPA a carry, split-half r {rr_:.3f} ({lo:.2f} to {hi:.2f}); stepped up to a season {sb(rr_):.3f}; QB seasons {keep.height}")
# carries a game: halves on games
gr = GG.filter(c("db") + c("run_n") > 0).with_columns(odd=c("week") % 2 == 1).group_by("season", "id", "odd").agg(rn=c("run_n").sum(), g=pl.len())
gr = gr.pivot(on="odd", index=["season", "id"], values=["rn", "g"]).fill_null(0).join(AS.filter(c("db") >= cm.FLOOR).select("season", "id"), on=["season", "id"])
gr = gr.filter(c("g_true") > 0, c("g_false") > 0)
rv = cm.r((gr["rn_true"] / gr["g_true"]).to_numpy(), (gr["rn_false"] / gr["g_false"]).to_numpy())
print(f"designed runs a game (200+ dropback seasons): split-half r {rv:.3f}, stepped up {2 * rv / (1 + rv):.3f}; QB seasons {gr.height}")

# season to season: stayers and movers
RP = AS.select("season", "id", "team", "run_n", "run_epa", "n_games", "db")
pp_ = RP.join(RP.with_columns(c("season") - 1), on=["season", "id"], suffix="_b").with_columns(mover=c("team") != c("team_b"))
for lab, sub, xa, xb in (
    ("designed-run EPA a carry (20+ both)", pp_.filter(c("run_n") >= RUN_FLOOR, c("run_n_b") >= RUN_FLOOR), c("run_epa") / c("run_n"), c("run_epa_b") / c("run_n_b")),
    ("designed-run EPA a carry (10+ both)", pp_.filter(c("run_n") >= RUN_FLOOR2, c("run_n_b") >= RUN_FLOOR2), c("run_epa") / c("run_n"), c("run_epa_b") / c("run_n_b")),
    ("designed runs a game (200+ dropbacks both)", pp_.filter(c("db") >= cm.FLOOR, c("db_b") >= cm.FLOOR), c("run_n") / c("n_games"), c("run_n_b") / c("n_games_b")),
):
    q = sub.with_columns(xa=xa, xb=xb)
    s_, m_ = q.filter(~c("mover")), q.filter(c("mover"))
    rs, rm = cm.r(s_["xa"], s_["xb"]), cm.r(m_["xa"], m_["xb"])
    lo, hi = cm.boot_r(s_["id"].to_numpy(), s_["xa"].to_numpy(), s_["xb"].to_numpy())
    print(f"  {lab:45s} stayers r {rs:.2f} ({lo:.2f} to {hi:.2f}, n {s_.height}); movers r {rm:.2f} (n {m_.height}); kept {rm / rs:.0%}")

# his run forecast: next season's designed-run EPA a carry, 20+ both
print("\nHIS RUN FORECAST: next season's designed-run EPA a carry (20+ carries both), his pulled rate against the league average")
RB = pp_.filter(c("run_n") >= RUN_FLOOR, c("run_n_b") >= RUN_FLOOR, c("season") >= 2016).with_columns(target=c("season") + 1).sort("target", "id")
mr = m1_of("run", RB)
yr_ = np.array([e / n_ - mu_of("run", int(t)) for e, n_, t in zip(RB["run_epa_b"], RB["run_n_b"], RB["target"])])
wr_ = RB["run_n_b"].to_numpy().astype(float)
tr_ = RB["target"].to_numpy().astype(int)
fr = cm.walk_ols(np.nan_to_num(mr), yr_, wr_, tr_)
okr = (tr_ >= 2018) & np.isfinite(fr)
print(f"  pairs {RB.height}; forecast rows (20 earlier pairs needed) {okr.sum()}, targets {sorted(set(tr_[okr].tolist()))}; k (through 2023) {k_of('run', 2023):.1f} carries")
if okr.sum() > 5:
    print("  pulled run rate against the league average:", cm.fmt(cm.gain(yr_[okr], wr_[okr], np.zeros(okr.sum()), fr[okr], RB["id"].to_numpy()[okr])))

# separate or together: next season's EPA per play over dropbacks and designed runs (200+ dropbacks both)
print("\nSEPARATE OR TOGETHER: next season's EPA per play over his dropbacks and designed runs (200+ dropbacks both, targets 2018-2024)")
yall = np.array([e / n_ for e, n_ in zip(*(B.select("target", "id").rename({"target": "season"}).join(AS.select("season", "id", "all_epa", "all_n"), on=["season", "id"], **LO)[x] for x in ("all_epa", "all_n")))])
mu_all_b = np.array([mu_of("all", int(t)) for t in B["target"]])
yall = yall - mu_all_b
wall = B.select("target", "id").rename({"target": "season"}).join(AS.select("season", "id", "all_n"), on=["season", "id"], **LO)["all_n"].to_numpy().astype(float)
tog = cm.walk_ols(np.nan_to_num(m1_of("all", B)), yall, wall, tgt)
own_s = B.select("season", "id").join(AS.select("season", "id", "run_n", "all_n"), on=["season", "id"], **LO)
sh = (own_s["run_n"] / own_s["all_n"]).to_numpy().astype(float)
# the run M1 for any carries: pull with the run k even below the floor
nr = own_s["run_n"].to_numpy().astype(float)
er = B.select("season", "id").join(AS.select("season", "id", "run_epa"), on=["season", "id"], **LO)["run_epa"].to_numpy().astype(float)
kr = np.array([k_of("run", int(t)) for t in B["season"]])
mur = np.array([mu_of("run", int(t)) for t in B["season"]])
m_run = np.where(nr > 0, (er - mur * nr) / (nr + kr), 0.0)
mua = np.array([mu_of("all", int(t)) for t in B["season"]])
sep = (1 - sh) * (mue + B["epa"].to_numpy()) + sh * (mur + m_run) - mua
sepf = cm.walk_ols(np.nan_to_num(sep), yall, wall, tgt)
oka = test & np.isfinite(sepf) & np.isfinite(tog) & np.isfinite(yall)
print(f"  mean designed-run share of his plays {np.nanmean(sh):.3f} (max {np.nanmax(sh):.3f}); run k {np.nanmean(kr):.1f} carries")
print("  together against the league average:", cm.fmt(cm.gain(yall[oka], wall[oka], np.zeros(oka.sum()), tog[oka], ids[oka])))
g4 = cm.gain(yall[oka], wall[oka], tog[oka], sepf[oka], ids[oka])
print("  separate against together:", cm.fmt(g4))
print(f"      per season: {per_season(yall[oka], wall[oka], tog[oka], sepf[oka], tgt[oka])}")
runners = oka & (sh >= 0.08)
if runners.sum() >= 10:
    print(f"  (reading) runners only (8%+ of plays designed runs, n {runners.sum()}):", cm.fmt(cm.gain(yall[runners], wall[runners], tog[runners], sepf[runners], ids[runners])))

# ------------------------------------------------------------------ the summary
header("SUMMARY: each method against the baseline (pass rule: the 90% interval above 0)")
for lab, (gd, _) in RES1.items():
    if "(reading)" not in lab:
        print(f"  next season  {lab:45s} {cm.fmt(gd)}  {'HOLDS' if gd['lo'] > 0 else 'no'}")
for lab, gd in RES2.items():
    if "(reading)" not in lab:
        print(f"  next game    {lab:45s} {cm.fmt(gd)}  {'HOLDS' if gd['lo'] > 0 else 'no'}")
print(f"  I225 separate against together                       {cm.fmt(g4)}  {'HOLDS' if g4['lo'] > 0 else 'no'}")

# ------------------------------------------------------------------ readings after the run (not pre-registered; marked)
header("READINGS AFTER THE RUN (not pre-registered): is the rating's next-game gain just the opponent? (rule k: the simpler version)")
DG = GG.group_by("season", "week", "defteam").agg(ae=c("epa").sum(), an=c("db").sum()).sort("season", "week", "defteam")
DG = DG.with_columns(pre_ae=c("ae").cum_sum().over("season", "defteam") - c("ae"), pre_an=c("an").cum_sum().over("season", "defteam") - c("an"))
DS = DG.group_by("season", "defteam").agg(h_ae=c("ae").sum(), h_an=c("an").sum())
DG = DG.join(DS.with_columns(c("season") + 1), on=["season", "defteam"], **LO).with_columns(c("h_ae").fill_null(0.0), c("h_an").fill_null(0.0))
OPP = ROWS.select("season", "week", "defteam").join(DG.select("season", "week", "defteam", "pre_ae", "pre_an", "h_ae", "h_an"), on=["season", "week", "defteam"], **LO)
oe = {kd: ((OPP["pre_ae"] + 0.5 * OPP["h_ae"]) / (OPP["pre_an"] + 0.5 * OPP["h_an"] + kd)).to_numpy() for kd in (250, 500, 1000, 2000)}
for kd, x in oe.items():
    f2 = cm.walk_ols(np.column_stack([np.nan_to_num(GA[0.5]), np.nan_to_num(x)]), yg, wg, sg)
    report2(f"  (reading) a (delta 0.5) + the opponent's pooled allowed rate, k {kd}", f2)
f3 = cm.walk_ols(np.column_stack([np.nan_to_num(GA[0.5]), pd_]), yg, wg, sg)
report2("  (reading) a (delta 0.5) + the rating's defense term", f3)
report2("  (reading) the rating with the opponent, against a + the opponent's allowed rate (k 1000)", gd_with,
        cm.walk_ols(np.column_stack([np.nan_to_num(GA[0.5]), np.nan_to_num(oe[1000])]), yg, wg, sg), "a + opp")
print(f"  QB-run premium: QB designed runs' mean EPA over all runs in the cell, by season: "
      + "; ".join(f"{t} {mu_of('run', t):+.3f}" for t in data.SEASONS))
