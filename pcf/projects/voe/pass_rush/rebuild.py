"""The main number again, written apart from core.py and from the raw files: movers' mean
correlation with their next hit-or-sack and pressure rates, `v4` against `plain` and `press`, and
the two differences. Nothing of 2025 is opened. `python .../rebuild.py > .../rebuild.txt`"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(os.environ["PCF_DATA_DIR"])
RAW = DATA / "raw/nflverse"
WEIGHTS = {"sack_player_id": 1.0, "half_sack_1_player_id": 0.5, "half_sack_2_player_id": 0.5, "qb_hit_1_player_id": 1.0, "qb_hit_2_player_id": 1.0}
GROUP = {**dict.fromkeys(["DE", "DT", "NT", "DL"], "DL"), **dict.fromkeys(["OLB", "ILB", "MLB", "LB"], "LB"), **dict.fromkeys(["CB", "SS", "FS", "S", "DB"], "DB"),
         "QB": "QB", "RB": "RB", "FB": "RB", "HB": "RB", "WR": "WR", "TE": "TE", **dict.fromkeys(["T", "G", "C", "OL", "OT", "OG", "LT", "RT", "LG", "RG"], "OL")}  # fmt: skip
OLD_TEAMS = {"OAK": "LV", "SD": "LAC", "STL": "LA"}


def parquet(folder: Path, columns: list[str]) -> pd.DataFrame:
    return pd.concat([pd.read_parquet(f, columns=columns) for f in sorted(folder.glob("**/*.parquet"))])


def season(s: int) -> pd.DataFrame:
    """One row per defender: pass snaps, group, main team, position, sacks-and-hits credit, hit-or-sack plays, pressures."""
    p = parquet(RAW / f"pbp/season={s}", ["game_id", "play_id", "season_type", "play_type", "two_point_attempt", "posteam", "defteam", "epa", *WEIGHTS])
    p = p[(p.season_type == "REG") & p.play_type.isin(["run", "pass"]) & (p.two_point_attempt == 0) & p.posteam.notna() & p.epa.notna()].copy()
    p["play_id"] = p.play_id.astype("int64")
    p["defteam"] = p.defteam.replace(OLD_TEAMS)
    on = parquet(DATA / f"tables/player_play/on_field/season={s}", ["game_id", "play_id", "side", "gsis_id", "position"])
    on = on[(on.side == "defense") & on.gsis_id.notna()].drop_duplicates(["game_id", "play_id", "gsis_id"]).copy()
    on["play_id"] = on.play_id.astype("int64")
    on["group"] = on.position.map(GROUP)
    on = on[on.group.notna()].merge(p[["game_id", "play_id", "play_type", "defteam"]], on=["game_id", "play_id"])
    mode = lambda col, d: d.groupby(["gsis_id", col]).size().reset_index(name="k").sort_values(["gsis_id", "k", col], ascending=[True, False, True]).drop_duplicates("gsis_id").set_index("gsis_id")[col]  # noqa: E731
    group = mode("group", on)
    pas = on[on.play_type == "pass"]
    men = pas.groupby("gsis_id").size().to_frame("n")
    men["group"] = group
    men["position"] = mode("position", pas)
    team = pas.groupby(["gsis_id", "defteam"]).size().reset_index(name="k").sort_values(["gsis_id", "k", "defteam"]).drop_duplicates("gsis_id", keep="last")
    men["team"] = team.set_index("gsis_id").defteam
    games = pas[["gsis_id", "game_id"]].drop_duplicates()

    pp = p[p.play_type == "pass"]
    long = pd.concat([pp[["game_id", "play_id", k]].rename(columns={k: "gsis_id"}).assign(w=w) for k, w in WEIGHTS.items()]).dropna(subset=["gsis_id"])
    per_play = long.groupby(["gsis_id", "game_id", "play_id"]).w.sum().reset_index()
    by_game = per_play.groupby(["gsis_id", "game_id"]).agg(v4=("w", "sum"), hs=("w", "size")).reset_index()
    g = games.merge(by_game, on=["gsis_id", "game_id"], how="left").fillna({"v4": 0, "hs": 0})
    ids = pd.read_parquet(RAW / "players/players.parquet", columns=["gsis_id", "pfr_id", "weight"]).dropna(subset=["gsis_id"]).drop_duplicates("gsis_id")
    g = g.merge(ids, on="gsis_id", how="left")
    pfr = parquet(RAW / f"pfr_week_def/season={s}", ["game_id", "pfr_player_id", "def_pressures"]).dropna(subset=["pfr_player_id"])
    pfr = pfr.groupby(["game_id", "pfr_player_id"]).def_pressures.sum().reset_index().rename(columns={"pfr_player_id": "pfr_id"})
    g = g.merge(pfr, on=["game_id", "pfr_id"], how="left")
    g["pfr"] = np.where(g.pfr_id.isna(), np.nan, g.def_pressures.fillna(0))
    g["hs_with_pfr"] = np.where(g.pfr.notna(), g.hs, 0)
    ratio = g.hs_with_pfr.sum() / g.pfr.sum()
    has = g.pfr.notna()
    g["plain"] = np.where(has, 0.5 * g.hs + 0.5 * g.pfr.fillna(0) * ratio, g.hs)
    g["press"] = np.where(has, g.pfr.fillna(0) * ratio, g.hs)
    men = men.join(g.groupby("gsis_id")[["v4", "hs", "plain", "press"]].sum())
    men["pfr"] = g.groupby("gsis_id").pfr.sum(min_count=1)
    men = men.join(ids.set_index("gsis_id").weight)
    for v in ("v4", "plain", "press"):
        rate = men.groupby("group")[v].sum() / men.groupby("group").n.sum()
        men[f"val_{v}"] = (men[v] - men.group.map(rate) * men.n) / (men.n + 300)
    interior = men.position.isin(["DT", "NT"]) | ((men.position == "DE") & (men.weight >= 280))
    edge = ~interior & ((men.position == "DE") | ((men.position == "OLB") & (men.weight >= 240)))
    men["grp"] = np.select([interior, edge], ["interior", "edge"], default="")
    return men.assign(season=s).reset_index()


def main() -> None:
    men = pd.concat([season(s) for s in range(2018, 2025)], ignore_index=True)
    front = men[(men.grp != "") & (men.n >= 150)]
    now = front[front.season <= 2023].copy()
    for v in ("v4", "plain", "press"):
        k = now.groupby(["season", "grp"])[f"val_{v}"]
        now[f"z_{v}"] = (now[f"val_{v}"] - k.transform("mean")) / k.transform("std")
    nxt = men[(men.n >= 150) & men.pfr.notna()]
    nxt = pd.DataFrame({"gsis_id": nxt.gsis_id, "season": nxt.season - 1, "team1": nxt.team, "y_hs": nxt.hs / nxt.n, "y_pfr": nxt.pfr / nxt.n})
    x = now.merge(nxt, on=["gsis_id", "season"])
    for y in ("y_hs", "y_pfr"):
        k = x.groupby(["season", "grp"])[y]
        x[y] = (x[y] - k.transform("mean")) / k.transform("std")
    mv = x[x.team != x.team1]
    print(f"pairs {len(x)}, movers {len(mv)}")
    r = {v: np.mean([np.corrcoef(mv[f"z_{v}"], mv[y])[0, 1] for y in ("y_hs", "y_pfr")]) for v in ("v4", "plain", "press")}
    print("movers, mean r: " + ", ".join(f"{v} {a:.3f}" for v, a in r.items()))
    print(f"plain less v4 {r['plain'] - r['v4']:+.3f}; press less plain {r['press'] - r['plain']:+.3f}; press less v4 {r['press'] - r['v4']:+.3f}")


if __name__ == "__main__":
    main()
