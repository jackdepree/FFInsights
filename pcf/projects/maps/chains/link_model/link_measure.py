"""The one program that measures links. Open links (train and tune families) go to
links_open.csv; final, half-new, CEO and check-era values go to sealed/. It prints row counts
only, never a value. Run after link_inputs.py (METHOD.md)."""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import polars as pl

import link_core as core

c = pl.col
HERE = Path(__file__).resolve().parent
SEALED = HERE / "sealed"


def measure(p: core.Position, links: list[dict], era: tuple[int, int], seed: int) -> list[dict]:
    xs, zs, ys = core.tables_for(p, era)
    point = core.link(xs, zs, ys)
    se = core.bootstrap_se(xs, zs, ys, seed=seed)
    index = {s: j for j, s in enumerate(p.names)}
    pairs_b = [np.where(np.isfinite(z) & np.isfinite(y), 1.0, 0.0) for z, y in zip(zs, ys)]
    out = []
    for x in links:
        i, j = index[x["a"]], index[x["b"]]
        r, s, n, rab = point["r"][i, j], se[i, j], point["n"][i, j], point["r_ab"][i, j]
        if n < core.MIN_PAIRS or not (np.isfinite(r) and np.isfinite(s)) or s <= 0 \
                or rab * rab > core.MAX_R_AB:
            continue
        who = np.zeros(len(p.players), dtype=bool)
        for t, mb in zip(xs, pairs_b):
            who |= np.isfinite(t[:, i]) & (mb[:, j] > 0)
        out.append(dict(position=p.pos, a=x["a"], b=x["b"], part=x["part"], ceo=x["ceo"],
                        excluded=int(x["same_family"] == "1" or x["overlap"] == "1"),
                        r=float(r), se=float(s), n=int(n), players=int(who.sum())))
    return out


def main() -> None:
    players, stats, links = core.load_players(), core.read_stats(), core.planned()
    first = core.link_spec.stat_list.FIRST
    source = {s["stat"]: s["source"] for s in stats}
    main_rows, check_rows = [], []
    for k, pos in enumerate(core.link_spec.POSITIONS):
        p = core.Position(players, pos, stats)
        mine = [x for x in links if x["position"] == pos]
        main_rows += measure(p, mine, core.MAIN, seed=2026 + k)
        old = [x for x in mine if x["ceo"] != "claim"
               and max(first[source[x["a"]]], first[source[x["b"]]]) <= core.CHECK[1] - 1]
        check_rows += measure(p, old, core.CHECK, seed=3026 + k)
        print(pos, "done", flush=True)

    frame = pl.DataFrame(main_rows)
    kept_apart = c("ceo") != ""
    opened = frame.filter(c("part").is_in(["train", "tune"]) & ~kept_apart)
    opened.drop("ceo").write_csv(HERE / "links_open.csv", float_precision=6)
    SEALED.mkdir(exist_ok=True)
    files = {
        "final_values.parquet": frame.filter((c("part") == "final") & ~kept_apart),
        "half_values.parquet": frame.filter((c("part") == "half") & ~kept_apart),
        "ceo_values.parquet": frame.filter(kept_apart),
        "check_values.parquet": pl.DataFrame(check_rows),
    }
    lines = []
    for name, f in files.items():
        f.write_parquet(SEALED / name)
        lines.append(f"{hashlib.sha256((SEALED / name).read_bytes()).hexdigest()}  {name}")
    (SEALED / "SHA256.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("rows: links_open", opened.height, "|",
          " | ".join(f"{n} {f.height}" for n, f in files.items()))


if __name__ == "__main__":
    main()
