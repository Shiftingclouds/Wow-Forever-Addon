"""The Settings page and the small conveniences added with it (2026-11-29, "add themes and
qol improvements"): everything that was a slash command to remember is a button here."""
import pytest


@pytest.fixture
def ui(fc):
    fc.load_all()
    fc.lua.globals().WowStub.Fire("PLAYER_LOGIN")
    return fc


def g(fc):
    return fc.lua.globals()


def printed(fc):
    return list(g(fc).WowStub.printed.values())


def settings(fc):
    fc.ns.UI.Open("settings")
    return fc.ns.UI.PageFrame("settings")


def tab(fc, name):
    page = fc.ns.UI.PageFrame("settings")
    b = next(b for b in page.tabs.values() if b.tab == name)
    b.Click(b)
    return page


def button(fc, page, text):
    b = g(fc).UIStub.FindButton(page, text)
    if b is None and page.tabs is not None:         # on another tab
        for t in list(page.tabs.values()):
            t.Click(t)
            b = g(fc).UIStub.FindButton(page, text)
            if b is not None:
                break
    assert b is not None, (text, list(g(fc).UIStub.Texts(page).values()))
    return b


def texts(fc, root):
    return list(g(fc).UIStub.Texts(root).values())


def test_the_foot_of_the_page_says_which_version_this_is(ui):
    from fc_tools import release
    page = settings(ui)
    assert page.source.text.startswith(f"Forever Compendium {release.current()}. Source: ")


# Getting there -----------------------------------------------------------------------------

def test_settings_is_the_last_entry_in_the_menu(ui):
    g(ui).SlashCmdList.FOREVERCOMPENDIUM("")
    labels = [b.label.text for b in ui.ns.UI.navButtons.values()]
    assert labels[-1] == "Settings" and labels[0] == "Suggested"
    ui.ns.UI.navButtons[len(labels)].scripts.OnClick(ui.ns.UI.navButtons[len(labels)], "LeftButton")
    assert ui.ns.UI.title.text == "Settings"
    assert not ui.ns.UI.starButton.IsShown(ui.ns.UI.starButton), "not something to favourite"
    assert [r.page for r in ui.ns.Nav.Recents().values()].count("settings") == 0


def test_slash_fc_settings_opens_it(ui):
    g(ui).SlashCmdList.FOREVERCOMPENDIUM(" Settings ")
    assert ui.ns.UI.title.text == "Settings" and ui.ns.UI.frame.IsShown(ui.ns.UI.frame)
    assert printed(ui) == []


# Themes --------------------------------------------------------------------------------------

def test_the_page_offers_every_theme_and_marks_the_one_in_use(ui):
    page = settings(ui)
    shown = texts(ui, page)
    assert "Theme" in shown
    for name in ("Night Sky", "Black Glass", "Warcraft Dark", "Slate", "Arcane", "High Contrast"):
        assert name in shown
    assert button(ui, page, "Night Sky").selected is True
    assert not button(ui, page, "Slate").selected
    assert ui.ns.Themes.night.note in shown, "one line saying what the theme in use is like"


def test_clicking_a_theme_switches_at_once(ui):
    page = settings(ui)
    button(ui, page, "Warcraft Dark").Click(button(ui, page, "Warcraft Dark"))
    assert ui.ns.Theme.current == "warcraft" and ui.ns.DB().theme == "warcraft"
    assert button(ui, page, "Warcraft Dark").selected is True
    assert not button(ui, page, "Night Sky").selected
    assert ui.ns.Themes.warcraft.note in texts(ui, page)
    assert printed(ui) == []


# Size ----------------------------------------------------------------------------------------

def test_size_buttons_scale_the_window_and_what_pops_out_of_it(ui):
    page = settings(ui)
    assert "Size" in texts(ui, page)
    assert button(ui, page, "100%").selected is True
    b = button(ui, page, "125%")
    b.Click(b)
    assert ui.ns.UI.frame.scale == 1.25
    assert ui.ns.DB().window.scale == 1.25
    assert button(ui, page, "125%").selected is True and not button(ui, page, "100%").selected
    ui.ns.UI.HoverCard.Show(ui.ns.UI.frame, 2589)
    assert ui.ns.UI.HoverCard.frame.scale == 1.25
    ui.ns.UI.ShowLink("https://www.wowhead.com/forever/item=2589")
    assert g(ui).ForeverCompendiumLinkBox.scale == 1.25


def test_the_size_says_what_it_applies_to(ui):
    ui.ns.UI.Open("settings")
    said = texts(ui, ui.ns.UI.PageFrame("settings"))
    assert {"The window", "Pop-ups and helper", "Dungeon guide", "Town checklist"} <= set(said)


def test_a_size_saved_by_hand_shows_no_button_as_chosen_but_is_kept(ui):
    ui.ns.DB().window.scale = 1.4
    page = settings(ui)
    for label in ("90%", "100%", "110%", "125%"):       # the first line of sizes is the window's
        assert not button(ui, page, label).selected
    assert ui.ns.UI.Scale() == 1.4


# Options -------------------------------------------------------------------------------------

@pytest.mark.parametrize("label,key,on_by_default", [
    ("Profession helper", "helper", True),
    ("Dungeon guide", "dungeonGuide", True),
    ("Copy Wowhead addresses straight to the clipboard", "copyDirect", False),
])
def test_an_option_is_one_click(ui, label, key, on_by_default):
    page = settings(ui)
    first, second = (": on", ": off") if on_by_default else (": off", ": on")
    b = button(ui, page, label + first)
    assert b.selected is on_by_default
    b.Click(b)
    b = button(ui, page, label + second)
    assert b.selected is (not on_by_default)
    assert ui.ns.DB()[key] is (not on_by_default)
    b.Click(b)
    assert button(ui, page, label + first) is not None
    assert ui.ns.DB()[key] is on_by_default
    assert printed(ui) == [], "the button shows the change; chat stays quiet"


def test_the_minimap_button_option(ui):
    page = settings(ui)
    b = button(ui, page, "Minimap button: on")
    b.Click(b)
    assert ui.ns.DB().minimapHidden is True
    assert button(ui, page, "Minimap button: off").selected is False


@pytest.mark.parametrize("command,before,after", [
    ("helper", "Profession helper: on", "Profession helper: off"),
    ("dungeon", "Dungeon guide: on", "Dungeon guide: off"),
    ("copy", "Copy Wowhead addresses straight to the clipboard: off",
     "Copy Wowhead addresses straight to the clipboard: on"),
    ("minimap", "Minimap button: on", "Minimap button: off"),
])
def test_options_follow_what_a_slash_command_changed(ui, command, before, after):
    page = settings(ui)
    assert button(ui, page, before) is not None
    g(ui).SlashCmdList.FOREVERCOMPENDIUM(command)
    assert after in texts(ui, page) and before not in texts(ui, page)


def test_a_slash_command_does_not_open_the_window(ui):
    for command in ("helper", "dungeon", "copy", "minimap"):
        g(ui).SlashCmdList.FOREVERCOMPENDIUM(command)
    assert ui.ns.UI.frame is None


def test_reset_buttons(ui):
    db = ui.ns.DB()
    db.helperPos = ui.lua.table_from({"x": 10, "y": 20})
    db.window.x, db.window.y = 30, 400
    page = settings(ui)
    b = button(ui, page, "Reset helper position")
    b.Click(b)
    assert ui.ns.DB().helperPos is None
    b = button(ui, page, "Reset window position and size")
    b.Click(b)
    assert ui.ns.DB().window.x is None and ui.ns.DB().window.y is None
    point = ui.ns.UI.frame.points[1]
    assert (point[1], point[3]) == ("CENTER", "CENTER")


def test_reset_window_position_and_size_also_goes_back_to_100_percent(ui):
    page = settings(ui)
    b = button(ui, page, "125%")
    b.Click(b)
    ui.ns.UI.HoverCard.Show(ui.ns.UI.frame, 2589)
    b = button(ui, page, "Reset window position and size")
    b.Click(b)
    w = ui.ns.DB().window
    assert ui.ns.UI.Scale() == 1 and ui.ns.UI.frame.scale == 1 and ui.ns.UI.HoverCard.frame.scale == 1
    assert (w.x, w.y, w.w, w.h) == (None, None, None, None)
    assert ui.ns.UI.frame.points[1][1] == "CENTER"
    assert button(ui, page, "100%").selected is True and not button(ui, page, "125%").selected


def test_the_corner_of_a_window_that_was_never_dragged_stays_when_it_grows(ui):
    page = settings(ui)
    frame = ui.ns.UI.frame
    left, top = frame.GetLeft(frame), frame.GetTop(frame)
    b = button(ui, page, "110%")
    b.Click(b)
    point, _, _, x, y = frame.GetPoint(frame, 1)
    assert point == "TOPLEFT"
    # the offsets count in the window's own, bigger units
    assert (round(x * 1.1, 3), round(y * 1.1, 3)) == (round(left, 3), round(top, 3))


# Slash commands ---------------------------------------------------------------------------------

def test_slash_fc_theme_takes_a_name(ui):
    slash = g(ui).SlashCmdList.FOREVERCOMPENDIUM
    slash("theme slate")
    assert ui.ns.Theme.current == "slate" and printed(ui)[-1] == "Theme: Slate."
    slash("theme High Contrast")
    assert ui.ns.Theme.current == "contrast" and printed(ui)[-1] == "Theme: High Contrast."
    slash("theme war")
    assert ui.ns.Theme.current == "warcraft", "the start of a name is enough"
    slash("theme purple")
    assert ui.ns.Theme.current == "warcraft", "unknown: nothing changes"
    assert printed(ui)[-1] == "Themes: Night Sky, Black Glass, Warcraft Dark, Slate, Arcane, High Contrast. Type /fc theme and a name."


def test_slash_fc_theme_alone_opens_settings(ui):
    g(ui).SlashCmdList.FOREVERCOMPENDIUM("theme")
    assert ui.ns.UI.title.text == "Settings"


@pytest.mark.parametrize("typed", ["help", "?", " Help "])
def test_slash_fc_help_lists_the_commands(ui, typed):
    g(ui).SlashCmdList.FOREVERCOMPENDIUM(typed)
    lines = printed(ui)
    assert lines[0] == "Forever Compendium " + ui.ns.VERSION
    joined = "\n".join(lines)
    for command in ("/fc", "/fc <text>", "/fc settings", "/fc theme <name>", "/fc helper", "/fc dungeon",
                    "/fc minimap", "/fc copy", "/fc help"):
        assert any(line.startswith(command + " ") for line in lines[1:]), (command, joined)
    assert all(cmd in joined for cmd in ("/fc farm", "/fc gold", "/fc lost", "/fc level"))
    assert len(lines) <= 12


# Shift-click links an item in chat ---------------------------------------------------------------

@pytest.fixture
def shift(ui):
    ui.game(ItemLink=lambda item: "|Hitem:%d|h[Thing]|h" % item)
    g(ui).UIStub.shift = True
    g(ui).SlashCmdList.FOREVERCOMPENDIUM("")
    return ui


def item_button(fc):
    return fc.lua.execute("local ns = ...; return ns.Widgets.ItemButton(ns.UI.content, 2589)", fc.ns)


def test_shift_click_on_an_item_puts_its_link_in_the_chat_box(shift):
    g(shift).UIStub.chatOpen = True
    b = item_button(shift)
    before = shift.ns.UI.Current()
    b.Click(b, "LeftButton")
    assert list(g(shift).UIStub.chatLinks.values()) == ["|Hitem:2589|h[Thing]|h"]
    assert shift.ns.UI.Current() == before, "it links; it does not also open the item's page"


def test_shift_click_with_no_chat_box_open_says_what_to_do(shift):
    g(shift).UIStub.chatOpen = False
    g(shift).WowStub.HoldTimers()        # the notice is taken down again after a few seconds
    b = item_button(shift)
    b.Click(b, "LeftButton")
    assert shift.ns.UI.wowheadHint.text == "Open the chat box first, then Shift-click the item."
    assert printed(shift) == []


def test_a_plain_click_still_opens_the_item(shift):
    g(shift).UIStub.shift = False
    b = item_button(shift)
    b.Click(b, "LeftButton")
    assert tuple(shift.ns.UI.Current()) == ("item", 2589)
    assert g(shift).UIStub.chatLinks is None or list(g(shift).UIStub.chatLinks.values()) == []


def test_shift_click_works_on_item_names_inside_a_line_of_links(shift):
    g(shift).UIStub.chatOpen = True
    line = shift.lua.execute("""
        local ns = ...
        return ns.Widgets.LinkText(ns.UI.content, { { text = "Linen Cloth", page = "item", id = 2589 },
            { text = "Tailoring", page = "profession", id = 197 } })""", shift.ns)
    line.pieces[1].Click(line.pieces[1], "LeftButton")
    assert list(g(shift).UIStub.chatLinks.values()) == ["|Hitem:2589|h[Thing]|h"]
    line.pieces[2].Click(line.pieces[2], "LeftButton")
    assert tuple(shift.ns.UI.Current()) == ("profession", 197), "only items have a chat link"


def list_row(fc, page, id):
    """A row of the list the search results, favourites and recents use."""
    return fc.lua.execute("""
        local ns, page, id = ...
        local list = ns.List.Links(ns.UI.content)
        list:SetSize(400, 200)
        list:SetItems({ { text = "Thing", page = page, id = id } })
        return list.rows[1]""", fc.ns, page, id)


def test_shift_click_works_on_rows_of_search_results(shift):
    g(shift).UIStub.chatOpen = True
    before = shift.ns.UI.Current()
    row = list_row(shift, "item", 2589)
    row.Click(row, "LeftButton")
    assert list(g(shift).UIStub.chatLinks.values()) == ["|Hitem:2589|h[Thing]|h"]
    assert shift.ns.UI.Current() == before, "it links; it does not also open the item's page"
    row = list_row(shift, "profession", 197)
    row.Click(row, "LeftButton")
    assert tuple(shift.ns.UI.Current()) == ("profession", 197), "only items have a chat link"


def test_with_the_window_closed_chat_says_what_a_shift_click_needs(shift):
    """The profession helper's items can be clicked while the window is closed or was never opened."""
    g(shift).UIStub.chatOpen = False
    b = item_button(shift)
    shift.ns.UI.Toggle()
    b.Click(b, "LeftButton")
    assert printed(shift) == ["Open the chat box first, then Shift-click the item."]


# /fc with a linked item or a short word -------------------------------------------------------------

@pytest.mark.parametrize("typed", [
    "|cffffffff|Hitem:2589::::::::40:::::|h[Linen Cloth]|h|r",
    "|cnIQ1:|Hitem:2589::::::::40:::::|h[Linen Cloth]|h|r",
    "|Hitem:2589|h[Linen Cloth]|h",
    "  |cffffffff|Hitem:2589::::::::40:::::|h[Linen Cloth]|h|r ",
])
def test_slash_fc_with_a_linked_item_searches_for_its_name(ui, typed):
    g(ui).SlashCmdList.FOREVERCOMPENDIUM(typed)
    assert ui.ns.UI.searchBox.GetText(ui.ns.UI.searchBox) == "Linen Cloth"
    assert tuple(ui.ns.UI.Current()) == ("search", "Linen Cloth")
    assert "Linen Cloth" in texts(ui, ui.ns.UI.PageFrame("search"))


@pytest.mark.parametrize("typed", ["e", "e.", "!"])
def test_slash_fc_with_one_letter_says_that_it_needs_two(ui, typed):
    g(ui).WowStub.HoldTimers()           # the notice is taken down again after a few seconds
    g(ui).SlashCmdList.FOREVERCOMPENDIUM(typed)
    assert ui.ns.UI.frame.IsShown(ui.ns.UI.frame) and ui.ns.UI.title.text == "Suggested"
    assert ui.ns.UI.wowheadHint.text == "Type at least two letters to search."


def test_slash_fc_with_one_letter_does_not_leave_older_results_under_it(ui):
    g(ui).WowStub.HoldTimers()
    slash = g(ui).SlashCmdList.FOREVERCOMPENDIUM
    slash("linen")
    slash("e")
    assert ui.ns.UI.Current() == "home" or tuple(ui.ns.UI.Current()) == ("home",)
    assert ui.ns.UI.wowheadHint.text == "Type at least two letters to search."


@pytest.mark.parametrize("last, says", [
    (None, []), ("0.0.1", ["Forever Compendium is now version {}."])], ids=["first install", "after an update"])
def test_a_new_version_says_so_once(fc, last, says):
    fc.load_all()
    G = g(fc)
    if last: fc.ns.DB().lastVersion = last
    G.WowStub.Fire("PLAYER_LOGIN")
    G.WowStub.Fire("PLAYER_LOGIN")
    assert printed(fc) == [line.format(fc.ns.VERSION) for line in says]
