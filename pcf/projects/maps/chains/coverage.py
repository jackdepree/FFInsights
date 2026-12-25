"""What grid.csv's filled cells cover: stats, questions, positions and eras. Counts and names only.

Eras aren't a grid column: they're the season ranges the source row itself states."""
import collections
import csv
import re

from history import HERE, tables, versions

POSITIONS = {"QB": r"\bqbs?\b|quarterback|passer", "RB": r"\brbs?\b|running back|runner|\bbacks\b",
             "WR": r"\bwrs?\b|receiver", "TE": r"\btes?\b|tight end", "OL": r"\bol\b|offensive line|lineman|linemen",
             "DL": r"\bdl\b|pass rush", "LB": r"\bi?o?lbs?\b|linebacker", "DB": r"\bdbs?\b|\bcbs?\b|corner|safet",
             "K/P": r"\bkicker|\bpunter|\bk\b|\bp\b", "coach": r"coach|coordinator|play.?caller",
             "team or unit": r"\bteams?\b|offense|defense|unit"}
ERA = re.compile(r"(?<!\d)((?:19|20)\d\d)\s?[-–]\s?((?:19|20)\d\d)(?![-\d])|(?<!\d)((?:19|20)\d\d)(\+| on\b)")


def main():
    grid = [c for c in csv.DictReader(open(HERE / "grid.csv", encoding="utf8")) if c["text"]]
    rows = {}
    for name in ("CONSISTENCY", "FINDINGS"):
        for section, header, cs, line in tables(versions(name)[1]):
            key = cs[0] if name == "FINDINGS" else re.sub(r"[*`]", "", cs[0]).strip()
            rows.setdefault((name, key), []).append(line + " " + section)
    every = {"stats": set(), "questions": set(), "positions": set(), "eras": set()}
    for name in ("CONSISTENCY", "FINDINGS"):
        g = [c for c in grid if c["table"] == name]
        print(name, "filled cells", len(g), "stat names", len({c["stat"].lower() for c in g}))
        print("  questions", dict(collections.Counter(c["column"] for c in g)))
        pos = collections.Counter()
        eras, none = collections.Counter(), 0
        for c in g:
            text = (c["whose"] + " " + c["stat"]).lower()
            hit = [p for p, pat in POSITIONS.items() if re.search(pat, text)]
            pos.update(hit or ["not said"])
            every["positions"].update(hit)
            every["stats"].add(c["stat"].lower())
            every["questions"].add(c["column"].replace("repeat_unlabelled", "repeat_within"))
            key = c["source_id"] if name == "FINDINGS" else c["stat"]
            found = {f"{a}-{b}" if a else f"{d} on"
                     for line in rows.get((name, key), []) for a, b, d, _ in ERA.findall(line)}
            eras.update(found)
            every["eras"] |= found
            none += not found
        print("  positions", dict(pos.most_common()))
        print("  eras named", len(eras), "cells with none", none)
        print("  most common", [e for e, _ in eras.most_common(10)])
    print("both tables", {k: len(v) for k, v in every.items()})
    print("  starting years", sorted({e[:4] for e in every["eras"]}))
    blank = collections.Counter((c["table"], c["column"]) for c in csv.DictReader(open(HERE / "grid.csv", encoding="utf8"))
                                if not c["text"])
    print("blank", sorted(blank.items()))


if __name__ == "__main__":
    main()
