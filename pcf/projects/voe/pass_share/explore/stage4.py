# ruff: noqa: E501
"""Stage 4, the hunches (RULES.md): H405 and its twin I1629, H406's twin I1628. Also the open holes'
counts and the replacement levels. `plant <claim> [draws]`, then `open <claim>`; `holes`.

Claims: h405 (contested, 20+ air yards, 2022-2024), i1629 (every 20+ air yards), i1628 (after the
catch, completions under 10 air yards).
"""

from __future__ import annotations

import json
import sys

import common as C
import numpy as np
import polars as pl
import stage1 as S1

c = pl.col
LR80 = 1.642  # chi-square(1), 80%
Z80 = 1.2816


def rows(claim: str) -> tuple[pl.DataFrame, str]:
    f = C.plays().filter("targeted")
    if claim == "h405":
        ftn = C.read("play/ftn", 2022).select("game_id", c("play_id").cast(f["play_id"].dtype), "is_contested_ball")
        return f.join(ftn, on=["game_id", "play_id"]).filter(c("is_contested_ball"), c("air") >= 20), "A"
    if claim == "i1629":
        return f.filter(c("air") >= 20), "A"
    return f.filter(c("comp") == 1, c("air") < 10), "B"


def planted_truth(claim: str) -> dict:
    cal = json.loads((C.OUT / "calib.json").read_text())
    part = rows(claim)[1]
    total, lasting = cal[part]["total"], cal[part]["lasting"]
    if claim == "i1628":  # the CEO's order: receiver 65, design 20, passer 15
        return C.truth_var(0.15 / 0.80, 0.20, total, lasting)
    return C.truth_var(0.55, S1.DESIGN, total, lasting)


def told(d: C.Design, y: np.ndarray) -> dict:
    """The split against 50/50, and whether either man's spread can be zero."""
    full = C.fit(d, y)
    equal = C.fit(d, y, equal=True)
    out = {"shares": C.shares(full["var"]), "lr_half": equal["nll"] - full["nll"]}
    for name in ("passer", "receiver"):
        rest = C.fit(d, y, terms=[k for k in C.TERMS if k not in C.PAIR[name]])
        out[f"lr_no_{name}"] = rest["nll"] - full["nll"]
    out["told"] = bool(out["lr_half"] > LR80)
    out["zero_in_range"] = bool(min(out["lr_no_passer"], out["lr_no_receiver"]) < LR80)
    out["var"] = full["var"]
    return out


def diffs(s: dict) -> tuple[float, float]:
    return s["receiver"] - s["design"], s["design"] - s["passer"]


def plant(claim: str, draws: int) -> None:
    f, part = rows(claim)
    d, noise, var = C.Design(f), S1.Noise(f, part), planted_truth(claim)
    print(f"{claim}: {f.height} plays", flush=True)
    got = []
    for i in range(draws):
        rng = np.random.default_rng(6000 + i)
        y = noise.draw(rng) + C.effects(d, var, rng)
        if claim == "i1628":
            got.append(C.shares(C.fit(d, y)["var"]))
        else:
            r = told(d, y)
            got.append({**r["shares"], "told": r["told"], "zero": r["zero_in_range"]})
        if i % 10 == 0:
            print(f"{claim} draw {i + 1}/{draws}", flush=True)
    out: dict = {"plays": f.height, "draws": draws, "truth": C.shares(var)}
    out["mean"] = {k: float(np.mean([g[k] for g in got])) for k in ("passer", "receiver", "design", "split")}
    if claim == "i1628":
        x = np.array([diffs(g) for g in got])
        sd = x.std(axis=0)
        out["sd_of_differences"] = sd.tolist()
        out["found"] = float(np.mean((x - Z80 * sd > 0).all(axis=1)))
    else:
        out["told"] = float(np.mean([g["told"] for g in got]))
        out["zero_in_range"] = float(np.mean([g["zero"] for g in got]))
        out["found"] = float(np.mean([g["told"] and not g["zero"] and g["split"] > 0.5 for g in got]))
    (C.OUT / f"plant4_{claim}.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1), flush=True)


def open_(claim: str, draws: int = 200) -> None:
    f, part = rows(claim)
    d, y = C.Design(f), f[part].to_numpy().astype(float)
    out = told(d, y)
    out["plays"] = f.height
    boot = []
    base = C.fit(d, y)
    for i in range(draws):  # parametric bootstrap from the fitted spreads and the real noise
        rng = np.random.default_rng(7000 + i)
        sim = S1.Noise(f, part).draw(rng) + C.effects(d, base["var"], rng)
        boot.append(C.shares(C.fit(d, sim, start=base["x"])["var"]))
        if i % 10 == 0:
            print(f"{claim} range draw {i + 1}/{draws}", flush=True)
    out["range80"] = {k: [float(np.quantile([b[k] for b in boot], q)) for q in (0.1, 0.9)] for k in boot[0]}
    x = np.array([diffs(b) for b in boot])
    out["difference80"] = {n: [float(np.quantile(x[:, i], q)) for q in (0.1, 0.9)]
                           for i, n in enumerate(("receiver_less_design", "design_less_passer"))}  # fmt: skip
    (C.OUT / f"stage4_{claim}.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1), flush=True)


def holes() -> None:
    """The open holes' counts (RULES): printed, not fixed."""
    q = C.plays().filter("targeted").select("game_id", "play_id", "season")
    cols = ["game_id", "play_id", "season", "fumble_lost", "complete_pass", "penalty_type", "receiver_player_id", "play_type"]
    p = C.read("play/pbp").select(cols).with_columns(c("play_id").cast(q["play_id"].dtype))
    ftn = C.read("play/ftn", 2022).select("game_id", c("play_id").cast(q["play_id"].dtype), "is_throw_away")
    out = {
        "fumbles lost after a catch": q.join(p.filter(c("fumble_lost") == 1, c("complete_pass") == 1), on=["game_id", "play_id"], how="semi").height,
        "throwaways charged to a receiver, 2022-2024": q.join(ftn.filter(c("is_throw_away")), on=["game_id", "play_id"], how="semi").height,
        "pass interference penalties": p.filter(c("penalty_type").str.contains("Pass Interference")).height,
        "of those, plays with no snap counted (no receiver named)": p.filter(c("penalty_type").str.contains("Pass Interference"), c("play_type") == "no_play").height,
        "of those, counted as targets here": q.join(p.filter(c("penalty_type").str.contains("Pass Interference")), on=["game_id", "play_id"], how="semi").height,
        "targets": q.height,
    }  # fmt: skip
    (C.OUT / "holes.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "holes":
        holes()
    elif sys.argv[1] == "plant":
        plant(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 200)
    else:
        open_(sys.argv[2])
