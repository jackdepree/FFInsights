"""scorekeeper, first look (2026-12-08): which charted columns lean on the stadium (H197), which
columns broke over time for the recorder's reasons (H198), and how reliable each column is.

Pass rules and odds: projects/scorekeeper/BRIEF.md ("CEO hunches", "Methods"), written before this ran.
Run from pcf/:  python projects/scorekeeper/explore/first_look.py
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402
from scipy.stats import chi2  # noqa: E402

from pcf.config import get_config  # noqa: E402

c = pl.col
HERE = Path(__file__).parent
RAW = get_config().zone("raw") / "nflverse"
LAST = 2024
DRAWS = 1000
RNG = np.random.default_rng(0)
LAMBDA = 20.0  # ridge, in plays: keeps a stadium with a few games near zero
LINES: list[str] = []


def out(s=""):
    print(s, flush=True)
    LINES.append(s)


def files(table, first, last):
    return [str(f) for y in range(first, last + 1) for f in sorted((RAW / table / f"season={y}").glob("*.parquet"))]


def scan(table, first, last, cols):
    parts = []
    for f in files(table, first, last):
        sc = pl.read_parquet_schema(f)
        parts.append(pl.scan_parquet(f).select([x for x in cols if x in sc]).with_columns(**{x: pl.lit(None) for x in cols if x not in sc}).select(cols))
    return pl.concat(parts, how="diagonal_relaxed")


# ---------------------------------------------------------------- plays
PBP = ["game_id", "play_id", "season", "week", "season_type", "play_type", "home_team", "posteam", "defteam", "stadium_id", "location",
       "pass_location", "pass_length", "air_yards", "yards_after_catch", "receiver_player_id", "complete_pass", "incomplete_pass", "pass_attempt",
       "sack", "qb_dropback", "qb_scramble", "run_location", "run_gap", "qb_hit", "solo_tackle", "assist_tackle", "tackled_for_loss",
       "pass_defense_1_player_id", "yards_gained", "epa", "two_point_attempt"]  # fmt: skip
p = scan("pbp", 2006, LAST, PBP).filter((c("season_type") == "REG") & c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0)).collect()
p = p.filter(c("location") != "Neutral").with_columns(c("season").cast(pl.Int32), c("play_id").cast(pl.Int64))
PART = ["nflverse_game_id", "play_id", "time_to_throw", "was_pressure", "defense_man_zone_type", "defenders_in_box", "ngs_air_yards"]
q = scan("participation", 2016, LAST, PART).collect().rename({"nflverse_game_id": "game_id"}).with_columns(c("play_id").cast(pl.Int64)).unique(["game_id", "play_id"])
FTN = ["nflverse_game_id", "nflverse_play_id", "is_motion", "is_play_action", "is_screen_pass", "is_qb_out_of_pocket", "is_catchable_ball",
       "is_contested_ball", "is_drop", "is_throw_away", "n_blitzers", "n_defense_box"]  # fmt: skip
f = scan("ftn_charting", 2022, LAST, FTN).collect().rename({"nflverse_game_id": "game_id", "nflverse_play_id": "play_id"}).with_columns(c("play_id").cast(pl.Int64)).unique(["game_id", "play_id"])
p = p.join(q, on=["game_id", "play_id"], how="left").join(f, on=["game_id", "play_id"], how="left")

att = (c("pass_attempt") == 1) & (c("sack").fill_null(0) == 0)
inc = att & (c("complete_pass") == 0)
cmpl = c("complete_pass") == 1
db = c("qb_dropback") == 1
run = (c("play_type") == "run") & (c("qb_scramble").fill_null(0) == 0)
tackled = (c("solo_tackle") == 1) | (c("assist_tackle") == 1)
mz = c("defense_man_zone_type").cast(pl.Utf8).fill_null("")
press = c("was_pressure").cast(pl.Utf8).str.to_lowercase()
b = pl.Float64

# name -> (value, mask, first season, recorder)
COLS = {
    "pass_middle": ((c("pass_location") == "middle").cast(b), att & c("pass_location").is_not_null(), 2006, "crew"),
    "pass_deep": ((c("pass_length") == "deep").cast(b), att & c("pass_length").is_not_null(), 2006, "crew"),
    "air_yards": (c("air_yards").cast(b), att & c("air_yards").is_not_null(), 2006, "crew"),
    "yac": (c("yards_after_catch").cast(b), cmpl & c("yards_after_catch").is_not_null(), 2006, "crew"),
    "run_middle": ((c("run_location") == "middle").cast(b), run & c("run_location").is_not_null(), 2006, "crew"),
    "run_end": ((c("run_gap") == "end").cast(b), run & c("run_location").is_in(["left", "right"]) & c("run_gap").is_not_null(), 2006, "crew"),
    "qb_hit": (c("qb_hit").fill_null(0).cast(b), db, 2006, "crew"),
    "assisted": ((c("assist_tackle") == 1).cast(b), tackled, 2006, "crew"),
    "tfl_run": (c("tackled_for_loss").fill_null(0).cast(b), run, 2006, "crew"),
    "pd_inc": (c("pass_defense_1_player_id").is_not_null().cast(b), inc, 2006, "crew"),
    "rec_named_inc": (c("receiver_player_id").is_not_null().cast(b), inc, 2009, "crew"),
    "ttt": (c("time_to_throw").cast(b), db & c("time_to_throw").is_not_null(), 2016, "tracking"),
    "pressure": (press.is_in(["true", "1"]).cast(b), db & c("was_pressure").is_not_null(), 2016, "tracking/charting"),
    "man": ((mz == "MAN_COVERAGE").cast(b), db & mz.is_in(["MAN_COVERAGE", "ZONE_COVERAGE"]), 2018, "charting"),
    "box": (c("defenders_in_box").cast(b), c("defenders_in_box").is_not_null(), 2016, "charting"),
    "ftn_play_action": (c("is_play_action").cast(b), db & c("is_play_action").is_not_null(), 2022, "FTN"),
    "ftn_screen": (c("is_screen_pass").cast(b), att & c("is_screen_pass").is_not_null(), 2022, "FTN"),
    "ftn_motion": (c("is_motion").cast(b), c("is_motion").is_not_null(), 2022, "FTN"),
    "ftn_out_of_pocket": (c("is_qb_out_of_pocket").cast(b), db & c("is_qb_out_of_pocket").is_not_null(), 2022, "FTN"),
    "ftn_catchable": (c("is_catchable_ball").cast(b), att & c("is_catchable_ball").is_not_null(), 2022, "FTN"),
    "ftn_contested": (c("is_contested_ball").cast(b), att & c("is_contested_ball").is_not_null(), 2022, "FTN"),
    "ftn_drop": (c("is_drop").cast(b), att & c("is_drop").is_not_null(), 2022, "FTN"),
    "ftn_blitzers": (c("n_blitzers").cast(b), db & c("n_blitzers").is_not_null(), 2022, "FTN"),
    # outcomes, read as controls: what football did, not what someone judged
    "o_epa_pass": (c("epa").cast(b), db & c("epa").is_not_null(), 2006, "outcome"),
    "o_ypc": (c("yards_gained").cast(b), run, 2006, "outcome"),
    "o_neg_run": ((c("yards_gained") < 0).cast(b), run, 2006, "outcome"),
    "o_sack": (c("sack").fill_null(0).cast(b), db, 2006, "outcome"),
    "o_incomplete": (c("incomplete_pass").fill_null(0).cast(b), att, 2006, "outcome"),
}  # fmt: skip
KEYS = ["game_id", "season", "posteam", "defteam", "stadium_id", "home_team"]


def cells(name):
    v, m, first, _ = COLS[name]
    d = p.filter(m & (c("season") >= first)).select(*KEYS, v=v).drop_nulls("v")
    return d.group_by(KEYS).agg(s=c("v").sum(), n=pl.len(), ss=(c("v") ** 2).sum())


# PFR's QB hits and pressures (Sports Info Solutions' charters, from film), per game and offense, over pbp's dropbacks
pf = scan("pfr_week_pass", 2018, LAST, ["game_id", "season", "game_type", "team", "times_hit", "times_pressured"]).filter(c("game_type") == "REG").collect()
pf = pf.group_by("game_id", posteam="team").agg(hit=c("times_hit").sum(), prs=c("times_pressured").sum())
dbs = p.filter(db).group_by(KEYS).agg(n=pl.len())


def pfr_cells(col):
    return dbs.join(pf, on=["game_id", "posteam"], how="inner").select(*KEYS, s=c(col).cast(b), n="n", ss=pl.lit(None, b))


CELLS = {k: cells(k) for k in COLS}
CELLS["pfr_hit"] = pfr_cells("hit")
CELLS["pfr_pressure"] = pfr_cells("prs")
REC = {k: v[3] for k, v in COLS.items()} | {"pfr_hit": "PFR (SIS film)", "pfr_pressure": "PFR (SIS film)"}

# ---------------------------------------------------------------- method 1: the stadium (H197)


def fit_season(d):
    """Weighted ridge of a cell's mean on offense, defense and stadium effects; each family centred."""
    offs, defs, sts = (sorted(d[x].unique().to_list()) for x in ("posteam", "defteam", "stadium_id"))
    io = {t: i for i, t in enumerate(offs)}
    idf = {t: len(offs) + i for i, t in enumerate(defs)}
    ist = {t: len(offs) + len(defs) + i for i, t in enumerate(sts)}
    k = len(offs) + len(defs) + len(sts)
    y = (d["s"] / d["n"]).to_numpy()
    w = d["n"].to_numpy().astype(float)
    mu = np.sum(w * y) / np.sum(w)
    X = np.zeros((d.height, k))
    r = np.arange(d.height)
    X[r, [io[t] for t in d["posteam"]]] = 1
    X[r, [idf[t] for t in d["defteam"]]] = 1
    X[r, [ist[t] for t in d["stadium_id"]]] = 1
    A = X.T @ (X * w[:, None]) + LAMBDA * np.eye(k)
    beta = np.linalg.solve(A, X.T @ (w * (y - mu)))
    eo, ed, es = beta[: len(offs)], beta[len(offs) : len(offs) + len(defs)], beta[len(offs) + len(defs) :]
    games = d.group_by("stadium_id").agg(g=c("game_id").n_unique())
    g = dict(zip(games["stadium_id"], games["g"], strict=True))
    return (
        pl.DataFrame({"unit": offs, "eff": eo - eo.mean()}),
        pl.DataFrame({"unit": defs, "eff": ed - ed.mean()}),
        pl.DataFrame({"unit": sts, "eff": es - es.mean(), "games": [g[s] for s in sts]}),
    )


def repeat(e):
    """Pairs of a unit's effect in season y and y+1: r, its 90% interval over units, and the covariance (the lasting spread squared)."""
    nx = e.select("unit", season=c("season") - 1, eff_n="eff")
    pr = e.join(nx, on=["unit", "season"]).drop_nulls()
    if pr.height < 10:
        return np.nan, np.nan, np.nan, np.nan, pr.height
    x, y, u = pr["eff"].to_numpy(), pr["eff_n"].to_numpy(), pr["unit"].to_numpy()
    est = np.corrcoef(x, y)[0, 1]
    cov = np.mean((x - x.mean()) * (y - y.mean()))
    uu, inv = np.unique(u, return_inverse=True)
    bs = []
    for _ in range(DRAWS):
        wts = np.bincount(RNG.integers(0, len(uu), len(uu)), minlength=len(uu))[inv]
        idx = np.repeat(np.arange(len(x)), wts)
        bs.append(np.corrcoef(x[idx], y[idx])[0, 1])
    lo, hi = np.nanquantile(bs, [0.05, 0.95])
    return est, float(lo), float(hi), cov, pr.height


def raw_repeat(d, by):
    """The cheap twin: a raw rate's season-to-season r for a unit (stadium, or a team's road games)."""
    a = d.group_by(by, "season").agg(r=c("s").sum() / c("n").sum(), n=c("n").sum()).filter(c("n") >= 100)
    a = a.with_columns(c("r") - c("r").mean().over("season"))
    nx = a.select(by, season=c("season") - 1, r_n="r")
    pr = a.join(nx, on=[by, "season"])
    return float(np.corrcoef(pr["r"], pr["r_n"])[0, 1]) if pr.height > 10 else np.nan


out("== 1. the stadium (H197): per season, a cell's rate (game x offense) on offense, defense and stadium effects")
out("st r = a stadium's effect this season against next, same building (90% over stadiums); ratio = the stadium's lasting spread / the defense's; stadium share = of a defense's season rate's spread")
out("counted (stadium-linked) when st r >= 0.2, its low end > 0, and ratio >= 0.5")
rows = []
STEFF = {}
for name, d in CELLS.items():
    seasons = sorted(d["season"].unique().to_list())
    eo, ed, es = [], [], []
    for y in seasons:
        o_, d_, s_ = fit_season(d.filter(c("season") == y))
        eo.append(o_.with_columns(season=pl.lit(y, pl.Int32)))
        ed.append(d_.with_columns(season=pl.lit(y, pl.Int32)))
        es.append(s_.with_columns(season=pl.lit(y, pl.Int32)))
    eo, ed, es = pl.concat(eo), pl.concat(ed), pl.concat(es)
    es_ok = es.filter(c("games") >= 4)
    STEFF[name] = es
    sr, slo, shi, scov, sn = repeat(es_ok.select("unit", "season", "eff"))
    dr, dlo, dhi, dcov, _ = repeat(ed)
    orr, _, _, ocov, _ = repeat(eo)
    ratio = np.sqrt(max(scov, 0)) / np.sqrt(dcov) if dcov and dcov > 0 else np.inf
    # stadium share of a defense-season rate: the mean stadium effect over its cells, against the rate itself
    dd = d.join(es.select(stadium_id="unit", season="season", st="eff"), on=["stadium_id", "season"], how="left").with_columns(c("st").fill_null(0.0))
    ts = dd.group_by("defteam", "season").agg(R=c("s").sum() / c("n").sum(), S=(c("st") * c("n")).sum() / c("n").sum())
    ts = ts.with_columns(c("R") - c("R").mean().over("season"), c("S") - c("S").mean().over("season"))
    share = float(np.var(ts["S"].to_numpy()) / np.var(ts["R"].to_numpy())) if ts.height > 10 else np.nan
    linked = bool(sr >= 0.2 and slo > 0 and ratio >= 0.5)
    tw_st, tw_road = raw_repeat(d, "stadium_id"), raw_repeat(
        pl.concat([d.filter(c("posteam") != c("home_team")).with_columns(team=c("posteam")), d.filter(c("defteam") != c("home_team")).with_columns(team=c("defteam"))]), "team")
    rows.append({"column": name, "recorder": REC[name], "seasons": f"{seasons[0]}-{seasons[-1]}", "st_r": sr, "st_lo": slo, "st_hi": shi, "st_pairs": sn,
                 "def_r": dr, "off_r": orr, "ratio": ratio, "stadium_share": share, "linked": linked, "twin_stadium_r": tw_st, "twin_road_r": tw_road})  # fmt: skip
    out(f"{name:18} {REC[name]:17} {seasons[0]}-{seasons[-1]} | st r {sr:+.2f} ({slo:+.2f} to {shi:+.2f}, {sn} pairs) | def r {dr:+.2f} off r {orr:+.2f} | ratio {ratio:.2f} | stadium share {share:.2f} | {'LINKED' if linked else '------'} | twin: stadium raw r {tw_st:+.2f}, team road r {tw_road:+.2f}")
t1 = pl.DataFrame(rows)
t1.write_csv(HERE / "first_look_stadium.csv")
judged = t1.filter(~c("recorder").is_in(["outcome"]))
crew = t1.filter(c("recorder") == "crew")
out(f"\nH197 count (every recorded column, outcomes left out): {judged['linked'].sum()} linked of {judged.height}: {judged.filter(c('linked'))['column'].to_list()}")
out(f"  the stat crew's columns: {crew['linked'].sum()} of {crew.height}; tracking and charting: {t1.filter(c('recorder').is_in(['tracking', 'tracking/charting', 'charting']))['linked'].sum()}; FTN (control): {t1.filter(c('recorder') == 'FTN')['linked'].sum()}; PFR (control): {t1.filter(c('recorder').str.starts_with('PFR'))['linked'].sum()}; outcomes (control): {t1.filter(c('recorder') == 'outcome')['linked'].sum()} {t1.filter((c('recorder') == 'outcome') & c('linked'))['column'].to_list()}")
out(f"H197 as worded (three or fewer): {'HELD' if judged['linked'].sum() <= 3 else 'failed'}")

# ---------------------------------------------------------------- method 2: breaks over time (H198)
out("\n== 2. breaks over time (H198): a column's league rate jumps (|change| larger than the spread of its other seasons' changes, and its own 90% interval clear of 0)")
out("   and the second reader (or the outcome) doesn't move with it (its change's 90% interval includes 0). Intervals: games bootstrapped.")
SECOND = {"qb_hit": ["pfr_hit", "o_sack"], "pressure": ["pfr_pressure", "o_sack"], "air_yards": ["o_incomplete"], "pass_deep": ["o_incomplete"],
          "pass_middle": ["o_epa_pass"], "yac": ["o_epa_pass"], "run_middle": ["o_ypc"], "run_end": ["o_ypc"], "tfl_run": ["o_neg_run"],
          "assisted": ["o_ypc"], "pd_inc": ["o_incomplete"], "rec_named_inc": ["o_incomplete"], "ttt": ["o_sack"], "man": ["o_epa_pass"], "box": ["o_ypc"]}  # fmt: skip


def season_change(d, y):
    a, z = d.filter(c("season") == y - 1), d.filter(c("season") == y)
    ga = a.group_by("game_id").agg(s=c("s").sum(), n=c("n").sum())
    gz = z.group_by("game_id").agg(s=c("s").sum(), n=c("n").sum())
    sa, na, sz, nz = ga["s"].to_numpy(), ga["n"].to_numpy(), gz["s"].to_numpy(), gz["n"].to_numpy()
    est = sz.sum() / nz.sum() - sa.sum() / na.sum()
    bs = []
    for _ in range(300):
        i, j = RNG.integers(0, len(sa), len(sa)), RNG.integers(0, len(sz), len(sz))
        bs.append(sz[j].sum() / nz[j].sum() - sa[i].sum() / na[i].sum())
    lo, hi = np.quantile(bs, [0.05, 0.95])
    return est, float(lo), float(hi)


breaks = []
for name in SECOND:
    d = CELLS[name]
    seasons = sorted(d["season"].unique().to_list())
    lr = d.group_by("season").agg(r=c("s").sum() / c("n").sum()).sort("season")
    ch = dict(zip(lr["season"][1:].to_list(), np.diff(lr["r"].to_numpy()), strict=True))
    for y in seasons[1:]:
        others = np.array([v for k, v in ch.items() if k != y])
        sd = others.std() if len(others) >= 3 else np.nan
        if not np.isfinite(sd) or abs(ch[y]) < sd:
            continue
        est, lo, hi = season_change(d, y)
        if lo <= 0 <= hi:
            continue
        reads = []
        for s2 in SECOND[name]:
            d2 = CELLS[s2]
            if not (d2.filter(c("season") == y).height and d2.filter(c("season") == y - 1).height):
                continue
            e2, l2, h2 = season_change(d2, y)
            base = d2.filter(c("season") == y - 1)
            rel = e2 / (base["s"].sum() / base["n"].sum()) if base["n"].sum() else np.nan
            reads.append((s2, e2, l2, h2, rel, bool(l2 <= 0 <= h2)))
        if not reads:
            continue
        base = d.filter(c("season") == y - 1)
        rel = est / (base["s"].sum() / base["n"].sum())
        first_reader = reads[0]
        recorder = first_reader[5]
        breaks.append({"column": name, "season": y, "change": est, "rel": rel, "lo": lo, "hi": hi, "reader": first_reader[0], "reader_change": first_reader[1], "reader_rel": first_reader[4], "reader_lo": first_reader[2], "reader_hi": first_reader[3], "recorder": recorder})
        rtxt = "; ".join(f"{s2} {e2:+.4f} ({100 * r2:+.1f}%, {l2:+.4f} to {h2:+.4f}){' still' if still else ' MOVED'}" for s2, e2, l2, h2, r2, still in reads)
        out(f"{name:14} {y}: {lr.filter(c('season') == y - 1)['r'].item():.4f} -> {lr.filter(c('season') == y)['r'].item():.4f} ({100 * rel:+.1f}%; {lo:+.4f} to {hi:+.4f}) | {rtxt} => {'RECORDER' if recorder else 'football moved too'}")
tb = pl.DataFrame(breaks) if breaks else pl.DataFrame({"column": [], "recorder": []})
tb.write_csv(HERE / "first_look_breaks.csv")
rec_cols = sorted(set(tb.filter(c("recorder"))["column"].to_list())) if tb.height else []
out(f"\nH198 count (columns with at least one recorder's break, the first reader decides): {len(rec_cols)}: {rec_cols}")
out(f"H198 as worded (two or more): {'HELD' if len(rec_cols) >= 2 else 'failed'}")
out("league rate by season, for the columns that broke:")
for name in sorted(set(tb["column"].to_list())) if tb.height else []:
    lr = CELLS[name].group_by("season").agg(r=c("s").sum() / c("n").sum()).sort("season")
    out(f"  {name:14} " + " ".join(f"{y}:{r:.3f}" for y, r in lr.rows()))

# stadium moves: a team's home-minus-road rate, the season before the move against the season after
out("\n== 2b. stadium moves: a team's home games minus its road games, the season after the move minus the season before (difference in differences)")
home = p.filter(c("location") == "Home").group_by("home_team", "season").agg(st=c("stadium_id").mode().first())
home = home.sort("home_team", "season")
mv = home.with_columns(prev=c("st").shift(1).over("home_team"), prev_season=c("season").shift(1).over("home_team")).filter(c("prev").is_not_null() & (c("st") != c("prev")) & (c("prev_season") == c("season") - 1))
out("moves: " + ", ".join(f"{t} {y} ({a}->{z})" for t, y, z, a in mv.select("home_team", "season", "st", "prev").rows()))
mrows = []
for name in [k for k in COLS if COLS[k][3] in ("crew", "outcome", "tracking", "tracking/charting", "charting")]:
    d = CELLS[name]
    zs = []
    for team, y in mv.select("home_team", "season").rows():
        vals = []
        for yy in (y - 1, y):
            dd = d.filter(c("season") == yy)
            h = dd.filter(c("home_team") == team)
            r = dd.filter(((c("posteam") == team) | (c("defteam") == team)) & (c("home_team") != team))
            if h.height < 4 or r.height < 4:
                break
            vals.append((h, r))
        if len(vals) < 2:
            continue

        def did(idx_sets, vals=vals):
            out_ = []
            for (h, r), (ih, ir) in zip(vals, idx_sets, strict=True):
                hs, hn, rs, rn = h["s"].to_numpy()[ih], h["n"].to_numpy()[ih], r["s"].to_numpy()[ir], r["n"].to_numpy()[ir]
                out_.append(hs.sum() / hn.sum() - rs.sum() / rn.sum())
            return out_[1] - out_[0]
        est = did([(np.arange(h.height), np.arange(r.height)) for h, r in vals])
        bs = [did([(RNG.integers(0, h.height, h.height), RNG.integers(0, r.height, r.height)) for h, r in vals]) for _ in range(300)]
        se = np.std(bs)
        if se > 0:
            zs.append(est / se)
    if len(zs) < 3:
        continue
    stat = float(np.sum(np.square(zs)))
    pv = float(chi2.sf(stat, len(zs)))
    mrows.append({"column": name, "moves": len(zs), "chi2": stat, "p": pv})
    out(f"{name:14} {COLS[name][3]:17} moves {len(zs):2d}: sum of z^2 {stat:6.1f} (df {len(zs)}), p {pv:.3f} {'<== the move changed it' if pv < 0.10 else ''}")
pl.DataFrame(mrows).write_csv(HERE / "first_look_moves.csv")

# ---------------------------------------------------------------- method 3: reliability (errors in variables)
out("\n== 3. reliability: the stadium's share of a defense-season rate's spread, and the slope a model reading it keeps (1 - share)")
for row in t1.sort("stadium_share", descending=True, nulls_last=True).iter_rows(named=True):
    sh = row["stadium_share"]
    out(f"{row['column']:18} {row['recorder']:17} stadium share {sh:5.2f} -> a slope keeps about {100 * (1 - sh):.0f}%")

(HERE / "first_look.txt").write_text("\n".join(LINES) + "\n", encoding="utf-8")
