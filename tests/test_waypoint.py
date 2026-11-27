"""Show on map: the game-free plan, and Waypoint.Show against the UI stub's
recording map functions (tests/lua/uistub.lua). The stub proves which calls
the addon makes with which arguments; it cannot prove the game accepts them."""
import pytest


def test_waypoint_plan(fc):
    fc.load_core()
    P = fc.ns.Waypoint.Plan
    assert [P(True, True), P(True, False), P(False, True), P(False, False)] == \
        ["tomtom", "tomtom", "blizzard", "mapOnly"]


@pytest.fixture
def ui(fc):
    fc.load_all()
    return fc


def calls(fc):
    return list(fc.lua.globals().UIStub.mapCalls.values())


def printed(fc):
    return list(fc.lua.globals().WowStub.printed.values())


MAP = "C_Map.OpenWorldMap 1429"
GAME_PIN = [
    "CanSetUserWaypointOnMap 1429",
    "UiMapPoint.CreateFromCoordinates 1429 0.2 0.3",
    "SetUserWaypoint 1429 0.2 0.3",
    "SetSuperTrackedUserWaypoint true",
]
TOMTOM = ("TomTom:AddWaypoint 1429 0.2 0.3 crazy=true from=Forever Compendium"
          " persistent=false silent=true title=Vendor Two")


def test_show_with_tomtom_adds_a_tomtom_waypoint_and_opens_the_map(ui):
    ui.lua.globals().UIStub.InstallTomTom()
    ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")
    # the options table exactly: the arrow follows it, it is not saved, TomTom prints nothing
    assert calls(ui) == [TOMTOM, MAP]
    assert printed(ui) == []


def test_show_without_tomtom_sets_the_games_waypoint(ui):
    ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")
    assert calls(ui) == GAME_PIN + [MAP]
    assert printed(ui) == []


def test_the_map_opens_through_c_map_when_it_exists(ui):
    ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")
    assert MAP in calls(ui) and "OpenWorldMap 1429" not in calls(ui)


def test_the_global_open_world_map_is_used_when_c_map_has_none(ui):
    ui.lua.execute("C_Map.OpenWorldMap = nil")
    ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")
    assert calls(ui)[-1] == "OpenWorldMap 1429"
    assert printed(ui) == []


def test_a_map_that_refuses_a_pin_still_opens_and_says_so(ui):
    ui.lua.globals().UIStub.canWaypoint = False
    ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")
    assert calls(ui) == ["CanSetUserWaypointOnMap 1429", MAP]
    assert printed(ui) == ["Could not place a map pin for Vendor Two."]


@pytest.mark.parametrize("failing", ["SetUserWaypoint", "CanSetUserWaypointOnMap",
                                     "UiMapPoint.CreateFromCoordinates", "SetSuperTrackedUserWaypoint"])
def test_a_game_call_that_raises_is_caught_and_reported(ui, failing):
    ui.lua.globals().UIStub.fail[failing] = True
    ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")   # no error escapes
    assert printed(ui) == ["Could not place a map pin for Vendor Two."]
    assert calls(ui)[-1] == MAP


def test_a_raising_tomtom_falls_back_to_the_games_pin(ui):
    G = ui.lua.globals()
    G.UIStub.InstallTomTom()
    G.UIStub.fail["TomTom:AddWaypoint"] = True
    ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")
    assert calls(ui) == [TOMTOM] + GAME_PIN + [MAP]
    assert printed(ui) == []


def test_a_raising_tomtom_and_a_refused_map_are_reported(ui):
    G = ui.lua.globals()
    G.UIStub.InstallTomTom()
    G.UIStub.fail["TomTom:AddWaypoint"] = True
    G.UIStub.canWaypoint = False
    ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")
    assert printed(ui) == ["Could not place a map pin for Vendor Two."]


def test_a_map_that_cannot_open_is_reported(ui):
    G = ui.lua.globals()
    G.UIStub.fail["C_Map.OpenWorldMap"] = True
    ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")
    assert "SetUserWaypoint 1429 0.2 0.3" in calls(ui)
    assert printed(ui) == ["Open your map to see the pin for Vendor Two."]


def test_in_combat_the_pin_is_set_and_the_map_left_closed(ui):
    G = ui.lua.globals()
    G.UIStub.inCombat = True
    ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")
    assert "SetUserWaypoint 1429 0.2 0.3" in calls(ui)
    assert MAP not in calls(ui) and "OpenWorldMap 1429" not in calls(ui)
    assert printed(ui) == ["Open your map to see the pin for Vendor Two."]


def test_missing_map_functions_do_not_raise(ui):
    ui.lua.execute("OpenWorldMap = nil; C_Map = nil; UiMapPoint = nil; C_SuperTrack = nil; TomTom = nil")
    ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")
    assert printed(ui) == ["Could not place a map pin for Vendor Two."]


def test_waypoint_touches_no_game_function_at_load_time(fc):
    # Core files load without the UI stub: no map globals exist at all
    fc.load_core()
    assert fc.ns.Waypoint is not None
