"""Batch C3, I736: do receivers move to teams that already throw deep?

N18 found that a wide receiver's depth of target travels when he changes teams. Movers repeat it at r +0.55 against stayers' +0.68, so movers keep 82% of the repeat (F640). The worry from labour economics is that workers move to firms like the ones they left: if deep receivers mostly sign with teams that already throw deep, part of that 82% belongs to the new team. This card adds the new team's own depth before he joins as a control and measures how much of the 82% is left.

Odds: "20% it breaks; kept 70% (80% 50% to 85%)". Breaks means the kept share after the control falls under 50%.

Pass rule (written before the run): BREAKS (the dream holds) if the share kept after the control (step 7, all seasons) is under 50%. Otherwise HOLDS (F640 stands). In the result file, write the verdict as PASS = breaks or FAIL = F640 stands.
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from n17_common import Out  # noqa: E402
from n18_style import HERE, FLOOR, charted, pairs, per_season, positions, read, season_sums, targets, teams_of, text  # noqa: E402

c = pl.col
LAST = 2024


def control(pr: pl.DataFrame, p: pl.DataFrame) -> tuple[pl.DataFrame, int]:
    """Attach the new team's past depth, made from every receiver except the player."""
    T = p.group_by("team", "season").agg(t_air=c("air").sum(), t_air_n=c("air_n").sum())
    H = p.group_by("pid", "team", "season").agg(h_air=c("air").sum(), h_air_n=c("air_n").sum())
    q = pr.join(T, left_on=["new_team", "season"], right_on=["team", "season"], how="left")
    q = q.join(H, left_on=["pid", "new_team", "season"], right_on=["pid", "team", "season"], how="left")
    q = q.with_columns(c("h_air").fill_null(0.0), c("h_air_n").fill_null(0.0))
    q = q.with_columns(ctrl=(c("t_air") - c("h_air")) / (c("t_air_n") - c("h_air_n")))
    before = q.height
    q = q.filter(c("ctrl").is_finite().fill_null(False))
    return q, before - q.height


def residualize(q: pl.DataFrame) -> tuple[pl.DataFrame, float, float]:
    """Take season means out of all three columns and remove ctrl's straight-line part."""
    d = q.with_columns(
        adot_d=c("adot") - c("adot").mean().over("season"),
        adot_n_d=c("adot_n") - c("adot_n").mean().over("season"),
        ctrl_d=c("ctrl") - c("ctrl").mean().over("season"),
    )
    x = d["ctrl_d"].to_numpy()
    b_next, a_next = np.polyfit(x, d["adot_n_d"].to_numpy(), 1)
    b_now, a_now = np.polyfit(x, d["adot_d"].to_numpy(), 1)
    r = d.with_columns(
        adot_n=pl.Series(d["adot_n_d"].to_numpy() - (a_next + b_next * x)),
        adot=pl.Series(d["adot_d"].to_numpy() - (a_now + b_now * x)),
    )
    return r, float(b_next), float(b_now)


def main() -> None:
    out = Out("c3_i736_assortative")
    p = charted(targets())
    pos = positions()
    teams = teams_of(p)
    s = season_sums(p).join(pos, on=["pid", "season"], how="left")
    wr = s.filter(c("position") == "WR")
    pr = pairs(wr, teams, "adot")

    base = read(pr, "adot")
    out(f"reproduce: {text(base)}")
    if not (base["st_n"] == 1125 and base["mv_n"] == 263 and base["mv_players"] == 177 and round(100 * base["share_kept"]) == 82):
        out(f"BLOCKED: reproduce check {text(base)}")
        out.save()
        return

    q, dropped = control(pr, p)
    out(f"control: {q.height} pairs, {dropped} dropped ({100 * dropped / pr.height:.2f}%)")
    if dropped > 0.05 * pr.height:
        out("BLOCKED: more than 5% of pairs have no control")
        out.save()
        return
    d = q.with_columns(
        adot_d=c("adot") - c("adot").mean().over("season"),
        ctrl_d=c("ctrl") - c("ctrl").mean().over("season"),
    )
    mv = d.filter(c("moved"))
    corr = np.corrcoef(mv["adot_d"].to_numpy(), mv["ctrl_d"].to_numpy())[0, 1]
    out(f"assortative (movers, season means out): r {corr:+.3f}")

    controlled, b_next, b_now = residualize(q)
    out(f"slopes: adot_n ~ ctrl {b_next:+.4f}; adot ~ ctrl {b_now:+.4f}")
    k = read(controlled, "adot")
    out(f"controlled: {text(k)}")

    late = pr.filter(c("season") >= 2009)
    q2, dropped2 = control(late, p)
    out(f"2009 on: control {q2.height} pairs, {dropped2} dropped")
    if dropped2 > 0.05 * late.height:
        out("BLOCKED: more than 5% of late pairs have no control")
        out.save()
        return
    mv2 = q2.filter(c("moved"))
    d2 = q2.with_columns(
        adot_d=c("adot") - c("adot").mean().over("season"),
        ctrl_d=c("ctrl") - c("ctrl").mean().over("season"),
    )
    corr2 = np.corrcoef(d2.filter(c("moved"))["adot_d"].to_numpy(), d2.filter(c("moved"))["ctrl_d"].to_numpy())[0, 1]
    out(f"2009 on, assortative: r {corr2:+.3f}")
    controlled2, b_next2, b_now2 = residualize(q2)
    out(f"2009 on, slopes: adot_n ~ ctrl {b_next2:+.4f}; adot ~ ctrl {b_now2:+.4f}")
    out(f"2009 on, controlled: {text(read(controlled2, 'adot'))}")

    rows = per_season(controlled, "adot", "WR controlled") + per_season(q, "adot", "WR raw")
    pl.DataFrame(rows).write_csv(HERE / "c3_i736_assortative_seasons.csv")

    kept, lo, hi = k["share_kept"], k["kept_lo"], k["kept_hi"]
    out(f"PASS RULE (breaks: kept under 50% after the control): {'YES' if kept < 0.5 else 'no'} (kept {100 * kept:.0f}%, 90% {100 * lo:.0f} to {100 * hi:.0f})")
    out.save()


if __name__ == "__main__":
    main()
