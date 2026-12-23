"""H297: a QB who has done better under this head coach than he and the coach do apart lifts his receivers.

From earlier seasons' targeted throws: a ridge of yards a target on receiver, QB, head coach and QB-coach pair.
The column is the pair's own effect for this week's starter and coach, and only where the two can be told apart:
the QB has earlier throws under another coach and the coach with another QB. Everyone else is 0 (a QB who has
had one coach can't be tested: Purdy and Shanahan among them). The number is the team's.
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


DIRECTION = {"h297_fit": 1}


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


def columns(data):
    t = throws(data)
    rows = data["rows"].select(*K, "season", "team")
    rows = rows.join(data["pregame"].select("game_id", "team", "qb_id", "coach"), on=["game_id", "team"], how="left")
    out = []
    for s in sorted(rows["season"].unique().to_list()):
        past = t.filter(c("season") < s)
        part = rows.filter(c("season") == s)
        d = [0.0] * part.height
        if past.height:
            coaches = dict(past.group_by("qb").agg(k=c("coach").n_unique()).iter_rows())
            qbs = dict(past.group_by("coach").agg(k=c("qb").n_unique()).iter_rows())
            ok = [coaches[q] > 1 and qbs[h] > 1 for q, h in zip(past["qb"].to_list(), past["coach"].to_list())]
            past = past.with_columns(pair=pl.when(pl.Series(ok)).then(c("qb") + "|" + c("coach")).otherwise(pl.lit("~none")))
            eff = effects(past, ["rec", "qb", "coach", "pair"])[0]["pair"]
            eff.pop("~none", None)
            d = [float(eff.get(f"{q}|{h}", 0.0)) for q, h in zip(part["qb_id"].to_list(), part["coach"].to_list())]
        out.append(part.select(K).with_columns(h297_fit=pl.Series(d, dtype=pl.Float64)))
    return done(data, pl.concat(out), ["h297_fit"])
