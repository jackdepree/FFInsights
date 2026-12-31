"""Which numbers stop the 1.0 search: ``python blocker11.py``, after ``search11.py``."""

import numpy as np
import refit10
import search11 as s

rows, c = s.screen_rows(), s.combos()
m, w, t = s.misses(rows), s.worst(rows), refit10.target()
ix = {n: k for k, n in enumerate(s.FIT)}
print("real", np.round(100 * np.array(t["target"]), 1).tolist(), t["times"])
print("best worst miss", round(float(w.min()), 2), "| within 3 bars", int((w <= 3).sum()), "| within 4", int((w <= 4).sum()))
both = (m[:, [ix["pressure"], ix["sack"]]] <= 2.6).all(1)
print("pressure and sack both within 2.6:", int(both.sum()))
for n in ("2.5-3", "3-4", "4+"):
    k = ix[n]
    print(f"  among them, {n}: middle {100 * np.median(rows[both, k]):.1f}, highest {100 * rows[both, k].max():.1f}, real {100 * t['target'][k]:.1f}")
mid = (m[:, [ix["2.5-3"], ix["3-4"]]] <= 2.6).all(1)
print("both middle windows within 2.6:", int(mid.sum()))
for n in ("pressure", "sack", "4+"):
    k = ix[n]
    print(f"  among them, {n}: lowest {100 * rows[mid, k].min():.1f}, middle {100 * np.median(rows[mid, k]):.1f}, real {100 * t['target'][k]:.1f}")
order = np.argsort(w)[:50]
for name in ("late", "psf", "bust"):
    j = s.NAMES.index(name)
    print(f"{name}: 50 nearest, middle {np.median(c[order, j]):.3f} (10th {np.percentile(c[order, j], 10):.3f}, 90th {np.percentile(c[order, j], 90):.3f}); all 1,000, middle {np.median(c[:, j]):.3f}")

three = mid & (m[:, ix["pressure"]] <= 2.6)
print("both middle windows and pressure within 2.6:", int(three.sum()), "| their sack rate: lowest", round(100 * rows[three, 1].min(), 1),
      "middle", round(100 * np.median(rows[three, 1]), 1), "| sacks per pressure, middle", round(100 * np.median(rows[three, 1] / rows[three, 0])), "% (real", round(100 * t["target"][1] / t["target"][0]), "%)")
import real  # noqa: E402

old = np.array([np.load(real.OUT.parent / "play_lab_next" / "refit10" / f"screen_{i}.npy") for i in range(400)])
print("for scale, 1.8's 400 settings, best worst miss:", round(float(s.worst(old).min()), 2))
