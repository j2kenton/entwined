"""Check the Citadel's floors (the walkable maps in game/floormaps.py).

    python tools/floors.py                    # every floor: each room solvable? which powers can't it do
                                              # without? can it be crept through unseen by the lookouts?
    python tools/floors.py root               # one floor
    python tools/floors.py --play kael 3 wave # the robot plays the Flooded Halls as Kael's third floor
                                              # (wisps and loose creatures as on that floor), then meets the Master

Run the check after changing any floor's map: every room must be solvable, and each room should
need the powers it was designed around (alternative answers are fine, easier bypasses are not).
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

from game import rules as R                       # noqa: E402
from game.floors import FLOORS, Layout            # noqa: E402


def check(element, limit=150000):
    L = Layout(element)
    watch = [(tuple(c["at"]), 4) for c in L.creature_spots if c["kind"] == "look"]
    lookouts = {w[0] for w in watch}
    print(L.name)
    pos, pz = L.start, L.fresh()
    for i, plan, needs in L.check(limit=limit):
        if plan is None:
            print("   room %d: NOT SOLVABLE" % i)
            return False
        unseen = L.solve_from(pos, pz, i, others=lookouts, limit=4 * limit, watch=watch)
        uses = [a[1] for a in plan if a[0] == "use"]
        print("   room %d: %2d moves, uses %s; can't do without %s; unseen: %s"
              % (i, len(plan), ", ".join(uses) or "no powers", ", ".join(needs) or "-", "yes" if unseen else "NO"))
        for a in plan:
            if a[0] == "go":
                path, pz = L.step(pz, pos, a[1])
                pos = path[-1]
            else:
                pz, _ = L.use(pz, a[1], pos, a[2])
                pos = L.settle(pz, pos)[-1]
    return True


def play(hero, n, nature, seed=1):
    import playtest as P
    from game import floors as FL
    from game import state as S
    from game.engine.display import Display
    from game.story import Game, T
    import game.__main__ as M
    events = Counter()
    run = FL.Scene.run

    def spy(self):
        ev = run(self)
        events[ev[0]] += 1
        return ev
    FL.Scene.run = spy
    robot = P.Robot(seed, 3_000_000)
    ui = P.RobotUI(Display("null", None, scale=2), robot, headless=True)
    g = Game(ui, rng=random.Random(seed), save_dir=tempfile.gettempdir())
    robot.game = g
    g.pilot = P.make_pilot(g, robot)
    g.journal = S.Journal()
    g.setup(M.floor_state(M.find_hero(hero), str(n), nature))
    t = time.time()
    won = g.floor(n - 1, T["citadel"])
    print("%s as floor %d for %s: %s in %.1fs, %d frames, %s"
          % (nature, n, hero, "cleared" if won else "lost", time.time() - t, ui.tick, dict(events)))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--play":
        play(args[1], int(args[2]), args[3])
    else:
        ok = all([check(el) for el in (args or [e for e in R.ORDER if e in FLOORS])])
        print("every room can be finished" if ok else "SOMETHING CAN'T BE FINISHED")
        sys.exit(0 if ok else 1)
