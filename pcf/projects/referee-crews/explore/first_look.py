# ruff: noqa: E501
"""referee-crews, first look (2026-12-07): the data, the noise ceiling, I414 (does a crew's rate repeat), H185 (team flags a
drive over the referees' average) and H186 (crew flags over expected against raw), by ways 1 and 2.
Pass rules: BRIEF.md (committed ffefd37, before any run). Discovery only; the 2025 vault is never read.
Run from pcf/:  python projects/referee-crews/explore/first_look.py > projects/referee-crews/explore/first_look.txt
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.linear_model import Ridge

sys.path.insert(0, str(Path(__file__).parent))
import common as cm  # noqa: E402

c = pl.col


def rr(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    m = ~(np.isnan(a) | np.isnan(b))
    return float(np.corrcoef(a[m], b[m])[0, 1])


def team_games(p: pl.DataFrame, g: pl.DataFrame) -> pl.DataFrame:
    """One row per team-game: the flags it committed on offense and on defense, and its drives."""
    pen = p.filter(c("penalty") == 1).drop_nulls("penalty_team")
    off = pen.filter(c("penalty_team") == c("posteam")).group_by("game_id", team=c("penalty_team")).agg(off_flags=pl.len())
    dfn = pen.filter(c("penalty_team") == c("defteam")).group_by("game_id", team=c("penalty_team")).agg(def_flags=pl.len())
    allf = pen.group_by("game_id", team=c("penalty_team")).agg(team_flags=pl.len())
    dr = p.drop_nulls("posteam").group_by("game_id", team=c("posteam")).agg(drives=c("fixed_drive").n_unique())
    base = pl.concat([g.select("game_id", "season", "week", "crew", "gameday", "gametime", team=c(s)) for s in ("home_team", "away_team")])
    t = base.join(dr, on=["game_id", "team"], how="left").join(off, on=["game_id", "team"], how="left").join(dfn, on=["game_id", "team"], how="left").join(allf, on=["game_id", "team"], how="left")
    return t.with_columns(c("off_flags", "def_flags", "team_flags").fill_null(0)).sort("gameday", "gametime", "game_id")


def main() -> None:
    p = cm.plays()
    g = cm.games(p)
    print("== THE DATA ==")
    print(f"  games {g.height:,} (2015-2024), crews (referees by name) {g['crew'].n_unique()}, missing crew {g['crew'].is_null().sum()}")
    print(f"  flagged plays a game {g['flags'].mean():.2f} (sd {g['flags'].std():.2f}); drives a game {g['drives'].mean():.1f}")
    print("  by season:", ", ".join(f"{s} {v:.1f}" for s, v in g.group_by("season").agg(c("flags").mean()).sort("season").iter_rows()))
    cats = [*cm.CATS, "flag_run", "flag_deep"]
    print("  a game, by category:", ", ".join(f"{k} {g[k].mean():.2f}" for k in cats))

    # ---- the noise ceiling and I414: how much of a game's flags is the crew's?
    print("\n== THE NOISE CEILING (way 1) ==")
    reg = g.filter((c("game_type") == "REG") & c("crew").is_not_null())
    # every rate is taken against its season's league mean first, so a shift between seasons (2020: 11.1 a game, 2015: 13.7) doesn't pass for a crew's habit
    reg = reg.with_columns(**{x: c(x) - c(x).mean().over("season") for x in ["flags", *cats]})
    cs = reg.with_columns(half=pl.int_range(pl.len()).over("crew", "season") % 2)
    for col in ["flags", *cats]:
        h = cs.group_by("crew", "season", "half").agg(v=c(col).mean()).pivot(on="half", index=["crew", "season"], values="v").drop_nulls()
        r = rr(h["0"], h["1"])
        sb = 2 * r / (1 + r) if r > -1 else np.nan
        y = reg.group_by("crew", "season").agg(v=c(col).mean(), n=pl.len())
        j = y.join(y.with_columns(season=c("season") + 1), on=["crew", "season"], suffix="_prev")
        ss = cm.boot(lambda ix, j=j: rr(j["v"].to_numpy()[ix], j["v_prev"].to_numpy()[ix]), j["crew"].to_numpy())
        print(f"  {col:<11} crew-season split halves {r:+.2f} (a season {sb:+.2f}); season to season {cm.fmt(ss, d=2)} ({j.height} pairs)")
    # hindsight: the crew-season mean (leave this game out) against each game's flags beyond the teams' season means
    t = team_games(p, g)
    tm = t.group_by("team", "season").agg(tf=c("team_flags").mean())
    gx = reg.join(tm.rename({"team": "home_team", "tf": "h_tf"}), on=["home_team", "season"]).join(tm.rename({"team": "away_team", "tf": "a_tf"}), on=["away_team", "season"])
    gx = gx.with_columns(res=c("flags") - c("h_tf") - c("a_tf"))
    gx = gx.with_columns(res=c("res") - c("res").mean().over("season"))
    gx = gx.with_columns(crew_loo=(c("res").sum().over("crew", "season") - c("res")) / (pl.len().over("crew", "season") - 1))
    gx = gx.drop_nans("crew_loo").drop_nulls("crew_loo")
    e0 = (gx["res"] ** 2).sum()
    e1 = ((gx["res"] - gx["crew_loo"]) ** 2).sum()
    print(f"  hindsight: the crew's season mean (this game left out) removes {100 * (1 - e1 / e0):+.1f}% of a game's flags beyond the two teams' season rates (sd of that leftover {gx['res'].std():.2f} flags)")

    # ---- I414 verdict line (pass: season-to-season r 0.3+ for flags a game)
    # (printed above as the flags row; the verdict is read in EXPLORATION.md)

    # ---- H185: team flags a drive over its referees' average
    print("\n== H185: A TEAM'S FLAGS A DRIVE OVER ITS REFEREES' AVERAGE (way 1, then way 2's additive model) ==")
    t = t.filter(c("game_id").is_in(reg["game_id"].implode()) & (c("drives") > 0))
    for side in ("off", "def"):
        col = f"{side}_flags"
        # the crew's rate for this side in its other games this season, games of this team left out
        cr = t.group_by("crew", "season").agg(cf=c(col).sum(), cd=c("drives").sum())
        ct = t.group_by("crew", "season", "team").agg(tf=c(col).sum(), td=c("drives").sum())
        crew_rate = ct.join(cr, on=["crew", "season"]).select("crew", "season", "team", crew_r=(c("cf") - c("tf")) / (c("cd") - c("td")))
        lg = t.group_by("season").agg(lg_r=c(col).sum() / c("drives").sum())
        x = t.join(crew_rate, on=["crew", "season", "team"], how="left").join(lg, on="season")
        x = x.with_columns(raw=c(col) / c("drives"), adj=(c(col) - (c("crew_r") - c("lg_r")) * c("drives")) / c("drives"))
        x = x.with_columns(half=pl.int_range(pl.len()).over("team", "season") % 2)
        res = {}
        for v in ("raw", "adj"):
            h = x.group_by("team", "season", "half").agg(r=c(col).sum() / c("drives").sum() if v == "raw" else (c("adj") * c("drives")).sum() / c("drives").sum())
            h = h.pivot(on="half", index=["team", "season"], values="r").drop_nulls().sort("team", "season")
            y = x.group_by("team", "season").agg(r=(c(v) * c("drives")).sum() / c("drives").sum())
            j = y.join(y.with_columns(season=c("season") + 1), on=["team", "season"], suffix="_p").sort("team", "season")
            res[v] = (h, j)
        hr, jr = res["raw"]
        ha, ja = res["adj"]
        teams = jr["team"].to_numpy()
        d_ss = cm.boot(lambda ix: rr(ja["r"].to_numpy()[ix], ja["r_p"].to_numpy()[ix]) - rr(jr["r"].to_numpy()[ix], jr["r_p"].to_numpy()[ix]), teams)
        d_sh = cm.boot(lambda ix: rr(ha["0"].to_numpy()[ix], ha["1"].to_numpy()[ix]) - rr(hr["0"].to_numpy()[ix], hr["1"].to_numpy()[ix]), hr["team"].to_numpy())
        print(f"  {side}: season to season raw {rr(jr['r'], jr['r_p']):+.3f}, over the referees {rr(ja['r'], ja['r_p']):+.3f}; difference {cm.fmt(d_ss)}")
        print(f"  {side}: split halves      raw {rr(hr['0'], hr['1']):+.3f}, over the referees {rr(ha['0'], ha['1']):+.3f}; difference {cm.fmt(d_sh)}")
    # way 2: an additive model of each team-game's flags: the team's side, the opponent, the crew (fit per season, ridge), then the team terms' repeat
    print("  way 2 (one additive model per season: team + opponent + crew + home, per drive; the team's own term's repeat):")
    rows = []
    for s in sorted(t["season"].unique()):
        d = t.filter(c("season") == s).join(t.filter(c("season") == s).select("game_id", opp=c("team")), on="game_id").filter(c("team") != c("opp"))
        d = d.join(g.select("game_id", "home_team"), on="game_id").with_columns(home=(c("team") == c("home_team")).cast(pl.Float64))
        for side in ("off", "def"):
            y = (d[f"{side}_flags"] / d["drives"]).to_numpy()
            X = pl.concat([d.select(c("team").alias("k")).to_dummies(), d.select(c("opp").alias("o")).to_dummies(), d.select(c("crew").alias("cr")).to_dummies(), d.select("home")], how="horizontal")
            m = Ridge(alpha=2.0).fit(X.to_numpy(), y, sample_weight=d["drives"].to_numpy())
            names = X.columns
            for nm, b in zip(names, m.coef_, strict=True):
                if nm.startswith("k_"):
                    rows.append((s, side, nm[2:], float(b)))
    te = pl.DataFrame(rows, schema=["season", "side", "team", "b"], orient="row")
    for side in ("off", "def"):
        z = te.filter(c("side") == side)
        j = z.join(z.with_columns(season=c("season") + 1), on=["team", "season", "side"], suffix="_p")
        print(f"    {side}: the team's term season to season {cm.fmt(cm.boot(lambda ix, j=j: rr(j['b'].to_numpy()[ix], j['b_p'].to_numpy()[ix]), j['team'].to_numpy()))}")

    # ---- H186: crew flags over expected against raw, on its next game's flags (walk-forward, test 2017-2024)
    print("\n== H186: THE CREW'S FLAGS OVER EXPECTED AGAINST ITS RAW RATE, ON ITS NEXT GAME (way 2) ==")
    gg = g.filter(c("crew").is_not_null())
    # teams' to-date committed flags a game (both seasons, shrunk), home and away
    tt = t.sort("gameday", "gametime", "game_id").select("game_id", "season", crew=c("team"), team_flags="team_flags")
    # per team (game_id repeats across the two teams), shrunk to the league's team rate
    tt2 = []
    for (team,), d in tt.partition_by("crew", as_dict=True).items():
        r = cm.crew_to_date(d, ["team_flags"], per=None, k=8, league=tt)
        tt2.append(r.with_columns(team=pl.lit(team)))
    tt2 = pl.concat(tt2)
    base = gg.join(tt2.select("game_id", h_t=c("team_flags_crew"), home_team="team"), on=["game_id", "home_team"], how="left")
    base = base.join(tt2.select("game_id", a_t=c("team_flags_crew"), away_team="team"), on=["game_id", "away_team"], how="left")
    raw = cm.crew_to_date(gg, ["flags"], per=None, k=16).rename({"flags_crew": "crew_raw"})
    base = base.join(raw, on="game_id", how="left").with_columns(c("h_t", "a_t", "crew_raw").fill_null(0.0))
    # base forecast walk-forward (train on earlier seasons), residuals, then the crew's to-date residual (over expected)
    seasons = sorted(base["season"].unique())
    pred = np.full(base.height, np.nan)
    Xb = base.select("h_t", "a_t").to_numpy()
    yv = base["flags"].to_numpy().astype(float)
    sv = base["season"].to_numpy()
    for s in seasons[1:]:
        tr, te_ = sv < s, sv == s
        pred[te_] = Ridge(alpha=1e-6).fit(Xb[tr], yv[tr]).predict(Xb[te_])
    base = base.with_columns(resid=pl.Series(yv - pred))
    oe = cm.crew_to_date(base.with_columns(c("resid").fill_nan(0.0).fill_null(0.0), one=pl.lit(1.0)), ["resid"], per=None, k=16).rename({"resid_crew": "crew_oe"})
    base = base.join(oe.select("game_id", "crew_oe"), on="game_id", how="left")
    test = sv >= 2017
    preds = {}
    for name, cols in {"teams": ["h_t", "a_t"], "teams + crew raw": ["h_t", "a_t", "crew_raw"], "teams + crew over expected": ["h_t", "a_t", "crew_oe"],
                       "crew raw alone": ["crew_raw"], "crew over expected alone": ["crew_oe"]}.items():  # fmt: skip
        X = base.select(cols).fill_nan(0.0).fill_null(0.0).to_numpy()
        pr = np.full(base.height, np.nan)
        for s in [x for x in seasons if x >= 2017]:
            tr, te_ = (sv < s) & (sv >= 2016), sv == s
            pr[te_] = Ridge(alpha=1e-6).fit(X[tr], yv[tr]).predict(X[te_])
        preds[name] = pr
    wk = (base["season"].cast(pl.Utf8) + "_" + base["week"].cast(pl.Utf8)).to_numpy()[test]
    y_t = yv[test]

    def g_(a, b):
        ea, eb = (y_t - preds[a][test]) ** 2, (y_t - preds[b][test]) ** 2
        return cm.boot(lambda ix: 1 - eb[ix].sum() / ea[ix].sum(), wk)

    print(f"  test games {int(test.sum()):,} (2017-2024); flags a game sd {y_t.std():.2f}")
    for a, b in [("teams", "teams + crew raw"), ("teams", "teams + crew over expected"), ("teams + crew raw", "teams + crew over expected"), ("crew raw alone", "crew over expected alone")]:
        print(f"  {b} over {a}: {cm.fmt(g_(a, b), pct=True, d=2)} of the squared error")
    print(f"  crew raw against crew over expected (to date): r {rr(base['crew_raw'], base['crew_oe']):+.2f}")


if __name__ == "__main__":
    main()
