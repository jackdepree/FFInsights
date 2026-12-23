"""Search helper (not a try): run one try through score.py and print one table row plus the sign of each column.
Usage: python tools.py <try.py> [search|gate]. The sign check is descriptive: correlation of each returned column
with (over - the stat's over rate) on the stage's own lines, to see which way the information pushes."""
import json, subprocess, sys, os
from pathlib import Path
import numpy as np, polars as pl
HERE = Path(__file__).resolve().parent
SCORER = HERE.parent / "scorer"
DATA = Path("C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/interim/loop_lap1")
PY = sys.executable
c = pl.col

def direction(path, stage):
    sys.path.insert(0, str(SCORER))
    import importlib.util
    spec = importlib.util.spec_from_file_location("t", path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    d = DATA / stage
    lines = pl.read_parquet(d / "lines.parquet"); hist = pl.read_parquet(d / "history.parquet")
    out = pl.read_parquet(d / "outcomes.parquet").filter(~c("void") & ~c("push"))
    rows = []
    for w in sorted(lines["gw"].unique().to_list()):
        r = m.forecast(hist.filter(c("gw") < w), lines.filter(c("gw") == w).clone())
        rows.append(r)
    r = pl.concat(rows, how="diagonal").join(out.select("gsis_id", "game_id", "stat", "over"), on=["gsis_id", "game_id", "stat"])
    r = r.with_columns((c("over") - c("over").mean().over("stat")).alias("_y"))
    res = {}
    for col in [x for x in r.columns if x not in ("gsis_id", "game_id", "stat", "over", "_y", "p_over")]:
        x = r[col].cast(pl.Float64).fill_null(0).fill_nan(0).to_numpy(); y = r["_y"].to_numpy()
        nz = x != 0
        res[col] = (round(float(np.corrcoef(x, y)[0, 1]), 3) if x.std() > 0 else None, int(nz.sum()))
    return res

if __name__ == "__main__":
    p = Path(sys.argv[1]).resolve(); stage = sys.argv[2] if len(sys.argv) > 2 else "search"
    r = subprocess.run([PY, str(SCORER / "score.py"), str(p), "--stage", stage, "--by", "search-sonnet"], capture_output=True, text=True, cwd=SCORER)
    if r.returncode: print("score.py failed:", (r.stdout + r.stderr)[-500:]); sys.exit()
    last = json.loads((DATA / "tries.jsonl").read_text().strip().splitlines()[-1])
    if last["status"] != "ok":
        print("NOT OK:", last["status"], (r.stdout + r.stderr)[-600:]); sys.exit()
    R = last["result"]; q = R["quarter"]
    qs = {k: round(v[0], 1) for k, v in q["by_stat"].items()}
    best = max(R["by_stat"].items(), key=lambda kv: abs(kv[1][0]))
    print(f"{p.stem}: gain {R['gain'][0]:+.3f}% (90% {R['gain'][1]:+.3f} to {R['gain'][2]:+.3f}); games {R['gain_games'][1]:+.3f} to {R['gain_games'][2]:+.3f}; copies {R['copies_beaten']}/19; "
          f"quarter {q['all'][0]:.1f}% vs opp {q['opponent'][0]:.1f}%, moved-way {q['lift'][0]:.1f}%; moves furthest: {best[0]} {best[1][0]:+.3f}%; search_bar={last['search_bar']} gate={last['gate']} sha={last['try_sha']}")
    if "--nodir" not in sys.argv:
        try: print("  direction (corr with over, nonzero rows):", direction(p, stage))
        except Exception as e: print("  direction failed:", repr(e)[:200])
