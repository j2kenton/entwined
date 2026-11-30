# Entwined

![Python 3](https://img.shields.io/badge/python-3-3776ab) ![No dependencies](https://img.shields.io/badge/dependencies-none-brightgreen) ![Plays offline](https://img.shields.io/badge/plays-offline-brightgreen) ![MIT licence](https://img.shields.io/badge/licence-MIT-blue) ![Windows, Mac, Linux](https://img.shields.io/badge/runs%20on-Windows%20%7C%20Mac%20%7C%20Linux-lightgrey) ![Plays in your terminal](https://img.shields.io/badge/plays%20in-your%20terminal-8a5cf6)

**Your wedding was set for the spring. Then six Masters seized the Citadel, with your sweetheart inside. Leading them: your oldest friend.**

A creature-battling adventure in the spirit of the classic handheld games, drawn in real pixels right in your terminal. Just Python, with no dependencies to install, and it plays entirely offline.

<p align="center">
  <img src="screens/battle.png" width="32%" alt="A wild Gustwing, worn down, facing your Emberkit among the spires">
  <img src="screens/land.png" width="32%" alt="Walking through long growth where wild creatures roam, two companions following behind">
  <img src="screens/citadel.png" width="32%" alt="Inside the Citadel: Kael crosses the Furnace on a strip of burning floor a spray of water has just put out, a step from where a dark creature is looking">
</p>

- **Six heroes, six journeys.** Each hero is bonded to one nature, and their road runs from the land they're strongest against to the one that beats them, so the journey is different for every hero.
- **Beat a land's Master, and they join you,** with their creatures, a talent, and an old friend of their own waiting in the Citadel.
- **Befriend wild creatures** by wearing them down and holding out a lure, and every move you see in a fight looks like what it does.
- **A Citadel with no rest and no way out.** Each floor is its Master's home ground, walked like a puzzle: gales, floods, fire, briars, falling floors, and the dark.
- **The six have done something everyone knows is impossible.** Climb to the top to find out how.
- **Ten minutes to try it:** pick *A quick taste* on the title screen.

<p align="center">
  <img src="screens/clip.gif" width="70%" alt="A clip of the game: Juno walks the shore of Tidewell with her companions into a wild Glidefin; her Rumblehoof calls down a Storm Crash, and Marisol lures it to her side. Then, in the Citadel's Furnace, a strip of burning floor is sprayed out and Kael crosses it under a dark creature's watch. It ends on the Citadel under the Rift">
</p>

## Play it in 30 seconds

You need **Python 3.10 or newer** ([download](https://www.python.org/downloads/)). There are no dependencies to install, and once it's downloaded it plays offline.

Download the zip from the [latest release](https://github.com/j2kenton/entwined/releases/latest) and unzip it, then open a terminal in the `entwined` folder. Or, with git:

```sh
git clone https://github.com/j2kenton/entwined.git
cd entwined
```

| System | Run |
|---|---|
| Windows, in PowerShell (what Windows Terminal opens by default) | `.\play` |
| Windows, in Command Prompt | `play` (or double-click `play.bat`) |
| Mac / Linux | `./play.sh` |

Further down, `play` means whichever of these you use: for example, `play --quiet` is `.\play --quiet` in PowerShell, or `./play.sh --quiet` on a Mac.

**For the pictures above, use a terminal that can draw real pixels:** Windows Terminal 1.22 or newer, iTerm2 or WezTerm on a Mac, WezTerm, foot or Konsole on Linux. Any other terminal plays the whole game too, in a coarser retro look. [See the difference.](#pictures-hd-or-retro)

> **An early version.** The whole journey is here, start to finish, and it remembers your progress. The art and writing are still being polished.

## The story so far

<p align="center">
  <img src="screens/story_couple.png" width="45%" alt="Kael and Coral, who were to marry in the spring, side by side under the smoking mountain of Ember Peaks">
  <img src="screens/story_citadel.png" width="45%" alt="The Citadel at night, its gate glowing, under the swirling purple Rift">
</p>

You were to marry the Master of the Citadel in the spring. At dusk, a messenger comes running down the road with the news: six Masters who answer to nobody have taken the Citadel, and your sweetheart is still inside. The one leading them is of your own nature, from round here. You know exactly who that is.

Five lands lie between you and the Citadel, each kept by a Master who won't let a stranger by without a fight. Beat them, and they'll come with you: each of them saw the six pass through, and each recognised someone among them. The six inside have done something everyone knows is impossible, and one of them grew up beside you.

## On the title screen

- **Begin a new journey:** the full game. Each hero has a journey of their own, so several people can play side by side. Beginning again as a hero who already has one replaces only that hero's, after asking.
- **Carry on a journey:** pick whose, when there's more than one.
- **Go back to an earlier save:** appears once you have more than one.
- **A quick taste:** one Master, one floor of the Citadel and what waits at the top. About ten minutes, with no walking and nothing to learn first.

When you choose your hero, you also choose the creature they set out with: Left and Right look through the heroes, Up and Down through the three creatures of their nature. Each hero's usual creature is an all-rounder; the other two are quick but fragile, or slow but tough.

### Controls

| Key | Does |
|---|---|
| Arrow keys / WASD | Walk, and choose in menus |
| Enter / Space | Talk, look, confirm |
| Any key | Move the text along |
| M | Your pack: the map (this land, and Left / Right for your whole journey), your creatures, the satchel, healing. In the Citadel: the floor plan, a hint, your creatures, the satchel |
| V | Sound: normal, quiet, off |
| Esc | Back out of a menu or page; elsewhere, leave (it asks first) |

## How it plays

### The lands

Every land is laid out in its own way: islands and bridges in Tidewell, lava rivers and switchbacks in Ember Peaks, narrow forest paths in Thornwood, rope bridges between the spires of Skyreach, a deep canyon in Stonehollow, and an open plateau of rock spires at Stormcrag. Each has a town with an inn and a market, people with something to say, and long growth off the road where that land's wild creatures roam.

<p align="center">
  <img src="screens/land_lava.png" width="45%" alt="Ember Peaks: three travellers about to cross a narrow bridge over a river of lava, between black rocks with glowing seams">
  <img src="screens/land_sky.png" width="45%" alt="Skyreach Spires: three travellers stepping onto a rope bridge over open sky, between grey spires">
</p>

<details>
<summary>More about the lands, befriending and your companions</summary>

- **Six natures**, each strong against the next: Wave → Flame → Root → Breeze → Soil → Lightning → Wave.
- **Wild creatures** roam the long growth off the road, and each land has only its own kind. Any of them will fight you, which is how your creatures grow: only the ones that take part in a fight learn from it.
- **Befriending.** A wild creature will only join a master of its own nature. Wear it down, then offer a lure. The weaker it is and the tastier the lure, the likelier it accepts. You set out with three lures for your own kind, and coins for more lie about on the road. Each team holds up to five.
- **Towns.** Walk in through the inn's door to rest: the night passes, everyone is healed, and the journey is saved. The market sells remedies, tonics, charms and elixirs, and lures for the creatures of that land, in three grades. Your satchel only holds so much.
- **Each land is kept by a Master of its nature,** and they don't wait at the gate. Beat them and they join you with their own creatures and a talent: one spots hidden paths, one brews herbs, one makes camp, and so on. They pool what they have: a gift that suits them, money, and a few lures for their land's creatures, and each companion's pack adds room to carry more. The first Master you meet has a single creature; the last has five. Once a Master is with you, the creatures of their nature will listen to them, so their team can grow too.
- **Your companions walk behind you** through the lands, and a wild creature that bumps into one of them attacks.
- **A healing touch.** Each master can bring one of their creatures back from passing out, at half its health, twice between rests. (Remedies heal a creature that's still on its feet.) An elixir restores a master's touches.
- **Borders open both ways.** You can always walk back to a land you've already crossed, to train or to befriend.

</details>

### Fights

Turn-based, with a health bar under each creature and an effect for every move: a wall of water crashes down, a thorny vine whips across, lightning forks out of the sky. Levels matter: a creature whose nature has the edge can still lose to one far stronger.

<p align="center">
  <img src="screens/fight_breaker.gif" width="45%" alt="Breaker: a Shellby sends a wall of water crashing down on an Emberkit, under a smoking volcano">
  <img src="screens/fight_timber.gif" width="45%" alt="Timber: a Stumpkin brings a log crashing down on a Gustwing, among the spires of Skyreach">
</p>

<details>
<summary>More about fights</summary>

- **Anyone in your party can take a fight.** When you meet a wild creature or a Master, you choose whose team goes in, and then which of their creatures goes first. Each choice has a page of its own, showing every creature's level and health; it's skipped when there is nothing to choose.
- **Companions fight their own battles,** but they'll suggest a move and wait for your say. Press Enter to agree, or pick another.
- **In a fight,** INFO shows names, levels and how the two natures fare, and TEAM swaps in another creature (it uses your turn).
- **Against a wild creature, anyone can lend a hand:** TEAM can hand the fight to a companion, and if the team fighting is knocked out, anyone still standing steps in.
- **A Master's challenge is a duel:** whoever takes it on fights it alone.

</details>

### The Citadel

There's no rest inside, and no way out. Each floor is its Master's home ground, walked by the companion who knows that Master best, and at the stairs up their old friend is waiting.

<p align="center">
  <img src="screens/citadel_briars.png" width="45%" alt="The Overgrowth: a hedge of briars across the hall goes up in flames, as Willow stands back and a dark creature watches from the corner">
  <img src="screens/citadel_dark.png" width="45%" alt="The Dynamo: in the dark, Juno stands by vines laid over a live iron plate, a dark creature's line of sight glowing red beside her">
</p>

<details>
<summary>More about the Citadel</summary>

- **Each floor has a rule of its own:** gusts in the Gale Hall, currents in the Flooded Halls, burning floor in the Furnace, briars in the Overgrowth, boulders and pits in the Quarry, live plates in the dark of the Dynamo.
- **Up here your companions' creatures can use their natures outside a fight** (press Enter): raise a pillar, grow vines, set things alight or put fires out, blow brush along, or start a machine.
- **The Master's spare creatures are loose on the floor.** The floor turns red where they're looking, and one that sees you attacks. Higher up, wisps drift about instead. Stuck? M has the floor plan, and a hint from the floor's companion.
- **Each floor's Master** keeps more creatures the higher you climb. Whatever they send out, their old friend must meet first; after that anyone can step in.
- **Between floors** there's time to use your satchel and your healing touches, and nothing else (though a creature that knows a healing move can use it outside a fight, up here). The Citadel doesn't wait for you to be ready, though a companion will say so if they think you aren't.

</details>

### Saves

The game saves whenever you arrive somewhere new, rest, gain a companion, or reach a Citadel floor or its Master, and it keeps every save. To go back, pick one from a timeline.

<details>
<summary>More about saves</summary>

Your latest save is number 1, on the left, and older ones run to the right: Left and Right step one save at a time, Up and Down jump a whole place. Each save shows where it was made, who was with you, and when ("Saved Saturday, 4:10 pm"), so it's easy to find where someone left off. Going back deletes nothing: playing on from an old save just adds new ones at the end, and a small arrow on the timeline marks where you went back. You can do it from the title screen, or after losing a floor.

Each hero's journey is kept in its own file (`journey-flame.json` for Kael, and so on), in a folder named `.entwined` in your home folder. A finished journey keeps its saves, so you can go back into it. Delete a file to forget that journey.

</details>

## Sound

The game has music and sound effects, and makes them itself the first time it runs (a few seconds), so there's still nothing to install. It plays them with what your system already has: Windows' own sound, `afplay` on a Mac, and `paplay`, `pw-play` or `aplay` on Linux. Press **V** to turn the sound down, then off; start with `play --quiet` for no sound at all. With nothing to play sound on (a server, say), the game is simply silent.

## Pictures: HD or retro

The game picks the best way to draw for your terminal, and the difference is large. This is the same spot in both:

<p align="center">
  <img src="screens/town_hd.png" width="45%" alt="A town in HD mode: the inn with its name over the door, a market stall, a signpost, and two people with clear faces">
  <img src="screens/town_retro.png" width="45%" alt="The same town in retro mode: the same things, at a quarter of the detail">
</p>
<p align="center"><em>Left: HD. Right: retro.</em></p>

- **HD, with real pixels.** Used when the terminal supports Sixel graphics: **Windows Terminal 1.22 or newer** (update it from the Microsoft Store if yours is older; the old console window won't do), iTerm2, WezTerm, foot, Konsole and a few others. Works in any window of at least **100 × 17** characters, and the picture sizes itself to the window. Press **+** and **−** to resize it.
- **Retro, with coloured text blocks.** Used everywhere else, including the Mac's own Terminal app, the old Windows console, GNOME Terminal, Alacritty and kitty. It has a quarter of the detail. Needs a window of at least **100 × 37** characters.

Not sure which you'll get? In retro mode the title screen says so. `python tools/termcheck.py` shows what your terminal reports.

If the window is too small, the game says how to fix it, then starts by itself once it fits. To force a mode, run `play --sixel` or `play --blocks`.

## Under the hood

For anyone curious, or wanting to change things:

| Path | What it is |
|---|---|
| [ENTWINED_DESIGN.md](ENTWINED_DESIGN.md) | The design: world rules, element chart, cast, story, and what's planned |
| [CLAUDE.md](CLAUDE.md) | For whoever works on the code next (person or AI): how it fits together, how to test it, and how changes get made |
| `game/` | The game (`python -m game`) |
| `game/data/` | Everything editable without touching code: the element chart, creatures and moves, heroes, all the story text, and the balance numbers |
| `python -m game.sim` | Simulates the battles for every hero, to show how hard each part is for parties of different strengths |
| `tools/playtest.py` | A robot that plays the whole game for every hero, to catch errors (a full journey takes a robot 10 to 45 minutes) |
| `tools/climb.py` | The robot climbs the Citadel from its foot to the end, for one hero or all: a quick check of the floors, the roof and the ending |
| `tools/floors.py` | Checks every Citadel floor can be finished, which powers each room needs, and that each can be crept through unseen; `--play` has the robot walk one |
| `tools/screens.py` | Redraws the pictures on this page |
| `tools/ending_clip.py` | Records the ending as a clip, for reviewing it (all spoilers, so never into the repository) |
| `tools/tune.py` | Shows how hard the Citadel would be at different levels |
| `tools/element_wheel.py` | Prints the element chart and checks it still suits the story |
| `tools/termcheck.py` | Shows what your terminal reports (size, Sixel support) |
| `prototype/` | The first experiments: concept art, a battle clip and a one-battle demo |
| `screens/` | The pictures and the clip on this page, drawn by the game's own code |
| `tools/clip.py` | Records that clip again, by playing the real game with scripted key presses |
| `.github/workflows/` | Checks GitHub runs on every push (the quick taste on Windows, Mac and Linux, every floor, the climb), a Mac sound check run by hand, and the zip added to each release |

To jump to a later part without playing up to it (your saved journey is left alone):

```sh
play --hero kael --from 3          # start in the third land, with the party you'd have by then
play --hero juno --from citadel    # start at the foot of the Citadel, with a trained party
play --hero kael --floor 3         # start on Kael's third floor of the Citadel
play --hero kael --floor 1 --nature wave    # try the Flooded Halls (or flame, root, breeze, soil, lightning)
play --hero willow --from top       # start at the final floor
play --trial                       # straight to the quick taste
```

**Trying the game out?** Start it with `play --test` and press **T** at any time for the tester's dials. Choose who a change applies to (everyone, one master, or the creature facing you in a fight), then nudge one thing at a time up or down: level, health, healing touches, coins, or the satchel. So you can make a fight easier, or harder. It works alongside the other options, for example `play --test --hero kael --from citadel`.

Everything uses only Python's standard library.

## Licence

MIT: free to play, change and share, as long as the copyright notice stays with it. See [LICENSE](LICENSE).
