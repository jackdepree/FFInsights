"""What is behind the moving-away spells (current switches, seed 8420). Run: python away_why22.py"""
import sys; sys.path.insert(0,'.')
from collections import Counter
from math import hypot, atan2, degrees
from multiprocessing import Pool
import gate, world, away22
from back import run_play
from world import draws, T_HANDOFF, DT
def one(i):
    for k,v in gate.ON.items(): setattr(world,k,v)
    orig=world.Play._defense; origR=world._round_bodies; last={}
    def d(s,n):
        v=orig(s,n); last[n]=[v,v,s.men[n].goal]; return v
    def r(m,want,men,*a):
        o=origR(m,want,men,*a)
        if m.name in last: last[m.name][1]=o
        return o
    world.Play._defense=d; world._round_bodies=r
    spell=Counter(); found={}
    def w(p,b):
        if p.t<T_HANDOFF or p.end: return
        rb=p.men["RB"]
        for n,m in p.men.items():
            if n not in away22.POS or m.on: spell[n]=0; continue
            dot=lambda v: v[0]*(rb.x-m.x)+v[1]*(rb.y-m.y)
            away=m.speed>1 and dot((m.vx,m.vy))<0 and p.t>=m.cool
            spell[n]=spell[n]+1 if away else 0
            if spell[n]*DT>0.5 and n not in found:
                seen=p.lost.get(n)
                if n in p.blind and (seen is None or hypot(seen[0]-rb.x,seen[1]-rb.y)>3): found[n]="sight"; continue
                W,O,G=last.get(n,[(0,0),(0,0),(0,0)])
                gx,gy=m.goal[0]-m.x,m.goal[1]-m.y
                found[n]=("blind, sight within 3 yd" if n in p.blind else
                  "bodies turned him" if dot(O)<0<=dot(W) else
                  "his aim point is away from the back" if dot((gx,gy))<0 else
                  "still turning" if dot(W)>0 else "other steering away")
    try: run,box=gate.mix(i); run_play(run,box,draws(8420,i),"smart",w)
    finally: world.Play._defense=orig; world._round_bodies=origR
    return list(found.values()), [(n,v) for n,v in found.items()]
if __name__=="__main__":
    with Pool(4) as pool: rows=pool.map(one,range(2000),chunksize=20)
    c=Counter(v for a,_ in rows for v in a); t=sum(c.values())
    print(t, {k:f"{v/t:.0%}" for k,v in c.most_common()})
