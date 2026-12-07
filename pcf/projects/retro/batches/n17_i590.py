"""N17, I590: role groups as every trait's baseline (skill-over-expected). Odds and pass rules:
N17_bets.md.

From the pinned history (run 6ecfce2a): each player-season's rate centred within its season's
**fine role** (roles-archetypes run 696a3f0b, his main role that season; a player with no role row
keeps his position group) instead of its position group; means weighted by chances, as the build's
are. The same players and floors both ways. QB traits are out (QBs have no role). Movers' kept
share is `pcf.validation.owners.kept` (movers' repeat over stayers' repeat).

Reading: next season's position-centred rate, forecast walk-forward from the shipped shrunk rate,
against the role version (the shrunk rate over his role, and his role's level over his position's).

Run from pcf/: <venv python> projects/retro/batches/n17_i590.py
"""

# ruff: noqa: E501

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
sys.path.insert(0, str(Path(__file__).resolve().parent))
from n17_common import Out, data_dir, read_to_last, seasons_txt  # noqa: E402

from pcf.validation import owners as O  # noqa: E402
from pcf.validation import stabilize as st  # noqa: E402
from pcf.validation.compare import compare  # noqa: E402

c = pl.col
QB = ("qb_sack_rate", "qb_depth", "qb_ttt")
out = Out("n17_i590")
D = data_dir() / "outputs"
h = read_to_last(D / "skill-over-expected" / "6ecfce2ac8c341c5a505a71c0c9365fd" / "history.parquet").filter(~c("trait").is_in(QB))
roles = (
    read_to_last(D / "roles-archetypes" / "696a3f0b827f48549dfc9e3393655df1" / "history.parquet")
    .sort(["gsis_id", "season", "snaps", "role"], descending=[False, False, True, False])
    .unique(["gsis_id", "season"], keep="first", maintain_order=True)
    .select("gsis_id", "season", "role", "coarse")
)
h = h.join(roles, on=["gsis_id", "season"], how="left", maintain_order="left")
out(f"{h['trait'].n_unique()} traits, {h.height:,} player-season rows; a role for {100 * h['role'].is_not_null().mean():.1f}%")


def wmean(by) -> pl.Expr:
    return ((c("rate") * c("chances")).sum() / c("chances").sum()).over(by)


h = h.with_columns(mu_pos=wmean(["trait", "group", "season"]))
out(f"position means recomputed: largest difference from the stored ones {float((h['mu_pos'] - h['mu']).abs().max()):.2e}")
for kind in ("role", "coarse"):
    key = pl.coalesce(c(kind), c("group"))
    h = h.with_columns(key.alias(f"{kind}_key")).with_columns(wmean(["trait", f"{kind}_key", "season"]).alias(f"mu_{kind}"))
h = h.with_columns(x_pos=c("rate") - c("mu_pos"), x_role=c("rate") - c("mu_role"), x_coarse=c("rate") - c("mu_coarse"))
nxt = h.select("gsis_id", "trait", season=c("season") - 1, team_next="team", chances_next="chances", y="x_pos",
               x_pos_n="x_pos", x_role_n="x_role", x_coarse_n="x_coarse")  # fmt: skip
p = h.join(nxt, on=["gsis_id", "trait", "season"]).with_columns(pid="gsis_id", moved=c("team") != c("team_next"))

out("\n== kept share (movers' repeat over stayers'), position group -> fine role (coarse role)")
up = up_coarse = 0
rows = []
for trait in sorted(p["trait"].unique().to_list()):
    q = p.filter(c("trait") == trait)
    k = {v: O.kept(q, f"x_{v}") for v in ("pos", "role", "coarse")}
    up += k["role"]["share_kept"] > k["pos"]["share_kept"]
    up_coarse += k["coarse"]["share_kept"] > k["pos"]["share_kept"]
    rows.append({"trait": trait, **{f"{v}_{m}": k[v][m] for v in k for m in ("repeat", "stayers", "movers_r", "share_kept")}})
    out(f"  {trait:16s} movers {k['pos']['movers']:4d} of {k['pos']['pairs']:4d}: kept {100 * k['pos']['share_kept']:4.0f}% -> {100 * k['role']['share_kept']:4.0f}% ({100 * k['coarse']['share_kept']:.0f}%); "
        f"repeat {k['pos']['repeat']:.2f} -> {k['role']['repeat']:.2f} ({k['coarse']['repeat']:.2f})")  # fmt: skip
t = pl.DataFrame(rows)
t.write_csv(Path(__file__).resolve().parent / "n17_i590_traits.csv")
change = 100 * (t["role_share_kept"] - t["pos_share_kept"])
out(f"  kept share rises for {up} of {t.height} (coarse {up_coarse}); middle change {float(change.median()):+.0f} points, mean {float(change.mean()):+.0f}")

out("\n== reading: next season's rate, role forecast against position forecast (walk-forward weights, players resampled)")
for trait in sorted(p["trait"].unique().to_list()):
    q = p.filter(c("trait") == trait).sort("season", "gsis_id")
    s, y, w = q["season"].to_numpy(), q["y"].to_numpy(), q["chances_next"].to_numpy().astype(float)
    rel = q["reliability"].to_numpy()
    X = {"pos": (rel * q["x_pos"].to_numpy())[:, None],
         "role": np.column_stack([rel * q["x_role"].to_numpy(), (q["mu_role"] - q["mu_pos"]).to_numpy()])}  # fmt: skip
    fc = {k: np.full(q.height, np.nan) for k in X}
    for season in np.unique(s):
        tr, te = s < season, s == season
        if tr.sum() < 100:
            continue
        for k, x in X.items():
            fc[k][te] = x[te] @ st.wls(x[tr], y[tr], w[tr])
    m = np.isfinite(fc["pos"]) & np.isfinite(fc["role"])
    base = pl.DataFrame({"row": np.flatnonzero(m), "pid": q["gsis_id"].to_numpy()[m].astype(str), "season": s[m], "loss": w[m] / w[m].mean() * (y[m] - fc["pos"][m]) ** 2})
    new = base.with_columns(loss=pl.Series(w[m] / w[m].mean() * (y[m] - fc["role"][m]) ** 2))
    comp = compare(new, base, ["row"], block="pid")
    bl = base["loss"].mean()
    by = new.join(base.select("row", b="loss"), on="row").group_by("season").agg(g=100 * (1 - c("loss").sum() / c("b").sum()))
    by = dict(zip(by["season"].to_list(), by["g"].to_list(), strict=True))
    out(f"  {trait:16s} {-100 * comp.diff / bl:+.2f}% (90% {-100 * comp.hi / bl:+.2f} to {-100 * comp.lo / bl:+.2f}), {comp.verdict}; by season {seasons_txt({k: round(v, 1) for k, v in by.items()})}")
    out.season(f"I590 forecast|{trait}", by)
out.save()
