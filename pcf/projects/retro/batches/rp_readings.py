# ruff: noqa: E501
"""Two readings promised in RP_rules.md: H328's movers, and the consistency of H330's label inputs."""

from __future__ import annotations

import numpy as np
import polars as pl
from rp_common import LAST, OL, SEED, c, expected, raw, rosters, runs, say, with_participation
from rp_tightend import plays

from pcf.validation.consistency import consistency


def corr(a: np.ndarray, b: np.ndarray) -> str:
    rg = np.random.default_rng(SEED)
    i = rg.integers(0, len(a), (4000, len(a)))
    r = [np.corrcoef(a[k], b[k])[0, 1] for k in i]
    return f"r {np.corrcoef(a, b)[0, 1]:+.2f} (90% {np.quantile(r, 0.05):+.2f} to {np.quantile(r, 0.95):+.2f}), {len(a)} pairs"


def movers() -> None:
    r = with_participation(expected(runs().filter(c("back")), "stuff", range(2016, LAST + 1)))
    # the five linemen with the most backs' runs on the field
    ol = pl.concat(
        [
            rosters(s)
            .filter(c("position").is_in(OL))
            .select(season=pl.lit(s, pl.Int32), p="gsis_id")
            for s in range(2016, LAST + 1)
        ]
    )
    on = (
        r.select("posteam", "season", p=c("on").str.split(";"))
        .explode("p")
        .join(ol, on=["season", "p"], how="semi")
    )
    five = (
        on.group_by("posteam", "season", "p")
        .len()
        .sort("posteam", "season", "len", "p", descending=[False, False, True, False])
        .group_by("posteam", "season", maintain_order=True)
        .head(5)
    )
    five = five.group_by("posteam", "season").agg(five=c("p"))
    back = (
        r.group_by("rusher_player_id", "season")
        .agg(team=c("posteam").mode().sort().first(), y=c("oe").mean(), n=pl.len())
        .filter(c("n") >= 50)
    )
    team = r.group_by("posteam", "season").agg(y=c("oe").mean())
    lead = (
        back.sort("team", "season", "n", "rusher_player_id", descending=[False, False, True, False])
        .group_by("team", "season", maintain_order=True)
        .head(1)
        .select(posteam="team", season="season", lead="rusher_player_id")
    )

    nxt = lambda d: d.with_columns(season=c("season") - 1)  # noqa: E731
    j = back.join(nxt(back), on=["rusher_player_id", "season"], suffix="_next").filter(
        c("team") != c("team_next")
    )
    say("H328 movers")
    say(
        "  a back who changed team, his stuffs over expected before and after:",
        corr(j["y"].to_numpy(), j["y_next"].to_numpy()),
    )
    new = j.join(
        team.select(team_next="posteam", season="season", there="y"),
        on=["team_next", "season"],
        how="inner",
    )
    say(
        "  the same backs, after against what their new team's backs did the season before:",
        corr(new["there"].to_numpy(), new["y_next"].to_numpy()),
    )
    t = team.join(five, on=["posteam", "season"]).join(lead, on=["posteam", "season"])
    k = t.join(nxt(t), on=["posteam", "season"], suffix="_next").filter(c("lead") != c("lead_next"))
    same = k.filter(c("five").list.set_intersection("five_next").list.len() >= 3)
    say(
        "  a line with 3+ of its five back and a new lead back, team stuffs before and after:",
        corr(same["y"].to_numpy(), same["y_next"].to_numpy()),
    )
    other = k.filter(c("five").list.set_intersection("five_next").list.len() < 3)
    say(
        "  the same with fewer than 3 of the five back:",
        corr(other["y"].to_numpy(), other["y_next"].to_numpy()),
    )


def labels() -> None:
    out = []
    for s in range(2016, LAST + 1):
        p = plays(s).with_columns(
            run=(c("play_type") == "run") & (c("qb_dropback").fill_null(0) == 0),
            players=c("on").str.split(";"),
        )
        tes = sorted(set(rosters(s).filter(c("position") == "TE")["gsis_id"]))
        games = p.group_by("game_id", "posteam", "week").agg(
            runs=c("run").sum(), backs=(~c("run")).sum()
        )
        e = (
            p.select("game_id", "posteam", "run", "players")
            .explode("players")
            .filter(c("players").is_in(tes))
        )
        per = (
            e.group_by("game_id", "posteam", gsis_id="players")
            .agg(on_runs=c("run").sum(), on_backs=(~c("run")).sum())
            .join(games, on=["game_id", "posteam"])
        )
        tg = (
            raw("pbp", s, ["game_id", "receiver_player_id", "pass_attempt", "sack"])
            .filter((c("pass_attempt") == 1) & (c("sack") == 0))
            .group_by("game_id", gsis_id="receiver_player_id")
            .len("targets")
        )
        per = per.join(tg, on=["game_id", "gsis_id"], how="left")
        out.append(
            per.filter(c("on_runs") + c("on_backs") >= 10).select(
                "gsis_id",
                "week",
                season=pl.lit(s),
                run_share=c("on_runs") / c("runs"),
                pass_share=c("on_backs") / c("backs"),
                target_rate=pl.when(c("on_backs") >= 5).then(
                    c("targets").fill_null(0) / c("on_backs")
                ),
            )
        )
    t = pl.concat(out)
    say("H330 label inputs, tight-end games:", t.height)
    for row in consistency(
        t, ["run_share", "pass_share", "target_rate"], unit="gsis_id"
    ).to_dicts():
        say(
            "  %(measure)s: week r %(week_r).2f (lo %(week_lo).2f), season r %(season_r).2f (lo %(season_lo).2f), unit-seasons %(unit_seasons)d, pairs %(season_pairs)d, %(verdict)s"
            % row
        )


if __name__ == "__main__":
    movers()
    labels()
