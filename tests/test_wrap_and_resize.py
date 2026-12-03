"""Long lines wrap instead of being cut, and the window can be made bigger.

Owner (2026-12-02), of a dungeon page: "there is no map and there are only lines for dungeons,
the directions are cut off and there is no option to see the rest through scrolling, i cant
expand or change the size of the window either."

The stub draws every character 7 wide."""
import pytest


@pytest.fixture
def win(fc):
    fc.load_all()
    fc.G = fc.lua.globals()
    fc.UI = fc.ns.UI
    fc.UI.Toggle()
    yield fc
    assert list(fc.G.WowStub.printed.values()) == []


def text_rows(page):
    """The text of each shown plain-text row of a page's list, top to bottom."""
    rows = sorted((r for r in page.list.rows.values() if r.IsShown(r) and r.text.IsShown(r.text)),
                  key=lambda r: -r.GetTop(r))
    return [r.text.GetText(r.text) for r in rows], rows


# Wrapping a line -----------------------------------------------------------------------------

def wrap(fc, text, width):
    return list(fc.ns.List.WrapText(text, width, fc.lua.eval("function(s) return #s * 7 end")).values())


def test_a_line_that_fits_stays_one_line(win):
    assert wrap(win, "Kill the boss", 200) == ["Kill the boss"]


def test_a_long_line_breaks_between_words_and_loses_none(win):
    lines = wrap(win, "Patrols King's Alley with broodlings, right after the entrance", 140)   # 20 characters
    assert lines == ["Patrols King's Alley", "with broodlings,", "right after the", "entrance"]


def test_the_lines_after_the_first_keep_the_indent(win):
    lines = wrap(win, "   Called The Baron in the game", 140)
    assert lines == ["   Called The Baron", "   in the game"]


def test_a_word_wider_than_the_line_gets_a_line_to_itself(win):
    assert wrap(win, "see Supercalifragilisticexpialidocious now", 70) == ["see", "Supercalifragilisticexpialidocious", "now"]


def test_nothing_to_wrap(win):
    assert wrap(win, "", 100) == [""]
    assert wrap(win, "anything", 0) == ["anything"], "a list not laid out yet leaves the line whole"


# On a page -----------------------------------------------------------------------------------

NOTE = "Destroy the Shredder, then kill Sneed when he jumps out"


def test_a_boss_note_is_shown_whole_over_as_many_rows_as_it_needs(win):
    win.UI.Open("dungeon", "deadmines")
    texts, rows = text_rows(win.UI.PageFrame("dungeon"))
    assert not any(r.text.IsTruncated(r.text) for r in rows), "no row is cut off"
    start = next(i for i, t in enumerate(texts) if t.startswith("   Destroy the Shredder"))
    pieces = [texts[start]]
    while " ".join(p.strip() for p in pieces) != NOTE:
        pieces.append(texts[start + len(pieces)])
        assert len(pieces) < 6, texts
    assert len(pieces) > 1, "it does not fit one row at the window's first size"
    assert all(p.startswith("   ") for p in pieces), "every row of the note is indented like the first"


def test_the_card_still_closes_under_the_last_wrapped_row(win):
    win.UI.Open("dungeon", "deadmines")
    lst = win.UI.PageFrame("dungeon").list
    segments = [lst.segments[i] for i in range(1, len(list(lst["items"].values())) + 1)]
    assert segments.count("top") == segments.count("bottom"), "each card has one rounded top and one rounded bottom"


# Resizing ------------------------------------------------------------------------------------

def test_the_window_starts_at_its_first_size_and_can_be_resized(win):
    f = win.UI.frame
    assert (f.GetWidth(f), f.GetHeight(f)) == (880, 580)
    assert f.resizable, "the game is told the window can be resized"
    assert win.UI.sizeGrip.IsShown(win.UI.sizeGrip), "a grip in the corner to drag"


def test_setting_a_size_grows_the_window_and_is_remembered(win):
    win.UI.SetWindowSize(1100, 700)
    f = win.UI.frame
    assert (f.GetWidth(f), f.GetHeight(f)) == (1100, 700)
    saved = win.ns.DB().window
    assert (saved.w, saved.h) == (1100, 700)


def test_the_window_never_gets_smaller_than_its_first_size_or_bigger_than_the_screen(win):
    f = win.UI.frame
    win.UI.SetWindowSize(300, 200)
    assert (f.GetWidth(f), f.GetHeight(f)) == (880, 580)
    win.UI.SetWindowSize(5000, 5000)
    assert (f.GetWidth(f), f.GetHeight(f)) == (1920, 1080)


def test_dragging_the_grip_sizes_the_window_and_letting_go_saves_it(win):
    f, grip = win.UI.frame, win.UI.sizeGrip
    grip.scripts.OnMouseDown(grip, "LeftButton")
    assert f.sizing == "BOTTOMRIGHT"
    f.SetSize(f, 1000, 640)                      # what the game does while the mouse is dragged
    grip.scripts.OnMouseUp(grip, "LeftButton")
    assert not f.sizing
    saved = win.ns.DB().window
    assert (saved.w, saved.h) == (1000, 640)
    assert (f.GetWidth(f), f.GetHeight(f)) == (1000, 640)


def test_a_wider_window_wraps_the_note_over_fewer_rows(win):
    win.UI.Open("dungeon", "deadmines")
    page = win.UI.PageFrame("dungeon")
    drawn = lambda: [i.text for i in page.list["items"].values() if i.kind == "text"]
    before = len(drawn())
    win.UI.SetWindowSize(1500, 580)
    assert len(drawn()) < before
    assert "   " + NOTE in drawn(), "the whole note on one row now"
    assert not any(r.text.IsTruncated(r.text) for r in text_rows(page)[1])


def test_the_dungeon_map_grows_with_the_window(win):
    win.UI.Open("dungeon", "deadmines")
    m = win.UI.PageFrame("dungeon").map
    assert m.GetWidth(m) == 330
    win.UI.SetWindowSize(1400, 900)
    assert m.GetWidth(m) > 500
    assert m.GetBottom(m) >= win.UI.content.GetBottom(win.UI.content), "the map stays inside the page"
    assert abs(m.GetHeight(m) / m.GetWidth(m) - 668 / 1002) < 0.01, "it keeps the shape of a floor map"


def test_resetting_the_window_puts_the_size_back_too(win):
    win.UI.SetWindowSize(1100, 700)
    win.UI.ResetPosition()
    f = win.UI.frame
    assert (f.GetWidth(f), f.GetHeight(f)) == (880, 580)
    assert win.ns.DB().window.w is None


# The map of a floor the game has no art for ---------------------------------------------------

def test_a_marker_on_the_map_says_which_boss_it_is_when_pointed_at(win):
    win.UI.Open("dungeon", "deadmines")
    m = win.UI.PageFrame("dungeon").map
    marker = next(k for k in m.markers.values() if k.IsShown(k) and k.label.GetText(k.label) == "1")
    marker.scripts.OnEnter(marker)
    tip = win.G.GameTooltip
    assert tip.IsShown(tip) and "Rhahk'Zor" in [l for l in tip.lines.values()][0]
    marker.scripts.OnLeave(marker)
    assert not tip.IsShown(tip)


def test_a_floor_without_any_picture_says_plainly_that_only_the_route_is_drawn(win):
    floor = win.ns.Data.dungeons.deadmines.floors[1]
    floor.picture, floor.minimap = True, None    # neither a game map nor minimap pictures
    win.UI.Open("dungeon", "deadmines")
    m = win.UI.PageFrame("dungeon").map
    assert m.where.IsShown(m.where)
    assert m.where.GetText(m.where) == ("The game has no map picture of this floor: only the route is drawn, "
                                        "and your position cannot be shown.")


def test_while_the_grip_is_dragged_the_text_waits_and_is_wrapped_once_on_letting_go(win):
    """Wrapping measures every line; doing it for each pixel of a drag would stutter."""
    win.UI.Open("dungeon", "deadmines")
    page = win.UI.PageFrame("dungeon")
    lst, f, grip = page.list, win.UI.frame, win.UI.sizeGrip
    before = len(list(lst["items"].values()))
    grip.scripts.OnMouseDown(grip, "LeftButton")
    f.SetSize(f, 1500, 580)
    lst.scripts.OnSizeChanged(lst)               # the game tells the list its width changed
    assert len(list(lst["items"].values())) == before, "not wrapped anew mid-drag"
    grip.scripts.OnMouseUp(grip, "LeftButton")
    assert len(list(lst["items"].values())) < before


def test_a_list_whose_width_changes_outside_a_drag_wraps_anew_at_once(win):
    win.UI.Open("dungeon", "deadmines")
    lst = win.UI.PageFrame("dungeon").list
    before = len(list(lst["items"].values()))
    lst.ClearAllPoints(lst)
    lst.SetPoint(lst, "TOPLEFT", win.UI.content, "TOPLEFT", 0, 0)
    lst.SetSize(lst, 900, 300)                   # SetSize runs OnSizeChanged, as the game does
    assert len(list(lst["items"].values())) < before
