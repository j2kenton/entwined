"""What a journey remembers: the party, the satchel, where you are.

Every save is kept, in the order it was made: arriving somewhere, resting,
a Master joining, reaching a Citadel floor. Going back to an old save deletes
nothing; playing on from it just adds new saves at the end. They all live in
one JSON file.
"""
import json
import os
import time

from . import rules as R

SAVE_DIR = os.path.join(os.path.expanduser("~"), ".entwined")
SAVE_PATH = os.path.join(SAVE_DIR, "journey.json")     # where everything was kept before each hero had a file
SATCHEL_SLOTS = 8           # bundles you can carry alone
PACK_SLOTS = 2              # and each companion's pack adds this many
PER_SLOT = 3
VERSION = 3


class Member:
    """Someone in your party: the hero or an ally, with their team of creatures."""

    def __init__(self, element, team, is_hero=False, heals=None):
        self.element = element
        self.data = R.HEROES[element]
        self.name = self.data["name"]
        self.is_hero = is_hero
        self.team = team
        self.heals = R.TUNING["heal"]["uses"] if heals is None else heals    # healing touches left

    @property
    def speaker(self):
        return (self.name.upper(), tuple(R.ELEMENTS["colour"][self.element]))

    @property
    def standing(self):
        return len(R.living(self.team))


class State:
    def __init__(self, hero, partner=None):
        self.hero = hero
        self.partner = partner or R.CREATURES["starter"][hero]     # the creature you set out with
        self.order = R.land_order(hero)
        self.party = [Member(hero, [R.Mon(self.partner, R.TUNING["start_level"])], is_hero=True)]
        self.stage = 0            # 0 = home land, 1-5 = the five lands, 6 = the Citadel
        self.reached = 0          # the furthest stage you've got to
        self.floor = 0            # Citadel floor reached (0-5)
        self.climbing = False     # inside the Citadel
        self.at_master = False    # on a floor you walk through: already at its Master
        self.bag = {"remedy": 2, "lure_%s_1" % hero: 3}      # (three Plain lures for your own kind)
        self.coins = 20
        self.lands = {}           # stage -> what's remembered about that land
        self.lead = 0             # who fought last (the menus start on them)
        self.weather = None
        self.losses = 0
        self.turns = 0
        self.tips = []            # the tips already given on this journey

    @property
    def me(self):
        return self.party[0]

    @property
    def team(self):
        return self.party[0].team

    @property
    def allies(self):
        return self.party[1:]

    def has(self, element):
        """Is this hero in the party (as you or as an ally)? Used for gifts."""
        return any(m.element == element for m in self.party)

    def member(self, element):
        return next((m for m in self.party if m.element == element), None)

    def land(self):
        """The element of the land you're in."""
        return self.hero if self.stage == 0 else self.order[self.stage - 1]

    # ----- the land you're in ---------------------------------------------
    @property
    def here(self):
        return self.lands.setdefault(str(min(self.stage, 5)), {"pos": None, "picked": [], "camp_used": False})

    @property
    def pos(self):
        """Where you last rested in this land (None until you've arrived)."""
        p = self.here["pos"]
        return tuple(p) if p else None

    @pos.setter
    def pos(self, value):
        self.here["pos"] = list(value) if value else None

    @property
    def lord_beaten(self):
        """Has this land's Lord joined you? (They join in the order of the road.)"""
        return self.stage == 0 or len(self.party) > self.stage

    # ----- satchel --------------------------------------------------------
    def slots_used(self, bag=None):
        bag = self.bag if bag is None else bag
        return sum(-(-n // PER_SLOT) for n in bag.values() if n > 0)

    def can_carry(self, key, n=1):
        bag = dict(self.bag)
        bag[key] = bag.get(key, 0) + n
        return self.slots_used(bag) <= self.slots

    @property
    def slots(self):
        """How many bundles the party can carry between its packs."""
        return SATCHEL_SLOTS + PACK_SLOTS * (len(self.party) - 1)

    def add(self, key, n=1):
        """Put items in the satchel. Returns how many fitted."""
        got = 0
        for _ in range(n):
            if not self.can_carry(key):
                break
            self.bag[key] = self.bag.get(key, 0) + 1
            got += 1
        return got

    def rest(self):
        """A proper rest: every creature back on its feet, every healing touch restored."""
        for m in self.party:
            m.heals = R.TUNING["heal"]["uses"]
            for mon in m.team:
                mon.restore()

    # ----- saving ---------------------------------------------------------
    def key(self):
        """The place you're at: "land:N" or "floor:N"."""
        return "floor:%d" % self.floor if self.stage >= 6 else "land:%d" % self.stage

    def to_dict(self):
        return {
            "hero": self.hero, "partner": self.partner, "stage": self.stage, "reached": self.reached, "floor": self.floor,
            "climbing": self.climbing, "at_master": self.at_master, "bag": self.bag, "coins": self.coins, "lands": self.lands,
            "lead": self.lead, "weather": self.weather, "losses": self.losses, "turns": self.turns, "tips": self.tips,
            "party": [{"element": m.element, "heals": m.heals, "team": [mon.to_dict() for mon in m.team]}
                      for m in self.party],
        }

    @classmethod
    def from_dict(cls, d):
        d = json.loads(json.dumps(d))            # a copy, so the stored save isn't touched
        s = cls(d["hero"], d.get("partner"))      # (journeys saved before you could choose: the usual one)
        s.party = [Member(p["element"], [R.Mon.from_dict(m) for m in p["team"]], is_hero=(i == 0), heals=p["heals"])
                   for i, p in enumerate(d["party"])]
        for k in ("stage", "reached", "floor", "climbing", "bag", "coins", "lands", "lead",
                  "weather", "losses", "turns"):
            setattr(s, k, d[k])
        s.tips = list(d.get("tips", []))
        s.at_master = d.get("at_master", False)
        return s


def describe(d):
    """Where a save was made, and who was with you, in a few words."""
    hero = d["hero"]
    best = max(m["level"] for p in d["party"] for m in p["team"])
    with_ = len(d["party"]) - 1
    company = "alone" if not with_ else ("with %d companion%s" % (with_, "" if with_ == 1 else "s"))
    if d["stage"] >= 6:
        where = "The Citadel, " + ("the top floor" if d["floor"] >= 5 else "floor %d" % (d["floor"] + 1))
    else:
        el = hero if d["stage"] == 0 else R.land_order(hero)[d["stage"] - 1]
        where = R.HEROES[el]["land"]
    return where, "%s, best creature level %d" % (company, best)


class Journal:
    """Every save of one journey, oldest first. With no path it only lives in memory
    (the quick taste, and previews started from the command line).

    Each save is {"state": ..., "what": what happened there, "back": None, or the
    save you had gone back to when this one was made, "when": the time it was made}."""

    def __init__(self, path=None):
        self.path = path
        self.saves = []
        self.current = None           # the save you're playing on from
        self.finished = False         # the journey reached its end (its saves are kept)

    def put(self, st, what):
        """Save the journey as it is now. `what` says what just happened (see timeline.EVENTS)."""
        d = st.to_dict()
        if self.current is not None:
            last = self.saves[self.current]
            if last["what"] == what and _same(last["state"], d):
                return self.write()   # nothing has changed since (trying a floor again, say)
        back = self.current if self.current is not None and self.current != len(self.saves) - 1 else None
        self.saves.append({"state": d, "what": what, "back": back, "when": time.time()})
        self.current = len(self.saves) - 1
        self.finished = False
        return self.write()

    def get(self, i=None):
        return State.from_dict(self.saves[self.current if i is None else i]["state"])

    def go_back(self, i):
        """Play on from an older save. Nothing is deleted."""
        self.current = i
        self.finished = False
        return self.write()

    def write(self):
        if not self.path:
            return True
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"version": VERSION, "current": self.current, "saves": self.saves,
                           "finished": self.finished}, f)
            os.replace(tmp, self.path)
            return True
        except OSError:
            return False


def _same(a, b):
    """Two saved journeys alike in everything but the running totals."""
    skip = ("losses", "turns")
    return {k: v for k, v in a.items() if k not in skip} == {k: v for k, v in b.items() if k not in skip}


def _from_v2(d):
    """A journey saved before every save was kept: its rest points up to where you were, in order."""
    points, current = d["points"], d["current"]

    def order(k):
        return (k.startswith("floor"), int(k.split(":")[1]))
    keys = [k for k in sorted(points, key=order) if order(k) < order(current)] + [current]
    return [{"state": points[k], "what": "saved", "back": None} for k in keys]


def load(path=None):
    """The saved journey, or None if there isn't one (or it can't be read)."""
    path = path or SAVE_PATH
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        j = Journal(path)
        if d.get("version") == 2 and d["current"] in d["points"]:
            j.saves = _from_v2(d)
            j.current = len(j.saves) - 1
        elif d.get("version") == VERSION:
            j.saves, j.current = d["saves"], d["current"]
            j.finished = bool(d.get("finished"))
        else:
            return None
        j.get()                                  # make sure it can be read
        return j
    except (OSError, ValueError, KeyError, TypeError, IndexError, StopIteration):
        return None


def journey_path(hero, folder=None):
    """Each hero's journey has a file of its own."""
    return os.path.join(folder or SAVE_DIR, "journey-%s.json" % hero)


def journeys(folder=None):
    """Every hero's journey on this computer: {hero element: Journal}.

    A journey saved before each hero had a file of their own is first moved into
    its hero's place; the old file is kept beside it, renamed journey-old.json."""
    folder = folder or SAVE_DIR
    old = os.path.join(folder, "journey.json")
    if os.path.exists(old):
        j = load(old)
        if j is not None:
            new = journey_path(j.get().hero, folder)
            moved = os.path.exists(new)
            if not moved:
                j.path = new
                moved = j.write()
            if moved:
                try:
                    os.replace(old, os.path.join(folder, "journey-old.json"))
                except OSError:
                    pass
    out = {}
    for el in R.ORDER:
        j = load(journey_path(el, folder))
        if j is not None:
            out[el] = j
    return out


def last_played(journal):
    """When a journey was last saved, in words: "today", "yesterday", "3 days ago"."""
    import datetime
    try:
        then = datetime.date.fromtimestamp(os.path.getmtime(journal.path))
    except (OSError, TypeError):
        return ""
    days = (datetime.date.today() - then).days
    return "today" if days <= 0 else "yesterday" if days == 1 else "%d days ago" % days


def erase(path=None):
    try:
        os.remove(path or SAVE_PATH)
    except OSError:
        pass
