"""The robot climbs the whole Citadel, from its foot to THE END, for one or more heroes.

    python tools/climb.py                 # every hero
    python tools/climb.py wave flame      # just these (nature or hero name)

Much quicker than a full journey (tools/playtest.py): it starts with a trained party at the
Citadel, so it tests the floors, the Masters, the roof, the wedding and the ending in under a
minute a hero.
"""
import os
import random
import sys
import tempfile
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import playtest as P                              # noqa: E402
from game import floors as FL                     # noqa: E402
from game import rules as R                       # noqa: E402
from game import state as S                       # noqa: E402
from game.engine.display import Display           # noqa: E402
from game.story import Game                       # noqa: E402
import game.__main__ as M                         # noqa: E402


def climb(hero, seed):
    seen = Counter()
    run = FL.Scene.run

    def spy(self):
        ev = run(self)
        seen[(self.L.element, ev[0])] += 1
        return ev
    FL.Scene.run = spy
    try:
        robot = P.Robot(seed, 6_000_000)
        ui = P.RobotUI(Display("null", None, scale=2), robot, headless=True)
        g = Game(ui, rng=random.Random(seed), save_dir=tempfile.gettempdir())
        robot.game = g
        g.pilot = P.make_pilot(g, robot)
        t = time.time()
        g.play_journey(S.Journal(), M.preview_state(hero, "citadel"))
    finally:
        FL.Scene.run = run
    floors = sorted({el for el, _ in seen})
    print("%-9s climbed the Citadel and saw the ending in %.0fs, %d losses; floors walked: %s"
          % (R.HEROES[hero]["name"], time.time() - t, g.st.losses, ", ".join(floors)), flush=True)


if __name__ == "__main__":
    heroes = [M.find_hero(a) for a in sys.argv[1:]] or list(R.ORDER)
    for i, h in enumerate(heroes):
        climb(h, i + 1)
