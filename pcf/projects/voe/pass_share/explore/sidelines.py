# ruff: noqa: E501
"""The two side lines (RULES additions 3, 4 and 6): charted drops split 85/15, and lost fumbles after
a catch charged to the man who fumbled. Each against the plain rule on the same men and games.
"""

from __future__ import annotations

import json

import common as C
import numpy as np
import polars as pl
import stage2 as S2

from pcf.experts.voe import data as D
from pcf.experts.voe import outcome as O

c = pl.col
DROP_TO_RECEIVER = 0.85


def names() -> dict:
    w = C.read("roster_week")
    col = next(x for x in ("full_name", "player_name", "display_name") if x in w.columns)
    return dict(w.drop_nulls(col).sort("season").group_by("gsis_id", maintain_order=True).agg(c(col).last()).iter_rows())


def movers(f: pl.DataFrame, change: np.ndarray, role: str, who: dict) -> list:
    t = f.select(p=c(role)).with_columns(d=pl.Series(change)).group_by("p").agg(points=c("d").sum(), plays=(c("d") != 0).sum())
    t = t.filter(c("plays") > 0).sort(c("points").abs(), descending=True).head(10)
    return [(who.get(p, p), round(x, 1), n) for p, x, n in t.iter_rows()]


def forecast(b: S2.Base, qc: np.ndarray, rc: np.ndarray, y: np.ndarray, seasons=(2023, 2024)) -> dict:
    """Squared error of each pair's outcome from the two men's pooled values, slope fit on earlier
    new pairs. Returns by test season."""
    Vc = b.value("q", qc) + b.value("r", rc)
    out_y = np.bincount(b.cell, weights=y) / b.n
    M = np.column_stack([np.ones(len(b.n)), Vc])
    res = {}
    for s in seasons:
        fit = b.new & b.seen & (b.season >= 1) & (b.season < s - 2016)
        test = b.new & b.seen & (b.season == s - 2016)
        w = np.sqrt(b.n[fit])
        coef = np.linalg.lstsq(M[fit] * w[:, None], out_y[fit] * w, rcond=None)[0]
        res[s] = (b.team[test], b.n[test] * (out_y[test] - M[test] @ coef) ** 2)
    return res


def gain(new: dict, plain: dict, T: int) -> dict:
    num, den = np.zeros(T), np.zeros(T)
    for s in new:
        np.add.at(num, new[s][0], new[s][1])
        np.add.at(den, plain[s][0], plain[s][1])
    pick = np.random.default_rng(0).integers(0, T, (2000, T))
    bs = 1 - num[pick].sum(1) / den[pick].sum(1)
    return {"gain": float(1 - num.sum() / den.sum()), "lo80": float(np.quantile(bs, 0.1)), "hi80": float(np.quantile(bs, 0.9)),
            "by_season": {s: float(1 - new[s][1].sum() / plain[s][1].sum()) for s in new}}  # fmt: skip


def carry(cv: S2.Carry, rule: tuple, plain: tuple, seasons: range) -> dict:
    """`rule`, `plain`: (passer's credit, receiver's credit) per play."""
    keep = S2.TEST
    S2.TEST = seasons
    out = {role: S2.compare(cv.pairs(role, lambda s, j=j: rule[j]), cv.pairs(role, lambda s, j=j: plain[j]), boot=2000)
           for j, role in enumerate(("q", "r"))}  # fmt: skip
    S2.TEST = keep
    return out


def one(f: pl.DataFrame, name: str, qc, rc, q0, r0, move_seasons: range, who: dict) -> dict:
    b, cv = S2.Base(f), S2.Carry(f)
    y = f["y"].to_numpy()
    out = {"carry_team_to_team_and_game_to_game": {}}
    moved = carry(cv, (qc, rc), (q0, r0), move_seasons)
    for role in ("q", "r"):
        out["carry_team_to_team_and_game_to_game"][role] = dict(moved[role])
    out["forecast_2023_2024"] = gain(forecast(b, qc, rc, y), forecast(b, q0, r0, y), b.team.max() + 1)
    window = f["season"].is_between(min(move_seasons) - 1, 2024).to_numpy()
    out["passers_moved_most"] = movers(f, np.where(window, qc - q0, 0.0), "q", who)
    out["receivers_moved_most"] = movers(f, np.where(window, rc - r0, 0.0), "r", who)
    print(name, json.dumps(out, indent=1), flush=True)
    return out


def main() -> None:
    f = C.plays().filter("targeted")
    who = names()
    y = f["y"].to_numpy()
    half = 0.5 * y
    out = {}

    # drops, charted 2022 on: team-to-team and game-to-game only from 2022's plays
    ftn = C.read("play/ftn", 2022).select("game_id", c("play_id").cast(pl.Int64), "is_drop").unique(["game_id", "play_id"])
    j = f.select("game_id", c("play_id").cast(pl.Int64)).with_row_index("i").join(ftn, on=["game_id", "play_id"], how="left").sort("i")
    drop = j["is_drop"].fill_null(False).cast(pl.Boolean).to_numpy()
    qc = np.where(drop, (1 - DROP_TO_RECEIVER) * y, half)
    rc = np.where(drop, DROP_TO_RECEIVER * y, half)
    # team to team needs a season before and after inside 2022-2024, so moves into 2023 and 2024
    out["drops"] = one(f, "drops", qc, rc, half, half, range(2023, 2025), who)
    out["drops"]["drops_charted"] = int(drop.sum())
    out["drops"]["drops_intercepted"] = int((drop & (f["int"].to_numpy() == 1)).sum())

    # lost fumbles after a catch: the real EPA less the price as a kept catch (the price has no fumble)
    p = pl.read_parquet(D.cache_dir() / "plays.parquet").filter(c("season") <= 2024)
    p = p.with_columns(*[c(x).fill_null(0.0) for x in O.PASS_P])
    tr = p.filter((c("pass") == 1) & (c("season") >= 2016))
    cols = [*O.PASS_P, *D.SIT]
    model = O._hgb().fit(tr.select(cols).to_numpy(), tr["epa"].to_numpy())
    tr = tr.select("game_id", c("play_id").cast(pl.Int64), "epa").with_columns(price=pl.Series(model.predict(tr.select(cols).to_numpy())))
    pbp = C.read("play/pbp").filter(c("fumble_lost") == 1, c("complete_pass") == 1).select("game_id", c("play_id").cast(pl.Int64), "fumbled_1_player_id")
    j = (f.select("game_id", c("play_id").cast(pl.Int64), "r").with_row_index("i")
         .join(pbp, on=["game_id", "play_id"], how="left").join(tr, on=["game_id", "play_id"], how="left").sort("i"))  # fmt: skip
    cost = np.where(j["fumbled_1_player_id"].is_not_null().to_numpy(), (j["epa"] - j["price"]).fill_null(0.0).to_numpy(), 0.0)
    is_r = (j["fumbled_1_player_id"] == j["r"]).fill_null(False).to_numpy()
    is_q = (j["fumbled_1_player_id"] == f["q"]).fill_null(False).to_numpy()
    qc = half + np.where(is_q, cost, 0.0)
    rc = half + np.where(is_r, cost, 0.0)
    out["fumbles"] = one(f, "fumbles", qc, rc, half, half, range(2019, 2025), who)
    out["fumbles"].update(lost_fumbles=int((cost != 0).sum()), by_receiver=int(is_r.sum()), by_passer=int(is_q.sum()),
                          by_a_third_man=int(((cost != 0) & ~is_r & ~is_q).sum()), mean_cost=float(cost[cost != 0].mean()))  # fmt: skip
    (C.OUT / "sidelines.json").write_text(json.dumps(out, indent=1))
    print({k: {x: v for x, v in d.items() if x.startswith(("drops_", "lost", "by_", "mean"))} for k, d in out.items()})


if __name__ == "__main__":
    main()
