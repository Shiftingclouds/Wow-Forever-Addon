"""The panel beside the profession window starts as a slim bar (owner's request, 2026-12-24):
"I want it to start minimized and you have to click to have it expand." """
import pytest

from letters import font_file, text_width, written
from test_pop_panel import THEMES, Panel


@pytest.fixture
def p(fc):
    fc.p = Panel(fc)
    fc.p.bags = {2589: 999}
    yield fc.p
    assert list(fc.p.g.WowStub.printed.values()) == []


def start(p, line=197):
    p.g.UIStub.openProfession = line
    p.fire("TRADE_SKILL_SHOW")
    return p.frame


def close(p):
    p.g.UIStub.openProfession = None
    p.fire("TRADE_SKILL_CLOSE")


def fold(p):
    p.frame.fold.Click(p.frame.fold)


def is_bar(p):
    f = p.frame
    return f.IsShown(f) and not any(x.IsShown(x) for x in (f.card, f.mats, f.after, f.pinMode, f.skillMode))


def test_it_starts_as_a_slim_bar(p):
    f = start(p)
    assert is_bar(p)
    assert [b.text for b in written(p.lua, f)] == ["Tailoring", "1 of 75"]
    assert f.picture.IsShown(f.picture) and f.progress.IsShown(f.progress)
    assert f.GetHeight(f) < 100


def test_a_click_opens_it_and_another_folds_it_again(p):
    f = start(p)
    low = f.GetHeight(f)
    fold(p)
    assert not is_bar(p) and "Craft 25" in p.reads() and "Materials" in p.reads()
    assert f.GetHeight(f) > 3 * low
    p.fine()
    fold(p)
    assert is_bar(p) and f.GetHeight(f) == low


def test_the_sign_on_the_button_is_a_plus_on_the_bar_and_a_minus_on_the_open_panel(p):
    f = start(p)
    assert f.fold.across.IsShown(f.fold.across) and f.fold.upright.IsShown(f.fold.upright)
    fold(p)
    assert f.fold.across.IsShown(f.fold.across) and not f.fold.upright.IsShown(f.fold.upright)


def test_it_starts_as_a_bar_each_time_the_window_opens(p):
    start(p)
    fold(p)
    close(p)
    start(p)
    assert is_bar(p)


def test_it_stays_open_while_the_window_does(p):
    """A bag change, or another profession chosen in the same window, folds nothing."""
    p.skills[171] = ("Alchemy", 1, 75)
    start(p)
    fold(p)
    p.fire("BAG_UPDATE_DELAYED")
    assert not is_bar(p)
    start(p, 171)
    assert not is_bar(p) and "Alchemy" in p.reads()


def test_a_bag_change_does_not_open_the_bar(p):
    start(p)
    p.bags = {}
    p.fire("BAG_UPDATE_DELAYED")
    assert is_bar(p)
    fold(p)
    assert "Find Linen Cloth" in p.reads(), "it opens on what is true now"


def test_after_the_cross_it_comes_back_as_a_bar(p):
    f = start(p)
    fold(p)
    f.close.Click(f.close)
    assert not f.IsShown(f)
    start(p)
    assert is_bar(p)


def test_a_pinned_recipe_waits_in_the_bar_too(p):
    p.pin(2387, 4)
    f = start(p)
    assert is_bar(p)
    fold(p)
    assert f.pinMode.IsShown(f.pinMode) and f.skillMode.IsShown(f.skillMode)
    fold(p)
    assert is_bar(p)


def test_nothing_moves_in_the_bar(p):
    start(p)
    assert p.ns.Widgets.Clock.Count() == 0
    fold(p)
    assert p.ns.Widgets.Clock.Count() == 1, "the running edge of the card"
    fold(p)
    assert p.ns.Widgets.Clock.Count() == 0


def test_low_on_the_screen_it_opens_upward_and_goes_back_down(p):
    p.ns.DB().helperPos = p.lua.table(x=100, y=120)
    f = start(p)
    top = f.GetTop(f)
    assert top == pytest.approx(120)
    fold(p)
    assert f.GetBottom(f) >= -.01 and f.GetTop(f) > top
    fold(p)
    assert f.GetTop(f) == pytest.approx(top)


@pytest.mark.parametrize("theme", THEMES)
@pytest.mark.parametrize("line,name", [(197, "Tailoring"), (164, "Blacksmithing"), (165, "Leatherworking")])
def test_the_bar_fits_in_every_theme(p, theme, line, name):
    p.ns.Widgets.SetTheme(theme)
    p.skills[line] = (name, 299, 300)
    f = start(p, line)
    assert is_bar(p)
    p.fine()
    assert f.fold.GetRight(f.fold) <= f.close.GetLeft(f.close), "two buttons side by side"
    assert f.fold.GetTop(f.fold) == f.close.GetTop(f.close)
    title = [b for b in written(p.lua, f) if b.text == name]
    assert len(title) == 1, "the name in one row"
    assert title[0].left + text_width(title[0].size, name, font_file(title[0].font)) <= f.fold.GetLeft(f.fold)
