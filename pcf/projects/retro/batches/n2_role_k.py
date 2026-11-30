# ruff: noqa: E501
"""Night batch N2, stabilization v2: I189, k from the role, not the position (dream, retro 5).

Stabilization's M1 pulls a player's centred rate (centred by his position's season mean, as
shipped) by n / (n + k). I185 (retro 5) fit k within each position and beat the pooled k for 4 of
20 rates. Here k is fit within each **role** instead, on the same centred rows (the pull target
stays the position's mean; only the noise and the true spread are pooled by role), and scored
against I185's k per position, on next season's rate.

The role: roles-archetypes' history (run 696a3f0b, 2016-2024), his main row (most snaps) in the
input season, on the rate's side. The row names "slot or outside receiver, receiving back, in-line
tight end", which mixes the coarse and fine labels, so the roles are (fixed before the run):
- offense (receiver rates, read for WR, TE and RB): slot (slot receiver), outside (outside
  receiver, deep threat), receiving back (passing-down back), early-down back, in-line (inline and
  blocking tight ends);
- defense (coverage rates, read for S and LB; corners are DB in the roster since 2016, so S): the
  fine roles slot defender, base defensive back, box linebacker, run defender, pass rusher.
A role is a season label known after the input season ends, so it is known before the target
season. Players with no role row (or a role with under 60 rows in the fit) keep the position's k.
k by role is fit on seasons 2016 to the input season (the role table's span); I185's k by position
on every season to the input season, as I185 did. A side look (not scored) fits the position's k
on 2016 on too, so the role's shorter history isn't what decides it.

Discovery only. Targets 2018-2024 (the row's; the role table starts in 2016, so the first fit with
two seasons forecasts 2018). No earlier-seasons check exists: the role table has no season before
2016 (W14 doesn't apply). Gains per target season (W13) to `n2_role_k_seasons.csv`. The 2025 vault
is never read.

Odds (the row's, written 2026-11-26 before any test; not changed here): 30% clearly better for 2+
of the 9 rates that span positions; 0.3-1% where it is.

Pass rule (written before the run, 2026-11-29): on each of the 9 rates that span positions
(targets and yards a route, aDOT, catch and YAC over expected, targets a coverage snap, catch rate
and aDOT allowed, missed tackles), the role's k counts if it beats the position's k with a 90%
interval above 0 (players resampled, 2,000 draws) **and** beats all 19 copies in which the role
labels are moved to another player of the same position and season and k refit. I189 graduates if
2+ of 9 count; rule k: the position's k is the simpler side, so a tie keeps it.

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n2_role_k.py > projects/retro/batches/n2_role_k.txt
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.experts.skill_over_expected.run import ROLES_RUN
from pcf.experts.stabilization import common as K
from pcf.experts.stabilization import nextseason as N
from pcf.experts.stabilization import rates as R
from pcf.experts.stabilization import walks as W
from pcf.validation import stabilize as S

c = pl.col
SEED = 189
MIN_ROWS = 60
ROLE_FIRST = 2016
TEST = (2018, 2024)
SPAN = ("tprr", "yprr", "adot", "catch_oe", "yac_oe", "tgt_per_cov", "catch_allowed", "adot_allowed", "missed_tackle")
OFF = {"slot receiver": "slot", "outside receiver": "outside", "deep threat": "outside", "passing-down back": "receiving back", "early-down back": "early-down back", "inline tight end": "in-line", "blocking tight end": "in-line"}
OUT = Path(__file__).with_name("n2_role_k_seasons.csv")
COPIES = 19


def roles() -> pl.DataFrame:
    p = get_config().zone("outputs") / "roles-archetypes" / ROLES_RUN / "history.parquet"
    h = pl.read_parquet(p)
    h = h.sort("snaps", descending=True).group_by("gsis_id", "season", "side", maintain_order=True).first()
    off = h.filter(c("side") == "offense").with_columns(role=c("role").replace_strict(OFF, default=None))
    de = h.filter(c("side") == "defense")
    return pl.concat([off.select("gsis_id", "season", "side", "role"), de.select("gsis_id", "season", "side", "role")])


def k_by(rows: pl.DataFrame, games: pl.DataFrame, s: int, key: str, first: int, k_pool: float) -> dict:
    """k fit within each value of `key` on seasons first..s (the pooled k where thin)."""
    ks = {}
    sub = rows.filter((c("season") >= first) & (c("season") <= s))
    for v in rows[key].drop_nulls().unique().to_list():
        rp = sub.filter(c(key) == v)
        if R.centred(rp, "pos").height < MIN_ROWS:
            ks[v] = k_pool
            continue
        gp = games.filter(c("gsis_id").is_in(rp["gsis_id"].unique().implode()) & (c("season") >= first))
        gp = gp.join(rp.select("gsis_id", "season"), on=["gsis_id", "season"], how="semi")
        f = R.fit_k(rp, gp, s)
        ks[v] = f["k"] if np.isfinite(f["k"]) and f["k"] > 0 else k_pool
    return ks


def season_m1(rows: pl.DataFrame, games: pl.DataFrame, pooled: pl.DataFrame, key: str, first: int, start: int) -> pl.DataFrame:
    """Per input season from `start`: m1 with k by `key` (fit on seasons first..s), the position's
    k where the key is null or thin."""
    out = []
    for s in range(start, K.LAST + 1):
        a = R.centred(rows.filter(c("season") == s), "pos")
        if a.height == 0:
            continue
        k_pool = float(pooled.filter(c("season") == s)["k"][0])
        ks = k_by(rows, games, s, key, first, k_pool)
        kpos = k_by(rows, games, s, "pos", 0, k_pool) if key != "pos" else ks
        a = a.join(rows.filter(c("season") == s).select("gsis_id", key), on="gsis_id", how="left") if key not in a.columns else a
        kk = pl.when(c(key).is_null()).then(c("pos").replace_strict(kpos, default=k_pool, return_dtype=pl.Float64)).otherwise(c(key).replace_strict(ks, default=k_pool, return_dtype=pl.Float64))
        out.append(a.with_columns(n=c("den"), k=kk).with_columns(m1=S.shrink_expr("x", "n", "k")))
    return pl.concat(out, how="diagonal_relaxed")


def score(p0: pl.DataFrame, p1: pl.DataFrame, rng: np.random.Generator, draws: int = 2000):
    j = p0.select("gsis_id", "season", "y", "w", "target", m0="m1").join(p1.select("gsis_id", "season", m1="m1"), on=["gsis_id", "season"])
    e0 = (j["w"] * (j["y"] - j["m0"]) ** 2).to_numpy()
    e1 = (j["w"] * (j["y"] - j["m1"]) ** 2).to_numpy()
    u, inv = np.unique(j["gsis_id"].to_numpy(), return_inverse=True)
    s0, s1 = np.bincount(inv, e0), np.bincount(inv, e1)
    est = 1 - s1.sum() / s0.sum()
    if draws == 0:
        return est, j
    idx = rng.integers(0, len(u), (draws, len(u)))
    v = 1 - s1[idx].sum(1) / s0[idx].sum(1)
    return (est, float(np.quantile(v, 0.05)), float(np.quantile(v, 0.95))), j


def shuffle_roles(rows: pl.DataFrame, seed: int) -> pl.DataFrame:
    rng = np.random.default_rng(seed)
    key = (rows["season"].cast(pl.String) + "|" + rows["pos"].fill_null("?")).to_numpy()
    order = np.arange(rows.height)
    for kk in np.unique(key):
        idx = np.flatnonzero(key == kk)
        order[idx] = idx[rng.permutation(len(idx))]
    return rows.with_columns(role=rows["role"][order])


def main() -> None:
    rng = np.random.default_rng(SEED)
    inp = W.Inputs()
    rl = roles()
    per, counted = [], []
    print("I189: k by role against k by position (I185's), next season's M1, targets 2018-2024, players resampled\n")
    for name in SPAN:
        m = K.BY_NAME[name]
        side = "defense" if m.group == "coverage" else "offense"
        rows = inp.rows[name].join(rl.filter(c("side") == side).select("gsis_id", "season", "role"), on=["gsis_id", "season"], how="left")
        games = inp.games[name]
        sm = inp.sm(name)
        start = TEST[0] - 1
        s_pos = season_m1(rows, games, sm, "pos", 0, start)
        s_role = season_m1(rows, games, sm, "role", ROLE_FIRST, start)
        s_pos16 = season_m1(rows, games, sm, "pos", ROLE_FIRST, start)
        p_pos = N.pairs(s_pos, rows).filter(c("target").is_between(*TEST))
        p_role = N.pairs(s_role, rows).filter(c("target").is_between(*TEST))
        p_pos16 = N.pairs(s_pos16, rows).filter(c("target").is_between(*TEST))
        (g, lo, hi), j = score(p_pos, p_role, rng)
        (g16, lo16, hi16), _ = score(p_pos, p_pos16, rng)
        (gr16, lor16, hir16), _ = score(p_pos16, p_role, rng)
        cp = []
        for i in range(COPIES):
            rs = shuffle_roles(rows, SEED + 1000 + i)
            sr = season_m1(rs, games, sm, "role", ROLE_FIRST, start)
            pr = N.pairs(sr, rs).filter(c("target").is_between(*TEST))
            e, _ = score(p_pos, pr, rng, draws=0)
            cp.append(e)
        ok = lo > 0 and g > max(cp)
        counted += [name] if ok else []
        share = float(rows.filter(c("season").is_between(ROLE_FIRST, 2023) & c("role").is_not_null()).height / max(rows.filter(c("season").is_between(ROLE_FIRST, 2023)).height, 1))
        ks = s_role.filter(c("season") == 2023).group_by("role").agg(k=c("k").first(), n=pl.len()).sort("n", descending=True)
        kp = s_pos.filter(c("season") == 2023).group_by("pos").agg(k=c("k").first(), n=pl.len()).sort("n", descending=True)
        print(f"- {m.label} ({j.height} pairs; {100 * share:.0f}% of rows with a role): role k vs position k {100 * g:+.2f}% ({100 * lo:+.2f} to {100 * hi:+.2f}); best of {COPIES} copies {100 * max(cp):+.2f}%{'  COUNTS' if ok else ('  worse' if hi < 0 else '')}")
        print(f"    side looks: position k fit on 2016 on vs position k {100 * g16:+.2f}% ({100 * lo16:+.2f} to {100 * hi16:+.2f}); role k vs that {100 * gr16:+.2f}% ({100 * lor16:+.2f} to {100 * hir16:+.2f})")
        print("    k (2023 input): by position " + ", ".join(f"{r['pos']} {r['k']:.0f}" for r in kp.iter_rows(named=True)) + "; by role " + ", ".join(f"{r['role']} {r['k']:.0f}" for r in ks.iter_rows(named=True)))
        for t in range(TEST[0], TEST[1] + 1):
            x = j.filter(c("target") == t)
            if x.height:
                a = float((x["w"] * (x["y"] - x["m0"]) ** 2).sum())
                b = float((x["w"] * (x["y"] - x["m1"]) ** 2).sum())
                per.append({"rate": name, "target": t, "gain": 1 - b / a, "pairs": x.height})
    pl.DataFrame(per).write_csv(OUT)
    print(f"\n== the role's k counts (clear over the position's k and beats all {COPIES} copies) for {len(counted)} of {len(SPAN)}: {', '.join(counted) or 'none'} (the bar: 2+)")


if __name__ == "__main__":
    main()
