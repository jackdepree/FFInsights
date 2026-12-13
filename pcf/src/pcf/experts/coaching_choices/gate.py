"""Step 1, the causal gate I752: when the play-caller changes, do the team's calls move to the
newcomer's card from his earlier job? (decision 0097, call 3)."""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.experts.coaching_choices import situation as S

c = pl.col
FIRST_EVENT = 2006
MIN_CALLS = {"pr": 400, "f4": 60}
COPIES = 19
MEASURES = ("readability", "aggressiveness")


def _key(pr: pl.DataFrame) -> pl.DataFrame:
    """Team-season: opening head coach (week 1's) and opening offensive coordinator."""
    return (
        pr.sort("season", "week")
        .group_by("team", "season", maintain_order=True)
        .agg(hc=c("hc").first(), oc=c("oc").first())
    )


def _by_person(pr, f4, y_pr=None, y_f4=None) -> dict[str, pl.DataFrame]:
    """Card inputs per (person, season) over both roles, and per (team, season)."""
    out = {}
    for name, d, y, k in (("pr", pr, y_pr, "pr"), ("f4", f4, y_f4, "f4")):
        roles = [S.profile(d, r, y) for r in ("hc", "oc")]
        out[name] = pl.concat(roles).filter(c("n") >= MIN_CALLS[k])
        out[name + "_team"] = S.profile(d, "team", y).filter(c("n") >= MIN_CALLS[k] // 2)
    return out


def _events(key: pl.DataFrame) -> pl.DataFrame:
    prev = key.with_columns(season=c("season") + 1)
    j = key.join(prev, on=["team", "season"], suffix="_prev").filter(c("season") >= FIRST_EVENT)
    hc = c("hc") != c("hc_prev")
    oc = c("oc").is_not_null() & c("oc_prev").is_not_null() & (c("oc") != c("oc_prev"))
    return j.with_columns(
        kind=pl.when(hc).then(pl.lit("hc")).when(oc).then(pl.lit("oc")),
        newcomer=pl.when(hc).then(c("hc")).when(oc).then(c("oc")),
    )


def _newcomer_card(events: pl.DataFrame, person: pl.DataFrame) -> pl.DataFrame:
    """The newcomer's call-weighted earlier seasons."""
    j = (
        events.filter(c("newcomer").is_not_null())
        .select("team", "season", "newcomer")
        .join(person, left_on="newcomer", right_on="unit", suffix="_past")
        .filter(c("season_past") < c("season"))
    )
    return j.group_by("team", "season").agg(
        oe=(c("oe") * c("n")).sum() / c("n").sum(),
        surprise=(c("surprise") * c("n")).sum() / c("n").sum(),
    )


def frame(pr, f4, y_pr=None, y_f4=None) -> pl.DataFrame:
    """Every team-season from 2006 with a last season: its profile now and before, the kind of
    change (null: none) and the newcomer's earlier card."""
    t = _by_person(pr, f4, y_pr, y_f4)
    now = (
        t["pr_team"]
        .select(team="unit", season="season", proe="oe", readability="surprise")
        .join(t["f4_team"].select(team="unit", season="season", goe="oe"), on=["team", "season"])
    )
    ev = _events(_key(pr))
    card = _newcomer_card(ev, t["pr"]).rename({"oe": "new_proe", "surprise": "new_readability"})
    goe = _newcomer_card(ev, t["f4"]).select("team", "season", new_goe="oe")
    out = (
        ev.join(now, on=["team", "season"])
        .join(now.with_columns(season=c("season") + 1), on=["team", "season"], suffix="_own")
        .join(card, on=["team", "season"], how="left")
        .join(goe, on=["team", "season"], how="left")
    )
    # aggressiveness: the mean of pass and go rates over expected, each in league sds
    for col, src in (("proe", "proe"), ("goe", "goe")):
        mu, sd = now[src].mean(), now[src].std()
        out = out.with_columns(
            [((c(x) - mu) / sd).alias(f"z{x}") for x in (col, col + "_own", "new_" + col)]
        )
    return out.with_columns(
        aggressiveness=(c("zproe") + c("zgoe")) / 2,
        aggressiveness_own=(c("zproe_own") + c("zgoe_own")) / 2,
        new_aggressiveness=(c("znew_proe") + c("znew_goe")) / 2,
    )


def _r(a, b):
    return float(np.corrcoef(a, b)[0, 1])


def _gap(now, own, new, idx=None):
    if idx is not None:
        now, own, new = now[idx], own[idx], new[idx]
    return _r(new, now) - _r(own, now)


def changed(f: pl.DataFrame, kind: str | None = None) -> pl.DataFrame:
    e = f.filter(c("kind").is_not_null() & c("new_readability").is_not_null()).drop_nulls(
        ["new_aggressiveness", "aggressiveness", "aggressiveness_own"]
    )
    return e if kind is None else e.filter(c("kind") == kind)


def read(e: pl.DataFrame, measure: str, rng, draws: int = 2000) -> dict:
    """The gap on a set of events, with its 90% interval (events resampled)."""
    now = e[measure].to_numpy()
    own = e[f"{measure}_own"].to_numpy()
    new = e[f"new_{measure}"].to_numpy()
    boot = [_gap(now, own, new, rng.integers(0, len(now), len(now))) for _ in range(draws)]
    lo, hi = np.percentile(boot, [5, 95])
    return {"n": len(now), "r_new": _r(new, now), "r_own": _r(own, now), "gap": _gap(now, own, new),
            "lo": float(lo), "hi": float(hi)}  # fmt: skip


def run(pr: pl.DataFrame, f4: pl.DataFrame, seed: int = 752) -> dict:
    rng = np.random.default_rng(seed)
    f = frame(pr, f4)
    ev = changed(f)
    out = {"frame": f, "events": ev, "all": {}, "hc": {}, "oc": {}}
    for m in MEASURES:
        out["all"][m] = read(ev, m, rng)
        for k in ("hc", "oc"):
            out[k][m] = read(changed(f, k), m, rng)
    # copies: readability from redrawn calls; aggressiveness from shuffled newcomer cards
    copies = {m: [] for m in MEASURES}
    for _ in range(COPIES):
        e = changed(frame(pr, f4, S.draw(pr, "hc", rng), None))
        copies["readability"].append(
            _gap(
                e["readability"].to_numpy(),
                e["readability_own"].to_numpy(),
                e["new_readability"].to_numpy(),
            )  # fmt: skip
        )
        season = ev["season"].to_numpy()
        new = ev["new_aggressiveness"].to_numpy().copy()
        for s in np.unique(season):
            i = np.flatnonzero(season == s)
            new[i] = new[rng.permutation(i)]
        copies["aggressiveness"].append(
            _gap(ev["aggressiveness"].to_numpy(), ev["aggressiveness_own"].to_numpy(), new)
        )
    for m in MEASURES:
        out["all"][m]["copies_max"] = max(copies[m])
    out["holds"] = all(
        out["all"][m]["lo"] > 0 and out["all"][m]["gap"] > out["all"][m]["copies_max"]
        for m in MEASURES
    )
    out["did"] = did(f, rng)
    return out


def did(f: pl.DataFrame, rng) -> dict:
    """Difference in differences: how much further a changed team's profile moves from last
    season than an unchanged team's (mean absolute change, in league sds)."""
    out = {}
    for m in MEASURES:
        d = f.drop_nulls([m, f"{m}_own"])
        x = d[m].to_numpy() - d[f"{m}_own"].to_numpy()
        x = np.abs(x) / d[m].std()
        k = d["kind"].fill_null("none").to_numpy()
        out[m] = {g: (float(x[k == g].mean()), int((k == g).sum())) for g in ("none", "oc", "hc")}
    return out
