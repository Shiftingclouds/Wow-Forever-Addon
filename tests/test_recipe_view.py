import pytest


@pytest.fixture
def fc(fc):
    fc.load_core()
    fc.data("tests/fixtures/data_small.lua")
    return fc


def test_recipe_view_for_a_tailor(fc, state):
    fc.game(BagCount=lambda i: {2320: 3}.get(i, 0), TotalCount=lambda i: {2320: 3, 2996: 4}.get(i, 0),
            KnowsSpell=lambda s: s == 2387)
    v = fc.ns.RecipeView.Build(2387, state(professions=[(197, "Tailoring", 40, 75)], zone_map=1429))
    assert (v.title, v.sub, v.known, v.learn) == ("Linen Cloak", "Tailoring · makes 1", True, "Known")
    assert (v.colours.yellow, v.colours.green, v.colours.grey, v.yourColour) == (35, 47, 60, "yellow")
    bolt, thread = v.mats[1], v.mats[2]
    assert (bolt.need, bolt.bags, bolt.bank, bolt.short) == (1, 0, 4, 1)
    assert bolt.whereKind == "craft" and bolt.recipe == 2963
    assert bolt.source.kind == "craft" and bolt.where == bolt.source.text
    assert (thread.short, thread.whereKind) == (0, "vendor") and thread.where.startswith("Sold by ")
    assert thread.npc is not None and thread.map is not None


def test_recipe_view_learn_line_and_no_profession(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    v = fc.ns.RecipeView.Build(2331, state(professions=[]))
    # from What's Training: skill 25, 100 copper; then the nearest Alchemy trainer
    assert v.learn.startswith("Trainer, skill 25 · costs 1s · nearest: ")
    assert v.colours.orange == 25 and v.yourColour is None and v.known is False
    assert fc.ns.RecipeView.Build(2963, state(professions=[])).learn == "Learned with the profession"


def test_recipe_view_unknown_learn_rank(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    fc.lua.execute("FCData.recipes[2331].learn = nil; FCData.recipes[2331].how = nil")
    assert fc.ns.RecipeView.Build(2331, state(professions=[])).learn == "Skill needed to learn: not recorded yet"


def test_learn_line_variants(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    B = fc.ns.RecipeView.Build
    fc.lua.execute("""FCData.recipes[2331].how = {'trainer', 'vendor'}; FCData.recipes[2331].trainCost = nil""")
    assert B(2331, state()).learn.startswith("Trainer or Recipe sold by a vendor, skill 25 · nearest: ")
    fc.lua.execute("FCData.recipes[2331].how = {'drop', 'quest'}")
    assert B(2331, state()).learn == "Recipe drops from enemies or from a quest, skill 25"
    fc.lua.execute("FCData.recipes[2331].how = nil; FCData.recipes[2331].learnSrc = 'item';"
                   "FCData.recipes[2331].recipeItems = {2589}")
    assert B(2331, state()).learn == "Taught by Linen Cloth, skill 25"
    fc.lua.execute("FCData.recipes[2331].learnSrc = 'table'")
    assert B(2331, state()).learn == "Taught by Linen Cloth, skill 25", "whoever gave the number"
    fc.lua.execute("FCData.recipes[2331].how = {}")
    assert B(2331, state()).learn == "Taught by Linen Cloth, skill 25"
    fc.lua.execute("FCData.recipes[2331].recipeItems = nil")
    assert B(2331, state()).learn == "Skill 25 · source not recorded yet"


def test_enchant_sub_line(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    assert fc.ns.RecipeView.Build(7418, state(professions=[])).sub == "Enchanting · enchantment"


def test_used_in_and_cost(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    v = fc.ns.RecipeView.Build(2963, state())
    assert [(r.spell, r.name) for r in v.usedIn.values()] == [(2387, "Linen Cloak")]
    assert v.cost is None and v.costNote is None            # linen cloth has no price
    v = fc.ns.RecipeView.Build(2387, state())
    assert v.cost == "10c" and v.costNote == "Some materials have no price"
    v = fc.ns.RecipeView.Build(2331, state())
    assert v.cost == "1s 24c" and v.costNote == "Vendor and Auctionator prices"


def test_unknown_spell_and_missing_data(fc, state):
    assert fc.ns.RecipeView.Build(999999, state()) is None
    fc.ns.Data = None
    assert fc.ns.RecipeView.Build(2387, state()) is None
    assert len(fc.ns.RecipeView.CanMake(state(professions=[(197, "Tailoring", 40, 75)]))) == 0


def test_can_make(fc, state):
    linen = 2589
    fc.game(BagCount=lambda i: 7 if i == linen else 0, TotalCount=lambda i: 7 if i == linen else 0,
            KnowsSpell=lambda s: s in (2963, 2387))
    out = [(r.spell, r.times) for r in fc.ns.RecipeView.CanMake(state(professions=[(197, "Tailoring", 40, 75)])).values()]
    assert out == [(2963, 3)]                                 # 7 linen -> 3 bolts; no cloak without thread


def test_can_make_asks_the_game_once_per_recipe(fc, state):
    calls = []
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: calls.append(s) or False)
    fc.ns.RecipeView.CanMake(state(professions=[(197, "Tailoring", 40, 75)]))
    assert sorted(calls) == [2387, 2963]


def _joined(parts):
    return "".join(p.text for p in parts.values())


def test_learn_and_sub_parts_join_to_the_text(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: s == 2387)
    B = fc.ns.RecipeView.Build
    cases = [
        "", "FCData.recipes[2331].how = {'trainer', 'vendor'}",
        "FCData.recipes[2331].how = {'drop', 'quest'}",
        "FCData.recipes[2331].how = nil; FCData.recipes[2331].learnSrc = 'item';"
        "FCData.recipes[2331].recipeItems = {2589}",
        "FCData.recipes[2331].learnSrc = 'table'; FCData.recipes[2331].recipeItems = nil",
        "FCData.recipes[2331].learn = nil",
    ]
    for code in cases:
        if code:
            fc.lua.execute(code)
        for spell in (2331, 2387, 2963, 7418):
            v = B(spell, state(professions=[]))
            assert _joined(v.learnParts) == v.learn, (code, spell)
            assert _joined(v.subParts) == v.sub, (code, spell)
    v = B(2387, state())
    assert (v.subParts[1].page, v.subParts[1].id, v.subParts[1].text) == ("profession", 197, "Tailoring")


def test_taught_by_has_an_item_link(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    fc.lua.execute("FCData.recipes[2331].how = nil; FCData.recipes[2331].learnSrc = 'item';"
                   "FCData.recipes[2331].recipeItems = {2589}")
    v = fc.ns.RecipeView.Build(2331, state())
    links = [(p.page, p.id, p.text) for p in v.learnParts.values() if p.page]
    assert links == [("item", 2589, "Linen Cloth")]
    assert v.learn == "Taught by Linen Cloth, skill 25"


# Final fix, Important 6: the learn line names the recipe item and the nearest trainer ---------

def _links(parts):
    return [(p.page, p.id, p.text) for p in parts.values() if p.page]


def test_trainer_line_names_the_nearest_trainer_and_its_zone(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    st = state(zone_map=1429, zone_xy=(0.5, 0.5), faction="A")
    npc, spot = fc.ns.Sources.Nearest(fc.ns.Data.trainers[171], st.zone, "A")
    rec, zone = fc.ns.Data.npcs[npc], fc.ns.Data.maps[spot[1]]
    v = fc.ns.RecipeView.Build(2331, st)
    assert v.learn == f"Trainer, skill 25 · costs 1s · nearest: {rec.name}, {zone.name}"
    assert _links(v.learnParts) == [("npc", npc, rec.name), ("zone", spot[1], zone.name)]
    assert _joined(v.learnParts) == v.learn
    t = v.learnTrainer
    assert (t.npc, t.map, t.x, t.y) == (npc, spot[1], spot[2], spot[3])


def test_trainer_line_skips_trainers_of_the_other_faction(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    st = state(zone_map=1429, zone_xy=(0.5, 0.5))
    first = fc.ns.RecipeView.Build(2331, st).learnTrainer.npc
    fc.ns.Data.npcs[first].side = "H"
    assert fc.ns.RecipeView.Build(2331, state(zone_map=1429, zone_xy=(0.5, 0.5), faction="H")).learnTrainer.npc == first
    v = fc.ns.RecipeView.Build(2331, state(zone_map=1429, zone_xy=(0.5, 0.5), faction="A"))
    assert v.learnTrainer.npc != first
    assert fc.ns.Data.npcs[v.learnTrainer.npc].side in (None, "A")


def test_trainer_line_without_recorded_trainers_is_as_before(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    fc.lua.execute("FCData.trainers[171] = nil")
    v = fc.ns.RecipeView.Build(2331, state())
    assert v.learn == "Trainer, skill 25 · costs 1s" and v.learnTrainer is None
    assert _links(v.learnParts) == []


def test_recipe_item_is_linked_in_the_vendor_drop_and_quest_lines(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    B = fc.ns.RecipeView.Build
    fc.lua.execute("FCData.recipes[2331].how = {'vendor'}; FCData.recipes[2331].recipeItems = {2589};"
                   "FCData.sources[2589].vendors = {{npc = 66}}")
    v = B(2331, state())
    assert v.learn == "Linen Cloth sold by a vendor, skill 25"
    assert _links(v.learnParts) == [("item", 2589, "Linen Cloth")] and v.learnTrainer is None
    fc.lua.execute("FCData.recipes[2331].how = {'drop', 'quest'}")
    v = B(2331, state())
    assert v.learn == "Linen Cloth drops from enemies or from a quest, skill 25"
    assert _links(v.learnParts) == [("item", 2589, "Linen Cloth")], "named once"
    assert _joined(v.learnParts) == v.learn
    fc.lua.execute("FCData.recipes[2331].recipeItems = nil")
    assert B(2331, state()).learn == "Recipe drops from enemies or from a quest, skill 25"


def test_known_recipe_still_reads_known(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: s == 2331)
    v = fc.ns.RecipeView.Build(2331, state())
    assert v.learn == "Known" and v.learnTrainer is None


# Final fix, small 13: a recipe that makes nothing and is no enchantment -----------------------

def test_sub_line_without_a_product_has_no_makes(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    fc.lua.execute("FCData.recipes[2331].makes = nil")
    v = fc.ns.RecipeView.Build(2331, state())
    assert v.sub == "Alchemy" and _joined(v.subParts) == v.sub


def test_every_way_to_get_a_recipe_is_put_in_words(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    want = {"fishing": "Recipe is fished up", "pickpocket": "Recipe is pickpocketed",
            "container": "Recipe is found in a container",
            "world_object": "Recipe is found lying in the world", "crafted": "Recipe is made by a player"}
    for word, says in want.items():
        fc.lua.execute("FCData.recipes[2331].how = {'%s'}" % word)
        assert fc.ns.RecipeView.Build(2331, state()).learn == says + ", skill 25"
    fc.lua.execute("FCData.recipes[2331].how = {'drop', 'fishing', 'pickpocket'}")
    assert fc.ns.RecipeView.Build(2331, state()).learn == \
        "Recipe drops from enemies or is fished up or is pickpocketed, skill 25"


def test_the_real_pack_uses_no_way_without_words(fc, state):
    import re
    from conftest import ROOT
    text = (ROOT / "ForeverCompendium_Data" / "Recipes.lua").read_text(encoding="utf-8")
    words = {w for group in re.findall(r"how={([^}]*)}", text) for w in re.findall(r'"(\w+)"', group)}
    assert {"trainer", "vendor", "drop"} <= words
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    for word in sorted(words):
        fc.lua.execute("FCData.recipes[2331].how = {'%s'}" % word)
        assert not fc.ns.RecipeView.Build(2331, state()).learn.startswith("Skill "), word


# Repair of 2026-12: who really teaches a recipe, and what else it asks for ----------------------

NEEDS = """
  FCData.specs = {[10656] = 'Dragonscale Leatherworking'}
  FCData.factions = {[609] = 'Cenarion Circle', [2586] = 'Azeroth Commerce Authority',
    [2587] = 'Durotar Supply and Logistics', [92] = 'Gelkis Clan Centaur', [93] = 'Magram Clan Centaur'}
"""


def _quiet(fc):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    fc.lua.execute(NEEDS)
    return fc.lua.eval("FCData.recipes[2331]")


def _needs(fc, state, **st):
    return list(fc.ns.RecipeView.Build(2331, state(**st)).needs.values())


def test_the_nearest_trainer_is_one_who_teaches_this_recipe(fc, state):
    r = _quiet(fc)
    st = state(zone_map=1429, zone_xy=(0.5, 0.5), faction="A")
    near = fc.ns.RecipeView.Build(2331, st).learnTrainer.npc
    far = next(n for n in fc.ns.Data.trainers[171].values()
               if n != near and fc.ns.Data.npcs[n].side != "H" and fc.ns.Data.npcs[n].spots)
    r.trainers = fc.lua.table(far)
    v = fc.ns.RecipeView.Build(2331, st)
    assert v.learnTrainer.npc == far and fc.ns.Data.npcs[far].name in v.learn
    assert fc.ns.RecipeView.LearnParts(2331, st)[1].npc == far, "the levelling path names the same one"


def test_no_other_trainer_is_named_when_yours_do_not_teach_it(fc, state):
    r = _quiet(fc)
    fc.lua.execute("FCData.npcs[900001] = {name = 'Horde Only', side = 'H', spots = {{1454, .5, .5}}}")
    r.trainers = fc.lua.table(900001)
    v = fc.ns.RecipeView.Build(2331, state(faction="A"))
    assert v.learnTrainer is None
    assert v.learn == "Trainer, skill 25 · taught only by Horde trainers", "no price: it is not theirs to pay"
    assert fc.ns.RecipeView.Build(2331, state(faction="H")).learn == \
        "Trainer, skill 25 · costs 1s · nearest: Horde Only, Orgrimmar"


def test_a_trainer_inside_a_dungeon_is_named_with_the_dungeon(fc, state):
    r = _quiet(fc)
    fc.lua.execute("FCData.npcs[11073] = {name = 'Annora', dungeon = 'deadmines'}")
    r.trainers = fc.lua.table(11073)
    v = fc.ns.RecipeView.Build(2331, state(faction="A"))
    assert v.learn == "Trainer, skill 25 · costs 1s · nearest: Annora, Deadmines"
    assert _links(v.learnParts)[-1] == ("dungeon", "deadmines", "Deadmines")
    entrance = fc.ns.Data.dungeons.deadmines.entrance
    t = v.learnTrainer
    assert (t.map, t.x, t.y, t.label) == (entrance.map, entrance.x, entrance.y, "Deadmines, entrance")


def test_what_else_a_recipe_asks_for_is_said_in_words(fc, state):
    r = _quiet(fc)
    assert _needs(fc, state) == []
    r.spec = 10656
    fc.lua.execute("FCData.recipes[2331].rep = {faction = 609, level = 7}")
    r.favor, r.quest = 240, "Friendly Advice"
    assert _needs(fc, state) == ["Needs Dragonscale Leatherworking", "Needs Revered with Cenarion Circle",
                                 "Needs the quest Friendly Advice", "Costs 240 Merchant's Favor"]
    parts = fc.ns.RecipeView.LearnParts(2331, state())[0]
    assert _joined(parts).startswith(
        "Trainer, skill 25 · needs Dragonscale Leatherworking · needs Revered with Cenarion Circle · "
        "needs the quest Friendly Advice · costs 240 Merchant's Favor · costs 1s · nearest: ")


def test_only_the_supply_company_of_your_side_is_named(fc, state):
    _quiet(fc)
    fc.lua.execute("""FCData.recipes[2331].rep = {faction = 2586, level = 6, side = 'A',
      alt = {faction = 2587, level = 6, side = 'H'}}""")
    assert _needs(fc, state, faction="A") == ["Needs Honored with Azeroth Commerce Authority"]
    assert _needs(fc, state, faction="H") == ["Needs Honored with Durotar Supply and Logistics"]
    assert _needs(fc, state) == \
        ["Needs Honored with Azeroth Commerce Authority or Honored with Durotar Supply and Logistics"]
    fc.lua.execute("FCData.recipes[2331].rep = {faction = 93, level = 6, alt = {faction = 92, level = 8}}")
    assert _needs(fc, state, faction="H") == \
        ["Needs Honored with Magram Clan Centaur or Exalted with Gelkis Clan Centaur"]


def test_a_recipe_of_the_other_side_says_so(fc, state):
    r = _quiet(fc)
    r.side = "H"
    assert _needs(fc, state, faction="H") == ["Horde only"]
    assert _needs(fc, state, faction="A") == ["Horde only. Your character cannot learn it."]
    r.side = None
    fc.lua.execute("FCData.recipes[2331].how = {'vendor', 'quest'}; FCData.recipes[2331].recipeItems = {2589};"
                   "FCData.sources[2589].vendors = {{npc = 66}};"
                   "FCData.recipes[2331].fromSide = {quest = 'A', vendor = 'H'}")
    assert fc.ns.RecipeView.Build(2331, state()).learn == \
        "Linen Cloth sold by a Horde vendor or from an Alliance quest, skill 25"


def test_a_recipe_nobody_can_learn_yet_says_so(fc, state):
    r = _quiet(fc)
    r.unlisted, r.how, r.learn = True, None, None
    v = fc.ns.RecipeView.Build(2331, state())
    assert v.learn == "Skill needed to learn: not recorded yet"
    assert list(v.needs.values()) == ["Not known to be available in Forever yet"]


def test_a_known_recipe_lists_no_requirements(fc, state):
    r = _quiet(fc)
    r.spec, r.unlisted = 10656, True
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: s == 2331)
    assert _needs(fc, state) == []


def test_named_chests_and_makers_are_named(fc, state):
    _quiet(fc)
    B = fc.ns.RecipeView.Build
    fc.lua.execute("""local r = FCData.recipes[2331]
      r.how, r.recipeItems = {'world_object'}, {2589}
      r.from, r.fromPlace = {"Knot Thimblejack's Cache"}, 'Dire Maul'""")
    assert B(2331, state()).learn == "Linen Cloth comes from Knot Thimblejack's Cache in Dire Maul, skill 25"
    fc.lua.execute("""local r = FCData.recipes[2331]
      r.how, r.from, r.fromPlace = {'drop', 'container', 'world_object'}, {'Solid Chest', 'Large Solid Chest', 'Steel Lockbox'}""")
    assert B(2331, state()).learn == \
        "Linen Cloth drops from enemies or comes from Solid Chest, Large Solid Chest or Steel Lockbox, skill 25"
    fc.lua.execute("""local r = FCData.recipes[2331]
      r.how, r.from, r.fromPlace = {'world_object'}, nil, 'Blackrock Depths'""")
    assert B(2331, state()).learn == "Linen Cloth is found lying in Blackrock Depths, skill 25"
    fc.lua.execute("FCData.recipes[2331].how = {'crafted'}; FCData.byProduct[2589] = {2963}")
    assert B(2331, state()).learn == "Linen Cloth is made by a player (Tailoring), skill 25"


def test_a_vendor_nobody_recorded_is_not_stated_as_fact(fc, state):
    r = _quiet(fc)
    fc.lua.execute("FCData.recipes[2331].how = {'vendor', 'drop'}; FCData.recipes[2331].recipeItems = {2589}")
    B = fc.ns.RecipeView.Build
    want = "Linen Cloth is reported as sold by a vendor (not confirmed) or drops from enemies, skill 25"
    assert B(2331, state()).learn == want
    r.favor = 45
    assert B(2331, state()).learn == "Linen Cloth sold by a vendor or drops from enemies, skill 25"
    r.favor = None
    fc.lua.execute("FCData.sources[2589].special = {{npc = 66, why = 'Darkmoon Faire only'}}")
    assert B(2331, state()).learn == "Linen Cloth sold by a vendor or drops from enemies, skill 25"


def test_place_wait_and_range_of_making(fc, state):
    r = _quiet(fc)
    B = fc.ns.RecipeView.Build
    assert list(B(2331, state()).making.values()) == []
    r.place, r.cooldown, r.noSkill = "Black Forge", 47 * 3600, True
    v = B(2331, state(professions=[(171, "Alchemy", 30, 75)]))
    assert list(v.making.values()) == ["Made at: Black Forge", "Cooldown: 47 hours",
                                       "Making it gives no skill points"]
    assert v.yourColour == "grey" and v.colours.yellow is None, "no colours to draw"
    r.cooldown = 3600
    assert list(B(2331, state()).making.values())[1] == "Cooldown: 1 hour"
    r.makesCount, r.low, r.high = 2, 1, 3
    assert B(2331, state()).sub == "Alchemy · makes 1-3"
    assert B(2331, state(), 4).sub == "Alchemy · makes 4-12" and B(2331, state(), 4).makesCount == 8


def test_the_other_side_is_said_shortly_inside_the_learn_line(fc, state):
    r = _quiet(fc)
    r.side, r.trainCost = "H", None
    parts = fc.ns.RecipeView.LearnParts(2331, state(faction="A"))[0]
    assert _joined(parts) == "Trainer, skill 25 · Horde only", "and nobody to go to"


# What the character can use, and nothing twice (2026-12-21) ----------------------------------------------

def test_a_recipe_of_the_other_side_names_no_trainer_and_no_price(fc, state):
    """A trainer who serves both sides taught the Horde's Faction Banner: "Your character cannot learn it"
    stood beside his name and the price."""
    r = _quiet(fc)
    r.side = "H"
    v = fc.ns.RecipeView.Build(2331, state(faction="A"))
    assert (v.learn, v.learnTrainer) == ("Trainer, skill 25", None)
    assert list(v.needs.values()) == ["Horde only. Your character cannot learn it."]
    assert " · costs 1s · nearest: " in fc.ns.RecipeView.Build(2331, state(faction="H")).learn


def test_used_in_names_a_recipe_once(fc, state):
    """Golden Scale Gauntlets are in the game's files twice; one of the two cannot be learned by anyone."""
    _quiet(fc)
    fc.lua.execute("""
        local R = FCData.recipes
        local function copy(id, name, extra)
          R[id] = { name = name, skillLine = 197, yellow = 1, grey = 2, mats = { 2996, 1 } }
          for k, v in pairs(extra or {}) do R[id][k] = v end
        end
        copy(900001, "Gauntlets", { unlisted = true })
        copy(900002, "Gauntlets")
        copy(900003, "Banner", { side = "H" })
        copy(900004, "Banner", { side = "A" })
        copy(900005, "Ogre Suit")
        copy(900006, "Ogre Suit", { skillLine = 165 })
        copy(900007, "Lost Hat", { unlisted = true })
        FCData.usedIn[2996] = { 900001, 900002, 900003, 900004, 900005, 900006, 900007 }""")
    used = lambda faction: [r.spell for r in fc.ns.RecipeView.Build(2963, state(faction=faction)).usedIn.values()]
    assert used("A") == [900002, 900004, 900005, 900006, 900007], "two professions make the suit; the hat has no double"
    assert used("H") == [900002, 900003, 900005, 900006, 900007]
    assert used(None) == [900002, 900003, 900004, 900005, 900006, 900007]
