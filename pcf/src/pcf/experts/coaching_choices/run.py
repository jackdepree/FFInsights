"""The whole build, tracked in MLflow. Run from pcf/:

    python -m pcf.experts.coaching_choices.run > projects/coaching-choices/build_run.txt

Outputs land in `outputs/coaching-choices/<run_id>/`."""

# ruff: noqa: E501
from __future__ import annotations

import pickle
import time

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression

from pcf.config import get_config
from pcf.core import tracking
from pcf.core.seal import seal
from pcf.experts.coaching_choices import card, gate, sim
from pcf.experts.coaching_choices import data as D
from pcf.experts.coaching_choices import ladder as L
from pcf.experts.coaching_choices import matchups as M
from pcf.experts.coaching_choices import situation as S
from pcf.validation.calibration import probability_report

c = pl.col
CARD_FIRST = 2005


def say(*a):
    print(*a, flush=True)


def fmt(g: dict) -> str:
    return f"{g['pct']:+.2f}% ({g['lo']:+.2f} to {g['hi']:+.2f})"


# ------------------------------------------------------------------ the gate's readings beside it
def efficiency_read(o: dict, pr: pl.DataFrame, rng) -> dict:
    """The gate's gap on the team's EPA a play instead of its calls."""
    team = pr.group_by("team", "season").agg(eff=c("epa").mean())
    person = pl.concat(
        [pr.filter(c(r).is_not_null()).group_by(c(r).alias("unit"), "season")
         .agg(eff=c("epa").mean(), n=pl.len()) for r in ("hc", "oc")]
    )  # fmt: skip
    ev = o["events"]
    new = (
        ev.select("team", "season", "newcomer")
        .join(person, left_on="newcomer", right_on="unit", suffix="_past")
        .filter(c("season_past") < c("season"))
        .group_by("team", "season")
        .agg(new_eff=(c("eff") * c("n")).sum() / c("n").sum())
    )
    j = (
        new.join(team, on=["team", "season"])
        .join(team.with_columns(season=c("season") + 1), on=["team", "season"], suffix="_own")
        .rename({"eff": "efficiency", "eff_own": "efficiency_own", "new_eff": "new_efficiency"})
    )
    return gate.read(j, "efficiency", rng)


def rushers(p: pl.DataFrame, st: pl.DataFrame) -> pl.DataFrame:
    """Dropbacks 2016 on with 5+ pass rushers as the call, against the situation (I747)."""
    d = p.filter(
        (c("season") >= 2016)
        & c("number_of_pass_rushers").is_not_null()
        & c("play_type").is_in(["pass", "run"])
        & (c("pass") == 1)
        & (c("two_point_attempt").fill_null(0) == 0)
    ).with_columns(y=(c("number_of_pass_rushers") >= 5).cast(pl.Float64))
    d = d.join(st.select("team", "season", "dc"), left_on=["dteam", "season"],
               right_on=["team", "season"], how="left")  # fmt: skip
    return S.walk(d, min_prior=1)


def dc_read(db: pl.DataFrame, rng) -> dict:
    team = S.profile(db, "dteam").rename({"unit": "dteam"})
    person = S.profile(db, "dc").filter(c("n") >= 200)
    key = (
        db.sort("season", "week")
        .group_by("dteam", "season", maintain_order=True)
        .agg(dc=c("dc").first())
    )
    ev = key.join(key.with_columns(season=c("season") + 1), on=["dteam", "season"], suffix="_prev")
    ev = ev.filter(c("dc") != c("dc_prev"))
    new = (
        ev.join(person, left_on="dc", right_on="unit", suffix="_past")
        .filter(c("season_past") < c("season"))
        .group_by("dteam", "season")
        .agg(new_readability=(c("surprise") * c("n")).sum() / c("n").sum(),
             new_aggressiveness=(c("oe") * c("n")).sum() / c("n").sum())
    )  # fmt: skip
    now = team.select("dteam", "season", readability="surprise", aggressiveness="oe")
    j = new.join(now, on=["dteam", "season"]).join(
        now.with_columns(season=c("season") + 1), on=["dteam", "season"], suffix="_own"
    )
    return {m: gate.read(j, m, rng) for m in gate.MEASURES}


# ------------------------------------------------------------------ I749
def path_pairs(pr: pl.DataFrame, y=None) -> tuple[np.ndarray, np.ndarray, int]:
    """(surprise before, surprise as head coach elsewhere): coordinators on their first
    head-coaching season (up to 3 seasons later) and head coaches who moved."""
    team = {}
    tabs = {}
    for r in ("hc", "oc"):
        tabs[r] = S.profile(pr, r, y).filter(c("n") >= 400)
        team[r] = {
            (u, s): t
            for u, s, t in pr.filter(c(r).is_not_null())
            .group_by(r, "season").agg(c("team").mode().first()).iter_rows()
        }  # fmt: skip
    hc = {(u, s): v for u, s, v in tabs["hc"].select("unit", "season", "surprise").iter_rows()}
    before, after, n_oc = [], [], 0
    for (u, s), v in sorted(
        {
            (u, s): v for u, s, v in tabs["oc"].select("unit", "season", "surprise").iter_rows()
        }.items()
    ):
        first = min((t for (w, t) in hc if w == u), default=None)
        if first is None or not 0 < first - s <= 3 or team["hc"][u, first] == team["oc"][u, s]:
            continue
        # the man's last coordinator season before that
        if any((u, t) in team["oc"] and s < t < first for t in range(s + 1, first)):
            continue
        before.append(v)
        after.append(hc[u, first])
        n_oc += 1
    for (u, s), v in sorted(hc.items()):
        for t in (s + 1, s + 2, s + 3):
            if (u, t) in hc:
                if team["hc"][u, t] != team["hc"][u, s]:
                    before.append(v)
                    after.append(hc[u, t])
                break
    return np.array(before), np.array(after), n_oc


def i749(pr: pl.DataFrame, rng) -> dict:
    a, b, n_oc = path_pairs(pr)
    r = float(np.corrcoef(a, b)[0, 1])
    boot = [np.corrcoef(a[i], b[i])[0, 1] for i in rng.integers(0, len(a), (2000, len(a)))]
    lo, hi = np.percentile(boot, [5, 95])
    copies = []
    for _ in range(19):
        x, y, _ = path_pairs(pr, S.draw(pr, "hc", rng))
        copies.append(float(np.corrcoef(x, y)[0, 1]))
    return {"r": r, "lo": float(lo), "hi": float(hi), "n": len(a), "n_oc": n_oc,
            "copies_max": max(copies), "holds": bool(lo > 0 and r > max(copies))}  # fmt: skip


# ------------------------------------------------------------------ the ladder
def climb(d: pl.DataFrame, name: str, rng) -> dict:
    """The calling policy's ladder on one kind of call."""
    seasons = list(range(min(L.EARLIER), max(L.HELD) + 1))
    held, earlier = list(L.HELD), list(L.EARLIER)
    out: dict = {"name": name, "lines": [], "per_season": {}, "rungs": {}}
    log = out["lines"].append
    frames = {"hc": L.Frame(d, "hc"), "team": L.Frame(d, "team")}
    f = frames["hc"]
    p0 = d["p"].to_numpy()
    preds, hypers = {}, {}
    for key, fr in frames.items():
        preds[f"1-{key}"], hypers[f"1-{key}"] = L.walk(fr, "mean", seasons)
    by_key = {k: L.gain_point(f, p0, preds[f"1-{k}"], np.isin(f.season, earlier))
              for k in frames}  # fmt: skip
    key = max(by_key, key=by_key.get)
    log(
        f"rung 1 key, chosen on 2010-2018: {key} ({', '.join(f'{k} {v:+.3f}%' for k, v in by_key.items())})"
    )
    log(
        f"team-keyed against coach-keyed rung 1, held out: {fmt(L.gain(f, preds['1-hc'], preds['1-team'], held))}"
        f" (positive: the team's own seasons forecast better)"
    )
    out["key"] = key
    f = frames[key]
    rung1 = preds[f"1-{key}"]
    for k in frames:
        out["rungs"][f"1-{k} vs league"] = (
            L.gain(f, p0, preds[f"1-{k}"], held), L.gain(f, p0, preds[f"1-{k}"], earlier)
        )  # fmt: skip
    preds["2"], hypers["2"] = L.walk(f, "slopes", seasons)
    preds["3"], hypers["3"] = L.walk(f, "slopes", seasons, oc=True)
    preds["bins"], hypers["bins"] = L.walk(f, "bins", seasons)
    prior = L.card_features(f, range(2006, max(L.HELD) + 1))
    preds["4"] = L.trees(f, seasons, prior)
    shipped = "1"
    pred = {"1": rung1}
    for r in ("2", "3", "4"):
        g_h = L.gain(f, pred[shipped], preds[r], held)
        g_e = L.gain(f, pred[shipped], preds[r], earlier)
        out["rungs"][f"{r} vs {shipped}"] = (g_h, g_e)
        pred[r] = preds[r]
        if g_h["lo"] > 0 and g_e["hi"] < 0:
            log(f"  rung {r} clears 2019-2024 but reverses on 2010-2018: blocked (charter, W14)")
        elif g_h["lo"] > 0:
            shipped = r
    out["rungs"]["bins (I400) vs 1"] = (
        L.gain(f, rung1, preds["bins"], held), L.gain(f, rung1, preds["bins"], earlier)
    )  # fmt: skip
    out["shipped"] = shipped
    # how much of rung 1 is only the league having moved: one league-wide average, same method
    lf = L.Frame(d.with_columns(league=pl.lit("league")), "league")
    drift, _ = L.walk(lf, "mean", seasons)
    out["rungs"]["league-drift vs league"] = (
        L.gain(f, p0, drift, held),
        L.gain(f, p0, drift, earlier),
    )
    for r in dict.fromkeys(("1", shipped)):
        out["rungs"][f"{r} vs league-drift"] = (
            L.gain(f, drift, pred[r], held), L.gain(f, drift, pred[r], earlier)
        )  # fmt: skip
    final = pred[shipped]
    out["vs_league"] = (L.gain(f, p0, final, held), L.gain(f, p0, final, earlier))
    for r, (g_h, g_e) in out["rungs"].items():
        log(f"  {r:22} held 2019-2024 {fmt(g_h)}; earlier 2010-2018 {fmt(g_e)}")
    log(
        f"  shipped: rung {shipped}; against the league model {fmt(out['vs_league'][0])} held, "
        f"{fmt(out['vs_league'][1])} earlier"
    )
    for label, base, new in (("1 vs league", p0, rung1), ("2 vs 1", rung1, preds["2"]),
                             ("3 vs 1", rung1, preds["3"]), ("4 vs 1", rung1, preds["4"]),
                             ("bins vs 1", rung1, preds["bins"]), ("shipped vs league", p0, final),
                             ("shipped vs drift", drift, final)):  # fmt: skip
        out["per_season"][label] = L.per_season(f, base, new, seasons)
    # a head coach's first season on a new team, read apart (I748)
    first = (
        d.group_by("hc", "team").agg(first=c("season").min())
        .join(d.group_by("hc").agg(debut=c("season").min()), on="hc")
        .filter(c("first") > c("debut"))
    )  # fmt: skip
    new_team = d.join(first, on=["hc", "team"], how="left", maintain_order="left")
    rows = (new_team["season"] == new_team["first"]).fill_null(False).to_numpy()
    out["new_team"] = {"1 (coach) vs league": L.gain(f, p0, preds["1-hc"], held, rows),
                       "1 (team) vs league": L.gain(f, p0, preds["1-team"], held, rows)}  # fmt: skip
    for k, v in out["new_team"].items():
        log(f"  head coach's first season on a new team, {k}: {fmt(v)} ({v['n']} calls)")
    # signal-free copies
    copies: dict[str, list] = {"1 vs league": []}
    if shipped != "1":
        copies["shipped vs 1"] = []
    units = "hc" if key == "hc" else "team"
    for _ in range(L.COPIES):
        y = S.draw(d, None, rng)
        yp, _ = L.walk(f, "mean", held, y=y, hyper=hypers[f"1-{key}"])
        m = np.isin(f.season, held)
        a, b = S.log_loss(y[m], p0[m]), S.log_loss(y[m], yp[m])
        copies["1 vs league"].append(100 * (a - b).sum() / a.sum())
        if shipped in ("2", "3"):
            y = S.draw(d, units, rng)
            y1, _ = L.walk(f, "mean", held, y=y, hyper=hypers[f"1-{key}"])
            yr, _ = L.walk(f, "slopes", held, oc=shipped == "3", y=y, hyper=hypers[shipped])
            a, b = S.log_loss(y[m], y1[m]), S.log_loss(y[m], yr[m])
            copies["shipped vs 1"].append(100 * (a - b).sum() / a.sum())
    for k, v in copies.items():
        if v:
            log(f"  copies, {k}: best {max(v):+.3f}%")
    out["copies"] = {k: max(v) for k, v in copies.items() if v}
    m = np.isin(f.season, held)
    out["calibration"] = probability_report(pl.DataFrame({"mean": final[m], "y": f.y[m]}))
    log(f"  calibration of the shipped forecast, held out: {out['calibration']}")
    out["final"] = final
    out["hyper"] = hypers
    out["frame"] = f
    return out


def policy(res: dict) -> pl.DataFrame:
    """The shipped rung's unit effects fit through 2024, for the games after it."""
    f, shipped = res["frame"], res["shipped"]
    s = int(f.season.max()) + 1
    kind = "mean" if shipped == "1" else "slopes"
    hyper = res["hyper"][f"1-{res['key']}" if shipped == "1" else shipped]
    decay, lam0, lams = hyper[max(hyper)]
    w = decay ** (s - 1 - f.season)
    x = f.x(kind)
    lam = np.array([lam0] + [lams] * (x.shape[1] - 1))
    beta = L.fit_effects(x, f.z, f.y, f.g, f.n_units, lam, w)
    names = dict(zip(f.g.tolist(), f.key_names.tolist(), strict=True))
    cols = ["intercept", "score_margin", "game_clock", "field_position"][: x.shape[1]]
    return pl.DataFrame(
        {"call": res["name"], "key_kind": res["key"], "rung": shipped,
         "unit": [names[i] for i in sorted(names)],
         **{n: beta[sorted(names), k] for k, n in enumerate(cols)}}
    )  # fmt: skip


def stamp(t: pl.DataFrame, season: pl.Expr, month: int = 3) -> pl.DataFrame:
    """`as_of`, `train_end` and `cadence` for a table whose rows are made after `season`."""
    made = pl.datetime(season, month, 1, time_zone="UTC")
    return t.with_columns(as_of=made, train_end=made, cadence=pl.lit("retrospective"))


def league_models(pr: pl.DataFrame, f4: pl.DataFrame) -> dict:
    """The league situation models the policy's effects sit on, for the season after the data."""
    out = {}
    for name, d in (("pass or run", pr), ("go or kick", f4)):
        t = d.filter(c("season") > d["season"].max() - S.MAX_PRIOR)
        out[name] = HistGradientBoostingClassifier(**S.TREES).fit(
            t.select(D.SITUATION).to_numpy(), t["y"].to_numpy()
        )
    return out


def save(folder, hist, cards, pol, pr, f4) -> None:
    """The versioned outputs. The season's actual value never leaves with its forecast."""
    last = int(pr["season"].max())
    hist.drop("actual", strict=False).write_parquet(folder / "history.parquet")
    stamp(cards, c("season") + 1).write_parquet(folder / "cards.parquet")
    stamp(pol, pl.lit(last + 1)).write_parquet(folder / "policy.parquet")
    with (folder / "league_models.pkl").open("wb") as fh:
        pickle.dump(league_models(pr, f4), fh)


def main() -> None:
    seal()
    t0 = time.time()
    rng = np.random.default_rng(20261213)
    st = D.staff()
    p = D.swing(D.plays())
    pr, f4 = D.calls(p, st)
    pr, f4 = S.walk(pr), S.walk(f4)
    say(
        f"data: {p.height:,} plays 1999-2024; {pr.height:,} pass-or-run and {f4.height:,} fourth-down calls with a situation fit (2002 on)"
    )

    # step 1: the gate
    o = gate.run(pr, f4)
    say("\n== Step 1, the causal gate I752 ==")
    for k in ("all", "hc", "oc"):
        for m, v in o[k].items():
            say(
                f"  {k:3} {m:15}: n {v['n']}, newcomer's card r {v['r_new']:+.3f}, team's last season r {v['r_own']:+.3f}, gap {v['gap']:+.3f} ({v['lo']:+.3f} to {v['hi']:+.3f})"
                + (f"; copies' best {v['copies_max']:+.3f}" if "copies_max" in v else "")
            )
    say(f"  GATE {'HOLDS' if o['holds'] else 'FAILS'}")
    say(f"  change from last season in sds (mean absolute; n): {o['did']}")
    eff = efficiency_read(o, pr, rng)
    say(
        f"  efficiency beside it: newcomer r {eff['r_new']:+.3f}, own r {eff['r_own']:+.3f}, gap {eff['gap']:+.3f} ({eff['lo']:+.3f} to {eff['hi']:+.3f}), n {eff['n']}"
    )
    db = rushers(p, st)
    for m, v in dc_read(db, rng).items():
        say(
            f"  defensive coordinators (5+ rushers), {m}: n {v['n']}, newcomer r {v['r_new']:+.3f}, own r {v['r_own']:+.3f}, gap {v['gap']:+.3f} ({v['lo']:+.3f} to {v['hi']:+.3f})"
        )

    # the coach card
    say(f"\n== The coach card ({time.time() - t0:.0f}s) ==")
    graded = sim.walk(p, f4)
    f4 = f4.join(graded, on=["game_id", "play_id"], how="left", maintain_order="left")
    q = p.select("game_id", "play_id", "stakes")
    hs = f4.join(q, on=["game_id", "play_id"], how="left")
    cut = float(hs.filter(c("season") <= 2018)["stakes"].quantile(0.8))
    say(
        f"decision value per call (win-chance points): mean {100 * f4['dv'].mean():+.3f}, left on the table {100 * f4['left'].mean():+.3f}"
    )
    hi = hs.filter(c("stakes") >= cut)
    say(
        f"  on high-stakes fourth downs (play.leverage, top fifth of 2002-2018): {100 * hi['dv'].mean():+.3f} and {100 * hi['left'].mean():+.3f} over {hi.height:,} calls"
    )
    rep = card.repeats(pr, f4, "hc")
    for m, v in rep.items():
        say(
            f"  head coach {m:18}: repeats r {v['r']:+.2f} ({v['lo']:+.2f} to {v['hi']:+.2f}), {v['pairs']} pairs; odd-even weeks {v['split_half']:+.2f}"
            + (
                f"; copies' best {v['copies_max']:+.2f}; {'beats' if v['beats'] else 'does not beat'} them"
                if "copies_max" in v
                else ""
            )
        )
    t = card.table(pr, f4, "hc")
    t = t.with_columns([(c(m) - c(m).mean().over("season")).alias(m) for m in card.MEASURES])
    for m in ("go_rate", "goe", "proe", "readability", "dv"):
        a_, b_ = card.pairs(t, m)
        say(
            f"  head coach {m:12} with each season's league level removed: repeats r {np.corrcoef(a_, b_)[0, 1]:+.2f}"
        )
    say(
        f"  decision value's link to go rate over expected, same coach-season: r {np.corrcoef(t['dv'], t['goe'])[0, 1]:+.2f}"
    )
    stint = card.shrink(card.table(card.stint(pr), card.stint(f4), "unit", mins=(100, 15)))
    stint = stint.with_columns(role=pl.lit("hc"), team=c("unit").str.split("|").list.get(0),
                               coach=c("unit").str.split("|").list.get(1))  # fmt: skip
    oc = card.shrink(card.table(pr, f4, "oc")).with_columns(role=pl.lit("oc"), coach=c("unit"))
    dc = S.profile(db, "dc").filter(c("n") >= 200)
    dc = dc.select(c("unit").alias("coach"), "season", rush5_oe="oe", rush5_oe_se="oe_se",
                   rush_readability="surprise", rush_readability_se="surprise_se",
                   n_dropbacks="n").with_columns(role=pl.lit("dc"), unit=c("coach"))  # fmt: skip
    cards = pl.concat([stint, oc, dc], how="diagonal_relaxed")

    say(f"\n== The walk-forward card ({time.time() - t0:.0f}s) ==")
    base_keys = pr.sort("season", "week").group_by("team", "season", maintain_order=True).agg(
        hc=c("hc").first()
    ).filter(c("season") >= CARD_FIRST)  # fmt: skip
    hist = pl.concat(
        [card.history(card.table(pr, f4, k), base_keys.with_columns(unit=c(k)), k)
         for k in ("team", "hc")]
    )  # fmt: skip
    one = pl.concat(
        [card.history(card.table(pr, f4, k), base_keys.with_columns(unit=c(k)), k, window=1)
         for k in ("team", "hc")]
    )  # fmt: skip
    for k, tag, hh in [
        (k, tag, hh)
        for tag, hh in (("3-season league", hist), ("last-season league", one))
        for k in ("team", "hc")
    ]:
        for m in ("go_rate", "goe", "proe", "readability", "dv"):
            h = hh.filter((c("key_kind") == k) & (c("measure") == m) & c("actual").is_not_null()
                            & c("q10").is_not_null() & c("season").is_in(list(L.HELD)))  # fmt: skip
            e1 = (h["actual"] - h["mean"]).abs().mean()
            e0 = (h["actual"] - h["league"]).abs().mean()
            cov = ((h["actual"] >= h["q10"]) & (h["actual"] <= h["q90"])).mean()
            say(
                f"  {tag:18} {k:4} {m:12} 2019-2024: absolute miss {e1:.4f} against the league's {e0:.4f} ({100 * (1 - e1 / e0):+.0f}%); 80% range holds {100 * cov:.0f}% of {h.height}"
            )

    # the ladder
    say(f"\n== The calling policy's ladder ({time.time() - t0:.0f}s) ==")
    ladders = {}
    for name, d in (("pass or run", pr), ("go or kick", f4)):
        ladders[name] = climb(d, name, rng)
        say(f"-- {name} ({time.time() - t0:.0f}s)")
        for line in ladders[name]["lines"]:
            say(line)
        say("  gains per season (% of the lower side's log loss):")
        for label, per in ladders[name]["per_season"].items():
            say(f"    {label:18}" + " ".join(f"{s % 100:02d}:{v:+.2f}" for s, v in per.items()))

    say(f"\n== I749: coordinator to head coach ({time.time() - t0:.0f}s) ==")
    path = i749(pr, rng)
    say(f"  {path}")

    # matchups, last
    say(f"\n== Matchups ({time.time() - t0:.0f}s) ==")
    g = M.league_level(
        M.with_cards(M.games(p, pr, f4), hist.filter(c("key_kind") == "hc"), D.person)
    )
    say(f"games 2006-2024: {g.height}; held out 2019-2024: {g.filter(c('season') > 2018).height}")
    tests = {}
    calls_base = ["abs_spread", "total_line"]
    for target, base, add in (
        ("margin_res", [], M.TWIN), ("total_res", [], M.TWIN),
        ("fourth_goes", calls_base, M.TWIN), ("proe", calls_base, M.TWIN),
        ("plays", calls_base, M.TWIN),
        ("margin_res", M.TWIN, ["combo"]), ("total_res", M.TWIN, ["combo"]),
        ("fourth_goes", calls_base + M.TWIN, ["combo"]), ("proe", calls_base + M.TWIN, ["combo"]),
        ("plays", calls_base + M.TWIN, ["combo"]), ("margin_res", M.TWIN, ["combo_literal"]),
    ):  # fmt: skip
        label = ("I751 cards" if add == M.TWIN else f"H225 {add[0]}") + f" on {target}"
        if target in ("fourth_goes", "proe", "plays"):
            base = [*base, f"last_{target}"]
        v = M.test(g, target, base, add)
        tests[label] = v
        say(
            f"  {label:36}: {fmt(v)} of squared error; copies' best {v['copies_max']:+.2f}%; slopes {[round(x, 3) for x in v['slopes']]}; {'HOLDS' if v['holds'] else 'fails'}"
        )
        say(
            "      per season "
            + " ".join(f"{s % 100:02d}:{x:+.2f}" for s, x in v["per_season"].items())
        )
    # read, not required: without the market, do the cards move a forecast toward the spread?
    v = M.test(g, "spread_line", [], M.TWIN)
    say(
        f"  read: the cards' forecast of the spread itself: {fmt(v)} of squared error; copies' best {v['copies_max']:+.2f}%"
    )
    # I750 pays: decision value beside the market's pregame win chance
    dv = hist.filter((c("key_kind") == "hc") & (c("measure") == "dv")).select(
        "season", "unit", dv="mean"
    )
    w = g.filter(c("home_score") != c("away_score")).drop_nulls("pwp")
    for side in ("home", "away"):
        w = w.with_columns(unit=c(f"{side}_coach").map_elements(D.person, return_dtype=pl.String)).join(
            dv.unique(["season", "unit"]).rename({"dv": f"dv_{side}"}), on=["season", "unit"],
            how="left", maintain_order="left").drop("unit")  # fmt: skip
    y = (w["home_score"] > w["away_score"]).to_numpy()
    lp = S.logit(np.clip(w["pwp"].to_numpy(), 1e-4, 1 - 1e-4))
    diff = (w["dv_home"].fill_null(0) - w["dv_away"].fill_null(0)).to_numpy()
    season, week = w["season"].to_numpy(), w["week"].to_numpy()
    train = season <= 2018
    diff = diff / diff[train].std()
    loss = []
    for x in (lp[:, None], np.column_stack([lp, diff])):
        m = LogisticRegression(C=1e6, max_iter=1000).fit(x[train], y[train])
        loss.append(S.log_loss(y.astype(float), m.predict_proba(x)[:, 1]))
    held = ~train
    _, idx = np.unique(season[held] * 100 + week[held], return_inverse=True)
    lo, hi_ = M.block_interval(
        np.bincount(idx, (loss[0] - loss[1])[held]), np.bincount(idx).astype(float), 2000, 0
    )
    ref = loss[0][held].mean()
    pays = {
        "pct": 100 * (loss[0] - loss[1])[held].mean() / ref,
        "lo": 100 * lo / ref,
        "hi": 100 * hi_ / ref,
    }
    say(f"  I750 pays: home win beside the market's pregame chance, log loss {fmt(pays)}")

    # leakage: later seasons deleted, the earlier forecasts don't move
    say("\n== Leakage checks ==")
    cut_s = 2020
    pr_cut, _ = D.calls(p.filter(c("season") <= cut_s), st)
    same_p = np.allclose(
        S.walk(pr_cut).filter(c("season") == cut_s).sort("game_id", "play_id")["p"].to_numpy(),
        pr.filter(c("season") == cut_s).sort("game_id", "play_id")["p"].to_numpy(),
    )
    h_cut = card.history(
        card.table(pr.filter(c("season") <= cut_s), f4.filter(c("season") <= cut_s), "team"),
        base_keys.filter(c("season") <= cut_s).with_columns(unit=c("team")),
        "team",
    )
    a = h_cut.filter(c("season") == cut_s).sort("team", "measure")["mean"].to_numpy()
    b = (
        hist.filter((c("season") == cut_s) & (c("key_kind") == "team"))
        .sort("team", "measure")["mean"]
        .to_numpy()
    )
    same_h = np.allclose(a, b, equal_nan=True)
    res = ladders["pass or run"]
    f = res["frame"]
    scrambled = f.y.copy()
    after = f.season >= cut_s
    scrambled[after] = rng.permutation(scrambled[after])
    k1 = f"1-{res['key']}"
    y1 = L.predict(f, cut_s, "mean", *res["hyper"][k1][cut_s], y=scrambled)
    y0 = L.predict(f, cut_s, "mean", *res["hyper"][k1][cut_s])
    same_y = np.allclose(y0, y1)
    checks = {"situation_future_deletion": bool(same_p), "card_future_deletion": bool(same_h),
              "policy_test_label_perturbation": bool(same_y)}  # fmt: skip
    say(f"  {checks}")

    matchup = M.expected_calls(g)
    pol = pl.concat([policy(r) for r in ladders.values()], how="diagonal_relaxed")
    gains = pl.DataFrame(
        [{"call": n, "input": label, "season": s, "gain_pct": v}
         for n, r in ladders.items() for label, per in r["per_season"].items()
         for s, v in per.items()]
        + [{"call": "matchup", "input": label, "season": s, "gain_pct": v}
           for label, t in tests.items() for s, v in t["per_season"].items()]
    )  # fmt: skip

    train_end = hist["train_end"].max()
    with tracking.attempt(D.ID, train_end=train_end, name="coaching-choices v1",
                          params={"gate": "fails", "copies": 19}) as run:  # fmt: skip
        for name, r in ladders.items():
            slug = name.replace(" ", "_")
            for label, (g_h, g_e) in r["rungs"].items():
                rung_name = f"{slug}-{label.split(' ')[0]}"
                with tracking.rung(rung_name, params={"against": label}) as rung:
                    tracking.log_metrics({"held_pct": g_h["pct"], "held_lo": g_h["lo"],
                                          "earlier_pct": g_e["pct"], "earlier_lo": g_e["lo"]})  # fmt: skip
                    rung.takeaways(TAKEAWAYS.get(label.split(" ")[0], "read beside the ladder"))
        folder = get_config().zone("outputs") / D.ID / run.info.run_id
        folder.mkdir(parents=True, exist_ok=True)
        save(folder, hist, cards, pol, pr, f4)
        stamp(matchup, c("season"), 9).write_parquet(folder / "matchups.parquet")
        gains.write_parquet(folder / "gains.parquet")
        graded.write_parquet(folder / "decisions.parquet")
        tracking.log_checks(checks)
        tracking.log_metrics({"gate_holds": float(o["holds"]),
                              **{f"repeat_{m}": v["r"] for m, v in rep.items()}})  # fmt: skip
        say(f"\nrun {run.info.run_id}; outputs in {folder} ({time.time() - t0:.0f}s)")


TAKEAWAYS = {
    "1-team": "one average per team against the league model; the simplest policy",
    "1-hc": "one average per head coach, carried to a new team",
    "2": "applies rung 1's key and shrinkage; adds slopes on margin, clock and field position",
    "3": "applies rung 2's slopes; adds the coordinator's effect and borrows it for a new key",
    "4": "applies rung 1's key and rung 2's three situational inputs as card features to trees",
    "bins": "rung 1's key with an effect per down and distance bin (I400)",
}


if __name__ == "__main__":
    main()
