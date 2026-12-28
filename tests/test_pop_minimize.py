"""The panel beside the profession window starts as a tiny square at the corner of that window
(owner's requests, 2026-12-24: "start minimized and you have to click to have it expand", and then
"way too large; I would like it to be a tiny square at the corner of the profession window")."""
import pytest

from letters import written
from test_pop_panel import THEMES, Panel


@pytest.fixture
def p(fc):
    fc.p = Panel(fc)
    fc.p.bags = {2589: 999}
    fc.p.window = fc.p.g.UIStub.MakeProfessionFrame("ProfessionsFrame")
    yield fc.p
    assert list(fc.p.g.WowStub.printed.values()) == []


def start(p, line=197):
    p.g.UIStub.openProfession = line
    p.fire("TRADE_SKILL_SHOW")
    return p.g.ForeverCompendiumHelperSquare


def close(p):
    p.g.UIStub.openProfession = None
    p.fire("TRADE_SKILL_CLOSE")


def click(b):
    b.Click(b)


def folded(p):
    k, f = p.g.ForeverCompendiumHelperSquare, p.frame
    assert k.IsShown(k) != f.IsShown(f), "one of the two, never both"
    return k.IsShown(k)


def test_it_starts_as_a_tiny_square_with_the_professions_picture(p):
    k = start(p)
    assert folded(p)
    assert k.GetWidth(k) == k.GetHeight(k) == 26
    assert k.icon.picture.file.endswith("Painted\\tailoring.tga")
    assert written(p.lua, k) == []


def test_it_sits_on_the_top_right_corner_and_covers_nothing_of_the_window(p):
    k, w = start(p), p.window
    assert k.GetRight(k) == w.GetRight(w) and w.GetTop(w) <= k.GetBottom(k) <= w.GetTop(w) + 4
    w.ClearAllPoints(w)
    w.SetPoint(w, "TOPLEFT", p.g.UIParent, "TOPLEFT", 420, -180)
    assert k.GetRight(k) == w.GetRight(w), "and goes where the window goes"


def test_a_place_the_open_panel_was_dragged_to_is_not_the_squares(p):
    p.ns.DB().helperPos = p.lua.table_from({"x": 900, "y": 700})
    k, w = start(p), p.window
    assert k.GetRight(k) == w.GetRight(w)
    click(k)
    f = p.frame
    assert (f.GetLeft(f), f.GetTop(f)) == (900, 700)


def test_with_the_window_at_the_top_of_the_screen_it_sits_beside_the_corner(p):
    w = p.window
    w.ClearAllPoints(w)
    w.SetPoint(w, "TOPLEFT", p.g.UIParent, "TOPLEFT", 20, 0)
    k = start(p)
    assert k.GetTop(k) <= w.GetTop(w) and k.GetLeft(k) >= w.GetRight(w)


def test_without_a_window_to_be_found_it_is_still_on_the_screen(fc):
    p = Panel(fc)
    k, screen = start(p), p.g.UIParent
    assert k.IsShown(k) and k.GetRight(k) <= screen.GetWidth(screen) and k.GetBottom(k) >= 0


def test_a_click_opens_it_and_the_minus_makes_it_a_square_again(p):
    k = start(p)
    click(k)
    assert not folded(p) and "Craft 25" in p.reads() and "Materials" in p.reads()
    p.fine()
    click(p.frame.fold)
    assert folded(p)


def test_pointed_at_it_says_what_it_is(p):
    k = start(p)
    tip = p.g.GameTooltip
    k.GetScript(k, "OnEnter")(k)
    said = " ".join(str(v) for v in tip.lines.values()) if tip.lines else tip.text
    assert "Tailoring" in said and "1 of 75" in said and "lick" in said
    k.GetScript(k, "OnLeave")(k)
    assert not tip.IsShown(tip)


def test_it_is_a_square_each_time_the_window_opens(p):
    k = start(p)
    click(k)
    close(p)
    assert not k.IsShown(k) and not p.frame.IsShown(p.frame)
    start(p)
    assert folded(p)


def test_it_stays_open_while_the_window_does(p):
    """A bag change, or another profession chosen in the same window, folds nothing."""
    p.skills[171] = ("Alchemy", 1, 75)
    click(start(p))
    p.fire("BAG_UPDATE_DELAYED")
    assert not folded(p)
    start(p, 171)
    assert not folded(p) and "Alchemy" in p.reads()


def test_the_square_follows_the_profession_and_a_bag_change_does_not_open_it(p):
    p.skills[171] = ("Alchemy", 1, 75)
    k = start(p)
    p.bags = {}
    p.fire("BAG_UPDATE_DELAYED")
    assert folded(p)
    start(p, 171)
    assert folded(p) and k.icon.picture.file.endswith("Painted\\alchemy.tga")
    start(p)
    click(k)
    assert "Find Linen Cloth" in p.reads(), "it opens on what is true now"


def test_the_cross_leaves_the_square_and_a_click_opens_it_again(p):
    """Owner, 2026-12-28: after the cross "the square doesn't come back", and the profession
    window had to be closed and opened again to get it."""
    k = start(p)
    click(k)
    click(p.frame.close)
    assert folded(p)
    p.fire("BAG_UPDATE_DELAYED")
    assert folded(p)
    click(k)
    assert not folded(p) and "Craft 25" in p.reads()
    click(p.frame.close)
    close(p)
    assert not k.IsShown(k) and not p.frame.IsShown(p.frame), "both go with the profession window"


def test_a_pinned_recipe_waits_in_the_square_too(p):
    p.pin(2387, 4)
    click(start(p))
    f = p.frame
    assert f.pinMode.IsShown(f.pinMode) and f.skillMode.IsShown(f.skillMode)


def test_the_batch_goes_on_and_stops_while_it_is_folded(p):
    """Folded in the middle of a batch, the panel still stops a recipe that is no longer the best."""
    click(start(p))
    p.click()
    click(p.frame.fold)
    p.skills[197] = ("Tailoring", 60, 75)
    p.fire("BAG_UPDATE_DELAYED")
    p.ns.State.Refresh()
    p.ns.UI.Helper.Refresh()
    assert any("Stop" in c for c in p.calls)


def test_only_the_thin_edge_moves_on_the_square(p):
    clock = p.ns.Widgets.Clock
    k = start(p)
    assert clock.Count() == 0 and clock.Rims() == 1 and k.rim.frame.IsVisible(k.rim.frame)
    close(p)
    assert clock.Count() == 0 and clock.Rims() == 0


@pytest.mark.parametrize("theme", THEMES)
@pytest.mark.parametrize("size", (.9, 1, 1.25))
def test_it_is_tiny_and_solid_in_every_theme_and_size(p, theme, size):
    p.ns.Widgets.SetTheme(theme)
    p.ns.DB().scale = size
    k = start(p)
    assert folded(p) and k.shape.fill.color[4] == 1
    assert k.GetWidth(k) * k.GetScale(k) <= 34


def test_the_panels_heading_still_has_its_two_buttons(p):
    click(start(p))
    f = p.frame
    assert f.fold.GetRight(f.fold) <= f.close.GetLeft(f.close) and f.fold.GetTop(f.fold) == f.close.GetTop(f.close)
