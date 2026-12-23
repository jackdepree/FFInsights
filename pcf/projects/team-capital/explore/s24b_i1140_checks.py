"""Follow-ups on I1140, added after s24's result: a planted check on SHUFFLED wear (s24's planted on the real wear
didn't read as an increment), which part of wear carries the gain, and which way it pushes the price."""
import numpy as np, pandas as pd, fitlib as F, dealprep as D, s24_b_i1140 as S
from concurrent.futures import ProcessPoolExecutor
PARTS = {"snaps played (career, last three)": ["career_snaps", "snaps_3"], "games missed": ["missed_1", "missed_3", "missed_career"], "a back's touches": ["rb_touches", "rb_touches_3"]}


def planted(a):
    kind, d, seed = a
    v, full, _ = S.data()
    v = S.shuffle(v, S.WEAR, seed)
    res = v.career_snaps - np.polyval(np.polyfit(v.age, v.career_snaps, 1), v.age)
    v["yp"] = v[D.T] + d * res / res.std()
    pa = F.walk(v, full, "yp", "Y", S.TEST, kind); pb = F.walk(v, full + S.WEAR, "yp", "Y", S.TEST, kind)
    e = ((v.yp - pa) ** 2)[pa.notna()].mean()
    return D.cgain(v, pa, pb, target="yp", B=5)[0], 100 * d * d / e


def main():
    v, full, _ = S.data()
    print("planted on shuffled wear (mean of 5 shuffles): gain found against the most the planted part is worth")
    with ProcessPoolExecutor(4) as ex:
        for kind in ["gbm", "ridge"]:
            for d in [0.0, 0.15, 0.3]:
                r = np.array(list(ex.map(planted, [(kind, d, s) for s in range(5)])))
                print(f"  [{kind}] planted {d} cap points per sd of career snaps: found {r[:,0].mean():+.2f}%, about {r[:,1].mean():.1f}% planted")
    for kind in ["gbm", "ridge"]:
        pa = F.walk(v, full, D.T, "Y", S.TEST, kind)
        print(f"\n[{kind}] by part of wear, beside the full baseline")
        for lab, cols in PARTS.items():
            print(f"  {lab}: " + D.fg(D.cgain(v, pa, F.walk(v, full + cols, D.T, 'Y', S.TEST, kind), B=600)))
        pb = F.walk(v, full + S.WEAR, D.T, "Y", S.TEST, kind)
        print(f"  without 2023: " + D.fg(D.cgain(v, pa, pb, B=600, mask=v.Y != 2023)))
        # which way: the forecast's change from adding wear, by fifth of career snaps at the same age and year
        t = v[v.Y.isin(S.TEST)].copy()
        t["res"] = t.career_snaps - t.groupby([t.Y, t.age.round()]).career_snaps.transform("mean")
        t["f"] = pd.qcut(t.res, 5, labels=False); t["chg"] = (pb - pa)[t.index]; t["miss"] = t[D.T] - pa[t.index]
        g = t.groupby("f")[["res", "chg", "miss"]].mean()
        print("  by fifth of career snaps beyond others of his age (fewest to most): snaps " + ", ".join(f"{x:+.0f}" for x in g.res)
              + "; real price less the baseline's forecast " + ", ".join(f"{x:+.3f}" for x in g.miss) + "; wear moves the forecast " + ", ".join(f"{x:+.3f}" for x in g.chg))


if __name__ == "__main__":
    main()
