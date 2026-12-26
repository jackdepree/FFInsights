"""qb-talent's walk-forward history in the standard schema (rule e; decision 0061, calls 34-38),
and its MLflow attempt. Each variant is `outputs/qb-talent/<variant>/<run_id>/history.parquet`:

- `talent` (in season, per QB game, keys `game_id`, `gsis_id`): `talent_epa_per_dropback`, his
  true talent before the game (rung 2's QB part: his pooled rate times the fitted weight, over the
  league average), q10-q90 from its posterior spread; `next_game_epa_per_dropback`, the shipped
  in-season forecast (rung 2: his part plus the opponent's; v2 adds the walk-forward backup-start
  offset when he starts a backup start, decision 0061, call 44), q10-q90 adding the game's noise at
  his expected dropbacks; `next_game_epa_per_dropback_rung2`, the same without the offset (v1's
  shipped forecast, a reading kept for the yardstick's passing board, call 45); `rest_epa_per_dropback`, rung 2 fit to the rest of the season, q10-q90
  at his expected dropbacks over the team's games left.
- `rating` (in season, per QB game): `rating_qb` and `rating_opponent_defense`, the rating's
  pre-game means with their 80% ranges (a reading: the rating ties on the next game and doesn't
  ship; it is saved for I54 and I68, which read its season-end values).
- `value` (in season, per team game, keys `game_id`, `team`; `gsis_id` the starter):
  `value_points_game`, the starter's value in points against a replacement, his passing part
  (`pass_value`) and running part (`run_value`), the replacement levels (`repl`, `repl_runs`), the
  premium a designed run, the usual starter's value (`usual_value`) and the difference;
  `value_points_rest_of_season`, the game value times the team's games left (as if he starts them
  all; at week 1 it is his season value).
- `next_season` (retrospective, per QB season with 100+ dropbacks, keys `gsis_id`, `season` the
  target season, with `input_season`): rung 1, his pulled EPA per dropback times the second
  pull's slope, over the league average, q10-q90 from his talent's spread, the drift and next
  season's noise at this season's dropbacks. Input season 2024's rows are the 2025 priors, made
  from 2024 and earlier (the vault's outcomes are never read).
- `traits` (retrospective, per QB season): `designed_runs_per_game` (and the run part of his
  value through the premium, `run_value_per_game`), `style_ability` (2016 on, the IRT ability
  with its spread) and `interception_rate`, which carries `card = "luck"`: the CEO's product rule,
  his interceptions stay in his rate but are shown as luck, not as his skill.
- `map` (retrospective, per stat and floor, a description): each stat's stayers' r, movers' r,
  share kept and its shares of game EPA and CPOE, with its corner and `card` (his, luck, teammates,
  defense); q10 = q50 = q90 = the reading, its 90% interval in `lo90` and `hi90`.

**Known at** (`as_of`): an in-season row at its kickoff; a retrospective row on 1 March after its
input season. `train_end`: the last play known in the seasons the weights were fit on (in season:
the seasons before the row's; retrospective: through its input season).
"""

# ruff: noqa: E501
from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.contract import UTC_TIME, check_output
from pcf.experts.qb_talent import common as K
from pcf.experts.qb_talent import data as D
from pcf.experts.qb_talent import inseason as I
from pcf.experts.qb_talent import value as V

c = pl.col
MODEL, VERSION = "qb-talent", "v3"  # v2: the CEO's spot-check (calls 43-44); v3: the offset in two bins (I247)
STD = ["as_of", "quantity", "mean", "q10", "q50", "q90", "model", "model_version", "run_id", "train_end", "cadence"]
# the CEO's product rule and the map's corners, as the card shows them
LUCK = {"interception", "int_not_worthy", "fumble_lost"}
CARD = {"his and matters": "his", "his but small": "his", "matters but not his": "not his", "neither": "neither"}


def _season_end() -> dict[int, datetime]:
    """The last play known in each season, cumulative (train_end for fits through that season)."""
    g = D.qb_games().group_by("season").agg(k=c("known_at").max()).sort("season")
    return dict(zip(g["season"].to_list(), g["k"].cum_max().to_list(), strict=True))


def _stamp(df: pl.DataFrame, run_id: str, cadence: str, through: pl.Expr, as_of: pl.Expr) -> pl.DataFrame:
    ends = _season_end()
    return df.with_columns(
        as_of=as_of.cast(UTC_TIME), train_end=through.replace_strict(ends, default=None, return_dtype=UTC_TIME),
        model=pl.lit(MODEL), model_version=pl.lit(VERSION), run_id=pl.lit(run_id), cadence=pl.lit(cadence),
        q50=c("mean"),
    )  # fmt: skip


def _amount(df: pl.DataFrame, quantity: str, mean, sd) -> pl.DataFrame:
    return df.with_columns(quantity=pl.lit(quantity), mean=mean).with_columns(
        q10=c("mean") - K.Z80 * sd, q90=c("mean") + K.Z80 * sd)


def talent_and_rating(o: dict, run_id: str) -> tuple[pl.DataFrame, pl.DataFrame, dict]:
    g = D.qb_games()
    s = D.qb_seasons(g)
    fr = o["frame"]
    co = V.coefs_r2(o, fr)
    pull = K.Pull(g, s, "epa_x", "db", K.FLOOR)
    rt = V.rate_at(fr.select("season", "id", "kickoff"), V.qb_clock(g, s), s, co, pull)
    rr = I.rating_range(fr, o["next"], o["sig2"])
    nexp = rr["nexp"]
    # the team's games left, this one included (from the schedule, known before the season)
    tg = D.load("team_games").select("season", "game_id", c("team").alias("posteam"), "kickoff")
    left = tg.with_columns(left=pl.int_range(pl.len(), 0, -1).over("season", "posteam", order_by="kickoff")).select("game_id", "posteam", "left")
    base = fr.select("game_id", c("id").alias("gsis_id"), "season", "week", "posteam", "defteam", "kickoff",
                     "pre_q", "var_q", "pre_d", "var_d").with_columns(
        rate=rt["rate"], rate_sd=rt["rate_sd"], nexp=pl.Series(nexp), r2=o["next"]["r2"], r2_rest=o["rest"]["r2"],
    ).join(left, on=["game_id", "posteam"], how="left").with_columns(c("left").fill_null(1))  # fmt: skip
    # v2: the backup-start offset (value.py writes it per team-game, known before kickoff)
    bko = pl.read_parquet(D.cache_dir() / "values.parquet").select("game_id", c("team").alias("posteam"), "qb_id", "bk_off")
    base = base.join(bko, on=["game_id", "posteam"], how="left").with_columns(r2_v1=c("r2")).with_columns(
        r2=c("r2") + pl.when(c("gsis_id") == c("qb_id")).then(c("bk_off")).otherwise(0.0).fill_null(0.0))
    sig2 = o["sig2"]
    parts = [
        _amount(base, "talent_epa_per_dropback", c("rate"), c("rate_sd")),
        _amount(base, "next_game_epa_per_dropback", c("r2"), (c("rate_sd") ** 2 + sig2 / c("nexp")).sqrt()),
        _amount(base, "rest_epa_per_dropback", c("r2_rest"), (c("rate_sd") ** 2 + sig2 / (c("nexp") * c("left"))).sqrt()),
        # a reading: v1's rung 2 without the offset (the yardstick's passing board reads it better, call 45)
        _amount(base, "next_game_epa_per_dropback_rung2", c("r2_v1"), (c("rate_sd") ** 2 + sig2 / c("nexp")).sqrt()),
    ]
    keep = ["game_id", "gsis_id", "season", "week", "posteam", "defteam"]
    tal = pl.concat([p.select(*keep, "quantity", "mean", "q10", "q90") for p in parts]).filter(c("mean").is_finite(), c("q10").is_finite(), c("season") > D.FIRST)
    tal = _stamp(tal.join(base.select("game_id", "gsis_id", "kickoff"), on=["game_id", "gsis_id"]), run_id, "in_season",
                 c("season") - 1, c("kickoff")).select(*keep, *STD)  # fmt: skip
    rat = pl.concat([
        _amount(base, "rating_qb", c("pre_q"), c("var_q").sqrt()),
        _amount(base, "rating_opponent_defense", c("pre_d"), c("var_d").sqrt()),
    ]).select(*keep, "kickoff", "quantity", "mean", "q10", "q90").filter(c("season") > D.FIRST)  # fmt: skip
    rat = _stamp(rat, run_id, "in_season", c("season") - 1, c("kickoff")).select(*keep, *STD)
    # the ranges' coverage on the test seasons (the next game and the rest, scored rows only)
    x, xr = o["next"], o["rest"]
    cov = {}
    b = base.with_columns(y=pl.Series(x["y"]), sc=pl.Series(x["scored"]), yr=pl.Series(xr["y"]), scr=pl.Series(xr["scored"]))
    for q, yc, sc in (("next_game_epa_per_dropback", "y", "sc"), ("rest_epa_per_dropback", "yr", "scr")):
        t = tal.filter(c("quantity") == q, c("season").is_in(K.TEST)).join(b.select("game_id", "gsis_id", yc, sc), on=["game_id", "gsis_id"])
        t = t.filter(c(sc), c(yc).is_finite())
        cov[q] = float(((c(yc) >= c("q10")) & (c(yc) <= c("q90"))).mean().pipe(lambda e: t.select(e)).item())
    return tal, rat, cov


def value_rows(run_id: str) -> pl.DataFrame:
    p = D.cache_dir() / "values.parquet"
    v = pl.read_parquet(p) if p.exists() else V.values()["team_games"]
    tg = D.load("team_games").select("game_id", "team", "kickoff")
    left = tg.with_columns(left=pl.int_range(pl.len(), 0, -1).over(pl.col("game_id").str.slice(0, 4), "team", order_by="kickoff")).select("game_id", "team", "left")
    v = v.filter(c("value").is_finite(), c("value_q10").is_finite(), c("value_q90").is_finite()).join(left, on=["game_id", "team"], how="left")
    extra = ["pass_value", "run_value", "repl", "repl_v1", "bk_off", "repl_runs", "premium", "exp_db", "backup", "usual"]
    keep = ["game_id", "team", "season", "week", c("qb_id").alias("gsis_id")]
    lo, hi = pl.min_horizontal("value_q10", "value_q90"), pl.max_horizontal("value_q10", "value_q90")
    game = v.select(*keep, *extra, usual_value=c("us_value"), quantity=pl.lit("value_points_game"), mean=c("value"), q10=lo, q90=hi, kickoff=c("kickoff"))
    rest = v.select(*keep, *extra, usual_value=c("us_value") * c("left"), quantity=pl.lit("value_points_rest_of_season"),
                    mean=c("value") * c("left"), q10=lo * c("left"), q90=hi * c("left"), kickoff=c("kickoff"))  # fmt: skip
    out = pl.concat([game, rest]).with_columns(q10=pl.min_horizontal("q10", "mean"), q90=pl.max_horizontal("q90", "mean"))
    out = _stamp(out, run_id, "in_season", c("season") - 1, c("kickoff"))
    return out.select("game_id", "team", "season", "week", "gsis_id", *STD, *extra, "usual_value")


def next_season_rows(run_id: str) -> tuple[pl.DataFrame, dict]:
    """Rung 1 for every QB season with 100+ dropbacks: the slope fit on the 200-floor pairs whose
    target is before the row's target, and the range's drift from those pairs' misses."""
    from pcf.experts.qb_talent import nextseason as N

    g = D.qb_games()
    s = D.qb_seasons(g)
    pull = K.Pull(g, s, "epa_x", "db", K.FLOOR)
    p = N.pairs(s, pull, K.FLOOR)
    y, w, tgt = p["y"].to_numpy(), p["w"].to_numpy().astype(float), p["target"].to_numpy()
    coefs = K.walk_coefs(p["m1"].to_numpy(), y, w, tgt)
    f = K.walk_ols(p["m1"].to_numpy(), y, w, tgt)
    n_a, k_a = p["n_a"].to_numpy().astype(float), p["k"].to_numpy()
    s2a = np.array([pull.sigma2(int(t)) for t in p["season"]])
    ba = np.array([coefs.get(int(t), [np.nan])[0] for t in tgt])
    resid2 = (y - f) ** 2 - ba**2 * s2a / (n_a + k_a) - s2a / w
    targets = sorted(set(int(t) for t in tgt) | {D.LAST + 1})
    drift = {}
    for T in targets:
        tr = (tgt < T) & np.isfinite(resid2) & np.isfinite(f)
        drift[T] = max(float(np.mean(resid2[tr])), 0.0) if tr.sum() >= K.MIN_FIT else np.nan
    # the slope for target T is the fit on pairs with targets before T (2025's: every pair)
    from pcf.validation import stabilize as st

    if D.LAST + 1 not in coefs:
        ok = np.isfinite(y)
        coefs[D.LAST + 1] = st.wls(p["m1"].to_numpy()[ok].reshape(-1, 1), y[ok], w[ok])
    r = s.filter(c("db") >= K.FLOOR2).select("season", "id", "db", "epa_x", "team")
    sea = r["season"].to_numpy()
    k = np.array([pull.k(int(t)) for t in sea])
    mu = np.array([pull.mu_of(int(t)) for t in sea])
    s2 = np.array([pull.sigma2(int(t)) for t in sea])
    n = r["db"].to_numpy().astype(float)
    m1 = n / (n + k) * (r["epa_x"].to_numpy() / n - mu)
    b = np.array([coefs.get(int(t) + 1, [np.nan])[0] for t in sea])
    dr = np.array([drift.get(int(t) + 1, np.nan) for t in sea])
    sd = np.sqrt(b**2 * s2 / (n + k) + dr + s2 / n)
    out = r.select(c("id").alias("gsis_id"), (c("season") + 1).alias("season"), c("season").alias("input_season"), "team",
                   n_dropbacks=c("db")).with_columns(quantity=pl.lit("epa_per_dropback_next_season"), mean=b * m1).with_columns(
        q10=c("mean") - K.Z80 * pl.Series(sd), q90=c("mean") + K.Z80 * pl.Series(sd))  # fmt: skip
    out = out.filter(c("mean").is_finite(), c("q10").is_finite())
    out = _stamp(out, run_id, "retrospective", c("input_season"), pl.datetime(c("input_season") + 1, 3, 1, time_zone="UTC"))
    out = out.select("gsis_id", "season", "input_season", "team", "n_dropbacks", *STD)
    # coverage where the target is known (test seasons, 200+ both seasons)
    j = out.join(p.select(c("id").alias("gsis_id"), c("target").alias("season"), "y"), on=["gsis_id", "season"], how="inner").filter(c("season").is_in(K.TEST))
    cov = float(j.select(((c("y") >= c("q10")) & (c("y") <= c("q90"))).mean()).item())
    return out, {"next_season_coverage": cov, "rows_2025_priors": int(out.filter(c("season") == D.LAST + 1).height)}


def traits_rows(run_id: str) -> pl.DataFrame:
    from pcf.experts.qb_talent import runs as Ru

    s = D.qb_seasons().filter(c("db") + c("run_n") > 0)
    games = pl.max_horizontal(c("n_games"), pl.lit(1))
    prem = Ru.premium()
    runs = s.select("season", "id", "run_n", g=games).with_columns(
        quantity=pl.lit("designed_runs_per_game"), mean=c("run_n") / c("g"),
        q10=((c("run_n") - K.Z80 * c("run_n").sqrt()) / c("g")).clip(0), q90=(c("run_n") + K.Z80 * c("run_n").sqrt()) / c("g"),
        card=pl.lit("his"),
    )  # fmt: skip
    pv = runs.with_columns(pr=c("season").replace_strict({int(k): v for k, v in prem.items()}, default=None).cast(pl.Float64)).filter(c("pr").is_not_null())
    pv = pv.with_columns(quantity=pl.lit("run_value_per_game"), mean=c("mean") * c("pr"), q10=c("q10") * c("pr"), q90=c("q90") * c("pr")).with_columns(
        q10=pl.min_horizontal("q10", "q90"), q90=pl.max_horizontal("q10", "q90"))
    ints = s.filter(c("att") > 0).select("season", "id", g=games, n=c("att"), x=c("interception")).with_columns(
        quantity=pl.lit("interception_rate"), mean=c("x") / c("n")).with_columns(
        q10=(c("mean") - K.Z80 * (c("mean") * (1 - c("mean")) / c("n")).sqrt()).clip(0),
        q90=c("mean") + K.Z80 * (c("mean") * (1 - c("mean")) / c("n")).sqrt(), card=pl.lit("luck"))  # fmt: skip
    parts = [runs, pv, ints]
    sp = D.cache_dir() / "style.parquet"
    if sp.exists():
        st_ = pl.read_parquet(sp).with_columns(quantity=pl.lit("style_ability"), mean=c("ability"),
                                                q10=c("ability") - K.Z80 * c("ability_sd"), q90=c("ability") + K.Z80 * c("ability_sd"), card=pl.lit("his"))  # fmt: skip
        parts.append(st_)
    cols = ["season", "id", "quantity", "mean", "q10", "q90", "card"]
    t = pl.concat([x.with_columns(card=pl.lit("his")) if "card" not in x.columns else x for x in parts], how="diagonal_relaxed").select(*cols)
    t = t.rename({"id": "gsis_id"}).with_columns(input_season=c("season"))
    t = _stamp(t, run_id, "retrospective", c("season"), pl.datetime(c("season") + 1, 3, 1, time_zone="UTC"))
    return t.select("gsis_id", "season", "input_season", "card", *STD)


def map_rows(run_id: str) -> pl.DataFrame:
    m = pl.read_parquet(D.cache_dir() / "map.parquet")
    card = pl.when(c("stat").is_in(list(LUCK))).then(pl.lit("luck")).when(c("group") == "teammates").then(pl.lit("teammates")).when(
        c("group") == "defense").then(pl.lit("defense")).otherwise(c("corner").replace_strict(CARD, default="neither"))  # fmt: skip
    rows = []
    for q, mean, lo, hi in (("stayers_r", "r_stay", "r_stay_lo", "r_stay_hi"), ("movers_r", "r_move", "r_move_lo", "r_move_hi"),
                            ("share_kept", "kept", "kept_lo", "kept_hi"), ("share_of_epa", "share_epa", None, None),
                            ("share_of_cpoe", "share_cpoe", None, None)):  # fmt: skip
        rows.append(m.select("stat", "group", "floor", "first", "corner", card=card, quantity=pl.lit(q), mean=c(mean),
                             lo90=c(lo) if lo else pl.lit(None, pl.Float64), hi90=c(hi) if hi else pl.lit(None, pl.Float64)))
    t = pl.concat(rows).filter(c("mean").is_finite()).with_columns(q10=c("mean"), q90=c("mean"), input_season=pl.lit(D.LAST))
    t = _stamp(t, run_id, "retrospective", c("input_season"), pl.datetime(c("input_season") + 1, 3, 1, time_zone="UTC"))
    return t.select("stat", "group", "floor", "first", "corner", "card", "lo90", "hi90", *STD)


def save(no_log: bool = False) -> dict:
    out = K.Report("history")
    out("# qb-talent's walk-forward history (the standard schema)", "", f"Started {datetime.now():%Y-%m-%d %H:%M} local.", "")
    o = I.run_all()

    def build(run_id: str) -> tuple[dict, dict]:
        tal, rat, cov = talent_and_rating(o, run_id)
        ns, nc = next_season_rows(run_id)
        tabs = {"talent": tal, "rating": rat, "value": value_rows(run_id), "next_season": ns,
                "traits": traits_rows(run_id), "map": map_rows(run_id)}  # fmt: skip
        check_output(tabs["talent"], ["game_id", "gsis_id"])
        check_output(tabs["rating"], ["game_id", "gsis_id"])
        check_output(tabs["value"], ["game_id", "team"])
        check_output(tabs["next_season"], ["gsis_id", "season"])
        check_output(tabs["traits"], ["gsis_id", "season"])
        check_output(tabs["map"], ["stat", "floor"])
        for k, v in tabs.items():
            out(f"- {k}: {v.height:,} rows; quantities {sorted(v['quantity'].unique().to_list())}; seasons "
                f"{v['season'].min() if 'season' in v.columns else '-'}-{v['season'].max() if 'season' in v.columns else '-'}")
        cov.update(nc)
        out("", "  80% ranges' coverage on the test seasons 2016-2024: " + "; ".join(f"{k} {v:.1%}" if isinstance(v, float) else f"{k} {v}" for k, v in cov.items()))
        return tabs, cov

    if no_log:
        tabs, cov = build("no-log")
        out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
        out.save()
        return tabs
    from pcf.core import tracking

    lk = K.report_dir() / "leakage.txt"
    passed = lk.exists() and "FAIL" not in lk.read_text(encoding="utf-8")
    train_end = D.qb_games()["known_at"].max()
    with tracking.attempt(D.ID, train_end=train_end, name="qb-talent v2",
                          params={"copies": K.COPIES, "test": "2016-2024", "earlier": "2010-2015", "vault": "closed",
                                  "next_season": "rung 1", "in_season": "rung 2 + backup-start offset", "replacement": "averaged backup starts"}) as run:  # fmt: skip
        run_id = run.info.run_id
        tabs, cov = build(run_id)
        for k, v in tabs.items():
            folder = get_config().zone("outputs") / D.ID / k / run_id
            folder.mkdir(parents=True, exist_ok=True)
            v.write_parquet(folder / "history.parquet")
        tracking.log_metrics({k: v for k, v in cov.items() if isinstance(v, float)})
        tracking.log_checks({"leakage": passed})
        for name in ("next_season", "in_season", "runs", "value", "map", "style", "downstream", "downstream_team", "leakage"):
            p = K.report_dir() / f"{name}.txt"
            if p.exists():
                tracking.log_text(p.read_text(encoding="utf-8"), f"{name}.txt")
        out("", f"run {run_id}; leakage passed: {passed}; saved {datetime.now(UTC):%Y-%m-%d %H:%M} UTC")
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    (K.report_dir() / "history_run.txt").write_text(run_id + "\n", encoding="utf-8")
    return tabs


def misses(run_id: str | None = None) -> pl.DataFrame:
    """Where the shipped next-game forecast misses (`pcf.validation.misses`, the fixed lenses and
    the flagged tags), 2016-2024, QB games with 15+ dropbacks. A diagnosis after the fact: the lens
    frame is never a model input. Saved beside the talent history as `misses.parquet`."""
    from pcf.data.gateway import TableSource
    from pcf.validation import misses as Ms

    run_id = run_id or (K.report_dir() / "history_run.txt").read_text(encoding="utf-8").strip()
    folder = get_config().zone("outputs") / D.ID / "talent" / run_id
    h = pl.read_parquet(folder / "history.parquet")
    g = D.qb_games().select("game_id", c("id").alias("gsis_id"), "db", y=c("epa_x") / c("db"))
    s = h.filter(c("quantity") == "next_game_epa_per_dropback", c("season").is_in(K.TEST)).join(
        g, on=["game_id", "gsis_id"]).filter(c("db") >= K.GAME_FLOOR)
    lf = Ms.lens_frame(TableSource(seasons=list(K.TEST)), list(K.TEST))
    r = Ms.report(s.select("gsis_id", "game_id", "y", "mean"), lf)
    f = r.frame(run_id)
    f.write_parquet(folder / "misses.parquet")
    out = K.Report("misses")
    out("# qb-talent: where the shipped next-game forecast misses (rung 2, 2016-2024, 15+ dropbacks)", "",
        f"rows {r.rows:,}; lens list {r.lens_list}; method {r.method}", "",
        "| Kind | Lens | When | Top group | Rows | Average miss (90%) |", "|---|---|---|---|---|---|")  # fmt: skip
    for x in f.iter_rows(named=True):
        out(f"| {x['kind']} | {x['lens']} | {x['when']} | {x['top_group']} | {x['top_rows']} | {x['avg_miss']:+.3f} ({x['lo']:+.3f} to {x['hi']:+.3f}) |")
    out.save()
    return f
