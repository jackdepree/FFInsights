"""H304: what makes a good rookie receiver is skill (hands, balance, routes), not body (2018-2022).

Each rookie WR's games are dealt alternately into two halves. Skills or body from one half
forecast his yards a passing snap in the other, beside his draft slot, leaving one rookie out.
Hands = drops a target (catchable balls are only charted from 2022, so all targets); balance =
broken tackles a catch and yards after the catch over our expectation; routes = Next Gen
separation (only games where he got enough targets)."""

from common import boot, c, fmt, np, paths, pl, table

SEASONS = list(range(2018, 2023))
MIN_TARGETS = 30

t = table("targets").filter(c("season").is_in(SEASONS))
sn = table("snaps").filter(c("season").is_in(SEASONS) & (c("position") == "WR"))
who = table("players")
raw = paths.DATA / "raw" / "nflverse"
info = (
    pl.scan_parquet(raw / "players" / "players.parquet")
    .filter(c("rookie_season").is_in(SEASONS) & (c("position") == "WR") & c("gsis_id").is_not_null())
    .select("gsis_id", "pfr_id", season=c("rookie_season").cast(pl.Int32))
    .collect()
)
pfr = []
for s in SEASONS:
    for f in (raw / "pfr_week_rec" / f"season={s}").glob("*.parquet"):
        pfr.append(pl.scan_parquet(f).filter((c("season") == s) & (c("game_type") == "REG")).select("game_id", pfr_id="pfr_player_id", drops="receiving_drop", broken="receiving_broken_tackles").collect())
pfr = pl.concat(pfr).join(info.select("gsis_id", "pfr_id"), on="pfr_id")
ng = (
    pl.scan_parquet(raw / "ngs_receiving" / "ngs_receiving.parquet")
    .filter(c("season").is_in(SEASONS) & (c("season_type") == "REG") & (c("week") > 0))
    .select(c("season").cast(pl.Int32), c("week").cast(pl.Int32), gsis_id="player_gsis_id", sep="avg_separation", ngt="targets")
    .collect()
)

games = sn.group_by("gsis_id", "season", "game_id", "week").agg(snaps=pl.len())
games = games.join(info.select("gsis_id", "season"), on=["gsis_id", "season"], how="semi")
tg = t.group_by(gsis_id=c("receiver_id"), game_id=c("game_id")).agg(
    tgt=pl.len(), catches=c("complete").sum(), yards=c("yards").sum(),
    yacoe=(c("yac") - c("pcf_xyac")).filter(c("complete") == 1).sum(), nyac=((c("complete") == 1) & c("pcf_xyac").is_not_null()).sum())
games = games.join(tg, on=["gsis_id", "game_id"], how="left").with_columns(c("tgt", "catches", "yards", "yacoe", "nyac").fill_null(0))
games = games.join(pfr.select("gsis_id", "game_id", "drops", "broken"), on=["gsis_id", "game_id"], how="left").with_columns(c("drops", "broken").fill_null(0))
games = games.join(ng, on=["gsis_id", "season", "week"], how="left")
games = games.sort("gsis_id", "week").with_columns(half=(pl.int_range(pl.len()).over("gsis_id", "season")) % 2)
half = games.group_by("gsis_id", "season", "half").agg(
    snaps=c("snaps").sum(), tgt=c("tgt").sum(), catches=c("catches").sum(), yards=c("yards").sum(),
    drops=c("drops").sum(), broken=c("broken").sum(), yacoe=c("yacoe").sum(), nyac=c("nyac").sum(),
    sep=(c("sep") * c("ngt")).sum(), ngt=c("ngt").filter(c("sep").is_not_null()).sum())  # fmt: skip
half = half.with_columns(
    ypsnap=c("yards") / c("snaps"),
    drop=c("drops") / c("tgt"),
    brk=c("broken") / c("catches"),
    yacoe=c("yacoe") / c("nyac"),
    sep=c("sep") / c("ngt"),
)
total = half.group_by("gsis_id", "season").agg(all_tgt=c("tgt").sum(), halves=pl.len())
total = total.filter((c("all_tgt") >= MIN_TARGETS) & (c("halves") == 2))
half = half.join(total, on=["gsis_id", "season"])
SKILLS, BODY = ["drop", "brk", "yacoe", "sep"], ["height", "weight", "forty"]
half = half.join(who.select("gsis_id", "height", "weight", "forty", "draft_slot"), on="gsis_id")
half = half.with_columns(slot=c("draft_slot").fill_null(260).cast(pl.Float64).log())

# one row a rookie per direction: inputs from half a, outcome from half b
rows = []
for a, b in ((0, 1), (1, 0)):
    x = half.filter(c("half") == a).select("gsis_id", "season", "slot", *SKILLS, *BODY)
    y = half.filter(c("half") == b).select("gsis_id", "season", y="ypsnap", w="snaps")
    rows.append(x.join(y, on=["gsis_id", "season"]).with_columns(a=pl.lit(a)))
d = pl.concat(rows)
d = d.filter(pl.all_horizontal([c(x).is_not_null() & c(x).is_not_nan() for x in (*SKILLS, *BODY, "y")])).sort("gsis_id", "a")
ids = d["gsis_id"].to_numpy()
uid, inv = np.unique(ids.astype(str), return_inverse=True)
print(f"{len(uid)} rookie WRs with {MIN_TARGETS}+ targets and a forty, 2018-2022 ({d.height} half-rows)")
y, w = d["y"].to_numpy(), d["w"].to_numpy().astype(float)


def errors(cols: list[str], y: np.ndarray, X: np.ndarray | None = None) -> np.ndarray:
    """Leave one rookie out; ridge on standardized inputs; weighted squared errors."""
    X = d.select(cols).to_numpy().astype(float) if X is None else X
    e = np.zeros(len(y))
    for k in range(len(uid)):
        tr, te = inv != k, inv == k
        mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-12
        Z = (X - mu) / sd
        ym = np.average(y[tr], weights=w[tr])
        wn = w[tr] / w[tr].mean()
        beta = np.linalg.solve(Z[tr].T @ (wn[:, None] * Z[tr]) + np.eye(X.shape[1]), Z[tr].T @ (wn * (y[tr] - ym)))
        e[te] = w[te] * (y[te] - ym - Z[te] @ beta) ** 2
    return e


def run(y: np.ndarray, skill_X: np.ndarray | None = None, body_X: np.ndarray | None = None):
    base = errors(["slot"], y)
    s = errors(["slot", *SKILLS], y, skill_X)
    b = errors(["slot", *BODY], y, body_X)
    return base, s, b


base, es, eb = run(y)


def gain(e):
    return lambda wt: 100 * (1 - (wt * e).sum() / (wt * base).sum())


print(f"error removed beside draft slot: skills {fmt(boot(ids, gain(es)), '%', 2)}; body {fmt(boot(ids, gain(eb)), '%', 2)}")
real = 100 * (eb.sum() - es.sum()) / base.sum()
print(f"skills less body: {fmt(boot(ids, lambda wt: 100 * (wt * (eb - es)).sum() / (wt * base).sum()), '%', 2)}")
for x in (*SKILLS, *BODY):
    e = errors(["slot", x], y)
    print(f"  {x} alone: {100 * (1 - e.sum() / base.sum()):+.2f}%")

# shuffled copies: the rookies' inputs handed to other rookies (both halves move together)
rng = np.random.default_rng(1)
Xs, Xb = d.select(["slot", *SKILLS]).to_numpy().astype(float), d.select(["slot", *BODY]).to_numpy().astype(float)


def shuffled(X):
    perm = rng.permutation(len(uid))
    row = {(k, a): i for i, (k, a) in enumerate(zip(inv, d["a"].to_list()))}
    src = [row.get((perm[k], a), row.get((perm[k], 1 - a))) for k, a in zip(inv, d["a"].to_list())]
    out = X[src].copy()
    out[:, 0] = X[:, 0]
    return out


cop_s, cop_b = [], []
for _ in range(99):
    cop_s.append(100 * (1 - errors([], y, shuffled(Xs)).sum() / base.sum()))
    cop_b.append(100 * (1 - errors([], y, shuffled(Xb)).sum() / base.sum()))
g_s, g_b = 100 * (1 - es.sum() / base.sum()), 100 * (1 - eb.sum() / base.sum())
print(f"shuffled: skills {g_s:+.2f}% beats {sum(g_s > x for x in cop_s)} of 99 (copies' 95th {np.quantile(cop_s, .95):+.2f}%); "
      f"body {g_b:+.2f}% beats {sum(g_b > x for x in cop_b)} of 99 (95th {np.quantile(cop_b, .95):+.2f}%)")

# planted: an outcome that really leans on separation, then really on weight
for name, col in (("separation", "sep"), ("weight", "weight")):
    v = d[col].to_numpy().astype(float)
    py = y + 0.5 * y.std() * (v - v.mean()) / v.std()
    pb, ps, pbd = run(py)
    print(f"planted 0.5 sd of {name}: skills remove {100 * (1 - ps.sum() / pb.sum()):+.1f}%, body {100 * (1 - pbd.sum() / pb.sum()):+.1f}%")
