from pathlib import Path

import lupa.lua51 as lupa51
import pytest

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "ForeverCompendium_Data"


def test_fixture_pack_loads_in_lua(fc):
    fc.data()
    d = fc.lua.globals().FCData
    assert d.meta.build == "1.60.1.71139"
    assert d.recipes[2387].yellow == 35 and d.recipes[2387].grey == 60
    assert d["items"][d.recipes[2331].makes].name == "Minor Mana Potion"
    assert d.byProfession[197][1] == 2963                    # Bolt of Linen Cloth sorts first


def test_fixture_carries_whats_training_learning_data(fc):
    fc.data()
    r = fc.lua.globals().FCData.recipes[2331]
    assert (r.learn, r.learnSrc, r.how[1], r.trainCost) == (25, "whatstraining", "trainer", 100)


def test_fixture_is_complete(fc):
    fc.data()
    d = fc.lua.globals().FCData
    count = fc.lua.eval("function(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end")
    assert count(d.professions) == 12 and count(d.recipes) == 6
    for spell, r in d.recipes.items():
        assert any(s == spell for s in d.byProfession[r.skillLine].values())
        for i in range(1, len(r.mats) + 1, 2):
            assert d["items"][r.mats[i]] is not None
            assert any(s == spell for s in d.usedIn[r.mats[i]].values())
    for _, src in d.sources.items():
        for key in ("vendors", "drops", "skins"):
            for e in (src[key] or {}).values():
                assert d.npcs[e.npc] is not None
        for e in (src.nodes or {}).values():
            assert d.objs[e.obj] is not None
    for _, npc in d.npcs.items():
        for spot in (npc.spots or {}).values():
            assert d.maps[spot[1]] is not None
    assert d.gather[186] is not None and d.pathOverrides is not None and d.trainers[197] is not None


def _toc_files():
    toc = (PACK / "ForeverCompendium_Data.toc").read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in toc if line.strip().endswith(".lua")]


def _real_pack():
    lua = lupa51.LuaRuntime(unpack_returned_tuples=True)
    loadstring = lua.eval("loadstring")
    for name in _toc_files():
        loadstring((PACK / name).read_text(encoding="utf-8"), "@" + name)("x", lua.table())
    count = lua.eval("function(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end")
    return lua.globals().FCData, count


@pytest.mark.skipif(not PACK.is_dir(), reason="ForeverCompendium_Data has not been built")
def test_farm_records_have_valid_sites_and_sources():
    d, count = _real_pack()
    assert count(d.farms) >= 200 and d.meta.farmDate
    kinds, reports = set(), 0
    for item, sites in d.farms.items():
        assert d["items"][item] and not d["items"][item].bound
        assert d.usedIn[item] and len(sites)
        for site in sites.values():
            kinds.add(site.kind)
            assert d.maps[site.map].name and d.maps[site.map].low
            assert len(site.points) in (2, 4, 6) and site.n >= len(site.points) // 2
            assert all(0 < v < 1 for v in site.points.values())
            assert not site.pct or 0 < site.pct <= 100
            if site.kind in {"drop", "skin"}:
                npc = d.npcs[site.npc]
                assert npc.name and npc.min and not npc.rank and not npc.side
            else:
                assert site.node
            if site.recent:
                assert site.recent[2] > 0
                reports += 1
    assert reports > 0 and kinds == {"ore", "herb", "skin", "drop", "fish"}


@pytest.mark.skipif(not PACK.is_dir(), reason="ForeverCompendium_Data has not been built")
def test_real_pack_loads_in_lua_5_1():
    lua = lupa51.LuaRuntime(unpack_returned_tuples=True)
    loadstring = lua.eval("loadstring")
    toc = (PACK / "ForeverCompendium_Data.toc").read_text(encoding="utf-8").splitlines()
    files = [line.strip() for line in toc if line.strip().endswith(".lua")]
    assert files[:3] == ["Meta.lua", "Recipes.lua", "Items.lua"]
    for name in files:
        chunk = loadstring((PACK / name).read_text(encoding="utf-8"), "@" + name)
        assert not isinstance(chunk, tuple), chunk
        chunk("ForeverCompendium_Data", lua.table())
    d = lua.globals().FCData
    count = lua.eval("function(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end")
    assert d.meta.build == "1.60.1.71139"
    assert count(d.professions) == 12
    assert 2000 < count(d.recipes) < 3500
    assert count(d["items"]) > count(d.recipes) / 2
    assert count(d.npcs) > 500 and count(d.maps) > 40
    assert count(d.trainers) >= 10
    assert d.recipes[2963].name == "Bolt of Linen Cloth"
    assert d.sources[2320].vendorPrice == 10 and d.sources[3371].vendorPrice == 4
    assert d.sources[2589].nodes is None and d.sources[2589].zones is None     # Linen Cloth
    peacebloom = d.sources[2447]
    assert [d.objs[n.obj].name for n in peacebloom.nodes.values()] ==         ["Peacebloom"] * len(peacebloom.nodes)
    assert len(peacebloom.zones) > 0


@pytest.mark.skipif(not PACK.is_dir(), reason="ForeverCompendium_Data has not been built")
def test_real_pack_creature_and_zone_tables_are_consistent():
    lua = lupa51.LuaRuntime(unpack_returned_tuples=True)
    loadstring = lua.eval("loadstring")
    for name in _toc_files():
        loadstring((PACK / name).read_text(encoding="utf-8"), "@" + name)("x", lua.table())
    d = lua.globals().FCData
    for table in ("npcDrops", "npcSkins", "npcSells", "npcTrains"):
        assert all(d.npcs[k] is not None for k in d[table].keys()), table
    for table, step in (("npcDrops", 2), ("npcSkins", 2), ("npcSells", 1), ("mapGather", 2)):
        for _, row in d[table].items():
            assert all(d["items"][row[i]] is not None for i in range(1, len(row) + 1, step))
    for table in ("mapNpcs", "mapGather"):
        assert all(d.maps[k] is not None for k in d[table].keys()), table
    gathered = d.mapGather[1413]
    assert 2447 in [gathered[i] for i in range(1, len(gathered) + 1, 2)]
    ranged = [m for _, m in d.maps.items() if m.low and m.high]
    assert sum(1 for m in ranged if m.rect) >= 0.9 * len(ranged)


@pytest.mark.skipif(not PACK.is_dir(), reason="ForeverCompendium_Data has not been built")
def test_real_pack_covers_the_full_database():
    d, count = _real_pack()
    assert count(d["items"]) > 25000 and d["items"][25].name == "Worn Shortsword"
    assert d["items"][25].req == 1
    assert count(d.npcs) > 10000
    for table in ("npcDrops", "npcSkins", "npcSells", "npcTrains"):
        assert all(d.npcs[k] is not None for k in d[table].keys()), table
    for table, step in (("npcDrops", 2), ("npcSkins", 2), ("npcSells", 1)):
        for _, row in d[table].items():
            assert all(d["items"][row[i]] is not None for i in range(1, len(row) + 1, step)), table
    assert max(len(src.drops) for _, src in d.sources.items() if src.drops) <= 10
    assert max(len(src.skins) for _, src in d.sources.items() if src.skins) <= 5
    assert max(len(row) for _, row in d.npcDrops.items()) <= 60          # 30 items, 2 values each
    assert max(len(row) for _, row in d.npcSells.items()) <= 60
    assert max(len(row) for _, row in d.mapNpcs.items()) <= 200
    assert all(d.npcs[n] is not None for _, row in d.mapNpcs.items() for n in row.values())
    for _, src in d.sources.items():
        for key in ("vendors", "drops", "skins"):
            assert all(d.npcs[e.npc] is not None for e in (src[key] or {}).values())


def test_fixture_reverse_tables_only_name_things_in_the_fixture(fc):
    fc.data()
    d = fc.lua.globals().FCData
    for table in ("npcDrops", "npcSkins", "npcSells", "npcTrains"):
        assert all(d.npcs[k] is not None for k in d[table].keys()), table
    for table, step in (("npcDrops", 2), ("npcSkins", 2), ("npcSells", 1), ("mapGather", 2)):
        for _, row in d[table].items():
            assert all(d["items"][row[i]] is not None for i in range(1, len(row) + 1, step)), table
    assert all(d.npcs[n] is not None for _, row in d.mapNpcs.items() for n in row.values())


def test_toc_names_the_data_files_in_order():
    import re
    base = [re.sub(r"_\d+$", "", f[:-4]) for f in _toc_files()]
    collapsed = [b for i, b in enumerate(base) if i == 0 or b != base[i - 1]]
    assert collapsed == ["Meta", "Recipes", "Items", "Sources", "Places", "Dungeons", "Travel", "Farms"]


@pytest.mark.skipif(not PACK.is_dir(), reason="ForeverCompendium_Data has not been built")
def test_real_pack_recipes_only_use_named_items_and_lists_only_name_recipes():
    d, _ = _real_pack()
    named = lambda i: d["items"][i] is not None and bool(d["items"][i].name)
    for spell, r in d.recipes.items():
        if r.makes:
            assert named(r.makes), (spell, r.makes)
        assert all(named(r.mats[i]) for i in range(1, len(r.mats) + 1, 2)), spell
        assert all(named(i) for i in (r.recipeItems or {}).values()), spell
    for table in ("byProfession", "byProduct", "usedIn"):
        for _, spells in d[table].items():
            assert all(d.recipes[s] is not None for s in spells.values()), table


def test_fixture_carries_one_dungeon_for_the_guide(fc):
    fc.data()
    D = fc.ns.Data
    assert list(D.dungeons.keys()) == ["deadmines"]
    dm = D.dungeons.deadmines
    assert dm.name == "Deadmines" and dm.instance == 36
    assert [f.map for f in dm.floors.values()] == [291, 292]
    assert dm.stops[1].name == "Rhahk'Zor" and dm.stops[3].note.startswith("Destroy the Shredder")
    assert list(D.dungeonByInstance[36].values()) == ["deadmines"]


def test_the_data_addon_ships_the_dungeon_routes_licence():
    folder = ROOT / "ForeverCompendium_Data"
    if not (folder / "ForeverCompendium_Data.toc").exists():
        import pytest
        pytest.skip("ForeverCompendium_Data is absent")
    assert "Dungeons.lua" in (folder / "ForeverCompendium_Data.toc").read_text(encoding="utf-8")
    text = (folder / "LICENSE-ForeverDungeonRoutes.txt").read_text(encoding="utf-8")
    assert "MIT License" in text and "Checkov23" in text


@pytest.mark.skipif(not PACK.is_dir(), reason="ForeverCompendium_Data has not been built")
def test_real_pack_carries_the_flight_points_and_their_connections():
    d, _ = _real_pack()
    taxi = d["taxi"]
    stormwind = taxi[2]
    assert (stormwind.name, stormwind.c, stormwind.side) == ("Stormwind, Elwynn", 1415, "A")
    assert len(list(taxi.keys())) >= 60
    assert len(list(d["taxiPaths"][2].values())) >= 3, "Stormwind flies to several places"
    links = list(d["travelLinks"].values())
    assert {link.kind for link in links} == {"boat", "zeppelin"}
    assert "Stormwind - Auberdine" in {link.name for link in links}, "a boat WoW: Forever has and Classic had not"
    for link in links:
        assert link.c in (1414, 1415) and link.tc in (1414, 1415) and link.side in ("A", "H", "B")


@pytest.mark.skipif(not PACK.is_dir(), reason="ForeverCompendium_Data has not been built")
def test_real_pack_gives_the_new_dungeons_a_map_from_the_games_minimap_pictures():
    d, count = _real_pack()
    ruins = d["dungeons"].ruinsoflordaeron.floors[1]
    assert ruins.picture is True and count(ruins.minimap) > 3
    part = ruins.minimap[1]
    assert count(part) == 14 and isinstance(part[1], int), "a file number of the game, not a picture of ours"
