# ruff: noqa: E501, I001
"""D13 Sonnet A, I940: college share of team yards beside the draft pick, a rookie's first-season opportunities.
Bets: D13_sonnet_a_bets.md. Run from pcf/: PCF_DATA_DIR=<main pcf/data> PYTHONPATH=src python projects/retro/batches/d13_sonnet_a_i940.py"""

import json
import re
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d13_sonnet_a_common import COPIES, LAST, SEED, Out, boot_ci, c, pct, table  # noqa: E402

out = Out("d13_sonnet_a_i940")
RAW = Path("data/raw/cfbd")
SUFFIX = re.compile(r"\b(jr|sr|ii|iii|iv|v)\b")


def norm(s: str) -> str:
    s = s.lower().replace("'", "").replace(".", "")
    s = re.sub(r"[^a-z ]", " ", s)
    s = SUFFIX.sub("", s)
    return " ".join(s.split())


def school(s: str | None) -> str:
    if not s:
        return ""
    s = s.lower().replace("&", "and").replace(".", "").replace("st ", "state ").replace("univ of ", "").replace("-", " ")
    s = re.sub(r"\bst$", "state", s)
    return re.sub(r"[^a-z ]", "", s).replace("miami fl", "miami").replace("miami oh", "miami oh").strip()


# ------------------------------------------------------------------ college side
def college() -> pl.DataFrame:
    rows, tot = [], []
    for y in range(2014, 2024):
        for cat in ("receiving", "rushing"):
            for r in json.load(open(RAW / f"player_{cat}_{y}.json")):
                if r["statType"] in ("YDS", "REC", "CAR", "TD"):
                    rows.append({"year": y, "pid": r["playerId"], "name": r["player"], "team": r["team"], "pos": r["position"], "k": f"{cat}_{r['statType']}", "v": float(r["stat"])})
        for r in json.load(open(RAW / f"team_{y}.json")):
            if r["statName"] == "totalYards":
                tot.append({"year": y, "team": r["team"], "team_yds": float(r["statValue"])})
    p = pl.DataFrame(rows).pivot(on="k", index=["year", "pid", "name", "team", "pos"], values="v", aggregate_function="sum").fill_null(0)
    for k in ("receiving_YDS", "rushing_YDS", "receiving_REC", "rushing_CAR"):
        if k not in p.columns:
            p = p.with_columns(pl.lit(0.0).alias(k))
    p = p.join(pl.DataFrame(tot), on=["year", "team"], how="left")
    p = p.with_columns(share=(c("receiving_YDS") + c("rushing_YDS")) / c("team_yds"), nm=c("name").map_elements(norm, return_dtype=pl.String), sch=c("team").map_elements(school, return_dtype=pl.String))
    prev = p.select("pid", year=c("year") + 1, share_prev=c("share"))
    return p.join(prev, on=["pid", "year"], how="left")


# ------------------------------------------------------------------ NFL side
def rookies() -> pl.DataFrame:
    pg = table("player_game", ("roster", "snaps", "stats"), range(2016, LAST + 1))
    pg = pg.filter(c("week") <= 18)
    first = pg.filter((c("rookie_year") == c("season")) & c("draft_number").is_not_null() & c("position").is_in(["RB", "WR", "TE"]))
    games = pg.group_by("team", "season").agg(tg=c("week").n_unique())
    r = (first.group_by("gsis_id", "season", "team").agg(
        full_name=c("full_name").first(), college=c("college").first(), pick=c("draft_number").first(), position=c("position").first(),
        opps=(c("targets").fill_null(0) + c("carries").fill_null(0)).sum(), targets=c("targets").fill_null(0).sum(), n=pl.len())
        .sort("n", descending=True).unique(["gsis_id", "season"], keep="first")
        .join(games, on=["team", "season"], how="left"))
    return r.with_columns(y=c("opps") / c("tg"), tshare_proxy=c("targets") / c("tg"), nm=c("full_name").map_elements(norm, return_dtype=pl.String), sch=c("college").map_elements(school, return_dtype=pl.String), rnd=((c("pick") - 1) // 32 + 1).clip(upper_bound=7))


def join(r: pl.DataFrame, col: pl.DataFrame) -> pl.DataFrame:
    cand = r.with_columns(year=c("season") - 1).join(col.select("year", "nm", "pid", "sch_c" if False else pl.col("sch").alias("sch_c"), "share", "share_prev"), on=["year", "nm"], how="left")
    cand = cand.with_columns(agree=(c("sch") == c("sch_c")) | c("sch_c").is_null())
    cand = cand.sort("gsis_id", "season", "pid")
    cand = cand.with_columns(same=(c("sch") == c("sch_c")).fill_null(False)).sort("same", descending=True).unique(["gsis_id", "season"], keep="first", maintain_order=True)
    return cand


def design(d: pl.DataFrame, extra: list[str]) -> np.ndarray:
    lp = np.log(d["pick"].to_numpy().astype(float))
    cols = [np.ones(len(d)), lp, d["pick"].to_numpy() / 100.0]
    for pos in ("RB", "WR"):  # TE is the reference
        m = (d["position"].to_numpy() == pos).astype(float)
        cols += [m, m * lp]
    for e in extra:
        cols.append(d[e].to_numpy().astype(float))
    return np.column_stack(cols)


def walk(d: pl.DataFrame, extra: list[str]):
    """Walk-forward by class 2019-2024: squared errors of baseline and with `extra`, plus the class."""
    se0, se1, cls = [], [], []
    for cl in range(2019, LAST + 1):
        tr, te = d.filter(c("season") < cl), d.filter(c("season") == cl)
        if te.height == 0:
            continue
        for ex, store in (([], se0), (extra, se1)):
            b, *_ = np.linalg.lstsq(design(tr, ex), tr["y"].to_numpy(), rcond=None)
            store.append((te["y"].to_numpy() - design(te, ex) @ b) ** 2)
        cls.append(np.full(te.height, cl))
    return np.concatenate(se0), np.concatenate(se1), np.concatenate(cls)


def shuffled(d: pl.DataFrame, seed: int) -> pl.DataFrame:
    rng = np.random.default_rng(seed)
    keys = (d["position"].cast(pl.String) + "_" + d["rnd"].cast(pl.String)).to_numpy()
    idx = np.arange(d.height)
    new = idx.copy()
    for k in np.unique(keys):
        m = np.flatnonzero(keys == k)
        new[m] = rng.permutation(m)
    return d.with_columns(share=pl.Series(d["share"].to_numpy()[new]), dshare=pl.Series(d["dshare"].to_numpy()[new]))


def main() -> None:
    col, r = college(), rookies()
    out(f"CFBD player-seasons {col.height:,}; NFL rookies (drafted RB/WR/TE, first season on a roster) {r.height}")
    j = join(r, col)
    j = j.with_columns(matched=c("share").is_not_null())
    tab = j.group_by("position").agg(n=pl.len(), matched=c("matched").sum(), school_ok=(c("same") & c("matched")).sum()).sort("position")
    out("Match rate by position:\n" + str(tab))
    byr = j.group_by("rnd").agg(n=pl.len(), matched=c("matched").mean()).sort("rnd")
    out("Match rate by round:\n" + str(byr))
    rate = j["matched"].mean()
    out(f"Overall match {rate:.1%}; with the school also agreeing {(j['same'] & j['matched']).mean():.1%}")
    unm = j.filter(~c("matched")).select("season", "full_name", "college", "pick", "position").sort("pick").head(25)
    out("First unmatched by pick (FCS, name differences, or no college stat):\n" + str(unm))
    d = j.filter(c("matched") & (c("same") | (c("sch") == ""))).with_columns(dshare=(c("share") - c("share_prev")).fill_null(0.0))
    # allow a school mismatch only when unique name+year (transfers); the strict set is the main one
    d2 = j.filter(c("matched")).with_columns(dshare=(c("share") - c("share_prev")).fill_null(0.0))
    out(f"Strict (school agrees) rows {d.height}; name+year only rows {d2.height}")
    d = d2 if d.height < 0.7 * d2.height else d
    d = d.filter(c("share").is_finite() & c("y").is_not_null()).sort("season", "gsis_id")
    out(f"Rows used {d.height} (classes {d['season'].min()}-{d['season'].max()}); mean y {d['y'].mean():.3f} opps/team game")
    eligible = j.filter(c("position").is_in(["RB", "WR", "TE"]) & (c("pick") <= 224)).height
    out(f"Rows used / all drafted RB-WR-TE rookies on a roster: {d.height / eligible:.1%}")

    base, new, cls = walk(d, ["share", "dshare"])
    g, lo, hi = boot_ci(new, base)
    out(f"\nMAIN walk-forward (classes 2019-2024, {len(base)} rookies): squared-error gain {pct(g)} (90% {pct(lo)} to {pct(hi)})")
    per = {int(k): 100 * (1 - new[cls == k].sum() / base[cls == k].sum()) for k in np.unique(cls)}
    out("By class:", ", ".join(f"{k} {v:+.1f}%" for k, v in per.items()), f"| positive in {sum(v > 0 for v in per.values())} of {len(per)}")
    out.season("main", per)
    cop = []
    for k in range(1, COPIES + 1):
        b0, n1, _ = walk(shuffled(d, SEED + k), ["share", "dshare"])
        cop.append(1 - n1.sum() / b0.sum())
    cmax = max(cop)
    out(f"19 copies (college columns shuffled within position and round): max {pct(cmax)}, mean {pct(float(np.mean(cop)))}")
    for nm, ex in (("share only", ["share"]), ("share change only", ["dshare"])):
        b0, n1, _ = walk(d, ex)
        out(f"  {nm}: {pct(1 - n1.sum() / b0.sum())}")
    f1 = d.filter(c("rnd") == 1)
    if f1.height > 30:
        b0, n1, _ = walk(f1, ["share", "dshare"])
        out(f"First round only ({f1.height} rookies; reported, not the rule): {pct(1 - n1.sum() / b0.sum())} on {len(b0)} test rookies")
    alt = d2.filter(c("share").is_finite() & c("y").is_not_null()).sort("season", "gsis_id")
    if alt.height != d.height:
        b0, n1, _ = walk(alt, ["share", "dshare"])
        ga, loa, hia = boot_ci(n1, b0)
        out(f"Name + year only join ({alt.height} rows, school may differ: transfers, alias gaps): {pct(ga)} (90% {pct(loa)} to {pct(hia)})")
    verdict = g >= 0.01 and lo > 0 and g > cmax
    out(f"PASS RULE (>= +1.0%, interval above zero, above best copy): {'YES' if verdict else 'NO'}")

    # planted effect (+1.0 opps per team game per sd of share) on the real rows, pooled fit
    z = (d["share"] - d["share"].mean()) / d["share"].std()
    def coef(dd: pl.DataFrame, y: np.ndarray, ex: list[str]) -> float:
        X = design(dd, ex)
        b, *_ = np.linalg.lstsq(X, y, rcond=None)
        return float(b[-len(ex)])
    zz = d.with_columns(zs=z)
    y0 = d["y"].to_numpy()
    c0 = coef(zz, y0, ["zs"])
    c1 = coef(zz, y0 + 1.0 * z.to_numpy(), ["zs"])
    rng = np.random.default_rng(SEED)
    boots = []
    for _ in range(500):
        ii = rng.integers(0, d.height, d.height)
        boots.append(coef(zz[ii], (y0 + z.to_numpy())[ii], ["zs"]) - coef(zz[ii], y0[ii], ["zs"]))
    out(f"Planted +1.0 per sd: real slope {c0:+.3f}; with plant {c1:+.3f}; recovered {c1 - c0:+.3f} (90% {np.quantile(boots, .05):+.2f} to {np.quantile(boots, .95):+.2f}); window 0.67 to 1.33")
    # planted walk-forward gain, to show what a planted size looks like on the rule's scale
    dp = d.with_columns(y=pl.Series(y0 + z.to_numpy()))
    b0, n1, _ = walk(dp, ["share", "dshare"])
    out(f"Walk-forward gain with the plant in: {pct(1 - n1.sum() / b0.sum())} (what +1.0/sd would read on the rule's scale)")
    out(f"Real slope per sd of share (opps per team game, pick prior held): {c0:+.3f}")
    out.save()


if __name__ == "__main__":
    main()
