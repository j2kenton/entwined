"""Pictures for the README, drawn by the game's own code (what its HD mode shows above the text box).

    python tools/screens.py      # rewrites the PNGs in screens/ (not the clip: that's tools/clip.py)
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from game import rules as R, state as S, world as W
from game.battle import Battle
from game.engine.display import Display
from game.engine.ui import UI
from game.story import Game, Stage
import game.__main__ as M

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "screens") + os.sep
os.makedirs(OUT, exist_ok=True)


class K:
    def poll(self):
        return []

    def close(self):
        pass


ui = UI(Display("null", None, scale=2), K(), headless=True)
g = Game(ui, rng=random.Random(4))
g.journal = S.Journal()
st = M.preview_state("flame", "3")
g.setup(st)


def side(b, which, mon, ratio=1.0):
    s = getattr(b, which)
    mon.hp = max(1, int(mon.max_hp * ratio))
    s.mon = mon
    b.set_look(s)
    s.on = True
    s.hp_shown = s.hp_target = mon.ratio


# 1. the title
Stage(ui, "title", title=("ENTWINED", 2, 20, (255, 214, 120))).draw().save_png(OUT + "title.png", scale=3)

# 2. walking a land
land = W.Land("breeze", 313)
world = W.World(ui, land, g.hero_data["look"], land.inn_door)
world.title = "SKYREACH SPIRES"
# stand at the edge of some long growth, with a few wild creatures about
best = max(land.habitat, key=lambda q: sum(1 for o in land.habitat if abs(o[0] - q[0]) <= 4 and abs(o[1] - q[1]) <= 3))
world.x, world.y = best
near = [o for o in land.habitat if o != best and abs(o[0] - best[0]) <= 4 and abs(o[1] - best[1]) <= 3]
random.Random(3).shuffle(near)
world.wild = [W.Wild(x, y, R.Mon(sid, 9)) for (x, y), sid in zip(near, ["gustwing", "driftpuff", "whirlet", "gustwing"])]
world.banner = 0
# your companions, following in a line behind you (as if you'd just walked in from the west)
world.followers = [R.HEROES[e]["look"] for e in ("wave", "soil")]
bx, by = best
world.trail = [(bx - 2, by), (bx - 1, by)] if land.tile(bx - 1, by) in W.WALKABLE else [(bx, by + 2), (bx, by + 1)]
world.facing = "right"
world.draw().save_png(OUT + "land.png", scale=3)

# 3. a wild creature, worn down
b = Battle(ui, "breeze", g.rng)
side(b, "enemy", R.Mon("gustwing", 11), 0.35)
side(b, "player", st.team[0], 0.8)
b.team, b.foes, b.wild, b.panels = st.team, [b.enemy.mon], True, True
b.draw().save_png(OUT + "battle.png", scale=3)


# 4. inside the Citadel: the Furnace, Kael halfway across a strip of burning floor a spray of water
# has just put out, a step from where one of the Master's loose creatures is looking
from game import floors as F
L = F.Layout("flame")
team = R.make_team("flame", 16, 5, "shadow")
sc = F.Scene(ui, L, R.HEROES["flame"]["look"], R.HEROES["flame"]["nemesis"]["look"],
             [F.Loose(sp, m) for sp, m in zip(L.creature_spots, team[1:])], L.wisp_paths[:1], L.name.upper())
sc.rows = lambda: []
sc.banner = 0
pos, pz = L.start, L.fresh()
for a in L.solve_from(pos, pz, 0):
    if a[0] == "go":
        path, pz = L.step(pz, pos, a[1])
        pos = path[-1]
        continue
    sc.pos = sc.from_pos = pos                  # the first power the floor needs: water, on the fire ahead
    sc.pz, sc.facing = pz, a[2]
    sc.use(a[1], a[2])
    break
dx, dy = F.DIRS[sc.facing]
sc.pos = sc.from_pos = (pos[0] + dx, pos[1] + dy)
for _ in range(6):
    ui.tick += 1
    sc.tick_world()
sc.draw().save_png(OUT + "citadel.png", scale=3)


# 5. two moves in motion, as looping GIFs (an effect is made to be seen moving: frozen, it's only
# loose dots): a Shellby's Breaker crashing over an Emberkit, a Stumpkin's Timber falling on a Gustwing
class Grab(UI):
    """The real UI, keeping a copy of every picture (and drawing every one, unlike headless)."""

    def __init__(self):
        UI.__init__(self, Display("null", None, scale=2), K(), headless=False)
        self.shots = []

    def frame(self, cv, rows):
        self.tick += 1
        self.shots.append(cv.copy() if cv is not None else None)
        self.poll()


def move_gif(mine, theirs, where, key, name):
    move = R.MOVES[key]
    seed = next(s for s in range(1, 50)                      # a seed where it hits
                if not R.use_move(R.Mon(mine, 14), R.Mon(theirs, 13), move, random.Random(s)).get("miss"))
    grab = Grab()
    b = Battle(grab, where, random.Random(3))
    p, e = R.Mon(mine, 14), R.Mon(theirs, 13)
    side(b, "player", p, 0.8)
    side(b, "enemy", e, 0.9)
    b.team, b.foes, b.panels = [p], [e], True
    for _ in range(24):                                      # a moment before it starts...
        grab.frame(b.draw(), [])
    b.act(R.use_move(p, e, move, random.Random(seed)))
    for _ in range(32):                                      # ...and after, while the bar settles
        grab.frame(b.draw(), [])
    gif.animate([cv.px for cv in grab.shots[::2] if cv is not None], OUT + name)    # 12.5 a second


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gif
move_gif("shellby", "emberkit", "flame", "heavy_wave", "fight_breaker.gif")
move_gif("stumpkin", "gustwing", "breeze", "heavy_root", "fight_timber.gif")

# 6. the story: Kael and Coral, who were to marry in the spring; and the Citadel, under the Rift
gk = Game(ui, rng=random.Random(4))
gk.setup(S.State("flame"))
couple = Stage(ui, "flame")
couple.show(*gk.figures(["hero", "sweetheart"]))
couple.draw().save_png(OUT + "story_couple.png", scale=3)
Stage(ui, "title").draw().save_png(OUT + "story_citadel.png", scale=3)

# 7. two lands, crossed by a bridge: a river of lava in Ember Peaks, open sky at Skyreach
def land_bridge(el, name):
    land = W.Land(el, R.ORDER.index(el) * 100 + 2 * 7 + 13)
    bridges = [(x, y) for y in range(W.MH) for x in range(W.MW) if land.tile(x, y) == "b"]
    x, y = bridges[len(bridges) // 2]
    hero = R.HEROES[R.ORDER[(R.ORDER.index(el) + 3) % 6]]
    w = W.World(ui, land, hero["look"], (x, y))
    w.banner, w.facing = 0, "right"
    w.followers = [R.HEROES[e]["look"] for e in R.ORDER if R.HEROES[e] is not hero][:2]
    w.trail = [(x - 2, y), (x - 1, y)]
    w.draw().save_png(OUT + name, scale=3)


land_bridge("flame", "land_lava.png")
land_bridge("breeze", "land_sky.png")


# 8. two more floors of the Citadel, at the moment a power is used: the Overgrowth's hedge of
# briars going up in flames, and vines laid over a live plate in the dark of the Dynamo
def floor_moment(el, name):
    L = F.Layout(el)
    team = R.make_team(el, 16, 5, "shadow")
    sc = F.Scene(ui, L, R.HEROES[el]["look"], R.HEROES[el]["nemesis"]["look"],
                 [F.Loose(sp, m) for sp, m in zip(L.creature_spots, team[3:])], L.wisp_paths[:2], L.name.upper())
    sc.rows = lambda: []
    sc.banner = 0
    pos, pz = L.start, L.fresh()
    for a in L.solve_from(pos, pz, 0):
        if a[0] == "go":
            path, pz = L.step(pz, pos, a[1])
            pos = path[-1]
            continue
        sc.pos = sc.from_pos = pos
        sc.pz, sc.path, sc.facing = pz, [], a[2]
        sc.ally_from = sc.ally_to = sc.beside(pos)
        sc.look_around()
        sc.use(a[1], a[2])
        break
    for _ in range(8):
        ui.tick += 1
        sc.tick_world()
        cv = sc.draw()
    cv.save_png(OUT + name, scale=3)


floor_moment("root", "citadel_briars.png")
floor_moment("lightning", "citadel_dark.png")
print("pictures saved to", OUT, os.listdir(OUT))
