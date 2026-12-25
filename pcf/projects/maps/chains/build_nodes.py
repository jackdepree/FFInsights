"""Stage 1 of PLAN.md: nodes.csv and edges.csv from the lists' git history.

Run: python build_nodes.py. Prints counts only, never an outcome by any trait."""
import collections
import re

import compute
from history import HERE, ROOT, id_rows, norm, similar, versions, write_csv

LISTS = {"H": ("HUNCHES", "hunch"), "I": ("IDEAS", "idea"), "F": ("FINDINGS", "finding")}
SAME, MOVED = 0.35, 0.8   # similarity: same row reworded; same text under a new id
REWRITTEN = {"F650", "I141", "I63"}   # read by hand: the same row, rewritten past the threshold


def plain(s):
    return re.sub(r"[*`]|_(?=\W|$)|(?<=\W)_", "", s).strip()


def no_parens(s):
    while True:
        t = re.sub(r"\([^()]*\)|\[[^\[\]]*\]", "", s)
        if t == s:
            return t
        s = t


# ---------------------------------------------------------------- one row version
def parse_row(kind, section, header, cs):
    """identity text, pre-test fields, whether a result is written, result fields."""
    named = dict(zip(header or [], cs))
    r = {"identity": "", "pre": {}, "odds_ceo": "", "odds_claude": "", "done": False,
         "verdict": "", "real": "", "pays": "", "size": "", "section": section,
         "level": "", "source": "", "project": ""}
    if kind == "H":
        if len(cs) >= 12:
            cols = ["#", "Date", "Who", "Project", "The usual way", "Our bet",
                    "ceo", "claude", "How it was tested", "Verdict", "Size", "Real?", "Pays?"]
        elif len(cs) >= 11:
            cols = ["#", "Date", "Who", "Project", "The usual way", "Our bet",
                    "How it was tested", "Verdict", "Size", "Real?", "Pays?"]
        else:
            cols = ["#", "Date", "Who", "Project", "The usual way", "Our bet",
                    "How it was tested", "Verdict", "Size"]
        d = dict(zip(cols, cs))
        r["identity"] = d.get("Our bet", "")
        r["pre"] = {k: d.get(k, "") for k in ("Project", "The usual way", "Our bet", "How it was tested")}
        r["odds_ceo"], r["odds_claude"] = d.get("ceo", ""), d.get("claude", "")
        r["project"] = d.get("Project", "")
        r["source"] = d.get("Who", "")
        for k in ("verdict", "real", "pays", "size"):
            r[k] = d.get({"verdict": "Verdict", "real": "Real?", "pays": "Pays?", "size": "Size"}[k], "")
        v = plain(r["verdict"]).lower()
        if v in ("", "—", "-", "open"):
            r["done"] = False
        elif v.startswith(("open", "reopened")):
            r["done"] = bool(re.search(r"propos|\bheld\b|failed|unclear|\btie\b|map is built", v))
        else:
            r["done"] = True
    elif kind == "I":
        if section.startswith("Open"):
            r["identity"] = cs[1] if len(cs) > 1 else ""
            if len(cs) >= 6:
                r["pre"] = {"Idea": cs[1], "Source": cs[2], "How we'd know": cs[3], "Status": cs[-1]}
                r["odds_claude"], r["source"] = cs[4], cs[2]
            else:
                r["pre"] = {"Idea": cs[1], "Source": cs[2] if len(cs) > 2 else "",
                            "How we'd know": cs[3] if len(cs) > 3 else "", "Status": cs[-1]}
                r["source"] = cs[2] if len(cs) > 2 else ""
            s = no_parens(plain(cs[-1])).lower()
            s = re.sub(r"untested|not tested|held-out|to be tested|unconfirmed", "", s)
            r["done"] = bool(re.search(
                r"\b(held|failed|killed|graduated|unclear|inconclusive|answered|tested|confirmed|"
                r"confirms|partly holds|first look|first gain|right direction|seen again|restated|"
                r"still there|done)\b", s))
            if r["done"]:
                r["verdict"] = cs[-1]
        else:
            # Graduated, Killed, or a batch's "Result | Close as" table.
            moved = not (header and "Result" in header[1:2])
            r["identity"] = cs[1] if moved and len(cs) > 1 else ""
            tail = [c for c in cs[2:] if c]
            if section.startswith(("Graduated", "Killed")):
                r["verdict"] = cs[-1] if len(cs) > 3 and cs[-1] else (tail[0] if tail else "")
            else:
                r["verdict"] = " / ".join(cs[1:])
            r["done"] = True
    else:
        r["identity"] = cs[1] if len(cs) > 1 else ""
        r["pre"] = {"Finding": r["identity"]}
        r["level"] = named.get("Level", cs[2] if len(cs) > 2 else "")
        r["verdict"] = named.get("Verdict", cs[-2] if len(cs) > 2 else "")
        r["size"] = named.get("Predicts what, by how much", "")
        r["source"] = named.get("From", cs[-1])
        r["done"] = plain(r["verdict"]) not in ("", "—", "open")
    return r


# ---------------------------------------------------------------- history per id
def headline(s):
    m = re.search(r"\*\*(.+?)\*\*", s)
    return norm(m.group(1)) if m and len(m.group(1)) > 15 else None


def collect():
    seen = {}          # id -> list of (ts, date, commit, row)
    head = {}
    for letter, (name, _) in LISTS.items():
        hist, now = versions(name)
        for i, sec, hdr, cs in id_rows(now):
            row = parse_row(letter, sec, hdr, cs)
            if i.startswith(letter) and (i not in head or row["identity"]):
                head[i] = row["identity"]
        for ts, day, sha, text in hist:
            for i, sec, hdr, cs in id_rows(text):
                if i.startswith(letter):
                    seen.setdefault(i, []).append((ts, day, sha, parse_row(letter, sec, hdr, cs)))
    for i, vs in seen.items():
        if not head.get(i):
            head[i] = next((v[3]["identity"] for v in reversed(vs) if v[3]["identity"]), "")
    # An id reused on two branches and renumbered at merge: send each text to its owner.
    owned, renumbered, dropped, cache = collections.defaultdict(list), {}, set(), {}
    for i, vs in seen.items():
        for v in vs:
            text = v[3]["identity"]
            if not text or i in REWRITTEN or similar(text, head[i]) >= SAME:
                owned[i].append(v)
                continue
            if (i, text) not in cache:
                near = [j for j, t in head.items()
                        if j[0] == i[0] and j != i and t and abs(int(re.sub(r"\D", "", j)) - int(re.sub(r"\D", "", i))) <= 60
                        and (similar(text, t) >= MOVED or (headline(text) and headline(text) == headline(t)))]
                cache[i, text] = max(near, key=lambda j: similar(text, head[j]), default=None)
            to = cache[i, text]
            if to:
                owned[to].append(v)
                renumbered.setdefault(to, set()).add(i)
            else:
                dropped.add((i, text[:60]))
    for vs in owned.values():
        vs.sort(key=lambda v: v[0])
    return owned, renumbered, dropped


# ---------------------------------------------------------------- verdict classes
def word_class(s):
    """The verdict's leading word, as held / failed / unclear / untested / unknown; partial flag."""
    v = no_parens(plain(s)).lower().strip()
    v = re.sub(r"^proposed(,? for the ceo to close)?( verdict[^:]*)?( \d{4}-\d\d-\d\d)?:?\s*", "", v)
    v = re.sub(r"^open(; proposed[^:]*)?:?\s*(proposed:?)?\s*", "", v)
    lead = v[:120]
    if re.match(r"(closed|killed)[,:]? (not planned|before running|untested)|not planned|skipped|closed by claude", lead) \
            or lead.startswith("closed untested"):
        return "untested", 0
    partial = int(bool(re.match(r"(held|failed)( \w+)? (in part|for |as worded, real)|partly|mixed", lead)))
    for pattern, cls in ((r"unclear|inconclusive|mixed|partly|closed, too thin|not shown|couldn't see", "unclear"),
                         (r"failed|killed|no clutch|no edge|no trait", "failed"),
                         (r"held|graduated|confirmed|built|passes|strong|settled|real\b", "held")):
        if re.match(pattern, lead):
            return ("unclear" if partial else cls), partial
    m = re.search(r"\b(unclear|failed|killed|held|graduated|couldn't see)\b", lead)
    if m and not re.match(r"suggestive|discovery|use\b|ignore|method", lead):
        w = m.group(1)
        cls = {"unclear": "unclear", "couldn't see": "unclear", "failed": "failed", "killed": "failed"}.get(w, "held")
        return cls, partial
    return "unknown", partial


def yes_no(s):
    v = no_parens(plain(s)).lower()
    if not v:
        return "unknown"
    for pattern, out in ((r"partly|in part|half", "partly"), (r"yes|held|real\b", "yes"), (r"no\b(?!t)|failed", "no"),
                         (r"unclear|can't|couldn't", "unclear"), (r"not tested|untested|not yet|—|-$", "untested")):
        if re.match(pattern, v):
            return out
    return "unknown"


def real_pays(kind, r, verdict_class):
    text = plain(r["verdict"] + " " + r["size"]).lower()
    if kind == "H" and r["real"]:
        real = {"yes": "held", "no": "failed", "unclear": "unclear", "partly": "unclear"}.get(yes_no(r["real"]), verdict_class)
    elif re.search(r"real,? (but )?(it )?doesn't pay|held \(real", text):
        real = "held"
    else:
        real = verdict_class
    if kind == "H" and r["pays"]:
        pays = yes_no(r["pays"])
    elif re.search(r"doesn't pay|does not pay|no gain|no edge|killed for the pay|nothing pays", text):
        pays = "no"
    elif re.search(r"\b(held|graduated)\b[^.;:(]{0,20}\band pays\b|\breal and pays\b", text):
        pays = "yes"
    else:
        pays = "unknown"
    return real, pays


# ---------------------------------------------------------------- difficulty (pre-test words only)
INPUTS = {
    "epa": r"\bepa\b|expected points", "cpoe": r"cpoe|completion (percentage )?over expected",
    "depth": r"air yards|adot|depth of target|throw depth", "share": r"(target|carry|air.yard) share",
    "snaps": r"snap (share|count)|snaps\b", "routes": r"route", "pressure": r"pressure|sack",
    "separation": r"separation|open score", "age": r"\bage\b|aging", "injury": r"injur|questionable|absen",
    "weather": r"weather|\bwind\b|temperature|\brain", "draft": r"draft|combine", "money": r"contract|salary|cap hit|cash",
    "coach": r"coach|play.?caller|coordinator", "line": r"offensive line|o-line|\bol\b|lineman|linemen",
    "market": r"vegas|closing (line|spread|total)|spread\b|odds\b", "elo": r"\belo\b|team (strength|rating)",
    "pace": r"\bpace\b|tempo", "passrate": r"pass rate|proe", "formation": r"shotgun|motion|formation|personnel|no.huddle",
    "coverage": r"coverage|\bman\b|\bzone\b|blitz", "contact": r"after contact|broken tackle|yards after",
    "touchdown": r"touchdown|\btd\b|red zone|goal line", "yards": r"yards per|\byards\b", "script": r"game script|garbage|margin|score\b",
    "rest": r"\brest\b|travel|short week", "home": r"home.field|road\b", "penalty": r"penalt|flags?\b|referee|official",
}
GRAIN = [("lineup", r"line.?up|on.the.field|on-field|with.or.without|plus.minus|all 22|five linemen|combination of (players|linemen)"),
         ("play", r"per play\b|play.level|play.by.play|each play\b|every play\b|per snap\b|snap.level|per (dropback|carry|target|pass|throw|route)\b|a play\b|a snap\b"),
         ("player", r"player|\bqbs?\b|quarterback|receiver|\bwrs?\b|\btes?\b|tight end|\brbs?\b|running back|back\b|rookie|lineman|linebacker|corner|safety|kicker|punter|\bhis\b"),
         ("team", r"team|offense|defense|coach|franchise")]
METHOD = [("simulation_or_causal", r"simulat|replay|causal|natural experiment|instrument(al)? variable|difference.in.difference|discontinuity|counterfactual|synthetic control|double ml|matched pairs|\bmonte carlo"),
          ("learned_model", r"\btrees?\b|boost|lightgbm|neural|network|embedding|cluster|nearest|random forest|diffusion|gaussian process|autoencoder|latent|transformer|hierarchical|bayes"),
          ("regression", r"regress|ridge|lasso|logistic|logit|\bfit(s|ted)?\b|coefficient|\bshrunk\b|shrinkage|shrink(ing)? (it |them )?toward|plus.minus|slope"),
          ("count_or_average", r"share|\brate\b|average|correlat|\bcount|per game|\bmean\b|median|\br\b|repeat|split.half|compare|against")]


def first_match(rules, text):
    return next((name for name, pattern in rules if re.search(pattern, text)), "unknown")


def difficulty(text):
    t = plain(text).lower()
    n = sum(bool(re.search(p, t)) for p in INPUTS.values())
    return (n or "unknown"), first_match(GRAIN, re.sub(r"line.?ups? (are )?known[^.;]*", " ", t)), first_match(METHOD, t)


SUBJECTS = [("QB", r"\bqbs?\b|quarterback|passer|passing"), ("RB", r"\brbs?\b|running back|\bbacks?\b|rushing|\bcarries\b|per carry|carry share"),
            ("WR/TE", r"receiver|\bwrs?\b|\btes?\b|tight end|receiving|\btargeted\b|target share|targets (a|per)\b"),
            ("OL", r"offensive line|lineman|linemen|o-line|\bol\b"),
            ("defense", r"defens|defender|corner|linebacker|safety|pass rush|coverage|\bdl\b"),
            ("special_teams", r"\bkick(er|ers|s|ing)?\b|\bpunt(er|ers|s|ing)?\b|field goal|special teams"), ("coach", r"coach|play.?caller|coordinator"),
            ("team", r"\bteams?\b|offense\b|franchise")]


def subject(text):
    t = plain(text).lower()
    return ";".join(n for n, p in SUBJECTS if re.search(p, t)) or "unknown"


def pct(cell):
    """The confidence a cell opens with ('40%', 'medium (75%)', 'Claude **20%** as worded') or calls
    'N% confident'. A range, or a cell that opens with something else, stays blank."""
    c = plain(cell)
    later = list(re.finditer(r"\b(claude|sonnet|opus|haiku|fable)\b[^:%]{0,80}:", c, re.I))
    # a later estimate is dated or goes straight into its number; other "Claude's ...:" asides are not one
    later = [x for x in later if re.search(r"20\d\d-\d\d-\d\d", x.group(0))
             or re.match(r"\W*(\d{1,3}\s?%|(low|medium|high)\s*\()", c[x.end():], re.I)]
    if later:
        c = c[later[-1].end():]
    c = re.sub(r"^(for the claim as worded[^:%]*[:,]|as worded[:,])\s*", "", c.strip(), flags=re.I)
    c = re.sub(r"^(claude|sonnet|opus|haiku|fable|the ceo)\b(?:'s)?(?:[^:%\d]{0,60}:)?\s*", "", c, flags=re.I)
    c = c.lstrip("\"“( ")
    m = (re.match(r"(\d{1,3})\s?%(?!\s*(to\b|-|–))", c)
         or re.match(r"(?:low|medium|high)\s*\((?:about )?(\d{1,3})\s?%\)", c, re.I)
         or re.search(r"(\d{1,3})\s?%\s+(confident|confidence|sure|chance)", c))
    return m.group(1) if m and "not given" not in c[:40] else ""


# ---------------------------------------------------------------- citations
CITE = re.compile(r"(?<![#\w/.])([HIF])(\d{1,4})([a-z]?)(?:\s?(?:-|–| to )\s?(?:\1)(\d{1,4}))?(?![\w#])")


def project_names():
    reg = (ROOT / "pcf/projects/registry.yaml").read_text(encoding="utf8")
    return set(re.findall(r"^\s*-?\s*id:\s*([a-z0-9-]+)", reg, re.M))


def cites(text, projects):
    """(id, ambiguous). Small F numbers beside a project's name are that project's own list."""
    for m in CITE.finditer(text):
        letter, a, suffix, b = m.groups()
        a = int(a)
        nums = range(a, int(b) + 1) if b and a < int(b) <= a + 40 else [a]
        before = text[max(0, m.start() - 60):m.start()].lower()
        local = (letter == "F" and a <= 60 and
                 bool(re.search(r"\b(%s)\b|\b(look|build|exploration|results)\b" % "|".join(projects), before)))
        for n in nums:
            yield f"{letter}{n}{suffix}", local


def joined(d):
    return " | ".join(f"{k}: {v}" for k, v in d.items() if v)


def main():
    owned, renumbered, dropped = collect()
    projects = project_names()
    nodes, info = [], {}
    for i, vs in owned.items():
        kind = i[0]
        done = [v for v in vs if v[3]["done"]]
        tv = done[0][0] if done else None
        before = [v for v in vs if not v[3]["done"] and (tv is None or v[0] < tv)]
        pre = before[-1] if before else None
        # A batch's Result table has no idea text, so take final fields from real rows too.
        last = (done or vs)[-1][3]
        any_row = next((v[3] for v in reversed(vs) if v[3]["identity"]), last)
        verdict_class, partial = word_class(last["verdict"]) if done else ("", 0)
        real, pays = real_pays(kind, last, verdict_class) if done else ("", "")
        p = pre[3] if pre else None
        words = joined(p["pre"]) if p else ""
        claim = " | ".join(v for k, v in p["pre"].items() if k not in ("Project", "Source", "Status")) if p else ""
        n_inputs, grain, method = difficulty(claim) if p else ("unknown",) * 3
        source = (p or any_row)["source"] or any_row["source"]
        origin = re.match(r"\s*`([^`]+)`", any_row["identity"]) if kind == "I" else None
        nodes.append({
            "id": i, "kind": LISTS[kind][1], "first_date": vs[0][1], "first_ts": vs[0][0], "first_commit": vs[0][2],
            "no_pretest_text": int(p is None), "pre_date": pre[1] if pre else "", "pre_commit": pre[2] if pre else "",
            "pre_words": words,
            "ceo_odds_text": p["odds_ceo"] if p else "", "claude_odds_text": p["odds_claude"] if p else "",
            "ceo_pct": pct(p["odds_ceo"]) if p else "", "claude_pct": pct(p["odds_claude"]) if p else "",
            "verdict_date": done[0][1] if done else "", "verdict_ts": tv or "",
            "verdict_words": joined({"verdict": last["verdict"], "size": last["size"], "real": last["real"], "pays": last["pays"]}) if done else "",
            "verdict_class": verdict_class, "real": real, "pays": pays, "partial": partial if done else "",
            "latest_text": any_row["identity"],
            "subject": subject(claim if p else any_row["identity"]),
            "level": any_row["level"],
            "origin": (origin.group(1) if origin else ("project" if kind == "I" else "")),
            "project": any_row["project"], "source": source,
            "n_inputs": n_inputs, "grain": grain, "method": method, "steps": "unknown",
            "renumbered_from": " ".join(sorted(renumbered.get(i, []))),
        })
        info[i] = (nodes[-1], vs, pre, tv)

    edges, unknown_cites = [], set()
    for i, (node, vs, pre, tv) in info.items():
        found = {}
        if pre:
            for field, text in list(pre[3]["pre"].items()) + [("ceo_odds", pre[3]["odds_ceo"]), ("claude_odds", pre[3]["odds_claude"])]:
                for parent, amb in cites(text, projects):
                    listed = bool(re.search(r"\b%s\W{0,3}\s?\d{1,3}\s?%%" % parent, text))
                    found.setdefault(parent, (field, amb, pre, listed))
        for v in vs:
            r = v[3]
            if not r["done"]:
                continue
            fields = [("verdict", r["verdict"]), ("size", r["size"]), ("real", r["real"]), ("pays", r["pays"]),
                      ("source", r["source"])] + list(r["pre"].items())
            for field, text in fields:
                for parent, amb in cites(text, projects):
                    found.setdefault(parent, ("result:" + field, amb, v, False))
        for parent, (field, amb, v, listed) in found.items():
            if parent == i:
                continue
            if parent not in info:
                unknown_cites.add(parent)
                continue
            par = info[parent][0]
            end = tv if tv is not None else float("inf")
            if field.startswith("result:"):
                status = "late"
            elif par["first_ts"] >= end or (par["verdict_ts"] != "" and par["verdict_ts"] >= end):
                status = "parent_not_known"
            else:
                status = "usable"
            if listed and status == "usable":
                status = "odds_list"
            small_f = parent[0] == "F" and int(re.sub(r"\D", "", parent)) <= 60
            if amb or (small_f and par["first_ts"] > v[0]):
                status = "ambiguous_local"
            edges.append({"child": i, "parent": parent, "status": status, "where": field,
                          "date": v[1], "commit": v[2], "parent_renumbered": int(parent in renumbered)})

    # Steps from a root: the longest chain of usable links. A parent with no links counts as 0.
    parents = collections.defaultdict(list)
    for e in edges:
        if e["status"] == "usable":
            parents[e["child"]].append(e["parent"])
    memo = {}

    def steps(i, path=()):
        if i not in memo:
            ps = [p for p in parents[i] if p not in path]
            d = 1 + max(steps(p, path + (i,)) for p in ps) if ps else 0
            if path and any(p in path for p in parents[i]):
                return d          # inside a loop: don't cache a cut chain
            memo[i] = d
        return memo[i]

    for n in nodes:
        if not n["no_pretest_text"]:
            n["steps"] = steps(n["id"])

    order = lambda s: (s[0], int(re.sub(r"\D", "", s[1:])), s)
    nodes.sort(key=lambda n: order(n["id"]))
    edges.sort(key=lambda e: (order(e["child"]), order(e["parent"])))
    compute.add(nodes)
    write_csv("nodes.csv", list(nodes[0]), nodes)
    write_csv("edges.csv", list(edges[0]), edges)

    # Counts only. Nothing here is split by an outcome.
    by = collections.Counter(n["kind"] for n in nodes)
    print("nodes", len(nodes), dict(by))
    print("dates", min(n["first_date"] for n in nodes), max(n["first_date"] for n in nodes))
    for k in by:
        g = [n for n in nodes if n["kind"] == k]
        print(k, "no_pretest", sum(n["no_pretest_text"] for n in g),
              "with_verdict", sum(bool(n["verdict_date"]) for n in g),
              "class_unknown", sum(n["verdict_class"] == "unknown" for n in g),
              "claude_pct", sum(bool(n["claude_pct"]) for n in g), "ceo_pct", sum(bool(n["ceo_pct"]) for n in g))
    print("unknown marks (rows with pre-test text)", {m: sum(n[m] == "unknown" for n in nodes if not n["no_pretest_text"])
                                                      for m in ("n_inputs", "grain", "method", "subject")})
    print("edges", len(edges), dict(collections.Counter(e["status"] for e in edges)))
    have = collections.Counter(len(parents[n["id"]]) for n in nodes if not n["no_pretest_text"])
    print("usable parents per child (children with pre-test text)", sorted(have.items()))
    print("renumbered ids", len(renumbered), "dropped other-row texts", len(dropped), "cites with no row", len(unknown_cites))
    print("dropped:", sorted(i for i, _ in dropped))


if __name__ == "__main__":
    main()
