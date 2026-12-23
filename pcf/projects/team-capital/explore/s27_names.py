"""For the brief: the three veterans a year, 2022-2024, whose deals sat furthest above and below B's forecast, and what
they did in the signing season and the next (through 2024)."""
import numpy as np, pandas as pd, common as C, s20_lib as L
b = pd.read_pickle(C.OUT + "/s24_b.pkl")
v = b["v"].dropna(subset=["B"]).copy()
v["sur"] = v.cap_pct - v.B
v = v.drop(columns=[c for c in ["player", "team", "years", "apy", "team_", "yrs", "apy_"] if c in v.columns])
d = pd.read_pickle(C.OUT + "/deals.pkl")
info = d[d.year_signed.between(2018, 2024)].sort_values(["gsis_id", "year_signed", "apy"]).drop_duplicates(["gsis_id", "year_signed"], keep="last")[["gsis_id", "year_signed", "player", "team", "years", "apy"]]
v = v.merge(info.rename(columns={"year_signed": "Y", "team": "team_", "years": "yrs", "apy": "apy_"}), on=["gsis_id", "Y"], how="left")
t = L.season_table()
rank = t.dropna(subset=["points"]).copy()
rank["rk"] = rank.groupby(["pos", "season"]).points.rank(ascending=False, method="min")
rank["of"] = rank.groupby(["pos", "season"]).points.transform("size")
look = rank.set_index(["gsis_id", "season"])[["rk", "of"]]
share = t.set_index(["gsis_id", "season"]).share


def did(g, s):
    if s > 2024:
        return "-"
    if (g, s) not in share.index:
        return "no snaps"
    out = f"{100 * share.loc[(g, s)]:.0f}% of snaps"
    if (g, s) in look.index:
        r = look.loc[(g, s)]; out += f", value {int(r.rk)} of {int(r.of)}"
    return out


for Y in [2022, 2023, 2024]:
    q = v[v.Y == Y].sort_values("sur")
    for lab, rows in [("furthest ABOVE the forecast", q.tail(3).iloc[::-1]), ("furthest BELOW the forecast", q.head(3))]:
        print(f"\n{Y}, {lab}")
        for r in rows.itertuples():
            print(f"  {r.player} ({r.pos}, {r.team_}, {r.yrs:.0f} yr, ${r.apy_:.1f}M): {r.cap_pct:.1f}% of the cap against B's {r.B:.1f} ({r.sur:+.1f}); "
                  f"{Y - 1}: {did(r.gsis_id, Y - 1)} | {Y}: {did(r.gsis_id, Y)} | {Y + 1}: {did(r.gsis_id, Y + 1)}")
# all of them at once: does the big surprise say anything?
o = v[v.Y.between(2022, 2024)].copy()
o["fifth"] = o.groupby("Y").sur.transform(lambda s: pd.qcut(s, 5, labels=False))
o["sn"] = [share.get((g, s), 0.0) for g, s in zip(o.gsis_id, o.Y)]
o["sn1"] = [share.get((g, s - 1), 0.0) for g, s in zip(o.gsis_id, o.Y)]
print("\nall 2022-2024 veteran deals by fifth of the surprise (below to above): snap share the season before -> the signing season:")
print(o.groupby("fifth")[["cap_pct", "B", "sn1", "sn"]].mean().round(2).to_string())
print("\nthe same without quarterbacks")
for Y in [2022, 2023, 2024]:
    q = v[(v.Y == Y) & (v.pos != "QB")].sort_values("sur")
    for lab, rows in [("furthest ABOVE", q.tail(3).iloc[::-1]), ("furthest BELOW", q.head(3))]:
        print(f"\n{Y}, {lab}")
        for r in rows.itertuples():
            print(f"  {r.player} ({r.pos}, {r.team_}, {r.yrs:.0f} yr, ${r.apy_:.1f}M): {r.cap_pct:.1f}% against {r.B:.1f} ({r.sur:+.1f}); "
                  f"{Y - 1}: {did(r.gsis_id, Y - 1)} | {Y}: {did(r.gsis_id, Y)} | {Y + 1}: {did(r.gsis_id, Y + 1)}")
