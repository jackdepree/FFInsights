"""Writes the finished stack as one file, so the gate can weigh its four pieces together: the value
is r4d's and the three stages are r1e's, r3f's and r4b's values, each made by that file's own code."""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIECES = {"d": "r4d_earn_pooled", "a": "r1e_yards", "f": "r3f_over_role", "b": "r4b_defense_out"}

parts = []
for tag, name in PIECES.items():
    src = (HERE / f"{name}.py").read_text(encoding="utf-8")
    src = src[src.index("import polars"):].replace("import polars as pl\n", "").replace("c = pl.col\n", "")
    src = src.replace("USE_STAGES = False\n", "")
    for fn in re.findall(r"^def (\w+)\(", src, flags=re.M):
        src = re.sub(rf"(?<![\w.\"']){fn}\(", f"{fn}_{tag}(", src)
    parts.append(f"# ---- {name}\n{src.strip()}\n")

text = '''"""The finished stack: the chain on yards, with defense out, with pooled earning, and yards over the role"""

import polars as pl

c = pl.col
USE_STAGES = True

''' + "\n\n".join(parts) + '''

def credit(data):
    keys = ["gsis_id", "season"]
    r = credit_d(data).select(*keys, "value", "sd")
    for k, piece in enumerate((credit_a, credit_f, credit_b), start=1):
        r = r.join(piece(data).select(*keys, c("value").alias(f"stage_{k}")), on=keys, how="left", maintain_order="left")
    return r


def split(data):
    return split_d(data)
'''
(HERE / "stack.py").write_text(text, encoding="utf-8", newline="\n")
