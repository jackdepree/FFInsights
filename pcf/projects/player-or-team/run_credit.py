# ruff: noqa: E501
"""Who earns a run: back, blockers, quarterback, caller fitted together (CREDIT_DEEPER_RULES.md, A).
Parts: build | real cap|epa | team cap | half lo|hi | plant equal|ceo|noqb | gravity."""

import glob
import sys

import numpy as np
import polars as pl
from scipy import linalg, optimize, sparse

D = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/"
OUT = "C:/Users/jacka/AppData/Local/Temp/claude/s/363979214344/scratchpad/runs.parquet"
c = pl.col
PARTS = ["back", "line", "qb", "caller"]
CEO = np.array([0.30, 0.45, 0.10, 0.15])


def rd(d, s, cols=None):
    return pl.read_parquet(glob.glob(f"{D}raw/nflverse/{d}/season={s}/*.parquet")[0], columns=cols)


def build():
    out = []
    for s in range(2016, 2025):
        p = rd("pbp", s, ["game_id", "play_id", "season", "season_type", "week", "posteam", "defteam", "play_type", "epa", "yards_gained", "down", "ydstogo", "yardline_100", "shotgun", "two_point_attempt", "aborted_play", "qb_kneel", "rusher_player_id", "passer_player_id"]).with_columns(c("play_id").cast(pl.Int64), c("season").cast(pl.Int32), c("epa", "yards_gained", "down", "ydstogo", "yardline_100", "shotgun", "two_point_attempt", "aborted_play", "qb_kneel").cast(pl.Float64)).filter(c("season_type") == "REG")
        ros = rd("rosters", s, ["gsis_id", "position"]).drop_nulls().unique("gsis_id")
        db = p.filter(c("passer_player_id").is_not_null()).group_by("game_id", "posteam", qb="passer_player_id").len().sort("len", "qb")
        run = p.filter((c("play_type") == "run") & c("rusher_player_id").is_not_null() & c("epa").is_not_null())
        qr = run.group_by("game_id", qb="rusher_player_id").agg(qr=pl.len())
        st = db.group_by("game_id", "posteam", maintain_order=True).last().drop("len").join(qr, on=["game_id", "qb"], how="left").with_columns(c("qr").fill_null(0))
        st = st.with_columns(oth=(c("qr").sum().over("qb") - c("qr")) / (pl.len().over("qb") - 1), g=pl.len().over("qb"))
        part = rd("participation", s, ["nflverse_game_id", "play_id", "offense_players"]).select(game_id="nflverse_game_id", play_id=c("play_id").cast(pl.Int64), on="offense_players")
        r = run.filter((c("two_point_attempt").fill_null(0) == 0) & (c("aborted_play").fill_null(0) == 0) & (c("qb_kneel").fill_null(0) == 0) & c("down").is_not_null()).join(ros.rename({"gsis_id": "rusher_player_id"}), on="rusher_player_id").filter(c("position").is_in(["RB", "FB", "HB"])).drop("position")
        r = r.join(part, on=["game_id", "play_id"]).join(st, on=["game_id", "posteam"])
        bl = ros.filter(c("position").is_in(["OL", "T", "G", "C", "OT", "OG", "TE", "FB"]))["gsis_id"].to_list()
        big = ros.filter(c("position").is_in(["OL", "T", "G", "C", "OT", "OG"]))["gsis_id"].to_list()
        on = r["on"].str.split(";")
        r = r.with_columns(bl=on.list.set_intersection(pl.Series([bl]))) if False else r.with_columns(bl=pl.Series([[x for x in v if x in B] for v in on.to_list()] if (B := set(bl)) else []), nol=pl.Series([sum(x in G for x in v) for v in on.to_list()] if (G := set(big)) else []))
        out.append(r.filter(c("nol") >= 5).drop("on"))
    r = pl.concat(out)
    k = pl.read_parquet(D + "interim/coordinators/coordinators.parquet").select(posteam="team", season=c("season").cast(pl.Int32), hc="head_coach", oc="oc")
    q = pl.read_parquet(D + "interim/play_caller/posteriors.parquet").filter(c("unit") == "off").select(posteam="team", season=c("season").cast(pl.Int32), p="p_coordinator")
    k = k.join(q, on=["posteam", "season"], how="left").with_columns(caller=pl.when(c("oc").is_null() | (c("p").fill_null(1) < 0.5)).then(c("hc")).otherwise(c("oc")).str.to_lowercase())
    r = r.join(k.select("posteam", "season", "caller"), on=["posteam", "season"], how="left")
    r.write_parquet(OUT)
    print(r.height, "runs;", r["caller"].null_count(), "without a caller;", r.select(c("rusher_player_id", "qb", "caller").n_unique()).row(0), "backs, QBs, callers")


def one_hot(v):
    u, i = np.unique(v, return_inverse=True)
    return sparse.csr_matrix((np.ones(len(i)), (np.arange(len(i)), i)), shape=(len(i), len(u)))


def rare(v, k):
    u, i, n = np.unique(v, return_inverse=True, return_counts=True)
    return np.where(n[i] < k, "rare", v)


class Fit:
    """Random effects by restricted likelihood, from cross products only."""

    def __init__(self, r, team=False, extra=None):
        self.n = r.height
        r = r.with_columns(caller=c("caller").fill_null("none"))
        bl = r["bl"].to_list()
        flat = np.array([x for v in bl for x in v])
        row = np.repeat(np.arange(self.n), [len(v) for v in bl])
        u, j = np.unique(rare(flat, 300), return_inverse=True)
        Zs = [one_hot(rare(r["rusher_player_id"].to_numpy().astype(str), 40)), sparse.csr_matrix((np.ones(len(j)), (row, j)), shape=(self.n, len(u))), one_hot(rare(r["qb"].to_numpy().astype(str), 60)), one_hot(r["caller"].to_numpy().astype(str)), one_hot((r["defteam"] + r["season"].cast(pl.String)).to_numpy().astype(str))]
        if team:
            Zs.append(one_hot((r["posteam"] + r["season"].cast(pl.String)).to_numpy().astype(str)))
        self.Z = Zs
        self.k = np.array([np.asarray(z.multiply(z).sum(1)).mean() - (np.asarray(z.mean(0)) ** 2).sum() for z in Zs])
        g = r["ydstogo"].clip(1, 20).to_numpy()
        y = r["yardline_100"].to_numpy()
        cell = r["down"].cast(pl.Int64).cast(pl.String).to_numpy() + "|" + np.digitize(g, [2, 3, 5, 8, 10, 11]).astype(str)
        X = [one_hot(cell), one_hot(r["season"].to_numpy())[:, 1:], one_hot(np.digitize(y, [3, 6, 11, 21, 50, 80, 95]))[:, 1:], sparse.csr_matrix(r["shotgun"].fill_null(0).to_numpy()[:, None]), one_hot(np.minimum(r["bl"].list.len().to_numpy(), 8))[:, 1:]]
        if extra is not None:
            X.append(sparse.csr_matrix(extra[:, None]))
        self.X = sparse.hstack(X).tocsr()
        W = sparse.hstack([self.X, *Zs]).tocsr()
        self.W, self.p = W, self.X.shape[1]
        self.C = (W.T @ W).toarray()
        self.at = np.repeat(np.arange(len(Zs)), [z.shape[1] for z in Zs])
        self.set(np.asarray(r["y"].to_numpy(), float))

    def set(self, y):
        self.y, self.b, self.yy = y, self.W.T @ y, y @ y
        return self

    def solve(self, sd):
        """-2 log restricted likelihood; sd in units of the leftover luck."""
        d = np.maximum(np.abs(sd), 1e-4)[self.at]
        A = self.C.copy()
        A[np.arange(self.p, len(A)), np.arange(self.p, len(A))] += 1 / d**2
        i = np.arange(self.p)
        A[i, i] += 1e-6
        L = linalg.cholesky(A, lower=True, overwrite_a=True, check_finite=False)
        h = linalg.solve_triangular(L, self.b, lower=True, check_finite=False)
        s2 = (self.yy - h @ h) / (self.n - self.p)
        return (self.n - self.p) * np.log(s2) + 2 * np.log(np.diag(L)).sum() + 2 * np.log(d).sum(), s2, L, h

    def best(self, x0=None):
        x0 = np.r_[0.04, 0.012, 0.03, 0.03, 0.05, [0.03] * (len(self.Z) - 5)] if x0 is None else x0
        r = optimize.minimize(lambda x: self.solve(x)[0], x0, method="Nelder-Mead", options={"maxfev": 220, "xatol": 1e-3, "fatol": 0.02, "initial_simplex": np.vstack([x0, x0 + np.diag(x0 * 0.6)])})
        return np.abs(r.x)

    def shares(self, sd):
        v = np.atleast_2d(sd)[:, :4] ** 2 * self.k[:4]
        return v / v.sum(1, keepdims=True)

    def draws(self, x, n, seed=0):
        rg, cur, out = np.random.default_rng(seed), self.solve(x)[0], []
        step = np.maximum(x, 0.01) * 0.28
        ok = 0
        for _ in range(n):
            y = np.abs(x + rg.normal(0, step))
            f = self.solve(y)[0]
            if np.log(rg.random()) < (cur - f) / 2:
                x, cur, ok = y, f, ok + 1
            out.append(x)
        return np.array(out[n // 5 :]), ok / n


def say(f, lab, n=1500):
    x = f.best()
    dr, acc = f.draws(x, n)
    s, S = f.shares(x)[0], f.shares(dr)
    sig = np.sqrt(f.solve(x)[1])
    print(lab, f.n, "runs, draws kept %.0f%%" % (100 * acc))
    for i, nm in enumerate(PARTS):
        q = np.quantile(S[:, i], [0.05, 0.95])
        print("   %-7s %3.0f%% (middle of draws %.0f%%, %.0f%% to %.0f%%); one step better adds %.3f" % (nm, 100 * s[i], 100 * np.median(S[:, i]), *100 * q, sig * x[i] * np.sqrt(f.k[i])))
    if len(x) > 5:
        print("   the rest of the team, one step: %.3f" % (sig * x[5] * np.sqrt(f.k[5])))
    b, l, q, k = S.T
    print("   draws: line>back %.2f, back>call %.2f, call>qb %.2f, back>qb %.2f, line>call %.2f, line leads all %.2f, CEO's order %.2f" % ((l > b).mean(), (b > k).mean(), (k > q).mean(), (b > q).mean(), (l > k).mean(), ((l > b) & (l > q) & (l > k)).mean(), ((l > b) & (b > k) & (k > q)).mean()), flush=True)
    return x


if __name__ == "__main__":
    part, arg = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "")
    if part == "build":
        build()
        sys.exit()
    r = pl.read_parquet(OUT)
    r = r.with_columns(y=c("yards_gained").clip(-10, 10) if arg != "epa" else c("epa"))
    if part == "real":
        say(Fit(r), "REAL " + arg)
    if part == "team":
        say(Fit(r, team=True), "with a part for the rest of the team")
    if part == "half":
        m = r["oth"].fill_nan(None).fill_null(0)
        r = r.filter(m >= m.median()) if arg == "hi" else r.filter(m < m.median())
        say(Fit(r), "quarterbacks " + {"hi": "most mobile half", "lo": "least mobile half"}[arg], 1000)
    if part == "gravity":
        r = r.filter(c("oth").is_not_null() & c("oth").is_not_nan())
        z = r["oth"].to_numpy()
        print("one step more of a runner = %.1f runs a game" % z.std())
        for lab in ("epa", "yards_gained"):
            f = Fit(r.with_columns(y=c(lab)), extra=(z - z.mean()) / z.std())
            x = f.best()
            _, s2, L, h = f.solve(x)
            b = linalg.solve_triangular(L.T, h, check_finite=False)
            e = np.zeros(len(b))
            e[f.p - 1] = 1
            se = np.sqrt(s2) * np.linalg.norm(linalg.solve_triangular(L, e, lower=True, check_finite=False))
            print("gravity,", lab, "%+.4f a carry (%+.4f to %+.4f)" % (b[f.p - 1], b[f.p - 1] - 1.645 * se, b[f.p - 1] + 1.645 * se), flush=True)
    if part == "plant":
        f = Fit(r)
        rg = np.random.default_rng(7)
        sh = {"equal": np.full(4, 0.25), "ceo": CEO, "noqb": np.array([0.35, 0.45, 0.0, 0.20])}[arg]
        sig = 3.6
        tot = 0.30**2
        got = []
        for _ in range(8):
            y = rg.normal(0, sig, f.n) + f.Z[4] @ rg.normal(0, 0.2, f.Z[4].shape[1])
            for i in range(4):
                y += f.Z[i] @ rg.normal(0, np.sqrt(tot * sh[i] / f.k[i]), f.Z[i].shape[1])
            got.append(f.shares(f.set(y).best())[0])
        got = 100 * np.array(got)
        print("made-up", arg, {p: "true %.0f found %.0f (%.0f to %.0f)" % (100 * t, g.mean(), g.min(), g.max()) for p, t, g in zip(PARTS, sh, got.T, strict=True)}, flush=True)
