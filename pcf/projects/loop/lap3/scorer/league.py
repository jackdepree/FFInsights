"""Judge 1, the made-up leagues. Real 2016-2024 lineups and situations, made-up skill.

- **v** (the existing one, WAR's league V, `projects/war/explore/seventh_look.py`): one talent per
  player, 0.1 EPA a play per sd for a passer (kept 0.7 a season) and 0.06 for a target (kept
  0.95). Here each made-up play is a real target drawn from the same season and situation,
  tilted toward better or worse ones, so its yards, catch and air yards agree with its EPA.
- **stages**: separate skill in earning throws, catching and yards after, the passer's ball
  placement, and a team-season effect on top that belongs to no player.

The truth is returned beside the data and is never shown to a try."""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor

import core

c = pl.col
KEYS = core.KEYS
FIRST, SEASONS = 2016, 9  # the span `_ar1` and `_truth_rows` cover unless told otherwise
BASE_SHARE = {"WR": 1.0, "TE": 0.8, "RB": 0.6, "QB": 0.02}
OUTCOMES = ["complete", "interception", "yards", "air_yards", "yac", "first_down", "epa", "pcf_cp", "pcf_xyac",
            "pass_location", "pass_length", "epa_over_sit", "voe_outcome", "catchable", "contested", "dropped", "created_catch"]  # fmt: skip
EARN, PLACE, CATCH, YAC_YARDS, TEAM = 0.5, 0.5, 0.5, 1.5, 0.15
TRUTH = {"v": {"rec": "rec", "qb": "qb"}, "stages": {"rec": "composite", "qb": "place"}}  # the column that is each job's truth


def _ar1(rng: np.random.Generator, n: int, rho, seasons: int = SEASONS) -> np.ndarray:
    t = np.zeros((n, seasons))
    t[:, 0] = rng.standard_normal(n)
    for s in range(1, seasons):
        t[:, s] = rho * t[:, s - 1] + np.sqrt(1 - rho**2) * rng.standard_normal(n)
    return t


def _ids(*series: pl.Series) -> tuple[list[str], dict[str, int]]:
    ids = pl.concat(series).drop_nulls().unique().sort().to_list()
    return ids, {p: k for k, p in enumerate(ids)}


def _codes(s: pl.Series, ix: dict) -> np.ndarray:
    return np.array([ix[x] for x in s.to_list()], dtype=np.int64)


def _retarget(targets: pl.DataFrame, snaps: pl.DataFrame) -> pl.DataFrame:
    hit = targets.select("game_id", "play_id", gsis_id="receiver_id", hit=pl.lit(1))
    cols = snaps.columns
    return snaps.drop("targeted").join(hit, on=["game_id", "play_id", "gsis_id"], how="left").with_columns(targeted=c("hit").fill_null(0).cast(snaps["targeted"].dtype)).select(cols)


# ---------------------------------------------------------------- league V
def league_v(world: dict, seed: int) -> dict:
    rng = np.random.default_rng(1000 + seed)
    t = world["targets"].sort("season", "game_id", "play_id")
    ids, ix = _ids(t["passer_id"], t["receiver_id"])
    season = t["season"].to_numpy() - 2016
    qb, rec = _codes(t["passer_id"], ix), _codes(t["receiver_id"], ix)
    tq, tr = _ar1(rng, len(ids), 0.7), _ar1(rng, len(ids), 0.95)
    sig = 0.1 * tq[qb, season] + 0.06 * tr[rec, season]
    # draw each play from real ones of the same season, down and distance, tilted by the talent
    togo = np.digitize(t["ydstogo"].fill_null(10).to_numpy(), [3, 7, 11])
    bucket = season * 100 + t["down"].fill_null(1).to_numpy().astype(int) * 10 + togo
    epa = t["epa"].fill_null(0).to_numpy()
    u = rng.random(t.height)
    pick = np.arange(t.height)
    for b in np.unique(bucket):
        pool = np.flatnonzero(bucket == b)
        theta = sig[pool] / max(epa[pool].var(), 0.5)
        grid = np.linspace(theta.min(), theta.max(), 60) if len(pool) > 1 else theta
        level = np.abs(theta[:, None] - grid[None, :]).argmin(1)
        for k in np.unique(level):
            w = np.exp(grid[k] * epa[pool])
            cdf = np.cumsum(w) / w.sum()
            m = pool[level == k]
            pick[m] = pool[np.minimum(np.searchsorted(cdf, u[m]), len(pool) - 1)]
    drawn = t.select(OUTCOMES)[pick]
    made = t.with_columns(drawn.get_columns())
    truth = _truth_rows(ids, ["rec", "qb"], [tr, tq])
    return _world(world, made, truth, TRUTH["v"])


def _truth_rows(ids: list[str], names: list[str], mats: list[np.ndarray], first: int = FIRST) -> pl.DataFrame:
    n, span = len(ids), mats[0].shape[1]
    out = {"gsis_id": np.repeat(ids, span), "season": np.tile(np.arange(first, first + span, dtype=np.int32), n)}
    for name, m in zip(names, mats, strict=True):
        out[name] = m.ravel()
    return pl.DataFrame(out)


# ---------------------------------------------------------------- the league with stages
def _rates(t: pl.DataFrame) -> dict:
    """League rates by air-yards bucket, from the real targets."""
    air = np.clip(t["air_yards"].fill_null(5).to_numpy(), -10, 60)
    b = np.digitize(air, [0, 5, 10, 15, 20, 30])
    catchable = t["catchable"].cast(pl.Float64).to_numpy()
    comp = t["complete"].cast(pl.Float64).to_numpy()
    yac = t["yac"].cast(pl.Float64).to_numpy()
    out = {"catchable": np.zeros(7), "catch": np.zeros(7), "int": np.zeros(7), "yac": []}
    inter = t["interception"].cast(pl.Float64).fill_null(0).to_numpy()
    for k in range(7):
        m = b == k
        known = m & np.isfinite(catchable)
        out["catchable"][k] = catchable[known].mean() if known.any() else comp[m].mean() + 0.1
        out["catch"][k] = comp[known & (catchable == 1)].mean() if known.any() else min(0.95, comp[m].mean() + 0.1)
        out["int"][k] = inter[m & (comp == 0)].mean()
        y = yac[m & (comp == 1)]
        out["yac"].append(y[np.isfinite(y)])
    return out


def _epa_model(t: pl.DataFrame):
    cols = ["complete", "interception", "air_yards", "yards", "down", "ydstogo", "yardline_100"]
    X = t.select([c(x).cast(pl.Float64) for x in cols]).to_numpy()
    y = t["epa"].to_numpy().astype(float)
    ok = np.isfinite(y)
    m = HistGradientBoostingRegressor(max_iter=80, learning_rate=0.15, min_samples_leaf=50, random_state=0).fit(X[ok], y[ok])
    return m, float(np.std(y[ok] - m.predict(X[ok])))


def _logit(p):
    p = np.clip(p, 0.02, 0.98)
    return np.log(p / (1 - p))


def _inv(x):
    return 1 / (1 + np.exp(-x))


def league_stages(world: dict, seed: int, skill: float = 1.0, team: float = TEAM) -> dict:
    """`skill=0` switches every player's skill off and leaves the team effect: the world in
    which no credit should pass."""
    rng = np.random.default_rng(2000 + seed)
    t = world["targets"].sort("season", "game_id", "play_id")
    sn = world["snaps"]
    ids, ix = _ids(t["passer_id"], sn["gsis_id"], t["receiver_id"])
    n = len(ids)
    first = int(t["season"].min())
    span = int(t["season"].max()) - first + 1
    earn, catch, yac_t = (_ar1(rng, n, 0.95, span) for _ in range(3))
    place = _ar1(rng, n, 0.7, span)
    teams, tix = _ids(t["team"])
    scheme = _ar1(rng, len(teams), 0.6, span)
    season = t["season"].to_numpy() - first
    tm = _codes(t["team"], tix)
    team_fx = team * scheme[tm, season]

    # who the ball goes to: the on-field skill players, weighted by position and earning skill
    on = sn.select("game_id", "play_id", "gsis_id", "position")
    idx = t.select("game_id", "play_id").with_row_index("row")
    on = on.join(idx, on=["game_id", "play_id"]).sort("row", "gsis_id")
    row = on["row"].to_numpy()
    who = _codes(on["gsis_id"], ix)
    base = on["position"].replace_strict(BASE_SHARE, default=0.02, return_dtype=pl.Float64).to_numpy()
    w = base * np.exp(EARN * skill * earn[who, season[row]])
    gumbel = np.log(w) - np.log(-np.log(rng.random(len(w))))
    best = pl.DataFrame({"row": row, "g": gumbel, "who": who}).sort(["row", "g"]).group_by("row", maintain_order=True).agg(c("who").last())
    rec = _codes(t["receiver_id"], ix)
    rec[best["row"].to_numpy()] = best["who"].to_numpy()
    qb = _codes(t["passer_id"], ix)

    R = _rates(world["targets"])
    air = np.clip(t["air_yards"].fill_null(5).to_numpy().astype(float), -10, 60)
    ab = np.digitize(air, [0, 5, 10, 15, 20, 30])
    contested = rng.random(t.height) < 0.12
    catchable = rng.random(t.height) < _inv(_logit(R["catchable"][ab]) + PLACE * skill * place[qb, season] + team_fx)
    p_catch = _inv(_logit(R["catch"][ab]) + CATCH * skill * catch[rec, season] - 1.0 * contested + 0.12)
    complete = catchable & (rng.random(t.height) < p_catch)
    interception = ~complete & (rng.random(t.height) < R["int"][ab])
    draw = np.zeros(t.height)
    mean_yac = np.zeros(7)
    for k in range(7):
        m = ab == k
        draw[m] = rng.choice(R["yac"][k], int(m.sum()))
        mean_yac[k] = R["yac"][k].mean()
    yard = t["yardline_100"].fill_null(50).to_numpy().astype(float)
    gained_after = np.clip(draw + YAC_YARDS * (skill * yac_t[rec, season] + scheme[tm, season] * team * 3.3), -10, None)
    yards = np.where(complete, np.minimum(np.round(air + gained_after), yard), 0.0)
    model, noise = _epa_model(world["targets"])
    X = np.column_stack([complete, interception, air, yards, t["down"].fill_null(1).to_numpy(), t["ydstogo"].fill_null(10).to_numpy(), yard]).astype(float)
    epa = model.predict(X) + noise * rng.standard_normal(t.height)

    made = t.with_columns(
        receiver_id=pl.Series(np.array(ids)[rec]),
        complete=pl.Series(complete).cast(t["complete"].dtype),
        interception=pl.Series(interception).cast(t["interception"].dtype),
        yards=pl.Series(yards).cast(t["yards"].dtype),
        air_yards=pl.Series(air).cast(t["air_yards"].dtype),
        yac=pl.Series(np.where(complete, yards - air, np.nan)).fill_nan(None).cast(t["yac"].dtype),
        first_down=pl.Series(complete & (yards >= t["ydstogo"].fill_null(10).to_numpy())).cast(t["first_down"].dtype),
        epa=pl.Series(epa),
        pcf_cp=pl.Series(np.clip(R["catchable"][ab] * R["catch"][ab], 0, 1)),
        pcf_xyac=pl.Series(mean_yac[ab]),
        catchable=pl.Series(catchable).cast(t["catchable"].dtype),
        contested=pl.Series(contested).cast(t["contested"].dtype),
        dropped=pl.Series(catchable & ~complete).cast(t["dropped"].dtype),
        created_catch=pl.Series(complete & contested).cast(t["created_catch"].dtype),
    )  # fmt: skip
    sit = made.group_by("season", "down").agg(sit=c("epa").mean())
    made = made.join(sit, on=["season", "down"], how="left", maintain_order="left").with_columns(epa_over_sit=c("epa") - c("sit"), voe_outcome=c("epa") - c("sit")).drop("sit")
    made = _new_player_columns(made, world)
    total = _value_truth(model, R, earn, catch, yac_t, world, ids, skill)
    truth = _truth_rows(ids, ["earn", "catch", "yac", "composite", "place"], [earn, catch, yac_t, total, place], first)
    return _world(world, made, truth, TRUTH["stages"])


def _new_player_columns(made: pl.DataFrame, world: dict) -> pl.DataFrame:
    """The receiver changed, so his position and measurables change with him."""
    have = [x for x in made.columns if x.startswith("rec_")]
    p = world["players"]
    src = {"rec_position": "position", "rec_height": "height", "rec_weight": "weight", "rec_forty": "forty", "rec_draft_slot": "draft_slot"}
    k = p.select(receiver_id="gsis_id", **{x: src[x] for x in have}).unique("receiver_id", keep="first")
    return made.drop(have).join(k, on="receiver_id", how="left", maintain_order="left").select(made.columns)


def _value_truth(model, R, earn, catch, yac_t, world, ids, skill) -> np.ndarray:
    """A receiver's true points per passing snap over a replacement (catch and yards-after skill
    1 sd below average), at his share of the throws: players x seasons."""
    rng = np.random.default_rng(7)
    t = world["targets"]
    s = t.sample(4000, seed=7)
    air = np.clip(s["air_yards"].fill_null(5).to_numpy().astype(float), -10, 60)
    ab = np.digitize(air, [0, 5, 10, 15, 20, 30])
    yard = s["yardline_100"].fill_null(50).to_numpy().astype(float)
    down, togo = s["down"].fill_null(1).to_numpy(), s["ydstogo"].fill_null(10).to_numpy()
    u = rng.random(s.height)
    draw = np.zeros(s.height)
    for k in range(7):
        m = ab == k
        draw[m] = rng.choice(R["yac"][k], int(m.sum()))
    grid = np.linspace(-3, 3, 13)
    E = np.zeros((13, 13))
    for i, ct in enumerate(grid):
        comp = u < R["catchable"][ab] * _inv(_logit(R["catch"][ab]) + CATCH * ct)
        for j, ya in enumerate(grid):
            yds = np.where(comp, np.minimum(np.round(air + np.clip(draw + YAC_YARDS * ya, -10, None)), yard), 0.0)
            E[i, j] = model.predict(np.column_stack([comp, np.zeros(s.height), air, yds, down, togo, yard]).astype(float)).mean()
    ci_ = np.clip(np.round((skill * catch + 3) / 0.5), 0, 12).astype(int)
    yi = np.clip(np.round((skill * yac_t + 3) / 0.5), 0, 12).astype(int)
    repl = E[4, 4]  # -1 sd on both
    share = np.exp(EARN * skill * earn)
    return share / (share.mean() * 4.2) * (E[ci_, yi] - repl)


def _world(world: dict, made: pl.DataFrame, truth: pl.DataFrame, names: dict) -> dict:
    db = made.select("game_id", "play_id", "season", "week", "team", qb="passer_id", epa="epa", yards="yards")
    db = db.cast({x: world["dropbacks"][x].dtype for x in db.columns})
    return {"targets": made, "snaps": _retarget(made, world["snaps"]), "players": world["players"],
            "dropbacks": db, "depth": world["depth"], "truth": truth, "truth_names": names}  # fmt: skip


def make(world: dict, version: str, seed: int) -> dict:
    """A league, cached on disk by the data's hash."""
    d = paths.HOME / "leagues" / f"{world['hash']}_{core.sha_of(paths.HERE / 'league.py')}_{version}_{seed}"
    if not (d / "truth.parquet").exists():
        L = league_v(world, seed) if version == "v" else league_stages(world, seed)
        d.mkdir(parents=True, exist_ok=True)
        for x in ("targets", "snaps", "dropbacks", "truth"):
            tmp = d / f"{x}.tmp"
            L[x].write_parquet(tmp)
            tmp.replace(d / f"{x}.parquet")
    out = {x: pl.read_parquet(d / f"{x}.parquet") for x in ("targets", "snaps", "dropbacks", "truth")}
    out.update(players=world["players"], depth=world["depth"], truth_names=TRUTH[version])
    return out


# ---------------------------------------------------------------- the match with the truth
def match(L: dict, credit: pl.DataFrame, last: int, draws: int = 500) -> dict:
    """r of credit with the true skill, within season, for receivers (150+ passing snaps) and
    passers (100+ throws), beside plain points a target and a passing snap."""
    sn = L["snaps"].filter(c("position").is_in(core.RECEIVERS) & (c("season") <= last))
    rec = sn.group_by("gsis_id", "season").agg(n=pl.len()).filter(c("n") >= 150)
    pts = L["targets"].group_by(gsis_id=c("receiver_id"), season=c("season")).agg(pt=c("epa").mean(), tot=c("epa").sum())
    rec = rec.join(pts, on=KEYS, how="left").with_columns(per_target=c("pt").fill_null(0), per_snap=c("tot").fill_null(0) / c("n"))
    qb = L["targets"].filter(c("season") <= last).group_by(gsis_id=c("passer_id"), season=c("season")).agg(n=pl.len(), per_target=c("epa").mean()).filter(c("n") >= 100)
    qb = qb.with_columns(per_snap=c("per_target"))
    out = {}
    stages = [x for x in L["truth"].columns if x in ("earn", "catch", "yac", "composite", "rec", "place", "qb")]
    for job, frame in (("receivers", rec), ("quarterbacks", qb)):
        name = L["truth_names"]["rec" if job == "receivers" else "qb"]
        j = frame.join(L["truth"], on=KEYS).join(credit, on=KEYS, how="left")
        cols = ["value", *[x for x in credit.columns if x.startswith("stage_")]]
        show = [name] + ([x for x in stages if x in ("earn", "catch", "yac")] if job == "receivers" else [])
        j = j.select("gsis_id", "season", "per_target", "per_snap", *[c(x).alias(f"cr:{x}") for x in cols], *[c(x).alias(f"tr:{x}") for x in dict.fromkeys(show)])
        j = j.with_columns([c(f"cr:{x}").fill_null(c(f"cr:{x}").median().over("season")).fill_null(0) for x in cols])
        demean = [x for x in j.columns if x not in KEYS]
        j = j.with_columns([(c(x) - c(x).mean().over("season")).alias(x) for x in demean]).sort(*KEYS)
        u, inv = np.unique(j["gsis_id"].to_numpy().astype(str), return_inverse=True)
        W = np.random.default_rng(core.SEED).multinomial(len(u), np.full(len(u), 1 / len(u)), size=draws)[:, inv].astype(float)

        def corr(x, y, W=W):
            x, y = j[x].to_numpy(), j[y].to_numpy()
            r = float(np.corrcoef(x, y)[0, 1]) if x.std() > 0 else 0.0
            n = W.sum(1)
            mx, my = W @ x / n, W @ y / n
            cov = W @ (x * y) / n - mx * my
            vx, vy = W @ (x * x) / n - mx**2, W @ (y * y) / n - my**2
            return r, cov / np.sqrt(np.maximum(vx * vy, 1e-18))

        res = {"n": j.height, "truth": name}
        for x in dict.fromkeys(show):
            r, bs = corr("cr:value", f"tr:{x}")
            plain = {p: corr(p, f"tr:{x}") for p in ("per_target", "per_snap")}
            res[x] = {"try": [r, *np.quantile(bs, [0.05, 0.95]).tolist()], "per_target": plain["per_target"][0], "per_snap": plain["per_snap"][0],
                      "try_less_per_target": [r - plain["per_target"][0], *np.quantile(bs - plain["per_target"][1], [0.05, 0.95]).tolist()]}  # fmt: skip
        for x in cols[1:]:
            res[x] = {t: corr(f"cr:{x}", f"tr:{t}")[0] for t in dict.fromkeys(show)}
        out[job] = res
    return out


def judge1(try_path, world: dict, last: int, seeds: int = 2) -> dict:
    """Runs a try once on each made-up league (only seasons through `last`) and matches it to
    the truth; seeds are averaged."""
    out = {}
    for version in ("v", "stages"):
        runs = []
        for seed in range(seeds):
            L = make(world, version, seed)
            credit = core.tidy(core.load_try(try_path).credit(core.view(L, last)), last)
            runs.append(match(L, credit, last))
        out[version] = {job: _mean([r[job] for r in runs]) for job in runs[0]}
    return out


def _mean(items: list):
    a = items[0]
    if isinstance(a, dict):
        return {k: _mean([x[k] for x in items]) for k in a}
    if isinstance(a, list):
        return [_mean([x[i] for x in items]) for i in range(len(a))]
    if isinstance(a, str):
        return a
    return float(np.mean(items))
