"""What a material is worth, and a levelling path that sticks with a recipe.

Owner's report from the game (2026-11-29): the advice went back and forth
between recipes and picked awkward, costly crafts. Cause: the path chose a
recipe afresh at every skill point, and judged cost by counting materials (a
bolt made of four cloth counted the same as one thread), or, with Auctionator,
charged anything without a price the dearest price in sight."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "ForeverCompendium_Data"

# A tiny pack: cloth (not sold, vendors pay 10), thread (sold for 5), a bolt made
# of 2 cloth, a rare drop vendors pay 100 for, and an item nothing is known about.
TINY = r"""
FCData = {
  professions = { [1] = { name = "Testing", kind = "craft" } },
  items = {
    [10] = { name = "Cloth", quality = 1, sell = 10 },
    [11] = { name = "Thread", quality = 1, sell = 1 },
    [12] = { name = "Bolt", quality = 1, sell = 20 },
    [13] = { name = "Rare Silk", quality = 1, sell = 100 },
    [14] = { name = "Mystery", quality = 1 },
    [15] = { name = "Twin Bolt", quality = 1 },
  },
  sources = { [11] = { vendorPrice = 5, vendors = { { npc = 1, price = 5 } } } },
  recipes = {
    [100] = { name = "Bolt", skillLine = 1, yellow = 20, grey = 40, learn = 1, how = { "trainer" }, makes = 12, mats = { 10, 2 } },
    [101] = { name = "Twin Bolt", skillLine = 1, yellow = 20, grey = 40, learn = 1, how = { "trainer" }, makes = 15, makesCount = 2, mats = { 10, 2 } },
  },
  byProfession = { [1] = { 100, 101 } },
  byProduct = { [12] = { 100 }, [15] = { 101 } },
  usedIn = {},
}
"""


@pytest.fixture
def tiny(fc):
    fc.load_core()
    fc.lua.execute(TINY)
    fc.ns.Data = fc.lua.globals().FCData
    return fc


def auctionator(fc, prices):
    """Install a stand-in Auctionator that knows these item prices (copper)."""
    fc.lua.globals().AuctionPrices = fc.lua.table_from(prices)
    fc.lua.execute("""
        Auctionator = { API = { v1 = { GetAuctionPriceByItemID = function(_, item) return AuctionPrices[item] end } } }""")


# What one of an item is worth --------------------------------------------------------

def test_a_vendor_item_is_worth_its_vendor_price(tiny):
    assert tuple(tiny.ns.Prices.Estimate(11)) == (5, "vendor")


def test_without_auctionator_a_gathered_item_is_valued_from_what_vendors_pay(tiny):
    assert tuple(tiny.ns.Prices.Estimate(10)) == (40, "estimate"), "four times its sell value"
    assert tuple(tiny.ns.Prices.Estimate(13)) == (400, "estimate")


def test_a_crafted_material_is_worth_what_goes_into_it(tiny):
    assert tuple(tiny.ns.Prices.Estimate(12)) == (80, "crafted"), "2 cloth at 40, not its own sell value"
    assert tuple(tiny.ns.Prices.Estimate(15)) == (40, "crafted"), "the recipe makes two"


def test_auction_prices_win_over_estimates(tiny):
    auctionator(tiny, {10: 7, 13: 900})
    assert tuple(tiny.ns.Prices.Estimate(10)) == (7, "auction")
    assert tuple(tiny.ns.Prices.Estimate(12)) == (14, "crafted"), "the bolt follows the cloth's auction price"


def test_buying_the_finished_material_wins_when_it_is_cheaper_than_making_it(tiny):
    auctionator(tiny, {10: 50, 12: 30})
    assert tuple(tiny.ns.Prices.Estimate(12)) == (30, "auction")


def test_an_item_nothing_is_known_about_has_no_estimate(tiny):
    assert tiny.ns.Prices.Estimate(14) is None
    assert tiny.ns.Prices.Estimate(999) is None


def test_a_recipe_that_needs_its_own_product_does_not_loop(tiny):
    tiny.lua.execute("FCData.recipes[100].mats = { 12, 1 }")
    assert tuple(tiny.ns.Prices.Estimate(12)) == (80, "estimate"), "falls back to its sell value"


# The path sticks with a recipe ----------------------------------------------------------

# A: cheapest early, fades after 20. C: a short bargain at 25-28. B: steady, slightly dearer.
# Picking afresh at every point gives A, B, C, B: B twice, the first time for two points.
FLIP = r"""
local function rec(name, yellow, grey, learn, cost)
  return { name = name, skillLine = 1, yellow = yellow, grey = grey, learn = learn, how = { "trainer" }, mats = { cost, 1 } }
end
FCData = {
  professions = { [1] = { name = "Testing", kind = "craft" } },
  items = {},
  sources = {},
  recipes = { [201] = rec("A", 20, 40, 1, 1000), [202] = rec("B", 60, 80, 1, 1100), [203] = rec("C", 27, 29, 25, 900) },
  byProfession = { [1] = { 201, 202, 203 } },
  byProduct = {}, usedIn = {},
}
"""


@pytest.fixture
def flip(fc):
    fc.load_core()
    fc.lua.execute(FLIP)
    fc.ns.Data = fc.lua.globals().FCData
    return fc


FACE_VALUE = "function(item) return item end"   # a material's id is its cost


def runs(fc, skill_line, start, end, cost=FACE_VALUE):
    steps = fc.lua.eval(f"function(ns, a, b, c) return ns.Path.Build(a, b, c, {{}}, {cost}, 300) end")(
        fc.ns, skill_line, start, end)
    return [(s.spell, s["from"], s.to) for s in steps.values() if s.kind == "craft"]


def test_the_path_does_not_come_back_to_a_recipe_it_left(flip):
    spells = [r[0] for r in runs(flip, 1, 1, 40)]
    assert len(spells) == len(set(spells)), spells


def test_the_path_still_covers_every_point(flip):
    got = runs(flip, 1, 1, 40)
    assert got[0][1] == 1 and got[-1][2] == 40
    assert all(a[2] == b[1] for a, b in zip(got, got[1:])), got


def test_a_clearly_cheaper_recipe_is_still_taken(flip):
    flip.lua.execute("FCData.recipes[203].mats = { 100, 1 }; FCData.recipes[203].grey = 45; FCData.recipes[203].yellow = 40")
    assert 203 in [r[0] for r in runs(flip, 1, 1, 40)]


def test_cost_counts_what_a_material_is_made_of(tiny):
    """Three bolts (six cloth) are dearer than four loose cloth, whatever the number of materials."""
    tiny.lua.execute("""
        FCData.recipes[300] = { name = "From bolts", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, mats = { 12, 3 } }
        FCData.recipes[301] = { name = "From cloth", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, mats = { 10, 4, 11, 2 } }
        FCData.byProfession[1] = { 300, 301 }""")
    estimate = "function(item) return ns.Prices.Estimate(item) end"
    steps = tiny.lua.eval("function(ns) return ns.Path.Build(1, 40, 50, {}, " + estimate + ", 300) end")(tiny.ns)
    assert [s.spell for s in steps.values() if s.kind == "craft"] == [301]


# On the real data ---------------------------------------------------------------------------

@pytest.fixture
def real(fc):
    if not (PACK / "ForeverCompendium_Data.toc").exists():
        pytest.skip("ForeverCompendium_Data is absent")
    fc.load_core()
    for line in (PACK / "ForeverCompendium_Data.toc").read_text(encoding="utf-8").splitlines():
        if line.strip().endswith(".lua"):
            fc._run(PACK / line.strip(), ("ForeverCompendium_Data", fc.lua.table()))
    fc.ns.Data = fc.lua.globals().FCData
    return fc


ESTIMATE = "function(item) return ns.Prices.Estimate(item) end"


def real_runs(fc, skill_line, start, end):
    steps = fc.lua.eval("function(ns, a, b, c) return ns.Path.Build(a, b, c, {}, " + ESTIMATE + ", 300) end")(
        fc.ns, skill_line, start, end)
    return [(fc.ns.Recipes.Get(s.spell).name, s["from"], s.to) for s in steps.values() if s.kind == "craft"]


@pytest.mark.parametrize("skill_line", [197, 164, 165, 171, 333, 202])
def test_no_profession_path_returns_to_a_recipe(real, skill_line):
    names = [r[0] for r in real_runs(real, skill_line, 1, 300)]
    assert len(names) == len(set(names)), names


def test_tailoring_no_longer_asks_for_spiders_silk_or_potions(real):
    names = [r[0] for r in real_runs(real, 197, 1, 300)]
    assert "Gloves of Meditation" not in names, "needs an alchemist's elixir per pair"
    assert "Lesser Wizard's Robe" not in names, "needs Spider's Silk"
    assert "Long Silken Cloak" not in names, "needs a Mana Potion per cloak"
    assert "Earthen Vest" not in names, "needs Elemental Earth"


def test_tailoring_runs_are_long_enough_to_follow(real):
    got = real_runs(real, 197, 1, 225)
    short = [r for r in got if r[2] - r[1] < 4 and r[2] not in (75, 150, 225) and r[1] not in (75, 150)]
    assert len(short) <= 1, short
    assert len(got) <= 16, got


# Materials you make on the way ---------------------------------------------------------------

def test_making_a_material_you_will_need_anyway_counts_as_free(tiny):
    """Bolts are needed by the next recipe, so making them is skill for nothing: the path starts there."""
    tiny.lua.execute("""
        FCData.recipes[100].yellow, FCData.recipes[100].grey = 15, 30
        FCData.recipes[300] = { name = "Robe", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, mats = { 12, 1, 11, 1 } }
        FCData.byProfession[1] = { 100, 300 }
        FCData.usedIn = { [12] = { 300 }, [10] = { 100 }, [11] = { 300 } }""")
    estimate = "function(item) return ns.Prices.Estimate(item) end"
    steps = tiny.lua.eval("function(ns) return ns.Path.Build(1, 1, 40, {}, " + estimate + ", 300) end")(tiny.ns)
    crafts = [(s.spell, s["from"]) for s in steps.values() if s.kind == "craft"]
    assert crafts[0] == (100, 1) and crafts[-1][0] == 300 and len(crafts) == 2, crafts


def test_a_product_nothing_in_the_profession_uses_is_not_free(tiny):
    tiny.lua.execute("""
        FCData.recipes[300] = { name = "Robe", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, mats = { 11, 1 } }
        FCData.byProfession[1] = { 100, 300 }
        FCData.usedIn = { [10] = { 100 }, [11] = { 300 } }""")
    estimate = "function(item) return ns.Prices.Estimate(item) end"
    steps = tiny.lua.eval("function(ns) return ns.Path.Build(1, 1, 40, {}, " + estimate + ", 300) end")(tiny.ns)
    assert [s.spell for s in steps.values() if s.kind == "craft"] == [300], "thread at 5 beats two cloth at 40"


# Easiest, not only cheapest -------------------------------------------------------------------

EASE = """
    FCData.items[20] = { name = "Ore", quality = 1, sell = 10 }
    FCData.items[21] = { name = "Gem", quality = 1, sell = 10 }
    FCData.items[22] = { name = "Elixir", quality = 1, sell = 10 }
    FCData.recipes[400] = { name = "Elixir", skillLine = 2, yellow = 20, grey = 40, makes = 22, mats = { 21, 1 } }
    FCData.byProduct[22] = { 400 }
    FCData.recipes[300] = { name = "Plain", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, mats = { 20, %s } }
    FCData.recipes[301] = { name = "Fiddly", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, mats = { %s } }
    FCData.byProfession[1] = { 300, 301 }"""


def picked(tiny):
    estimate = "function(item) return ns.Prices.Estimate(item) end"
    steps = tiny.lua.eval("function(ns) return ns.Path.Build(1, 40, 50, {}, " + estimate + ", 300) end")(tiny.ns)
    return [s.spell for s in steps.values() if s.kind == "craft"]


def test_at_the_same_cost_fewer_kinds_of_material_wins(tiny):
    tiny.lua.execute(EASE % ("4", "20, 2, 21, 2"))       # both 160 copper; Fiddly needs ore and gems
    assert picked(tiny) == [300]


def test_an_extra_kind_of_material_must_save_a_quarter_to_be_worth_it(tiny):
    tiny.lua.execute(EASE % ("5", "20, 2, 21, 2"))       # Plain 200, Fiddly 160: 20% cheaper, not enough
    assert picked(tiny) == [300]
    tiny.lua.execute(EASE % ("6", "20, 2, 21, 2"))       # Plain 240, Fiddly 160: a third cheaper
    assert picked(tiny) == [301]


def test_a_recipe_needing_another_crafters_product_is_a_last_resort(tiny):
    """Without an auction price there is no telling what an alchemist's elixir costs you,
    and it cannot be gathered: such a recipe is used only when there is nothing else."""
    tiny.lua.execute(EASE % ("20", "20, 3, 22, 1"))      # Plain 800, Fiddly 160 by estimate: still Plain
    assert picked(tiny) == [300]
    tiny.lua.execute("FCData.byProfession[1] = { 301 }")
    assert picked(tiny) == [301], "nothing else gives skill"


def test_with_an_auction_price_it_is_only_a_matter_of_money(tiny):
    auctionator(tiny, {22: 10, 20: 40})
    tiny.lua.execute(EASE % ("6", "20, 3, 22, 1"))       # Plain 240; Fiddly 130, three kinds: taken as 195
    assert picked(tiny) == [301]


def test_bars_smelted_by_a_gathering_profession_are_an_ordinary_material(tiny):
    tiny.lua.execute(EASE % ("6", "20, 3, 22, 1"))
    tiny.lua.execute('FCData.professions[2] = { name = "Mining", kind = "gather" }')
    assert picked(tiny) == [301], "160 for two kinds, taken as 200, against 240"


def test_vendor_goods_do_not_count_as_a_kind(tiny):
    tiny.lua.execute(EASE % ("4", "20, 3, 11, 2"))       # Fiddly: 3 ore and 2 thread from the vendor = 130
    assert picked(tiny) == [301]
