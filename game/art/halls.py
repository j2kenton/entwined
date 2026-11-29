"""Pixel art for the Citadel's floors: obsidian halls, the vents in their walls, and
the things companions' creatures make (a pillar, vines) or work on (brush, machines).

Drawn like the lands: sixteen units to a tile (eight logical pixels), so in HD one
real pixel per unit.
"""
import math

from ..engine.canvas import Canvas, Sprite, darker, lighter, mix
from .tiles import INK, Painter

U = 16
FLOOR = (58, 44, 80)
FLOOR2 = (54, 41, 75)
GROUT = (40, 30, 58)
WALL_TOP = (30, 23, 44)
WALL_FACE = (78, 62, 104)
WALL_FACE2 = (66, 52, 90)
BRASS = (196, 150, 70)
GRILLE = (20, 16, 30)
SLAT = (128, 136, 160)
WIND = (196, 214, 246)


def _h(x, y, n):
    return ((x * 73856093) ^ (y * 19349663) ^ 0x2F3759DF) % n


def paint(layout, S):
    """The floor's fixed parts as one picture: floor, walls, vents, the machine, the stairs."""
    w, h = layout.w, layout.h
    cv = Canvas(w * 8, h * 8, scale=S, fill=FLOOR)
    p = Painter(cv, S)

    def solid(x, y):
        return layout.ch(x, y) not in ".M,~FEQWegc"

    for y in range(h):
        for x in range(w):
            X, Y = x * U, y * U
            ch = layout.ch(x, y)
            if ch in ".M,~FEQWegc":
                base = FLOOR if (x + y) % 2 else FLOOR2
                if ch in "FEQW":                                       # scorched where it burns
                    base = mix(base, (40, 20, 22), 0.5)
                p.rect(X, Y, X + 15, Y + 15, base)
                p.rect(X, Y, X + 15, Y, GROUT)
                p.rect(X, Y, X, Y + 15, GROUT)
                p.rect(X + 1, Y + 1, X + 14, Y + 1, lighter(base, 0.08))
                if _h(x, y, 5) == 0:                                   # a glint in the obsidian
                    u, v = 3 + _h(x, y, 9), 4 + _h(y, x, 8)
                    p.rect(X + u, Y + v, X + u + 1, Y + v, (96, 80, 128))
                if (x, y) in layout.landings:                          # where a whirlwind leaves you
                    for a in range(0, 360, 30):
                        r = math.radians(a)
                        p.px(X + 8 + round(math.cos(r) * 5), Y + 8 + round(math.sin(r) * 4), (92, 76, 124))
                if (x, y) == layout.start:                             # the stair you came up by
                    for k in range(4):
                        p.rect(X + 2, Y + 4 + k * 3, X + 13, Y + 5 + k * 3, mix((96, 80, 128), (20, 14, 30), k / 4))
            else:
                face = not solid(x, y + 1)                             # the face shows above open floor
                p.rect(X, Y, X + 15, Y + 15, WALL_TOP)
                if face:
                    p.rect(X, Y + 6, X + 15, Y + 15, WALL_FACE)
                    p.rect(X, Y + 6, X + 15, Y + 6, lighter(WALL_FACE, 0.2))
                    for row, v in enumerate((9, 12)):
                        p.rect(X, Y + v, X + 15, Y + v, WALL_FACE2)
                        off = 4 if (row + x) % 2 else 10
                        p.rect(X + off, Y + v - 2, X + off, Y + v, WALL_FACE2)
                else:
                    p.rect(X + 2, Y + 2, X + 13, Y + 13, darker(WALL_TOP, 0.9))
                if (x, y) in layout.vents:
                    _vent(p, X, Y, layout.vents[(x, y)], face)
                elif ch == "K":
                    _machine(p, X, Y)
                elif ch == "X":
                    _stairs_up(p, X, Y)
                elif ch == "i":
                    _brazier(p, X, Y, face)
    return cv


def _vent(p, X, Y, vent, face):
    """A grille, on the side the gust comes out of."""
    (dx, dy), group = vent
    if dy == -1:                    # blowing up out of a wall below the room: the grille on its top
        u0, v0, u1, v1 = X + 2, Y + 1, X + 13, Y + 6
    elif dy == 1:                   # blowing down from the wall above: on its face
        u0, v0, u1, v1 = X + 2, Y + 8, X + 13, Y + 14
    elif dx == 1:
        u0, v0, u1, v1 = X + 9, Y + 3, X + 15, Y + 13
    else:
        u0, v0, u1, v1 = X, Y + 3, X + 6, Y + 13
    p.rect(u0 - 1, v0 - 1, u1 + 1, v1 + 1, (110, 112, 132) if group is None else darker(BRASS, 0.8))
    p.rect(u0, v0, u1, v1, GRILLE)
    if dx:                          # slats across the way the air comes
        for v in range(v0 + 1, v1, 2):
            p.rect(u0 + 1, v, u1 - 1, v, SLAT)
    else:
        for u in range(u0 + 1, u1, 2):
            p.rect(u, v0 + 1, u, v1 - 1, SLAT)


def _machine(p, X, Y):
    """The machine in the wall: a brass box with a dial and a lever."""
    p.rect(X + 1, Y + 2, X + 14, Y + 15, INK)
    p.rect(X + 2, Y + 3, X + 13, Y + 14, (112, 96, 70))
    p.rect(X + 2, Y + 3, X + 13, Y + 3, BRASS)
    p.rect(X + 4, Y + 5, X + 9, Y + 10, (230, 224, 204))
    p.rect(X + 6, Y + 7, X + 7, Y + 8, (60, 40, 40))
    for k in range(3):                                         # copper coils down the side
        p.rect(X + 11, Y + 5 + k * 3, X + 12, Y + 6 + k * 3, (200, 120, 64))


def _stairs_up(p, X, Y):
    for k in range(5):
        p.rect(X + 1 + k, Y + 14 - k * 3, X + 14 - k, Y + 15 - k * 3, mix((150, 132, 180), (40, 30, 58), k / 5))
    p.rect(X, Y, X + 15, Y + 1, WALL_TOP)


# ----- the things that change ------------------------------------------------------------
def wind_streaks(cv, x0, y0, tiles, tick, water=False):
    """Gusts (or currents): thin streaks running the way they flow (x0, y0: the view's top left, logical)."""
    colour = (170, 220, 255) if water else WIND
    for (x, y), (dx, dy) in tiles:
        X, Y = x * 8 - x0, y * 8 - y0
        if X < -8 or Y < -8 or X > cv.lw or Y > cv.lh:
            continue
        for lane, ph in ((2, 0), (5.5, 3.7)):
            t = (tick * 0.55 + ph + _h(x, y, 7)) % 8
            if dx:
                sx = X + (t if dx > 0 else 8 - t)
                cv.line(sx, Y + lane, sx - dx * 2.5, Y + lane, colour)
            else:
                sy = Y + (t if dy > 0 else 8 - t)
                cv.line(X + lane, sy, X + lane, sy - dy * 2.5, colour)


def lamp(cv, X, Y, on):
    """The light on a machine or a switched vent: lit while it runs."""
    cv.rect(X, Y, X, Y, (120, 255, 150) if on else (60, 70, 64))


def pillar(cv, X, Y, rise=1.0):
    """Earth raised into a stone pillar (X, Y: the tile's top left, logical)."""
    hgt = 10 * rise
    base = Y + 7
    cv.ellipse(X + 4, base, 3.6, 1.3, (30, 22, 40))
    cv.rect(X + 1, base - hgt, X + 6, base, (138, 104, 70))
    cv.rect(X + 1, base - hgt, X + 1, base, (170, 132, 92))
    cv.rect(X + 6, base - hgt, X + 6, base, (100, 74, 50))
    for k in range(1, int(hgt) // 3 + 1):
        cv.rect(X + 2, base - k * 3, X + 5, base - k * 3, (118, 88, 60))
    cv.ellipse(X + 3.5, base - hgt, 2.9, 1.2, (184, 148, 104))


def vines(cv, X, Y, tick):
    """A knot of roots grown up out of the floor, for holding on to."""
    for k, (cx, cy) in enumerate(((2.5, 5), (5.5, 4.5), (4, 2.5))):
        cv.ellipse(X + cx, Y + cy, 2.2, 1.6, (44, 96, 52))
        cv.ellipse(X + cx, Y + cy - 0.3, 1.4, 0.8, (86, 156, 80))
    cv.line(X + 1, Y + 6.5, X + 7, Y + 2, (34, 70, 40))
    cv.line(X + 1.5, Y + 2.5, X + 6.5, Y + 6.5, (34, 70, 40))
    sway = 0.5 if (tick // 10) % 2 else 0
    cv.set(X + 1 + sway, Y + 1.5, (140, 210, 110))
    cv.set(X + 6, Y + 1 + sway, (140, 210, 110))


def brush(cv, X, Y, wet, seed):
    """A heap of dry brush blown into a corner; soaked, it's dark and dripping."""
    body = (88, 92, 110) if wet else (156, 118, 62)
    hi = (130, 140, 170) if wet else (204, 164, 98)
    lo = (52, 54, 70) if wet else (94, 66, 34)
    cv.ellipse(X + 4, Y + 5, 3.9, 2.9, lo)
    cv.ellipse(X + 4, Y + 4.6, 3.4, 2.4, body)
    for k in range(5):                                         # twigs
        a = (seed * 37 + k * 71) % 360
        r = math.radians(a)
        cv.line(X + 4, Y + 4.6, X + 4 + math.cos(r) * 3.6, Y + 4.6 + math.sin(r) * 2.6, hi if k % 2 else lo)
    if wet:
        cv.set(X + 2, Y + 7.6, (120, 170, 230))
        cv.set(X + 5.5, Y + 7.8, (120, 170, 230))


def flames(cv, X, Y, t):
    """Brush burning away (t from 0 to 1)."""
    hgt = 7 * (1 - t) + 1
    for k, dx in enumerate((1.5, 4, 6.5)):
        flick = math.sin(t * 20 + k * 2) * 0.8
        cv.polygon([(X + dx - 1.6, Y + 7), (X + dx + flick, Y + 7 - hgt), (X + dx + 1.6, Y + 7)], (240, 120, 40))
        cv.polygon([(X + dx - 0.8, Y + 7), (X + dx + flick * 0.5, Y + 7 - hgt * 0.6), (X + dx + 0.8, Y + 7)], (255, 220, 120))


WISP_COLOURS = {"breeze": (WIND, (255, 255, 255)), "wave": ((120, 190, 250), (230, 250, 255)),
                "flame": ((255, 140, 50), (255, 236, 150)), "root": ((200, 220, 140), (250, 255, 220)),
                "soil": ((190, 160, 120), (240, 220, 190)), "lightning": ((250, 240, 120), (255, 255, 255))}


def wisp(cv, X, Y, tick, seed, element="breeze"):
    """A wisp of the floor's nature: a little whirlwind, a whirlpool, an ember, a seed-puff, a dust devil, a spark."""
    a_col, b_col = WISP_COLOURS.get(element, WISP_COLOURS["breeze"])
    for k in range(3):
        a = (tick * 0.35 + seed + k * 2.1)
        r = 1.2 + k * 0.9
        cx, cy = X + 4 + math.cos(a) * r, Y + 4 + math.sin(a) * r * 0.6
        cv.ellipse(cx, cy, 0.9, 0.7, mix(a_col, b_col, k / 3))
    cv.ellipse(X + 4, Y + 7, 2.2, 0.7, (40, 30, 58))


def gaze(cv, X, Y, strong=False):
    """A creature's line of sight: the floor tinted where it's looking (more strongly over darkness)."""
    k = 0.32 if strong else 0.16
    S = cv.S
    x0, y0 = int(round(X * S)), int(round(Y * S))
    for py in range(max(0, y0), min(cv.h, y0 + int(8 * S))):
        row = cv.px[py]
        for px in range(max(0, x0), min(cv.w, x0 + int(8 * S))):
            c = row[px]
            if c is not None:
                row[px] = mix(c, (255, 120, 96), k)


def mark(cv, X, Y):
    """A target: the tile a power is about to be used on."""
    gold = (255, 214, 120)
    for (a, b) in ((0, 0), (7, 0), (0, 7), (7, 7)):
        sx = 1 if a == 0 else -1
        sy = 1 if b == 0 else -1
        cv.line(X + a, Y + b, X + a + sx * 2, Y + b, gold)
        cv.line(X + a, Y + b, X + a, Y + b + sy * 2, gold)


def alarm(cv, X, Y):
    """The "!" over a creature that has seen you."""
    cv.rect(X + 2, Y - 9, X + 6, Y - 1, INK)
    cv.rect(X + 3, Y - 8, X + 5, Y - 2, (255, 236, 160))
    cv.rect(X + 4, Y - 7, X + 4, Y - 5, (200, 40, 40))
    cv.rect(X + 4, Y - 3, X + 4, Y - 3, (200, 40, 40))


def _brazier(p, X, Y, face):
    """An iron brazier on a stand, cold until someone lights it."""
    p.rect(X + 6, Y + 8, X + 9, Y + 15, (40, 34, 46))
    p.rect(X + 2, Y + 3, X + 13, Y + 8, INK)
    p.rect(X + 3, Y + 4, X + 12, Y + 7, (70, 62, 76))
    p.rect(X + 4, Y + 4, X + 11, Y + 4, (40, 36, 44))


# ----- the other floors' living parts --------------------------------------------------
def water(cv, X, Y, tick, x, y, deep=True):
    """Water over the floor. Deep: dark, with nothing to see below. Shallow: pale, the floor's tiles
    showing through and little ripples where you'd wade."""
    if deep:
        base = (26, 46, 104)
        cv.rect(X, Y, X + 7, Y + 7, base)
        cv.rect(X, Y + 5, X + 7, Y + 7, (22, 38, 90))
        glint = (70, 110, 180)
        for k in range(2):
            ph = (tick * 0.12 + x * 1.7 + y * 2.3 + k * 3.1) % 8
            gx, gy = X + ph, Y + 2 + k * 3 + ((x + k) % 2)
            cv.line(gx, gy, gx + 1.6, gy, glint)
        return
    base = (110, 168, 190)
    cv.rect(X, Y, X + 7, Y + 7, base)
    cv.rect(X, Y, X + 7, Y, (88, 140, 166))                   # the floor's tile edges, seen through the water
    cv.rect(X, Y, X, Y + 7, (88, 140, 166))
    r = 1.2 + ((tick * 0.08 + x + y) % 2.4)                   # a ripple, spreading
    cv.ellipse(X + 4, Y + 4, r, r * 0.6, (150, 204, 222))
    cv.ellipse(X + 4, Y + 4, max(0.1, r - 0.6), max(0.1, (r - 0.6) * 0.6), base)

FIRE_FRAMES = 20                                               # a loop of flames, drawn once and reused
_fire = {}


def fire_tile(cv, X, Y, tick):
    """Floor on fire: tongues of flame flickering up from it. (The flames are drawn once, as a short
    loop, and stamped down after that: a floor full of fire is drawn in a moment.)"""
    S = cv.S
    if S not in _fire:
        frames = []
        for t in range(FIRE_FRAMES):
            one = Canvas(8, 8, scale=S)
            one.rect(0, 0, 7, 7, (110, 36, 24))
            for k, dx in enumerate((1.3, 4, 6.7)):
                a = 2 * math.pi * t / FIRE_FRAMES
                h = 4.5 + 1.8 * math.sin(a * 2 + k * 2.2)
                one.polygon([(dx - 1.5, 8), (dx + 0.4 * math.sin(a + k), 8 - h), (dx + 1.5, 8)], (236, 98, 34))
                one.polygon([(dx - 0.7, 8), (dx, 8 - h * 0.55), (dx + 0.7, 8)], (255, 214, 110))
            frames.append(Sprite.from_canvas(one))
        _fire[S] = frames
    _fire[S][(tick // 2) % FIRE_FRAMES].blit(cv, int(round(X * S)), int(round(Y * S)))


def embers(cv, X, Y, tick, left=None):
    """Floor that isn't burning: cold, or put out for now (glowing redder as it's about to flare up)."""
    warm = 0.0 if left is None else max(0.0, 1 - left / 6)
    cv.rect(X, Y, X + 7, Y + 7, mix((52, 40, 46), (120, 40, 26), warm))
    for k in range(3):
        ex, ey = X + 1.5 + k * 2.4, Y + 2 + (k * 5) % 5
        cv.set(ex, ey, mix((80, 60, 60), (255, 120, 40), warm if (tick // 6 + k) % 2 else warm * 0.6))
    if left is not None and (tick // 8) % 2 == 0:              # a wisp of steam while it's out
        cv.line(X + 4, Y + 1, X + 4.6, Y - 1.5, (190, 190, 200))


def plate(cv, X, Y, live, tick):
    """An iron floor plate: dull when dead; humming and sparking when live."""
    base = (96, 100, 116) if not live else (122, 118, 92)
    cv.rect(X, Y, X + 7, Y + 7, darker(base, 0.7))
    cv.rect(X + 0.5, Y + 0.5, X + 6.5, Y + 6.5, base)
    for (a, b) in ((1, 1), (6, 1), (1, 6), (6, 6)):            # rivets
        cv.set(X + a, Y + b, lighter(base, 0.3))
    if live:
        k = tick % 9
        if k < 5:
            sx, sy = X + 1 + (tick * 3 % 6), Y + 1 + (tick * 5 % 6)
            cv.line(sx, sy, sx + 1.5, sy + 1, (255, 250, 170))
            cv.line(sx + 1.5, sy + 1, sx + 0.5, sy + 2.5, (255, 250, 170))


def boulder(cv, X, Y):
    cv.ellipse(X + 4, Y + 7, 3.8, 1.1, (30, 22, 40))
    cv.ellipse(X + 4, Y + 4.4, 3.8, 3.4, INK)
    cv.ellipse(X + 4, Y + 4.4, 3.4, 3.0, (138, 126, 120))
    cv.ellipse(X + 3, Y + 3.4, 1.8, 1.3, (176, 166, 158))
    cv.line(X + 4.5, Y + 4.5, X + 6, Y + 6, (100, 90, 88))


def hole(cv, X, Y):
    """A hole in the floor, down into the dark."""
    cv.rect(X, Y, X + 7, Y + 7, (10, 6, 14))
    cv.rect(X, Y, X + 7, Y + 1, (46, 34, 60))
    cv.rect(X, Y + 2, X + 7, Y + 2, (24, 16, 32))


def cracks(cv, X, Y, seed):
    """Cracked floor: it will give way once you've crossed it."""
    c = (28, 20, 38)
    a = seed % 3
    cv.line(X + 1, Y + 2 + a, X + 4, Y + 4, c)
    cv.line(X + 4, Y + 4, X + 7, Y + 3, c)
    cv.line(X + 4, Y + 4, X + 3 + a, Y + 7, c)
    cv.line(X + 2, Y + 6, X + 3.5, Y + 5, c)


def filled(cv, X, Y):
    """A hole filled in (by a boulder, or a pillar risen only to the floor)."""
    cv.rect(X, Y, X + 7, Y + 7, (104, 86, 68))
    cv.rect(X, Y, X + 7, Y, (130, 108, 86))
    cv.set(X + 2, Y + 3, (84, 68, 54))
    cv.set(X + 5, Y + 5, (84, 68, 54))


def briar(cv, X, Y, wet, seed):
    """A tangle of briars, rooted in the floor: green and thorny, or dark and dripping once soaked."""
    body = (48, 84, 70) if wet else (58, 104, 50)
    hi = (90, 130, 140) if wet else (104, 150, 70)
    cv.ellipse(X + 4, Y + 4.5, 4, 3.6, darker(body, 0.6))
    cv.ellipse(X + 4, Y + 4.2, 3.5, 3.1, body)
    for k in range(6):
        a = math.radians((seed * 53 + k * 60) % 360)
        cv.line(X + 4, Y + 4.2, X + 4 + math.cos(a) * 3.4, Y + 4.2 + math.sin(a) * 3, hi if k % 2 else darker(body, 0.7))
    for k in range(3):                                         # thorns
        a = math.radians((seed * 31 + k * 120) % 360)
        cv.set(X + 4 + math.cos(a) * 3.8, Y + 4.2 + math.sin(a) * 3.4, (210, 200, 150))
    if wet:
        cv.set(X + 2, Y + 7.6, (120, 170, 230))


def lamp_flame(cv, X, Y, tick):
    for k, dx in enumerate((5, 8, 11)):
        h = 3 + math.sin(tick * 0.3 + k * 2) * 1.2
        cv.polygon([(X + dx / 2 - 1.2, Y + 2), (X + dx / 2, Y + 2 - h), (X + dx / 2 + 1.2, Y + 2)], (240, 130, 50))
        cv.polygon([(X + dx / 2 - 0.6, Y + 2), (X + dx / 2, Y + 2 - h * 0.55), (X + dx / 2 + 0.6, Y + 2)], (255, 224, 140))


def darkness(cv, x0, y0, lights, tick):
    """An unlit floor: dark except near you and round any brazier you've lit. (Worked out in small
    blocks, not pixel by pixel, so it stays quick.)"""
    S = cv.S
    cell = 2                                                   # logical pixels to a block
    step = max(1, int(round(cell * S)))
    dark = (6, 4, 12)
    lit = tuple((tx * 8 + 4 - x0, ty * 8 + 4 - y0, (r * 8) ** 2) for tx, ty, r in lights)
    for by, bx, k in _shade_blocks(lit, cv.w, cv.h, step, S):
        rows = cv.px[by:by + step]
        if k >= 0.86:
            for row in rows:
                row[bx:bx + step] = [dark] * len(row[bx:bx + step])
            continue
        shade = _shades.setdefault(k, {})                      # each colour, at each shade, worked out once
        for row in rows:
            seg = row[bx:bx + step]
            for i, c in enumerate(seg):
                if c is not None:
                    d = shade.get(c)
                    if d is None:
                        d = shade[c] = (int(c[0] * (1 - k) + dark[0] * k), int(c[1] * (1 - k) + dark[1] * k),
                                        int(c[2] * (1 - k) + dark[2] * k))
                    seg[i] = d
            row[bx:bx + step] = seg


_shades = {}
_blocks = {}


def _shade_blocks(lit, w, h, step, S):
    """Which blocks of the view are darkened, and how much: (y, x, shade) for each. The same lights in
    the same places give the same pattern, so it's kept and reused while nothing moves."""
    key = (lit, w, h, step)
    if key not in _blocks:
        if len(_blocks) > 64:
            _blocks.clear()
        out = []
        for by in range(0, h, step):
            ly = (by + step / 2) / S
            for bx in range(0, w, step):
                lx = (bx + step / 2) / S
                best = 0.0
                for (cx, cy, r2) in lit:
                    d2 = ((lx - cx) ** 2 + (ly - cy) ** 2) / r2
                    if d2 < 1:
                        b = 1 - d2
                        if b > best:
                            best = b
                if best >= 0.97:
                    continue
                out.append((by, bx, round(0.9 * (1 - best) ** 1.5 * 6) / 6))   # a few steady shades, not endless blends
        _blocks[key] = out
    return _blocks[key]

def bridge(cv, X, Y, wet, tick):
    """Living vines grown across a hole, thick enough to walk on."""
    rope = (60, 110, 60) if not wet else (60, 96, 110)
    for k, y in enumerate((1.5, 3.5, 5.5)):
        cv.line(X, Y + y + 0.4 * math.sin(tick * 0.05 + k), X + 7.5, Y + y, rope)
        cv.line(X, Y + y + 1, X + 7.5, Y + y + 1, darker(rope, 0.7))
    for x in (1.5, 4.5, 7):
        cv.set(X + x, Y + 2.5, (130, 190, 100))


def grate(cv, X, Y, blazing):
    """An iron grate the bellows blast fire up through: water won't put that out."""
    bar = (44, 36, 40) if blazing else (70, 62, 66)
    cv.rect(X, Y, X + 7, Y, bar)
    cv.rect(X, Y + 7, X + 7, Y + 7, bar)
    for x in (0, 2.5, 5, 7):
        cv.rect(X + x, Y, X + x, Y + 7, bar)
