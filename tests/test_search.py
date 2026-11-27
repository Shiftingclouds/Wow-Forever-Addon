import pytest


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
