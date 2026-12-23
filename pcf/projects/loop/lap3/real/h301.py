"""H301: defenders lined up close in man coverage bring the deep shot and the huge gain (2018-2022).

"Lined up close" is the receiver's Next Gen cushion that game below his own season mean; "man" is
the coverage on the throw itself. A target's depth is read against the league's average for its
down, distance and field spot, and compared within one receiver-season (his depth role held)."""

from common import boot, c, fmt, np, paths, pl, table

SEASONS = range(2018, 2023)

t = table("targets").filter(c("season").is_in(list(SEASONS)) & (c("rec_position") == "WR") & c("man").is_not_null() & c("air_yards").is_not_null())
ng = (
    pl.scan_parquet(paths.DATA / "raw" / "nflverse" / "ngs_receiving" / "ngs_receiving.parquet")
    .filter(c("season").is_in(list(SEASONS)) & (c("season_type") == "REG") & (c("week") > 0))
    .select(c("season").cast(pl.Int32), c("week").cast(pl.Int32), receiver_id="player_gsis_id", cushion="avg_cushion")
    .collect()
    .drop_nulls()
)
ng = ng.with_columns(dev=c("cushion") - c("cushion").mean().over("receiver_id", "season"))
sit = ["season", "down", (c("ydstogo") // 4).clip(0, 4).alias("tg"), (c("yardline_100") // 20).alias("yl")]
t = t.with_columns(huge=((c("complete") == 1) & (c("yards") >= 40)).cast(pl.Float64), deep=(c("air_yards") >= 20).cast(pl.Float64))
t = t.with_columns([(c(x) - c(x).mean().over(sit)).alias(f"r_{x}") for x in ("air_yards", "huge", "deep")])
n_all = t.height
t = t.join(ng, on=["season", "week", "receiver_id"], how="inner")
print(f"targets with a cushion that game: {t.height:,} of {n_all:,} WR targets; man on {t['man'].mean():.0%}")

group = t.select("receiver_id", "season").with_columns(g=pl.concat_str("receiver_id", pl.lit("-"), c("season").cast(pl.String)))["g"]
_, inv = np.unique(group.to_numpy().astype(str), return_inverse=True)
ids = t["receiver_id"].to_numpy()


def diff(y: np.ndarray, flag: np.ndarray, w: np.ndarray) -> float:
    """Flagged less unflagged within each receiver-season, weighted by n1*n0/(n1+n0)."""
    k = inv.max() + 1
    n1, n0 = np.bincount(inv, w * flag, k), np.bincount(inv, w * ~flag, k)
    s1, s0 = np.bincount(inv, w * y * flag, k), np.bincount(inv, w * y * ~flag, k)
    ok = (n1 > 0) & (n0 > 0)
    h = n1[ok] * n0[ok] / (n1[ok] + n0[ok])
    return float((h * (s1[ok] / n1[ok] - s0[ok] / n0[ok])).sum() / h.sum())


close = t["dev"].to_numpy() < 0
man = t["man"].to_numpy() == 1
flags = {"close AND man (the hunch)": close & man, "man alone": man, "close alone": close}
outs = {"depth of throw, yards": "r_air_yards", "deep throw (20+) chance": "r_deep", "40+ yard catch chance": "r_huge"}
for name, f in flags.items():
    print(f"\n{name}: {f.sum():,} targets")
    for label, col in outs.items():
        y = t[col].to_numpy()
        print(f"  {label}: {fmt(boot(ids, lambda w, y=y, f=f: diff(y, f, w), 1000), d=4)}")

print("\nclose AND man against close-or-not within man targets only (does lining up close add to man?)")
m_ids, m_inv = ids[man], inv[man]
for label, col in outs.items():
    y = t[col].to_numpy()[man]
    f = close[man]

    def d2(w, y=y, f=f):
        k = inv.max() + 1
        n1, n0 = np.bincount(m_inv, w * f, k), np.bincount(m_inv, w * ~f, k)
        ok = (n1 > 0) & (n0 > 0)
        h = n1[ok] * n0[ok] / (n1[ok] + n0[ok])
        a = np.bincount(m_inv, w * y * f, k)[ok] / n1[ok]
        b = np.bincount(m_inv, w * y * ~f, k)[ok] / n0[ok]
        return float((h * (a - b)).sum() / h.sum())

    print(f"  {label}: {fmt(boot(m_ids, d2, 1000), d=4)}")

# shuffled copies: the flag moved around within each receiver-season
f = flags["close AND man (the hunch)"]
rng = np.random.default_rng(1)
order = np.argsort(inv, kind="stable")
for label, col in outs.items():
    y = t[col].to_numpy()
    real = diff(y, f, np.ones(len(y)))
    cop = []
    for _ in range(199):
        sh = np.empty_like(f)
        sh[order] = f[np.lexsort((rng.random(len(f)), inv))]
        cop.append(diff(y, sh, np.ones(len(y))))
    print(f"shuffled, {label}: real {real:+.4f}, copies 2.5-97.5% {np.quantile(cop, .025):+.4f} to {np.quantile(cop, .975):+.4f}, beats {sum(real > x for x in cop)} of 199")

# planted: flagged throws deeper by 1 yard, and 40+ catches 1 point likelier
for label, col, add in (("depth, planted +1.0 yard", "r_air_yards", 1.0), ("40+ catch, planted +0.010", "r_huge", 0.010)):
    y = t[col].to_numpy()
    sh = np.empty_like(f)
    sh[order] = f[np.lexsort((rng.random(len(f)), inv))]
    base = y + add * sh
    print(f"{label} on a shuffled flag: found {fmt(boot(ids, lambda w: diff(base, sh, w), 500), d=4)}; nothing planted: {diff(y, sh, np.ones(len(y))):+.4f}")
