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
    assert "Gunpowder: fire the cannon at the cove door" in shown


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
