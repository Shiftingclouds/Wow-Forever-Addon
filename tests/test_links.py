import pytest


@pytest.fixture
def fc(fc):
    fc.load_core()
    fc.data("tests/fixtures/data_sources.lua")
    return fc


def test_parts_join_back_to_the_text_for_every_kind(fc):
    for item in (10, 11, 12, 13, 14, 15):
        for s in fc.ns.Sources.For(item, fc.lua.table(map=1429, x=0.75, y=0.75)).values():
            parts = list(fc.ns.Links.Parts(s).values())
            assert "".join(p.text for p in parts) == s.text


def test_parts_link_targets(fc):
    linked = lambda s: [(p.text, p.page, p.id) for p in fc.ns.Links.Parts(s).values() if p.page]
    assert linked(fc.ns.Sources.For(10, fc.lua.table(map=1429, x=0.75, y=0.75))[1]) == \
        [("Vendor Two", "npc", 2), ("Elwynn Forest", "zone", 1429)]
    assert linked(fc.ns.Sources.For(12, fc.lua.table(map=1429))[1]) == \
        [("Elwynn Forest", "zone", 1429), ("Duskwood", "zone", 1431)]
    assert linked(fc.ns.Sources.For(11, fc.lua.table())[1]) == [("Test Bolt", "recipe", 500)]
    assert linked(fc.ns.Sources.For(15, fc.lua.table())[1]) == [("Fel Interloper", "npc", 7)]
    assert linked(fc.ns.Sources.For(13, fc.lua.table())[1]) == [("Kobold Miner", "npc", 4)]
    assert linked(fc.ns.Sources.For(12, fc.lua.table())[2]) == [("Kobold Miner", "npc", 4)]
    assert linked(fc.ns.Sources.For(12, fc.lua.table())[5]) == []


def test_parts_of_a_vendor_without_a_map(fc):
    s = fc.ns.Sources.For(14, fc.lua.table())[1]
    parts = [(p.text, p.page, p.id) for p in fc.ns.Links.Parts(s).values()]
    assert parts == [("Sold by ", None, None), ("Rockjaw", "npc", 6)]


def test_parts_of_a_source_that_does_not_match_still_join(fc):
    s = fc.lua.table_from({"kind": "drop", "npc": 4, "text": "Something else entirely"})
    parts = list(fc.ns.Links.Parts(s).values())
    assert "".join(p.text for p in parts) == "Something else entirely"


def test_links_to(fc):
    T = fc.ns.Links.To
    assert (T("npc", 7).text, T("zone", 1431).text, T("item", 12).text, T("recipe", 500).text,
            T("profession", 197).text) == ("Fel Interloper", "Duskwood", "Test Ore", "Test Bolt", "Tailoring")
    assert T("npc", 7).page == "npc" and T("npc", 7).id == 7
    assert T("npc", 999999).text == "not recorded yet" and T("npc", 999999).page is None
    assert T("bogus", 1).page is None


def test_nothing_raises_without_data(fc):
    fc.ns.Data = None
    assert fc.ns.Links.To("npc", 1).text == "not recorded yet"
    s = fc.lua.table_from({"kind": "vendor", "npc": 1, "text": "Sold by X"})
    assert "".join(p.text for p in fc.ns.Links.Parts(s).values()) == "Sold by X"
