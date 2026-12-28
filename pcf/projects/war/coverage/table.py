"""I1599: charge every targeted throw 2018-2024 to the 11 defenders on the field, and grade it.

Run from pcf/: python -u projects/war/coverage/table.py > projects/war/coverage/table.txt
Writes throws.parquet and probs.parquet to the data folder's interim/coverage/.
"""

import numpy as np
import polars as pl
from common import (
    NAMES,
    OUT,
    YEARS,
    boot,
    c,
    defense_on,
    dropbacks,
    main_position,
    one,
    pfr_def,
    ranges,
)

GRPS = ["CB", "S", "LB", "DL"]
RPOS = ["WR", "TE", "RB", "other"]
FOLDS = 10


def prepare():
    db = dropbacks(YEARS)
    ro = pl.concat(
        [
            pl.read_parquet(one("rosters", y), columns=["gsis_id", "position", "season"])
            for y in YEARS
        ]
    )
    ro = (
        ro.drop_nulls()
        .sort("gsis_id", "season", "position")
        .unique(["gsis_id", "season"], keep="first", maintain_order=True)
    )
    t = db.filter(
        (c("pass_attempt") == 1)
        & (c("sack") == 0)
        & c("receiver_player_id").is_not_null()
        & (c("play_type") == "pass")
    )
    t = t.join(
        ro.rename({"position": "rpos", "gsis_id": "receiver_player_id"}).with_columns(
            c("season").cast(pl.Int64)
        ),
        on=["receiver_player_id", "season"],
        how="left",
    )
    t = (
        t.with_columns(
            comp=c("complete_pass").fill_null(0).cast(pl.Int8),
            yards=pl.when(c("complete_pass") == 1)
            .then(c("passing_yards").fill_null(0))
            .otherwise(0.0),
            td=c("pass_touchdown").fill_null(0),
            depth=pl.when(c("air_yards") < 0)
            .then(0)
            .when(c("air_yards") < 10)
            .then(1)
            .when(c("air_yards") < 20)
            .then(2)
            .otherwise(3)
            .fill_null(1),
            side=pl.when(c("pass_location") == "left")
            .then(1)
            .when(c("pass_location") == "right")
            .then(-1)
            .otherwise(0)
            .fill_null(0),
            rp=pl.when(c("rpos").is_in(RPOS[:3]))
            .then(c("rpos"))
            .when(c("rpos") == "FB")
            .then(pl.lit("RB"))
            .otherwise(pl.lit("other")),
        )
        .sort("game_id", "play_id")
        .with_row_index("row")
    )
    games = sorted(t["game_id"].unique().to_list())
    fold = dict(
        zip(games, np.random.default_rng(7).integers(0, FOLDS, len(games)).tolist(), strict=True)
    )
    t = t.with_columns(fold=c("game_id").replace_strict(fold, return_dtype=pl.Int64))

    on = defense_on(YEARS)
    on_db = on.join(db.select("game_id", "play_id"), on=["game_id", "play_id"], how="semi")
    man = main_position(on_db)
    cand = on_db.join(t.select("row", "game_id", "play_id"), on=["game_id", "play_id"]).select(
        "row", "game_id", "season", "pid", "label"
    )
    cand = (
        cand.unique(["row", "pid"])
        .join(man.select("pid", "season", "grp"), on=["pid", "season"], how="left")
        .with_columns(c("grp").fill_null("LB"))
    )
    # names on the play
    for flag, cols in zip(("pd", "solo", "asst"), NAMES, strict=True):
        hit = (
            pl.concat([t.select("row", pid=c(k)) for k in cols])
            .drop_nulls()
            .unique()
            .with_columns(pl.lit(True).alias(flag))
        )
        cand = cand.join(hit, on=["row", "pid"], how="left").with_columns(c(flag).fill_null(False))
    cand = cand.join(t.select("row", "comp", "interception"), on="row")
    cand = cand.with_columns(solo=c("solo") & (c("comp") == 1), asst=c("asst") & (c("comp") == 1))

    # what each man does in OTHER games of the season
    snaps = on_db.group_by("pid", "season", "game_id").agg(snaps=pl.len())
    tg = pfr_def(YEARS)
    snaps = snaps.join(
        tg.select("game_id", "pid", "tgt"), on=["game_id", "pid"], how="left"
    ).with_columns(c("tgt").fill_null(0))
    named = cand.filter(c("pd") | c("solo")).join(t.select("row", "depth", "side"), on="row")
    ng = named.group_by("pid", "season", "game_id").agg(
        nL=(c("side") == 1).sum(),
        nR=(c("side") == -1).sum(),
        nM=(c("side") == 0).sum(),
        n=pl.len(),
        **{f"n{d}": (c("depth") == d).sum() for d in range(4)},
    )
    g = snaps.join(ng, on=["pid", "season", "game_id"], how="left").fill_null(0)
    cols = ["snaps", "tgt", "nL", "nR", "nM", "n", "n0", "n1", "n2", "n3"]
    g = g.with_columns([c(x).cast(pl.Float64) for x in cols])  # unsigned counts wrap on nL - nR
    g = g.with_columns([(c(x).sum().over("pid", "season") - c(x)).alias(x) for x in cols])
    g = g.join(man.select("pid", "season", "grp"), on=["pid", "season"], how="left").with_columns(
        c("grp").fill_null("LB")
    )
    base = g.group_by("season", "grp").agg(
        rate=c("tgt").sum() / c("snaps").sum(),
        pM=c("nM").sum() / c("n").sum(),
        **{f"p{d}": c(f"n{d}").sum() / c("n").sum() for d in range(4)},
    )
    g = g.join(base, on=["season", "grp"])
    g = g.with_columns(
        lrate=(((c("tgt") + 100 * c("rate")) / (c("snaps") + 100)) / c("rate")).log(),
        s=(c("nL") - c("nR")) / (c("nL") + c("nR") + 4),
        lM=(((c("nM") + 8 * c("pM")) / (c("n") + 8)) / c("pM")).log(),
        **{
            f"l{d}": (((c(f"n{d}") + 8 * c(f"p{d}")) / (c("n") + 8)) / c(f"p{d}")).log()
            for d in range(4)
        },
    )
    cand = cand.join(
        g.select("pid", "game_id", "lrate", "s", "lM", "l0", "l1", "l2", "l3"),
        on=["pid", "game_id"],
        how="left",
    )
    cand = cand.join(t.select("row", "depth", "side", "rp", "fold"), on="row")
    # throws with fewer than 10 defenders listed are left out, and said
    ok = cand.group_by("row").len().filter(c("len") >= 10).select("row")
    print(
        f"throws without a full defense listed, left out: {t.height - ok.height:,} of {t.height:,}"
    )
    t = t.join(ok, on="row", how="semi").sort("row").with_row_index("new")
    cand = (
        cand.join(t.select("row", "new"), on="row")
        .drop("row")
        .rename({"new": "row"})
        .with_columns(c("row").cast(pl.Int64))
        .sort("row", "pid")
    )
    t = t.drop("row").rename({"new": "row"}).with_columns(c("row").cast(pl.Int64))
    return t, cand, tg


def design(cand):
    n = cand.height
    gi = (
        cand["grp"]
        .replace_strict(dict(zip(GRPS, range(4), strict=True)), return_dtype=pl.Int64)
        .to_numpy()
    )
    depth, side = cand["depth"].to_numpy(), cand["side"].to_numpy()
    rp = (
        cand["rp"]
        .replace_strict(dict(zip(RPOS, range(4), strict=True)), return_dtype=pl.Int64)
        .to_numpy()
    )
    mid = (side == 0).astype(int)
    nickel = (
        cand["label"].str.extract(r"CB(\d+)").cast(pl.Int64).fill_null(0).to_numpy() >= 3
    ).astype(np.float32)
    x = np.zeros((n, 32 + 16 + 4 + 2 + 3 + 3), np.float32)
    x[np.arange(n), gi * 8 + depth * 2 + mid] = 1
    x[np.arange(n), 32 + gi * 4 + rp] = 1
    k = 48
    x[:, k] = nickel * mid
    x[:, k + 1] = nickel * (1 - mid)
    x[:, k + 2] = nickel * (rp == 0)
    x[:, k + 3] = nickel * (depth == 0)
    s = cand["s"].fill_null(0).to_numpy()
    x[:, 52] = s * side * (gi == 0)
    x[:, 53] = s * side * (gi != 0)
    x[:, 54] = cand["lrate"].fill_null(0).to_numpy()
    dl = np.column_stack([cand[f"l{d}"].fill_null(0).to_numpy() for d in range(4)])
    x[:, 55] = dl[np.arange(n), depth]
    x[:, 56] = cand["lM"].fill_null(0).to_numpy() * mid
    return x[:, :57]


def softmax_rows(z, start, row):
    top = np.maximum.reduceat(z, start)[row]
    e = np.exp(z - top)
    return e / np.add.reduceat(e, start)[row]


def clogit(x, y, start, row, ridge=1.0, steps=25):
    """Conditional logit by Newton's method; y sums to 1 within each throw."""
    b = np.zeros(x.shape[1])
    xd = x.astype(np.float64)
    for _ in range(steps):
        p = softmax_rows(xd @ b, start, row)
        grad = xd.T @ (y - p) - ridge * b
        xbar = np.add.reduceat(xd * p[:, None], start, axis=0)
        h = (xd * p[:, None]).T @ xd - xbar.T @ xbar + ridge * np.eye(len(b))
        step = np.linalg.solve(h, grad)
        b += step
        if np.abs(step).max() < 1e-6:
            break
    return b


def starts_of(rows):
    start = np.r_[0, np.flatnonzero(np.diff(rows)) + 1]
    row = np.repeat(np.arange(len(start)), np.diff(np.r_[start, len(rows)]))
    return start, row


def weighted(model, start, row, pd, solo, asst, kpd, ktk, kas):
    q = model * np.where(pd, kpd, 1.0) * np.where(solo, ktk, 1.0) * np.where(asst, kas, 1.0)
    return q / np.add.reduceat(q, start)[row]


def fit_totals(
    q, start, row, col, ncol, comp, yards, td, tgt, cmp_, yds, tds, iters=80, use_yards=True
):
    """Adjust q (rows sum to 1) toward each defender-game's completions, incompletions,
    yards and TDs."""
    inc = 1 - comp

    # PFR's totals scaled to the number of throws in the play-by-play, game by game
    def scaled(want, have, game_of_col, ng):
        got = np.bincount(game_of_col, want, ng)
        return want * (have[game_of_col] / np.where(got > 0, got, 1)[game_of_col])

    game_of_col, game_of_row = fit_totals.game_of_col, fit_totals.game_of_row
    ng = game_of_col.max() + 1
    nthrow = len(start)
    crow = np.zeros(nthrow)
    crow[:] = comp[start]
    n_comp = np.bincount(game_of_row, crow, ng)
    n_inc = np.bincount(game_of_row, 1 - crow, ng)
    C = scaled(cmp_, n_comp, game_of_col, ng)
    Inc = scaled(np.maximum(tgt - cmp_, 0), n_inc, game_of_col, ng)
    ratio = C / np.where(cmp_ > 0, cmp_, 1)
    Y, T = yds * ratio, tds * ratio
    a, b_, y10 = np.zeros(ncol), np.zeros(ncol), yards / 10.0
    u, v = np.ones(ncol), np.ones(ncol)
    p = q.copy()
    for it in range(iters):
        w = q * np.where(
            comp == 1, u[col] * np.exp(np.clip(a[col] * y10 + b_[col] * td, -20, 20)), v[col]
        )
        s = np.add.reduceat(w, start)[row]
        p = np.where(s > 0, w / np.where(s > 0, s, 1), q)
        have_c = np.bincount(col, p * comp, ncol)
        have_i = np.bincount(col, p * inc, ncol)
        u *= np.where(have_c > 1e-9, ((C + 1e-4) / (have_c + 1e-4)) ** 0.8, 1)
        v *= np.where(have_i > 1e-9, ((Inc + 1e-4) / (have_i + 1e-4)) ** 0.8, 1)
        u, v = np.clip(u, 1e-6, 1e6), np.clip(v, 1e-6, 1e6)
        if use_yards and it >= 10:
            pc = p * comp
            n = np.bincount(col, pc, ncol)
            for target, val, par in ((Y / 10, y10, a), (T, td, b_)):
                m = np.bincount(col, pc * val, ncol)
                m2 = np.bincount(col, pc * val * val, ncol)
                var = m2 - m * m / np.where(n > 0, n, 1)
                par += 0.3 * np.clip((target - m) / (var + 0.3), -1, 1)
                np.clip(par, -4, 4, out=par)
    return p, (C, Inc, Y, T)


def main():
    t, cand, tg = prepare()
    print(
        f"throws {t.height:,}; candidate rows {cand.height:,}; on-field men a throw "
        f"{cand.height / t.height:.2f}"
    )
    x = design(cand)
    rows = cand["row"].to_numpy()
    start, row = starts_of(rows)
    assert len(start) == t.height, "a throw without defenders"
    comp = cand["comp"].to_numpy().astype(np.float64)
    pd_, solo, asst = (cand[k].to_numpy() for k in ("pd", "solo", "asst"))
    fold = cand["fold"].to_numpy()
    npd = np.add.reduceat(pd_.astype(float), start)
    known = (npd > 0) & (comp[start] == 0)
    kmask = known[row]
    y = np.where(kmask, pd_ / np.maximum(npd[row], 1), 0.0)

    model = np.zeros(len(rows))
    for f in range(FOLDS):
        tr = kmask & (fold != f)
        s2, r2 = starts_of(rows[tr])
        b = clogit(x[tr], y[tr], s2, r2)
        te = fold == f
        s3, r3 = starts_of(rows[te])
        model[te] = softmax_rows(x[te].astype(np.float64) @ b, s3, r3)

    # defender-game columns
    key = cand.select("game_id", "pid").with_columns(
        k=pl.struct("game_id", "pid").rank("dense") - 1
    )
    col = key["k"].to_numpy().astype(np.int64)
    ncol = col.max() + 1
    cols = (
        key.unique("k")
        .sort("k")
        .join(tg, on=["game_id", "pid"], how="left", maintain_order="left")
        .with_columns(c("tgt", "cmp", "yds", "td").fill_null(0))
    )
    gids = {g: i for i, g in enumerate(sorted(t["game_id"].unique().to_list()))}
    dteam = t.select("row", "game_id", "defteam").sort("row")
    # one constraint block per game and defending team
    block = {
        k: i
        for i, k in enumerate(
            sorted({(g, d) for g, d in zip(dteam["game_id"], dteam["defteam"], strict=True)})
        )
    }
    game_of_row = np.array(
        [block[(g, d)] for g, d in zip(dteam["game_id"], dteam["defteam"], strict=True)]
    )
    game_of_col = np.zeros(ncol, np.int64)
    game_of_col[col] = game_of_row[row]
    fit_totals.game_of_col, fit_totals.game_of_row = game_of_col, game_of_row
    tgt, cmp_, yds, tds = (cols[k].to_numpy().astype(float) for k in ("tgt", "cmp", "yds", "td"))
    onfield_keys = set(zip(cols["game_id"], cols["pid"], strict=True))
    missing = sum(
        v
        for g, p_, v in tg.select("game_id", "pid", "tgt").iter_rows()
        if g in gids and (g, p_) not in onfield_keys
    )
    print(
        f"PFR targets {tg['tgt'].sum():,.0f}; charged to men never on the field for a throw: "
        f"{missing:,.0f}"
    )

    # weights for the names, chosen by how well they predict each defender-game before totals
    # are used
    def ll(q, want, mask):
        have = np.bincount(col, q * mask, ncol)
        have = np.maximum(have, 1e-3)
        return float((want * np.log(have) - have).sum())

    best = max(
        (ll(weighted(model, start, row, pd_, solo, asst, 1, k, a), cmp_, comp), k, a)
        for k in (1, 3, 10, 30, 100, 300)
        for a in (1, 2, 3, 5)
    )
    ktk, kas = best[1], best[2]
    kpd = max(
        (
            ll(
                weighted(model, start, row, pd_, solo, asst, k, ktk, kas),
                np.maximum(tgt - cmp_, 0),
                1 - comp,
            ),
            k,
        )
        for k in (1, 3, 10, 30, 100, 300)
    )[1]
    print(f"name weights chosen: pass defended {kpd}, solo tackle {ktk}, assist {kas}")

    ya = cand.join(t.select("row", "yards", "td"), on="row", maintain_order="left")
    yards, td = ya["yards"].to_numpy().astype(float), ya["td"].to_numpy().astype(float)
    q = weighted(model, start, row, pd_, solo, asst, kpd, ktk, kas)
    p, (C, Inc, Y, T) = fit_totals(q, start, row, col, ncol, comp, yards, td, tgt, cmp_, yds, tds)
    for name, want, val in (
        ("completions", C, comp),
        ("incompletions", Inc, 1 - comp),
        ("yards", Y, comp * yards),
        ("touchdowns", T, comp * td),
    ):
        have = np.bincount(col, p * val, ncol)
        print(
            f"  totals match, {name}: mean miss a defender-game "
            f"{np.abs(have - want).mean():.3f} (mean total {want.mean():.2f});"
            f" corr {np.corrcoef(have, want)[0, 1]:.3f}"
        )

    # tackler against charged man
    st = np.bincount(col, (solo & (comp == 1)).astype(float), ncol)
    n_tk = st.sum()
    print(f"\ncompletions with a solo tackler on the field list: {n_tk:,.0f}")
    print(
        f"  hard floor, tackled more than he was charged with: "
        f"{np.maximum(st - cmp_, 0).sum() / n_tk:.1%} of them"
    )
    zero = st[cmp_ == 0].sum() / n_tk
    print(f"  made by a man charged with no completion that game: {zero:.1%}")
    print(f"  table's own estimate of tackler = charged man: {p[solo].sum() / n_tk:.1%}")
    n_pd = pd_.sum()
    pdc = np.bincount(col, (pd_ & (comp == 0)).astype(float), ncol)
    print(
        f"  passes defended or intercepted by a man PFR charged with no target that game: "
        f"{pdc[tgt == 0].sum() / n_pd:.1%}"
    )

    # grade: hide every name on the known throws
    hid = kmask
    q_h = weighted(model, start, row, pd_ & ~hid, solo, asst, kpd, ktk, kas)
    p_h, _ = fit_totals(q_h, start, row, col, ncol, comp, yards, td, tgt, cmp_, yds, tds)

    def top(v):
        order = np.lexsort((-v, row))
        return order[start]

    hit = {}
    truth = y > 0
    for name, v in (("table", p_h), ("model without totals", q_h)):
        hit[name] = truth[top(v)][known]
    # plain guess
    g = cand["grp"].to_numpy()
    depth, side, rp = cand["depth"].to_numpy(), cand["side"].to_numpy(), cand["rp"].to_numpy()
    n_on = cand.with_columns(n=pl.len().over("pid", "game_id"))["n"].to_numpy().astype(float) / 1000
    fitside = cand["s"].fill_null(0).to_numpy() * side
    underneath = (rp == "RB") | ((side == 0) & (depth <= 1))
    deep_mid = (side == 0) & (depth >= 2)
    want = np.where(underneath, "LB", np.where(deep_mid, "S", "CB"))
    score = (g == want) * 100.0 + np.where(want == "CB", fitside * 10, 0) + n_on
    hit["plain guess"] = truth[top(score)][known]

    unit = t["game_id"].to_numpy()[known]
    print(
        f"\n== grade: {known.sum():,} incompletions with a pass defended or interception, names "
        f"hidden =="
    )
    for name, h in hit.items():
        r = ranges(boot(len(h), lambda i, h=h: h[i].mean(), unit, 1000))
        print(
            f"  {name:22s} {h.mean():.1%}  95% {r['r95'][0]:.1%} to {r['r95'][1]:.1%}; 80% "
            f"{r['r80'][0]:.1%} to {r['r80'][1]:.1%}"
        )
    d = hit["table"].astype(float) - hit["plain guess"]
    r = ranges(boot(len(d), lambda i: d[i].mean(), unit, 1000))
    print(
        f"  table minus plain guess {d.mean():+.1%}  95% {r['r95'][0]:+.1%} to {r['r95'][1]:+.1%}"
    )
    # planted: a grader that is really right 66% of the time, against the plain guess
    rng = np.random.default_rng(3)
    base = hit["plain guess"].mean()
    n = int(known.sum())
    found = np.mean(
        [
            (rng.binomial(n, 0.66) / n - rng.binomial(n, base) / n) / np.sqrt(0.5 / n) > 1.96
            for _ in range(2000)
        ]
    )
    print(f"  planted 66% against the plain guess: seen {found:.0%} of the time")
    season = t["season"].to_numpy()[known]
    for s in sorted(set(season)):
        m = season == s
        print(
            f"    {s}: table {hit['table'][m].mean():.1%}  plain "
            f"{hit['plain guess'][m].mean():.1%}  ({m.sum():,} throws)"
        )
    prob_top = p_h[top(p_h)][known]
    print("  how sure against how often right:")
    for lo, hi in ((0, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 1.01)):
        m = (prob_top >= lo) & (prob_top < hi)
        if m.sum():
            print(
                f"    top chance {lo:.0%}-{min(hi, 1):.0%}: said {prob_top[m].mean():.0%}, right "
                f"{hit['table'][m].mean():.0%} ({m.sum():,})"
            )
    tk = known[t["row"].to_numpy()]
    print("\nare known throws a fair sample?  (known vs all other throws)")
    for name, v in (
        ("mean air yards", t["air_yards"].fill_null(0).to_numpy()),
        ("completion chance", t["cp"].fill_null(0).to_numpy()),
        ("to a WR", (t["rp"] == "WR").to_numpy().astype(float)),
    ):
        print(f"  {name}: {v[tk].mean():.2f} vs {v[~tk].mean():.2f}")
    print(f"  share of throws that are known: {tk.mean():.1%}")
    for grp in GRPS:
        m = cand["grp"].to_numpy() == grp
        print(
            f"  {grp}: share of known-throw defenders {y[m].sum() / y.sum():.1%}, share of PFR "
            f"targets {tgt[np.unique(col[m])].sum() / tgt.sum():.1%}"
        )

    keep = [
        "row",
        "game_id",
        "play_id",
        "season",
        "week",
        "posteam",
        "defteam",
        "passer_player_id",
        "receiver_player_id",
        "rp",
        "comp",
        "interception",
        "yards",
        "td",
        "air_yards",
        "depth",
        "side",
        "cp",
        "epa",
        "defense_man_zone_type",
        "defense_coverage_type",
        "time_to_throw",
        "was_pressure",
        "qtr",
        "time",
        "down",
        "ydstogo",
    ]
    t.select(keep).write_parquet(OUT / "throws.parquet")
    cand.select("row", "game_id", "season", "pid", "grp", "pd", "solo", "asst").with_columns(
        p=pl.Series(p),
        prior=pl.Series(q),
        p_hidden=pl.Series(p_h),
        known=pl.Series(kmask),
        truth=pl.Series(truth),
    ).write_parquet(OUT / "probs.parquet")


if __name__ == "__main__":
    main()
