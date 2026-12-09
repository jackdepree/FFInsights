# ruff: noqa: E501, I001, B026
"""D10, I677: do teams plan around an offensive-line absence they announce? (D10_bets.md). Run from pcf/ with PYTHONPATH=src."""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d9_common import LAST, MOVE, SEED, Saver, boot, elo_margin, f3, lazy, src, team_games, weights  # noqa: E402
from d10_common import passers, plays, time_to_throw  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
QUICK = 2.5
tg = team_games(2016).with_columns(t=c("team").replace(MOVE))
elo = elo_margin().select("game_id", "elo")
tg = tg.join(elo, on="game_id", how="left").with_columns(vs_elo=c("margin") - pl.when(c("home")).then(c("elo")).otherwise(-c("elo")))
d = passers(plays(2016)).join(time_to_throw(), on=["game_id", "play_id"], how="left")
d = d.with_columns(has=(c("ttt").is_not_null() & ((c("att") == 1) | (c("sack") == 1))))
per = d.group_by("game_id", "team").agg(
    ttt=c("ttt").filter(c("has")).mean(), quick=(c("ttt") < QUICK).filter(c("has")).mean(), n_ttt=c("has").sum(), epa_db=c("epa").sum() / pl.len())
tg = tg.join(per, on=["game_id", "team"], how="left").filter(c("n_ttt") >= 15)
# OL starters (usual snap share 50%+ going in) listed Out on the report
ro = lazy(src.part("player_game", "roster")).filter(c("season").is_between(2016, LAST)).select("gsis_id", "game_id", "position").unique(["gsis_id", "game_id"])
out_ = lazy(src.part("player_game", "injury")).filter(c("report_status") == "Out").select("gsis_id", "game_id").unique().with_columns(isout=pl.lit(True))
ol = weights().filter(c("w_off") >= 0.5).join(ro, on=["gsis_id", "game_id"], how="left").filter(c("position").is_in(["T", "G", "C", "OL"]))
ol = ol.join(out_, on=["gsis_id", "game_id"], how="left").group_by("game_id", "team").agg(n_out=c("isout").fill_null(False).sum())
tg = tg.join(ol, on=["game_id", "team"], how="left").with_columns(c("n_out").fill_null(0)).with_columns(flag=c("n_out") >= 1, cl=c("t") + c("season").cast(pl.Utf8))
print(f"team-games 2016-2024 with 15+ timed dropbacks: {tg.height}; with 1+ OL starter Out: {tg.filter(c('flag')).height}; 2+: {tg.filter(c('n_out') >= 2).height}")


def diffs(df: pl.DataFrame, y: str, flag: str = "flag") -> pl.DataFrame:
    """Each flagged game less the mean of the same team-season's unflagged games."""
    ok = df.drop_nulls(y)
    base = ok.filter(~c(flag)).group_by("cl").agg(b=c(y).mean(), nb=pl.len())
    f = ok.filter(c(flag)).join(base, on="cl").with_columns(dv=c(y) - c("b"))
    return f.select("cl", "season", "n_out", "dv")


def shuf(df: pl.DataFrame, seed: int) -> pl.DataFrame:
    rng = np.random.default_rng(seed)
    f = df["flag"].to_numpy().copy()
    for cl in df["cl"].unique().to_list():
        idx = np.where(df["cl"].to_numpy() == cl)[0]
        f[idx] = rng.permutation(f[idx])
    return df.with_columns(fl2=pl.Series(f))


save = Saver("d10_i677")
res = {}
for y, label, dig in (("ttt", "time to throw (seconds)", 3), ("quick", f"quick-pass share (time to throw under {QUICK}s; share, x100 below)", 4), ("epa_db", "EPA a dropback", 3), ("vs_elo", "margin less Elo's forecast (points)", 2)):
    f = diffs(tg, y)
    one = np.ones(f.height)
    cl = f["cl"].to_numpy()
    b = boot(f["dv"].to_numpy(), one, cl)
    res[y] = b
    print(f"\n== {label}: {f.height} flagged games in {f['cl'].n_unique()} team-seasons")
    print(f"  flagged less the same team-season's other games: {f3(b, dig)}")
    save.add(f"{y}: flagged less own other games", {int(s): float(v) for s, v in f.group_by("season").agg(c("dv").mean()).sort("season").iter_rows()}, "units")
    for k_, lab in ((1, "exactly 1 out"), (2, "2+ out")):
        g = f.filter((c("n_out") == 1) if k_ == 1 else (c("n_out") >= 2))
        if g.height > 10:
            print(f"    {lab} ({g.height}): {f3(boot(g['dv'].to_numpy(), np.ones(g.height), g['cl'].to_numpy()), dig)}")
    cop = []
    for k in range(19):
        s2 = shuf(tg, SEED + k).drop("flag").rename({"fl2": "flag"})
        g = diffs(s2, y)
        cop.append(float(g["dv"].mean()))
    print(f"  19 copies of the flag shuffled within team-season: mean difference ranges {min(cop):+.{dig}f} to {max(cop):+.{dig}f}; observed {b[0]:+.{dig}f} is {'below all' if b[0] < min(cop) else 'above all' if b[0] > max(cop) else 'inside'}")
t = res["ttt"]
print(f"\nPASS RULE (time to throw interval below 0): {'YES' if t[2] < 0 else 'no'} ({t[0]:+.3f} s, bet -0.04 from -0.10 to +0.01)")
q = res["quick"]
print(f"SIDE (quick-pass share rises, interval above 0): {'YES' if q[1] > 0 else 'no'} ({100 * q[0]:+.2f} points, bet +1.0 from -1.0 to +3.0)")
e, m = res["epa_db"], res["vs_elo"]
print(f"SECOND (margin vs Elo or EPA a dropback clearly negative): margin {'YES' if m[2] < 0 else 'no'}, EPA {'YES' if e[2] < 0 else 'no'}")
save.write()
