# ruff: noqa: E501, I001
"""N27 part A, item 2: the next-season forecast with shrunk three-season efficiency (I962), from the
package's own code (`season.n1`). Reproduces N26's gain, reads the 80% ranges, and writes the new
next_season history under this checkout's data (never the main one). Bets: N27_A_bets.md.

    PYTHONPATH=src <python> projects/retro/batches/n27_next.py
"""
import uuid

from n24_g2_common import Out, fmt, c, pl, np
import n26_common as N

from pcf.composites.player_opportunity import frame as F
from pcf.composites.player_opportunity import save2 as S2
from pcf.composites.player_opportunity import season as S
from pcf.config import get_config

out = Out("n27_next")
SIDES = ("targets", "carries")
d = pl.read_parquet(F.cache_dir() / "rows_ros.parquet")
x = S.with_efficiency(S.frame(d), S.efficiency(S.plays()))


def old(side, test, train_from):
    return S.walk(x, d, f"y_{side}", [f for f in S.n1_features(side) if not f.startswith("sh_")], test, train_from)


def err(a, b, side, seasons):
    j = a.select("gsis_id", "season", "team_season", a="pred", t=f"y_{side}").join(b.select("gsis_id", "season", b="pred"), on=S.KEYS)
    j = j.filter(c("season").is_in(seasons))
    return ((j["a"] - j["t"]) ** 2).to_numpy(), ((j["b"] - j["t"]) ** 2).to_numpy(), j["team_season"].to_numpy(), j["season"].to_numpy()


for label, walks, train_from, seasons in (("2019-2024", list(range(2019, 2025)), 2017, list(range(2019, 2025))), ("earlier 2016-2018", [2016, 2017, 2018], 2014, [2016, 2017, 2018])):
    parts = []
    for side in SIDES:
        a = S.walk(x, d, f"y_{side}", S.n1_features(side), walks, train_from)
        parts.append(err(a, old(side, walks, train_from), side, seasons))
        g = N.gain(*parts[-1])
        out(f"  {label}, {side}: {N.txt(g)}")
    pool = N.gain(*(np.concatenate(v) for v in zip(*parts, strict=True)))
    out(f"  {label}, pooled targets and carries (N26's measure): {N.txt(pool)}; seasons {N.seas(pool[3])}")

# the shipped history, old against new, and its ranges
new = S2.next_history("n27")
v1 = pl.read_parquet(get_config().zone("outputs") / "player-opportunity" / "next_season" / "07ce31971c704fc7a97c3c75973d0475" / "history.parquet")
truth = S.n1(x, d).select(*S.KEYS, "pos", next_targets="y_targets", next_carries="y_carries", next_opps="y_opps")
truth = truth.unpivot(index=[*S.KEYS, "pos"], on=["next_targets", "next_carries", "next_opps"], variable_name="quantity", value_name="y")
out(f"\nhistory rows: new {new.height:,}, version 1 {v1.height:,}")
for name, h in (("version 1", v1), ("new", new)):
    j = h.join(truth, on=[*S.KEYS, "quantity"])
    inside = (c("y") >= c("q10")) & (c("y") <= c("q90"))
    width = j.select((c("q90") - c("q10")).mean()).item()
    loss = np.mean([np.maximum(q * (j["y"] - j[col]).to_numpy(), (q - 1) * (j["y"] - j[col]).to_numpy()).mean() for q, col in ((0.1, "q10"), (0.5, "q50"), (0.9, "q90"))])
    out(f"  {name}: 80% coverage pooled {100 * j.select(inside.mean()).item():.1f}%, mean width {width:.3f}, range score {loss:.4f}")
    for k in ("quantity", "pos", "season"):
        t = j.group_by(k).agg(v=inside.mean()).sort(k)
        out(f"      by {k}: " + ", ".join(f"{a} {100 * b:.1f}" for a, b in t.iter_rows()))
same = new.join(v1, on=["gsis_id", "season", "quantity"], suffix="_v1")
n0 = same.filter(c("quantity").str.ends_with("_n0"))
out(f"  N0 rows unchanged: largest difference {float((n0['mean'] - n0['mean_v1']).abs().max()):.2e} on {n0.height:,}")

rid = uuid.uuid4().hex
path = get_config().zone("outputs") / "player-opportunity" / "next_season" / rid / "history.parquet"
path.parent.mkdir(parents=True, exist_ok=True)
new.with_columns(run_id=pl.lit(rid)).write_parquet(path)
out(f"\nnew next_season history: {path}")
out.save()
