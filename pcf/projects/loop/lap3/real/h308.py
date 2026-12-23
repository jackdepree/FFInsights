"""H308 (an open receiver earned it) and H309 (a miss to an open man is the quarterback's).
Charted throws, 2022-2024 (two season pairs, thin).

"Open" is the stand-in catchable and not contested; the free data has no distance to the
defender. A rate is read against the league's for the same depth and season. A man who moves
says whose it is: next year's rate is set on his own this year, and on his new partners' this
year (without him)."""

from common import boot, c, fmt, np, pl, table, wls

SEASONS = [2022, 2023, 2024]
t = table("targets").filter(c("season").is_in(SEASONS) & c("catchable").is_not_null() & c("contested").is_not_null() & c("air_yards").is_not_null())
t = t.with_columns(
    open=((c("catchable") == 1) & (c("contested") == 0)).cast(pl.Float64),
    uncatch=(c("catchable") == 0).cast(pl.Float64),
    free=(c("contested") == 0).cast(pl.Float64),
    ab=((c("air_yards") + 0.5) // 5).clip(-1, 4),
)
t = t.with_columns([(c(x) - c(x).mean().over("season", "ab")).alias(f"r_{x}") for x in ("open", "uncatch", "free")])
print(f"{t.height:,} charted throws; open {t['open'].mean():.0%}, uncatchable {t['uncatch'].mean():.0%}, uncontested {t['free'].mean():.0%}")


def rates(who: str, col: str, min_n: int):
    """A player's residual rate, and his team that season."""
    g = t.group_by(who, "season").agg(v=c(col).mean(), n=pl.len(), team=c("team").mode().sort().first())
    return g.filter(c("n") >= min_n).rename({who: "id"})


def partners(col: str, mine: str, other_is: str, table_: pl.DataFrame):
    """For each (id, season, team): the team's rate on plays without him, that season."""
    tot = t.group_by("team", "season").agg(s=c(col).sum(), n=pl.len())
    his = t.group_by(mine, "team", "season").agg(hs=c(col).sum(), hn=pl.len()).rename({mine: "id"})
    j = table_.join(tot, on=["team", "season"]).join(his, on=["id", "team", "season"], how="left").with_columns(c("hs", "hn").fill_null(0))
    # blank when he was nearly all of it (under 50 other throws)
    return j.with_columns(other=pl.when(c("n") - c("hn") >= 50).then((c("s") - c("hs")) / (c("n") - c("hn"))))


def movers(who: str, col: str, min_n: int, mine: str):
    r = rates(who, col, min_n)
    nxt = r.select("id", season=c("season") - 1, y="v", team_n="team", n_y="n")
    j = r.join(nxt, on=["id", "season"])
    # his new team's rate this season, without him
    new = j.select("id", "season", team="team_n")
    new = partners(col, mine, "team", new).select("id", "season", other="other")
    return j.join(new, on=["id", "season"]).filter(c("other").is_not_null()).with_columns(moved=c("team") != c("team_n"), w=1 / (1 / c("n") + 1 / c("n_y"))).sort("id", "season")


def fit(f: pl.DataFrame, label: str, planted: float = 0.3):
    ids, w = f["id"].to_numpy(), f["w"].to_numpy()
    y = f["y"].to_numpy()
    X = f.select("v", "other").to_numpy()
    own = boot(ids, lambda wt: wls(X, y, w * wt)[1])
    oth = boot(ids, lambda wt: wls(X, y, w * wt)[2])
    real = own[0]
    rng = np.random.default_rng(1)
    cop = []
    for _ in range(999):
        Xs = X.copy()
        for s in np.unique(f["season"].to_numpy()):
            m = np.flatnonzero(f["season"].to_numpy() == s)
            Xs[m, 0] = X[rng.permutation(m), 0]
        cop.append(wls(Xs, y, w)[1])
    py = y + planted * X[:, 0]
    got = wls(X, py, w)[1] - real
    print(f"  {label}: {f.height} player pairs; weight on his own {fmt(own)}, on the new team's others {fmt(oth)}; "
          f"shuffled own 95% {np.quantile(cop, .025):+.3f} to {np.quantile(cop, .975):+.3f}; planted +{planted} found {got:+.3f}")


for col, label in (("r_open", "OPEN (catchable and uncontested)"), ("r_free", "uncontested alone (throw or not)"), ("r_uncatch", "UNCATCHABLE")):
    print(f"\n{label}: the receiver's rate")
    m = movers("receiver_id", col, 30, "receiver_id")
    fit(m.filter(c("moved")), "H308/H309 receivers who changed team")
    fit(m.filter(~c("moved")), "receivers who stayed (contrast)")
    print(f"{label}: the passer's rate")
    q = movers("passer_id", col, 100, "passer_id")
    if q.filter(c("moved")).height >= 10:
        fit(q.filter(c("moved")), "passers who changed team")
    fit(q.filter(~c("moved")), "passers who stayed (contrast)")

print("\nreceivers on a new main passer (same team or not): own rate against the new passer's (his other throws)")
main = t.group_by("receiver_id", "season", "passer_id").agg(k=pl.len()).sort(["receiver_id", "season", "k", "passer_id"], descending=[False, False, True, False])
main = main.group_by("receiver_id", "season", maintain_order=True).agg(qb=c("passer_id").first()).rename({"receiver_id": "id"})
for col, label in (("r_open", "open"), ("r_uncatch", "uncatchable")):
    r = rates("receiver_id", col, 30)
    nxt = r.select("id", season=c("season") - 1, y="v", n_y="n")
    j = r.join(nxt, on=["id", "season"]).join(main, on=["id", "season"])
    j = j.join(main.select("id", season=c("season") - 1, qb_new="qb"), on=["id", "season"])
    tot = t.group_by("passer_id", "season").agg(s=c(col).sum(), n=pl.len())
    pair = t.group_by("passer_id", "receiver_id", "season").agg(ps=c(col).sum(), pn=pl.len())
    j = j.join(tot.rename({"passer_id": "qb_new"}), on=["qb_new", "season"], how="inner")
    j = j.join(pair.rename({"passer_id": "qb_new", "receiver_id": "id"}), on=["qb_new", "id", "season"], how="left").with_columns(c("ps", "pn").fill_null(0))
    j = j.filter(c("n") - c("pn") >= 0).with_columns(other=(c("s") - c("ps")) / (c("n") - c("pn")))
    # `n` above is the receiver's targets; the passer's is `n_right`
    j = j.with_columns(other=(c("s") - c("ps")) / (c("n_right") - c("pn")), w=1 / (1 / c("n") + 1 / c("n_y"))).filter(c("n_right") - c("pn") >= 100)
    j = j.filter(c("qb") != c("qb_new")).sort("id", "season")
    fit(j.select("id", "season", "v", "other", "y", "w"), f"{label}, new passer")

print("\nthe coverage unit: does a defense's allowed open rate repeat (odd against even weeks, and season to season)?")
d = t.group_by("opponent", "season", (c("week") % 2).alias("half")).agg(v=c("r_open").mean())
w_ = d.filter(c("half") == 0).join(d.filter(c("half") == 1), on=["opponent", "season"], suffix="_b")
s_ = t.group_by("opponent", "season").agg(v=c("r_open").mean())
s_ = s_.join(s_.select("opponent", season=c("season") - 1, y="v"), on=["opponent", "season"])
for label, a, b, g in (("split half", w_["v"], w_["v_b"], w_["opponent"]), ("next season", s_["v"], s_["y"], s_["opponent"])):
    a, b = a.to_numpy(), b.to_numpy()

    def corr(wt, a=a, b=b):
        ma, mb = np.average(a, weights=wt), np.average(b, weights=wt)
        return np.average((a - ma) * (b - mb), weights=wt) / np.sqrt(np.average((a - ma) ** 2, weights=wt) * np.average((b - mb) ** 2, weights=wt))

    print(f"  {label}: r {fmt(boot(g.to_numpy(), corr))}")
