# ruff: noqa: E501
"""The team's part for defenders, and what a unit loses without a regular (CREDIT_DEEPER_RULES.md, B).
Parts: share | loss | movers (receivers who change teams, C)."""

import glob
import sys

import numpy as np
import pandas as pd
import team_part as T

D = T.D
POS = {"DL": ["DL", "DE", "DT", "NT"], "LB": ["LB", "OLB", "ILB", "MLB"], "DB": ["DB", "CB", "S", "SS", "FS", "SAF"], "OL": ["OL", "T", "G", "C", "OT", "OG"]}
ID = ["sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id"]
TK = ["solo_tackle_1_player_id", "assist_tackle_1_player_id", "assist_tackle_2_player_id", "tackle_with_assist_1_player_id", "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id"]
PD = ["pass_defense_1_player_id", "pass_defense_2_player_id", "interception_player_id"]


def ros(s):
    r = pd.read_parquet(glob.glob(f"{D}rosters/season={s}/*.parquet")[0], columns=["gsis_id", "position"]).dropna().drop_duplicates("gsis_id")
    m = {p: g for g, v in POS.items() for p in v}
    return dict(zip(r.gsis_id, r.position.map(m), strict=True))


def rates(s):
    """(season, team, game, player, group, job, snaps, plays made)"""
    p = pd.read_parquet(glob.glob(f"{D}pbp/season={s}/*.parquet")[0], columns=["game_id", "play_id", "season", "season_type", "defteam", "play_type", "success", "sack", "passer_player_id", "qb_kneel", *ID, *TK, *PD])
    p = p[(p.season_type == "REG") & p.play_type.isin(["pass", "run"]) & (p.qb_kneel.fillna(0) == 0)]
    f = pd.read_parquet(glob.glob(f"{D}participation/season={s}/*.parquet")[0], columns=["nflverse_game_id", "play_id", "defense_players"]).rename(columns={"nflverse_game_id": "game_id"})
    p["play_id"], f["play_id"] = p.play_id.astype(int), f.play_id.astype(int)
    p = p.merge(f, on=["game_id", "play_id"])
    p["pl"] = p.defense_players.fillna("").str.split(";")
    x = p[["game_id", "play_id", "defteam", "passer_player_id", "success", "pl"]].explode("pl")
    x = x[x.pl.str.len() > 5]
    x["grp"] = x.pl.map(ros(s))
    x = x[x.grp.isin(["DL", "LB", "DB"])]

    def named(cols, keep):
        z = pd.concat([p.loc[keep, ["game_id", "play_id", k]].rename(columns={k: "pl"}) for k in cols]).dropna().drop_duplicates()
        return z.assign(h=1)

    ps = p.passer_player_id.notna()
    out = []
    for job, gr, cols, side, keep in (("rush", ["DL", "LB"], ID, True, ps), ("run", ["DL", "LB"], TK, False, ~ps & (p.success == 0)), ("cover", ["DB"], PD, True, ps)):
        y = x[x.grp.isin(gr) & (x.passer_player_id.notna() == side)].merge(named(cols, keep), on=["game_id", "play_id", "pl"], how="left")
        out.append(y.assign(h=y.h.fillna(0), job=job).groupby(["defteam", "game_id", "pl", "grp", "job"]).h.agg(["size", "sum"]).reset_index())
    return pd.concat(out).assign(season=s)


def share(d, splits=10, seed=0, draws=1000, sim=None):
    """All pairs at a position: a man's half A against his half B and his mates' half B."""
    rg = np.random.default_rng(seed)
    R = []
    mu = d.groupby("season")["sum"].transform("sum") / d.groupby("season")["size"].transform("sum")
    d = d.assign(e=d["sum"] - mu * d["size"])
    for u, (_, g) in enumerate(d.groupby(["season", "defteam"])):
        E = g.pivot_table(index="pl", columns="game_id", values="e", aggfunc="sum", fill_value=0).to_numpy(float)
        N = g.pivot_table(index="pl", columns="game_id", values="size", aggfunc="sum", fill_value=0).to_numpy(float)
        if sim is not None:
            t = rg.normal(0, sim[0] * np.sqrt(sim[1])) + rg.normal(0, sim[0] * np.sqrt(1 - sim[1]), (len(E), 1))
            E = N * t + rg.normal(0, sim[2], N.shape) * np.sqrt(N)
        k = N.sum(1) >= 200
        for _ in range(splits):
            a = rg.permutation(N.shape[1]) < N.shape[1] // 2
            na, nb = N[:, a].sum(1), N[:, ~a].sum(1)
            ea, eb = E[:, a].sum(1), E[:, ~a].sum(1)
            for i in np.flatnonzero(k & (na > 40) & (nb > 40)):
                no, eo = nb.sum() - nb[i], eb.sum() - eb[i]
                if no > 40:
                    R.append((u, nb[i] * no / (nb[i] + no), ea[i] / na[i], eb[i] / nb[i], eo / no))
    R = np.array(R)
    _, i = np.unique(R[:, 0], return_inverse=True)
    n = i.max() + 1

    def f(k):
        w = k[i] * R[:, 1]
        z = R[:, 2] - (w * R[:, 2]).sum() / w.sum()
        return (w * z * R[:, 4]).sum() / (w * z * R[:, 3]).sum(), (w * z * R[:, 3]).sum() / (w * z * z).sum()

    e = f(np.ones(n))
    b = np.array([f(rg.multinomial(n, np.ones(n) / n).astype(float))[0] for _ in range(draws)]) if draws else np.zeros(2)
    return e[0], *np.quantile(b, [0.05, 0.95]), e[1], n


def wavg(g, seed=1):
    w, v = g.w.to_numpy(), g.d.to_numpy()
    M = np.random.default_rng(seed).multinomial(len(w), np.ones(len(w)) / len(w), 2000) * w
    q = np.quantile((M @ v) / M.sum(1), [0.05, 0.95])
    return "%+.2f (%+.2f to %+.2f), %d" % ((w * v).sum() / w.sum(), *q, len(w)), (M @ v) / M.sum(1)


if __name__ == "__main__":
    part = sys.argv[1]
    if part == "share":
        d = pd.concat(T.ThreadPoolExecutor(4).map(rates, range(2016, 2025)), ignore_index=True)
        d.to_parquet("C:/Users/jacka/AppData/Local/Temp/claude/s/363979214344/scratchpad/def.parquet")
        for job, gr in (("rush", "DL"), ("rush", "LB"), ("run", "DL"), ("run", "LB"), ("cover", "DB")):
            x = d[(d.job == job) & (d.grp == gr)]
            r = share(x)
            p = x["sum"].sum() / x["size"].sum()
            line = f"{job:5} {gr}: the team's part {T.F % r[:3]}, his rate again {r[3]:.2f}, {r[4]} team-seasons, {p:.3f} a snap"
            for sh in (0.0, 0.5):
                z = [share(x, 3, j, 0, (0.35 * p, sh, np.sqrt(p * (1 - p))))[0] for j in range(6)]
                line += f" | made-up {sh:.0%}: {np.mean(z):.2f} ({min(z):.2f} to {max(z):.2f})"
            print(line, flush=True)
    if part == "loss":
        P = T.load(2016, 2024)
        off = P.groupby(["season", "game_id", "posteam", "defteam"]).epa.sum().rename("e").reset_index()
        for a, b in (("posteam", "defteam"), ("defteam", "posteam")):
            k = off.groupby(["season", b]).e
            off["adj_" + a] = off.e - (k.transform("sum") - off.e) / (k.transform("size") - 1)
        qb = P[P.passer_player_id.notna()].groupby(["game_id", "posteam", "passer_player_id"]).size().reset_index(name="n").sort_values("n").groupby(["game_id", "posteam"]).tail(1)[["game_id", "posteam", "passer_player_id"]]
        off = off.merge(qb, on=["game_id", "posteam"])
        off["wk"] = off.game_id.str[5:7].astype(int)
        sn = pd.concat([pd.read_parquet(glob.glob(f"{D}snap_counts/season={s}/*.parquet")[0], columns=["game_id", "season", "team", "game_type", "pfr_player_id", "position", "offense_pct", "defense_pct"]) for s in range(2016, 2025)])
        sn = sn[sn.game_type == "REG"]
        d = pd.read_parquet("C:/Users/jacka/AppData/Local/Temp/claude/s/363979214344/scratchpad/def.parquet")
        ids = pd.read_parquet(f"{D}players/players.parquet", columns=["gsis_id", "pfr_id"]).dropna()
        g = d.groupby(["season", "pl", "job", "grp"])[["sum", "size"]].sum().reset_index()
        g = g[g["size"] >= 100]
        g["r"] = (g["sum"] + 200 * g.groupby(["job", "grp", "season"])["sum"].transform("sum") / g.groupby(["job", "grp", "season"])["size"].transform("sum")) / (g["size"] + 200)
        g["top"] = g.groupby(["job", "grp", "season"]).r.rank(pct=True) > 2 / 3
        g = g.merge(ids, left_on="pl", right_on="gsis_id")
        tops = {j: set(zip(z.season, z.pfr_id, strict=True)) for j, z in g[g.top].groupby("job")}
        for lab, ps, side in (("offensive linemen", ["T", "G", "C", "OL", "OT", "OG"], "o"), ("tackles", ["T", "OT"], "o"), ("guards and centers", ["G", "C", "OG"], "o"), ("defensive linemen", ["DE", "DT", "NT", "DL"], "d"), ("linebackers", ["LB", "OLB", "ILB", "MLB"], "d"), ("cornerbacks", ["CB"], "d"), ("safeties", ["S", "SS", "FS"], "d")):
            tm, pc, val = ("posteam", "offense_pct", "adj_posteam") if side == "o" else ("defteam", "defense_pct", "adj_defteam")
            x = sn[sn.position.isin(ps)]
            G = {k: v.sort_values("wk") for k, v in off.groupby(["season", tm])}
            rows = []
            for (s, t, q), v in x.groupby(["season", "team", "pfr_player_id"]):
                if (s, t) not in G or (v[pc] >= 0.6).sum() < 4:
                    continue
                o = G[(s, t)]
                sh = o.game_id.map(dict(zip(v.game_id, v[pc], strict=True))).fillna(0).to_numpy()
                pr = pd.Series(sh).shift(1).rolling(3, min_periods=2).mean().to_numpy()
                reg = (sh >= 0.6)
                run = np.zeros(len(sh), bool)
                for i in range(1, len(sh)):
                    run[i] = sh[i] == 0 and (run[i - 1] or pr[i] >= 0.6)
                bef = np.r_[run[1:] & ~run[:-1], False] & (sh > 0)
                e = o[val].to_numpy() * (1 if side == "o" else -1)
                qbs = o.passer_player_id.to_numpy() if side == "o" else np.zeros(len(o))
                for z in np.unique(qbs):
                    i = qbs == z
                    base = i & reg & ~bef
                    for kind, m in (("out", run), ("before", bef)):
                        if base.sum() >= 3 and (m & i).any():
                            a, b = (m & i).sum(), base.sum()
                            rows.append((kind, s, t, q, e[base].mean() - e[m & i].mean(), a * b / (a + b), a))
            y = pd.DataFrame(rows, columns=["kind", "s", "t", "q", "d", "w", "a"])
            o, B = y[y.kind == "out"], y[y.kind == "before"]
            (l1, d1), (l2, d2) = wavg(o), wavg(B)
            print(f"{lab}: out {l1}; the game before {l2}; left {(o.w * o.d).sum() / o.w.sum() - (B.w * B.d).sum() / B.w.sum():+.2f} ({np.quantile(d1 - d2, 0.05):+.2f} to {np.quantile(d1 - d2, 0.95):+.2f})", flush=True)
            for j in {"defensive linemen": ["rush", "run"], "linebackers": ["rush", "run"], "cornerbacks": ["cover"], "safeties": ["cover"]}.get(lab, []):
                m = np.array([(a, b) in tops[j] for a, b in zip(o.s, o.q, strict=True)])
                (a, da), (b, db) = wavg(o[m]), wavg(o[~m], 2)
                print(f"     top third at {j}: {a}; the rest {b}; gap {np.median(da - db):+.2f} ({np.quantile(da - db, 0.05):+.2f} to {np.quantile(da - db, 0.95):+.2f})", flush=True)
    if part == "movers":
        P = T.load(2009, 2024)
        pos = pd.concat([pd.read_parquet(glob.glob(f"{D}rosters/season={s}/*.parquet")[0], columns=["season", "gsis_id", "position"]) for s in range(2009, 2025)]).dropna().drop_duplicates(["season", "gsis_id"])
        u = P[P.receiver_player_id.notna()].merge(pos[pos.position == "WR"], left_on=["season", "receiver_player_id"], right_on=["season", "gsis_id"])
        u["q"], u["v"] = u.receiver_player_id, u.epa - u.groupby("season").epa.transform("mean")
        g = u.groupby(["season", "posteam", "q"]).v.agg(["sum", "size"]).reset_index()
        main = g.sort_values("size").groupby(["season", "q"]).tail(1)
        nx = {(r.season, r.q): r for r in main.rename(columns={"sum": "sm", "size": "nn"}).itertuples()}
        rows = []
        for (s, q), r in nx.items():
            y = nx.get((s + 1, q))
            if r.nn < 40 or y is None or y.nn < 30:
                continue
            o = g[(g.posteam == r.posteam) & g.season.isin([s - 1, s]) & (g.q != q)]
            rows.append((s, q, r.posteam, y.posteam, r.sm, r.nn, o["sum"].sum(), o["size"].sum(), y.sm / y.nn, y.nn))
        d = pd.DataFrame(rows, columns=["s", "q", "old", "new", "a", "n", "o", "no", "y", "ny"])
        d = d.assign(w=0.0, nw=1.0)
        fe = lambda d: d.assign(r=d.a / (d.n + 200), t=d.o / (d.no + 200))  # noqa: E731
        mv, st, sd = d[d.old != d.new], d[d.old == d.new], u.v.std()
        for sh in (0.0, 0.5, 0.9):
            out = []
            for k in range(20):
                rg = np.random.default_rng(k)
                n, S, Q = len(mv), 0.11 * np.sqrt(1 - sh), 0.11 * np.sqrt(sh)
                q, t = rg.normal(0, S, n), rg.normal(0, Q, n)
                x = mv.assign(a=mv.n * (q + t) + rg.normal(0, sd * np.sqrt(mv.n)), o=mv.no * t + rg.normal(0, np.sqrt(sd**2 * mv.no + (S * mv.no) ** 2 / 5)), y=q + rg.normal(0, Q, n) + rg.normal(0, sd / np.sqrt(mv.ny)))
                out.append(T.judge(fe(x), k, 300))
            print(f"made-up, team part {sh:.0%}: gain {np.mean([o[0] for o in out]):+.2f}%", {v: sum(o[-1] == v for o in out) for v in ("held", "unclear", "failed")}, flush=True)
        for lab, x in (("DECIDES receivers who moved", mv), ("stayed", st)):
            g_, lo, hi, b, beat, v = T.judge(fe(x))
            print(f"{lab}: {len(x)} pairs, error removed {g_:+.2f}% ({lo:+.2f} to {hi:+.2f}), weights own {b[0]:+.2f} team's part {b[1]:+.2f}, beats {beat} of 19: {v}", flush=True)
