"""Shared loaders for the team-capital exploration (reads saved outputs only; nothing here fits on 2025)."""
import os, glob, collections
import numpy as np, pandas as pd

D = os.environ.get("PCF_DATA_DIR", "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data")
OUT = D + "/interim/team-capital"
os.makedirs(OUT, exist_ok=True)
WAR_RUN = D + "/outputs/war/a8774897749247efa568f2b4e8a69108"
ROLES_RUN = D + "/outputs/roles-archetypes/696a3f0b827f48549dfc9e3393655df1"
NICK = {"49ers": "SF", "Bears": "CHI", "Bengals": "CIN", "Bills": "BUF", "Broncos": "DEN", "Browns": "CLE",
        "Buccaneers": "TB", "Cardinals": "ARI", "Chargers": "LAC", "Chiefs": "KC", "Colts": "IND",
        "Commanders": "WAS", "Cowboys": "DAL", "Dolphins": "MIA", "Eagles": "PHI", "Falcons": "ATL",
        "Giants": "NYG", "Jaguars": "JAX", "Jets": "NYJ", "Lions": "DET", "Packers": "GB", "Panthers": "CAR",
        "Patriots": "NE", "Raiders": "LV", "Rams": "LA", "Ravens": "BAL", "Redskins": "WAS", "Saints": "NO",
        "Seahawks": "SEA", "LAR": "LA", "Steelers": "PIT", "Texans": "HOU", "Titans": "TEN", "Vikings": "MIN",
        "Washington": "WAS"}
GRP = {"QB": "QB", "RB": "RB", "FB": "RB", "WR": "WR", "TE": "TE", "LT": "OL", "LG": "OL", "C": "OL", "RG": "OL",
       "RT": "OL", "ED": "DL", "IDL": "DL", "LB": "LB", "CB": "DB", "S": "DB"}
POS14 = ["QB", "RB", "WR", "TE", "LT", "LG", "C", "RG", "RT", "ED", "IDL", "LB", "CB", "S"]
SEASONS = list(range(2017, 2025))   # WAR history covers 2017-2024; 2025 is the vault


def team_abbr(t):
    if t is None or (isinstance(t, float) and np.isnan(t)):
        return None
    return t.split("/")[-1] if False else NICK.get(t.split("/")[-1], t.split("/")[-1])  # last team of the deal


def load_deals():
    """One row per signed contract, deduplicated. rookie = the deal the draft slot sets."""
    c = pd.read_parquet(D + "/raw/nflverse/contracts/historical_contracts.parquet")
    c["n_raw"] = 1
    key = ["gsis_id", "player", "year_signed", "team", "years", "value", "apy"]
    dup = c.duplicated(key, keep="first")
    c = c[~dup].copy()
    def ctype(r):
        h = r["contract_history"]
        if h is None:
            return None
        for x in h:
            if x.get("year_signed") == r["year_signed"] and abs((x.get("total") or 0) - r["value"]) < 0.01:
                return x.get("contract_type")
        for x in h:
            if x.get("year_signed") == r["year_signed"]:
                return x.get("contract_type")
        return None
    c["ctype"] = c.apply(ctype, axis=1)
    c["rookie"] = (c["ctype"] == "Drafted")
    c["grp"] = c["position"].map(GRP)
    c["team_ab"] = c["team"].map(team_abbr)
    c["cap_pct"] = c["apy_cap_pct"] * 100.0   # share of the cap, in percent, at signing
    c["end_year"] = c["year_signed"] + c["years"].fillna(1) - 1
    return c.reset_index(drop=True)


def load_war():
    h = pd.read_parquet(WAR_RUN + "/history.parquet")
    h = h[["gsis_id", "season", "side", "group", "team", "plays", "rate", "repl", "points", "forward_points",
           "multiplier", "mean", "q10", "q90"]].copy()
    return h


def load_roles():
    r = pd.read_parquet(ROLES_RUN + "/history.parquet")
    return r


def load_players():
    p = pd.read_parquet(D + "/raw/nflverse/players/players.parquet")[
        ["gsis_id", "birth_date", "position", "draft_year", "draft_round", "draft_pick", "rookie_season"]]
    p["birth_date"] = pd.to_datetime(p["birth_date"], errors="coerce")
    return p


def boot_ci(x, fn=np.mean, B=2000, seed=0, level=0.90):
    rng = np.random.default_rng(seed)
    x = np.asarray(x)
    n = len(x)
    v = np.array([fn(x[rng.integers(0, n, n)]) for _ in range(B)])
    a = (1 - level) / 2
    return float(fn(x)), float(np.quantile(v, a)), float(np.quantile(v, 1 - a))


def fmt(m, lo, hi, d=2):
    return f"{m:+.{d}f} (90% {lo:+.{d}f} to {hi:+.{d}f})"


# ---------------- panels ----------------
def vet_deals(d=None, last_year=2024):
    """Veteran (not rookie scale, not practice squad) deals with a position group, signed through last_year.
    Never includes 2025+ signings (vault)."""
    if d is None:
        d = pd.read_pickle(OUT + "/deals.pkl")
    v = d[(~d.rookie) & (d.ctype != "UDFA") & (d.ctype != "Practice") & d.grp.notna() & d.gsis_id.notna()
          & (d.year_signed <= last_year)].copy()
    return v


def pos_map(d=None):
    """gsis_id -> OTC position (mode over the player's deals)."""
    if d is None:
        d = pd.read_pickle(OUT + "/deals.pkl")
    x = d[d.position.isin(POS14) & d.gsis_id.notna()]
    m = x.groupby("gsis_id").position.agg(lambda s: s.value_counts().index[0])
    return m


def money_panel(v, seasons=SEASONS):
    """Veteran money per player-season from the SIGNED terms: for season s, each player's most recently signed
    veteran deal that covers s (signed in or before s). Returns gsis_id, season, apy, cap_pct, signed, position."""
    rows = []
    for s in seasons:
        a = v[(v.year_signed <= s) & (v.end_year >= s)].sort_values(["gsis_id", "year_signed", "apy"])
        a = a.drop_duplicates("gsis_id", keep="last")
        a = a.assign(season=s)
        rows.append(a[["gsis_id", "season", "position", "grp", "team_ab", "apy", "cap_pct", "year_signed", "years",
                       "guaranteed", "draft_overall", "draft_round"]])
    return pd.concat(rows, ignore_index=True)


def cap_table_panel(d=None, seasons=SEASONS):
    """The cap table inside each contract row: cap_number by season (what it became). Veteran rows only,
    one row per player-season (latest signed contract that has that season)."""
    if d is None:
        d = pd.read_pickle(OUT + "/deals.pkl")
    raw = pd.read_parquet(D + "/raw/nflverse/contracts/historical_contracts.parquet",
                          columns=["gsis_id", "year_signed", "team", "value", "apy", "season_history", "position"])
    v = vet_deals(d, 2026)[["gsis_id", "year_signed", "team", "value", "apy"]]
    m = raw.merge(v, on=["gsis_id", "year_signed", "team", "value", "apy"])
    out = []
    for r in m.itertuples():
        sh = r.season_history
        if sh is None:
            continue
        for x in sh:
            try:
                y = int(x["year"])
            except Exception:
                continue
            if y in seasons and x.get("cap_number") is not None:
                out.append((r.gsis_id, y, r.year_signed, r.position, float(x["cap_number"]), x.get("cap_percent")))
    o = pd.DataFrame(out, columns=["gsis_id", "season", "year_signed", "position", "cap_number", "cap_percent"])
    o = o.sort_values(["gsis_id", "season", "year_signed"]).drop_duplicates(["gsis_id", "season"], keep="last")
    return o
