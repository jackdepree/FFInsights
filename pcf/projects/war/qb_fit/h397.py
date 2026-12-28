# ruff: noqa: E501
"""H397 (a quarterback fits when the offense asks for what he does well) and I1545 (his three skills alone).
Rules: RULES.md. `python h397.py` runs the planted checks only (no real link is computed); writes h397_plant.txt."""

from __future__ import annotations

import numpy as np
from common import (  # fmt: skip
    COPIES,
    SEED,
    Out,
    c,
    coaches,
    long_throws,
    pl,
    plays,
    throws,
    with_expected,
)
from h396 import plant_gain

SKILLS, ASKS = ["timing", "deep", "legs"], ["ask_timing", "ask_deep", "ask_legs"]


def z(v):
    return (v - v.mean()) / v.std()


def measures(d: pl.DataFrame, rng) -> dict:
    """Play-level values with their season's mean taken out."""
    t = throws(d)
    lt = long_throws(t, rng)
    deep = with_expected(t, (t["air_yards"] >= 15).to_numpy().astype(float), "deep_oe", rng)
    x = t.filter(c("air_yards") >= 15)
    x = x.with_columns(
        left=(c("pass_location") == "left").fill_null(False), right=(c("pass_location") == "right").fill_null(False)
    )  # fmt: skip
    comp = with_expected(
        x,
        x["complete_pass"].fill_null(0).to_numpy().astype(float),
        "comp_oe",
        rng,
        ("air_yards", "left", "right"),
    )
    out_long = lt.with_columns(v=c("short_oe") - c("short_oe").mean().over("season"))
    db = d.filter((c("qb_dropback") == 1) & c("passer").is_not_null())
    run = d.filter(c("designed") & ~c("sneak")).with_columns(q=c("rusher_player_id"))
    scr = db.with_columns(s=c("qb_scramble").fill_null(0).cast(pl.Float64))
    scr = scr.with_columns(v=c("s") - c("s").mean().over("season"))
    both = pl.concat(
        [db.select(q="passer", season="season", r=pl.lit(0.0)), run.select("q", "season", r=pl.lit(1.0))]
    ).with_columns(v=c("r") - c("r").mean().over("season"))  # fmt: skip
    pts = pl.concat(
        [
            run.select("q", "season", "epa"),
            db.filter(c("qb_scramble") == 1).select(q="passer", season="season", epa="epa"),
        ]
    )
    pts = pts.filter(c("epa").is_not_null()).with_columns(
        v=c("epa") - c("epa").mean().over("season")
    )
    qb_value = lambda f, col: f.select(q=col, season="season", v="v")  # noqa: E731
    return {
        "timing": (qb_value(out_long, "passer"), 50),
        "deep_share": (
            qb_value(
                deep.with_columns(v=c("deep_oe") - c("deep_oe").mean().over("season")), "passer"
            ),
            100,
        ),
        "deep_comp": (
            qb_value(
                comp.with_columns(v=c("comp_oe") - c("comp_oe").mean().over("season")), "passer"
            ),
            30,
        ),
        "scramble": (qb_value(scr, "passer"), 200),
        "designed": (both.select("q", "season", "v"), 200),
        "run_points": (pts.select("q", "season", "v"), 40),
        "throws": t,
        "deep_throws": deep,
    }


def rows_frame(d: pl.DataFrame, m: dict) -> pl.DataFrame:
    cal = coaches().with_columns(c("season").cast(pl.Int32)).select("team", "season", "caller")
    db = d.filter((c("qb_dropback") == 1) & c("passer").is_not_null())
    db = db.with_columns(v=c("epa") - c("epa").mean().over("season"))
    seas = db.group_by(q="passer", team="posteam", season="season").agg(n=pl.len(), y=c("v").mean())
    main = seas.sort(["q", "season", "n", "team"], descending=[False, False, True, False])
    main = (
        main.group_by("q", "season", maintain_order=True)
        .first()
        .join(cal, on=["team", "season"], how="left")
    )
    team_past = (
        db.group_by(team="posteam", season="season")
        .agg(team_past=c("v").mean())
        .with_columns(season=c("season") + 1)
    )

    # each game's main QB, so a caller's ask comes only from games the QB didn't run
    game_qb = (
        db.group_by("game_id", "posteam", "passer")
        .len()
        .sort(["len", "passer"], descending=[True, False])
    )
    game_qb = game_qb.group_by("game_id", "posteam", maintain_order=True).agg(
        game_qb=c("passer").first()
    )

    def withqb(f):
        return f.join(game_qb, on=["game_id", "posteam"], how="left").join(
            cal.rename({"team": "posteam"}), on=["posteam", "season"], how="left"
        )

    t = m["throws"]
    a_long = withqb(
        t.with_columns(
            v=c("long").cast(pl.Float64) - c("long").cast(pl.Float64).mean().over("season")
        )
    )
    a_deep = withqb(
        m["deep_throws"].with_columns(v=c("deep_oe") - c("deep_oe").mean().over("season"))
    )
    p = d.filter(~c("sneak"))
    a_legs = withqb(
        p.with_columns(
            v=c("designed").cast(pl.Float64) - c("designed").cast(pl.Float64).mean().over("season")
        )
    )

    rows = []
    for q, season, team, _, y, caller in (
        main.filter((c("n") >= 150) & (c("season") >= 2017))
        .sort("season", "q")
        .select("q", "season", "team", "n", "y", "caller")
        .iter_rows()
    ):
        earlier = main.filter((c("q") == q) & (c("season") < season)).sort("season")
        if earlier.height == 0 or caller is None:
            continue
        last = earlier.row(-1, named=True)
        if team == last["team"] and caller == last["caller"]:
            continue
        window = c("season").is_between(season - 3, season - 1)
        if t.filter((c("passer") == q) & window).height < 150:
            continue
        called = (
            cal.filter((c("caller") == caller) & (c("season") < season))["season"].unique().sort()
        )
        if called.len() == 0:
            continue
        use = (
            (c("caller") == caller)
            & c("season").is_in(called.tail(3).implode())
            & (c("game_qb") != q)
        )
        if (
            db.join(game_qb, on=["game_id", "posteam"])
            .join(cal.rename({"team": "posteam"}), on=["posteam", "season"])
            .filter(use)
            .height
            < 200
        ):
            continue
        row = {"q": q, "season": season, "team": team, "y": y}
        for k in ("timing", "deep_share", "deep_comp", "scramble", "designed", "run_points"):
            f, pull = m[k]
            mine = f.filter((c("q") == q) & window)["v"]
            row[k] = float(mine.sum()) / (mine.len() + pull)
        for k, f in (("ask_timing", a_long), ("ask_deep", a_deep), ("ask_legs", a_legs)):
            row[k] = f.filter(use)["v"].mean()
        past = seas.filter((c("q") == q) & window)
        row["prior"] = float((past["n"] * past["y"]).sum()) / (past["n"].sum() + 200)
        tp = team_past.filter((c("team") == team) & (c("season") == season))
        row["team_past"] = tp["team_past"][0] if tp.height else 0.0
        rows.append(row)
    x = pl.DataFrame(rows)
    sk = {
        k: z(x[k].to_numpy())
        for k in ("timing", "deep_share", "deep_comp", "scramble", "designed", "run_points")
    }
    return x.with_columns(
        timing=pl.Series(-sk["timing"]),
        deep=pl.Series((sk["deep_share"] + sk["deep_comp"]) / 2),
        legs=pl.Series((sk["scramble"] + sk["designed"] + sk["run_points"]) / 3),
    )


def design(x: pl.DataFrame, asks: np.ndarray | None = None):
    """The model without fit, and the fit score (standard deviations)."""
    s = np.column_stack([z(x[k].to_numpy()) for k in SKILLS])
    a = asks if asks is not None else np.column_stack([z(x[k].to_numpy()) for k in ASKS])
    base = np.column_stack(
        [np.ones(x.height), x["prior"].to_numpy(), x["team_past"].to_numpy(), s, a]
    )
    return base, z((s * a).sum(1))


def coef(y, base, fit) -> float:
    return float(np.linalg.lstsq(np.column_stack([base, fit]), y, rcond=None)[0][-1])


def plant_fit(x: pl.DataFrame, size: float, runs: int, g) -> tuple[float, float]:
    base, fit = design(x)
    y, season, q = x["y"].to_numpy(), x["season"].to_numpy(), x["q"].to_numpy()
    asks = base[:, -3:].copy()
    by_season = [np.flatnonzero(season == s) for s in np.unique(season)]
    _, inv = np.unique(q, return_inverse=True)
    qrows = [np.flatnonzero(inv == i) for i in range(inv.max() + 1)]
    fitted = base @ np.linalg.lstsq(base, y, rcond=None)[0]
    res = y - fitted
    held, est = 0, []
    for _ in range(runs):
        noise = res.copy()
        for j in by_season:
            noise[j] = res[g.permutation(j)] - res[j].mean()
        fake = fitted + noise + size * fit
        real = coef(fake, base, fit)
        est.append(real)
        boot = []
        for _ in range(500):
            i = np.concatenate([qrows[j] for j in g.integers(0, len(qrows), len(qrows))])
            boot.append(coef(fake[i], base[i], fit[i]))
        if np.quantile(boot, 0.05) <= 0:
            continue
        ok = True
        for _ in range(COPIES):
            shuffled = asks.copy()
            for j in by_season:
                shuffled[j] = asks[g.permutation(j)]
            if coef(fake, *design(x, shuffled)) >= real:
                ok = False
                break
        held += ok
    return held / runs, float(np.mean(est))


def main() -> None:
    d = plays()
    m = measures(d, np.random.default_rng(SEED + 397))
    x = rows_frame(d, m)
    out = Out("h397_plant")
    season, q, y = x["season"].to_numpy(), x["q"].to_numpy(), x["y"].to_numpy()
    out(
        f"rows: {x.height} QB-seasons with a new team or play caller, {x['q'].n_unique()} quarterbacks, 2017-2024; spread of points a dropback {y.std():.3f}"
    )
    out(
        "\n== H397, planted points a dropback for one standard deviation of fit -> how often the rule passes"
    )
    for size in (0.0, 0.01, 0.02, 0.03, 0.04, 0.05):
        g = np.random.default_rng(SEED + 397 + int(1000 * size))
        share, est = plant_fit(x, size, 500, g)
        out(f"  {size:+.3f}: {100 * share:.0f}% of 500 (mean measured {est:+.4f})")
    base = np.column_stack([np.ones(x.height), x["prior"].to_numpy()])
    out(
        f"\n== I1545, planted less squared error from the three skills -> how often the rule passes ({int((season >= 2019).sum())} rows scored, 2019-2024)"
    )
    for size in (0.0, 0.004, 0.02, 0.04, 0.08, 0.16):
        g = np.random.default_rng(SEED + 1545 + int(1000 * size))
        share, mean = plant_gain(y, base, x.select(SKILLS).to_numpy(), season, q, size, 300, g)
        out(
            f"  {100 * size:.1f}%: passes {100 * share:.0f}% of 300 (mean gain measured {100 * mean:+.2f}%)"
        )
    out.save()


if __name__ == "__main__":
    main()
