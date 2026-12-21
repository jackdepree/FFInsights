# ruff: noqa: E501, I001
"""I907: Spearman-Brown for coach traits (D13_opus_bets.md). Run from pcf/ with PYTHONPATH=src."""
from d13_opus_common import *  # noqa: F403  (seal() runs on import)
from d13_opus_common import Out, c, frames, SEED, COPIES, DRAWS, np, pl, S
from pcf.experts.coaching_choices import card as K

o = Out("d13_opus_i907")
pr, f4 = frames()
pr, f4 = pr.filter(c("p").is_not_null()), f4.filter(c("p").is_not_null() & c("dv").is_not_null())
TRAITS = ["proe", "readability", "goe", "dv"]
MINS = {"full": (200, 30), "half": (100, 15)}


def dv_table(f, y, unit_dv):
    return (f.with_columns(_d=pl.Series(unit_dv)).group_by("unit", "season", "game_id").agg(v=c("_d").sum())
            .group_by("unit", "season").agg(dv=c("v").mean()))


def traits(pr, f4, ypr=None, yf4=None, dvv=None, mod=None):
    """One row per unit-season: proe, readability, goe, dv (centred within the season)."""
    mins = MINS["half" if mod is not None else "full"]
    a, b = pr, f4
    yp, yf, dd = ypr, yf4, dvv if dvv is not None else f4["dv"].to_numpy()
    if mod is not None:
        mp, mf = (pr["week"] % 2 == mod).to_numpy(), (f4["week"] % 2 == mod).to_numpy()
        a, b = pr.filter(pl.Series(mp)), f4.filter(pl.Series(mf))
        yp = None if ypr is None else ypr[mp]
        yf = None if yf4 is None else yf4[mf]
        dd = dd[mf]
    t1 = S.profile(a, "unit", yp).filter(c("n") >= mins[0]).select("unit", "season", proe="oe", readability="surprise")
    t2 = S.profile(b, "unit", yf).filter(c("n") >= mins[1]).select("unit", "season", goe="oe")
    t3 = dv_table(b, yf, dd)
    t = t1.join(t2, on=["unit", "season"]).join(t3, on=["unit", "season"])
    return t.with_columns([(c(m) - c(m).mean().over("season")).alias(m) for m in TRAITS])


def rr(a, b):
    ok = np.isfinite(a) & np.isfinite(b)
    return float(np.corrcoef(a[ok], b[ok])[0, 1]) if ok.sum() > 4 else float("nan")


def windows(t, m, k):
    """(mean of k seasons, mean of the next k) for each unit window; also the unit of each."""
    d = {(u, s): v for u, s, v in t.select("unit", "season", m).iter_rows()}
    A, B, U = [], [], []
    for (u, s) in d:
        seq = [d.get((u, s + j)) for j in range(2 * k)]
        if all(x is not None for x in seq):
            A.append(np.mean(seq[:k])); B.append(np.mean(seq[k:])); U.append(u)
    return np.array(A), np.array(B), np.array(U)


def measure(full, odd, even, ks=(1, 2, 3)):
    """Per trait: split-half r, rho1, and for each k: (forecast, seen, windows)."""
    h = odd.join(even, on=["unit", "season"], suffix="_e")
    out = {}
    for m in TRAITS:
        r = rr(h[m].to_numpy(), h[f"{m}_e"].to_numpy())
        rho1 = 2 * r / (1 + r)
        row = {"r_half": r, "rho1": rho1}
        for k in ks:
            A, B, U = windows(full, m, k)
            row[k] = (k * rho1 / (1 + (k - 1) * rho1), rr(A, B), len(A))
        out[m] = row
    return out


def world(ypr=None, yf4=None, dvv=None):
    return traits(pr, f4, ypr, yf4, dvv), traits(pr, f4, ypr, yf4, dvv, 1), traits(pr, f4, ypr, yf4, dvv, 0)


def show(res, label):
    o(f"\n{label}")
    o(f"{'trait':<12}{'half r':>8}{'rho1':>7} | " + " | ".join(f"k={k}: law  seen  n" for k in (1, 2, 3)))
    for m in TRAITS:
        r = res[m]
        o(f"{m:<12}{r['r_half']:>8.2f}{r['rho1']:>7.2f} | " + " | ".join(f"      {r[k][0]:+.2f} {r[k][1]:+.2f} {r[k][2]:>3}" for k in (1, 2, 3)))


# ---- real
full, odd, even = world()
real = measure(full, odd, even)
o(f"unit-seasons: {full.height} (full), {odd.height}/{even.height} (odd/even weeks); seasons {full['season'].min()}-{full['season'].max()}")
show(real, "REAL (forecast = Spearman-Brown law; seen = r of k-season mean against the next k)")
o("\ngaps (law minus seen):")
for m in TRAITS:
    o(f"  {m}: " + ", ".join(f"k={k} {real[m][k][0] - real[m][k][1]:+.2f}" for k in (1, 2, 3)))

# interval of each gap: units resampled (windows and halves together)
def boot_gap(m, k, draws=500):
    A, B, U = windows(full, m, k)
    h = odd.join(even, on=["unit", "season"], suffix="_e")
    hu = h["unit"].to_numpy(); hm, he = h[m].to_numpy(), h[f"{m}_e"].to_numpy()
    units = np.unique(np.concatenate([U, hu]))
    iu = {u: np.where(U == u)[0] for u in units}; ih = {u: np.where(hu == u)[0] for u in units}
    rng = np.random.default_rng(SEED)
    gaps = []
    for _ in range(draws):
        pick = units[rng.integers(0, len(units), len(units))]
        a = np.concatenate([iu[u] for u in pick]); b = np.concatenate([ih[u] for u in pick])
        r = rr(hm[b], he[b]); rho = 2 * r / (1 + r)
        gaps.append(k * rho / (1 + (k - 1) * rho) - rr(A[a], B[a]))
    return np.nanquantile(gaps, [0.05, 0.95])
o("\nintervals (90%, coaches' units resampled) of law minus seen:")
for m in TRAITS:
    o(f"  {m}: " + ", ".join(f"k={k} {boot_gap(m, k)[0]:+.2f} to {boot_gap(m, k)[1]:+.2f}" for k in (1, 2)))

ok_by = {m: all(abs(real[m][k][0] - real[m][k][1]) <= 0.10 for k in (1, 2)) for m in TRAITS}
o(f"\nPASS RULE: within 0.10 at k=1 and k=2: {ok_by}; traits passing {sum(ok_by.values())} of 4 (need 3): {sum(ok_by.values()) >= 3}")

# ---- null: 19 signal-free copies
rng = np.random.default_rng(SEED)
cops = []
for i in range(COPIES):
    ypr = S.draw(pr, None, rng)
    yf = S.draw(f4, None, rng)
    d = f4.select("v_fg", "v_punt", "usual", "dv_go", "share_fg")
    fg = rng.random(d.height) < d["share_fg"].fill_null(0).to_numpy()
    kick = np.where(fg, d["v_fg"].to_numpy(), d["v_punt"].to_numpy()) - d["usual"].to_numpy()
    dvv = np.where(yf > 0.5, d["dv_go"].to_numpy(), np.nan_to_num(kick))
    cops.append(measure(*world(ypr, yf, dvv), ks=(1, 2)))
o("\nNULL (19 signal-free copies): forecast and seen carry, mean (min to max)")
for m in TRAITS:
    for k in (1, 2):
        fc = [x[m][k][0] for x in cops]; sn = [x[m][k][1] for x in cops]
        o(f"  {m} k={k}: forecast {np.nanmean(fc):+.2f} ({np.nanmin(fc):+.2f} to {np.nanmax(fc):+.2f}); seen {np.nanmean(sn):+.2f} ({np.nanmin(sn):+.2f} to {np.nanmax(sn):+.2f})")

# ---- W37: a coach effect, constant over a coach's seasons, with 30% of the season-level spread
def plant_world(seed, share=0.3):
    r = np.random.default_rng(seed)
    out = []
    ys = []
    for df in (pr, f4):
        n = df.group_by("unit", "season").agg(n=pl.len(), v=(c("p") * (1 - c("p"))).mean())
        noise = float((n["v"] / n["n"]).mean())            # sampling variance of a unit-season's rate over expected
        tau = np.sqrt(share / (1 - share) * noise)
        units = df["unit"].unique().to_list()
        a = dict(zip(units, r.normal(0, tau, len(units))))
        p2 = np.clip(df["p"].to_numpy() + np.array([a[u] for u in df["unit"].to_list()]), 0.001, 0.999)
        ys.append((r.random(df.height) < p2).astype(float))
    return ys
plants = []
for k in range(5):
    ypr, yf = plant_world(SEED + 500 + k)
    d = f4.select("v_fg", "v_punt", "usual", "dv_go", "share_fg")
    r = np.random.default_rng(SEED + 900 + k)
    fg = r.random(d.height) < d["share_fg"].fill_null(0).to_numpy()
    kick = np.where(fg, d["v_fg"].to_numpy(), d["v_punt"].to_numpy()) - d["usual"].to_numpy()
    dvv = np.where(yf > 0.5, d["dv_go"].to_numpy(), np.nan_to_num(kick))
    plants.append(measure(*world(ypr, yf, dvv), ks=(1, 2)))
o("\nW37 (planted coach effect with 30% of the season-level spread, constant over seasons): proe and goe carry it")
bad = []
for m in ("proe", "goe"):
    for k in (1, 2):
        gaps = [abs(x[m][k][0] - x[m][k][1]) for x in plants]
        o(f"  {m} k={k}: forecast {np.mean([x[m][k][0] for x in plants]):+.2f}, seen {np.mean([x[m][k][1] for x in plants]):+.2f}; mean |gap| {np.mean(gaps):.3f} (draws {min(gaps):.3f} to {max(gaps):.3f})")
        bad.append(np.mean(gaps))
o(f"  half-r reliability measured: proe rho1 {np.mean([x['proe']['rho1'] for x in plants]):.2f}, goe {np.mean([x['goe']['rho1'] for x in plants]):.2f} (planted 0.30)")
o(f"  plant recovered within 0.05 at k=1 and k=2 for both: {max(bad) <= 0.05} (max mean gap {max(bad):.3f})")
o.save()
