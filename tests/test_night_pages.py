"""The other pages in the look of the window: its letters, a sky behind the summary, icons that glow."""
import re

import pytest

from test_night_home import inside
from test_night_window import NIGHT, colour, enter, leave, menu, theme, win  # noqa: F401  (a fixture)


def test_every_theme_font_is_one_of_the_two_new_ones(win):
    font = win.ns.Theme.font
    assert font.body == font.calm and font.strong == font.calmStrong and font.heading == font.story
    assert win.ns.Theme.size.small >= 13, "nothing smaller than this anywhere"


@pytest.mark.parametrize("page, ident", [("recipe", 2387), ("profession", 197), ("item", 2589), ("zone", 1429),
                                         ("npc", 1), ("dungeon", "deadmines")])
def test_the_summary_of_a_page_stands_on_the_night_sky(win, page, ident):
    win.UI.Open(page, ident)
    f = win.UI.PageFrame(page)
    assert f.header.sky.picture.texture == NIGHT + "sky-dim.tga"
    assert not f.header.IsShown(f.header) or f.header.sky.picture.IsVisible(f.header.sky.picture)
    win.W.SetTheme("slate")
    assert not f.header.sky.picture.IsShown(f.header.sky.picture)


def test_section_headings_are_written_as_words_in_title_letters(win):
    win.UI.Open("recipe", 2387)
    rows = win.UI.PageFrame("recipe").list.rows.values()
    heads = [r.heading for r in rows if r.heading.IsVisible(r.heading)]
    assert [h.text for h in heads][:1] == ["You need"]
    assert all(h.font[1] == win.ns.Theme.font.story and not re.search("[A-Z]{3}", h.text) for h in heads)


def test_pin_is_the_violet_main_button_on_one_line_with_the_others(win):
    win.UI.Open("recipe", 2387)
    f = win.UI.PageFrame("recipe")
    b = f.pinButton
    assert b.label.text == "Pin" and b.shine.IsVisible(b.shine) and inside(b, f.header)
    middle = lambda w: (w.GetTop(w) + w.GetBottom(w)) / 2
    assert middle(b) == pytest.approx(middle(f.plus)) == pytest.approx(middle(f.minus))
    b.Click(b)
    assert b.label.text == "Unpin" and win.ns.DB().pinnedRecipe == 2387


def test_the_profession_cards_glow_like_those_on_suggested(win):
    win.UI.Open("professions")
    c = win.UI.PageFrame("professions").list.rows[1]
    assert c.label.font[1] == win.ns.Theme.font.story
    win.G.UIStub.mouseOver = c
    enter(c)
    assert c.trim.frame.IsVisible(c.trim.frame) and c.icon.on
    win.G.UIStub.mouseOver = None
    leave(c)
    assert not c.trim.frame.IsVisible(c.trim.frame)


def test_a_saved_item_has_its_own_picture_in_the_lists(win):
    win.ns.Nav.ToggleFavourite("item", 2589)
    win.ns.Nav.ToggleFavourite("npc", 1)
    win.UI.Open("favourites")
    rows = win.UI.PageFrame("favourites").list.rows
    assert rows[1].icon.itemID == 2589 and rows[2].symbol.texture.endswith("npc.tga")


def test_the_star_of_the_chosen_entry_is_clear_of_its_name(win):
    for page in ("farms", "professions", "favourites"):
        win.UI.Open(page)
        b = next(b for b in win.UI.navButtons.values() if b.page == page)
        assert b.label.GetRight(b.label) <= b.star.GetLeft(b.star), page


# Every letter can be drawn ------------------------------------------------------------------------------------

def spoken(path):
    """The characters beyond ASCII in the strings of a Lua file, escapes (\\194\\183) read as in the game."""
    text = re.sub(r"--[^\n]*", "", path.read_text(encoding="utf-8"))
    out = set()
    for string in re.findall(r'"((?:[^"\\\n]|\\.)*)"', text):
        if re.search(r"%z|\\1-\\127", string):
            continue                                    # a pattern, never shown
        raw = re.sub(rb"\\(\d{3})", lambda m: bytes([int(m[1])]), string.encode("utf-8"))
        out |= {ch for ch in raw.decode("utf-8", "ignore") if ord(ch) > 126}
    return out


@pytest.mark.parametrize("folder", ["ForeverCompendium", "ForeverCompendium_Data"])
def test_the_letters_have_every_character_that_is_shown(folder):
    from letters import has_letter
    from test_night_home import ROOT
    where = {}
    for path in (ROOT / folder).rglob("*.lua"):
        for ch in spoken(path):
            where.setdefault(ch, path.name)
    if folder == "ForeverCompendium":
        assert "\u00b7" in where, "the search finds the dots between words"
    for font in ("Philosopher-Regular.ttf", "Philosopher-Bold.ttf", "Almendra-Bold.ttf"):
        missing = {f"U+{ord(ch):04X} {ch}": name for ch, name in where.items() if not has_letter(font, ch)}
        assert not missing, (font, missing)
