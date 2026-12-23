"""I1098: a receiver whose QB changes gains or loses by the difference in the two QBs' lift.

Lift: the QB's own effect on yards a target (ridge on all targeted throws of earlier seasons, receivers' own
effects taken out). The column is this week's starter's lift (pregame qb_id) minus the lift of the QB who threw
the receiver most of his targets over his last 16 games. 0 if it is the same QB, or he has no targets yet.
In yards: times his mean targets over his last 8 games with a
target. 0 too if either QB has no earlier-season throws.
"""

import numpy as np
import polars as pl
from scipy import sparse
from sklearn.linear_model import Ridge

c = pl.col
K = ["gsis_id", "game_id"]


def before(rows, hist, by="gsis_id", tol=200):
    """Each row gets hist's latest entry from a strictly earlier week (tol: oldest allowed, in gw; 200 is about two seasons back at most)."""
    by = [by] if isinstance(by, str) else by
    return rows.sort("gw").join_asof(hist.sort("gw"), on="gw", by=by, strategy="backward",
                                     allow_exact_matches=False, tolerance=tol, check_sortedness=False)


def earlier_avg(t, value, by="position", name="avg"):
    """Average of `value` by group over all weeks up to and including each week (join with before(), so strictly earlier)."""
    w = t.filter(c(value).is_not_null()).group_by(by, "gw").agg(s=c(value).sum(), n=pl.len()).sort(by, "gw")
    return w.with_columns((c("s").cum_sum().over(by) / c("n").cum_sum().over(by)).alias(name)).select(by, "gw", name)


def roll(t, value, n, name, by="gsis_id"):
    """Mean of his last n entries including this one (join with before())."""
    return t.sort(by, "gw").with_columns(c(value).rolling_mean(n, min_samples=1).over(by).alias(name))


def done(data, x, cols):
    """One row per player-game, 0 where there is nothing."""
    out = data["rows"].select(K).join(x.select(*K, *cols), on=K, how="left")
    return out.with_columns(c(v).fill_null(0.0).fill_nan(0.0) for v in cols)


def ngs_rec(data):
    """Next Gen receiving rows (games with five targets), with his position."""
    n = data["ngs"].filter(c("ngs_rec_targets").is_not_null())
    return n.join(data["rows"].select(*K, "position"), on=K, how="inner")


DIRECTION = {"i1098_lift_change": 1}


def throws(data):
    """Targeted throws with a named receiver and passer, and the head coach."""
    p = data["plays"].filter((c("pass_attempt") == 1) & (c("two_point_attempt").fill_null(0) == 0)
                             & c("receiver_player_id").is_not_null() & c("passer_player_id").is_not_null())
    p = p.select("game_id", "play_id", "season", "posteam", rec="receiver_player_id", qb="passer_player_id",
                 y=c("receiving_yards").fill_null(0), gw=c("season") * 100 + c("week"))
    co = data["pregame"].select("game_id", posteam="team", coach="coach")
    return p.join(co, on=["game_id", "posteam"], how="left").with_columns(c("coach").fill_null("?")).sort("game_id", "play_id")


def effects(t, parts, alpha=200.0):
    """Ridge of yards a target on receiver, passer (and coach) indicators: each effect is that man's own,
    with the others' taken out. Returns {part: {id: effect}} and the residual of every throw."""
    blocks, ids = [], []
    for part in parts:
        u = sorted(t[part].unique().to_list())
        at = {v: i for i, v in enumerate(u)}
        col = np.array([at[v] for v in t[part].to_list()])
        blocks.append(sparse.csr_matrix((np.ones(t.height), (np.arange(t.height), col)), shape=(t.height, len(u))))
        ids.append(u)
    X = sparse.hstack(blocks).tocsr()
    y = t["y"].to_numpy().astype(float)
    m = Ridge(alpha=alpha, solver="sparse_cg", tol=1e-10).fit(X, y)
    out, k = {}, 0
    for part, u in zip(parts, ids):
        out[part] = dict(zip(u, m.coef_[k:k + len(u)]))
        k += len(u)
    return out, y - m.predict(X)


def main_qb(t, n):
    """After each of a receiver's games: who threw him the most targets over his last n games."""
    g = t.group_by("rec", "gw", "qb").agg(k=pl.len()).sort("rec", "gw", "qb")
    rows, cur, hist = [], None, []
    for rec, gw, qbs, ks in g.group_by("rec", "gw", maintain_order=True).agg("qb", "k").iter_rows():
        if rec != cur:
            cur, hist = rec, []
        hist = (hist + [list(zip(qbs, ks))])[-n:]
        tot = {}
        for game in hist:
            for q, k in game:
                tot[q] = tot.get(q, 0) + k
        rows.append((rec, gw, max(sorted(tot), key=tot.get)))
    return pl.DataFrame(rows, schema=["gsis_id", "gw", "main"], orient="row")


def columns(data):
    t = throws(data)
    rows = data["rows"].select(*K, "gw", "season", "team")
    rows = rows.join(data["pregame"].select("game_id", "team", "qb_id"), on=["game_id", "team"], how="left")
    j = before(rows, main_qb(t, 16))
    tg = t.group_by("rec", "gw").agg(k=pl.len()).rename({"rec": "gsis_id"})
    j = before(j, roll(tg, "k", 8, "tg8").select("gsis_id", "gw", "tg8"))
    out = []
    for s in sorted(j["season"].unique().to_list()):
        past = t.filter(c("season") < s)
        lift = effects(past, ["rec", "qb"])[0]["qb"] if past.height else {}
        part = j.filter(c("season") == s)
        d = [float(lift[a] - lift[b]) * (n or 0.0) if a in lift and b in lift and a != b else 0.0
             for a, b, n in zip(part["qb_id"].to_list(), part["main"].to_list(), part["tg8"].to_list())]
        out.append(part.select(K).with_columns(i1098_lift_change=pl.Series(d, dtype=pl.Float64)))
    return done(data, pl.concat(out), ["i1098_lift_change"])
