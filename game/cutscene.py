"""Scenes played out on a small map: people stand, walk, run and talk, the way the
classics told their stories, with no cutting between still pictures.

A scene's script is a list of lines from the story file. Most are things said
([who, text]); the rest, starting with "@", say who moves where:

    ["@at", who, x, y, facing]      put someone on the map (and show them)
    ["@hide", who]                  take them off it
    ["@shadow", who, true/false]    only a dark shape (someone you can't make out yet)
    ["@walk", who, [[x, y], ...]]   walk there, corner by corner (they keep going while people talk)
    ["@run", who, [[x, y], ...]]    the same, at a run
    ["@dash", who, [[x, y], ...]]   flat out
    ["@face", who, dir]             turn to face up, down, left or right
    ["@still"]                      wait until nobody is moving
    ["@pause", frames]              wait a moment
    ["@jump", who, [x, y]]          over the battlements: up onto them, and gone over the edge
    ["@down", who]                  down the stairs (the hatch): gone
    ["@allies", "arrive"]           your companions come up the stairs and gather behind you
    ["@allies", "gather", dir]      they're already standing together, facing that way
    ["@allies", "face", dir]        they all turn that way
    ["@stop", who]                  stop where they are
    ["@allies", "stairs"]           they walk to the head of the stairs
    ["@allies", "down"]             and go down, one after another
    ["@focus", who or [x, y]]       what the view follows (you, unless told otherwise)
    ["@map", name]                  somewhere else: the screen fades, and the scene goes on there

who: hero, sweetheart, nemesis, or ally1 .. ally5 (in the order they joined you).

A scene can also be played out in one of the lands (Cut(..., world=a World)): the land is drawn
as you'd walk it, you are its walker (only "@face hero" moves you), and anyone else comes and goes
along a way worked out for them beforehand (Cut.paths[who], a list of tiles ending beside you):

    ["@arrive", who]                they come running along their way, and stop beside you
    ["@leave", who]                 they run back the way they came, and are gone
"""
import math

from .art import halls
from .art.tiles import INK, Painter, walker
from .engine.canvas import Canvas, darker, draw_mini, lighter, mini_width, mix

T = 8
VIEW_W, VIEW_H = 100, 60
DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}

MAPS = {
    # the Citadel's roof at night: the parapet all round, the Rift beyond it, the platform
    # in the middle with its steps, braziers, and the hatch you come up by
    "roof": [
        "vvvvvvvvvvvvvvvvvvvv",
        "vBBBBBBBBBBBBBBBBBBv",
        "vB................Bv",
        "vB....f......f....Bv",
        "vB......PPPPP.....Bv",
        "vB......PPPPP.....Bv",
        "vB......PPPPP.....Bv",
        "vB.......sss......Bv",
        "vB................Bv",
        "vB....f......f....Bv",
        "vB................Bv",
        "vB........H.......Bv",
        "vBBBBBBBBBBBBBBBBBBv",
        "vvvvvvvvvvvvvvvvvvvv",
    ],
    # the landing just below the roof: the stairs up, and the stairs on down
    "landing": [
        "#######X######",
        "#............#",
        "#............#",
        "#............#",
        "#............#",
        "#............#",
        "#.....S......#",
        "##############",
    ],
}
HATCH = {"roof": (10, 11), "landing": (7, 1)}
GATHER = {"roof": [(8, 10), (12, 10), (7, 9), (13, 9), (11, 10)],     # where companions stand, behind you
          "landing": [(5, 4), (9, 4), (6, 5), (8, 5), (7, 5)]}


class Actor:
    def __init__(self, look):
        self.look = look
        self.x = self.y = 0.0
        self.facing = "down"
        self.shown = False
        self.shadow = False
        self.route = []             # corners still to walk to
        self.speed = 0.0            # tiles per frame
        self.hop = 0                # frames of a jump over the edge
        self.fall = 0.0
        self.going_down = 0         # frames of going down the stairs
        self.steps = 0.0

    @property
    def moving(self):
        return bool(self.route) or self.hop > 0 or self.going_down > 0


class _Plan:
    """Just enough of a floor's layout for the obsidian hall painter."""

    def __init__(self, rows):
        self.grid = rows
        self.h, self.w = len(rows), len(rows[0])
        self.landings, self.vents, self.boxes = set(), {}, set()
        self.start = next((x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == "S")

    def ch(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            c = self.grid[y][x]
            return "." if c == "S" else c
        return "#"


class Cut:
    def __init__(self, ui, looks, map_name="roof", world=None):
        """looks: {who: look} for everyone who may appear. world: play it out in that land instead."""
        self.ui = ui
        self.S = ui.S
        self.actors = {who: Actor(look) for who, look in looks.items()}
        self.focus = "hero"
        self.fade = 0
        self.cam = None
        self.world = world
        self.paths = {}
        if world:
            self.map_name, self.rows = "land", None
            self.h, self.w = len(world.land.grid), len(world.land.grid[0])
        else:
            self.use_map(map_name)
        self.sprites = {}

    # ----- the map ----------------------------------------------------------------------
    def use_map(self, name):
        self.map_name = name
        self.rows = MAPS[name]
        self.h, self.w = len(self.rows), len(self.rows[0])
        self.map = paint_roof(self.rows, self.S) if name == "roof" else halls.paint(_Plan(self.rows), self.S)
        self.cam = None
        for a in self.actors.values():
            a.shown = False
            a.route = []

    def tile(self, x, y):
        if self.world:
            return "."
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.rows[int(y)][int(x)]
        return "v"

    # ----- people ---------------------------------------------------------------------
    def put(self, who, x, y, facing="down"):
        a = self.actors[who]
        a.x, a.y, a.facing, a.shown = float(x), float(y), facing, True
        a.route, a.hop, a.going_down, a.fall = [], 0, 0, 0.0

    def walk(self, who, corners, speed=1 / 6):
        a = self.actors[who]
        a.route = [tuple(map(float, c)) for c in corners]
        a.speed = speed

    def allies(self):
        return sorted(w for w in self.actors if w.startswith("ally"))

    def step_people(self):
        for a in self.actors.values():
            if not a.shown:
                continue
            if a.route:
                tx, ty = a.route[0]
                dx, dy = tx - a.x, ty - a.y
                dist = math.hypot(dx, dy)
                if dist <= a.speed:
                    a.x, a.y = tx, ty
                    a.route.pop(0)
                else:
                    a.x += dx / dist * a.speed
                    a.y += dy / dist * a.speed
                    a.facing = ("right" if dx > 0 else "left") if abs(dx) > abs(dy) else ("down" if dy > 0 else "up")
                a.steps += a.speed
            elif a.hop > 0:                                  # over the edge: a hop, then gone below
                a.hop -= 1
                hx, hy = DIRS.get(a.facing, (1, 0))      # over the edge the way they were running
                a.x += hx * 0.09
                a.y += hy * 0.09
                a.fall += 0.6 if a.hop < 10 else -0.3
                if a.hop == 0:
                    a.shown = False
            elif a.going_down > 0:
                a.going_down -= 1
                a.fall += 0.45
                if a.going_down == 0:
                    a.shown = False

    def anyone_moving(self):
        return any(a.shown and a.moving for a in self.actors.values())

    # ----- drawing --------------------------------------------------------------------
    def sprite(self, look, facing, frame):
        key = (id(look), facing, frame)
        if key not in self.sprites:
            self.sprites[key] = walker(look, facing, frame, self.S)
        return self.sprites[key]

    def draw_land(self):
        """The land as you'd walk it, with whoever else is in the scene, all in the land's light."""
        w = self.world
        cv = w.draw(lit=False)
        _, _, x0, y0 = w.view()
        S = self.S
        for a in sorted((a for a in self.actors.values() if a.shown), key=lambda a: a.y):
            frame = int(a.steps * 2) % 2 if a.route else 0
            px = int(round((a.x * T + T / 2) * S)) - x0
            py = int(round((a.y * T + T) * S)) - y0
            self.sprite(a.look, a.facing, frame).blit(cv, px, py)
        if w.light:
            from .world import tint
            tint(cv, w.light)
        return cv

    def draw(self):
        self.step_people()
        if self.world:
            return self.draw_land()
        S = self.S
        tick = self.ui.tick
        f = self.focus
        if isinstance(f, str) and f in self.actors and self.actors[f].shown:
            fx, fy = self.actors[f].x, self.actors[f].y
        elif isinstance(f, (list, tuple)):
            fx, fy = f
        else:
            fx, fy = self.w / 2, self.h / 2
        want = (max(0, min(self.w * T - VIEW_W, fx * T + T / 2 - VIEW_W / 2)),
                max(0, min(self.h * T - VIEW_H, fy * T + T / 2 - VIEW_H / 2)))
        if self.cam is None:
            self.cam = want
        else:                                                # the view drifts after whoever it follows
            self.cam = (self.cam[0] + (want[0] - self.cam[0]) * 0.12, self.cam[1] + (want[1] - self.cam[1]) * 0.12)
        x0, y0 = int(round(self.cam[0] * S)), int(round(self.cam[1] * S))
        cam_x, cam_y = x0 / S, y0 / S
        cv = Canvas.__new__(Canvas)
        cv.S, cv.lw, cv.lh = S, VIEW_W, VIEW_H
        cv.w, cv.h = int(VIEW_W * S), int(VIEW_H * S)
        cv.px = [row[x0:x0 + cv.w] for row in self.map.px[y0:y0 + cv.h]]
        if self.map_name == "roof":
            rift(cv, cam_x, cam_y, self.rows, tick)
            for y, row in enumerate(self.rows):
                for x, c in enumerate(row):
                    if c == "f":
                        brazier_fire(cv, x * T - cam_x, y * T - cam_y, tick + x * 5)
        people = []
        for who, a in self.actors.items():
            if not a.shown:
                continue
            lift = {"P": 3.0, "s": 1.5}.get(self.tile(round(a.x), round(a.y)), 0.0)
            frame = int(a.steps * 2) % 2 if a.route else 0
            spr = self.sprite(a.look, a.facing, frame)
            if a.shadow:
                spr = spr.silhouette((14, 8, 24))
            px = int(round((a.x * T + T / 2 - cam_x) * S))
            py = int(round((a.y * T + T - lift + a.fall - cam_y) * S))
            clip = None
            if a.going_down:                                 # sinking into the stairwell
                clip = int(round((a.y * T + T - cam_y) * S))
            people.append((a.y, spr, px, py, clip))
        for _, spr, px, py, clip in sorted(people, key=lambda p: p[0]):
            spr.blit(cv, px, py, clip_y=clip)
        if self.fade:
            k = min(1.0, self.fade / 12)
            for row in cv.px:
                for i, c in enumerate(row):
                    if c is not None:
                        row[i] = mix(c, (0, 0, 0), k)
        return cv

    # ----- playing a script -----------------------------------------------------------------
    def play(self, lines, say, fmt):
        """say(draw, text, who) shows a line; fmt(text) fills in the names."""
        for entry in lines:
            kind = entry[0]
            if not kind.startswith("@"):
                say(self.draw, fmt(entry[1]), kind)
                continue
            if kind == "@at":
                self.put(entry[1], entry[2], entry[3], entry[4] if len(entry) > 4 else "down")
            elif kind == "@hide":
                self.actors[entry[1]].shown = False
            elif kind == "@shadow":
                self.actors[entry[1]].shadow = entry[2]
            elif kind in ("@walk", "@run", "@dash"):
                if entry[1] in self.actors and self.actors[entry[1]].shown:
                    self.walk(entry[1], entry[2], {"@walk": 1 / 6, "@run": 1 / 3, "@dash": 1 / 2}[kind])
            elif kind == "@face":
                if entry[1] == "hero" and self.world:
                    self.world.facing = entry[2]
                elif entry[1] in self.actors:
                    self.actors[entry[1]].facing = entry[2]
            elif kind == "@arrive":
                self.arrive(entry[1])
            elif kind == "@leave":
                way = self.paths[entry[1]][::-1]
                self.walk(entry[1], way, 1 / 3)
                self.wait_still()
                self.actors[entry[1]].shown = False
            elif kind == "@still":
                self.wait_still()
            elif kind == "@pause":
                self.wait(entry[1])
            elif kind == "@jump":
                a = self.actors[entry[1]]
                self.walk(entry[1], [entry[2]], 1 / 3)
                self.wait_still()
                a.hop = 22
            elif kind == "@down":
                a = self.actors[entry[1]]
                a.going_down = 16
                a.facing = "down"
            elif kind == "@allies":
                self.allies_do(entry[1], entry[2] if len(entry) > 2 else None)
            elif kind == "@stop":
                self.actors[entry[1]].route = []
            elif kind == "@focus":
                self.focus = entry[1]
            elif kind == "@map":
                self.wait_still()
                for i in range(12):
                    self.fade = i
                    self.ui.frame(self.draw(), [])
                self.use_map(entry[1])
                for i in range(12, -1, -1):
                    self.fade = i
                    self.ui.frame(self.draw(), [])
            else:
                raise ValueError(kind)

    def arrive(self, who):
        """In a land: they come running along their way and stop beside you, and you turn to each other."""
        way = self.paths[who]
        self.put(who, *way[0])
        self.walk(who, way[1:], 1 / 3)
        self.wait_still()
        a, w = self.actors[who], self.world
        dx, dy = round(a.x) - w.x, round(a.y) - w.y
        w.facing = ("right" if dx > 0 else "left") if abs(dx) > abs(dy) else ("down" if dy > 0 else "up")
        a.facing = {"right": "left", "left": "right", "up": "down", "down": "up"}[w.facing]

    def allies_do(self, what, arg=None):
        allies = self.allies()
        hatch = HATCH[self.map_name]
        spots = GATHER[self.map_name]
        if what == "arrive":                                 # up through the hatch, one after another, to stand behind you
            for i, who in enumerate(allies):
                self.put(who, hatch[0], hatch[1], "up")
                sx, sy = spots[i % len(spots)]
                self.walk(who, [(hatch[0], hatch[1] - 1), (sx, sy)])
                self.wait(10)
        elif what == "face":
            for who in allies:
                if self.actors[who].shown:
                    self.actors[who].facing = arg or "up"
        elif what == "gather":
            for i, who in enumerate(allies):
                self.put(who, *spots[i % len(spots)], facing=arg or "up")
        elif what == "stairs":                               # to the head of the stairs, to wait there
            for i, who in enumerate(allies):
                a = self.actors[who]
                x = hatch[0] - 2 + i
                self.walk(who, [(a.x, hatch[1] - 1), (x, hatch[1] - 1)])
        elif what == "down":
            for who in allies:
                a = self.actors[who]
                if not a.shown:
                    continue
                self.walk(who, [hatch])
                while a.route:
                    self.ui.frame(self.draw(), [])
                a.going_down = 16
                self.wait(6)
        else:
            raise ValueError(what)

    def wait(self, n):
        for _ in range(n):
            self.ui.frame(self.draw(), [])

    def wait_still(self):
        for _ in range(600):
            if not self.anyone_moving():
                return
            self.ui.frame(self.draw(), [])


# =========================================================================
# The roof's art
# =========================================================================
STONE = (72, 60, 92)
STONE2 = (66, 55, 85)
PARAPET = (98, 86, 120)
VOID = (18, 8, 30)


def paint_roof(rows, S):
    h, w = len(rows), len(rows[0])
    cv = Canvas(w * T, h * T, scale=S, fill=VOID)
    p = Painter(cv, S)
    U = 16

    def at(x, y):
        return rows[y][x] if 0 <= x < w and 0 <= y < h else "v"
    for y in range(h):
        for x in range(w):
            c = at(x, y)
            X, Y = x * U, y * U
            if c == "v":
                continue
            if c in ".fHs" or c == "P":
                base = STONE if (x + y) % 2 else STONE2
                p.rect(X, Y, X + 15, Y + 15, base)                       # flagstones
                p.rect(X, Y, X + 15, Y, darker(base, 0.8))
                p.rect(X, Y, X, Y + 15, darker(base, 0.8))
                if (x * 7 + y * 3) % 5 == 0:
                    p.rect(X + 5, Y + 9, X + 9, Y + 9, darker(base, 0.85))
            if c == "P":                                                 # the platform: raised, lighter stone
                p.rect(X, Y, X + 15, Y + 15, (120, 106, 146))
                p.rect(X, Y, X + 15, Y, (150, 136, 176))
                if at(x, y + 1) != "P":
                    p.rect(X, Y + 12, X + 15, Y + 15, (84, 72, 108))       # its front face
                if at(x - 1, y) != "P":
                    p.rect(X, Y, X, Y + 15, (150, 136, 176))
                if at(x + 1, y) != "P":
                    p.rect(X + 15, Y, X + 15, Y + 15, (84, 72, 108))
            elif c == "s":
                for k in range(3):
                    p.rect(X + 1, Y + k * 5, X + 14, Y + k * 5 + 3, mix((140, 126, 166), (84, 72, 108), k / 3))
            elif c == "f":                                               # a brazier's iron bowl and stand
                p.rect(X + 6, Y + 8, X + 9, Y + 15, (40, 34, 46))
                p.rect(X + 2, Y + 4, X + 13, Y + 8, INK)
                p.rect(X + 3, Y + 5, X + 12, Y + 7, (70, 62, 76))
            elif c == "H":                                               # the hatch: stairs going down
                p.rect(X + 1, Y + 1, X + 14, Y + 14, INK)
                for k in range(4):
                    p.rect(X + 2, Y + 2 + k * 3, X + 13, Y + 3 + k * 3, mix((110, 96, 134), (16, 10, 24), k / 4))
            elif c == "B":                                               # the parapet, with its crenels
                p.rect(X, Y, X + 15, Y + 15, PARAPET)
                p.rect(X, Y, X + 15, Y + 1, lighter(PARAPET, 0.25))
                p.rect(X, Y + 14, X + 15, Y + 15, darker(PARAPET, 0.7))
                if (x + y) % 2 == 0:
                    p.rect(X + 4, Y + 4, X + 11, Y + 11, darker(PARAPET, 0.8))
    return cv


def rift(cv, cam_x, cam_y, rows, tick):
    """Beyond the parapet, the Rift: dark, with streaks of light whirling past."""
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != "v":
                continue
            X, Y = x * T - cam_x, y * T - cam_y
            if X < -8 or Y < -8 or X > VIEW_W or Y > VIEW_H:
                continue
            ph = (tick * 0.7 + x * 13 + y * 7) % 24
            if ph < 8:
                cv.line(X + ph, Y + 2 + (x % 3) * 2, X + ph + 3, Y + 1 + (x % 3) * 2, (120, 70, 170))
            if (x * 5 + y * 11 + tick // 6) % 9 == 0:
                cv.set(X + (x * 3) % 7, Y + (y * 5) % 7, (210, 170, 255))


def brazier_fire(cv, X, Y, tick):
    for k, dx in enumerate((2.5, 4, 5.5)):
        hgt = 3 + math.sin(tick * 0.3 + k * 2) * 1.2
        cv.polygon([(X + dx - 1.2, Y + 2.5), (X + dx, Y + 2.5 - hgt), (X + dx + 1.2, Y + 2.5)], (240, 130, 50))
        cv.polygon([(X + dx - 0.6, Y + 2.5), (X + dx, Y + 2.5 - hgt * 0.55), (X + dx + 0.6, Y + 2.5)], (255, 224, 140))
