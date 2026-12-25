"""Read every committed version of a shared list and yield its table rows.

Reads git history only. No football data."""
import csv
import difflib
import re
import subprocess
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ROW = re.compile(r"^\|\s*\**([HIF]\d+[a-z]?)\**\s*\|")
SEP = re.compile(r"^\|[-: |]+\|$")


def cells(line):
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def versions(name):
    """[(timestamp, date, commit, text)] oldest first, plus the file at HEAD."""
    path = f"pcf/projects/{name}.md"

    def git(args, stdin=None):
        return subprocess.run(["git", "-C", str(ROOT), *args], input=stdin,
                              capture_output=True, check=True).stdout

    # Author time, so a rebase or merge doesn't move a row's date.
    log = git(["log", "--full-history", "--format=%H %at %as", "HEAD", "--", path])
    commits = [l.split() for l in log.decode().splitlines()]
    raw = git(["cat-file", "--batch"],
              "".join(f"{c[0]}:{path}\n" for c in commits).encode())
    out, i = [], 0
    for sha, at, day in commits:
        j = raw.index(b"\n", i)
        head = raw[i:j].split()
        if head[-1] == b"missing":
            i = j + 1
            continue
        size = int(head[2])
        out.append((int(at), day, sha[:8], raw[j + 1:j + 1 + size].decode("utf8")))
        i = j + 2 + size
    out.sort(key=lambda v: v[0])
    return out, git(["show", f"HEAD:{path}"]).decode("utf8")


def tables(text):
    """Yield (section, header, cells, line) for every table row."""
    section, header, lines = "", None, text.splitlines()
    for k, line in enumerate(lines):
        if line.startswith("#"):
            section, header = line.lstrip("# "), None
        elif line.startswith("|"):
            if k + 1 < len(lines) and SEP.match(lines[k + 1].strip()):
                header = cells(line)
            elif not SEP.match(line.strip()):
                yield section, header, cells(line), line


def id_rows(text):
    for section, header, cs, line in tables(text):
        m = ROW.match(line)
        if m:
            yield m.group(1), section, header, cs


@lru_cache(maxsize=None)
def norm(s):
    return re.sub(r"\W+", " ", s.lower()).strip()[:300]


@lru_cache(maxsize=None)
def similar(a, b):
    return difflib.SequenceMatcher(None, norm(a), norm(b), autojunk=False).ratio()


def write_csv(name, fields, rows):
    with open(HERE / name, "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(rows)
