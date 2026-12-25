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
  sources = {
    [10] = { drops = { { npc = 1, pct = 40 } } },
    [11] = { vendorPrice = 5, vendors = { { npc = 1, price = 5 } } },
    [13] = { drops = { { npc = 1, pct = 5 } } },
  },
  npcs = { [1] = { name = "Low", min = 10, max = 12 } },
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
  -- every material here is an ordinary drop (one with no known source would be a last resort)
  sources = { [1000] = { drops = { { npc = 1, pct = 30 } } }, [1100] = { drops = { { npc = 1, pct = 30 } } },
    [900] = { drops = { { npc = 1, pct = 30 } } }, [100] = { drops = { { npc = 1, pct = 30 } } } },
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
    """One exception since 2026-11-29: a recipe may be picked up again after a step that makes
    a material of the same profession (bolts), which is skill for work that has to be done anyway."""
    runs = real_runs(real, skill_line, 1, 300)
    names = [r[0] for r in runs]
    for i, name in enumerate(names):
        if name in names[:i]:
            between = names[len(names[:i]) - names[:i][::-1].index(name):i]
            makes = [real.lua.eval("function(ns, n) for _, r in ipairs(ns.Recipes.ForProfession(%d)) do if r.name == n then return r.makes and #ns.Recipes.UsedIn(r.makes) > 0 end end end" % skill_line)(real.ns, n) for n in between]
            assert all(makes), (name, between, names)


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
    FCData.sources[20] = { nodes = { { obj = 1, pct = 100 } } }
    FCData.sources[21] = { drops = { { npc = 1, pct = 10 } } }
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


# Within reach: the owner's report, 2026-11-29 ---------------------------------------------------
# "for 140 it's telling me to make magecloth, which can't be right" (a level 28 tailor at 137).
# Two causes: bolts counted as free because recipes 45 skill points away need them, and a cloth
# that only level 45 creatures drop was valued like any other.

REACH = """
    FCData.npcs[2] = { name = "High", min = 45, max = 46 }
    FCData.sources[13] = { drops = { { npc = 2, pct = 40 } } }"""


def test_a_drop_from_creatures_far_above_you_is_valued_as_hard_to_get(tiny):
    tiny.lua.execute(REACH)
    E = tiny.ns.Prices.Estimate
    assert tuple(E(13)) == (400, "estimate"), "no level given: its plain value"
    assert tuple(E(13, 45)) == (400, "estimate") and tuple(E(13, 42)) == (400, "estimate"), "within three levels: farmable"
    assert tuple(E(13, 28)) == (1600, "estimate"), "level 28 against level 45 creatures: four times as dear"
    assert tuple(E(10, 28)) == (40, "estimate"), "low creatures drop the cloth: untouched"


def test_what_is_made_from_it_is_hard_to_get_too(tiny):
    tiny.lua.execute(REACH)
    tiny.lua.execute("FCData.recipes[100].mats = { 13, 2 }")      # the bolt is now made of two Rare Silk
    assert tuple(tiny.ns.Prices.Estimate(12, 28)) == (3200, "crafted")
    assert tuple(tiny.ns.Prices.Estimate(12, 60)) == (800, "crafted")


def test_an_auction_price_is_a_price_whatever_your_level(tiny):
    tiny.lua.execute(REACH)
    auctionator(tiny, {13: 900})
    assert tuple(tiny.ns.Prices.Estimate(13, 28)) == (900, "auction")


def test_a_material_is_only_free_to_make_when_something_uses_it_soon(tiny):
    """Bolts first is right when the next recipes need bolts; not when the first to need them is 60 points away."""
    tiny.lua.execute("""
        FCData.recipes[100].yellow, FCData.recipes[100].grey = 15, 30          -- the bolt: certain until 15
        FCData.recipes[300] = { name = "Far Robe", skillLine = 1, yellow = 90, grey = 110, learn = 60, how = { "trainer" }, mats = { 12, 1 } }
        FCData.recipes[301] = { name = "Thread Doll", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, mats = { 11, 4 } }
        FCData.byProfession[1] = { 100, 300, 301 }
        FCData.usedIn = { [12] = { 300 }, [10] = { 100 }, [11] = { 301 } }""")
    steps = tiny.lua.eval("function(ns) return ns.Path.Build(1, 1, 40, {}, function(i) return ns.Prices.Estimate(i) end, 300) end")(tiny.ns)
    assert [s.spell for s in steps.values() if s.kind == "craft"] == [301], "4 thread (20) beats 2 cloth (80); the bolts can wait"
    tiny.lua.execute("FCData.recipes[300].learn = 20")            # now a robe at 20 needs them
    steps = tiny.lua.eval("function(ns) return ns.Path.Build(1, 1, 40, {}, function(i) return ns.Prices.Estimate(i) end, 300) end")(tiny.ns)
    assert [s.spell for s in steps.values() if s.kind == "craft"][0] == 100, "needed within 25 points: free skill, made first"


def owner_steps(real, level, state):
    real.game(KnowsSpell=lambda s: False, BagCount=lambda i: 0, TotalCount=lambda i: 0)
    steps, _ = real.ns.ProfessionView.Steps(197, state(level=level, professions=[(197, "Tailoring", 137, 150)]))
    return [(real.ns.Recipes.Get(s.spell).name, s["from"], s.to) for s in steps.values() if s.kind == "craft"]


def test_a_level_28_tailor_at_137_is_not_told_to_make_mageweave(real, state):
    steps = owner_steps(real, 28, state)
    early = [name for name, start, _ in steps if start < 165]
    assert early and not any("Mageweave" in name for name in early), steps[:6]
    assert steps[0][0] in ("Formal White Shirt", "Red Swashbuckler's Shirt", "Silk Headband"), "a silk recipe, from cloth they can get"


def test_a_level_50_tailor_may_be(real, state):
    steps = owner_steps(real, 50, state)
    assert any("Mageweave" in name for name, _, _ in steps), "it is theirs to farm"


def full_path(real, level):
    cost = "function(item) return ns.Prices.Estimate(item, %d) end" % level
    steps = real.lua.eval("function(ns) return ns.Path.Build(197, 1, 300, {}, " + cost + ", 300) end")(real.ns)
    return [(real.ns.Recipes.Get(s.spell).name, s["from"], s.to) for s in steps.values() if s.kind == "craft"]


def test_the_full_tailoring_path_keeps_mageweave_for_when_it_is_needed(real):
    """The whole path from 1, as the "Full path" button shows it: this is where the owner saw it."""
    early = [(name, start) for name, start, _ in full_path(real, 28) if start < 165 and "Mageweave" in name]
    assert early == [], early
    # a level 60 can farm mageweave: for them five cloth a point is a fair price, so it may come early
    assert any("Mageweave" in name for name, _, _ in full_path(real, 60))


# Found by auditing every profession's path (2026-11-29) ----------------------------------------

def test_a_material_the_addon_cannot_say_where_to_get_is_a_last_resort(tiny):
    """Fish in an alchemist's path: nothing in the data says where it comes from, so the
    page could not tell the player what to do. Such a recipe is used only when little else is."""
    tiny.lua.execute("""
        FCData.items[30] = { name = "Odd Fish", quality = 1, sell = 1 }
        FCData.recipes[300] = { name = "Fish Oil", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, mats = { 30, 2 } }
        FCData.recipes[301] = { name = "Cloth Wrap", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, mats = { 10, 4 } }
        FCData.byProfession[1] = { 300, 301 }""")
    assert picked(tiny) == [301], "8 copper of fish against 160 of cloth: still the cloth"
    auctionator(tiny, {30: 3})
    assert picked(tiny) == [300], "with an auction price it can simply be bought"


def test_skinned_leather_is_a_raw_material_even_though_a_leatherworker_can_also_make_it(tiny):
    tiny.lua.execute("""
        FCData.items[31] = { name = "Light Leather", quality = 1, sell = 10 }
        FCData.sources[31] = { skins = { { npc = 1, pct = 30 } } }
        FCData.recipes[400] = { name = "Light Leather", skillLine = 2, yellow = 20, grey = 40, makes = 31, mats = { 10, 3 } }
        FCData.byProduct[31] = { 400 }
        FCData.recipes[300] = { name = "Goggles", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, mats = { 31, 2 } }
        FCData.recipes[301] = { name = "Cloth Wrap", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, mats = { 10, 4 } }
        FCData.byProfession[1] = { 300, 301 }""")
    assert picked(tiny) == [300], "2 leather (80) against 4 cloth (160): the leather is skinned, not a last resort"


def test_a_material_made_from_something_you_cannot_get_is_not_free_skill(tiny):
    """Fire Oil (from a fish with no known source) was on the alchemist's path as free skill
    because one later elixir uses it. Free skill is for work the player can actually do."""
    tiny.lua.execute("""
        FCData.items[30] = { name = "Odd Fish", quality = 1, sell = 1 }
        FCData.items[32] = { name = "Fish Oil", quality = 1, sell = 2 }
        FCData.recipes[300] = { name = "Fish Oil", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, makes = 32, mats = { 30, 2 } }
        FCData.recipes[301] = { name = "Cloth Wrap", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, mats = { 10, 4 } }
        FCData.recipes[302] = { name = "Fish Elixir", skillLine = 1, yellow = 90, grey = 110, learn = 55, how = { "trainer" }, mats = { 32, 2 } }
        FCData.byProfession[1] = { 300, 301, 302 }
        FCData.byProduct[32] = { 300 }
        FCData.usedIn[32] = { 302 }""")
    assert picked(tiny) == [301]
    tiny.lua.execute("FCData.sources[30] = { drops = { { npc = 1, pct = 30 } } }")    # now the fish can be had
    assert picked(tiny) == [300], "an ordinary material again: the oil is free skill while it is certain"


def test_a_recipe_is_a_last_resort_when_its_ingredient_is_made_from_something_you_cannot_get(tiny):
    """Swim Speed Potion needs Blackmouth Oil, which an alchemist makes from a fish with no
    known source: one step removed, the same problem."""
    tiny.lua.execute("""
        FCData.items[30] = { name = "Odd Fish", quality = 1, sell = 1 }
        FCData.items[32] = { name = "Fish Oil", quality = 1, sell = 2 }
        FCData.recipes[300] = { name = "Fish Oil", skillLine = 1, yellow = 20, grey = 30, learn = 1, how = { "trainer" }, makes = 32, mats = { 30, 2 } }
        FCData.recipes[301] = { name = "Cloth Wrap", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, mats = { 10, 4 } }
        FCData.recipes[302] = { name = "Fish Elixir", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, mats = { 32, 1 } }
        FCData.byProfession[1] = { 300, 301, 302 }
        FCData.byProduct[32] = { 300 }
        FCData.usedIn[32] = { 302 }""")
    assert picked(tiny) == [301]
    tiny.lua.execute("FCData.sources[30] = { drops = { { npc = 1, pct = 30 } } }")
    assert picked(tiny) == [302], "with a fish that can be had, the cheap elixir wins"


def test_free_bolts_are_not_given_up_just_to_avoid_coming_back_to_a_recipe(real):
    """Silk bolts are free skill from 100 to 110: the silk recipes need them anyway. The plan
    left the shoulders for them and came back, and the no-returns rule then threw the ten free
    points away (about a hundred wool cloth). Free material work is kept; nothing else returns."""
    path = full_path(real, 28)
    assert ("Bolt of Silk Cloth", 100, 111) in path, path     # orange to 110: eleven certain points
    names = [name for name, _, _ in path]
    again = sorted({name for name in names if names.count(name) > 1})
    assert again == ["Double-stitched Woolen Shoulders"], again
    at = names.index("Bolt of Silk Cloth")
    assert names[at - 1] == names[at + 1] == "Double-stitched Woolen Shoulders"


# Material that takes days, trainers inside dungeons, and what was said before (2026-12-21) ----------------

MOONCLOTH = """
    FCData.items[33] = { name = "Moon Cloth", quality = 1, sell = 1 }
    FCData.recipes[299] = { name = "Moon Cloth", skillLine = 1, yellow = 1, grey = 2, learn = 1, how = { "trainer" },
      makes = 33, cooldown = 342000, mats = { 10, 2 } }
    FCData.recipes[300] = { name = "Moon Robe", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, mats = { 33, 1 } }
    FCData.recipes[301] = { name = "Cloth Wrap", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, mats = { 10, 4 } }
    FCData.byProfession[1] = { 299, 300, 301 }
    FCData.byProduct[33] = { 299 }
    FCData.usedIn[33] = { 300 }"""


def test_a_material_that_takes_days_to_make_is_not_to_be_had_in_number(tiny):
    """"Make 22 x Mooncloth Robe" needs 88 Mooncloth, and a tailor makes one in 95 hours."""
    tiny.lua.execute(MOONCLOTH)
    assert picked(tiny) == [301]
    auctionator(tiny, {33: 3})
    assert picked(tiny) == [300], "with an auction price it can simply be bought"


def test_the_same_in_a_pack_that_does_not_carry_cooldowns(tiny):
    tiny.lua.execute(MOONCLOTH.replace("299", "18560").replace(", cooldown = 342000", ""))
    assert tiny.ns.Data.recipes[18560].cooldown is None
    assert picked(tiny) == [301]


def test_tailors_at_280_are_not_sent_for_the_mooncloth_robe(real, state):
    for faction in "AH":
        taught = {s for s, r in real.ns.Data.recipes.items() if r.skillLine == 197 and r.how and "trainer" in r.how.values()}
        real.game(KnowsSpell=lambda s: s in taught, BagCount=lambda i: 0, TotalCount=lambda i: 0)
        steps, _ = real.ns.ProfessionView.Steps(197, state(level=60, faction=faction, professions=[(197, "Tailoring", 280, 300)]))
        names = [real.ns.Recipes.Get(s.spell).name for s in steps.values() if s.spell]
        assert names and "Mooncloth Robe" not in names, names


DUNGEON = """
    FCData.npcs = { [1] = { name = "Henry", dungeon = "downs" }, [2] = { name = "Annora", dungeon = "uldaman" },
      [3] = { name = "Town Trainer", spots = { { 1429, .5, .5 } } }, [4] = { name = "Core Trainer", closed = "Molten Core" },
      [5] = { name = "Horde Trainer", side = "H", spots = { { 1429, .5, .5 } } } }
    FCData.recipes[300] = { name = "Dungeon Tea", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, trainers = { %s }, mats = { 11, 1 } }
    FCData.recipes[301] = { name = "Cloth Wrap", skillLine = 1, yellow = 60, grey = 80, learn = 1, how = { "trainer" }, trainers = { 3 }, mats = { 10, 4 } }
    FCData.byProfession[1] = { 300, 301 }
    FCData.ranks = { [1] = { { name = "Apprentice", cap = 75 }, { name = "Artisan", from = 50, cap = 150, how = "trainer", trainers = { 2 } } } }"""


@pytest.mark.parametrize("trainers, spell", [("1", 301), ("4", 301), ("3", 300), ("1, 3", 300), ("2", 300), ("1, 2", 300)])
def test_a_recipe_taught_only_inside_a_dungeon_is_not_on_the_way(tiny, trainers, spell):
    """Goldthorn Tea: its one teacher stands in Razorfen Downs. Annora in Uldaman teaches the rank itself,
    so an enchanter goes there anyway."""
    tiny.lua.execute(DUNGEON % trainers)
    assert picked(tiny) == [spell]


def test_a_trainer_of_the_other_side_outside_does_not_help(tiny):
    tiny.lua.execute(DUNGEON % "1, 5")
    build = "function(ns, f) return ns.Path.Build(1, 1, 40, {}, function(i) return ns.Prices.Estimate(i) end, 300, nil, f) end"
    first = lambda f: tiny.lua.eval(build)(tiny.ns, f)[1].spell
    assert (first("A"), first("H")) == (301, 300)


def test_cooks_are_not_sent_into_razorfen_downs_but_enchanters_keep_annoras_recipes(real, state):
    who = real.lua.eval("function(ns, line, from, f) return ns.Path.Build(line, from, 300, {}, function(i) return ns.Prices.Estimate(i, 40) end, 300, nil, f) end")
    for faction in "AH":
        tea = [s.spell for s in who(real.ns, 185, 150, faction).values()]
        assert 13028 not in tea, "Goldthorn Tea"
        only = [s for s in who(real.ns, 333, 225, faction).values() if s.kind == "craft"
                and [real.ns.Data.npcs[t].name for t in real.ns.Data.recipes[s.spell].trainers.values()] == ["Annora"]]
        assert only, "taught where the rank is taught"


def test_learn_it_first_is_said_once(real):
    build = real.lua.eval("function(ns, line, from, f) return ns.Path.Build(line, from, 300, {}, function(i) return ns.Prices.Estimate(i, 30) end, nil, nil, f) end")
    paths = 0
    for line in (129, 164, 165, 171, 185, 197, 202, 333):
        for start in (1, 60, 120, 180, 240):
            for faction in "AH":
                paths += 1
                steps = [s for s in build(real.ns, line, start, faction).values() if s.kind == "craft"]
                told = [s.spell for s in steps if s.unknown]
                assert len(told) == len(set(told)), (line, start, faction)
                assert {s.spell for s in steps} == set(told), "and it is said at the first step that makes it"
    assert paths == 80
