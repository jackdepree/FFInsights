# ruff: noqa: E501
"""Coverage stand-ins (the CEO's H179, H181; decision 0072 call 11). Free data doesn't name the
covering defender, so both are plus-minus-style rates over the defenders on the field.

- **H179, targets against a defender, against the receiver's usual share:** each targeted pass
  scores `1 - u` for its receiver's usual target share `u` (last season's share of his team's
  targets; a new receiver gets the league's average): a target to a low-share receiver is a ball
  the defense let through. A defender's value is the mean score on pass plays he was on the field
  for, over his position group's mean, shrunk. `depth`: the targets' air yards, the same way.
- **H181, the ball's destination as the defense's error:** the share of targets thrown into the
  defender's zone (corners: the outside thirds; safeties: deep; linebackers: short middle) while he
  is on the field, over his position group's share.
"""

from __future__ import annotations

import polars as pl

from pcf.experts.voe import values as V

c = pl.col
K_COV = 300.0


def usual_share(p: pl.DataFrame) -> pl.DataFrame:
    """receiver, season (the season the share applies to): last season's target share on his team."""
    t = p.filter((c("pass") == 1) & c("receiver_player_id").is_not_null())
    r = t.group_by("receiver_player_id", "posteam", "season").agg(n=pl.len())
    r = r.with_columns(u=c("n") / c("n").sum().over("posteam", "season"))
    r = r.group_by("receiver_player_id", "season").agg(u=(c("u") * c("n")).sum() / c("n").sum())
    return r.select(gsis="receiver_player_id", season=c("season") + 1, u="u")


def target_plays(p: pl.DataFrame) -> pl.DataFrame:
    t = p.filter((c("pass") == 1) & c("receiver_player_id").is_not_null()).join(
        usual_share(p),
        left_on=["receiver_player_id", "season"],
        right_on=["gsis", "season"],
        how="left",
    )
    avg = t.group_by("season").agg(a=c("u").mean())
    t = t.join(avg, on="season").with_columns(u=c("u").fill_null(c("a")))
    zone_out = c("pass_location").is_in(["left", "right"])
    return t.select("game_id", "play_id", "season", score=1.0 - c("u"), depth=c("air_yards").fill_null(0.0),
                    out=zone_out.cast(pl.Float64), deep=(c("pass_length") == "deep").cast(pl.Float64),
                    short_mid=((c("pass_location") == "middle") & (c("pass_length") == "short")).cast(pl.Float64))  # fmt: skip


def defender_tables(
    tp: pl.DataFrame, on: pl.DataFrame, info: pl.DataFrame
) -> dict[str, pl.DataFrame]:
    """(x, n) per defender-season: each score summed over the targets he was on the field for,
    less his position group's mean score x his targets."""
    d = on.filter(c("side") == "defense").select(
        "game_id", "play_id", "gsis_id", "position", "season"
    )
    j = d.join(tp.drop("season"), on=["game_id", "play_id"])
    j = j.join(info.select("gsis_id", "season", "group"), on=["gsis_id", "season"], how="left")
    zone = (pl.when(c("position").is_in(["CB", "DB"])).then(c("out")).when(c("position").is_in(["FS", "SS", "S"])).then(c("deep"))
            .otherwise(c("short_mid")))  # fmt: skip
    j = j.with_columns(zone=zone)
    out = {}
    for name, col in (("tgt_share", "score"), ("tgt_depth", "depth"), ("tgt_zone", "zone")):
        lg = j.group_by("season", "position").agg(
            m=c(col).mean()
        )  # the zone depends on the position, so the mean does too
        g = (
            j.join(lg, on=["season", "position"])
            .group_by("gsis_id", "season")
            .agg(s=c(col).sum(), m=c("m").sum(), n=pl.len().cast(pl.Float64))
        )
        g = g.with_columns(m=c("m") / c("n"))
        out[name] = g.select("gsis_id", "season", x=c("s") - c("m") * c("n"), n="n")
    return out


def values(tabs: dict[str, pl.DataFrame], sign: float = -1.0) -> dict[str, pl.DataFrame]:
    """A defender's value: minus the shrunk excess (a ball let through is a negative)."""
    return {
        k: V.value(t, K_COV).select("gsis_id", "season", v=sign * c("v")) for k, t in tabs.items()
    }
