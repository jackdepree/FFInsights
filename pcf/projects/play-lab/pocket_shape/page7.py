"""Write viewer_shape7.html: six plays of 1.4 (RULES_SHAPE7.md), and print every man's depth."""

from __future__ import annotations

import json
from types import SimpleNamespace

import numpy as np
import page
import shape2
import shape3
import shape7
import sim
import sim3
import sim6
import viewer
from real import OUT

SEED, N_DRAWN, N_PLAYS, N_RUSH = 1404, 40000, 6, 4
THROW = 3.5  # s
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


def main() -> None:
    kept = json.loads((OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())
    knobs = {**{k: kept[0][k] for k in ("bust", "R", "d", "ps")}, "lr": 1e-6}
    dice = dict(sim3.draws(N_DRAWN, SEED), **shape2.draws(N_DRAWN, SEED))
    drawn = [{k: v[i : i + 1] for k, v in dice.items()} for i in range(N_DRAWN)]
    o = sim6.run(N_RUSH, dice, np.array([THROW], np.float32), knobs, on=shape7.CHANGES)
    countered = (o["t_counter"] <= np.minimum(THROW, o["time"])[:, None]).any(1)
    snap = int(np.flatnonzero(o["quick"].any(1))[0])
    cut = next(int(i) for i in np.flatnonzero(countered) if i != snap)
    print("plays with a counter:", int(countered.sum()), "of", N_DRAWN, "| first is draw", cut + 1)
    others = [i for i, d in enumerate(drawn) if i not in (snap, cut) and page._outside(d)]
    chosen = sorted([snap, cut, *others[: N_PLAYS - 2]])
    print("snap winner: play", chosen.index(snap) + 1, "| counter: play", chosen.index(cut) + 1)

    def run(n_rush, dr, q, kn, record=False):
        """1.4, cut at the throw: a pressured play would otherwise run on."""
        o = sim6.run(n_rush, dr, q, kn, record=record, on=shape7.CHANGES)
        LEFT.append(float(o["t_esc"][0]))
        o["frames"] = [f for f in o["frames"] if f["t"] <= THROW + 1e-6]
        o["pressure"] &= o["t_press"] <= THROW
        o["sack"] &= o["time"] <= THROW
        o["time"] = np.minimum(o["time"], THROW)
        o["T"] = np.minimum(o["T"], THROW)
        return o

    viewer.sim = SimpleNamespace(run=run, FIXED=sim.FIXED, FRONTS=sim.FRONTS, LINE=sim.LINE)
    q = np.array([THROW], np.float32)
    plays = []
    for i in chosen:
        play = viewer.one_play(N_RUSH, drawn[i], q, knobs)
        bust = np.full((1, 1), knobs["bust"], np.float32)
        for r in np.flatnonzero(sim3._unblocked(N_RUSH, drawn[i], bust)[0, :N_RUSH]):
            play["caption"][r] = f"Nobody blocked {play['rushers'][r]}."
        if LEFT[-1] <= THROW:
            play["caption"].append(f"The quarterback left the pocket at {LEFT[-1]:.1f} s.")
        if play["end"] != "SACK":
            play["outcome"] = f"No sack; the ball goes at {THROW} s."
            play["end"] = "BALL GONE"
        plays.append(play)
    data = dict(build="v1.4", step=sim.FIXED["dt"], R=round(knobs["R"], 2), plays=plays)
    html = page._template().replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    html = page._swap(
        html,
        "The throw is held back (up to 8 seconds), and all six plays",
        f"The throw is held back to {THROW} seconds, where every play stops, and all six plays",
    )
    html = page._swap(
        html,
        "and all six plays were picked because an edge rusher goes outside.",
        "and the six plays were picked to include a rusher who wins at the snap and an end who cuts "
        "inside; the other four because an edge rusher goes outside.",
    )
    html = _more_buttons(html)
    path = viewer.HERE.parent / "pocket_shape" / "viewer_shape7.html"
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
