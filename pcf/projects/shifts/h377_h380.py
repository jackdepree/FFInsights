# ruff: noqa: E501
"""H377 to H380 by H377_H380_RULES.md, on the kit's on/off fit. Planted checks first: a deciding
number whose planted size is found under 60% of the time is not opened.

    PCF_DATA_DIR=<data> PYTHONPATH=src python -X utf8 projects/shifts/h377_h380.py tables|run NAME

`tables` saves the two tables this needs (the plays with four more columns; the men with `cover` and
`anchor` labels). `run` takes h377a, h377b, h378, h379, h380a or h380b and writes its numbers to
h377_h380/<NAME>.json."""

import hashlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.validation import on_off
from pcf.validation.kit import need

c = pl.col
HERE = Path(__file__).resolve().parent
OUT = HERE / "h377_h380"
BASE_PLAYS = "outputs/autopilot/tables/plays/9524a1ae5f273a34/table.parquet"
BASE_MEN = "outputs/autopilot/tables/men/3edeb429baf24816/table.parquet"
SEASONS = list(range(2017, 2025))  # a label needs the season before
PLANTS, COPIES = 40, 19
CREDITS = [
    "sack_player_id",
    "half_sack_1_player_id",
    "half_sack_2_player_id",
    "qb_hit_1_player_id",
    "qb_hit_2_player_id",
]


def root() -> Path:
    return get_config().zone("outputs").parent


def _save(name: str, d: pl.DataFrame) -> str:
    buf = io.BytesIO()
    d.write_parquet(buf)
    digest = hashlib.sha1(buf.getvalue()).hexdigest()[:16]
    folder = root() / "outputs" / "shifts" / name / digest
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "table.parquet").write_bytes(buf.getvalue())
    return f"outputs/shifts/{name}/{digest}/table.parquet"


def tables() -> None:
    plays = pl.read_parquet(root() / BASE_PLAYS)
    raw = get_config().zone("raw") / "nflverse" / "pbp"
    extra = pl.concat(
        [
            pl.read_parquet(
                sorted((raw / f"season={y}").glob("*.parquet"))[0],
                columns=[
                    "season",
                    "game_id",
                    "play_id",
                    "qb_scramble",
                    "yards_gained",
                    "complete_pass",
                    *CREDITS,
                ],
            )
            for y in range(2016, 2025)
        ],
        how="vertical_relaxed",
    ).with_columns(c("season", "play_id").cast(pl.Int64))
    d = plays.join(extra, on=["season", "game_id", "play_id"], how="left", maintain_order="left")
    mq = (
        d.filter(c("dropback") == 1)
        .select(
            q=((c("press") == 1) & (c("ttt") <= 2.5)).fill_null(False).mean(),
            late=((c("press") == 1) & (c("ttt") >= 3.5)).fill_null(False).mean(),
        )
        .row(0)
    )
    quick = ((c("press") == 1) & (c("ttt") <= 2.5)).fill_null(False).cast(pl.Float64) / mq[0]
    late = ((c("press") == 1) & (c("ttt") >= 3.5)).fill_null(False).cast(pl.Float64) / mq[1]
    d = d.with_columns(
        quick_less_late=quick - late,
        late_less_quick=late - quick,
        quick=quick * mq[0],
        late=late * mq[1],
        scramble=c("qb_scramble").fill_null(0).cast(pl.Float64),
        complete=c("complete_pass").fill_null(0).cast(pl.Float64),
    ).with_columns(scr_yds=c("scramble") * c("yards_gained").fill_null(0).cast(pl.Float64))
    plays_path = _save("plays", d.drop("qb_scramble", "yards_gained", "complete_pass"))
    men = pl.read_parquet(root() / BASE_MEN)
    voe = pl.read_parquet(
        root() / "outputs" / "voe" / "1ac8bb36ae324e7fb24a2ab84b54a9e6" / "history.parquet"
    )
    cover = (
        voe.filter(c("job") == "cover")
        .group_by(c("season") + 1, "gsis_id")
        .agg(cover=c("points").sum())
    )
    cover = cover.with_columns(c("season").cast(men["season"].dtype))
    men = men.join(cover, on=["season", "gsis_id"], how="left", maintain_order="left")
    # an anchor: interior, 315 lb or more, top 64 interior men by snaps last season
    rank = c("snaps").rank("ordinal", descending=True).over("season", "group")
    men = men.with_columns(snap_rank=rank).with_columns(
        anchor=pl.when(
            (c("group") == "interior")
            & (c("snap_rank") <= 64)
            & (c("snaps") > 0)
            & (c("weight") >= 315)
        ).then(c("snaps"))
    )
    men_path = _save("men", men.drop("snap_rank"))
    info = {"plays": plays_path, "men": men_path, "mean_quick": mq[0], "mean_late": mq[1]}
    pr = d.filter((c("dropback") == 1) & (c("press") == 1))
    info |= {
        "pressures": pr.height,
        "pressures_no_ttt": pr["ttt"].is_null().sum(),
        "of_them_sacks": pr.filter(c("ttt").is_null() & c("sack_player_id").is_not_null()).height,
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "tables.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(info)


def card(groups: list[str], label: str, outcome: str, middle: float, effect: float, **more) -> dict:
    info = json.loads((OUT / "tables.json").read_text(encoding="utf-8"))
    return {
        "plays": info["plays"], "men": info["men"], "side": "d", "groups": groups,
        "label": {"column": label, "top": 40}, "outcome": outcome, "filter": "pass",
        "hold": ["situation", "offense"], "skip_first": False, "off_share": [0.10, 0.60],
        "odds": {"middle": middle}, "effect": effect, "pass": {"copies": COPIES, "beat": COPIES}, **more,
    }  # fmt: skip


def mean_of(column: str) -> float:
    info = json.loads((OUT / "tables.json").read_text(encoding="utf-8"))
    d = pl.read_parquet(root() / info["plays"]).filter(c("dropback") == 1)
    return float(d[column].mean())


def one_fit(data: on_off.Data, s, ty=None, hy=None) -> tuple[float, float]:
    r = on_off.fit(data, s, ty, hy)
    return r["gain"], (r["hi"] - r["gain"]) / 1.645


def contrast(data: on_off.Data, s, ty=None, hy=None) -> tuple[float, float]:
    """H379: the labelled interior men's gap minus the labelled edge men's, with its error."""
    a, b = (on_off.fit(data, s, ty, hy, only=data.grp == g, infl=True) for g in (0, 1))
    game_a, man_a, u_a = a["infl"]
    game_b, man_b, u_b = b["infl"]
    games = max(game_a.max(), game_b.max()) + 1
    by_game = np.bincount(game_a, u_a, games) - np.bincount(game_b, u_b, games)
    var = (
        (by_game**2).sum()
        + (np.bincount(man_a, u_a) ** 2).sum()
        + (np.bincount(man_b, u_b) ** 2).sum()
        - (u_a**2).sum()
        - (u_b**2).sum()
    )
    return a["gain"] - b["gain"], float(np.sqrt(max(var, (by_game**2).sum())))


def judge(data, stat, sign: float, z: float, s, ty=None, hy=None, seed=on_off.COPY_SEED) -> dict:
    e, se = stat(data, s, ty, hy)
    copies = [stat(data, on_off.draw(data, seed + i), ty, hy)[0] for i in range(COPIES)]
    beaten = int(sum(sign * e > sign * x for x in copies))
    lo, hi = e - z * se, e + z * se
    passed = bool((lo > 0 if sign > 0 else hi < 0) and beaten == COPIES)
    return {
        "estimate": e,
        "lo": lo,
        "hi": hi,
        "beaten": beaten,
        "best_copy": float(sign * max(sign * x for x in copies)),
        "passed": passed,
    }


def decide(data, stat, sign: float, size: float, z: float = 1.645, plant_group=None) -> dict:
    """The planted check, then the answer only if it sees."""
    found = 0
    for i in range(PLANTS):
        s = on_off.draw(data, on_off.PLANT_SEED + i)
        add = sign * size * s * (1.0 if plant_group is None else (data.grp == plant_group))
        ty, hy = data.ty + add * data.tt, data.hy + add[:, None] * data.th
        found += judge(data, stat, sign, z, s, ty, hy, seed=20_000 + 100 * i)["passed"]
    out = {
        "planted": size,
        "power": found / PLANTS,
        "rows": data.rows,
        "man_games": len(data.s),
        "labelled": int(data.s.sum()),
        "z": z,
    }
    if out["power"] < 0.6:
        return out
    out |= judge(data, stat, sign, z, data.s)
    years = {}
    for y in np.unique(data.season).tolist():
        m = data.season == y
        sub = on_off.Data(
            *(
                getattr(data, f)[m]
                for f in ("game", "man", "grp", "season", "s", "tt", "th", "ty", "hh", "hy")
            ),
            data.groups,
        )
        years[str(y)] = stat(sub, sub.s)[0]
    out["by_season"] = years
    return out


def others(cd: dict, column: str = "other_rate"):
    """H378's outcome: the share of the other edge and interior men on the field with a sack or hit."""
    plays = pl.read_parquet(root() / cd["plays"]).filter(c("season").is_in(SEASONS))
    plays = plays.filter(c("defense_players").str.len_chars() > 0).sort(
        "season", "game_id", "defteam", "play_id"
    )
    men = pl.read_parquet(root() / cd["men"]).filter(c("group").is_in(["edge", "interior"]))
    dl: dict = {}
    for season, pid in men.select("season", "gsis_id").iter_rows():
        dl.setdefault(season, set()).add(pid)
    front, hit = [], []
    for row in plays.select("season", "defense_players", *CREDITS).iter_rows():
        season, on, *who = row
        here = dl.get(season, set()).intersection(on.split(";"))
        front.append(here)
        hit.append(here.intersection(who))
    n = np.array([len(x) for x in front], float)
    k = np.array([len(x) for x in hit], float)

    def per_man(p: str, ix: np.ndarray) -> np.ndarray:
        mine = np.fromiter((p in front[i] for i in ix), float, len(ix))
        got = np.fromiter((p in hit[i] for i in ix), float, len(ix))
        return (k[ix] - got) / np.maximum(n[ix] - mine, 1)

    drop = plays["dropback"].to_numpy() == 1
    return per_man, float((k[drop] / np.maximum(n[drop], 1)).mean())


def run(name: str) -> dict:
    if name in ("h377a", "h377b"):
        groups, label, out = (
            (["edge", "interior"], "prod", "quick_less_late")
            if name == "h377a"
            else (["db"], "cover", "late_less_quick")
        )
        cd = card(groups, label, out, -0.1, 0.1)
        data = on_off.build(cd, root(), SEASONS, need)
        res = decide(data, one_fit, -1.0, 0.1)
        if "estimate" in res:  # beside it, each kind's own change over its own average rate
            for kind in ("quick", "late"):
                k = on_off.build(cd | {"outcome": kind}, root(), SEASONS, need)
                e, se = one_fit(k, k.s)
                m = mean_of(kind)
                res[kind] = {
                    "share": e / m,
                    "lo": (e - 1.645 * se) / m,
                    "hi": (e + 1.645 * se) / m,
                    "points": e,
                    "mean": m,
                }
    elif name == "h378":
        cd = card(
            ["edge", "interior"], "prod", "dropback", -0.005, 0.005
        )  # any column with no gaps: per_man replaces it
        per_man, mean = others(cd)
        data = on_off.build(cd, root(), SEASONS, need, per_man=per_man)
        res = decide(data, one_fit, -1.0, 0.05 * mean) | {"mean": mean}
    elif name == "h379":
        cd = card(["interior", "edge"], "prod", "epa", 0.02, 0.02)
        data = on_off.build(cd, root(), SEASONS, need)
        res = decide(data, contrast, 1.0, 0.02, plant_group=0)
        if "estimate" in res:
            for kind in ("complete", "press"):
                k = on_off.build(cd | {"outcome": kind}, root(), SEASONS, need)
                e, se = contrast(k, k.s)
                res[kind] = {"estimate": e, "lo": e - 1.645 * se, "hi": e + 1.645 * se}
            res["each"] = {
                g: dict(zip(("gap", "se"), one_fit_group(data, i), strict=True))
                for i, g in enumerate(("interior", "edge"))
            }
    else:
        out = {"h380a": "scramble", "h380b": "scr_yds"}[name]
        mean = mean_of(out)
        cd = card(["interior"], "anchor", out, 0.1 * mean, 0.1 * mean)
        data = on_off.build(cd, root(), SEASONS, need)
        res = decide(data, one_fit, 1.0, 0.1 * mean, z=1.96) | {"mean": mean}
    OUT.mkdir(exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(name, json.dumps(res))
    return res


def one_fit_group(data: on_off.Data, g: int) -> tuple[float, float]:
    r = on_off.fit(data, data.s, only=data.grp == g)
    return r["gain"], (r["hi"] - r["gain"]) / 1.645


if __name__ == "__main__":
    if sys.argv[1] == "tables":
        tables()
    else:
        run(sys.argv[2])
