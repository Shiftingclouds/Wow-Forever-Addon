"""The town checklist: what to do before leaving (owner's request, 2026-12-28)."""
import pytest

from conftest import FC
from test_farms import setup  # noqa: F401  (fixture)
from test_leveling import WORLD, quests  # noqa: F401  (fixture)

TOWN = """
    local d = ...
    local function person(id, name, sub, x, y, side) d.npcs[id] = {name=name, sub=sub, side=side, spots={{1420, x, y}}} end
    person(900, "Bank Lady", "Banker", .51, .5)
    person(901, "Smith", "Weaponsmith", .5, .51)
    person(902, "Teacher", "Tailor", .52, .5)
    person(903, "Enemy", "Weaponsmith", .5, .5, "A")
    person(904, "Hermit", "General Goods", .9, .1)
    person(905, "Shop", "Trade Supplies", .49, .5)
    d.npcSells[901], d.npcSells[903], d.npcSells[904], d.npcSells[905] = {1}, {1}, {1}, {2320}
    d.npcTrains[902] = 197
    d.sources[2320] = {vendors={{npc=904, price=10}, {npc=905, price=10}}, vendorPrice=10}
    d.sources[6270] = {vendors={{npc=905, price=200}}, vendorPrice=200}
    d.items[6270] = {name="Pattern: Blue Vest", quality=1}
    d.ranks = {[197]={{cap=75, from=1, how="trainer", name="Apprentice"}, {cap=150, from=50, how="trainer", name="Journeyman", cost=500, trainers={902}},
        {cap=225, from=125, how="trainer", name="Expert", trainers={902}}}}
    local function recipe(id, name, more)
        local r = {name=name, spell=id, skillLine=197, learn=10, yellow=100, grey=150, mats={2320, 1}, how={"trainer"}}
        for k, v in pairs(more) do r[k] = v end
        d.recipes[id] = r
        table.insert(d.byProfession[197], id)
    end
    recipe(70001, "Robe A", {trainers={902}, trainCost=100})
    recipe(70002, "Robe B", {trainers={902}, trainCost=50})
    recipe(70003, "Hard Robe", {trainers={902}, learn=300})
    recipe(70004, "Blue Vest", {recipeItems={6270}, how={"vendor"}})
"""


def prepare(fc):
    fc.lua.execute(TOWN, fc.ns.Data)
    fc.known, fc.whole, fc.free, fc.at = set(), .9, 20, (1420, .5, .5)
    fc.game(Professions=lambda: fc.lua.table(fc.lua.table(skillLine=197, skill=60, max=75, name="Tailoring")),
            KnowsSpell=lambda s: s in fc.known, Durability=lambda: fc.whole, FreeSlots=lambda: fc.free,
            InCombat=lambda: False, OnTaxi=lambda: False,
            Zone=lambda: fc.lua.table(map=fc.at[0], x=fc.at[1], y=fc.at[2], name="Tirisfal Glades", inInstance=False))
    fc.ns.State.Refresh()
    return fc


@pytest.fixture
def town(quests):  # noqa: F811
    return prepare(quests)


def listed(fc):
    T = fc.ns.Town
    return {(r.kind, r.text): r.note for r in T.List(T.At(fc.ns.Game.Zone())).values()}


def test_where_a_town_begins_and_ends(town):
    T, zone = town.ns.Town, lambda y: town.lua.table(map=1420, x=.5, y=y)
    brill = T.At(zone(.5))
    assert brill.name == "Brill"
    assert T.At(zone(.6)) is None, "300 yards out"
    assert T.At(zone(.6), brill).name == "Brill", "but not left yet"
    assert T.At(zone(.62), brill) is None
    assert T.At(town.lua.table(map=1420, x=.9, y=.9)) is None, "a lone quest giver is no town"
    assert T.At(town.lua.table(map=1420, x=.5, y=.5, inInstance=True)) is None


def test_what_to_do_in_town(town):
    town.log, town.done = {1: "ready"}, {2, 4}
    assert not [k for k in listed(town) if k[0] == "handin"], "the map shows those: only when asked for"
    town.ns.Options.Set("town_handin", True)
    found = listed(town)
    assert found[("handin", "Hand in to Deathguard")] == "Bats (800 XP)"
    assert ("train", "Tailoring: become Journeyman") in found
    new = next(note for (kind, text), note in found.items() if kind == "train" and "to learn" in text)
    assert "Robe" in new
    assert found[("buy", "Buy Pattern: Blue Vest")].startswith("Shop, ")
    assert not [k for k in found if k[0] in ("repair", "sell", "bank")]
    assert next(iter(found))[0] == "handin", "that comes first"


def test_done_things_leave_the_list(town):
    town.known = {70001, 70002, 70004}
    before = listed(town)
    assert not [t for _, t in before if "Blue Vest" in t]
    town.game(Professions=lambda: town.lua.table(town.lua.table(skillLine=197, skill=60, max=150, name="Tailoring")))
    town.ns.State.Refresh()
    assert not [t for _, t in listed(town) if "become" in t], "Expert needs 125"


def test_repairs_and_full_bags(town):
    town.whole, town.free = .34, 2
    found = listed(town)
    assert found[("repair", "Repair")] == "Smith, the worst piece is at 34%", "never the other side's"
    assert found[("sell", "Empty your bags")].startswith("2 places left")


def test_the_pinned_batch_takes_from_the_bank_first(town):
    town.ns.State.SetPin(70001, 10)
    town.game(BagCount=lambda i: 0, TotalCount=lambda i: 4 if i == 2320 else 0)
    town.ns.State.Refresh()
    found = {text for _, text in listed(town)}
    assert {"Take 4 Coarse Thread from the bank", "Buy 6 Coarse Thread"} <= found


def test_a_city_is_all_of_its_map(town):
    town.lua.execute("local d = ... d.maps[1458] = {name='Undercity', parent=1415, rect={0,900,7000,7900}} d.npcs[900].spots = {{1458, .1, .9}}", town.ns.Data)
    city = town.ns.Town.At(town.lua.table(map=1458, x=.9, y=.1))
    assert (city.name, city.city) == ("Undercity", True)


# The card --------------------------------------------------------------------------------------------

@pytest.fixture
def card():
    fc = FC()
    fc.load_all()
    fc.ns.UI.EnsureData()
    fc.lua.execute(WORLD, fc.ns.Data)
    fc.log, fc.done = {1: "ready"}, set()
    fc.game(Faction=lambda: "H", Class=lambda: "WARLOCK", ClassID=lambda: 9, RaceID=lambda: 5, Level=lambda: 10,
            Experience=lambda: (100, 1000, 0), Resting=lambda: False, WornLevel=lambda slot: 10, UpgradeGain=lambda i: None,
            QuestLog=lambda: fc.lua.table_from(fc.log), QuestsDone=lambda: fc.lua.table_from({i: True for i in fc.done}),
            Character=lambda: "Test-A", BagCount=lambda i: 0, TotalCount=lambda i: 0)
    prepare(fc)
    fc.C = fc.ns.UI.TownCard
    fc.frame = lambda: fc.lua.globals().ForeverCompendiumTownCard
    fc.up = lambda: fc.frame() is not None and fc.frame().IsShown(fc.frame())
    return fc


def test_it_comes_in_town_and_goes_when_leaving(card):
    card.C.Show()
    assert card.up() and card.frame().title.text == "Before you leave Brill"
    card.at = (1420, .1, .1)
    card.C.Look()
    assert not card.up()
    card.at = (1420, .5, .5)
    card.C.Look()
    assert card.up()


def test_the_x_lasts_until_the_next_visit(card):
    card.C.Show()
    card.frame().close.Click(card.frame().close)
    card.C.Refresh()
    card.C.Look()
    assert not card.up()
    card.at = (1420, .1, .1)
    card.C.Look()
    card.at = (1420, .5, .5)
    card.C.Look()
    assert card.up()


def test_a_click_pins_the_place(card):
    card.lua.execute("local ns = ... ns.Waypoint.Place = function(m, x, y, l) placed = l return true end", card.ns)
    card.ns.Options.Set("town_handin", True)
    card.C.Show()
    row = card.frame().rows[1]
    row.Click(row)
    assert card.lua.globals().placed == "Deathguard"


def test_not_in_a_fight_nor_on_a_flight(card):
    card.C.Show()
    card.at = (1420, .1, .1)
    card.C.Look()
    card.game(InCombat=lambda: True)
    card.at = (1420, .5, .5)
    card.C.Look()
    assert not card.up()
    card.game(InCombat=lambda: False, OnTaxi=lambda: True)
    card.C.Look()
    assert not card.up()
    card.game(OnTaxi=lambda: False)
    card.C.Refresh()
    assert card.up()


def test_it_can_be_switched_off_and_the_command_brings_it_back(card):
    card.C.Show()
    card.C.Toggle()
    assert not card.up() and card.ns.DB().townOff
    card.lua.globals().SlashCmdList.FOREVERCOMPENDIUM("town")
    assert card.up() and not card.ns.DB().townOff


def test_each_kind_of_line_can_be_switched_off(town):
    town.whole, town.free = .34, 2
    kinds = {k for k, _ in listed(town)}
    assert {"take", "train", "buy", "repair", "sell"} <= kinds
    for key in ("town_take", "town_train", "town_recipe", "town_repair", "town_sell"):
        town.ns.Options.Set(key, False)
    assert listed(town) == {}
    town.ns.Options.Set("town_repair", True)
    town.ns.Options.Set("townWorn", .25)
    assert listed(town) == {}, "34% is not worn enough then"


def test_a_locked_card_and_its_size(card):
    card.ns.Options.Set("townScale", 1.25)
    card.C.Show()
    frame = card.frame()
    assert frame.scale == 1.25
    card.ns.Options.Set("locked", True)
    frame.scripts.OnDragStart(frame)
    assert not frame.dragging


def test_a_missing_tool_is_on_the_list(town):
    town.lua.execute("local d = ... d.sources[2901] = {vendors={{npc=905, price=80}}, vendorPrice=80} d.items[2901] = {name='Mining Pick'}", town.ns.Data)
    town.have = {}
    town.game(Professions=lambda: town.lua.table(town.lua.table(skillLine=186, skill=60, max=75, name="Mining")),
              TotalCount=lambda i: town.have.get(i, 0))
    town.ns.State.Refresh()
    found = lambda: [text for kind, text in listed(town) if kind == "buy"]
    assert "Buy a Mining Pick" in found()
    town.have = {778: 1}        # a Kobold Excavation Pick does it too
    assert "Buy a Mining Pick" not in found()
    town.have = {}
    town.ns.Options.Set("town_tool", False)
    assert "Buy a Mining Pick" not in found()
