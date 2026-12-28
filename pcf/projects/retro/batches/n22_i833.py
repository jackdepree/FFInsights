# ruff: noqa: E501, I001
"""N22, I833: a contract prior for thin histories, in each group's own units. N22_bets.md.

Reads WAR version 7's saved history (pinned in registry.yaml) and the contract table. Changes nothing in experts/war.

Run from pcf/:  python projects/retro/batches/n22_i833.py power|score
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402
from types import SimpleNamespace  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402
import yaml  # noqa: E402

from pcf.config import get_config  # noqa: E402
from pcf.experts.war import data as WD  # noqa: E402
from pcf.experts.war import priors as PR  # noqa: E402

c = pl.col
HERE = Path(__file__).parent
TESTS, EARLIER = (
    (2019, 2020, 2021, 2022, 2023),
    (2018,),
)  # the season the rating is from; the forecast is the next
THIN, MIN_NEXT, MIN_ROWS, COPIES, DRAWS, SIMS, SEED = 0.5, 100, 30, 19, 2000, 300, 20261227
mode = sys.argv[1]
lines: list[str] = []


def out(*a):
    line = " ".join(str(x) for x in a)
    lines.append(line)
    print(line, flush=True)


reg = yaml.safe_load(Path("projects/registry.yaml").read_text(encoding="utf-8"))
run = next(p for p in reg["projects"] if p["id"] == "war")["history_runs"][7]
h = pl.read_parquet(get_config().zone("outputs") / "war" / run / "history.parquet").filter(
    c("season") <= 2024
)
h = h.rename({"gsis_id": "pid"}).with_columns(
    cr=c("rate") - c("rate").mean().over("season", "group"), grade=c("grade").fill_null(0)
)
gap = float((h["mean"] - h["grade"] * h["cr"]).abs().max())
pos = (
    h.select(gsis_id="pid", grp="group")
    .unique("gsis_id", keep="first", maintain_order=True)
    .with_columns(grp_any=c("grp"))
)
con = (
    WD._view(None)
    .table("contract")
    .select("gsis_id", "season", "apy", "known_at")
    .drop_nulls("gsis_id")
)
ct = PR.contract_prior(SimpleNamespace(positions=pos, contracts=con), range(2018, 2026)).unique(
    ["pid", "side", "season"]
)
h = h.join(ct.select("pid", "side", "season", pct="x"), on=["pid", "side", "season"], how="left")
nxt = h.select("pid", "side", season=c("season") - 1, y="cr", plays_next="plays")
d = (
    h.join(nxt, on=["pid", "side", "season"])
    .filter((c("plays_next") >= MIN_NEXT) & (c("grade") < THIN))
    .sort("season", "group", "pid", "side")
)
has = d["pct"].is_not_null().to_numpy()
season, grp, grade = d["season"].to_numpy(), d["group"].to_numpy(), d["grade"].to_numpy()
cr, pct = d["cr"].to_numpy(), d["pct"].fill_null(0.0).to_numpy()
_, who = np.unique(d["pid"].to_numpy(), return_inverse=True)
w, plain = 1 - grade, grade * cr
groups = sorted(set(grp))
cells = [np.where((season == s) & (grp == g))[0] for s in sorted(set(season)) for g in groups]
out(f"WAR version 7 (run {run}); its saved forecast is grade x centred rate to within {gap:.2e}")
out(
    f"thin histories (grade under {THIN}) with {MIN_NEXT}+ plays next season: {d.height} player-seasons {season.min()}-{season.max()}; with a contract {100 * has.mean():.0f}%"
)


def fit(y: np.ndarray, x: np.ndarray, years) -> dict[str, np.ndarray]:
    """Forecasts for rows in `years`; a and b by group on thin pairs from earlier seasons only."""
    f = {k: plain.copy() for k in ("plain", "intercept", "contract", "shift")}
    for s in years:
        sd = np.ones(len(y))
        use = []
        for g in groups:
            past, now = (season < s) & (grp == g), (season == s) & (grp == g)
            if past.sum() < MIN_ROWS:
                continue
            r = y[past] - plain[past]
            f["intercept"][now] = plain[now] + w[now] * float(w[past] @ r / (w[past] @ w[past]))
            sd[past | now] = y[past].std()
            use.append(g)
        # one contract slope for every group, in spread units, fit beside a shift per group. The forecast
        # keeps only the slope, around the group's own earlier average contract: the group mean, tilted
        past = (season < s) & np.isin(grp, use)
        X = np.column_stack([*(w * (grp == g) for g in use), w * x])
        b = np.linalg.lstsq(X[past], ((y - plain) / sd)[past], rcond=None)[0]
        for g in use:
            now = (season == s) & (grp == g)
            tilt = w[now] * sd[now] * b[-1] * (x[now] - x[past & (grp == g)].mean())
            f["contract"][now] = plain[now] + tilt
            f["shift"][now] = plain[now] + sd[now] * (X[now] @ b)
    return f


def spread(y: np.ndarray, years) -> np.ndarray:
    """Each row's group spread: the sd of next season's centred rate among earlier thin pairs of its group."""
    sd = np.full(len(y), np.nan)
    for s in years:
        for g in groups:
            past = (season < s) & (grp == g)
            if past.sum() >= 2:
                sd[(season == s) & (grp == g)] = y[past].std()
    return sd


def errors(y, x, years):
    f = fit(y, x, years)
    sd = spread(y, years)
    m = np.isin(season, years) & np.isfinite(sd) & (sd > 0)
    return {k: np.where(m, ((y - v) / np.where(m, sd, 1)) ** 2, 0.0) for k, v in f.items()}, m


def gains(se, m, base: str, picks) -> tuple[float, float, float]:
    a = np.bincount(who[m], se["contract"][m], minlength=who.max() + 1)
    b = np.bincount(who[m], se[base][m], minlength=who.max() + 1)
    keep = np.bincount(who[m], minlength=who.max() + 1) > 0
    a, b = a[keep], b[keep]
    i = picks.integers(0, len(a), (DRAWS, len(a)))
    g = 1 - a[i].sum(1) / b[i].sum(1)
    return float(1 - a.sum() / b.sum()), float(np.quantile(g, 0.05)), float(np.quantile(g, 0.95))


def shuffled(rng) -> np.ndarray:
    x = pct.copy()
    for i in cells:
        x[i] = x[rng.permutation(i)]
    return x


def judge(y, years, copies, seed=SEED) -> dict:
    se, m = errors(y, pct, years)
    r = {base: gains(se, m, base, np.random.default_rng(seed)) for base in ("plain", "intercept")}
    best = {base: -9.0 for base in r}
    for x in copies:
        s2, _ = errors(y, x, years)
        for base in r:
            best[base] = max(best[base], 1 - s2["contract"][m].sum() / se[base][m].sum())
    ok = {base: r[base][1] > 0 and r[base][0] > best[base] for base in r}
    return {"r": r, "best": best, "ok": ok, "se": se, "m": m}


rng = np.random.default_rng(SEED)
copies = [shuffled(rng) for _ in range(COPIES)]
y = d["y"].to_numpy()

if mode == "power":
    # the outcome's group mean stays; what is left is shuffled within season and group, then the effect is planted
    level = np.zeros(len(y))
    for g in groups:
        i = grp == g
        level[i] = w[i] @ (y[i] - plain[i]) / (w[i] @ w[i])
    rest = y - plain - w * level
    sdg = np.array([y[grp == g].std() for g in grp])
    x = pct.copy()
    for g in groups:
        i = grp == g
        x[i] -= x[i].mean()
    shape = w * x * sdg
    test = np.isin(season, TESTS)
    unit = np.sum((shape / sdg)[test] ** 2) / np.sum((rest / sdg)[test] ** 2)
    for target in (0.0, 0.005, 0.02):
        k = np.sqrt(target / unit)
        got = 0
        seen = []
        for _ in range(SIMS):
            e = rest.copy()
            for i in cells:
                e[i] = e[rng.permutation(i)]
            r = judge(plain + w * level + k * shape + e, TESTS, copies)
            got += r["ok"]["plain"]
            seen.append(r["r"]["plain"][0])
        out(
            f"  planted {100 * target:.1f}% lower error from the contract: mean gain over the group mean {100 * np.mean(seen):+.2f}%; passes {100 * got / SIMS:.0f}% of {SIMS} draws"
        )
else:
    for label, years in (
        ("forecast seasons 2020-2024", TESTS),
        ("earlier: forecast season 2019", EARLIER),
    ):
        r = judge(y, years, copies)
        out(f"\n{label}: {r['m'].sum()} player-seasons")
        for base, name in (
            ("plain", "group mean"),
            ("intercept", "a fitted shift, no contract (not in the rule)"),
        ):
            g = r["r"][base]
            out(
                f"  against {name}: {100 * g[0]:+.2f}% lower scaled squared error (90% {100 * g[1]:+.2f} to {100 * g[2]:+.2f}); best copy {100 * r['best'][base]:+.2f}%; pass {r['ok'][base]}"
            )
        both = gains(
            {"contract": r["se"]["shift"], "plain": r["se"]["plain"]},
            r["m"],
            "plain",
            np.random.default_rng(SEED),
        )
        out(
            f"  (shift and tilt together, F746's form, against group mean: {100 * both[0]:+.2f}%, 90% {100 * both[1]:+.2f} to {100 * both[2]:+.2f})"
        )
        ic = 1 - r["se"]["intercept"][r["m"]].sum() / r["se"]["plain"][r["m"]].sum()
        out(f"  (the fitted shift alone against the group mean: {100 * ic:+.2f}%)")
        for s in years:
            i = (season == s) & r["m"]
            out(
                f"    {s + 1}: against group mean {100 * (1 - r['se']['contract'][i].sum() / r['se']['plain'][i].sum()):+.2f}%, against shift {100 * (1 - r['se']['contract'][i].sum() / r['se']['intercept'][i].sum()):+.2f}% ({i.sum()})"
            )
        if years == TESTS:
            out(
                "  by group, against group mean / against shift: "
                + ", ".join(
                    f"{g} {100 * (1 - r['se']['contract'][i].sum() / r['se']['plain'][i].sum()):+.1f}%/{100 * (1 - r['se']['contract'][i].sum() / r['se']['intercept'][i].sum()):+.1f}% ({i.sum()})"
                    for g in groups
                    if (i := (grp == g) & r["m"]).sum()
                )
            )
(HERE / f"n22_i833_{mode}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
