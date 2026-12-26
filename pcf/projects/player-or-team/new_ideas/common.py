# ruff: noqa: E501
"""Shared data: VOE's job rates, the published values, the ingredients and the pair tables.

Reads the shared data folder (PCF_DATA_DIR) and writes only new files under interim/voe_new_ideas/.
Seasons 2016-2024; the 2025 vault is never read."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import polars as pl

from ideas import INGREDIENTS, Idea

c = pl.col
HERE = Path(__file__).resolve().parent
SEASONS = tuple(range(2016, 2025))
DATA = Path(os.environ.get("PCF_DATA_DIR", r"C:\Users\jacka\Documents\GitHub\FFInsights\pcf\data"))
os.environ["PCF_DATA_DIR"] = str(DATA)
CACHE = DATA / "interim" / "voe_new_ideas"
# job values v3 (run defense on runs only), moved from v2 on 2026-12-26 so the no-later-plays test checks
# today's code. The committed results here were made on v2 (run 5d26b182), and so were the caches.
VOE_RUN = "dbad2fdd4a5d4363808b90ba7ce8955f"
WAR_RUN = "a8774897749247efa568f2b4e8a69108"
LINE_FLOOR = 300  # plays on the field; VOE has no floor for linemen
JOB_FLOOR = {"qb": 200, "back": 100, "receiver": 50, "rush": 300, "run_d": 300, "line": LINE_FLOOR}
POOLED = ("qb", "back", "receiver")


def write_new(frame: pl.DataFrame, name: str) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / name
    if path.exists():
        raise FileExistsError(f"{path} exists; never overwrite")
    frame.write_parquet(path)


def rule_folder() -> Path:
    """The temp copy of the frozen simple rule (git archive of claude/link-grid-347837)."""
    base = os.environ.get("LINK_RULE_DIR")
    if not base:
        raise RuntimeError("set LINK_RULE_DIR to the extracted .../maps/chains/link_model folder")
    path = Path(base)
    sys.path.insert(0, str(path))
    return path


# ---------------------------------------------------------------- VOE's plays and jobs
def voe_inputs(max_season: int = 2024) -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    """(plays with outcomes, on-field map joined to plays, player info), seasons to max_season."""
    from pcf.experts.voe import values as V

    assert max_season <= 2024
    p = pl.read_parquet(DATA / "interim" / "voe" / "outcomes.parquet").filter(
        c("season") <= max_season
    )
    assert p["season"].max() <= 2024
    on = V.on_with_plays(p, pl.read_parquet(DATA / "interim" / "voe" / "on_field.parquet"))
    return p, on, V.player_info(on)


def job_tables(p, on, info) -> dict[str, pl.DataFrame]:
    """(gsis_id, season, x, n) for the jobs, as VOE publishes them: offense on smoothed EPA,
    defense over the position group's rate."""
    from pcf.experts.voe import values as V

    off = V.job_tables(p, on, info, near=False, by_group=False)
    de = V.job_tables(p, on, info, near=False, by_group=True)
    return {**{k: off[k] for k in ("qb", "back", "receiver")}, "rush": de["rush"], "run_d": de["run_d"]}


def job_weeks(p: pl.DataFrame, on: pl.DataFrame, info: pl.DataFrame) -> pl.DataFrame:
    """One row per gsis_id, season, week, job: x, n (season sums equal job_tables)."""
    from pcf.experts.voe import data as D

    out = []
    pa, ru = p.filter(c("pass") == 1), p.filter(c("pass") == 0)
    for job, q, who in (
        ("qb", pa, "passer_player_id"),
        ("back", ru, "rusher_player_id"),
        ("receiver", pa, "receiver_player_id"),
    ):
        out.append(
            q.drop_nulls(who)
            .group_by(gsis_id=c(who), season=c("season"), week=c("week"))
            .agg(x=c("sresid").sum(), n=pl.len().cast(pl.Float64))
            .with_columns(job=pl.lit(job))
        )
    for job, ids, w, kind in (
        ("rush", D.RUSH_IDS, D.RUSH_W, "pass"),
        ("run_d", D.RUND_IDS, [1, 1], "run"),
    ):
        parts = [
            p.select("season", "week", gsis_id=c(k), cr=pl.lit(float(v))) for k, v in zip(ids, w, strict=True)
        ]
        cr = pl.concat(parts).drop_nulls("gsis_id").group_by("gsis_id", "season", "week").agg(cr=c("cr").sum())
        snaps = (
            on.filter((c("side") == "defense") & (c("play_type") == kind))
            .group_by("gsis_id", "season", "week")
            .agg(n=pl.len().cast(pl.Float64))
        )
        # a credit can come in a week with no snap of this kind (a tackle for loss on a pass play):
        # keep it, for any player with such snaps that season
        cr = cr.join(snaps.select("gsis_id", "season").unique(), on=["gsis_id", "season"], how="semi")
        x = snaps.join(cr, on=["gsis_id", "season", "week"], how="full", coalesce=True).with_columns(
            c("cr", "n").fill_null(0.0)
        )
        x = x.join(info.select("gsis_id", "season", "group"), on=["gsis_id", "season"], how="left")
        lg = x.group_by("season", "group").agg(lr=c("cr").sum() / c("n").sum())
        out.append(
            x.join(lg, on=["season", "group"], nulls_equal=True)
            .select("gsis_id", "season", "week", x=c("cr") - c("lr") * c("n"), n="n")
            .with_columns(job=pl.lit(job))
        )
    cols = ["gsis_id", "season", "week", "job", "x", "n"]
    return pl.concat([t.select(cols).with_columns(c("season", "week").cast(pl.Int32)) for t in out])


def line_fits(p: pl.DataFrame, on: pl.DataFrame) -> pl.DataFrame:
    """WAR's one-season plus-minus reader for linemen, whole season and odd and even weeks."""
    from pcf.experts.war import ratings as R

    plays = p.select("game_id", "play_id", "season", "week", "epa")
    o = on.select(
        "game_id", "play_id", "season", pid="gsis_id", side=c("side").replace_strict({"offense": "o", "defense": "d"})
    )
    out = []
    for s in SEASONS:
        for half, q in (
            ("all", plays.filter(c("season") == s)),
            ("odd", plays.filter((c("season") == s) & (c("week") % 2 == 1))),
            ("even", plays.filter((c("season") == s) & (c("week") % 2 == 0))),
        ):
            of = o.join(q.select("game_id", "play_id"), on=["game_id", "play_id"], how="semi")
            fit = R.plus_minus(q, of, [s])
            out.append(
                fit.filter(c("side") == "o").select(
                    gsis_id="pid", season=pl.lit(s, pl.Int32), v="value", n="plays", half=pl.lit(half)
                )
            )
    return pl.concat(out)


def published() -> pl.DataFrame:
    h = pl.read_parquet(DATA / "outputs" / "voe" / VOE_RUN / "history.parquet")
    return h.filter(c("job").is_in(["qb", "back", "receiver", "rush", "run_d"])).select(
        "gsis_id", "season", "job", "value", "chances"
    )


def teams(on: pl.DataFrame) -> pl.DataFrame:
    """Main team: the most plays on the field."""
    n = on.group_by("gsis_id", "season", "team").len()
    return n.sort("len", "team", descending=True).unique(["gsis_id", "season"], keep="first").select(
        "gsis_id", "season", "team"
    )


# ---------------------------------------------------------------- season tables
class Data:
    """Everything the ranking and the test read, built from the caches."""

    def __init__(self, max_season: int = 2024):
        self.players = pl.read_parquet(CACHE / "players.parquet").filter(c("season") <= max_season)
        assert self.players["season"].max() <= 2024
        self.jobw = pl.read_parquet(CACHE / "job_weeks.parquet").filter(c("season") <= max_season)
        self.line = pl.read_parquet(CACHE / "line_fits.parquet").filter(c("season") <= max_season)
        self.info = pl.read_parquet(CACHE / "info.parquet").filter(c("season") <= max_season)
        self.teams = pl.read_parquet(CACHE / "teams.parquet").filter(c("season") <= max_season)
        self.published = published().filter(c("season") <= max_season)
        self.groups = self.info.select("gsis_id", c("season").cast(pl.Int32), pos="group")

    def job_rates(self, job: str) -> pl.DataFrame:
        """gsis_id, season, v (the one-season rate), odd, even, n: seasons at the job's floor."""
        floor = JOB_FLOOR[job]
        if job == "line":
            w = self.line.pivot(on="half", index=["gsis_id", "season"], values="v")
            n = self.line.filter(c("half") == "all").select("gsis_id", "season", "n")
            nh = self.line.filter(c("half") != "all").pivot(on="half", index=["gsis_id", "season"], values="n")
            x = w.join(n, on=["gsis_id", "season"]).join(nh, on=["gsis_id", "season"], suffix="_n")
            ok = (c("odd_n") >= floor / 5) & (c("even_n") >= floor / 5)
            return x.filter(c("n") >= floor).select(
                "gsis_id", "season", v="all", odd=pl.when(ok).then(c("odd")),
                even=pl.when(ok).then(c("even")), n=c("n").cast(pl.Float64),
            )  # fmt: skip
        return rates(self.jobw.filter(c("job") == job), "x", "n", floor)

    def ingredient(self, name: str) -> pl.DataFrame:
        """gsis_id, season, v, odd, even."""
        if name == "rush_value":
            # the published value; halves: the same shrunk rate on half a season's plays
            w = self.jobw.filter(c("job") == "rush")
            half = (
                w.group_by("gsis_id", "season", h=c("week") % 2)
                .agg(c("x").sum(), c("n").sum())
                .with_columns(v=c("x") / (c("n") + 150.0))
                .filter(c("n") >= JOB_FLOOR["rush"] / 5)
            )
            full = self.published.filter((c("job") == "rush") & (c("chances") >= JOB_FLOOR["rush"]))
            out = full.select("gsis_id", "season", v="value")
            for h, label in ((1, "odd"), (0, "even")):
                out = out.join(
                    half.filter(c("h") == h).select("gsis_id", "season", c("v").alias(label)),
                    on=["gsis_id", "season"], how="left",
                )  # fmt: skip
            return out
        num, den, floor, first = INGREDIENTS[name]
        rows = self.players.filter(c("season") >= first)
        return rates(rows, num, den, floor).drop("n")


def rates(rows: pl.DataFrame, num: str, den: str, floor: float) -> pl.DataFrame:
    """Season sum of num over sum of den, kept at the floor; odd and even weeks at floor/5."""
    f = rows.filter(c(num).is_not_null() & c(den).is_not_null() & c(num).is_finite())
    odd = c("week") % 2 == 1
    g = f.group_by("gsis_id", "season").agg(
        s=c(num).sum(), d=c(den).sum(),
        s1=c(num).filter(odd).sum(), d1=c(den).filter(odd).sum(),
        s0=c(num).filter(~odd).sum(), d0=c(den).filter(~odd).sum(),
    ).filter((c("d") >= floor) & (c("d") > 0))  # fmt: skip
    half = max(floor / 5, 1e-9)
    ok = (c("d1") >= half) & (c("d0") >= half)
    return g.select(
        "gsis_id", c("season").cast(pl.Int32), v=c("s") / c("d"),
        odd=pl.when(ok).then(c("s1") / c("d1")), even=pl.when(ok).then(c("s0") / c("d0")),
        n=c("d").cast(pl.Float64),
    ).sort("gsis_id", "season")  # fmt: skip


# ---------------------------------------------------------------- pairs for the test
def pair_table(d: Data, idea: Idea, job: str, ingredient: pl.DataFrame | None = None) -> pl.DataFrame:
    """One row per player and season s: A (ingredient in s), V (published value in s), R (his rate
    in s), Y (his rate in s+1), pos (his group in s), team and next team. 60+ pairs a position."""
    a = d.ingredient(idea.ingredient) if ingredient is None else ingredient
    now = d.job_rates(job)
    x = now.select("gsis_id", "season", R="v").join(a.select("gsis_id", "season", A="v"), on=["gsis_id", "season"])
    nxt = now.select("gsis_id", season=c("season") - 1, Y="v")
    x = x.join(nxt, on=["gsis_id", "season"])
    if job != "line":
        pub = d.published.filter(c("job") == job).select("gsis_id", "season", V="value")
        x = x.join(pub, on=["gsis_id", "season"], how="left")
        assert x["V"].null_count() == 0, (idea.id, job)
    x = x.join(d.groups, on=["gsis_id", "season"]).filter(c("pos").is_in(list(idea.positions)))
    t = d.teams.select("gsis_id", c("season").cast(pl.Int32), "team")
    x = x.join(t, on=["gsis_id", "season"], how="left")
    x = x.join(t.select("gsis_id", season=c("season") - 1, next_team="team"), on=["gsis_id", "season"], how="left")
    keep = x.group_by("pos").len().filter(c("len") >= 60)["pos"].to_list()
    return x.filter(c("pos").is_in(keep)).with_columns(job=pl.lit(job)).sort("gsis_id", "season")


# ---------------------------------------------------------------- the statistics
def player_weights(players: list[str], draws: int, seed: int = 2026) -> np.ndarray:
    """Draws of whole players (Poisson(1) counts), the same player getting the same count in every
    idea: each player's counts come from a generator seeded by his id."""
    out = np.empty((draws, len(players)))
    for j, g in enumerate(players):
        key = int.from_bytes(g.encode(), "little") % (2**63)
        out[:, j] = np.random.default_rng([seed, key]).poisson(1.0, draws)
    return out


class Cells:
    """Cross-products per player and position-season cell, so centred partial correlations can be
    redone for any player weights at once."""

    def __init__(self, t: pl.DataFrame, controls: list[str], a: str = "A", y: str = "Y"):
        self.players = sorted(t["gsis_id"].unique().to_list())
        pi = {g: i for i, g in enumerate(self.players)}
        key = [f"{p}|{s}" for p, s in zip(t["pos"], t["season"], strict=True)]
        cells = sorted(set(key))
        ci = {k: i for i, k in enumerate(cells)}
        z = np.column_stack([t[k].to_numpy().astype(float) for k in (a, y, *controls)])
        k = z.shape[1]
        # scale each column once (changes no correlation) so sums of squares stay well behaved
        sd = z.std(0)
        z = (z - z.mean(0)) / np.where(sd > 0, sd, 1.0)
        v = np.concatenate([np.ones((len(z), 1)), z, (z[:, :, None] * z[:, None, :]).reshape(len(z), -1)], 1)
        self.M = np.zeros((len(cells), len(self.players), v.shape[1]))
        np.add.at(self.M, ([ci[x] for x in key], [pi[g] for g in t["gsis_id"]]), v)
        self.k = k
        self.n = t.height

    def partial(self, w: np.ndarray | None = None) -> np.ndarray:
        """Partial correlation of a with y given the controls, one per row of w (draws x players)."""
        w = np.ones((1, len(self.players))) if w is None else w
        k = self.k
        total = np.zeros((w.shape[0], k, k))
        for m in self.M:
            s = w @ m
            n = s[:, 0]
            mean = s[:, 1 : 1 + k]
            cross = s[:, 1 + k :].reshape(-1, k, k)
            inv = np.divide(1.0, n, out=np.zeros_like(n), where=n > 0)
            total += cross - mean[:, :, None] * mean[:, None, :] * inv[:, None, None]
        top = total[:, :2, :2]
        if k > 2:
            ctl = total[:, 2:, 2:]
            side = total[:, :2, 2:]
            top = top - side @ np.linalg.pinv(ctl) @ np.swapaxes(side, 1, 2)
        with np.errstate(invalid="ignore", divide="ignore"):
            return top[:, 0, 1] / np.sqrt(top[:, 0, 0] * top[:, 1, 1])


def controls_for(job: str) -> list[str]:
    return ["R"] if job == "line" else ["V", "R"]


def idea_link(tables: list[pl.DataFrame], draws: int = 0, a: str = "A", controls: list[str] | None = None):
    """(point, boots) for one idea: each job's link (positions pooled), averaged by pairs when the
    idea has two jobs. `boots` has one value per draw of whole players."""
    points, boots, n = [], [], []
    for t in tables:
        cells = Cells(t, controls or controls_for(t["job"][0]), a=a)
        points.append(cells.partial()[0])
        n.append(cells.n)
        if draws:
            boots.append(cells.partial(player_weights(cells.players, draws)))
    weight = np.array(n) / sum(n)
    point = float(np.dot(weight, points))
    return point, (weight @ np.vstack(boots) if draws else None)


def idea_tables(d: Data, idea: Idea, ingredient: pl.DataFrame | None = None) -> list[pl.DataFrame]:
    return [t for job in idea.jobs if (t := pair_table(d, idea, job, ingredient)).height]
