"""Dating a deal: which day the transaction wire announced it. Pure functions of two frames.

OverTheCap gives only the year signed; ESPN's wire gives dated sentences by team. A deal is dated
by the first sentence of its year and team that says the player signed (or, for a franchise tag,
was tagged). Deals that can't be matched stay undated and are counted.
"""

import re
import unicodedata

import polars as pl

# Every verb that can govern a name; a name belongs to the last verb before it in its sentence.
SIGNS = (
    r"re-signed|resigned|signed|agreed to terms|agreed to a|agreed with"
    r"|extended|came to terms|inked"
)
TAGS = r"franchise|transition"
OTHERS = (
    r"released|waived|placed|activated|traded|acquired|claimed|terminated|promoted|elevated|"
    r"reinstated|suspended|designated|restored|cut|fired|hired|named|declined|exercised|"
    r"tendered|removed|moved|added|dropped|retired|announced|selected"
)
VERB = re.compile(rf"\b(?:{SIGNS}|{OTHERS})\b")
SIGN = re.compile(rf"\b(?:{SIGNS})\b")
TAG = re.compile(rf"\b(?:{TAGS})\b")
SUFFIX = re.compile(r"\b(?:jr|sr|ii|iii|iv|v)\b")


def normalize(text: str) -> str:
    """Lower case, no accents, periods, apostrophes or name suffixes."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    # initials and suffixes first, so their periods don't end a sentence
    text = re.sub(r"\b([a-z])\.", r"\1", text)
    text = re.sub(r"\b(jr|sr|st)\.", r"\1", text)
    text = (
        re.sub(r"'s\b", "", text)
        .replace("'", "")
        .replace("-", " ")
        .replace("re signed", "re-signed")
    )
    return re.sub(r"\s+", " ", SUFFIX.sub("", text)).strip()


def sentences(description: str) -> list[str]:
    return [s for s in re.split(r"[.;]\s+|[.;]$", normalize(description)) if s]


def says_signed(sentence: str, name: str, tag: bool = False) -> bool:
    """Does this normalized sentence say `name` signed (`tag`: was franchise or transition
    tagged)? Practice-squad signings don't count."""
    found = re.search(rf"\b{re.escape(name)}\b", sentence)
    if not found:
        return False
    if tag:
        return bool(TAG.search(sentence))
    before = VERB.findall(sentence[: found.start()])
    after = sentence[found.end() :]
    if before:
        signed = bool(SIGN.fullmatch(before[-1]))
    else:  # "Kirk Cousins agreed to terms"
        first = VERB.search(after)
        signed = bool(first and SIGN.fullmatch(first.group()))
    if not signed:
        return False
    # "... to the practice squad" belongs to the clause the name is in, unless a contract or
    # extension comes first ("signed X to an extension and Y from the practice squad")
    clause = VERB.split(after)[0]
    return "practice squad" not in re.split(r"contract|extension|deal", clause)[0]


def _first_day(by_team, deal: dict, name: str, tag: bool, taken: set) -> object:
    for team in deal["team"].split("/"):
        key = (deal["gsis_id"], deal["season"], team, tag)
        if key in taken:
            return None
        for day, said in by_team.get((deal["season"], team), []):
            if any(says_signed(s, name, tag) for s in said):
                taken.add(key)
                return day
    return None


def date_deals(deals: pl.DataFrame, wire: pl.DataFrame) -> pl.DataFrame:
    """`deals` (contract_id, gsis_id, player, season, team, apy, contract_type) → contract_id and
    `signed_on` (null where no sentence matched). One dated deal per player, team, year and kind:
    the largest, so a second smaller deal the same year stays undated."""
    by_team: dict[tuple[int, str], list[tuple[object, list[str]]]] = {}
    for row in wire.sort("date").select("season", "team", "date", "description").iter_rows():
        by_team.setdefault((row[0], row[1]), []).append((row[2], sentences(row[3])))
    out = {}
    taken: set[tuple[str, int, str, bool]] = set()
    ordered = deals.sort("apy", "contract_id", descending=[True, False], nulls_last=True)
    for d in ordered.iter_rows(named=True):
        # a tag is announced as a tag; failing that (the long deal that followed), as a signing
        tagged = d["contract_type"] in ("Franchise", "Transition")
        out[d["contract_id"]] = None
        if d["contract_type"] == "Practice" or not d["player"] or not d["team"]:
            continue
        name = normalize(d["player"])
        for tag in (True, False) if tagged else (False,):
            day = _first_day(by_team, d, name, tag, taken)
            if day is not None:
                out[d["contract_id"]] = day
                break
    return pl.DataFrame(
        {"contract_id": list(out), "signed_on": list(out.values())},
        schema={"contract_id": pl.Int32, "signed_on": pl.Date},
    )
