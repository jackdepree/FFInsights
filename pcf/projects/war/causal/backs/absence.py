"""The causal design beside the deciding number (TESTS_RULES.md): the lead back out. `python
absence.py planted` first; `python absence.py open` opens only what the planted check could see."""

from __future__ import annotations

import sys

import common as C
import numpy as np
import polars as pl

c = pl.col
K = 200


def status() -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    roster, snaps, hurt = [], [], []
    for s in C.SEASONS:
        r = C.raw("rosters", s, ["gsis_id", "pfr_id"]).drop_nulls().unique("pfr_id")
        roster.append(C.raw("weekly_rosters", s, ["season", "week", "team", "gsis_id", "status"]).drop_nulls("gsis_id"))
        sc = C.raw("snap_counts", s, ["season", "week", "team", "pfr_player_id", "offense_snaps"])
        snaps.append(sc.join(r, left_on="pfr_player_id", right_on="pfr_id").select("season", "week", "team", pid="gsis_id", snaps="offense_snaps"))
        inj = C.raw("injuries", s, ["season", "week", "gsis_id", "report_primary_injury", "practice_primary_injury"]).drop_nulls("gsis_id")
        why = pl.concat_str([c("report_primary_injury").fill_null(""), c("practice_primary_injury").fill_null("")], separator=" ").str.to_lowercase()
        hurt.append(inj.filter(~why.str.contains("not injury|rest|personal|coach")).select("season", "week", pid="gsis_id"))
    cast = [c("season").cast(pl.Int32), c("week").cast(pl.Int32)]
    return tuple(pl.concat([d.with_columns(cast) for d in z], how="vertical_relaxed") for z in (roster, snaps, hurt))


def games(x: pl.DataFrame) -> pl.DataFrame:
    """Every lead back's game, played (fake absences) or not (real ones), with the fall."""
    x = x.with_columns(c("week").cast(pl.Int32))
    allowed = x.group_by("season", "defteam").agg(R=c("res").sum(), N=pl.len())
    tg = x.group_by("season", "team", "week", "defteam").agg(r=c("res").sum(), n=pl.len()).join(allowed, on=["season", "defteam"])
    tg = tg.with_columns(adj=c("r") / c("n") - (c("R") - c("r")) / (c("N") - c("n"))).sort("season", "team", "week")
    carries = {}
    for s, t, w, p, n in x.group_by("season", "team", "week", "pid").len().iter_rows():
        carries.setdefault((s, t, w), {})[p] = n
    roster, snaps, hurt = status()
    on_field = {(s, w, t, p) for s, w, t, p, n in snaps.iter_rows() if n and n > 0}
    listed = {(s, w, t, p): st for s, w, t, p, st in roster.iter_rows()}
    injured = set(hurt.iter_rows())
    out = []
    for (season, team), g in tg.group_by(["season", "team"], maintain_order=True):
        rows = g.select("week", "adj", "n").rows()
        stretch = 0
        for i in range(4, len(rows)):
            week, adj, n = rows[i]
            last = [carries[(season, team, w)] for w, _, _ in rows[i - 4 : i]]
            tot = {}
            for d in last:
                for p, k in d.items():
                    tot[p] = tot.get(p, 0) + k
            lead = max(sorted(tot), key=tot.get)
            if tot[lead] / sum(tot.values()) < 0.4:
                stretch = 0
                continue
            played = (season, week, team, lead) in on_field or lead in carries[(season, team, week)]
            st = listed.get((season, week, team, lead))
            if not played and st not in ("ACT", "INA", "RES", "SUS", "EXE"):
                continue
            stretch = 0 if played else stretch + 1
            if stretch > 4:
                continue
            base = [r for r in rows[:i] if (season, r[0], team, lead) in on_field or lead in carries[(season, team, r[0])]][-4:]
            if len(base) < 3:
                continue
            bn = sum(r[2] for r in base)
            mine = sum(carries[(season, team, r[0])].get(lead, 0) for r in base)
            out.append({
                "season": season, "team": team, "week": week, "pid": lead, "out": not played,
                "hurt": not played and (st == "RES" or (season, week, lead) in injured),
                "fall": sum(r[1] * r[2] for r in base) / bn - adj, "n": n, "share": mine / bn,
            })  # fmt: skip
    return pl.DataFrame(out)


def other_games(g: pl.DataFrame, x: pl.DataFrame) -> pl.DataFrame:
    """His gap and whole in the two seasons before, pulled, times his share."""
    sv = C.seasons_of(C.stints(x))
    past = pl.concat([sv.with_columns(season=c("season") + lag) for lag in (1, 2)])
    past = past.group_by("pid", "season").agg(
        gap=(c("gap") * c("runs")).sum() / c("runs").sum(),
        whole=(c("whole") * c("runs")).sum() / c("runs").sum(),
        neff=c("neff").sum(), runs=c("runs").sum(),
    )  # fmt: skip
    return g.join(past, on=["pid", "season"], how="left").with_columns(
        x_gap=c("share") * c("gap") * c("neff") / (c("neff") + K),
        x_whole=c("share") * c("whole") * c("runs") / (c("runs") + K),
    )


class Boot:
    """Resampled whole teams: the same draws for every statistic."""

    def __init__(self, teams, draws=2000, seed=0):
        self.ids = sorted(set(teams))
        rng = np.random.default_rng(seed)
        self.counts = np.stack([np.bincount(r, minlength=len(self.ids)) for r in rng.integers(0, len(self.ids), (draws, len(self.ids)))])

    def sums(self, df_team, values):
        inv = np.array([self.ids.index(t) for t in df_team])
        return np.stack([np.bincount(inv, weights=v, minlength=len(self.ids)) for v in values])

    def mean(self, team, y, w):
        S = self.sums(team, [w * y, w])
        a, b = self.counts @ S[0], self.counts @ S[1]
        return S[0].sum() / S[1].sum(), a / b

    def slope(self, team, x, y, w):
        S = self.sums(team, [w, w * x, w * y, w * x * x, w * x * y])
        def f(t):
            return (t[0] * t[4] - t[1] * t[2]) / (t[0] * t[3] - t[1] ** 2)
        return f(S.sum(1)), f((self.counts @ S.T).T)


def ci(point, boot, q=0.05):
    return f"{point:+.4f} ({np.quantile(boot, q):+.4f} to {np.quantile(boot, 1 - q):+.4f})"


def arr(d, *cols):
    return [d["team"].to_list()] + [d[k].to_numpy().astype(float) for k in cols]


def planted(real, fake):
    """Real counts and x, made falls: fake games with the effect added."""
    boot = Boot(fake["team"].to_list(), draws=1000)
    for label, rows in (("all absences", real), ("hurt", real.filter(c("hurt"))), ("not hurt", real.filter(~c("hurt")))):
        withx = rows.drop_nulls("x_gap")
        fx = fake.drop_nulls("x_gap")
        print(f"{label}: {rows.height} games ({withx.height} with a gap from earlier seasons)")
        if rows.height < 10:
            print("  too few to test")
            continue
        _, fake_boot = boot.mean(*arr(fake, "fall", "n"))
        hit = {k: 0 for k in ("mean 0", "mean 0.02", "slope 0", "slope 0.5", "slope 1")}
        for i in range(400):
            rng = np.random.default_rng(i)
            a = fake[rng.choice(fake.height, rows.height, replace=False)]
            base = boot.mean(*arr(a, "fall", "n"))
            for k, add in (("mean 0", 0.0), ("mean 0.02", 0.02)):
                hit[k] += np.quantile(base[1] + add - fake_boot, 0.05) > 0
            b = fx[rng.choice(fx.height, withx.height, replace=False)]
            xs = withx["x_gap"].to_numpy()[rng.permutation(withx.height)]
            team, fall, n = arr(b, "fall", "n")
            for k, beta in (("slope 0", 0.0), ("slope 0.5", 0.5), ("slope 1", 1.0)):
                hit[k] += np.quantile(boot.slope(team, xs, fall + beta * xs, n)[1], 0.05) > 0
        print(f"  sd of share x gap {withx['x_gap'].std():.4f}; found: " + ", ".join(f"{k}: {v / 400:.0%}" for k, v in hit.items()))


def opened(real, fake, see_mean, see_slope):
    boot = Boot(fake["team"].to_list(), draws=4000)
    for label, rows in (("all absences", real), ("hurt", real.filter(c("hurt"))), ("not hurt", real.filter(~c("hurt")))):
        print(f"\n## {label}: {rows.height} games")
        if label in see_mean:
            r, f = boot.mean(*arr(rows, "fall", "n")), boot.mean(*arr(fake, "fall", "n"))
            print(f"  mean fall, EPA a run: real {ci(*r)}; fake {ci(*f)}; real less fake {ci(r[0] - f[0], r[1] - f[1])}")
        else:
            print("  mean fall: can't see it, closed")
        if label in see_slope:
            for name in ("x_gap", "x_whole"):
                for tag, d in (("real", rows), ("fake", fake)):
                    team, xx, y, n = arr(d.drop_nulls(name), name, "fall", "n")
                    print(f"  slope on share x {name[2:]}, {tag}: {ci(*boot.slope(team, xx, y, n))}")
        else:
            print("  slope on share x gap: can't see it, closed")


def main() -> None:
    x = C.runs()
    g = other_games(games(x), x)
    real, fake = g.filter(c("out")), g.filter(~c("out"))
    print(f"lead-back games: played {fake.height}, out {real.height} (hurt {real['hurt'].sum()}, not hurt {real.height - real['hurt'].sum()})")
    if sys.argv[1] == "planted":
        planted(real, fake)
    else:
        opened(real, fake, set(filter(None, sys.argv[2].split(","))), set(filter(None, sys.argv[3].split(","))))


if __name__ == "__main__":
    main()
