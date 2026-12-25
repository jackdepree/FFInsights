"""A second count of some claims, in plain loops over rows, sharing no code with score.py. Compares with results.json."""

import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

pa.set_cpu_count(4)
pa.set_io_thread_count(4)

HERE = Path(__file__).resolve().parent
RAW = Path(os.environ["PCF_DATA_DIR"]) / "raw" / "nflverse"
YEARS = range(2016, 2025)
MOVED = {"OAK": "LV", "SD": "LAC", "STL": "LA"}


def read(folder, cols):
    for y in YEARS:
        for f in sorted((RAW / folder / f"season={y}").glob("*.parquet")):
            for r in pq.ParquetFile(f).read(columns=cols).to_pylist():
                r["season"] = y
                yield r


def mean(v):
    return sum(v) / len(v)


def team(t):
    return MOVED.get(t, t)


# rosters
pos_seen, pfr = defaultdict(Counter), {}
for r in read("weekly_rosters", ["gsis_id", "pfr_id", "position", "game_type"]):
    if r["game_type"] != "REG" or not r["gsis_id"]:
        continue
    if r["position"]:
        pos_seen[r["season"], r["gsis_id"]][r["position"]] += 1
    if r["pfr_id"]:
        pfr.setdefault((r["season"], r["pfr_id"]), r["gsis_id"])
position = {k: min(c.items(), key=lambda kv: (-kv[1], kv[0]))[0] for k, c in pos_seen.items()}

runs = []
for r in read("pbp", ["game_id", "play_id", "season_type", "week", "posteam", "defteam", "rush_attempt",
                      "qb_scramble", "qb_kneel", "two_point_attempt", "rusher_player_id", "yards_gained",
                      "run_location", "run_gap", "down", "ydstogo", "first_down_rush", "rush_touchdown"]):
    if (r["season_type"] == "REG" and r["rush_attempt"] == 1 and r["qb_scramble"] != 1 and r["qb_kneel"] != 1
            and r["two_point_attempt"] != 1 and r["rusher_player_id"]):
        r["posteam"], r["defteam"] = team(r["posteam"]), team(r["defteam"])
        r["back"] = position.get((r["season"], r["rusher_player_id"])) in ("RB", "FB")
        runs.append(r)
backs = [r for r in runs if r["back"]]

# snaps
played = defaultdict(dict)  # (season, team) -> week -> pfr id -> row
for r in read("snap_counts", ["game_type", "week", "team", "pfr_player_id", "position", "offense_pct", "defense_pct"]):
    if r["game_type"] == "REG" and r["pfr_player_id"]:
        played[r["season"], team(r["team"])].setdefault(r["week"], {})[r["pfr_player_id"]] = r


def missing(side, threshold, positions):
    """(season, team, week) from the team's 5th game -> the regulars of these positions who are out."""
    res = {}
    for key, byweek in played.items():
        weeks = sorted(byweek)
        for i in range(4, len(weeks)):
            last = [byweek[w] for w in weeks[i - 4:i]]
            gone = []
            for pid in set().union(*last):
                share = [g[pid][f"{side}_pct"] or 0 for g in last if pid in g]
                if sum(s >= threshold for s in share) < 3:
                    continue
                listed = [g[pid]["position"] for g in last if pid in g]
                tally = Counter(listed)
                top = max(tally.values())
                where = [p for p in listed if tally[p] == top][-1]
                now = byweek[weeks[i]].get(pid)
                if where in positions and (now is None or not now[f"{side}_pct"]):
                    gone.append(pid)
            res[(*key, weeks[i])] = gone
    return res


def paired(cells):
    """unit -> {'A': values, 'B': values}."""
    num = den = 0
    for c in cells.values():
        if c["A"] and c["B"]:
            num += len(c["A"]) * (mean(c["A"]) - mean(c["B"]))
            den += len(c["A"])
    return num / den


def absence(rows, gone, teamcol, value):
    cells = defaultdict(lambda: {"A": [], "B": []})
    for r in rows:
        key = (r["season"], r[teamcol], r["week"])
        if key in gone:
            cells[key[:2]]["A" if gone[key] else "B"].append(value(r))
    return paired(cells)


out = {}

# 5, 11, 17, 27
out[11] = absence(backs, missing("offense", 0.6, {"G", "C"}), "posteam", lambda r: r["yards_gained"] <= 0)
out[5] = absence([r for r in backs if r["run_location"] == "middle" or r["run_gap"] == "guard"],
                 missing("defense", 0.5, {"DT", "NT"}), "defteam", lambda r: r["yards_gained"])
out[27] = absence(backs, missing("defense", 0.7, {"FS", "SS", "S"}), "defteam", lambda r: r["yards_gained"] >= 10)

# 1
chart = defaultdict(list)
for r in read("depth_charts", ["week", "game_type", "gsis_id", "depth_position", "depth_team"]):
    if r["game_type"] == "REG" and str(r["depth_team"]) == "1" and r["depth_position"] in ("LT", "RT"):
        chart[r["season"], r["gsis_id"]].append((int(r["week"]), r["depth_position"]))
tackles = missing("offense", 0.6, {"T"})
side = {}
for key, gone in tackles.items():
    sides = set()
    for pid in gone:
        seen = [p for w, p in chart[key[0], pfr.get((key[0], pid))] if w < key[2]]
        sides.add(min(Counter(seen).items(), key=lambda kv: (-kv[1], kv[0]))[0] if seen else None)
    if gone and len(sides) == 1 and None not in sides:
        side[key] = sides.pop()
cells = defaultdict(lambda: {"A": [], "B": []})
for r in runs:
    key = (r["season"], r["posteam"], r["week"])
    if not r["run_location"] or key not in tackles:
        continue
    for code, name in (("LT", "left"), ("RT", "right")):
        hit = r["run_location"] == name and r["run_gap"] in ("tackle", "end")
        if side.get(key) == code:
            cells[(*key[:2], code)]["A"].append(hit)
        elif not tackles[key]:
            cells[(*key[:2], code)]["B"].append(hit)
out[1] = paired(cells)

# 3
games = [r for r in pq.read_table(RAW / "schedules" / "games.parquet", columns=[
    "season", "game_type", "week", "home_team", "away_team", "home_qb_id", "away_qb_id", "home_coach",
    "away_coach"]).to_pylist() if r["game_type"] == "REG" and r["season"] in YEARS]
starter = {(g["season"], team(g[f"{s}_team"]), g["week"]): g[f"{s}_qb_id"] for g in games for s in ("home", "away")}
rushes = Counter((r["season"], r["posteam"], r["week"], r["rusher_player_id"]) for r in runs)
log = defaultdict(list)
for (y, t, w), qb in starter.items():
    log[y, t, qb].append(rushes[y, t, w, qb])
kind = {k: "A" if len(v) >= 2 and mean(v) >= 3 else "B" for k, v in log.items()
        if len(v) >= 2 and (mean(v) >= 3 or mean(v) <= 2)}
cells = defaultdict(lambda: {"A": [], "B": []})
for r in backs:
    y, t = r["season"], r["posteam"]
    c = kind.get((y, t, starter.get((y, t, r["week"]))))
    if c:
        cells[y, t][c].append(r["yards_gained"])
out[3] = paired(cells)

# 4
per = defaultdict(list)
for r in backs:
    per[r["season"], r["posteam"]].append(r["yards_gained"])


def spread(f):
    v = {k: mean([f(y) for y in ys]) for k, ys in per.items()}
    season = {s: mean([x for k, x in v.items() if k[0] == s]) for s in YEARS}
    d = [x - season[k[0]] for k, x in v.items()]
    m = mean(d)
    return sum((x - m) ** 2 for x in d) / (len(d) - 1)


out[4] = spread(lambda y: max(y - 10, 0)) - spread(lambda y: min(y, 10))

# 8
personnel, box = {}, {}
for r in read("participation", ["nflverse_game_id", "play_id", "defense_personnel", "defenders_in_box"]):
    k = (r["nflverse_game_id"], r["play_id"])
    if k not in box:
        box[k], personnel[k] = r["defenders_in_box"], r["defense_personnel"]
cell = defaultdict(lambda: {"A": [], "B": []})
for r in backs:
    k = (r["game_id"], r["play_id"])
    b, text = box.get(k), personnel.get(k)
    if b is None or not 5 <= b <= 9 or not text:
        continue
    n = 0
    for part in text.split(","):
        m = re.match(r"\s*(\d+) (DB|CB|FS|SS|S)\s*$", part)
        n += int(m.group(1)) if m else 0
    cell[r["season"], int(b)]["A" if n >= 5 else "B"].append(r["yards_gained"])


def matched(cell):
    ok = [c for c in cell.values() if len(c["A"]) >= 5 and len(c["B"]) >= 5]
    return sum(len(c["A"]) * (mean(c["A"]) - mean(c["B"])) for c in ok) / sum(len(c["A"]) for c in ok)


out[8] = matched(cell)

# 12
sneak = {}
for y in range(2022, 2025):
    for f in sorted((RAW / "ftn_charting" / f"season={y}").glob("*.parquet")):
        for r in pq.ParquetFile(f).read(columns=["nflverse_game_id", "nflverse_play_id", "is_qb_sneak"]).to_pylist():
            sneak.setdefault((r["nflverse_game_id"], r["nflverse_play_id"]), r["is_qb_sneak"])
a, b = [], []
for r in runs:
    if r["season"] >= 2022 and r["down"] in (3, 4) and r["ydstogo"] == 1:
        s = sneak.get((r["game_id"], r["play_id"]))
        good = r["first_down_rush"] == 1 or r["rush_touchdown"] == 1
        if s:
            a.append(good)
        elif s is not None and r["back"]:
            b.append(good)
out[12] = mean(a) - mean(b)

# 25
games_of = defaultdict(list)
for r in backs:
    games_of[r["game_id"], r["rusher_player_id"]].append((r["play_id"], r["yards_gained"]))
late, early = [], []
for v in games_of.values():
    if len(v) >= 16:
        ys = [y for _, y in sorted(v)]
        late += ys[15:]
        early += ys[:10]
out[25] = mean(late) - mean(early)

res = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
table = {str(k): {"second": float(v), "first": res[str(k)]["D"], "same": abs(v - res[str(k)]["D"]) < 1e-9}
         for k, v in sorted(out.items())}
(HERE / "check.json").write_text(json.dumps(table, indent=1), encoding="utf-8", newline="\n")
print("checked", len(table), "match:", sum(t["same"] for t in table.values()),
      "differ:", [k for k, t in table.items() if not t["same"]])
