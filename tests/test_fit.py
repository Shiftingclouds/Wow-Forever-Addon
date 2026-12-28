"""The window in any shape (owner's request, 2026-12-28: "it doesnt reform the text or shorten the sides
or anything in order to fit inside whatever shape I make")."""
import pytest

from letters import cut_off, overlaps, seen, use_real_widths, written
from test_settings import printed

SIZES = [(960, 680), (720, 520), (600, 640), (480, 360), (1400, 500)]
PAGES = [("home", None), ("leveling", None), ("crafting", None), ("professions", None), ("dungeons", None),
         ("farms", None), ("tracker", None), ("favourites", None), ("recent", None), ("profession", 165),
         ("recipe", 2387), ("dungeon", "deadmines")]


@pytest.fixture
def ui(fc):
    fc.load_all()
    use_real_widths(fc.lua)
    fc.lua.globals().WowStub.Fire("PLAYER_LOGIN")
    fc.UI = fc.ns.UI
    fc.UI.Toggle()
    return fc


def outside(ui, page):
    """Words and buttons that stand beyond the page. What a scroll area holds is reached by scrolling."""
    l, r, b, t = page.GetLeft(page), page.GetRight(page), page.GetBottom(page), page.GetTop(page)
    area = page.area
    low = area is None
    return [(x.kind, x.text) for x in seen(ui.lua, page) if x.kind in ("FontString", "Button", "EditBox") and x.text != ""
            and (x.right > r + 1 or x.left < l - 1 or low and (x.bottom < b - 1 or x.top > t + 1))]


@pytest.mark.parametrize("size", SIZES)
def test_every_page_fits_in_every_shape(ui, size):
    ui.UI.SetWindowSize(*size)
    for name, ident in PAGES:
        ui.UI.Open(name, ident)
        page = ui.UI.PageFrame(name)
        assert not overlaps(ui.lua, page), name
        assert not cut_off(ui.lua, page), name
        assert not outside(ui, page), name
    assert not printed(ui)


@pytest.mark.parametrize("size", SIZES)
def test_every_tab_of_the_settings_is_inside_the_page(ui, size):
    """Until then half of the tabs stood beyond the right edge of the window, where nobody could click them."""
    ui.UI.SetWindowSize(*size)
    ui.UI.Open("settings")
    page = ui.UI.PageFrame("settings")
    for b in page.tabs.values():
        assert b.GetLeft(b) >= page.GetLeft(page) - 1 and b.GetRight(b) <= page.GetRight(page) + 1
        b.Click(b)
        assert not outside(ui, page), b.tab
        assert not cut_off(ui.lua, page), b.tab
        assert not overlaps(ui.lua, page.area), b.tab
        lowest = min(t.bottom for t in written(ui.lua, page.area)) if page.area.most == 0 else None
        assert lowest is None or lowest >= page.source.GetTop(page.source), b.tab


def test_it_reflows_while_the_window_is_drawn_and_comes_back(ui):
    ui.UI.Open("settings")
    page = ui.UI.PageFrame("settings")
    places = lambda: [(round(b.GetLeft(b)), round(b.GetTop(b))) for b in page.tabs.values()]
    rows = lambda: len({y for _, y in places()})
    ui.UI.SetWindowSize(960, 680)
    before, few = places(), rows()
    ui.UI.frame.SetSize(ui.UI.frame, 500, 600)       # as the grip does
    assert rows() > few
    ui.UI.frame.SetSize(ui.UI.frame, 960, 680)
    assert places() == before


def test_the_wheel_scrolls_a_low_page(ui):
    ui.UI.SetWindowSize(480, 360)
    ui.UI.Open("settings")
    area = ui.UI.PageFrame("settings").area
    assert area.most > 0
    area.GetScript(area, "OnMouseWheel")(area, -1)
    assert 0 < area.GetVerticalScroll(area) <= area.most
    ui.UI.SetWindowSize(1900, 1000)
    assert area.most == 0 and area.GetVerticalScroll(area) == 0


def test_a_low_farm_page_keeps_its_filters_behind_a_button(ui):
    ui.UI.SetWindowSize(480, 360)
    ui.UI.Open("farms")
    page = ui.UI.PageFrame("farms")
    kinds = lambda: [b.IsShown(b) for b in page.types.values()]
    assert page.unfold.IsShown(page.unfold) and not any(kinds())
    assert page.list.GetHeight(page.list) >= page.list.rowHeight, "a whole row can be seen"
    page.unfold.Click(page.unfold)
    assert all(kinds())
    ui.UI.SetWindowSize(960, 680)
    assert not page.unfold.IsShown(page.unfold) and all(kinds())
