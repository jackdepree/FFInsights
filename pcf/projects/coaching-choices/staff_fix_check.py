"""What the Miami 2022 staff correction moves in coaching-choices (2026-12-31). Reads only; run from pcf/."""
# ruff: noqa
import numpy as np, polars as pl
from pcf.config import get_config
from pcf.core.seal import seal
from pcf.experts.coaching_choices import run as R, data as D, situation as S
seal(); c=pl.col; p=D.plays()
new=D.staff(); f=get_config().zone("interim")/"coordinators"
ow=pl.read_parquet(f/"coordinators_before_20261231.parquet").filter((c("team")=="MIA")&(c("season")==2022))["dc_open"][0]
old=new.with_columns(dc=pl.when((c("team")=="MIA")&(c("season")==2022)).then(pl.lit(D.person(ow))).otherwise(c("dc")))
print(new.filter((c("team")=="MIA")&(c("season")==2022)).rows(), ow)
C={}
for n,st in(("old",old),("new",new)):
    db=R.rushers(p,st)
    for m,v in R.dc_read(db,np.random.default_rng(1)).items(): print(n,m,{k:round(float(x),3) for k,x in v.items() if np.isscalar(x)})
    C[n]=S.profile(db,"dc").filter(c("n")>=200)
j=C["old"].join(C["new"],on=["unit","season"],how="full",suffix="_n",coalesce=True).filter((c("oe")!=c("oe_n"))|c("oe").is_null()|c("oe_n").is_null()); print(j.select("unit","season","n","n_n","oe","oe_n"), C["old"].height,C["new"].height)
card=pl.read_parquet(get_config().zone("outputs")/"coaching-choices/2f4aaa9eb54740dbbf18842de6ef5631/cards.parquet").filter(c("role")=="dc")
k=card.join(C["old"],left_on=["coach","season"],right_on=["unit","season"]); print("published dc cards",card.height,"max diff from my 'old'",(k["rush5_oe"]-k["oe"]).abs().max(),k.height)
