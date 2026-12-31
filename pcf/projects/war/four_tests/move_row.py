"""Move an idea's row out of IDEAS.md's Open table into Killed or Graduated, keeping CRLF.

    python move_row.py I1548 Killed|Graduated "result text" [F-number for graduated]
"""

import sys
from pathlib import Path

path = Path(__file__).resolve().parents[2] / "IDEAS.md"
idea, table, result = sys.argv[1:4]
raw = path.read_bytes().decode("utf-8")
nl = "\r\n" if "\r\n" in raw else "\n"
lines = raw.split(nl)
i = next(k for k, x in enumerate(lines) if x.startswith(f"| {idea} |"))
cell = lines.pop(i).split(" | ")[1]
head = lines.index(f"## {table}")
sep = next(k for k in range(head, len(lines)) if lines[k].startswith("|---"))
lines.insert(sep + 1, f"| {idea} | {cell} | {result} |")
path.write_bytes(nl.join(lines).encode("utf-8"))
print("moved", idea, "to", table)
