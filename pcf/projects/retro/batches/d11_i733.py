# ruff: noqa: E501, I001, B905
"""Night batch D11, I733: does the defense choose away from the matchup? (design and pass rule: D11_bets.md)."""

from __future__ import annotations

import numpy as np
import polars as pl

from d11_common import (
    COPIES,
    LAST,
    SEED,
    Out,
    Partial,
    c,
    codes,
    dummies,
    f_ci,
    history,
    table,
    z_in,
)
from pcf.data.clean import personnel as PERS

SEASONS = range(2017, LAST + 1)
DB = r"\d+ (?:DB|CB|FS|SS|S)\b"
PCOLS = ["game_id", "play_id", "season", "week", "season_type", "posteam", "defteam", "play_type", "two_point_attempt", "down", "ydstogo",
         "yardline_100", "score_differential", "qtr", "half_seconds_remaining", "offense_players", "defense_players", "offense_personnel",
         "defense_personnel", "receiver_player_id", "qb_dropback"]  # fmt: skip


def scores(h: pl.DataFrame) -> dict[str, pl.DataFrame]:
    """Previous-season scores by position; `season` is the season they are used in."""
    out = {}
    for pos, cols in {
        "TE": ["targets", "receiving yards"],
        "WR": ["targets", "receiving yards"],
        "LB": ["pass-snap share", "passes defended", "coverage targets"],
    }.items():
        d = h.filter(c("pos") == pos).group_by("gsis_id", "season").agg([c(k).mean() for k in cols])
        d = d.with_columns([z_in(k, "season").alias(k) for k in cols]).with_columns(
            s=pl.mean_horizontal(cols)
        )
        d = d.with_columns(s=z_in("s", "season"))
        out[pos] = d.select("gsis_id", "s", season=c("season") + 1)
    return out


def plays() -> pl.DataFrame:
    parts = []
    for s in SEASONS:
        p = table("play", [s])
        p = p.select(PCOLS).filter(
            (c("season_type") == "REG")
            & c("play_type").is_in(["pass", "run"])
            & (c("two_point_attempt").fill_null(0) == 0)
            & c("down").cast(pl.Int32).is_in([1, 2, 3])
        )
        parts.append(
            p.with_columns(
                c("season").cast(pl.Int32), c("week").cast(pl.Int32), c("play_id").cast(pl.Int64)
            )
        )
    p = pl.concat(parts, how="diagonal_relaxed")
    dp = c("defense_personnel").fill_null("")
    ndb = (
        dp.str.extract_all(DB)
        .list.eval(pl.element().str.extract(r"(\d+)").cast(pl.Int32))
        .list.sum()
    )
    p = p.with_columns(
        group=PERS.offense_group(c("offense_personnel")),
        nickel=pl.when(dp != "").then((ndb >= 5).cast(pl.Float64)),
    )
    return p.filter(
        c("nickel").is_not_null() & c("group").is_not_null() & c("offense_players").is_not_null()
    ).with_row_index("row")


def onfield(p: pl.DataFrame, col: str) -> pl.DataFrame:
    return (
        p.select("row", "season", gsis_id=c(col).str.split(";"))
        .explode("gsis_id")
        .filter(c("gsis_id") != "")
    )


def mean_on(long: pl.DataFrame, sc: pl.DataFrame, n: int) -> np.ndarray:
    """Per play, the mean score of the players on the field who have one (nan if none)."""
    m = long.join(sc, on=["gsis_id", "season"]).group_by("row").agg(s=c("s").mean())
    out = np.full(n, np.nan)
    out[m["row"].to_numpy()] = m["s"].to_numpy()
    return out


def controls(p: pl.DataFrame, wr: np.ndarray) -> np.ndarray:
    dist = np.digitize(p["ydstogo"].to_numpy(), [4, 7, 11])
    sd = np.digitize(
        np.clip(p["score_differential"].fill_null(0).to_numpy(), -21, 21),
        [-14, -7, -3, 0, 1, 4, 8, 15],
    )
    two = (p["half_seconds_remaining"].fill_null(900).to_numpy() <= 120).astype(int)
    zone = np.digitize(p["yardline_100"].fill_null(50).to_numpy(), [11, 21, 51])
    cells = [
        dummies(p["group"].to_numpy()),
        dummies(codes(p["down"].to_numpy(), dist)),
        dummies(sd),
        dummies(p["qtr"].to_numpy()),
        two[:, None].astype(float),
        dummies(zone),
    ]
    miss = np.isnan(wr)
    cells += [np.where(miss, 0.0, wr)[:, None], miss[:, None].astype(float)]
    return np.column_stack(cells)


def plant(y: np.ndarray, x: np.ndarray, b: float, seed: int) -> np.ndarray:
    """Add an expected b*x to a 0/1 outcome by flipping plays."""
    rng = np.random.default_rng(seed)
    p = y.mean()
    u = rng.random(len(y))
    up = (y == 0) & (x > 0) & (u < b * x / (1 - p))
    down = (y == 1) & (x < 0) & (u < -b * x / p)
    out = y.copy()
    out[up], out[down] = 1.0, 0.0
    return out


def shuffle_scores(sc: pl.DataFrame, seed: int) -> pl.DataFrame:
    """Scores moved among players within a season."""
    rng = np.random.default_rng(seed)
    sc = sc.sort("season", "gsis_id")
    s, season = sc["s"].to_numpy().copy(), sc["season"].to_numpy()
    for t in np.unique(season):
        i = np.flatnonzero(season == t)
        s[i] = s[rng.permutation(i)]
    return sc.with_columns(s=pl.Series(s))


def main() -> None:
    out = Out("d11_i733")
    h = history()
    sc = scores(h)
    p = plays()
    off, dfn = onfield(p, "offense_players"), onfield(p, "defense_players")
    n = p.height
    te, wr, lb = mean_on(off, sc["TE"], n), mean_on(off, sc["WR"], n), mean_on(dfn, sc["LB"], n)
    out(
        f"plays 2017-2024 with personnel: {n}; with a scored TE on the field: {int(np.isfinite(te).sum())} ({np.isfinite(te).mean():.1%}); with a scored LB: {np.isfinite(lb).mean():.1%}"
    )
    by = p.group_by("season").agg(nickel=c("nickel").mean(), n=pl.len()).sort("season")
    out(
        "nickel-or-more share by season: "
        + " ".join(f"{s}:{v:.2f}" for s, v in zip(by["season"], by["nickel"]))
    )

    keep = np.isfinite(te)
    d = p.filter(pl.Series(keep))
    x, wrk, lbk = te[keep], wr[keep], lb[keep]
    y = d["nickel"].to_numpy()
    Z = controls(d, wrk)
    deff = codes(d["defteam"].to_numpy(), d["season"].to_numpy())
    offf = codes(d["posteam"].to_numpy(), d["season"].to_numpy())
    cl = offf

    two = sc["TE"].join(
        sc["TE"].with_columns(season=c("season") - 1), on=["gsis_id", "season"], suffix="_next"
    )
    out(
        f"consistency: the TE score season to season r {np.corrcoef(two['s'], two['s_next'])[0, 1]:+.3f} over {two.height} pairs"
    )

    # ---- sanity controls
    out("\nSANITY")
    g = {k: float(y[d["group"].to_numpy() == k].mean()) for k in ("11", "12")}
    out(f"  nickel share in 11 personnel {g['11']:.3f}, in 12 {g['12']:.3f} (12 must be lower)")
    passes = p.filter(c("qb_dropback") == 1)
    snaps = passes.select(
        "row", "season", "receiver_player_id", gsis_id=c("offense_players").str.split(";")
    ).explode("gsis_id")
    rate = (
        snaps.group_by("gsis_id", "season")
        .agg(snaps=pl.len(), tgt=(c("receiver_player_id") == c("gsis_id")).sum())
        .filter(c("snaps") >= 100)
    )
    j = rate.join(sc["TE"], on=["gsis_id", "season"])
    r = float(np.corrcoef((j["tgt"] / j["snaps"]).to_numpy(), j["s"].to_numpy())[0, 1])
    out(
        f"  TE score against this season's targets per dropback on the field: r {r:+.3f} over {j.height} TE-seasons"
    )

    def reading(label, yy, xx, ZZ, groups, clusters, k=100.0, unit=" points"):
        part = Partial(yy, ZZ, groups)
        res = part.slope_ci(xx, clusters)
        out(f"  {label}: {f_ci(res, k, unit)} per sd; rows {len(yy)}")
        return res, part

    out("\nMAIN: nickel on the TE score, defense x season fixed effects")
    main_res, part = reading("slope", y, x, Z, [deff], cl)
    out(f"  sd of the play-level TE score: {x.std():.2f}; nickel share {y.mean():.3f}")
    # copies
    cp = []
    for k in range(COPIES):
        t = mean_on(off, shuffle_scores(sc["TE"], SEED + k), n)[keep]
        t = np.where(np.isfinite(t), t, 0.0)
        cp.append(part.slope(t))
    out(f"  19 shuffled copies: best {100 * max(cp):+.2f}, worst {100 * min(cp):+.2f} points")
    passed = main_res[0] >= 0.01 and main_res[1] > 0 and main_res[0] > max(cp)
    out(
        f"  PASS RULE (+1.0 point or more, interval above 0, above all copies): {'YES' if passed else 'no'}"
    )
    for s in SEASONS:
        m = d["season"].to_numpy() == s
        pp = Partial(y[m], Z[m], [codes(deff[m])])
        out.season("main", {s: 100 * pp.slope(x[m])})
    out(
        "  by season (points): "
        + " ".join(
            f"{r_['season'] % 100:02d}:{r_['gain']:+.2f}"
            for r_ in out.seasons
            if r_["test"] == "main"
        )
    )
    out("\nBY PERSONNEL (main spec within the group)")
    for grp in ("11", "12"):
        m = d["group"].to_numpy() == grp
        reading(f"{grp} personnel", y[m], x[m], Z[m], [codes(deff[m])], codes(cl[m]))

    out("\nCAUSAL A: add offense x season fixed effects (which TE the same offense has on)")
    a_res, part_a = reading("slope", y, x, Z, [deff, offf], cl)

    out("\nCAUSAL B: the team's top receiving TE in or out of the game (all plays)")
    wk1 = table("roster_week", SEASONS, {"roster_week": ("status",)}).filter(
        c("week") == c("week").min().over("season")
    )
    top = (
        wk1.select("gsis_id", "team", c("season").cast(pl.Int32)).unique()
        .join(sc["TE"], on=["gsis_id", "season"]).sort("s", descending=True).group_by("team", "season").first()
    )  # fmt: skip
    played = (
        off.join(p.select("row", "game_id", "posteam"), on="row")
        .select("gsis_id", "game_id", "posteam")
        .unique()
    )
    games = p.select("game_id", "posteam", "season").unique()
    tg = games.join(top, left_on=["posteam", "season"], right_on=["team", "season"]).join(
        played.with_columns(played=pl.lit(1.0)), on=["gsis_id", "game_id", "posteam"], how="left"
    ).with_columns(c("played").fill_null(0.0))  # fmt: skip
    tg = tg.with_columns(z=c("s") * c("played"))
    jj = p.join(
        tg.select("game_id", "posteam", "z", "played"), on=["game_id", "posteam"], how="left"
    ).sort("row")
    mb = jj["z"].is_not_null().to_numpy()
    q = jj.filter(pl.Series(mb))
    zb = q["z"].to_numpy()
    Zb = controls(q, wr[mb])
    out(
        f"  team-games with a named top TE: {tg.height}; missed by him: {int((tg['played'] == 0).sum())}"
    )
    b_res, part_b = reading(
        "slope",
        q["nickel"].to_numpy(),
        zb,
        Zb,
        [
            codes(q["defteam"].to_numpy(), q["season"].to_numpy()),
            codes(q["posteam"].to_numpy(), q["season"].to_numpy()),
        ],
        codes(q["posteam"].to_numpy(), q["season"].to_numpy()),
    )

    out("  (added after the first run, not in the bets: is it only his being there?)")
    Zp = np.column_stack([Zb, q["played"].to_numpy()])
    groups_b = part_b.groups
    reading(
        "  slope with 'he played' as its own control",
        q["nickel"].to_numpy(),
        zb,
        Zp,
        groups_b,
        codes(q["posteam"].to_numpy(), q["season"].to_numpy()),
    )

    out("\nSECOND OUTCOME: the LBs' coverage score on the field (same controls)")
    m = np.isfinite(lbk)
    for label, groups in (
        ("defense fixed effects", [codes(deff[m])]),
        ("plus offense fixed effects", [codes(deff[m]), codes(offf[m])]),
    ):
        reading(label, lbk[m], x[m], Z[m], groups, codes(cl[m]), k=1.0, unit=" sd")

    fk = mean_on(off, shuffle_scores(sc["TE"], SEED + 102), n)[keep][m]
    fk = np.where(np.isfinite(fk), fk, 0.0)
    for size in (0.03, 0.0):
        res = Partial(lbk[m] + size * fk, Z[m], [codes(deff[m])]).slope_ci(fk, codes(cl[m]))
        out(f"  planted {size:.2f} sd per sd: found {f_ci(res, 1.0, ' sd', 3)}")

    out(
        "\nDOES THE CHOICE REMOVE THE MATCHUP? (top-quarter TE, base defense, below-median coverage LBs)"
    )
    q75 = float(sc["TE"]["s"].quantile(0.75))
    med = float(sc["LB"]["s"].median())
    mm = ((y[m] == 0) & (lbk[m] < med)).astype(float)
    partm = Partial(mm, Z[m], [codes(deff[m])])
    bm = partm.slope(x[m])
    topm = x[m] >= q75
    obs = float(mm[topm].mean())
    cf = obs - bm * float(x[m][topm].mean())
    removed = 1 - obs / cf
    out(
        f"  slope of the mismatch on the TE score {100 * bm:+.2f} points per sd; on top-TE plays it happens {obs:.3f}, with no reaction it would be {cf:.3f}: the choice removes {removed:+.1%}"
    )
    boot = []
    xr, ym = partm.resid(x[m]), partm.y
    cm = codes(cl[m])
    sxy, sxx = np.bincount(cm, xr * ym), np.bincount(cm, xr * xr)
    on, oy, ox = (
        np.bincount(cm, topm.astype(float)),
        np.bincount(cm, mm * topm),
        np.bincount(cm, x[m] * topm),
    )
    rng = np.random.default_rng(SEED)
    for _ in range(2000):
        w = rng.multinomial(len(sxx), np.full(len(sxx), 1 / len(sxx)))
        o = (w @ oy) / (w @ on)
        boot.append(1 - o / (o - (w @ sxy) / (w @ sxx) * (w @ ox) / (w @ on)))
    out(
        f"  90% interval {np.quantile(boot, 0.05):+.1%} to {np.quantile(boot, 0.95):+.1%}; PRE-REGISTERED 25%+ removed: {'YES' if removed >= 0.25 else 'no'}"
    )

    out("\nPLANTED-EFFECT CHECK (W37): TE scores shuffled among TEs, then a known effect added")
    fake = mean_on(off, shuffle_scores(sc["TE"], SEED + 100), n)[keep]
    fake = np.where(np.isfinite(fake), fake, 0.0)
    # a plant in a 0/1 outcome near its ceiling (nickel 95% in 11 personnel): read found minus the no-plant row
    for size in (0.025, 0.01, 0.0):
        yy = plant(y, fake, size, SEED + 1)
        for label, groups in (("main", [deff]), ("A", [deff, offf])):
            res = Partial(yy, Z, groups).slope_ci(fake, cl)
            out(f"  planted {100 * size:.1f} points, {label}: found {f_ci(res, 100, ' points')}")
    fz = tg.sort("game_id", "posteam")
    sh = shuffle_scores(
        fz.select(gsis_id=c("game_id") + c("posteam"), s=c("z"), season=c("season")).filter(
            c("s") != 0
        ),
        SEED + 101,
    )
    jf = fz.with_columns(key=c("game_id") + c("posteam")).join(
        sh.rename({"s": "zf", "gsis_id": "key"}).drop("season"), on="key", how="left"
    )
    qf = q.join(
        jf.select("game_id", "posteam", c("zf").fill_null(0.0)),
        on=["game_id", "posteam"],
        how="left",
    ).sort("row")
    xf = qf["zf"].to_numpy()
    for size in (0.01, 0.0):
        res = Partial(
            plant(q["nickel"].to_numpy(), xf, size, SEED + 2), Zb, part_b.groups
        ).slope_ci(xf, codes(q["posteam"].to_numpy(), q["season"].to_numpy()))
        out(f"  absence design, planted {100 * size:.1f} points: found {f_ci(res, 100, ' points')}")
    out.save()


if __name__ == "__main__":
    main()
