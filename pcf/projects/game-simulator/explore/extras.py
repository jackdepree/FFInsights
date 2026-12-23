"""After the five checks and H324: two reads named in H324's row (the same split on close games, and the
next game after a blowout win), and five version-B games told play by play (GAMES.md).
Run `h324.py final` first. Usage: python extras.py"""

# ruff: noqa: E501
from __future__ import annotations

import json

import numpy as np
import polars as pl
from data import FG, HERE, KICKOFF, KNEEL, PASS, PEN, PUNT, RUN, SPIKE, TWO, XP
from engine import Pool, simulate
from h324 import boot_mean, diff, real_h, sim_h
from run import calibrate, load, season_games

c = pl.col
EVERY = list(range(2012, 2025))


def split(g: dict, keep: np.ndarray) -> dict:
    win = np.sign(g["margin"][keep])
    m, gap = np.abs(g["margin"][keep]), g["gap"][keep] * win
    five = np.where(win > 0, g["home5"][keep] - g["away5"][keep], g["away5"][keep] - g["home5"][keep])
    return {"margin": m, "elo": gap, "five": five, "steady": m - gap - five}


def close_games() -> dict:
    out = {}
    real, b = real_h(EVERY), sim_h("B", EVERY)
    parts = {n: split(g, (np.abs(g["margin"]) >= 1) & (np.abs(g["margin"]) <= 8)) for n, g in (("real", real), ("B", b))}  # fmt: skip
    for n, p in parts.items():
        out[n] = {k: float(v.mean()) for k, v in p.items()} | {"games": int(p["margin"].size)}
    out["steady_diff"] = diff(parts["real"]["steady"], parts["B"]["steady"], 7)
    return out


def next_game() -> dict:
    """After a 17+ win, does the winner beat the next game's Elo gap? (Elo has already seen the win.)"""
    games = pl.concat([season_games(s) for s in EVERY])
    margin = real_h(EVERY)["margin"]
    games = games.with_columns(margin=pl.Series(margin))
    long = pl.concat([games.select("season", "week", team=c("home_team"), m="margin", gap="gap"),
                      games.select("season", "week", team=c("away_team"), m=-c("margin"), gap=-c("gap"))]).sort("season", "team", "week")  # fmt: skip
    long = long.with_columns(nxt=(c("m") - c("gap")).shift(-1).over("season", "team")).drop_nulls("nxt")
    out = {}
    for name, cond in (("won by 17+", c("m") >= 17), ("won by 1-8", c("m").is_between(1, 8))):
        x = long.filter(cond)["nxt"].to_numpy()
        d = boot_mean(x, np.random.default_rng(11))
        out[name] = {"points over Elo": float(x.mean()), "lo": float(np.quantile(d, 0.025)), "hi": float(np.quantile(d, 0.975)), "n": int(x.size)}  # fmt: skip
    return out


# ---------------------------------------------------------------- five games, play by play

ORDINAL = {1: "1st", 2: "2nd", 3: "3rd", 4: "4th"}


def clock_text(half: int, clock: int) -> tuple[str, str]:
    if half == 3:
        return "OT", f"{clock // 60}:{clock % 60:02d}"
    q = (half - 1) * 2 + (1 if clock > 900 else 2)
    left = clock - 900 if clock > 900 else clock
    return f"Q{q}", f"{left // 60}:{left % 60:02d}"


def spot(yl: int, off: str, other: str) -> str:
    if yl == 50:
        return "midfield"
    return f"{off} {100 - yl}" if yl > 50 else f"{other} {yl}"


def tell(ev: list[dict], home: str, away: str) -> list[str]:
    teams, score, lines, last_q, last_off = (home, away), [0, 0], [], None, None
    for i, p in enumerate(ev):
        o = p["off"]
        us, them = teams[o], teams[1 - o]
        q, t = clock_text(p["half"], p["clock"])
        nxt = ev[i + 1] if i + 1 < len(ev) and ev[i + 1]["half"] == p["half"] else None
        if q != last_q:
            lines += ["", f"**{q}** ({home} {score[0]}, {away} {score[1]})", ""]
            last_q, last_off = q, None
        kind, yards = p["kind"], p["yards"]
        there = spot(nxt["yl"], teams[nxt["off"]], teams[1 - nxt["off"]]) if nxt and nxt["kind"] in (RUN, PASS, FG, PUNT, PEN, KNEEL, SPIKE) else None  # fmt: skip
        if kind == KICKOFF:
            text = f"{them} kicks off to {us}" + (f"; {teams[nxt['off']]} ball at {there}" if there else "")
        elif kind in (XP, TWO):
            text = f"{us} {'extra point' if kind == XP else 'two-point try'}: {'good' if p['pts_off'] else 'no good'}"
        else:
            if o != last_off:
                lines.append(f"- *{us} ball*")
            where = f"{ORDINAL[p['down']]} and {'goal' if p['togo'] >= p['yl'] else p['togo']} at {spot(p['yl'], us, them)}"
            gain = "no gain" if yards == 0 else (f"{yards} yard{'s' if yards != 1 else ''}" if yards > 0 else f"loss of {-yards}")
            if kind == RUN:
                text = f"{where}: run, {gain}"
            elif kind == PASS:
                text = f"{where}: pass, {gain}" if yards != 0 else f"{where}: pass, nothing gained"
            elif kind == PUNT:
                text = f"{where}: punt"
            elif kind == FG:
                text = f"{where}: {p['yl'] + 17}-yard field goal, {'good' if p['pts_off'] == 3 else 'no good'}"
            elif kind == KNEEL:
                text = f"{where}: kneel"
            elif kind == SPIKE:
                text = f"{where}: spike"
            else:
                moved = p["yl"] - nxt["yl"] if nxt and nxt["off"] == o else 0
                text = f"{where}: penalty, " + (f"{us} moves up {moved}" if moved > 0 else f"{us} moves back {-moved}" if moved < 0 else "no change")  # fmt: skip
            if p["tov"]:
                text += ", **turnover**"
            if p["pts_off"] == 6:
                text += f", **TOUCHDOWN {us}**"
            elif p["pts_def"] == 6:
                text += f", **TOUCHDOWN {them}**"
            elif p["pts_def"] == 2:
                text += f", **safety, 2 points {them}**"
            elif p["flip"] and nxt and there:
                if kind == PUNT or p["tov"]:
                    text += f"; {teams[nxt['off']]} ball at {there}"
                elif kind != FG:
                    text += ", stopped on downs"
        last_off = o if kind not in (KICKOFF, XP, TWO) else None
        score[o] += p["pts_off"]
        score[1 - o] += p["pts_def"]
        lines.append(f"- {t} {text}")
    lines += ["", f"**Final: {home} {score[0]}, {away} {score[1]}**"]
    return lines


def games_file(season: int = 2024, seed: int = 20261223) -> None:
    rec, _, ep = load()
    games = season_games(season)
    pick = np.sort(np.random.default_rng(seed).choice(games.height, 5, replace=False))
    chosen = games[pick.tolist()]
    pool = Pool(rec, season, ep)
    gap = chosen["gap"].to_numpy()
    ev = simulate(pool, np.clip(gap / calibrate(season)["k"], -1, 1), seed=seed)
    out = ["# Five fake games (version B)", "",
           f"Five {season} matchups drawn at random (seed {seed}), each played once; none was picked for how it came out. "
           "Home team first. Each play is a real play from 2018-2023 applied to the fake situation; there are no players, "
           "and \"pass, nothing gained\" covers incompletions.", ""]  # fmt: skip
    for i, row in enumerate(chosen.iter_rows(named=True)):
        home, away, g = row["home_team"], row["away_team"], row["gap"]
        fav = home if g >= 0 else away
        out += [f"## Game {i + 1}: {away} at {home} (week {row['week']}; {fav} favoured by {abs(g):.1f} on Elo)"]
        out += tell(ev.filter(c("sim") == i).to_dicts(), home, away) + [""]
    (HERE / "GAMES.md").write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    res = {"close_games": close_games(), "next_game": next_game()}
    (HERE / "extras.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    games_file()
