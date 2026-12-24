"""Step 4's planted change (METHOD.md): alter a habit in 2016-2018's true lineups and snap counts,
refill with the same model, and see how much of the change comes through.

    python plant.py run P1 2016        # plant and placebo for one pattern and season (H)
    python plant.py score P1 ...       # recovery per pattern and side
"""

from __future__ import annotations

import json
import sys

import common as k
import numpy as np
import patterns as pt
import polars as pl
from fill import base_grid, featured, fill, log, models

from pcf.experts.participation_live import grid

c = pl.col
DIRECT = {"offense": ("WR", "TE", "RB"), "defense": ("DL", "LB", "DB")}


def season_plays(g: pl.DataFrame, season: int) -> dict:
    """{(game, side, team): {n: (play_id, {gsis: [group, on, named, full]})}} of the scored
    play-sides."""
    out: dict = {}
    cols = ["game_id", "side", "team", "n", "play_id", "gsis_id", "group", "on", "named", "full"]
    for game, side, team, n, pid, p, grp, on, named, full in (
        g.filter(c("full_truth")).sort(cols[:4] + ["gsis_id"]).select(cols).iter_rows()
    ):
        out.setdefault((game, side, team), {}).setdefault(n, (pid, {}))[1][p] = [
            grp, int(on), named, full]  # fmt: skip
    return out


def usage(g: pl.DataFrame) -> dict:
    """{(side, team): part-time players, most snaps first}."""
    u = (
        g.filter(~c("full") & (c("on") == 1))
        .group_by("side", "team", "gsis_id", "group")
        .len()
        .sort(["side", "team", "len", "gsis_id"], descending=[False, False, True, False])
    )
    out: dict = {}
    for side, team, p, grp, _ in u.iter_rows():
        out.setdefault((side, team), []).append((p, grp))
    return out


def free_on(cells, p) -> bool:
    """On, and free to be taken off (not named, not an every-snap player)."""
    return p in cells and cells[p][1] == 1 and not cells[p][2] and not cells[p][3]


def is_off(cells, p) -> bool:
    return p in cells and cells[p][1] == 0


def bench(cells, grp, order) -> str | None:
    """The most-used player of `grp` who's off this snap."""
    return next((p for p, g in order if g == grp and is_off(cells, p)), None)


class Swaps:
    def __init__(self):
        self.rows: list[tuple] = []
        self.units: list[tuple] = []  # (side, team, unit) whose number the plant moves

    def do(self, key, pid, cells, out, inn) -> None:
        cells[out][1], cells[inn][1] = 0, 1
        self.rows.append((*key, pid, out, inn))


def plant(pattern: str, g: pl.DataFrame, season: int, rng) -> Swaps:
    plays = season_plays(g, season)
    use = usage(g)
    info = {
        (r["game_id"], r["play_id"]): r
        for r in pt.play_info(season).iter_rows(named=True)
    }
    drives = dict(
        ((a, b), d) for a, b, d in g.select("game_id", "play_id", "fixed_drive").unique().iter_rows()
    )  # fmt: skip
    sw = Swaps()
    teams = sorted(use)
    half = {t for t, u in zip(teams, rng.random(len(teams)), strict=True) if u < 0.5}
    units = set()
    for key in sorted(plays):
        game, side, team = key
        order = use.get((side, team), [])
        top = [p for p, grp in order if grp in DIRECT[side]]
        for n in sorted(plays[key]):
            pid, cells = plays[key][n]
            on = [p for p, v in cells.items() if v[1]]
            count = {x: sum(cells[p][0] == x for p in on) for x in ("RB", "TE", "WR", "DB")}
            if pattern == "P1":
                if (side, team) not in half:
                    continue
                units.add((side, team, team))
                if side == "offense":
                    hit, out_g, in_g = (count["RB"], count["TE"], count["WR"]) == (1, 1, 3), "WR", "TE"
                else:
                    hit, out_g, in_g = count["DB"] == 4, "LB", "DB"
                if not hit or rng.random() >= 0.25:
                    continue
                outs = [p for p, grp in order if grp == out_g and free_on(cells, p)]
                inn = bench(cells, in_g, order)
                if outs and inn:
                    sw.do(key, pid, cells, outs[-1], inn)
            elif pattern == "P2" and len(top) >= 2:
                a, b = top[0], top[1]
                units.add((side, team, "+".join(sorted((a, b)))))
                if not (a in cells and b in cells) or cells[a][1] == cells[b][1]:
                    continue
                inn = b if cells[a][1] else a
                if rng.random() >= 0.5:
                    continue
                grp = cells[inn][0]
                outs = [p for p, g_ in order if g_ == grp and p not in (a, b) and free_on(cells, p)]
                if not outs:
                    outs = [p for p, g_ in order
                            if g_ in DIRECT[side] and p not in (a, b) and free_on(cells, p)]  # fmt: skip
                if outs:
                    sw.do(key, pid, cells, outs[-1], inn)
            elif pattern == "P3":
                units.add((side, team, team))
                i = info.get((game, pid))
                prev = plays[key].get(n - 1)
                if not i or not prev or drives.get((game, prev[0])) != drives.get((game, pid)):
                    continue
                b = info.get((game, prev[0]))
                if not b or b["play_type"] not in ("pass", "run") or (b["yards_gained"] or 0) < 20:
                    continue
                if side == "offense":
                    who = [p for p in (b["rusher_player_id"], b["receiver_player_id"]) if p]
                else:
                    who = [p for p, v in prev[1].items() if v[1]]
                for p in who:
                    if not free_on(cells, p) or rng.random() >= 0.5:
                        continue
                    inn = next((q for q, g_ in order
                                if g_ == cells[p][0] and is_off(cells, q) and q not in who), None)  # fmt: skip
                    if inn:
                        sw.do(key, pid, cells, p, inn)
            elif pattern in ("P4", "P5"):
                grp = "RB" if side == "offense" else "DL"
                two = [p for p, g_ in order if g_ == grp][:2]
                if len(two) < 2:
                    continue
                a, b = two
                units.update({(side, team, a), (side, team, b)})
                if pattern == "P4":
                    out, inn = (b, a) if drives[(game, pid)] % 2 == 0 else (a, b)
                else:
                    i = info.get((game, pid))
                    if not i or i["score_differential"] is None:
                        continue
                    lead = i["score_differential"] * (1 if side == "offense" else -1)
                    if lead < 8:
                        continue
                    out, inn = a, b
                if free_on(cells, out) and is_off(cells, inn):
                    sw.do(key, pid, cells, out, inn)
            elif pattern == "P6":
                grp = "WR" if side == "offense" else "DB"
                a = next((p for p, g_ in order if g_ == grp), None)
                i = info.get((game, pid))
                if a is None:
                    continue
                units.add((side, team, a))
                if not i or i["play_type"] not in ("pass", "run") or a not in cells:
                    continue
                if i["is_pass"] == 1 and is_off(cells, a) and rng.random() < 0.3:
                    outs = [p for p, g_ in order if g_ == grp and p != a and free_on(cells, p)]
                    if outs:
                        sw.do(key, pid, cells, outs[-1], a)
                elif i["is_pass"] == 0 and free_on(cells, a) and rng.random() < 0.3:
                    inn = bench(cells, grp, [x for x in order if x[0] != a])
                    if inn:
                        sw.do(key, pid, cells, a, inn)
    sw.units = sorted(units)
    return sw


def placebo(g: pl.DataFrame, season: int, planted: Swaps, rng) -> Swaps:
    """As many swaps per team-side as the plant made, on random plays between random teammates of
    a position group."""
    plays = season_plays(g, season)
    want: dict = {}
    for game, side, team, *_ in planted.rows:
        want[(side, team)] = want.get((side, team), 0) + 1
    sw = Swaps()
    for (side, team), n_swaps in sorted(want.items()):
        slots = [(key, n) for key in sorted(plays) if key[1:] == (side, team) for n in sorted(plays[key])]
        done = 0
        for i in rng.permutation(len(slots)):
            key, n = slots[i]
            pid, cells = plays[key][n]
            outs = sorted(p for p in cells if free_on(cells, p) and cells[p][0] in DIRECT[side])
            if not outs:
                continue
            out = outs[rng.integers(len(outs))]
            ins = sorted(p for p in cells if is_off(cells, p) and cells[p][0] == cells[out][0])
            if not ins:
                continue
            sw.do(key, pid, cells, out, ins[rng.integers(len(ins))])
            done += 1
            if done == n_swaps:
                break
    return sw


def altered_grid(season: int, sw: Swaps) -> pl.DataFrame:
    """The season's grid rebuilt from the altered snap counts, with the altered answer key."""
    rows = pl.DataFrame(
        sw.rows, orient="row",
        schema={"game_id": pl.String, "side": pl.String, "team": pl.String,
                "play_id": pl.Int64, "out": pl.String, "inn": pl.String},
    )  # fmt: skip
    moves = pl.concat([
        rows.select("game_id", "play_id", "side", gsis_id=c("out"), d=pl.lit(-1)),
        rows.select("game_id", "play_id", "side", gsis_id=c("inn"), d=pl.lit(1)),
    ])  # fmt: skip
    on = k.truth(season)
    gone = moves.filter(c("d") < 0).select(grid.CELL_KEYS)
    come = moves.filter(c("d") > 0).select(grid.CELL_KEYS).with_columns(on=pl.lit(1, pl.Int8))
    on = pl.concat([on.join(gone, on=grid.CELL_KEYS, how="anti").select(*grid.CELL_KEYS, "on"), come])
    delta = moves.group_by("game_id", "gsis_id", "side").agg(c("d").sum())
    pbp, pg, _ = k.raw(season)
    for side in ("offense", "defense"):
        d = delta.filter(c("side") == side).select("game_id", "gsis_id", "d")
        pg = pg.join(d, on=["game_id", "gsis_id"], how="left").with_columns(
            (c(f"{side}_snaps") + c("d").fill_null(0)).alias(f"{side}_snaps")
        ).drop("d")  # fmt: skip
    out = grid.with_truth(grid.grid(pbp, pg), on)
    return out.sort(*grid.SIDE_KEYS, "gsis_id", "n")


def run(pattern: str, season: int) -> None:
    g = base_grid(season)
    rng = np.random.default_rng([k.SEED, season, int(pattern[1])])
    real = plant(pattern, g, season, rng)
    fake = placebo(g, season, real, rng)
    m = models("H")["sequence"]
    for name, sw in (("plant", real), ("placebo", fake)):
        path = k.OUT / "plant" / f"{pattern}_{name}_{season}.parquet"
        path.parent.mkdir(parents=True, exist_ok=True)
        f = featured(altered_grid(season, sw), season, "H")
        got = fill(f, m, likeliest=False).select(*grid.CELL_KEYS, best_sequence=c("best"))
        out = f.sort(*grid.CELL_KEYS).select(
            *grid.CELL_KEYS, "team", "season", "n", "group", "full", "sd", "fixed_drive", "on",
            "full_truth",
        ).join(got, on=grid.CELL_KEYS, how="left")  # fmt: skip
        out.sort(*grid.SIDE_KEYS, "gsis_id", "n").write_parquet(path)
        log(f"{pattern} {name} {season}: {len(sw.rows)} swaps")
    (path.parent / f"{pattern}_units_{season}.json").write_text(
        json.dumps([[side, team, unit, season] for side, team, unit in real.units]))


def score(names: list[str]) -> None:
    base = pl.concat(
        [pl.read_parquet(k.OUT / "filled" / f"H_{s}.parquet") for s in k.PRACTICE]
    ).filter(c("full_truth"))
    kept = json.loads((k.HERE / "step3_kept.json").read_text())["H filled"]
    result = {}
    for p in names:
        only = {(p, side) for side in pt.SIDES if kept[f"{p} {side}"]}
        plain_t = pt.read(base, "on", only)
        plain_f = pt.read(base, "best_sequence", only)
        units = pl.DataFrame(
            [u for s in k.PRACTICE
             for u in json.loads((k.OUT / "plant" / f"{p}_units_{s}.json").read_text())],
            orient="row", schema=["side", "team", "unit", "season"],
        ).with_columns(c("season").cast(plain_t[next(iter(only))].schema["season"]))  # fmt: skip
        tables = {
            n: pl.concat([pl.read_parquet(k.OUT / "plant" / f"{p}_{n}_{s}.parquet")
                          for s in k.PRACTICE]).filter(c("full_truth"))
            for n in ("plant", "placebo")
        }  # fmt: skip
        t = pt.read(tables["plant"], "on", only)
        f = pt.read(tables["plant"], "best_sequence", only)
        z = pt.read(tables["placebo"], "best_sequence", only)
        for key in sorted(only):
            u = units.filter(c("side") == key[1]).select(pt.UNIT)
            j = (
                plain_t[key].rename({"value": "t0"})
                .join(t[key].rename({"value": "t1"}), on=pt.UNIT)
                .join(plain_f[key].rename({"value": "f0"}), on=pt.UNIT)
                .join(f[key].rename({"value": "f1"}), on=pt.UNIT)
                .join(z[key].rename({"value": "z1"}), on=pt.UNIT)
                .join(u, on=pt.UNIT)
                .sort(pt.UNIT)
            )  # fmt: skip
            dt = (j["t1"] - j["t0"]).to_numpy()
            df = (j["f1"] - j["f0"]).to_numpy()
            dz = (j["z1"] - j["f0"]).to_numpy()
            sign, size = np.sign(dt), np.abs(dt)
            rec = float((df * sign).sum() / size.sum())
            fake = float((dz * sign).sum() / size.sum())
            rng = np.random.default_rng(k.SEED)
            i = rng.integers(0, len(dt), (pt.B, len(dt)))
            boots = (df * sign)[i].sum(1) / size[i].sum(1)
            q = np.quantile(boots, [0.025, 0.975])
            word = "survives" if 0.8 <= rec <= 1.2 else "partly" if 0.5 <= rec < 0.8 else (
                "lost" if rec < 0.5 else "overshoots")  # fmt: skip
            placebo_ok = abs(fake) < 0.25 * abs(rec) if rec else False
            result[f"{key[0]} {key[1]}"] = {"recovery": rec, "placebo": fake, "verdict": word,
                                             "placebo_ok": placebo_ok}  # fmt: skip
            print(
                f"{key[0]} {key[1]:8s} units {len(dt):4d}  true change {size.mean():.4f}  "
                f"recovery {rec:.2f} [{q[0]:.2f},{q[1]:.2f}]  placebo {fake:+.2f}  -> {word}"
                f"{'' if placebo_ok else '  (placebo moved too much)'}"
            )
    (k.HERE / "plant_result.json").write_text(json.dumps(result, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(sys.argv[2], int(sys.argv[3]))
    else:
        score(sys.argv[2:])
