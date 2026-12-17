# ruff: noqa: E501, I001, B905, E731
"""Night batch D11, I738: guaranteed money left and next season's snaps (design and pass rule: D11_bets.md)."""

from __future__ import annotations

import numpy as np
import polars as pl

from d11_common import COPIES, DRAWS, LAST, SEED, Out, c, table

FIRST = 2016
TESTS = range(2018, LAST + 1)
POS = {"QB": "QB", "RB": "RB", "FB": "RB", "HB": "RB", "WR": "WR", "TE": "TE", "T": "OL", "G": "OL", "C": "OL", "OT": "OL", "OG": "OL", "OL": "OL",
       "DE": "DL", "DT": "DL", "NT": "DL", "DL": "DL", "OLB": "LB", "ILB": "LB", "MLB": "LB", "LB": "LB", "CB": "DB", "DB": "DB", "FS": "DB", "SS": "DB", "S": "DB"}  # fmt: skip
SEASONS = range(2015, LAST + 1)


def seasons_of() -> tuple[pl.DataFrame, pl.DataFrame]:
    """Per player-season: share of each side's snaps over all his team's regular-season games, position, birth date, rookie year."""
    parts, who = [], []
    for s in SEASONS:
        t = table("player_game", [s], {"player_game": ("roster", "snaps")}).filter(
            c("season").cast(pl.Int32) == s
        )
        t = t.filter(
            c("game_id").str.split("_").list.get(1).cast(pl.Int32) <= (17 if s <= 2020 else 18)
        )
        n = 16 if s <= 2020 else 17
        parts.append(
            t.group_by("gsis_id")
            .agg(
                off=c("offense_pct").fill_null(0).sum() / n,
                dfn=c("defense_pct").fill_null(0).sum() / n,
            )
            .with_columns(season=pl.lit(s, pl.Int32))
        )
        who.append(
            t.select("gsis_id", "position", "birth_date", "rookie_year").with_columns(
                season=pl.lit(s, pl.Int32)
            )
        )
    sh, wh = pl.concat(parts), pl.concat(who)
    wh = wh.group_by("gsis_id").agg(
        position=c("position").drop_nulls().mode().sort().first(), birth_date=c("birth_date").drop_nulls().first(), rookie_year=c("rookie_year").drop_nulls().min(), first=c("season").min()
    )  # fmt: skip
    return sh, wh


def contracts() -> pl.DataFrame:
    v = table("contract", range(1990, LAST + 1), {"contract": ("signed",)})
    return v.select(
        "gsis_id",
        signed=c("season").cast(pl.Int32),
        years=c("years").fill_null(1).clip(1, 12),
        apy=c("apy").fill_null(0),
        guaranteed=c("guaranteed").fill_null(0),
        value=c("value").fill_null(0),
    )


def build(sh: pl.DataFrame, wh: pl.DataFrame, ct: pl.DataFrame, lag: int) -> pl.DataFrame:
    """One row per veteran and season S with a contract signed <= S - lag that still covers S."""
    prev = sh.filter(c("off") + c("dfn") > 0).with_columns(
        side=pl.when(c("off") >= c("dfn")).then(pl.lit("off")).otherwise(pl.lit("dfn"))
    )
    prev = prev.with_columns(
        last=pl.when(c("side") == "off").then(c("off")).otherwise(c("dfn")), season=c("season") + 1
    ).filter((c("season") >= FIRST) & (c("season") <= LAST))
    d = prev.select("gsis_id", "season", "side", "last")
    j = d.join(ct, on="gsis_id").filter(
        (c("signed") <= c("season") - lag) & (c("signed") + c("years") > c("season"))
    )
    j = (
        j.sort("signed", "value", descending=True)
        .group_by("gsis_id", "season", maintain_order=True)
        .first()
    )
    now = sh.select("gsis_id", "season", now_off="off", now_dfn="dfn")
    j = j.join(now, on=["gsis_id", "season"], how="left").with_columns(
        y=pl.when(c("side") == "off").then(c("now_off")).otherwise(c("now_dfn")).fill_null(0.0)
    )
    j = j.join(wh, on="gsis_id").with_columns(
        pos=c("position").replace_strict(POS, default=None),
        age=(pl.date(c("season"), 9, 1) - c("birth_date").cast(pl.Date)).dt.total_days() / 365.25,
        exp=c("season") - pl.min_horizontal(c("rookie_year").cast(pl.Int32), c("first")),
        left=c("guaranteed") * (c("years") - (c("season") - c("signed"))) / c("years"),
    )  # fmt: skip
    j = j.filter(c("pos").is_not_null() & c("age").is_not_null() & (c("exp") >= 1))
    z = lambda k: (
        (
            (c(k).log1p() - c(k).log1p().mean().over("pos", "season"))
            / c(k).log1p().std().over("pos", "season")
        )
        .fill_nan(0.0)
        .fill_null(0.0)
    )  # noqa: E731
    j = j.with_columns(g=z("left"), a=z("apy"))
    return j.sort("season", "gsis_id")


def design(d: pl.DataFrame, extra: list[str]) -> np.ndarray:
    pos = d["pos"].to_numpy()
    cols = [
        d["last"].to_numpy(),
        d["age"].to_numpy(),
        d["age"].to_numpy() ** 2,
        d["exp"].to_numpy().astype(float),
    ]
    cols += [(pos == p).astype(float) for p in ("RB", "WR", "TE", "OL", "DL", "LB", "DB")]
    cols += [d[k].to_numpy().astype(float) for k in extra]
    return np.column_stack(cols)


def walk_ridge(X: np.ndarray, y: np.ndarray, season: np.ndarray) -> np.ndarray:
    out = np.full(len(y), np.nan)
    for t in TESTS:
        tr, te = season < t, season == t
        mu, sd = X[tr].mean(0), X[tr].std(0)
        sd = np.where(sd > 0, sd, 1)
        A, B = (X[tr] - mu) / sd, (X[te] - mu) / sd
        beta = np.linalg.solve(A.T @ A + np.eye(A.shape[1]), A.T @ (y[tr] - y[tr].mean()))
        out[te] = y[tr].mean() + B @ beta
    return out


def gain(se0: np.ndarray, se1: np.ndarray, who: np.ndarray) -> tuple[float, float, float]:
    u, inv = np.unique(who, return_inverse=True)
    a, b = np.bincount(inv, se0), np.bincount(inv, se1)
    w = np.random.default_rng(SEED).multinomial(len(u), np.full(len(u), 1 / len(u)), size=DRAWS)
    g = 100 * (1 - (w @ b) / (w @ a))
    return (
        float(100 * (1 - b.sum() / a.sum())),
        float(np.quantile(g, 0.05)),
        float(np.quantile(g, 0.95)),
    )


def shuffle(d: pl.DataFrame, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    g = d["g"].to_numpy().copy()
    key = (d["season"].cast(pl.Utf8) + d["pos"]).to_numpy()
    for k in np.unique(key):
        i = np.flatnonzero(key == k)
        g[i] = g[rng.permutation(i)]
    return g


def test(
    out: Out,
    label: str,
    d: pl.DataFrame,
    base_extra: list[str],
    copies: bool = True,
    tag: str | None = None,
) -> dict:
    y, season, who = d["y"].to_numpy(), d["season"].to_numpy(), d["gsis_id"].to_numpy()
    B = design(d, base_extra)
    pb = walk_ridge(B, y, season)
    pn = walk_ridge(np.column_stack([B, d["g"].to_numpy()]), y, season)
    ok = np.isfinite(pb)
    sb, sn = (y - pb) ** 2, (y - pn) ** 2
    g = gain(sb[ok], sn[ok], who[ok])
    out(
        f"  {label}: {ok.sum()} scored rows ({d.height} in all), gain {g[0]:+.2f}% (90% {g[1]:+.2f} to {g[2]:+.2f}) of the squared error"
    )
    by = {int(s): float(100 * (1 - sn[season == s].sum() / sb[season == s].sum())) for s in TESTS}
    out("      by season: " + " ".join(f"{s % 100:02d}:{v:+.2f}" for s, v in by.items()))
    if tag:
        out.season(tag, by)
    best = -np.inf
    if copies:
        for k in range(COPIES):
            q = walk_ridge(np.column_stack([B, shuffle(d, SEED + k)]), y, season)
            best = max(best, 100 * (1 - np.sum((y[ok] - q[ok]) ** 2) / sb[ok].sum()))
        out(f"      19 shuffled copies: best {best:+.2f}%")
    clear = g[1] > 0 and (not copies or g[0] > best)
    if copies:
        out(f"      clear (interval above 0 and above all copies): {'YES' if clear else 'no'}")
    return {"gain": g, "clear": clear}


def slope(d: pl.DataFrame, extra: list[str]) -> float:
    X = np.column_stack([np.ones(d.height), design(d, extra), d["g"].to_numpy()])
    return float(np.linalg.lstsq(X, d["y"].to_numpy(), rcond=None)[0][-1])


def rd(out: Out):
    out(
        "\nCAUSAL: the round 1 / round 2 boundary (picks 22-43, classes 2012-2021, years 2 and 3; the 2012 season has no snap shares, so the 2011 class is left out)"
    )
    dp = (
        table("draft_pick", range(2012, 2022), {"draft_pick": ("pick",)})
        .select("gsis_id", "pick", "round", cls=c("season").cast(pl.Int32), pos=c("position"))
        .filter(c("pick").is_between(22, 43))
    )
    snaps = []
    for s in range(2013, LAST + 1):
        t = table("player_game", [s], {"player_game": ("roster", "snaps")}).filter(
            c("season").cast(pl.Int32) == s
        )
        t = t.filter(
            c("game_id").str.split("_").list.get(1).cast(pl.Int32) <= (17 if s <= 2020 else 18)
        )
        n = 16 if s <= 2020 else 17
        snaps.append(
            t.group_by("gsis_id")
            .agg(
                share=pl.max_horizontal(
                    c("offense_pct").fill_null(0).sum(), c("defense_pct").fill_null(0).sum()
                )
                / n
            )
            .with_columns(season=pl.lit(s, pl.Int32))
        )
    snaps = pl.concat(snaps)
    rows = []
    for k in (1, 2):
        rows.append(
            dp.filter(c("gsis_id").is_not_null())
            .with_columns(season=c("cls") + k)
            .join(snaps, on=["gsis_id", "season"], how="left")
            .with_columns(c("share").fill_null(0))
        )
    r = pl.concat(rows).group_by("gsis_id", "pick").agg(y=c("share").mean()).sort("gsis_id")
    y, pick = r["y"].to_numpy(), r["pick"].to_numpy().astype(float)
    X = np.column_stack([np.ones(len(y)), pick - 32.5, (pick <= 32).astype(float)])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    rng = np.random.default_rng(SEED)
    bs = []
    for _ in range(DRAWS):
        i = rng.integers(0, len(y), len(y))
        bs.append(np.linalg.lstsq(X[i], y[i], rcond=None)[0][2])
    lo, hi = np.quantile(bs, [0.05, 0.95])
    out(
        f"  players {len(y)}; round 1 jump in snap share {100 * b[2]:+.1f} points (90% {100 * lo:+.1f} to {100 * hi:+.1f}); slope {100 * b[1]:+.2f} a pick"
    )
    raw = 100 * (y[pick <= 32].mean() - y[pick > 32].mean())
    out(f"  plain difference of the two groups' means: {raw:+.1f} points")
    m = (pick >= 27) & (pick <= 38)
    bm = np.linalg.lstsq(X[m], y[m], rcond=None)[0]
    out(f"  narrower window (picks 27-38, {m.sum()} players): jump {100 * bm[2]:+.1f} points")
    out(f"  smallest jump it could see (half the interval): about {100 * (hi - lo) / 2:.0f} points")


def main() -> None:
    out = Out("d11_i738")
    sh, wh = seasons_of()
    ct = contracts()
    frames = {}
    for lag, name in ((0, "as written (signed <= S)"), (1, "strict (signed <= S-1)")):
        d = build(sh, wh, ct, lag)
        frames[lag] = d
        out(
            f"\n{name}: {d.height} veteran-seasons, mean next share {d['y'].mean():.3f}; guaranteed left above 0 in {(d['left'] > 0).mean():.0%}"
        )
        tag = "as written" if lag == 0 else "strict"
        r = test(out, "beside last share, age, years, position", d, [], tag=tag)
        a = test(
            out,
            "beside those and average per year (the obvious input)",
            d,
            ["a"],
            tag=tag + " +apy",
        )
        out(
            f"  in-sample slope, share points per sd of guaranteed left: {100 * slope(d, []):+.2f} alone, {100 * slope(d, ['a']):+.2f} beside average per year"
        )
        test(
            out,
            "for scale: average per year alone beside the base (not guarantees)",
            d.with_columns(g=c("a")),
            [],
            copies=False,
        )
        frames[(lag, "r")] = (r, a)
    main_pass, strict = frames[(0, "r")][0]["clear"], frames[(1, "r")][0]["clear"]
    out(
        f"\nPASS RULE as written: {'YES' if main_pass else 'no'}; strict: {'YES' if strict else 'no'}; beside pay (as written / strict): "
        f"{'YES' if frames[(0, 'r')][1]['clear'] else 'no'} / {'YES' if frames[(1, 'r')][1]['clear'] else 'no'}"
    )

    out(
        "\nADDED AFTER THE FIRST RUN (not in the bets): draft pick as the obvious input too (a rookie deal's guarantee is its pick)"
    )
    picks = (
        table("draft_pick", range(1980, LAST + 1), {"draft_pick": ("pick",)})
        .filter(c("gsis_id").is_not_null())
        .group_by("gsis_id")
        .agg(pick=c("pick").min())
    )
    for lag, name in ((0, "as written"), (1, "strict")):
        e = (
            frames[lag]
            .join(picks, on="gsis_id", how="left")
            .with_columns(
                logpick=c("pick").fill_null(300).log(),
                undrafted=c("pick").is_null().cast(pl.Float64),
            )
            .sort("season", "gsis_id")
        )
        test(
            out,
            f"{name}: beside pay and draft pick",
            e,
            ["a", "logpick", "undrafted"],
            tag=name + " +apy+pick",
        )
        out(
            f"  in-sample slope beside pay and pick: {100 * slope(e, ['a', 'logpick', 'undrafted']):+.2f} share points per sd"
        )
        sec = e.filter(c("signed") > pl.coalesce(c("rookie_year").cast(pl.Int32), c("first")))
        test(
            out,
            f"{name}: second contracts, beside pay and pick",
            sec,
            ["a", "logpick", "undrafted"],
            tag=name + " second",
        )

    out(
        "\nADDED (not in the bets): the deal's age too (years left and seasons since signing), since 'money left' carries both"
    )
    for lag, name in ((0, "as written"), (1, "strict")):
        e = frames[lag].join(picks, on="gsis_id", how="left").with_columns(
            logpick=c("pick").fill_null(300).log(), undrafted=c("pick").is_null().cast(pl.Float64),
            yleft=(c("signed") + c("years") - c("season")).cast(pl.Float64), since=(c("season") - c("signed")).cast(pl.Float64),
        ).sort("season", "gsis_id")  # fmt: skip
        ctl = ["a", "logpick", "undrafted", "yleft", "since"]
        test(
            out, f"{name}: beside pay, pick and the deal's age", e, ctl, tag=name + " +age of deal"
        )
        out(f"  in-sample slope: {100 * slope(e, ctl):+.2f} share points per sd")
        sec = e.filter(c("signed") > pl.coalesce(c("rookie_year").cast(pl.Int32), c("first")))
        test(out, f"{name}: second contracts, the same", sec, ctl, copies=False)

    # veterans on a second deal or later (rookie deals are formulaic)
    d = frames[1]
    second = d.filter(c("signed") > pl.coalesce(c("rookie_year").cast(pl.Int32), c("first")))
    out("\nSECOND CONTRACTS ONLY (strict)")
    test(out, "beside last share, age, years, position", second, [], copies=False)
    test(out, "beside those and average per year", second, ["a"], copies=False)

    out(
        "\nPLANTED (W37): guarantees shuffled within position and season, then an effect worth about 1.5%"
    )
    d = frames[0]
    y, season, who = d["y"].to_numpy(), d["season"].to_numpy(), d["gsis_id"].to_numpy()
    B = design(d, [])
    pb = walk_ridge(B, y, season)
    ok = np.isfinite(pb)
    mse = float(np.mean((y[ok] - pb[ok]) ** 2))
    fake = shuffle(d, SEED + 100)
    for size, label in ((float(np.sqrt(0.015 * mse)), "planted +1.5%"), (0.0, "planted nothing")):
        yy = y + size * fake
        p0, p1 = walk_ridge(B, yy, season), walk_ridge(np.column_stack([B, fake]), yy, season)
        g = gain(((yy - p0) ** 2)[ok], ((yy - p1) ** 2)[ok], who[ok])
        out(f"  {label}: found {g[0]:+.2f}% (90% {g[1]:+.2f} to {g[2]:+.2f})")

    out(
        "\nPLANTED, the second-contract null (strict; pay, pick and the deal's age as controls), effect worth about 0.5%"
    )
    e = frames[1].join(picks, on="gsis_id", how="left").with_columns(
        logpick=c("pick").fill_null(300).log(), undrafted=c("pick").is_null().cast(pl.Float64),
        yleft=(c("signed") + c("years") - c("season")).cast(pl.Float64), since=(c("season") - c("signed")).cast(pl.Float64),
    ).sort("season", "gsis_id")  # fmt: skip
    sec = e.filter(c("signed") > pl.coalesce(c("rookie_year").cast(pl.Int32), c("first")))
    y, season, who = sec["y"].to_numpy(), sec["season"].to_numpy(), sec["gsis_id"].to_numpy()
    B = design(sec, ["a", "logpick", "undrafted", "yleft", "since"])
    pb = walk_ridge(B, y, season)
    ok = np.isfinite(pb)
    mse = float(np.mean((y[ok] - pb[ok]) ** 2))
    fake = shuffle(sec, SEED + 101)
    for size, label in ((float(np.sqrt(0.005 * mse)), "planted +0.5%"), (0.0, "planted nothing")):
        yy = y + size * fake
        p0, p1 = walk_ridge(B, yy, season), walk_ridge(np.column_stack([B, fake]), yy, season)
        g = gain(((yy - p0) ** 2)[ok], ((yy - p1) ** 2)[ok], who[ok])
        out(f"  {label}: found {g[0]:+.2f}% (90% {g[1]:+.2f} to {g[2]:+.2f})")

    rd(out)
    out.save()


if __name__ == "__main__":
    main()
