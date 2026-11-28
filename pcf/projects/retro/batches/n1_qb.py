# ruff: noqa: E501
"""Night batch N1, participation v2: I51, a probable starting QB instead of a yes-or-no one.

Rows: every team-game, regular season and playoffs, whose team has a known last starter (the
starting QB of its previous game, from the schedule's `<side>_qb_id`, which is known at that
game's kickoff). The outcome: the same QB starts this game (that game's `<side>_qb_id`: known only
at kickoff, so it is only ever the outcome). What is known at the Saturday run about the last
starter, through Friday's report: his final report status (Questionable, Doubtful, Out), his final
practice line (did not, limited, full, not listed), whether he is on this week's 53 (the roster
spine, known at the week's start) or on a reserve list (`roster_week`, 2016 on), whether he was
injured in his last game (the play-by-play's named injuries, known the next day), his share of
last game's snaps, his run of straight starts, and whether this is the season's first game.
The chance: a logistic on those, walk-forward by season from 2013 (snap counts start then):
2016-2024 are the test seasons, 2014-2015 the earlier-seasons check (W14), per season saved to
`n1_qb_seasons.csv` (W13). The 2025 vault is never read.

R5's rule (player-pace#R5): a change is "visible by Saturday" when the last starter is listed Out
or Doubtful, or isn't on the 53 or is on a reserve list. It saw 32% of real changes in 2016-2024
(4,952 team-games). It's rebuilt here on the same rows, since player-pace's code was removed.

Odds are the row's own (IDEAS.md): Claude 2026-11-15, medium: holds; visible changes rise to 40 to
50%; benchings stay invisible.
Pass rule, written before the run (2026-11-28), from the row's "how we'd know": on 2016-2024,
- calibrated: calibration error under 3 points and slope within 0.9-1.1 (the bars `active` uses);
- the share of real changes given a chance below 50% is at least 40% and at least 8 points above
  the rule's share on the same rows ("well above 32%").
Claude's size (40-50%) is scored on that share.

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n1_qb.py > projects/retro/batches/n1_qb.txt
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression

from pcf.data.tables.store import load
from pcf.experts.availability import checks as K

c = pl.col
HERE = Path(__file__).parent
ALL = list(range(2013, 2025))
TEST = list(range(2016, 2025))
EARLY = [2014, 2015]
X = ["q", "d", "o", "dnp", "lp", "fp", "off_53", "reserve", "injured_last", "last_share", "streak", "first_game", "pulled"]


def ll(p, y):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def main() -> None:
    g = load("game", parts=["schedule", "pregame"], seasons=ALL)
    g = g.select("game_id", "season", "week", "game_type", "kickoff", "home_team", "away_team", "home_qb_id", "away_qb_id")
    tg = pl.concat([
        g.select("game_id", "season", "week", "game_type", "kickoff", team="home_team", starter="home_qb_id"),
        g.select("game_id", "season", "week", "game_type", "kickoff", team="away_team", starter="away_qb_id"),
    ]).filter(c("starter").is_not_null()).sort("team", "kickoff")  # fmt: skip
    tg = tg.with_columns(
        last=c("starter").shift(1).over("team"),
        last_game=c("game_id").shift(1).over("team"),
        first_game=(c("season") != c("season").shift(1).over("team")).cast(pl.Float64),
    ).filter(c("last").is_not_null())
    # the run of straight starts by the last starter, up to his last game
    tg = tg.with_columns(same=(c("starter") == c("starter").shift(1).over("team")).fill_null(False))
    tg = tg.with_columns(run_id=(~c("same")).cast(pl.Int32).cum_sum().over("team"))
    tg = tg.with_columns(run_len=pl.int_range(1, pl.len() + 1).over("team", "run_id"))
    tg = tg.with_columns(streak=c("run_len").shift(1).over("team").cast(pl.Float64).clip(0, 17))
    tg = tg.with_columns(y=(c("starter") == c("last")).cast(pl.Float64))

    pg = load("player_game", parts=["roster", "injury", "snaps"], seasons=ALL)
    pg = pg.select("gsis_id", "game_id", "on_roster", "report_status", "practice_status", "offense_pct")
    spine = pg.filter(c("on_roster").fill_null(True)).select(gsis_id="gsis_id", game_id="game_id", on53=pl.lit(1.0))
    rep = pg.select("gsis_id", "game_id", "report_status", "practice_status")
    snaps = pg.select(last=c("gsis_id"), last_game=c("game_id"), last_share=c("offense_pct").fill_null(0.0))
    inj = load("player_game", parts=["injured"], seasons=ALL).select(last="gsis_id", last_game="game_id", injured_last=pl.lit(1.0))
    rw = load("roster_week", parts=["status"], seasons=[s for s in ALL if s >= 2016]).select(last="gsis_id", game_id="game_id", reserve=c("reserve").cast(pl.Float64))
    d = (
        tg.join(spine.rename({"gsis_id": "last"}), on=["last", "game_id"], how="left")
        .join(rep.rename({"gsis_id": "last"}), on=["last", "game_id"], how="left")
        .join(snaps, on=["last", "last_game"], how="left")
        .join(inj.unique(["last", "last_game"]), on=["last", "last_game"], how="left")
        .join(rw.unique(["last", "game_id"]), on=["last", "game_id"], how="left")
    )
    ps = c("practice_status").fill_null("")
    d = d.with_columns(
        q=(c("report_status") == "Questionable").fill_null(False).cast(pl.Float64),
        d=(c("report_status") == "Doubtful").fill_null(False).cast(pl.Float64),
        o=(c("report_status") == "Out").fill_null(False).cast(pl.Float64),
        dnp=ps.str.starts_with("Did Not").cast(pl.Float64),
        lp=ps.str.starts_with("Limited").cast(pl.Float64),
        fp=ps.str.starts_with("Full").cast(pl.Float64),
        off_53=(1.0 - c("on53").fill_null(0.0)),
        reserve=c("reserve").fill_null(0.0),
        injured_last=c("injured_last").fill_null(0.0),
        last_share=c("last_share").fill_null(0.0),
        step=c("game_id").str.slice(0, 7),
    ).with_columns(pulled=(c("last_share") < 0.6).cast(pl.Float64), streak=c("streak").fill_null(0.0))
    d = d.with_columns(c(k).cast(pl.Float64).fill_nan(0.0).fill_null(0.0) for k in X)
    d = d.with_columns(
        rule=((c("o") == 1) | (c("d") == 1) | (c("off_53") == 1) | (c("reserve") == 1)).cast(pl.Float64)
    )
    print(f"team-games {d.height:,}, seasons {d['season'].min()}-{d['season'].max()}; last starter starts {d['y'].mean():.3f}")

    p = np.full(d.height, np.nan)
    s, x, y = d["season"].to_numpy(), d.select(X).to_numpy().astype(float), d["y"].to_numpy().astype(int)
    for season in [*EARLY, *TEST]:
        tr, te = s < season, s == season
        p[te] = LogisticRegression(C=1.0, max_iter=5000).fit(x[tr], y[tr]).predict_proba(x[te])[:, 1]
    d = d.with_columns(p=pl.Series(p))
    fit = LogisticRegression(C=1.0, max_iter=5000).fit(x[s <= 2024], y[s <= 2024])
    print("coefficients, fit on 2013-2024 (log-odds the last starter starts): " + ", ".join(f"{k} {v:+.2f}" for k, v in zip(X, fit.coef_[0], strict=True)))

    rows = []
    for window, ss in (("2016-2024", TEST), ("2014-2015 (earlier seasons)", EARLY), *[(str(v), [v]) for v in [*EARLY, *TEST]]):
        w = d.filter(c("season").is_in(ss))
        pv, yv = w["p"].to_numpy(), w["y"].to_numpy()
        ch = yv == 0
        base = np.full_like(pv, d.filter(c("season") < min(ss))["y"].mean())
        r = {
            "window": window, "team_games": w.height, "changes": int(ch.sum()),
            "said_change": float((pv[ch] < 0.5).mean()), "rule_saw": float((w["rule"].to_numpy()[ch] == 1).mean()),
            "false_alarms": float((pv[~ch] < 0.5).mean()), "rule_false": float((w["rule"].to_numpy()[~ch] == 1).mean()),
            "error_pts": K.calibration_error(pv, yv), "slope": K.calibration_slope(pv, yv),
            "log_loss": float(ll(pv, yv).mean()), "log_loss_base_rate": float(ll(base, yv).mean()),
            "mean_chance_on_changes": float(pv[ch].mean()),
        }  # fmt: skip
        rows.append(r)
    t = pl.DataFrame(rows)
    t.write_csv(HERE / "n1_qb_seasons.csv")
    with pl.Config(float_precision=3, tbl_width_chars=220, tbl_rows=20, tbl_cols=20):
        print(t)
    w = d.filter(c("season").is_in(TEST))
    print("\n2016-2024, by the chance given (said) and what happened (the last starter started)")
    w = w.with_columns(bin=(c("p") * 10).floor().clip(0, 9) / 10)
    with pl.Config(float_precision=3, tbl_rows=20):
        print(w.group_by("bin").agg(n=pl.len(), said=c("p").mean(), was=c("y").mean()).sort("bin"))
    ch = w.filter(c("y") == 0)
    print("\nWhy the rebuilt rule sees more than R5's 32%: each of its parts alone, share of the 2016-2024 changes")
    for name, e in (("Out or Doubtful", (c("o") + c("d")) > 0), ("off this week's 53", c("off_53") == 1), ("on a reserve list", c("reserve") == 1)):
        print(f"  {name:<20} {ch.select(e.mean()).item():.3f}")
    print("\nReal changes, 2016-2024: what the last starter's Saturday looked like")
    with pl.Config(float_precision=3, tbl_rows=20):
        print(ch.group_by(
            kind=pl.when(c("rule") == 1).then(pl.lit("ruled out or off the 53"))
            .when(c("q") == 1).then(pl.lit("Questionable"))
            .when((c("dnp") + c("lp")) > 0).then(pl.lit("limited or no practice, not listed"))
            .when(c("pulled") == 1).then(pl.lit("healthy, pulled last game (under 60%)"))
            .otherwise(pl.lit("healthy, played most of last game"))
        ).agg(n=pl.len(), said=c("p").mean(), under_half=(c("p") < 0.5).mean()).sort("n", descending=True))  # fmt: skip


if __name__ == "__main__":
    main()
