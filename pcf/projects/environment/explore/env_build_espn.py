"""Environment's build, discovery only: wind's leftover beside the collected closes (the brief:
"where both exist, the build reports the wind leftover against each").

The odds collection's ESPN game lines (`interim/espn_odds/game_lines.parquet`, 2022 on) hold each
provider's open and close. Per game: the median close total over providers. Same games as
nflverse's close; the leftover of total points on the conditions (robust t), beside each.

Run from pcf/:  python projects/environment/explore/env_build_espn.py   (writes env_build_espn.txt)
"""

from __future__ import annotations

from pathlib import Path

import polars as pl

from pcf.config import get_config
from pcf.experts.environment import data as D
from pcf.experts.environment import steps as S

c = pl.col
OUT = Path(__file__).with_suffix(".txt")


def main() -> None:
    lines = pl.read_parquet(get_config().zone("interim") / "espn_odds" / "game_lines.parquet")
    prov = lines.group_by("provider_name").agg(n=c("close_total").is_not_null().sum()).sort("n", descending=True)
    # full-game totals only (some rows are other markets), and one book: ESPN BET, the most rows
    lines = lines.filter(c("provider_name") == "ESPN BET")
    ok = c("close_total").is_between(28, 70)
    lines = lines.with_columns(open_total=pl.when(c("open_total").is_between(28, 70)).then(c("open_total")))
    espn = lines.filter(ok).group_by("game_id").agg(
        espn_close=c("close_total").median(), espn_open=c("open_total").median(), books=pl.len()
    )
    v = D.view()
    g = D.games(v).filter(c("season").is_in([2022, 2023, 2024]) & c("total").is_not_null())
    x = g.join(espn, on="game_id", how="inner").drop_nulls(["close_total", "espn_close"])
    say = [f"# Wind beside the collected closes (2022-2024), {x.height} games", ""]
    say.append("Providers with closes: " + ", ".join(f"{p} {n}" for p, n in prov.iter_rows() if n))
    for name in ("close_total", "espn_close", "espn_open"):
        xx = x.drop_nulls(name)
        b, t = S.leftover(xx, "total", name, D.GAME_X)
        say.append(f"- beside {name} ({xx.height} games): wind {b[1]:+.3f} points a mph (t {t[1]:+.1f}); "
                   f"rain {b[3]:+.1f} an inch an hour (t {t[3]:+.1f}); dome {b[4]:+.2f} (t {t[4]:+.1f})")  # fmt: skip
    gap = (x["espn_close"] - x["close_total"]).abs()
    say.append(f"- ESPN's median close against nflverse's: mean gap {gap.mean():.2f} points; equal in {(gap == 0).mean():.0%}")
    w15 = x.filter(~c("dome") & (c("wind") >= 15))
    say.append(f"- 15+ mph forecast games: {w15.height}; total less nflverse's close {(w15['total'] - w15['close_total']).mean():+.2f}, "
               f"less ESPN's {(w15['total'] - w15['espn_close']).mean():+.2f}")  # fmt: skip
    OUT.write_text("\n".join(say) + "\n", encoding="utf-8")
    print("\n".join(say))


if __name__ == "__main__":
    main()
