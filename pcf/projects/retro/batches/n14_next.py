# ruff: noqa: E501
"""N14 / I491, I492, I493: next season. Run from pcf/ -> n14_next.txt"""
from __future__ import annotations

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
from pcf.composites.player_opportunity import frame as F  # noqa: E402
from pcf.composites.player_opportunity import model as M  # noqa: E402
from pcf.composites.player_opportunity import season as S  # noqa: E402
from pcf.config import get_config  # noqa: E402
from pcf.validation import stabilize as st  # noqa: E402

c = pl.col
SEED = get_config().seed
LAST = 2024
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731
TEST, EARLY = list(range(2019, 2025)), [2016, 2017, 2018]
OUT: list[str] = []
CSV: list[dict] = []


def say(s=""):
    print(s, flush=True)
    OUT.append(s)


d = pl.read_parquet(F.cache_dir() / "rows_ros.parquet")
x = pl.read_parquet(F.cache_dir() / "next_frame.parquet")


def n1_feats(y):
    return [f"o1_{y}", f"o2_{y}", "has2", "yrs", "gp1"]


def k_mu(y: str, s: int) -> dict:
    """Per position: (mu, k) for targets (carries) a rostered game, from seasons before s."""
    g = d.filter(c("season") < s).with_columns(num=c(y).cast(pl.Float64), den=pl.lit(1.0))
    out = {}
    for pos in ("RB", "WR", "TE"):
        a = g.filter(c("pos") == pos)
        mu = float(a["num"].mean())
        sea = a.group_by("gsis_id", "season").agg(num=c("num").sum(), den=c("den").sum(), n_games=pl.len())
        sea = sea.with_columns(rate=c("num") / c("den"), x=c("num") / c("den") - mu)
        games = a.join(sea.select("gsis_id", "season", "rate", "n_games"), on=["gsis_id", "season"])
        out[pos] = (mu, st.k_of(*st.components(sea, games)))
    return out


def pulled_frame(part: pl.DataFrame, y: str, s: int, prev_n: pl.DataFrame):
    p = k_mu(y, s)
    mu = c("pos").replace_strict({k: v[0] for k, v in p.items()}, return_dtype=pl.Float64)
    k = c("pos").replace_strict({k: v[1] for k, v in p.items()}, return_dtype=pl.Float64)
    z = part.join(prev_n, on=["gsis_id", "season"], how="left").with_columns(rostered2=c("rostered2").fill_null(0))
    n1, n2 = c("rostered").cast(pl.Float64), c("rostered2").cast(pl.Float64)
    return z.with_columns(
        p1=mu + n1 / (n1 + k) * (c(f"o1_{y}") - mu),
        p2=pl.when(c("has2") == 1).then(mu + n2 / (n2 + k) * (c(f"o2_{y}") - mu)).otherwise(0.0),
        pooled=(n1 * c(f"o1_{y}") + n2 * c(f"o2_{y}") + k * mu) / (n1 + n2 + k),
    ), p


prev_n = S.season_table(d).select("gsis_id", season=c("season") + 2, rostered2="rostered")


def run(kind: str, test, train_from, extra=(), shuffle=(), seed=0, frame=x):
    out = None
    for y in ("targets", "carries"):
        parts = []
        for s in test:
            if kind == "n1":
                z, f = frame, n1_feats(y) + [e.format(y=y) for e in extra]
            else:
                z, _ = pulled_frame(frame, y, s, prev_n)
                f = ["p1", "p2", "has2", "yrs", "gp1"] if kind == "pulled" else ["pooled"]
            parts.append(S.walk(z, d, f"y_{y}", f, [s], train_from, shuffle=[e.format(y=y) for e in shuffle], seed=seed))
        w = pl.concat(parts, how="diagonal_relaxed").select("gsis_id", "season", "pos", "yrs", "team_season", f"y_{y}", pred="pred").rename({"pred": f"{y}_pred"})
        out = w if out is None else out.join(w.select("gsis_id", "season", f"{y}_pred", f"y_{y}"), on=S.KEYS)
    return out.with_columns(pred=c("targets_pred") + c("carries_pred"), y_opps=c("y_targets") + c("y_carries"))


def show(idea, label, a, b, seasons, tgt="opps"):
    col = "pred" if tgt == "opps" else f"{tgt}_pred"
    pa = a if tgt == "opps" else a.with_columns(pred=c(col))
    pb = b if tgt == "opps" else b.with_columns(pred=c(col))
    g, lo, hi, per = S.gain(pa, pb, f"y_{tgt}", c("season").is_in(seasons))
    say(f"  {label}, {tgt}, {seasons[0]}-{seasons[-1]}: {pct(g)} ({pct(lo)} to {pct(hi)}) " + " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in per.items()))
    CSV.extend({"idea": idea, "input": label, "target": tgt, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g} for s, v in per.items())
    return g


# ---------------- I491
say("== I491: last two seasons pulled to the position's mean by the stabilized k, against N1")
for y in ("targets", "carries"):
    p = k_mu(y, 2024)
    say("  k (games) before 2024, " + y + ": " + ", ".join(f"{k} {v[1]:.1f}" for k, v in p.items()))
for seasons, tf in ((TEST, 2017), (EARLY, 2015)):
    base = run("n1", seasons, tf)
    pu = run("pulled", seasons, tf)
    po = run("pooled", seasons, tf)
    for tgt in ("opps", "targets", "carries"):
        show("I491", "pulled, then N1's fit (primary)", pu, base, seasons, tgt)
    show("I491", "one pooled pulled rate and a slope (literal form)", po, base, seasons)

# ---------------- I492
say("\n== I492: head coach or offensive coordinator changed (his input team), beside N1")
co = pl.scan_parquet(get_config().zone("interim") / "coordinators" / "coordinators.parquet").filter(c("season") <= LAST).collect()
co = co.select("team", season=c("season").cast(pl.Int32), hc="hc_open", oc="oc_open")
ch = co.join(co.select("team", season=c("season") + 1, hc0="hc", oc0="oc"), on=["team", "season"])
ch = ch.select("team", "season", chg=((c("hc") != c("hc0")) | (c("oc") != c("oc0"))).cast(pl.Float64))
xc = x.with_columns(c("season").cast(pl.Int32)).join(ch, on=["team", "season"], how="left")
say(f"  rows with the flag known {1 - xc['chg'].null_count() / xc.height:.3f}; share changed {xc['chg'].mean():.3f}")
xc = xc.with_columns(c("chg").fill_null(0.0)).with_columns(chg_targets=c("chg") * c("o1_targets"), chg_carries=c("chg") * c("o1_carries"))
extra = ("chg", "chg_{y}")
dd = d
for seasons, tf in ((TEST, 2017), (EARLY, 2015)):
    base = run("n1", seasons, tf, frame=xc)
    ex = run("n1", seasons, tf, extra=extra, frame=xc)
    g_t = show("I492", "N1 + change", ex, base, seasons, "targets")
    show("I492", "N1 + change", ex, base, seasons, "opps")
    if seasons == TEST:
        vals = []
        for sd in range(1, 20):
            cp = run("n1", seasons, tf, extra=extra, shuffle=extra, seed=sd, frame=xc)
            vals.append(S.gain(cp.with_columns(pred=c("targets_pred")), base.with_columns(pred=c("targets_pred")), "y_targets", c("season").is_in(seasons))[0])
        say(f"  copies' best (19), targets: {pct(max(vals))}")

# ---------------- I493
say("\n== I493: draft capital for rookies' first season (every drafted RB, WR, TE; never played = 0), opportunities per team game")
dp = pl.scan_parquet(get_config().zone("raw") / "nflverse" / "draft_picks" / "draft_picks.parquet").filter(c("season").is_between(2013, LAST) & c("position").is_in(["RB", "FB", "WR", "TE"])).collect()
dp = dp.select("gsis_id", "season", "pick", "team", pos=c("position").replace({"FB": "RB"}))
first = S.season_table(d).select("gsis_id", "season", t="targets", cr="carries", g="g")
r = dp.join(first, on=["gsis_id", "season"], how="left").with_columns(
    y=((c("t") + c("cr")) / c("g")).fill_null(0.0),
    cap=1 - c("pick").clip(1, 300).cast(pl.Float64).log() / np.log(300),
    team_season=c("team") + c("season").cast(pl.String),
)
say(f"  rows {r.height}; with no opportunity row {r['t'].null_count()}; no gsis id {r['gsis_id'].null_count()}")


def rookie_walk(rows, test, model: bool):
    out = []
    for s in test:
        tr, te = rows.filter(c("season") < s), rows.filter(c("season") == s)
        for pos in ("RB", "WR", "TE"):
            a, e = tr.filter(c("pos") == pos), te.filter(c("pos") == pos)
            if model:
                b = M.ols(a.select("cap").to_numpy(), a["y"].to_numpy())
                pred = np.clip(M.predict(b, e.select("cap").to_numpy()), 0, None)
            else:
                pred = np.full(e.height, a["y"].mean())
            out.append(e.with_columns(pred=pl.Series(pred, dtype=pl.Float64)))
    return pl.concat(out).sort("season", "pick")


for seasons in (TEST, [2016, 2017, 2018]):
    m, b = rookie_walk(r, seasons, True), rookie_walk(r, seasons, False)
    assert (m["pick"] == b["pick"]).all()
    ea, eb = ((m["pred"] - m["y"]) ** 2).to_numpy(), ((b["pred"] - b["y"]) ** 2).to_numpy()
    g, lo, hi = M.gain(ea, eb, m["team_season"].to_numpy(), SEED)
    per = M.by_season(ea, eb, m["season"].to_numpy())
    say(f"  capital against the position's mean, {seasons[0]}-{seasons[-1]} (n {m.height}): {pct(g)} ({pct(lo)} to {pct(hi)}) " + " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in per.items()))
    CSV.extend({"idea": "I493", "input": "draft capital", "target": "opps", "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g} for s, v in per.items())
    for pos in ("RB", "WR", "TE"):
        k = (m["pos"] == pos).to_numpy()
        say(f"    {pos}: {pct(1 - ea[k].sum() / eb[k].sum())} (n {int(k.sum())}); mean forecast {m.filter(c('pos') == pos)['pred'].mean():.2f}, actual {m.filter(c('pos') == pos)['y'].mean():.2f}")
    if seasons == TEST:
        vals = []
        for sd in range(1, 20):
            cp = rookie_walk(M.shuffle_within(r, ["cap"], ["season", "pos"], sd), seasons, True)
            bb = rookie_walk(r.sort("season", "pick"), seasons, False)
            j = cp.select("season", "pick", "pred", "y").join(bb.select("season", "pick", b_="pred"), on=["season", "pick"])
            vals.append(1 - float(((j["pred"] - j["y"]) ** 2).sum() / ((j["b_"] - j["y"]) ** 2).sum()))
        say(f"  copies' best (19): {pct(max(vals))}")
        rg = S.range_walk(rookie_walk(r, list(range(2016, 2025)), True), "y", seasons)
        for pos in ("RB", "WR", "TE"):
            e = rg.filter(c("pos") == pos)
            say(f"    80% range coverage {pos}: {100 * float(((e['y'] >= e['q10']) & (e['y'] <= e['q90'])).mean()):.1f}%")
pl.DataFrame(CSV).write_csv("projects/retro/batches/n14_next_seasons.csv")
open("projects/retro/batches/n14_next.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")
