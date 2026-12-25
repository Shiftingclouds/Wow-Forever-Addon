"""Which zone a place belongs to: the zone tables a player sees creatures, herbs and farms listed under."""
from pathlib import Path

import pytest

from fc_tools import zones
from fc_tools.sources import Places

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "ForeverCompendium_Data"

HILLS, PLAINS, CITY = 10, 11, 12


def square(x0, y0, x1, y1):
    return [x0, y0, x1, y0, x1, y1, x0, y1]


def world(**tables):
    """Two zones side by side whose map rectangles overlap by 200 yards, as the game's do."""
    return {"spf": {"Zones": {HILLS: dict(map=0, minX=0, maxX=1000, minY=0, maxY=1000, low=1, high=10),
                              PLAINS: dict(map=0, minX=800, maxX=1700, minY=0, maxY=900, low=50, high=60)}},
            "zbord": {1: dict(c=0, ui=HILLS, n=100, w=[square(0, 0, 950, 1000)]),
                      2: dict(c=0, ui=PLAINS, n=80, w=[square(950, 0, 1700, 1000)])},
            **tables}


def maps_of(db, key="c1"):
    return [m for m, _, _ in Places(db).spw(key)]


def test_a_creature_near_a_border_is_listed_in_the_zone_it_stands_in():
    db = world(spw={"c1": [[0, 900, 500, 960, 500]]})
    assert maps_of(db) == [HILLS, PLAINS], "both points lie in the smaller rectangle of the plains"


def test_a_hole_in_an_outline_belongs_to_the_zone_inside_it():
    db = world(spw={"c1": [[0, 500, 500]]})
    db["zbord"][1]["w"].append(square(400, 400, 600, 600))
    db["zbord"][3] = dict(c=0, ui=PLAINS, n=4, w=[square(400, 400, 600, 600)])
    db["spf"]["Zones"][PLAINS].update(minX=300)
    assert maps_of(db) == [PLAINS]


def test_where_two_outlines_overlap_the_creatures_own_map_spot_decides():
    db = world(spw={"c1": [[0, 940, 500]], "c2": [[0, 940, 500]]}, spm={"c1": {HILLS: [100, 100]}})
    db["zbord"][2]["w"] = [square(900, 0, 1700, 1000)]
    assert maps_of(db, "c1") == [HILLS]
    assert maps_of(db, "c2") == [PLAINS], "with no spot of its own: the smaller zone"


def test_a_place_marked_on_the_map_in_the_game_beats_the_ground_above_it():
    """A cave runs under the next zone: the game names the cave's own zone, the terrain the other."""
    db = world(spw={"c1": [[0, 1000, 500]], "c2": [[0, 1000, 500]]},
               spm={"c1": {HILLS: [500, 0]}, "c2": {HILLS: [500, 400]}})
    assert maps_of(db, "c1") == [HILLS]
    assert maps_of(db, "c2") == [PLAINS], "a mark somewhere else says nothing about this one"


def test_a_place_in_no_outline_falls_back_to_the_rectangles():
    db = world(spw={"c1": [[0, 100, 100]]})
    db["zbord"] = {9: dict(c=0, n=3, w=[square(0, 0, 200, 200)])}      # an area with no map of its own
    assert maps_of(db) == [HILLS]


def test_the_same_place_marked_twice_counts_once():
    db = world(spw={"o1": [[0, 500, 500, 100, 100]]}, spm={"o1": {HILLS: [500, 500, 300, 300]}})
    assert Places(db).points(["o1"]) == {HILLS: {(.5, .5), (.9, .9), (.3, .3)}}
    # marks rounded to a grid of 2% of the map stand for every spawn point in their cell
    db = world(spw={"c1": [[0, 503, 502, 505, 508]]}, spm={"c1": {HILLS: [490, 490, 710, 710]}})
    assert Places(db).points(["c1"]) == {HILLS: {(.498, .497), (.492, .495), (.71, .71)}}


def test_a_place_off_the_edge_of_its_zones_map_is_left_out():
    """The border of a zone runs beyond its map here and there: no pin can be put at 50, 105."""
    db = world(spw={"c1": [[0, 500, 500, 500, -50]], "c2": [[0, 1100, 850, -50, 500]]})
    db["zbord"][1]["w"] = [square(-100, -100, 1200, 1100)]
    assert Places(db).spw("c1") == [(HILLS, .5, .5)]
    assert maps_of(db, "c2") == [PLAINS], "with no other place, the map that does show this one"
    db["spw"]["c2"] = [[0, -50, 500]]
    assert maps_of(db, "c2") == [], "no map shows it"


def marked(ui_map, wx, wy, *creatures):
    """Marks of `creatures` in the cell of 2% of the map where the world point lies."""
    z = world()["spf"]["Zones"][ui_map]
    x, y = (z["maxY"] - wy) / (z["maxY"] - z["minY"]), (z["maxX"] - wx) / (z["maxX"] - z["minX"])
    return {c: {ui_map: [int(x * 50) * 20 + 10, int(y * 50) * 20 + 10]} for c in creatures}


def test_a_spawn_point_is_in_the_zone_whose_map_others_were_marked_on_at_the_same_spot():
    """The terrain at Digmaster Shovelphlange belongs to Loch Modan, but the game shows the map of
    the Badlands there: eleven others were marked on it at this spot."""
    here = [[0, 900, 500]]                                              # inside the border of the hills
    db = world(spw={"c1": here}, spm=marked(PLAINS, 900, 500, "c2", "o3"))
    assert maps_of(db) == [PLAINS]
    assert Places(db).spw("c1")[0][1:] == pytest.approx((4 / 9, 8 / 9))
    db["spm"] = marked(PLAINS, 900, 500, "c2")
    assert maps_of(db) == [HILLS], "a single mark may be a slip"
    db["spm"] = {**marked(PLAINS, 900, 500, "c2", "o3"), **marked(HILLS, 900, 500, "c4")}
    assert maps_of(db) == [HILLS], "someone was marked here on the map of the hills too"
    db["spm"] = {**marked(PLAINS, 900, 500, "c2", "o3"), **marked(HILLS, 900, 500, "c1")}
    assert maps_of(db) == [HILLS], "the creature's own mark is the best witness"


def test_marks_beside_it_move_nothing_into_or_out_of_a_capital():
    for city, other in ((PLAINS, HILLS), (HILLS, PLAINS)):
        db = world(spw={"c1": [[0, 900, 500]]}, spm=marked(PLAINS, 900, 500, "c2", "o3"))
        as_city = lambda m: 1453 if m == city else m
        db["spf"]["Zones"] = {as_city(m): z for m, z in db["spf"]["Zones"].items()}
        db["spm"] = {k: {as_city(m): xy for m, xy in v.items()} for k, v in db["spm"].items()}
        for border in db["zbord"].values():
            border["ui"] = as_city(border["ui"])
        assert maps_of(db) == [as_city(HILLS)]


def test_marks_beside_it_put_no_old_spawn_point_into_a_zone_forever_added():
    db = world(spw={"c1": [[0, 900, 500]]}, spm=marked(PLAINS, 900, 500, "c2", "o3"))
    db["spf"]["Zones"][PLAINS]["added"] = True
    assert maps_of(db) == [HILLS]


def test_marks_beside_it_move_nothing_off_a_map_it_was_marked_on_itself():
    """The Stonesplinter troggs walk a mountain of Loch Modan. 170 yards below them the Badlands'
    dwarves dig, whose marks say nothing about a trogg that was never marked in the Badlands."""
    others = marked(PLAINS, 900, 500, "c2", "o3")
    db = world(spw={"c1": [[0, 900, 500]]}, spm={**others, "c1": {HILLS: [510, 510]}})
    assert maps_of(db) == [HILLS]
    db["spm"]["c1"] = {HILLS: [510, 510], PLAINS: [510, 510]}
    assert maps_of(db) == [PLAINS], "marked on both maps, though not here: the others decide"


# Ironforge and the Undercity have no outline: height tells them from the land around -----------

def capitals(height, x, y):
    return {"spf": {"Zones": {1455: dict(map=0, minX=-5097, maxX=-4569, minY=-1504, maxY=-714),
                              1426: dict(map=0, minX=-6900, maxX=-3600, minY=-3100, maxY=1800, low=1, high=10),
                              1458: dict(map=0, minX=1238, maxX=1878, minY=-86, maxY=873),
                              1420: dict(map=0, minX=900, maxX=3900, minY=-1500, maxY=3000, low=1, high=10)}},
            "zbord": {1: dict(c=0, ui=1426, n=900, w=[square(-6900, -3100, -3600, 1800)]),
                      85: dict(c=0, ui=1420, n=900, w=[square(900, -1500, 3900, 3000)])},
            "spw": {"c1": [[0, x, y]]}, "spwz": {"c1": [[0, x, y, height]]}}


@pytest.mark.parametrize("height,x,y,expected", [
    (502, -4900, -1000, 1455),      # in the halls
    (640, -4900, -1000, 1426),      # on the mountain above them
    (500, -5030, -840, 1426),       # on the forecourt before the gate
    (-45, 1600, 240, 1458),         # under the ruins
    (60, 1600, 240, 1420),          # in the ruins
])
def test_a_creature_in_ironforge_or_the_undercity_is_listed_there(height, x, y, expected):
    assert maps_of(capitals(height, x, y)) == [expected]


def test_without_a_height_no_creature_is_put_into_a_capital():
    db = capitals(0, -4900, -1000)
    del db["spwz"]
    assert maps_of(db) == [1426]


# The three zones ForeverDB's zone table lacks -------------------------------------------------

def assigned(ui, cont, x0, y0, x1, y1, area=0):
    return {"UiMapID": str(ui), "MapID": str(cont), "AreaID": str(area), "Region_0": str(x0), "Region_1": str(y0),
            "Region_3": str(x1), "Region_4": str(y1)}


def test_a_zone_foreverdb_has_no_record_of_gets_the_games_rectangle_and_the_entered_levels():
    db = world(umap={20: ["New Valley", 1414, 3, 2], 21: ["Old Copy", 0, 3, 0], 22: ["Battleground", 1414, 6, 0],
                     HILLS: ["Hills", 1415, 3, 2]})
    rows = [assigned(20, 1, 100, 200, 300, 600, 77), assigned(21, 1, 0, 0, 9, 9), assigned(22, 1, 0, 0, 9, 9),
            assigned(HILLS, 0, 0, 0, 9, 9), assigned(99, 1, 0, 0, 9, 9)]
    zones.add_missing(db, rows, {"note": "x", "20": {"low": 30, "high": 35, "from": "creatures"}})
    got = db["spf"]["Zones"]
    assert got[20] == {"map": 1, "minX": 100, "maxX": 300, "minY": 200, "maxY": 600, "low": 30, "high": 35,
                       "area": 77, "added": True, "byCreatures": True}
    assert set(got) == {HILLS, PLAINS, 20}
    assert got[HILLS]["maxX"] == 1000, "a zone ForeverDB knows keeps its own record"


def test_the_original_games_spawn_points_do_not_fill_a_zone_forever_added():
    db = world(spw={"c1": [[0, 500, 500]], "c2": [[0, 500, 500]], "c3": [[0, 500, 500]]},
               spm={"c1": {20: [100, 900]}, "c2": {HILLS: [100, 100]}}, umap={20: ["New Valley", 1414, 3, 2]})
    db["spf"]["Zones"][PLAINS].update(minX=300, maxX=1100)      # the smaller rectangle around the point
    db["zbord"][1]["w"].append(square(400, 400, 600, 600))
    db["zbord"][4] = dict(c=0, ui=20, n=9, w=[square(400, 400, 600, 600)])
    zones.add_missing(db, [assigned(20, 0, 400, 400, 600, 600)], {})
    assert maps_of(db, "c1") == [20], "this one was seen in the valley in Forever"
    assert maps_of(db, "c2") == [HILLS], "this one was seen in the hills around it"
    assert maps_of(db, "c3") == [PLAINS], "nothing seen: as before the valley was there"


# The real pack --------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def pack():
    if not (PACK / "ForeverCompendium_Data.toc").exists():
        pytest.skip("ForeverCompendium_Data is absent")
    from conftest import FC
    fc = FC()
    for line in (PACK / "ForeverCompendium_Data.toc").read_text(encoding="utf-8").splitlines():
        if line.strip().endswith(".lua"):
            fc._run(PACK / line.strip(), ("ForeverCompendium_Data", fc.lua.table()))
    return fc.lua.globals().FCData


@pytest.mark.parametrize("npc,name,zone,x,y", [
    (5119, "Hegnar Swiftaxe", "Ironforge", 62.2, 88.2), (3044, "Miles Welsh", "Thunder Bluff", 25.3, 15.3),
    (3290, "Deek Fizzlebizz", "Loch Modan", 45.9, 13.4), (6731, "Harlown Darkweave", "Ashenvale", 18.2, 60.0),
    (7870, "Caryssia Moonhunter", "Feralas", 89.4, 46.5)])
def test_trainers_and_vendors_beside_a_border_are_on_the_right_map(pack, npc, name, zone, x, y):
    record = pack.npcs[npc]
    spots = [(pack.maps[s[1]].name, 100 * s[2], 100 * s[3]) for s in record.spots.values()]
    assert record.name == name and {s[0] for s in spots} == {zone}, spots
    assert min(abs(s[1] - x) + abs(s[2] - y) for s in spots) < 1.5, spots


def places_of(pack, npc):
    found = pack.npcs[npc].spots
    return [(pack.maps[s[1]].name, round(100 * s[2], 1), round(100 * s[3], 1)) for s in found.values()] if found else []


def test_every_place_of_a_creature_is_on_the_map_it_names(pack):
    off = [(npc, n.name, places_of(pack, npc)) for npc, n in pack.npcs.items()
           if n.spots and any(not (0 <= s[2] <= 1 and 0 <= s[3] <= 1) for s in n.spots.values())]
    assert not off
    assert places_of(pack, 14962) == [("Alterac Mountains", 62.0, 58.5)]            # Dillord Copperpinch
    for scout in (8387, 8388, 8389, 8394):                                      # the Horizon Scout crew
        assert [s[0] for s in places_of(pack, scout)] == ["Durotar"]
    assert "Dun Morogh" not in {s[0] for s in places_of(pack, 5185)}                # Hammerhead Shark


@pytest.mark.parametrize("npc,name,zone", [
    (7057, "Digmaster Shovelphlange", "Badlands"), (14281, "Jimmy the Bleeder", "Alterac Mountains"),
    (4380, "Darkmist Widow", "Dustwallow Marsh")])
def test_three_rare_creatures_stand_in_the_zone_players_find_them_in(pack, npc, name, zone):
    assert pack.npcs[npc].name == name and places_of(pack, npc)[0][0] == zone


def test_what_lives_above_the_dig_in_the_badlands_stays_in_loch_modan(pack):
    """Level 15 troggs and copper veins on the mountain above it: never marked in the Badlands."""
    for trogg in (1164, 1197):
        assert {s[0] for s in places_of(pack, trogg)} == {"Loch Modan"}, pack.npcs[trogg].name
        assert trogg not in pack.mapNpcs[1418].values()
        assert not [s for f in pack.farms.values() for s in f.values() if s.npc == trogg and s.map == 1418]
    assert not [s for s in pack.farms[2770].values() if s.map == 1418], "no copper in a zone of level 35"


def test_a_creature_with_a_zone_never_names_the_whole_continent(pack):
    whole = {m for m, r in pack.maps.items() if r.name in ("Kalimdor", "Eastern Kingdoms", "Azeroth")}
    both = [n.name for n in pack.npcs.values() if n.spots
            and 0 < sum(s[1] in whole for s in n.spots.values()) < len(list(n.spots.values()))]
    assert whole and not both
    assert {s[0] for s in places_of(pack, 824)} == {"Westfall"}                     # Defias Digger


def test_ironforge_lists_its_own_shopkeepers(pack):
    names = {pack.npcs[n].name for n in pack.mapNpcs[1455].values()}
    assert {"Lyesa Steelbrow", "Brenwyn Wintersteel", "Kelomir Ironhand", "Dolkin Craghelm", "Olthran Craghelm",
            "Lissyphus Finespindle", "Thalgus Thunderfist"} <= names
    outside = {pack.npcs[n].name for n in pack.mapNpcs[1426].values()}
    assert not {"Lyesa Steelbrow", "Brenwyn Wintersteel"} & outside


def test_the_three_new_zones_have_a_place_in_the_world_and_a_level_range(pack):
    maps = pack.maps
    assert list(maps[2482].rect.values()) == [3989.6, 6304.2, -4395.8, -922.9]
    assert list(maps[2652].rect.values()) == [-3266.7, -1900.0, -25.0, 2025.0]
    assert list(maps[2521].rect.values()) == [1247.9, 4956.2, -1331.2, 4231.2]
    assert [(maps[m].low, maps[m].high) for m in (2482, 2521, 2652)] == [(55, 60), (1, 12), (37, 45)]
    assert maps[2652].byCreatures and not maps[2482].byCreatures
    # the flight master of Hyjal (TaxiNodes 559, at 5283.2, -3306.7) stands at 68.6, 44.1 on that map
    x0, x1, y0, y1 = maps[2482].rect.values()
    assert round(100 * (y1 + 3306.7) / (y1 - y0), 1) == 68.6 and round(100 * (x1 - 5283.2) / (x1 - x0), 1) == 44.1
