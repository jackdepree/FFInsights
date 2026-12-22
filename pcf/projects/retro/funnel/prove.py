"""The scorer's proofs (`python prove.py <part>`), written to proof/<part>.txt.

    baseline   the scorer's baseline against the shipped forecast's saved history
    plant      a planted true signal, end to end through score.py
    fakes      random columns: how often noise passes each stage's bar
    power      the smallest gain each stage's two seasons find 80% of the time
    audit      the frozen rows don't move when later results are changed

The plants and fakes change copies of the data in memory or in a temporary folder; the frozen
files and the shared log are never written.
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import polars as pl

import core

c = pl.col
KEYS = core.KEYS
LINES: list[str] = []


def say(s: str = "") -> None:
    print(s, flush=True)
    LINES.append(s)


def keys_frame(data: dict) -> pl.DataFrame:
    """Every row the walk would forecast."""
    return data["rows"].filter(c("season") >= paths.TRAIN_FROM).select(KEYS)


def noise(keys: pl.DataFrame, seed: int) -> np.ndarray:
    """A standard normal per player-game that is the same in every stage's file."""
    h = keys.select(pl.concat_str(KEYS, separator="|")).to_series().to_list()
    u = np.array([int.from_bytes(hashlib.blake2b(f"{seed}|{k}".encode(), digest_size=8).digest()) for k in h], dtype=np.uint64)
    u1 = (u >> np.uint64(32)).astype(float) / 2**32
    u2 = (u & np.uint64(2**32 - 1)).astype(float) / 2**32
    return np.sqrt(-2 * np.log(1 - u1)) * np.cos(2 * np.pi * u2)


def base_errors(data: dict) -> dict:
    """The baseline's prediction and error on each scored season's games played."""
    out = []
    empty = keys_frame(data).with_columns(x=pl.lit(0.0))
    for t in core.fold_tables(data, empty):
        s = int(t["s"][0])
        d = core.designs(t, s, "extras", {})
        test = t["played"].to_numpy() & (t["season"].to_numpy() == s)
        out.append(t.filter(pl.Series(test)).select(
            *KEYS, "season", "gw", "pos",
            targets="targets", carries="carries",
            b_targets=pl.Series(d["targets"]["base"][test]), b_carries=pl.Series(d["carries"]["base"][test]),
        ))  # fmt: skip
    return pl.concat(out)


def close(a: pl.DataFrame, b: pl.DataFrame) -> list[str]:
    """The columns that differ by more than rounding (sums on two threads differ around 1e-14)."""
    if a.shape != b.shape:
        return ["the shape"]
    out = []
    for x in a.columns:
        if a[x].dtype.is_float():
            u, v = a[x].to_numpy(), b[x].to_numpy()
            if not np.isclose(u, v, rtol=1e-9, atol=1e-9, equal_nan=True).all():
                out.append(x)
        elif not a[x].equals(b[x]):
            out.append(x)
    return out


# ---------------------------------------------------------------- baseline
def baseline() -> None:
    data = core.load_stage("final")
    from pcf.config import get_config

    run = json.loads((data["dir"] / "manifest.json").read_text())["shipped_run"]
    hist = pl.read_parquet(get_config().zone("outputs") / "player-opportunity" / run / "history.parquet")
    say(f"The scorer's baseline against the saved history, run {run}, 2019-2024 (final's frozen files)")
    data6 = {**data, "scored": list(range(2019, 2025))}
    # the baseline for all six seasons needs all six folds: rebuild them as build_data does
    import build_data

    pg, tg = build_data.load_raw()
    rows, outcomes, folds, _ = build_data.frames(pg, tg, build_data.participation())
    data6.update(rows=rows, outcomes=outcomes, folds=folds)
    empty = keys_frame(data6).with_columns(x=pl.lit(0.0))
    for y in core.TARGETS:
        saved = hist.filter(c("quantity") == f"{y}_if_plays").select(*KEYS, saved="mean")
        mine, shipped = [], []
        for t in core.fold_tables(data6, empty):
            s = int(t["s"][0])
            d = core.designs(t, s, "extras", {})
            now = t.with_columns(mine=pl.Series(d[y]["base"])).filter(c("season") == s)
            mine.append(now.select(*KEYS, "season", "played", "mine", truth=y))
        mine = pl.concat(mine)
        j = mine.join(saved, on=KEYS, how="full", coalesce=True)
        both = j.drop_nulls(["mine", "saved"])
        diff = np.abs((both["mine"] - both["saved"]).to_numpy())
        say(f"  {y}: {mine.height:,} rows in the scorer, {saved.height:,} in the history, "
            f"{both.height:,} matched; largest difference {diff.max():.2e}, rows off by more than 1e-6: "
            f"{int((diff > 1e-6).sum())}")  # fmt: skip
        p = both.filter(c("played"))
        a = ((p["mine"] - p["truth"]) ** 2).sum()
        b = ((p["saved"] - p["truth"]) ** 2).sum()
        say(f"    squared error on games played: scorer {a:,.3f}, saved {b:,.3f} (difference {100 * (a / b - 1):+.6f}%)")
        col = rows.select(*KEYS, "season", f"shipped_{y}").filter(c("season") >= 2019)
        k = col.join(saved, on=KEYS)
        say(f"    the column shipped_{y} a try sees, against the history: largest difference "
            f"{np.abs((k[f'shipped_{y}'] - k['saved']).to_numpy()).max():.2e}")  # fmt: skip
    for stage in ("haiku", "sonnet", "final"):
        st = core.load_stage(stage)
        moved = close(st["folds"].sort("fold", *KEYS), folds.filter(c("fold").is_in(st["scored"])).sort("fold", *KEYS))
        say(f"  {stage}'s frozen folds against a fresh rebuild, columns off by more than rounding: {moved or 'none'}")
        # a try that hands back the raw product must score exactly nothing
        raw = st["folds"].filter(c("fold") == st["scored"][-1]).select(*KEYS, x="raw_targets")
        res = core.score(st, keys_frame(st).join(raw.with_columns(x=pl.lit(0.0)), on=KEYS, how="left"), copies=1)
        say(f"    a column of zeros scores {res['gains']['opps'][0]:+.6f}% (both), largest forecast change {res['max_change']:.1e}")


# ---------------------------------------------------------------- the planted true signal
def plant() -> None:
    say("A planted true signal, end to end: z (random, per player-game) is added to the targets that "
        "happened, and handed to a try as a column. Expected gain = b^2 / (baseline MSE + b^2).")  # fmt: skip
    for stage in ("haiku", "sonnet"):
        data = core.load_stage(stage)
        base = base_errors(data)
        mse = float(((base["b_targets"] + base["b_carries"] - base["targets"] - base["carries"]) ** 2).mean())
        for want in (0.0, 0.5, 1.0, 3.0):
            beta = float(np.sqrt(mse * (want / 100) / (1 - want / 100)))
            with tempfile.TemporaryDirectory() as tmp:
                tmp = Path(tmp)
                d = tmp / stage
                d.mkdir()
                rows = data["rows"].with_columns(planted_z=pl.Series(noise(data["rows"].select(KEYS), 7)))
                add = rows.select(*KEYS, add=c("planted_z") * beta)
                out = data["outcomes"].join(add, on=KEYS, how="left", maintain_order="left")
                out = out.with_columns(targets=c("targets") + c("add")).drop("add")
                rows.write_parquet(d / "rows.parquet")
                out.write_parquet(d / "outcomes.parquet")
                data["folds"].write_parquet(d / "folds.parquet")
                man = json.loads((data["dir"] / "manifest.json").read_text())
                man["files"] = {f: hashlib.sha256((d / f).read_bytes()).hexdigest() for f in man["files"]}
                (d / "manifest.json").write_text(json.dumps(man))
                try_file = tmp / "planted.py"
                try_file.write_text(
                    '"""The planted column."""\n\n\ndef forecast(past, now):\n'
                    '    return now.select("gsis_id", "game_id", t_z="planted_z")\n'
                )
                env = {**os.environ, "FUNNEL_HOME": str(tmp), "FUNNEL_LOG": str(tmp / "log.jsonl")}
                p = subprocess.run([sys.executable, str(paths.FUNNEL / "score.py"), str(try_file), "--stage", stage],
                                   env=env, capture_output=True, text=True)  # fmt: skip
                r = json.loads((tmp / "log.jsonl").read_text().splitlines()[-1])
                if r["status"] != "ok":
                    raise RuntimeError(p.stdout + p.stderr)
                for y, name in (("opps", "both"), ("targets", "targets")):
                    g = r["result"]["gains"][y]
                    exp = want
                    if y == "targets":
                        m = float(((base["b_targets"] - base["targets"]) ** 2).mean())
                        exp = 100 * beta**2 / (m + beta**2)
                    say(f"  {stage:7s} planted {want:.1f}% on both: {name:8s} expected {exp:+.2f}%, found "
                        f"{g[0]:+.2f}% ({g[1]:+.2f} to {g[2]:+.2f}), copies beaten {r['result']['copies_beaten'][y]}/19")  # fmt: skip


# ---------------------------------------------------------------- planted fakes
def sonnet_bar(res: dict) -> bool:
    """The later stage's bar used in these proofs: the interval above zero and all 19 copies."""
    return res["gains"]["opps"][1] > 0 and res["copies_beaten"]["opps"] == 19


def fakes(n: int = 200) -> None:
    from score import low_bar

    stages = {s: core.load_stage(s) for s in ("haiku", "sonnet")}
    keys = {s: keys_frame(d) for s, d in stages.items()}
    say(f"{n} random columns (no information at all), each scored like any try")
    got = []
    for seed in range(n):
        res = {}
        for s, d in stages.items():
            res[s] = core.score(d, keys[s].with_columns(t_fake=pl.Series(noise(keys[s], 1000 + seed))))
        got.append(res)
    hk = [low_bar(r["haiku"]) for r in got]
    sb = [sonnet_bar(r["sonnet"]) for r in got]
    say(f"  Haiku's low bar (gain above 0, beats 10+ of 19): {sum(hk)} of {n} pass ({100 * sum(hk) / n:.0f}%)")
    stricter = sum(sonnet_bar(r["haiku"]) for r in got)
    say(f"  on 2019-2020, interval above 0 and all 19 copies: {stricter} of {n}")
    say(f"  Sonnet's stage (2021-2022, interval above 0 and all 19): {sum(sb)} of {n}; "
        f"passing both: {sum(a and b for a, b in zip(hk, sb))}")  # fmt: skip
    best = max(range(n), key=lambda i: got[i]["haiku"]["gains"]["opps"][0])
    for s in stages:
        r = got[best][s]
        g = r["gains"]["opps"]
        say(f"  the luckiest on 2019-2020 (seed {1000 + best}), on {s}'s seasons: both {g[0]:+.3f}% "
            f"({g[1]:+.3f} to {g[2]:+.3f}), copies beaten {r['copies_beaten']['opps']}/19")  # fmt: skip
    top = sorted(range(n), key=lambda i: -got[i]["haiku"]["gains"]["opps"][0])[:10]
    say(f"  the 10 luckiest on 2019-2020: {sum(got[i]['sonnet']['gains']['opps'][0] > 0 for i in top)} of 10 are "
        f"still above 0 on 2021-2022, {sum(sb[i] for i in top)} pass Sonnet's bar")  # fmt: skip


# ---------------------------------------------------------------- power
def power(reps: int = 200) -> None:
    say("The smallest gain (percent of squared error, both targets together) found 80% of the time. "
        "Found = the 90% interval sits above zero.")  # fmt: skip
    for stage in ("haiku", "sonnet", "final"):
        data = core.load_stage(stage)
        b = base_errors(data)
        e = (b["targets"] + b["carries"] - b["b_targets"] - b["b_carries"]).to_numpy().astype(float)
        gw, pos = b["gw"].to_numpy(), b["pos"].to_numpy()
        mse = float(np.mean(e**2))
        say(f"  {stage} ({data['scored']}): {len(e):,} games played, {len(np.unique(gw))} weeks")
        kinds = {
            "a signal in every row": np.ones(len(e)),
            "a signal in backs only": (pos == "RB").astype(float),
            "a signal in 1 row in 10": (np.random.default_rng(1).random(len(e)) < 0.1).astype(float),
        }
        for name, mask in kinds.items():
            rng = np.random.default_rng(11)
            found = []
            sizes = np.arange(0.05, 1.51, 0.05)
            z = rng.standard_normal((reps, len(e))) * mask
            for g in sizes:
                beta = np.sqrt(mse * (g / 100) / (1 - g / 100) / mask.mean())
                hits = 0
                for k in range(reps):
                    y = e + beta * z[k]
                    # the try fits the planted column's weight, as the scorer's line would
                    w = float(z[k] @ y / (z[k] @ z[k]))
                    gain = core.gain_line((y - w * z[k]) ** 2, y**2, gw)
                    hits += gain[1] > 0
                found.append(hits / reps)
                if hits / reps >= 0.95:
                    break
            at = next((s for s, f in zip(sizes, found) if f >= 0.8), None)
            half = found[min(9, len(found) - 1)]
            say(f"    {name:26s}: {at:.2f}%  (found at 0.50%: {100 * half:.0f}% of the time)" if at is not None
                else f"    {name:26s}: over 1.5%")  # fmt: skip
    say()
    say("The same from real tries: the eight examples' own 90% intervals. 80% power needs a gain of "
        "about 1.51 x the interval's half-width (2.49 standard errors against 1.645).")  # fmt: skip
    log = [r for r in core.read_log() if r["status"] == "ok" and r["by"] == "plumbing"]
    for r in log:
        g = r["result"]["gains"]["opps"]
        say(f"    {r['stage']:7s}{r['try']:18s} gain {g[0]:+.2f}%, 80% power at about {1.51 * (g[2] - g[1]) / 2:.2f}%")


# ---------------------------------------------------------------- the frozen rows against later results
def audit() -> None:
    import build_data

    pg, tg = build_data.load_raw()
    part = build_data.participation()
    rows, _, folds, _ = build_data.frames(pg, tg, part)
    frozen = core.load_stage("final")["rows"]
    say(f"A fresh rebuild against the frozen rows, columns off by more than rounding: {close(rows, frozen) or 'none'}")
    say("Then every result from one week on is scrambled, and the rows up to that week compared "
        "(participation's saved forecasts are taken as given).")  # fmt: skip
    weeks = tg.select("season", "week", "gw").unique()
    for season, week in ((2018, 9), (2019, 1), (2020, 6), (2022, 12), (2024, 3)):
        w = weeks.filter((c("season") == season) & (c("week") == week))["gw"][0]
        later = c("gw") >= w
        rng = np.random.default_rng(int(w))
        bad = pg.with_columns(
            *[pl.when(later).then(pl.Series(rng.integers(0, 25, pg.height))).otherwise(x).alias(x)
              for x in ("targets", "carries", "offense_snaps", "team_targets", "team_carries")],
            snap_share=pl.when(later).then(pl.Series(rng.random(pg.height))).otherwise("snap_share"),
            played=pl.when(later).then(pl.Series(rng.random(pg.height) < 0.5)).otherwise("played"),
        )  # fmt: skip
        badt = tg.with_columns(
            *[pl.when(later).then(pl.Series(rng.integers(5, 60, tg.height))).otherwise(x).alias(x)
              for x in ("team_targets", "team_carries")]
        )  # fmt: skip
        r2, _, f2, _ = build_data.frames(bad, badt, part)
        a, b = rows.filter(c("gw") <= w), r2.filter(c("gw") <= w)
        moved = close(a, b)
        fk = folds.join(a.select(KEYS), on=KEYS, how="semi").filter(c("fold") <= season)
        fk2 = f2.join(a.select(KEYS), on=KEYS, how="semi").filter(c("fold") <= season)
        say(f"  from {season} week {week}: {a.height:,} rows compared, columns that moved: {moved or 'none'}; "
            f"the baseline's folds to {season} that moved: {close(fk.sort('fold', *KEYS), fk2.sort('fold', *KEYS)) or 'none'}")  # fmt: skip


PARTS = {"baseline": baseline, "plant": plant, "fakes": fakes, "power": power, "audit": audit}

if __name__ == "__main__":
    part = sys.argv[1]
    PARTS[part]()
    out = paths.FUNNEL / "proof"
    out.mkdir(exist_ok=True)
    (out / f"{part}.txt").write_text("\n".join(LINES) + "\n", encoding="utf-8")
