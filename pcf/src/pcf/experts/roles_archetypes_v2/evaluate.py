"""The per-code checks: do the codes repeat between halves, follow movers, persist season to season,
and (reported) recover position. A code is read only where it applies, centred by position and
season (position is for reading and centring, never a fit input)."""

# ruff: noqa: E501, E702, E731, I001, UP037
from __future__ import annotations

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression

from pcf.experts.player_style import cells as C
from pcf.experts.roles_archetypes_v2 import data as D
from pcf.experts.roles_archetypes_v2 import embed as E

c = pl.col
HALVES_BAR = 0.5
READ_SHARE = 0.2  # a code is read within the positions where it applies to this share


def rates_expo(df: pl.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    return df.select(D.RN).to_numpy(), df.select([f"e_{k}" for k in D.RN]).to_numpy()


def coded(placed: E.Placed, s: pl.DataFrame, h: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Season and half frames with the codes (z), applies (a) and values (v) of the placed rung."""
    out = []
    for df in (s, h):
        Z, A, V = placed.place(*rates_expo(df))
        k = Z.shape[1]
        keep = [x for x in ("gsis_id", "season", "half", "team", "pos") if x in df.columns]
        out.append(df.select(keep).with_columns(*[pl.Series(f"z{i}", Z[:, i]) for i in range(k)],
                                                *[pl.Series(f"a{i}", A[:, i]) for i in range(k)],
                                                *[pl.Series(f"v{i}", V[:, i]) for i in range(k)]))  # fmt: skip
    return out[0], out[1]


def read_positions(sz: pl.DataFrame, k: int) -> list[str]:
    g = sz.group_by("pos").agg(share=(c(f"a{k}") >= E.APPLIES_AT).mean())
    return g.filter(c("share") >= READ_SHARE)["pos"].to_list()


def centred(df: pl.DataFrame, col: str, over: tuple[str, ...] = ("season", "pos")) -> pl.DataFrame:
    return df.with_columns((c(col) - c(col).mean().over(*over)).alias(col))


def halves_r(hz: pl.DataFrame, sz: pl.DataFrame, k: int, seasons=D.TEST) -> float:
    d = hz.join(sz.filter(c(f"a{k}") >= E.APPLIES_AT).select("gsis_id", "season"), on=["gsis_id", "season"])
    d = d.filter(c("pos").is_in(read_positions(sz, k)) & c("season").is_in(list(seasons)))
    d = centred(d, f"z{k}", ("season", "pos", "half"))
    w = d.pivot(on="half", index=["gsis_id", "season"], values=f"z{k}").drop_nulls()
    return float(np.corrcoef(w["0"], w["1"])[0, 1]) if w.height > 30 else float("nan")


def season_pairs(sz: pl.DataFrame, k: int, last_from: int = 2020) -> pl.DataFrame:
    a = sz.filter((c(f"a{k}") >= E.APPLIES_AT) & c("pos").is_in(read_positions(sz, k)))
    a = centred(a, f"z{k}").select("gsis_id", "season", "team", "pos", role=pl.lit("x"), rate=c(f"z{k}"))
    return C.pairs(a).filter(c("season") >= last_from)


def code_checks(placed: E.Placed, s: pl.DataFrame, h: pl.DataFrame, draws: int = 300) -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    """One row per active code: applies share, halves r (test seasons), stayers/movers, persistence."""
    sz, hz = coded(placed, s, h)
    A = sz.select([f"a{k}" for k in range(len(placed.centre))]).to_numpy()
    rows = []
    for k in E.active_codes(A[sz["season"].is_in(list(D.TEST)).to_numpy()]):
        p = season_pairs(sz, k)
        fm = C.follows(p, draws=draws)
        pooled = float(np.corrcoef(p["rate"], p["rate_n"])[0, 1]) if p.height > 30 else float("nan")
        rows.append({"code": k, "applies": float((A[:, k] >= E.APPLIES_AT).mean()), "halves_r": halves_r(hz, sz, k), "persist": pooled,
                     **{x: fm[x] for x in ("stayers", "movers_r", "kept", "mv_lo", "follows", "movers")}})  # fmt: skip
    return pl.DataFrame(rows), sz, hz


def rung_scores(R: pl.DataFrame) -> dict[str, float]:
    n = R.height
    return {"active": n, "H": float(R["halves_r"].median()), "F": float(R["follows"].mean()), "repeat": int((R["halves_r"] >= HALVES_BAR).sum()),
            "follow": int(R["follows"].sum()), "persist": float(R["persist"].median())}  # fmt: skip


def beats(hi: dict[str, float], lo: dict[str, float]) -> bool:
    """The pre-registered rule: higher by 0.03+ on halves repeat, and not lower by more than one code on movers."""
    return hi["H"] - lo["H"] >= 0.03 and hi["F"] >= lo["F"] - 1 / max(hi["active"], 1)


def position_recovery(placed: E.Placed, s: pl.DataFrame, sz: pl.DataFrame) -> float:
    cols = [f"z{k}" for k in range(len(placed.centre))]
    tr, te = sz["season"].is_in(list(D.FIT)).to_numpy(), sz["season"].is_in(list(D.TEST)).to_numpy()
    X, y = sz.select(cols).to_numpy(), sz["pos"].to_numpy()
    lr = LogisticRegression(max_iter=3000).fit(X[tr], y[tr])
    return float((lr.predict(X[te]) == y[te]).mean())
