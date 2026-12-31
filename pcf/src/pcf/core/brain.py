"""The project's memory, read and written a row at a time (`pcf brain`, decision 0168).

The logs (HUNCHES, IDEAS, FINDINGS) hold over 2,000 long rows. Reading them whole, or editing them with a
one-off script, was the largest avoidable use of tokens (retro 17). Everything here prints little by default.

- recall: `show`, `find`, `start` (what a session should know before it begins), `changed`
- writing: `next` (ids no other chat or branch holds), `add`, `close`
- reflexes: `check` (shape, duplicate ids, lost odds), and `merge` (two versions of a log, row by row)
"""

from __future__ import annotations

import json
import math
import re
import subprocess
import time
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from pcf import config

LOGS = {"H": "HUNCHES.md", "I": "IDEAS.md", "F": "FINDINGS.md"}
ID = re.compile(r"\b([HIF]\d{1,4})\b")
ROW = re.compile(r"^\| ([HIF]\d+) \|")
PIPES = {"H": 14, "F": 9}  # open ideas have 7, closed ideas 4
HUNCH = [
    "date",
    "who",
    "project",
    "usual",
    "bet",
    "ceo",
    "claude",
    "tested",
    "verdict",
    "size",
    "real",
    "pays",
]
IDEA = ["idea", "source", "how", "odds", "status"]
FINDING = ["finding", "level", "consistent", "predicts", "where", "verdict", "source"]
STOP = set(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "has",
        "he",
        "his",
        "in",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "that",
        "the",
        "their",
        "to",
        "was",
        "with",
    ]
)


@dataclass(frozen=True)
class Row:
    id: str
    section: str
    line: str

    @property
    def cells(self) -> list[str]:
        return [c.strip() for c in self.line.strip().strip("|").split("|")]

    @property
    def open(self) -> bool:
        if self.id[0] == "I":
            return self.section == "Open"
        return self.id[0] == "H" and plain(self.cells[9]).lower().startswith("open")

    @property
    def claim(self) -> str:
        return plain(self.cells[5] if self.id[0] == "H" else self.cells[1])

    @property
    def result(self) -> str:
        c = self.cells
        if self.id[0] == "H":
            return plain(c[9]) + (f" Size: {plain(c[10])}" if c[10] else "")
        if self.id[0] == "F":
            return plain(f"{c[4]}. {c[6]}. {c[5]}")
        return plain(f"{c[4]} {c[5]}" if self.section == "Open" else c[-1])


def plain(text: str) -> str:
    """Markdown stripped to its words."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"\s+", " ", re.sub(r"[*`]", "", text)).strip()


def clip(text: str, n: int) -> str:
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def folder() -> Path:
    return config.REGISTRY_FILE.parent


def load(path: Path) -> str:
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def save(path: Path, text: str) -> None:
    """Keeps the file's own line endings."""
    crlf = b"\r\n" in path.read_bytes()
    path.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))


def parse(text: str) -> list[Row]:
    rows, section = [], ""
    for line in text.split("\n"):
        if line.startswith("## "):
            section = line[3:].strip()
        elif m := ROW.match(line):
            rows.append(Row(m[1], section, line))
    return rows


def everything(where: Path | None = None) -> list[Row]:
    base = where or folder()
    return [r for f in LOGS.values() for r in parse(load(base / f))]


# recall


def show(ids: list[str], full: bool = False, where: Path | None = None) -> str:
    rows = everything(where)
    by_id = {r.id: r for r in rows}
    out = []
    for i in (i.upper() for i in ids):
        if i not in by_id:
            out.append(f"{i}: not in the logs")
            continue
        r = by_id[i]
        if full:
            out.append(r.line)
            continue
        state = "open" if r.open else r.section if i[0] == "I" else ""
        files = sorted(set(re.findall(r"\]\(([^)#]+)", r.line)))[:3]
        links = [x for x in dict.fromkeys(ID.findall(r.line)) if x != i]
        cited = [o.id for o in rows if o.id != i and re.search(rf"\b{i}\b", o.line)]
        out.append(f"{i} {state}: {clip(r.claim, 260)}\n  {clip(r.result, 420)}")
        if files:
            out.append("  files: " + ", ".join(files))
        if links or cited:
            out.append(
                f"  points to: {' '.join(links[:8]) or '-'}; pointed to by: {' '.join(cited[:8]) or '-'}"
            )
    return "\n".join(out)


def words(text: str) -> list[str]:
    out = []
    for w in re.findall(r"[a-z0-9][a-z0-9-]+", text.lower()):
        if w not in STOP:
            w = re.sub(r"(ing|ers|er|ed|es|s)$", "", w) if len(w) > 4 else w
            out.append(w)
    return out


def notes(base: Path) -> list[tuple[str, str]]:
    """The other places we keep knowledge, cut into pieces: (where, text)."""
    out = []
    for f in ("KNOWLEDGE.md", "WHAT_NOT_TO_DO.md", "AXIOMS.md", "CONSISTENCY.md"):
        if (base / f).exists():
            out += [(f, x) for x in load(base / f).split("\n") if len(x) > 80]
    for f in sorted((base.parent / "docs" / "decisions").glob("*.md")):
        out.append((f"decisions/{f.name}", load(f)[:1500]))
    return out


def ranked(query: str, texts: list[str]) -> list[tuple[float, int]]:
    """BM25: rare words count more, long rows don't win by being long."""
    docs = [Counter(words(t)) for t in texts]
    size = [sum(d.values()) for d in docs]
    mean = sum(size) / max(len(size), 1) or 1
    seen = Counter(w for d in docs for w in d)
    ask = set(words(query))
    scores = []
    for i, d in enumerate(docs):
        s = sum(
            math.log(1 + (len(docs) - seen[w] + 0.5) / (seen[w] + 0.5))
            * d[w]
            * 2.2
            / (d[w] + 1.2 * (0.25 + 0.75 * size[i] / mean))
            for w in ask
            if w in d
        )
        if s:
            scores.append((s, i))
    return sorted(scores, key=lambda x: (-x[0], x[1]))


def find(
    query: str, kinds: str = "HIFN", n: int = 8, only_open: bool = False, where: Path | None = None
) -> str:
    base = where or folder()
    rows = [r for r in everything(base) if r.id[0] in kinds and (r.open or not only_open)]
    items = [
        (
            r.id + (" open" if r.open else ""),
            f"{r.claim} | {r.result}",
            f"{r.claim} {r.claim} {r.result}",
        )
        for r in rows
    ]
    if "N" in kinds and not only_open:
        items += [(w, plain(t), plain(t)) for w, t in notes(base)]
    hits = ranked(query, [x[2] for x in items])
    lines = []
    for _, i in hits[:n]:
        name, text, _ = items[i]
        claim, _, result = text.partition(" | ")
        lines.append(f"{name}: {clip(claim, 170)}" + (f" => {clip(result, 170)}" if result else ""))
    return (
        "\n".join(lines) + f"\n({len(hits)} rows match; `show ID` for one)"
        if lines
        else "nothing matches"
    )


def start(project: str, about: str = "", where: Path | None = None) -> str:
    """The packet a session reads first, in place of whole logs."""
    from pcf.core import registry

    base = where or folder()
    entry = registry.projects(base / "registry.yaml").get(project, {})
    out = [f"# {project}: {entry.get('status', 'not in the registry')}"]
    if entry.get("depends_on"):
        out.append("reads: " + ", ".join(entry["depends_on"]))
    here = base / project
    pages = (
        sorted(
            here.rglob("*.md"), key=lambda p: (len(p.relative_to(here).parts), -p.stat().st_size)
        )[:8]
        if here.exists()
        else []
    )
    if pages:
        out.append(
            "main pages (thousand tokens): "
            + ", ".join(
                f"{p.relative_to(here).as_posix()} {p.stat().st_size / 4000:.0f}" for p in pages
            )
        )
    topic = f"{project.replace('-', ' ')} {about or entry.get('summary', '')}"
    mine = [
        r for r in everything(base) if r.open and re.search(rf"\b{re.escape(project)}\b", r.line)
    ]
    if mine:
        out.append("open here: " + "; ".join(f"{r.id} {clip(r.claim, 90)}" for r in mine[:8]))
    asked = set(words(topic))
    for page in sorted((base / "topics").glob("*.md")):
        if set(words(page.stem.replace("-", " "))) <= asked:
            out.append(f"read first: topics/{page.name}, what we believe and where we disagree")
    out += ["## What we know", find(topic, "F", 8, where=base)]
    out += ["## What was tried", find(topic, "HI", 6, where=base)]
    out += ["## Decisions and lessons", find(topic, "N", 4, where=base)]
    return "\n".join(out)


def git(*args: str, cwd: Path | None = None) -> str:
    done = subprocess.run(["git", *args], capture_output=True, cwd=cwd or folder(), check=True)
    return done.stdout.decode("utf-8", "replace")


def changed(ref: str) -> str:
    """Rows added, changed or gone since a commit, one short line each (a plain git diff prints them whole)."""
    out = []
    for f in LOGS.values():
        old = {r.id: r for r in parse(git("show", f"{ref}:./{f}").replace("\r\n", "\n"))}
        new = {r.id: r for r in parse(load(folder() / f))}
        for i, r in new.items():
            if i not in old:
                out.append(f"+ {i}: {clip(r.claim, 110)}")
            elif old[i].line != r.line:
                moved = f" ({old[i].section} -> {r.section})" if old[i].section != r.section else ""
                out.append(f"~ {i}{moved}: {clip(r.result, 110)}")
        out += [f"- {i}: {clip(r.claim, 110)}" for i, r in old.items() if i not in new]
    return "\n".join(out) or "no row changed"


# writing


def id_book() -> Path:
    """Handed-out ids, in git's shared folder, so every worktree on this computer sees them at once."""
    common = Path(git("rev-parse", "--git-common-dir").strip())
    return (common if common.is_absolute() else folder() / common) / "pcf-ids.json"


def used(prefix: str) -> int:
    """The highest number in this folder's files or on any unmerged branch."""
    if prefix == "D":
        names = [p.name for p in (folder().parent / "docs" / "decisions").glob("*.md")]
        spot, pattern = "../docs/decisions", r"decisions/(\d{4})-"
        top = max((int(n[:4]) for n in names if n[:4].isdigit()), default=0)
    else:
        spot, pattern = LOGS[prefix], rf"\| {prefix}(\d+) \|"
        top = max((int(r.id[1:]) for r in parse(load(folder() / spot))), default=0)
    branches = git("for-each-ref", "--no-merged=HEAD", "--format=%(refname)", "refs/heads").split()
    for b in branches:
        try:
            text = (
                git("ls-tree", "--name-only", "--full-name", b, spot + "/")
                if prefix == "D"
                else git("grep", "-hoE", rf"^\| {prefix}[0-9]+ \|", b, "--", spot)
            )
        except subprocess.CalledProcessError:
            continue
        top = max([top, *map(int, re.findall(pattern, text))])
    return top


def take(prefix: str, n: int = 1, who: str = "", book: Path | None = None) -> list[str]:
    """Reserve the next n ids. A lock file stops two sessions taking the same ones."""
    book = book or id_book()
    lock = book.with_suffix(".lock")
    for _ in range(100):
        try:
            lock.touch(exist_ok=False)
            break
        except FileExistsError:
            time.sleep(0.1)
    else:
        raise TimeoutError(f"{lock} is held; delete it if no session is using it")
    try:
        held = json.loads(book.read_text()) if book.exists() else []
        first = 1 + max([used(prefix), *(h["last"] for h in held if h["kind"] == prefix)])
        held.append(
            {
                "kind": prefix,
                "first": first,
                "last": first + n - 1,
                "who": who,
                "on": time.strftime("%Y-%m-%d"),
            }
        )
        book.write_text(json.dumps(held, indent=1))
    finally:
        lock.unlink()
    return [f"{first + i:04d}" if prefix == "D" else f"{prefix}{first + i}" for i in range(n)]


def cell(text: object) -> str:
    return re.sub(r"\s+", " ", str(text)).replace("|", "/").strip()


def insert(text: str, section: str, line: str) -> str:
    """After the last table row of a section."""
    lines = text.split("\n")
    at = next(i for i, x in enumerate(lines) if x.startswith("## ") and x[3:].strip() == section)
    last = None
    for i in range(at + 1, len(lines)):
        if lines[i].startswith("## "):
            break
        if lines[i].startswith("|"):
            last = i
    if last is None:
        raise ValueError(f"no table under {section!r}")
    lines.insert(last + 1, line)
    return "\n".join(lines)


def add(kind: str, item: dict, where: Path | None = None) -> str:
    """Add an idea or a finding. Hunches are the CEO's, so their confidence must be there."""
    base = where or folder()
    prefix = kind[0].upper()
    fields = {"I": IDEA, "F": FINDING, "H": HUNCH}[prefix]
    if missing := [f for f in fields if f not in item and not (prefix == "H" and f in HUNCH[7:])]:
        raise ValueError(f"missing: {', '.join(missing)}")
    if prefix == "I" and not re.search(r"\d+%", item["odds"]):
        raise ValueError("an idea needs odds, a middle and a range before its test")
    if prefix == "I" and "home" not in item["status"].lower():
        raise ValueError("an idea needs a home: a build or a batch (W17)")
    path = base / LOGS[prefix]
    text = load(path)
    i = item.get("id") or take(prefix, who="add")[0]
    if any(r.id == i for r in parse(text)):
        raise ValueError(f"{i} is already used")
    empty = {"verdict": "open"}
    line = f"| {i} | " + " | ".join(cell(item.get(f, empty.get(f, ""))) for f in fields) + " |"
    if prefix == "I":
        section = "Open"
    else:
        rows = parse(text)
        section = rows[-1].section
    save(path, insert(text, section, line))
    return i


def close(
    i: str, outcome: str, verdict: str, real: str = "", pays: str = "", where: Path | None = None
) -> str:
    """Close an idea (held, failed or unclear) or a hunch, keeping its odds and the tally right."""
    base = where or folder()
    path = base / LOGS[i[0]]
    text = load(path)
    row = next((r for r in parse(text) if r.id == i), None)
    if row is None or not row.open:
        raise ValueError(f"{i} isn't open")
    if outcome not in ("held", "failed", "unclear"):
        raise ValueError("outcome is held, failed or unclear")
    verdict = cell(verdict)
    if i[0] == "I":
        odds = re.search(r"\d+%", row.cells[4])
        if odds and "odds" not in verdict.lower():
            verdict += f" Odds {odds[0]}."
        text = text.replace(row.line + "\n", "", 1)
        text = insert(
            text,
            "Graduated" if outcome == "held" else "Killed",
            f"| {i} | {row.cells[1]} | {verdict} |",
        )
    else:
        if '"' not in verdict:
            raise ValueError("a hunch closes on the CEO's words: quote their reply (W39)")
        c = row.cells
        c[9], c[11], c[12] = verdict, cell(real) or c[11], cell(pays) or c[12]
        text = text.replace(row.line, "| " + " | ".join(c) + " |", 1)
        m = re.search(r"^\| CEO \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|$", text, re.M)
        if not m:
            raise ValueError("no tally row")
        n = dict(zip(("held", "failed", "unclear", "open"), map(int, m.groups()), strict=True))
        n[outcome] += 1
        n["open"] -= 1
        text = text.replace(m[0], "| CEO | " + " | ".join(str(v) for v in n.values()) + " |", 1)
    save(path, text)
    return f"{i} closed: {outcome}"


# reflexes


def check(where: Path | None = None) -> list[str]:
    """What is wrong with the logs. Empty when nothing is."""
    from pcf.core import registry

    base = where or folder()
    out = []
    for prefix, f in LOGS.items():
        rows = parse(load(base / f))
        out += [
            f"{f}: {i} appears {n} times" for i, n in Counter(r.id for r in rows).items() if n > 1
        ]
        for r in rows:
            # old closed ideas kept their open shape, so 4 to 7 pipes pass there
            want = (
                [PIPES[prefix]] if prefix in PIPES else [7] if r.section == "Open" else [4, 5, 6, 7]
            )
            if r.line.count("|") not in want:
                out.append(f"{f}: {r.id} has {r.line.count('|')} pipes, not {want[0]}")
            if prefix == "I" and r.open and not re.search(r"\d+%|low|medium|high|—|-", r.cells[4]):
                out.append(f"{f}: {r.id} is open with no odds")
    rows = parse(load(base / LOGS["H"]))
    m = re.search(r"^\| CEO \| \d+ \| \d+ \| \d+ \| (\d+) \|$", load(base / LOGS["H"]), re.M)
    n_open = sum(r.open for r in rows)
    if m and int(m[1]) != n_open:
        out.append(f"HUNCHES.md: the tally says {m[1]} open, the rows say {n_open}")
    registry.projects(base / "registry.yaml")
    return out


def merge_rows(base: str, theirs: str, ours: str) -> tuple[str, list[str]]:
    """Take the other side's row changes into ours. Returns the new text and every clash or non-row change."""
    b, t, o = ({(r.section, r.id): r.line for r in parse(x)} for x in (base, theirs, ours))
    text, trouble = ours, []
    for k in b.keys() - t.keys():
        if k in o and o[k] != b[k]:
            trouble.append(f"{k[1]}: they removed it, we changed it")
        elif k in o:
            text = text.replace(o[k] + "\n", "", 1)
    left = {r.id for r in parse(text)}
    for k, line in t.items():
        if k in b and line != b[k]:
            if k not in o or o[k] not in (b[k], line):
                trouble.append(f"{k[1]}: both changed it")
            else:
                text = text.replace(o[k], line, 1)
        elif k not in b and o.get(k) != line:
            if k in o or k[1] in left:
                trouble.append(f"{k[1]}: both added it")
            else:
                text = insert(text, k[0], line)
    other = [[x for x in s.split("\n") if not ROW.match(x)] for s in (base, theirs)]
    if other[0] != other[1]:
        trouble.append("text outside the rows changed on their side; look at it by hand")
    return text, trouble


def merge(branch: str, write: bool = False) -> str:
    """Bring a branch's log rows into this folder's files."""
    fork = git("merge-base", "HEAD", branch).strip()
    out: dict[str, list[str]] = defaultdict(list)
    for f in LOGS.values():
        base, theirs = (git("show", f"{r}:./{f}").replace("\r\n", "\n") for r in (fork, branch))
        ours = git("show", f"HEAD:./{f}").replace("\r\n", "\n")
        text, trouble = merge_rows(base, theirs, ours)
        out[f] = trouble or ["clean"]
        if write and not any("both" in x or "we changed" in x for x in trouble):
            save(folder() / f, text)
    return "\n".join(f"{f}: {x}" for f, xs in out.items() for x in xs)


def parser(p) -> None:
    c = p.add_subparsers(dest="brain_command", required=True)
    s = c.add_parser("show", help="one or more rows, short, with what they connect to")
    s.add_argument("ids", nargs="+")
    s.add_argument("--full", action="store_true")
    s = c.add_parser("find", help="search hunches, ideas, findings, lessons and decisions")
    s.add_argument("query", nargs="+")
    s.add_argument("--kinds", default="HIFN", help="H hunches, I ideas, F findings, N notes")
    s.add_argument("-n", type=int, default=8)
    s.add_argument("--open", action="store_true", dest="only_open")
    s = c.add_parser("start", help="what a session should know before it begins")
    s.add_argument("project")
    s.add_argument("about", nargs="*")
    s = c.add_parser("next", help="reserve the next free ids")
    s.add_argument("kind", choices=[*"HIFD"])
    s.add_argument("n", nargs="?", type=int, default=1)
    s.add_argument("--for", dest="who", required=True)
    s = c.add_parser("add", help="add rows from JSON on standard input (one object or a list)")
    s.add_argument("kind", choices=["idea", "finding", "hunch"])
    s = c.add_parser("close", help="close an idea or a hunch")
    s.add_argument("id")
    s.add_argument("outcome", choices=["held", "failed", "unclear"])
    s.add_argument("verdict")
    s.add_argument("--real", default="")
    s.add_argument("--pays", default="")
    s = c.add_parser("changed", help="rows changed since a commit")
    s.add_argument("ref")
    c.add_parser("check", help="what is wrong with the logs")
    s = c.add_parser("merge", help="bring a branch's log rows in, row by row")
    s.add_argument("branch")
    s.add_argument("--write", action="store_true")


def run(args) -> int:
    import sys

    k = args.brain_command
    if k == "show":
        print(show(args.ids, args.full))
    elif k == "find":
        print(find(" ".join(args.query), args.kinds, args.n, args.only_open))
    elif k == "start":
        print(start(args.project, " ".join(args.about)))
    elif k == "next":
        print(" ".join(take(args.kind, args.n, args.who)))
    elif k == "add":
        items = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        print(" ".join(add(args.kind, x) for x in (items if isinstance(items, list) else [items])))
    elif k == "close":
        print(close(args.id.upper(), args.outcome, args.verdict, args.real, args.pays))
    elif k == "changed":
        print(changed(args.ref))
    elif k == "merge":
        print(merge(args.branch, args.write))
    elif k == "check":
        trouble = check()
        print("\n".join(trouble) or "the logs are sound")
        return int(bool(trouble))
    return 0
