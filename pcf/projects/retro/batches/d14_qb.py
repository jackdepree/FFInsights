"""D14: I900 (a QB's traits with and without a new offensive coordinator) and I904 (F844 through
injury-forced QB changes). `python d14_qb.py power` (real signal destroyed, then planted) or `run`."""

# ruff: noqa: E501, I001

from __future__ import annotations

import sys

import numpy as np
import polars as pl

from d14_common import SEED, Out, c, data_root, ols, part, plays, r, raw_status, staff, team_games

TRAITS = ("depth", "sack", "scramble", "proe", "shotgun")


def season_frame() -> pl.DataFrame:
    """One row per team-season: main QB (most dropbacks), his dropbacks and traits, the team's neutral
    pass rate over expected (walk-forward expectation) and shotgun rate, HC and OC."""
    p = plays(2006)
    d = p.filter((c("qb_dropback") == 1) & c("passer_id").is_not_null() & (c("two_point_attempt") == 0))
    q = d.group_by("team" if "team" in d.columns else "posteam", "season", "passer_id").agg(
        n=pl.len(), depth=c("air_yards").filter((c("pass_attempt") == 1) & (c("sack") == 0)).mean(),
        sack=c("sack").mean(), scramble=c("qb_scramble").mean())
    q = q.rename({"posteam": "team"}).sort("team", "season", "n", "passer_id", descending=[False, False, True, False])
    q = q.group_by("team", "season", maintain_order=True).first().rename({"passer_id": "qb"})
    pace = part("play", "pace", 2006, ["game_id", "play_id", "pcf_pass_oe"])
    tags = part("play", "tags", 2006, ["game_id", "play_id", "tag_neutral_script"])
    t = p.select("game_id", "play_id", "season", team="posteam", shotgun="shotgun", run_pass=c("play_type").is_in(["run", "pass"]))
    t = t.join(pace.with_columns(c("play_id").cast(pl.Int64)), on=["game_id", "play_id"], how="left")
    t = t.join(tags.with_columns(c("play_id").cast(pl.Int64)), on=["game_id", "play_id"], how="left")
    t = t.filter(c("run_pass")).group_by("team", "season").agg(
        proe=c("pcf_pass_oe").filter(c("tag_neutral_script") == 1).mean(), shotgun=c("shotgun").mean())
    s = staff(data_root()).select("team", "season", "hc_open", "oc_open", "hc_changed")
    return q.join(t, on=["team", "season"]).join(s, on=["team", "season"], how="left").sort("team", "season")


def pairs(f: pl.DataFrame) -> pl.DataFrame:
    nxt = f.with_columns(season=c("season") - 1)
    return f.join(nxt, on=["team", "season"], suffix="_1").filter(c("hc_open") == c("hc_open_1"))


def absent_games(x: pl.DataFrame) -> pl.DataFrame:
    """For each pair with a new main QB: the team's games in t+1 the old QB missed hurt."""
    tg = team_games(2009).select("game_id", "team", "season", "week")
    dropped = plays(2009).filter(c("qb_dropback") == 1).select("game_id", gsis_id="passer_id").unique().with_columns(played=pl.lit(True))
    inj = part("player_game", "injury", 2009, ["gsis_id", "game_id", "report_status"])
    ros = raw_status(2009)
    y = x.filter(c("qb") != c("qb_1")).select("team", season=c("season") + 1, gsis_id="qb")
    y = y.join(tg, on=["team", "season"]).join(dropped, on=["game_id", "gsis_id"], how="left")
    y = y.join(inj, on=["gsis_id", "game_id"], how="left").join(ros.unique(["gsis_id", "season", "week", "team"]), on=["gsis_id", "season", "week", "team"], how="left")
    hurt = c("played").is_null() & (c("report_status").is_in(["Out", "Doubtful"]).fill_null(False) | (c("status") == "RES").fill_null(False))
    return y.group_by("team", (c("season") - 1).alias("season")).agg(hurt_games=hurt.sum(), on_roster=c("status").is_not_null().any())


def demean(x: pl.DataFrame, cols: list[str]) -> pl.DataFrame:
    return x.with_columns([(c(k) - c(k).mean().over("season")).alias(k) for k in cols])


# ------------------------------------------------------------------ I900
def i900_frame(f: pl.DataFrame) -> pl.DataFrame:
    g = demean(f, list(TRAITS))
    x = pairs(g).filter((c("qb") == c("qb_1")) & (c("n") >= 250) & (c("n_1") >= 250) & c("oc_open").is_not_null() & c("oc_open_1").is_not_null())
    return x.with_columns(changed=c("oc_open") != c("oc_open_1"))


def drops(a: np.ndarray, b: np.ndarray, ch: np.ndarray) -> float:
    return r(a[~ch], b[~ch]) - r(a[ch], b[ch])


def i900_stat(a_d, b_d, a_s, b_s, ch, draws=1000, seed=SEED):
    rng = np.random.default_rng(seed)
    n = len(ch)
    bs = np.empty((draws, 2))
    for i in range(draws):
        k = rng.integers(0, n, n)
        bs[i] = drops(a_d[k], b_d[k], ch[k]), drops(a_s[k], b_s[k], ch[k])
    return (drops(a_d, b_d, ch), drops(a_s, b_s, ch)), np.percentile(bs, [5, 95], axis=0)


def i900_rule(dd: float, lo: float, hi: float, ds: float) -> str:
    if lo > 0 and ds < dd / 2:
        return "held"
    if dd <= 0 or hi < 0.12:
        return "failed"
    return "unclear"


def i900_arrays(x: pl.DataFrame):
    return [x[k].to_numpy() for k in ("depth", "depth_1", "sack", "sack_1")] + [x["changed"].to_numpy()]


def i900_power(x: pl.DataFrame, R: Out) -> None:
    a_d, b_d, a_s, b_s, ch = i900_arrays(x)
    za, zb = (a_d - a_d.mean()) / a_d.std(), (b_d - b_d.mean()) / b_d.std()
    base = r(za, zb)
    R(f"I900 power: {len(ch)} pairs, {int(ch.sum())} with a new OC; depth r over all pairs {base:+.2f}")
    rng = np.random.default_rng(SEED)
    for planted in (0.0, 0.12, 0.25):
        tally = {"held": 0, "unclear": 0, "failed": 0, "dream": 0}
        found = []
        for i in range(200):
            fake = rng.permutation(ch)
            var = (base / (base - planted)) ** 2 - 1
            z = np.where(fake, zb + np.sqrt(var) * rng.standard_normal(len(ch)), zb)
            (dd, ds), ci = i900_stat(za, z, a_s, b_s, fake, draws=300, seed=i)
            tally[i900_rule(dd, ci[0, 0], ci[1, 0], ds)] += 1
            tally["dream"] += int(dd >= 0.15 and ci[0, 0] > 0 and ds < 0.05)
            found.append(dd)
        R(f"  planted depth drop {planted:.2f}: recovered {np.mean(found):+.3f} (sd {np.std(found):.3f}); held {tally['held']/200:.0%}, unclear {tally['unclear']/200:.0%}, failed {tally['failed']/200:.0%}; the dream's own rule (0.15) passes {tally['dream']/200:.0%}")


def i900_run(x: pl.DataFrame, R: Out) -> None:
    a_d, b_d, a_s, b_s, ch = i900_arrays(x)
    (dd, ds), ci = i900_stat(a_d, b_d, a_s, b_s, ch, draws=4000)
    R(f"I900: {len(ch)} QB-season pairs 2006-2024, {int(ch.sum())} with a new OC (head coach and team kept)")
    R(f"  depth: r {r(a_d[~ch], b_d[~ch]):+.2f} OC kept, {r(a_d[ch], b_d[ch]):+.2f} OC changed; drop {dd:+.3f} (90% {ci[0,0]:+.3f} to {ci[1,0]:+.3f})")
    R(f"  sacks per dropback: r {r(a_s[~ch], b_s[~ch]):+.2f} kept, {r(a_s[ch], b_s[ch]):+.2f} changed; drop {ds:+.3f} (90% {ci[0,1]:+.3f} to {ci[1,1]:+.3f})")
    for mask, label in ((~ch, "OC kept"), (ch, "OC changed")):  # added after the first run: is it a narrower range?
        slope = ols(np.column_stack([np.ones(mask.sum()), a_d[mask]]), b_d[mask])[1]
        R(f"  depth check, {label}: sd {a_d[mask].std():.2f} then {b_d[mask].std():.2f} yards, slope {slope:+.2f}, mean absolute change {np.abs(a_d[mask] - b_d[mask]).mean():.2f}")
    for t in ("scramble", "proe", "shotgun"):
        a, b = x[t].to_numpy(), x[f"{t}_1"].to_numpy()
        (d1, _), c1 = i900_stat(a, b, a, b, ch)
        R(f"  {t} (reported): r {r(a[~ch], b[~ch]):+.2f} kept, {r(a[ch], b[ch]):+.2f} changed; drop {d1:+.3f} (90% {c1[0,0]:+.3f} to {c1[1,0]:+.3f})")
    R(f"  verdict by the rule: {i900_rule(dd, ci[0,0], ci[1,0], ds)}")
    rng = np.random.default_rng(SEED)
    null = [drops(a_d, b_d, rng.permuted(ch)) for _ in range(19)]
    seas = x["season"].to_numpy()
    shuf = []
    for _ in range(19):
        lab = ch.copy()
        for s in np.unique(seas):
            at = np.flatnonzero(seas == s)
            lab[at] = ch[rng.permutation(at)]
        shuf.append(drops(a_d, b_d, lab))
    R(f"  19 copies (label shuffled within season): depth drop {min(shuf):+.3f} to {max(shuf):+.3f}; real beats {sum(dd > v for v in shuf)}")
    del null
    for lo_, hi_ in ((2006, 2011), (2012, 2017), (2018, 2023)):
        m = (seas >= lo_) & (seas <= hi_)
        R(f"  first season {lo_}-{hi_}: pairs {int(m.sum())} (new OC {int(ch[m].sum())}), depth drop {drops(a_d[m], b_d[m], ch[m]):+.3f}, sack drop {drops(a_s[m], b_s[m], ch[m]):+.3f}")
        R.season("I900", lo_, drops(a_d[m], b_d[m], ch[m]), int(m.sum()), "depth r drop, block starting")


# ------------------------------------------------------------------ I904
def i904_frame(f: pl.DataFrame) -> pl.DataFrame:
    g = demean(f.filter(c("season") >= 2009), ["proe"])
    x = pairs(g)
    x = x.join(absent_games(x), on=["team", "season"], how="left")
    return x.with_columns(group=pl.when(c("qb") == c("qb_1")).then(pl.lit("same"))
                          .when((c("hurt_games") >= 8).fill_null(False)).then(pl.lit("forced")).otherwise(pl.lit("chosen")))


def i904_stat(x: pl.DataFrame, col="proe", draws=2000, seed=SEED):
    a, b, g = x[col].to_numpy(), x[f"{col}_1"].to_numpy(), x["group"].to_numpy()
    names = ("same", "forced", "chosen")
    point = {k: r(a[g == k], b[g == k]) for k in names}
    idx = {k: np.flatnonzero(g == k) for k in names}
    rng = np.random.default_rng(seed)
    bs = {k: np.empty(draws) for k in names}
    for i in range(draws):
        for k in names:
            s = rng.choice(idx[k], len(idx[k]))
            bs[k][i] = r(a[s], b[s])
    return point, bs


def i904_rule(p: dict, bs: dict | None) -> str:
    gap = p["same"] - p["forced"]
    if bs is None:  # the dream's point-estimate rule
        return "breaks" if (gap <= 0.10 and p["forced"] > p["chosen"]) else "stands"
    if gap <= 0.10 and np.percentile(bs["forced"] - bs["chosen"], 5) > 0:
        return "breaks"
    if np.percentile(bs["same"] - bs["forced"], 5) > 0:
        return "stands"
    return "unclear"


def i904_power(x: pl.DataFrame, R: Out) -> None:
    n = {k: int((x["group"] == k).sum()) for k in ("same", "forced", "chosen")}
    R(f"I904 power (simulated pairs at the real group sizes {n}):")
    rng = np.random.default_rng(SEED)
    for label, forced in (("F844 is the QB's (forced 0.35)", 0.35), ("the stated middle (forced 0.48)", 0.48), ("the plan did it (forced 0.59)", 0.59)):
        hits = 0
        tally = {"breaks": 0, "stands": 0, "unclear": 0}
        for _ in range(1000):
            p, bs = {}, {}
            for k, rho in (("same", 0.59), ("forced", forced), ("chosen", 0.35)):
                z = rng.standard_normal((2, n[k]))
                a, b = z[0], rho * z[0] + np.sqrt(1 - rho**2) * z[1]
                p[k] = r(a, b)
                i = rng.integers(0, n[k], (300, n[k]))
                x_, y_ = a[i] - a[i].mean(1, keepdims=True), b[i] - b[i].mean(1, keepdims=True)
                bs[k] = (x_ * y_).sum(1) / np.sqrt((x_**2).sum(1) * (y_**2).sum(1))
            hits += i904_rule(p, None) == "breaks"
            tally[i904_rule(p, bs)] += 1
        R(f"  {label}: the dream's rule says 'breaks' in {hits / 1000:.0%}; the interval rule breaks {tally['breaks'] / 1000:.0%}, stands {tally['stands'] / 1000:.0%}, unclear {tally['unclear'] / 1000:.0%}")
    # W37: a QB-owned lean planted in the real proe series, carried with the QB
    real = i904_stat(x, draws=1)[0]
    gaps = []
    for i in range(200):
        g = np.random.default_rng(i)
        lean = {q: g.normal(0, 0.03) for q in set(x["qb"].to_list()) | set(x["qb_1"].to_list())}
        y = x.with_columns(proe=c("proe") + pl.Series([lean[q] for q in x["qb"]]), proe_1=c("proe_1") + pl.Series([lean[q] for q in x["qb_1"]]))
        p = i904_stat(y, draws=1)[0]
        gaps.append([(p["same"] - p[k]) - (real["same"] - real[k]) for k in ("forced", "chosen")])
    gaps = np.array(gaps)
    R(f"  planted QB-owned lean (sd 3 points): the same-QB minus new-QB gap widens by {gaps[:,0].mean():+.3f} forced and {gaps[:,1].mean():+.3f} chosen (above zero in {(gaps[:,0]>0).mean():.0%} and {(gaps[:,1]>0).mean():.0%} of 200)")


def i904_run(x: pl.DataFrame, R: Out) -> None:
    p, bs = i904_stat(x, draws=4000)
    R(f"I904: same head coach, 2009-2024 season pairs: {int((x['group']=='same').sum())} same QB, {int((x['group']=='forced').sum())} forced new, {int((x['group']=='chosen').sum())} chosen new")
    for k in p:
        lo, hi = np.percentile(bs[k], [5, 95])
        R(f"  {k}: r {p[k]:+.3f} (90% {lo:+.3f} to {hi:+.3f})")
    for a, b in (("same", "forced"), ("same", "chosen"), ("forced", "chosen")):
        lo, hi = np.percentile(bs[a] - bs[b], [5, 95])
        R(f"  {a} minus {b}: {p[a]-p[b]:+.3f} (90% {lo:+.3f} to {hi:+.3f})")
    R(f"  verdict by the rule: {i904_rule(p, bs)} (the dream's point rule: {i904_rule(p, None)})")
    rng = np.random.default_rng(SEED)
    g = x["group"].to_numpy()
    new = np.flatnonzero(g != "same")
    null = []
    for _ in range(19):
        lab = g.copy()
        lab[new] = g[rng.permutation(new)]
        y = x.with_columns(group=pl.Series(lab))
        q = i904_stat(y, draws=1)[0]
        null.append(q["forced"] - q["chosen"])
    R(f"  19 copies (forced label shuffled among new-QB pairs): forced minus chosen {min(null):+.3f} to {max(null):+.3f}; real {p['forced']-p['chosen']:+.3f} beats {sum(p['forced']-p['chosen'] > v for v in null)}")
    for lo_, hi_ in ((2009, 2014), (2015, 2019), (2020, 2023)):
        y = x.filter(c("season").is_between(lo_, hi_))
        q = i904_stat(y, draws=1)[0]
        R(f"  first season {lo_}-{hi_}: n {[int((y['group']==k).sum()) for k in ('same','forced','chosen')]}, r same {q['same']:+.2f}, forced {q['forced']:+.2f}, chosen {q['chosen']:+.2f}")
        R.season("I904", lo_, q["same"] - q["forced"], y.height, "same minus forced r, block starting")
    y = x.filter(c("oc_open") == c("oc_open_1"))
    q = i904_stat(y, draws=1)[0]
    R(f"  sensitivity, OC kept too: n {[int((y['group']==k).sum()) for k in ('same','forced','chosen')]}, r same {q['same']:+.2f}, forced {q['forced']:+.2f}, chosen {q['chosen']:+.2f}")


if __name__ == "__main__":
    mode = sys.argv[1]
    f = season_frame()
    a, b = i900_frame(f), i904_frame(f)
    R = Out(f"d14_qb_{mode}")
    (i900_power if mode == "power" else i900_run)(a, R)
    (i904_power if mode == "power" else i904_run)(b, R)
    R.save()
