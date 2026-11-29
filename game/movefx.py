"""What each move looks like in a fight: an effect of its own, matching what it does.

Every effect takes the battle `b`, the attacker's side `att`, the target's side
`tgt`, whether it hit, and the colours of its nature. They all work in either
direction (your creature at the bottom left, the opponent at the top right).
Attacks bring the blow down at the moment it lands: the target flashes, the
screen shakes, and the health bar starts to fall.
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
def wave_crash(b, att, tgt, hit, cols, big=False):
    """A wall of water rises beside the target and crashes over it."""
    fx = b.fx
    tx, ty = tgt.centre
    fx_, fy = tgt.foot
    side = -tgt.dir
    height = 30 if big else 22
    lunge(b, att, toward(att, 3, 2), 3)

    def rise(i):
        h = min(1.0, (i + 1) / 10) * height
        for _ in range(12 if big else 9):
            x = tx + side * fx.uniform(11, 19)
            y = fy - fx.uniform(0, h)
            b.parts.append(P(x, y, -side * fx.uniform(0.05, 0.25), -0.15, 10, fx.choice([1.4, 1.8]), fx.choice(WATER)))
    b.wait(12, rise)

    def crash(i):
        for _ in range(12 if big else 9):
            x = tx + side * (16 - i * 2) + fx.uniform(-2, 2)
            y = fy - height + i * 2.5 + fx.uniform(-3, 3)
            b.parts.append(P(x, y, -side * fx.uniform(0.8, 1.6), fx.uniform(0.6, 1.4), 10, fx.choice([1.0, 1.4, 1.8]),
                             fx.choice(WATER), g=0.15))
    retreat(b, att, toward(att, 3, 2), 3)
    b.wait(8, crash)
    if not hit:
        miss_puff(b, tgt, WATER)
        return
    impact(b, tgt, WATER, 40 if big else 28, shake=9 if big else 7, speed=2.2, g=0.15)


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
def dash(b, att, tgt, hit, cols, big=False):
    """A charge across the field, leaving a trail (flame, or just dust)."""
    b.anim_dash(att, tgt, hit, cols)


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


def eruption(b, att, tgt, hit, cols, big=False):
    """The ground cracks and glows under the target, then magma bursts up through it."""
    fx = b.fx
    fx_, fy = tgt.foot
    for k in range(8):
        x = fx_ + fx.uniform(-12, 12)
        line(b, [(x, fy - 1), (x + fx.uniform(-3, 3), fy + 1)], (255, 170, 60), 22, 0.7)
    b.wait(12)
    if not hit:
        for _ in range(12):
            b.parts.append(P(fx_ + tgt.dir * 18 + fx.uniform(-3, 3), fy, fx.uniform(-0.6, 0.6), fx.uniform(-2.4, -1.2),
                             14, 1.0, fx.choice(FIRE), g=0.18))
        b.wait(10)
        return

    def blow(i):
        for _ in range(8):
            b.parts.append(P(fx_ + fx.uniform(-6, 6), fy, fx.uniform(-1.0, 1.0), fx.uniform(-3.4, -1.8),
                             int(fx.uniform(14, 22)), fx.choice([1.0, 1.4, 1.8]), fx.choice(FIRE + [(120, 40, 30)]), g=0.2))
    tgt.flash, b.shake = 14, 10
    b.land(tgt)
    b.wait(10, blow)
    b.wait(8)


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
    """A thorny vine whips out across the field and snaps against the target."""
    fx = b.fx
    sx, sy = att.mouth
    tx, ty = tgt.centre
    bow = -8 if att.far else -10
    pts = []
    for k in range(13):
        t = k / 12
        pts.append((sx + (tx - sx) * t, sy + (ty - sy) * t + bow * math.sin(t * math.pi)))
    for n in range(2, 14):
        seg = pts[:n]
        line(b, seg, VINE, 2, 0.6)
        for x, y in seg[1::3]:
            b.parts.append(P(x, y - 1, 0, 0, 2, 0.5, THORN))
        frame(b)
    if not hit:
        miss_puff(b, tgt, LEAF)
        return
    line(b, pts, VINE, 6, 0.6)
    impact(b, tgt, LEAF, 22, shake=6)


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
    """Something heavy drops from above onto the target: a felled log, or rocks."""
    fx = b.fx
    tx, ty = tgt.centre
    fx_, fy = tgt.foot
    land_y = ty if hit else fy - 2
    land_x = tx if hit else tx - tgt.dir * 18
    pieces = []
    if kind == "log":
        for k in range(-7, 8):
            pieces.append([land_x + k * 1.8, -6 - abs(k) * 0.15, WOOD[k % 3], 2.4])
        pieces.append([land_x - 7 * 1.8, -6, (220, 190, 140), 2.0])          # the cut ends
        pieces.append([land_x + 7 * 1.8, -6, (220, 190, 140), 2.0])
    else:
        for k in range(6):
            pieces.append([land_x + fx.uniform(-10, 10), -6 - k * 6, fx.choice(ROCK), fx.choice([2.4, 2.9, 3.4])])
    vy = 1.0
    for i in range(30):
        vy += 0.35
        done = True
        for p in pieces:
            if p[1] < land_y:
                p[1] = min(land_y, p[1] + vy)
                done = False
            b.parts.append(P(p[0], p[1], 0, 0, 1, p[3], p[2]))
        frame(b)
        if done:
            break
    if not hit:
        b.burst((land_x, fy), MUD + ROCK, 14, speed=1.2, g=0.1)
        b.shake = 4
        b.wait(8)
        return
    impact(b, tgt, (WOOD if kind == "log" else ROCK) + MUD, 30, shake=10, speed=2.0, g=0.15)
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
    """Streaks of wind sweep across the field and buffet the target."""
    fx = b.fx
    sx, sy = att.centre
    tx, ty = tgt.centre
    n = 14 if big else 10
    for i in range(n):
        for _ in range(2):
            t = fx.uniform(0, 1)
            y = sy + (ty - sy) * t + fx.uniform(-8, 8)
            x = sx + (tx - sx) * t
            ln = fx.uniform(6, 12)
            slope = (ty - sy) / (tx - sx)
            line(b, [(x, y), (x - att.dir * ln, y - slope * att.dir * ln)], fx.choice(WIND), 5, 0.7)
        if i % 2 == 0:
            b.parts.append(P(sx, sy + fx.uniform(-6, 6), (tx - sx) / 10, (ty - sy) / 10, 10, 1.2, fx.choice(LEAF)))
        frame(b)
    if not hit:
        miss_puff(b, tgt, WIND)
        return
    for d in (2, 3, 2, 1, 0):
        tgt.dx = -tgt.dir * -d * (-1)                      # pushed back a little
        frame(b)
    tgt.dx = 0
    impact(b, tgt, WIND, 16 if big else 12, shake=4)


def cyclone(b, att, tgt, hit, cols, big=False):
    """A whirlwind spins up around the target and lifts everything with it."""
    fx = b.fx
    tx, ty = tgt.centre
    fx_, fy = tgt.foot
    cx = tx if hit else tx - tgt.dir * 18

    def spin(i):
        for k in range(8):
            a = i * 0.7 + k * math.tau / 8
            h = ((i + k * 1.5) % 12) / 12
            r = 15 * (1 - h * 0.5)
            b.parts.append(P(cx + math.cos(a) * r, fy - h * 32, 0, -0.6, 6, fx.choice([1.0, 1.4]),
                             fx.choice(WIND + SAND[:2] + LEAF[:1])))
    b.wait(26, spin)
    if not hit:
        return
    impact(b, tgt, WIND, 24, shake=9, speed=2.0)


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
    """A wave of mud rolls along the ground and slams into the target."""
    fx = b.fx
    (ax, ay), (bx, by) = att.foot, tgt.foot

    def roll(i):
        t = min(1.0, i / 16)
        x, y = ax + (bx - ax) * t, ay + (by - ay) * t
        for _ in range(6):
            b.parts.append(P(x + fx.uniform(-4, 4), y - fx.uniform(0, 4 + i * 0.4), fx.uniform(-0.3, 0.3), fx.uniform(-0.6, 0.2),
                             8, fx.choice([1.0, 1.4, 1.8]), fx.choice(MUD), g=0.08))
    b.wait(18, roll)
    if not hit:
        miss_puff(b, tgt, MUD)
        return
    impact(b, tgt, MUD, 30, shake=7, speed=2.0, g=0.15)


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
def bolt(b, att, tgt, hit, cols, big=False, quick=False):
    """A bolt of lightning: down from the sky (or, for a quick zap, straight across), forking as it strikes."""
    fx = b.fx
    tx, ty = tgt.centre
    if not hit:
        tx -= tgt.dir * 20
    if big:                                               # storm clouds gather first
        for i in range(14):
            for _ in range(3):
                b.parts.append(P(tx + fx.uniform(-16, 16), fx.uniform(-2, 4), fx.uniform(-0.2, 0.2), 0, 8,
                                 fx.choice([1.6, 2.2]), fx.choice([(60, 58, 80), (84, 80, 104)])))
            frame(b)
    start = att.mouth if quick else (tx + fx.uniform(-6, 6), -2)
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
    impact(b, tgt, BOLT, 34 if big else (12 if quick else 24), shake=10 if big else 6, speed=2.4)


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
    "flame_dash": (dash, {}),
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
    "ram": (dash, {}),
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
