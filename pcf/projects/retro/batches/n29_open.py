# ruff: noqa: E501
"""N29: H312 (some receivers get open on their own, others are schemed open). The two scores are frozen in
n29_measures.py; names are read once, here, after both are computed. Rules: N29_bets.md. Writes n29_open.txt."""

from __future__ import annotations

import numpy as np
from n29_common import (  # fmt: skip
    LAST,
    SEED,
    Out,
    boot,
    c,
    coaches,
    corr,
    names,
    pbp,
    pl,
    r_txt,
    roster,
    throws,
)
from n29_measures import own_scores, scheme_scores

out = Out("n29_open")
rng = np.random.default_rng(SEED)

sch, own = scheme_scores(), own_scores()

# each receiver-season's main team, targets and yards per target
t = throws(pbp(2016)).filter(c("receiver_player_id").is_not_null())
m = t.group_by("season", gsis_id="receiver_player_id", team="posteam").agg(
    t=pl.len(), y=c("receiving_yards").fill_null(0).sum()
)
per = (
    m.sort(["t", "team"], descending=[True, False])
    .group_by("season", "gsis_id", maintain_order=True)
    .agg(team=c("team").first(), t=c("t").sum(), y=c("y").sum())
)
per = per.join(
    coaches().select("team", "season", "caller"), on=["team", "season"], how="left"
).with_columns(ypt=c("y") / c("t"))
nxt = per.select(
    "gsis_id", season=c("season") - 1, team2="team", caller2="caller", t2="t", ypt2="ypt"
)

# ---- (a) both scores repeat
out("== (a) repeat, season to season")
for label, frame, col in (
    ("scheme score (2022-24)", sch, "scheme"),
    ("own score (2017-24)", own, "own"),
    ("designed share, raw", sch, "share"),
):
    p = frame.join(
        frame.select("gsis_id", season=c("season") - 1, v2=col), on=["gsis_id", "season"]
    )
    p = (
        p.join(per.select("gsis_id", "season", "team"), on=["gsis_id", "season"])
        .join(nxt, on=["gsis_id", "season"])
        .sort("season", "gsis_id")
    )
    for who, q in (("all", p), ("changed team", p.filter(c("team") != c("team2")))):
        out(
            f"  {label}, {who}: {r_txt(q[col].to_numpy(), q['v2'].to_numpy(), q['gsis_id'].to_numpy())}"
        )
both = sch.join(own.select("gsis_id", "season", "own"), on=["gsis_id", "season"])
out(
    f"  the two scores against each other, same season: r {corr(both['scheme'], both['own']):+.3f} (n={both.height}); sd scheme {sch['scheme'].std():.3f} of targets, own {own['own'].std():.3f} yards"
)

# ---- (b) the names, read once
NAMES = {
    "schemed": ["Deebo Samuel", "Rashee Rice", "Luther Burden"],
    "own-open": ["Justin Jefferson", "Amon-Ra St. Brown"],
}
nm = names(roster())
ids = {v: k for k, v in nm.items()}
out("\n== (b) the CEO's names, read once after the scores were frozen")
means: dict = {}
for group, who in NAMES.items():
    for name in who:
        key = ids.get(name) or next(
            (k for k, v in nm.items() if v and v.replace(" Sr.", "").replace(" Jr.", "") == name),
            None,
        )
        rows = sch.filter(c("gsis_id") == key).sort("season") if key else sch.head(0)
        o = dict(own.filter(c("gsis_id") == key).select("season", "own").iter_rows()) if key else {}
        if rows.height == 0:
            out(f"  {group:8s} {name}: no season with 40+ charted targets by {LAST}: not readable")
            continue
        means[(group, name)] = float(rows["scheme"].mean())
        parts = "; ".join(
            f"{s}: scheme {v:+.3f} ({sh:.0%} designed), own {o.get(s, float('nan')):+.2f}"
            for s, v, sh in rows.select("season", "scheme", "share").iter_rows()
        )
        rank = [
            float((sch.filter(c("season") == s)["scheme"] < v).mean())
            for s, v in rows.select("season", "scheme").iter_rows()
        ]
        out(
            f"  {group:8s} {name}: mean scheme {means[(group, name)]:+.3f} (above {np.mean(rank):.0%} of receivers that season). {parts}"
        )
lo_s = min(v for (g, _), v in means.items() if g == "schemed")
hi_o = max(v for (g, _), v in means.items() if g == "own-open")
out(
    f"  lowest schemed {lo_s:+.3f} against highest own-open {hi_o:+.3f}: every schemed name above every own-open name: {lo_s > hi_o}"
)

# ---- (c) team or caller changes: do the schemed lose more?
p = sch.select("gsis_id", "season", "scheme", "pos").join(
    per.select("gsis_id", "season", "team", "caller", "t", "ypt"), on=["gsis_id", "season"]
)
p = p.join(nxt, on=["gsis_id", "season"]).filter(c("t2") >= 30).sort("season", "gsis_id")
p = p.with_columns(top=c("scheme") >= c("scheme").quantile(2 / 3).over("season"), d=c("ypt2") - c("ypt"),
                   changed=(c("team") != c("team2")) | (c("caller") != c("caller2")))  # fmt: skip
ch = p.filter(c("changed"))
top, dd, who = ch["top"].to_numpy(), ch["d"].to_numpy(), ch["gsis_id"].to_numpy()


def extra(i, y=dd, flag=top) -> float:
    """Yards a target the top third loses beyond the rest (positive: they lose more)."""
    f, v = flag[i], y[i]
    return float(v[~f].mean() - v[f].mean())


everyone = np.arange(len(dd))
out(
    f"\n== (c) receivers whose team or caller changed (outcome seasons 2023-24): n={ch.height}, top third on scheme score {int(top.sum())}"
)
lo, hi = boot(extra, who)
out(
    f"  extra loss of the top third: {extra(everyone):+.3f} yards a target (90% {lo:+.3f} to {hi:+.3f}); change top {dd[top].mean():+.3f}, rest {dd[~top].mean():+.3f}"
)
st = p.filter(~c("changed"))
a, b = st["top"].to_numpy(), st["d"].to_numpy()
out(
    f"  beside: unchanged receivers, extra loss {float(b[~a].mean() - b[a].mean()):+.3f} (n={st.height})"
)

# planted: a fake loss of 0.5 yards a target on schemed movers, over relabelled (nothing real left) copies
for size in (0.0, 0.5):
    found, est = 0, []
    for _ in range(200):
        f = rng.permutation(top)
        y = dd - size * f
        e = lambda i, y=y, f=f: extra(i, y, f)  # noqa: E731
        lo_c, _ = boot(e, who, draws=300)
        found += lo_c > 0
        est.append(e(everyone))
    out(
        f"  planted loss {size}: mean estimate {np.mean(est):+.3f}, interval above zero {found} of 200"
    )
out(f"  planted 0.5 on the real labels: {extra(everyone, dd - 0.5 * top):+.3f}")
out.save()
