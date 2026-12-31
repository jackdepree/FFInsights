"""Write viewer_shape.html: six plays of version 1.3b, drawn by the rule in PAGE_SHAPE.md."""

from __future__ import annotations

import json
from types import SimpleNamespace

import numpy as np
import shape2
import sim
import sim3
import sim6
import viewer
from real import OUT

SEED, N_DRAWN, N_PLAYS, N_RUSH = 6130, 60, 6, 4
HOLD = 8.0  # s; the throw is held back
QUESTIONS = (
    ("ground", "Does the tackle give the right amount of ground?"),
    ("qb", "Does the quarterback move the way he should?"),
)


def _outside(dr: dict) -> bool:
    """An edge man takes the outside path (known before the play runs)."""
    kind = sim6._layout(N_RUSH, dr["side"])[1]
    path = shape2.pick_path(dr["u_path"], kind)
    return bool((path == 1)[0, :N_RUSH].any())


def _swap(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, old
    return text.replace(old, new)


def _template() -> str:
    """The earlier viewer's page with the two questions added."""
    html = (viewer.HERE / "viewer_template.html").read_text(encoding="utf-8")
    html = _swap(
        html,
        "For each play, say whether it looks like football. Answers are saved in this browser.",
        "For each play, say whether it looks like football. The throw is held back (up to 8 seconds), "
        "and all six plays were picked because an edge rusher goes outside. Answers are saved in "
        "this browser.",
    )
    asks = "".join(
        f'  <p>{text}</p>\n  <div class="row">'
        + "".join(
            f'<button class="ask" data-q="{key}" data-v="{v.lower()}">{v}</button>'
            for v in ("Yes", "No", "Unsure")
        )
        + "</div>\n"
        for key, text in QUESTIONS
    )
    html = _swap(
        html,
        '  <textarea id="notes"',
        asks + '  <textarea id="notes"',
    )
    html = _swap(
        html,
        '  $("toggle").textContent = "Pause";\n  draw();\n}',
        '  $("toggle").textContent = "Pause";\n'
        '  document.querySelectorAll(".ask").forEach(b => b.classList.toggle("on", b.dataset.v === a[b.dataset.q]));\n'
        "  draw();\n}",
    )
    html = _swap(
        html,
        '$("notes").oninput =',
        'document.querySelectorAll(".ask").forEach(b => b.onclick = () => {\n'
        "  (answers[p] = answers[p] || {})[b.dataset.q] = b.dataset.v; save();\n"
        '  document.querySelectorAll(".ask[data-q=" + b.dataset.q + "]").forEach(x => x.classList.toggle("on", x === b));\n'
        "});\n"
        '$("notes").oninput =',
    )
    # a play that goes past the usual view is zoomed out, never cropped
    html = _swap(html, "const X0 = -9, X1 = 9, Y0 = -11.5, Y1 = 5.5;", "let X0 = -9, X1 = 9, Y0 = -11.5;\nconst Y1 = 5.5;")
    html = _swap(
        html,
        "  const pl = play();\n",
        "  const pl = play();\n"
        "  const pts = pl.frames.flatMap(f => f[0]), xs = pts.filter((v, i) => i % 2 === 0), ys = pts.filter((v, i) => i % 2);\n"
        "  X1 = Math.max(9, Math.ceil(Math.max(...xs.map(Math.abs)) / 100) + 1); X0 = -X1;\n"
        "  Y0 = Math.min(-11.5, Math.floor(Math.min(...ys) / 100) - 1.5);\n"
        '  cv.style.maxWidth = "calc(62vh * " + (X1 - X0) / (Y1 - Y0) + ")";\n',
    )
    html = _swap(html, "for (let y = -10; y <= 5; y += 5)", "for (let y = Math.ceil(Y0 / 5) * 5; y <= 5; y += 5)")
    html = _swap(html, "ctx.moveTo(X(5), Y(-11)); ctx.lineTo(X(8), Y(-11));", "ctx.moveTo(X(5), Y(Y0 + .5)); ctx.lineTo(X(8), Y(Y0 + .5));")
    html = _swap(html, 'ctx.fillText("3 yards", X(6.5), Y(-11) - 5);', 'ctx.fillText("3 yards", X(6.5), Y(Y0 + .5) - 5);')
    html = _swap(html, "  draw();\n}\nfunction frame", "  size();\n}\nfunction frame")
    html = _swap(html, "if (a && (a.v || a.notes))", "if (a && (a.v || a.notes || a.ground || a.qb))")
    return _swap(
        html,
        '(a.v || "no verdict") + (a.notes',
        '(a.v || "no verdict") + " | tackle ground: " + (a.ground || "-") + " | QB moves: " + (a.qb || "-") + (a.notes',
    )


def main() -> None:
    kept = json.loads((OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())
    knobs = {**{k: kept[0][k] for k in ("bust", "R", "d", "ps")}, "lr": 1e-6}
    dice = dict(sim3.draws(N_DRAWN, SEED), **shape2.draws(N_DRAWN, SEED))
    drawn = [{k: v[i : i + 1] for k, v in dice.items()} for i in range(N_DRAWN)]
    chosen = [i for i, d in enumerate(drawn) if _outside(d)][:N_PLAYS]

    def run(n_rush, dr, q, kn, record=False):
        return sim6.run(n_rush, dr, q, kn, record=record, on=shape2.CHANGES)

    viewer.sim = SimpleNamespace(run=run, FIXED=sim.FIXED, FRONTS=sim.FRONTS, LINE=sim.LINE)
    q = np.array([HOLD], np.float32)
    plays = []
    for i in chosen:
        play = viewer.one_play(N_RUSH, drawn[i], q, knobs)
        bust = np.full((1, 1), knobs["bust"], np.float32)
        for r in np.flatnonzero(sim3._unblocked(N_RUSH, drawn[i], bust)[0, :N_RUSH]):
            play["caption"][r] = f"Nobody blocked {play['rushers'][r]}."
        if play["end"] != "SACK":
            seconds = (len(play["frames"]) - 1) * sim.FIXED["dt"]
            play["outcome"] = f"No sack; the throw was held back ({seconds:.1f} s shown)."
            play["end"] = "NO SACK"
        plays.append(play)
    data = dict(build="v1.3b", step=sim.FIXED["dt"], R=round(knobs["R"], 2), plays=plays)
    html = _template().replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    path = viewer.HERE.parent / "pocket_shape" / "viewer_shape.html"
    path.write_text(html, encoding="utf-8", newline="\n")
    xy = np.array([f[0] for p in plays for f in p["frames"]], float).reshape(-1, 2) / 100
    print("drawn numbers", [i + 1 for i in chosen], "| kB", path.stat().st_size // 1024)
    print("x", xy[:, 0].min(), xy[:, 0].max(), "y", xy[:, 1].min(), xy[:, 1].max())
    for i, p in enumerate(plays):
        print(i + 1, p["outcome"], "|", " ".join(p["caption"]))


if __name__ == "__main__":
    main()
