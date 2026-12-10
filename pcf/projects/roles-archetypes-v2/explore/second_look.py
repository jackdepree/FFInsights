"""roles-archetypes-v2's second look (2026-12-10): the CEO's H210 (offense x defense role interactions),
H211 (interactions within a unit), H212 (the chance of a pass makes roles clearer), and the plain
twins I714, I715. Pass rules and odds: BRIEF.md "Second round of hunches" and HUNCHES.md (3d79904),
written before this ran. The CEO, 2026-12-10: "please use all three methods to test the next hunches".

- The chance of a pass is refit each season on the three seasons before it (W27), not nflverse's.
- Player labels are the first look's held types, frozen on the early seasons, read from the
  player's **previous** season so no label carries the play's own season.
- Each test: stage 1 (situation, chance of a pass, team and player priors, position counts, and the
  types on the field as main effects), stage 2 (the interaction block, on stage 1's residuals), three
  ways: (1) the named pairs, (2) every pair shrunk (ridge), (3) a rank-2 matchup matrix from (2).
  Walk-forward by season; 90% intervals resample games; 19 copies shuffle labels within season and group.

Run from pcf/:  python projects/roles-archetypes-v2/explore/second_look.py
"""

# ruff: noqa: E501, I001, E731

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import first_look as FL  # noqa: E402
import frames as F  # noqa: E402
from pcf.config import get_config  # noqa: E402
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
HERE = Path(__file__).parent
LOG = []
COPIES, DRAWS = 19, 300
ROLES_RUN = "696a3f0b827f48549dfc9e3393655df1"


def out(s=""):
    print(s, flush=True)
    LOG.append(str(s))


# ---------- plays and the chance of a pass
COLS = ["game_id", "play_id", "season", "week", "posteam", "defteam", "play_type", "qb_dropback", "qb_scramble", "epa",
        "pass_attempt", "sack", "receiver_player_id", "down", "ydstogo", "yardline_100", "score_differential",
        "game_seconds_remaining", "half_seconds_remaining", "wp", "offense_players", "defense_players", "defense_personnel",
        "was_pressure", "two_point_attempt", "season_type"]
XP = ["d1", "d2", "d3", "d4", "ytg", "yl", "sd", "gsr", "hsr", "wp"]


def raw_plays(season):
    f = F.cache_dir() / f"plays_{season}.parquet"
    if f.exists():
        return pl.read_parquet(f)
    v = Gateway(TableSource(seasons=[season])).view(END_OF_TIME, "retrospective", {"play": ("pbp", "participation")})
    p = v.table("play", seasons=[season])
    for col in COLS:
        if col not in p.columns:
            p = p.with_columns(pl.lit(None, pl.Utf8).alias(col))
    p = p.select(COLS).filter((c("season_type") == "REG") & c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0) & c("down").is_not_null())
    p = p.with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32), db=(c("qb_dropback") == 1).fill_null(False),
                       press=pl.when(c("was_pressure").is_null()).then(None).otherwise(c("was_pressure").cast(pl.Utf8).str.to_lowercase().is_in(["true", "1"]).cast(pl.Float64)),
                       d1=(c("down") == 1).cast(pl.Float64), d2=(c("down") == 2).cast(pl.Float64), d3=(c("down") == 3).cast(pl.Float64), d4=(c("down") == 4).cast(pl.Float64),
                       ytg=c("ydstogo").cast(pl.Float64).clip(1, 30), yl=c("yardline_100").cast(pl.Float64), sd=c("score_differential").cast(pl.Float64).clip(-28, 28).fill_null(0),
                       gsr=c("game_seconds_remaining").cast(pl.Float64).fill_null(1800), hsr=c("half_seconds_remaining").cast(pl.Float64).fill_null(900), wp=c("wp").cast(pl.Float64).fill_null(0.5))
    p = p.drop("was_pressure", "two_point_attempt", "season_type", "qb_dropback")
    p.write_parquet(f)
    return p


def plays_with_xpass():
    f = F.cache_dir() / "plays_xpass.parquet"
    if f.exists():
        return pl.read_parquet(f)
    allp = {s: raw_plays(s) for s in range(2013, 2025)}
    parts = []
    for S in range(2016, 2025):
        tr = pl.concat([allp[s] for s in (S - 3, S - 2, S - 1)], how="diagonal_relaxed")
        m = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.08, random_state=0).fit(tr.select(XP).to_numpy(), tr["db"].to_numpy())
        p = allp[S]
        parts.append(p.with_columns(xpass=pl.Series(m.predict_proba(p.select(XP).to_numpy())[:, 1])))
    x = pl.concat(parts, how="diagonal_relaxed")
    # the expected sub-package rate at each chance of a pass, from the early seasons (2016-2020)
    dp = x.get_column("defense_personnel").fill_null("")
    x = x.with_columns(sub=((dp != "") & (FL_n(r"\d+ (?:DB|CB|FS|SS|S)\b", c("defense_personnel").fill_null("")) >= 5)).cast(pl.Float64),
                       xbin=(c("xpass") * 20).floor().clip(0, 19).cast(pl.Int32))
    tab = x.filter(c("season") <= 2020).group_by("xbin").agg(esub=c("sub").mean())
    x = x.join(tab, on="xbin", how="left")
    x.write_parquet(f)
    return x


def FL_n(pattern, col):
    return col.str.extract_all(pattern).list.eval(pl.element().str.extract(r"(\d+)").cast(pl.Int32)).list.sum().fill_null(0)


def onfield(x):
    o = x.select("game_id", "play_id", "season", "week", "xpass", "esub", team="posteam", gsis_id=c("offense_players").str.split(";"), side=pl.lit("off"))
    d = x.select("game_id", "play_id", "season", "week", "xpass", "esub", team="defteam", gsis_id=c("defense_players").str.split(";"), side=pl.lit("def"))
    return pl.concat([o, d]).explode("gsis_id").filter(c("gsis_id").is_not_null() & (c("gsis_id") != ""))


# ---------- labels from the first look's held types
PICK = {"TE": ("rules", {"H206 run blocker": "TE_block", "H206 pass catcher": "TE_catch"}, "TE_mid"),
        "IDL": ("mixture", {"H207 run stopper": "IDL_run"}, "IDL_knife"),
        "CB": ("mixture", {"H208 boom-or-bust": "CB_boom", "H208 safe": "CB_safe"}, "CB_mid"),
        "S": ("mixture", {"H205 box stopper": "S_box"}, "S_deep"),
        "RB": ("archetypes", {"H204 catching": "RB_catch"}, "RB_other")}
DEF_T = ["IDL_run", "IDL_knife", "CB_boom", "CB_safe", "S_box", "S_deep"]
OFF_T = ["TE_block", "TE_catch", "RB_catch", "RB_other"]


def labels(s, h):
    staff = FL.staff_table()
    rows = []
    save = FL.LOG[:]
    for grp, (m, mp, other) in PICK.items():
        _, P, meth, Z = FL.run_group(grp, s, h, staff)
        mem = meth[m][0](Z(P), P.select(list(FL.G[grp][5])).to_numpy())
        lab = np.array([other] * P.height, dtype=object)
        for t, name in mp.items():
            lab[mem[t]] = name
        rows.append(P.select("gsis_id", "season").with_columns(group=pl.lit(grp), label=pl.Series(lab.tolist())))
    FL.LOG[:] = save
    return pl.concat(rows)


def comp(on, lab, kinds, side):
    """Per play: counts of each label on the field (the player's previous-season label)."""
    prev = lab.select("gsis_id", season=c("season") + 1, label="label")
    j = on.filter(c("side") == side).join(prev, on=["gsis_id", "season"], how="inner").filter(c("label").is_in(kinds))
    return j.group_by("game_id", "play_id").agg(*[(c("label") == k).sum().cast(pl.Float64).alias(k) for k in kinds])


def shuffled(lab, seed):
    rng = np.random.default_rng(seed)
    parts = []
    for (_, _), g in lab.sort(["season", "group", "gsis_id"]).group_by(["season", "group"], maintain_order=True):
        parts.append(g.with_columns(label=pl.Series(g["label"].to_numpy()[rng.permutation(g.height)].tolist())))
    return pl.concat(parts)


# ---------- the models
def ridge(A, y, lam):
    mu, sd = A.mean(0), A.std(0)
    sd[sd == 0] = 1
    Az = (A - mu) / sd
    L = lam * np.eye(A.shape[1])
    b = np.linalg.solve(Az.T @ Az + L, Az.T @ (y - y.mean()))
    return lambda B: (B - mu) / sd @ b + y.mean(), b, mu, sd


def stage(df, ycol, base, mains, inter_fn, test_seasons, lam_grid=(1, 10, 100, 1000, 10000, 100000)):
    """Returns per test row: e1 (stage 1 errors), and {method: e2 errors}, game ids."""
    y = df[ycol].to_numpy().astype(float)
    B = df.select(base + mains).to_numpy().astype(float)
    seas, gid = df["season"].to_numpy(), df["game_id"].to_numpy()
    I = inter_fn(df)  # {method: (matrix, low_rank_fn or None)}
    e1, e2, g = [], {k: [] for k in I}, []
    for S in test_seasons:
        tr, te = seas < S, seas == S
        if tr.sum() < 1000 or te.sum() < 100:
            continue
        f1, *_ = ridge(B[tr], y[tr], 1.0)
        r_tr, r_te = y[tr] - f1(B[tr]), y[te] - f1(B[te])
        e1.append(r_te ** 2)
        g.append(gid[te])
        last = seas[tr].max()
        for k, (M, lowrank) in I.items():
            fit_in, val = tr & (seas < last), tr & (seas == last)
            best = None
            if M.shape[1] > 4:  # pick the shrinkage on the last training season
                for lam in lam_grid:
                    fi, *_ = ridge(M[fit_in], (y - f1(B))[fit_in], lam)
                    sse = np.sum(((y - f1(B))[val] - fi(M[val])) ** 2)
                    best = (sse, lam) if best is None or sse < best[0] else best
                lam = best[1]
            else:
                lam = 1.0
            fi, b, mu, sd = ridge(M[tr], r_tr, lam)
            if lowrank is not None:
                b = lowrank(b)
                fi = lambda X, b=b, mu=mu, sd=sd, m=r_tr.mean(): (X - mu) / sd @ b + m
            e2[k].append((r_te - fi(M[te])) ** 2)
    return np.concatenate(e1), {k: np.concatenate(v) for k, v in e2.items()}, np.concatenate(g)


def gain_ci(e1, e2, g, seed=0):
    gain = 1 - e2.sum() / e1.sum()
    rng = np.random.default_rng(seed)
    u, inv = np.unique(g, return_inverse=True)
    bs = []
    for _ in range(DRAWS):
        w = np.bincount(rng.integers(0, len(u), len(u)), minlength=len(u))[inv]
        bs.append(1 - (w * e2).sum() / (w * e1).sum())
    lo, hi = np.quantile(bs, [0.05, 0.95])
    return gain, lo, hi


def rank2_rect(r, d):
    def f(b):
        W = b.reshape(r, d)
        U, S_, Vt = np.linalg.svd(W, full_matrices=False)
        S_[2:] = 0
        return (U * S_) @ Vt.reshape(-1) if False else ((U * S_) @ Vt).reshape(-1)
    return f


def rank2_sym(kinds, pairs):
    """b over (i<=j) pair products -> symmetric matrix -> top-2 eigen -> back."""
    d = len(kinds)

    def f(b):
        Bm = np.zeros((d, d))
        for v, (i, j) in zip(b, pairs, strict=True):
            Bm[i, j] = Bm[j, i] = v
        w, V = np.linalg.eigh(Bm)
        keep = np.argsort(-np.abs(w))[:2]
        R = (V[:, keep] * w[keep]) @ V[:, keep].T
        return np.array([R[i, j] for i, j in pairs])
    return f


def report(name, e1, e2, g, nulls):
    for k in e2:
        gn, lo, hi = gain_ci(e1, e2[k], g)
        cop = [n[k] for n in nulls] if nulls else []
        beats = bool(cop) and gn > max(cop)
        ok = lo > 0 and beats
        out(f"  {name} · {k}: {100 * gn:+.3f}% of squared error (90% {100 * lo:+.3f} to {100 * hi:+.3f}); copies' best {100 * max(cop):+.3f}% -> {'PASSES' if ok else 'fails'} (n {len(e1)})" if cop else
            f"  {name} · {k}: {100 * gn:+.3f}% (90% {100 * lo:+.3f} to {100 * hi:+.3f}) (n {len(e1)})")


def null_gains(build, ycol, base, mains, inter_fn, test, lab):
    res = []
    for sd in range(COPIES):
        df = build(shuffled(lab, sd + 1))
        e1, e2, _ = stage(df, ycol, base, mains, inter_fn, test)
        res.append({k: 1 - v.sum() / e1.sum() for k, v in e2.items()})
    return res


# ---------- priors
def priors(x):
    t = x.with_columns(run=~c("db"))
    off = t.group_by("posteam", "season").agg(o_pass=c("epa").filter(c("db")).mean(), o_run=c("epa").filter(c("run")).mean())
    dfn = t.group_by("defteam", "season").agg(d_pass=c("epa").filter(c("db")).mean(), d_run=c("epa").filter(c("run")).mean())
    rec = (x.filter((c("pass_attempt") == 1) & (c("sack") == 0) & c("receiver_player_id").is_not_null())
           .group_by("receiver_player_id", "season").agg(n=pl.len(), e=c("epa").sum()))
    m = rec["e"].sum() / rec["n"].sum()
    rec = rec.with_columns(r_epa=(c("e") + 30 * m) / (c("n") + 30))
    nx = lambda df, k: df.with_columns(season=c("season") + 1).rename({k: k})
    return nx(off, "posteam"), nx(dfn, "defteam"), nx(rec.select("receiver_player_id", "season", "r_epa"), "receiver_player_id"), m


def main():
    s, h = F.season_frames()
    s, h = FL.derive(s), FL.derive(h)
    x = plays_with_xpass().filter(c("season") >= 2016)
    on = onfield(x)
    pos = s.select("gsis_id", "season", "group")
    out("# roles-archetypes-v2 second look")
    # sanity of the refit chance of a pass
    xx = x.filter(c("season") >= 2016)
    out(f"refit chance of a pass: mean {xx['xpass'].mean():.3f} against actual {xx['db'].cast(pl.Float64).mean():.3f}; Brier {np.mean((xx['xpass'].to_numpy() - xx['db'].cast(pl.Float64).to_numpy()) ** 2):.4f}")
    lab = labels(s, h)
    out("labels (player-seasons): " + ", ".join(f"{k} {v}" for k, v in lab.group_by("label").len().sort("label").iter_rows()))
    offp, defp, recp, rec_m = priors(x)
    poscount = on.join(pos, on=["gsis_id", "season"], how="left").group_by("game_id", "play_id").agg(
        *[((c("group") == g) & (c("side") == sd)).sum().cast(pl.Float64).alias(f"n_{g}") for g, sd in (("CB", "def"), ("S", "def"), ("IDL", "def"), ("TE", "off"), ("RB", "off"))])
    base0 = ["d1", "d2", "d3", "ytg", "yl", "sd", "wp", "gsr", "xpass", "n_CB", "n_S", "n_IDL", "n_TE", "n_RB"]
    xb = (x.join(poscount, on=["game_id", "play_id"], how="left").join(offp, on=["posteam", "season"], how="left")
          .join(defp, on=["defteam", "season"], how="left"))
    xb = xb.with_columns(*[c(k).fill_null(0.0) for k in ("n_CB", "n_S", "n_IDL", "n_TE", "n_RB")],
                         *[c(k).fill_null(c(k).mean()) for k in ("o_pass", "o_run", "d_pass", "d_run")])

    # ================= H210 and I715: targeted plays, receiver role x corner types
    out("\n## H210 (offense x defense) and I715 (the corner mix on its own): EPA a target, 2019-2024, test 2021-2024")
    rh = pl.read_parquet(get_config().zone("outputs") / "roles-archetypes" / ROLES_RUN / "history.parquet").filter(c("side") == "offense")
    rr = (rh.sort(["gsis_id", "season", "snaps"], descending=[False, False, True]).unique(["gsis_id", "season"], keep="first", maintain_order=True)
          .select(receiver_player_id="gsis_id", season=c("season").cast(pl.Int32) + 1, rrole="role"))
    ROLES = sorted(rr["rrole"].unique().to_list())
    tg = (xb.filter((c("pass_attempt") == 1) & (c("sack") == 0) & c("receiver_player_id").is_not_null() & (c("season") >= 2019) & c("epa").is_not_null())
          .join(rr, on=["receiver_player_id", "season"], how="inner").join(recp, on=["receiver_player_id", "season"], how="left")
          .with_columns(c("r_epa").fill_null(rec_m), *[(c("rrole") == r).cast(pl.Float64).alias(f"R_{r}") for r in ROLES]))
    RC = [f"R_{r}" for r in ROLES]
    base210 = base0 + ["o_pass", "d_pass", "r_epa"] + RC[1:]
    DEFK = ["CB_boom", "CB_safe", "S_box", "S_deep", "IDL_run", "IDL_knife"]

    def build210(L):
        cp = comp(on, L, DEFK, "def")
        return tg.join(cp, on=["game_id", "play_id"], how="left").with_columns(*[c(k).fill_null(0.0) for k in DEFK])

    def inter210(df):
        R = df.select(RC).to_numpy()
        D = df.select(DEFK).to_numpy()
        slot = df["R_slot receiver"].to_numpy()
        named = np.column_stack([slot * df["CB_safe"].to_numpy(), slot * df["CB_boom"].to_numpy()])
        allp = np.einsum("ni,nj->nij", R, D).reshape(len(df), -1)
        return {"1 named pairs (slot x safe, slot x boom)": (named, None), "2 every pair, shrunk": (allp, None),
                "3 matchup matrix (rank 2)": (allp, rank2_rect(len(RC), len(DEFK)))}

    d210 = build210(lab)
    out(f"targeted plays with a prior-season receiver role: {d210.height}; roles: {', '.join(ROLES)}")
    T210 = range(2021, 2025)
    # I715: the corner mix as main effects, beside base
    e1, e2, g = stage(d210, "epa", base210, [], lambda df: {"corner mix (I715)": (df.select(DEFK).to_numpy(), None)}, T210)
    nl = null_gains(build210, "epa", base210, [], lambda df: {"corner mix (I715)": (df.select(DEFK).to_numpy(), None)}, T210, lab)
    report("I715", e1, e2, g, nl)
    e1, e2, g = stage(d210, "epa", base210, DEFK, inter210, T210)
    nl = null_gains(build210, "epa", base210, DEFK, inter210, T210, lab)
    report("H210", e1, e2, g, nl)
    # the named pair's sign, for reading
    sl = d210.filter(c("R_slot receiver") == 1)
    out("  read: slot receivers' EPA a target by safe corners on the field: " + "; ".join(
        f"{int(k)} safe: {v:+.3f} (n {n})" for k, v, n in sl.group_by("CB_safe").agg(c("epa").mean(), pl.len()).sort("CB_safe").iter_rows() if n >= 200))

    # ================= H211 and I714: within a unit, run and pass splits
    out("\n## H211 (within a unit) and I714 (run stoppers counted): 2017-2024, test 2020-2024")
    OFFK = OFF_T

    def build211(L):
        cd = comp(on, L, DEFK, "def")
        co = comp(on, L, OFFK, "off")
        df = xb.filter(c("season") >= 2017).join(cd, on=["game_id", "play_id"], how="left").join(co, on=["game_id", "play_id"], how="left")
        return df.with_columns(*[c(k).fill_null(0.0) for k in DEFK + OFFK])

    pairs_d = [(i, j) for i in range(len(DEFK)) for j in range(i, len(DEFK))]
    pairs_o = [(i, j) for i in range(len(OFFK)) for j in range(i, len(OFFK))]

    def inter211(df):
        D, O = df.select(DEFK).to_numpy(), df.select(OFFK).to_numpy()
        PD = np.column_stack([D[:, i] * D[:, j] for i, j in pairs_d])
        PO = np.column_stack([O[:, i] * O[:, j] for i, j in pairs_o])
        two_run = (df["IDL_run"].to_numpy() >= 2).astype(float)[:, None]
        two_te = (df["TE_block"].to_numpy() >= 2).astype(float)[:, None]
        lr_d, lr_o = rank2_sym(DEFK, pairs_d), rank2_sym(OFFK, pairs_o)
        nd = len(pairs_d)
        both = lambda b: np.concatenate([lr_d(b[:nd]), lr_o(b[nd:])])
        return {"1 named pair: two+ run stoppers": (two_run, None), "1b offense twin: two+ blocking TEs": (two_te, None),
                "2 every pair within a unit, shrunk": (np.hstack([PD, PO]), None),
                "3 matchup matrix within a unit (rank 2)": (np.hstack([PD, PO]), both)}

    d211 = build211(lab)
    base211 = base0 + ["o_pass", "o_run", "d_pass", "d_run"]
    T211 = range(2020, 2025)
    splits = {"run EPA": (lambda d: d.filter(~c("db") & c("epa").is_not_null()), "epa"),
              "pressure": (lambda d: d.filter(c("db") & c("press").is_not_null()), "press"),
              "dropback EPA": (lambda d: d.filter(c("db") & c("epa").is_not_null()), "epa")}
    for sname, (flt, ycol) in splits.items():
        dd = flt(d211)
        out(f"\n### {sname} (n {dd.height})")
        e1, e2, g = stage(dd, ycol, base211, [], lambda df: {"run stoppers counted (I714)": (df.select(["IDL_run"]).to_numpy(), None)}, T211)
        nl = null_gains(lambda L, flt=flt: flt(build211(L)), ycol, base211, [], lambda df: {"run stoppers counted (I714)": (df.select(["IDL_run"]).to_numpy(), None)}, T211, lab)
        report("I714", e1, e2, g, nl)
        # the count's coefficient, all seasons, for reading the sign
        f1, b, mu, sd_ = ridge(dd.select(base211 + ["IDL_run"]).to_numpy().astype(float), dd[ycol].to_numpy().astype(float), 1.0)
        out(f"  read: one more run stopper on the field (all seasons, with the base held fixed): {b[-1] / sd_[-1]:+.4f} {ycol}")
        e1, e2, g = stage(dd, ycol, base211, DEFK + OFFK, inter211, T211)
        nl = null_gains(lambda L, flt=flt: flt(build211(L)), ycol, base211, DEFK + OFFK, inter211, T211, lab)
        report("H211", e1, e2, g, nl)
    (HERE / "second_look.txt").write_text("\n".join(LOG), encoding="utf-8")


if __name__ == "__main__":
    main()
