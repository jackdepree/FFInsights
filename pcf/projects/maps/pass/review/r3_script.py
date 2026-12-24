"""Recheck of I1121: off script without scrambles, and the noise ceiling of both halves (odd and even games)."""
import common as K, numpy as np, polars as pl
from common import c, say
d=K.dropbacks(range(2022,2025))
d=d.with_columns(c("read_thrown").is_in(["SD","CHK"]).fill_null(False).alias("rd"),c("is_throw_away").fill_null(False).alias("ta"),(c("qb_scramble")==1).alias("sc"),(c("week")%2).alias("odd"))
defs={"as tested":c("rd")|c("ta")|c("sc"),"no scrambles":c("rd")|c("ta"),"checkdowns only":c("read_thrown")=="CHK","scramble drill only":c("read_thrown")=="SD","scrambles only":c("sc")}
for k,e in defs.items():
    s=d.with_columns(e.fill_null(False).alias("o"))
    if k=="no scrambles": s=s.filter(~c("sc"))
    def tab(x,by): return x.group_by(by).agg(pl.len().alias("n"),c("o").mean().alias("sh"),c("epa").filter(c("o")).mean().alias("pt"),c("posteam").mode().first().alias("team"))
    t=tab(s,["season","qb"]).filter(c("n")>=150).with_columns([(c(x)-c(x).mean().over("season")) for x in("sh","pt")])
    p=t.join(t.with_columns(c("season")-1),on=["season","qb"],suffix="_n"); mv=p.filter(c("team")!=c("team_n"))
    h=tab(s,["season","qb","odd"]).filter(c("n")>=70); h=h.with_columns([(c(x)-c(x).mean().over("season","odd")) for x in("sh","pt")]); h=h.filter(c("odd")==0).join(h.filter(c("odd")==1),on=["season","qb"],suffix="_n")
    sb=lambda z:2*z/(1+z)
    say(f"{k:<20} share repeats {K.corr(p['sh'],p['sh_n']):+.2f} (ceiling {sb(K.corr(h['sh'],h['sh_n'])):.2f}); points {K.corr(p['pt'],p['pt_n']):+.2f} (ceiling {sb(K.corr(h['pt'],h['pt_n'])):+.2f}); movers {mv.height}: share {K.corr(mv['sh'],mv['sh_n']):+.2f}")
