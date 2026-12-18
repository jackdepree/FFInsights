# ruff: noqa: E501
"""N21, the quarterback rows: I380 (a smooth prior by dropbacks seen), I381 (the scheme after a QB
change), I382 (the new starter's time with the team and coach), I384 (a backup start and the pass
rate). Odds and pass rules in N21_bets.md (commit ad2e39d), written before this ran.

Run from pcf/:  python projects/retro/batches/n21_qb.py > projects/retro/batches/n21_qb.txt
"""

from __future__ import annotations

import sys
from pathlib import Path

from pcf.core.seal import seal

seal()

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402

from pcf.data.gateway import TableSource  # noqa: E402
from pcf.data.tables.store import load  # noqa: E402
from pcf.experts.qb_talent import common as K  # noqa: E402
from pcf.experts.qb_talent import spotcheck as S  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import n21_common as M  # noqa: E402

c = pl.col
QBT = "cfa68589a8f64f238f565524d81c34f5"
ROWS: list[dict] = []
WINDOWS = (("test 2016-2024", M.TEST), ("earlier 2011-2015", M.EARLIER))


def ols(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    return np.linalg.lstsq(X, y, rcond=None)[0]


def shuffle_within(x: np.ndarray, season: np.ndarray, sel: np.ndarray, seed: int) -> np.ndarray:
    """x's rows moved among the selected rows of the same season."""
    rng, out = np.random.default_rng(seed), x.copy()
    for t in np.unique(season):
        i = np.where((season == t) & sel)[0]
        out[i] = x[rng.permutation(i)]
    return out


# ------------------------------------------------------------------ I380
def i380(d: pl.DataFrame) -> None:
    print("\n=== I380: a smooth prior by dropbacks seen (qb-talent v2, backup starts) ===")
    ro = load("player_game", parts=["roster"], seasons=list(range(2006, 2025))).select("gsis_id", "rookie_year").drop_nulls().unique("gsis_id")
    d = d.join(ro, on="gsis_id", how="left", maintain_order="left").with_columns(rookie=(c("season") == c("rookie_year")).fill_null(False))
    season, miss, mean = d["season"].to_numpy(), d["miss"].to_numpy(), d["mean"].to_numpy()
    b = d["bstart"].fill_null(False).to_numpy()
    st = d["st_seen"].fill_null(0).to_numpy().astype(float)
    rk = d["rookie"].to_numpy().astype(float)

    def forecasts(st_: np.ndarray, miss_: np.ndarray, years) -> tuple[np.ndarray, np.ndarray, list]:
        curve, bins, coefs = mean.copy(), mean.copy(), []
        X = np.column_stack([np.ones(len(st_)), np.log1p(st_), rk])
        for T in years:
            e = b & (season < T) & (season >= 2007)
            now = b & (season == T)
            beta = ols(X[e], miss_[e])
            coefs.append(beta)
            curve[now] = mean[now] + X[now] @ beta
            for lo, hi in ((-1, 100), (100, 1e9)):
                eb = e & (st > lo) & (st <= hi)
                if eb.sum() >= 20:
                    sel = now & (st > lo) & (st <= hi)
                    bins[sel] = mean[sel] + miss_[eb].mean()
        return curve, bins, coefs

    def score(a, base, m):
        x = d.filter(pl.Series(m)).with_columns(a=pl.Series(a[m]), base=pl.Series(base[m]))
        return K.gain(x["y"], x["db"], x["base"], x["a"], x["gsis_id"])

    for label, years in (("test 2016-2024", K.TEST), ("earlier 2010-2015", K.EARLIER)):
        curve, bins, coefs = forecasts(st, miss, years)
        m = b & np.isin(season, list(years))
        every = np.isin(season, list(years))
        g_v2, g_bins, g_bv2, g_all = score(curve, mean, m), score(curve, bins, m), score(bins, mean, m), score(curve, mean, every)
        copies = []
        for k in range(M.COPIES):
            s2 = shuffle_within(st, season, b, 3000 + k)
            cv, _, _ = forecasts(s2, miss, years)
            copies.append(score(cv, mean, m)["gain"])
        last = coefs[-1]
        print(f"\n{label}: {m.sum():,} backup starts; curve fit before the last season: miss = {last[0]:+.3f} {last[1]:+.4f} x log(1+dropbacks) {last[2]:+.3f} x rookie")
        print(f"  curve over v2, backup starts: {K.fmt(g_v2)}; copies' best {100 * max(copies):+.2f}%; beats all {g_v2['gain'] > max(copies)}")
        print(f"  curve over v2, every QB game: {K.fmt(g_all)}")
        print(f"  two bins over v2: {K.fmt(g_bv2)}")
        print(f"  curve over two bins: {K.fmt(g_bins)}")
        for form, base in (("curve over v2", mean), ("curve over bins", bins)):
            x = d.filter(pl.Series(m)).with_columns(a=pl.Series(curve[m]), base=pl.Series(base[m]))
            for s, v in K.per_season(x["season"], x["y"], x["db"], x["base"], x["a"]).items():
                ROWS.append({"idea": "I380", "form": f"{form} ({label})", "season": int(s), "gain_pct": 100 * v})

    # planted: a known slope of 0.03 x log(1+dropbacks) on backup starts' outcome
    add = 0.03 * np.log1p(st) * b
    _, _, c0 = forecasts(st, miss, [2024])
    _, _, c1 = forecasts(st, miss + add, [2024])
    null = []
    for k in range(M.COPIES):
        s2 = shuffle_within(st, season, b, 4000 + k)
        _, _, z0 = forecasts(s2, miss, [2024])
        _, _, z1 = forecasts(s2, miss + add, [2024])
        null.append(z1[0][1] - z0[0][1])
    print(f"  planted slope +0.030: the fitted slope moves {c1[0][1] - c0[0][1]:+.4f}; with dropbacks seen shuffled {np.mean(null):+.4f}")


# ------------------------------------------------------------------ I381, I382
def mix() -> pl.DataFrame:
    """game_id, team: pass rate over expected and air yards an attempt (sacks excluded)."""
    out = []
    for s in range(2009, 2025):
        p = M.part(TableSource(seasons=[s]), "play", "pbp")
        p = p.filter((c("season_type") == "REG") & ((c("pass") == 1) | (c("rush") == 1)) & c("posteam").is_not_null())
        att = c("air_yards").filter((c("pass_attempt") == 1) & (c("sack") != 1))
        out.append(p.group_by("game_id", team="posteam").agg(proe=c("pass_oe").mean(), air=att.mean()))
    return pl.concat(out)


def tenure(flags: pl.DataFrame) -> pl.DataFrame:
    """game_id, team: the starter's earlier seasons on this team's roster, and on any roster under
    this game's head coach, each capped at 5 (rosters from 2002)."""
    src = TableSource(seasons=list(range(2002, 2025)))
    ro = M.part(src, "player_game", "roster").select("gsis_id", "season", "team").drop_nulls().unique()
    co = M.part(src, "team_game", "pregame").select("game_id", "team", "coach")
    sch = M.part(src, "team_game", "schedule").select("game_id", "team", "season")
    co = co.join(sch, on=["game_id", "team"]).select("season", "team", "coach").drop_nulls().unique()
    with_coach = ro.join(co, on=["season", "team"], how="inner")
    x = flags.select("game_id", "team", "season", "qb_id", "coach")
    here = x.join(ro.rename({"gsis_id": "qb_id", "season": "before"}), on=["qb_id", "team"], how="left")
    here = here.group_by("game_id", "team").agg(t_team=c("before").filter(c("before") < c("season")).n_unique())
    under = x.join(with_coach.rename({"gsis_id": "qb_id", "season": "before", "team": "old"}), on=["qb_id", "coach"], how="left")
    under = under.group_by("game_id", "team").agg(t_coach=c("before").filter(c("before") < c("season")).n_unique())
    return here.join(under, on=["game_id", "team"]).with_columns(c("t_team", "t_coach").clip(0, 5))


def scheme(flags: pl.DataFrame) -> pl.DataFrame:
    """game_id, team: since an in-season change, the games already played with the new QB less the
    season's games before it (d_proe, d_air; 0 in the change game), and the pre-change levels."""
    x = flags.join(mix(), on=["game_id", "team"], how="left").sort("team", "season", "week")
    out = []
    for _, g in x.group_by(["team", "season"], maintain_order=True):
        rows = g.to_dicts()
        start = 0
        for i, r in enumerate(rows):
            if r["since_qb"] == 1:
                start = i
            v = {"game_id": r["game_id"], "team": r["team"]}
            for k in ("proe", "air"):
                pre = [q[k] for q in rows[:start] if q[k] is not None] if r["since_qb"] else []
                since = [q[k] for q in rows[start:i] if q[k] is not None] if r["since_qb"] else []
                v[f"pre_{k}"] = float(np.mean(pre)) if pre else 0.0
                v[f"d_{k}"] = float(np.mean(since) - np.mean(pre)) if pre and since else 0.0
            out.append(v)
    return pl.DataFrame(out, infer_schema_length=None)


def beside_flat(idea: str, d: pl.DataFrame, forms: dict[str, list[str]]) -> None:
    """Offense rows: I54's flat shift on games 1-4 after an in-season change, against the flat shift
    plus walk-forward slopes on each form's columns."""
    season, miss, mean, y = (d[k].to_numpy() for k in ("season", "miss", "mean", "y"))
    flag = d["qb_change_1_4"].to_numpy()
    forced = d["forced"].fill_null(False).to_numpy()
    key = season * 100 + d["week"].to_numpy()

    def walk(Z: np.ndarray, miss_: np.ndarray, years) -> tuple[np.ndarray, np.ndarray]:
        a, last = mean.copy(), np.zeros(Z.shape[1] + 1)
        X = np.column_stack([np.ones(len(mean)), Z])
        for T in years:
            past, now = flag & (season < T), flag & (season == T)
            if past.sum() >= 10:
                last = ols(X[past], miss_[past])
                a[now] = mean[now] + X[now] @ last
        return a, last

    none = np.zeros((len(mean), 0))
    for label, years in WINDOWS:
        yr = np.isin(season, list(years))
        base, _ = walk(none, miss, years)
        f = flag & yr
        print(f"\n{label}: {f.sum():,} flagged rows ({(f & forced).sum()} forced); flat shift over the forecast: flagged {M.fmt(M.gain(base[f], mean[f], y[f], key[f]))}")
        for name, cols in forms.items():
            Z = d.select(cols).to_numpy().astype(float)
            a, beta = walk(Z, miss, years)
            gf, ga = M.gain(a[f], base[f], y[f], key[f]), M.gain(a[yr], base[yr], y[yr], key[yr])
            copies = []
            for k in range(M.COPIES):
                z2 = shuffle_within(Z, season, flag, 5000 + k)
                az, _ = walk(z2, miss, years)
                copies.append(M.gain(az[f], base[f], y[f], key[f])[0])
            coef = ", ".join(f"{n} {v:+.5f}" for n, v in zip(["shift", *cols], beta, strict=True))
            print(f"  {name}: flagged {M.fmt(gf)}; every row {M.fmt(ga)}; copies' best {100 * max(copies):+.2f}%; beats all {gf[0] > max(copies)}")
            print(f"      last fit: {coef}")
            for lab, sel in (("forced", f & forced), ("not forced", f & ~forced)):
                print(f"      {lab}: {M.fmt(M.gain(a[sel], base[sel], y[sel], key[sel]))} ({sel.sum()} rows)")
            ROWS.extend(M.season_rows(idea, f"{name} ({label})", season[f], a[f], base[f], y[f], gf))
    print("  planted: an effect of 0.03 EPA a play per standard deviation of each column, on the flagged rows")
    for name, cols in forms.items():
        Z = d.select(cols).to_numpy().astype(float)
        sd = Z[flag].std(0)
        add = 0.03 * ((Z - Z[flag].mean(0)) / sd).sum(1) * flag
        move = (walk(Z, miss + add, [2024])[1] - walk(Z, miss, [2024])[1])[1:] * sd
        null = []
        for k in range(M.COPIES):
            z2 = shuffle_within(Z, season, flag, 6000 + k)
            null.append((walk(z2, miss + add, [2024])[1] - walk(z2, miss, [2024])[1])[1:] * sd)
        print(f"    {name}: per-sd slopes move {', '.join(f'{v:+.4f}' for v in move)}; shuffled {', '.join(f'{v:+.4f}' for v in np.mean(null, 0))}")


# ------------------------------------------------------------------ I384
def probable_starters() -> pl.DataFrame:
    """game_id, team, last, p: I51's chance the last starter starts, rebuilt as n1_qb.py did it
    (walk-forward logistic, 2014 on)."""
    seasons = list(range(2013, 2025))
    g = load("game", parts=["schedule", "pregame"], seasons=seasons)
    g = g.select("game_id", "season", "week", "kickoff", "home_team", "away_team", "home_qb_id", "away_qb_id")
    tg = pl.concat([g.select("game_id", "season", "week", "kickoff", team="home_team", starter="home_qb_id"),
                    g.select("game_id", "season", "week", "kickoff", team="away_team", starter="away_qb_id")])
    tg = tg.filter(c("starter").is_not_null()).sort("team", "kickoff")
    tg = tg.with_columns(last=c("starter").shift(1).over("team"), last_game=c("game_id").shift(1).over("team"),
                         first_game=(c("season") != c("season").shift(1).over("team")).cast(pl.Float64)).filter(c("last").is_not_null())
    tg = tg.with_columns(same=(c("starter") == c("starter").shift(1).over("team")).fill_null(False))
    tg = tg.with_columns(run_id=(~c("same")).cast(pl.Int32).cum_sum().over("team"))
    tg = tg.with_columns(run_len=pl.int_range(1, pl.len() + 1).over("team", "run_id"))
    tg = tg.with_columns(streak=c("run_len").shift(1).over("team").cast(pl.Float64).clip(0, 17), y=(c("starter") == c("last")).cast(pl.Float64))
    pg = load("player_game", parts=["roster", "injury", "snaps"], seasons=seasons)
    pg = pg.select("gsis_id", "game_id", "on_roster", "report_status", "practice_status", "offense_pct")
    spine = pg.filter(c("on_roster").fill_null(True)).select("gsis_id", "game_id", on53=pl.lit(1.0))
    rep = pg.select("gsis_id", "game_id", "report_status", "practice_status")
    snaps = pg.select(last=c("gsis_id"), last_game=c("game_id"), last_share=c("offense_pct").fill_null(0.0))
    inj = load("player_game", parts=["injured"], seasons=seasons).select(last="gsis_id", last_game="game_id", injured_last=pl.lit(1.0))
    rw = load("roster_week", parts=["status"], seasons=[s for s in seasons if s >= 2016]).select(last="gsis_id", game_id="game_id", reserve=c("reserve").cast(pl.Float64))
    d = (tg.join(spine.rename({"gsis_id": "last"}), on=["last", "game_id"], how="left")
         .join(rep.rename({"gsis_id": "last"}), on=["last", "game_id"], how="left")
         .join(snaps, on=["last", "last_game"], how="left")
         .join(inj.unique(["last", "last_game"]), on=["last", "last_game"], how="left")
         .join(rw.unique(["last", "game_id"]), on=["last", "game_id"], how="left"))
    ps = c("practice_status").fill_null("")
    d = d.with_columns(
        q=(c("report_status") == "Questionable").fill_null(False).cast(pl.Float64), d=(c("report_status") == "Doubtful").fill_null(False).cast(pl.Float64),
        o=(c("report_status") == "Out").fill_null(False).cast(pl.Float64), dnp=ps.str.starts_with("Did Not").cast(pl.Float64),
        lp=ps.str.starts_with("Limited").cast(pl.Float64), fp=ps.str.starts_with("Full").cast(pl.Float64),
        off_53=(1.0 - c("on53").fill_null(0.0)), reserve=c("reserve").fill_null(0.0), injured_last=c("injured_last").fill_null(0.0),
        last_share=c("last_share").fill_null(0.0),
    ).with_columns(pulled=(c("last_share") < 0.6).cast(pl.Float64), streak=c("streak").fill_null(0.0))
    X = ["q", "d", "o", "dnp", "lp", "fp", "off_53", "reserve", "injured_last", "last_share", "streak", "first_game", "pulled"]
    d = d.with_columns(c(k).cast(pl.Float64).fill_nan(0.0).fill_null(0.0) for k in X)
    p = np.full(d.height, np.nan)
    s, x, y = d["season"].to_numpy(), d.select(X).to_numpy().astype(float), d["y"].to_numpy().astype(int)
    for season in range(2014, 2025):
        tr, te = s < season, s == season
        p[te] = LogisticRegression(C=1.0, max_iter=5000).fit(x[tr], y[tr]).predict_proba(x[te])[:, 1]
    return d.select("game_id", "team", "last").with_columns(p=pl.Series(p)).filter(c("p").is_not_nan())


def backup_rows(flags: pl.DataFrame) -> pl.DataFrame:
    """game_id, team: `bk` (the probable starter isn't the season's most-started QB so far) and `few`
    (under 100 career dropbacks before the game; an unknown starter counts as few)."""
    st = M.part(TableSource(seasons=list(range(2006, 2025))), "player_game", "stats").select("gsis_id", "game_id", "season", "attempts", "sacks_suffered")
    st = st.with_columns(week=c("game_id").str.slice(5, 2).cast(pl.Int32), db=c("attempts").fill_null(0) + c("sacks_suffered").fill_null(0)).filter(c("db") > 0)
    career: dict = {}
    for pid, s, w, n in st.sort("season", "week").select("gsis_id", "season", "week", "db").iter_rows():
        career.setdefault(pid, []).append((s * 100 + w, n))
    x = flags.join(probable_starters(), on=["game_id", "team"], how="left").sort("team", "season", "week")
    out = []
    for _, g in x.group_by(["team", "season"], maintain_order=True):
        starts: dict = {}
        for r in g.to_dicts():
            if r["p"] is not None:
                prob = r["last"] if r["p"] >= 0.5 else None
                main = max(starts, key=starts.get) if starts else None
                bk = prob is None or (main is not None and prob != main)
                seen = sum(n for k, n in career.get(prob, []) if k < r["season"] * 100 + r["week"]) if prob else 0
                out.append({"game_id": r["game_id"], "team": r["team"], "bk": bk, "few": seen < 100})
            starts[r["qb_id"]] = starts.get(r["qb_id"], 0) + 1
    return pl.DataFrame(out)


def i384(flags: pl.DataFrame) -> pl.DataFrame:
    print("\n=== I384: a probable backup start lowers the pass rate (pace, next game) ===")
    bk = backup_rows(flags)
    keep = []
    for variant in ("dropbacks_full", "runs_full", "proe_shrunk"):
        h = M.walk("pace", variant).join(bk, on=["game_id", "team"], how="inner").sort("game_id", "team")
        season, miss, mean, y = (h[k].to_numpy() for k in ("season", "miss", "mean", "y"))
        flag, few = h["bk"].to_numpy(), h["few"].to_numpy()
        key = season * 100 + h["week"].to_numpy()

        def walk(f_, few_, miss_, years):
            shift = np.zeros(len(mean))
            for T in years:
                for side in (True, False):
                    past = f_ & (few_ == side) & (season < T)
                    if past.sum() >= 10:
                        shift[f_ & (few_ == side) & (season == T)] = miss_[past].mean()
            return mean + shift, shift

        print(f"\n{variant}:")
        for label, years in (("test 2016-2024", M.TEST), ("earlier 2015", range(2015, 2016))):
            yr = np.isin(season, list(years))
            a, shift = walk(flag, few, miss, years)
            f = flag & yr
            gf, ga = M.gain(a[f], mean[f], y[f], key[f]), M.gain(a[yr], mean[yr], y[yr], key[yr])
            copies = []
            for k in range(M.COPIES):
                z = shuffle_within(np.column_stack([flag, few]), season, np.ones(len(mean), bool), 7000 + k)
                az, _ = walk(z[:, 0], z[:, 1], miss, years)
                sel = z[:, 0] & yr
                copies.append(M.gain(az[sel], mean[sel], y[sel], key[sel])[0])
            print(f"  {label}: backup rows {f.sum():,} ({(f & few).sum()} under 100 seen): {M.fmt(gf)}; every row {M.fmt(ga)}; copies' best {100 * max(copies):+.2f}%; beats all {gf[0] > max(copies)}")
            for side, name in ((True, "under 100 / unknown"), (False, "100+")):
                sel = f & (few == side)
                if sel.sum():
                    print(f"      {name}: {sel.sum()} rows, mean miss {miss[sel].mean():+.4f}, shift applied {shift[sel].mean():+.4f}")
            ROWS.extend(M.season_rows("I384", f"{variant} ({label})", season[f], a[f], mean[f], y[f], gf))
        add = {"dropbacks_full": -3.0, "runs_full": 3.0, "proe_shrunk": -0.03}[variant]
        _, s0 = walk(flag, few, miss, M.TEST)
        _, s1 = walk(flag, few, miss + add * flag, M.TEST)
        yr = np.isin(season, list(M.TEST))
        null = []
        for k in range(M.COPIES):
            z = shuffle_within(np.column_stack([flag, few]), season, np.ones(len(mean), bool), 7500 + k)
            _, z0 = walk(z[:, 0], z[:, 1], miss, M.TEST)
            _, z1 = walk(z[:, 0], z[:, 1], miss + add * flag, M.TEST)
            null.append((z1 - z0)[z[:, 0] & yr].mean())
        print(f"  planted {add:+g} on backup rows: the shift moves {(s1 - s0)[flag & yr].mean():+.4f}; with the flags shuffled {np.mean(null):+.4f}")
        _, shift = walk(flag, few, miss, range(2016, 2025))
        keep.append(h.select("game_id", "team", "season").with_columns(pl.Series(f"i384_{variant}", shift)))
    return keep


def boards(shifts: list) -> None:
    """The passing and rushing boards (next game, 2019-2024) with the shift as an added column."""
    from pcf.baselines.crude import yardstick as Y

    f = shifts[0].drop("season")
    for s in shifts[1:]:
        f = f.join(s.drop("season"), on=["game_id", "team"], how="left")
    for target, cols in (("passing", ["i384_dropbacks_full", "i384_proe_shrunk"]), ("rushing", ["i384_runs_full"])):
        board = Y.load_board(target, "next")
        frame = board.features.select(*board.keys, "team").join(f.select("game_id", "team", *cols), on=["game_id", "team"], how="left").select(*board.keys, *cols)
        r = Y.score_input(board, frame, f"I384 {target}", fill=0.0, beside=("participation",), copies=19, seed=2026)
        print(f"  {target} board: beside participation {100 * r['alone']:+.3f}% ({100 * r['alone_lo']:+.3f} to {100 * r['alone_hi']:+.3f}); copies' best {100 * r['copies_max']:+.3f}%; counts {r['counts']}")


def main() -> None:
    d = S.rows(QBT).filter(c("season") <= 2024)
    i380(d)
    flags = M.flags()
    off = M.walk("team-efficiency", "off_next3_ridge").select("game_id", "team", "mean", "y", "miss", "season", "week")
    off = off.join(flags.drop("season", "week"), on=["game_id", "team"], how="inner").sort("game_id", "team")
    off = off.join(scheme(flags), on=["game_id", "team"], how="left", maintain_order="left")
    off = off.join(tenure(flags), on=["game_id", "team"], how="left", maintain_order="left")
    off = off.with_columns(c("t_team", "t_coach").fill_null(0))
    print("\n=== I381: the scheme after a QB change, beside I54's flat shift ===")
    beside_flat("I381", off, {"shift so far (pass rate, air yards)": ["d_proe", "d_air"], "pre-change levels (secondary)": ["pre_proe", "pre_air"]})
    print("\n=== I382: the new starter's time with the team and coach, beside I54's flat shift ===")
    f = off.filter(c("qb_change_1_4"))
    print("flagged rows by the new starter's earlier seasons here:", f.group_by("t_team").agg(n=pl.len(), miss=c("miss").mean()).sort("t_team").rows())
    print("by his earlier seasons under this coach:", f.group_by("t_coach").agg(n=pl.len(), miss=c("miss").mean()).sort("t_coach").rows())
    beside_flat("I382", off, {"both tenures": ["t_team", "t_coach"], "team only": ["t_team"], "coach only": ["t_coach"]})
    sh = i384(flags)
    print("\nI384 on the yardstick's boards:")
    boards(sh)
    pl.DataFrame(ROWS, infer_schema_length=None).write_csv(M.HERE / "n21_qb_seasons.csv")


if __name__ == "__main__":
    main()
