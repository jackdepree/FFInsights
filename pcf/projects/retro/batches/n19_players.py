"""N19, step 1: each player-season's chance of his depth-chart position, walk-forward on earlier
seasons. Player level only: no team or coach is scored here."""

# ruff: noqa: E501

from __future__ import annotations

import n19_common as N
import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

c = pl.col


def walk(h: pl.DataFrame, label: str, rung: str) -> pl.DataFrame:
    out = []
    for s in N.SCORED:
        tr, te = h.filter(c("season") < s), h.filter(c("season") == s)
        X, Z = tr.select(N.CODES).to_numpy(), te.select(N.CODES).to_numpy()
        y = tr[label].to_numpy()
        if rung == "logistic":
            sc = StandardScaler().fit(X)
            m = LogisticRegression(C=1.0, max_iter=5000).fit(sc.transform(X), y)
            P = m.predict_proba(sc.transform(Z))
        else:
            m = HistGradientBoostingClassifier(
                max_depth=3, learning_rate=0.05, max_iter=200, early_stopping=False, random_state=0
            ).fit(X, y)
            P = m.predict_proba(Z)
        cls = list(m.classes_)
        true = np.array([cls.index(v) for v in te[label].to_list()])
        out.append(
            te.select("gsis_id", "season").with_columns(
                p=pl.Series(P[np.arange(te.height), true]),
                pred=pl.Series([cls[k] for k in P.argmax(1)]),
            )
        )
    return pl.concat(out)


def main() -> None:
    out = N.Out("n19_players")
    h = N.edge_labels(N.history())
    out(f"player-seasons {h.height}; without a fine depth label {h['fine'].null_count()}")
    out(
        f"EDGE player-seasons {h.filter(c('pos_edge') == 'EDGE').height} (from DL {h.filter((c('pos_edge') == 'EDGE') & (c('pos') == 'DL')).height}, from LB {h.filter((c('pos_edge') == 'EDGE') & (c('pos') == 'LB')).height})"
    )
    keep = h.filter(c("season").is_in(list(N.SCORED))).select(
        "gsis_id", "season", "team", "side", "pos", "pos_edge", "fine", "snaps"
    )
    for tag, label in (("", "pos"), ("_edge", "pos_edge")):
        fits = {r: walk(h, label, r) for r in ("logistic", "trees")}
        for r, f in fits.items():
            keep = keep.join(
                f.rename({"p": f"p_{r}{tag}", "pred": f"pred_{r}{tag}"}),
                on=["gsis_id", "season"],
                how="left",
            )
        d = keep.select(
            "gsis_id",
            label,
            "season",
            lg=-c(f"p_logistic{tag}").clip(1e-6).log(),
            tr=-c(f"p_trees{tag}").clip(1e-6).log(),
        )
        by = d.group_by("gsis_id").agg(diff=(c("lg") - c("tr")).sum(), n=pl.len()).sort("gsis_id")
        rng = np.random.default_rng(N.SEED)
        diff, n = by["diff"].to_numpy(), by["n"].to_numpy()
        boot = []
        for _ in range(2000):
            i = rng.integers(0, len(n), len(n))
            boot.append(diff[i].sum() / n[i].sum())
        lo, hi = np.percentile(boot, [5, 95])
        chosen = "trees" if lo > 0 else "logistic"
        out(
            f"[{label}] log loss: logistic {d['lg'].mean():.4f}, trees {d['tr'].mean():.4f}; trees' gain 90% {lo:+.4f} to {hi:+.4f} -> {chosen} is used"
        )
        for r in ("logistic", "trees"):
            hit = (
                keep.select("season", ok=c(f"pred_{r}{tag}") == c(label))
                .group_by("season")
                .agg(c("ok").mean())
                .sort("season")
            )
            out(
                f"  {r} recovers position by season: "
                + ", ".join(f"{a} {b:.3f}" for a, b in hit.iter_rows())
                + f"; all {keep.select((c(f'pred_{r}{tag}') == c(label)).mean()).item():.3f}"
            )
        keep = keep.with_columns(
            (1 - c(f"p_{chosen}{tag}")).alias(f"amb{tag}"),
            c(f"pred_{chosen}{tag}").alias(f"pred{tag}"),
        )
    N.OUT.mkdir(parents=True, exist_ok=True)
    keep.write_parquet(N.OUT / "players.parquet")
    out.save()


if __name__ == "__main__":
    main()
