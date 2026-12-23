"""Where the late-game tell comes from: a leading side's runs and passes in the last 30 seconds of a game,
per game, in version A and in the pool it draws from (2015)."""
import numpy as np
import polars as pl
from data import PASS, RUN
from engine import Pool, simulate
from run import load

c = pl.col
rec, _, ep = load()
ev = simulate(Pool(rec, 2015, ep), np.zeros(60000), seed=3)
for name, d, key in (("pool 2009-2014", rec.filter(c("season").is_between(2009, 2014)), "game_id"), ("A 2015", ev, "sim")):
    x = d.filter(c("half") == 2, c("clock") <= 30, c("sd") > 0, c("kind").is_in([RUN, PASS]))
    print(f"{name}: {x.height / d[key].n_unique():.3f} a game")
