"""Retro 16: every bet closed since retro 15, sorted by hand (held 1, in part 0.5, failed 0, u = can't say).
Columns: id, CEO odds, Claude odds, outcome, size in range (y/n/-), kind, set. Run: python scores.py"""
import csv, io, collections, pathlib, random
H = """H265 40 35 0 n column fantasy|H266 30 35 1 - column fantasy|H267 20 15 0 - column fantasy|H268 25 30 u - column fantasy
H269 30 55 .5 - range fantasy|H270 40 35 0 - column fantasy|H271 15 40 0 - range fantasy|H272 30 20 0 - column fantasy
H273 15 20 0 - column fantasy|H274 10 50 1 - method fantasy|H275 40 40 u - method fantasy|H276 25 20 0 - column fantasy
H297 40 50 u - football n29|H310 60 70 1 - football n29|H311 60 55 u - football n29|H312 55 60 0 - football n29|H326 35 35 0 - football n29
H328 45 50 u - football runpage|H329 15 30 u - football runpage|H330 20 40 u - football runpage|H331 30 25 u - football runpage|H332 20 10 u - football runpage
H337 30 20 0 - football runpage|H338 50 30 u - football runpage|H339 55 60 0 - football runpage
H333 20 45 0 - football n30|H335 25 35 0 - football n30|H336 20 15 0 - football n30|H341 45 70 u - method old|H342 35 35 .5 - method chain
H343 30 50 1 - football player|H344 20 12 u - football player|H345 30 65 1 - football player|H346 25 65 1 - football player
H347 40 50 u - football player|H348 30 25 0 - football player|H349 20 60 1 - football player|H350 20 75 1 - football player
H355 15 45 u - football player|H356 40 35 1 - football player|H357 45 40 0 - football player|H358 20 25 0 - football player
H359 20 30 u - football player|H360 15 35 1 - football player|H361 30 30 0 - football player|H362 15 20 u - football player|H363 35 20 0 - football player
H364 25 30 0 - football player|H365 25 15 u - football player|H366 65 60 0 - football player|H367 70 65 0 - football player|H368 30 35 u - football player|H369 25 10 u - football player"""
I = """I1173 75 1 - football cause|I1175 60 1 n football cause|I1174 65 0 n method cause|I1195 45 0 n method cause|I1196 25 0 y football cause
I900 45 1 n football dream|I903 65 1 y football dream|I904 30 0 n football dream|I921 15 0 y football dream|I1071 40 0 y column dream|I1073 30 0 y football dream|I1075 25 0 y method dream|I1076 45 1 n football dream|I1077 10 0 y football dream
I700 30 0 n column n20|I709 35 0 y column n20|I729 35 0 - method n20|I1098 45 0 y column n29|I1099 25 1 y column n29|I1147 50 0 - football n29
I1125 70 .5 y football sim|I1130 55 .5 y football sim|I1136 60 0 y method sim|I1137 40 0 y combine sim|I1138 50 0 n method sim|I1139 40 0 y method sim|I1126 15 0 y football sim|I1127 20 0 y football sim|I1128 15 0 y football sim
I990 70 1 y column fantasy|I992 55 1 y combine fantasy|I995 50 1 y combine fantasy|I1010 45 1 - combine fantasy|I1000 55 0 n column fantasy|I1001 50 0 - column fantasy|I1005 30 0 y method fantasy|I1006 35 0 y column fantasy|I993 60 0 n football fantasy|I994 45 0 y column fantasy|I996 55 0 n range fantasy|I997 30 0 y method fantasy|I1004 55 0 - football fantasy|I1011 25 0 - column fantasy|I1012 40 0 - column fantasy|I1013 30 0 - column fantasy
I1133 75 1 y method old|I1201 15 u - method old|I1202 70 u - method old|I1216 40 u - method chain|I1217 15 u - method chain|I1218 30 u - method chain|I1219 30 0 y method chain
I1222 80 1 - column player|I1225 40 1 n column player|I1223 25 0 - column player|I1224 45 0 - column player|I1226 35 0 - column player|I1227 40 0 - column player|I1228 30 0 - column player|I1229 25 0 - column player|I1230 20 0 - column player|I1231 35 0 - column player|I1232 25 0 - column player|I1233 20 0 - column player|I1234 40 0 - column player|I1235 35 0 - column player|I1236 20 0 - column player
I1237 20 0 - column player|I1238 35 0 - column player|I1239 30 0 n method player|I1240 15 0 - column player|I1116 40 0 - column player|I832 30 0 - column player|I1242 40 0 - column player|I1244 85 0 - football player|I1248 40 u - method player|I1246 55 u - football player|I1247 35 u - football player|I1249 55 1 - football player|I1250 45 0 - method player"""
def rows(t, n):
    return [r.split() for r in t.replace("\n", "|").split("|")]
h = [dict(id=a, ceo=int(b), cl=int(d), o=o, size=s, kind=k, set=g) for a, b, d, o, s, k, g in rows(H, 7)]
i = [dict(id=a, ceo=None, cl=int(d), o=o, size=s, kind=k, set=g) for a, d, o, s, k, g in rows(I, 6)]
val = lambda r: float(r["o"])
def line(name, rs, who):
    s = [r for r in rs if r["o"] != "u"]
    if not s: return print(f"{name:34s} none scored")
    p = [r[who] / 100 for r in s]; v = [val(r) for r in s]
    print(f"{name:34s} n {len(s):3d} (can't say {len(rs)-len(s):2d})  held {sum(v):4.1f} = {100*sum(v)/len(v):3.0f}%  odds {100*sum(p)/len(p):3.0f}%  Brier {sum((a-b)**2 for a,b in zip(p,v))/len(v):.3f}")
def brier_gap(rs, a, b, n=5000):
    s = [r for r in rs if r["o"] != "u"]; g = [(r[a]/100-val(r))**2-(r[b]/100-val(r))**2 for r in s]
    rnd = random.Random(1); d = sorted(sum(rnd.choices(g, k=len(g)))/len(g) for _ in range(n))
    print(f"   {a} minus {b}: {sum(g)/len(g):+.3f} (90% {d[int(.05*n)]:+.3f} to {d[int(.95*n)]:+.3f}), lower is better")
line("CEO, hunches", h, "ceo"); line("Claude on the same hunches", h, "cl"); brier_gap(h, "ceo", "cl")
for k in ("football", "column", "range", "method"): line(f"  CEO, {k}", [r for r in h if r["kind"] == k], "ceo")
for g in ("fantasy", "n29", "runpage", "n30", "player"): line(f"  CEO, {g}", [r for r in h if r["set"] == g], "ceo")
for lo, hi in ((0, 25), (26, 40), (41, 100)): line(f"  CEO odds {lo}-{hi}%", [r for r in h if lo <= r["ceo"] <= hi], "ceo")
line("Claude's ideas", i, "cl")
for k in ("combine", "column", "method", "range", "football"): line(f"  ideas, {k}", [r for r in i if r["kind"] == k], "cl")
for g in sorted({r["set"] for r in i}): line(f"  ideas, {g}", [r for r in i if r["set"] == g], "cl")
for lo, hi in ((0, 25), (26, 39), (40, 49), (50, 100)): line(f"  Claude odds {lo}-{hi}%", [r for r in i if lo <= r["cl"] <= hi], "cl")
z = [r for r in i if r["size"] in "yn"]; print("Claude's sizes inside the 80% range:", sum(r["size"] == "y" for r in z), "of", len(z))
pathlib.Path(__file__).with_name("scores.csv").write_text("id,ceo,claude,outcome,size_in_range,kind,set\n" + "\n".join(f"{r['id']},{r['ceo'] or ''},{r['cl']},{r['o']},{r['size']},{r['kind']},{r['set']}" for r in h + i) + "\n", encoding="utf-8")
