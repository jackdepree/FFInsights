"""Gap runs with the second look before the line on and off, same plays and luck. Usage: python second_look.py <code dir>"""
import sys
from multiprocessing import Pool
from statistics import mean, median
sys.path.insert(0, sys.argv[1])
import back as B
from world import draws
from gate import mix
ORIG = B.Back.decide
def one(job):
    i, press, look = job
    def decide(self, play):
        if not look and play.run_call == "gap" and self.target is not None and play.men["RB"].y <= 0:
            return
        ORIG(self, play)
    B.Back.decide = decide
    p, _ = B.run_play(*mix(i), draws(99, i), "smart", None, press)
    return p.yards
if __name__ == "__main__":
    with Pool(4) as pool:
        for press in (4.0, 5.5):
            got = {look: pool.map(one, [(i, press, look) for i in range(1, 1000, 2)], chunksize=20) for look in (True, False)}
            for look, y in got.items():
                print(f"{press} second look {'on ' if look else 'off'}: gap 30+ {mean(v >= 30 for v in y):5.1%}  stuffed {mean(v <= 0 for v in y):5.1%}  median {median(y):5.2f}  mean {mean(y):5.2f}  n {len(y)}")
            a, b = got[True], got[False]
            d = [(x >= 30) - (z >= 30) for x, z in zip(a, b)]
            se = (sum((v - mean(d)) ** 2 for v in d) / (len(d) - 1) / len(d)) ** 0.5
            print(f"   30+ added by the second look: {mean(d):+.1%} (95% {mean(d) - 1.96 * se:+.1%} to {mean(d) + 1.96 * se:+.1%})")
