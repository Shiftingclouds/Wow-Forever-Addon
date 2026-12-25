"""The dungeon guide panel, its map with the game's position layer, and the dungeon pages.

Owner (2026-11-29): "i just want to see where i am on the map". The addon cannot
read a position inside a dungeon, but the game can draw one on a map layer the
addon lays over its own map. The stub records what that layer was asked to show;
whether the game draws it inside a dungeon is the owner's in-game check."""
import pytest

ART = "{ layerWidth = 1002, layerHeight = 668, tileWidth = 256, tileHeight = 256, tiles = { 11, 12, 13, 14, 21, 22, 23, 24, 31, 32, 33, 34 } }"


@pytest.fixture
def dg(fc):
    fc.load_all()
    fc.lua.execute(f"UIStub.mapArt[291] = {ART}; UIStub.mapArt[292] = {ART}")
    fc.G = fc.lua.globals()
    fc.fire = fc.G.WowStub.Fire
    yield fc
    assert list(fc.G.WowStub.printed.values()) == []


def enter(fc, instance=36):
    fc.G.UIStub.instance = instance
    fc.fire("PLAYER_ENTERING_WORLD")
    return fc.G.ForeverCompendiumDungeonGuide


def kill(fc, encounter, success=1):
    fc.fire("ENCOUNTER_END", encounter, "A boss", 1, 5, success)


def texts(fc, frame):
    return list(fc.G.UIStub.Texts(frame).values())


def shown_markers(m):
    return [k for k in m.markers.values() if k.IsShown(k)]


def test_no_panel_outside_a_dungeon(dg):
    dg.fire("PLAYER_ENTERING_WORLD")
    assert dg.G.ForeverCompendiumDungeonGuide is None


def test_entering_a_dungeon_shows_the_guide_with_the_first_boss(dg):
    g = enter(dg)
    assert g.IsShown(g) is True
    shown = texts(dg, g)
    assert "DEADMINES" in shown and "0 / 6 bosses" in shown
    assert "Rhahk'Zor" in shown and "Follow the route from the entrance." in shown
    assert g.shape.line.texture == dg.ns.Theme.texture.rim11, "black glass, like the other panels"


def test_the_map_shows_the_floor_in_the_games_own_art(dg):
    m = enter(dg).map
    assert m.floor == 291
    tiles = [t for t in m.tiles.values() if t.IsShown(t)]
    assert [t.texture for t in tiles] == [11, 12, 13, 14, 21, 22, 23, 24, 31, 32, 33, 34]
    width = m.GetWidth(m)
    assert tiles[0].GetWidth(tiles[0]) == pytest.approx(256 * width / 1002)
    assert tiles[5].GetLeft(tiles[5]) - m.GetLeft(m) == pytest.approx(256 * width / 1002), "second column"
    assert m.GetHeight(m) == pytest.approx(width * 668 / 1002)
    assert m.clips is True, "tiles that overhang the map edge are cut off"


def test_the_route_and_the_bosses_are_drawn_on_it(dg):
    m = enter(dg).map
    lines = [ln for ln in m.lines.values() if ln.IsShown(ln)]
    assert len(lines) > 10
    accent = [round(v, 3) for v in dg.ns.Theme.color.accent.values()]
    assert [round(v, 3) for v in lines[0].color.values()] == accent, "the main route"
    marks = shown_markers(m)
    assert [k.label.GetText(k.label) for k in marks] == ["1", "2", "3", "4"], "the four stops on this floor"
    first = marks[0]
    assert first.GetLeft(first) + first.GetWidth(first) / 2 - m.GetLeft(m) == pytest.approx(0.3653 * m.GetWidth(m))
    assert first.target is True and marks[2].target is False


def test_the_game_is_asked_to_draw_where_you_are(dg):
    m = enter(dg).map
    layer = m.position
    assert layer.kind == "UnitPositionFrame" and layer.uiMap == 291 and layer.finalized is True
    assert layer.IsShown(layer) is True
    assert [u.unit for u in layer.units.values()] == ["player"]
    assert layer.units[1].showFacing is False, "a marker, not a pointing arrow"
    assert layer.units[1].width >= 14
    assert m.where.IsShown(m.where) is False, "no apology needed when the layer is there"


def test_group_members_are_drawn_too(dg):
    dg.lua.execute("UIStub.units.party1 = true; UIStub.units.party3 = true")
    layer = enter(dg).map.position
    assert [u.unit for u in layer.units.values()] == ["player", "party1", "party3"]
    assert layer.units[2].width < layer.units[1].width, "you are the big one"


def test_a_boss_kill_moves_the_guide_on(dg):
    g = enter(dg)
    kill(dg, 2741)
    shown = texts(dg, g)
    assert "1 / 6 bosses" in shown and "Sneed's Shredder" in shown
    assert "Tip: Destroy the Shredder, then kill Sneed when he jumps out" in shown
    assert any(t.startswith("Last: Rhahk'Zor") for t in shown)
    marks = shown_markers(g.map)
    assert marks[0].done is True and marks[2].target is True


def test_a_wipe_changes_nothing(dg):
    g = enter(dg)
    kill(dg, 2741, success=0)
    assert "0 / 6 bosses" in texts(dg, g)


def test_the_map_follows_to_the_next_floor_and_shows_its_hint(dg):
    g = enter(dg)
    for enc in (2741, 2742, 2743):
        kill(dg, enc)
    assert g.map.floor == 292 and g.map.position.uiMap == 292
    shown = texts(dg, g)
    assert "Mr. Smite" in shown and "Go: on to Ironclad Cove" in shown
    assert "a. Gunpowder: fire the cannon at the cove door" in shown


def test_the_buttons_tick_and_untick(dg):
    g = enter(dg)
    g.nextButton.Click(g.nextButton)
    assert "1 / 6 bosses" in texts(dg, g)
    g.backButton.Click(g.backButton)
    assert "0 / 6 bosses" in texts(dg, g)


def test_the_room_the_game_names_is_shown(dg):
    g = enter(dg)
    dg.G.UIStub.subzone = "Mast Room"
    dg.fire("ZONE_CHANGED_INDOORS")
    assert "You are in: Mast Room" in texts(dg, g)


def test_leaving_hides_it_and_coming_back_keeps_the_run(dg):
    g = enter(dg)
    kill(dg, 2741)
    dg.G.UIStub.instance = None
    dg.fire("PLAYER_ENTERING_WORLD")
    assert g.IsShown(g) is False
    assert enter(dg).IsShown(g) is True and "1 / 6 bosses" in texts(dg, g)


def test_the_x_hides_it_until_the_next_dungeon_visit(dg):
    g = enter(dg)
    g.close.Click(g.close)
    assert g.IsShown(g) is False
    kill(dg, 2741)
    assert g.IsShown(g) is False, "dismissed: a kill does not bring it back"
    dg.G.UIStub.instance = None
    dg.fire("PLAYER_ENTERING_WORLD")
    assert enter(dg).IsShown(g) is True


def test_slash_fc_dungeon_turns_the_guide_off_and_on(dg):
    slash = dg.G.SlashCmdList["FOREVERCOMPENDIUM"]
    slash("dungeon")
    assert list(dg.G.WowStub.printed.values()) == ["Dungeon guide is off."]
    assert enter(dg) is None
    slash("dungeon")
    g = dg.G.ForeverCompendiumDungeonGuide
    assert g is not None and g.IsShown(g) is True, "turned on while standing in a dungeon"
    dg.lua.execute("WowStub.printed = {}")


def test_without_the_position_layer_the_guide_still_works_and_says_so(dg):
    dg.G.UIStub.noPositionLayer = True
    g = enter(dg)
    assert g.map.position is None
    assert g.map.where.IsShown(g.map.where) and "position" in g.map.where.GetText(g.map.where)
    kill(dg, 2741)
    assert "1 / 6 bosses" in texts(dg, g)


def shown_minis(m):
    return [t for t in m.minis.values() if t.IsShown(t)]


def test_with_the_games_map_art_no_minimap_picture_is_drawn(dg):
    m = enter(dg).map
    assert shown_minis(m) == []


def test_without_map_art_the_games_minimap_pictures_make_the_map(dg):
    """Owner (2026-12-02): "there is no map and there are only lines for dungeons"."""
    dg.lua.execute("UIStub.mapArt[291] = nil")
    m = enter(dg).map
    parts = list(dg.ns.Data.dungeons.deadmines.floors[1].minimap.values())
    minis = shown_minis(m)
    assert len(minis) == len(parts) > 3
    assert [t for t in m.tiles.values() if t.IsShown(t)] == []
    first, part = minis[0], list(parts[0].values())
    w, h = m.GetWidth(m), m.GetHeight(m)
    assert first.texture == part[0], "the game's own file, by number"
    assert first.GetLeft(first) - m.GetLeft(m) == pytest.approx(part[1] * w)
    assert m.GetTop(m) - first.GetTop(first) == pytest.approx(part[2] * h)
    assert (first.GetWidth(first), first.GetHeight(first)) == (pytest.approx(part[3] * w), pytest.approx(part[4] * h))
    assert list(first.texCoord.values()) == part[5:13]
    assert len([ln for ln in m.lines.values() if ln.IsShown(ln)]) > 10, "the route is drawn over it"
    assert m.position.IsShown(m.position) and m.position.uiMap == 291, "the game still knows this floor"
    assert not m.where.IsShown(m.where)


def test_a_new_dungeons_floor_shows_minimap_pictures_but_cannot_show_where_you_are(dg):
    dg.ns.UI.EnsureData()                        # the data addon loads on demand
    floor = dg.ns.Data.dungeons.deadmines.floors[1]
    floor.picture = True                         # as the nine dungeons new in WoW: Forever are
    m = enter(dg).map
    assert len(shown_minis(m)) > 3
    assert m.position is None or not m.position.IsShown(m.position)
    assert m.where.GetText(m.where) == "The game cannot show where you are on this floor: follow the steps."
    assert m.where.IsShown(m.where)


def test_a_floor_with_no_picture_of_any_kind_shows_the_route_on_a_plain_card(dg):
    dg.ns.UI.EnsureData()
    floor = dg.ns.Data.dungeons.deadmines.floors[1]
    floor.picture, floor.minimap = True, None
    m = enter(dg).map
    assert [t for t in m.tiles.values() if t.IsShown(t)] == [] and shown_minis(m) == []
    assert len([ln for ln in m.lines.values() if ln.IsShown(ln)]) > 10
    assert m.position is None or not m.position.IsShown(m.position)
    assert m.where.IsShown(m.where) and "only the route is drawn" in m.where.GetText(m.where)


def test_finishing_the_dungeon(dg):
    g = enter(dg)
    for enc in (2741, 2742, 2743, 2745, 2744, 2747):
        kill(dg, enc)
    shown = texts(dg, g)
    assert "6 / 6 bosses" in shown and "Dungeon complete." in shown


def test_the_dungeons_page_lists_them_by_level(dg):
    UI = dg.ns.UI
    UI.Toggle()
    UI.Open("dungeons")
    shown = texts(dg, UI.PageFrame("dungeons"))
    assert "Deadmines" in shown and "Levels 18-24" in shown
    assert "Dungeons" in [b.label.GetText(b.label) for b in UI.navButtons.values()]


def test_a_dungeon_page_lists_every_step_and_shows_the_map(dg):
    UI = dg.ns.UI
    UI.Toggle()
    UI.Open("dungeon", "deadmines")
    f = UI.PageFrame("dungeon")
    shown = texts(dg, f)
    for t in ("1. Rhahk'Zor", "3. Sneed's Shredder", "2. Miner Johnson (rare)", "BOSSES, IN ORDER"):
        assert t in shown, (t, shown)
    # a long tip is wrapped over rows (tests/test_wrap_and_resize.py), so the last steps are
    # further down the list, which scrolls; the list holds all of it
    listed = [i.text for i in f.list["items"].values() if i.kind == "text"]
    assert "7. Cookie (optional)" in listed
    assert "Destroy the Shredder, then kill Sneed when he jumps out" in " ".join(t.strip() for t in listed)
    assert f.map.floor == 291 and len(shown_markers(f.map)) == 4
    assert [c.label.GetText(c.label) for c in f.floorChips.values() if c.IsShown(c)] == ["Deadmines", "Ironclad Cove"]
    chip = f.floorChips[2]
    chip.Click(chip)
    assert f.map.floor == 292 and len(shown_markers(f.map)) == 4
    assert (f.mapButton.map, f.mapButton.x, f.mapButton.y) == (1436, 0.382, 0.7748), "the entrance"


def test_floor_buttons_fit_above_the_map_for_every_dungeon(dg):
    ui = dg.ns.UI
    ui.Toggle()
    dg.load("ForeverCompendium_Data/Dungeons.lua")
    for width, height in [(880, 580), (1600, 580)]:
        ui.SetWindowSize(width, height)
        for key, rec in dg.ns.Data.dungeons.items():
            ui.Open("dungeon", key)
            page = ui.PageFrame("dungeon")
            m = page.map
            assert page.shownID == key and m.GetBottom(m) >= page.GetBottom(page), key
            buttons = [b for b in page.floorChips.values() if b.IsShown(b)]
            assert len(buttons) == len(rec.floors), key
            previous = None
            for i in range(1, len(rec.floors) + 1):
                b = page.floorChips[i]
                assert b.GetLeft(b) >= page.list.GetRight(page.list), key
                assert b.GetRight(b) <= page.header.GetRight(page.header), key
                assert b.GetBottom(b) >= m.GetTop(m) and b.GetTop(b) <= page.header.GetBottom(page.header), key
                if previous:
                    assert (b.GetLeft(b) >= previous.GetRight(previous)
                            or b.GetTop(b) <= previous.GetBottom(previous)), key
                previous = b


def test_same_named_floors_are_numbered_and_selection_survives_resize(dg):
    ui = dg.ns.UI
    ui.Toggle()
    dg.load("ForeverCompendium_Data/Dungeons.lua")
    ui.Open("dungeon", "blackmawhold")
    page = ui.PageFrame("dungeon")
    buttons = page.floorChips
    assert [buttons[i].label.GetText(buttons[i].label) for i in range(1, 7)] == [
        f"Floor {i}" for i in range(1, 7)]
    buttons[6].Click(buttons[6])
    for width, height in [(1400, 900), (880, 580)]:
        ui.SetWindowSize(width, height)
        assert buttons[6].selected and page.map.floor == page.view.floors[6].map
    ui.Open("dungeon", "deadmines")
    assert buttons[1].label.GetText(buttons[1].label) == "Deadmines"
    assert not buttons[6].IsShown(buttons[6])


def test_the_guide_title_opens_the_dungeon_page(dg):
    g = enter(dg)
    g.pageButton.Click(g.pageButton)
    cur = dg.ns.UI.Current()
    assert tuple(cur) == ("dungeon", "deadmines")


# The run, as the game reports it ---------------------------------------------------------------------

def clock(fc, now):
    fc.lua.execute("Now = ...; function GetTime() return Now end", now)


def leave(fc):
    fc.G.UIStub.instance, fc.G.UIStub.bestMap, fc.G.UIStub.subzone = None, None, ""
    fc.fire("PLAYER_ENTERING_WORLD")


def real(fc):
    """The real dungeons in place of the fixture's one."""
    fc.ns.UI.EnsureData()
    fc.load("ForeverCompendium_Data/Dungeons.lua")


def click(b):
    b.Click(b)


def page(fc, key):
    """The dungeon's page, opened: (frame, its two header lines, the texts of its list)."""
    if not fc.G.ForeverCompendiumFrame or not fc.G.ForeverCompendiumFrame.IsShown(fc.G.ForeverCompendiumFrame):
        fc.ns.UI.Toggle()
    fc.ns.UI.Open("dungeon", key)
    f = fc.ns.UI.PageFrame("dungeon")
    listed = [(i.text or "") + "".join(p.text for p in (i.parts or fc.lua.table()).values())
              for i in f.list["items"].values()]
    return f, [ln.GetText(ln) for ln in f.lines.values()], [" ".join(t.split()) for t in listed]


def test_the_second_run_of_a_dungeon_starts_at_the_first_boss(dg):
    clock(dg, 100)
    g = enter(dg)
    for enc in (2741, 2742, 2743, 2745, 2744, 2747):
        kill(dg, enc)
    leave(dg)
    clock(dg, 3700)
    enter(dg)
    shown = texts(dg, g)
    assert "0 / 6 bosses" in shown and "Rhahk'Zor" in shown and "Dungeon complete." not in shown


def test_pulling_a_dead_boss_again_starts_a_new_run(dg):
    clock(dg, 100)
    g = enter(dg)
    kill(dg, 2741)
    clock(dg, 2000)
    dg.fire("ENCOUNTER_START", 2741, "Rhahk'Zor", 1, 5)
    assert "0 / 6 bosses" in texts(dg, g)


def test_the_reset_message_in_the_chat_ends_the_run(dg):
    g = enter(dg)
    kill(dg, 2741)
    leave(dg)
    dg.fire("CHAT_MSG_SYSTEM", "Deadmines has been reset.")
    enter(dg)
    assert "0 / 6 bosses" in texts(dg, g)


def test_values_the_game_hides_are_not_looked_at(dg):
    """This client can hand an addon a value that raises an error when it is compared."""
    dg.lua.execute("""local real = "hidden"
        Hidden = setmetatable({}, { __eq = function() error("looked at") end, __index = function() error("looked at") end })
        function issecretvalue(v) return rawequal(v, Hidden) end""")
    g = enter(dg)
    hidden = dg.G.Hidden
    dg.fire("ENCOUNTER_START", hidden, hidden, 1, 5)
    dg.fire("ENCOUNTER_END", hidden, hidden, 1, 5, hidden)
    dg.fire("BOSS_KILL", hidden, hidden)
    dg.fire("CHAT_MSG_SYSTEM", hidden)
    assert "0 / 6 bosses" in texts(dg, g)


def test_start_over_is_offered_when_the_dungeon_is_complete(dg):
    g = enter(dg)
    assert not g.again.IsShown(g.again)
    for enc in (2741, 2742, 2743, 2745, 2744):
        kill(dg, enc)
    done = g.nextButton.GetTop(g.nextButton)
    click(g.nextButton)                      # the last boss, by hand
    assert g.again.IsVisible(g.again)
    assert g.again.GetBottom(g.again) > done, "a second click where Done was does not start over"
    assert g.again.GetBottom(g.again) > g.map.GetTop(g.map) and g.again.GetTop(g.again) < g.next.GetBottom(g.next) + 1
    click(g.again)
    shown = texts(dg, g)
    assert "0 / 6 bosses" in shown and "Rhahk'Zor" in shown and not g.again.IsShown(g.again)


def test_a_half_done_run_can_be_started_over_from_the_dungeons_page(dg):
    f, _, _ = page(dg, "deadmines")
    assert not f.again.IsShown(f.again)
    g = enter(dg)
    dg.G.UIStub.subzone = "Mast Room"
    dg.fire("ZONE_CHANGED_INDOORS")
    kill(dg, 2741)
    assert f.again.IsVisible(f.again)
    click(f.again)
    assert dg.ns.Dungeon.View().done == 0 and not f.again.IsShown(f.again)
    assert "You are in: Mast Room" in texts(dg, g), "you have not moved"


@pytest.mark.parametrize("instance,floor,room,key", [
    (189, 303, "", "sm_library"), (189, 304, "", "sm_armory"), (189, None, "Crusader's Chapel", "sm_cathedral"),
    (429, 236, "The Maul", "diremaul_west"), (429, 240, "The Maul", "diremaul_east"), (429, 235, "", "diremaul_north"),
    (229, None, "The Rookery", "upperblackrock"), (229, 253, "Hall of Blackhand", "upperblackrock"),
    (229, 252, "Mok'Doom", "lowerblackrock"),
    (329, 318, "", "stratholme_undead"), (329, None, "Slaughter Square", "stratholme_undead"),
    (329, 317, "", "stratholme")])
def test_the_guide_opens_on_the_wing_you_walk_into(dg, instance, floor, room, key):
    real(dg)
    dg.G.UIStub.bestMap, dg.G.UIStub.subzone = floor, room
    enter(dg, instance)
    assert dg.ns.Dungeon.Current() == key


def test_the_wing_follows_when_the_game_names_a_room(dg):
    real(dg)
    enter(dg, 189)
    assert dg.ns.Dungeon.Current() == "sm_graveyard", "nothing to go by yet"
    dg.G.UIStub.subzone = "Hall of Champions"
    dg.fire("ZONE_CHANGED")
    assert dg.ns.Dungeon.Current() == "sm_armory"
    leave(dg)
    enter(dg, 189)                           # back from the graveyard after a wipe
    assert dg.ns.Dungeon.Current() == "sm_armory"


def test_the_cathedral_is_complete_after_the_fight_with_both_its_bosses(dg):
    real(dg)
    g = enter(dg, 189)
    kill(dg, 450)
    shown = texts(dg, g)
    assert "2 / 2 bosses" in shown and "Dungeon complete." in shown


def test_a_boss_fight_outweighs_a_map_that_changed_without_a_word(dg):
    real(dg)
    enter(dg, 189)
    graveyard = dg.ns.Data.dungeons["sm_graveyard"].floors[1].map
    dg.G.UIStub.bestMap = graveyard           # the game sent no event for this
    dg.fire("ENCOUNTER_START", 450, "Mograine", 1, 5)
    assert dg.ns.Dungeon.Current() == "sm_cathedral"
    dg.fire("ZONE_CHANGED")
    assert dg.ns.Dungeon.Current() == "sm_cathedral", "the fight has shown that this map is wrong"


def test_every_dungeon_can_be_finished_by_its_boss_kills_alone(dg):
    real(dg)
    D = dg.ns.Dungeon
    for key, rec in dg.ns.Data.dungeons.items():
        D.Leave()
        D.Enter(rec.instance)
        stops = [s for s in rec.stops.values() if s.kind == "boss"]
        for stop in stops:
            for encounter in stop.encounters.values():
                assert D.BossKilled(encounter) is True, (key, stop.name)
        assert D.Current() == key and D.View().complete is True, key


# Which way to go -------------------------------------------------------------------------------------------

def test_in_zulfarrak_the_way_to_the_last_boss_starts_at_the_one_before(dg):
    real(dg)
    g = enter(dg, 209)
    assert "Follow the route from the entrance." in texts(dg, g), "not the way from a rare nobody has met"
    for enc in (596, 595, 597, 598, 599, 593):
        kill(dg, enc)
    shown = texts(dg, g)
    assert "Chief Ukorz Sandscalp" in shown and "Go: east, about 180 yards" in shown


def test_a_dungeon_without_a_scale_sends_you_to_the_marker_not_to_the_entrance(dg):
    real(dg)
    g = enter(dg, 2999)
    for enc in (3353, 3355, 3411, 3357, 3412):
        kill(dg, enc)
    shown = texts(dg, g)
    number = dg.ns.Dungeon.View().target
    assert "Rath'mael" in shown and f"Follow the route on the map to marker {number}." in shown
    assert "Follow the route from the entrance." not in shown


def test_the_way_to_another_floor_of_blackmaw_hold_names_the_floor(dg):
    real(dg)
    g = enter(dg, 2974)
    kill(dg, 3316)
    shown = texts(dg, g)
    assert "Withermaw" in shown and "Go: on to floor 2" in shown


# The map: markers and tips -----------------------------------------------------------------------------------

def test_a_click_on_a_marker_makes_that_boss_the_next_step(dg):
    g = enter(dg)
    rare = shown_markers(g.map)[1]
    rare.scripts.OnEnter(rare)
    assert "Click to make this the next step." in list(dg.G.GameTooltip.lines.values())
    click(rare)
    assert "Miner Johnson" in texts(dg, g)
    click(g.nextButton)
    v = dg.ns.Dungeon.View()
    assert v.steps[2].done is True and v.step.name == "Rhahk'Zor"
    rare.scripts.OnEnter(rare)
    assert "Click to make this the next step." not in list(dg.G.GameTooltip.lines.values()), "he is done"
    click(rare)
    assert dg.ns.Dungeon.View().step.name == "Rhahk'Zor"


@pytest.mark.parametrize("instance,name", [(48, "Baron Aquanis"), (2994, "Commander Folkar"), (3039, "Bossman Toof")])
def test_a_boss_whose_death_the_game_does_not_report_can_be_ticked_as_his_note_says(dg, instance, name):
    real(dg)
    g = enter(dg, instance)
    D = dg.ns.Dungeon
    stop = next(s for s in D.View().steps.values() if s.name == name)
    assert "Done, next step" in stop.note
    for _ in range(12):                      # play until his floor is on the map
        marker = next((k for k in shown_markers(g.map) if k.step.name == name), None)
        if marker:
            break
        click(g.nextButton)
    click(marker)
    assert name in texts(dg, g)
    click(g.nextButton)
    assert D.View().steps[stop.index].done is True


def test_a_boss_summoned_where_another_stood_has_a_marker_of_his_own(dg):
    real(dg)
    g = enter(dg, 230)
    kill(dg, 227)
    D = dg.ns.Dungeon
    ring = next(s for s in D.View().steps.values() if s.name == "Ring of Law")
    marks = {k.step.name: k for k in shown_markers(g.map)}
    a, b = marks["Ring of Law"], marks["Theldren"]
    assert ring.floor == g.map.floor and b.GetLeft(b) >= a.GetRight(a) - 0.01, "beside it, not on top of it"


def test_a_rare_without_a_recorded_place_is_listed_but_not_marked(dg):
    real(dg)
    g = enter(dg, 2974)
    _, _, listed = page(dg, "blackmawhold")
    at = listed.index("11. Mopes (rare)")
    assert listed[at + 1] == "The exact place is not recorded."
    for floor in dg.ns.Data.dungeons.blackmawhold.floors.values():
        g.map.Draw(g.map, dg.ns.Dungeon.View(), floor.map)
        assert not {"10", "11", "12"} & {k.label.GetText(k.label) for k in shown_markers(g.map)}
    click(g.lost)
    assert g.recovery.count == 9 and g.IsShown(g)


def test_a_tip_that_says_here_has_its_letter_on_the_map(dg):
    real(dg)
    g = enter(dg, 34)
    assert "a, b. Targorr can also be in this cell" in texts(dg, g), "once, with both cells"
    marks = [k for k in g.map.tips.values() if k.IsShown(k)]
    assert [k.label.GetText(k.label) for k in marks] == ["a", "b"]
    hints = dg.ns.Data.dungeons.stockade.hints
    for k, hint in zip(marks, hints.values()):
        assert k.GetLeft(k) + k.GetWidth(k) / 2 - g.map.GetLeft(g.map) == pytest.approx(hint.x * g.map.GetWidth(g.map))
    marks[1].scripts.OnEnter(marks[1])
    assert list(dg.G.GameTooltip.lines.values()) == ["b. Targorr can also be in this cell"]


def test_no_tip_is_listed_twice_on_a_page(dg):
    real(dg)
    for key in dg.ns.Data.dungeons.keys():
        _, _, listed = page(dg, key)
        for hint in (dg.ns.Data.dungeons[key].hints or dg.lua.table()).values():
            start = hint.text[:25]           # a long tip goes on over several rows
            assert len([t for t in listed if start in t]) == 1, (key, hint.text)


# The pages and the run -----------------------------------------------------------------------------------------

def test_the_open_page_follows_the_run(dg):
    g = enter(dg)
    f, head, _ = page(dg, "deadmines")
    assert head[1] == "0 of 6 done this run"
    kill(dg, 2741)
    assert f.lines[2].GetText(f.lines[2]) == "1 of 6 done this run"
    click(g.nextButton)
    assert f.lines[2].GetText(f.lines[2]) == "2 of 6 done this run"


def test_the_page_shows_the_floor_of_the_next_boss_and_leaves_a_picked_floor_alone(dg):
    enter(dg)
    f, _, _ = page(dg, "deadmines")
    assert f.map.floor == 291
    click(f.floorChips[2])
    dg.G.UIStub.subzone = "Goblin Foundry"
    dg.fire("ZONE_CHANGED_INDOORS")          # redraws the page; the next boss is the same
    assert f.map.floor == 292, "the player picked it"
    click(f.floorChips[1])
    for enc in (2741, 2742, 2743):
        kill(dg, enc)
    assert f.map.floor == 292, "Mr. Smite is in Ironclad Cove"


def test_with_the_panel_off_the_run_is_still_followed(dg):
    dg.ns.DB().dungeonGuide = False
    enter(dg)
    kill(dg, 2741)
    assert dg.G.ForeverCompendiumDungeonGuide is None
    assert dg.ns.Dungeon.Current() == "deadmines" and dg.ns.Dungeon.View().done == 1
    dg.ns.UI.Toggle()
    dg.ns.UI.Open("home")
    shown = texts(dg, dg.ns.UI.PageFrame("home").localGuide)
    assert shown[0] == "Deadmines" and "Full guide" in shown and "I'm lost" in shown


def test_with_the_panel_off_the_page_and_the_lost_command_say_so(dg):
    dg.ns.DB().dungeonGuide = False
    _, head, _ = page(dg, "deadmines")
    assert head[1] == "The dungeon guide is off in Settings."
    enter(dg)
    dg.G.SlashCmdList["FOREVERCOMPENDIUM"]("lost")
    assert list(dg.G.WowStub.printed.values()) == ["The dungeon guide is off. Type /fc dungeon to turn it on."]
    dg.lua.execute("WowStub.printed = {}")


def test_one_boss_is_one_boss(dg):
    real(dg)
    _, head, _ = page(dg, "sm_armory")
    assert head[0] == "Suggested levels 36-44 \u00b7 1 boss"
    g = enter(dg, 189)
    kill(dg, 448)
    assert "1 / 1 boss" in texts(dg, g)


def test_a_page_gives_the_levels_the_group_finder_suggests(dg):
    _, head, _ = page(dg, "deadmines")
    assert head[0] == "Levels 18-24 \u00b7 6 bosses", "without them, those of the route data"
    real(dg)
    _, head, _ = page(dg, "deadmines")
    assert head[0] == "Suggested levels 17-26 \u00b7 6 bosses"
    dg.ns.UI.Open("dungeons")
    shown = texts(dg, dg.ns.UI.PageFrame("dungeons"))
    assert "The levels are the ones the game's Group Finder suggests." in shown and "Levels 17-26" in shown


def test_a_page_says_where_the_entrance_is_or_that_it_is_not_recorded(dg):
    real(dg)
    f, _, listed = page(dg, "dalaran")
    assert (f.mapButton.map, f.mapButton.x, f.mapButton.y) == (1416, 0.085, 0.593)
    assert any("Dalaran Sewer Key" in t for t in listed)
    dg.lua.execute("local ns = ...; ns.Data.dungeons.dalaran.entrance = nil", dg.ns)
    f, _, listed = page(dg, "dalaran")
    assert "The entrance is not recorded." in listed and not f.mapButton.IsShown(f.mapButton)


def test_no_marker_of_any_dungeon_hides_another(dg):
    """Was: boss 6 of Blackrock Depths under 8, a tip of Ragefire Chasm under boss 3, Zul'Farrak 9 under 10."""
    real(dg)
    g = enter(dg, 230)
    m, D, looked = g.map, dg.ns.Dungeon, 0
    for key, d in dg.ns.Data.dungeons.items():
        view = D.Preview(key)
        for floor in (d.floors or {}).values():
            m.Draw(m, view, floor.map)
            marks = [k for k in [*m.markers.values(), *m.tips.values()] if k.IsShown(k)]
            looked += len(marks)
            at = [((k.GetLeft(k) + k.GetRight(k)) / 2, (k.GetTop(k) + k.GetBottom(k)) / 2) for k in marks]
            for i, (x, y) in enumerate(at):
                assert m.GetLeft(m) <= x <= m.GetRight(m), key
                for a, b in at[i + 1:]:
                    assert abs(a - x) > 10 or abs(b - y) > 10, (key, marks[i].label.GetText(marks[i].label))
    assert looked > 200
