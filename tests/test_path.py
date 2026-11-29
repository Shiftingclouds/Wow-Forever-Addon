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


def test_path_stops_at_trainer_when_nothing_is_learnable(fc):
    steps = list(fc.ns.Path.Build(171, 1, 40, fc.lua.table(), ONE).values())
    assert [(s.kind, s.at) for s in steps] == [("trainer", 1)]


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
    assert [s.kind for s in fc.ns.Path.Build(197, 1, 40, known, ONE).values()] == ["trainer"]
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
