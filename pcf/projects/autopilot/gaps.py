# ruff: noqa: E501
"""The gap finder: reads our own logs and WAR's saved weekly forecast, no model and no Claude. Lists
where we don't know something, best first.

    PYTHONPATH=src python projects/autopilot/gaps.py > projects/autopilot/GAPS.md

**The score** is room x see x held x (2 for VOE or WAR), each shown, so a person can disagree:
- **room**: how much there is to gain, set by the kind of gap (`ROOM` below); a WAR miss uses how
  far above average its squared error is;
- **see**: how often a planted effect is found in the saved table that could answer it (`see.py`,
  `see.json`), or 0.5 and "not measured"; which table is read from the row's words (`TABLES`);
- **held**: how often that kind of idea held, retro 16's Claude ideas (`scores.csv`), pulled toward
  a third when there are few.
"""

import collections
import csv
import json
import re
import sys
from pathlib import Path

import numpy as np
import polars as pl
import yaml

P = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from tables import regulars_out  # noqa: E402

c = pl.col
ROOM = {"unwired": 0.8, "couldnt_tell": 0.5, "unread": 0.6, "thin": 0.4}
# which saved table (see.py's planted checks) could answer a gap, by its words; first match wins
TABLES = [
    (
        r"on/off|off the field|when .{0,40}(sits|rests)|linem[ae]n.{0,40}(absen|sits)",
        "plays, pressure on/off",
    ),
    (
        r"WAR miss.*\(o\)|quarterback's seat|WAR's weekly forecast.*offense|offense.*WAR's weekly",
        "WAR units, offense",
    ),
    (r"WAR miss.*\(d\)|WAR's weekly forecast.*defense|line experts", "WAR units, defense"),
    (
        r"targets (plus|and) carries|next game's (volume|targets|carries)|team carries",
        "player games",
    ),
]
UNMEASURED = 0.5  # neither good nor bad: nobody has planted a check
WALL = re.compile(r"data wall|no free data|who blocked|who covered", re.I)
# gaps someone is already on; edit by hand
IN_HAND = {
    "I1256": "wiring it in is I1258, WAR's next version",
    "WAR miss: a QB regular is out (o)": "I1256 and I1258 work on this seat",
}
VOE_WAR = re.compile(r"\bWAR\b|\bVOE\b|\bvoe\b|`war`|\bwar/|\bvoe/|WAR's|VOE's")
DEALT = re.compile(r"\*\*N\d+ \([^)]*\): (not )?wired")  # a later batch already decided the wiring


def rows(f: str, k: str) -> list[list[str]]:
    lines = (P / f).read_text(encoding="utf-8").splitlines()
    return [
        [x.strip() for x in r.strip().strip("|").split("|")]
        for r in lines
        if re.match(rf"\| \**{k}\d", r)
    ]


def clean(s: str, n: int = 150) -> str:
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", re.sub(r"[*`]", "", s)).strip()
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "..."


def held_rates() -> tuple[dict[str, float], dict[str, tuple[float, int]]]:
    """Share held per kind, pulled toward a third by three imaginary ideas; and the raw counts."""
    by = collections.defaultdict(list)
    with (P / "retro/retro16/scores.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["id"].startswith("I") and r["outcome"] not in ("", "u", "?"):
                by[r["kind"]].append(float(r["outcome"]))
    raw = {k: (sum(v), len(v)) for k, v in by.items()}
    return {k: (h + 1) / (n + 3) for k, (h, n) in raw.items()}, raw


def kind_of(text: str, tag: str = "") -> str:
    if tag in ("combine", "column", "method", "range"):
        return tag
    if re.search(r"\bwire\b|seat\b|combine|blend|join|beside our", text, re.I):
        return "combine"
    if re.search(r"\bcolumn|\binput\b|adds? beyond|sharpens", text, re.I):
        return "column"
    return "football"


def gap(
    source: str,
    what: str,
    text: str,
    why: str,
    rate: dict,
    kind: str | None = None,
    room: float | None = None,
) -> dict:
    key = f"{source} {what} {text}"
    table_ = next((t for pat, t in TABLES if re.search(pat, key, re.I)), None)
    if table_:
        m = json.loads((HERE / "see.json").read_text(encoding="utf-8"))[table_]
        see, note = m["found"][m["ref"]], f"{table_}: {m['ref']} found"
    else:
        see, note = (
            UNMEASURED,
            "not measured" + ("; its row says free data can't see it" if WALL.search(text) else ""),
        )
    kind = kind or kind_of(text)
    focus = 2.0 if VOE_WAR.search(text) else 1.0
    room = ROOM[why] if room is None else room
    held = rate.get(kind, 1 / 3)
    return {"source": source, "what": clean(what, 170), "why": why, "kind": kind, "room": room, "see": see, "see_note": note,
            "held": held, "focus": focus, "score": room * see * held * focus}  # fmt: skip


def log_gaps(rate: dict) -> tuple[list[dict], dict]:
    F, ideas, H = rows("FINDINGS.md", "F"), rows("IDEAS.md", "I"), rows("HUNCHES.md", "H")
    ident = lambda r: r[0].strip("* ")  # noqa: E731
    out, counts = [], collections.Counter()
    weak = re.compile(r"couldn't see|can't see|cannot see|too weak|not shown|\bunclear\b", re.I)
    for r in F:
        if (
            len(r) >= 8
            and weak.search(r[-2])
            and not re.search(r"superseded|corrected by", r[-2], re.I)
        ):
            out.append(gap(ident(r), r[1], " ".join(r), "couldnt_tell", rate))
            counts["findings"] += 1
    for r in ideas:
        if len(r) < 3:
            continue
        status, text = r[-1] if len(r) > 3 else r[2], " ".join(r)
        tag = m.group(1) if (m := re.match(r"`(\w+)`", r[1])) else ""
        if len(r) == 3 and re.match(
            r"\s*\**[^(]{0,60}(unclear|couldn't see|can't see|not shown)", r[2], re.I
        ):
            out.append(gap(ident(r), r[1], text, "couldnt_tell", rate, kind_of(text, tag)))
            counts["ideas"] += 1
        elif (
            len(r) == 3
            and re.search(r"graduated", r[2][:40], re.I)
            and re.search(r"not wired|not shipped|unwired|isn't wired", status, re.I)
        ):
            if DEALT.search(status):
                counts["already decided"] += 1
                continue
            out.append(gap(ident(r), r[1], text, "unwired", rate, kind_of(text, tag)))
            counts["unwired"] += 1
    for r in H:
        if len(r) > 9 and re.match(r"\s*\**[^(]{0,40}unclear", r[9], re.I):
            out.append(
                gap(
                    f"{ident(r)} (CEO's hunch)", r[5], " ".join(r), "couldnt_tell", rate, "football"
                )
            )
            counts["hunches"] += 1
    return out, counts


def unread(rate: dict) -> list[dict]:
    reg = yaml.safe_load((P / "registry.yaml").read_text(encoding="utf-8"))
    pr = reg["projects"] if isinstance(reg, dict) else reg
    live = collections.Counter(
        d
        for p in pr
        if p["status"] in ("done", "building", "validating")
        for d in p.get("depends_on") or []
    )
    return [
        gap(
            p["id"],
            f"`{p['id']}` is built and no finished project reads it: {p.get('summary', '')}",
            ("WAR " if p["id"] == "war" else "") + str(p.get("summary", "")),
            "unread",
            rate,
            "combine",
        )
        for p in pr
        if p["status"] == "done" and p.get("cadence") and not live[p["id"]]
    ]


# ---- where WAR's saved weekly forecast misses


def ratio_interval(
    err2: np.ndarray, flag: np.ndarray, team: np.ndarray, draws: int = 2000
) -> tuple[float, float, float]:
    """Mean squared error inside the slice over outside it, teams resampled whole."""
    names, i = np.unique(team, return_inverse=True)
    S = np.zeros((len(names), 4))
    for k in range(len(names)):
        m = i == k
        S[k] = [err2[m & flag].sum(), (m & flag).sum(), err2[m & ~flag].sum(), (m & ~flag).sum()]
    ratio = lambda s: (s[..., 0] / s[..., 1]) / (s[..., 2] / s[..., 3])  # noqa: E731
    pick = np.random.default_rng(1).multinomial(
        len(names), np.full(len(names), 1 / len(names)), size=draws
    )
    boot = ratio(pick @ S)
    return float(ratio(S.sum(0))), float(np.quantile(boot, 0.05)), float(np.quantile(boot, 0.95))


def misses() -> pl.DataFrame:
    """One row per slice of WAR's saved weekly forecast, 2018-2024: squared error inside the slice
    against the rest of its side. No direction of the miss."""
    from pcf.config import get_config
    from pcf.experts.war import data as D

    outputs = get_config().zone("outputs")
    u = pl.read_parquet(outputs / "war" / "a8774897749247efa568f2b4e8a69108" / "units.parquet")
    u = u.filter(c("season") <= 2024).with_columns(err2=(c("actual") - c("mean")) ** 2)
    missing = regulars_out(D.frames(), u.select("game_id", "team", "side", "season", "week"))
    qb = sorted((outputs / "qb-talent" / "value").glob("f31eed14*/history.parquet"))[0]
    backup = (
        pl.read_parquet(qb)
        .filter(c("quantity") == "value_points_game")
        .select("game_id", "team", "backup", side=pl.lit("o"))
    )
    u = u.join(backup, on=["game_id", "team", "side"], how="left")
    out_rows = []

    def slice_(side: str, label: str, flag: pl.Series, group: str) -> None:
        d = u.filter(c("side") == side) if side != "both" else u
        fl = flag.to_numpy()
        if fl.sum() < 100 or (~fl).sum() < 100:
            return
        r, lo, hi = ratio_interval(d["err2"].to_numpy(), fl, d["team"].to_numpy())
        share = float(d["err2"].to_numpy()[fl].sum() / d["err2"].sum())
        out_rows.append(
            {
                "group": group,
                "side": side,
                "slice": label,
                "games": int(fl.sum()),
                "ratio": r,
                "lo": lo,
                "hi": hi,
                "share": share,
            }
        )

    for side, groups in (("o", ["QB", "RB", "WR", "TE", "OL"]), ("d", ["DL", "LB", "DB"])):
        d = u.filter(c("side") == side)
        for g in groups:
            hit = (
                missing.filter((c("grp") == g) & (c("side") == side))
                .select("game_id", "team")
                .unique()
                .with_columns(hit=pl.lit(True))
            )
            flag = d.join(hit, on=["game_id", "team"], how="left", maintain_order="left")[
                "hit"
            ].fill_null(False)
            slice_(side, f"a {g} regular is out", flag, "position")
    for side in ("o", "d"):
        d = u.filter(c("side") == side)
        for lab, a, b in (
            ("week 1", 1, 1),
            ("weeks 2-4", 2, 4),
            ("weeks 5-9", 5, 9),
            ("weeks 10-14", 10, 14),
            ("weeks 15 on", 15, 30),
        ):
            slice_(side, lab, d["week"].is_between(a, b), "week")
        for s in sorted(d["season"].unique()):
            slice_(side, str(s), d["season"] == s, "season")
    d = u.filter(c("side") == "o")
    slice_("o", "a backup quarterback starts", d["backup"].fill_null(False), "backup")
    return pl.DataFrame(out_rows)


def miss_gaps(m: pl.DataFrame, rate: dict) -> list[dict]:
    """A slice where WAR's error is clearly above average is a gap. Seasons aren't (nothing to build
    on)."""
    side = {"o": "offense", "d": "defense"}
    out = []
    for r in m.filter((c("lo") > 1.0) & (c("group") != "season")).iter_rows(named=True):
        what = f"WAR's weekly forecast misses the {side[r['side']]} more when {r['slice']} ({r['ratio']:.2f} times the other games' squared error, {r['lo']:.2f} to {r['hi']:.2f})"
        g = gap(
            f"WAR miss: {r['slice']} ({r['side']})",
            what,
            what,
            "unread",
            rate,
            "football",
            min(1.0, (r["ratio"] - 1) * 4),
        )
        g["why"] = "war_miss"
        out.append(g)
    return out


def table(gaps: list[dict]) -> None:
    print(
        "| # | Gap | Where from | Kind | Room | See | Held | VOE/WAR | Score |\n|---|---|---|---|---|---|---|---|---|"
    )
    for i, g in enumerate(gaps, 1):
        note = f" **In hand:** {IN_HAND[g['source']]}." if g["source"] in IN_HAND else ""
        print(
            f"| {i} | {g['what'].replace('|', '/')}{note} | {g['source']} · {g['why'].replace('_', ' ')} | {g['kind']} | {g['room']:.2f} | {g['see']:.2f} ({g['see_note']}) | {g['held']:.2f} | {'x2' if g['focus'] > 1 else ''} | {g['score']:.3f} |"
        )


def positions() -> None:
    F = rows("FINDINGS.md", "F")
    pos = {
        "Quarterbacks": r"\bQBs?\b|quarterback",
        "Backs": r"\bRBs?\b|\bbacks?\b|runner|rusher\b",
        "Receivers": r"\bWRs?\b|receiver",
        "Tight ends": r"\bTEs?\b|tight end",
        "Offensive line": r"\bOL\b|linem[ae]n|\bline\b|tackle's",
        "Pass rush and front": r"\bDL\b|pass rush|edge|defensive line",
        "Linebackers": r"\bLBs?\b|linebacker",
        "Corners and safeties": r"\bDBs?\b|\bCBs?\b|corner|safet(y|ies)",
    }
    q = [
        r"next (game|season)|forecast|predict|error",
        r"mover|moves|follows|travel|the team's|his team|belongs",
        r"absen|matched|when .{0,30} is out|goes out|natural|because|cause",
    ]
    print(
        "\n## Findings by position and question (keyword counts, rough)\n\n| Position | Forecasts | Whose is it | Causes |\n|---|---|---|---|"
    )
    for name, pat in pos.items():
        got = [" ".join(r[1:6]) for r in F if re.search(pat, r[1] + " " + r[2])]
        print(
            f"| {name} | "
            + " | ".join(str(sum(bool(re.search(x, g, re.I)) for g in got)) for x in q)
            + " |"
        )


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    rate, raw = held_rates()
    found, counts = log_gaps(rate)
    m = misses()
    everything = found + unread(rate) + miss_gaps(m, rate)
    live = sorted(
        everything,
        key=lambda g: (-g["score"], -int(re.sub(r"\D", "", g["source"])[:5] or 0), g["source"]),
    )

    print(
        "# Gaps in what we know, best first\n\nMade by `gaps.py`. A list to think from, not a verdict. Score = room x see x held x 2 for VOE or WAR (`gaps.py` says how each part is set).\n"
    )
    print("## The top 20\n")
    table(live[:20])
    print(
        "\n## Where WAR's saved weekly forecast misses (2018-2024)\n\nSquared error in the slice over the other games of the same side: 1.00 is average, 90% interval with teams resampled. \"Regular\" = at least half the unit's snaps in the team's earlier games that season, not on the active list this game. The direction of the miss is left out.\n"
    )
    print(
        "| Slice | Side | Games | Error against the rest | Share of all squared error |\n|---|---|---|---|---|"
    )
    for r in m.iter_rows(named=True):
        print(
            f"| {r['slice']} | {'offense' if r['side'] == 'o' else 'defense'} | {r['games']:,} | {r['ratio']:.2f} ({r['lo']:.2f} to {r['hi']:.2f}) | {r['share']:.0%} |"
        )
    n = len(live)
    print(
        f"\n## The rest ({n - 20} more)\n\nFrom {counts['findings']} findings, {counts['ideas']} ideas and {counts['hunches']} hunches that couldn't tell, {counts['unwired']} ideas that worked and aren't wired in ({counts['already decided']} more were since decided by a batch), and built experts nobody reads.\n"
    )
    table_rest = live[20:80]
    print("| # | Gap | Source | Score |\n|---|---|---|---|")
    for i, g in enumerate(table_rest, 21):
        print(f"| {i} | {g['what'].replace('|', '/')} | {g['source']} | {g['score']:.3f} |")
    print(f"\n{max(0, n - 80)} lower ones are not printed.")
    print(
        "\n## What our saved tables can see (planted checks, `see.py`)\n\n| Table | Planted size: how often found |\n|---|---|"
    )
    for name, m in json.loads((HERE / "see.json").read_text(encoding="utf-8")).items():
        print(f"| {name} | " + ", ".join(f"{k}: {v:.0%}" for k, v in m["found"].items()) + " |")
    positions()
    print("\n## How often each kind of idea has held (Claude's ideas, retro 16)\n")
    for k, (h, n_) in sorted(raw.items(), key=lambda kv: -rate[kv[0]]):
        print(f"- {k}: {h:g} of {n_} (used as {rate[k]:.2f})")


if __name__ == "__main__":
    main()
