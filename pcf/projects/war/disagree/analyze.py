# ruff: noqa: E501
"""I1594: the disagreement lists, which switches close each gap, the null copies, the planted check
and luck (RULES.md, sections 2 and 3).

    python projects/war/disagree/analyze.py <scratch_dir>

Reads `switches.py`'s and `halves.py`'s files there; writes `players.parquet` there and
`analyze.txt` and `lists.md` beside this script.
"""

from __future__ import annotations

import sys
from math import factorial
from pathlib import Path

import numpy as np
import polars as pl
from scipy.stats import norm, rankdata

c = pl.col
HERE = Path(__file__).resolve().parent
OFF_SW = ("situation", "luck", "seasons", "shrink", "pass", "runs", "baseline")
DEF_SW = ("hits", "situation", "luck", "seasons", "teammates", "events", "shrink")
ORDER = ("QB", "RB", "WR", "TE", "DL", "LB", "DB")
SIDES = {"o": (("QB", "RB", "WR", "TE"), OFF_SW), "d": (("DL", "LB", "DB"), DEF_SW)}
MASKS = [f"c{m:03d}" for m in range(128)]
BITS = np.array([[(m >> i) & 1 for i in range(7)] for m in range(128)])
SHORT = np.flatnonzero((BITS.sum(1) >= 1) & (BITS.sum(1) <= 2))


def ranks(x: np.ndarray, groups: list[np.ndarray]) -> np.ndarray:
    """Percentile (rank / count) within each group, column by column."""
    out = np.empty(x.shape)
    for g in groups:
        out[g] = rankdata(x[g], axis=0) / len(g)
    return out


def groups_of(d: pl.DataFrame) -> list[np.ndarray]:
    i = d.with_row_index("i").group_by("season", "grp", maintain_order=True).agg("i")
    return [np.array(x) for x in i["i"].to_list()]


def shapley(f: np.ndarray) -> np.ndarray:
    """f: players x 128, the share of the gap closed under each mask. Returns players x 7."""
    n = BITS.sum(1)
    out = np.zeros((len(f), 7))
    for i in range(7):
        without = np.flatnonzero(BITS[:, i] == 0)
        w = np.array([factorial(n[m]) * factorial(6 - n[m]) / factorial(7) for m in without])
        out[:, i] = (f[:, without + (1 << i)] - f[:, without]) @ w
    return out


def closed(g: np.ndarray) -> np.ndarray:
    """g: players x 128 gaps, mask 0 the start. Share of the starting gap closed."""
    return 1 - np.abs(g) / np.abs(g[:, :1])


def explained(g: np.ndarray) -> np.ndarray:
    return closed(g)[:, SHORT].max(1) >= 0.5


def side_frame(all_: pl.DataFrame, side: str) -> pl.DataFrame:
    return all_.filter((c("side") == side) & c("c000").is_not_null() & c("c127").is_not_null()).sort("season", "grp", "pid")


def pct_of(d: pl.DataFrame, col: str) -> np.ndarray:
    return ranks(d[col].to_numpy()[:, None], groups_of(d))[:, 0]


def luck_flag_rate(rho: float, n: int = 400_000, seed: int = 4) -> float:
    rng = np.random.default_rng(seed)
    a = rng.standard_normal(n)
    b = rho * a + np.sqrt(max(1 - rho * rho, 0)) * rng.standard_normal(n)
    return float((np.abs(norm.cdf(a) - norm.cdf(b)) >= 0.4).mean())


def main(scratch: Path) -> None:
    lines: list[str] = []
    out = lines.append
    data = pl.read_parquet(scratch / "ratings.parquet")
    halves = pl.read_parquet(scratch / "halves.parquet")
    players = []
    nulls = np.zeros(19)
    n_null = 0

    for side, (grps, names) in SIDES.items():
        d = side_frame(data, side)
        G = groups_of(d)
        P = ranks(d.select(MASKS).to_numpy(), G)
        pW, pV = P[:, 0], P[:, 127]
        W, Vv = d["c000"].to_numpy(), d["c127"].to_numpy()
        g0 = pW - pV
        flag = np.abs(g0) >= 0.4
        means = d.with_columns(mw=c("c000").mean().over("season", "grp"), mv=c("c127").mean().over("season", "grp"))
        dw, dv = W - means["mw"].to_numpy(), Vv - means["mv"].to_numpy()
        split = np.where((pW >= 0.7) & (dv < 0), "WAR up", np.where((pV >= 0.7) & (dw < 0), "VOE up", ""))

        gaps = P - pV[:, None]  # WAR moved toward VOE
        back = pW[:, None] - ranks(d.select([f"c{127 ^ m:03d}" for m in range(128)]).to_numpy(), G)  # VOE toward WAR
        fi = np.flatnonzero(flag)
        phi = shapley(closed(gaps[fi]))
        phi_back = shapley(closed(back[fi]))
        ex, ex_back = explained(gaps[fi]), explained(back[fi])
        best_short = SHORT[closed(gaps[fi])[:, SHORT].argmax(1)]

        # the null: each player's set of changes handed to another of his position and season
        rng = np.random.default_rng(11)
        delta = P - P[:, :1]
        for k in range(19):
            perm = np.arange(d.height)
            for g in G:
                perm[g] = rng.permutation(g)
            nulls[k] += explained(g0[fi, None] + delta[perm][fi]).sum()
        n_null += len(fi)

        sv = d.join(pl.DataFrame({"pid": d["pid"], "season": d["season"], "voe_board": d["voe_board"]}), on=["pid", "season"], how="left")
        pb = pct_of(sv, "voe_board")
        out(f"\n===== side {side}: {d.height} rated player-seasons, {flag.sum()} flagged ({flag.mean():.1%}); with the board's own VOE column (pooled chances) {(np.abs(pW - pb) >= 0.4).sum()}")
        lead = np.full(d.height, "", dtype=object)
        # a split player under the 0.40 line still gets a leading reason, for I1595's tables
        li = np.flatnonzero(flag | (split != ""))
        lead[li] = np.array(names)[shapley(closed(gaps[li])).argmax(1)]
        why = np.full(d.height, "", dtype=object)
        why[fi] = ["+".join(n for n, b in zip(names, BITS[m], strict=True) if b) for m in best_short]
        is_ex = np.zeros(d.height, bool)
        is_ex[fi] = ex
        players.append(d.select("pid", "season", "side", "grp", "team", "name", "n", w="c000", v="c127", voe_board="voe_board").with_columns(
            pl.Series("pW", pW), pl.Series("pV", pV), pl.Series("dw", dw), pl.Series("dv", dv), pl.Series("flag", flag),
            pl.Series("split", split.astype(str)), pl.Series("lead", lead.astype(str)), pl.Series("pair", why.astype(str)), pl.Series("explained", is_ex)))  # fmt: skip

        out("by position: rated | flagged | WAR up | VOE up | explained (WAR->VOE) | explained (VOE->WAR)")
        fg = d["grp"].to_numpy()[fi]
        for g in grps:
            k = d["grp"].to_numpy() == g
            j = fg == g
            out(f"  {g}: {k.sum()} | {flag[k].sum()} ({flag[k].mean():.0%}) | {(split[k] == 'WAR up').sum()} | {(split[k] == 'VOE up').sum()} | {ex[j].mean():.0%} | {ex_back[j].mean():.0%}")
        out(f"  side: explained {ex.mean():.1%} (WAR->VOE), {ex_back.mean():.1%} (VOE->WAR); a single switch closes half for {(closed(gaps[fi])[:, [1 << i for i in range(7)]].max(1) >= 0.5).mean():.1%}")

        out("average share of the gap, every order (WAR->VOE; VOE->WAR in brackets), by position")
        out("  switch      " + " ".join(f"{g:>14}" for g in (*grps, "side")))
        for i, nm in enumerate(names):
            cells = [f"{phi[fg == g, i].mean():+.0%} ({phi_back[fg == g, i].mean():+.0%})" for g in grps]
            cells.append(f"{phi[:, i].mean():+.0%} ({phi_back[:, i].mean():+.0%})")
            out(f"  {nm:11} " + " ".join(f"{x:>14}" for x in cells))
        for label, order in (("forward ladder", range(7)), ("reverse ladder", range(6, -1, -1))):
            m, prev, parts = 0, 0.0, []
            for i in order:
                m |= 1 << i
                now = float(closed(gaps[fi])[:, m].mean())
                parts.append(f"{names[i]} {now - prev:+.0%}")
                prev = now
            out(f"  {label}: " + ", ".join(parts))
        out("share of flagged whose gap each single switch closes by half: " + ", ".join(f"{nm} {(closed(gaps[fi])[:, 1 << i] >= 0.5).mean():.0%}" for i, nm in enumerate(names)))
        pairs, cnt = np.unique(why[fi][ex].astype(str), return_counts=True)
        out("best one or two switches among the explained: " + ", ".join(f"{p} {n}" for n, p in sorted(zip(cnt, pairs), reverse=True)[:10]))
        out("flagged left unexplained, by position and direction: " + ", ".join(
            f"{g} WAR-higher {int(((~ex) & (fg == g) & (g0[fi] > 0)).sum())}, VOE-higher {int(((~ex) & (fg == g) & (g0[fi] < 0)).sum())}" for g in grps))  # fmt: skip

        # ---- luck
        h = [d.select("pid", "season", "grp").join(halves.filter((c("half") == k) & (c("side") == side)).select("pid", "season", "w", "v", hn="n"), on=["pid", "season"], how="left") for k in (0, 1)]
        h = [x.sort("season", "grp", "pid") for x in h]
        both = (h[0]["w"].is_not_null() & h[1]["w"].is_not_null() & (h[0]["hn"] >= 50) & (h[1]["hn"] >= 50)).to_numpy()
        hp = []
        for x in h:
            y = x.with_row_index("i").filter(pl.Series(both))
            gg = groups_of(y.drop("i"))
            q = ranks(y.select("w", "v").to_numpy(), gg)
            full = np.full((d.height, 2), np.nan)
            full[y["i"].to_numpy()] = q
            hp.append(full)
        out("luck: position | split-half r WAR, VOE | full-season reliability | flag share by luck alone (same truth, independent noise) | observed")
        noise = {}
        for g in grps:
            k = (d["grp"].to_numpy() == g) & both
            r = [float(np.corrcoef(hp[0][k, j], hp[1][k, j])[0, 1]) for j in (0, 1)]
            R = [max(2 * x / (1 + x), 0) for x in r]
            rate = luck_flag_rate(float(np.sqrt(R[0] * R[1])))
            same = float(np.corrcoef(pW[k], pV[k])[0, 1])
            out(f"  {g}: r {r[0]:+.2f}, {r[1]:+.2f} | R {R[0]:.2f}, {R[1]:.2f} | by luck {rate:.0%} | observed {flag[d['grp'].to_numpy() == g].mean():.0%} (correlation observed {same:.2f}, if same truth at most {np.sqrt(R[0] * R[1]):.2f})")
            a, b = h[0]["w"].to_numpy()[k], h[1]["w"].to_numpy()[k]
            noise[g] = float(np.std(a - b) / np.sqrt(2))
        sign = np.sign(g0)
        in_halves = (np.sign(hp[0][:, 0] - hp[0][:, 1]) == sign) & (np.sign(hp[1][:, 0] - hp[1][:, 1]) == sign)
        nxt = {(p, s): v for p, s, v in zip(d["pid"], d["season"], g0, strict=True)}
        ng = np.array([nxt.get((p, s + 1), np.nan) for p, s in zip(d["pid"], d["season"], strict=True)])
        k = flag & both
        m = flag & ~np.isnan(ng)
        out(f"  flagged: gap keeps its sign in both halves {in_halves[k].mean():.0%} of {k.sum()}; keeps it next season {(np.sign(ng[m]) == sign[m]).mean():.0%} of {m.sum()}; still 0.40+ next season {((np.abs(ng[m]) >= 0.4) & (np.sign(ng[m]) == sign[m])).mean():.0%}")

        # ---- planted check: WAR with one known switch, plus half a season's luck
        out("planted check (made-up VOE = WAR with one switch + noise): share of 20 draws where it comes first; flagged; mean share")
        sd = np.array([noise[g] for g in d["grp"].to_numpy()])
        for i, nm in enumerate(names):
            one = d[f"c{1 << i:03d}"].to_numpy()
            if np.abs(one - W).max() < 1e-12:
                out(f"  {nm}: moves nothing on its own, not planted")
                continue
            rng = np.random.default_rng(100 + i)
            first, nf, sh = 0, [], []
            for _ in range(20):
                fake = ranks((one + rng.standard_normal(d.height) * sd)[:, None], G)[:, 0]
                idx = np.flatnonzero(np.abs(pW - fake) >= 0.4)
                s = shapley(closed(P[idx] - fake[idx, None])).mean(0)
                first += int(s.argmax() == i)
                nf.append(len(idx))
                sh.append(s[i])
            out(f"  {nm}: first in {first}/20; flagged about {np.mean(nf):.0f}; its share {np.mean(sh):+.0%}; rows it moves {(np.abs(one - W) > 1e-12).mean():.0%}")

        # the same without noise, to show what the procedure can rank at all
        clean = []
        for i, nm in enumerate(names):
            fake = P[:, 1 << i]
            idx = np.flatnonzero(np.abs(pW - fake) >= 0.4)
            if len(idx):
                s = shapley(closed(P[idx] - fake[idx, None])).mean(0)
                clean.append(f"{nm} {'first' if s.argmax() == i else 'not first'} ({len(idx)} flagged)")
            else:
                clean.append(f"{nm} flags nobody")
        out("  without noise: " + ", ".join(clean))

    pp = pl.concat(players)
    f = pp.filter("flag")
    share = f["explained"].mean()
    out(f"\n===== both sides: {f.height} flagged of {pp.height}; explained {share:.1%}; null copies explain {', '.join(f'{x / n_null:.0%}' for x in nulls)} (highest {nulls.max() / n_null:.1%})")
    out(f"claim (60%+ explained and above all 19 null copies): {'holds' if share >= 0.6 and share > nulls.max() / n_null else 'does not hold'}")

    rep = pp.filter(c("split") != "").group_by("pid", "split").agg(times=pl.len(), seasons=c("season").sort().cast(pl.Utf8).str.join(" "), name=c("name").last(), grp=c("grp").last(), team=c("team").sort_by("season").last(), pW=c("pW").mean(), pV=c("pV").mean(), lead=c("lead").mode().sort().first())
    rep = rep.filter(c("times") >= 2)
    both_ways = rep.group_by("pid").len().filter(c("len") > 1).height
    out(f"split both ways in 2+ seasons each: {both_ways}; repeat splits: " + ", ".join(f"{g} {s} {n}" for g, s, n in rep.group_by("grp", "split").len().sort("grp", "split").rows()))
    # how many repeats luck of pairing would give: split labels shuffled within position and season
    rng = np.random.default_rng(12)
    got = []
    base = pp.select("pid", "season", "grp", "split").sort("season", "grp", "pid")
    G = groups_of(base)
    lab = base["split"].to_numpy()
    for _ in range(200):
        s = lab.copy()
        for g in G:
            s[g] = rng.permutation(s[g])
        x = base.with_columns(split=pl.Series(s.astype(str))).filter(c("split") != "").group_by("pid", "split").len()
        got.append(x.filter(c("len") >= 2).height)
    out(f"repeat player-and-direction pairs: {rep.height} seen, against {np.mean(got):.0f} (95th percentile {np.quantile(got, 0.95):.0f}) with labels shuffled within position and season")
    pp.write_parquet(scratch / "players.parquet")
    (HERE / "analyze.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    write_lists(pp, rep)


def write_lists(pp: pl.DataFrame, rep: pl.DataFrame) -> None:
    md = [
        "# The players WAR and VOE disagree on (I1594)",
        "",
        "Percentile within position and season (100 = best), 200+ plays, 2017-2024. **WAR up**: WAR 70th or higher, VOE below the position's average. **VOE up**: the reverse. Value columns are per 100 plays, against the position-season average: WAR in expected points over replacement, VOE in expected points over expected. \"Closes it\" is the one or two design switches that close half the gap or more; \"left\" means no one or two do; \"under 0.40\" means split but not far enough apart to be flagged.",
    ]
    for g in ORDER:
        md += ["", f"## {g}"]
        for way in ("WAR up", "VOE up"):
            r = rep.filter((c("grp") == g) & (c("split") == way)).sort(["times", "pid"], descending=[True, False])
            md += ["", f"### {g}, {way}: repeat cases ({r.height})", ""]
            if r.height:
                md += ["| player | last team | seasons | WAR pct | VOE pct |", "|---|---|---|---|---|"]
                md += [f"| {x['name']} | {x['team']} | {x['seasons']} | {100 * x['pW']:.0f} | {100 * x['pV']:.0f} |" for x in r.iter_rows(named=True)]
            q = pp.filter((c("grp") == g) & (c("split") == way)).with_columns(size=(c("pW") - c("pV")).abs())
            for title, s in (("2024", q.filter(c("season") == 2024)), ("2017-2023, the ten widest", q.filter(c("season") < 2024).sort("size", descending=True).head(10))):
                s = s.sort("size", descending=True)
                md += ["", f"### {g}, {way}: {title} ({s.height})", ""]
                if not s.height:
                    continue
                md += ["| player | team | season | WAR pct | VOE pct | WAR /100 | VOE /100 | plays | closes it |", "|---|---|---|---|---|---|---|---|---|"]
                md += [f"| {x['name']} | {x['team']} | {x['season']} | {100 * x['pW']:.0f} | {100 * x['pV']:.0f} | {100 * x['dw']:+.1f} | {100 * x['dv']:+.1f} | {x['n']} | {x['pair'] if x['explained'] else 'left' if x['flag'] else 'under 0.40'} |" for x in s.iter_rows(named=True)]
    (HERE / "lists.md").write_text("\n".join(md) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
