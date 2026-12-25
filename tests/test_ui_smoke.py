"""Drives the real UI code through tests/lua/uistub.lua.

The stub proves the addon's own logic runs without a Lua error and shows the
outcome where the stub can show it. It cannot prove a game function or widget
method is used the way the game expects; that is the owner's in-game check."""
import re
from pathlib import Path

import pytest

from letters import unfold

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
    UI.Open("nowhere")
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
    assert list(names) == ["Suggested", "Crafting", "Professions", "Dungeons", "Farms & gold",
                           "Favourites", "Recent", "Settings"]
    names["Farms & gold"].Click(names["Farms & gold"])
    assert current(ui) == ("farms",)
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


# The keyboard goes back to the game ------------------------------------------------------------

def test_opening_a_page_gives_the_keyboard_back(ui):
    """Otherwise the next walking key is typed into the box and the page opened is replaced."""
    UI = ui.ns.UI
    UI.Search("tailoring")
    box = UI.searchBox
    box.SetFocus(box)
    row = UI.PageFrame("search").list.rows[1]
    row.Click(row)
    assert current(ui) == ("profession", 197)
    assert not box.HasFocus(box)


def test_typing_keeps_the_keyboard(ui):
    UI = ui.ns.UI
    UI.Toggle()
    box = UI.searchBox
    box.SetFocus(box)
    for text in ("li", "linen", "l", ""):        # results open, then close again
        box.SetText(box, text)
        box.GetScript(box, "OnTextChanged")(box, True)
        assert box.HasFocus(box), text
    UI.Refresh()                                  # a bag change redraws the page
    assert box.HasFocus(box)


def test_buttons_give_the_keyboard_back_and_the_clear_button_keeps_it(ui):
    UI = ui.ns.UI
    UI.Open("crafting")
    f = UI.PageFrame("crafting")
    for box in (UI.searchBox, f.filterBox):
        box.SetFocus(box)
        chip = f.modeChips[4]
        chip.Click(chip)
        assert not box.HasFocus(box)
    box = UI.searchBox
    box.SetText(box, "linen")
    box.SetFocus(box)
    box.clear.Click(box.clear)
    assert box.GetText(box) == "" and box.HasFocus(box)


def test_closing_the_window_gives_the_keyboard_back(ui):
    UI = ui.ns.UI
    UI.Open("crafting")
    box = UI.PageFrame("crafting").filterBox
    box.SetFocus(box)
    UI.Toggle()
    assert not box.HasFocus(box)


def test_one_letter_and_enter_says_that_it_needs_two(ui):
    UI = ui.ns.UI
    UI.Toggle()
    g(ui).WowStub.HoldTimers()
    box = UI.searchBox
    box.SetText(box, "e")
    box.GetScript(box, "OnEnterPressed")(box)
    assert UI.wowheadHint.text == "Type at least two letters to search."
    assert current(ui) == ("home",)


def test_show_link_selects_the_address(ui):
    url = "https://www.wowhead.com/forever/item=2589"
    ui.ns.UI.ShowLink(url)
    box = ui.ns.UI.linkBox
    assert box.IsShown(box) is True
    assert box.edit.GetText(box.edit) == url
    assert box.edit.highlighted is True and box.edit.focused is True
    assert box.hint.GetText(box.hint) == "Press Ctrl+C, then paste it into your web browser."
    box.edit.SetText(box.edit, "typed over")
    box.edit.GetScript(box.edit, "OnTextChanged")(box.edit, True)
    assert box.edit.GetText(box.edit) == url
    box.edit.GetScript(box.edit, "OnEscapePressed")(box.edit)
    assert box.IsShown(box) is False


def test_wowhead_urls(ui):
    W = ui.ns.UI.WowheadURL
    assert W("spell", 2331) == "https://www.wowhead.com/forever/spell=2331"
    assert W("item", 2589) == "https://www.wowhead.com/forever/item=2589"
    assert W("npc", 1) == "https://www.wowhead.com/forever/npc=1"
    assert W("zone", 1429) is None and W("item", None) is None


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
        list:SetSize(300, 300)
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


def _raises(fc, code):
    ok = fc.lua.execute(f"return (pcall(function() {code} end))")
    return ok is False


def test_stub_gives_each_widget_type_its_own_methods(ui):
    ui.lua.execute("""
        StubFrame = CreateFrame("Frame", nil, UIParent)
        StubButton = CreateFrame("Button", nil, UIParent)
        StubTex = StubFrame:CreateTexture(nil, "ARTWORK")
        StubText = StubFrame:CreateFontString(nil, "OVERLAY")
        StubPlain = CreateFrame("Frame", nil, UIParent)
        StubBackdrop = CreateFrame("Frame", nil, UIParent, "BackdropTemplate")
    """)
    assert _raises(ui, "StubFrame:Click()")
    assert _raises(ui, "StubFrame:RegisterForClicks('LeftButtonUp')")
    assert _raises(ui, "StubFrame:SetText('x')")
    assert _raises(ui, "StubFrame:SetScript('OnClick', function() end)")
    assert not _raises(ui, "StubButton:SetScript('OnClick', function() end)")
    assert _raises(ui, "StubTex:SetText('x')")
    assert not _raises(ui, "StubTex:SetScript('OnShow', function() end)")
    assert _raises(ui, "StubTex:SetScript('OnClick', function() end)")
    assert _raises(ui, "StubText:SetTexture(1)")
    assert not _raises(ui, "StubText:EnableMouse(true); StubText:IsMouseOver(); StubText:GetEffectiveScale()")
    assert not _raises(ui, "StubText:SetScript('OnEnter', function() end); StubText:GetScript('OnEnter')")
    assert _raises(ui, "StubPlain:SetBackdrop({})")
    assert not _raises(ui, "StubBackdrop:SetBackdrop({})")
    assert _raises(ui, "GameTooltip:Click()")
    assert not _raises(ui, "GameTooltip:AddLine('x')")
    assert _raises(ui, "CreateFrame('NoSuchType')")


def test_stub_needs_a_font_before_text(ui):
    ui.lua.execute("""
        StubText = UIParent:CreateFontString(nil, "OVERLAY")
        StubEdit = CreateFrame("EditBox", nil, UIParent)
    """)
    assert _raises(ui, "StubText:SetText('x')")
    assert _raises(ui, "StubEdit:SetText('x')")
    ui.lua.execute("StubText:SetFont('Fonts\\\\FRIZQT__.TTF', 12, ''); StubText:SetText('x')")
    ui.lua.execute("StubEdit:SetFontObject({}); StubEdit:SetText('x')")
    assert ui.lua.eval("StubText:GetText()") == "x"


def test_stub_sizes_are_zero_until_set(ui):
    ui.lua.execute("""
        StubFrame = CreateFrame("Frame", nil, UIParent)
        StubFrame:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 10, -10)
        StubFilled = CreateFrame("Frame", nil, UIParent)
        StubFilled:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 10, -10)
        StubFilled:SetPoint("BOTTOMRIGHT", UIParent, "BOTTOMRIGHT", -10, 10)
    """)
    assert ui.lua.eval("StubFrame:GetWidth()") == 0 and ui.lua.eval("StubFrame:GetHeight()") == 0
    assert ui.lua.eval("StubFilled:GetWidth()") == 1900 and ui.lua.eval("StubFilled:GetHeight()") == 1060
    ui.lua.execute("StubFrame:SetSize(40, 30)")
    assert ui.lua.eval("StubFrame:GetWidth()") == 40 and ui.lua.eval("StubFrame:GetRight()") == 50


def test_stub_clips_text_anchored_to_both_edges(ui):
    G = g(ui)
    box = G.CreateFrame("Frame", None, G.UIParent)
    box.SetWidth(box, 20)
    fs = box.CreateFontString(box)
    fs.SetPoint(fs, "LEFT", box, "LEFT", 0, 0)
    fs.SetPoint(fs, "RIGHT", box, "RIGHT", 0, 0)
    fs.SetFont(fs, ui.ns.Theme.font.body, 12, "")
    fs.SetText(fs, "a long piece of text")
    assert fs.GetStringWidth(fs) == 20
    assert fs.GetUnboundedStringWidth(fs) > 20


# Carried from Task 10's review --------------------------------------------------

LONG_LIST = """
local ns, n = ...
local list = ns.List.Links(UIParent)
list:SetSize(300, 300)
local items = {}
for i = 1, n do items[i] = { text = "Item " .. i, page = "test", id = i } end
list:SetItems(items)
return list
"""


def _items(fc, n):
    return fc.lua.execute(
        "local n = ...; local t = {}; for i = 1, n do t[i] = { text = 'Item ' .. i } end; return t", n)


def test_list_keeps_its_scroll_offset_when_refilled(ui):
    lst = ui.lua.execute(LONG_LIST, ui.ns, 30)
    lst.Scroll(lst, 10)
    assert lst.offset == 10
    lst.SetItems(lst, _items(ui, 30))
    assert lst.offset == 10
    lst.SetItems(lst, _items(ui, 15))
    assert lst.offset == 15 - lst.Visible(lst)
    lst.ScrollToTop(lst)
    assert lst.offset == 0
    row = lst.rows[1]
    assert row.label.GetText(row.label) == "Item 1"
    lst.Scroll(lst, 2)
    lst.Hide(lst)
    lst.SetItems(lst, _items(ui, 30))
    assert lst.offset == 0


def test_list_row_labels_do_not_wrap(ui):
    lst = ui.lua.execute(LONG_LIST, ui.ns, 3)
    row = lst.rows[1]
    assert row.label.wordWrap is False and row.note.wordWrap is False


def test_enter_cancels_the_pending_search(ui):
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
    box.SetText(box, "lin")
    box.GetScript(box, "OnTextChanged")(box, True)
    box.SetText(box, "linen")
    box.GetScript(box, "OnEnterPressed")(box)
    stub.RunTimers()
    assert g(ui).SearchCalls == 1
    assert current(ui) == ("search", "linen")


def test_back_button_hidden_without_history(page):
    UI = page.ns.UI
    UI.Toggle()
    back = UI.backButton
    assert back.IsShown(back) is False
    UI.Open("test", 1)
    assert back.IsShown(back) is True
    UI.Back()
    assert back.IsShown(back) is False


# Linked pages and hover cards (Task 19) --------------------------------------------

@pytest.fixture
def wiki(fc):
    fc.load_all(data_file="tests/fixtures/data_sources.lua")
    fc.game(BagCount=lambda i: 3, TotalCount=lambda i: 7)
    fc.ns.UI.Toggle()
    yield fc
    assert list(fc.lua.globals().WowStub.printed.values()) == []


def texts(fc, frame=None):
    frame = frame or fc.ns.UI.content
    return list(g(fc).UIStub.Texts(frame).values())


def button(fc, text):
    b = g(fc).UIStub.FindButton(fc.ns.UI.content, text)
    assert b is not None, (text, texts(fc))
    return b


def title(fc):
    return fc.ns.UI.title.GetText(fc.ns.UI.title)


@pytest.mark.parametrize("kind,id,expect", [
    ("item", 12, "Test Ore"),
    ("npc", 1, "Vendor One"),
    ("npc", 999999, "Nothing recorded for this creature yet."),
    ("zone", 1431, "Duskwood"),
    ("zone", 999999, "Nothing recorded for this zone yet."),
    ("item", 999999, "Nothing recorded for this item yet."),
])
def test_entity_pages_open(wiki, kind, id, expect):
    UI = wiki.ns.UI
    UI.Open(kind, id)
    assert UI.message.IsShown(UI.message) is False
    assert current(wiki) == (kind, id)
    if expect.startswith("Nothing recorded"):
        assert expect in texts(wiki)
    else:
        assert title(wiki) == expect


def test_item_page_contents(wiki):
    UI = wiki.ns.UI
    UI.Open("item", 12)
    shown = texts(wiki)
    for t in ("Bags 3 · Bank 4", "WHERE TO GET IT", "Gathered from Copper Vein in ",
              "Elwynn Forest", "Duskwood", "Kobold Miner", " (45%)", "Rockjaw"):
        assert t in shown, (t, shown)
    assert UI.wowheadButton.IsShown(UI.wowheadButton) is True
    UI.wowheadButton.Click(UI.wowheadButton)
    assert UI.linkBox.edit.GetText(UI.linkBox.edit) == "https://www.wowhead.com/forever/item=12"
    UI.Open("item", 11)
    shown = texts(wiki)
    assert "MADE BY" in shown and "Test Bolt" in shown and "Tailoring" in shown


def test_source_rows_keep_their_place_on_the_map_button(wiki):
    UI = wiki.ns.UI
    UI.Open("item", 10)
    rows = [r for r in UI.PageFrame("item").list.rows.values() if r.IsShown(r)]
    vendor = [r for r in rows if r.mapButton.map is not None]
    assert len(vendor) == 1
    b = vendor[0].mapButton
    assert (b.map, b.x, b.y) == (1429, 0.2, 0.2)


def test_npc_page_contents(wiki):
    UI = wiki.ns.UI
    UI.Open("npc", 7)
    shown = texts(wiki)
    assert "Level 52-54 · Elite" in shown
    for t in ("WHERE", "Duskwood", "DROPS", "Test Felcloth", "13%"):
        assert t in shown, (t, shown)
    for t in ("SKINNING", "SELLS", "TEACHES"):
        assert t not in shown
    UI.wowheadButton.Click(UI.wowheadButton)
    assert UI.linkBox.edit.GetText(UI.linkBox.edit) == "https://www.wowhead.com/forever/npc=7"
    UI.Open("npc", 2)
    shown = texts(wiki)
    assert "SELLS" in shown and "Test Thread" in shown and "25c" in shown
    assert "TEACHES" in shown and "Tailoring" in shown
    button(wiki, "Tailoring").Click(button(wiki, "Tailoring"))
    assert current(wiki) == ("profession", 197)


def test_a_long_note_on_the_item_page_is_not_cut(wiki):
    wiki.lua.execute("FCData.sources[12].note = 'Also a 1 to 3% chance of a bonus one from Test Bloom.'")
    UI = wiki.ns.UI
    UI.Open("item", 12)
    lines = [r.text.GetText(r.text) for r in UI.PageFrame("item").list.rows.values()
             if r.IsShown(r) and r.text.IsShown(r.text)]
    assert "Also a 1 to 3% chance of a bonus one from Test Bloom" in " ".join(lines), "sentences wrap, link rows are cut"


def test_a_cut_list_of_drops_says_how_many_are_missing(wiki):
    UI = wiki.ns.UI
    wiki.lua.execute("FCData.npcs[7].moreDrops = 12")
    UI.Open("npc", 7)
    assert "And 12 more that are not listed here." in texts(wiki)
    wiki.lua.execute("FCData.npcs[7].moreDrops = 1")
    UI.Open("item", 12)
    UI.Open("npc", 7)
    assert "And 1 more that is not listed here." in texts(wiki)


def test_zone_page_contents(wiki):
    UI = wiki.ns.UI
    UI.Open("zone", 1431)
    shown = texts(wiki)
    assert "Eastern Kingdoms" in shown
    assert "No directions recorded yet." in shown
    for t in ("GATHERING HERE", "Test Ore", "12 nodes", "VENDORS (1)", "CREATURES (1)",
              "Vendor Three", "   Sells Test Thread", "Fel Interloper", "   Level 52-54 \u00b7 drops Test Felcloth"):
        assert t in shown, (t, shown)
    f = UI.PageFrame("zone")
    assert (f.mapButton.map, f.mapButton.x, f.mapButton.y) == (1431, 0.5, 0.5)
    # this zone has no area number in the test data: the button searches by name
    UI.wowheadButton.Click(UI.wowheadButton)
    assert UI.linkBox.edit.GetText(UI.linkBox.edit) == "https://www.wowhead.com/forever/search?q=Duskwood"


def test_link_text_of_a_vendor_source(wiki):
    lt = wiki.lua.execute("""
        local ns = ...
        local s = ns.Sources.For(10, { map = 1429, x = 0.75, y = 0.75 })[1]
        return ns.Widgets.LinkText(UIParent, ns.Links.Parts(s))
    """, wiki.ns)
    pieces = [p for p in lt.pieces.values() if p.IsShown(p)]
    assert "".join(p.label.GetText(p.label) for p in pieces) == "Sold by Vendor Two, Elwynn Forest"
    clickable = [p for p in pieces if p.IsMouseEnabled(p)]
    assert [p.label.GetText(p.label) for p in clickable] == ["Vendor Two", "Elwynn Forest"]
    link = list(wiki.ns.Theme.color.link.values())
    assert all(list(p.label.textColor.values()) == link for p in clickable)
    clickable[0].GetScript(clickable[0], "OnClick")(clickable[0], "LeftButton")
    assert current(wiki) == ("npc", 2)
    clickable[1].GetScript(clickable[1], "OnClick")(clickable[1], "LeftButton")
    assert current(wiki) == ("zone", 1429)


def test_link_text_is_cut_to_its_width(wiki):
    lt = wiki.lua.execute("""
        local ns = ...
        local s = ns.Sources.For(10, { map = 1429, x = 0.75, y = 0.75 })[1]
        local lt = ns.Widgets.LinkText(UIParent, ns.Links.Parts(s))
        lt:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 0, 0)
        lt:SetWidth(100)
        return lt
    """, wiki.ns)
    shown = [p for p in lt.pieces.values() if p.IsShown(p)]
    assert sum(p.GetWidth(p) for p in shown) <= 100
    assert all(p.label.wordWrap is False for p in shown)


def test_item_button_hover_card(wiki):
    G = g(wiki)
    ib = wiki.lua.execute("""
        local ns = ...
        local b = ns.Widgets.ItemButton(UIParent, 12)
        b:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 100, -100)
        return b
    """, wiki.ns)
    assert ib.name.GetText(ib.name) == "Test Ore"
    ib.GetScript(ib, "OnEnter")(ib)
    card = wiki.ns.UI.HoverCard.frame
    assert card.IsShown(card) is True
    shown = list(G.UIStub.Texts(card).values())
    assert shown[:2] == ["Test Ore", "3 in bags, 4 in the bank"]
    assert any(t.startswith("Gathered from Copper Vein") for t in shown), shown
    assert "2 more places: click to see all" in shown
    assert card.IsMouseEnabled(card) is False and card.clamped is True
    assert card.GetLeft(card) >= ib.GetRight(ib) or card.GetRight(card) <= ib.GetLeft(ib)
    ib.GetScript(ib, "OnLeave")(ib)
    assert card.IsShown(card) is False
    ib.Click(ib)
    assert current(wiki) == ("item", 12)


def test_hover_card_flips_at_the_screen_edge(wiki):
    ib = wiki.lua.execute("""
        local ns = ...
        local b = ns.Widgets.ItemButton(UIParent, 11)
        b:SetPoint("TOPRIGHT", UIParent, "TOPRIGHT", -2, -100)
        return b
    """, wiki.ns)
    ib.GetScript(ib, "OnEnter")(ib)
    card = wiki.ns.UI.HoverCard.frame
    assert card.GetRight(card) <= ib.GetLeft(ib)
    assert ": click to see all" not in "".join(g(wiki).UIStub.Texts(card).values())


def test_a_bigger_hover_card_flips_before_it_covers_the_item(wiki):
    """At 125% the card is wider on the screen than its own width says."""
    wiki.ns.DB().window.scale = 1.25
    ib = wiki.lua.execute("""
        local ns = ...
        local b = ns.Widgets.ItemButton(UIParent, 11)
        b:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 100, -100)
        return b
    """, wiki.ns)
    side = lambda: wiki.ns.UI.HoverCard.frame.GetPoint(wiki.ns.UI.HoverCard.frame, 1)[0]
    ib.GetScript(ib, "OnEnter")(ib)
    assert side() == "TOPLEFT"
    card = wiki.ns.UI.HoverCard.frame
    # room for the card at 100% beside the item, but not at 125%
    room = card.GetWidth(card) * 1.1 + 20
    ib.ClearAllPoints(ib)
    ib.SetPoint(ib, "TOPRIGHT", g(wiki).UIParent, "TOPRIGHT", -room, -100)
    ib.GetScript(ib, "OnLeave")(ib)
    ib.GetScript(ib, "OnEnter")(ib)
    assert side() == "TOPRIGHT"


def test_hover_card_hides_when_the_page_changes(wiki):
    UI = wiki.ns.UI
    UI.Open("npc", 7)
    ib = button(wiki, "Test Felcloth")
    ib.GetScript(ib, "OnEnter")(ib)
    card = UI.HoverCard.frame
    assert card.IsShown(card) is True
    UI.Open("zone", 1431)
    assert card.IsShown(card) is False


def test_walk_item_creature_zone_and_back(wiki):
    UI = wiki.ns.UI
    UI.Open("item", 15)
    button(wiki, "Fel Interloper").Click(button(wiki, "Fel Interloper"))
    assert current(wiki) == ("npc", 7)
    button(wiki, "Duskwood").Click(button(wiki, "Duskwood"))
    assert current(wiki) == ("zone", 1431)
    UI.Back()
    UI.Back()
    assert current(wiki) == ("item", 15)
    assert title(wiki) == "Test Felcloth"


def test_pages_reuse_their_rows(wiki):
    UI = wiki.ns.UI
    for page, a, b in (("zone", 1431, 1429), ("item", 12, 10), ("npc", 7, 2)):
        UI.Open(page, a)
        UI.Open(page, b)
        before = len(g(wiki).WowStub.frames)
        for _ in range(3):
            UI.Open(page, a)
            UI.Open(page, b)
            UI.Refresh()
        assert len(g(wiki).WowStub.frames) == before, page


def test_hover_card_stays_up_through_a_refresh(wiki):
    UI = wiki.ns.UI
    UI.Open("npc", 7)
    ib = button(wiki, "Test Felcloth")
    ib.GetScript(ib, "OnEnter")(ib)
    g(wiki).UIStub.mouseOver = ib
    wiki.game(BagCount=lambda i: 5, TotalCount=lambda i: 9)
    UI.Refresh()
    card = UI.HoverCard.frame
    assert card.IsShown(card) is True
    assert "5 in bags, 4 in the bank" in list(g(wiki).UIStub.Texts(card).values())


ITEM_LIST = """
local ns = ...
local list = ns.List.Entries(UIParent)
list:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 100, -100)
list:SetSize(400, 5 * ns.Theme.rowHeight)
local items = {}
for i = 1, 12 do items[i] = { kind = "item", item = (i % 2 == 1) and 12 or 15, note = "n" } end
list:SetItems(items)
return list
"""


def test_scrolling_under_a_hovered_item_updates_the_card(wiki):
    lst = wiki.lua.execute(ITEM_LIST, wiki.ns)
    ib = lst.rows[1].itemButton
    ib.GetScript(ib, "OnEnter")(ib)
    card = wiki.ns.UI.HoverCard.frame
    assert list(g(wiki).UIStub.Texts(card).values())[0] == "Test Ore"
    lst.Scroll(lst, 1)
    assert ib.name.GetText(ib.name) == "Test Felcloth"
    assert card.IsShown(card) is True
    assert list(g(wiki).UIStub.Texts(card).values())[0] == "Test Felcloth"
    ib.SetItem(ib, None)
    assert card.IsShown(card) is False


def test_hover_card_hides_when_its_row_is_hidden(wiki):
    lst = wiki.lua.execute(ITEM_LIST, wiki.ns)
    ib = lst.rows[1].itemButton
    ib.GetScript(ib, "OnEnter")(ib)
    card = wiki.ns.UI.HoverCard.frame
    assert card.IsShown(card) is True
    lst.rows[1].Hide(lst.rows[1])
    assert card.IsShown(card) is False


def test_stub_hide_and_show_reach_descendants(ui):
    ui.lua.execute("""
        StubSeen = {}
        StubParent = CreateFrame("Frame", nil, UIParent)
        StubChild = CreateFrame("Frame", nil, StubParent)
        StubHidden = CreateFrame("Frame", nil, StubParent)
        StubHidden:Hide()
        StubChild:SetScript("OnHide", function() StubSeen[#StubSeen + 1] = "child hide" end)
        StubChild:SetScript("OnShow", function() StubSeen[#StubSeen + 1] = "child show" end)
        StubHidden:SetScript("OnHide", function() StubSeen[#StubSeen + 1] = "hidden hide" end)
        StubHidden:SetScript("OnShow", function() StubSeen[#StubSeen + 1] = "hidden show" end)
        StubParent:Hide()
        StubParent:Show()
    """)
    assert list(g(ui).StubSeen.values()) == ["child hide", "child show"]


# Recipe page and crafting front page (Task 11) -----------------------------------------

@pytest.fixture
def craft(fc):
    fc.load_all()
    fc.game(BagCount=lambda i: {2589: 7, 2320: 3}.get(i, 0),
            TotalCount=lambda i: {2589: 7, 2320: 3, 2996: 4}.get(i, 0),
            KnowsSpell=lambda s: s in (2963, 2387),
            Professions=lambda: fc.lua.table(fc.lua.table(skillLine=197, name="Tailoring", skill=40, max=75)))
    fc.ns.UI.Toggle()
    yield fc
    assert list(fc.lua.globals().WowStub.printed.values()) == []


LINK_PIECE = """
local ns, text, page = ...
local function walk(root)
    for _, c in ipairs(root.stubChildren or {}) do
        if c:IsVisible() then
            if c.kind == "Button" and c.page == page and c.label and c.label:GetText() == text then return c end
            local found = walk(c)
            if found then return found end
        end
    end
end
return walk(ns.UI.content)
"""


def link_piece(fc, text, page):
    b = fc.lua.execute(LINK_PIECE, fc.ns, text, page)
    assert b is not None, (text, texts(fc))
    return b


def items_of(frame_list):
    return list(frame_list["items"].values())


def test_recipe_page_contents(craft):
    UI = craft.ns.UI
    UI.Open("recipe", 2387)
    shown = texts(craft)
    for t in ("Tailoring", " · makes 1", "YOU NEED", "Bolt of Linen Cloth", "Coarse Thread",
              "0/1 (+4 in bank)", "3/1", "HOW YOU LEARN IT", "Known", "your skill 40", "35", "47", "60"):
        assert t in shown, (t, shown)
    assert title(craft) == "Linen Cloak"
    assert any(t.startswith("Sold by ") for t in shown)
    UI.wowheadButton.Click(UI.wowheadButton)
    assert UI.linkBox.edit.GetText(UI.linkBox.edit) == "https://www.wowhead.com/forever/spell=2387"


def test_material_button_opens_the_item_and_back_returns(craft):
    UI = craft.ns.UI
    UI.Open("recipe", 2387)
    b = button(craft, "Coarse Thread")
    b.Click(b)
    assert current(craft) == ("item", 2320)
    UI.Back()
    assert current(craft) == ("recipe", 2387)
    assert title(craft) == "Linen Cloak"


def test_crafted_material_and_used_in_links_open_recipes(craft):
    UI = craft.ns.UI
    UI.Open("recipe", 2387)
    p = link_piece(craft, "Bolt of Linen Cloth", "recipe")
    p.Click(p)
    assert current(craft) == ("recipe", 2963)
    assert "USED IN" in texts(craft)
    p = link_piece(craft, "Linen Cloak", "recipe")
    p.Click(p)
    assert current(craft) == ("recipe", 2387)


def test_pin_button_pins_and_unpins(craft):
    UI = craft.ns.UI
    UI.Open("recipe", 2387)
    assert craft.ns.DB().pinnedRecipe is None
    b = button(craft, "Pin")
    b.Click(b)
    assert craft.ns.DB().pinnedRecipe == 2387
    b = button(craft, "Unpin")
    b.Click(b)
    assert craft.ns.DB().pinnedRecipe is None
    button(craft, "Pin")


def test_unknown_recipe_says_not_recorded(craft):
    UI = craft.ns.UI
    UI.Open("recipe", 999999)
    assert UI.message.IsShown(UI.message) is False
    assert "Nothing recorded for this recipe yet." in texts(craft)


def test_enchantment_recipe_page(craft):
    craft.ns.UI.Open("recipe", 7418)
    shown = texts(craft)
    assert "Enchanting" in shown and " · enchantment" in shown and "Enchant Bracer - Inferior Stamina" in shown
    assert "Learned with the profession" in shown


def test_search_result_of_kind_recipe_opens_the_recipe(craft):
    UI = craft.ns.UI
    UI.Search("linen cloak")
    row = UI.PageFrame("search").list.rows[1]
    row.Click(row)
    assert current(craft) == ("recipe", 2387)
    assert title(craft) == "Linen Cloak"


def test_recipe_and_crafting_pages_reuse_their_frames(craft):
    UI = craft.ns.UI
    for page, a, b in (("recipe", 2387, 2963), ("crafting", None, None)):
        UI.Open(page, a)
        if b:
            UI.Open(page, b)
        before = len(g(craft).WowStub.frames)
        for _ in range(3):
            UI.Open(page, a)
            if b:
                UI.Open(page, b)
            UI.Refresh()
        assert len(g(craft).WowStub.frames) == before, page
    UI.Open("crafting")
    chip = button(craft, "Tailoring")
    chip.Click(chip)
    before = len(g(craft).WowStub.frames)
    for _ in range(3):
        UI.Refresh()
    assert len(g(craft).WowStub.frames) == before


def test_known_is_asked_once_per_profession_per_crafting_show(craft):
    calls = []
    craft.game(KnowsSpell=lambda s: calls.append(s) or False)
    craft.ns.UI.Open("crafting")
    assert sorted(calls) == [2387, 2963]


def test_profession_is_a_link_on_the_recipe_page_and_list_rows(craft):
    UI = craft.ns.UI
    UI.Open("recipe", 2387)
    p = link_piece(craft, "Tailoring", "profession")
    assert p.id == 197
    p.Click(p)
    assert current(craft) == ("profession", 197)
    UI.Open("crafting")
    chip = button(craft, "All professions")     # rows name their profession when every profession is listed
    chip.Click(chip)
    p = link_piece(craft, "Tailoring", "profession")
    p.Click(p)
    assert current(craft) == ("profession", 197)


def test_taught_by_item_opens_the_item_page(craft):
    craft.lua.execute("FCData.recipes[2331].how = nil; FCData.recipes[2331].learnSrc = 'item';"
                      "FCData.recipes[2331].recipeItems = {2589}")
    craft.ns.UI.Open("recipe", 2331)
    assert "Taught by " in texts(craft) and ", skill 25" in texts(craft)
    p = link_piece(craft, "Linen Cloth", "item")
    p.Click(p)
    assert current(craft) == ("item", 2589)


# Profession page and index (Task 12) --------------------------------------------------------

@pytest.fixture
def prof(fc):
    fc.load_all()
    fc.skills = {"Tailoring": 1}
    fc.game(BagCount=lambda i: {2589: 7}.get(i, 0),
            TotalCount=lambda i: {2589: 7}.get(i, 0),
            KnowsSpell=lambda s: s in (2963, 2387),
            Professions=lambda: fc.lua.table(
                fc.lua.table(skillLine=197, name="Tailoring", skill=1, max=75),
                fc.lua.table(skillLine=186, name="Mining", skill=70, max=75)))
    fc.ns.UI.Toggle()
    yield fc
    assert list(fc.lua.globals().WowStub.printed.values()) == []


def shown_items(fc, page):
    return list(fc.ns.UI.PageFrame(page).list["items"].values())


def test_profession_page_header_steps_and_shopping(prof):
    prof.ns.UI.Open("profession", 197)
    shown = texts(prof)
    for t in ("your skill: 1 / 75", "Cheapest and easiest, by vendor prices and estimated values", "NEXT STEPS",
              "1 → 26   Make 25 × ", "Bolt of Linen Cloth", "SHOPPING LIST", "Linen Cloth", "7/50"):
        assert t in shown, (t, shown)
    assert title(prof) == "Tailoring"
    for t in ("Full path 1-300", "All recipes", "Trainers"):
        button(prof, t)


def test_step_recipe_name_opens_the_recipe(prof):
    prof.ns.UI.Open("profession", 197)
    p = link_piece(prof, "Bolt of Linen Cloth", "recipe")
    p.Click(p)
    assert current(prof) == ("recipe", 2963)


def test_full_path_button_toggles_the_list_and_its_label(prof):
    # keep Linen Cloak useful to the end, so the whole path is longer than three steps
    prof.lua.execute("local r = FCData.recipes[2387]; r.yellow = 26; r.grey = 300; r.spell = nil")
    prof.ns.UI.Open("profession", 197)
    short = len(shown_items(prof, "profession"))
    b = button(prof, "Full path 1-300")
    b.Click(b)
    assert len(shown_items(prof, "profession")) > short
    assert "FULL PATH TO 300" in texts(prof) and "NEXT STEPS" not in texts(prof)
    assert "from Classic, not rechecked" in texts(prof)
    b = button(prof, "Next steps only")
    b.Click(b)
    assert len(shown_items(prof, "profession")) == short
    button(prof, "Full path 1-300")
    assert "NEXT STEPS" in texts(prof)


def test_all_recipes_opens_the_crafting_page_with_the_profession_chosen(prof):
    prof.ns.UI.Open("profession", 197)
    b = button(prof, "All recipes")
    b.Click(b)
    assert current(prof) == ("crafting",)
    f = prof.ns.UI.PageFrame("crafting")
    assert f.profession == 197
    assert sorted(i.name for i in items_of(f.list)) == ["Bolt of Linen Cloth", "Linen Cloak"]
    # a second choice reaches an already built page, and plain opening keeps the last choice
    prof.ns.UI.Open("profession", 186)
    b = button(prof, "All recipes")
    b.Click(b)
    assert f.profession == 186


def test_trainers_button_lists_trainers_nearest_first(prof):
    prof.ns.UI.Open("profession", 197)
    assert "TRAINERS" not in texts(prof)
    b = button(prof, "Trainers")
    b.Click(b)
    assert "TRAINERS" in texts(prof)
    first = prof.ns.ProfessionView.Build(197, prof.ns.State.Get()).trainers[1]
    link_piece(prof, first.name, "npc")
    b = button(prof, "Trainers")
    b.Click(b)
    assert "TRAINERS" not in texts(prof)


def test_what_a_trainer_asks_for_stands_behind_the_zone_link(prof):
    prof.lua.execute("""
        FCData.npcs[990] = { name = "Meilosh", needs = "Timbermaw Hold", spots = { { 1429, 0.6, 0.6 } } }
        FCData.trainers[197] = { 990 }""")
    prof.ns.UI.Open("profession", 197)
    b = button(prof, "Trainers")
    b.Click(b)
    link_piece(prof, "Elwynn Forest", "zone")
    shown = texts(prof)
    at = shown.index("Elwynn Forest")
    assert shown[at - 2] == "Meilosh" and shown[at + 1] == " · needs Timbermaw Hold reputation"


def test_trainers_not_recorded_sentence(prof):
    prof.lua.execute("FCData.trainers[197] = nil")
    prof.ns.UI.Open("profession", 197)
    b = button(prof, "Trainers")
    b.Click(b)
    assert "No trainers recorded yet." in texts(prof)


def test_profession_not_learned_shows_only_header_and_buttons(prof):
    prof.ns.UI.Open("profession", 171)
    shown = texts(prof)
    assert "You have not learned this profession" in shown
    assert "NEXT STEPS" not in shown and "SHOPPING LIST" not in shown
    assert prof.lua.execute("local ns, t = ...; return ns.UI.PageFrame('profession').fullButton:IsShown()",
                            prof.ns) is False
    button(prof, "All recipes")
    button(prof, "Trainers")
    assert "TRAINERS" in shown        # the one thing worth showing before the profession is learned


def test_gathering_page_lists_nodes_with_zone_links(prof):
    # the small pack has no source for a vein, so give Copper Ore one
    prof.lua.execute("""
        FCData.objs[4001] = { name = "Copper Vein" }
        FCData.sources[4002] = { nodes = { { obj = 4001, pct = 100 } }, zones = { { map = 1411, n = 30 } } }
    """)
    prof.ns.UI.Open("profession", 186)
    shown = texts(prof)
    assert "your skill: 70 / 75" in shown and "NODES" in shown
    assert "skill numbers checked against build 1.60.1.71542" in shown
    view = prof.ns.ProfessionView.Build(186, prof.ns.State.Get())
    copper = view.gather[1]
    assert copper.name == "Copper Vein" and len(copper.zones) > 0
    assert "Copper Vein" in shown and "   skill 1   " in shown      # the name is its own piece (a link when an item has it)
    zone = prof.ns.Data.maps[copper.zones[1]].name
    p = link_piece(prof, zone, "zone")
    p.Click(p)
    assert current(prof) == ("zone", copper.zones[1])
    button_count = len([t for t in texts(prof) if t == "Full path 1-300"])
    assert button_count == 0


def test_skinning_and_fishing_lines(prof):
    prof.game(Professions=lambda: prof.lua.table(
        prof.lua.table(skillLine=393, name="Skinning", skill=100, max=150),
        prof.lua.table(skillLine=356, name="Fishing", skill=1, max=75)))
    prof.ns.State.Refresh()
    prof.ns.UI.Open("profession", 393)
    assert "Skin beasts up to level 20" in texts(prof)
    prof.ns.UI.Open("profession", 356)
    assert "Farms & gold lists the waters and what is caught there." in texts(prof)
    b = button(prof, "Where to fish")
    b.Click(b)
    assert current(prof) == ("farms",)
    farms = prof.ns.UI.PageFrame("farms")
    assert (farms.opt.kind, farms.opt.mode, farms.opt.text) == ("fish", "farm", "")


def test_professions_index_lists_all_twelve_own_first(prof):
    prof.ns.UI.Open("professions")
    assert title(prof) == "Professions"
    rows = shown_items(prof, "professions")
    assert len(rows) == 12
    first = rows[0]
    assert (first.parts[1].text, first.note) == ("Tailoring", "1 / 75")
    assert rows[1].parts[1].text == "Mining" and rows[1].note == "70 / 75"
    assert rows[2].note is None
    p = link_piece(prof, "Alchemy", "profession")
    p.Click(p)
    assert current(prof) == ("profession", 171)


def test_nav_professions_entry_opens_the_index(prof):
    nav = [b for b in prof.ns.UI.navButtons.values() if b.label.GetText(b.label) == "Professions"][0]
    nav.Click(nav)
    assert current(prof) == ("professions",)
    assert len(shown_items(prof, "professions")) == 12


def test_unknown_profession_says_not_recorded(prof):
    prof.ns.UI.Open("profession", 999999)
    assert "Nothing recorded for this profession yet." in texts(prof)


def test_refresh_after_a_bag_change_reuses_the_path_and_frames(prof):
    UI = prof.ns.UI
    UI.Open("profession", 197)
    b = button(prof, "Trainers")
    b.Click(b)
    builds = prof.ns.ProfessionView._builds
    assert builds >= 1
    frames = len(g(prof).WowStub.frames)
    prof.game(BagCount=lambda i: {2589: 40}.get(i, 0))
    for _ in range(3):
        UI.Refresh()
    assert prof.ns.ProfessionView._builds == builds
    assert len(g(prof).WowStub.frames) == frames
    assert "40/50" in texts(prof)


# You are here strip, suggested row, show on map (Task 13) ------------------------------------

@pytest.fixture
def here(fc):
    fc.load_all()
    fc.where = {"map": 1429, "name": "Elwynn Forest", "subzone": "Goldshire"}
    fc.level = 12
    fc.game(Level=lambda: fc.level,
            Zone=lambda: fc.lua.table_from(fc.where),
            BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False,
            Professions=lambda: fc.lua.table(fc.lua.table(skillLine=197, name="Tailoring", skill=30, max=75)))
    fc.ns.UI.Toggle()
    yield fc
    assert list(fc.lua.globals().WowStub.printed.values()) == []


# The font-string texts, buttons or dividers shown under root, on screen or
# not (the window may be closed).
SHOWN = """
local root, what = ...
local out = {}
local function walk(w)
    for _, c in ipairs(w.stubChildren or {}) do
        if c:IsShown() then
            if what == "text" and c.kind == "FontString" and (c.text or "") ~= "" then out[#out + 1] = c.text end
            if what == "button" and c.kind == "Button" then out[#out + 1] = c end
            if what == "divider" and c.isDivider then out[#out + 1] = c end
            walk(c)
        end
    end
end
walk(root)
return out
"""


def shown(fc, root, what="text"):
    return list(fc.lua.execute(SHOWN, root, what).values())


def strip_texts(fc):
    return shown(fc, fc.ns.UI.strip)


def piece(fc, root, text):
    for b in shown(fc, root, "button"):
        lbl = b.label or b.name
        if lbl is not None and lbl.GetText(lbl) == text:
            return b
    raise AssertionError((text, shown(fc, root)))


def test_strip_shows_place_level_and_professions(here):
    assert strip_texts(here) == ["Elwynn Forest · Goldshire", "Level 12", "Tailoring 30"]
    assert len(shown(here, here.ns.UI.strip, "divider")) == 2


def test_strip_updates_while_open_and_not_while_closed(here):
    UI = here.ns.UI
    here.level = 13
    here.where = {"map": 1429, "name": "Elwynn Forest", "subzone": "Northshire"}
    here.ns.State.Refresh()
    assert strip_texts(here)[:2] == ["Elwynn Forest · Northshire", "Level 13"]
    UI.Toggle()                                   # closed
    here.lua.execute("""
        local ns = ...
        StripDraws = 0
        local refresh = ns.UI.strip.Refresh
        ns.UI.strip.Refresh = function(...) StripDraws = StripDraws + 1; return refresh(...) end
    """, here.ns)
    here.level = 14
    here.ns.State.Refresh()
    assert g(here).StripDraws == 0
    assert strip_texts(here)[1] == "Level 13"
    UI.Toggle()                                   # opened again: drawn once
    assert g(here).StripDraws == 1
    assert strip_texts(here)[1] == "Level 14"
    UI.Open("crafting")                           # moving between pages does not redraw it
    assert g(here).StripDraws == 1


def test_strip_place_and_profession_open_their_pages(here):
    UI = here.ns.UI
    p = piece(here, UI.strip, "Elwynn Forest · Goldshire")
    p.Click(p)
    assert current(here) == ("zone", 1429)
    p = piece(here, UI.strip, "Tailoring 30")
    p.Click(p)
    assert current(here) == ("profession", 197)
    level = piece(here, UI.strip, "Level 12")
    assert level.IsMouseEnabled(level) is False


def test_strip_need_entry_links_the_recipe_item_and_source(here):
    here.ns.DB().pinnedRecipe = 2387
    here.ns.State.Refresh()
    texts_ = strip_texts(here)
    assert "Need: 1" in texts_ and "Bolt of Linen Cloth" in texts_, texts_
    p = piece(here, here.ns.UI.strip, "Need: 1")
    p.Click(p)
    assert current(here) == ("recipe", 2387)
    item = piece(here, here.ns.UI.strip, "Bolt of Linen Cloth")
    assert item.itemID == 2996
    item.Click(item)
    assert current(here) == ("item", 2996)


def test_strip_is_one_line_cut_at_its_width(here):
    here.where = {"map": 1429, "name": "Elwynn Forest", "subzone": "A very long subzone name " * 8}
    here.ns.State.Refresh()
    strip = here.ns.UI.strip
    assert strip.GetWidth(strip) > 0
    segments = [s for s in strip.segments.values() if s.IsShown(s)]
    assert max(s.GetRight(s) for s in segments) <= strip.GetRight(strip) + 0.01
    for b in shown(here, strip, "button"):
        lbl = b.label or b.name
        assert lbl.wordWrap is False


def test_home_cards_show_every_suggestion_and_open_their_pages(here):
    """The row of suggestion buttons above every page is gone (black glass look):
    the Suggested page's cards are where suggestions live."""
    UI = here.ns.UI
    here.ns.DB().pinnedRecipe = 2387
    here.ns.State.Refresh()

    def cards():
        UI.Open("home")
        home = UI.PageFrame("home")
        return {c.label.GetText(c.label): c for c in home.cards.values() if c.IsShown(c)}

    assert list(cards()) == ["Tailoring 30 · next steps"]
    plan = UI.PageFrame("home").plan
    assert plan.IsShown(plan) and plan.title.GetText(plan.title) == "Linen Cloak"
    assert plan.summary.GetText(plan.summary) == "0 of 2 materials ready"
    card = cards()["Tailoring 30 · next steps"]
    card.Click(card)
    assert current(here) == ("profession", 197)
    UI.Open("home")
    plan.open.Click(plan.open)
    assert current(here) == ("recipe", 2387)


def test_home_page_shows_the_suggestions_as_cards(here):
    UI = here.ns.UI
    UI.Open("home")
    home = UI.PageFrame("home")
    cards = [c for c in home.cards.values() if c.IsShown(c)]
    assert [c.label.GetText(c.label) for c in cards] == ["Tailoring 30 · next steps"]
    assert all(c.GetBottom(c) >= home.favourites.GetTop(home.favourites) for c in cards)
    cards[0].Click(cards[0])
    assert current(here) == ("profession", 197)


def test_strip_hidden_without_the_data_addon(fc):
    fc.load_all(data_addon=False)
    fc.ns.UI.Toggle()
    UI = fc.ns.UI
    assert UI.strip.IsShown(UI.strip) is False


def test_strip_and_home_cards_reuse_their_frames(here):
    UI = here.ns.UI
    here.ns.DB().pinnedRecipe = 2387
    here.ns.State.Refresh()
    UI.Open("home")
    before = len(g(here).WowStub.frames)
    for level in (20, 21, 22):
        here.level = level
        here.ns.State.Refresh()
        UI.Refresh()
        UI.Toggle()
        UI.Toggle()
    assert len(g(here).WowStub.frames) == before


SPY_SHOW = """
local ns = ...
MapShown = {}
ns.Waypoint.Show = function(map, x, y, label)
    MapShown[#MapShown + 1] = table.concat({ tostring(map), tostring(x), tostring(y), tostring(label) }, " ")
end
"""


def map_shown(fc):
    return list(g(fc).MapShown.values())


def test_vendor_show_on_map_calls_waypoint_with_the_vendor(wiki):
    wiki.lua.execute(SPY_SHOW, wiki.ns)
    UI = wiki.ns.UI
    UI.Open("item", 10)
    rows = [r for r in UI.PageFrame("item").list.rows.values() if r.IsShown(r)]
    with_place = [r for r in rows if r.mapButton.map is not None]
    without = [r for r in rows if r.mapButton.map is None]
    b = with_place[0].mapButton
    assert b.IsShown(b) is True
    assert without and all(r.mapButton.IsShown(r.mapButton) is False for r in without)
    b.Click(b)
    assert map_shown(wiki) == ["1429 0.2 0.2 Vendor One"]
    # the source line is not covered by the button
    links = with_place[0].links
    assert links.GetRight(links) <= b.GetLeft(b)


def test_zone_show_on_map_pins_the_centre_and_clears_the_text(wiki):
    wiki.lua.execute(SPY_SHOW, wiki.ns)
    UI = wiki.ns.UI
    UI.Open("zone", 1431)
    f = UI.PageFrame("zone")
    b = f.mapButton
    assert b.IsShown(b) is True
    for line in (f.lines[1], f.lines[2]):
        assert line.GetRight(line) <= b.GetLeft(b), (line.GetRight(line), b.GetLeft(b))
    b.Click(b)
    assert map_shown(wiki) == ["1431 0.5 0.5 Duskwood"]
    UI.Open("zone", 999999)
    assert b.IsShown(b) is False


def test_npc_place_show_on_map(wiki):
    wiki.lua.execute(SPY_SHOW, wiki.ns)
    UI = wiki.ns.UI
    UI.Open("npc", 7)
    rows = [r for r in UI.PageFrame("npc").list.rows.values() if r.IsShown(r) and r.mapButton.IsShown(r.mapButton)]
    assert len(rows) == 1
    rows[0].mapButton.Click(rows[0].mapButton)
    assert map_shown(wiki) == ["1431 0.4 0.6 Fel Interloper"]


def test_recipe_material_and_trainer_show_on_map(prof):
    prof.lua.execute(SPY_SHOW, prof.ns)
    UI = prof.ns.UI
    UI.Open("recipe", 2387)
    rows = [r for r in UI.PageFrame("recipe").list.rows.values()
            if r.IsShown(r) and r.mapButton.IsShown(r.mapButton)]
    assert rows, texts(prof)
    m = rows[0].mapButton
    m.Click(m)
    npc = prof.ns.Sources.For(rows[0].matItem.itemID, prof.ns.State.Get().zone)[1].npc
    assert map_shown(prof) == [f"{m.map} {m.x} {m.y} {prof.ns.Data.npcs[npc].name}"]
    UI.Open("profession", 197)
    b = button(prof, "Trainers")
    b.Click(b)
    first = prof.ns.ProfessionView.Build(197, prof.ns.State.Get()).trainers[1]
    rows = [r for r in UI.PageFrame("profession").list.rows.values()
            if r.IsShown(r) and r.mapButton.IsShown(r.mapButton)]
    rows[0].mapButton.Click(rows[0].mapButton)
    assert map_shown(prof)[-1] == f"{first.map} {first.x} {first.y} {first.name}"


def test_slash_minimap_hides_and_shows_the_button(fc):
    fc.load_all()
    G = g(fc)
    G.WowStub.Fire("PLAYER_LOGIN")
    button_ = G.ForeverCompendiumMinimapButton
    assert button_.IsShown(button_) is True
    G.SlashCmdList.FOREVERCOMPENDIUM("minimap")
    assert button_.IsShown(button_) is False and fc.ns.DB().minimapHidden is True
    G.SlashCmdList.FOREVERCOMPENDIUM(" minimap ")
    assert button_.IsShown(button_) is True and not fc.ns.DB().minimapHidden
    assert list(G.WowStub.printed.values()) == ["Minimap button is hidden.", "Minimap button is shown."]
    assert fc.ns.UI.frame is None or fc.ns.UI.frame.IsShown(fc.ns.UI.frame) is False


def test_hidden_minimap_button_stays_hidden_at_login(fc):
    fc.load_all()
    fc.lua.execute("ForeverCompendiumDB = { version = 1, favourites = {}, recents = {}, window = {},"
                   " minimapHidden = true }")
    G = g(fc)
    G.WowStub.Fire("PLAYER_LOGIN")
    button_ = G.ForeverCompendiumMinimapButton
    assert button_.IsShown(button_) is False


def test_unknown_profession_after_a_known_one_clears_the_header(prof):
    UI = prof.ns.UI
    UI.Open("profession", 197)
    assert "your skill: 1 / 75" in texts(prof)
    UI.Open("profession", 999999)
    shown_ = texts(prof)
    assert shown_ == ["Nothing recorded for this profession yet."], shown_
    for label in ("Full path 1-300", "All recipes", "Trainers"):
        assert g(prof).UIStub.FindButton(UI.content, label) is None, label
    UI.Open("profession", 197)
    assert "your skill: 1 / 75" in texts(prof)


def test_fishing_page_has_no_classic_label(prof):
    prof.game(Professions=lambda: prof.lua.table(
        prof.lua.table(skillLine=356, name="Fishing", skill=1, max=75)))
    prof.ns.State.Refresh()
    prof.ns.UI.Open("profession", 356)
    shown_ = texts(prof)
    assert "Farms & gold lists the waters and what is caught there." in shown_
    assert "from Classic, not rechecked" not in shown_


# Profession window helper (Task 16) ------------------------------------------------------------

@pytest.fixture
def helper(fc):
    fc.load_all()
    fc.bags = {2589: 12}
    fc.skill = 1
    fc.level = 10
    fc.game(Level=lambda: fc.level,
            BagCount=lambda i: fc.bags.get(i, 0), TotalCount=lambda i: fc.bags.get(i, 0),
            KnowsSpell=lambda s: s in (2963, 2387),
            Professions=lambda: fc.lua.table(
                fc.lua.table(skillLine=197, name="Tailoring", skill=fc.skill, max=75)))
    yield fc
    assert list(fc.lua.globals().WowStub.printed.values()) == []


# Counts every levelling path worked out, by whichever module asks for it.
PATH_SPY = """
local ns = ...
PathBuilds = 0
local build = ns.Path.Build
ns.Path.Build = function(...) PathBuilds = PathBuilds + 1; return build(...) end
"""


def open_window(fc, skill_line=197):
    G = g(fc)
    G.UIStub.openProfession = skill_line
    G.WowStub.HoldTimers()                  # the game refreshes the state a moment after the event
    G.WowStub.Fire("TRADE_SKILL_SHOW")
    G.WowStub.RunTimers()
    unfold(G.ForeverCompendiumHelper)


def close_window(fc):
    G = g(fc)
    G.UIStub.openProfession = None
    G.WowStub.HoldTimers()
    G.WowStub.Fire("TRADE_SKILL_CLOSE")
    G.WowStub.RunTimers()


def panel(fc):
    return g(fc).ForeverCompendiumHelper


def panel_shown(fc):
    p = panel(fc)
    return p is not None and p.IsShown(p) is True


def panel_texts(fc):
    return list(g(fc).UIStub.Texts(panel(fc)).values())


def panel_button(fc, text):
    b = g(fc).UIStub.FindButton(panel(fc), text)
    assert b is not None, (text, panel_texts(fc))
    return b


def words(fc):
    """What the panel says as one text: lines are broken where the stub's wide letters need it."""
    return " ".join(" ".join(panel_texts(fc)).split()).replace(" ,", ",")


PANEL_PIECE = """
local root, text, page = ...
local function walk(w)
    for _, c in ipairs(w.stubChildren or {}) do
        if c:IsVisible() then
            if c.kind == "Button" and c.page == page and c.label and c.label:GetText() == text then return c end
            local found = walk(c)
            if found then return found end
        end
    end
end
return walk(root)
"""


def panel_link(fc, text, page):
    b = fc.lua.execute(PANEL_PIECE, panel(fc), text, page)
    assert b is not None, (text, panel_texts(fc))
    return b


def trade_calls(fc):
    return list(g(fc).UIStub.tradeCalls.values())


def set_skill(fc, skill):
    fc.skill = skill
    fc.ns.State.Refresh()


def test_helper_shows_with_the_profession_window_and_hides_when_it_closes(helper):
    assert not panel_shown(helper)
    assert helper.ns.Data is None
    open_window(helper)
    assert helper.ns.Data is not None                     # loaded the data addon itself
    assert panel_shown(helper)
    shown_ = panel_texts(helper)
    for t in ("Tailoring", "1 of 75", "Make 25", "Bolt of Linen Cloth", "Craft 6", "You have enough for 6.",
              "Materials", "0 of 1 ready", "Linen Cloth", "Need 38 more", "Full path"):
        assert t in shown_, (t, shown_)
    assert "Skill 1 to 26, orange: a point every time" in words(helper), shown_
    assert "Then Linen Cloak" in words(helper), shown_
    assert helper.ns.UI.frame is None or helper.ns.UI.frame.IsShown(helper.ns.UI.frame) is False
    close_window(helper)
    assert not panel_shown(helper)


def test_helper_turned_off_never_shows(helper):
    helper.ns.DB().helper = False
    open_window(helper)
    assert not panel_shown(helper)
    set_skill(helper, 2)
    assert not panel_shown(helper)


def test_helper_is_on_by_default(helper):
    db = helper.ns.DB()
    assert db.helper is True and db.helperPos is None


def test_craft_button_crafts_inside_the_click(helper):
    open_window(helper)
    b = panel_button(helper, "Craft 6")
    G = g(helper)
    G.WowStub.HoldTimers()
    b.Click(b)
    assert trade_calls(helper) == ["CraftRecipe 2963 6"]       # made during the click itself
    assert list(G.UIStub.tradePending.values()) == [0]         # nothing was deferred to a timer
    G.WowStub.RunTimers()
    assert trade_calls(helper) == ["CraftRecipe 2963 6"]


def test_craft_stops_once_when_the_best_recipe_changes(helper):
    open_window(helper)
    b = panel_button(helper, "Craft 6")
    b.Click(b)
    set_skill(helper, 10)                                      # still Bolt of Linen Cloth
    assert trade_calls(helper) == ["CraftRecipe 2963 6"]
    set_skill(helper, 26)                                      # now Linen Cloak is best
    assert trade_calls(helper) == ["CraftRecipe 2963 6", "StopRecipeRepeat"]
    assert "Linen Cloak" in panel_texts(helper)
    set_skill(helper, 27)
    set_skill(helper, 28)
    assert trade_calls(helper).count("StopRecipeRepeat") == 1


def test_no_stop_when_the_button_was_never_pressed(helper):
    open_window(helper)
    set_skill(helper, 26)
    set_skill(helper, 27)
    assert trade_calls(helper) == []


def test_without_a_stop_function_the_panel_still_moves_on(helper):
    helper.lua.execute("C_TradeSkillUI.StopRecipeRepeat = nil")
    open_window(helper)
    b = panel_button(helper, "Craft 6")
    b.Click(b)
    set_skill(helper, 26)
    assert trade_calls(helper) == ["CraftRecipe 2963 6"]
    assert "Linen Cloak" in panel_texts(helper)


def test_with_nothing_to_make_the_button_finds_what_is_missing(helper):
    helper.bags = {}
    open_window(helper)
    shown_ = panel_texts(helper)
    assert "Find Linen Cloth" in shown_ and "Not enough for one yet." in shown_
    assert not any(t.startswith("Craft ") for t in shown_)
    b = panel_button(helper, "Find Linen Cloth")
    b.Click(b)
    assert trade_calls(helper) == []


def test_gathering_page_shows_the_next_rank_once_it_can_be_learned(prof):
    prof.lua.execute("""FCData.ranks = { [186] = { { name = "Apprentice", from = 1, cap = 75 },
        { name = "Journeyman", from = 50, cap = 150, how = "trainer", level = 30, cost = 500 } } }""")
    prof.game(Level=lambda: 12)
    prof.ns.State.Refresh()
    prof.ns.UI.Open("profession", 186)                # Mining 70 of 75
    shown = texts(prof)
    for t in ("NEXT RANK", "Visit a trainer for Journeyman", "You need to be level 30 first.", "Costs 5s", "NODES"):
        assert t in shown, (t, shown)


def test_craft_button_hidden_without_the_craft_function(helper):
    helper.lua.execute("C_TradeSkillUI.CraftRecipe = nil")
    open_window(helper)
    assert panel_shown(helper)
    assert not any(t.startswith("Craft ") for t in panel_texts(helper))


def test_craft_button_hidden_where_the_path_ends(helper):
    helper.game(Professions=lambda: helper.lua.table(
        helper.lua.table(skillLine=171, name="Alchemy", skill=10, max=75)), KnowsSpell=lambda s: False)
    open_window(helper, 171)
    shown_ = panel_texts(helper)
    assert "Your trainer has nothing more here." in words(helper)
    assert not any(t.startswith("Craft ") for t in shown_)


def test_the_materials_are_always_in_view(helper):
    open_window(helper)
    assert g(helper).UIStub.FindButton(panel(helper), "?") is None
    shown_ = panel_texts(helper)
    for t in ("Linen Cloth", "Need 38 more", "Dropped by "):
        assert t in shown_, (t, shown_)
    item = panel(helper).mats.rows[1].item
    assert item.itemID == 2589
    item.GetScript(item, "OnEnter")(item)
    card = helper.ns.UI.HoverCard.frame
    assert card.IsShown(card) is True
    item.GetScript(item, "OnLeave")(item)
    assert card.IsShown(card) is False


def test_materials_show_the_seller_and_the_price(helper):
    helper.bags = {}
    helper.skill = 30
    open_window(helper)
    shown_ = panel_texts(helper)
    assert "Coarse Thread" in shown_ and "10c each" in shown_
    assert any(t.startswith("Sold by ") for t in shown_), shown_


def test_the_panel_grows_downward(helper):
    helper.bags = {2589: 999}
    open_window(helper)
    p = panel(helper)
    top, short = p.GetTop(p), p.GetHeight(p)
    helper.skill = 30                       # the next recipe has two materials
    helper.ns.State.Refresh()
    assert p.GetTop(p) == top and p.GetHeight(p) > short


def test_many_materials_are_capped_with_a_link_to_the_recipe(helper):
    helper.game(KnowsSpell=lambda s: s == 2963)
    helper.ns.UI.EnsureData()
    helper.lua.execute("""
        local ns = ...
        local mats = {}
        for i = 1, 10 do mats[#mats + 1] = 90000 + i; mats[#mats + 1] = 1 end
        ns.Data.recipes[2963].mats = mats
        ns.Data.recipes[2387].learn = 50
    """, helper.ns)
    G = g(helper)
    G.UIParent.SetSize(G.UIParent, 1366, 768)
    G.UIStub.MakeProfessionFrame()
    open_window(helper)
    shown_ = panel_texts(helper)
    rows = sum(1 for t in shown_ if t.startswith("Item 900"))
    assert 1 < rows < 10, shown_
    more = f"+{10 - rows} more: open the recipe"
    link = panel_link(helper, more, "recipe")
    p = panel(helper)
    assert p.GetBottom(p) >= 0
    link.Click(link)
    assert current(helper) == ("recipe", 2963)


def test_recipe_and_full_path_links_open_the_main_window(helper):
    open_window(helper)
    link = panel_link(helper, "Bolt of Linen Cloth", "recipe")
    link.Click(link)
    assert helper.ns.UI.frame.IsShown(helper.ns.UI.frame) is True
    assert current(helper) == ("recipe", 2963)
    b = panel_button(helper, "Full path")
    b.Click(b)
    assert current(helper) == ("profession", 197)
    assert "FULL PATH TO 300" in texts(helper), "the whole path, not the next steps again"
    helper.ns.UI.Open("profession", 171)
    helper.ns.UI.Open("profession", 197)
    assert "NEXT STEPS" in texts(helper), "opened another way: the short list"
    assert panel_shown(helper)


def test_next_recipe_is_a_link(helper):
    open_window(helper)
    link = panel_link(helper, "Linen Cloak", "recipe")
    link.Click(link)
    assert current(helper) == ("recipe", 2387)


def test_panel_sits_beside_the_profession_window(helper):
    pf = g(helper).UIStub.MakeProfessionFrame()
    open_window(helper)
    p = panel(helper)
    # anchored to it, so it follows when the window moves: see tests/test_helper_place.py
    assert p.GetLeft(p) == pf.GetRight(pf) + 8 and p.GetTop(p) == pf.GetTop(pf)


def test_panel_without_a_profession_frame_is_on_screen(helper):
    open_window(helper)
    p = panel(helper)
    assert p.GetLeft(p) >= 0 and p.GetRight(p) <= 1920 and p.GetBottom(p) >= 0 and p.GetTop(p) <= 1080


def test_dragged_panel_keeps_its_place(helper):
    g(helper).UIStub.MakeProfessionFrame()
    open_window(helper)
    p = panel(helper)
    p.GetScript(p, "OnDragStart")(p)
    assert p.moving is True
    p.ClearAllPoints(p)
    p.SetPoint(p, "TOPLEFT", g(helper).UIParent, "BOTTOMLEFT", 900, 700)
    p.GetScript(p, "OnDragStop")(p)
    pos = helper.ns.DB().helperPos
    assert (pos.x, pos.y) == (900, 700)
    close_window(helper)
    open_window(helper)
    point, rel, rel_point, x, y = p.GetPoint(p, 1)
    assert (point, rel_point, x, y) == ("TOPLEFT", "BOTTOMLEFT", 900, 700)
    helper.ns.DB().helperPos = helper.lua.table_from({"x": 5000, "y": -50})
    close_window(helper)
    open_window(helper)
    assert p.GetLeft(p) >= 0 and p.GetRight(p) <= 1920 and p.GetBottom(p) >= 0 and p.GetTop(p) <= 1080


def test_close_button_hides_until_the_window_opens_again(helper):
    open_window(helper)
    x = panel(helper).close
    x.Click(x)
    assert not panel_shown(helper)
    set_skill(helper, 5)
    helper.level = 11
    helper.ns.State.Refresh()
    assert not panel_shown(helper)
    close_window(helper)
    open_window(helper)
    assert panel_shown(helper)


def test_slash_helper_turns_it_off_and_on(helper):
    G = g(helper)
    open_window(helper)
    G.SlashCmdList.FOREVERCOMPENDIUM("helper")
    assert helper.ns.DB().helper is False and not panel_shown(helper)
    G.SlashCmdList.FOREVERCOMPENDIUM(" helper ")
    assert helper.ns.DB().helper is True and panel_shown(helper)
    assert list(G.WowStub.printed.values()) == ["Profession helper is off.", "Profession helper is on."]
    G.WowStub.printed = helper.lua.table()
    assert helper.ns.UI.frame is None or helper.ns.UI.frame.IsShown(helper.ns.UI.frame) is False


def test_refreshes_reuse_frames_and_the_path(helper):
    open_window(helper)
    G = g(helper)
    helper.lua.execute(PATH_SPY, helper.ns)
    frames = len(G.WowStub.frames)
    builds = helper.ns.ProfessionView._builds
    assert builds >= 1
    for n in (14, 16, 20):
        helper.bags = {2589: n}
        G.WowStub.Fire("BAG_UPDATE_DELAYED")            # bags alone: the state sees no change
        assert f"Need {50 - n} more" in panel_texts(helper), panel_texts(helper)
        helper.ns.State.Refresh()
    assert helper.ns.ProfessionView._builds == builds and G.PathBuilds == 0
    assert len(G.WowStub.frames) == frames
    # a new level can change what is within reach, so that (and only that) works the path out again
    helper.level += 1
    helper.ns.State.Refresh()
    assert helper.ns.ProfessionView._builds == builds + 1
    builds += 1
    helper.ns.State.Refresh()
    assert helper.ns.ProfessionView._builds == builds
    assert "Craft 10" in panel_texts(helper) and "You have enough for 10." in panel_texts(helper)
    assert "Need 30 more" in panel_texts(helper)


def test_nothing_is_built_while_the_window_is_closed(helper):
    helper.lua.execute("""
        local ns = ...
        HelperBuilds = 0
        local build = ns.HelperView.Build
        ns.HelperView.Build = function(...) HelperBuilds = HelperBuilds + 1; return build(...) end
    """, helper.ns)
    helper.lua.execute(PATH_SPY, helper.ns)
    G = g(helper)
    helper.ns.UI.EnsureData()
    for level in (11, 12):
        helper.level = level
        helper.skill += 1
        helper.ns.State.Refresh()
        G.WowStub.Fire("BAG_UPDATE_DELAYED")
    assert not panel_shown(helper)
    assert helper.ns.ProfessionView._builds == 0 and G.HelperBuilds == 0 and G.PathBuilds == 0
    open_window(helper)
    close_window(helper)
    builds = helper.ns.ProfessionView._builds
    helper.skill += 1
    helper.ns.State.Refresh()
    assert helper.ns.ProfessionView._builds == builds and not panel_shown(helper)


def test_unknown_or_unlearned_profession_keeps_the_panel_hidden(helper):
    open_window(helper, 999999)
    assert not panel_shown(helper)
    close_window(helper)
    open_window(helper, 171)                           # Alchemy: known to the pack, not learned
    assert not panel_shown(helper)


def test_helper_without_the_data_addon_stays_hidden(fc):
    fc.load_all(data_addon=False)
    open_window(fc)
    assert not panel_shown(fc)
    assert list(g(fc).WowStub.printed.values()) == []


# Fix 2: guards inside the click, the linked title, strata, gathering -------------------------

def test_click_after_switching_profession_does_not_craft(helper):
    open_window(helper)
    b = panel_button(helper, "Craft 6")
    g(helper).UIStub.openProfession = 171          # the game switched to Alchemy; no event yet
    b.Click(b)
    assert trade_calls(helper) == []
    assert helper.ns.State.Get().openProfession == 171   # the click refreshed the state
    assert not panel_shown(helper)                       # Alchemy is not learned: nothing to show


def test_click_when_the_live_skill_reached_the_step_end_does_not_craft(helper):
    open_window(helper)
    b = panel_button(helper, "Craft 6")
    helper.skill = 26                               # skilled up; the snapshot has not caught up
    b.Click(b)
    assert trade_calls(helper) == []
    shown_ = panel_texts(helper)
    assert "26 of 75" in shown_ and "Skill 26 to " in words(helper), shown_   # refreshed


def test_click_uses_the_live_skill_for_the_batch(helper):
    helper.bags = {2996: 99, 2320: 99}
    helper.skill = 36
    open_window(helper)
    b = panel_button(helper, "Craft 11")
    helper.skill = 37                               # one skill point the snapshot has not seen
    b.Click(b)
    assert trade_calls(helper) == ["CraftRecipe 2387 10"]


def test_title_profession_opens_its_page(helper):
    open_window(helper)
    shown_ = panel_texts(helper)
    assert "Tailoring" in shown_ and "1 of 75" in shown_
    link = panel_link(helper, "Tailoring", "profession")
    link.Click(link)
    assert current(helper) == ("profession", 197)


def test_panel_is_in_front_of_the_games_windows(helper):
    """Was MEDIUM, "like the game's own panels"; the owner found it half hidden behind the
    profession window, so it is one layer up now."""
    open_window(helper)
    p = panel(helper)
    assert p.GetFrameStrata(p) == "HIGH"


def test_trade_skill_list_update_refreshes_the_panel(helper):
    open_window(helper)
    assert "1 of 75" in panel_texts(helper)
    helper.skill = 26
    G = g(helper)
    G.WowStub.HoldTimers()
    G.WowStub.Fire("TRADE_SKILL_LIST_UPDATE")
    G.WowStub.RunTimers()
    assert "26 of 75" in panel_texts(helper)


@pytest.fixture
def miner(fc):
    fc.load_all(data_file="tests/fixtures/data_gather.lua")
    fc.skill = 60
    fc.game(BagCount=lambda i: 5, TotalCount=lambda i: 5, KnowsSpell=lambda s: True,
            Professions=lambda: fc.lua.table(
                fc.lua.table(skillLine=186, name="Mining", skill=fc.skill, max=75)))
    yield fc
    assert list(fc.lua.globals().WowStub.printed.values()) == []


def test_miner_with_nothing_to_smelt_is_told_to_gather(miner):
    open_window(miner, 186)
    shown_ = panel_texts(miner)
    assert "Nothing to make here" in shown_ and "Go and gather" in shown_, shown_
    assert not any(t.startswith("Craft ") for t in shown_)
    assert not any("trainer" in t for t in shown_), shown_
    b = panel_button(miner, "Where to gather")
    b.Click(b)
    assert current(miner) == ("profession", 186)


def test_miner_smelting_shows_a_craft_button(miner):
    miner.skill = 1
    open_window(miner, 186)
    shown_ = panel_texts(miner)
    assert "Craft 5" in shown_ and "Smelt Copper" in shown_ and "Then gather to raise your skill" in words(miner)
    b = panel_button(miner, "Where to gather")
    b.Click(b)
    assert current(miner) == ("profession", 186)


# Final fix, Critical 1: steps for recipes the character does not know ----------------------

@pytest.fixture
def alchemist(fc):
    fc.load_all(data_file="tests/fixtures/data_learn.lua")
    fc.known = {7183}
    fc.game(BagCount=lambda i: 50, TotalCount=lambda i: 50, KnowsSpell=lambda s: s in fc.known,
            Professions=lambda: fc.lua.table(
                fc.lua.table(skillLine=171, name="Alchemy", skill=60, max=75)))
    yield fc
    assert list(fc.lua.globals().WowStub.printed.values()) == []


def test_helper_for_an_unknown_recipe_has_no_craft_button(alchemist):
    open_window(alchemist, 171)
    shown_ = panel_texts(alchemist)
    assert "Minor Mana Potion" in shown_, shown_
    assert "Skill 60 to 75, orange: a point every time" in words(alchemist), shown_
    # on rows of its own, broken between words, with the trainer and the zone as links
    assert "Learn it first: Trainer, skill 25" in words(alchemist), shown_
    assert not any(t.startswith("Craft ") for t in shown_), shown_
    assert "You have enough" not in words(alchemist)
    assert trade_calls(alchemist) == []


def test_helper_shows_the_craft_button_once_the_recipe_is_learned(alchemist):
    open_window(alchemist, 171)
    alchemist.known.add(2331)
    G = g(alchemist)
    G.WowStub.HoldTimers()
    G.WowStub.Fire("NEW_RECIPE_LEARNED", 2331)
    G.WowStub.RunTimers()
    assert "Craft 15" in panel_texts(alchemist), panel_texts(alchemist)


def test_profession_page_unknown_step_links_the_trainer(alchemist):
    alchemist.ns.UI.Toggle()
    alchemist.ns.UI.Open("profession", 171)
    shown_ = texts(alchemist)
    assert "Learn it first: " in shown_, shown_
    trainer = alchemist.ns.RecipeView.Build(2331, alchemist.ns.State.Get()).learnTrainer
    name = alchemist.ns.Data.npcs[trainer.npc].name
    p = link_piece(alchemist, name, "npc")
    p.Click(p)
    assert current(alchemist) == ("npc", trainer.npc)


def test_one_node_is_not_one_nodes(wiki):
    wiki.lua.execute("FCData.mapGather[1429] = { 12, 41, 14, 1 }")
    wiki.ns.UI.Open("zone", 1429)
    shown = texts(wiki)
    assert "41 nodes" in shown and "1 node" in shown and "1 nodes" not in shown


def test_a_zone_page_says_when_its_list_is_shortened(wiki):
    wiki.ns.UI.Open("zone", 1429)
    assert not any("not listed" in t for t in texts(wiki))
    wiki.ns.Data.maps[1429].more = 51
    wiki.ns.UI.Refresh()
    assert "51 more creatures are recorded here and not listed." in texts(wiki)
    wiki.ns.Data.maps[1429].more = 1
    wiki.ns.UI.Refresh()
    assert "1 more creature is recorded here and not listed." in texts(wiki)


def test_zone_page_continent_is_a_link(wiki):
    wiki.ns.UI.Open("zone", 1431)
    p = link_piece(wiki, "Eastern Kingdoms", "zone")
    p.Click(p)
    assert current(wiki) == ("zone", 13)


# Final fix, Important 3: bags and learned recipes reach the open window ----------------------

@pytest.fixture
def bags(fc):
    fc.load_all()
    fc.bags = {2589: 0}
    fc.known = {2963, 2387}
    fc.game(BagCount=lambda i: fc.bags.get(i, 0), TotalCount=lambda i: fc.bags.get(i, 0),
            KnowsSpell=lambda s: s in fc.known,
            Professions=lambda: fc.lua.table(fc.lua.table(skillLine=197, name="Tailoring", skill=1, max=75)))
    fc.ns.UI.Toggle()
    yield fc
    assert list(fc.lua.globals().WowStub.printed.values()) == []


def fire_burst(fc, event, times=1):
    G = g(fc)
    G.WowStub.HoldTimers()
    for _ in range(times):
        G.WowStub.Fire(event)
    G.WowStub.RunTimers()


def count_page_draws(fc):
    fc.lua.execute("""
        local ns = ...
        PageDraws = 0
        local refresh = ns.UI.Refresh
        ns.UI.Refresh = function(...) PageDraws = PageDraws + 1; return refresh(...) end
    """, fc.ns)


def test_recipe_page_counts_follow_the_bags(bags):
    bags.ns.UI.Open("recipe", 2963)
    assert "0/2" in texts(bags)
    bags.bags[2589] = 40
    fire_burst(bags, "BAG_UPDATE_DELAYED")
    assert "40/2" in texts(bags) and "0/2" not in texts(bags)


def test_crafting_page_follows_the_bags_once_per_burst(bags):
    bags.bags[2589] = 40
    bags.ns.UI.Open("crafting")
    chip = button(bags, "Can make now")
    chip.Click(chip)
    assert "20x" in texts(bags)
    count_page_draws(bags)
    bags.bags[2589] = 0
    fire_burst(bags, "BAG_UPDATE_DELAYED", times=3)
    assert "20x" not in texts(bags)
    assert g(bags).PageDraws == 1


def test_learning_a_recipe_redraws_the_open_window(bags):
    bags.known = {2963}
    bags.ns.UI.Open("recipe", 2387)
    assert "Known" not in texts(bags)
    bags.known.add(2387)
    fire_burst(bags, "NEW_RECIPE_LEARNED")
    assert "Known" in texts(bags)


def test_nothing_redraws_while_the_window_is_closed(bags):
    bags.ns.UI.Open("recipe", 2963)
    bags.ns.UI.Toggle()                                   # closed
    count_page_draws(bags)
    G = g(bags)
    G.WowStub.HoldTimers()
    G.WowStub.Fire("BAG_UPDATE_DELAYED")
    G.WowStub.Fire("NEW_RECIPE_LEARNED")
    # the state refresh may be queued; nothing for the window
    G.WowStub.RunTimers()
    assert g(bags).PageDraws == 0


def test_gathering_node_name_links_its_item(prof):
    prof.lua.execute("""
        FCData.objs[4001] = { name = "Copper Vein" }
        FCData.items[4002] = { name = "Copper Vein", quality = 1 }
        FCData.sources[4002] = { nodes = { { obj = 4001, pct = 100 } }, zones = { { map = 1411, n = 30 } } }
    """)
    prof.ns.UI.Open("profession", 186)
    p = link_piece(prof, "Copper Vein", "item")
    p.Click(p)
    assert current(prof) == ("item", 4002)


# Final fix, Important 6: the recipe page shows the nearest trainer on the map -----------------

def test_recipe_learn_line_has_the_trainers_show_on_map(prof):
    prof.lua.execute(SPY_SHOW, prof.ns)
    UI = prof.ns.UI
    UI.Open("recipe", 2331)
    t = prof.ns.RecipeView.Build(2331, prof.ns.State.Get()).learnTrainer
    assert t is not None and t.map is not None
    name = prof.ns.Data.npcs[t.npc].name
    rows = [r for r in UI.PageFrame("recipe").list.rows.values()
            if r.IsShown(r) and r.links.IsShown(r.links) and r.mapButton.IsShown(r.mapButton)]
    assert len(rows) == 1, texts(prof)
    rows[0].mapButton.Click(rows[0].mapButton)
    assert map_shown(prof) == [f"{t.map} {t.x} {t.y} {name}"]
    p = link_piece(prof, name, "npc")
    p.Click(p)
    assert current(prof) == ("npc", t.npc)


# Final fix, small 1 and 2: the home page's empty sentence and search kind labels ---------------

def test_empty_favourites_sentence_stays_in_its_column(ui):
    UI = ui.ns.UI
    UI.Toggle()
    UI.Open("home")
    home = UI.PageFrame("home")
    empty, column = home.favourites.empty, home.favourites
    assert empty.IsShown(empty) is True
    assert empty.GetRight(empty) <= column.GetRight(column)
    assert empty.GetStringWidth(empty) <= column.GetWidth(column)


def test_search_results_label_creatures_and_zones(wiki):
    def notes(text):
        wiki.ns.UI.Search(text)
        return {(i.page, i.note) for i in wiki.ns.UI.PageFrame("search").list["items"].values()}
    assert ("npc", "Creature") in notes("Vendor")
    assert ("zone", "Zone") in notes("Duskwood")


# Final fix, small 9: /fc helper reset, and a mismatched click redraws the panel ----------------

def test_slash_helper_reset_attaches_the_panel_to_the_window_again(helper):
    G = g(helper)
    G.UIStub.MakeProfessionFrame()
    open_window(helper)
    p = panel(helper)
    helper.ns.DB().helperPos = helper.lua.table_from({"x": 900, "y": 700})
    helper.ns.UI.Helper.Refresh()
    assert p.GetPoint(p, 1)[2] == "BOTTOMLEFT"
    G.SlashCmdList.FOREVERCOMPENDIUM("helper reset")
    assert helper.ns.DB().helperPos is None and helper.ns.DB().helper is True
    pf = G.ProfessionsFrame
    assert p.GetLeft(p) == pf.GetRight(pf) + 8 and p.GetTop(p) == pf.GetTop(pf), "beside the window again"
    assert list(G.WowStub.printed.values()) == ["Profession helper position reset."]
    G.WowStub.printed = helper.lua.table()


def test_mismatched_click_redraws_the_panel_itself(helper):
    open_window(helper)
    helper.lua.execute("""
        local ns = ...
        HelperDraws = 0
        local refresh = ns.UI.Helper.Refresh
        ns.UI.Helper.Refresh = function(...) HelperDraws = HelperDraws + 1; return refresh(...) end
    """, helper.ns)
    b = panel_button(helper, "Craft 6")
    helper.skill = 26
    b.Click(b)
    assert trade_calls(helper) == [] and g(helper).HelperDraws == 1


# Repair of 2026-12: what a recipe asks for, and Back to a batch --------------------------------

def test_recipe_page_says_what_else_a_recipe_asks_for(prof):
    prof.lua.execute("""local d = FCData
      d.specs = { [10656] = "Dragonscale Leatherworking" }
      d.recipes[2331].spec, d.recipes[2331].favor = 10656, 45
      d.recipes[2331].place, d.recipes[2331].cooldown = "Alchemy Lab", 3600""")
    prof.ns.UI.Open("recipe", 2331)
    shown = texts(prof)
    at = shown.index("HOW YOU LEARN IT")
    assert "Needs Dragonscale Leatherworking" in shown[at:] and "Costs 45 Merchant's Favor" in shown[at:]
    make = shown.index("HOW YOU MAKE IT")
    assert shown[make + 1:make + 3] == ["Made at: Alchemy Lab", "Cooldown: 1 hour"] and make < at
    prof.ns.UI.Open("recipe", 2963)
    assert "HOW YOU MAKE IT" not in texts(prof)


def test_a_recipe_without_skill_points_draws_no_skill_ruler(prof):
    UI = prof.ns.UI
    UI.Open("recipe", 2331)
    ruler = UI.PageFrame("recipe").ruler
    assert ruler.IsShown(ruler)
    prof.lua.execute("FCData.recipes[2331].noSkill = true")
    UI.Refresh()
    assert not ruler.IsShown(ruler)
    assert "Making it gives no skill points" in texts(prof)


def test_back_to_a_component_keeps_its_number_of_crafts(craft):
    UI = craft.ns.UI
    UI.Open("recipe", 2387)
    UI.OpenComponent(2963, 12)
    f = UI.PageFrame("recipe")
    assert (f.recipeID, f.crafts) == (2963, 12)
    UI.Open("recipe", 2387)
    assert f.crafts == 1
    UI.Back()
    assert (f.recipeID, f.crafts) == (2963, 12)
    f.plus.Click(f.plus)
    UI.Open("recipe", 2387)
    UI.Back()
    assert f.crafts == 13, "a number set by hand comes back too"
    UI.Open("recipe", 2387)
    UI.Open("recipe", 2963)
    assert f.crafts == 1, "opened again from elsewhere it starts at one"

