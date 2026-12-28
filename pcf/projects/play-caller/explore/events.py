"""play-caller exploration: the event study on mid-season head-coach and coordinator changes.

For a change, each unit's calls before and after it (z against the season's league); the
prediction is the difference of the two men's histories elsewhere. A placebo cuts unchanged
team-seasons at the same game numbers, so the usual within-season drift is netted out. A planted
shift checks the slope and the excess movement are recovered."""

from __future__ import annotations

import re
from datetime import date

import numpy as np
import polars as pl

import common as K

c = pl.col
MIN_GAMES = 3

# In-season coordinator changes dated from the strings in the staff table (no other source).
DATED = {
    ("oc", "ARI", 2018): ("date", date(2018, 10, 19)),
    ("oc", "BAL", 2006): ("date", date(2006, 10, 17)),
    ("oc", "BAL", 2012): ("date", date(2012, 12, 10)),
    ("oc", "BAL", 2016): ("date", date(2016, 10, 10)),
    ("oc", "BUF", 2023): ("week", 10),
    ("oc", "CHI", 2024): ("date", date(2024, 11, 10)),
    ("oc", "CIN", 2017): ("date", date(2017, 9, 15)),
    ("oc", "CLE", 2006): ("week", 7),
    ("oc", "DEN", 2017): ("date", date(2017, 11, 20)),
    ("oc", "LV", 2023): ("date", date(2023, 10, 31)),
    ("oc", "NYG", 2021): ("week", 11),
    ("oc", "TEN", 2012): ("date", date(2012, 11, 26)),
    ("dc", "CHI", 2023): ("date", date(2023, 9, 20)),
    ("dc", "LAC", 2008): ("date", date(2008, 10, 28)),
    ("dc", "LV", 2017): ("date", date(2017, 11, 21)),
    ("dc", "NO", 2015): ("week", 10),
}


def new_coordinator(text: str | None) -> str | None:
    """The second name in the staff string ("X (fired ...); Y (interim)")."""
    if not text:
        return None
    parts = [x for x in re.split(r";|\band\b", text) if x.strip()]
    if len(parts) < 2:
        return None
    return K.CD.person(parts[1])


def stretches(games: pl.DataFrame, raw: pl.DataFrame):
    """Each event: (team, season, kind, old, new, game ids before, game ids after)."""
    out = []
    for (team, season), g in games.sort("week").group_by(["team", "season"], maintain_order=True):
        hcs = g["hc"].to_list()
        if len(set(hcs)) > 1:
            i = next(i for i, x in enumerate(hcs) if x != hcs[0])
            out.append({"team": team, "season": season, "kind": "hc", "old": hcs[0],
                        "new": hcs[i], "k": i, "ids": g["game_id"].to_list()})  # fmt: skip
    for (kind, team, season), (how, val) in DATED.items():
        g = games.filter((c("team") == team) & (c("season") == season)).sort("week")
        if how == "week":
            k = (g["week"] <= val).sum()
        else:
            k = (g["date"].cast(pl.String).str.to_date() <= val).sum()
        row = raw.filter((c("team") == team) & (c("season") == season)).row(0, named=True)
        old = K.CD.person(row[f"{kind}_open"])
        new = new_coordinator(row[kind]) or K.CD.person(row[f"{kind}_final"])
        out.append({"team": team, "season": season, "kind": kind, "old": old,
                    "new": None if new == old else new, "k": int(k),
                    "ids": g["game_id"].to_list()})  # fmt: skip
    return [e for e in out if e["k"] >= MIN_GAMES and len(e["ids"]) - e["k"] >= MIN_GAMES]


def split_of(events: list[dict]) -> pl.DataFrame:
    rows = []
    for e in events:
        for i, gid in enumerate(e["ids"]):
            rows.append((e["team"], e["season"], gid, int(i >= e["k"]) + 1))
    return pl.DataFrame(
        rows,
        schema={"team": pl.String, "season": pl.Int32, "game_id": pl.String, "stretch": pl.Int32},
        orient="row",
    )


def deltas(p, unit, evs, scale):
    """Per event: z after minus z before, per measure."""
    split = split_of(evs)
    v = K.standardise(
        K.unit_values(p.join(split.select("season").unique(), on="season"), unit, split), scale
    )
    w = K.wide(v.filter(c("stretch") > 0), unit, ["team", "season", "stretch"])
    look = {(r["team"], r["season"], r["stretch"]): r for r in w.to_dicts()}
    out = []
    for e in evs:
        a = look.get((e["team"], e["season"], 1))
        b = look.get((e["team"], e["season"], 2))
        if a is None or b is None:
            out.append(np.full(len(K.MEASURES[unit]), np.nan))
            continue
        out.append(np.array([np.nan if a[m] is None or b[m] is None else b[m] - a[m]
                             for m in K.MEASURES[unit]]))  # fmt: skip
    return np.array(out)


def placebo(games, evs, rng, raw_changed: set, n=600):
    """Unchanged team-seasons cut at the same game numbers as the events."""
    pool = [
        ((t, s), g.sort("week")["game_id"].to_list(), g["hc"].n_unique())
        for (t, s), g in games.group_by(["team", "season"])
    ]
    pool = [x for x in pool if x[2] == 1 and x[0] not in raw_changed]
    pool.sort()
    ks = [e["k"] for e in evs]
    out = []
    for i in rng.choice(len(pool), min(n, len(pool)), replace=False):
        (t, s), ids, _ = pool[i]
        k = int(rng.choice(ks))
        if MIN_GAMES <= k <= len(ids) - MIN_GAMES:
            out.append({"team": t, "season": s, "k": k, "ids": ids, "old": None, "new": None})
    return out


def sq(d):
    """Mean squared move per event, over its measures."""
    return np.array([np.nanmean(x**2) if (~np.isnan(x)).any() else np.nan for x in d])


def excess(ev, pb, rng, draws=2000):
    ev, pb = ev[~np.isnan(ev)], pb[~np.isnan(pb)]
    bs = [rng.choice(ev, len(ev)).mean() - rng.choice(pb, len(pb)).mean() for _ in range(draws)]
    return ev.mean() - pb.mean(), np.percentile(bs, [5, 95]), ev.mean() / pb.mean()


def slope(D, H, rng, draws=2000):
    """Δ on the histories' difference through the origin, pooled, events resampled."""
    def fit(idx):
        x, y = H[idx].ravel(), D[idx].ravel()
        ok = ~(np.isnan(x) | np.isnan(y))
        return float(x[ok] @ y[ok] / max(x[ok] @ x[ok], 1e-9))

    n = len(D)
    bs = [fit(rng.integers(0, n, n)) for _ in range(draws)]
    return fit(np.arange(n)), np.percentile(bs, [5, 95])


def history_gap(e, unit, hist, kind):
    """h(new man) - h(old man) for the unit; a man with no history elsewhere counts as league
    average (0); NaN when neither has any."""
    other_old = other_new = None
    old, new = e["old"], e["new"]
    ho, no = hist[unit].get(old, e["team"], other_old) if old else (None, None)
    hn, nn = hist[unit].get(new, e["team"], other_new) if new else (None, None)
    k = len(K.MEASURES[unit])
    ho = np.full(k, np.nan) if ho is None else ho
    hn = np.full(k, np.nan) if hn is None else hn
    both_missing = np.isnan(ho) & np.isnan(hn)
    out = np.nan_to_num(hn) - np.nan_to_num(ho)
    out[both_missing] = np.nan
    return out


def run(p, st, scale, hist, rel, rng):
    games = K.game_dates(p).with_columns(c("season").cast(pl.Int64))
    raw = pl.read_parquet(K.DATA / "coordinators" / "coordinators.parquet")
    games_int = games.with_columns(c("season").cast(pl.Int32))
    evs = stretches(games_int, raw.with_columns(c("season").cast(pl.Int64)))
    changed = {(r["team"], r["season"]) for r in raw.to_dicts()
               if r["hc_changed"] or r["oc_changed"] or r["dc_changed"]}  # fmt: skip
    print("\n=== EVENT STUDY (mid-season changes; placebo = unchanged seasons cut alike) ===")
    lb = K.labels()
    by_kind = {k: [e for e in evs if e["kind"] == k] for k in ("hc", "oc", "dc")}
    for k, v in by_kind.items():
        print(f"{k} changes with {MIN_GAMES}+ games each side: {len(v)}")
    for kind, units in (("hc", ("off", "def")), ("oc", ("off", "def")), ("dc", ("def", "off"))):
        es = by_kind[kind]
        pb = placebo(games_int, es, np.random.default_rng(11), changed)
        for u in units:
            D = deltas(p, u, es, scale[u])
            Dp = deltas(p, u, pb, scale[u])
            ex, ci, ratio = excess(sq(D), sq(Dp), rng)
            note = ""
            if (kind, u) in (("hc", "off"), ("hc", "def"), ("oc", "off"), ("dc", "def")):
                H = np.array([history_gap(e, u, hist, kind) for e in es])
                b, bci = slope(D, H, rng)
                have = int((~np.isnan(H)).any(1).sum())
                note = (f"; slope on the histories' gap {b:+.2f} ({bci[0]:+.2f} to {bci[1]:+.2f}), "
                        f"{have} events with a history")  # fmt: skip
            print(f"{kind} change, {u} calls: mean squared move {np.nanmean(sq(D)):.2f} z² against "
                  f"placebo {np.nanmean(sq(Dp)):.2f}; excess {ex:+.2f} ({ci[0]:+.2f} to "
                  f"{ci[1]:+.2f}), {ratio:.2f}x{note}")
        if kind == "hc":
            for side in ("off", "def"):
                sub = [e for e in es if lb.get(e["old"]) == side]
                if len(sub) < 3:
                    print(f"  fired head coach labelled {side}: {len(sub)} events, too few")
                    continue
                for u in ("off", "def"):
                    D = deltas(p, u, sub, scale[u])
                    ex, ci, ratio = excess(sq(D), sq(deltas(p, u, pb, scale[u])), rng)
                    print(f"  fired head coach labelled {side} ({len(sub)}): {u} excess "
                          f"{ex:+.2f} ({ci[0]:+.2f} to {ci[1]:+.2f})")

    # planted effect: shift the after-stretch of placebo cuts by a fake man's history
    print("-- planted check (fake shift added to placebo cuts)")
    for u in ("off",):
        pb = placebo(games_int, by_kind["hc"], np.random.default_rng(12), changed)[: len(by_kind["hc"])]
        base = deltas(p, u, pb, scale[u])
        rows = hist[u].rows
        for s in (0.0, 1.0, 2.0):
            got_b, got_x, got_bs = [], [], []
            for _ in range(20):
                men = [rows[i]["coord"] or rows[i]["hc"] for i in rng.integers(0, len(rows), len(pb))]
                H = np.array([hist[u].get(m, "-")[0] for m in men])
                D = base + s * np.nan_to_num(H)
                b, bci = slope(D, H, rng, 200)
                got_b.append(b)
                got_bs.append(bci[0] > 0)
            print(f"   strength {s:.0f}: slope recovered {np.mean(got_b):+.2f}, interval above zero "
                  f"in {np.mean(got_bs):.0%} of 20 draws ({len(pb)} events, the number we have)")
