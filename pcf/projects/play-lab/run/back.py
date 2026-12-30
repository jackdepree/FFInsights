"""The back: what he can see, the lanes he weighs, and the three simple backs (RULES.md)."""

from __future__ import annotations

from math import hypot

from world import DT, T_HANDOFF, Play

OFFSETS = (-5.0, -3.75, -2.5, -1.25, 0.0, 1.25, 2.5, 3.75, 5.0)
SEES_BACK = -0.17  # ahead and beside: cosine of 100 degrees from straight upfield
HIDE = 0.35
NOISE = 0.35  # yd, sd of his guess of a lane's room
SWITCH = 0.4  # a new lane must be this much better
KINDS = ("smart", "called", "random", "all")


class Back:
    def __init__(self, kind: str):
        assert kind in KINDS, kind
        self.kind = kind
        self.target = None  # x of the lane he is running for
        self.memory: dict = {}
        self.looks = 0
        self.next_look = T_HANDOFF
        self.cut_time = None  # first time he left the called lane
        self.hidden: set = set()

    def see(self, play: Play) -> None:
        """Update where he thinks everyone is. A hidden man stays where last seen."""
        rb = play.men["RB"]
        self.hidden = set()
        for n, m in play.men.items():
            if n in ("RB", "QB"):
                continue
            if self.kind != "all":
                lx, ly = m.x - rb.x, m.y - rb.y
                length = hypot(lx, ly) + 1e-9
                blocked = ly / length < SEES_BACK
                for o in play.men.values():
                    if blocked:
                        break
                    if o is m or o.name in ("RB", "QB"):
                        continue
                    along = ((o.x - rb.x) * lx + (o.y - rb.y) * ly) / length**2
                    if 0.05 < along < 0.95 and hypot(o.x - rb.x - along * lx, o.y - rb.y - along * ly) < HIDE:
                        blocked = True
                if blocked:
                    self.hidden.add(n)
                    continue
            self.memory[n] = (m.x, m.y, m.vx, m.vy, m.offense, bool(m.on))

    def room(self, rb, x: float, y: float) -> tuple[float, float, float]:
        """Least room on the way to (x, y), and the heading."""
        dx, dy = x - rb.x, y - rb.y
        length = hypot(dx, dy) + 1e-9
        ux, uy = dx / length, dy / length
        speed = max(rb.speed, 6.0)
        least = 3.0
        for frac in (0.33, 0.66, 1.0):
            s = length * frac
            tau = min(s / speed, 1.5)
            px, py = rb.x + ux * s, rb.y + uy * s
            for mx, my, mvx, mvy, mate, held in self.memory.values():
                d = hypot(px - mx - mvx * tau, py - my - mvy * tau)
                if mate:
                    d -= 0.7
                elif held:
                    d -= 0.9
                else:
                    d -= 1.0 + 3.0 * max(0.0, tau - 0.25)
                least = min(least, d)
        return max(least, -3.0), ux, uy

    def _score(self, play: Play, x: float, j: int) -> float:
        rb = play.men["RB"]
        y = max(rb.y + 3.0, 1.0)
        least, ux, uy = self.room(rb, x, y)
        turn = 0.0
        if rb.speed > 1.0:
            turn = 1.0 - (ux * rb.vx + uy * rb.vy) / rb.speed
        score = least + 1.2 * uy - 0.5 * turn
        if rb.y < 0 and abs(x - play.aim) < 0.01:
            score += 0.3
        if abs(x) > 25:
            score -= 3.0
        if self.kind == "smart":
            score += NOISE * play.dice["noise"][self.looks % 100][j]
        return score

    def decide(self, play: Play) -> None:
        rb = play.men["RB"]
        lanes = [rb.x + o for o in OFFSETS] + [play.aim]
        if self.kind == "random":
            if self.target is None:
                self.target = lanes[int(play.dice["lane"] * len(lanes))]
            return
        scores = [self._score(play, x, j) for j, x in enumerate(lanes)]
        best = max(range(len(lanes)), key=scores.__getitem__)
        if self.target is None:
            self.target = play.aim
        keep = self._score(play, self.target, 10)
        if scores[best] > keep + SWITCH:
            self.target = lanes[best]
        if self.cut_time is None and abs(self.target - play.aim) > 1.0:
            self.cut_time = play.t
        self.looks += 1

    def want(self, play: Play) -> tuple:
        rb, t = play.men["RB"], play.t
        if self.kind in ("smart", "all"):
            if round(t / DT) % 2 == 0:
                self.see(play)
        if t < T_HANDOFF - 1e-6:  # to the handoff, along the called track
            dx, dy = play.aim - rb.x, -rb.y
            d = hypot(dx, dy)
            return 6.0 * dx / d, 6.0 * dy / d
        if self.kind == "called":
            self.target = play.aim
        elif t >= self.next_look - 1e-6:
            self.decide(play)
            self.next_look = t + (0.1 if self.kind == "all" else 0.3)
        if self.kind in ("called", "random"):
            if rb.y > 0.5:
                return 0.0, rb.top
            x, y = self.target, 1.0
            speed = rb.top
        else:
            x, y = self.target, max(rb.y + 3.0, 1.0)
            speed = rb.top if (self.cut_time is not None or rb.y >= -1.0) else 0.75 * rb.top
        dx, dy = x - rb.x, y - rb.y
        d = hypot(dx, dy) + 1e-9
        return speed * dx / d, speed * dy / d


def run_play(run: str, box: int, dice: dict, kind: str = "smart", on_step=None) -> tuple[Play, Back]:
    play, back = Play(run, box, dice), Back(kind)
    if on_step:
        on_step(play, back)
    while not play.end:
        play.step(back.want(play))
        if on_step:
            on_step(play, back)
    return play, back
