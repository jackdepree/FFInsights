"""play-caller exploration, step 2: the noise ceiling, the planted-effect check, movers, the latent
class, the mid-season changes and each bet against its pass rule.

    PCF_DATA_DIR=... uv run python projects/play-caller/explore/analysis.py > .../analysis.txt
"""

from __future__ import annotations

import numpy as np
import polars as pl

import common as K
from pcf.data.sources import wikipedia_staff as WS
from pcf.experts.coaching_choices import data as CD
from pcf.validation.consistency import consistency

c = pl.col
RNG = np.random.default_rng(2026)
pl.Config.set_tbl_rows(40)


def head(t):
    print(f"\n=== {t} ===")


def fmt(x, lo=None, hi=None, d=3):
    s = f"{x:+.{d}f}"
    return s if lo is None else f"{s} ({lo:+.{d}f} to {hi:+.{d}f})"


P = K.plays()
ST = K.staff(P)

# ------------------------------------------------------------------ team-season values
FULL = {u: K.unit_values(P, u) for u in ("off", "def")}
SCALE = {u: K.league_scale(FULL[u]) for u in FULL}
Z = {u: K.wide(K.standardise(FULL[u], SCALE[u]), u, ["team", "season"]) for u in FULL}

# ------------------------------------------------------------------ noise ceiling
head("NOISE CEILING (team-season values; sd in raw units)")
P1 = K.plays(K.DATA / "play_caller" / "plays_seed1.parquet")
FULL1 = {u: K.unit_values(P1, u) for u in ("off", "def")}
# weekly values for split halves (the consistency module wants one row per team-game)
REL = {}
for u, ms in K.MEASURES.items():
    for m, (src, col, surp) in ms.items():
        d = P.filter(c("measure") == src)
        if surp:  # readability: odd and even weeks scored apart
            halves = []
            for odd in (1, 0):
                h = K.values(d.filter(c("week") % 2 == odd), col, c(col) + "|0", True, False)
                halves.append(h.select("key", "season", v="v", n="n"))
            j = halves[0].join(halves[1], on=["key", "season"], suffix="_e")
            wr = float(np.corrcoef(j["v"], j["v_e"])[0, 1])
            full = FULL[u].filter(c("measure") == m)
            nx = full.with_columns(c("season") - 1)
            jj = full.join(nx, on=["team", "season"], suffix="_n")
            sr = float(np.corrcoef(jj["v"], jj["v_n"])[0, 1])
        else:
            g = d.group_by(c(col).alias("team"), "season", "week").agg(v=(c("y") - c("p")).mean())
            r = consistency(g, ["v"]).row(0, named=True)
            wr, sr = r["week_r"], r["season_r"]
        a = FULL[u].filter(c("measure") == m).join(
            FULL1[u].filter(c("measure") == m), on=["team", "season"], suffix="_1"
        )
        fit = float((a["v"] - a["v_1"]).std() / a["v"].std())
        REL[m] = float(np.clip(sr, 0.1, 0.7))
        print(f"{u:3} {m:10} odd/even weeks r {wr:+.2f}  season r {sr:+.2f}  "
              f"fitting noise {fit:.2f} of the between-team sd  sd {a['v'].std():.4f}  "
              f"team-seasons {a.height}")  # fmt: skip

# ------------------------------------------------------------------ team-season table
def clean_table(u):
    coord = K.COORD[u]
    return (
        ST.filter((c("n_hc") == 1) & ~c(f"{coord}_changed"))
        .select("team", "season", "hc", coord=coord)
        .join(Z[u], on=["team", "season"])
    )


CLEAN = {u: clean_table(u) for u in ("off", "def")}
HIST = {u: K.Histories(CLEAN[u], u, REL) for u in ("off", "def")}


def rows_for(u, before=False):
    """One row per clean team-season with a named coordinator who isn't the head coach: the two
    men's histories elsewhere, the team's previous season, and what it called."""
    h = HIST[u]
    ms = h.ms
    prev = {(r["team"], r["season"] + 1): r for r in Z[u].to_dicts()}
    out = []
    for r in CLEAN[u].to_dicts():
        if r["coord"] is None or r["hc"] is None or r["coord"] == r["hc"]:
            continue
        kw = {"before": r["season"]} if before else {}
        hh, nh = h.get(r["hc"], r["team"], r["coord"], **kw)
        hc_, nc = h.get(r["coord"], r["team"], r["hc"], **kw)
        pr = prev.get((r["team"], r["season"]))
        own = np.array([np.nan if pr is None or pr[m] is None else pr[m] * REL[m] for m in ms])
        z = np.array([np.nan if r[m] is None else r[m] for m in ms])
        out.append({"team": r["team"], "season": r["season"], "hc": r["hc"], "coord": r["coord"],
                    "z": z, "hHC": hh, "nHC": nh, "hC": hc_, "nC": nc, "own": own})  # fmt: skip
    return out


def testable(rows):
    """Rows where both men have history elsewhere on at least one shared measure."""
    out = []
    for r in rows:
        m = ~np.isnan(r["z"]) & (r["nHC"] > 0) & (r["nC"] > 0)
        if m.any():
            out.append({**r, "m": m})
    return out


ALL = {u: rows_for(u) for u in ("off", "def")}
T = {u: testable(ALL[u]) for u in ALL}
for u in ("off", "def"):
    print(f"{u}: clean team-seasons with both men named {len(ALL[u])}, both with history "
          f"elsewhere {len(T[u])}")  # fmt: skip


# ------------------------------------------------------------------ predictor comparisons
def stack(rows, key):
    X = np.array([r[key] for r in rows])
    M = np.array([r["m"] for r in rows])
    return np.where(M, np.nan_to_num(X), 0.0), M


def calibrated_sse(rows, key):
    """Per row: the mean squared error of slope * h, the slope (per measure) fit on the other
    seasons, so a predictor is never punished for its scale."""
    X, M = stack(rows, key)
    Y = stack(rows, "z")[0]
    season = np.array([r["season"] for r in rows])
    pred = np.zeros_like(X)
    for s in np.unique(season):
        tr, te = season != s, season == s
        b = (X[tr] * Y[tr] * M[tr]).sum(0) / np.maximum((X[tr] ** 2 * M[tr]).sum(0), 1e-9)
        pred[te] = X[te] * np.clip(b, 0, 2)
    err = ((Y - pred) ** 2 * M).sum(1) / M.sum(1)
    return err


def compare(rows, a="hHC", b="hC", groups="hc", label=""):
    """Positive: `b` (the coordinator) predicts the unit's calls better than `a`."""
    d = calibrated_sse(rows, a) - calibrated_sse(rows, b)
    g = np.array([r[groups] for r in rows])
    lo, hi = K.boot(d, g)
    return d.mean(), lo, hi, (d > 0).mean()


def slopes(rows, keys, groups="hc"):
    """Joint regression (no intercept, pooled over measures): the weight on each predictor."""
    Y, M = stack(rows, "z")
    Xs = [stack(rows, k)[0] for k in keys]
    g = np.array([r[groups] for r in rows])

    def fit(idx):
        keep = M[idx].ravel()
        X = np.column_stack([x[idx].ravel()[keep] for x in Xs])
        return np.linalg.lstsq(X, Y[idx].ravel()[keep], rcond=None)[0]

    full = fit(np.arange(len(rows)))
    rng = np.random.default_rng(7)
    ids = [np.flatnonzero(g == x) for x in np.unique(g)]
    draws = np.array([fit(np.concatenate([ids[i] for i in rng.integers(0, len(ids), len(ids))]))
                      for _ in range(1000)])  # fmt: skip
    return full, np.percentile(draws, [5, 95], axis=0)


# ------------------------------------------------------------------ latent class
def loglik(rows, h):
    """(n rows, 2): the log density of each team-season under the coordinator, the head coach."""
    out = []
    for r in rows:
        m = r["m"]
        z = r["z"][m]
        vals = []
        for hk, nk in (("hC", "nC"), ("hHC", "nHC")):
            v = h.var(r[nk])[m]
            vals.append(float((-0.5 * (np.log(2 * np.pi * v) + (z - r[hk][m]) ** 2 / v)).sum()))
        out.append(vals)
    return np.array(out)


GRID = np.linspace(0.0, 1.0, 201)


def fit_pi(L):
    d = np.clip(L[:, 1] - L[:, 0], -50, 50)
    return GRID[np.argmax([np.log(g + (1 - g) * np.exp(d) + 1e-300).sum() for g in GRID])]


def posterior(L, pi):
    a = pi * np.exp(L[:, 0] - L.max(1))
    b = (1 - pi) * np.exp(L[:, 1] - L.max(1))
    return a / (a + b)


def latent(rows, u, group="coord", draws=300):
    L = loglik(rows, HIST[u])
    pi = fit_pi(L)
    g = np.array([r[group] for r in rows])
    ids = [np.flatnonzero(g == x) for x in np.unique(g)]
    rng = np.random.default_rng(5)
    bs = [fit_pi(L[np.concatenate([ids[i] for i in rng.integers(0, len(ids), len(ids))])])
          for _ in range(draws)]  # fmt: skip
    return pi, np.percentile(bs, [5, 95]), posterior(L, pi)


# ------------------------------------------------------------------ planted effect (W37)
def fake(rows):
    """Fake men: each row gets another row's histories from the same season (no true link)."""
    season = np.array([r["season"] for r in rows])
    out = [dict(r) for r in rows]
    for keys in (("hC", "nC"), ("hHC", "nHC")):
        for s in np.unique(season):
            idx = np.flatnonzero(season == s)
            perm = RNG.permutation(idx)
            for i, j in zip(idx, perm, strict=True):
                for k in keys:
                    out[i][k] = rows[j][k]
    for r in out:
        r["m"] = ~np.isnan(r["z"]) & (r["nHC"] > 0) & (r["nC"] > 0)
    return [r for r in out if r["m"].any()]


def planted(rows, s, pi0):
    """Real calls plus s x the history of a fake caller: the fake coordinator with chance pi0,
    else the fake head coach."""
    out = []
    truth = []
    for r in rows:
        coord = RNG.random() < pi0
        h = r["hC"] if coord else r["hHC"]
        out.append({**r, "z": r["z"] + s * np.nan_to_num(h)})
        truth.append(coord)
    return out, np.array(truth)


head("PLANTED-EFFECT CHECK (fake men from other teams of the same season, on the real calls)")
for u in ("off", "def"):
    reps = 40
    for s, pi0 in ((0.0, 0.5), (1.0, 0.0), (1.0, 0.5), (1.0, 0.8), (1.0, 1.0), (2.0, 0.5),
                   (2.0, 0.8)):  # fmt: skip
        pis, deltas, sl, acc = [], [], [], []
        for _ in range(reps):
            f = fake(T[u])
            pz, truth = planted(f, s, pi0)
            L = loglik(pz, HIST[u])
            pi = fit_pi(L)
            pis.append(pi)
            post = posterior(L, pi)
            acc.append(((post > 0.5) == truth).mean())
            d = calibrated_sse(pz, "hHC") - calibrated_sse(pz, "hC")
            deltas.append(d.mean())
            Y, M = stack(pz, "z")
            X = np.column_stack([stack(pz, k)[0][M] for k in ("hC", "hHC")])
            sl.append(np.linalg.lstsq(X, Y[M], rcond=None)[0])
        sl = np.array(sl).mean(0)
        print(f"{u} strength {s:.0f}, true share coordinator {pi0:.1f}: latent share "
              f"{np.mean(pis):.2f} (80% {np.quantile(pis, .1):.2f}-{np.quantile(pis, .9):.2f}), "
              f"rows classed right {np.mean(acc):.2f}; slopes coord {sl[0]:+.2f} hc {sl[1]:+.2f} "
              f"(planted {s * pi0:+.2f} / {s * (1 - pi0):+.2f}); MSE(hc)-MSE(coord) "
              f"{np.mean(deltas):+.4f}")  # fmt: skip


# ------------------------------------------------------------------ movers
head("MOVERS (the two men's histories elsewhere; positive = the coordinator predicts better)")
for u in ("off", "def"):
    rows = T[u]
    d, lo, hi, share = compare(rows)
    print(f"{u}: n {len(rows)}; MSE(head coach) - MSE(coordinator) {fmt(d, lo, hi, 4)}; "
          f"share of team-seasons nearer the coordinator {share:.2f}")  # fmt: skip
    own = calibrated_sse(rows, "own")
    zero = np.array([np.mean(r["z"][r["m"]] ** 2) for r in rows])
    print(f"    mean squared error (z): league average {zero.mean():.3f}, head coach "
          f"{calibrated_sse(rows, 'hHC').mean():.3f}, coordinator "
          f"{calibrated_sse(rows, 'hC').mean():.3f}, own previous season {own.mean():.3f}")
    for keys in (["hHC", "hC"], ["hHC", "hC", "own"]):
        b, ci = slopes(rows, keys)
        print("    joint weights " + ", ".join(
            f"{k} {b[i]:+.2f} ({ci[0, i]:+.2f} to {ci[1, i]:+.2f})" for i, k in enumerate(keys)))
    for j, m in enumerate(K.MEASURES[u]):
        sub = [r for r in rows if r["m"][j]]
        sub = [{**r, "m": np.eye(len(r["m"]), dtype=bool)[j] & r["m"]} for r in sub]
        if len(sub) < 30:
            print(f"    {m:10} n {len(sub)} (too few)")
            continue
        d, lo, hi, share = compare(sub)
        b, ci = slopes(sub, ["hHC", "hC", "own"])
        print(f"    {m:10} n {len(sub):3}  MSE gap {fmt(d, lo, hi, 4)}  weights hc {b[0]:+.2f} "
              f"coord {b[1]:+.2f} own {b[2]:+.2f}")
    # earlier seasons only, for the histories
    early = testable(rows_for(u, before=True))
    d, lo, hi, share = compare(early)
    print(f"    histories from earlier seasons only: n {len(early)}, gap {fmt(d, lo, hi, 4)}")


# ------------------------------------------------------------------ the oracle's room
head("HINDSIGHT ORACLE (per team-season, the better of the two calibrated histories; "
     "beside the same with fake men)")
for u in ("off", "def"):
    def room(rows):
        a, b = calibrated_sse(rows, "hHC"), calibrated_sse(rows, "hC")
        zero = np.array([np.mean(r["z"][r["m"]] ** 2) for r in rows])
        return 1 - np.minimum(a, b).mean() / zero.mean(), 1 - a.mean() / zero.mean()

    real = room(T[u])
    fk = np.array([room(fake(T[u])) for _ in range(30)])
    print(f"{u}: oracle removes {real[0]:.0%} of the league-average error (head coach alone "
          f"{real[1]:.0%}); fake men: oracle {fk[:, 0].mean():.0%}, head coach alone "
          f"{fk[:, 1].mean():.0%}")


# ------------------------------------------------------------------ latent class
head("LATENT CLASS (share of team-seasons where the coordinator calls)")
POST = {}
for u in ("off", "def"):
    pi, ci, post = latent(T[u], u)
    POST[u] = post
    print(f"{u}: share {pi:.2f} (90% {ci[0]:.2f} to {ci[1]:.2f}), n {len(T[u])}; "
          f"mean posterior {post.mean():.2f}; rows with posterior beyond 0.8 or under 0.2: "
          f"{((post > 0.8) | (post < 0.2)).mean():.2f}")
    LB = K.labels()
    side = np.array([LB.get(r["hc"], "") for r in T[u]])
    for lab in ("off", "def"):
        if (side == lab).sum() > 9:
            print(f"    head coaches labelled {lab}: share coordinator-called "
                  f"{post[side == lab].mean():.2f} (n {(side == lab).sum()}; own fit "
                  f"{fit_pi(loglik([r for r, s in zip(T[u], side, strict=True) if s == lab], HIST[u])):.2f})")  # noqa: E501


# ------------------------------------------------------------------ H262
head("H262: share of offensive coordinators who called (each counted once)")


def per_oc(rows, p):
    who = np.array([r["coord"] for r in rows])
    names = np.unique(who)
    mean = np.array([p[who == n].mean() for n in names])
    return names, mean, (mean > 0.5).astype(float)


rows = T["off"]
names, mean, called = per_oc(rows, POST["off"])
rng = np.random.default_rng(3)
L = loglik(rows, HIST["off"])
who = np.array([r["coord"] for r in rows])
ids = [np.flatnonzero(who == n) for n in names]
bs, bs_soft = [], []
for _ in range(1000):
    pick = rng.integers(0, len(ids), len(ids))
    idx = np.concatenate([ids[i] for i in pick])
    post = posterior(L, fit_pi(L[idx]))
    m = np.array([post[ids[i]].mean() for i in pick])
    bs.append((m > 0.5).mean())
    bs_soft.append(m.mean())
print(f"latent class: {len(names)} OCs testable; share who called in most of their seasons "
      f"{called.mean():.2f} (90% {np.percentile(bs, 5):.2f} to {np.percentile(bs, 95):.2f}); "
      f"mean posterior per OC {mean.mean():.2f} (90% {np.percentile(bs_soft, 5):.2f} to "
      f"{np.percentile(bs_soft, 95):.2f}); team-seasons {POST['off'].mean():.2f} "
      f"({(POST['off'] > 0.5).mean():.2f} classed)")
near = np.array([np.mean((r["z"][r["m"]] - r["hC"][r["m"]]) ** 2)
                 < np.mean((r["z"][r["m"]] - r["hHC"][r["m"]]) ** 2) for r in rows], float)
_, nm, nc = per_oc(rows, near)
print(f"nearer-history count: OCs {nc.mean():.2f}, team-seasons {near.mean():.2f}")
# what the same counts give with fake men and no link
fk = []
for _ in range(100):
    f = fake(rows)
    Lf = loglik(f, HIST["off"])
    pf = posterior(Lf, fit_pi(Lf))
    _, _, cf = per_oc(f, pf)
    nf = np.mean([np.mean((r["z"][r["m"]] - r["hC"][r["m"]]) ** 2)
                  < np.mean((r["z"][r["m"]] - r["hHC"][r["m"]]) ** 2) for r in f])
    fk.append((cf.mean(), nf, fit_pi(Lf)))
fk = np.array(fk)
print(f"  with fake men (no information at all), 100 draws: latent OC share {fk[:, 0].mean():.2f} "
      f"(80% {np.quantile(fk[:, 0], .1):.2f}-{np.quantile(fk[:, 0], .9):.2f}), nearer count "
      f"{fk[:, 1].mean():.2f}, latent team-season share {fk[:, 2].mean():.2f}")
nseas = pl.DataFrame({"coord": who}).group_by("coord").len()
print(f"  testable seasons per OC: median {nseas['len'].median()}, one only "
      f"{(nseas['len'] == 1).sum()} of {nseas.height}")


# ------------------------------------------------------------------ H263
head("H263: the past-jobs rule against the CEO's labels")
raw = pl.read_parquet(K.DATA / "coordinators" / "coordinators.parquet")
first_hc = K.game_dates(P).group_by("hc").agg(c("season").min())
first = {r["hc"]: r["season"] for r in first_hc.to_dicts()}


def table_jobs(name, upto):
    got = []
    for r in raw.filter(c("season") < upto).to_dicts():
        for side, cols in (("off", ("oc", "oc_final")), ("def", ("dc", "dc_final"))):
            txt = " ; ".join(r[x] or "" for x in cols)
            names = [CD.person(n) for n in txt.replace(" and ", ";").split(";")]
            if name in names:
                got.append((r["season"], side))
    return got


def rule(jobs):
    if not jobs:
        return None
    last = max(s for s, _ in jobs)
    sides = {side for s, side in jobs if s == last}
    return sides.pop() if len(sides) == 1 else None


stints = WS.coach_stints()
stints = stints.with_columns(who=c("name").map_elements(CD.person, return_dtype=pl.String))


def page_jobs(name, upto):
    d = stints.filter((c("who") == name) & (c("season") < upto) & c("role").is_in(["oc", "dc"]))
    return [(r["season"], "off" if r["role"] == "oc" else "def") for r in d.to_dicts()]


LB = K.labels()
RULE, RULE_PAGES, detail = {}, {}, []
for name, lab in sorted(LB.items()):
    f = first.get(name)
    a = rule(table_jobs(name, f or 2025))
    b = rule(table_jobs(name, f or 2025) + page_jobs(name, f or 2025))
    RULE[name], RULE_PAGES[name] = a, b
    detail.append((name, lab, f, a, b))
for row in detail:
    print(f"  {row[0]:18} CEO {row[1]}  first HC {row[2]}  staff table {row[3]}  "
          f"with coach pages {row[4]}")
for label, rr in (("staff table", RULE), ("staff table and coach pages", RULE_PAGES)):
    cov = [n for n in LB if rr[n]]
    agree = [n for n in cov if rr[n] == LB[n]]
    print(f"{label}: covers {len(cov)} of {len(LB)} ({len(cov) / len(LB):.0%}); agrees "
          f"{len(agree)} of {len(cov)} ({len(agree) / max(len(cov), 1):.0%}); misses "
          f"{[(n, rr[n], LB[n]) for n in cov if rr[n] != LB[n]]}")

# ------------------------------------------------------------------ H264 and I891
head("H264: the opposite unit against its coordinator, clear-side head coaches")
for label, rr in (("staff-table rule (primary)", RULE), ("with coach pages", RULE_PAGES)):
    clear = {n: s for n, s in rr.items() if s and s == LB.get(n)}
    print(f"-- {label}: {len(clear)} clear-side coaches "
          f"({sum(s == 'off' for s in clear.values())} off, "
          f"{sum(s == 'def' for s in clear.values())} def)")
    for hc_side, u in (("off", "def"), ("def", "off"), ("off", "off"), ("def", "def")):
        rows = [r for r in T[u] if clear.get(r["hc"]) == hc_side]
        kind = "OPPOSITE" if hc_side != u else "same side (contrast)"
        if len(rows) < 10:
            print(f"  {hc_side}-side head coach, {u} unit [{kind}]: n {len(rows)} too few")
            continue
        d, lo, hi, share = compare(rows)
        b, ci = slopes(rows, ["hHC", "hC"])
        print(f"  {hc_side}-side head coach, {u} unit [{kind}]: n {len(rows)} team-seasons, "
              f"{len({r['hc'] for r in rows})} coaches; MSE(hc)-MSE(coord) {fmt(d, lo, hi, 4)}; "
              f"nearer the coordinator {share:.2f}; weights hc {b[0]:+.2f} coord {b[1]:+.2f}")

head("I891: no condition, both units, 19 shuffled copies of the coordinator")
for u in ("off", "def"):
    rows = T[u]
    d, lo, hi, share = compare(rows)

    def shuffled(rows):
        season = np.array([r["season"] for r in rows])
        out = [dict(r) for r in rows]
        for s in np.unique(season):
            idx = np.flatnonzero(season == s)
            for i, j in zip(idx, RNG.permutation(idx), strict=True):
                out[i]["hC"], out[i]["nC"] = rows[j]["hC"], rows[j]["nC"]
        for r in out:
            r["m"] = r["m"] & (r["nC"] > 0)
        return [r for r in out if r["m"].any()]

    base = calibrated_sse(rows, "hC")
    copies = []
    for _ in range(19):
        sh = shuffled(rows)
        copies.append((calibrated_sse(sh, "hHC") - calibrated_sse(sh, "hC")).mean())
    print(f"{u}: gap {fmt(d, lo, hi, 4)}; copies (coordinator shuffled) min {min(copies):+.4f} "
          f"max {max(copies):+.4f}; coordinator's own gain over league average "
          f"{np.mean([np.mean(r['z'][r['m']] ** 2) for r in rows]) - base.mean():+.4f}")
# defense calls only (blitz and box) and the faced pass rate apart
for label, keep in (("def calls only (blitz, box)", [0, 1]), ("def faced pass rate", [2])):
    sub = []
    for r in T["def"]:
        mm = np.zeros(3, bool)
        mm[keep] = True
        m = r["m"] & mm
        if m.any():
            sub.append({**r, "m": m})
    d, lo, hi, share = compare(sub)
    print(f"{label}: n {len(sub)}; gap {fmt(d, lo, hi, 4)}")

# ------------------------------------------------------------------ team-season table for events
import events  # noqa: E402

events.run(P, ST, SCALE, HIST, REL, RNG)

# save the posteriors for the report
pl.DataFrame(
    {
        "team": [r["team"] for r in T["off"]] + [r["team"] for r in T["def"]],
        "season": [r["season"] for r in T["off"]] + [r["season"] for r in T["def"]],
        "unit": ["off"] * len(T["off"]) + ["def"] * len(T["def"]),
        "hc": [r["hc"] for r in T["off"]] + [r["hc"] for r in T["def"]],
        "coordinator": [r["coord"] for r in T["off"]] + [r["coord"] for r in T["def"]],
        "p_coordinator": list(POST["off"]) + list(POST["def"]),
    }
).write_parquet(K.DATA / "play_caller" / "posteriors.parquet")
