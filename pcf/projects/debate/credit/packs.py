"""Split the record into the debate's evidence packs by each row's written verdict.

held.md: what held. failed.md: what failed or added nothing. unseen.md: what we couldn't settle (both sides get it).
Run from pcf/: python projects/debate/credit/packs.py
"""
import re
from collections import Counter
from pathlib import Path

P = Path("projects")
OUT = P / "debate" / "credit"
UNSEEN = r"unclear|couldn.?t (see|be seen)|can.?t (see|be seen|be tested)|cannot|unsettled|not clear|inconclusive|too small to see|small sample|mixed"
FAILED = r"failed|killed|no gain|adds nothing|ignore|\bnull\b|\btie[sd]?\b|doesn.?t pay|not shown|doesn.?t hold|wrong|refuted|reversed|\bno\b"
HELD = r"held|holds|clear here|real|strong|settled|ships|graduated|suggestive|discovery|\buse\b|wired|works|confirmed"


def side(verdict: str) -> str:
    # "Real, no gain" says a null is real: it belongs with what failed.
    v = verdict.lower()
    if re.match(r"[\s*]*(held|real)\b", v) and not re.search(r"no gain|null|doesn.?t pay|a tie|adds nothing|failed", v[:120]):
        return "held"
    if re.search(UNSEEN, v[:120]):
        return "unseen"
    if re.search(FAILED, v[:120]):
        return "failed"
    return "held" if re.search(HELD, v) else "unseen"


def cut(s: str, n: int) -> str:
    s = re.sub(r"\]\([^)]*\)", "]", s.strip()).replace("[", "").replace("]", "")
    return s if len(s) <= n else s[: n - 3].rsplit(" ", 1)[0] + "..."


packs = {"held": [], "failed": [], "unseen": []}
count = Counter()
for line in (P / "FINDINGS.md").read_text(encoding="utf-8").splitlines():
    if re.match(r"\| F\d+ ", line):
        f = line.split("|")
        s = side(f[7])
        count["findings", s] += 1
        packs[s].append(f"- {f[1].strip()} {cut(f[2], 330)} Effect: {cut(f[5], 170)} Verdict: {cut(f[7], 90)}")
for line in (P / "HUNCHES.md").read_text(encoding="utf-8").splitlines():
    if re.match(r"\| H\d+ ", line):
        f = line.split("|")
        if re.match(r"[\s*]*open", f[10].lower()):
            continue
        s = side(f[10])
        count["hunches", s] += 1
        packs[s].append(f"- {f[1].strip()} {cut(f[6], 260)} Evidence: {cut(f[11], 230)} Verdict: {cut(f[10], 70)}")
section = ""
for line in (P / "IDEAS.md").read_text(encoding="utf-8").splitlines():
    if line.startswith("#"):
        section = line.lower()
    f = line.split("|")
    if re.match(r"\| I\d+ ", line) and len(f) == 5 and ("killed" in section or "graduated" in section):
        s = "failed" if "killed" in section else "held"
        if s == "failed" and re.search(r"couldn.?t (see|be seen)|can.?t (see|be seen)", line.lower()):
            s = "unseen"
        count["ideas", s] += 1
        packs[s].append(f"- {f[1].strip()} {cut(f[2], 240)} Result: {cut(f[3], 200)}")
names = {"held": "What held", "failed": "What failed or added nothing", "unseen": "What we could not settle"}
for k, rows in packs.items():
    (OUT / f"{k}.md").write_text(
        f"# {names[k]}\n\nMade by `packs.py` from FINDINGS, HUNCHES and IDEAS by each row's written verdict. Shortened rows.\n\n"
        + "\n".join(rows) + "\n", encoding="utf-8")
print(dict(count))
