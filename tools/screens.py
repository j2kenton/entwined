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

# 4. inside the Citadel: the Gale Hall, Soren walking it. A pillar calms the near gust, vines to hold in
# the far one; a lookout watches from the wall, its sight in red
from game import floors as F
L = F.Layout("breeze")
team = R.make_team("breeze", 16, 5, "shadow")
sc = F.Scene(ui, L, R.HEROES["breeze"]["look"], R.HEROES["breeze"]["nemesis"]["look"],
             [F.Loose(sp, m) for sp, m in zip(L.creature_spots, team[1:])], L.wisp_paths[:1], L.name.upper())
sc.rows = lambda: []
sc.banner = 0
sc.pz = sc.pz._replace(pillar=(18, 11), vine=(14, 10))
sc.pos = sc.from_pos = (14, 11)
for _ in range(30):
    ui.tick += 1
    sc.tick_world()
sc.loose[0].pos = (11, 9)
sc.draw().save_png(OUT + "citadel.png", scale=3)
# 5. choosing who fights, and with which creature
from game import choose
st4 = M.preview_state("flame", "4")
foe = R.Mon("gustwing", 11)
st4.party[0].team[1].hp = 20
st4.party[0].team[2].hp = 0
choose.master_picture(st4.party, 0, foe, True, 2).save_png(OUT + "choose_master.png", scale=3)
choose.creature_picture(st4.party[0].team, 1, foe, True, st4.party[0], 2).save_png(OUT + "choose_creature.png", scale=3)
# 6. going back to a save
from game import timeline
tj = S.Journal()
def at_(where, coins):
    s_ = M.preview_state("root", where); s_.coins = coins; return s_
tj.put(at_("home", 20), "begin"); tj.put(at_("home", 26), "inn")
tj.put(at_("1", 40), "arrive"); tj.put(at_("1", 44), "inn"); tj.put(at_("1", 52), "inn")
s_ = at_("2", 90); tj.put(s_, "arrive"); s_.coins = 95; tj.put(s_, "joined:" + s_.party[-1].element)
tj.put(at_("3", 120), "arrive"); tj.put(at_("3", 130), "inn")
s_ = M.preview_state("root", "citadel"); tj.put(s_, "floor"); s_.floor = 1; tj.put(s_, "floor")
tj.go_back(7)
tj.put(at_("3", 150), "inn"); tj.put(at_("3", 160), "inn")
timeline.picture(tj.saves, 10, 2, lambda i: S.State.from_dict(tj.saves[i]["state"]), tj.current).save_png(OUT + "timeline.png", scale=3)
# 7. the news: at dusk, a messenger has run all the way from the Citadel to Marisol's home town
from game import cutscene
gw = Game(ui, rng=random.Random(4))
gw.setup(S.State("wave"))
home = W.Land("wave", R.ORDER.index("wave") * 100 + 13, home=True)
hw = W.World(ui, home, gw.hero_data["look"], home.start)
hw.banner, hw.light = 0, W.DUSK
cut = cutscene.Cut(ui, {"messenger": gw.messenger_look()}, world=hw)
cut.paths["messenger"] = gw.way_in(hw)
cut.arrive("messenger")
cut.draw().save_png(OUT + "news.png", scale=3)
print("pictures saved to", OUT, os.listdir(OUT))
