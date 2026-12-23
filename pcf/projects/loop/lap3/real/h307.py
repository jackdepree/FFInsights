"""H307: some credit is the role's, and the replacement inherits it (WRs, 2018-2022).

A starter (60%+ of his team's dropbacks over its last three games, week 4 on) takes no passing
snap; the replacement is the WR teammate whose share rose most over his own usual (15 points or
more). His credit a passing snap in those games, less his usual in the starter's games, is set on
the gap between the starter's usual and his. 0 = he stays himself; 1 = he inherits it all. Fake
dates (games the starter played) carry the same noise bias and are the null.

Roles are stand-ins (free data has no alignment): deep = the starter's average throw depth in the
top third of WRs that season; slot = bottom third; outside = the middle."""

from common import boot, c, fmt, np, pl, table, wls

SEASONS = list(range(2018, 2023))
K = 150.0

sn = table("snaps").filter(c("season").is_in(SEASONS) & (c("position") == "WR"))
db = table("judge/dropbacks").filter(c("season").is_in(SEASONS))
t = table("targets").filter(c("season").is_in(SEASONS))

played = sn.group_by("gsis_id", "season", "week", "team").agg(n=pl.len())
games = db.group_by("team", "season", "week").agg(ndb=pl.len())
grid = games.join(played.select("gsis_id", "season", "team").unique(), on=["team", "season"])
grid = grid.join(played, on=["gsis_id", "season", "week", "team"], how="left").with_columns(n=c("n").fill_null(0))
tg = t.group_by(gsis_id=c("receiver_id"), season=c("season"), week=c("week")).agg(
    yds=c("yards").sum(), pts=c("epa").sum(), tgt=pl.len(), air=c("air_yards").sum(), nair=c("air_yards").count())
grid = grid.join(tg, on=["gsis_id", "season", "week"], how="left").with_columns(c("yds", "pts", "tgt", "air", "nair").fill_null(0))
grid = grid.sort("gsis_id", "team", "season", "week").with_columns(sh=c("n") / c("ndb"))
grid = grid.with_columns(prior=c("sh").shift(1).rolling_mean(3).over("gsis_id", "team", "season"))

dep = grid.group_by("gsis_id", "season").agg(dp=c("air").sum() / c("nair").sum(), nt=c("tgt").sum()).filter(c("nt") >= 20)
cut = dep.group_by("season").agg(lo=c("dp").quantile(1 / 3), hi=c("dp").quantile(2 / 3))
dep = dep.join(cut, on="season").with_columns(role=pl.when(c("dp") >= c("hi")).then(pl.lit("deep")).when(c("dp") <= c("lo")).then(pl.lit("slot (short)")).otherwise(pl.lit("outside")))
role = dict(zip(zip(dep["gsis_id"], dep["season"]), dep["role"]))
pos_mean = grid.group_by("season").agg(yds=c("yds").sum() / c("n").sum(), pts=c("pts").sum() / c("n").sum())
mean = {r["season"]: r for r in pos_mean.to_dicts()}

rows = {}  # (gsis, team, season) -> {week: row}
for r in grid.to_dicts():
    rows.setdefault((r["gsis_id"], r["team"], r["season"]), {})[r["week"]] = r
mates = {}
for g, team, s in rows:
    mates.setdefault((team, s), []).append(g)


def usual(g, team, s, weeks, key):
    w = rows[(g, team, s)]
    n = sum(w[k]["n"] for k in weeks)
    v = sum(w[k][key] for k in weeks)
    return (v + K * mean[s][key]) / (n + K), n


pairs = {}
for (g, team, s), weeks in rows.items():
    for wk, r in weeks.items():
        if not (wk > 3 and r["n"] == 0 and r["prior"] is not None and r["prior"] >= 0.6):
            continue
        played_by_starter = [k for k, x in weeks.items() if x["n"] > 0]
        best = None
        for m in mates[(team, s)]:
            mw = rows[(m, team, s)]
            if m == g or wk not in mw or mw[wk]["n"] == 0:
                continue
            base = [mw[k]["sh"] for k in played_by_starter if k in mw]
            if len(base) < 3:
                continue
            rise = mw[wk]["sh"] - float(np.mean(base))
            if rise >= 0.15 and (best is None or rise > best[0]):
                best = (rise, m)
        if best:
            pairs.setdefault((g, team, s, best[1]), []).append(wk)

keys = sorted(pairs)
pid = np.array([k[3] for k in keys])
team_ = np.array([k[1] for k in keys])
season_ = np.array([k[2] for k in keys])
roles = np.array([role.get((k[0], k[2]), "too few targets") for k in keys])
print(f"{len(keys)} starter-replacement pairs, {sum(len(v) for v in pairs.values())} games, {len(set(pid))} replacements")


def build(weeks_of, metric: str):
    """y (rep in the games less usual), x (starter usual less rep usual), w."""
    y, x, w = [], [], []
    for k in keys:
        g, team, s, m = k
        ev = weeks_of[k]
        with_starter = [wk for wk, r in rows[(g, team, s)].items() if r["n"] > 0 and wk not in ev]
        own_weeks = [wk for wk in with_starter if wk in rows[(m, team, s)] and rows[(m, team, s)][wk]["n"] > 0]
        a, _ = usual(g, team, s, [wk for wk, r in rows[(g, team, s)].items() if r["n"] > 0 and wk not in ev], metric)
        o, _ = usual(m, team, s, own_weeks, metric)
        v = sum(rows[(m, team, s)][wk][metric] for wk in ev)
        n = sum(rows[(m, team, s)][wk]["n"] for wk in ev)
        y.append(v / n - o)
        x.append(a - o)
        w.append(n)
    return np.array(y), np.array(x), np.array(w, float)


def fake(seed: int):
    rng = np.random.default_rng(seed)
    out = {}
    for k in keys:
        g, team, s, m = k
        ok = [wk for wk, r in rows[(g, team, s)].items() if r["n"] > 0 and wk > 3 and wk in rows[(m, team, s)] and rows[(m, team, s)][wk]["n"] > 0]
        ok = sorted(ok)
        n = min(len(pairs[k]), max(len(ok) - 3, 0))
        out[k] = sorted(rng.choice(ok, n, replace=False).tolist()) if n else []
    return out


def slope(y, x, w, wt, mask):
    return float(wls(x[mask], y[mask], (w * wt)[mask])[1])


fakes = [fake(100 + i) for i in range(19)]
usable = np.array([all(len(f[k]) for f in fakes) for k in keys])
groups = {"all": usable} | {r: usable & (roles == r) for r in ("deep", "slot (short)", "outside")}
groups |= {"LA slot (McVay)": usable & (team_ == "LA") & (roles == "slot (short)"), "KC deep (Reid)": usable & (team_ == "KC") & (roles == "deep")}
groups |= {"LA any role (McVay)": usable & (team_ == "LA"), "KC any role (Reid)": usable & (team_ == "KC")}
for metric, label in (("yds", "yards a passing snap"), ("pts", "points a passing snap")):
    y, x, w = build(pairs, metric)
    fk = []
    for f in fakes:
        k_weeks = {k: (f[k] if f[k] else pairs[k]) for k in keys}
        fk.append(build(k_weeks, metric))
    print(f"\n{label}")
    for name, m in groups.items():
        if m.sum() < 6:
            print(f"  {name}: {int(m.sum())} pairs, too few")
            continue
        real = slope(y, x, w, np.ones(len(y)), m)
        null = [slope(*f, np.ones(len(y)), m) for f in fk]
        b = boot(pid[m], lambda wt, y=y, x=x, w=w, m=m: slope(y[m], x[m], w[m], wt, np.ones(int(m.sum()), bool)), 1000)
        print(f"  {name}: {int(m.sum())} pairs, weight {fmt(b)}; fake dates {np.mean(null):+.3f} (highest {max(null):+.3f}); "
              f"real beats {sum(real > v for v in null)} of 19; real less fake {real - np.mean(null):+.3f}")
    # planted: the replacement really moves a share of the way, on the first fake dates
    yf, xf, wf = fk[0]
    for share in (0.0, 0.5, 1.0):
        py = yf + share * xf
        got = slope(py, xf, wf, np.ones(len(py)), usable) - slope(yf, xf, wf, np.ones(len(py)), usable)
        b = boot(pid[usable], lambda wt: slope(py[usable], xf[usable], wf[usable], wt, np.ones(int(usable.sum()), bool)), 500)
        print(f"  planted {share} on fake dates: weight {fmt(b)}, {got:+.3f} over nothing planted")
