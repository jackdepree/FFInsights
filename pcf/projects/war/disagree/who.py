# ruff: noqa: E501
"""I1595: for the players the two models split on, does the next season side with WAR or with VOE?
(RULES.md, section 4.) The rule test's planted check runs first and gates it.

    python projects/war/disagree/who.py <scratch_dir>

Reads `analyze.py`'s `players.parquet` and `halves.py`'s `judge.parquet`; writes `who.txt`.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl
from scipy.stats import rankdata

from pcf.core.seal import seal
from pcf.experts.voe import data as VD

c = pl.col
HERE = Path(__file__).resolve().parent
ORDER = ("QB", "RB", "WR", "TE", "DL", "LB", "DB")


def next_season(pp: pl.DataFrame, judge: pl.DataFrame) -> pl.DataFrame:
    """Each rating season's row with what the same player did in the next (200+ plays there)."""
    nxt = pp.join(judge.select("pid", "season", "side", "success"), on=["pid", "season", "side"], how="left")
    nxt = nxt.select("pid", "side", season=c("season") - 1, success="success", pW2="pW", pV2="pV", team2="team")
    return pp.join(nxt, on=["pid", "side", "season"], how="inner").filter(c("season") <= 2023)


def with_and_without() -> pl.DataFrame:
    """(pid, season, side, gap, missed): his team's EPA a play on his side in games he played less
    in games he missed (defense flipped), regular season."""
    cache = VD.load()
    p = cache["plays"].filter(c("season").is_between(2017, 2024)).select("game_id", "play_id", "season", "posteam", "defteam", "epa")
    on = cache["on_field"].join(p, on=["game_id", "play_id"]).filter(c("side").is_in(["offense", "defense"]))
    on = on.with_columns(team=pl.when(c("side") == "offense").then("posteam").otherwise("defteam"), side=c("side").replace_strict({"offense": "o", "defense": "d"}))
    games = pl.concat([
        p.group_by("season", c("posteam").alias("team"), "game_id").agg(epa=c("epa").mean()).with_columns(side=pl.lit("o")),
        p.group_by("season", c("defteam").alias("team"), "game_id").agg(epa=-c("epa").mean()).with_columns(side=pl.lit("d")),
    ])
    mine = on.group_by(pid=c("gsis_id"), season=c("season"), side=c("side"), team=c("team"), game_id=c("game_id")).len()
    team = mine.group_by("pid", "season", "side", "team").agg(n=c("len").sum()).sort("n", "team").group_by("pid", "season", "side").last()
    grid = team.join(games, on=["season", "team", "side"]).join(mine.select("pid", "season", "side", "game_id", played=pl.lit(True)), on=["pid", "season", "side", "game_id"], how="left")
    g = grid.group_by("pid", "season", "side").agg(
        with_=c("epa").filter(c("played").is_not_null()).mean(), without=c("epa").filter(c("played").is_null()).mean(), missed=c("played").is_null().sum())
    return g.filter(c("missed") > 0).select("pid", c("season").cast(pl.Int32), "side", gap=c("with_") - c("without"), missed="missed")


def ranked(d: pl.DataFrame, col: str) -> np.ndarray:
    out = np.full(d.height, np.nan)
    v = d[col].to_numpy().astype(float)
    i = d.with_row_index("i").filter(c(col).is_not_null() & c(col).is_not_nan()).group_by("season", "grp").agg("i")
    for g in i["i"].to_list():
        g = np.array(g)
        out[g] = (rankdata(v[g]) - 0.5) / len(g)
    return out


def sided(pct: np.ndarray, war_up: np.ndarray) -> np.ndarray:
    """1 where the outcome sides with WAR: above the middle when WAR was up, not when VOE was."""
    above = pct > 0.5
    return np.where(war_up, above, ~above).astype(float)


def share(x: np.ndarray, pid: np.ndarray, draws: int = 2000, seed: int = 5):
    _, i = np.unique(pid, return_inverse=True)
    s, n = np.bincount(i, x), np.bincount(i).astype(float)
    pick = np.random.default_rng(seed).integers(0, len(s), (draws, len(s)))
    boot = s[pick].sum(1) / n[pick].sum(1)
    return float(x.mean()), float(np.quantile(boot, 0.05)), float(np.quantile(boot, 0.95))


def power(pid: np.ndarray, draws: int = 200, seed: int = 6) -> float:
    """How often a cell this size finds a true 65% share (its 90% range above 50%)."""
    rng = np.random.default_rng(seed)
    return float(np.mean([share((rng.random(len(pid)) < 0.65).astype(float), pid, 400, k)[1] > 0.5 for k in range(draws)]))


# ---------------------------------------------------------------- the rule test
class Rule:
    """Trust, per position and direction, the model whose earlier forecasts missed less; the plain
    version trusts the one that missed less over everyone."""

    def __init__(self, d: pl.DataFrame):
        self.s = d["season"].to_numpy()
        self.pos = np.array([ORDER.index(g) for g in d["grp"].to_numpy()])
        self.x = np.column_stack([d["pW"].to_numpy(), d["pV"].to_numpy()])
        split = d["split"].to_numpy().astype(str)
        self.cell = np.where(split == "", -1, self.pos * 2 + (split == "VOE up"))
        _, self.pid = np.unique(d["pid"].to_numpy(), return_inverse=True)

    def forecasts(self, y: np.ndarray, s: int) -> tuple[np.ndarray, np.ndarray]:
        """(forecast of everyone from each model, the earlier-season mask), lines by position."""
        past = self.s < s
        f = np.zeros((len(y), 2))
        for p in range(len(ORDER)):
            tr, me = past & (self.pos == p), self.pos == p
            for j in (0, 1):
                A = np.column_stack([np.ones(tr.sum()), self.x[tr, j]])
                b = np.linalg.lstsq(A, y[tr], rcond=None)[0]
                f[me, j] = b[0] + b[1] * self.x[me, j]
        return f, past

    def run(self, y: np.ndarray, cell: np.ndarray):
        """(squared error of the plain choice, of the rule) on split players, seasons 2019-2023."""
        base, rule, who = [], [], []
        for s in range(2019, 2024):
            f, past = self.forecasts(y, s)
            e = (f - y[:, None]) ** 2
            plain = int(e[past].mean(0).argmin())
            now = np.flatnonzero((self.s == s) & (cell >= 0))
            choice = np.full(len(now), plain)
            for k in np.unique(cell[now]):
                tr = past & (cell == k)
                if tr.sum():
                    choice[cell[now] == k] = int(e[tr].mean(0).argmin())
            base.append(e[now, plain])
            rule.append(e[now, choice])
            who.append(self.pid[now])
        return np.concatenate(base), np.concatenate(rule), np.concatenate(who)

    def holds(self, y: np.ndarray, seed: int, draws: int = 400) -> dict:
        base, rule, who = self.run(y, self.cell)
        _, i = np.unique(who, return_inverse=True)
        g, b = np.bincount(i, base - rule), np.bincount(i, base)
        pick = np.random.default_rng(seed).integers(0, len(g), (draws, len(g)))
        boot = g[pick].sum(1) / b[pick].sum(1)
        gain = float(g.sum() / b.sum())
        rng = np.random.default_rng(seed + 1)
        beaten = 0
        if np.quantile(boot, 0.05) > 0:
            idx = np.flatnonzero(self.cell >= 0)
            for _ in range(19):
                cell = self.cell.copy()
                cell[idx] = cell[rng.permutation(idx)]
                bb, rr, _ = self.run(y, cell)
                beaten += int(gain > (bb.sum() - rr.sum()) / bb.sum())
        return {"gain": gain, "lo": float(np.quantile(boot, 0.05)), "hi": float(np.quantile(boot, 0.95)), "beats": beaten, "n": len(base), "holds": bool(np.quantile(boot, 0.05) > 0 and beaten == 19)}


def planted(rule: Rule, d: pl.DataFrame, y: np.ndarray, out) -> bool:
    """Outcomes made up so that the right rule cuts error by a known share. Only the pooled line of
    outcome on the two percentiles' average, and its spread, are read from the real ones."""
    avg, diff = rule.x.mean(1), (rule.x[:, 0] - rule.x[:, 1]) / 2
    b = np.polyfit(avg, y, 1)
    resid = float(np.std(y - np.polyval(b, avg)))
    cells = np.where(rule.cell >= 0, rule.cell, rule.pos * 2 + (diff < 0))
    ok = True
    for target in (0.004, 0.018):
        for_sign = np.random.default_rng(7)
        signs = [for_sign.choice([-1.0, 1.0], 14) for _ in range(200)]

        def oracle(gam: float) -> float:
            got = []
            for k in range(40):
                truth = np.polyval(b, avg) + gam * signs[k][cells] * diff
                base_e = rule_e = 0.0
                for s in range(2019, 2024):
                    f, past = rule.forecasts(truth, s)
                    e = (f - truth[:, None]) ** 2 + resid**2
                    now = (rule.s == s) & (rule.cell >= 0)
                    plain = int(e[past].mean(0).argmin())
                    right = np.where(signs[k][cells[now]] > 0, 0, 1)
                    base_e += e[now, plain].sum()
                    rule_e += e[np.flatnonzero(now), right].sum()
                got.append((base_e - rule_e) / base_e)
            return float(np.mean(got))

        lo, hi = 0.0, 8.0
        for _ in range(25):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if oracle(mid) < target else (lo, mid)
        gam, at = hi, oracle(hi)
        found, gains = 0, []
        for k in range(200):
            rng = np.random.default_rng(1000 + k)
            fake = np.polyval(b, avg) + gam * signs[k][cells] * diff + rng.standard_normal(len(y)) * resid
            r = rule.holds(fake, seed=k)
            found += r["holds"]
            gains.append(r["gain"])
        out(f"planted {target:.1%}: the right rule is worth {at:.2%} (strength {gam:.2f}); the learned rule is found in {found}/200 draws; its gain there: middle {np.median(gains):+.2%}")
        if target == 0.004:
            ok = found / 200 >= 0.6
    return ok


def main(scratch: Path) -> None:
    seal()
    lines: list[str] = []
    out = lines.append
    pp = pl.read_parquet(scratch / "players.parquet")
    judge = pl.read_parquet(scratch / "judge.parquet").with_columns(c("season").cast(pl.Int32))
    d = next_season(pp, judge).join(with_and_without().with_columns(season=c("season") - 1), on=["pid", "season", "side"], how="left")
    d = d.sort("season", "grp", "pid")
    d = d.with_columns(pl.Series("y1", ranked(d, "success")))
    d = d.with_columns(pl.Series("y3", ranked(d, "gap")), pl.Series("mover", (d["team"] != d["team2"]).to_numpy()))
    y = d["y1"].to_numpy()
    assert not np.isnan(y).any()
    s = d.filter(c("split") != "")
    out(f"followed into the next season: {d.height} player-seasons (rating seasons 2017-2023); split among them {s.height}, of which movers {int(s['mover'].sum())}, with a missed game next season {int(s['y3'].is_not_nan().sum())}")

    ok = planted(Rule(d), d, y, out)
    out(f"rule test: {'can see the middle size; opened' if ok else 'CANNOT SEE the middle size (found under 60%); the real answer is not opened'}")
    if ok:
        r = Rule(d).holds(y, seed=99, draws=2000)
        out(f"rule test: gain {r['gain']:+.2%} (90% {r['lo']:+.2%} to {r['hi']:+.2%}), beats {r['beats']}/19 shuffled, n {r['n']} -> {'holds' if r['holds'] else 'does not hold'}")

    war_up = s["split"].to_numpy() == "WAR up"
    movers = s["mover"].to_numpy()
    y1, y3 = s["y1"].to_numpy(), s["y3"].to_numpy()
    judges = [
        ("success rate, his plays", sided(y1, war_up), np.ones(s.height, bool)),
        ("success rate, movers", sided(y1, war_up), movers),
        ("unit without him", sided(y3, war_up), ~np.isnan(y3)),
        ("WAR's own next value", sided(s["pW2"].to_numpy(), war_up), np.ones(s.height, bool)),
        ("VOE's own next value", sided(s["pV2"].to_numpy(), war_up), np.ones(s.height, bool)),
    ]
    pid = s["pid"].to_numpy()
    grp = s["grp"].to_numpy()
    lead = s["lead"].to_numpy().astype(str)
    direction = s["split"].to_numpy()
    cells = [("all", np.ones(s.height, bool)), ("offense", np.isin(grp, ORDER[:4])), ("defense", np.isin(grp, ORDER[4:]))]
    cells += [(g, grp == g) for g in ORDER]
    cells += [(f"reason: {r}", lead == r) for r in sorted(set(lead) - {""})]
    cells += [("WAR up", direction == "WAR up"), ("VOE up", direction == "VOE up")]
    for name, mask, keep in judges:
        out(f"\n== judge: {name} | share siding with WAR (90% range), n; a cell is read only if it could find a true 65%")
        for label, m in cells:
            k = m & keep
            if k.sum() < 10:
                out(f"  {label:22} n {k.sum():4}  can't tell")
                continue
            pw = power(pid[k])
            if pw < 0.6:
                out(f"  {label:22} n {k.sum():4}  can't tell (finds a true 65% in {pw:.0%})")
                continue
            v, lo, hi = share(mask[k], pid[k])
            out(f"  {label:22} n {k.sum():4}  {v:.0%} ({lo:.0%} to {hi:.0%})")
    out("\nplain check, success percentile next season (middle = 50): " + "; ".join(
        f"{g}: WAR up {100 * y1[(grp == g) & war_up].mean():.0f}, VOE up {100 * y1[(grp == g) & ~war_up].mean():.0f}" for g in ORDER if ((grp == g) & war_up).any() and ((grp == g) & ~war_up).any()))
    d.write_parquet(scratch / "followed.parquet")
    (HERE / "who.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
