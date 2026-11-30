"""The lands you walk through: map building, tile art, and the walking scene.

Each land is built from its nature and a seed, so it's the same every time you
come back to it, and no two natures look alike (see Land).
"""
import random

from .art import creatures, tiles, trainers
from .engine.canvas import Canvas, I, Sprite, ball_shader, darker, draw_mini, lighter, mini_width, mix

MW, MH = 52, 30          # map size in tiles
T = 8                    # tile size in logical pixels
VIEW_W, VIEW_H = 100, 60
WALKABLE = set('.="_b')          # b: a bridge (over water, lava or a chasm of sky)
DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}

THEMES = {
    "wave": dict(ground=(236, 216, 164), ground2=(226, 202, 148), path=(250, 236, 196), habitat=(120, 190, 150),
                 water=(70, 160, 226), block="palm", leaf=(70, 160, 96), trunk=(150, 104, 62),
                 deep=(46, 132, 208), floor=(214, 190, 150), roof=(60, 110, 190)),
    "flame": dict(ground=(118, 66, 56), ground2=(104, 56, 50), path=(160, 104, 82), habitat=(214, 110, 60),
                  water=(250, 130, 40), block="rock", leaf=(84, 48, 50), trunk=(60, 34, 38),
                  deep=(66, 34, 40), floor=(140, 96, 84), roof=(190, 70, 40)),
    "root": dict(ground=(98, 164, 86), ground2=(86, 150, 78), path=(190, 160, 110), habitat=(52, 124, 64),
                 water=(70, 150, 200), block="tree", leaf=(44, 110, 62), trunk=(104, 70, 44),
                 deep=(30, 80, 52), floor=(170, 150, 116), roof=(150, 90, 50)),
    "breeze": dict(ground=(160, 204, 160), ground2=(146, 192, 148), path=(226, 222, 204), habitat=(84, 168, 146),
                   water=(150, 204, 246), block="spire", leaf=(150, 162, 190), trunk=(110, 124, 156),
                   deep=(178, 214, 250), floor=(204, 200, 188), roof=(90, 170, 190)),
    "soil": dict(ground=(186, 154, 110), ground2=(172, 140, 98), path=(224, 200, 158), habitat=(146, 160, 86),
                 water=(90, 150, 170), block="rock", leaf=(152, 120, 86), trunk=(108, 82, 58),
                 deep=(120, 94, 66), floor=(178, 152, 120), roof=(128, 94, 62)),
    "lightning": dict(ground=(94, 88, 132), ground2=(84, 78, 120), path=(140, 132, 180), habitat=(150, 130, 200),
                      water=(50, 56, 110), block="rock", leaf=(64, 58, 100), trunk=(44, 40, 74),
                      deep=(40, 36, 70), floor=(116, 110, 150), roof=(230, 200, 80)),
}


def _h(x, y, n):
    """A steady pseudo-random number 0..n-1 for a tile."""
    return ((x * 73856093) ^ (y * 19349663) ^ 0x5F3759DF) % n


# =========================================================================
# Building a land
# =========================================================================
class Land:
    """One land's map, built from its nature and a seed (the same every time you come back).

    Each map is laid out afresh: where you come in and where the gate out is (at any
    height, so the way often climbs or drops across the land), where the town sits,
    and the shape of the way between: a snake swinging from top to bottom, a fork
    with two routes, or a loop around something in the middle. Clearings of long
    growth lie anywhere, each reached by its own side path. Before the gate, the
    land's Master guards a pass that is the only way through.

    The land's nature decides what it's made of:
      wave       sea all round; channels cut across, crossed on bridges; the pass is a bridge
      flame      rock and rivers of lava, stone bridges; the pass is a lava bridge
      root       dense forest, narrow paths, many small clearings; the pass is a gap in the trees
      breeze     ridges over open sky, rope bridges to ledges; the pass is a rope bridge
      soil       a wide canyon floor with long side canyons; the pass is a narrow gap in the rock
      lightning  an open plateau, scattered rock spires; the pass is a gap in a ridge of rock
    """

    STYLES = {
        "wave": dict(width=1, clearings=5, size=(4, 2), cut="~"),
        "flame": dict(width=1, clearings=5, size=(4, 2), cut="~"),
        "root": dict(width=0, clearings=7, size=(3, 2), cut="#"),
        "breeze": dict(width=1, clearings=5, size=(4, 2), cut="~"),
        "soil": dict(width=2, clearings=5, size=(4, 2), cut="#"),
        "lightning": dict(width=1, clearings=5, size=(5, 3), cut="#"),
    }

    def __init__(self, element, seed, home=False):
        self.element = element
        self.home = home
        style = self.STYLES[element]
        for attempt in range(60):                            # the rare layout that won't fit is tried again
            r = random.Random(seed * 101 + attempt)
            if self._build(r, element, style, home):
                return
        raise RuntimeError("no layout fits for %s %d" % (element, seed))

    # ------------------------------------------------------------------
    def _build(self, r, element, style, home):
        g = [["#"] * MW for _ in range(MH)]
        self.grid = g
        w = style["width"]
        self.links = []

        def inside(x, y):
            return 1 <= x < MW - 1 and 1 <= y < MH - 1

        def carve(x, y, ch=".", only="#"):
            if inside(x, y) and (only is None or g[y][x] in only):
                g[y][x] = ch

        if element == "lightning":                           # the plateau: open ground nearly everywhere
            for yy in range(2, MH - 2):
                for xx in range(2, MW - 2):
                    g[yy][xx] = "."

        # ---- the places that matter ----
        y_in = r.randint(4, MH - 5)
        y_out = r.randint(4, MH - 5)
        if abs(y_out - y_in) < 8 and r.random() < 0.7:       # most often, the gate is well above or below you
            y_out = r.choice([r.randint(3, 7), r.randint(MH - 8, MH - 4)])
        tx, ty = r.randint(int(MW * 0.18), int(MW * 0.28)), r.randint(9, MH - 9)
        lx, ly = int(MW * 0.70) + r.randint(-2, 2), r.randint(5, MH - 6)
        town_box = (tx - 6, ty - 7, tx + 6, ty + 7)          # nothing but the town's own road goes through here
        if ty + 7 > MH - 2:
            return False

        def zone_ok(x, y, before):
            """May a path run here? Not through the town, and only through the pass by the pass itself."""
            if not (1 <= x <= MW - 2 and 2 <= y <= MH - 3):
                return False
            if town_box[0] <= x <= town_box[2] and town_box[1] <= y <= town_box[3]:
                return False
            return x <= lx - 2 if before else x >= lx + 2

        def polyline(a, b, before, tries=40):
            """An up-and-across path from a to b with a few corners, kept to the allowed ground."""
            (x0, y0), (x1, y1) = a, b
            for _ in range(tries):
                kind = r.choice(["hv", "vh", "hvh", "vhv", "hvhv", "vhvh"])
                pts = [a]
                if kind == "hv":
                    pts += [(x1, y0), b]
                elif kind == "vh":
                    pts += [(x0, y1), b]
                elif kind == "hvh":
                    xm = r.randint(min(x0, x1), max(x0, x1))
                    pts += [(xm, y0), (xm, y1), b]
                elif kind == "vhv":
                    ym = r.randint(3, MH - 4)
                    pts += [(x0, ym), (x1, ym), b]
                elif kind == "hvhv":
                    xm, ym = r.randint(min(x0, x1), max(x0, x1)), r.randint(3, MH - 4)
                    pts += [(xm, y0), (xm, ym), (x1, ym), b]
                else:
                    ym, xm = r.randint(3, MH - 4), r.randint(min(x0, x1), max(x0, x1))
                    pts += [(x0, ym), (xm, ym), (xm, y1), b]
                tiles = [a]
                for (px, py), (qx, qy) in zip(pts, pts[1:]):      # each leg runs straight across or straight up
                    while (px, py) != (qx, qy):
                        if px != qx:
                            px += 1 if qx > px else -1
                        else:
                            py += 1 if qy > py else -1
                        tiles.append((px, py))
                if all(zone_ok(x, y, before) or (x, y) in (a, b) for x, y in tiles):
                    out = []
                    for t in tiles:
                        if not out or out[-1] != t:
                            out.append(t)
                    return out
            return None

        def straight(a, b):
            (x0, y), (x1, _) = a, b
            return [(x, y) for x in range(x0, x1 + 1)]

        # ---- the way through: in, past the town, across the land, through the pass, to the gate ----
        plan = r.choice(["snake", "snake", "fork", "loop"])
        main = []
        branches = []

        def join(seq):
            for t in seq:
                if not main or main[-1] != t:
                    main.append(t)

        start = (1, y_in)
        seg = polyline(start, (tx - 6, ty), True)
        if seg is None:
            return False
        join(seg)
        join(straight((tx - 6, ty), (tx + 6, ty)))           # the road under the town
        mids = []
        span = (tx + 8, lx - 5)
        if span[1] - span[0] < 4:
            return False
        if plan == "snake":                                  # swing from one edge of the land to the other
            top = r.random() < 0.5
            for k in range(2):
                x = r.randint(span[0] + k * (span[1] - span[0]) // 2, span[0] + (k + 1) * (span[1] - span[0]) // 2)
                y = r.randint(3, 6) if top else r.randint(MH - 7, MH - 4)
                mids.append((x, y))
                top = not top
        else:
            mids.append((r.randint(*span), r.randint(3, MH - 4)))
        here = (tx + 6, ty)
        for m in mids + [(lx - 3, ly)]:
            seg = polyline(here, m, True)
            if seg is None:
                return False
            join(seg)
            here = m
        join(straight((lx - 3, ly), (lx + 3, ly)))           # through the pass, where the Master waits
        seg = polyline((lx + 3, ly), (MW - 2, y_out), False)
        if seg is None:
            return False
        join(seg)
        if plan in ("fork", "loop"):                          # a second way round
            a = (tx + 6, ty) if plan == "fork" else main[len(main) // 3]
            b = (lx - 3, ly) if plan == "fork" else main[(2 * len(main)) // 3]
            if a[0] > lx - 2 or b[0] > lx - 2:
                return False
            far = (r.randint(min(a[0], b[0]) + 1, max(a[0], b[0]) + 2),
                   r.randint(3, 6) if mids[0][1] > MH // 2 else r.randint(MH - 7, MH - 4))
            for p, q in ((a, far), (far, b)):
                seg = polyline(p, q, True)
                if seg is None:
                    return False
                branches.append(seg)
        road = [t for t in main] + [t for seg in branches for t in seg]

        # ---- clearings, anywhere, each with its own side path ----
        self.habitat = []
        rx0, ry0 = style["size"]
        placed = []
        for i in range(style["clearings"]):
            for _ in range(30):
                cx, cy = r.randint(4, MW - 5), r.randint(4, MH - 5)
                if abs(cx - lx) <= 4 or (town_box[0] - 3 <= cx <= town_box[2] + 3 and town_box[1] - 2 <= cy <= town_box[3] + 1):
                    continue
                if any(abs(cx - px) < 9 and abs(cy - py) < 6 for px, py in placed):
                    continue
                if any(abs(cx - x) <= rx0 + 1 and abs(cy - y) <= ry0 + 1 for x, y in road):
                    continue
                before = cx < lx
                near = [t for t in road if (t[0] <= lx - 2) == before and t[0] not in range(lx - 1, lx + 2)]
                if not near:
                    continue
                near.sort(key=lambda t: abs(t[0] - cx) + abs(t[1] - cy))
                link = polyline(near[r.randint(0, min(2, len(near) - 1))], (cx, cy), before, tries=12)
                if link is None:
                    continue
                placed.append((cx, cy))
                rx, ry = r.randint(rx0, rx0 + 1), r.randint(ry0, ry0 + 1)
                for yy in range(cy - ry, cy + ry + 1):
                    for xx in range(cx - rx, cx + rx + 1):
                        d = ((xx - cx) / (rx + 0.3)) ** 2 + ((yy - cy) / (ry + 0.3)) ** 2
                        if d <= 1 and inside(xx, yy) and zone_ok(xx, yy, before):
                            if g[yy][xx] in '#.':
                                g[yy][xx] = "."
                            if d <= 0.55 and g[yy][xx] == ".":
                                g[yy][xx] = '"'
                                self.habitat.append((xx, yy))
                for x, y in link[1:-1]:
                    for k in range(2 if element == "soil" else 1):
                        if zone_ok(x + k, y, before):
                            carve(x + k, y)
                self.links.append(link)
                if i == 1 and element in ("wave", "root", "soil"):   # a pond at the edge of one clearing
                    for xx, yy in ((cx + rx, cy), (cx + rx, cy + 1), (cx + rx - 1, cy + 1)):
                        if inside(xx, yy) and g[yy][xx] in '#."':
                            g[yy][xx] = "~"
                break
        if len(placed) < 3:
            return False

        # ---- the road itself ----
        for x, y in road:
            for dx in range(-w, w + 1):
                for dy in range(-w, w + 1):
                    if zone_ok(x + dx, y + dy, x <= lx - 2) or (x + dx, y + dy) in road:
                        carve(x + dx, y + dy)
        road_set = set(road)
        for x, y in road:
            g[y][x] = "="
        self.path = main

        # ---- the town: an inn and a market, close together by the road, laid out the town's own way ----
        def pave(x0, y0, x1, y1):
            for yy in range(y0, y1 + 1):
                for xx in range(x0, x1 + 1):
                    g[yy][xx] = "_"

        def margin(x0, y0, x1, y1):                          # a step of open ground round the paving
            for yy in range(y0 - 1, y1 + 2):
                for xx in range(x0 - 1, x1 + 2):
                    if inside(xx, yy) and g[yy][xx] == "#":
                        g[yy][xx] = "."

        def inn_at(x, y):                                     # two tiles wide and two tall; the door is below
            for yy in (y, y + 1):
                for xx in (x, x + 1):
                    g[yy][xx] = "I"
            self.inn, self.inn_door = (x, y), (x, y + 2)

        def market_at(x, y):                                  # a stall two tiles wide, served from below
            g[y][x] = g[y][x + 1] = "M"
            self.market = (x, y)

        flip = r.random() < 0.5                               # the inn on the left, or on the right
        kind = r.choice(["above", "above", "below", "across"])
        L, R_ = (tx - 4, tx + 2) if not flip else (tx + 2, tx - 4)    # inn's column, market's column
        if kind == "above":                                   # a square above the road
            margin(tx - 4, ty - 5, tx + 4, ty - 1)
            pave(tx - 4, ty - 5, tx + 4, ty - 1)
            inn_at(L if not flip else tx + 3, ty - 5)
            market_at(R_, ty - 5)
            sx = tx + 4 if not flip else tx - 4
            self.sign = (sx, ty - 2)
            self.folk = [(tx, ty - 4), (tx - 1, ty - 2)]
        elif kind == "below":                                 # a square below, behind a hedge or wall with a gap
            margin(tx - 4, ty + 2, tx + 4, ty + 6)
            pave(tx - 4, ty + 2, tx + 4, ty + 6)
            for xx in range(tx - 5, tx + 6):
                g[ty + 1][xx] = "#"
            pave(tx - 1, ty + 1, tx + 1, ty + 1)
            inn_at(L if not flip else tx + 3, ty + 2)
            market_at(R_, ty + 2)
            self.sign = (tx + 4 if flip else tx - 4, ty + 6)
            self.folk = [(tx, ty + 4), (tx + 1, ty + 5)]
        else:                                                 # either side of the road: the inn above, the stall below
            ix = tx - 4 if not flip else tx + 2
            mx = tx + 2 if not flip else tx - 4
            margin(ix - 1, ty - 3, ix + 2, ty - 1)
            pave(ix - 1, ty - 3, ix + 2, ty - 1)
            margin(mx - 1, ty + 1, mx + 2, ty + 3)
            pave(mx - 1, ty + 1, mx + 2, ty + 3)
            inn_at(ix, ty - 3)
            market_at(mx, ty + 1)
            self.sign = (tx, ty - 1)
            g[ty - 1][tx] = "."
            self.folk = [(ix + 2, ty - 1), (mx - 1, ty + 2)]
        g[self.sign[1]][self.sign[0]] = "S"

        # ---- the pass: the only way from one side of the land to the other ----
        cut = style["cut"]
        for xx in range(lx - 1, lx + 2):
            for yy in range(1, MH - 1):
                if (xx, yy) == (xx, ly):
                    g[yy][xx] = "b" if cut == "~" else "="
                else:
                    g[yy][xx] = cut
        self.lord_x = lx - 1                                 # stepping into the pass brings the Master out
        self.lord_spot = (lx, ly)

        # ---- what else cuts across the land: sea channels, lava, a chasm of sky ----
        def crossing_ok(xs, yy):
            """Where a channel meets the road, the road must run straight across it."""
            hits = [(x, yy) for x in xs if (x, yy) in road_set]
            if not hits:
                return True
            return (len(hits) == len(xs) and (min(xs) - 1, yy) in road_set and (max(xs) + 1, yy) in road_set
                    and not any((x, yy + d) in road_set for x in xs for d in (-1, 1)))

        if element in ("wave", "flame", "breeze"):
            keep = set(range(town_box[0] - 1, town_box[2] + 2)) | set(range(lx - 4, lx + 5)) | set(range(0, 4)) | set(range(MW - 4, MW))
            for link in self.links:          # don't run along a side path
                xs = [x for x, y in link]
                for x in set(xs):
                    if xs.count(x) >= 3:
                        keep.update(range(x - 2, x + 2))
            spots = [x for x in range(4, MW - 5) if not keep & {x, x + 1}]
            r.shuffle(spots)
            made = []
            for x0 in spots:
                if len(made) == (1 if element == "breeze" else 2):
                    break
                if any(abs(x0 - m) < 6 for m in made):
                    continue
                offs, off = [], 0
                for yy in range(1, MH - 1):
                    near_road = any((x, y) in road_set for x in range(x0 - 2, x0 + 4) for y in (yy - 2, yy - 1, yy, yy + 1, yy + 2))
                    if element == "flame" and yy % 3 == 0 and not near_road:
                        off = max(-1, min(1, off + r.choice([-1, 0, 1])))
                    offs.append(off)
                if not all(crossing_ok((x0 + o, x0 + o + 1), yy) for yy, o in zip(range(1, MH - 1), offs)):
                    continue
                if any(abs(x0 + o - lx) < 4 for o in offs):
                    continue
                made.append(x0)
                for yy, o in zip(range(1, MH - 1), offs):
                    for xx in (x0 + o, x0 + o + 1):
                        if (xx, yy) in road_set:
                            g[yy][xx] = "b"
                        elif g[yy][xx] in '#."':
                            g[yy][xx] = "~"
            self._mend((1, y_in))
        if element == "breeze":                              # ledges, reached by rope bridges
            for link in self.links:
                runs = {}
                for x, y in link[1:-1]:
                    runs.setdefault(x, []).append(y)
                for x, ys in runs.items():
                    if len(ys) < 5:
                        continue
                    gy = sorted(ys)[len(ys) // 2]
                    if not all(inside(xx, yy) for xx in (x - 2, x + 2) for yy in (gy, gy + 1)):
                        continue
                    if any(g[yy][xx] not in "#~" for xx in (x - 2, x - 1, x + 1, x + 2) for yy in (gy, gy + 1)):
                        continue
                    if g[gy][x] != "." or g[gy + 1][x] != ".":
                        continue
                    for xx in (x - 2, x - 1, x + 1, x + 2):
                        for yy in (gy, gy + 1):
                            g[yy][xx] = "~"
                    g[gy][x] = g[gy + 1][x] = "b"
                    break
        if element == "lightning":                           # rock spires on the open plateau
            busy = set()
            for x, y in road:
                for dx in range(-2, 3):
                    for dy in range(-2, 3):
                        busy.add((x + dx, y + dy))
            for link in self.links:
                for x, y in link:
                    for dx in range(-1, 2):
                        for dy in range(-1, 2):
                            busy.add((x + dx, y + dy))
            for yy in range(ty - 7, ty + 8):
                for xx in range(tx - 6, tx + 7):
                    busy.add((xx, yy))
            for _ in range(34):
                sx, sy = r.randint(3, MW - 4), r.randint(2, MH - 3)
                for dx, dy in [(0, 0)] + r.sample([(1, 0), (0, 1), (-1, 0), (0, -1), (1, 1)], r.randint(0, 2)):
                    xx, yy = sx + dx, sy + dy
                    if (xx, yy) not in busy and inside(xx, yy) and g[yy][xx] in '."' and abs(xx - lx) > 1:
                        g[yy][xx] = "#"

        # ---- a hidden nook off the way, behind what looks like solid ground ----
        spots = [(x, y, s) for x, y in road for s in (-1, 1)
                 if tx + 8 <= x <= MW - 5 and abs(x - lx) > 4]
        r.shuffle(spots)
        o = w                                                # however wide the road is carved
        for x, y, s in spots:
            box = [(xx, y + s * k) for k in range(o + 1, o + 6) for xx in range(x - 2, x + 3)]
            ring = [(xx, y + s * k) for k in range(1, o + 7) for xx in range(x - 3, x + 4)]
            if not all(inside(*q) for q in ring):
                continue
            allowed = '#."' if element == "lightning" else "#"
            if any(g[qy][qx] not in allowed for qx, qy in box):
                continue
            if any(q in road_set for q in ring):
                continue
            if any(abs(qx - lx) <= 1 for qx, qy in ring):
                continue
            if any(g[y + s * k][x] not in '#."' for k in range(1, o + 1)):
                continue
            for qx, qy in box:
                g[qy][qx] = "#"
            self.hidden = [(x, y + s * (o + 1)), (x, y + s * (o + 2))]
            for hx, hy in self.hidden:
                g[hy][hx] = "?"
            for k in range(1, o + 1):                        # the step off the road to it
                carve(x, y + s * k, ".", only=None)
            for k in (o + 3, o + 4):
                for xx in (x - 1, x, x + 1):
                    g[y + s * k][xx] = "."
            self.chest = (x, y + s * (o + 4))
            break
        else:
            return False
        self.habitat = [q for q in self.habitat if g[q[1]][q[0]] == '"']
        if len(self.habitat) < 20:
            return False

        # ---- the border gates ----
        gx, gy = main[-1]
        g[gy][gx] = "G"
        self.gate = (gx, gy)
        self.start = start
        if not home:                                        # the road back to the land before
            g[start[1]][0] = "W"

        # ---- everything must be reachable, and only through the pass ----
        walk = self.reachable()
        sx, sy = self.sign
        sign_front = next((q for q in ((sx - 1, sy), (sx + 1, sy), (sx, sy + 1), (sx, sy - 1)) if q in walk), self.sign)
        need = [self.gate, self.inn_door, (self.market[0], self.market[1] + 1), sign_front,
                self.lord_spot] + self.habitat + self.folk
        if any(q not in walk for q in need):
            return False
        if self.chest in walk or self.chest not in self.reachable(navigator=True):
            return False
        held = self.reachable(blocked={self.lord_spot})
        if self.gate in held:                               # the Master could be walked round
            return False

        # ---- things to find ----
        free = [(x, y) for y in range(1, MH - 1) for x in range(1, MW - 1)
                if g[y][x] == "." and (x, y) in walk and all(g[y + dy][x + dx] not in "=b" for dx, dy in DIRS.values())
                and not (abs(x - tx) <= 6 and ty - 7 <= y <= ty + 7) and abs(x - lx) > 2]
        r.shuffle(free)
        self.pickups = {}
        for i, kind in enumerate(["herb", "herb", "herb", "shard", "shard", "coins", "bundle", "coins", "herb", "coins", "coins"]):
            if i < len(free):
                self.pickups[free[i]] = kind
        self.pickups[self.chest] = "chest"
        return True

    def _mend(self, start):
        """Wherever water (or lava, or sky) has cut ground off from the road, lay a short
        straight bridge across to it, until everything open can be walked to again."""
        g = self.grid
        for _ in range(40):
            seen = {start}
            todo = [start]
            while todo:
                x, y = todo.pop()
                for dx, dy in DIRS.values():
                    n = (x + dx, y + dy)
                    if n not in seen and self.tile(*n) in WALKABLE:
                        seen.add(n)
                        todo.append(n)
            lost = [(x, y) for y in range(MH) for x in range(MW) if g[y][x] in WALKABLE and (x, y) not in seen]
            if not lost:
                return
            # scraps of ground the water cut off (a few tiles, no long growth): let the cover have them back
            left, crumbs = set(lost), []
            while left:
                part, todo = set(), [left.pop()]
                while todo:
                    q = todo.pop()
                    part.add(q)
                    for dx, dy in DIRS.values():
                        n = (q[0] + dx, q[1] + dy)
                        if n in left:
                            left.discard(n)
                            todo.append(n)
                if len(part) <= 4 and not any(g[y][x] == '"' for x, y in part):
                    crumbs.extend(part)
            for x, y in crumbs:
                g[y][x] = "#"
            lost = [q for q in lost if q not in set(crumbs)]
            if not lost:
                return
            best, best_score = None, 0
            lost_set = set(lost)
            for (x, y) in seen:
                for dx, dy in DIRS.values():
                    run = []
                    for k in range(1, 4):
                        q = (x + dx * k, y + dy * k)
                        if self.tile(*q) == "~":
                            run.append(q)
                        elif q in lost_set and run:
                            side = [(-dy, dx), (dy, -dx)]          # beside this run, square to it
                            touches = any(self.tile(rx + sx, ry + sy) == "b" for rx, ry in run for sx, sy in side)
                            score = len(run) + (10 if touches else 0)   # never join another bridge at a corner
                            if best is None or score < best_score:
                                best, best_score = run, score
                            break
                        else:
                            break
            if best is None:                                 # nothing to bridge to: give the lost bits back
                for x, y in lost:
                    g[y][x] = "#"
                return
            for x, y in best:
                g[y][x] = "b"

    def reachable(self, navigator=False, blocked=()):
        """Every tile you can walk to from the start (with the navigator's eye, the nook too)."""
        ok = set(WALKABLE) | {"G", "W"} | ({"?"} if navigator else set())
        seen = {self.start}
        todo = [self.start]
        while todo:
            x, y = todo.pop()
            for dx, dy in DIRS.values():
                n = (x + dx, y + dy)
                if n not in seen and n not in blocked and self.tile(*n) in ok:
                    seen.add(n)
                    todo.append(n)
        return seen

    def tile(self, x, y):
        if 0 <= x < MW and 0 <= y < MH:
            return self.grid[y][x]
        return "#"


# =========================================================================
# Tile art (the drawing itself is in art/tiles.py)
# =========================================================================
def paint_land(land, S, navigator, gate_open):
    """The whole map as one picture."""
    return tiles.paint_land(land, S, navigator, gate_open, THEMES[land.element], MW, MH)


walker = tiles.walker
item_sprite = tiles.item_sprite

DUSK = ((46, 32, 92), 0.5)               # the evening light: everything leans towards this, this far
_tinted = {}


def tint(cv, light):
    """Light a picture differently (dusk, say). Each colour always becomes the same one, so it adds no new shades."""
    colour, k = light
    done = _tinted.setdefault(light, {})
    for row in cv.px:
        for i, c in enumerate(row):
            if c is not None:
                t = done.get(c)
                if t is None:
                    t = done[c] = mix(c, colour, k)
                row[i] = t


class Wild:
    def __init__(self, x, y, mon):
        self.x, self.y, self.mon = x, y, mon


class World:
    """Walk around a land. `run()` returns as soon as something happens:

    ("wild", Wild)  ("lord",)  ("inn",)  ("market",)  ("sign",)  ("folk", i)
    ("pickup", kind, (x, y))  ("gate",)  ("gate_west",)  ("gate_shut",)  ("menu",)  ("warn",)  ("hidden",)
    """

    def __init__(self, ui, land, look, pos, navigator=False, gate_open=False, lord_look=None, picked=()):
        self.ui, self.land, self.look = ui, land, look
        self.S = ui.S
        self.x, self.y = pos
        self.facing = "right"
        self.slide = None                   # (from_x, from_y, frames_left)
        self.step_count = 0
        self.navigator = navigator
        self.gate_open = gate_open
        self.lord_look = lord_look          # None once the Lord has joined (or at home)
        self.lord_seen = False              # after a first defeat, the Lord waits in view
        self.warned = False
        self.hidden_told = False
        self.wild = []
        self.picked = set(tuple(p) for p in picked)
        self.banner = 60                    # frames to show the land's name for
        self.light = None                   # a different light over everything (DUSK), or None for day
        self.pilot = None                   # tests: a function (world) -> key
        self.followers = []                 # companions' looks, in the order they follow you
        self.trail = [(self.x, self.y)]     # tiles you've just left, newest last (each follower takes one)
        self.trail_facing = {}
        self.repaint()
        self.sprites = {}
        self.item_sprites = {k: item_sprite(k, self.S) for k in ("herb", "shard", "chest", "coins", "bundle")}
        self.folk_looks = [dict(look, hair=(90 + 40 * i, 70, 50), coat=(150 - 30 * i, 120, 90 + 40 * i),
                                hat=None, hat_style="none") for i in range(len(land.folk))]

    def repaint(self):
        self.map = paint_land(self.land, self.S, self.navigator, self.gate_open)
        self.landmarks = tiles.landmarks(self.land, self.S, THEMES[self.land.element])

    def walk_sprite(self, look, direction, frame):
        key = (id(look), direction, frame)
        if key not in self.sprites:
            self.sprites[key] = walker(look, direction, frame, self.S)
        return self.sprites[key]

    # ----- what's where ---------------------------------------------------
    def can_walk(self, x, y):
        ch = self.land.tile(x, y)
        if ch in WALKABLE:
            return True
        if ch == "?":
            return self.navigator
        if ch == "G":
            return self.gate_open
        if ch == "W":
            return True
        return False

    def thing_at(self, x, y):
        """What you'd bump into or talk to at a tile."""
        ch = self.land.tile(x, y)
        if ch == "I":
            return ("inn",)
        if ch == "M":
            return ("market",)
        if ch == "S":
            return ("sign",)
        if ch == "G" and not self.gate_open:
            return ("gate_shut",)
        for i, pos in enumerate(self.land.folk):
            if pos == (x, y):
                return ("folk", i)
        if self.lord_look and self.lord_seen and (x, y) == self.land.lord_spot:
            return ("lord",)
        return None

    def wild_at(self, x, y):
        for w in self.wild:
            if (w.x, w.y) == (x, y):
                return w
        return None

    # ----- drawing --------------------------------------------------------
    def view(self):
        """Where you're drawn (in tiles, between two while moving) and the corner of the view, in pixels."""
        fx, fy = float(self.x), float(self.y)
        if self.slide:
            ox, oy, left = self.slide
            t = left / 4.0
            fx, fy = self.x + (ox - self.x) * t, self.y + (oy - self.y) * t
        cam_x = max(0, min(MW * T - VIEW_W, fx * T + T / 2 - VIEW_W / 2))
        cam_y = max(0, min(MH * T - VIEW_H, fy * T + T / 2 - VIEW_H / 2))
        return fx, fy, int(round(cam_x * self.S)), int(round(cam_y * self.S))

    def draw(self, lit=True, others=()):
        """The view. lit=False leaves out the light (for someone drawing more on top first).
        others: more people to draw among everyone else, as (look, facing, frame, x, y) in tiles."""
        S = self.S
        tick = self.ui.tick
        fx, fy, x0, y0 = self.view()
        cv = Canvas.__new__(Canvas)
        cv.S, cv.lw, cv.lh = S, VIEW_W, VIEW_H
        cv.w, cv.h = int(VIEW_W * S), int(VIEW_H * S)
        cv.px = [row[x0:x0 + cv.w] for row in self.map.px[y0:y0 + cv.h]]

        def at(tx, ty, dy=0.0):
            return (int(round((tx * T + T / 2) * S)) - x0, int(round((ty * T + T + dy) * S)) - y0)

        things = []
        for pos, kind in self.land.pickups.items():
            if pos not in self.picked:
                things.append((pos[1], self.item_sprites[kind], at(*pos)))
        for i, pos in enumerate(self.land.folk):
            things.append((pos[1], self.walk_sprite(self.folk_looks[i], "down", 0), at(*pos)))
        if self.lord_look and self.lord_seen:
            things.append((self.land.lord_spot[1], self.walk_sprite(self.lord_look, "left", 0), at(*self.land.lord_spot)))
        for w in self.wild:
            spr = creatures.frames(w.mon.sid, "normal", None, S, 9)[0]
            bob = -1 if ((tick // 8) + w.x) % 2 else 0
            things.append((w.y, spr, at(w.x, w.y, bob)))
        frame = (self.step_count % 2) if self.slide else 0
        for i, (px, py, facing) in enumerate(self.follower_spots()):
            things.append((py, self.walk_sprite(self.followers[i], facing, frame), at(px, py)))
        things.append((fy + 0.01, self.walk_sprite(self.look, self.facing, frame), at(fx, fy)))
        for look, facing, step, x, y in others:          # anyone else a scene has put here
            things.append((y, self.walk_sprite(look, facing, step), at(x, y)))
        for row, spr, (px, py) in self.landmarks:        # the stall and the inn, in front of anyone behind them
            things.append((row, spr, (px - x0, py - y0)))
        for _, spr, (px, py) in sorted(things, key=lambda t: t[0]):
            spr.blit(cv, px, py)
        if self.banner > 0:
            self.banner -= 1
            name = self.title
            w = mini_width(name)
            cv.rect(2, 2, 6 + w, 10, (20, 16, 30))
            draw_mini(cv, 4, 4, name, (255, 230, 170))
        if lit and self.light:
            tint(cv, self.light)
        return cv

    title = ""

    def follower_tiles(self):
        """The tile each companion is on (or heading for): {tile: which companion}."""
        here = (self.x, self.y)
        line = [here] + self.trail[::-1]
        out = {}
        for i in range(len(self.followers)):
            t = line[min(i + 1, len(line) - 1)]
            if t != here and t not in out:
                out[t] = i
        return out

    def bumped(self):
        """A wild creature on one of your companions' tiles: (it, which companion), or None."""
        for t, i in self.follower_tiles().items():
            w = self.wild_at(*t)
            if w:
                return w, i
        return None

    def follower_spots(self):
        """Where each companion is drawn: on the tiles you've just left, one each, sliding along as you
        do. (Moved somewhere new, they gather on your tile and come out behind you as you walk.)"""
        here = (self.x, self.y)
        if not self.trail or abs(self.trail[-1][0] - here[0]) + abs(self.trail[-1][1] - here[1]) > 1:
            self.trail = [here]                              # arrived somewhere new: start the line again
        f = 1.0 - (self.slide[2] / 4.0 if self.slide else 0.0)
        line = [here] + self.trail[::-1]                     # you, then the tiles you left, newest first
        out = []
        for i in range(len(self.followers)):
            to = line[min(i + 1, len(line) - 1)]
            frm = line[min(i + 2, len(line) - 1)] if self.slide else to
            x, y = frm[0] + (to[0] - frm[0]) * f, frm[1] + (to[1] - frm[1]) * f
            dx, dy = to[0] - frm[0], to[1] - frm[1]
            if dx or dy:
                self.trail_facing[i] = ("right" if dx > 0 else "left") if dx else ("down" if dy > 0 else "up")
            out.append((x, y, self.trail_facing.get(i, self.facing)))
        return out

    # ----- moving ---------------------------------------------------------
    def move_wild(self, rng):
        for w in self.wild:
            if rng.random() < 0.5:
                continue
            dx, dy = rng.choice(list(DIRS.values()))
            nx, ny = w.x + dx, w.y + dy
            if self.land.tile(nx, ny) in '."' and not self.wild_at(nx, ny) and self.thing_at(nx, ny) is None:
                w.x, w.y = nx, ny
        return self.wild_at(self.x, self.y)

    def after_step(self):
        """Things that happen when you arrive on a tile."""
        pos = (self.x, self.y)
        w = self.wild_at(*pos)
        if w:
            return ("wild", w)
        hit = self.bumped()                  # a companion behind you walks into one
        if hit:
            return ("wild", hit[0], hit[1])
        if pos in self.land.pickups and pos not in self.picked:
            return ("pickup", self.land.pickups[pos], pos)
        if self.land.tile(*pos) == "G":
            return ("gate",)
        if self.land.tile(*pos) == "W":
            return ("gate_west",)
        if self.land.tile(*pos) == "?" and not self.hidden_told:
            self.hidden_told = True
            return ("hidden",)
        if self.lord_look:
            if self.x >= self.land.lord_x and not self.lord_seen:
                return ("lord",)
            if not self.warned and 0 < self.land.lord_x - self.x <= 5:
                self.warned = True
                return ("warn",)
        return None

    def run(self, rows_fn, rng):
        """Walk until something happens. rows_fn() gives the text-box lines."""
        ui = self.ui
        ui.take()
        want = None
        while True:
            if self.slide:
                ox, oy, left = self.slide
                self.slide = (ox, oy, left - 1) if left > 1 else None
                if not self.slide:
                    ev = self.after_step()
                    if ev:
                        return ev
            keys = ui.take()
            if self.pilot:
                k = self.pilot(self)
                keys = [k] if k else []
            for k in keys:
                if k in DIRS or k in ("enter", "menu", "map"):
                    want = k
            if not self.slide and want:
                k, want = want, None
                if k == "menu":
                    return ("menu",)
                if k == "map":
                    return ("map",)
                dx, dy = DIRS[self.facing] if k == "enter" else DIRS[k]
                if k != "enter":
                    self.facing = k
                tx, ty = self.x + dx, self.y + dy
                thing = self.thing_at(tx, ty)
                if thing:
                    return thing
                w = self.wild_at(tx, ty)
                if k != "enter" and (w or self.can_walk(tx, ty)):
                    self.slide = (self.x, self.y, 4)
                    self.trail = (self.trail + [(self.x, self.y)])[-8:]
                    self.x, self.y = tx, ty
                    self.step_count += 1
            if ui.tick % 18 == 0 and not self.slide:
                w = self.move_wild(rng)
                if w:
                    return ("wild", w)
                hit = self.bumped()              # or one wanders into a companion
                if hit:
                    return ("wild", hit[0], hit[1])
            ui.frame(self.draw(), rows_fn())
