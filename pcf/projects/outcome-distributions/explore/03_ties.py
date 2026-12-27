"""Step 3, ties: H278 (roles that move opposite ways), I1014 (teammates drawn jointly), I1015
(opponents), and the most that tying could win."""

from __future__ import annotations

import numpy as np
import od
import polars as pl
import ties

c = pl.col
KEYS = od.KEYS
TEAMMATES = {
    "QB+WR1": [("QB1", 0), ("WR1", 0)],
    "QB+WR1+WR2": [("QB1", 0), ("WR1", 0), ("WR2", 0)],
    "QB+TE1": [("QB1", 0), ("TE1", 0)],
    "QB+WR1+TE1": [("QB1", 0), ("WR1", 0), ("TE1", 0)],
}
HEADLINE = ["QB+WR1", "QB+WR1+WR2"]  # I1014 as written: the QB plus his top one or two receivers
OTHER = {"RB1+RB2": [("RB1", 0), ("RB2", 0)], "WR1+WR2": [("WR1", 0), ("WR2", 0)],
         "QB+RB1": [("QB1", 0), ("RB1", 0)]}
OPPONENTS = {"QB+oppQB": [("QB1", 0), ("QB1", 1)], "QB+oppWR1": [("QB1", 0), ("WR1", 1)]}


# ------------------------------------------------------------------ H278
def volume_and_points(f: pl.DataFrame) -> pl.DataFrame:
    """Per played row, 2016-2024: volume and points misses from his own last four games (usable
    back to 2016), and from the projections (2019 on)."""
    st = od.table("player_game/stats").with_columns(
        vol=pl.when(c("attempts") > 4)
        .then(c("attempts").fill_null(0) + c("carries").fill_null(0))
        .otherwise(c("targets").fill_null(0) + c("carries").fill_null(0)),
        pts=(c("fantasy_points") + c("fantasy_points_ppr")) / 2)
    ro = od.table("player_game/roster").select(*KEYS, "position", "team")
    sched = od.table("team_game/schedule").select("game_id", "team", "kickoff", "season")
    d = st.select(*KEYS, "vol", "pts").join(ro, on=KEYS).join(sched, on=["game_id", "team"])
    d = d.filter(c("position").is_in(od.POSITIONS)).sort("gsis_id", "kickoff")
    past = lambda n: c(n).shift(1).rolling_mean(4, min_samples=1).over("gsis_id")  # noqa: E731
    d = d.with_columns(evol=past("vol"), epts=past("pts")).filter(c("evol").is_not_null())
    d = d.with_columns(vmiss=c("vol") - c("evol"), pmiss=c("pts") - c("epts"))
    # depth role by expected volume within the team's position
    d = d.with_columns(k=c("evol").rank("ordinal", descending=True).over("game_id", "team", "position"))
    d = d.with_columns(depth=c("position") + c("k").cast(pl.String))
    teams = d.group_by("game_id", "team").agg(team_pts=c("pts").sum())
    plays = od.table("play/pbp").filter(c("play_type").is_in(["pass", "run"])).group_by(
        "game_id", team="posteam").agg(plays=pl.len())
    pf = od.table("team_game/result").select("game_id", "team", "points_for")
    d = d.join(plays, on=["game_id", "team"]).join(pf, on=["game_id", "team"]).join(
        teams, on=["game_id", "team"])
    # projections' misses where they exist
    exp = f.select(*KEYS, ev=pl.when(c("position") == "QB").then(c("att") + c("qcar")).otherwise(
        c("po_targets_if_plays").fill_null(0) + c("po_carries_if_plays").fill_null(0)),
        av=c("a_vol").cast(pl.Float64), mean="mean", y="y")
    d = d.join(exp, on=KEYS, how="left")
    return d.with_columns(vmiss_m=c("av") - c("ev"), pmiss_m=c("y") - c("mean"))


def table_roles(d: pl.DataFrame) -> pl.DataFrame:
    """Last season's role label (roles-archetypes; a rookie has none)."""
    import glob

    (path,) = glob.glob(f"{od.os.environ['PCF_DATA_DIR']}/outputs/roles-archetypes/*/history.parquet")
    r = pl.read_parquet(path).filter(c("side") == "offense").select(
        "gsis_id", (c("season") + 1).cast(d["season"].dtype).alias("season"), "role")
    d = d.join(r.unique(["gsis_id", "season"]), on=["gsis_id", "season"], how="left")
    d = d.with_columns(label=pl.when(c("position") == "QB").then(pl.lit("QB")).otherwise(c("role")))
    d = d.filter(c("label").is_not_null())
    # one player per team-game per label: the one with the most expected volume
    d = d.sort("evol", descending=True).unique(["game_id", "team", "label"], keep="first",
                                               maintain_order=True)
    return d


def residualize(d: pl.DataFrame, col: str, role: str) -> pl.DataFrame:
    """The miss with the team's plays and points in this game held fixed, role by role."""
    out = []
    for g in d.partition_by(role):
        x = np.column_stack([np.ones(g.height), g["plays"].to_numpy(), g["points_for"].to_numpy()])
        y = g[col].to_numpy().astype(float)
        beta = np.linalg.lstsq(x, y, rcond=None)[0]
        out.append(g.with_columns(pl.Series(col, y - x @ beta)))
    return pl.concat(out)


def role_corrs(d: pl.DataFrame, col: str, role: str, keep: list[str] | None, min_n: int = 200
               ) -> tuple[list, np.ndarray, list]:
    """Correlation of teammates' misses for every role pair (ordered pairs once)."""
    d = d.filter(c(col).is_not_null() & c(col).is_not_nan())
    if keep:
        d = d.filter(c(role).is_in(keep))
    w = d.select("game_id", "team", role, col).pivot(role, index=["game_id", "team"], values=col,
                                                     aggregate_function="first")
    names = sorted(n for n in w.columns if n not in ("game_id", "team"))
    m = w.select(names).to_numpy().astype(float)
    pairs, r, ns = [], [], []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            ok = ~np.isnan(m[:, i]) & ~np.isnan(m[:, j])
            if ok.sum() >= min_n:
                pairs.append((names[i], names[j]))
                r.append(np.corrcoef(m[ok, i], m[ok, j])[0, 1])
                ns.append(int(ok.sum()))
    return pairs, np.array(r), ns


def swapped(d: pl.DataFrame, role: str, col: str, seed: int) -> pl.DataFrame:
    """The same role from another team in the same week."""
    rng = np.random.default_rng(seed)
    g = d.with_columns(_r=pl.Series(rng.random(d.height))).with_row_index("_i")
    slots = g.sort("week_id", role, "_i")
    order = g.sort("week_id", role, "_r")
    moved = order.select(col).with_columns(slots["_i"]).sort("_i")
    return d.with_columns(moved[col])


def h278(f: pl.DataFrame) -> None:
    d = volume_and_points(f)
    d = d.with_columns(week_id=c("game_id").str.slice(0, 4).cast(pl.Int32) * 100
                       + c("game_id").str.slice(5, 2).cast(pl.Int32))
    looks = [("depth", d.filter(c("depth").is_in(ties.ROLES)), "depth", ties.ROLES),
             ("table", table_roles(d), "label", None)]
    print("== H278: teammates' misses by role pair (volume first, then points)")
    for source, cols in (("last-4 average, 2016-2024", ("vmiss", "pmiss")),
                         ("projections, 2019-2024", ("vmiss_m", "pmiss_m"))):
        for col in cols:
            for hold in (False, True):
                got, nulls, total = [], [], 0
                for kind, frame_, role, keep in looks:
                    g = frame_.filter(c(col).is_not_null() & c(col).is_not_nan())
                    if hold:
                        g = residualize(g, col, role)
                    pairs, r, ns = role_corrs(g, col, role, keep)
                    total += len(pairs)
                    got += [(kind, p, v, n) for p, v, n in zip(pairs, r, ns, strict=True)]
                    nulls.append([role_corrs(swapped(g, role, col, s), col, role, keep)[1]
                                  for s in range(1, 200)])
                # the most negative correlation across every pair looked at, under no tie
                floor = np.array([min(np.min(n[s]) for n in nulls if len(n[s])) for s in range(199)])
                first19 = floor[:19].min()
                cut = np.quantile(floor, 0.05)
                got.sort(key=lambda x: x[2])
                below = [x for x in got if x[2] < cut]
                label = f"{col} ({source}){', team plays and points held' if hold else ''}"
                print(f"\n{label}: {total} pairs looked at; 5% cut for the most negative "
                      f"{cut:+.3f}, 19-copy floor {first19:+.3f}; {len(below)} pairs below the cut")
                for kind, p, v, n in got[:5]:
                    print(f"   {kind:5s} {p[0]} / {p[1]}: {v:+.3f} (n {n}) "
                          f"{'below cut' if v < cut else ''}")
                if below:
                    kind, p, v, _ = below[0]
                    frame_, role = next((x[1], x[2]) for x in looks if x[0] == kind)
                    g = frame_.filter(c(col).is_not_null() & c(col).is_not_nan())
                    if hold:
                        g = residualize(g, col, role)
                    halves = {}
                    for h, s in (("2016-2019", c("season") <= 2019), ("2020-2024", c("season") >= 2020),
                                 ("2024", c("season") == 2024)):
                        pp, rr, nn = role_corrs(g.filter(s), col, role, list(p), min_n=30)
                        halves[h] = (round(float(rr[0]), 3), nn[0]) if len(rr) else None
                    per = {}
                    for s in range(2016, 2025):
                        pp, rr, nn = role_corrs(g.filter(c("season") == s), col, role, list(p), min_n=30)
                        per[s] = round(float(rr[0]), 2) if len(rr) else None
                    print(f"   clearest pair {p}: halves {halves}; by season {per}")
    # planted: a shared pool of work moved between RB1 and RB2
    g = d.filter(c("depth").is_in(ties.ROLES) & c("vmiss").is_not_null())
    rng = np.random.default_rng(1)
    shock = g.select("game_id", "team").unique(maintain_order=True)
    shock = shock.with_columns(e=pl.Series(rng.normal(0, 2.0, shock.height)))
    planted = g.join(shock, on=["game_id", "team"]).with_columns(vmiss=pl.when(c("depth") == "WR1")
        .then(c("vmiss") + c("e")).when(c("depth") == "WR2").then(c("vmiss") - c("e"))
        .otherwise(c("vmiss")))
    a = role_corrs(g, "vmiss", "depth", ["WR1", "WR2"])[1][0]
    b = role_corrs(planted, "vmiss", "depth", ["WR1", "WR2"])[1][0]
    v1 = g.filter(c("depth") == "WR1")["vmiss"].var()
    v2 = g.filter(c("depth") == "WR2")["vmiss"].var()
    want = (a * np.sqrt(v1 * v2) - 4.0) / np.sqrt((v1 + 4) * (v2 + 4))
    print(f"\nplanted: 2 touches sd moved between WR1 and WR2: correlation {a:+.3f} -> {b:+.3f} "
          f"(expected {want:+.3f})")


# ------------------------------------------------------------------ I1014, I1015
def tie_test(name: str, z, grids, roles, pairs, combos, rows, weeks, oracle: bool = True) -> dict:
    us = ties.units(z, roles, combos, rows)
    rho = ties.rho_by_week(pairs, weeks)
    indep = ties.as_scored(ties.draw_sums(us, grids, None))
    tied = ties.as_scored(ties.draw_sums(us, grids, rho))
    nulls = [od.compare(ties.as_scored(ties.draw_sums(
        us, grids, ties.rho_by_week(ties.shuffle_partner(pairs, s), weeks))), indep)["gain"]
        for s in range(1, od.COPIES + 1)]
    out = od.record(name, tied, indep, nulls)
    print("   " + od.by_level(tied, indep))
    print("   by combo:", {k: (g.height, round(od.compare(g, indep)["gain"], 2),
                               round(od.cover_of(g), 3), round(od.cover_of(
                                   indep.filter(c("combo") == k)), 3))
                           for (k,), g in tied.partition_by("combo", as_dict=True,
                                                            maintain_order=True).items()},
          "(n, gain %, cover tied, cover independent)")
    if oracle:
        # the ceiling: correlations taken from the scored seasons themselves, unshrunk
        now = pairs.filter(c("season").is_in(od.TEST)).with_columns(week_id=pl.lit(0), season=pl.lit(2024))
        fixed = ties.rho_by_week(now, [202401], shrink=0.0)
        hind = {(w, k, a, b): v for (_, k, a, b), v in fixed.items() for w in weeks}
        best = ties.as_scored(ties.draw_sums(us, grids, hind))
        print(f"   ceiling (hindsight correlations): {od.fmt(od.compare(best, indep))}")
    od.RESULTS[-1]["name"] = name
    return out


def main() -> None:
    f = od.frame()
    h278(f)

    rows = od.on_rows_keys()
    z, grids = ties.marginals(f, mean="mean_open")
    roles = ties.depth_roles(f)
    pairs = ties.pair_table(z, roles)
    weeks = sorted(z.filter(c("season").is_in(od.TEST))["week_id"].unique().to_list())
    late = pairs.filter(c("season").is_in(od.TEST))
    print("\n== correlations of the normal-score misses, 2022-2024 (n, r)")
    for kind, a, b in (("same", "QB1", "WR1"), ("same", "QB1", "WR2"), ("same", "QB1", "TE1"),
                       ("same", "RB1", "RB2"), ("same", "WR1", "WR2"), ("same", "QB1", "RB1"),
                       ("opp", "QB1", "QB1"), ("opp", "QB1", "WR1")):
        g = late.filter((c("kind") == kind) & (c("role") == a) & (c("role_b") == b))
        print(f"  {kind} {a}-{b}: {g.height}, {np.corrcoef(g['z'], g['z_b'])[0, 1]:+.3f}; by season "
              f"{ {s: round(float(np.corrcoef(x['z'], x['z_b'])[0, 1]), 2) for (s,), x in g.partition_by('season', as_dict=True).items()} }")

    print("\n== I1014: teammates tied (QB plus one or two receivers)")
    tie_test("I1014 QB+WR1, QB+WR1+WR2", z, grids, roles, pairs,
             {k: TEAMMATES[k] for k in HEADLINE}, rows, weeks)
    tie_test("I1014 wider: with TE1", z, grids, roles, pairs,
             {k: TEAMMATES[k] for k in ("QB+TE1", "QB+WR1+TE1")}, rows, weeks, oracle=False)
    print("\n== H278's pays side: other teammate sums")
    tie_test("H278 pays: RB1+RB2, WR1+WR2, QB+RB1", z, grids, roles, pairs, OTHER, rows, weeks)

    print("\n== I1015: opponents tied")
    tie_test("I1015 QB+oppQB, QB+oppWR1", z, grids, roles, pairs, OPPONENTS, rows, weeks)
    # beyond the game total: the opener total already sits in mean_open (2023 on); here the closing
    # total is also removed from each miss before correlating (explains, never forecasts)
    total = od.table("team_game/pregame").select("game_id", "team", "total_line")
    y = od.table("team_game/result").select("game_id", "team", "points_for")
    g = y.group_by("game_id").agg(c("points_for").sum()).join(total.unique("game_id"), on="game_id")
    j = z.join(roles, on=KEYS).join(g, on="game_id").filter(c("season").is_in(od.TEST))
    for label, cols in (("closing total", ["total_line"]), ("actual total points", ["points_for"])):
        adj = []
        for part in j.partition_by("role"):
            x = np.column_stack([np.ones(part.height), part[cols].to_numpy()])
            beta = np.linalg.lstsq(x, part["z"].to_numpy(), rcond=None)[0]
            adj.append(part.with_columns(z=pl.Series(part["z"].to_numpy() - x @ beta)))
        p = ties.pair_table(pl.concat(adj).drop("role", "total_line", "points_for"), roles)
        for a, b in (("QB1", "QB1"), ("QB1", "WR1")):
            q = p.filter((c("kind") == "opp") & (c("role") == a) & (c("role_b") == b))
            print(f"  opp {a}-{b} with the {label} removed: {np.corrcoef(q['z'], q['z_b'])[0, 1]:+.3f}")

    print("\n== planted: a shared shock per team-game, sd 0.5 of the player's miss size")
    rng = np.random.default_rng(2)
    shock = f.select("game_id", "team").unique(maintain_order=True)
    shock = shock.with_columns(e=pl.Series(rng.standard_normal(shock.height)))
    g = f.join(shock, on=["game_id", "team"], maintain_order="left").with_columns(
        y=c("mean_open") + (c("y") - c("mean_open")) * 0.866
        + c("e") * 0.5 * (c("y") - c("mean_open")).std().over("position"))
    zp, gp = ties.marginals(g, mean="mean_open")
    pp = ties.pair_table(zp, roles)
    for a, b in (("QB1", "WR1"), ("RB1", "RB2")):
        for label, t in (("real", pairs), ("planted", pp)):
            q = t.filter((c("kind") == "same") & (c("role") == a) & (c("role_b") == b)
                         & c("season").is_in(od.TEST))
            print(f"  {label} {a}-{b}: {np.corrcoef(q['z'], q['z_b'])[0, 1]:+.3f}")
    n = len(od.RESULTS)
    tie_test("planted, QB+WR1 sums", zp, gp, roles, pp, {k: TEAMMATES[k] for k in HEADLINE}, rows,
             weeks, oracle=False)
    del od.RESULTS[n:]
    od.save_results("ties")


if __name__ == "__main__":
    main()
