"""The Suggested page in the Night Sky look (design/mockups/suggested), with the true letter widths."""
import pytest

from conftest import ROOT
from letters import cut_off, overlaps, use_real_widths
from test_night_window import NIGHT, OTHERS, colour, enter, leave, theme, win  # noqa: F401  (a fixture)

PACK = ROOT / "ForeverCompendium_Data"
SIZES = [(960, 680), (1200, 760), (1700, 1000)]


@pytest.fixture
def home(win):  # noqa: F811
    win.lua.execute("""
        local d = ...
        d.maps[1420] = d.maps[1420] or { name = "Tirisfal Glades" }
        d.farms = { [2589] = { { kind = "drop", npc = 110, map = 1420, n = 2, points = { .2, .5 }, pct = 40, sample = 50 } },
            [765] = { { kind = "herb", node = "Silverleaf", map = 1420, n = 1, points = { .3, .4 }, pct = 100 } } }
        d.npcs[110] = { name = "Farmer", min = 7, max = 8 }""", win.ns.Data)
    show(win)
    return win


def show(win):  # noqa: F811
    win.ns.State.Refresh()
    win.UI.Open("home")
    win.home = win.UI.PageFrame("home")
    return win.home


def pin(win, spell=2387, crafts=1, bags=None):  # noqa: F811
    win.ns.DB().pinnedRecipe, win.ns.DB().pinnedCrafts = spell, crafts
    win.bags.clear()
    win.bags.update(bags or {})
    return show(win).plan


def inside(inner, outer):
    return (inner.GetLeft(inner) >= outer.GetLeft(outer) - .01 and inner.GetRight(inner) <= outer.GetRight(outer) + .01
            and inner.GetTop(inner) <= outer.GetTop(outer) + .01
            and inner.GetBottom(inner) >= outer.GetBottom(outer) - .01)


def clean(win):  # noqa: F811
    page = win.UI.PageFrame("home")
    assert not cut_off(win.lua, page), cut_off(win.lua, page)
    assert not overlaps(win.lua, page), overlaps(win.lua, page)


def words(widget):
    return "".join(p.label.text for r in widget.rows.values() if r.IsShown(r)
                   for i, p in r.pieces.items() if i <= r.count)


# The card at the top, in a zone ------------------------------------------------------------------------------

def test_the_top_card_is_the_bright_sky_with_an_edge_that_always_runs(home):
    p = home.home.lead
    assert p.IsVisible(p) and p.GetHeight(p) == 160
    assert p.sky.picture.texture == NIGHT + "sky-lit.tga"
    assert p.trim.always and p.trim.frame.IsVisible(p.trim.frame)


def left_off(win, page, id):  # noqa: F811
    win.UI.Open(page, id)
    return show(win).lead


def names(p):
    return [(e.page, e.id) for e in p.related.entries.values() if e.IsShown(e)]


def test_it_shows_what_you_had_open_last(home):
    p = left_off(home, "recipe", 2387)
    assert p.caption.text == "Where you left off" and p.caption.IsVisible(p.caption)
    assert p.title.text == "Linen Cloak" and p.title.font[2] == 36
    assert words(p.detail).startswith("Recipe  \u00b7  Tailoring")
    clean(home)
    p.main.Click(p.main)
    assert home.UI.Current() == ("recipe", 2387)
    p = left_off(home, "zone", 1420)
    assert p.title.text == "Tirisfal Glades"


def test_a_recipe_has_what_it_makes_and_takes_beside_it(home):
    p = left_off(home, "recipe", 2387)
    assert names(p)[:3] == [("item", 2570), ("item", 2996), ("item", 2320)]
    assert ("profession", 197) in names(p) and ("recipe", 2387) not in names(p)
    e = p.related.entries[2]
    e.text.rows[1].pieces[1].Click(e.text.rows[1].pieces[1])
    assert home.UI.Current() == ("item", 2996)


def test_the_related_things_of_every_kind_of_page(home):
    related = lambda page, id: [(e.page, e.id) for e in home.ns.Related.For(page, id, home.ns.State.Get()).values()]  # noqa: E731
    assert related("item", 2996) and {k for k, _ in related("item", 2996)} >= {"recipe"}
    zone = related("zone", 1420)
    assert ("item", 2589) in zone and ("item", 765) in zone
    assert any(k == "recipe" for k, _ in related("profession", 197))
    for page, id in (("recipe", 2387), ("item", 2996), ("zone", 1420), ("profession", 197)):
        found = related(page, id)
        assert len(found) == len(set(found)) <= 8 and (page, id) not in found
    assert related("item", 99999999) == [] and related("nowhere", 1) == []


def test_find_farms_is_there_for_a_material_that_can_be_farmed(home):
    p = left_off(home, "item", 2589)
    assert p.more.label.text == "Find farms" and p.more.IsVisible(p.more)
    p.more.Click(p.more)
    assert home.UI.Current() == ("farms", 2589)
    p = left_off(home, "recipe", 2387)
    assert not p.more.IsShown(p.more)


def test_a_page_the_data_no_longer_knows_is_passed_over(home):
    left_off(home, "recipe", 2387)
    home.lua.execute("local ns = ...; table.insert(ns.DB().recents, 1, { page = 'item', id = 99999999 })", home.ns)
    assert show(home).lead.title.text == "Linen Cloak"


def test_the_painting_stands_above_its_card_but_inside_the_window(home):
    p = home.home.lead
    pic = p.scene.picture
    assert (pic.GetWidth(pic), pic.GetHeight(pic)) == (384, 192)
    assert pic.GetTop(pic) == p.GetTop(p) + 37 and pic.GetRight(pic) == p.GetRight(p)
    assert pic.GetTop(pic) < home.UI.titleBar.GetBottom(home.UI.titleBar)
    assert p.title.GetRight(p.title) <= pic.GetLeft(pic)
    assert p.scene.GetFrameLevel(p.scene) > p.trim.frame.GetFrameLevel(p.trim.frame), "in front of the running edge"


def test_the_painting_pointed_at_has_a_light_behind_it_that_fades_through_the_colours(home):
    scene = home.home.lead.scene
    assert not scene.light.IsShown(scene.light)
    home.G.UIStub.mouseOver = scene
    enter(scene)
    seen = []
    for _ in range(60):
        home.G.UIStub.Tick(.05, 1)
        seen.append(list(scene.light.color.values()))
    assert scene.light.IsVisible(scene.light) and scene.light.texture == NIGHT + "glow-valley.tga"
    steps = [max(abs(a[i] - b[i]) for i in range(3)) for a, b in zip(seen, seen[1:])]
    assert 0 < max(steps) < .2, "it fades, it never flashes"
    home.G.UIStub.mouseOver = None
    leave(scene)
    home.G.UIStub.Tick(.05, 10)
    assert not scene.light.IsShown(scene.light)


def test_without_painted_artwork_the_outline_stays_inside_the_card(home):
    home.ns.DB().paintedArt = False
    home.W.Repaint()
    p = home.home.lead
    assert not p.scene.picture.illustrated and inside(p.scene.picture, p)


def test_before_anything_was_opened_it_says_what_will_be_here(home):
    p = show(home).lead
    assert p.title.text == "Welcome" and not p.caption.IsShown(p.caption)
    assert (p.main.label.text, p.more.label.text) == ("Browse recipes", "Leveling")
    clean(home)


# A pinned recipe -------------------------------------------------------------------------------------------------

def test_a_pinned_recipe_stands_under_what_you_had_open(home):
    left_off(home, "zone", 1420)
    p, lead = pin(home), home.home.lead
    assert p.IsVisible(p) and lead.IsVisible(lead) and lead.title.text == "Tirisfal Glades"
    assert lead.GetBottom(lead) >= p.GetTop(p) + 8.9 and lead.GetHeight(lead) < 130, "small, for both to fit"
    assert not lead.scene.IsShown(lead.scene)
    clean(home)
    left_off(home, "recipe", 2387)
    assert p.IsVisible(p) and not lead.IsShown(lead), "the pinned one itself is not there twice"


def test_a_pinned_recipe_is_alone_when_nothing_else_was_open(home):
    p = pin(home, crafts=4, bags={2996: 4})
    assert p.IsVisible(p) and not home.home.lead.IsShown(home.home.lead)
    assert p.title.text == "Linen Cloak" and p.title.font[2] == 28
    assert p.caption.text == "Pinned: making 4" and p.summary.text == "1 of 2 materials ready"
    shown = sorted((s for s in p.stars.values() if s.IsVisible(s)), key=lambda s: s.GetLeft(s))
    assert [s.texture.rsplit("\\", 1)[1] for s in shown] == ["star.tga", "star-hollow.tga"]
    assert p.need.label.text == "Need 4 more" and p.need.IsVisible(p.need)
    assert p.item.itemID == 2320 and colour(p.item.name.textColor) == theme(home, "missName")
    clean(home)


def test_the_next_thing_to_get_says_who_where_and_for_how_much(home):
    p = pin(home, crafts=4, bags={2996: 4})
    lines = [e for e in p.where.entries.values() if e.IsVisible(e)]
    assert [e.icon.picture.texture.rsplit("\\", 1)[1] for e in lines] == ["npc.tga", "zone.tga", "gold.tga"]
    assert words(lines[2].text) == "40c total"
    assert p.action.label.text == "Show on map" and p.action.picture.IsVisible(p.action.picture)
    assert inside(p.action, p.box) and inside(p.box, p)


def test_everything_ready_has_full_stars_and_no_need_tag(home):
    p = pin(home, bags={2996: 1, 2320: 1})
    assert p.ready.text == "All materials are in your bags" and p.ready.IsVisible(p.ready)
    assert not p.need.IsShown(p.need) and not p.item.IsShown(p.item)
    assert all(s.texture.endswith("star.tga") for s in p.stars.values() if s.IsVisible(s))
    clean(home)


def test_more_than_eight_materials_are_a_bar_and_a_count(home):
    mats = [v for i in range(9) for v in (2996 + i * 100, 1)]
    home.ns.Recipes.Get(2387).mats = home.lua.table(*mats)
    p = pin(home)
    assert not any(s.IsShown(s) for s in p.stars.values())
    assert p.progress.IsVisible(p.progress) and p.summary.text == "0 of 9 materials ready"


# The professions ------------------------------------------------------------------------------------------------------

def test_a_profession_card_says_the_skill_and_what_to_do_next(home):
    c = home.home.cards[1]
    assert c.GetHeight(c) == 80 and c.icon.GetWidth(c.icon) == 56
    assert c.label.text == "Tailoring" and c.number.text == "62 of 150"
    assert c.bar.fraction == pytest.approx(62 / 150)
    assert c.step.text == home.ns.Suggest.NextStep(197, home.ns.State.Get()) != ""
    clean(home)


@pytest.mark.parametrize("step, says", [
    ({"kind": "craft", "spell": 2963, "crafts": 11}, "Make 11 Bolt of Linen Cloth"),
    ({"kind": "craft", "spell": 2963, "crafts": 11, "unknown": True}, "Learn Bolt of Linen Cloth"),
    ({"kind": "learn", "spell": 2963, "at": 60}, "Learn Bolt of Linen Cloth"),
    ({"kind": "learn", "at": 60}, "No better recipe yet"),
    ({"kind": "rank", "name": "Expert Tailoring", "at": 150}, "Learn Expert Tailoring"),
    (None, "Nothing left to level"),
])
def test_the_next_step_in_words(home, step, says):
    t = home.lua.table
    home.ns.ProfessionView.Steps = lambda skill, state: t(home.lua.table_from(step)) if step else t()
    assert home.ns.Suggest.NextStep(197, home.ns.State.Get()) == says


def test_a_gathering_profession_says_where(home):
    home.ns.ProfessionView.Steps = lambda skill, state: None
    assert home.ns.Suggest.NextStep(182, home.ns.State.Get()) == "See where to gather"


@pytest.mark.parametrize("names", [
    [(197, "Tailoring"), (333, "Enchanting"), (185, "Cooking")],
    [(165, "Leatherworking"), (164, "Blacksmithing"), (202, "Engineering")]])
def test_three_professions_are_three_narrower_cards_in_one_row(home, names):
    home.skills = [(line, name, 125, 150) for line, name in names]
    h = show(home)
    cards = [c for c in h.cards.values() if c.IsVisible(c)]
    assert len(cards) == 3 and len({round(c.GetTop(c)) for c in cards}) == 1
    assert all(inside(part, c) for c in cards for part in (c.label, c.number, c.step, c.bar, c.icon))
    clean(home)


# Favourites and Recent ---------------------------------------------------------------------------------------------------

ENTRIES = [("item", 2589), ("recipe", 2963), ("zone", 1429), ("npc", 110), ("profession", 333), ("item", 2996), ("recipe", 2387)]


def fill(home, entries=ENTRIES):
    for page, i in entries:
        home.ns.Nav.ToggleFavourite(page, i)
    return show(home).favourites


def test_the_lists_are_tiles_three_across_and_two_down(home):
    grid = fill(home)
    tiles = [t for t in grid.tiles.values() if t.IsVisible(t)]
    assert len(tiles) == 6 and len({round(t.GetLeft(t)) for t in tiles}) == 3 and len({round(t.GetTop(t)) for t in tiles}) == 2
    assert all(inside(t, grid.column) for t in tiles)
    assert grid.more.label.text == "View all" and grid.more.IsVisible(grid.more)
    assert grid.column.sky.picture.texture == NIGHT + "sky-dim.tga"
    clean(home)


def test_a_larger_window_shows_more_tiles(home):
    extra = [("item", i) for i in (2320, 2321, 765, 10)]
    fill(home, ENTRIES + extra)
    home.UI.SetWindowSize(1700, 1000)
    tiles = [t for t in home.home.favourites.tiles.values() if t.IsVisible(t)]
    assert len(tiles) > 6
    clean(home)


def test_a_tile_has_a_picture_a_name_and_a_kind(home):
    grid = fill(home)
    got = {(t.name.text, t.kind_.text) for t in grid.tiles.values() if t.IsVisible(t)}
    assert ("Linen Cloth", "Item") in got and ("Bolt of Linen Cloth", "Recipe") in got and ("Farmer", "Creature") in got
    by = {(t.page, t.id): t for t in grid.tiles.values()}
    assert by["item", 2589].icon.itemID == 2589 and by["recipe", 2963].icon.itemID == 2996, "a recipe shows what it makes"
    assert by["npc", 110].icon.picture.texture.endswith("npc.tga")
    assert by["profession", 333].icon.picture.texture.endswith("enchanting.tga")


def test_a_tile_opens_its_page_and_answers_to_the_mouse(home):
    grid = fill(home)
    t = next(t for t in grid.tiles.values() if t.page == "zone")
    home.G.UIStub.mouseOver = t
    enter(t)
    assert t.trim.frame.IsVisible(t.trim.frame) and t.icon.on and t.trim.thickness == 2.25
    leave(t)
    t.Click(t)
    assert home.UI.Current() == ("zone", 1429)


def test_a_tile_right_clicked_gives_the_wowhead_address(home):
    grid = fill(home)
    t = next(t for t in grid.tiles.values() if t.page == "item")
    t.scripts.OnClick(t, "RightButton")
    assert "item=2589" in home.UI.linkBox.edit.GetText(home.UI.linkBox.edit)


def test_nothing_saved_keeps_a_sentence_and_a_way_on(home):
    home.lua.execute("local ns = ...; ns.DB().recents = {}", home.ns)
    h = show(home)
    f, r = h.favourites, h.recents
    assert f.empty.text == "Nothing saved yet. Use the Favourite button on any page to keep it here."
    assert r.empty.text == "Pages you open will be listed here."
    assert (f.explore.label.text, r.explore.label.text) == ("Browse recipes", "Find a farm")
    assert not f.more.IsShown(f.more) and inside(f.empty, f.column) and inside(f.explore, f.column)
    clean(home)
    f.explore.Click(f.explore)
    assert home.UI.Current() == ("crafting", None) or home.UI.Current() == "crafting"


# The page as a whole ---------------------------------------------------------------------------------------------------------

def test_the_hint_is_there_only_with_nothing_pinned(home):
    h = home.home
    assert h.hint.IsVisible(h.hint)
    pin(home)
    assert not h.hint.IsShown(h.hint)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("pinned", [False, True])
def test_the_sections_follow_each_other_without_touching(home, size, pinned):
    fill(home)
    if pinned:
        pin(home)
    home.UI.SetWindowSize(*size)
    h = home.home
    order = [h.plan if pinned else h.lead, h.cards[1]] + ([] if pinned else [h.hint]) + [h.favourites.column]
    for a, b in zip(order, order[1:]):
        assert a.GetBottom(a) - b.GetTop(b) >= 8.9
    assert h.favourites.column.GetBottom(h.favourites.column) == pytest.approx(home.UI.content.GetBottom(home.UI.content))
    clean(home)


@pytest.mark.parametrize("theme_id", OTHERS)
def test_in_another_theme_the_page_has_its_colours_and_no_sky(home, theme_id):
    fill(home)
    home.W.SetTheme(theme_id)
    h = show(home)
    p = h.lead
    assert not p.sky.picture.IsShown(p.sky.picture) and not h.favourites.column.sky.picture.IsShown(h.favourites.column.sky.picture)
    assert colour(p.title.textColor) == theme(home, "text")
    clean(home)


def test_nothing_moves_while_the_window_is_closed(home):
    fill(home)
    home.UI.Toggle()
    assert home.W.Clock.Count() == 0


def test_drawing_the_page_again_makes_no_new_frames(home):
    fill(home)
    before = len(home.G.WowStub.frames)
    for level in (20, 21):
        home.level = level
        show(home)
        home.UI.Refresh()
    assert len(home.G.WowStub.frames) == before


@pytest.fixture
def real(fc):
    """The page with the whole data pack; real.at is the place."""
    if not (PACK / "ForeverCompendium_Data.toc").exists():
        pytest.skip("ForeverCompendium_Data is absent")
    fc.load_all()
    fc.lua.globals().UIStub.onLoadData = lambda: fc.load(
        *[f for f in fc.toc_files("ForeverCompendium_Data/ForeverCompendium_Data.toc") if f.endswith(".lua")])
    use_real_widths(fc.lua)
    t, fc.at = fc.lua.table, {"map": 1420, "name": "Tirisfal Glades"}
    fc.game(Level=lambda: 60, Zone=lambda: fc.lua.table_from(fc.at), KnowsSpell=lambda s: True, BagCount=lambda i: 0,
            TotalCount=lambda i: 0, AltCount=lambda i: 0,
            Professions=lambda: t(t(skillLine=197, name="Tailoring", skill=62, max=150)))
    fc.lua.globals().WowStub.Fire("PLAYER_LOGIN")
    fc.ns.UI.Toggle()
    fc.page = fc.ns.UI.PageFrame("home")
    return fc


def faults(fc, what, card):
    return [(what, c) for c in cut_off(fc.lua, card)] + [(what, c) for c in overlaps(fc.lua, card)]


def test_every_real_zone_fits(real):
    seen, bad = 0, []
    real.ns.UI.Open("farms")
    farms = real.ns.UI.PageFrame("farms")
    for m, rec in list(real.ns.Data.maps.items()):
        nearby = real.ns.Farms.Nearby(m)
        if not nearby or nearby.count == 0:
            continue
        real.at.update(map=m, name=rec.name)
        real.ns.State.Refresh()
        farms.Arrange(farms)
        assert farms.here.IsVisible(farms.here) and farms.here.title.text == rec.name
        seen += 1
        bad += faults(real, rec.name, farms.here)
    assert seen > 25 and not bad, bad[:5]


KINDS = {"recipe": "recipes", "item": "items", "npc": "npcs", "zone": "maps", "dungeon": "dungeons", "profession": "professions"}


@pytest.mark.parametrize("page", KINDS)
def test_every_kind_of_page_fits_where_you_left_off(real, page):
    bad, ids = [], list(real.ns.Data[KINDS[page]].keys())
    ids.sort(key=str)
    for n, id in enumerate(ids[::max(1, len(ids) // 40)]):
        real.ns.DB().recents = real.lua.table(real.lua.table(page=page, id=id))
        real.ns.DB().pinnedRecipe = 2963 if n % 2 else None
        real.ns.UI.Refresh()
        assert real.page.lead.IsVisible(real.page.lead) or id == 2963, id
        bad += faults(real, (page, id), real.page.lead)
    assert not bad, bad[:5]


@pytest.mark.parametrize("part", range(4))
def test_real_recipes_fit_when_pinned(real, part):
    bad = []
    for spell in sorted(real.ns.Data.recipes.keys())[7 * part::28]:
        real.ns.DB().pinnedRecipe, real.ns.DB().pinnedCrafts = spell, 20
        real.ns.UI.Refresh()
        bad += faults(real, spell, real.page.plan)
    assert not bad, (len(bad), bad[:6])
