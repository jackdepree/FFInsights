# ruff: noqa: E501, I001
"""N27 part A, item 3: player-opportunity's next game with backs' ranges by usage third (I340) and
rookies' draft-capital lift (I342), from the package's `ranges` module; the same forecast as
build2/nextgame.py. Bets: N27_A_bets.md. Writes only the .txt and .csv beside this script.

    PYTHONPATH=src <python> projects/retro/batches/n27_games.py
"""
import json

from n24_g2_common import Out, fmt, c, pl, np, HERE

from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import frame as F
from pcf.composites.player_opportunity import model as M
from pcf.composites.player_opportunity import ranges as N
from pcf.config import get_config

out = Out("n27_games")
SEED = get_config().seed
TEST, EARLY = list(range(2019, 2025)), [2017, 2018]
d = pl.read_parquet(F.cache_dir() / "rows_hat.parquet")
picks = json.loads((F.cache_dir() / "picks.json").read_text())["rung1"]["2019"]
pred = N.forecast_walk(d, picks, "_sat", range(2016, 2025))
info = d.select(*B.KEYS, "season", "pos", "played", "targets", "carries", "opps", "team_season", "years_exp", p_use=c("p_snap").fill_null(c("p_si")))
j = pred.join(info, on=B.KEYS).join(N.draft_numbers(range(2013, 2025)), on="gsis_id", how="left")
FORMS = {"old": (False, False), "i340": (True, False), "i342": (False, True), "both": (True, True)}


def build(data, target, form, seasons):
    tiers, lift = FORMS[form]
    return pl.concat(
        N.forecast(target, data.filter((c("season") < s) & (c("season") >= N.TRAIN_FROM)), data.filter(c("season") == s), tiers, lift)
        for s in seasons
    ).sort(*B.KEYS)


def score(e, t):
    q = e.select("q10", "q50", "q90").to_numpy().astype(float)
    return M.pinball(q, e[t].to_numpy().astype(float))


def cover(e, t):
    y = e[t].to_numpy().astype(float)
    F_ = np.zeros((e.height, len(M.GRID)))
    phi, m, p = e["phi"].to_numpy(), e["centre"].to_numpy(), e["p_use"].to_numpy()
    for v in np.unique(phi):
        at = phi == v
        F_[at] = M.cdf(m[at], float(v), p[at])
    return M.coverage(F_, y, SEED)


def change(a, b, e):
    """a against b: share of b's loss removed, interval from team-seasons, per season."""
    g = M.gain(a, b, e["team_season"].to_numpy(), SEED)
    per = M.by_season(a, b, e["season"].to_numpy())
    return g, " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in per.items())


def pct(g):
    return fmt(tuple(100 * x for x in g))


rows = []
for label, seasons in (("2019-2024", TEST), ("earlier 2017-2018 (W14)", EARLY)):
    out(f"\n================ {label}")
    E = {(t, f): build(j, t, f, seasons) for t in N.TARGETS for f in FORMS}
    out("== I340: backs, dispersion by usage third against by position (lift off)")
    for t in ("carries", "opps"):
        a, b = (E[t, f].filter(c("pos") == "RB") for f in ("i340", "old"))
        (ia, ra), (ib, rb) = cover(a, t), cover(b, t)
        sa, sb = score(a, t), score(b, t)
        g, per = change(sa, sb, a)
        out(f"  {t}: coverage by position {100 * ib:.1f}% (randomized {100 * rb:.1f}%) -> by third {100 * ia:.1f}% ({100 * ra:.1f}%); range score {sb.mean():.4f} -> {sa.mean():.4f} ({100 * (sa.mean() / sb.mean() - 1):+.2f}%); removed {pct(g)}")
        out(f"      by season: {per}")
        rows += [{"test": f"I340 {t}", "window": label, "season": int(s), "gain": 100 * v} for s, v in M.by_season(sa, sb, a["season"].to_numpy()).items()]
    out("== I342: rookies' squared error of the mean, lifted against not (every rookie row)")
    rook = c("years_exp") == 0
    for t in N.TARGETS:
        a, b = E[t, "i342"].filter(rook), E[t, "old"].filter(rook)
        y = a[t].to_numpy().astype(float)
        ea, eb = (a["mean"].to_numpy() - y) ** 2, (b["mean"].to_numpy() - y) ** 2
        g, per = change(ea, eb, a)
        (ia, ra), (ib, rb) = cover(a, t), cover(b, t)
        out(f"  {t}: {pct(g)} on {a.height:,} rows; rookies' 80% coverage {100 * ib:.1f}% ({100 * rb:.1f}%) -> {100 * ia:.1f}% ({100 * ra:.1f}%); range score removed {pct(change(score(a, t), score(b, t), a)[0])}")
        out(f"      by season: {per}")
        rows += [{"test": f"I342 {t}", "window": label, "season": int(s), "gain": 100 * v} for s, v in M.by_season(ea, eb, a["season"].to_numpy()).items()]
    both = {t: E[t, "i342"].filter(rook) for t in N.TARGETS}
    gap = np.abs(both["targets"]["mean"].to_numpy() + both["carries"]["mean"].to_numpy() - both["opps"]["mean"].to_numpy())
    out(f"  rookies' lifted targets + carries against lifted opportunities (they differ only where one is held at 0): mean gap {gap.mean():.4f}, largest {gap.max():.3f}")
    if label == "2019-2024":
        t = "opps"
        base = E[t, "old"].filter(rook)
        y = base[t].to_numpy().astype(float)
        best = -9.0
        for k in range(1, 20):
            r = j.filter(rook)
            sh = M.shuffle_within(r, ["draft_number"], ["season"], k)
            data = pl.concat([j.filter(~rook.fill_null(False)), sh])
            a = build(data, t, "i342", seasons).filter(rook)
            best = max(best, float(1 - ((a["mean"].to_numpy() - y) ** 2).sum() / ((base["mean"].to_numpy() - y) ** 2).sum()))
        out(f"  19 copies (draft number moved among rookies of a season), opportunities: best {100 * best:+.2f}%")
    out("== Together (both on) against I340 alone and against neither")
    for t in N.TARGETS:
        a, b, o = E[t, "both"], E[t, "i340"], E[t, "old"]
        g, _ = change(score(a, t), score(b, t), a)
        g0, per = change(score(a, t), score(o, t), a)
        back = a.filter(c("pos") == "RB")
        inc, rnd = cover(back, t)
        out(f"  {t}: range score on every row removed against I340 alone {pct(g)}, against neither {pct(g0)}; backs' coverage {100 * inc:.1f}% (randomized {100 * rnd:.1f}%); every row {100 * cover(a, t)[0]:.1f}% ({100 * cover(a, t)[1]:.1f}%)")
        ea, eb = (a["mean"].to_numpy() - a[t].to_numpy()) ** 2, (o["mean"].to_numpy() - o[t].to_numpy()) ** 2
        out(f"      mean's squared error on every row against neither: {pct(change(ea, eb, a)[0])}")

    pooled = {f: np.concatenate([score(E[t, f], t) for t in N.TARGETS]) for f in FORMS}
    every = pl.concat([E[t, "both"].select("team_season", "season") for t in N.TARGETS])
    g, per = change(pooled["both"], pooled["i340"], every)
    out(f"  pooled over the three targets, both against I340 alone: {pct(g)}; {per}")

pl.DataFrame(rows).write_csv(HERE / "n27_games_seasons.csv")
out.save()
