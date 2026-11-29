"""The map (N, or "Map" in the pack): two pages, Left / Right between them, Esc to close.

  This land    the whole land shrunk to fit: you (blinking), the inn and market,
               the border gates, the Master's pass, the clearings of long growth
  Your journey the six lands around the Citadel, your road through them, the
               lands you've crossed, and where you are now
"""
import math

from . import rules as R
from .engine.canvas import Canvas, darker, draw_mini, lighter, mini_width, mix
from .engine.ui import DIM, GOLD, GREY, WHITE

INK = (14, 10, 22)
PAPER = (232, 214, 170)          # the journey map is drawn on old paper


def colour(el):
    return tuple(R.ELEMENTS["colour"][el])


# =====================================================================
# This land
# =====================================================================
def land_picture(world, th, S, tick, lord_beaten):
    land = world.land
    W_, H_ = 100, 60
    cv = Canvas(W_, H_, scale=S, fill=INK)
    g = land.grid
    mh, mw = len(g), len(g[0])
    cell = 3 if S >= 2 else 1                                 # real pixels to a tile
    ox = (cv.w - mw * cell) // 2
    oy = 9 * S + (cv.h - 9 * S - mh * cell) // 2

    def near_ground(x, y):
        return any(land.tile(x + dx, y + dy) not in "#" for dx in (-1, 0, 1) for dy in (-1, 0, 1))

    deep_lands = ("wave", "breeze", "flame")
    for y in range(mh):
        for x in range(mw):
            ch = g[y][x]
            if ch == "#":
                c = th["deep"] if (land.element in deep_lands and not near_ground(x, y)) else darker(th["leaf"], 0.85)
            elif ch == "?":
                c = darker(th["leaf"], 0.85) if not world.navigator else th["ground"]
            elif ch in "=GW":
                c = th["path"]
            elif ch == '"':
                c = th["habitat"]
            elif ch == "~":
                c = th["deep"] if land.element == "breeze" else th["water"]
            elif ch == "b":
                c = (176, 124, 76) if land.element != "flame" else (150, 146, 160)
            elif ch in "_S":
                c = th["floor"]
            elif ch == "I":
                c = th["roof"]
            elif ch == "M":
                c = (230, 70, 60)
            else:
                c = th["ground"]
            for py in range(cell):
                for px in range(cell):
                    cv.setp(ox + x * cell + px, oy + y * cell + py, c)

    def mark(tx, ty, col, size=1, ring=None):
        """A marker over a tile, `size` tiles each way (and a ring round it)."""
        x0, y0 = ox + (tx - size) * cell, oy + (ty - size) * cell
        x1, y1 = ox + (tx + size + 1) * cell - 1, oy + (ty + size + 1) * cell - 1
        if ring:
            for px in range(x0 - 1, x1 + 2):
                cv.setp(px, y0 - 1, ring)
                cv.setp(px, y1 + 1, ring)
            for py in range(y0 - 1, y1 + 2):
                cv.setp(x0 - 1, py, ring)
                cv.setp(x1 + 1, py, ring)
        for py in range(y0, y1 + 1):
            for px in range(x0, x1 + 1):
                cv.setp(px, py, col)

    size = 1 if S >= 2 else 1
    ix, iy = land.inn
    mark(ix, iy, th["roof"], 0, ring=(255, 255, 255))         # the inn
    mark(ix + 1, iy, th["roof"], 0, ring=(255, 255, 255))
    mx, my = land.market
    mark(mx, my, (230, 70, 60), 0, ring=(255, 255, 255))      # the market
    mark(mx + 1, my, (255, 255, 255), 0)
    for gx, gy in (land.gate, (0, land.start[1]) if not land.home else None) if not land.home else (land.gate,):
        mark(gx, gy, (255, 214, 120), 0, ring=INK)            # the border gates
    if not lord_beaten and not land.home:                     # the Master, at the pass: red, ringed in white
        lx, ly = land.lord_spot
        mark(lx, ly, (220, 40, 50), size, ring=(255, 255, 255))
    if (tick // 8) % 2 == 0:                                   # you, blinking
        mark(world.x, world.y, (255, 255, 255), size, ring=INK)
    draw_mini(cv, 2, 1, R.HEROES[land.element]["land"].upper(), lighter(colour(land.element), 0.3))
    return cv


def land_rows(world, st, blink):
    land = world.land
    name = R.HEROES[land.element]["land"]
    if land.home:
        goal = "Your home. The border into the next land is the gold mark to the east."
    elif not st.lord_beaten:
        goal = "The Master waits at the pass (the red mark). Past it, the gate to the next land."
    else:
        goal = "The Master is with you now. The gate to the next land is open, to the east."
    return [[(GREY, "  Map: "), (colour(land.element), name.upper()), (GOLD, "      ◀ ▶" if blink else "        "),
             (DIM, "   Left / Right: your journey   Esc: back to the road")],
            [(WHITE, "  You "), (GREY, "blink.  The inn has a white border, the market is red and white, gates are gold.")],
            [(GREY, "  " + goal)],
            [(GREY, "  The long growth, where wild creatures live, is the darker green." if land.element != "lightning"
              else "  The long growth, where wild creatures live, is the paler patches.")]]


# =====================================================================
# Your journey
# =====================================================================
# One road: home, then each land in the order you cross them, winding up the page to the Citadel at its
# end. (There's no way to the Citadel but through every land.)
STOPS = [(12, 50), (33, 50), (54, 50), (77, 47), (66, 30), (43, 28)]
CITADEL = (19, 23)


def journey_picture(st, S, tick):
    cv = Canvas(100, 60, scale=S, fill=PAPER)
    for y in range(60):                                       # a little age on the paper
        for x in range(100):
            if (x * 7 + y * 13) % 29 == 0:
                cv.set(x, y, darker(PAPER, 0.93))
    road = [st.hero] + list(st.order)
    citadel = CITADEL
    spots = {el: STOPS[i] for i, el in enumerate(road)}
    # the road, as a dotted line: done in ink, still to go in pale pencil
    stops = STOPS + [citadel]
    for k, (a, b) in enumerate(zip(stops, stops[1:])):
        done = k < st.reached
        n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])))
        for j in range(0, n, 2):
            t = j / max(1, n)
            cv.set(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, (90, 60, 40) if done else (190, 170, 130))
    # the Citadel, at the road's end
    cx, cy = citadel
    cv.rect(cx - 3, cy - 6, cx + 3, cy + 2, (150, 140, 170))
    cv.rect(cx - 1, cy - 9, cx + 1, cy - 6, (150, 140, 170))
    cv.rect(cx - 3, cy - 6, cx + 3, cy - 6, (190, 180, 210))
    cv.set(cx, cy - 10, (176, 132, 228))
    cv.rect(cx - 1, cy - 1, cx + 1, cy + 2, (80, 60, 100))
    # the lands
    joined = {m.element for m in st.party}
    for i, el in enumerate(road):
        x, y = spots[el]
        col = colour(el)
        crossed = i < st.stage or (i == st.stage and st.lord_beaten) or el == st.hero
        here = i == st.stage and st.stage < 6
        base = col if (crossed or here) else mix(col, PAPER, 0.6)
        cv.ellipse(x, y, 9, 6, darker(base, 0.7))
        cv.ellipse(x, y, 8, 5, base)
        cv.ellipse(x - 2, y - 2, 3, 1.5, lighter(base, 0.3))
        num = "H" if i == 0 else str(i)
        draw_mini(cv, x - mini_width(num) // 2, y - 2, num, INK if not crossed else (255, 255, 255))
        if el in joined and el != st.hero:                    # a companion came from here: a small star
            for dx, dy in ((0, -1), (-1, 0), (0, 0), (1, 0), (0, 1)):
                cv.set(x + 7 + dx, y - 5 + dy, (255, 214, 120))
        if here and (tick // 8) % 2 == 0:                     # you are here
            for a in range(16):
                ang = a * math.tau / 16
                cv.set(x + math.cos(ang) * 11, y + math.sin(ang) * 7.5, (255, 255, 255))
                cv.set(x + math.cos(ang) * 11.5, y + math.sin(ang) * 8, INK)
    if st.stage >= 6 and (tick // 8) % 2 == 0:
        for a in range(16):
            ang = a * math.tau / 16
            cv.set(cx + math.cos(ang) * 8, cy - 3 + math.sin(ang) * 8, INK)
    draw_mini(cv, 2, 1, "YOUR JOURNEY", (90, 60, 40))
    return cv


def journey_rows(st, blink):
    road = [st.hero] + list(st.order)
    names = [R.HEROES[el]["land"] for el in road]
    if st.stage >= 6:
        where = "the Citadel"
    else:
        where = names[st.stage] + (" (home)" if st.stage == 0 else ", land %d of 5" % st.stage)
    friends = [m.name for m in st.party if not m.is_hero]
    with_ = ("With " + ", ".join(friends) + ".") if friends else "Travelling alone."
    return [[(GREY, "  Map: "), (GOLD, "YOUR JOURNEY"), (GOLD, "      ◀ ▶" if blink else "        "),
             (DIM, "   Left / Right: this land   Esc: back to the road")],
            [(GREY, "  You are in "), (WHITE, where), (GREY, ".  " + with_)],
            [(GREY, "  " + ", ".join(("H " if i == 0 else "%d " % i) + n.split()[0] for i, n in enumerate(names))
              + ", then the Citadel.")],
            [(DIM, "  H is home. A gold star: a companion who joined you there. A white ring: where you are.")]]


# =====================================================================
# The page
# =====================================================================
def show(ui, world, st, theme):
    """Open the map. Returns when it's closed."""
    page = 0
    was = ui.cancel
    ui.cancel = -1                                            # Esc comes back here, to close the map
    ui.take()
    try:
        while True:
            blink = (ui.tick // 8) % 2 == 0
            if page == 0:
                ui.frame(land_picture(world, theme, ui.S, ui.tick, st.lord_beaten), land_rows(world, st, blink))
            else:
                ui.frame(journey_picture(st, ui.S, ui.tick), journey_rows(st, blink))
            for k in ui.take():
                if k in ("left", "right"):
                    page = 1 - page
                elif k in ("back", "map", "enter", "menu"):
                    return
    finally:
        ui.cancel = was
