"""Batch C3, I732: does the combine set every rookie's starting codes?

D10 found that a rookie wide receiver's combine height, weight and forty predict his first-season depth of target (F655). Roles-archetypes v2 places every player at every position on eight shared codes: numbers that describe how he is used. This card asks whether the combine predicts a rookie's first-season codes at every position, not just a receiver's depth.

Odds: "55%; +12% of the codes' squared error (80% +3% to +30%)". Holds if 3+ of the 5 position classes gain with intervals above zero.

Pass rule (written before the run): PASS if 3 or more of the 5 classes are clear: the pooled gain's 90% interval above 0, and larger than all 19 shuffled copies. Otherwise FAIL.
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d10_common import LAST, SEED, Out, by_season, c, gain_ci, get_config, raw, walk  # noqa: E402

HERE = Path(__file__).parent
CODES = [f"v{k}" for k in range(2, 8)]
COMBINE = ["ht_in", "wt", "forty", "shuttle", "vertical", "miss"]
CLASSES = [
    ("receivers", ["WR", "TE"], "is_TE", "TE"),
    ("backs", ["RB"], None, None),
    ("line", ["OL", "DL"], "is_DL", "DL"),
    ("linebackers", ["LB"], None, None),
    ("defensive backs", ["CB", "S"], "is_S", "S"),
]


def shuffled_together(df: pl.DataFrame, seed: int) -> pl.DataFrame:
    """Move all six combine columns together among rookies with the same position and season."""
    rng = np.random.default_rng(seed)
    vals = {col: df[col].to_numpy() for col in COMBINE}
    new = {col: vals[col].copy() for col in COMBINE}
    pos, season = df["pos"].to_numpy(), df["season"].to_numpy()
    for p in np.unique(pos):
        for s in np.unique(season):
            idx = np.flatnonzero((pos == p) & (season == s))
            if len(idx) > 1:
                perm = rng.permutation(idx)
                for col in COMBINE:
                    new[col][idx] = vals[col][perm]
    return df.with_columns([pl.Series(col, new[col]) for col in COMBINE])


def main() -> None:
    out = Out("c3_i732_combine_codes")
    f = get_config().zone("outputs") / "roles-archetypes-v2" / "823d8d5969e24935b8f1e6c7d0af6458" / "history.parquet"
    try:
        h = pl.read_parquet(f)
    except Exception as exc:
        out(f"BLOCKED: history file missing or unreadable: {exc}")
        out.save()
        return

    pl_ = pl.scan_parquet(raw("players") / "players.parquet").select("gsis_id", "pfr_id", "rookie_season", "draft_round", "draft_pick").filter(c("rookie_season") <= 2024).collect()
    pl_ = pl_.drop_nulls("gsis_id")
    cb = pl.scan_parquet(raw("combine") / "combine.parquet").filter(c("season") <= 2024).collect()
    cb = cb.with_columns(ht_in=c("ht").str.split("-").list.get(0).cast(pl.Float64, strict=False) * 12 + c("ht").str.split("-").list.get(1).cast(pl.Float64, strict=False))
    cb = cb.drop_nulls("pfr_id").sort("pfr_id", "season").unique("pfr_id", keep="last").select("pfr_id", csn="season", forty="forty", ht_in="ht_in", wt="wt", shuttle="shuttle", vertical="vertical")

    d0 = h.join(pl_, on="gsis_id", how="inner").filter(c("season") == c("rookie_season"))
    d0 = d0.join(cb, on="pfr_id", how="left").filter(c("csn").is_null() | (c("csn") <= c("season")))
    counts = d0.group_by("pos").agg(rows=pl.len(), have=c("csn").is_not_null().sum()).sort("pos")
    line = ", ".join(f"{r['pos']} {r['rows']} ({r['have']})" for r in counts.iter_rows(named=True))
    out(f"history rookies by pos: {line}")
    expected = "CB 209 (173), DL 192 (155), LB 155 (126), OL 201 (167), QB 47 (42), RB 81 (68), S 78 (64), TE 73 (65), WR 172 (151)"
    if line != expected:
        out("BLOCKED: reproduce counts differ")
        out.save()
        return

    d0 = d0.with_columns(miss=c("csn").is_null().cast(pl.Float64))
    for col in ["ht_in", "wt", "forty", "shuttle", "vertical"]:
        med = d0.group_by("pos").agg(med=c(col).median())
        d0 = d0.join(med, on="pos", how="left").with_columns(c(col).fill_null(c("med"))).drop("med")
    d0 = d0.with_columns(zero=pl.lit(0.0)).sort("gsis_id", "season")

    tests = range(2017, LAST + 1)
    season_rows: list[dict] = []
    no_rows: list[str] = []
    clear_count = 0
    for label, positions, flag, second in CLASSES:
        base = ["zero"] if flag is None else [flag]
        new = base + COMBINE
        dc = d0.filter(c("pos").is_in(positions)).sort("gsis_id", "season")
        if flag:
            dc = dc.with_columns(**{flag: (c("pos") == second).cast(pl.Float64)})
        used, sbs, sns, ys, oks, ids, seasons = [], [], [], [], [], [], []
        for code in CODES:
            pb, pn = walk(dc, code, base, tests), walk(dc, code, new, tests)
            ok = np.isfinite(pb) & np.isfinite(pn)
            if ok.sum() == 0:
                continue
            yy = dc[code].to_numpy()[ok]
            used.append(code)
            sbs.append((yy - pb[ok]) ** 2)
            sns.append((yy - pn[ok]) ** 2)
            ys.append(yy)
            oks.append(ok)
            ids.append(dc["gsis_id"].to_numpy()[ok])
            seasons.append(dc["season"].to_numpy()[ok])
        if not sbs:
            out(f"{label}: no finite walk rows")
            no_rows.append(label)
            continue
        sb, sn = np.concatenate(sbs), np.concatenate(sns)
        g = gain_ci(sb, sn, np.concatenate(ids))
        ps = by_season(sb, sn, np.concatenate(seasons))
        best = float("-inf")
        for i in range(19):
            sh = shuffled_together(dc, SEED + i)
            copy_errs = []
            for code, yy, ok in zip(used, ys, oks):
                q = walk(sh, code, new, tests)
                copy_errs.append((yy - q[ok]) ** 2)
            best = max(best, 100 * (1 - np.concatenate(copy_errs).sum() / sb.sum()))
        clear = g[1] > 0 and g[0] > best
        clear_count += int(clear)
        out(f"{label}: rows {sb.size}, gain {g[0]:+.2f}% (90% {g[1]:+.2f} to {g[2]:+.2f}); best copy {best:+.2f}%; clear {'YES' if clear else 'no'}")
        out("  per season: " + " ".join(f"{s}:{v:+.1f}" for s, v in sorted(ps.items())))
        season_rows += [{"class": label, "season": s, "gain": v} for s, v in sorted(ps.items())]

    pl.DataFrame(season_rows, schema=["class", "season", "gain"]).write_csv(HERE / "c3_i732_combine_codes_seasons.csv")
    if len(no_rows) >= 3:
        out(f"BLOCKED: no finite walk rows in {', '.join(no_rows)}")
        out.save()
        return
    out(f"clear classes: {clear_count} of 5")
    out(f"PASS RULE (3 or more of 5 classes clear): {'YES' if clear_count >= 3 else 'no'} ({clear_count} of 5)")
    out.save()


if __name__ == "__main__":
    main()
