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
    assert B(2331, state()).learn == "Recipe drops from enemies or Recipe from a quest, skill 25"
    fc.lua.execute("FCData.recipes[2331].how = nil; FCData.recipes[2331].learnSrc = 'item';"
                   "FCData.recipes[2331].recipeItems = {2589}")
    assert B(2331, state()).learn == "Taught by Linen Cloth, skill 25"
    fc.lua.execute("FCData.recipes[2331].learnSrc = 'table'")
    assert B(2331, state()).learn == "Skill 25"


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
    fc.lua.execute("FCData.recipes[2331].how = {'vendor'}; FCData.recipes[2331].recipeItems = {2589}")
    v = B(2331, state())
    assert v.learn == "Linen Cloth sold by a vendor, skill 25"
    assert _links(v.learnParts) == [("item", 2589, "Linen Cloth")] and v.learnTrainer is None
    fc.lua.execute("FCData.recipes[2331].how = {'drop', 'quest'}")
    v = B(2331, state())
    assert v.learn == "Linen Cloth drops from enemies or Linen Cloth from a quest, skill 25"
    assert _links(v.learnParts) == [("item", 2589, "Linen Cloth")] * 2
    assert _joined(v.learnParts) == v.learn
    fc.lua.execute("FCData.recipes[2331].recipeItems = nil")
    assert B(2331, state()).learn == "Recipe drops from enemies or Recipe from a quest, skill 25"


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
