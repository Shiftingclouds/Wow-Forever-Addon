"""Travel routes: the data the build makes, and the route finder (Core/Travel.lua).

Owner's request: real route guidance, "take this flight path, then this boat"."""
import json
from pathlib import Path

import pytest

import conftest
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
    pack = travel.assemble(rows, [path(1, 2), path(3, 4), path(4, 5)], [])
    assert set(pack["taxi"]) == {2, 3, 4}
    assert pack["taxi"][2] == {"name": "Stormwind", "c": 1415, "x": -8832.8, "y": 478.6, "side": "A"}
    assert (pack["taxi"][3]["side"], pack["taxi"][3]["c"], pack["taxi"][4]["side"]) == ("H", 1414, "B")


def test_connections_are_kept_one_direction_each_between_kept_points_of_one_side():
    rows = [node(2, "A1", 1025), node(3, "A2", 1025), node(4, "H1", 1026), node(9, "Gone", 1024)]
    pack = travel.assemble(rows, [path(2, 3), path(3, 2), path(2, 3), path(2, 4), path(2, 9)], [])
    assert pack["taxiPaths"] == {2: [3], 3: [2]}


def test_a_flight_point_no_flight_leaves_or_reaches_is_left_out():
    """The game table still holds three dead ones, "zzOLDBolder'ok, Riverglades" and two more."""
    rows = [node(2, "A1", 1025), node(3, "A2", 1025), node(3206, "zzOLDBolder'ok, Riverglades", 1026)]
    assert set(travel.assemble(rows, [path(2, 3)], [])["taxi"]) == {2, 3}


def test_the_plaguelands_towers_are_no_flight_points():
    rows = [node(2, "A1", 1025), node(3, "A2", 1025)] + [node(i, f"Tower {i}", 1027) for i in (84, 85, 86, 87)]
    pack = travel.assemble(rows, [path(2, 3), path(84, 85), path(84, 86), path(84, 87)], [])
    assert set(pack["taxi"]) == {2, 3} and pack["taxiPaths"] == {2: [3]}


def test_nighthavens_flight_masters_are_marked_as_the_druids():
    rows = [node(27, "Rut'theran Village, Teldrassil", 1025, 1), node(62, "Nighthaven, Moonglade", 1025, 1)]
    taxi = travel.assemble(rows, [path(62, 27)], [])["taxi"]
    assert taxi[62]["class"] == "DRUID" and "class" not in taxi[27]


def transport(kind, name, c, x, y, tc, tx, ty):
    return {"kind": kind, "name": name, "continent": c, "x": x, "y": y, "to_continent": tc, "to_x": tx, "to_y": ty}


def test_boats_and_zeppelins_keep_their_docks_and_get_a_side():
    pack = travel.assemble([], [], [
        transport("boat", "Stormwind - Auberdine", 0, -8654.5, 1344.4, 1, 6548.3, 942.2),
        transport("zeppelin", "Grom'gol - Orgrimmar", 0, -12464.0, 231.6, 1, 1360.9, -4631.3),
        transport("boat", "Booty Bay - Ratchet", 1, -1005.6, -3841.6, 0, -14277.7, 582.9),
        transport("boat", "To another world", 1, 0.0, 0.0, 530, 0.0, 0.0),
    ])
    links = pack["travelLinks"]
    assert links[1] == {"kind": "boat", "name": "Stormwind - Auberdine", "c": 1415, "x": -8654.5, "y": 1344.4,
                        "tc": 1414, "tx": 6548.3, "ty": 942.2, "side": "A", "to": "Auberdine"}
    assert (links[2]["kind"], links[2]["side"]) == ("zeppelin", "H")
    assert links[3]["side"] == "B", "the goblin boat is anyone's"
    assert len(links) == 3, "a transport to a world the addon does not know is left out"


def test_the_skyships_to_zephras_isle_are_anyones():
    links = travel.assemble([], [], [
        transport("airship", "Mulgore - Zephras Isle", 1, -802.0, 366.5, 2991, 1952.5, 1019.1),
        transport("airship", "Alterac Mountains - Zephras Isle", 2991, 1848.3, 569.1, 0, 544.8, 424.2),
    ])["travelLinks"]
    assert (links[1]["c"], links[1]["tc"], links[1]["to"], links[1]["side"]) == (1414, 2521, "Valanaar, Zephras Isle", "B")
    assert (links[2]["c"], links[2]["tc"], links[2]["to"], links[2]["side"]) == (2521, 1415, "Dalaran, Alterac Mountains", "B")


def test_a_ride_is_named_by_where_it_goes_not_by_the_records_name():
    """"Orgrimmar Zepplins" is one record for two zeppelins, and one of them never sees Orgrimmar."""
    links = travel.assemble([], [], [
        transport("zeppelin", "Orgrimmar Zepplins", 0, -12406.9, 211.8, 0, 2062.6, 235.3),
        transport("zeppelin", "Orgrimmar Zepplins", 0, 2062.4, 293.0, 1, 1318.1, -4658.0),
        transport("boat", "Menethil Ships", 0, -3905.2, -585.8, 1, -4016.4, -4740.6),
    ])["travelLinks"]
    assert [links[i]["to"] for i in (1, 2, 3)] == ["Undercity", "Orgrimmar", "Theramore"]


def test_every_boat_zeppelin_and_skyship_of_the_game_has_a_named_far_end():
    links = travel.assemble([], [], travel.read_transports(ROOT / "vendor" / "openmap" / "Places.lua"))["travelLinks"]
    assert len(links) == 25 and [l["name"] for l in links.values() if "to" not in l] == []


def test_the_tram_and_the_portal_run_both_ways():
    links = travel.assemble([], [], travel.BY_HAND)["travelLinks"]
    assert sorted((l["kind"], l["to"], l["side"]) for l in links.values()) == [
        ("portal", "Darnassus", "B"), ("portal", "Rut'theran Village", "B"),
        ("tram", "Ironforge", "A"), ("tram", "Stormwind", "A")]


# Two zones of one continent whose rectangles overlap, as the game's do: "Wood" is small and reaches
# over "Plain". Each cell of the grid (64 yards) names the zone that is really there.
class HandMade:
    zones = {10: {"map": 0, "minX": 0, "maxX": 1000, "minY": 0, "maxY": 1000},
             11: {"map": 0, "minX": 0, "maxX": 500, "minY": 0, "maxY": 500}}
    grid = {0: (0, 0, {i: [10] * 16 for i in range(16)})}
    db = {"umap": {10: ["Plain", 1415, 3, 2], 11: ["Wood", 1415, 3, 2], 12: ["New Isle", 947, 3, 2]}}


def test_a_flight_point_and_a_dock_know_their_own_zones_map():
    """The smallest rectangle that holds the point is a neighbour's: Crossroads opened Durotar."""
    zones = travel.Zones(HandMade, [])
    pack = travel.assemble([node(1, "Town, Plain", 1025, 0, 100, 200), node(2, "B", 1025, 0, 900, 900)],
                           [path(1, 2)], [transport("boat", "X", 0, 250.0, 500.0, 0, 750.0, 750.0)], zones)
    town, dock = pack["taxi"][1], pack["travelLinks"][1]
    assert (town["map"], town["mx"], town["my"]) == (10, 0.8, 0.9)
    assert (dock["map"], dock["mx"], dock["my"], dock["tmap"]) == (10, 0.5, 0.75, 10)
    assert dock["to"] == "Plain", "a dock no one named goes by its zone"


def test_a_zone_foreverdb_has_no_rectangle_for_takes_the_game_tables():
    row = {"UiMapID": "12", "MapID": "2991", "Region_0": "1000", "Region_1": "0", "Region_3": "2000", "Region_4": "4000"}
    assert travel.Zones(HandMade, [row]).at(2991, 1250.0, 1000.0) == {"map": 12, "mx": 0.75, "my": 0.75}
    assert travel.Zones(HandMade, []).at(2991, 1250.0, 1000.0) == {}, "not known: left out"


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
    { kind = "boat", name = "Cport - Dhaven", c = 1415, x = -1000, y = -9000, tc = 1414, tx = -5000, ty = -5000, side = "A", to = "Dhaven" },
    { kind = "boat", name = "Cport - Dhaven", c = 1414, x = -5000, y = -5000, tc = 1415, tx = -1000, ty = -9000, side = "A", to = "Cport" },
  },
}
"""


@pytest.fixture
def t(fc):
    fc.load_core()
    fc.lua.execute(WORLD)
    fc.ns.Data = fc.lua.globals().FCData

    def route(here, there, side="A", known=None, name="the vendor", cls=None):
        lua = fc.lua
        k = lua.table_from({i: True for i in known}) if known is not None else None
        r = fc.ns.Travel.Route(lua.table_from({"map": here[0], "x": here[1], "y": here[2]}),
                               lua.table_from({"map": there[0], "x": there[1], "y": there[2], "name": name}), side, k, cls)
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
        "Take the boat to Dhaven.",
        "From the dock go south, about 200 yards, to the vendor.",
    ]
    assert [s.kind for s in r.steps.values()] == ["fly", "boat", "walk"]


def test_a_dock_away_from_the_flight_point_is_a_step_of_its_own(t):
    t.lua.execute("FCData.travelLinks[1].x = -1400")      # the dock is 400 yards south of Cport
    r = t.route((10, 0.10, 0.10), (20, 0.50, 0.52))
    assert texts(r)[:3] == [
        "Fly from Aville to Cport.",
        "Go to the boat to Dhaven: south, about 400 yards.",
        "Take the boat to Dhaven.",
    ]
    dock = r.steps[2]
    assert (dock.map, round(dock.x, 2), round(dock.y, 2)) == (10, 0.90, 0.14), "a pin on the dock"


def test_starting_beside_a_dock_goes_straight_to_it(t):
    r = t.route((10, 0.88, 0.10), (20, 0.50, 0.50))
    assert texts(r) == [
        "Go to the boat to Dhaven: east, about 200 yards.",
        "Take the boat to Dhaven.",
    ]


def test_a_data_pack_without_the_far_ends_name_still_names_the_line(t):
    t.lua.execute("FCData.travelLinks[1].to = nil")
    assert "Take the boat (Cport - Dhaven)." in texts(t.route((10, 0.88, 0.10), (20, 0.50, 0.50)))


def test_arriving_by_boat_then_flying_on(t):
    t.lua.execute("""
        FCData.taxi[6] = { name = "Efar", c = 1414, x = -9500, y = -9500, side = "A" }
        FCData.taxiPaths[4] = { 6 }""")
    r = t.route((10, 0.90, 0.10), (20, 0.95, 0.97))
    assert texts(r) == [
        "Take the boat to Dhaven.",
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
    assert texts(r) == ["The vendor is in Kalimdor. You are in the Eastern Kingdoms. No route across is recorded yet."]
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


def test_the_middle_of_a_zone_is_not_said_to_be_the_zone(t):
    """A zone page leads to the zone's middle. Once the last flight lands in that zone, it is done."""
    t.lua.execute("""
        FCData.maps[11] = { name = "South Vale", parent = 1415, rect = { -10000, -8000, -10000, 0 } }
        for id, map in pairs({ 10, 11, 10, 20 }) do FCData.taxi[id].map = map end""")
    r = t.route((10, 0.12, 0.10), (11, 0.50, 0.50), name="South Vale")
    assert texts(r) == ["Go to the flight master at Aville: west, about 200 yards.", "Fly from Aville to Bton."]
    r = t.route((10, 0.12, 0.10), (20, 0.50, 0.70), name="West Zone")
    assert texts(r)[-1] == "Take the boat to Dhaven.", "a boat lands in the zone as well as a flight does"
    # the flight ends in the neighbouring zone: the walk goes to the middle, and says so
    t.lua.execute("FCData.taxi[2].map = 10")
    assert texts(t.route((10, 0.12, 0.10), (11, 0.60, 0.50), name="South Vale"))[-1] \
        == "From Bton go west, about 3000 yards, to the middle of South Vale."


def test_a_whole_zone_is_reached_where_a_flight_lands_in_it(t):
    """From Stormwind the Wetlands were a flight to Ironforge and 1850 yards on foot over the mountains,
    because that is nearer to the zone's middle than its own flight master is."""
    t.lua.execute("""
        FCData.maps[11] = { name = "South Vale", parent = 1415, rect = { -10000, -8000, -10000, 0 } }
        FCData.taxi[6] = { name = "Halfway", c = 1415, x = -7900, y = -5000, side = "A" }
        for id, map in pairs({ 10, 11, 10, 20, 10, 10 }) do FCData.taxi[id].map = map end
        FCData.taxiPaths[1] = { 3, 2, 6 }""")
    there, start = (11, 0.50, 0.50), (10, 0.10, 0.10)
    r = t.route(start, there, name="South Vale")
    assert texts(r) == ["Fly from Aville to Bton."], "not Halfway, 1100 yards from the middle"
    assert t.route(start, there, name="Bton Market").steps[1].text == "Fly from Aville to Halfway.", "a place in it: as before"


def test_nobody_walks_to_a_flight_master_only_to_be_in_the_zone(t):
    """On foot the way to a zone is the way to its middle, not to a flight master in it."""
    t.lua.execute("""
        FCData.maps[11] = { name = "South Vale", parent = 1415, rect = { -10000, -8000, -10000, 0 } }
        for id, map in pairs({ 10, 11, 10, 20 }) do FCData.taxi[id].map = map end""")
    r = t.route((10, 0.80, 0.75), (11, 0.50, 0.50), name="South Vale")
    assert texts(r) == ["South Vale is south-west of you, about 3350 yards."]


def test_a_ship_that_stops_on_its_way_is_one_step(t):
    """The same ship sails on from the pier it stopped at: stay on board."""
    t.lua.execute("""
        FCData.travelLinks = {
          { kind = "boat", name = "Cport - Middle - Dhaven", c = 1415, x = -1000, y = -9000,
            tc = 1414, tx = -9000, ty = -9000, side = "A", to = "Middle" },
          { kind = "boat", name = "Cport - Middle - Dhaven", c = 1414, x = -9000, y = -9000,
            tc = 1414, tx = -500, ty = -500, side = "A", to = "Dhaven" } }""")
    assert texts(t.route((10, 0.90, 0.10), (20, 0.05, 0.07))) == [
        "Take the boat to Middle and stay on it until Dhaven.",
        "From the dock go south, about 200 yards, to the vendor."]
    t.lua.execute("FCData.travelLinks[2].x = -8940")      # another pier, 60 yards on: another ship
    assert texts(t.route((10, 0.90, 0.10), (20, 0.05, 0.07)))[:3] == [
        "Take the boat to Middle.", "Go to the boat to Dhaven: north, about 50 yards.", "Take the boat to Dhaven."]


def test_a_druids_flight_master_is_for_druids(t):
    t.lua.execute("""
        FCData.taxi[1].class = "DRUID"
        FCData.taxi[6] = { name = "Far Inn", c = 1415, x = -3000, y = -1000, side = "A" }
        FCData.taxiPaths[6] = { 3 }""")
    here, there = (10, 0.10, 0.10), (10, 0.90, 0.10)
    assert "Fly from Far Inn to Cport." in texts(t.route(here, there, cls="WARRIOR"))
    assert "Fly from Far Inn to Cport." in texts(t.route(here, there)), "class not known: not sent there"
    assert "Fly from Aville to Cport." in texts(t.route(here, there, cls="DRUID"))
    # nobody learns such a point, so no flight map ever lists it: a druid has it all the same
    assert "Fly from Aville to Cport." in texts(t.route(here, there, cls="DRUID", known=[3]))


def test_a_pin_uses_the_map_stored_with_the_flight_point(t):
    t.lua.execute("""
        FCData.maps[11] = { name = "Overlap", parent = 1415, rect = { -2000, 0, -2000, 0 } }
        FCData.taxi[1].map, FCData.taxi[1].mx, FCData.taxi[1].my = 10, 0.1, 0.1""")
    s = t.route((10, 0.12, 0.10), (10, 0.88, 0.90)).steps[1]
    assert (s.map, s.x, s.y) == (10, 0.1, 0.1), "not the smaller zone that also holds the place"
    t.lua.execute("FCData.taxi[1].map = nil")
    assert t.route((10, 0.12, 0.10), (10, 0.88, 0.90)).steps[1].map == 11, "an older pack: the smallest rectangle"


# What the character knows, and routes on the pages -------------------------------------------

def test_the_note_names_the_continent_that_is_still_a_guess(t, state):
    """Flight points were recorded in the Eastern Kingdoms only, and the route flies on in Kalimdor."""
    t.lua.execute("""
        FCData.taxi[6] = { name = "Efar", c = 1414, x = -9500, y = -9500, side = "A" }
        FCData.taxiPaths[4] = { 6 }""")
    s = state(zone_map=10, zone_xy=(0.90, 0.10), faction="A")
    place = t.lua.table_from({"map": 20, "x": 0.95, "y": 0.97, "name": "the vendor"})

    def note():
        last = list(t.ns.Travel.Rows(place, s).values())[-1]
        return last.text if last.kind == "text" else None
    t.game(Character=lambda: "Van-1")
    t.ns.Travel.Learn(t.lua.table_from([1, 3]))
    assert note() == ("This assumes you know every flight point in Kalimdor. "
                      "Open a flight master's map there once and it will use only yours.")
    t.ns.Travel.Learn(t.lua.table_from([4, 6]))
    assert note() is None, "both continents recorded: nothing is assumed"
    t.game(Character=lambda: "Alt-1")
    s = state(zone_map=10, zone_xy=(0.10, 0.10), faction="A")
    assert note() == ("This assumes you know every flight point in the Eastern Kingdoms and Kalimdor. "
                      "Open a flight master's map on each continent once and it will use only yours.")


def test_points_learned_on_one_continent_do_not_hide_the_other(t):
    """The game lists flight points one continent at a time; a continent never looked at is assumed known."""
    r = t.route((10, 0.10, 0.10), (20, 0.50, 0.52), known=[1, 3])
    assert "Take the boat to Dhaven." in texts(r)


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
    assert rows[0].kind == "heading" and rows[0].text.startswith("How to get there (ABOUT ")
    assert [r.parts[1].text for r in rows[1:4]] == [
        "1. Go to the flight master at Aville: west, about 200 yards.",
        "2. Fly from Aville to Bton.",
        "3. From Bton go west, about 200 yards, to Bton Market.",
    ]
    assert (rows[1].map, rows[1].label) == (10, "Aville"), "a pin on the flight master"
    assert rows[2].label == "Aville", "the flight leaves from there"
    assert rows[4].kind == "text" and "every flight point" in rows[4].text, "says what it assumed"
    assert len(list(t.ns.Travel.Rows(t.lua.table_from({"map": 999, "x": 0.5, "y": 0.5}), s).values())) == 0


def test_the_pin_on_a_dock_is_called_by_where_the_boat_goes(t, state):
    s = state(zone_map=10, zone_xy=(0.88, 0.10), faction="A")
    rows = list(t.ns.Travel.Rows(t.lua.table_from({"map": 20, "x": 0.5, "y": 0.5, "name": "it"}), s).values())
    assert [r.label for r in rows[1:3]] == ["Boat to Dhaven", "Boat to Dhaven"]


# The real pack -----------------------------------------------------------------------------------

PACK = ROOT / "ForeverCompendium_Data"
needs_pack = pytest.mark.skipif(not (PACK / "Travel.lua").exists(), reason="ForeverCompendium_Data has not been built")
UNDERCITY, ORGRIMMAR = (1458, 0.66, 0.44), (1454, 0.50, 0.65)


def load_pack(fc):
    for line in (PACK / "ForeverCompendium_Data.toc").read_text(encoding="utf-8").splitlines():
        if line.strip().endswith(".lua"):
            fc._run(PACK / line.strip(), ("ForeverCompendium_Data", fc.lua.table()))
    # Zephras Isle's rectangle, for a pack whose maps table does not have it yet
    fc.lua.execute("local z = FCData.maps[2521]  z.rect = z.rect or { 1247.9, 4956.3, -1331.3, 4231.3 }")
    fc.ns.Data = fc.lua.globals().FCData


@pytest.fixture(scope="module")
def world():
    """The real pack and the route finder, read only."""
    fc = conftest.FC()
    fc.load_core()
    load_pack(fc)

    def route(here, there, side="A", known=None, name="the vendor", cls=None):
        lua = fc.lua
        k = lua.table_from({i: True for i in known}) if known is not None else None
        return fc.ns.Travel.Route(lua.table_from({"map": here[0], "x": here[1], "y": here[2]}),
                                  lua.table_from({"map": there[0], "x": there[1], "y": there[2], "name": name}), side, k, cls)
    fc.route = route
    return fc


@needs_pack
def test_there_are_67_flight_points_and_none_is_a_leftover(world):
    taxi = world.ns.Data.taxi
    assert len(list(taxi.keys())) == 67
    assert not any(t.name.startswith("zzOLD") or " Tower," in t.name for t in taxi.values())
    assert sorted(i for i, t in taxi.items() if t["class"]) == [62, 63]


CITY = {"Stormwind": "Stormwind City", "Ironforge": "Ironforge", "Undercity": "Undercity",
        "Thunder Bluff": "Thunder Bluff", "Orgrimmar": "Orgrimmar"}


@needs_pack
def test_show_on_map_opens_the_flight_masters_own_zone(world):
    """Darkshire opened Deadwind Pass, Crossroads Durotar, Kargath the Searing Gorge: 15 in all."""
    d, wrong = world.ns.Data, []
    for t in d.taxi.values():
        town, _, zone = t.name.partition(", ")
        opens = d.maps[t.map].name
        if not opens.startswith(CITY.get(town, zone or town)) or not (0 < t.mx < 1 and 0 < t.my < 1):
            wrong.append(f"{t.name} opens {opens}")
    assert wrong == []


DOCKS = {"Undercity": "Tirisfal Glades", "Orgrimmar": "Durotar", "Grom'gol": "Stranglethorn Vale",
         "Booty Bay": "Stranglethorn Vale", "Ratchet": "The Barrens", "Menethil Harbor": "Wetlands",
         "Theramore": "Dustwallow Marsh", "Auberdine": "Darkshore", "Rut'theran Village": "Teldrassil",
         "Southshore": "Hillsbrad Foothills", "Stormwind": "Stormwind City", "Ironforge": "Ironforge",
         "Darnassus": "Darnassus", "Feathermoon Stronghold": "Feralas", "the Forgotten Coast": "Feralas",
         "Steamwheedle Port": "Tanaris", "Powderfuse Port": "Riverglades",
         "Dalaran, Alterac Mountains": "Alterac Mountains", "Skywatcher Plateau, Mulgore": "Mulgore",
         "Valanaar, Zephras Isle": "Zephras Isle"}


@needs_pack
def test_every_dock_has_a_name_and_opens_its_own_zone(world):
    d = world.ns.Data
    links = list(d.travelLinks.values())
    assert {l.to for l in links} == set(DOCKS)
    assert [l.name for l in links if d.maps[l.tmap].name != DOCKS[l.to]] == []
    assert {d.maps[l.map].name for l in links} == set(DOCKS.values())


def rides(r):
    return [s.text for s in r.steps.values() if s.kind not in ("walk", "fly", "none")]


@needs_pack
def test_each_zeppelin_says_where_it_goes(world):
    gromgol = (1434, 0.323, 0.285)
    assert rides(world.route(gromgol, UNDERCITY, "H")) == ["Take the zeppelin to Undercity."]
    assert rides(world.route(UNDERCITY, ORGRIMMAR, "H")) == ["Take the zeppelin to Orgrimmar."]
    assert rides(world.route(UNDERCITY, gromgol, "H")) == ["Take the zeppelin to Grom'gol."]
    assert rides(world.route((1437, 0.099, 0.581), (1445, 0.66, 0.49))) == ["Take the boat to Theramore."]


@needs_pack
def test_the_undercity_zeppelin_tower_is_pinned_in_tirisfal(world):
    dock = next(s for s in world.route(UNDERCITY, ORGRIMMAR, "H").steps.values() if s.kind == "zeppelin")
    assert world.ns.Data.maps[dock.map].name == "Tirisfal Glades"


@needs_pack
def test_the_ship_from_auberdine_to_southshore_is_one_ride(world):
    t = texts(world.route((1439, 0.36, 0.45), (1424, 0.508, 0.586), known=[26, 2], name="Southshore"))
    assert t[1] == "Take the boat to Menethil Harbor and stay on it until Southshore.", t
    assert len([x for x in t if "boat" in x and "Take" in x]) == 1


@needs_pack
@pytest.mark.parametrize("side,goal", [("H", (1413, 0.5, 0.5)), ("A", (1457, 0.5, 0.5))])
def test_only_a_druid_is_sent_to_nighthavens_flight_master(world, side, goal):
    moonglade = (1450, 0.5, 0.5)
    assert not any("Nighthaven" in x for x in texts(world.route(moonglade, goal, side, cls="WARRIOR")))
    assert any("Nighthaven" in x for x in texts(world.route(moonglade, goal, side, cls="DRUID")))


@needs_pack
def test_a_new_night_elf_is_sent_to_the_boat_not_across_the_sea(world):
    t = texts(world.route((1438, 0.561, 0.584), (1439, 0.37, 0.44), known=[27], name="Auberdine"))
    assert t == ["Go to the portal to Rut'theran Village: west, about 1650 yards.",
                 "Take the portal to Rut'theran Village.",
                 "Go to the boat to Auberdine: south, about 250 yards.",
                 "Take the boat to Auberdine.",
                 "From the dock go south-east, about 300 yards, to Auberdine."], t


@needs_pack
@pytest.mark.parametrize("known", [None, [2, 6], [26, 28]])
@pytest.mark.parametrize("goal", [(1457, 0.5, 0.5), (1438, 0.561, 0.584)])
def test_nobody_walks_over_the_sea_to_teldrassil(world, known, goal):
    """From all over Darkshore and from Moonglade the last steps are the portal and the walk behind it."""
    spots = [(1439, x / 10, y / 10) for x in range(2, 8) for y in range(1, 10)] + [(1450, 0.5, 0.5)]
    for spot in spots:
        t = texts(world.route(spot, goal, known=known, name="the vendor"))
        assert "Take the portal to Darnassus." in t, (spot, t)


@needs_pack
def test_a_side_with_no_way_to_teldrassil_is_told_so(world):
    r = world.route((1439, 0.5, 0.5), (1438, 0.561, 0.584), "H", name="Dolanaar")
    assert texts(r) == ["Dolanaar is across the water. No way there is recorded for the Horde yet."]
    assert r.steps[1].kind == "none"


@needs_pack
def test_stormwind_to_ironforge_takes_the_tram(world):
    t = texts(world.route((1453, 0.635, 0.737), (1455, 0.3, 0.6), known=[2], name="Ironforge"))
    assert t == ["Go to the Deeprun Tram to Ironforge: north, about 500 yards.", "Take the Deeprun Tram to Ironforge."], t
    t = texts(world.route((1453, 0.635, 0.737), (1455, 0.3, 0.6), "H", known=[11], name="Ironforge"))
    assert not any("Tram" in x for x in t), "the Alliance's tram"


@needs_pack
@pytest.mark.parametrize("side", ["A", "H"])
def test_both_sides_reach_zephras_isle_by_skyship_and_get_back(world, side):
    isle = (2521, 0.5, 0.5)
    assert "Take the skyship to Valanaar, Zephras Isle." in texts(world.route((1420, 0.5, 0.5), isle, side))
    assert "Take the skyship to Valanaar, Zephras Isle." in texts(world.route((1412, 0.5, 0.5), isle, side))
    assert "Take the skyship to Dalaran, Alterac Mountains." in texts(world.route(isle, (1424, 0.5, 0.5), side))
    assert "Take the skyship to Skywatcher Plateau, Mulgore." in texts(world.route(isle, (1412, 0.5, 0.5), side))


@needs_pack
def test_from_the_skyship_you_can_fly_on(world):
    """The nearest flight master to Dalaran's skyship is 1550 yards away, in Southshore."""
    t = texts(world.route((2521, 0.5, 0.5), (1453, 0.6, 0.6)))
    assert "Fly from Southshore, Hillsbrad to Stormwind, Elwynn." in t, t


@needs_pack
def test_no_zone_page_ends_with_a_walk_from_a_zone_to_itself(world):
    """"From Gadgetzan, Tanaris go south, about 950 yards, to Tanaris": 19 zones ended this way."""
    d, bad, led_on = world.ns.Data, [], 0
    lands_in = {t.name: t.map for t in d.taxi.values()}
    for i, m in d.maps.items():
        if m.parent in (1414, 1415) and m.rect and i != 1429:
            last = texts(world.route((1429, 0.42, 0.65), (i, 0.5, 0.5), name=m.name))[-1]
            if last.startswith("From "):
                led_on += 1
                lands = last[len("From "):].split(" go ")[0]
                if not last.endswith(f", to the middle of {m.name}.") or lands_in.get(lands) == i:
                    bad.append(last)
    assert bad == [] and led_on > 5


# From every capital to every zone, for both sides: (map, x, y) at its flight master or gate
CAPITALS = {"A": [(1453, .66, .62), (1455, .55, .48), (1457, .40, .50)], "H": [(1454, .45, .64), (1456, .47, .50), (1458, .63, .48)]}


@needs_pack
@pytest.mark.parametrize("side,start,goal,minutes", [
    ("A", (1453, .5, .6), "Wetlands", 4), ("A", (1453, .5, .6), "The Hinterlands", 6), ("A", (1455, .5, .5), "The Hinterlands", 3),
    ("H", (1454, .5, .5), "Un'Goro Crater", 7), ("H", (1454, .5, .5), "Desolace", 5)])
def test_a_zones_own_flight_point_is_used(world, side, start, goal, minutes):
    """Wetlands took 7 minutes and ended with 1850 yards over the mountains from Ironforge."""
    d = world.ns.Data
    i = next(i for i, m in d.maps.items() if m.name == goal)
    r = world.route(start, (i, .5, .5), side, name=goal)
    assert r.minutes <= minutes and r.steps[len(texts(r))].kind == "fly", texts(r)
    lands = texts(r)[-1].split(" to ")[1].rstrip(".")
    assert next(t.map for t in d.taxi.values() if t.name == lands) == i


@needs_pack
@pytest.mark.parametrize("side", ["A", "H"])
def test_every_route_from_a_capital_ends_in_the_zone(world, side):
    d, wrong, rides = world.ns.Data, [], 0
    lands = {t.name: t.map for t in d.taxi.values()}
    docks = {l.to: l.tmap for l in d.travelLinks.values()}
    for start in CAPITALS[side]:
        for i, m in d.maps.items():
            if not (m.parent and m.rect) or i == start[0]:
                continue
            r = world.route(start, (i, .5, .5), side, name=m.name)
            last = list(r.steps.values())[-1]
            if last.kind == "walk":
                ok = last.text.startswith(m.name + " is ") or last.text.endswith(f"to the middle of {m.name}.")
            elif last.kind == "none":
                ok = True        # the other side's island: said plainly
            else:
                rides += 1
                to = last.text.rstrip(".").split(" stay on it until " if " stay on it until " in last.text else " to ")[-1]
                ok = (lands if last.kind == "fly" else docks)[to] == i
            if not ok:
                wrong.append((start[0], m.name, texts(r)))
    assert wrong == [] and rides > 60


@needs_pack
def test_the_village_below_teldrassil_is_not_being_up_in_the_tree(world):
    """Rut'theran Village is on Teldrassil's map, but its flight master stands at the foot of the tree."""
    d = world.ns.Data
    assert any(t.map == 1438 and "Rut'theran" in t.name for t in d.taxi.values())
    walk = world.route((1457, .4, .5), (1438, .5, .5), "A", name="Teldrassil")
    assert [s.kind for s in walk.steps.values()] == ["walk"] and "east of you" in texts(walk)[0], "not down to the village"
    up = texts(world.route((1439, .4, .4), (1438, .5, .5), "A", name="Teldrassil"))
    assert "Fly from Auberdine, Darkshore to Rut'theran Village, Teldrassil." in up
    assert "Take the portal to Darnassus." in up and up[-1].endswith("to the middle of Teldrassil.")


# On the pages, in the window -------------------------------------------------------------------------

GAME = r"""
PLAYER = { map = 1429, x = 0.42, y = 0.65, zone = "Elwynn Forest" }
C_Map.GetBestMapForUnit = function() return PLAYER.map end
C_Map.GetPlayerMapPosition = function() return { GetXY = function() return PLAYER.x, PLAYER.y end } end
function GetRealZoneText() return PLAYER.zone end
function GetSubZoneText() return "" end
function UnitFactionGroup() return "Alliance", "Alliance" end
function UnitClass() return "Warrior", "WARRIOR", 1 end
function UnitLevel() return 20 end
"""


@pytest.fixture
def played(fc):
    """The whole addon with the real pack; the character stands in Goldshire."""
    fc.load_all(data_addon=False)
    load_pack(fc)
    fc.lua.execute(GAME)
    fc.lua.globals().WowStub.Fire("PLAYER_ENTERING_WORLD")

    def lines():
        return [x for x in fc.lua.globals().UIStub.Texts(fc.ns.UI.content).values() if x]
    fc.lines = lines
    return fc


@needs_pack
def test_a_creature_in_your_zone_is_not_a_boat_trip_away(played):
    """Lhara is recorded in Mulgore first, and in Elwynn Forest, where the character stands."""
    played.ns.UI.Open("npc", 14846)
    t = played.lines()
    assert any("Lhara is " in x and "of you" in x for x in t), t
    assert not any("Take the" in x for x in t), t


@needs_pack
def test_opening_a_page_uses_where_the_character_is_now(played):
    """Walk from Goldshire to the east end of Elwynn: no game event says so. Then open a page, and go back."""
    ui, player = played.ns.UI, played.lua.globals().PLAYER
    ui.Open("zone", 1432)
    ui.Open("home")
    player.x, player.y = 0.90, 0.72

    def fresh():
        there = played.lua.table_from({"map": 1432, "x": 0.5, "y": 0.5, "name": "Loch Modan"})
        here = played.lua.table_from({"map": 1429, "x": player.x, "y": player.y})
        return played.ns.Travel.Route(here, there, "A").steps[1].text

    def said(step):                              # a long step goes on in the row below it
        return step in " ".join(" ".join(played.lines()).split())
    first = fresh()
    ui.Open("zone", 1432)
    assert said(fresh()), (fresh(), played.lines())
    ui.Open("home")
    player.x, player.y = 0.60, 0.72
    assert " yards." in first and fresh() != first, "the first step says how far it is from here"
    ui.Back()
    assert said(fresh()), "Back reads the character again too"
    ui.Toggle()
    player.x, player.y = 0.20, 0.60
    ui.Toggle()
    assert said(fresh()), "and so does opening the window"


@needs_pack
def test_the_old_page_is_not_drawn_again_on_the_way_to_a_new_one(played):
    ui, player = played.ns.UI, played.lua.globals().PLAYER
    drawn = []
    played.lua.globals().Drawn = lambda page: drawn.append(page)
    played.lua.execute("""
        local ns = ...
        ns.UI.RegisterPage("probe", { title = function(id) return id end, build = function(p) return CreateFrame("Frame", nil, p) end,
            show = function(_, id) Drawn(id) end })""", played.ns)
    ui.Open("probe", "one")
    player.x = 0.80
    ui.Open("probe", "two")
    assert drawn == ["one", "two"]


@needs_pack
def test_a_zone_you_can_walk_to_gives_its_distance_once(played):
    """Stormwind from Goldshire was 1200 yards away in the first line and 1150 in the next."""
    ui, player = played.ns.UI, played.lua.globals().PLAYER

    def said():
        return [x for x in played.lines() if " yards" in x or x.startswith("How to get there")]
    ui.Open("zone", 1453)
    assert said() == ["Stormwind City is north-west of you, about 1200 yards (2 minutes on foot)."]
    ui.Open("zone", 1422)                        # a flight away: the steps stay
    assert any(x.startswith("How to get there") for x in said()) and any("Fly from" in x for x in played.lines())


@needs_pack
def test_places_in_one_zone_can_be_told_apart(played):
    """The Flesh Eater's page said "Duskwood", "Duskwood", "Duskwood"."""
    ui = played.ns.UI
    ui.Open("npc", 3)
    page = ui.PageFrame("npc")
    items = list(page.list["items"].values())
    where = next(n for n, i in enumerate(items) if i.text == "Where")
    rows = [("".join(p.text for p in i.parts.values()), i.map, round(i.x * 100), round(i.y * 100)) for i in items[where + 1:where + 4]]
    assert [r[0] for r in rows] == [f"Duskwood ({x}, {y})" for _, _, x, y in rows] and len(set(rows)) == 3
    assert items[where + 1].parts[1].page == "zone" and items[where + 1].parts[2].page is None
    ui.Open("npc", 14846)                        # Lhara: one place in each of three zones needs no numbers
    texts_ = played.lines()
    assert any(x == "Mulgore" for x in texts_) and not any(x.startswith("Mulgore (") for x in texts_), texts_


@needs_pack
def test_the_minutes_to_many_places_are_those_of_the_routes():
    """Choosing between trainers asks for the way to dozens of people from one spot; the ways are
    worked out once (2026-12-22). The answer must be the one the pages show."""
    fc = conftest.FC()
    fc.load_core()
    load_pack(fc)
    differ = fc.lua.eval("""function(ns, starts, learned)
      local d, bad, n, none = ns.Data, {}, 0, 0
      ns.Travel.Known = function() return learned end
      local goals = {}
      for id, npc in pairs(d.npcs) do
        if id % 97 == 0 and npc.spots and npc.spots[1] then goals[#goals + 1] = npc.spots[1] end
      end
      for i = 1, #starts do
        local s = starts[i]
        local state = { zone = { map = s[1], x = s[2], y = s[3] }, faction = s[4], class = s[5] }
        local minutes = ns.Travel.Minutes(state)
        for _, g in ipairs(goals) do
          local route = ns.Travel.To({ map = g[1], x = g[2], y = g[3] }, state)
          local first = route and route.steps[1]
          local want = first and first.kind ~= "none" and route.minutes or nil
          local got = minutes(g[1], g[2], g[3])
          n = n + 1
          if want == nil then none = none + 1 end
          if got ~= want then bad[#bad + 1] = table.concat({ s[1], s[4], g[1], tostring(want), tostring(got) }, " ") end
        end
      end
      return table.concat(bad, "\\n"), n, none
    end""")
    starts = fc.lua.table_from([fc.lua.table_from(s) for s in (
        (1429, .42, .65, "A"), (1455, .55, .47, "A"), (1457, .35, .5, "A"), (1438, .56, .6, "A", "DRUID"),
        (1411, .52, .42, "H"), (1454, .5, .7, "H"), (1458, .6, .5, "H"), (1450, .5, .4, "H", "DRUID"))])
    for learned in (None, fc.lua.table_from({2: True, 6: True, 23: True, 11: True})):
        bad, n, none = differ(fc.ns, starts, learned)
        assert not bad, bad[:900]
        assert n > 400 and none < n / 2
