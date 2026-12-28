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


# What a click on Show on map really did ------------------------------------------------------------

def test_a_pin_the_game_did_not_set_is_not_reported_as_placed(ui):
    ui.lua.execute("C_Map.SetUserWaypoint = function() return false end")
    assert not ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")
    assert printed(ui) == ["Could not place a map pin for Vendor Two."]


def test_a_map_that_stayed_shut_is_mentioned(ui):
    """The game can refuse to open the map without an error. It is looked at a moment later."""
    ui.lua.execute("""
        WorldMapFrame = CreateFrame("Frame", "WorldMapFrame", UIParent)
        WorldMapFrame:Hide()
        C_Map.OpenWorldMap = function() end
        WowStub.HoldTimers()""")
    ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")
    assert printed(ui) == [], "the map may still open on the next frame"
    ui.lua.globals().WowStub.RunTimers()
    assert printed(ui) == ["Open your map to see the pin for Vendor Two."]


def test_a_map_that_opened_is_not_mentioned(ui):
    ui.lua.execute("""
        WorldMapFrame = CreateFrame("Frame", "WorldMapFrame", UIParent)
        WorldMapFrame:Hide()
        C_Map.OpenWorldMap = function() C_Timer.After(0, function() WorldMapFrame:Show() end) end
        WowStub.HoldTimers()""")
    ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")
    ui.lua.globals().WowStub.RunTimers()
    assert printed(ui) == []


REAL_TOMTOM = """
    -- as TomTom does it: a waypoint it already has is handed back at once, before the arrow is set
    TomTom = { waypoints = {} }
    function TomTom:SetCrazyArrow(uid, distance, title) self.arrow, self.distance = title, distance end
    function TomTom:AddWaypoint(m, x, y, opts)
        local key = m .. ":" .. x .. ":" .. y .. ":" .. opts.title
        if self.waypoints[key] then return self.waypoints[key] end
        local uid = { m, x, y, title = opts.title, arrivaldistance = 20 }
        self.waypoints[key] = uid
        if opts.crazy then self:SetCrazyArrow(uid, 20, opts.title) end
        return uid
    end
"""


def test_tomtoms_arrow_follows_the_last_show_on_map(ui):
    ui.lua.execute(REAL_TOMTOM)
    show, G = ui.ns.Waypoint.Show, ui.lua.globals()
    show(1429, 0.2, 0.3, "Vendor One")
    show(1429, 0.6, 0.7, "Vendor Two")
    assert G.TomTom.arrow == "Vendor Two"
    show(1429, 0.2, 0.3, "Vendor One")
    assert (G.TomTom.arrow, G.TomTom.distance) == ("Vendor One", 20)
    ui.lua.execute("TomTom.SetCrazyArrow = function() error('changed') end")
    assert show(1429, 0.6, 0.7, "Vendor Two"), "the pin is there even when the arrow cannot be turned"
    assert printed(ui) == []


# The map in front -----------------------------------------------------------------------------
# Owner, 2026-12-28: "when I click on show on map the map opens but doesnt come to the forefront".

@pytest.fixture
def map_(ui):
    ui.lua.execute("""
        WorldMapFrame = CreateFrame("Frame", "WorldMapFrame", UIParent)
        WorldMapFrame:SetSize(200, 200)
        WorldMapFrame:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 0, 0)
        WorldMapFrame:Hide()
        C_Map.OpenWorldMap = function() WorldMapFrame:Show() end""")
    ui.ns.UI.Open("settings")
    return ui.lua.globals().WorldMapFrame


def strata(ui):
    return ui.ns.UI.frame.GetFrameStrata(ui.ns.UI.frame)


def press(ui, over_window, over_map):
    f, m = ui.ns.UI.frame, ui.lua.globals().WorldMapFrame
    f.IsMouseOver, m.IsMouseOver = (lambda *_: over_window), (lambda *_: over_map)
    ui.lua.globals().WowStub.Fire("GLOBAL_MOUSE_DOWN", "LeftButton")


def test_show_on_map_puts_the_window_behind_the_map_until_the_map_closes(ui, map_):
    assert strata(ui) == "HIGH"
    ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")
    assert strata(ui) == "LOW" and ui.ns.UI.frame.IsShown(ui.ns.UI.frame), "behind, not closed"
    assert map_.strata is None, "the game's own window is never changed"
    map_.Hide(map_)
    assert strata(ui) == "HIGH"
    ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")
    assert strata(ui) == "LOW", "and every time after that"


def test_a_click_on_the_window_brings_it_back_but_a_click_on_the_map_does_not(ui, map_):
    ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")
    press(ui, True, True)
    assert strata(ui) == "LOW", "the map covers that part of the window"
    press(ui, False, False)
    assert strata(ui) == "LOW"
    press(ui, True, False)
    assert strata(ui) == "HIGH"


def test_fc_brings_it_to_the_front_instead_of_closing_it(ui, map_):
    f = ui.ns.UI.frame
    ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")
    ui.ns.UI.Toggle()
    assert f.IsShown(f) and strata(ui) == "HIGH"
    ui.ns.UI.Toggle()
    assert not f.IsShown(f)


def test_a_map_that_stays_shut_leaves_the_window_where_it_is(ui, map_):
    ui.lua.execute("C_Map.OpenWorldMap = function() end")
    ui.ns.Waypoint.Show(1429, 0.2, 0.3, "Vendor Two")
    assert strata(ui) == "HIGH"
