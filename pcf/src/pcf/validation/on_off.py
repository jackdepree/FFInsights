# ruff: noqa: E501
"""The test kit's play-level card, `kind: on_off` (see `kit.py`): the same man in the same game, with
him off the field against with him on, labelled men minus the others, situation held, error by game.

Only plays between his first and last of the game count, and only games where he sat `off_share` of
them, so an injury exit doesn't. Each man-game is demeaned and kept as running sums
(`projects/shifts/rebuild.py`'s method), so a new label costs a few sums: the planted check and the
shuffled copies are cheap. A shuffled or random label is a random set of men with about as many
man-games in each group; a man keeps it in every season.

The saved tables it reads: `plays` (one row per play: the outcomes, the held columns, the players on
the field) and `men` (one row per man and season: his group and label columns from earlier seasons,
with `from_season`)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import polars as pl

c = pl.col
FIRST_SEASON = 2016  # participation
HOLDS = {
    "situation": ["xpass", "xpass2", "down2", "down3", "down4", "togo", "third_long", "score", "clock", "field"],
    "offense": ["p11", "p12", "p2", "p10"],
    "package": ["l1", "l2", "l3", "l5", "l6", "b2", "b3", "b4", "b6", "b7"],
}  # fmt: skip
PLANT_SEED, COPY_SEED = 10_000, 500


def check(card: dict, need) -> dict:
    card.setdefault("filter", "all")
    card.setdefault("hold", ["situation", "offense"])
    card.setdefault("skip_first", False)
    card.setdefault("off_share", [0.10, 0.60])
    need(card["side"] in ("o", "d"), "side is o or d")
    need(card["filter"] in ("all", "pass", "run"), "filter is all, pass or run")
    need(bool(card["groups"]), "no groups")
    need({"column", "top"} <= set(card["label"]), "label needs a column and a top")
    need(all(h in HOLDS for h in card["hold"]), f"hold takes {sorted(HOLDS)}")
    need(min(card["seasons"]["test"]) >= FIRST_SEASON, f"no player lists before {FIRST_SEASON}")
    need(card["odds"]["middle"] != 0, "odds.middle gives the claim's direction: it can't be 0")
    return card


def labelled(men: pl.DataFrame, card: dict, need) -> pl.DataFrame:
    """season, gsis_id, grp, s: the top `n` of each season and group by the label's column."""
    lab = card["label"]
    need(lab["column"] in men.columns, f"no label column {lab['column']}")
    need(
        men.filter(c("from_season") >= c("season")).height == 0,
        "a label is not from earlier seasons",
    )
    men = men.filter(c("group").is_in(card["groups"]))
    rank = c(lab["column"]).rank("ordinal", descending=True).over("season", "group")
    have = men.sort("season", "gsis_id").with_columns(
        s=(rank <= lab["top"]).fill_null(False).cast(pl.Float64)
    )
    got = have.group_by("season").agg(n=c("s").sum())
    empty = sorted(got.filter(c("n") == 0)["season"].to_list())
    return have.select("season", "gsis_id", "s", grp="group"), empty


@dataclass
class Data:
    """Per man-game: the label and the running sums of (off field, held columns, outcome)."""

    game: np.ndarray
    man: np.ndarray
    grp: np.ndarray
    season: np.ndarray
    s: np.ndarray
    tt: np.ndarray
    th: np.ndarray
    ty: np.ndarray
    hh: np.ndarray  # man-games x k x k
    hy: np.ndarray  # man-games x k
    groups: int = 1
    rows: int = 0
    ids: tuple = ()  # gsis_id of each `man` number


def build(card: dict, root: Path, seasons: list[int], need, per_man=None) -> Data:
    """`per_man(pid, play rows)` gives an outcome that depends on the man (his teammates' sacks, say),
    in place of the plays table's column; `rows` are positions in the plays sorted as below."""
    from pcf.validation.kit import _read

    plays = _read(root, card["plays"]).filter(c("season").is_in(seasons))
    men, empty = labelled(_read(root, card["men"]).filter(c("season").is_in(seasons)), card, need)
    need(not empty, f"the label has nobody in {empty}; start later")
    if card.get("keep"):  # only these men, labelled or not
        all_men = _read(root, card["men"])
        need(card["keep"] in all_men.columns, f"no column {card['keep']}")
        men = men.join(
            all_men.filter(c(card["keep"]) == 1).select("season", "gsis_id"),
            on=["season", "gsis_id"],
            how="semi",
        )
    side = card["side"]
    team, players = (
        ("defteam", "defense_players") if side == "d" else ("posteam", "offense_players")
    )
    y, hold = card["outcome"], [x for h in card["hold"] for x in HOLDS[h]]
    need(y in plays.columns, f"no outcome {y}")
    plays = plays.filter(c(players).str.len_chars() > 0).sort("season", "game_id", team, "play_id")
    keep = ~(plays[y].is_null() | plays[y].is_nan()).to_numpy()
    if card["filter"] == "pass":
        keep &= plays["dropback"].to_numpy() == 1
    if card["filter"] == "run":
        keep &= plays["rush"].to_numpy() == 1
    H = plays.select([c(x).cast(pl.Float64).fill_null(0) for x in hold]).to_numpy()
    Y = plays[y].cast(pl.Float64).to_numpy()
    on = [frozenset(x.split(";")) for x in plays[players].to_list()]
    who = {(s, p): (lab, g) for s, p, lab, g in men.iter_rows()}
    man_id: dict[str, int] = {}
    grp_id = {g: i for i, g in enumerate(card["groups"])}
    lo, hi = card["off_share"]
    keys = plays.select("season", "game_id", team).with_row_index("i")
    blocks = keys.group_by("season", "game_id", team, maintain_order=True).agg(
        a=c("i").min(), n=pl.len()
    )
    games: dict[str, int] = {}
    meta, sums, rows = [], [], 0
    for season, game_id, _, a, n in blocks.iter_rows():
        here = on[a : a + n]
        g = games.setdefault(game_id, len(games))
        for p in sorted(set().union(*here)):
            if (season, p) not in who:
                continue
            t = np.fromiter((p not in x for x in here), float, n)
            played = np.flatnonzero(t == 0)
            first, last = played[0], played[-1] + 1
            t = t[first:last]
            if not lo <= t.mean() <= hi:
                continue
            sel = keep[a + first : a + last]
            if card["skip_first"]:
                sel = sel & ~((t == 1) & (np.r_[0, t[:-1]] == 0))
            if sel.sum() < 2:
                continue
            ix = a + first + np.flatnonzero(sel)
            Z = np.column_stack([t[sel], H[ix], Y[ix] if per_man is None else per_man(p, ix)])
            Z -= Z.mean(0)
            S = Z.T @ Z
            label, group = who[season, p]
            meta.append((g, man_id.setdefault(p, len(man_id)), grp_id[group], season, label))
            sums.append(
                (S[0, 0], S[0, 1:-1].copy(), S[0, -1], S[1:-1, -1].copy(), S[1:-1, 1:-1].copy())
            )
            rows += len(ix)
    need(bool(meta), "no man-games")
    game, man, grp, season, s = (np.array(x) for x in zip(*meta, strict=True))
    tt, th, ty, hy, hh = (np.array([x[j] for x in sums]) for j in range(5))
    need(0 < s.sum() < len(s), "the label splits nothing: every man-game or none is labelled")
    return Data(
        game,
        man,
        grp,
        season,
        s.astype(float),
        tt,
        th,
        ty,
        hh,
        hy,
        len(card["groups"]),
        rows,
        tuple(man_id),
    )


def fit(
    d: Data, s: np.ndarray, ty=None, hy=None, only: np.ndarray | None = None, infl: bool = False
) -> dict:
    """Least squares within man-game of the outcome on off-field x label, off-field x group (each
    group its own gap for unlabelled men) and the held columns. `gain` is the labelled men's extra
    gap over their own group's. The error is clustered by game and by man together: the label
    belongs to men, who recur across games."""
    ty = d.ty if ty is None else ty
    hy = d.hy if hy is None else hy
    m = slice(None) if only is None else only
    s, tt, th, ty, hy, hh = s[m], d.tt[m], d.th[m], ty[m], hy[m], d.hh[m]
    game, man, grp = d.game[m], d.man[m], d.grp[m]
    G, k = d.groups, th.shape[1]
    E = np.zeros((len(s), G))
    E[np.arange(len(s)), grp] = 1.0
    p = 1 + G + k
    A = np.zeros((p, p))
    A[0, 0] = (s * tt).sum()
    A[0, 1 : 1 + G] = A[1 : 1 + G, 0] = (s * tt) @ E
    A[1 : 1 + G, 1 : 1 + G] = np.diag(tt @ E)
    A[0, 1 + G :] = A[1 + G :, 0] = s @ th
    A[1 : 1 + G, 1 + G :] = E.T @ th
    A[1 + G :, 1 : 1 + G] = A[1 : 1 + G, 1 + G :].T
    A[1 + G :, 1 + G :] = hh.sum(0)
    rhs = np.r_[(s * ty).sum(), ty @ E, hy.sum(0)]
    inv = np.linalg.pinv(A)
    b = inv @ rhs
    w, bh = inv[0], b[1 + G :]
    wh = w[1 + G :]
    at = s * w[0] + E @ w[1 : 1 + G]  # this man-game's weight on its own off-field column
    vt = s * b[0] + E @ b[1 : 1 + G]  # and its fitted gap
    u = (
        at * (ty - tt * vt - th @ bh)
        + hy @ wh
        - vt * (th @ wh)
        - np.einsum("i,nij,j->n", wh, hh, bh)
    )
    by_game = np.bincount(game, u)
    by_man = np.bincount(man, u)
    var = (by_game**2).sum() + (by_man**2).sum() - (u**2).sum()  # two-way clusters
    var = max(var, (by_game**2).sum())
    e, se = float(b[0]), float(np.sqrt(var))
    share = (s * tt) @ E / (s * tt).sum()
    other = float(share @ b[1 : 1 + G])
    out = {"gain": e, "lo": e - 1.645 * se, "hi": e + 1.645 * se, "own": e + other, "other": other}
    if infl:  # for a contrast of two fits on the same man-games (game and man numbers are shared)
        out["infl"] = (game, man, u)
    return out


def draw(d: Data, seed: int) -> np.ndarray:
    """Random men labelled, about as many man-games in each group as the real label; a man keeps it."""
    rng = np.random.default_rng(seed)
    out = np.zeros(len(d.s))
    for g in np.unique(d.grp):
        m = d.grp == g
        men, inv, n = np.unique(d.man[m], return_inverse=True, return_counts=True)
        order = rng.permutation(len(men))
        take = order[: int(np.searchsorted(np.cumsum(n[order]), d.s[m].sum())) + 1]
        out[m] = np.isin(inv, take)
    return out


def _judge(d: Data, s: np.ndarray, card: dict, seed: int, ty=None, hy=None) -> dict:
    sign, rule = np.sign(card["odds"]["middle"]), card["pass"]
    r = fit(d, s, ty, hy)
    copies = [fit(d, draw(d, seed + i), ty, hy)["gain"] for i in range(rule["copies"])]
    r["beaten"] = int(sum(sign * r["gain"] > sign * x for x in copies))
    r["best_copy"] = float(sign * max(sign * x for x in copies))
    past = r["lo"] > 0 if sign > 0 else r["hi"] < 0
    r["passed"] = bool(past and r["beaten"] >= rule["beat"])
    return r


def judge(d: Data, card: dict) -> dict:
    r = _judge(d, d.s, card, COPY_SEED)
    r["by_season"] = {
        str(y): fit(d, d.s, only=d.season == y)["gain"] for y in np.unique(d.season).tolist()
    }
    return r


def power(d: Data, card: dict, plants: int) -> float:
    """How often the pass rule finds a gap of the card's size planted through a shuffled label."""
    size = np.sign(card["odds"]["middle"]) * card["effect"]
    found = 0
    for i in range(plants):
        s = draw(d, PLANT_SEED + i)
        ty = d.ty + size * s * d.tt
        hy = d.hy + size * s[:, None] * d.th
        found += _judge(d, s, card, 20_000 + 100 * i, ty, hy)["passed"]
    return found / plants
