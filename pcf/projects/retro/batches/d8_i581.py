"""D8, I581: does a defense's zone rate (H181's measure) follow its defensive coordinator? (D8_bets.md).

Run from pcf/:  python projects/retro/batches/d8_i581.py
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.experts.voe import coverage as COV  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import d8_common as C  # noqa: E402

c = pl.col
out = C.Out("d8_i581")


def team_zone(p: pl.DataFrame, on: pl.DataFrame) -> pl.DataFrame:
    """team, season: zone (the excess), and the three plain shares of targets faced."""
    tp = COV.target_plays(p)
    d = on.filter(c("side") == "defense").select("game_id", "play_id", "position")
    j = d.join(tp, on=["game_id", "play_id"])
    zone = pl.when(c("position").is_in(["CB", "DB"])).then(c("out")).when(c("position").is_in(["FS", "SS", "S"])).then(c("deep")).otherwise(c("short_mid"))
    j = j.with_columns(zone=zone)
    j = j.with_columns(x=c("zone") - c("zone").mean().over("season", "position"))
    play = j.group_by("game_id", "play_id", "season").agg(zone=c("x").mean(), out=c("out").first(), deep=c("deep").first(), short_mid=c("short_mid").first())
    play = play.join(p.select("game_id", "play_id", "defteam", "resid"), on=["game_id", "play_id"])
    return play.group_by(team=c("defteam"), season=c("season")).agg(c("zone", "out", "deep", "short_mid").mean(), epa=c("resid").mean(), n=pl.len())


def moves(k: pl.DataFrame) -> pl.DataFrame:
    """A season-s opening DC who coordinated another team in one of the three seasons before."""
    k = k.drop_nulls("dc")
    old = k.rename({"team": "old_team", "season": "old_season"})
    m = k.filter(c("season") >= 2017).join(old, on="dc").filter((c("old_team") != c("team")) & (c("old_season") < c("season")) & (c("old_season") >= c("season") - 3) & (c("old_season") >= 2016))
    return m.sort("old_season", descending=True).unique(["team", "season"], keep="first", maintain_order=True).sort("season", "team")


def main() -> None:
    p, on = C.voe_plays()
    tz = team_zone(p, on)
    cols = ["zone", "out", "deep", "short_mid", "epa"]
    tz = tz.with_columns([(c(x) - c(x).mean().over("season")).alias(x) for x in cols])
    k = C.coords()
    mv = moves(k)
    # corrected after the first run (see D8.md): keep only his first season at the new team
    mv = mv.join(k.select("team", (c("season") + 1).alias("season"), prev_dc="dc"), on=["team", "season"], how="left")
    mv = mv.with_columns(first_year=c("prev_dc").is_null() | (c("prev_dc") != c("dc")))
    q = mv.join(tz.select("team", "season", *[c(x).alias(f"new_{x}") for x in cols]), on=["team", "season"])
    q = q.join(tz.select(c("team").alias("old_team"), c("season").alias("old_season"), *[c(x).alias(f"dc_{x}") for x in cols]), on=["old_team", "old_season"])
    q = q.join(tz.select("team", (c("season") + 1).alias("season"), *[c(x).alias(f"own_{x}") for x in cols]), on=["team", "season"])
    as_written = q
    a, lo, hi = C.boot_r(as_written["dc_zone"].to_numpy(), as_written["new_zone"].to_numpy(), as_written["dc"].to_numpy())
    out(f"as the bets file worded it (includes his 2nd and 3rd seasons at the new team): {as_written.height} rows, r {a:+.2f} ({lo:+.2f} to {hi:+.2f})")
    stale = as_written.filter(~c("first_year"))
    out(f"  of which later seasons at the same new team: {stale.height}, r {np.corrcoef(stale['dc_zone'], stale['new_zone'])[0, 1]:+.2f}")
    q = as_written.filter(c("first_year"))
    out("\n== CORRECTED: his first season at the new team only")
    out(f"moves with all three values: {q.height} (coordinators {q['dc'].n_unique()}), seasons {q['season'].min()}-{q['season'].max()}")
    dc = q["dc"].to_numpy()
    for x, label in (("zone", "THE ZONE RATE"), ("out", "share of targets outside"), ("deep", "share deep"), ("short_mid", "share short middle")):
        a, lo, hi = C.boot_r(q[f"dc_{x}"].to_numpy(), q[f"new_{x}"].to_numpy(), dc)
        b, blo, bhi = C.boot_r(q[f"own_{x}"].to_numpy(), q[f"new_{x}"].to_numpy(), q["team"].to_numpy())
        out(f"{label}: follows the DC r {a:+.2f} ({lo:+.2f} to {hi:+.2f}); the new team's own last season r {b:+.2f} ({blo:+.2f} to {bhi:+.2f})")
        if x == "zone":
            out(f"  pass rule (r >= 0.30 and interval above 0): {'PASS' if a >= 0.30 and lo > 0 else 'fail'}")
    X = np.column_stack([np.ones(q.height), q["dc_zone"].to_numpy(), q["own_zone"].to_numpy()])
    b = np.linalg.lstsq(X, q["new_zone"].to_numpy(), rcond=None)[0]
    out(f"  both together, slopes: DC's old {b[1]:+.2f}, team's own {b[2]:+.2f}")
    # per season of arrival
    by = {}
    for s in sorted(q["season"].unique().to_list()):
        z = q.filter(c("season") == s)
        by[s] = float(np.corrcoef(z["dc_zone"], z["new_zone"])[0, 1]) if z.height > 2 else float("nan")
        out(f"  {s}: {z.height} moves, r {by[s]:+.2f}")
    out.season("I581 r with the DC", {s: v for s, v in by.items() if np.isfinite(v)})

    # the repeat of the measure itself: stayed DC against a changed one
    pr = tz.join(tz.select("team", (c("season") - 1).alias("season"), nxt=c("zone")), on=["team", "season"])
    pr = pr.join(k, on=["team", "season"]).join(k.select("team", (c("season") - 1).alias("season"), dc_n="dc"), on=["team", "season"]).drop_nulls(["dc", "dc_n"])
    out("\nthe team's rate, season to season:")
    for flag, label in ((True, "same DC"), (False, "new DC")):
        z = pr.filter((c("dc") == c("dc_n")) == flag)
        a, lo, hi = C.boot_r(z["zone"].to_numpy(), z["nxt"].to_numpy(), z["team"].to_numpy())
        out(f"  {label}: {z.height} pairs, r {a:+.2f} ({lo:+.2f} to {hi:+.2f})")

    # second outcome: the new team's EPA a pass against, over expected
    X0 = np.column_stack([np.ones(q.height), q["own_epa"].to_numpy()])
    X1 = np.column_stack([X0, q["dc_zone"].to_numpy()])
    y, u = q["new_epa"].to_numpy(), np.unique(dc)
    rng = np.random.default_rng(0)
    bs = []
    for _ in range(4000):
        i = np.concatenate([np.flatnonzero(dc == k_) for k_ in rng.choice(u, len(u))])
        bs.append(np.linalg.lstsq(X1[i], y[i], rcond=None)[0][2])
    lo, hi = np.percentile(bs, [5, 95])
    out(f"\nsecond outcome, the new team's EPA a pass allowed: slope on the DC's old zone rate {np.linalg.lstsq(X1, y, rcond=None)[0][2]:+.2f} ({lo:+.2f} to {hi:+.2f}), beside the team's own last season")
    # added after the result: pass direction is judged by each stadium's scorer, so is the team's
    # carry its home field?
    out("\nadded after the result: the team's rate season to season, by where the game was played")
    home = C.schedule().select("game_id", "team", "home")

    def carry(plays: pl.DataFrame, label: str) -> None:
        z = team_zone(plays, on).with_columns(zone=c("zone") - c("zone").mean().over("season"))
        pair = z.join(z.select("team", (c("season") - 1).alias("season"), nxt=c("zone")), on=["team", "season"])
        a_, lo_, hi_ = C.boot_r(pair["zone"].to_numpy(), pair["nxt"].to_numpy(), pair["team"].to_numpy())
        out(f"  {label}: {pair.height} pairs, r {a_:+.2f} ({lo_:+.2f} to {hi_:+.2f})")

    for flag, label in ((True, "the defense's home games"), (False, "the defense's road games")):
        ids = home.filter(c("home").cast(pl.Boolean) == flag).select("game_id", defteam="team")
        carry(p.join(ids, on=["game_id", "defteam"]), label)
    host = home.filter(c("home").cast(pl.Boolean)).select("game_id", host="team")
    carry(p.join(host, on="game_id").with_columns(defteam=c("host")).drop("host"), "both defenses in one team's stadium")
    # the claim again with the home scorer taken out: road games only, first seasons only
    ids = home.filter(~c("home").cast(pl.Boolean)).select("game_id", defteam="team")
    rz = team_zone(p.join(ids, on=["game_id", "defteam"]), on).with_columns(zone=c("zone") - c("zone").mean().over("season"))
    w = q.select("team", "season", "old_team", "old_season", "dc")
    w = w.join(rz.select("team", "season", new="zone"), on=["team", "season"])
    w = w.join(rz.select(c("team").alias("old_team"), c("season").alias("old_season"), old="zone"), on=["old_team", "old_season"])
    a_, lo_, hi_ = C.boot_r(w["old"].to_numpy(), w["new"].to_numpy(), w["dc"].to_numpy())
    out(f"  I581 on road games only: {w.height} moves, follows the DC r {a_:+.2f} ({lo_:+.2f} to {hi_:+.2f})")
    out("\nthe moves:")
    for r in q.sort("season", "team").iter_rows(named=True):
        out(f"  {r['season']} {r['dc']}: {r['old_team']} {r['old_season']} {r['dc_zone']:+.4f} -> {r['team']} {r['new_zone']:+.4f} (its last {r['own_zone']:+.4f})")
    out.save()


main()
