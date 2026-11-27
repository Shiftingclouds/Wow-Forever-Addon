from pathlib import Path

import pytest

from fc_tools import wago
from fc_tools.recipes import build_recipes

CSV = Path(__file__).parent / "fixtures" / "csv"
WT = {2331: {"skill": 25, "how": ["trainer"], "cost": 100}}


@pytest.fixture
def tables():
    return {name: wago.read_table(CSV / f"{name}.csv") for name in wago.TABLES}


def test_recipe_thresholds_and_mats(tables):
    recs, report = build_recipes(tables, {}, {}, set())
    r = recs[2331]
    assert (r.name, r.skill_line, r.yellow, r.grey) == ("Minor Mana Potion", 171, 65, 105)
    assert r.makes == 2455 and r.makes_count == 1 and not r.enchant
    assert sorted(r.mats) == [(785, 1), (2447, 1), (3371, 1)]


def test_linen_recipes(tables):
    recs, _ = build_recipes(tables, {}, {}, set())
    assert (recs[2963].yellow, recs[2963].grey, recs[2963].mats) == (25, 50, [(2589, 2)])
    assert (recs[2387].yellow, recs[2387].grey, recs[2387].mats) == (35, 60, [(2996, 1), (2320, 1)])
    assert recs[2963].makes == 2996


def test_enchant_has_no_item(tables):
    recs, _ = build_recipes(tables, {}, {}, set())
    assert recs[7418].enchant and recs[7418].makes is None


def test_learn_order(tables):
    recs, _ = build_recipes(tables, WT, {2329: 15}, set())
    assert (recs[2963].learn, recs[2963].learn_src, recs[2963].how) == (1, "auto", ["auto"])
    assert (recs[2331].learn, recs[2331].learn_src, recs[2331].how, recs[2331].train_cost) == \
        (25, "whatstraining", ["trainer"], 100)
    assert (recs[2329].learn, recs[2329].learn_src) == (15, "fix")
    assert (recs[44950].learn, recs[44950].learn_src) == (250, "item")
    assert 34261 in recs[44950].recipe_items


def test_learn_unknown_when_no_source_has_it(tables):
    recs, _ = build_recipes(tables, {}, {}, set())
    assert recs[2331].learn is None and recs[2331].learn_src is None and recs[2331].how is None


def test_unreleased_recipe_is_dropped_and_reported(tables):
    tables["ItemSparse"] = [r for r in tables["ItemSparse"] if r["ID"] != "2455"]
    recs, report = build_recipes(tables, {}, {}, set())
    assert 2331 not in recs and any(line.startswith("unreleased: 2331") for line in report)


def test_known_items_keep_a_recipe(tables):
    tables["ItemSparse"] = [r for r in tables["ItemSparse"] if r["ID"] != "2455"]
    recs, _ = build_recipes(tables, {}, {}, {2455})
    assert 2331 in recs


def test_whatstraining_skill_above_grey_is_reported(tables):
    recs, report = build_recipes(tables, {2331: {"skill": 200, "how": [], "cost": None}}, {}, set())
    assert any("2331" in line and "200" in line for line in report)


def test_unreleased_recipe_with_two_ability_rows_is_reported_once(tables):
    tables["ItemSparse"] = [r for r in tables["ItemSparse"] if r["ID"] != "2455"]
    row = next(r for r in tables["SkillLineAbility"] if r["Spell"] == "2331")
    tables["SkillLineAbility"].append(dict(row, ID="999999"))
    _, report = build_recipes(tables, {}, {}, set())
    assert sum(line.startswith("unreleased: 2331 ") for line in report) == 1


def _blank_name(tables, item):
    for r in tables["ItemSparse"]:
        if r["ID"] == str(item):
            r["Display_lang"] = ""


def test_recipe_with_a_nameless_product_is_dropped_and_reported(tables):
    _blank_name(tables, 2455)
    recs, report = build_recipes(tables, {}, {}, set())      # no name in ForeverDB either
    assert 2331 not in recs and any(line.startswith("unreleased: 2331 ") for line in report)


def test_recipe_with_a_nameless_material_is_dropped_and_reported(tables):
    _blank_name(tables, 3371)
    recs, report = build_recipes(tables, {}, {}, set())
    assert 2331 not in recs and any(line.startswith("unreleased: 2331 ") for line in report)


def test_a_name_in_foreverdb_keeps_the_recipe(tables):
    _blank_name(tables, 2455)
    recs, _ = build_recipes(tables, {}, {}, {2455})
    assert 2331 in recs


def test_nameless_recipe_item_is_removed_and_the_recipe_stays(tables):
    _blank_name(tables, 34261)
    recs, report = build_recipes(tables, {}, {}, set())
    assert 44950 in recs and 34261 not in recs[44950].recipe_items
    assert not any("44950" in line for line in report)
