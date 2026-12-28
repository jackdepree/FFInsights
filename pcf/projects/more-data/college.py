# ruff: noqa: E501, E731, B007, B023, B026, B905, SIM905  (exploration scripts)
"""College data: who keeps a stat after a move (I1591) and college beside the pick (I1592).

By RULES_C.md. Run from pcf/: python projects/more-data/college.py plant1|open1|plant2|open2
"""

import json
import os
import re
import sys
from pathlib import Path

import numpy as np
import polars as pl

c = pl.col
DATA = Path(os.environ["PCF_DATA_DIR"])
RAW = DATA / "raw" / "nflverse"
CFBD = Path("data/raw/cfbd")
EXPLORE = Path(__file__).parent / "explore"
YEARS = range(2010, 2025)
POWER = ["ACC", "Big 12", "Big Ten", "Pac-12", "SEC"]
GROUP = {
    "QB": "QB",
    "RB": "RB",
    "FB": "RB",
    "WR": "WR",
    "TE": "TE",
    "DE": "DL",
    "DT": "DL",
    "DL": "DL",
    "NT": "DL",
    "EDGE": "DL",
    "LB": "LB",
    "ILB": "LB",
    "OLB": "LB",
    "MLB": "LB",
    "CB": "DB",
    "S": "DB",
    "DB": "DB",
    "SAF": "DB",
    "FS": "DB",
    "SS": "DB",
}
# base counts, the same names in college and NFL
COUNTS = [
    "att",
    "cmp",
    "pyd",
    "ptd",
    "pint",
    "car",
    "ryd",
    "rtd",
    "rec",
    "recyd",
    "rectd",
    "tot",
    "solo",
    "tfl",
    "sk",
    "pd",
    "intc",
    "hur",
]
CFBD_NAMES = {
    ("passing", "ATT"): "att",
    ("passing", "COMPLETIONS"): "cmp",
    ("passing", "YDS"): "pyd",
    ("passing", "TD"): "ptd",
    ("passing", "INT"): "pint",
    ("rushing", "CAR"): "car",
    ("rushing", "YDS"): "ryd",
    ("rushing", "TD"): "rtd",
    ("receiving", "REC"): "rec",
    ("receiving", "YDS"): "recyd",
    ("receiving", "TD"): "rectd",
    ("defensive", "TOT"): "tot",
    ("defensive", "SOLO"): "solo",
    ("defensive", "TFL"): "tfl",
    ("defensive", "SACKS"): "sk",
    ("defensive", "PD"): "pd",
    ("defensive", "QB HUR"): "hur",
    ("interceptions", "INT"): "intc",
}
NFL_NAMES = {
    "att": "attempts",
    "cmp": "completions",
    "pyd": "passing_yards",
    "ptd": "passing_tds",
    "pint": "passing_interceptions",
    "car": "carries",
    "ryd": "rushing_yards",
    "rtd": "rushing_tds",
    "rec": "receptions",
    "recyd": "receiving_yards",
    "rectd": "receiving_tds",
    "solo": "def_tackles_solo",
    "tfl": "def_tackles_for_loss",
    "sk": "def_sacks",
    "pd": "def_pass_defended",
    "intc": "def_interceptions",
    "hur": "def_qb_hits",
}
MIN = {"att": 100, "car": 50, "rec": 20, "tot": 20}
# stat: (numerator, denominator count, or None for a share of the team's total, minimum on)
STATS = {
    "pass_share": ("att", None, "att"), "completion_pct": ("cmp", "att", "att"), "pass_yards_att": ("pyd", "att", "att"),
    "pass_td_rate": ("ptd", "att", "att"), "int_rate": ("pint", "att", "att"), "carry_share": ("car", None, "car"),
    "yards_carry": ("ryd", "car", "car"), "rush_td_rate": ("rtd", "car", "car"), "catch_share": ("rec", None, "rec"),
    "rec_yard_share": ("recyd", None, "rec"), "yards_catch": ("recyd", "rec", "rec"), "rec_td_rate": ("rectd", "rec", "rec"),
    "tackle_share": ("tot", None, "tot"), "solo_frac": ("solo", "tot", "tot"), "tfl_share": ("tfl", None, "tot"),
    "sack_share": ("sk", None, "tot"), "pd_share": ("pd", None, "tot"), "int_share": ("intc", None, "tot"),
    "hurry_share": ("hur", None, "tot"),
}  # fmt: skip


def shares(d: pl.DataFrame) -> pl.DataFrame:
    """Every stat as a column, null where the player is under its minimum."""
    total = [c(k).sum().over("season", "team").alias(f"t_{k}") for k in COUNTS]
    d = d.with_columns(total)
    out = []
    for name, (num, den, need) in STATS.items():
        below = c(den) if den else c(f"t_{num}")
        out.append(pl.when((c(need) >= MIN[need]) & (below > 0)).then(c(num) / below).alias(name))
    return d.with_columns(out)


def college() -> pl.DataFrame:
    rows, teams = [], []
    for y in YEARS:
        for cat in ("passing", "rushing", "receiving", "defensive", "interceptions"):
            for r in json.loads((CFBD / f"player_{cat}_{y}.json").read_text(encoding="utf-8")):
                k = CFBD_NAMES.get((cat, r["statType"]))
                if k and int(r["playerId"]) > 0:
                    rows.append(
                        (
                            y,
                            str(r["playerId"]),
                            r["player"],
                            r["team"],
                            r["position"],
                            k,
                            float(r["stat"]),
                        )
                    )
        t = json.loads((CFBD / f"team_{y}.json").read_text(encoding="utf-8"))
        teams += list({(y, r["team"], r["conference"]) for r in t})
    long = pl.DataFrame(
        rows, schema=["season", "pid", "name", "team", "pos", "k", "v"], orient="row"
    )
    d = long.pivot(
        on="k", index=["season", "pid", "name", "team", "pos"], values="v", aggregate_function="sum"
    )
    d = d.with_columns(
        [c(k).fill_null(0.0) if k in d.columns else pl.lit(0.0).alias(k) for k in COUNTS]
    )
    d = shares(d).with_columns(
        group=c("pos").replace_strict(GROUP, default="other", return_dtype=pl.String)
    )
    conf = pl.DataFrame(teams, schema=["season", "team", "conference"], orient="row").unique(
        ["season", "team"]
    )
    d = d.join(conf, on=["season", "team"], how="left")
    return d.with_columns(
        fbs=c("conference").is_not_null(),
        power=c("conference").is_in(POWER) | (c("team") == "Notre Dame"),
    )


def nfl() -> pl.DataFrame:
    frames = []
    cols = [
        "player_id",
        "position_group",
        "season",
        "week",
        "season_type",
        "team",
        "def_tackles_with_assist",
        *NFL_NAMES.values(),
    ]
    for y in YEARS:
        d = pl.read_parquet(
            next((RAW / "player_stats" / f"season={y}").glob("*.parquet")), columns=cols
        )
        frames.append(d.filter(c("season_type") == "REG"))
    d = pl.concat(frames, how="vertical_relaxed").with_columns(
        [c(v).fill_null(0).cast(pl.Float64) for v in NFL_NAMES.values()]
    )
    d = d.with_columns(tot=c("def_tackles_solo") + c("def_tackles_with_assist").fill_null(0))
    agg = [c(v).sum().alias(k) for k, v in NFL_NAMES.items()] + [c("tot").sum()]
    # one row per player-team-season, so shares are of the right team's total
    d = d.group_by("player_id", "season", "team").agg(
        *agg, group=c("position_group").first(), games=c("week").n_unique()
    )
    d = shares(d)
    main = d.sort("games", "team", descending=[True, False]).unique(
        ["player_id", "season"], keep="first", maintain_order=True
    )
    return main.rename({"player_id": "pid"}).with_columns(fbs=True, power=True)


def pairs(d: pl.DataFrame, stat: str, level: bool, same_level: bool = False) -> pl.DataFrame:
    """Consecutive seasons, each value scored within season, level and position."""
    cell = ["season", "group"] + (["power"] if level else [])
    q = d.filter(c(stat).is_not_null() & c("fbs") & c("group").is_not_null())
    q = q.with_columns(
        n=pl.len().over(cell), z=(c(stat) - c(stat).mean().over(cell)) / c(stat).std().over(cell)
    )
    q = q.filter((c("n") >= 3) & c("z").is_finite()).select("pid", "season", "team", "power", "z")
    nxt = q.select("pid", season=c("season") - 1, team2=c("team"), power2=c("power"), z2=c("z"))
    j = q.join(nxt, on=["pid", "season"]).with_columns(mover=c("team") != c("team2"))
    if same_level:
        j = j.filter(c("power") == c("power2"))
    return j.sort("pid", "season")


def link(z: np.ndarray, z2: np.ndarray) -> float:
    return float(np.corrcoef(z, z2)[0, 1]) if len(z) > 2 else float("nan")


def ranks(x: np.ndarray) -> np.ndarray:
    return np.argsort(np.argsort(x, axis=-1), axis=-1).astype(float)


def rank_link(a: np.ndarray, b: np.ndarray) -> float:
    return link(ranks(a), ranks(b))


def critical(k: int, sims: int = 20000, seed: int = 4) -> float:
    """One-sided 5% line of the rank link between k unrelated values."""
    rng = np.random.default_rng(seed)
    r = ranks(rng.random((sims, k))) - (k - 1) / 2
    base = np.arange(k) - (k - 1) / 2
    return float(np.quantile(r @ base / (base @ base), 0.95))


def plant1() -> dict:
    """Counts only: how often a true rank link of +0.5 would clear the line."""
    leagues = {"college": (college(), True), "nfl": (nfl(), False)}
    counts = {}
    for stat in STATS:
        row = {}
        for name, (d, level) in leagues.items():
            j = pairs(d, stat, level)
            row[name] = {"movers": int(j["mover"].sum()), "stayers": int((~j["mover"]).sum())}
        counts[stat] = row
    used = [s for s, r in counts.items() if min(r["college"]["movers"], r["nfl"]["movers"]) >= 30]
    k = len(used)
    rho = 2 * np.sin(np.pi * 0.5 / 6)
    se = {
        n: np.sqrt([1 / counts[s][n]["movers"] + 0.49 / counts[s][n]["stayers"] for s in used])
        / 0.4
        for n in leagues
    }  # kept share about 0.7, stayers' link about 0.4, both assumed
    rng = np.random.default_rng(5)
    line, found, null = critical(k), 0, 0
    sims = 4000
    for _ in range(sims):
        u = rng.standard_normal(k)
        for planted in (True, False):
            v = (
                (rho * u + np.sqrt(1 - rho**2) * rng.standard_normal(k))
                if planted
                else rng.standard_normal(k)
            )
            a = np.clip(0.7 + 0.2 * u + se["college"] * rng.standard_normal(k), 0, 1.2)
            b = np.clip(0.7 + 0.2 * v + se["nfl"] * rng.standard_normal(k), 0, 1.2)
            hit = rank_link(a, b) > line
            found, null = found + (hit and planted), null + (hit and not planted)
    return {
        "counts": counts,
        "used": used,
        "line": line,
        "found": found / sims,
        "nothing_planted": null / sims,
    }


def boot_link(j: pl.DataFrame, rng, b: int = 2000) -> tuple[list[float], np.ndarray]:
    """Movers' and stayers' links and the kept share, with b resamples of pairs."""
    out, draws = [], []
    for mover in (True, False):
        s = j.filter(c("mover") == mover)
        z, z2 = s["z"].to_numpy(), s["z2"].to_numpy()
        out.append(link(z, z2))
        idx = rng.integers(0, len(z), (b, len(z)))
        x, y = z[idx], z2[idx]
        x, y = x - x.mean(1, keepdims=True), y - y.mean(1, keepdims=True)
        draws.append((x * y).sum(1) / np.sqrt((x * x).sum(1) * (y * y).sum(1)))
    kept = np.clip(draws[0] / draws[1], 0, 1.2)
    return out + [float(np.clip(out[0] / out[1], 0, 1.2))], kept


def open1() -> dict:
    plan = json.loads((EXPLORE / "college_plant1.json").read_text())
    leagues = {"college": (college(), True), "nfl": (nfl(), False)}
    rng = np.random.default_rng(6)
    stats = {}
    for stat in plan["used"]:
        row = {}
        for name, (d, level) in leagues.items():
            j = pairs(d, stat, level)
            (rm, rs, kept), draws = boot_link(j, rng)
            lo, hi = np.quantile(draws, [0.05, 0.95])
            row[name] = {
                "movers": int(j["mover"].sum()), "movers_link": rm, "stayers_link": rs,
                "kept": kept, "lo": float(lo), "hi": float(hi),
            }  # fmt: skip
        same = pairs(leagues["college"][0], stat, True, same_level=True)
        row["college_same_level"] = {
            "movers": int(same["mover"].sum()),
            "movers_link": link(*(same.filter(c("mover"))[k].to_numpy() for k in ("z", "z2"))),
        }
        stats[stat] = row
    ok = [
        s
        for s, r in stats.items()
        if min(r["college"]["stayers_link"], r["nfl"]["stayers_link"]) >= 0.15
    ]
    take = lambda name, key, names: np.array([stats[s][name][key] for s in names])
    out = {"stats": stats, "compared": ok}
    if plan["found"] >= 0.6:
        out["rank_link_kept"] = rank_link(take("college", "kept", ok), take("nfl", "kept", ok))
        out["line"] = critical(len(ok))
    out["secondary_rank_link_movers"] = rank_link(
        take("college", "movers_link", ok), take("nfl", "movers_link", ok)
    )
    return out


# ---------------------------------------------------------------- I1592

SUFFIX = re.compile(r"\b(jr|sr|ii|iii|iv|v)\b")
VOE_RUN, WAR_RUN = "5d26b18289d74b24b9430fca2c84cdad", "2793e2786d7645f1a76142f18ca3629c"
INDEX = {
    "QB": [("pass_yards_att", 1), ("td_int", 1)], "RB": [("carry_share", 1), ("catch_share", 1)],
    "WR": [("rec_yard_share", 1), ("yards_catch", 1)], "TE": [("rec_yard_share", 1), ("yards_catch", 1)],
    "DL": [("tfl_share", 1), ("sack_share", 1)], "LB": [("tfl_share", 1), ("sack_share", 1)],
    "DB": [("pd_share", 1), ("int_share", 1)],
}  # fmt: skip
GROUPS = list(INDEX)


def norm(s: str) -> str:
    s = re.sub(r"[^a-z ]", " ", (s or "").lower().replace("'", "").replace(".", ""))
    return " ".join(SUFFIX.sub("", s).split())


def school(s: str) -> str:
    s = (s or "").lower().replace("&", "and").replace(".", "").replace("-", " ")
    s = (
        re.sub(r"\bst\b$", "state", s).replace("(fl)", "").replace("col", "college")
        if s.endswith(" col")
        else re.sub(r"\bst\b$", "state", s)
    )
    return " ".join(re.sub(r"[^a-z ]", "", s).split()).replace("miami fl", "miami")


def rookies() -> pl.DataFrame:
    """Drafted skill and defensive players, their college index and first-season values."""
    path = next((RAW / "draft_picks").rglob("*.parquet"))
    picks = pl.read_parquet(
        path,
        columns=[
            "season",
            "pick",
            "gsis_id",
            "pfr_player_id",
            "pfr_player_name",
            "college",
            "category",
        ],
    )
    picks = picks.filter(c("season").is_between(2016, 2024) & c("category").is_in(GROUPS)).rename(
        {"category": "group"}
    )
    picks = picks.with_columns(
        nm=c("pfr_player_name").map_elements(norm, return_dtype=pl.String),
        sch=c("college").map_elements(school, return_dtype=pl.String),
        rid=pl.concat_str(c("season"), c("pick"), separator="-"),
    )
    # raw counts, without the minimums: a rookie's last college season whatever its size
    col = college()
    stats = []
    for name, (num, den, _) in STATS.items():
        below = c(den) if den else c(f"t_{num}")
        stats.append(pl.when(below > 0).then(c(num) / below).alias(name))
    col = col.with_columns(stats).with_columns(
        td_int=pl.when(c("att") > 0).then((c("ptd") - c("pint")) / c("att")),
        nm=c("name").map_elements(norm, return_dtype=pl.String),
        sch=c("team").map_elements(school, return_dtype=pl.String),
    )
    feats = sorted({f for v in INDEX.values() for f, _ in v})
    cand = picks.join(
        col.select(season=c("season") + 1, nm="nm", csch="sch", pid="pid", *[c(f) for f in feats]),
        on=["season", "nm"], how="left",
    )  # fmt: skip
    cand = cand.with_columns(
        same=(c("sch") == c("csch")).fill_null(False), names=c("pid").n_unique().over("rid")
    )
    cand = cand.filter(c("pid").is_null() | c("same") | (c("names") == 1)).sort(
        "rid", "same", "pid", descending=[False, True, False]
    )
    best = cand.unique("rid", keep="first", maintain_order=True)
    d = picks.join(best.select("rid", "pid", "same", *feats), on="rid", how="left")
    z = []
    for f in feats:
        z.append(
            (
                (c(f) - c(f).mean().over("season", "group")) / c(f).std().over("season", "group")
            ).alias(f"z_{f}")
        )
    d = d.with_columns(z)
    parts = {g: pl.mean_horizontal([c(f"z_{f}") * s for f, s in v]) for g, v in INDEX.items()}
    index = pl.when(c("group") == GROUPS[0]).then(parts[GROUPS[0]])
    for g in GROUPS[1:]:
        index = index.when(c("group") == g).then(parts[g])
    d = d.with_columns(index=index.fill_nan(None).fill_null(0.0))
    voe = pl.read_parquet(DATA / "outputs" / "voe" / VOE_RUN / "history.parquet").filter(
        c("shipped")
    )
    voe = voe.group_by("gsis_id", "season").agg(voe=(c("points") * c("chances")).sum())
    war = pl.read_parquet(DATA / "outputs" / "war" / WAR_RUN / "history.parquet")
    war = war.group_by("gsis_id", "season").agg(war=c("season_points").sum())
    d = d.join(voe, on=["gsis_id", "season"], how="left").join(
        war, on=["gsis_id", "season"], how="left"
    )
    return d.with_columns(
        c("voe").fill_null(0.0).fill_nan(0.0), c("war").fill_null(0.0).fill_nan(0.0)
    ).sort("season", "pick")


def design(d: pl.DataFrame) -> np.ndarray:
    lp, pick = np.log(d["pick"].to_numpy().astype(float)), d["pick"].to_numpy() / 100
    cols = [lp, pick]
    for g in GROUPS:
        m = (d["group"] == g).to_numpy().astype(float)
        cols += [m, m * lp]
    return np.column_stack(cols)


def walk(x: np.ndarray, extra: np.ndarray, y: np.ndarray, season: np.ndarray, first: int):
    """Squared errors on classes with at least 2 earlier ones, with and without the extra column."""
    base, alt = np.full(len(y), np.nan), np.full(len(y), np.nan)
    for year in range(first + 2, 2025):
        tr, te = (season < year) & (season >= first), season == year
        for store, m in ((base, x), (alt, np.column_stack([x, extra]))):
            b = np.linalg.lstsq(m[tr], y[tr], rcond=None)[0]
            store[te] = (y[te] - m[te] @ b) ** 2
    keep = ~np.isnan(base)
    return base[keep], alt[keep], keep


def interval(base, alt, counts) -> tuple[float, float, float]:
    g = 100 * (1 - (counts @ alt) / (counts @ base))
    return 100 * (1 - alt.sum() / base.sum()), *(float(q) for q in np.quantile(g, [0.05, 0.95]))


def resamples(n: int, b: int, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).multinomial(n, np.full(n, 1 / n), size=b)


OUTCOMES = {"voe": 2016, "war": 2017}


def arrays(d: pl.DataFrame, outcome: str):
    s = d.filter(c("season") >= OUTCOMES[outcome])
    return (
        design(s),
        s["index"].to_numpy(),
        s[outcome].to_numpy(),
        s["season"].to_numpy(),
        s["group"].to_numpy(),
    )


def plant2(sims: int = 200) -> dict:
    d = rookies()
    matched = d["pid"].is_not_null()
    out = {
        "rookies": d.height, "matched": float(matched.mean()), "school_agrees": float(d["same"].fill_null(False).mean()),
        "matched_by_group": dict(d.group_by("group").agg(c("pid").is_not_null().mean()).sort("group").iter_rows()),
    }  # fmt: skip
    for outcome, first in OUTCOMES.items():
        x, idx, y, season, _ = arrays(d, outcome)
        resid = lambda v: v - x @ np.linalg.lstsq(x, v, rcond=None)[0]
        z, res, fit = resid(idx), resid(y), y - resid(y)
        n = int(walk(x, idx, y, season, first)[2].sum())
        counts = resamples(n, 400, 7)
        rng = np.random.default_rng(8)
        row = {"tested": n}
        for size in (0.0, 0.2, 1.0, 3.0, 10.0):
            share = size / 100
            g = np.sqrt(share / (1 - share) * np.mean(res**2) / np.mean(z**2))
            found = 0
            for _ in range(sims):
                fake = fit + g * z + rng.permutation(res)
                base, alt, _ = walk(x, idx, fake, season, first)
                found += interval(base, alt, counts)[1] > 0
            row[str(size)] = found / sims
        out[outcome] = row
    return out


def open2(outcomes: list[str]) -> dict:
    d = rookies()
    out = {}
    for outcome in outcomes:
        x, idx, y, season, group = arrays(d, outcome)
        base, alt, keep = walk(x, idx, y, season, OUTCOMES[outcome])
        est, lo, hi = interval(base, alt, resamples(len(base), 2000, 9))
        by = lambda key: {
            str(k): float(100 * (1 - alt[key == k].sum() / base[key == k].sum()))
            for k in np.unique(key)
        }
        out[outcome] = {
            "gain": est,
            "lo": lo,
            "hi": hi,
            "n": len(base),
            "by_group": by(group[keep]),
            "by_class": by(season[keep]),
        }
    return out


def main() -> None:
    mode = sys.argv[1]
    if mode == "open2":
        out = open2(sys.argv[2:])
    else:
        out = {"plant1": plant1, "open1": open1, "plant2": plant2}[mode]()
    EXPLORE.mkdir(exist_ok=True)
    (EXPLORE / f"college_{mode}.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
