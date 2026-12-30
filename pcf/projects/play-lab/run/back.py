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
SPEEDS = (4.0, 5.5)  # yd/s until he plants: the two versions of 1.3
PRESS = SPEEDS[0]
MESH = 3.0  # yd/s to the handoff


class Back:
    def __init__(self, kind: str, press: float = PRESS):
        assert kind in KINDS, kind
        self.press = press
        self.expect = None  # a free man the call says will be blocked
        self.kind = kind
        self.target = None  # x of the lane he is running for
        self.memory: dict = {}
        self.looks = 0
        self.next_look = T_HANDOFF
        self.cut_time = None  # first time he left the called lane
        self.hidden: set = set()
        self.plant_time = None
        self.shoulder = False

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
            for name, (mx, my, mvx, mvy, mate, held) in self.memory.items():
                held = held or name == self.expect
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

    def _near(self, play: Play, reach: float):
        """The nearest seen free defender ahead within ``reach``, or None."""
        rb = play.men["RB"]
        found = [
            (hypot(x - rb.x, y - rb.y), x, y)
            for x, y, _, _, mate, held in (self.memory.values() if self.kind in ("smart", "all") else
                                           [(m.x, m.y, m.vx, m.vy, m.offense, bool(m.on)) for n, m in play.men.items() if n not in ("RB", "QB")])
            if not mate and not held and y > rb.y and hypot(x - rb.x, y - rb.y) < reach
        ]
        return min(found) if found else None

    def _shoulder(self, play: Play) -> None:
        rb = play.men["RB"]
        man = self._near(play, 2.5)
        if man is None or self.target is None:
            return
        dx, dy = self.target - rb.x, max(rb.y + 3.0, 1.0) - rb.y
        h = hypot(dx, dy) + 1e-9
        off = abs((man[1] - rb.x) * -dy / h + (man[2] - rb.y) * dx / h)
        lanes = [rb.x + o for o in OFFSETS] + [play.aim]
        best = max(self.room(rb, x, max(rb.y + 3.0, 1.0))[0] for x in lanes)
        if off < 0.75 and best < 0:
            self.shoulder = play.shoulder = True
            self.target = man[1]

    def want(self, play: Play) -> tuple:
        rb, t = play.men["RB"], play.t
        # a gap back knows the puller has the end, until the end has beaten him
        self.expect = "RE" if play.run_call == "gap" and ("LG", "RE") not in play.beaten else None
        if self.kind in ("smart", "all"):
            if round(t / DT) % 2 == 0:
                self.see(play)
        if t < T_HANDOFF - 1e-6:  # to the handoff, along the called track
            dx, dy = play.aim - rb.x, -rb.y
            d = hypot(dx, dy)
            return MESH * dx / d, MESH * dy / d
        if self.target is None:  # the handoff
            if self.kind == "called":
                self.target = play.aim
            else:
                self.decide(play)
            self.next_look = t + 0.3
        if self.plant_time is None and (rb.y >= -1.5 or t >= 2.9 - 1e-6 or self._near(play, 2.0)):
            self.plant_time = t
            if self.kind in ("smart", "all"):
                self.decide(play)
                self._shoulder(play)
                self.next_look = t + 0.3
        planted = self.plant_time is not None
        if self.kind in ("smart", "all") and not self.shoulder and t >= self.next_look - 1e-6:
            self.decide(play)
            if planted:
                self._shoulder(play)
            self.next_look = t + (0.1 if self.kind == "all" else 0.3)
        if self.kind in ("called", "random") and rb.y > 0.5:
            return 0.0, rb.top
        x = self.target
        y = max(rb.y + 3.0, 1.0)
        speed = rb.top if planted else self.press
        dx, dy = x - rb.x, y - rb.y
        d = hypot(dx, dy) + 1e-9
        return speed * dx / d, speed * dy / d


def run_play(
    run: str, box: int, dice: dict, kind: str = "smart", on_step=None, press: float = PRESS
) -> tuple[Play, Back]:
    play, back = Play(run, box, dice), Back(kind, press)
    if on_step:
        on_step(play, back)
    while not play.end:
        play.step(back.want(play))
        if on_step:
            on_step(play, back)
    return play, back
