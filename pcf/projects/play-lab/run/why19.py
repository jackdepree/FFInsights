import sys; sys.path.insert(0,'.')
from collections import Counter
from math import hypot
from multiprocessing import Pool
from statistics import median
import gate, world
from back import run_play
from world import draws
def one(i):
    for k,v in gate.ON.items(): setattr(world,k,v)
    st=dict(ever=[], at10=None, go=[], cross=None)
    orig=world.Play._last_man
    def spy(self,n):
        v=orig(self,n); b=self.men["RB"]; m=self.men[n]
        if not st["ever"] or st["ever"][-1]!=n: st["ever"].append(n)
        if v is None and (not st["go"] or st["go"][-1][0]!=n):
            d=hypot(b.x-m.x,b.y-m.y)
            st["go"].append((n,"within reach" if d<=world.ATTACK else "help near the back",round(d,1),round(b.y,1)))
        return v
    world.Play._last_man=spy
    def w(p,bk):
        b=p.men["RB"]
        if b.y>=10 and st["at10"] is None:
            st["at10"]={n:(m.y-b.y, bool(m.on), n in [x for _,x,_h in p.broken], n in [x for _,x in p.lunges]) for n,m in p.men.items() if not m.offense}
    try:
        run,box=gate.mix(i); play,_=run_play(run,box,draws(31338,i),"smart",w)
    finally: world.Play._last_man=orig
    return st
if __name__=="__main__":
    with Pool(4) as p: g=p.map(one,range(1500),chunksize=20)
    ten=[s for s in g if s["at10"] and not any(a>0 and not on for a,on,_,_ in s["at10"].values())]
    print(f"{len(ten)} plays reach 10 with no free man ahead")
    c=Counter()
    for s in ten:
        if not s["ever"]: c["there never was a last man"]+=1; continue
        n=s["ever"][-1]; a,on,br,lu=s["at10"][n]
        c["last man missed (broken tackle or lunge)" if br or lu else "last man is blocked" if on else "last man passed without a try"]+=1
    for k,v in c.most_common(): print(f"  {k}: {v/len(ten):.0%}")
    first=[s["go"][0] for s in ten if s["go"]]
    print("the first time a last man left his post:", {k: f"{v/len(first):.0%}" for k,v in Counter(x[1] for x in first).items()}, "median distance", median(x[2] for x in first), "back depth", median(x[3] for x in first))
