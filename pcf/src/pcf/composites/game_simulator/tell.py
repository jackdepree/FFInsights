"""A fake game told play by play, for reading."""

# ruff: noqa: E501
from __future__ import annotations

from pcf.composites.game_simulator.records import (
    FG,
    KICKOFF,
    KNEEL,
    PASS,
    PEN,
    PUNT,
    RUN,
    SPIKE,
    TWO,
    XP,
)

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
        # a copied touchdown play counts from any spot in its cell, so it keeps its own yards in the
        # events; a touchdown drive covers the whole way, which is what gets told
        if kind in (RUN, PASS) and p["pts_off"] == 6 and not p["tov"]:
            yards = p["yl"]
        there = spot(nxt["yl"], teams[nxt["off"]], teams[1 - nxt["off"]]) if nxt and nxt["kind"] in (RUN, PASS, FG, PUNT, PEN, KNEEL, SPIKE) else None  # fmt: skip
        if kind == KICKOFF:
            text = f"{them} kicks off to {us}" + (
                f"; {teams[nxt['off']]} ball at {there}" if there else ""
            )
        elif kind in (XP, TWO):
            text = f"{us} {'extra point' if kind == XP else 'two-point try'}: {'good' if p['pts_off'] else 'no good'}"
        else:
            if o != last_off:
                lines.append(f"- *{us} ball*")
            where = f"{ORDINAL[p['down']]} and {'goal' if p['togo'] >= p['yl'] else p['togo']} at {spot(p['yl'], us, them)}"
            gain = (
                "no gain"
                if yards == 0
                else (
                    f"{yards} yard{'s' if yards != 1 else ''}" if yards > 0 else f"loss of {-yards}"
                )
            )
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
