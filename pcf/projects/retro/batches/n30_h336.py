# ruff: noqa: E501
"""N30, H336: with a good lineman out, more play action and screens, fewer runs and deep throws? (N30_METHOD.md)

    python projects/retro/batches/n30_h336.py visible   # smallest visible shift, shifted labels only
    python projects/retro/batches/n30_h336.py run       # only if all four smallest visible shifts are 3 points or less
"""

from __future__ import annotations

import sys
from collections import defaultdict

import numpy as np
import polars as pl

from n30_common import FIRST, HERE, LAST, SEED, World, c, part, pct_rank, saved_values, team, zone

CAP = 3.0
SHARES = ["play_action", "screens", "runs", "deep"]
SIGN = {"play_action": 1, "screens": 1, "screen_stand_in": 1, "runs": -1, "deep": -1}
PRIMARY = range(2022, LAST + 1)
OLD = range(FIRST, 2022)
OLD_SHARES = ["screen_stand_in", "runs", "deep"]

W = World()
VALUE = saved_values()

# ---------------------------------------------------------------- plays and what the situation expects
pbp = part("play", "pbp", ["game_id", "play_id", "season", "season_type", "posteam", "down", "ydstogo", "yardline_100", "score_differential", "qtr", "half_seconds_remaining", "game_seconds_remaining",
                           "qb_dropback", "rush_attempt", "pass_attempt", "sack", "qb_scramble", "qb_kneel", "qb_spike", "two_point_attempt", "air_yards"])
pbp = pbp.filter((c("season_type") == "REG") & c("posteam").is_not_null() & c("down").is_not_null() & ((c("qb_dropback") == 1) | (c("rush_attempt") == 1))
                 & (c("qb_kneel").fill_null(0) == 0) & (c("qb_spike").fill_null(0) == 0) & (c("two_point_attempt").fill_null(0) == 0))
ftn = part("play", "ftn", ["game_id", "play_id", "is_play_action", "is_screen_pass"], first=2022).with_columns(play_id=c("play_id").cast(pl.Int64))
drop = c("qb_dropback") == 1
throw = (c("pass_attempt") == 1) & (c("sack").fill_null(0) == 0) & c("air_yards").is_not_null()
plays = pbp.with_columns(team=team(c("posteam")), play_id=c("play_id").cast(pl.Int64)).join(ftn, on=["game_id", "play_id"], how="left").with_columns(
    play_action=pl.when(drop).then(c("is_play_action").cast(pl.Float64)),
    screens=pl.when(drop).then(c("is_screen_pass").cast(pl.Float64)),
    runs=(~drop).cast(pl.Float64),
    deep=pl.when(throw).then((c("air_yards") >= 20).cast(pl.Float64)),
    screen_stand_in=pl.when(throw).then((c("air_yards") < 0).cast(pl.Float64)),
    d_down=c("down").cast(pl.Int32),
    d_dist=c("ydstogo").cut([2, 6, 10], labels=["a", "b", "c", "d"]).cast(pl.String),
    d_zone=c("yardline_100").cut([10, 20, 50], labels=["a", "b", "c", "d"]).cast(pl.String),
    d_score=c("score_differential").cut([-9, -1, 0, 8], labels=["a", "b", "c", "d", "e"]).cast(pl.String),
    d_time=pl.when(c("half_seconds_remaining") <= 120).then(pl.lit("two")).when((c("qtr") >= 4) & (c("game_seconds_remaining") <= 300)).then(pl.lit("end")).when(c("qtr") >= 4).then(pl.lit("q4")).otherwise(pl.lit("early")),
)
CELL, COARSE = ["season", "d_down", "d_dist", "d_zone", "d_score", "d_time"], ["season", "d_down", "d_dist"]
PRIOR = 50.0
for m in [*SHARES, "screen_stand_in"]:
    for keys, name in ((COARSE, "co"), (CELL, "ce")):
        all_ = plays.group_by(keys).agg(a=c(m).sum(), n=c(m).count())
        own = plays.group_by([*keys, "team"]).agg(oa=c(m).sum(), on=c(m).count())
        plays = plays.join(all_, on=keys, how="left", maintain_order="left").join(own, on=[*keys, "team"], how="left", maintain_order="left")
        plays = plays.with_columns((c("a") - c("oa")).alias(f"{name}_a"), (c("n") - c("on")).alias(f"{name}_n")).drop("a", "n", "oa", "on")
    expected = (c("ce_a") + PRIOR * c("co_a") / c("co_n")) / (c("ce_n") + PRIOR)
    plays = plays.with_columns((c(m) - expected).alias(f"{m}_oe")).drop("co_a", "co_n", "ce_a", "ce_n")
games = plays.group_by("game_id", "team").agg(*[c(f"{m}_oe").sum().alias(f"{m}_sum") for m in [*SHARES, "screen_stand_in"]], *[c(f"{m}_oe").count().alias(f"{m}_n") for m in [*SHARES, "screen_stand_in"]])
GAME = {(r["game_id"], r["team"]): r for r in games.sort("game_id", "team").iter_rows(named=True)}

# ---------------------------------------------------------------- good linemen
ct = pl.scan_parquet(zone("raw") / "nflverse" / "contracts" / "historical_contracts.parquet").select("gsis_id", "year_signed", "apy_cap_pct").filter((c("year_signed") > 0) & (c("year_signed") <= LAST)).collect()
ct = ct.drop_nulls().sort("gsis_id", "year_signed", "apy_cap_pct")
contracts: dict[str, list] = defaultdict(list)
for g, y, p in ct.iter_rows():
    contracts[g].append((y, p))


def pay(g: str, season: int) -> float | None:
    signed = [(y, p) for y, p in contracts.get(g, []) if y <= season]
    return signed[-1][1] if signed else None


def position(g: str, season: int) -> str | None:
    p = W.pos.get((g, season)) or W.pos.get((g, season - 1))
    return p[0] if p else None


def linemen(season: int) -> dict[str, set]:
    """team -> this team-season's starting linemen (METHOD, H336)."""
    on_team: dict[str, set] = defaultdict(set)
    for g, game, t in STATUS:
        if int(game[:4]) == season:
            on_team[t].add(g)
    out = {}
    for t in sorted({t for t, s in W.games if s == season}):
        acc = {}
        for s in (season - 1, season):
            a: dict[str, list] = defaultdict(lambda: [0, 0.0])
            for gm in W.games.get((t, s), []):
                if gm["game_type"] != "REG":
                    continue
                for g, r in W.box[(gm["game_id"], t)].items():
                    if (r["offense_snaps"] or 0) > 0 and position(g, s) == "OL":
                        a[g][0] += 1
                        a[g][1] += r["offense_pct"] or 0.0
            acc[s] = a
        now, last = acc[season], acc[season - 1]
        starters = {g for g, (n, p) in now.items() if n >= 2 and p / n >= 0.5}
        starters |= {g for g, (n, p) in last.items() if n >= 4 and p / n >= 0.5 and g in on_team[t] and now.get(g, [0])[0] < 2}
        out[t] = starters
    return out


status_ = part("roster_week", "status", ["gsis_id", "game_id", "team"]).with_columns(team=team(c("team")))
STATUS = sorted(set(W.roster.select("gsis_id", "game_id", "team").iter_rows()) | set(status_.select("gsis_id", "game_id", "team").iter_rows()))


def good_linemen(season: int, starters: dict[str, set]) -> set:
    """Top third of the season's starting linemen by pay or by our value for the season before."""
    everyone = sorted(set().union(*starters.values()))
    paid = {g: p for g in everyone if (p := pay(g, season)) is not None}
    good = {g for g, r in pct_rank(paid).items() if r > 2 / 3}
    for source in ("war", "voe"):
        have = {g: VALUE[(g, season - 1)][1] for g in everyone if (g, season - 1) in VALUE and VALUE[(g, season - 1)][0] == source}
        if have:
            good |= {g for g, r in pct_rank(have).items() if r > 2 / 3}
    return good


# ---------------------------------------------------------------- segments: one QB, one caller
oc = pl.read_csv(HERE / "n30_oc_changes.csv").filter(c("season") <= LAST)
OC: dict[tuple[str, int], list[int]] = defaultdict(list)
for r in oc.iter_rows(named=True):
    OC[(r["team"], r["season"])].append(r["week"])


def game_table() -> pl.DataFrame:
    rows = []
    for season in range(FIRST, LAST + 1):
        starters = linemen(season)
        good = good_linemen(season, starters)
        for t, keys in starters.items():
            gs = W.games[(t, season)]
            for i, gm in enumerate(gs):
                if gm["game_type"] != "REG" or (gm["game_id"], t) not in GAME or gm["qb_id"] is None:
                    continue
                flags = {}
                for name, kset in (("good", keys & good), ("any", keys)):
                    absent = [g for g in sorted(kset) if not W.played(t, gm, g, "offense")]
                    why = [W.out_why(g, t, season, i) for g in absent]
                    flags[name] = True if any(why) else (None if absent else False)
                # "good": out, or other (no good lineman out for health); absent for another reason drops the game
                after = sum(1 for w in OC.get((t, season), []) if gm["week"] >= w)
                rows.append({"team": t, "season": season, "week": gm["week"], "game": gm["game_id"], "segment": f"{t}|{season}|{gm['qb_id']}|{gm['coach']}|{after}",
                             "good_out": flags["good"], "any_out": flags["any"], **{k: v for k, v in GAME[(gm["game_id"], t)].items() if k not in ("game_id", "team")}})
    return pl.DataFrame(rows, infer_schema_length=None).sort("team", "season", "week")


# ---------------------------------------------------------------- the estimator
class Segments:
    def __init__(self, table: pl.DataFrame, flag: str, seasons, shares: list[str]):
        d = table.filter(c("season").is_in(list(seasons)) & c(flag).is_not_null())
        self.shares, self.items = shares, []
        for part_ in d.partition_by("segment", maintain_order=True):
            out = part_[flag].to_numpy().astype(bool)
            if out.all() or not out.any():
                continue
            self.items.append({"cluster": f"{part_['team'][0]}|{part_['season'][0]}", "out": out,
                               "sum": np.column_stack([part_[f"{m}_sum"].to_numpy() for m in shares]), "n": np.column_stack([part_[f"{m}_n"].to_numpy() for m in shares]).astype(float)})
        names = sorted({x["cluster"] for x in self.items})
        self.cluster = np.array([names.index(x["cluster"]) for x in self.items])
        self.n_clusters = len(names)

    def per_cluster(self, labels=None, sums=None) -> np.ndarray:
        """clusters x (shares + weight): weighted differences and weights, in points."""
        m = np.zeros((self.n_clusters, len(self.shares), 2))
        for i, x in enumerate(self.items):
            out = x["out"] if labels is None else labels[i]
            s = x["sum"] if sums is None else sums[i]
            a, b = x["n"][out].sum(0), x["n"][~out].sum(0)
            if out.all() or not out.any():
                continue
            w = out.sum() * (~out).sum() / len(out)
            ok = (a > 0) & (b > 0)
            with np.errstate(invalid="ignore", divide="ignore"):
                diff = 100 * (s[out].sum(0) / a - s[~out].sum(0) / b)
            m[self.cluster[i], :, 0] += np.where(ok, w * diff, 0.0)
            m[self.cluster[i], :, 1] += np.where(ok, w, 0.0)
        return m

    def estimate(self, m: np.ndarray, reps: int = 2000, seed: int = SEED) -> dict:
        n = self.n_clusters
        sign = np.array([SIGN[s] for s in self.shares])
        counts = np.random.default_rng(seed).multinomial(n, np.full(n, 1 / n), size=reps)
        boot = np.tensordot(counts, m, axes=1)
        boot = boot[..., 0] / boot[..., 1]
        total = m.sum(0)
        point = total[:, 0] / total[:, 1]
        out = {}
        for j, s in enumerate(self.shares):
            out[s] = (float(point[j]), float(np.quantile(boot[:, j], 0.05)), float(np.quantile(boot[:, j], 0.95)), float(boot[:, j].std()))
        total_b = boot @ sign
        out["sum"] = (float(point @ sign), float(np.quantile(total_b, 0.05)), float(np.quantile(total_b, 0.95)), float(total_b.std()))
        return out

    def counts(self) -> dict:
        return {"segments": len(self.items), "team_seasons": self.n_clusters, "out_games": int(sum(x["out"].sum() for x in self.items)), "other_games": int(sum((~x["out"]).sum() for x in self.items))}


SPECS = [("primary: good lineman, 2022-2024", "good_out", PRIMARY, SHARES, True), ("beside: good lineman, 2016-2021", "good_out", OLD, OLD_SHARES, False),
         ("beside: any starting lineman, 2022-2024", "any_out", PRIMARY, SHARES, False), ("beside: any starting lineman, 2016-2021", "any_out", OLD, OLD_SHARES, False)]


def visible(seg: Segments, draws: int = 500) -> dict:
    """Smallest visible shift per share and for the sum, from shifted labels. No real difference is computed."""
    rng = np.random.default_rng(SEED)
    sign = np.array([SIGN[s] for s in seg.shares])
    vals, ses = [], defaultdict(list)
    for k in range(draws):
        labels = [np.roll(x["out"], int(rng.integers(1, len(x["out"])))) for x in seg.items]
        m = seg.per_cluster(labels)
        t = m.sum(0)
        point = t[:, 0] / t[:, 1]
        vals.append([*point, point @ sign])
        if k < 100:
            e = seg.estimate(m, reps=500, seed=SEED + k)
            for name in [*seg.shares, "sum"]:
                ses[name].append(e[name][3])
    spread = np.array(vals).std(0)
    return {name: round(float(2.49 * max(spread[j], np.median(ses[name]))), 2) for j, name in enumerate([*seg.shares, "sum"])}


def fake(seg: Segments, draws: int = 500) -> dict:
    """Other games only, fake out games of the segment's real count; and +3 points planted in them."""
    rng = np.random.default_rng(SEED + 1)
    real = [x for x in seg.items]
    keep = [x for x in real if (~x["out"]).sum() >= 2]
    sign = np.array([SIGN[s] for s in seg.shares])
    cleared, means, found_sum, found = 0, [], 0, np.zeros(len(seg.shares))
    for k in range(draws):
        items, labels, planted = [], [], []
        for x in keep:
            idx = np.flatnonzero(~x["out"])
            size = min(int(x["out"].sum()), len(idx) - 1)
            start = int(rng.integers(len(idx)))
            lab = np.zeros(len(idx), dtype=bool)
            lab[(start + np.arange(size)) % len(idx)] = True
            items.append({**x, "out": lab, "sum": x["sum"][idx], "n": x["n"][idx]})
            labels.append(lab)
            planted.append(x["sum"][idx] + np.where(lab[:, None], CAP / 100 * sign * x["n"][idx], 0.0))
        seg.items, seg.cluster = items, seg.cluster
        names = sorted({x["cluster"] for x in items})
        cluster, n_clusters = seg.cluster, seg.n_clusters
        seg.cluster, seg.n_clusters = np.array([names.index(x["cluster"]) for x in items]), len(names)
        e = seg.estimate(seg.per_cluster(), reps=500, seed=SEED + k)
        p = seg.estimate(seg.per_cluster(sums=planted), reps=500, seed=SEED + k)
        cleared += e["sum"][1] > 0 or e["sum"][2] < 0
        means.append(e["sum"][0])
        found_sum += p["sum"][1] > 0
        found += [p[s][1] > 0 if SIGN[s] > 0 else p[s][2] < 0 for s in seg.shares]
        seg.items, seg.cluster, seg.n_clusters = real, cluster, n_clusters
    return {"sum_cleared_share": cleared / draws, "mean_fake_sum": float(np.mean(means)), "planted_sum_found": found_sum / draws, **{f"planted_{s}_found": float(found[j] / draws) for j, s in enumerate(seg.shares)}}


def main(mode: str) -> None:
    pl.Config.set_tbl_rows(40)
    pl.Config.set_tbl_cols(12)
    table = game_table()
    if mode == "visible":
        rows = []
        for name, flag, seasons, shares, _ in SPECS:
            seg = Segments(table, flag, seasons, shares)
            rows.append({"row": name, **seg.counts(), **visible(seg)})
            print(rows[-1], flush=True)
        pl.DataFrame(rows, infer_schema_length=None).write_csv(HERE / "n30_h336_visible.csv")
        return
    vis = pl.read_csv(HERE / "n30_h336_visible.csv").row(0, named=True)
    if any(vis[s] > CAP for s in SHARES):
        raise SystemExit("couldn't see it: a share's smallest visible shift is above the cap")
    rows = []
    for name, flag, seasons, shares, primary in SPECS:
        seg = Segments(table, flag, seasons, shares)
        e = seg.estimate(seg.per_cluster())
        for measure, (v, lo, hi, _) in e.items():
            rows.append({"row": name, "measure": measure, "points": v, "lo": lo, "hi": hi, **seg.counts()})
        if primary:
            f = fake(seg)
            print("fake dates and planted:", f)
            pl.DataFrame([f]).write_csv(HERE / "n30_h336_fake.csv", float_precision=3)
    out = pl.DataFrame(rows)
    out.write_csv(HERE / "n30_h336_effect.csv", float_precision=3)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1])
