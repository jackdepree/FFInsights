"""Where a try misses on the search's movers: python misses.py TRY.py [--with A.py ...]
Gain (share of squared error removed, %) by position, season, volume and kind of move."""

import sys
from pathlib import Path

from common import c, np, pl

import change
import core
import paths

HERE = Path(__file__).resolve().parent
args = sys.argv[1:]
stack_paths = args[args.index("--with") + 1:] if "--with" in args else []
world = core.real_world()
field = change.Field(world)
pieces = []
for i, p in enumerate([*stack_paths, args[0]]):
    cr = core.walk_forward(Path(p).resolve(), world, paths.STAGES["search"]["credit_last"])
    use = bool(getattr(core.load_try(Path(p).resolve()), "USE_STAGES", False))
    pieces.append((f"w{i}" if i < len(stack_paths) else "try", cr, change.columns(cr, use)))
d, run, extra = field.run(pieces[:-1], pieces[-1], paths.STAGES["search"]["scored"])
rows = d.filter(pl.Series(run["rows"]))
e0, e1 = run["e0"], run["e1"]
print(f"{Path(args[0]).name}: {rows.height} movers, coefficient on value {run['coef'][-1]:+.4f}")
snaps = rows["snaps"].to_numpy()
cuts = np.quantile(snaps, [1 / 3, 2 / 3])
groups = {
    "position": rows["pos"].to_numpy(),
    "season": rows["t"].to_numpy().astype(str),
    "volume": np.where(snaps <= cuts[0], "low snaps", np.where(snaps >= cuts[1], "high snaps", "middle snaps")),
    "move": np.where(rows["changed_team"].to_numpy() == 1, "changed team", "passer change only"),
}
ids = rows["gsis_id"].to_numpy().astype(str)
for name, g in groups.items():
    parts = []
    for v in np.unique(g):
        m = g == v
        gain = core.boot_gain(e0[m], e1[m], ids[m])
        parts.append(f"{v} {gain[0]:+.2f} ({gain[1]:+.2f} to {gain[2]:+.2f}, n {int(m.sum())})")
    print(f"  {name}: " + "; ".join(parts))
