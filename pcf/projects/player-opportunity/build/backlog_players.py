# ruff: noqa: E501
"""player-opportunity's build: the backlog on the player rows (odds in build/ODDS.md, written first).

- I5: rookies' miss after their 8th game this season under the shipped rung, and a rookie term as the fix.
- I138: the chance of a snap recalibrated on listed rows (Questionable, Doubtful, Out), N1's walk-forward
  logistic by status, in the unconditional forecast.
- I220 and H135: off a bye (N1's flag), a walk-forward correction of participation's snap share by
  starter (depth 1) and backup; H135: the starters' off-bye miss by how heavily they were used before.
- I257: plain shrinkage of a recency-weighted share toward the position mean against the local-level
  smoother's level (the exploration's settings), next game's targets and carries.
- I189: rung 1's pull with a k per coarse role (roles-archetypes' group, last season) against per position.

Scored on games he played (given he plays) unless named, 2019-2024, team-seasons resampled, gains per
season (W13) to backlog_players_seasons.csv.

Run from pcf/:  python projects/player-opportunity/build/backlog_players.py > projects/player-opportunity/build/backlog_players.txt
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression

from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import frame as F
from pcf.composites.player_opportunity import model as M
from pcf.config import get_config
from pcf.validation import stabilize as S

c = pl.col
HERE = Path(__file__).parent
SEED = get_config().seed
ROWS: list[dict] = []
T3 = ("targets", "carries", "opps")


def pct(x):
    return f"{100 * x:+.2f}%"


def report(label, a, b, y, rows, targets=T3, uncond=False, p_a="p_a", p_b="p_b"):
    j = a.join(b.select(*B.KEYS, *[c(f"{t}_pred").alias(f"{t}_b") for t in targets]), on=B.KEYS).join(y, on=B.KEYS).filter(rows)
    out = {}
    for t in targets:
        pa, pb = j[f"{t}_pred"].to_numpy(), j[f"{t}_b"].to_numpy()
        if uncond:
            pa, pb = pa * j[p_a].to_numpy(), pb * j[p_b].to_numpy()
        yy = j[t].to_numpy().astype(float)
        ea, eb = (pa - yy) ** 2, (pb - yy) ** 2
        g = M.gain(ea, eb, j["team_season"].to_numpy(), SEED)
        per = M.by_season(ea, eb, j["season"].to_numpy())
        out[t] = g
        v = "counts" if g[1] > 0 else ("worse" if g[2] < 0 else "tie")
        print(f"  {label:60s} {t:8s}: {pct(g[0])} (90% {pct(g[1])} to {pct(g[2])}) {v:6s} [{' '.join(f'{s % 100:02d}:{100 * x:+.1f}' for s, x in per.items())}] n={j.height:,}", flush=True)
        for s, x in per.items():
            ROWS.append({"idea": label, "target": t, "season": s, "gain_pct": 100 * x, "pooled_pct": 100 * g[0], "lo_pct": 100 * g[1], "hi_pct": 100 * g[2]})
    return out


def shipped(d, picks, extra=()):
    """The shipped rung (rung 2's Saturday form) with each test season's recency weights, plus extra inputs."""
    out = []
    for s in B.TEST:
        pk = picks["rung1"][str(s)]
        parts = []
        for tgt in ("targets", "carries"):
            p = B.rung_preds(d, 1, pk[tgt], [s], 2016, team="_sat", extra=extra)
            parts.append(p.select(*B.KEYS, f"{tgt}_pred"))
        out.append(parts[0].join(parts[1], on=B.KEYS))
    return pl.concat(out).with_columns(opps_pred=c("targets_pred") + c("carries_pred"))


def main() -> None:
    import sys

    d = pl.read_parquet(F.cache_dir() / "rows_hat.parquet")
    picks = json.loads((F.cache_dir() / "picks.json").read_text(encoding="utf-8"))
    base = pl.read_parquet(F.cache_dir() / "pred_r2_saturday.parquet")
    y = d.select(*B.KEYS, "season", "pos", "played", "targets", "carries", "opps", "team_season", "report_status")
    played = c("played") & c("season").is_in(B.TEST)
    if "--only189" in sys.argv:  # a rerun of I189 alone (its first run read the position group, not the role)
        return i189(d, picks, y, played)

    # ---------------------------------------------------------------- I5
    print("== I5: rookies (years_exp 0) under the shipped rung, given he plays")
    d = d.sort("gsis_id", "gw").with_columns(
        g_season=c("played").cast(pl.Int32).shift(1).cum_sum().over("gsis_id", "season").fill_null(0),
        rookie=(c("years_exp").fill_null(1) == 0).cast(pl.Float64),
    ).with_columns(rookie_late=c("rookie") * (c("g_season") >= 8).cast(pl.Float64))
    j = base.join(y, on=B.KEYS).join(d.select(*B.KEYS, "rookie", "g_season"), on=B.KEYS).filter(played)
    for lab, m in (("rookies, games 1-8 of the season", (c("rookie") == 1) & (c("g_season") < 8)), ("rookies, after their 8th game", (c("rookie") == 1) & (c("g_season") >= 8)), ("veterans, after their 8th game", (c("rookie") == 0) & (c("g_season") >= 8))):
        x = j.filter(m)
        for t in ("targets", "carries", "opps"):
            r = (x[t] - x[f"{t}_pred"]).to_numpy()
            u, inv = np.unique(x["team_season"].to_numpy(), return_inverse=True)
            rng = np.random.default_rng(SEED)
            sums, cnt = np.bincount(inv, r), np.bincount(inv)
            boot = [sums[p].sum() / cnt[p].sum() for p in (rng.integers(0, len(u), len(u)) for _ in range(1000))]
            lo, hi = np.quantile(boot, [0.05, 0.95])
            print(f"  {lab:34s} {t:8s}: mean miss (actual - forecast) {r.mean():+.3f} (90% {lo:+.3f} to {hi:+.3f}), {x.height:,} games")
    fix = shipped(d, picks, extra=["rookie", "rookie_late"])
    report("I5: the rookie terms (rookie, rookie after game 8), rookies' rows", fix, base, y.join(d.select(*B.KEYS, "rookie"), on=B.KEYS), played & (c("rookie") == 1))
    report("I5: the rookie terms, every row", fix, base, y, played)

    # ---------------------------------------------------------------- I138
    print("\n== I138: the chance of a snap recalibrated on listed rows (walk-forward logistic by status, from 2016)")
    x = d.select(*B.KEYS, "season", "played", "report_status", p=c("p_snap").fill_null(c("p_si")).clip(1e-4, 1 - 1e-4))
    x = x.with_columns(status=c("report_status").replace_strict({"Questionable": "Q", "Doubtful": "D", "Out": "O"}, default="none"), lp=(c("p") / (1 - c("p"))).log())
    rec = np.full(x.height, np.nan)
    s, st = x["season"].to_numpy(), x["status"].to_numpy()
    lp, yy, p0 = x.select("lp").to_numpy(), x["played"].to_numpy().astype(int), x["p"].to_numpy()
    for season in range(2017, 2025):
        for k in ("Q", "D", "O"):
            tr, te = (s < season) & (s >= 2016) & (st == k), (s == season) & (st == k)
            if te.sum() == 0:
                continue
            if tr.sum() < 50 or len(np.unique(yy[tr])) < 2:
                rec[te] = p0[te]
                continue
            rec[te] = LogisticRegression(C=1e4, max_iter=2000).fit(lp[tr], yy[tr]).predict_proba(lp[te])[:, 1]
    x = x.with_columns(p_rec=pl.Series(np.where(np.isnan(rec), p0, rec)))
    yb = y.join(x.select(*B.KEYS, p_a="p_rec", p_b="p", status="status"), on=B.KEYS)
    every = c("season").is_in(B.TEST)
    report("I138: recalibrated chance, listed rows (unconditional)", base, base, yb, every & (c("status") != "none"), uncond=True)
    report("I138: recalibrated chance, every rostered row (unconditional)", base, base, yb, every, uncond=True)
    z = x.filter(every & (c("status") != "none"))

    def ll(p, v):
        p = np.clip(p, 1e-6, 1 - 1e-6)
        return -(v * np.log(p) + (1 - v) * np.log(1 - p))

    la, lb = ll(z["p_rec"].to_numpy(), z["played"].to_numpy()), ll(z["p"].to_numpy(), z["played"].to_numpy())
    zz = z.join(d.select(*B.KEYS, "team_season"), on=B.KEYS)
    g = M.gain(la, lb, zz["team_season"].to_numpy(), SEED)
    print(f"  I138: log loss of played on listed rows: raw {lb.mean():.4f}, recalibrated {la.mean():.4f}; gain {pct(g[0])} (90% {pct(g[1])} to {pct(g[2])}); {z.height:,} rows")

    # ---------------------------------------------------------------- I220 and H135
    print("\n== I220 and H135: off a bye (N1's flag), starters (depth 1) and backups, participation's snap share given he plays")
    n1 = pl.read_parquet(get_config().zone("interim") / "n1_participation_v2" / "features.parquet").select(*B.KEYS, "off_bye", "depth1")
    b = d.join(n1, on=B.KEYS, how="left").with_columns(c("off_bye", "depth1").fill_null(0))
    b = b.with_columns(res=c("snap_share") - c("snap_hat"))
    corr = np.zeros(b.height)
    ss, ob, dp, pl_ = b["season"].to_numpy(), b["off_bye"].to_numpy(), b["depth1"].to_numpy(), b["played"].to_numpy()
    res = b["res"].to_numpy()
    for season in range(2017, 2025):
        for k in (0, 1):
            tr = (ss < season) & (ss >= 2016) & (ob == 1) & (dp == k) & pl_ & ~np.isnan(res)
            te = (ss == season) & (ob == 1) & (dp == k)
            corr[te] = float(np.nanmean(res[tr])) if tr.sum() > 30 else 0.0
    b = b.with_columns(corr=pl.Series(corr))
    off = b.filter(c("played") & c("season").is_in(B.TEST) & (c("off_bye") == 1) & c("snap_hat").is_not_null())
    a_ = ((off["snap_hat"] + off["corr"]).clip(0, 1) - off["snap_share"]) ** 2
    b_ = (off["snap_hat"] - off["snap_share"]) ** 2
    g = M.gain(a_.to_numpy(), b_.to_numpy(), off["team_season"].to_numpy(), SEED)
    per = M.by_season(a_.to_numpy(), b_.to_numpy(), off["season"].to_numpy())
    print(f"  I220: off-bye rows ({off.height:,}): the corrected snap share against participation's: {pct(g[0])} of the squared error (90% {pct(g[1])} to {pct(g[2])}) [{' '.join(f'{s % 100:02d}:{100 * v:+.1f}' for s, v in per.items())}]")
    print(f"    the corrections (2024's): starters {float(b.filter((c('season') == 2024) & (c('off_bye') == 1) & (c('depth1') == 1))['corr'].mean()):+.4f}, backups {float(b.filter((c('season') == 2024) & (c('off_bye') == 1) & (c('depth1') == 0))['corr'].mean()):+.4f} of share")
    for s_, v in per.items():
        ROWS.append({"idea": "I220 off-bye snap share", "target": "snap_share", "season": s_, "gain_pct": 100 * v, "pooled_pct": 100 * g[0], "lo_pct": 100 * g[1], "hi_pct": 100 * g[2]})
    # the opportunities: the shipped rung with the corrected snap share
    bc = b.with_columns(snap_hat=(c("snap_hat") + c("corr")).clip(0, 1))
    fixed = shipped(bc, picks)
    report("I220: the shipped rung with the corrected snap share, off-bye rows", fixed, base, y.join(b.select(*B.KEYS, "off_bye"), on=B.KEYS), played & (c("off_bye") == 1))
    report("I220: the same, every row", fixed, base, y, played)
    # H135: among starters off a bye, the miss by how heavily they were used before (snap_r8 thirds)
    st_ = b.filter(c("played") & (c("off_bye") == 1) & (c("depth1") == 1) & c("snap_hat").is_not_null() & c("season").is_between(2016, 2024))
    q1, q2 = st_["snap_r8"].quantile(1 / 3), st_["snap_r8"].quantile(2 / 3)
    st_ = st_.with_columns(third=pl.when(c("snap_r8") >= q2).then(pl.lit("heaviest")).when(c("snap_r8") >= q1).then(pl.lit("middle")).otherwise(pl.lit("lightest")))
    means = {}
    for th in ("lightest", "middle", "heaviest"):
        x3 = st_.filter(c("third") == th)
        means[th] = (x3["res"].to_numpy(), x3["team_season"].to_numpy())
        print(f"  H135: starters off a bye, {th} third by last-8 snap share ({x3['snap_r8'].min():.2f}-{x3['snap_r8'].max():.2f}): actual - forecast {100 * x3['res'].mean():+.2f} points of share ({x3.height:,} games)")
    rng = np.random.default_rng(SEED)
    hv, lt = means["heaviest"], means["lightest"]
    diffs = []
    for _ in range(1000):
        a1 = hv[0][rng.integers(0, len(hv[0]), len(hv[0]))].mean()
        a2 = lt[0][rng.integers(0, len(lt[0]), len(lt[0]))].mean()
        diffs.append(a1 - a2)
    lo, hi = np.quantile(diffs, [0.05, 0.95])
    print(f"  H135: heaviest minus lightest third: {100 * (hv[0].mean() - lt[0].mean()):+.2f} points of share (90% {100 * lo:+.2f} to {100 * hi:+.2f}); the claim needs +1 point or more")
    # the backups behind heavily used starters: does their off-bye loss grow?
    bk = b.filter(c("played") & (c("off_bye") == 1) & (c("depth1") == 0) & c("snap_hat").is_not_null() & c("season").is_between(2016, 2024))
    top = b.filter(c("depth1") == 1).group_by("game_id", "team", "pos").agg(st_r8=c("snap_r8").max())
    bk = bk.join(top, on=["game_id", "team", "pos"], how="left").drop_nulls("st_r8")
    m1 = bk.filter(c("st_r8") >= q2)["res"].mean()
    m2 = bk.filter(c("st_r8") < q1)["res"].mean()
    print(f"  H135: backups off a bye behind the heaviest-used starters {100 * m1:+.2f} points, behind the lightest {100 * m2:+.2f} ({bk.height:,} backup games)")

    # ---------------------------------------------------------------- I257
    print("\n== I257: plain shrinkage (a recency-weighted share pulled toward the position mean) against the local-level smoother")
    LAM = {"t_sh": {"RB": 0.01, "WR": 0.03, "TE": 0.03}, "c_sh": {"RB": 0.1, "WR": 0.01, "TE": 0.003}}
    EWA = {"t_sh": {"RB": 0.2, "WR": 0.3, "TE": 0.3}, "c_sh": {"RB": 0.45, "WR": 0.2, "TE": 0.05}}
    pg = d.filter(c("played") & (c("season") >= 2016)).sort("gsis_id", "gw").with_row_index("rid")
    pg = pg.with_columns(brk=(c("season") != c("season").shift(1).over("gsis_id")).fill_null(True))
    st = pg.select("rid", "gsis_id", "gw", "pos")
    for sh in ("t_sh", "c_sh"):
        sd = float(pg[sh].std())
        parts = []
        for pos, lam in LAM[sh].items():
            early = pg.filter((c("pos") == pos) & (c("season") <= 2018))
            m0, v0 = float(early[sh].mean()), float(early.group_by("gsis_id").agg(m=c(sh).mean())["m"].var())
            for _, g_ in pg.filter(c("pos") == pos).group_by("gsis_id", maintain_order=True):
                yv, br = g_[sh].to_numpy() / sd, g_["brk"].to_numpy()
                xf = np.zeros(len(yv))
                xx, pp = m0 / sd, v0 / sd**2
                for i in range(len(yv)):
                    pp = pp + lam * (4.0 if br[i] else 1.0)
                    kg = pp / (pp + 1.0)
                    xx, pp = xx + kg * (yv[i] - xx), (1 - kg) * pp
                    xf[i] = xx
                parts.append(pl.DataFrame({"rid": g_["rid"], f"kf_{sh}": xf * sd}))
        st = st.join(pl.concat(parts), on="rid")
        # the recency-weighted share and its effective games
        ew = pg.select("rid", "pos", "gsis_id", sh).with_columns(
            pl.coalesce([pl.when(c("pos") == p).then(c(sh).ewm_mean(alpha=a, adjust=False).over("gsis_id")) for p, a in EWA[sh].items()]).alias(f"ew_{sh}"),
            n_eff=pl.coalesce([pl.when(c("pos") == p).then((1 - pl.lit(1 - a).pow(pl.int_range(pl.len()).over("gsis_id") + 1)) / a) for p, a in EWA[sh].items()]),
        )
        st = st.join(ew.select("rid", f"ew_{sh}", c("n_eff").alias(f"n_{sh}")), on="rid")
    rows = d.select(*B.KEYS, "gw").sort("gw")
    st2 = rows.join_asof(st.drop("rid", "pos").sort("gw").rename({"gw": "gw_s"}), left_on="gw", right_on="gw_s", by="gsis_id", strategy="backward", allow_exact_matches=False)
    dd = d.join(st2.drop("gw", "gw_s"), on=B.KEYS, how="left")
    preds = {}
    for form in ("smoother", "pulled"):
        parts = []
        for tgt, sh, team in (("targets", "t_sh", "team_targets_sat"), ("carries", "c_sh", "team_carries_sat")):
            def prepare(part, s, sh=sh, team=team, form=form):
                if form == "smoother":
                    return part.with_columns(raw=c(f"kf_{sh}").fill_null(0.0) * c(team))
                tr = part.filter((c("season") < s) & c("played") & c(f"ew_{sh}").is_not_null())
                mus, ks = {}, {}
                for pos in ("RB", "WR", "TE"):
                    g2 = part.filter((c("season") < s) & c("played") & (c("pos") == pos))
                    mu = float(g2[sh].mean())
                    season = g2.group_by("gsis_id", "season").agg(num=c(sh).sum(), den=pl.len().cast(pl.Float64), n_games=pl.len())
                    season = season.with_columns(rate=c("num") / c("den"), x=c("num") / c("den") - mu)
                    games = g2.select("gsis_id", "season", num=c(sh), den=pl.lit(1.0)).join(season.select("gsis_id", "season", "rate", "n_games"), on=["gsis_id", "season"])
                    s2, t2 = S.components(season, games)
                    mus[pos], ks[pos] = mu, S.k_of(s2, t2)
                del tr
                mu = c("pos").replace_strict(mus, return_dtype=pl.Float64)
                k = c("pos").replace_strict(ks, return_dtype=pl.Float64)
                n = c(f"n_{sh}").fill_null(0.0)
                share = mu + n / (n + k) * (c(f"ew_{sh}").fill_null(0.0) - mu)
                return part.with_columns(raw=share * c(team))
            w = M.walk(dd, tgt, ["raw", "nohist"], B.TEST, 2016, prepare=prepare)
            parts.append(w.select(*B.KEYS, c("pred").alias(f"{tgt}_pred")))
        preds[form] = parts[0].join(parts[1], on=B.KEYS).with_columns(opps_pred=c("targets_pred") + c("carries_pred"))
    report("I257: the smoother's level against the pulled recency share", preds["smoother"], preds["pulled"], y, played)

    i189(d, picks, y, played)
    pl.DataFrame(ROWS).write_csv(HERE / "backlog_players_seasons.csv")


def i189(d, picks, y, played) -> None:
    print("\n== I189: rung 1's pull with a k per coarse role (roles-archetypes' role, his main row last season; N2's map) against a k per position")
    roles = pl.read_parquet(get_config().zone("outputs") / "roles-archetypes" / "696a3f0b827f48549dfc9e3393655df1" / "history.parquet")
    OFF = {"slot receiver": "slot", "outside receiver": "outside", "deep threat": "outside", "passing-down back": "receiving back", "early-down back": "early-down back", "inline tight end": "in-line", "blocking tight end": "in-line"}
    ro = roles.filter(c("side") == "offense").sort("snaps", descending=True).group_by("gsis_id", "season", maintain_order=True).first()
    ro = ro.select("gsis_id", season=c("season") + 1, role=c("role").replace_strict(OFF, default=None))
    dr = d.join(ro, on=["gsis_id", "season"], how="left")
    print(f"  test rows with last season's role: {dr.filter(c('season').is_in(B.TEST))['role'].is_not_null().mean():.3f}; roles {dr.filter(c('season').is_in(B.TEST)).group_by('role').len().sort('role').rows()}")
    dr = dr.with_columns(role=pl.coalesce(c("role"), c("pos")))
    res = {}
    for form in ("position", "role"):
        parts = []
        for tgt, sh, nm in (("targets", "t_sh", "tps"), ("carries", "c_sh", "cps")):
            a = picks["rung1"][str(B.TEST[0])][tgt]

            def prepare(part, s, sh=sh, nm=nm, a=a, form=form):
                key = "pos" if form == "position" else "role"
                g = part.filter(c("played") & (c("season") < s) & (c("snap_share") > 0)).with_columns(num=c(sh), den=c("snap_share"))
                mus, ks = {}, {}
                for grp in g[key].unique().to_list():
                    x = g.filter(c(key) == grp)
                    if x.height < 200:
                        continue
                    mu = float(x["num"].sum() / x["den"].sum())
                    season = x.group_by("gsis_id", "season").agg(num=c("num").sum(), den=c("den").sum(), n_games=pl.len()).with_columns(rate=c("num") / c("den"), x=c("num") / c("den") - mu)
                    games = x.join(season.select("gsis_id", "season", "rate", "n_games"), on=["gsis_id", "season"])
                    s2, t2 = S.components(season, games)
                    mus[grp], ks[grp] = mu, S.k_of(s2, t2)
                posmu = {p: v for p, v in mus.items() if p in ("RB", "WR", "TE")}
                mu = c(key).replace_strict(mus, default=None, return_dtype=pl.Float64)
                k = c(key).replace_strict(ks, default=None, return_dtype=pl.Float64)
                del posmu
                n = c(f"snap_share_w{a:g}").fill_null(0.0)
                out = part.with_columns(mu_=mu, k_=k)
                # roles too thin for a k fall back to the position's
                pm = B.M.pull_params(part, sh, [x for x in part["season"].unique().to_list() if x < s])
                out = out.with_columns(mu_=c("mu_").fill_null(c("pos").replace_strict({p: v[0] for p, v in pm.items()}, return_dtype=pl.Float64)),
                                       k_=c("k_").fill_null(c("pos").replace_strict({p: v[1] for p, v in pm.items()}, return_dtype=pl.Float64)))
                raw = pl.when(n > 0).then(c(f"{sh}_w{a:g}") / n).otherwise(c("mu_"))
                out = out.with_columns((c("mu_") + n / (n + c("k_")) * (raw - c("mu_"))).alias(nm))
                team = "team_targets_sat" if sh == "t_sh" else "team_carries_sat"
                return out.with_columns(raw=c("snap_hat").fill_null(c("snap_r8")) * c(nm) * c(team))

            w = M.walk(dr, tgt, ["raw", "nohist"], B.TEST, 2016, prepare=prepare)
            parts.append(w.select(*B.KEYS, c("pred").alias(f"{tgt}_pred")))
        res[form] = parts[0].join(parts[1], on=B.KEYS).with_columns(opps_pred=c("targets_pred") + c("carries_pred"))
    report("I189: k per role against k per position", res["role"], res["position"], y, played)


if __name__ == "__main__":
    main()
