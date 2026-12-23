"""Finishes scrimmage 3's final test (PLAN.md): the frozen files less `split()`, on both eras, once.

    python pooled_gate.py LAP3_FOLDER     the search branch's pcf/projects/loop/lap3"""

import ast
import json
import sys
import tempfile
from pathlib import Path

LAP3 = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(LAP3 / "scorer"))
import paths  # noqa: E402, F401
import change  # noqa: E402
import core  # noqa: E402
import era  # noqa: E402
import score  # noqa: E402

HERE = Path(__file__).resolve().parent


def without_split(path: Path, to: Path) -> Path:
    src = path.read_text(encoding="utf-8")
    lines = src.splitlines(keepends=True)
    for n in reversed(ast.parse(src).body):
        if isinstance(n, ast.FunctionDef) and n.name.startswith("split"):
            del lines[n.lineno - 1 : n.end_lineno]
    out = to / path.name
    out.write_text("".join(lines), encoding="utf-8")
    return out


def main() -> None:
    world = core.real_world()
    field = change.Field(world)
    shrunk = LAP3 / "scorer" / "proofs" / "shrunk.py"
    _, _, cr, cols = score.prepare(shrunk, world, "gate")
    stack = [("w0", cr, cols)]
    seasons = paths.STAGES["gate"]["scored"]
    res = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("stack", "r4b_defense_out", "r4d_earn_pooled"):
            frozen = LAP3 / "tries" / f"{name}.py"
            f = without_split(frozen, Path(tmp))
            _, _, credit, k = score.prepare(f, world, "gate")
            _, _, asis, _ = score.prepare(frozen, world, "gate")
            a, b = credit.sort(core.KEYS), asis.sort(core.KEYS)
            same = a.select(core.KEYS).equals(b.select(core.KEYS)) and all(
                (a[x].is_null() == b[x].is_null()).all() and ((a[x] - b[x]).abs().max() or 0) < 1e-12 for x in ("value", *k))  # threads change the last digit
            assert same, "taking out split() changed the credit"
            this = ("try", credit, k)
            first = change.moves(field, stack, this, seasons, core.COPIES, False)
            print(f"\n{name}: 2023-2024 again {[round(x, 2) for x in first['gain']]}, beats {first['copies_beaten']} (must match the search's look)")
            try:
                old = score.old_era([shrunk, f], [*stack, this], world)
            except era.Flagged as e:
                print("  FLAGGED:", e)
                res[name] = {"flagged": str(e)}
                continue
            p = era.pooled(field, stack, this, old["field"], old["pieces"][:-1], old["pieces"][-1], seasons)
            ok = era.passes(p)
            print(f"  both eras: {p['gain'][0]:+.2f}% ({p['gain'][1]:+.2f} to {p['gain'][2]:+.2f}), beats {p['copies_beaten']} of 19, right way {p['direction_ok']}, n {p['n']}, credit agrees r {old['agreement']:.2f}: {'PASS' if ok else 'not shown'}")
            print(score._line("  2010-2016", p["old"]))
            print(score._line("  2023-2024", p["new"]))
            res[name] = {"passed": ok, "agreement": old["agreement"], **p}
    (HERE / "pooled_gate.json").write_text(json.dumps(res, default=float, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
