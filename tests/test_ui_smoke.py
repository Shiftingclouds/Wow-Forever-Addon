"""Drives the real UI code through tests/lua/uistub.lua.

The stub proves the addon's own logic runs without a Lua error and shows the
outcome where the stub can show it. It cannot prove a game function or widget
method is used the way the game expects; that is the owner's in-game check."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MISSING = ("The data addon (ForeverCompendium_Data) is not installed or is turned off. "
           "Enable it in the AddOns list and reload.")

TEST_PAGE = """
local ns = ...
TestShown = {}
ns.UI.RegisterPage("test", {
    title = function(id) return "Test " .. tostring(id) end,
    build = function(parent) return CreateFrame("Frame", nil, parent) end,
    show = function(frame, id) TestShown[#TestShown + 1] = id end,
    wowhead = function(id) return ns.UI.WowheadURL("spell", id) end,
})
"""


@pytest.fixture
def ui(fc):
    fc.load_all()
    yield fc
    assert list(fc.lua.globals().WowStub.printed.values()) == []


@pytest.fixture
def page(ui):
    ui.lua.execute(TEST_PAGE, ui.ns)
    return ui


def g(fc):
    return fc.lua.globals()


def shown_ids(fc):
    return list(g(fc).TestShown.values())


def current(fc):
    cur = fc.ns.UI.Current()
    return cur if isinstance(cur, tuple) else (cur,)


def test_toggle_opens_and_closes(ui):
    ui.ns.UI.Toggle()
    assert ui.ns.UI.frame.IsShown(ui.ns.UI.frame) is True
    ui.ns.UI.Toggle()
    assert ui.ns.UI.frame.IsShown(ui.ns.UI.frame) is False


def test_first_open_loads_data_and_shows_home(ui):
    assert ui.ns.Data is None
    ui.lua.execute("""
        local ns = ...
        local refresh = ns.State.Refresh
        RefreshSawData = nil
        ns.State.Refresh = function() RefreshSawData = ns.Data ~= nil; return refresh() end
    """, ui.ns)
    ui.ns.UI.Toggle()
    assert g(ui).RefreshSawData is True
    assert ui.ns.Data is not None
    assert ui.lua.execute("local ns = ...; return ns.Data == FCData", ui.ns) is True
    assert current(ui) == ("home",)
    assert ui.ns.UI.message.IsShown(ui.ns.UI.message) is False
    home = ui.ns.UI.PageFrame("home")
    assert home.IsShown(home) is True
    assert ui.ns.UI.footer.GetText(ui.ns.UI.footer) == ui.ns.Recipes.Footer()


def test_missing_data_addon_shows_only_the_sentence(fc):
    fc.load_all(data_addon=False)
    fc.ns.UI.Toggle()
    UI = fc.ns.UI
    assert fc.ns.Data is None
    assert UI.message.IsShown(UI.message) is True
    assert UI.message.GetText(UI.message) == MISSING
    for widget in (UI.nav, UI.searchBox, UI.starButton, UI.backButton, UI.wowheadButton):
        assert widget.IsShown(widget) is False
    assert UI.PageFrame("home") is None
    UI.Open("home")
    assert UI.message.GetText(UI.message) == MISSING
    assert list(g(fc).WowStub.printed.values()) == []


def test_open_registered_page_calls_show_and_sets_footer(page):
    UI = page.ns.UI
    UI.Open("test", 5)
    assert shown_ids(page) == [5]
    assert UI.title.GetText(UI.title) == "Test 5"
    assert UI.footer.GetText(UI.footer) == page.ns.Recipes.Footer()
    assert UI.wowheadButton.IsShown(UI.wowheadButton) is True
    assert UI.message.IsShown(UI.message) is False


def test_wowhead_button_shows_the_address(page):
    UI = page.ns.UI
    UI.Open("test", 2331)
    UI.wowheadButton.Click(UI.wowheadButton)
    box = UI.linkBox
    assert box.IsShown(box) is True
    assert box.edit.GetText(box.edit) == "https://www.wowhead.com/forever/spell=2331"


def test_unregistered_page_says_not_built_yet(ui):
    UI = ui.ns.UI
    UI.Open("crafting")
    assert UI.message.IsShown(UI.message) is True
    assert UI.message.GetText(UI.message) == "This page is not built yet."
    assert UI.wowheadButton.IsShown(UI.wowheadButton) is False
    assert UI.footer.GetText(UI.footer) == ui.ns.Recipes.Footer()


def test_back_returns_to_previous_page(page):
    UI = page.ns.UI
    UI.Open("test", 1)
    UI.Open("test", 2)
    UI.Back()
    assert current(page) == ("test", 1)
    assert shown_ids(page) == [1, 2, 1]
    UI.backButton.Click(UI.backButton)
    assert current(page) == ("home",)


def test_nav_buttons_open_their_pages(ui):
    UI = ui.ns.UI
    UI.Toggle()
    names = {}
    for b in UI.navButtons.values():
        names[b.label.GetText(b.label)] = b
    assert list(names) == ["Suggested", "Crafting", "Professions", "Favourites", "Recent"]
    names["Professions"].Click(names["Professions"])
    assert current(ui) == ("professions",)
    names["Recent"].Click(names["Recent"])
    assert current(ui) == ("recent",)
    names["Suggested"].Click(names["Suggested"])
    assert current(ui) == ("home",)


def test_typing_in_search_lists_results_at_most_once_per_interval(ui):
    UI, stub = ui.ns.UI, g(ui).WowStub
    UI.Toggle()
    ui.lua.execute("""
        local ns = ...
        local find = ns.Search.Find
        SearchCalls = 0
        ns.Search.Find = function(...) SearchCalls = SearchCalls + 1; return find(...) end
    """, ui.ns)
    box = UI.searchBox
    stub.HoldTimers()
    for text in ("li", "lin", "linen"):
        box.SetText(box, text)
        box.GetScript(box, "OnTextChanged")(box, True)
    stub.RunTimers()
    assert g(ui).SearchCalls == 1
    assert current(ui) == ("search", "linen")
    results = UI.PageFrame("search").list
    items = list(results["items"].values())
    assert len(items) > 0
    assert "Bolt of Linen Cloth" in [i.text for i in items]
    row = results.rows[1]
    assert "Linen" in row.label.GetText(row.label)


def test_search_result_row_opens_its_page(ui):
    UI = ui.ns.UI
    UI.Search("tailoring")
    row = UI.PageFrame("search").list.rows[1]
    row.Click(row)
    assert current(ui) == ("profession", 197)


def test_show_link_selects_the_address(ui):
    url = "https://www.wowhead.com/forever/item=2589"
    ui.ns.UI.ShowLink(url)
    box = ui.ns.UI.linkBox
    assert box.IsShown(box) is True
    assert box.edit.GetText(box.edit) == url
    assert box.edit.highlighted is True and box.edit.focused is True
    assert box.hint.GetText(box.hint) == "Press Ctrl+C, then Escape"
    box.edit.SetText(box.edit, "typed over")
    box.edit.GetScript(box.edit, "OnTextChanged")(box.edit, True)
    assert box.edit.GetText(box.edit) == url
    box.edit.GetScript(box.edit, "OnEscapePressed")(box.edit)
    assert box.IsShown(box) is False


def test_wowhead_urls(ui):
    W = ui.ns.UI.WowheadURL
    assert W("spell", 2331) == "https://www.wowhead.com/forever/spell=2331"
    assert W("item", 2589) == "https://www.wowhead.com/forever/item=2589"
    assert W("npc", 1) is None and W("item", None) is None


def test_star_button_toggles_favourite(page):
    UI, N = page.ns.UI, page.ns.Nav
    UI.Open("test", 5)
    star = UI.starButton
    assert star.IsShown(star) is True
    star.Click(star)
    assert N.IsFavourite("test", 5) is True
    star.Click(star)
    assert N.IsFavourite("test", 5) is False


def test_home_lists_favourites_and_recents(page):
    UI, N = page.ns.UI, page.ns.Nav
    UI.Open("test", 5)
    N.ToggleFavourite("test", 7)
    UI.Open("home")
    home = UI.PageFrame("home")
    assert [i.text for i in home.favourites["items"].values()] == ["Test 7"]
    assert [i.text for i in home.recents["items"].values()] == ["Test 5"]
    row = home.favourites.rows[1]
    row.Click(row)
    assert current(page) == ("test", 7)
    UI.Open("favourites")
    fav = UI.PageFrame("favourites")
    assert [i.text for i in fav.list["items"].values()] == ["Test 7"]


def test_slash_command_toggles_and_searches(ui):
    slash = g(ui).SlashCmdList.FOREVERCOMPENDIUM
    frame = lambda: ui.ns.UI.frame
    slash("")
    assert frame().IsShown(frame()) is True
    slash("")
    assert frame().IsShown(frame()) is False
    slash("linen")
    assert frame().IsShown(frame()) is True
    assert current(ui) == ("search", "linen")
    assert ui.ns.UI.searchBox.GetText(ui.ns.UI.searchBox) == "linen"


def test_minimap_button_and_compartment_toggle(ui):
    g(ui).WowStub.Fire("PLAYER_LOGIN")
    button = g(ui).ForeverCompendiumMinimapButton
    assert button is not None
    button.GetScript(button, "OnClick")(button, "LeftButton")
    assert ui.ns.UI.frame.IsShown(ui.ns.UI.frame) is True
    button.GetScript(button, "OnClick")(button, "LeftButton")
    assert ui.ns.UI.frame.IsShown(ui.ns.UI.frame) is False
    g(ui).ForeverCompendium_OnCompartmentClick()
    assert ui.ns.UI.frame.IsShown(ui.ns.UI.frame) is True


def test_minimap_drag_saves_angle(ui):
    G = g(ui)
    G.WowStub.Fire("PLAYER_LOGIN")
    button = G.ForeverCompendiumMinimapButton
    button.GetScript(button, "OnEnter")(button)
    assert G.GameTooltip.IsShown(G.GameTooltip) is True
    button.GetScript(button, "OnLeave")(button)
    G.UIStub.cursor = ui.lua.table_from([70, 140])  # straight above the stub minimap's centre
    button.GetScript(button, "OnDragStart")(button)
    button.GetScript(button, "OnUpdate")(button, 0.01)
    button.GetScript(button, "OnDragStop")(button)
    assert round(ui.ns.DB().minimapAngle) == 90
    assert button.GetScript(button, "OnUpdate") is None


def test_window_closes_with_escape_and_saves_position(ui):
    UI = ui.ns.UI
    UI.Toggle()
    assert "ForeverCompendiumFrame" in list(g(ui).UISpecialFrames.values())
    UI.titleBar.GetScript(UI.titleBar, "OnDragStart")(UI.titleBar)
    UI.frame.ClearAllPoints(UI.frame)
    UI.frame.SetPoint(UI.frame, "TOPLEFT", g(ui).UIParent, "BOTTOMLEFT", 100, 700)
    UI.titleBar.GetScript(UI.titleBar, "OnDragStop")(UI.titleBar)
    w = ui.ns.DB().window
    assert (w.x, w.y, w.scale) == (100, 700, 1)


def test_saved_position_off_screen_is_clamped(fc):
    fc.load_all()
    fc.lua.execute("ForeverCompendiumDB = { version = 1, favourites = {}, recents = {},"
                   " window = { x = 5000, y = -300, scale = 1 } }")
    fc.ns.UI.Toggle()
    point, rel, relPoint, x, y = fc.ns.UI.frame.GetPoint(fc.ns.UI.frame, 1)
    assert (point, relPoint) == ("TOPLEFT", "BOTTOMLEFT")
    assert x == 1920 - 880 and y == 580


def test_first_open_is_centred(ui):
    ui.ns.UI.Toggle()
    point, rel, relPoint, x, y = ui.ns.UI.frame.GetPoint(ui.ns.UI.frame, 1)
    assert (point, relPoint, x, y) == ("CENTER", "CENTER", 0, 0)


def test_clamp_position(ui):
    clamp = ui.ns.UI.ClampPosition
    assert clamp(100, 700, 880, 580, 1920, 1080) == (100, 700)
    assert clamp(-50, 2000, 880, 580, 1920, 1080) == (0, 1080)
    assert clamp(3000, 10, 880, 580, 1920, 1080) == (1040, 580)
    assert clamp(10, 10, 3000, 3000, 1920, 1080) == (0, 1080)


def test_key_binding(ui):
    xml = (ROOT / "ForeverCompendium" / "Bindings.xml").read_text(encoding="utf-8")
    m = re.search(r'<Binding name="FOREVERCOMPENDIUM_TOGGLE" header="FOREVERCOMPENDIUM"[^>]*>(.*?)</Binding>',
                  xml, re.S)
    assert m, xml
    assert g(ui).BINDING_HEADER_FOREVERCOMPENDIUM == "Forever Compendium"
    assert g(ui).BINDING_NAME_FOREVERCOMPENDIUM_TOGGLE == "Open or close the Compendium"
    ui.lua.execute(m.group(1))
    assert ui.ns.UI.frame.IsShown(ui.ns.UI.frame) is True


def test_icon_fills_in_when_item_arrives(ui):
    G = g(ui)
    icon = ui.ns.Widgets.Icon(G.UIParent, 2589)
    assert 2589 in list(G.UIStub.requested.values())
    assert icon.blank.IsShown(icon.blank) is True and icon.texture.IsShown(icon.texture) is False
    G.UIStub.icons[2589] = 132889
    G.WowStub.Fire("GET_ITEM_INFO_RECEIVED", 2589, True)
    assert icon.texture.texture == 132889
    assert icon.blank.IsShown(icon.blank) is False and icon.texture.IsShown(icon.texture) is True
    G.UIStub.icons[2320] = 1
    known = ui.ns.Widgets.Icon(G.UIParent, 2320)
    assert known.texture.texture == 1 and 2320 not in list(G.UIStub.requested.values())


def test_state_change_refreshes_open_page(page):
    UI = page.ns.UI
    UI.Open("test", 3)
    page.game(Level=lambda: 42)
    page.ns.State.Refresh()
    assert shown_ids(page) == [3, 3]
    UI.Toggle()
    page.game(Level=lambda: 43)
    page.ns.State.Refresh()
    assert shown_ids(page) == [3, 3]


def test_list_recycles_rows_and_scrolls(ui):
    lst = ui.lua.execute("""
        local ns = ...
        local list = ns.List.Links(UIParent)
        local items = {}
        for i = 1, 30 do items[i] = { text = "Item " .. i, page = "test", id = i } end
        list:SetItems(items)
        return list
    """, ui.ns)
    rows = list(lst.rows.values())
    assert len(rows) == 300 // ui.ns.Theme.rowHeight
    assert lst.thumb.IsShown(lst.thumb) is True
    lst.GetScript(lst, "OnMouseWheel")(lst, -1)
    assert rows[0].label.GetText(rows[0].label) == "Item 4"
    for _ in range(20):
        lst.GetScript(lst, "OnMouseWheel")(lst, -1)
    assert rows[-1].label.GetText(rows[-1].label) == "Item 30"
    lst.SetItems(lst, ui.lua.table())
    assert lst.thumb.IsShown(lst.thumb) is False
    assert all(r.IsShown(r) is False for r in rows)


def _text_width(fc, fs):
    return fs.GetUnboundedStringWidth(fs)


def test_button_is_at_least_as_wide_as_its_text(ui):
    W, S = ui.ns.Widgets, ui.ns.Theme.space
    for make in (W.Button, W.Chip):
        b = make(g(ui).UIParent, "Close", None)
        assert b.GetWidth(b) >= _text_width(ui, b.label) + 2 * S.s
        assert b.label.GetStringWidth(b.label) == _text_width(ui, b.label)


def test_button_grows_when_its_label_gets_longer(ui):
    W = ui.ns.Widgets
    b = W.Chip(g(ui).UIParent, "Favourite", None)
    before = b.GetWidth(b)
    b.SetLabel(b, "Favourited, with a much longer label")
    assert b.GetWidth(b) > before
    assert b.GetWidth(b) >= _text_width(ui, b.label) + 2 * ui.ns.Theme.space.s


def test_nav_entries_fit_their_labels(ui):
    UI, S = ui.ns.UI, ui.ns.Theme.space
    UI.Toggle()
    for b in UI.navButtons.values():
        assert b.GetWidth(b) >= _text_width(ui, b.label) + 2 * S.s


def test_stub_clips_text_anchored_to_both_edges(ui):
    G = g(ui)
    box = G.CreateFrame("Frame", None, G.UIParent)
    box.SetWidth(box, 20)
    fs = box.CreateFontString(box)
    fs.SetPoint(fs, "LEFT", box, "LEFT", 0, 0)
    fs.SetPoint(fs, "RIGHT", box, "RIGHT", 0, 0)
    fs.SetText(fs, "a long piece of text")
    assert fs.GetStringWidth(fs) == 20
    assert fs.GetUnboundedStringWidth(fs) > 20
