# ruff: noqa: E501
"""N23, I883: N21's per-kind shifts on Elo's margin with only what Saturday knows. N23_bets.md.

Run from pcf/:  python projects/retro/batches/n23_i883.py power|score
"""

from __future__ import annotations

import sys
from pathlib import Path

from pcf.core.seal import seal

seal()

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import n21_common as M  # noqa: E402
import n21_i411 as T  # noqa: E402
import n21_qb as Q  # noqa: E402

from pcf.data.tables.store import load  # noqa: E402

c = pl.col
HERE = Path(__file__).parent
SIMS, SEED = 300, 20261227


class Out:
    def __init__(self, name):
        self.path, self.lines = HERE / f"{name}.txt", []

    def __call__(self, *a):
        line = " ".join(str(x) for x in a)
        self.lines.append(line)
        print(line, flush=True)

    def save(self):
        self.path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")


def saturday_flags(out) -> tuple[pl.DataFrame, pl.DataFrame]:
    """N21's flags, and the same with the QB flag and the coordinator flags as Saturday knows them."""
    src = M.source()
    f = M.flags(src)
    p = Q.probable_starters().select("game_id", "team", "p")
    d = load("player_game", parts=["depth", "roster"], seasons=list(range(M.FIRST, M.LAST + 1)))
    inj = (
        M.part(src, "player_game", "injury")
        .filter(c("report_status").is_in(["Out", "Doubtful"]))
        .select("gsis_id", "game_id")
    )
    hurt = set(inj.iter_rows())
    here = set(
        M.part(src, "player_game", "roster")
        .filter(c("on_roster"))
        .select("game_id", "team", "gsis_id")
        .iter_rows()
    )
    qb1: dict = {}
    for gid, team, pid in (
        d.filter((c("depth_position") == "QB") & (c("depth") == 1))
        .select("game_id", "team", "gsis_id")
        .iter_rows()
    ):
        qb1.setdefault((gid, team), []).append(pid)
    f = f.join(p, on=["game_id", "team"], how="left").sort("team", "season", "week")
    rows, how = [], {"chance": 0, "depth chart": 0, "injury or roster": 0}
    for _, g in f.group_by(["team", "season"], maintain_order=True):
        prev = None
        for r in g.to_dicts():
            n = None
            if prev is not None:
                last, gid, team = prev["qb_id"], r["game_id"], r["team"]
                gone = (last, gid) in hurt or (gid, team, last) not in here
                chance = r["p"] is not None and r["p"] < 0.5
                listed = qb1.get((gid, team), [])
                chart = (
                    bool(listed)
                    and last not in listed
                    and any((q, gid) not in hurt and (gid, team, q) in here for q in listed)
                )
                rule = r["p"] is None and gone
                if chance or chart or rule:
                    n = 1
                    how["chance" if chance else "depth chart" if chart else "injury or roster"] += 1
                elif prev["since_qb"]:
                    n = prev["since_qb"] + 1
            rows.append(
                {
                    "game_id": r["game_id"],
                    "team": r["team"],
                    "n_sat": n,
                    "real1": r["since_qb"] == 1,
                }
            )
            prev = r
    s = f.join(
        pl.DataFrame(rows, infer_schema_length=None),
        on=["game_id", "team"],
        how="left",
        maintain_order="left",
    )
    real = s.filter(c("real1") & (c("game_no") > 1))
    called = s.filter(c("n_sat") == 1)
    out(
        f"real first games of a new starter: {real.height}; called by Saturday: {100 * real.select((c('n_sat') == 1).fill_null(False).mean()).item():.0f}%. Calls: {called.height}, right {100 * called['real1'].fill_null(False).mean():.0f}%; by {how}"
    )
    # coordinators: the opening one against last season's final one, without blanking a mid-season change
    co = (
        pl.read_parquet(M.get_config().zone("interim") / "coordinators" / "coordinators.parquet")
        .filter(c("season") <= M.LAST)
        .to_dicts()
    )
    last = {(r["team"], r["season"]): r for r in co}
    new = []
    for r in co:
        q = last.get((r["team"], r["season"] - 1))
        x = {}
        for k in ("oc", "dc"):
            a, b = M.person(r[f"{k}_open"]), M.person((q[f"{k}_final"] or q[k]) if q else None)
            x[k] = bool(a and b and a != b)
        new.append({"team": r["team"], "season": r["season"], "oc_s": x["oc"], "dc_s": x["dc"]})
    s = s.join(pl.DataFrame(new), on=["team", "season"], how="left", maintain_order="left")
    s = s.with_columns(n_qb=c("n_sat").cast(pl.Int64), n_oc=pl.when(c("oc_s")).then(c("game_no")).cast(pl.Int64),
                       n_dc=pl.when(c("dc_s")).then(c("game_no")).cast(pl.Int64))  # fmt: skip
    return f, s.select(f.drop("p").columns)


def c1(t, a: dict, miss: np.ndarray, years) -> np.ndarray:
    """N21's C1 shift per team row: each kind's mean miss in earlier seasons, added."""
    n = a["n"] > 0
    out = np.zeros(len(miss))
    for y in years:
        now, past = t.season == y, t.season < y
        for j in range(n.shape[1]):
            on = n[:, j]
            if (on & past).sum() >= 10:
                out[now & on] += miss[on & past].mean()
    return out


def score_one(t, y: np.ndarray, years, copies: int = M.COPIES, arrays=None, shuffles=None) -> dict:
    a = arrays or t.a
    m = np.isin(t.gseason, list(years))
    miss = t.team_miss(y)
    fc = t.apply(c1(t, a, miss, years))
    base = ((t.mean - y) ** 2)[m].sum()
    cp = [
        1 - ((t.apply(c1(t, s, miss, years)) - y) ** 2)[m].sum() / base for s in shuffles[:copies]
    ]
    g = M.gain(fc[m], t.mean[m], y[m], t.key[m])
    return {"gain": g, "copy": max(cp), "pass": g[1] > 0 and g[0] > max(cp), "fc": fc, "m": m}


def power(t, out) -> None:
    rng = np.random.default_rng(SEED)
    res = t.y - t.mean
    res = res - res.mean()
    g = len(t.y)
    kinds = T.ON["margin"]
    qb, hc = t.a["n"][:, kinds.index("qb")] > 0, t.a["n"][:, kinds.index("hc")] > 0
    shape = -1.5 * qb - 1.0 * hc  # team points; the sizes' ratio follows N21's fitted shifts
    eff = shape[:g] - shape[g:]
    m = np.isin(t.gseason, list(M.TEST))
    unit = np.mean(eff[m] ** 2) / np.mean(res[m] ** 2)  # expected share of squared error at scale 1
    shuffles = [t.shuffled(1000 + k) for k in range(M.COPIES)]
    for target in (0.0, 0.002, 0.005):
        k = float(np.sqrt(target / unit))
        got, gains = [], []
        for _ in range(SIMS):
            noise = res.copy()
            for s in np.unique(t.gseason):
                i = np.where(t.gseason == s)[0]
                noise[i] = res[rng.permutation(i)]
            r = score_one(t, t.mean + k * eff + noise, M.TEST, shuffles=shuffles)
            got.append(r["pass"])
            gains.append(r["gain"][0])
        label = (
            "nothing planted"
            if target == 0
            else f"planted {100 * target:.1f}% of squared error (new QB {-1.5 * k:+.2f} points, new head coach {-1.0 * k:+.2f})"
        )
        out(
            f"  {label}: mean gain {100 * np.mean(gains):+.2f}%; passes in {100 * np.mean(got):.0f}% of {SIMS} draws"
        )


def main(mode: str) -> None:
    out = Out(f"n23_i883_{mode}")
    old, sat = saturday_flags(out)
    t = T.Target("margin", sat)
    out(
        "flagged team games (change at most 8 games old), Saturday: "
        + str({k: int(sat[f"n_{k}"].is_between(1, 8).sum()) for k in T.KINDS})
    )
    out(
        "  as N21 had them: " + str({k: int(old[f"n_{k}"].is_between(1, 8).sum()) for k in T.KINDS})
    )
    if mode == "power":
        power(t, out)
        out.save()
        return
    shuffles = [t.shuffled(1000 + k) for k in range(M.COPIES)]
    res = {}
    for label, years in (("test 2016-2024", M.TEST), ("earlier 2011-2015", M.EARLIER)):
        r = score_one(t, t.y, years, shuffles=shuffles)
        res[label] = r
        m = r["m"]
        rows = M.season_rows("I883", label, t.gseason[m], r["fc"][m], t.mean[m], t.y[m], r["gain"])
        pl.DataFrame(rows).write_csv(HERE / f"n23_i883_{label.split()[0]}_seasons.csv")
        out(
            f"{label}: {m.sum():,} games; over Elo {M.fmt(r['gain'])}; copies' best {100 * r['copy']:+.2f}%"
        )
        out(
            "  by season: "
            + " ".join(f"{x['season'] % 100:02d}:{x['gain_pct']:+.2f}" for x in rows)
        )
    # own rows per kind
    r = res["test 2016-2024"]
    for j, k in enumerate(T.ON["margin"]):
        rr = t.rows_of(j) & r["m"]
        if rr.sum() >= 30:
            out(
                f"  games with a {k} flag ({rr.sum():,}): {M.fmt(M.gain(r['fc'][rr], t.mean[rr], t.y[rr], t.key[rr]))}"
            )
    # second outcome and the yardstick: home win, and the closing spread
    sp = load("game", parts=["pregame"], seasons=list(range(2009, M.LAST + 1))).select(
        "game_id", "spread_line"
    )
    ids = t.f.head(len(t.mean)).select("game_id")
    line = (
        ids.join(sp.unique("game_id"), on="game_id", how="left", maintain_order="left")[
            "spread_line"
        ]
        .to_numpy()
        .astype(float)
    )
    shift = r["fc"] - t.mean
    walked = (
        t.apply(c1(t, t.a, t.team_miss(t.y), range(2011, M.LAST + 1))) - t.mean
    )  # each season's shift from earlier seasons
    have = np.isfinite(line)
    m = r["m"] & have
    both, alone = np.full(len(shift), np.nan), np.full(len(shift), np.nan)
    for y_ in M.TEST:
        past, now = have & (t.gseason >= 2011) & (t.gseason < y_), t.gseason == y_
        for cols, store in (([line, walked], both), ([line], alone)):
            X = np.column_stack([np.ones(len(line)), *cols])
            store[now] = X[now] @ np.linalg.lstsq(X[past], t.y[past], rcond=None)[0]
    out(
        f"beside the closing spread: Elo plus the shift misses by {np.mean((r['fc'][m] - t.y[m]) ** 2):.1f}, Elo alone {np.mean((t.mean[m] - t.y[m]) ** 2):.1f}, the spread {np.mean((line[m] - t.y[m]) ** 2):.1f}"
    )
    out(
        f"  the shift added to the spread (fit on earlier seasons): {M.fmt(M.gain(both[m], alone[m], t.y[m], t.key[m]))}"
    )
    g = r["gain"]
    out(
        f"\nPASS RULE (2016-2024 interval above 0, beats 19 copies, 2011-2015 not below 0): {'YES' if r['pass'] and res['earlier 2011-2015']['gain'][2] >= 0 else 'no'} (gain {100 * g[0]:+.2f}%)"
    )
    out.save()


if __name__ == "__main__":
    main(sys.argv[1])
