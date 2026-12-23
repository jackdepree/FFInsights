"""The key. Fake edges written into a copy of the prop data (2024 and 2025)."""
import json,hashlib,shutil,sys; from pathlib import Path; import numpy as np, polars as pl
c=pl.col; S=Path("C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/interim/loop_lap1"); D=S.parent/"loop_s2"; K=["gsis_id","game_id","stat"]; REC=c("stat").is_in(["receptions","receiving_yards"])
def flags(l,q):
    l=l.join(q,on=["pos","stat"],how="left")
    return l.select(*K,"gw","close",A=(REC&(c("opp_allowed_pos_r8")>c("q"))).fill_null(False),B=(c("snap_last")-c("snap_share_r8")>.08).fill_null(False),C=(c("rest")<=5).fill_null(False))
EDGE={"A":6,"B":6,"C":-10}
if __name__=="__main__":
    q=pl.read_parquet(S/"search/lines.parquet").group_by("pos","stat").agg(q=c("opp_allowed_pos_r8").quantile(.67))
    f=flags(pl.read_parquet(S/"gate/lines.parquet"),q); o=pl.read_parquet(S/"gate/outcomes.parquet"); d=f.join(o.select(*K,"y","over","void","push"),on=K).filter(~c("void")&~c("push")).sort("gw",*K)
    ov=d["over"].to_numpy().astype(int).copy(); base=ov.copy(); rng=np.random.default_rng(20261222); sea=d["gw"].to_numpy()//100
    for k,e in EDGE.items():
        for y in(2024,2025):
            m=d[k].to_numpy()&(sea==y); tgt=int(e>0); can=m&(ov!=tgt); ov[can&(rng.random(len(ov))<abs(e)/100*m.sum()/can.sum())]=tgt
    ch=ov!=base; y=d["y"].to_numpy().astype(float); cl=d["close"].to_numpy(); new=np.where(ov==1,np.maximum(np.floor(cl)+1,np.round(2*cl-y)),np.maximum(0,np.minimum(np.ceil(cl)-1,np.round(2*cl-y))))
    x=d.select(*K).with_columns(ny=pl.Series(new).cast(pl.Int32),no=pl.Series(ov).cast(pl.Int8),ch=pl.Series(ch)).filter(c("ch"))
    for y_ in(2024,2025):
        for k in EDGE: m=d[k].to_numpy()&(sea==y_); print(y_,k,m.sum(),f"overs {base[m].mean():.1%} -> {ov[m].mean():.1%}")
        print(y_,"changed",(ch&(sea==y_)).sum(),"of",(sea==y_).sum(),f"overs {base[sea==y_].mean():.1%} -> {ov[sea==y_].mean():.1%}")
    for st in("search","gate"):
        (D/st).mkdir(parents=True,exist_ok=True); shutil.copy(S/st/"lines.parquet",D/st/"lines.parquet")
        oo=pl.read_parquet(S/st/"outcomes.parquet"); n=oo.join(x,on=K,how="left",maintain_order="left").with_columns(y=pl.coalesce("ny","y").cast(oo.schema["y"]),over=pl.coalesce("no","over").cast(oo.schema["over"])).select(oo.columns)
        for z in [z for z in oo.columns if z not in(*K,"gw","y","over","void","push")]: print("other outcome column",z)
        n.write_parquet(D/st/"outcomes.parquet"); h=pl.read_parquet(S/st/"history.parquet"); w=x.pivot(on="stat",index=["gsis_id","game_id"],values="ny"); cs=[z for z in w.columns if z not in K]; hh=h.join(w.rename({z:z+"_n" for z in cs}),on=["gsis_id","game_id"],how="left",maintain_order="left").with_columns([pl.coalesce(z+"_n",z).cast(h.schema[z]).alias(z) for z in cs]).with_columns(targets=pl.max_horizontal("targets","receptions"),carries=pl.when((c("rushing_yards")>0)&(c("carries")==0)).then(1).otherwise(c("carries")).cast(h.schema["carries"])).select(h.columns)
        hh.write_parquet(D/st/"history.parquet"); man=json.loads((S/st/"manifest.json").read_text()); man.pop("shipped_run",None); man["files"]={g:hashlib.sha256((D/st/g).read_bytes()).hexdigest() for g in man["files"]}; (D/st/"manifest.json").write_text(json.dumps(man,indent=1))
