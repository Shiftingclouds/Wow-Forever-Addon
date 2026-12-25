import time
from pathlib import Path

import pytest

PACK = Path(__file__).resolve().parent.parent / "ForeverCompendium_Data"


@pytest.fixture
def fc(fc):
    fc.load_core()
    fc.data()
    fc.game(Build=lambda: "1.60.1.71139")
    return fc


def test_search(fc):
    S = fc.ns.Search
    names = [x.name for x in S.Find("linen").values()]
    assert names[0].lower().startswith("linen") and "Bolt of Linen Cloth" in names
    assert len(S.Find("l")) == 0
    assert S.Find("TAILOR")[1].kind == "profession"


def test_search_orders_prefix_first_then_alphabetical(fc):
    names = [x.name for x in fc.ns.Search.Find("linen").values()]
    starts = [n for n in names if n.lower().startswith("linen")]
    assert names[:len(starts)] == starts == sorted(starts, key=str.lower)


def test_search_limit(fc):
    assert len(fc.ns.Search.Find("linen", 2)) == 2


@pytest.fixture
def wide(fc):
    fc.data("tests/fixtures/data_sources.lua")
    return fc


def test_search_finds_creatures_and_zones(wide):
    r = wide.ns.Search.Find("fel")
    assert [(x.name, x.id) for x in r.values() if x.kind == "npc"] == [("Fel Interloper", 7)]
    z = wide.ns.Search.Find("dusk")
    assert [(x.kind, x.id, x.name) for x in z.values()] == [("zone", 1431, "Duskwood")]


def test_search_zone_needs_a_parent(wide):
    assert len(wide.ns.Search.Find("kalimdor")) == 0
    assert len(wide.ns.Search.Find("barrens")) == 1


def test_search_builds_its_index_once_per_data_table(wide):
    S = wide.ns.Search
    S.Find("fel")
    n = S._builds
    S.Find("dusk")
    S.Find("kobold")
    assert S._builds == n
    wide.ns.Data = wide.lua.table_from({})
    S.Find("fel")
    assert S._builds == n + 1


# What a player types is not what the game writes ----------------------------------------------------

SMALL = """
FCData = {
    items = {
        [1] = { name = "Iron Ore" }, [2] = { name = "Orendil's Cure" }, [3] = { name = "A Sycamore Branch" },
        [4] = { name = "Ore Sample" }, [5] = { name = "Bolt of Linen Cloth" }, [6] = { name = "Linen Cloth" },
        [7] = { name = "Zul'Farrak Map" }, [8] = { name = "Copper Ore" }, [9] = { name = "Broken Ore Cart" },
        [10] = { name = "Dark Iron Ore" }, [11] = { name = "Dark Iron Ore" }, [12] = { name = "Dark Iron Ore" },
        [13] = { name = "Twin Axe" }, [14] = { name = "Twin Axe" },
        [15] = { name = "Monster - Ore Cart", hidden = true },
        [16] = { name = "Cloth and Linen" },
    },
    usedIn = { [1] = { 100 }, [8] = { 100 }, [11] = { 100 } },
    byProduct = { [14] = { 101 } },
    sources = { [12] = { vendors = { 5 } } },
    recipes = { [101] = { name = "Forge an Axe" } },
    dungeons = { deadmines = { name = "Deadmines" }, dme = { name = "Dire Maul: East" } },
    npcs = { [5] = { name = "Edwin VanCleef" } },
}
"""


@pytest.fixture
def small(fc):
    fc.lua.execute(SMALL)
    fc.ns.Data = fc.lua.globals().FCData
    fc.names = lambda text, *more: [x.name for x in fc.ns.Search.Find(text, *more).values()]
    return fc


def test_a_material_comes_before_names_that_only_begin_with_the_letters(small):
    assert small.names("ore") == [
        "Ore Sample",                                                # begins with the word
        "Copper Ore", "Dark Iron Ore", "Iron Ore",                   # materials of some recipe
        "Orendil's Cure",                                            # begins with the letters
        "Broken Ore Cart", "Dark Iron Ore", "Dark Iron Ore",         # the word in any other name
        "A Sycamore Branch",                                         # letters inside a word
    ]


@pytest.mark.parametrize("typed,found", [
    ("zulfarrak", "Zul'Farrak Map"), ("zul'farrak", "Zul'Farrak Map"), ("ZUL FARRAK", "Zul'Farrak Map"),
    ("dire maul east", "Dire Maul: East"), ("dire maul: east", "Dire Maul: East"),
    ("the deadmines", "Deadmines"), ("van cleef", "Edwin VanCleef"),
    ("bolt linen", "Bolt of Linen Cloth"), ("linen  cloth", "Linen Cloth"), (" linen cloth ", "Linen Cloth"),
])
def test_marks_and_words_left_out_do_not_matter(small, typed, found):
    assert found in small.names(typed)


def test_words_found_apart_come_after_words_found_together(small):
    assert small.names("linen cloth") == ["Linen Cloth", "Bolt of Linen Cloth", "Cloth and Linen"]


def test_every_word_must_be_there(small):
    assert small.names("linen axe") == []


def test_of_equal_names_the_one_with_something_recorded_comes_first(small):
    ids = lambda text: [x.id for x in small.ns.Search.Find(text).values()]
    assert ids("dark iron ore") == [11, 12, 10], "the material, the one a vendor sells, the empty one"
    assert ids("twin axe") == [14, 13], "a recipe that makes it counts too"


def test_items_marked_hidden_are_not_found(small):
    assert not any("Monster" in n for n in small.names("ore"))
    assert small.names("monster") == []


@pytest.mark.parametrize("typed", ["e", "e.", " e ", "?", "?!", "", "  "])
def test_one_letter_is_not_enough_whatever_marks_stand_beside_it(small, typed):
    assert not small.ns.Search.Enough(typed)
    assert small.names(typed) == []


def test_two_letters_are_enough(small):
    assert small.ns.Search.Enough("or") and small.ns.Search.Enough("o r")
    assert not small.ns.Search.Enough(None)


def test_the_first_results_are_the_same_however_many_are_asked_for(fc):
    """A search that matches thousands of names does not sort them all."""
    fc.lua.execute("""
        FCData = { items = {} }
        for i = 1, 3000 do FCData.items[i] = { name = ("Thing %04d"):format((i * 7919) % 3000) } end""")
    fc.ns.Data = fc.lua.globals().FCData
    everything = [x.name for x in fc.ns.Search.Find("ing", 5000).values()]
    assert everything == ["Thing %04d" % i for i in range(3000)]
    for limit in (1, 7, 101):
        assert [x.name for x in fc.ns.Search.Find("ing", limit).values()] == everything[:limit]


# On the real data pack ---------------------------------------------------------------------------------

@pytest.fixture
def real(fc):
    toc = PACK / "ForeverCompendium_Data.toc"
    if not toc.exists():
        pytest.skip("ForeverCompendium_Data has not been built")
    for line in toc.read_text(encoding="utf-8").splitlines():
        if line.strip().endswith(".lua"):
            fc._run(PACK / line.strip(), ("ForeverCompendium_Data", fc.lua.table()))
    fc.ns.Data = fc.lua.globals().FCData
    # what the results page shows: at most 100 lines
    fc.names = lambda text, kind=None: [x.name for x in fc.ns.Search.Find(text, 100, kind).values()]
    return fc


def test_real_materials_are_listed_under_their_own_word(real):
    for word, material in [("cloth", "Linen Cloth"), ("cloth", "Wool Cloth"), ("leather", "Light Leather"),
                           ("ore", "Iron Ore"), ("bar", "Copper Bar"), ("bar", "Iron Bar"),
                           ("stone", "Rough Stone"), ("potion", "Minor Healing Potion")]:
        for kind in (None, "item"):
            assert material in real.names(word, kind), (word, material, kind)
    assert real.names("ore")[0] == "Copper Ore"


def test_real_places_and_people_are_found_the_way_players_write_them(real):
    for typed, name in [("dire maul east", "Dire Maul: East"), ("zulfarrak", "Zul'Farrak"),
                        ("scarlet monastery library", "Scarlet Monastery: Library"),
                        ("ungoro crater", "Un'Goro Crater"), ("the deadmines", "Deadmines"),
                        ("van cleef", "Edwin VanCleef"), ("bolt linen", "Bolt of Linen Cloth")]:
        assert name in real.names(typed), typed


def test_real_equal_names_start_with_the_one_that_has_facts(real):
    d = real.ns.Data
    for name in ("Dark Iron Ore", "Heavy Mithril Axe", "Thorium Leggings", "Onyxia Scale Cloak",
                 "Red Mageweave Vest", "Recipe: Thistle Tea"):
        hits = [x for x in real.ns.Search.Find(name, 100, "item").values() if x.name == name]
        first = hits[0].id
        assert d.sources[first] or d.usedIn[first] or d.byProduct[first], name


def test_real_placeholder_items_are_left_out_and_real_ones_stay(real):
    marks = ("[PH]", "Monster - ", "Deprecated ", "DEPRECATED", "TEST", "UNUSED", "Unused ", "(Test)", "(test)", "QAE")
    for typed in ("cloth", "fishing pole", "mace", "staff", "elwynn", "test", "monster", "old"):
        bad = [n for n in real.names(typed) if any(m in n for m in marks)]
        assert bad == [], typed
    for name in ("Old Blunderbuss", "Old Greatsword", "Gloves of Old", "Husk of the Old God", "Monster Omelet",
                 "High Test Eternium Fishing Line", "Gnomish Weather Machine", "Draught of Tongues"):
        assert name in real.names(name), name


def test_a_search_on_the_real_pack_does_not_hold_up_typing(real):
    """The owner's limit is about 25 ms a search. The test allows a slow computer some room."""
    real.ns.Search.Prepare()
    built = real.ns.Search._builds
    for typed in ("er", "an", "of", "s o", "a b", "e.", "bolt linen", "er e", "a e i", "linen", "monster"):
        best = 1.0
        for _ in range(5):
            started = time.perf_counter()
            real.ns.Search.Find(typed, 101)
            best = min(best, time.perf_counter() - started)
        assert best < 0.05, (typed, best)
    assert real.ns.Search._builds == built, "the list of names is built once"
