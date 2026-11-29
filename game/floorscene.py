"""Walking a floor of the Citadel: the scene, the Master's loose creatures and the wisps,
and the robot that finds its way through for the playtests. The rules are in floors.py.
"""
from .floors import DIRS

T = 8                       # tile size in logical pixels
VIEW_W, VIEW_H = 100, 60
GAZE = {"look": 4, "patrol": 3}
SIGHT = 2.6                 # on a dark floor: how far you can see, in tiles (a lit brazier lights more)
LAMP = 3.6


class Loose:
    """One of the Master's creatures loose on the floor: a lookout, or a patrol."""

    def __init__(self, spot, mon):
        self.mon = mon
        self.kind = spot["kind"]
        self.facing = "down"                             # their pictures face you, the viewer: down the map
        if self.kind == "look":
            self.pos, self.route = tuple(spot["at"]), None
        else:
            self.route = [tuple(p) for p in spot["route"]]
            self.pos = self.route[0]
            self.leg = 1
        self.beaten = False
        self.alarm = 0


class Wisp:
    """A wisp: riding a vent's gust (or a sluice's current), or drifting to and fro along a route."""

    def __init__(self, path, delay):
        if isinstance(path, tuple):
            self.vent, self.route = path, None
        else:
            self.vent = None
            self.route = []                              # every tile along the route's corners
            pts = [tuple(p) for p in path]
            for a, b in zip(pts, pts[1:]):
                dx = (b[0] > a[0]) - (b[0] < a[0])
                dy = (b[1] > a[1]) - (b[1] < a[1])
                p = a
                while p != b:
                    self.route.append(p)
                    p = (p[0] + dx, p[1] + dy)
            self.route.append(pts[-1])
            self.route += self.route[-2:0:-1]            # and back again
        self.at = -1                 # index along the gust or route; -1 while waiting
        self.wait = delay


class Scene:
    """Walk a floor. `run()` returns as soon as something happens:

    ("help", None or (power, dir))  ("menu",)  ("map",)  ("spotted", Loose)  ("wisp",)
    ("hazard", why)  ("master",)
    """

    rows = None                  # set by the story: () -> the text box while walking
    aim_rows = None              # set by the story: (label) -> the text box while aiming

    def __init__(self, ui, layout, look, master_look, loose, wisps, title):
        from .art import halls
        from .art.tiles import walker
        self.ui, self.L, self.look, self.master_look = ui, layout, look, master_look
        self.halls, self.walker = halls, walker
        self.S = ui.S
        self.title = title
        self.pz = layout.fresh()
        self.pos = layout.start
        self.landing = layout.start
        self.facing = "up"
        self.loose = loose
        self.wisps = [Wisp(p, 3 + 7 * i) for i, p in enumerate(wisps)]
        self.path = []               # tiles still to move through
        self.from_pos = self.pos
        self.t = 0
        self.speed = 4               # frames per tile
        self.step_count = 0
        self.rise = {}               # a pillar rising: pos -> frames so far
        self.fires = {}              # brush burning: pos -> frames left
        self.banner = 70
        self.master_alarm = False
        self.aiming = None           # the tile marked while choosing where to use a power
        self.pilot = None            # tests: a function (scene) -> a key, or ("help", (power, dir))
        self.lit = set()             # braziers lit
        self.seen = set()            # on a dark floor: the tiles you've seen (the plan shows only those)
        self.map = halls.paint(layout, self.S)
        self.sprites = {}
        self.ally_look = None        # the floor's companion, walking a step behind you
        self.ally_from = self.ally_to = self.beside(self.pos)
        self.ally_facing = "up"
        self.lights_for_a_while = []  # (x, y, radius, until): a flame on the floor (steps) or a flash (frames)
        self.look_around()

    # ----- what's where ---------------------------------------------------------------
    def others(self):
        """Tiles where a creature stands (you can't walk into them; gusts carry you up to them)."""
        return {c.pos for c in self.loose if not c.beaten}

    def gaze(self, c):
        return self.L.gaze_tiles(self.pz, c.pos, c.facing, GAZE[c.kind])

    def seen_by(self):
        for c in self.loose:
            if not c.beaten and self.pos in self.gaze(c):
                return c
        return None

    def wisp_tile(self, w):
        if w.at < 0:
            return None
        if w.route:
            return w.route[w.at % len(w.route)]
        lane = self.L.lane(self.pz, w.vent)
        return lane[w.at] if w.at < len(lane) else None

    def beside(self, pos):
        """A free tile next to pos, for the companion to stand on."""
        for d in ("down", "left", "right", "up"):
            dx, dy = DIRS[d]
            t = (pos[0] + dx, pos[1] + dy)
            if self.L.enterable(self.pz, t) and t != self.L.master:
                return t
        return pos

    def ally_at(self):
        """Where the companion is drawn: following you a step behind, as you move."""
        if self.path and self.ally_from != self.ally_to:
            f = self.t / self.speed
            return (self.ally_from[0] + (self.ally_to[0] - self.ally_from[0]) * f,
                    self.ally_from[1] + (self.ally_to[1] - self.ally_from[1]) * f)
        return self.ally_to

    def caught(self):
        return any(self.wisp_tile(w) == self.pos for w in self.wisps)

    def lights(self):
        """On a dark floor, what's lit: you, each lit brazier, and anything lit for a while."""
        fx, fy = self.where()
        now = [(fx, fy, SIGHT)] + [(x, y, LAMP) for x, y in self.lit]
        for x, y, r, until, by in self.lights_for_a_while:
            left = (until - self.step_count) if by == "steps" else (until - self.ui.tick)
            if left > 0:
                now.append((x, y, r * min(1.0, 0.4 + left / 8)))
        return now

    def look_around(self):
        if not self.L.dark:
            return
        for lx, ly, r in self.lights():
            for y in range(int(ly - r) - 1, int(ly + r) + 2):
                for x in range(int(lx - r) - 1, int(lx + r) + 2):
                    if (x - lx) ** 2 + (y - ly) ** 2 <= r * r:
                        self.seen.add((x, y))

    # ----- changes --------------------------------------------------------------------
    def go(self, path, speed):
        """Move along a path of tiles (the first is where you are now)."""
        self.path = list(path[1:])
        self.speed = speed
        self.from_pos = self.pos
        self.t = 0
        self.follow()

    def follow(self):
        """The companion steps onto the tile you're leaving."""
        if self.path and self.pos != self.ally_to:
            self.ally_from, self.ally_to = self.ally_to, self.pos
            dx = (self.ally_to[0] > self.ally_from[0]) - (self.ally_to[0] < self.ally_from[0])
            dy = (self.ally_to[1] > self.ally_from[1]) - (self.ally_to[1] < self.ally_from[1])
            if dx:                                   # (a diagonal step, after being thrown back: face across)
                self.ally_facing = "right" if dx > 0 else "left"
            elif dy:
                self.ally_facing = "down" if dy > 0 else "up"

    def resettle(self):
        """A gust or current may have changed under you: let it carry you if it does."""
        path = self.L.settle(self.pz, self.pos, self.others())
        if len(path) > 1:
            self.go(path, 2)

    def use(self, power, d):
        """A companion's creature uses its power on the tile that way. Returns what happened."""
        before = self.pz
        pz, what = self.L.use(self.pz, power, self.pos, d, self.others())
        if pz is None and self.L.dark and what in ("flame_no", "lightning_no"):   # in the dark, light for a while
            dx, dy = DIRS[d]
            t = (self.pos[0] + dx, self.pos[1] + dy)
            if what == "flame_no" and not self.L.wall(*t):
                self.lights_for_a_while.append((t[0], t[1], 2.8, self.step_count + 12, "steps"))
                self.look_around()
                return "flare"
            if what == "lightning_no":
                self.lights_for_a_while.append((self.pos[0], self.pos[1], 7.0, self.ui.tick + 45, "frames"))
                self.look_around()
                return "flash"
        if pz is None:
            return what
        if what == "lamp":
            dx, dy = DIRS[d]
            t = (self.pos[0] + dx, self.pos[1] + dy)
            if t in self.lit:
                return "lamp_lit"
            self.lit.add(t)
            self.look_around()
            return what
        self.pz = pz
        if power == "soil":
            self.rise = {pz.pillar: 0}
        elif power == "flame":
            for t in (before.brush - pz.brush) | (before.bridges - pz.bridges) | ({before.vine} if before.vine and not pz.vine else set()):
                self.fires[t] = 24
        self.resettle()
        return what

    def back_to_landing(self):
        self.pos = self.from_pos = self.landing
        self.path = []
        self.facing = "up"
        self.ally_from = self.ally_to = self.beside(self.pos)
        self.look_around()

    def start_over(self):
        """Everything on the floor back as it was (creatures you beat stay beaten)."""
        self.pz = self.L.fresh()
        self.pos = self.from_pos = self.landing = self.L.start
        self.path = []
        self.fires.clear()
        self.rise.clear()
        self.lit.clear()
        self.lights_for_a_while = []
        self.ally_from = self.ally_to = self.beside(self.pos)
        self.look_around()

    # ----- drawing --------------------------------------------------------------------
    def walk_sprite(self, look, direction, frame):
        key = (id(look), direction, frame)
        if key not in self.sprites:
            self.sprites[key] = self.walker(look, direction, frame, self.S)
        return self.sprites[key]

    def where(self):
        """Where you are drawn, in tiles (between two tiles while moving)."""
        if self.path:
            nxt = self.path[0]
            f = self.t / self.speed
            return (self.from_pos[0] + (nxt[0] - self.from_pos[0]) * f,
                    self.from_pos[1] + (nxt[1] - self.from_pos[1]) * f)
        return self.pos

    def draw(self):
        from .art import creatures
        from .engine.canvas import Canvas, draw_mini, mini_width
        S, L, halls, pz = self.S, self.L, self.halls, self.pz
        tick = self.ui.tick
        fx, fy = self.where()
        cam_x = max(0, min(L.w * T - VIEW_W, fx * T + T / 2 - VIEW_W / 2))
        cam_y = max(0, min(L.h * T - VIEW_H, fy * T + T / 2 - VIEW_H / 2))
        x0, y0 = int(round(cam_x * S)), int(round(cam_y * S))
        cam_x, cam_y = x0 / S, y0 / S
        cv = Canvas.__new__(Canvas)
        cv.S, cv.lw, cv.lh = S, VIEW_W, VIEW_H
        cv.w, cv.h = int(VIEW_W * S), int(VIEW_H * S)
        cv.px = [row[x0:x0 + cv.w] for row in self.map.px[y0:y0 + cv.h]]

        def tl(x, y):                                    # a tile's top left on screen, logical
            return x * T - cam_x, y * T - cam_y

        def at(x, y, dy=0.0):                            # the foot of a tile on screen, real pixels
            return int(round((x * T + T / 2 - cam_x) * S)), int(round((y * T + T + dy - cam_y) * S))

        tx0, ty0 = int(cam_x // T), int(cam_y // T)
        view = [(x, y) for y in range(ty0, ty0 + VIEW_H // T + 2) for x in range(tx0, tx0 + VIEW_W // T + 2)]
        wind = L.wind(pz)
        for (x, y) in view:                              # the floor's living parts
            ch = L.ch(x, y)
            if ch in "~,":
                halls.water(cv, *tl(x, y), tick, x, y, deep=(ch == "~"))
            if (x, y) in L.fire["A"] or (x, y) in L.fire["B"]:
                if L.burning(pz, (x, y)):
                    halls.fire_tile(cv, *tl(x, y), tick + x * 7 + y * 3)
                else:
                    left = next((n for p, n in pz.doused if p == (x, y)), None)
                    halls.embers(cv, *tl(x, y), tick, left)
                if (x, y) in L.grates:
                    halls.grate(cv, *tl(x, y), L.burning(pz, (x, y)))
            if (x, y) in L.plates["A"] or (x, y) in L.plates["B"]:
                halls.plate(cv, *tl(x, y), L.live(pz, (x, y)), tick + x * 5 + y * 11)
            if (x, y) in pz.holes and (x, y) != pz.pillar:
                halls.hole(cv, *tl(x, y))
                if (x, y) in pz.bridges:
                    halls.bridge(cv, *tl(x, y), (x, y) in pz.wet, tick)
            elif (x, y) in L.holes:                      # an old hole, filled in
                halls.filled(cv, *tl(x, y))
            elif (x, y) in L.cracks and (x, y) not in pz.gone:
                halls.cracks(cv, *tl(x, y), x * 3 + y)
            elif (x, y) in L.cracks:
                halls.filled(cv, *tl(x, y))
            if (x, y) in L.lamps and (x, y) in self.lit:
                halls.lamp_flame(cv, *tl(x, y), tick + x * 9)
        sight = [t for c in self.loose if not c.beaten for t in self.gaze(c)]
        sight += L.gaze_tiles(pz, L.master, L.master_facing)    # and the Master's
        if not L.dark:                                   # (in the dark it's drawn over the dark, below)
            for t in sight:
                halls.gaze(cv, *tl(*t))
        for x, y, r, until, by in self.lights_for_a_while:
            if by == "steps" and until > self.step_count:
                halls.lamp_flame(cv, *tl(x, y), tick + x * 3)
        halls.wind_streaks(cv, cam_x, cam_y, wind.items(), tick, water=(L.medium == "water"))
        for vent, (d, group) in L.vents.items():         # lamps on the switched vents
            if group:
                X, Y = tl(*vent)
                halls.lamp(cv, X + 7, Y + 3 if d[1] >= 0 else Y + 1, L.blowing(pz, vent))
        for box in L.boxes:
            X, Y = tl(*box)
            halls.lamp(cv, X + 3, Y + 2, True)
        for b in sorted(pz.brush):
            if b in L.briars:
                halls.briar(cv, *tl(*b), b in pz.wet, b[0] * 7 + b[1])
            else:
                halls.brush(cv, *tl(*b), b in pz.wet, b[0] * 7 + b[1])
        for t, left in list(self.fires.items()):
            halls.flames(cv, *tl(*t), 1 - left / 24)
            if left <= 1:
                del self.fires[t]
            else:
                self.fires[t] = left - 1
        if pz.vine:
            halls.vines(cv, *tl(*pz.vine), tick)
        things = []
        if pz.pillar:
            p = pz.pillar
            r = self.rise.get(p, 12)
            if p in self.rise and r < 12:
                self.rise[p] = r + 1
            if p in pz.holes:
                halls.filled(cv, *tl(*p))
            else:
                things.append((p[1] + 0.5, ("pillar", p, min(1.0, r / 12))))
        for b in pz.boulders:
            things.append((b[1] + 0.4, ("boulder", b)))
        for w in self.wisps:
            t = self.wisp_tile(w)
            if t:
                things.append((t[1] + 0.6, ("wisp", t, id(w) % 7)))
        for c in self.loose:
            if not c.beaten:
                frames = creatures.frames(c.mon.sid, "shadow", None, S, 10)
                spr = frames[(tick // 12) % len(frames)]
                things.append((c.pos[1], ("sprite", spr, at(*c.pos), c)))
        m = L.master
        things.append((m[1], ("sprite", self.walk_sprite(self.master_look, L.master_facing, 0), at(*m), self)))
        frame = (self.step_count % 2) if self.path else 0
        if self.ally_look:
            ax, ay = self.ally_at()
            things.append((ay, ("sprite", self.walk_sprite(self.ally_look, self.ally_facing, frame), at(ax, ay), None)))
        things.append((fy + 0.01, ("sprite", self.walk_sprite(self.look, self.facing, frame), at(fx, fy), None)))
        for _, thing in sorted(things, key=lambda t: t[0]):
            if thing[0] == "pillar":
                halls.pillar(cv, *tl(*thing[1]), thing[2])
            elif thing[0] == "boulder":
                halls.boulder(cv, *tl(*thing[1]))
            elif thing[0] == "wisp":
                halls.wisp(cv, *tl(*thing[1]), tick, thing[2], L.element)
            else:
                _, spr, (px, py), c = thing
                spr.blit(cv, px, py)
                if c is self and self.master_alarm:
                    halls.alarm(cv, *tl(*L.master))
                elif c is not None and c is not self and c.alarm:
                    halls.alarm(cv, *tl(*c.pos))
        if L.dark:
            halls.darkness(cv, cam_x, cam_y, self.lights(), tick)
            for t in sight:                              # creatures' eyes catch what light there is: red, even here
                halls.gaze(cv, *tl(*t), strong=True)
            self.lights_for_a_while = [l for l in self.lights_for_a_while
                                       if (l[3] > self.step_count if l[4] == "steps" else l[3] > tick)]
        if self.aiming:
            halls.mark(cv, *tl(*self.aiming))
        if self.banner > 0:
            self.banner -= 1
            w = mini_width(self.title)
            cv.rect(2, 2, 6 + w, 10, (20, 16, 30))
            draw_mini(cv, 4, 4, self.title, (255, 230, 170))
        return cv

    def plan_picture(self):
        """The whole floor at a glance (N). On a dark floor, only what you've seen."""
        from .engine.canvas import Canvas, draw_mini, mini_width
        L, pz = self.L, self.pz
        k = 2
        cv = Canvas(VIEW_W, VIEW_H, scale=self.S, fill=(16, 12, 24))
        ox, oy = (VIEW_W - L.w * k) // 2, 10
        wind = L.wind(pz)
        blink = (self.ui.tick // 8) % 2
        for y in range(L.h):
            for x in range(L.w):
                p = (x, y)
                if L.dark and p not in self.seen:
                    continue
                ch = L.ch(x, y)
                col = (30, 24, 44) if L.wall(x, y) else (80, 64, 108)
                if ch == "~":
                    col = (40, 70, 140)
                elif ch == ",":
                    col = (80, 120, 170)
                if p in wind:
                    col = (120, 150, 210)
                if p in L.vents:
                    col = (170, 180, 200) if L.blowing(pz, p) else (90, 90, 100)
                if L.burning(pz, p):
                    col = (230, 110, 40)
                elif p in L.fire["A"] or p in L.fire["B"]:
                    col = (90, 50, 46)
                if L.live(pz, p):
                    col = (240, 230, 110)
                elif p in L.plates["A"] or p in L.plates["B"]:
                    col = (110, 110, 120)
                if p in pz.holes and p != pz.pillar:
                    col = (60, 120, 50) if p in pz.bridges else (8, 6, 12)
                elif p in L.cracks and p not in pz.gone:
                    col = (110, 90, 110)
                if ch == "K":
                    col = (210, 170, 80)
                if ch == "X":
                    col = (255, 214, 120)
                if p in L.lamps:
                    col = (255, 190, 90) if p in self.lit else (120, 90, 60)
                if p in pz.brush:
                    col = (90, 96, 120) if p in pz.wet else ((70, 120, 60) if p in L.briars else (150, 110, 60))
                if p in pz.boulders:
                    col = (160, 150, 140)
                if p == pz.pillar and p not in pz.holes:
                    col = (184, 148, 104)
                if p == pz.vine:
                    col = (90, 170, 80)
                cv.rect(ox + x * k, oy + y * k, ox + x * k + k - 1, oy + y * k + k - 1, col)

        def dot(p, col):
            cv.rect(ox + p[0] * k, oy + p[1] * k, ox + p[0] * k + k - 1, oy + p[1] * k + k - 1, col)
        for c in self.loose:
            if not c.beaten and (not L.dark or c.pos in self.seen):
                dot(c.pos, (230, 70, 60))
        dot(L.master, (255, 200, 60))
        if blink:
            dot(self.pos, (255, 255, 255))
        draw_mini(cv, (VIEW_W - mini_width(self.title)) // 2, 2, self.title, (255, 230, 170))
        return cv

    # ----- the clock ------------------------------------------------------------------
    def tick_world(self):
        """Patrols walk and wisps drift, on a beat. Returns an event, if any."""
        tick = self.ui.tick
        moving = bool(self.path)
        if tick % 8 == 0:
            for w in self.wisps:
                if w.route:
                    if w.at < 0:
                        w.wait -= 1
                        if w.wait <= 0:
                            w.at = 0
                    else:
                        w.at += 1
                    continue
                lane = self.L.lane(self.pz, w.vent)
                if w.at < 0:
                    w.wait -= 1
                    if w.wait <= 0 and lane:
                        w.at = 0
                else:
                    w.at += 1
                    if w.at >= len(lane):
                        w.at, w.wait = -1, 4
            if not moving and self.caught():
                return ("wisp",)
        if tick % 22 == 0:
            for c in self.loose:
                if c.beaten or c.kind != "patrol":
                    continue
                goal = c.route[c.leg]
                if c.pos == goal:
                    c.leg = 1 - c.leg
                    goal = c.route[c.leg]
                dx = (goal[0] > c.pos[0]) - (goal[0] < c.pos[0])
                dy = (goal[1] > c.pos[1]) - (goal[1] < c.pos[1])
                nxt = (c.pos[0] + dx, c.pos[1] + dy)
                if nxt != self.pos and nxt not in self.others() and self.L.enterable(self.pz, nxt):
                    c.pos = nxt
            if not moving:
                c = self.seen_by()
                if c:
                    return ("spotted", c)
        return None

    def seen_by_master(self):
        """The Master has seen you: the "!" over them."""
        self.master_alarm = True
        for _ in range(24):
            self.ui.frame(self.draw(), self.rows())
        self.master_alarm = False

    def face_the_master(self):
        """You and the companion side by side, facing the Master, for what's said before the fight."""
        mx, my = self.L.master
        dx, dy = mx - self.pos[0], my - self.pos[1]
        toward = ("right" if dx > 0 else "left") if abs(dx) > abs(dy) else ("down" if dy > 0 else "up")
        self.facing = toward
        sides = ("left", "right") if toward in ("up", "down") else ("up", "down")
        behind = {"up": "down", "down": "up", "left": "right", "right": "left"}[toward]
        spot = None
        for d in sides + (behind,):                     # beside you, not between you and the Master
            ddx, ddy = DIRS[d]
            t = (self.pos[0] + ddx, self.pos[1] + ddy)
            if self.L.enterable(self.pz, t) and t != self.L.master and not self.L.hazard(self.pz, t):
                spot = t
                break
        if spot and spot != self.ally_to:
            self.ally_from, self.ally_to = self.ally_to, spot
            self.path, self.speed = [self.pos], 6           # (a still "path", just to animate the step)
            for i in range(6):
                self.t = i
                self.ui.frame(self.draw(), self.rows())
            self.path, self.t = [], 0
        self.ally_from = self.ally_to
        self.ally_facing = toward

    def chase(self, c):
        """A creature that has seen you: the "!", then it comes for you."""
        c.alarm = 1
        for _ in range(24):
            self.ui.frame(self.draw(), self.rows())
        while abs(c.pos[0] - self.pos[0]) + abs(c.pos[1] - self.pos[1]) > 1:
            dx = (self.pos[0] > c.pos[0]) - (self.pos[0] < c.pos[0])
            dy = (self.pos[1] > c.pos[1]) - (self.pos[1] < c.pos[1])
            nxt = (c.pos[0] + dx, c.pos[1]) if dx else (c.pos[0], c.pos[1] + dy)
            if not self.L.enterable(self.pz, nxt) or nxt == self.pos:
                break
            c.pos = nxt
            for _ in range(5):
                self.ui.frame(self.draw(), self.rows())
        c.alarm = 0

    def arrive(self):
        """You've come to rest on a tile: what that sets off."""
        self.look_around()
        why = self.L.hazard(self.pz, self.pos)
        if why:
            return ("hazard", why)
        if self.pos in self.L.landings:
            self.landing = self.pos
        if self.L.at_master(self.pos, self.pz):
            return ("master",)
        if self.caught():
            return ("wisp",)
        c = self.seen_by()
        if c:
            return ("spotted", c)
        return None

    def run(self):
        """Walk until something happens."""
        ui = self.ui
        ui.take()
        want = None
        while True:
            if self.path:
                self.t += 1
                if self.t >= self.speed:
                    self.pos = self.from_pos = self.path.pop(0)
                    self.t = 0
                    self.step_count += 1
                    self.look_around()
                    if self.path:                        # carried along: close enough, and a creature sees you
                        c = self.seen_by()
                        if c:
                            self.path = []
                            return ("spotted", c)
                        self.follow()
                    else:
                        ev = self.arrive()
                        if ev:
                            return ev
            keys = ui.take()
            if self.pilot:
                k = self.pilot(self) if not self.path else None
                if isinstance(k, tuple):
                    return k
                keys = [k] if k else []
            for k in keys:
                if k in DIRS or k in ("enter", "menu", "map"):
                    want = k
            if not self.path and want:
                k, want = want, None
                if k == "menu":
                    return ("menu",)
                if k == "map":
                    return ("map",)
                if k == "enter":
                    return ("help", None)
                self.facing = k
                path, pz = self.L.step(self.pz, self.pos, k, self.others())
                if path:
                    self.pz = pz
                    self.go([self.pos] + path, 4 if len(path) <= 1 else 3)
            ev = self.tick_world()
            if ev:
                return ev
            ui.frame(self.draw(), self.rows())

    def settle_now(self):
        """Play out any carrying-along a power has started, then see what that sets off."""
        while self.path:
            self.t += 1
            if self.t >= self.speed:
                self.pos = self.from_pos = self.path.pop(0)
                self.t = 0
                self.follow()
            self.ui.frame(self.draw(), self.rows())
        return self.arrive()

    def aim(self, label):
        """Choose which neighbouring tile to use a power on: arrows choose, Enter uses it, Esc goes back."""
        ui = self.ui
        d = self.facing
        ui.take()
        was, ui.cancel = ui.cancel, -1
        try:
            while True:
                dx, dy = DIRS[d]
                self.aiming = (self.pos[0] + dx, self.pos[1] + dy)
                for k in ui.take():
                    if k in DIRS:
                        d = self.facing = k
                    elif k == "enter":
                        return d
                    elif k in ("back", "quit", "menu"):
                        return None
                ui.frame(self.draw(), self.aim_rows(label))
        finally:
            self.aiming = None
            ui.cancel = was


def robot_pilot(rng):
    """For the playtest robot: follow the solver, a room at a time, and plan again when
    something gets in the way (a creature, a wisp, fire flaring up again)."""
    state = {"plan": [], "expect": None, "fails": 0}

    def pilot(sc):
        if state["expect"] != (sc.pos, sc.pz) or not state["plan"]:
            others = sc.others() if state["fails"] > 2 else ()
            state["plan"] = sc.L.solve_room(sc.pos, sc.pz, others) or []
            if state["fails"] > 2:
                state["fails"] = 0
        if not state["plan"]:
            return rng.choice(list(DIRS))
        act = state["plan"][0]
        if rng.random() < 0.12 and not sc.pz.doused:      # now and then wait a beat (wisps come and go)
            return None
        if act[0] == "use":
            state["plan"].pop(0)
            z, _ = sc.L.use(sc.pz, act[1], sc.pos, act[2], sc.others())
            state["expect"] = None if z is None else (sc.L.settle(z, sc.pos, sc.others())[-1], z)
            return ("help", (act[1], act[2]))
        path, z = sc.L.step(sc.pz, sc.pos, act[1], sc.others())
        if not path:
            state["fails"] += 1
            state["expect"] = None
            return None
        state["plan"].pop(0)
        state["expect"] = (path[-1], z)
        return act[1]

    return pilot
