# Entwined — Game Design Doc (draft)

> **Status:** the full journey is built in `game/`, and released as 0.9 on GitHub. Section 10.4 is how it plays now, 10.5 is the story as it now stands and 10.6 the latest changes; earlier sections are the history, and where they disagree with these three, these three win. This doc is still a working draft.
> Names marked *(placeholder)* are stand-ins until we pick real ones.
> **Platform:** a game that plays in the terminal, with truecolor pixel-art graphics.
> **Prototypes** (`prototype/`): concept art, a battle clip and a playable battle. They're for getting a feel only and aren't kept in sync with this doc.

---

> **How this document is laid out.** Sections 1 to 9 describe the design as it stands, and 11 holds the open
> questions. Section 10 is a log of what was built, in the order it was built, with the calls made at the time:
> where a later entry differs from an earlier one, the later one stands (and sections 1 to 9 follow it).
> For how the code fits together and how changes are made, see [CLAUDE.md](CLAUDE.md).

## 1. The pitch

A classic-era creature-collecting adventure. You pick one of six heroes, each bonded to one element. You travel through the five other lands, beating each land's ruler in creature battles. Each ruler is impressed enough to join your quest. Then the six of you storm the **Obsidian Citadel**, where six villains wait, one for each hero. Every hero has to defeat their own **nemesis**, ending with yours.

Underneath, there's a mystery. The villains have suddenly become far stronger, and nobody knows why.

---

## 2. Core rules of the world

### 2.1 Bonding and elements
- As people grow up, they develop a bond with **one element**, matching their personality. A fiery person bonds with fire creatures, and so on.
- You can only train creatures of **your own element**. Everyone believes this is a law of nature.
- *(Side idea, out of scope for now: what about someone who never bonds?)*

### 2.2 The team limit: five
- How many creatures you can hold grows with age: about **1 as a small child**, **2 as a teenager**, up to **5 as an adult**. **Five is the maximum.**
- **Why five:** creatures of the same element are alike, and alike things clash. Keep more than five fire creatures together and they end up burning each other, and the place, down. Everyone who has tried has failed.
- This mirrors the heroes: **you and your nemesis were childhood best friends, but you were too alike.** You shared an element, fought over the same creatures, and fought over the same sweetheart.

### 2.3 The element wheel *(decided: your variant, with realism exceptions)*

```
   Wave → Flame → Root → Breeze → Soil → Lightning → (back to Wave)
```

The chart lives in `tools/element_wheel.py`. Change it there, re-run, and the script re-checks the design for all six heroes.

| Strong link | Why |
|---|---|
| Wave beats Flame | Water puts out fire |
| Flame beats Root | Fire burns plants |
| Root beats Breeze | A breeze only spreads seeds and helps plants grow; roots hold firm |
| Breeze beats Soil | Wind blows soil away |
| Soil beats Lightning | The ground earths lightning |
| Lightning beats Wave | Water conducts the shock |

**The base pattern** (attacker → defender, by steps around the wheel):

| Steps | Effect | Logic |
|---|---|---|
| +1 (next) | **Strong ×2** | I beat it directly |
| +2 | Slightly weak ×0.8 | **"My prey's prey bites back."** Wave beats Flame and Flame burns Root, but roots drink water. Likewise a channelled Breeze can blow out a Flame |
| +3 (opposite) | Even ×1 | Too different to matter |
| +4 | Slightly strong ×1.25 | The reverse of +2 |
| +5 (the one before) | **Weak ×0.5** | It beats me directly |
| Same element | Slightly weak ×0.8 | Alike things resist each other, so mirror matches (you vs your nemesis) are about tactics |

**Elements are about the person, not the strength.** Breeze sounds gentle, but a Breeze master channels it into gales; the move names carry the power (Gale Force, Cyclone…). Breeze is as strong overall as any other element (see the balance line below).

**Realism exceptions:** where reality disagrees with the pattern, reality wins.

| Pair | Pattern says | Actually | Why |
|---|---|---|---|
| Flame → Soil | Even | Slightly weak ×0.8 | Soil smothers flame |
| Soil → Flame | Even | Slightly strong ×1.25 | …so soil hits flame a little harder |
| Flame → Lightning | Slightly strong | Even ×1 | No real relationship |
| Soil → Soil | Slightly weak | Even ×1 | Rock on rock is fine |
| Breeze → Breeze | Slightly weak | Even ×1 | Wind can't really resist wind |
| Lightning → Lightning | Slightly weak | Weak ×0.5 | Storms swallow lightning |

**Full chart (draft):**

| Attacker ↓ / Defender → | Wave | Flame | Root | Breeze | Soil | Lightning |
|---|---|---|---|---|---|---|
| **Wave** | ×0.8 | **×2** | ×0.8 | ×1 | ×1.25 | *×0.5* |
| **Flame** | *×0.5* | ×0.8 | **×2** | ×0.8 | ×0.8 | ×1 |
| **Root** | ×1.25 | *×0.5* | ×0.8 | **×2** | ×0.8 | ×1 |
| **Breeze** | ×1 | ×1.25 | *×0.5* | ×1 | **×2** | ×0.8 |
| **Soil** | ×0.8 | ×1.25 | ×1.25 | *×0.5* | ×1 | **×2** |
| **Lightning** | **×2** | ×0.8 | ×1 | ×1.25 | *×0.5* | ×0.5 |

**Balance** (average attack across the others): Soil ×1.16, Wave/Root/Breeze/Lightning ×1.11, Flame ×1.02. Flame comes out a touch weaker because of the soil-smothers-flame rule. We could give it something back later.

**Checked against the design** (by script, for all six heroes):
- **The hybrid twist works for every hero.** The obvious counter to the form the hybrid shows backfires to *slightly weak* when it morphs, and the best available answer is an even fight. *(Exception: the Root hero's best answer, Soil, keeps a slight edge.)*
- **Every hero's hardest land is their wheel counter,** which is also their sweetheart's element. The other lands come in a different order for each hero.

### 2.4 Element names *(decided)*

| Element | Name | Why it works |
|---|---|---|
| Water | **Wave** | Water's own moving shape, the way a flame is fire's |
| Fire | **Flame** | The living body of fire |
| Nature | **Root** | The tough, living core of a plant |
| Air | **Breeze** | Air you can feel moving |
| Earth | **Soil** | Living ground, what roots grow in |
| Lightning | **Lightning** | Kept as itself for now (no symbolic alternative fits yet) |

Order on the wheel: **Wave → Flame → Root → Breeze → Soil → Lightning → (back to Wave)**

---

## 3. Cast (placeholders)

Six heroes: 3 male and 3 female. Each has a **home land**, a **nemesis** (same element, same sex, grew up together) and a **sweetheart** (opposite sex, bonded to the element that **beats** the hero's).

| Hero *(placeholder)* | Sex | Element | Home land | Nemesis | Sweetheart (element) |
|---|---|---|---|---|---|
| **Marisol**, sky-sailor | F | Wave | Tidewell Isles | Wavemaster Sable | Levin (Lightning) |
| **Kael**, blacksmith knight | M | Flame | Ember Peaks | Flamemaster Varek | Coral (Wave) |
| **Willow**, ranger | F | Root | Thornwood | Rootmaster Nettle | Flint (Flame) |
| **Soren**, cliff-runner | M | Breeze | Skyreach Spires | Breezemaster Corvin | Linnea (Root) |
| **Bram**, stonemason | M | Soil | Stonehollow | Soilmaster Dorn | Wren (Breeze) |
| **Juno**, storm-chaser | F | Lightning | Stormcrag Plateau | Lightningmaster Vesper | Garrick (Soil) |

- **All six sweethearts get built**, but only the chosen hero's sweetheart appears in the story. For the other heroes the sweetheart is neither confirmed nor denied: they're simply never mentioned (the "fog of war").
- **Every** hero has a nemesis in the Citadel, whoever you pick.

---

## 4. The journey

### 4.1 Land order adapts to your hero
You go through the five other lands **from the one you're strongest against to the one that's strongest against you**.

Example: **Marisol (Wave)**, using the chart in 2.3:

| Order | Land | Relative to you |
|---|---|---|
| 1 | Ember Peaks (Flame) | You're strong (easiest) |
| 2 | Stonehollow (Soil) | You're slightly strong |
| 3 | Skyreach Spires (Breeze) | Even |
| 4 | Thornwood (Root) | They're slightly strong |
| 5 | Stormcrag Plateau (Lightning) | They're strong (hardest), and it's her sweetheart's element |

So difficulty is about each land **relative to you**, not a fixed ranking. The order comes from the chart, comparing both directions, so every hero's journey is different.

### 4.2 The Masters *(keeping this name for now)*
- Each land is ruled by one of the other five heroes. Nobody crosses into the next land without beating that land's ruler in a creature battle.
- They **aren't waiting in a gym**. They can confront you anywhere on the road, and you don't know when.
- **On the journey you fight with your own creatures only.**
- **Losing:** you can retry. Allies already travelling with you can also take a shot at the Master. Masters get harder, but your party grows.
- **Winning:** the Master is impressed, you tell them about your quest, they ask to join, and **they join your party**.
- Rest is possible between lands, so **you heal up** between journeys.

### 4.3 The Master's comment after you win
A short, somewhat dynamic comment on what impressed them **about you and your creatures**. It comes in two parts:

1. **Specific:** about *why you won this battle*. For example:
   - Element advantage: "Your flames went straight through my vines. I never stood a chance."
   - Speed: "I couldn't keep up with you."
   - Toughness: "I hit you with everything and you were still standing."
   - Strategy: "You saw my switch coming before I'd made it."
   - Comeback: "You should've lost three times over."
2. **General:** respect for you and your element. For example, "You water folk are calmer than I gave you credit for."

> Details to be worked out later. Possible tie-in: what a Master admired in you echoes back in the Citadel.

### 4.4 Master gifts *(built)*
Every hero has a personal **gift**: a down-to-earth talent, not magic and not game-breaking. You start with your own. **When a Master joins you, their gift becomes available to the party.** Because the land order depends on your hero, each playthrough gets the gifts in a different order.

| Hero | Gift | What it does |
|---|---|---|
| Marisol (Wave) | **Navigator** | Reveals hidden paths, shortcuts and secret coves on the map |
| Kael (Flame) | **Forgemaster** | Forges and upgrades charms from materials you find |
| Willow (Root) | **Herbalist** | Gathers herbs in the wild and brews remedies, so healing is cheaper |
| Soren (Breeze) | **Lookout** | Spots rare creatures and ambushes before they spot you, including a moment's warning before a Master jumps out |
| Bram (Soil) | **Campbuilder** | Makes camp on the road (once per land): a rest and save point anywhere outside the Citadel |
| Juno (Lightning) | **Storm-reader** | Reads the day's weather, which gives a small boost to one nature in battle (it turns at every rest) |

When a Master joins, they also **pool what they have**: a gift that suits them (Kael a Charm and two Rift shards, Willow three Remedies, Bram an Elixir, Juno two Tonics; Marisol and Soren money only), money (30 coins for the first Master, 10 more for each after, less the gift's shop worth, never below 10), and five Sweet lures for their land's creatures. Each companion's pack adds two bundles to what the party can carry.

### 4.5 Items and the satchel *(built)*
- You carry a **satchel** of **bundles**, up to 3 of the same item to a bundle: 8 bundles alone, and each companion's pack adds 2 (18 with all five). Deciding what to carry is part of the strategy; when something won't fit, you choose what to leave.
- **Items:**
  - **Remedy:** restores 40% of a creature's health. It can't wake one that has passed out: only a master's healing touch or a proper rest does that.
  - **Tonic:** restores every use of a creature's moves.
  - **Charm:** in battle, the creature's next attack hits half again as hard.
  - **Elixir:** restores every use of one master's healing touch.
  - **Lures:** three grades for each nature's wild creatures; the tastier, the likelier a worn-down creature joins. You set out with three Plain lures for your own kind.
  - **Herbs and Rift shards**, found on the road: Willow brews herbs into remedies, Kael forges two shards into a charm.
- **Using an item in battle takes your turn,** as in the classics. Outside a fight, a creature's page offers "Use an item on it" first.
- **Getting items:** the market in each land's town (for coins), what Masters pool when they join (five Sweet lures each, among other things), things found on the road, and Willow's and Kael's talents. Wild fights pay no coins; coins lie about on the road (four spots a land), and selling finds pays too.
- **When it's too hard,** you go back and train, restock, or change tactics. That's the classic loop.

---

## 5. The mystery

- The villains have always raided neighbouring lands, and the lands have always held them off.
- **Recently they've been surprisingly successful,** and nobody knows why. That's what gets the quest going: you have to stop them before they grow too strong.
- On the journey there are **subtle hints** only.
- **Reveal 1 (first Citadel fight):** the villains have learned to train a **sixth creature of a different element**, which breaks both "laws".
  - **Why the sixth works:** a creature of a *stronger* element becomes the **master creature**. It keeps the five same-element creatures in check, so the team doesn't burn itself apart.
  - **How** *(decided)*: a creature never follows a master of another nature, but one of the nature that dominates yours is drawn to a full five of the nature it dominates, its natural complement, the way opposites attract. It follows them, not you. The pull is too faint to notice out in the lands; on the Rift, which strengthens every bond, it holds. Only your sweetheart ever explains it (see "The secret" in 10.5).
- **Reveal 2 (the final fight):** your nemesis has gone further and **bred a hybrid**: two creatures drawn together like that and raised side by side can have young with both natures. Half of it is your nemesis's creature, half your sweetheart's.

---

## 6. The Obsidian Citadel

### 6.1 Structure
- The whole party breaks in together.
- There's one floor per ally, **in the order you met them**, with your own nemesis at the top.
- Each floor holds one ally's **nemesis**, of the same element as that ally. Each hero knows their own nemesis's weaknesses from growing up together, so going in, everyone is confident.

### 6.2 No rest
- **Health carries over from floor to floor.** You can't rest once you're inside.
- Allies can **step in** to help, as often as needed, but every step-in leaves the party weaker for later floors, including the final floor.
- What there is: the satchel, each master's healing touches (two between rests: they bring a creature back from passing out at half health), and a creature's own healing move, which can be used outside a fight up here. Between floors there's a moment to use them.

### 6.3 Each floor's fight
1. The ally fights their nemesis's **same-element creatures**, which go as expected: one on the first floor, rising to five on the fifth (the rest are loose on the floor, 6.4).
2. When the ally thinks they've won, the nemesis brings out a **hidden sixth creature** of the element that **beats** that ally (home advantage; they prepared a surprise).
3. For the sixth creature, **another ally can step in**: ideally one whose element beats it.

### 6.4 Each floor is its Master's home ground *(decided; all six built)*
- **The fiction.** The Citadel stands on the Rift, which strengthens every nature. Each Master has lived on their floor with their creatures long enough for it to turn into their nature's ground. Nobody built any of it to stop you, and the doors really are all open ("Go on up. You're expected."). It wears you down, which is why they let you in.
- **Each floor is a map you walk through** before you meet its Master at the stairs up, like a gym building in the classics: three or four rooms, each built round one idea, fixed layouts (designed, not random; `game/floormaps.py`). Each nature gives its floor a rule of its own:

| Master's nature | The floor | Its rule |
|---|---|---|
| Breeze | **The Gale Hall** | Gusts from vents carry you along until something stops you. A machine swaps which vents blow. |
| Wave | **The Flooded Halls** | Currents from sluices carry you through the water; still deep water can't be crossed but on a mat of vines, and shallows can be waded. A machine swaps the sluices. |
| Flame | **The Furnace** | The floor burns. A spray of water puts out up to three tiles in a line, each for six of your steps; then it flares up again. Grates the bellows blast fire up through are too hot for water; only the bellows damp them (and light other patches). |
| Root | **The Overgrowth** | Briars fill the halls, and fire runs through everything that touches, vine bridges over the split floor included. Soaked things stop it; vines carry it, like a fuse. |
| Soil | **The Quarry** | Boulders to push (walk into them) into holes and pits; cracked floor gives way once you've crossed it. |
| Lightning | **The Dynamo** | Dark, but for braziers you light. Live iron plates can't be walked on; vines are wood, to stand on; a machine swaps which plates are live. |

- **Powers are tools, not keys,** free to use, as often as you like (like the field moves in the classics). Each companion's creature does one plain thing on any tile next to you, and you choose where and when:
  - **Soil** raises a pillar (one at a time: raising another lowers the first). It blocks a gust or current, and the air or water past it is still; it stops you being carried; it blocks a creature's line of sight; in a hole, it rises only to fill it, so you can walk over. Not in deep water, and not through iron.
  - **Root** grows a knot of vines (one at a time): something to hold on to in a gust or current, a mat to stand on in deep water, wood to stand on over a live plate, roots that hold cracked floor together. Vines burn, and pass fire on.
  - **Flame** sets brush, briars, bridges or vines alight, and everything dry touching them; lights braziers.
  - **Wave** soaks things so they won't burn; sprays out burning floor, three tiles in a line, for six steps (not grates).
  - **Breeze** blows loose brush along until it hits something.
  - **Lightning** starts the floor's machine.
  Several can help in one spot, and many rooms have more than one answer. A solver (`Layout.check`) checks every room can be finished, and which powers each one can't do without; the playtest robot uses it to find its way.
- **The Master's loose creatures.** A Master's free places are filled by creatures loose on the floor: four on the first floor (the Master fights with one), none on the fifth. Some are lookouts, some patrol on a beat. Their pictures face you, so they look down the map: a lookout watches down across a room from its top, a patrol sweeps the ground below the row it walks. The floor is tinted where they're looking. One that sees you attacks there and then, even if a gust or current is carrying you past, and the fight's music starts the moment it does; slip past and it never fights you. The Master sees only straight ahead too: you meet them by stepping into their sight.
- **Wisps** take the loose creatures' place, one more each floor (none on the first, four on the fifth), and follow the floor's rule: whirlwinds on the gusts, whirlpools on the currents, embers, seed-puffs, dust devils and sparks drifting to and fro. One that catches you throws you back to the last doorway; so does fire flaring up under you, a plate coming alive, or a hole opening.
- **Each floor is walked by the companion whose Master waits there:** on arriving they tell the others they'll go first and to follow their lead, and they're the one character drawn on that floor (the rest follow, unseen). What's said on a floor is said on its map, not on a separate picture: arriving, and facing the Master once they've seen you.
- *(Trying out:)* in the lands, your companions follow you in a line, each a step behind the one before.
- **In the dark** (the Dynamo), braziers light the floor for good; a flame set on the floor lights it for a dozen steps, and a flash of lightning shows the whole hall for a moment. The creatures' sight shows red even in the dark.
- **Help when you're stuck:** the floor's own companion knows the Master and gives a hint in their words, plainer if you ask again. Starting the floor again puts everything back (creatures you've beaten stay beaten). M shows the floor plan, first in its menu (on the dark floor, only what you've seen).
- **Saves:** on reaching each floor, and again on reaching its Master; losing at the stairs starts you at the stairs again.
- **In the Citadel, a creature that knows a healing move can use it outside a fight** (from its page), spending a use as in battle.
- *(Dropped along the way: a pillar earthing a live plate. With vines it let you walk across any width of plates, so earth simply won't rise through iron. And water putting out a whole burning patch at once, which made no sense.)*

### 6.5 Ally fights: control (one mode)
- The ally is the one "fighting" (that's the story), but **in practice you decide**.
- You can **suggest a move at any time**.
- If you don't, the ally proposes one: "I think I'll go with this. What do you think?"
- **Press Enter to accept** their choice, or pick a different one. *(No countdown for now.)*

### 6.6 The final floor: your nemesis

*The roof is played out on a map of the roof:* you come up through the hatch with your companions behind you; your sweetheart is a dark shape on the platform until you're close; your nemesis steps out from behind it. Afterwards they run up the roof out of view and jump; you dash to the edge and shout down what you see (a balcony, and them gone through a door below); your sweetheart walks over to you; the others head for the stairs; and you catch them at the top, before they go down. Only the fights are battle screens, and the wedding stays one picture.
1. You fight your nemesis's five same-element creatures yourself.
2. They bring out a sixth creature. Based on every other floor, you expect the element that beats you, and it **looks** like exactly that.
3. **It's a hybrid:** your shared element **plus** the element that beats you. Allies may step in for this one, as on the other floors.
4. **The hybrid morphs** into whichever of its two forms is best against whatever you send out.

**Worked example: Marisol (Wave)**, using the chart in 2.3:
- The hybrid is **Wave + Lightning**. It appears as Lightning, the element that beats her.
- The obvious counter to Lightning is Soil (it earths lightning: strong). **It morphs to Wave**, and Soil is now *slightly weak*, so her trusted counter backfires.
- Send in a Lightning ally (strong against Wave)? **It morphs to Lightning**, and storms swallow lightning (weak).
- **The best answer is Root:** slightly strong against the Wave form and even against the Lightning form, so at worst an even fight.
- **The answer:** there's no counter that gives you a big advantage, as every earlier floor did. The best you can do is find the creature that's at least decent against **both** forms, and fight your hardest with what's left, which is exactly when the party is most worn out.
- **The hybrid isn't unbeatable.** It just takes away your element advantage.

> Tie-in: the element that beats you is **your sweetheart's** element. Her creature used to beat you and your nemesis as kids. A sharp player can see the hybrid coming.

---

## 7. The personal story

- You, your nemesis and your sweetheart grew up together.
- **Her creature beat you both every time**, so neither of you impressed her much.
- You were meant to marry her. **She vanished.** You assume your nemesis, jealous, captured her.
- **The truth:** she **chose** to go with him, impressed by his new strength and his secret.
- **The hybrid was bred from her strongest creature and his.**
- **The ending:**
  1. You beat your nemesis and demand he reveal the secret.
  2. He gives in ("Okay, okay, I'll tell you"), then **flees** and disappears.
  3. You think you'll never learn the secret, but your sweetheart says, "Don't worry, I'll tell you."
  4. She's impressed by **you**, even without the secret, and comes back to you.
- *(The sequel hook is obvious: she knows the secret, and her creature plus yours…)*

---

## 8. Saving and difficulty *(built)*

**The principle:** a determined player can always *theoretically* win, but we **never break the rules to guarantee it**. There are no surprise revives and no free healing. One mistake you couldn't have known about should never cost you everything.

How:
- **Saves** whenever you arrive in a land, rest at an inn, make camp (Bram), gain a companion, reach a Citadel floor or reach a floor's Master. Every save is kept, in order, on a timeline you can go back to; a journey per hero.
- **Before entering the Citadel:** a clear warning ("Once inside, there's no rest") and a save.
- **Inside the Citadel:** an automatic **checkpoint at the start of every floor**, so you can replay a floor with different choices.
- **Worst case:** reload an earlier checkpoint, or the save from before the Citadel, then go back out to train, restock and rethink.
- **Big choices are foreshadowed,** so they're fair. The sweetheart's creature hints at the hybrid's second element, for example. Save that ally!

---

## 9. Presentation (terminal) *(built)*

- **HD**: real pixels, drawn with Sixel graphics, in terminals that support it (Windows Terminal 1.22+, iTerm2, WezTerm, foot, Konsole). **Retro**: coloured half-block characters everywhere else, at a quarter of the detail. The picture is 100 x 60 logical pixels above a 5-line text box; HD draws each logical pixel as 2 x 2 and the terminal enlarges that by whole steps.
- **The lands, the Citadel's floors and the roof** are top-down tile maps (16 pixels to a tile in HD), like the classic handheld games. Only one character is drawn on a Citadel floor; companions follow you in the lands; the roof scenes show everyone.
- **Battles:** turn-based, pixel-art creatures, a health bar and numbers under each, move menus, and an effect drawn for every move. An attack plays in three beats, so it's always plain who hits whom: the attacker winds up, something crosses the field, and the blow lands on the target (it blinks and is knocked back). Effects are outlined shapes, like the creatures, and stand at a depth on the field, behind or in front of each creature.
- **Music and sound effects** are made by the game itself, and played with what the system has (Windows' own sound, `afplay` on a Mac, `paplay`, `pw-play` or `aplay` on Linux).
- Keyboard only.

---

## 10. First full version (MVP) *(built)*

*(A log, in build order: later entries supersede earlier ones. The current design is in sections 1 to 9.)*

The whole story from start to finish, with the minimum in each step:

1. **Intro**
2. **Choose your hero** (one of six)
3. **Fights 1–5:** the five Masters, in your hero's land order. One creature each for now
4. **Citadel intro**
5. **Floors 1–5:** each ally against their nemesis. Only the **first** creature and the **last** (the hidden sixth) for now
6. **Your nemesis:** their first creature, then the **hybrid**
7. **Outro:** victory, you demand the secret, he flees, your sweetheart comes back to you
8. **End screen**

### 10.1 Structural decisions
Everything else (names, stats, text, the chart) is a value we can change any time. These shape how it's built:

| Decision | Recommendation | Why it matters now |
|---|---|---|
| **Resolution** | **Decided: HD art drawn with real pixels (Sixel)**, tested and looking great in Windows Terminal. Any window from 100 × 16 works; terminals without Sixel automatically get the text-block version of the same art | Every screen layout and all art sizes depend on it |
| **Heroes in the MVP** | **Decided:** everything is shared and reusable for any hero, with variants only where a part must match the chosen hero (names, land order, nemesis, sweetheart, a few lines). Full text for one hero first | The changing land order is the heart of the design, and sharing keeps six heroes affordable |
| **Art** | Placeholder art is fine: one creature per element, darker recolours for villains' creatures, six hybrids, simple portraits | Art is the slowest part; recolours keep the MVP small |
| **Health carries over between floors** | **Yes** | It's what makes the Citadel strategic, and battle balance depends on it |
| **Ally steps in for the sixth creature** | **Yes**, you choose which ally | It's the point of the "last creature" fights |
| **Ally fights: suggest / Enter to accept** | **Yes**, the simple version | Core to how the Citadel feels |
| **Losing** | Retry that fight (works like a checkpoint) | Simplest version of the save design |
| **Left out of the MVP** | Catching, levelling, items, overworld walking, field-power puzzles, saving to disk | Each can be added later without rebuilding |
| **Tech** | Keep Python, with characters, creatures, moves and dialogue in **data files** | Keeps all the "values" editable without touching code |
| **Where it's built** | **Decided:** a new `game/` folder on `master`. The prototypes stay as they are in `prototype/` | Keeps the experiments available for reference |

### 10.2 What the MVP does, and the calls made while building it

It's in `game/` (`python -m game`). All of these are defaults that can change:

**Creatures (placeholder cast, one per nature).** Each has four moves: an attack of its own nature, a plain attack that never misses, and two others.

| Nature | Creature | Villains' dark version | Its other two moves |
|---|---|---|---|
| Wave | Ripplefin | Murkfin | Bubble Guard (guard), Rest (heal) |
| Flame | Emberkit | Ashkit | Kindle (power up), Smokescreen (lower accuracy) |
| Root | Bramblehog | Blighthog | Take Root (heal), Thorn Guard (guard) |
| Breeze | Gustwing | Direwing | Tailwind (power up), Dust Devil (lower accuracy) |
| Soil | Loamkin | Gravelkin | Harden (guard), Mud Shot (lower accuracy) |
| Lightning | Nimbleat | Gloombleat | Charge Up (power up), Flash (lower accuracy) |

- **Hybrids** (one per hero): Squallhorn, Scaldfin, Briarback, Galewood, Dustwhirl, Fulgurite (each named for the body it has: your sweetheart's creature). A hybrid first looks like an ordinary dark creature of the nature that beats you. Once you've chosen who faces it, it shifts to whichever of its two forms does best against that creature, and shifts again whenever you send in someone new.
- **Nemeses got first names** (their old friends wouldn't use the title): Sable (Wavemaster Sable), Varek (the Ash King), Nettle (the Blight Witch), Corvin (the Gale Tyrant), Dorn (the Iron Baron), Vesper (the Thunder Duchess).
- **A light version of levelling.** Your creature gains a level for every Master beaten (a 4% boost each), and your allies keep pace. This was the simplest way to keep later fights fair. Full levelling is still to come.
- **Losing to a Master:** try again, or let an ally you've already recruited take the fight (they suggest moves, you decide). If an ally wins it, the Master's comment is about your company instead.
- **Masters' comments** pick from eight reasons you won: a narrow escape, a very fast win, winning against a bad match-up, good guarding, relying on plain attacks, fighting through lowered accuracy, a good match-up, or none of those.
- **Hints at the mystery** come from the second and fourth Masters you recruit.
- **The Citadel.** On each floor the ally whose nemesis it is fights first. When a creature faints you choose who steps in, and when the hidden sixth creature appears you choose who faces it. The menu shows each creature's health and how its nature fares. Health and limited moves carry over between floors.
- **Your own creature can step in on lower floors,** but if it has fainted when you reach the top, you can't face your nemesis.
- **Losing a floor:** retry it, go back down a floor, or start the Citadel again fully rested. These stand in for the checkpoints in section 8.
- **The final floor:** you fight your nemesis's first creature alone. For the hybrid, anyone can step in.
- **Pictures:** HD art as real pixels (Sixel) where the terminal supports it, otherwise the same art at retro resolution as coloured text blocks. The game detects which.
- **Everything editable is in `game/data/`:** the element chart, creatures and moves, heroes (names, looks, lines), all story text with `{placeholders}` per hero, and the balance numbers.

**Balance** (from `python -m game.sim`, a careful player):
- Master fights average about 95%, 86%, 76%, 64% and 50% wins from first to last, when fought alone. With the best ally stepping in after a loss, nearly all are winnable.
- It varies a lot by hero, because the creatures differ. The hardest single match-ups: Bram's Loamkin against Marisol's Ripplefin (about 13% alone) and Soren's Gustwing against Willow's Bramblehog (about 20%). Those fights more or less need an ally. *(Open: even these out, or keep them as "bring a friend" fights?)*
- A sensible party clears the Citadel about 80% of the time per attempt, with about three creatures still standing.

*(Section 10.2 describes the first version. Section 10.3 is what the game does now.)*

### 10.3 The full journey: what was added, and the calls made

*(Section 10.4 replaced several of these rules: befriending, who fights, experience, borders, saving, and the Citadel.)*

**Two ways to play, from the title screen**
- **The full journey:** home land, five lands, the Citadel. Progress is saved.
- **A quick taste** (about ten minutes): one Master, one Citadel floor and the top, one creature each, no walking. It's the first version in miniature, kept for quick feedback.

**Eighteen creatures: three per nature.** Each nature has its starter, a quick one and a sturdy one. Villains use dark versions with their own names.

| Nature | Starter | Quick | Sturdy |
|---|---|---|---|
| Wave | Ripplefin | Glidefin | Shellby |
| Flame | Emberkit | Flaremoth | Coalback |
| Root | Bramblehog | Twigtail | Stumpkin |
| Breeze | Gustwing | Whirlet | Driftpuff |
| Soil | Loamkin | Dusthop | Pebblit |
| Lightning | Nimbleat | Flashfly | Rumblehoof |

- Quick creatures have a weaker attack that always strikes first. Sturdy ones learn a heavy attack that often misses.
- **Levels and experience.** Creatures learn their third and fourth moves as they grow. The whole team shares experience from a fight; the one in the fight gets a full share.
- **Teams of up to five** (the world's own limit). Until there are more kinds of creature, a team can hold two of the same kind.

**Walking the lands**
- Each land is a map built from a fixed seed: a road west to east, a town with an inn and a market, clearings of long growth where wild creatures roam, a hidden nook, and a border gate.
- **Home comes first.** Its wild creatures are all your own nature, so it's where you build a team.
- **In other lands** most wild creatures are that land's nature. They'll fight (good for experience) but never join. About one in four is a stray of your own nature.
- **Befriending:** in a wild fight you can reach out to a creature of your nature. The weaker it is, the likelier it accepts; a lure helps.
- **The Master** appears when you get about three-quarters of the way along the road. If you lose, you can fall back (you return to where you last rested, healed) or let a companion's team try. A beaten Master opens the border gate. Borders are one-way.
- **Resting** at the inn heals everyone, brings the wild creatures back, changes the weather and saves. Losing a wild fight sends you back to your last rest, with nothing lost.

**The satchel** holds eight bundles of up to three: remedies (heal 40%), tonics (restore move uses), charms (power up the next attack), lures. Nothing revives a fainted creature except rest. Coins come from Masters and caches; herbs and shards can be sold.

**Gifts** (yours from the start, the others as Masters join)

| Hero | Gift | In the game |
|---|---|---|
| Marisol | Navigator | Hidden ways through to a cache in each land become passable |
| Kael | Forgemaster | Forge two Rift shards into a charm, from your pack |
| Willow | Herbalist | Every herb you pick becomes a remedy |
| Soren | Lookout | A warning just before the Master appears |
| Bram | Campbuilder | Once per land, make camp anywhere: a full rest and a save |
| Juno | Storm-reader | Tells you the day's weather |

- **Weather:** most days one nature is favoured and its attacks hit 15% harder. It applies whether or not Juno is there to tell you.

**The Citadel**
- The night before, companions' creatures are brought up to your best creature's level.
- **Nemesis teams grow as you climb.** The first floor's nemesis has one dark creature of their old friend's nature, the second has two, and so on up to five on the fifth floor. Each then brings out the hidden extra of the nature that beats it. So the opening floor is a quick shock, and the full "five and one more" of the story is what you meet just before the top.
- **The top floor** is your own nemesis: three dark creatures of your nature, which your team faces alone, then the hybrid, which anyone can face. *(Kept at three because nobody can step in for you there. Open question below.)*
- You choose **whose team** steps in. Inside a fight, that master's creatures can be swapped as usual.
- **Blocked ways** between floors: fire, dry vines, a broken bridge, smoke, a pit, a dead machine. Each needed one nature's power. *(Replaced by the floors you walk through: 6.4.)*
- **Checkpoints:** the journey is saved at the start of every floor. After losing a floor you can retry it or go back down to an earlier one.
- If the party isn't as strong as expected, the Citadel's creatures are scaled down to match, so nobody arrives unable to win.

**Balance** (from `python -m game.sim`; a careful player with the expected team and no items)
- Masters: 4, 4, 3, 3, 2 creatures at levels 7, 10, 11, 14, 14. Later Masters have fewer creatures because their nature already has the upper hand.
- Beating each Master alone averages roughly 92%, 87%, 73%, 61% and 53%, first to last. It still varies a lot by hero.
- The Citadel: nemesis creatures at level 18, the hidden extra at 19, your own nemesis's three at 16, the hybrid at 21. Cleared about 85% of the time per attempt.
- The five floors are almost never lost outright, since six teams can step in. What they do is wear the party down. Nearly every failed attempt ends on the top floor, usually because the hero's own team was spent on the way up. The game says so twice: the Masters offer to carry the climb before you go in, and if you lose at the top with a worn team it points you back down.

### 10.4 The rework: training, befriending and a fixed Citadel

Decided together after the first full journey. These replace the matching rules in 10.3.

**Befriending**
- A wild creature will only join **a master of its own nature** who is in your party and has room (five each). Before a land's Master joins you, its creatures can only be fought for experience; afterwards that Master can take them in.
- Weaken it, then **offer a lure**. The nearer it is to fainting and the tastier the lure, the likelier it accepts, with luck involved. It's healed when it joins. A refused lure is gone.
- **Lures** come in one kind per nature and three grades (Plain, Sweet, Rich), each costing more. A land's market sells the lures for that land's creatures. You set out with three Plain lures for your own kind.

**Fighting and growing**
- **Anyone in your party can take a fight.** Meeting a wild creature or a Master, you choose whose team goes in.
  - *(Added later:)* **A wild creature, anyone can fend off:** TEAM can hand the fight to a companion (it uses your turn), and if the team fighting is knocked out, anyone still standing steps in; it's lost only when the whole party is down.
  - **A land's Master is a duel:** whoever takes it on fights it alone, swapping only among their own creatures. After a loss, another of you can take it on, as a new duel.
- **Only creatures that took part in a fight earn experience** from it, and only if they're still standing at the end. Each one that did gets the full amount. *(So sending a weak creature in first and swapping it out trains it, as in the classics.)*
- **Wild creatures in lands you've passed grow** as your journey goes on, so going back is still worth it.
- **Borders open both ways.** You can always walk back along the road.
- Companions are no longer brought up to your level the night before the Citadel. They are as strong as you've made them.

**Masters** have 1, 2, 3, 4 and 5 creatures, first to last, mirroring the Citadel. They join with exactly that team.

**A healing touch.** Each master can bring one of their own creatures back from passing out, at half its health, twice between rests. It doesn't heal a creature that's still standing (remedies do that), and can't be used mid-fight. An elixir restores one master's touches.

**Lands**
- Each nature lays its land out its own way (one builder, different bones): Tidewell's sea channels and bridges, Ember Peaks' switchbacks and lava rivers, Thornwood's narrow winding paths and looping side trail, Skyreach's chasms of sky and rope bridges to ledges, Stonehollow's wide canyon floor and side canyons, Stormcrag's open plateau of rock spires. The road always runs west to east, the town comes before the Master, and every clearing can be walked to.
- Wild creatures are only ever of their land's own nature.
- Crossing a land's border needs no confirming (the way back is always open); only the Citadel's gate warns, since there's no way back out.
- A beaten Master hands over five Sweet lures for their land's creatures; if the satchel is full you can throw something out to make room.

**Saves**
- Made on arriving somewhere new, resting (the inn, or Bram's camp), a Master joining, and reaching each Citadel floor. Every save is kept, in the order it was made.
- Going back is a timeline, the latest save first (it is save 1): one dot per save, coloured by place, bigger for arrivals, Masters joining and floors. Left / Right step a save, Up / Down jump a place. From the title screen, or after losing a Citadel floor.
- Going back deletes nothing. Playing on from an old save adds new saves at the end; a small arrow marks where you went back. "Carry on" continues from wherever you last saved or went back to.
- One journey per hero, each in its own file, so several people can play side by side. Beginning again as a hero who already has a journey replaces only that one, after asking. A finished journey keeps its saves. The single journey saved before this is moved into its hero's place (the old file kept as journey-old.json).

**The Citadel**
- **Fixed levels.** It doesn't adjust to you. Train well and you match it; rush and you're behind.
- **No rest and no way out.** If you can't win, go back to an earlier save and prepare better.
- **A warning at the border.** If the party plainly isn't ready, your latest companion says so strongly; if it's borderline or anyone is hurt, they say there'll be no resting inside; otherwise nothing. You can always go in anyway.
- **Team sizes:** floors one to five have 1, 2, 3, 4, 5 creatures, each followed by the one more. Your nemesis at the top has five, then the hybrid. Levels are about the same throughout; it's the numbers that grow.
- **The matching hero goes first.** Whatever a nemesis sends out, their old friend must be the first to meet it, with **any creature of theirs they like**: each time a new one comes out, you choose which of that hero's creatures faces it. Once one of that hero's creatures has fallen to it, anyone may step in, and from then on you can hand the fight to a companion whenever you like (it uses your turn, as any swap does). The same holds at the top, for you. The exception is the one more and the hybrid: you see those before you choose.
- **Between floors** you can use your satchel and your healing touches, and look over the teams.

**Battles** show just a health bar under each creature; INFO (with the moves) shows the full cards, names, levels, health, and how the two natures fare, without using your turn.

**Numbers still to choose** (provisional values are in `game/data/tuning.json`)
- **Levels:** each level adds 7% to a creature's health, attack and defence (speed is the species' own). So a level is worth something: four levels behind in an even matchup you win about one fight in five, and even a creature whose nature has the edge loses once it's twelve levels behind. It used to be 4% to health and attack only, and a strong matchup beat any level gap in the game (a level-5 creature beat a level-17 one).
- Master levels 7, 9, 10, 12, 13 (lowered from 7, 9, 11, 13, 14 when levels started to count, which keeps the journey's win rates where they were). The first three Masters fall to almost anyone; the last two (four and five creatures of natures that have the edge on you) are rarely beaten with your own team but reliably beaten by the companion whose nature suits.
- Citadel levels: floors 16, the one more 17, your nemesis 17, the hybrid 18. Now training shows: a party at level 16 with four creatures each clears it in one climb almost every time, at level 15 about 83%, at level 14 about 20%; with three each, about 27% at level 16 and 84% at level 17. (Before levels counted, it was cleared every time at any of these.)
- The quick taste's Master: level 14 against your 12 (it was 18 when levels mattered less).
- **Pooling:** a Master who joins pools what they have: Kael a Charm and two Rift shards, Willow three Remedies, Bram an Elixir, Juno two Tonics; Marisol and Soren (whose talents are nothing you can carry) money only. The gift's shop worth comes out of the money they'd have given (30, 40, 50, 60 or 70 coins by when they join), never below 10. Their five Sweet lures stay. Each companion's pack adds two bundles to what you can carry: 8 alone, 18 with all five.
- In the lands, a wild creature that bumps into one of your companions attacks, as it would you.
- Lure prices 6, 12, 20 coins. You start with 20 coins, two Remedies and three Plain lures for your own kind; Masters pay 30 to 70; each land has four spots of coins to find (5 to 10 each, plus a coin for each land so far) and a cache that holds 15.
- Healing: two touches each between rests, each bringing a creature back from passing out at half health.

### 10.5 The story and the titles, as they now stand

**Masters.** Someone who has mastered their nature is a Master of it: Wavemaster, Flamemaster, Rootmaster, Breezemaster, Soilmaster, Lightningmaster. Each land is kept by one (the six heroes). The six in the Citadel carry the same titles ("Flamemaster Varek"); the old villain titles (the Ash King and the rest) are gone. Your sweetheart is **Master of the Citadel**, which belongs to no land. She earned it the long way.

**Words.** They are "creatures", and the person a creature follows is its "master" (not "trainer"). "Master" with a capital is the title.

**Her creature** is a different kind from the one your companion of the same nature keeps, so the two never look alike: Levin's Rumblehoof, Coral's Glidefin, Flint's Coalback, Linnea's Stumpkin, Wren's Whirlet, Garrick's Pebblit. The nemesis's hybrid has that body, and so does the couple's own young one at the wedding.

**What everyone knows.** Nothing is forbidden. People simply found that only creatures of their own nature would ever join them, and that a sixth never lasted: five of a kind already strain against each other. So everyone keeps to one nature and stops at five.

**The secret.** Both "impossible" things work if you do them together. A sixth of a *stronger* nature keeps the other five in line. (Like a house full of brothers that a sister changes.) What nobody but the six knows is *how*: a creature will never follow a master of another nature, but a creature of the nature that dominates yours is drawn to a full five of the nature it dominates, its natural complement, the way opposites attract. It follows them, not you, and keeps them in line. Out in the lands the pull is too faint to notice; on the Rift, which strengthens every bond, it holds. Two creatures drawn together like that and raised side by side can have young that carry both natures: the hybrid (the nemesis's creature and the sweetheart's), and the gentle one at the wedding. You and your sweetheart are opposites drawn together too.

**How it's told.** Only your sweetheart ever explains it. On the first floor the ally can't believe it and asks how; the Master won't say. On each later floor that ally reacts in their own words. At the top, the hybrid is shown to be one creature with two natures, half of it from the nemesis's creature. When your nemesis is beaten, you demand to know how; they run. Then your sweetheart tells you all of it, the pull of opposites, the Rift, and the hybrid, and ends: "Opposites. Like us."

**The story**
1. You were to marry the Master of the Citadel. At dusk a messenger comes running down the road to your home town (played out on the map): the Citadel has fallen to six Masters who answer to nobody, and she's still inside. The one leading them is of your nature, from round here: you know who that is. They hurry on; you leave at first light.
2. You cross five lands. Each land's Master blocks the road, is beaten, hears the news from you and joins you. Each also saw the six pass through, and their own old friend among them, and has a reason of their own to go: rivalry (Marisol), duty (Kael), a word about the trees (Willow), a sulk he blames himself for (Soren), wanting to be sure (Bram), a duel that would be rude to miss (Juno). After winning their floor, each says a word about that old friend.
3. Hints along the way that nothing was taken by force: a Master who knows those gates can't be broken; the gates standing open, nothing burned; doors already unlocked; a beaten nemesis saying "ask yourself who opened the gates".
4. Each floor: a companion's old friend, with one more creature than the floor below, then the one more that shouldn't be possible.
5. The top is the rooftop, at night, under the Rift. A figure waits on the platform at its centre; you take it for your nemesis and demand to know where she is. A smothered laugh. Closer, and it is her, standing free. Your nemesis steps out beside her: she invited them; you're the one who broke in. "What can I say? They're very impressive." (Impressed, not in love.) "I could beat them any day." "We'll see about that." Then five creatures, and the hybrid, bred from the nemesis's strongest creature and hers.
6. Your nemesis promises the secret, then runs up the roof, out of view, and jumps. You run to the edge and shout down to the others what you see: a balcony just below, and your nemesis on it, through a door into the floor below. Gone. (The last fights are on the rooftop, and she is there, standing free, from the moment you arrive.)
7. With the nemesis gone she tells you the rest: she let them show her everything, then watched you climb the tower without any of it, and the secret didn't leave with them. How much she was swept along and how much she was using them is left unsaid; it leans to the second.
8. Everyone turns to leave. She says "Wait." You walk back to her while the others wait at the head of the stairs, and she asks you to stay. You dash back and catch them before they go down.
9. "One minute." You run down after your companions: you're staying, they should go home to their lands, and they're to come back in the spring. "What's in the spring?" "My wedding. Our wedding."
10. The screen goes dark and comes back on exactly the same rooftop, in spring daylight, at the wedding: the couple raised on a platform under a canopy (white gown and veil, black suit and top hat), the five Masters below with their creatures, everyone smiling. Nobody stands behind the couple. At the foot of the steps sits a young hybrid of their two creatures: the same cross the nemesis bred in secret, but bright and gentle. No closing line: the picture says it.

**Eyes.** Every creature has the same kind of eye: dark, with a small highlight. No solid-coloured eyes, glowing eyes or coloured rims: they read as mistakes. A creature that needs a dark head gets a paler face so the eye still shows.

**Sound.** Five looping themes (title, road, battle, Citadel, wedding) and about two dozen effects, all written as notes in `game/engine/sound.py` and turned into sound files on first run. Windows plays them with what it has built in, music and effects together; a Mac with `afplay`, and Linux with `paplay`, `pw-play` or `aplay` (whichever is there and can be heard), music looping in the background and effects over it. With nothing to play on, the game is silent. The Citadel keeps its own theme through its fights; after the last fight there is silence until the wedding. Heard on Windows and on Ubuntu; on a Mac, every sound has been checked to play through with `afplay` (on GitHub's Macs, which have no speakers), but not yet heard.

**The walking map** is drawn at sixteen pixels to a tile in HD, the size classic handheld games used, from small hand-made pixel grids (`game/art/tiles.py`): a person who is plainly a person from all four sides, a house for the inn with its name over the door, a striped market stall, a signpost, a chest, plants, and for each land its own trees or rocks, ground and long growth. The first version was drawn at half that detail and nothing on it could be recognised.

**Dark versions** are not the same drawing in darker colours. Each keeps its black eyes but glares from under heavy lids, loses its blush and its smile, and has changes of its own: barbs for bobbles, thorns for leaves, horns for a curl, spikes on a shell, a splintered crown, a blighted leaf, and so on. Everything added is in the creature's own colours, dulled. Nothing white or bright pink sits on top: that read as stuck on.

**Not in yet:** levelling-up animations or evolutions, more than three kinds of creature per nature, field powers outside the Citadel.

### 10.6 After the full journey: polish and the first release (November 2026)

- **Every move's effect redrawn** in the style described in section 9: three beats (wind-up, crossing, the blow on the target only), outlined shapes, layered by depth. Waves rise between the two creatures and crash onto the target; Magma Burst is a broad spray of molten globs; Flame Dash's flames are behind the charging creature; Thorn Guard and Kindle ring the creature all round. Moves a creature uses on itself stay on it; hindering moves (soot, mud, dazzle...) reach the target's face and land no blow.
- **Lures and coins** (open question 12): you set out with three Plain lures for your own kind, each Master gives five Sweet lures instead of three, and each land has a fourth spot of coins. Wild fights still pay nothing. In the robot's full journeys (one per hero, before and after) parties befriended 153 creatures instead of 135, with the same number of losses; the number of turns moved too much from hero to hero to say whether journeys got shorter.
- **Sound on Mac and Linux**, with the system's own player.
- **Released as 0.9 on GitHub** (a zip of just the game, made by a GitHub workflow when a release is published), with checks on every push on Windows, Mac and Linux. 0.9 rather than 1.0 until the name is checked (open question 1).

---

## 11. Open questions (none are blockers)

1. **The game's name is *Entwined*** (decided). Before a 1.0 release, check the name: a 2014 PlayStation game called *Entwined* exists, so a subtitle may be needed. (0.9 is out on GitHub already.) (The old working title, "Riftbound", is used by Riot Games.)
2. *(Settled: how the villains got a sixth of another nature to follow them: see 5.)*
3. The Root hero's best answer to their hybrid keeps a slight edge, and Flame is a touch weaker overall. Keep, or tune? (see 2.3)
4. Rename the **Obsidian Citadel**? Obsidian is an overused "special material".
5. *(Settled: coins.)*
6. *(Settled: field powers are free, as often as you like.)*
7. *(Settled: there is weather; it turns at every rest, and Juno reads it.)*
8. The real cast names *(keeping the placeholders for now)*.
9. Even out the hardest Master match-ups, or keep them as fights that need an ally? (see 10.2)
10. In text-block mode the game needs a 100 x 37 window, taller than a default terminal (120 x 30). Fine as a fallback, or worth a compact layout?
11. **How hard should the Citadel be?** Its levels are fixed. Since levels started to count (7% a level), training shows: a party at level 16 with four creatures each clears it in one climb almost every time, at level 15 about 83%, at 14 about 20%. Balance is parked for now (the healing touch's revive and healing moves outside fights make it easier).
12. **Coins.** Lures cost coins and wild fights don't pay any. *(Decided: you start with three Plain lures for your own kind, Masters give five Sweet lures instead of three, and each land has a fourth spot of coins to find. Wild fights still don't pay, and the gift's worth still comes out of a Master's money.)*
13. **Training time.** With only fighters earning experience, a full party is a lot of creatures to train. The robot player needs five to ten times as many turns as before. Too long?
14. *(Settled: creatures do earn experience inside the Citadel.)*
15. A team can hold two of the same kind of creature. Keep that, or add more kinds first?
16. Names changed after review: Brann to Flint, Tavi to Levin, Nerys to Coral, Rumblehorn to Rumblehoof, Howlet to Squallet, the six hybrids, and twelve moves that shared names with Pokémon moves. Still flagged, not changed: Nimbleat (hard to read), Driftpuff, Emberkit, Ashkit and Twigtail (close in feel to other series), and the nemeses' titles.

### 11.1 Game name candidates *(themed on the story arc)*

What the name should carry: **friends too alike, turned rivals**; a **sweetheart who's their opposite**; the belief you can bond **only one kind** of creature, broken, then **hybrids**; **which element beats which**; and **strength in joining together**.

| Name | How it ties in |
|---|---|
| **Second Nature** | Everyone has one nature, but the secret is bonding a *second*. The hybrid has two natures in one body. And the everyday meaning: what becomes instinct through training |
| **Natural Rivals** | You and your nemesis are rivals *by nature* (the same element, too alike), and the elements themselves are natural rivals (what beats what) |
| **True Nature** | The reveals: your sweetheart's true feelings, your nemesis's true plan, what creatures can truly do |
| **Nature & Nurture** | You're born with one bond (nature), but the villains' secret is that training can overcome it (nurture) |
| **Of One Nature** | The old belief, "everyone is of one nature", that the story breaks. Ironically, the heroes only win by uniting their different natures |
| **Opposite Natures** | You and your sweetheart, the elements on the wheel, and the hybrid's two forms |
| **Kindred & Contrary** | Kindred: your nemesis, too alike. Contrary: your sweetheart, the opposite |
| **Unnatural** | What the villains do (a second bond, breeding hybrids). Darker in tone |

**Feedback:** *Second Nature* is close, but on its own it doesn't sound like a game, and "Obsidian" is overused.

Closer variants that sound more like games:

| Name | Why |
|---|---|
| **Rival Natures** | Friends turned rivals *because* they share a nature, and the elements are rival natures on the wheel |
| **Natureshift** | Bonding a second nature, and the hybrid shifting between forms |
| **Crossnature** | Crossing natures: the second bond, crossbred hybrids, crossing the lands together |
| **Nature Unbound** | The one-nature law broken, for good (your team) and for ill (the hybrid) |
| **Second Nature: Masters** | Keeps the phrase, and the subtitle makes it read as a game |
| **Second Nature: Rival Bonds** | The same, with the rivalry front and centre |


More variations (round 3):

| Name | Why |
|---|---|
| **Bondbreaker** | The villains break the one-bond law; you and your nemesis broke your friendship; and you break their hold on your sweetheart |
| **Entwined** | The hybrid entwines two natures; the six heroes entwine their fates; and the love story |
| **Twin Natures** | Too-alike rivals, and the hybrid's two forms |
| **Clash of Natures** | Element against element, rival against rival |
| **Second Soul** | A second bond is like a second soul. Close to *Second Nature*, but more like a game |
| **Kindred Rivals** | Your nemesis was your kin |
| **Bound by Nature: Rivals** | Classic title-and-subtitle style |

### Decided so far
- **Game name: *Entwined*.**
- Keep the name **"Masters"** for now.
- Use **your variant of the element wheel**, with realism exceptions (2.3).
- **Element names:** Wave, Flame, Root, Breeze, Soil, Lightning (2.4).
- **Resolution:** HD art with real pixels (Sixel), with a text-block fallback (10.1).
- **MVP lives in `game/` on `master`;** the prototypes stay in `prototype/`.
- **Theoretically winnable, never by breaking the rules:** save points and checkpoints (8).
- **Master gifts, items and the Citadel's floors** are built (4.4, 4.5, 6.4).
- No resting inside the Citadel. Healing there comes from what you bring (the satchel), the masters' healing touches, and creatures' own healing moves (6.2).
