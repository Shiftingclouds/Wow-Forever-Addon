from pathlib import Path

from fc_tools import whatstraining

ROOT = Path(__file__).resolve().parent.parent


def test_whatstraining_reads_the_vendored_files():
    wt = whatstraining.load()
    assert wt[2331] == {"skill": 25, "how": ["trainer"], "cost": 100}
    assert wt[2387]["skill"] == 1 and wt[2387]["how"] == []
    assert len(wt) > 2000


def test_requirements_of_a_recipe_are_read():
    wt = whatstraining.load()
    assert wt[10011]["spec"] == 9787                                # Blight: Weaponsmith
    elixir = next(r for r in wt.values() if r.get("favor") == 45)
    assert elixir["how"] == ["vendor"] and elixir["teach"]
    pair = next(r for r in wt.values() if r.get("favor") == 240)
    assert pair["rep"] == [(2586, 6), (2587, 6)]                    # one supply company for each side
    assert wt[1229504]["faction"] == "H" and wt[1263425]["faction"] == "A"     # the two Faction Banners
    assert wt[9957]["sides"] == {"source": "H"}                     # Orcish War Leggings: a Horde quest
    assert wt[6416]["sides"] == {"quest": "A", "vendor": "H"}       # Strider Stew


def test_rank_rows_carry_their_name_and_level():
    wt = whatstraining.load()
    assert (wt[3464]["rank"], wt[3464]["skill"], wt[3464]["level"], wt[3464]["cost"]) == ("Expert", 125, 20, 5000)
    assert wt[3413]["teach"] == 16072 and "level" not in wt[3413], "level 0 means none is asked for"


def test_who_teaches_a_recipe_is_read_as_creature_ids():
    taught, people = whatstraining.load_sources()
    assert taught[9961]["trainers"] == [2836]                       # Mithril Coif: Brikk Keencraft
    assert sorted(taught[10650]["trainers"]) == [7866, 7867]        # Dragonscale Breastplate
    assert people[8696]["name"] == "Henry Stern" and people[8696]["area"] == 722
    assert people[7866]["side"] == "A" and people[7866]["places"][0][0] == 1447


def test_named_containers_makers_and_quests_are_read():
    taught, _ = whatstraining.load_sources()
    assert taught[22922]["found"] == [("Knot Thimblejack's Cache", 2557)]      # Mongoose Boots
    assert taught[21940]["found"] == [("Smokywood Pastures Special Gift", None)]
    assert taught[22704]["found"] == [("Schematic: Field Repair Bot 74A", 1585)]
    assert taught[11456]["crafted_by"] == 20222                     # made by a Goblin Engineer
    assert taught[18260]["quests"][0]["name"] == "Clamlette Surprise"
    assert taught[1292957]["needs_quest"] == 96344


def test_the_version_is_kept_in_one_place():
    folder = ROOT / "vendor" / "whats-training"
    version = (folder / "VERSION").read_text(encoding="utf-8").strip()
    assert whatstraining.version() == version == "12.1.1"
    readme = (folder / "README.md").read_text(encoding="utf-8")
    assert version not in readme and "VERSION" in readme, "the readme points at the file"
    assert "RecipeSources" in readme
    build = (ROOT / "tools" / "fc_tools" / "build.py").read_text(encoding="utf-8")
    assert "12.1.1" not in build and "11.4.9" not in build
