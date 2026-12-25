"""rank_input.csv for the difficulty ranking (stage 1b), and the leak check on it.

One row per hunch or idea with pre-test text: a random key, the kind, and the claim's own pre-test
words with no id, date, odds, status, source or result. rank_key.csv maps keys back to ids."""
import collections
import csv
import random
import re

from build_nodes import collect, plain
from history import HERE, write_csv

CLAIM = {"hunch": ("The usual way", "Our bet", "How it was tested"), "idea": ("Idea", "How we'd know")}
FIELD = re.compile(r"(?:^| \| )(Project|The usual way|Our bet|How it was tested|Idea|Source|How we'd know|Status): ")
MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
ONE = r"(?:[\w.-]+#|(?<![\w#]))(?:[HIFPW]\d+[a-z]?|#?R\d+)(?![\w#])"
JOIN = r"(?:\s?(?:,|and|to|-|–|/|with|or)\s?(?:and )?)"
IDS = re.compile(rf"(?:\b(?:idea|hunch|finding|findings|ideas|hunches)\s+)?{ONE}(?:{JOIN}{ONE})*", re.I)
ODDS = [r"\b(?:I am|I'm|I'd say|I would say)\s+(?:about |maybe |like )?\d{1,3}\s?(?:%|percent)"
        r"(?:\s?(?:confident|sure|confidence))?(?:\s(?:that|in|on))?",
        r"\bmy (?:odds|confidence)\b[^.;]{0,25}?\d{1,3}\s?%(?:\sthat)?",
        r"\b\d{1,3}\s?% (?:confident|confidence|sure)(?:\s(?:that|in))?",
        r"\b(?:Claude|Opus|Sonnet)\b[,:]? \d{1,3}\s?%", r"\b(?:low|medium|high) confidence\b",
        # the CEO's confidence said inside a quote
        r"\b(?:I am|I'm|I would(?: also)? be|I'd(?: also)? be|my)\b[^,.:;\"]{0,40}?\bconfiden(?:t|ce)\b(?: that| in)?",
        r"\bprobably a \d{1,3}\s?% chance(?: that)?", r"[;,]\s*a method push, no confidence given"]
# from here on a field reports what was already seen
SEEN = re.compile(r"\*{0,2}\b(?:Seen (?:20\d\d-\d\d-\d\d, )?(?:first|before|after)\b|First run\b|First look\b|Looked at\b|Result:|Found:|Update:|So far\b).*", re.S)


# a sentence saying a version was already run, with what it gave
TRIED = re.compile(r"[^.]*\bwas tried 20\d\d-\d\d-\d\d\b.*?\)")


def claim_of(words, kind):
    parts = FIELD.split(words)
    fields = dict(zip(parts[1::2], parts[2::2]))
    return [(f, fields[f]) for f in CLAIM[kind] if fields.get(f, "").strip() not in ("", "—", "-")]


def scrub(text):
    t = TRIED.sub("", SEEN.sub("", text))
    t = re.sub(r"\[`?[^\]]*\.(?:md|py|txt|csv|yaml|log)[^\]]*`?\]\([^)]*\)", "a file", t)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"^\s*(?:`[^`]*`\s*)+", "", t)                       # the origin tags
    t = re.sub(r"`[^`\s]*(?:/|\.(?:md|py|txt|csv|yaml|log))[^`\s]*`", "a file", t)
    t = re.sub(r"[\w./-]+\.(?:md|py|txt|csv|yaml|log)\b", "a file", t)
    for pattern in ODDS:
        t = re.sub(pattern, "", t, flags=re.I)
    t = re.sub(r"\b(?:run|commit) [0-9a-f]{6,}\b", "a run", t)
    t = re.sub(r"\bdecisions? \d{3,4}(?:, calls? [\d–-]+)?", "a decision", t, flags=re.I)
    t = re.sub(r"\b(?:dream, )?retro[- ]?\d+(?:'s)?\b", "a retro", t, flags=re.I)
    t = re.sub(r"\b(?:[Nn]ight )?batch(?:es)? [ND]\d+[a-z]?\b|\b[ND]\d{1,2}[a-z]?(?:'s)?\b", "a batch", t)
    t = re.sub(rf"\b20\d\d-\d\d-\d\d\b|\b{MONTH} \d{{1,2}},? 2026\b|\b\d{{1,2}} {MONTH} 2026\b", "", t)
    t = IDS.sub("an earlier result", t)
    t = re.sub(r"an earlier result(?:(?:\s?[,;/]\s?|\s(?:and|with|or)\s)an earlier result)+", "earlier results", t)
    t = re.sub(r"\*\*|`", "", t)
    t = re.sub(r"\(\s*[,;:]?\s*\)", "", t)
    t = re.sub(r"\s+([,.;:)])", r"\1", t)
    t = re.sub(r"([,;:])(?:\s*[,;:])+", r"\1", t)
    return re.sub(r"\s{2,}", " ", t).strip(" ,;:|")


def words(t):
    return re.findall(r"[a-z0-9%+.−-]+", plain(t).lower())


def grams(t, n=8):
    w = words(t)
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


CHECKS = {
    "id": r"(?<![\w])[HIF]\d+\b",
    "date": r"\b2026-\d\d|\b(?:November|December) \d",
    "odds": r"\bconfiden|\bodds are\b|\d\s?% sure",
    "verdict word": r"\b(?:held|failed|killed|graduated|unclear|verdict|proposed)\b",
    "seen note": r"\bSeen\b|\bfirst run\b|\bfirst look\b|\btoo noisy\b|\bcame back\b|\balready (?:shows|found|read)\b",
    "signed result": r"(?<![\w(])[+−]\d+(?:\.\d+)?\s?%",
    "copies": r"\bbeats? (?:all )?\d+ (?:of \d+ )?(?:shuffled )?copies\b",
}


def main():
    nodes = [n for n in csv.DictReader(open(HERE / "nodes.csv", encoding="utf8")) if n["no_pretest_text"] == "0"]
    rows, keys, hits, shared = [], [], collections.defaultdict(list), []
    empty = 0
    owned, _, _ = collect()
    grew = []
    used = set()
    rng = random.SystemRandom()
    for n in nodes:
        claim = claim_of(n["pre_words"], n["kind"])
        text = " | ".join(f"{f}: {s}" for f, v in claim if (s := scrub(v)))
        if not text:
            empty += 1
            continue
        key = None
        while key is None or key in used:
            key = f"r{rng.randrange(16 ** 6):06x}"
        used.add(key)
        rows.append({"key": key, "kind": n["kind"], "words": text})
        keys.append({"key": key, "id": n["id"]})
        for name, pattern in CHECKS.items():
            if re.search(pattern, text, re.I):
                hits[name].append((key, n["id"]))
        raw = " ".join(v for _, v in claim)
        first = next((v[3] for v in owned[n["id"]] if v[3]["identity"] and v[3]["pre"]), None)
        early = " ".join(first["pre"].get(f, "") for f in CLAIM[n["kind"]]) if first else ""
        # words the result shares that the claim didn't have when the row was first written
        new = (grams(raw) & grams(n["verdict_words"])) - grams(early)
        if new and grams(text) & new:
            shared.append((key, n["id"]))
        if len(words(raw)) > len(words(early)) + 15:
            grew.append(n["id"])
    rng.shuffle(rows)
    write_csv("rank_input.csv", ["key", "kind", "words"], rows)
    write_csv("rank_key.csv", ["key", "id"], sorted(keys, key=lambda k: k["key"]))
    print("rows", len(rows), dict(collections.Counter(r["kind"] for r in rows)), "empty", empty)
    print("8 words shared with the result and not in the first version:", len(shared), [i for _, i in shared][:40])
    print("claim grew 15+ words after first version:", len(grew))
    for name in CHECKS:
        print(name, len(hits[name]), [i for _, i in hits[name]][:40])


if __name__ == "__main__":
    main()
