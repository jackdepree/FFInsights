# ruff: noqa: E501
"""N30, H333: do some stars' numbers lean on their teammates? (N30_METHOD.md)

    python projects/retro/batches/n30_h333.py visible   # smallest visible gap; no real gap is computed
    python projects/retro/batches/n30_h333.py fake      # second run (offense links): fake dates and planted 15%
    python projects/retro/batches/n30_h333.py run       # second run (offense links): the real gap
    python projects/retro/batches/n30_h333.py names     # the CEO's five, after the verdict
"""

from __future__ import annotations

import sys
from collections import defaultdict

import numpy as np
import polars as pl

from n30_common import DEF, FIRST, HERE, LAST, SEED, World, c, part, pct_rank, saved_values, team

CAP = 15.0
RECEIVER, BACK = ("WR", "TE"), ("RB",)
RUSH = ("interior", "edge")
LINKS = {"WR": ("QB", "receiver"), "TE": ("QB", "receiver"), "RB": ("QB", "lineman"), "interior": ("rusher",), "edge": ("rusher",)}
KIND = {"WR": "rec", "TE": "rec", "RB": "run", "interior": "rush", "edge": "rush"}
MIN_CH = {"rec": 5, "run": 10, "rush": 25}
MIN_USUAL = {"rec": 20, "run": 40, "rush": 100}
CEO = ["Jahmyr Gibbs", "James Cook", "Ja'Marr Chase", "Jalen Carter", "Boye Mafe"]

W = World()
VALUE = saved_values()

# ---------------------------------------------------------------- per player-game numbers
STATS = ["passing_yards", "passing_tds", "passing_interceptions", "rushing_yards", "rushing_tds", "receiving_yards", "receiving_tds", "carries", "targets", "def_tackles_solo", "def_tackle_assists",
         "def_sacks", "def_tackles_for_loss", "def_qb_hits", "def_interceptions", "def_pass_defended", "def_fumbles_forced", "def_tds"]
st = part("player_game", "stats", ["gsis_id", "game_id", *STATS]).with_columns([c(x).cast(pl.Float64).fill_null(0) for x in STATS])
st = st.drop_nulls("gsis_id").unique(["gsis_id", "game_id"], keep="first", maintain_order=True)
STAT = {(r["gsis_id"], r["game_id"]): r for r in st.iter_rows(named=True)}

pbp = part("play", "pbp", ["game_id", "play_id", "posteam", "defteam", "season_type", "qb_dropback", "two_point_attempt"])
drop = pbp.filter((c("season_type") == "REG") & (c("qb_dropback") == 1) & (c("two_point_attempt").fill_null(0) == 0)).with_columns(play_id=c("play_id").cast(pl.Int64), posteam=team(c("posteam")), defteam=team(c("defteam")))
pa = part("play", "participation", ["game_id", "play_id", "defense_players"]).with_columns(play_id=c("play_id").cast(pl.Int64))
snaps = drop.join(pa, on=["game_id", "play_id"], how="inner").filter(c("defense_players").is_not_null() & (c("defense_players") != ""))
snaps = snaps.select("game_id", g=c("defense_players").str.split(";")).explode("g").group_by("g", "game_id").len()
PASS = {(g, game): n for g, game, n in snaps.iter_rows()}
DROPBACKS = {(game, t): n for game, t, n in drop.group_by("game_id", "posteam").len().iter_rows()}

REG = W.sched.filter(c("game_type") == "REG")
INFO = {(r["game_id"], r["team"]): r for r in REG.iter_rows(named=True)}
TEAM_GAMES: dict[tuple[str, int], list[dict]] = defaultdict(list)
for r in REG.iter_rows(named=True):
    TEAM_GAMES[(r["team"], r["season"])].append(r)

# the games each player played, per season, in week order: (week, game_id, team)
PLAYED: dict[tuple[str, int], list] = defaultdict(list)
for (game, t), rows in sorted(W.box.items()):
    i = INFO.get((game, t))
    if i:
        for g in sorted(rows):
            r = rows[g]
            if (r["offense_snaps"] or 0) > 0 or (r["defense_snaps"] or 0) > 0:
                PLAYED[(g, i["season"])].append((i["week"], game, t))
for v in PLAYED.values():
    v.sort()


def side_of(group: str) -> str:
    return "defense" if group in RUSH else "offense"


def share(g: str, game: str, t: str, side: str) -> float:
    return W.box[(game, t)][g][f"{side}_pct"] or 0.0


def group_of(g: str, season: int, games: list) -> str | None:
    """WR, TE, RB, interior, edge or None; an OLB is edge only if he rushes (1.5%+ sacks and hits a pass snap)."""
    pos = W.pos.get((g, season)) or W.pos.get((g, season - 1))
    if not pos:
        return None
    broad, depth = pos
    if broad in ("WR", "TE", "RB"):
        return broad
    if broad == "DL":
        return "interior" if depth in ("DT", "NT") else "edge"
    if broad == "LB" and depth == "OLB":
        n = sum(PASS.get((g, game), 0) for _, game, _ in games)
        hits = sum(STAT[(g, game)]["def_sacks"] + STAT[(g, game)]["def_qb_hits"] for _, game, _ in games if (g, game) in STAT)
        return "edge" if n and hits / n >= 0.015 else None
    return None


def box_score(r: dict, group: str) -> float:
    if group in RUSH:
        return (r["def_tackles_solo"] + 0.5 * r["def_tackle_assists"] + 4 * r["def_sacks"] + r["def_tackles_for_loss"] + r["def_qb_hits"] + 6 * r["def_interceptions"]
                + 1.5 * r["def_pass_defended"] + 3 * r["def_fumbles_forced"] + 6 * r["def_tds"])
    return r["passing_yards"] / 25 + 4 * r["passing_tds"] - 2 * r["passing_interceptions"] + (r["rushing_yards"] + r["receiving_yards"]) / 10 + 6 * (r["rushing_tds"] + r["receiving_tds"])


_pools: dict = {}


def pool(season: int, week: int) -> dict[str, dict[str, tuple[float, float | None]]]:
    """group -> gsis -> (box rank, value rank) among starters: season-1 plus season before `week`."""
    if (season, week) not in _pools:
        window = {}
        for (g, s), v in PLAYED.items():
            if s == season - 1 or (s == season and v[0][0] < week):
                window.setdefault(g, []).extend(x for x in v if s == season - 1 or x[0] < week)
        latest = season if week > 1 else season - 1
        lead: dict[str, tuple[float, str]] = {}
        for (g, s), v in PLAYED.items():
            if s != latest:
                continue
            carries = defaultdict(float)
            for w, game, t in v:
                if s < season or w < week:
                    carries[t] += STAT[(g, game)]["carries"] if (g, game) in STAT else 0
            pos = W.pos.get((g, s))
            if pos and pos[0] == "RB":
                for t, n in carries.items():
                    if n > 0 and (t not in lead or (n, g) > lead[t]):
                        lead[t] = (n, g)
        leads = {g for _, g in lead.values()}
        boxes: dict[str, dict[str, float]] = defaultdict(dict)
        for g in sorted(window):
            games = sorted(window[g])
            if len(games) < 4:
                continue
            group = group_of(g, season, games)
            if group is None:
                continue
            mean_share = np.mean([share(g, game, t, side_of(group)) for _, game, t in games])
            if mean_share < 0.5 and not (group == "RB" and g in leads):
                continue
            boxes[group][g] = float(np.mean([box_score(STAT[(g, game)], group) if (g, game) in STAT else 0.0 for _, game, _ in games]))
        out = {}
        for group, vals in boxes.items():
            br = pct_rank(vals)
            vr: dict = {}
            for source in ("war", "voe"):
                have = {g: VALUE[(g, season - 1)][1] for g in vals if (g, season - 1) in VALUE and VALUE[(g, season - 1)][0] == source}
                if have:
                    vr.update(pct_rank(have))
            out[group] = {g: (br[g], vr.get(g)) for g in vals}
        _pools[(season, week)] = out
    return _pools[(season, week)]


def classify(g: str, season: int, week: int, group: str) -> str | None:
    r = pool(season, week).get(group, {}).get(g)
    if r is None or r[0] < 0.75 or r[1] is None:
        return None
    box, value = r
    if value <= box - 0.20:
        return "leaner"
    return "full" if value >= 0.75 else None


# ---------------------------------------------------------------- what each opponent allowed, game by game
allowed: dict[tuple[str, str, int], dict[str, tuple[float, float]]] = defaultdict(dict)  # (kind, team, season) -> game -> (num, chances)
for (game, t), rows in sorted(W.box.items()):
    i = INFO.get((game, t))
    if not i:
        continue
    opp, s = i["opponent"], i["season"]
    mine = [(g, STAT[(g, game)]) for g in sorted(rows) if (g, game) in STAT]
    # offense of t: allowed by the opponent's defense
    allowed[("rec", opp, s)][game] = (sum(r["receiving_yards"] for _, r in mine), sum(r["targets"] for _, r in mine))
    rbs = [r for g, r in mine if (rows[g]["position"] == "RB")]
    allowed[("run", opp, s)][game] = (sum(r["rushing_yards"] for r in rbs), sum(r["carries"] for r in rbs))
    # defense of t: what the opponent's offense allowed to it
    allowed[("rush", opp, s)][game] = (sum(r["def_sacks"] + r["def_qb_hits"] for _, r in mine), DROPBACKS.get((game, opp), 0))
TOTAL = {k: (sum(a for a, _ in v.values()), sum(b for _, b in v.values())) for k, v in allowed.items()}
LEAGUE: dict[tuple[str, int], float] = {}
for kind in ("rec", "run", "rush"):
    for s in range(FIRST, LAST + 1):
        a = sum(v[0] for k, v in TOTAL.items() if k[0] == kind and k[2] == s)
        b = sum(v[1] for k, v in TOTAL.items() if k[0] == kind and k[2] == s)
        LEAGUE[(kind, s)] = a / b


def game_numbers(g: str, game: str, t: str, kind: str) -> tuple[float, float, float]:
    """(opponent-held numerator, chances, raw numerator) of one player-game."""
    r = STAT.get((g, game))
    if kind == "rec":
        num, ch = (r["receiving_yards"], r["targets"]) if r else (0.0, 0.0)
    elif kind == "run":
        num, ch = (r["rushing_yards"], r["carries"]) if r else (0.0, 0.0)
    else:
        num, ch = (r["def_sacks"] + r["def_qb_hits"]) if r else 0.0, PASS.get((g, game), 0)
    i = INFO[(game, t)]
    key = (kind, i["opponent"], i["season"])
    a, b = TOTAL[key]
    ga, gb = allowed[key].get(game, (0.0, 0.0))
    opp = (a - ga) / (b - gb) if b - gb > 0 else LEAGUE[(kind, i["season"])]
    return num - (opp - LEAGUE[(kind, i["season"])]) * ch, float(ch), float(num)


# ---------------------------------------------------------------- key teammates and who was out
on_roster: dict[tuple[str, int], set] = defaultdict(set)  # (team, season) -> gsis
game_roster: dict[tuple[str, str], set] = defaultdict(set)  # (game, team) -> gsis
status = part("roster_week", "status", ["gsis_id", "game_id", "team"]).with_columns(team=team(c("team")))
for g, game, t in [*W.roster.select("gsis_id", "game_id", "team").iter_rows(), *status.select("gsis_id", "game_id", "team").iter_rows()]:
    game_roster[(game, t)].add(g)
    on_roster[(t, int(game[:4]))].add(g)

_keys: dict = {}


def key_teammates(t: str, season: int) -> dict:
    if (t, season) not in _keys:
        games = [x for s in (season - 1, season) for x in TEAM_GAMES.get((t, s), [])]
        acc: dict = defaultdict(lambda: {"n": 0, "off": 0.0, "def": 0.0, "tgt": 0.0, "list": []})
        for x in games:
            for g, r in sorted(W.box[(x["game_id"], t)].items()):
                if (r["offense_snaps"] or 0) + (r["defense_snaps"] or 0) <= 0:
                    continue
                a = acc[g]
                a["n"] += 1
                a["off"] += r["offense_pct"] or 0.0
                a["def"] += r["defense_pct"] or 0.0
                a["tgt"] += r["targets"] or 0
                a["list"].append((x["week"], x["game_id"], t))
        here = {g: a for g, a in acc.items() if a["n"] >= 4 and g in on_roster[(t, season)]}
        broad = {g: (W.pos.get((g, season)) or W.pos.get((g, season - 1)) or (None, None))[0] for g in here}
        recv = sorted((g for g in here if broad[g] in RECEIVER), key=lambda g: (-here[g]["tgt"] / here[g]["n"], g))[:3]
        line = sorted(g for g in here if broad[g] == "OL" and here[g]["off"] / here[g]["n"] >= 0.5)
        rush = sorted(g for g in here if broad[g] in ("DL", "LB") and here[g]["def"] / here[g]["n"] >= 0.5 and group_of(g, season, here[g]["list"]) in RUSH)
        starts = defaultdict(int)
        for x in TEAM_GAMES[(t, season)]:
            if x["qb_id"]:
                starts[x["qb_id"]] += 1
        qb = sorted(starts, key=lambda q: (-starts[q], q))[:1]
        _keys[(t, season)] = {"receiver": recv, "lineman": line, "rusher": rush, "QB": qb}
    return _keys[(t, season)]


def state(star: str, t: str, season: int, week: int, link: str) -> tuple[str | None, list[str]]:
    """"out", "in" or None (dropped) for the link in this game, and who was out."""
    gs = W.games[(t, season)]
    i = next(j for j, x in enumerate(gs) if x["week"] == week)
    gm = gs[i]
    out, unclear = [], False
    for k in key_teammates(t, season)[link]:
        if k == star:
            continue
        here = gm["qb_id"] == k if link == "QB" else W.played(t, gm, k, "defense" if link == "rusher" else "offense")
        if here:
            continue
        if W.out_why(k, t, season, i):
            out.append(k)
        elif link == "QB" or k not in game_roster[(gm["game_id"], t)]:
            unclear = True
    if out:
        return "out", out
    return (None, out) if unclear else ("in", out)


# ---------------------------------------------------------------- units
def build() -> list[dict]:
    units = []
    for g, season in sorted(PLAYED):
        if season <= FIRST:
            continue
        games = PLAYED[(g, season)]
        group = group_of(g, season, sorted(PLAYED.get((g, season - 1), []) + games))
        if group is None:
            continue
        # cheap screen: a top-quarter box score at some week of the season
        if not any(pool(season, w).get(group, {}).get(g, (0, None))[0] >= 0.75 for w, _, _ in games):
            continue
        kind, side = KIND[group], side_of(group)
        for link in LINKS[group]:
            rows, who = [], set()
            for week, game, t in games:
                if not (W.box[(game, t)][g][f"{side}_snaps"] or 0) > 0:
                    continue
                s, outs = state(g, t, season, week, link)
                if s:
                    adj, ch, raw = game_numbers(g, game, t, kind)
                    rows.append((week, s == "out", adj, ch, raw))
                    who |= set(outs)
            if not any(r[1] for r in rows):
                continue
            first = min(r[0] for r in rows if r[1])
            grp = classify(g, season, first, group)
            prior = [game_numbers(g, game, t, kind) for _, game, t in PLAYED.get((g, season - 1), [])]
            units.append({"gsis": g, "name": W.name.get(g, g), "season": season, "group": group, "link": link, "kind": kind, "status": grp, "first_out": first,
                          "out": np.array([r[1] for r in rows]), "num": np.array([r[2] for r in rows]), "ch": np.array([r[3] for r in rows]), "raw": np.array([r[4] for r in rows]),
                          "prior": (sum(p[0] for p in prior), sum(p[1] for p in prior)), "who": sorted(W.name.get(k, k) for k in who)})
    return units


def delta(u: dict, out: np.ndarray, num: np.ndarray | None = None) -> tuple[float, float] | None:
    """(delta as a share of usual rate, weight), or None if the unit lacks chances."""
    num = u["num"] if num is None else num
    ch, inn = u["ch"], ~out
    n_out, n_in = int(out.sum()), int(inn.sum())
    c_out, c_in = ch[out].sum(), ch[inn].sum()
    lo = MIN_CH[u["kind"]]
    if n_out == 0 or n_in < 3 or c_out < lo or c_in < lo or u["prior"][1] + c_in < MIN_USUAL[u["kind"]]:
        return None
    usual = (u["prior"][0] + num[inn].sum()) / (u["prior"][1] + c_in)
    if usual <= 0:
        return None
    return (num[out].sum() / c_out - num[inn].sum() / c_in) / usual, n_out * n_in / (n_out + n_in)


# ---------------------------------------------------------------- the gap
GROUPS = ["WR", "TE", "RB", "interior", "edge"]


def matrix(res: list[tuple[dict, float, float]]) -> np.ndarray:
    """players x (group x leaner/full x (weight*delta, weight))."""
    players = sorted({u["gsis"] for u, _, _ in res})
    at = {p: i for i, p in enumerate(players)}
    m = np.zeros((len(players), len(GROUPS), 2, 2))
    for u, d, w in res:
        m[at[u["gsis"]], GROUPS.index(u["group"]), 0 if u["status"] == "leaner" else 1] += (w * d, w)
    return m


def gap_of(sums: np.ndarray) -> np.ndarray:
    """sums: (..., group, 2, 2) -> leaners less full stars within group, weighted by the leaners' weight."""
    wd, w = sums[..., 0], sums[..., 1]
    ok = (w[..., 0] > 0) & (w[..., 1] > 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        d = wd / np.where(w > 0, w, np.nan)
    diff = np.where(ok, d[..., 0] - d[..., 1], 0.0)
    W_ = np.where(ok, w[..., 0], 0.0)
    return (diff * W_).sum(-1) / W_.sum(-1)


def estimate(res, reps: int = 2000, seed: int = SEED) -> dict:
    """Pooled gap in percent, its 90% interval and SE, resampled by player."""
    m = matrix(res)
    n = m.shape[0]
    counts = np.random.default_rng(seed).multinomial(n, np.full(n, 1 / n), size=reps)
    boot = gap_of(np.tensordot(counts, m, axes=1))
    boot = boot[np.isfinite(boot)]
    total = m.sum(0)
    means = {}
    for k, name in ((0, "leaner"), (1, "full")):
        w = total[:, k, 1].sum()
        means[name] = 100 * total[:, k, 0].sum() / w if w else np.nan
    return {"gap": 100 * float(gap_of(total)), "lo": 100 * float(np.quantile(boot, 0.05)), "hi": 100 * float(np.quantile(boot, 0.95)), "se": 100 * float(boot.std()), "players": n, **means}


def results(units, labels=None, nums=None) -> list:
    out = []
    for i, u in enumerate(units):
        if u["status"] is None:
            continue
        lab = u["out"] if labels is None else labels[i]
        if lab is None:
            continue
        r = delta(u, lab, None if nums is None else nums[i])
        if r:
            out.append((u, *r))
    return out


def visible(units, link: str | None, draws: int = 500) -> dict:
    """Smallest visible gap from circular shifts of each unit's out/in labels. No real gap is computed."""
    sub = [u for u in units if u["status"] and (link is None or u["link"] == link)]
    rng = np.random.default_rng(SEED)
    gaps, ses = [], []
    for k in range(draws):
        labels = [np.roll(u["out"], int(rng.integers(1, len(u["out"])))) if len(u["out"]) > 1 else u["out"] for u in sub]
        res = results(sub, labels)
        g = 100 * float(gap_of(matrix(res).sum(0)))
        gaps.append(g)
        if k < 100:
            ses.append(estimate(res, reps=500, seed=SEED + k)["se"])
    spread, se = float(np.std(gaps)), float(np.median(ses))
    return {"spread_se": round(spread, 2), "cluster_se": round(se, 2), "smallest_visible": round(2.49 * max(spread, se), 1)}


def counts(units) -> pl.DataFrame:
    rows = [{"link": u["link"], "group": u["group"], "status": u["status"], "player": u["gsis"], "usable": delta(u, u["out"]) is not None, "out_games": int(u["out"].sum()), "games": len(u["out"])} for u in units if u["status"]]
    d = pl.DataFrame(rows).filter(c("usable"))
    return d.group_by("link", "status").agg(units=pl.len(), players=c("player").n_unique(), out_games=c("out_games").sum(), games=c("games").sum()).sort("link", "status")


def names() -> None:
    """The CEO's five, season by season and link by link. Read after the verdict; decides nothing."""
    rows = []
    for name in CEO:
        ids = sorted({g for g, s in PLAYED if W.name.get(g) == name})
        for g in ids:
            for season in sorted(s for k, s in PLAYED if k == g and s > FIRST):
                games = PLAYED[(g, season)]
                group = group_of(g, season, sorted(PLAYED.get((g, season - 1), []) + games))
                if group is None:
                    rows.append({"name": name, "season": season, "group": "not placed"})
                    continue
                kind, side = KIND[group], side_of(group)
                for link in LINKS[group]:
                    played = []
                    for week, game, t in games:
                        if (W.box[(game, t)][g][f"{side}_snaps"] or 0) > 0:
                            st_, outs = state(g, t, season, week, link)
                            if st_:
                                adj, ch, raw = game_numbers(g, game, t, kind)
                                played.append((week, st_ == "out", adj, ch, raw, outs))
                    out = [x for x in played if x[1]]
                    inn = [x for x in played if not x[1]]
                    week = min((x[0] for x in out), default=max((w for w, _, _ in games), default=1))
                    box, value = pool(season, week).get(group, {}).get(g, (None, None))
                    rate = lambda xs, k: sum(x[k] for x in xs) / sum(x[3] for x in xs) if sum(x[3] for x in xs) else None  # noqa: E731
                    rows.append({"name": name, "season": season, "group": group, "link": link, "box_rank": box, "value_rank": value, "star": classify(g, season, week, group) or "neither",
                                 "out_games": len(out), "in_games": len(inn), "out_chances": sum(x[3] for x in out), "in_chances": sum(x[3] for x in inn),
                                 "rate_out": rate(out, 4), "rate_in": rate(inn, 4), "held_out": rate(out, 2), "held_in": rate(inn, 2), "who": "; ".join(sorted({W.name.get(k, k) for x in out for k in x[5]}))})
    d = pl.DataFrame(rows, infer_schema_length=None)
    d.write_csv(HERE / "n30_h333_names.csv", float_precision=3)
    pl.Config.set_tbl_cols(20)
    pl.Config.set_tbl_width_chars(250)
    pl.Config.set_tbl_rows(80)
    pl.Config.set_fmt_str_lengths(60)
    print(d)


# ---------------------------------------------------------------- second run: offense links only
OFFENSE = ("QB", "receiver", "lineman")
PLANT = 0.15


def planted(u: dict, out: np.ndarray) -> np.ndarray:
    """The unit's numerators with 15% of usual rate taken off its out games (leaners only)."""
    inn = ~out
    den = u["prior"][1] + u["ch"][inn].sum()
    if u["status"] != "leaner" or den <= 0:
        return u["num"]
    usual = (u["prior"][0] + u["num"][inn].sum()) / den
    return np.where(out, u["num"] - PLANT * usual * u["ch"], u["num"])


def fake(units, draws: int = 500) -> None:
    """Fake out blocks among each unit's in games only."""
    sub = [u for u in units if u["status"] and u["link"] in OFFENSE]
    rng = np.random.default_rng(SEED)
    gaps, cleared, found, planted_gaps = [], 0, 0, []
    for k in range(draws):
        fk, labels = [], []
        for u in sub:
            keep = ~u["out"]
            n = int(keep.sum())
            size = min(int(u["out"].sum()), n - 3)
            if size < 1:
                continue
            start = int(rng.integers(0, n - size + 1))
            lab = np.zeros(n, dtype=bool)
            lab[start : start + size] = True
            fk.append({**u, **{key: u[key][keep] for key in ("num", "ch", "raw")}, "out": lab})
            labels.append(lab)
        e = estimate(results(fk, labels), seed=SEED + k)
        gaps.append(e["gap"])
        cleared += e["hi"] < 0 or e["lo"] > 0
        p = estimate(results(fk, labels, [planted(u, lab) for u, lab in zip(fk, labels)]), seed=SEED + k)
        planted_gaps.append(p["gap"])
        found += p["hi"] < 0
    r = {"draws": draws, "cleared_share": cleared / draws, "mean_fake_gap": float(np.mean(gaps)), "planted_found_share": found / draws, "mean_planted_gap": float(np.mean(planted_gaps))}
    print(r)
    pl.DataFrame([r]).write_csv(HERE / "n30_h333_fake.csv", float_precision=3)


def own_changes(res, reps: int = 2000) -> dict:
    """Leaners' and full stars' own change, both weighted over positions by the leaners' weight, so leaner - full = gap."""
    m = matrix(res)
    n = m.shape[0]
    counts = np.random.default_rng(SEED).multinomial(n, np.full(n, 1 / n), size=reps)

    def both(sums):
        wd, w = sums[..., 0], sums[..., 1]
        ok = (w[..., 0] > 0) & (w[..., 1] > 0)
        with np.errstate(invalid="ignore", divide="ignore"):
            d = wd / np.where(w > 0, w, np.nan)
        lw = np.where(ok, w[..., 0], 0.0)
        return [np.where(ok, d[..., k], 0.0) for k in (0, 1)], lw

    out = {}
    (bd, bw), (td, tw) = both(np.tensordot(counts, m, axes=1)), both(m.sum(0))
    for k, name in ((0, "leaner"), (1, "full")):
        boot = (bd[k] * bw).sum(-1) / bw.sum(-1)
        boot = boot[np.isfinite(boot)]
        out[name] = 100 * float((td[k] * tw).sum() / tw.sum())
        out[f"{name}_lo"] = 100 * float(np.quantile(boot, 0.05))
        out[f"{name}_hi"] = 100 * float(np.quantile(boot, 0.95))
    return out


def run(units) -> None:
    rows = []
    for link in (None, *OFFENSE):
        sub = [u for u in units if u["status"] and u["link"] in (OFFENSE if link is None else (link,))]
        res = results(sub)
        e = estimate(res)
        shifted = estimate(results(sub, [u["out"] for u in sub], [planted(u, u["out"]) for u in sub]))
        n = {s: [x for x in res if x[0]["status"] == s] for s in ("leaner", "full")}
        rows.append({"row": link or "pooled", "gap": e["gap"], "lo": e["lo"], "hi": e["hi"], **own_changes(res), "planted_moves_by": shifted["gap"] - e["gap"], "players": e["players"],
                     **{f"{s}_units": len(v) for s, v in n.items()}, **{f"{s}_players": len({x[0]["gsis"] for x in v}) for s, v in n.items()}, **{f"{s}_out_games": int(sum(x[0]["out"].sum() for x in v)) for s, v in n.items()}})
    d = pl.DataFrame(rows)
    d.write_csv(HERE / "n30_h333_effect.csv", float_precision=3)
    pl.Config.set_tbl_cols(30)
    pl.Config.set_tbl_width_chars(300)
    print(d)


def main(mode: str) -> None:
    pl.Config.set_tbl_rows(60)
    if mode == "names":
        names()
        return
    units = build()
    if mode == "fake":
        fake(units)
    elif mode == "run":
        run(units)
    elif mode == "visible":
        ct = counts(units)
        print(ct)
        ct.write_csv(HERE / "n30_h333_counts.csv")
        rows = []
        for link in (None, "QB", "receiver", "lineman", "rusher"):
            r = {"row": link or "pooled", **visible(units, link), "cap": CAP}
            rows.append(r)
            print(r, flush=True)
        # looked for after seeing the pooled number; decides nothing
        r = {"row": "offense links only (looked for after)", **visible([u for u in units if u["link"] != "rusher"], None), "cap": CAP}
        rows.append(r)
        print(r, flush=True)
        pl.DataFrame(rows).write_csv(HERE / "n30_h333_visible.csv")


if __name__ == "__main__":
    main(sys.argv[1])
