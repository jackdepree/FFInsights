"""PLAN2 part B (METHOD2.md): lineup credit from filled lineups against true ones.
python part_b.py <cache dir> > part_b.txt

The filled lineups and position groups are part one's (branch claude/older-seasons-96c491), only read."""

# ruff: noqa: E501, E731
from __future__ import annotations

import sys
from pathlib import Path

from common2 import FR, c, out, pl, read  # sets threads and the seal before numpy loads

import numpy as np  # noqa: I001
import scipy.sparse as sp
from scipy.linalg import cho_factor, cho_solve

CACHE = Path(sys.argv[1])
CACHE.mkdir(parents=True, exist_ok=True)
OLDER = Path("C:/Users/jacka/Documents/GitHub/FFInsights/.claude/worktrees/older-seasons-96c491/pcf/data/older-seasons")
ALPHA, MIN, NB = 3000.0, 500.0, 2000
FILLS = {"filled chance": "p_sequence", "filled likeliest 11": "likeliest_sequence", "filled snap-matched 11": "best_sequence", "snap share": "p_share"}
PRIMARY = "filled chance"


def plays(s: int) -> pl.DataFrame:
    p = read("pbp", s, ["season_type", "game_id", "play_id", "play_type", "down", "ydstogo", "yardline_100", "epa", "yards_gained", "posteam", "defteam"])
    p = p.filter((c("season_type") == "REG") & c("play_type").is_in(["pass", "run"]) & c("epa").is_not_null() & c("down").is_not_null() & c("yards_gained").is_not_null())
    return p.with_columns(c("play_id").cast(pl.Int64), c("posteam").replace(FR), c("defteam").replace(FR)).sort("game_id", "play_id")


def true_cells(s: int, P: pl.DataFrame) -> pl.DataFrame:
    """(game_id, play_id, side, gsis_id, team, w=1) for plays with 11 a side."""
    part = read("participation", s, ["nflverse_game_id", "play_id", "offense_players", "defense_players"])
    part = part.select(game_id="nflverse_game_id", play_id=c("play_id").cast(pl.Int64), o=c("offense_players").str.split(";"), d=c("defense_players").str.split(";"))
    D = P.join(part.filter((c("o").list.len() == 11) & (c("d").list.len() == 11)), on=["game_id", "play_id"], how="inner")
    both = [D.select("game_id", "play_id", side=pl.lit(side), gsis_id=c(col), team=c(t)).explode("gsis_id")
            for side, col, t in (("offense", "o", "posteam"), ("defense", "d", "defteam"))]  # fmt: skip
    return pl.concat(both).with_columns(w=pl.lit(1.0))


def filled_cells(s: int) -> pl.DataFrame:
    t = pl.read_parquet(OLDER / "filled" / f"H_{s}.parquet", columns=["game_id", "play_id", "side", "gsis_id", "team", *FILLS.values()])
    return t.with_columns(c("play_id").cast(pl.Int64), c("team").replace(FR))


def groups() -> pl.DataFrame:
    g = [pl.read_parquet(OLDER / "base" / f"{s}.parquet", columns=["gsis_id", "group"]).with_columns(season=pl.lit(s, pl.Int64)) for s in range(2013, 2025)]
    g = pl.concat(g).group_by("gsis_id", "season", "group").len().sort(["gsis_id", "season", "len", "group"], descending=[False, False, True, False])
    return g.unique(["gsis_id", "season"], keep="first", maintain_order=True).drop("len")


class Design:
    """One season, one lineup source: the ridge's left side, factorised once."""

    def __init__(self, P: pl.DataFrame, cells: pl.DataFrame, col: str):
        cells = cells.join(P.select("game_id", "play_id", row=pl.int_range(pl.len())), on=["game_id", "play_id"], how="inner")
        cells = cells.select("row", "side", "gsis_id", "team", w=c(col).cast(pl.Float64)).filter(c("w") > 0)
        self.players = cells.select("side", "gsis_id").unique().sort("side", "gsis_id")
        cells = cells.join(self.players.with_row_index("col"), on=["side", "gsis_id"], how="left")
        sign = np.where(cells["side"].to_numpy() == "offense", 1.0, -1.0)
        n, k = P.height, self.players.height
        self.X = sp.csr_matrix((cells["w"].to_numpy() * sign, (cells["row"].to_numpy(), cells["col"].to_numpy())), shape=(n, k))
        self.sign = np.where(self.players["side"].to_numpy() == "offense", 1.0, -1.0)
        mean = np.asarray(self.X.mean(0)).ravel()
        A = (self.X.T @ self.X).toarray() - n * np.outer(mean, mean)
        A[np.diag_indices(k)] += ALPHA
        self.fac = cho_factor(A)
        self.n, self.mean = n, mean
        team = cells.group_by("side", "gsis_id", "team").agg(w=c("w").sum()).sort(["side", "gsis_id", "w", "team"], descending=[False, False, True, False])
        team = team.unique(["side", "gsis_id"], keep="first", maintain_order=True).drop("w")
        snaps = cells.group_by("side", "gsis_id").agg(snaps=c("w").sum())
        self.players = self.players.join(team, on=["side", "gsis_id"], how="left", maintain_order="left").join(snaps, on=["side", "gsis_id"], how="left", maintain_order="left")

    def credit(self, y: np.ndarray) -> np.ndarray:
        """The effect on the offense's EPA (a good defender is negative)."""
        b = self.X.T @ y - self.n * self.mean * y.mean()
        return self.sign * cho_solve(self.fac, b)


G = groups()
R, keep = [], {}
for s in range(2013, 2025):
    P = plays(s)
    fc = filled_cells(s) if s <= 2018 else None
    tc = true_cells(s, P) if s >= 2016 else None
    if fc is not None:
        P = P.join(fc.select("game_id", "play_id").unique(), on=["game_id", "play_id"], how="semi")
    if tc is not None:
        P = P.join(tc.select("game_id", "play_id").unique(), on=["game_id", "play_id"], how="semi")
    P = P.sort("game_id", "play_id")
    sources = ({"true": (tc, "w")} if tc is not None else {}) | ({k: (fc, v) for k, v in FILLS.items()} if fc is not None else {})
    for src, (cells, col) in sources.items():
        d = Design(P, cells, col)
        R.append(d.players.with_columns(src=pl.lit(src), season=pl.lit(s, pl.Int64), credit=pl.Series(d.credit(P["epa"].to_numpy()))))
        if 2016 <= s <= 2018 and src in ("true", PRIMARY, "snap share"):
            keep[(s, src)] = (d, P)
    out(f"  {s}: {P.height:,} plays; sources {', '.join(sources)}")
R = pl.concat(R).join(G, left_on=["gsis_id", "season"], right_on=["gsis_id", "season"], how="left", maintain_order="left")
R = R.with_columns(c("group").fill_null("?")).sort("src", "season", "side", "gsis_id")
R.write_parquet(CACHE / "credit.parquet")
KEY = ["gsis_id", "side", "season"]


def within(t: pl.DataFrame, *cols: str) -> pl.DataFrame:
    return t.with_columns([(c(x) - c(x).mean().over("season", "side", "group")).alias(x) for x in cols])


def pairs(t: pl.DataFrame) -> pl.DataFrame:
    """Season s joined to s+1 for rows already filtered and read within position."""
    nxt = t.select("gsis_id", "side", (c("season") - 1).alias("season"), *[c(x).alias(f"{x}_n") for x in t.columns if x.startswith(("v", "team"))])
    p = t.join(nxt, on=KEY, how="inner")
    return p.with_columns(mover=c("team") != c("team_n")).sort("gsis_id", "side", "season")


def own(src: str, seasons) -> pl.DataFrame:
    """One source's credit, 500+ of its own snaps, within position."""
    t = R.filter((c("src") == src) & c("season").is_in(list(seasons)) & (c("snaps") >= MIN)).with_columns(v=c("credit"), v_raw=c("credit"))
    return pairs(within(t, "v").select(*KEY, "group", "team", "v", "v_raw"))


def corr(W: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    s = W.sum(1)
    mx, my = W @ x / s, W @ y / s
    return (W @ (x * y) / s - mx * my) / np.sqrt((W @ (x * x) / s - mx**2) * (W @ (y * y) / s - my**2))


def draws(ids: np.ndarray, universe: np.ndarray | None = None, seed: int = 1) -> np.ndarray:
    """Weights (draws x rows) from resampling players."""
    universe = np.unique(ids) if universe is None else universe
    k = len(universe)
    W = np.random.default_rng(seed).multinomial(k, np.full(k, 1 / k), size=NB).astype(float)
    return W[:, np.searchsorted(universe, ids)]


def r1(x, y) -> float:
    return float(np.corrcoef(x, y)[0, 1])


def ci(p: pl.DataFrame, x: str, y: str) -> tuple[float, float, float]:
    a, b = p[x].to_numpy(), p[y].to_numpy()
    lo, hi = np.nanpercentile(corr(draws(p["gsis_id"].to_numpy()), a, b), [5, 95])
    return r1(a, b), lo, hi


def line(p: pl.DataFrame) -> str:
    cells = []
    for lab, t in (("stayers", p.filter(~c("mover"))), ("movers", p.filter(c("mover")))):
        r, lo, hi = ci(t, "v", "v_n")
        cells.append(f"{lab} {r:+.3f} ({lo:+.3f} to {hi:+.3f}; n {t.height:4d}; raw {r1(t['v_raw'], t['v_raw_n']):+.3f})")
    return "  ".join(cells)


out("\nF747 with the penalty fixed at 3000 (true lineups 2016-2024, raw credit):")
T = R.filter((c("src") == "true") & (c("snaps") >= MIN)).with_columns(v=c("credit"), v_raw=c("credit"))
p = pairs(T.select(*KEY, "group", "team", "v", "v_raw"))
for lab, t in (("stayers", p.filter(~c("mover"))), ("movers", p.filter(c("mover")))):
    out(f"  {lab}: {r1(t['v'], t['v_n']):+.3f} (n {t.height})")

out("\n=== Step 2: 2016-2018, filled against true, player by player (players with 500+ true snaps) ===")
seasons = (2016, 2017, 2018)
base = R.filter((c("src") == "true") & c("season").is_in(seasons) & (c("snaps") >= MIN)).select(*KEY, "group", "team", true=c("credit"))
for src in FILLS:
    base = base.join(R.filter(c("src") == src).select(*KEY, c("credit").alias(src)), on=KEY, how="left")
out(f"player-seasons {base.height}; missing from a fill: {sum(base[s].null_count() for s in FILLS)}")
base = base.drop_nulls()
Z = within(base, "true", *FILLS)
out(f"{'lineup':24s} {'all':>6s} {'off':>6s} {'def':>6s} | " + " ".join(f"{g:>5s}" for g in ("QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB")) + " | raw all")
match = {}
for src in FILLS:
    cells = [r1(Z["true"], Z[src])]
    cells += [r1(*Z.filter(c("side") == s).select("true", src).to_numpy().T) for s in ("offense", "defense")]
    by = []
    for g in ("QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB"):
        z = Z.filter(c("group") == g)
        by.append(f"{r1(z['true'], z[src]):+.2f}" if z.height > 10 else "  n/a")
    match[src] = ci(Z, "true", src)
    out(f"{src:24s} {cells[0]:+.3f} {cells[1]:+.3f} {cells[2]:+.3f} | " + " ".join(by) + f" | {r1(base['true'], base[src]):+.3f}")
out("90% intervals on the pooled r: " + "; ".join(f"{k} {v[1]:+.3f} to {v[2]:+.3f}" for k, v in match.items()))

out("\nCarry on the same pairs (true snaps 500+ in both seasons, true teams):")
Zs = within(base, "true", *FILLS)
carry = {}
for src in ("true", *FILLS):
    t = Zs.select(*KEY, "group", "team", v=c(src)).join(base.select(*KEY, v_raw=c(src)), on=KEY)
    p = pairs(t)
    carry[src] = p
    out(f"  {src:24s} {line(p)}")
tm = carry["true"].filter(c("mover"))
W = draws(tm["gsis_id"].to_numpy())
for src in FILLS:
    f = carry[src].filter(c("mover"))
    d = corr(W, f["v"].to_numpy(), f["v_n"].to_numpy()) - corr(W, tm["v"].to_numpy(), tm["v_n"].to_numpy())
    lo, hi = np.nanpercentile(d, [5, 95])
    out(f"  movers, {src} minus true: {r1(f['v'], f['v_n']) - r1(tm['v'], tm['v_n']):+.3f} (90% {lo:+.3f} to {hi:+.3f})")
fm = carry[PRIMARY].filter(c("mover"))
gap = r1(fm["v"], fm["v_n"]) - r1(tm["v"], tm["v_n"])
step2 = match[PRIMARY][0] >= 0.80 and gap >= -0.05
out(f"STEP 2: r {match[PRIMARY][0]:+.3f} (needs 0.80), movers' carry filled minus true {gap:+.3f} (needs -0.05 or more): {'PASS' if step2 else 'FAIL'}")

out("\n=== Step 3: 2013-2015 filled beside 2016-2018 filled (own weighted snaps 500+) ===")
for src in FILLS:
    for lab, ss in (("2013-2015", (2013, 2014, 2015)), ("2016-2018", (2016, 2017, 2018))):
        out(f"  {src:24s} {lab}  {line(own(src, ss))}")
    a, b = (own(src, ss).filter(c("mover")) for ss in ((2013, 2014, 2015), (2016, 2017, 2018)))
    U = np.unique(np.concatenate([a["gsis_id"].to_numpy(), b["gsis_id"].to_numpy()]))
    d = corr(draws(a["gsis_id"].to_numpy(), U), a["v"].to_numpy(), a["v_n"].to_numpy()) - corr(draws(b["gsis_id"].to_numpy(), U), b["v"].to_numpy(), b["v_n"].to_numpy())
    lo, hi = np.nanpercentile(d, [5, 95])
    out(f"  {'':24s} movers old - new: {r1(a['v'], a['v_n']) - r1(b['v'], b['v_n']):+.3f} (90% {lo:+.3f} to {hi:+.3f})")
out(f"  true lineups            2016-2018  {line(own('true', (2016, 2017, 2018)))}")

out("\n=== Step 4: movers pooled ===")
new = own("true", range(2016, 2025))
m = new.filter(c("mover"))
r, lo, hi = ci(m, "v", "v_n")
out(f"  2016-2024 true alone                  movers {r:+.3f} (90% {lo:+.3f} to {hi:+.3f}; width {hi - lo:.3f}; n {m.height})")
for src in (PRIMARY, "filled likeliest 11", "snap share"):
    pool = pl.concat([own(src, (2013, 2014, 2015)).select(new.columns), new]).filter(c("mover"))
    r2, lo2, hi2 = ci(pool, "v", "v_n")
    out(f"  2013-2015 {src:22s} + true     movers {r2:+.3f} (90% {lo2:+.3f} to {hi2:+.3f}; width {hi2 - lo2:.3f}; n {pool.height}); middle moves {r2 - r:+.3f}")

out("\n=== Planted checks: 40 fake leagues on 2016-2018, true lineups generating ===")
bands = {s: keep[(s, "true")][1].select("season_type", "down", "play_type", dist=c("ydstogo").cut([3, 6, 10])).with_row_index("i") for s in seasons}
blocks = {s: [b["i"].to_numpy() for b in bands[s].partition_by("down", "play_type", "dist", maintain_order=True)] for s in seasons}
assert all(keep[(s, src)][1]["play_id"].equals(keep[(s, "true")][1]["play_id"]) for s in seasons for src in (PRIMARY, "snap share"))
everyone = pl.concat([keep[(s, "true")][0].players.select("side", "gsis_id") for s in seasons]).unique().sort("side", "gsis_id")
rows = {s: {src: keep[(s, src)][0] for src in ("true", PRIMARY, "snap share")} for s in seasons}
rng = np.random.default_rng(2026)
res = {}
for lab, sd in (("no player skill", 0.0), ("skill sd 0.05 planted", 0.05)):
    got = {src: [] for src in ("true", PRIMARY, "snap share")}
    stay = {src: [] for src in got}
    for _ in range(40):
        skill = everyone.with_columns(k=pl.Series(rng.normal(0.0, 1.0, everyone.height) * sd))
        fits = {src: [] for src in got}
        for s in seasons:
            d, P = rows[s]["true"], keep[(s, "true")][1]
            y = P["epa"].to_numpy()
            fake = y.copy()
            for ix in blocks[s]:
                fake[ix] = y[rng.permutation(ix)]
            beta = d.players.join(skill, on=["side", "gsis_id"], how="left", maintain_order="left")["k"].to_numpy()
            fake = fake + d.X @ beta  # X carries the sign: offense adds, defense subtracts
            for src in got:
                dd = rows[s][src]
                fits[src].append(dd.players.select("side", "gsis_id").with_columns(season=pl.lit(s, pl.Int64), v=pl.Series(dd.credit(fake))))
        for src in got:
            t = base.select(*KEY, "group", "team").join(pl.concat(fits[src]), on=KEY, how="left", maintain_order="left")
            p = pairs(within(t, "v"))
            mv = p.filter(c("mover"))
            got[src].append(r1(mv["v"], mv["v_n"]))
            st = p.filter(~c("mover"))
            stay[src].append(r1(st["v"], st["v_n"]))
    res[lab] = got
    for src in got:
        a = np.array(got[src])
        out(f"  {lab:22s} {src:16s} movers' carry mean {a.mean():+.3f}, sd {a.std():.3f}, 95th pct {np.percentile(a, 95):+.3f}; stayers' mean {np.mean(stay[src]):+.3f}")
null = np.array(res["no player skill"][PRIMARY])
pf, pt = np.mean(res["skill sd 0.05 planted"][PRIMARY]), np.mean(res["skill sd 0.05 planted"]["true"])
ok_null = abs(null.mean()) <= 0.03
ok_skill = pf >= 0.5 * pt and pf > np.percentile(null, 95)
out(f"PLANTED no skill: filled mean {null.mean():+.3f} within +-0.03: {'PASS' if ok_null else 'FAIL'}")
out(f"PLANTED skill: filled mean {pf:+.3f} against half of true {0.5 * pt:+.3f} and the null's 95th {np.percentile(null, 95):+.3f}: {'PASS' if ok_skill else 'FAIL'}")
partb = "unclear" if not (ok_null and ok_skill) else ("pass" if step2 else "fail")
out(f"\nPART B: {partb.upper()}")
