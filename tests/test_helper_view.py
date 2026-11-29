import pytest


@pytest.fixture
def fc(fc):
    fc.load_core()
    fc.data("tests/fixtures/data_small.lua")
    return fc


def test_helper_for_a_new_tailor(fc, state):
    fc.game(BagCount=lambda i: 12 if i == 2589 else 0, TotalCount=lambda i: 12 if i == 2589 else 0,
            KnowsSpell=lambda s: s in (2963, 2387))
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 1, 75)], open=197))
    assert v.title == "Tailoring 1 / 75" and v.costMode == "estimate"
    n = v.now
    assert (n.kind, n.spell, n.crafts, n.canMake, n.craftCount) == ("craft", 2963, 25, 6, 6)
    assert n.text == "Make 25 × Bolt of Linen Cloth"
    assert n.sub == "1 → 26 · orange · you can make 6 now"
    assert v.next.text.startswith("Next: ") and "Linen Cloak" in v.next.text and "(26 → " in v.next.text
    d = v.details[1]
    assert (d.name, d.need, d.have, d.short) == ("Linen Cloth", 50, 12, 38)
    assert d.where.startswith("Dropped by ") and d.price is None
    assert v.total == "Materials still to buy: some have no price"


def test_helper_with_nothing_in_bags(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 30, 75)], open=197))
    assert (v.now.spell, v.now.canMake, v.now.craftCount) == (2387, 0, 0)
    thread = [r for r in v.details.values() if r.item == 2320][0]
    assert thread.price == "Vendor: 10c each" and thread.where.startswith("Sold by ")


def test_helper_trainer_rank_and_missing_profession(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    v = fc.ns.HelperView.Build(171, state(professions=[(171, "Alchemy", 10, 75)], open=171))
    assert (v.now.kind, v.now.text) == ("trainer", "Visit a trainer: nothing you know gives skill here")
    assert len(v.details) == 0 and v.total is None
    assert fc.ns.HelperView.Build(197, state(professions=[])) is None


def test_helper_enchant_is_not_batch_crafted(fc, state):
    fc.game(BagCount=lambda i: 99, TotalCount=lambda i: 99, KnowsSpell=lambda s: True)
    v = fc.ns.HelperView.Build(333, state(professions=[(333, "Enchanting", 1, 75)], open=333))
    assert v.now.enchant and v.now.craftCount == 0
    assert v.now.sub.endswith("cast it from the profession window")


def test_helper_price_mode_with_auctionator(fc, state):
    fc.lua.execute('Auctionator = { API = { v1 = { GetAuctionPriceByItemID = function(id, item) return 120 end } } }')
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 1, 75)], open=197))
    assert v.costMode == "price"
    # Bolts first: the cloaks need them anyway, so while each bolt is certain to give a
    # point they are free skill (was: the cloak, by comparing 130 against 240 copper).
    assert v.now.spell == 2963
    linen = [r for r in v.details.values() if r.item == 2589][0]
    assert linen.price == "Auctionator: 1s 20c each"
    assert v.total.startswith("Materials still to buy: ") and "no price" not in v.total


# Controller amendments ---------------------------------------------------------------

# Counts every levelling path worked out, by whichever module asks for it.
PATH_SPY = """
local ns = ...
PathBuilds = 0
local build = ns.Path.Build
ns.Path.Build = function(...) PathBuilds = PathBuilds + 1; return build(...) end
"""

def test_helper_reuses_the_cached_path_after_a_bag_change(fc, state):
    bags = {"n": 0}
    fc.game(BagCount=lambda i: bags["n"] if i == 2589 else 0, TotalCount=lambda i: 0,
            KnowsSpell=lambda s: s in (2963, 2387))
    PV, HV = fc.ns.ProfessionView, fc.ns.HelperView
    fc.lua.execute(PATH_SPY, fc.ns)
    s = state(professions=[(197, "Tailoring", 1, 75)], open=197)
    assert HV.Build(197, s).now.canMake == 0
    assert PV._builds == 1 and fc.lua.globals().PathBuilds == 1
    bags["n"] = 10
    v = HV.Build(197, s)
    assert PV._builds == 1 and fc.lua.globals().PathBuilds == 1   # same path, not worked out again
    assert (v.now.canMake, v.now.craftCount) == (5, 5)   # bags recounted
    PV.Build(197, s)
    assert PV._builds == 1                      # the profession page shares the cache
    HV.Build(197, state(professions=[(197, "Tailoring", 2, 75)], open=197))
    assert PV._builds == 2                      # skill changed


def test_profession_view_steps(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: s in (2963, 2387))
    steps, mode = fc.ns.ProfessionView.Steps(197, state(professions=[(197, "Tailoring", 1, 75)]))
    assert mode == "estimate" and steps[1].spell == 2963 and steps[1].crafts == 25
    assert fc.ns.ProfessionView.Steps(197, state(professions=[])) is None
    assert fc.ns.ProfessionView.Steps(999999, state(professions=[(999999, "X", 1, 75)])) is None


def test_helper_exposes_links_and_sources(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 30, 75)], open=197))
    parts = list(v.now.parts.values())
    assert "".join(p.text for p in parts) == v.now.text
    assert [(p.text, p.page, p.id) for p in parts if p.page] == [("Linen Cloak", "recipe", 2387)]
    thread = [r for r in v.details.values() if r.item == 2320][0]
    assert thread.source.kind == "vendor" and thread.source.text == thread.where
    assert thread.cost == 10


def test_next_step_parts_link_the_next_recipe(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: s in (2963, 2387))
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 1, 75)], open=197))
    parts = list(v["next"].parts.values())
    assert "".join(p.text for p in parts) == v["next"].text
    assert [(p.page, p.id) for p in parts if p.page] == [("recipe", 2387)]


def test_rank_and_done_steps(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    fc.lua.execute("local r = FCData.recipes[2387]; r.yellow = 60; r.grey = 300; r.spell = nil")
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 75, 75)], open=197))
    assert (v.now.kind, v.now.text) == ("rank", "Visit a trainer for Journeyman")
    assert len(v.details) == 0 and v.total is None
    assert v["next"].text.startswith("Next: ") and " × Linen Cloak (75 → " in v["next"].text
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 300, 300)], open=197))
    assert (v.now.kind, v.now.text) == ("done", "Skill 300: nothing left to level")
    assert v["next"] is None


def test_total_when_everything_is_priced_and_when_nothing_is_short(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    fc.lua.execute("FCData.sources[2996] = { vendorPrice = 50 }")
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 30, 75)], open=197))
    crafts = v.now.crafts
    assert v.total == "Materials still to buy: " + fc.ns.Prices.Format(crafts * 50 + crafts * 10)
    fc.game(BagCount=lambda i: 999)
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 30, 75)], open=197))
    assert v.total is None and v.now.craftCount == min(v.now.crafts, v.now.to - 30)


def test_helper_without_data(fc, state):
    fc.ns.Data = None
    assert fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 1, 75)], open=197)) is None


# Fix 1: the batch never runs past the skill where the recipe stops being best ----------

CLAUSE = " · crafts 11 at a time so none are wasted"


def test_yellow_recipe_is_crafted_in_safe_batches(fc, state):
    fc.game(BagCount=lambda i: 999, TotalCount=lambda i: 999, KnowsSpell=lambda s: s in (2963, 2387))
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 36, 75)], open=197))
    n = v.now
    assert (n.spell, n["from"], n.to) == (2387, 36, 47)     # yellow from 35 until green at 47
    assert n.crafts > 11 and n.text == f"Make {n.crafts} × Linen Cloak"
    assert n.craftCount == 11
    assert n.sub == "36 → 47 · yellow · you can make 999 now" + CLAUSE


def test_orange_recipe_batch_is_unchanged(fc, state):
    fc.game(BagCount=lambda i: 12 if i == 2589 else 0, TotalCount=lambda i: 0,
            KnowsSpell=lambda s: s in (2963, 2387))
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 1, 75)], open=197))
    assert (v.now.spell, v.now.craftCount) == (2963, 6)
    assert v.now.sub == "1 → 26 · orange · you can make 6 now"


def test_short_of_materials_needs_no_clause(fc, state):
    fc.game(BagCount=lambda i: 3 if i in (2996, 2320) else 0, TotalCount=lambda i: 0,
            KnowsSpell=lambda s: s in (2963, 2387))
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 36, 75)], open=197))
    assert (v.now.spell, v.now.canMake, v.now.craftCount) == (2387, 3, 3)
    assert v.now.sub == "36 → 47 · yellow · you can make 3 now"


# Fix 2: gathering professions and the linked title ---------------------------------------

@pytest.fixture
def gather(fc):
    fc.data("tests/fixtures/data_gather.lua")
    return fc


def test_title_parts_link_the_profession(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 1, 75)], open=197))
    parts = [(p.text, p.page, p.id) for p in v.titleParts.values()]
    assert parts == [("Tailoring", "profession", 197), (" 1 / 75", None, None)]
    assert "".join(p[0] for p in parts) == v.title
    assert v.kind == "craft"


def test_smelting_is_a_craft_step_for_a_miner(gather, state):
    gather.game(BagCount=lambda i: 5, TotalCount=lambda i: 5, KnowsSpell=lambda s: True)
    v = gather.ns.HelperView.Build(186, state(professions=[(186, "Mining", 1, 75)], open=186))
    assert v.kind == "gather"
    assert (v.now.kind, v.now.spell, v.now["from"], v.now.to) == ("craft", 2657, 1, 50)
    assert v.now.text == f"Make {v.now.crafts} × Smelt Copper" and v.now.craftCount == 5
    assert v["next"].text == "Next: gather to raise your skill"
    assert len(v.details) == 1 and v.details[1].name == "Copper Ore"


def test_a_miner_with_nothing_to_smelt_is_told_to_gather(gather, state):
    gather.game(BagCount=lambda i: 5, TotalCount=lambda i: 5, KnowsSpell=lambda s: True)
    v = gather.ns.HelperView.Build(186, state(professions=[(186, "Mining", 60, 75)], open=186))
    assert (v.now.kind, v.now.text) == ("gather", "Nothing to craft for skill here: gather instead.")
    assert v["next"] is None and len(v.details) == 0 and v.total is None
    assert "trainer" not in v.now.text


def test_a_miner_at_the_rank_cap_visits_a_trainer_then_gathers(gather, state):
    gather.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    v = gather.ns.HelperView.Build(186, state(professions=[(186, "Mining", 75, 75)], open=186))
    assert (v.now.kind, v.now.text) == ("rank", "Visit a trainer for Journeyman")
    assert v["next"].text == "Next: gather to raise your skill"


# Final fix, Critical 1: the helper never offers to craft a recipe the character lacks --------

@pytest.fixture
def learn(fc):
    fc.data("tests/fixtures/data_learn.lua")
    return fc


def test_helper_for_an_unknown_recipe(learn, state):
    fc = learn
    fc.game(BagCount=lambda i: 50, TotalCount=lambda i: 50, KnowsSpell=lambda s: s == 7183)
    st = state(professions=[(171, "Alchemy", 60, 75)], open=171, zone_map=1429, zone_xy=(0.5, 0.5))
    v = fc.ns.HelperView.Build(171, st)
    n = v.now
    assert (n.kind, n.spell, n.unknown, n.canMake, n.craftCount) == ("craft", 2331, True, 0, 0)
    assert n.text == f"Make {n.crafts} × Minor Mana Potion"
    learn_line = fc.ns.RecipeView.Build(2331, st).learn
    assert n.sub == f"60 → {n.to} · orange · learn it first: {learn_line}"
    assert "you can make" not in n.sub
    assert len(v.details) == 3                                  # the materials are still listed


def test_helper_for_a_known_recipe_is_unchanged(learn, state):
    fc = learn
    fc.game(BagCount=lambda i: 50, TotalCount=lambda i: 50, KnowsSpell=lambda s: s in (7183, 2331))
    n = fc.ns.HelperView.Build(171, state(professions=[(171, "Alchemy", 60, 75)], open=171)).now
    assert n.unknown is None and n.canMake == 50 and n.craftCount == 15     # 60 up to the rank at 75
    assert n.sub == "60 → 75 · orange · you can make 50 now · crafts 15 at a time so none are wasted"


def test_one_helper_build_asks_known_once(fc, state):
    calls = []
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: calls.append(s) or s in (2963, 2387))
    fc.lua.execute("local ns = ...; KnownCalls = 0; local known = ns.State.Known;"
                   " ns.State.Known = function(...) KnownCalls = KnownCalls + 1; return known(...) end", fc.ns)
    fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 1, 75)], open=197))
    assert sorted(calls) == [2387, 2963]                        # each recipe asked once
    assert fc.lua.globals().KnownCalls == 1
