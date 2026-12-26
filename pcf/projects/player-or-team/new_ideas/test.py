# ruff: noqa: E501
"""The test (NEW_IDEAS.md step 2): all 15 ideas, the frozen ranking's order, with every reading the
rules name, then whether the ranking was any good. Writes results*.csv and ranking_score.csv."""

from __future__ import annotations

import hashlib
import math

import numpy as np
import polars as pl

import common as C
from ideas import BY_ID, IDEAS

c = pl.col
DRAWS = 1000
TEST = range(2020, 2025)


def frozen() -> pl.DataFrame:
    data = (C.HERE / "ranking.csv").read_bytes().replace(b"\r\n", b"\n")
    want = (C.HERE / "ranking.sha256").read_text(encoding="utf-8").split()[0]
    assert hashlib.sha256(data).hexdigest() == want, "ranking.csv changed since it was frozen"
    return pl.read_csv(C.HERE / "ranking.csv")


def interval(boots: np.ndarray) -> tuple[float, float]:
    lo, hi = np.nanpercentile(boots, [5, 95])
    return float(lo), float(hi)


def reading(tables, controls=None) -> dict:
    point, boots = C.idea_link(tables, DRAWS, controls=controls)
    lo, hi = interval(boots)
    return {"link": point, "lo": lo, "hi": hi, "sd": float(np.nanstd(boots)), "pairs": sum(t.height for t in tables), "boots": boots}


def walk_forward(tables) -> dict:
    """% drop in next-season squared error from adding the ingredient to the published value."""
    gains, draws, n = [], [], []
    for t in tables:
        base = "R" if t["job"][0] == "line" else "V"
        players, diffs, bases = [], [], []
        for pos in sorted(t["pos"].unique().to_list()):
            x = t.filter(c("pos") == pos)
            for year in TEST:
                train = x.filter(c("season") + 1 < year)
                test = x.filter(c("season") + 1 == year)
                if train.height < 30 or not test.height:
                    continue
                err = []
                for cols in ([base], [base, "A"]):
                    design = lambda f: np.column_stack([np.ones(f.height)] + [f[k].to_numpy() for k in cols])  # noqa: B023
                    b = np.linalg.lstsq(design(train), train["Y"].to_numpy(), rcond=None)[0]
                    err.append((test["Y"].to_numpy() - design(test) @ b) ** 2)
                players += test["gsis_id"].to_list()
                diffs.append(err[0] - err[1])
                bases.append(err[0])
        d, e = np.concatenate(diffs), np.concatenate(bases)
        uniq = sorted(set(players))
        at = np.array([uniq.index(g) for g in players])
        w = C.player_weights(uniq, DRAWS)[:, at]
        gains.append(100 * d.sum() / e.sum())
        draws.append(100 * (w @ d) / (w @ e))
        n.append(len(d))
    weight = np.array(n) / sum(n)
    lo, hi = interval(weight @ np.vstack(draws))
    return {"wf_gain_pct": float(weight @ np.array(gains)), "wf_lo": lo, "wf_hi": hi, "wf_rows": sum(n)}


def bh(p: np.ndarray, q: float = 0.10) -> np.ndarray:
    order = np.argsort(p)
    ok = p[order] <= q * np.arange(1, len(p) + 1) / len(p)
    keep = np.zeros(len(p), bool)
    if ok.any():
        keep[order[: np.nonzero(ok)[0].max() + 1]] = True
    return keep


def ranks(x: np.ndarray) -> np.ndarray:
    return pl.Series(x).rank("average").to_numpy()


def spearman(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.corrcoef(ranks(a), ranks(b))[0, 1])


def score_rankings(order: pl.DataFrame, main: dict) -> pl.DataFrame:
    rng = np.random.default_rng(2026)
    rows = []
    for label, drop in (("all 15", set()), ("without I1222", {"I1222"})):
        t = order.filter(~c("idea").is_in(list(drop)))
        ids = t["idea"].to_list()
        sign = np.array([BY_ID[i].sign for i in ids])
        point = sign * np.array([main[i]["link"] for i in ids])
        boots = sign[:, None] * np.vstack([main[i]["boots"] for i in ids])
        who = {"rule": -t["rule_rank"].to_numpy().astype(float), "claude": t["claude_odds"].to_numpy()}
        got, drawn = {}, {}
        for name, score in who.items():
            got[name] = spearman(score, point)
            drawn[name] = np.array([spearman(score, boots[:, k]) for k in range(DRAWS)])
        rand = np.array([spearman(rng.permutation(len(ids)).astype(float), point) for _ in range(1000)])
        for name in who:
            lo, hi = interval(drawn[name])
            rows.append({"set": label, "measure": f"spearman {name}", "value": got[name], "lo": lo, "hi": hi,
                         "share_of_random_orders_below": float((rand < got[name]).mean())})  # fmt: skip
            top = np.argsort(-who[name], kind="stable")[:5]
            rest = np.setdiff1d(np.arange(len(ids)), top)
            lo, hi = interval(boots[top].mean(0) - boots[rest].mean(0))
            rows.append({"set": label, "measure": f"top five minus the rest, {name}", "lo": lo, "hi": hi,
                         "value": float(point[top].mean() - point[rest].mean())})  # fmt: skip
        lo, hi = interval(drawn["rule"] - drawn["claude"])
        rows.append({"set": label, "measure": "spearman rule minus claude", "value": got["rule"] - got["claude"], "lo": lo, "hi": hi})
        lo, hi = interval(rand)
        rows.append({"set": label, "measure": "spearman of random orders", "value": float(rand.mean()), "lo": lo, "hi": hi})
    return pl.DataFrame(rows, infer_schema_length=None)


def main() -> None:
    order = frozen()
    d = C.Data()
    main_, rows, positions, untested = {}, [], [], []
    for idea_id in order["idea"].to_list():
        idea = BY_ID[idea_id]
        tables = C.idea_tables(d, idea)
        if not tables:
            untested.append(idea_id)
            continue
        m = reading(tables)
        main_[idea_id] = m
        row = {"idea": idea_id, **{k: m[k] for k in ("link", "lo", "hi", "sd", "pairs")}}
        row["p"] = math.erfc(abs(m["link"] / m["sd"]) / math.sqrt(2))
        row["clear"] = (m["lo"] if idea.sign > 0 else -m["hi"]) > 0
        for label, keep in (("movers", c("team") != c("next_team")), ("stayers", c("team") == c("next_team"))):
            part = [u for t in tables if (u := t.filter(keep)).height > 20]
            s = reading(part)
            row.update({f"{label}_link": s["link"], f"{label}_lo": s["lo"], f"{label}_hi": s["hi"], f"{label}_pairs": s["pairs"]})
        s = reading(tables, controls=["R"])
        row.update({"chain_link": s["link"], "chain_lo": s["lo"], "chain_hi": s["hi"]})
        row.update(walk_forward(tables))
        rows.append(row)
        for t in tables:
            for pos in sorted(t["pos"].unique().to_list()):
                s = reading([t.filter(c("pos") == pos)])
                positions.append({"idea": idea_id, "job": t["job"][0], "position": pos, **{k: s[k] for k in ("link", "lo", "hi", "pairs")}})
        print(idea_id, f"{m['link']:+.3f} [{m['lo']:+.3f}, {m['hi']:+.3f}] n={m['pairs']}", flush=True)

    res = pl.DataFrame(rows, infer_schema_length=None)
    fdr = bh(res["p"].to_numpy())
    res = res.with_columns(fdr=pl.Series(fdr), holds=pl.Series(fdr) & c("clear"))
    res = res.join(order.select("idea", "name", "sign", "rule_rank", "claude_rank", "claude_odds", "forecast", "overlap"), on="idea", how="left").sort("rule_rank")
    res.write_csv(C.HERE / "results.csv", float_precision=5)
    pl.DataFrame(positions).write_csv(C.HERE / "results_positions.csv", float_precision=5)
    score = score_rankings(order.filter(c("idea").is_in(list(main_))), main_)
    score.write_csv(C.HERE / "ranking_score.csv", float_precision=5)

    with pl.Config(tbl_rows=40, tbl_cols=20, tbl_width_chars=250, fmt_str_lengths=40):
        print(res.select("idea", "rule_rank", "forecast", "link", "lo", "hi", "p", "holds", "movers_link", "stayers_link", "chain_link", "wf_gain_pct", "wf_lo", "wf_hi"))
        print(score)
    print("untested:", untested)


if __name__ == "__main__":
    main()
