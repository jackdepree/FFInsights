"""The frozen team-capital v1 on one test season: A in March and on the eve, and B with its star
part. Opens the 2025 vault once, on the CEO's word only.

    PYTHONPATH=src uv run python projects/team-capital/vault.py --dry                 (2024, check)
    PYTHONPATH=src uv run python projects/team-capital/vault.py --the-ceo-says-open   (2025, once)

Nothing is chosen here: the columns, fits and rules are the ones scored in RESULTS.md, fit on
seasons before the test season.
"""

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import run_common as R
import score as S

from pcf.core import tracking
from pcf.experts.aging import data as AD
from pcf.experts.team_capital import fit as F
from pcf.experts.team_capital import panel as P

c = pl.col
VAULT = 2025


def shares_with(year: int) -> pl.DataFrame:
    """Aging's share rows; for the vault season, last season's rows get the outcome read here."""
    shares = R.shares()
    if year < VAULT:
        return shares
    games = AD._season_games(year)[0].filter(c("s_den") > 0)
    after = games.group_by("gsis_id").agg(after=c("s_num").sum() / c("s_den").sum())
    s = shares.join(after, on="gsis_id", how="left", maintain_order="left")
    last = c("season") == year - 1
    return s.with_columns(yraw=pl.when(last).then(c("after").fill_null(0.0)).otherwise(c("yraw"))).drop(
        "after"
    )


def a_score(year: int, shares: pl.DataFrame) -> dict:
    a = P.a_rows(shares, R.gateway(), range(2015, year + 1))
    y = a["y"].to_numpy()
    season, ids, aging, m, e, _ = S.a_arrays(a)

    def walk(x):
        return F.ols_walk(x, y, season, [year])

    base = np.where(season == year, aging, np.nan)
    line, march = walk(aging[:, None]), walk(np.column_stack([aging, m]))
    eve = walk(np.column_stack([aging, e]))
    return {
        "march_vs_aging": F.gain(y, base, march, ids, season),
        "march_vs_line": F.gain(y, line, march, ids, season),
        "eve_vs_march": F.gain(y, march, eve, ids, season),
    }


def b_score(year: int, shares: pl.DataFrame) -> dict:
    cols = [k for k in S.B_COLS if k not in S.WEAR]
    end = datetime(year + 1, 1, 1, tzinfo=UTC) if year < VAULT else datetime(year, 9, 1, tzinfo=UTC)
    every = P.b_rows(shares, R.birth(), R.gateway(), range(2018, year + 1), end)
    b = S.b_frame(every).filter(c("between"))
    y, season, ids = b["y"].to_numpy(), b["Y"].to_numpy(), b["gsis_id"].to_numpy()
    S.B_TESTS = range(2020, year + 1)  # the star part learns from every earlier walked season
    full = F.trees_walk(S.filled(b, cols), y, season, [2019, *S.B_TESTS])
    star = S.star_part(b, y, full)["preds"]
    now = season == year
    pred = np.where(now, star, np.nan)
    comps = S.comps(b, y, tests=[year])
    line = F.ols_walk(S.line_x(b), y, season, [year])
    big = now & (y >= 5)
    return {
        "vs_comps": F.gain(y, comps, pred, ids, season),
        "vs_line": F.gain(y, line, pred, ids, season),
        "star_vs_without": F.gain(y, np.where(now, full, np.nan), pred, ids, season),
        "deals": int(now.sum()),
        "low_on_5plus": float((y - star)[big].mean()),
        "low_without_star": float((y - full)[big].mean()),
    }


def score(year: int) -> dict:
    shares = shares_with(year)
    return {"season": year, "A": a_score(year, shares), "B": b_score(year, shares)}


if __name__ == "__main__":
    if sys.argv[1:] == ["--dry"]:
        print(json.dumps(score(2024), indent=1, default=float))
    elif sys.argv[1:] == ["--the-ceo-says-open"]:
        out = Path(__file__).parent / "results" / "vault.json"
        if out.exists():
            raise SystemExit("The vault was already opened for team-capital: results/vault.json.")
        with tracking.run("team-capital", name="vault", params={"season": VAULT}):
            result = score(VAULT)
            tracking.mark_vault_opened("team-capital")
        out.write_text(json.dumps(result, indent=1, default=float) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=1, default=float))
    else:
        raise SystemExit("The 2025 vault stays closed until the CEO says to open it.")
