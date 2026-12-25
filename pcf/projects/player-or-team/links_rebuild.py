# separate rebuild of H347-H350's key numbers, on picks_rebuild.py's own loaders (not the session's code)
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): 
    from picks_rebuild import *
rng=np.random.default_rng(11)
def frame(A,grp,ok,xs,ys,ok2):
    A=A.copy();A["g"]=A.position.map(grp);Q=A[A.g.notna()&ok(A)].copy()
    m=Q.groupby(["g","season"])[sorted(set(xs+ys))].mean()
    B=A[ok2(A)][K+["team","g"]+ys].copy();B["season"]-=1
    J=Q.merge(B,on=K,suffixes=("","_n"));J["g_n"]=J.g_n.fillna(J.g)
    i0=pd.MultiIndex.from_arrays([J.g,J.season]);i1=pd.MultiIndex.from_arrays([J.g_n,J.season+1])
    out=J[["gsis_id","season","g","g_n","team","team_n"]].copy()
    for x in xs: out[x]=J[x].values.astype(float)-m[x].reindex(i0).values
    for y in ys: out["n_"+y]=J[y+"_n"].values.astype(float)-m[y].reindex(i1).values
    return out
def fit(D,y,xs,draws=2000,W=None):
    D=D.dropna(subset=[y]+xs);Z=D[[y]+xs];Z=((Z-Z.mean())/Z.std()).values;X=np.c_[np.ones(len(Z)),Z[:,1:]];Y=Z[:,0]
    u,ix=np.unique(D.gsis_id,return_inverse=True)
    if W is None: W=rng.multinomial(len(u),np.ones(len(u))/len(u),draws)[:,ix].astype(float)
    f=lambda w:np.linalg.solve(np.einsum('dn,ni,nj->dij',w,X,X),np.einsum('dn,ni,n->di',w,X,Y)[...,None])[...,0][:,1:]
    return f(np.ones((1,len(Y))))[0],f(W),len(Y),len(u),W
q=lambda p,d:f"{p:+.2f} ({np.percentile(d,5):+.2f} to {np.percentile(d,95):+.2f})"
def show(t,D,y,xs):
    p,b,n,u,_=fit(D,y,xs);print(f"{t}: n={n} players={u} |",", ".join(f"{x} {q(p[i],b[:,i])}" for i,x in enumerate(xs)));return p,b
# H350
r=S  # rushers' season table (index gsis, season)
kk=["game_id","play_id"]
ev=pd.concat([cd[kk+[x]].rename(columns={x:"gsis_id"}) for x in hi+sk]).dropna(subset="gsis_id").drop_duplicates().merge(mine)
r=r.join(ev.groupby(K).size().rename("hs")); r["hs"]=r.hs.fillna(0); r["hit"]=r.hs/r.floor
# H348
def lst(cs):return pd.concat([P[kk+[x]].rename(columns={x:"gsis_id"}) for x in cs]).dropna(subset="gsis_id").drop_duplicates(kk+["gsis_id"])
yg=pd.concat([pd.read_parquet(glob.glob(f"{R}pbp/season={y}/*.parquet")[0],columns=["game_id","play_id","yards_gained"]) for y in Y]);yg["play_id"]=yg.play_id.astype(int)
T_,L_,S_=lst(tk),lst(tl),lst(sk); key=lambda f:pd.MultiIndex.from_frame(f[kk+["gsis_id"]])
sackplay=pd.MultiIndex.from_frame(P[P["sack"]==1][kk])
oth=T_[~key(T_).isin(key(L_))&~pd.MultiIndex.from_frame(T_[kk]).isin(sackplay)].merge(yg).merge(mine)
tfl=L_[~key(L_).isin(key(S_))&~pd.MultiIndex.from_frame(L_[kk]).isin(sackplay)].merge(mine)
r=r.join(oth.groupby(K).size().rename("ot")).join(oth[oth.yards_gained<=2].groupby(K).size().rename("nea")).join(tfl.groupby(K).size().rename("tf2")).fillna({"ot":0,"nea":0,"tf2":0})
ds_=r.defense_snaps; r["other"]=r.ot/ds_;r["near"]=r.nea/ds_;r["far"]=(r.ot-r.nea)/ds_;r["big"]=(r.s+r.tf2)/ds_
A=r.drop(columns=["sacks_n","tfl_n"]).reset_index().merge(M)
okr=lambda a:(a.floor>=150)&((a.position!="OLB")|(a.rush_share>.5)); ok2=lambda a:a.floor>=150
D=frame(A,DG,okr,["hit","sacks","pressure_rate","other","near","far","big"],["sacks","big"],ok2)
show("H348 part 1",D,"n_big",["big","pressure_rate","other"])
p,b=show("H348 split",D,"n_big",["big","pressure_rate","near","far"]);print("   near-far",q(p[2]-p[3],b[:,2]-b[:,3]))
show("H350",D,"n_sacks",["sacks","hit"]);show("H350 + pressures",D,"n_sacks",["sacks","hit","pressure_rate"])
for g in "ie": show("H350 "+g,D[D.g==g],"n_sacks",["sacks","hit"])
# H349
rec=on.merge(P[kk+["complete_pass"]]); 
c=rec[rec.receiver_player_id==rec.gsis_id].groupby(K).agg(c=("complete_pass","sum"),t=("complete_pass","size"))
A=REC[K+["team","position","routes","target_share"]]
# players with no target are dropped by picks_rebuild's receiver table, so rebuild from the field
off,mo=side("offense")
A=off.merge(on.groupby(K).size().rename("routes").reset_index()).merge(c.reset_index(),how="left").merge(mo.merge(tt).groupby(K).tt.sum().reset_index(),how="left").merge(REC[K+["floor"]],how="left")
tdb=db.groupby(["game_id","posteam"]).size().rename("tdb").reset_index().rename(columns={"posteam":"team"})
A=A.merge(mo.merge(tdb).groupby(K).tdb.sum().reset_index(),how="left").fillna({"c":0,"t":0,"floor":0})
A["rpp"]=A.c/A.routes;A["tpp"]=A.t/A.routes;A["share"]=A.floor/A.tt;A["play"]=A.routes/A.tdb
ok=lambda a:a.routes>=200; x=["rpp","share","tpp","play"]
D=frame(A,RG,ok,x,["rpp"],ok);show("H349",D,"n_rpp",["rpp","share"]);show("H349 + playing time",D,"n_rpp",["rpp","share","play"]);show("H349 + targets a play",D,"n_rpp",["rpp","share","tpp"]);show("H349 + both",D,"n_rpp",["rpp","share","tpp","play"])
print("   plain r",D[["rpp","share","n_rpp"]].corr().n_rpp.round(2).to_dict())
D=frame(A,{"RB":"RB","FB":"RB"},ok,x,["rpp"],ok);show("H349 backs",D,"n_rpp",["rpp","share"])
# H347
n2=pd.read_parquet(R+"ngs_receiving/ngs_receiving.parquet");n2=n2[(n2.season_type=="REG")&(n2.week>0)&n2.season.between(2016,2024)&(n2.targets>0)].rename(columns={"player_gsis_id":"gsis_id"})
n2=n2[["gsis_id","season","week","avg_separation","avg_cushion","targets"]].merge(ro[["gsis_id","season","week","team"]]).merge(off[K+["position"]])
n2=n2[n2.position.isin(["WR","TE"])]
D=frame(REC,RG,lambda a:a.floor>=30,["cushion","separation"],["cushion","separation"],lambda a:a.floor>=30);D=D[D.team!=D.team_n].reset_index(drop=True)
for a in("cushion","separation"):
    z=n2.dropna(subset="avg_"+a).copy();z["v"]=z["avg_"+a]-(z["avg_"+a]*z.targets).groupby([z.position,z.season]).transform("sum")/z.groupby(["position","season"]).targets.transform("sum")
    for lag,nm in((1,"mates_"),(0,"before_")):
        o=[]
        for i,t,s in zip(D.gsis_id,D.team_n,D.season+lag):
            w=z[(z.team==t)&(z.season==s)&(z.gsis_id!=i)];o.append((w.v*w.targets).sum()/w.targets.sum() if len(w) else np.nan)
        D[nm+a]=o
D=D.dropna(subset=["cushion","separation","n_cushion","n_separation","mates_cushion","mates_separation"])
pc,bc,n,u,W=fit(D,"n_cushion",["cushion","mates_cushion"]);ps,bs,*_=fit(D,"n_separation",["separation","mates_separation"],W=W)
print(f"H347 n={n} players={u} cushion own {q(pc[0],bc[:,0])} mates {q(pc[1],bc[:,1])} | separation own {q(ps[0],bs[:,0])} mates {q(ps[1],bs[:,1])}")
gc,gs=bc[:,1]-bc[:,0],bs[:,1]-bs[:,0];print("   part 1",q(pc[1]-pc[0],gc)," part 2",q(pc[1]-pc[0]-ps[1]+ps[0],gc-gs))
show("H347 before he came",D,"n_cushion",["cushion","before_cushion"])
print("secs",round(time.time()-t0))
