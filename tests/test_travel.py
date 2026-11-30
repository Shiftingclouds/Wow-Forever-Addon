"""Travel routes: the data the build makes, and the route finder (Core/Travel.lua).

Owner's request: real route guidance, "take this flight path, then this boat"."""
import json
from pathlib import Path

import pytest

from fc_tools import travel

ROOT = Path(__file__).resolve().parent.parent


def node(i, name, flags, continent=0, north=0.0, west=0.0):
    return {"ID": str(i), "Name_lang": name, "Flags": str(flags), "ContinentID": str(continent),
            "Pos_0": str(north), "Pos_1": str(west)}


def path(a, b):
    return {"FromTaxiNode": str(a), "ToTaxiNode": str(b)}


# The build ---------------------------------------------------------------------------------

def test_only_flight_points_a_faction_can_use_on_the_two_continents_are_kept():
    rows = [node(1, "Test", 1024), node(2, "Stormwind", 1025, 0, -8832.77, 478.62), node(3, "Orgrimmar", 1026, 1),
            node(4, "Ratchet", 1027, 1), node(5, "Alterac", 1025, 30)]
    pack = travel.assemble(rows, [], [])
    assert set(pack["taxi"]) == {2, 3, 4}
    assert pack["taxi"][2] == {"name": "Stormwind", "c": 1415, "x": -8832.8, "y": 478.6, "side": "A"}
    assert (pack["taxi"][3]["side"], pack["taxi"][3]["c"], pack["taxi"][4]["side"]) == ("H", 1414, "B")


def test_connections_are_kept_one_direction_each_between_kept_points_of_one_side():
    rows = [node(2, "A1", 1025), node(3, "A2", 1025), node(4, "H1", 1026), node(9, "Gone", 1024)]
    pack = travel.assemble(rows, [path(2, 3), path(3, 2), path(2, 3), path(2, 4), path(2, 9)], [])
    assert pack["taxiPaths"] == {2: [3], 3: [2]}


def transport(kind, name, c, x, y, tc, tx, ty):
    return {"kind": kind, "name": name, "continent": c, "x": x, "y": y, "to_continent": tc, "to_x": tx, "to_y": ty}


def test_boats_and_zeppelins_keep_their_docks_and_get_a_side():
    pack = travel.assemble([], [], [
        transport("boat", "Stormwind - Auberdine", 0, -8654.5, 1344.4, 1, 6548.3, 942.2),
        transport("zeppelin", "Grom'gol - Orgrimmar", 0, -12464.0, 231.6, 1, 1360.9, -4631.3),
        transport("boat", "Booty Bay - Ratchet", 1, -1005.6, -3841.6, 0, -14277.7, 582.9),
        transport("airship", "Mulgore - Zephras Isle", 1, -802.0, 366.5, 2991, 1952.5, 1019.1),
    ])
    links = pack["travelLinks"]
    assert links[1] == {"kind": "boat", "name": "Stormwind - Auberdine", "c": 1415, "x": -8654.5, "y": 1344.4,
                        "tc": 1414, "tx": 6548.3, "ty": 942.2, "side": "A"}
    assert (links[2]["kind"], links[2]["side"]) == ("zeppelin", "H")
    assert links[3]["side"] == "B", "the goblin boat is anyone's"
    assert len(links) == 3, "the airship leaves the two continents: left out"


def test_the_vendored_transports_are_read_and_keep_their_licence():
    vendor = ROOT / "vendor" / "openmap"
    assert "MIT License" in (vendor / "LICENSE.txt").read_text(encoding="utf-8")
    got = travel.read_transports(vendor / "Places.lua")
    names = {t["name"] for t in got}
    assert {"Stormwind - Auberdine", "Booty Bay - Ratchet", "Grom'gol - Orgrimmar"} <= names
    first = got[0]
    assert set(first) == {"kind", "name", "continent", "x", "y", "to_continent", "to_x", "to_y"}
    assert first["kind"] in ("boat", "zeppelin", "airship") and isinstance(first["x"], float)


# The route finder ----------------------------------------------------------------------------

# Two continents of one zone each, 10,000 yards square: map position (x, y) is 10,000 * x yards
# from the west... world north = 0 - y * 10000, world west = 0 - x * 10000 (the rect below).
WORLD = r"""
FCData = {
  maps = {
    [947] = { name = "Azeroth" },
    [1415] = { name = "Eastern Kingdoms", parent = 947 },
    [1414] = { name = "Kalimdor", parent = 947 },
    [10] = { name = "East Zone", parent = 1415, rect = { -10000, 0, -10000, 0 } },
    [20] = { name = "West Zone", parent = 1414, rect = { -10000, 0, -10000, 0 } },
  },
  -- flight points: A and B and C in East Zone, D in West Zone; world (north, west)
  taxi = {
    [1] = { name = "Aville", c = 1415, x = -1000, y = -1000, side = "A" },
    [2] = { name = "Bton", c = 1415, x = -9000, y = -9000, side = "A" },
    [3] = { name = "Cport", c = 1415, x = -1000, y = -9000, side = "A" },
    [4] = { name = "Dhaven", c = 1414, x = -5000, y = -5000, side = "A" },
    [5] = { name = "Horde Camp", c = 1415, x = -1100, y = -1100, side = "H" },
  },
  taxiPaths = { [1] = { 3 }, [3] = { 1, 2 }, [2] = { 3 } },
  travelLinks = {
    { kind = "boat", name = "Cport - Dhaven", c = 1415, x = -1000, y = -9000, tc = 1414, tx = -5000, ty = -5000, side = "A" },
    { kind = "boat", name = "Cport - Dhaven", c = 1414, x = -5000, y = -5000, tc = 1415, tx = -1000, ty = -9000, side = "A" },
  },
}
"""


@pytest.fixture
def t(fc):
    fc.load_core()
    fc.lua.execute(WORLD)
    fc.ns.Data = fc.lua.globals().FCData

    def route(here, there, side="A", known=None, name="the vendor"):
        lua = fc.lua
        k = lua.table_from({i: True for i in known}) if known is not None else None
        r = fc.ns.Travel.Route(lua.table_from({"map": here[0], "x": here[1], "y": here[2]}),
                               lua.table_from({"map": there[0], "x": there[1], "y": there[2], "name": name}), side, k)
        return r
    fc.route = route
    return fc


def texts(r):
    return [s.text for s in r.steps.values()]


def test_a_short_trip_is_just_a_walk(t):
    r = t.route((10, 0.10, 0.10), (10, 0.10, 0.13))
    assert texts(r) == ["The vendor is south of you, about 300 yards."]
    assert r.steps[1].kind == "walk"


def test_a_long_trip_goes_by_flight(t):
    r = t.route((10, 0.12, 0.10), (10, 0.88, 0.90))
    assert texts(r) == [
        "Go to the flight master at Aville: west, about 200 yards.",
        "Fly from Aville to Bton.",
        "From Bton go west, about 200 yards, to the vendor.",
    ]
    assert [s.kind for s in r.steps.values()] == ["walk", "fly", "walk"]
    first = r.steps[1]
    assert (first.map, round(first.x, 2), round(first.y, 2)) == (10, 0.10, 0.10), "a pin for the flight master"


def test_a_flight_through_other_points_is_one_step(t):
    r = t.route((10, 0.10, 0.10), (10, 0.90, 0.90))
    assert "Fly from Aville to Bton." in texts(r), "through Cport, in one go"
    assert len([s for s in r.steps.values() if s.kind == "fly"]) == 1


def test_another_continent_takes_the_boat(t):
    r = t.route((10, 0.10, 0.10), (20, 0.50, 0.52))
    assert texts(r) == [
        "Fly from Aville to Cport.",
        "Take the boat (Cport - Dhaven).",
        "From the dock go south, about 200 yards, to the vendor.",
    ]
    assert [s.kind for s in r.steps.values()] == ["fly", "boat", "walk"]


def test_a_dock_away_from_the_flight_point_is_a_step_of_its_own(t):
    t.lua.execute("FCData.travelLinks[1].x = -1400")      # the dock is 400 yards south of Cport
    r = t.route((10, 0.10, 0.10), (20, 0.50, 0.52))
    assert texts(r)[:3] == [
        "Fly from Aville to Cport.",
        "Go to the dock of the boat (Cport - Dhaven): south, about 400 yards.",
        "Take the boat (Cport - Dhaven).",
    ]
    dock = r.steps[2]
    assert (dock.map, round(dock.x, 2), round(dock.y, 2)) == (10, 0.90, 0.14), "a pin on the dock"


def test_starting_beside_a_dock_goes_straight_to_it(t):
    r = t.route((10, 0.88, 0.10), (20, 0.50, 0.50))
    assert texts(r) == [
        "Go to the dock of the boat (Cport - Dhaven): east, about 200 yards.",
        "Take the boat (Cport - Dhaven).",
    ]


def test_arriving_by_boat_then_flying_on(t):
    t.lua.execute("""
        FCData.taxi[6] = { name = "Efar", c = 1414, x = -9500, y = -9500, side = "A" }
        FCData.taxiPaths[4] = { 6 }""")
    r = t.route((10, 0.90, 0.10), (20, 0.95, 0.97))
    assert texts(r) == [
        "Take the boat (Cport - Dhaven).",
        "Fly from Dhaven to Efar.",
        "From Efar go south, about 200 yards, to the vendor.",
    ]


def test_the_other_factions_flight_points_are_not_used(t):
    r = t.route((10, 0.11, 0.11), (10, 0.88, 0.90), side="H")
    assert [s.kind for s in r.steps.values()] == ["walk"], "the only Horde point leads nowhere: walk"


def test_only_flight_points_the_character_knows_are_used(t):
    r = t.route((10, 0.12, 0.10), (10, 0.88, 0.90), known=[1, 3])
    assert "Fly from Aville to Cport." in texts(r) and r.assumed is False
    assert t.route((10, 0.12, 0.10), (10, 0.88, 0.90)).assumed is True, "nothing recorded yet: every point is assumed known"


def test_no_way_across_the_sea_is_said_plainly(t):
    r = t.route((10, 0.10, 0.10), (20, 0.50, 0.50), side="H")
    assert texts(r) == ["The vendor is on Kalimdor. You are on Eastern Kingdoms. No route across is recorded yet."]
    assert r.steps[1].kind == "none"


def test_already_there(t):
    r = t.route((10, 0.50, 0.50), (10, 0.50, 0.50))
    assert texts(r) == ["You are here."]


def test_a_place_the_maps_do_not_know_gives_no_route(t):
    assert t.route((999, 0.5, 0.5), (10, 0.5, 0.5)) is None
    assert t.route((10, 0.5, 0.5), (999, 0.5, 0.5)) is None
    t.ns.Data = None
    assert t.route((10, 0.5, 0.5), (10, 0.6, 0.5)) is None


def test_the_time_is_estimated(t):
    r = t.route((10, 0.12, 0.10), (10, 0.88, 0.90))
    assert 4 <= r.minutes <= 12


# What the character knows, and routes on the pages -------------------------------------------

def test_points_learned_on_one_continent_do_not_hide_the_other(t):
    """The game lists flight points one continent at a time; a continent never looked at is assumed known."""
    r = t.route((10, 0.10, 0.10), (20, 0.50, 0.52), known=[1, 3])
    assert "Take the boat (Cport - Dhaven)." in texts(r)


def test_learned_points_are_remembered_per_character(t):
    T = t.ns.Travel
    t.game(Character=lambda: "Van-Realm")
    assert T.Known() is None, "nothing recorded: every point is assumed"
    T.Learn(t.lua.table_from([1, 3]))
    assert sorted(T.Known().keys()) == [1, 3]
    T.Learn(t.lua.table_from([2]))
    assert sorted(T.Known().keys()) == [1, 2, 3], "a later visit adds to it"
    t.game(Character=lambda: "Alt-Realm")
    assert T.Known() is None


def test_a_route_from_where_the_character_stands(t, state):
    s = state(zone_map=10, zone_xy=(0.12, 0.10), faction="A")
    r = t.ns.Travel.To(t.lua.table_from({"map": 10, "x": 0.88, "y": 0.90, "name": "Bton Market"}), s)
    assert [x.kind for x in r.steps.values()] == ["walk", "fly", "walk"]
    assert r.steps[3].text == "From Bton go west, about 200 yards, to Bton Market."
    assert t.ns.Travel.To(t.lua.table_from({"map": 10, "x": 0.5, "y": 0.5}), state()) is None, "no position: no route"


def test_rows_for_a_page(t, state):
    s = state(zone_map=10, zone_xy=(0.12, 0.10), faction="A")
    rows = list(t.ns.Travel.Rows(t.lua.table_from({"map": 10, "x": 0.88, "y": 0.90, "name": "Bton Market"}), s).values())
    assert rows[0].kind == "heading" and rows[0].text.startswith("HOW TO GET THERE (ABOUT ")
    assert [r.parts[1].text for r in rows[1:4]] == [
        "1. Go to the flight master at Aville: west, about 200 yards.",
        "2. Fly from Aville to Bton.",
        "3. From Bton go west, about 200 yards, to Bton Market.",
    ]
    assert (rows[1].map, rows[1].label) == (10, "Aville"), "a pin on the flight master"
    assert rows[4].kind == "text" and "every flight point" in rows[4].text, "says what it assumed"
    assert len(list(t.ns.Travel.Rows(t.lua.table_from({"map": 999, "x": 0.5, "y": 0.5}), s).values())) == 0
