import pytest

from fc_tools.build import assemble_items
from fc_tools.sources import build_sources, self_check, unlisted_nodes, world_to_map, zone_grid

NAMELESS_NPC, NO_ROLE_NPC = 400, 401
ALL_NPCS_DROPPING_2589 = set(range(201, 213))        # the nameless 400 also drops it, and is left out

ZONES = {1431: dict(map=0, minX=-11400.0, maxX=-9600.0, minY=-1900.0, maxY=800.0, low=18, high=30),
         1429: dict(map=0, minX=-10000.0, maxX=-7700.0, minY=-2000.0, maxY=1500.0, low=1, high=10)}


NODES = {"Copper Vein", "Tin Vein", "Peacebloom"}


@pytest.fixture
def db():
    return {
        "item": {3371: ["Empty Vial", 1, 0], 2589: ["Linen Cloth", 1, 0], 2770: ["Copper Ore", 1, 0],
                 2318: ["Light Leather", 1, 0], 2320: ["Coarse Thread", 1, 0]},
        "npc": {100: ["Test Vendor", "General Goods", 5, 6, 0], 101: ["Seller", "Trade Goods", 5, 5, 0],
                **{n: [f"Mob {n}", None, 5, 6, 0] for n in range(201, 213)},
                300: ["Trainer", "Tailoring Trainer", 30, 30, 0], 999: ["Unused", None, 1, 1, 0],
                NAMELESS_NPC: [None, None, 5, 5, 0], NO_ROLE_NPC: ["Loiterer", None, 5, 5, 0]},
        "obj": {1731: ["Copper Vein"], 1732: ["Tin Vein"]},
        "vend": {3371: [100], 2320: [101, 100]},
        "vp": {101: {2320: [10, 1]}, 100: {3371: [999, 1]}},
        "vendx": {100: {3371: {"p": 18, "s": 5}}},
        "drop": {2589: [201, 5000, 202, 0, 203, 2500, 204, 10000, 205, 100, 206, 700, 207, 300,
                        208, 200, 209, 400, 210, 600, 211, 800, 212, 900, NAMELESS_NPC, 9000]},
        "skin": {2318: [201, 8100]},
        "odrop": {2770: [1731, 10000, 1732, 2500]},
        "world": {2589: 7},
        "spm": {"c100": {1454: [500, 250]}, f"c{NAMELESS_NPC}": {1454: [100, 100]}},
        "spw": {"o1731": [[0, -9800.0, 0.0, -9700.0, 100.0, -8000.0, 1000.0]],
                "o1732": [[0, -8000.0, 1000.0]],
                "c300": [[0, -8000.0, 1000.0], [0, -9800.0, 0.0]]},
        "spf": {"Zones": {**ZONES, 1454: dict(map=1, minX=1000.0, maxX=2000.0, minY=-500.0,
                                              maxY=500.0, low=1, high=12)},
                "ProfessionTrainers": {300: 197, 301: 9999}},
        "umap": {1454: ["Orgrimmar", 1414, 3, 0], 1414: ["Kalimdor", 947, 2, 0],
                 1431: ["Duskwood", 1415, 3, 2], 1429: ["Elwynn Forest", 1415, 3, 2],
                 1415: ["Eastern Kingdoms", 947, 2, 0], 947: ["Azeroth", 946, 1, 0]},
    }


def test_world_to_map_picks_smallest_containing_zone():
    m, x, y = world_to_map(ZONES, 0, -9800.0, 0.0)          # inside both rectangles
    assert m == 1431
    assert abs(x - (800.0 - 0.0) / 2700.0) < 1e-6 and abs(y - (-9600.0 + 9800.0) / 1800.0) < 1e-6


def test_world_to_map_outside_everything():
    assert world_to_map(ZONES, 1, 0.0, 0.0) is None


def test_vendor_price_per_unit_and_spot(db):
    out = build_sources(db, {3371})
    v = out["sources"][3371]["vendors"][0]
    assert v["price"] == 4                                   # vendx p=18, s=5 -> ceil(18 / 5)
    assert out["npcs"][v["npc"]]["spots"][0] == [1454, 0.5, 0.25]


def test_vendor_price_falls_back_to_vp_then_none(db):
    db["vp"] = {101: {2320: [10, 1]}}
    vendors = build_sources(db, {2320})["sources"][2320]["vendors"]
    assert vendors == [{"npc": 101, "price": 10}, {"npc": 100}]


def test_drops_sorted_best_first_unknown_last_capped_at_ten(db):
    pcts = [d["pct"] for d in build_sources(db, {2589})["sources"][2589]["drops"]]
    assert len(pcts) == 10 and pcts == sorted(pcts, reverse=True) and 0 not in pcts


def test_drop_percent_and_world_level(db):
    src = build_sources(db, {2589})["sources"][2589]
    assert src["drops"][0] == {"npc": 204, "pct": 100}
    assert src["drops"][1] == {"npc": 201, "pct": 50}
    assert src["world"] == 7


def test_unknown_chance_sorts_last():
    db = {"drop": {5: [1, 0, 2, 300]}, "npc": {1: ["A"], 2: ["B"]}}
    drops = build_sources(db, {5})["sources"][5]["drops"]
    assert drops == [{"npc": 2, "pct": 3}, {"npc": 1, "pct": 0}]


def test_nodes_and_zones_counted_from_spawn_points(db):
    out = build_sources(db, {2770}, node_names=NODES)
    src = out["sources"][2770]
    assert src["nodes"] == [{"obj": 1731, "pct": 100}, {"obj": 1732, "pct": 25}]
    # -9800,0 and -9700,100 lie in Duskwood (smallest), -8000,1000 in Elwynn: the zones of the
    # Copper Vein, which is the node the item page names
    assert src["zones"] == [{"map": 1431, "n": 2}, {"map": 1429, "n": 1}]
    assert out["objs"] == {1731: {"name": "Copper Vein"}, 1732: {"name": "Tin Vein"}}
    assert {1429, 1431, 1415, 947} <= set(out["maps"])
    duskwood = dict(out["maps"][1431])
    assert duskwood.pop("rect") and duskwood == {"name": "Duskwood", "parent": 1415, "low": 18,
                                                  "high": 30}


def test_skins(db):
    assert build_sources(db, {2318})["sources"][2318]["skins"] == [{"npc": 201, "pct": 81}]


def test_npcs_only_when_referenced_and_trainers_kept(db):
    out = build_sources(db, {3371})
    assert set(out["npcs"]) == {100, 300}
    assert out["trainers"] == {197: [300]}
    assert out["npcs"][300]["name"] == "Trainer"


def test_spots_prefer_distinct_maps_and_cap_at_three():
    db = {"npc": {7: ["A"]},
          "vend": {1: [7]},
          "spm": {"c7": {10: [100, 100, 900, 900, 500, 500], 20: [200, 200]}},
          "spw": {"c7": [[0, -9800.0, 0.0]]},
          "spf": {"Zones": ZONES, "ProfessionTrainers": {}},
          "umap": {}}
    spots = build_sources(db, {1})["npcs"][7]["spots"]
    assert spots == [[10, 0.1, 0.1], [20, 0.2, 0.2], [1431, 0.296, 0.111]]


def test_a_mark_on_the_map_of_a_whole_continent_counts_only_when_nothing_better_is_known(db):
    """Defias Digger was marked once on the Eastern Kingdoms and forty times in Westfall."""
    db["vend"] = {3371: [100, 101]}
    db["spm"] = {"c100": {1414: [410, 790], 1454: [500, 250]}, "c101": {1414: [410, 790]}}
    npcs = build_sources(db, {3371})["npcs"]
    assert npcs[100]["spots"] == [[1454, .5, .25]]
    assert npcs[101]["spots"] == [[1414, .41, .79]]
    db["spm"]["c300"] = {1415: [1, 1]}
    assert [s[0] for s in build_sources(db, {3371})["npcs"][300]["spots"]] == [1429, 1431], "spawn points count"


def test_items_without_sources_are_left_out(db):
    assert build_sources(db, {424242})["sources"] == {}


def test_zone_grid_names_the_zone_where_rectangles_overlap():
    # one column (key 1 = floor(wx / 64) - i0) whose rows name Elwynn, then Duskwood
    grid = zone_grid({0: {"i0": -155, "j0": -1, "columns": {1: "1429 1 1431 1"}}})
    assert grid[0][2][1] == [1429, 1431]
    m, x, y = world_to_map(ZONES, 0, -9800.0, -10.0, grid)   # row 0 -> Elwynn
    assert m == 1429 and abs(x - (1500.0 + 10.0) / 3500.0) < 1e-6
    assert world_to_map(ZONES, 0, -9800.0, 10.0, grid)[0] == 1431
    assert world_to_map(ZONES, 0, -9800.0, 500.0, grid)[0] == 1431  # no grid row: smallest box


def test_self_check_counts_npcs_whose_converted_spawn_matches_the_map_spot():
    db = {"spm": {"c1": {1431: [296, 111]}, "c2": {1429: [100, 100]}, "c3": {1429: [1, 1]}},
          "spw": {"c1": [[0, -9800.0, 0.0]], "c2": [[0, -9800.0, 0.0]]},
          "spf": {"Zones": ZONES}}
    assert self_check(db) == (1, 2)


def test_vendor_price_from_the_game_table(db):
    src = build_sources(db, {3371}, buy_prices={3371: (20, 5)})["sources"][3371]
    assert src["vendorPrice"] == 4                           # ceil(20 / 5)
    assert src["vendors"][0]["price"] == 4                   # per-vendor price unchanged (vendx)


def test_no_vendor_price_without_vendors(db):
    src = build_sources(db, {2589}, buy_prices={2589: (100, 1)})["sources"][2589]
    assert "vendorPrice" not in src


def test_no_vendor_price_when_buy_price_is_zero(db):
    src = build_sources(db, {3371}, buy_prices={3371: (0, 5)})["sources"][3371]
    assert "vendorPrice" not in src


def test_vendor_stack_count_zero_counts_as_one(db):
    assert build_sources(db, {2320}, buy_prices={2320: (10, 0)})["sources"][2320]["vendorPrice"] == 10


def test_only_listed_gathering_nodes_count(db):
    db["obj"].update({500: ["Battered Chest"], 2447: ["Peacebloom"]})
    db["odrop"][2447] = [500, 9000, 2447, 8000]
    db["spw"]["o500"] = [[0, -8000.0, 1000.0], [0, -8000.0, 1000.0], [0, -8000.0, 1000.0]]
    db["spw"]["o2447"] = [[0, -9800.0, 0.0]]
    out = build_sources(db, {2447}, node_names=NODES)
    src = out["sources"][2447]
    assert src["nodes"] == [{"obj": 2447, "pct": 80}]
    assert src["zones"] == [{"map": 1431, "n": 1}]
    assert 500 not in out["objs"] and set(out["objs"]) == {2447}


def test_item_from_chests_only_has_no_nodes_or_zones(db):
    db["obj"][500] = ["Battered Chest"]
    db["odrop"][2589] = [500, 9000]
    db["spw"]["o500"] = [[0, -8000.0, 1000.0]]
    out = build_sources(db, {2589}, node_names=NODES)
    src = out["sources"][2589]
    assert "nodes" not in src and "zones" not in src and out["objs"] == {}


def test_unlisted_objects_with_high_chance_are_reported(db):
    db["obj"].update({500: ["Battered Chest"], 501: ["Odd Bush"]})
    db["odrop"].update({2447: [500, 9000, 501, 4999], 2589: [500, 5000]})
    assert unlisted_nodes(db, NODES) == [(500, "Battered Chest", [2447, 2589])]


MIN_X, MAX_X, MIN_Y, MAX_Y = 1000.0, 2000.0, -500.0, 500.0


def test_npc_levels_rank_and_subtitle(db):
    out = build_sources(db, {3371}, node_names=set())
    npc = out["npcs"][100]
    assert (npc["min"], npc["max"], npc["sub"]) == (5, 6, "General Goods") and "rank" not in npc


def test_rank_is_kept_and_unrecorded_levels_are_left_out(db):
    db["npc"][204] = ["Elite Mob", None, 0, 0, 1]
    db["npc"][206] = ["Short Row"]
    out = build_sources(db, {2589}, node_names=set())
    assert out["npcs"][204]["rank"] == 1
    assert "min" not in out["npcs"][204] and "max" not in out["npcs"][204]
    assert "sub" not in out["npcs"][206] and "rank" not in out["npcs"][206]


def test_all_items_are_included(db):
    out = assemble_items(db)
    assert set(db["item"].keys()) <= set(out)


def test_items_carry_required_level_and_nameless_ones_are_left_out(db):
    db["item"][7] = ["Sword", 2, 12]
    db["item"][8] = [None, 1, 0]
    skipped = []
    out = assemble_items(db, extra=[9], skipped=skipped)
    assert out[7] == {"name": "Sword", "quality": 2, "req": 12}
    assert "req" not in out[2589] and 8 not in out and 9 not in out and sorted(skipped) == [8, 9]


def test_drop_lists_keep_ten(db):
    drops = build_sources(db, {2589}, node_names=set())["sources"][2589]["drops"]
    known = [d["pct"] for d in drops if d["pct"] > 0]
    assert len(drops) == 10 and known == sorted(known, reverse=True)


def test_npc_drops_come_from_the_complete_table(db):
    out = build_sources(db, {2589}, node_names=set())
    assert set(out["npcDrops"].keys()) == ALL_NPCS_DROPPING_2589     # including those outside the best 10
    assert all(NAMELESS_NPC != d["npc"] for d in out["sources"][2589]["drops"])


def test_npc_drops_are_capped_at_thirty_items_and_use_known_items_only(db):
    for item in range(5000, 5040):
        db["drop"][item] = [201, 100 + item]
    db["drop"][99999] = [201, 10000]                                   # not an item we were given
    out = build_sources(db, {2589} | set(range(5000, 5040)), node_names=set())
    flat = out["npcDrops"][201]
    assert len(flat) == 60 and 99999 not in flat[0::2] and flat[0] == 5039


def test_every_seller_is_kept(db):
    """The addon names only the nearest seller, so a list cut short sends the player too far."""
    db["vend"][2320] = list(range(500, 545)) + [101, 100]              # 47 vendors
    for n in range(500, 545):
        db["npc"][n] = [f"V{n}", None, 1, 1, 0]
    out = build_sources(db, {2320}, node_names=set())
    assert len(out["sources"][2320]["vendors"]) == 47 and out["npcSells"][544] == [2320]
    assert out["npcSells"][101] == [2320]


def test_sellers_missing_from_the_item_list_come_from_the_creature_lists(db):
    """ForeverDB lists at most 30 sellers under an item (`vend`); what each creature sells
    (`vp`, `vendx`) is complete."""
    db["vend"][2320] = [101]
    db["vp"][100] = {2320: [9, 1], 3371: [999, 1]}
    db["vendx"][300] = {2320: {"p": 24, "s": 2}}
    db["vp"][NAMELESS_NPC] = {2320: [9, 1]}
    db["vp"][999] = {2320: [None, 1]}
    out = build_sources(db, {2320, 3371}, node_names=set())
    assert out["sources"][2320]["vendors"] == [{"npc": 101, "price": 10}, {"npc": 100, "price": 9},
                                               {"npc": 300, "price": 12}, {"npc": 999}]
    assert out["npcSells"][100] == [2320, 3371] and out["npcSells"][300] == [2320]
    assert db["vend"][2320] == [101], "the source data is left as it was"


def test_a_robot_that_players_summon_is_not_a_seller_to_travel_to(db):
    db["npc"][254695] = ["Repair Bot", None, 5, 5, 0]
    db["vend"][2320] = [254695, 101]
    db["vp"][254695] = {2320: [9, 1]}
    db["spm"]["c254695"] = {1454: [500, 250]}
    out = build_sources(db, {2320}, node_names=set())
    assert [v["npc"] for v in out["sources"][2320]["vendors"]] == [101]
    assert out["npcSells"][254695] == [2320], "its own page still says what it sells"


def test_a_seller_lists_all_his_goods(db):
    # the longest real list is Captain Dirgehammer's: 266 items
    for item in range(6000, 6266):
        db["vend"][item] = [100]
    out = build_sources(db, set(range(6000, 6266)), node_names=set(),
                        item_names={i: f"Item {i:05d}" for i in range(6000, 6266)})
    assert out["npcSells"][100] == list(range(6000, 6266))


def test_creature_needs_a_reason_to_be_included(db):
    out = build_sources(db, set(db["item"].keys()), node_names=set())
    assert NAMELESS_NPC not in out["npcs"] and NO_ROLE_NPC not in out["npcs"]
    assert {100, 101, 201, 300} <= set(out["npcs"]) and 999 not in out["npcs"]


def test_a_named_creature_with_only_a_map_spot_is_included(db):
    db["spm"]["c401"] = {1454: [300, 300]}
    assert 401 in build_sources(db, {3371}, node_names=set())["npcs"]


def test_referenced_scope_keeps_only_creatures_the_sources_name(db):
    out = build_sources(db, {2589, 3371}, node_names=set(), all_creatures=False)
    kept = {d["npc"] for d in out["sources"][2589]["drops"]}
    assert set(out["npcDrops"]) == kept and 205 not in out["npcs"] and 211 in out["npcs"]
    assert all(set(r[0::2]) <= {2589} for r in out["npcDrops"].values())
    assert 400 not in out["npcs"] and out["npcSells"][100] == [3371]


def test_drops_and_skins_reverse_best_chance_first(db):
    db["drop"][2320] = [201, 2500]
    out = build_sources(db, {2589, 2320, 2318}, node_names=set())
    assert out["npcDrops"][201] == [2589, 50, 2320, 25]
    assert out["npcSkins"][201] == [2318, 81]


def test_sells_ordered_by_item_name_and_trains(db):
    out = build_sources(db, {3371, 2320}, node_names=set())
    assert out["npcSells"][100] == [2320, 3371]             # Coarse Thread, Empty Vial
    assert out["npcTrains"] == {300: 197}


def test_map_tables(db):
    out = build_sources(db, {3371}, node_names=set())
    assert out["mapNpcs"][1454] == [100]
    assert out["maps"][1454]["rect"] == [MIN_X, MAX_X, MIN_Y, MAX_Y]


def test_map_gather_most_nodes_first_and_maps_cover_every_key(db):
    db["spw"]["o1731"] = [[0, *(v for i in range(6) for v in (-9800.0 + 30 * i, 0.0)),
                           *(v for i in range(5) for v in (-8000.0 + 30 * i, 1000.0))]]
    out = build_sources(db, {2770}, node_names=NODES)
    assert out["mapGather"] == {1429: [2770, 5], 1431: [2770, 6]}
    assert set(out["mapGather"]) | set(out["mapNpcs"]) <= set(out["maps"])
    assert "rect" in out["maps"][1431]


def test_a_zone_list_that_is_cut_keeps_its_people_and_says_how_many_it_leaves_out(db):
    """The Barrens page lost 17 trainers and vendors late in the alphabet, and never said so."""
    for n in range(1000, 1450):
        db["npc"][n] = [f"A{n}", None, 1, 1, 0]
        db["spm"][f"c{n}"] = {1454: [100, 100]}
        db["drop"][2589] += [n, 100]
    db["spm"]["c401"] = {1454: [300, 300]}                              # a spot but no role
    out = build_sources(db, {2589, 3371}, node_names=set())
    listed = out["mapNpcs"][1454]
    assert len(listed) == 400 and 401 not in listed
    assert 100 in listed, "the vendor, although 450 creatures come before him by name"
    assert out["maps"][1454]["more"] == 51 and "more" not in out["maps"][1414]
    names = [out["npcs"][n]["name"] for n in listed]
    assert names == sorted(names)


def test_maps_cover_every_creature_spot(db):
    out = build_sources(db, set(db["item"]), node_names=set())
    assert all(s[0] in out["maps"] for n in out["npcs"].values() for s in n.get("spots", []))


def test_build_exits_non_zero_when_a_limit_is_exceeded(monkeypatch, capsys):
    from fc_tools import build
    monkeypatch.setattr(build, "load_inputs", lambda b, o: {"db": {}, "tables": {}, "wt": {},
                                                           "fixes": {}})
    monkeypatch.setattr(build, "build_recipes", lambda *a: ({}, []))
    monkeypatch.setattr(build, "assemble", lambda *a, **k: {})
    monkeypatch.setattr(build, "write_addon", lambda *a, **k: {})
    monkeypatch.setattr(build, "write_sources_json", lambda *a, **k: None)
    monkeypatch.setattr(build, "write_report", lambda *a, **k: "# r\n")
    slow = {"load_s": 6.0, "memory_before_mb": 0, "memory_after_mb": 10, "memory_mb": 10,
            "search_s": 0.1, "search_hits": 1}
    monkeypatch.setattr(build.measure, "measure", lambda d: slow)
    assert build.main(["--offline"]) != 0
    assert "load time" in capsys.readouterr().err
    monkeypatch.setattr(build.measure, "measure", lambda d: dict(slow, load_s=1.0))
    assert build.main(["--offline"]) == 0


# Final fix, Important 4: the side a creature serves ------------------------------------------

def test_one_sided_creatures_carry_their_side(db):
    db["nfac"] = {100: "A", 101: "H", 201: "AH"}
    npcs = build_sources(db, {3371, 2320, 2589}, node_names=set())["npcs"]
    assert npcs[100]["side"] == "A" and npcs[101]["side"] == "H"
    assert "side" not in npcs[201]                  # serves both
    assert "side" not in npcs[300]                  # not listed


def test_no_side_without_the_faction_table(db):
    # (someone who sells inside one side's capital does get a side: see test_item_sources.py)
    db["spm"]["c100"] = {1429: [500, 250]}
    npcs = build_sources(db, {3371}, node_names=set())["npcs"]
    assert all("side" not in n for n in npcs.values())


def test_source_record_names_the_hand_entered_gathering_skills(tmp_path):
    """Final fix, small 12: content/sources.json says where gathering.json's numbers come from."""
    import json
    from fc_tools import build
    if not (build.WAGO_CACHE / build.DEFAULT_BUILD).is_dir() or not build.FDB_CACHE.is_dir():
        pytest.skip("download cache absent")
    out = tmp_path / "sources.json"
    build.write_sources_json({"build": build.DEFAULT_BUILD, "db": {"meta": {}},
                              "fdb_dir": build.FDB_CACHE}, out)
    entry = [e for e in json.loads(out.read_text(encoding="utf-8"))
             if e.get("address") == "content/gathering.json"]
    assert len(entry) == 1
    assert "Classic" in entry[0]["feeds"] + entry[0]["licence"] and "by hand" in entry[0]["note"]
    assert "not rechecked" in entry[0]["note"]


def _sparse_row(name, quality, sell="", slot=""):
    return {"Display_lang": name, "OverallQualityID": str(quality), "SellPrice": sell, "InventoryType": slot}


def test_items_carry_what_a_vendor_pays_and_whether_they_disenchant():
    """Owner request 2026-11-29: show what a craft sells for and whether it can be disenchanted."""
    from fc_tools.build import assemble_items
    sparse = {
        1: _sparse_row("Silk Cloth", 1, sell="150", slot="0"),
        2: _sparse_row("Green Silk Armor", 2, sell="2500", slot="5"),      # uncommon chest: disenchants
        3: _sparse_row("White Linen Shirt", 1, sell="20", slot="4"),       # common: never
        4: _sparse_row("Stylish Green Shirt", 2, sell="900", slot="4"),    # a shirt: never, whatever its quality
        5: _sparse_row("Small Silk Pack", 2, sell="2000", slot="18"),      # a bag: never
        6: _sparse_row("Quest Thing", 1, sell="0", slot="0"),
        7: _sparse_row("Old Table Row", 3),                                 # columns empty
    }
    items = assemble_items({"item": {}}, sparse, extra=range(1, 8), all_items=False)
    assert items[1] == {"name": "Silk Cloth", "quality": 1, "sell": 150}
    assert items[2] == {"name": "Green Silk Armor", "quality": 2, "sell": 2500, "de": True}
    assert items[3] == {"name": "White Linen Shirt", "quality": 1, "sell": 20}
    assert items[4] == {"name": "Stylish Green Shirt", "quality": 2, "sell": 900}
    assert items[5] == {"name": "Small Silk Pack", "quality": 2, "sell": 2000}
    assert items[6] == {"name": "Quest Thing", "quality": 1}
    assert items[7] == {"name": "Old Table Row", "quality": 3}


def test_a_table_without_the_new_columns_still_builds():
    from fc_tools.build import assemble_items
    sparse = {1: {"Display_lang": "Silk Cloth", "OverallQualityID": "1"}}
    assert assemble_items({"item": {}}, sparse, extra=[1], all_items=False)[1] == {"name": "Silk Cloth", "quality": 1}


def test_what_the_game_says_cannot_be_disenchanted_is_not_marked():
    """Nine crafted wands carry the game's own "cannot be disenchanted" flag."""
    from fc_tools.build import assemble_items
    sparse = {1: {**_sparse_row("Lesser Magic Wand", 2, slot="26"), "Flags_0": "32768"},
              2: {**_sparse_row("Other Wand", 2, slot="26"), "Flags_0": "64"}}
    items = assemble_items({"item": {}}, sparse, extra=[1, 2], all_items=False)
    assert "de" not in items[1] and items[2]["de"] is True


def test_the_makers_own_test_and_removed_items_are_marked_hidden():
    from fc_tools.build import assemble_items
    unreal = ["Monster - Staff, Basic", "[PH] Cloth Boots of the Rising Dawn", "Deprecated Cloth Vest", "TEST SWORD",
              "Test Fishing Pole", "Level 60 Test Gear", "QAEnchant Gloves", "Flayed Demon Skin (old)", "OLDRecruit's Belt",
              "Green Whelp Bracers (Test)", "UNUSED ITEM", "Unused Scroll", "Tabard DEPRECATED", "Thing [DNT]"]
    real = ["Old Blunderbuss", "Old Greatsword", "Gloves of Old", "Husk of the Old God", "Old Moneybag", "Monster Omelet",
            "High Test Eternium Fishing Line", "Field Testing Kit", "Contest Winner's Tabard", "Testament of Hope",
            "Protest Sign", "Elixir of Tongues (NYI)"]
    sparse = {i: _sparse_row(name, 1) for i, name in enumerate(unreal + real, 1)}
    items = assemble_items({"item": {}}, sparse, extra=list(sparse), all_items=False)
    assert [r["name"] for r in items.values() if r.get("hidden")] == unreal
