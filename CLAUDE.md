# Working on Entwined: Masters of the Rift

This file is for whoever works on the code next, person or AI (Claude Code reads it automatically;
other tools can be pointed at it). It says how the owner wants work done, how the code fits
together, how to test it, and where things stand. Read [README.md](README.md) for what the game
is, and [ENTWINED_DESIGN.md](ENTWINED_DESIGN.md) for the design.

**Entwined: Masters of the Rift** is a classic-style creature-battling adventure that plays in the terminal with
pixel art: Python 3 (written against 3.14; runs on 3.10 or newer, checked on GitHub), **standard
library only**, developed on Windows. Repository: `j2kenton/entwined` on GitHub (public, MIT),
branch `master`; releases since 0.9 (`gh release list`). Run it with `python -m game` (or `play`), from the
repository's root.

## How the owner wants work done

The game is the owner's design; you build it.

- **Design decisions are theirs.** Anything that changes rules, story, difficulty, balance, the
  size of a fight, or how something plays: lay out a few options with a recommendation, and wait.
  Brainstorm-style messages are an invitation to discuss, not a spec. Bug fixes, polish, and things
  they asked for directly: just do them.
- **Implement requests as stated.** If what they asked for causes a problem (a fight becomes
  unwinnable, say), build it as asked and report the problem with options. Never quietly shrink or
  soften something they specified to make the numbers work, least of all the final fight.
- **Commit and push only when they say so.** Commit messages end with a `Co-Authored-By:` line
  for the AI model that did the work, e.g. `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
  Never put spoilers (clips or pictures of the ending) in the repository: `tools/ending_clip.py`
  refuses to write inside it.
- **Send pictures of anything visual** (art, layouts, screens). They often check from a phone.
  Every scene can be drawn to a PNG with the game's own code: build the scene headless and call
  `.draw().save_png(path, scale=3)` (see `tools/screens.py` for examples of every kind).
- **Words are for players.** In-game text and the README are written for players, not as notes to
  self. Narration is in the second person. Show, don't tell, but clarity first; nothing "too on the
  nose". Story lines must make sense in the fiction (nobody knows what they couldn't know). In
  scenes, characters say what they see rather than a narrator explaining it.
- **Art rules** (from repeated feedback):
  - Every creature has plain black eyes with a small highlight. Never red, glowing or rimmed eyes.
  - Dark ("shadow") versions differ by expression and shape (heavy lids, a frown, barbs, thorns,
    horns), in the creature's own dulled colours. Nothing white or bright pink stuck on top.
  - Faces must never be scaled by non-integer amounts (it garbles them). People's heads should
    match the townsfolk.
  - Creature pictures face the viewer, so on a map a creature "looks" down the map.
  - Only one character is drawn on a Citadel floor (the companion whose floor it is). Companions
    follow you in the lands; the roof scenes show everyone.
- Use **they/them** for any person whose pronouns you don't know.

## Running and testing

| Command | What it does |
|---|---|
| `python -m game` | The game (`--help` for options) |
| `python -m game --hero kael --from 3` | Start in Kael's third land (`home`, `1`-`5`, `citadel`, `top`) |
| `python -m game --hero kael --floor 3` | Start on Kael's third Citadel floor |
| `python -m game --hero kael --floor 1 --nature wave` | Try one Master's floor (not the hero's own) |
| `python -m game --trial` / `--test` / `--blocks` / `--sixel` / `--quiet` | Quick taste / tester's dials (T) / force a picture mode / no sound |
| `python tools/floors.py` | Every Citadel floor: each room solvable, which powers it needs, and creepable unseen. **Run after any change to a floor or the floor rules.** |
| `python tools/floors.py --play kael 3 wave` | The robot walks one floor |
| `python tools/climb.py [hero ...]` | The robot climbs the whole Citadel to THE END (under a minute a hero) |
| `python tools/playtest.py [hero [scale [seed]]]` | The robot plays the quick taste, then a full journey (10 to 45 minutes a hero: it grinds) |
| `python -m game.sim [runs]` | Battle simulation: how often each Master and the Citadel are beaten |
| `python tools/screens.py` | Redraws the README pictures in `screens/` |
| `python tools/clip.py` | Re-records `screens/clip.gif` (the README clip) |
| `python tools/ending_clip.py PATH.gif [hero]` | Records the ending for review, outside the repository |

A good routine after a change: the quick taste for every hero (`playtest.run_trial(hero, scale,
seed)` in a loop, a few seconds each, at scale 1 and 2), `tools/floors.py` if floors changed,
`tools/climb.py` for anything in the Citadel or the ending, and a full `tools/playtest.py` journey
now and then (run it in the background). GitHub runs the first three on every push (the Actions
tab; `gh run list`). The robot (`tools/playtest.py`) drives the real game
through `RobotUI`, which answers menus by their `tag`; new menus need a tag, and new kinds of choice
may need handling there.

Saves live in `~/.entwined/journey-<nature>.json`. The `--from`/`--floor` options never touch them.
The robot saves into the system temp folder, so two robot runs of the same hero at once collide:
give each its own `TMP`/`TEMP`.

**On GitHub** (`gh` is installed and signed in): `checks.yml` runs on every push (see the
results with `gh run list`); `mac-check.yml` is run by hand (`gh workflow run mac-check.yml`) and
plays every sound with `afplay` on a Mac. **A release:** `gh release create vX.Y.Z --title
"Entwined: Masters of the Rift X.Y" --notes-file NOTES.md`; `release.yml` then adds `entwined-vX.Y.Z.zip` (just
`game/`, the launchers, the README and the licence). Release notes are for players, and spoiler-free.

**Looking at a move's effect:** `move_gif` in `tools/screens.py` shows how: a battle is built
headless, one move is played with `b.act(R.use_move(...))`, and the frames become a GIF
(`tools/gif.py animate()`). The user must know the move (`mon.pp[key] = 99` gives it one). Check
it both ways round (yours using it, and used on you, by swapping the two), hitting and missing,
and look at the frames before showing the owner.

## How the code fits together

```
game/__main__.py     options, picking the display, the main loop; preview_state() builds a journey "as of" a point
game/story.py        the whole journey (class Game): title, lands, Masters, the Citadel, the roof, the endings.
                     All dialogue comes from game/data/story.json via self.play(key, ...) / self.fmt(text)
game/state.py        what a journey remembers (State, Member, Journal of saves); satchel capacity (State.slots)
game/rules.py        the element chart, creatures (Mon), levels, damage, items, the battle AI
game/battle.py       the battle scene: health bars, menus (TEAM, SATCHEL, INFO...), animations, fight()
game/movefx.py       an effect for every move
game/choose.py       the "whose team / which creature" pages
game/world.py        the lands: map building (Land), walking (World), wild creatures, followers
game/townmap.py      the map pages (this land; your journey, drawn as one road)
game/floors.py       the Citadel floors' rules, pure (Layout, Puzzle), and the solver (A*, room by room)
game/floormaps.py    the six floors' layouts (built with build(): fill/put steps), creatures, wisps, rooms
game/floorscene.py   walking a floor: drawing, loose creatures, wisps, darkness, the robot's pilot
game/cutscene.py     scenes played out on a small map (the roof, the landing) or in a land (the news at home, at dusk): people walk and talk
game/timeline.py     going back to a save
game/heropick.py     choosing a hero and their creature
game/sim.py          balance simulation
game/art/            pixel art: creatures (creatures.py, creatures2.py), people (trainers.py, tiles.walker),
                     land tiles (tiles.py), Citadel halls (halls.py), battle backdrops (backdrops.py)
game/engine/         canvas.py (pixels, sprites, fonts), ui.py (frames, keys, menus, the text box),
                     display.py + sixel.py (HD output), term.py (keyboard), sound.py (music and effects)
game/data/           elements.json, creatures.json (species, moves, items), heroes.json (the six heroes,
                     their looks, nemeses, sweethearts), story.json (every line of text), tuning.json (numbers)
```

**The flow of a journey** (`Game.play_journey`): `explore()` walks the lands in the hero's order
(`land_loop`: a `World` per land; meeting the land's Master is `lord_encounter`), then `citadel()`
climbs floors 0 to 4 (`floor(k)`: `walk_floor` on the map, then the Master at the stairs, then
the battle, the "one more" creature) and the roof (`top_floor`: the nemesis, then the hybrid),
then `outro()` (the roof scenes, the stairs, the wedding) and `end()`.

### The working environment

- **Windows and PowerShell.** `python -c "..."` with quotes inside gets mangled by PowerShell: write
  a small script file instead. Text files are CRLF in the working tree (git converts); when
  rewriting a file from Python, keep its line endings (`newline=""`).
- **Linux sound was tested on WSL Ubuntu** (`wsl -d Ubuntu`) and on the owner's shared cloud box
  (`ssh ensemble-box`). That box is used for other work: stay out of its dev container and
  `/workspace`, and ask before changing anything there.

### Things worth knowing

- **Pictures.** A canvas is 100 x 60 logical pixels at scale `S` (2 in HD, 1 in retro); art in
  `tiles.py`/`halls.py` is drawn in units, 16 to a tile. HD output (`sixel.py`) keeps a palette of
  256 colours and starts it afresh when a picture needs more room; avoid generating endless blends
  of colour (quantise shading to a few steps).
- **The UI.** `ui.say(draw, text, speaker)`, `ui.menu(...)`, `ui.pager(...)`, `ui.frame(canvas, rows)`.
  Setting `ui.cancel` makes Esc produce `"back"` instead of asking to quit; any view that should close
  on Esc must set it. In headless mode (tests) battle drawing returns `None` except every 40th frame.
- **Text.** Story lines are `[speaker, text]` (`narr`, `hero`, `nemesis`, `sweetheart`, `ally`,
  `ally2`, `messenger`); `self.fmt` fills in names and pronouns (`{hero}`, `{nem_first}`, `{Nem_they}`,
  `{sweetheart}`, `{sw_them}`...). On a Citadel floor, `{nem_*}` means that floor's Master. A
  townsperson's line (`folk` in the story file) is a string, or a short exchange with `folk` and
  `hero` lines (`Game.chat`); each land's two townsfolk have names of their trade. Cutscene scripts mix lines with stage directions starting with
  `@` (documented at the top of `cutscene.py`).
- **The Citadel floors.** Each floor's rule comes from its tiles (the key is at the top of
  `floors.py`). Powers are tools used on a neighbouring tile. `Layout.step/use/settle/hazard` are pure
  functions of a `Puzzle` state, so the solver can search them; keep them pure. A floor has rooms
  in order, each with a landing; the solver plans one room at a time. Loose creatures look down;
  four on floor 1 down to none on floor 5, while wisps go from none to four.
- **Move effects** (`movefx.py`, approved by the owner). An attack plays in three beats: the
  attacker winds up (draws back, a faint glow), something crosses the field, and the blow lands on
  the target only (`strike`: it blinks, is knocked back, a starburst marks the spot; a blink, not a
  colour wash, which turned colours grey). Effects are outlined shapes, not loose dots.
  `shape(b, fn, frames, depth)` adds one to `Battle.shapes`: depth `None` is in front of
  everything, `GROUND` behind both creatures, a foot y in between (sorted with the creatures by
  foot y): Flame Dash's flames are behind the body; waves rise between the two and crash onto the
  target; Thorn Guard and Kindle ring the creature, back row behind, front row in front. Moves
  used on itself stay on the creature; hindering moves reach the target's face with no blow.
- **Battles.** The opponent's bar is drawn before your creature, so it stays behind it.
  `fight(...)` returns `"win"`, `"lose"`, `"ran"`, `"bonded"`, `"fainted"` or `"call"` (TEAM asked to
  bring in someone from the party; `story.face` then shows the "who goes in" pages).

## Where things stand (30 November 2026)

The whole game plays from the title to THE END for every hero, and 0.9 is released on GitHub.
Recent work, newest first (see `git log` for detail):

- Lures and coins (the owner's choice of options): you set out with three Plain lures for your
  own kind (`State.__init__`), each Master gives five Sweet lures instead of three
  (`lord_encounter`), and each land has a fourth spot of coins (`Land` pickups in `world.py`).
  Wild fights still pay nothing, and a Master's gift still comes out of their money (both
  declined). Robot journeys before and after: 153 creatures befriended instead of 135, losses the
  same; turns too noisy from hero to hero to compare (the robot trains everyone to level 20).
- Release 0.9, and the README points to its zip; Python 3.10 or newer.
- Checks on GitHub: on every push, the quick taste for every hero on Windows, Mac and Linux,
  every floor, and the climb (`.github/workflows/checks.yml`); a Mac sound check run by hand
  (`mac-check.yml`); publishing a release adds a zip of the game to it (`release.yml`).
- Every move's effect redrawn (`movefx.py`): it's plain who hits whom, effects are outlined shapes,
  and they stand at a depth on the field (see "Move effects" above).
- Sound on Mac and Linux (the system's own player; `sound.py`), and the Furnace and the Dynamo
  drawn several times faster. Heard on Ubuntu by the owner; on GitHub's Mac every sound plays
  through with `afplay` (no speakers there, so not heard).
- A pass over the words: characters say what the narrator used to (the news comes by a messenger
  on your home map at dusk; Masters tell you their talent, and why they want to go; companions
  say who keeps each land, give the tips, and have a line of their own after their floor);
  townsfolk have trades and short exchanges with you; signs are local flavour. Wild fights:
  anyone can step in (TEAM hands over; a knocked-out team is replaced). A Master's fight is a duel.
- The ending: the Master escapes out of view over the far edge; your hero shouts what they see
  (a balcony, a door into the floor below); your companions wait at the top of the stairs and you
  catch them there. Your sweetheart alone explains the secret, ending "Opposites. Like us."
- The six Citadel floors as walkable maps (Gale Hall, Flooded Halls, Furnace, Overgrowth, Quarry,
  Dynamo), walked by the companion whose Master waits there; the roof played out on a map.
- Levels count (7% a level to health, attack and defence); Masters re-tuned to match.
- Battles: health bars and numbers, INFO, one TEAM option; healing moves usable in the Citadel.
- Masters pool a gift and money; packs grow with companions; companions follow you in the lands,
  and wild creatures that bump into them attack.

**Parked by the owner (don't change without asking):** balance in general (the healing touch's
revive and healing moves make the Citadel easier; the robot grinds a long time with only its own
nature's creatures to befriend); lure prices; how long a journey takes; a few names still flagged
(see the design doc, 11).

**Open questions** are listed in the design doc, section 11.

**Suggested next** (discussed with the owner; each is their call):
1. Real people playing it: the robot proves it can be finished, not that it's fun or clear. A
   friend may try it on a Mac (sound there hasn't been heard yet).
2. Pacing: training time and how hard the Citadel is (design doc 11.11 and 11.13), best decided
   with players' feedback in hand.
3. The first minute: without Sixel, the game needs a 100 x 37 window, taller than a default
   terminal (design doc 11.10): a clearer message, or a compact layout.
4. Before a 1.0: decide on "Obsidian Citadel" and the flagged names.

**Rough edges known:** the Dynamo (dark floor) is still the slowest floor to draw (about 7 to 8 ms a
frame in HD, against 1 to 4 for the rest; the Furnace's flames and the darkness are drawn from
caches in `art/halls.py`); sound on a Mac hasn't been heard yet (a friend may try it); the quick taste skips the floor maps on purpose ("no walking, nothing to learn first");
with all five companions the line following you is long on narrow paths (the owner is trying it).
