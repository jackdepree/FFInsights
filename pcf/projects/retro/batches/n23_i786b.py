# ruff: noqa: E501, I001
"""N23, I786b: can a 0.05 sd coach pass-lean effect on a rookie receiver's snap share be seen at all? N23_bets.md.

Power only. The real lean-residual relationship is never computed: residuals are shuffled within class before anything.
"""

from pcf.core.seal import seal

seal()

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from d12_common import D, Out, c, get_config  # noqa: E402
from pcf.experts.draft_slot import data as DS  # noqa: E402

SIMS, SEED, SIZE = 4000, 20261227, 0.05
out = Out("n23_i786b")
cfg = get_config()
hist = sorted((cfg.zone("outputs") / "draft-slot").glob("*/history.parquet"))
h = (
    pl.scan_parquet(hist[0])
    .filter(
        (c("season") <= 2024)
        & (c("career_year") == 1)
        & c("group").is_in(["WR", "TE"])
        & (c("quantity") == "draft_slot_usage")
        & c("cls").is_between(2014, 2024)
    )
    .collect()
)
h = h.select("cls", "gsis_id", team=c("team").replace(D.FRANCHISE), prior="mean")
ps = (
    DS.player_seasons(DS.Frames().view())
    .filter(c("season") <= 2024)
    .with_columns(actual=DS.usage_of(pl.lit("off")))
)
j = h.join(
    ps.select("gsis_id", "season", "actual"),
    left_on=["gsis_id", "cls"],
    right_on=["gsis_id", "season"],
    how="left",
).with_columns(actual=c("actual").fill_null(0.0))
hh = (
    pl.scan_parquet(
        cfg.zone("outputs")
        / "coaching-choices"
        / "2f4aaa9eb54740dbbf18842de6ef5631"
        / "history.parquet"
    )
    .filter((c("key_kind") == "hc") & (c("measure") == "proe") & (c("season") <= 2024))
    .collect()
)
hh = hh.select(cls="season", team="team", lean=c("mean") - c("league")).unique(["cls", "team"])
d = j.join(hh, on=["cls", "team"], how="inner").sort("gsis_id", "cls")
cls = d["cls"].to_numpy()
res = (d["actual"] - d["prior"]).to_numpy()
res = res - res.mean()
z = d["lean"].to_numpy()
z = (z - z.mean()) / z.std()
rng = np.random.default_rng(SEED)
groups = [np.where(cls == k)[0] for k in np.unique(cls)]


def power(n_mult: int, size: float) -> float:
    """Share of draws where a one-coefficient fit on every row (the most generous design) finds the effect."""
    hits = 0
    for _ in range(SIMS):
        e = np.concatenate([res[g][rng.permutation(len(g))] for _ in range(n_mult) for g in groups])
        x = np.tile(z[np.concatenate(groups)], n_mult)
        y = e + size * res.std() * x
        xc, yc = x - x.mean(), y - y.mean()
        b = (xc @ yc) / (xc @ xc)
        se = np.sqrt(((yc - b * xc) ** 2).sum() / (len(y) - 2) / (xc @ xc))
        hits += b / se > 1.645
    return hits / SIMS


out(
    f"rookie WR/TE rows with a lean: {d.height}, classes {cls.min()}-{cls.max()}; residual sd {res.std():.3f}; lean sd {1000 * d['lean'].std():.1f} thousandths"
)
out(
    f"planted {SIZE} sd of the residual per sd of lean = {100 * SIZE * res.std():.2f} points of snap share"
)
out(
    f"  found, all rows: {100 * power(1, SIZE):.0f}% of {SIMS} draws; nothing planted: {100 * power(1, 0.0):.0f}%"
)
for m in (2, 4, 5):
    out(f"  with {m}x the rows ({m * d.height}): {100 * power(m, SIZE):.0f}%")
out.save()
