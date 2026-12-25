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


# Repair: honest sellers, counted drops, and materials nobody sells ----------------------------

def texts(fc, item, zone=None, faction=None):
    return [s.text for s in fc.ns.Sources.For(item, zone or fc.lua.table(), faction).values()]


def test_a_tiny_chance_does_not_read_as_never(fc):
    assert fc.ns.Sources.Percent(0.02) == "under 0.1" and fc.ns.Sources.Percent(0.06) == "0.1"
    fc.ns.Data.sources[15].drops[1].pct = 0.02
    assert texts(fc, 15) == ["Dropped by Fel Interloper (under 0.1%)"]


def test_drops_say_how_many_loots_stand_behind_the_chance(fc):
    fc.lua.execute("""
        FCData.sources[15].drops = { { npc = 7, pct = 10.4, n = 54, of = 519 }, { npc = 4, pct = 100, n = 1, of = 1 },
          { npc = 5, pct = 45 } }""")
    assert texts(fc, 15) == ["Dropped by Fel Interloper (10%, 54 of 519 loots)", "Dropped by Kobold Miner (1 of 1 loot)",
                             "Dropped by Kobold Digger (45%)"]


def test_event_creatures_say_when_they_are_there(fc):
    fc.lua.execute("FCData.npcs[7].event = 'the Elemental Invasion'")
    assert texts(fc, 15) == ["Dropped by Fel Interloper (13%, only during the Elemental Invasion)"]


def test_creatures_of_your_own_side_are_not_for_killing(fc):
    fc.lua.execute("FCData.npcs[4].side = 'A'")
    assert "Dropped by Kobold Miner (45%)" not in texts(fc, 12, faction="A")
    assert "Dropped by Kobold Miner (45%)" in texts(fc, 12, faction="H")


def test_the_faire_comes_last_and_only_without_an_everyday_seller(fc):
    fc.lua.execute("""
        FCData.npcs[8] = { name = "Lhara", spots = { { 1429, 0.4, 0.7 } } }
        FCData.sources[13].special = { { npc = 8, why = "Darkmoon Faire only", occasional = true, price = 200 } }""")
    out = texts(fc, 13)
    assert out[0] == "Skinned from Kobold Miner (10%)"
    assert out[-1] == "Sold by Lhara, Elwynn Forest (Darkmoon Faire only, 2s each)"
    parts = fc.ns.Links.Parts(fc.ns.Sources.For(13, fc.lua.table())[3])
    assert [p.text for p in parts.values() if p.page] == ["Lhara", "Elwynn Forest"]
    fc.lua.execute("FCData.sources[13].vendors = { { npc = 1 } }; FCData.sources[13].vendorPrice = 25")
    out = texts(fc, 13)
    assert out[0] == "Sold by Vendor One, Elwynn Forest" and not any("Lhara" in t for t in out)


def test_a_seller_for_another_currency_comes_first_with_its_price(fc):
    fc.lua.execute("""
        FCData.sources[15].currency, FCData.sources[15].favor = "Merchant's Favor", 45
        FCData.sources[15].special = { { npc = 1, why = "for 45 Merchant's Favor" } }""")
    first = fc.ns.Sources.For(15, fc.lua.table())[1]
    assert first.text == "Sold by Vendor One, Elwynn Forest (for 45 Merchant's Favor)"
    assert first.kind == "vendor" and first.price is None


def test_skinning_comes_before_a_recipe_and_transmutes_after_drops(fc):
    fc.lua.execute("""
        FCData.recipes[501] = { name = "Test Hide", skillLine = 197, makes = 13, mats = {} }
        FCData.recipes[502] = { name = "Transmute: Earth to Felcloth", skillLine = 197, makes = 15, mats = {} }
        FCData.byProduct[13], FCData.byProduct[15] = { 501 }, { 502 }
        FCData.byProduct[11] = { 500 }
        FCData.sources[11] = { drops = { { npc = 4, pct = 3 } } }""")
    kinds = lambda i: [s.kind for s in fc.ns.Sources.For(i, fc.lua.table()).values()]
    assert kinds(13) == ["skin", "skin", "craft"]
    assert kinds(15) == ["drop", "craft"]
    assert kinds(11) == ["craft", "drop"], "a component keeps its recipe first"


def test_sold_only_to_the_other_side_says_so(fc):
    fc.lua.execute("FCData.npcs[6].side = 'H'")
    assert texts(fc, 14, faction="A") == ["Sold only by Horde vendors"]
    fc.lua.execute("FCData.sources[14].drops = { { npc = 4, pct = 3 } }")
    assert texts(fc, 14, faction="A") == ["Dropped by Kobold Miner (3.0%)"]


def test_fish_name_their_waters(fc):
    fc.lua.execute("""
        FCData.sources[16] = { fished = true }
        FCData.sources[17] = { fished = true }
        FCData.farms = { [16] = { { kind = "fish", map = 1431, n = 2 }, { kind = "fish", map = 1429, n = 9 },
          { kind = "fish", map = 1429, n = 1 } }, [18] = { { kind = "fish", map = 1429, n = 1 } } }""")
    assert texts(fc, 16) == ["Fished in Elwynn Forest, Duskwood"]
    parts = fc.ns.Links.Parts(fc.ns.Sources.For(16, fc.lua.table())[1])
    assert [p.id for p in parts.values() if p.page] == [1429, 1431]
    assert texts(fc, 17) == ["Caught by fishing"]
    assert texts(fc, 18) == ["Fished in Elwynn Forest"], "an older pack without the fished mark"


def test_dusts_quests_containers_and_nameless_creatures(fc):
    fc.lua.execute("""
        FCData.sources[20] = { disenchant = { quality = 2, low = 46, high = 55 } }
        FCData.sources[21] = { disenchant = { quality = 4, low = 56 } }
        FCData.sources[22] = { quests = { "The Perfect Stout" }, questSide = "A",
          inside = { "Battered Chest", "Solid Chest" } }
        FCData.sources[23] = { nameless = true }
        FCData.sources[24] = { drops = { { npc = 4, pct = 3 } }, note = "Also from elsewhere." }""")
    assert texts(fc, 20) == ["From disenchanting uncommon items, item level 46-55"]
    assert texts(fc, 21) == ["From disenchanting epic items, item level 56+"]
    assert texts(fc, 22, faction="A") == ["Quest reward: The Perfect Stout", "Found in: Battered Chest, Solid Chest"]
    assert texts(fc, 22, faction="H")[0] == "Quest reward: The Perfect Stout (Alliance only)"
    assert texts(fc, 23) == ["Dropped by a creature whose name is not recorded"]
    assert texts(fc, 24) == ["Dropped by Kobold Miner (3.0%)", "Also from elsewhere."]


def test_nearest_is_nearest_in_yards_on_a_wide_map(fc):
    # 3000 yards wide, 1000 high: 0.2 across is 600 yards, 0.3 down is 300
    fc.lua.execute("""
        FCData.maps[1429].rect = { 0, 1000, 0, 3000 }
        FCData.npcs[1].spots = { { 1429, 0.7, 0.5 } }
        FCData.npcs[2].spots = { { 1429, 0.5, 0.8 } }""")
    here = fc.lua.table(map=1429, x=0.5, y=0.5)
    assert fc.ns.Sources.Nearest(fc.lua.table_from([1, 2]), here)[0] == 2
    fc.lua.execute("FCData.maps[1429].rect = nil")
    assert fc.ns.Sources.Nearest(fc.lua.table_from([1, 2]), here)[0] == 1


def test_an_essence_from_a_pool_still_names_its_creatures_first(fc):
    fc.lua.execute("FCData.farms = { [15] = { { kind = 'fish', map = 1429, n = 1 } } }")
    assert texts(fc, 15) == ["Dropped by Fel Interloper (13%)", "Fished in Elwynn Forest"]


def test_a_thing_that_lies_in_the_world_names_its_zones(fc):
    fc.lua.execute("FCData.sources[12] = { ground = { 1429, 1431 } }")
    assert texts(fc, 12) == ["Picked up from the ground in Elwynn Forest, Duskwood"]
    fc.lua.execute("FCData.sources[12] = { ground = {} }")
    assert texts(fc, 12) == ["Picked up from the ground"]


# Which source comes first (2026-12-21) ----------------------------------------------------------
# 1429 Elwynn Forest and 1436 Westfall are home zones of the Alliance, 1420 Tirisfal Glades of the Horde.

PLACES = """
FCData.maps[1420] = { name = "Tirisfal Glades", parent = 13, rect = { 0, 2000, -1000, 1000 } }
FCData.maps[1436] = { name = "Westfall", parent = 13, rect = { -12000, -10000, 1000, 3000 } }
FCData.npcs[21] = { name = "Hungering Dead", spots = { { 1420, 0.5, 0.5 } } }
FCData.npcs[22] = { name = "Riverpaw Scout", spots = { { 1436, 0.5, 0.5 } } }
FCData.npcs[23] = { name = "Defias Bandit", spots = { { 1429, 0.5, 0.5 } } }
FCData.npcs[24] = { name = "Core Hound", closed = "Molten Core" }
FCData.npcs[25] = { name = "Grey Wolf", spots = { { 1431, 0.5, 0.5 } } }
"""


@pytest.fixture
def placed(fc):
    fc.lua.execute(PLACES)
    fc.elwynn = fc.lua.table(map=1429, x=0.5, y=0.5)
    fc.duskwood = fc.lua.table(map=1431, x=0.5, y=0.5)
    return fc


def names(fc, item, zone, faction):
    """The creatures of the item's drop and skin lines, in order."""
    return [fc.ns.Data.npcs[s.npc].name for s in fc.ns.Sources.For(item, zone, faction).values() if s.npc]


def test_a_vein_that_seldom_gives_a_gem_says_so(fc):
    fc.lua.execute("""
        FCData.sources[12].nodes = { { obj = 1, pct = 2.54 } }
        FCData.sources[12].drops = { { npc = 4, pct = 1 } }""")
    first = fc.ns.Sources.For(12, fc.lua.table())[1]
    assert first.text == "Gathered from Copper Vein (2.5%) in Elwynn Forest, Duskwood"
    parts = list(fc.ns.Links.Parts(first).values())
    assert [p.text for p in parts if p.page] == ["Elwynn Forest", "Duskwood"]
    assert "".join(p.text for p in parts) == first.text
    for pct, says in ((49.9, " (50%) in "), (50, "Vein in "), (100, "Vein in "), (0, "Vein in ")):
        fc.ns.Data.sources[12].nodes[1].pct = pct
        assert says in texts(fc, 12)[0], pct


def test_a_node_goes_behind_the_drops_only_for_a_better_and_well_counted_one(fc):
    def kinds(node, pct, of):
        fc.ns.Data.sources[12].nodes[1].pct = node
        fc.lua.execute("FCData.sources[12].drops = { { npc = 4, pct = %s, n = 1, of = %s }, { npc = 5, pct = 1 } }"
                       % (pct, of if of else "nil"))
        return [s.kind for s in fc.ns.Sources.For(12, fc.lua.table()).values()]
    behind, before = ["drop", "drop", "gather", "world"], ["gather", "drop", "drop", "world"]
    assert kinds(10, 15, 20) == behind
    assert kinds(10, 15, 19) == before, "19 loots say little"
    assert kinds(10, 15, None) == before, "a chance nobody counted"
    assert kinds(15, 15, 170) == before, "no better than the node"
    assert kinds(0, 15, 170) == before, "the node's own chance is not known"


def test_a_closed_creature_does_not_push_the_node_back(placed):
    placed.ns.Data.sources[12].nodes[1].pct = 10
    placed.lua.execute("FCData.sources[12].drops = { { npc = 24, pct = 40, n = 40, of = 100 } }")
    assert [s.kind for s in placed.ns.Sources.For(12, placed.lua.table()).values()] == ["gather", "world", "drop"]


def test_creatures_of_your_zone_come_first_and_those_of_the_other_sides_home_last(placed):
    rows = "{ { npc = 21, pct = 61 }, { npc = 25, pct = 50 }, { npc = 22, pct = 44 }, { npc = 23, pct = 30 } }"
    placed.lua.execute("FCData.sources[15].drops = %s; FCData.sources[13].skins = %s" % (rows, rows))
    dead, wolf, scout, bandit = "Hungering Dead", "Grey Wolf", "Riverpaw Scout", "Defias Bandit"
    for item in (15, 13):
        assert names(placed, item, placed.elwynn, "A") == [bandit, wolf, scout, dead]
        assert names(placed, item, placed.duskwood, "A") == [wolf, scout, bandit, dead]
        assert names(placed, item, placed.duskwood, "H") == [wolf, dead, scout, bandit]
        assert names(placed, item, placed.duskwood, None) == [wolf, dead, scout, bandit], "side not known"
        assert names(placed, item, placed.lua.table(), None) == [dead, wolf, scout, bandit], "as the pack has them"
        tirisfal = placed.lua.table(map=1420, x=0.5, y=0.5)
        assert names(placed, item, tirisfal, "A")[0] == dead, "they are there: it can be killed"


def test_a_creature_that_also_lives_elsewhere_is_not_only_the_other_sides(placed):
    placed.lua.execute("""
        FCData.npcs[21].spots = { { 1420, 0.5, 0.5 }, { 1431, 0.5, 0.5 } }
        FCData.sources[15].drops = { { npc = 21, pct = 61 }, { npc = 22, pct = 44 } }""")
    assert names(placed, 15, placed.elwynn, "A") == ["Hungering Dead", "Riverpaw Scout"]


def test_an_event_creature_of_your_zone_is_not_put_first(placed):
    placed.lua.execute("""
        FCData.npcs[23].event = "the Scourge Invasion"
        FCData.sources[15].drops = { { npc = 25, pct = 50 }, { npc = 23, pct = 30 } }""")
    assert names(placed, 15, placed.elwynn, "A") == ["Grey Wolf", "Defias Bandit"]


def test_a_creature_nearby_that_almost_never_gives_it_is_not_put_first(placed):
    """In the Wetlands the crocolisk there (under 0.1%) would hide the one next door (29%)."""
    def first(pct):
        placed.lua.execute("FCData.sources[15].drops = { { npc = 25, pct = 30 }, { npc = 23, pct = %s } }" % pct)
        return names(placed, 15, placed.elwynn, "A")[0]
    assert first(2.9) == "Grey Wolf", "less than a tenth of the best chance"
    assert first(3) == "Defias Bandit"
    assert first(0) == "Defias Bandit", "a chance that was never recorded is not a small one"


def test_creatures_of_a_closed_raid_come_last_and_say_so(placed):
    placed.lua.execute("""
        FCData.sources[12].drops = { { npc = 24, pct = 24, n = 6, of = 25 }, { npc = 4, pct = 3 } }
        FCData.sources[12].note = "Also from elsewhere."
        FCData.sources[13].skins = { { npc = 24, pct = 0 } }
        FCData.sources[15] = { drops = { { npc = 24, pct = 42 } } }""")
    assert texts(placed, 12) == [
        "Gathered from Copper Vein in Elwynn Forest, Duskwood", "Dropped by Kobold Miner (3.0%)",
        "World drop from enemies level 23 and up", "Also from elsewhere.",
        "Dropped by Core Hound (24%, 6 of 25 loots, in Molten Core, not open yet)"]
    assert texts(placed, 13) == ["Skinned from Core Hound (in Molten Core, not open yet)"]
    assert texts(placed, 15, faction="A") == ["Dropped by Core Hound (42%, in Molten Core, not open yet)"]
    parts = placed.ns.Links.Parts(placed.ns.Sources.For(15, placed.lua.table())[1])
    assert [p.text for p in parts.values() if p.page] == ["Core Hound"]


def test_a_seller_in_a_closed_raid_comes_last_after_the_occasional_ones(placed):
    placed.lua.execute("""
        FCData.npcs[8] = { name = "Lhara", spots = { { 1429, 0.4, 0.7 } } }
        FCData.npcs[9] = { name = "Andorov", closed = "Ruins of Ahn'Qiraj" }
        local closed = { npc = 9, why = "in Ruins of Ahn'Qiraj, not open yet", occasional = true }
        FCData.sources[13].special = { closed, { npc = 8, why = "Darkmoon Faire only", occasional = true, price = 200 } }
        FCData.sources[15].special = { closed }
        FCData.sources[15].note = "Also from elsewhere."
        FCData.sources[14].vendors = { { npc = 9, price = 77 } }""")
    assert texts(placed, 13)[-1] == "Sold by Lhara, Elwynn Forest (Darkmoon Faire only, 2s each)"
    assert texts(placed, 15)[1:] == ["Also from elsewhere.", "Sold by Andorov (in Ruins of Ahn'Qiraj, not open yet)"]
    assert texts(placed, 14) == ["Sold by Andorov (in Ruins of Ahn'Qiraj, not open yet)"]


def test_a_seller_who_asks_for_standing_comes_after_the_others_and_says_so(placed):
    placed.lua.execute("""
        FCData.npcs[1].needs = "Timbermaw Hold"
        FCData.sources[14].vendors = { { npc = 1, price = 77 } }""")
    here = placed.lua.table(map=1429, x=0.2, y=0.2)
    assert texts(placed, 10, here)[0] == "Sold by Vendor Two, Elwynn Forest"
    assert texts(placed, 10, placed.duskwood)[0] == "Sold by Vendor Three, Duskwood"
    assert texts(placed, 14, here) == ["Sold by Vendor One, Elwynn Forest (needs Timbermaw Hold reputation)"]
    parts = placed.ns.Links.Parts(placed.ns.Sources.For(14, here)[1])
    assert [p.text for p in parts.values() if p.page] == ["Vendor One", "Elwynn Forest"]


def test_a_container_beside_drops_is_the_better_advice(fc):
    fc.lua.execute("""
        FCData.sources[15].inside = { "Big-mouth Clam" }
        FCData.sources[15].drops = { { npc = 7, pct = 0.2 } }""")
    assert texts(fc, 15) == ["Found in: Big-mouth Clam", "Dropped by Fel Interloper (0.2%)"]
    fc.lua.execute("FCData.sources[15].drops = nil; FCData.sources[15].quests = { 'A Quest' }")
    assert texts(fc, 15) == ["Quest reward: A Quest", "Found in: Big-mouth Clam"], "alone it stays where it was"


def test_what_only_your_own_side_drops_is_named_with_the_side(fc):
    fc.lua.execute("FCData.npcs[7].side = 'A'; FCData.sources[15].drops[2] = { npc = 4, pct = 0 }; FCData.npcs[4].side = 'A'")
    assert texts(fc, 15, faction="A") == ["Dropped by Fel Interloper (13%, Alliance)", "Dropped by Kobold Miner (Alliance)"]
    assert texts(fc, 15, faction="H") == ["Dropped by Fel Interloper (13%)", "Dropped by Kobold Miner"]
    fc.lua.execute("FCData.sources[15].world = 40")
    assert texts(fc, 15, faction="A") == ["World drop from enemies level 40 and up"], "something else is known"
    fc.lua.execute("""FCData.sources[15].world = nil; FCData.npcs[6].side = 'H'
        FCData.sources[15].vendors = { { npc = 6 } }""")
    assert texts(fc, 15, faction="A")[0] == "Sold only by Horde vendors"


def test_no_line_is_said_twice(fc):
    fc.lua.execute("""
        FCData.npcs[31], FCData.npcs[32] = { name = "Kobold Miner" }, { name = "Kobold Miner" }
        FCData.sources[15].drops = { { npc = 4, pct = 0 }, { npc = 31, pct = 0 }, { npc = 32, pct = 3 } }
        FCData.sources[13].skins = { { npc = 4, pct = 0 }, { npc = 31, pct = 0 } }""")
    assert texts(fc, 15) == ["Dropped by Kobold Miner", "Dropped by Kobold Miner (3.0%)"]
    assert texts(fc, 13) == ["Skinned from Kobold Miner"]
    assert fc.ns.Sources.For(15, fc.lua.table())[1].npc == 4


def test_the_zone_of_a_creature_elsewhere_is_named_while_the_line_stays_short(placed):
    placed.lua.execute("FCData.sources[15].drops = { { npc = 22, pct = 44 } }")
    assert texts(placed, 15, placed.elwynn, "A") == ["Dropped by Riverpaw Scout in Westfall (44%)"]
    parts = placed.ns.Links.Parts(placed.ns.Sources.For(15, placed.elwynn, "A")[1])
    assert "".join(p.text for p in parts.values()) == "Dropped by Riverpaw Scout in Westfall (44%)"
    assert [p.text for p in parts.values() if p.page][0] == "Riverpaw Scout"
    westfall = placed.lua.table(map=1436, x=0.5, y=0.5)
    assert texts(placed, 15, westfall, "A") == ["Dropped by Riverpaw Scout (44%)"], "they are in Westfall"
    assert texts(placed, 15, None, "A") == ["Dropped by Riverpaw Scout (44%)"], "where they are is not known"
    placed.lua.execute("FCData.sources[15].drops = { { npc = 22, pct = 44, n = 50, of = 113 } }")
    assert texts(placed, 15, placed.elwynn, "A") == ["Dropped by Riverpaw Scout (44%, 50 of 113 loots)"], \
        "one line of the panel holds no more"
    placed.lua.execute("FCData.npcs[22].spots = { { 13, 0.5, 0.5 }, { 1436, 0.5, 0.5 } }; FCData.sources[15].drops[1].of = nil")
    assert texts(placed, 15, placed.elwynn, "A") == ["Dropped by Riverpaw Scout in Westfall (44%)"], "never a continent"


# (30) Pattern: Deviate Scale Gloves from Undercity: "Kalldan Felmoon, Kalimdor" -------------------------

def test_a_place_on_a_zone_map_comes_before_one_on_a_continent_map(fc):
    fc.lua.execute("FCData.npcs[1].spots = { { 13, 0.4, 0.4 }, { 1431, 0.6, 0.6 } }; FCData.npcs[2].spots = { { 13, 0.4, 0.4 } }")
    barrens = fc.lua.table(map=1413, x=0.5, y=0.5)
    nearest = lambda *ids: fc.ns.Sources.Nearest(fc.lua.table_from(list(ids)), barrens)
    npc, spot = nearest(2, 1)
    assert (npc, spot[1]) == (1, 1431)
    npc, spot = nearest(2)
    assert (npc, spot[1]) == (2, 13), "better than nothing"


def test_a_continents_map_does_not_count_as_the_next_zone_or_as_here(fc):
    """Zephras Isle lies beside the continents, not on one; and at sea the character's map is the continent's.
    From both, Kalldan Felmoon stood in "Kalimdor", though his place in the Barrens is recorded."""
    fc.lua.execute("""
        FCData.maps[947] = { name = "Azeroth" }
        FCData.maps[14] = { name = "Kalimdor", parent = 947 }
        FCData.maps[1413] = { name = "The Barrens", parent = 14, rect = { -4000, 2000, -7000, 1000 } }
        FCData.maps[2521] = { name = "Zephras Isle", parent = 947, rect = { 0, 2000, 0, 3000 } }
        FCData.npcs[1].spots = { { 14, 0.4, 0.4 }, { 1413, 0.6, 0.6 } }
        FCData.npcs[2].spots = { { 2521, 0.4, 0.4 } }
        FCData.npcs[3].spots = { { 14, 0.5, 0.5 } }""")
    def nearest(map, *ids):
        npc, spot = fc.ns.Sources.Nearest(fc.lua.table_from(list(ids)), fc.lua.table(map=map, x=0.5, y=0.5))
        return npc, spot[1]
    assert nearest(2521, 1) == nearest(14, 1) == (1, 1413)
    assert nearest(14, 2, 1) == (1, 1413), "at sea off Kalimdor: someone on Kalimdor"
    assert nearest(2521, 3, 1) == (1, 1413)
    assert nearest(2521, 1, 2) == (2, 2521)
    assert nearest(2521, 3) == nearest(14, 3) == (3, 14), "better than nothing"
