# ruff: noqa: E501
"""war's build: the ladder at the weekly gate, the side rungs, the checks, the board and the saved
outputs (projects/war/BRIEF.md; bets in BUILD_BETS.md; decision 0098).

    python -m pcf.experts.war.run            # everything, logged to MLflow
    python -m pcf.experts.war.run --no-log   # the report only

Then `war.split` and `war.team_part` finish the board (`BOARD`). Version 5 (decision 0118): the
quarterback expert's seat in the weekly forecast, and VOE's job values version 3. Version 6
(decision 0130): the weekly forecast knows the opponent (`war.opponent`). Version 7 (decision
0140): in the player values only, a back's targets count at `ratings.BACK_TARGET_SHARE`; the weekly
forecast still reads the old rates. Version 8 (decision 0150, a candidate): VOE is no input of the
weekly forecast; `VOE_IN_FORECAST` chooses between 7 (in use) and 8. In both, the board's VOE column
counts this season's plays and `war.split` computes the flags, after its final `war_season`.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.contract import check_output
from pcf.core.seal import seal
from pcf.data.gateway import Gateway
from pcf.data.timeline.moments import season_ends
from pcf.experts.war import board as B
from pcf.experts.war import data as D
from pcf.experts.war import gate as T
from pcf.experts.war import opponent as OPP
from pcf.experts.war import priors as PR
from pcf.experts.war import project as P
from pcf.experts.war import ratings as R
from pcf.experts.war import seat as SEAT
from pcf.experts.war import sizing as S
from pcf.validation import calibration

c = pl.col
PROJECT = "war"
# The one place VOE can enter the weekly forecast (decision 0150). True is version 7, in use.
VOE_IN_FORECAST = True


def setting(voe: bool) -> tuple[list[str], int]:
    """(the forecast's base columns, the version) with or without VOE."""
    return (["uv0", "std", "Pv"], 7) if voe else (["uv0", "std"], 8)


FOLDER = Path(__file__).resolve().parents[4] / "projects" / PROJECT / "build"
ALL = tuple(range(2017, 2025))
EARLIER, TEST = tuple(range(2017, 2020)), tuple(range(2020, 2025))
WALK = tuple(range(2018, 2025))
BASE, VERSION = setting(VOE_IN_FORECAST)
# v1, v2: war version 1's; v3: versions 5 and 6's; v4: version 7's as first shipped; v5: the VOE
# column and flags fixed, the same board under 7 and 8 (the setting moves no player value)
BOARD = "board_2024_v5.csv"
BOARD_SEASON = D.LAST
SHUFFLES = 100


@dataclass
class Report:
    lines: list[str] = field(default_factory=list)
    metrics: dict[str, float] = field(default_factory=dict)
    seasons: list[dict] = field(default_factory=list)
    rungs: list[dict] = field(default_factory=list)

    def __call__(self, *text: str) -> None:
        for t in text:
            self.lines.append(t)
            print(t, flush=True)


def fmt(g: tuple) -> str:
    return f"{g[0]:+.3f} (90% {g[1]:+.3f} to {g[2]:+.3f})"


def column_test(
    out: Report,
    name: str,
    df: pl.DataFrame,
    below: list[str],
    col: str,
    seasons=ALL,
    side: bool = True,
) -> dict:
    """One new column beyond the rungs below: pooled, earlier and test seasons, each season, and
    what it removes from a walk-forward fit's squared error."""
    d = df.filter(c("season").is_in(list(seasons)))
    all_ = T.partial(d, below, col, side=side)
    early = T.partial(d.filter(c("season").is_in(list(EARLIER))), below, col, side=side)
    late = T.partial(d.filter(c("season").is_in(list(TEST))), below, col, side=side)
    per = {
        s: T.partial(d.filter(c("season") == s), below, col, nb=0, side=side)[0] for s in seasons
    }
    for s, v in per.items():
        out.seasons.append({"input": name, "season": s, "partial_r": v})
    w = tuple(s for s in WALK if s in seasons)
    a = T.walk_forward(df, below, w, side=side)
    b = T.walk_forward(df, [*below, col], w, side=side)
    err = T.error_gain(a, b)
    res = {"name": name, "rows": d.height, "r": all_, "early": early, "late": late, "err": err,
           "passes": bool(all_[1] > 0), "reverses": bool(early[2] < 0)}  # fmt: skip
    out(
        f"  {name} (n {d.height:,}): partial r {fmt(all_)} -> {'PASSES' if res['passes'] else 'fails'}"
        f"; test 2020-24 {fmt(late)}; earlier 2017-19 {fmt(early)}{' REVERSES' if res['reverses'] else ''}",
        "    by season " + ", ".join(f"{s} {v:+.3f}" for s, v in per.items()),
        f"    walk-forward squared error removed {100 * err[0]:+.3f}% (90% {100 * err[1]:+.3f} to {100 * err[2]:+.3f})",
    )
    out.rungs.append(res)
    out.metrics[f"{name}_partial_r"] = all_[0]
    out.metrics[f"{name}_partial_lo"] = all_[1]
    return res


def carried(res: dict) -> bool:
    return res["passes"] and not res["reverses"]


# ---------------------------------------------------------------- the pieces
def pressure_rates(f: D.Frames, on, m, out: Report) -> pl.DataFrame:
    """I825: a ridge plus-minus on was_pressure a dropback for OL and DL, centred."""
    p = f.plays.filter((c("qb_dropback").fill_null(0) == 1) & c("was_pressure").is_not_null())
    p = p.with_columns(pr=c("was_pressure").cast(pl.Float64))
    seasons = sorted(p["season"].unique().to_list())
    got = R.season_fits(p, on, m, seasons, R.ONE_SEASON, 1, y="pr", offense_sign=-1.0)
    out(f"  pressure plus-minus: {p.height:,} dropbacks, seasons {seasons[0]}-{seasons[-1]}")
    return R.centre(got.join(m, on=R.KEYS), "rate").select(*R.KEYS, g="rate")


def carry(
    out: Report, a: pl.DataFrame, b: pl.DataFrame, m: pl.DataFrame, label: str, seed: int = 4
) -> None:
    """Season-to-season repeat of rating `a` against `b` for players with 200+ plays both years."""
    x = (
        a.rename({"g": "a"})
        .join(b.rename({"g": "b"}), on=R.KEYS)
        .join(m.select(*R.KEYS, "n", "grp"), on=R.KEYS)
    )
    y = x.join(
        x.select("pid", "side", season=c("season") - 1, a2="a", b2="b", n2="n"),
        on=["pid", "season", "side"],
    )
    y = y.filter((c("n") >= 200) & (c("n2") >= 200))
    rng = np.random.default_rng(seed)
    for g in (*R.ONE_SEASON, None):
        q = y if g is None else y.filter(c("grp") == g)
        arr = q.select("a", "a2", "b", "b2").to_numpy()
        ids = q["pid"].to_numpy()
        uniq, inv = np.unique(ids, return_inverse=True)
        idx = [np.flatnonzero(inv == i) for i in range(len(uniq))]
        boot = []
        for _ in range(1000):
            s = np.concatenate([idx[i] for i in rng.integers(0, len(uniq), len(uniq))])
            z = arr[s]
            boot.append(np.corrcoef(z[:, 2], z[:, 3])[0, 1] - np.corrcoef(z[:, 0], z[:, 1])[0, 1])
        ra, rb = np.corrcoef(arr[:, 0], arr[:, 1])[0, 1], np.corrcoef(arr[:, 2], arr[:, 3])[0, 1]
        out(
            f"  {label}, {g or 'OL and DL'} ({q.height} pairs): EPA plus-minus r {ra:+.3f}, pressure {rb:+.3f}; difference {rb - ra:+.3f} (90% {np.percentile(boot, 5):+.3f} to {np.percentile(boot, 95):+.3f})"
        )


def group_columns(
    units, weights, rates, col: str, pos, prefix: str
) -> tuple[pl.DataFrame, list[str]]:
    r = rates.join(pos, on=["pid", "season"], how="left")
    names = []
    for g in D.GROUPS:
        name = f"{prefix}_{g}"
        units = P.add(units, P.project(weights, r.filter(c("grp") == g), col, name))
        names.append(name)
    return units, names


def reproject(
    units: pl.DataFrame, weights: pl.DataFrame, V: pl.DataFrame | None, G: pl.DataFrame
) -> pl.DataFrame:
    """Gate WAR's projection, and VOE's where the forecast has it (`V`), on other lineup weights."""
    x = units.drop("Pg")
    if V is not None:
        x = P.add(x.drop("Pv"), P.project(weights, V, "v", "Pv"))
    return P.add(x, P.project(weights, G, "g", "Pg"))


def lineup_check(out: Report, rows: pl.DataFrame, played: pl.DataFrame) -> None:
    """Does the ACT rule match who played?"""
    act = rows.select("pid", "game_id", "side").with_columns(act=pl.lit(True))
    x = played.join(act, on=["pid", "game_id", "side"], how="left").with_columns(
        c("act").fill_null(False)
    )
    covered = (
        x.group_by("season")
        .agg(share=(c("snaps") * c("act")).sum() / c("snaps").sum())
        .sort("season")
    )
    listed = act.select("pid", "game_id").unique()
    used = listed.join(
        played.select("pid", "game_id", "snaps").unique(["pid", "game_id"]),
        on=["pid", "game_id"],
        how="left",
    )
    out(
        "  lineup rule (roster ACT): share of the snaps actually played by listed players "
        + ", ".join(f"{s} {v:.1%}" for s, v in covered.rows())
    )
    out(
        f"    listed players who played on offense or defense: {used['snaps'].is_not_null().mean():.1%}"
    )


def future_check(
    out: Report, units, rows, played, rates, season: int = 2022, weeks=(1, 5, 12)
) -> None:
    """The projection for a week must not change when that week's and later snaps are deleted."""
    full = P.project(P.weigh(rows, played, units), rates, "g", "p")
    worst = 0.0
    for w in weeks:
        cut = played.filter(~((c("season") == season) & (c("week") >= w)))
        keys = units.filter((c("season") == season) & (c("week") == w)).select(
            "team", "game_id", "side"
        )
        got = P.project(
            P.weigh(rows.join(keys, on=["team", "game_id", "side"], how="semi"), cut, units),
            rates,
            "g",
            "q",
        )
        j = keys.join(full, on=["team", "game_id", "side"]).join(
            got, on=["team", "game_id", "side"]
        )
        worst = max(worst, float((j["p"] - j["q"]).abs().max()))
    out(
        f"  future deletion ({season}, weeks {', '.join(map(str, weeks))}): largest change in a projection {worst:.2e} -> {'pass' if worst < 1e-9 else 'FAIL'}"
    )
    out.metrics["future_check_max_change"] = worst


def ranges(df: pl.DataFrame, cols: list[str]) -> pl.DataFrame:
    """Walk-forward forecasts with q10/q50/q90 from the training fit's errors."""
    out = []
    for s in WALK:
        tr, te = df.filter(c("season") < s), df.filter(c("season") == s)
        if tr.height < 200:
            continue
        X, Xt = T._design(tr, cols, True), T._design(te, cols, True)
        b = np.linalg.lstsq(X, tr["uvg"].to_numpy(), rcond=None)[0]
        e = tr["uvg"].to_numpy() - X @ b
        p = Xt @ b
        out.append(
            te.with_columns(
                mean=pl.Series(p),
                q10=pl.Series(p + np.quantile(e, 0.1)),
                q50=pl.Series(p + np.quantile(e, 0.5)),
                q90=pl.Series(p + np.quantile(e, 0.9)),
            )
        )
    return pl.concat(out)


def opponent_step(out: Report, fc: pl.DataFrame) -> pl.DataFrame:
    """I1275 and I1276 as the last step (`war.opponent`): what it adds by season and side, the
    opponents-shuffled null, and the ranges' coverage on the new misses."""
    out("\n== rung 7: I1275 + I1276, the opponent and the opposing quarterback, defenses only ==")
    new = OPP.add(fc)
    sides = {"both": pl.lit(True), "offense": c("side") == "o", "defense": c("side") == "d"}
    spans = [(str(s), c("season") == s) for s in WALK] + [("2021-2024", c("season") >= 2021)]
    for label, when in spans:
        out(
            f"  {label}: "
            + "; ".join(f"{k} {fmt_pct(OPP.gain(new.filter(when & v)))}" for k, v in sides.items())
        )
    tried = OPP.add(fc, sides=("o",))
    out("  dropped (decision 0130), offenses had they taken the step:")
    for label, when in spans:
        out(f"    {label}: {fmt_pct(OPP.gain(tried.filter(when & sides['offense'])))}")
    late = (c("season") >= 2021) & sides["defense"]
    real = OPP.gain(new.filter(late), draws=2)[0]
    null = [OPP.gain(OPP.add(fc, shuffle=s).filter(late), draws=2)[0] for s in range(1, 20)]
    out(
        f"  opponents shuffled within season and side, 19 copies (defense, 2021-2024): best {100 * max(null):+.2f}%; real {100 * real:+.2f}% beats {sum(real > x for x in null)}"
    )
    rep = calibration.coverage(new.rename({"uvg": "y"}), ["side", "season"])
    out(
        f"  ranges with the opponent: q10-q90 holds {rep['inside']:.1%}, above q50 {rep['above']:.1%}, width {rep['width']:.3f} EPA a play -> {'passes' if rep['passed'] else 'flags'}"
    )
    with pl.Config(tbl_rows=20):
        out(str(rep["groups"]))
    out.metrics["opponent_err_gain_def_2021_2024"] = real
    out.metrics["opponent_coverage"] = rep["inside"]
    return new


def fmt_pct(g: tuple[float, float, float]) -> str:
    return f"{100 * g[0]:+.2f}% ({100 * g[1]:+.2f} to {100 * g[2]:+.2f})"


# ---------------------------------------------------------------- the run
def main(log: bool = True) -> None:
    out = Report()
    out(f"war build, seasons {D.FIRST}-{D.LAST} (the 2025 vault closed)")
    f = D.frames(note=out)
    on = R.on_field(f)
    m = R.meta(on)
    raw = R.gate_raw(f.plays, on, m, D.SEASONS)
    G = R.centre(raw, "rate").select(*R.KEYS, g="rate")
    V = R.voe(f.voe, m) if VOE_IN_FORECAST else None
    H = R.hits(f.plays, on, D.SEASONS)
    out("ratings fit")
    all_units = P.unit_games(f.plays)
    played = P.played_from_snaps(f)
    rows = P.lineup(f, all_units)
    W = P.weigh(rows, played, all_units)
    units = all_units
    if V is not None:
        units = P.add(units, P.project(W, V, "v", "Pv"))
    units = P.add(units, P.project(W, G, "g", "Pg"))
    units = P.add(units, P.project(W, H, "x", "P820"))
    units = units.filter(c("season").is_in(list(ALL)) & c("uv0").is_not_null())
    out(f"unit-games {units.height:,}")

    out("\n== the ladder at the weekly gate (rung 0: the base over last value and season to date) ==")
    if V is not None:
        column_test(out, "rung0_voe", units, ["uv0", "std"], "Pv")
    feats = list(BASE)
    r1 = column_test(out, "rung1_gate_war", units, feats, "Pg")
    for sd, label in (("o", "offense"), ("d", "defense")):
        out(
            f"    {label} alone: {fmt(T.partial(units.filter(c('side') == sd), feats, 'Pg', side=False))}"
        )
    for lab, wk in (("weeks 1-4", (1, 4)), ("weeks 5-18", (5, 22))):
        out(f"    {lab}: {fmt(T.partial(units.filter(c('week').is_between(*wk)), feats, 'Pg'))}")
    if carried(r1):
        feats.append("Pg")
    defense = units.filter(c("side") == "d")
    r2 = column_test(out, "rung2_i820", defense, feats, "P820", side=False)
    if carried(r2):
        feats.append("P820")

    out("\n-- rung 3: I826, in-season updating by stabilization (weeks 5 on)")
    h = R.halves(R.with_field(f.plays, on), on, m, D.SEASONS[:-1])
    K = R.k_table(h, D.SEASONS)
    for row in K.filter(c("season") == BOARD_SEASON).sort("grp").iter_rows(named=True):
        out(
            f"    stabilization K {row['grp']}: {row['k']:.0f} (split-half r {row['r']:+.2f}, {row['pairs']} pairs, {row['n_half']:.0f} a half)"
        )
    gu, hu = PR.in_season(f, on, m, W, G, H, K)
    units = P.add(units, P.project(W, gu, "g", "Pgu", by_row=True))
    units = P.add(units, P.project(W, hu, "x", "P820u", by_row=True))
    late = units.filter(c("week") >= 5)
    r3 = column_test(out, "rung3_i826", late, feats, "Pgu")
    out(
        f"    (reported) updated hits beyond the same, defense: {fmt(T.partial(late.filter(c('side') == 'd'), feats, 'P820u', side=False))}"
    )
    if carried(r3):
        feats.append("Pgu")

    out("\n-- rung 4: I827, a learned blend per group (earlier seasons only, 2018 on)")
    pos = f.positions.select(pid="gsis_id", season="season", grp=pl.coalesce("grp", "grp_any"))
    units, gn = group_columns(units, W, G, "g", pos, "g")
    vn = []
    if V is not None:
        units, vn = group_columns(units, W, V, "v", pos, "v")
    blend = T.walk_forward(units, ["uv0", "std", *gn, *vn, "P820"], WALK)
    units = units.with_columns(blend=blend["pred"])
    r4 = column_test(out, "rung4_i827", units.drop_nulls("blend"), feats, "blend", seasons=WALK)
    if carried(r4):
        feats.append("blend")

    out("\n-- rung 5: I825, pressure plus-minus for the line")
    Pp = pressure_rates(f, on, m, out)
    carry(out, G, Pp, m, "I825 holds: carry s to s+1")
    units = P.add(units, P.project(W, Pp, "g", "Pp"))
    below = [x for x in feats if x != "blend"]
    r5 = column_test(out, "rung5_i825", units, below, "Pp")
    if carried(r5):
        feats.append("Pp")
        below.append("Pp")
    out("\n-- rung 6: I1258, qb-talent in the quarterback's seat (the starter expected on Saturday)")
    units = SEAT.add(units, SEAT.seats(ALL[0], ALL[-1]))
    r6 = column_test(out, "rung6_qb_seat", units, below, "qb")
    if carried(r6):
        feats.append("qb")
        below.append("qb")
    out(f"\nshipped columns: {feats}")

    out(f"\n== shipped forecast against {' + '.join(BASE)} (walk-forward, 2018-2024) ==")
    base_fc = T.walk_forward(units, BASE, WALK)
    for label, cols in (
        ("gate WAR", [*BASE, "Pg"]),
        ("+ rushers", [*BASE, "Pg", "P820"]),
        ("shipped", [x for x in feats if x != "blend"]),
    ):
        got = T.walk_forward(units, cols, WALK)
        err = T.error_gain(base_fc, got)
        d = got.drop_nulls("pred")
        mae = float((d["uvg"] - d["pred"]).abs().mean())
        mae0 = float(
            (base_fc.drop_nulls("pred")["uvg"] - base_fc.drop_nulls("pred")["pred"]).abs().mean()
        )
        out(
            f"  {label}: squared error {100 * err[0]:+.3f}% lower (90% {100 * err[1]:+.3f} to {100 * err[2]:+.3f}); mean absolute error {mae0:.4f} -> {mae:.4f} EPA a play"
        )
        out.metrics[f"vs_base_{label.replace(' ', '_').replace('+', 'plus')}_err_gain"] = err[0]

    out("\n== the side rungs ==")
    rk = PR.rookie_prior(f, G, m, D.SEASONS[1:])
    units = P.add(units, P.project(W, pl.concat([G, rk.select(G.columns)]), "g", "Pgr"))
    out(f"  I828: {rk.height:,} player-seasons given a draft-slot prior")
    column_test(out, "i828_all_weeks", units, below, "Pgr")
    column_test(out, "i828_weeks_1_8", units.filter(c("week") <= 8), below, "Pgr")
    ct = PR.contract_prior(f, D.SEASONS[1:])
    units = P.add(units, P.project(W, ct, "x", "Pc"))
    have = ct.select("pid", season=c("season") + 1).unique().with_columns(has=pl.lit(1.0))
    cov = (
        W.join(have, on=["pid", "season"], how="left")
        .group_by("season")
        .agg(miss=1 - (c("w") * c("has").fill_null(0)).sum() / c("w").sum())
        .sort("season")
    )
    miss = dict(cov.rows())
    bad = max(miss[s] for s in TEST) > 0.20 or (miss[TEST[0]] - miss[TEST[-1]]) > 0.10
    out(
        "  I823 snapshot check: share of lineup weight with no contract signed by last season: "
        + ", ".join(f"{s} {miss[s]:.1%}" for s in ALL)
    )
    out(f"    -> {'FAILS (reported, not shipped)' if bad else 'passes'}")
    column_test(out, "i823_contracts", units, below, "Pc")
    lev = R.touch(R.with_field(f.plays, on), m, weight="leverage").join(
        m.select(*R.KEYS, "grp"), on=R.KEYS
    )
    Gl = pl.concat(
        [
            raw.filter(~c("grp").is_in(list(R.TOUCH))).select(*R.KEYS, "grp", "rate"),
            lev.select(*R.KEYS, "grp", "rate"),
        ],
        how="vertical_relaxed",
    )
    Gl = R.centre(Gl, "rate").select(*R.KEYS, g="rate")
    units = P.add(units, P.project(W, Gl, "g", "Pgl"))
    column_test(out, "i809_leverage", units, below, "Pgl")

    out("\n== I830: snap-count shares against participation shares ==")
    alt = reproject(units, P.weigh(rows, P.played_from_field(on, f), all_units), V, G)
    a_ = T.partial(alt, BASE, "Pg")
    ok = abs(r1["r"][0] - a_[0]) <= 0.02 and r1["r"][1] > 0
    out(
        f"  participation shares: {fmt(a_)}; snap counts: {fmt(r1['r'])}; difference {r1['r'][0] - a_[0]:+.3f} -> {'holds' if ok else 'fails'}"
    )

    out("\n== the lineup: the ACT rule against who played ==")
    lineup_check(out, rows, played)
    act = reproject(units, P.weigh(played.select(P.LINEUP), played, all_units), V, G)
    out(
        f"  gate WAR with the lineup that actually played (the ceiling): {fmt(T.partial(act, BASE, 'Pg'))}"
    )

    out("\n== signal, planted effect, future deletion ==")
    null = [T.partial(T.shuffled(units, "Pg", s), BASE, "Pg", nb=0)[0] for s in range(SHUFFLES)]
    beaten = sum(r1["r"][0] > x for x in null)
    out(
        f"  Pg shuffled within week and side, {SHUFFLES} times: largest {max(null):+.3f}; real {r1['r'][0]:+.3f} beats {beaten}"
    )
    out.metrics["shuffles_beaten"] = float(beaten)
    out(
        f"  W37: planted +0.1 sd of the projection -> {T.partial(T.planted(units, 'Pg'), BASE, 'Pg', nb=0)[0]:+.3f} (about real + 0.1)"
    )
    future_check(out, all_units, rows, played, G)

    out("\n== calibration of the weekly forecast (shipped columns) ==")
    base_df = units.drop_nulls("blend") if "blend" in feats else units
    fc = ranges(base_df, feats)
    rep = calibration.coverage(
        fc.rename({"uvg": "y"}).with_columns(
            wk=pl.when(c("week") <= 4).then(pl.lit("1-4")).otherwise(pl.lit("5+"))
        ),
        ["side", "season", "wk"],
    )
    out(
        f"  unit-game ranges: q10-q90 holds {rep['inside']:.1%}, above q50 {rep['above']:.1%}, width {rep['width']:.3f} EPA a play -> {'passes' if rep['passed'] else 'flags'}"
    )
    out(str(rep["groups"]))
    out.metrics["unit_coverage"] = rep["inside"]
    fc = opponent_step(out, fc)

    out("\n== the margin above (I829) ==")
    margin_test(out, f, units)

    # ---- the player values' own path (decision 0140). Everything above, the weekly forecast, reads
    # G, K and `R.involvements`; everything below, the values, reads the value_* twins.
    out("\n== the board (ratings) ==")
    value_raw, value_G, value_K, counted = player_values(f, on, m, raw, h)
    out(
        f"  player values: a back's targets count {R.BACK_TARGET_SHARE:g} of the play beside his runs, the passer "
        f"{1 - R.BACK_TARGET_SHARE:g} on them ({counted.filter((c('grp') == 'RB') & (c('w') < 1)).height:,} targets)"
    )
    # VOE, the board's comparison column only: its rates on this season's plays
    voe_raw = R.voe(R.season_chances(f.voe, f.plays), m, raw=True)
    # the reliability grade counts every touch, as it did before: participation listed or not
    ratings = B.ratings_table(
        f, on, m, value_raw, voe_raw, value_K, counted=R.value_involvements(f.plays, m)
    )
    ct_next = PR.contract_prior(f, range(D.FIRST + 1, D.LAST + 2))
    form = contract_prior_test(out, ratings, ct_next)
    ratings, scored = B.next_ranges(ratings, tests=range(2019, 2025), contracts=ct_next, form=form)
    rep = calibration.coverage(scored, ["grp", "season"])
    out(
        f"  next-season rate ranges ({scored.height:,} pairs 2019-2024): q10-q90 holds {rep['inside']:.1%}, above q50 {rep['above']:.1%} -> {'passes' if rep['passed'] else 'flags'}"
    )
    out(str(rep["groups"]))
    out.metrics["rating_coverage"] = rep["inside"]
    pos = f.positions.select(pid="gsis_id", season="season", grp=pl.coalesce("grp", "grp_any"))
    su = S.unit_columns(units, W, value_G, pos)
    out(
        "\n== I831: one scale for every position (the board only; the shipped forecast is unchanged) =="
    )
    ratings, mults = size_board(out, su, ratings, H)
    sizing_test(out, f, on, su, ratings)
    board, spec = board_of(out, f, ratings, H)
    extra_checks(out, f, ratings, H, board)

    out("\n== stabilization (share of a rating expected to hold) ==")
    out(str(K.filter(c("season") == BOARD_SEASON).sort("grp")))

    finish(out, log, fc, ratings, board, spec, feats, mults)


def contract_prior_test(out: Report, ratings: pl.DataFrame, ct: pl.DataFrame) -> str:
    """The contract as the prior a thin history is shrunk toward, against the plain group mean and
    a fitted intercept, on next season's rate. Returns the form that ships."""
    scored = {}
    for form in B.PRIORS:
        x, pairs = B.next_ranges(ratings, tests=range(2019, 2024), contracts=ct, form=form)
        scored[form] = pairs.select(
            "pid",
            "side",
            "season",
            "y",
            grade=c("grade").fill_null(0),
            **{form: c("grade") * c("cr") + (1 - c("grade").fill_null(0)) * c("prior")},
        )
    j = scored["plain"]
    for form in B.PRIORS[1:]:
        j = j.join(scored[form].select("pid", "side", "season", form), on=["pid", "side", "season"])
    thin = j.filter(c("grade") < 0.5).sort("pid", "side", "season")
    out(
        "\n== the contract as a skill prior (thin histories: grade under 0.5; forecast seasons 2020-2024) =="
    )
    _, who = np.unique(thin["pid"].to_numpy(), return_inverse=True)
    se = {f_: np.bincount(who, (thin["y"] - thin[f_]).to_numpy() ** 2) for f_ in B.PRIORS}
    rng = np.random.default_rng(5)
    picks = [rng.integers(0, len(se["plain"]), len(se["plain"])) for _ in range(2000)]
    wins = []
    for base in ("plain", "intercept"):
        gain = 1 - se["contract"].sum() / se[base].sum()
        boot = [1 - se["contract"][p].sum() / se[base][p].sum() for p in picks]
        lo, hi = np.percentile(boot, [5, 95])
        wins.append(lo > 0)
        out(
            f"  against {base}: squared error {100 * gain:+.2f}% lower (90% {100 * lo:+.2f} to {100 * hi:+.2f}); {thin.height:,} player-seasons, {len(se[base]):,} players"
        )
        out.metrics[f"contract_prior_vs_{base}"] = float(gain)
    gain = 1 - se["intercept"].sum() / se["plain"].sum()
    out(f"  (the intercept alone against plain: {100 * gain:+.2f}%)")
    for s in sorted(thin["season"].unique()):
        q = thin.filter(c("season") == s)
        e = {f_: float(((q["y"] - q[f_]) ** 2).sum()) for f_ in B.PRIORS}
        out(
            f"    {s + 1}: against plain {100 * (1 - e['contract'] / e['plain']):+.2f}%, against intercept {100 * (1 - e['contract'] / e['intercept']):+.2f}% ({q.height:,})"
        )
        out.seasons.append(
            {
                "input": "contract_prior_vs_plain",
                "season": int(s) + 1,
                "partial_r": 1 - e["contract"] / e["plain"],
            }
        )
    rest = j.filter(c("grade") >= 0.5)
    e = {f_: float(((rest["y"] - rest[f_]) ** 2).sum()) for f_ in B.PRIORS}
    out(
        f"  (reported) full histories, grade 0.5+: against plain {100 * (1 - e['contract'] / e['plain']):+.2f}% ({rest.height:,})"
    )
    group = ratings.select("pid", "side", "season", "grp").unique(["pid", "side", "season"])
    by = thin.join(group, on=["pid", "side", "season"], how="left").sort("grp")
    parts = []
    for (g,), q in by.group_by("grp", maintain_order=True):
        e = {f_: float(((q["y"] - q[f_]) ** 2).sum()) for f_ in B.PRIORS}
        parts.append(
            f"{g} {100 * (1 - e['contract'] / e['plain']):+.1f}%/{100 * (1 - e['contract'] / e['intercept']):+.1f}% ({q.height})"
        )
    out(
        "  (after the fact, not the rule) by group, against plain / against intercept: "
        + ", ".join(parts)
    )
    form = "contract" if all(wins) else "plain"
    out(f"  -> next season's rates and ranges use the {form} prior")
    return form


def size_board(out: Report, su: pl.DataFrame, ratings: pl.DataFrame, hits: pl.DataFrame):
    """The sized columns, each season's multipliers fit on unit-games through that season."""
    parts, tables = [], []
    for s in ALL:
        mults = S.multipliers(su, s)
        parts.append(S.sized(ratings.filter(c("season") == s), hits, mults))
        tables.append(mults.with_columns(through=pl.lit(s)))
    mults = pl.concat(tables)
    for row in mults.filter(c("through") == BOARD_SEASON).iter_rows(named=True):
        out(
            f"  multiplier {row['term']:4} raw {row['raw']:+.2f} (se {row['se']:.2f}) -> {row['m']:.2f}"
        )
    out(
        f"  (fit on unit-games through {BOARD_SEASON}; prior sd around 1: {mults.filter(c('through') == BOARD_SEASON)['tau'][0]:.2f})"
    )
    for g in (*S.TERMS["o"], *S.TERMS["d"]):
        v = mults.filter(c("term") == g).sort("through")["m"]
        out(f"    {g} through 2017..{BOARD_SEASON}: " + ", ".join(f"{x:.2f}" for x in v))
    early = ratings.filter(c("season") < ALL[0])
    return pl.concat([early, *parts], how="diagonal_relaxed"), mults


def sizing_test(
    out: Report, f: D.Frames, on: pl.DataFrame, su: pl.DataFrame, ratings: pl.DataFrame
) -> None:
    ab = S.absences(on, f.plays)
    seasons = range(2018, D.LAST + 1)
    sets = {
        name: S.seasons_values(ratings, col, seasons)
        for name, col in (("before", "v_before"), ("sized", "v_forward"))
    }
    got = S.absence_slopes(su, ab, sets)
    out(
        f"  missed games: {ab.filter(c('season') >= 2018).height:,} absences of regulars, 2018-{D.LAST}"
    )
    for name in sets:
        for lab, key in (("real", name), ("fake dates", f"{name}|fake")):
            g = got[key]
            lo, hi = np.percentile(g["boot"], [5, 95])
            out(f"    {name}, {lab}: slope {g['slope']:+.2f} (90% {lo:+.2f} to {hi:+.2f})")
            out.metrics[f"slope_{name}_{lab.replace(' ', '_')}"] = g["slope"]
    for lab, fake in (("raw", False), ("net of the placebo", True)):

        def val(name, k, fake=fake):
            v = got[name][k]
            return v - got[f"{name}|fake"][k] if fake else v

        d = np.abs(1 - val("before", "slope")) - np.abs(1 - val("sized", "slope"))
        boot = np.abs(1 - val("before", "boot")) - np.abs(1 - val("sized", "boot"))
        lo, hi = np.percentile(boot, [5, 95])
        out(
            f"  sized nearer 1 by ({lab}): {d:+.2f} (90% {lo:+.2f} to {hi:+.2f}) -> {'holds' if lo > 0 else 'fails'}"
        )
        out.metrics[f"sizing_nearer_{'net' if fake else 'raw'}"] = float(d)
    # reported: the sized values summed as one column at the gate (never shipped)
    W = P.weigh(P.lineup(f, P.unit_games(f.plays)), P.played_from_snaps(f), P.unit_games(f.plays))
    x = P.add(su, P.project(W, ratings.select("pid", "season", "side", g="v_forward"), "g", "Ps"))
    x = x.filter(c("season") >= 2018)
    out(
        f"  (reported) the sized sum as one gate column, 2018-{D.LAST}: partial r {fmt(T.partial(x, BASE, 'Ps'))}; gate WAR's column on the same games: {fmt(T.partial(x, BASE, 'Pg'))}"
    )


def extra_checks(
    out: Report, f: D.Frames, ratings: pl.DataFrame, hits: pl.DataFrame, board: pl.DataFrame
) -> None:
    """The spot-check's extra checks, and the line's team leakage."""
    out("\n-- the spot-check's extra checks")
    b23 = ratings.filter((c("season") == 2023) & (c("n") >= 200))
    for g in ("DL", "LB"):
        q = b23.filter(c("grp") == g)
        v = q["voe_points"].fill_null(0)
        out(
            f"  2023 board, {g} against VOE: sized r {np.corrcoef(q['forward_points'], v)[0, 1]:+.2f}, season value r {np.corrcoef(q['season_points'], v)[0, 1]:+.2f}, before r {np.corrcoef(q['points'], v)[0, 1]:+.2f} (n {q.height}; bar 0.6)"
        )
    sd = board.group_by("grp").agg(
        before=c("war_before").std(),
        season=c("war_season").std(),
        forward=c("war_forward").std(),
        voe=c("voe_war").std(),
    )
    sd = sd.sort("grp")
    out("  spread (sd of wins), 2024: group, before, season value, forward, VOE")
    for row in sd.iter_rows(named=True):
        out(
            f"    {row['grp']}: {row['before']:.2f}, {row['season']:.2f}, {row['forward']:.2f}, {row['voe']:.2f}"
        )
    over = [
        r["grp"]
        for r in sd.iter_rows(named=True)
        if r["grp"] != "OL" and r["forward"] > 2 * r["voe"]
    ]
    out(f"  groups (not OL) whose forward spread is over twice VOE's: {over or 'none'}")
    for col in ("war_forward", "war_season"):
        for g in ("OL", "DL"):
            share, null = S.between_team(board, g, col)
            out(
                f"  {g}: share of the {col} spread between teams {share:.0%} (teams shuffled, 95th percentile {null:.0%})"
            )


def margin_test(out: Report, f: D.Frames, units: pl.DataFrame) -> None:
    g = f.games.filter((c("game_type") == "REG") & c("home"))
    side = units.pivot(on="side", index=["team", "game_id"], values="Pg")
    x = g.select("game_id", "season", "week", "team", "opponent", "margin", "spread").join(
        side, on=["team", "game_id"]
    )
    x = x.join(
        side.rename({"team": "opponent", "o": "oo", "d": "od"}), on=["opponent", "game_id"]
    ).join(f.elo, on="game_id")
    x = x.with_columns(
        edge=c("o") + c("d") - c("oo") - c("od"),
        wk=c("season").cast(pl.String) + "_" + c("week").cast(pl.String),
    )
    x = x.drop_nulls(["margin", "spread", "elo", "edge"])
    out(
        f"  {x.height:,} games: corr(edge, margin) {np.corrcoef(x['edge'], x['margin'])[0, 1]:+.3f}; corr(spread, margin) {np.corrcoef(x['spread'], x['margin'])[0, 1]:+.3f}; corr(elo, margin) {np.corrcoef(x['elo'], x['margin'])[0, 1]:+.3f}"
    )
    for base in (["elo"], ["elo", "spread"]):
        r = T.partial(x, base, "edge", y="margin", cluster="wk", side=False)
        out(f"  edge beyond {' and '.join(base)}: partial r {fmt(r)}")
        out.metrics[f"margin_beyond_{'_'.join(base)}"] = r[0]


def player_values(f: D.Frames, on: pl.DataFrame, m: pl.DataFrame, raw: pl.DataFrame, h: pl.DataFrame):
    """The player values' rates (decision 0140): (raw rates, centred rates, K, the touches counted).
    `raw` and `h` are the weekly forecast's raw rates and split halves; only the touch groups differ."""
    field = R.with_field(f.plays, on)
    counted = R.value_involvements(field, m)
    touched = (
        R.touch(field, m, counted=counted)
        .filter(c("season").is_in(list(D.SEASONS)))
        .join(m, on=R.KEYS)
    )
    value_raw = pl.concat(
        [touched.select(raw.columns), raw.filter(~c("grp").is_in(list(R.TOUCH)))],
        how="vertical_relaxed",
    )
    value_G = R.centre(value_raw, "rate").select(*R.KEYS, g="rate")
    value_K = R.k_table(R.value_halves(h, counted, m, D.SEASONS[:-1]), D.SEASONS)
    return value_raw, value_G, value_K, counted


def names_of() -> pl.DataFrame:
    v = Gateway().view(D.END_OF_TIME, "retrospective", {"player_game": ("roster",)})
    return (
        v.table("player_game", seasons=[BOARD_SEASON])
        .select(pid="gsis_id", name="full_name")
        .unique("pid")
    )


def board_of(
    out: Report, f: D.Frames, ratings: pl.DataFrame, hits: pl.DataFrame
) -> tuple[pl.DataFrame, pl.DataFrame]:
    ppw = B.points_per_win(f.games, BOARD_SEASON)
    out(f"  points a win costs (team-seasons before {BOARD_SEASON}): {ppw:.1f}")
    out.metrics["points_per_win"] = ppw
    names = names_of()
    x = ratings.filter(c("season") == BOARD_SEASON).join(names, on="pid", how="left")
    x = x.with_columns(
        war_season=c("season_points") / ppw,
        war_forward=c("forward_points") / ppw,
        war_before=c("points") / ppw,
        voe_war=c("voe_points").fill_null(0) / ppw,
        note=pl.when(c("grp") == "OL").then(pl.lit("line: team leaks in")).otherwise(pl.lit("")),
    )
    h = hits.filter(c("season") == BOARD_SEASON).select("pid", "side", rush_hits="x")
    x = x.join(h, on=["pid", "side"], how="left").filter(c("n") >= 200)
    out(f"  {BOARD_SEASON} board: {x.height} players with 200+ plays (flags: war.split)")
    x = x.rename({"mean": "next_rate", "q10": "next_q10", "q90": "next_q90"})
    cols = [
        "name",
        "grp",
        "team",
        "n",
        "war_forward",
        "war_season",
        "voe_war",
        "grade",
        "next_rate",
        "next_q10",
        "next_q90",
    ]
    with pl.Config(
        tbl_rows=30, tbl_cols=12, tbl_width_chars=200, float_precision=2, fmt_str_lengths=24
    ):
        out(
            "  top 15 by forward value:",
            str(x.sort("war_forward", descending=True).select(cols).head(15)),
        )
        out(
            "  top 10 by season value:",
            str(x.sort("war_season", descending=True).select(cols).head(10)),
        )
        for g in ("DL", "LB", "DB", "OL"):
            out(
                f"  top 8 {g} by forward value:",
                str(
                    x.filter(c("grp") == g)
                    .sort("war_forward", descending=True)
                    .select(cols)
                    .head(8)
                ),
            )
    spread = x.group_by("grp").agg(sd=c("war_forward").std()).sort("sd", descending=True)
    out(
        "  spread of forward value by group (sd of wins): "
        + ", ".join(f"{g} {v:.2f}" for g, v in spread.rows())
    )
    spec = B.specialists(f.kicks, BOARD_SEASON, ppw).join(names, on="pid", how="left")
    with pl.Config(tbl_rows=12, float_precision=2):
        out("  special teams gut check (points over expected, from their own kicks):")
        out(
            str(
                spec.sort("points", descending=True)
                .select("name", "grp", "points", "wins", "chances", "worth")
                .head(8)
            )
        )
    top_qb = float(x.filter(c("grp") == "QB")["war_forward"].max())
    out(
        f"  top specialist {spec['wins'].max():.2f} wins against the top QB's {top_qb:.2f}; specialists credited more than their kicks could be worth: {int((spec['points'].abs() > spec['worth']).sum())}"
    )
    return x, spec


def finish(out: Report, log: bool, fc, ratings, board, spec, feats, mults) -> None:
    from pcf.core import tracking

    ends = season_ends(Gateway().calendar)
    seasons = pl.DataFrame({"season": list(ends), "at": list(ends.values())}).with_columns(
        c("season").cast(pl.Int32), c("at").cast(pl.Datetime("us", "UTC"))
    )
    games = (
        Gateway()
        .view(D.END_OF_TIME, "retrospective", {"team_game": ("schedule",)})
        .table("team_game", seasons=list(ALL))
    )
    kick = games.filter(c("home")).select("game_id", "kickoff")
    FOLDER.mkdir(parents=True, exist_ok=True)
    run_id = "no-log"
    shipped = "+".join([x for x in feats if x not in ("uv0", "std")] + ["opp(d)", "opp_qb(d)"])

    def tables(rid: str) -> tuple[pl.DataFrame, pl.DataFrame]:
        common = {
            "model": pl.lit(f"{PROJECT}:{shipped}"),
            "model_version": pl.lit(str(VERSION)),
            "run_id": pl.lit(rid),
        }
        hist = ratings.join(seasons, on="season").select(
            gsis_id="pid", season="season", side="side", group="grp", team="team", plays="n", vol="vol", rate="rate",
            repl="repl", points="points", season_points="season_points", forward_points="forward_points", multiplier="mult", grade="grade", voe_points="voe_points",
            quantity=pl.lit("war_next_rate"), mean="mean", q10="q10", q50="q50", q90="q90",
            as_of="at", train_end="at", cadence=pl.lit("retrospective"), **common,
        ).drop_nulls(["mean", "q10"])  # fmt: skip
        prev = seasons.select(season=c("season") + 1, prev="at")
        uni = fc.join(kick, on="game_id").join(prev, on="season", how="left")
        voe_col = [x for x in ("Pv",) if x in uni.columns]
        uni = uni.select(
            "game_id", "team", "side", "season", "week", *voe_col, "Pg", "P820", "Pgu", "qb", *OPP.OWN, "opp", "opp_qb", actual="uvg",
            quantity=pl.lit("war_unit_epa"), mean="mean", q10="q10", q50="q50", q90="q90",
            as_of=(c("kickoff") - pl.duration(hours=1)).cast(pl.Datetime("us", "UTC")),
            train_end="prev", cadence=pl.lit("in_season"), **common,
        )  # fmt: skip
        return hist, uni

    if log:
        train_end = seasons.filter(c("season") == D.LAST)["at"].item()
        with tracking.attempt(
            PROJECT, train_end=train_end, name="war build", params={"features": ",".join(feats)}
        ) as run:
            for res in out.rungs:
                with tracking.rung(res["name"]) as r:
                    r.takeaways(
                        f"{res['name']}: partial r {fmt(res['r'])}; {'passes' if res['passes'] else 'fails'}; earlier seasons {fmt(res['early'])}."
                    )
                    tracking.log_metrics(
                        {
                            "partial_r": res["r"][0],
                            "lo": res["r"][1],
                            "hi": res["r"][2],
                            "err_gain": res["err"][0],
                        }
                    )
            run_id = run.info.run_id
            hist, uni = tables(run_id)
            folder = get_config().zone("outputs") / PROJECT / run_id
            folder.mkdir(parents=True, exist_ok=True)
            hist.write_parquet(folder / "history.parquet")
            uni.write_parquet(folder / "units.parquet")
            board.write_parquet(folder / "board.parquet")
            mults.write_parquet(folder / "multipliers.parquet")
            tracking.log_metrics({k: float(v) for k, v in out.metrics.items()})
            tracking.log_text("\n".join(out.lines), "report.txt")
    else:
        hist, uni = tables(run_id)
    check_output(hist, ["gsis_id", "season", "side"])
    check_output(uni, ["game_id", "team", "side"])
    out(f"\noutputs: history {hist.height:,} rows, units {uni.height:,} rows, run {run_id}")
    pl.DataFrame(out.seasons).write_csv(FOLDER / "gains_by_season.csv", float_precision=4)
    mults.write_csv(FOLDER / "multipliers.csv", float_precision=4)
    board.select(
        "name",
        "grp",
        "team",
        "n",
        "war_forward",
        "war_season",
        "war_before",
        "voe_war",
        "grade",
        "next_rate",
        "next_q10",
        "next_q90",
        "rush_hits",
        "note",
    ).sort("war_forward", descending=True).write_csv(FOLDER / BOARD, float_precision=3)
    spec.write_csv(FOLDER / "specialists_2024.csv", float_precision=3)
    (FOLDER / "report.txt").write_text("\n".join(out.lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    seal()
    a = argparse.ArgumentParser()
    a.add_argument("--no-log", action="store_true")
    main(log=not a.parse_args().no_log)
