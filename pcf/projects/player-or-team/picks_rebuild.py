# separate rebuild in pandas: raw play-by-play, participation, FTN, PFR, NGS; position/roster/snaps/ids from built tables
import pandas as pd,numpy as np,glob,time
t0=time.time()
D="C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/"; R=D+"raw/nflverse/"; T=D+"tables/"
one=lambda p:pd.read_parquet(glob.glob(p)[0])
Y=range(2016,2025)
def tab(n,cols): return pd.concat([pd.read_parquet(glob.glob(f"{T}{n}/season={y}/*.parquet")[0],columns=cols) for y in Y],ignore_index=True)
tk=[f"solo_tackle_{i}_player_id" for i in(1,2)]+[f"assist_tackle_{i}_player_id" for i in(1,2,3,4)]+[f"tackle_with_assist_{i}_player_id" for i in(1,2)]
hi=["qb_hit_1_player_id","qb_hit_2_player_id"]; tl=[f"tackle_for_loss_{i}_player_id" for i in(1,2)]
sk=["sack_player_id","half_sack_1_player_id","half_sack_2_player_id"]
cols=["game_id","play_id","season","season_type","week","play_type","two_point_attempt","posteam","defteam","sack","qb_dropback","receiver_player_id","air_yards","complete_pass","receiving_yards"]+tk+hi+tl+sk
P=pd.concat([pd.read_parquet(glob.glob(f"{R}pbp/season={y}/*.parquet")[0],columns=cols) for y in Y],ignore_index=True)
P=P[(P.season_type=="REG")&P.play_type.isin(["run","pass"])&(P.two_point_attempt==0)&P.posteam.notna()]
fix=lambda s:s.replace({"OAK":"LV","SD":"LAC","STL":"LA"})
P["posteam"]=fix(P.posteam);P["defteam"]=fix(P.defteam);P["play_id"]=P.play_id.astype(int)
G=P[["game_id"]].drop_duplicates()
ro=tab("player_game/roster",["gsis_id","game_id","season","week","team","position"]).merge(G).drop_duplicates(["gsis_id","game_id"]); ro["team"]=fix(ro.team)
sn=tab("player_game/snaps",["gsis_id","game_id","offense_snaps","defense_snaps"]).groupby(["gsis_id","game_id"],as_index=False).sum()
of=tab("player_play/on_field",["game_id","play_id","gsis_id","side","position"]).merge(G).drop_duplicates(["game_id","play_id","gsis_id"])
of["play_id"]=of.play_id.astype(int)
K=["gsis_id","season"]; g=ro.merge(sn)
def side(s):
    c=s+"_snaps"; h=g[g[c]>0]
    m=h.groupby(K+["team"],as_index=False)[c].sum().sort_values(K+[c,"team"],ascending=[1,1,0,1]).drop_duplicates(K)[K+["team"]]
    q=of[(of.side==s)&of.position.notna()].merge(h[["gsis_id","game_id","season"]])
    q=q.groupby(K+["position"],as_index=False).size().sort_values(K+["size","position"],ascending=[1,1,0,1]).drop_duplicates(K)
    rp=h.groupby(K+["position"],as_index=False).size().sort_values(K+["size"],ascending=[1,1,0]).drop_duplicates(K).rename(columns={"position":"rp"})
    m=m.merge(q[K+["position"]],how="left").merge(rp[K+["rp"]],how="left"); m["position"]=m.position.fillna(m.rp)
    return m.drop(columns="rp"),h.merge(m[K+["team"]])[K+["game_id","team",c,"week"]]
part=pd.concat([one(f"{R}participation/season={y}/*.parquet")[["nflverse_game_id","play_id","time_to_throw"]] for y in Y]).rename(columns={"nflverse_game_id":"game_id"}); part["play_id"]=part.play_id.astype(int)
ids=g[["gsis_id"]] # pfr by built table for ids only
pf=pd.concat([pd.read_parquet(f) for f in glob.glob(T+"player_game/pfr/**/*.parquet",recursive=True)])
pf=pf[pf.season.between(2018,2024)&pf.gsis_id.notna()].groupby(["gsis_id","game_id"],as_index=False)[["pfr_rec_receiving_drop","pfr_def_def_pressures","pfr_def_def_targets"]].sum()
pf.columns=["gsis_id","game_id","dr","pr","ct"]
db=P[P.qb_dropback==1]
# receivers
M,mine=side("offense")
tg=P[(P.play_type=="pass")&(P["sack"]==0)&P.receiver_player_id.notna()].rename(columns={"receiver_player_id":"gsis_id","posteam":"team"})
tg["y"]=tg.receiving_yards.fillna(0); tg["deep"]=(tg.complete_pass==1)&(tg.y>=20)
ft=pd.concat([one(f"{R}ftn_charting/season={y}/*.parquet")[["nflverse_game_id","nflverse_play_id","is_screen_pass"]] for y in(2022,2023,2024)]); ft.columns=["game_id","play_id","scr"]; ft["scr"]=ft.scr.astype(float); ft["play_id"]=ft.play_id.astype(int)
t=tg[["game_id","play_id","gsis_id","team","air_yards","complete_pass","y","deep"]].merge(mine).merge(ft,how="left")
S=t.groupby(K).agg(floor=("y","size"),rec=("complete_pass","sum"),y=("y","sum"),adot=("air_yards","mean"),deep=("deep","sum"),screen_share=("scr","mean"))
tt=tg.groupby(["game_id","team"]).agg(tt=("y","size"),ty=("y","sum")).reset_index()
S=S.join(mine.merge(tt).groupby(K)[["tt","ty"]].sum())
dd=pf[["gsis_id","game_id","dr"]].merge(ro[["gsis_id","game_id","team"]]); td=dd.groupby(["game_id","team"],as_index=False).dr.sum().rename(columns={"dr":"td"})
S=S.join(mine.merge(td).merge(dd[["gsis_id","game_id","dr"]],how="left").groupby(K)[["dr","td"]].sum())
on=of[of.side=="offense"][["game_id","play_id","gsis_id"]].merge(mine).merge(db[["game_id","play_id","receiver_player_id","receiving_yards"]])
on["ry"]=np.where(on.receiver_player_id==on.gsis_id,on.receiving_yards.fillna(0),0)
S=S.join(on.groupby(K).agg(routes=("ry","size"),ry=("ry","sum")))
n=pd.read_parquet(R+"ngs_receiving/ngs_receiving.parquet"); n=n[(n.season_type=="REG")&(n.week>0)&n.season.between(2016,2024)&(n.targets>0)].rename(columns={"player_gsis_id":"gsis_id"})
n=n[["gsis_id","season","week","avg_separation","avg_cushion","targets"]].merge(mine[K+["week"]])
for a,b in(("avg_separation","separation"),("avg_cushion","cushion")):
    z=n[n[a].notna()]; S[b]=(z[a]*z.targets).groupby([z.gsis_id,z.season]).sum()/z.groupby(K).targets.sum()
S["yprr"]=S.ry/S.routes;S["target_share"]=S.floor/S.tt;S["yard_share"]=S.y/S.ty;S["ypt"]=S.y/S.floor;S["ypc"]=S.y/S.rec;S["deep_rate"]=S.deep/S.floor;S["catch_rate"]=S.rec/S.floor;S["drop_share"]=S.dr/S.td.where(S.td>0)
REC=S.reset_index().merge(M)
# rushers
M,mine=side("defense"); mine=mine[mine.season>=2018]
od=of[of.side=="defense"][["game_id","play_id","gsis_id"]]; ch=od[["game_id","play_id"]].drop_duplicates()
cd=db.merge(ch); o=od.merge(mine).merge(cd[["game_id","play_id"]].merge(part,how="left"))
S=o.groupby(K).agg(floor=("play_id","size"),time_to_throw=("time_to_throw","mean"))
c=cd.groupby(["game_id","defteam"]).size().reset_index(name="tdb").rename(columns={"defteam":"team"})
S=S.join(mine.merge(c).groupby(K).tdb.sum()).join(mine.groupby(K).defense_snaps.sum())
def cred(f,cs,name,dis=True,w=None):
    L=pd.concat([f[["game_id","play_id",x]].rename(columns={x:"gsis_id"}).assign(v=(w or {}).get(x,1.)) for x in cs]).dropna(subset="gsis_id")
    if dis:L=L.drop_duplicates(["game_id","play_id","gsis_id"])
    return L.merge(mine).groupby(K).v.sum().rename(name)
S=S.join(cred(cd,hi,"h")).join(cred(cd,sk,"s",False,{sk[1]:.5,sk[2]:.5})).join(cred(P,tl,"tf")).join(cred(P,tk,"tk")).join(mine.merge(pf,how="left").groupby(K)[["pr","ct"]].sum())
S=S.fillna({x:0 for x in("h","s","tf","tk")})
S["pressure_rate"]=S.pr/S.floor;S["qb_hit_rate"]=S.h/S.floor;S["snap_share"]=S.floor/S.tdb;S["sacks"]=S.s/S.floor;S["tfl"]=S.tf/S.defense_snaps;S["tackles"]=S.tk/S.defense_snaps
S["rush_share"]=S.pr/(S.pr+S.ct).where(S.pr+S.ct>0);S["sacks_n"]=S.s;S["tfl_n"]=S.tf
DEF=S.reset_index().merge(M)
def pairs(A,grp,fl,st,rush=False,olb="half"):
    A=A.copy();A["g"]=A.position.map(grp);A=A[A.floor>=fl];ok=A.g.notna()
    if rush and olb=="half": ok&=(A.position!="OLB")|(A.rush_share>.5)
    if rush and olb=="none": ok&=A.position!="OLB"
    Q=A[ok];m=Q.groupby(["g","season"])[st].mean()
    B=A[K+["team","g"]+st].copy();B["season"]-=1
    J=Q[K+["team","g"]+st].merge(B,on=K,suffixes=("","_n"));J["g_n"]=J.g_n.fillna(J.g)
    X=J[st].values-m.reindex(pd.MultiIndex.from_arrays([J.g,J.season])).values
    Z=J[[s+"_n" for s in st]].values-m.reindex(pd.MultiIndex.from_arrays([J.g_n,J.season+1])).values
    return J,X.astype(float),Z.astype(float)
def cor(X,Z,w):
    ok=np.isfinite(X)&np.isfinite(Z);a=np.where(ok,X,0);b=np.where(ok,Z,0);f=lambda q:w@q
    N=f(ok*1.);sa,sb=f(a),f(b);return (f(a*b)-sa*sb/N)/np.sqrt((f(a*a)-sa**2/N)*(f(b*b)-sb**2/N))
rng=np.random.default_rng(7)
def run(name,A,grp,fl,st,pk,shared,rush=False,olb="half",show=True):
    J,X,Z=pairs(A,grp,fl,st,rush,olb); mv=(J.team!=J.team_n).values
    if shared: ok=np.isfinite(X).all(1)&np.isfinite(Z).all(1); J,X,Z,mv=J[ok],X[ok],Z[ok],mv[ok]
    u,ix=np.unique(J.gsis_id[mv],return_inverse=True); W=rng.multinomial(len(u),np.ones(len(u))/len(u),2000).astype(float)[:,ix]
    r=cor(X[mv],Z[mv],np.ones((1,mv.sum())))[0]; b=cor(X[mv],Z[mv],W); s=cor(X[~mv],Z[~mv],np.ones((1,(~mv).sum())))[0]
    print("\n",name,"movers",mv.sum(),"players",len(u),"stayers",(~mv).sum())
    if show: print(pd.DataFrame({"movers":r,"stayers":s},index=st).round(3).sort_values("movers",ascending=False).to_string())
    for h,(p,sg) in pk.items():
        k=np.isin(st,p); f=lambda q:sg*(q[...,k].mean(-1)-q[...,~k].mean(-1)); print("  ",h,round(f(r),3),np.round(np.percentile(f(b),[5,95]),3))
rs="yprr separation adot target_share screen_share drop_share ypt ypc deep_rate cushion yard_share catch_rate".split()
ds="pressure_rate qb_hit_rate snap_share sacks time_to_throw tfl tackles rush_share".split()
RG={"WR":"WR","TE":"TE"};DG={"DT":"i","NT":"i","DL":"i","DE":"e","OLB":"e"}
p1={"H343":(rs[:3],1),"H344":(rs[3:6],-1)};p2={"H345":(ds[:3],1),"H346":(ds[3:6],-1)}
print("max season",REC.season.max(),DEF.season.max(),"load",round(time.time()-t0))
run("receivers",REC,RG,30,rs,p1,False); run("rushers",DEF,DG,150,ds,p2,True,True)
print("\n--- side looks, not deciding")
run("no OLB",DEF,DG,150,ds,p2,True,True,"none",False); run("all OLB",DEF,DG,150,ds,p2,True,True,"all",False)
x=[s for s in ds if s!="snap_share"]; run("without snap share",DEF,DG,150,x,{"H345":(ds[:2],1)},True,True,show=False)
x=[s for s in ds if s!="time_to_throw"]; run("without time to throw",DEF,DG,150,x,{"H346":(["sacks","tfl"],-1)},True,True,show=False)
x=[{"sacks":"sacks_n","tfl":"tfl_n"}.get(s,s) for s in ds]; run("season totals",DEF,DG,150,x,{"H346":(["sacks_n","tfl_n","time_to_throw"],-1)},True,True,show=False)
x=[s for s in rs if s not in("adot",)]; run("receivers without depth",REC,RG,30,x,{"H343":(["yprr","separation"],1)},False,show=False)
print("secs",round(time.time()-t0))
x=[s for s in rs if s not in("adot","separation")]; run("yards per route run alone",REC,RG,30,x,{"H343":(["yprr"],1)},False,show=False)
