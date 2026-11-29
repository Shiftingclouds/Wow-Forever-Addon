import pytest


@pytest.fixture
def fc(fc):
    fc.load_core()
    fc.data("tests/fixtures/data_small.lua")
    return fc


@pytest.fixture
def fc_gather(fc):
    fc.data("tests/fixtures/data_gather.lua")
    return fc


AUCTIONATOR = "Auctionator = { API = { v1 = { GetAuctionPriceByItemID = function() return 100 end } } }"


def test_next_steps_text_and_shopping(fc, state):
    fc.game(BagCount=lambda i: 12 if i == 2589 else 0, TotalCount=lambda i: 12 if i == 2589 else 0,
            KnowsSpell=lambda s: s in (2963, 2387))
    v = fc.ns.ProfessionView.Build(197, state(professions=[(197, "Tailoring", 1, 75)]))
    assert v.header == "your skill: 1 / 75"
    assert v.steps[1].text == "1 → 26   Make 25 × Bolt of Linen Cloth"
    assert [(r.name, r.need, r.have) for r in v.shopping.values()] == [("Linen Cloth", 50, 12)]


def test_craft_step_exposes_the_recipe_as_a_link_part(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: s in (2963, 2387))
    v = fc.ns.ProfessionView.Build(197, state(professions=[(197, "Tailoring", 1, 75)]))
    step = v.steps[1]
    assert step.spell == 2963
    parts = list(step.parts.values())
    assert "".join(p.text for p in parts) == step.text
    assert [(p.text, p.page, p.id) for p in parts if p.page] == [("Bolt of Linen Cloth", "recipe", 2963)]
    assert v.label is None          # no rank names among the steps, so nothing to label


def test_trainer_step_explains_missing_data(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    v = fc.ns.ProfessionView.Build(171, state(professions=[(171, "Alchemy", 10, 75)]))
    assert v.steps[1].text == "10   Visit a trainer: nothing you know gives skill here"   # recipes need 15 and 25
    assert v.steps[1].sub is None
    fc.lua.execute("FCData.recipes[2331].learn = nil")
    v = fc.ns.ProfessionView.Build(171, state(professions=[(171, "Alchemy", 10, 75)]))
    assert v.steps[1].sub == "1 recipe has no recorded learning skill yet"
    assert v.unknownLearn == 1
    fc.lua.execute("FCData.recipes[2329].learn = nil")
    v = fc.ns.ProfessionView.Build(171, state(professions=[(171, "Alchemy", 10, 75)]))
    assert v.steps[1].sub == "2 recipes have no recorded learning skill yet"


def test_rank_step_text_and_label(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: s in (2963, 2387))
    # let Linen Cloak stay useful all the way, so the path reaches the rank caps
    fc.lua.execute("local r = FCData.recipes[2387]; r.yellow = 60; r.grey = 300; r.spell = nil")
    v = fc.ns.ProfessionView.Build(197, state(professions=[(197, "Tailoring", 70, 75)]))
    texts = [s.text for s in v.allSteps.values()]
    assert "75   Visit a trainer for Journeyman" in texts
    assert v.fullLabel == "from Classic, not rechecked"
    assert v.label == "from Classic, not rechecked"      # a rank step is among the first three
    assert v.steps[1].text.startswith("70 → 75   Make ")


def test_not_learned(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    v = fc.ns.ProfessionView.Build(197, state(professions=[]))
    assert v.header == "You have not learned this profession" and len(v.steps) == 0
    assert len(v.shopping) == 0 and v.title == "Tailoring" and v.learned is False


def test_gathering_rows(fc_gather, state):
    v = fc_gather.ns.ProfessionView.Build(186, state(professions=[(186, "Mining", 70, 75)]))
    assert v.kind == "gather" and v.label == "from Classic, not rechecked"
    rows = [(r.name, r.skill, r.colour) for r in v.gather.values()]
    assert rows == [("Copper Vein", 1, "green"), ("Tin Vein", 65, "orange"), ("Lost Vein", 80, "orange")]


def test_gathering_zones_come_from_the_items_the_node_gives(fc_gather, state):
    v = fc_gather.ns.ProfessionView.Build(186, state(professions=[(186, "Mining", 70, 75)]))
    zones = {r.name: list(r.zones.values()) for r in v.gather.values()}
    assert zones == {"Copper Vein": [1429, 1431], "Tin Vein": [1431], "Lost Vein": []}
    parts = list(v.gather[1].zoneParts.values())
    assert [(p.text, p.page, p.id) for p in parts if p.page] == [("Elwynn Forest", "zone", 1429),
                                                               ("Duskwood", "zone", 1431)]


def test_gathering_index_is_built_once_per_data_table(fc_gather, state):
    s = state(professions=[(186, "Mining", 70, 75)])
    fc_gather.ns.ProfessionView.Build(186, s)
    assert fc_gather.ns.ProfessionView._indexBuilds == 1
    for _ in range(3):
        fc_gather.ns.ProfessionView.Build(186, s)
    assert fc_gather.ns.ProfessionView._indexBuilds == 1


def test_skinning_and_fishing(fc_gather, state):
    v = fc_gather.ns.ProfessionView.Build(393, state(professions=[(393, "Skinning", 100, 150)]))
    assert v.gatherNote == "Skin beasts up to level 20" and len(v.gather) == 0
    assert v.label == "from Classic, not rechecked"
    v = fc_gather.ns.ProfessionView.Build(356, state(professions=[(356, "Fishing", 1, 75)]))
    assert v.gatherNote == "Fishing areas are not covered yet." and len(v.gather) == 0
    # no Classic data is shown on the Fishing page, so it carries no Classic label
    assert v.label is None and v.fullLabel is None


def test_cost_mode(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: s in (2963, 2387))
    s = state(professions=[(197, "Tailoring", 1, 75)])
    assert fc.ns.ProfessionView.Build(197, s).costMode == "estimate"
    fc.lua.execute(AUCTIONATOR)
    assert fc.ns.ProfessionView.Build(197, s).costMode == "price"


def test_unknown_skill_line_and_missing_data_do_not_raise(fc, state):
    assert fc.ns.ProfessionView.Build(999999, state(professions=[])) is None
    fc.ns.Data = None
    assert fc.ns.ProfessionView.Build(197, state(professions=[])) is None
    assert len(fc.ns.ProfessionView.Index(state(professions=[]))) == 0


def test_trainers_nearest_first_and_at_most_ten(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    fc.lua.execute("""
        local D = FCData
        D.trainers[197] = { 901, 902, 903, 904, 905, 906, 907, 908, 909, 910, 911, 912 }
        for i = 901, 912 do D.npcs[i] = { name = "Trainer " .. i, spots = { { 1431, 0.5, 0.5 } } } end
        D.npcs[905].spots = { { 1429, 0.9, 0.9 } }
        D.npcs[909].spots = { { 1429, 0.2, 0.2 } }
    """)
    v = fc.ns.ProfessionView.Build(197, state(professions=[], zone_map=1429, zone_xy=(0.25, 0.25)))
    names = [t.name for t in v.trainers.values()]
    assert len(names) == 10
    assert names[:2] == ["Trainer 909", "Trainer 905"]          # same map, by distance
    first = v.trainers[1]
    assert (first.npc, first.map, first.where) == (909, 1429, "Elwynn Forest")
    assert (first.x, first.y) == (0.2, 0.2)


def test_trainers_none_recorded(fc_gather, state):
    v = fc_gather.ns.ProfessionView.Build(186, state(professions=[(186, "Mining", 70, 75)]))
    assert len(v.trainers) == 0


def test_steps_are_cached_until_something_they_depend_on_changes(fc, state):
    bags = {"n": 0}
    fc.game(BagCount=lambda i: bags["n"] if i == 2589 else 0, TotalCount=lambda i: 0,
            KnowsSpell=lambda s: s in (2963, 2387))
    PV = fc.ns.ProfessionView
    s = state(professions=[(197, "Tailoring", 1, 75)])
    PV.Build(197, s)
    assert PV._builds == 1
    bags["n"] = 30
    v = PV.Build(197, s)
    assert PV._builds == 1
    assert [r.have for r in v.shopping.values()] == [30]        # have is recounted
    PV.Build(197, state(professions=[(197, "Tailoring", 2, 75)]))
    assert PV._builds == 2                                       # skill changed
    PV.Build(197, state(professions=[(197, "Tailoring", 2, 150)]))
    assert PV._builds == 3                                       # cap changed
    fc.game(KnowsSpell=lambda s: s in (2963,))
    PV.Build(197, state(professions=[(197, "Tailoring", 2, 150)]))
    assert PV._builds == 4                                       # known recipes changed
    fc.lua.execute(AUCTIONATOR)
    PV.Build(197, state(professions=[(197, "Tailoring", 2, 150)]))
    assert PV._builds == 5                                       # cost mode changed


def test_known_is_asked_once_per_build(fc, state):
    calls = []
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: calls.append(s) or False)
    fc.ns.ProfessionView.Build(197, state(professions=[(197, "Tailoring", 1, 75)]))
    assert sorted(calls) == [2387, 2963]


def test_index_lists_own_professions_first_then_the_rest(fc, state):
    rows = fc.ns.ProfessionView.Index(state(professions=[(197, "Tailoring", 40, 75), (186, "Mining", 5, 75)]))
    rows = list(rows.values())
    assert len(rows) == 12
    assert [(r.skillLine, r.skill, r.max) for r in rows[:2]] == [(197, 40, 75), (186, 5, 75)]
    assert [r.name for r in rows[2:]] == sorted(r.name for r in rows[2:])
    assert rows[2].skill is None and rows[0].name == "Tailoring"


# Final fix, Critical 1: a step for a recipe the character does not know ----------------------

@pytest.fixture
def fc_learn(fc):
    fc.data("tests/fixtures/data_learn.lua")
    return fc


def test_unknown_step_says_learn_it_first_with_links(fc_learn, state):
    fc = fc_learn
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: s == 7183)
    st = state(professions=[(171, "Alchemy", 60, 75)], zone_map=1429, zone_xy=(0.5, 0.5), faction="A")
    v = fc.ns.ProfessionView.Build(171, st)
    step = v.steps[1]
    assert step.spell == 2331 and step.unknown is True
    assert step.text.startswith("60 → ") and step.text.endswith(" × Minor Mana Potion")
    learn = fc.ns.RecipeView.Build(2331, st)
    assert step.sub == "Learn it first: " + learn.learn
    assert step.sub.startswith("Learn it first: Trainer, skill 25 · costs 1s · nearest: ")
    parts = list(step.subParts.values())
    assert "".join(p.text for p in parts) == step.sub
    assert [p.page for p in parts if p.page] == ["npc", "zone"]


def test_known_step_has_no_learn_line(fc_learn, state):
    fc = fc_learn
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: s in (7183, 2331))
    v = fc.ns.ProfessionView.Build(171, state(professions=[(171, "Alchemy", 60, 75)]))
    assert v.steps[1].spell == 2331 and v.steps[1].unknown is None and v.steps[1].sub is None


def test_path_rebuilds_after_a_recipe_is_learned(fc_learn, state):
    fc = fc_learn
    known = {7183}
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: s in known)
    PV = fc.ns.ProfessionView
    s = state(professions=[(171, "Alchemy", 60, 75)])
    assert PV.Build(171, s).steps[1].unknown is True
    known.add(2331)
    v = PV.Build(171, s)
    assert PV._builds == 2 and v.steps[1].unknown is None


# Final fix, Important 4: trainers of the character's faction ---------------------------------

def test_trainers_of_the_other_side_are_left_out(fc, state):
    fc.game(BagCount=lambda i: 0, TotalCount=lambda i: 0, KnowsSpell=lambda s: False)
    fc.lua.execute("""
        local D = FCData
        D.trainers[197] = { 901, 902, 903 }
        D.npcs[901] = { name = "Horde Trainer", side = "H", spots = { { 1429, 0.2, 0.2 } } }
        D.npcs[902] = { name = "Alliance Trainer", side = "A", spots = { { 1429, 0.3, 0.3 } } }
        D.npcs[903] = { name = "Neutral Trainer", spots = { { 1429, 0.9, 0.9 } } }
    """)
    names = lambda f: [t.name for t in fc.ns.ProfessionView.Build(
        197, state(professions=[], zone_map=1429, zone_xy=(0.2, 0.2), faction=f)).trainers.values()]
    assert names("A") == ["Alliance Trainer", "Neutral Trainer"]
    assert names("H") == ["Horde Trainer", "Neutral Trainer"]
    assert names(None) == ["Horde Trainer", "Alliance Trainer", "Neutral Trainer"]


# Final fix, Important 5: the skinning rule ---------------------------------------------------

@pytest.mark.parametrize("skill,level", [(1, 10), (50, 15), (99, 19), (100, 20), (300, 60)])
def test_skinning_level(fc_gather, state, skill, level):
    v = fc_gather.ns.ProfessionView.Build(393, state(professions=[(393, "Skinning", skill, 300)]))
    assert v.gatherNote == f"Skin beasts up to level {level}"
    assert v.label == "from Classic, not rechecked"


# Final fix, small 4: a node that gives an item of its own name links that item ----------------

def test_gathering_row_links_the_item_of_the_same_name(fc_gather, state):
    fc = fc_gather
    fc.lua.execute("""
        FCData.items[103] = { name = "Tin Vein", quality = 1 }
        FCData.sources[103] = { nodes = { { obj = 2, pct = 100 } }, zones = { { map = 1431, n = 3 } } }
    """)
    rows = {r.name: r.item for r in fc.ns.ProfessionView.Build(
        186, state(professions=[(186, "Mining", 70, 75)])).gather.values()}
    assert rows == {"Copper Vein": None, "Tin Vein": 103, "Lost Vein": None}
