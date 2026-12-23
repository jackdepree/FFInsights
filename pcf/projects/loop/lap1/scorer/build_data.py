"""Builds lap 1's frozen files (once): `python build_data.py [--data <folder>]`.

Writes, in <data>/interim/loop_lap1/<stage>/ (never in git): lines.parquet (what a try is given for
each real line, known before kickoff), history.parquet (every QB/RB/WR/TE player-game with its
results, 2016 on), outcomes.parquet (what happened to each line: the scorer's only), manifest.json.
Stages: `search` = through 2024 (no 2025 row exists in it), `gate` = through 2025 week 13.

The props vault: nothing from 2026 is read. Every table read goes through `read_part`, which refuses
a season from VAULT_FIRST on, and the lines are filtered in the scan.
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import argparse
import hashlib
import json

import numpy as np
import polars as pl

import context

c = pl.col
STATS = paths.STAT_ORDER
EXTRA = ["receiving_air_yards", "receiving_yards_after_catch", "passing_epa", "receiving_epa", "rushing_epa", "sacks_suffered"]
SEASONS = range(2016, paths.LAST_SEASON + 1)
KEYS = ["gsis_id", "game_id", "stat"]
POSITIONS = ["QB", "RB", "WR", "TE"]
FUNNEL_ROWS = ["shipped_targets", "shipped_carries", "p_active", "p_snap", "snap_hat", "team_targets_fc", "team_carries_fc"]
REGISTRY_RUN = "3eb90c49c3e6446b9cea9af222e5184b"  # player-opportunity history_runs[1] in projects/registry.yaml
MARKETS = {"Total Passing Yards": "passing_yards", "Total Rushing Yards": "rushing_yards",
           "Total Receiving Yards": "receiving_yards", "Total Receptions": "receptions"}  # fmt: skip


class Vault(Exception):
    """A read of the props vault (2026) was asked for."""


def read_part(data, table: str, season: int) -> pl.DataFrame:
    """One season of a table. Refuses the vault: the only way this build reads a table."""
    if season >= paths.VAULT_FIRST:
        raise Vault(f"season {season} is in the props vault")
    return pl.read_parquet(data / "tables" / table / f"season={season}" / "data.parquet")


def stack(data, table: str, seasons) -> pl.DataFrame:
    return pl.concat([read_part(data, table, s) for s in seasons], how="diagonal_relaxed")


def real_lines(data) -> tuple[pl.DataFrame, pl.DataFrame]:
    """ESPN BET's real line for each player, game and stat, and a count of what was dropped.

    A line is listed once per side (over, under), so the real (open, close) pair is the one listed
    MORE THAN ONCE; an alternate line (a rung of the ladder) is listed once. 2024 lists the real line
    twice; 2025 lists it three times for receptions and some yardage lines (the rule 'exactly twice'
    dropped those). A player-game with exactly one repeated pair is kept; with none (the book offered
    only the ladder) or with two or more it is dropped. No result is used."""
    p = (
        pl.scan_parquet(data / "interim" / "espn_odds" / "props.parquet")
        .filter((c("season") < paths.VAULT_FIRST) & (c("seasontype") == 2) & (c("provider_name") == "ESPN BET"))
        .with_columns(stat=c("market_name").str.replace(r"\s*\(incl.*\)", "").str.strip_chars().replace_strict(MARKETS, default=None))
        .filter(c("stat").is_not_null() & c("gsis_id").is_not_null() & c("current_line").is_not_null())
        .collect()
    )
    k = ["season", "week", "game_id", "gsis_id", "stat"]
    g = p.group_by([*k, "open_line", "current_line"]).agg(r=pl.len(), kickoff=c("kickoff").first())
    allk = g.group_by(k).agg(pairs=pl.len()).with_columns(kind=pl.lit("ladder only"))
    rep = g.filter(c("r") >= 2)
    n = rep.group_by(k).agg(n=pl.len(), r=c("r").max())
    kept = rep.join(n.filter(c("n") == 1).select(k), on=k, how="semi")
    audit = (
        allk.join(n, on=k, how="left")
        .with_columns(n=c("n").fill_null(0))
        .group_by("season", "stat")
        .agg(player_lines=pl.len(), kept=(c("n") == 1).sum(), no_repeated_pair=(c("n") == 0).sum(), several_repeated=(c("n") > 1).sum())
        .sort("season", "stat")
    )
    out = kept.select(*k, open=c("open_line"), close=c("current_line"), n_listed=c("r"), kickoff_text="kickoff")
    return out, audit


def history(data, upto: int) -> pl.DataFrame:
    """Every rostered QB/RB/WR/TE player-game 2016 on, with its results (zeros filled for a player who played)."""
    seasons = [s for s in SEASONS if s <= upto // 100]
    ro = stack(data, "player_game/roster", seasons).filter(c("position").is_in(POSITIONS))
    ro = ro.select("gsis_id", "game_id", "season", "week", "team", "opponent", pos="position", years_exp="years_exp", height="height", weight="weight", birth_date="birth_date", entry_year="entry_year", draft_number="draft_number")
    st = stack(data, "player_game/stats", seasons).select(
        "gsis_id", "game_id", "attempts", "completions", "carries", "targets", *STATS, *EXTRA
    )
    sn = stack(data, "player_game/snaps", seasons).select("gsis_id", "game_id", "offense_snaps", "offense_pct")
    sch = stack(data, "team_game/schedule", seasons).select("game_id", "team", "home", "rest", "kickoff")
    pre = stack(data, "team_game/pregame", seasons).select("game_id", "team", "spread", "total_line")
    h = (
        ro.join(st, on=["gsis_id", "game_id"], how="left").join(sn, on=["gsis_id", "game_id"], how="left")
        .join(sch, on=["game_id", "team"], how="left")
        .join(pre, on=["game_id", "team"], how="left")
    )  # fmt: skip
    # played: on offense for at least one snap, or a stat row with any attempt, carry or target
    played = (c("offense_snaps").fill_null(0) > 0) | (c("attempts").fill_null(0) + c("carries").fill_null(0) + c("targets").fill_null(0) > 0)
    h = h.with_columns(played=played, gw=c("season") * 100 + c("week"), home=c("home").cast(pl.Int8))
    h = h.with_columns(*[c(x).fill_null(0) for x in ["attempts", "completions", "carries", "targets", *STATS, *EXTRA]])
    # the QB who threw most for his team in this game (a result of the game: history only), and static facts
    qbtop = h.filter(c("attempts") > 0).sort("attempts", descending=True, maintain_order=True).group_by("team", "game_id").agg(qb_top_id=c("gsis_id").first())
    h = h.join(qbtop, on=["team", "game_id"], how="left")
    dp = stack(data, "draft_pick/pick", range(1980, SEASONS[-1] + 1)).filter(c("gsis_id").is_not_null()).select("gsis_id", draft_round="round", draft_pick="pick").unique("gsis_id")
    h = h.join(dp, on="gsis_id", how="left").with_columns(age_days=(c("kickoff").dt.date() - c("birth_date").cast(pl.Date)).dt.total_days()).drop("birth_date")
    h = h.with_columns(
        implied_total=c("total_line") / 2 - c("spread") / 2,
        snap_share=c("offense_pct").fill_null(0),
    ).drop("offense_pct")  # fmt: skip
    return h.filter(c("gw") <= upto).sort("gsis_id", "gw", "game_id").unique(["gsis_id", "game_id"], keep="first", maintain_order=True)


def team_context(data, upto: int) -> pl.DataFrame:
    """Team volume and what the opponent has allowed, each from the team's last 8 games before this one."""
    seasons = [s for s in SEASONS if s <= upto // 100]
    t = stack(data, "team_game/stats", seasons).select("season", "team", "game_id", "attempts", "carries")
    sch = stack(data, "team_game/schedule", seasons).select("game_id", "team", "opponent", "week")
    t = t.join(sch, on=["game_id", "team"]).with_columns(gw=c("season") * 100 + c("week")).filter(c("gw") <= upto)
    opp = t.select("game_id", opponent="team", allowed_att="attempts", allowed_car="carries")
    t = t.join(opp, on=["game_id", "opponent"], how="left").sort("team", "gw")
    r8 = lambda x: c(x).shift(1).rolling_mean(8, min_samples=3).over("team")  # noqa: E731
    return t.select("team", "game_id", team_att_r8=r8("attempts"), team_car_r8=r8("carries"), gw="gw",
                    allowed_att=c("allowed_att"), allowed_car=c("allowed_car"), opponent="opponent")  # fmt: skip


def injuries(data, upto: int) -> pl.DataFrame:
    """The injury report as it stood a day before kickoff (the Saturday run): rows whose known_at is later are left out."""
    seasons = [s for s in SEASONS if s <= upto // 100]
    inj = stack(data, "player_game/injury", seasons).select("gsis_id", "game_id", "report_status", "practice_status", "known_at")
    ko = stack(data, "team_game/schedule", seasons).select("game_id", "kickoff").unique("game_id")
    return (
        inj.join(ko, on="game_id", how="left")
        .filter(c("known_at") <= c("kickoff") - pl.duration(days=1))
        .sort("known_at").unique(["gsis_id", "game_id"], keep="last")
        .select("gsis_id", "game_id", "report_status", "practice_status")
    )  # fmt: skip


def player_state(h: pl.DataFrame) -> pl.DataFrame:
    """Per player-game row: what his own past games (played ones only, strictly before) say."""
    pl_ = h.filter(c("played")).sort("gsis_id", "gw")
    g = "gsis_id"
    # the state after each played game; any row then takes the latest state strictly before it
    after = pl_.select(
        "gsis_id", gw_after="gw",
        **{f"{s}_r8": c(s).rolling_mean(8, min_samples=2).over(g) for s in [*STATS, "targets", "carries", "attempts", "snap_share"]},
        **{f"{s}_r3": c(s).rolling_mean(3, min_samples=1).over(g) for s in STATS},
        **{f"{s}_sd8": c(s).rolling_std(8, min_samples=3).over(g) for s in STATS},
        snap_last="snap_share", games_played=pl.int_range(1, pl.len() + 1).over(g),
        air_r8=c("receiving_air_yards").rolling_mean(8, min_samples=2).over(g), yac_r8=c("receiving_yards_after_catch").rolling_mean(8, min_samples=2).over(g),
        team_after="team", team_games=pl.int_range(1, pl.len() + 1).over(g, "team"),
    ).with_columns(
        catch_rate_r8=pl.when(c("targets_r8") > 0).then(c("receptions_r8") / c("targets_r8")),
        air_per_target_r8=pl.when(c("targets_r8") > 0).then(c("air_r8") / c("targets_r8")),
        yac_per_rec_r8=pl.when(c("receptions_r8") > 0).then(c("yac_r8") / c("receptions_r8")),
    ).drop("air_r8", "yac_r8").sort("gsis_id", "gw_after")  # fmt: skip
    return after


def player_features(h: pl.DataFrame, after: pl.DataFrame) -> pl.DataFrame:
    left = h.select("gsis_id", "game_id", "gw").with_columns(gw_before=c("gw") - 1).sort("gw_before")
    out = left.join_asof(after.sort("gw_after"), left_on="gw_before", right_on="gw_after", by="gsis_id", strategy="backward")
    return out.drop("gw", "gw_before", "gw_after", "team_after", "team_games")


def build(data, stage: str) -> dict:
    last = paths.STAGES[stage]["last"]
    h = history(data, last)
    tc = team_context(data, last)
    after = player_state(h)
    pf = player_features(h, after)
    lines, audit = real_lines(data)
    lines = lines.filter((c("season") * 100 + c("week")) <= last)
    # funnel's frozen rows hold the shipped forecasts of targets and carries (RB, WR, TE), 2016-2024 only
    fr = pl.read_parquet(data / "interim" / "funnel" / "final" / "rows.parquet").select("gsis_id", "game_id", *FUNNEL_ROWS)
    man = json.loads((data / "interim" / "funnel" / "final" / "manifest.json").read_text(encoding="utf-8"))
    if man["shipped_run"] != REGISTRY_RUN:
        raise ValueError("the funnel's rows were built from a different run than the registry's shipped one")
    hh = h.join(pf, on=["gsis_id", "game_id"], how="left")
    team_cols = tc.select("team", "game_id", "team_att_r8", "team_car_r8")
    # the opponent's allowed volume: the opponent's own allowed numbers, from ITS last 8 games
    opp = tc.sort("team", "gw").with_columns(
        opp_allowed_att_r8=c("allowed_att").shift(1).rolling_mean(8, min_samples=3).over("team"),
        opp_allowed_car_r8=c("allowed_car").shift(1).rolling_mean(8, min_samples=3).over("team"),
    ).select(opponent_team="team", game_id="game_id", opp_allowed_att_r8="opp_allowed_att_r8", opp_allowed_car_r8="opp_allowed_car_r8")  # fmt: skip
    ln = (
        lines.join(hh.drop("played", *STATS, *EXTRA, "qb_top_id", "attempts", "completions", "carries", "targets", "offense_snaps", "snap_share"), on=["gsis_id", "game_id"], how="inner")
        .join(team_cols, on=["team", "game_id"], how="left")
        .join(opp, left_on=["opponent", "game_id"], right_on=["opponent_team", "game_id"], how="left")
        .join(fr, on=["gsis_id", "game_id"], how="left")
        .join(injuries(data, last), on=["gsis_id", "game_id"], how="left")
        .with_columns(gw=c("season") * 100 + c("week"), moved=c("close") - c("open"))
        .rename({"kickoff": "kickoff_ts"})
        .drop("kickoff_text", "season_right", "week_right", strict=False)
    )  # fmt: skip
    seasons = [s for s in SEASONS if s <= last // 100]
    ln = context.attach(ln, context.build(data, last, stack, h, injuries(data, last), seasons), after)
    if stage == "search" and ln.filter(c("season") > 2024).height:
        raise ValueError("the search stage holds a 2025 row")
    # outcomes: the result of each line, a void when he didn't play, a push when the result equals the line
    y = h.select("gsis_id", "game_id", "played", *STATS).unpivot(index=["gsis_id", "game_id", "played"], on=STATS, variable_name="stat", value_name="y")
    oc = ln.select(*KEYS, "gw", "close").join(y, on=KEYS, how="left").with_columns(
        void=~c("played").fill_null(False),
        push=(c("y") == c("close")),
        over=(c("y") > c("close")).cast(pl.Int8),
    ).drop("close")  # fmt: skip
    # past results of each line, on the history rows
    wide = ln.select("gsis_id", "game_id", "stat", "open", "close").pivot(on="stat", index=["gsis_id", "game_id"], values=["open", "close"], aggregate_function="first")
    ren = {}
    for x in wide.columns:
        if x.startswith(("open_", "close_")) and x.split("_", 1)[1] in STATS:
            a, b = x.split("_", 1)
            ren[x] = f"line_{a}_{b}"
    hist = hh.join(wide.rename(ren), on=["gsis_id", "game_id"], how="left")
    return {"lines": ln.sort("gw", "game_id", "gsis_id", "stat"), "history": hist, "outcomes": oc.sort("gw", "game_id", "gsis_id", "stat"), "audit": audit}


def write(data, stage: str, parts: dict) -> None:
    d = paths.HOME / stage
    d.mkdir(parents=True, exist_ok=True)
    files = {}
    for name in ("lines", "history", "outcomes"):
        parts[name].write_parquet(d / f"{name}.parquet")
        files[f"{name}.parquet"] = hashlib.sha256((d / f"{name}.parquet").read_bytes()).hexdigest()
    man = {"stage": stage, "last_gw": paths.STAGES[stage]["last"], "scored": list(paths.STAGES[stage]["scored"]),
           "shipped_run": REGISTRY_RUN, "files": files}  # fmt: skip
    (d / "manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    parts["audit"].write_csv(d / "line_audit.csv")
    print(f"{stage}: {parts['lines'].height:,} lines, {parts['history'].height:,} player-games, in {d}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(paths.DATA))
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    data = paths.Path(a.data)
    for stage in paths.STAGES:
        if (paths.HOME / stage / "manifest.json").exists() and not a.force:
            raise SystemExit(f"{paths.HOME / stage} already holds frozen files; use --force to rebuild")
        write(data, stage, build(data, stage))


if __name__ == "__main__":
    main()
