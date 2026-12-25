"""Landmarks are observations. Only encounter events and Done change a run."""
import pytest


@pytest.fixture
def guide(fc):
    fc.load_all()
    fc.ns.UI.EnsureData()
    fc.load("ForeverCompendium_Data/Dungeons.lua")
    fc.g = fc.lua.globals()
    fc.fire = fc.g.WowStub.Fire
    fc.slash = fc.g.SlashCmdList.FOREVERCOMPENDIUM
    fc.d = fc.ns.Dungeon
    fc.lua.execute("clock = 100; function GetTime() return clock end")

    def enter(instance):
        fc.g.UIStub.instance = instance
        fc.fire("PLAYER_ENTERING_WORLD")
        return fc.g.ForeverCompendiumDungeonGuide

    fc.enter = enter
    yield fc
    assert list(fc.g.WowStub.printed.values()) == []


def click(b):
    b.Click(b)


def text(fs):
    return fs.GetText(fs)


def test_last_confirmed_kill_is_independent_of_manual_steps(guide):
    fc = guide
    g = fc.enter(36)
    click(g.nextButton)
    click(g.lost)
    assert "No confirmed" in text(g.last)
    fc.fire("BOSS_KILL", 2741)
    fc.fire("ENCOUNTER_END", 2741, "", 1, 5, 1)
    assert fc.d.View().done == 1 and fc.d.View().confirmed == 1
    click(g.resume)
    click(g.nextButton)
    fc.slash("lost")
    assert "Rhahk'Zor" in text(g.last)
    assert fc.d.View().done == 2 and fc.d.View().target == 4
    fc.d.Back()
    assert fc.d.View().confirmed == 1
    fc.d.Back()
    assert fc.d.View().confirmed is None


def test_room_expires_and_unknown_or_old_room_is_never_current(guide):
    fc = guide
    g = fc.enter(36)
    fc.g.UIStub.subzone = "Mast Room"
    fc.g.WowStub.HoldTimers()
    fc.fire("ZONE_CHANGED_INDOORS")
    assert text(g.room) == "You are in: Mast Room"
    fc.g.clock = 400
    fc.g.WowStub.RunTimers()
    assert text(g.room) == "Last room  Mast Room"
    fc.fire("ZONE_CHANGED")
    assert text(g.room) == "You are in: Mast Room"
    fc.g.UIStub.subzone = "Unlisted"
    fc.fire("ZONE_CHANGED")
    assert text(g.room) == "Last room  Mast Room"
    fc.enter(None)
    fc.enter(36)
    click(g.lost)
    assert text(g.room) == "Last room  Mast Room"


def test_ruins_landmarks_do_not_guess_position_or_complete_a_boss(guide):
    fc = guide
    g = fc.enter(2999)
    fc.g.UIStub.subzone = "Market Street"
    fc.fire("ZONE_CHANGED")
    click(g.lost)
    assert g.recovery.selected == 4 and "Red-eyed statue" in text(g.next)
    assert g.map.position is None and g.map.where.IsShown(g.map.where)
    assert not g.nextButton.IsVisible(g.nextButton)
    click(g.map.markers[3])
    assert g.recovery.selected == 3 and "fireplace" in text(g.go)
    assert g.map.markers[3].focused
    click(g.here)
    assert fc.d.View().landmark == 3 and g.recovery.matched
    assert fc.d.View().done == 0 and fc.d.View().target == 1
    assert g.map.leg and g.map.leg.first < g.map.leg.last
    assert {l.thickness for l in g.map.lines.values() if l.IsShown(l)} == {1, 3}
    click(g.resume)
    assert g.map.leg is None and not g.map.markers[3].focused
    fc.slash("lost")
    assert g.recovery.selected == 3
    fc.fire("BOSS_KILL", 3353)
    assert fc.d.View().landmark is None and fc.d.View().target == 2
    assert fc.d.View().done == 1
    fc.d.Reset()
    assert fc.d.View().confirmed is None and fc.d.View().room is None


def test_shadowfang_passage_floors_and_fresh_game_reports(guide):
    fc = guide
    g = fc.enter(33)
    for kill in (2748, 2749, 2750, 2751, 2752):
        fc.fire("BOSS_KILL", kill)
    click(g.close)
    assert not g.IsShown(g)
    fc.slash("lost")
    assert g.IsShown(g) and g.recovery.selected == 5
    click(g.here)
    assert g.map.floor == 316 and "The Vacant Den" in text(g.tip)
    assert text(g.here.label) == "Next map"
    click(g.here)
    assert g.map.floor == 312 and "Lower Observatory" in text(g.tip)
    assert g.map.position.uiMap == 312
    fc.g.UIStub.subzone = "Lower Observatory"
    fc.fire("ZONE_CHANGED_INDOORS")
    assert g.map.floor == 313 and text(g.here.label) == "First map"
    assert g.recovery.matched and fc.d.View().landmark == 5
    assert fc.d.View().done == 5 and fc.d.View().target == 7
    click(g.resume)
    assert g.map.floor == 313
    fc.fire("BOSS_KILL", 2754)
    fc.d.Choose(7)
    fc.g.UIStub.subzone = ""
    fc.fire("ZONE_CHANGED")
    fc.slash("lost")
    click(g.here)
    assert [p.floor for p in g.recovery.trail.values()] == [315, 314, 313]


def test_courtyard_is_visited_twice_and_does_not_skip_the_dining_hall(guide):
    fc = guide
    g = fc.enter(33)
    fc.d.Choose(4)
    click(g.lost)
    click(g.map.markers[1])
    click(g.here)
    assert [p.floor for p in g.recovery.trail.values()] == [310, 311, 310]
    click(g.here)
    fc.g.UIStub.subzone = "The Courtyard"
    fc.fire("ZONE_CHANGED")
    assert g.map.floor == 311
    click(g.here)
    assert g.map.floor == 310
    assert fc.d.View().done == 0 and fc.d.View().target == 4


def test_dungeon_changes_clear_reference_and_selection(guide):
    fc = guide
    g = fc.enter(36)
    fc.fire("BOSS_KILL", 2741)
    click(g.lost)
    click(g.here)
    assert fc.d.View().landmark == 1
    fc.enter(33)
    assert g.recovery is None and g.map.leg is None
    assert not fc.d.Locate("deadmines", 1) and not fc.d.Locate("shadowfang", 400)
    fc.enter(36)
    assert fc.d.View().done == 1 and fc.d.View().landmark is None


def test_every_dungeon_has_a_browsable_map_and_controls_fit(guide):
    fc = guide
    g = fc.enter(33)
    choices = 0
    for key, rec in fc.ns.Data.dungeons.items():
        # Wings may share an instance. Preview every key independently.
        view = fc.d.Preview(key)
        lm = fc.ns.Landmarks
        result = lm.Build(view)
        assert result is not None, key
        floors = set()
        for n in range(1, result.count + 1):
            info = lm.Build(view, n)
            assert info.choice.name and info.choice.detail
            floors.add(info.choice.floor)
            choices += 1
        assert floors == {f.map for f in rec.floors.values()}, key
        if fc.d.Enter(rec.instance) == key:
            assert g.nextButton.GetRight(g.nextButton) <= g.lost.GetLeft(g.lost), key
            click(g.lost)
            assert g.following.GetRight(g.following) < g.resume.GetLeft(g.resume), key
            assert g.GetHeight(g) < 600, key
            if not len(rec.stops):
                assert not view.complete and "No boss route" in text(g.goal)
            click(g.resume)
    assert choices > 160


def test_a_boss_at_the_end_of_a_side_path_is_placed_where_that_path_leaves_the_route(guide):
    """Miner Johnson stands at the end of a side path. The nearest point of the main route
    as the crow flies is its far end, past two more bosses; the side path leaves it at 57."""
    fc = guide
    fc.enter(36)

    def trail(start, target):
        view = fc.d.View()
        assert view.target == target
        assert fc.d.Locate("deadmines", start)
        legs = fc.ns.Landmarks.Build(fc.d.View(), start).trail
        return [(p.floor, p.first, p.last) for p in legs.values()] if legs else None

    fc.fire("BOSS_KILL", 2741)                       # Rhahk'Zor, at point 51
    assert fc.d.Locate("deadmines", 1)
    view = fc.d.View()
    view.target, view.step = 2, view.steps[2]        # with Miner Johnson as the goal
    assert [(p.first, p.last) for p in fc.ns.Landmarks.Build(view, 1).trail.values()] == [(51, 57)]
    fc.fire("BOSS_KILL", 3676)                       # Miner Johnson
    assert trail(2, 3) == [(291, 57, 85)]            # on to Sneed's Shredder, at 85
    fc.fire("BOSS_KILL", 2742)
    fc.fire("BOSS_KILL", 2743)                       # Gilnid: the goal is now on the next floor
    legs = trail(2, 5)
    assert legs[0] == (291, 57, 141) and legs[1][0] == 292
    assert trail(4, 5)[0] == (291, 133, 141), "a boss on the main route is placed as before"


def test_where_the_way_on_starts_at_the_marker_the_words_say_go_through(guide):
    """Where a landmark stands at the very end of a floor's route, its map has no line to follow."""
    fc = guide
    fc.lua.execute("""local ns = ...     -- let the first floor end where the way to Miner Johnson leaves the route
        local pts = ns.Data.dungeons.deadmines.paths[1].pts
        while #pts > 58 do table.remove(pts) end""", fc.ns)
    g = fc.enter(36)
    for kill in (2741, 2742, 2743):
        fc.fire("BOSS_KILL", kill)
    click(g.lost)
    while g.recovery.selected != 2:
        click(g.following)
    click(g.here)
    assert not [ln for ln in g.map.lines.values() if ln.IsShown(ln) and ln.thickness == 3]
    assert text(g.tip) == "You are at the way to Ironclad Cove: go through."
    click(g.here)                    # the next map has a line, and says so
    assert text(g.tip) == "Follow the bright route toward marker 5."
    assert [ln for ln in g.map.lines.values() if ln.IsShown(ln) and ln.thickness == 3]


# The bright way in more dungeons ---------------------------------------------------------------------------

@pytest.mark.parametrize("floors, stops, gap, bright", [
    ([1], [1, 1], 0, True),                 # one line on one floor
    ([1, 2], [1, 2], 0, True),              # each floor once
    ([1, 1], [1, 1], 0, True),              # two pieces that join
    ([1, 1], [1, 1], .3, False),            # two pieces with a hole between them
    ([1, 2, 1], [1, 2, 1], 0, False),       # back on a floor: the order is not certain
    ([1, 2, 3], [1, 3, 2], 0, False),       # floors in the order of their numbers, not of the walk
    ([1, 2, 3], [1, 2, 3], 0, True),
])
def test_the_way_is_bright_only_where_the_recorded_line_is_certain(fc, floors, stops, gap, bright):
    fc.load_core()
    lua = fc.lua
    paths, x = [], 0.0
    for f in floors:
        paths.append(lua.table_from({"floor": f, "kind": "main", "pts": lua.table(x, .5, x + .1, .5)}))
        x += .1 + gap
    rec = lua.table_from({"stops": lua.table(*[lua.table_from({"floor": f}) for f in stops])})
    assert bool(fc.ns.Landmarks.Certain(rec, lua.table(*paths))) is bright


def test_from_every_landmark_the_bright_way_leads_to_the_next_boss(guide):
    """In every dungeon entered by its instance: the way starts on the landmark's floor, ends on the
    goal's, never leaves out a floor of the route and stays on recorded points."""
    fc, bright = guide, set()
    for key, rec in fc.ns.Data.dungeons.items():
        fc.enter(None)
        if fc.d.Enter(rec.instance) != key:
            continue
        view = fc.d.View()
        for start in range(1, len(view.steps) + 1):
            if not view.steps[start].floor or not fc.d.Locate(key, start):
                continue
            view = fc.d.View()
            info = fc.ns.Landmarks.Build(view, start)
            if not info.trail:
                continue
            bright.add(key)
            legs = list(info.trail.values())
            assert legs[0].floor == view.steps[start].floor and legs[-1].floor == view.step.floor, (key, start)
            assert all(1 <= p.first < p.last <= len(p.path.pts) or p.first == p.last for p in legs), (key, start)
            assert all(a.floor != b.floor or a.path is not b.path for a, b in zip(legs, legs[1:])), (key, start)
    assert len(bright) >= 18, sorted(bright)
    assert not bright & {"alcazprison", "blackmawhold", "diremaul_west", "lowerblackrock", "scholomance"}
