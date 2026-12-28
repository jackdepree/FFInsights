"""Read hand-saved salaries and a projections file, and build stacked lineups.

The pairing comes from the matched swap on 2014-2021 salaries (RESULTS.md): the same lineup reaches
the week's top scores more often with the quarterback's own receiver than with a like-priced,
like-projected receiver from another game. The mean points are the same.
"""

from __future__ import annotations

import csv
import re
import unicodedata
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
import polars as pl
from scipy.optimize import Bounds, LinearConstraint, milp

c = pl.col
CAP = 50_000
DEFENSE_RESERVE = 3_000  # used when the salary file lists no defense
SLOTS = {"QB": 1, "RB": 2, "WR": 3, "TE": 1}  # plus one FLEX from RB, WR, TE
RECEIVERS = ("WR", "TE")
# team codes as DraftKings writes them -> nflverse
TEAMS = {"LAR": "LA", "JAC": "JAX", "OAK": "LV", "WSH": "WAS"}
NOTE = (
    "Stacking raises the chance of a very high score, not the expected score, and most lineups "
    "still lose. This is not a promise of profit."
)


def clean(name: str) -> str:
    """ "Smith Jr., Steve" and "Steve Smith" -> "steve smith"."""
    if "," in name:
        last, first = name.split(",", 1)
        name = f"{first} {last}"
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    name = re.sub(r"[^a-z ]", "", name.replace("-", " "))
    return " ".join(w for w in name.split() if w not in ("jr", "sr", "ii", "iii", "iv", "v"))


def _xlsx_rows(path: Path) -> list[list[str]]:
    """Every row of every sheet as text (no Excel library needed)."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    out: list[list[str]] = []
    with zipfile.ZipFile(path) as z:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ElementTree.fromstring(z.read("xl/sharedStrings.xml"))
            shared = [
                "".join(t.text or "" for t in si.iter(f"{{{ns['m']}}}t"))
                for si in root.findall("m:si", ns)
            ]
        sheets = sorted(n for n in z.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))
        for sheet in sheets:
            root = ElementTree.fromstring(z.read(sheet))
            for row in root.iter(f"{{{ns['m']}}}row"):
                cells: dict[int, str] = {}
                for cell in row.findall("m:c", ns):
                    letters = re.match(r"[A-Z]+", cell.get("r", "A"))
                    col = 0
                    for ch in letters.group() if letters else "A":
                        col = col * 26 + ord(ch) - 64
                    if cell.get("t") == "inlineStr":
                        value = "".join(t.text or "" for t in cell.iter(f"{{{ns['m']}}}t"))
                    else:
                        v = cell.find("m:v", ns)
                        value = "" if v is None or v.text is None else v.text
                        if cell.get("t") == "s" and value:
                            value = shared[int(value)]
                    cells[col] = value
                if cells:
                    out.append([cells.get(i, "") for i in range(1, max(cells) + 1)])
    return out


def read_salaries(path: str | Path) -> pl.DataFrame:
    """DraftKings' own CSV download, or the hand-filled xlsx template (Player, Position, Team,
    Opponent, Salary). Rows without a salary are dropped. -> player, position, team, salary."""
    path = Path(path)
    if path.suffix.lower() == ".xlsx":
        rows = _xlsx_rows(path)
    else:
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
    out, head = [], None
    for row in rows:
        cells = [x.strip() for x in row]
        low = [x.lower() for x in cells]
        if "salary" in low and ("player" in low or "name" in low):
            head = {name: i for i, name in enumerate(low)}
            continue
        if head is None:
            continue

        def get(*names, cells=cells, head=head):
            for n in names:
                if n in head and head[n] < len(cells):
                    return cells[head[n]]
            return ""

        salary = re.sub(r"[$, ]", "", get("salary"))
        player, position = get("player", "name"), get("position").upper()
        team = get("teamabbrev", "team").upper()
        if player and position and re.fullmatch(r"\d+(\.\d+)?", salary):
            out.append(
                (
                    player,
                    "DST" if position in ("DEF", "D") else position,
                    TEAMS.get(team, team),
                    int(float(salary)),
                )
            )
    if head is None:
        raise ValueError(f"{path.name}: no header row with Player (or Name) and Salary")
    got = pl.DataFrame(out, schema=["player", "position", "team", "salary"], orient="row")
    # a template with several week tabs lists a player once per week: the last tab wins
    return got.unique(["player", "team", "position"], keep="last", maintain_order=True)


def read_projections(path: str | Path) -> pl.DataFrame:
    """CSV or parquet with a name (`player`, `full_name` or `name`), `position`, `team` and the
    projected points (`proj` or `mean`). -> player, position, team, proj."""
    path = Path(path)
    d = pl.read_parquet(path) if path.suffix == ".parquet" else pl.read_csv(path)
    name = next((n for n in ("player", "full_name", "name") if n in d.columns), None)
    points = next((n for n in ("proj", "mean") if n in d.columns), None)
    if name is None or points is None or not {"position", "team"} <= set(d.columns):
        raise ValueError("projections need a name, position, team and proj (or mean)")
    return d.select(
        player=c(name),
        position=c("position").str.to_uppercase(),
        team=c("team").str.to_uppercase().replace(TEAMS),
        proj=c(points).cast(pl.Float64),
    )


def pool(salaries: pl.DataFrame, projections: pl.DataFrame) -> tuple[pl.DataFrame, list[str]]:
    """Players with both a salary and a projection, and the salaried names with no projection."""
    key = c("player").map_elements(clean, return_dtype=pl.String)
    proj = projections.with_columns(key=key).drop("player")
    proj = proj.unique(["key", "team", "position"], keep="first")
    got = salaries.filter(c("position").is_in(list(SLOTS))).with_columns(key=key)
    got = got.join(proj, on=["key", "team", "position"], how="left")
    missing = got.filter(c("proj").is_null())["player"].to_list()
    return got.filter(c("proj").is_not_null()).drop("key"), missing


def stack_ranking(projections: pl.DataFrame, top: int = 10) -> pl.DataFrame:
    """With no salaries: each quarterback with his best-projected receiver, by combined points."""
    qb = projections.filter(c("position") == "QB").sort("proj", descending=True)
    qb = qb.unique("team", keep="first", maintain_order=True)
    rec = projections.filter(c("position").is_in(RECEIVERS)).sort("proj", descending=True)
    rec = rec.unique("team", keep="first", maintain_order=True)
    got = qb.join(rec, on="team", suffix="_receiver")
    return (
        got.select(
            "team",
            qb="player",
            receiver="player_receiver",
            combined=(c("proj") + c("proj_receiver")).round(1),
        )
        .sort("combined", descending=True)
        .head(top)
    )


def best_lineup(players: pl.DataFrame, locked: list[int], cap: int) -> list[int] | None:
    """The highest-projected QB, 2 RB, 3 WR, TE and FLEX under `cap` that holds `locked` rows and
    no other quarterback; None if there is none."""
    n = players.height
    position = players["position"].to_numpy()
    rows, lo, hi = [players["salary"].to_numpy().astype(float)], [0.0], [float(cap)]
    for slot, count in SLOTS.items():
        rows.append((position == slot).astype(float))
        lo.append(float(count))
        hi.append(float(count if slot == "QB" else count + 1))
    rows.append(np.ones(n))
    lo.append(sum(SLOTS.values()) + 1.0)
    hi.append(sum(SLOTS.values()) + 1.0)
    low = np.zeros(n)
    low[locked] = 1
    got = milp(
        -players["proj"].to_numpy(),
        integrality=np.ones(n),
        bounds=Bounds(low, 1),
        constraints=LinearConstraint(np.array(rows), lo, hi),
    )
    return None if not got.success else np.flatnonzero(got.x > 0.5).tolist()


def stacked_lineups(
    players: pl.DataFrame,
    salaries: pl.DataFrame,
    receivers: int = 1,
    top: int = 3,
    cap: int = CAP,
) -> list[pl.DataFrame]:
    """One lineup per quarterback, stacked with his `receivers` best-projected receivers, the
    `top` of them by projected points. Room is left for the cheapest listed defense."""
    dst = salaries.filter(c("position") == "DST")["salary"]
    room = cap - (int(dst.min()) if dst.len() else DEFENSE_RESERVE)
    players = players.with_row_index("row")
    out = []
    for q in players.filter(c("position") == "QB").iter_rows(named=True):
        mates = (
            players.filter((c("team") == q["team"]) & c("position").is_in(RECEIVERS))
            .sort("proj", descending=True)
            .head(receivers)
        )
        if mates.height < receivers:
            continue
        got = best_lineup(players, [q["row"], *mates["row"].to_list()], room)
        if got is None:
            continue
        stacked = [q["row"], *mates["row"].to_list()]
        lineup = (
            players.filter(c("row").is_in(got))
            .with_columns(stacked=c("row").is_in(stacked))
            .drop("row")
        )
        out.append(lineup.sort("stacked", "position", "proj", descending=[True, False, True]))
    return sorted(out, key=lambda x: -x["proj"].sum())[:top]
