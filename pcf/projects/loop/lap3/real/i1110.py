"""I1110: body type alone adds to next season's yards a target (2019-2024).
I1111: a rookie's size and speed add to his yards a snap once his draft slot is known (classes
2018-2024). Both walk forward: a season is forecast from fits on earlier ones only."""

from common import boot, c, fmt, np, paths, pl, table

t = table("targets")
who = table("players").select("gsis_id", "height", "weight", "forty", "draft_slot")
BODY = ["height", "heavy", "forty", "no_forty"]


def add_body(d):
    """A missing forty flagged; weight still raw (height predicts it inside each season's fit rows)."""
    return d.with_columns(heavy=c("weight").cast(pl.Float64), no_forty=c("forty").is_null().cast(pl.Float64))


def fill(E, tr):
    """BODY's columns made with the fit rows only: weight over what height predicts, median forty."""
    E = E.copy()
    E[:, 1] -= np.polyval(np.polyfit(E[tr, 0], E[tr, 1], 1), E[:, 0])
    E[:, 2] = np.where(np.isnan(E[:, 2]), np.nanmedian(E[tr, 2]), E[:, 2])
    return E


def walk(d, base_cols, extra, seasons, y, w, X_extra=None):
    """Weighted squared errors on the test rows, without and with the extra inputs."""
    B = d.select(base_cols).to_numpy().astype(float)
    E = d.select(extra).to_numpy().astype(float) if X_extra is None else X_extra
    s = d["season"].to_numpy()
    e0, e1 = np.full(len(y), np.nan), np.full(len(y), np.nan)
    for season in seasons:
        tr, te = s < season, s == season
        for X, e in ((B, e0), (np.column_stack([B, fill(E, tr)]), e1)):
            mu = np.average(X[tr], axis=0, weights=w[tr])
            sd = X[tr].std(0) + 1e-12
            Z = (X - mu) / sd
            ym = np.average(y[tr], weights=w[tr])
            wn = w[tr] / w[tr].mean()
            beta = np.linalg.solve(Z[tr].T @ (wn[:, None] * Z[tr]) + np.eye(X.shape[1]), Z[tr].T @ (wn * (y[tr] - ym)))
            e[te] = w[te] * (y[te] - ym - Z[te] @ beta) ** 2
    return e0, e1


def report(name, d, base_cols, seasons, y, w):
    ids = d["gsis_id"].to_numpy()
    test = np.isin(d["season"].to_numpy(), list(seasons))

    def gain(y, X=None):
        e0, e1 = walk(d, base_cols, BODY, seasons, y, w, X)
        return 100 * (1 - e1[test].sum() / e0[test].sum()), e0[test], e1[test]

    g, e0, e1 = gain(y)
    ci = boot(ids[test], lambda wt: 100 * (1 - (wt * e1).sum() / (wt * e0).sum()))
    E = d.select(BODY).to_numpy().astype(float)
    uid, first, inv = np.unique(ids.astype(str), return_index=True, return_inverse=True)
    rng = np.random.default_rng(1)
    copies = [gain(y, E[first][rng.permutation(len(uid))][inv])[0] for _ in range(19)]
    print(f"{name}: {int(test.sum())} test rows, {len(np.unique(ids[test].astype(str)))} players; body removes {fmt(ci, '%', 2)} of error; "
          f"beats {sum(g > x for x in copies)} of 19 shuffled copies (highest {max(copies):+.2f}%)")  # fmt: skip
    v = fill(E, np.ones(len(E), bool))[:, 1]
    print(f"  planted 0.3 sd of weight-for-height: body removes {gain(y + 0.3 * y.std() * (v - v.mean()) / v.std())[0]:+.2f}%")


# I1110: one row a receiver and season with a next season
r = t.group_by(gsis_id=c("receiver_id"), season=c("season")).agg(
    n=pl.len(), yds=c("yards").sum(), air=c("air_yards").mean(), pos=c("rec_position").first())
r = r.filter(c("pos").is_in(["WR", "TE", "RB"]))
pm = r.group_by("season", "pos").agg(m=c("yds").sum() / c("n").sum())
r = r.join(pm, on=["season", "pos"]).with_columns(ypt=(c("yds") + 100 * c("m")) / (c("n") + 100))
nxt = r.select("gsis_id", season=c("season") - 1, y=c("yds") / c("n"), w=c("n"))
d = r.join(nxt, on=["gsis_id", "season"]).filter((c("n") >= 20) & (c("w") >= 20))
# `season` becomes the season forecast
d = d.with_columns(season=c("season") + 1, rb=(c("pos") == "RB").cast(pl.Float64), te=(c("pos") == "TE").cast(pl.Float64))
d = d.join(who, on="gsis_id").filter(c("height").is_not_null() & c("weight").is_not_null() & c("air").is_not_null())
d = add_body(d.sort("season", "gsis_id"))
report("I1110 next season's yards a target", d, ["ypt", "air", "rb", "te"], range(2019, 2025), d["y"].to_numpy(), d["w"].to_numpy().astype(float))

# I1111: rookie receivers
info = (
    pl.scan_parquet(paths.DATA / "raw" / "nflverse" / "players" / "players.parquet")
    .filter(c("position").is_in(["WR", "TE"]) & c("gsis_id").is_not_null() & c("rookie_season").is_between(2016, 2024))
    .select("gsis_id", season=c("rookie_season").cast(pl.Int32), pos="position")
    .collect()
)
sn = table("snaps").group_by("gsis_id", "season").agg(snaps=pl.len())
yd = t.group_by(gsis_id=c("receiver_id"), season=c("season")).agg(yds=c("yards").sum())
rk = info.join(sn.with_columns(c("season").cast(pl.Int32)), on=["gsis_id", "season"]).filter(c("snaps") >= 100)
rk = rk.join(yd.with_columns(c("season").cast(pl.Int32)), on=["gsis_id", "season"], how="left").with_columns(y=c("yds").fill_null(0) / c("snaps"))
rk = rk.join(who, on="gsis_id").filter(c("height").is_not_null() & c("weight").is_not_null())
rk = rk.with_columns(slot=c("draft_slot").fill_null(260).cast(pl.Float64).log(), te=(c("pos") == "TE").cast(pl.Float64))
rk = add_body(rk.sort("season", "gsis_id"))
report("I1111 rookie yards a snap beside draft slot", rk, ["slot", "te"], range(2018, 2025), rk["y"].to_numpy(), rk["snaps"].to_numpy().astype(float))
