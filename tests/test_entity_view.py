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
    assert Z(1431, state(zone_map=1429)).directions == "Duskwood is in the Eastern Kingdoms, the same continent as you."
    assert Z(1413, state(zone_map=1429, zone_xy=(0.5, 0.5))).directions == \
        "The Barrens is in Kalimdor. You are in the Eastern Kingdoms."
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
    assert Z(1431, here).directions == "Duskwood is in the Eastern Kingdoms, the same continent as you."
    maps[1431].rect = fc.lua.table_from([-12000, -10000, -1000, 1000])
    maps[1429].rect = None
    assert Z(1431, here).directions == "Duskwood is in the Eastern Kingdoms, the same continent as you."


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
    assert Z(1431, state(zone_map=1429)).directions == "Map 1431 is in the Eastern Kingdoms, the same continent as you."
    maps[1413].name = None
    assert Z(1413, state(zone_map=1429)).directions == "Map 1413 is in Kalimdor. You are in the Eastern Kingdoms."


def test_a_continents_page_does_not_say_it_is_on_itself(fc, state):
    Z, maps = fc.ns.EntityView.Zone, fc.ns.Data.maps
    fc.lua.execute("FCData.maps[947] = {name='Azeroth'}; FCData.maps[13].parent = 947; FCData.maps[20].parent = 947")
    elwynn = state(zone_map=1429, zone_xy=(0.5, 0.5))
    assert Z(20, elwynn).directions == "Kalimdor is another continent. You are in the Eastern Kingdoms."
    assert Z(13, elwynn).directions == "You are on this continent."
    assert Z(13, state(zone_map=1413)).directions == "The Eastern Kingdoms is another continent. You are in Kalimdor."
    # an isle with a world map of its own, and a cave on it
    maps[40] = fc.lua.table_from({"name": "Zephras Isle", "parent": 947, "low": 1, "high": 12})
    maps[41] = fc.lua.table_from({"name": "Zephras Cave", "parent": 40})
    assert Z(40, elwynn).directions == "Zephras Isle is not part of the Eastern Kingdoms, where you are now."
    assert Z(1429, state(zone_map=40)).directions == "Elwynn Forest is in the Eastern Kingdoms. You are on Zephras Isle."
    assert Z(40, state(zone_map=41)).directions == "You are on Zephras Isle."
    # a zone inside a continent map of the same name
    maps[42] = fc.lua.table_from({"name": "Zephras Isle", "parent": 40, "low": 1, "high": 12})
    assert Z(42, elwynn).directions == "Zephras Isle is not part of the Eastern Kingdoms, where you are now."


def test_a_level_range_taken_from_the_creatures_says_so(fc, state):
    fc.lua.execute("FCData.maps[1431].low, FCData.maps[1431].high = 37, 45")
    assert fc.ns.EntityView.Zone(1431, state()).sub == "Levels 37-45 · Eastern Kingdoms"
    fc.ns.Data.maps[1431].byCreatures = True
    assert fc.ns.EntityView.Zone(1431, state()).sub == "Creatures of level 37-45 · Eastern Kingdoms"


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
    assert kinds(fc.ns.EntityView.Item(14, state(faction="A"))) == ["note"]
    assert kinds(fc.ns.EntityView.Item(14, state(faction="H"))) == ["vendor"]
    assert list(fc.ns.EntityView.Hover(14, state(faction="A")).lines.values()) == ["Sold only by Horde vendors"]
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


def test_a_vendor_of_the_other_side_says_so_at_the_front_of_the_line(fc, state):
    """At the end the words were cut off: a vendor's line is often longer than the page is wide."""
    fc.lua.execute("FCData.npcs[1].side = 'H'; FCData.mapNpcs[1429] = { 1 }")
    what = lambda f: fc.ns.EntityView.Zone(1429, state(faction=f)).npcs[1].what
    assert what("A") == "Horde only · " + what("H")
    assert what("H").startswith("Sells ")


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
        "Duskwood Crypt is in the Eastern Kingdoms. You are in Kalimdor."
    assert Z(30, state(zone_map=1429, zone_xy=(0.5, 0.5))).directions.startswith("Duskwood Crypt is ")
    assert "Kalimdor" not in Z(30, state(zone_map=1429, zone_xy=(0.5, 0.5))).directions
    assert Z(13, state()).sub == ""                            # a continent names no continent


# Repair: what things cost, and what a creature page says ----------------------------------------

def test_item_header_names_the_currency(fc, state):
    fc.lua.execute("""
        FCData.sources[15] = { currency = "Merchant's Favor", favor = 45, special = { { npc = 1, why = "for 45 Merchant's Favor" } } }
        FCData.sources[14] = { currency = "a special currency", special = { { npc = 6, why = "for a special currency" } } }
        FCData.npcSells[1], FCData.npcSells[6] = { 15 }, { 14 }""")
    E = fc.ns.EntityView
    assert E.Item(15, state()).price == "Costs 45 Merchant's Favor"
    assert E.Item(14, state()).price == "Costs a special currency"
    assert E.Npc(1, state()).sells[1].price == "45 Merchant's Favor"
    assert E.Npc(6, state()).sells[1].price == "a special currency"


def test_item_header_and_goods_for_stacks_and_the_black_market(fc, state):
    fc.lua.execute("""
        FCData.sources[10] = { vendorPrice = 0.05, stack = 200, stackPrice = 10, vendors = { { npc = 1, price = 1 } } }
        FCData.sources[14] = { special = { { npc = 6, why = "black market", occasional = true, price = 500000 } } }""")
    E = fc.ns.EntityView
    assert E.Item(10, state()).price == "Vendor: 10c for 200"
    assert E.Npc(1, state()).sells[1].price == "10c for 200"
    assert E.Item(14, state()).price == "Black market: 50g each"
    assert E.Npc(6, state()).sells[1].price == "50g"


def test_item_header_shows_a_cheaper_auction_beside_the_vendor(fc, state):
    fc.lua.execute("Auctionator = { API = { v1 = { GetAuctionPriceByItemID = function() return 20 end } } }")
    E = fc.ns.EntityView
    assert E.Item(10, state()).price == "Vendor: 25c each · Auctionator: 20c each"
    assert E.Npc(1, state()).sells[1].price == "25c", "what the vendor asks, not the auction"


def test_creature_page_counts_few_loots_and_names_its_event(fc, state):
    fc.lua.execute("""
        FCData.npcLoots = { [7] = { 4, 15, 1 } }
        FCData.npcs[7].event = "the Elemental Invasion"
        FCData.npcs[7].moreDrops = 12""")
    v = fc.ns.EntityView.Npc(7, state())
    assert v.drops[1].text == "1 of 4 loots"
    assert v.sub == "Level 52-54 · Elite · Only during the Elemental Invasion"
    assert v.moreDrops == 12


# Repair: a line says what decides about going there first, and is short enough to be read to its end ---

@pytest.fixture
def seller(fc, state):
    """what(faction) = the line of the only person of Elwynn Forest, vendor 1, who sells five things."""
    fc.lua.execute("""
        for i = 1, 5 do FCData.items[7000 + i] = { name = "Pattern: Cloudy Stormsewn Cowl " .. i, quality = 1 } end
        FCData.npcSells[1] = { 7001, 7002, 7003, 7004, 7005 }
        FCData.usedIn = { [7005] = { 500 } }
        FCData.mapNpcs[1429] = { 1 }""")

    def what(faction=None, professions=()):
        return fc.ns.EntityView.Zone(1429, state(faction=faction, professions=professions)).npcs[1].what
    return what


TAILOR = [(197, "Tailoring", 40, 75)]


def test_a_zones_event_people_say_so_first(fc, seller):
    fc.lua.execute("FCData.npcs[1].event = 'the Darkmoon Faire'")
    assert seller().startswith("Only during the Darkmoon Faire · sells Pattern: Cloudy Stormsewn Cowl ")
    fc.lua.execute("FCData.npcs[1].side = 'H'")
    assert seller("A").startswith("Horde only · Only during the Darkmoon Faire · sells ")


def test_a_zones_event_creature_says_so_before_its_level(fc, state):
    fc.lua.execute("FCData.npcs[7].event = 'the Scourge Invasion'; FCData.mapNpcs[1431] = { 7 }")
    row = fc.ns.EntityView.Zone(1431, state()).npcs[1]
    assert row.what == "Only during the Scourge Invasion · Level 52-54 · drops Test Felcloth"


def test_long_names_leave_room_for_the_count_and_the_profession(seller):
    """"... Pattern: Cloudy Stormsewn Cowl, +5 mo": the end of the row, with "(for Enchanting)", was cut off."""
    line = seller(professions=TAILOR)
    assert line == ("Sells Pattern: Cloudy Stormsewn Cowl 5, Pattern: Cloudy Stormsewn Cowl 1, +3 more (for Tailoring)")
    assert seller("A", TAILOR) == line


def test_the_more_a_line_has_to_say_first_the_fewer_names_it_gives(fc, seller):
    fc.lua.execute("FCData.npcs[1].event = 'the Darkmoon Faire'")
    assert seller("A", TAILOR) == ("Only during the Darkmoon Faire · "
                                   "sells Pattern: Cloudy Stormsewn Cowl 5, +4 more (for Tailoring)")
    fc.lua.execute("FCData.npcs[1].side = 'H'; FCData.npcs[1].event = 'the Feast of Winter Veil'")
    assert seller("A", TAILOR) == ("Horde only · Only during the Feast of Winter Veil · sells 5 items (for Tailoring)"
                                   ), "no name fits: the count alone"


def test_short_names_are_still_three_and_none_is_given_twice(fc, seller):
    fc.lua.execute("""
        FCData.items[7001].name, FCData.items[7002].name, FCData.items[7003].name = "Salt", "Salt", "Spice"
        FCData.items[7004].name, FCData.items[7005].name = "Flour", "Thread" """)
    assert seller() == "Sells Thread, Flour, Salt, +1 more", "four different things, though Salt is two items"


def test_a_creature_in_a_raid_that_is_not_open_says_so(fc, state):
    fc.lua.execute("""
        FCData.npcs[7].closed = "Molten Core"
        FCData.npcs[3].closed = "Ruins of Ahn'Qiraj"
        FCData.npcSells[3] = { 10 }
        FCData.mapNpcs[1431] = { 7, 3 }""")
    assert fc.ns.EntityView.Npc(7, state()).sub == "Level 52-54 · Elite · In Molten Core, not open yet"
    rows = {r.npc: r.what for r in fc.ns.EntityView.Zone(1431, state()).npcs.values()}
    assert rows[7] == "In Molten Core, not open yet · Level 52-54 · drops Test Felcloth"
    assert rows[3] == "In Ruins of Ahn'Qiraj, not open yet · sells Test Thread"


def test_whoever_is_out_of_reach_comes_after_the_others_of_the_group(fc, state):
    fc.lua.execute("""
        FCData.npcs[60] = { name = "Aaa", min = 60, max = 60, closed = "Molten Core" }
        FCData.npcs[61] = { name = "Zzz", min = 60, max = 60 }
        FCData.npcDrops[60] = { 14, 10 }
        FCData.usedIn = { [14] = { 500 } }
        FCData.mapNpcs[1431] = { 60, 61, 7 }""")
    v = fc.ns.EntityView.Zone(1431, state(professions=TAILOR))
    assert [r.name for r in v.npcs.values()] == ["Fel Interloper", "Zzz", "Aaa"]
    assert v.npcs[3].mine is False, "what cannot be reached is of no use now"


def test_someone_who_wants_standing_first_says_whose(fc, state):
    fc.lua.execute("FCData.npcs[2].needs = 'Timbermaw Hold'; FCData.mapNpcs[1429] = { 2 }")
    assert fc.ns.EntityView.Npc(2, state()).sub.endswith(" · Needs Timbermaw Hold reputation")
    assert fc.ns.EntityView.Zone(1429, state()).npcs[1].what.startswith("Needs Timbermaw Hold reputation · Tailoring trainer")
