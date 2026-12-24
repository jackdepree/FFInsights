# ruff: noqa: E501
"""Group 1b: H321 (does the read order belong to the play caller) and H319 (play action and open receivers).

H321 rules, fixed before any number: play callers = the staff table's opening head coach and
offensive coordinator (no coordinator named = the head coach); a caller is "kept" only if both are;
team-seasons with a midseason change of either are left out. QB-seasons = a team's QB with the most
labelled dropbacks, 150 at least. Shares of labelled dropbacks (first, second, checkdown, scramble
drill, designed), standardised within season.

H319: throws 2022-2024, matched on season, down, distance, depth and box. "Open" = not contested.
"""

import common as K
import numpy as np
import polars as pl
from common import c, say
from g1_pays import to_date

LABELS = ["1", "2", "CHK", "SD", "DES"]


def person(x):
    import re
    import unicodedata
    if x is None:
        return None
    s = unicodedata.normalize("NFKD", x).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\(.*?\)|\[.*?\]|\b(jr|sr|ii|iii|iv)\b|[^a-z ]", "", s)
    return " ".join(s.split()) or None


def qb_seasons(d):
    lab = d.filter(c("read_thrown").is_in(LABELS))
    q = lab.group_by("season", "posteam", "qb").agg(
        pl.len().alias("n"), (c("read_thrown") == "1").mean().alias("first"), (c("read_thrown") == "DES").mean().alias("designed"))
    q = q.filter(c("n") >= 150).sort("n", descending=True).unique(["season", "posteam"], keep="first", maintain_order=True)
    for col in ("first", "designed"):
        q = q.with_columns(((c(col) - c(col).mean().over("season")) / c(col).std().over("season")).alias("z_" + col))
    s = K.staff().filter(c("season") >= 2022, ~c("hc_changed"), ~c("oc_changed"))
    s = s.with_columns(c("hc_open").map_elements(person, return_dtype=pl.String).alias("hc"),
                       c("oc_open").map_elements(person, return_dtype=pl.String).alias("oc"))
    s = s.with_columns(c("oc").fill_null(c("hc")))
    return q.join(s.select(c("team").alias("posteam"), c("season").cast(pl.Int32), "hc", "oc"), on=["posteam", "season"], how="inner")


def pair_sets(q):
    nxt = q.with_columns((c("season") - 1).alias("season"))
    by_qb = q.join(nxt, on=["season", "qb"], suffix="_n")
    by_team = q.join(nxt, on=["season", "posteam"], suffix="_n")
    same = (c("hc") == c("hc_n")) & (c("oc") == c("oc_n"))
    a = by_qb.filter((c("posteam") != c("posteam_n")) | ~same)
    b = by_team.filter(same, c("qb") != c("qb_n"))
    ref = by_qb.filter(c("posteam") == c("posteam_n"), same)
    return {"QB kept, caller changed": a, "caller kept, QB changed": b, "both kept": ref}


def stats(sets, col):
    return {k: K.corr(v["z_" + col], v["z_" + col + "_n"]) for k, v in sets.items()}


def diff_ci(sets, col, b=2000):
    a, bb = sets["QB kept, caller changed"], sets["caller kept, QB changed"]
    ax, ay = a["z_" + col].to_numpy(), a["z_" + col + "_n"].to_numpy()
    bx, by = bb["z_" + col].to_numpy(), bb["z_" + col + "_n"].to_numpy()
    out = []
    for _ in range(b):
        i, j = K.RNG.integers(0, len(ax), len(ax)), K.RNG.integers(0, len(bx), len(bx))
        out.append(K.corr(bx[j], by[j]) - K.corr(ax[i], ay[i]))
    return np.nanpercentile(out, [5, 95])


def h321(d):
    say("== H321: the read order, the play caller or the QB ==")
    q = qb_seasons(d)
    sets = pair_sets(q)
    say(f"QB-seasons with 150+ labelled dropbacks and a settled staff: {q.height}")
    for k, v in sets.items():
        say(f"  {k:<26} {v.height} pairs of seasons")
    if min(sets["QB kept, caller changed"].height, sets["caller kept, QB changed"].height) < 10:
        say("  Fewer than 10 on one side: too thin, no verdict.")
    rng = np.random.default_rng(321)
    for col in ("first", "designed"):
        st = stats(sets, col)
        say(f"\n  {col} read share, season to next (correlation): " + "; ".join(f"{k} {v:+.2f}" for k, v in st.items()))
        real = st["caller kept, QB changed"] - st["QB kept, caller changed"]
        lo, hi = diff_ci(sets, col)
        null = []
        for _ in range(19):
            sh = q.with_columns(pl.col("z_" + col).shuffle(seed=int(rng.integers(1e9))).over("season"))
            s2 = stats(pair_sets(sh), col)
            null.append(s2["caller kept, QB changed"] - s2["QB kept, caller changed"])
        say(f"  caller minus QB: {real:+.2f}, 90% [{lo:+.2f}, {hi:+.2f}]; 19 copies {min(null):+.2f} to {max(null):+.2f}")
        for k in ("QB kept, caller changed", "caller kept, QB changed"):
            v = sets[k]
            boot = [K.corr(v["z_" + col].to_numpy()[i], v["z_" + col + "_n"].to_numpy()[i]) for i in (K.RNG.integers(0, v.height, v.height) for _ in range(2000))]
            say(f"    {k}: {st[k]:+.2f}, 90% [{np.nanpercentile(boot, 5):+.2f}, {np.nanpercentile(boot, 95):+.2f}]")
    say("\n  Planted check: shares rebuilt on the real pairs from a fake caller or QB trait (repeat 0.0 or 0.6), 500 draws each")
    for label, wc, wq in (("nothing", 0.0, 0.0), ("caller's", 0.6, 0.0), ("QB's", 0.0, 0.6)):
        diffs, clear = [], 0
        ckey = q.select(pl.concat_str(["hc", "oc", "posteam"], separator="|")).to_series().to_numpy()
        qkey = q["qb"].to_numpy()
        ci, qi = K.codes(ckey), K.codes(qkey)
        for k in range(500):
            r = np.random.default_rng(k)
            z = np.sqrt(wc) * r.standard_normal(ci.max() + 1)[ci] + np.sqrt(wq) * r.standard_normal(qi.max() + 1)[qi] + np.sqrt(1 - wc - wq) * r.standard_normal(q.height)
            s2 = stats(pair_sets(q.with_columns(pl.Series("z_first", z))), "first")
            diffs.append(s2["caller kept, QB changed"] - s2["QB kept, caller changed"])
        say(f"    {label:<9} caller minus QB averages {np.mean(diffs):+.2f}; middle 90% of draws {np.percentile(diffs, 5):+.2f} to {np.percentile(diffs, 95):+.2f}; above the no-trait 95th percentile in {100 * np.mean(np.array(diffs) > (p95 if label != 'nothing' else np.percentile(diffs, 95))):.0f}%")
        if label == "nothing":
            p95 = np.percentile(diffs, 95)


def matched(y, flag, cell):
    """Effect of the flag on y among flagged plays, within cells that hold both kinds; and the rows' weights."""
    n = cell.max() + 1
    n1, n0 = np.bincount(cell, flag, n), np.bincount(cell, 1 - flag, n)
    s1, s0 = np.bincount(cell, y * flag, n), np.bincount(cell, y * (1 - flag), n)
    ok = (n1 > 0) & (n0 > 0)
    return float(((s1[ok] - n1[ok] * s0[ok] / n0[ok]).sum()) / n1[ok].sum())


def shuffle_in(flag, cell, rng):
    order = np.lexsort((rng.random(len(cell)), cell))
    out = np.empty_like(flag)
    out[np.argsort(cell, kind="stable")] = flag[order]
    return out


def h319(d):
    say("\n== H319: play action and open receivers ==")
    t = d.filter(c("thrown"), c("air_yards").is_not_null(), c("is_contested_ball").is_not_null(), c("is_play_action").is_not_null(),
                 c("n_defense_box").is_not_null(), ~c("is_throw_away").fill_null(False))
    base = ["season", "down", c("ydstogo").clip(0, 20).cut([2, 5, 9, 10, 15]).cast(pl.String).alias("dist"),
            c("air_yards").cut([-1, 4, 9, 14, 19]).cast(pl.String).alias("depth"), c("n_defense_box").clip(5, 8).alias("box")]
    keys = t.select(base)
    cell = K.codes(keys.select(pl.concat_str(pl.all(), separator="|")).to_series())
    pa = t["is_play_action"].cast(pl.Float64).to_numpy()
    y = {"open (not contested)": 1 - t["is_contested_ball"].cast(pl.Float64).to_numpy(),
         "open and catchable": (t["is_catchable_ball"] & ~t["is_contested_ball"]).cast(pl.Float64).to_numpy(),
         "completed": t["complete_pass"].to_numpy()}
    game = t["game_id"].to_numpy()
    say(f"Throws: {t.height:,}; with play action {int(pa.sum()):,}")
    rng = np.random.default_rng(319)
    for name, v in y.items():
        eff = matched(v, pa, cell)
        lo, hi = K.boot_stat(lambda r, v=v: matched(v[r], pa[r], cell[r]), game, 500)
        null = [matched(v, shuffle_in(pa, cell, rng), cell) for _ in range(19)]
        say(f"  play action, {name:<22} {100 * eff:+.2f} points, 90% [{100 * lo:+.2f}, {100 * hi:+.2f}]; copies {100 * min(null):+.2f} to {100 * max(null):+.2f}; raw share without play action {100 * v[pa == 0].mean():.1f}%")

    ns = ~t["is_screen_pass"].to_numpy()
    for name, v in y.items():
        lo, hi = K.boot_stat(lambda r, v=v[ns]: matched(v[r], pa[ns][r], cell[ns][r]), game[ns], 300)
        say(f"  without screens: play action, {name:<22} {100 * matched(v[ns], pa[ns], cell[ns]):+.2f} [{100 * lo:+.2f}, {100 * hi:+.2f}]")

    say("\n  How much of the completion gain goes with openness (match also on contested, then on contested and catchable):")
    comp = y["completed"]
    open_ = y["open (not contested)"].astype(int)
    catch = t["is_catchable_ball"].cast(pl.Int64).to_numpy()
    for label, extra in (("contested or not", open_), ("catchable or not (accuracy and openness together)", catch), ("both", open_ * 2 + catch)):
        cell2 = K.codes(np.char.add(cell.astype(str), np.char.add("|", extra.astype(str))))
        total, rest = matched(comp, pa, cell), matched(comp, pa, cell2)
        lo, hi = K.boot_stat(lambda r, cell2=cell2: matched(comp[r], pa[r], cell[r]) - matched(comp[r], pa[r], cell2[r]), game, 500)
        say(f"    held {label:<50} gain {100 * total:+.2f} -> {100 * rest:+.2f}; carried {100 * (total - rest):+.2f} points [{100 * lo:+.2f}, {100 * hi:+.2f}] ({100 * (total - rest) / total:.0f}%)")

    say("\n  Planted check (shuffled play-action flags; contested throws turned open on the flagged plays):")
    fake = shuffle_in(pa, cell, np.random.default_rng(5))
    for size in (0.0, 0.01, 0.02, 0.04):
        v = y["open (not contested)"].copy()
        pool = np.flatnonzero((fake == 1) & (v == 0))
        flip = np.random.default_rng(6).choice(pool, int(size * fake.sum()), replace=False)
        v[flip] = 1
        lo, hi = K.boot_stat(lambda r, v=v: matched(v[r], fake[r], cell[r]), game, 500)
        null = [matched(v, shuffle_in(fake, cell, np.random.default_rng(700 + i)), cell) for i in range(19)]
        say(f"    +{100 * size:.0f} points planted: found {100 * matched(v, fake, cell):+.2f} [{100 * lo:+.2f}, {100 * hi:+.2f}], copies up to {100 * max(null):+.2f}")
    return t


def h319_pays(d):
    say("\n  Pays: next game's completion rate, 2023-2024, with the team's play-action rate to date beside its and the opponent's completion record (within season)")
    t = d.filter(c("thrown"), c("is_play_action").is_not_null(), ~c("is_throw_away").fill_null(False))
    g = t.group_by("season", "week", "game_id", "posteam", "defteam").agg(c("complete_pass").mean().alias("comp"), c("is_play_action").cast(pl.Float64).mean().alias("pa")).sort("season", "week", "game_id")
    season, week, game = g["season"].to_numpy(), g["week"].to_numpy(), K.codes(g["game_id"])

    def level(v):
        return v - np.array([v[season == s].mean() for s in (2022, 2023, 2024)])[season - 2022]

    y = level(g["comp"].to_numpy())
    xb = np.column_stack([np.ones(g.height), level(to_date(g, "posteam", "comp")), level(to_date(g, "defteam", "comp"))])
    e = level(to_date(g, "posteam", "pa"))
    keep = (season >= 2023) & (week >= 3)

    def gain(yy, e):
        out = []
        for x in (xb, np.column_stack([xb, e / e.std()])):
            p = np.zeros(len(yy))
            for s in (2023, 2024):
                p[season == s] = x[season == s] @ K.ridge(x[season < s], yy[season < s], 1.0)
            out.append((yy - p) ** 2)
        diff = (out[0] - out[1])[keep]
        return 100 * diff.sum() / out[0][keep].sum(), diff, out[0][keep]

    v, diff, se0 = gain(y, e)
    lo, hi = K.boot_ratio(diff, se0, K.codes(game[keep]))
    rng = np.random.default_rng(9)
    perm = lambda: np.concatenate([e[season == s][rng.permutation((season == s).sum())] for s in (2022, 2023, 2024)])  # noqa: E731
    order = np.argsort(season, kind="stable")
    null = []
    for _ in range(19):
        sh = np.empty_like(e)
        sh[order] = perm()
        null.append(gain(y, sh)[0])
    say(f"    {int(keep.sum())} team-games: {v:+.3f}% of squared error [{100 * lo:+.3f}, {100 * hi:+.3f}], copies max {max(null):+.3f}%")
    sh = np.empty_like(e)
    sh[order] = perm()
    for size in (0.0, 0.15):
        say(f"    planted check: {size:.2f} of the spread tied to a shuffled rate -> {gain(y + size * y.std() * sh / sh.std(), sh)[0]:+.3f}%")


def main():
    d = K.dropbacks((2022, 2023, 2024))
    h321(d)
    h319(d)
    h319_pays(d)


if __name__ == "__main__":
    main()
