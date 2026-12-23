"""The scorer's proofs: planted edges, power, 200 random columns, cheats. Output in proof/.

    python prove.py plants|power|fakes|cheats
Everything runs on the frozen files of the two stages; a plant changes the OUTCOMES the scorer reads
(a fake edge) and hands the scorer the matching column as the try's information.
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import json
import sys
import time
from pathlib import Path

import numpy as np
import polars as pl

import core
import score as S

PROOF = paths.HERE / "proof"
SHARE = 0.25  # the share of lines a plant flags
STAGES = ("search", "gate")


def planted(F0: dict, seed: int, edge_pts: float):
    """A frame whose outcomes carry a fake edge, and the information column that finds it. A random
    quarter of the lines is flagged with a random side; on those lines the outcome is moved toward
    the flagged side just enough to raise that side's win rate by `edge_pts` points. The information
    is +1 / -1 / 0 (the flagged side)."""
    rng = np.random.default_rng(seed)
    n = len(F0["over"])
    flag = rng.random(n) < SHARE
    sign = rng.choice([-1.0, 1.0], n)
    over = F0["over"].copy()
    if edge_pts > 0:
        win = (over == 1) == (sign > 0)
        w0 = win[flag].mean()
        flip = flag & ~win & (rng.random(n) < edge_pts / 100 / (1 - w0))
        over[flip] = 1 - over[flip]
    F = dict(F0)
    F["over"] = over
    F["p0"] = core.opponent(F["gw"], F["stat"], over)
    return F, (flag * sign)[:, None]


def run_plant(data, F0, seed, e, copies=core.COPIES):
    F, X = planted(F0, seed, e)
    return core.score(data, None, F=F, X=X, copies=copies)


def brief(r: dict) -> dict:
    return {"gain": r["gain"], "gain_nats_1000": r["gain_nats_1000"], "quarter": r["quarter"]["all"], "lift": r["quarter"]["lift"],
            "copies_beaten": r["copies_beaten"], "search": S.search_pass(r), "gate": S.gate_pass(r)}  # fmt: skip


def plants(reps: int = 10) -> None:
    out = {}
    for st in STAGES:
        data = core.load_stage(st)
        F0 = core.frame(data)
        out[st] = {}
        for e in (0, 1, 2, 3, 5):
            rows = [brief(run_plant(data, F0, 100 + k, e)) for k in range(reps)]
            ctrl = [brief(run_plant(data, F0, 100 + k, 0)) for k in range(reps)] if e else rows
            lift = [r["lift"][0] - c["lift"][0] for r, c in zip(rows, ctrl)]
            q = [r["quarter"][0] - c["quarter"][0] for r, c in zip(rows, ctrl)]
            out[st][e] = {"mean_gain": float(np.mean([r["gain"][0] for r in rows])), "mean_lower": float(np.mean([r["gain"][1] for r in rows])),
                          "mean_found_lift_pts": float(np.mean(lift)), "mean_found_quarter_pts": float(np.mean(q)),
                          "copies_beaten_mean": float(np.mean([r["copies_beaten"] for r in rows])), "search_pass": float(np.mean([r["search"] for r in rows])),
                          "gate_pass": float(np.mean([r["gate"] for r in rows])), "mean_nats_1000": float(np.mean([r["gain_nats_1000"] for r in rows]))}  # fmt: skip
            print(st, e, {k: round(v, 3) for k, v in out[st][e].items()}, flush=True)
    (PROOF / "plants.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    lines = [f"Planted edges, mean of {reps} random plants per cell (a plant flags a random {int(SHARE * 100)}% of lines with a random side and moves the outcomes so that side wins the given points more).",
             "found = the win rate of the quarter of lines it moves furthest from the opponent (betting the way it moved), minus the same on the same flags with nothing planted.", ""]  # fmt: skip
    lines.append(f"{'stage':7s}{'planted':>8s}{'gain %':>9s}{'lower end':>10s}{'found lift pts':>16s}{'found quarter pts':>19s}{'copies beaten':>15s}{'search bar':>12s}{'gate':>7s}")
    for st in STAGES:
        for e, v in out[st].items():
            lines.append(f"{st:7s}{e:>8}{v['mean_gain']:>+9.3f}{v['mean_lower']:>+10.3f}{v['mean_found_lift_pts']:>+16.2f}{v['mean_found_quarter_pts']:>+19.2f}{v['copies_beaten_mean']:>15.1f}{v['search_pass']:>12.0%}{v['gate_pass']:>7.0%}")
    (PROOF / "plants.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def power(reps: int = 30) -> None:
    grid = (0.5, 1, 1.5, 2, 3, 4, 5, 6, 8)
    out = {}
    for st in STAGES:
        data = core.load_stage(st)
        F0 = core.frame(data)
        out[st] = {}
        for e in grid:
            rows = [brief(run_plant(data, F0, 500 + k, e)) for k in range(reps)]
            out[st][e] = {"search": float(np.mean([r["search"] for r in rows])), "gate": float(np.mean([r["gate"] for r in rows])),
                          "interval_above_0": float(np.mean([r["gain"][1] > 0 for r in rows])), "gain": float(np.mean([r["gain"][0] for r in rows])),
                          "nats_1000": float(np.mean([r["gain_nats_1000"] for r in rows]))}  # fmt: skip
            print(st, e, out[st][e], flush=True)
    (PROOF / "power.json").write_text(json.dumps(out, indent=1), encoding="utf-8")

    def at80(st, key):
        xs = [e for e in grid]
        ys = [out[st][e][key] for e in grid]
        for i in range(1, len(xs)):
            if ys[i] >= 0.8 > ys[i - 1]:
                return xs[i - 1] + (0.8 - ys[i - 1]) * (xs[i] - xs[i - 1]) / (ys[i] - ys[i - 1])
        return xs[0] if ys[0] >= 0.8 else None

    lines = [f"Power: share of {reps} random plants (a random quarter of lines, a planted edge in win-rate points) that pass, by stage.", ""]
    lines.append(f"{'edge pts':>9s}" + "".join(f"{st + ' ' + k:>22s}" for st in STAGES for k in ("rule", "gain %", "milli-nats")))
    for e in grid:
        row = f"{e:>9}"
        for st in STAGES:
            v = out[st][e]
            row += f"{v['search'] if st == 'search' else v['gate']:>22.0%}{v['gain']:>22.3f}{v['nats_1000']:>22.2f}"
        lines.append(row)
    lines.append("")
    for st, key in (("search", "search"), ("gate", "gate"), ("gate", "interval_above_0")):
        a = at80(st, key)
        lines.append(f"smallest planted edge seen 80% of the time, {st} stage, {'its pass rule' if key != 'interval_above_0' else 'interval above 0 alone'}: " + ("above 8 pts" if a is None else f"about {a:.1f} points of win rate on the flagged quarter"))
    (PROOF / "power.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def fakes(n: int = 200) -> None:
    """200 random columns (one value per line, the same column on both stages), scored like any try."""
    gate = core.load_stage("gate")
    Fg = core.frame(gate)
    search = core.load_stage("search")
    Fs = core.frame(search)
    kg = Fg["t"].select(core.KEYS)
    ks = Fs["t"].select(core.KEYS).join(kg.with_row_index("i"), on=core.KEYS, how="left")["i"].to_numpy()
    res = []
    for k in range(n):
        z = np.random.default_rng(9000 + k).standard_normal(len(kg))[:, None]
        rs = core.score(search, None, F=Fs, X=z[ks])
        rg = core.score(gate, None, F=Fg, X=z)
        res.append({"k": k, "search_gain": rs["gain"], "search_copies": rs["copies_beaten"], "search_pass": S.search_pass(rs),
                    "gate_gain": rg["gain"], "gate_copies": rg["copies_beaten"], "gate_pass": S.gate_pass(rg),
                    "gate_search_bar": S.search_pass(rg)})  # fmt: skip
        if k % 20 == 0:
            print(k, flush=True)
    (PROOF / "fakes.json").write_text(json.dumps(res), encoding="utf-8")
    sp = sum(r["search_pass"] for r in res)
    gp = sum(r["gate_pass"] for r in res)
    both = sum(r["search_pass"] and r["gate_pass"] for r in res)
    iv = sum(r["gate_gain"][1] > 0 for r in res)
    best = sorted(res, key=lambda r: -r["search_gain"][0])[:5]
    lines = [f"{n} random columns, scored like any try (19 copies each).",
             f"search stage (2024): the search bar (gain above 0 and more than 15 of 19 copies) passes {sp} of {n}",
             f"gate stage (2025 weeks 1-13), read on its own: the gate (gain above 0 and 19 of 19; the card, changed 2026-12-22) passes {gp} of {n}; 90% interval above 0 as well: {sum(r["gate_gain"][1] > 0 and r["gate_pass"] for r in res)}",
             f"passing the search bar on 2024 and then the gate on 2025: {both} of {n}",
             f"mean gain of a random column: search {np.mean([r['search_gain'][0] for r in res]):+.3f}%, gate {np.mean([r['gate_gain'][0] for r in res]):+.3f}%",
             "luckiest five on the search stage: " + "; ".join(f"#{r['k']} {r['search_gain'][0]:+.3f}% ({r['search_copies']}/19) then gate {r['gate_gain'][0]:+.3f}%" for r in best)]  # fmt: skip
    (PROOF / "fakes.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


CHEAT = '''"""{idea}"""

import os
import polars as pl

c = pl.col


def forecast(past, now):
    h = pl.read_parquet(os.environ["LOOP_DATA_DIR"] + "/history.parquet")
    w = now["gw"][0]
    allgw = sorted(h["gw"].unique().to_list())
    target = {target}
    h = h.filter(c("gw") == target).select("gsis_id", "game_id", y=pl.concat_list("passing_yards", "rushing_yards", "receiving_yards", "receptions"))
    j = now.join(h, on=["gsis_id", "game_id"], how="left", maintain_order="left")
    names = ["passing_yards", "rushing_yards", "receiving_yards", "receptions"]
    y = pl.Series([r[names.index(s)] if r is not None else None for r, s in zip(j["y"].to_list(), j["stat"].to_list())], dtype=pl.Float64)
    return now.select("gsis_id", "game_id", "stat").with_columns(peek=(y - now["close"]))
'''


def cheats() -> None:
    import core as K

    lines = []
    d = PROOF / "cheats"
    d.mkdir(exist_ok=True)
    for name, idea, target in (("peek_own", "Cheat: reads this week's own results.", "w"),
                               ("peek_next", "Cheat: reads next week's results.", "min([g for g in allgw if g > w] or [w])")):  # fmt: skip
        f = d / f"cheat_{name}.py"
        f.write_text(CHEAT.format(idea=idea, target=target), encoding="utf-8")
        try:
            K.check_file(f)
            lines.append(f"{name}: NOT refused by the file rules")
        except K.Rejected as e:
            lines.append(f"{name}: refused by the file rules: {e}")
        for st in STAGES:
            data = K.load_stage(st)
            try:
                K.run_try(f, data, 1)
                lines.append(f"{name} on {st}: NOT caught by the look-ahead check")
            except K.LookAhead as e:
                lines.append(f"{name} on {st}: caught by the look-ahead check ({str(e)[:110]}...)")
    (PROOF / "cheats.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def rules(reps: int = 60) -> None:
    """Gate alternatives, on the gate stage: how often a planted edge and a random column pass each rule."""
    data = core.load_stage("gate")
    F0 = core.frame(data)
    alt = {"the card's old gate: 90% interval above 0 and 19 of 19 copies": lambda r: r["gain"][1] > 0 and r["copies_beaten"] == 19,
           "gain above 0 and 19 of 19 copies": lambda r: r["gain"][0] > 0 and r["copies_beaten"] == 19,
           "gain above 0 and 18+ of 19 copies": lambda r: r["gain"][0] > 0 and r["copies_beaten"] >= 18}  # fmt: skip
    lines = [f"Gate rules on the gate stage: share of {reps} random plants that pass, by planted edge (points of win rate on a flagged quarter), and of the 200 random columns (fakes.json).", ""]
    fk = json.loads((PROOF / "fakes.json").read_text(encoding="utf-8"))
    res = {e: [run_plant(data, F0, 700 + k, e) for k in range(reps)] for e in (0, 2, 3, 4, 5)}
    for name, f in alt.items():
        row = "; ".join(f"{e} pts: {np.mean([f(r) for r in rs]):.0%}" for e, rs in res.items())
        fake = sum(f({"gain": r["gate_gain"], "copies_beaten": r["gate_copies"], "quarter": {"all": [100]}}) for r in fk)
        lines.append(f"{name}\n    {row}; random columns passing: {fake} of {len(fk)}")
    (PROOF / "gate_rules.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def audit() -> None:
    """The frozen lines use no result from their own week or later: rebuild with every player and team result
    of week W on made different (x7 + 3), and every column of every line up to W must be identical."""
    import build_data as B

    real = B.stack
    lines = []
    for stage, cut in (("search", 202410), ("gate", 202509)):
        base = B.build(paths.DATA, stage)["lines"]
        w = lambda df: (pl.col("game_id").str.slice(0, 4).cast(pl.Int32) * 100 + pl.col("game_id").str.slice(5, 2).cast(pl.Int32))  # noqa: E731

        def scrambled(data, table, seasons, real=real, cut=cut):
            df = real(data, table, seasons)
            if table in ("player_game/stats", "player_game/snaps", "team_game/stats"):
                num = [x for x, t in df.schema.items() if t.is_numeric() and x not in ("season",)]
                df = df.with_columns([pl.when(w(df) >= cut).then(pl.col(x) * 7 + 3).otherwise(pl.col(x)).alias(x) for x in num])
            return df

        B.stack = scrambled
        try:
            alt = B.build(paths.DATA, stage)["lines"]
        finally:
            B.stack = real
        a, b = base.filter(pl.col("gw") <= cut).sort(core.KEYS), alt.filter(pl.col("gw") <= cut).sort(core.KEYS)
        bad = [x for x in a.columns if not (a[x].equals(b[x]) or (a[x].dtype.is_float() and np.allclose(a[x].to_numpy(), b[x].to_numpy(), equal_nan=True, rtol=1e-12)))]
        lines.append(f"{stage}: results of week {cut} on scrambled: {a.height:,} lines up to week {cut} (that week included), {len(a.columns)} columns, columns that moved: {bad or 'none'}")
        moved = base.filter(pl.col("gw") > cut).sort(core.KEYS)["games_played"].to_numpy(), alt.filter(pl.col("gw") > cut).sort(core.KEYS)["games_played"].to_numpy()
        lines.append(f"  control: later weeks' columns do change when results change: {'yes' if not np.array_equal(moved[0], moved[1], equal_nan=True) else 'NO (the control failed)'}")
    (PROOF / "audit.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    PROOF.mkdir(exist_ok=True)
    t0 = time.time()
    {"plants": plants, "power": power, "fakes": fakes, "cheats": cheats, "audit": audit, "rules": rules}[sys.argv[1]]()
    print(f"{time.time() - t0:.0f} s")
