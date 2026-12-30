"""Version 2.3 trace: where the back runs, and the box of 6 with the box of 7's linebacker spots. Run: python box_align23.py"""
import sys; sys.path.insert(0,'.')
from multiprocessing import Pool
from statistics import mean, median
import gate, search, world
from back import run_play
from world import draws, DT

def one(job):
    var,box,i=job
    search.apply(search.NOW)
    world.WIDE_SIX = False  # traced before the 2.3 switch
    orig=world.lineup
    def lu(b,e=0):
        s=orig(b,e)
        if var=="six with 7's LB spots" and b==6: s["LLB"]=(-3.0,4.5,"lb"); s["RLB"]=(3.4,4.5,"lb")
        if var=="one high (6th man deep middle, S2 gone)" and b==6: s["FS"]=(0.0,12.0,"safety"); s["S2"]=(0.0,60.0,"safety")
        return s
    world.lineup=lu
    seen={}
    def w(p,b):
        r=p.men["RB"]
        if r.y>=0 and "x" not in seen: seen["x"]=r.x
        if p.t>=1.5 and "t" not in seen: seen["t"]={n:(p.men[n].x,p.men[n].y,bool(p.men[n].on)) for n in p.men if n in ("RB","DT","NT","LLB","RLB","MLB","RE","LE")}
    try:
        run=gate.mix(i)[0]; p,_=run_play(run,box,draws(8610,i),"smart",w)
    finally: world.lineup=orig
    return dict(run=run,five=p.end=="drawn",x=seen.get("x"),t=seen.get("t"),sheds=[n for _,n in p.sheds_log],aim=p.aim)

if __name__=="__main__":
    with Pool(4) as pool:
        for var,b in (("lab now",6),("lab now",7),("lab now",8),("six with 7's LB spots",6),("one high (6th man deep middle, S2 gone)",6)):
            r=pool.map(one,[(var,b,i) for i in range(2000)],chunksize=20)
            for run in ("zone","gap"):
                s=[p for p in r if p["run"]==run]; xs=[p["x"] for p in s if p["x"] is not None]
                t={n:(median(p["t"][n][0] for p in s if p["t"] and n in p["t"]),median(p["t"][n][1] for p in s if p["t"] and n in p["t"])) for n in ("RB","NT","DT","LLB","MLB","RLB","RE") if any(p["t"] and n in p["t"] for p in s)}
                print(f"{var[:24]:24} box {b} {run:4} 5+ {mean(p['five'] for p in s):.0%} x at line: left of -2 {mean(x<-2 for x in xs):.0%} mid {mean(-2<=x<=2 for x in xs):.0%} 2..5.2 {mean(2<x<=5.2 for x in xs):.0%} beyond {mean(x>5.2 for x in xs):.0%} | DT sheds {mean('DT' in p['sheds'] for p in s):.0%} NT {mean('NT' in p['sheds'] for p in s):.0%} | t=1.5 "+" ".join(f"{n}({x:.1f},{y:.1f})" for n,(x,y) in t.items()))
