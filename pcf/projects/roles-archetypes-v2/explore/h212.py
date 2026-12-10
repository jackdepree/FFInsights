"""H212 (the CEO, 30%): "if we include the chance of pass for each play then the roles and archetypes
become stronger and clearer". Pass rule (BRIEF.md, written before the run): the usage columns are
replaced by situation-adjusted ones and the first look is rerun; **stronger** = the median halves
kappa and the median team-change kept of the usage-based types both rise; **clearer** = the mixture's
average membership certainty rises; and no held type is lost.

The adjusted columns:
- pass-snap share (RB) -> the chance of a pass on his snaps minus his team's average (his side): is
  he put on the field in passing situations, apart from how often his team passes;
- run-snap share (TE, interior DL) -> the same, signed for runs;
- sub-package share (interior DL, S) -> his sub-package share minus what the chance of a pass on his
  snaps predicts (the league's sub rate by chance of a pass, 2016-2020).
The third-down share (RB) is left as it is: it is already a situation, and the brief's adjustment
had no clear form for it (a deviation, disclosed).

Run from pcf/ after second_look.py has built the plays cache.
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import copy  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import first_look as FL  # noqa: E402
import frames as F  # noqa: E402
import second_look as SL  # noqa: E402

c = pl.col
HERE = Path(__file__).parent
TYPES = {"RB": ["H204 catching"], "TE": ["H206 run blocker", "H206 pass catcher"], "IDL": ["H207 run stopper"], "S": ["H205 box stopper"]}
SIDE = {"RB": "off", "TE": "off", "IDL": "def", "S": "def"}
SWAP = {"RB": {"pass_tilt": ("xpd", "snaps2")}, "TE": {"run_tilt": ("rxd", "snaps2")},
        "IDL": {"run_tilt": ("rxd", "snaps2"), "sub": ("subx", "snaps2")}, "S": {"sub": ("subx", "snaps2")}}


def adjusted(s, h):
    x = SL.plays_with_xpass()
    on = SL.onfield(x).with_columns(half=c("week") % 2)
    tm = pl.concat([x.group_by(team="posteam", season="season").agg(tm=c("xpass").mean()).with_columns(side=pl.lit("off")),
                    x.group_by(team="defteam", season="season").agg(tm=c("xpass").mean()).with_columns(side=pl.lit("def"))])
    ph = on.join(tm, on=["team", "season", "side"], how="left").group_by("gsis_id", "season", "half").agg(
        snaps2=pl.len().cast(pl.Float64), xpd=(c("xpass") - c("tm")).sum(), esub=c("esub").sum())
    ph = ph.with_columns(rxd=-c("xpd"))
    h2 = h.join(ph, on=["gsis_id", "season", "half"], how="left").with_columns(*[c(k).fill_null(0.0) for k in ("snaps2", "xpd", "rxd", "esub")])
    h2 = h2.with_columns(subx=c("sub_snaps") - c("esub"))
    agg = h2.group_by("gsis_id", "season").agg(*[c(k).sum() for k in ("snaps2", "xpd", "rxd", "subx")])
    s2 = s.join(agg, on=["gsis_id", "season"], how="left").with_columns(*[c(k).fill_null(0.0) for k in ("snaps2", "xpd", "rxd", "subx")])
    return s2, h2


def run(s, h, G, staff):
    FL.G = G
    rows, cert = [], {}
    for grp in TYPES:
        res, P, meth, Z = FL.run_group(grp, s, h, staff)
        fit = G[grp][3]
        Xfit = Z(P.filter(c("season").is_in(list(fit))))
        gm = meth["mixture"][1]["gm"]
        cert[grp] = float(gm.predict_proba(Xfit).max(1).mean())
        rows += [r for r in res if r["type"] in TYPES[grp]]
    return pl.DataFrame(rows), cert


def main():
    s, h = F.season_frames()
    s, h = FL.derive(s), FL.derive(h)
    s2, h2 = adjusted(s, h)
    staff = FL.staff_table()
    G0 = copy.deepcopy(FL.G)
    G1 = copy.deepcopy(FL.G)
    for grp, sw in SWAP.items():
        fc, fl, sd, fit, test, feats = G1[grp]
        feats = dict(feats)
        feats.update(sw)
        G1[grp] = (fc, fl, sd, fit, test, feats)
    log0 = len(FL.LOG)
    raw, c0 = run(s2, h2, G0, staff)
    adj, c1 = run(s2, h2, G1, staff)
    detail = FL.LOG[log0:]
    FL.LOG[:] = FL.LOG[:log0]
    L = ["# H212: raw usage columns against situation-adjusted ones (the chance of a pass, refit on the three seasons before)", ""]
    j = raw.join(adj, on=["group", "method", "type"], suffix="_adj")
    L.append("| type | method | halves kappa raw -> adjusted | team kept raw -> adjusted | held raw -> adjusted |")
    L.append("|---|---|---|---|---|")
    for r in j.iter_rows(named=True):
        L.append(f"| {r['type']} | {r['method']} | {r['kh']:.2f} -> {r['kh_adj']:.2f} | {r['team_kept']:.2f} -> {r['team_kept_adj']:.2f} | {r['held']} -> {r['held_adj']} |")
    both = j.filter(c("found") & c("found_adj"))
    mk0, mk1 = float(np.nanmedian(both["kh"])), float(np.nanmedian(both["kh_adj"]))
    mt0, mt1 = float(np.nanmedian(both["team_kept"])), float(np.nanmedian(both["team_kept_adj"]))
    ca0, ca1 = float(np.mean(list(c0.values()))), float(np.mean(list(c1.values())))
    lost = j.filter(c("held") & ~c("held_adj"))
    gained = j.filter(~c("held") & c("held_adj"))
    L += ["", f"types found both ways: {both.height}",
          f"stronger: median halves kappa {mk0:.3f} -> {mk1:.3f}; median team-change kept {mt0:.3f} -> {mt1:.3f}",
          f"clearer: mixture membership certainty (fit seasons) " + "; ".join(f"{g} {c0[g]:.3f} -> {c1[g]:.3f}" for g in c0) + f"; average {ca0:.3f} -> {ca1:.3f}",
          f"held types lost: {', '.join(f'{r['type']} ({r['method']})' for r in lost.iter_rows(named=True)) or 'none'}; gained: {', '.join(f'{r['type']} ({r['method']})' for r in gained.iter_rows(named=True)) or 'none'}"]
    ok = mk1 > mk0 and mt1 > mt0 and ca1 > ca0 and lost.height == 0
    L.append(f"=> H212 {'HOLDS' if ok else 'fails'} by its pass rule")
    L += ["", "## detail (the adjusted run's log)", *detail]
    (HERE / "h212.txt").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L[:40]))


if __name__ == "__main__":
    main()
