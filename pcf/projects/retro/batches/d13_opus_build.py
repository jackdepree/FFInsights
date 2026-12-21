"""D13 Opus: build and cache the shared frames. Run first."""
from d13_opus_common import frames
pr, f4 = frames()
print(pr.shape, f4.shape, pr["season"].min(), pr["season"].max())
print(f4.select(c := __import__("polars").col("dv").is_not_null().mean()))
print(pr.head(3)); print(f4.head(3))
