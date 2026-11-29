"""The Citadel's floors, one for each Master's nature (see floors.py for the rules).

Each floor:
    name            what the floor is called
    rows            the map, one character a tile (the key is in floors.py)
    creatures       places for the Master's loose creatures, in the order they're used: a floor
                    uses as many as the Master has free places (four on the first floor, none on
                    the fifth). A lookout stands looking left or right; a patrol walks to and fro
                    along a row.
    wisps           the wisps, in the order they're used (none on the first floor, four on the
                    fifth): a vent or sluice (x, y), whose gust or current carries the wisp, or a
                    route [(x, y), ...] it drifts to and fro along
    landings        where a wisp (or a flare-up, or a shock) throws you back to: each room's way in
    master_facing   which way the Master looks, from where they wait by the stairs
    rooms           the rooms in the order you go through them: (left, top, right, bottom) and the
                    room's landing
    medium          what the vents blow through: "air" (gusts over any floor) or "water"
                    (currents, over water only)
    dark            the floor is unlit, but for braziers you light and a little way round you
    wet             brush soaked from the start
"""


def build(w, h, steps):
    """A map from a list of drawing steps: ("fill", x0, y0, x1, y1, ch) and ("put", x, y, ch)."""
    g = [["#"] * w for _ in range(h)]
    for st in steps:
        if st[0] == "fill":
            _, x0, y0, x1, y1, ch = st
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    g[y][x] = ch
        else:
            _, x, y, ch = st
            g[y][x] = ch
    return ["".join(r) for r in g]


FLOORS = {
    "breeze": dict(
        name="The Gale Hall",
        rows=[
            "#X#####DD########K########",   # 0
            "#M.##....#...............#",   # 1
            ">bbb#....#...............#",   # 2
            ">..b#....................#",   # 3
            "#...#....................#",   # 4
            "#........................#",   # 5
            "#...###...........+......#",   # 6
            "##########uuuu####.#######",   # 7
            "######...................#",   # 8
            "######...................#",   # 9
            "#........................<",   # 10
            "#........................<",   # 11
            "#........................#",   # 12
            "#..........+.............#",   # 13
            "###########.##############",   # 14
            "#..........b.#############",   # 15
            "#............#############",   # 16
            ">............#############",   # 17
            "#............#############",   # 18
            "#............#############",   # 19
            "#.S..........#############",   # 20
            "##########################",   # 21
        ],
        creatures=[
            dict(kind="patrol", route=[(8, 9), (16, 9)]),
            dict(kind="look", at=(3, 15)),
            dict(kind="patrol", route=[(15, 2), (22, 2)]),
            dict(kind="look", at=(7, 8)),
        ],
        wisps=[(0, 17), (25, 10), (0, 3), (12, 7)],
        landings={(2, 20), (11, 13), (18, 6), (3, 5)},
        master_facing="right",
        rooms=[((1, 15, 12, 20), (2, 20)), ((1, 8, 24, 13), (11, 13)), ((5, 1, 24, 6), (18, 6)), ((1, 1, 3, 6), (3, 5))],
        medium="air",
    ),
    "wave": dict(
        name="The Flooded Halls",
        rows=build(26, 22, [
            # the first room: the current would sweep you past the one way out; vines to hold on by
            ("fill", 1, 15, 14, 20, "."), ("fill", 1, 16, 14, 17, "~"), ("put", 7, 16, ","),
            ("put", 0, 17, ">"), ("put", 2, 20, "S"), ("put", 13, 14, "."), ("fill", 1, 15, 6, 15, "#"),
            ("fill", 8, 15, 14, 15, "#"), ("fill", 1, 14, 14, 14, "#"), ("put", 7, 14, "."),
            # the river: a pillar on the shallows stops the current; vines to cross the still water
            ("fill", 1, 8, 24, 13, "."), ("fill", 1, 9, 24, 10, "~"), ("put", 19, 10, ","), ("put", 0, 10, ">"),
            ("put", 7, 13, "+"), ("put", 18, 7, "."), ("fill", 20, 8, 24, 8, "#"),
            # the lake: the sluice machine swaps the currents over
            ("fill", 5, 1, 24, 6, "."), ("fill", 7, 1, 14, 6, "~"), ("put", 14, 5, ","), ("put", 15, 4, "L"),
            ("put", 14, 7, "u"), ("put", 17, 0, "K"), ("put", 18, 6, "+"), ("put", 4, 5, "."),
            # the Master, across the moat; soaked driftwood in the way
            ("fill", 1, 1, 3, 6, "."), ("fill", 1, 2, 3, 4, "~"), ("put", 2, 1, "M"), ("put", 2, 0, "X"),
            ("put", 2, 5, "b"),
        ]),
        wet=[(2, 5)],
        creatures=[
            dict(kind="patrol", route=[(3, 11), (12, 11)]),
            dict(kind="look", at=(10, 18)),
            dict(kind="patrol", route=[(16, 1), (22, 1)]),
            dict(kind="look", at=(24, 1)),
        ],
        wisps=[(0, 10), (0, 17), (15, 4), (14, 7)],
        landings={(2, 20), (7, 13), (18, 6), (3, 5)},
        master_facing="down",
        rooms=[((1, 15, 14, 20), (2, 20)), ((1, 8, 24, 13), (7, 13)), ((5, 1, 24, 6), (18, 6)), ((1, 1, 3, 6), (3, 5))],
        medium="water",
    ),
    "flame": dict(
        name="The Furnace",
        rows=build(26, 22, [
            # the first room: a band of burning floor; put it out, and cross before it flares up again
            ("fill", 1, 15, 12, 20, "."), ("fill", 1, 16, 12, 17, "F"), ("put", 2, 20, "S"), ("put", 11, 14, "."),
            # the long corridor: grates in it blaze too hot for water. The bellows damp them, and light the far end
            ("fill", 8, 12, 14, 13, "."), ("put", 11, 13, "+"), ("put", 8, 11, "K"),
            ("fill", 15, 12, 20, 12, "F"), ("fill", 20, 9, 20, 11, "F"), ("put", 18, 12, "Q"), ("put", 20, 10, "Q"),
            ("put", 20, 8, "E"), ("put", 20, 7, "."),
            # the last room: patches that burn by turns, then a wall of kindling before the Master
            ("fill", 1, 1, 24, 6, "."), ("fill", 16, 1, 18, 6, "E"), ("fill", 12, 1, 14, 6, "F"),
            ("fill", 9, 1, 11, 6, "E"), ("fill", 4, 1, 4, 6, "b"), ("put", 2, 1, "M"), ("put", 2, 0, "X"),
            ("put", 20, 6, "+"),
        ]),
        creatures=[
            dict(kind="patrol", route=[(8, 12), (13, 12)]),
            dict(kind="look", at=(10, 15)),
            dict(kind="patrol", route=[(19, 1), (23, 1)]),
            dict(kind="look", at=(6, 1)),
        ],
        wisps=[[(1, 19), (12, 19)], [(9, 13), (14, 13)], [(15, 1), (15, 6)], [(8, 1), (8, 6)]],
        landings={(2, 20), (11, 13), (20, 6)},
        master_facing="down",
        rooms=[((1, 15, 12, 20), (2, 20)), ((1, 8, 24, 13), (11, 13)), ((1, 1, 24, 6), (20, 6))],
    ),
    "root": dict(
        name="The Overgrowth",
        rows=build(26, 22, [
            # the first room: a hedge of briars across the way; fire runs through everything that touches
            ("fill", 1, 15, 12, 20, "."), ("fill", 1, 16, 12, 16, "z"), ("put", 11, 15, "b"), ("put", 2, 20, "S"),
            ("put", 11, 14, "."), ("put", 3, 18, "z"), ("put", 9, 19, "z"), ("put", 10, 19, "z"),
            # the split floor: one vine bridge over the crack, and briars right behind it
            ("fill", 1, 8, 24, 13, "."), ("fill", 1, 10, 24, 10, "h"), ("put", 16, 10, "y"),
            ("fill", 1, 9, 24, 9, "z"), ("put", 11, 13, "+"), ("put", 18, 7, "."), ("put", 5, 12, "z"), ("put", 21, 12, "b"),
            # the Master's room: briars in the way, behind a pool you can't wade
            ("fill", 1, 1, 24, 6, "."), ("fill", 1, 2, 3, 3, "z"), ("fill", 4, 1, 4, 6, "~"),
            ("put", 2, 1, "M"), ("put", 2, 0, "X"), ("put", 18, 6, "+"),
            ("put", 9, 2, "z"), ("put", 10, 2, "z"), ("put", 14, 4, "z"), ("put", 20, 3, "b"),
        ]),
        creatures=[
            dict(kind="patrol", route=[(3, 12), (10, 12)]),
            dict(kind="look", at=(6, 15)),
            dict(kind="patrol", route=[(14, 1), (22, 1)]),
            dict(kind="look", at=(24, 1)),
        ],
        wisps=[[(1, 18), (12, 18)], [(1, 11), (24, 11)], [(5, 1), (5, 6)], [(12, 1), (12, 6)]],
        landings={(2, 20), (11, 13), (18, 6)},
        master_facing="down",
        rooms=[((1, 15, 12, 20), (2, 20)), ((1, 8, 24, 13), (11, 13)), ((1, 1, 24, 6), (18, 6))],
    ),
    "soil": dict(
        name="The Quarry",
        rows=build(26, 22, [
            # the first room: a boulder in the gap (walk into it to push); cracked floor gives way behind you
            ("fill", 1, 15, 12, 20, "."), ("fill", 1, 17, 12, 17, "#"), ("put", 6, 17, "o"), ("put", 2, 20, "S"),
            ("put", 5, 18, "c"), ("put", 6, 18, "c"), ("put", 7, 18, "c"), ("put", 11, 14, "."),
            # the pit, two deep: fill it with boulders (in the right order), or let earth fill one hole
            ("fill", 1, 8, 24, 13, "."), ("fill", 1, 10, 24, 11, "h"), ("put", 8, 12, "o"), ("put", 16, 12, "o"),
            ("put", 8, 13, "c"), ("put", 16, 13, "c"), ("put", 11, 13, "+"), ("put", 18, 7, "."),
            ("put", 3, 12, "c"), ("put", 21, 13, "c"),
            # the Master's room: a cutting to fill, and a boulder in the Master's way
            ("fill", 1, 1, 24, 6, "."), ("fill", 10, 1, 10, 6, "h"), ("put", 13, 3, "o"), ("put", 2, 3, "o"),
            ("put", 2, 1, "M"), ("put", 2, 0, "X"), ("put", 18, 6, "+"), ("put", 6, 2, "b"), ("put", 7, 5, "b"),
            ("fill", 3, 4, 3, 6, "c"),
        ]),
        creatures=[
            dict(kind="patrol", route=[(14, 9), (22, 9)]),
            dict(kind="look", at=(3, 15)),
            dict(kind="patrol", route=[(13, 1), (22, 1)]),
            dict(kind="look", at=(24, 1)),
        ],
        wisps=[[(1, 19), (12, 19)], [(1, 9), (24, 9)], [(11, 1), (11, 6)], [(6, 1), (6, 6)]],
        landings={(2, 20), (11, 13), (18, 6)},
        master_facing="down",
        rooms=[((1, 15, 12, 20), (2, 20)), ((1, 8, 24, 13), (11, 13)), ((1, 1, 24, 6), (18, 6))],
    ),
    "lightning": dict(
        name="The Dynamo",
        rows=build(26, 22, [
            # the first room: a live plate across the way (vines are wood: stand on them to cross)
            ("fill", 1, 15, 12, 20, "."), ("fill", 1, 17, 12, 17, "e"), ("put", 2, 20, "S"), ("put", 11, 14, "."),
            ("put", 1, 15, "i"), ("put", 12, 20, "i"),
            # too wide to cross: the machine cuts these plates (and makes the far ones live)
            ("fill", 1, 8, 24, 13, "."), ("fill", 1, 9, 24, 11, "e"), ("fill", 1, 8, 24, 8, "g"),
            ("put", 20, 14, "K"), ("put", 20, 13, "e"), ("put", 11, 13, "+"), ("put", 18, 7, "."),
            ("put", 1, 12, "i"), ("put", 24, 12, "i"),
            # the Master's room: a strip too wide for vines, its own machine, and another strip beyond
            ("fill", 1, 1, 24, 6, "."), ("fill", 12, 1, 13, 6, "g"), ("fill", 8, 1, 8, 6, "e"), ("put", 16, 0, "K"),
            ("put", 2, 1, "M"), ("put", 2, 0, "X"), ("put", 18, 6, "+"), ("put", 23, 1, "i"), ("put", 5, 6, "i"),
        ]),
        creatures=[
            dict(kind="patrol", route=[(3, 12), (15, 12)]),
            dict(kind="look", at=(10, 15)),
            dict(kind="patrol", route=[(14, 2), (22, 2)]),
            dict(kind="look", at=(24, 1)),
        ],
        wisps=[[(1, 19), (11, 19)], [(2, 12), (23, 12)], [(9, 1), (9, 6)], [(13, 1), (13, 6)]],
        landings={(2, 20), (11, 13), (18, 6)},
        master_facing="down",
        rooms=[((1, 15, 12, 20), (2, 20)), ((1, 8, 24, 13), (11, 13)), ((1, 1, 24, 6), (18, 6))],
        dark=True,
    ),
}

