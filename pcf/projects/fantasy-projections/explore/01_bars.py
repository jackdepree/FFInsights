"""The bars: the four box-score baselines and ECR (isotonic, and the CEO's lasso / ridge on ECR),
walk-forward, for PPR and half-PPR. Saves `bars.parquet` (one row per variant and player-game)."""

from __future__ import annotations

import numpy as np
import polars as pl
from sklearn.linear_model import Ridge

from common import POSITIONS, save
from pcf.baselines import scored
from pcf.baselines.averages import LastSeason, RollingAverage, SeasonAverage
from pcf.baselines.common import fit_offsets, target_points, with_ranges
from pcf.baselines.ecr import Ecr, band
from pcf.baselines.lasso import Lasso, fit_lasso, predict_lasso, weighted_mse
from pcf.validation import backtest

c = pl.col
ECR_BY = ("position", "band")
ALPHAS = {"ridge": np.geomspace(100.0, 0.1, 13), "lasso": np.geomspace(1.0, 1e-3, 16)}


class EcrLinear(Ecr):
    """The CEO's ECR bar: a ridge or lasso per position on rank, log rank, ecr_sd, their
    product and the rank band."""

    method = "ridge"
    scoring = "half"

    def target(self, view):
        return target_points(view.table("player_game"), self.scoring, self.keys())

    @staticmethod
    def design(rows: pl.DataFrame) -> np.ndarray:
        r = rows["ecr_rank"].to_numpy().astype(float)
        sd = rows["ecr_sd"].fill_null(0).to_numpy().astype(float)
        b = rows["band"].to_numpy()
        cols = [r, np.log(r), sd, sd / np.sqrt(r)]
        cols += [(b == k).astype(float) for k in ("13-24", "25-36", "37+")]
        return np.column_stack(cols)

    def fit(self, train: pl.DataFrame):
        models, preds = {}, []
        for pos in POSITIONS:
            g = train.filter(c("position") == pos)
            x, y, w = self.design(g), g["y"].to_numpy(), g["weight"].to_numpy()
            cut = int(len(y) * 0.8)
            errs = [weighted_mse(self._fit_one(x[:cut], y[:cut], w[:cut], a)(x[cut:]),
                                 y[cut:], w[cut:]) for a in ALPHAS[self.method]]
            f = self._fit_one(x, y, w, ALPHAS[self.method][int(np.argmin(errs))])
            models[pos] = f
            preds.append(g.select(*ECR_BY, "weight", resid=c("y") - pl.Series(f(x))))
        return {"models": models, "offsets": fit_offsets(pl.concat(preds), ECR_BY)}

    def _fit_one(self, x, y, w, alpha):
        if self.method == "lasso":
            (m,) = fit_lasso(x, y, w, [alpha])
            return lambda z: predict_lasso(m, z)
        mu = w @ x / w.sum()
        sd = np.sqrt(w @ (x - mu) ** 2 / w.sum())
        sd[sd == 0] = 1.0
        r = Ridge(alpha=alpha).fit((x - mu) / sd, y, sample_weight=w / w.mean())
        return lambda z: r.predict((z - mu) / sd)

    def predict(self, model, rows: pl.DataFrame) -> pl.DataFrame:
        out = []
        for pos, f in model["models"].items():
            g = rows.filter(c("position") == pos)
            if g.height:
                out.append(g.select(*self.keys(), *ECR_BY).with_columns(
                    mean=pl.Series(f(self.design(g)))))
        out = pl.concat(out)
        return with_ranges(out, model["offsets"], ECR_BY).select(
            *self.keys(), "mean", "q10", "q50", "q90")


def variants():
    for scoring in ("half", "ppr"):
        for name, cls in (("lasso", Lasso), ("rolling4", RollingAverage),
                          ("season", SeasonAverage), ("last_season", LastSeason)):
            v = scored(cls, scoring)
            yield f"{name}_{scoring}", type(f"{v.__name__}Sat", (v,), {"run": "saturday"}), None
        yield f"ecr_iso_{scoring}", type(
            f"Iso{scoring}", (Ecr,),
            {"target": lambda self, view, s=scoring: target_points(
                view.table("player_game"), s, self.keys())}), [2022, 2023, 2024]
        for m in ("ridge", "lasso"):
            yield f"ecr_{m}_{scoring}", type(
                f"E{m}{scoring}", (EcrLinear,), {"method": m, "scoring": scoring}), [2022, 2023, 2024]


def main():
    out = []
    for name, cls, seasons in variants():
        bt = backtest.run(cls(), seasons=seasons or [2021, 2022, 2023, 2024])
        h = bt.history.join(bt.features.select("gsis_id", "game_id").unique(),
                            on=["gsis_id", "game_id"], how="semi")
        out.append(h.select("gsis_id", "game_id", "q10", "q50", "q90", "mean", "y", "step")
                   .with_columns(variant=pl.lit(name)))
        print(name, h.height, flush=True)
    save(pl.concat(out), "bars")


if __name__ == "__main__":
    main()
