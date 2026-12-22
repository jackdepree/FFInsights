# ruff: noqa: E501, I001
"""N25, I965: range offsets for the 50/50 lasso-and-trees blend of opportunity-quality's rest-of-season
forecast (eff_rest), fit on the blend's own misses. Test only; nothing ships. Pass rule: N25_bets.md.
Saved features, refit each season, as n24_g2_i553.py did. Reads the main checkout's data; writes only
the .txt and .csv beside this script.

    PYTHONPATH=src PCF_DATA_DIR=<main pcf/data> <python> projects/retro/batches/n25_i965.py
"""
from n24_g2_common import Out, boot_gain, fmt, c, pl, np, HERE

from pcf.baselines.common import fit_offsets, with_ranges
from pcf.data.gateway import Gateway, TableSource
from pcf.experts.opportunity_quality import downstream as D
from pcf.experts.opportunity_quality import horizons as H
from pcf.experts.opportunity_quality import model as M
from pcf.validation import backtest
from pcf.validation.scores import row_losses

out = Out("n25_i965")
KEYS = D.KEYS
LAST = 2024
QS = ("q10", "q50", "q90")
before = c("game_id").str.slice(0, 4).cast(pl.Int32) <= LAST
gw = Gateway(TableSource(seasons=list(range(2012, LAST + 1))))
Base = H.HORIZONS["eff_rest"]


class Blend(Base):
    """mean = half lasso, half trees; q = the lasso's offsets around it (I553's form); f = offsets from
    the blend's own misses on the late fifth of the training fold."""

    def fit(self, train):
        x = train.select(self.columns).to_numpy().astype(float)
        y = train["y"].to_numpy().astype(float)
        w = train["weight"].to_numpy().astype(float)
        cut = int(len(y) * 0.8)
        early = {k: M._fit_amount(x[:cut], y[:cut], w[:cut], k) for k in ("lasso", "trees")}
        guess = {k: np.maximum(M._predict_amount(m, x[cut:]), 0.0) for k, m in early.items()}

        def offsets(mean):
            late = self._sized(train[cut:], mean)
            return fit_offsets(late.with_columns(resid=pl.Series(y[cut:]) - c("mean"), weight=pl.Series(w[cut:])), H.BY)

        return {"amount": {k: M._fit_amount(x, y, w, k) for k in ("lasso", "trees")},
                "lasso": offsets(guess["lasso"]), "fold": offsets(0.5 * (guess["lasso"] + guess["trees"]))}

    def predict(self, model, rows):
        x = rows.select(self.columns).to_numpy().astype(float)
        lm, tm = (np.maximum(M._predict_amount(model["amount"][k], x), 0.0) for k in ("lasso", "trees"))
        bm = 0.5 * (lm + tm)
        sized = self._sized(rows, bm)
        # with_ranges joins, and the join doesn't keep row order: bring its columns back by key
        def ranged(mean, offsets):
            r = with_ranges(self._sized(rows, mean), offsets, H.BY)
            return sized.select(self.keys()).join(r, on=self.keys(), how="left", maintain_order="left")

        own = ranged(lm, model["lasso"])
        # the lasso's offsets as its predict gives them (ranges kept at 0 or above), as I553 took them
        off = {q: (own[q].clip(0.0) - own["mean"]).to_numpy() for q in QS}
        fold = ranged(bm, model["fold"])
        return sized.select(*self.keys(), "position", "size", "mean").with_columns(
            lm=pl.Series(lm),
            **{q: pl.Series(np.clip(bm + off[q], 0.0, None)) for q in QS},
            **{f"raw_{q}": pl.Series(bm + off[q]) for q in QS},
            **{f"fold_{q}": fold[q].clip(0.0) for q in QS},
        )


expert = Blend()
kind = Base().kind
feats = pl.scan_parquet(D.saved_dir("eff_rest") / "features.parquet").filter(before).collect()
outs = pl.scan_parquet(D.saved_dir("eff_rest") / "targets.parquet").filter(before).collect()
every = backtest.steps(gw.calendar, expert.cadence, range(2013, LAST + 1), expert.run)  # the saved features' step numbers count from 2013
season_of = {s.index: s.season for s in every}
test = [s.index for s in every if s.season >= 2014]  # 2013 has nothing to train on
pred = backtest.walk(expert, feats, outs, every, test, "season", backtest.HALF_LIFE)
pred = pred.join(outs.select(*KEYS, "y"), on=KEYS, how="inner").with_columns(season=c("step").replace_strict(season_of))
out(f"walk: {pred.height:,} rows, seasons {pred['season'].min()}-{pred['season'].max()}")

# the verdict form: offsets from the blend's walk-forward misses of earlier seasons (equal weights)
parts = []
for s in sorted(pred["season"].unique().to_list()):
    earlier = pred.filter(c("season") < s)
    if earlier.is_empty():
        continue
    offs = fit_offsets(earlier.select("position", "size", resid=c("y") - c("mean"), weight=pl.lit(1.0)), H.BY)
    now = pred.filter(c("season") == s)
    w = with_ranges(now.select(*KEYS, "position", "size", "mean"), offs, H.BY)  # joined back by key below
    parts.append(now.join(w.select(*KEYS, *[c(q).clip(0.0).alias(f"own_{q}") for q in QS]), on=KEYS, how="left"))
j = pl.concat(parts).sort(*KEYS)


def losses(d, prefix, y=None):
    f = d.select(*KEYS, "step", "season", "mean", *[c(f"{prefix}{q}").alias(q) for q in QS], y=c("y") if y is None else pl.Series("y", y))
    return row_losses(f, kind)["loss"].to_numpy()


def cover(d, prefix, y=None):
    y = d["y"].to_numpy() if y is None else y
    return float(((y >= d[f"{prefix}q10"].to_numpy()) & (y <= d[f"{prefix}q90"].to_numpy())).mean())


FORMS = (("lasso's offsets (I553)", ""), ("own earlier walk-forward misses (verdict)", "own_"), ("own misses inside the fold (reading)", "fold_"))
rows = []
for window, seasons in (("2016-2024", range(2016, LAST + 1)), ("earlier 2015 (2014 has no earlier misses)", (2015,))):
    d = j.filter(c("season").is_in(list(seasons)))
    step, season = d["step"].to_numpy(), d["season"].to_numpy()
    base = losses(d, "")
    out(f"\n== {window}: {d.height:,} rows")
    out(f"  lasso's offsets, unclipped as I553 scored them: coverage {cover(d, 'raw_'):.1%}")
    for name, p in FORMS:
        width = float((d[f"{p}q90"] - d[f"{p}q10"]).mean())
        line = f"  {name}: coverage {cover(d, p):.1%}, mean width {width:.2f} points a game, mean loss {losses(d, p).mean():.4f}"
        if p:
            line += f"; range score over lasso's offsets {fmt(boot_gain(losses(d, p), base, step))}"
        out(line)
        covs = {int(s): 100 * cover(d.filter(c("season") == s), p) for s in sorted(set(season.tolist()))}
        out("      coverage by season: " + ", ".join(f"{s} {v:.1f}" for s, v in covs.items()))
        if p:
            lp = losses(d, p)
            per = {int(s): 100 * (1 - lp[season == s].sum() / base[season == s].sum()) for s in sorted(set(season.tolist()))}
            out("      gain by season: " + ", ".join(f"{s} {v:+.2f}" for s, v in per.items()))
            rows += [{"form": name, "window": window, "season": s, "gain": v, "coverage": covs[s]} for s, v in per.items()]
    # reading: against today's shipped pair (the lasso's mean with the lasso's offsets)
    t = d.with_columns(mean=c("lm"), **{f"today_{q}": (c("lm") + c(f"raw_{q}") - c("mean")).clip(0.0) for q in QS})
    out(f"  today's lasso, for scale: coverage {cover(t, 'today_'):.1%}; own-misses blend's range score over it {fmt(boot_gain(losses(d, 'own_'), losses(t, 'today_'), step))}")
    if window == "2016-2024":
        own = losses(d, "own_")
        gain = boot_gain(own, base, step)
        cv = cover(d, "own_")
        out(f"  VERDICT I965: {'passes' if 0.78 <= cv <= 0.82 and gain[2] > 0 else 'does not pass'} (coverage {cv:.1%} in 78-82: {0.78 <= cv <= 0.82}; does not lose: {gain[2] > 0})")
        # planted: outcomes drawn as the blend's mean plus misses resampled within position and size
        rng = np.random.default_rng(965)
        y = d["y"].to_numpy() - d["mean"].to_numpy()
        fake = np.empty(d.height)
        cell = d.select(c("position") + "_" + c("size").cast(pl.String)).to_series().to_numpy()
        for k in np.unique(cell):
            m = cell == k
            fake[m] = rng.choice(y[m], m.sum())
        fake = np.clip(d["mean"].to_numpy() + fake, 0.0, None)
        out(f"  planted (truth = blend mean + its own misses resampled by cell): coverage own {cover(d, 'own_', fake):.1%}, lasso's {cover(d, '', fake):.1%}; own over lasso's {fmt(boot_gain(losses(d, 'own_', fake), losses(d, '', fake), step))}")

pl.DataFrame(rows).write_csv(HERE / "n25_i965_seasons.csv")
out.save()
