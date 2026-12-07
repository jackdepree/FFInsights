"""N6: I226 (the league's drift in long walks) and I417 (rule changes as breaks beside it)."""

import numpy as np
import polars as pl
from n6_common import Out, c, full_view, history, interval

from pcf.baselines.crude.model import variant
from pcf.core.seal import seal
from pcf.experts.participation.common import SHARE
from pcf.experts.participation.features import INPUTS

seal()
out = Out("n6_drift")
BREAKS = (2018, 2021, 2023, 2024)  # 2015's falls before every saved walk


def walks():
    tgv = full_view({"team_game": ("pace",), "game": ("schedule", "result")}, first=2015)
    tg = tgv.table("team_game")
    for name, col in (("pace/plays_full", "plays"), ("pace/dropbacks_full", "dropbacks")):
        h = history(*name.split("/"))
        yield name, h.join(tg.select("game_id", "team", y=c(col).cast(pl.Float64)), on=["game_id", "team"])
    g = tgv.table("game")
    for name, y in (("elo/margin", c("home_score") - c("away_score")), ("elo/total", c("home_score") + c("away_score"))):
        h = history(*name.split("/"))
        yield name, h.join(g.select("game_id", y=y.cast(pl.Float64)), on="game_id")
    h = history("participation", "trees_week", "2abc96bcab5047f5b7d505416f538b0f")
    pg = full_view(INPUTS, first=2015).table("player_game")
    yield "participation/trees_week", h.join(pg.select("gsis_id", "game_id", y=SHARE), on=["gsis_id", "game_id"])
    for board in ("team", "passing", "rushing", "receiving"):
        expert = variant(board, "next", "lasso")()
        view = full_view(expert.inputs, first=2015)
        t = expert.target(view).select(*expert.keys(), "y")
        h = history("crude-forecaster", f"{board}_next_lasso")
        yield f"crude/{board}_next", h.join(t, on=expert.keys())


def corrections(means: dict[int, float], season: int) -> dict[str, float]:
    """What each rule adds to season `season`'s forecasts, from earlier seasons' signed misses."""
    past = sorted(s for s in means if s < season)
    if len(past) < 3:
        return {}
    x = np.array(past, float)
    m = np.array([means[s] for s in past])

    def fit(columns):
        design = np.column_stack(columns)
        beta = np.linalg.lstsq(design, m, rcond=None)[0]
        return beta

    one = np.ones_like(x)
    b = fit([one, x - season])  # the trend, centred on the season forecast
    res = {"trend": float(b[0]), "last3": float(m[-3:].mean())}
    for r in BREAKS:
        step = (x >= r).astype(float)
        if step.min() == step.max() or season <= r:
            res[f"break{r}"] = res["trend"]  # no data on both sides: the trend alone
            res[f"flat{r}"] = 0.0
            continue
        bb = fit([one, x - season, step])
        res[f"break{r}"] = float(bb[0] + bb[2])
        res[f"flat{r}"] = float(m[step == 1].mean())
    return res


for name, d in walks():
    d = d.drop_nulls(["y", "mean"]).filter(c("y").is_finite() & c("mean").is_finite())
    miss = (d["y"] - d["mean"]).to_numpy()
    season = d["season"].to_numpy()
    seasons = sorted(set(season.tolist()))
    means = {s: float(miss[season == s].mean()) for s in seasons}
    slope = np.polyfit(seasons, [means[s] for s in seasons], 1)[0]
    rng = np.random.default_rng(0)
    draws = []
    for _ in range(2000):
        p = rng.choice(seasons, len(seasons))
        if len(set(p.tolist())) > 1:
            draws.append(np.polyfit(p, [means[s] for s in p], 1)[0])
    lo, hi = np.quantile(draws, [0.05, 0.95])
    clear = lo > 0 or hi < 0
    out("")
    out(f"{name}: {d.height} rows {seasons[0]}-{seasons[-1]}")
    out("  signed miss by season (result minus forecast): " + ", ".join(f"{s}:{means[s]:+.3f}" for s in seasons))
    out(f"  slope {slope:+.4f} a season ({lo:+.4f} to {hi:+.4f}): {'CLEAR' if clear else 'not clear'}")
    add = {s: corrections(means, s) for s in seasons}
    tested = [s for s in seasons if add[s]]
    m = np.isin(season, tested)
    base = miss[m] ** 2
    ts = season[m]

    def gain(rule, against="none"):
        a = (miss[m] - np.array([add[s][rule] for s in ts])) ** 2
        b = base if against == "none" else (miss[m] - np.array([add[s][against] for s in ts])) ** 2
        mean, lo, hi = interval(b - a, ts)
        scale = 100 / b.mean()
        return mean * scale, lo * scale, hi * scale

    rules = ["trend", "last3"] + [f"{k}{r}" for r in BREAKS for k in ("flat", "break")]
    for rule in rules:
        g, a, b = gain(rule)
        line = f"  {rule:<10} vs no change {g:+.3f}% ({a:+.3f} to {b:+.3f})"
        if rule.startswith("break"):
            g2, a2, b2 = gain(rule, "trend")
            line += f"; vs trend {g2:+.3f}% ({a2:+.3f} to {b2:+.3f})"
        out(line)
        for s in tested:
            k = ts == s
            a_ = (miss[m][k] - add[s][rule]) ** 2
            out.seasons.append({"walk": name, "rule": rule, "season": s, "gain_pct": float(100 * (1 - a_.sum() / base[k].sum()))})
out.save()
