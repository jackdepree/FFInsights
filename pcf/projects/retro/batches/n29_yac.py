# ruff: noqa: E501
"""N29: H311 (a short pass that goes a long way is mostly the receiver's). Rules: N29_bets.md.
Writes n29_yac.txt."""

from __future__ import annotations

import numpy as np
from n29_common import SEED, Out, boot, c, corr, pl, r_txt
from n29_measures import short_catches

out = Out("n29_yac")
MIN = 25
d = short_catches().select(
    "season", r="receiver_player_id", q="passer", team="posteam", y="yac_oe", g="g20_oe"
)
d = d.with_columns(y=c("y") - c("y").mean().over("season"), g=c("g") - c("g").mean().over("season"))


def frame(x: pl.DataFrame, v: str) -> pl.DataFrame:
    """Adjacent player-seasons with MIN+ short catches each: his value next and last season, his teams, and the last
    season of the others on his next team (all their catches) and of his next passer (to others)."""
    main = (
        x.group_by("season", "r", "team", "q")
        .len()
        .sort(["len", "team", "q"], descending=[True, False, False])
    )
    team = (
        main.group_by("season", "r", "team")
        .agg(len=c("len").sum())
        .sort(["len", "team"], descending=[True, False])
        .group_by("season", "r", maintain_order=True)
        .first()
    )
    qb = (
        main.group_by("season", "r", "q")
        .agg(len=c("len").sum())
        .sort(["len", "q"], descending=[True, False])
        .group_by("season", "r", maintain_order=True)
        .first()
    )
    ps = (
        x.group_by("season", "r")
        .agg(v=c(v).mean(), n=pl.len())
        .join(team.drop("len"), on=["season", "r"])
        .join(qb.drop("len"), on=["season", "r"])
        .filter(c("n") >= MIN)
    )
    pairs = ps.join(
        ps.select("r", season=c("season") - 1, v2="v", team2="team", q2="q"), on=["season", "r"]
    )
    for key, col in (("team", "other"), ("q", "passer")):
        tot = x.group_by("season", key).agg(s=c(v).sum(), k=pl.len())
        own = x.group_by("season", key, "r").agg(os=c(v).sum(), ok=pl.len())
        pairs = pairs.join(tot.rename({key: f"{key}2"}), on=["season", f"{key}2"], how="left")
        pairs = pairs.join(own.rename({key: f"{key}2"}), on=["season", f"{key}2", "r"], how="left")
        pairs = pairs.with_columns(
            ((c("s") - c("os").fill_null(0)) / (c("k") - c("ok").fill_null(0))).alias(col)
        ).drop("s", "k", "os", "ok")
    return pairs.with_columns(moved=c("team") != c("team2")).sort("season", "r")


def fit(a: np.ndarray, b: np.ndarray, y: np.ndarray) -> np.ndarray:
    X = np.column_stack([np.ones(len(y)), a, b])
    return np.linalg.lstsq(X, y, rcond=None)[0][1:]


def share_of(k: np.ndarray) -> float:
    a, b = max(k[0], 0.0), max(k[1], 0.0)
    return a / (a + b) if a + b > 0 else float("nan")


def read(p: pl.DataFrame, other: str, draws: int = 2000) -> dict:
    p = p.drop_nulls([other]).filter(c(other).is_not_nan())
    a, b, y = p["v"].to_numpy(), p[other].to_numpy(), p["v2"].to_numpy()
    k = fit(a, b, y)
    u, inv = np.unique(p["r"].to_numpy(), return_inverse=True)
    rows = [np.flatnonzero(inv == i) for i in range(len(u))]
    rng = np.random.default_rng(SEED)
    diffs, shares = [], []
    for _ in range(draws):
        i = np.concatenate([rows[j] for j in rng.integers(0, len(u), len(u))])
        kk = fit(a[i], b[i], y[i])
        diffs.append(kk[0] - kk[1])
        shares.append(share_of(kk))
    lo, hi = np.quantile(diffs, [0.05, 0.95])
    slo, shi = np.nanquantile(shares, [0.05, 0.95])
    return {"a": k[0], "b": k[1], "diff": k[0] - k[1], "lo": lo, "hi": hi, "share": share_of(k), "slo": slo, "shi": shi,
            "n": len(y), "sa": k[0] * a.std(), "sb": k[1] * b.std()}  # fmt: skip


def line(x: dict) -> str:
    return (f"own {x['a']:+.3f}, others {x['b']:+.3f}; own - others {x['diff']:+.3f} (90% {x['lo']:+.3f} to {x['hi']:+.3f}); "
            f"his share {x['share']:.0%} (90% {x['slo']:.0%} to {x['shi']:.0%}), n={x['n']}; "
            f"per sd of each: own {x['sa']:+.3f}, others {x['sb']:+.3f} yards")  # fmt: skip


real = frame(d, "y")
movers = real.filter(c("moved"))
out(
    f"player-season pairs {real.height}, movers {movers.height}; sd of a season's value {real['v'].std():.2f} yards a short catch"
)

# ---- planted checks first: fake traits added to every catch of a copy with the within-season link destroyed
rng = np.random.default_rng(SEED)
seasons = d["season"].to_numpy()


def scrambled() -> np.ndarray:
    y = d["y"].to_numpy().copy()
    for s in np.unique(seasons):
        i = np.flatnonzero(seasons == s)
        y[i] = y[rng.permutation(i)]
    return y


_, ri = np.unique(d["r"].to_numpy(), return_inverse=True)
_, ti = np.unique(d["team"].to_numpy(), return_inverse=True)
DRAWS = 100
for label, idx in (
    ("nothing planted", None),
    ("receiver trait sd 0.5", ri),
    ("team trait sd 0.5 (kept across seasons)", ti),
):
    held, ks = 0, []
    for _ in range(DRAWS):
        y = scrambled()
        if idx is not None:
            y = y + rng.normal(0, 0.5, idx.max() + 1)[idx]
        r = read(frame(d.with_columns(y=pl.Series(y)), "y").filter(c("moved")), "other", draws=300)
        held += r["lo"] > 0
        ks.append((r["a"], r["b"]))
    a_m, b_m = np.mean(ks, axis=0)
    out(
        f"planted [{label}]: mean own {a_m:+.3f}, others {b_m:+.3f}; rule holds {held} of {DRAWS} draws"
    )

# ---- real
out("\n== yards after the catch over expected, short completions")
for label, p in (
    ("movers (the rule)", movers),
    ("stayers", real.filter(~c("moved"))),
    ("everyone", real),
):
    out(f"  {label}: {line(read(p, 'other'))}")
    out(f"     season to season {r_txt(p['v'].to_numpy(), p['v2'].to_numpy(), p['r'].to_numpy())}")
out(
    f"  second reading, the new passer's last season in place of the team, movers: {line(read(movers, 'passer'))}"
)
out(
    f"  second reading, everyone who changed main passer: {line(read(real.filter(c('q') != c('q2')), 'passer'))}"
)
out("  movers' pairs by the first season: " + " ".join(
    f"{s % 100:02d}:{corr(m['v'], m['v2']):+.2f}({m.height})" for (s,), m in movers.sort('season').group_by('season', maintain_order=True)))  # fmt: skip

out("\n== the rate of 20+ yard gains over expected")
g = frame(d, "g").filter(c("moved"))
r = read(g, "other")
out(f"  movers: {line(r)}")
out(f"  season to season, movers {r_txt(g['v'].to_numpy(), g['v2'].to_numpy(), g['r'].to_numpy())}")
a, b = movers["v"].to_numpy(), movers["v2"].to_numpy()
lo, hi = boot(lambda i: corr(a[i], b[i]), movers["r"].to_numpy())
out(f"\nmovers' repeat of the main measure {corr(a, b):+.3f} ({lo:+.3f} to {hi:+.3f})")
out.save()
