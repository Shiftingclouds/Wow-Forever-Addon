"""The main window in the Night Sky look (design/mockups/suggested), with the true letter widths."""
import pytest

from letters import cut_off, overlaps, use_real_widths

NIGHT = "Interface\\AddOns\\ForeverCompendium\\Art\\Night\\"
OTHERS = ["glass", "warcraft", "slate", "arcane", "contrast"]


@pytest.fixture
def win(fc):
    fc.load_all()
    use_real_widths(fc.lua)
    fc.G = fc.lua.globals()
    fc.G.WowStub.Fire("PLAYER_LOGIN")
    fc.where = {"map": 1420, "name": "Tirisfal Glades", "subzone": "Brill"}
    fc.level, fc.bags = 14, {}
    fc.skills = [(197, "Tailoring", 62, 150), (333, "Enchanting", 54, 75)]
    t = fc.lua.table
    fc.game(Level=lambda: fc.level, Zone=lambda: fc.lua.table_from(fc.where), KnowsSpell=lambda s: False,
            BagCount=lambda i: fc.bags.get(i, 0), TotalCount=lambda i: fc.bags.get(i, 0), AltCount=lambda i: 0,
            Professions=lambda: t(*[t(skillLine=a, name=b, skill=c, max=d) for a, b, c, d in fc.skills]))
    fc.UI, fc.W, fc.L = fc.ns.UI, fc.ns.Widgets, fc.ns.Theme.layout
    fc.UI.Toggle()
    yield fc
    assert list(fc.G.WowStub.printed.values()) == []


def colour(c):
    return [round(v, 3) for v in list(c.values())[:4]]


def theme(win, name):
    return colour(win.ns.Theme.color[name])


def enter(frame):
    frame.scripts.OnEnter(frame)


def leave(frame):
    frame.scripts.OnLeave(frame)


def menu(win):
    return {b.label.text: b for b in win.UI.navButtons.values()}


# The frame --------------------------------------------------------------------------------------------

def test_the_window_has_the_sizes_of_the_design(win):
    f = win.UI.frame
    assert (f.GetWidth(f), f.GetHeight(f)) == (960, 680)
    assert win.UI.titleBar.GetHeight(win.UI.titleBar) == 50
    assert win.UI.nav.GetWidth(win.UI.nav) == 188
    assert win.UI.statusBar.GetHeight(win.UI.statusBar) == 46
    c = win.UI.content
    assert c.GetTop(c) == f.GetTop(f) - 98 and c.GetBottom(c) == f.GetBottom(f) + 54


@pytest.mark.parametrize("width, height", [(1366, 768), (1067, 600), (1920, 1080)])
@pytest.mark.parametrize("scale", [0.9, 1, 1.25])
def test_a_larger_size_never_makes_the_window_larger_than_the_screen(win, width, height, scale):
    win.G.UIParent.SetSize(win.G.UIParent, width, height)
    win.UI.SetScale(scale)
    f = win.UI.frame
    s = f.GetScale(f)
    assert f.GetWidth(f) * s <= width + .01 and f.GetHeight(f) * s <= height + .01
    assert s == pytest.approx(min(scale, width / 960, height / 680)), "as large as asked for where there is room"
    assert win.UI.Scale() == scale, "the setting is kept for a larger screen"


def test_moving_a_window_held_smaller_by_the_screen_keeps_the_setting(win):
    win.G.UIParent.SetSize(win.G.UIParent, 1200, 700)
    win.UI.SetScale(1.25)
    bar = win.UI.titleBar
    bar.scripts.OnDragStart(bar)
    bar.scripts.OnDragStop(bar)
    assert win.ns.DB().window.scale == 1.25


# The title bar ------------------------------------------------------------------------------------------

def test_the_title_is_a_picture_with_stars_in_its_letters(win):
    pic, name = win.UI.titlePicture, win.UI.name
    assert pic.IsVisible(pic) and pic.probe.texture == win.ns.Theme.texture.title
    cut = lambda t: [m.texture.rsplit("\\", 1)[1] for m in t.masks.values()]  # noqa: E731
    assert cut(pic.nebula) == cut(pic.dust) == cut(pic.stars[1].t) == ["letters.tga"], "seen through the letters"
    assert cut(pic.edge) == ["edge.tga"] and pic.edge.texture.endswith("rainbow.tga")
    assert not name.IsShown(name)
    assert (pic.GetWidth(pic), pic.GetHeight(pic)) == (320, 40)
    assert pic.GetRight(pic) < win.UI.searchBox.GetLeft(win.UI.searchBox)


def test_the_title_moves_while_it_is_seen_and_can_be_stilled(win):
    pic = win.UI.titlePicture
    where = lambda t: list(t.GetTexCoord(t))  # noqa: E731
    falling = lambda: sum(s.t.IsShown(s.t) for s in pic.stars.values())  # noqa: E731

    def moves(n=20):
        was = [where(t) for t in (pic.nebula, pic.dust, pic.edge)]
        win.G.UIStub.Tick(.05, n)
        return [where(t) != w for t, w in zip((pic.nebula, pic.dust, pic.edge), was)]
    assert moves(60) == [True] * 3 and falling() > 0
    s = next(s for s in pic.stars.values() if s.y)
    x, y = s.x, s.y
    win.G.UIStub.Tick(.02, 1)
    assert s.y is None or s.x > x and s.y < y, "down and to the right"
    win.ns.Options.Set("titleMove", False)
    assert moves() == [False] * 3 and falling() == 0
    win.ns.Options.Set("titleMove", True)
    win.W.SetMotion(False)
    assert moves() == [False] * 3
    win.W.SetMotion(True)
    assert all(moves())
    win.UI.Toggle()
    assert moves() == [False] * 3


@pytest.mark.parametrize("theme_id", OTHERS)
def test_another_theme_writes_the_title_in_its_own_colour(win, theme_id):
    win.W.SetTheme(theme_id)
    pic, name = win.UI.titlePicture, win.UI.name
    assert not pic.IsShown(pic) and name.IsVisible(name)
    assert name.text == "Forever Compendium" and colour(name.textColor) == theme(win, "text")
    win.W.SetTheme("night")
    assert pic.IsShown(pic) and not name.IsShown(name)


def test_a_title_picture_that_does_not_load_is_written_instead(win):
    win.G.UIStub.missingTextures[win.ns.Theme.texture.title] = True
    win.W.Repaint()
    assert win.UI.name.IsVisible(win.UI.name) and not win.UI.titlePicture.IsShown(win.UI.titlePicture)


def test_a_thin_rainbow_lies_under_the_title_and_runs_while_the_bar_is_pointed_at(win):
    bar, line = win.UI.titleBar, win.UI.titleBar.line
    tex = line.tex
    assert tex.IsVisible(tex) and tex.texture == NIGHT + "rainbow.tga"
    assert tex.GetHeight(tex) == 1 and tex.GetBottom(tex) == bar.GetBottom(bar)
    coords = lambda: [round(v, 4) for v in tex.texCoord.values()]
    before = coords()
    win.G.UIStub.Tick(.05, 4)
    assert coords() == before, "still while nothing points at it"
    win.G.UIStub.mouseOver = bar
    enter(bar)
    assert tex.GetHeight(tex) == 2
    win.G.UIStub.Tick(.05, 4)
    assert coords() != before
    win.G.UIStub.mouseOver = None
    leave(bar)
    after = coords()
    win.G.UIStub.Tick(.05, 4)
    assert coords() == after and tex.GetHeight(tex) == 1


def test_with_moving_colours_off_the_line_never_runs(win):
    win.W.SetMotion(False)
    bar, tex = win.UI.titleBar, win.UI.titleBar.line.tex
    before = list(tex.texCoord.values())
    win.G.UIStub.mouseOver = bar
    enter(bar)
    win.G.UIStub.Tick(.05, 4)
    assert list(tex.texCoord.values()) == before


@pytest.mark.parametrize("theme_id", OTHERS)
def test_the_other_themes_have_a_plain_bright_line_there(win, theme_id):
    win.W.SetTheme(theme_id)
    tex = win.UI.titleBar.line.tex
    assert tex.texture == win.ns.Theme.texture.hairline and colour(tex.color) == theme(win, "hairline")


def test_the_search_box_and_close_are_round_and_as_high_as_each_other(win):
    box, close = win.UI.searchBox, win.UI.closeButton
    assert box.shape.fill.texture == close.shape.fill.texture == win.ns.Theme.texture.fill17
    assert box.GetHeight(box) == close.GetHeight(close) == 34 and box.GetWidth(box) == 300
    assert close.label.text == "Close"


# The menu ---------------------------------------------------------------------------------------------------

def test_the_menu_is_bars_of_starry_sky_each_with_another_part_of_it(win):
    bars = list(win.UI.navButtons.values())
    assert [b.label.text for b in bars] == ["Suggested", "Leveling", "Crafting", "Professions", "Dungeons", "Farms & gold", "Tracker",
                                            "Favourites", "Recent", "Settings"]
    places = set()
    for b in bars[1:]:
        assert b.GetHeight(b) == 41 and b.GetWidth(b) == 164
        assert b.sky.picture.IsVisible(b.sky.picture) and b.sky.picture.texture == NIGHT + "sky-dim.tga"
        places.add(tuple(round(v, 3) for v in b.sky.picture.texCoord.values()))
    assert len(places) == 9
    assert all(a.GetBottom(a) - b.GetTop(b) >= 4 for a, b in zip(bars, bars[1:]))
    hint = win.UI.wowheadHint
    assert bars[-1].GetBottom(bars[-1]) > hint.GetTop(hint)


def test_the_chosen_entry_has_the_bright_sky_a_star_and_a_thin_rainbow_edge(win):
    bars = menu(win)
    win.UI.Open("crafting")
    for name, b in bars.items():
        on = name == "Crafting"
        assert bool(b.star.IsVisible(b.star)) == on, name
        assert b.sky.picture.texture == NIGHT + ("sky-lit.tga" if on else "sky-dim.tga"), name
        assert b.rim.frame.IsVisible(b.rim.frame) and bool(b.rim.strong) == on, name


def test_a_menu_entry_pointed_at_gets_its_rainbow_and_its_icon_rolls(win):
    b = menu(win)["Dungeons"]
    win.G.UIStub.mouseOver = b
    enter(b)
    assert b.trim.frame.IsVisible(b.trim.frame) and b.icon.on
    assert b.icon.beat == 1.1 and b.icon.GetWidth(b.icon) == 32
    win.G.UIStub.mouseOver = None
    leave(b)
    assert not b.trim.frame.IsVisible(b.trim.frame) and not b.icon.on


@pytest.mark.parametrize("theme_id", OTHERS)
def test_in_another_theme_the_menu_has_that_themes_colours_and_no_sky(win, theme_id):
    win.W.SetTheme(theme_id)
    win.UI.Open("crafting")
    bars = menu(win)
    assert not any(b.sky.picture.IsShown(b.sky.picture) for b in bars.values())
    assert colour(bars["Crafting"].shape.fill.color) == theme(win, "selected")
    assert colour(bars["Crafting"].shape.line.color) == theme(win, "accent")
    assert colour(bars["Recent"].shape.fill.color) == theme(win, "panel")


def test_the_menu_headings_shimmer_letter_by_letter_and_stop_with_the_window(win):
    heads = list(win.UI.navHeads.values())
    assert [h.words for h in heads] == ["Explore", "Library"]
    first = heads[0].text
    assert first.count("|cff") == len("Explore") and len({first[i + 4:i + 10] for i in range(len(first))
                                                          if first.startswith("|cff", i)}) > 3
    win.G.UIStub.Tick(.05, 20)
    assert heads[0].text != first
    win.UI.Toggle()
    assert win.W.Clock.Count() == 0, "nothing runs while the window is closed"


def test_the_headings_stand_still_without_moving_colours_and_are_plain_in_another_theme(win):
    head = win.UI.navHeads[1]
    win.W.SetMotion(False)
    still = head.text
    win.G.UIStub.Tick(.05, 20)
    assert head.text == still and "|cff" in still
    win.W.SetTheme("contrast")
    assert head.text == "Explore" and colour(head.textColor) == theme(win, "textDim")


# The strip along the bottom -----------------------------------------------------------------------------------

def segments(win):
    return [s for s in win.UI.strip.segments.values() if s.IsVisible(s)]


def test_the_strip_has_a_picture_a_name_and_a_number_for_each_in_its_own_colour(win):
    segs = segments(win)
    assert [(s.name.text, s.number.text if s.number.IsShown(s.number) else None) for s in segs] == [
        ("Tirisfal Glades \u00b7 Brill", None), ("Level", "14"), ("Tailoring", "62"), ("Enchanting", "54")]
    assert [colour(s.name.textColor) for s in segs] == [theme(win, n) for n in (
        "huePlace", "hueLevel", "hueMint", "hueLilac")]
    assert all(colour(s.number.textColor) == theme(win, "white") for s in segs)
    assert segs[1].star.IsShown(segs[1].star) and not segs[1].icon.IsShown(segs[1].icon)
    pictures = [segs[i].icon.picture.texture.rsplit("\\", 1)[1] for i in (0, 2, 3)]
    assert pictures == ["zone.tga", "tailoring.tga", "enchanting.tga"]


def test_the_strip_stands_on_the_night_sky_up_to_the_edge_of_the_window(win):
    bar, f = win.UI.statusBar, win.UI.frame
    assert bar.sky.picture.IsVisible(bar.sky.picture) and bar.sky.picture.texture == NIGHT + "sky-dim.tga"
    assert bar.GetLeft(bar) == win.UI.nav.GetRight(win.UI.nav)
    assert bar.GetRight(bar) == f.GetRight(f) - 1 and bar.GetBottom(bar) == f.GetBottom(f) + 1, "inside the rim"
    shown = [n for n, c in bar.sky.corners.items() if c.IsShown(c)]
    assert shown == ["bottomright"], "round only where the window is"
    win.W.Repaint()
    assert [n for n, c in bar.sky.corners.items() if c.IsShown(c)] == ["bottomright"]


@pytest.mark.parametrize("subzone, skills", [
    ("The North Coast of the Forgotten Shore", 2), ("Brill", 2), ("The North Coast", 5)])
def test_the_strip_leaves_out_the_least_important_before_it_cuts_a_name(win, subzone, skills):
    win.where["subzone"] = subzone
    win.skills = [(197, "Tailoring", 162, 225), (333, "Enchanting", 154, 225), (185, "Cooking", 110, 150),
                  (129, "First Aid", 120, 150), (356, "Fishing", 1, 75)][:skills]
    win.ns.DB().pinnedRecipe = 2387
    win.ns.State.Refresh()
    win.UI.Refresh()
    segs = segments(win)
    assert segs[0].name.text.startswith("Tirisfal Glades") and segs[1].name.text == "Level"
    assert not cut_off(win.lua, win.UI.strip) and not overlaps(win.lua, win.UI.strip)
    assert segs[-1].GetRight(segs[-1]) <= win.UI.strip.GetRight(win.UI.strip) + .01


def test_what_the_pin_still_needs_is_on_the_strip_when_there_is_room(win):
    win.ns.DB().pinnedRecipe = 2387
    win.ns.State.Refresh()
    win.UI.SetWindowSize(1500, 800)
    need = segments(win)[-1]
    assert need.name.text == "Need" and need.number.text == "1" and need.itemID == 2996
    need.Click(need)
    assert win.UI.Current() == ("recipe", 2387)


# What moved ------------------------------------------------------------------------------------------------------

def test_the_data_source_is_at_the_foot_of_settings_and_no_longer_under_the_menu(win):
    assert win.UI.footer is None
    win.UI.Open("settings")
    page = win.UI.PageFrame("settings")
    assert page.source.IsVisible(page.source) and page.source.text.endswith(win.ns.Recipes.Footer())
    assert page.source.GetBottom(page.source) >= page.GetBottom(page)
    assert win.ns.Recipes.Footer() not in win.G.UIStub.Texts(win.UI.nav).values()


def test_the_wowhead_button_stands_beside_favourite_at_the_top_of_a_page(win):
    win.UI.Open("recipe", 2387)
    wow, star, title = win.UI.wowheadButton, win.UI.starButton, win.UI.title
    assert wow.IsVisible(wow) and wow.GetRight(wow) < star.GetLeft(star)
    assert title.GetRight(title) <= wow.GetLeft(wow)
    assert title.font[1] == win.ns.Theme.font.story and title.font[2] == 29
