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
    steps = list(fc.ns.Path.Next(197, 75, 75, known, ONE).values())
    assert (steps[0].kind, steps[0].at, steps[0].name) == ("rank", 75, "Journeyman")


def test_rank_step_depends_on_max(fc):
    cloak = fc.ns.Recipes.Get(2387)
    cloak.yellow, cloak.grey, cloak.green = 90, 130, 110   # still craftable past 75
    known = fc.lua.table_from({2387: True})
    kinds = lambda mx: [s.kind for s in fc.ns.Path.Build(197, 70, 80, known, ONE, mx).values()]
    assert "rank" not in kinds(150)
    assert "rank" in kinds(75)
    assert "rank" in kinds(None)


def test_next_has_no_rank_step_of_its_own(fc):
    known = fc.lua.table_from({2387: True})
    steps = list(fc.ns.Path.Next(197, 70, 150, known, ONE).values())
    assert [s.kind for s in steps] == ["trainer"]  # grey recipes only past 60; nothing learnable


def test_cost_function_changes_the_pick(fc):
    known = fc.lua.table_from({2963: True, 2387: True})
    bolt = fc.ns.Recipes.Get(2963).makes
    dear_linen = lambda item: 1 if item == bolt else (50 if item == 2589 else 1)
    first = fc.ns.Path.Build(197, 1, 20, known, dear_linen)[1]
    assert first.spell == 2387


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
    assert rows == [(2589, 50), (2996, 15), (2320, 15)]


def test_data_missing_is_harmless(fc):
    fc.ns.Data = None
    known = fc.lua.table()
    assert [s.kind for s in fc.ns.Path.Build(197, 1, 40, known, ONE).values()] == ["trainer"]
    assert len(fc.ns.Path.Next(197, 1, 75, known, ONE)) == 1
    assert len(fc.ns.Path.Shopping(fc.lua.table())) == 0
