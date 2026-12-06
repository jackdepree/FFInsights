# ruff: noqa: E501
"""Round 2, next game: I340 (backs' ranges by usage tier), I342 (rookies' level from draft capital), I341 (the line on the yardstick).
Run from pcf/:  python -W ignore projects/player-opportunity/build2/nextgame.py > projects/player-opportunity/build2/nextgame.txt"""
import json
import numpy as np
import polars as pl
from pcf.baselines.crude import yardstick as Y
from pcf.composites.player_opportunity import build as B, frame as F, model as M
from pcf.config import get_config

c = pl.col
SEED = get_config().seed
TEST = B.TEST
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731


def walk_preds(d, picks, team):
    parts = []
    for tgt in ("targets", "carries"):
        a = B.rung_preds(d, 1, picks[tgt], list(range(2017, 2025)), 2016, team=team)
        b = B.rung_preds(d, 1, picks[tgt], [2016], 2014, team=team)
        parts.append(pl.concat([b, a]).select(*B.KEYS, f"{tgt}_pred"))
    return parts[0].join(parts[1], on=B.KEYS).with_columns(opps_pred=c("targets_pred") + c("carries_pred"))


def main():
    d = pl.read_parquet(F.cache_dir() / "rows_hat.parquet")
    picks = json.loads((F.cache_dir() / "picks.json").read_text())["rung1"]["2019"]
    pred = walk_preds(d, picks, "_sat")
    y = d.select(*B.KEYS, "season", "pos", "played", "targets", "carries", "opps", "team_season", "years_exp", "gw", p_use=c("p_snap").fill_null(c("p_si")), tgt_line="spread", tot="total_line")
    j = pred.join(y, on=B.KEYS)
    # ------------------------------------------------------------------ I340
    print("== I340: backs' ranges by usage tier (the shipped rung 2 Saturday forecast x the chance of a snap; randomized coverage of the 80% range)")
    for t in ("carries", "opps"):
        for scheme in ("position", "tier"):
            rows_out = []
            for s in TEST:
                tr = j.filter((c("season") < s) & (c("season") >= 2016) & (c("pos") == "RB") & c("played"))
                te = j.filter((c("season") == s) & (c("pos") == "RB"))
                if scheme == "tier":
                    cut = np.quantile(tr[f"{t}_pred"].to_numpy(), [1 / 3, 2 / 3])
                    tier = lambda e: np.digitize(e[f"{t}_pred"].to_numpy(), cut)  # noqa: E731
                    phis = {k: M.dispersion(tr.filter(pl.Series(tier(tr) == k))[t].to_numpy().astype(float), tr.filter(pl.Series(tier(tr) == k))[f"{t}_pred"].to_numpy()) for k in range(3)}
                    ph = np.array([phis[k] for k in tier(te)])
                else:
                    ph = np.full(te.height, M.dispersion(tr[t].to_numpy().astype(float), tr[f"{t}_pred"].to_numpy()))
                rows_out.append(te.with_columns(phi=pl.Series(ph)))
            e = pl.concat(rows_out)
            yy, m, ph, p = e[t].to_numpy().astype(float), e[f"{t}_pred"].to_numpy(), e["phi"].to_numpy(), e["p_use"].to_numpy()
            Fall = np.zeros((e.height, len(M.GRID)))
            for v in np.unique(ph):
                idx = ph == v
                Fall[idx] = M.cdf(m[idx], float(v), p[idx])
            inc, rnd = M.coverage(Fall, yy, SEED)
            q = M.quantiles(Fall)
            print(f"  backs, {t:8s}, dispersion by {scheme:8s}: coverage inclusive {100 * inc:.1f}%, randomized {100 * rnd:.1f}%, range score {M.pinball(q, yy).mean():.4f}")
            if scheme == "tier":
                for k in range(3):
                    ti = np.array([0]) if False else None
            if scheme == "position":
                base_rs = float(M.pinball(q, yy).mean())
            else:
                print(f"    range score change against by-position: {pct(float(M.pinball(q, yy).mean()) / base_rs - 1)}")
                # coverage by tier (test rows) 
                cuts = np.quantile(e[f"{t}_pred"].to_numpy(), [1 / 3, 2 / 3]); tr_ = np.digitize(e[f"{t}_pred"].to_numpy(), cuts)
                _, r_ = None, None
                for k in range(3):
                    idx = tr_ == k
                    print(f"    tier {k}: randomized coverage {100 * M.coverage(Fall[idx], yy[idx], SEED)[1]:.1f}% (n {idx.sum()})")
    # ------------------------------------------------------------------ I342
    print("\n== I342: rookies' level from draft capital (the shipped forecast, unconditional; rookies' rows 2019-2024)")
    dp = pl.read_parquet(get_config().zone("raw") / "nflverse" / "draft_picks" / "draft_picks.parquet").select("gsis_id", "pick", "round", dseason="season")
    dp = dp.filter(c("gsis_id").is_not_null()).unique("gsis_id", keep="first")
    r = j.join(d.select(*B.KEYS, "team"), on=B.KEYS).join(dp, on="gsis_id", how="left").filter((c("years_exp") == 0))
    cap = 1 - (c("pick").fill_null(300).clip(1, 300).cast(pl.Float64).log() / np.log(300))
    r = r.with_columns(cap=cap, resid=c("opps") - c("opps_pred") * c("p_use"), um=c("opps_pred") * c("p_use"))
    r = r.with_columns(rb=(c("pos") == "RB").cast(pl.Float64), te=(c("pos") == "TE").cast(pl.Float64))
    def corr_walk(r, cols, shuffle_seed=None):
        out = []
        for s in TEST:
            tr = r.filter((c("season") < s) & (c("season") >= 2016))
            te = r.filter(c("season") == s)
            if shuffle_seed is not None and "cap" in cols:
                te = M.shuffle_within(te, ["cap"], ["season"], shuffle_seed)
                tr = M.shuffle_within(tr, ["cap"], ["season"], shuffle_seed)
            b = M.ols(tr.select(cols).to_numpy().astype(float), tr["resid"].to_numpy().astype(float))
            out.append(te.with_columns(pred=c("um") + pl.Series(M.predict(b, te.select(cols).to_numpy().astype(float)))))
        return pl.concat(out)
    def sg(a, b, lab):
        ea, eb = ((a["pred"] - a["opps"]) ** 2).to_numpy(), ((b["pred"] - b["opps"]) ** 2).to_numpy()
        gg = M.gain(ea, eb, a["team_season"].to_numpy(), SEED)
        per = M.by_season(ea, eb, a["season"].to_numpy())
        print(f"  {lab}: {pct(gg[0])} (90% {pct(gg[1])} to {pct(gg[2])}) " + " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in per.items()))
        return gg
    base = r.filter(c("season").is_in(TEST)).with_columns(pred=c("um"))
    const = corr_walk(r, ["rb", "te"]); cap_ = corr_walk(r, ["cap", "rb", "te"])
    print(f"  rookies' rows {base.height}, mean miss of the shipped forecast {base['resid'].mean():+.3f} opportunities a game")
    sg(const, base, "a rookie level shift (position-wise constant) against the shipped forecast")
    sg(cap_, base, "the draft-capital start against the shipped forecast (G4)")
    sg(cap_, const, "the draft-capital start against the plain rookie shift")
    best = max(sg_ for sg_ in [ (lambda cp: (1 - ((cp["pred"] - cp["opps"]) ** 2).sum() / ((base["pred"] - base["opps"]) ** 2).sum()))(corr_walk(r, ["cap", "rb", "te"], sd)) for sd in range(1, 20)])
    print(f"  copies' best (19), capital moved among rookies of the same season: {pct(best)}")
    # ------------------------------------------------------------------ I341
    print("\n== I341: the line (spread, total) beside the shipped Saturday forecast on the yardstick, beside participation")
    played = Y.played_rows()
    p = d.select(*B.KEYS, p_use=c("p_snap").fill_null(c("p_si")))
    for target, side in (("receiving", "targets"), ("rushing", "carries")):
        board = Y.load_board(target, "next")
        base_fr = pred.join(p, on=B.KEYS).select(*B.KEYS, (c(f"{side}_pred") * c("p_use")).alias("po_r2s"))
        line = d.select(*B.KEYS, "spread", "total_line")
        feats = board.features.join(base_fr, on=board.keys, how="left").join(line, on=board.keys, how="left")
        feats = feats.with_columns(c(k).fill_null(c(k).median()) for k in ("po_r2s", "spread", "total_line"))
        added = ("participation",)
        f0 = board.forecast(added, extra=["po_r2s"], feats=feats)
        f1 = board.forecast(added, extra=["po_r2s", "spread", "total_line"], feats=feats)
        gn = Y.gain(f1, f0, board.keys, None)
        best = -9
        for sd in range(1, 20):
            sh = Y.shuffle_within_weeks(feats, ["spread", "total_line"], seed=SEED + 1000 + sd)
            best = max(best, Y.gain(board.forecast(added, extra=["po_r2s", "spread", "total_line"], feats=sh), f0, board.keys, None).share)
        print(f"  {target}: the line beside the shipped forecast and participation: {pct(gn.share)} (90% {pct(gn.lo)} to {pct(gn.hi)}); copies' best {pct(best)}; range score {pct(gn.range_share)}")
        # per season
        a = f1.select(*board.keys, "season", "y", n="mean"); b = f0.select(*board.keys, o="mean")
        x = a.join(b, on=board.keys).drop_nulls().group_by("season").agg(e1=((c("n") - c("y")) ** 2).sum(), e0=((c("o") - c("y")) ** 2).sum()).sort("season")
        print("    per season: " + " ".join(f"{s % 100:02d}:{100 * (1 - e1 / e0):+.2f}" for s, e1, e0 in x.iter_rows()))


main()
