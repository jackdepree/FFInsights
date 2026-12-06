# ruff: noqa: E501
"""N8 / I304: how much further the line's pass rating should leave the QB out. Line-play's frame
(`pcf.experts.line_play.ceo.columns`): the window's sacks and hits with each past game's starter's part taken out at
scale gamma (0 = the shipped plain window m_sh; 1 = m_shq, which cut r to 0.22 but lost 0.47%). Target: the line's own
pressure with the starter's part out (poe_q), next game, 2018-2024. Forms: gamma in 0.25, 0.5, 0.75, 1.0, 1.25 (the movers'
slope), and a 'fit on earlier seasons' form (gamma picked on 2018-2021's gain, scored on 2022-2024). Reports each form's
gain over the shipped m_sh (90% interval, team-seasons resampled), per season, and the rating's correlation with the starter's part."""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.experts.line_play import ceo as CE
from pcf.experts.line_play import common as K
from pcf.experts.line_play import frame as F
from pcf.experts.line_play import ladder as L

c = pl.col
g = CE.columns().filter(c("season") >= 2016)
y, w = "poe_q", "pn"
f_sh = L.walk(g, ["m_sh"], y, w)
q = g["qb_pm"].to_numpy()
tg = g["season"].to_numpy()
ids = g["ts_id"].to_numpy()
yy, ww = g[y].to_numpy(), g[w].cast(pl.Float64).to_numpy()
FORMS = {}
for gm in (0.25, 0.5, 0.75, 1.0, 1.25):
    h = g.with_columns(sh_x=c("sh_adj").fill_null(0.0) - c("n") * gm * c("qb_now"))
    win = F.prior_window(h.select("team", "game_id", "kickoff", "db_known", "sh_x", nq="n"), "team", ["sh_x", "nq"], "db_known")
    h = h.join(win.select("team", "game_id", "sh_x_p8", "nq_p8"), on=["team", "game_id"], how="left").with_columns(m_x=c("sh_x_p8") / (c("nq_p8") + c("k_sh")))
    FORMS[gm] = L.walk(h, ["m_x"], y, w)
rows, per = [], []
def sel(seasons): return np.isin(tg, seasons)
def r_q(fc, seasons):
    m = sel(seasons) & np.isfinite(fc)
    return float(np.corrcoef(fc[m], q[m])[0, 1])
for gm, fc in FORMS.items():
    m = sel(L.TEST) & np.isfinite(fc) & np.isfinite(f_sh)
    gd = K.gain(yy[m], ww[m], f_sh[m], fc[m], ids[m])
    ps = K.per_season(yy[m], ww[m], f_sh[m], fc[m], tg[m])
    rr = r_q(fc, L.TEST)
    print(f"gamma {gm:4.2f}: gain over the shipped plain window {K.fmt(gd)}; r with the starter's part {rr:+.3f}; by season {K.per_season_txt(ps)}")
    rows.append({"form": f"gamma {gm}", "gain": gd["gain"], "lo": gd["lo"], "hi": gd["hi"], "r_starter": rr})
    for s, v in (ps.items() if isinstance(ps, dict) else ps):
        per.append({"form": f"gamma {gm}", "season": s, "gain": v})
print(f"shipped plain window r with the starter's part: {r_q(f_sh, L.TEST):+.3f}")
# fit on earlier seasons: pick gamma by 2018-2021 gain, score on 2022-2024
best = max(FORMS, key=lambda gm: K.gain(yy[sel(range(2018, 2022)) & np.isfinite(FORMS[gm]) & np.isfinite(f_sh)], ww[sel(range(2018, 2022)) & np.isfinite(FORMS[gm]) & np.isfinite(f_sh)], f_sh[sel(range(2018, 2022)) & np.isfinite(FORMS[gm]) & np.isfinite(f_sh)], FORMS[gm][sel(range(2018, 2022)) & np.isfinite(FORMS[gm]) & np.isfinite(f_sh)], ids[sel(range(2018, 2022)) & np.isfinite(FORMS[gm]) & np.isfinite(f_sh)])["gain"])
late = sel(range(2022, 2025)) & np.isfinite(FORMS[best]) & np.isfinite(f_sh)
gd = K.gain(yy[late], ww[late], f_sh[late], FORMS[best][late], ids[late])
print(f"\nfit on 2018-2021 picks gamma {best}; scored on 2022-2024 against the plain window: {K.fmt(gd)}; r {r_q(FORMS[best], range(2022, 2025)):+.3f} (plain {r_q(f_sh, range(2022, 2025)):+.3f})")
rows.append({"form": f"picked on 2018-21 (gamma {best}), scored 2022-24", "gain": gd["gain"], "lo": gd["lo"], "hi": gd["hi"], "r_starter": r_q(FORMS[best], range(2022, 2025))})
pl.DataFrame(per).write_csv("projects/retro/batches/n8_i304_line_qb_seasons.csv")
pl.DataFrame(rows).write_csv("projects/retro/batches/n8_i304_line_qb_forms.csv")
