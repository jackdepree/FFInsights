# ruff: noqa: E501, I001
"""N24 g2, I908 (Opus's dream): a tight end's targets against a defense that answers 12 personnel with more DBs.
Test as written in retro/dreams13/opus.md, filled in by N24_g2_bets.md. Run from pcf/ with PYTHONPATH=src PCF_DATA_DIR=<main checkout data>."""
from n24_g2_common import Out, c, pl, np, HERE, COPIES, SEED

from d11_common import table
from d12_common import walk, gain_ci, f_gain, by_season
from pcf.data.clean import personnel as PERS
from pcf.experts.coaching_choices import data as CD

out = Out("n24_g2_i908")
F = CD.FRANCHISE
DB = r"\d+ (?:DB|CB|FS|SS|S)\b"  # D11's pattern: 2023 on lists CB, FS and SS
parts = []
for s in range(2016, 2025):
    p = table("play", [s], {"play": ("pbp", "participation")})
    p = p.filter((c("season_type") == "REG") & c("down").is_in([1.0, 2.0, 3.0]) & c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0))
    parts.append(p.select("game_id", "defteam", "offense_personnel", "defense_personnel").with_columns(season=pl.lit(s, pl.Int32)))
pl_ = pl.concat(parts).with_columns(db=pl.when(c("defense_personnel").fill_null("") != "").then(c("defense_personnel").str.extract_all(DB).list.eval(pl.element().str.extract(r"(\d+)").cast(pl.Int32)).list.sum()), grp=PERS.offense_group(c("offense_personnel")), team=c("defteam").replace(F))
p12 = pl_.filter((c("grp") == "12") & c("db").is_not_null()).with_columns(nick=(c("db") >= 5).cast(pl.Float64))
lg = p12.group_by("season").agg(lg=c("nick").mean())
df_ = p12.group_by("season", "team").agg(n=pl.len(), games=c("game_id").n_unique(), rate=c("nick").mean()).join(lg, on="season")
df_ = df_.filter(c("games") >= 8).with_columns(resp=c("rate") - c("lg"), s1=c("season") + 1).select(opponent="team", season=c("s1"), resp="resp")
out(f"defense-seasons with a response rate (12 personnel, 8+ games): {df_.height}; league 12-personnel 5+DB share by season: " + " ".join(f"{a}:{b:.2f}" for a, b in lg.sort("season").rows()))
r2 = p12.group_by("season", "team").agg(rate=c("nick").mean())
rp = r2.join(r2.with_columns(season=c("season") - 1), on=["season", "team"], suffix="_n")
out(f"  the response rate repeats season to season at r {np.corrcoef(rp['rate'], rp['rate_n'])[0, 1]:+.3f} ({rp.height} pairs, raw rate)")

pg = table("player_game", range(2016, 2025), {"player_game": ("roster", "snaps", "stats")}).filter(c("game_id").str.slice(0, 4).cast(pl.Int32) <= 2024)
pg = pg.with_columns(team=c("team").replace(F), opponent=c("opponent").replace(F))
tt = pg.group_by("game_id", "team").agg(team_tgt=c("targets").sum())
te = pg.filter((c("position") == "TE") & c("targets").is_not_null()).join(tt, on=["game_id", "team"]).filter(c("team_tgt") > 0).with_columns(share=c("targets") / c("team_tgt"), yards=c("receiving_yards").fill_null(0).cast(pl.Float64))
ssn = te.group_by("gsis_id", "season").agg(tg=c("targets").sum(), sh=c("share").mean(), yd=c("yards").mean()).with_columns(s1=c("season") + 1).filter(c("tg") >= 20)
te = te.sort("gsis_id", "season", "week", "game_id")
te = te.with_columns(last8=c("share").shift(1).rolling_mean(8, min_samples=1).over("gsis_id"), last8y=c("yards").shift(1).rolling_mean(8, min_samples=1).over("gsis_id"))
d = te.join(ssn.select("gsis_id", season=c("s1"), prev="sh", prevy="yd"), on=["gsis_id", "season"]).join(df_, on=["opponent", "season"], how="left").filter(c("season") >= 2017)
d = d.with_columns(c("resp").fill_null(0.0), last8=c("last8").fill_null(c("prev")), last8y=c("last8y").fill_null(c("prevy")))
d = d.with_columns(zs=(c("prev") - c("prev").mean().over("season")) / c("prev").std().over("season"))
d = d.with_columns(resp_q=c("resp") * c("zs")).sort("gsis_id", "season", "week", "game_id")
sd = float(d["resp"].std())
out(f"tight end-games {d.height:,} (2017-2024); response sd {sd:.3f}; share mean {d['share'].mean():.3f} sd {d['share'].std():.3f}; r(share, response) {np.corrcoef(d['share'], d['resp'])[0, 1]:+.4f}")
TESTS = range(2019, 2025)


def run(dd, y, base, new):
    pb, pn = walk(dd, y, base, TESTS), walk(dd, y, base + new, TESTS)
    ok = np.isfinite(pb) & np.isfinite(pn)
    yy = dd[y].to_numpy()[ok]
    sb, sn = (yy - pb[ok]) ** 2, (yy - pn[ok]) ** 2
    return gain_ci(sb, sn, dd["gsis_id"].to_numpy()[ok]), by_season(sb, sn, dd["season"].to_numpy()[ok]), int(ok.sum())


def shuffle_opp(dd, seed):
    """Opponents shuffled within the week: each week's teams swap their response rates."""
    rng = np.random.default_rng(seed)
    t = dd.select("season", "week", "opponent", "resp").unique(["season", "week", "opponent"]).sort("season", "week", "opponent")
    parts = []
    for (s, w), g in t.group_by(["season", "week"], maintain_order=True):
        parts.append(g.with_columns(resp2=pl.Series(rng.permutation(g["resp"].to_numpy()))))
    j = dd.join(pl.concat(parts).select("season", "week", "opponent", "resp2"), on=["season", "week", "opponent"], maintain_order="left")
    return j.with_columns(resp=c("resp2"), resp_q=c("resp2") * c("zs"))


def coef(dd, y, base, new):
    X = np.column_stack([np.ones(dd.height), dd.select(base + new).to_numpy().astype(float)])
    return np.linalg.lstsq(X, dd[y].to_numpy().astype(float), rcond=None)[0][1 + len(base):]


NEW = ["resp", "resp_q"]
res = {}
for y, base in (("share", ["last8", "prev"]), ("yards", ["last8y", "prevy"])):
    g, ps, n = run(d, y, base, NEW)
    gs = [run(shuffle_opp(d, SEED + k), y, base, NEW)[0][0] for k in range(COPIES)]
    b = coef(d, y, base, ["resp"])[0]
    res[y] = (g, max(gs), ps)
    out(f"\n{y}: {n:,} held-out rows, gain {f_gain(g)}; best of {COPIES} shuffled-opponent copies {max(gs):+.2f}%; beats all: {g[0] > max(gs)}")
    out("   by season: " + " ".join(f"{s % 100:02d}:{v:+.2f}" for s, v in ps.items()))
    out(f"   slope on the response alone, all rows: {b * sd:+.4f} per sd of response ({'share points' if y == 'share' else 'yards'}{'' if y != 'share' else ' x100 = ' + format(100 * b * sd, '+.2f')})")
    out.season(y, ps)

# W37 as the dream says: -2 points of share per sd of the response; the slope and the gain must come back
rng = np.random.default_rng(SEED)
z = (d["resp"].to_numpy() - d["resp"].mean()) / sd
base = ["last8", "prev"]
noise = d["share"].to_numpy()
for size in (-0.02, -0.005, -0.002):
    yp = noise + size * z
    dd = d.with_columns(share=pl.Series(yp))
    g, _, _ = run(dd, "share", base, NEW)
    out(f"\nW37 plant {100 * size:+.1f} share points per sd: found slope {100 * coef(dd, 'share', base, ['resp'])[0] * sd:+.2f} (unplanted {100 * coef(d, 'share', base, ['resp'])[0] * sd:+.2f}); gain {f_gain(g)}")
dd = d.with_columns(share=pl.Series(rng.permutation(noise)))
g, _, _ = run(dd, "share", base, NEW)
out(f"nothing planted (share shuffled among rows): gain {f_gain(g)}; slope {100 * coef(dd, 'share', base, ['resp'])[0] * sd:+.2f}")
g, best, ps = res["share"]
out(f"\nPASS RULE (share: gain interval above 0 and above the best of {COPIES} copies): {'YES' if g[1] > 0 and g[0] > best else 'no'}")
out.save()
