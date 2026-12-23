"""Judge 2, change: does last season's credit improve the forecast of what happens when a player
moves, is absent or is off the field? Everything the opponent knows is computed here from a
"world" (targets, snaps, dropbacks, week-1 depth), so the made-up leagues can be scored too.

Credit is of season s; it forecasts season s+1 (`t`). Fits are walk-forward on earlier t."""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

from collections.abc import Sequence

import numpy as np
import polars as pl

import core
from pcf.experts.voe import values as V

c = pl.col
KEYS = core.KEYS
REC = list(core.RECEIVERS)
K_TGT, K_SNAP, K_DEPTH = 60.0, 150.0, 30.0
FLOOR_BEFORE, FLOOR_AFTER = 100, 50  # passing snaps
TRAIN_FIRST = 2017  # the first t any fit may use


# ---------------------------------------------------------------- the world's facts
def facts(world: dict) -> dict:
    """Per player-season, team-season and team-game facts, and the opponent's pair table."""
    tg, sn, db = world["targets"], world["snaps"], world["dropbacks"]
    rs = sn.filter(c("position").is_in(REC))
    team = rs.group_by("gsis_id", "season", "team").len().sort(["gsis_id", "season", "len", "team"], descending=[False, False, True, False])
    team = team.group_by("gsis_id", "season", maintain_order=True).agg(team=c("team").first())
    pos = rs.group_by("gsis_id", "season", "position").len().sort(["gsis_id", "season", "len", "position"], descending=[False, False, True, False])
    pos = pos.group_by("gsis_id", "season", maintain_order=True).agg(pos=c("position").first())
    p = rs.group_by("gsis_id", "season").agg(snaps=pl.len()).join(team, on=KEYS).join(pos, on=KEYS)
    t = tg.group_by(gsis_id=c("receiver_id"), season=c("season")).agg(
        tgt=pl.len(), pts=c("epa").sum(), yds=c("yards").sum(), air=c("air_yards").fill_null(0).sum(), vx=c("voe_outcome").sum()
    )  # fmt: skip
    p = p.join(t, on=KEYS, how="left").with_columns(c("tgt", "pts", "yds", "air", "vx").fill_null(0))
    voe = V.value(t.select("gsis_id", "season", x="vx", n="tgt"), V.K["receiver"], pooled=True)
    p = p.join(voe.select("gsis_id", c("season").cast(pl.Int32), voe="v"), on=KEYS, how="left").with_columns(c("voe").fill_null(0.0))
    m = p.group_by("season", "pos").agg(
        m_pt=c("pts").sum() / c("tgt").sum(), m_yt=c("yds").sum() / c("tgt").sum(), m_sh=c("tgt").sum() / c("snaps").sum(),
        m_dp=c("air").sum() / c("tgt").sum(), m_ps=c("pts").sum() / c("snaps").sum(), m_ys=c("yds").sum() / c("snaps").sum(),
    )  # fmt: skip
    p = p.join(m, on=["season", "pos"]).with_columns(
        s_pt=(c("pts") + K_TGT * c("m_pt")) / (c("tgt") + K_TGT),
        s_yt=(c("yds") + K_TGT * c("m_yt")) / (c("tgt") + K_TGT),
        s_sh=(c("tgt") + K_SNAP * c("m_sh")) / (c("snaps") + K_SNAP),
        s_dp=(c("air") + K_DEPTH * c("m_dp")) / (c("tgt") + K_DEPTH),
        s_ps=(c("pts") + K_SNAP * c("m_ps")) / (c("snaps") + K_SNAP),
        s_ys=(c("yds") + K_SNAP * c("m_ys")) / (c("snaps") + K_SNAP),
    ).sort(*KEYS)  # fmt: skip
    lvl = db.group_by("team", "season").agg(lp=c("epa").mean(), ly=c("yards").mean()).sort("team", "season")
    qb = db.group_by("team", "season", "qb").len().sort(["team", "season", "len", "qb"], descending=[False, False, True, False])
    qb = qb.group_by("team", "season", maintain_order=True).agg(qb=c("qb").first())
    games = db.group_by("team", "season", "week", "game_id").agg(ndb=pl.len(), pts=c("epa").mean(), yds=c("yards").mean()).sort("team", "season", "week")
    return {"players": p, "levels": lvl, "qb": qb, "games": games}


def pairs(world: dict, F: dict, floors: tuple = ("snaps", FLOOR_BEFORE, FLOOR_AFTER)) -> pl.DataFrame:
    """One row per receiver and season pair (s, s+1), with the opponent's inputs as of s."""
    p, lvl, qb = F["players"], F["levels"], F["qb"]
    size, before, after = floors
    a = p.filter(c(size) >= before)
    b = p.filter(c(size) >= after).select(
        "gsis_id", season=c("season") - 1, team_n="team", snaps_n="snaps", y_pts=c("pts") / c("snaps"), y_yds=c("yds") / c("snaps"))
    j = a.join(b, on=KEYS)
    j = j.join(lvl.select("team", "season", old_lp="lp", old_ly="ly"), on=["team", "season"], how="left")
    j = j.join(lvl.select(team_n="team", season="season", new_lp="lp", new_ly="ly"), on=["team_n", "season"], how="left")
    j = j.join(qb.select("team", "season", qb_old="qb"), on=["team", "season"], how="left")
    j = j.join(qb.select(team_n="team", season=c("season") - 1, qb_new="qb"), on=["team_n", "season"], how="left")
    d = world["depth"].select("gsis_id", season=c("season") - 1, rank="depth_rank")
    j = j.join(d, on=KEYS, how="left")
    return j.with_columns(
        t=c("season") + 1,
        moved=(c("team") != c("team_n")) | (c("qb_old") != c("qb_new")).fill_null(True),
        rank1=(c("rank") == 1).fill_null(False).cast(pl.Float64),
        rank2=(c("rank") == 2).fill_null(False).cast(pl.Float64),
        rank3=(c("rank") >= 3).fill_null(False).cast(pl.Float64),
        changed_team=(c("team") != c("team_n")).cast(pl.Float64),
        is_te=(c("pos") == "TE").cast(pl.Float64), is_rb=(c("pos") == "RB").cast(pl.Float64),
        log_snaps=c("snaps").log(),
    ).sort("t", "gsis_id")  # fmt: skip


BASE = ["s_pt", "s_yt", "s_sh", "s_dp", "voe", "s_ps", "s_ys", "log_snaps", "rank1", "rank2", "rank3",
        "old_lp", "old_ly", "new_lp", "new_ly", "changed_team", "is_te", "is_rb"]  # fmt: skip


# ---------------------------------------------------------------- credit as columns
def columns(credit: pl.DataFrame, use_stages: bool) -> list[str]:
    return ["value", *[x for x in credit.columns if x.startswith("stage_") and use_stages]]


def attach(frame: pl.DataFrame, credits: Sequence[tuple[str, pl.DataFrame, list[str]]], pos: pl.DataFrame) -> tuple[pl.DataFrame, list[list[str]]]:
    """Joins each named credit's columns to `frame` (on gsis_id, season). A missing value takes
    the median of that season's players at the position."""
    names = []
    for tag, cr, cols in credits:
        new = [f"{tag}:{x}" for x in cols]
        k = cr.select(*KEYS, *[c(x).alias(n) for x, n in zip(cols, new, strict=True)])
        med = k.join(pos, on=KEYS).group_by("season", "pos").agg(*[c(n).median().alias(f"m{n}") for n in new])
        frame = frame.join(k, on=KEYS, how="left", maintain_order="left").join(med, on=["season", "pos"], how="left", maintain_order="left")
        frame = frame.with_columns([c(n).fill_null(c(f"m{n}")).fill_null(0.0) for n in new]).drop([f"m{n}" for n in new])
        names.append(new)
    return frame, names


# ---------------------------------------------------------------- the moves (and the generic walk)
def walk(d: pl.DataFrame, base: list[str], extra: list[str], ys: list[str], w: str, seasons: Sequence[int],
         y_add: np.ndarray | None = None, folds: np.ndarray | None = None, cuts: list | None = None) -> dict:  # fmt: skip
    """For each target season t, fit on earlier t and forecast t, without and with `extra`.
    With `folds` (thin mode: too few seasons for that), fit on the other players of the scored
    seasons instead.
    Returns weighted squared errors (rows x targets) and the extra columns' mean coefficients."""
    t = d["t"].to_numpy()
    Xb = d.select(base).fill_null(0).to_numpy().astype(float)
    Xe = d.select(extra).to_numpy().astype(float) if extra else np.zeros((d.height, 0))
    X = np.column_stack([Xb, Xe])
    W = d[w].to_numpy().astype(float)
    Y = d.select(ys).to_numpy().astype(float)
    if y_add is not None:
        Y = Y + y_add
    e0 = np.zeros_like(Y)
    e1 = np.zeros_like(Y)
    f0 = np.zeros_like(Y)
    f1 = np.zeros_like(Y)
    coefs, rows = [], np.zeros(d.height, bool)
    scored = np.isin(t, list(seasons))
    if cuts is not None:
        pass  # the caller's own (fitted rows, forecast rows)
    elif folds is None:
        cuts = [((t < s) & (t >= TRAIN_FIRST), t == s) for s in seasons]
    else:
        cuts = [(scored & (folds != k), scored & (folds == k)) for k in np.unique(folds)]
    for tr, te in cuts:
        if not te.any() or tr.sum() < 40:
            continue
        rows |= te
        for k in range(Y.shape[1]):
            f0[te, k], _ = core.ridge(Xb[tr], Y[tr, k], W[tr], Xb[te])
            f1[te, k], beta = core.ridge(X[tr], Y[tr, k], W[tr], X[te])
            if extra:
                sd = Y[tr, k].std() or 1.0
                coefs.append(beta[Xb.shape[1]:] / sd)
            e0[te, k] = W[te] * (Y[te, k] - f0[te, k]) ** 2
            e1[te, k] = W[te] * (Y[te, k] - f1[te, k]) ** 2
    coef = np.mean(coefs, 0) if coefs else np.zeros(len(extra))
    return {"e0": e0[rows], "e1": e1[rows], "rows": rows, "coef": coef, "n": int(rows.sum())}


def score(d: pl.DataFrame, run: dict, extra: list[str], want: int, group: str, touched: np.ndarray | None = None) -> dict:
    """Gain with its interval, each season, the touched rows apart, and the pushed direction of
    the try's own `value` column (`want` 1: more credit, more production)."""
    r = run["rows"]
    groups = d[group].to_numpy().astype(str)[r]
    t = d["t"].to_numpy()[r]
    res = {"n": run["n"], "gain": core.boot_gain(run["e0"], run["e1"], groups),
           "by_season": {int(s): core.boot_gain(run["e0"][t == s], run["e1"][t == s], groups[t == s]) for s in np.unique(t)},
           "by_target": [float(100 * (1 - run["e1"][:, k].sum() / run["e0"][:, k].sum())) for k in range(run["e0"].shape[1])]}  # fmt: skip
    if touched is not None:
        m = touched[r]
        res["touched_n"] = int(m.sum())
        res["touched"] = core.boot_gain(run["e0"][m], run["e1"][m], groups[m]) if m.sum() >= 20 else None
    val = [i for i, x in enumerate(extra) if x.endswith(":value")]
    res["coef"] = float(run["coef"][val[-1]]) if val else 0.0
    res["direction_ok"] = bool(np.sign(res["coef"]) == want)
    return res


class Field:
    """The moves' rows with the opponent's columns, and whatever earlier tries are stacked."""

    def __init__(self, world: dict, F: dict | None = None, **kw):
        self.F = F or facts(world)
        self.pairs = pairs(world, self.F, **kw)
        self.moves = self.pairs.filter(c("moved"))
        self.pos = self.F["players"].select(*KEYS, "pos")
        self.vol = core.volumes(world)

    def table(self, stack, this, frame: pl.DataFrame | None = None):
        frame = self.moves if frame is None else frame
        d, names = attach(frame, [*stack, this], self.pos)
        opp = [n for group in names[:-1] for n in group]
        return d, [*BASE, *opp], names[-1]

    def run(self, stack, this, seasons, y_add=None, frame=None, thin=False):
        d, base, extra = self.table(stack, this, frame)
        folds = None
        if thin:  # five folds of players, the same in every run
            ids, inv = np.unique(d["gsis_id"].to_numpy().astype(str), return_inverse=True)
            folds = np.random.default_rng(core.SEED).integers(0, 5, len(ids))[inv]
        return d, walk(d, base, extra, ["y_pts", "y_yds"], "snaps_n", seasons, y_add, folds), extra


def touched_mask(d: pl.DataFrame, col: str) -> np.ndarray:
    """Rows whose credit isn't the most common value (the ones the try says something about)."""
    v = d[col].to_numpy()
    u, n = np.unique(v, return_counts=True)
    return v != u[n.argmax()] if n.max() > 0.05 * len(v) else np.ones(len(v), bool)


def moves(field: Field, stack, this, seasons, copies: int = core.COPIES, thin: bool = False, y_add=None) -> dict:
    tag, cr, cols = this
    d, run, extra = field.run(stack, this, seasons, y_add, thin=thin)
    res = score(d, run, extra, 1, "gsis_id", touched_mask(d, extra[0]))
    res["touched_share"] = float(touched_mask(d, extra[0])[run["rows"]].mean())
    gains = []
    for k in range(copies):
        sw = core.swapped(cr.select(*KEYS, *cols), field.vol, core.SEED + 100 + k)
        dk, rk, ex = field.run(stack, (tag, sw, cols), seasons, y_add, thin=thin)
        gains.append(core.boot_gain(rk["e0"], rk["e1"], dk["gsis_id"].to_numpy().astype(str)[rk["rows"]])[0])
    res["copies"] = copies
    res["copy_best"] = max(gains) if gains else 0.0
    res["copies_beaten"] = int(sum(res["gain"][0] > g + 1e-9 for g in gains))
    return res


# ---------------------------------------------------------------- the team he left
def left_table(field: Field) -> pl.DataFrame:
    """One row per team and season t: its passing in t, what it was in t-1, and who left."""
    p = field.F["players"]
    nxt = p.select("gsis_id", season=c("season") - 1, team_n="team")
    j = p.join(nxt, on=KEYS, how="left")
    total = p.group_by("team", "season").agg(all_tgt=c("tgt").sum())
    j = j.join(total, on=["team", "season"]).with_columns(sh=c("tgt") / c("all_tgt"))
    gone = j.filter((c("team_n") != c("team")) | c("team_n").is_null()).filter(c("snaps") >= FLOOR_BEFORE)
    lvl, qb = field.F["levels"], field.F["qb"]
    base = lvl.select("team", "season", old_lp="lp", old_ly="ly")
    base = base.join(lvl.select("team", season=c("season") - 1, y_pts="lp", y_yds="ly"), on=["team", "season"])
    base = base.join(qb.select("team", "season", q0="qb"), on=["team", "season"], how="left")
    base = base.join(qb.select("team", season=c("season") - 1, q1="qb"), on=["team", "season"], how="left")
    base = base.with_columns(t=c("season") + 1, new_qb=(c("q0") != c("q1")).cast(pl.Float64), w=pl.lit(1.0))
    opp = gone.group_by("team", "season").agg(
        g_sh=c("sh").sum(), g_voe=(c("sh") * c("voe")).sum(), g_pt=(c("sh") * (c("s_pt") - c("m_pt"))).sum(),
        g_dp=(c("sh") * (c("s_dp") - c("m_dp"))).sum(), g_ps=(c("sh") * (c("s_ps") - c("m_ps"))).sum())  # fmt: skip
    base = base.join(opp, on=["team", "season"], how="left").with_columns(c("^g_.*$").fill_null(0.0))
    return base.sort("t", "team"), gone.select("gsis_id", "season", "team", "sh", "pos")


LEFT = ["old_lp", "old_ly", "new_qb", "g_sh", "g_voe", "g_pt", "g_dp", "g_ps"]


def left_feature(field: Field, gone: pl.DataFrame, cr: pl.DataFrame, cols: list[str], tag: str) -> pl.DataFrame:
    g, names = attach(gone, [(tag, cr, cols)], field.pos)
    mean = field.pos.join(cr, on=KEYS).group_by("season", "pos").agg(*[c(x).mean().alias(f"mu:{x}") for x in cols])
    g = g.join(mean, on=["season", "pos"], how="left")
    return g.group_by("team", "season").agg(*[(c("sh") * (c(n) - c(f"mu:{x}").fill_null(0))).sum().alias(n) for x, n in zip(cols, names[0], strict=True)])


def left(field: Field, stack, this, seasons, copies: int = core.COPIES, y_add=None) -> dict:
    base, gone = left_table(field)
    cache = [left_feature(field, gone, cr, cols, tag) for tag, cr, cols in stack]

    def one(cr):
        d = base
        for f in cache:
            d = d.join(f, on=["team", "season"], how="left", maintain_order="left")
        f = left_feature(field, gone, cr, this[2], this[0])
        d = d.join(f, on=["team", "season"], how="left", maintain_order="left")
        extra = [x for x in f.columns if x not in ("team", "season")]
        stacked = [x for f in cache for x in f.columns if x not in ("team", "season")]
        d = d.with_columns(c([*stacked, *extra]).fill_null(0.0))
        return d, walk(d, [*LEFT, *stacked], extra, ["y_pts", "y_yds"], "w", seasons, y_add), extra

    d, run, extra = one(this[1])
    res = score(d, run, extra, -1, "team")  # more credit gone, worse passing
    gains = []
    for k in range(copies):
        dk, rk, ex = one(core.swapped(this[1].select(*KEYS, *this[2]), field.vol, core.SEED + 300 + k))
        gains.append(core.boot_gain(rk["e0"], rk["e1"], dk["team"].to_numpy()[rk["rows"]])[0])
    res["copies"], res["copies_beaten"] = copies, int(sum(res["gain"][0] > g + 1e-9 for g in gains))
    return res


# ---------------------------------------------------------------- absences
class Absences:
    """Team-games from week 4: a regular (60%+ of dropbacks over the team's last three games) who
    takes no passing snap. Credit of the season before says what he's worth."""

    def __init__(self, world: dict, field: Field):
        self.field = field
        sn = world["snaps"].filter(c("position").is_in(REC))
        played = sn.group_by("gsis_id", "season", "week", "team").agg(n=pl.len())
        games = field.F["games"]
        regs = played.select("gsis_id", "season", "team").unique()
        grid = games.select("team", "season", "week", "ndb").join(regs, on=["team", "season"])
        grid = grid.join(played, on=["gsis_id", "season", "week", "team"], how="left").with_columns(c("n").fill_null(0))
        grid = grid.sort("gsis_id", "team", "season", "week").with_columns(sh=c("n") / c("ndb"))
        over = ["gsis_id", "team", "season"]
        grid = grid.with_columns(prior=c("sh").shift(1).rolling_mean(3).over(over))
        self.grid = grid.filter((c("prior") >= 0.6) & (c("week") > 3)).select("gsis_id", "team", "season", "week", "sh").sort("gsis_id", "team", "season", "week")
        self.real = self.grid.filter(c("sh") == 0).select("gsis_id", "team", "season", "week")
        g = games.sort("team", "season", "week").with_columns(
            form_p=c("pts").shift(1).rolling_mean(3, min_samples=1).over("team", "season"),
            form_y=c("yds").shift(1).rolling_mean(3, min_samples=1).over("team", "season"))  # fmt: skip
        prev = field.F["levels"].select("team", season=c("season") + 1, prev_p="lp", prev_y="ly")
        g = g.join(prev, on=["team", "season"], how="left").filter((c("week") > 3) & c("prev_p").is_not_null())
        self.games = g.select("team", "season", "week", "ndb", "form_p", "form_y", "prev_p", "prev_y", y_pts="pts", y_yds="yds", t="season")
        ngames = played.group_by("gsis_id", "season").agg(g=c("week").n_unique())
        p = field.F["players"].join(ngames, on=KEYS)
        self.tpg = p.select("gsis_id", season=c("season") + 1, tpg=c("tgt") / c("g"), pos="pos",
                            voe="voe", s_pt="s_pt")  # fmt: skip
        self.p = p

    def fake(self, seed: int) -> pl.DataFrame:
        """Each absence moved to another game of the same team and season that he played."""
        rng = np.random.default_rng(seed)
        ok = self.grid.filter(c("sh") >= 0.6).with_columns(u=pl.Series(rng.random(self.grid.filter(c("sh") >= 0.6).height)))
        k = self.real.group_by("gsis_id", "team", "season").agg(k=pl.len())
        ok = ok.join(k, on=["gsis_id", "team", "season"]).filter(c("u").rank("ordinal").over("gsis_id", "team", "season") <= c("k"))
        return ok.select("gsis_id", "team", "season", "week")

    def losses(self, events: pl.DataFrame, cr: pl.DataFrame | None, col: str) -> pl.DataFrame:
        """team, season, week, `col`: the credit missing, times his targets a game last season.
        Without `cr`, the opponent's own columns."""
        e = events.join(self.tpg, on=KEYS)
        if cr is None:
            for x, n in (("voe", "l_voe"), ("s_pt", "l_pt")):
                q = self.tpg.group_by("season", "pos").agg(rep=c(x).quantile(0.25))
                e = e.join(q, on=["season", "pos"], how="left").with_columns(((c(x) - c("rep")) * c("tpg")).alias(n)).drop("rep")
            return e.group_by("team", "season", "week").agg(l_voe=c("l_voe").sum(), l_pt=c("l_pt").sum(), l_tpg=c("tpg").sum(), absent=pl.len())
        v = cr.select("gsis_id", season=c("season") + 1, v=c(col))
        q = v.join(self.tpg.select("gsis_id", "season", "pos"), on=KEYS).group_by("season", "pos").agg(rep=c("v").quantile(0.25))
        e = e.join(v, on=KEYS, how="left").join(q, on=["season", "pos"], how="left")
        e = e.with_columns(l=((c("v").fill_null(c("rep")) - c("rep")) * c("tpg")).fill_null(0.0))
        return e.group_by("team", "season", "week").agg(c("l").sum().alias(f"loss:{col}"))

    def run(self, events: pl.DataFrame, stack, this, seasons, y_add=None) -> tuple[pl.DataFrame, dict, list[str]]:
        keys = ["team", "season", "week"]
        d = self.games.join(self.losses(events, None, ""), on=keys, how="left", maintain_order="left")
        stacked = []
        for tag, cr, cols in stack:
            for x in cols:
                f = self.losses(events, cr, x).rename({f"loss:{x}": f"{tag}:{x}"})
                d = d.join(f, on=keys, how="left", maintain_order="left")
                stacked.append(f"{tag}:{x}")
        tag, cr, cols = this
        extra = []
        for x in cols:
            f = self.losses(events, cr, x).rename({f"loss:{x}": f"{tag}:{x}"})
            d = d.join(f, on=keys, how="left", maintain_order="left")
            extra.append(f"{tag}:{x}")
        d = d.with_columns(c("l_voe", "l_pt", "l_tpg", "absent", *stacked, *extra).fill_null(0.0)).sort("t", "team", "week")
        base = ["form_p", "form_y", "prev_p", "prev_y", "l_voe", "l_pt", "l_tpg", *stacked]
        return d, walk(d, base, extra, ["y_pts", "y_yds"], "ndb", seasons, y_add), extra

    def score(self, stack, this, seasons, copies: int = core.COPIES, y_add=None) -> dict:
        def one(events):
            d, run, extra = self.run(events, stack, this, seasons, y_add)
            m = d["absent"].to_numpy()[run["rows"]] > 0
            sub = {**run, "e0": run["e0"][m], "e1": run["e1"][m]}
            rows = np.zeros(d.height, bool)
            rows[np.flatnonzero(run["rows"])[m]] = True
            sub["rows"], sub["n"] = rows, int(m.sum())
            return d, sub, extra

        d, run, extra = one(self.real)
        res = score(d, run, extra, -1, "team")  # more credit missing, worse passing
        gains, coefs = [], []
        for k in range(copies):
            dk, rk, _ = one(self.fake(core.SEED + 500 + k))
            gains.append(core.boot_gain(rk["e0"], rk["e1"], dk["team"].to_numpy()[rk["rows"]])[0])
            coefs.append(float(rk["coef"][0]))
        res["copies"], res["copies_beaten"] = copies, int(sum(res["gain"][0] > g + 1e-9 for g in gains))
        res["fake_coef"] = float(np.mean(coefs)) if coefs else 0.0
        res["absences"] = int(self.real.filter(c("season").is_in(list(seasons))).height)
        return res


# ---------------------------------------------------------------- off the field (reported only)
def off_table(world: dict, field: Field) -> pl.DataFrame:
    """Receivers' next-season on-off: passing with him on the field less without him, in the
    games he played."""
    sn = world["snaps"].filter(c("position").is_in(REC))
    db = world["dropbacks"].select("game_id", "play_id", "team", "season", "epa", "yards")
    games = sn.select("gsis_id", "game_id", "team", "season").unique()
    all_ = games.join(db, on=["game_id", "team", "season"]).group_by("gsis_id", "season").agg(n=pl.len(), e=c("epa").sum(), y=c("yards").sum())
    on = sn.join(db, on=["game_id", "play_id", "team", "season"]).group_by("gsis_id", "season").agg(n_on=pl.len(), e_on=c("epa").sum(), y_on=c("yards").sum())
    j = on.join(all_, on=KEYS).with_columns(n_off=c("n") - c("n_on")).filter((c("n_off") >= 50) & (c("n_on") >= 100))
    j = j.with_columns(
        y_pts=c("e_on") / c("n_on") - (c("e") - c("e_on")) / c("n_off"),
        y_yds=c("y_on") / c("n_on") - (c("y") - c("y_on")) / c("n_off"),
        w=1 / (1 / c("n_on") + 1 / c("n_off")))  # fmt: skip
    keys = field.pairs.drop("y_pts", "y_yds")
    return keys.join(j.select("gsis_id", season=c("season") - 1, y_pts="y_pts", y_yds="y_yds", w="w"), on=KEYS).sort("t", "gsis_id")


def off(world: dict, field: Field, stack, this, seasons) -> dict:
    d, names = attach(off_table(world, field), [*stack, this], field.pos)
    opp = [n for g in names[:-1] for n in g]
    run = walk(d, [*BASE, *opp], names[-1], ["y_pts", "y_yds"], "w", seasons)
    return score(d, run, names[-1], 1, "gsis_id")
