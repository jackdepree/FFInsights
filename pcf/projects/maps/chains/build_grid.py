"""Stage 1 of PLAN.md: grid.csv, one row a cell, from CONSISTENCY.md and FINDINGS.md.

A cell with no number or statement stays empty; nothing is filled in or worked out."""
import collections
import re

from build_nodes import CITE, plain, subject
from history import tables, versions, write_csv

# column -> the table headers that answer it (lower case, start of header)
COLUMNS = {
    "repeat_within": ("week r", "week-to-week r", "split half", "split-half r", "game split", "game to game",
                      "reliability"),
    "repeat_next": ("season r", "season to season", "season-to-season r", "repeat (season to season)",
                    "stayers r"),
    "follows_mover": ("movers", "kept", "players who changed teams", "when he moves"),
    "belongs_to": ("owner",),
    "forecasts": ("predicts", "helps", "vs the average"),
}
CANONICAL = list(COLUMNS)
NUMBER = r"[-+−]?\d*\.?\d+%?"
EMPTY = re.compile(r"^(|—|-|–|n/a|in the finding|not (tested|measured)( apart| yet)?\.?|see `?CONSISTENCY.*)$", re.I)
# Numbers a cell states under another column's header, by their own label.
LABELLED = {"repeat_within": r"split[- ]half(?: r)? (%s)" % NUMBER,
            "repeat_next": r"season to season (?:r )?(%s)" % NUMBER,
            "follows_mover": r"(?:moved|kept|movers(?: keep| r)?) (%s)(?: \(([^()]*)\))?" % NUMBER}


def number(raw):
    """(value, interval, rows) exactly as written; blank when the cell opens with words."""
    t = re.sub(r"^(?:season |week )?r (?=[-+−]?\d*\.?\d)", "", plain(raw))
    m = re.match(r"(%s)(?![\w/])(?!\.\d)(?!\s?[–/-]\s?\d)(?!\s+of\s+\d)" % NUMBER, t)
    value = m.group(1).replace("−", "-") if m else ""
    interval, rows = "", ""
    if m:
        par = re.match(r"\s*\(([^()]*)\)", t[m.end():])
        if par:
            inside = par.group(1)
            if re.fullmatch(r"\d+", inside):
                rows = inside
            elif re.match(r"(90%% )?%s ?(–|-|to)" % NUMBER, inside):
                interval = inside.replace("−", "-")
    n = re.search(r"\(?([\d,]+) (pairs|movers|player-seasons|team-seasons)", t)
    return value, interval, rows or (n.group(1).replace(",", "") if n else "")


def column_of(header):
    h = header.lower()
    return next((c for c, starts in COLUMNS.items() if h.startswith(starts)), None)


def parts_of(stat, raw):
    """'Share, QB / RB' with '0.4 / 0.2' is two stats; otherwise one."""
    head, _, tail = stat.rpartition(", ")
    names = tail.split(" / ")
    values = re.split(r" / ", raw)
    if head and len(names) > 1 and len(values) == len(names) and all(number(v)[0] for v in values):
        return [(f"{head}, {n}", v) for n, v in zip(names, values)]
    return None


def consistency_rows(text):
    for section, header, cs, _ in tables(text):
        if not header or header[0] in ("Output",):
            continue
        d = list(zip(header, cs))
        names = [v for h, v in d if h.lower().startswith(("measure", "defensive rate"))]
        if not names:
            continue
        stat = plain(names[0])
        named = {h.lower(): v for h, v in d}
        made = named.get("what it is", "")
        owner = named.get("owner") or named.get("level") or named.get("group") or ""
        whose = plain(owner) or subject(f"{stat} {made}")
        ids = [m.group(0) for _, v in d for m in CITE.finditer(v)]
        source = " ".join(dict.fromkeys([plain(named.get("project") or named.get("from") or "")] + ids)).strip()
        found = collections.defaultdict(list)
        for h, v in d:
            col = column_of(h)
            if col:
                found[col].append((h, v))
        for h, v in d:
            if h.lower().startswith("verdict"):
                m = re.search(r"trait (of|for) the \**([\w-]+)", v)
                if m and "belongs_to" not in found:
                    found["belongs_to"].append((h, "the " + m.group(2)))
                m = re.search(r"owner: ([^;(|]+)|\btrait, ((?:partly |mostly )?(?:his\b|the \w+'s\b)[^;(|]*)",
                              plain(v))
                if m and "belongs_to" not in found:
                    found["belongs_to"].append((h, (m.group(1) or m.group(2)).strip()))
        if "repeats" in named and not EMPTY.match(plain(named["repeats"])):
            found["repeat_unlabelled"].append(("Repeats", named["repeats"]))
        for h, v in d:
            m = re.search(r"carries to a new team \(r (%s)" % NUMBER, plain(v))
            if m and not found["follows_mover"]:
                found["follows_mover"] = [(h, m.group(1))]
        for col, pattern in LABELLED.items():
            if any(not EMPTY.match(plain(v)) and (col != "follows_mover" or number(v)[0]) for _, v in found[col]):
                continue
            for h, v in d:
                m = re.search(pattern, plain(v))
                if m and h.lower().split()[0] not in ("measure", "note", "what"):
                    ci = f" ({m.group(2)})" if m.lastindex and m.lastindex > 1 and m.group(2) else ""
                    found[col] = [(h, m.group(1) + ci)]
                    break
        yield {"table": "CONSISTENCY", "section": section, "stat": stat, "whose": whose,
               "made_of": made, "source": source, "found": found}


def finding_rows(text):
    for section, header, cs, line in tables(text):
        m = re.match(r"^\|\s*(F\d+[a-z]?)\s*\|", line)
        if not m or len(cs) < 6:
            continue
        head = re.match(r"\s*\*\*(.+?)\*\*", cs[1])
        stat = plain(head.group(1) if head else cs[1])
        found = collections.defaultdict(list)
        repeat, predicts = cs[3], cs[4]
        for col, pattern in LABELLED.items():
            hit = re.search(pattern, plain(repeat), re.I)
            if hit:
                ci = f" ({hit.group(2)})" if hit.lastindex and hit.lastindex > 1 and hit.group(2) else ""
                found[col] = [("Consistent?", hit.group(1) + ci)]
        hit = re.search(r"\bmovers\b(?: keep)?[ (]{1,2}(%s)" % NUMBER, plain(cs[1]))
        if hit and "follows_mover" not in found:
            found["follows_mover"] = [("Finding", hit.group(1))]
        if not set(found) - {"follows_mover"} and not EMPTY.match(plain(repeat)):
            found["repeat_unlabelled"] = [("Consistent?", repeat)]
        found["forecasts"] = [("Predicts what, by how much", predicts)]
        yield {"table": "FINDINGS", "section": section, "stat": stat, "whose": plain(cs[2]) or "unknown",
               "made_of": "", "source": m.group(1), "found": found}


def cells_of(row):
    for col in CANONICAL + [c for c in row["found"] if c not in CANONICAL]:
        entries = [(h, v) for h, v in row["found"].get(col, []) if not EMPTY.match(plain(v))]
        for h, v in entries or [("", "")]:
            for stat, raw in parts_of(row["stat"], v) or [(row["stat"], v)]:
                value, interval, rows = number(raw)
                pairs = next((x for x in row.get("pairs", []) if x), "")
                whose = row["whose"]
                if stat != row["stat"]:      # one stat of 'QB / RB / receiving'
                    whose = subject(stat.rpartition(", ")[2])
                yield {"table": row["table"], "section": row["section"], "stat": stat, "whose": whose,
                       "made_of": row["made_of"], "column": col, "value": value, "interval": interval,
                       "rows": rows or pairs, "source_id": row["source"] or row["section"], "date": "", "header": h, "text": raw}


def main():
    out = []
    for name, reader in (("CONSISTENCY", consistency_rows), ("FINDINGS", finding_rows)):
        history, now = versions(name)
        first = {}
        for _, day, _, text in history:
            for row in reader(text):
                for c in cells_of(row):
                    first.setdefault((c["stat"], c["column"], c["text"]), day)
                    first.setdefault((c["stat"], c["column"]), day)
        pairs = {}
        for section, header, cs, _ in tables(now):
            d = dict(zip(header or [], cs))
            if d.get("Pairs", "").replace(",", "").isdigit():
                pairs[section, plain(cs[0])] = d["Pairs"].replace(",", "")
        for row in reader(now):
            row["pairs"] = [pairs.get((row["section"], row["stat"]), "")]
            for c in cells_of(row):
                if c["text"]:
                    c["date"] = first.get((c["stat"], c["column"], c["text"]), "")
                else:
                    c["rows"] = ""
                out.append(c)
    write_csv("grid.csv", list(out[0]), out)
    for name in ("CONSISTENCY", "FINDINGS"):
        g = [c for c in out if c["table"] == name]
        print(name, "cells", len(g), "stats", len({(c["section"], c["stat"], c["source_id"]) for c in g}),
              "blank", sum(not c["text"] for c in g), "with a number", sum(bool(c["value"]) for c in g),
              "with interval", sum(bool(c["interval"]) for c in g), "with rows", sum(bool(c["rows"]) for c in g))
        for col in CANONICAL + ["repeat_unlabelled"]:
            h = [c for c in g if c["column"] == col]
            print("   ", col, "filled", sum(bool(c["text"]) for c in h), "number", sum(bool(c["value"]) for c in h),
                  "blank", sum(not c["text"] for c in h))


if __name__ == "__main__":
    main()
