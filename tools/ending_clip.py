"""Record everything after the final fight (the roof, the goodbye at the stairs, the wedding, THE END)
as an animated GIF, for reviewing the ending.

    python tools/ending_clip.py PATH.gif [hero]

It's all spoilers, so it is never written into the repository: give a path outside it.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import clip                                       # noqa: E402
from game import state as S                       # noqa: E402
from game.story import Game                       # noqa: E402
import game.__main__ as M                         # noqa: E402

if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    out = os.path.abspath(sys.argv[1])
    if os.path.commonpath([out, ROOT]) == ROOT:
        raise SystemExit("That's inside the repository. The ending is all spoilers: write it somewhere else.")
    hero = M.find_hero(sys.argv[2]) if len(sys.argv) > 2 else "flame"
    ui = clip.RecUI()
    g = Game(ui, rng=random.Random(3))
    g.journal = S.Journal()
    g.setup(M.preview_state(hero, "top"))
    g.trial = False
    g.outro()                                    # the roof, the stairs, the wedding
    ui.keys.after(110, "enter")                  # THE END, held a while
    g.end()
    for _ in range(20):
        ui.frames.append(ui.frames[-1])
    clip.encode(ui.frames, out)
