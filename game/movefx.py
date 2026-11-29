"""What each move looks like in a fight: an effect of its own, matching what it does.

Every effect takes the battle `b`, the attacker's side `att`, the target's side
`tgt`, whether it hit, and the colours of its nature. They all work in either
direction (your creature at the bottom left, the opponent at the top right).

An attack plays in three beats, so it's always plain who did what to whom:
  1. the wind-up, on the attacker (windup: it draws back, glows faintly in its
     nature's colour, motes stream in to it);
  2. something crosses the field from it to the target (a rolling wave, a vine,
     ribbons of wind, a crack in the ground), or, for what falls from the sky,
     a streak shot up from the attacker first (send_up);
  3. the blow lands, on the target only (strike: it blinks and is knocked back,
     a starburst marks the spot, the screen shakes, the health bar falls).
Effects are drawn as shapes with dark outlines, like the creatures (shape(),
drawn on the battle's own layer), rather than as loose dots. Moves on itself
(guards, power-ups, healing) stay on the creature, with nothing crossing over.
"""
import math

WATER = [(120, 200, 255), (200, 240, 255), (60, 140, 230), (255, 255, 255)]
FIRE = [(255, 220, 90), (255, 140, 40), (230, 60, 30), (255, 250, 200)]
EMBER = [(255, 170, 70), (255, 110, 40), (255, 230, 150)]
LEAF = [(120, 205, 90), (60, 150, 60), (200, 240, 130)]
VINE = (70, 140, 60)
THORN = (40, 80, 36)
WOOD = [(150, 100, 60), (120, 80, 48), (176, 124, 76)]
WIND = [(255, 255, 255), (196, 228, 238), (150, 192, 208)]     # some grey-blue in it, to show against a pale sky
MUD = [(140, 95, 55), (110, 72, 42), (170, 120, 70)]
SAND = [(230, 200, 150), (210, 176, 120), (250, 226, 180)]
ROCK = [(150, 146, 160), (118, 114, 128), (186, 182, 196)]
BOLT = [(255, 255, 255), (255, 245, 150), (255, 225, 80)]
SOOT = [(70, 64, 72), (96, 88, 96), (50, 46, 54)]
WHITE = [(255, 255, 255), (230, 230, 240), (200, 200, 214)]
HEAL = [(150, 255, 170), (255, 255, 255), (110, 220, 140)]


def P(*a, **k):
    from .battle import Particle
    return Particle(*a, **k)


def ease(t):
    return 1 - (1 - t) * (1 - t)


def frame(b):
    b.ui.frame(b.draw(), b.rows)


def impact(b, tgt, cols, n=26, shake=6, speed=1.8, g=0.05):
    tgt.flash, b.shake = 12, shake
    b.land(tgt)
    b.burst(tgt.centre, cols, n, speed=speed, g=g, r=(0.5, 1.0, 1.3))


def miss_puff(b, tgt, cols):
    """It went wide: a little fizzle beside the target."""
    fx = b.fx
    tx, ty = tgt.centre
    for _ in range(10):
        b.parts.append(P(tx - tgt.dir * fx.uniform(10, 16), ty + fx.uniform(4, 12), fx.uniform(-0.5, 0.5),
                         fx.uniform(-1.0, -0.3), 10, 0.5, fx.choice(cols), g=0.12))


def line(b, pts, col, life, w=0):
    b.lines.append([pts, col, life, w])


def lunge(b, att, reach, out=4, back=4):
    for t in [(i + 1) / out for i in range(out)]:
        att.dx, att.dy = reach[0] * ease(t), reach[1] * ease(t)
        frame(b)


def retreat(b, att, reach, steps=4):
    for t in [1 - (i + 1) / steps for i in range(steps)]:
        att.dx, att.dy = reach[0] * t, reach[1] * t
        frame(b)
    att.dx = att.dy = 0


def toward(att, short=10, tall=6):
    """A step toward the other side, in this side's direction."""
    return (-short, tall) if att.far else (short, -tall)


# ----- the three beats of an attack: wind-up on the attacker, something crossing over, the blow landing -----
GROUND = -1e9                  # a shape's depth for what lies on the ground: behind both creatures


def shape(b, fn, frames=1, depth=None):
    """Draw something of our own (a wave, a cloud, a starburst) for the next few frames. depth: the y
    on the field it stands at, so it goes behind or in front of each creature (GROUND: behind both);
    None draws it in front of everything."""
    b.shapes.append([fn, frames, depth])


def outline(cv, pts, col, r=0.55):
    """A dark edge round a filled shape, the way the creatures are drawn."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        cv.thick_line(x0, y0, x1, y1, r, col)


def windup(b, att, cols, n=8):
    """The attacker gathers itself: it draws back, glows in its nature's colour, and motes of it stream
    in to its mouth. (So it's plain who is acting, before anything crosses the field.)"""
    fx = b.fx
    mx, my = att.mouth
    for i in range(n):
        t = ease((i + 1) / n)
        att.dx, att.dy = -att.dir * 2.5 * t, att.dir * 1.2 * t
        for _ in range(2):
            a = fx.uniform(0, math.tau)
            r = fx.uniform(9, 13)
            b.parts.append(P(mx + math.cos(a) * r, my + math.sin(a) * r, -math.cos(a) * r / 6, -math.sin(a) * r / 6,
                             6, fx.choice([0.8, 1.2]), fx.choice(cols)))
        if i == n - 3:
            att.flash, att.flash_col = 4, cols[0]
        frame(b)


def let_go(b, att):
    """...and lets go: a quick snap forward, back to its place."""
    for d in (1.5, 0.5, 0):
        att.dx, att.dy = att.dir * d, -att.dir * d * 0.5
        frame(b)
    att.dx = att.dy = 0


def send_up(b, att, glow, core):
    """For what comes down from the sky: a streak shot straight up from the attacker, out of sight."""
    fx = b.fx
    mx, my = att.mouth
    for i in range(5):
        top = my - (my + 8) * (i + 1) / 5
        pts = [(mx, my)] + [(mx + fx.uniform(-1.5, 1.5), my + (top - my) * k / 4) for k in range(1, 4)] + [(mx, top)]
        line(b, pts, glow, 2, 1.1)
        line(b, pts, core, 2, 0.5)
        frame(b)
    b.wait(3)


def star(cv, cx, cy, r, edge, fill, core):
    """A starburst: the mark of a blow landing."""
    pts = []
    for k in range(16):
        a = k * math.tau / 16 + 0.2
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr * 0.85))
    cv.polygon(pts, fill)
    outline(cv, pts, edge, 0.45)
    cv.ellipse(cx, cy, r * 0.3, r * 0.26, core)


def strike(b, att, tgt, cols, shake=8, n=16, size=9):
    """The blow lands: the target blinks and is knocked back a step, a starburst marks the spot, and
    pieces of the attack fly off it."""
    from .engine.canvas import darker
    tx, ty = tgt.centre
    tgt.flash, tgt.flash_col = 10, "blink"
    b.shake = shake
    b.land(tgt)
    for k, grow in enumerate((0.6, 1.0, 0.9, 0.6)):
        shape(b, lambda cv, s=size * grow: star(cv, tx, ty, s, darker(cols[2 % len(cols)], 0.5), cols[0], cols[1 % len(cols)]))
        tgt.dx, tgt.dy = att.dir * (3 - k * 0.8), -att.dir * (1.5 - k * 0.4)     # knocked back, away from the attacker
        if k == 0:
            b.burst(tgt.centre, cols, n, speed=2.0, g=0.08, r=(1.0, 1.4))
        frame(b)
    tgt.dx = tgt.dy = 0


# the starburst a blow leaves, by what struck: (fill, middle, edge)
FIRE_STAR = [(255, 170, 60), (255, 240, 180), (200, 60, 20)]
LEAF_STAR = [(150, 220, 100), (240, 255, 210), (50, 110, 40)]
WIND_STAR = [(220, 240, 250), (255, 255, 255), (110, 150, 170)]
BOLT_STAR = [(255, 240, 130), (255, 255, 255), (200, 150, 40)]
ROCK_STAR = [(200, 190, 170), (255, 250, 240), (90, 80, 70)]
WOOD_STAR = [(200, 150, 90), (250, 230, 190), (90, 60, 30)]
DUST_STAR = [(226, 210, 180), (255, 250, 240), (120, 100, 80)]


def tongue(cv, x, y, h, w):
    """A tongue of flame standing up from (x, y): dark red edge, orange body, yellow heart."""
    if h < 1:
        return
    pts = [(x - w, y), (x - w * 0.45, y - h * 0.55), (x, y - h), (x + w * 0.45, y - h * 0.5), (x + w, y)]
    cv.polygon(pts, (236, 98, 34))
    outline(cv, pts, (150, 40, 20), 0.4)
    cv.polygon([(x - w * 0.5, y), (x, y - h * 0.6), (x + w * 0.5, y)], (255, 214, 110))


def ring(cv, x, y, rx, ry, spin, col, gap=True, r=0.5):
    """A ring of wind seen from the side: an ellipse with a gap in it that turns, so it seems to spin."""
    n = 14
    pts = [(x + math.cos(spin + k * math.tau / n) * rx, y + math.sin(spin + k * math.tau / n) * ry) for k in range(n + 1)]
    for k in range(n):
        if gap and k in (0, 1, 7):
            continue
        cv.thick_line(pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1], r, col)


def log(cv, x, y):
    """A felled log, lying across: bark, an outline, and the pale cut ends."""
    bark, bark2, edge, end, rings = (128, 84, 48), (100, 64, 36), (56, 34, 18), (222, 190, 140), (170, 130, 86)
    cv.polygon([(x - 13, y - 3.2), (x + 13, y - 3.2), (x + 13, y + 3.2), (x - 13, y + 3.2)], bark)
    for dy in (-1.4, 1.2):
        cv.thick_line(x - 11, y + dy, x + 11, y + dy, 0.35, bark2)
    cv.thick_line(x - 13, y - 3.2, x + 13, y - 3.2, 0.5, edge)
    cv.thick_line(x - 13, y + 3.2, x + 13, y + 3.2, 0.5, edge)
    for ex in (x - 13, x + 13):
        cv.ellipse(ex, y, 2.4, 3.6, edge)
        cv.ellipse(ex, y, 1.9, 3.1, end)
        cv.ellipse(ex, y, 0.9, 1.5, rings)


def rock(cv, x, y, r, seed):
    """A rock: an uneven lump with a lit top and a dark outline."""
    pts = [(x + math.cos(k * math.tau / 7 + seed) * r * (0.8 + 0.2 * ((seed * 7 + k * 3) % 3)),
            y + math.sin(k * math.tau / 7 + seed) * r * 0.85) for k in range(7)]
    cv.polygon(pts, (138, 132, 146))
    cv.polygon([pts[3], pts[4], pts[5], (x, y - r * 0.1)], (180, 176, 190))
    outline(cv, pts, (66, 62, 78), 0.45)


def jagged(b, a, z, bends=6, spread=4):
    fx = b.fx
    pts = [a]
    for k in range(1, bends):
        t = k / bends
        pts.append((a[0] + (z[0] - a[0]) * t + fx.uniform(-spread, spread), a[1] + (z[1] - a[1]) * t + fx.uniform(-spread / 2, spread / 2)))
    pts.append(z)
    return pts


# =====================================================================
# Water
# =====================================================================
WATER_WAVE = dict(body=(58, 138, 226), dark=(24, 66, 150), light=(120, 196, 250), foam=(240, 250, 255), spray=WATER)
MUD_WAVE = dict(body=(132, 90, 52), dark=(70, 44, 24), light=(170, 122, 72), foam=(206, 170, 118), spray=MUD)


def draw_wave(cv, bx, by, h, curl, ahead, pal, wide=1.6):
    """A wave as a shape: its back, its crest, and the lip curling forward (the way it's rolling)
    over whatever is ahead, with a dark edge and a line of foam along the top."""
    s = h / 30
    w = s * wide                                          # wider than it is tall: a wave, not a pillar
    pts = [(bx - ahead * 9 * w, by + 1), (bx - ahead * 8 * w, by - h * 0.55), (bx - ahead * 4 * w, by - h),
           (bx + ahead * 2 * w, by - h - 1.5 * s), (bx + ahead * (7 + 15 * curl) * w, by - h + 3 * s + curl * h * 0.55),
           (bx + ahead * (3 + 9 * curl) * w, by - h * 0.45), (bx + ahead * 8 * w, by + 1)]
    cv.polygon(pts, pal["body"])
    cv.polygon([pts[1], pts[2], pts[3], (pts[3][0], pts[3][1] + h * 0.3), (pts[1][0], pts[1][1] + 2)], pal["light"])
    outline(cv, pts, pal["dark"])
    for k in range(6):
        t = k / 5
        x = pts[2][0] + (pts[4][0] - pts[2][0]) * t
        y = pts[2][1] + (pts[4][1] - pts[2][1]) * t - math.sin(t * math.pi) * 1.5
        cv.ellipse(x, y, 1.3 * max(0.6, s), 1.0 * max(0.6, s), pal["foam"])


def roll(b, att, tgt, hit, pal, peak, rise=12, frames=14, wide=1.6, star=None):
    """A wave raised in front of the attacker rolls across the field at the target, growing as it
    comes (peak: how tall it gets), then curls over and crashes down on it."""
    fx = b.fx
    tx, ty = tgt.centre
    (ax, ay), (fx_, fy) = att.foot, tgt.foot
    ahead = att.dir                                       # the way it rolls: towards the target
    start = (ax + ahead * 14, ay - ahead * 2)             # between the attacker and the target
    goal = (fx_, fy + 1) if hit else (fx_ - ahead * 22, fy + 3)
    end = (start[0] + (goal[0] - start[0]) * 0.8, start[1] + (goal[1] - start[1]) * 0.8)   # just short of it
    windup(b, att, pal["spray"])
    let_go(b, att)
    # (while it rises and rolls it stands on the field at its own depth: the attacker in front of it,
    # the target behind or in front by where it has got to; only the crash comes down over the target)
    for i in range(6):                                    # it rises, between the two of them
        shape(b, lambda cv, h=rise * ease((i + 1) / 6): draw_wave(cv, start[0], start[1], h, 0, ahead, pal, wide),
              depth=start[1])
        frame(b)
    for i in range(frames):                               # it rolls across, growing as it comes
        t = ease((i + 1) / frames)
        bx, by = start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t
        shape(b, lambda cv, bx=bx, by=by, h=rise + (peak - rise) * t: draw_wave(cv, bx, by, h, 0.15 * t, ahead, pal, wide),
              depth=by)
        for _ in range(2):                                # spray off the back of it
            b.parts.append(P(bx - ahead * fx.uniform(4, 9), by - fx.uniform(0, 6), -ahead * fx.uniform(0.2, 0.6),
                             -fx.uniform(0.2, 0.8), 8, fx.choice([0.8, 1.2]), fx.choice(pal["spray"]), g=0.08))
        frame(b)
    bx, by = end
    for i in range(6):                                    # it curls over, and comes down
        shape(b, lambda cv, c=0.15 + 0.85 * (i + 1) / 6: draw_wave(cv, bx, by, peak * (1 - 0.35 * c), c, ahead, pal, wide))
        frame(b)
    if not hit:
        b.burst((bx + ahead * 8, by), pal["spray"], 18, speed=1.6, g=0.15, r=(0.8, 1.2))
        miss_puff(b, tgt, pal["spray"])
        b.wait(6)
        return
    for _ in range(20):                                   # the crash: heavy drops thrown off the target
        b.parts.append(P(tx + fx.uniform(-8, 8), ty + fx.uniform(-6, 4), fx.uniform(-1.6, 1.6), fx.uniform(-2.0, -0.4),
                         int(fx.uniform(10, 16)), fx.choice([1.0, 1.4]), fx.choice(pal["spray"]), g=0.16))
    strike(b, att, tgt, star or [pal["light"], pal["foam"], pal["dark"]], shake=9 if peak >= 24 else 6)
    b.wait(6)


def wave_crash(b, att, tgt, hit, cols, big=False):
    """A wave rises in front of the attacker and rolls across to crash down on the target
    (Breaker's towers over it; a Tidal Burst is smaller, and quicker)."""
    if big:
        roll(b, att, tgt, hit, WATER_WAVE, peak=28)
    else:
        roll(b, att, tgt, hit, WATER_WAVE, peak=18, rise=8, frames=11)


def jet(b, att, tgt, hit, cols, big=False):
    """A thin, fast jet of water, straight at the target."""
    fx = b.fx
    sx, sy = att.mouth
    tx, ty = tgt.centre

    def spray(i):
        for _ in range(6):
            life = 6
            b.parts.append(P(sx + fx.uniform(-0.5, 0.5), sy + fx.uniform(-0.5, 0.5), (tx - sx) / life, (ty - sy) / life,
                             life, fx.choice([1.0, 1.3]), fx.choice(WATER)))
    b.wait(12, spray)
    b.wait(5)
    if not hit:
        miss_puff(b, tgt, WATER)
        return
    impact(b, tgt, WATER, 18, shake=4, speed=1.6, g=0.12)


def slap(b, att, tgt, hit, cols, big=False):
    """A slap of a fin: a lunge, and a splash of droplets."""
    fx = b.fx
    reach = toward(att, 12, 8)
    lunge(b, att, reach, 4)
    if hit:
        tgt.flash, b.shake = 10, 5
        b.land(tgt)
        tx, ty = tgt.centre
        for _ in range(22):
            b.parts.append(P(tx + fx.uniform(-4, 4), ty + fx.uniform(-2, 4), fx.uniform(-1.4, 1.4), fx.uniform(-2.2, -0.6),
                             int(fx.uniform(10, 16)), fx.choice([0.5, 1.0]), fx.choice(WATER + WHITE), g=0.16))
    b.wait(3)
    retreat(b, att, reach)
    b.wait(6)


def bubble(b, att, tgt, hit, cols, big=False):
    """Bubbles rise and gather into a shell around it."""
    fx = b.fx
    cx, cy = att.centre
    r0 = 13 if att.far else 16

    def gather(i):
        if i < 16:
            for _ in range(3):
                a = fx.uniform(0, math.tau)
                r = r0 * fx.uniform(0.9, 1.1)
                x, y = cx + math.cos(a) * r, cy + math.sin(a) * r * 0.8
                rr = fx.choice([1.8, 2.3])
                b.parts.append(P(x, y + 6, 0, -0.35, 22, rr, (90, 170, 240)))
                b.parts.append(P(x, y + 6, 0, -0.35, 22, rr - 0.6, (170, 220, 255)))
                b.parts.append(P(x - rr * 0.4, y + 6 - rr * 0.4, 0, -0.35, 22, 0.6, (255, 255, 255)))
    b.wait(26, gather)


# =====================================================================
# Fire
# =====================================================================
def dash(b, att, tgt, hit, cols, big=False, kind="flame"):
    """It gathers itself and charges across the field (wreathed in flame, or kicking up dust behind
    it), and slams into the target."""
    fx = b.fx
    windup(b, att, FIRE if kind == "flame" else SAND, n=5)
    reach = (-24, 22) if att.far else (30, -17)
    (fx0, fy0) = att.foot
    trail = []
    for i in range(9):
        t = ease((i + 1) / 9)
        att.dx, att.dy = reach[0] * t, reach[1] * t
        x, y = fx0 + att.dx, fy0 + att.dy
        trail.append((x, y))
        if kind == "flame":
            # wreathed in flame as it runs (the flames go with it, round its back), and leaving a trail
            # of them on the ground behind; all of it behind its body, never over its face
            def flames(cv, x=x, y=y, pts=list(trail[-5:-1]), i=i):
                for k, (px, py) in enumerate(pts):            # the trail, dying down behind
                    tongue(cv, px - att.dir * 4, py, 5 + 2.2 * k, 2.4 + 0.4 * k)
                for dx, h in ((-15, 12), (-10, 19), (-4, 24), (4, 25), (10, 20), (15, 13)):   # the wreath, showing round it
                    tongue(cv, x + dx - att.dir * 4, y - 2, h * (0.85 + 0.15 * math.sin(i * 1.7 + dx)), 3.4)
            shape(b, flames, depth=y - 0.5)
        else:
            for _ in range(2):
                b.parts.append(P(x - att.dir * fx.uniform(4, 10), y - fx.uniform(0, 3), -att.dir * fx.uniform(0.1, 0.4),
                                 -fx.uniform(0.2, 0.6), 12, fx.choice([1.2, 1.6, 2.0]), fx.choice(SAND + MUD[:1])))
        frame(b)
    if hit:
        strike(b, att, tgt, FIRE_STAR if kind == "flame" else DUST_STAR, shake=7)
    else:
        miss_puff(b, tgt, FIRE if kind == "flame" else SAND)
    b.wait(3)
    for i in range(8):
        t = 1 - ease((i + 1) / 8)
        att.dx, att.dy = reach[0] * t, reach[1] * t
        frame(b)
    att.dx = att.dy = 0


def dart(b, att, tgt, hit, cols, big=False):
    """Too quick to see: a blur across the field, with streaks behind it."""
    fx = b.fx
    reach = (-24, 22) if att.far else (30, -17)
    for t in (0.35, 0.75, 1.0):
        att.dx, att.dy = reach[0] * t, reach[1] * t
        cx, cy = att.centre
        for k in range(4):
            y = cy + att.dy + fx.uniform(-6, 6)
            x = cx + att.dx
            line(b, [(x - att.dir * 4, y), (x - att.dir * 14, y)], (240, 240, 250), 5, 0.6)
        frame(b)
    if hit:
        impact(b, tgt, WHITE, 18, shake=5)
    b.wait(3)
    retreat(b, att, reach, 5)


def claw(b, att, tgt, hit, cols, big=False):
    """Claw marks raked across the target (glowing, for an ember claw)."""
    fx = b.fx
    reach = toward(att, 10, 6)
    lunge(b, att, reach, 4)
    if hit:
        tgt.flash, b.shake = 10, 7 if big else 5
        b.land(tgt)
        cx, cy = tgt.centre
        n = 4 if big else 3
        size = 1.4 if big else 1.0
        for k in range(n):
            pts = [(cx - 9 * size + k * 5 * size, cy - 9 * size), (cx - 3 * size + k * 5 * size, cy + 7 * size)]
            for c, life, w in ((cols[0], 10, 1.0 if big else 0.8), (cols[-1], 6, 0.5)):
                line(b, pts, c, life, w)
        b.burst(tgt.centre, cols, 10, speed=1.2)
    b.wait(3)
    retreat(b, att, reach)
    b.wait(8)


def flicker(b, att, tgt, hit, cols, big=False):
    """Three little flames dart at the target, one after another."""
    fx = b.fx
    sx, sy = att.mouth
    tx, ty = tgt.centre
    for k in range(3):
        life = 9
        ox, oy = fx.uniform(-3, 3), fx.uniform(-3, 3)
        for _ in range(3):
            b.parts.append(P(sx, sy, (tx + ox - sx) / life, (ty + oy - sy) / life, life, fx.choice([1.0, 1.3]), fx.choice(FIRE)))
        b.wait(4)
    b.wait(6)
    if not hit:
        miss_puff(b, tgt, FIRE)
        return
    impact(b, tgt, FIRE, 18, shake=4)


CRUST, MOLTEN, HOT = (84, 26, 14), (232, 92, 30), (255, 206, 96)


def glob(cv, x, y, r):
    """A gob of molten rock: a dark crust, an orange body, a glowing heart."""
    cv.ellipse(x, y, r + 0.6, r * 0.9 + 0.6, CRUST)
    cv.ellipse(x, y, r, r * 0.9, MOLTEN)
    cv.ellipse(x - r * 0.25, y - r * 0.25, r * 0.5, r * 0.45, HOT)


def eruption(b, att, tgt, hit, cols, big=False):
    """The attacker heaves out a broad burst of molten rock: globs of magma flung in arcs across the
    field, a whole spray of them, that splatter all over the target, pool at its feet and set it alight."""
    fx = b.fx
    windup(b, att, FIRE, n=8)
    let_go(b, att)
    sx, sy = att.mouth
    tx, ty = tgt.centre
    (fx_, fy) = tgt.foot
    if not hit:
        tx, ty = tx - tgt.dir * 20, ty + 12
    g = 0.16
    flying = []                                           # [x, y, vx, vy, r]
    stuck = []                                            # splashes clinging to the target: [dx, dy, r, drip]
    landed = 0
    struck = False
    for i in range(30):
        if i < 14:                                        # the burst: three globs a frame, fanned out into a broad spray
            for _ in range(3):
                t = fx.uniform(10, 15)                    # frames to reach the target
                ax, ay = tx + fx.uniform(-9, 9), ty + fx.uniform(-8, 8)
                flying.append([sx + fx.uniform(-2, 2), sy + fx.uniform(-2, 2), (ax - sx) / t,
                               (ay - sy) / t - 0.5 * g * t, fx.choice([1.4, 1.9, 2.4, 2.9])])
        still = []
        for p in flying:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += g
            b.parts.append(P(p[0], p[1], 0, -0.2, 6, 0.6, fx.choice([(70, 60, 64), (255, 150, 60)])))   # smoke, embers
            arrived = (p[0] - tx) * att.dir >= -2 and abs(p[1] - ty) < 14
            if arrived:
                landed += 1
                if hit and len(stuck) < 9:
                    stuck.append([p[0] - tx, p[1] - ty, p[4] * 0.8, 0.0])
                for _ in range(3):
                    b.parts.append(P(p[0], p[1], fx.uniform(-1.2, 1.2), fx.uniform(-1.6, -0.2), 10, 1.0,
                                     fx.choice(EMBER), g=0.14))
            elif p[1] < 70:
                still.append(p)
        flying = still
        pending_strike = hit and landed >= 6 and not struck      # the blow lands with the first few globs
        struck = struck or pending_strike
        for s in stuck:                                   # splashes slide down it a little
            s[3] = min(4.0, s[3] + 0.15)
        pool = min(1.0, landed / 20)

        def draw(cv, flying=[list(p) for p in flying], stuck=[list(s) for s in stuck], pool=pool):
            for x, y, vx, vy, r in flying:
                glob(cv, x, y, r)
            for dx, dy, r, drip in stuck:
                glob(cv, tx + dx, ty + dy + drip, r)
                cv.thick_line(tx + dx, ty + dy + drip, tx + dx, ty + dy + drip + r + drip * 0.6, 0.5, MOLTEN)

        def ground(cv, pool=pool):
            if pool:
                cv.ellipse(fx_, fy + 0.5, 14 * pool + 0.8, 3 * pool + 0.5, CRUST)
                cv.ellipse(fx_, fy + 0.5, 14 * pool, 3 * pool, MOLTEN)
                cv.ellipse(fx_, fy + 0.3, 8 * pool, 1.6 * pool, HOT)

        def flames(cv, pool=pool, i=i):
            for dx, k in ((-10, 0.7), (-4, 1.0), (3, 0.9), (9, 0.7)):
                tongue(cv, fx_ + dx, fy + 1, 9 * pool * k * (0.8 + 0.2 * math.sin(i * 1.4 + dx)), 2.6 * k)
        keep = 5 if pending_strike else 1                 # (kept up through the blow)
        shape(b, ground, keep, depth=GROUND)
        if hit:
            shape(b, flames, keep, depth=fy - 0.5)
        shape(b, draw, keep)
        if pending_strike:
            strike(b, att, tgt, FIRE_STAR, shake=10, n=12)
        frame(b)
        if i > 24 and not flying:
            break
    b.wait(4)


def kindle(b, att, tgt, hit, cols, big=False):
    """Flames lick up from its feet and wrap around it."""
    fx = b.fx
    fx_, fy = att.foot
    w = 12 if att.far else 15

    def burn(i):
        for _ in range(4):
            b.parts.append(P(fx_ + fx.uniform(-w, w), fy - fx.uniform(0, 6), fx.uniform(-0.15, 0.15), fx.uniform(-1.4, -0.7),
                             int(fx.uniform(10, 18)), fx.choice([0.5, 1.0, 1.3]), fx.choice(FIRE)))
        if i == 10:
            att.flash = 6
    b.wait(24, burn)


def soot(b, att, tgt, hit, cols, big=False):
    """A thick cloud of soot rolls over to the target's face."""
    b.anim_cloud(att, tgt, SOOT)


# =====================================================================
# Root
# =====================================================================
def lash(b, att, tgt, hit, cols, big=False):
    """A thorny vine grows out of the attacker and whips across the field, snapping against the target."""
    fx = b.fx
    windup(b, att, LEAF, n=6)
    sx, sy = att.mouth
    tx, ty = tgt.centre
    if not hit:
        tx, ty = tx - tgt.dir * 16, ty + 10
    bow = -8 if att.far else -10
    pts = [(sx + (tx - sx) * (k / 12), sy + (ty - sy) * (k / 12) + bow * math.sin(k / 12 * math.pi)) for k in range(13)]

    def vine(cv, seg):
        for (x0, y0), (x1, y1) in zip(seg, seg[1:]):
            cv.thick_line(x0, y0, x1, y1, 1.0, THORN)
        for (x0, y0), (x1, y1) in zip(seg, seg[1:]):
            cv.thick_line(x0, y0, x1, y1, 0.55, VINE)
        for k, (x, y) in enumerate(seg[1:], 1):           # leaves along it, and thorns
            if k % 3 == 0:
                side = 1 if k % 2 else -1
                cv.ellipse(x, y + side * 1.6, 1.6, 0.9, THORN)
                cv.ellipse(x, y + side * 1.6, 1.2, 0.6, (120, 205, 90))
            elif k % 3 == 1:
                cv.set(x, y - 1.2, (210, 200, 150))
    let_go(b, att)
    for n in range(2, 14):
        shape(b, lambda cv, seg=pts[:n]: vine(cv, seg))
        frame(b)
    if not hit:
        b.wait(4, lambda i: shape(b, lambda cv: vine(cv, pts)))
        miss_puff(b, tgt, LEAF)
        return
    shape(b, lambda cv: vine(cv, pts), 4)
    strike(b, att, tgt, LEAF_STAR, shake=6)


def volley(b, att, tgt, hit, cols, big=False, kind="seed"):
    """A volley of little shots (seeds, or flicked sand)."""
    fx = b.fx
    sx, sy = att.mouth
    tx, ty = tgt.centre
    shot = LEAF[:1] + WOOD[:1] if kind == "seed" else SAND
    for k in range(8):
        life = 10
        ox, oy = fx.uniform(-4, 4), fx.uniform(-4, 4)
        b.parts.append(P(sx, sy, (tx + ox - sx) / life, (ty + oy - sy) / life - 0.5, life, 1.2, fx.choice(shot), g=0.1))
        b.wait(2)
    b.wait(8)
    if not hit:
        miss_puff(b, tgt, shot)
        return
    impact(b, tgt, shot, 14, shake=3, speed=1.2)


def fall(b, att, tgt, hit, cols, big=False, kind="log"):
    """The attacker calls it down: a streak shot up into the sky, then something heavy drops out of it
    onto the target (a felled log, or rocks), its shadow on the ground growing as it falls."""
    fx = b.fx
    windup(b, att, LEAF + WOOD[:1] if kind == "log" else ROCK + SAND[:1], n=6)
    if kind == "log":
        send_up(b, att, (150, 220, 120), (240, 255, 220))
    else:
        send_up(b, att, (220, 200, 150), (255, 250, 230))
    let_go(b, att)
    tx, ty = tgt.centre
    fx_, fy = tgt.foot
    land_x = tx if hit else tx - tgt.dir * 18
    land_y = ty if hit else fy - 3
    rocks = [(-6, 0, 3.4, 0.3), (5, -5, 2.8, 1.7), (1, -11, 3.0, 2.9), (-3, -17, 2.4, 4.1)]

    def drop(cv, y, shadow):
        cv.ellipse(land_x, fy + 0.5, 4 + 9 * shadow, 0.8 + 1.2 * shadow, (40, 30, 30))    # its shadow, growing
        if kind == "log":
            log(cv, land_x, y)
        else:
            for dx, dy, r, seed in rocks:
                rock(cv, land_x + dx, y + dy, r, seed)
    y, vy = -10.0, 1.0
    while y < land_y:
        vy += 0.32
        y = min(land_y, y + vy)
        shape(b, lambda cv, y=y, s=(y + 10) / (land_y + 10): drop(cv, y, s))
        frame(b)
    if not hit:
        shape(b, lambda cv: drop(cv, land_y, 1.0), 8)
        b.burst((land_x, fy), MUD + ROCK, 14, speed=1.2, g=0.1)
        b.shake = 4
        b.wait(8)
        return
    shape(b, lambda cv: drop(cv, land_y, 1.0), 6)
    strike(b, att, tgt, WOOD_STAR if kind == "log" else ROCK_STAR, shake=10, n=18)
    b.wait(6)


def thorns(b, att, tgt, hit, cols, big=False):
    """Thorns spring up out of the ground all around it."""
    fx = b.fx
    fx_, fy = att.foot
    w = 14 if att.far else 17
    spikes = [(fx_ + fx.uniform(-w, w), fx.uniform(5, 10)) for _ in range(12)]
    for i in range(18):
        t = min(1.0, (i + 1) / 8)
        for x, h in spikes:
            tip = (x + (x - fx_) * 0.08, fy + 1 - h * t)
            line(b, [(x, fy + 1), tip], (70, 130, 56), 2, 0.8)
            line(b, [tip, (tip[0], tip[1] + 1.5)], (210, 236, 150), 2, 0.5)
        frame(b)
    b.wait(6)


def roots(b, att, tgt, hit, cols, big=False):
    """Roots reach down from its feet into the ground, and it draws strength back up."""
    fx = b.fx
    fx_, fy = att.foot
    tips = [(fx_ + fx.uniform(-4, 4), fy) for _ in range(6)]
    paths = [[t] for t in tips]
    for i in range(10):
        for pth in paths:
            x, y = pth[-1]
            pth.append((x + fx.uniform(-2.2, 2.2), y + 0.9))
            line(b, list(pth), (176, 124, 76), 2, 0.7)
        frame(b)
    for pth in paths:
        line(b, pth, (150, 100, 60), 16, 0.7)
    b.anim_rise(att, HEAL, frames=16)


# =====================================================================
# Breeze
# =====================================================================
def gust(b, att, tgt, hit, cols, big=False):
    """The attacker beats up the air, and ribbons of wind sweep out of it across the field, carrying
    leaves, and buffet the target."""
    fx = b.fx
    windup(b, att, WIND, n=6 if big else 4)
    let_go(b, att)
    sx, sy = att.mouth
    tx, ty = tgt.centre
    if not hit:
        tx, ty = tx - tgt.dir * 18, ty + 12
    ribbons = [(-5, 0.0), (0, 1.8), (5, 3.6)] if big else [(-3, 0.0), (3, 2.0)]
    frames = 12 if big else 9

    def ribbon(cv, off, phase, head):
        """One ribbon of wind: a wavering band from the attacker, its front end at `head` (0 to 1)."""
        tail = max(0.0, head - 0.45)
        pts = []
        for k in range(9):
            t = tail + (head - tail) * k / 8
            x = sx + (tx - sx) * t
            y = sy + (ty - sy) * t + off * (1 - t * 0.6) + math.sin(t * 9 + phase) * 1.8
            pts.append((x, y))
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            cv.thick_line(x0, y0, x1, y1, 0.85, (130, 172, 192))
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            cv.thick_line(x0, y0, x1, y1, 0.4, (250, 254, 255))
    for i in range(frames + 4):
        for k, (off, delay) in enumerate(ribbons):
            head = min(1.0, max(0.0, (i - delay) / frames))
            if head > 0:
                shape(b, lambda cv, off=off, ph=i * 0.5 + k, h=head: ribbon(cv, off, ph, h))
        if i % 2 == 0:
            b.parts.append(P(sx, sy + fx.uniform(-4, 4), (tx - sx) / 12, (ty - sy) / 12, 12, 1.2, fx.choice(LEAF)))
        frame(b)
    if not hit:
        miss_puff(b, tgt, WIND)
        return
    strike(b, att, tgt, WIND_STAR, shake=6 if big else 4, n=12)


def cyclone(b, att, tgt, hit, cols, big=False):
    """The attacker whips up a little whirlwind in front of itself; it spins across the field to the
    target and grows into a cyclone round it, lifting dust and leaves."""
    fx = b.fx
    windup(b, att, WIND, n=6)
    let_go(b, att)
    (ax, ay), (fx_, fy) = att.foot, tgt.foot
    if not hit:
        fx_ -= tgt.dir * 18
    sx, sy = ax + att.dir * 14, ay - att.dir * 2

    def funnel(cv, x, y, h, w, spin):
        """A whirlwind: rings widening upwards, each with a turning gap, so it spins."""
        n = 6
        for k in range(n):
            t = k / (n - 1)
            ry = 0.9 + 1.2 * t
            ring(cv, x + math.sin(spin * 0.5 + t * 2) * 1.2 * t, y - h * t, w * (0.35 + 0.65 * t), ry, spin + k,
                 (120, 160, 180), r=0.75)
            ring(cv, x + math.sin(spin * 0.5 + t * 2) * 1.2 * t, y - h * t, w * (0.35 + 0.65 * t), ry, spin + k,
                 (250, 254, 255), r=0.35)
    for i in range(12):                                   # a small one spins across the field
        t = ease((i + 1) / 12)
        x, y = sx + (fx_ - sx) * t, sy + (fy - sy) * t
        shape(b, lambda cv, x=x, y=y, i=i: funnel(cv, x, y, 12, 5, i * 0.9))
        b.parts.append(P(x + fx.uniform(-3, 3), y, fx.uniform(-0.3, 0.3), -0.5, 8, 1.0, fx.choice(SAND)))
        frame(b)
    for i in range(16):                                   # and grows into a cyclone round the target
        g = ease(min(1.0, (i + 1) / 6))
        shape(b, lambda cv, g=g, i=i: funnel(cv, fx_, fy, 12 + 22 * g, 5 + 10 * g, i * 0.9))
        for _ in range(2):                                # dust and leaves caught up in it
            a = fx.uniform(0, math.tau)
            b.parts.append(P(fx_ + math.cos(a) * 9 * g, fy - fx.uniform(0, 28 * g), -math.sin(a) * 0.8, -0.7, 8,
                             fx.choice([0.8, 1.2]), fx.choice(SAND[:2] + LEAF[:1] + WIND[1:])))
        if i == 8 and hit:
            shape(b, lambda cv: funnel(cv, fx_, fy, 34, 15, 8 * 0.9), 4)      # (kept up through the blow)
            strike(b, att, tgt, WIND_STAR, shake=9, n=16)
        frame(b)
    b.wait(4)


def updraft(b, att, tgt, hit, cols, big=False):
    """A spiral of air lifts around it."""
    fx = b.fx
    cx, cy = att.centre
    fx_, fy = att.foot

    def lift(i):
        for k in range(5):
            a = i * 0.6 + k * math.tau / 5
            b.parts.append(P(cx + math.cos(a) * 13, fy - (i * 1.5 + k * 4) % 30, 0, -0.8, 7, 1.1, fx.choice(WIND)))
        if i == 12:
            att.flash = 6
    b.wait(24, lift)


def dust_devil(b, att, tgt, hit, cols, big=False):
    """A little whirl of dust skitters over and spins in the target's face."""
    fx = b.fx
    sx, sy = att.centre
    tx, ty = tgt.centre
    for i in range(24):
        t = min(1.0, i / 16)
        x, y = sx + (tx - sx) * ease(t), sy + (ty - sy) * ease(t)
        for k in range(5):
            a = i * 0.9 + k * math.tau / 5
            r = 4 + (i % 4)
            b.parts.append(P(x + math.cos(a) * r, y + math.sin(a) * r * 0.5 - k * 1.5, 0, -0.2, 7, fx.choice([1.2, 1.6]),
                             fx.choice(SAND + MUD[:1])))
        frame(b)


# =====================================================================
# Soil
# =====================================================================
def mudslide(b, att, tgt, hit, cols, big=False):
    """A low, heavy wave of mud heaves up in front of the attacker and rolls along the ground into the target."""
    roll(b, att, tgt, hit, MUD_WAVE, peak=15, rise=6, frames=12, wide=2.3)


def dig(b, att, tgt, hit, cols, big=False):
    """It burrows into the ground, and comes up under the target."""
    fx = b.fx
    depth = 38 if att.far else 50
    fx_, fy = att.foot

    def down(i):
        att.sink = int(ease((i + 1) / 10) * depth)
        for _ in range(3):
            b.parts.append(P(fx_ + fx.uniform(-10, 10), fy, fx.uniform(-0.8, 0.8), fx.uniform(-1.6, -0.6), 10, 1.0,
                             fx.choice(MUD), g=0.15))
    b.wait(10, down)
    att.on = False
    b.wait(10)
    tx_, ty_ = tgt.foot
    if hit:
        b.burst((tx_, ty_ - 2), MUD, 30, speed=2.2, g=0.18)
        impact(b, tgt, MUD + WHITE, 16, shake=7)
    else:
        b.burst((tx_ - tgt.dir * 18, ty_), MUD, 16, speed=1.6, g=0.18)
    b.wait(8)
    att.on = True

    def up(i):
        att.sink = int((1 - ease((i + 1) / 10)) * depth)
    b.wait(10, up)
    att.sink = 0


def stone(b, att, tgt, hit, cols, big=False):
    """Flecks of stone fly in and set hard all over it."""
    fx = b.fx
    cx, cy = att.centre

    def gather(i):
        if i < 16:
            for _ in range(3):
                a = fx.uniform(0, math.tau)
                r = fx.uniform(16, 22)
                x, y = cx + math.cos(a) * r, cy + math.sin(a) * r * 0.8
                b.parts.append(P(x, y, (cx - x) / 10, (cy - y) / 10, 10, fx.choice([0.8, 1.2]), fx.choice(ROCK)))
        if i == 16:
            att.flash = 8
    b.wait(24, gather)


def fling(b, att, tgt, hit, cols, big=False):
    """Clods of mud arc over and splat in the target's face."""
    fx = b.fx
    sx, sy = att.mouth
    tx, ty = tgt.centre
    for k in range(3):
        life = 16
        b.parts.append(P(sx, sy, (tx - sx) / life, (ty - sy) / life - 1.6, life, 2.2, fx.choice(MUD), g=0.2))
        b.wait(4)
    b.wait(12)
    b.burst((tx, ty - 3), MUD, 16, speed=1.2, g=0.12)


# =====================================================================
# Lightning
# =====================================================================
CLOUD_EDGE, CLOUD, CLOUD_TOP = (36, 34, 52), (74, 72, 96), (104, 102, 128)


def storm(b, att, tgt, hit, cols):
    """The attacker crackles and shoots a bolt up into the sky; storm clouds roll in over the target;
    lightning comes down out of them, forking as it strikes."""
    fx = b.fx
    tx, ty = tgt.centre
    if not hit:
        tx -= tgt.dir * 20
    windup(b, att, BOLT)
    send_up(b, att, (255, 236, 120), (255, 255, 255))
    let_go(b, att)
    cloud_y = max(3.0, ty - 17)
    puffs = [(-11, 1.5, 6.5), (-4, -1, 7.5), (4, 0, 7), (11, 2, 6)]       # (x, y, size) about the cloud's middle

    def draw_cloud(cv, gather):
        for k, (dx, dy, r) in enumerate(puffs):
            x = tx + dx * (1 + (1 - gather) * 3)          # rolling in from both sides
            y = cloud_y + dy
            cv.ellipse(x, y, r + 0.7, r * 0.62 + 0.7, CLOUD_EDGE)
        for k, (dx, dy, r) in enumerate(puffs):
            x = tx + dx * (1 + (1 - gather) * 3)
            y = cloud_y + dy
            cv.ellipse(x, y, r, r * 0.62, CLOUD)
            cv.ellipse(x - r * 0.2, y - r * 0.2, r * 0.6, r * 0.35, CLOUD_TOP)
    for i in range(10):
        shape(b, lambda cv, g=ease((i + 1) / 10): draw_cloud(cv, g))
        frame(b)
    for flick in range(4):
        shape(b, lambda cv: draw_cloud(cv, 1.0), 2)
        start = (tx + fx.uniform(-5, 5), cloud_y + 4)
        pts = jagged(b, start, (tx, ty), bends=7, spread=5)
        line(b, pts, (255, 236, 120), 2, 1.4)
        line(b, pts, BOLT[flick % 2], 2, 0.7)
        mid = pts[len(pts) // 2]
        line(b, jagged(b, mid, (mid[0] + fx.uniform(-10, 10), mid[1] + fx.uniform(4, 10)), bends=3, spread=2),
             BOLT[0], 2, 0.55)
        frame(b)
        frame(b)
    b.wait(4, lambda i: shape(b, lambda cv: draw_cloud(cv, 1.0)))
    if not hit:
        b.burst((tx, ty + 8), BOLT, 10, speed=1.2)
        b.wait(6)
        return
    strike(b, att, tgt, [(255, 240, 130), (255, 255, 255), (200, 150, 40)], shake=10, n=20)
    b.wait(4)


def bolt(b, att, tgt, hit, cols, big=False, quick=False):
    """A bolt of lightning leaps from the attacker across the field, forking as it strikes (a big one,
    a Storm Crash, comes down out of a storm instead)."""
    if big and not quick:
        return storm(b, att, tgt, hit, cols)
    fx = b.fx
    tx, ty = tgt.centre
    if not hit:
        tx -= tgt.dir * 20
    windup(b, att, BOLT, n=4 if quick else 6)
    let_go(b, att)
    start = att.mouth
    for flick in range(4 if big else 3):
        pts = jagged(b, start, (tx, ty), bends=7 if not quick else 5, spread=5 if not quick else 3)
        col = BOLT[flick % 2]
        line(b, pts, (255, 236, 120), 2, 1.3 if big else 1.0)        # the glow round it
        line(b, pts, col, 2, 0.7 if big else 0.55)
        mid = pts[len(pts) // 2]
        line(b, jagged(b, mid, (mid[0] + fx.uniform(-10, 10), mid[1] + fx.uniform(4, 10)), bends=3, spread=2), col, 2, 0.55)
        frame(b)
        frame(b)
    if not hit:
        b.burst((tx, ty + 8), BOLT, 10, speed=1.2)
        b.wait(6)
        return
    strike(b, att, tgt, BOLT_STAR, shake=8 if big else (4 if quick else 6), n=20 if big else 12, size=10 if big else 8)


def charge(b, att, tgt, hit, cols, big=False):
    """Sparks crackle all over it as it stores up charge."""
    fx = b.fx
    cx, cy = att.centre
    for i in range(22):
        for _ in range(2):
            a = fx.uniform(0, math.tau)
            r = fx.uniform(8, 14)
            p0 = (cx + math.cos(a) * r, cy + math.sin(a) * r * 0.8)
            line(b, jagged(b, p0, (p0[0] + fx.uniform(-6, 6), p0[1] + fx.uniform(-6, 6)), bends=3, spread=2),
                 fx.choice(BOLT), 2, 0.6)
            b.parts.append(P(p0[0], p0[1], fx.uniform(-0.4, 0.4), fx.uniform(-0.4, 0.4), 6, 1.0, fx.choice(BOLT)))
        if i == 14:
            att.flash = 6
        frame(b)


def dazzle(b, att, tgt, hit, cols, big=False):
    """A blinding burst of light, right in the target's eyes."""
    fx = b.fx
    tx, ty = tgt.centre
    b.wait(4)
    for k in range(10):
        a = k * math.tau / 10
        line(b, [(tx + math.cos(a) * 3, ty + math.sin(a) * 3), (tx + math.cos(a) * 16, ty + math.sin(a) * 12)], (255, 255, 240), 10)
    tgt.flash = 14
    b.burst((tx, ty), WHITE + BOLT[:2], 30, speed=2.0)
    b.wait(14)


# =====================================================================
# Plain moves anyone might know
# =====================================================================
def shove(b, att, tgt, hit, cols, big=False):
    """A shove with its whole body: the target is knocked back a step."""
    fx = b.fx
    reach = toward(att, 14, 9)
    lunge(b, att, reach, 5)
    if hit:
        tgt.flash, b.shake = 10, 6
        b.land(tgt)
        fx_, fy = tgt.foot
        for d in (3, 4, 3, 2, 1, 0):
            tgt.dx = -tgt.dir * d * -1 if False else tgt.dir * -d * -1 * -1
            for _ in range(2):
                b.parts.append(P(fx_ + fx.uniform(-8, 8), fy, fx.uniform(-0.6, 0.6), fx.uniform(-0.8, -0.2), 10, 1.0,
                                 fx.choice(MUD + SAND)))
            frame(b)
        tgt.dx = 0
    retreat(b, att, reach)
    b.wait(6)


def jab(b, att, tgt, hit, cols, big=False):
    """Three quick jabs of the beak."""
    fx = b.fx
    reach = toward(att, 12, 8)
    for k in range(3):
        lunge(b, att, reach, 2)
        if hit:
            tx, ty = tgt.centre
            sx = tx + fx.uniform(-4, 4)
            sy = ty + fx.uniform(-4, 4)
            for a in range(4):
                ang = a * math.pi / 2
                line(b, [(sx, sy), (sx + math.cos(ang) * 4, sy + math.sin(ang) * 4)], (255, 255, 255), 4, 0.7)
            tgt.flash = 4
        retreat(b, att, reach, 2)
    if hit:
        tgt.flash, b.shake = 8, 4
        b.land(tgt)
    b.wait(6)


def slam(b, att, tgt, hit, cols, big=False):
    """It leaps up and comes crashing down on the target."""
    fx = b.fx
    reach = (-24, 18) if att.far else (28, -14)
    hop = -10
    for i in range(10):
        t = (i + 1) / 10
        att.dx = reach[0] * t
        att.dy = reach[1] * t + hop * math.sin(t * math.pi)
        frame(b)
    if hit:
        fx_, fy = tgt.foot
        tgt.flash, b.shake = 14, 11
        b.land(tgt)
        for k in range(16):
            a = k * math.tau / 16
            b.parts.append(P(fx_ + math.cos(a) * 4, fy, math.cos(a) * 1.6, -0.3, 12, 1.0, fx.choice(MUD + SAND)))
        b.burst(tgt.centre, WHITE, 18, speed=2.0)
    b.wait(4)
    retreat(b, att, reach, 6)
    b.wait(6)


def nap(b, att, tgt, hit, cols, big=False):
    """It curls up for a quick nap: Zs float up, and it feels better."""
    fx = b.fx
    cx, cy = att.centre
    for k in range(3):
        b.texts.append([cx + 6 + k * 4, cy - 8 - k * 2, "Z", (230, 236, 255), 30 - k * 6, -0.35])
        b.wait(6)
    b.anim_rise(att, HEAL, frames=16)


# =====================================================================
# Hybrids' moves (both natures at once)
# =====================================================================
def twin(b, att, tgt, hit, cols, big=False):
    """Two streams of its two natures, twisting around each other."""
    fx = b.fx
    mon = att.mon
    other = [f for f in getattr(mon, "forms", []) if f != mon.element]
    from .battle import sparks
    c2 = sparks(other[0]) if other else cols
    sx, sy = att.mouth
    tx, ty = tgt.centre

    def spray(i):
        for k, cs in enumerate((cols, c2)):
            life = 12
            ph = i * 0.8 + k * math.pi
            b.parts.append(P(sx, sy + math.sin(ph) * 3, (tx - sx) / life, (ty - sy) / life + math.cos(ph) * 0.35,
                             life, fx.choice([1.0, 1.3]), fx.choice(cs)))
    b.wait(16, spray)
    b.wait(6)
    if not hit:
        miss_puff(b, tgt, cols + c2)
        return
    impact(b, tgt, cols + c2, 32, shake=8, speed=2.2)


def pulse(b, att, tgt, hit, cols, big=False):
    """Rings of its two natures pulse out from it."""
    fx = b.fx
    mon = att.mon
    other = [f for f in getattr(mon, "forms", []) if f != mon.element]
    from .battle import sparks
    c2 = sparks(other[0]) if other else cols
    cx, cy = att.centre
    for ring in range(3):
        cs = cols if ring % 2 == 0 else c2
        for k in range(16):
            a = k * math.tau / 16
            b.parts.append(P(cx, cy, math.cos(a) * 1.2, math.sin(a) * 1.0, 14, 1.0, fx.choice(cs)))
        b.wait(6)
    att.flash = 6
    b.wait(10)


def veil(b, att, tgt, hit, cols, big=False):
    """A shimmering veil of its two natures drifts over the target."""
    mon = att.mon
    other = [f for f in getattr(mon, "forms", []) if f != mon.element]
    from .battle import sparks
    b.anim_cloud(att, tgt, cols + (sparks(other[0]) if other else []))


# =====================================================================
# Which move looks like what
# =====================================================================
FX = {
    "tidal_burst": (wave_crash, {}),
    "splash_fin": (slap, {}),
    "bubble_guard": (bubble, {}),
    "rest": (nap, {}),
    "flame_dash": (dash, {"kind": "flame"}),
    "ember_claw": (claw, {}),
    "kindle": (kindle, {}),
    "smokescreen": (soot, {}),
    "vine_lash": (lash, {}),
    "headbutt": (shove, {}),
    "take_root": (roots, {}),
    "thorn_guard": (thorns, {}),
    "gale_force": (gust, {"big": True}),
    "peck": (jab, {}),
    "tailwind": (updraft, {}),
    "dust_devil": (dust_devil, {}),
    "mudslide": (mudslide, {}),
    "dig_claw": (dig, {}),
    "harden": (stone, {}),
    "mud_shot": (fling, {}),
    "fork_bolt": (bolt, {}),
    "ram": (dash, {"kind": "dust"}),
    "charge_up": (charge, {}),
    "flash": (dazzle, {}),
    "twin_surge": (twin, {}),
    "rend": (claw, {"big": True}),
    "resonate": (pulse, {}),
    "veil": (veil, {}),
    "quick_wave": (jet, {}),
    "heavy_wave": (wave_crash, {"big": True}),
    "quick_flame": (flicker, {}),
    "heavy_flame": (eruption, {}),
    "quick_root": (volley, {"kind": "seed"}),
    "heavy_root": (fall, {"kind": "log"}),
    "quick_breeze": (gust, {}),
    "heavy_breeze": (cyclone, {}),
    "quick_soil": (volley, {"kind": "sand"}),
    "heavy_soil": (fall, {"kind": "rocks"}),
    "quick_lightning": (bolt, {"quick": True}),
    "heavy_lightning": (bolt, {"big": True}),
    "dart": (dart, {}),
    "slam": (slam, {}),
}

# claws that glow
GLOW = {"ember_claw": EMBER}


def play(b, move, att, tgt, hit, cols, crit=False):
    """Show a move. False if it has no effect of its own (the old generic one is used)."""
    entry = FX.get(move.key)
    if not entry:
        return False
    fn, kw = entry
    kw = dict(kw)
    big = kw.pop("big", False) or crit
    cols = GLOW.get(move.key, cols)
    fn(b, att, tgt, hit, cols, big=big, **kw)
    return True
