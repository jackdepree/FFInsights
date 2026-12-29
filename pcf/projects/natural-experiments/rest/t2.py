# ruff: noqa: E501
"""Test 2 (I1680), RULES.md: the top rusher ruled out before kickoff. Run from pcf/: python projects/natural-experiments/rest/t2.py plant | open"""
import sys

import numpy as np
import polars as pl
from est import DRAWS, OUT, Sample, U, Values, Z, frame
from habits import FRONT, TEAMS, VOE, eligible, read, rosters


def top_rushers():
    w = read("weekly_rosters", range(2017, 2025), ["season", "week", "team", "gsis_id"]).filter(pl.col("week") == 1).with_columns(team=pl.col("team").replace(TEAMS))
    front = rosters().filter(pl.col("depth_chart_position").is_in(FRONT)).select("season", "p")
    v = pl.read_parquet(VOE, columns=["gsis_id", "season", "job", "value", "chances"]).filter((pl.col("job") == "rush") & (pl.col("chances") >= 150)).select(pl.col("gsis_id").alias("p"), (pl.col("season").cast(pl.Int64) + 1).alias("season"), "value")
    x = w.rename({"gsis_id": "p"}).join(front, on=["season", "p"], how="semi").join(v, on=["season", "p"])
    return x.sort("season", "team", "value", "p", descending=[False, False, True, False]).unique(["season", "team"], keep="first", maintain_order=True).select("season", "team", "p")


def games():
    """One row per defense-game: was its top rusher out (ruled out, no snap) or did he play."""
    snaps = pl.read_parquet(f"{OUT}/snaps.parquet", columns=["season", "week", "game_id", "defteam", "defense_players"])
    g = snaps.group_by("season", "week", "game_id", "defteam").agg(on=pl.col("defense_players").str.split(";").list.explode(keep_nulls=False, empty_as_null=False).unique())
    el = eligible().select("season", "week", "team", "p", "ruled_out")
    g = g.join(top_rushers(), left_on=["season", "defteam"], right_on=["season", "team"]).join(el, left_on=["season", "week", "defteam", "p"], right_on=["season", "week", "team", "p"], how="left")
    g = g.with_columns(played=pl.col("on").list.contains(pl.col("p")), last=pl.when(pl.col("season") <= 2020).then(17).otherwise(18))
    g = g.with_columns(out=~pl.col("played") & pl.col("ruled_out").fill_null(False), listed=pl.col("ruled_out").is_not_null()).sort("season", "defteam", "week")
    g = g.filter((pl.col("week") != pl.col("last")) & (pl.col("played") | pl.col("out")))
    # fake date: the game he played just before a missed spell
    g = g.with_columns(fake=~pl.col("out") & pl.col("out").shift(-1).over("season", "defteam").fill_null(False))
    return g.select("season", "week", "game_id", "defteam", "p", "out", "fake")


def data():
    d = frame()
    off = d.filter(pl.col("throw")).group_by("season", "posteam", "game_id").agg(s=pl.col("epa").sum(), n=pl.len())
    off = off.with_columns(opp=(pl.col("s").sum().over("season", "posteam") - pl.col("s")) / (pl.col("n").sum().over("season", "posteam") - pl.col("n")))
    d = d.join(off.select("game_id", "posteam", "opp"), on=["game_id", "posteam"], how="left", maintain_order="left")
    d = d.join(games().select("game_id", "defteam", "out", "fake"), on=["game_id", "defteam"], how="left", maintain_order="left")
    return d.with_columns(opp=pl.col("opp").fill_null(0), home=(pl.col("game_id").str.split("_").list.get(3) == pl.col("defteam")).cast(pl.Float64),
                          cell_a=pl.concat_str("dseason", "dbset", separator="|"), cell_b=pl.col("dseason"))


def ctl(d):
    yl = d["yardline_100"].to_numpy() / 50
    dn, tg = d["down"].to_numpy(), np.clip(d["ydstogo"].to_numpy(), 0, 20)
    cols = [dn == 2, dn == 3, dn == 4, tg, (dn == 3) & (tg >= 6), yl, yl**2, d["score_differential"].fill_null(0).to_numpy() / 10,
            d["game_seconds_remaining"].fill_null(0).to_numpy() / 900, d["opp"].to_numpy(), d["home"].to_numpy()]
    return np.column_stack([np.asarray(c, float) for c in cols])


class Form:
    """One form of the comparison: plays of defense-games in `flag`'s two kinds, only in groups that hold both."""

    def __init__(self, d, C, col, throws, form, flag="out"):
        m = d[flag].is_not_null().to_numpy() & d[col].is_not_null().to_numpy()
        if throws:
            m &= d["throw"].to_numpy()
        if flag == "fake":
            m &= ~d["out"].fill_null(True).to_numpy()
        f = d[flag].fill_null(False).cast(pl.Float64).to_numpy()
        codes = np.unique(d[f"cell_{form}"].to_numpy(), return_inverse=True)[1]
        n, k = np.bincount(codes[m], minlength=codes.max() + 1), np.bincount(codes[m], f[m], minlength=codes.max() + 1)
        m &= (k[codes] > 0) & (k[codes] < n[codes])
        self.S = Sample(d, C, m, f"cell_{form}")
        self.x = f[self.S.idx]
        self.y = self.S.resid(d[col].cast(pl.Float64).to_numpy()[self.S.idx])
        self.flag_game = int(self.x.sum())
        self.games = d[self.S.idx]["game_id"].to_numpy()[self.x == 1]

    def run(self, null_sd=0.0, x=None, add=0.0):
        S = self.S
        x = self.x if x is None else x
        xr = S.resid(x)
        b, s1, s2 = S.fit(xr, self.y + (add * xr if add else 0))
        se = max(s1, s2, null_sd)
        return b, b - Z * se, b + Z * se, se


READ = {"points a throw": ("epa", True, 0.02), "points a dropback": ("epa", False, 0.02)}


def dealer(d):
    """Deal the out flag to other games of the same defense-season."""
    g = d.select("dseason", "game_id", "out").drop_nulls("out").unique(["dseason", "game_id"], maintain_order=True).sort("dseason", "game_id")
    ds = np.unique(g["dseason"].to_numpy(), return_inverse=True)[1]
    flag = g["out"].cast(pl.Float64).to_numpy()
    groups = [np.flatnonzero(ds == j) for j in range(ds.max() + 1)]
    where = d.join(g.select("dseason", "game_id").with_row_index("gi"), on=["dseason", "game_id"], how="left", maintain_order="left")["gi"].fill_null(len(flag)).to_numpy()

    def deal(rng):
        v = flag.copy()
        for idx in groups:
            v[idx] = v[rng.permutation(idx)]
        return np.append(v, 0.0)[where]

    return deal


def plant():
    d = data()
    C = ctl(d)
    deal = dealer(d)
    rows = []
    for name, (col, throws, size) in READ.items():
        for form in ("a", "b"):
            F = Form(d, C, col, throws, form)
            rng = np.random.default_rng(31)
            res = []
            for _ in range(DRAWS):
                x = deal(rng)[F.S.idx]
                xr = F.S.resid(x)
                b0, a1, a2 = F.S.fit(xr, F.y)
                b1, c1, c2 = F.S.fit(xr, F.y + size * xr)
                res.append((b0, a1, a2, b1, c1, c2))
            a = np.array(res)
            sd = a[:, 0].std()
            found = np.mean(a[:, 3] - Z * np.maximum(a[:, 4:6].max(1), sd) > 0)
            fa = np.mean(np.abs(a[:, 0]) > Z * np.maximum(a[:, 1:3].max(1), sd))
            rows.append({"reading": name, "form": form, "planted": size, "found": found, "false_alarms": fa, "dealt_sd": sd, "plays": len(F.S.idx), "out_games": len(set(F.games))})
    t = pl.DataFrame(rows)
    t.write_csv(f"{OUT}/t2_planted.csv")
    with pl.Config(tbl_cols=-1, float_precision=4):
        print(t)


def open_():
    d = data()
    C = ctl(d)
    P = pl.read_csv(f"{OUT}/t2_planted.csv")
    main = P.filter(pl.col("reading") == "points a throw").sort("found", descending=True).row(0, named=True)
    if main["found"] < 0.6:
        # only how much the rush itself changes: no outcome
        V = Values(d, habit_cols=())
        d = d.with_columns(rush=-pl.Series(V.actual(V.val)) / U)
        F = Form(d, C, "rush", False, main["form"])
        b, lo, hi, _ = F.run()
        t = pl.DataFrame([{"reading": "rush, steps worse", "form": main["form"], "effect": b, "lo": lo, "hi": hi, "plays": len(F.S.idx), "flag_games": len(set(F.games))}])
        t.write_csv(f"{OUT}/t2_first.csv")
        print("can't see it: no outcome opened")
        print(t)
        return
    form = main["form"]
    V = Values(d, habit_cols=())
    d = d.with_columns(rush=-pl.Series(V.actual(V.val)) / U)
    rows = []
    for name, (col, throws, _) in READ.items():
        sd = P.filter((pl.col("reading") == name) & (pl.col("form") == form)).row(0, named=True)
        if sd["found"] < 0.6:
            continue
        for flag in ("out", "fake"):
            F = Form(d, C, col, throws, form, flag)
            b, lo, hi, _ = F.run(sd["dealt_sd"])
            rows.append({"reading": name, "flag": flag, "form": form, "effect": b, "lo": lo, "hi": hi, "plays": len(F.S.idx), "flag_games": len(set(F.games))})
    for name, col in (("rush, steps worse", "rush"), ("hit or sack", "hs")):
        F = Form(d, C, col, False, form)
        b, lo, hi, _ = F.run()
        rows.append({"reading": name, "flag": "out", "form": form, "effect": b, "lo": lo, "hi": hi, "plays": len(F.S.idx), "flag_games": len(set(F.games))})
    # the simple version beside: the other form, points a throw
    other = "b" if form == "a" else "a"
    F = Form(d, C, "epa", True, other)
    b, lo, hi, _ = F.run(P.filter((pl.col("reading") == "points a throw") & (pl.col("form") == other))["dealt_sd"][0])
    rows.append({"reading": "points a throw (other form)", "flag": "out", "form": other, "effect": b, "lo": lo, "hi": hi, "plays": len(F.S.idx), "flag_games": len(set(F.games))})
    t = pl.DataFrame(rows)
    t.write_csv(f"{OUT}/t2_open.csv")
    with pl.Config(tbl_cols=-1, tbl_rows=20, float_precision=4, fmt_str_lengths=30):
        print(t)


if __name__ == "__main__":
    {"plant": plant, "open": open_}[sys.argv[1]]()
