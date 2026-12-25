"""The small pieces the profession pop-ups are built from (UI/Widgets.lua): words that wrap with
their links, an item's picture and name, and the quiet and round buttons."""
import pytest

from letters import text_width, use_real_widths


@pytest.fixture
def ui(fc):
    fc.load_all()
    fc.g = fc.lua.globals()
    fc.g.WowStub.Fire("PLAYER_LOGIN")
    fc.ns.UI.EnsureData()
    yield fc
    assert list(fc.g.WowStub.printed.values()) == []


def run(fc, code, *args):
    return fc.lua.execute("local ns, W = ..., (...).Widgets\n" + code, fc.ns, *args)


def colour(fc, name):
    return list(fc.ns.Theme.color[name].values())


WORDS = """
    local w = W.Words(UIParent, { font = "calm", size = "popSmall", color = "textDim", link = "link",
        underline = "btnBorderHover", height = 18 })
    w:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 0, 0)
    return w"""


def say(fc, w, parts, width):
    lua = fc.lua
    return w.Set(w, lua.table(*[lua.table(text=t, page=p, id=i) for t, p, i in parts]), width)


def shown(w):
    """The words as they stand: a list of rows, each with its visible pieces."""
    rows = [r for r in w.rows.values() if r.IsShown(r)]
    return [[p for p in r.pieces.values() if p.IsShown(p)] for r in rows]


SOLD = [("Sold by ", None, None), ("Christoph Jeffcoat", "npc", 1), (", ", None, None),
        ("Hillsbrad Foothills", "zone", 1429), (", 5s each", None, None)]


def test_words_wrap_and_their_height_grows(ui):
    use_real_widths(ui.lua)
    w = run(ui, WORDS)
    assert say(ui, w, SOLD, 600) == 18 and len(shown(w)) == 1
    assert say(ui, w, SOLD, 246) == 36 and w.GetHeight(w) == 36
    rows = shown(w)
    assert "".join(p.label.text for p in rows[0]) + " " + "".join(p.label.text for p in rows[1]) == \
        "Sold by Christoph Jeffcoat, Hillsbrad Foothills, 5s each"
    for i, row in enumerate(rows):
        assert row[-1].GetRight(row[-1]) - w.GetLeft(w) <= 246
        assert all(text_width(14, p.label.text, "Philosopher-Regular.ttf") <= p.GetWidth(p) for p in row), "nothing cut"
        assert w.GetTop(w) - row[0].GetTop(row[0]) == 18 * i
    assert say(ui, w, [("You have all of it", None, None)], 246) == 18
    assert len(shown(w)) == 1, "a row that is no longer needed is put away and used again later"


def test_links_in_words_have_a_line_under_them_and_open_their_pages(ui):
    w = run(ui, WORDS)
    say(ui, w, SOLD, 2000)
    plain, link = shown(w)[0][:2]
    assert list(plain.label.textColor.values()) == colour(ui, "textDim") and not plain.IsMouseEnabled(plain)
    assert list(link.label.textColor.values()) == colour(ui, "link") and link.IsMouseEnabled(link)
    assert link.line.IsShown(link.line) and not (plain.line and plain.line.IsShown(plain.line))
    link.scripts.OnEnter(link)
    assert list(link.label.textColor.values()) == colour(ui, "text")
    ui.lua.execute("local ns = ...; Opened = nil; ns.UI.Open = function(page, id) Opened = page .. id end", ui.ns)
    link.Click(link)
    assert ui.g.Opened == "npc1"
    say(ui, w, [("x", None, None), ("y", None, None)], 2000)
    assert not link.line.IsShown(link.line), "a piece used again as plain text loses its line"


def test_the_same_words_in_the_same_room_are_not_laid_out_again(ui):
    w = run(ui, WORDS)
    ui.lua.execute("local ns = ...; Wraps = 0; local f = ns.HelperView.WrapParts;"
                   " ns.HelperView.WrapParts = function(...) Wraps = Wraps + 1; return f(...) end", ui.ns)
    for _ in range(3):
        say(ui, w, SOLD, 246)
    assert ui.g.Wraps == 1
    say(ui, w, SOLD, 200)
    say(ui, w, SOLD[:2], 200)
    say(ui, w, [("Sold by ", None, None), ("Christoph Jeffcoat", "npc", 2)], 200)       # another person, the same name
    assert ui.g.Wraps == 4


def test_words_without_links_change_colour_together(ui):
    w = run(ui, WORDS)
    say(ui, w, [("a long name that needs rows", None, None)], 60)
    w.Color(w, "link")
    pieces = [p for row in shown(w) for p in row]
    assert len(pieces) > 1 and all(list(p.label.textColor.values()) == colour(ui, "link") for p in pieces)
    say(ui, w, [("another long name that needs even more rows than that", None, None)], 60)
    pieces = [p for row in shown(w) for p in row]
    assert all(list(p.label.textColor.values()) == colour(ui, "link") for p in pieces), "new rows too"


# An item's picture and name ---------------------------------------------------------------------

ITEM = """
    local b = W.ItemLink(UIParent, 36)
    b:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 100, -100)
    return b"""


def test_an_item_link_wraps_its_name_beside_its_picture(ui):
    use_real_widths(ui.lua)
    ui.lua.execute('FCData.items[2589].name = "Linen Cloth of the Endless Halls of Uldaman"')
    b = run(ui, ITEM)
    assert b.Set(b, 2589, 200) == 40, "two rows of the name; the button is as high as its picture or its name"
    assert b.icon.GetWidth(b.icon) == 36 and b.icon.itemID == 2589
    rows = shown(b.name)
    assert len(rows) >= 2 and all(r[0].GetLeft(r[0]) == b.icon.GetRight(b.icon) + 10 for r in rows)
    ui.lua.execute('FCData.items[2589].name = "Wool"')
    assert b.Set(b, 2589, 150) == 20
    assert b.GetWidth(b) < 100, "only the picture and the name are clickable, not the room beside them"


def test_an_item_link_does_what_every_item_does(ui):
    ui.lua.execute("local ns = ...; Opened = nil; ns.UI.Open = function(page, id) Opened = page .. id end", ui.ns)
    b = run(ui, ITEM)
    b.Set(b, 2589, 200)
    b.scripts.OnEnter(b)
    card = ui.ns.UI.HoverCard
    assert card.Owner() is not None and card.frame.IsShown(card.frame)
    b.Set(b, 2320, 200)
    assert card.Owner() is not None, "the card follows the new item"
    b.scripts.OnLeave(b)
    assert card.Owner() is None and not card.frame.IsShown(card.frame)
    b.Click(b)
    assert ui.g.Opened == "item2320"
    ui.g.UIStub.shift, ui.g.UIStub.chatOpen, ui.g.Opened = True, True, None
    ui.game(ItemLink=lambda i: f"[{i}]")
    b.Click(b)
    assert ui.g.Opened is None and list(ui.g.UIStub.chatLinks.values()) == ["[2320]"]
    ui.g.UIStub.shift = False
    b.Click(b, "RightButton")
    assert ui.ns.UI.linkBox.url.endswith("item=2320")
    b.scripts.OnEnter(b)
    b.Hide(b)
    assert card.Owner() is None, "a row that goes under the mouse takes its card with it"


# Buttons ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("kind, height, font, size", [
    ("quiet", 38, "Philosopher-Regular", 15), ("round", 26, "Philosopher-Regular", 14),
    ("pill", 34, "Philosopher-Regular", 15)])
def test_the_quiet_buttons_of_the_pop_ups(ui, kind, height, font, size):
    b = run(ui, f'return W.PopButton(UIParent, "View plan", "{kind}", function() Clicked = true end)')
    assert b.GetHeight(b) == height and b.label.text == "View plan"
    assert font in b.label.font[1] and b.label.font[2] == size
    rest = list(b.shape.line.color.values())
    b.scripts.OnEnter(b)
    assert list(b.shape.line.color.values()) != rest
    b.scripts.OnLeave(b)
    assert list(b.shape.line.color.values()) == rest
    b.Click(b)
    assert ui.g.Clicked


def test_a_profession_has_its_painted_picture_by_name(ui):
    art = ui.ns.Widgets.ProfessionArt
    assert art(197) == "tailoring" and art(333) == "enchanting" and art(999) == "professions"
