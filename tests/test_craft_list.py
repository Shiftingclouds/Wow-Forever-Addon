"""The rows of the Crafting page (Core/CraftList.lua).

Owner's request from the game (2026-11-29): the Crafting tab should start from
the character's own professions; "what I can make" should be what gives a
skill-up; and a filter should show every craft I can do, what it sells for and
whether it can be disenchanted."""
import pytest

BOLT, CLOAK = 2963, 2387            # Bolt of Linen Cloth (2 Linen Cloth), Linen Cloak (1 bolt, 1 thread)
LINEN, THREAD, BOLT_ITEM = 2589, 2320, 2996


@pytest.fixture
def cl(fc, state):
    fc.load_core()
    fc.data()
    fc.bags = {LINEN: 7, THREAD: 3}
    fc.known = {BOLT, CLOAK}
    fc.game(BagCount=lambda i: fc.bags.get(i, 0), TotalCount=lambda i: fc.bags.get(i, 0),
            KnowsSpell=lambda s: s in fc.known)

    def rows(mode, skill=40, skill_line=None, text="", professions=None):
        profs = [(197, "Tailoring", skill, 75)] if professions is None else professions
        return list(fc.ns.CraftList.Build(state(professions=profs), mode, skill_line, text).values())
    fc.rows = rows
    return fc


def test_gives_skill_lists_every_known_recipe_that_still_gives_skill(cl):
    """Was: only what the bags can make. The owner asked to see the ones without materials too
    (tests/test_wowhead_and_stock.py has the order and the bank and alt counts)."""
    rows = cl.rows("skill")
    assert [(r.spell, r.times, r.colour, r.known) for r in rows] == [(BOLT, 3, "green", True), (CLOAK, 0, "yellow", True)]


def test_a_grey_recipe_is_not_a_skill_up_but_can_still_be_made(cl):
    assert cl.rows("skill", skill=60) == []
    assert [(r.spell, r.colour) for r in cl.rows("make", skill=60)] == [(BOLT, "grey")]


def test_can_make_now_needs_every_material_in_the_bags(cl):
    cl.bags[BOLT_ITEM] = 2
    rows = cl.rows("make")
    assert {r.spell: r.times for r in rows} == {BOLT: 3, CLOAK: 2}


def test_skill_ups_come_first_then_the_most_crafts(cl):
    cl.bags[BOLT_ITEM] = 9
    cl.bags[THREAD] = 9
    cloak = cl.ns.Recipes.Get(CLOAK)
    cloak.yellow, cloak.green, cloak.grey = 45, 60, 75      # orange at 40; the bolt is yellow
    assert [r.spell for r in cl.rows("make")] == [CLOAK, BOLT]


def test_recipes_i_know_ignores_the_bags_and_leaves_out_what_i_do_not_know(cl):
    cl.bags.clear()
    cl.known = {CLOAK}
    rows = cl.rows("known")
    assert [(r.spell, r.times, r.known) for r in rows] == [(CLOAK, 0, True)]


def test_all_recipes_of_one_profession_marks_what_is_known(cl):
    cl.known = {BOLT}
    rows = cl.rows("all", skill_line=197)
    assert {r.spell: r.known for r in rows} == {BOLT: True, CLOAK: False}
    assert [r.name for r in rows] == sorted(r.name for r in rows)


def test_all_professions_lists_every_recipe_with_its_profession(cl):
    rows = cl.rows("all", skill_line=None)
    assert len(rows) == len(list(cl.ns.Data.recipes.keys()))
    by_spell = {r.spell: r for r in rows}
    part = by_spell[2331].professionParts[1]                 # Minor Mana Potion
    assert (part.text, part.page, part.id) == ("Alchemy", "profession", 171)
    assert by_spell[2331].colour is None and by_spell[2331].known is False, "not the character's profession"


def test_my_modes_cover_only_my_professions_unless_one_is_chosen(cl):
    assert {r.skillLine for r in cl.rows("known")} == {197}
    assert cl.rows("known", skill_line=171) == [], "not learned: nothing known there"


def test_a_character_without_professions_has_nothing_of_their_own(cl):
    assert cl.rows("skill", professions=[]) == [] and cl.rows("known", professions=[]) == []
    assert len(cl.rows("all", professions=[])) > 0


def test_the_name_filter(cl):
    assert [r.spell for r in cl.rows("all", text="cloak")] == [CLOAK]
    assert cl.rows("all", text="zzz") == []


def test_what_it_sells_for_is_the_vendor_value_of_everything_one_craft_makes(cl):
    item = cl.ns.Data["items"][BOLT_ITEM]
    item.sell = 40
    cl.ns.Recipes.Get(BOLT).makesCount = 2
    row = [r for r in cl.rows("all", skill_line=197) if r.spell == BOLT][0]
    assert (row.sell, row.sellHow) == (80, "vendor")


def test_with_auctionator_it_is_the_auction_price(cl):
    cl.lua.execute("""
        Auctionator = { API = { v1 = { GetAuctionPriceByItemID = function(_, item) return item == 2996 and 300 or nil end } } }""")
    rows = {r.spell: r for r in cl.rows("all", skill_line=197)}
    assert (rows[BOLT].sell, rows[BOLT].sellHow) == (300, "auction")
    cloak_item = cl.ns.Recipes.Get(CLOAK).makes
    assert rows[CLOAK].sellHow == ("vendor" if cl.ns.Data["items"][cloak_item].sell else None), "no auction price: vendor value"


def test_nothing_to_sell_when_the_recipe_makes_no_item(cl):
    rows = {r.spell: r for r in cl.rows("all")}
    assert rows[7418].sell is None and rows[7418].de is False      # an enchantment


def test_whether_the_product_can_be_disenchanted(cl):
    cloak_item = cl.ns.Recipes.Get(CLOAK).makes
    cl.ns.Data["items"][cloak_item].de = True
    rows = {r.spell: r for r in cl.rows("all", skill_line=197)}
    assert rows[CLOAK].de is True and rows[BOLT].de is False


def test_known_recipes_are_asked_once_per_profession(cl):
    cl.lua.execute("""
        local ns = ...
        KnownCalls = 0
        local known = ns.State.Known
        ns.State.Known = function(...) KnownCalls = KnownCalls + 1; return known(...) end""", cl.ns)
    cl.rows("make")
    assert cl.lua.globals().KnownCalls == 1
    cl.rows("all")
    assert cl.lua.globals().KnownCalls == 2, "only the character's own profession is asked about"


def test_without_the_data_there_are_no_rows(cl):
    cl.ns.Data = None
    assert cl.rows("all") == [] and cl.rows("skill") == []
