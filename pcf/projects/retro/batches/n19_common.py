"""Night batch N19 (H214, scheme ambiguity): shared pieces. Rules and odds: N19_bets.md.

Reads the main data through PCF_DATA_DIR (read only); writes under this worktree's pcf/data.
Every season stops at 2024 (the 2025 vault stays closed)."""

# ruff: noqa: E501

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.seal import seal
from pcf.experts.coaching_choices.data import FRANCHISE, person

seal()

c = pl.col
HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / "data" / "outputs" / "n19"  # this worktree's pcf/data
RUN = "823d8d5969e24935b8f1e6c7d0af6458"  # v2's PCA history, the shipped one
ELO_RUN = "21082e26cec94ea1920081554197d201"  # elo margin, pinned in the registry
LAST = 2024
SCORED = tuple(range(2017, 2025))  # the classifier needs at least one earlier season
CODES = [f"{x}{k}" for k in range(8) for x in ("a", "v")]
OFFENSE = ("QB", "RB", "WR", "TE", "OL")
EDGE = ("DE", "OLB")
SEED = 1900


class Out:
    """Print and keep each line; `save` writes the .txt."""

    def __init__(self, name: str):
        self.name, self.lines = name, []

    def __call__(self, *parts):
        line = " ".join(str(p) for p in parts)
        self.lines.append(line)
        print(line, flush=True)

    def save(self):
        (HERE / f"{self.name}.txt").write_text("\n".join(self.lines) + "\n", encoding="utf-8")


def history() -> pl.DataFrame:
    """v2's player-seasons: team, position (v2's nine groups), snaps and the 16 player codes."""
    f = get_config().zone("outputs") / "roles-archetypes-v2" / RUN / "history.parquet"
    h = pl.scan_parquet(f).filter(c("season") <= LAST).collect()
    return h.select(
        "gsis_id", c("season").cast(pl.Int64), "team", "pos", "snaps", *CODES
    ).with_columns(
        side=pl.when(c("pos").is_in(OFFENSE)).then(pl.lit("offense")).otherwise(pl.lit("defense"))
    )


def edge_labels(h: pl.DataFrame) -> pl.DataFrame:
    """Adds `pos_edge`: `pos` with DE and OLB pulled into one EDGE class. The fine depth label is the
    season's most frequent one among those that map to the player's `pos` group or to EDGE."""
    cache = get_config().zone("interim") / "roles_v2"
    parts = [pl.read_parquet(cache / f"pos_{s}.parquet") for s in range(2016, LAST + 1)]
    d = pl.concat(parts).with_columns(c("season").cast(pl.Int64))
    n = d.group_by("gsis_id", "season", fine="pos").len()
    top = n.sort("len", "fine", descending=[True, False]).unique(
        ["gsis_id", "season"], keep="first", maintain_order=True
    )
    out = h.join(top.select("gsis_id", "season", "fine"), on=["gsis_id", "season"], how="left")
    return out.with_columns(
        pos_edge=pl.when(c("fine").is_in(EDGE) & c("pos").is_in(["DL", "LB"]))
        .then(pl.lit("EDGE"))
        .otherwise(c("pos"))
    )


def callers() -> pl.DataFrame:
    """team, season, side, caller (coordinator) and hc (head coach): the opening holder's key, null
    when the job changed mid-season (decision 0097, call 1). `name` is as the page prints it."""
    f = get_config().zone("interim") / "coordinators" / "coordinators.parquet"
    t = pl.scan_parquet(f).filter(c("season") <= LAST).collect()
    t = t.with_columns(c("team").replace(FRANCHISE), c("season").cast(pl.Int64))
    key = lambda x: c(x).map_elements(person, return_dtype=pl.String)  # noqa: E731
    out = []
    for side, col in (("offense", "oc"), ("defense", "dc")):
        out.append(
            t.select(
                "team",
                "season",
                side=pl.lit(side),
                caller=pl.when(~c(f"{col}_changed")).then(key(f"{col}_open")),
                name=c(f"{col}_open"),
                hc=pl.when(~c("hc_changed")).then(key("hc_open")),
                hc_name=c("hc_open"),
            )
        )
    return pl.concat(out)


# ------------------------------------------------------------------ team-season ambiguity
def team_ambiguity(p: pl.DataFrame, value: str = "amb") -> pl.DataFrame:
    """Snap-weighted ambiguity per team-season-side, and `dev`: it minus that season-side's mean."""
    t = p.group_by("team", "season", "side").agg(
        amb=(c(value) * c("snaps")).sum() / c("snaps").sum()
    )
    return t.with_columns(dev=c("amb") - c("amb").mean().over("season", "side")).sort(
        "team", "season", "side"
    )


class Teams:
    """The same numbers as `team_ambiguity`, fast enough to repeat: player arrays and integer cells."""

    def __init__(self, p: pl.DataFrame):
        p = p.sort("season", "pos", "gsis_id")
        self.p = p
        cells = (
            p.select("team", "season", "side")
            .unique()
            .sort("team", "season", "side")
            .with_row_index("cell")
        )
        self.cells = cells
        self.cell = p.join(cells, on=["team", "season", "side"], how="left", maintain_order="left")[
            "cell"
        ].to_numpy()
        self.n = cells.height
        ss = cells.select(g=pl.concat_str(["season", "side"], separator="|").rank("dense") - 1)[
            "g"
        ].to_numpy()
        self.ss, self.n_ss = ss.astype(int), int(ss.max()) + 1
        self.w = p["snaps"].to_numpy().astype(float)
        key = p.select(g=pl.concat_str(["season", "pos"], separator="|"))["g"].to_numpy()
        self.groups = [np.flatnonzero(key == k) for k in np.unique(key)]

    def dev(self, amb: np.ndarray, cell: np.ndarray | None = None) -> np.ndarray:
        cell = self.cell if cell is None else cell
        a = np.bincount(cell, amb * self.w, self.n) / np.bincount(cell, self.w, self.n)
        m = np.bincount(self.ss, a, self.n_ss) / np.bincount(self.ss, minlength=self.n_ss)
        return a - m[self.ss]

    def shuffled_cells(self, rng: np.random.Generator) -> np.ndarray:
        """Each player-season moved to another team's slot within its position and season."""
        cell = self.cell.copy()
        for g in self.groups:
            cell[g] = self.cell[g[rng.permutation(len(g))]]
        return cell


def pairs(teams: Teams, call: pl.DataFrame, who: str = "caller") -> pl.DataFrame:
    """Consecutive team-seasons of one side: cell indexes i (season S) and j (S+1), and whether the
    same person held the job (`same`). Pairs with no name on either side are dropped."""
    t = teams.cells.join(
        call.select("team", "season", "side", who=who), on=["team", "season", "side"], how="left"
    )
    nxt = t.select("team", "side", season=c("season") - 1, j="cell", who_n="who")
    pr = t.join(nxt, on=["team", "side", "season"], how="inner").drop_nulls(["who", "who_n"])
    return pr.select("team", "side", "season", i="cell", j="j", same=c("who") == c("who_n")).sort(
        "team", "side", "season"
    )


def corr(x: np.ndarray, y: np.ndarray) -> float:
    if len(x) < 4 or np.std(x) == 0 or np.std(y) == 0:
        return float("nan")
    return float(np.corrcoef(x, y)[0, 1])


def repeat(dev: np.ndarray, pr: pl.DataFrame, rng: np.random.Generator, draws: int = 2000) -> dict:
    """r for the same caller (90% interval resampling franchises) and after a change."""
    i, j, same = pr["i"].to_numpy(), pr["j"].to_numpy(), pr["same"].to_numpy()
    x, y = dev[i], dev[j]
    team = pr["team"].to_numpy()
    blocks = [np.flatnonzero((team == t) & same) for t in np.unique(team)]
    boot = []
    for _ in range(draws):
        idx = np.concatenate([blocks[k] for k in rng.integers(0, len(blocks), len(blocks))])
        boot.append(corr(x[idx], y[idx]))
    lo, hi = np.nanpercentile(boot, [5, 95])
    return {
        "r_same": corr(x[same], y[same]),
        "lo": float(lo),
        "hi": float(hi),
        "r_changed": corr(x[~same], y[~same]),
        "n_same": int(same.sum()),
        "n_changed": int((~same).sum()),
    }


def variance_test(
    teams: Teams,
    amb: np.ndarray,
    rng: np.random.Generator,
    copies: int = 19,
    pick: np.ndarray | None = None,
) -> dict:
    """Mean squared team-season deviation against shuffled copies; `pick` limits which cells count."""
    pick = np.ones(teams.n, bool) if pick is None else pick
    real = float(np.mean(teams.dev(amb)[pick] ** 2))
    null = np.array(
        [np.mean(teams.dev(amb, teams.shuffled_cells(rng))[pick] ** 2) for _ in range(copies)]
    )
    return {
        "real": real,
        "null_max": float(null.max()),
        "null_mean": float(null.mean()),
        "beats": int((real > null).sum()),
        "copies": copies,
    }


def holds(var: dict, rep: dict) -> tuple[bool, bool]:
    """H214's two parts: (a) beats every copy; (b) r >= 0.2, 90% low end above zero, and under half
    of it kept after a change."""
    a = var["beats"] == var["copies"]
    b = bool(rep["r_same"] >= 0.2 and rep["lo"] > 0 and rep["r_changed"] < 0.5 * rep["r_same"])
    return a, b


# ------------------------------------------------------------------ the two outcome reads
def team_games() -> pl.DataFrame:
    """Regular-season team-games 2017-2024: offense EPA sums, plays, margin, home flag, week."""
    root = get_config().zone("tables") / "team_game"

    def part(name: str, *cols: str) -> pl.DataFrame:
        return pl.concat(
            [
                pl.scan_parquet(root / name / f"season={s}" / "data.parquet")
                .select("game_id", "team", *cols)
                .collect()
                for s in range(2017, LAST + 1)
            ],
            how="diagonal_relaxed",
        )

    s = part("schedule", "season", "week", "game_type", "home")
    d = s.join(part("efficiency", "eff_plays", "eff_epa"), on=["game_id", "team"], how="left").join(
        part("result", "margin"), on=["game_id", "team"], how="left"
    )
    return d.filter(c("game_type") == "REG").with_columns(
        c("team").replace(FRANCHISE), c("season").cast(pl.Int64)
    )


def elo() -> pl.DataFrame:
    """The pinned walk-forward Elo margin forecast per game (home side)."""
    f = get_config().zone("outputs") / "elo" / "margin" / ELO_RUN / "history.parquet"
    return (
        pl.scan_parquet(f)
        .filter(c("game_id").str.slice(0, 4).cast(pl.Int32) <= LAST)
        .select("game_id", elo="mean")
        .collect()
    )


def epa_rows(tg: pl.DataFrame, t: pl.DataFrame) -> pl.DataFrame:
    """One row per team and target season T: its EPA a play in T and T-1, and T-1's offense `dev`."""
    e = tg.group_by("team", "season").agg(epa=c("eff_epa").sum() / c("eff_plays").sum())
    last = e.join(
        t.filter(c("side") == "offense").select("team", "season", x="dev"),
        on=["team", "season"],
        how="inner",
    )
    last = last.select("team", season=c("season") + 1, base="epa", x="x")
    return (
        e.join(last, on=["team", "season"], how="inner").rename({"epa": "y"}).sort("season", "team")
    )


def margin_rows(tg: pl.DataFrame, t: pl.DataFrame, el: pl.DataFrame) -> pl.DataFrame:
    """One row per game of season T: margin, Elo, and last season's home-minus-away offense `dev`."""
    prior = t.filter(c("side") == "offense").select("team", season=c("season") + 1, x="dev")
    g = tg.filter(c("home").cast(pl.Int32) == 1).select(
        "game_id", "season", "week", "team", y="margin"
    )
    away = tg.filter(c("home").cast(pl.Int32) == 0).select("game_id", opp="team")
    g = (
        g.join(away, on="game_id")
        .join(prior, on=["team", "season"])
        .join(prior.rename({"team": "opp", "x": "x_opp"}), on=["opp", "season"])
    )
    g = g.join(el, on="game_id", how="inner").with_columns(x=c("x") - c("x_opp"), base=c("elo"))
    return g.drop_nulls(["y", "base", "x"]).sort("season", "week", "game_id")


def added_gain(
    d: pl.DataFrame,
    block: list[str],
    rng: np.random.Generator,
    first_test: int = 2020,
    draws: int = 2000,
) -> dict:
    """Walk-forward least squares, `y ~ base` against `y ~ base + x`: the share of squared error
    removed by x, its 90% interval (resampling `block`), per season."""
    base_e, add_e, keep = [], [], []
    for s in range(first_test, LAST + 1):
        tr, te = d.filter(c("season") < s), d.filter(c("season") == s)
        for cols, out in ((["base"], base_e), (["base", "x"], add_e)):
            A = np.column_stack([np.ones(tr.height), tr.select(cols).to_numpy()])
            B = np.column_stack([np.ones(te.height), te.select(cols).to_numpy()])
            coef = np.linalg.lstsq(A, tr["y"].to_numpy(), rcond=None)[0]
            out.append((te["y"].to_numpy() - B @ coef) ** 2)
        keep.append(te)
    k = pl.concat(keep).with_columns(
        eb=pl.Series(np.concatenate(base_e)), ea=pl.Series(np.concatenate(add_e))
    )
    b = k.group_by(block).agg(c("eb").sum(), c("ea").sum()).sort(block)
    eb, ea = b["eb"].to_numpy(), b["ea"].to_numpy()
    boot = []
    for _ in range(draws):
        i = rng.integers(0, len(eb), len(eb))
        boot.append(1 - ea[i].sum() / eb[i].sum())
    lo, hi = np.percentile(boot, [5, 95])
    seas = k.group_by("season").agg(g=1 - c("ea").sum() / c("eb").sum()).sort("season")
    return {
        "gain": float(1 - ea.sum() / eb.sum()),
        "lo": float(lo),
        "hi": float(hi),
        "n": k.height,
        "seasons": dict(seas.iter_rows()),
    }
