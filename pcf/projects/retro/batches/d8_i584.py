"""D8, I584: F443 attacked. Does defense's group-relative gain survive swapping values within
season and position group (every team keeping its group shares)? (D8_bets.md).

Run from pcf/:  python projects/retro/batches/d8_i584.py
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.experts.voe import rct  # noqa: E402
from pcf.experts.voe import values as V  # noqa: E402
from pcf.experts.voe.ladder import DEF  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import d8_common as C  # noqa: E402

c = pl.col
COPIES = 20
out = C.Out("d8_i584")


def swap_map(info: pl.DataFrame, seed: int) -> pl.DataFrame:
    """gsis_id, season, donor: players of the same season and group trade places."""
    rng = np.random.default_rng(seed)
    parts = []
    for _, g in info.drop_nulls("group").sort("season", "group", "gsis_id").group_by("season", "group", maintain_order=True):
        parts.append(g.select("gsis_id", "season").with_columns(donor=pl.Series(rng.permutation(g["gsis_id"].to_numpy()).tolist())))
    return pl.concat(parts)


def swapped(vals: dict, m: pl.DataFrame) -> dict:
    return {k: m.join(v.rename({"gsis_id": "donor"}), on=["donor", "season"]).select("gsis_id", "season", "v") for k, v in vals.items()}


def f(d: float, lo: float, hi: float) -> str:
    return f"{100 * d:+.2f} ({100 * lo:+.2f} to {100 * hi:+.2f})"


def main() -> None:
    p, on_field = C.voe_plays()
    on = V.on_with_plays(p, on_field)
    info = V.player_info(on)
    rate = {"league": False, "group": True}
    vals = {}
    for name, by_group in rate.items():
        t = V.job_tables(p, on, info, near=False, by_group=by_group)
        vals[name] = {j: V.value(t[j], V.K[j]).select("gsis_id", "season", "v") for j in DEF}
    trs = {"all plays": rct.team_rates(p), "pass plays": rct.team_rates(p.filter(c("pass") == 1)), "run plays": rct.team_rates(p.filter(c("pass") == 0))}

    def run(v: dict, tr: pl.DataFrame, cols=DEF, base=(), extra: pl.DataFrame | None = None) -> rct.Gain:
        s = rct.sums_of(on, v)
        if extra is not None:
            s = s.join(extra, on=["team", "season", "side"], how="left")
        return rct.gain(tr, s, "defense", list(cols), base=base)

    real = {n: run(vals[n], trs["all plays"]) for n in rate}
    lead, lo, hi = rct.versus(real["group"], real["league"])
    out(f"defense, 2019-2024: over the league {100 * real['league'].gain:+.2f}%, over the group {100 * real['group'].gain:+.2f}%; the group's lead {f(lead, lo, hi)} points (F443: +3.53, +1.27 to +5.99)")
    by = {s: 100 * (real["group"].by_season[s] - real["league"].by_season[s]) for s in real["group"].by_season}
    out(f"  by season: {C.seasons_txt(by)}")
    out.season("I584 group lead, real", by)

    null = {k: {"lead": [], "league": [], "group": []} for k in trs}
    by_null: dict[int, list] = {}
    for i in range(COPIES):
        m = swap_map(info, 1000 + i)
        sv = {n: swapped(vals[n], m) for n in rate}
        for k, tr in trs.items():
            g = {n: run(sv[n], tr) for n in rate}
            null[k]["lead"].append(rct.versus(g["group"], g["league"])[0])
            for n in rate:
                null[k][n].append(g[n].gain)
            if k == "all plays":
                for s in g["group"].by_season:
                    by_null.setdefault(s, []).append(100 * (g["group"].by_season[s] - g["league"].by_season[s]))
    out.season("I584 group lead, mean of 20 swaps", {s: float(np.mean(v)) for s, v in by_null.items()})

    for k, tr in trs.items():
        r = {n: run(vals[n], tr) for n in rate}
        d, a, b = rct.versus(r["group"], r["league"])
        n = null[k]
        out(f"\n== {k}")
        out(f"  real: league {100 * r['league'].gain:+.2f}%, group {100 * r['group'].gain:+.2f}%, lead {f(d, a, b)}")
        out(f"  swapped (mean of {COPIES}): league {100 * np.mean(n['league']):+.2f}%, group {100 * np.mean(n['group']):+.2f}%, lead {100 * np.mean(n['lead']):+.2f} (from {100 * min(n['lead']):+.2f} to {100 * max(n['lead']):+.2f})")
        out(f"  the group form loses {100 * (r['group'].gain - np.mean(n['group'])):.2f} points to the swap; best swapped group gain {100 * max(n['group']):+.2f}%")
        if k == "all plays":
            out(f"  pass rule (real lead above all {COPIES} swapped leads): {'F443 HOLDS' if d > max(n['lead']) else 'F443 BREAKS'}")
        else:
            out(f"  real lead above all swapped leads: {'yes' if d > max(n['lead']) else 'no'}")

    # the obvious input: the team's position-group snap shares
    u = on.filter((c("side") == "defense") & c("group").is_in(["DL", "LB", "DB"])).group_by("team", "season", "side", "group").agg(n=pl.len())
    u = u.with_columns(sh=c("n") / c("n").sum().over("team", "season")).pivot(on="group", index=["team", "season", "side"], values="sh")
    out("\n== with the team's group snap shares (DL, LB) in both the base and the model")
    g = {n: run(vals[n], trs["all plays"], base=("DL", "LB"), extra=u) for n in rate}
    for n in rate:
        out(f"  {n}: {100 * g[n].gain:+.2f}% (90% {100 * g[n].lo:+.1f} to {100 * g[n].hi:+.1f}) over last season's rate and the shares")
    out(f"  the group's lead: {f(*rct.versus(g['group'], g['league']))}")
    s0 = rct.sums_of(on, vals["league"]).join(u, on=["team", "season", "side"], how="left")
    mix = rct.gain(trs["all plays"], s0, "defense", ["DL", "LB"])
    out(f"  the shares alone over last season's rate: {100 * mix.gain:+.2f}% (90% {100 * mix.lo:+.1f} to {100 * mix.hi:+.1f})")

    out("\n== the shipped two columns (rush, run_d)")
    g = {n: run(vals[n], trs["all plays"], cols=("rush", "run_d")) for n in rate}
    out(f"  league {100 * g['league'].gain:+.2f}%, group {100 * g['group'].gain:+.2f}%, lead {f(*rct.versus(g['group'], g['league']))}")
    out.save()


main()
