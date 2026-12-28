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


# Rows of links and the materials of a recipe ----------------------------------------------------

STEP = "3. From Light's Hope Chapel go north-west, about 1600 yards, to the entrance of Stratholme"


@pytest.fixture
def lst(win):
    """A list of its own, 400 wide and six rows high, for rows made by hand."""
    made = win.ns.List.Entries(win.UI.content)
    made.SetPoint(made, "TOPLEFT", win.UI.content, "TOPLEFT", 0, 0)
    made.SetSize(made, 400, 6 * win.ns.Theme.rowHeight)
    return made


def links(win, *parts, **fields):
    row = win.lua.table_from({"kind": "links", "wrap": True, **fields})
    row["parts"] = win.lua.table(*[win.lua.table_from(p if isinstance(p, dict) else {"text": p}) for p in parts])
    return row


def shown_rows(lst):
    return sorted((r for r in lst.rows.values() if r.IsShown(r)), key=lambda r: -r.GetTop(r))


def line_of(row, name):
    """The shown pieces of a row's link text: [(text, page, id)]; nothing when the row does not show it."""
    region = row[name]
    if not region.IsShown(region):
        return []
    pieces = [region.pieces[i] for i in range(1, region.count + 1)]
    return [(p.label.GetText(p.label), p.page, p.id) for p in pieces]


def said(row, name="links"):
    return "".join(p[0] for p in line_of(row, name))


def uncut(row, name="links"):
    return row[name].NaturalWidth(row[name]) <= row[name].GetWidth(row[name])


def test_a_step_too_long_for_its_row_goes_on_below_and_loses_no_word(win, lst):
    lst.SetItems(lst, win.lua.table(links(win, STEP, map=1423, x=.8, y=.6), links(win, "4. Next step")))
    rows = shown_rows(lst)
    assert " ".join(said(r).strip() for r in rows[:-1]) == STEP and len(rows) == 4
    assert all(uncut(r) for r in rows)
    assert [r.mapButton.IsShown(r.mapButton) for r in rows] == [True, False, False, False], "on the first line only"
    first, second = rows[0].links, rows[1].links
    assert first.GetRight(first) <= rows[0].mapButton.GetLeft(rows[0].mapButton)
    assert second.GetLeft(second) > first.GetLeft(first), "the lines after the first stand in a little"
    assert second.GetRight(second) > first.GetRight(first), "and have the button's room"
    assert rows[3].links.GetLeft(rows[3].links) == first.GetLeft(first), "the next step starts at the edge again"


def test_a_row_that_fits_and_a_row_without_wrap_stay_one_line(win, lst):
    short, long = links(win, "1. Take the boat."), links(win, STEP, wrap=None)
    lst.SetItems(lst, win.lua.table(short, long))
    rows = shown_rows(lst)
    assert [said(r) for r in rows] == ["1. Take the boat.", STEP]


def test_a_name_goes_whole_to_the_next_line_when_it_fits_there(win, lst):
    before = "Taught by a trainer. The nearest is "
    lst.SetItems(lst, win.lua.table(links(win, before, {"text": "Vendor Number One", "page": "npc", "id": 1}, ", ",
                                          {"text": "Duskwood", "page": "zone", "id": 1431})))
    assert [said(r).strip() for r in shown_rows(lst)] == [before.strip(), "Vendor Number One, Duskwood"]


def test_a_long_name_that_starts_a_row_leaves_no_empty_line_beside_the_button(win, lst):
    name = "Schematic: Tinker Magnetic Displacer Coil"
    lst.SetItems(lst, win.lua.table(links(win, {"text": name, "page": "item", "id": 1}, " sold by a vendor", map=1423, x=.8, y=.6)))
    rows = shown_rows(lst)
    assert said(rows[0]).startswith("Schematic:") and all(uncut(r) for r in rows)
    assert " ".join(said(r).strip() for r in rows) == name + " sold by a vendor"
    assert {(p[1], p[2]) for r in rows for p in line_of(r, "links") if p[1]} == {("item", 1)}


def test_a_name_broken_over_two_lines_is_a_link_on_both(win, lst):
    before = "Taught by a trainer. The nearest is "
    lst.SetItems(lst, win.lua.table(links(win, before, {"text": "Vendor Number One", "page": "npc", "id": 1, "loose": True}, ", ",
                                          {"text": "Duskwood", "page": "zone", "id": 1431})))
    rows = shown_rows(lst)
    lines = [[p[0].strip() for p in line_of(r, "links") if p[1] == "npc"] for r in rows]
    assert [bool(x) for x in lines] == [True, True], ("the name stands on both", [said(r) for r in rows])
    found = [p for r in rows for p in line_of(r, "links") if p[1]]
    assert "".join(p[0] for p in found if p[1] == "npc").replace(" ", "") == "VendorNumberOne"
    assert {(p[1], p[2]) for p in found} == {("npc", 1), ("zone", 1431)}
    last = [p for p in rows[-1].links.pieces.values() if p.page == "zone"][0]
    last.Click(last)
    assert tuple(win.UI.Current()) == ("zone", 1431), "a link on a later line works"


def test_no_row_takes_more_than_three_lines(win, lst):
    lst.SetItems(lst, win.lua.table(links(win, " ".join(["word"] * 100))))
    rows = shown_rows(lst)
    assert len(rows) == 3
    assert " ".join(said(r) for r in rows).split() == ["word"] * 100, "what is left is behind the third line's end"


def test_the_source_of_a_material_goes_on_in_its_own_column(win, lst):
    parts = [{"text": "Gathered from Khadgar's Whisker in "}, {"text": "Stranglethorn Vale", "page": "zone", "id": 1431},
             {"text": ", Arathi Highlands"}]
    lst.SetSize(lst, 720, 156)
    short = links(win, *parts, kind="material", item=2589, haveText="0/2 (+14 bank/alts)", enough=False, wrap=None)
    lst.SetItems(lst, win.lua.table(win.lua.table(kind="heading", text="You need"), short,
                                    links(win, "Sold by Vendor One", kind="material", item=2320, haveText="3/1",
                                          enough=True, map=1429, x=.2, y=.2)))
    _, first, second, other = shown_rows(lst)
    assert said(first, "where") + " " + said(second, "where") == "".join(p["text"] for p in parts)
    assert uncut(first, "where") and uncut(second, "where")
    assert first.where.GetLeft(first.where) == second.where.GetLeft(second.where), "the same column"
    assert first.tag.IsShown(first.tag) and first.matItem.IsShown(first.matItem)
    assert not second.tag.IsShown(second.tag) and not second.matItem.IsShown(second.matItem), "said once"
    # the red wash of a missing material runs on through both lines
    assert first.miss.IsShown(first.miss) and second.miss.IsShown(second.miss)
    assert first.miss.GetBottom(first.miss) == second.miss.GetTop(second.miss)
    assert first.missEdge.GetBottom(first.missEdge) == second.missEdge.GetTop(second.missEdge)
    assert other.tag.IsShown(other.tag) and other.where.GetRight(other.where) <= other.mapButton.GetLeft(other.mapButton)
    assert [lst.segments[i] for i in range(1, 5)] == ["top", "mid", "mid", "bottom"]


def test_the_source_of_a_material_without_a_place_uses_the_buttons_room(win, lst):
    lst.SetSize(lst, 640, 156)
    lst.SetItems(lst, win.lua.table(links(win, "x", kind="material", item=2589, haveText="0/2", enough=False)))
    row = shown_rows(lst)[0]
    assert row.where.GetRight(row.where) > row.mapButton.GetLeft(row.mapButton)


def test_a_long_name_of_a_material_is_shown_whole(win, lst):
    win.ns.Data["items"][2320].name = "Schematic: Tinker: Magnetic Displacement"
    lst.SetSize(lst, 640, 156)
    lst.SetItems(lst, win.lua.table(*[links(win, "Sold by Vendor One", kind="material", item=i, haveText="0/1", enough=False)
                                      for i in (2320, 2589)]))
    long, short = shown_rows(lst)
    assert not long.matItem.name.IsTruncated(long.matItem.name)
    assert long.matItem.GetRight(long.matItem) <= long.where.GetLeft(long.where) and uncut(long, "where")
    assert short.where.GetLeft(short.where) < long.where.GetLeft(long.where), "the others keep their column"


def test_rows_filled_again_keep_nothing_of_their_old_lines(win, lst):
    """Scrolling and another page put other items into the same rows."""
    many = [links(win, f"{i}. " + STEP[3:], map=1423, x=.8, y=.6) for i in range(1, 6)]
    many.append(links(win, "Gathered from a vein in Duskwood and in Westfall and in Redridge", kind="material",
                      item=2589, haveText="0/2", enough=False))
    lst.SetItems(lst, win.lua.table(*many))
    seen = []
    for _ in range(20):
        rows = shown_rows(lst)
        assert len(rows) == 6 and all(r.GetHeight(r) == win.ns.Theme.rowHeight for r in rows)
        seen.append([said(r) + said(r, "where") for r in rows])
        for r in rows:
            assert (said(r) == "") != (said(r, "where") == ""), "one kind of line in one row"
        lst.scripts.OnMouseWheel(lst, -1)
    assert seen[0][0].startswith("1. From") and "Redridge" in " ".join(seen[-1]), "the wheel reaches the end"
    assert lst.offset == lst.MaxOffset(lst) == len(list(lst["items"].values())) - 6
    lst.SetItems(lst, win.lua.table(*[links(win, f"Short {i}") for i in range(3)]))
    assert [said(r) for r in shown_rows(lst)] == ["Short 0", "Short 1", "Short 2"]
    for r in shown_rows(lst):
        assert not r.tag.IsShown(r.tag) and not r.miss.IsShown(r.miss) and not r.mapButton.IsShown(r.mapButton)


def test_a_wider_list_puts_the_step_back_on_one_line(win, lst):
    lst.SetItems(lst, win.lua.table(links(win, STEP)))
    assert len(shown_rows(lst)) == 2
    lst.SetSize(lst, 900, 156)
    assert [said(r) for r in shown_rows(lst)] == [STEP]


# Resizing ------------------------------------------------------------------------------------

def test_the_window_starts_at_its_first_size_and_can_be_resized(win):
    f = win.UI.frame
    assert (f.GetWidth(f), f.GetHeight(f)) == (960, 680)
    assert f.resizable, "the game is told the window can be resized"
    assert win.UI.sizeGrip.IsShown(win.UI.sizeGrip), "a grip in the corner to drag"


def test_setting_a_size_grows_the_window_and_is_remembered(win):
    win.UI.SetWindowSize(1100, 700)
    f = win.UI.frame
    assert (f.GetWidth(f), f.GetHeight(f)) == (1100, 700)
    saved = win.ns.DB().window
    assert (saved.w, saved.h) == (1100, 700)


def test_the_window_never_gets_smaller_than_a_page_can_show_or_bigger_than_the_screen(win):
    f = win.UI.frame
    win.UI.SetWindowSize(300, 200)
    assert (f.GetWidth(f), f.GetHeight(f)) == (480, 360)
    win.UI.SetWindowSize(5000, 5000)
    assert (f.GetWidth(f), f.GetHeight(f)) == (1920, 1080)


def test_dragging_the_grip_sizes_the_window_and_letting_go_saves_it(win):
    f, grip = win.UI.frame, win.UI.sizeGrip
    grip.scripts.OnMouseDown(grip, "LeftButton")
    assert f.sizing == "BOTTOMRIGHT"
    f.SetSize(f, 1000, 740)                      # what the game does while the mouse is dragged
    grip.scripts.OnMouseUp(grip, "LeftButton")
    assert not f.sizing
    saved = win.ns.DB().window
    assert (saved.w, saved.h) == (1000, 740)
    assert (f.GetWidth(f), f.GetHeight(f)) == (1000, 740)


def test_a_wider_window_wraps_the_note_over_fewer_rows(win):
    win.UI.Open("dungeon", "deadmines")
    page = win.UI.PageFrame("dungeon")
    drawn = lambda: [i.text for i in page.list["items"].values() if i.kind == "text"]
    before = len(drawn())
    win.UI.SetWindowSize(1500, 680)
    assert len(drawn()) < before
    assert "   " + NOTE in drawn(), "the whole note on one row now"
    assert not any(r.text.IsTruncated(r.text) for r in text_rows(page)[1])


def test_the_dungeon_map_grows_with_the_window(win):
    win.UI.Open("dungeon", "deadmines")
    m = win.UI.PageFrame("dungeon").map
    assert m.GetWidth(m) == 347
    win.UI.SetWindowSize(1400, 900)
    assert m.GetWidth(m) > 500
    assert m.GetBottom(m) >= win.UI.content.GetBottom(win.UI.content), "the map stays inside the page"
    assert abs(m.GetHeight(m) / m.GetWidth(m) - 668 / 1002) < 0.01, "it keeps the shape of a floor map"


def test_resetting_the_window_puts_the_size_back_too(win):
    win.UI.SetWindowSize(1100, 700)
    win.UI.ResetPosition()
    f = win.UI.frame
    assert (f.GetWidth(f), f.GetHeight(f)) == (960, 680)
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
