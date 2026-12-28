# ruff: noqa: E501
"""Price the pass plays and split them into parts (RULES.md). No outcome is compared."""

import common as C

q = C.price()
q.write_parquet(C.OUT / "priced.parquet")
print(q.height, "pass plays;", q["targeted"].sum(), "targeted")
