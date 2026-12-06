# ruff: noqa: E501
"""N14 / I512: a mover's broken tackles a carry next season, from his own rate alone or with his new team's rate.
(a) the preseason form: the new team's rate the season before (known); (b) the same-season form: the new team's other
backs that season (not known beforehand, a ceiling). Movers with 50+ carries both seasons, walk-forward by season.
Run from pcf/ -> n14_i512.txt"""
from __future__ import annotations

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
from pcf.composites.player_opportunity import model as M  # noqa: E402
from pcf.config import get_config  # noqa: E402
from pcf.data.gateway import Gateway  # noqa: E402

c = pl.col
SEED = get_config().seed
SRC = Gateway().source
LAST = 2024
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731
OUT: list[str] = []


def say(s=""):
    print(s, flush=True)
    OUT.append(s)


pb = SRC.part("play", "pbp").filter(c("season").is_between(2018, LAST) & (c("rush_attempt") == 1) & (c("qb_scramble") == 0) & c("rusher_player_id").is_not_null()).select("game_id", "season", "posteam", pid="rusher_player_id").unique(["game_id", "pid"])
pf = SRC.part("player_game", "pfr").filter(c("season").is_between(2018, LAST)).select(pid="gsis_id", game_id="game_id", car="pfr_rush_carries", bt="pfr_rush_rushing_broken_tackles").drop_nulls().filter(c("car") > 0)
bs = pf.join(pb, on=["pid", "game_id"]).group_by("pid", "season", "posteam").agg(car=c("car").sum(), bt=c("bt").sum())
tm = bs.group_by("posteam", "season").agg(T_car=c("car").sum(), T_bt=c("bt").sum())
bs = bs.join(tm, on=["posteam", "season"]).with_columns(
    rate=c("bt") / c("car"),
    o_rate=pl.when(c("T_car") - c("car") >= 30).then((c("T_bt") - c("bt")) / (c("T_car") - c("car"))),
)
q = bs.filter(c("car") >= 50)
cur = q.select("pid", season=c("season") + 1, team0="posteam", rate0="rate")
nxt = q.select("pid", "season", team1="posteam", y="rate", same="o_rate")
prior = tm.select(team1="posteam", season=c("season") + 1, prior=c("T_bt") / c("T_car"))
pairs = cur.join(nxt, on=["pid", "season"]).join(prior, on=["team1", "season"]).drop_nulls()
mv = pairs.filter(c("team0") != c("team1")).sort("season", "pid")
say(f"movers {mv.height} (target seasons {mv['season'].min()}-{mv['season'].max()}); stayers {pairs.height - mv.height}")


def walk(feats, test, loso=False):
    preds, ys, ss, ids = [], [], [], []
    for s in test:
        tr = mv.filter((c("season") != s) if loso else (c("season") < s))
        te = mv.filter(c("season") == s)
        b = M.ols(tr.select(feats).to_numpy(), tr["y"].to_numpy())
        preds += list(M.predict(b, te.select(feats).to_numpy()))
        ys += te["y"].to_list()
        ss += [s] * te.height
        ids += te["pid"].to_list()
    return np.array(preds), np.array(ys), np.array(ss), np.array(ids)


rows = []
for lab, test, loso in (("walk-forward 2021-2024 (primary)", [2021, 2022, 2023, 2024], False), ("leave one season out 2019-2024", list(range(2019, 2025)), True)):
    p0, y, ss, ids = walk(["rate0"], test, loso)
    say(f"\n== {lab}: n {len(y)}")
    for name, f in (("(a) own + new team's rate last season", ["rate0", "prior"]), ("(b) own + new team's other backs that season (ceiling)", ["rate0", "same"])):
        p = walk(f, test, loso)[0]
        ea, eb = (p - y) ** 2, (p0 - y) ** 2
        g, lo, hi = M.gain(ea, eb, ids, SEED)
        per = M.by_season(ea, eb, ss)
        say(f"  {name} against own alone: {pct(g)} ({pct(lo)} to {pct(hi)}) " + " ".join(f"{s % 100:02d}:{100 * v:+.1f}" for s, v in per.items()))
        rows += [{"window": lab, "input": name, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g} for s, v in per.items()]
    # own rate against the plain mean of movers
    pm = np.array([mv.filter((c("season") != s) if loso else (c("season") < s))["y"].mean() for s in ss])
    g, lo, hi = M.gain((p0 - y) ** 2, (pm - y) ** 2, ids, SEED)
    say(f"  own alone against the movers' mean: {pct(g)} ({pct(lo)} to {pct(hi)})")
pl.DataFrame(rows).write_csv("projects/retro/batches/n14_i512_seasons.csv")
open("projects/retro/batches/n14_i512.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")
