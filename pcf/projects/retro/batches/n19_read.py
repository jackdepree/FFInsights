"""N19, step 4: the football read, and two checks made after the result (labelled as such).

Nothing here changes the verdict."""

# ruff: noqa: E501

from __future__ import annotations

import n19_common as N
import numpy as np
import polars as pl

from pcf.config import get_config

c = pl.col


def after_the_result(out: N.Out, p: pl.DataFrame, call: pl.DataFrame) -> None:
    out("== after the result: each side with only the values shuffled (999 copies) ==")
    teams = N.Teams(p)
    amb = teams.p["amb"].to_numpy()
    side = teams.cells["side"].to_numpy()
    rng = np.random.default_rng(N.SEED + 6)
    real = teams.dev(amb) ** 2
    null = []
    for _ in range(999):
        x = amb.copy()
        for g in teams.groups:
            x[g] = amb[g[rng.permutation(len(g))]]
        null.append(teams.dev(x) ** 2)
    null = np.array(null)
    for s in ("offense", "defense"):
        a, b = real[side == s].mean(), null[:, side == s].mean(axis=1)
        out(
            f"{s}: variance {a / b.mean():.2f} of the copies' mean, beats {int((a > b).sum())} of 999"
        )
    # which positions carry the offense's repeat: one position's players dropped at a time
    out("== after the result: offense repeat with one position left out (same / changed) ==")
    pr_rng = np.random.default_rng(N.SEED + 7)
    for drop in ("QB", "RB", "WR", "TE", "OL", "WR,TE"):
        q = p.filter((c("side") == "offense") & ~c("pos").is_in(drop.split(",")))
        t = N.Teams(q)
        r = N.repeat(t.dev(t.p["amb"].to_numpy()), N.pairs(t, call), pr_rng, draws=500)
        out(
            f"  without {drop}: {r['r_same']:+.2f} ({r['lo']:+.2f} to {r['hi']:+.2f}) / {r['r_changed']:+.2f}"
        )

    obvious_input(out, p, call)


def obvious_input(out: N.Out, p: pl.DataFrame, call: pl.DataFrame) -> None:
    """Is the offense's ambiguity just its personnel habits? A lineman's codes are only snap shares,
    so they carry the team's mix. The team's mix is read from its linemen's two shares."""
    out("== after the result: offense ambiguity beside the team's personnel mix ==")
    f = get_config().zone("outputs") / "roles-archetypes-v2" / N.RUN / "history.parquet"
    h = pl.scan_parquet(f).filter((c("season") <= N.LAST) & (c("pos") == "OL")).collect()
    mix = h.group_by("team", season=c("season").cast(pl.Int64)).agg(
        heavy=(c("heavy-set share") * c("snaps")).sum() / c("snaps").sum(),
        passing=(c("pass-snap share") * c("snaps")).sum() / c("snaps").sum(),
    )
    q = p.filter(c("side") == "offense")
    t = N.Teams(q)
    m = t.cells.join(mix, on=["team", "season"], how="left", maintain_order="left")
    m = m.with_columns(c("heavy", "passing") - c("heavy", "passing").mean().over("season"))
    dev = t.dev(t.p["amb"].to_numpy())
    A = np.column_stack([np.ones(t.n), m["heavy"].to_numpy(), m["passing"].to_numpy()])
    left = dev - A @ np.linalg.lstsq(A, dev, rcond=None)[0]
    pr = N.pairs(t, call)
    rng = np.random.default_rng(N.SEED + 8)
    heavy = m["heavy"].to_numpy()
    out(
        f"  ambiguity against heavy-set share r {N.corr(dev, heavy):+.2f}, against pass-snap share r {N.corr(dev, m['passing'].to_numpy()):+.2f}; the two explain {1 - np.var(left) / np.var(dev):.0%} of the offense's spread"
    )
    for label, v in (
        ("heavy-set share itself", heavy),
        ("ambiguity", dev),
        ("ambiguity with the mix taken out", left),
    ):
        r = N.repeat(v, pr, rng)
        out(
            f"  {label}: same coordinator {r['r_same']:+.3f} ({r['lo']:+.3f} to {r['hi']:+.3f}), after a change {r['r_changed']:+.3f}"
        )


def names() -> pl.DataFrame:
    f = get_config().zone("raw") / "nflverse" / "players" / "players.parquet"
    if not f.exists():
        f = get_config().zone("raw") / "nflverse" / "players.parquet"
    return (
        pl.read_parquet(f, columns=["gsis_id", "display_name"])
        .drop_nulls()
        .unique("gsis_id", keep="first")
    )


def football(out: N.Out, p: pl.DataFrame, call: pl.DataFrame) -> None:
    p = p.join(names(), on="gsis_id", how="left")
    # his excess: ambiguity minus the average at his position that season
    p = p.with_columns(excess=c("amb") - c("amb").mean().over("season", "pos"))
    t = p.group_by("team", "season", "side").agg(
        amb=(c("amb") * c("snaps")).sum() / c("snaps").sum(),
        excess=(c("excess") * c("snaps")).sum() / c("snaps").sum(),
    )
    t = t.with_columns(dev=c("amb") - c("amb").mean().over("season", "side"), side_snaps=pl.lit(0))
    t = t.join(
        call.select("team", "season", "side", "name", "hc_name"),
        on=["team", "season", "side"],
        how="left",
    )
    t = t.drop("side_snaps").sort("side", "excess", "team", "season")
    t.write_csv(N.HERE / "n19_team_seasons.csv", float_precision=4)

    def drivers(rows: pl.DataFrame, sign: int, k: int = 4) -> str:
        q = p.join(rows.select("team", "season", "side"), on=["team", "season", "side"], how="semi")
        g = q.group_by("gsis_id", "display_name", "pos").agg(
            w=(c("excess") * c("snaps")).sum(), snaps=c("snaps").sum(), seasons=pl.len(),
            read=c("pred").filter(c("pred") != c("pos")).mode().sort().first(), amb=(c("amb") * c("snaps")).sum() / c("snaps").sum(),
        )  # fmt: skip
        g = g.sort(c("w") * sign, "gsis_id", descending=[True, False]).head(k)
        return "; ".join(
            f"{r['display_name']} ({r['pos']}{' read as ' + r['read'] if r['read'] else ''}, {r['amb']:.0%}{', ' + str(r['seasons']) + ' seasons' if r['seasons'] > 1 else ''})"
            for r in g.iter_rows(named=True)
        )

    for side in ("offense", "defense"):
        s = t.filter(c("side") == side)
        out(
            f"\n===== {side}: team-seasons, by ambiguity beyond the position average (points) ====="
        )
        for label, rows, sign in (
            ("most blurred", s.sort("excess", "team", descending=[True, False]).head(6), 1),
            ("cleanest", s.sort("excess", "team").head(6), -1),
        ):
            out(f"-- {label} --")
            for i in range(rows.height):
                r = rows.row(i, named=True)
                out(
                    f"  {r['season']} {r['team']}: {100 * r['excess']:+.1f} (ambiguity {r['amb']:.0%}); coordinator {r['name'] or 'none named'}, head coach {r['hc_name']}. {drivers(rows.slice(i, 1), sign)}"
                )
        for who, col in (("coordinator", "name"), ("head coach", "hc_name")):
            g = (
                s.drop_nulls(col)
                .group_by(col)
                .agg(
                    excess=c("excess").mean(),
                    amb=c("amb").mean(),
                    seasons=pl.len(),
                    teams=c("team").unique().sort().str.join("/"),
                )
                .filter(c("seasons") >= 3)
            )
            out(f"-- {who}s with 3+ seasons ({g.height}) --")
            for label, d, sign in (
                ("most blurred", g.sort("excess", col, descending=[True, False]).head(5), 1),
                ("cleanest", g.sort("excess", col).head(5), -1),
            ):
                for r in d.iter_rows(named=True):
                    rows = s.filter(c(col) == r[col])
                    out(
                        f"  {label}: {r[col]} ({r['teams']}, {r['seasons']} seasons) {100 * r['excess']:+.1f}. {drivers(rows, sign, 3)}"
                    )
        recent = s.filter(c("season") == 2024).sort("excess", "team", descending=[True, False])
        out("-- 2024, all teams, most to least --")
        out(
            "  "
            + "; ".join(
                f"{r['team']} {100 * r['excess']:+.1f} ({r['name'] or 'none named'})"
                for r in recent.iter_rows(named=True)
            )
        )


def main() -> None:
    out = N.Out("n19_read")
    p = pl.read_parquet(N.OUT / "players.parquet")
    call = N.callers()
    after_the_result(out, p, call)
    football(out, p, call)
    out.save()


if __name__ == "__main__":
    main()
