"""Recheck of H316: does the new-QB drop survive holding the play caller, the team and the number of throws?"""
import common as K, numpy as np, polars as pl
from common import c, say
import g3_trust as T, g1_read as R
r=T.rates().filter(c("n")>=100)
r=r.sort("n",descending=True).unique(["season","team","rec"],keep="first",maintain_order=True)  # his main passer only
s=K.staff().filter(~c("hc_changed"),~c("oc_changed")).with_columns(c("hc_open").map_elements(R.person,return_dtype=pl.String).alias("hc"),c("oc_open").map_elements(R.person,return_dtype=pl.String).alias("oc")).with_columns(c("oc").fill_null(c("hc")))
r=r.join(s.select("team",c("season").cast(r["season"].dtype),"hc","oc"),on=["team","season"],how="left")
p=r.join(r.with_columns(c("season")-1),on=["season","rec"],suffix="_n").filter(c("team")==c("team_n"),c("hc").is_not_null(),c("hc_n").is_not_null())
p=p.with_columns((c("qb")==c("qb_n")).alias("sq"),((c("hc")==c("hc_n"))&(c("oc")==c("oc_n"))).alias("sc"),pl.min_horizontal("n","n_n").alias("m"))
rng=np.random.default_rng(2)
def cor(x): return K.corr(x["r"],x["r_n"])
for lab,q in(("100+ throws both seasons",p),("250+ both seasons",p.filter(c("m")>=250))):
    say(lab)
    for sc in(True,False):
        for sq in(True,False):
            x=q.filter(c("sc")==sc,c("sq")==sq); lo,hi=K.boot_stat(lambda i:K.corr(x["r"].to_numpy()[i],x["r_n"].to_numpy()[i]),x["rec"],500)
            say(f"  caller {'kept' if sc else 'new '}, QB {'kept' if sq else 'new '}: {cor(x):+.2f} [{lo:+.2f},{hi:+.2f}] {x.height} pairs, median throws {x['m'].median():.0f}")
    k=q.filter(c("sc")); a,b,f,g=(k[z].to_numpy() for z in("r","r_n","sq","rec")); fn=lambda i:K.corr(a[i][f[i]],b[i][f[i]])-K.corr(a[i][~f[i]],b[i][~f[i]])
    lo,hi=K.boot_stat(fn,g,1000); al=np.arange(len(a)); nul=[]
    for _ in range(19):
        z=rng.permutation(f); nul.append(K.corr(a[z],b[z])-K.corr(a[~z],b[~z]))
    say(f"  caller kept: same QB less new QB {fn(al):+.2f} [{lo:+.2f},{hi:+.2f}]; copies {min(nul):+.2f}..{max(nul):+.2f}")
    k=q.filter(c("sq")); a,b,f,g=(k[z].to_numpy() for z in("r","r_n","sc","rec")); fn=lambda i:K.corr(a[i][f[i]],b[i][f[i]])-K.corr(a[i][~f[i]],b[i][~f[i]])
    lo,hi=K.boot_stat(fn,g,1000); say(f"  QB kept: same caller less new caller {fn(np.arange(len(a))):+.2f} [{lo:+.2f},{hi:+.2f}]")
