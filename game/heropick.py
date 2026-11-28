"""Choosing whose story it is, and which creature they set out with.

Each hero stands beside a creature of their own nature. Left / Right flips
through the six heroes; Up / Down picks which of their nature's three creatures
goes with them (it opens on the usual one). Enter chooses both.
"""
import math

from . import rules as R
from .art import backdrops, creatures, trainers
from .engine.canvas import darker, draw_mini, lighter, mini_width
from .engine.ui import DIM, GOLD, GREY, WHITE

INK = (14, 10, 22)
LINE = 96                       # characters that fit on one line of the text box
ROLES = ("starter", "quick", "sturdy")


def colour(element):
    return tuple(R.ELEMENTS["colour"][element])


def options(el):
    """A nature's three creatures: the usual one first, then the quick one, then the sturdy one."""
    by_role = {R.SPECIES[s]["role"]: s for s in R.CREATURES["by_element"][el]}
    return [by_role[r] for r in ROLES]


def _plate(cv, cx, text, col):
    """A name plate in front of someone's feet."""
    w = mini_width(text)
    cv.rect(cx - w // 2 - 2, 53, cx - w // 2 + w + 1, 59, INK)
    draw_mini(cv, cx - w // 2, 54, text, lighter(col, 0.3))


def _creature(sid, S, height, widest, frame):
    """A creature's picture, at most `widest` across, facing left."""
    frames = creatures.frames(sid, "normal", None, S, height)
    if frames[0].w > widest * S:
        frames = creatures.frames(sid, "normal", None, S, max(8, int(height * widest * S / frames[0].w)))
    return frames[frame % len(frames)]


# =====================================================================
# The picture
# =====================================================================
def picture(el, pick, S, tick):
    """The hero and the creature chosen for them, side by side, with name plates,
    and beside the creature three marks: which of the three it is."""
    h = R.HEROES[el]
    sid = options(el)[pick]
    col = colour(el)
    cv = backdrops.backdrop(el, S, platforms=False).copy()
    # both at full size (any other size spoils a face); the plates stand in front of their feet
    for x, y in ((27, 57), (70, 52)):
        cv.ellipse(x, y, 12, 1.4, darker(cv.get(x, y + 1) or INK, 0.7))
    trainers.sprite(h["look"], S).blit(cv, int(27 * S), int(57 * S))
    spr = _creature(sid, S, 38, 40, tick // 5)
    bob = int(round(math.sin(tick / 9.0)))          # breathing, so it looks alive
    spr.blit(cv, int(70 * S) - spr.w // 2 + spr.anchor[0], int((52 + min(0, bob)) * S))
    _plate(cv, 27, h["name"].upper(), col)
    _plate(cv, 70, R.SPECIES[sid]["name"], col)
    # Up / Down: a little column of three, the chosen one lit, with arrows above and below
    x, white = 95, (240, 236, 248)
    cv.rect(x - 5, 28, x + 1, 50, INK)              # on a dark strip, so it shows on any land
    cv.rect(x - 2, 30, x - 2, 30, white)
    cv.rect(x - 3, 31, x - 1, 31, white)
    for i in range(3):
        y = 35 + i * 4
        if i == pick:
            cv.rect(x - 3, y - 1, x - 1, y + 1, lighter(col, 0.35))
        else:
            cv.rect(x - 2, y, x - 2, y, darker(col, 0.55))
    cv.rect(x - 3, 47, x - 1, 47, white)
    cv.rect(x - 2, 48, x - 2, 48, white)
    return cv


# =====================================================================
# The words under it
# =====================================================================
def _first(head, sel, blink):
    count = "%d of 6" % (sel + 1)
    for hint in ("Left / Right: hero   Up / Down: creature   Enter: choose",
                 "Up / Down: creature   Enter: choose", "Enter: choose", ""):
        if 2 + len(head) + 5 + len(count) + 2 + 4 + len(hint) <= LINE:
            break
    return [(GREY, "  " + head), (GOLD, "   ◀ " if blink else "     "), (WHITE, count),
            (GOLD, " ▶" if blink else "  "), (DIM, "    " + hint)]


def rows(el, sel, pick, blink, head):
    h = R.HEROES[el]
    sid = options(el)[pick]
    col = colour(el)
    who = ""
    for text in ("%s of %s.  %s" % (h["title"], h["land"], h["about"]), "%s.  %s" % (h["title"], h["about"]),
                 "%s of %s." % (h["title"], h["land"])):
        if 2 + len(h["name"]) + 2 + len(text) <= LINE:
            who = text
            break
    mon = R.Mon(sid, R.TUNING["start_level"])
    moves = " and ".join("%s (%s)" % (mv.name.title(), R.el_name(mon.move_element(mv)) if mon.move_element(mv) else "Plain")
                         for mv in mon.moves)
    others = [R.SPECIES[o]["name"].title() for o in options(el) if o != sid]
    good = R.ORDER[(R.ORDER.index(el) + 1) % 6]
    bad = R.beater_of(el)
    return [_first(head, sel, blink),
            [(col, "  " + h["name"].upper()), (WHITE, ", " + who)],
            [(col, "  " + R.SPECIES[sid]["name"]), (GREY, "   " + R.SPECIES[sid]["about"])],
            [(GREY, "  Starts with %s.   " % moves), (DIM, "Or %s, or %s." % tuple(others))],
            [(GREY, "  %s creatures are strong against " % R.el_name(el)), (colour(good), R.el_name(good)),
             (GREY, " and weak against "), (colour(bad), R.el_name(bad)), (GREY, ".")]]


# =====================================================================
# The page
# =====================================================================
def pick(ui, head):
    """Returns (hero element, creature species)."""
    order = R.ORDER
    sel = 0
    chosen = {el: 0 for el in order}                # each hero keeps the creature last looked at
    ui.take()
    while True:
        el = order[sel]
        blink = (ui.tick // 8) % 2 == 0
        ui.frame(picture(el, chosen[el], ui.S, ui.tick), rows(el, sel, chosen[el], blink, head))
        for k in ui.take():
            if k == "left":
                sel = (sel - 1) % 6
            elif k == "right":
                sel = (sel + 1) % 6
            elif k in ("up", "down"):
                chosen[el] = (chosen[el] + (1 if k == "down" else -1)) % 3
            elif k == "enter":
                return el, options(el)[chosen[el]]
