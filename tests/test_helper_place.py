"""Where the profession helper panel sits.

Owner's report from the game (2026-11-29): the panel "shows a bit behind the
window ... half of it hides behind it", and should be "to the side more and up
front". Cause: the helper only knew three names for the game's profession
window; with any other it fell back to the top-centre of the screen, in the
same layer as the window."""
import pytest

from letters import unfold


@pytest.fixture
def hp(fc):
    fc.load_all()
    fc.G = fc.lua.globals()
    fc.game(Level=lambda: 10, BagCount=lambda i: 5, TotalCount=lambda i: 5,
            KnowsSpell=lambda s: s in (2963, 2387),
            Professions=lambda: fc.lua.table(fc.lua.table(skillLine=197, name="Tailoring", skill=1, max=75)),
            OpenProfession=lambda: 197, CanCraft=lambda: True)
    fc.ns.DB().helper = True

    def show():
        fc.ns.State.Refresh()
        fc.ns.UI.Helper.Refresh()
        return unfold(fc.G.ForeverCompendiumHelper)
    fc.show = show
    yield fc
    assert list(fc.G.WowStub.printed.values()) == []


def gap(fc):
    return fc.ns.Theme.space.s


def test_it_sits_beside_a_profession_window_it_knows_by_name(hp):
    window = hp.G.UIStub.MakeProfessionFrame("ProfessionsFrame")      # 600 wide at x = 20
    h = hp.show()
    assert h.GetLeft(h) == window.GetRight(window) + gap(hp)
    assert h.GetTop(h) == window.GetTop(window)


def test_it_finds_a_profession_window_of_any_name_among_the_games_open_panels(hp):
    window = hp.G.UIStub.MakeProfessionFrame("SomeForeverCraftingWindow")
    hp.lua.execute("UIStub.panels.left = SomeForeverCraftingWindow")
    h = hp.show()
    assert h.GetLeft(h) == window.GetRight(window) + gap(hp), "beside it, not over it"
    assert h.GetTop(h) == window.GetTop(window)


def test_with_two_panels_open_it_goes_beside_the_one_furthest_right(hp):
    hp.G.UIStub.MakeProfessionFrame("LeftPanel")
    hp.lua.execute("""
        local other = CreateFrame("Frame", "RightPanel", UIParent)
        other:SetSize(400, 500)
        other:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 640, -100)
        UIStub.panels.left, UIStub.panels.center = LeftPanel, RightPanel""")
    h = hp.show()
    assert h.GetLeft(h) == 1040 + gap(hp)


def test_it_is_in_front_of_the_games_windows(hp):
    hp.G.UIStub.MakeProfessionFrame("ProfessionsFrame")
    h = hp.show()
    assert h.GetFrameStrata(h) == "HIGH" and h.toplevel is True
    assert h.raised is True, "brought to the front each time it is shown"


def test_with_no_room_on_the_right_it_goes_to_the_left_of_the_window(hp):
    hp.lua.execute("""
        local w = CreateFrame("Frame", "ProfessionsFrame", UIParent)
        w:SetSize(600, 500)
        w:SetPoint("TOPRIGHT", UIParent, "TOPRIGHT", -40, -100)""")
    h = hp.show()
    window = hp.G.ProfessionsFrame
    assert h.GetRight(h) == window.GetLeft(window) - gap(hp)
    assert h.GetTop(h) == window.GetTop(window)


def test_with_no_room_on_either_side_it_stays_on_screen(hp):
    hp.lua.execute("""
        local w = CreateFrame("Frame", "ProfessionsFrame", UIParent)
        w:SetSize(1900, 500)
        w:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 10, -100)""")
    h = hp.show()
    assert h.GetRight(h) == hp.G.UIParent.GetWidth(hp.G.UIParent)


def test_with_no_window_to_be_found_it_keeps_to_the_right_edge_not_the_middle(hp):
    h = hp.show()
    screen = hp.G.UIParent
    assert h.GetRight(h) == screen.GetWidth(screen) - hp.ns.Theme.space.xl
    assert h.GetLeft(h) > screen.GetWidth(screen) / 2


def test_a_place_the_player_dragged_it_to_still_wins(hp):
    hp.G.UIStub.MakeProfessionFrame("ProfessionsFrame")
    hp.ns.DB().helperPos = hp.lua.table_from({"x": 900, "y": 700})
    h = hp.show()
    assert (h.GetLeft(h), h.GetTop(h)) == (900, 700)


# Beside the window wherever it goes, and clear of its tabs (2026-12-21) ----------------------------------

def test_it_follows_when_the_window_moves(hp):
    window = hp.G.UIStub.MakeProfessionFrame("ProfessionsFrame")
    h = hp.show()
    window.ClearAllPoints(window)
    window.SetPoint(window, "TOPLEFT", hp.G.UIParent, "TOPLEFT", 420, -180)      # another game window pushed it
    assert h.GetLeft(h) == window.GetRight(window) + gap(hp), "no redraw needed"
    assert h.GetTop(h) == window.GetTop(window)


def tab(hp, field, name, beyond, shown=True):
    """One of the game's tabs, sticking out past the window's right edge."""
    hp.lua.execute(f"""
        local tab = CreateFrame("Button", "{name}", ProfessionsFrame)
        tab:SetSize({beyond}, 40)
        tab:SetPoint("TOPLEFT", ProfessionsFrame, "TOPRIGHT", 0, -40)
        tab:SetShown({str(shown).lower()})
        {field}""")


def test_it_leaves_the_windows_own_tabs_free(hp):
    window = hp.G.UIStub.MakeProfessionFrame("ProfessionsFrame")
    tab(hp, "ProfessionsFrame.ProfessionsOverviewTab = tab", "Overview", 32)
    h = hp.show()
    assert h.GetLeft(h) == window.GetRight(window) + 32 + gap(hp)
    # a profession learned later brings a tab of its own, seen at the next redraw
    tab(hp, "ProfessionsFrame.rightProfessionTabs = { tab }", "Cooking", 40)
    h = hp.show()
    assert h.GetLeft(h) == window.GetRight(window) + 40 + gap(hp)
    hp.G.Cooking.Hide(hp.G.Cooking)
    hp.G.Overview.Hide(hp.G.Overview)
    h = hp.show()
    assert h.GetLeft(h) == window.GetRight(window) + gap(hp), "hidden tabs take no room"


def test_a_window_with_tabs_that_cannot_be_measured_still_gets_the_panel(hp):
    hp.G.UIStub.MakeProfessionFrame("ProfessionsFrame")
    hp.lua.execute("ProfessionsFrame.rightProfessionTabs = { {} }")
    h = hp.show()
    assert h.IsShown(h) is True
    assert h.GetRight(h) <= hp.G.UIParent.GetWidth(hp.G.UIParent)
