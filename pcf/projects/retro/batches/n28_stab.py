# ruff: noqa: E501, I001
"""N28: I185, a constant per position for 4 rates, through the shipped next-season rung of each
(verdicts.json), beside today's pooled constant on the same rows. Earlier target seasons (before
2018) are the real check: the four were picked on 2018-2024. Bets: N28_bets.md.

Run from pcf/:  PYTHONPATH=src python projects/retro/batches/n28_stab.py
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import n28_common as N28  # noqa: E402

from pcf.experts.stabilization import common as K  # noqa: E402
from pcf.experts.stabilization import rates as R  # noqa: E402
from pcf.experts.stabilization import walks as W  # noqa: E402
from pcf.validation import stabilize as S  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
RATES = ("yprr", "adot", "tgt_per_cov", "adot_allowed")
MIN_ROWS, COPIES, DRAWS = 60, 19, 2000


def by_pos(rows, games, pooled, label="pos", only=None):
    """season_m1 with k fit within each `label` (the pooled k where one has under MIN_ROWS
    player-seasons). Centring stays by his position."""
    out = []
    for s in range(int(rows["season"].min()), K.LAST + 1):
        a = R.centred(rows.filter(c("season") == s), "pos")
        if a.height == 0:
            continue
        kp = pooled.filter(c("season") == s)["k"]
        k_pool = float(kp[0])
        ks = {}
        for v in a[label].unique().to_list():
            rp = rows.filter((c(label) == v) & (c("season") <= s))
            k = k_pool
            if R.centred(rp, "pos").height >= MIN_ROWS:
                gp = games.filter(c("gsis_id").is_in(rp["gsis_id"].unique().implode()))
                f = R.fit_k(rp, gp, s)
                k = f["k"] if np.isfinite(f["k"]) and f["k"] > 0 else k_pool
            ks[v] = k
        base = pooled.filter(c("season") == s).select("gsis_id", "sigma2", "tau2")
        x = a.join(base, on="gsis_id", how="left")
        out.append(x.with_columns(n=c("den"), k=c(label).replace_strict(ks, return_dtype=pl.Float64)).with_columns(m1=S.shrink_expr("x", "n", "k")))
    return pl.concat(out)


def forecast(inp, m, sm, shipped):
    """The shipped rung's forecast per pair (m1 where it can't be fit), with `sm` as the rate's M1."""
    keep = inp._sm[m.name]
    inp._sm[m.name] = sm.select(keep.columns)
    p, oth, cc, ks = W.next_frame(inp, m)
    ks = dict(ks)
    f = W.next_rungs(p, oth, cc, ks)
    inp._sm[m.name] = keep
    return f.select("gsis_id", "season", "target", "y", "w", fc=pl.coalesce(shipped, "m1"))


def gain(j, new, seed=1850):
    e0 = (j["w"] * (j["y"] - j["base"]) ** 2).to_numpy()
    e1 = (j["w"] * (j["y"] - new) ** 2).to_numpy()
    u, inv = np.unique(j["gsis_id"].to_numpy(), return_inverse=True)
    s0, s1 = np.bincount(inv, e0), np.bincount(inv, e1)
    pick = np.random.default_rng(seed).integers(0, len(u), (DRAWS, len(u)))
    lo, hi = np.percentile(1 - s1[pick].sum(1) / s0[pick].sum(1), [5, 95])
    t = j["target"].to_numpy()
    per = {int(y): float(1 - e1[t == y].sum() / e0[t == y].sum()) for y in np.unique(t)}
    return float(1 - s1.sum() / s0.sum()), float(lo), float(hi), per


def main() -> None:
    R_ = N28.Rep("n28_stab")
    verdicts = json.loads(Path("projects/stabilization/build/verdicts.json").read_text(encoding="utf-8"))["next"]
    inp = W.Inputs()
    for name in RATES:
        m = next(x for x in K.MEASURES if x.name == name)
        for o in [name, *W.others_of(m)]:
            inp.sm(o)
        rows, games, sm = inp.rows[name], inp.games[name], inp.sm(name)
        shipped = verdicts[name]["shipped"]
        base = forecast(inp, m, sm, shipped).rename({"fc": "base"})
        new = forecast(inp, m, by_pos(rows, games, sm), shipped).select("gsis_id", "season", new="fc")
        j = base.join(new, on=["gsis_id", "season"]).drop_nulls(["base", "new", "y"]).filter(c("w") > 0, c("target") <= 2024)
        R_(f"\nI185 {m.label} ({name}), shipped rung {shipped}: k by position beside one k")
        for lab, lo_, hi_ in (("2018-2024", 2018, 2024), ("earlier (before 2018)", 2000, 2017)):
            z = j.filter(c("target").is_between(lo_, hi_))
            if z.height == 0:
                R_(f"  {lab}: no rows (the rate starts too late)")
                continue
            g = gain(z, z["new"])
            R_(f"  {lab}: {100 * g[0]:+.2f}% (90% {100 * g[1]:+.2f} to {100 * g[2]:+.2f}), {z.height:,} pairs; seasons " + " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in g[3].items()) + f"; negative {sum(v < -1e-9 for v in g[3].values())} of {len(g[3])}")
            for s, v in g[3].items():
                N28.ROWS.append({"idea": "I185", "what": name, "window": lab, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g[0], "lo_pct": 100 * g[1], "hi_pct": 100 * g[2]})
        test = j.filter(c("target").is_between(2018, 2024))
        real = gain(test, test["new"])[0]
        plant = test.with_columns(y=c("y") + c("new") - c("base"))
        copies, planted = [], []
        for k in range(COPIES):
            fake = N28.shuffle_rows(rows.select("gsis_id", "season", fp="pos"), ["fp"], 3000 + k)
            frows = rows.join(fake, on=["gsis_id", "season"], how="left")
            z = forecast(inp, m, by_pos(frows, games, sm, "fp"), shipped).select("gsis_id", "season", f="fc")
            jz = test.join(z, on=["gsis_id", "season"], how="left", maintain_order="left")
            copies.append(gain(jz, jz["f"])[0])
            planted.append(gain(plant, jz["f"])[0])
        R_(f"  19 copies (position labels shuffled for the k fit): best {100 * max(copies):+.2f}% against {100 * real:+.2f}%: {'beats all' if real > max(copies) else 'does NOT beat all'}")
        pr = gain(plant, plant["new"])
        R_(f"  planted effect (the per-position difference added to the target): real labels {100 * pr[0]:+.2f}% (90% {100 * pr[1]:+.2f} to {100 * pr[2]:+.2f}), best shuffled copy {100 * max(planted):+.2f}%")
        R_.save()
    R_.save()
    N28.save_rows("n28_stab")


if __name__ == "__main__":
    main()
