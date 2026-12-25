import pytest


@pytest.fixture
def fc(fc):
    fc.load_core()
    fc.data("tests/fixtures/data_small.lua")
    return fc


def joined(parts):
    return "".join(p.text for p in parts.values())


def lines(now):
    """The lines under the name on the card, each as a string."""
    return [joined(parts) for parts in now.lines.values()] if now.lines else []


def action(now):
    """What the card's main button does: its kind, its words, and the page it opens or the place it shows."""
    a = now.action
    if a is None:
        return None
    where = (a.page, a.id) if a.page else a.place and (a.place.map, a.place.label)
    return (a.kind, a.label, where)


@pytest.fixture(autouse=True)
def can_craft(fc):
    """This client can start a craft from a button (it can not when C_TradeSkillUI lacks CraftRecipe)."""
    fc.game(CanCraft=lambda: True)


def test_helper_for_a_new_tailor(fc, state):
    fc.game(BagCount=lambda i: 12 if i == 2589 else 0, TotalCount=lambda i: 12 if i == 2589 else 0,
            KnowsSpell=lambda s: s in (2963, 2387))
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 1, 75)], open=197))
    assert (v.name, v.far, v.costMode) == ("Tailoring", "1 of 75", "estimate")
    n = v.now
    assert (n.kind, n.spell, n.crafts, n.canMake, n.craftCount) == ("craft", 2963, 25, 6, 6)
    assert (n.lead, n.title, n.page, n.id) == ("Make 25", "Bolt of Linen Cloth", "recipe", 2963)
    assert n.text == "Make 25 Bolt of Linen Cloth" and n.item == fc.ns.Recipes.Get(2963).makes
    assert n.gain == "Skill 1 to 26, orange: a point every time" and lines(n) == []
    assert action(n) == ("craft", "Craft 6", None) and n.why == "You have enough for 6."
    after = v["next"]
    assert after.text == "Then Linen Cloak" and after.sub.startswith("Make ") and ", skill 26 to " in after.sub
    d = v.details[1]
    assert (d.name, d.need, d.have, d.short) == ("Linen Cloth", 50, 12, 38)
    assert joined(d.how) == d.where and d.where.startswith("Dropped by ") and d.price is None
    assert v.readyText == "0 of 1 ready"
    assert v.total is None, "nobody has a price for it, and it is not bought"


def test_helper_with_nothing_in_bags(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 30, 75)], open=197))
    assert (v.now.spell, v.now.canMake, v.now.craftCount) == (2387, 0, 0)
    thread = [r for r in v.details.values() if r.item == 2320][0]
    assert thread.price == "10c each" and thread.where.startswith("Sold by ")
    assert joined(thread.how) == thread.where + ", 10c each"
    assert action(v.now) == ("find", "How to make Bolt of Linen Cloth", ("recipe", 2963))
    assert v.now.why == "Not enough for one yet."


def test_helper_trainer_rank_and_missing_profession(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    v = fc.ns.HelperView.Build(171, state(professions=[(171, "Alchemy", 10, 75)], open=171))
    assert (v.now.kind, v.now.lead, v.now.title) == \
        ("learn", "Your trainer has nothing more here.", "No better recipe yet")
    assert lines(v.now) == ["Your trainer teaches Elixir of Minor Strength at skill 15."]
    assert v.now.action is None and v.now.item is None and v.now.art == "professions"
    assert len(v.details) == 0 and v.total is None
    assert fc.ns.HelperView.Build(197, state(professions=[])) is None


def test_helper_enchant_is_not_batch_crafted(fc, state):
    fc.game(BagCount=lambda i: 99, TotalCount=lambda i: 99, KnowsSpell=lambda s: True)
    v = fc.ns.HelperView.Build(333, state(professions=[(333, "Enchanting", 1, 75)], open=333))
    assert v.now.enchant and v.now.craftCount == 0
    assert lines(v.now) == ["Cast it from the profession window."] and v.now.action is None


def test_an_enchantment_without_its_materials_names_what_to_find(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    n = fc.ns.HelperView.Build(333, state(professions=[(333, "Enchanting", 1, 75)], open=333)).now
    assert lines(n) == [], "no word of casting while nothing can be cast"
    assert n.action.kind == "find" and n.why == "Not enough for one yet."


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
    assert joined(linen.how) == linen.where + ". Auctionator: 1s 20c each"
    assert v.total.endswith("s still to buy") and "no price" not in v.total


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
    assert (v.now.title, v.now.page, v.now.id) == ("Linen Cloak", "recipe", 2387)
    thread = [r for r in v.details.values() if r.item == 2320][0]
    assert thread.source.kind == "vendor" and thread.source.text == thread.where
    assert thread.cost == 10
    assert [p.page for p in thread.how.values() if p.page] == ["npc", "zone"], "the seller and the zone are links"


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
    assert (v.now.kind, v.now.lead, v.now.title) == ("rank", "Time to visit a trainer", "Learn Journeyman")
    assert v.now.art == "professions" and v.now.page is None
    assert len(v.details) == 0 and v.total is None
    assert v["next"].text == "Then Linen Cloak" and ", skill 75 to " in v["next"].sub
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 300, 300)], open=197))
    assert (v.now.kind, v.now.lead, v.now.title, v.now.art) == \
        ("done", "Skill 300", "Nothing left to level", "favourites")
    assert v["next"] is None and v.now.action is None


def test_total_when_everything_is_priced_and_when_nothing_is_short(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    fc.lua.execute("FCData.sources[2996] = { vendorPrice = 50 }")
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 30, 75)], open=197))
    crafts = v.now.crafts
    assert v.total == fc.ns.Prices.Format(crafts * 50 + crafts * 10) + " still to buy"
    fc.game(BagCount=lambda i: 999)
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 30, 75)], open=197))
    assert v.total is None and v.now.craftCount == min(v.now.crafts, v.now.to - 30)
    assert v.readyText == "2 of 2 ready"
    assert [joined(d.how) for d in v.details.values()] == ["You have all of it"] * 2


def test_the_total_gives_the_part_that_has_a_price(fc, state):
    """Was "Still to buy: some have no price", which said nothing, under things nobody sells."""
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 30, 75)], open=197))
    assert [(r.item, r.cost) for r in v.details.values()] == [(2996, None), (2320, 10)]
    assert v.total == fc.ns.Prices.Format(v.now.crafts * 10) + " and more still to buy"
    fc.game(BagCount=lambda i: 999 if i == 2320 else 0)
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 30, 75)], open=197))
    assert v.total is None, "what is left has no price"


def test_helper_without_data(fc, state):
    fc.ns.Data = None
    assert fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 1, 75)], open=197)) is None


# Fix 1: the batch never runs past the skill where the recipe stops being best ----------

def test_yellow_recipe_is_crafted_in_safe_batches(fc, state):
    fc.game(BagCount=lambda i: 999, TotalCount=lambda i: 999, KnowsSpell=lambda s: s in (2963, 2387))
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 36, 75)], open=197))
    n = v.now
    assert (n.spell, n["from"], n.to) == (2387, 36, 47)     # yellow from 35 until green at 47
    assert n.crafts > 11 and n.text == f"Make {n.crafts} Linen Cloak"
    assert n.craftCount == 11
    assert n.gain == "Skill 36 to 47, yellow: a point most times"
    assert action(n)[:2] == ("craft", "Craft 11") and n.why == "11 at a time, so none are wasted."


def test_orange_recipe_batch_is_unchanged(fc, state):
    fc.game(BagCount=lambda i: 12 if i == 2589 else 0, TotalCount=lambda i: 0,
            KnowsSpell=lambda s: s in (2963, 2387))
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 1, 75)], open=197))
    assert (v.now.spell, v.now.craftCount) == (2963, 6)
    assert v.now.why == "You have enough for 6."


def test_short_of_materials_needs_no_clause(fc, state):
    fc.game(BagCount=lambda i: 3 if i in (2996, 2320) else 0, TotalCount=lambda i: 0,
            KnowsSpell=lambda s: s in (2963, 2387))
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 36, 75)], open=197))
    assert (v.now.spell, v.now.canMake, v.now.craftCount) == (2387, 3, 3)
    assert v.now.gain == "Skill 36 to 47, yellow: a point most times" and v.now.why == "You have enough for 3."


def test_enough_for_part_of_it_and_a_smaller_batch_are_both_said(fc, state):
    fc.game(BagCount=lambda i: 13 if i in (2996, 2320) else 0, TotalCount=lambda i: 0,
            KnowsSpell=lambda s: s in (2963, 2387))
    n = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 36, 75)], open=197)).now
    assert (n.canMake, n.craftCount) == (13, 11) and n.crafts > 13
    assert n.why == "You have enough for 13. 11 at a time, so none are wasted."


def test_enough_for_all_of_it_needs_no_words(fc, state):
    fc.game(BagCount=lambda i: 999, TotalCount=lambda i: 999, KnowsSpell=lambda s: s in (2963, 2387))
    n = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 1, 75)], open=197)).now
    assert action(n)[:2] == ("craft", f"Craft {n.crafts}") and n.why is None


def test_a_recipe_that_seldom_gives_a_point_says_so(fc, state):
    """Green: only an override (content/overrides.json) puts one on the path."""
    fc.game(BagCount=lambda i: 999, TotalCount=lambda i: 999, KnowsSpell=lambda s: s in (2963, 2387))
    fc.lua.execute("local ns = ...; local steps = ns.ProfessionView.Steps;"
                   " ns.ProfessionView.Steps = function(...) local s, m = steps(...); s[1]['from'] = 50; return s, m end",
                   fc.ns)
    n = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 36, 75)], open=197)).now
    assert n.colour == "green" and n.gain == "Skill 50 to 47, green: a point now and then"


def test_a_client_that_can_not_craft_from_a_button_is_told_the_number(fc, state):
    fc.game(BagCount=lambda i: 999, TotalCount=lambda i: 999, KnowsSpell=lambda s: s in (2963, 2387),
            CanCraft=lambda: False)
    n = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 36, 75)], open=197)).now
    assert n.action is None and n.why == "You have enough for 999."


# Fix 2: gathering professions and the linked title ---------------------------------------

@pytest.fixture
def gather(fc):
    fc.data("tests/fixtures/data_gather.lua")
    return fc



def test_smelting_is_a_craft_step_for_a_miner(gather, state):
    gather.game(BagCount=lambda i: 5, TotalCount=lambda i: 5, KnowsSpell=lambda s: True)
    v = gather.ns.HelperView.Build(186, state(professions=[(186, "Mining", 1, 75)], open=186))
    assert v.kind == "gather"
    assert (v.now.kind, v.now.spell, v.now["from"], v.now.to) == ("craft", 2657, 1, 50)
    assert v.now.text == f"Make {v.now.crafts} Smelt Copper" and v.now.craftCount == 5
    assert (v["next"].text, v["next"].sub, v["next"].art) == ("Then gather to raise your skill", None, "farms")
    assert len(v.details) == 1 and v.details[1].name == "Copper Ore"


def test_a_miner_with_nothing_to_smelt_is_told_to_gather(gather, state):
    gather.game(BagCount=lambda i: 5, TotalCount=lambda i: 5, KnowsSpell=lambda s: True)
    v = gather.ns.HelperView.Build(186, state(professions=[(186, "Mining", 60, 75)], open=186))
    assert (v.now.kind, v.now.lead, v.now.title, v.now.art) == \
        ("gather", "Nothing to make here", "Go and gather", "farms")
    assert lines(v.now) == ["Ore you mine raises this skill, not crafting."]
    assert action(v.now) == ("open", "Where to gather", ("profession", 186))
    assert v["next"] is None and len(v.details) == 0 and v.total is None
    assert "trainer" not in v.now.text


def test_a_miner_at_the_rank_cap_visits_a_trainer_then_gathers(gather, state):
    gather.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    v = gather.ns.HelperView.Build(186, state(professions=[(186, "Mining", 75, 75)], open=186))
    assert (v.now.kind, v.now.title) == ("rank", "Learn Journeyman")
    assert v["next"].text == "Then gather to raise your skill"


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
    assert n.text == f"Make {n.crafts} Minor Mana Potion"
    learn_line = fc.ns.RecipeView.Build(2331, st).learn
    assert n.gain == f"Skill 60 to {n.to}, orange: a point every time"
    assert lines(n) == [f"Learn it first: {learn_line}"]
    links = [(p.page, p.id) for p in n.lines[1].values() if p.page]
    assert [page for page, _ in links] == ["npc", "zone"]    # the trainer and the zone open their pages
    trainer = fc.ns.Links.To("npc", links[0][1]).text
    assert action(n) == ("map", "Show on map", (links[1][1], trainer)) and n.why is None
    assert len(v.details) == 3                                  # the materials are still listed


def test_helper_for_a_known_recipe_is_unchanged(learn, state):
    fc = learn
    fc.game(BagCount=lambda i: 50, TotalCount=lambda i: 50, KnowsSpell=lambda s: s in (7183, 2331))
    n = fc.ns.HelperView.Build(171, state(professions=[(171, "Alchemy", 60, 75)], open=171)).now
    assert n.unknown is None and n.canMake == 50 and n.craftCount == 15     # 60 up to the rank at 75
    assert n.gain == "Skill 60 to 75, orange: a point every time"
    assert n.why is None or n.why == "15 at a time, so none are wasted."
    assert n.lines is None


def test_one_helper_build_asks_known_once(fc, state):
    calls = []
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: calls.append(s) or s in (2963, 2387))
    fc.lua.execute("local ns = ...; KnownCalls = 0; local known = ns.State.Known;"
                   " ns.State.Known = function(...) KnownCalls = KnownCalls + 1; return known(...) end", fc.ns)
    fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 1, 75)], open=197))
    assert sorted(calls) == [2387, 2963]                        # each recipe asked once
    assert fc.lua.globals().KnownCalls == 1


# The line about the step after this one (2026-12-21) ---------------------------------------------

def test_the_next_line_says_when_the_recipe_must_be_learned_first(learn, state):
    fc = learn
    fc.known = {7183}
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: s in fc.known)
    st = state(professions=[(171, "Alchemy", 20, 75)], open=171)
    v = fc.ns.HelperView.Build(171, st)
    assert (v.now.spell, v["next"].spell) == (7183, 2331)
    after = v["next"]
    assert after.text == "Then learn Minor Mana Potion" and after.sub.startswith("Make "), after.sub
    assert [(p.page, p.id) for p in after.parts.values() if p.page] == [("recipe", 2331)]
    fc.known.add(2331)
    after = fc.ns.HelperView.Build(171, st)["next"]
    assert after.text == "Then Minor Mana Potion" and after.sub.startswith("Make ")


def test_the_next_line_says_where_the_path_ends(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: s in (2963, 2387))
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 36, 75)], open=197))
    assert (v.now.spell, v["next"].kind) == (2387, "learn")
    assert (v["next"].text, v["next"].sub) == ("Then your trainer has nothing more", "At skill 47")
    fc.lua.execute("""
        FCData.recipes[9001] = { name = "Lucky Cloak", skillLine = 197, learn = 40, yellow = 60, green = 70,
            grey = 80, how = { "drop" }, mats = { 2996, 1 } }
        table.insert(FCData.byProfession[197], 9001)""")
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 37, 75)], open=197))
    assert (v["next"].text, v["next"].sub) == ("Then learn Lucky Cloak", "At skill 47 your trainer has nothing more")
    assert v["next"].brief == "At skill 47", "beside a name that takes two rows"
    assert [(p.page, p.id) for p in v["next"].parts.values() if p.page] == [("recipe", 9001)]


COOK_RANKS = """
FCData.items[16072] = { name = "Expert Cookbook" }
FCData.npcs[61] = { name = "Shandrina", side = "A", spots = { { 1429, 0.5, 0.5 } } }
FCData.ranks = { [197] = { { name = "Apprentice", from = 1, cap = 75 },
    { name = "Journeyman", from = 50, cap = 150, level = 10, how = "book", item = 16072, cost = 10000,
      vendors = { 61 } } } }
"""


@pytest.mark.parametrize("level, tail", [(5, ", level 10"), (10, "")])
def test_the_next_line_names_the_book_and_the_level_of_the_next_rank(fc, state, level, tail):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: s in (2963, 2387))
    fc.lua.execute(COOK_RANKS + "local r = FCData.recipes[2387]; r.yellow = 60; r.green = 90; r.grey = 300")
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 60, 75)], open=197, level=level))
    assert v["next"].text == "Then buy the Journeyman book"
    assert v["next"].sub == "At skill 75" + tail and v["next"].item == 16072
    assert ("item", 16072) in [(p.page, p.id) for p in v["next"].parts.values()], "its name is one click away"


@pytest.mark.parametrize("rank, level, text, sub, brief", [
    ('how = "quest", quest = "Clamlette Surprise", level = 35', 20, "Then do the quest Clamlette Surprise",
     "For Journeyman, at skill 75, level 35", "At skill 75, level 35"),
    ('how = "quest"', 40, "Then learn Journeyman from a quest", "At skill 75", None),
    ('how = "trainer"', 40, "Then visit a trainer for Journeyman", "At skill 75", None)])
def test_the_next_line_for_a_rank_that_comes_another_way(fc, state, rank, level, text, sub, brief):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: s in (2963, 2387))
    fc.lua.execute(COOK_RANKS + 'FCData.ranks[197][2] = { name = "Journeyman", from = 50, cap = 150, %s }\n' % rank
                   + "local r = FCData.recipes[2387]; r.yellow = 60; r.green = 90; r.grey = 300")
    after = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 60, 75)], open=197, level=level))["next"]
    assert (after.text, after.sub, after.brief) == (text, sub, brief)


# A rank to learn (2026-12-22): what the card for now says and what its button does ----------------------

@pytest.mark.parametrize("level, lead", [(5, "Reach level 10 first"), (10, "Time to buy a book")])
def test_a_rank_from_a_book_names_the_book_its_seller_and_the_level(fc, state, level, lead):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    fc.lua.execute(COOK_RANKS)
    n = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 75, 75)], open=197, level=level)).now
    assert (n.kind, n.lead, n.title, n.item) == ("rank", lead, "Learn Journeyman", 16072)
    said = lines(n)
    assert said == ["Buy Expert Cookbook.", said[-1]] and said[-1].startswith("Sold by Shandrina, ")
    assert said[-1].endswith("costs 1g")
    assert action(n) == ("map", "Show on map", (1429, "Shandrina"))
    assert (n.action.later or False) is (level < 10), "no call to go there yet"


def test_a_rank_from_a_trainer_shows_the_nearest_on_the_map(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    fc.lua.execute(COOK_RANKS + """FCData.ranks[197][2] = { name = "Journeyman", from = 50, cap = 150, level = 10,
        how = "trainer", trainers = { 61 }, cost = 500 }""")
    n = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 75, 75)], open=197, level=20)).now
    assert (n.lead, n.title, n.art) == ("Time to visit a trainer", "Learn Journeyman", "professions")
    assert len(lines(n)) == 1 and lines(n)[0].startswith("Nearest: Shandrina, ") and lines(n)[0].endswith("costs 5s")
    assert action(n) == ("map", "Show on map", (1429, "Shandrina"))
    fc.lua.execute("FCData.npcs[61].spots = nil")
    n = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 75, 75)], open=197, level=20)).now
    assert n.action is None, "nobody knows where: no button that does nothing"


@pytest.mark.parametrize("rank, lead, said", [
    ('how = "quest", quest = "The Long Road"', "Time for a quest", ["Do the quest The Long Road."]),
    ('how = "quest"', "Time for a quest", ["It comes from a quest."]),
    ('how = "book"', "Time for a book", ["It comes from a book."]),
    ("", "To go past skill 75", [])])
def test_a_rank_that_comes_another_way_says_what_is_recorded(fc, state, rank, lead, said):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    fc.lua.execute(COOK_RANKS + 'FCData.ranks[197][2] = { name = "Journeyman", from = 50, cap = 150, %s }' % rank)
    n = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 75, 75)], open=197, level=20)).now
    assert (n.lead, n.title, lines(n), n.action) == (lead, "Learn Journeyman", said, None)
    fc.lua.execute("FCData.ranks[197][2].level = 30")
    n = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 75, 75)], open=197, level=20)).now
    assert (n.lead, lines(n)) == ("Reach level 30 first", said or ["To go past skill 75."])


# Finding a material (2026-12-22) ------------------------------------------------------------------------------

def short_of_thread(fc, state):
    """Linen Cloaks with cloth in the bags and no thread."""
    fc.game(BagCount=lambda i: 500 if i == 2996 else 0, TotalCount=lambda i: 500 if i == 2996 else 0,
            KnowsSpell=lambda s: True)
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 30, 75)], open=197, zone_map=1429))
    assert v.now.canMake == 0 and v.now.action.label == "Find Coarse Thread"
    return v.now.action


def test_a_material_somebody_sells_is_shown_on_the_map(fc, state):
    a = short_of_thread(fc, state)
    seller = fc.ns.Sources.For(2320, state(zone_map=1429).zone)[1]
    assert a.page is None and (a.place.map, a.place.x, a.place.y) == (seller.map, seller.x, seller.y)
    assert a.place.label == fc.ns.Links.To("npc", seller.npc).text


def test_a_material_nobody_sells_opens_its_farm_sites_and_without_them_its_page(fc, state):
    fc.lua.execute("FCData.sources[2320].vendors = nil; FCData.farms = { [2320] = { { map = 1429 } } }")
    a = short_of_thread(fc, state)
    assert (a.place, a.page, a.id) == (None, "farms", 2320)
    fc.lua.execute("FCData.farms = nil")
    a = short_of_thread(fc, state)
    assert (a.place, a.page, a.id) == (None, "item", 2320)


def test_places_are_looked_up_again_when_the_character_moves(fc, state):
    """A bag change keeps what was found; another zone, another place or the other side does not."""
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    fc.lua.execute("local ns = ...; Asked = 0; local f = ns.Sources.For;"
                   " ns.Sources.For = function(...) Asked = Asked + 1; return f(...) end", fc.ns)
    asked = lambda **who: (fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 30, 75)], open=197, **who)),
                           fc.lua.globals().Asked)[1]
    first = asked(zone_map=1429, zone_xy=(.5, .5))
    assert first > 0 and asked(zone_map=1429, zone_xy=(.5, .5)) == first
    counts = [asked(zone_map=1429, zone_xy=(.6, .5)), asked(zone_map=1430, zone_xy=(.6, .5)),
              asked(zone_map=1430, zone_xy=(.6, .5), faction="H")]
    assert first < counts[0] < counts[1] < counts[2]


def test_an_item_the_game_no_longer_has_is_not_looked_for(fc, state):
    """Item 23567 is called DEPRECATED ITEM in the game's own files: nobody can find that. The build marks it."""
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    fc.lua.execute('FCData.items[2589].name, FCData.items[2589].gone = "Removed item", true')
    n = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 1, 75)], open=197)).now
    assert n.action is None and n.why == "Not enough for one yet."


# A recipe to learn from an item (2026-12-22): who sells it, and whether it is there at all ----------------------

SOLD = """
FCData.items[16072] = { name = "Pattern: Linen Cloak" }
FCData.npcs[61] = { name = "Khole Jinglepocket", spots = { { 1429, 0.5, 0.5 } } }
FCData.sources[16072] = { %s }
local r = FCData.recipes[2387]
r.how, r.trainers, r.recipeItems, r.learn = { "vendor" }, nil, { 16072 }, 285
"""


@pytest.mark.parametrize("source, line", [
    ("vendors = { { npc = 61, price = 16000 } }, vendorPrice = 16000", " \u00b7 costs 1g 60s"),
    ("special = { { npc = 61, price = 5000, why = 'Feast of Winter Veil only', occasional = true } }",
     " (Feast of Winter Veil only, 50s each)")])
def test_a_recipe_that_is_sold_names_the_seller_the_place_and_the_condition(fc, state, source, line):
    """The button led to somebody the card did not name, who may only be there at a festival."""
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    fc.lua.execute(SOLD % source)
    n = pinned(fc, state, 2).now
    place = fc.ns.Data.maps[1429].name
    assert lines(n) == ["Learn it first: Pattern: Linen Cloak, skill 285", f"Sold by Khole Jinglepocket, {place}{line}"]
    assert [(p.page, p.id) for i in (1, 2) for p in n.lines[i].values() if p.page] == \
        [("item", 16072), ("npc", 61), ("zone", 1429)]
    assert action(n) == ("map", "Show on map", (1429, "Khole Jinglepocket"))


def test_a_favor_is_asked_for_once(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    fc.lua.execute(SOLD % """special = { { npc = 61, why = "for 30 Merchant's Favor" } }""" + "r.favor = 30")
    said = lines(pinned(fc, state, 2).now)
    assert said[0] == "Learn it first: Pattern: Linen Cloak, skill 285"
    assert said[1].endswith(" (for 30 Merchant's Favor)")


def test_a_recipe_with_another_way_too_keeps_all_its_ways(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    fc.lua.execute(SOLD % "vendors = { { npc = 61 } }" + 'r.how = { "vendor", "drop" }')
    said = lines(pinned(fc, state, 2).now)
    assert said[0] == "Learn it first: Pattern: Linen Cloak sold by a vendor or drops from enemies, skill 285"
    assert said[1].startswith("Sold by Khole Jinglepocket, ")


def test_nobody_is_sent_to_a_seller_for_a_recipe_that_may_not_be_there(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    fc.lua.execute(SOLD % "vendors = { { npc = 61 } }" + "r.how, r.unlisted = nil, true")
    n = pinned(fc, state, 2).now
    assert len(lines(n)) == 1 and lines(n)[0].endswith("not known to be available in Forever yet")
    assert action(n) == ("open", "Look up the recipe", ("item", 16072))
    fc.lua.execute("FCData.recipes[2387].recipeItems = nil")
    assert action(pinned(fc, state, 2).now) == ("open", "Look up the recipe", ("recipe", 2387))


# Nothing cut off: parts broken over rows between words -------------------------------------------------

def wrap(fc, parts, room, width=lambda text: 10 * len(text)):
    lua = fc.lua
    parts = lua.table(*[lua.table(text=t, page=p, id=i) for t, p, i in parts])
    rows = fc.ns.HelperView.WrapParts(parts, room, width)
    return [[(p.text, p.page, p.id) for p in row.values()] for row in rows.values()]


def test_long_lines_break_between_words_and_names_stay_links_on_both_rows(fc):
    parts = [("Sold by ", None, None), ("Smith Argus", "npc", 514), (", ", None, None), ("Elwynn Forest", "zone", 1429)]
    assert wrap(fc, parts, 1000) == [parts]
    assert wrap(fc, parts, 90) == [
        [("Sold by", None, None)], [("Smith", "npc", 514)], [("Argus", "npc", 514), (",", None, None)],
        [("Elwynn", "zone", 1429)], [("Forest", "zone", 1429)]]
    assert wrap(fc, parts[1:2], 90) == [[("Smith", "npc", 514)], [("Argus", "npc", 514)]]


def test_a_name_that_fits_a_row_is_not_broken(fc):
    parts = [("Sold by ", None, None), ("Smith Argus", "npc", 514), (", ", None, None), ("Elwynn Forest", "zone", 1429)]
    assert wrap(fc, parts, 140) == [
        [("Sold by", None, None)], [("Smith Argus", "npc", 514), (",", None, None)], [("Elwynn Forest", "zone", 1429)]]
    assert wrap(fc, [("one two three four", None, None)], 90) == [[("one two", None, None)], [("three", None, None)],
                                                                  [("four", None, None)]]


def test_a_loose_name_fills_the_row_it_starts_on(fc):
    """"Then" is not left alone above a name that takes two rows anyway."""
    lua = fc.lua
    parts = lua.table(lua.table(text="Then "),
                      lua.table(text="Silvered Bronze Gauntlets", page="recipe", id=3, loose=True))
    rows = fc.ns.HelperView.WrapParts(parts, 250, lambda text: 10 * len(text))
    assert [joined(r) for r in rows.values()] == ["Then Silvered Bronze", "Gauntlets"]


@pytest.mark.parametrize("room, rows", [
    (400, ["Enchant Boots - Agility"]), (150, ["Enchant Boots -", "Agility"]), (145, ["Enchant", "Boots -", "Agility"])])
def test_a_hyphen_stays_with_the_word_before_it(fc, room, rows):
    got = wrap(fc, [("Enchant Boots - Agility", "recipe", 1)], room)
    assert ["".join(t for t, _, _ in r) for r in got] == rows
    assert all(p == ("recipe", 1) for r in got for _, *p in [(None, *x[1:]) for x in r] for p in [tuple(p)])


@pytest.mark.parametrize("room, rows", [
    (400, ["skill 210 \u00b7 costs 17s \u00b7 near: Bo Li"]),
    (260, ["skill 210 \u00b7 costs 17s", "near: Bo Li"]),         # the dot had room, the next fact had not
    (200, ["skill 210 \u00b7 costs", "17s \u00b7 near: Bo Li"]),
    (90, ["skill 210", "costs 17s", "near:", "Bo Li"])])         # and here the dot itself had none
def test_a_row_that_breaks_at_the_dot_between_two_facts_drops_it(fc, room, rows):
    parts = [("skill 210 \u00b7 costs 17s \u00b7 near: ", None, None), ("Bo Li", "npc", 1)]
    assert ["".join(t for t, _, _ in r) for r in wrap(fc, parts, room, lambda text: 10 * len(text.replace("\u00b7", ".")))] == rows


def test_a_dot_after_a_name_goes_too(fc):
    parts = [("Westfall", "zone", 1), (" \u00b7 costs 1g", None, None)]
    assert wrap(fc, parts, 105) == [[("Westfall", "zone", 1)], [("costs 1g", None, None)]]
    assert wrap(fc, parts, 85) == [[("Westfall", "zone", 1)], [("costs 1g", None, None)]]


def test_a_price_is_not_broken(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 30, 75)], open=197, zone_map=1429))
    how = [r for r in v.details.values() if r.item == 2320][0].how
    room = 10 * len(joined(how)) - 20
    rows = [joined(r) for r in fc.ns.HelperView.WrapParts(how, room, lambda text: 10 * len(text)).values()]
    assert len(rows) == 2 and rows[1] == "10c each", "not '10c' at the end of one row and 'each' on the next"


def test_a_word_wider_than_the_panel_gets_a_row_to_itself(fc):
    assert wrap(fc, [("a Gyrochronatom b", None, None)], 50) == [
        [("a", None, None)], [("Gyrochronatom", None, None)], [("b", None, None)]]
    assert wrap(fc, [("a b", None, None)], 0) == [[("a b", None, None)]]      # not laid out yet


# The card beside an item (2026-12-22) --------------------------------------------------------------------

def hover(fc, item, state, bags=0, total=0):
    fc.game(BagCount=lambda i: bags, TotalCount=lambda i: total)
    h = fc.ns.HelperView.Hover(item, state(zone_map=1429))
    return h, [(r.art or r.skillLine, r.text) for r in h.rows.values()]


def test_the_hover_card_counts_and_names_the_first_places(fc, state):
    h, rows = hover(fc, 2320, state, 6, 18)                       # Coarse Thread, from a seller
    assert (h.title, h.have, h.more) == ("Coarse Thread", "6 in bags, 12 in the bank", None)
    assert rows[0][0] == "gold" and rows[0][1].startswith("Sold by ") and rows[0][1].endswith(", 10c each")
    h, rows = hover(fc, 2589, state)
    assert rows[0][0] == "npc" and rows[0][1].startswith("Dropped by ")
    h, rows = hover(fc, 999999, state)
    assert (h.title, rows) == ("Item 999999", [("item", "No source recorded yet")])


def test_the_hover_card_has_a_price_among_three_rows(fc, state):
    fc.lua.execute("""
        Auctionator = { API = { v1 = { GetAuctionPriceByItemID = function(_, id) return 120 end } } }
        FCData.objs = FCData.objs or {}
        FCData.objs[9] = { name = "Linen Bush" }
        FCData.sources[2589].nodes = { { obj = 9 } }
        FCData.sources[2589].quests = { "A", "B", "C" }""")
    h, rows = hover(fc, 2589, state)
    assert rows[0] == ("farms", "Gathered from Linen Bush")
    assert len(rows) == 3 and rows[2] == ("gold", "Auctionator: 1s 20c each")
    count = len(fc.ns.Sources.For(2589, state(zone_map=1429).zone))
    assert h.more == f"{count - 2} more places: click to see all" and count - 2 > 1
    fc.lua.execute("FCData.sources[2589] = { nodes = { { obj = 9 } }, quests = { 'A', 'B' } }")
    assert hover(fc, 2589, state)[0].more == "1 more place: click to see all"


def test_the_hover_card_shows_what_makes_an_item_with_its_profession(fc, state):
    h, rows = hover(fc, fc.ns.Recipes.Get(2963).makes, state)
    assert (197, "Made with Tailoring: Bolt of Linen Cloth") in rows


# One craft is "1 craft" -----------------------------------------------------------------------------

def pinned(fc, state, crafts, **who):
    st = state(professions=[(197, "Tailoring", 1, 75)], open=197, **who)
    st.pinned, st.pinnedCrafts = 2387, crafts
    return fc.ns.HelperView.Build(197, st)


@pytest.mark.parametrize("crafts, text", [(1, "0 of 1 craft ready."), (3, "0 of 3 crafts ready.")])
def test_a_pinned_batch_counts_its_crafts_in_plain_words(fc, state, crafts, text):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    n = pinned(fc, state, crafts).now
    assert n.why == text and n.gain is None and n.lead == f"Make {crafts}"
    assert n.action.kind == "find"


def test_a_pinned_batch_that_is_ready_says_what_it_makes(fc, state):
    fc.game(BagCount=lambda i: 99, TotalCount=lambda i: 99, KnowsSpell=lambda s: True)
    fc.lua.execute("FCData.recipes[2387].makesCount = 2")
    n = pinned(fc, state, 4).now
    assert action(n)[:2] == ("craft", "Craft 4") and n.why == "Ready in bags. Makes 8."
    fc.lua.execute("FCData.recipes[2387].enchant = true")
    n = pinned(fc, state, 4).now
    assert n.action is None and n.craftCount == 0 and lines(n) == ["Cast it from the profession window."]


def test_a_pinned_batch_says_what_lies_in_the_bank_or_with_another_character(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 2 if i == 2320 else 0, AltCount=lambda i: 0,
            KnowsSpell=lambda s: True)
    n = pinned(fc, state, 4).now
    assert n.action.label == "Find Coarse Thread"
    assert lines(n) == ["Take 2 Coarse Thread from your bank. You'll still need 2 more."]
    assert [(p.text, p.page, p.id) for p in n.lines[1].values() if p.page] == [("Coarse Thread", "item", 2320)]
    fc.game(TotalCount=lambda i: 0, AltCount=lambda i: 9 if i == 2320 else 0)
    assert lines(pinned(fc, state, 4).now) == ["Check your other characters for 4 Coarse Thread."]


def test_a_pinned_recipe_that_is_not_known_says_where_to_learn_it(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    n = pinned(fc, state, 4).now
    assert n.unknown and lines(n)[0].startswith("Learn it first: ")
    assert n.action is None or n.action.kind in ("map", "open", "find")


# Where the button leads, and what is already owned -----------------------------------------------------

def test_a_material_from_a_container_opens_its_own_page_not_farm_sites(fc, state):
    """Meat out of clams: the farm sites on record are creatures that hardly ever drop it."""
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    fc.lua.execute("FCData.farms = { [2996] = { {} }, [2589] = { {} } }")
    fc.lua.execute("""local ns = ...; ns.Sources.For = function(item)
        return { { kind = item == 2996 and "inside" or "drop", text = "Inside a clam" } } end""", fc.ns)
    assert action(pinned(fc, state, 1).now) == ("find", "Find Bolt of Linen Cloth", ("item", 2996))
    fc.game(BagCount=lambda i: 9 if i == 2320 else 0)
    n = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 1, 75)], open=197)).now
    assert action(n) == ("find", "Find Linen Cloth", ("farms", 2589)), "cloth is farmed"


@pytest.mark.parametrize("bank, alts, line, how", [
    (4, 0, "Take 4 Coarse Thread from your bank.", "4 in your bank"),
    (0, 9, "Check your other characters for 4 Coarse Thread.", "9 with other characters"),
    (1, 3, "Take 1 Coarse Thread from your bank. You'll still need 3 more.",
     "1 in your bank, 3 with other characters")])
def test_what_is_owned_already_is_not_searched_for_or_bought(fc, state, bank, alts, line, how):
    fc.game(BagCount=lambda i: 9 if i == 2996 else 0, KnowsSpell=lambda s: True,
            TotalCount=lambda i: bank if i == 2320 else 9, AltCount=lambda i: alts if i == 2320 else 0)
    v = pinned(fc, state, 4)
    thread = [r for r in v.details.values() if r.item == 2320][0]
    assert lines(v.now) == [line] and v.now.action is None
    assert joined(thread.how) == how and v.total is None


def test_a_part_in_the_bank_leaves_the_rest_to_buy(fc, state):
    fc.game(BagCount=lambda i: 9 if i == 2996 else 0, KnowsSpell=lambda s: True, AltCount=lambda i: 0,
            TotalCount=lambda i: 1 if i == 2320 else 9)
    v = pinned(fc, state, 4)
    thread = [r for r in v.details.values() if r.item == 2320][0]
    assert v.now.action.label == "Find Coarse Thread" and v.total == "30c still to buy"
    assert joined(thread.how).startswith("1 in your bank. Sold by ")


def test_raising_a_skill_names_the_bank_too(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 60 if i == 2589 else 0, AltCount=lambda i: 0,
            KnowsSpell=lambda s: s in (2963, 2387))
    v = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 1, 75)], open=197))
    assert lines(v.now) == ["Take 50 Linen Cloth from your bank."] and v.now.action is None
    assert v.now.why == "Not enough for one yet."


def test_arrows_are_priced_by_the_stack_everywhere(fc, state):
    fc.lua.execute("local s = FCData.sources[2320]; s.stack, s.stackPrice = 200, 300")
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    thread = [r for r in pinned(fc, state, 1).details.values() if r.item == 2320][0]
    assert thread.price == "3s for 200" and joined(thread.how).endswith(", 3s for 200")
    assert "3s for 200" in " ".join(r.text for r in fc.ns.HelperView.Hover(2320, state()).rows.values())


def test_a_price_only_the_other_side_can_pay_is_not_named(fc, state):
    fc.lua.execute("FCData.sources[2320] = { vendors = { { npc = 66 } }, vendorPrice = 10 }")   # an Alliance vendor
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: True)
    for side, price, total in (("A", "10c each", "10c and more still to buy"), ("H", None, None)):
        s = state(professions=[(197, "Tailoring", 30, 75)], open=197, faction=side, pinned=2387)
        s.pinnedCrafts = 1
        v = fc.ns.HelperView.Build(197, s)
        thread = [r for r in v.details.values() if r.item == 2320][0]
        assert (thread.price, v.total) == (price, total), side


def test_a_few_in_the_bank_still_leave_something_to_find(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 2 if i == 2589 else 0, AltCount=lambda i: 0,
            KnowsSpell=lambda s: s in (2963, 2387))
    n = fc.ns.HelperView.Build(197, state(professions=[(197, "Tailoring", 1, 75)], open=197)).now
    assert lines(n) == ["Take 2 Linen Cloth from your bank. You'll still need 48 more."]
    assert n.action.label == "Find Linen Cloth"


@pytest.mark.parametrize("asks, times", [("Timbermaw Hold", 1), ("Barkskin Burrow", 2)])
def test_a_standing_is_asked_for_once(fc, state, asks, times):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    fc.lua.execute(SOLD % "vendors = { { npc = 61 } }" + """
        FCData.npcs[61].needs = "%s"; FCData.factions = { [576] = "Timbermaw Hold" }
        r.rep = { faction = 576, level = 5 }""" % asks)
    first, second = lines(pinned(fc, state, 2).now)
    assert "needs Friendly with Timbermaw Hold" in first
    assert first.count("needs ") + second.count("needs ") == times, second
    assert second == "Sold by Khole Jinglepocket, " + fc.ns.Data.maps[1429].name + (
        " (needs Barkskin Burrow reputation)" if times == 2 else "")


def test_a_fisher_is_sent_to_the_waters(gather, state):
    gather.game(BagCount=lambda i: 5, TotalCount=lambda i: 5, KnowsSpell=lambda s: True)
    v = gather.ns.HelperView.Build(356, state(professions=[(356, "Fishing", 60, 75)], open=356))
    a = v.now.action
    assert (a.kind, a.label, a.page, a.farms) == ("open", "Where to fish", "farms", "fish")
