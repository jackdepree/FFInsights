"""Stats, overlap marks, the CEO's three links, the planned links and the family split
(METHOD.md). No football value is read. Writes stats.csv, families.csv, links_planned.csv and
prints counts of planned links only."""
from __future__ import annotations

import csv
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
GRID = HERE.parent / "grid_model"
sys.path.append(str(GRID))  # after this folder, so this folder's modules win
import stat_list  # noqa: E402  (grid_model's, read only)

POSITIONS = ["QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB"]
SHARES = {"train": 0.5, "tune": 0.2, "final": 0.3}  # of families
SEED = 2026
WORDS = ["count", "event", "per", "source", "choices", "sign"]  # a stat's spelling

# ---------------------------------------------------------------- events a numerator counts
# child -> parents: a child's plays are part of each parent's
PARENTS = {
    "rec": ["tgt", "catch_r", "touch"], "catch_r": ["tgt"], "drop_r": ["catch_r"],
    **{k: ["tgt"] for k in ("tgt_deep", "tgt_short", "tgt_mid", "tgt_rz", "tgt_ez", "tgt_3d",
                            "contest")},
    "rec_20": ["rec"], "rec_fd": ["rec"], "rec_td": ["rec"], "rec_3conv": ["rec_fd", "tgt_3d"],
    "car": ["touch"], "car_20": ["car_10"],
    **{k: ["car"] for k in ("car_gl", "car_rz", "car_short", "car_in", "car_end", "car_left",
                            "car_10", "car_stuff", "car_td", "car_fd", "car_brk", "car_design")},
    "scr": ["db", "car"], "fum": ["touch"],
    "att": ["db"], "sk": ["db", "qbhit"], "cmp": ["att", "catch_q"], "catch_q": ["att"],
    "qbdrop": ["catch_q"], "pa_td": ["cmp"], "pa_fd": ["cmp"], "cmp_20": ["cmp"],
    "conv_3d": ["pa_fd"], "td_rz": ["pa_td"],
    **{k: ["att"] for k in ("int", "att_deep", "att_short", "att_mid", "att_sticks", "bad",
                            "away", "intworthy", "screen_q", "aggr")},
    **{k: ["db"] for k in ("ftn_pa", "oop", "shot", "nh", "press", "blitzed", "qb_fum")},
    "qbhit": ["press"], "hurry": ["press"],
    "solo": ["tkl"], "stop": ["tkl"], "tfl": ["stop"], "sk_d": ["tfl", "qbhit_d"],
    "qbhit_d": ["press_d"], "dcmp": ["cov"], "pd": ["cov"], "int_d": ["pd"],
    "routes": ["osnap"],
}

BY_NUM = {
    "tgt": "tgt", "rec_air": "tgt", "tgt_rt": "tgt", "tgt_rz": "tgt_rz", "tgt_ez": "tgt_ez",
    "tgt_3d": "tgt_3d", "tgt_mid": "tgt_mid", "tgt_deep": "tgt_deep", "tgt_short": "tgt_short",
    "rec": "rec", "rec_yd": "rec", "rec_yd_rt": "rec", "yac": "rec", "yacoe": "rec",
    "ngs_yacoe": "rec", "ftn_drop": "drop_r", "pfr_drop": "drop_r", "ftn_contest": "contest",
    "ftn_catchable": "catch_r catch_q", "pfr_qbdrop": "qbdrop", "rec_epa": "tgt",
    "rec_suc": "tgt", "ffo_rec_oe": "tgt", "rec_fd": "rec_fd", "rec_20": "rec_20",
    "rec_3conv": "rec_3conv", "off_snap": "osnap", "def_snap": "dsnap", "st_snap": "ssnap",
    "routes": "routes",
    "car": "car", "car_gl": "car_gl", "car_rz": "car_rz", "car_short": "car_short",
    "car_in": "car_in", "car_end": "car_end", "car_left": "car_left", "ru_yd": "car",
    "ru_epa": "car", "ru_suc": "car", "ffo_ru_oe": "car", "ngs_ryoe": "car", "pfr_ybc": "car",
    "pfr_yac_c": "car", "ru_fd": "car_fd", "car_10": "car_10", "car_20": "car_20",
    "car_stuff": "car_stuff", "pfr_brk": "car_brk",
    "rec_td": "rec_td", "ru_td": "car_td", "pa_td": "pa_td", "ffo_td_oe": "rec_td car_td",
    "ffo_patd_oe": "pa_td", "td_rz": "td_rz", "tot_td": "rec_td car_td",
    "db": "db", "pa_yd": "cmp", "car_design": "car_design", "db_shot": "shot", "db_nh": "nh",
    "cmp": "cmp", "cpoe_sum": "att", "ngs_cpoe": "att", "pfr_bad": "bad",
    "ftn_throwaway": "away", "conv_3d": "conv_3d", "db_epa": "db", "db_suc": "db",
    "pa_fd": "pa_fd", "ffo_pa_oe": "att", "cmp_20": "cmp_20", "pa_yac": "cmp",
    "att_deep": "att_deep", "att_short": "att_short", "att_sticks": "att_sticks",
    "att_mid": "att_mid", "ngs_aggr": "aggr", "ftn_oop": "oop", "ftn_pa": "ftn_pa",
    "ftn_screen": "screen_q", "ftn_intworthy": "intworthy",
    "sk": "sk", "sk_yd": "sk", "sk_d": "sk_d", "qbhit": "qbhit", "pfr_press": "press",
    "pfr_blitz": "blitzed", "pfr_hurry": "hurry", "qbhit_d": "qbhit_d", "pfr_dpress": "press_d",
    "pfr_dblitz": "dblitz", "int": "int", "int_d": "int_d", "pd": "pd", "pfr_dtgt": "cov",
    "pfr_dcmp": "dcmp", "pfr_dyd": "dcmp", "tkl": "tkl", "solo": "solo", "pfr_mtkl": "mtkl",
    "st_tkl": "st_tkl", "tfl": "tfl", "stop": "stop", "ff": "ff", "fum": "fum",
    "qb_fum": "qb_fum", "pen": "pen", "pen_yd": "pen", "scr": "scr", "scr_yd": "scr",
    "x_fp": "tgt car att", "fp_oe": "tgt car att", "fp": "tgt car att", "pr_yd": "pr_ret",
    "kr_yd": "kr_ret", "rets": "pr_ret kr_ret", "ret_fc": "fc",
}
# how a play was run (depth, time, distance, expected difficulty), not what happened
TRAITS = {"depth of target", "expected receptions per target", "cushion", "separation",
          "QB depth of throw", "QB NGS air yards to the sticks", "NGS time to throw",
          "NGS intended air distance", "NGS rush efficiency", "NGS time behind the line",
          "NGS share of carries into stacked boxes", "tackle depth", "depth of target faced"}


def lineage(t: str) -> set[str]:
    out = {t}
    for p in PARENTS.get(t, []):
        out |= lineage(p)
    return out


def events_of(s: dict) -> list[str]:
    return [] if s["stat"] in TRAITS else BY_NUM[s["num"]].split()


def overlaps(a: dict, b: dict) -> bool:
    """One stat's events are part of the other's (or the two share a numerator column)."""
    if a["num"] == b["num"]:
        return True
    ea, eb = events_of(a), events_of(b)
    return any(x in lineage(y) or y in lineage(x) for x in ea for y in eb)


# ---------------------------------------------------------------- the CEO's three links
def ceo_stat(name, positions, num, den, floor, gate, gate_floor, count, event, per, source,
             choices, sign, season_from) -> dict:
    return dict(stat=name, family="ceo", positions=positions, num=num, den=den, floor=floor,
                gate=gate, gate_floor=gate_floor, count=count, event=event, per=per,
                source=source, choices=choices, sign=sign, season_from=season_from)


CEO_STATS = [
    # H348 (rushers 2018-2024, 150+ pass-play snaps)
    ceo_stat("ceo: other tackles per snap", "DL LB", "tkl_other", "def_snap", 1, "def_db", 150,
             "rate", "tackle", "snap", "snaps", 2, "neutral", 2018),
    ceo_stat("ceo: sacks and tackles for loss per snap", "DL LB", "bigplay", "def_snap", 1,
             "def_db", 150, "rate", "stop", "snap", "snaps", 2, "good", 2018),
    # H349 (WR, TE 2016-2024, 200+ dropbacks on the field, no target floor)
    ceo_stat("ceo: target share", "WR TE", "tgt", "tm_tgt", 1, "routes", 200,
             "share", "target", "team_total", "pbp", 2, "good", 2016),
    ceo_stat("ceo: receptions per pass play", "WR TE", "rec", "routes", 1, "routes", 200,
             "rate", "catch", "route", "part", 2, "good", 2016),
    # H350 (rushers 2018-2024, 150+ pass-play snaps)
    ceo_stat("ceo: QB hits per pass-play snap", "DL LB", "qbhit_d", "def_db", 1, "def_db", 150,
             "rate", "pressure", "dropback", "part", 2, "good", 2018),
    ceo_stat("ceo: sacks per pass-play snap", "DL LB", "sk_d", "def_db", 1, "def_db", 150,
             "rate", "sack", "dropback", "part", 2, "good", 2018),
]
CLAIMS = [("H348", "ceo: other tackles per snap", "ceo: sacks and tackles for loss per snap"),
          ("H349", "ceo: target share", "ceo: receptions per pass play"),
          ("H350", "ceo: QB hits per pass-play snap", "ceo: sacks per pass-play snap")]

SACKS_D = ["sacks per game (defender)", "sacks per snap (defender)"]
# near-copies of the CEO's links, among the 222: (positions, A stats, B stats)
COPIES = [
    (["DL", "LB", "DB"], ["tackles per game", "tackles per snap"],
     SACKS_D + ["tackles for loss per game", "tackles for loss per snap"]),
    (["WR", "TE", "RB"],
     ["target share", "targets per game", "targets per route", "targets per snap",
      "air-yards share", "red-zone target share", "third-down target share"],
     ["target share", "targets per game", "targets per route", "targets per snap",
      "yards per route run", "receiving yards per game", "receiving yards share"]),
    (["DL", "LB", "DB"], ["QB hits per game (defender)", "pressures per snap (defender)"],
     SACKS_D),
    (["QB"], ["QB hit rate"], ["sack rate (QB)"]),
]


def near_copy(pos: str, a: str, b: str) -> bool:
    return any(pos in ps and a in xs and b in ys for ps, xs, ys in COPIES)


# ---------------------------------------------------------------- stats, links, split
def stats() -> list[dict]:
    """The stats at the eight positions, grid_model's definitions."""
    out = []
    for s in stat_list.stats():
        pos = [p for p in s["positions"].split() if p in POSITIONS]
        if pos:
            out.append(dict(s, positions=" ".join(pos), gate="", gate_floor=0, season_from=0))
    return out


def planned(ss: list[dict]) -> list[dict]:
    out = []
    for pos in POSITIONS:
        mine = [s for s in ss if pos in s["positions"].split()]
        for a in mine:
            for b in mine:
                if a is b:
                    continue
                out.append(dict(position=pos, a=a["stat"], b=b["stat"], family_a=a["family"],
                                family_b=b["family"],
                                same_family=int(a["family"] == b["family"]),
                                overlap=int(overlaps(a, b)),
                                ceo="copy" if near_copy(pos, a["stat"], b["stat"]) else ""))
    by = {s["stat"]: s for s in CEO_STATS}
    for _, a, b in CLAIMS:
        for pos in by[a]["positions"].split():
            out.append(dict(position=pos, a=a, b=b, family_a="ceo", family_b="ceo",
                            same_family=0, overlap=0, ceo="claim"))
    return out


def part_of(pa: str, pb: str) -> str:
    if pa == "final" and pb == "final":
        return "final"
    if "final" in (pa, pb):
        return "half"
    return "train" if pa == pb == "train" else "tune"


def split(links: list[dict]) -> dict[str, str]:
    """Families to train / tune / final: 20,000 random assignments with the family counts fixed at
    50/20/30, keeping the one whose planned scored links are closest to the expected shares of
    train, tune, final and half-new links within every position and overall. Counts only."""
    scored = [x for x in links if not (x["same_family"] or x["overlap"] or x["ceo"])]
    fams = sorted({x["family_a"] for x in links if x["ceo"] != "claim"}
                  | {x["family_b"] for x in links if x["ceo"] != "claim"})
    pairs = Counter((x["position"], x["family_a"], x["family_b"]) for x in scored)
    total = Counter()
    for (pos, _, _), n in pairs.items():
        total[pos] += n
    k_final = round(SHARES["final"] * len(fams))
    k_tune = round(SHARES["tune"] * len(fams))
    labels = ["train"] * (len(fams) - k_tune - k_final) + ["tune"] * k_tune + ["final"] * k_final
    f, t = SHARES["final"], SHARES["train"]
    want = {"train": t * t, "final": f * f, "half": 2 * f * (1 - f), "tune": (1 - f) ** 2 - t * t}
    rng = random.Random(SEED)
    best, best_loss = None, 1e18
    for _ in range(20000):
        rng.shuffle(labels)
        lab = dict(zip(fams, labels))
        got = {k: Counter() for k in want}
        for (pos, a, b), n in pairs.items():
            got[part_of(lab[a], lab[b])][pos] += n
        loss = 0.0
        for k, share in want.items():
            loss += sum((got[k][p] / total[p] - share) ** 2 for p in total if total[p] > 50)
            loss += 8 * (sum(got[k].values()) / sum(total.values()) - share) ** 2
        if loss < best_loss:
            best, best_loss = lab, loss
    return best


def write(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def read(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> None:
    ss = stats()
    links = planned(ss)
    parts = split(links)
    for x in links:
        x["part"] = "ceo" if x["ceo"] == "claim" else part_of(parts[x["family_a"]],
                                                              parts[x["family_b"]])
    keys = ["stat", "family", "positions", "num", "den", "floor", "gate", "gate_floor",
            "season_from", "source", "count", "event", "per", "choices", "sign"]
    write(HERE / "stats.csv",
          [{**{k: s[k] for k in keys},
            "kind": "trait" if s["stat"] in TRAITS else "tally",
            "events": "" if s["family"] == "ceo" else " ".join(events_of(s)),
            "part": parts.get(s["family"], "ceo")} for s in ss + CEO_STATS])
    write(HERE / "families.csv",
          [{"family": f, "part": parts[f], "stats": sum(s["family"] == f for s in ss)}
           for f in sorted(parts, key=lambda x: (parts[x], x))])
    write(HERE / "links_planned.csv", links)

    print("stats", len(ss), "| families", len(parts), dict(Counter(parts.values())))
    print("planned links", len(links))
    order = ["train", "tune", "final", "half", "ceo"]
    print("position | scored by part | same family | overlap only | CEO copies")
    for pos in POSITIONS:
        mine = [x for x in links if x["position"] == pos]
        sc = Counter(x["part"] for x in mine if not (x["same_family"] or x["overlap"]
                                                      or x["ceo"] == "copy"))
        print(f"{pos:3s}", {k: sc[k] for k in order},
              sum(x["same_family"] for x in mine),
              sum(x["overlap"] and not x["same_family"] for x in mine),
              sum(x["ceo"] == "copy" for x in mine))
    sc = Counter(x["part"] for x in links if not (x["same_family"] or x["overlap"]
                                                   or x["ceo"] == "copy"))
    print("all scored", {k: sc[k] for k in order})


if __name__ == "__main__":
    main()
