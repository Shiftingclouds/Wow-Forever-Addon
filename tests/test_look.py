"""The black glass look: the building blocks in UI/Widgets.lua.

Driven through tests/lua/uistub.lua. The stub proves the addon picks the right
image, colour and size; whether the game draws them cleanly is the owner's
in-game check."""
import pytest

from letters import unfold


@pytest.fixture
def ui(fc):
    fc.load_all()
    yield fc
    assert list(fc.lua.globals().WowStub.printed.values()) == []


def run(fc, code):
    return fc.lua.execute("local ns = ...\n" + code, fc.ns)


def rgba(fc, name):
    return [round(v, 3) for v in fc.ns.Theme.color[name].values()]


def colour(c):
    return [round(v, 3) for v in c.values()]


# Rounded shapes ---------------------------------------------------------------------

def test_a_rounded_shape_stretches_its_images_and_takes_theme_colours(ui):
    s = run(ui, """
        local f = CreateFrame("Frame", nil, UIParent)
        return ns.Widgets.Rounded(f, "card", "panel", "edgeTop")""")
    tex = ui.ns.Theme.texture
    assert s.rounded is True
    assert (s.fill.texture, s.line.texture) == (tex.fill8, tex.line8)
    assert list(s.fill.slice.values()) == [8, 8, 8, 8] and list(s.line.slice.values()) == [8, 8, 8, 8]
    assert colour(s.fill.color) == rgba(ui, "panel") and colour(s.line.color) == rgba(ui, "edgeTop")


def test_the_window_rim_keeps_its_own_colours(ui):
    s = run(ui, """
        local f = CreateFrame("Frame", nil, UIParent)
        return ns.Widgets.Rounded(f, "window", "bg")""")
    assert s.line.texture == ui.ns.Theme.texture.rim11
    assert colour(s.line.color) == [1, 1, 1, 1], "the steel gradient is baked in, not tinted"
    assert colour(s.fill.color) == rgba(ui, "bg")


def test_a_shape_can_be_recoloured(ui):
    s = run(ui, """
        local f = CreateFrame("Frame", nil, UIParent)
        local s = ns.Widgets.Rounded(f, "button", "btn", "btnBorder")
        s:Color("btnHover", "btnBorderHover")
        return s""")
    assert colour(s.fill.color) == rgba(ui, "btnHover") and colour(s.line.color) == rgba(ui, "btnBorderHover")


def test_an_image_that_does_not_load_falls_back_to_square_corners(ui):
    tex = ui.ns.Theme.texture
    missing = ui.lua.globals().UIStub.missingTextures
    missing[tex.fill8], missing[tex.line8] = True, True
    s = run(ui, """
        local f = CreateFrame("Frame", nil, UIParent)
        local s = ns.Widgets.Rounded(f, "card", "panel", "edgeTop")
        s:Color("panel", "border")
        return s""")
    assert s.rounded is False
    assert s.fill.texture == tex.flat and s.fill.slice is None
    assert s.line is None and len(list(s.edges.values())) == 4
    for edge in s.edges.values():
        assert edge.texture == tex.flat and colour(edge.color) == rgba(ui, "border")


def test_a_half_card_falls_back_without_a_line_on_its_open_side(ui):
    tex = ui.ns.Theme.texture
    ui.lua.globals().UIStub.missingTextures[tex.top8line] = True
    s = run(ui, """
        local f = CreateFrame("Frame", nil, UIParent)
        return ns.Widgets.Rounded(f, "cardTop", "panel", "edgeTop")""")
    assert len(list(s.edges.values())) == 3
    assert "bottom" not in set(s.edges.keys())


def test_a_client_without_stretchable_images_falls_back_too(ui):
    ui.lua.globals().UIStub.TextureMethods.SetTextureSliceMargins = None
    s = run(ui, """
        local f = CreateFrame("Frame", nil, UIParent)
        return ns.Widgets.Rounded(f, "card", "panel", "edgeTop")""")
    assert s.rounded is False and s.fill.texture == ui.ns.Theme.texture.flat
    assert len(list(s.edges.values())) == 4


# Fonts -----------------------------------------------------------------------------

def test_text_uses_the_bundled_font(ui):
    fs = run(ui, """return ns.Widgets.Text(UIParent, "hello")""")
    assert fs.font[1] == ui.ns.Theme.font.body and fs.font[2] == 13


def test_a_font_that_does_not_load_falls_back_to_the_games_font(ui):
    ui.lua.globals().UIStub.missingFonts[ui.ns.Theme.font.body] = True
    fs = run(ui, """return ns.Widgets.Text(UIParent, "hello")""")
    assert fs.font[1] == "Fonts\\FRIZQT__.TTF" and fs.text == "hello"


# Buttons ---------------------------------------------------------------------------

def test_a_plain_button_is_dark_glass_and_brightens_under_the_mouse(ui):
    b = run(ui, """return ns.Widgets.Button(UIParent, "Back")""")
    assert b.shape.fill.texture == ui.ns.Theme.texture.fill5
    assert colour(b.shape.fill.color) == rgba(ui, "btn") and colour(b.shape.line.color) == rgba(ui, "btnBorder")
    b.GetScript(b, "OnEnter")(b)
    assert colour(b.shape.fill.color) == rgba(ui, "btnHover") and colour(b.shape.line.color) == rgba(ui, "btnBorderHover")
    b.GetScript(b, "OnLeave")(b)
    assert colour(b.shape.fill.color) == rgba(ui, "btn") and colour(b.shape.line.color) == rgba(ui, "btnBorder")


def test_a_selected_button_is_outlined_in_the_accent_colour(ui):
    b = run(ui, """
        local b = ns.Widgets.Button(UIParent, "Trainers")
        b:MarkSelected(true)
        return b""")
    assert colour(b.shape.line.color) == rgba(ui, "accent") and colour(b.label.textColor) == rgba(ui, "accent")
    b.GetScript(b, "OnEnter")(b)
    b.GetScript(b, "OnLeave")(b)
    assert colour(b.shape.line.color) == rgba(ui, "accent"), "still selected after the mouse leaves"


def test_a_small_button_is_fully_rounded(ui):
    b = run(ui, """return ns.Widgets.Chip(UIParent, "Show on map")""")
    assert b.shape.fill.texture == ui.ns.Theme.texture.fill9
    assert colour(b.shape.fill.color) == rgba(ui, "clear") and colour(b.shape.line.color) == rgba(ui, "border")


def test_a_menu_button_has_no_outline_and_a_soft_highlight_when_chosen(ui):
    b = run(ui, """return ns.Widgets.NavButton(UIParent, "Crafting")""")
    assert b.shape.line is None
    assert colour(b.shape.fill.color) == rgba(ui, "clear") and colour(b.label.textColor) == rgba(ui, "textDim")
    b.MarkSelected(b, True)
    assert colour(b.shape.fill.color) == rgba(ui, "selected") and colour(b.label.textColor) == rgba(ui, "white")


def test_the_main_action_is_the_games_red_button(ui):
    b = run(ui, """
        Clicked = 0
        local b = ns.Widgets.RedButton(UIParent, "Pin", function() Clicked = Clicked + 1 end)
        b:SetLabel("Unpin")
        return b""")
    assert b.template == "UIPanelButtonTemplate"
    assert b.GetText(b) == "Unpin" and b.label.GetText(b.label) == "Unpin"
    assert b.GetWidth(b) >= 5 * 7 + 2 * ui.ns.Theme.space.m, "wide enough for its text"
    assert b.GetHeight(b) == ui.ns.Theme.layout.button
    b.Click(b)
    assert ui.lua.globals().Clicked == 1
    ui.lua.globals().RedB = b
    assert ui.lua.eval('UIStub.FindButton(UIParent, "Unpin") == RedB') is True


# Tags ------------------------------------------------------------------------------

def test_a_tag_is_green_when_there_is_enough_and_red_when_short(ui):
    t = run(ui, """
        local t = ns.Widgets.Tag(UIParent)
        t:Set("14/6", true)
        return t""")
    assert t.label.GetText(t.label) == "14/6" and t.label.font[1] == ui.ns.Theme.font.strong
    assert colour(t.label.textColor) == rgba(ui, "good")
    assert colour(t.shape.fill.color) == rgba(ui, "okFill") and colour(t.shape.line.color) == rgba(ui, "okLine")
    assert (t.GetWidth(t), t.GetHeight(t)) == (ui.ns.Theme.layout.tagWidth, ui.ns.Theme.layout.tag)
    t.Set(t, "0/2", False)
    assert colour(t.label.textColor) == rgba(ui, "bad")
    assert colour(t.shape.fill.color) == rgba(ui, "shortFill") and colour(t.shape.line.color) == rgba(ui, "shortLine")


def test_a_tag_grows_for_long_text_and_never_shrinks_below_its_column(ui):
    t = run(ui, """
        local t = ns.Widgets.Tag(UIParent)
        t:Set("0/6 (+6 in bank)", false)
        return t""")
    assert t.GetWidth(t) == 16 * 7 + 2 * ui.ns.Theme.space.s
    t.Set(t, "1/1", True)
    assert t.GetWidth(t) == ui.ns.Theme.layout.tagWidth


# Skill ruler -----------------------------------------------------------------------

RULER = """
    local r = ns.Widgets.SkillRuler(UIParent)
    r:Set({ orange = 85, yellow = 115, green = 130, grey = 145 }, %s)
    return r"""


def test_the_skill_ruler_scales_its_colours_and_marks_your_skill(ui):
    r = run(ui, RULER % "112")
    assert r.IsShown(r) is True
    # 85..160 (grey plus a 15 point tail) across 150 pixels: 2 pixels a point
    assert [s.GetWidth(s) for s in r.segments.values()] == [60, 30, 30, 30]
    assert [colour(s.color) for s in r.segments.values()] == [rgba(ui, n) for n in ("orange", "yellow", "green", "grey")]
    assert [n.GetText(n) for n in r.numbers.values()] == ["85", "115", "130", "145"]
    assert r.caption.GetText(r.caption) == "your skill 112"
    assert r.marker.IsShown(r.marker) is True and r.marker.GetLeft(r.marker) - r.bar.GetLeft(r.bar) == 54


def test_the_ruler_keeps_the_marker_on_the_bar(ui):
    low, high = run(ui, RULER % "20"), run(ui, RULER % "300")
    assert low.marker.GetLeft(low.marker) - low.bar.GetLeft(low.bar) == 0
    assert high.marker.GetLeft(high.marker) - high.bar.GetLeft(high.bar) == 150 - ui.ns.Theme.layout.rulerMark


def test_the_ruler_without_your_skill_shows_no_marker(ui):
    r = run(ui, RULER % "nil")
    assert r.marker.IsShown(r.marker) is False and r.caption.GetText(r.caption) == ""


def test_the_ruler_hides_when_a_skill_number_is_not_recorded(ui):
    r = run(ui, """
        local r = ns.Widgets.SkillRuler(UIParent)
        r:Set({ orange = 85, yellow = 115 }, 100)
        return r""")
    assert r.IsShown(r) is False


# Lists: sections drawn as cards, materials with count tags ---------------------------

ENTRIES = """
    ns.UI.EnsureData()
    local f = CreateFrame("Frame", nil, UIParent)
    f:SetSize(600, 400)
    local list = ns.List.Entries(f)
    list:SetAllPoints(f)
    list:SetItems({
        { kind = "text", text = "before any heading" },
        { kind = "heading", text = "YOU NEED" },
        { kind = "material", need = 2, item = 5498, haveText = "0/2", enough = false, parts = { { text = "Dropped" } } },
        { kind = "material", need = 6, item = 2841, haveText = "14/6", enough = true, parts = { { text = "Made" } } },
        { kind = "heading", text = "HOW YOU LEARN IT" },
        { kind = "text", text = "Trainer" },
    })
    return list"""


def seg_shown(row):
    return {"top": row.top.fill.IsShown(row.top.fill), "mid": row.mid.IsShown(row.mid),
            "bottom": row.bottom.fill.IsShown(row.bottom.fill)}


def test_a_section_is_drawn_as_a_card_row_by_row(ui):
    rows = list(run(ui, ENTRIES).rows.values())
    assert [r.segment for r in rows] == [None, "top", "mid", "bottom", "top", "bottom"]
    assert seg_shown(rows[0]) == {"top": False, "mid": False, "bottom": False}
    assert seg_shown(rows[1]) == {"top": True, "mid": False, "bottom": False}
    assert seg_shown(rows[2]) == {"top": False, "mid": True, "bottom": False}
    assert seg_shown(rows[3]) == {"top": False, "mid": False, "bottom": True}
    assert rows[2].midLeft.IsShown(rows[2].midLeft) and rows[2].midRight.IsShown(rows[2].midRight)
    assert not rows[3].midLeft.IsShown(rows[3].midLeft)


def test_cards_are_separated_by_a_gap_above_each_heading(ui):
    rows = list(run(ui, ENTRIES).rows.values())
    T = ui.ns.Theme
    top = rows[1].top.fill
    assert top.GetHeight(top) == T.rowHeight - T.layout.cardGap
    assert rows[1].heading.GetText(rows[1].heading) == "YOU NEED"
    assert colour(rows[1].heading.textColor) == rgba(ui, "textDim")


def test_a_material_row_leads_with_its_count_tag(ui):
    rows = list(run(ui, ENTRIES).rows.values())
    short, enough = rows[2], rows[3]
    assert short.tag.IsShown(short.tag) and short.tag.label.GetText(short.tag.label) == "0/2"
    assert colour(short.tag.label.textColor) == rgba(ui, "bad")
    assert enough.tag.label.GetText(enough.tag.label) == "14/6"
    assert colour(enough.tag.label.textColor) == rgba(ui, "good")
    assert short.tag.GetLeft(short.tag) < short.matItem.GetLeft(short.matItem), "the tag comes first"
    assert short.needText is None, "the separate need column is gone: the tag carries it"
    assert not rows[1].tag.IsShown(rows[1].tag) and not rows[5].tag.IsShown(rows[5].tag)


def test_a_missing_material_gets_a_red_edge(ui):
    rows = list(run(ui, ENTRIES).rows.values())
    short, enough = rows[2], rows[3]
    assert short.miss.IsShown(short.miss) and short.missEdge.IsShown(short.missEdge)
    assert colour(short.missEdge.color) == rgba(ui, "bad") and colour(short.miss.color) == rgba(ui, "missFill")
    assert short.missEdge.GetWidth(short.missEdge) == ui.ns.Theme.layout.missEdge
    assert not enough.miss.IsShown(enough.miss) and not enough.missEdge.IsShown(enough.missEdge)
    assert not rows[5].miss.IsShown(rows[5].miss)


def test_rows_refilled_by_scrolling_take_their_new_place_in_the_card(ui):
    lst = run(ui, ENTRIES)
    lst.SetItems(lst, ui.lua.eval('{ { kind = "heading", text = "ONLY" }, { kind = "text", text = "one" } }'))
    rows = list(lst.rows.values())
    assert [r.segment for r in rows[:2]] == ["top", "bottom"]
    assert seg_shown(rows[1]) == {"top": False, "mid": False, "bottom": True}
    assert not rows[1].miss.IsShown(rows[1].miss)


def test_an_entity_page_header_is_a_card(ui):
    f = run(ui, """
        local f = ns.List.Page(UIParent)
        f:SetSize(600, 400)
        return f""")
    T = ui.ns.Theme
    assert f.header.shape.fill.texture == T.texture.fill8
    assert colour(f.header.shape.line.color) == rgba(ui, "edgeTop")
    first = f.lines[1]
    assert f.header.GetTop(f.header) - first.GetTop(first) == T.layout.cardPad, "text sits inside the card"


# The window -------------------------------------------------------------------------

@pytest.fixture
def win(fc):
    fc.load_all()
    fc.game(Level=lambda: 12,
            Zone=lambda: fc.lua.table_from({"map": 1429, "name": "Elwynn Forest", "subzone": "Goldshire"}),
            BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False,
            Professions=lambda: fc.lua.table(fc.lua.table(skillLine=197, name="Tailoring", skill=30, max=75)))
    fc.ns.UI.Toggle()
    yield fc
    assert list(fc.lua.globals().WowStub.printed.values()) == []


def test_the_window_is_solid_black_inside_a_metal_rim(win):
    UI, T = win.ns.UI, win.ns.Theme
    assert UI.frame.shape.fill.texture == T.texture.fill11 and colour(UI.frame.shape.fill.color) == rgba(win, "bg")
    assert UI.frame.shape.line.texture == T.texture.rim11
    assert rgba(win, "bg")[3] == 1, "solid: the game does not show through"


def test_the_title_bar_has_no_fill_and_a_bright_hairline_under_it(win):
    UI, T = win.ns.UI, win.ns.Theme
    bar = UI.titleBar
    assert bar.shape is None, "nothing drawn across the bar"
    assert bar.hairline.texture == T.texture.hairline and colour(bar.hairline.color) == rgba(win, "hairline")
    assert bar.hairline.GetHeight(bar.hairline) == T.layout.border
    assert bar.hairline.GetBottom(bar.hairline) == bar.GetBottom(bar)
    assert UI.name.GetText(UI.name) == "FOREVER COMPENDIUM"
    win.ns.Widgets.SetTheme("glass")
    assert colour(bar.hairline.color) == [1, 1, 1, 0.42]


def test_a_missing_hairline_image_becomes_a_plain_divider(fc):
    fc.load_all()
    fc.lua.globals().UIStub.missingTextures[fc.ns.Theme.texture.hairline] = True
    fc.ns.UI.Toggle()
    bar = fc.ns.UI.titleBar
    assert bar.hairline.texture == fc.ns.Theme.texture.flat and colour(bar.hairline.color) == rgba(fc, "border")


def test_the_chosen_menu_entry_has_the_soft_highlight(win):
    UI = win.ns.UI
    UI.Open("crafting")
    by_page = {b.page: b for b in UI.navButtons.values()}
    assert colour(by_page["crafting"].shape.fill.color) == rgba(win, "selected")
    assert colour(by_page["home"].shape.fill.color) == rgba(win, "clear")
    assert by_page["home"].shape.line is None
    assert UI.nav.shape is None and UI.nav.divider.GetWidth(UI.nav.divider) == win.ns.Theme.layout.border


def test_where_you_are_is_a_status_bar_along_the_bottom(win):
    UI = win.ns.UI
    assert UI.strip.IsShown(UI.strip) is True
    assert UI.strip.GetTop(UI.strip) <= UI.content.GetBottom(UI.content), "below the page, not above it"
    assert UI.strip.GetLeft(UI.strip) >= UI.nav.GetRight(UI.nav)
    assert UI.wowheadButton.GetLeft(UI.wowheadButton) >= UI.strip.GetRight(UI.strip), "Wowhead at its right end"


def test_the_page_starts_right_under_its_title(win):
    UI, S = win.ns.UI, win.ns.Theme.space
    assert UI.header.GetBottom(UI.header) - UI.content.GetTop(UI.content) == S.xs


def test_there_is_no_row_of_suggestion_buttons(win):
    UI = win.ns.UI
    assert UI.suggestRow is None and UI.SuggestRow is None
    UI.Open("home")
    home = UI.PageFrame("home")
    assert [c.label.GetText(c.label) for c in home.cards.values() if c.IsShown(c)] == ["Tailoring 30 · next steps"]


def test_the_data_source_sits_under_the_menu(win):
    UI = win.ns.UI
    assert UI.footer.GetText(UI.footer) == win.ns.Recipes.Footer()
    assert UI.footer.GetLeft(UI.footer) >= UI.nav.GetLeft(UI.nav) and UI.footer.GetRight(UI.footer) <= UI.nav.GetRight(UI.nav)
    assert UI.footer.wordWrap is True
    last = max(UI.navButtons.values(), key=lambda b: -b.GetBottom(b))
    assert UI.footer.GetTop(UI.footer) < last.GetBottom(last)


def test_the_search_box_is_rounded(win):
    box = win.ns.UI.searchBox
    assert box.shape.fill.texture == win.ns.Theme.texture.fill9
    assert colour(box.shape.fill.color) == rgba(win, "well") and colour(box.shape.line.color) == rgba(win, "border")
    assert box.font[1] == win.ns.Theme.font.body


def test_the_page_title_is_large(win):
    assert win.ns.UI.title.font[2] == 22 and win.ns.UI.title.font[1] == win.ns.Theme.font.heading


def test_a_home_card_is_a_card_that_lights_up_under_the_mouse(win):
    UI = win.ns.UI
    UI.Open("home")
    card = next(c for c in UI.PageFrame("home").cards.values() if c.IsShown(c))
    assert card.shape.fill.texture == win.ns.Theme.texture.fill8
    card.GetScript(card, "OnEnter")(card)
    assert colour(card.shape.line.color) == rgba(win, "accent")
    card.GetScript(card, "OnLeave")(card)
    assert colour(card.shape.line.color) == rgba(win, "edgeTop")


# Pages -----------------------------------------------------------------------------

def test_the_recipe_summary_card_says_what_is_missing_in_words(win):
    UI = win.ns.UI
    UI.Open("recipe", 2387)
    f = UI.PageFrame("recipe")
    assert f.header.shape.fill.texture == win.ns.Theme.texture.fill8
    assert f.badge.IsShown(f.badge) and f.badge.label.GetText(f.badge.label) == "2 materials short"
    assert colour(f.badge.label.textColor) == rgba(win, "bad")


def test_the_recipe_badge_turns_green_when_nothing_is_missing(win):
    win.game(BagCount=lambda i: 9, TotalCount=lambda i: 9)
    UI = win.ns.UI
    UI.Open("recipe", 2387)
    f = UI.PageFrame("recipe")
    assert f.badge.label.GetText(f.badge.label) == "You have every material"
    assert colour(f.badge.label.textColor) == rgba(win, "good")


def test_one_missing_material_is_singular(win):
    counts = {}
    win.game(BagCount=lambda i: counts.setdefault(i, 9 if len(counts) == 0 else 0),
             TotalCount=lambda i: 0)
    UI = win.ns.UI
    UI.Open("recipe", 2387)
    f = UI.PageFrame("recipe")
    assert f.badge.label.GetText(f.badge.label) == "1 material short"


def test_pin_is_the_red_button_and_toggles(win):
    UI = win.ns.UI
    UI.Open("recipe", 2387)
    f = UI.PageFrame("recipe")
    assert f.pinButton.template == "UIPanelButtonTemplate" and f.pinButton.GetText(f.pinButton) == "Pin"
    f.pinButton.Click(f.pinButton)
    assert win.ns.DB().pinnedRecipe == 2387 and f.pinButton.GetText(f.pinButton) == "Unpin"
    f.pinButton.Click(f.pinButton)
    assert win.ns.DB().pinnedRecipe is None and f.pinButton.GetText(f.pinButton) == "Pin"


def test_the_recipe_page_shows_the_skill_ruler_at_your_skill(win):
    UI = win.ns.UI
    UI.Open("recipe", 2387)
    f = UI.PageFrame("recipe")
    view = win.ns.RecipeView.Build(2387, win.ns.State.Get())
    assert f.colourTexts is None, "the four loose numbers are replaced by the ruler"
    assert f.ruler.IsShown(f.ruler) is True
    assert [n.GetText(n) for n in f.ruler.numbers.values()] == [
        str(view.colours[name]) for name in ("orange", "yellow", "green", "grey")]
    assert f.ruler.caption.GetText(f.ruler.caption) == "your skill 30"
    assert f.ruler.GetRight(f.ruler) <= f.header.GetRight(f.header)
    assert f.pinButton.GetBottom(f.pinButton) >= f.ruler.GetTop(f.ruler), "the ruler sits under the Pin button"


def test_the_ruler_has_no_mark_for_a_profession_you_have_not_learned(win):
    win.game(Professions=lambda: win.lua.table())
    win.ns.State.Refresh()
    UI = win.ns.UI
    UI.Open("recipe", 2387)
    f = UI.PageFrame("recipe")
    assert f.ruler.marker.IsShown(f.ruler.marker) is False and f.ruler.caption.GetText(f.ruler.caption) == ""


def test_recipe_sections_are_cards_with_tags(win):
    UI = win.ns.UI
    UI.Open("recipe", 2387)
    rows = [r for r in UI.PageFrame("recipe").list.rows.values() if r.IsShown(r)]
    assert rows[0].segment == "top" and rows[0].heading.GetText(rows[0].heading) == "YOU NEED"
    mats = [r for r in rows if r.tag.IsShown(r.tag)]
    assert len(mats) == 2 and all(r.miss.IsShown(r.miss) for r in mats)
    assert [r.tag.label.GetText(r.tag.label) for r in mats] == ["0/1", "0/1"]
    assert rows[-1].segment == "bottom", "the cost line closes the last card"


def test_the_profession_summary_card_has_a_progress_bar(win):
    UI, T = win.ns.UI, win.ns.Theme
    UI.Open("profession", 197)
    f = UI.PageFrame("profession")
    assert f.header.shape.fill.texture == T.texture.fill8
    assert f.progress.IsShown(f.progress) is True
    assert colour(f.progress.fill.color) == rgba(win, "accent")
    width = f.progress.GetWidth(f.progress)
    assert f.progress.fill.GetWidth(f.progress.fill) == pytest.approx(width * 30 / 75)
    assert f.trainersButton.GetTop(f.trainersButton) <= f.header.GetTop(f.header) - T.layout.cardPad
    assert f.trainersButton.GetBottom(f.trainersButton) >= f.header.GetBottom(f.header) + T.layout.cardPad


def test_no_progress_bar_for_a_profession_you_have_not_learned(win):
    UI = win.ns.UI
    UI.Open("profession", 164)
    f = UI.PageFrame("profession")
    assert f.progress.IsShown(f.progress) is False


def test_the_shopping_list_is_its_own_card_after_the_steps(win):
    UI = win.ns.UI
    UI.Open("profession", 197)
    rows = [r for r in UI.PageFrame("profession").list.rows.values() if r.IsShown(r)]
    headings = [r.heading.GetText(r.heading) for r in rows if r.segment == "top"]
    assert headings[:2] == ["NEXT STEPS", "SHOPPING LIST"]
    start = next(i for i, r in enumerate(rows) if r.segment == "top" and r.heading.GetText(r.heading) == "SHOPPING LIST")
    shop = rows[start + 1]
    assert shop.tag.IsShown(shop.tag) and shop.tag.label.GetText(shop.tag.label).count("/") == 1
    assert shop.miss.IsShown(shop.miss) is True, "nothing in the bags: short"
    assert rows[start - 1].segment == "bottom", "the steps card closes before the shopping list opens"


def test_the_hover_card_is_solid_black_in_a_line(win):
    UI = win.ns.UI
    UI.Open("recipe", 2387)
    row = next(r for r in UI.PageFrame("recipe").list.rows.values() if r.IsShown(r) and r.tag.IsShown(r.tag))
    row.matItem.GetScript(row.matItem, "OnEnter")(row.matItem)
    card = UI.HoverCard.frame
    assert card.IsShown(card) is True
    assert card.shape.fill.texture == win.ns.Theme.texture.fill12 and colour(card.shape.fill.color) == rgba(win, "bg")
    assert card.shape.line.texture == win.ns.Theme.texture.line12 and colour(card.shape.line.color) == rgba(win, "listLine")


# The profession helper panel ----------------------------------------------------------

@pytest.fixture
def panel(fc):
    fc.load_all()
    fc.bags = {2589: 12}
    fc.game(Level=lambda: 10,
            BagCount=lambda i: fc.bags.get(i, 0), TotalCount=lambda i: fc.bags.get(i, 0),
            KnowsSpell=lambda s: s in (2963, 2387),
            Professions=lambda: fc.lua.table(fc.lua.table(skillLine=197, name="Tailoring", skill=1, max=75)),
            OpenProfession=lambda: 197, CanCraft=lambda: True,
            ProfessionFrame=lambda: None)
    fc.ns.DB().helper = True
    fc.ns.State.Refresh()
    fc.ns.UI.Helper.Refresh()
    unfold(fc.lua.globals().ForeverCompendiumHelper)
    yield fc
    assert list(fc.lua.globals().WowStub.printed.values()) == []


def test_the_helper_is_solid_black_in_a_line(panel):
    h = panel.lua.globals().ForeverCompendiumHelper
    assert h.IsShown(h) is True
    assert h.shape.fill.texture == panel.ns.Theme.texture.fill12 and colour(h.shape.fill.color) == rgba(panel, "bg")
    assert h.shape.line.texture == panel.ns.Theme.texture.line12 and colour(h.shape.line.color) == rgba(panel, "listLine")


def test_craft_is_the_one_main_button(panel):
    h = panel.lua.globals().ForeverCompendiumHelper
    main = h.card.main
    assert main.label.GetFont(main.label)[0] == panel.ns.Theme.font.calmStrong and colour(main.shape.fill.color) == rgba(panel, "mainBottom")
    assert main.IsVisible(main) and main.label.GetText(main.label).startswith("Craft ")
    assert main.GetLeft(main) >= h.GetLeft(h) and main.GetRight(main) <= h.GetRight(h)


def test_the_helper_shows_skill_progress(panel):
    h = panel.lua.globals().ForeverCompendiumHelper
    assert h.progress.IsShown(h.progress) is True
    assert h.progress.fill.GetWidth(h.progress.fill) == pytest.approx(h.progress.GetWidth(h.progress) * 1 / 75)


def test_helper_materials_say_ready_or_how_many_more(panel):
    h = panel.lua.globals().ForeverCompendiumHelper
    rows = [r for r in h.mats.rows.values() if r.item.IsShown(r.item)]
    assert rows, "the materials are always in view"
    for r, d in zip(rows, h.view.details.values()):
        shown, words = (r.count, f"{d.have} of {d.need}") if d.short <= 0 else (r.tag, f"Need {d.short} more")
        label = shown if d.short <= 0 else r.tag.label
        assert shown.IsShown(shown) and label.GetText(label) == words
        assert r.star.IsShown(r.star) is (d.short <= 0) and r.tag.IsShown(r.tag) is (d.short > 0)
        assert shown.GetRight(shown) <= h.GetRight(h)


# Safety nets for a game this has never run in ------------------------------------------

def test_the_window_has_a_plain_black_backing_under_its_rounded_fill(ui):
    s = run(ui, """
        local f = CreateFrame("Frame", nil, UIParent)
        f:SetSize(300, 200)
        return ns.Widgets.Rounded(f, "window", "bg")""")
    assert s.backing.texture == ui.ns.Theme.texture.flat and colour(s.backing.color) == rgba(ui, "bg")
    # inset far enough to stay inside the rounded corners, so it never shows past them
    assert (s.backing.GetWidth(s.backing), s.backing.GetHeight(s.backing)) == (300 - 8, 200 - 8)


def test_other_shapes_have_no_backing(ui):
    s = run(ui, """
        local f = CreateFrame("Frame", nil, UIParent)
        return ns.Widgets.Rounded(f, "card", "panel", "edgeTop")""")
    assert s.backing is None


def test_a_non_latin_game_language_uses_the_games_own_font(ui):
    g = ui.lua.globals()
    g.STANDARD_TEXT_FONT = "Fonts\\ARKai_T.ttf"
    ui.lua.execute('GetLocale = function() return "zhCN" end')
    fs = run(ui, """return ns.Widgets.Text(UIParent, "hello")""")
    assert fs.font[1] == g.STANDARD_TEXT_FONT


def test_latin_game_languages_use_the_bundled_font(ui):
    ui.lua.execute('GetLocale = function() return "deDE" end')
    fs = run(ui, """return ns.Widgets.Text(UIParent, "hello")""")
    assert fs.font[1] == ui.ns.Theme.font.body


def test_item_and_zone_headers_keep_their_content_inside_the_card(win):
    UI, pad = win.ns.UI, win.ns.Theme.layout.cardPad
    UI.Open("item", 2589)
    f = UI.PageFrame("item")
    assert f.header.GetTop(f.header) - f.icon.GetTop(f.icon) == pad
    UI.Open("zone", 1429)
    z = UI.PageFrame("zone")
    assert z.header.GetTop(z.header) - z.mapButton.GetTop(z.mapButton) == pad
    assert z.header.GetTop(z.header) - z.subLine.GetTop(z.subLine) == pad
    for fs in z.lines.values():
        assert z.header.GetTop(z.header) - fs.GetTop(fs) >= pad


def test_without_the_games_button_template_the_main_action_is_a_plain_button(ui):
    ui.lua.globals().UIStub.missingTemplates["UIPanelButtonTemplate"] = True
    b = run(ui, """
        Clicked = 0
        local b = ns.Widgets.RedButton(UIParent, "Pin", function() Clicked = Clicked + 1 end)
        b:SetLabel("Unpin")
        return b""")
    assert b.template is None and b.shape.fill.texture == ui.ns.Theme.texture.fill5
    assert b.label.GetText(b.label) == "Unpin" and colour(b.label.textColor) == rgba(ui, "warn")
    b.Click(b)
    assert ui.lua.globals().Clicked == 1
    b.SetEnabled(b, False)
    b.Click(b)
    assert ui.lua.globals().Clicked == 1


def test_the_summary_card_and_the_cards_below_it_share_their_edges(win):
    UI = win.ns.UI
    UI.Open("recipe", 2387)
    f = UI.PageFrame("recipe")
    row = next(r for r in f.list.rows.values() if r.IsShown(r))
    assert (f.header.GetLeft(f.header), f.header.GetRight(f.header)) == (row.GetLeft(row), row.GetRight(row))


def ruler_numbers(r):
    shown = [n for n in r.numbers.values() if n.IsShown(n)]
    return [(n.GetText(n), n.GetLeft(n) - r.bar.GetLeft(r.bar), n.GetStringWidth(n)) for n in shown]


@pytest.mark.parametrize("colours, texts", [
    ((1, 15, 25, 35), ["1", "15", "25", "35"]), ((290, 291, 292, 293), ["290", "291", "292", "293"]),
    ((65, 65, 70, 75), ["65", "70", "75"]),             # learned when it is yellow already
    ((65, 50, 62, 75), ["65", "75"]), ((300, 300, 300, 300), ["300"])])
def test_the_numbers_of_the_skill_ruler_never_stand_on_each_other(ui, colours, texts):
    """Was: Smelt Tin wrote 65, 50 and 62 on one spot."""
    r = run(ui, """local r = ns.Widgets.SkillRuler(UIParent)
        r:Set({ orange = %d, yellow = %d, green = %d, grey = %d }, nil)
        return r""" % colours)
    said = ruler_numbers(r)
    assert [t for t, _, _ in said] == texts
    for (_, x, width), (_, after, _) in zip(said, said[1:]):
        assert after >= x + width
    assert said[0][1] >= 0 and said[-1][1] + said[-1][2] <= 150
