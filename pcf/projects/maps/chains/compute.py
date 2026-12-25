"""Computing columns for nodes.csv: run time, rows used and number of fits, only where stated.

A figure counts when the row's own words state it, or its linked report states it on a line, or
under a heading, that names that id and no other H or I id. A report linked by one row only is read
whole. Everything else stays blank. `*_before` is 1 when the figure was in the pre-test words, or
in the report's last commit before the verdict; 0 when it only appears later."""
import collections
import functools
import posixpath
import re
import subprocess

from history import HERE, ROOT

N = r"(\d+(?:[.,]\d+)?)"
FIGURES = {
    "run_time": [r"\b(?:(?:ran|runs|run) in|took|takes|run ?time(?: of|:| is)?|wall[- ]clock(?: of|:)?) "
                 r"((?:(?:about|under|over|around|less than) |~)?" + N
                 + r"(?:[-–]\d+)?)\s?(seconds?|secs?|s\b|minutes?|min\b|hours?|h\b)"],
    "rows_used": [r"(?<![\d,.+−-])(\d{1,3}(?:,\d{3})+|\d{3,})\s+(rows|plays|player-games|player-seasons|"
                  r"team-games|team-seasons|pairs)\b"],
    "n_fits": [r"(?<![\d,.+−-])(\d{1,3}(?:,\d{3})+|\d+)\s+(?:model\s+)?(fits|refits)\b"],
}
THRESHOLD = re.compile(r"(k of about|k of|at least|at|under|over|fewer than|less than|more than|floor of|minimum of|or)\s*$", re.I)
LINK = re.compile(r"\]\(([^()\s#]+\.(?:md|txt|log))(?:#[^()]*)?\)|`((?:[\w.-]+/)+[\w.-]+\.(?:md|txt|log))`")
ID = re.compile(r"(?<![\w#/])[HI]\d+[a-z]?(?![\w#])")
PROJECTS = "pcf/projects"


def find(text):
    out = collections.defaultdict(list)
    for name, patterns in FIGURES.items():
        for pattern in patterns:
            for m in re.finditer(pattern, text, re.I):
                number, unit = m.group(1), m.group(m.lastindex)
                if name != "run_time" and (THRESHOLD.search(text[:m.start()][-20:])
                                           or re.fullmatch(r"(19|20)\d\d", number)):
                    continue
                out[name].append(f"{number} {unit}")
    return out


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True,
                          encoding="utf8", errors="replace").stdout


@functools.lru_cache(maxsize=None)
def tracked():
    return {f for f in git("ls-tree", "-r", "--name-only", "HEAD", PROJECTS).splitlines()
            if "/exam/" not in f}


def links(text):
    for m in LINK.finditer(text):
        target = (m.group(1) or m.group(2)).replace("\\", "/")
        for base in (PROJECTS, "pcf", ""):
            path = posixpath.normpath(posixpath.join(base, target))
            # the shared lists are not a row's report
            if path in tracked() and not re.fullmatch(PROJECTS + r"/[A-Z_]+\.md", path):
                yield path
                break


@functools.lru_cache(maxsize=None)
def show(sha, path):
    return git("show", f"{sha}:{path}")


@functools.lru_cache(maxsize=None)
def commits(path):
    return [(int(ts), sha) for sha, ts in
            (l.split() for l in git("log", "--format=%H %at", "HEAD", "--", path).splitlines())]


def lines_for(text, node, only):
    """The report's lines that are about this row."""
    if only:
        return text.splitlines()
    out, section = [], False
    for line in text.splitlines():
        ids = set(ID.findall(line))
        if node.startswith("F"):
            ids |= set(re.findall(r"(?<![\w#/])F\d+(?![\w#])", line))
        if line.startswith("#"):
            section = ids == {node}
        if ids == {node} or (section and not ids - {node}):
            out.append(line)
    return out


def add(nodes):
    linked = {n["id"]: sorted(set(links(" ".join(
        (n["pre_words"], n["latest_text"], n["verdict_words"], n["source"]))))) for n in nodes}
    users = collections.Counter(p for paths in linked.values() for p in paths)
    for n in nodes:
        found = collections.defaultdict(dict)          # figure -> value -> (known before, where)

        def keep(text, before, where):
            for name, values in find(text).items():
                for v in values:
                    if v not in found[name] or before > found[name][v][0]:
                        found[name][v] = (before, where)

        keep(n["pre_words"], 1, "row")
        keep(n["latest_text"] + " | " + n["verdict_words"], 0, "row")
        for path in linked[n["id"]]:
            only = users[path] == 1
            keep("\n".join(lines_for(show("HEAD", path), n["id"], only)), 0, path)
            # a time stated for a whole run covers every row that links it, or the ids its line lists
            for line in show("HEAD", path).splitlines():
                if not ID.search(line) or n["id"] in ID.findall(line):
                    for v in find(line).get("run_time", []):
                        found["run_time"].setdefault(f"whole run: {v}", (0, path))
            if n["verdict_ts"]:
                earlier = [sha for ts, sha in commits(path) if ts < int(n["verdict_ts"])]
                if earlier:
                    keep("\n".join(lines_for(show(earlier[0], path), n["id"], only)), 1, path)
        for name in FIGURES:
            values = found.get(name, {})
            n[name] = "; ".join(values)
            n[name + "_before"] = str(min(b for b, _ in values.values())) if values else ""
        n["compute_source"] = "; ".join(dict.fromkeys(
            w for name in FIGURES for _, w in found.get(name, {}).values()))
