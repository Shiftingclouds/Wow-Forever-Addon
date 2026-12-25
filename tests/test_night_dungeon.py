"""Inside a dungeon its map is the large card of the Suggested page (design/mockups/suggested)."""
import pytest

from letters import cut_off, overlaps, use_real_widths
from test_night_home import PACK, inside
from test_night_window import OTHERS

ART = "{ layerWidth = 1002, layerHeight = 668, tileWidth = 256, tileHeight = 256, tiles = { 11, 12, 13, 14, 21, 22, 23, 24, 31, 32, 33, 34 } }"


def start(fc):
    use_real_widths(fc.lua)
    fc.G = fc.lua.globals()
    fc.G.WowStub.Fire("PLAYER_LOGIN")
    t = fc.lua.table
    fc.game(Level=lambda: 25, Professions=lambda: t(
        t(skillLine=197, name="Tailoring", skill=62, max=150), t(skillLine=333, name="Enchanting", skill=54, max=75)))
    fc.UI, fc.W = fc.ns.UI, fc.ns.Widgets


@pytest.fixture
def dun(fc):
    fc.load_all()
    fc.lua.execute(f"UIStub.mapArt[291] = {ART}; UIStub.mapArt[292] = {ART}")
    start(fc)
    fc.G.UIStub.instance = 36
    fc.G.WowStub.Fire("PLAYER_ENTERING_WORLD")
    fc.UI.Toggle()
    fc.home = fc.UI.PageFrame("home")
    fc.p = fc.home.dungeonCard
    yield fc
    assert list(fc.G.WowStub.printed.values()) == []


def kill(fc, encounter):
    fc.G.WowStub.Fire("ENCOUNTER_END", encounter, "A boss", 1, 5, 1)


def shown(items):
    return [i for i in items.values() if i.IsVisible(i)]


def names(m):
    return {k.step.index: k.name.text for k in shown(m.markers) if k.name and k.name.IsVisible(k.name)}


# The card -------------------------------------------------------------------------------------------------

def test_the_map_is_the_card_at_the_top_and_starts_big(dun):
    p, m = dun.p, dun.p.map
    assert p.IsVisible(p) and not dun.home.localGuide.IsShown(dun.home.localGuide)
    assert m.IsVisible(m) and m.floor == 291 and p.trim.always
    assert m.GetTop(m) == p.GetTop(p) - 72 and inside(m, p)
    assert p.GetHeight(p) > 380 and m.GetWidth(m) > 700, "as large as the page allows"
    assert not cut_off(dun.lua, p) and not overlaps(dun.lua, dun.home)


def test_it_says_the_dungeon_the_floor_and_one_thing_to_do(dun):
    p = dun.p
    assert p.title.text == "Deadmines" and p.title.font[2] == 31
    assert not p.floorName.IsShown(p.floorName), "the floor has the dungeon's own name"
    assert p.step.text == "Follow the route from the entrance."
    for encounter in (2741, 2742, 2743):
        kill(dun, encounter)
    dun.G.WowStub.RunTimers()
    dun.UI.Refresh()
    assert p.map.floor == 292 and p.floorName.text == "Ironclad Cove"
    assert p.step.text == "Go: on to Ironclad Cove"


def test_the_buttons_open_the_guide_and_help_the_lost(dun):
    p = dun.p
    assert (p.main.label.text, p.more.label.text) == ("Full guide", "I'm lost")
    p.main.Click(p.main)
    assert dun.UI.Current() == ("dungeon", "deadmines")
    p.more.Click(p.more)
    assert dun.G.ForeverCompendiumDungeonGuide.recovery is not None


def test_a_dungeon_comes_before_a_pinned_recipe(dun):
    dun.ns.DB().pinnedRecipe = 2387
    dun.ns.State.Refresh()
    dun.UI.Refresh()
    assert dun.p.IsVisible(dun.p) and not dun.home.plan.IsShown(dun.home.plan)


def test_a_dungeon_without_floor_maps_has_the_painting_of_the_gate(dun):
    dun.ns.Data.dungeons.deadmines.floors = dun.lua.table()
    dun.UI.Refresh()
    p = dun.home.localGuide
    assert p.IsVisible(p) and not dun.p.IsShown(dun.p)
    assert p.title.text == "Deadmines" and p.scene.picture.texture.endswith("gate.tga")


# The sections below it --------------------------------------------------------------------------------------------

def test_the_sections_below_are_folded_to_one_row_each(dun):
    for entry in (("item", 2589), ("recipe", 2963), ("npc", 1)):
        dun.ns.Nav.ToggleFavourite(*entry)
    dun.UI.Refresh()
    h = dun.home
    cards = shown(h.cards)
    assert len(cards) == 2 and all(c.GetHeight(c) == 48 and not c.step.IsShown(c.step) for c in cards)
    column = h.favourites.column
    assert column.GetHeight(column) == pytest.approx(48)
    tiles = shown(h.favourites.tiles)
    assert [t.GetWidth(t) for t in tiles] == [37] * 3 and not tiles[0].name.IsShown(tiles[0].name)
    assert not h.favourites.more.IsShown(h.favourites.more) and not h.hint.IsShown(h.hint)
    assert h.recents.empty.text == "Nothing yet." or shown(h.recents.tiles)


def test_a_folded_tile_says_its_name_when_pointed_at(dun):
    dun.ns.Nav.ToggleFavourite("recipe", 2963)
    dun.UI.Refresh()
    t = shown(dun.home.favourites.tiles)[0]
    t.scripts.OnEnter(t)
    assert "Bolt of Linen Cloth" in dun.G.GameTooltip.lines[1]
    t.scripts.OnLeave(t)


def test_the_handle_shows_the_sections_and_is_remembered(dun):
    p, h = dun.p, dun.home
    big = p.GetHeight(p)
    handle = p.handle
    assert handle.label.text == "Show the sections below"
    assert handle.shape.fill.color[4] == 1, "the edge of the card does not show through it"
    assert abs((handle.GetTop(handle) + handle.GetBottom(handle)) / 2 - p.GetBottom(p)) < 1, "on the lower edge"
    handle.Click(handle)
    assert handle.label.text == "Bigger map" and dun.ns.DB().bigMap is False
    assert p.GetHeight(p) < big - 100
    cards = shown(h.cards)
    assert cards[0].GetHeight(cards[0]) == 80 and cards[0].step.IsShown(cards[0].step)
    assert not cut_off(dun.lua, h) and not overlaps(dun.lua, h)
    handle.Click(handle)
    assert p.GetHeight(p) == big and dun.ns.DB().bigMap is True


def test_leaving_the_dungeon_brings_the_page_back(dun):
    dun.G.UIStub.instance = None
    dun.G.WowStub.Fire("PLAYER_ENTERING_WORLD")
    dun.ns.State.Refresh()
    dun.UI.Refresh()
    h = dun.home
    assert not dun.p.IsShown(dun.p) and h.localGuide.IsVisible(h.localGuide)
    assert all(c.GetHeight(c) == 80 for c in shown(h.cards)) and not h.favourites.folded


# The map ----------------------------------------------------------------------------------------------------------------

def test_the_map_shows_the_part_with_the_route_and_keeps_its_shape(dun):
    m = dun.p.map
    sheet = m.sheet
    assert sheet.GetHeight(sheet) / sheet.GetWidth(sheet) == pytest.approx(668 / 1002)
    for k in shown(m.markers):
        assert inside(k, m), k.label.text
    for line in shown(m.lines):
        for end in (line["from"], line.to):
            x, y = sheet.GetLeft(sheet) + end[3], sheet.GetTop(sheet) + end[4]
            assert m.GetLeft(m) - .5 <= x <= m.GetRight(m) + .5 and m.GetBottom(m) - .5 <= y <= m.GetTop(m) + .5


def test_everything_on_the_map_moves_with_the_part_that_is_shown(dun):
    m = dun.p.map
    sheet, layer = m.sheet, m.position
    k = m.markers[1]
    middle = (k.GetLeft(k) + k.GetRight(k)) / 2
    assert middle - sheet.GetLeft(sheet) == pytest.approx(k.step.x * sheet.GetWidth(sheet))
    assert (layer.GetLeft(layer), layer.GetTop(layer), layer.GetWidth(layer)) == pytest.approx(
        (sheet.GetLeft(sheet), sheet.GetTop(sheet), sheet.GetWidth(sheet))), "the game's own dot fits the picture"


def test_the_picture_from_above_comes_first_here(dun):
    mini = dun.lua.eval("{ { 77, 0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 1, 1, 0 } }")
    dun.ns.Data.dungeons.deadmines.floors[1].minimap = mini
    dun.UI.Refresh()
    m = dun.p.map
    assert [t.texture for t in shown(m.minis)] == [77] and not shown(m.tiles)
    guide = dun.G.ForeverCompendiumDungeonGuide.map
    dun.UI.DungeonGuide.Refresh()
    assert shown(guide.tiles) and not shown(guide.minis), "the small guide keeps the game's map"


def test_the_next_boss_is_gold_and_the_others_have_their_names_too(dun):
    m = dun.p.map
    said = names(m)
    assert said[1] == "Next: Rhahk'Zor" and len(said) >= 3
    gold = [round(v, 3) for v in list(dun.ns.Theme.color.huePlace.values())[:3]]
    first = m.markers[1]
    assert [round(v, 3) for v in list(first.shape.fill.color.values())[:3]] == gold
    assert [round(v, 3) for v in list(first.name.textColor.values())[:3]] == gold
    assert not overlaps(dun.lua, m)
    assert all(inside(k.plate, m) for k in shown(m.markers) if k.plate.IsVisible(k.plate))


def test_the_small_guide_has_no_names_on_its_map(dun):
    m = dun.G.ForeverCompendiumDungeonGuide.map
    assert not names(m)


def test_a_boss_picked_on_the_map_is_the_next_one(dun):
    k = dun.p.map.markers[3]
    k.Click(k)
    dun.UI.Refresh()
    assert dun.ns.Dungeon.View().target == 3 and names(dun.p.map)[3].startswith("Next: ")


def test_a_larger_window_makes_the_map_larger(dun):
    m = dun.p.map
    before = m.GetWidth(m), m.GetHeight(m)
    dun.UI.SetWindowSize(1500, 1000)
    assert m.GetWidth(m) > before[0] + 400 and m.GetHeight(m) > before[1] + 250
    assert all(inside(k, m) for k in shown(m.markers))


@pytest.mark.parametrize("theme_id", OTHERS)
def test_the_map_card_works_in_every_theme(dun, theme_id):
    dun.W.SetTheme(theme_id)
    dun.UI.Refresh()
    assert dun.p.map.IsVisible(dun.p.map) and not dun.p.sky.picture.IsShown(dun.p.sky.picture)
    assert not cut_off(dun.lua, dun.p) and not overlaps(dun.lua, dun.p)


def test_every_real_floor_fits(fc):
    if not (PACK / "ForeverCompendium_Data.toc").exists():
        pytest.skip("ForeverCompendium_Data is absent")
    fc.load_all()
    fc.lua.globals().UIStub.onLoadData = lambda: fc.load(
        *[f for f in fc.toc_files("ForeverCompendium_Data/ForeverCompendium_Data.toc") if f.endswith(".lua")])
    start(fc)
    fc.UI.Toggle()
    page, bad, floors, here = fc.UI.PageFrame("home"), [], 0, {}
    fc.game(Zone=lambda: fc.lua.table(inInstance=True, instanceName="A dungeon"))
    fc.ns.Dungeon.Current = lambda: here["key"]
    fc.ns.Dungeon.View = lambda now=None: here["view"]
    for key, rec in list(fc.ns.Data.dungeons.items()):
        view = fc.ns.Dungeon.Preview(key)
        for floor in view.floors.values():
            floors += 1
            view.floor = floor.map
            here.update(key=key, view=view)
            fc.ns.State.Refresh()
            fc.UI.Refresh()
            m = page.dungeonCard.map
            bad += [(key, floor.name, "cut", c) for c in cut_off(fc.lua, page.dungeonCard)]
            bad += [(key, floor.name, "over", c) for c in overlaps(fc.lua, page.dungeonCard)]
            bad += [(key, floor.name, "outside", k.step.name) for k in shown(m.markers) if not inside(k, m)]
    assert floors > 50 and not bad, (len(bad), bad[:8])
