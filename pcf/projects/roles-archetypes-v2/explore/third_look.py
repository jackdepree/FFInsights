"""roles-archetypes-v2's third look (2026-12-10): the CEO, "can you please spot check and even explore
more options for those interactions and carry over between and within teams?". Claude's ideas
I716-I721, odds and pass rules in IDEAS.md (6672e49), written before this ran.

Run from pcf/ after second_look.py (it reuses its caches):
    python projects/roles-archetypes-v2/explore/third_look.py
"""

# ruff: noqa: E501, I001, E731

from pcf.core.seal import seal

seal()

import copy  # noqa: E402
import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import first_look as FL  # noqa: E402
import frames as F  # noqa: E402
import h212 as H  # noqa: E402
import second_look as SL  # noqa: E402
from pcf.experts.player_style import cells as C  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
HERE = Path(__file__).parent
LOG = []


def out(s=""):
    print(s, flush=True)
    LOG.append(str(s))


def quiet(fn, *a, **k):
    save = FL.LOG[:]
    try:
        return fn(*a, **k)
    finally:
        FL.LOG[:] = save


# ---------- I716
def i716(s, h, staff):
    out("## I716: H212's portability gain, movers' and stayers' agreement read apart")
    s2, h2 = H.adjusted(s, h)
    G0 = copy.deepcopy(FL.G)
    G1 = copy.deepcopy(FL.G)
    for grp, sw in H.SWAP.items():
        fc, fl, sd, fit, test, feats = G1[grp]
        feats = dict(feats)
        feats.update(sw)
        G1[grp] = (fc, fl, sd, fit, test, feats)
    raw, _ = quiet(H.run, s2, h2, G0, staff)
    adj, _ = quiet(H.run, s2, h2, G1, staff)
    FL.G = G0
    j = raw.join(adj, on=["group", "method", "type"], suffix="_adj").filter(c("found") & c("found_adj"))
    out("| type | method | stayers raw -> adj | movers raw -> adj | same staff raw -> adj | new staff raw -> adj |")
    out("|---|---|---|---|---|---|")
    for r in j.iter_rows(named=True):
        out(f"| {r['type']} | {r['method']} | {r['k_stay']:.2f} -> {r['k_stay_adj']:.2f} | {r['k_move']:.2f} -> {r['k_move_adj']:.2f} | {r['k_same']:.2f} -> {r['k_same_adj']:.2f} | {r['k_new']:.2f} -> {r['k_new_adj']:.2f} |")
    med = lambda col: float(np.nanmedian(j[col]))
    out(f"medians over {j.height} rows: stayers {med('k_stay'):.3f} -> {med('k_stay_adj'):.3f}; movers {med('k_move'):.3f} -> {med('k_move_adj'):.3f}; same staff {med('k_same'):.3f} -> {med('k_same_adj'):.3f}; new staff {med('k_new'):.3f} -> {med('k_new_adj'):.3f}")
    ok = med("k_move_adj") > med("k_move")
    out(f"=> I716 {'HOLDS' if ok else 'fails'}: movers' own agreement {'rises' if ok else 'does not rise'} ({med('k_move_adj') - med('k_move'):+.3f})")
    return s2


# ---------- I717 and I720: the movers design on rates
def follows_rates(s, grp, rates, floors):
    rows = []
    for name, (n, d) in rates.items():
        a = s.filter((c("group") == grp) & (c(d) >= floors[name])).select("gsis_id", "season", "team", rate=c(n) / c(d))
        p = C.pairs(a.with_columns(role=pl.lit("x")))
        f = C.follows(p, draws=300)
        rows.append({"rate": name, **f})
        out(f"  {name}: pairs {f['pairs']}, movers {f['movers']}; stayers r {f['stayers']:.2f}, movers r {f['movers_r']:.2f}, kept {f['kept']:.2f}, movers' 90% lower {f['mv_lo']:.2f} -> {'follows' if f['follows'] else 'does not follow'}")
    return {r["rate"]: r["follows"] for r in rows}


def i717(s2):
    out("\n## I717: backs' rates, the movers design (stayers repeat 0.2+, movers keep half, lower bound above zero)")
    rates = {"short-yardage share": ("short", "carries"), "goal-line share": ("goal", "carries"), "targets a pass snap": ("targets", "db_snaps"),
             "carries a run snap": ("carries", "run_snaps"), "pass-snap share": ("db_snaps", "snaps"), "pass-snap share, adjusted": ("xpd", "snaps2")}
    floors = {"short-yardage share": 50, "goal-line share": 50, "targets a pass snap": 100, "carries a run snap": 80, "pass-snap share": 200, "pass-snap share, adjusted": 200}
    s3 = s2.with_columns(xpd=c("xpd") + 0.5 * c("snaps2"))  # shift so the ratio is positive; the pairs are centred by season anyway
    f = follows_rates(s3, "RB", rates, floors)
    ok = (not f["short-yardage share"]) and f["targets a pass snap"]
    out(f"=> I717 {'HOLDS' if ok else 'fails'}")


def i720(s):
    out("\n## I720: QBs' rates, the movers design")
    rates = {"depth of throw": ("q_air", "q_air_n"), "time to throw": ("q_ttt", "q_ttt_n"), "sack rate": ("sacks", "dropbacks"), "runs a pass attempt": ("qbrun", "attempts")}
    f = follows_rates(s, "QB", rates, {k: 150 if k != "time to throw" else 120 for k in rates} | {"depth of throw": 120, "runs a pass attempt": 120, "sack rate": 150})
    ok = f["depth of throw"] and f["time to throw"]
    out(f"=> I720 {'HOLDS' if ok else 'fails'}")


# ---------- I718 and I719: do teams refill a departed role?
def refill(s, lab_rows, label, team_rate, name):
    """lab_rows: gsis_id, season, label; team_rate: team, season, rate. For each team-season, its
    top player (snaps) with `label`; lost = not on the team next season."""
    L = lab_rows.filter(c("label") == label).join(s.select("gsis_id", "season", "team", "snaps"), on=["gsis_id", "season"])
    top = L.sort(["team", "season", "snaps"], descending=[False, False, True]).unique(["team", "season"], keep="first", maintain_order=True)
    nxt = s.select("gsis_id", season=c("season") - 1, team_n="team")
    top = top.join(nxt, on=["gsis_id", "season"], how="left").with_columns(lost=c("team_n").is_null() | (c("team_n") != c("team")))
    tr = team_rate.join(team_rate.select("team", season=c("season") - 1, rate_n="rate"), on=["team", "season"])
    d = top.join(tr, on=["team", "season"]).with_columns(delta=c("rate_n") - c("rate")).filter(c("season") <= 2023)
    lost, kept = d.filter(c("lost"))["delta"].to_numpy(), d.filter(~c("lost"))["delta"].to_numpy()
    diff = lost.mean() - kept.mean()
    rng = np.random.default_rng(0)
    bs = [rng.choice(lost, len(lost)).mean() - rng.choice(kept, len(kept)).mean() for _ in range(2000)]
    lo, hi = np.quantile(bs, [0.05, 0.95])
    out(f"  {name}: teams that lost him {len(lost)} (change {lost.mean():+.4f}), kept him {len(kept)} (change {kept.mean():+.4f}); difference {diff:+.4f} (90% {lo:+.4f} to {hi:+.4f})")
    return hi < 0, d


# ---------- I721: offense x defense run roles, on runs
def i721(s, h):
    out("\n## I721: offense x defense run roles on runs (EPA a run), 2017-2024, test 2020-2024")
    x = SL.plays_with_xpass().filter(c("season") >= 2016)
    on = SL.onfield(x)
    lab = quiet(SL.labels, s, h)
    offp, defp, _, _ = SL.priors(x)
    pos = s.select("gsis_id", "season", "group")
    poscount = on.join(pos, on=["gsis_id", "season"], how="left").group_by("game_id", "play_id").agg(
        *[((c("group") == g) & (c("side") == sd)).sum().cast(pl.Float64).alias(f"n_{g}") for g, sd in (("CB", "def"), ("S", "def"), ("IDL", "def"), ("TE", "off"), ("RB", "off"))])
    xb = (x.join(poscount, on=["game_id", "play_id"], how="left").join(offp, on=["posteam", "season"], how="left").join(defp, on=["defteam", "season"], how="left"))
    xb = xb.with_columns(*[c(k).fill_null(0.0) for k in ("n_CB", "n_S", "n_IDL", "n_TE", "n_RB")], *[c(k).fill_null(c(k).mean()) for k in ("o_pass", "o_run", "d_pass", "d_run")])
    DEFK, OFFK = SL.DEF_T, SL.OFF_T

    def build(L):
        cd, co = SL.comp(on, L, DEFK, "def"), SL.comp(on, L, OFFK, "off")
        df = xb.filter((c("season") >= 2017) & ~c("db") & c("epa").is_not_null()).join(cd, on=["game_id", "play_id"], how="left").join(co, on=["game_id", "play_id"], how="left")
        return df.with_columns(*[c(k).fill_null(0.0) for k in DEFK + OFFK])

    def inter(df):
        O, D = df.select(OFFK).to_numpy(), df.select(DEFK).to_numpy()
        named = (df["TE_block"].to_numpy() * df["IDL_run"].to_numpy())[:, None]
        allp = np.einsum("ni,nj->nij", O, D).reshape(len(df), -1)
        return {"1 named pair (blocking TEs x run stoppers)": (named, None), "2 every pair, shrunk": (allp, None),
                "3 matchup matrix (rank 2)": (allp, SL.rank2_rect(len(OFFK), len(DEFK)))}

    base = ["d1", "d2", "d3", "ytg", "yl", "sd", "wp", "gsr", "xpass", "n_CB", "n_S", "n_IDL", "n_TE", "n_RB", "o_pass", "o_run", "d_pass", "d_run"]
    d = build(lab)
    T = range(2020, 2025)
    e1, e2, g = SL.stage(d, "epa", base, DEFK + OFFK, inter, T)
    nl = SL.null_gains(build, "epa", base, DEFK + OFFK, inter, T, lab)
    SL.LOG = LOG
    SL.out = out
    SL.report("I721", e1, e2, g, nl)
    # a reading: EPA a run by blocking TEs and run stoppers on the field
    tab = d.group_by(te=c("TE_block").clip(0, 2), dl=c("IDL_run").clip(0, 3)).agg(epa=c("epa").mean(), n=pl.len()).sort(["te", "dl"])
    out("  read (raw means, no controls): EPA a run by blocking TEs (rows) and run stoppers (columns) on the field: " + "; ".join(f"TE{int(r['te'])}/DL{int(r['dl'])} {r['epa']:+.3f} (n {r['n']})" for r in tab.iter_rows(named=True) if r["n"] >= 300))


def main():
    s, h = F.season_frames()
    s, h = FL.derive(s), FL.derive(h)
    staff = FL.staff_table()
    out("# roles-archetypes-v2 third look")
    s2 = i716(s, h, staff)
    i717(s2)
    i720(s)
    # labels for the refill tests: RB with its preferred three groups (mixture), TE by rules
    out("\n## I718 and I719: when a team's player leaves, does the team refill the role? (next-season change; teams 2016-2023 -> 2017-2024)")
    _, P, meth, Z = quiet(FL.run_group, "RB", s, h, staff, k_force=3)
    m = meth["mixture"][0](Z(P), P.select(list(FL.G["RB"][5])).to_numpy())
    rb = P.select("gsis_id", "season").with_columns(label=pl.Series(np.where(m["H204 catching"], "RB_catch", "RB_other").tolist()))
    _, P2, meth2, Z2 = quiet(FL.run_group, "TE", s, h, staff)
    m2 = meth2["rules"][0](Z2(P2), P2.select(list(FL.G["TE"][5])).to_numpy())
    te = P2.select("gsis_id", "season").with_columns(label=pl.Series(np.where(m2["H206 run blocker"], "TE_block", "TE_other").tolist()))
    x = SL.plays_with_xpass()
    pos = s.select("gsis_id", "season", "group")
    dbs = x.filter(c("db")).group_by(team="posteam", season="season").agg(n=pl.len())
    rbt = (x.filter((c("pass_attempt") == 1) & (c("sack") == 0) & c("receiver_player_id").is_not_null())
           .join(pos.rename({"gsis_id": "receiver_player_id"}), on=["receiver_player_id", "season"], how="left")
           .filter(c("group") == "RB").group_by(team="posteam", season="season").agg(t=pl.len()))
    rate18 = dbs.join(rbt, on=["team", "season"]).select("team", "season", rate=c("t") / c("n"))
    ok18, _ = refill(s, rb, "RB_catch", rate18, "RB targets a dropback (I718)")
    on = SL.onfield(x.filter(~c("db")))
    runs = x.filter(~c("db")).group_by(team="posteam", season="season").agg(n=pl.len())
    tes = on.filter(c("side") == "off").join(pos, on=["gsis_id", "season"], how="left").filter(c("group") == "TE").group_by("team", "season").agg(t=pl.len())
    rate19 = runs.join(tes, on=["team", "season"]).select("team", "season", rate=c("t") / c("n"))
    ok19, _ = refill(s, te, "TE_block", rate19, "TEs on the field a run (I719)")
    out(f"=> I718 {'HOLDS' if ok18 else 'fails'}; I719 {'HOLDS' if ok19 else 'fails'}")
    i721(s, h)
    (HERE / "third_look.txt").write_text("\n".join(LOG), encoding="utf-8")


if __name__ == "__main__":
    main()
