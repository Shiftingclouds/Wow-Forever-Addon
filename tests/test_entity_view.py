import pytest


@pytest.fixture
def fc(fc):
    fc.load_core()
    fc.data("tests/fixtures/data_sources.lua")
    fc.game(BagCount=lambda i: 3, TotalCount=lambda i: 7)
    return fc


def test_item_view_and_hover(fc, state):
    v = fc.ns.EntityView.Item(12, state(zone_map=1429))
    assert (v.title, v.haveText, v.known) == ("Test Ore", "Bags 3 · Bank 4", True)
    assert [s.kind for s in v.sources.values()] == ["gather", "drop", "drop", "drop", "world"]
    assert v.sources[1].parts is not None
    h = fc.ns.EntityView.Hover(12, state(zone_map=1429))
    assert len(h.lines) == 3 and h.more == 2 and h.lines[1].startswith("Gathered from Copper Vein")
    assert (h.title, h.haveText) == ("Test Ore", "Bags 3 · Bank 4")
    assert fc.ns.EntityView.Hover(11, state()).more == 0
    assert fc.ns.EntityView.Item(999999, state()).known is False
    assert fc.ns.EntityView.Item(999999, state()).title == "Item 999999"


def test_hover_without_sources(fc, state):
    h = fc.ns.EntityView.Hover(999999, state())
    assert list(h.lines.values()) == ["No source recorded yet"] and h.more == 0


def test_item_made_by_used_in_price_and_req(fc, state):
    E = fc.ns.EntityView
    assert E.Item(15, state()).req == "Requires level 50"
    assert E.Item(12, state()).req is None
    v = E.Item(11, state())
    assert [(r.spell, r.name, r.profession, r.skillLine) for r in v.madeBy.values()] == \
        [(500, "Test Bolt", "Tailoring", 197)]
    assert len(v.usedIn) == 0
    assert E.Item(10, state()).price == "Vendor: 25c each"
    assert E.Item(12, state()).price is None


def test_item_price_from_auctionator(fc, state):
    fc.lua.execute(
        "Auctionator = { API = { v1 = { GetAuctionPriceByItemID = function() return 12345 end } } }")
    assert fc.ns.EntityView.Item(12, state()).price == "Auctionator: 1g 23s 45c each"


def test_npc_view(fc, state):
    N = fc.ns.EntityView.Npc
    v = N(1, state())
    assert (v.title, v.sub) == ("Vendor One", "Tailoring Supplies · Level 30")
    assert [(r.item, r.name) for r in v.sells.values()] == [(10, "Test Thread")]
    assert v.sells[1].price == "25c"
    assert v.places[1].name == "Elwynn Forest"
    assert (N(2, state()).trains, N(2, state()).trainsLine) == ("Tailoring", 197)
    assert N(6, state()).sub == "Level not recorded yet"
    f = N(7, state())
    assert f.sub == "Level 52-54 · Elite"
    assert [(r.item, r.name, r.text) for r in f.drops.values()] == [(15, "Test Felcloth", "13%")]
    assert N(6, state()).drops[1].text == "chance not recorded"
    assert N(5, state()).drops[1].text == "8.3%"
    assert N(4, state()).skins[1].text == "10%"
    assert N(999999, state()) is None


def _npc_with(fc, **fields):
    npc = fc.lua.table_from(fields)
    npc["name"] = "Odd"
    fc.ns.Data.npcs[50] = npc
    return fc.ns.EntityView.Npc(50, None)


def test_npc_level_edge_cases(fc):
    assert _npc_with(fc, min=20).sub == "Level 20"
    assert _npc_with(fc, max=20).sub == "Level 20"
    assert _npc_with(fc, min=30, max=20).sub == "Level 20-30"
    assert _npc_with(fc, min=20, max=20, rank=4).sub == "Level 20 · Rare"
    assert _npc_with(fc, min=20, max=22, rank=2).sub == "Level 20-22 · Rare elite"
    assert _npc_with(fc, min=20, max=22, rank=3).sub == "Level 20-22 · Boss"
    assert _npc_with(fc, sub="Hat").sub == "Hat · Level not recorded yet"


def test_zone_view_and_directions(fc, state):
    Z = fc.ns.EntityView.Zone
    v = Z(1431, state(zone=("Elwynn Forest", ""), zone_map=1429, zone_xy=(0.5, 0.5)))
    assert (v.title, v.sub, v.here) == ("Duskwood", "Eastern Kingdoms", False)
    assert v.directions == "Duskwood is south of you, about 2000 yards."
    assert [(r.item, r.n) for r in v.gather.values()] == [(12, 12)]
    assert [(r.npc, r.role) for r in v.npcs.values()] == [(3, "vendor"), (7, "drops items")]
    assert v.center.x == 0.5 and v.center.y == 0.5
    assert Z(1429, state(zone_map=1429)).directions == "You are here."
    assert Z(1429, state(zone_map=1429)).here is True
    assert Z(1429, state(zone_map=1429)).sub == "Levels 1-10 · Eastern Kingdoms"
    assert Z(1431, state(zone_map=1429)).directions == "Duskwood is on Eastern Kingdoms, the same continent as you."
    assert Z(1413, state(zone_map=1429, zone_xy=(0.5, 0.5))).directions == \
        "The Barrens is on Kalimdor. You are on Eastern Kingdoms."
    assert Z(1431, state()).directions == "No directions recorded yet."
    assert Z(1413, state()).sub == "Levels 10-25 · Kalimdor"
    assert Z(999999, state()) is None


def test_zone_npc_roles_sorted(fc, state):
    roles = lambda: [(r.npc, r.role) for r in fc.ns.EntityView.Zone(1429, state()).npcs.values()]
    # trainers first (2 also teaches Tailoring), then vendors, then creatures; by name within each
    assert roles() == [(2, "vendor"), (1, "vendor")]
    fc.ns.Data.mapNpcs[1429] = fc.lua.table_from([7, 2, 1])
    assert roles() == [(2, "vendor"), (1, "vendor"), (7, "drops items")]
    fc.ns.Data.npcSells[1] = None
    fc.ns.Data.npcTrains[1] = 197
    assert roles() == [(1, "trainer"), (2, "vendor"), (7, "drops items")]


def test_directions_same_continent_with_a_missing_rect(fc, state):
    Z, maps = fc.ns.EntityView.Zone, fc.ns.Data.maps
    here = state(zone_map=1429, zone_xy=(0.5, 0.5))
    maps[1431].rect = None
    assert Z(1431, here).directions == "Duskwood is on Eastern Kingdoms, the same continent as you."
    maps[1431].rect = fc.lua.table_from([-12000, -10000, -1000, 1000])
    maps[1429].rect = None
    assert Z(1431, here).directions == "Duskwood is on Eastern Kingdoms, the same continent as you."


def test_directions_without_a_parent(fc, state):
    Z, maps = fc.ns.EntityView.Zone, fc.ns.Data.maps
    here = state(zone_map=1429, zone_xy=(0.5, 0.5))
    maps[1431].parent = None
    assert Z(1431, here).directions == "No directions recorded yet."
    maps[1431].parent = 13
    maps[1429].parent = None
    assert Z(1431, here).directions == "No directions recorded yet."


def test_directions_to_a_map_without_a_name(fc, state):
    Z, maps = fc.ns.EntityView.Zone, fc.ns.Data.maps
    maps[1431].name = None
    v = Z(1431, state(zone_map=1429, zone_xy=(0.5, 0.5)))
    assert v.title == "Map 1431"
    assert v.directions == "Map 1431 is south of you, about 2000 yards."
    maps[1431].rect = None
    assert Z(1431, state(zone_map=1429)).directions == "Map 1431 is on Eastern Kingdoms, the same continent as you."
    maps[1413].name = None
    assert Z(1413, state(zone_map=1429)).directions == "Map 1413 is on Kalimdor. You are on Eastern Kingdoms."


def test_directions_closer_than_100_yards(fc, state):
    # the character stands at world (-9000, 0); Duskwood's centre is 30 yards away
    fc.ns.Data.maps[1431].rect = fc.lua.table_from([-9530, -8530, -500, 500])
    v = fc.ns.EntityView.Zone(1431, state(zone_map=1429, zone_xy=(0.5, 0.5)))
    assert v.directions.endswith(", about 100 yards.")


COMPASS = [
    ("north", 4000, 0, 4000), ("north-east", 4000, -4000, 5700), ("east", 0, -4000, 4000),
    ("south-east", -4000, -4000, 5700), ("south", -4000, 0, 4000), ("south-west", -4000, 4000, 5700),
    ("west", 0, 4000, 4000), ("north-west", 4000, 4000, 5700),
]


@pytest.mark.parametrize("word,dn,dw,yards", COMPASS)
def test_eight_compass_words(fc, state, word, dn, dw, yards):
    cx, cy = -9000 + dn, dw
    fc.ns.Data.maps[1431].rect = fc.lua.table_from([cx - 500, cx + 500, cy - 500, cy + 500])
    v = fc.ns.EntityView.Zone(1431, state(zone_map=1429, zone_xy=(0.5, 0.5)))
    assert v.directions == f"Duskwood is {word} of you, about {yards} yards."


def test_nothing_raises_without_data(fc, state):
    fc.ns.Data = None
    E = fc.ns.EntityView
    assert E.Npc(1, state()) is None and E.Zone(1431, state()) is None
    v = E.Item(12, state())
    assert v.known is False and v.title == "Item 12"
    assert E.Hover(12, state()).more == 0


# Final fix, Important 4: faction on item, hover, creature and zone pages ----------------------

def test_item_and_hover_skip_vendors_of_the_other_side(fc, state):
    fc.lua.execute("FCData.npcs[6].side = 'H'")              # the only vendor of item 14
    kinds = lambda v: [s.kind for s in v.sources.values()]
    assert kinds(fc.ns.EntityView.Item(14, state(faction="A"))) == []
    assert kinds(fc.ns.EntityView.Item(14, state(faction="H"))) == ["vendor"]
    assert list(fc.ns.EntityView.Hover(14, state(faction="A")).lines.values()) == ["No source recorded yet"]
    assert fc.ns.EntityView.Hover(14, state(faction="H")).lines[1].startswith("Sold by Rockjaw")


def test_one_sided_creature_sub_names_its_side(fc, state):
    fc.lua.execute("FCData.npcs[1].side = 'A'; FCData.npcs[7].side = 'H'")
    assert fc.ns.EntityView.Npc(1, state()).sub == "Tailoring Supplies · Level 30 · Alliance"
    assert fc.ns.EntityView.Npc(7, state()).sub == "Level 52-54 · Elite · Horde"
    assert fc.ns.EntityView.Npc(6, state()).sub == "Level not recorded yet"


def test_zone_lists_the_other_sides_vendors_and_trainers_last(fc, state):
    fc.lua.execute("""
        FCData.npcs[1].side = 'H'
        FCData.npcs[2].side = 'A'
        FCData.npcs[7].side = 'H'
        FCData.mapNpcs[1429] = { 1, 2, 7 }
    """)
    rows = lambda f: [(r.npc, r.note) for r in fc.ns.EntityView.Zone(1429, state(faction=f)).npcs.values()]
    # 7 only drops items: never marked or moved
    assert rows("A") == [(2, "vendor"), (7, "drops items"), (1, "vendor (Horde)")]
    assert rows("H") == [(1, "vendor"), (7, "drops items"), (2, "vendor (Alliance)")]
    assert rows(None) == [(2, "vendor"), (1, "vendor"), (7, "drops items")]   # 2 is a trainer too: trainers first


# Final fix, small 3: the continent is the top of the chain below the world map ---------------

def test_zone_continent_is_the_top_below_the_world_map_and_a_link(fc, state):
    fc.lua.execute("""
        FCData.maps[947] = { name = "Azeroth" }
        FCData.maps[13].parent = 947
        FCData.maps[20].parent = 947
        FCData.maps[30] = { name = "Duskwood Crypt", parent = 1431 }
    """)
    Z = fc.ns.EntityView.Zone
    v = Z(30, state())
    assert v.sub == "Eastern Kingdoms"                         # not its direct parent, Duskwood
    assert [(p.text, p.page, p.id) for p in v.subParts.values()] == [("Eastern Kingdoms", "zone", 13)]
    v = Z(1429, state())
    assert v.sub == "Levels 1-10 · Eastern Kingdoms"
    assert "".join(p.text for p in v.subParts.values()) == v.sub
    assert Z(30, state(zone_map=1413, zone_xy=(0.5, 0.5))).directions == \
        "Duskwood Crypt is on Eastern Kingdoms. You are on Kalimdor."
    assert Z(30, state(zone_map=1429, zone_xy=(0.5, 0.5))).directions.startswith("Duskwood Crypt is ")
    assert "Kalimdor" not in Z(30, state(zone_map=1429, zone_xy=(0.5, 0.5))).directions
    assert Z(13, state()).sub == ""                            # a continent names no continent
