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
    assert d.meta.build == "1.60.1.71542"
    assert count(d.professions) == 12
    assert 2000 < count(d.recipes) < 3500
    assert count(d["items"]) > count(d.recipes) / 2
    assert count(d.npcs) > 500 and count(d.maps) > 40
    assert count(d.trainers) >= 10
    assert d.recipes[2963].name == "Bolt of Linen Cloth"
    assert d.sources[2320].vendorPrice == 10 and d.sources[3371].vendorPrice == 4
    assert d.sources[2589].nodes is None and d.sources[2589].zones is None     # Linen Cloth
    peacebloom = d.sources[2447]
    assert [d.objs[n.obj].name for n in peacebloom.nodes.values()] == ["Peacebloom", "Wilted Peacebloom"]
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
    assert 200 < max(len(row) for _, row in d.npcSells.items()) <= 270     # no seller's goods are cut
    assert max(len(row) for _, row in d.mapNpcs.items()) <= 400
    assert not [m.name for _, m in d.maps.items() if m.more], "no zone has more than a page can list"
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
    assert collapsed == ["Meta", "Recipes", "Items", "Sources", "Places", "Dungeons", "Travel", "Farms", "Nodes", "Quests"]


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
    assert "GNU GENERAL PUBLIC LICENSE" in text, "the data files are those of release 1.7.3"


@pytest.mark.skipif(not PACK.is_dir(), reason="ForeverCompendium_Data has not been built")
def test_real_pack_gives_dungeons_the_levels_the_group_finder_suggests():
    d, _ = _real_pack()
    level = lambda key: list(d["dungeons"][key].suggested.values())
    assert level("deadmines") == [17, 26]
    assert level("sm_cathedral") == [38, 46] and level("upperblackrock") == [59, 60]
    assert level("diremaul_east") == [54, 60] and level("stratholme_undead") == [58, 60]
    assert [k for k, r in d["dungeons"].items() if not r.suggested] == []


@pytest.mark.skipif(not PACK.is_dir(), reason="ForeverCompendium_Data has not been built")
def test_real_pack_carries_the_flight_points_and_their_connections():
    d, _ = _real_pack()
    taxi = d["taxi"]
    stormwind = taxi[2]
    assert (stormwind.name, stormwind.c, stormwind.side) == ("Stormwind, Elwynn", 1415, "A")
    assert len(list(taxi.keys())) >= 60
    assert len(list(d["taxiPaths"][2].values())) >= 3, "Stormwind flies to several places"
    links = list(d["travelLinks"].values())
    assert {link.kind for link in links} == {"boat", "zeppelin", "airship", "tram", "portal"}
    assert "Stormwind - Auberdine" in {link.name for link in links}, "a boat WoW: Forever has and Classic had not"
    for link in links:
        assert link.c in (1414, 1415, 2521) and link.tc in (1414, 1415, 2521) and link.side in ("A", "H", "B")


@pytest.mark.skipif(not PACK.is_dir(), reason="ForeverCompendium_Data has not been built")
def test_real_pack_gives_the_new_dungeons_a_map_from_the_games_minimap_pictures():
    d, count = _real_pack()
    ruins = d["dungeons"].ruinsoflordaeron.floors[1]
    assert ruins.picture is True and count(ruins.minimap) > 3
    part = ruins.minimap[1]
    assert count(part) == 14 and isinstance(part[1], int), "a file number of the game, not a picture of ours"


def test_real_pack_recipes_say_what_they_need():
    """Repair of 2026-12: trainers, skill, specialisation, reputation and place of each recipe."""
    data, count = _real_pack()
    r = data.recipes
    ids = lambda t: sorted(t.values()) if t else []
    # who teaches it
    assert ids(r[9961].trainers) == [2836]                      # Mithril Coif: Brikk Keencraft only
    assert ids(r[10650].trainers) == [7866, 7867]               # Dragonscale Breastplate
    for spell, rec in r.items():
        if "trainer" in ids(rec.how):
            assert ids(rec.trainers), (spell, rec.name)
        for npc in ids(rec.trainers):
            who = data.npcs[npc]
            assert who and who.name and (who.spots or who.dungeon), (spell, npc)
    assert data.npcs[8696].name == "Henry Stern" and data.npcs[8696].dungeon == "razorfendowns"
    # the skill on the plan, and the plan that teaches it
    assert (r[9957].learn, r[17632].learn, r[7153].learn) == (205, 275, 160)
    assert (r[7153].recipeItems[1], r[9513].recipeItems[1], r[1328948].recipeItems[1]) == (5974, 18160, 289560)
    # uncertain numbers are left alone
    assert (r[19435].learn, r[1257426].learn) == (290, 150)
    # what else it asks for
    assert data.specs[r[16660].spec] == "Armorsmith" and data.specs[r[10650].spec].startswith("Dragonscale")
    assert count(data.specs) == 10
    satchel = next(rec for rec in r.values() if rec.name == "Satchel of Cenarius")
    assert (satchel.rep.faction, satchel.rep.level, data.factions[609]) == (609, 7, "Cenarion Circle")
    favored = sum(1 for rec in r.values() if rec.favor)
    assert favored > 300 and sum(1 for rec in r.values() if rec.rep) > 400
    for rec in r.values():
        if rec.rep:
            assert data.factions[rec.rep.faction] and 5 <= rec.rep.level <= 8, rec.name
    assert (r[9957].side, r[1229504].side, r[1263425].side) == ("H", "H", "A")
    assert (r[1306126].place, r[14891].place) == ("Molten Foundry", "Black Forge")
    assert r[17187].cooldown == 47 * 3600
    assert (r[3931].low, r[3931].high, r[3946].low, r[3946].high) == (1, 3, 1, 5)


def test_real_pack_keeps_two_recipes_without_skill_and_drops_the_leftovers():
    data, _ = _real_pack()
    r = data.recipes
    assert r[13240].noSkill and r[44953].noSkill and r[1294289].noSkill
    assert (r[44953].learn, r[44953].recipeItems[1], r[13240].learn) == (285, 34262, 205)
    assert not r[13240].unlisted and not r[44953].unlisted
    assert list(data.byProduct[10577].values()) == [12716], "a Goblin Mortar is not made from one"
    assert 13240 in data.usedIn[10577].values()
    assert all(r[s] is None for s in (818, 1217203, 435481, 435964))
    assert sum(1 for rec in r.values() if rec.unlisted) == 159


def test_real_pack_has_the_rank_steps_and_separate_specialists():
    data, count = _real_pack()
    assert count(data.ranks) == 12
    for line, steps in data.ranks.items():
        assert [(s.name, s.cap) for s in steps.values()] == [
            ("Apprentice", 75), ("Journeyman", 150), ("Expert", 225), ("Artisan", 300)], line
    expert = data.ranks[185][3]
    assert (expert.how, expert.item, expert["from"]) == ("book", 16072, 125)
    assert data.ranks[185][4].quest == "Clamlette Surprise"
    ordinary = {line: set(t.values()) for line, t in data.trainers.items()}
    special = {n for t in data.specTrainers.values() for n in t.values()}
    assert not special & set().union(*ordinary.values())
    assert {7944, 7406, 5164, 11146, 11177, 11178} <= special
    for line, npc in ((171, 259585), (164, 28694), (333, 259287), (202, 249235), (202, 251684),
                      (185, 3191), (185, 249968), (185, 244512)):
        assert npc in ordinary[line] and data.npcTrains[npc] == line
    assert 5500 not in ordinary[182], "Tel'Athir is an alchemist"
    assert all(data.npcTrains[n] for n in special)


@pytest.mark.skipif(not PACK.is_dir(), reason="ForeverCompendium_Data has not been built")
def test_hidden_items_are_never_part_of_a_recipe():
    """Search leaves hidden items out, so nothing a player makes or needs may be one."""
    d, count = _real_pack()
    hidden = {i for i, r in d["items"].items() if r.hidden}
    assert 1300 < len(hidden) < 2200
    needed = {r.makes for r in d.recipes.values()} | set(d.usedIn) | set(d.byProduct)
    assert not hidden & needed
    # one material has no name left in the game's files (2026-12-22): it is said in plain words
    assert (d["items"][23567].name, d["items"][23567].gone) == ("Removed item", True)
    assert not [i for i, r in d["items"].items() if i in needed and "DEPRECATED" in r.name]


@pytest.mark.skipif(not PACK.is_dir(), reason="ForeverCompendium_Data has not been built")
def test_the_wands_that_cannot_be_disenchanted_do_not_say_so():
    d, _ = _real_pack()
    for wand in (11287, 11288, 11289, 217287, 249144, 249232, 249234, 249237, 249385):
        assert d["items"][wand].name.endswith("Wand") and not d["items"][wand].de, wand
