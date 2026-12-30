"""Write viewer_shape10.html: six plays of 1.8 (RULES_SHAPE10.md), and print every man's depth."""

from __future__ import annotations

import json
from types import SimpleNamespace

import numpy as np
import page
import polars as pl
import real
import shape2
import shape3
import shape10
import sim
import sim3
import sim6
import viewer
from real import OUT

SEED, N_DRAWN, N_PLAYS, N_RUSH = 1808, 4000, 6, 4
THROWS = (2.0, 5.0)  # s, each play its own, from the real four-man throw times
DEPTHS = (1.5, 2.5, 3.5)
LEFT: list = []
# more one-tap questions, all optional (the CEO asked for them, 2026-12-30)
EXTRA = (
    ("edge", "Edge rushers' depth", ("too shallow", "right", "too deep")),
    ("inside", "Inside push", ("too little", "right", "too much")),
    ("when", "When the QB moves", ("too early", "right", "too late")),
    ("leave", "Should the QB have left the pocket? (left and right as you see it)", ("stay", "leave left", "leave right")),
    ("thrown", "Would he have thrown by now?", ("yes", "no")),
    ("worst", "What looks worst?", ("rushers", "linemen", "QB", "nothing")),
    ("linemen", "If linemen, what?", ("chasing too far", "crowding the QB", "beaten too easily", "moving oddly")),
)


def _more_buttons(html: str) -> str:
    """Add EXTRA under the earlier questions; a second tap clears an answer."""
    rows = "".join(
        f'  <p>{text}</p>\n  <div class="row">'
        + "".join(f'<button class="ask" data-q="{key}" data-v="{v}">{v[0].upper() + v[1:]}</button>' for v in options)
        + "</div>\n"
        for key, text, options in EXTRA
    )
    html = page._swap(html, '  <textarea id="notes"', rows + '  <textarea id="notes"')
    html = page._swap(
        html,
        "  (answers[p] = answers[p] || {})[b.dataset.q] = b.dataset.v; save();\n",
        "  const a = answers[p] = answers[p] || {}, q = b.dataset.q, off = a[q] === b.dataset.v;\n"
        "  if (off) delete a[q]; else a[q] = b.dataset.v; save();\n",
    )
    html = page._swap(html, 'x.classList.toggle("on", x === b));\n});\n$("notes")', 'x.classList.toggle("on", !off && x === b));\n});\n$("notes")')
    html = page._swap(html, "if (a && (a.v || a.notes || a.ground || a.qb))", "if (a && Object.values(a).some(Boolean))")
    names = json.dumps([[key, text.split("?")[0].split(" (")[0]] for key, text, _ in EXTRA])
    return page._swap(
        html,
        '(a.ground || "-") + " | QB moves: " + (a.qb || "-")',
        '(a.ground || "-") + " | QB moves: " + (a.qb || "-") + '
        + names + '.filter(([k]) => a[k]).map(([k, n]) => " | " + n + ": " + a[k]).join("")',
    )


ON = shape10.CHANGES


def main() -> None:
    kept = json.loads((OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())
    knobs = {**{k: kept[0][k] for k in ("bust", "R", "d", "ps")}, "lr": 1e-6}
    dice = dict(sim3.draws(N_DRAWN, SEED), **shape2.draws(N_DRAWN, SEED))
    drawn = [{k: v[i : i + 1] for k, v in dice.items()} for i in range(N_DRAWN)]
    main_ = pl.concat([real.dropbacks(y).filter(pl.col("rushers") == 4) for y in real.MAIN])
    clock = np.asarray(real.clock(main_), np.float32)
    throws = np.clip(np.random.default_rng(SEED).choice(clock, N_DRAWN), *THROWS).astype(np.float32)

    def looked(i):
        """(a man tried a second time, the play is a sack) before its throw."""
        o = sim6.run(N_RUSH, drawn[i], throws[i : i + 1], knobs, on=ON)
        sack = bool(o["sack"][0] and o["time"][0] <= throws[i])
        first, last = o["miss_at"][0, :N_RUSH], o["t_miss"][0, :N_RUSH]
        shown = (np.asarray(last) <= throws[i] + 1e-4) & (np.nan_to_num(np.asarray(last) - first) > 0.1)
        again = bool(shown.any())
        by = int(o["sack_by"][0])
        return again or (sack and first[by] < o["time"][0] - 0.1), sack

    retried = next(i for i in range(N_DRAWN) if looked(i)[0])
    sacked = next(i for i in range(N_DRAWN) if i != retried and looked(i)[1])
    others = []
    for i, d in enumerate(drawn):
        if i not in (retried, sacked) and page._outside(d):
            others.append(i)
        if len(others) == N_PLAYS - 2:
            break
    chosen = sorted([retried, sacked, *others])
    print("second try: play", chosen.index(retried) + 1, "| sack picked for: play", chosen.index(sacked) + 1)
    print("throw times:", [round(float(throws[i]), 2) for i in chosen])

    def run(n_rush, dr, q, kn, record=False):
        """1.7, cut at the throw: a pressured play would otherwise run on."""
        o = sim6.run(n_rush, dr, q, kn, record=record, on=ON)
        throw = float(q[0])
        LEFT.append(float(o["t_esc"][0]))
        o["frames"] = [f for f in o["frames"] if f["t"] <= throw + 1e-6]
        o["pressure"] &= o["t_press"] <= throw
        o["sack"] &= o["time"] <= throw
        o["time"] = np.minimum(o["time"], throw)
        o["T"] = np.minimum(o["T"], throw)
        return o

    viewer.sim = SimpleNamespace(run=run, FIXED=sim.FIXED, FRONTS=sim.FRONTS, LINE=sim.LINE)
    plays = []
    for i in chosen:
        q = throws[i : i + 1]
        throw = round(float(q[0]), 1)
        play = viewer.one_play(N_RUSH, drawn[i], q, knobs)
        bust = np.full((1, 1), knobs["bust"], np.float32)
        for r in np.flatnonzero(sim3._unblocked(N_RUSH, drawn[i], bust)[0, :N_RUSH]):
            play["caption"][r] = f"Nobody blocked {play['rushers'][r]}."
        if LEFT[-1] <= float(q[0]):
            play["caption"].append(f"The quarterback left the pocket at {LEFT[-1]:.1f} s.")
        if play["end"] != "SACK":
            play["outcome"] = f"No sack; the ball goes at {throw} s."
            play["end"] = "BALL GONE"
        plays.append(play)
    data = dict(build="v1.8", step=sim.FIXED["dt"], R=round(knobs["R"], 2), plays=plays)
    html = page._template().replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    html = page._swap(
        html,
        "The throw is held back (up to 8 seconds), and all six plays",
        "Each play has its own throw time (real four-man times, held to 2 to 5 seconds), where it stops, and all six plays",
    )
    html = page._swap(
        html,
        "and all six plays were picked because an edge rusher goes outside.",
        "and the six plays were picked to include a second try after a miss and a sack; the other four because an edge rusher goes outside.",
    )
    html = _more_buttons(html)
    path = viewer.HERE.parent / "pocket_shape" / "viewer_shape10.html"
    path.write_text(html, encoding="utf-8", newline="\n")

    print("drawn numbers", [i + 1 for i in chosen], "| kB", path.stat().st_size // 1024)
    step = sim.FIXED["dt"]
    for n, p in enumerate(plays, 1):
        print(f"\nPlay {n}: {p['outcome']} {' '.join(p['caption'])}")
        names = ["QB", *p["rushers"], *p["blockers"]]
        for at in DEPTHS:
            f = min(round(at / step), len(p["frames"]) - 1)
            xy = np.array(p["frames"][f][0]).reshape(-1, 2) / 100
            cells = " ".join(f"{m} {-y:4.1f}" for m, (_, y) in zip(names, xy, strict=True))
            gap = np.linalg.norm(xy[1 : 1 + len(p["rushers"])] - xy[0], axis=1)
            who = p["rushers"][int(gap.argmin())]
            print(f"  {f * step:.1f}s depth: {cells} | nearest to QB {who} {gap.min():.1f}, QB x {xy[0, 0]:.1f}")
        last = np.array(p["frames"][-1][0]).reshape(-1, 2) / 100
        print(f"  end {(len(p['frames']) - 1) * step:.1f}s: QB at x {last[0, 0]:.1f}, depth {-last[0, 1]:.1f}")


if __name__ == "__main__":
    main()
