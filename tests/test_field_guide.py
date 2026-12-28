"""Exercise the small window and the shortcuts players see first."""
import pytest

from fc_tools import symbols


@pytest.fixture
def guide(fc):
    fc.load_all()
    fc.ui = fc.ns.UI
    fc.g = fc.lua.globals()
    fc.ui.EnsureData()
    fc.lua.execute("""
        local d = ...
        d.farms = {
            [2589] = {
                {kind="drop", npc=110, map=1420, n=2, points={.2,.5,.4,.2}, pct=40, sample=50},
                {kind="drop", npc=111, map=1420, n=1, points={.1,.4}, pct=20, sample=20},
                {kind="drop", npc=111, map=1421, n=1, points={.3,.6}, pct=20, sample=20},
            },
            [765] = {{kind="herb", node="Silverleaf", map=1420, n=1, points={.3,.4}, pct=100}},
        }
        d.npcs[110]={name="Farmer",min=7,max=8}
        d.npcs[111]={name="Scout",min=6,max=6}
    """, fc.ns.Data)
    fc.game(Level=lambda: 14, Zone=lambda: fc.lua.table(map=1420, name="Tirisfal Glades"),
            BagCount=lambda _: 0, TotalCount=lambda _: 0)
    fc.ns.State.Refresh()
    fc.ui.Toggle()
    fc.home = fc.ui.PageFrame("home")
    yield fc
    assert not list(fc.g.WowStub.printed.values())


def click(b):
    b.Click(b)


def type_text(box, text):
    box.SetText(box, text)
    box.GetScript(box, "OnTextChanged")(box, True)


def test_original_symbols_match_the_pack():
    expected = symbols.images()
    assert {p.stem for p in symbols.OUT.glob("*.tga")} == expected.keys()
    for name, data in expected.items():
        assert (symbols.OUT / (name + ".tga")).read_bytes() == data, name


def test_zone_material_links_and_nearby_filters(guide):
    fc, ui = guide, guide.ui
    ui.Open("farms")
    f = ui.PageFrame("farms")
    p = f.here
    assert p.title.text == "Tirisfal Glades"
    pieces = [r.pieces[i] for r in p.detail.rows.values() for i in range(1, r.count + 1)]
    assert pieces[0].label.text.startswith("2 materials here")  # 3 sites, 2 different materials
    click(next(b for b in pieces if b.page == "item" and b.id == 2589))
    assert ui.Current() == ("item", 2589)
    ui.Back()
    click(p.guide)
    assert ui.Current() == ("zone", 1420)
    ui.Back()
    assert p.only.label.text == "Only this zone"
    click(p.only)
    assert p.only.label.text == "Every zone"
    assert f.filters.here.selected and f.filters.mine.selected and len(f.list["items"]) == 2, "no Herbalism"
    click(f.filters.mine)
    assert len(f.list["items"]) == 3
    assert f.types[6].GetRight(f.types[6]) < f.filterBox.GetLeft(f.filterBox)
    assert f.tabs[5].GetRight(f.tabs[5]) < f.reset.GetLeft(f.reset)
    click(f.types[3])
    assert f.types[3].selected and not f.types[1].selected
    assert [r.item for r in f.list["items"].values()] == [765]
    fc.g.WowStub.HoldTimers()
    type_text(f.filterBox, "silver")
    click(f.reset)
    fc.g.WowStub.RunTimers()
    assert f.types[1].selected and not f.filters.here.selected
    assert not f.reset.IsShown(f.reset) and len(f.list["items"]) == 4


def test_unknown_map_can_still_browse_and_does_not_filter_to_nowhere(guide):
    fc = guide
    fc.game(Zone=lambda: fc.lua.table(map=999999))
    fc.ns.State.Refresh()
    fc.ui.Open("farms")
    here = fc.ui.PageFrame("farms").here
    assert not here.IsShown(here)
    assert len(fc.ui.PageFrame("farms").list["items"]) == 3, "all but the herb, without Herbalism"


def test_pin_takes_priority_and_links_to_exact_material(guide):
    fc, h = guide, guide.home
    fc.ns.DB().pinnedRecipe = 2963
    fc.ns.State.Refresh()
    assert not h.lead.IsShown(h.lead)
    assert h.plan.action.label.text == "Find farms"
    click(h.plan.action)
    f = fc.ui.PageFrame("farms")
    assert f.opt.exact == 2589 and len(f.list["items"]) == 3
    click(f.filterBox.clear)
    assert not f.opt.exact and len(f.list["items"]) == 3
    fc.ui.Back()
    fc.ns.DB().pinnedRecipe = None
    fc.ns.State.Refresh()
    assert h.lead.IsVisible(h.lead)


def test_dungeon_opens_its_map_from_home(fc):
    fc.load_all()
    g = fc.lua.globals()
    g.UIStub.instance = 36
    g.WowStub.Fire("PLAYER_ENTERING_WORLD")
    fc.ns.UI.Toggle()
    p = fc.ns.UI.PageFrame("home").dungeonCard
    assert p.title.text == "Deadmines" and p.more.label.text == "I'm lost"
    click(p.main)
    assert fc.ns.UI.Current() == ("dungeon", "deadmines")
    assert not list(g.WowStub.printed.values())


def test_three_cards_keep_their_names_whole_and_their_progress(guide):
    fc = guide
    fc.game(Professions=lambda: fc.lua.table(*[
        fc.lua.table(skillLine=i, skill=125, max=150, name=name)
        for i, name in [(164, "Blacksmithing"), (197, "Tailoring"), (182, "Herbalism")]]))
    fc.ns.State.Refresh()
    h = fc.home
    assert h.count == 3
    for card in h.cards.values():
        assert not card.label.IsTruncated(card.label)
        assert card.bar.fraction == pytest.approx(125 / 150)
    fc.ui.frame.SetSize(fc.ui.frame, 1260, 780)
    fc.ui.Refresh()
    assert h.cards[1].label.text == "Blacksmithing" and h.cards[1].number.text == "125 of 150"
    assert not any(c.label.IsTruncated(c.label) for c in h.cards.values())


def test_search_category_precedes_limit_and_survives_refresh(guide):
    fc, ui = guide, guide.ui
    fc.lua.execute("""
        local d = ...
        for i=1,105 do d.items[900000+i]={name="Dead branch "..i} end
    """, fc.ns.Data)
    ui.Search("dead")
    s = ui.PageFrame("search")
    assert s.count.text == "100+" and len(s.list["items"]) == 100
    click(s.filters.dungeon)
    ui.Refresh()
    assert s.filters.dungeon.selected and s.count.text == "1"
    assert s.filters.dungeon.GetRight(s.filters.dungeon) < s.count.GetLeft(s.count)
    click(s.list.rows[1])
    assert ui.Current() == ("dungeon", "deadmines")
    ui.Back()
    assert s.filter == "dungeon"
    ui.Search("linen")
    assert s.filter == "all"
    click(s.filters.dungeon)
    assert s.list.empty.IsVisible(s.list.empty) and "Try All" in s.list.empty.text


def test_clear_and_navigation_discard_pending_search(guide):
    ui, stub = guide.ui, guide.g.WowStub
    ui.Search("linen")
    stub.HoldTimers()
    type_text(ui.searchBox, "dead")
    click(ui.searchBox.clear)
    stub.RunTimers()
    assert ui.Current() == "home" and not ui.searchBox.clear.IsShown(ui.searchBox.clear)
    stub.HoldTimers()
    type_text(ui.searchBox, "dead")
    ui.Open("recipe", 2963)
    stub.RunTimers()
    assert ui.Current() == ("recipe", 2963)
    assert [b.page for b in ui.navButtons.values() if b.selected] == ["crafting"]


def test_hover_after_assigning_a_map_destination(guide):
    b = guide.ns.Widgets.MapButton(guide.home)
    b.SetPlace(b, 1420, .3, .5, "Brill")
    for event in ("OnEnter", "OnLeave"):
        b.GetScript(b, event)(b)
    assert b.label.text == "Show on map" and b.placeLabel == "Brill"
