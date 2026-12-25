import pytest

ONE = lambda item: 1          # every material costs 1: "fewest materials"


@pytest.fixture
def fc(fc):
    fc.load_core()
    fc.data()
    return fc


def test_tailoring_path_matches_hand_calculation(fc):
    known = fc.lua.table_from({2963: True, 2387: True})
    steps = list(fc.ns.Path.Build(197, 1, 40, known, ONE).values())
    assert [(s.kind, s["from"], s.to, s.spell, s.crafts) for s in steps] == [
        ("craft", 1, 26, 2963, 25),
        ("craft", 26, 40, 2387, 15),
    ]


def test_path_stops_when_nothing_is_learnable_and_names_the_trainers_next_recipe(fc):
    steps = list(fc.ns.Path.Build(171, 1, 40, fc.lua.table(), ONE).values())
    assert [(s.kind, s.at, s.spell) for s in steps] == [("learn", 1, None)]
    assert (steps[0].later.spell, steps[0].later.learn) == (2329, 15)


def test_auto_learned_recipes_need_no_known_set(fc):
    steps = list(fc.ns.Path.Build(197, 1, 40, fc.lua.table(), ONE).values())
    assert [(s.spell, s.crafts) for s in steps] == [(2963, 25), (2387, 15)]


def test_rank_step_at_cap(fc):
    known = fc.lua.table_from({2387: True})
    steps = list(fc.ns.Path.Build(197, 75, 300, known, ONE, 75).values())
    assert (steps[0].kind, steps[0].at, steps[0].name) == ("rank", 75, "Journeyman")


def test_rank_step_depends_on_max(fc):
    cloak = fc.ns.Recipes.Get(2387)
    cloak.yellow, cloak.grey, cloak.green = 90, 130, 110   # still craftable past 75
    known = fc.lua.table_from({2387: True})
    kinds = lambda mx: [s.kind for s in fc.ns.Path.Build(197, 70, 80, known, ONE, mx).values()]
    assert "rank" not in kinds(150)
    assert "rank" in kinds(75)
    assert "rank" in kinds(None)


def test_bolts_come_first_however_dear_the_cloth(fc):
    """Bolts are needed by everything after them, so while each one is certain to give a
    point they are made first (was: a dear cloth price moved the path to the cloak; that
    cost comparison now lives in tests/test_cost_path.py)."""
    known = fc.lua.table_from({2963: True, 2387: True})
    bolt = fc.ns.Recipes.Get(2963).makes
    dear_linen = lambda item: 1 if item == bolt else (50 if item == 2589 else 1)
    first = fc.ns.Path.Build(197, 1, 20, known, dear_linen)[1]
    assert first.spell == 2963


def test_unpriced_materials_are_charged_the_dearest_price(fc):
    known = fc.lua.table_from({2963: True, 2387: True})
    only_thread = lambda item: 500 if item == 2320 else None
    assert fc.ns.Path.Build(197, 1, 20, known, only_thread)[1].spell == 2963   # tie, fewer materials
    priced = lambda item: {2320: 500, 2589: 100}.get(item)
    assert fc.ns.Path.Build(197, 1, 20, known, priced)[1].spell == 2963        # 200 vs 500 + 500


def test_override_picks_the_spell(fc):
    fc.ns.Data.pathOverrides[197] = fc.lua.table_from(
        [fc.lua.table_from({"from": 1, "to": 10, "spell": 2387})])
    known = fc.lua.table_from({2963: True, 2387: True})
    steps = list(fc.ns.Path.Build(197, 1, 20, known, ONE).values())
    assert (steps[0].spell, steps[0].to) == (2387, 10)


def test_shopping_list(fc):
    known = fc.lua.table_from({2963: True})
    steps = fc.ns.Path.Build(197, 1, 11, known, ONE)
    rows = list(fc.ns.Path.Shopping(steps).values())
    assert [(r.item, r.need) for r in rows] == [(2589, 20)]


def test_shopping_sorts_largest_first_and_skips_non_craft(fc):
    known = fc.lua.table_from({2963: True, 2387: True})
    steps = fc.ns.Path.Build(197, 1, 40, known, ONE)
    rows = [(r.item, r.need) for r in fc.ns.Path.Shopping(steps).values()]
    # the 15 bolts the cloaks need come out of the 25 made in the first step
    assert rows == [(2589, 50), (2320, 15)]


def test_data_missing_is_harmless(fc):
    fc.ns.Data = None
    known = fc.lua.table()
    assert [s.kind for s in fc.ns.Path.Build(197, 1, 40, known, ONE).values()] == ["learn"]
    assert len(fc.ns.Path.Shopping(fc.lua.table())) == 0


# Final fix, Critical 1: only recipes the character knows or can learn from a trainer ---------
# data_learn.lua (real Alchemy recipes): 7183 learned with the profession; 2329 (learn 15) and
# 2331 (learn 25) trainer-taught; 1250788 Minor Mageblood Elixir drop-only (learn 25); 1250789
# Lesser Mageblood Elixir vendor-only (learn 75). By materials alone the Mageblood recipes are
# the cheapest pick at 25 and at 75 (same count, fewer kinds of material).

AUTO, TRAINER_15, TRAINER_25, DROP, VENDOR = 7183, 2329, 2331, 1250788, 1250789


@pytest.fixture
def learn(fc):
    fc.data("tests/fixtures/data_learn.lua")
    return fc


def crafts(fc, steps):
    return [s for s in steps.values() if s.kind == "craft"]


def test_drop_and_vendor_recipes_are_never_named_unless_known(learn):
    steps = learn.ns.Path.Build(171, 1, 120, learn.lua.table_from({AUTO: True}), ONE)
    spells = {s.spell for s in crafts(learn, steps)}
    assert DROP not in spells and VENDOR not in spells
    assert spells                                    # the path still has craft steps


def test_a_known_drop_recipe_is_used(learn):
    """Known, so it may be used, even below its learn skill; here it is also the cheapest by far."""
    mats = set(list(learn.ns.Recipes.Get(DROP).mats.values())[0::2])
    cheap_drop = lambda item: 1 if item in mats else 50
    steps = learn.ns.Path.Build(171, 1, 40, learn.lua.table_from({AUTO: True, DROP: True}), cheap_drop)
    drop = [s for s in crafts(learn, steps) if s.spell == DROP]
    assert len(drop) == 1 and drop[0]["from"] == 1 and drop[0].unknown is None


def test_a_known_vendor_recipe_is_used(learn):
    steps = learn.ns.Path.Build(171, 75, 76, learn.lua.table_from({AUTO: True, VENDOR: True}), ONE)
    assert [(s.spell, s.unknown) for s in crafts(learn, steps)] == [(VENDOR, None)]


def test_an_unknown_trainer_recipe_is_marked_unknown(learn):
    steps = learn.ns.Path.Build(171, 1, 80, learn.lua.table_from({AUTO: True}), ONE)
    rows = [(s.spell, s.unknown) for s in crafts(learn, steps)]
    assert (AUTO, None) in rows and (TRAINER_25, True) in rows


def test_on_an_exact_tie_the_known_recipe_wins(learn):
    # 2329 and 7183 cost the same at 15 with the same number of kinds; the lower id used to win
    steps = learn.ns.Path.Build(171, 15, 16, learn.lua.table_from({AUTO: True}), ONE)
    assert [s.spell for s in crafts(learn, steps)] == [AUTO]
    steps = learn.ns.Path.Build(171, 15, 16, learn.lua.table_from({AUTO: True, TRAINER_15: True}), ONE)
    assert [s.spell for s in crafts(learn, steps)] == [TRAINER_15]


def test_a_recipe_with_no_way_of_learning_recorded_needs_to_be_known(learn):
    learn.lua.execute("FCData.recipes[2331].how = nil")
    steps = learn.ns.Path.Build(171, 1, 80, learn.lua.table_from({AUTO: True}), ONE)
    assert TRAINER_25 not in {s.spell for s in crafts(learn, steps)}
    steps = learn.ns.Path.Build(171, 1, 80, learn.lua.table_from({AUTO: True, TRAINER_25: True}), ONE)
    assert (TRAINER_25, None) in [(s.spell, s.unknown) for s in crafts(learn, steps)]


def test_recipes_are_fetched_once_per_build(learn):
    learn.lua.execute(
        "local ns = ...; RecipeFetches = 0; local f = ns.Recipes.ForProfession;"
        " ns.Recipes.ForProfession = function(...) RecipeFetches = RecipeFetches + 1; return f(...) end",
        learn.ns)
    learn.ns.Path.Build(171, 1, 120, learn.lua.table_from({AUTO: True}), ONE)
    assert learn.lua.globals().RecipeFetches == 1


# Only recipes this character can level with, and a truthful end (2026-12-21) -----------------------
# Leatherworking, 197 to 300, by hand: every recipe needs the same leather.

WORKSHOP = """
FCData.items[1] = { name = "Leather" }
FCData.items[2] = { name = "Pattern: Vest" }
FCData.npcs[51] = { name = "Alliance Trainer", side = "A", spots = { { 1429, 0.5, 0.5 } } }
FCData.npcs[52] = { name = "Horde Trainer", side = "H", spots = { { 1411, 0.5, 0.5 } } }
FCData.npcs[53] = { name = "Leather Seller", spots = { { 1429, 0.5, 0.5 } } }
FCData.sources[2] = { vendors = { { npc = 53, price = 100 } } }
FCData.byProfession[165] = {}
function Recipe(spell, name, learn, how, count, more)
    local r = { name = name, skillLine = 165, learn = learn, yellow = learn + 20, green = learn + 30,
        grey = learn + 40, how = how, mats = { 1, count } }
    for k, v in pairs(more or {}) do r[k] = v end
    FCData.recipes[spell] = r
    table.insert(FCData.byProfession[165], spell)
end
Recipe(1001, "Plain Boots", 200, { "trainer" }, 9)
"""


@pytest.fixture
def shop(fc):
    fc.lua.execute(WORKSHOP)
    fc.spells = set()
    fc.game(KnowsSpell=lambda s: s in fc.spells)

    def path(start=200, known=(), hand=None, faction=None, cost=ONE):
        return list(fc.ns.Path.Build(165, start, 300, fc.lua.table_from({s: True for s in known}), cost, 300,
                                     hand, faction).values())
    fc.path = path
    fc.recipe = lambda code: fc.lua.execute("Recipe(" + code + ")")
    return fc


def names(fc, steps):
    return [fc.ns.Recipes.Get(s.spell).name for s in steps if s.kind == "craft"]


def test_a_specialists_recipe_is_only_for_that_specialist(shop):
    shop.recipe('1002, "Dragonscale Gloves", 200, { "trainer" }, 1, { spec = 10656 }')
    assert names(shop, shop.path()) == ["Plain Boots"]
    shop.spells.add(10656)
    assert names(shop, shop.path()) == ["Dragonscale Gloves"]


@pytest.mark.parametrize("fields", ["cooldown = 72000", "noSkill = true"])
def test_a_recipe_that_cannot_be_made_again_and_again_is_left_out_even_when_known(shop, fields):
    shop.recipe('1002, "Slow Gloves", 200, { "trainer" }, 1, { ' + fields + ' }')
    assert names(shop, shop.path(known=[1002])) == ["Plain Boots"]


def test_a_transmute_is_left_out_of_a_pack_without_cooldowns(shop):
    shop.recipe('11479, "Transmute: Iron to Gold", 200, { "trainer" }, 1')
    assert names(shop, shop.path(known=[11479])) == ["Plain Boots"]


def test_a_recipe_nobody_can_learn_is_left_out_unless_known(shop):
    shop.recipe('1002, "Lost Gloves", 200, { "trainer" }, 1, { unlisted = true }')
    assert names(shop, shop.path()) == ["Plain Boots"]
    assert names(shop, shop.path(known=[1002])) == ["Lost Gloves"]


def test_a_recipe_of_the_other_side_is_left_out(shop):
    shop.recipe('1002, "Horde Gloves", 200, { "trainer" }, 1, { side = "H" }')
    shop.recipe('1003, "Horde Trained Gloves", 200, { "trainer" }, 2, { trainers = { 52 } }')
    assert names(shop, shop.path(faction="A")) == ["Plain Boots"]
    assert names(shop, shop.path(faction="H")) == ["Horde Gloves"]
    assert names(shop, shop.path(faction=None)) == ["Horde Gloves"]        # side not known yet: nothing is hidden


def test_an_override_never_brings_back_a_recipe_the_character_cannot_make(shop):
    shop.recipe('1002, "Dragonscale Gloves", 200, { "trainer" }, 1, { spec = 10656 }')
    shop.lua.execute("FCData.pathOverrides[165] = { { from = 200, to = 230, spell = 1002 } }")
    assert names(shop, shop.path()) == ["Plain Boots"]


def test_the_recipe_in_hand_is_kept_unless_another_is_clearly_cheaper(shop):
    shop.lua.execute("FCData.recipes[1001].mats = { 1, 90 }")
    shop.recipe('1002, "Other Boots", 200, { "trainer" }, 89')
    assert names(shop, shop.path()) == ["Other Boots"]
    assert names(shop, shop.path(hand=1001))[0] == "Plain Boots"            # 90 leather or 89: not worth changing
    shop.recipe('1003, "Cheap Boots", 200, { "trainer" }, 1')
    assert names(shop, shop.path(hand=1001)) == ["Cheap Boots"]
    assert names(shop, shop.path(hand=424242)) == ["Cheap Boots"]           # a spell the pack does not know


def test_the_path_ends_on_the_best_recipe_to_look_for_and_the_green_one_at_hand(shop):
    vest = '"Vest", 220, { "vendor" }, 5, { recipeItems = { 2 } }'
    shop.recipe('1002, ' + vest)
    shop.recipe('1003, "Lucky Vest", 220, { "drop" }, 1')
    end = shop.path()[-1]
    assert (end.kind, end.at, end.spell) == ("learn", 230, 1002)            # on sale beats luck, though it needs more
    assert end.green.spell == 1001 and end.green.chance == pytest.approx(0.5)   # learned on the way here
    assert end.teach is None


def test_a_green_recipe_from_the_trainer_is_named_as_that(shop):
    end = shop.path(start=230)[-1]                                          # never learned Plain Boots
    assert (end.kind, end.spell, end.chance) == ("trainer", 1001, pytest.approx(0.5))
    shop.recipe('1003, "Lucky Vest", 220, { "drop" }, 1')
    end = shop.path(start=230)[-1]
    assert (end.kind, end.spell, end.teach.spell) == ("learn", 1003, 1001)


def test_a_recipe_with_no_way_to_get_it_recorded_is_not_suggested_at_the_end(shop):
    shop.recipe('1002, "Mystery Vest", 220, nil, 1')
    end = shop.path(known=[1001])[-1]
    assert (end.kind, end.at, end.spell) == ("learn", 230, None)


def test_a_recipe_only_the_other_sides_trainers_teach_is_not_suggested_at_the_end(shop):
    shop.recipe('1002, "Horde Vest", 220, { "trainer" }, 1, { trainers = { 52 } }')
    assert shop.path(faction="A")[-1].spell is None
    assert names(shop, shop.path(faction="H"))[-1] == "Horde Vest"


def test_a_recipe_taught_inside_a_dungeon_is_an_errand_like_a_drop(shop):
    shop.lua.execute("""FCData.npcs[54] = { name = "Henry", dungeon = "deadmines" }
        FCData.npcs[55] = { name = "Furbolg", needs = "Timbermaw Hold", spots = { { 1429, 0.5, 0.5 } } }""")
    shop.recipe('1002, "Deep Vest", 220, { "trainer" }, 1, { trainers = { 54 } }')
    end = shop.path()[-1]
    assert (end.kind, end.at, end.spell) == ("learn", 230, 1002)
    shop.recipe('1003, "Vest", 220, { "vendor" }, 5, { recipeItems = { 2 } }')
    assert shop.path()[-1].spell == 1003, "a shop is the shorter errand"
    shop.lua.execute("FCData.recipes[1002].trainers = { 55 }; FCData.recipes[1003].how = nil")
    assert shop.path()[-1].spell is None, "one who does not deal with strangers is no errand"


def test_what_is_only_to_be_had_in_a_closed_raid_is_not_suggested(shop):
    shop.lua.execute("""FCData.npcs[56] = { name = "Andorov", closed = "Ruins of Ahn'Qiraj" }
        FCData.npcs[57] = { name = "Core Hound", closed = "Molten Core" }
        FCData.items[3], FCData.items[4], FCData.items[5] = { name = "Pattern: Raid Vest" }, { name = "Pattern: Core Vest" }, { name = "Core Leather" }
        FCData.sources[3] = { special = { { npc = 56, why = "in Ruins of Ahn'Qiraj, not open yet", occasional = true } } }
        FCData.sources[4] = { drops = { { npc = 57, pct = 5 } } }
        FCData.sources[5] = { skins = { { npc = 57, pct = 90 } } }""")
    shop.recipe('1002, "Raid Vest", 220, { "vendor" }, 1, { recipeItems = { 3 } }')
    shop.recipe('1003, "Core Vest", 220, { "drop" }, 1, { recipeItems = { 4 } }')
    assert shop.path()[-1].spell is None
    shop.recipe('1004, "Odd Vest", 220, { "drop", "quest" }, 1, { recipeItems = { 4 } }')
    assert shop.path()[-1].spell == 1004, "a quest gives it as well"
    shop.recipe('1005, "Molten Vest", 200, { "trainer" }, 1, { mats = { 5, 1 } }')
    shop.lua.execute("FCData.sources[1] = { skins = { { npc = 53, pct = 90 } } }")
    assert names(shop, shop.path()) == ["Plain Boots"], "nine leathers from outside before one from a closed raid"
    shop.lua.execute("FCData.npcs[57].closed = nil")
    assert names(shop, shop.path()) == ["Molten Vest"], "once the raid opens"


# Ranks: what the pack records, else what Classic says ---------------------------------------------

def test_the_rank_after_a_cap_comes_from_the_pack_when_it_has_ranks(fc):
    rank = lambda line, cap: fc.ns.Path.RankAfter(line, cap)
    entry, classic = rank(197, 150)
    assert (entry.name, entry.how, classic) == ("Expert", "trainer", True)
    entry, classic = rank(185, 150)
    assert (entry.name, entry.how, classic) == ("Expert", None, True)       # no cook's trainer teaches Expert
    assert rank(197, 300) is None and rank(197, 90) is None
    fc.lua.execute("""FCData.ranks = { [185] = { { name = "Apprentice", from = 1, cap = 75 },
        { name = "Journeyman", from = 50, cap = 150, how = "trainer" },
        { name = "Expert", from = 125, cap = 225, how = "book", item = 16072 } } }""")
    entry, classic = rank(185, 150)
    assert (entry.name, entry.how, entry.item, classic) == ("Expert", "book", 16072, False)
    assert rank(185, 225) is None                                           # the pack says it ends here
