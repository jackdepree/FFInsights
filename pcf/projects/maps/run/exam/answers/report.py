"""Renders ANSWERS.md from results.json and check.json."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
res = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
check = json.loads((HERE / "check.json").read_text(encoding="utf-8"))

# claim -> (what D is, scale to the unit shown, unit)
UNIT = {
    1: ("share to his side, without minus with", 100, "points"), 2: ("shotgun minus under center", 1, "yards"),
    3: ("runner games minus pocket games", 1, "yards"), 4: ("var(beyond 10) minus var(first 10)", 1, "yards²"),
    5: ("without minus full", 1, "yards"), 6: ("extra run rate after a long run", 100, "points"),
    7: ("after minus ordinary", 1, "yards"), 8: ("5+ DB minus 4 or fewer", 1, "yards"),
    9: ("without minus full", 1, "yards"), 10: ("WR minus back success", 100, "points"),
    11: ("stuffs, without minus full", 100, "points"), 12: ("sneak minus handoff", 100, "points"),
    13: ("new coach minus kept", 100, "points"), 14: ("lightest minus heaviest third", 1, "yards"),
    15: ("run rate over expected, without minus full", 100, "points"), 16: ("stuffs, slowest minus fastest", 100, "points"),
    17: ("success, without minus full", 100, "points"), 18: ("motion minus none", 100, "points"),
    19: ("stuffs, backup minus usual", 100, "points"), 20: ("heavy minus three receivers", 100, "points"),
    21: ("yards before contact, without minus full", 1, "yards"), 22: ("stuffs, rookie minus veteran", 100, "points"),
    23: ("box, backup minus usual", 1, "defenders"), 24: ("stuffs, lightest minus heaviest", 100, "points"),
    25: ("carry 16+ minus carries 1-10", 1, "yards"), 26: ("end minus inside, 10+ rate", 100, "points"),
    27: ("10+ rate, without minus full", 100, "points"), 28: ("stuffs, one-back minus fullback", 100, "points"),
    29: ("box, without minus full", 1, "defenders"), 30: ("under center minus shotgun", 100, "points"),
}


def fmt(x, unit):
    return f"{x:.4f}" if unit == "yards²" else f"{x:.2f}" if unit in ("points",) else f"{x:.3f}"


def rows(info):
    return "; ".join(f"{k.replace('_', ' ')} {v:,}" for k, v in info.items()
                     if not k.startswith("var_") and not k.endswith("_used"))


lines = ["# The run exam: answers", "",
         "**Sealed.** The page's writer and its readers must not open this before the readers' chances are in.", "",
         "Decided by `score.py` under [`../RULES.md`](../RULES.md), unchanged, on 2016-2024. "
         "\"Close\" means the 90% interval (team-seasons resampled, 2,000 draws, seed 1) includes the threshold; "
         "the point estimate still decides.", "",
         "| # | Type | Answer | Deciding number | Needed | 90% interval | Close | Rows |", "|---|---|---|---|---|---|---|---|"]
for k in range(1, 31):
    r = res[str(k)]
    what, scale, unit = UNIT[k]
    op, thr = r["rule"].split()
    lo, hi = (v * scale for v in r["interval90"])
    lines.append(f"| {k} | {r['type']} | **{r['verdict']}** | {fmt(r['D'] * scale, unit)} {unit} ({what}) | "
                 f"{op} {float(thr) * scale:g} | {fmt(lo, unit)} to {fmt(hi, unit)} | "
                 f"{'**close**' if r.get('close') else ''} | {rows(r['rows'])} |")

lines += ["", "## Checks", "",
          f"- **A second count** (`check.py`: plain loops, no shared code) of claims {', '.join(check)}: "
          f"{sum(c['same'] for c in check.values())} of {len(check)} give the same deciding number to within 1e-9. "
          "The same session wrote both, so it catches coding slips, not a shared misreading of a rule.",
          f"- **Joins:** the highest failure share was {res['1']['join_fail']:.1%} (claim 1's depth-chart side, limit 20%); "
          f"every other claim was under {max(v['join_fail'] for k, v in res.items() if k != '1') + 0.0001:.2%} (limit 5%).",
          "- **Second run:** `results.json` and `check.json` came out byte for byte the same.", "",
          "## Choices where the rules were silent", "",
          "None changes a rule. None was tried more than one way.", "",
          "- Claims 14, 24: equal mean weights were split between thirds in season, week, team order. "
          "Claim 16: equal times in player-id order.",
          "- Claims 9, 29: a regular with no id match has no target average and does not count as the claim's man.",
          "- Claim 23: the minimum of 300 backup games was counted after dropping snaps with no box.",
          "- Claim 10: the minimum of 1,000 was applied to the receiver runs in usable strata, as the rule says.",
          ""]
(HERE / "ANSWERS.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
print("written")
