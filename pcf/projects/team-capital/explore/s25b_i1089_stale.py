"""I1089's stale test checked: the one-season-old gain less the older gain on 19 shuffled surprises, with nothing planted
and with an effect planted in one-season-old deals only (+0.1 sd of the outcome per sd of surprise)."""
import numpy as np
from concurrent.futures import ProcessPoolExecutor
import s25_i1089 as S

if __name__ == "__main__":
    x, _ = S.data()
    with ProcessPoolExecutor(4) as ex:
        for kind in ["ridge", "gbm"]:
            for lab, y in S.OUTS.items():
                d = 0.1 * x[y].std()
                real = S.job((kind, y, None, 0, False))
                no = np.array(list(ex.map(S.job, [(kind, y, s, 0, False) for s in range(19)])))
                pl = np.array(list(ex.map(S.job, [(kind, y, s, d, True) for s in range(19)])))
                a, b, r = no[:, 1] - no[:, 2], pl[:, 1] - pl[:, 2], real[1] - real[2]
                print(f"[{kind}, {lab}] real stale {r:+.2f}, beats {int((r > a).sum())} of 19 | nothing planted mean {a.mean():+.2f} (range {a.min():+.2f} to {a.max():+.2f}) | "
                      f"planted one-season-old only: mean {b.mean():+.2f} (range {b.min():+.2f} to {b.max():+.2f}), rose in {int((b > a).sum())} of 19; gains one/older {pl[:, 1].mean():+.2f}/{pl[:, 2].mean():+.2f}")
