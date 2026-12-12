"""The build's run (decision 0095): the ladder on the frozen 2016-2020 fit, the five tests, the
walk-forward history with the three-part whose-is-it, the yardstick, and the report.

    python -m pcf.experts.roles_archetypes_v2.run            # everything, logged to MLflow
    python -m pcf.experts.roles_archetypes_v2.run --no-log   # the report only

History (`outputs/roles-archetypes-v2/<run_id>/history.parquet`): one row per player-season,
2016-2024: his depth-chart position (read only), snaps, the 29 shrunk rates, and for each code k:
`a{k}` applies (0-1), `v{k}` value (signed, centred on those it applies to, 0 when it doesn't),
`p{k}` his own part (within his position, shrunk) with `p{k}_lo`/`p{k}_hi` (90%) and `t{k}` the
team-season's part; plus `version` (last season the space saw), `in_fit`, `as_of`, `train_end`,
`cadence` (retrospective).
"""

# ruff: noqa: E501, E702, E731, I001, UP037
from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.log import get_logger
from pcf.experts.roles_archetypes_v2 import data as D
from pcf.experts.roles_archetypes_v2 import embed as E
from pcf.experts.roles_archetypes_v2 import evaluate as V
from pcf.experts.roles_archetypes_v2 import whose as W
from scipy.optimize import linear_sum_assignment

log = get_logger(__name__)
c = pl.col
PROJECT = "roles-archetypes-v2"
V1_RUN = "696a3f0b827f48549dfc9e3393655df1"
COPIES = 19
SEEDS = (0, 1, 2)
REPORT_DIR = Path(__file__).resolve().parents[4] / "projects" / PROJECT / "build"


class Report:
    def __init__(self) -> None:
        self.lines: list[str] = []
        self.metrics: dict[str, float] = {}

    def __call__(self, s: str = "") -> None:
        print(s, flush=True)
        self.lines.append(str(s))

    def metric(self, k: str, v: float) -> None:
        if np.isfinite(v):
            self.metrics[k] = float(v)


# ------------------------------------------------------------------ the ladder
def scaled(s: pl.DataFrame, seasons) -> tuple[E.Scale, np.ndarray, np.ndarray]:
    f = s.filter(c("season").is_in(list(seasons)))
    X, Ex = V.rates_expo(f)
    sc = E.Scale(X)
    return sc, sc(X), Ex


def freeze_all(rung: E.Rung, sc: E.Scale, X: np.ndarray, Ex: np.ndarray, ref: np.ndarray | None = None) -> E.Placed:
    """Gate and centres for one rung. With `ref` (the first fit's codes on the same rows) the codes are
    matched to it: reordered, and sign-flipped for PCA, so a code means the same thing each season."""
    if ref is not None:
        Z = rung.f(X)
        corr = np.nan_to_num(np.corrcoef(Z.T, ref.T)[: Z.shape[1], Z.shape[1]:])
        use = np.abs(corr) if rung.name == "PCA" else corr
        r, cidx = linear_sum_assignment(-use)
        order = np.empty(Z.shape[1], int)
        order[cidx] = r
        sign = np.where(np.diag(corr[np.ix_(order, range(Z.shape[1]))]) < 0, -1.0, 1.0) if rung.name == "PCA" else np.ones(Z.shape[1])
        base = rung.f
        rung = E.Rung(rung.name, lambda A: base(A)[:, order] * sign, rung.kept, rung.seed)
    return E.freeze(rung, sc, X, Ex)


def fit_rungs(s: pl.DataFrame, h: pl.DataFrame, out: Report) -> tuple[dict[str, E.Placed], E.Scale]:
    sc, X, Ex = scaled(s, D.FIT)
    ae = {}
    for seed in SEEDS:
        r = E.fit_ae(X, seed=seed)
        pl_ = E.freeze(r, sc, X, Ex)
        R, _, _ = V.code_checks(pl_, s.filter(c("season").is_in(list(D.FIT))), h.filter(c("season").is_in(list(D.FIT))), draws=50)
        # the seed is chosen on fit seasons only: median halves repeat over its active codes, on fit seasons
        sz, hz = V.coded(pl_, s.filter(c("season").is_in(list(D.FIT))), h.filter(c("season").is_in(list(D.FIT))))
        A = sz.select([f"a{k}" for k in range(E.K)]).to_numpy()
        act = E.active_codes(A)
        hr = [V.halves_r(hz, sz, k, D.FIT) for k in act]
        ae[seed] = (float(np.nanmedian(hr)) if hr else -1.0, len(act), r, pl_)
        out(f"  autoencoder seed {seed}: kept {r.kept:.2f} of the fit's variance; {len(act)} active codes; fit seasons' median halves r {ae[seed][0]:.3f}")
    best = max(ae, key=lambda k: (ae[k][0] if ae[k][1] >= 6 else -1 + ae[k][0]))
    out(f"  -> seed {best} chosen (fit seasons only)")
    placed = {"PCA": E.freeze(E.fit_pca(X), sc, X, Ex), "NMF": E.freeze(E.fit_nmf(X), sc, X, Ex), "autoencoder": ae[best][3]}
    return placed, sc


def describe(placed: E.Placed, k: int, top: int = 3) -> str:
    w = placed.W[:, k]
    idx = np.argsort(-w)[:top]
    return ", ".join(f"{D.RN[i]} {w[i]:+.2f}" for i in idx)


# ------------------------------------------------------------------ T3: shuffled copies
def shuffle_frame(s: pl.DataFrame, seed: int) -> pl.DataFrame:
    """Each rate (with its exposure) moved to another player of the same season and position, one rate at a time."""
    rng = np.random.default_rng(seed)
    key = (s["season"].cast(pl.Utf8) + s["pos"]).to_numpy()
    cols = {}
    for k in D.RN:
        order = np.arange(s.height)
        for g in np.unique(key):
            idx = np.flatnonzero(key == g)
            order[idx] = idx[rng.permutation(len(idx))]
        cols[k] = s[k].to_numpy()[order]
        cols[f"e_{k}"] = s[f"e_{k}"].to_numpy()[order]
    return s.with_columns(*[pl.Series(k, v) for k, v in cols.items()])


def persistence(placed: E.Placed, s: pl.DataFrame) -> float:
    sz, _ = V.coded(placed, s, s.head(0).with_columns(half=pl.lit(0)))
    A = sz.select([f"a{k}" for k in range(len(placed.centre))]).to_numpy()
    rs = []
    for k in E.active_codes(A[sz["season"].is_in(list(D.TEST)).to_numpy()]):
        p = V.season_pairs(sz, k)
        if p.height > 30:
            rs.append(float(np.corrcoef(p["rate"], p["rate_n"])[0, 1]))
    return float(np.median(rs)) if rs else float("nan")


def build_rung(name: str, X: np.ndarray, seed: int = 0) -> E.Rung:
    return {"PCA": lambda: E.fit_pca(X), "NMF": lambda: E.fit_nmf(X), "autoencoder": lambda: E.fit_ae(X, seed=seed)}[name]()


def test_copies(name: str, seed: int, s: pl.DataFrame, real: float, out: Report) -> bool:
    null = []
    for k in range(COPIES):
        sc_ = shuffle_frame(s, get_config().seed + 7000 + k)
        sc, X, Ex = scaled(sc_, D.FIT)
        pl_ = E.freeze(build_rung(name, X, seed), sc, X, Ex)
        null.append(persistence(pl_, sc_))
    best = float(np.nanmax(null))
    ok = real > best
    out(f"\n== T3: the chosen rung ({name}) against {COPIES} shuffled copies (each rate moved to another player of the same season and position, rung refit): median season-to-season r of the codes: real {real:.3f}; copies' best {best:.3f} -> {'PASSES' if ok else 'FAILS'}")
    out.metric("t3_real", real)
    out.metric("t3_best_copy", best)
    return ok


# ------------------------------------------------------------------ whose-is-it, walk-forward
def code_tables(placed: E.Placed, s: pl.DataFrame, h: pl.DataFrame, upto: int):
    sz, hz = V.coded(placed, s.filter(c("season") <= upto), h.filter(c("season") <= upto))
    return sz, hz


def components(sz: pl.DataFrame, hz: pl.DataFrame, k: int) -> dict | None:
    """Variance components of code k on the rows it applies to (within position and season), and the rows."""
    pos = V.read_positions(sz, k)
    base = V.centred(sz.filter((c(f"a{k}") >= E.APPLIES_AT) & c("pos").is_in(pos)), f"z{k}").select("gsis_id", "season", "team", "pos", y=c(f"z{k}"))
    hh = V.centred(hz.join(base.select("gsis_id", "season"), on=["gsis_id", "season"]), f"z{k}", ("season", "pos", "half"))
    w = hh.pivot(on="half", index=["gsis_id", "season"], values=f"z{k}")
    if not {"0", "1"} <= set(w.columns):
        return None
    w = w.rename({"0": "yA", "1": "yB"}).drop_nulls()
    d = base.join(w, on=["gsis_id", "season"]).sort(["gsis_id", "season"])
    if d.height < 300 or d["gsis_id"].n_unique() < 100:
        return None
    pid, ts = d["gsis_id"].to_numpy(), (d["team"] + "_" + d["season"].cast(pl.Utf8)).to_numpy()
    sh = W.shares(pid, ts, d["y"].to_numpy(), d["yA"].to_numpy(), d["yB"].to_numpy())
    var = float(base["y"].var())
    p = float(np.clip(sh["player"], 0.05, 0.95))
    t = float(np.clip(sh["team"], 0.01, 0.5))
    e = max(1 - p - t, 0.1)
    return {"base": base, "var": var, "player": sh["player"], "team": sh["team"], "sig": (p * var, t * var, e * var)}


def parts_for(sz: pl.DataFrame, hz: pl.DataFrame, k: int) -> pl.DataFrame | None:
    comp = components(sz, hz, k)
    if comp is None:
        return None
    base = comp["base"].sort(["gsis_id", "season"])
    pid, ts = base["gsis_id"].to_numpy(), (base["team"] + "_" + base["season"].cast(pl.Utf8)).to_numpy()
    sp, st, se = comp["sig"]
    eb = W.eb_parts(pid, ts, base["y"].to_numpy(), sp, st, se)
    sd = np.sqrt(eb["player_sd"] ** 2)
    return base.select("gsis_id", "season").with_columns(pl.Series(f"p{k}", eb["player"]), pl.Series(f"p{k}_lo", eb["player"] - W.Z90 * sd),
                                                         pl.Series(f"p{k}_hi", eb["player"] + W.Z90 * sd), pl.Series(f"t{k}", eb["team"])).with_columns(
        pl.lit(comp["player"]).alias(f"_sp{k}"), pl.lit(comp["team"]).alias(f"_st{k}"))  # fmt: skip


def walk_space(rung_name: str, seed: int, s: pl.DataFrame, h: pl.DataFrame, first: E.Placed, ref_Z: np.ndarray, out: Report) -> dict[int, E.Placed]:
    """The space for each target season: the frozen 2016-2020 fit for 2016-2021, then a refit on the seasons before."""
    spaces = {S: first for S in range(2016, 2022)}
    for S in range(2022, 2025):
        sc, X, Ex = scaled(s, range(2016, S))
        spaces[S] = freeze_all(build_rung(rung_name, X, seed), sc, X, Ex, ref=first.rung.f(first.scale(V.rates_expo(s.filter(c("season").is_in(list(range(2016, S)))))[0])))
    return spaces


def whose_walk(spaces: dict[int, E.Placed], s: pl.DataFrame, h: pl.DataFrame, out: Report):
    """For each season S: place seasons through S in S's space; each code's parts (through S); return the
    history rows of S and the T4 movers' table."""
    hist, t4 = [], []
    for S in range(2016, 2025):
        pl_ = spaces[S]
        sz, hz = code_tables(pl_, s, h, S)
        row = sz.filter(c("season") == S).select("gsis_id", "season", "team", "pos", *[f"{x}{k}" for k in range(E.K) for x in "avz"])
        for k in range(E.K):
            pt = parts_for(sz, hz, k)
            if pt is None:
                row = row.with_columns(pl.lit(None, pl.Float64).alias(f"p{k}"), pl.lit(None, pl.Float64).alias(f"p{k}_lo"), pl.lit(None, pl.Float64).alias(f"p{k}_hi"), pl.lit(None, pl.Float64).alias(f"t{k}"))
                continue
            sp, st = pt[f"_sp{k}"][0], pt[f"_st{k}"][0]
            cur = pt.filter(c("season") == S).drop(f"_sp{k}", f"_st{k}")
            row = row.join(cur, on=["gsis_id", "season"], how="left")
            # T4: the part through the last season against the raw last-season code, for movers into season S
            if S >= 2021:
                # the part is refit on the seasons through S - 1 only (the target season's row is never read)
                pt_prev = parts_for(sz.filter(c("season") <= S - 1), hz.filter(c("season") <= S - 1), k)
                prev = pt_prev.filter(c("season") == S - 1).select("gsis_id", pk=c(f"p{k}")) if pt_prev is not None else pl.DataFrame({"gsis_id": [], "pk": []}, schema={"gsis_id": pl.Utf8, "pk": pl.Float64})
                base = V.centred(sz.filter((c(f"a{k}") >= E.APPLIES_AT) & c("pos").is_in(V.read_positions(sz, k))), f"z{k}").select("gsis_id", "season", "team", y=c(f"z{k}"))
                a, b = base.filter(c("season") == S - 1), base.filter(c("season") == S)
                m = a.join(b, on="gsis_id", suffix="_n").filter(c("team") != c("team_n")).join(prev, on="gsis_id")
                sd = float(base["y"].std())
                t4.append(m.select("gsis_id", season=pl.lit(S), code=pl.lit(k), raw=c("y") / sd, part=c("pk") / sd, y=c("y_n") / sd))
            if S == 2024:
                out(f"  code {k}: player share {sp and (sp)} team-season share {st}")  # replaced below
        hist.append(row.with_columns(version=pl.lit(max(S - 1, 2020) if S > 2020 else 2020).cast(pl.Int32), in_fit=pl.lit(S <= 2020)))
    return pl.concat(hist, how="diagonal_relaxed"), (pl.concat(t4) if t4 else pl.DataFrame())


def test_t4(t4: pl.DataFrame, out: Report) -> bool:
    e_raw, e_part = (t4["y"] - t4["raw"]) ** 2, (t4["y"] - t4["part"]) ** 2
    g = 1 - e_part.sum() / e_raw.sum()
    pid = t4["gsis_id"].to_numpy()
    u, inv = np.unique(pid, return_inverse=True)
    rng = np.random.default_rng(0)
    er, ep = e_raw.to_numpy(), e_part.to_numpy()
    bs = []
    for _ in range(500):
        w = np.bincount(rng.integers(0, len(u), len(u)), minlength=len(u))[inv]
        bs.append(1 - (w * ep).sum() / (w * er).sum())
    lo, hi = np.quantile(bs, [0.05, 0.95])
    ok = bool(lo > 0)
    out(f"\n== T4: the player's part against the raw last-season code, for movers' next-season code (centred in position, in sds; {t4.height} mover-code pairs, {t4['gsis_id'].n_unique()} movers): squared error {100 * g:+.1f}% lower (90% {100 * lo:+.1f} to {100 * hi:+.1f}) -> {'PASSES' if ok else 'FAILS'}")
    by = t4.group_by("code").agg(raw=((c("y") - c("raw")) ** 2).sum(), part=((c("y") - c("part")) ** 2).sum(), n=pl.len()).with_columns(gain=1 - c("part") / c("raw")).sort("code")
    out("  by code: " + ", ".join(f"c{r['code']} {100 * r['gain']:+.1f}% (n {r['n']})" for r in by.iter_rows(named=True)))
    out.metric("t4_gain", g)
    out.metric("t4_lo", lo)
    return ok


# ------------------------------------------------------------------ T5: the yardstick
def v1_prior() -> pl.DataFrame:
    p = get_config().zone("outputs") / "roles-archetypes" / V1_RUN / "history.parquet"
    h = pl.read_parquet(p).filter(c("side") == "offense")
    from pcf.experts.roles_archetypes import named as N

    tcols = [f"t{i}_{x}" for i, x in enumerate(N.TABLE["offense"])]
    h = h.sort("snaps", descending=True).unique(["gsis_id", "season"], keep="first", maintain_order=True)
    return h.select("gsis_id", *[c(x).fill_nan(None).alias(f"v1_{x}") for x in tcols], season=c("season") + 1)


def v2_prior(h2: pl.DataFrame) -> pl.DataFrame:
    cols = [f"{x}{k}" for k in range(E.K) for x in ("a", "v", "p") if f"{x}{k}" in h2.columns]
    return h2.select("gsis_id", *[c(x).fill_nan(None).fill_null(0.0).alias(f"v2_{x}") for x in cols], season=c("season") + 1, pos="pos")


def shuffled(prior: pl.DataFrame, cols: Sequence[str], seed: int) -> pl.DataFrame:
    rng = np.random.default_rng(seed)
    key = (prior["season"].cast(pl.Utf8) + prior["pos"]).to_numpy()
    order = np.arange(prior.height)
    for g in np.unique(key):
        idx = np.flatnonzero(key == g)
        order[idx] = idx[rng.permutation(len(idx))]
    return pl.concat([prior.select("gsis_id", "season"), prior.select(cols)[order]], how="horizontal")


def test_yardstick(p1: pl.DataFrame, p2: pl.DataFrame, out: Report) -> dict:
    from pcf.baselines.crude import yardstick as Y

    out("\n== T5: the yardstick (crude forecaster, rest-of-season boards, beside participation). v1's role table against v2's columns; v2 beats v1 only if its lower bound clears v1's point gain; otherwise a tie, and the tie goes to v1")
    c1 = [x for x in p1.columns if x.startswith("v1_")]
    c2 = [x for x in p2.columns if x.startswith("v2_")]
    res = {}
    for target in ("receiving", "rushing"):
        board = Y.load_board(target, "rest")
        rows = board.features.select(*board.keys, "season")
        sc = {}
        for name, prior, cols in (("v1 role table", p1, c1), ("v2 codes", p2, c2)):
            r = Y.score_input(board, rows.join(prior.select("gsis_id", "season", *cols), on=["gsis_id", "season"], how="left").drop("season"), name, beside=("participation",))
            sc[name] = r
            if name == "v2 codes":
                nulls = []
                for k in range(COPIES):
                    fr = rows.join(shuffled(prior, cols, get_config().seed + 5000 + k), on=["gsis_id", "season"], how="left").drop("season")
                    nulls.append(Y.score_input(board, fr, f"copy {k}", beside=("participation",))["alone"])
                r["copies"] = max(nulls)
            out(f"  {target:9} {name:14}: {100 * r['alone']:+.2f}% of the squared error (90% {100 * r['alone_lo']:+.2f} to {100 * r['alone_hi']:+.2f}); range score {100 * r['range_alone']:+.2f}%" + (f"; copies' best {100 * r['copies']:+.2f}%" if "copies" in r else "") + f"; {r['verdict']}")  # fmt: skip
        a, b = sc["v1 role table"], sc["v2 codes"]
        verdict = "v2 beats v1" if b["alone_lo"] > a["alone"] else ("v2 loses to v1" if b["alone_hi"] < a["alone"] else "tie (v1)")
        out(f"    -> {target}: {verdict} (v2 {100 * b['alone']:+.2f}% against v1 {100 * a['alone']:+.2f}%)")
        res[target] = (a, b, verdict)
        out.metric(f"t5_{target}_v1", a["alone"])
        out.metric(f"t5_{target}_v2", b["alone"])
    return res


# ------------------------------------------------------------------ main
def main(argv: Sequence[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-log", action="store_true", help="the report only: no MLflow run")
    ap.add_argument("--no-yardstick", action="store_true")
    ap.add_argument("--rung", choices=E.RUNGS, help="force a rung (a sensitivity run); the default follows the pre-registered rule")
    args = ap.parse_args(argv)
    out = Report()
    s, h = D.frames()
    out(f"roles-archetypes-v2 build: {s.height:,} player-seasons with {D.MIN_SNAPS}+ snaps, 2016-2024 (the 2025 vault untouched); {len(D.RN)} position-less rates; "
        f"chance of a pass refit on the three seasons before: mean {D.chance_mean_check():.3f}")  # fmt: skip
    out("  " + ", ".join(f"{p} {n}" for p, n in s.group_by("pos").len().sort("pos").iter_rows()))
    out("\n== The ladder, frozen on 2016-2020, scored on 2021-2024")
    placed, sc = fit_rungs(s, h, out)
    tab, scores = {}, {}
    for name, pl_ in placed.items():
        R, sz, hz = V.code_checks(pl_, s, h)
        tab[name], scores[name] = R, V.rung_scores(R)
        out(f"\n### {name} (keeps {pl_.rung.kept:.2f} of the fit's variance)")
        for r in R.iter_rows(named=True):
            k = r["code"]
            out(f"  code {k}: applies to {r['applies']:.0%}; reads {describe(pl_, k)}; halves r {r['halves_r']:.2f}; season to season r {r['persist']:.2f}; stayers {r['stayers']:.2f}, movers {r['movers_r']:.2f} (n {r['movers']}), kept {r['kept']:.2f}, lower {r['mv_lo']:.2f} -> {'follows' if r['follows'] else 'does not follow'}")  # fmt: skip
        sc_ = scores[name]
        rec = V.position_recovery(pl_, s, sz)
        out(f"  => {sc_['active']} active codes: {sc_['repeat']} repeat (halves r >= 0.5), {sc_['follow']} follow movers; median halves r {sc_['H']:.3f}; position recovered {rec:.0%} (reported)")
        for k_, v_ in (("active", sc_["active"]), ("repeat", sc_["repeat"]), ("follow", sc_["follow"]), ("H", sc_["H"]), ("pos_recovery", rec)):
            out.metric(f"{name}_{k_}", v_)
    # the rule: a rung beats the one below only by the pre-registered margin; a tie goes to the simpler
    chosen = "NMF" if V.beats(scores["NMF"], scores["PCA"]) else "PCA"
    if V.beats(scores["autoencoder"], scores["PCA"]) and V.beats(scores["autoencoder"], scores["NMF"]):
        chosen = "autoencoder"  # the autoencoder ships only if it beats both (the brief)
    if args.rung:
        out(f"\n(sensitivity run: the rung is forced to {args.rung}; the rule's choice was {chosen})")
        chosen = args.rung
    out(f"\n== Rung chosen: {chosen} (rule: higher by 0.03 on halves repeat and no worse on movers, else the simpler; PCA {scores['PCA']['H']:.3f}/{scores['PCA']['F']:.2f}, NMF {scores['NMF']['H']:.3f}/{scores['NMF']['F']:.2f}, autoencoder {scores['autoencoder']['H']:.3f}/{scores['autoencoder']['F']:.2f}; H/F)")
    t1 = scores[chosen]["repeat"] >= 2 / 3 * scores[chosen]["active"]
    t2 = scores[chosen]["follow"] >= scores[chosen]["active"] / 2
    out(f"== T1: {scores[chosen]['repeat']} of {scores[chosen]['active']} active codes repeat -> {'PASSES' if t1 else 'FAILS'}")
    out(f"== T2: {scores[chosen]['follow']} of {scores[chosen]['active']} follow movers -> {'PASSES' if t2 else 'FAILS'}")
    t3 = test_copies(chosen, 0 if chosen != "autoencoder" else placed[chosen].rung.seed, s, scores[chosen]["persist"], out)
    seed = placed[chosen].rung.seed or 0
    first = placed[chosen]
    ref = first.rung.f(first.scale(V.rates_expo(s)[0]))
    spaces = walk_space(chosen, seed, s, h, first, ref, out)
    hist, t4tab = whose_walk(spaces, s, h, out)
    t4 = test_t4(t4tab, out)
    # whose-is-it shares on the 2024 space (all seasons through 2024)
    sz, hz = code_tables(spaces[2024], s, h, 2024)
    out("\n== Whose is it (code = player + team-season + match), through 2024, within position")
    out("| code | reads | player share | team-season share | stayers' repeat | movers' repeat | match share |")
    out("|---|---|---|---|---|---|---|")
    ms = []
    for k in E.active_codes(sz.select([f"a{k}" for k in range(E.K)]).to_numpy()):
        comp = components(sz, hz, k)
        if comp is None:
            continue
        mm = W.match_share(V.season_pairs(sz, k, 2016).select("rate", "rate_n", "moved").rename({"rate": "x", "rate_n": "x_next"}))
        ms.append((comp["player"], comp["team"], mm["match"]))
        out(f"| {k} | {describe(spaces[2024], k)} | {comp['player']:.2f} | {comp['team']:.2f} | {mm['stayers']:.2f} | {mm['movers']:.2f} | {mm['match']:+.2f} |")
    if ms:
        out(f"  medians: player {np.median([m[0] for m in ms]):.2f}, team-season {np.median([m[1] for m in ms]):.2f}, match {np.median([m[2] for m in ms]):+.2f}")
        out.metric("share_player", float(np.median([m[0] for m in ms])))
        out.metric("share_team", float(np.median([m[1] for m in ms])))
        out.metric("share_match", float(np.median([m[2] for m in ms])))
    # the history
    known = pl.read_parquet(get_config().zone("outputs") / "roles-archetypes" / V1_RUN / "history.parquet").group_by("season").agg(as_of=c("as_of").max())
    snaps = s.select("gsis_id", "season", "snaps", *D.RN)
    hist = hist.join(snaps, on=["gsis_id", "season"]).join(known, on="season", how="left").with_columns(
        train_end=c("as_of"), cadence=pl.lit("retrospective"), season=c("season").cast(pl.Int32)).drop([f"z{k}" for k in range(E.K)]).sort("season", "team", "gsis_id")  # fmt: skip
    out(f"\nhistory: {hist.height:,} rows")
    verdicts = {"T1": t1, "T2": t2, "T3": t3, "T4": t4}
    if not args.no_yardstick:
        r = test_yardstick(v1_prior(), v2_prior(hist), out)
        verdicts["T5"] = ", ".join(f"{t}: {v[2]}" for t, v in r.items())
    out("\n== Verdicts: " + "; ".join(f"{k} {'PASS' if v is True else ('FAIL' if v is False else v)}" for k, v in verdicts.items()))
    out("\n== Sanity: each active code's top and bottom 8 in 2024 (names)")
    sanity(hist, spaces[2024], out)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / (f"report_{args.rung}.txt" if args.rung else "report.txt")).write_text("\n".join(out.lines) + "\n", encoding="utf-8")
    if args.no_log:
        return
    from pcf.core import tracking

    with tracking.attempt(PROJECT, train_end=hist["train_end"].max(), name="roles-v2 build",
                          params={"k": E.K, "rung": chosen, "min_snaps": D.MIN_SNAPS, "fit": "2016-2020 frozen; walk 2016-2024"}) as run:  # fmt: skip
        folder = get_config().zone("outputs") / PROJECT / run.info.run_id
        folder.mkdir(parents=True, exist_ok=True)
        hist.write_parquet(folder / "history.parquet")
        tracking.log_metrics(out.metrics)
        tracking.log_text("\n".join(out.lines), "report.txt")
        print(f"\nhistory: {folder / 'history.parquet'} ({hist.height:,} rows); run {run.info.run_id}")


def sanity(hist: pl.DataFrame, placed: E.Placed, out: Report, season: int = 2024) -> None:
    from pcf.experts.roles_archetypes.run import player_names

    names = player_names()
    h = hist.filter(c("season") == season).join(names, on="gsis_id", how="left")
    for k in range(E.K):
        if f"a{k}" not in h.columns:
            continue
        d = h.filter(c(f"a{k}") >= E.APPLIES_AT)
        if d.height < 30:
            continue
        top, bot = d.sort(f"v{k}", descending=True).head(8), d.sort(f"v{k}").head(8)
        f = lambda x: ", ".join(f"{n} ({p} {t})" for n, p, t in zip(x["name"], x["pos"], x["team"], strict=True))  # noqa: E731
        out(f"  code {k} ({describe(placed, k)}) top: {f(top)}")
        out(f"  code {k} bottom: {f(bot)}")


if __name__ == "__main__":
    main()
