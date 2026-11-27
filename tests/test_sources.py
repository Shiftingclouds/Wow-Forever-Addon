import pytest


@pytest.fixture
def fc(fc):
    fc.load_core()
    fc.data("tests/fixtures/data_sources.lua")
    return fc


def test_order_and_texts(fc):
    out = [(s.kind, s.text) for s in fc.ns.Sources.For(12, fc.lua.table(map=1429)).values()]
    assert out == [
        ("gather", "Gathered from Copper Vein in Elwynn Forest, Duskwood"),
        ("drop", "Dropped by Kobold Miner (45%)"),
        ("drop", "Dropped by Kobold Digger (8.3%)"),
        ("drop", "Dropped by Rockjaw"),
        ("world", "World drop from enemies level 23 and up"),
    ]


def test_skin_and_percent_formats(fc):
    out = [(s.kind, s.text) for s in fc.ns.Sources.For(13, fc.lua.table()).values()]
    assert out == [
        ("skin", "Skinned from Kobold Miner (10%)"),
        ("skin", "Skinned from Kobold Digger (9.5%)"),
    ]


def test_nearest_vendor_same_map(fc):
    s = fc.ns.Sources.For(10, fc.lua.table(map=1429, x=0.75, y=0.75))[1]
    assert (s.kind, s.npc, s.map) == ("vendor", 2, 1429)
    assert s.text == "Sold by Vendor Two, Elwynn Forest"
    assert s.price == 25 and s.x == 0.8


def test_nearest_without_position_takes_first_on_map(fc):
    assert fc.ns.Sources.For(10, fc.lua.table(map=1429))[1].npc == 1


def test_nearest_falls_back_to_sibling_map_then_any(fc):
    assert fc.ns.Sources.For(10, fc.lua.table(map=1431))[1].npc == 3
    assert fc.ns.Sources.For(10, fc.lua.table())[1].npc == 1
    assert fc.ns.Sources.For(10, fc.lua.table(map=9999))[1].npc == 1
    assert fc.ns.Sources.For(10, None)[1].npc == 1


def test_sibling_map_when_none_on_own_map(fc):
    # Vendor Two and One are on 1429; a zone on 1431 with only those candidates
    npcs = fc.lua.table_from([1, 2])
    npc, spot = fc.ns.Sources.Nearest(npcs, fc.lua.table(map=1431, x=0.5, y=0.5))
    assert npc == 1 and spot[1] == 1429


def test_vendor_without_spots(fc):
    s = fc.ns.Sources.For(14, fc.lua.table(map=1429, x=0.5, y=0.5))[1]
    assert s.text == "Sold by Rockjaw" and s.npc == 6 and s.map is None and s.price == 77
    assert fc.ns.Sources.Nearest(fc.lua.table_from([6]), fc.lua.table()) == (6, None)


def test_craft_source_and_unknown_item(fc):
    s = fc.ns.Sources.For(11, fc.lua.table(map=1429))[1]
    assert (s.kind, s.recipe, s.text) == ("craft", 500, "Made with Tailoring: Test Bolt")
    assert len(fc.ns.Sources.For(999999, fc.lua.table())) == 0


def test_no_data(fc):
    fc.ns.Data = None
    assert len(fc.ns.Sources.For(10, fc.lua.table(map=1429))) == 0


def test_zero_chance_reads_as_not_recorded(fc):
    # The data pack writes 0 for a chance it has no record of.
    fc.ns.Data.sources[12].drops[2].pct = 0
    fc.ns.Data.sources[13].skins[1].pct = 0
    drop = fc.ns.Sources.For(12, fc.lua.table())[3]
    skin = fc.ns.Sources.For(13, fc.lua.table())[1]
    assert (drop.text, drop.pct) == ("Dropped by Kobold Digger", None)
    assert (skin.text, skin.pct) == ("Skinned from Kobold Miner", None)
    for s, name in ((drop, "Kobold Digger"), (skin, "Kobold Miner")):
        parts = list(fc.ns.Links.Parts(s).values())
        assert "".join(p.text for p in parts) == s.text
        assert [p.text for p in parts if p.page] == [name]


def test_new_structured_fields(fc):
    S = fc.ns.Sources.For(12, fc.lua.table(map=1429))
    assert S[1].obj == 1 and list(S[1].maps.values()) == [1429, 1431]
    assert S[2].pct == 45 and S[4].pct is None and S[5].level == 23
    assert fc.ns.Sources.For(13, fc.lua.table())[2].pct == 9.5
    assert fc.ns.Sources.Percent(12.5) == "13" and fc.ns.Sources.Percent(8.25) == "8.3"


# Final fix, Important 4: vendors and trainers of the other faction ---------------------------

def test_vendors_of_the_other_side_are_skipped(fc):
    fc.lua.execute("FCData.npcs[2].side = 'H'; FCData.npcs[1].side = 'A'")
    here = fc.lua.table(map=1429, x=0.75, y=0.75)
    assert fc.ns.Sources.For(10, here, "A")[1].npc == 1          # 2 is nearer but Horde only
    assert fc.ns.Sources.For(10, here, "H")[1].npc == 2
    assert fc.ns.Sources.For(10, here)[1].npc == 2               # no faction: nothing filtered


def test_an_item_sold_only_by_the_other_side_has_no_vendor_source(fc):
    fc.lua.execute("FCData.npcs[6].side = 'H'")
    kinds = [s.kind for s in fc.ns.Sources.For(14, fc.lua.table(), "A").values()]
    assert "vendor" not in kinds
    assert [s.kind for s in fc.ns.Sources.For(14, fc.lua.table(), "H").values()] == ["vendor"]


def test_nearest_skips_the_other_side(fc):
    fc.lua.execute("FCData.npcs[1].side = 'H'; FCData.npcs[2].side = 'H'")
    ids = fc.lua.table_from([1, 2, 3])
    npc, spot = fc.ns.Sources.Nearest(ids, fc.lua.table(map=1429), "A")
    assert npc == 3 and spot[1] == 1431
    assert fc.ns.Sources.Nearest(fc.lua.table_from([1, 2]), fc.lua.table(), "A")[0] is None
    assert fc.ns.Sources.Nearest(ids, fc.lua.table(map=1429))[0] == 1
