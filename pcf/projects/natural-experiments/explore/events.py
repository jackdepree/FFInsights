# ruff: noqa: E501
"""The table of changes (METHOD.md §3-4). Reads no outcome.

Writes explore/changes.csv (A, B, C, D, H, I), seasons_changes.csv (F), listed.csv (E, G),
counts.csv and major.csv (every major change by team and game, for the comparison teams).

Run from pcf/:  python projects/natural-experiments/explore/events.py
"""

from __future__ import annotations

import re
from collections import defaultdict

import polars as pl

from common import HERE, LAST, c, part, raw_seasons, team, team_games, zone

FIRST = 2013  # player-game snaps start here; C goes back to 2012
tg = team_games(2012)
games: dict[tuple[str, int], list[dict]] = defaultdict(list)
for r in tg.iter_rows(named=True):
    games[(r["team"], r["season"])].append(r)

# ---------------------------------------------------------------- player records
ro = part("player_game", "roster", FIRST, ["gsis_id", "game_id", "team", "position", "full_name"]).with_columns(team=team(c("team")))
ro = ro.unique(["gsis_id", "game_id"], keep="first", maintain_order=True)
# the 2013-2015 rosters use fine positions; group them as 2016 on does
BROAD = {"C": "OL", "G": "OL", "T": "OL", "CB": "DB", "FS": "DB", "SS": "DB", "S": "DB", "DE": "DL", "DT": "DL", "NT": "DL", "ILB": "LB", "MLB": "LB", "OLB": "LB", "FB": "RB"}
ro = ro.with_columns(position=c("position").replace(BROAD))
sn = part("player_game", "snaps", FIRST, ["gsis_id", "game_id", "offense_snaps", "offense_pct", "defense_snaps", "defense_pct"])
st = part("player_game", "stats", FIRST, ["gsis_id", "game_id", "carries", "targets"])
snap_rows = sn.join(ro, on=["gsis_id", "game_id"], how="inner").join(st, on=["gsis_id", "game_id"], how="left").sort("game_id", "gsis_id")
box: dict[tuple[str, str], dict[str, dict]] = defaultdict(dict)  # (game, team) -> gsis -> row
pos: dict[str, str] = {}
name: dict[str, str] = {}
for r in snap_rows.iter_rows(named=True):
    box[(r["game_id"], r["team"])][r["gsis_id"]] = r
    pos[r["gsis_id"]] = r["position"]
    name[r["gsis_id"]] = r["full_name"]
players = pl.read_parquet(zone("raw") / "nflverse" / "players" / "players.parquet", columns=["gsis_id", "display_name", "pfr_id", "position_group"])
for r in players.iter_rows(named=True):
    if r["gsis_id"]:
        name.setdefault(r["gsis_id"], r["display_name"])
        pos.setdefault(r["gsis_id"], r["position_group"])


def keyset(df: pl.DataFrame) -> set:
    return set(df.select("gsis_id", "game_id").iter_rows())


inj = part("player_game", "injury", FIRST, ["gsis_id", "game_id", "report_status"])
listed_out = keyset(inj.filter(c("report_status").is_in(["Out", "Doubtful"])))
hurt = keyset(part("player_game", "injured", FIRST, ["gsis_id", "game_id"]))
reserve = keyset(part("roster_week", "status", 2016, ["gsis_id", "game_id", "status"]).filter(c("status").is_in(["RES", "PUP", "RSN", "INA"])))
inactive = keyset(part("player_game", "game_status", 2019, ["gsis_id", "game_id", "status"]).filter(c("status") == "INA"))
active = keyset(part("roster_week", "status", 2016, ["gsis_id", "game_id", "status"]).filter(c("status") == "ACT"))
sus_raw = raw_seasons("weekly_rosters", FIRST, ["season", "week", "team", "gsis_id", "status"]).filter(c("status") == "SUS")
sus = set(sus_raw.with_columns(team=team(c("team"))).select("gsis_id", "team", "season", "week").iter_rows())

tx = pl.concat([pl.read_parquet(zone("raw") / "espn_transactions" / f"year={y}.parquet") for y in range(2012, LAST + 2) if y <= LAST])
tx = tx.with_columns(team=team(c("team")), d=c("date").str.slice(0, 10).str.to_date()).sort("d", "team", "description")
sus_tx: dict[str, list] = defaultdict(list)  # team -> [(date, sentence)]
for r in tx.iter_rows(named=True):
    for s in re.split(r"(?<=\.)\s+(?=[A-Z])", r["description"]):
        if re.search(r"(?i)suspend|suspension", s) and not re.search(r"(?i)^(reinstated|activated)", s):
            sus_tx[r["team"]].append((r["d"], s))

tr = pl.scan_parquet(zone("raw") / "nflverse" / "trades" / "trades.parquet").filter(c("season") <= LAST).select("trade_id", "season", "trade_date", "gave", "received", "pfr_id", "pfr_name").collect()
tr = tr.drop_nulls("pfr_id").join(players.drop_nulls("pfr_id").unique("pfr_id", keep="first", maintain_order=True).select("pfr_id", "gsis_id"), on="pfr_id", how="left")
tr = tr.filter(c("season") >= 2012).with_columns(gave=team(c("gave")), received=team(c("received"))).sort("trade_date", "trade_id", "pfr_id")
traded = defaultdict(list)
for r in tr.iter_rows(named=True):
    if r["gsis_id"]:
        traded[(r["gsis_id"], r["gave"])].append(r["trade_date"])


def reason(g: str, t: str, season: int, i: int) -> str:
    gs = games[(t, season)]
    gm = gs[i]
    key = (g, gm["game_id"])
    if (g, t, season, gm["week"]) in sus:
        return "suspended"
    nm = name.get(g)
    if nm and any(0 <= (gm["date"] - d).days <= 60 and nm in s for d, s in sus_tx[t]):
        return "suspended"
    if key in listed_out or key in reserve or key in inactive or (i > 0 and (g, gs[i - 1]["game_id"]) in hurt):
        return "health"
    if any(0 <= (gm["date"] - d).days <= 150 and d.year >= season for d in traded.get((g, t), [])):
        return "traded"
    return "unknown"


# ---------------------------------------------------------------- starters, onsets, returns
def pct(t: str, gm: dict, g: str, side: str) -> float:
    r = box[(gm["game_id"], t)].get(g)
    return 0.0 if r is None else (r[f"{side}_pct"] or 0.0)


def played(t: str, gm: dict, g: str, side: str) -> bool:
    r = box[(gm["game_id"], t)].get(g)
    return r is not None and (r[f"{side}_snaps"] or 0) > 0


def usual(t: str, season: int, i: int, side: str) -> dict[str, tuple[float, int, int]]:
    """gsis -> (usual share, carries, targets) over the team's previous 4 games (2+ played)."""
    acc: dict[str, list] = defaultdict(lambda: [0.0, 0, 0, 0])
    for gm in games[(t, season)][max(0, i - 4) : i]:
        for g, r in box[(gm["game_id"], t)].items():
            if (r[f"{side}_snaps"] or 0) > 0:
                a = acc[g]
                a[0] += r[f"{side}_pct"] or 0.0
                a[1] += 1
                a[2] += r["carries"] or 0
                a[3] += r["targets"] or 0
    return {g: (a[0] / a[1], a[2], a[3]) for g, a in acc.items() if a[1] >= 2}


def roles(u: dict, side: str, qbs: set) -> dict[str, list[str]]:
    u = {g: v for g, v in u.items() if g not in qbs and pos.get(g) != "QB"}
    if side == "defense":
        return {"starter": sorted(g for g, v in u.items() if v[0] >= 0.5), "key defender": sorted(g for g, v in u.items() if v[0] >= 0.8 and pos.get(g) in ("DB", "DL", "LB"))}
    out = {"starter": sorted(g for g, v in u.items() if v[0] >= 0.5)}
    for role, p, idx in (("lead back", "RB", 1), ("top receiver", "WR", 2), ("tight end", "TE", 0)):
        cand = sorted(((v[idx], v[0], g) for g, v in u.items() if pos.get(g) == p and v[idx] > 0), reverse=True)
        out[role] = [cand[0][2]] if cand and (role != "tight end" or cand[0][1] >= 0.5) else []
    out["lineman"] = sorted(g for g, v in u.items() if pos.get(g) == "OL" and v[0] >= 0.5)
    return out


events: list[dict] = []
major: list[dict] = []  # every major change: team, season, k, type, side, who


def ev(kind, role, t, season, i, who, side, when, source, why="", post=1, pre=None, graded=True, note=""):
    gm = games[(t, season)][i]
    if pre is None:
        pre = list(range(max(0, i - 4), i))
    events.append({"kind": kind, "role": role, "season": season, "week": gm["week"], "k": i, "team": t, "who_id": who, "who": name.get(who, who), "side": side,
                   "known": when, "source": source, "reason": why, "post_len": post, "pre_k": " ".join(map(str, pre)), "graded": graded, "note": note})


def mj(t, season, i, typ, side, who):
    major.append({"team": t, "season": season, "k": i, "type": typ, "side": side, "who_id": who or ""})


qbs_of = defaultdict(set)
for (t, s), gs in games.items():
    qbs_of[(t, s)] = {g["qb_id"] for g in gs if g["qb_id"]}

for t, season in sorted(games):
    gs = games[(t, season)]
    n = len(gs)
    graded_season = season >= 2016
    # ---- the starting QB
    for i in range(2, n):
        prev = [g["qb_id"] for g in gs[max(0, i - 4) : i]]
        if any(q is None for q in prev) or gs[i]["qb_id"] is None:
            continue
        top = max(set(prev), key=lambda q: (prev.count(q), max(j for j, x in enumerate(prev) if x == q)))
        now = gs[i]["qb_id"]
        if now != top and gs[i - 1]["qb_id"] == top:
            why = reason(top, t, season, i)
            key = (top, gs[i]["game_id"])
            if why == "unknown" and (played(t, gs[i], top, "offense") or key in active):
                why = "benched"
            post = 1
            while i + post < n and post < 4 and gs[i + post]["qb_id"] != top:
                post += 1
            pre = [j for j in range(max(0, i - 4), i) if gs[j]["qb_id"] == top]
            kind, role = {"health": ("A", "QB"), "benched": ("H", "QB benched"), "suspended": ("B", "starter")}.get(why, ("other", "QB change, reason unknown or traded"))
            ev(kind, role, t, season, i, top, "offense", "before kickoff", "schedules qb_id", why, post, pre, graded=season >= (2013 if kind == "B" else 2016) and kind != "other")
            mj(t, season, i, "qb", "offense", top)
        elif now == top and gs[i - 1]["qb_id"] != top:
            mj(t, season, i, "qb", "offense", top)  # the usual starter is back
    if season < FIRST:
        continue
    qbs = qbs_of[(t, season)]
    for side in ("offense", "defense"):
        out_since: dict[str, tuple[int, str]] = {}  # gsis -> (first missed game, reason)
        for i in range(n):
            # returns
            for g, (j, why) in sorted(out_since.items()):
                if played(t, gs[i], g, side):
                    mj(t, season, i, "starter", side, g)
                    missed = i - j
                    if why == "health" and missed >= 3:
                        ev("I", "starter back", t, season, i, g, side, "before kickoff", "snaps", why, min(4, n - i), list(range(max(j, i - 4), i)), graded_season)
                    del out_since[g]
            if i < 2:
                continue
            u = usual(t, season, i, side)
            rs = roles(u, side, qbs)
            last = gs[i - 1]
            everyone = sorted(set(rs["starter"]) | {g for v in rs.values() for g in v})
            for g in everyone:
                if not played(t, last, g, side) or played(t, gs[i], g, side):
                    continue
                why = reason(g, t, season, i)
                post = 1
                while i + post < n and post < 4 and not played(t, gs[i + post], g, side):
                    post += 1
                pre = [j for j in range(max(0, i - 4), i) if played(t, gs[j], g, side)]
                out_since[g] = (i, why)
                if g in rs["starter"]:
                    mj(t, season, i, "suspension" if why == "suspended" else "starter", side, g)
                    if why == "suspended":
                        ev("B", "starter", t, season, i, g, side, "before kickoff", "weekly rosters / espn_transactions", why, post, pre)
                if why == "health":
                    for role, ids in rs.items():
                        if role != "starter" and g in ids:
                            ev("A", role, t, season, i, g, side, "before kickoff", "snaps + injury report / reserve list", why, post, pre, graded_season)
                elif why != "suspended" and g in rs["starter"]:
                    ev("other", "starter absent, reason unknown or traded", t, season, i, g, side, "before kickoff", "snaps", why, post, pre, False)
            # hurt in the game
            for g in everyone:
                if (g, gs[i]["game_id"]) in hurt and played(t, last, g, side) and played(t, gs[i], g, side) and pct(t, gs[i], g, side) < 0.5 * u[g][0]:
                    post = 1
                    while i + post < n and post < 4 and pct(t, gs[i + post], g, side) < 0.5 * u[g][0]:
                        post += 1
                    pre = [j for j in range(max(0, i - 4), i) if played(t, gs[j], g, side)]
                    if any(g in ids for ids in rs.values()):
                        ev("A", "hurt in game", t, season, i, g, side, "in game", "play-by-play injury note + snaps", "health", post, pre, graded_season)

# ---------------------------------------------------------------- C: head coach, coordinators
for t, season in sorted(games):
    gs = games[(t, season)]
    for i in range(1, len(gs)):
        a, b = gs[i - 1]["coach"], gs[i]["coach"]
        if a and b and a != b:
            held = 1
            while i + held < len(gs) and gs[i + held]["coach"] == b:
                held += 1
            fill = (held < 2 and i + held < len(gs)) or any(g["coach"] == b for g in gs[: max(0, i - 2)])
            mj(t, season, i, "hc", "offense", b)
            mj(t, season, i, "hc", "defense", b)
            events.append({"kind": "C", "role": "head coach", "season": season, "week": gs[i]["week"], "k": i, "team": t, "who_id": b, "who": f"{a} -> {b}", "side": "offense",
                           "known": "before kickoff", "source": "schedules coach", "reason": "fill-in" if fill else "replaced", "post_len": min(4, held), "pre_k": " ".join(map(str, range(max(0, i - 4), i))), "graded": not fill, "note": ""})

coord = pl.read_csv(HERE / "coordinator_changes.csv", try_parse_dates=True)
for r in coord.iter_rows(named=True):
    role = "offensive coordinator" if r["side"] == "offense" else "defensive coordinator"
    gs = games[(r["team"], r["season"])]
    i = None if r["date"] is None else next((j for j, g in enumerate(gs) if g["date"] > r["date"]), None)
    if i is None:
        events.append({"kind": "C", "role": role, "season": r["season"], "week": None, "k": None, "team": r["team"], "who_id": r["who"], "who": r["who"], "side": r["side"],
                       "known": "unknown", "source": r["source"], "reason": "undated", "post_len": None, "pre_k": "", "graded": False, "note": "no date on disk"})
        continue
    if i == 0:
        continue
    mj(r["team"], r["season"], i, "coord", r["side"], r["who"])
    events.append({"kind": "C", "role": role, "season": r["season"], "week": gs[i]["week"], "k": i, "team": r["team"], "who_id": r["who"], "who": r["who"], "side": r["side"],
                   "known": "before kickoff", "source": r["source"], "reason": "replaced", "post_len": min(4, len(gs) - i), "pre_k": " ".join(map(str, range(max(0, i - 4), i))), "graded": True, "note": ""})

# ---------------------------------------------------------------- D: trades in season
for r in tr.iter_rows(named=True):
    season, g = r["season"], r["gsis_id"]
    for role, t in (("giving team", r["gave"]), ("receiving team", r["received"])):
        gs = games.get((t, season))
        if not gs or not (gs[0]["date"] < r["trade_date"] < gs[-1]["date"]) or season < FIRST:
            continue
        i = next(j for j, x in enumerate(gs) if x["date"] > r["trade_date"])
        giving = games.get((r["gave"], season))
        j = next((j for j, x in enumerate(giving or []) if x["date"] > r["trade_date"]), None)
        starter_side = None
        for side in ("offense", "defense"):
            if j is not None and j >= 2:
                u = usual(r["gave"], season, j, side)
                if g in u and u[g][0] >= 0.5:
                    starter_side = side
        side = starter_side or "offense"
        if starter_side:
            mj(t, season, i, "trade", side, g or r["pfr_id"])
        ev("D", role if starter_side else f"{role}, not a starter", t, season, i, g or r["pfr_name"], side, "trade date", "trades", "traded", min(4, len(gs) - i),
           graded=bool(starter_side) and season >= 2013, note=r["pfr_name"])

# ---------------------------------------------------------------- the clean flag (METHOD §3)
maj = pl.DataFrame(major).unique().sort("team", "season", "k", "type", "side", "who_id")
by_team = defaultdict(list)
for r in maj.iter_rows(named=True):
    by_team[(r["team"], r["season"])].append(r)

for e in events:
    if e["k"] is None:
        e.update(clean=False, clean_strict=False, others="")
        continue
    near = [m for m in by_team[(e["team"], e["season"])] if e["k"] - 2 <= m["k"] <= e["k"] + 2 and (m["side"] == e["side"] or m["type"] in ("qb", "hc"))]
    own_type = {"head coach": "hc", "offensive coordinator": "coord", "defensive coordinator": "coord"}.get(e["role"])
    other = []
    for m in near:
        if own_type and m["type"] == own_type and m["k"] == e["k"]:
            continue
        if not own_type and m["who_id"] == e["who_id"]:
            continue
        if e["role"].startswith("QB") and m["type"] == "qb":
            # the usual starter's own changes are the event itself
            if m["who_id"] == e["who_id"]:
                continue
        other.append(m)
    n_start = len({m["who_id"] for m in other if m["type"] == "starter"})
    hard = sorted({m["type"] for m in other if m["type"] != "starter"})
    e["clean"] = not hard and n_start < 2
    e["clean_strict"] = not hard and n_start == 0
    e["others"] = " ".join(hard + ([f"starters:{n_start}"] if n_start else []))

out = pl.DataFrame(events, infer_schema_length=None).unique(["kind", "role", "season", "team", "k", "who_id"], keep="first", maintain_order=True)
out = out.sort("kind", "role", "season", "week", "team", "who_id", nulls_last=True)
out.write_csv(HERE / "changes.csv")
maj.write_csv(HERE / "major.csv")

# ---------------------------------------------------------------- F: season-level run game
lead = st.join(ro.select("gsis_id", "game_id", "team", "position"), on=["gsis_id", "game_id"]).with_columns(season=c("game_id").str.slice(0, 4).cast(pl.Int32)).join(tg.select("game_id", "team"), on=["game_id", "team"], how="semi")
back = lead.filter(c("position") == "RB").group_by("team", "season", "gsis_id").agg(n=c("carries").sum()).sort(["team", "season", "n", "gsis_id"], descending=[False, False, True, False]).unique(["team", "season"], keep="first", maintain_order=True)
ol = snap_rows.filter(c("position") == "OL").with_columns(season=c("game_id").str.slice(0, 4).cast(pl.Int32)).join(tg.select("game_id", "team"), on=["game_id", "team"], how="semi")
ol = ol.group_by("team", "season", "gsis_id").agg(n=c("offense_snaps").sum()).sort(["team", "season", "n", "gsis_id"], descending=[False, False, True, False]).group_by("team", "season", maintain_order=True).head(5)
five = {(t, s): set(d["gsis_id"]) for (t, s), d in ol.partition_by("team", "season", as_dict=True).items()}
backs = {(r["team"], r["season"]): r["gsis_id"] for r in back.iter_rows(named=True)}
main_qb = {}
main_hc = {}
for (t, s), gs in games.items():
    q = [g["qb_id"] for g in gs]
    main_qb[(t, s)] = max(sorted(set(q), key=str), key=q.count)
    h = [g["coach"] for g in gs]
    main_hc[(t, s)] = max(sorted(set(h), key=str), key=h.count)
rows = []
for t, s in sorted(backs):
    if (t, s - 1) not in backs or s < FIRST + 1:
        continue
    same_back = backs[(t, s)] == backs[(t, s - 1)]
    kept = len(five[(t, s)] & five[(t, s - 1)])
    role = "same back, new line" if same_back and kept <= 2 else "same line, new back" if (not same_back) and kept >= 4 else "neither"
    clean = main_qb[(t, s)] == main_qb[(t, s - 1)] and main_hc[(t, s)] == main_hc[(t, s - 1)]
    rows.append({"team": t, "season": s, "role": role, "linemen_kept": kept, "same_back": same_back, "back": name.get(backs[(t, s)]), "clean": clean})
f = pl.DataFrame(rows)
f.write_csv(HERE / "seasons_changes.csv")

# ---------------------------------------------------------------- E and G: listed only
rules = [(2012, "modified overtime applied to the regular season"), (2015, "extra point moved back to the 15-yard line"), (2016, "kickoff touchback moved to the 25"), (2017, "overtime cut to 10 minutes"),
         (2018, "new kickoff alignment; helmet-lowering foul; new catch rule"), (2019, "pass interference reviewable (one season)"), (2023, "fair catch on a kickoff comes out to the 25"), (2024, "dynamic kickoff; hip-drop tackle banned")]
listed = [{"kind": "E", "season": s, "team": "all", "who": w, "source": "hand list from memory, not verified on disk"} for s, w in rules]
ct = pl.read_parquet(zone("raw") / "nflverse" / "contracts" / "historical_contracts.parquet", columns=["gsis_id", "player", "season_history"])
ct = ct.drop_nulls(["gsis_id", "season_history"]).unique("gsis_id", keep="first", maintain_order=True).explode("season_history").unnest("season_history")
ct = ct.filter(c("year").str.contains(r"^\d{4}$")).with_columns(y=c("year").cast(pl.Int32)).filter(c("y") <= LAST)
ct = ct.group_by("gsis_id", "y").agg(g=c("guaranteed_salary").fill_null(0).max(), recorded=c("guaranteed_salary").is_not_null().any(), player=c("player").first(), tm=c("team").first()).sort("gsis_id", "y")
ct = ct.with_columns(pg=c("g").shift(1).over("gsis_id"), py=c("y").shift(1).over("gsis_id"))
for r in ct.filter((c("y") >= 2012) & c("recorded") & (c("g") == 0) & (c("pg") > 0) & (c("py") == c("y") - 1)).sort("y", "gsis_id").iter_rows(named=True):
    listed.append({"kind": "G", "season": r["y"], "team": r["tm"], "who": r["player"], "source": "contracts season_history: first season with no guaranteed salary"})
pl.DataFrame(listed).write_csv(HERE / "listed.csv")

# ---------------------------------------------------------------- counts
flat = out.filter(c("kind") != "other")
counts = flat.group_by("kind", "role").agg(all=pl.len(), gradeable=c("graded").sum(), clean=(c("graded") & c("clean")).sum(), clean_zero_others=(c("graded") & c("clean_strict")).sum(),
                                           first=c("season").min(), last=c("season").max())
fc = f.filter(c("role") != "neither").group_by("role").agg(all=pl.len(), gradeable=pl.len(), clean=c("clean").sum(), clean_zero_others=c("clean").sum(), first=c("season").min(), last=c("season").max()).with_columns(kind=pl.lit("F"))
lc = pl.DataFrame(listed).group_by("kind").agg(all=pl.len(), first=c("season").min(), last=c("season").max()).with_columns(role=pl.lit("listed only"))
counts = pl.concat([counts, fc, lc], how="diagonal_relaxed").sort("kind", "role")
counts.write_csv(HERE / "counts.csv")
pl.Config.set_tbl_rows(60)
print(counts)
print(out.filter(c("kind") == "other").group_by("role", "reason").len().sort("role", "reason"))
print("listed-only reasons for QB and starters:", out.group_by("reason").len().sort("reason").rows())
