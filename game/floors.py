"""The Citadel's floors: each one is its Master's home ground, a map you walk through
before you meet them at the stairs up.

The Rift under the Citadel strengthens every nature, and each Master has lived on
their floor with their creatures long enough for it to turn into their nature's
ground. Nobody built any of it to stop you: the doors are all open. It wears you
down, which is why they let you in.

Up here your companions' creatures can use their natures outside a fight, and
every power is a plain tool you can use on any tile next to you (free, as often as
you like):

    soil       raise a pillar (one at a time: raising another lowers the first). It blocks a
               gust or a current (past it, all is still); in a hole it rises only to fill it, so
               you can walk over. Not in deep water, and not through iron plates.
    root       grow a knot of vines (one at a time): something to hold on to in a gust or a
               current, a mat to stand on in deep water, wood to stand on over a live plate,
               roots that hold cracked floor together. Vines burn, and pass fire on.
    flame      set dry brush or briars alight (and everything dry touching it); light a brazier
    wave       soak brush or briars, so they won't burn; spray out burning floor, up to three
               tiles in a line (each flares up again six of your steps later). Not a grate the
               bellows blast fire up through: water just hisses off it.
    breeze     blow loose brush along until it hits something
    lightning  start the floor's machine, which swaps its vents, sluices, bellows or plates over

This file holds the rules, pure, so a solver can check every floor can be finished
and the robot can find its way. The maps are in floormaps.py, the walking scene in
floorscene.py.

The key to the maps:
    #  wall          X  stairs up      M  the Master    S  where you come in   +  a landing
    .  floor         K  the machine    i  a brazier (unlit)
    >  <  ^  v       a vent or sluice, always on
    r  l  u  d       one that runs at first (the machine stops it)
    R  L  U  D       one that's still at first (the machine starts it)
    b  dry brush (loose)     z  briars (rooted: they burn, but won't blow away)
    ~  deep water            ,  shallow water (you can wade)
    F  burning floor (the bellows can damp it)    E  cold embers (the bellows can light them)
    Q  a grate, blazing (only the bellows damp it)   W  a cold grate (the bellows set it blazing)
    o  a boulder (walk into it to push)   c  cracked floor (gives way once you've crossed it)
    h  a hole               y  a living vine bridging a hole (it burns, and passes fire on)
    e  a live plate (the machine can cut it)       g  a dead plate (the machine can make it live)
"""
import heapq
from typing import NamedTuple

from .floormaps import FLOORS

DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
DIR_OF = {v: k for k, v in DIRS.items()}
POWERS = ("soil", "root", "flame", "wave", "breeze", "lightning")
DOUSE = 6                   # steps a doused patch stays out

VENTS = {">": (1, 0), "<": (-1, 0), "^": (0, -1), "v": (0, 1)}
GROUP_A = {"r": (1, 0), "l": (-1, 0), "u": (0, -1), "d": (0, 1)}
GROUP_B = {"R": (1, 0), "L": (-1, 0), "U": (0, -1), "D": (0, 1)}
SOLID = set("#XKi") | set(VENTS) | set(GROUP_A) | set(GROUP_B)
WATER = set("~,")


class Puzzle(NamedTuple):
    """Everything about a floor that changes (all of it hashable, for the solver)."""
    pillar: object          # where the pillar stands, or None
    vine: object            # where the vines are, or None
    swapped: bool           # the machine has been started (vents, sluices, bellows, plates swapped)
    brush: frozenset        # brush and briars still there
    wet: frozenset          # soaked ones
    boulders: frozenset
    holes: frozenset        # open holes (cracked floor that's given way, old shafts), not yet filled
    gone: frozenset         # cracked floor that has given way (filled or not)
    doused: frozenset       # (tile, steps left) for burning floor sprayed out for a while
    bridges: frozenset      # vine bridges still over their holes


class Layout:
    """A floor's fixed parts, read from its map, and the rules for moving and using powers on it."""

    def __init__(self, element):
        spec = FLOORS[element]
        self.element = element
        self.name = spec["name"]
        self.medium = spec.get("medium", "air")
        self.dark = spec.get("dark", False)
        rows = [list(r) for r in spec["rows"]]
        self.h, self.w = len(rows), len(rows[0])
        assert all(len(r) == self.w for r in rows), element
        self.brush, self.briars, self.boulders, self.holes = set(), set(), set(), set()
        self.cracks, self.lamps, self.boxes, self.bridges, self.grates = set(), set(), set(), set(), set()
        self.fire = {"A": set(), "B": set()}
        self.plates = {"A": set(), "B": set()}
        self.landings = set(spec["landings"])
        self.vents = {}                                   # pos -> (dir, group)
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                p = (x, y)
                if ch == "S":
                    self.start = p
                    self.landings.add(p)
                    row[x] = "."
                elif ch == "+":
                    self.landings.add(p)
                    row[x] = "."
                elif ch in "bz":
                    self.brush.add(p)
                    if ch == "z":
                        self.briars.add(p)
                    row[x] = "."
                elif ch == "o":
                    self.boulders.add(p)
                    row[x] = "."
                elif ch in "hy":
                    self.holes.add(p)
                    if ch == "y":
                        self.bridges.add(p)
                    row[x] = "."
                elif ch == "c":
                    self.cracks.add(p)
                elif ch in "FEQW":
                    self.fire["A" if ch in "FQ" else "B"].add(p)
                    if ch in "QW":
                        self.grates.add(p)
                elif ch in "eg":
                    self.plates["A" if ch == "e" else "B"].add(p)
                elif ch == "M":
                    self.master = p
                elif ch == "X":
                    self.stairs = p
                elif ch == "K":
                    self.boxes.add(p)
                elif ch == "i":
                    self.lamps.add(p)
                if ch in VENTS:
                    self.vents[p] = (VENTS[ch], None)
                elif ch in GROUP_A:
                    self.vents[p] = (GROUP_A[ch], "A")
                elif ch in GROUP_B:
                    self.vents[p] = (GROUP_B[ch], "B")
        self.grid = ["".join(r) for r in rows]
        self.wet = {tuple(p) for p in spec.get("wet", [])}           # brush soaked from the start
        self.creature_spots = spec["creatures"]
        self.wisp_paths = spec["wisps"]
        self.master_facing = spec["master_facing"]
        self.rooms = spec["rooms"]
        for c in self.creature_spots:                      # creatures' pictures face you: they look down the map
            assert c.get("facing", "down") == "down", c
            if c["kind"] == "patrol":
                assert c["route"][0][1] == c["route"][1][1], c
        boxed = {(x, y) for (x0, y0, x1, y1), _ in self.rooms for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
        self.doors = {(x, y) for y in range(self.h) for x in range(self.w)
                      if self.grid[y][x] not in SOLID and (x, y) not in boxed}
        self.patch_of = {}                                 # burning floor and plates: tile -> its patch
        for kind, groups in (("fire", self.fire), ("plate", self.plates)):
            for g, tiles in groups.items():
                seen = set()
                for t in sorted(tiles):
                    if t in seen:
                        continue
                    todo, part = [t], set()
                    while todo:
                        q = todo.pop()
                        if q in part:
                            continue
                        part.add(q)
                        for dx, dy in DIRS.values():
                            n = (q[0] + dx, q[1] + dy)
                            if n in tiles and n not in part:
                                todo.append(n)
                    seen |= part
                    key = (kind, g, min(part))
                    for q in part:
                        self.patch_of[q] = key
        self._wind = {}
        self._useful = None

    def ch(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.grid[y][x]
        return "#"

    def wall(self, x, y):
        return self.ch(x, y) in SOLID or (x, y) == self.master

    def fresh(self):
        return Puzzle(None, None, False, frozenset(self.brush), frozenset(self.wet), frozenset(self.boulders),
                      frozenset(self.holes), frozenset(), frozenset(), frozenset(self.bridges))

    # ----- what's where -------------------------------------------------------------------
    def pillar_flush(self, pz):
        """A pillar raised in a hole only fills it: you can walk over it."""
        return pz.pillar is not None and pz.pillar in pz.holes

    def blocks(self, pz, pos):
        """Solid, for walking, for gusts and currents, for sight: walls, the pillar, brush, boulders."""
        if self.wall(*pos) or pos in pz.brush or pos in pz.boulders:
            return True
        return pos == pz.pillar and pos not in pz.holes

    def burning(self, pz, pos):
        g = "B" if pz.swapped else "A"
        if pos not in self.fire[g]:
            return False
        return not any(p == pos for p, _ in pz.doused)

    def live(self, pz, pos):
        g = "B" if pz.swapped else "A"
        if pos not in self.plates[g] or pos == pz.vine:
            return False
        return True

    def hazard(self, pz, pos):
        """Why you can't stay where you are, if you can't: burning, a live plate, deep still water, a hole."""
        if self.burning(pz, pos):
            return "fire"
        if self.live(pz, pos):
            return "shock"
        if pos in pz.holes and pos != pz.pillar and pos not in pz.bridges:
            return "fall"
        if self.ch(*pos) == "~" and pos != pz.vine and pos not in self.wind(pz) and not self.blocks(pz, pos):
            return "sink"
        return None

    def blowing(self, pz, vent):
        d, group = self.vents[vent]
        return group is None or (group == "A") != pz.swapped

    def lane(self, pz, vent):
        """The tiles a vent's gust (or a sluice's current) runs over, nearest first (none while it's still)."""
        if not self.blowing(pz, vent):
            return []
        (dx, dy), _ = self.vents[vent]
        out, (x, y) = [], vent
        while True:
            x, y = x + dx, y + dy
            if self.blocks(pz, (x, y)) or len(out) > 60:
                return out
            if self.medium == "water" and self.ch(x, y) not in WATER:
                return out
            out.append((x, y))

    def wind(self, pz):
        """Which way the gust (or current) runs on each tile it reaches."""
        key = (pz.pillar, pz.swapped, pz.brush, pz.boulders, pz.holes)
        if key not in self._wind:
            w = {}
            for vent, (d, _) in self.vents.items():
                for p in self.lane(pz, vent):
                    w.setdefault(p, d)
            if len(self._wind) > 4000:
                self._wind.clear()
            self._wind[key] = w
        return self._wind[key]

    def enterable(self, pz, pos, others=()):
        """Can you step onto this tile?"""
        if self.blocks(pz, pos) or pos in others:
            return False
        if pos in pz.holes and pos != pz.pillar and pos not in pz.bridges:
            return False
        if self.burning(pz, pos) or self.live(pz, pos):
            return False
        if self.ch(*pos) == "~":
            return pos == pz.vine or pos in self.wind(pz)
        return True

    # ----- moving --------------------------------------------------------------------------
    def settle(self, pz, pos, others=()):
        """Where a gust or current leaves you: carried along until something stops you, or you
        reach the vines and hold on. Returns the tiles you pass, the last where you stop."""
        w = self.wind(pz)
        path = [pos]
        seen = {pos}
        while pos in w and pos != pz.vine:
            dx, dy = w[pos]
            nxt = (pos[0] + dx, pos[1] + dy)
            if not self.enterable(pz, nxt, others) or nxt in seen:
                break
            pos = nxt
            seen.add(pos)
            path.append(pos)
        return path

    def step(self, pz, pos, d, others=()):
        """One step that way: pushing a boulder if one's there, cracked floor giving way behind
        you, doused fire counting down. Returns (the tiles you pass, the floor afterwards);
        no tiles if you can't go that way."""
        dx, dy = DIRS[d]
        nxt = (pos[0] + dx, pos[1] + dy)
        z = pz
        if nxt in z.boulders:                               # push it, if there's room
            dest = (nxt[0] + dx, nxt[1] + dy)
            if dest in z.holes and dest != z.pillar and dest not in z.bridges:     # it drops in and fills the hole
                z = z._replace(boulders=z.boulders - {nxt}, holes=z.holes - {dest})
            elif (not self.blocks(z, dest) and dest not in others and (dest not in z.holes or dest in z.bridges)
                  and self.ch(*dest) not in WATER and not self.burning(z, dest)):
                z = z._replace(boulders=(z.boulders - {nxt}) | {dest})
            else:
                return [], pz
        elif not self.enterable(z, nxt, others):
            return [], pz
        if pos in self.cracks and pos not in z.gone and pos != z.vine:     # it gives way behind you
            z = z._replace(gone=z.gone | {pos}, holes=z.holes | {pos})
        path = self.settle(z, nxt, others)
        z = self.tick(z, len(path))
        return path, z

    def tick(self, pz, steps):
        """Doused fire counts down as you walk; at nothing it flares up again."""
        if not pz.doused:
            return pz
        left = frozenset((p, n - steps) for p, n in pz.doused if n - steps > 0)
        return pz._replace(doused=left)

    # ----- powers --------------------------------------------------------------------------
    def can_build(self, pz, t, others=()):
        return not self.blocks(pz, t) and t not in others and t not in self.landings and not self.burning(pz, t)

    def use(self, pz, power, pos, d, others=()):
        """A companion's creature uses its power on the tile that way.
        Returns (new state, what happened) or (None, why not)."""
        dx, dy = DIRS[d]
        t = (pos[0] + dx, pos[1] + dy)
        if power == "soil":
            if t == pz.pillar:
                return None, "pillar_there"
            if self.ch(*t) == "~":
                return None, "soil_deep"
            if t in self.plates["A"] or t in self.plates["B"]:
                return None, "soil_iron"
            if not self.can_build(pz, t, others) or t == pz.vine or t in self.fire["A"] | self.fire["B"]:
                return None, "soil_no"
            return pz._replace(pillar=t), "soil_hole" if t in pz.holes else "soil"
        if power == "root":
            if t == pz.vine:
                return None, "vine_there"
            if t in pz.holes:
                return None, "root_hole"
            if not self.can_build(pz, t, others) or t in self.fire["A"] | self.fire["B"]:
                return None, "root_no"
            return pz._replace(vine=t), "root"
        if power == "flame":
            if t in self.lamps:
                return pz, "lamp"
            if t not in pz.brush and t not in pz.bridges and t != pz.vine:
                return None, "flame_no"
            if t in pz.wet:
                return None, "flame_wet"
            burn, vine = self.burning_from(pz, t)
            return pz._replace(brush=pz.brush - burn, bridges=pz.bridges - burn,
                               vine=None if vine else pz.vine), "flame"
        if power == "wave":
            if self.burning(pz, t):                        # a spray: up to three tiles in a line
                out, at = [], t
                for _ in range(3):
                    if self.blocks(pz, at):
                        break
                    if self.burning(pz, at) and at not in self.grates:
                        out.append(at)
                    at = (at[0] + dx, at[1] + dy)
                if not out:
                    return None, "wave_grate"
                keep = frozenset((p, n) for p, n in pz.doused if p not in out)
                return pz._replace(doused=keep | {(p, DOUSE) for p in out}), "wave_fire"
            if t not in pz.brush and t not in pz.bridges:
                return None, "wave_no"
            if t in pz.wet:
                return None, "wave_wet"
            return pz._replace(wet=pz.wet | {t}), "wave"
        if power == "breeze":
            if t not in pz.brush:
                return None, "breeze_no"
            if t in self.briars:
                return None, "breeze_rooted"
            rest = pz._replace(brush=pz.brush - {t})
            at = t
            while True:
                nxt = (at[0] + dx, at[1] + dy)
                if (self.blocks(rest, nxt) or nxt in others or nxt == pos or nxt in rest.holes
                        or self.ch(*nxt) == "~" or self.burning(rest, nxt)):
                    break
                at = nxt
            if at == t:
                return None, "breeze_stuck"
            wet = pz.wet - {t} | ({at} if t in pz.wet else set())
            return pz._replace(brush=rest.brush | {at}, wet=frozenset(wet)), "breeze"
        if power == "lightning":
            if t not in self.boxes:
                return None, "lightning_no"
            return pz._replace(swapped=not pz.swapped), "lightning"
        raise ValueError(power)

    def burning_from(self, pz, t):
        """The pile set alight, and every dry pile touching it (vines too, which pass it on).
        Returns (what burns, whether the vines went up)."""
        vine = t == pz.vine
        burn, todo = ({t} if not vine else set()), [t]
        dry = (pz.brush | pz.bridges) - pz.wet
        while todo:
            x, y = todo.pop()
            for dx, dy in DIRS.values():
                n = (x + dx, y + dy)
                if n == pz.vine and not vine:
                    vine = True
                    todo.append(n)
                elif n in dry and n not in burn:
                    burn.add(n)
                    todo.append(n)
        return frozenset(burn), vine

    def at_master(self, pos, pz):
        """In the Master's sight: straight ahead of them, nothing in between."""
        return pos in self.gaze_tiles(pz, self.master, self.master_facing)

    def gaze_tiles(self, pz, at, facing, reach=4):
        dx, dy = DIRS[facing]
        out, (x, y) = [], at
        for _ in range(reach):
            x, y = x + dx, y + dy
            if self.blocks(pz, (x, y)):
                break
            out.append((x, y))
        return out

    # ----- the solver ----------------------------------------------------------------------
    def useful(self, pz):
        """Tiles worth putting a pillar or vines on: wherever a gust or current could run, a
        creature's gaze could reach, water, holes, cracks, plates."""
        if self._useful is None:
            tiles = set(self.holes) | self.cracks | self.plates["A"] | self.plates["B"] | self.boxes
            tiles |= {(x, y) for y in range(self.h) for x in range(self.w) if self.ch(x, y) in WATER}
            for sw in (False, True):
                p = pz._replace(swapped=sw, pillar=None, brush=frozenset(), boulders=frozenset())
                for v in self.vents:
                    tiles.update(self.lane(p, v))
            for c in self.creature_spots:
                if c["kind"] == "look":
                    tiles.update(self.gaze_tiles(pz._replace(pillar=None), c["at"], "down"))
            self._useful = tiles
        return self._useful

    def room_of(self, pos):
        for i, ((x0, y0, x1, y1), _) in enumerate(self.rooms):
            if x0 <= pos[0] <= x1 and y0 <= pos[1] <= y1:
                return i
        return None

    def solve_room(self, pos, pz, others=(), limit=300000, powers=POWERS):
        """The shortest way out of the room you're in: to the next room's landing (or, in the
        last room, into the Master's sight). Quick enough for the robot to use as it goes."""
        i = self.room_of(pos)
        if i is None:                                          # in a doorway: the room it leads into
            i = min(range(len(self.rooms)), key=lambda j: abs(self.rooms[j][1][0] - pos[0]) + abs(self.rooms[j][1][1] - pos[1]))
            i = max(0, i - 1)
        return self.solve_from(pos, pz, i, others, limit, powers)

    def solve_from(self, pos, pz, i, others=(), limit=300000, powers=POWERS, watch=()):
        box = self.rooms[i][0]
        last = i == len(self.rooms) - 1
        target = None if last else self.rooms[i + 1][1]

        def done(p, z):
            return self.at_master(p, z) if last else p == target

        def ok(p, z):
            return p in self.doors or (box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3]) or done(p, z)
        useful = self.useful(pz)
        if last:                                           # aim for where the Master can see you
            goals = self.gaze_tiles(self.fresh()._replace(brush=frozenset(), boulders=frozenset()),
                                    self.master, self.master_facing) or [self.master]
        else:
            goals = [target]

        def h(p):
            return min(abs(p[0] - g[0]) + abs(p[1] - g[1]) for g in goals)
        start = (pos, pz)
        prev = {start: None}
        cost = {start: 0}
        n = 0
        todo = [(h(pos), 0, n, start)]
        while todo:
            _, g, _, node = heapq.heappop(todo)
            p, z = node
            if g > cost[node]:
                continue
            if done(p, z):
                plan = []
                while prev[node]:
                    node, act = prev[node]
                    plan.append(act)
                return plan[::-1]
            if len(prev) > limit:
                return None

            def visit(nxt, act):
                nonlocal n
                if nxt not in cost or cost[nxt] > g + 1:
                    cost[nxt] = g + 1
                    prev[nxt] = (node, act)
                    n += 1
                    heapq.heappush(todo, (g + 1 + h(nxt[0]), g + 1, n, nxt))
            for d in DIRS:
                path, z2 = self.step(z, p, d, others)
                if path and watch and self.watched(z2, path, watch):
                    continue
                if path and ok(path[-1], z2) and not self.hazard(z2, path[-1]):
                    visit((path[-1], z2), ("go", d))
                dx, dy = DIRS[d]
                t = (p[0] + dx, p[1] + dy)
                for power in powers:
                    if power in ("soil", "root") and (t not in useful or not ok(t, z)):
                        continue
                    z2, what = self.use(z, power, p, d, others)
                    if z2 is None or what == "lamp":
                        continue
                    end_path = self.settle(z2, p, others)
                    end = end_path[-1]
                    if self.hazard(z2, end) or (watch and self.watched(z2, end_path, watch)):
                        continue
                    visit((end, z2), ("use", power, d))
        return None

    def watched(self, pz, tiles, watch):
        """Would any of these lookouts (pos, reach) see you on any of these tiles?"""
        seen = set()
        for at, reach in watch:
            seen.update(self.gaze_tiles(pz, at, "down", reach))
        return any(t in seen for t in tiles)

    def check(self, limit=400000):
        """For designing: solve every room in turn from the start (following the shortest plan
        through each), and which powers each room can't do without. Returns a report."""
        pos, pz = self.start, self.fresh()
        report = []
        for i in range(len(self.rooms)):
            plan = self.solve_from(pos, pz, i, limit=limit)
            if plan is None:
                report.append((i, None, []))
                return report
            needs = [pw for pw in POWERS
                     if self.solve_from(pos, pz, i, limit=limit, powers=[x for x in POWERS if x != pw]) is None]
            report.append((i, plan, needs))
            for a in plan:
                if a[0] == "go":
                    path, pz = self.step(pz, pos, a[1])
                    pos = path[-1]
                else:
                    pz, _ = self.use(pz, a[1], pos, a[2])
                    pos = self.settle(pz, pos)[-1]
        return report


from .floorscene import Loose, Scene, Wisp, robot_pilot  # noqa: E402,F401  (the walking scene)
