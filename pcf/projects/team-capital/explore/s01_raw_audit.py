"""Step 1: what a contract row is, duplicates, gaps by year and position, veteran against rookie deals."""
import numpy as np, pandas as pd, common as C
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
raw = pd.read_parquet(C.D + "/raw/nflverse/contracts/historical_contracts.parquet")
d = C.load_deals()
print("raw rows", len(raw), "| after dropping exact repeats", len(d), "| repeats", len(raw) - len(d))
print("no gsis_id:", raw.gsis_id.isna().sum(), f"({raw.gsis_id.isna().mean():.1%})", "| no position group (K/P/LS):", d.grp.isna().sum())
d["kind"] = np.where(d.rookie, "rookie (drafted)", np.where(d.ctype == "UDFA", "rookie (undrafted)",
            np.where(d.ctype == "Practice", "practice squad", "veteran")))
print(d.kind.value_counts().to_string())
print("\nveteran deal types:\n", d[d.kind == "veteran"].ctype.value_counts(dropna=False).to_string())
yrs = list(range(2010, 2027))
t = d[d.year_signed.isin(yrs)].pivot_table(index="year_signed", columns="kind", values="player", aggfunc="count", fill_value=0)
print("\ndeals by year signed and kind\n", t.to_string())
v = d[(d.kind == "veteran") & d.grp.notna()]
t2 = v[v.year_signed.between(2011, 2026)].pivot_table(index="year_signed", columns="grp", values="player", aggfunc="count", fill_value=0)
print("\nveteran deals by year and group\n", t2.to_string())
t3 = v[v.year_signed.between(2011, 2026)].pivot_table(index="year_signed", columns="position", values="player", aggfunc="count", fill_value=0)
print("\nveteran deals by year and OTC position\n", t3[C.POS14].to_string())
print("\nmissing: apy_cap_pct", d.apy_cap_pct.isna().mean(), "| draft_year (veteran, 2016+)", v[v.year_signed >= 2016].draft_year.isna().mean())
print("years length (veteran 2016-24) median", v[v.year_signed.between(2016, 2024)].years.median())
print("share of deals above 1% of cap, by kind (2016-24):")
x = d[d.year_signed.between(2016, 2024)]
print(x.groupby("kind").cap_pct.describe().round(2).to_string())
# repeated (player, year) vets: same player more than one vet deal the same year
g = v[v.year_signed.between(2016, 2024)].groupby(["gsis_id", "year_signed"]).size()
print("\nveteran player-years with 2+ deals in the year:", int((g > 1).sum()), "of", len(g))
# join to WAR
w = C.load_war()
wp = w[["gsis_id", "season"]].drop_duplicates()
print("\nWAR player-seasons", len(wp), " (2017-2024), players", w.gsis_id.nunique())
dv = v[v.year_signed.between(2017, 2024)]
print("veteran deals 2017-24 whose player appears in WAR history that season or the next:",
      f"{dv.merge(wp, left_on=['gsis_id'], right_on=['gsis_id']).gsis_id.nunique()/dv.gsis_id.nunique():.1%} of players")
# the cap-money panel (what a team paid: apy over active years) coverage by season
rows = []
for s in C.SEASONS:
    a = v[(v.year_signed <= s) & (v.end_year >= s)]
    rows.append((s, len(a), a.apy.sum(), a[a.cap_pct >= 1.0].shape[0]))
print("\nveteran deals alive each season (signed terms): season, deals, sum of apy in $M, deals >= 1% of cap")
for r in rows: print(r)
# real rows the CEO would know
names = ["Patrick Mahomes", "Aaron Donald", "Christian McCaffrey", "Tyreek Hill", "Trent Williams", "Justin Jefferson",
         "Micah Parsons", "Jalen Ramsey", "Travis Kelce", "Lamar Jackson", "Saquon Barkley"]
s = d[d.player.isin(names) & d.year_signed.between(2011, 2025)].sort_values(["player", "year_signed"])
print("\nreal rows:\n", s[["player", "position", "team_ab", "year_signed", "years", "value", "apy", "guaranteed", "cap_pct", "ctype", "kind"]].round(2).to_string(index=False))
d.to_pickle(C.OUT + "/deals.pkl")
