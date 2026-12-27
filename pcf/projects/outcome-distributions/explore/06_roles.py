"""Step 6, roles and combinations: H277, H281 with I1023, H282 with I1024, and I1028. The
pairings and combinations are the ones named in EXPLORATION.md before this was run."""

from __future__ import annotations

import sys
from collections.abc import Sequence

import numpy as np
import od
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor

c = pl.col
KEYS = od.KEYS
OFF = {"deep": "deep threat", "slot": "slot receiver", "outside": "outside receiver",
       "early": "early-down back", "passing": "passing-down back", "inline": "inline tight end",
       "block": "blocking tight end"}
DEF = {"rush": "pass rusher", "basedb": "base defensive back", "slotd": "slot defender",
       "boxlb": "box linebacker", "rund": "run defender"}
PAIRS = [("deep", "rush"), ("deep", "basedb"), ("slot", "slotd"), ("passing", "boxlb"),
         ("early", "rund"), ("inline", "boxlb")]
SKILL = c("position").is_in(["RB", "WR", "TE"])


def rows_for(d: pl.DataFrame, keep: pl.Expr) -> pl.DataFrame:
    return od.on_rows_keys().join(d.filter(keep).select(KEYS), on=KEYS, how="semi")


# ------------------------------------------------------------------ inputs known before kickoff
def role_labels() -> pl.DataFrame:
    """A player's role in a season = his label from the season before."""
    (path,) = od.Path(f"{od.os.environ['PCF_DATA_DIR']}/outputs/roles-archetypes").glob(
        "696a3f0b*/history.parquet")
    h = pl.read_parquet(path).sort("snaps", descending=True)
    h = h.unique(["gsis_id", "season", "side"], keep="first", maintain_order=True)
    return h.select("gsis_id", "side", "role", season=(c("season") + 1).cast(pl.Int32))


def schedule() -> pl.DataFrame:
    return od.table("team_game/schedule").select("game_id", "team", "season", "kickoff")


def defense_mix(labels: pl.DataFrame) -> pl.DataFrame:
    """Per team-game: share of the defense's snaps over its previous four games by role."""
    snaps = od.table("player_game/snaps").select(*KEYS, "season", "defense_snaps").filter(
        c("defense_snaps") > 0)
    ro = od.table("player_game/roster").select(*KEYS, "team")
    lab = labels.filter(c("side") == "defense").drop("side")
    s = snaps.join(ro, on=KEYS).join(lab, on=["gsis_id", "season"], how="left")
    s = s.group_by("game_id", "team").agg(
        all=c("defense_snaps").sum(),
        **{k: c("defense_snaps").filter(c("role") == v).sum() for k, v in DEF.items()})
    s = schedule().join(s, on=["game_id", "team"], how="left").sort("team", "kickoff")
    s = s.with_columns(c(k).shift(1).rolling_sum(4, min_samples=1).over("team").alias(k)
                       for k in ["all", *DEF])
    return s.select("game_id", "team", *[(c(k) / c("all")).alias(f"d_{k}") for k in DEF])


def this_season_shares() -> pl.DataFrame:
    """Snap, target and carry share so far this season (before the game)."""
    st = od.table("player_game/stats").select(*KEYS, "season", "targets", "carries")
    ro = od.table("player_game/roster").select(*KEYS, "team")
    snaps = od.table("player_game/snaps").select(*KEYS, "offense_pct")
    s = ro.join(st, on=KEYS, how="left").join(snaps, on=KEYS, how="left").join(
        schedule(), on=["game_id", "team"])
    s = s.with_columns(c("targets", "carries").fill_null(0).cast(pl.Float64))
    s = s.with_columns(tt=c("targets").sum().over("game_id", "team"),
                       tc=c("carries").sum().over("game_id", "team")).sort("gsis_id", "kickoff")
    g = ["gsis_id", "season"]
    before = lambda e: e.fill_null(0).cum_sum().over(g) - e.fill_null(0)  # noqa: E731
    played = c("offense_pct").is_not_null()
    s = s.with_columns(
        sh_snap=before(c("offense_pct")) / before(played.cast(pl.Float64)),
        sh_tgt=before(c("targets")) / before(pl.when(played).then(c("tt")).otherwise(0)),
        sh_car=before(c("carries")) / before(pl.when(played).then(c("tc")).otherwise(0)))
    return s.select(*KEYS, *[
        pl.when(c(n).is_finite()).then(c(n)).otherwise(0.0).clip(0, 1).alias(n)
        for n in ("sh_snap", "sh_tgt", "sh_car")])


def past_styles() -> pl.DataFrame:
    """Per player-game, from earlier games: a passer's air yards an attempt and scrambles a
    dropback, a receiver's depth of target (each over his last 16 games)."""
    p = od.table("play/pbp").filter((c("play_type").is_in(["pass", "run"])))
    thrown = p.filter((c("pass_attempt") == 1) & c("air_yards").is_not_null())
    qb = thrown.group_by("game_id", gsis_id="passer_player_id").agg(
        qa=c("air_yards").sum(), qn=pl.len())
    rec = thrown.group_by("game_id", gsis_id="receiver_player_id").agg(
        ra=c("air_yards").sum(), rn=pl.len())
    scr = p.filter(c("qb_scramble") == 1).group_by("game_id", gsis_id="rusher_player_id").agg(sc=pl.len())
    ro = od.table("player_game/roster").select(*KEYS, "team").join(schedule(), on=["game_id", "team"])
    d = ro
    for t in (qb, rec, scr):
        d = d.join(t.drop_nulls("gsis_id"), on=KEYS, how="left")
    d = d.with_columns(c("qa", "qn", "ra", "rn", "sc").fill_null(0).cast(pl.Float64)).sort(
        "gsis_id", "kickoff")
    had = (c("qn") + c("rn") + c("sc")) > 0
    d = d.with_columns(had=had)
    d = d.with_columns(
        c(n).shift(1).rolling_sum(16, min_samples=1).over("gsis_id").alias(f"p_{n}")
        for n in ("qa", "qn", "ra", "rn", "sc"))
    # 0/0 (no throws, no targets yet) is missing, not NaN: one NaN would poison a column's mean
    return d.select(*KEYS,
                    qb_adot=(c("p_qa") / c("p_qn")).fill_nan(None),
                    rec_adot=(c("p_ra") / c("p_rn")).fill_nan(None),
                    qb_scr=(c("p_sc") / (c("p_qn") + c("p_sc"))).fill_nan(None))


def build() -> pl.DataFrame:
    f = od.frame()
    labels = role_labels()
    off = labels.filter(c("side") == "offense").drop("side")
    d = f.drop("role", strict=False).join(off, on=["gsis_id", "season"], how="left", maintain_order="left")
    d = d.with_columns([(c("role") == v).fill_null(False).cast(pl.Float64).alias(f"r_{k}")
                        for k, v in OFF.items()])
    d = d.join(this_season_shares(), on=KEYS, how="left", maintain_order="left")
    mix = defense_mix(labels)
    d = d.join(mix.rename({"team": "opponent"}), on=["game_id", "opponent"], how="left",
               maintain_order="left")
    d = d.with_columns((c(f"d_{k}") - c(f"d_{k}").mean()).fill_null(0).alias(f"d_{k}") for k in DEF)
    styles = past_styles()
    d = d.join(styles, on=KEYS, how="left", maintain_order="left")
    # the expected passer: the team's QB with the most projected attempts
    qbs = d.filter(c("position") == "QB").sort(c("att") * c("p_active"), descending=True,
                                              nulls_last=True)
    qbs = qbs.unique(["game_id", "team"], keep="first", maintain_order=True).select(
        "game_id", "team", tqb_adot="qb_adot", tqb_scr="qb_scr")
    d = d.join(qbs, on=["game_id", "team"], how="left", maintain_order="left")
    centred = lambda n: (c(n) - c(n).mean()).fill_null(0).fill_nan(0)  # noqa: E731
    d = d.with_columns(
        qbd=centred("tqb_adot"), qbs=centred("tqb_scr"),
        radot=pl.when(c("position").is_in(["WR", "TE"])).then(centred("rec_adot")).otherwise(0.0),
        tshare=pl.when(c("position") == "RB").then(
            c("sh_tgt") / (c("sh_tgt") + c("sh_car") + 1e-9)).otherwise(0.0),
        tg=c("po_targets_if_plays").cast(pl.Float64).fill_null(0))
    hv = ((c("position").is_in(["WR", "TE"])) & (c("tg") >= 6) & (c("p_active") > 0.5)).cast(pl.Int32)
    d = d.with_columns(second=((hv.sum().over("game_id", "team") - hv) > 0).cast(pl.Float64))
    wr = c("position").is_in(["WR", "TE"]).cast(pl.Float64)
    rb = (c("position") == "RB").cast(pl.Float64)
    d = d.with_columns(c1a=c("qbd") * wr, c1b=c("radot"), c1=c("qbd") * c("radot"),
                       c2a=c("qbs") * rb, c2b=c("tshare"), c2=c("qbs") * c("tshare") * rb,
                       c3a=c("second") * wr, c3b=c("tg") * wr, c3=c("second") * c("tg") * wr)
    # teammates' roles, simply added (weighted by projected touches, the player left out)
    touch = (c("po_targets_if_plays").fill_null(0) + c("po_carries_if_plays").fill_null(0)) * c("p_active")
    d = d.with_columns(
        ((c(f"r_{k}") * touch).sum().over("game_id", "team") - c(f"r_{k}") * touch).alias(f"m_{k}")
        for k in OFF)
    d = d.with_columns([(c(f"r_{a}") * c(f"d_{b}")).alias(f"x_{a}_{b}") for a, b in PAIRS])
    d = d.sort("week_id", *KEYS)
    made = ["qbd", "qbs", "radot", "c1", "c2", "c3", *[f"d_{k}" for k in DEF], "sh_snap", "sh_tgt", "sh_car"]
    for n in made:  # every input must be finite and must vary
        assert d[n].is_finite().all() and d[n].std() > 0, n
    return d


# ------------------------------------------------------------------ tests
def block_test(name: str, d: pl.DataFrame, added: Sequence[str], blocks: Sequence[str],
               shuffle: Sequence[str], how: str, remake=None) -> None:
    """`added` + `blocks` against `added` alone on q10 and q90; each copy shuffles `shuffle`
    (then `remake`s the products) and is scored against its own `added` lines."""
    rows = rows_for(d, SKILL)
    kw = dict(keep=SKILL, mean="mean")

    def run(g):
        base = od.qr_walk(g, added, **kw)
        full = od.qr_walk(g, [*added, *blocks], levels=(0.1, 0.9), base=base, **kw)
        return full.join(rows.select(KEYS), on=KEYS, how="semi"), base.join(rows.select(KEYS), on=KEYS, how="semi")

    real, base = run(d)
    nulls = []
    for s in range(1, od.COPIES + 1):
        g = od.shuffled(d, shuffle, s, how)
        g = remake(g) if remake else g
        nulls.append(od.compare(*run(g))["gain"])
    od.record(name, real, base, nulls)
    print(f"   {od.by_level(real, base)}", flush=True)


def plant_block(label: str, d: pl.DataFrame, added, col: str, a: float = 0.15) -> None:
    g = od.plant_width(d, col, a)
    rows = rows_for(d, SKILL)
    base = od.qr_walk(g, added, keep=SKILL)
    full = od.qr_walk(g, [*added, col], levels=(0.1, 0.9), base=base, keep=SKILL)
    print(f"   planted width {a:+.2f} per sd on {label} ({col}): "
          f"{od.fmt(od.compare(full.join(rows.select(KEYS), on=KEYS, how='semi'), base))}", flush=True)


def logit(x: np.ndarray, y: np.ndarray, w: np.ndarray) -> np.ndarray:
    beta = np.zeros(x.shape[1])
    ridge = np.eye(x.shape[1]) * 1.0
    for _ in range(25):
        p = 1 / (1 + np.exp(-np.clip(x @ beta, -30, 30)))
        step = np.linalg.solve(x.T @ (x * (w * p * (1 - p))[:, None]) + ridge,
                               x.T @ (w * (y - p)) - ridge @ beta)
        beta += step
        if np.abs(step).max() < 1e-6:
            break
    return beta


def chance_walk(d: pl.DataFrame, cols: Sequence[str], kind: str) -> pl.DataFrame:
    """The chance of a boom (top tenth of his position's scores) or a dud (bottom fifth), from
    logistic fits on earlier weeks."""
    g = od.tiers(d.filter(SKILL & c("mean").is_not_null())).sort("week_id", *KEYS)
    out = []
    for pos in ("RB", "WR", "TE"):
        p = g.filter(c("position") == pos)
        x = od.base_design(p["mean"].to_numpy(), p["tier"].to_numpy())
        if cols:
            x = np.column_stack([x, p.select(c(n).cast(pl.Float64).fill_null(0).fill_nan(0) for n in cols).to_numpy()])
        y = p["y"].to_numpy().astype(float)
        week, season = p["week_id"].to_numpy(), p["season"].to_numpy()
        usable = ~np.isnan(y)
        hit = np.full(p.height, np.nan)
        prob = np.full(p.height, np.nan)
        for step in np.unique(week[np.isin(season, od.TEST)]):
            tr, te = usable & (week < step), week == step
            cut = np.quantile(y[tr], 0.9 if kind == "boom" else 0.2)
            z = (y >= cut) if kind == "boom" else (y <= cut)
            w = 0.5 ** ((step // 100 - season[tr]) / od.HALF_LIFE)
            prob[te] = 1 / (1 + np.exp(-x[te] @ logit(x[tr], z[tr].astype(float), w)))
            hit[te] = z[te]
        out.append(p.select(*KEYS, "season", "week_id", "y").with_columns(
            hit=pl.Series(hit), prob=pl.Series(prob)))
    out = pl.concat(out).filter(c("prob").is_not_nan() & c("y").is_not_null())
    loss = -(c("hit") * c("prob").log() + (1 - c("hit")) * (1 - c("prob")).log())
    return out.with_columns(loss=loss, cover=pl.lit(None, pl.Float64))


def h277(d: pl.DataFrame) -> None:
    cols = [*[f"r_{k}" for k in OFF], "sh_snap", "sh_tgt", "sh_car"]
    print("\n== H277: role columns on the floor and the ceiling")
    have = d.filter(SKILL & c("season").is_in(od.TEST) & c("y").is_not_null())
    print(f"   rows with a role label from last season: {have['role'].is_not_null().mean():.3f}")
    rows = rows_for(d, SKILL)
    kw = dict(levels=(0.1, 0.9), how="player", keep=SKILL, score=rows)
    od.column_test("H277 role labels + this season's shares", d, cols, **kw)
    od.column_test("H277 role labels alone", d, cols[:7], **kw)
    od.column_test("H277 this season's shares alone", d, cols[7:], **kw)
    od.planted("H277 deep threat", d, ["r_deep"], **kw)
    od.planted("H277 passing-down back", d, ["r_passing"], **kw)
    for kind in ("boom", "dud"):
        base = chance_walk(d, [], kind).join(rows.select(KEYS), on=KEYS, how="semi")
        run = lambda g: chance_walk(g, cols, kind).join(rows.select(KEYS), on=KEYS, how="semi")  # noqa: E731,B023
        nulls = [od.compare(run(od.shuffled(d, cols, s, "player")), base)["gain"]
                 for s in range(1, od.COPIES + 1)]
        od.record(f"H277 chance of a {kind} (log loss)", run(d), base, nulls)
        # planted: a role given a fixed extra chance
        rng = np.random.default_rng(3)
        lift = pl.Series(rng.random(d.height) < 0.08)
        value = 40.0 if kind == "boom" else 0.0
        g = d.with_columns(y=pl.when((c("r_deep") == 1) & lift & c("y").is_not_null()).then(value).otherwise(c("y")))
        pb = chance_walk(g, [], kind).join(rows.select(KEYS), on=KEYS, how="semi")
        pf = chance_walk(g, cols, kind).join(rows.select(KEYS), on=KEYS, how="semi")
        print(f"   planted +8 points of {kind} chance for deep threats: {od.fmt(od.compare(pf, pb))}")


def h281(d: pl.DataFrame) -> None:
    print("\n== H281 / I1023: the opposing defense's roles")
    shares = [f"d_{k}" for k in DEF]
    roles = sorted({f"r_{a}" for a, _ in PAIRS})
    od.column_test("I1023 defense role mix on the width", d, shares, levels=(0.1, 0.9), how="team",
                   keep=SKILL, score=rows_for(d, SKILL))
    od.planted("I1023", d, ["d_rush"], levels=(0.1, 0.9), how="team", keep=SKILL,
               score=rows_for(d, SKILL))

    def remake(g):
        return g.with_columns((c(f"r_{a}") * c(f"d_{b}")).alias(f"x_{a}_{b}") for a, b in PAIRS)

    added = [*roles, *shares]
    products = [f"x_{a}_{b}" for a, b in PAIRS]
    block_test("H281 six role pairings", d, added, products, shares, "team", remake)
    for col in products:
        rows = rows_for(d, SKILL)
        base = od.qr_walk(d, added, keep=SKILL)
        full = od.qr_walk(d, [*added, col], levels=(0.1, 0.9), base=base, keep=SKILL)
        base, full = (x.join(rows.select(KEYS), on=KEYS, how="semi") for x in (base, full))
        print(f"   {col}: {od.fmt(od.compare(full, base))}")
    plant_block("H281", d, added, "x_deep_basedb", 0.3)


def h282(d: pl.DataFrame) -> None:
    print("\n== H282 / I1024: the offense's own pieces")
    mates = [f"m_{k}" for k in OFF]
    od.column_test("I1024 teammates' roles added", d, mates, levels=(0.1, 0.9), how="row",
                   keep=SKILL, score=rows_for(d, SKILL))
    od.planted("I1024", d, ["m_deep"], levels=(0.1, 0.9), how="row", keep=SKILL, score=rows_for(d, SKILL))
    added = ["c1a", "c1b", "c2a", "c2b", "c3a", "c3b"]

    def remake(g):
        return g.with_columns(c1=c("c1a") * c("c1b"), c2=c("c2a") * c("c2b"), c3=c("c3a") * c("tg"))

    block_test("H282 three combinations", d, added, ["c1", "c2", "c3"], ["c1a", "c2a", "c3a"], "row", remake)
    for col in ("c1", "c2", "c3"):
        rows = rows_for(d, SKILL)
        base = od.qr_walk(d, added, keep=SKILL)
        full = od.qr_walk(d, [*added, col], levels=(0.1, 0.9), base=base, keep=SKILL)
        base, full = (x.join(rows.select(KEYS), on=KEYS, how="semi") for x in (base, full))
        print(f"   {col}: {od.fmt(od.compare(full, base))}")
        plant_block("H282", d, added, col, 0.2)
    tree(d)


def tree(d: pl.DataFrame) -> None:
    """The open search: a shallow quantile tree on the past misses of the base lines, with the
    teammate pieces, against the same tree with the player's own pieces only."""
    own = ["mean", "c1b", "c2b", "c3b", "sh_snap"]
    mates = ["c1a", "c2a", "c3a", *[f"m_{k}" for k in OFF]]
    base = od.qr_walk(d, keep=SKILL, seasons=[2020, 2021, 2022, 2023, 2024])
    g = base.join(d.select(*KEYS, *[x for x in own + mates if x != "mean"]), on=KEYS, how="left")
    rows = rows_for(d, SKILL)

    def run(g, cols):
        out = []
        for season in od.TEST:
            tr, te = g.filter(c("season") < season), g.filter(c("season") == season)
            q = {}
            for lv, n in ((0.1, "q10"), (0.9, "q90")):
                m = HistGradientBoostingRegressor(loss="quantile", quantile=lv, max_depth=3, max_iter=60,
                                                  learning_rate=0.05, min_samples_leaf=300, random_state=0)
                m.fit(tr.select(cols).to_numpy(), (tr["y"] - tr[n]).to_numpy())
                q[n] = te[n] + pl.Series(m.predict(te.select(cols).to_numpy()))
            out.append(te.with_columns(q10=pl.min_horizontal(q["q10"], "q50"),
                                       q90=pl.max_horizontal(q["q90"], "q50")))
        return od.with_loss(pl.concat(out)).join(rows.select(KEYS), on=KEYS, how="semi")

    real, without = run(g, own + mates), run(g, own)
    nulls = []
    for s in range(1, od.COPIES + 1):
        rng = np.random.default_rng(s)
        h = g.with_columns(_r=pl.Series(rng.random(g.height))).with_row_index("_i")
        vals = h.sort("week_id", "position", "_r").select(mates).with_columns(
            h.sort("week_id", "position", "_i")["_i"]).sort("_i")
        nulls.append(od.compare(run(g.with_columns(vals[x] for x in mates), own + mates), without)["gain"])
    od.record("H282 small tree with teammates vs without", real, without, nulls)


def i1028(f: pl.DataFrame) -> None:
    print("\n== I1028: quantile lines on the projection against position-and-tier offsets")
    lines = od.qr_walk(f)
    steps = od.ranges(f.select(*KEYS, "mean"), f)
    rows = od.on_rows_keys()
    a, b = (x.join(rows.select(KEYS), on=KEYS, how="semi") for x in (lines, steps))
    od.record("I1028 quantile lines vs tier offsets", a, b)
    print(f"   {od.by_level(a, b)}; score {a['loss'].mean():.4f} vs {b['loss'].mean():.4f}")
    for pos in od.POSITIONS:
        g = a.join(f.select(*KEYS, "position"), on=KEYS, how="left", suffix="_f").filter(c("position") == pos)
        print(f"   {pos}: {od.fmt(od.compare(g, b))}, cover {g['cover'].mean():.3f}")


def main() -> None:
    d = build()
    parts = sys.argv[1:] or ["1028", "277", "281", "282"]
    for p in parts:
        if p == "1028":
            i1028(od.frame())
        else:
            globals()[f"h{p}"](d)
        od.save_results(f"roles_{p}")
        od.RESULTS.clear()


if __name__ == "__main__":
    main()
