# ruff: noqa: E501, I001
"""N24 g2, I612: the plain twin of F594. The passer's and the receivers' own earlier depth of target beside context-live's air-yards
expectation (the situation trees' mean). Bets and design calls: N24_g2_bets.md. Tests 2019-2024, walk-forward least squares.
Run from pcf/ with PYTHONPATH=src PCF_DATA_DIR=<main checkout data>."""
from n24_g2_common import Out, c, pl, np, HERE

from d12_common import plant_check, score
from pcf.experts.context_live import back, models, plays, run
from pcf.experts.voe import data as VD
from pcf.experts.voe import values as V

out = Out("n24_g2_i612")
# ---- the expectation: situation trees, saved frame for 2023-24, refit by season for 2017-22
o = back.outcome("air_yards_exp")
bd = back.load(range(2016, 2025))
parts = []
for s in range(2017, 2023):
    train = run.training_rows(bd, o, s)
    test = o.rows(bd.filter(c("season") == s))
    parts.append(test.select("game_id", "play_id", "y").with_columns(exp=models.fit(run.with_weights(train, s), o, plays.SITUATION, "trees").predict(test)["mean"]))
sv = pl.scan_parquet(run.cache_dir() / "backtest" / "air_yards_exp.parquet").filter(c("season") <= 2024).select("game_id", "play_id", "y", exp=c("2-situation-trees:mean")).collect()
E = pl.concat(parts + [sv]).with_columns(c("play_id").cast(pl.Int64))
out(f"expectation rows {E.height:,} (2017-2022 refit by season; 2023-2024 saved)")

# ---- priors from the previous season
d = VD.load()
p = pl.scan_parquet(VD.cache_dir() / "outcomes.parquet").filter(c("season") <= 2024).collect()
pa = p.filter((c("pass") == 1) & (c("sack") == 0) & c("air_yards").is_not_null())
qb = pa.group_by("passer_player_id", "season").agg(n=pl.len(), dep=c("air_yards").mean()).filter(c("n") >= 50).with_columns(season=c("season") + 1).rename({"passer_player_id": "gsis_id", "dep": "qb_dep"}).select("gsis_id", "season", "qb_dep")
rc = pa.filter(c("receiver_player_id").is_not_null()).group_by("receiver_player_id", "season").agg(n=pl.len(), dep=c("air_yards").mean()).filter(c("n") >= 15).with_columns(season=c("season") + 1).rename({"receiver_player_id": "gsis_id", "dep": "rc_dep"}).select("gsis_id", "season", "rc_dep")
on = V.on_with_plays(pa.select("game_id", "play_id", "season", "week", "posteam", "defteam", "resid", "sresid", "play_type", "pass", "air_yards"), d["on_field"]) if False else None
off = d["on_field"].filter((c("side") == "offense") & c("group").is_in(["WR", "TE", "RB"])).select("game_id", "play_id", "gsis_id")
base = pa.select("game_id", "play_id", "season", "passer_player_id", "air_yards")
roster = base.select("game_id", "play_id", "season").join(off, on=["game_id", "play_id"]).join(rc, on=["gsis_id", "season"], how="left")
rdep = roster.group_by("game_id", "play_id").agg(rc_dep=c("rc_dep").mean(), rc_n=c("rc_dep").count())
df = (base.join(qb.rename({"gsis_id": "passer_player_id"}), on=["passer_player_id", "season"], how="left").join(rdep, on=["game_id", "play_id"], how="left")
      .join(E.select("game_id", "play_id", "exp"), on=["game_id", "play_id"]).filter(c("season").is_between(2017, 2024)))
# league fill: the previous season's league mean of each column, from the prior tables (no later information)
lg = {col: (t.group_by("season").agg(m=c(col).mean())) for col, t in (("qb_dep", qb), ("rc_dep", rc))}
for col in ("qb_dep", "rc_dep"):
    df = df.join(lg[col].rename({"m": f"{col}_lg"}), on="season", how="left").with_columns(c(col).fill_null(c(f"{col}_lg"))).drop(f"{col}_lg")
df = df.drop_nulls(["qb_dep", "rc_dep", "exp"]).rename({"air_yards": "y"}).with_columns(c("game_id").alias("gid")).sort("gid", "play_id")
out(f"plays {df.height:,}; mean air yards {df['y'].mean():.2f}; with a prior for the passer {qb.height} passer-seasons, receivers {rc.height} receiver-seasons")
out(f"  the priors alone: r with air yards, passer {np.corrcoef(df['qb_dep'], df['y'])[0, 1]:+.3f}, receivers {np.corrcoef(df['rc_dep'], df['y'])[0, 1]:+.3f}; expectation {np.corrcoef(df['exp'], df['y'])[0, 1]:+.3f}")
tests = range(2019, 2025)
out("\nBoth new columns beside the expectation:")
r = score(out, "passer's and receivers' earlier depth", df, "y", ["exp"], ["qb_dep", "rc_dep"], tests, "gid")
out("\nThe passer's alone:")
ra = score(out, "passer's earlier depth", df, "y", ["exp"], ["qb_dep"], tests, "gid", copies=False)
out("\nThe receivers' alone:")
rb = score(out, "receivers' earlier depth", df, "y", ["exp"], ["rc_dep"], tests, "gid", copies=False)
plant_check(out, df, "y", ["exp"], ["rc_dep", "qb_dep"], tests, "gid")
neg = sum(v < 0 for v in r["by_season"].values())
out(f"\nPASS RULE (gain above 0 with the interval above 0, above the best copy, at most 1 of 6 seasons negative): {'YES' if r['clear'] and neg <= 1 else 'no'} ({neg} negative seasons)")
out.save()
