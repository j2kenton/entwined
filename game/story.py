"""The journey, start to finish.

Full journey:  title > intro > choose a hero > home land > five lands, each
kept by a Master > the Citadel (five floors, blocked ways, the top) > ending.
Quick taste:   one Master, one Citadel floor and the top, with no walking.

(In the code and the data files the five Masters are still called "lords":
it's what they were called when this was written.)

Everything hero-specific comes from data/heroes.json; every line of text
comes from data/story.json, with {placeholders} filled in for the chosen hero.
"""
import os
import random

from . import rules as R
from . import state as S
from . import world as W
from . import choose
from . import cutscene
from . import floors as FL
from . import heropick
from . import townmap
from . import timeline
from .art import backdrops, creatures, trainers
from .battle import Battle, el_colour, sparks
from .engine import sound
from .engine.canvas import Canvas, darker, draw_mini, draw_text, mini_width, mix, text_width
from .engine.ui import DIM, GOLD, GREY, INNER, WHITE, wrap

STORY = R.load("story")
T = R.TUNING
PRONOUNS = {"f": ("she", "her", "her"), "m": ("he", "him", "his")}
COUNT = ["none", "one", "two", "three", "four", "five"]
class Stage:
    """A story picture: a backdrop with up to three figures standing on it."""

    def __init__(self, ui, backdrop, branded=False):
        self.ui = ui
        self.kind = backdrop
        self.branded = branded
        self.cv = None
        self.show()

    def show(self, *figures):
        """figures: ("trainer", look) or ("creature", species id)."""
        s = self.ui.S
        cv = backdrops.backdrop(self.kind, s, platforms=False).copy()
        spots = {0: [], 1: [50], 2: [28, 72], 3: [20, 50, 80]}[len(figures)]
        for i, ((kind, what), x) in enumerate(zip(figures, spots)):
            flip = len(figures) > 1 and i == len(figures) - 1
            cv.ellipse(x, 57, 11, 1.4, darker(cv.get(x, 58) or (40, 40, 40), 0.7))
            if kind == "trainer":
                trainers.sprite(what, s, flip=flip).blit(cv, int(x * s), int(57 * s))
            else:
                spr = creatures.frames(what, "normal", None, s, 30)[0]
                (spr.flipped() if not flip else spr).blit(cv, int(x * s), int(57 * s))
        if self.branded:
            title, subtitle = "ENTWINED", "MASTERS OF THE RIFT"
            shadow = (20, 10, 30)
            draw_text(cv, (cv.lw - text_width(title) * 2) // 2, 18, title,
                      (255, 214, 120), shadow=shadow, size=2)
            draw_mini(cv, (cv.lw - mini_width(subtitle)) // 2, 35, subtitle,
                      (255, 230, 180), shadow=shadow)
        self.cv = cv

    def draw(self):
        return self.cv


class Game:
    def __init__(self, ui, rng=None, save_dir=None):
        self.ui = ui
        self.rng = rng or random.Random()
        self.save_dir = save_dir   # where the journeys are kept (the usual place if None)
        ui.quit_note = self.quit_note
        self.st = None
        self.trial = False
        self.journal = None        # every save of the journey
        self.entry = None          # which border you last came through ("west" / "east")
        self.pilot = None          # tests: a function (world) -> key, to walk the maps
        self.news = False          # a new journey: the news is still to reach you, at home

    # =====================================================================
    # Text
    # =====================================================================
    def fmt(self, text, **extra):
        ctx = dict(self.ctx)
        ctx.update(extra)
        return text.format(**ctx)

    def setup(self, st):
        """Point the game at a journey (new or loaded)."""
        self.st = st
        self.hero = st.hero
        self.hero_data = h = R.HEROES[st.hero]
        ctx = {}

        def who(prefix, sex):
            for k, v in zip(("they", "them", "their"), PRONOUNS[sex]):
                ctx["%s_%s" % (prefix, k)] = v
                ctx["%s_%s" % (prefix.capitalize(), k)] = v.capitalize()
        who("hero", h["sex"])
        who("nem", h["sex"])
        ctx["nem_man"] = "woman" if h["sex"] == "f" else "man"
        ctx["sw_theirs"] = "his" if h["sex"] == "f" else "hers"
        who("sw", "m" if h["sex"] == "f" else "f")
        beater = R.beater_of(st.hero)
        ctx.update(hero=h["name"], land=h["land"], folk=h["folk"], element=R.el_name(st.hero),
                   creature=R.SPECIES[st.partner]["name"],
                   nemesis=h["nemesis"]["name"], nem_first=h["nemesis"]["first"],
                   sweetheart=h["sweetheart"]["name"], sw_element=R.el_name(beater),
                   beater=R.el_name(beater), Beater=R.el_name(beater),
                   hybrid=R.CREATURES["hybrid"]["names"][st.hero],
                   sw_creature=R.SPECIES[h["sweetheart"]["creature"]]["name"])
        self.ctx = ctx

    no_save = False                # previews started from the command line don't touch your save

    def quit_note(self):
        """For the leave prompt: would anything be lost, and when was the journey last saved?"""
        import time as _time
        q = STORY["quit"]
        if self.st is None or self.journal is None:
            return q["nothing"]
        if self.trial:
            return q["trial"]
        if not self.journal.path:
            return q["not_kept"]
        if self.journal.current is None or not self.journal.saves:
            return q["none_yet"]
        last = self.journal.saves[self.journal.current]
        when = last.get("when")
        if not when:
            ago = ""
        else:
            mins = int((_time.time() - when) // 60)
            ago = ("just now" if mins < 1 else "a minute ago" if mins == 1 else "%d minutes ago" % mins if mins < 60
                   else "over an hour ago")
        what = timeline.happened(last).lower()
        if S._same(last["state"], self.st.to_dict()):
            return q["safe"].format(ago=(" " + ago) if ago else "")
        return q["since"].format(ago=(" " + ago) if ago else "", what=what)

    def save(self, what):
        """Save the journey as it is now. `what`: what just happened (see timeline.happened)."""
        self.journal.put(self.st, what)

    def speaker(self, who, **alt):
        if who == "narr":
            return None
        if who == "hero":
            return self.st.me.speaker
        if who in alt:
            return alt[who]
        if who == "nemesis":
            return self.villain(self.hero)
        if who == "sweetheart":
            return (self.hero_data["sweetheart"]["name"].upper(), el_colour(R.beater_of(self.hero)))
        if who == "messenger":
            return ("MESSENGER", (214, 204, 186))
        raise KeyError(who)

    def villain(self, element):
        n = R.HEROES[element]["nemesis"]
        return (n["first"].upper(), mix(el_colour(element), (255, 60, 90), 0.55))

    def figures(self, names):
        out = []
        for n in names:
            if n == "hero":
                out.append(("trainer", self.hero_data["look"]))
            elif n == "nemesis":
                out.append(("trainer", self.hero_data["nemesis"]["look"]))
            elif n == "sweetheart":
                out.append(("trainer", self.hero_data["sweetheart"]["look"]))
            elif n == "creature":
                out.append(("creature", self.st.partner))
            elif n in ("ally", "ally2") and self.st.allies:        # the last to join, and the first
                out.append(("trainer", self.st.allies[-1 if n == "ally" else 0].data["look"]))
        return out

    def play(self, key, stage=None, battle=None, speakers=None, draw=None, **extra):
        """Run a list of story lines, on a Stage, inside a Battle, or over any picture (draw)."""
        speakers = speakers or {}
        for entry in (STORY[key] if isinstance(key, str) else key):
            if entry[0].startswith("@"):               # a scene's stage directions: only the words, here
                continue
            who, text = entry[0], self.fmt(entry[1], **extra)
            sp = self.speaker(who, **speakers)
            if draw:
                self.ui.say(draw, text, speaker=sp)
            elif battle:
                battle.say(text, speaker=sp, wait=True)
            else:
                if len(entry) > 2 and isinstance(entry[2], str):
                    stage.cv = self.shot(entry[2])                 # a wide view, named in the story file
                elif len(entry) > 2:
                    stage.show(*self.figures(entry[2]))
                self.ui.say(stage.draw, text, speaker=sp)

    def shot(self, name):
        """A wide view of the Citadel's roof at night: the platform in the middle,
        you coming up from the stairs, and whoever is waiting.
        roof:far   someone on the platform, only a shape in the dark
        roof:near  you've come closer: it's your sweetheart
        roof:all   and your nemesis has stepped out beside them"""
        shots = getattr(self, "_shots", None)
        if shots is None:
            shots = self._shots = {}
        key = (name, self.hero, self.ui.S)
        if key not in shots:
            hero_x, lit, both = {"roof:far": (9, False, False), "roof:near": (31, True, False), "roof:all": (31, True, True)}[name]
            s = self.ui.S
            h = self.hero_data
            cv = backdrops.backdrop("roof_dais", s, platforms=False).copy()
            her = trainers.small(h["sweetheart"]["look"], s, 0.46, flip=True)
            if not lit:
                her = her.silhouette((10, 6, 20))
            her.blit(cv, int(49 * s), int(45.5 * s))
            if both:
                trainers.small(h["nemesis"]["look"], s, 0.46, flip=True).blit(cv, int(61 * s), int(45.5 * s))
            trainers.small(h["look"], s, 0.5).blit(cv, int(hero_x * s), int(58 * s))
            shots[key] = cv
        return shots[key]

    def ask(self, draw, question, options, start=0, tag=None):
        """A plain question with a few answers. Returns the index picked. A long question wraps onto a second line."""
        lines = wrap(question, INNER - 4)
        head = [[(WHITE, "  " + line)] for line in lines[:2]] if len(lines) > 1 else [(WHITE, "  " + question)]
        return self.ui.menu(draw, head, [[(WHITE, o)] for o in options], cols=1, start=start, tag=tag)

    def voice(self, element):
        """How a gift's owner speaks up: by name if an ally, as narration if it's you."""
        m = next(m for m in self.st.party if m.element == element)
        return None if m.is_hero else m.speaker

    def said_by(self, element):
        """Who says a gift's line out loud: its owner, ally or you."""
        return next(m for m in self.st.party if m.element == element).speaker

    def chat(self, draw, lines, voice, **extra):
        """A townsperson's line, or a few lines back and forth with you."""
        for who, text in ([["folk", lines]] if isinstance(lines, str) else lines):
            self.ui.say(draw, self.fmt(text, **extra), speaker=voice if who == "folk" else self.speaker(who))

    # =====================================================================
    # Shortcuts for testers (`play --test`, then T)
    # =====================================================================
    tester_who = 0                 # which line of "Applies to" is chosen

    def tester_options(self):
        """The tester's dials: (label, current value, lower, raise) for each line.
        One thing at a time, for one trainer or everyone, up or down."""
        st = self.st
        if st is None:
            nothing = lambda: None
            return [("Nothing yet", "start or carry on a journey first", nothing, nothing)]
        b = self.ui.battle
        foe = b.enemy.mon if (b and b.enemy.on and b.enemy.mon.alive) else None
        targets = [("Everyone", [mon for m in st.party for mon in m.team], list(st.party))]
        targets += [(m.name, m.team, [m]) for m in st.party]
        if foe:
            targets.append(("The creature facing you", [foe], []))
        self.tester_who %= len(targets)
        name, mons, members = targets[self.tester_who]
        cap = T["level_cap"]
        uses = T["heal"]["uses"]
        steps = (0.0, 0.01, 0.25, 0.5, 0.75, 1.0)          # fainted, a sliver, then quarters

        def bars():
            if b:
                for side in (b.enemy, b.player):
                    if side.on:
                        side.hp_target = side.mon.ratio

        def who(d):
            self.tester_who = (self.tester_who + d) % len(targets)

        def level(d):
            for mon in mons:
                mon.set_level(max(1, min(cap, mon.level + d)))
            bars()

        def health(d):
            now = sum(mon.ratio for mon in mons) / len(mons)
            at = 0 if now <= 0 else 1 if now < 0.13 else 2 if now < 0.375 else 3 if now < 0.625 else 4 if now < 0.875 else 5
            goal = steps[max(0, min(len(steps) - 1, at + d))]
            for mon in mons:
                hp = int(round(mon.max_hp * goal))
                if goal > 0:
                    hp = max(1, hp)
                # a creature in the middle of a fight can be left with a sliver, never dropped where it stands
                if b and mon in (b.enemy.mon, b.player.mon) and (b.enemy.on or b.player.on):
                    hp = max(1, hp)
                mon.hp = hp
                if goal >= 1.0:
                    mon.restore()
            bars()

        def touches(d):
            for m in members:
                m.heals = max(0, min(uses, m.heals + d))

        def coins(d):
            st.coins = max(0, st.coins + d * 50)

        def satchel(d):
            if d < 0:
                st.bag = {}
                return
            st.bag = dict(st.bag, remedy=3, tonic=3, elixir=3, charm=3)
            for el in dict.fromkeys([st.land() if st.stage <= 5 else st.hero, st.hero]):
                st.add("lure_%s_3" % el, 3)

        lv = sorted(mon.level for mon in mons)
        level_now = "level %d" % lv[0] if lv[0] == lv[-1] else "levels %d to %d" % (lv[0], lv[-1])
        down = sum(1 for mon in mons if not mon.alive)
        health_now = "%d%%" % round(100 * sum(mon.ratio for mon in mons) / len(mons))
        if down:
            health_now += "  (%d fainted)" % down
        rows = [("Applies to", name, lambda: who(-1), lambda: who(1)),
                ("Level", level_now + "   (one at a time)", lambda: level(-1), lambda: level(1)),
                ("Health", health_now, lambda: health(-1), lambda: health(1))]
        if members:
            t = sorted(m.heals for m in members)
            rows.append(("Healing touches", ("%d of %d" % (t[0], uses)) if t[0] == t[-1] else "%d to %d of %d" % (t[0], t[-1], uses),
                         lambda: touches(-1), lambda: touches(1)))
        rows += [("Coins", "%d   (50 at a time)" % st.coins, lambda: coins(-1), lambda: coins(1)),
                 ("Satchel", "%d of %d bundles   (Left empties, Right fills)" % (st.slots_used(), st.slots),
                  lambda: satchel(-1), lambda: satchel(1))]
        return rows

    # =====================================================================
    # Title, intro, choosing a hero
    # =====================================================================
    def title_menu(self):
        st = Stage(self.ui, "title", branded=True)
        sound.music("title")
        m = STORY["menu"]
        journeys = S.journeys(self.save_dir)
        while True:
            keys = ["continue"] if journeys else []
            if any(len(j.saves) > 1 for j in journeys.values()):
                keys.append("earlier")
            keys += ["new", "trial"]
            opts = [[(WHITE, m[k] if k != "continue" or len(journeys) == 1 else m["continue_which"])] for k in keys]

            def desc(i):
                if keys[i] == "continue" and len(journeys) == 1:
                    return [(GREY, "  " + self.journey_line(next(iter(journeys.values()))))]
                if keys[i] == "continue":
                    names = [R.HEROES[el]["name"] for el in R.ORDER if el in journeys]
                    return [(GREY, "  Journeys under way: %s and %s." % (", ".join(names[:-1]), names[-1]))]
                return [(DIM, "  " + m["hint"])]
            head = [(GREY, "  A creature-battling adventure, in your terminal.")]
            if self.ui.display.mode == "blocks":            # the coarse pictures: say there are better ones
                head.append((DIM, "   Retro pictures. For HD, see the README."))
            self.ui.quit_ok = True
            try:
                pick = keys[self.ui.menu(st.draw, head, opts, cols=2 if len(keys) > 3 else 1, desc=desc)]
            finally:
                self.ui.quit_ok = False
            if pick in ("continue", "earlier"):
                journal = self.pick_journey(st.draw, journeys, earlier=pick == "earlier")
                if journal is None:
                    continue
                if pick == "earlier" or journal.finished:   # a finished journey: back to one of its saves
                    i = self.choose_point(journal)
                    if i is None:
                        continue
                    journal.go_back(i)
                return "continue", journal
            return pick, journeys

    def journey_line(self, journal):
        """A journey in a line: whose, where, who with, and when it was last played."""
        d = journal.saves[journal.current]["state"]
        where, who = S.describe(d)
        when = S.last_played(journal)
        if journal.finished:
            return "%s: journey's end. Go back to any of its saves.%s" % (
                R.HEROES[d["hero"]]["name"], "  Last played %s." % when if when else "")
        return "%s: %s, %s.%s" % (R.HEROES[d["hero"]]["name"], where, who, "  Last played %s." % when if when else "")

    def pick_journey(self, draw, journeys, earlier=False):
        """Whose journey: skipped when there's only one. Returns a Journal, or None."""
        els = [el for el in R.ORDER if el in journeys and (not earlier or len(journeys[el].saves) > 1)]
        if len(els) == 1:
            return journeys[els[0]]
        cells = []
        for el in els:
            j = journeys[el]
            where = "journey's end" if j.finished else S.describe(j.saves[j.current]["state"])[0]
            cells.append([(el_colour(el), R.HEROES[el]["name"].upper().ljust(9)), (GREY, where)])
        cells.append([(GREY, "Back")])
        i = self.ui.menu(draw, [(GREY, "  " + STORY["menu"]["which"])], cells, cols=3, col_width=32,
                         desc=lambda i: [(GREY, "  " + (self.journey_line(journeys[els[i]]) if i < len(els) else "Go back."))],
                         tag=("journey", els))
        return journeys[els[i]] if i < len(els) else None

    def choose_point(self, journal, start=None):
        """Pick a save to go back to, on the timeline. Returns its number, or None."""
        return timeline.choose(self.ui, journal, STORY["menu"]["earlier_ask"], start=start,
                               tag=("point", journal))

    def load_point(self, i):
        """Go back to a save. (What it cost you to learn better isn't forgotten.)"""
        old = self.st
        st = self.journal.get(i)
        st.losses, st.turns = old.losses, old.turns
        self.journal.go_back(i)
        self.setup(st)

    def intro(self):
        st = Stage(self.ui, "title")
        for who, text in STORY["intro"]:
            self.ui.say(st.draw, text)

    def choose_hero(self):
        """Each hero and the creature they start with, as a pair (see heropick).
        Returns (hero element, creature species)."""
        return heropick.pick(self.ui, STORY["choose_hero"])

    # =====================================================================
    # Walking the lands
    # =====================================================================
    def explore(self):
        while self.st.stage <= 5:
            self.land_loop()

    def spawn_wild(self, world):
        st = self.st
        land = world.land
        # lands you've already passed keep pace with you: their wild creatures grow as you go on
        lo, hi = T["wild_levels"][min(5, max(st.stage, st.reached - 1))]
        spots = [p for p in land.habitat if p != (world.x, world.y)]
        self.rng.shuffle(spots)
        world.wild = []
        for x, y in spots[:7]:
            sid = self.rng.choice(R.CREATURES["by_element"][land.element])     # each land's own creatures only
            world.wild.append(W.Wild(x, y, R.Mon(sid, self.rng.randint(lo, hi))))

    def new_day(self, world, what):
        """A rest: everyone heals, the wild fills up again, the weather turns. Then a save."""
        st = self.st
        st.rest()
        st.weather = self.rng.choice(R.ORDER + [None, None])
        self.spawn_wild(world)
        self.save(what)

    def night(self, world, waking=False):
        """The screen going dark (or, waking, light again) over about half a second."""
        from .engine.canvas import mix
        ui = self.ui
        if not waking:
            sound.fx("rest")
        steps = 12
        for i in range(steps + (8 if not waking else 0)):
            t = min(1.0, (i + 1) / steps)
            dark = 1 - t if waking else t
            cv = world.draw()
            if cv is not None and dark > 0:
                cv = cv.copy()
                for row in cv.px:
                    for x, c in enumerate(row):
                        if c is not None:
                            row[x] = mix(c, (0, 0, 0), dark)
            ui.frame(cv, [])

    # ----- tips: each once a journey, at the moment it's useful -----
    def tip_line(self, key, **extra):
        """A tip in words: said by your latest companion if you have one, otherwise told plainly.
        Returns (text, speaker)."""
        st = self.st
        if st.allies and key in STORY["tips_ally"]:
            return self.fmt(STORY["tips_ally"][key], **extra), st.allies[-1].speaker
        return self.fmt(STORY["tips"][key], **extra), None

    def tip(self, key, draw, text=None, speaker=None):
        st = self.st
        if self.trial or key in st.tips:
            return False
        st.tips.append(key)
        text, speaker = self.tip_line(key) if text is None else (self.fmt(text), speaker)
        self.ui.say(draw, text, speaker=speaker)
        return True

    def battle_tip(self, b, key, **extra):
        """For the fight on screen (see Battle.tip)."""
        st = self.st
        if self.trial or key in st.tips:
            return
        st.tips.append(key)
        text, speaker = self.tip_line(key, **extra)
        b.say(text, speaker=speaker, wait=True)

    def road_tips(self, world, won=False, team_size=1):
        """After a fight, back on the road: what you might not know you can do."""
        st = self.st
        t = STORY["tips"]
        if won and team_size > 1:
            self.tip("training", world.draw)
        down = any(not c.alive for p in st.party for c in p.team if p.heals > 0)
        if down:
            self.tip("touch", world.draw)
        door = world.land.inn_door
        far = abs(world.x - door[0]) + abs(world.y - door[1]) > 14
        worn = sum(1 for p in st.party for c in p.team if not c.alive or c.ratio < 0.5) >= max(1, len(st.party))
        if st.has("soil") and far and worn and not st.here.get("camp_used"):
            if self.voice("soil"):
                self.tip("camp", world.draw, t["camp"], speaker=self.voice("soil"))
            else:
                self.tip("camp", world.draw, t["camp_you"])
        if st.has("flame") and st.bag.get("shard", 0) >= 2:
            if self.voice("flame"):
                self.tip("forge", world.draw, t["forge"], speaker=self.voice("flame"))
            else:
                self.tip("forge", world.draw, t["forge_you"])

    def forecast(self, world):
        st = self.st
        if st.weather and st.has("lightning"):
            self.ui.say(world.draw, STORY["forecast"][st.weather], speaker=self.said_by("lightning"))

    def hud(self, world):
        st = self.st
        land = R.HEROES[world.land.element]
        col = el_colour(world.land.element)

        def rows():
            alive = R.living(st.team)
            lead = alive[0] if alive else st.team[0]
            more = len(st.team) - 1
            bag = ", ".join("%s x%d" % (R.ITEMS[k]["name"], n) for k, n in st.bag.items() if n) or "empty"
            if world.land.home:
                goal = "East is the border. Off the road, wild creatures move in the long growth."
            elif not st.lord_beaten:
                goal = "East of the town, %s may challenge you at any moment. Rest and stock up first." % land["name"]
            else:
                goal = "The border gate stands open, to the east."
            top = [(col, "  " + land["land"].upper()), (GREY, "     Coins: %d" % st.coins)]
            if st.weather and st.has("lightning"):
                top.append((el_colour(st.weather), "     %s weather" % R.el_name(st.weather)))
            return [top,
                    [(WHITE, "  %s" % lead.name), (GREY, "  L%d  %d/%d" % (lead.level, lead.hp, lead.max_hp)),
                     (GREY, ("   and %d more" % more) if more else "")],
                    [(GREY, "  Satchel: " + bag)],
                    [(GREY, "  " + goal)],
                    [(GREY, "  Arrows walk.  Enter talks.  "), (GOLD, "M"),
                     (GREY, ": map, creatures, satchel and healing.")]]
        return rows

    def land_loop(self):
        st, ui = self.st, self.ui
        el = st.land()
        home = st.stage == 0
        lord = R.HEROES[el]
        land = W.Land(el, R.ORDER.index(st.hero) * 100 + st.stage * 7 + 13, home=home)
        first_visit = st.pos is None
        entry, self.entry = self.entry, None
        if first_visit or entry == "west":
            at = land.start
        elif entry == "east":
            at = (land.gate[0] - 1, land.gate[1])
        else:                                          # carrying on: where you rested (the inn, a camp, the border)...
            at = tuple(st.pos)
            if land.tile(*at) not in W.WALKABLE:         # ...unless that spot is no longer open ground: then the inn
                at = st.pos = land.inn_door
        world = W.World(ui, land, self.hero_data["look"], at,
                        navigator=st.has("wave"), gate_open=st.lord_beaten,
                        lord_look=None if st.lord_beaten else lord["look"], picked=st.here["picked"])
        if entry == "east":
            world.facing = "left"
        world.title = lord["land"].upper()
        world.pilot = self.pilot
        world.followers = [m.data["look"] for m in st.allies]      # your companions, in a line behind you
        sound.music("road")
        self.spawn_wild(world)
        rows = self.hud(world)
        extra = dict(lord=lord["name"], land=lord["land"], land_element=R.el_name(el), master=R.el_name(el) + "master")
        for k, v in zip(("they", "them", "their"), PRONOUNS[lord["sex"]]):
            extra["Lord_" + k] = v.capitalize()
            extra["lord_" + k] = v
        if first_visit:                                # reaching a land saves the journey
            st.pos = land.start
            news, self.news = home and self.news, False
            if news:                                   # at dusk, the news reaches you; then night falls
                self.home_news(world)
            self.new_day(world, "begin" if home else "arrive")
            if news:                                   # and in the morning, you set about getting ready
                world.light = None
                self.night(world, waking=True)
                self.play("home", draw=world.draw)
            if not home and not st.lord_beaten:        # who keeps this land, said as you cross into it
                if st.allies:
                    ui.say(world.draw, self.fmt(STORY["arrive_ally"], **extra), speaker=st.allies[-1].speaker)
                else:
                    ui.say(world.draw, self.fmt(STORY["arrive"], **extra), speaker=st.me.speaker)
            self.forecast(world)
        while True:
            ev = world.run(rows, self.rng)
            kind = ev[0]
            if kind == "wild":
                if len(ev) > 2:                        # it bumped into a companion, not you
                    who = st.allies[ev[2]] if ev[2] < len(st.allies) else None
                    if who:
                        ui.say(world.draw, "A wild %s blunders into %s!" % (ev[1].mon.name, who.name), wait=False, hold=24)
                self.wild_battle(world, ev[1])
            elif kind == "lord":
                if not world.lord_seen:
                    self.lord_arrives(world, lord, extra)
                world.lord_seen = True
                if self.lord_encounter(st.stage - 1, el, world):
                    world.lord_look = None
                    world.gate_open = True
                    world.repaint()
                else:
                    world.x, world.y = st.pos
                    world.slide = None
            elif kind == "inn":                        # in through the door; a night passes; out again
                st.pos = land.inn_door
                self.night(world)
                self.new_day(world, "inn")
                world.facing = "down"
                self.night(world, waking=True)
                ui.say(world.draw, STORY["inn_done"], wait=False, hold=40)
                self.forecast(world)
            elif kind == "market":
                self.market(world)
            elif kind == "sign":
                text = STORY["sign"][el]
                if home or st.lord_beaten:             # and what's been added: the way ahead, or news of the Master
                    text += " " + STORY["sign_home" if home else "sign_open"]
                ui.say(world.draw, self.fmt(text, LORD=lord["name"].upper(), **extra))
            elif kind == "folk":
                folk = STORY["folk"]
                if home:
                    line = folk["home"][ev[1] % len(folk["home"])]
                elif ev[1] == 0:                           # one of them always knows about the Master
                    line = folk["master_gone" if st.lord_beaten else "master"]
                else:                                      # the other saw the six go through (and, later, you win)
                    line = folk["away_after" if st.lord_beaten else "away"][el]
                names = folk["names"][el]
                self.chat(world.draw, line, (names[ev[1] % len(names)], (214, 204, 186)), **extra)
            elif kind == "pickup":
                self.pickup(world, ev[1], ev[2])
            elif kind == "hidden":
                ui.say(world.draw, STORY["navigator"], speaker=self.said_by("wave"))
            elif kind == "warn":
                if st.has("breeze"):
                    ui.say(world.draw, STORY["lookout"], speaker=self.said_by("breeze"))
            elif kind == "gate_shut":
                ui.say(world.draw, self.fmt(STORY["gate_shut"], **extra))
            elif kind == "map":
                townmap.show(ui, world, st, W.THEMES[world.land.element])
            elif kind == "menu":
                self.pack(world)
            elif kind == "gate":
                if st.stage == 5:
                    if self.citadel_gate(world):
                        st.stage = st.reached = 6
                        return
                else:                                  # no asking: the way back is always open
                    st.stage += 1
                    st.reached = max(st.reached, st.stage)
                    self.entry = "west"
                    return
                world.x -= 1                           # step back from the Citadel's gate
                world.slide = None
            elif kind == "gate_west":
                st.stage -= 1
                self.entry = "east"
                return

    def home_news(self, world):
        """Dusk at home: a messenger comes running down the road from the Citadel with the news,
        then hurries on. Night falls at the end of it."""
        world.light = W.DUSK
        cut = cutscene.Cut(self.ui, {"messenger": self.messenger_look()}, world=world)
        cut.paths["messenger"] = self.way_in(world)
        world.facing = "right"
        self.ui.pause(world.draw, 20, [])                # a moment of evening first
        cut.play(STORY["news"], lambda draw, text, who: self.ui.say(draw, text, speaker=self.speaker(who)), self.fmt)
        self.night(world)

    def messenger_look(self):
        """Dusty from the road: plain clothes, no hat."""
        return dict(self.hero_data["look"], hair=(70, 56, 44), coat=(150, 136, 112), scarf=(190, 160, 110),
                    hat=None, hat_style="none", hair_style="short", skin=(222, 182, 150), trim=(200, 190, 160))

    def way_in(self, world):
        """The way someone comes along the road from the east, out of sight, to stop beside you."""
        from collections import deque
        here = (world.x, world.y)
        came = {here: None}
        todo = deque([here])
        while todo:
            x, y = todo.popleft()
            for dx, dy in W.DIRS.values():
                n = (x + dx, y + dy)
                if n not in came and world.can_walk(*n) and world.thing_at(*n) is None and world.land.tile(*n) != "W":
                    came[n] = (x, y)
                    todo.append(n)

        def back(t):                                   # from t, back to you
            way = []
            while t is not None:
                way.append(t)
                t = came[t]
            return way
        far = [t for t in came if t[0] - here[0] >= 14]   # out of view, to the east
        start = min(far, key=lambda t: len(back(t))) if far else max(came, key=lambda t: (t[0], -len(back(t))))
        return back(start)[:-1]                        # stopping beside you, not on you

    def lord_arrives(self, world, lord, extra):
        """A land's Master runs in along the road, visibly, before the challenge cuts to its close-up."""
        cut = cutscene.Cut(self.ui, {"lord": lord["look"]}, world=world)
        cut.paths["lord"] = self.way_in(world)
        lines = [["@arrive", "lord"]] + STORY["lord_appears"]
        cut.play(lines, lambda draw, text, who: self.ui.say(draw, text, speaker=self.speaker(who)),
                 lambda text: self.fmt(text, **extra))

    def pickup(self, world, kind, pos):
        st, ui = self.st, self.ui
        found = STORY["found"]
        if kind == "chest":
            got = [R.ITEMS[k]["name"].lower() + (" x%d" % n if n > 1 else "")
                   for k, n in (("remedy", 2), ("tonic", 1)) if st.add(k, n)]
            st.coins += 15
            ui.say(world.draw, found["chest"].format(loot=", ".join(got + ["15 coins"])))
        elif kind == "coins":
            n = 5 + (pos[0] * 7 + pos[1] * 3) % 6 + st.stage
            st.coins += n
            ui.say(world.draw, found["coins"].format(n=n))
        elif kind == "bundle":
            what = ["remedy", "remedy", "tonic", "lure_%s_1" % world.land.element][(pos[0] + pos[1] * 5) % 4]
            if not st.add(what):
                ui.say(world.draw, found["full"])
                return
            ui.say(world.draw, found["bundle"].format(loot="a " + R.ITEMS[what]["name"].lower()))
        elif kind == "herb" and st.has("root"):
            if not st.add("remedy"):
                ui.say(world.draw, found["full"])
                return
            ui.say(world.draw, found["herb_brewed"] if self.voice("root")
                   else "A fragrant herb. You crush it into a remedy on the spot.")
        else:
            if not st.add(kind):
                ui.say(world.draw, found["full"])
                return
            ui.say(world.draw, found[kind])
        sound.fx("pickup")
        world.picked.add(pos)
        st.here["picked"] = [list(p) for p in world.picked]

    def pick_side(self, foe, head, why, members=None):
        """Before a fight: which master goes in, then which of their creatures goes first.
        Each is a page of its own, and each is only shown when there is a choice to make.
        Returns (member, creature)."""
        st = self.st
        members = members or st.party
        sound.battle()                                 # the fight's music starts here, on these pages
        while True:
            asked = sum(1 for m in members if m.standing) > 1
            member = self.choose_trainer(None, members, foe, head, why=why)
            lead = self.choose_lead(member, foe, wild=why.startswith("wild"), back=asked)
            if lead or not asked:
                st.lead = st.party.index(member)
                return member, lead

    def choose_lead(self, member, foe, wild=False, back=False):
        """Which of a master's creatures goes in first. None if you went back (or nobody can)."""
        alive = R.living(member.team)
        if len(alive) <= 1:
            return alive[0] if alive else None
        head = "Which of %s goes first?" % ("yours" if member.is_hero else member.name + "'s")
        return choose.creature(self.ui, member.team, foe, head, owner=member, wild=wild, cancel=back,
                               tag=("teammate", member.team, None, not back))

    def fight_on(self, b, member, lead, foes, why, **kw):
        """A wild creature: anyone can fend it off. TEAM can hand the fight to anyone in the party (whose team,
        then which creature), which uses your turn unless you choose the one already out there; and if the team
        fighting is knocked out, anyone still standing steps in. Returns (result, who finished it)."""
        st = self.st
        foe_first = False
        while True:
            result = b.fight(member.team, foes, controller=self.controller(member), party=st.party, can_call=True,
                             foe_first=foe_first, lead=lead, **kw)
            if result == "lose" and any(m.standing for m in st.party):
                head = self.fmt(STORY["takes_over"], creature=b.player.mon.name)
                member, lead = self.pick_side(b.enemy.mon, head, why + "_call",
                                              members=[m for m in st.party if m.standing])
                foe_first = False                      # stepping in for one that fell costs nothing
                continue
            if result != "call":
                return result, member
            out = b.player.mon if b.player.on else None
            nxt, lead = self.pick_side(b.enemy.mon, STORY["call_who"], why + "_call")
            same = nxt is member and (lead is None or lead is out)
            foe_first = not same
            if same:
                lead = None
            member = nxt

    def wild_battle(self, world, w):
        st = self.st
        told = st.here.setdefault("told", [])
        if w.mon.element not in told:
            told.append(w.mon.element)
            keeper = st.member(w.mon.element)
            key = "stranger" if keeper is None else ("yours" if keeper.is_hero else "theirs")
            self.ui.say(world.draw, STORY["wild_note"][key].format(El=R.el_name(w.mon.element)),
                        speaker=keeper.speaker if key == "theirs" else None)   # a companion knows their own kind
        fighter, lead = self.pick_side(w.mon, self.fmt(STORY["who_wild"], creature=w.mon.name), "wild")
        b = Battle(self.ui, world.land.element, self.rng, weather=st.weather)
        b.tip = lambda key, **extra: self.battle_tip(b, key, **extra)
        b.open()
        result, fighter = self.fight_on(b, fighter, lead, [w.mon], "wild", wild=True, bag=st.bag, xp=True)
        st.turns += b.stats["turns"]
        if result == "bonded":
            keeper = st.member(w.mon.element)
            w.mon.clear_status()
            w.mon.restore()                            # its new trainer sees to its hurts
            keeper.team.append(w.mon)
            b.say(self.fmt(STORY["bonded"] if keeper.is_hero else STORY["bonded_ally"],
                           creature=w.mon.name, trainer=keeper.name), wait=True)
        b.close()
        if w in world.wild:
            world.wild.remove(w)
        if result == "lose":
            st.losses += 1
            st.rest()
            world.x, world.y = st.pos
            world.slide = None
            self.spawn_wild(world)
            sound.fx("lose")
            self.ui.say(world.draw, STORY["blackout"])
        elif result in ("win", "bonded"):
            self.road_tips(world, won=True, team_size=len(fighter.team))

    def market(self, world):
        st, ui = self.st, self.ui
        el = world.land.element
        m = STORY["market"]
        ctx = dict(element=R.el_name(el))
        lures = sorted(k for k in R.LURES if R.LURES[k][0] == el)
        sel = 0
        while True:
            sellable = any(n > 0 for n in st.bag.values())
            opts = [[(WHITE, m["supplies"])], [(el_colour(el), m["lures"].format(**ctx))],
                    [(WHITE if sellable else DIM, "Sell")],
                    [(GREY, "Leave")]]
            about = [m["supplies_about"], m["lures_about"].format(**ctx), m["sell_about"],
                     "Back to the road."]
            head = [(WHITE, "  " + STORY["market_ask"]), (GOLD, "      You have %d coins." % st.coins)]
            sel = ui.menu(world.draw, head, opts, cols=2, start=sel,
                          blocked=lambda i: "You've nothing to sell." if (i == 2 and not sellable) else None,
                          desc=lambda i: [(GREY, "  " + about[i])], tag=("market", st, el))
            if sel == 0:
                self.shop(world, ["remedy", "tonic", "charm", "elixir"])
            elif sel == 1:
                keeper = st.member(el)
                have = len(keeper.team) if keeper else 0
                room = dict(El=R.el_name(el), name=keeper.name if keeper else "",
                            n="%s creature%s" % (COUNT[have], "" if have == 1 else "s"),
                            left=COUNT[R.TEAM_MAX - have])
                if keeper is None:
                    key = "none"
                elif len(keeper.team) >= R.TEAM_MAX:
                    key = "full_you" if keeper.is_hero else "full_other"
                else:
                    key = "room_you" if keeper.is_hero else "room_other"
                ui.say(world.draw, STORY["stall"][key].format(**room), speaker=("STALLKEEPER", GOLD))
                self.shop(world, lures)
            elif sel == 2:
                self.sell(world)
            else:
                return

    def sell(self, world):
        """Sell from the satchel, one thing at a time: found things at their price, bought things at half."""
        st, ui = self.st, self.ui
        sel = 0
        while True:
            keys = [k for k, n in st.bag.items() if n > 0]
            if not keys:
                return
            worth = {k: R.ITEMS[k].get("sell") or max(1, R.ITEMS[k]["price"] // 2) for k in keys}
            opts = [[(WHITE, R.ITEMS[k]["name"].ljust(20)), (GOLD, ("%d" % worth[k]).rjust(2)), (GREY, "  x%d" % st.bag[k])]
                    for k in keys] + [[(GREY, "Back")]]
            head = [(WHITE, "  " + STORY["market"]["sell_ask"]), (GOLD, "      You have %d coins." % st.coins)]
            sel = ui.menu(world.draw, head, opts, cols=3, col_width=32, start=min(sel, len(keys)),
                          desc=lambda i: [(GREY, "  " + (("Sell one for %d coins." % worth[keys[i]]) if i < len(keys) else "Go back."))],
                          tag=("sell", keys, st))
            if sel >= len(keys):
                return
            st.bag[keys[sel]] -= 1
            st.coins += worth[keys[sel]]
            sound.fx("coin")

    def shop(self, world, stock):
        st, ui = self.st, self.ui
        sel = 0
        while True:
            opts = [[(WHITE, R.ITEMS[k]["name"].ljust(20)), (GOLD, ("%d coins" % R.ITEMS[k]["price"]).ljust(10)),
                     (GREY, "have %d" % st.bag.get(k, 0))] for k in stock] + [[(GREY, "Back")]]
            head = [(WHITE, "  " + STORY["market_ask"]), (GOLD, "      You have %d coins." % st.coins)]

            def blocked(i):
                if i < len(stock):
                    if st.coins < R.ITEMS[stock[i]]["price"]:
                        return STORY["market_poor"]
                    if not st.can_carry(stock[i]):
                        return STORY["market_full"]
                return None
            sel = ui.menu(world.draw, head, opts, cols=2, start=sel, blocked=blocked,
                          desc=lambda i: [(GREY, "  " + (R.ITEMS[stock[i]]["text"] if i < len(stock) else "Go back."))],
                          tag=("shop", stock, st))
            if sel >= len(stock):
                return
            st.coins -= R.ITEMS[stock[sel]]["price"]
            st.add(stock[sel])
            sound.fx("coin")

    def pack(self, world):
        st, ui = self.st, self.ui
        while True:
            opts = ["Map", "Creatures", "Satchel", "Healing touch"]
            if st.allies:
                opts.append("Companions")
            if st.has("soil"):
                opts.append("Make camp")
            if st.has("flame") and st.bag.get("shard", 0) >= 2:
                opts.append("Forge a charm")
            opts.append("Back to the road")
            pick = opts[ui.menu(world.draw, [(GREY, "  Your pack"), (GOLD, "      Coins: %d" % st.coins)],
                                [[(WHITE, o)] for o in opts], cols=2,
                                tag=("pack", opts))]
            if pick == "Map":
                townmap.show(ui, world, st, W.THEMES[world.land.element])
            elif pick == "Creatures":
                self.look_at_party()
            elif pick == "Satchel":
                self.pack_satchel(world.draw)
            elif pick == "Healing touch":
                self.heal_touch(world.draw)
            elif pick == "Companions":
                allies = st.allies
                cells = [[(el_colour(m.element), m.name.ljust(9)), (GREY, STORY["gifts"][m.element][0])] for m in allies]
                ui.menu(world.draw, [(GREY, "  Travelling with you")], cells + [[(GREY, "Back")]], cols=2,
                        desc=lambda i: [(GREY, "  " + (STORY["gifts"][allies[i].element][1] if i < len(allies) else "Go back."))])
            elif pick == "Make camp":
                if st.here["camp_used"]:
                    ui.say(world.draw, STORY["camp_used"])
                else:
                    st.here["camp_used"] = True
                    st.pos = (world.x, world.y)
                    self.new_day(world, "camp")
                    ui.say(world.draw, STORY["camp"] if self.voice("soil") else STORY["camp_self"])
                    self.forecast(world)
            elif pick == "Forge a charm":
                if not st.can_carry("charm"):
                    ui.say(world.draw, STORY["found"]["full"])
                else:
                    st.bag["shard"] -= 2
                    st.add("charm")
                    ui.say(world.draw, STORY["forge"] if self.voice("flame") else STORY["forge_self"])
            else:
                return

    def pick_member(self, draw, head, note=None, why=None):
        """Choose someone in your party (None for "back"). Straight to you when you travel alone."""
        st = self.st
        if not st.allies:
            return st.me
        cells = []
        for m in st.party:
            cells.append([(el_colour(m.element), m.name.ljust(9)),
                          (GREY, note(m) if note else "%d of %d ready" % (m.standing, len(m.team)))])
        cells.append([(GREY, "Back")])
        i = self.ui.menu(draw, [(GREY, "  " + head)], cells, cols=3, col_width=32, tag=("member", st.party, why))
        return st.party[i] if i < len(st.party) else None

    def look_at_party(self):
        """The pack's Creatures: the same pages as choosing who fights. Whose team, then their creatures;
        choosing a creature offers to use something from the satchel on it, put it first, or let it go."""
        st, ui = self.st, self.ui
        alone = not st.allies
        while True:
            member = st.me if alone else choose.master(ui, st.party, None, "Whose team?", cancel=True,
                                                       tag=("browse_member", st.party))
            if member is None:
                return
            pos = 0
            while True:
                team = member.team
                whose = "Your team" if member.is_hero else member.name + "'s team"
                mon = choose.creature(ui, team, None, "%s. The first goes into battle first." % whose, owner=member,
                                      cancel=True, start=min(pos, len(team) - 1), tag=("browse_creature", team))
                if mon is None:
                    break
                pos = team.index(mon)

                def draw(pos=pos):
                    return choose.creature_picture(team, pos, None, False, member, ui.S)
                heal = next((mv for mv in mon.moves if mv.kind == "heal"), None) if st.climbing else None
                heal_act = ("Use %s (%d/%d left)" % (heal.name.title(), mon.pp[heal.key], heal.max_pp)) if heal else None
                acts = (["Use an item on it"] + ([heal_act] if heal else []) + (["Put it first"] if pos else [])
                        + (["Let it go"] if len(team) > 1 else []) + ["Back"])
                a = acts[self.ask(draw, mon.name, acts, tag=("creature_act", acts))]
                if a == "Use an item on it":
                    self.item_on(draw, mon)
                elif heal and a == heal_act:                   # in the Citadel, a healing move works outside a fight too
                    if not mon.alive:
                        ui.say(draw, "%s has passed out: it can't heal itself now." % mon.name)
                    elif mon.hp >= mon.max_hp:
                        ui.say(draw, "%s is at full health already." % mon.name)
                    elif not mon.can_use(heal):
                        ui.say(draw, "%s has no uses of %s left." % (mon.name, heal.name.title()))
                    else:
                        res = R.use_move(mon, mon, heal, self.rng)
                        sound.fx("rest")
                        ui.say(draw, "%s uses %s and recovers %d health." % (mon.name, heal.name.title(), res["heal"]))
                elif a == "Put it first":
                    team.remove(mon)
                    team.insert(0, mon)
                    pos = 0
                elif a == "Let it go":
                    if self.ask(draw, "Let %s go back to the wild? It won't return." % mon.name,
                                ["Keep it", "Let it go"], tag=("release",)) == 1:
                        team.remove(mon)
                        pos = 0
            if alone:
                return

    def item_on(self, draw, mon):
        """Use something from the satchel on one creature (only what would do it some good can be chosen)."""
        st, ui = self.st, self.ui
        keys = [k for k in ("remedy", "tonic") if st.bag.get(k)]
        if not keys:
            ui.say(draw, "There's nothing in your satchel to use on %s." % mon.name)
            return

        def no_good(i):
            if i >= len(keys):
                return None
            k = keys[i]
            if not mon.alive:
                return "%s has passed out: only a healing touch or a proper rest will bring it round." % mon.name
            if k == "remedy" and mon.hp >= mon.max_hp:
                return "%s is at full health already." % mon.name
            if k == "tonic" and all(mon.pp[mv.key] >= mv.max_pp for mv in mon.moves if mv.max_pp):
                return "%s's moves are all at full strength already." % mon.name
            return None
        cells = [[(WHITE, R.ITEMS[k]["name"].ljust(20)), (GREY, "x%d" % st.bag[k])] for k in keys] + [[(GREY, "Back")]]
        start = next((i for i in range(len(keys)) if not no_good(i)), 0)
        i = ui.menu(draw, [(GREY, "  Use what on %s?   (health %d/%d)" % (mon.name, mon.hp, mon.max_hp))], cells,
                    cols=3, col_width=32, start=start, blocked=no_good,
                    desc=lambda i: [(GREY, "  " + (no_good(i) or (R.ITEMS[keys[i]]["text"] if i < len(keys) else "Go back.")))],
                    tag=("item_on", keys, mon))
        if i is None or i >= len(keys):
            return
        msg = R.use_item(keys[i], mon)
        if msg:
            st.bag[keys[i]] -= 1
            sound.fx("rest")
        ui.say(draw, msg or "It would do %s no good right now." % mon.name)

    def pack_team(self, draw, member):
        ui = self.ui
        while True:
            team = member.team
            cells = [[(WHITE if m.alive else DIM, m.name.ljust(11)), (GREY, ("L%d" % m.level).ljust(5)),
                      ((120, 220, 130) if m.alive else DIM, ("%d/%d" % (m.hp, m.max_hp)) if m.alive else "fainted")]
                     for m in team] + [[(GREY, "Back")]]

            def desc(i):
                if i >= len(team):
                    return [(GREY, "  Go back.")]
                m = team[i]
                nxt = "" if m.level >= T["level_cap"] else "  %d to next level." % (R.xp_to_next(m.level) - m.xp)
                return [(GREY, "  %s.%s  Knows: %s" % (R.el_name(m.element), nxt, ", ".join(v.name.title() for v in m.moves)))]
            whose = "Your team" if member.is_hero else member.name + "'s team"
            i = ui.menu(draw, [(GREY, "  %s. The first one goes into battle first." % whose)], cells, cols=2, desc=desc)
            if i >= len(team):
                return
            m = team[i]
            acts = ["Put it first"] + (["Let it go"] if len(team) > 1 else []) + ["Back"]
            a = acts[self.ask(draw, m.name, acts)]
            if a == "Put it first":
                team.remove(m)
                team.insert(0, m)
            elif a == "Let it go":
                if self.ask(draw, "Let %s go back to the wild? It won't return." % m.name,
                            ["Keep it", "Let it go"], tag=("release",)) == 1:
                    team.remove(m)

    def take_in(self, draw, key, n):
        """Put `n` of something into the satchel. If it won't all fit, offer to throw
        something out to make room, as many times as it takes (or leave the rest)."""
        st, ui = self.st, self.ui
        name = R.ITEMS[key]["name"].lower()
        left = n - st.add(key, n)
        if not left:                                   # it all fitted: nothing to say
            return
        while left:
            room = STORY["room"]
            if ui.menu(draw, [(WHITE, "  " + room["ask"].format(n=COUNT[left], what=name + ("s" if left > 1 else "")))],
                       [[(WHITE, room["throw"])], [(GREY, room["leave"])]], cols=1, tag=("room",)) == 1:
                ui.say(draw, room["left"].format(n=COUNT[left].capitalize()))
                return
            keys = [k for k, c in st.bag.items() if c and k != key]
            if not keys:
                ui.say(draw, room["nothing"])
                return
            out = {k: st.bag[k] % S.PER_SLOT or S.PER_SLOT for k in keys}     # just enough to free a space

            def desc(i):
                if i >= len(keys):
                    return [(GREY, "  Go back.")]
                k = keys[i]
                return [(GREY, "  Throw out %s %s, to free a space." % (COUNT[out[k]], R.ITEMS[k]["name"].lower() +
                                                                          ("s" if out[k] > 1 else "")))]
            cells = [[(WHITE, R.ITEMS[k]["name"].ljust(20)), (GREY, "x%d" % st.bag[k])] for k in keys] + [[(GREY, "Back")]]
            i = ui.menu(draw, [(GREY, "  " + room["which"])], cells, cols=3, col_width=32, desc=desc,
                        tag=("throw", keys))
            if i >= len(keys):
                continue
            st.bag[keys[i]] -= out[keys[i]]
            left -= st.add(key, left)
        ui.say(draw, STORY["room"]["all_in"])

    def pack_satchel(self, draw):
        st, ui = self.st, self.ui
        while True:
            keys = [k for k, n in st.bag.items() if n]
            if not keys:
                ui.say(draw, "Your satchel is empty.")
                return
            cells = [[(WHITE, R.ITEMS[k]["name"].ljust(20)), (GREY, "x%d" % st.bag[k])] for k in keys] + [[(GREY, "Back")]]
            i = ui.menu(draw, [(GREY, "  Your satchel   (%d of %d bundles)" % (st.slots_used(), st.slots))],
                        cells, cols=3, col_width=32,
                        desc=lambda i: [(GREY, "  " + (R.ITEMS[keys[i]]["text"] if i < len(keys) else "Go back."))])
            if i >= len(keys):
                return
            k = keys[i]
            if k == "elixir":
                uses = T["heal"]["uses"]
                m = st.me if not st.allies else choose.master(ui, st.party, None, STORY["heal"]["elixir_who"],
                                                              cancel=True, tag=("member", st.party, None))
                you = "_you" if (m and m.is_hero) else ""
                if m and m.heals >= uses:
                    ui.say(draw, self.fmt(STORY["heal"]["elixir_full" + you], trainer=m.name))
                elif m:
                    m.heals = uses
                    st.bag[k] -= 1
                    ui.say(draw, self.fmt(STORY["heal"]["elixir_done" + you], trainer=m.name))
                continue
            if k not in ("remedy", "tonic"):
                continue
            item = R.ITEMS[k]["name"].lower()

            def low(c):                                      # the moves that have run low on uses
                return [mv for mv in c.moves if mv.max_pp and c.pp[mv.key] < mv.max_pp]

            def needs(c):
                if not c.alive:
                    return False
                return c.hp < c.max_hp if k == "remedy" else bool(low(c)) if k == "tonic" else True

            def needs_line(m):
                n = sum(1 for c in m.team if needs(c))
                one = n == 1
                what = (("is" if one else "are") + " hurt") if k == "remedy" else                     (("has" if one else "have") + " moves running low") if k == "tonic" else "could use it"
                return ("%d of %s creatures %s." % (n, "your" if m.is_hero else m.name + "'s", what)
                        if n else "None of %s creatures needs a %s." % ("your" if m.is_hero else m.name + "'s", item))

            def creature_line(c):
                if k == "tonic":
                    lows = low(c)
                    return ("Running low: " + ", ".join("%s %d/%d" % (mv.name.title(), c.pp[mv.key], mv.max_pp) for mv in lows)
                            + ".") if lows else "Every move at full strength: it doesn't need a tonic."
                if k == "remedy":
                    return "Hurt: %d/%d." % (c.hp, c.max_hp) if c.hp < c.max_hp else "At full health."
                return ""
            while True:                                      # whose creature, then which (Esc: one step back)
                member = st.me if not st.allies else choose.master(
                    ui, st.party, None, "Use the %s on whose creature?" % item, cancel=True, tag=("member", st.party, None),
                    info=needs_line)
                if member is None:
                    break
                team = member.team

                def no_good(i, team=team):
                    c = team[i]
                    if not c.alive:
                        return "%s has fainted. Only a proper rest will wake it." % c.name
                    if k == "remedy" and c.hp >= c.max_hp:
                        return "%s is at full health already." % c.name
                    if k == "tonic" and not low(c):
                        return "%s's moves are all at full strength already." % c.name
                    return None
                first = next((i for i, c in enumerate(team) if needs(c)), 0)
                mon = choose.creature(ui, team, None, "Use the %s on which creature?" % item, owner=member, cancel=True,
                                      blocked=no_good, tag=("use_item", team), start=first, info=creature_line)
                if mon is None:
                    if not st.allies:
                        break
                    continue
                msg = R.use_item(k, mon)
                if msg:
                    st.bag[k] -= 1
                ui.say(draw, msg or "It would do %s no good right now." % mon.name)
                break

    def heal_touch(self, draw):
        """A master's touch brings one of their creatures back from passing out, at half its health.
        Each master has a couple of touches between proper rests (an elixir restores them)."""
        st, ui = self.st, self.ui
        text = STORY["heal"]
        uses = T["heal"]["uses"]
        alone = not st.allies

        def why_not(m):
            ctx = dict(trainer=m.name, their=PRONOUNS[m.data["sex"]][2])
            say = {k[:-4]: v for k, v in text.items() if k.endswith("_you")} if m.is_hero else text
            if m.heals <= 0:
                return self.fmt(say["none"], **ctx)
            if all(c.alive for c in m.team):
                return self.fmt(say["no_need"], **ctx)
            return None
        if not alone and all(why_not(m) for m in st.party):     # nothing anyone can do: say so, no page
            down = any(not c.alive for m in st.party for c in m.team)
            ui.say(draw, text["nobody_can"] if down else text["nobody_hurt"])
            return
        while True:
            if alone:
                member = st.me
                if why_not(member):
                    ui.say(draw, why_not(member))
                    return
            else:
                member = choose.master(ui, st.party, None, text["who"], cancel=True, blocked=why_not,
                                       tag=("member", st.party, "heal"))
                if member is None:
                    return
            ctx = dict(trainer=member.name, their=PRONOUNS[member.data["sex"]][2])
            say = {k[:-4]: v for k, v in text.items() if k.endswith("_you")} if member.is_hero else text
            team = member.team
            while member.heals > 0 and any(not c.alive for c in team):
                def cant(i):
                    c = team[i]
                    if c.alive:
                        return "%s is still on its feet. The touch is for one that's passed out; a remedy heals." % c.name
                    return None
                first = next(i for i, c in enumerate(team) if not cant(i))
                mon = choose.creature(ui, team, None, self.fmt(say["which"], **ctx) + "  (%d left)" % member.heals,
                                      owner=member, cancel=True, blocked=cant, start=first, tag=("heal", team))
                if mon is None:
                    break
                n = max(1, int(round(mon.max_hp * T["heal"]["amount"])))     # back on its feet, at half its health
                mon.hp = n
                member.heals -= 1
                ui.say(draw, self.fmt(say["done"], creature=mon.name, n=n, **ctx))
            if alone:
                return

    # =====================================================================
    # Lords
    # =====================================================================
    def lord_comment(self, stats, lord_el):
        """The specific half of a Lord's comment: why you won."""
        p_el = self.hero
        if stats["min_ratio"] < 0.3 and stats["fainted"] == 0:
            key = "clutch"
        elif stats["turns"] <= 3 * len(self.st.team):
            key = "fast"
        elif R.mult(lord_el, p_el) > 1.0:
            key = "uphill"
        elif stats["guards"] >= 2:
            key = "guard"
        elif stats["plain_hits"] > stats["elem_hits"]:
            key = "plain"
        elif stats["misses"] >= 2:
            key = "misses"
        elif R.mult(p_el, lord_el) > 1.0:
            key = "advantage"
        else:
            key = "default"
        return self.fmt(R.HEROES[lord_el]["remarks"][key], p_noun=R.ELEMENTS["noun"][p_el],    # in their own words
                        e_noun=R.ELEMENTS["noun"][lord_el], creature=self.st.team[0].name)

    def choose_trainer(self, draw, members, foe, head, start=0, why="citadel"):
        """Pick whose team goes in, on a page of its own. Returns the Member.
        No page when there's no choice to make: one master, or only one with anybody standing.
        (`why` is only for test robots.)"""
        ready = [m for m in members if m.standing]
        if len(ready) <= 1:
            return (ready or members)[0]
        return choose.master(self.ui, members, foe, head, party=self.st.party, wild=why.startswith("wild"),
                             tag=("trainer", members, foe, why))

    def controller(self, member):
        return None if member.is_hero else member.speaker

    def lord_encounter(self, i, lord_el, world=None):
        """Meet and battle a Lord. True if they joined; False if you fell back."""
        st, ui = self.st, self.ui
        lord = R.HEROES[lord_el]
        lord_sp = (lord["name"].upper(), el_colour(lord_el))
        extra = dict(lord=lord["name"], LORD=lord["name"].upper(), land=lord["land"], blurb=lord["blurb"],
                     master=R.el_name(lord_el) + "master")
        stg = Stage(ui, lord_el)
        if world is None:
            stg.show(("trainer", self.hero_data["look"]))
            self.play("land_enter", stage=stg, **extra)
        stg.show(("trainer", self.hero_data["look"]), ("trainer", lord["look"]))
        if world is None:                              # in a full journey, they have just run in on the map
            self.play("lord_appears", stage=stg, **extra)
        ui.say(stg.draw, lord["challenge"], speaker=lord_sp)
        if self.trial:
            lord_team = [R.make_mon(lord_el, level=T["trial"]["lord_level"])]
        else:
            lord_team = R.make_team(lord_el, T["lords"]["levels"][i], T["lords"]["sizes"][i])
        fighter, lead = st.me, None
        if not self.trial:
            fighter, lead = self.pick_side(lord_team[0], self.fmt(STORY["who_lord"], **extra), "lord")
        while True:
            b = Battle(ui, lord_el, self.rng, weather=st.weather)
            b.tip = lambda key, b=b, **extra: self.battle_tip(b, key, **extra)
            b.open()
            for m in lord_team:
                m.restore()
            result = b.fight(fighter.team, lord_team, controller=self.controller(fighter), foe_owner=lord["name"],
                             bag=None if self.trial else st.bag, party=st.party, xp=not self.trial, lead=lead,
                             duel=True)               # a duel: whoever takes it on fights it alone
            st.turns += b.stats["turns"]
            if result == "win":
                break
            st.losses += 1
            b.say(lord["wins"], speaker=lord_sp, wait=True)
            if world is not None and st.stage > 1:
                self.battle_tip(b, "west")
            b.close()
            st.rest()
            fighter, lead = st.me, None
            choices = ["Try again"] if world is None else [STORY["lord_fall_back"]]
            if st.allies:
                choices.append(STORY["lord_ally"])
            pick = self.ui.menu(stg.draw, [(WHITE, "  %s is still in the way." % lord["name"])],
                                [[(WHITE, c)] for c in choices], cols=1, tag=("after_loss", choices))
            if pick == 1:
                fighter, lead = self.pick_side(lord_team[0], self.fmt(STORY["who_lord"], **extra), "lord",
                                               members=st.allies)
                ui.say(stg.draw, self.fmt(STORY["ally_offers"][0][1], **extra), speaker=fighter.speaker)
            elif world is not None:
                return False
            elif not self.trial:
                sound.battle()
                lead = self.choose_lead(st.me, lord_team[0])

        if fighter.is_hero:
            b.say(self.lord_comment(b.stats, lord_el), speaker=lord_sp, wait=True)
            trait = R.ELEMENTS["trait"][self.hero]
            b.say(self.fmt(lord["remarks"]["general"], trait=trait, Trait=trait.capitalize()), speaker=lord_sp, wait=True)
        else:
            self.play("win_by_ally", battle=b, speakers={"lord": lord_sp}, ally=fighter.name,
                      ally_they=PRONOUNS[fighter.data["sex"]][0], ally_s="s", **extra)
        self.play("tell_quest", battle=b, **extra)
        if st.allies:
            self.play("tell_quest_ally", battle=b, speakers={"ally": st.allies[-1].speaker}, **extra)
        b.say(lord["join"], speaker=lord_sp, wait=True)
        b.say(lord["motive"], speaker=lord_sp, wait=True)   # and they saw who was among the six
        sound.fx("fanfare")
        b.banner = (self.fmt(STORY["joined"], **extra), (255, 200, 90))
        for _ in range(3):
            b.burst((b.fx.uniform(20, 80), b.fx.uniform(10, 30)), sparks(lord_el) + sparks(self.hero), 30)
            b.wait(10)
        b.wait(20)
        b.banner = None
        hint = STORY["lord_hints"].get(str(i))
        if hint:
            b.say(self.fmt(hint[1], **extra), speaker=lord_sp, wait=True)
        st.party.append(S.Member(lord_el, lord_team))   # (their pack joins yours, too)
        coins = 30 + 10 * i
        if not self.trial:                             # their talent, then they pool what they have: a gift that suits them, and money
            b.say(self.fmt(STORY["gift_say"][lord_el], **extra), speaker=lord_sp, wait=True)
            pool = STORY["pool"][lord_el]
            b.say(self.fmt(pool["say"], **extra), speaker=lord_sp, wait=True)
            items = pool.get("items", {})
            worth = sum(R.ITEMS[k]["price"] * n for k, n in items.items())
            coins = max(10, coins - worth)             # a gift comes out of the money, not on top of it
            left = R.TEAM_MAX - len(lord_team)         # the wild creatures here will follow them now
            b.say(STORY["joins_kind" if left else "joins_kind_full"].format(El=R.el_name(lord_el), left=COUNT[left]),
                  speaker=lord_sp, wait=True)
            items = dict(items, **{"lure_%s_2" % lord_el: 5})     # and five Sweet lures, for their land's creatures
            what = pool.get("what", []) + [STORY["pool_lures"].format(El=R.el_name(lord_el)), "%d coins" % coins]
            b.say(STORY["pool_adds"].format(lord=lord["name"], what=", ".join(what[:-1]) + " and " + what[-1],
                                            n=st.slots), wait=True)
            for k, n in items.items():                 # (if the satchel is full, you choose what to throw out)
                self.take_in(b.draw, k, n)
        b.close()
        st.coins += coins
        st.rest()
        self.save("joined:" + lord_el)
        return True

    # =====================================================================
    # The Citadel
    # =====================================================================
    def readiness(self):
        """How ready the party looks for the Citadel: 0 fine, 1 worth a word, 2 plainly not."""
        st, c = self.st, T["citadel"]
        mons = [m for p in st.party for m in p.team]
        core = sorted((m.level for m in mons), reverse=True)[:12]        # about two good creatures each
        avg = sum(core) / len(core)
        mine = max(m.level for m in st.team)
        worn = any(m.hp < m.max_hp for m in mons) or any(p.heals < T["heal"]["uses"] for p in st.party)
        if mine < c["final_level"] - 4 or avg < c["nemesis_level"] - 4 or len(mons) < 10:
            return 2
        if worn or mine < c["final_level"] - 1 or avg < c["nemesis_level"] - 2 or len(st.team) < 4 or len(mons) < 18:
            return 1
        return 0

    def citadel_advice(self, doubt):
        """What a companion would say before the Citadel: not just "not ready", but what to do about it."""
        st, c, t = self.st, T["citadel"], STORY["ready"]
        mons = [m for p in st.party for m in p.team]
        core = sorted((m.level for m in mons), reverse=True)[:12]
        avg = int(round(sum(core) / len(core)))
        out = [self.fmt(t["no" if doubt == 2 else "maybe"])]
        short = [p for p in st.party if len(p.team) < 3]
        if len(mons) < 18 and short:
            names = [("you" if p.is_hero else p.name) for p in short]
            who = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
            out.append(self.fmt(t["few"], who=who[0].upper() + who[1:], have="have" if len(names) > 1 or names[0] == "you" else "has"))
        elif len(st.team) < 4:
            out.append(self.fmt(t["own"]))
        if max(m.level for m in st.team) < c["final_level"] - 1 or avg < c["nemesis_level"] - 2:
            out.append(self.fmt(t["train"], avg=avg, them=c["nemesis_level"]))
        if any(m.hp < m.max_hp for m in mons) or any(p.heals < T["heal"]["uses"] for p in st.party):
            out.append(self.fmt(t["rest"]))
        return out

    def citadel_gate(self, world):
        """At the last border. A companion speaks up if the party doesn't look ready; it's still your call."""
        st = self.st
        doubt = self.readiness()
        if doubt and st.allies:
            who = st.allies[-1].speaker
            for line in self.citadel_advice(doubt):
                self.ui.say(world.draw, line, speaker=who)
        return self.ask(world.draw, STORY["gate_citadel"], ["Go in", "Not yet"], start=1 if doubt else 0,
                        tag=("citadel", doubt)) == 0

    def citadel(self):
        """The climb. True once the top is won; False if you went back to a save in the lands."""
        ui = self.ui
        cfg = T["trial"] if self.trial else T["citadel"]
        sound.music("citadel")
        if not self.st.climbing:
            st = self.st
            st.stage = st.reached = 6
            st.climbing, st.floor = True, 0
            if st.allies:
                self.play("citadel_intro", stage=Stage(ui, "title"),
                          speakers=dict(ally=st.allies[-1].speaker, ally2=st.allies[0].speaker))
            else:
                self.play([e for e in STORY["citadel_intro"] if e[0] not in ("ally", "ally2")], stage=Stage(ui, "title"))
        while self.st.floor < 6:
            st = self.st
            k = st.floor
            self.save("floor")                         # reaching a floor saves the journey
            if self.trial and k == 1:
                self.play("trial_top", stage=Stage(ui, "rooftop"))
                st.floor = 5
                continue
            cleared = self.floor(k, cfg) if k < 5 else self.top_floor(cfg)
            if cleared:
                sound.fx("clear")
                if k < 5 and not self.trial:
                    self.breather(last=(k == 4))
                st.at_master = False
                st.floor = k + 1
                continue
            st.losses += 1
            sound.fx("lose")
            hall = Stage(ui, "hall")
            hall.show(("trainer", self.hero_data["look"]))
            here = self.journal.current
            opts = ["Try this floor again"] + (["Go back to an earlier save"] if here else [])
            while True:
                pick = here
                if self.ask(hall.draw, "What now?", opts, tag=("after_loss", opts)) == 1:
                    pick = self.choose_point(self.journal, start=here - 1)
                if pick is not None:
                    break
            self.load_point(pick)
            if self.st.stage < 6:
                return False
        return True

    def breather(self, last=False):
        """Between floors there's no rest, but there is a moment to use what you carry.
        Before the roof, it says so plainly: the last fight, and the last chance to get ready for it."""
        st, ui = self.st, self.ui
        hall = Stage(ui, "hall")
        hall.show(("trainer", self.hero_data["look"]))
        t = STORY["breather"]
        if last:
            ui.say(hall.draw, self.fmt(t["last"]), speaker=st.allies[-1].speaker if st.allies else None)
        opts = [t["satchel"], t["heal"], t["teams"], t["go_last"] if last else t["go"]]
        sel = 3
        while True:
            sel = ui.menu(hall.draw, [(GREY, "  " + (t["ask_last"] if last else t["ask"]))], [[(WHITE, o)] for o in opts], cols=2, start=sel,
                          tag=("breather", st))
            if sel == 0:
                self.pack_satchel(hall.draw)
            elif sel == 1:
                self.heal_touch(hall.draw)
            elif sel == 2:
                self.look_at_party()
            else:
                return

    def face(self, b, foe, owner, first=None, member=None, lead=None):
        """One enemy creature, until it falls (True) or nobody is left to face it (False).

        first    the trainer who has to meet it first: companions may only come in
                 once one of that trainer's creatures has fallen to it
        member   whoever has already been chosen to face it (for the creatures
                 you get to see before deciding)
        lead     the creature of theirs already chosen to go in
        """
        st = self.st
        must = bool(first and first.standing)
        if must:
            member = first
        elif member is None:
            if not (b.enemy.on and b.enemy.mon is foe):
                b.send_enemy(foe, "%s sends out %s!" % (owner, foe.name))
            member, lead = self.pick_side(foe, self.fmt(
                STORY["choose_sender"], enemy=foe.name, enemy_element=R.el_name(foe.element)), "citadel")
        foe_first = False
        fresh = True                                   # the foe has only just come out
        while True:
            result = b.fight(member.team, [foe], controller=self.controller(member), foe_owner=owner,
                             bag=None if self.trial else st.bag, party=st.party, xp=not self.trial,
                             stop_on_faint=True, can_call=not must, foe_first=foe_first, pick_fresh=fresh, lead=lead)
            fresh, lead = False, None
            st.turns += b.stats["turns"]
            b.stats["turns"] = 0
            if result == "win":
                return True
            must = False
            if not any(m.standing for m in st.party):
                return False
            out = b.player.mon if b.player.on else None
            head = STORY["call_who"] if result == "call" else self.fmt(STORY["takes_over"], creature=b.player.mon.name)
            nxt, lead = self.pick_side(foe, head, "citadel")       # the master and their creature, together
            same = nxt is member and (lead is None or lead is out)
            foe_first = result == "call" and not same              # a swap or a hand-over uses your turn; no change doesn't
            if same:
                lead = None
            member = nxt

    @staticmethod
    def nem_pronouns(ally):
        """{nem_they} and the rest for a companion's old friend (the same sex as they are)."""
        out = {}
        for k, v in zip(("they", "them", "their"), PRONOUNS[ally.data["sex"]]):
            out["nem_" + k], out["Nem_" + k] = v, v.capitalize()
        return out

    def floor(self, k, cfg):
        st, ui = self.st, self.ui
        ally = st.party[k + 1]
        nem = ally.data["nemesis"]
        nem_sp = self.villain(ally.element)
        beater = R.beater_of(ally.element)
        extra = dict(floor=k + 1, ally=ally.name, nemesis=nem["name"], nem_first=nem["first"],
                     element=R.el_name(ally.element), beater=R.el_name(beater), Beater=R.el_name(beater),
                     creature=ally.team[0].name, **self.nem_pronouns(ally))
        speakers = {"ally": ally.speaker, "nemesis": nem_sp}
        size = 1 if self.trial else cfg["nemesis_sizes"][k]
        team = R.make_team(ally.element, cfg["nemesis_level"], 5, "shadow")
        walked = ally.element in FL.FLOORS and not self.trial    # the Master's home ground: walk it to reach them
        if walked:
            sc = self.floor_scene(k, ally, nem, team[size:], extra)
            if st.at_master:                           # trying again from the stairs: the floor as you left it
                self.to_the_stairs(sc)
            draw = sc.draw
        else:
            stg = Stage(ui, "hall")
            stg.show(("trainer", self.hero_data["look"]), ("trainer", ally.data["look"]), ("trainer", nem["look"]))
            draw = stg.draw
        self.play("floor_enter", draw=draw, **extra)
        if not self.trial:                             # said plainly: the journey is saved here
            if k == 0:
                ui.say(draw, STORY["floor_saved_first"])
            else:
                ui.say(draw, STORY["floor_saved"], wait=False, hold=30)
        if walked:
            if not st.at_master:
                if not self.walk_floor(sc, k, ally, nem, extra):
                    return False
                st.at_master = True
                self.save("master")
            sc.face_the_master()                       # side by side, facing the Master, for what's said
        ui.say(draw, self.fmt(nem["taunt"], **extra), speaker=nem_sp)
        self.play("ally_claims" if ally.standing else "ally_out", draw=draw, speakers=speakers, **extra)
        if ally.standing:                              # the nemesis answers, and sets the terms
            ui.say(draw, self.fmt(nem["answer"], **extra), speaker=nem_sp)
        else:
            self.play("ally_out_answer", draw=draw, speakers=speakers, **extra)

        b = Battle(ui, "hall", self.rng)
        b.open()
        for foe in team[:size]:
            if not self.face(b, foe, nem["first"], first=ally):
                return self.floor_lost(b)

        # the one more that shouldn't be possible: here you see it before you choose
        self.play("first_down", battle=b, speakers=speakers, **extra)
        sixth = R.make_mon(beater, "shadow", cfg["sixth_level"])
        b.send_enemy(sixth, "%s sends out %s!" % (nem["first"], sixth.name))
        sound.fx("crit")                               # a surprise: one more, and not of their nature
        b.banner = (self.fmt(STORY["sixth_banner"], **extra).upper(), el_colour(beater))
        b.enemy.flash, b.shake = 14, 8
        b.wait(36)
        b.banner = None
        if k == 0:
            self.play("sixth_reveal_first", battle=b, speakers=speakers, **extra)
        else:                                          # each ally takes it in their own way
            lines = STORY["sixth_reveal_floor"].get(str(k + 1))
            self.play(lines if lines else "sixth_reveal_later", battle=b, speakers=speakers, **extra)
        b.say(self.fmt(STORY["sixth_hint"], **extra), speaker=ally.speaker, wait=True)
        choice, lead = self.pick_side(sixth, self.fmt(
            STORY["choose_sender"], enemy=sixth.name, enemy_element=R.el_name(sixth.element)), "citadel")
        if not self.face(b, sixth, nem["first"], member=choice, lead=lead):
            return self.floor_lost(b)
        b.say(nem["beaten"], speaker=nem_sp, wait=True)
        hint = STORY["floor_hints"].get(str(k))       # something noticed on the way up
        if hint and not self.trial:
            b.say(self.fmt(hint[1], **extra), speaker=speakers[hint[0]], wait=True)
        self.play(STORY["floor_clear"][ally.element], battle=b, speakers=speakers, **extra)   # a word about their old friend
        b.close()
        return True

    # =====================================================================
    # Walking a floor of the Citadel
    # =====================================================================
    def floor_scene(self, k, ally, nem, loose_team, extra):
        """The Master's floor. The companion whose Master waits here goes first, and is the one you see
        walking it; the rest of you follow their lead (and aren't drawn)."""
        ui = self.ui
        t = STORY["floor_map"]
        L = FL.Layout(ally.element)
        loose = [FL.Loose(spot, mon) for spot, mon in zip(L.creature_spots, loose_team)]
        wisps = [] if self.trial else L.wisp_paths[:k]
        sc = FL.Scene(ui, L, ally.data["look"], nem["look"], loose, wisps, L.name.upper())
        sc.rows = lambda: self.floor_rows(sc, nem)
        sc.aim_rows = lambda label: [[(GOLD, "  " + label)], [], [(GREY, "  " + t["aim"])], [], []]
        if self.pilot or ui.headless:
            sc.pilot = FL.robot_pilot(self.rng)
        self.floor_hints = {}
        return sc

    def to_the_stairs(self, sc):
        """Back at the stairs after losing to the Master: the floor as it was when you got there."""
        L = sc.L
        pos, pz = L.start, L.fresh()
        for i in range(len(L.rooms)):
            for a in L.solve_from(pos, pz, i) or []:
                if a[0] == "go":
                    path, pz = L.step(pz, pos, a[1])
                    pos = path[-1]
                else:
                    pz, _ = L.use(pz, a[1], pos, a[2])
                    pos = L.settle(pz, pos)[-1]
        sc.pz, sc.pos, sc.from_pos = pz._replace(doused=frozenset()), pos, pos
        for c in sc.loose:
            c.beaten = True
        sc.ally_from = sc.ally_to = sc.beside(pos)
        sc.look_around()

    def walk_floor(self, sc, k, ally, nem, extra):
        """The Master's floor, walked through to the stairs where they wait. True once you
        reach them; False if one of their creatures beat everyone you have."""
        st, ui = self.st, self.ui
        t = STORY["floor_map"]
        loose, wisps = [c for c in sc.loose], sc.wisps
        who = ally.speaker
        ui.say(sc.draw, self.fmt(t["arrive"][ally.element], **extra), speaker=who)    # they know whose floor it is...
        ui.say(sc.draw, self.fmt(t["lead"], **extra), speaker=who)                    # ...and so they go first
        if "floor_powers" not in st.tips:              # the first floor you walk: how it works
            st.tips.append("floor_powers")
            for line in t["powers"]:
                ui.say(sc.draw, self.fmt(line, **extra), speaker=who)
        if loose:
            ui.say(sc.draw, self.fmt(t["loose"], n=t["numbers"][str(len(loose))], **extra), speaker=who)
        if wisps:
            ui.say(sc.draw, self.fmt(t["wisps"][ally.element], **extra), speaker=who)
        while True:
            ev = sc.run()
            while ev:
                kind = ev[0]
                if kind == "master":
                    sound.alert()
                    sc.seen_by_master()
                    return True
                if kind == "help":
                    ev = self.floor_help(sc, ev[1])
                elif kind == "menu":
                    ev = self.floor_menu(sc, ally, extra)
                elif kind == "map":
                    self.floor_plan(sc)
                    ev = None
                elif kind == "wisp":
                    sound.fx("deny")
                    ui.say(sc.draw, t["wisp"][ally.element])
                    sc.back_to_landing()
                    ev = None
                elif kind == "hazard":                     # fire flaring up, a live plate, deep water, a hole
                    sound.fx("deny")
                    ui.say(sc.draw, t["hazard"][ev[1]])
                    sc.back_to_landing()
                    ev = None
                elif kind == "spotted":
                    c = ev[1]
                    sound.alert()
                    sound.fx("crit")
                    sc.chase(c)
                    ui.say(sc.draw, self.fmt(t["spotted"], creature=c.mon.name))
                    b = Battle(ui, "hall", self.rng)
                    b.open()
                    if not self.face(b, c.mon, nem["first"]):
                        return self.floor_lost(b)
                    b.close()
                    c.beaten = True
                    sc.resettle()                          # if a gust or current had you, it carries you on
                    ev = sc.settle_now()
                else:
                    ev = None

    def floor_rows(self, sc, nem):
        t = STORY["floor_map"]
        left = sum(1 for c in sc.loose if not c.beaten)
        top = [(el_colour(sc.L.element), "  " + sc.L.name.upper()), (GREY, "     " + self.fmt(t["goal"], nem_first=nem["first"]))]
        loose = (t["loose_left"].format(n=left, nem_first=nem["first"]) if left else t["loose_none"])
        return [top, [(GREY, "  " + loose)], [],
                [(GREY, "  Arrows walk.  "), (GOLD, "Enter"), (GREY, ": ask for help.  "), (GOLD, "M"),
                 (GREY, ": map, hints, creatures, satchel.")], []]

    def floor_help(self, sc, chosen=None):
        """Ask one of the party for their creature's power, and where to use it."""
        st, ui = self.st, self.ui
        t = STORY["floor_map"]
        if chosen:
            power, d = chosen
            member = st.member(power)
        else:
            party = st.party
            cells = [[(el_colour(m.element), m.name.ljust(9)), (WHITE, t["power"][m.element])] for m in party]

            def blocked(i):
                if i < len(party) and not R.living(party[i].team):
                    return self.fmt(t["tired"], name="Your" if party[i].is_hero else party[i].name + "'s")
                return None
            while True:
                i = ui.menu(sc.draw, [(GREY, "  " + t["help_ask"])], cells + [[(GREY, "Back")]], cols=2,
                            start=getattr(self, "last_helper", 0), blocked=blocked, tag=("floor_help", party))
                if i is None or i >= len(party):
                    return None
                self.last_helper = i
                member = party[i]
                power = member.element
                d = sc.aim(member.name.upper() + ": " + t["power"][power].upper())
                if d is not None:
                    break
        alive = R.living(member.team)
        if not alive:
            return None
        mon = alive[0]
        had_pillar = sc.pz.pillar
        what = sc.use(power, d)
        if what in t["done"]:
            sound.fx("select")
            line = self.fmt(t["done"][what], creature=mon.name)
            if what == "soil" and had_pillar:
                line += " " + t["pillar_sinks"]
            ui.say(sc.draw, line, wait=False, hold=24)
        else:
            sound.fx("deny")
            ui.say(sc.draw, t["no"][what])
        return sc.settle_now()

    def floor_menu(self, sc, ally, extra):
        st, ui = self.st, self.ui
        t = STORY["floor_map"]
        opts = [self.fmt(o, ally=ally.name) for o in t["menu"]]     # map, hint, creatures, satchel, healing, again, back
        while True:
            i = ui.menu(sc.draw, [(GREY, "  " + sc.L.name)], [[(WHITE, o)] for o in opts], cols=2, tag=("floor_menu", opts))
            if i is None or i == len(opts) - 1:
                return None
            if i == 0:
                self.floor_plan(sc)
            elif i == 1:                               # a hint, in the ally's words (ask again: plainer)
                room = sc.L.room_of(sc.pos)
                room = 0 if room is None else room
                n = self.floor_hints.get(room, 0)
                hints = t["hints"][sc.L.element][room]
                ui.say(sc.draw, self.fmt(hints[min(n, len(hints) - 1)], **extra), speaker=ally.speaker)
                self.floor_hints[room] = n + 1
                return None
            elif i == 2:
                self.look_at_party()
            elif i == 3:
                self.pack_satchel(sc.draw)
            elif i == 4:
                self.heal_touch(sc.draw)
            elif i == 5:
                if self.ask(sc.draw, t["start_over"], ["Start again", "Carry on"], start=1, tag=("start_over",)) == 0:
                    sc.start_over()
                    return None

    def floor_plan(self, sc):
        """The whole floor at a glance, until a key is pressed."""
        ui = self.ui
        rows = [[(GOLD, "  " + STORY["floor_map"]["plan"])], [], [(GREY, "  " + STORY["floor_map"]["plan_key"])], [], []]
        was, ui.cancel = ui.cancel, -1                  # Esc closes the plan
        ui.take()
        try:
            for _ in range(4000):
                ui.frame(sc.plan_picture(), rows)
                if ui.take() or ui.headless:
                    return
        finally:
            ui.cancel = was

    def floor_lost(self, b):
        self.play("floor_lost", battle=b)
        b.close()
        return False

    def top_floor(self, cfg):
        st, ui = self.st, self.ui
        nem = self.hero_data["nemesis"]
        nem_sp = self.villain(self.hero)
        speakers = {"nemesis": nem_sp}
        roof = self.roof_scene()
        self.walk_out("final_enter", roof, speakers)
        sound.alert()
        if not self.trial:
            ui.say(roof.draw, STORY["floor_saved"], wait=False, hold=30)
        if st.me.standing:
            self.walk_out("own_first", roof, speakers, ally=self.hero_data["name"], nem_first=nem["first"])
        else:
            self.walk_out("final_no_creature", roof, speakers)

        b = Battle(ui, "rooftop", self.rng)
        b.open()
        size = 1 if self.trial else cfg["final_size"]
        for foe in R.make_team(self.hero, cfg["final_level"], size, "shadow"):
            if not self.face(b, foe, nem["first"], first=st.me):
                return self.floor_lost(b)

        # the hybrid: like the others' one more, you see it before you choose
        self.play("final_first_down", battle=b, speakers=speakers)
        hybrid = R.make_hybrid(self.hero, cfg["hybrid_level"])
        b.send_enemy(hybrid, "%s sends out %s!" % (nem["first"], hybrid.name))
        choice, first = self.pick_side(hybrid, self.fmt(
            STORY["choose_sender"], enemy=hybrid.name, enemy_element=R.el_name(hybrid.element)), "citadel")
        first = first or R.living(choice.team)[0]
        if b.player.mon is not first or not b.player.on:
            b.recall_player("%s, come back!" % b.player.mon.name)
            b.send_player(first, ("Go, %s!" if choice.is_hero else choice.name + " sends in %s!") % first.name)
        lines = STORY["hybrid_reveal"]
        natures = dict(nature_a=R.el_name(hybrid.forms[0]), nature_b=R.el_name(hybrid.forms[1]))
        b.morph_enemy(hybrid.best_form(first.element))    # it changes before your eyes, and you say what you see
        for who, text in lines:
            b.say(self.fmt(text, **natures), speaker=self.speaker(who, **speakers), wait=True)
        if st.allies:
            b.say(self.fmt(STORY["final_ally_cheer"][0][1]), speaker=st.allies[-1].speaker, wait=True)

        def reshape(mon):
            form = hybrid.best_form(mon.element)
            if hybrid.alive and form != hybrid.element:
                b.say("%s shifts again!" % hybrid.name, hold=6)
                b.morph_enemy(form)
        b.after_send = reshape
        won = self.face(b, hybrid, nem["first"], member=choice)
        b.after_send = None
        if not won:
            return self.floor_lost(b)
        b.wait(10)
        b.close()
        return True

    # =====================================================================
    # Endings
    # =====================================================================
    def outro(self):
        st = self.st
        speakers = {"nemesis": self.villain(self.hero)}
        sound.music(None)                              # the fight is over: let it be quiet
        if st.allies:
            speakers.update(ally=st.allies[-1].speaker, ally2=st.allies[0].speaker)
        roof = self.roof_scene()
        self.walk_out("outro", roof, speakers)
        if st.allies:
            self.walk_out("outro_stairs", roof, speakers)
        self.wedding()

    def roof_scene(self):
        """The Citadel's roof, with everyone who'll be on it."""
        h = self.hero_data
        looks = {"hero": h["look"], "sweetheart": h["sweetheart"]["look"], "nemesis": h["nemesis"]["look"]}
        for i, m in enumerate(self.st.allies):
            looks["ally%d" % (i + 1)] = m.data["look"]
        return cutscene.Cut(self.ui, looks, "roof")

    def walk_out(self, key, scene, speakers, **extra):
        """A scene from the story file, played out with people walking on the map."""
        def say(draw, text, who):
            self.ui.say(draw, text, speaker=self.speaker(who, **speakers))
        scene.play(STORY[key], say, lambda text: self.fmt(text, **extra))

    def wedding_looks(self):
        """Everyone's best clothes and best mood. (Kept, so each figure is only drawn once.)"""
        if getattr(self, "_wedding", None) is None:
            hero, other = self.hero_data, self.hero_data["sweetheart"]
            white, black = [250, 248, 252], [30, 30, 40]

            def bride(look):
                return dict(look, mood="happy", coat=white, shirt=[255, 255, 255], belt=[238, 214, 150], trim=[238, 214, 150],
                            scarf=white, scarf_tail=False, gown=True, hat=white, hat_style="veil", boots=white)

            def groom(look):
                return dict(look, mood="happy", coat=black, shirt=[250, 250, 255], belt=[60, 60, 74], trim=[96, 96, 112],
                            scarf=[20, 20, 28], scarf_tail=False, legs=[44, 44, 56], boots=[18, 18, 24], hat=black,
                            hat_style="tophat")
            hero_look = bride(hero["look"]) if hero["sex"] == "f" else groom(hero["look"])
            other_look = groom(other["look"]) if hero["sex"] == "f" else bride(other["look"])
            self._wedding = (hero_look, other_look, [dict(m.data["look"], mood="happy") for m in self.st.allies][:5])
        return self._wedding

    def wedding_scene(self):
        """The last picture: the same rooftop, in spring. Everyone came back."""
        st = self.st
        fine = False                                     # HD: twice the detail, if it fills the screen as well
        d = self.ui.display
        if d.mode == "sixel" and self.ui.S == 2:
            try:
                cols, rows = os.get_terminal_size()
                w, h = 100 * 2, 60 * 2
                fine = 2 * d.enlarge(w * 2, h * 2, cols, rows) >= 0.8 * d.enlarge(w, h, cols, rows)
            except OSError:
                fine = True
        s = 4 if fine else self.ui.S
        cv = backdrops.backdrop("wedding", s, platforms=False).copy()
        hero_look, other_look, friends = self.wedding_looks()
        pets = [R.CREATURES["starter"][m.element] for m in st.allies][:5]
        shade = (150, 136, 160)

        def person(look, x, y, k, left):
            if fine:
                k = 0.5                                  # exactly twice the pixels of the usual figure: crisp faces
            cv.ellipse(x, y + 0.5, 8 * k, 1.1, shade)
            trainers.small(look, s, k, flip=left).blit(cv, int(x * s), int(y * s))

        def pet(sid, x, y, h, left):
            spr = creatures.frames(sid, "normal", None, s, h)[0]
            (spr if left else spr.flipped()).blit(cv, int(x * s), int(y * s))

        # the five guests stand below, to either side; nobody stands behind the couple
        # (x, feet y, size, faces left, where their creature sits)
        guests = [(6, 58.5, 0.5, False, (11.5, 59.7, 8)), (17, 57.5, 0.47, False, (22.5, 59.7, 8)),
                  (93.5, 58.5, 0.5, True, (88, 59.7, 8)), (82, 57.5, 0.47, True, (70.5, 52.6, 7)),
                  (28, 56.8, 0.45, False, (35, 59.7, 8))]
        placed = sorted(zip(guests, friends, pets), key=lambda t: t[0][1])
        for (x, y, k, left, at), look, sid in placed:
            person(look, x, y, k, left)
        for (x, y, k, left, (px, py, ph)), look, sid in placed:
            pet(sid, px, py, ph, left)
        person(hero_look, 45, 45.5, 0.46, False)
        person(other_look, 55, 45.5, 0.46, True)
        mine, theirs = self.st.partner, self.hero_data["sweetheart"]["creature"]
        pet(mine, 36.5, 46, 8, False)
        pet(theirs, 63.5, 46, 8, True)
        # and at the foot of the steps, a young one that takes after both of them
        creatures.frames(theirs, "kin", self.hero, s, 9)[0].blit(cv, int(50 * s), int(59.8 * s))
        # the bride's flowers
        bx = 45 + 2.8 if self.hero_data["sex"] == "f" else 55 - 2.8
        for dx, dy, col in ((0, 0, (250, 150, 170)), (-1, -1, (255, 246, 214)), (1, -1, (255, 236, 240)), (0, 1, (110, 170, 110))):
            cv.set(bx + dx, 37 + dy, col)
        return cv

    def wedding(self):
        """No words. The screen goes dark, and comes back on the wedding."""
        ui = self.ui
        dark = Canvas(100, 60, scale=ui.S, fill=(0, 0, 0))
        ui.take()
        ui.pause(lambda: dark, 26, [])
        sound.music("wedding")
        self.last_scene = self.wedding_scene()
        ui.pause(lambda: self.last_scene, 60, [])
        ui.take()

    def closing(self, lines, last):
        st = Stage(self.ui, "title", branded=True)
        rows = [[(WHITE, "  " + line)] for line in lines][:4]
        rows += [[]] * (4 - len(rows)) + [[(GOLD, "  " + last)]]
        self.ui.take()
        self.ui.pause(st.draw, 20, rows)
        self.ui.take()
        while True:
            self.ui.frame(st.draw(), rows)
            if self.ui.advanced():
                return

    def end(self):
        """THE END, under the wedding. The picture says the rest."""
        end = STORY["end"]
        scene = self.last_scene
        rows = [[], [(GOLD, "  " + end["title"])], [],
                [(GREY, "  " + end["stats"].format(losses=self.st.losses, turns=self.st.turns))],
                [(GOLD, "  " + end["again"])]]
        self.ui.take()
        while True:
            self.ui.frame(scene, rows)
            if self.ui.advanced():
                return

    # =====================================================================
    # The two ways to play
    # =====================================================================
    def play_trial(self, hero, partner=None):
        self.trial = True
        self.journal = S.Journal()                     # kept in memory only
        try:
            st = S.State(hero, partner)
            cfg = T["trial"]
            st.party[0].team = [R.Mon(st.partner, cfg["hero_level"])]
            self.setup(st)
            sound.music("road")
            stg = Stage(self.ui, hero)
            self.play("trial_start", stage=stg)
            for key in ("hero_intro", "news_still", "news"):     # the news, told over still pictures
                self.play(key, stage=stg)
            self.lord_encounter(0, st.order[0])
            st.party[1].team = [R.make_mon(st.order[0], level=cfg["hero_level"])]
            for el in st.order[1:]:
                st.party.append(S.Member(el, [R.make_mon(el, level=cfg["hero_level"])]))
            st.rest()
            self.play("trial_bridge", stage=Stage(self.ui, "title"))
            self.citadel()
            self.outro()
            end = STORY["trial_end"]
            self.closing(wrap(end["line"], INNER - 4)[:3], end["again"])
        finally:
            self.trial = False

    def play_journey(self, journal, st=None, intro=False):
        """journal: where the saves are kept. st: a journey to start from
        (otherwise carry on from the journal's current save)."""
        self.trial = False
        self.journal = journal
        self.entry = None
        self.setup(st or journal.get())
        if intro:
            stg = Stage(self.ui, self.st.hero)
            self.play("hero_intro", stage=stg)
            self.news = True                           # the news comes to you at home, on the map
        while True:
            self.explore()
            if self.citadel():
                break
        self.outro()
        self.end()
        journal.finished = True                        # its saves stay, to go back to
        journal.write()

    def run(self):
        """One visit to the title screen and whatever is chosen there."""
        pick, journal = self.title_menu()
        if pick == "continue":
            self.play_journey(journal)
        elif pick == "trial":
            self.play_trial(*self.choose_hero())
        else:
            journeys = journal
            self.intro()
            while True:
                el, sid = self.choose_hero()
                if el not in journeys or self.no_save:
                    break
                stg = Stage(self.ui, el)
                stg.show(("trainer", R.HEROES[el]["look"]))
                name = R.HEROES[el]["name"]
                old = journeys[el]
                where = "finished" if old.finished else S.describe(old.saves[old.current]["state"])[0]
                q = STORY["menu"]["replace"].format(hero=name, where=where)
                if self.ask(stg.draw, q, ["Begin again as %s" % name, "Choose someone else"], start=1) == 0:
                    break
            fresh = S.Journal(None if self.no_save else S.journey_path(el, self.save_dir))
            self.play_journey(fresh, S.State(el, sid), intro=True)
