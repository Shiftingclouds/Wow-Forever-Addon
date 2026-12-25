from pathlib import Path

import pytest

from fc_tools import recipes, wago
from fc_tools.recipes import build_ranks, build_recipes, build_trainers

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


def _row(tables, table, column, value):
    return next(r for r in tables[table] if r[column] == str(value))


def _teaches(tables, item, spell, trigger=6, copy_of=34261, **columns):
    """Add an item that casts `spell`: trigger 6 teaches it, 0 is an ordinary use."""
    known = _row(tables, "ItemSparse", "ID", copy_of)
    tables["ItemSparse"].append(dict(known, ID=str(item), Display_lang=f"Item {item}",
                                     **{k: str(v) for k, v in columns.items()}))
    effect = str(900000 + item)
    tables["ItemEffect"].append(dict(tables["ItemEffect"][0], ID=effect, SpellID=str(spell),
                                     TriggerType=str(trigger)))
    tables["ItemXItemEffect"].append(dict(tables["ItemXItemEffect"][0], ID=effect,
                                          ItemEffectID=effect, ItemID=str(item)))


def _wt(skill=100, how=("vendor",), **more):
    return {"skill": skill, "how": list(how), "cost": None, **more}


def test_the_plan_a_player_reads_sets_the_skill(tables):
    # Golden Scale Coif: the plan asks for 165, What's Training still has the Classic 190
    _teaches(tables, 6047, 2331, RequiredSkillRank=165)
    recs, _ = build_recipes(tables, {2331: _wt(190, teach=6047)}, {}, set())
    assert (recs[2331].learn, recs[2331].learn_src) == (165, "item")


def test_a_trainers_skill_stays_even_when_a_plan_exists(tables):
    _teaches(tables, 6047, 2331, RequiredSkillRank=165)
    recs, _ = build_recipes(tables, {2331: _wt(190, ("vendor", "trainer"), teach=6047)}, {}, set())
    assert recs[2331].learn == 190


def test_the_skill_comes_from_the_item_that_really_teaches_it(tables):
    # Guardian Cloak: an old unused pattern with a lower number casts the same spell
    _teaches(tables, 4295, 2331, RequiredSkillRank=125)
    _teaches(tables, 5974, 2331, RequiredSkillRank=160)
    recs, _ = build_recipes(tables, {2331: _wt(160, ("drop",), teach=5974)}, {}, set())
    assert recs[2331].learn == 160 and recs[2331].recipe_items == [5974, 4295]


def test_a_recipe_without_a_named_plan_uses_its_only_plan(tables):
    _teaches(tables, 7994, 2331, RequiredSkillRank=205)      # Orcish War Leggings
    recs, _ = build_recipes(tables, {2331: _wt(230, ("quest",))}, {}, set())
    assert recs[2331].learn == 205


def test_a_finished_enchant_is_not_the_thing_that_teaches_it(tables):
    # Enchant Boots - Speed: the scroll 289559 casts the enchant when used, the formula teaches it
    _teaches(tables, 289559, 7418, trigger=0, RequiredSkillRank=0)
    _teaches(tables, 289560, 7418, trigger=6, RequiredSkillRank=280)
    recs, _ = build_recipes(tables, {7418: _wt(280, teach=289560)}, {}, set())
    assert recs[7418].recipe_items == [289560]


def test_an_item_that_teaches_through_another_spell_is_kept_whatever_its_trigger(tables):
    tables["SpellEffect"].append(dict(tables["SpellEffect"][0], ID="999", SpellID="555",
                                      Effect="36", EffectTriggerSpell="2331"))
    _teaches(tables, 777, 555, trigger=0, RequiredSkillRank=90)
    recs, _ = build_recipes(tables, {2331: _wt(90)}, {}, set())
    assert recs[2331].recipe_items == [777]


def test_a_specialisation_comes_from_the_plan_and_then_from_whats_training(tables):
    _teaches(tables, 12698, 2331, RequiredAbility=9788)      # Dawnbringer Shoulders
    recs, _ = build_recipes(tables, {2331: _wt(290), 2329: _wt(225, ("trainer",), spec=9787)}, {}, set())
    assert recs[2331].spec == 9788 and recs[2329].spec == 9787 and recs[2963].spec is None


def test_reputation_is_kept_on_one_scale(tables):
    # Satchel of Cenarius: the item says 6 and What's Training 7, and both mean Revered
    _teaches(tables, 22312, 2331, MinFactionID=609, MinReputation=6)
    recs, _ = build_recipes(tables, {2331: _wt(rep=[(609, 7)]), 2329: _wt(rep=[(2586, 5), (2587, 5)])},
                            {}, set())
    assert recs[2331].rep == [(609, 7)]
    assert recs[2329].rep == [(2586, 5), (2587, 5)]
    recs, _ = build_recipes(tables, {}, {}, set())
    assert recs[2331].rep == [(609, 7)], "the item alone is enough"
    assert recs[2963].rep == []


def test_a_second_faction_that_will_do_as_well_is_kept(tables):
    """Enchant Cloak - Greater Fire Resistance: Friendly with the Cenarion Circle or Honored with
    the Thorium Brotherhood, each with a formula of its own."""
    _teaches(tables, 20732, 2331, MinFactionID=609, MinReputation=4)
    _teaches(tables, 229008, 2331, MinFactionID=59, MinReputation=5)
    rep = lambda pairs: build_recipes(tables, {2331: _wt(teach=20732, rep=pairs)}, {}, set())[0][2331].rep
    assert rep([(609, 5), (59, 6)]) == [(609, 5), (59, 6)]
    assert rep([(59, 6), (609, 5)]) == [(609, 5), (59, 6)], "the item's own faction first"
    assert rep([(609, 6), (59, 6)]) == [(609, 5)], "a list that contradicts the item is not trusted"
    assert rep([]) == [(609, 5)]


def test_favor_and_a_recipe_of_one_side(tables):
    _teaches(tables, 7994, 2387, Bonding=1)
    _teaches(tables, 7995, 2963, Bonding=2)
    recs, _ = build_recipes(tables, {
        2331: _wt(favor=45), 2329: _wt(faction="A"),
        2387: _wt(230, ("quest",), sides={"source": "H"}),
        2963: _wt(80, ("quest", "vendor"), sides={"quest": "A", "vendor": "H"})}, {}, set())
    assert recs[2331].favor == 45 and recs[2331].side is None
    assert recs[2329].side == "A"
    assert recs[2387].side == "H", "a bound plan from Horde quests only cannot reach the Alliance"
    assert recs[2963].side is None and recs[2963].from_side == {"quest": "A", "vendor": "H"}


def test_a_recipe_that_gives_no_skill_is_kept_and_marked(tables):
    row = _row(tables, "SkillLineAbility", "Spell", 2331)
    row["TrivialSkillLineRankLow"] = row["TrivialSkillLineRankHigh"] = "0"      # Winter Boots
    _row(tables, "SkillLineAbility", "Spell", 2329)["NumSkillUps"] = "0"        # Centaur Hoofwarmers
    recs, report = build_recipes(tables, {2331: _wt(285)}, {}, set())
    assert recs[2331].no_skill and recs[2331].learn == 285 and recs[2331].grey == 0
    assert recs[2329].no_skill and recs[2329].grey > 0
    assert not recs[2963].no_skill
    assert not any("above grey" in line for line in report)


def test_a_recipe_without_colours_and_without_a_product_stays_out(tables):
    row = _row(tables, "SkillLineAbility", "Spell", 7418)
    row["TrivialSkillLineRankHigh"] = "0"
    recs, _ = build_recipes(tables, {}, {}, set())
    assert 7418 not in recs


def test_a_recipe_missing_from_whats_training_is_marked_unlisted(tables):
    recs, _ = build_recipes(tables, WT, {}, set())
    assert recs[2329].unlisted and not recs[2331].unlisted
    assert not recs[2963].unlisted, "learned with the profession"


def test_clear_leftovers_are_dropped(tables, monkeypatch):
    monkeypatch.setitem(recipes.LEFTOVERS, 2331, "a leftover")
    recs, report = build_recipes(tables, WT, {}, set())
    assert 2331 not in recs and "leftover: 2331 Minor Mana Potion (a leftover)" in report


def test_the_number_made_can_vary(tables):
    effect = _row(tables, "SpellEffect", "SpellID", 2331)
    for base, variance, low, high in ((2, 1, 1, 3), (3, 0.66666668653, 2, 4), (3, 1.33333337307, 1, 5)):
        effect["EffectBasePointsF"], effect["Variance"] = str(base), str(variance)
        r = build_recipes(tables, WT, {}, set())[0][2331]
        assert (r.makes_count, r.low, r.high) == (base, low, high)
    effect["Variance"] = "1"            # 1.5 to 4.5: the whole numbers are not clear
    r = build_recipes(tables, WT, {}, set())[0][2331]
    assert (r.makes_count, r.low, r.high) == (3, None, None)


def test_the_place_and_the_wait_are_read_from_the_game_tables(tables):
    tables["SpellFocusObject"] += [{"ID": "1", "Name_lang": "Anvil"}, {"ID": "9", "Name_lang": "Black Forge"}]
    tables["SpellCastingRequirements"] += [{"SpellID": "2331", "RequiresSpellFocus": "9"},
                                           {"SpellID": "2329", "RequiresSpellFocus": "1"},
                                           {"SpellID": "2963", "RequiresSpellFocus": "0"}]
    tables["SpellCooldowns"] += [
        {"SpellID": "2331", "RecoveryTime": "0", "CategoryRecoveryTime": "169200000"},
        {"SpellID": "2329", "RecoveryTime": "600000", "CategoryRecoveryTime": "0"}]
    recs, _ = build_recipes(tables, WT, {}, set())
    assert recs[2331].place == "Black Forge" and recs[2329].place is None and recs[2963].place is None
    assert recs[2331].cooldown == 47 * 3600 and recs[2329].cooldown is None


def test_only_the_trainers_of_this_recipe_are_kept(tables):
    taught = {2331: {"trainers": [2836, 16583]}, 2329: {"trainers": [1]},
              2387: {"found": [("Knot Thimblejack's Cache", 2557)]},
              2963: {"found": [(f"Chest {i}", None) for i in range(4)]}}
    recs, _ = build_recipes(tables, {2331: _wt(how=("trainer",)), 2329: _wt()}, {}, set(), taught)
    assert recs[2331].trainers == [2836, 16583] and recs[2329].trainers == []
    assert recs[2387].found == ["Knot Thimblejack's Cache"] and recs[2387].found_area == 2557
    assert recs[2963].found == [], "a list of ordinary chests says nothing"
    recs, _ = build_recipes(tables, {}, {}, set(), {2331: {"found": [("Schematic: Field Repair Bot 74A", 1585)]}})
    assert recs[2331].found == [] and recs[2331].found_area == 1585, "the object is the recipe itself"


RANKS = {3101: _wt(50, ("trainer",), rank="Journeyman", level=10),
         3464: _wt(125, ("vendor",), rank="Expert", teach=16072),
         11611: _wt(225, ("quest",), rank="Artisan", level=35)}
RANKS[3101]["cost"] = 500
RANK_SOURCES = {3101: {"trainers": [1215, 4611, 5500]}, 3464: {"vendors": [3955]},
                11611: {"quests": [{"name": "Clamlette Surprise", "givers": [8125]}]}}


def _rank_tables():
    return {"SkillLineAbility": [{"Spell": str(s), "SkillLine": "171"} for s in RANKS],
            "SpellEffect": [{"SpellID": str(s), "Effect": "118", "EffectBasePointsF": b}
                            for s, b in ((3101, "2"), (3464, "3"), (11611, "4"))]}


def test_rank_steps_say_from_when_to_where_and_who():
    ranks = build_ranks(_rank_tables(), RANKS, RANK_SOURCES, {1215: 171, 5500: 182})
    assert ranks[171] == [
        {"name": "Apprentice", "from": 1, "cap": 75, "how": "trainer"},
        {"name": "Journeyman", "from": 50, "cap": 150, "how": "trainer", "level": 10, "cost": 500,
         "trainers": [1215, 4611]},
        {"name": "Expert", "from": 125, "cap": 225, "how": "book", "item": 16072, "vendors": [3955]},
        {"name": "Artisan", "from": 225, "cap": 300, "how": "quest", "level": 35,
         "quest": "Clamlette Surprise"}]


def test_specialists_are_kept_apart_from_ordinary_trainers():
    wt = {**RANKS, 10650: _wt(255, ("trainer",), spec=10656)}
    taught = {**RANK_SOURCES, 10650: {"trainers": [7866, 7867]}}
    lines = {**{s: 171 for s in RANKS}, 10650: 165}
    ordinary, special, train_of = build_trainers(
        {7866: 165, 1215: 171, 5: 999, 5500: 182}, lines, wt, taught,
        {"label": "a note", "171": [28694], "someRecipes": {"197": [4578]}})
    assert ordinary == {171: [1215, 4611, 28694], 182: [5500]}, \
        "a rank teacher and the hand list are added, but nobody listed under another profession"
    assert special == {10656: [7866, 7867]}
    assert train_of == {7866: 165, 7867: 165, 1215: 171, 4611: 171, 28694: 171, 5500: 182,
                        4578: 197}, "who teaches a few recipes only is a trainer on their own page"


def test_two_supply_companies_become_one_entry_for_each_side():
    from fc_tools.build import _rep_record
    db = {"rfaci": {2586: ["a", 469], 2587: ["h", 67], 609: ["b"]}}
    assert _rep_record([(2586, 6), (2587, 6)], db) == {
        "faction": 2586, "level": 6, "side": "A", "alt": {"faction": 2587, "level": 6, "side": "H"}}
    assert _rep_record([(609, 7)], db) == {"faction": 609, "level": 7}
    assert _rep_record([], db) is None


def _transmute(how=("vendor", "trainer"), trainers=(3137, 4254), line=171):
    return recipes.Recipe(spell=11479, name="Transmute: Iron to Gold", skill_line=line, yellow=1, grey=2,
                          how=list(how), train_cost=2500, trainers=list(trainers))


def test_a_miner_does_not_teach_alchemy():
    """What's Training lists two mining trainers for two transmutes. The Horde read "no trainer for
    your side", the Alliance was sent to one of them."""
    from fc_tools.build import drop_other_trades
    db = {"npc": {3137: ["Matt Johnson", "Mining Trainer"], 4254: ["Geofram Bouldertoe", "Mining Trainer"],
                  1: ["Ainethil", "Artisan Alchemist"], 2: ["Zamja", None], 3: ["Alwarn", "Physician"], 4: None}}
    r = _transmute()
    drop_other_trades({11479: r}, db)
    assert (r.trainers, r.how, r.train_cost) == ([], ["vendor"], None) and not r.unlisted
    r = _transmute(trainers=(3137, 1, 2, 3, 4, 5))
    drop_other_trades({11479: r}, db)
    assert r.trainers == [1, 2, 3, 4, 5], "a title that names no profession says nothing"
    assert r.how == ["vendor", "trainer"] and r.train_cost == 2500
    r = _transmute(how=("trainer",))
    drop_other_trades({11479: r}, db)
    assert r.how is None and r.unlisted, "no way to learn it is known"
    r = _transmute(line=186)
    drop_other_trades({11479: r}, db)
    assert r.trainers == [3137, 4254]
    r = _transmute(how=("trainer",), trainers=())
    drop_other_trades({11479: r}, db)
    assert r.how == ["trainer"], "none was listed: nothing was dropped"


def test_a_teacher_inside_a_dungeon_gets_a_record_that_names_it():
    from fc_tools.build import _add_teachers, _place_name
    dungeons = {"rfd": {"name": "Razorfen Downs", "area": 722},
                "dme": {"name": "Dire Maul: East", "area": 2557},
                "dmw": {"name": "Dire Maul: West", "area": 2557}}
    npcs = {1: {"name": "Outdoors", "spots": [[1429, 0.5, 0.5]]}}
    people = {8696: {"name": "Henry Stern", "side": None, "places": [], "area": 722},
              1: {"name": "Outdoors", "side": None, "places": [], "area": 722}}
    r = recipes.Recipe(spell=13028, name="Goldthorn Tea", skill_line=185, yellow=1, grey=2,
                       trainers=[8696, 1])
    _add_teachers(npcs, {13028: r}, people, dungeons, {"npc": {8696: ["Henry Stern", None, 36, 36]}})
    assert npcs[8696] == {"name": "Henry Stern", "min": 36, "max": 36, "dungeon": "rfd"}
    assert "dungeon" not in npcs[1]
    maps = {1430: {"name": "Deadwind Pass", "area": 41}, 1431: {"name": "Duskwood"}}
    place = lambda area: _place_name(area, dungeons, maps)
    assert (place(2557), place(722), place(41)) == ("Dire Maul", "Razorfen Downs", "Deadwind Pass")
    assert place(None) is None and place(1) is None
