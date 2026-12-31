"""Data counts only (no result, no outcome against any rating). `python .../counts.py > .../counts.txt`.
Seasons to 2024; 2025 is not opened."""

from __future__ import annotations

import glob
import os
from pathlib import Path

import polars as pl

D = Path(os.environ["PCF_DATA_DIR"])
c = pl.col


def read(path: str, s: int, cols: list[str]) -> pl.DataFrame:
    assert s <= 2024
    files = glob.glob(str(D / path / f"season={s}" / "**" / "*.parquet"), recursive=True)
    return pl.concat([pl.read_parquet(f, columns=cols) for f in files], how="diagonal_relaxed")


def main() -> None:
    for s in range(2016, 2025):
        pbp = read("raw/nflverse/pbp", s, ["game_id", "play_id", "season_type", "qb_dropback", "qb_kneel", "qb_spike", "two_point_attempt", "sack", "qb_hit", "qb_scramble", "passer_player_id"])
        pbp = pbp.filter((c("season_type") == "REG") & (c("qb_dropback") == 1) & (c("qb_kneel") == 0) & (c("qb_spike") == 0) & (c("two_point_attempt").fill_null(0) == 0)).with_columns(c("play_id").cast(pl.Int64))
        par = read("raw/nflverse/participation", s, ["nflverse_game_id", "play_id", "was_pressure", "number_of_pass_rushers", "time_to_throw"]).rename({"nflverse_game_id": "game_id"}).with_columns(c("play_id").cast(pl.Int64))
        x = pbp.join(par, on=["game_id", "play_id"], how="left")
        t = x["time_to_throw"].cast(pl.Float64).fill_nan(None)
        x = x.with_columns(ttt=t)
        sk, no = x.filter(c("sack") == 1), x.filter(c("sack") == 0)
        fill = lambda f, k: f"{100 * f[k].is_not_null().mean():.0f}"  # noqa: E731
        print(f"{s} dropbacks {x.height} sacks {sk.height} | pressure filled: sacks {fill(sk, 'was_pressure')}% other {fill(no, 'was_pressure')}% "
              f"| rushers filled: sacks {fill(sk, 'number_of_pass_rushers')}% other {fill(no, 'number_of_pass_rushers')}% | time filled: sacks {fill(sk, 'ttt')}% other {fill(no, 'ttt')}%")
        r = x["number_of_pass_rushers"].drop_nulls().to_numpy()
        print("     rushers sent, share %: " + " ".join(f"{k}:{100 * (r == k).mean():.1f}" for k in range(0, 9)))
        if s >= 2018:
            pfr = read("raw/nflverse/pfr_week_def", s, ["game_id", "game_type", "pfr_player_id", "def_pressures", "def_times_hurried", "def_times_hitqb", "def_sacks"]).filter(c("game_type") == "REG")
            tot = {k: float(pfr[k].fill_null(0).sum()) for k in ("def_pressures", "def_times_hurried", "def_times_hitqb", "def_sacks")}
            same = pfr.drop_nulls("def_pressures").select(((c("def_pressures") - c("def_times_hurried") - c("def_times_hitqb") - c("def_sacks")).abs() < 0.01).mean()).item()
            print(f"     PFR rows {pfr.height}, games {pfr['game_id'].n_unique()}: pressures {tot['def_pressures']:.0f}, hurries {tot['def_times_hurried']:.0f}, hits {tot['def_times_hitqb']:.0f}, sacks {tot['def_sacks']:.0f}; "
                  f"rows where pressures = hurries+hits+sacks {100 * same:.0f}%")


if __name__ == "__main__":
    main()
