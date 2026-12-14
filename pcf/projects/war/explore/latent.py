# ruff: noqa: E501, E702, E731, I001
"""WAR's third look: a joint latent-ability model (option C, the CEO's pick, 2026-12-14).

Every play asks several questions (a sack? a completion? a flag on this player?). Each answer is
predicted from the situation, a team-season term for each side (a control only), and the pass or run
abilities of the players on the field, each position pushing on each outcome by a learned loading.
Penalties are a per-player question: the player's own ability lowers his chance, the opposing
players' abilities raise it (the CEO: a corner's interference counts for the receivers).

Abilities are fitted season by season (no drift; BRIEF.md, the third look's technical call 1).
Callers run seal() first; seasons 2016-2024 only.
"""

import glob

import numpy as np
import polars as pl
import torch

from common import CACHE, FR, RAW, c, load

torch.set_num_threads(8)
GR = ["QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB"]
ITEMS = ["sack", "hit", "pressure", "comp", "int", "yac", "ry", "stuff"]
BIN = [True, True, True, True, True, False, False, True]
PASS_ITEMS = 6  # items 0-5 read pass ability, 6-7 run ability
TAU = 0.1  # the abilities' prior sd, in units of a unit-length loading vector (chosen by odd/even weeks)
TERMINAL = ["sack", "int", "comp", "yac", "ry"]  # the outcomes that carry points (technical call 2)
TEAM_SD = 1.0  # loose: the team term is a control, it should take all it can


def g16(side, grp):
    return (0 if side == "o" else 8) + GR.index(grp)


def data():
    """One row per play (pass, run and flag-wiped plays with participation) and one per player-play."""
    f = CACHE / "lat_plays.parquet"
    if f.exists():
        return pl.read_parquet(f), pl.read_parquet(CACHE / "lat_rows.parquet")
    _, _, on = load()
    cols = ["game_id", "play_id", "season", "week", "posteam", "defteam", "play_type", "epa", "down", "ydstogo", "yardline_100", "score_differential",
            "game_seconds_remaining", "wp", "qb_dropback", "qb_scramble", "sack", "qb_hit", "complete_pass", "interception", "pass_attempt",
            "yards_after_catch", "xyac_mean_yardage", "yards_gained", "pass", "rush", "penalty", "penalty_player_id", "penalty_team", "two_point_attempt"]
    p = pl.scan_parquet(RAW + "pbp/season=*/*.parquet").filter(c("season").is_between(2016, 2024) & (c("season_type") == "REG")).select(cols).collect()
    p = p.with_columns(c("posteam").replace(FR), c("defteam").replace(FR), c("penalty_team").replace(FR), c("season").cast(pl.Int32), c("week").cast(pl.Int32), c("play_id").cast(pl.Int64))
    p = p.filter(c("play_type").is_in(["pass", "run", "no_play"]) & (c("two_point_attempt").fill_null(0) == 0) & c("posteam").is_not_null())
    PF = [x for s in range(2016, 2025) for x in glob.glob(RAW + f"participation/season={s}/*.parquet")]
    part = pl.concat([pl.scan_parquet(x).select(game_id="nflverse_game_id", play_id=c("play_id").cast(pl.Int64), offense_players="offense_players", defense_players="defense_players",
                                                 was_pressure=c("was_pressure").cast(pl.Float64)).collect() for x in PF])
    p = p.join(part, on=["game_id", "play_id"]).filter((c("offense_players").str.len_chars() > 0) & (c("defense_players").str.len_chars() > 0))
    p = p.sort("season", "week", "game_id", "play_id").with_row_index("p")
    pos = on.group_by("pid", "season").agg(grp=c("grp").drop_nulls().mode().first())
    pos_any = on.group_by("pid").agg(grp_any=c("grp").drop_nulls().mode().first())
    rows = []
    for side, col, team in (("o", "offense_players", "posteam"), ("d", "defense_players", "defteam")):
        rows.append(p.select("p", "season", "week", "game_id", team=c(team), pid=c(col).str.split(";")).explode("pid").filter(c("pid").str.len_chars() > 0).with_columns(side=pl.lit(side)))
    r = pl.concat(rows).join(pos, on=["pid", "season"], how="left").join(pos_any, on="pid", how="left").with_columns(grp=pl.coalesce("grp", "grp_any")).drop("grp_any").filter(c("grp").is_not_null())
    r = r.join(p.select("p", "penalty", "penalty_player_id"), on="p").with_columns(flag=((c("penalty") == 1) & (c("penalty_player_id") == c("pid"))).cast(pl.Float32)).drop("penalty", "penalty_player_id")
    p = p.drop("offense_players", "defense_players")
    p.write_parquet(f); r.write_parquet(CACHE / "lat_rows.parquet")
    return p, r


def worth(p):
    """Each terminal outcome's EPA worth (technical call 2) and the flag costs, from the plays' means."""
    d = p.filter((c("qb_dropback") == 1) & (c("play_type") != "no_play") & c("epa").is_not_null())
    ps = d["sack"].mean(); es, ens = d.filter(c("sack") == 1)["epa"].mean(), d.filter(c("sack") == 0)["epa"].mean()
    a = d.filter((c("pass_attempt") == 1) & (c("sack") == 0))
    pi = a["interception"].mean(); ei, eni = a.filter(c("interception") == 1)["epa"].mean(), a.filter(c("interception") == 0)["epa"].mean()
    a2 = a.filter(c("interception") == 0); pc = a2["complete_pass"].mean()
    ec, einc = a2.filter(c("complete_pass") == 1)["epa"].mean(), a2.filter(c("complete_pass") == 0)["epa"].mean()
    cm = a.filter((c("complete_pass") == 1) & c("xyac_mean_yardage").is_not_null() & c("yards_after_catch").is_not_null() & c("epa").is_not_nan()).with_columns(yo=(c("yards_after_catch") - c("xyac_mean_yardage")).clip(-25, 25))
    b_yac = np.polyfit(cm["yo"].to_numpy(), cm["epa"].to_numpy(), 1)[0]
    ru = p.filter((c("play_type") == "run") & (c("qb_dropback") == 0) & c("epa").is_not_null()).with_columns(yg=c("yards_gained").clip(-10, 30))
    b_ry = np.polyfit(ru["yg"].to_numpy(), ru["epa"].to_numpy(), 1)[0]
    clean = p.filter((c("penalty") != 1) & c("epa").is_not_null())["epa"].mean()
    cost_o = p.filter((c("penalty") == 1) & (c("penalty_team") == c("posteam")))["epa"].mean() - clean
    cost_d = p.filter((c("penalty") == 1) & (c("penalty_team") == c("defteam")))["epa"].mean() - clean
    return dict(ps=ps, es=es, ens=ens, pi=pi, ei=ei, eni=eni, pc=pc, ec=ec, einc=einc, b_yac=b_yac, sd_yac=float(cm["yo"].std()), b_ry=b_ry, sd_ry=float(ru["yg"].std()),
                cost_o=cost_o, cost_d=cost_d)


def dE(w):
    """EPA of a play per unit of each item's logit (or standardized yards), at average rates."""
    ps, pi, pc = w["ps"], w["pi"], w["pc"]
    return {"sack": ps * (1 - ps) * (w["es"] - w["ens"]), "int": (1 - ps) * pi * (1 - pi) * (w["ei"] - w["eni"]),
            "comp": (1 - ps) * (1 - pi) * pc * (1 - pc) * (w["ec"] - w["einc"]), "yac": (1 - ps) * (1 - pi) * pc * w["sd_yac"] * w["b_yac"],
            "ry": w["sd_ry"] * w["b_ry"], "hit": 0.0, "pressure": 0.0, "stuff": 0.0}


class Data:
    """Tensors for one fit: the seasons (and weeks) chosen."""

    def __init__(self, p, r, seasons, weeks=None, penalties=True):
        p = p.filter(c("season").is_in(seasons))
        if weeks is not None:
            p = p.filter(c("week").is_in(weeks))
        r = r.join(p.select("p"), on="p")
        p = p.with_columns(q=pl.int_range(pl.len()))
        r = r.join(p.select("p", "q"), on="p")
        self.p, self.N, self.penalties = p, p.height, penalties
        ps = r.select("pid", "season", "side", "grp").unique(["pid", "season", "side"], keep="first").sort("pid", "season", "side").with_row_index("k")
        gx = lambda: pl.when(c("side") == "o").then(0).otherwise(8) + c("grp").replace_strict({g: i for i, g in enumerate(GR)}, return_dtype=pl.Int64)
        r = r.join(ps.select("pid", "season", "side", "k"), on=["pid", "season", "side"]).with_columns(g=gx())
        self.ps, self.r = ps.with_columns(g=gx()), r
        ts = pl.concat([p.select(t="posteam", s="season"), p.select(t="defteam", s="season")]).unique().sort("t", "s").with_row_index("ti")
        self.nts = ts.height
        o = p.join(ts, left_on=["posteam", "season"], right_on=["t", "s"], how="left")["ti"].to_numpy()
        d = p.join(ts, left_on=["defteam", "season"], right_on=["t", "s"], how="left")["ti"].to_numpy()
        T = lambda x, dt=torch.float32: torch.tensor(np.asarray(x), dtype=dt)
        self.tso, self.tsd = T(o, torch.long), T(d, torch.long)
        # the situation: intercept, down, distance, field, score, clock, win chance
        X = p.select(one=pl.lit(1.0), d2=(c("down") == 2).cast(pl.Float64), d3=(c("down") == 3).cast(pl.Float64), d4=(c("down") == 4).cast(pl.Float64),
                     ytg=c("ydstogo").clip(0, 30) / 10, yl=c("yardline_100") / 100, sc=c("score_differential").clip(-28, 28) / 14, clk=c("game_seconds_remaining") / 3600, wp=c("wp")).fill_null(0.5).fill_nan(0.5)
        # the personnel: how many of each group are on the field (so a group's average can't stand in for the package)
        cnt = r.group_by("q", "g").agg(n=pl.len()).pivot(on="g", index="q", values="n").fill_null(0)
        cnt = p.select("q").join(cnt, on="q", how="left").fill_null(0)
        cc = np.column_stack([cnt[str(g)].to_numpy() if str(g) in cnt.columns else np.zeros(p.height) for g in range(16)]) / 5.0
        self.X = T(np.column_stack([X.to_numpy(), cc]))
        live = (p["play_type"] != "no_play").to_numpy() & p["epa"].is_not_null().to_numpy()
        db = live & (p["qb_dropback"].fill_null(0).to_numpy() == 1)
        att = db & (p["pass_attempt"].fill_null(0).to_numpy() == 1) & (p["sack"].fill_null(0).to_numpy() == 0)
        run = live & (p["play_type"] == "run").to_numpy() & (p["qb_dropback"].fill_null(0).to_numpy() == 0)
        xy = p["xyac_mean_yardage"].to_numpy()
        yo = np.clip(p["yards_after_catch"].fill_null(0).to_numpy() - np.nan_to_num(xy), -25, 25)
        comp = att & (p["complete_pass"].fill_null(0).to_numpy() == 1) & ~np.isnan(np.asarray(xy, dtype=float))
        yg = np.clip(p["yards_gained"].fill_null(0).to_numpy(), -10, 30)
        pr = p["was_pressure"].to_numpy()
        self.m = {"sack": db, "hit": db, "pressure": db & ~np.isnan(pr.astype(float)), "comp": att, "int": att, "yac": comp, "ry": run, "stuff": run}
        self.yraw = {"sack": p["sack"].fill_null(0).to_numpy(), "hit": p["qb_hit"].fill_null(0).to_numpy(), "pressure": np.nan_to_num(pr.astype(float)),
                     "comp": p["complete_pass"].fill_null(0).to_numpy(), "int": p["interception"].fill_null(0).to_numpy(), "yac": (yo - 0.0) / 6.0,
                     "ry": (yg - 4.3) / 6.3, "stuff": (yg <= 0).astype(float)}
        self.idx = {j: T(np.flatnonzero(self.m[j]), torch.long) for j in ITEMS}
        self.y = {j: T(self.yraw[j][self.m[j]]) for j in ITEMS}
        wp_ = np.where(p["pass"].fill_null(0).to_numpy() == 1, 1.0, np.where(p["rush"].fill_null(0).to_numpy() == 1, 0.0, 0.5))
        self.wpass = T(wp_)
        self.rq, self.rk, self.rg = T(r["q"].to_numpy(), torch.long), T(r["k"].to_numpy(), torch.long), T(r["g"].to_numpy(), torch.long)
        self.rside = T((r["side"] == "d").to_numpy().astype(int), torch.long)
        rts = r.join(ts, left_on=["team", "season"], right_on=["t", "s"], how="left")["ti"].to_numpy()
        self.rts = T(rts, torch.long)
        self.flag = T(r["flag"].fill_null(0).to_numpy())
        self.K = ps.height
        self.psg = T(self.ps["g"].to_numpy(), torch.long)
        self.gcount = torch.zeros(16).scatter_add(0, self.psg, torch.ones(self.K)).clamp(min=1)
        # counts per player-season for the points
        rq_ = r["q"].to_numpy()
        rr = r.with_columns(live=pl.Series(live[rq_]), dbk=pl.Series(db[rq_]), rn=pl.Series(run[rq_]), wpp=pl.Series(wp_[rq_]))
        self.counts = rr.group_by("k").agg(n=c("live").sum(), n_pass=c("dbk").sum(), n_run=c("rn").sum(), n_rows=pl.len(), wmix=c("wpp").mean(), team=c("team").mode().first())
        # flag rates and how many of each group are on the field
        self.pbar = r.group_by("g").agg(pb=c("flag").mean()).sort("g")
        self.nbar = r.group_by("g").agg(nb=pl.len() / self.N).sort("g")


def restrict(D, keep):
    """A shallow copy of D whose items and flag rows use only the plays where keep (numpy bool over D's plays) is true."""
    import copy
    E = copy.copy(D)
    kq = torch.tensor(keep)
    E.idx, E.y = {}, {}
    for j in ITEMS:
        s = kq[D.idx[j]]
        E.idx[j], E.y[j] = D.idx[j][s], D.y[j][s]
    E.flag_keep = kq[D.rq]
    return E


def nll(m, D):
    """Held-out negative log likelihood per item and for flags (sums), no priors."""
    with torch.no_grad():
        E, Sp, Sr = m.eta(D)
        o = {}
        for j, nm in enumerate(ITEMS):
            e = E[D.idx[nm], j]; y = D.y[nm]
            o[nm] = (torch.nn.functional.binary_cross_entropy_with_logits(e, y, reduction="sum") if BIN[j] else (0.5 * ((y - e) / m.ls[j].exp()) ** 2 + m.ls[j]).sum()).item()
        fe = m.flag_eta(D, Sp, Sr); k = getattr(D, "flag_keep", torch.ones(len(fe), dtype=torch.bool))
        o["flag"] = torch.nn.functional.binary_cross_entropy_with_logits(fe[k], D.flag[k], reduction="sum").item()
    return o


class Model(torch.nn.Module):
    def __init__(self, D, seed=0):
        super().__init__()
        g = torch.Generator().manual_seed(seed)
        J, F = len(ITEMS), D.X.shape[1]
        self.th = torch.nn.Parameter(0.1 * torch.randn(D.K, 2, generator=g))
        self.Lr = torch.nn.Parameter(torch.randn(16, J, generator=g))
        self.B = torch.nn.Parameter(torch.zeros(J, F))
        self.To = torch.nn.Parameter(torch.zeros(D.nts, J)); self.Td = torch.nn.Parameter(torch.zeros(D.nts, J))
        self.ls = torch.nn.Parameter(torch.zeros(J))
        self.A = torch.nn.Parameter(torch.full((16,), -5.5)); self.U = torch.nn.Parameter(0.1 * torch.randn(16, generator=g)); self.V = torch.nn.Parameter(0.1 * torch.randn(16, generator=g))
        self.Tp = torch.nn.Parameter(torch.zeros(D.nts))

    @property
    def L(self):
        """Loadings with each group's pass part and run part scaled to length one: an ability's size lives in the ability alone."""
        a, b = self.Lr[:, :PASS_ITEMS], self.Lr[:, PASS_ITEMS:]
        return torch.cat([a / a.norm(dim=1, keepdim=True), b / b.norm(dim=1, keepdim=True)], 1)

    def thc(self, D):
        """Abilities centered within each group (the group's average lives in the baseline)."""
        mu = torch.stack([torch.zeros(16).scatter_add(0, D.psg, self.th[:, a]) / D.gcount for a in (0, 1)], 1)
        return self.th - mu[D.psg]

    def sums(self, D):
        th = self.thc(D)
        return [torch.zeros(D.N * 16).scatter_add(0, D.rq * 16 + D.rg, th[D.rk, a]).view(D.N, 16) for a in (0, 1)]

    def eta(self, D):
        Sp, Sr = self.sums(D)
        base = D.X @ self.B.T + self.To[D.tso] + self.Td[D.tsd]
        return torch.cat([base[:, :PASS_ITEMS] + Sp @ self.L[:, :PASS_ITEMS], base[:, PASS_ITEMS:] + Sr @ self.L[:, PASS_ITEMS:]], 1), Sp, Sr

    def flag_eta(self, D, Sp, Sr):
        w = D.wpass
        Sm = w[:, None] * Sp + (1 - w[:, None]) * Sr
        opp = torch.stack([Sm[:, 8:] @ self.V[8:], Sm[:, :8] @ self.V[:8]], 1)  # felt by offense players, by defense players
        th = self.thc(D)
        thm = D.wpass[D.rq] * th[D.rk, 0] + (1 - D.wpass[D.rq]) * th[D.rk, 1]
        return self.A[D.rg] + self.Tp[D.rts] - self.U[D.rg] * thm + opp[D.rq, D.rside]

    def loss(self, D):
        E, Sp, Sr = self.eta(D)
        tot = 0.0
        for j, nm in enumerate(ITEMS):
            e = E[D.idx[nm], j]; y = D.y[nm]
            if BIN[j]:
                tot = tot + torch.nn.functional.binary_cross_entropy_with_logits(e, y, reduction="sum")
            else:
                tot = tot + (0.5 * ((y - e) / self.ls[j].exp()) ** 2 + self.ls[j]).sum()
        if D.penalties:
            k = getattr(D, "flag_keep", None)
            fe = self.flag_eta(D, Sp, Sr)
            tot = tot + (torch.nn.functional.binary_cross_entropy_with_logits(fe, D.flag, reduction="sum") if k is None else torch.nn.functional.binary_cross_entropy_with_logits(fe[k], D.flag[k], reduction="sum"))
        pri = 0.5 * ((self.th / TAU) ** 2).sum() + 0.5 * ((self.To / TEAM_SD) ** 2).sum() + 0.5 * ((self.Td / TEAM_SD) ** 2).sum() + 0.5 * ((self.Tp / TEAM_SD) ** 2).sum()
        pri = pri + 0.5 * ((self.U / UV_SD) ** 2).sum() + 0.5 * ((self.V / UV_SD) ** 2).sum()
        return tot + pri


UV_SD = 30.0


def fitm(D, seed=0, iters=400, log=None, init=None, fix_L=False, no_players=False):
    """init: a fitted Model whose loading directions (and baselines) start this fit; fix_L keeps the directions."""
    m = Model(D, seed)
    if init is not None:
        with torch.no_grad():
            m.Lr.copy_(init.Lr); m.B.copy_(init.B); m.ls.copy_(init.ls); m.A.copy_(init.A); m.U.copy_(init.U); m.V.copy_(init.V)
        if fix_L:
            m.Lr.requires_grad_(False)
    if no_players:  # the baseline: situation, personnel and team terms only
        with torch.no_grad():
            m.th.zero_()
        m.th.requires_grad_(False)
    opt = torch.optim.LBFGS([q for q in m.parameters() if q.requires_grad], lr=1, max_iter=iters, history_size=30, line_search_fn="strong_wolfe", tolerance_grad=1e-4, tolerance_change=1e-10)
    n = [0]

    def closure():
        opt.zero_grad(); l = m.loss(D); l.backward(); n[0] += 1
        if log and n[0] % 50 == 0:
            log(f"    step {n[0]}: loss {l.item():,.1f}")
        return l

    opt.step(closure)
    return m


def points(m, D, w):
    """Per player-season: pass, run and flag value in EPA a play (offense: added; defense: prevented), and points."""
    de = dE(w)
    L = m.L.detach().numpy(); th = m.thc(D).detach().numpy(); U = m.U.detach().numpy(); V = m.V.detach().numpy()
    Dp = sum(L[:, ITEMS.index(j)] * de[j] for j in ("sack", "int", "comp", "yac"))
    Dr = L[:, ITEMS.index("ry")] * de["ry"]
    pb = np.nan_to_num(D.pbar["pb"].fill_null(0).to_numpy()); nb = D.nbar["nb"].to_numpy()  # a group with no flag record: rate 0
    full_pb = np.zeros(16); full_pb[D.pbar["g"].to_numpy()] = pb
    full_nb = np.zeros(16); full_nb[D.nbar["g"].to_numpy()] = nb
    cost = np.array([w["cost_o"]] * 8 + [w["cost_d"]] * 8)  # offense-EPA cost of a flag on a player of each group
    drawn = np.array([(full_nb[8:] * full_pb[8:] * (1 - full_pb[8:]) * cost[8:]).sum()] * 8 + [(full_nb[:8] * full_pb[:8] * (1 - full_pb[:8]) * cost[:8]).sum()] * 8)
    ps = D.ps.join(D.counts, on="k", how="left").fill_null(0)
    k, g = ps["k"].to_numpy(), ps["g"].to_numpy()
    sgn = np.where(g < 8, 1.0, -1.0)
    vp, vr = sgn * th[k, 0] * Dp[g], sgn * th[k, 1] * Dr[g]
    thm = ps["wmix"].to_numpy() * th[k, 0] + (1 - ps["wmix"].to_numpy()) * th[k, 1]
    vf = sgn * (full_pb[g] * (1 - full_pb[g]) * (-U[g] * thm) * cost[g] + V[g] * thm * drawn[g]) if D.penalties else np.zeros(len(k))
    n, npass, nrun, nrows = ps["n"].to_numpy(), ps["n_pass"].to_numpy(), ps["n_run"].to_numpy(), ps["n_rows"].to_numpy()
    tot = vp * npass + vr * nrun + vf * nrows
    return ps.with_columns(th_pass=pl.Series(th[k, 0]), th_run=pl.Series(th[k, 1]), v_pass=pl.Series(vp), v_run=pl.Series(vr), v_flag=pl.Series(vf),
                           tot=pl.Series(tot), rate=pl.Series(tot / np.maximum(n, 1)))


def simulate(m, D, truth_th, plant=None, seed=1):
    """Replace D's outcomes with draws from the fitted model with abilities truth_th; plant: (play mask, item deltas)."""
    with torch.no_grad():
        th0 = m.th.data.clone(); m.th.data = torch.tensor(truth_th, dtype=torch.float32)  # truth is centered by thc like the fit
        E, Sp, Sr = m.eta(D)
        if plant is not None:
            mask, dl = plant
            for j, nm in enumerate(ITEMS):
                E[:, j] += torch.tensor(mask, dtype=torch.float32) * dl.get(nm, 0.0)
        fe = m.flag_eta(D, Sp, Sr)
        m.th.data = th0
    g = torch.Generator().manual_seed(seed)
    for j, nm in enumerate(ITEMS):
        e = E[D.idx[nm], j]
        u = torch.rand(len(e), generator=g); z = torch.randn(len(e), generator=g)
        D.y[nm] = (u < torch.sigmoid(e)).float() if BIN[j] else e + m.ls[j].exp().detach() * z
    u = torch.rand(len(fe), generator=g)
    D.flag = (u < torch.sigmoid(fe)).float()
    return D
