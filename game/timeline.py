"""Going back to a save: every save of the journey on a timeline, the latest on the left.

The page shows the place the save was made and your party as it was then, with
the timeline along the bottom: one dot for each save, coloured by where it was
made, bigger for the moments that matter (arriving somewhere new, a Master
joining, a Citadel floor). A small backwards arrow marks where you once went
back and played on from an older save.
"""
from . import rules as R
from . import state as S
from .art import backdrops, creatures, trainers
from .choose import CARD, INK, LEFT, LINE, RIGHT, colour
from .engine.canvas import darker, draw_mini, lighter, mini_width, mix
from .engine.ui import DIM, GOLD, GREY, WHITE

CITADEL = (176, 132, 228)
BIG = ("begin", "arrive", "joined", "floor")      # the moments that get a bigger dot
STRIP = 53                                         # where the timeline runs, along the bottom
GAP = 4                                            # from one dot to the next
GOLD_MARK = (255, 206, 90)                         # what marks the latest save


# =====================================================================
# What a save says about itself
# =====================================================================
def place(d):
    """Where a save was made, as ("land", stage) or ("floor", floor)."""
    return ("floor", d["floor"]) if d["stage"] >= 6 else ("land", d["stage"])


def place_element(d):
    """The nature of the land a save was made in (None in the Citadel)."""
    if d["stage"] >= 6:
        return None
    return d["hero"] if d["stage"] == 0 else R.land_order(d["hero"])[d["stage"] - 1]


def place_colour(d):
    el = place_element(d)
    return colour(el) if el else CITADEL


def place_name(d, short=False):
    if d["stage"] >= 6:
        if d["floor"] >= 5:
            return "CITADEL ROOF" if short else "THE CITADEL ROOF"
        return ("CITADEL FLOOR %d" if short else "THE CITADEL, FLOOR %d") % (d["floor"] + 1)
    return R.HEROES[place_element(d)]["land"].upper()


def happened(save):
    """What happened when the save was made, in a few words."""
    what, d = save["what"], save["state"]
    kind, _, el = what.partition(":")
    if kind == "begin":
        return "Your journey begins"
    if kind == "arrive":
        return "Arrived in %s" % R.HEROES[place_element(d)]["land"]
    if kind == "inn":
        return "Rested at the inn"
    if kind == "camp":
        return "Made camp"
    if kind == "joined":
        return "%s joined you" % R.HEROES[el]["name"]
    if kind == "master":
        return "Reached the stairs on floor %d" % (d["floor"] + 1)
    if kind == "floor":
        return ("Entered the Citadel", "Climbed to floor 2", "Climbed to floor 3", "Climbed to floor 4",
                "Climbed to floor 5", "Reached the roof")[min(5, d["floor"])]
    return "Saved here"


def saved_at(save, now=None):
    """When a save was made, in words: "Saved today, 4:10 pm", "Saved Saturday, 9:05 am",
    "Saved 3 Nov, 6:30 pm". Empty for saves made before the game kept the time."""
    import datetime
    when = save.get("when")
    if not when:
        return ""
    then = datetime.datetime.fromtimestamp(when)
    today = (now or datetime.datetime.now()).date()
    days = (today - then.date()).days
    clock = "%d:%02d %s" % ((then.hour % 12) or 12, then.minute, "am" if then.hour < 12 else "pm")
    if days <= 0:
        day = "today"
    elif days == 1:
        day = "yesterday"
    elif days < 7:
        day = then.strftime("%A")
    else:
        day = "%d %s" % (then.day, then.strftime("%b"))
    return "Saved %s, %s" % (day, clock)


def company(d):
    names = [R.HEROES[p["element"]]["name"] for p in d["party"][1:]]
    best = max(m["level"] for p in d["party"] for m in p["team"])
    if not names:
        who = "Alone"
    elif len(names) == 1:
        who = "With " + names[0]
    else:
        who = "With " + ", ".join(names[:-1]) + " and " + names[-1]
    return "%s.  Best creature level %d.  %d coins." % (who, best, d["coins"])


# =====================================================================
# The picture
# =====================================================================
_grounds = {}


def _ground(d, S):
    kind = "rooftop" if d["stage"] >= 6 and d["floor"] >= 5 else ("hall" if d["stage"] >= 6 else place_element(d))
    key = (kind, S)
    if key not in _grounds:
        cv = backdrops.backdrop(kind, S, platforms=False).copy()
        for row in cv.px:
            for x, c in enumerate(row):
                if c is not None:
                    row[x] = mix(c, INK, 0.55)
        cv.rect(0, 0, 99, 7, INK)
        _grounds[key] = cv
    return _grounds[key]


def _party(cv, st, S):
    """A row for each master: their name, and their creatures as they were (fainted ones in shadow)."""
    for i, m in enumerate(st.party):
        y = 10 + i * 7
        col = colour(m.element)
        cv.rect(LEFT, y, RIGHT, y + 5, CARD)
        cv.rect(LEFT, y, LEFT, y + 5, col)
        draw_mini(cv, LEFT + 2, y + 1, m.name.upper(), lighter(col, 0.3))
        for j, mon in enumerate(m.team):
            spr = creatures.frames(mon.sid, "normal", None, S, 5)[0]
            if spr.w > 6 * S:                       # a broad one: smaller, so it keeps to its place
                spr = creatures.frames(mon.sid, "normal", None, S, max(3, int(5 * 6 * S / spr.w)))[0]
            spr = spr.flipped()
            if not mon.alive:
                spr = spr.silhouette((70, 62, 80))
            x = RIGHT - 3 - (len(m.team) - 1 - j) * 6.5
            spr.blit(cv, int(x * S) - spr.w // 2 + spr.anchor[0], int((y + 5) * S))


def _layout(saves):
    """Where each dot (and each going-back arrow) sits along the strip, before scrolling:
    the latest save on the left, going back in time to the right."""
    xs, arrows, x = [0] * len(saves), [], 0
    for i in reversed(range(len(saves))):
        xs[i] = x
        x += GAP
        if saves[i]["back"] is not None:            # made after going back: the arrow sits just past it
            arrows.append(x)
            x += GAP
    return xs, arrows


def _strip(cv, saves, sel, current=None):
    cv.rect(0, STRIP, 99, 59, INK)
    cv.rect(0, STRIP, 99, STRIP, (44, 36, 56))
    xs, arrows = _layout(saves)
    lo, hi = 4, 95                                  # room for the "more this way" marks at the ends
    first, last = xs[-1], xs[0]                     # where the latest save sits, and the oldest
    shift = 50 - xs[sel]
    if last - first <= hi - lo:                     # all of it fits: no scrolling, the latest at the left
        shift = lo - first
    else:
        shift = max(hi - last, min(lo - first, shift))
    y = STRIP + 3
    for ax in arrows:                               # where you went back: a little ">", pointing back in time
        x = ax + shift - 1
        if lo <= x <= hi:
            cv.set(x, y - 1, (255, 170, 90))
            cv.set(x + 1, y, (255, 170, 90))
            cv.set(x, y + 1, (255, 170, 90))
    for i, s in enumerate(saves):
        x = xs[i] + shift
        if not lo <= x <= hi:
            continue
        col = place_colour(s["state"])
        latest = i == len(saves) - 1
        if s["what"].partition(":")[0] in BIG or i == sel or latest:
            cv.rect(x - 1, y - 1, x + 1, y + 1, col)
        else:
            cv.rect(x, y - 1, x, y, darker(col, 0.85))
        if i == sel or latest:                      # white for the one you're on, gold for the latest
            ring = (244, 242, 250) if i == sel else GOLD_MARK
            cv.rect(x - 2, y - 2, x + 2, y - 2, ring)
            cv.rect(x - 2, y + 2, x + 2, y + 2, ring)
            cv.rect(x - 2, y - 2, x - 2, y + 2, ring)
            cv.rect(x + 2, y - 2, x + 2, y + 2, ring)
    grey = (150, 140, 170)
    if first + shift < lo:                          # more to the left, where the latest is: in gold
        cv.set(1, y, GOLD_MARK); cv.set(2, y - 1, GOLD_MARK); cv.set(2, y + 1, GOLD_MARK)
    if last + shift > hi:                           # and older ones off to the right
        cv.set(98, y, grey); cv.set(97, y - 1, grey); cv.set(97, y + 1, grey)


def picture(saves, sel, S, states, current=None):
    d = saves[sel]["state"]
    cv = _ground(d, S).copy()
    cv.rect(0, 8, 99, 8, darker(place_colour(d), 0.5))
    draw_mini(cv, 2, 1, place_name(d, short=True), lighter(place_colour(d), 0.25))
    if sel == len(saves) - 1:                       # and a gold tag in the banner, when you're looking at it
        w = mini_width("LATEST")
        cv.rect(97 - w - 2, 0, 99, 7, GOLD_MARK)
        draw_mini(cv, 97 - w, 1, "LATEST", INK)
    trainers.sprite(R.HEROES[d["hero"]]["look"], S).blit(cv, int(16 * S), int(64 * S))
    _party(cv, states(sel), S)
    _strip(cv, saves, sel, current)
    return cv


# =====================================================================
# The page
# =====================================================================
def number(saves, i):
    """Saves are numbered from the latest: it is 1, the one before it 2, and so on."""
    return len(saves) - i


def _first_line(head, num, n, blink):
    count = "%d of %d" % (num, n)
    for hint in ("Left / Right: one save   Up / Down: one place   Esc: back",
                 "Left / Right: a save   Up / Down: a place", "Up / Down: a place", ""):
        if 2 + len(head) + 5 + len(count) + 2 + 4 + len(hint) <= LINE:
            break
    return [(GREY, "  " + head), (GOLD, "   ◀ " if blink else "     "), (WHITE, count),
            (GOLD, " ▶" if blink else "  "), (DIM, "    " + hint)]


def _note(journal, i):
    saves = journal.saves
    bits = []
    ago = len(saves) - 1 - i
    if not ago:
        bits.append("Your latest save.")
    if i == journal.current and ago:
        bits.append("You went back to it, and haven't saved since.")
    if saves[i]["back"] is not None:
        bits.append("Made after going back to save %d." % number(saves, saves[i]["back"]))
    if i + 1 < len(saves) and saves[i + 1]["back"] is not None:
        bits.append("After this one, you went back to save %d." % number(saves, saves[i + 1]["back"]))
    return "  ".join(bits)


def jump(saves, sel, step):
    """Up / Down: to the previous or next place, landing on the last save made in that stretch."""
    here = place(saves[sel]["state"])
    i = sel
    while 0 <= i + step < len(saves) and place(saves[i]["state"]) == here:
        i += step
    if place(saves[i]["state"]) == here:            # nowhere else that way
        return sel
    if step > 0:                                    # forward: to the end of that stretch
        there = place(saves[i]["state"])
        while i + 1 < len(saves) and place(saves[i + 1]["state"]) == there:
            i += 1
    return i


def choose(ui, journal, head, start=None, tag=None):
    """Pick a save to go back to. Returns its number, or None (Esc)."""
    saves = journal.saves
    pictures, states = {}, {}

    def state(i):
        if i not in states:
            states[i] = S.State.from_dict(saves[i]["state"])
        return states[i]

    n = len(saves)

    def at(i):                                      # a save's place on the page (the latest first), and back
        return n - 1 - i

    def draw(pos):
        i = at(pos)
        if i not in pictures:
            pictures[i] = picture(saves, i, ui.S, state, journal.current)
        return pictures[i]

    def rows(pos, blink, note):
        i = at(pos)
        d = saves[i]["state"]
        return [_first_line(head, number(saves, i), n, blink),
                [(place_colour(d), "  " + place_name(d)), (WHITE, "    " + happened(saves[i])),
                 (GREY, ("    " + saved_at(saves[i])) if saved_at(saves[i]) else "")],
                [(GREY, "  " + company(d))],
                [(GOLD if i == n - 1 else DIM, "  " + _note(journal, i))]]

    if start is None:
        start = max(0, journal.current - 1) if journal.current is not None else n - 1
    if tag:
        tag = tag + (at,)                           # (test robots think in saves too)
    pos = ui.pager(draw, rows, n, start=at(start), cancel=True, tag=tag,
                   jump=lambda pos, step: at(jump(saves, at(pos), step)))
    return None if pos is None else at(pos)
