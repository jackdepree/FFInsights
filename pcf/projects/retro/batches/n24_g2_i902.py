# ruff: noqa: E501, I001
"""N24 g2, I902 (Opus's dream): a receiver's own share times the new head coach's pass volume, on next-season yards.
Test as written in retro/dreams13/opus.md, filled in by N24_g2_bets.md. Rows: WR/TE with 40+ targets in t-1 on a team whose head coach is new in t.
Run from pcf/ with PYTHONPATH=src PCF_DATA_DIR=<main checkout data>."""
from n24_g2_common import Out, c, pl, np, HERE, COPIES, SEED

from d11_common import table
from d12_common import _fit, _pred, gain_ci, f_gain, by_season
from pcf.config import get_config
from pcf.experts.coaching_choices import data as CD

out = Out("n24_g2_i902")
F = CD.FRANCHISE
pg = table("player_game", range(2005, 2025), {"player_game": ("roster", "stats")}).filter(c("position").is_in(["WR", "TE"]) | (c("attempts") > 0) | (c("carries") > 0) | (c("targets") > 0))
pg = pg.with_columns(team=c("team").replace(F)).filter(c("game_id").str.slice(0, 4).cast(pl.Int32) <= 2024)
# team-season volume: pass attempts, plays, games, targets
tv = pg.group_by("team", "season").agg(att=c("attempts").sum(), car=c("carries").sum(), tgt=c("targets").sum(), games=c("game_id").n_unique()).with_columns(plays=c("att") + c("car"), att_pg=c("att") / c("games"), plays_pg=(c("att") + c("car")) / c("games"))
# player-season: his team in the season (most games), targets, yards
rec = pg.filter(c("position").is_in(["WR", "TE"]) & c("targets").is_not_null()).group_by("gsis_id", "season", "team").agg(tgt=c("targets").sum(), yds=c("receiving_yards").sum(), g=pl.len(), pos=c("position").first()).sort("gsis_id", "season", "g", "team", descending=[False, False, True, False]).unique(["gsis_id", "season"], keep="first", maintain_order=True)
prev = rec.select("gsis_id", season=c("season") + 1, p_tgt="tgt", p_yds="yds", p_team="team").filter(c("p_tgt") >= 40)
d = rec.join(prev, on=["gsis_id", "season"]).join(tv.select("team", "season", "tgt", "att_pg", "plays_pg").rename({"tgt": "t_tgt"}), left_on=["p_team", c("season") - 1], right_on=["team", "season"], how="left")
# his share in t-1 on his t-1 team; the volume that matters is the new team's t-1 volume
d = d.rename({"att_pg": "p_att_pg", "plays_pg": "p_plays_pg"}).with_columns(share=c("p_tgt") / c("t_tgt"))
nv = tv.select(team="team", s1=c("season") + 1, v_att_pg="att_pg", v_plays_pg="plays_pg")
d = d.join(nv, left_on=["team", "season"], right_on=["team", "s1"], how="left")
# head coaches from the card (hc keyed), earlier seasons only
hc = pl.scan_parquet(get_config().zone("outputs") / "coaching-choices" / "2f4aaa9eb54740dbbf18842de6ef5631" / "history.parquet").filter((c("key_kind") == "hc") & (c("measure") == "proe") & (c("season") <= 2024)).collect()
hc = hc.with_columns(team=c("team").replace(F)).sort("season", "team", "hc").unique(["season", "team"], keep="last", maintain_order=True).select("season", "team", "hc", lean=c("mean") - c("league"), seen="seen")
hp = hc.select(team="team", s1=c("season") + 1, hc_prev="hc")
hc = hc.join(hp, left_on=["team", "season"], right_on=["team", "s1"], how="left").with_columns(new_hc=(c("hc") != c("hc_prev")) & c("hc_prev").is_not_null())
d = d.join(hc.select("season", "team", "lean", "seen", "new_hc"), on=["season", "team"], how="left")
out(f"WR/TE with 40+ targets in t-1 and a stats row in t: {d.height}; on a team with a new head coach: {d.filter(c('new_hc') == True).height}; with a card (seen): {d.filter((c('new_hc') == True) & (c('seen') == True)).height}")  # noqa: E712
d = d.filter((c("new_hc") == True) & c("v_att_pg").is_not_null() & c("share").is_not_null()).with_columns(c("lean").fill_null(0.0), c("seen").fill_null(False))  # noqa: E712
d = d.with_columns(vol=c("share") * c("v_att_pg"), card=c("share") * c("lean") * c("v_plays_pg"), key=c("gsis_id"), y=c("yds").cast(pl.Float64), last=c("p_yds").cast(pl.Float64)).sort("season", "gsis_id")
out(f"rows {d.height}; seasons {d['season'].min()}-{d['season'].max()}; lean sd {1000 * d['lean'].std():.1f} thousandths of pass rate; lean is zero for {d.filter(c('lean') == 0).height} rows")
out(f"  yards sd {d['y'].std():.0f}; r(yards, last yards) {np.corrcoef(d['y'], d['last'])[0, 1]:+.3f}; r(yards, share x volume) {np.corrcoef(d['y'], d['vol'])[0, 1]:+.3f}; r(residual of those, card) shown below")

BASE, NEW = ["last", "vol"], ["card"]
TW = {"test seasons 2019-2024": range(2019, 2025), "earlier seasons 2013-2018": range(2013, 2019)}


def walk(df, cols, tests):
    s = df["season"].to_numpy()
    X, yy = df.select(cols).to_numpy().astype(float).reshape(df.height, -1), df["y"].to_numpy()
    o = np.full(df.height, np.nan)
    for t in tests:
        tr, te = s < t, s == t
        if tr.sum() >= 30 and te.sum():
            o[te] = _pred(_fit(X[tr], yy[tr]), X[te])
    return o


def gain_of(df, tests, new=NEW, y=None):
    dd = df if y is None else df.with_columns(pl.Series("y", y))
    pb, pn = walk(dd, BASE, tests), walk(dd, BASE + new, tests)
    ok = np.isfinite(pb) & np.isfinite(pn)
    yy = dd["y"].to_numpy()[ok]
    sb, sn = (yy - pb[ok]) ** 2, (yy - pn[ok]) ** 2
    return gain_ci(sb, sn, dd["key"].to_numpy()[ok]), by_season(sb, sn, dd["season"].to_numpy()[ok]), int(ok.sum()), (pb, pn, ok)


def copy_gain(df, tests, k):
    """Leans shuffled among the season's new head coaches' teams (whole team-season units), card rebuilt."""
    rng = np.random.default_rng(SEED + k)
    teams = df.select("season", "team", "lean").unique(["season", "team"]).sort("season", "team")
    sh = []
    for s in sorted(teams["season"].unique().to_list()):
        t = teams.filter(c("season") == s)
        sh.append(t.with_columns(lean2=pl.Series(rng.permutation(t["lean"].to_numpy()))))
    dd = df.join(pl.concat(sh).select("season", "team", "lean2"), on=["season", "team"]).with_columns(card=c("share") * c("lean2") * c("v_plays_pg"))
    pb, pn = walk(dd, BASE, tests), walk(dd, BASE + NEW, tests)
    ok = np.isfinite(pb) & np.isfinite(pn)
    yy = dd["y"].to_numpy()[ok]
    return 100 * (1 - ((yy - pn[ok]) ** 2).sum() / ((yy - pb[ok]) ** 2).sum())


res = {}
for name, tests in TW.items():
    g, ps, n, _ = gain_of(d, tests)
    best = max(copy_gain(d, tests, k) for k in range(COPIES))
    res[name] = (g, best, ps)
    out(f"\n{name}: {n} held-out rows, share x lean x plays beside last yards and share x team volume: gain {f_gain(g)}; best of {COPIES} shuffled-lean copies {best:+.2f}%; beats all: {g[0] > best}")
    out("   by season: " + " ".join(f"{s % 100:02d}:{v:+.1f}" for s, v in ps.items()))
    out.season(name, ps)
# second reading: coaches with a card only
dc = d.filter(c("seen"))
for name, tests in TW.items():
    if dc.height >= 60:
        g, ps, n, _ = gain_of(dc, tests)
        out(f"  cards only ({dc.height} rows in all), {name}: {n} held-out rows, gain {f_gain(g)}")
# W37 as written: +40 attempts a season for new coaches with a high lean (above the median of seen leans, >0); yards + 40 x his share x yards per target of last season
hi = (d["lean"] > 0).to_numpy()
add = 40 * d["share"].to_numpy() * (d["p_yds"].to_numpy() / d["p_tgt"].to_numpy()) * hi
out(f"\nW37 plant: +40 attempts for the {int(hi.sum())} rows whose new coach has a positive lean; mean added yards on those rows {add[hi].mean():.1f} (his target share x last season's yards per target x 40)")
for mult in (1, 5):
  for name, tests in TW.items():
    g0, _, _, _ = gain_of(d, tests)
    gp, _, n, (pb, pn, ok) = gain_of(d, tests, y=d["y"].to_numpy() + mult * add)
    h = hi[ok]
    out(f"  plant x{mult} ({40 * mult} attempts), {name}: with the plant gain {f_gain(gp)} (without {f_gain(g0)}); the new fit raises its forecast on planted rows by {(pn[ok] - pb[ok])[h].mean():.1f} yards on average, against {mult * add[ok][h].mean():.1f} planted")
rng = np.random.default_rng(SEED)
gq, _, _, _ = gain_of(d, TW["test seasons 2019-2024"], y=rng.permutation(d["y"].to_numpy()))
out(f"  nothing planted (yards shuffled among rows): gain {f_gain(gq)}")
g, best, ps = res["test seasons 2019-2024"]
ge, _, _ = res["earlier seasons 2013-2018"]
rev = ge[2] < 0
out(f"\nPASS RULE (test-seasons gain interval above 0, no reversal on 2013-2018 (its interval not below 0), above the best copy): {'YES' if g[1] > 0 and not rev and g[0] > best else 'no'}")
out.save()
