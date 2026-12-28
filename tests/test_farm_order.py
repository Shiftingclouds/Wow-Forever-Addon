"""Farms & gold: how hard each place is, "Closest to me" and "Most money now" (owner's requests, 2026-12-24)."""
import pytest

from letters import cut_off, overlaps, use_real_widths
from test_farms import install_market, page, rows, setup  # noqa: F401  (fixtures)


@pytest.fixture
def land(setup):
    """Two zones side by side, 1000 yards each way, and one across the sea; the player in the middle of the first."""
    fc = setup
    fc.lua.execute("""
        local d = ...
        d.maps[947] = {name="Azeroth"}
        d.maps[1415] = {name="Eastern Kingdoms", parent=947}
        d.maps[1414] = {name="Kalimdor", parent=947}
        d.maps[1420] = {name="Tirisfal Glades", low=1, high=10, parent=1415, rect={0,1000,0,1000}}
        d.maps[1421] = {name="Silverpine Forest", low=10, high=20, parent=1415, rect={0,1000,1000,2000}}
        d.maps[1411] = {name="Durotar", low=1, high=10, parent=1414, rect={0,1000,0,1000}}
        d.npcs[113] = {name="Boar", min=5, max=6}
        d.npcs[114] = {name="Chief", min=9, max=9, rank=1}
        d.npcs[115] = {name="Baron", min=5, max=5}
        table.insert(d.farms[2996], {kind="skin", npc=113, map=1411, n=9, points={.5,.5}, pct=100, skill=1})
        table.insert(d.farms[2589], {kind="drop", npc=114, map=1420, n=9, points={.5,.51}, pct=90})
        table.insert(d.farms[2589], {kind="drop", npc=115, map=1420, n=9, points={.5,.52}, pct=90, event="a feast"})
    """, fc.ns.Data)
    fc.where = {"map": 1420, "x": .5, "y": .5}
    fc.game(Zone=lambda: fc.lua.table_from(fc.where))
    fc.ns.State.Refresh()
    return fc


def names(found):
    return [r.e.source for r in found]


# How hard ------------------------------------------------------------------------------------------

def test_every_place_says_how_hard_it_is(land):
    grade = {r.e.source: (r.grade, r.lack) for r in rows(land)}
    assert grade == {"Farmer": ("easy", None), "Scout": ("easy", None), "Mage": ("group", None),
                     "Chief": ("group", None), "Baron": ("easy", None),
                     "Test plant": ("skill", "needs Herbalism 50"), "Boar": ("skill", "needs Skinning 1")}
    land.game(Level=lambda: 17)
    land.ns.State.Refresh()
    assert {r.e.source: r.grade for r in rows(land)}["Mage"] == "effort"


def test_my_level_and_skills_goes_by_the_same_words(land):
    assert set(names(rows(land, mine=True))) == {"Farmer", "Scout", "Baron"}
    land.game(Level=lambda: 17)
    land.ns.State.Refresh()
    assert "Mage" in names(rows(land, mine=True)), "with effort is still within reach"


# Closest -------------------------------------------------------------------------------------------

def test_closest_first_and_what_is_too_hard_behind_it(land):
    found = rows(land, sort="near")
    # Farmer (.4,.2) and (.2,.5); Scout (.1,.4). Then the Mage and the plant, the event, and never the sea first
    assert names(found)[:2] == ["Farmer", "Scout"]
    assert names(found)[-1] == "Baron", "only there at a feast"
    hard = names(found)[2:-1]
    assert hard[0] == "Chief" and hard[-1] == "Boar", "10 yards away, and across the sea"


def test_it_says_how_far_and_which_way_to_the_nearest_of_its_points(land):
    found = {r.e.source: r for r in rows(land, sort="near")}
    farmer = found["Farmer"]
    assert farmer.point == 1 and farmer.far == "300 yards west"
    assert found["Boar"].far == "in Kalimdor"
    land.where = {"map": 1420, "x": .4, "y": .3}
    farmer = {r.e.source: r for r in rows(land, sort="near")}["Farmer"]
    assert farmer.point == 2 and farmer.far == "100 yards north", "where the player stands now, not a while ago"


def test_without_a_place_there_is_no_closest(land):
    land.where = {"map": 1420, "inInstance": True}
    found = rows(land, sort="near")
    assert len(found) == 7 and all(r.far is None for r in found)
    assert names(found) == names(rows(land))


# Money ---------------------------------------------------------------------------------------------

def test_most_money_first_one_place_for_each_material(land):
    install_market(land)
    land.game(Professions=lambda: land.lua.table(land.lua.table(skillLine=182, skill=50)))
    land.ns.State.Refresh()
    found = rows(land, sort="money")
    # the plant: 390 each time; Linen from the Farmer: 40% of 100
    assert [(r.item, r.e.source, r.worth) for r in found] == [(2996, "Test plant", 390), (2589, "Farmer", 40)]
    land.lua.globals().asks[2589] = 2000
    assert [r.item for r in rows(land, sort="money")] == [2589, 2996], "the prices of now"


def test_a_dear_thing_that_hardly_ever_drops_does_not_come_first(land):
    install_market(land)
    land.lua.execute("""
        local d = ...
        asks[2320], days[2320] = 90000, 0
        d.farms[2320] = {{kind="drop", npc=110, map=1420, n=9, points={.5,.5}, pct=.02}}
    """, land.ns.Data)
    found = rows(land, sort="money")
    worth = {r.item: r.worth for r in found}
    assert worth[2320] == pytest.approx(18) and [r.item for r in found].index(2320) > 0


def test_without_an_auction_price_it_counts_what_a_vendor_pays(land):
    land.lua.execute("local d = ...; d.items[2589].sell = 13; d.items[2996].sell = nil", land.ns.Data)
    found = rows(land, sort="money")
    assert [(r.item, r.worth, r.paid) for r in found] == [(2589, pytest.approx(5.2), 13)]
    install_market(land)
    land.lua.globals().asks[2589] = 5
    assert {r.item: r.paid for r in rows(land, sort="money")}[2589] == 13, "nobody sells it for less than that"


# The page ------------------------------------------------------------------------------------------

def shown(f):
    return [r for r in f.list.rows.values() if r.IsShown(r)]


def test_the_words_stand_on_the_rows_in_colour(page):
    color = lambda t: list(t.label.textColor.values())[:3]
    theme = lambda name: list(page.ns.Theme.color[name].values())[:3]
    page.lua.globals().SlashCmdList.FOREVERCOMPENDIUM("farm")
    f = page.ns.UI.PageFrame("farms")
    said = {r.record.e.source: r.grade for r in shown(f)}
    assert said["Guardian"].label.text == "easy" and color(said["Guardian"]) == theme("good")
    page.lua.globals().SlashCmdList.FOREVERCOMPENDIUM("farm fel vein")
    said = {r.record.e.source: r.grade for r in shown(f)}
    assert said["Fel Vein"].label.text == "needs Mining 1" and color(said["Fel Vein"]) == theme("warn")
    page.lua.globals().SlashCmdList.FOREVERCOMPENDIUM("farm")
    page.game(Level=lambda: 2)
    page.ns.State.Refresh()
    f.Apply(f, False)
    assert "Guardian" not in {r.record.e.source for r in shown(f)}, "left out by itself"
    f.filters.mine.Click(f.filters.mine)
    said = {r.record.e.source: r.grade for r in shown(f)}
    assert said["Guardian"].label.text == "not alone" and color(said["Guardian"]) == theme("bad")


def test_the_two_orders_are_chips_and_only_one_is_on(page):
    install_market(page)
    page.lua.globals().SlashCmdList.FOREVERCOMPENDIUM("farm")
    page.lua.execute("(...).maps[1420].rect = {0,1000,0,1000}", page.ns.Data)
    f = page.ns.UI.PageFrame("farms")
    near, money = f.orders.near, f.orders.money
    assert (near.label.text, money.label.text) == ("Closest to me", "Most money now")
    near.Click(near)
    assert f.opt.sort == "near" and near.selected and not money.selected and f.reset.IsShown(f.reset)
    assert "losest first" in f.note.text
    money.Click(money)
    assert f.opt.sort == "money" and money.selected and not near.selected
    assert "ost money first" in f.note.text
    assert shown(f)[0].value.text.startswith("~") and "a " in shown(f)[0].value.text
    money.Click(money)
    assert f.opt.sort is None
    near.Click(near)
    f.reset.Click(f.reset)
    assert f.opt.sort is None
    f.SetMode(f, "runs")
    assert not near.IsShown(near) and not money.IsShown(money)


def test_closest_pins_the_nearest_spot(page):
    page.lua.globals().SlashCmdList.FOREVERCOMPENDIUM("farm guardian")
    page.lua.execute("""
        local d = ...
        d.maps[1420].rect, d.maps[1420].parent = {0,1000,0,1000}, 1415
        d.farms[2589][1].points = {.2,.5, .6,.46}
    """, page.ns.Data)
    f = page.ns.UI.PageFrame("farms")
    f.orders.near.Click(f.orders.near)
    row = shown(f)[0]
    assert row.action.label.text == "Pin 2/2" and "60.0, 46.0" in row.details.text
    assert row.value.text == "50 yards south"


@pytest.mark.parametrize("width", (960, 1300))
def test_nothing_on_the_page_is_cut_or_covered(page, width):
    use_real_widths(page.lua)
    install_market(page)
    page.lua.globals().SlashCmdList.FOREVERCOMPENDIUM("farm")
    window = page.ns.UI.frame
    window.SetSize(window, width, 680)
    f = page.ns.UI.PageFrame("farms")
    for order in ("near", "money"):
        f.orders[order].Click(f.orders[order])
        chips = [f.orders.near, f.orders.money, f.filters.here, f.filters.mine, f.filters.reports]
        for a, b in zip(chips, chips[1:]):
            assert a.GetRight(a) <= b.GetLeft(b) or a.GetBottom(a) >= b.GetTop(b)
        assert max(c.GetRight(c) for c in chips) <= f.GetRight(f) + .01
        for r in shown(f):
            assert overlaps(page.lua, r) == []
