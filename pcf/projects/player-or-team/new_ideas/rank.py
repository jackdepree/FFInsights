# ruff: noqa: E501
"""The ranking (NEW_IDEAS.md step 1): the frozen simple rule's forecast for each idea by position and
pooled, beside Claude's odds. It reads each stat beside itself a season later and the two stats beside
each other in the same season; of next season's job rate it uses only whether there is one.
Writes ranking.csv and ranking_positions.csv. Needs LINK_RULE_DIR."""

from __future__ import annotations

import hashlib
import json
from types import SimpleNamespace

import numpy as np
import polars as pl

import common as C
from ideas import IDEAS

c = pl.col


def season_tables(frame: pl.DataFrame, players: list[str], col: str) -> dict[int, np.ndarray]:
    index = {g: i for i, g in enumerate(players)}
    out = {}
    for s in C.SEASONS:
        x = np.full(len(players), np.nan)
        sub = frame.filter(c("season") == s)
        for g, v in zip(sub["gsis_id"], sub[col], strict=True):
            if v is not None and g in index:
                x[index[g]] = v
        out[s] = x
    return out


def position_object(d: C.Data, pos: str, a: pl.DataFrame, b: pl.DataFrame):
    """What link_inputs.inputs_for reads: names, values, odd and even per season (players x [A, B])."""
    groups = d.groups.filter(c("pos") == pos).select("gsis_id", "season")
    mine = [t.join(groups, on=["gsis_id", "season"], how="semi") for t in (a, b)]
    players = sorted(set(mine[0]["gsis_id"]) | set(mine[1]["gsis_id"]))
    p = SimpleNamespace(pos=pos, names=["ingredient", "job"])
    for name, col in (("values", "v"), ("odd", "odd"), ("even", "even")):
        each = [season_tables(t, players, col) for t in mine]
        setattr(p, name, {s: np.column_stack([each[0][s], each[1][s]]) for s in C.SEASONS})
    return p


def main() -> None:
    folder = C.rule_folder()
    import link_inputs
    import link_models as M

    chosen = json.loads((folder / "chosen.json").read_text(encoding="utf-8"))
    labelled, _ = M.load()
    rule = M.Smart(labelled, tuple(chosen["smart"]))
    stored = json.loads((C.HERE / "coefficients.json").read_text(encoding="utf-8"))
    assert np.allclose(rule.b, stored["b"])

    d = C.Data()
    rows = []
    for idea in IDEAS:
        ingredient = d.ingredient(idea.ingredient)
        for job in idea.jobs:
            job_rate = d.job_rates(job)
            for pos in idea.positions:
                p = position_object(d, pos, ingredient, job_rate)
                link = dict(a="ingredient", b="job", part="", ceo="", family_a="", family_b="", same_family="0", overlap="0")
                got = link_inputs.inputs_for(p, [link])
                if not got:
                    rows.append({"idea": idea.id, "job": job, "position": pos, "forecast": None, "n": 0})
                    continue
                x = got[0]
                frame = pl.DataFrame(got, infer_schema_length=None).with_columns(
                    pl.col("within_a", "next_a", "within_b", "next_b", "r_ab").cast(pl.Float64).fill_nan(None)
                )
                rows.append({"idea": idea.id, "job": job, "position": pos, "forecast": float(rule.predict(frame)[0]),
                             "n": x["n"], **{k: x[k] for k in ("within_a", "next_a", "within_b", "next_b", "r_ab")}})  # fmt: skip
    by_pos = pl.DataFrame(rows, infer_schema_length=None)
    by_pos.write_csv(C.HERE / "ranking_positions.csv", float_precision=5)

    pooled = (
        by_pos.drop_nulls("forecast")
        .group_by("idea")
        .agg(forecast=(c("forecast") * c("n")).sum() / c("n").sum(), pairs=c("n").sum())
    )
    base = pl.DataFrame(
        [{"idea": i.id, "name": i.name, "sign": i.sign, "claude_odds": i.odds, "overlap": i.overlap} for i in IDEAS]
    )
    t = base.join(pooled, on="idea", how="left").with_columns(signed=c("forecast") * c("sign"))
    t = t.with_columns(
        rule_rank=c("signed").rank("min", descending=True).fill_null(len(IDEAS)).cast(pl.Int64),
        claude_rank=c("claude_odds").rank("average", descending=True),
    ).sort("rule_rank", "idea")
    path = C.HERE / "ranking.csv"
    t.write_csv(path, float_precision=5)
    digest = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    (C.HERE / "ranking.sha256").write_text(f"{digest}  ranking.csv (LF line ends)\n", encoding="utf-8")
    with pl.Config(tbl_rows=20, tbl_cols=12, tbl_width_chars=160):
        print(t)
    print(digest)


if __name__ == "__main__":
    main()
