"""N19, step 2: can the design see the planted size, and does it stay quiet with nothing planted?

No real team result is read. Each player's ambiguity is redrawn: his position-season mean and
spread, a personal trait that repeats as much as real ambiguity does, and noise. Rosters, snaps and
coordinators are the real ones, so roster carry-over and turnover are in every draw."""

# ruff: noqa: E501

from __future__ import annotations

import sys

import n19_common as N
import numpy as np
import polars as pl

c = pl.col
REPS = 200
PLANTS = (0.0, 0.2, 0.3, 0.5)


def player_shape(p: pl.DataFrame) -> tuple[np.ndarray, np.ndarray, float]:
    """Position-season mean and sd per row, and how much a player's ambiguity repeats (all players,
    no team read)."""
    q = p.with_columns(
        mu=c("amb").mean().over("season", "pos"), sd=c("amb").std().over("season", "pos")
    )
    z = q.select("gsis_id", "season", z=(c("amb") - c("mu")) / c("sd"))
    pr = z.join(z.select("gsis_id", season=c("season") - 1, z_n="z"), on=["gsis_id", "season"])
    return q["mu"].to_numpy(), q["sd"].to_numpy(), N.corr(pr["z"].to_numpy(), pr["z_n"].to_numpy())


def tenures(teams: N.Teams, call: pl.DataFrame) -> np.ndarray:
    """A tenure id per cell: the same coordinator on one team and side over consecutive seasons."""
    t = teams.cells.join(
        call.select("team", "season", "side", "caller"), on=["team", "season", "side"], how="left"
    )
    ids, out, prev = 0, np.zeros(teams.n, int), None
    for r in t.sort("team", "side", "season").iter_rows(named=True):
        same = (
            prev
            and r["caller"]
            and (prev["team"], prev["side"], prev["season"] + 1, prev["caller"])
            == (r["team"], r["side"], r["season"], r["caller"])
        )
        ids += 0 if same else 1
        out[r["cell"]] = ids
        prev = r
    return out


def main() -> None:
    out = N.Out("n19_power")
    p = pl.read_parquet(N.OUT / "players.parquet")
    teams = N.Teams(p)
    p = teams.p
    call = N.callers()
    pr = N.pairs(teams, call)
    ten = tenures(teams, call)
    mu, sd, rho = player_shape(p)
    out(f"a player's ambiguity repeats season to season r {rho:+.3f} (within position and season)")
    out(
        f"team-season-sides {teams.n}; consecutive pairs with a named coordinator: {int(pr['same'].sum())} same, {int((~pr['same']).sum())} changed"
    )
    pid = p.select(c("gsis_id").rank("dense"))["gsis_id"].to_numpy().astype(int) - 1
    side = teams.cells["side"].to_numpy()
    rng = np.random.default_rng(N.SEED + 1)

    def base() -> np.ndarray:
        trait = rng.standard_normal(pid.max() + 1) * np.sqrt(rho)
        return mu + sd * (trait[pid] + rng.standard_normal(len(pid)) * np.sqrt(1 - rho))

    noise = {
        s: float(np.mean([np.mean(teams.dev(base())[side == s] ** 2) for _ in range(200)]))
        for s in ("offense", "defense")
    }
    out(
        "team-season spread with nothing planted (sd, points of probability): "
        + ", ".join(f"{s} {100 * v**0.5:.2f}" for s, v in noise.items())
    )
    for plant in PLANTS:
        tau = np.where(side == "offense", noise["offense"], noise["defense"]) * plant / (1 - plant)
        a_n = b_n = both = 0
        rs, rc = [], []
        for _ in range(REPS):
            u = (rng.standard_normal(ten.max() + 1)[ten] * np.sqrt(tau))[teams.cell]
            amb = base() + u
            var = N.variance_test(teams, amb, rng)
            rep = N.repeat(teams.dev(amb), pr, rng, draws=200)
            a, b = N.holds(var, rep)
            a_n, b_n, both = a_n + a, b_n + b, both + (a and b)
            rs.append(rep["r_same"])
            rc.append(rep["r_changed"])
        sds = ", ".join(f"{s} {100 * (noise[s] * plant / (1 - plant)) ** 0.5:.2f}" for s in noise)
        out(
            f"planted {plant:.1f} (the coordinator's own sd: {sds} points): (a) {a_n / REPS:.0%}, (b) {b_n / REPS:.0%}, both {both / REPS:.0%}; mean r same {np.mean(rs):+.3f}, changed {np.mean(rc):+.3f}"
        )
        sys.stdout.flush()

    # why (a) never passes by luck: the row's copies move a player and his snaps together, but a real
    # team's snaps at a position are fixed by the field, so copies are more lopsided and vary more
    row = values = 0
    ratio = []
    for _ in range(400):
        amb = base()
        var = N.variance_test(teams, amb, rng)
        row += var["beats"] == 19
        ratio.append(var["real"] / var["null_mean"])
        real = var["real"]
        null = []
        for _ in range(19):
            x = amb.copy()
            for g in teams.groups:
                x[g] = amb[g[rng.permutation(len(g))]]
            null.append(np.mean(teams.dev(x) ** 2))
        values += real > max(null)
    out(
        f"nothing planted, 400 draws: real variance is {np.mean(ratio):.2f} of the copies' mean; (a) as the row words it passes {row / 400:.1%}; with only the values shuffled (snaps stay in their slot) {values / 400:.1%}"
    )

    # the outcome reads: real outcomes, ambiguity redrawn, a known effect added
    tg = N.team_games()
    el = N.elo()
    e_sd = tg.group_by("team", "season").agg(e=c("eff_epa").sum() / c("eff_plays").sum())["e"]
    out(f"team EPA a play: mean {e_sd.mean():+.3f}, sd {e_sd.std():.3f}")
    for name, partial in (("epa", 0.15), ("margin", None)):
        found = quiet = 0
        for _k in range(REPS):
            amb = base()
            t = teams.cells.select("team", "season", "side").with_columns(
                dev=pl.Series(teams.dev(amb))
            )
            d = N.epa_rows(tg, t) if name == "epa" else N.margin_rows(tg, t, el)
            x = d["x"].to_numpy()
            x = x / x.std()
            beta = 0.0
            if name == "epa":
                A = np.column_stack([np.ones(d.height), d["base"].to_numpy()])
                res = d["y"].to_numpy() - A @ np.linalg.lstsq(A, d["y"].to_numpy(), rcond=None)[0]
                beta = partial / np.sqrt(1 - partial**2) * res.std()
            else:
                beta = 0.5
            block = ["team"] if name == "epa" else ["season", "week"]
            d0 = d.with_columns(x=pl.Series(x))
            quiet += N.added_gain(d0, block, rng, draws=300)["lo"] > 0
            found += (
                N.added_gain(
                    d0.with_columns(y=c("y") + pl.Series(beta * x)), block, rng, draws=300
                )["lo"]
                > 0
            )
        size = (
            f"partial r {partial} ({beta:.4f} EPA a play per sd)"
            if name == "epa"
            else "0.5 points of margin per sd of the home-minus-away gap"
        )
        out(
            f"{name} read, planted {size}: found {found / REPS:.0%}; nothing planted passes {quiet / REPS:.0%}; test rows {N.added_gain(d0, block, rng, draws=10)['n']}"
        )
    out.save()


if __name__ == "__main__":
    main()
